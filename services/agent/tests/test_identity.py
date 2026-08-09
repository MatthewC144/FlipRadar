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
from flipradar_agent.identity import (
    DeterministicIdentityNormalizer,
    DeterministicRiskExplainer,
    OpenAIIdentityNormalizer,
    assess_pricing_identity,
    build_pricing_query_plan,
    build_product_identity,
)
from flipradar_agent.storage import AgentStorage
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

    def test_fast_transit_series_does_not_drop_fast_from_pricing_query(self) -> None:
        candidate = Candidate(
            item_id="lens-fast-transit",
            display_name="Hot Wheels High Green HW Fast Transit Number 5 New and Unopened",
            condition="carded",
            confidence=0.12,
        )
        normalization = DeterministicIdentityNormalizer().normalize(
            candidate.display_name
        )
        identity = build_product_identity(candidate=candidate, normalization=normalization)
        plan = build_pricing_query_plan(identity)

        self.assertEqual(identity.series, "Fast Transit")
        self.assertEqual(identity.casting, "High HW Fast Transit And")
        self.assertEqual(identity.color, "Green")
        self.assertIn("fast transit", plan.primary_query)
        self.assertIn("green", plan.primary_query)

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
            "hot wheels 1967 chevy camaro offroad premium fast furious",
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

    def test_explicit_treasure_hunt_can_drive_pricing_query_despite_low_lens_confidence(
        self,
    ) -> None:
        title = "2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC_02 EV | Lot Of 2 - NEW"

        normalization = DeterministicIdentityNormalizer().normalize(title)
        identity = build_product_identity(
            candidate=Candidate(
                item_id="lens-nissan-leaf-th",
                display_name=title,
                condition="carded",
                confidence=0.29,
            ),
            normalization=normalization,
        )
        plan = build_pricing_query_plan(identity)

        self.assertEqual(identity.rarity_variant, "Treasure Hunt")
        self.assertGreaterEqual(identity.field_confidence["rarity_variant"], 0.7)
        self.assertIn("treasure hunt", plan.primary_query)
        self.assertNotIn("lot", plan.primary_query)

    def test_premium_with_series_context_can_drive_pricing_query_despite_low_lens_confidence(
        self,
    ) -> None:
        title = "Hot Wheels Premium Car Culture World Tour Alfa Romeo GTV6 3.0"

        normalization = DeterministicIdentityNormalizer().normalize(title)
        identity = build_product_identity(
            candidate=Candidate(
                item_id="lens-alfa-premium",
                display_name=title,
                condition="carded",
                confidence=0.33,
            ),
            normalization=normalization,
        )
        plan = build_pricing_query_plan(identity)

        self.assertEqual(identity.rarity_variant, "Premium")
        self.assertGreaterEqual(identity.field_confidence["rarity_variant"], 0.6)
        self.assertIn("premium", plan.primary_query)
        self.assertIn("car culture", plan.primary_query)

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

    def test_unsupported_generic_lens_result_is_not_priced(self) -> None:
        title = "1977 – MiniAuto"
        candidate = Candidate(
            item_id="lens-miniauto",
            display_name=title,
            condition="carded",
            confidence=0.1779,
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

        self.assertEqual(identity.brand, "Unknown")
        self.assertFalse(gate.pricing_allowed)
        self.assertEqual(gate.status, "insufficient_identity")
        self.assertIn("unsupported_or_missing_diecast_brand", gate.decision_reasons)

    def test_auction_page_lens_result_is_not_priced(self) -> None:
        title = "Sold at Auction: HOT WHEELS TREASURE HUNT 4 CAR LOT"
        candidate = Candidate(
            item_id="lens-auction-page",
            display_name=title,
            condition="carded",
            confidence=0.2,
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

        self.assertFalse(gate.pricing_allowed)
        self.assertEqual(gate.status, "insufficient_identity")
        self.assertIn("candidate_auction_page", gate.decision_reasons)

    def test_spanish_marketplace_category_lens_result_is_not_priced(self) -> None:
        title = (
            "Las mejores ofertas en Hot Wheels Treasure Hunt Ford Coches Diecast "
            "contemporáneos de fabricación"
        )
        candidate = Candidate(
            item_id="lens-spanish-category",
            display_name=title,
            condition="carded",
            confidence=0.2,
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

        self.assertFalse(gate.pricing_allowed)
        self.assertEqual(gate.status, "insufficient_identity")
        self.assertIn("category_taxonomy_candidate", gate.decision_reasons)

    def test_supported_non_hot_wheels_diecast_brands_can_be_priced(self) -> None:
        for title, expected_brand, expected_query in (
            (
                "M2 Machines Coca-Cola 1959 Volkswagen Microbus Deluxe USA Model",
                "M2 Machines",
                "m2 machines coca cola 1959 volkswagen microbus deluxe usa",
            ),
            (
                "Auto World Speedway 2020 Ford F-150 Lariat Red",
                "Auto World",
                "auto world speedway ford f 150 lariat red 2020",
            ),
        ):
            with self.subTest(title=title):
                candidate = Candidate(
                    item_id="lens-supported-brand",
                    display_name=title,
                    condition="carded",
                    confidence=0.68,
                )
                normalization = DeterministicIdentityNormalizer().normalize(title)
                identity = build_product_identity(
                    candidate=candidate,
                    normalization=normalization,
                )
                plan = build_pricing_query_plan(identity)
                gate = assess_pricing_identity(
                    candidate=candidate,
                    normalization=normalization,
                    identity=identity,
                    query_plan=plan,
                    candidates=[candidate],
                )

                self.assertEqual(identity.brand, expected_brand)
                self.assertEqual(plan.primary_query, expected_query)
                self.assertTrue(gate.pricing_allowed)

    def test_preserves_series_and_retailer_exclusive_pricing_anchors(self) -> None:
        title = "2025 Hot Wheels Subaru BRZ Walmart Exclusive Zamac"
        candidate = Candidate(
            item_id="lens-subaru-brz-zamac",
            display_name=title,
            condition="carded",
            confidence=0.62,
        )
        normalization = DeterministicIdentityNormalizer().normalize(title)
        identity = build_product_identity(candidate=candidate, normalization=normalization)
        plan = build_pricing_query_plan(identity)

        self.assertEqual(identity.brand, "Hot Wheels")
        self.assertEqual(identity.casting, "Subaru BRZ Walmart Exclusive Zamac")
        self.assertEqual(identity.retailer_exclusive, "Walmart Exclusive")
        self.assertIn("Walmart Exclusive", plan.optional_anchors)
        self.assertNotIn("walmart exclusive walmart exclusive", plan.primary_query)

    def test_promotes_series_and_low_risk_color_to_primary_query(self) -> None:
        title = "2024 Hot Wheels 90s Street Scene Nissan 300ZX Twin Turbo Blue"
        candidate = Candidate(
            item_id="lens-300zx-street-scene",
            display_name=title,
            condition="carded",
            confidence=0.58,
        )
        normalization = DeterministicIdentityNormalizer().normalize(title)
        identity = build_product_identity(candidate=candidate, normalization=normalization)
        plan = build_pricing_query_plan(identity)

        self.assertEqual(identity.series, "90s Street Scene")
        self.assertEqual(identity.color, "Blue")
        self.assertIn("90s street scene", plan.primary_query)
        self.assertIn("blue", plan.primary_query)
        self.assertIn("90s Street Scene", plan.optional_anchors)
        self.assertIn("Blue", plan.optional_anchors)

    def test_explicit_low_risk_color_can_drive_pricing_query_despite_low_lens_confidence(
        self,
    ) -> None:
        title = "Hot Wheels 2000 Chevy Nomad Orange #196 NIB"
        candidate = Candidate(
            item_id="lens-chevy-nomad-orange",
            display_name=title,
            condition="carded",
            confidence=0.28,
        )
        normalization = DeterministicIdentityNormalizer().normalize(title)
        identity = build_product_identity(candidate=candidate, normalization=normalization)
        plan = build_pricing_query_plan(identity)

        self.assertEqual(identity.color, "Orange")
        self.assertGreaterEqual(identity.field_confidence["color"], 0.65)
        self.assertIn("orange", plan.primary_query)
        self.assertIn("#196", plan.primary_query)

    def test_super_pursuit_mode_preserves_super_as_casting_context(self) -> None:
        title = "Hot Wheels Knight Rider K.I.T.T. Super Pursuit Mode Black"
        candidate = Candidate(
            item_id="lens-kitt-super-pursuit",
            display_name=title,
            condition="carded",
            confidence=0.31,
        )
        normalization = DeterministicIdentityNormalizer().normalize(title)
        identity = build_product_identity(candidate=candidate, normalization=normalization)
        plan = build_pricing_query_plan(identity)

        self.assertIn("Super Pursuit Mode", identity.casting)
        self.assertIn("super pursuit mode", plan.primary_query)
        self.assertIn("black", plan.primary_query)

    def test_low_confidence_high_risk_rarity_stays_out_of_primary_query(self) -> None:
        title = "Hot Wheels 2025 Super Treasure Hunt '71 Mustang Funny Car Red STH w/ Protector"
        candidate = Candidate(
            item_id="lens-mustang-sth-risk",
            display_name=title,
            condition="carded",
            confidence=0.61,
        )
        normalization = DeterministicIdentityNormalizer().normalize(title)
        identity = build_product_identity(candidate=candidate, normalization=normalization)
        plan = build_pricing_query_plan(identity)

        self.assertEqual(identity.rarity_variant, "Super Treasure Hunt")
        self.assertEqual(identity.color, "Red")
        self.assertEqual(plan.primary_query, "hot wheels 71 mustang funny car 2025")
        self.assertIn("Super Treasure Hunt", plan.optional_anchors)
        self.assertIn("Red", plan.optional_anchors)
        self.assertNotIn("treasure", plan.primary_query)
        self.assertNotIn("red", plan.primary_query)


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

    def test_records_runtime_ai_invocation_trace_when_configured(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={
                    "output_text": json.dumps(
                        {
                            "normalized_identity": "hot wheels honda civic type r",
                            "pricing_keyword": "hot wheels honda civic type r silver",
                            "confidence": 0.84,
                            "warnings": [],
                        }
                    ),
                    "usage": {
                        "input_tokens": 1000,
                        "output_tokens": 100,
                        "total_tokens": 1100,
                    },
                },
            )

        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()
            pricing_store = ModelPricingStore(storage)
            pricing_store.upsert(
                ModelPricingRecord(
                    provider="openai",
                    model="test-identity-model",
                    pricing_version="test-pricing",
                    input_token_price_per_million_usd="2.50",
                    output_token_price_per_million_usd="15.00",
                    effective_at="2026-08-04T00:00:00Z",
                )
            )
            normalizer = OpenAIIdentityNormalizer(
                api_key="test-key",
                model="test-identity-model",
                client=httpx.Client(transport=httpx.MockTransport(handler)),
                trace_store=AIInvocationTraceStore(storage),
                pricing_store=pricing_store,
                cost_calculator=AICostCalculator(),
            )

            with ai_trace_context(scan_id="scan-identity"):
                normalizer.normalize(
                    "Hot Wheels '99 Honda Civic Type R Silver Series Diecast Car New | eBay"
                )

            with storage.connect() as connection:
                row = connection.execute(
                    "SELECT * FROM ai_invocation_traces"
                ).fetchone()

        self.assertIsNotNone(row)
        self.assertEqual(row["scan_id"], "scan-identity")
        self.assertEqual(row["task_type"], "identity_normalization")
        self.assertEqual(row["provider"], "openai")
        self.assertEqual(row["model"], "test-identity-model")
        self.assertEqual(row["prompt_id"], "identity-normalizer")
        self.assertEqual(row["usage_status"], "available")
        self.assertEqual(row["input_tokens"], 1000)
        self.assertEqual(row["output_tokens"], 100)
        self.assertEqual(row["estimated_cost_usd"], "0.004000")
        self.assertEqual(row["status"], "success")
        self.assertEqual(row["decision_changed"], 1)


if __name__ == "__main__":
    unittest.main()
