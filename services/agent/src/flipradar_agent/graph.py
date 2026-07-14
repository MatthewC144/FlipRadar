from __future__ import annotations

from datetime import UTC, datetime
from time import monotonic
from typing import Any, Callable, Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from flipradar_contracts import (
    Candidate,
    CandidateVerificationResult,
    DomainError,
    PriceEvidence,
    ScanProgressResult,
    ScanRequest,
    ScanResult,
    StageTiming,
    ValuationResult,
    WorkflowDiagnostics,
)

from .comp import CompProviderPort, CompQuery
from .fixtures import FixtureCompAdapter
from .recognition import (
    DeterministicDemoRecognitionAdapter,
    CONFIRMATION_THRESHOLD,
    RecognitionPort,
    RecognitionProviderError,
)
from .valuation import (
    InsufficientActiveListingEvidenceError,
    InsufficientSoldEvidenceError,
    SoldFirstValuationPolicy,
    ValuationPolicy,
)
from .verification import (
    CandidateVerificationPort,
    CandidateVerificationRoutingConfig,
    DeterministicCandidateVerifier,
    reorder_candidates_by_verification,
)


class GraphState(TypedDict):
    request: ScanRequest
    frame: bytes
    candidates: list[Candidate]
    candidate_verification: CandidateVerificationResult | None
    evidence: list[PriceEvidence]
    valuation: ValuationResult | None
    error: DomainError | None
    warnings: list[str]
    timings: list[StageTiming]
    diagnostics: WorkflowDiagnostics | None


ProgressState = Literal[
    "captured",
    "recognized",
    "verified",
    "fast_priced",
    "sold_priced",
    "completed",
    "degraded",
]
ProgressSink = Callable[[ScanProgressResult], None]


def _timing(stage: str, started: float, status: str) -> StageTiming:
    return StageTiming(
        stage=stage,
        duration_ms=max(0, int((monotonic() - started) * 1000)),
        status=status,
    )


_CACHE_STATES = {
    "disabled",
    "not_checked",
    "miss",
    "fresh_hit",
    "stale_hit",
    "stale_refresh",
    "expired",
}


def _provider_cache_state(provider: object) -> str:
    state = getattr(provider, "last_cache_state", None)
    return state if isinstance(state, str) and state in _CACHE_STATES else "disabled"


def _price_source(evidence: list[PriceEvidence]) -> str:
    has_active = any(item.evidence_kind == "active_listing_proxy" for item in evidence)
    has_sold = any(item.evidence_kind == "sold_transaction" for item in evidence)
    if has_active and has_sold:
        return "mixed"
    if has_sold:
        return "sold_transaction"
    if has_active:
        return "active_listing_proxy"
    return "none"


def _identity_status(candidates: list[Candidate]) -> str:
    if not candidates:
        return "no_candidate"
    top = candidates[0]
    if top.confidence >= CONFIRMATION_THRESHOLD:
        return "confirmed"
    if top.confidence >= 0.6:
        return "candidate_available"
    return "low_confidence"


def _identity_summary(candidates: list[Candidate]) -> str:
    if not candidates:
        return "AI identity pending or unavailable; no usable candidate was returned."
    top = candidates[0]
    confidence = int(round(top.confidence * 100))
    status = _identity_status(candidates).replace("_", " ")
    return f"AI identity {status}: {top.display_name} ({confidence}%)."


def _risk_flags(
    *,
    candidates: list[Candidate],
    evidence: list[PriceEvidence],
    recognition_cache_state: str,
    comp_cache_state: str,
    existing: list[str] | None = None,
    candidate_verification: CandidateVerificationResult | None = None,
) -> list[str]:
    flags = list(existing or [])
    if candidates and candidates[0].confidence < 0.6:
        flags.append("low_identity_confidence")
    if evidence and not any(item.evidence_kind == "sold_transaction" for item in evidence):
        flags.append("active_price_only")
    if recognition_cache_state == "stale_hit":
        flags.append("stale_recognition_cache")
    if comp_cache_state == "stale_hit":
        flags.append("stale_comp_cache")
    if candidate_verification is not None and not candidate_verification.pricing_allowed:
        flags.append("candidate_verification_blocked_pricing")
    return list(dict.fromkeys(flags))[:8]


