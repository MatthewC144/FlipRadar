from __future__ import annotations

import unittest
from time import monotonic

from flipradar_agent.workflow.progress import (
    ACTIVE_PROGRESS_STATES,
    RESERVED_PROGRESS_STATES,
    TERMINAL_PROGRESS_STATES,
    captured_progress,
    graph_progress,
    is_terminal_progress_state,
    late_sold_sequence,
    progress_from_scan_result,
    stage_timing,
)
from flipradar_contracts import ScanRequest, ScanResult, WorkflowDiagnostics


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


if __name__ == "__main__":
    unittest.main()
