from __future__ import annotations

import json
import unittest

import httpx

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


if __name__ == "__main__":
    unittest.main()
