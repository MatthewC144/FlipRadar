from __future__ import annotations

import unittest
import json

import httpx

from flipradar_agent.identity import (
    DeterministicIdentityNormalizer,
    DeterministicRiskExplainer,
    OpenAIIdentityNormalizer,
    assess_pricing_identity,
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

    def test_cleans_marketplace_prefix_before_pricing_keyword_tokenization(self) -> None:
        result = DeterministicIdentityNormalizer().normalize(
            "Amazon.com: Hot Wheels Fast & Furious 1967 Chevy Camaro Offroad Premium"
        )

        self.assertEqual(
            result.cleaned_title,
            "Hot Wheels Fast & Furious 1967 Chevy Camaro Offroad Premium",
        )
        self.assertEqual(
            result.casting_source,
            "Hot Wheels Fast & Furious 1967 Chevy Camaro Offroad Premium",
        )
        self.assertEqual(
            result.pricing_keyword,
            "hot wheels fast furious 1967 chevy camaro offroad premium",
        )
        self.assertNotIn("amazon", result.pricing_keyword)
        self.assertNotIn("com", result.pricing_keyword.split())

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
        self.assertNotIn("custom", plan.excluded_terms)

    def test_builds_camaro_offroad_identity_from_cleaned_title_not_keyword(self) -> None:
        candidate = Candidate(
            item_id="lens-amazon-camaro-clean",
            display_name=(
                "Amazon.com: Hot Wheels Fast & Furious 1967 Chevy Camaro "
                "Offroad Premium"
            ),
            condition="carded",
            confidence=0.72,
        )
        normalization = DeterministicIdentityNormalizer().normalize(candidate.display_name)
        identity = build_product_identity(candidate=candidate, normalization=normalization)
        plan = build_pricing_query_plan(identity)

        self.assertEqual(identity.brand, "Hot Wheels")
        self.assertEqual(identity.casting, "1967 Chevy Camaro Offroad")
        self.assertEqual(
            plan.primary_query,
            "hot wheels 1967 chevy camaro offroad premium",
        )

    def test_marketplace_prefix_does_not_hide_vehicle_casting(self) -> None:
        candidate = Candidate(
            item_id="lens-amazon-camaro",
            display_name=(
                "Amazon.com: Hot Wheels Premium - Fast & Furious - Furious 7 - "
                "2/5 - 1967 Chevy Camaro Offroad : Toys & Games"
            ),
            condition="carded",
            confidence=0.72,
        )
        normalization = DeterministicIdentityNormalizer().normalize(candidate.display_name)
        identity = build_product_identity(candidate=candidate, normalization=normalization)
        plan = build_pricing_query_plan(identity)

        self.assertNotIn("amazon", normalization.pricing_keyword)
        self.assertNotIn("com", normalization.pricing_keyword.split())
        self.assertNotIn("2", normalization.pricing_keyword.split())
        self.assertNotIn("5", normalization.pricing_keyword.split())
        self.assertIn("chevy camaro offroad", normalization.pricing_keyword)
        self.assertIn("chevy camaro offroad", identity.casting.casefold())
        self.assertIn("chevy camaro offroad", plan.primary_query.casefold())
        self.assertIn("1967", plan.primary_query)
        self.assertNotIn("2/5", plan.primary_query)

    def test_collection_updated_date_does_not_pollute_pricing_keyword(self) -> None:
        title = "HOT WHEELS 1957 '57 CHEVY BEL AIR COLLECTION UPDATED 3/28/26"

        normalization = DeterministicIdentityNormalizer().normalize(title)
        identity = build_product_identity(
            candidate=Candidate(
                item_id="lens-belair-updated",
                display_name=title,
                condition="carded",
                confidence=0.2643,
            ),
            normalization=normalization,
        )
        plan = build_pricing_query_plan(identity)

        self.assertEqual(normalization.pricing_keyword, "hot wheels 1957 chevy bel air")
        self.assertEqual(plan.primary_query, "hot wheels 1957 chevy bel air")
        self.assertNotIn("updated", plan.primary_query)
        self.assertNotIn("28", plan.primary_query)

    def test_low_confidence_rarity_and_color_do_not_drive_pricing_query(self) -> None:
        title = "Hot Wheels 2025 Super Treasure Hunt '71 Mustang Funny Car Red STH w/ Protector"

        normalization = DeterministicIdentityNormalizer().normalize(title)
        identity = build_product_identity(
            candidate=Candidate(
                item_id="lens-mustang-low-confidence",
                display_name=title,
                condition="carded",
                confidence=0.6131,
            ),
            normalization=normalization,
        )
        plan = build_pricing_query_plan(identity)

        self.assertEqual(identity.casting, "71 Mustang Funny Car")
        self.assertEqual(plan.primary_query, "hot wheels 71 mustang funny car 2025")
        self.assertNotIn("treasure", plan.primary_query)
        self.assertNotIn("protector", plan.primary_query)
        self.assertNotIn("red", plan.primary_query)

    def test_category_page_terms_do_not_enter_unknown_brand_pricing_query(self) -> None:
        title = "Ford Mustang Shelby GT500 Ford Contemporary Manufacture Diecast Cars for sale"

        normalization = DeterministicIdentityNormalizer().normalize(title)
        identity = build_product_identity(
            candidate=Candidate(
                item_id="lens-ford-category",
                display_name=title,
                condition="carded",
                confidence=0.2845,
            ),
            normalization=normalization,
        )
        plan = build_pricing_query_plan(identity)

        self.assertEqual(plan.primary_query, "ford mustang shelby gt500")
        self.assertNotIn("unknown", plan.primary_query)
        self.assertNotIn("contemporary", plan.primary_query)
        self.assertNotIn("manufacture", plan.primary_query)
        self.assertNotIn("for sale", plan.primary_query)

    def test_make_only_hot_wheels_identity_needs_casting_confirmation(self) -> None:
        title = "Hot Wheels Datsun Diecast Trucks for sale"
        candidate = Candidate(
            item_id="lens-datsun-category",
            display_name=title,
            condition="carded",
            confidence=0.4235,
        )
        normalization = DeterministicIdentityNormalizer().normalize(title)
        identity = build_product_identity(candidate=candidate, normalization=normalization)
        plan = build_pricing_query_plan(identity)

        gate = assess_pricing_identity(
            candidate=candidate,
            normalization=normalization,
            identity=identity,
            query_plan=plan,
            candidates=[candidate],
        )

        self.assertEqual(plan.primary_query, "hot wheels datsun")
        self.assertFalse(gate.pricing_allowed)
        self.assertEqual(gate.status, "needs_casting_confirmation")
        self.assertEqual(gate.error_code, "NEEDS_CASTING_CONFIRMATION")
        self.assertIn("Datsun 620", gate.possible_castings)

    def test_catalog_canonical_casting_allows_specific_datsun_query(self) -> None:
        title = "Hot Wheels Datsun 620"
        candidate = Candidate(
            item_id="lens-datsun-620",
            display_name=title,
            condition="carded",
            confidence=0.62,
        )
        normalization = DeterministicIdentityNormalizer().normalize(title)
        identity = build_product_identity(candidate=candidate, normalization=normalization)
        plan = build_pricing_query_plan(identity)
        gate = assess_pricing_identity(
            candidate=candidate,
            normalization=normalization,
            identity=identity,
            query_plan=plan,
            candidates=[candidate],
        )

        self.assertEqual(identity.casting, "Datsun 620")
        self.assertEqual(plan.primary_query, "hot wheels datsun 620")
        self.assertTrue(gate.pricing_allowed)

    def test_single_candidate_sth_claim_is_unverified_but_query_is_base_casting(self) -> None:
        title = "Hot Wheels 2025 Super Treasure Hunt '71 Mustang Funny Car Red STH w/ Protector"
        candidate = Candidate(
            item_id="lens-mustang-sth",
            display_name=title,
            condition="carded",
            confidence=0.6131,
        )
        normalization = DeterministicIdentityNormalizer().normalize(title)
        identity = build_product_identity(candidate=candidate, normalization=normalization)
        plan = build_pricing_query_plan(identity)
        gate = assess_pricing_identity(
            candidate=candidate,
            normalization=normalization,
            identity=identity,
            query_plan=plan,
            candidates=[candidate],
        )

        self.assertTrue(gate.pricing_allowed)
        self.assertIn("variant_super_treasure_hunt_unverified", gate.decision_reasons)
        self.assertEqual(plan.primary_query, "hot wheels 71 mustang funny car 2025")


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
