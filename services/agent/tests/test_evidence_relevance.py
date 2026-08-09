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
    VerificationRoutingDecisionStore,
    ai_trace_context,
)
from flipradar_agent.evidence_relevance import (
    ConditionalEvidenceRelevanceVerifier,
    DeterministicEvidenceRelevanceVerifier,
    EvidenceRelevanceResult,
    OpenAIEvidenceRelevanceVerifier,
)
from flipradar_agent.storage import AgentStorage
from flipradar_contracts import Money, PriceEvidence


def evidence(
    title: str,
    *,
    identity_match: float = 0.95,
    reference: str = "item",
    amount: str = "12.00",
) -> PriceEvidence:
    return PriceEvidence(
        evidence_kind="active_listing_proxy",
        price_basis="active_asking",
        amount=Money(amount=amount, currency="USD"),
        source="serper_google_shopping",
        provider_item_ref=reference,
        retrieved_at="2026-07-21T00:00:00Z",
        identity_match=identity_match,
        provider_operation="shopping",
        provider_endpoint="/shopping",
        marketplace="google.serper.dev/shopping",
        source_title=title,
    )


class RecordingEvidenceRelevanceVerifier:
    adapter_id = "recording-evidence-relevance-v1"

    def __init__(self) -> None:
        self.calls: list[tuple[str | None, list[PriceEvidence]]] = []

    def verify(
        self,
        *,
        normalized_identity: str | None,
        evidence: list[PriceEvidence],
    ) -> EvidenceRelevanceResult:
        self.calls.append((normalized_identity, evidence))
        return DeterministicEvidenceRelevanceVerifier().verify(
            normalized_identity=normalized_identity,
            evidence=evidence,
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


class ConditionalEvidenceRelevanceVerifierTests(unittest.TestCase):
    def test_clean_evidence_does_not_call_delegate(self) -> None:
        delegate = RecordingEvidenceRelevanceVerifier()
        verifier = ConditionalEvidenceRelevanceVerifier(delegate=delegate)

        result = verifier.verify(
            normalized_identity="hot wheels honda civic type r",
            evidence=[
                evidence(
                    "Hot Wheels Honda Civic Type R Silver Series",
                    amount="8.00",
                    reference="clean",
                )
            ],
        )

        self.assertEqual(result.provider_id, "deterministic-evidence-relevance-v1")
        self.assertEqual(result.accepted_count, 1)
        self.assertEqual(delegate.calls, [])

    def test_accepted_risky_evidence_calls_delegate(self) -> None:
        delegate = RecordingEvidenceRelevanceVerifier()
        verifier = ConditionalEvidenceRelevanceVerifier(delegate=delegate)

        result = verifier.verify(
            normalized_identity="hot wheels premium godzilla nissan skyline gt-r bnr34",
            evidence=[
                evidence(
                    "Hot Wheels Premium Godzilla Nissan Skyline GT-R BNR34 Pop Culture",
                    amount="129.99",
                    reference="risky",
                )
            ],
        )

        self.assertEqual(result.provider_id, "deterministic-evidence-relevance-v1")
        self.assertEqual(result.accepted_count, 1)
        self.assertEqual(len(delegate.calls), 1)
        normalized_identity, delegated_evidence = delegate.calls[0]
        self.assertEqual(
            normalized_identity,
            "hot wheels premium godzilla nissan skyline gt-r bnr34",
        )
        self.assertEqual(delegated_evidence[0].provider_item_ref, "risky")

    def test_conditional_openai_records_routing_and_invocation_trace(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={
                    "output_text": json.dumps(
                        {
                            "decisions": [
                                {
                                    "provider_item_ref": "risky",
                                    "accepted": True,
                                    "rejection_reasons": [],
                                    "risk_flags": [
                                        "high_active_asking_supported_by_identity_signal"
                                    ],
                                }
                            ]
                        }
                    ),
                    "usage": {
                        "input_tokens": 2000,
                        "output_tokens": 200,
                        "total_tokens": 2200,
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
                    model="test-evidence-model",
                    pricing_version="test-pricing",
                    input_token_price_per_million_usd="2.50",
                    output_token_price_per_million_usd="15.00",
                    effective_at="2026-08-04T00:00:00Z",
                )
            )
            openai_verifier = OpenAIEvidenceRelevanceVerifier(
                api_key="test-key",
                model="test-evidence-model",
                client=httpx.Client(transport=httpx.MockTransport(handler)),
                trace_store=AIInvocationTraceStore(storage),
                pricing_store=pricing_store,
                cost_calculator=AICostCalculator(),
            )
            verifier = ConditionalEvidenceRelevanceVerifier(
                delegate=openai_verifier,
                routing_store=VerificationRoutingDecisionStore(storage),
            )

            with ai_trace_context(scan_id="scan-evidence"):
                result = verifier.verify(
                    normalized_identity=(
                        "hot wheels premium godzilla nissan skyline gt-r bnr34"
                    ),
                    evidence=[
                        evidence(
                            "Hot Wheels Premium Godzilla Nissan Skyline GT-R BNR34",
                            amount="129.99",
                            reference="risky",
                        )
                    ],
                )

            with storage.connect() as connection:
                routing = connection.execute(
                    "SELECT * FROM verification_routing_decisions"
                ).fetchone()
                trace = connection.execute(
                    "SELECT * FROM ai_invocation_traces"
                ).fetchone()

        self.assertEqual(result.provider_id, "openai-evidence-relevance-v1")
        self.assertIsNotNone(routing)
        self.assertEqual(routing["scan_id"], "scan-evidence")
        self.assertEqual(routing["action"], "evidence_verify")
        self.assertIn("high_value_item", routing["reason_codes_json"])
        self.assertIsNotNone(trace)
        self.assertEqual(trace["scan_id"], "scan-evidence")
        self.assertEqual(trace["task_type"], "evidence_verification")
        self.assertEqual(trace["routing_decision_id"], routing["id"])
        self.assertEqual(trace["input_tokens"], 2000)
        self.assertEqual(trace["output_tokens"], 200)
        self.assertEqual(trace["estimated_cost_usd"], "0.008000")
        self.assertEqual(trace["status"], "success")

    def test_rejects_extreme_active_asking_for_non_rare_single_item(self) -> None:
        verifier = DeterministicEvidenceRelevanceVerifier()

        result = verifier.verify(
            normalized_identity="hot wheels kowloon d hypervan hw metro",
            evidence=[
                evidence(
                    "Hot Wheels Kowloon'd Hypervan HW Metro",
                    amount="6.00",
                    reference="normal-mainline",
                ),
                evidence(
                    "2024 Hot Wheels Kowloon'd Hypervan HW Metro",
                    amount="7.00",
                    reference="normal-mainline-two",
                ),
                evidence(
                    "Hot Wheels 2024 Kowloon'd Hypervan HW Metro",
                    amount="8.00",
                    reference="normal-mainline-three",
                ),
                evidence(
                    "Hot Wheels Kowloon'd Hypervan *2034226546682",
                    amount="320.90",
                    reference="extreme-mainline",
                ),
            ],
        )

        self.assertEqual(result.accepted_count, 3)
        self.assertEqual(
            [item.provider_item_ref for item in result.accepted_evidence],
            ["normal-mainline", "normal-mainline-two", "normal-mainline-three"],
        )
        self.assertEqual(result.rejected_count, 1)
        self.assertIn(
            "active_asking_relative_outlier_without_support",
            result.rejection_reasons,
        )

    def test_flags_but_accepts_high_active_asking_when_peer_context_is_missing(
        self,
    ) -> None:
        verifier = DeterministicEvidenceRelevanceVerifier()

        result = verifier.verify(
            normalized_identity="hot wheels godzilla premium nissan skyline",
            evidence=[
                evidence(
                    "Hot Wheels Premium Godzilla Nissan Skyline",
                    amount="125.00",
                    reference="godzilla",
                )
            ],
        )

        self.assertEqual(result.accepted_count, 1)
        self.assertEqual(result.rejected_count, 0)
        decision = result.decisions(
            [
                evidence(
                    "Hot Wheels Premium Godzilla Nissan Skyline",
                    amount="125.00",
                    reference="godzilla",
                )
            ]
        )[0]
        self.assertIn(
            "high_active_asking_supported_by_identity_signal",
            decision.risk_flags or [],
        )

    def test_allows_extreme_active_asking_for_high_value_variant(self) -> None:
        verifier = DeterministicEvidenceRelevanceVerifier()

        result = verifier.verify(
            normalized_identity="hot wheels cadillac cien super treasure hunt",
            evidence=[
                evidence(
                    "2004 Hot Wheels Cadillac Cien Super Treasure Hunt",
                    amount="149.00",
                    reference="sth",
                )
            ],
        )

        self.assertEqual(result.accepted_count, 1)
        self.assertEqual(result.rejected_count, 0)
        decision = result.decisions(
            [
                evidence(
                    "2004 Hot Wheels Cadillac Cien Super Treasure Hunt",
                    amount="149.00",
                    reference="sth",
                )
            ]
        )[0]
        self.assertIn(
            "high_active_asking_supported_by_identity_signal",
            decision.risk_flags or [],
        )

    def test_rejects_high_active_asking_variant_signal_missing_from_identity(
        self,
    ) -> None:
        verifier = DeterministicEvidenceRelevanceVerifier()

        result = verifier.verify(
            normalized_identity="hot wheels 55 chevy bel air gasser",
            evidence=[
                evidence(
                    "Hot Wheels '55 Chevy Bel Air Gasser - RLC (2015)",
                    amount="1500.00",
                    reference="rlc-title-only",
                )
            ],
        )

        self.assertEqual(result.accepted_count, 0)
        self.assertEqual(result.rejected_count, 1)
        self.assertIn(
            "high_active_asking_variant_signal_not_in_identity",
            result.rejection_reasons,
        )

    def test_rejects_high_active_asking_with_distinctive_identity_gap(self) -> None:
        verifier = DeterministicEvidenceRelevanceVerifier()

        result = verifier.verify(
            normalized_identity="hot wheels 55 chevy bel air gasser",
            evidence=[
                evidence(
                    "Hot Wheels RLC Gasser",
                    amount="1500.00",
                    identity_match=0.96,
                    reference="too-generic-high-price",
                )
            ],
        )

        self.assertEqual(result.accepted_count, 0)
        self.assertIn(
            "high_active_asking_distinctive_identity_gap",
            result.rejection_reasons,
        )

    def test_accepts_supported_high_active_asking_with_risk_flag(self) -> None:
        verifier = DeterministicEvidenceRelevanceVerifier()
        cases = [
            (
                "hot wheels premium godzilla nissan skyline gt-r bnr34",
                "Hot Wheels Premium Godzilla Nissan Skyline GT-R BNR34 Pop Culture",
            ),
            (
                "hot wheels rlc 1990 chevy 454 ss",
                "Hot Wheels RLC Exclusive 1990 Chevy 454 SS",
            ),
            (
                "hot wheels datsun 510 convention exclusive",
                "Hot Wheels Datsun 510 Collector Convention Exclusive",
            ),
            (
                "hot wheels ferrari f40 collector edition",
                "Hot Wheels Ferrari F40 Collector Edition Red Card",
            ),
            (
                "hot wheels custom 62 chevy pickup premium",
                "Hot Wheels Premium Custom '62 Chevy Pickup Real Riders",
            ),
            (
                "hot wheels 83 chevy silverado super treasure hunt",
                "Hot Wheels '83 Chevy Silverado Super Treasure Hunt STH",
            ),
            (
                "hot wheels toyota supra fast and furious premium",
                "Hot Wheels Fast & Furious Toyota Supra Premium Real Riders",
            ),
            (
                "hot wheels rwb porsche boulevard",
                "Hot Wheels Boulevard RWB Porsche Real Riders",
            ),
            (
                "hot wheels elite 64 lamborghini aventador",
                "Hot Wheels Elite 64 Lamborghini Aventador Collector Vehicle",
            ),
            (
                "hot wheels team transport nissan skyline gt-r",
                "Hot Wheels Team Transport Nissan Skyline GT-R BNR32 & Sakura Sprinter",
            ),
        ]

        for index, (identity, title) in enumerate(cases):
            with self.subTest(title=title):
                result = verifier.verify(
                    normalized_identity=identity,
                    evidence=[
                        evidence(
                            title,
                            amount="129.99",
                            reference=f"supported-high-{index}",
                        )
                    ],
                )

                self.assertEqual(result.accepted_count, 1)
                decision = result.decisions(
                    [
                        evidence(
                            title,
                            amount="129.99",
                            reference=f"supported-high-{index}",
                        )
                    ]
                )[0]
                self.assertIn(
                    "high_active_asking_supported_by_identity_signal",
                    decision.risk_flags or [],
                )

    def test_rejects_unsupported_high_active_asking_relative_outliers(self) -> None:
        verifier = DeterministicEvidenceRelevanceVerifier()
        cases = [
            (
                "hot wheels kowloon d hypervan hw metro",
                "Hot Wheels Kowloon'd Hypervan *2034226546682",
            ),
            (
                "hot wheels 1985 honda cr-x yellow",
                "Hot Wheels 1985 Honda Cr-x Zamac 2026",
            ),
            (
                "hot wheels mini truck low n cool",
                "Hot Wheels Low 'N Cool Series Mini Truck Blue Card",
            ),
            (
                "1996 hot wheels haulers telephone maintenance truck",
                "1996 Hot Wheels Haulers Telephone Maintenance Truck",
            ),
            (
                "hot wheels 2008 rockster green mainline",
                "Hot Wheels 2008 Rockster Green Mainline",
            ),
            (
                "hot wheels 85 honda city turbo ii black",
                "Hot Wheels 1985 Honda City Turbo II Black Compact Kings",
            ),
            (
                "hot wheels volvo 850 estate hw race day",
                "Hot Wheels Volvo 850 Estate HW Race Day White Loose",
            ),
            (
                "hot wheels 2020 ram 1500 rebel hw rescue",
                "2020 Ram 1500 Rebel - HW Rescue - Hot Wheels",
            ),
            (
                "hot wheels mighty k surf skate shop kei truck",
                "Hot Wheels Mighty K Surf & Skate Shop Kei Truck",
            ),
            (
                "hot wheels aston martin valhalla concept exotix",
                "2020 Hot Wheels Premium Red Aston Martin Valhalla Concept 3/5 Exotix",
            ),
        ]

        for index, (identity, title) in enumerate(cases):
            with self.subTest(title=title):
                result = verifier.verify(
                    normalized_identity=identity,
                    evidence=[
                        evidence(
                            identity,
                            amount="5.00",
                            reference=f"peer-a-{index}",
                        ),
                        evidence(
                            identity,
                            amount="7.00",
                            reference=f"peer-b-{index}",
                        ),
                        evidence(
                            identity,
                            amount="9.00",
                            reference=f"peer-c-{index}",
                        ),
                        evidence(
                            title,
                            amount="160.00",
                            reference=f"unsupported-high-{index}",
                        ),
                    ],
                )

                rejected = [
                    item
                    for item in result.items
                    if item.provider_item_ref == f"unsupported-high-{index}"
                ][0]
                self.assertFalse(rejected.accepted)
                self.assertIn(
                    "active_asking_relative_outlier_without_support",
                    rejected.rejection_reasons,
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
                evidence(
                    "HOT WHEELS Premium Car Culture WILD TERRAIN 1 - 5 Full Set NOC Mattel 2020",
                    reference="full-set",
                ),
                evidence(
                    "Hot Wheels 10-Pack, Set of 10 Toy Trucks in 1:64 Scale",
                    reference="ten-pack",
                ),
                evidence(
                    "Two Hot Wheels Haulers Telephone Maintenance Bucket Trucks",
                    reference="two-trucks",
                ),
            ],
        )

        self.assertEqual(result.accepted_count, 1)
        self.assertEqual(result.accepted_evidence[0].provider_item_ref, "single")
        self.assertEqual(result.rejected_count, 6)
        self.assertIn(
            "marketplace_listing_form_ineligible",
            result.rejection_reasons,
        )

    def test_rejects_condition_parts_and_customized_listing_forms(self) -> None:
        verifier = DeterministicEvidenceRelevanceVerifier()

        result = verifier.verify(
            normalized_identity="hot wheels custom 62 chevy pickup premium",
            evidence=[
                evidence(
                    "Hot Wheels Premium Custom '62 Chevy Pickup Real Riders",
                    reference="casting-custom-is-ok",
                ),
                evidence(
                    "Hot Wheels Custom '62 Chevy Pickup Repainted Wheel Swap",
                    reference="repaint-wheel-swap",
                ),
                evidence(
                    "Hot Wheels Custom '62 Chevy Pickup Parts Only",
                    reference="parts-only",
                ),
                evidence(
                    "Hot Wheels Custom '62 Chevy Pickup Cracked Blister",
                    reference="cracked-blister",
                ),
                evidence(
                    "Hot Wheels Custom '62 Chevy Pickup Loose",
                    reference="loose",
                ),
            ],
        )

        self.assertEqual(result.accepted_count, 1)
        self.assertEqual(
            result.accepted_evidence[0].provider_item_ref,
            "casting-custom-is-ok",
        )
        self.assertEqual(result.rejected_count, 4)
        self.assertIn(
            "marketplace_listing_form_ineligible",
            result.rejection_reasons,
        )

    def test_rejects_nft_and_redemption_evidence_for_physical_carded_scan(
        self,
    ) -> None:
        verifier = DeterministicEvidenceRelevanceVerifier()

        result = verifier.verify(
            normalized_identity="2013 hot wheels bad to the blade treasure hunt 124/250",
            evidence=[
                evidence(
                    "Hot Wheels Bad To The Blade 124/250 Treasure Hunt 2013 Mainline A",
                    reference="single-carded",
                ),
                evidence(
                    "Bad to the Blade - NFT series 31",
                    reference="nft-series",
                ),
                evidence(
                    "HOT WHEELS NFTH SERIES PHYSICAL REDEMPTION BAD TO THE BLADE series 3",
                    reference="nfth-redemption",
                ),
                evidence(
                    "Hot Wheels NFT Garage S3 BAD TO THE BLADE! Physical Car!!",
                    reference="nft-garage-physical",
                ),
                evidence(
                    "Hot Wheels 2013 Rlc Treasure Hunt Set (15)",
                    reference="rlc-set-15",
                ),
                evidence(
                    "2 Hot Wheels 2013 Treasure Hunts Factory Sealed: Bad To The Blade,",
                    reference="two-treasure-hunts",
                ),
                evidence(
                    "Mcdonald's Happy Meal Toys 2013 Team Hot Wheels 5 Bad To The Blade Nip",
                    reference="happy-meal-toy",
                ),
            ],
        )

        self.assertEqual(result.accepted_count, 1)
        self.assertEqual(
            result.accepted_evidence[0].provider_item_ref,
            "single-carded",
        )
        self.assertEqual(result.rejected_count, 6)
        self.assertIn(
            "marketplace_listing_form_ineligible",
            result.rejection_reasons,
        )

    def test_rejects_cross_casting_treasure_hunt_matches(self) -> None:
        verifier = DeterministicEvidenceRelevanceVerifier()

        result = verifier.verify(
            normalized_identity="2013 hot wheels bad to the blade treasure hunt",
            evidence=[
                evidence(
                    "Hot Wheels Bad To The Blade 124/250 Treasure Hunt 2013 Mainline A",
                    reference="bad-to-the-blade",
                ),
                evidence(
                    "Hot Wheels 2013 Hot Wheels Chevy Camaro SE 143/250 - Treasure Hunt - 2020",
                    reference="chevy-camaro",
                    identity_match=0.60,
                ),
                evidence(
                    "TREASURE HUNT - Bread Box (Hwps) (regular card) - Hot Wheels HW City - 2013 (41/250)",
                    reference="bread-box",
                    identity_match=0.60,
                ),
                evidence(
                    "Hot Wheels 2013 Chicane Silver & Red HW Race #162/250 Treasure Hunt (T-B)",
                    reference="chicane",
                    identity_match=0.60,
                ),
                evidence(
                    "Hot Wheels 2013 Treasure Hunt 124 Bad To The Bone Black/blue",
                    reference="bad-to-the-bone",
                    identity_match=0.80,
                ),
            ],
        )

        self.assertEqual(result.accepted_count, 1)
        self.assertEqual(
            result.accepted_evidence[0].provider_item_ref,
            "bad-to-the-blade",
        )
        self.assertEqual(result.rejected_count, 4)
        self.assertIn(
            "distinctive_identity_tokens_missing",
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