def _workflow_diagnostics(
    *,
    state: GraphState,
    recognition: RecognitionPort,
    comps: CompProviderPort,
    provider_state: str,
    risk_flags: list[str] | None = None,
) -> WorkflowDiagnostics:
    candidates = state.get("candidates", [])
    candidate_verification = state.get("candidate_verification")
    evidence = state.get("evidence", [])
    top = candidates[0] if candidates else None
    recognition_cache_state = _provider_cache_state(recognition)
    comp_cache_state = _provider_cache_state(comps)
    active_count = sum(
        1 for item in evidence if item.evidence_kind == "active_listing_proxy"
    )
    sold_count = sum(1 for item in evidence if item.evidence_kind == "sold_transaction")
    return WorkflowDiagnostics(
        provider_state=provider_state,
        recognition_cache_state=recognition_cache_state,
        comp_cache_state=comp_cache_state,
        ai_identity_status=_identity_status(candidates),
        ai_identity_summary=_identity_summary(candidates),
        top_candidate_confidence=top.confidence if top is not None else None,
        identity_anchor_count=len(top.identity_anchors or []) if top is not None else 0,
        candidate_count=len(candidates),
        evidence_count=len(evidence),
        active_evidence_count=active_count,
        sold_evidence_count=sold_count,
        price_source=_price_source(evidence),
        risk_flags=_risk_flags(
            candidates=candidates,
            evidence=evidence,
            recognition_cache_state=recognition_cache_state,
            comp_cache_state=comp_cache_state,
            existing=risk_flags,
            candidate_verification=candidate_verification,
        ),
    )


