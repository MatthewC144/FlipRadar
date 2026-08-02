from __future__ import annotations

import unittest
from time import monotonic

from flipradar_agent.workflow.progress import (
    ACTIVE_PROGRESS_STATES,
    RESERVED_PROGRESS_STATES,
    TERMINAL_PROGRESS_STATES,
    background_progress_update,
    captured_progress,
    graph_progress,
    graph_node_update,
    is_terminal_progress_state,
    late_sold_sequence,
    progress_from_scan_result,
    scan_result_from_graph_state,
    stage_timing,
)
from flipradar_contracts import (
    DomainError,
    Money,
    PriceInterval,
    ScanRequest,
    ScanResult,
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
        effective_parameters={"input_evidence_count": 3},
        not_sold_history=True,
    )


class WorkflowProgressTests(unittest.TestCase):
    def test_terminal_and_reserved_progress_state_policy_is_explicit(self) -> None:
        self.assertEqual(
            TERMINAL_PROGRESS_STATES,
            frozenset({"completed", "verified", "degraded"}),
        )
        self.assertEqual(RESERVED_PROGRESS_STATES, frozenset({"sold_priced"}))
        self.assertNotIn("sold_priced", ACTIVE_PROGRESS_STATES)
        self.assertTrue(is_terminal_progress_state("completed"))
        self.assertFalse(is_terminal_progress_state("fast_priced"))
        self.assertFalse(is_terminal_progress_state("sold_priced"))

    def test_late_sold_sequence_never_goes_below_minimum_refresh_sequence(self) -> None:
        self.assertEqual(late_sold_sequence(0), 4)
        self.assertEqual(late_sold_sequence(2), 4)
        self.assertEqual(late_sold_sequence(4), 5)

    def test_stage_timing_uses_non_negative_integer_duration(self) -> None:
        timing = stage_timing("recognize_item", monotonic(), "success")

        self.assertEqual(timing.stage, "recognize_item")
        self.assertEqual(timing.status, "success")
        self.assertGreaterEqual(timing.duration_ms, 0)

    def test_captured_progress_projects_initial_snapshot(self) -> None:
        progress = captured_progress(
            scan_request(),
            recognition_mode="demo",
            recognition_adapter="flipradar-demo-recognition-v1",
            diagnostics=diagnostics(),
        )

        self.assertEqual(progress.state, "captured")
        self.assertEqual(progress.sequence, 0)
        self.assertEqual(progress.candidates, [])
        self.assertEqual(progress.evidence, [])
        self.assertEqual(progress.diagnostics.provider_state, "not_started")
        self.assertEqual(progress.trace_summary.lifecycle_phase, "capture")
        self.assertEqual(progress.trace_summary.emitted_by, "scan_service")
        self.assertEqual(progress.trace_summary.state_reason, "frame_captured")
        self.assertFalse(progress.trace_summary.terminal)
        self.assertTrue(progress.updated_at)

    def test_graph_progress_projects_trace_summary_with_terminal_flag(self) -> None:
        progress = graph_progress(
            request=scan_request(),
            recognition_mode="demo",
            recognition_adapter="flipradar-demo-recognition-v1",
            state="verification_pending",
            sequence=3,
            candidates=[],
            evidence=[],
        )

        self.assertEqual(progress.trace_summary.lifecycle_phase, "verification")
        self.assertEqual(progress.trace_summary.emitted_by, "langgraph")
        self.assertEqual(progress.trace_summary.state_reason, "verifier_pending")
        self.assertFalse(progress.trace_summary.terminal)
        self.assertTrue(progress.trace_summary.user_visible)

    def test_graph_node_update_centralizes_timing_append_and_diagnostics(
        self,
    ) -> None:
        existing_timing = StageTiming(
            stage="recognize_item",
            duration_ms=15,
            status="success",
        )
        next_timing = StageTiming(
            stage="calculate_valuation",
            duration_ms=27,
            status="success",
        )

        update = graph_node_update(
            {"timings": [existing_timing]},
            timing=next_timing,
            diagnostics=diagnostics(),
            extra={"warnings": ["Product identity should be manually verified."]},
        )

        self.assertEqual(update["timings"], [existing_timing, next_timing])
        self.assertEqual(update["diagnostics"].provider_state, "not_started")
        self.assertEqual(
            update["warnings"],
            ["Product identity should be manually verified."],
        )

    def test_background_progress_update_centralizes_sequence_timings_and_trace(
        self,
    ) -> None:
        current = captured_progress(
            scan_request(),
            recognition_mode="live",
            recognition_adapter="serper-lens",
            diagnostics=diagnostics(),
        ).model_copy(
            update={
                "sequence": 3,
                "timings": [
                    StageTiming(stage="subject_crop", duration_ms=12, status="success")
                ],
            }
        )
        verify_timing = StageTiming(
            stage="verify_evidence_relevance",
            duration_ms=34,
            status="success",
        )

        update = background_progress_update(
            current,
            state="verified",
            emitted_by="ai_refinement",
            state_reason="ai_refinement_completed",
            timings=[verify_timing],
            extra={"warnings": ["manual verification recommended"]},
        )

        self.assertEqual(update["sequence"], 4)
        self.assertEqual(update["timings"], [*current.timings, verify_timing])
        self.assertEqual(update["warnings"], ["manual verification recommended"])
        self.assertEqual(update["trace_summary"].lifecycle_phase, "verification")
        self.assertEqual(update["trace_summary"].emitted_by, "ai_refinement")
        self.assertEqual(update["trace_summary"].state_reason, "ai_refinement_completed")
        self.assertEqual(update["trace_summary"].parent_sequence, 3)
        self.assertTrue(update["trace_summary"].terminal)
        self.assertTrue(update["updated_at"])

    def test_background_progress_update_allows_reserved_sequence_policy(self) -> None:
        current = captured_progress(
            scan_request(),
            recognition_mode="live",
            recognition_adapter="serper-lens",
            diagnostics=diagnostics(),
        ).model_copy(update={"sequence": 1})

        update = background_progress_update(
            current,
            state="completed",
            emitted_by="late_sold_refresh",
            state_reason="late_sold_completed",
            timings=[],
            sequence=late_sold_sequence(current.sequence),
        )

        self.assertEqual(update["sequence"], 4)
        self.assertEqual(update["trace_summary"].parent_sequence, 1)

    def test_scan_result_projection_maps_complete_and_degraded_statuses(self) -> None:
        base = {
            "scan_id": scan_request().scan_id,
            "execution_mode": "fixture",
            "candidates": [],
            "evidence": [],
            "valuation": None,
            "error": None,
            "warnings": [],
            "timings": [],
            "diagnostics": diagnostics().model_dump(),
            "recognition_mode": "demo",
            "recognition_adapter": "flipradar-demo-recognition-v1",
        }
        complete = progress_from_scan_result(
            ScanResult.model_validate({**base, "status": "complete"}),
            sequence=7,
        )
        degraded = progress_from_scan_result(
            ScanResult.model_validate({**base, "status": "degraded"}),
            sequence=8,
        )

        self.assertEqual(complete.state, "completed")
        self.assertEqual(complete.sequence, 7)
        self.assertEqual(complete.trace_summary.state_reason, "scan_completed")
        self.assertTrue(complete.trace_summary.terminal)
        self.assertEqual(degraded.state, "degraded")
        self.assertEqual(degraded.sequence, 8)
        self.assertEqual(degraded.trace_summary.state_reason, "scan_degraded")
        self.assertTrue(degraded.trace_summary.terminal)

    def test_scan_result_from_graph_state_projects_complete_result(self) -> None:
        result = scan_result_from_graph_state(
            request=scan_request(),
            recognition_mode="live",
            recognition_adapter="serper-lens",
            graph_state={
                "candidates": [],
                "evidence": [],
                "evidence_decisions": [],
                "valuation": valuation_result(),
                "error": None,
                "warnings": ["manual verification recommended"],
                "timings": [
                    StageTiming(
                        stage="calculate_valuation",
                        duration_ms=27,
                        status="success",
                    )
                ],
                "diagnostics": diagnostics(),
            },
        )

        self.assertEqual(result.status, "complete")
        self.assertIsNotNone(result.valuation)
        self.assertEqual(result.warnings, ["manual verification recommended"])
        self.assertEqual(result.trace_summary.lifecycle_phase, "terminal")
        self.assertEqual(result.trace_summary.emitted_by, "langgraph")
        self.assertEqual(result.trace_summary.state_reason, "scan_completed")
        self.assertTrue(result.trace_summary.terminal)

    def test_scan_result_from_graph_state_suppresses_valuation_when_degraded(
        self,
    ) -> None:
        result = scan_result_from_graph_state(
            request=scan_request(),
            recognition_mode="live",
            recognition_adapter="serper-lens",
            graph_state={
                "candidates": [],
                "evidence": [],
                "evidence_decisions": [],
                "valuation": valuation_result(),
                "error": DomainError(
                    code="RECOGNITION_ERROR",
                    message="The recognition provider could not identify this frame.",
                    retryable=True,
                ),
                "warnings": [],
                "timings": [],
                "diagnostics": diagnostics(),
            },
        )

        self.assertEqual(result.status, "degraded")
        self.assertIsNone(result.valuation)
        self.assertEqual(result.error.code, "RECOGNITION_ERROR")
        self.assertEqual(result.trace_summary.state_reason, "scan_degraded")


if __name__ == "__main__":
    unittest.main()
