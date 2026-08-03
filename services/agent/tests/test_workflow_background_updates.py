from __future__ import annotations

import unittest

from flipradar_agent.workflow.background_updates import (
    build_background_progress_update,
    evaluate_background_valuation,
)
from flipradar_agent.workflow.progress import captured_progress
from flipradar_contracts import (
    Money,
    PriceEvidence,
    PriceInterval,
    ScanRequest,
    StageTiming,
    ValuationResult,
    WorkflowDiagnostics,
)


def scan_request() -> ScanRequest:
    return ScanRequest.model_validate(
        {
            "scan_id": "550e8400-e29b-41d4-a716-446655440000",
            "mode": "manual",
            "captured_at": "2026-08-01T12:00:00Z",
            "execution_mode": "fixture",
        }
    )


def diagnostics() -> WorkflowDiagnostics:
    return WorkflowDiagnostics(
        provider_state="not_started",
        recognition_cache_state="disabled",
        comp_cache_state="disabled",
        ai_identity_status="pending",
        ai_identity_summary="Frame captured; AI recognition has not started yet.",
        candidate_count=0,
        evidence_count=0,
        active_evidence_count=0,
        sold_evidence_count=0,
        price_source="none",
        risk_flags=[],
    )


def evidence() -> PriceEvidence:
    return PriceEvidence(
        evidence_kind="active_listing_proxy",
        price_basis="active_asking",
        amount=Money(amount="24.99", currency="USD"),
        source="fixture",
        provider_item_ref="active-1",
        retrieved_at="2026-08-01T12:00:00Z",
        identity_match=0.9,
        provider_operation="fixture",
        provider_endpoint="fixture://active",
        marketplace="DEMO",
        source_title="Hot Wheels Ferrari F40",
    )


def valuation_result() -> ValuationResult:
    return ValuationResult(
        evidence_kind="active_listing_proxy",
        primary_basis="active_asking",
        primary_interval=PriceInterval(
            lower=Money(amount="20.00", currency="USD"),
            center=Money(amount="25.00", currency="USD"),
            upper=Money(amount="30.00", currency="USD"),
            sample_count=3,
        ),
        estimated_net_profit=None,
        max_bid=Money(amount="5.00", currency="USD"),
        overall_confidence=0.6,
        policy_version="test-policy-v1",
        effective_parameters={"input_evidence_count": 1},
        not_sold_history=True,
    )


class PassingPolicy:
    def evaluate(
        self,
        evidence: list[PriceEvidence],
        *,
        identification_confidence: float,
        contemplated_bid: Money | None,
    ) -> ValuationResult:
        self.last_evidence = evidence
        self.last_identification_confidence = identification_confidence
        self.last_contemplated_bid = contemplated_bid
        return valuation_result()


class FailingPolicy:
    def evaluate(
        self,
        evidence: list[PriceEvidence],
        *,
        identification_confidence: float,
        contemplated_bid: Money | None,
    ) -> ValuationResult:
        raise RuntimeError("valuation failed")


class WorkflowBackgroundUpdatesTests(unittest.TestCase):
    def test_evaluate_background_valuation_returns_success_timing(self) -> None:
        policy = PassingPolicy()
        bid = Money(amount="4.00", currency="USD")

        attempt = evaluate_background_valuation(
            policy=policy,
            evidence=[evidence()],
            identification_confidence=0.72,
            contemplated_bid=bid,
        )

        self.assertIsNone(attempt.error)
        self.assertIsNotNone(attempt.valuation)
        self.assertEqual(attempt.timing.stage, "calculate_valuation")
        self.assertEqual(attempt.timing.status, "success")
        self.assertEqual(policy.last_identification_confidence, 0.72)
        self.assertEqual(policy.last_contemplated_bid, bid)

    def test_evaluate_background_valuation_returns_error_timing(self) -> None:
        attempt = evaluate_background_valuation(
            policy=FailingPolicy(),
            evidence=[evidence()],
            identification_confidence=0.72,
            contemplated_bid=None,
        )

        self.assertIsNone(attempt.valuation)
        self.assertIsInstance(attempt.error, RuntimeError)
        self.assertEqual(attempt.timing.stage, "calculate_valuation")
        self.assertEqual(attempt.timing.status, "error")

    def test_build_background_progress_update_projects_and_model_copies(self) -> None:
        current = captured_progress(
            scan_request(),
            recognition_mode="live",
            recognition_adapter="serper-lens",
            diagnostics=diagnostics(),
        ).model_copy(update={"sequence": 2})
        timing = StageTiming(
            stage="verify_evidence_relevance",
            duration_ms=34,
            status="success",
        )

        progress = build_background_progress_update(
            current,
            state="verified",
            emitted_by="ai_refinement",
            state_reason="ai_refinement_completed",
            timings=[timing],
            extra={"warnings": ["manual verification recommended"]},
        )

        self.assertEqual(progress.sequence, 3)
        self.assertEqual(progress.timings, [timing])
        self.assertEqual(progress.warnings, ["manual verification recommended"])
        self.assertEqual(progress.trace_summary.emitted_by, "ai_refinement")
        self.assertEqual(progress.trace_summary.parent_sequence, 2)
        self.assertTrue(progress.updated_at)


if __name__ == "__main__":
    unittest.main()
