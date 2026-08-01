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

from .comp import CompProviderPort
from .evidence_relevance import (
    DeterministicEvidenceRelevanceVerifier,
    EvidenceRelevanceResult,
    EvidenceRelevanceVerifierPort,
)
from .fixtures import FixtureCompAdapter
from .identity import DeterministicIdentityNormalizer
from .identity import IdentityNormalizationResult
from .identity import IdentityNormalizerPort
from .identity import PricingIdentityGateResult
from .identity import build_pricing_query_plan
from .identity import build_product_identity
from .recognition import (
    DeterministicDemoRecognitionAdapter,
    CONFIRMATION_THRESHOLD,
    RecognitionPort,
    RecognitionProviderError,
)
from .valuation import SoldFirstValuationPolicy, ValuationPolicy
from .verification import (
    CandidateVerificationPort,
    CandidateVerificationRoutingConfig,
    DeterministicCandidateVerifier,
)
from .workflow.candidates import apply_candidate_verification
from .workflow.candidates import (
    verification_requests_repricing as _verification_requests_repricing,
)
from .workflow.diagnostics import provider_cache_state as _provider_cache_state
from .workflow.diagnostics import workflow_diagnostics as _workflow_diagnostics
from .workflow.identity_selection import select_identity_for_pricing
from .workflow.pricing import comp_provider_error as _comp_provider_error
from .workflow.pricing import comp_provider_state_from_cache as _comp_provider_state
from .workflow.pricing import retrieve_comp_evidence
from .workflow.pricing import valuation_error as _valuation_error
from .workflow.pricing import valuation_success_warnings
from .workflow.pricing import verify_evidence_relevance
from .workflow.progress import ProgressState, progress_from_graph_state
from .workflow.progress import progress_trace_summary
from .workflow.progress import stage_timing as _timing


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
    repriced_evidence: list[PriceEvidence]
    valuation: ValuationResult | None
    error: DomainError | None
    warnings: list[str]
    timings: list[StageTiming]
    diagnostics: WorkflowDiagnostics | None


ProgressSink = Callable[[ScanProgressResult], None]


