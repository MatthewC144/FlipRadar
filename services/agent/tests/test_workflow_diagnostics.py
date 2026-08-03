from __future__ import annotations

import unittest

from flipradar_agent.identity import DeterministicIdentityNormalizer
from flipradar_agent.workflow.diagnostics import (
    append_unique_risk_flags,
    comp_provider_diagnostics,
    evidence_diagnostics_summary,
    evidence_diagnostics_update,
    identity_status,
    price_source,
    provider_cache_state,
    provider_with_attribute,
    rejected_evidence_summary,
    workflow_diagnostics,
)
from flipradar_contracts import Candidate, EvidenceDecision, Money, PriceEvidence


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


def evidence_decision(
    *,
    accepted: bool,
    evidence_id: str = "evidence-1",
    rejection_reasons: list[str] | None = None,
) -> EvidenceDecision:
    return EvidenceDecision(
        evidence_id=evidence_id,
        accepted=accepted,
        relevance_score=1.0 if accepted else 0.0,
        matched_anchors=[],
        missing_anchors=[],
        conflicting_fields=[],
        rejection_reasons=list(rejection_reasons or []),
        risk_flags=[],
        verifier_provider="test-verifier",
        verifier_version="test-verifier-v1",
        evidence_kind="active_listing_proxy",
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

    def test_evidence_diagnostics_summary_counts_source_and_active_only(self) -> None:
        active = active_evidence()
        sold = active.model_copy(update={"evidence_kind": "sold_transaction"})

        active_summary = evidence_diagnostics_summary([active])
        self.assertEqual(active_summary.evidence_count, 1)
        self.assertEqual(active_summary.active_evidence_count, 1)
        self.assertEqual(active_summary.sold_evidence_count, 0)
        self.assertEqual(active_summary.price_source, "active_listing_proxy")
        self.assertTrue(active_summary.active_price_only)

        mixed_summary = evidence_diagnostics_summary([active, sold])
        self.assertEqual(mixed_summary.evidence_count, 2)
        self.assertEqual(mixed_summary.active_evidence_count, 1)
        self.assertEqual(mixed_summary.sold_evidence_count, 1)
        self.assertEqual(mixed_summary.price_source, "mixed")
        self.assertFalse(mixed_summary.active_price_only)

    def test_append_unique_risk_flags_deduplicates_and_caps(self) -> None:
        flags = append_unique_risk_flags(
            ["existing", "active_price_only"],
            "active_price_only",
            None,
            "stale_comp_cache",
            "f1",
            "f2",
            "f3",
            "f4",
            "f5",
            "f6",
            "f7",
        )

        self.assertEqual(
            flags,
            [
                "existing",
                "active_price_only",
                "stale_comp_cache",
                "f1",
                "f2",
                "f3",
                "f4",
                "f5",
            ],
        )

    def test_rejected_evidence_summary_counts_and_deduplicates_reasons(self) -> None:
        rejected_count, reasons = rejected_evidence_summary(
            [
                evidence_decision(accepted=True, evidence_id="accepted"),
                evidence_decision(
                    accepted=False,
                    evidence_id="rejected-1",
                    rejection_reasons=["missing_anchor", "price_outlier"],
                ),
                evidence_decision(
                    accepted=False,
                    evidence_id="rejected-2",
                    rejection_reasons=["missing_anchor", "wrong_scale"],
                ),
            ]
        )

        self.assertEqual(rejected_count, 2)
        self.assertEqual(reasons, ["missing_anchor", "price_outlier", "wrong_scale"])

    def test_evidence_diagnostics_update_projects_decision_counts(self) -> None:
        active = active_evidence()
        update = evidence_diagnostics_update(
            [active],
            [
                evidence_decision(accepted=True, evidence_id="accepted"),
                evidence_decision(
                    accepted=False,
                    evidence_id="rejected",
                    rejection_reasons=["wrong_casting"],
                ),
            ],
        )

        self.assertEqual(
            update,
            {
                "evidence_count": 1,
                "active_evidence_count": 1,
                "sold_evidence_count": 0,
                "price_source": "active_listing_proxy",
                "evidence_raw_count": 2,
                "evidence_accepted_count": 1,
                "evidence_rejected_count": 1,
                "evidence_rejection_reasons": ["wrong_casting"],
            },
        )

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
