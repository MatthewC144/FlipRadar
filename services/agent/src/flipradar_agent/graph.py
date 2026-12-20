from __future__ import annotations

from time import monotonic
from typing import Any, Callable, TypedDict

from langgraph.graph import END, START, StateGraph

from flipradar_contracts import (
    Candidate,
    CandidateVerificationResult,
    DomainError,
    EvidenceDecision,
    PriceEvidence,
    PricingQueryPlan,
    ProductIdentity,
    ScanProgressResult,
    ScanRequest,
    ScanResult,
    StageTiming,
    ValuationResult,
    WorkflowDiagnostics,
)

from .ai_observability import ai_trace_context
from .comp import CompProviderPort
from .evidence_relevance import (
    EvidenceRelevanceResult,
    EvidenceRelevanceVerifierPort,
)
from .identity import IdentityNormalizationResult
from .identity import IdentityNormalizerPort
from .identity import PricingIdentityGateResult
from .identity import assess_pricing_identity, build_pricing_query_plan
from .recognition import RecognitionPort
from .valuation import ValuationPolicy
from .verification import (
    CandidateVerificationPort,
    CandidateVerificationRoutingConfig,
)
from .workflow.candidates import apply_candidate_verification_for_pricing
from .workflow.candidates import (
    verification_requests_repricing as _verification_requests_repricing,
)
from .workflow.diagnostics import workflow_diagnostics as _workflow_diagnostics
from .workflow.identity_selection import select_identity_for_pricing
from .workflow.pricing import evaluate_repriced_valuation_for_workflow
from .workflow.pricing import evaluate_valuation_for_workflow
from .workflow.pricing import retrieve_comps_for_workflow
from .workflow.pricing import retrieve_repriced_comps_for_workflow
from .workflow.pricing import evidence_verification_error, verify_evidence_relevance
from .workflow.progress import ProgressState, progress_from_graph_state
from .workflow.progress import graph_node_update
from .workflow.progress import scan_result_from_graph_state
from .workflow.progress import stage_timing as _timing
from .workflow.recognition import recognize_frame_for_workflow


class GraphState(TypedDict):
    request: ScanRequest
    frame: bytes
    candidates: list[Candidate]
    identity_normalization: IdentityNormalizationResult | None
    product_identity: ProductIdentity | None
    pricing_query_plan: PricingQueryPlan | None
    identity_gate: PricingIdentityGateResult | None
    candidate_verification: CandidateVerificationResult | None
    evidence: list[PriceEvidence]
    evidence_decisions: list[EvidenceDecision]
    evidence_relevance: EvidenceRelevanceResult | None
    valuation: ValuationResult | None
    error: DomainError | None
    warnings: list[str]
    timings: list[StageTiming]
    diagnostics: WorkflowDiagnostics | None


ProgressSink = Callable[[ScanProgressResult], None]


