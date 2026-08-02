from __future__ import annotations

from datetime import UTC, datetime
from time import monotonic
from typing import Any, Literal, Mapping

from flipradar_contracts import (
    Candidate,
    CandidateVerificationResult,
    DomainError,
    EvidenceDecision,
    PriceEvidence,
    ProgressTraceSummary,
    PricingQueryPlan,
    ProductIdentity,
    ScanProgressResult,
    ScanRequest,
    ScanResult,
    StageTiming,
    ValuationResult,
    WorkflowDiagnostics,
)

ProgressState = Literal[
    "captured",
    "recognized",
    "verification_pending",
    "verified",
    "fast_priced",
    "repricing",
    "sold_priced",
    "completed",
    "degraded",
]

ACTIVE_PROGRESS_STATES: frozenset[ProgressState] = frozenset(
    {
        "captured",
        "recognized",
        "verification_pending",
        "verified",
        "fast_priced",
        "repricing",
        "completed",
        "degraded",
    }
)
RESERVED_PROGRESS_STATES: frozenset[ProgressState] = frozenset({"sold_priced"})
TERMINAL_PROGRESS_STATES: frozenset[ProgressState] = frozenset(
    {"completed", "verified", "degraded"}
)
FAST_PROGRESS_TERMINAL_DOWNGRADE_STATES: frozenset[ProgressState] = frozenset(
    {"completed", "verified", "degraded"}
)
CAPTURE_SEQUENCE = 0
INITIAL_SCAN_RESULT_SEQUENCE = 1
RECOGNIZED_SEQUENCE = 1
COMP_SEQUENCE = 2
VALUATION_SEQUENCE = 3
LATE_SOLD_MIN_SEQUENCE = 4

_PHASE_BY_STATE = {
    "captured": "capture",
    "recognized": "recognition",
    "fast_priced": "pricing",
    "verification_pending": "verification",
    "verified": "verification",
    "repricing": "repricing",
    "sold_priced": "late_sold",
    "completed": "terminal",
    "degraded": "terminal",
}
_REASON_BY_STATE = {
    "captured": "frame_captured",
    "recognized": "recognition_success",
    "fast_priced": "fast_price_ready",
    "verification_pending": "verifier_pending",
    "verified": "verifier_completed",
    "repricing": "repricing_started",
    "sold_priced": "late_sold_completed",
    "completed": "scan_completed",
    "degraded": "scan_degraded",
}


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


def stage_timing(stage: str, started: float, status: str) -> StageTiming:
    return StageTiming(
        stage=stage,
        duration_ms=max(0, int((monotonic() - started) * 1000)),
        status=status,
    )


def is_terminal_progress_state(state: str) -> bool:
    return state in TERMINAL_PROGRESS_STATES


def late_sold_sequence(current_sequence: int) -> int:
    return max(current_sequence + 1, LATE_SOLD_MIN_SEQUENCE)


def progress_state_from_scan_status(status: str) -> ProgressState:
    return "degraded" if status == "degraded" else "completed"


def progress_trace_summary(
    *,
    state: ProgressState,
    emitted_by: str,
    state_reason: str | None = None,
    parent_sequence: int | None = None,
    user_visible: bool = True,
) -> ProgressTraceSummary:
    return ProgressTraceSummary(
        lifecycle_phase=_PHASE_BY_STATE.get(state, "terminal"),
        emitted_by=emitted_by,
        state_reason=state_reason or _REASON_BY_STATE.get(state, "unknown"),
        terminal=is_terminal_progress_state(state),
        user_visible=user_visible,
        parent_sequence=parent_sequence,
    )