def build_fixture_graph(
    recognition: RecognitionPort | None = None,
    verifier: CandidateVerificationPort | None = None,
    verification_routing: CandidateVerificationRoutingConfig | None = None,
    comps: CompProviderPort | None = None,
    valuation: ValuationPolicy | None = None,
    progress_sink: ProgressSink | None = None,
) -> Any:
    recognition = recognition or DeterministicDemoRecognitionAdapter()
    verifier = verifier or DeterministicCandidateVerifier()
    verification_routing = verification_routing or CandidateVerificationRoutingConfig()
    comps = comps or FixtureCompAdapter()
    valuation = valuation or SoldFirstValuationPolicy()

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
            ScanProgressResult(
                scan_id=state["request"].scan_id,
                execution_mode=state["request"].execution_mode,
                state=progress_state,
                sequence=sequence,
                candidates=merged.get("candidates", []),
                evidence=merged.get("evidence", []),
                valuation=merged.get("valuation"),
                error=merged.get("error"),
                warnings=merged.get("warnings", []),
                timings=merged.get("timings", []),
                diagnostics=merged.get("diagnostics"),
                candidate_verification=merged.get("candidate_verification"),
                recognition_mode=recognition.recognition_mode,
                recognition_adapter=recognition.adapter_id,
                updated_at=datetime.now(UTC).isoformat(),
            )
        )

    def recognize_item(state: GraphState) -> dict[str, Any]:
        started = monotonic()
        try:
            output = recognition.recognize(state["frame"])
        except RecognitionProviderError as error:
            diagnostic_state: GraphState = {
                **state,
                "candidates": [],
                "error": DomainError(
                    code=error.code,
                    message="The recognition provider could not identify this frame.",
                    retryable=error.code == "RECOGNITION_TIMEOUT",
                ),
            }
            updates = {
                "candidates": [],
                "error": diagnostic_state["error"],
                "timings": [
                    *state["timings"],
                    _timing("recognize_item", started, "error"),
                ],
                "diagnostics": _workflow_diagnostics(
                    state=diagnostic_state,
                    recognition=recognition,
                    comps=comps,
                    provider_state="degraded",
                ),
            }
            emit_progress(
                state,
                updates,
                progress_state="degraded",
                sequence=1,
            )
            return updates
        except Exception:
            diagnostic_state = {
                **state,
                "candidates": [],
                "error": DomainError(
                    code="RECOGNITION_ERROR",
                    message="The recognition provider returned an invalid result.",
                    retryable=False,
                ),
            }
            updates = {
                "candidates": [],
                "error": diagnostic_state["error"],
                "timings": [
                    *state["timings"],
                    _timing("recognize_item", started, "error"),
                ],
                "diagnostics": _workflow_diagnostics(
                    state=diagnostic_state,
                    recognition=recognition,
                    comps=comps,
                    provider_state="degraded",
                ),
            }
            emit_progress(
                state,
                updates,
                progress_state="degraded",
                sequence=1,
            )
            return updates
        if output.disposition == "unsupported":
            message = (
                "Demo recognition only accepts checksum-pinned synthetic "
                "fixtures; this is not live CV."
                if output.recognition_mode == "demo"
                else "The recognition provider returned no usable product candidates."
            )
            diagnostic_state = {
                **state,
                "candidates": [],
                "error": DomainError(
                    code="UNSUPPORTED_OR_UNRECOGNIZED_ITEM",
                    message=message,
                    retryable=False,
                ),
            }
            updates = {
                "candidates": [],
                "error": diagnostic_state["error"],
                "timings": [
                    *state["timings"],
                    _timing("recognize_item", started, "error"),
                ],
                "diagnostics": _workflow_diagnostics(
                    state=diagnostic_state,
                    recognition=recognition,
                    comps=comps,
                    provider_state="degraded",
                ),
            }
            emit_progress(
                state,
                updates,
                progress_state="degraded",
                sequence=1,
            )
            return updates
        warnings = list(state["warnings"])
        if not output.confirmed and output.candidates:
            warnings.append(
                (
                    "Product identity confidence is below "
                    f"{int(CONFIRMATION_THRESHOLD * 100)}%; pricing was still "
                    "retrieved, but valuation is high-risk and should be manually verified."
                )
            )
        diagnostic_state = {
            **state,
            "candidates": list(output.candidates),
            "warnings": warnings,
        }
        updates = {
            "candidates": list(output.candidates),
            "warnings": warnings,
            "timings": [
                *state["timings"],
                _timing("recognize_item", started, "success"),
            ],
            "diagnostics": _workflow_diagnostics(
                state=diagnostic_state,
                recognition=recognition,
                comps=comps,
                provider_state="running",
            ),
        }
        emit_progress(
            state,
            updates,
            progress_state="recognized",
            sequence=1,
        )
        return updates

    def after_recognition(state: GraphState) -> str:
        if state.get("error") or not state.get("candidates"):
            return "degraded"
        top = state["candidates"][0]
        if top.confidence >= verification_routing.direct_confirm_threshold:
            return "retrieve_comps"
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

        warnings = list(state["warnings"])
        candidates = list(state["candidates"])
        error = None
        if verification.pricing_allowed:
            candidates = reorder_candidates_by_verification(candidates, verification)
            if verification.status != "confirmed":
                warnings.append(
                    "Candidate verification is ambiguous; pricing was still retrieved, but this estimate is high-risk and should be manually verified."
                )
        else:
            warnings.append(
                "The captured image does not provide enough verified vehicle evidence to price this item safely."
            )
            error = DomainError(
                code="IDENTIFICATION_UNCERTAIN",
                message="Candidate verification did not allow pricing for this frame.",
                retryable=False,
            )

        diagnostic_state = {
            **state,
            "candidates": candidates,
            "candidate_verification": verification,
            "error": error,
            "warnings": warnings,
        }
        updates = {
            "candidates": candidates,
            "candidate_verification": verification,
            "error": error,
            "warnings": warnings,
            "timings": [
                *state["timings"],
                _timing("verify_candidate", started, "success"),
            ],
            "diagnostics": _workflow_diagnostics(
                state=diagnostic_state,
                recognition=recognition,
                comps=comps,
                provider_state="running" if error is None else "degraded",
            ),
        }
        emit_progress(
            state,
            updates,
            progress_state="verified" if error is None else "degraded",
            sequence=2,
        )
        return updates

    def after_verification(state: GraphState) -> str:
        return "degraded" if state.get("error") else "retrieve_comps"

    def _comp_sequence(state: GraphState) -> int:
        return 3 if state.get("candidate_verification") is not None else 2

    def _valuation_sequence(state: GraphState) -> int:
        return 4 if state.get("candidate_verification") is not None else 3

    def retrieve_comps(state: GraphState) -> dict[str, Any]:
        started = monotonic()
        try:
            evidence = comps.retrieve(
                CompQuery(
                    frame=state["frame"],
                    candidate=state["candidates"][0],
                )
            )
        except Exception as error:
            allowed_codes = {
                "EBAY_AUTH_FAILED",
                "COMP_AUTH_FAILED",
                "COMP_RATE_LIMITED",
                "COMP_TIMEOUT",
                "COMP_PROVIDER_ERROR",
                "COMP_RESPONSE_INVALID",
            }
            code = getattr(error, "code", "COMP_PROVIDER_ERROR")
            if code not in allowed_codes:
                code = "COMP_PROVIDER_ERROR"
            diagnostic_state = {
                **state,
                "evidence": [],
                "error": DomainError(
                    code=code,
                    message="The configured comp provider could not return evidence.",
                    retryable=code
                    in {"COMP_RATE_LIMITED", "COMP_TIMEOUT", "COMP_PROVIDER_ERROR"},
                ),
            }
            updates = {
                "evidence": [],
                "error": diagnostic_state["error"],
                "timings": [
                    *state["timings"],
                    _timing("retrieve_comps", started, "error"),
                ],
                "diagnostics": _workflow_diagnostics(
                    state=diagnostic_state,
                    recognition=recognition,
                    comps=comps,
                    provider_state="degraded",
                ),
            }
            emit_progress(
                state,
                updates,
                progress_state="degraded",
                sequence=_comp_sequence(state),
            )
            return updates
        diagnostic_state = {**state, "evidence": evidence}
        comp_cache_state = _provider_cache_state(comps)
        updates = {
            "evidence": evidence,
            "timings": [
                *state["timings"],
                _timing("retrieve_comps", started, "success"),
            ],
            "diagnostics": _workflow_diagnostics(
                state=diagnostic_state,
                recognition=recognition,
                comps=comps,
                provider_state=(
                    "priced_from_cache"
                    if comp_cache_state in {"fresh_hit", "stale_hit"}
                    else "retrieved"
                ),
            ),
        }
        emit_progress(
            state,
            updates,
            progress_state="fast_priced",
            sequence=_comp_sequence(state),
        )
        return updates

    def after_comps(state: GraphState) -> str:
        return "degraded" if state.get("error") else "calculate_valuation"

    def calculate_valuation(state: GraphState) -> dict[str, Any]:
        started = monotonic()
        try:
            result = valuation.evaluate(
                state["evidence"],
                identification_confidence=state["candidates"][0].confidence,
                contemplated_bid=state["request"].contemplated_bid,
            )
        except InsufficientSoldEvidenceError:
            diagnostic_state = {
                **state,
                "valuation": None,
                "error": DomainError(
                    code="INSUFFICIENT_SOLD_REFERENCES",
                    message=(
                        "At least three matching sold references are required "
                        "after quality and outlier filters."
                    ),
                    retryable=True,
                ),
            }
            updates = {
                "valuation": None,
                "error": diagnostic_state["error"],
                "timings": [
                    *state["timings"],
                    _timing("calculate_valuation", started, "error"),
                ],
                "diagnostics": _workflow_diagnostics(
                    state=diagnostic_state,
                    recognition=recognition,
                    comps=comps,
                    provider_state="degraded",
                ),
            }
            emit_progress(
                state,
                updates,
                progress_state="degraded",
                sequence=_valuation_sequence(state),
            )
            return updates
        except InsufficientActiveListingEvidenceError:
            diagnostic_state = {
                **state,
                "valuation": None,
                "error": DomainError(
                    code="INSUFFICIENT_ACTIVE_LISTING_REFERENCES",
                    message=(
                        "At least three matching active asking references are required "
                        "for an asking proxy estimate."
                    ),
                    retryable=True,
                ),
            }
            updates = {
                "valuation": None,
                "error": diagnostic_state["error"],
                "timings": [
                    *state["timings"],
                    _timing("calculate_valuation", started, "error"),
                ],
                "diagnostics": _workflow_diagnostics(
                    state=diagnostic_state,
                    recognition=recognition,
                    comps=comps,
                    provider_state="degraded",
                ),
            }
            emit_progress(
                state,
                updates,
                progress_state="degraded",
                sequence=_valuation_sequence(state),
            )
            return updates
        except Exception:
            diagnostic_state = {
                **state,
                "valuation": None,
                "error": DomainError(
                    code="COMP_RESPONSE_INVALID",
                    message="Normalized comp evidence could not be valued safely.",
                    retryable=False,
                ),
            }
            updates = {
                "valuation": None,
                "error": diagnostic_state["error"],
                "timings": [
                    *state["timings"],
                    _timing("calculate_valuation", started, "error"),
                ],
                "diagnostics": _workflow_diagnostics(
                    state=diagnostic_state,
                    recognition=recognition,
                    comps=comps,
                    provider_state="degraded",
                ),
            }
            emit_progress(
                state,
                updates,
                progress_state="degraded",
                sequence=_valuation_sequence(state),
            )
            return updates
        warnings = list(state["warnings"])
        if result.evidence_kind == "active_listing_proxy":
            warnings.append(
                (
                    "Sold listings were unavailable or insufficient; this estimate "
                    "uses active listing asking prices only and is not sold market value."
                )
            )
        diagnostic_state = {
            **state,
            "valuation": result,
            "warnings": warnings,
        }
        updates = {
            "valuation": result,
            "warnings": warnings,
            "timings": [
                *state["timings"],
                _timing("calculate_valuation", started, "success"),
            ],
            "diagnostics": _workflow_diagnostics(
                state=diagnostic_state,
                recognition=recognition,
                comps=comps,
                provider_state="valued",
            ),
        }
        emit_progress(
            state,
            updates,
            progress_state="completed",
            sequence=_valuation_sequence(state),
        )
        return updates

    graph = StateGraph(GraphState)
    graph.add_node("recognize_item", recognize_item)
    graph.add_node("verify_candidate", verify_candidate)
    graph.add_node("retrieve_comps", retrieve_comps)
    graph.add_node("calculate_valuation", calculate_valuation)
    graph.add_node("degraded", lambda state: {})
    graph.add_edge(START, "recognize_item")
    graph.add_conditional_edges(
        "recognize_item",
        after_recognition,
        {
            "retrieve_comps": "retrieve_comps",
            "verify_candidate": "verify_candidate",
            "degraded": "degraded",
        },
    )
    graph.add_conditional_edges(
        "verify_candidate",
        after_verification,
        {"retrieve_comps": "retrieve_comps", "degraded": "degraded"},
    )
    graph.add_conditional_edges(
        "retrieve_comps",
        after_comps,
        {
            "calculate_valuation": "calculate_valuation",
            "degraded": "degraded",
        },
    )
    graph.add_edge("calculate_valuation", END)
    graph.add_edge("degraded", END)
    return graph.compile()