def build_scan_graph(
    *,
    recognition: RecognitionPort,
    verifier: CandidateVerificationPort,
    verification_routing: CandidateVerificationRoutingConfig | None = None,
    comps: CompProviderPort,
    valuation: ValuationPolicy,
    identity_normalizer: IdentityNormalizerPort,
    evidence_verifier: EvidenceRelevanceVerifierPort,
    progress_sink: ProgressSink | None = None,
    provider_selection: dict[str, str | None] | None = None,
) -> Any:
    verification_routing = verification_routing or CandidateVerificationRoutingConfig()
    provider_selection = provider_selection or {
        "requested_recognition_provider": recognition.adapter_id,
        "effective_recognition_provider": recognition.adapter_id,
        "requested_comp_provider": getattr(comps, "adapter_id", "unknown-comp-provider"),
        "effective_comp_provider": getattr(comps, "adapter_id", "unknown-comp-provider"),
        "requested_verifier_provider": getattr(verifier, "adapter_id", "unknown-verifier"),
        "effective_verifier_provider": getattr(verifier, "adapter_id", "unknown-verifier"),
        "verifier_fallback_reason": None,
        "requested_identity_provider": getattr(
            identity_normalizer,
            "adapter_id",
            "unknown-identity-provider",
        ),
        "effective_identity_provider": getattr(
            identity_normalizer,
            "adapter_id",
            "unknown-identity-provider",
        ),
        "identity_provider_fallback_reason": None,
        "requested_evidence_verifier_provider": getattr(
            evidence_verifier,
            "adapter_id",
            "unknown-evidence-verifier",
        ),
        "effective_evidence_verifier_provider": getattr(
            evidence_verifier,
            "adapter_id",
            "unknown-evidence-verifier",
        ),
        "evidence_verifier_fallback_reason": None,
    }

    def workflow_diagnostics(**kwargs: Any) -> WorkflowDiagnostics:
        risk_flags = kwargs.pop("risk_flags", None)
        return _workflow_diagnostics(
            **kwargs,
            identity_normalizer=identity_normalizer,
            risk_flags_override=risk_flags,
            provider_selection=provider_selection,
        )

    def emit_progress(
        state: GraphState,
        updates: dict[str, Any],
        *,
        progress_state: ProgressState,
        sequence: int,
    ) -> None:
        if progress_sink is None:
            return
        merged = {**state, **updates}
        progress_sink(
            progress_from_graph_state(
                request=state["request"],
                recognition_mode=recognition.recognition_mode,
                recognition_adapter=recognition.adapter_id,
                progress_state=progress_state,
                sequence=sequence,
                graph_state=merged,
            )
        )

    def recognize_item(state: GraphState) -> dict[str, Any]:
        started = monotonic()
        outcome = recognize_frame_for_workflow(
            recognition=recognition,
            frame=state["frame"],
            existing_warnings=state["warnings"],
        )
        diagnostic_state = {
            **state,
            "candidates": outcome.candidates,
            "warnings": outcome.warnings,
        }
        if outcome.error is not None:
            diagnostic_state = {**diagnostic_state, "error": outcome.error}
        updates = graph_node_update(
            state,
            timing=_timing("recognize_item", started, outcome.timing_status),
            diagnostics=workflow_diagnostics(
                state=diagnostic_state,
                recognition=recognition,
                comps=comps,
                provider_state=outcome.provider_state,
            ),
            extra={"candidates": outcome.candidates},
        )
        if outcome.error is None:
            updates["warnings"] = outcome.warnings
        else:
            updates["error"] = outcome.error
        emit_progress(
            state,
            updates,
            progress_state=outcome.progress_state,
            sequence=1,
        )
        return updates

    def after_recognition(state: GraphState) -> str:
        if state.get("error") or not state.get("candidates"):
            return "degraded"
        return "normalize_identity"

    def normalize_identity_node(state: GraphState) -> dict[str, Any]:
        started = monotonic()
        candidates = state.get("candidates", [])
        if not candidates:
            updates = graph_node_update(
                state,
                timing=_timing("normalize_identity", started, "skipped"),
                diagnostics=workflow_diagnostics(
                    state=state,
                    recognition=recognition,
                    comps=comps,
                    provider_state="running",
                ),
                extra={"identity_normalization": None},
            )
            return updates
        selection = select_identity_for_pricing(
            candidates=candidates,
            identity_normalizer=identity_normalizer,
            recognition_mode=recognition.recognition_mode,
            existing_warnings=state["warnings"],
        )
        diagnostic_state = {
            **state,
            "candidates": selection.candidates,
            "identity_normalization": selection.identity_normalization,
            "product_identity": selection.product_identity,
            "pricing_query_plan": selection.pricing_query_plan,
            "identity_gate": selection.identity_gate,
            "warnings": selection.warnings,
        }
        updates = graph_node_update(
            state,
            timing=_timing("normalize_identity", started, selection.timing_status),
            diagnostics=workflow_diagnostics(
                state=diagnostic_state,
                recognition=recognition,
                comps=comps,
                provider_state="running",
            ),
            extra={
                "candidates": selection.candidates,
                "identity_normalization": selection.identity_normalization,
                "product_identity": selection.product_identity,
                "pricing_query_plan": selection.pricing_query_plan,
                "identity_gate": selection.identity_gate,
                "warnings": selection.warnings,
            },
        )
        return updates

    def build_pricing_query_plan_node(state: GraphState) -> dict[str, Any]:
        started = monotonic()
        identity_gate = state.get("identity_gate")
        if identity_gate is not None and not identity_gate.pricing_allowed:
            diagnostic_state = {
                **state,
                "error": DomainError(
                    code=identity_gate.error_code or "IDENTIFICATION_UNCERTAIN",
                    message=identity_gate.message,
                    retryable=True,
                ),
            }
            updates = graph_node_update(
                state,
                timing=_timing("build_pricing_query_plan", started, "skipped"),
                diagnostics=workflow_diagnostics(
                    state=diagnostic_state,
                    recognition=recognition,
                    comps=comps,
                    provider_state="degraded",
                    risk_flags=list(identity_gate.decision_reasons),
                ),
                extra={
                    "error": diagnostic_state["error"],
                    "warnings": list(
                        dict.fromkeys(
                            [
                                *state["warnings"],
                                *[
                                    f"Possible casting: {casting}"
                                    for casting in identity_gate.possible_castings[:3]
                                ],
                            ]
                        )
                    ),
                },
            )
            emit_progress(
                state,
                updates,
                progress_state="degraded",
                sequence=2,
            )
            return updates
        identity = state.get("product_identity")
        if identity is None:
            updates = graph_node_update(
                state,
                timing=_timing("build_pricing_query_plan", started, "skipped"),
                diagnostics=workflow_diagnostics(
                    state=state,
                    recognition=recognition,
                    comps=comps,
                    provider_state="running",
                ),
                extra={"pricing_query_plan": None},
            )
            return updates
        query_plan = state.get("pricing_query_plan") or build_pricing_query_plan(identity)
        diagnostic_state = {**state, "pricing_query_plan": query_plan}
        updates = graph_node_update(
            state,
            timing=_timing("build_pricing_query_plan", started, "success"),
            diagnostics=workflow_diagnostics(
                state=diagnostic_state,
                recognition=recognition,
                comps=comps,
                provider_state="running",
            ),
            extra={"pricing_query_plan": query_plan},
        )
        return updates

    def after_identity_normalization(state: GraphState) -> str:
        if state.get("error") or not state.get("candidates"):
            return "degraded"
        return "build_pricing_query_plan"

    def after_pricing_query_plan(state: GraphState) -> str:
        if state.get("error") or not state.get("candidates"):
            return "degraded"
        return "retrieve_comps"

    def should_verify_after_valuation(state: GraphState) -> str:
        if state.get("error") or state.get("valuation") is None:
            return "done"
        candidates = state.get("candidates", [])
        if not candidates:
            return "done"
        top = candidates[0]
        if top.confidence >= verification_routing.direct_confirm_threshold:
            return "done"
        return "verify_candidate"

    def verify_candidate(state: GraphState) -> dict[str, Any]:
        started = monotonic()
        try:
            verification = verifier.verify(
                frame=state["frame"],
                candidates=state["candidates"][:3],
            )
        except Exception:
            verification = CandidateVerificationResult(
                verifier_id=getattr(verifier, "adapter_id", "unknown-verifier"),
                status="ambiguous",
                selected_candidate_index=None,
                confidence=0.0,
                pricing_allowed=False,
                supporting_evidence=[],
                conflicts=["Candidate verifier failed to return a safe result."],
                missing_evidence=["Verified candidate identity"],
            )

        verification_context = apply_candidate_verification_for_pricing(
            candidates=state["candidates"],
            verification=verification,
            identity_normalization=state.get("identity_normalization"),
            product_identity=state.get("product_identity"),
            pricing_query_plan=state.get("pricing_query_plan"),
            identity_normalizer=identity_normalizer,
            existing_warnings=state["warnings"],
        )
        fields = {
            "candidates": verification_context.candidates,
            "identity_normalization": verification_context.identity_normalization,
            "product_identity": verification_context.product_identity,
            "pricing_query_plan": verification_context.pricing_query_plan,
            "candidate_verification": verification,
            "warnings": verification_context.warnings,
        }
        progress_state = "verified"
        provider_state = "valued"
        if verification_context.reprice_requested:
            # A replacement candidate must pass its own gate and valuation.
            progress_state = "repricing"
            provider_state = "running"
            fields.update(evidence=[], evidence_decisions=[], evidence_relevance=None, valuation=None)
            if recognition.recognition_mode == "live":
                gate = assess_pricing_identity(
                    candidate=verification_context.candidates[0],
                    normalization=verification_context.identity_normalization,
                    identity=verification_context.product_identity,
                    query_plan=verification_context.pricing_query_plan,
                    candidates=verification_context.candidates,
                )
                fields["identity_gate"] = gate
                if not gate.pricing_allowed:
                    progress_state = provider_state = "degraded"
                    fields["error"] = DomainError(
                        code=gate.error_code or "IDENTIFICATION_UNCERTAIN",
                        message=gate.message,
                        retryable=True,
                    )
        updates = graph_node_update(
            state,
            timing=_timing("verify_candidate", started, "success"),
            diagnostics=workflow_diagnostics(
                state={**state, **fields},
                recognition=recognition,
                comps=comps,
                provider_state=provider_state,
            ),
            extra=fields,
        )
        emit_progress(
            state,
            updates,
            progress_state=progress_state,
            sequence=_valuation_sequence(state) + 1,
        )
        return updates

    def after_verification(state: GraphState) -> str:
        if state.get("error"):
            return "done"
        if _verification_requests_repricing(
            state.get("candidate_verification"),
            state.get("candidates", []),
        ):
            return "retrieve_repriced_comps"
        return "done"

    def _comp_sequence(state: GraphState) -> int:
        return 2

    def _valuation_sequence(state: GraphState) -> int:
        return 3

    def retrieve_comps(state: GraphState) -> dict[str, Any]:
        started = monotonic()
        retrieval = retrieve_comps_for_workflow(
            provider=comps,
            frame=state["frame"],
            candidate=state["candidates"][0],
            normalization=state.get("identity_normalization"),
            normalizer=identity_normalizer,
            query_plan=state.get("pricing_query_plan"),
        )
        if retrieval.error is not None:
            diagnostic_state = {
                **state,
                "evidence": retrieval.evidence,
                "error": retrieval.error,
            }
            updates = graph_node_update(
                state,
                timing=_timing("retrieve_comps", started, retrieval.timing_status),
                diagnostics=workflow_diagnostics(
                    state=diagnostic_state,
                    recognition=recognition,
                    comps=comps,
                    provider_state=retrieval.provider_state,
                ),
                extra={
                    "evidence": retrieval.evidence,
                    "error": diagnostic_state["error"],
                },
            )
            emit_progress(
                state,
                updates,
                progress_state=retrieval.progress_state,
                sequence=_comp_sequence(state),
            )
            return updates
        diagnostic_state = {**state, "evidence": retrieval.evidence}
        updates = graph_node_update(
            state,
            timing=_timing("retrieve_comps", started, retrieval.timing_status),
            diagnostics=workflow_diagnostics(
                state=diagnostic_state,
                recognition=recognition,
                comps=comps,
                provider_state=retrieval.provider_state,
            ),
            extra={"evidence": retrieval.evidence},
        )
        # A retrieved listing is not a price. Publish after verification and valuation.
        return updates

    def retrieve_repriced_comps(state: GraphState) -> dict[str, Any]:
        started = monotonic()
        retrieval = retrieve_repriced_comps_for_workflow(
            provider=comps,
            frame=state["frame"],
            candidate=state["candidates"][0],
            normalization=state.get("identity_normalization"),
            normalizer=identity_normalizer,
            query_plan=state.get("pricing_query_plan"),
            existing_warnings=state["warnings"],
        )
        if retrieval.error is not None or retrieval.timing_status == "error":
            diagnostic_state = {
                **state,
                "warnings": retrieval.warnings,
            }
            updates = graph_node_update(
                state,
                timing=_timing(
                    "retrieve_repriced_comps",
                    started,
                    retrieval.timing_status,
                ),
                diagnostics=workflow_diagnostics(
                    state=diagnostic_state,
                    recognition=recognition,
                    comps=comps,
                    provider_state=retrieval.provider_state,
                    risk_flags=retrieval.risk_flags,
                ),
                extra={"warnings": retrieval.warnings, "error": retrieval.error},
            )
            emit_progress(
                state,
                updates,
                progress_state=retrieval.progress_state,
                sequence=5,
            )
            return updates
        diagnostic_state = {**state, "evidence": retrieval.evidence}
        updates = graph_node_update(
            state,
            timing=_timing(
                "retrieve_repriced_comps",
                started,
                retrieval.timing_status,
            ),
            diagnostics=workflow_diagnostics(
                state=diagnostic_state,
                recognition=recognition,
                comps=comps,
                provider_state=retrieval.provider_state,
            ),
            extra={"evidence": retrieval.evidence},
        )
        return updates

    def after_comps(state: GraphState) -> str:
        return "degraded" if state.get("error") else "verify_evidence_relevance"

    def verify_evidence_relevance_node(state: GraphState) -> dict[str, Any]:
        started = monotonic()
        normalized = state.get("identity_normalization")
        relevance_selection = verify_evidence_relevance(
            normalized_identity=(
                normalized.normalized_identity if normalized is not None else None
            ),
            evidence=state.get("evidence", []),
            verifier=evidence_verifier,
            existing_warnings=state["warnings"],
        )
        verification_error = (
            evidence_verification_error()
            if relevance_selection.timing_status == "error"
            else None
        )
        filtered_evidence = relevance_selection.evidence
        diagnostic_state = {
            **state,
            "error": verification_error,
            "evidence": filtered_evidence,
            "evidence_decisions": relevance_selection.evidence_decisions,
            "evidence_relevance": relevance_selection.relevance,
            "warnings": relevance_selection.warnings,
        }
        updates = graph_node_update(
            state,
            timing=_timing(
                "verify_evidence_relevance",
                started,
                relevance_selection.timing_status,
            ),
            diagnostics=workflow_diagnostics(
                state=diagnostic_state,
                recognition=recognition,
                comps=comps,
                provider_state="degraded" if verification_error else "retrieved",
            ),
            extra={
                "error": verification_error,
                "evidence": filtered_evidence,
                "evidence_decisions": relevance_selection.evidence_decisions,
                "evidence_relevance": relevance_selection.relevance,
                "warnings": relevance_selection.warnings,
            },
        )
        if verification_error:
            sequence = 6 if state.get("candidate_verification") else 3
            emit_progress(state, updates, progress_state="degraded", sequence=sequence)
        return updates

    def after_evidence_relevance(state: GraphState) -> str:
        if state.get("error"):
            return "degraded"
        if state.get("candidate_verification") is not None:
            return "calculate_repriced_valuation"
        return "calculate_valuation"

    def calculate_valuation(state: GraphState) -> dict[str, Any]:
        started = monotonic()
        valuation_outcome = evaluate_valuation_for_workflow(
            policy=valuation,
            evidence=state["evidence"],
            identification_confidence=state["candidates"][0].confidence,
            contemplated_bid=state["request"].contemplated_bid,
            existing_warnings=state["warnings"],
        )
        if valuation_outcome.error is not None:
            diagnostic_state = {
                **state,
                "valuation": valuation_outcome.valuation,
                "error": valuation_outcome.error,
            }
            updates = graph_node_update(
                state,
                timing=_timing(
                    "calculate_valuation",
                    started,
                    valuation_outcome.timing_status,
                ),
                diagnostics=workflow_diagnostics(
                    state=diagnostic_state,
                    recognition=recognition,
                    comps=comps,
                    provider_state=valuation_outcome.provider_state,
                ),
                extra={
                    "valuation": valuation_outcome.valuation,
                    "error": diagnostic_state["error"],
                },
            )
            emit_progress(
                state,
                updates,
                progress_state=valuation_outcome.progress_state,
                sequence=_valuation_sequence(state),
            )
            return updates
        diagnostic_state = {
            **state,
            "valuation": valuation_outcome.valuation,
            "warnings": valuation_outcome.warnings,
        }
        updates = graph_node_update(
            state,
            timing=_timing(
                "calculate_valuation",
                started,
                valuation_outcome.timing_status,
            ),
            diagnostics=workflow_diagnostics(
                state=diagnostic_state,
                recognition=recognition,
                comps=comps,
                provider_state=valuation_outcome.provider_state,
            ),
            extra={
                "valuation": valuation_outcome.valuation,
                "warnings": valuation_outcome.warnings,
            },
        )
        progress_state: ProgressState = (
            "verification_pending"
            if should_verify_after_valuation(diagnostic_state) == "verify_candidate"
            else "completed"
        )
        emit_progress(
            state,
            updates,
            progress_state=progress_state,
            sequence=_valuation_sequence(state),
        )
        return updates

    def calculate_repriced_valuation(state: GraphState) -> dict[str, Any]:
        started = monotonic()
        valuation_outcome = evaluate_repriced_valuation_for_workflow(
            policy=valuation,
            repriced_evidence=state["evidence"],
            identification_confidence=state["candidates"][0].confidence,
            contemplated_bid=state["request"].contemplated_bid,
            existing_warnings=state["warnings"],
        )
        if valuation_outcome.valuation is None:
            diagnostic_state = {
                **state,
                "warnings": valuation_outcome.warnings,
            }
            updates = graph_node_update(
                state,
                timing=_timing(
                    "calculate_repriced_valuation",
                    started,
                    valuation_outcome.timing_status,
                ),
                diagnostics=workflow_diagnostics(
                    state=diagnostic_state,
                    recognition=recognition,
                    comps=comps,
                    provider_state=valuation_outcome.provider_state,
                    risk_flags=valuation_outcome.risk_flags,
                ),
                extra={"warnings": valuation_outcome.warnings, "error": valuation_outcome.error},
            )
            emit_progress(
                state,
                updates,
                progress_state=valuation_outcome.progress_state,
                sequence=6,
            )
            return updates
        diagnostic_state = {
            **state,
            "evidence": valuation_outcome.evidence,
            "valuation": valuation_outcome.valuation,
            "warnings": valuation_outcome.warnings,
        }
        updates = graph_node_update(
            state,
            timing=_timing(
                "calculate_repriced_valuation",
                started,
                valuation_outcome.timing_status,
            ),
            diagnostics=workflow_diagnostics(
                state=diagnostic_state,
                recognition=recognition,
                comps=comps,
                provider_state=valuation_outcome.provider_state,
            ),
            extra={
                "evidence": valuation_outcome.evidence,
                "valuation": valuation_outcome.valuation,
                "warnings": valuation_outcome.warnings,
            },
        )
        emit_progress(
            state,
            updates,
            progress_state=valuation_outcome.progress_state,
            sequence=6,
        )
        return updates

    graph = StateGraph(GraphState)
    graph.add_node("recognize_item", recognize_item)
    graph.add_node("normalize_identity", normalize_identity_node)
    graph.add_node("build_pricing_query_plan", build_pricing_query_plan_node)
    graph.add_node("verify_evidence_relevance", verify_evidence_relevance_node)
    graph.add_node("verify_candidate", verify_candidate)
    graph.add_node("retrieve_comps", retrieve_comps)
    graph.add_node("retrieve_repriced_comps", retrieve_repriced_comps)
    graph.add_node("calculate_valuation", calculate_valuation)
    graph.add_node("calculate_repriced_valuation", calculate_repriced_valuation)
    graph.add_node("degraded", lambda state: {})
    graph.add_edge(START, "recognize_item")
    graph.add_conditional_edges(
        "recognize_item",
        after_recognition,
        {
            "normalize_identity": "normalize_identity",
            "degraded": "degraded",
        },
    )
    graph.add_conditional_edges(
        "normalize_identity",
        after_identity_normalization,
        {
            "build_pricing_query_plan": "build_pricing_query_plan",
            "degraded": "degraded",
        },
    )
    graph.add_conditional_edges(
        "build_pricing_query_plan",
        after_pricing_query_plan,
        {
            "retrieve_comps": "retrieve_comps",
            "degraded": "degraded",
        },
    )
    graph.add_conditional_edges(
        "retrieve_comps",
        after_comps,
        {
            "verify_evidence_relevance": "verify_evidence_relevance",
            "degraded": "degraded",
        },
    )
    graph.add_conditional_edges(
        "verify_evidence_relevance",
        after_evidence_relevance,
        {
            "calculate_valuation": "calculate_valuation",
            "calculate_repriced_valuation": "calculate_repriced_valuation",
            "degraded": "degraded",
        },
    )
    graph.add_conditional_edges(
        "calculate_valuation",
        should_verify_after_valuation,
        {"verify_candidate": "verify_candidate", "done": END},
    )
    graph.add_conditional_edges(
        "verify_candidate",
        after_verification,
        {"retrieve_repriced_comps": "retrieve_repriced_comps", "done": END},
    )
    graph.add_conditional_edges(
        "retrieve_repriced_comps",
        after_comps,
        {"verify_evidence_relevance": "verify_evidence_relevance", "degraded": "degraded"},
    )
    graph.add_edge("calculate_repriced_valuation", END)
    graph.add_edge("degraded", END)
    return graph.compile()