def background_progress_update(
    current: ScanProgressResult,
    *,
    state: ProgressState,
    emitted_by: str,
    state_reason: str,
    timings: list[StageTiming],
    sequence: int | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build the shared update fields for background progress emissions.

    Background tasks append new stage timings and advance the progress sequence
    while preserving caller-owned business fields such as evidence, valuation,
    warnings, diagnostics, and errors.
    """

    return {
        **(extra or {}),
        "sequence": sequence if sequence is not None else current.sequence + 1,
        "timings": [*current.timings, *timings],
        "trace_summary": progress_trace_summary(
            state=state,
            emitted_by=emitted_by,
            state_reason=state_reason,
            parent_sequence=current.sequence,
        ),
        "updated_at": now_iso(),
    }


def graph_node_update(
    state: Mapping[str, Any],
    *,
    timing: StageTiming,
    diagnostics: WorkflowDiagnostics,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build shared LangGraph node update fields.

    LangGraph nodes own their business fields, but timing append and diagnostics
    projection should stay consistent across nodes.
    """

    return {
        **(extra or {}),
        "timings": [*state.get("timings", []), timing],
        "diagnostics": diagnostics,
    }


def graph_progress(
    *,
    request: ScanRequest,
    recognition_mode: str,
    recognition_adapter: str,
    state: ProgressState,
    sequence: int,
    candidates: list[Candidate],
    evidence: list[PriceEvidence],
    evidence_decisions: list[EvidenceDecision] | None = None,
    valuation: ValuationResult | None = None,
    error: DomainError | None = None,
    warnings: list[str] | None = None,
    timings: list[StageTiming] | None = None,
    diagnostics: WorkflowDiagnostics | None = None,
    product_identity: ProductIdentity | None = None,
    pricing_query_plan: PricingQueryPlan | None = None,
    candidate_verification: CandidateVerificationResult | None = None,
    emitted_by: str = "langgraph",
    state_reason: str | None = None,
    parent_sequence: int | None = None,
) -> ScanProgressResult:
    return ScanProgressResult(
        scan_id=request.scan_id,
        execution_mode=request.execution_mode,
        state=state,
        sequence=sequence,
        candidates=candidates,
        evidence=evidence,
        evidence_decisions=evidence_decisions,
        valuation=valuation,
        error=error,
        warnings=warnings or [],
        timings=timings or [],
        trace_summary=progress_trace_summary(
            state=state,
            emitted_by=emitted_by,
            state_reason=state_reason,
            parent_sequence=parent_sequence,
        ),
        diagnostics=diagnostics,
        product_identity=product_identity,
        pricing_query_plan=pricing_query_plan,
        candidate_verification=candidate_verification,
        recognition_mode=recognition_mode,
        recognition_adapter=recognition_adapter,
        updated_at=now_iso(),
    )


def progress_from_graph_state(
    *,
    request: ScanRequest,
    recognition_mode: str,
    recognition_adapter: str,
    progress_state: ProgressState,
    sequence: int,
    graph_state: dict[str, Any],
    state_reason: str | None = None,
) -> ScanProgressResult:
    return graph_progress(
        request=request,
        recognition_mode=recognition_mode,
        recognition_adapter=recognition_adapter,
        state=progress_state,
        sequence=sequence,
        candidates=graph_state.get("candidates", []),
        evidence=graph_state.get("evidence", []),
        evidence_decisions=graph_state.get("evidence_decisions"),
        valuation=graph_state.get("valuation"),
        error=graph_state.get("error"),
        warnings=graph_state.get("warnings", []),
        timings=graph_state.get("timings", []),
        diagnostics=graph_state.get("diagnostics"),
        product_identity=graph_state.get("product_identity"),
        pricing_query_plan=graph_state.get("pricing_query_plan"),
        candidate_verification=graph_state.get("candidate_verification"),
        emitted_by="langgraph",
        state_reason=state_reason,
    )


def scan_result_from_graph_state(
    *,
    request: ScanRequest,
    recognition_mode: str,
    recognition_adapter: str,
    graph_state: Mapping[str, Any],
) -> ScanResult:
    degraded = graph_state.get("error") is not None
    progress_state: ProgressState = "degraded" if degraded else "completed"
    return ScanResult(
        scan_id=request.scan_id,
        execution_mode=request.execution_mode,
        status="degraded" if degraded else "complete",
        candidates=graph_state.get("candidates", []),
        evidence=graph_state.get("evidence", []),
        evidence_decisions=graph_state.get("evidence_decisions", []),
        valuation=None if degraded else graph_state.get("valuation"),
        error=graph_state.get("error"),
        warnings=graph_state.get("warnings", []),
        timings=graph_state.get("timings", []),
        trace_summary=progress_trace_summary(
            state=progress_state,
            emitted_by="langgraph",
        ),
        diagnostics=graph_state.get("diagnostics"),
        product_identity=graph_state.get("product_identity"),
        pricing_query_plan=graph_state.get("pricing_query_plan"),
        candidate_verification=graph_state.get("candidate_verification"),
        recognition_mode=recognition_mode,
        recognition_adapter=recognition_adapter,
    )


def progress_from_scan_result(
    result: ScanResult,
    *,
    sequence: int = INITIAL_SCAN_RESULT_SEQUENCE,
) -> ScanProgressResult:
    return ScanProgressResult(
        scan_id=result.scan_id,
        execution_mode=result.execution_mode,
        state=progress_state_from_scan_status(result.status),
        sequence=sequence,
        candidates=result.candidates,
        evidence=result.evidence,
        evidence_decisions=result.evidence_decisions,
        valuation=result.valuation,
        error=result.error,
        warnings=result.warnings or [],
        timings=result.timings,
        trace_summary=result.trace_summary
        or progress_trace_summary(
            state=progress_state_from_scan_status(result.status),
            emitted_by="scan_service",
        ),
        diagnostics=result.diagnostics,
        product_identity=result.product_identity,
        pricing_query_plan=result.pricing_query_plan,
        candidate_verification=result.candidate_verification,
        recognition_mode=result.recognition_mode,
        recognition_adapter=result.recognition_adapter,
        updated_at=now_iso(),
    )


def captured_progress(
    request: ScanRequest,
    *,
    recognition_mode: str,
    recognition_adapter: str,
    diagnostics: WorkflowDiagnostics,
) -> ScanProgressResult:
    return ScanProgressResult(
        scan_id=request.scan_id,
        execution_mode=request.execution_mode,
        state="captured",
        sequence=CAPTURE_SEQUENCE,
        candidates=[],
        evidence=[],
        valuation=None,
        error=None,
        warnings=[],
        timings=[],
        trace_summary=progress_trace_summary(
            state="captured",
            emitted_by="scan_service",
            state_reason="frame_captured",
        ),
        diagnostics=diagnostics,
        recognition_mode=recognition_mode,
        recognition_adapter=recognition_adapter,
        updated_at=now_iso(),
    )