def run_fixture_scan(
    request: ScanRequest,
    frame: bytes,
    recognition: RecognitionPort | None = None,
    verifier: CandidateVerificationPort | None = None,
    verification_routing: CandidateVerificationRoutingConfig | None = None,
    comps: CompProviderPort | None = None,
    valuation: ValuationPolicy | None = None,
    progress_sink: ProgressSink | None = None,
) -> ScanResult:
    recognition = recognition or DeterministicDemoRecognitionAdapter()
    initial: GraphState = {
        "request": request,
        "frame": frame,
        "candidates": [],
        "candidate_verification": None,
        "evidence": [],
        "valuation": None,
        "error": None,
        "warnings": [],
        "timings": [],
        "diagnostics": None,
    }
    final = build_fixture_graph(
        recognition=recognition,
        verifier=verifier,
        verification_routing=verification_routing,
        comps=comps,
        valuation=valuation,
        progress_sink=progress_sink,
    ).invoke(initial)
    degraded = final.get("error") is not None
    return ScanResult(
        scan_id=request.scan_id,
        execution_mode=request.execution_mode,
        status="degraded" if degraded else "complete",
        candidates=final.get("candidates", []),
        evidence=final.get("evidence", []),
        valuation=None if degraded else final.get("valuation"),
        error=final.get("error"),
        warnings=final.get("warnings", []),
        timings=final.get("timings", []),
        diagnostics=final.get("diagnostics"),
        candidate_verification=final.get("candidate_verification"),
        recognition_mode=recognition.recognition_mode,
        recognition_adapter=recognition.adapter_id,
    )