def run_scan(
    request: ScanRequest,
    frame: bytes,
    *,
    recognition: RecognitionPort,
    verifier: CandidateVerificationPort,
    verification_routing: CandidateVerificationRoutingConfig | None = None,
    comps: CompProviderPort,
    valuation: ValuationPolicy,
    identity_normalizer: IdentityNormalizerPort,
    evidence_verifier: EvidenceRelevanceVerifierPort,
    progress_sink: ProgressSink | None = None,
    provider_selection: dict[str, str | None] | None = None,
) -> ScanResult:
    initial: GraphState = {
        "request": request,
        "frame": frame,
        "candidates": [],
        "identity_normalization": None,
        "product_identity": None,
        "pricing_query_plan": None,
        "identity_gate": None,
        "candidate_verification": None,
        "evidence": [],
        "evidence_decisions": [],
        "evidence_relevance": None,
        "valuation": None,
        "error": None,
        "warnings": [],
        "timings": [],
        "diagnostics": None,
    }
    with ai_trace_context(scan_id=request.scan_id):
        final = build_scan_graph(
            recognition=recognition,
            verifier=verifier,
            verification_routing=verification_routing,
            comps=comps,
            valuation=valuation,
            progress_sink=progress_sink,
            provider_selection=provider_selection,
            identity_normalizer=identity_normalizer,
            evidence_verifier=evidence_verifier,
        ).invoke(initial)
    return scan_result_from_graph_state(
        request=request,
        recognition_mode=recognition.recognition_mode,
        recognition_adapter=recognition.adapter_id,
        graph_state=final,
    )


def build_fixture_graph(*args: Any, **kwargs: Any) -> Any:
    """Compatibility wrapper for older fixture callers.

    New code should call `build_scan_graph()` with explicit injected ports, or
    `flipradar_agent.fixture_scan.build_fixture_graph()` for fixture defaults.
    """
    from .fixture_scan import build_fixture_graph as _build_fixture_graph

    return _build_fixture_graph(*args, **kwargs)


def run_fixture_scan(*args: Any, **kwargs: Any) -> ScanResult:
    """Compatibility wrapper for older fixture callers."""
    from .fixture_scan import run_fixture_scan as _run_fixture_scan

    return _run_fixture_scan(*args, **kwargs)
