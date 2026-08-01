from __future__ import annotations

import unittest

from flipradar_agent.identity import DeterministicIdentityNormalizer
from flipradar_agent.workflow.diagnostics import (
    comp_provider_diagnostics,
    identity_status,
    price_source,
    provider_cache_state,
    provider_with_attribute,
    workflow_diagnostics,
)
from flipradar_contracts import Candidate, Money, PriceEvidence


class FakeRecognitionProvider:
    adapter_id = "fake-recognition"
    recognition_mode = "live"
    last_cache_state = "stale_hit"


class FakeCompProvider:
    adapter_id = "fake-comp"
    last_cache_state = "stale_hit"
    last_raw_count = 7
    last_normalized_count = 3
    last_rejected_count = 4
    last_rejection_reasons = ["missing_required_anchor"]


class ProviderWrapper:
    def __init__(self, inner: object) -> None:
        self._inner = inner


def candidate(confidence: float = 0.58) -> Candidate:
    return Candidate(
        item_id="candidate-1",
        display_name="Hot Wheels Ferrari F40",
        condition="carded",
        confidence=confidence,
        identity_anchors=["hot wheels", "ferrari", "f40"],
    )


def active_evidence() -> PriceEvidence:
    return PriceEvidence(
        evidence_kind="active_listing_proxy",
        price_basis="active_asking",
        amount=Money(amount="24.99", currency="USD"),
        source="test-active-provider",
        provider_item_ref="active-1",
        retrieved_at="2026-08-01T12:00:00Z",
        identity_match=0.82,
        provider_operation="shopping-search",
        provider_endpoint="/shopping",
        marketplace="ebay.com",
        source_title="Hot Wheels Ferrari F40",
    )


class WorkflowDiagnosticsTests(unittest.TestCase):
    def test_identity_status_uses_current_confirmation_thresholds(self) -> None:
        self.assertEqual(identity_status([]), "no_candidate")
        self.assertEqual(identity_status([candidate(0.94)]), "confirmed")
        self.assertEqual(identity_status([candidate(0.60)]), "confirmed")
        self.assertEqual(identity_status([candidate(0.59)]), "low_confidence")

    def test_price_source_distinguishes_active_sold_mixed_and_empty(self) -> None:
        active = active_evidence()
        sold = active.model_copy(update={"evidence_kind": "sold_transaction"})

        self.assertEqual(price_source([]), "none")
        self.assertEqual(price_source([active]), "active_listing_proxy")
        self.assertEqual(price_source([sold]), "sold_transaction")
        self.assertEqual(price_source([active, sold]), "mixed")

    def test_provider_diagnostics_walks_inner_wrappers(self) -> None:
        wrapped = ProviderWrapper(FakeCompProvider())

        self.assertIs(provider_with_attribute(wrapped, "last_raw_count"), wrapped._inner)
        self.assertEqual(provider_cache_state(wrapped), "disabled")
        self.assertEqual(
            comp_provider_diagnostics(wrapped),
            {
                "sold_raw_count": 7,
                "sold_accepted_count": 3,
                "sold_rejected_count": 4,
                "sold_rejection_reasons": ["missing_required_anchor"],
            },
        )

    def test_workflow_diagnostics_preserves_runtime_summary_fields(self) -> None:
        diagnostics = workflow_diagnostics(
            state={
                "candidates": [candidate()],
                "evidence": [active_evidence()],
                "identity_normalization": None,
                "candidate_verification": None,
                "evidence_relevance": None,
                "product_identity": None,
                "pricing_query_plan": None,
            },
            recognition=FakeRecognitionProvider(),
            comps=FakeCompProvider(),
            provider_state="retrieved",
            identity_normalizer=DeterministicIdentityNormalizer(),
            provider_selection={
                "requested_recognition_provider": "serper_lens",
                "effective_recognition_provider": "serper_lens",
                "requested_comp_provider": "serper_shopping",
                "effective_comp_provider": "serper_shopping",
            },
        )

        self.assertEqual(diagnostics.provider_state, "retrieved")
        self.assertEqual(diagnostics.recognition_cache_state, "stale_hit")
        self.assertEqual(diagnostics.comp_cache_state, "stale_hit")
        self.assertEqual(diagnostics.ai_identity_status, "low_confidence")
        self.assertEqual(diagnostics.candidate_count, 1)
        self.assertEqual(diagnostics.active_evidence_count, 1)
        self.assertEqual(diagnostics.sold_evidence_count, 0)
        self.assertEqual(diagnostics.price_source, "active_listing_proxy")
        self.assertEqual(diagnostics.sold_raw_count, 7)
        self.assertIn("low_identity_confidence", diagnostics.risk_flags)
        self.assertIn("active_price_only", diagnostics.risk_flags)
        self.assertIn("stale_recognition_cache", diagnostics.risk_flags)
        self.assertIn("stale_comp_cache", diagnostics.risk_flags)
        self.assertEqual(diagnostics.requested_recognition_provider, "serper_lens")
        self.assertEqual(diagnostics.effective_comp_provider, "serper_shopping")


if __name__ == "__main__":
    unittest.main()
