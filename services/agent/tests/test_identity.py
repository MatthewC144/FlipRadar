from __future__ import annotations

import unittest
import json

import httpx

from flipradar_agent.identity import (
    DeterministicIdentityNormalizer,
    DeterministicRiskExplainer,
    OpenAIIdentityNormalizer,
    build_pricing_query_plan,
    build_product_identity,
)
from flipradar_contracts import Candidate, Money, PriceEvidence


class DeterministicIdentityNormalizerTests(unittest.TestCase):
    def test_normalizes_noisy_ebay_lens_title_to_pricing_keyword(self) -> None:
        result = DeterministicIdentityNormalizer().normalize(
            "1990 Hot Wheels, Yellow SURF PATROL, Blue & White Card #102, NIP | eBay"
        )

        self.assertEqual(result.provider_id, "deterministic-identity-normalizer-v1")
        self.assertEqual(result.pricing_keyword, "1990 hot wheels surf patrol 102")
        self.assertIn("removed_noise:yellow", result.signals)
        self.assertGreater(result.confidence, 0.5)

    def test_preserves_hot_wheels_identity_anchors(self) -> None:
        result = DeterministicIdentityNormalizer().normalize(
            "2023 Hot Wheels Premium Custom '62 Chevy Pickup Lucas Oil"
        )

        self.assertEqual(
            result.pricing_keyword,
            "2023 hot wheels premium custom 62 chevy pickup lucas oil",
        )

    def test_preserves_mini_truck_series_and_card_number_anchors(self) -> None:
        result = DeterministicIdentityNormalizer().normalize(
            "Hot Wheels Mini Truck #697 HW '98 Low 'N Cool Series 1/4 Yellow VHTF! | eBay"
        )

        self.assertIn("hot wheels mini truck 697", result.pricing_keyword)
        self.assertIn("98 low n cool", result.pricing_keyword)

    def test_falls_back_to_raw_when_title_has_no_tokens(self) -> None:
        result = DeterministicIdentityNormalizer().normalize("\x00\n")

        self.assertEqual(result.pricing_keyword, "")
        self.assertIn("normalization_empty", result.warnings)

    def test_builds_structured_hot_wheels_product_identity(self) -> None:
        candidate = Candidate(
            item_id="lens-1",
            display_name="2021 Hot Wheels '99 Honda Civic Type R Silver Series MOC | eBay",
            condition="carded",
            confidence=0.64,
        )
        normalization = DeterministicIdentityNormalizer().normalize(candidate.display_name)

        identity = build_product_identity(
            candidate=candidate,
            normalization=normalization,
        )

        self.assertEqual(identity.identity_version, "hotwheels-identity-v1")
        self.assertEqual(identity.brand, "Hot Wheels")
        self.assertEqual(identity.release_year, 2021)
        self.assertEqual(identity.color, "Silver")
        self.assertEqual(identity.packaging, "Carded")
        self.assertEqual(identity.source_candidate_ids, ["lens-1"])
        self.assertIn("rarity_variant", identity.uncertain_fields)
        self.assertGreater(identity.field_confidence["casting"], 0.5)

    def test_builds_bounded_pricing_query_plan_from_identity(self) -> None:
        candidate = Candidate(
            item_id="lens-2",
            display_name="2023 Hot Wheels Premium Custom '62 Chevy Pickup Pink",
            condition="carded",
            confidence=0.78,
        )
        normalization = DeterministicIdentityNormalizer().normalize(candidate.display_name)
        identity = build_product_identity(candidate=candidate, normalization=normalization)

        plan = build_pricing_query_plan(identity)

        self.assertEqual(plan.query_version, "hotwheels-query-v2")
        self.assertIn("custom 62 chevy pickup", plan.primary_query)
        self.assertEqual(plan.packaging_filter, "Carded")
        self.assertIn(identity.casting, plan.required_anchors)
        self.assertIn("Pink", plan.optional_anchors)
        self.assertIn("lot", plan.excluded_terms)


class DeterministicRiskExplainerTests(unittest.TestCase):
    def test_explains_active_only_risk_without_changing_arithmetic(self) -> None:
        evidence = [
            PriceEvidence(
                evidence_kind="active_listing_proxy",
                price_basis="active_asking",
                amount=Money(amount="12.00", currency="USD"),
                source="serper_shopping",
                provider_item_ref="active-1",
                retrieved_at="2026-07-20T00:00:00Z",
                identity_match=0.72,
                provider_operation="google-shopping",
                provider_endpoint="https://google.serper.dev/shopping",
                marketplace="google_shopping",
                source_title="Hot Wheels Honda Civic Type R",
            )
        ]

        result = DeterministicRiskExplainer().explain(
            flags=["low_identity_confidence", "active_price_only"],
            normalized_identity="hot wheels honda civic type r",
            evidence=evidence,
        )

        self.assertIn("Only active asking evidence", result.summary)
        self.assertIn("Identity confidence is low", result.summary)
        self.assertEqual(
            result.flags,
            ("low_identity_confidence", "active_price_only"),
        )


class OpenAIIdentityNormalizerTests(unittest.TestCase):
    def test_posts_title_and_deterministic_baseline_to_responses_api(self) -> None:
        requests: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            return httpx.Response(
                200,
                json={
                    "output_text": json.dumps(
                        {
                            "normalized_identity": "hot wheels honda civic type r",
                            "pricing_keyword": "hot wheels honda civic type r silver",
                            "confidence": 0.84,
                            "warnings": ["Model did not inspect a raw image."],
                        }
                    )
                },
            )

        normalizer = OpenAIIdentityNormalizer(
            api_key="test-key",
            model="test-identity-model",
            client=httpx.Client(transport=httpx.MockTransport(handler)),
        )

        result = normalizer.normalize(
            "Hot Wheels '99 Honda Civic Type R Silver Series Diecast Car New | eBay"
        )

        self.assertEqual(result.provider_id, "openai-identity-normalizer-v1")
        self.assertEqual(result.pricing_keyword, "hot wheels honda civic type r silver")
        self.assertEqual(result.normalized_identity, "hot wheels honda civic type r")
        self.assertEqual(result.confidence, 0.84)
        self.assertEqual(result.warnings, ("Model did not inspect a raw image.",))
        self.assertEqual(len(requests), 1)
        request = requests[0]
        self.assertEqual(str(request.url), "https://api.openai.com/v1/responses")
        self.assertEqual(request.headers["authorization"], "Bearer test-key")
        payload = json.loads(request.content)
        self.assertEqual(payload["model"], "test-identity-model")
        text = payload["input"][0]["content"][0]["text"]
        self.assertIn("deterministic_baseline", text)
        self.assertIn("Do not output prices or valuation advice", text)


if __name__ == "__main__":
    unittest.main()