def build_fixture_graph(
    recognition: RecognitionPort | None = None,
    verifier: CandidateVerificationPort | None = None,
    verification_routing: CandidateVerificationRoutingConfig | None = None,
    comps: CompProviderPort | None = None,
    valuation: ValuationPolicy | None = None,
    identity_normalizer: IdentityNormalizerPort | None = None,
    evidence_verifier: EvidenceRelevanceVerifierPort | None = None,
    progress_sink: ProgressSink | None = None,
    provider_selection: dict[str, str | None] | None = None,
) -> Any:
    recognition = recognition or DeterministicDemoRecognitionAdapter()
    verifier = verifier or DeterministicCandidateVerifier()
    verification_routing = verification_routing or CandidateVerificationRoutingConfig()
    comps = comps or FixtureCompAdapter()
    valuation = valuation or SoldFirstValuationPolicy()
    identity_normalizer = identity_normalizer or DeterministicIdentityNormalizer()
    evidence_verifier = evidence_verifier or DeterministicEvidenceRelevanceVerifier()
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
                "diagnostics": workflow_diagnostics(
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
                "diagnostics": workflow_diagnostics(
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
                "diagnostics": workflow_diagnostics(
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
            "diagnostics": workflow_diagnostics(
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
        return "normalize_identity"

    def normalize_identity_node(state: GraphState) -> dict[str, Any]:
        started = monotonic()
        candidates = state.get("candidates", [])
        if not candidates:
            updates = {
                "identity_normalization": None,
                "timings": [
                    *state["timings"],
                    _timing("normalize_identity", started, "skipped"),
                ],
                "diagnostics": workflow_diagnostics(
                    state=state,
                    recognition=recognition,
                    comps=comps,
                    provider_state="running",
                ),
            }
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
        updates = {
            "candidates": selection.candidates,
            "identity_normalization": selection.identity_normalization,
            "product_identity": selection.product_identity,
            "pricing_query_plan": selection.pricing_query_plan,
            "identity_gate": selection.identity_gate,
            "warnings": selection.warnings,
            "timings": [
                *state["timings"],
                _timing("normalize_identity", started, selection.timing_status),
            ],
            "diagnostics": workflow_diagnostics(
                state=diagnostic_state,
                recognition=recognition,
                comps=comps,
                provider_state="running",
            ),
        }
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
            updates = {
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
                "timings": [
                    *state["timings"],
                    _timing("build_pricing_query_plan", started, "skipped"),
                ],
                "diagnostics": workflow_diagnostics(
                    state=diagnostic_state,
                    recognition=recognition,
                    comps=comps,
                    provider_state="degraded",
                    risk_flags=list(identity_gate.decision_reasons),
                ),
            }
            emit_progress(
                state,
                updates,
                progress_state="degraded",
                sequence=2,
            )
            return updates
        identity = state.get("product_identity")
        if identity is None:
            updates = {
                "pricing_query_plan": None,
                "timings": [
                    *state["timings"],
                    _timing("build_pricing_query_plan", started, "skipped"),
                ],
                "diagnostics": workflow_diagnostics(
                    state=state,
                    recognition=recognition,
                    comps=comps,
                    provider_state="running",
                ),
            }
            return updates
        query_plan = state.get("pricing_query_plan") or build_pricing_query_plan(identity)
        diagnostic_state = {**state, "pricing_query_plan": query_plan}
        updates = {
            "pricing_query_plan": query_plan,
            "timings": [
                *state["timings"],
                _timing("build_pricing_query_plan", started, "success"),
            ],
            "diagnostics": workflow_diagnostics(
                state=diagnostic_state,
                recognition=recognition,
                comps=comps,
                provider_state="running",
            ),
        }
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

        verification_decision = apply_candidate_verification(
            candidates=state["candidates"],
            verification=verification,
            existing_warnings=state["warnings"],
        )
        candidates = verification_decision.candidates
        identity_normalization = state.get("identity_normalization")
        product_identity = state.get("product_identity")
        pricing_query_plan = state.get("pricing_query_plan")
        if verification_decision.reprice_requested and candidates:
            identity_normalization = identity_normalizer.normalize(candidates[0].display_name)
            product_identity = build_product_identity(
                candidate=candidates[0],
                normalization=identity_normalization,
            )
            pricing_query_plan = build_pricing_query_plan(product_identity)

        diagnostic_state = {
            **state,
            "candidates": candidates,
            "identity_normalization": identity_normalization,
            "product_identity": product_identity,
            "pricing_query_plan": pricing_query_plan,
            "candidate_verification": verification,
            "warnings": verification_decision.warnings,
        }
        updates = {
            "candidates": candidates,
            "identity_normalization": identity_normalization,
            "product_identity": product_identity,
            "pricing_query_plan": pricing_query_plan,
            "candidate_verification": verification,
            "warnings": verification_decision.warnings,
            "timings": [
                *state["timings"],
                _timing("verify_candidate", started, "success"),
            ],
            "diagnostics": workflow_diagnostics(
                state=diagnostic_state,
                recognition=recognition,
                comps=comps,
                provider_state="valued",
            ),
        }
        emit_progress(
            state,
            updates,
            progress_state=(
                "repricing" if verification_decision.reprice_requested else "verified"
            ),
            sequence=_valuation_sequence(state) + 1,
        )
        return updates

    def after_verification(state: GraphState) -> str:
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
        try:
            evidence = retrieve_comp_evidence(
                provider=comps,
                frame=state["frame"],
                candidate=state["candidates"][0],
                normalization=state.get("identity_normalization"),
                normalizer=identity_normalizer,
                query_plan=state.get("pricing_query_plan"),
            )
        except Exception as error:
            diagnostic_state = {
                **state,
                "evidence": [],
                "error": _comp_provider_error(error),
            }
            updates = {
                "evidence": [],
                "error": diagnostic_state["error"],
                "timings": [
                    *state["timings"],
                    _timing("retrieve_comps", started, "error"),
                ],
                "diagnostics": workflow_diagnostics(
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
        updates = {
            "evidence": evidence,
            "timings": [
                *state["timings"],
                _timing("retrieve_comps", started, "success"),
            ],
            "diagnostics": workflow_diagnostics(
                state=diagnostic_state,
                recognition=recognition,
                comps=comps,
                provider_state=_comp_provider_state(_provider_cache_state(comps)),
            ),
        }
        emit_progress(
            state,
            updates,
            progress_state="fast_priced",
            sequence=_comp_sequence(state),
        )
        return updates

    def retrieve_repriced_comps(state: GraphState) -> dict[str, Any]:
        started = monotonic()
        try:
            evidence = retrieve_comp_evidence(
                provider=comps,
                frame=state["frame"],
                candidate=state["candidates"][0],
                normalization=state.get("identity_normalization"),
                normalizer=identity_normalizer,
                query_plan=state.get("pricing_query_plan"),
            )
        except Exception:
            warnings = [
                *state["warnings"],
                "Repricing with the verified candidate failed; keeping the fast estimate.",
            ]
            diagnostic_state = {
                **state,
                "warnings": warnings,
            }
            updates = {
                "warnings": warnings,
                "timings": [
                    *state["timings"],
                    _timing("retrieve_repriced_comps", started, "error"),
                ],
                "diagnostics": workflow_diagnostics(
                    state=diagnostic_state,
                    recognition=recognition,
                    comps=comps,
                    provider_state="valued",
                    risk_flags=["repricing_failed_fast_estimate_retained"],
                ),
            }
            emit_progress(
                state,
                updates,
                progress_state="verified",
                sequence=5,
            )
            return updates
        diagnostic_state = {**state, "repriced_evidence": evidence}
        updates = {
            "repriced_evidence": evidence,
            "timings": [
                *state["timings"],
                _timing("retrieve_repriced_comps", started, "success"),
            ],
            "diagnostics": workflow_diagnostics(
                state=diagnostic_state,
                recognition=recognition,
                comps=comps,
                provider_state="retrieved",
            ),
        }
        emit_progress(
            state,
            updates,
            progress_state="repricing",
            sequence=5,
        )
        return updates

    def after_repriced_comps(state: GraphState) -> str:
        last_timing = state.get("timings", [])[-1] if state.get("timings") else None
        if (
            last_timing is not None
            and last_timing.stage == "retrieve_repriced_comps"
            and last_timing.status == "error"
        ):
            return "done"
        return "calculate_repriced_valuation"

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
        filtered_evidence = relevance_selection.evidence
        evidence_decisions = list(
            relevance_selection.relevance.decisions(state.get("evidence", []))
        )
        diagnostic_state = {
            **state,
            "evidence": filtered_evidence,
            "evidence_decisions": evidence_decisions,
            "evidence_relevance": relevance_selection.relevance,
            "warnings": relevance_selection.warnings,
        }
        updates = {
            "evidence": filtered_evidence,
            "evidence_decisions": evidence_decisions,
            "evidence_relevance": relevance_selection.relevance,
            "warnings": relevance_selection.warnings,
            "timings": [
                *state["timings"],
                _timing(
                    "verify_evidence_relevance",
                    started,
                    relevance_selection.timing_status,
                ),
            ],
            "diagnostics": workflow_diagnostics(
                state=diagnostic_state,
                recognition=recognition,
                comps=comps,
                provider_state="retrieved",
            ),
        }
        return updates

    def after_evidence_relevance(state: GraphState) -> str:
        return "degraded" if state.get("error") else "calculate_valuation"

    def calculate_valuation(state: GraphState) -> dict[str, Any]:
        started = monotonic()
        try:
            result = valuation.evaluate(
                state["evidence"],
                identification_confidence=state["candidates"][0].confidence,
                contemplated_bid=state["request"].contemplated_bid,
            )
        except Exception as error:
            diagnostic_state = {
                **state,
                "valuation": None,
                "error": _valuation_error(error),
            }
            updates = {
                "valuation": None,
                "error": diagnostic_state["error"],
                "timings": [
                    *state["timings"],
                    _timing("calculate_valuation", started, "error"),
                ],
                "diagnostics": workflow_diagnostics(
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
        warnings = valuation_success_warnings(
            existing_warnings=state["warnings"],
            result=result,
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
            "diagnostics": workflow_diagnostics(
                state=diagnostic_state,
                recognition=recognition,
                comps=comps,
                provider_state="valued",
            ),
        }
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
        try:
            result = valuation.evaluate(
                state["repriced_evidence"],
                identification_confidence=state["candidates"][0].confidence,
                contemplated_bid=state["request"].contemplated_bid,
            )
        except Exception:
            warnings = [
                *state["warnings"],
                "Repriced evidence could not be valued safely; keeping the fast estimate.",
            ]
            diagnostic_state = {
                **state,
                "warnings": warnings,
            }
            updates = {
                "warnings": warnings,
                "timings": [
                    *state["timings"],
                    _timing("calculate_repriced_valuation", started, "error"),
                ],
                "diagnostics": workflow_diagnostics(
                    state=diagnostic_state,
                    recognition=recognition,
                    comps=comps,
                    provider_state="valued",
                    risk_flags=["repricing_failed_fast_estimate_retained"],
                ),
            }
            emit_progress(
                state,
                updates,
                progress_state="verified",
                sequence=6,
            )
            return updates
        warnings = valuation_success_warnings(
            existing_warnings=state["warnings"],
            result=result,
            repriced=True,
        )
        diagnostic_state = {
            **state,
            "evidence": state["repriced_evidence"],
            "valuation": result,
            "warnings": warnings,
        }
        updates = {
            "evidence": state["repriced_evidence"],
            "valuation": result,
            "warnings": warnings,
            "timings": [
                *state["timings"],
                _timing("calculate_repriced_valuation", started, "success"),
            ],
            "diagnostics": workflow_diagnostics(
                state=diagnostic_state,
                recognition=recognition,
                comps=comps,
                provider_state="valued",
            ),
        }
        emit_progress(
            state,
            updates,
            progress_state="verified",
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
        {"calculate_valuation": "calculate_valuation", "degraded": "degraded"},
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
        after_repriced_comps,
        {"calculate_repriced_valuation": "calculate_repriced_valuation", "done": END},
    )
    graph.add_edge("calculate_repriced_valuation", END)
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
    provider_selection: dict[str, str | None] | None = None,
    identity_normalizer: IdentityNormalizerPort | None = None,
    evidence_verifier: EvidenceRelevanceVerifierPort | None = None,
) -> ScanResult:
    recognition = recognition or DeterministicDemoRecognitionAdapter()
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
        "repriced_evidence": [],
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
        provider_selection=provider_selection,
        identity_normalizer=identity_normalizer,
        evidence_verifier=evidence_verifier,
    ).invoke(initial)
    degraded = final.get("error") is not None
    return ScanResult(
        scan_id=request.scan_id,
        execution_mode=request.execution_mode,
        status="degraded" if degraded else "complete",
        candidates=final.get("candidates", []),
        evidence=final.get("evidence", []),
        evidence_decisions=final.get("evidence_decisions", []),
        valuation=None if degraded else final.get("valuation"),
        error=final.get("error"),
        warnings=final.get("warnings", []),
        timings=final.get("timings", []),
        trace_summary=progress_trace_summary(
            state="degraded" if degraded else "completed",
            emitted_by="langgraph",
        ),
        diagnostics=final.get("diagnostics"),
        product_identity=final.get("product_identity"),
        pricing_query_plan=final.get("pricing_query_plan"),
        candidate_verification=final.get("candidate_verification"),
        recognition_mode=recognition.recognition_mode,
        recognition_adapter=recognition.adapter_id,
    )
