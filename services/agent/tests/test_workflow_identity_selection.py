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
