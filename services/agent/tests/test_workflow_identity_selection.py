from __future__ import annotations

import unittest

from flipradar_agent.identity import DeterministicIdentityNormalizer
from flipradar_agent.identity import IdentityNormalizationResult
from flipradar_agent.workflow.identity_selection import select_identity_for_pricing
from flipradar_contracts import Candidate


class FailingNormalizer:
    adapter_id = "failing-normalizer"

    def normalize(self, candidate_name: str) -> IdentityNormalizationResult:
        raise RuntimeError("normalizer unavailable")


def candidate(item_id: str, display_name: str, confidence: float = 0.42) -> Candidate:
    return Candidate(
        item_id=item_id,
        display_name=display_name,
        condition="carded",
        confidence=confidence,
    )


class WorkflowIdentitySelectionTests(unittest.TestCase):
    def test_live_selection_skips_blocked_generic_top_candidate(self) -> None:
        selection = select_identity_for_pricing(
            candidates=[
                candidate(
                    "generic-datsun",
                    "Hot Wheels Datsun Diecast Trucks for sale",
                    0.4235,
                ),
                candidate("specific-datsun-620", "Hot Wheels Datsun 620", 0.62),
            ],
            identity_normalizer=DeterministicIdentityNormalizer(),
            recognition_mode="live",
            existing_warnings=["pre-existing-warning"],
        )

        self.assertEqual(selection.selected_index, 1)
        self.assertEqual(selection.candidates[0].item_id, "specific-datsun-620")
        self.assertEqual(selection.product_identity.casting, "Datsun 620")
        self.assertEqual(
            selection.pricing_query_plan.primary_query,
            "hot wheels datsun 620",
        )
        self.assertTrue(selection.identity_gate.pricing_allowed)
        self.assertEqual(selection.timing_status, "success")
        self.assertIn("pre-existing-warning", selection.warnings)
        self.assertIn(
            "Top Lens result was blocked by identity gate; pricing candidate was selected from another Lens result.",
            selection.warnings,
        )

    def test_live_selection_skips_unsupported_miniauto_for_specific_hot_wheels(self) -> None:
        selection = select_identity_for_pricing(
            candidates=[
                candidate("generic-miniauto", "1977 – MiniAuto", 0.1779),
                candidate("generic-ford-set", "FORD Set Assortment 10 Pieces, Various", 0.1779),
                candidate(
                    "specific-pantera",
                    "2022 Hot Wheels Boulevard #110 De Tomaso Pantera Gruppo 4 Yellow",
                    0.2244,
                ),
            ],
            identity_normalizer=DeterministicIdentityNormalizer(),
            recognition_mode="live",
        )

        self.assertEqual(selection.selected_index, 2)
        self.assertEqual(selection.candidates[0].item_id, "specific-pantera")
        self.assertEqual(selection.product_identity.casting, "De Tomaso Pantera Gruppo 4")
        self.assertEqual(selection.product_identity.series, "Boulevard")
        self.assertEqual(
            selection.pricing_query_plan.primary_query,
            "hot wheels de tomaso pantera gruppo 4 yellow 2022 boulevard",
        )
        self.assertIn("Boulevard", selection.pricing_query_plan.optional_anchors)
        self.assertIn("Yellow", selection.pricing_query_plan.optional_anchors)
        self.assertTrue(selection.identity_gate.pricing_allowed)

    def test_live_selection_skips_set_page_for_specific_single_candidate(self) -> None:
        selection = select_identity_for_pricing(
            candidates=[
                candidate(
                    "premium-set-page",
                    "HOT WHEELS DIE CAST PREMIUM SET DEUTSCHLAND DESIGN SET INC PORSCHE AUDI MERCEDES",
                    0.2191,
                ),
                candidate(
                    "specific-sprinter",
                    "Hot Wheels Mercedes Benz Sprinter HCJ96 Deutschland Design Premium",
                    0.1872,
                ),
            ],
            identity_normalizer=DeterministicIdentityNormalizer(),
            recognition_mode="live",
        )

        self.assertEqual(selection.selected_index, 1)
        self.assertEqual(selection.candidates[0].item_id, "specific-sprinter")
        self.assertIn("sprinter", selection.pricing_query_plan.primary_query)
        self.assertIn("deutschland design", selection.pricing_query_plan.primary_query)
        self.assertTrue(selection.identity_gate.pricing_allowed)
        self.assertIn(
            "Identity gate: candidate lot or set",
            selection.warnings,
        )

    def test_live_selection_borrows_safe_series_context_from_blocked_set_candidate(
        self,
    ) -> None:
        selection = select_identity_for_pricing(
            candidates=[
                candidate(
                    "premium-set-page",
                    "HOT WHEELS DIE CAST PREMIUM SET DEUTSCHLAND DESIGN SET INC PORSCHE AUDI MERCEDES",
                    0.2191,
                ),
                candidate(
                    "specific-sprinter",
                    (
                        "Hot Wheels Mercedes Benz Sprinter HCJ96 – Crazy 4 Diecasts | "
                        "Buy Diecast Cars Online India"
                    ),
                    0.1872,
                ),
            ],
            identity_normalizer=DeterministicIdentityNormalizer(),
            recognition_mode="live",
        )

        self.assertEqual(selection.selected_index, 1)
        self.assertEqual(selection.candidates[0].item_id, "specific-sprinter")
        self.assertEqual(selection.product_identity.casting, "Mercedes Benz Sprinter HCJ96")
        self.assertEqual(selection.product_identity.series, "Deutschland Design")
        self.assertEqual(selection.product_identity.rarity_variant, "Premium")
        self.assertIn("sprinter", selection.pricing_query_plan.primary_query)
        self.assertIn("deutschland design", selection.pricing_query_plan.primary_query)
        self.assertIn("premium", selection.pricing_query_plan.primary_query)

    def test_live_selection_skips_unspun_custom_candidate_for_stock_candidate(self) -> None:
        selection = select_identity_for_pricing(
            candidates=[
                candidate(
                    "unspun-custom",
                    "2026 Hot Wheels '83 Chevy Silverado Un-Spun with Real Riders Wheels",
                    0.2931,
                ),
                candidate(
                    "stock-black-widow",
                    "Hot Wheels 2026 - 83 Chevy Silverado Black Widow Exhaust Truckin Along 3/5",
                    0.1715,
                ),
            ],
            identity_normalizer=DeterministicIdentityNormalizer(),
            recognition_mode="live",
        )

        self.assertEqual(selection.selected_index, 1)
        self.assertEqual(selection.candidates[0].item_id, "stock-black-widow")
        self.assertIn("83 chevy silverado", selection.pricing_query_plan.primary_query)
        self.assertNotIn("un spun", selection.pricing_query_plan.primary_query)
        self.assertTrue(selection.identity_gate.pricing_allowed)
        self.assertIn(
            "Identity gate: candidate custom or modified",
            selection.warnings,
        )

    def test_live_selection_keeps_simple_lot_title_as_identity_source(self) -> None:
        selection = select_identity_for_pricing(
            candidates=[
                candidate(
                    "lot-but-specific",
                    "2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC_02 EV | Lot Of 2 - NEW",
                    0.2931,
                ),
                candidate(
                    "generic-reseller",
                    "1099/- || NISSAN LEAF NISMO RC_02 TREASURE HUNT [TH] - HOT WHEELS – RIOWHEELS",
                    0.1715,
                ),
            ],
            identity_normalizer=DeterministicIdentityNormalizer(),
            recognition_mode="live",
        )

        self.assertEqual(selection.selected_index, 0)
        self.assertEqual(selection.candidates[0].item_id, "lot-but-specific")
        self.assertIn("nissan leaf nismo rc 02", selection.pricing_query_plan.primary_query)
        self.assertIn("treasure hunt", selection.pricing_query_plan.primary_query)
        self.assertNotIn("lot", selection.pricing_query_plan.primary_query)
        self.assertTrue(selection.identity_gate.pricing_allowed)

    def test_demo_selection_bypasses_identity_gate(self) -> None:
        selection = select_identity_for_pricing(
            candidates=[
                candidate("generic-datsun", "Hot Wheels Datsun Diecast Trucks for sale")
            ],
            identity_normalizer=DeterministicIdentityNormalizer(),
            recognition_mode="demo",
        )

        self.assertEqual(selection.selected_index, 0)
        self.assertEqual(selection.candidates[0].item_id, "generic-datsun")
        self.assertIsNone(selection.identity_gate)
        self.assertNotIn(
            "Top Lens result was blocked by identity gate; pricing candidate was selected from another Lens result.",
            selection.warnings,
        )

    def test_selection_uses_deterministic_fallback_when_normalizer_fails(self) -> None:
        selection = select_identity_for_pricing(
            candidates=[candidate("ferrari-f40", "Hot Wheels Ferrari F40", 0.72)],
            identity_normalizer=FailingNormalizer(),
            recognition_mode="live",
        )

        self.assertEqual(selection.selected_index, 0)
        self.assertEqual(selection.timing_status, "error")
        self.assertEqual(
            selection.identity_normalization.provider_id,
            "deterministic-identity-normalizer-v1",
        )
        self.assertEqual(
            selection.pricing_query_plan.primary_query,
            "hot wheels ferrari f40",
        )
        self.assertIn(
            "Identity normalization provider failed; deterministic pricing keyword was used.",
            selection.warnings,
        )

    def test_selection_requires_at_least_one_candidate(self) -> None:
        with self.assertRaises(ValueError):
            select_identity_for_pricing(
                candidates=[],
                identity_normalizer=DeterministicIdentityNormalizer(),
                recognition_mode="live",
            )


if __name__ == "__main__":
    unittest.main()
