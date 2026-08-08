from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import httpx

from flipradar_agent.ai_observability import (
    AICostCalculator,
    AIInvocationTraceStore,
    ModelPricingRecord,
    ModelPricingStore,
    ai_trace_context,
)
from flipradar_agent.storage import AgentStorage
from flipradar_agent.verification import (
    DisabledCandidateVerifier,
    OpenAICandidateVerifier,
)
from flipradar_contracts import Candidate


class OpenAICandidateVerifierTests(unittest.TestCase):
    def test_disabled_verifier_preserves_pricing_without_identity_refinement(self) -> None:
        verifier = DisabledCandidateVerifier()

        result = verifier.verify(
            frame=b"fake-jpeg",
            candidates=[
                Candidate(
                    item_id="a",
                    display_name="Hot Wheels Candidate A",
                    condition="carded",
                    confidence=0.31,
                )
            ],
        )

        self.assertEqual(result.verifier_id, "disabled-candidate-verifier-v1")
        self.assertEqual(result.status, "ambiguous")
        self.assertEqual(result.selected_candidate_index, 0)
        self.assertTrue(result.pricing_allowed)
        self.assertIn("disabled", result.missing_evidence[0])

    def test_posts_image_and_candidates_to_responses_api(self) -> None:
        requests: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            return httpx.Response(
                200,
                json={
                    "output_text": json.dumps(
                        {
                            "status": "confirmed",
                            "selected_candidate_index": 1,
                            "confidence": 0.82,
                            "pricing_allowed": True,
                            "supporting_evidence": ["Visible package text supports candidate 2."],
                            "conflicts": [],
                            "missing_evidence": ["Model year is not readable."],
                        }
                    )
                },
            )

        verifier = OpenAICandidateVerifier(
            api_key="test-key",
            model="test-vision-model",
            client=httpx.Client(transport=httpx.MockTransport(handler)),
        )

        result = verifier.verify(
            frame=b"fake-jpeg",
            candidates=[
                Candidate(
                    item_id="a",
                    display_name="Hot Wheels Candidate A",
                    condition="carded",
                    confidence=0.44,
                ),
                Candidate(
                    item_id="b",
                    display_name="Hot Wheels Candidate B",
                    condition="carded",
                    confidence=0.42,
                ),
            ],
        )

        self.assertEqual(result.verifier_id, "openai-candidate-verifier-v1")
        self.assertEqual(result.status, "confirmed")
        self.assertEqual(result.selected_candidate_index, 1)
        self.assertTrue(result.pricing_allowed)
        self.assertEqual(result.confidence, 0.82)
        self.assertEqual(len(requests), 1)
        request = requests[0]
        self.assertEqual(str(request.url), "https://api.openai.com/v1/responses")
        self.assertEqual(request.headers["authorization"], "Bearer test-key")
        payload = json.loads(request.content)
        self.assertEqual(payload["model"], "test-vision-model")
        content = payload["input"][0]["content"]
        self.assertEqual(content[0]["type"], "input_text")
        self.assertIn("Hot Wheels Candidate B", content[0]["text"])
        self.assertEqual(content[1]["type"], "input_image")
        self.assertTrue(content[1]["image_url"].startswith("data:image/jpeg;base64,"))

    def test_rejects_confirmed_result_without_valid_selected_candidate(self) -> None:
        verifier = OpenAICandidateVerifier(
            api_key="test-key",
            client=httpx.Client(
                transport=httpx.MockTransport(
                    lambda _: httpx.Response(
                        200,
                        json={
                            "output_text": json.dumps(
                                {
                                    "status": "confirmed",
                                    "selected_candidate_index": 9,
                                    "confidence": 0.9,
                                    "pricing_allowed": True,
                                    "supporting_evidence": [],
                                    "conflicts": [],
                                    "missing_evidence": [],
                                }
                            )
                        },
                    )
                )
            ),
        )

        result = verifier.verify(
            frame=b"fake-jpeg",
            candidates=[
                Candidate(
                    item_id="a",
                    display_name="Hot Wheels Candidate A",
                    condition="carded",
                    confidence=0.44,
                )
            ],
        )

        self.assertEqual(result.status, "ambiguous")
        self.assertFalse(result.pricing_allowed)
        self.assertIsNone(result.selected_candidate_index)

    def test_records_sanitized_ai_trace_for_candidate_image_verification(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()
            trace_store = AIInvocationTraceStore(storage)
            pricing_store = ModelPricingStore(storage)
            pricing_store.upsert(
                ModelPricingRecord(
                    provider="openai",
                    model="test-vision-model",
                    pricing_version="test",
                    input_token_price_per_million_usd="1.00",
                    output_token_price_per_million_usd="10.00",
                    effective_at="2026-08-04T00:00:00Z",
                )
            )

            def handler(_: httpx.Request) -> httpx.Response:
                return httpx.Response(
                    200,
                    json={
                        "usage": {
                            "input_tokens": 1000,
                            "output_tokens": 50,
                            "total_tokens": 1050,
                        },
                        "output_text": json.dumps(
                            {
                                "status": "confirmed",
                                "selected_candidate_index": 1,
                                "confidence": 0.86,
                                "pricing_allowed": True,
                                "supporting_evidence": ["Visible card art matches candidate 2."],
                                "conflicts": [],
                                "missing_evidence": [],
                            }
                        ),
                    },
                )

            verifier = OpenAICandidateVerifier(
                api_key="test-key",
                model="test-vision-model",
                client=httpx.Client(transport=httpx.MockTransport(handler)),
                trace_store=trace_store,
                pricing_store=pricing_store,
                cost_calculator=AICostCalculator(),
            )

            with ai_trace_context(scan_id="scan-vision-1"):
                verifier.verify(
                    frame=b"fake-jpeg",
                    candidates=[
                        Candidate(
                            item_id="a",
                            display_name="Hot Wheels Candidate A",
                            condition="carded",
                            confidence=0.44,
                        ),
                        Candidate(
                            item_id="b",
                            display_name="Hot Wheels Candidate B",
                            condition="carded",
                            confidence=0.42,
                        ),
                    ],
                )

            with storage.connect() as connection:
                rows = connection.execute(
                    """
                    SELECT call_id
                    FROM ai_invocation_traces
                    WHERE task_type = 'candidate_image_verification'
                    """
                ).fetchall()
            self.assertEqual(len(rows), 1)
            trace = trace_store.get(rows[0]["call_id"])

        self.assertIsNotNone(trace)
        assert trace is not None
        self.assertEqual(trace.scan_id, "scan-vision-1")
        self.assertEqual(trace.provider, "openai")
        self.assertEqual(trace.model, "test-vision-model")
        self.assertEqual(trace.prompt_id, "candidate-image-verifier")
        self.assertEqual(trace.status, "success")
        self.assertEqual(trace.output_parse_status, "success")
        self.assertEqual(trace.input_tokens, 1000)
        self.assertEqual(trace.output_tokens, 50)
        self.assertEqual(str(trace.estimated_cost_usd), "0.001500")
        self.assertTrue(trace.decision_changed)
        self.assertEqual(trace.metadata["candidate_ids"], ["a", "b"])
        serialized_metadata = json.dumps(trace.metadata)
        self.assertNotIn("fake-jpeg", serialized_metadata)
        self.assertNotIn("base64", serialized_metadata)


if __name__ == "__main__":
    unittest.main()
