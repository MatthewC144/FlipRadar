from __future__ import annotations

import json
import unittest

import httpx

from flipradar_agent.evidence_relevance import (
    DeterministicEvidenceRelevanceVerifier,
    OpenAIEvidenceRelevanceVerifier,
)
from flipradar_contracts import Money, PriceEvidence


def evidence(
    title: str,
    *,
    identity_match: float = 0.95,
    reference: str = "item",
) -> PriceEvidence:
    return PriceEvidence(
        evidence_kind="active_listing_proxy",
        price_basis="active_asking",
        amount=Money(amount="12.00", currency="USD"),
        source="serper_google_shopping",
        provider_item_ref=reference,
        retrieved_at="2026-07-21T00:00:00Z",
        identity_match=identity_match,
        provider_operation="shopping",
        provider_endpoint="/shopping",
        marketplace="google.serper.dev/shopping",
        source_title=title,
    )


class DeterministicEvidenceRelevanceVerifierTests(unittest.TestCase):
    def test_rejects_low_identity_match_and_marketplace_listing_forms(self) -> None:
        verifier = DeterministicEvidenceRelevanceVerifier()

        result = verifier.verify(
            normalized_identity="hot wheels honda civic type r",
            evidence=[
                evidence("Hot Wheels Honda Civic Type R", reference="accepted"),
                evidence(
                    "Hot Wheels Honda Civic Type R Lot of 5",
                    reference="lot",
                ),
                evidence(
                    "Hot Wheels Honda Civic Type R",
                    identity_match=0.2,
                    reference="low-match",
                ),
            ],
        )

        self.assertEqual(result.provider_id, "deterministic-evidence-relevance-v1")
        self.assertEqual(result.raw_count, 3)
        self.assertEqual(result.accepted_count, 1)
        self.assertEqual(result.rejected_count, 2)
        self.assertEqual(result.accepted_evidence[0].provider_item_ref, "accepted")
        self.assertIn(
            "marketplace_listing_form_ineligible",
            result.rejection_reasons,
        )
        self.assertIn(
            "identity_match_below_evidence_threshold",
            result.rejection_reasons,
        )

    def test_allows_listing_form_when_identity_itself_is_a_set(self) -> None:
        verifier = DeterministicEvidenceRelevanceVerifier()

        result = verifier.verify(
            normalized_identity="hot wheels honda civic type r set of",
            evidence=[
                evidence(
                    "Hot Wheels Honda Civic Type R Set of 2",
                    reference="set",
                )
            ],
        )

        self.assertEqual(result.accepted_count, 1)
        self.assertEqual(result.rejected_count, 0)

    def test_rejects_active_box_set_case_pack_and_diorama_forms(self) -> None:
        verifier = DeterministicEvidenceRelevanceVerifier()

        result = verifier.verify(
            normalized_identity="hot wheels 1995 mazda rx7 ronin run",
            evidence=[
                evidence(
                    "Hot Wheels 1995 Mazda RX7 Ronin Run 1/5",
                    reference="single",
                ),
                evidence(
                    "Hot Wheels 2022 Wal-Mart Exclusive Car Culture Premium Exotic Carry on Box Set Diorama",
                    reference="box-set",
                ),
                evidence(
                    "Mattel 2022 Hot Wheels Car Culture Mix 1 American Scene Case Pack",
                    reference="case-pack",
                ),
                evidence(
                    "Hot Wheels 2022 Deutschland Design 5 Piece Set Container",
                    reference="five-piece",
                ),
            ],
        )

        self.assertEqual(result.accepted_count, 1)
        self.assertEqual(result.accepted_evidence[0].provider_item_ref, "single")
        self.assertEqual(result.rejected_count, 3)
        self.assertIn(
            "marketplace_listing_form_ineligible",
            result.rejection_reasons,
        )


class OpenAIEvidenceRelevanceVerifierTests(unittest.TestCase):
    def test_posts_evidence_and_baseline_to_responses_api(self) -> None:
        requests: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            return httpx.Response(
                200,
                json={
                    "output_text": json.dumps(
                        {
                            "decisions": [
                                {
                                    "provider_item_ref": "accepted",
                                    "accepted": True,
                                    "rejection_reasons": [],
                                },
                                {
                                    "provider_item_ref": "lot",
                                    "accepted": False,
                                    "rejection_reasons": [
                                        "marketplace_listing_form_ineligible"
                                    ],
                                },
                            ]
                        }
                    )
                },
            )

        verifier = OpenAIEvidenceRelevanceVerifier(
            api_key="test-key",
            model="test-evidence-model",
            client=httpx.Client(transport=httpx.MockTransport(handler)),
        )

        result = verifier.verify(
            normalized_identity="hot wheels honda civic type r",
            evidence=[
                evidence("Hot Wheels Honda Civic Type R", reference="accepted"),
                evidence("Hot Wheels Honda Civic Type R Lot of 5", reference="lot"),
            ],
        )

        self.assertEqual(result.provider_id, "openai-evidence-relevance-v1")
        self.assertEqual(result.accepted_count, 1)
        self.assertEqual(result.rejected_count, 1)
        self.assertEqual(result.accepted_evidence[0].provider_item_ref, "accepted")
        self.assertIn("marketplace_listing_form_ineligible", result.rejection_reasons)
        self.assertEqual(len(requests), 1)
        request = requests[0]
        self.assertEqual(str(request.url), "https://api.openai.com/v1/responses")
        self.assertEqual(request.headers["authorization"], "Bearer test-key")
        payload = json.loads(request.content)
        self.assertEqual(payload["model"], "test-evidence-model")
        text = payload["input"][0]["content"][0]["text"]
        self.assertIn("deterministic_baseline", text)
        self.assertIn("Do not output prices", text)


if __name__ == "__main__":
    unittest.main()
