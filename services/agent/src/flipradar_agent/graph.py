from __future__ import annotations

from datetime import UTC, datetime
from time import monotonic
from typing import Any, Callable, Literal, TypedDict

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

from .comp import CompProviderPort, CompQuery
from .evidence_relevance import (
    DeterministicEvidenceRelevanceVerifier,
    EvidenceRelevanceResult,
    EvidenceRelevanceVerifierPort,
)
from .fixtures import FixtureCompAdapter
from .identity import DeterministicIdentityNormalizer
from .identity import IdentityNormalizationResult
from .identity import IdentityNormalizerPort
from .identity import build_pricing_query_plan
from .identity import build_product_identity
from .identity import explain_pricing_risk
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
    identity_normalization: IdentityNormalizationResult | None
    product_identity: ProductIdentity | None
    pricing_query_plan: PricingQueryPlan | None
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
    identity_normalizer: IdentityNormalizerPort,
    risk_flags: list[str] | None = None,
    provider_selection: dict[str, str | None] | None = None,
) -> WorkflowDiagnostics:
    candidates = state.get("candidates", [])
    candidate_verification = state.get("candidate_verification")
    evidence_relevance = state.get("evidence_relevance")
    evidence = state.get("evidence", [])
    top = candidates[0] if candidates else None
    recognition_cache_state = _provider_cache_state(recognition)
    comp_cache_state = _provider_cache_state(comps)
    active_count = sum(
        1 for item in evidence if item.evidence_kind == "active_listing_proxy"
    )
    sold_count = sum(1 for item in evidence if item.evidence_kind == "sold_transaction")
    provider_selection = provider_selection or {}
    provider_stats = _comp_provider_diagnostics(comps)
    normalized = state.get("identity_normalization")
    if normalized is None and top is not None:
        normalized = identity_normalizer.normalize(top.display_name)
    risk_flags = _risk_flags(
        candidates=candidates,
        evidence=evidence,
        recognition_cache_state=recognition_cache_state,
        comp_cache_state=comp_cache_state,
        existing=risk_flags,
        candidate_verification=candidate_verification,
    )
    risk_explanation = explain_pricing_risk(
        flags=risk_flags,
        normalized_identity=(
            normalized.normalized_identity if normalized is not None else None
        ),
        evidence=evidence,
    )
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
        selected_candidate_name=top.display_name if top is not None else None,
        selected_pricing_keyword=(
            normalized.pricing_keyword if normalized is not None else None
        ),
        identity_normalizer_provider=(
            normalized.provider_id if normalized is not None else None
        ),
        requested_identity_provider=provider_selection.get("requested_identity_provider"),
        effective_identity_provider=provider_selection.get("effective_identity_provider"),
        identity_provider_fallback_reason=provider_selection.get(
            "identity_provider_fallback_reason"
        ),
        normalized_identity=(
            normalized.normalized_identity if normalized is not None else None
        ),
        identity_version=(
            state.get("product_identity").identity_version
            if state.get("product_identity") is not None
            else None
        ),
        pricing_query_version=(
            state.get("pricing_query_plan").query_version
            if state.get("pricing_query_plan") is not None
            else None
        ),
        primary_pricing_query=(
            state.get("pricing_query_plan").primary_query
            if state.get("pricing_query_plan") is not None
            else None
        ),
        required_pricing_anchors=(
            state.get("pricing_query_plan").required_anchors
            if state.get("pricing_query_plan") is not None
            else None
        ),
        risk_explanation=risk_explanation.summary,
        sold_raw_count=provider_stats.get("sold_raw_count"),
        sold_accepted_count=provider_stats.get("sold_accepted_count"),
        sold_rejected_count=provider_stats.get("sold_rejected_count"),
        sold_rejection_reasons=provider_stats.get("sold_rejection_reasons"),
        evidence_relevance_provider=(
            evidence_relevance.provider_id if evidence_relevance is not None else None
        ),
        requested_evidence_verifier_provider=provider_selection.get(
            "requested_evidence_verifier_provider"
        ),
        effective_evidence_verifier_provider=provider_selection.get(
            "effective_evidence_verifier_provider"
        ),
        evidence_verifier_fallback_reason=provider_selection.get(
            "evidence_verifier_fallback_reason"
        ),
        evidence_raw_count=(
            evidence_relevance.raw_count if evidence_relevance is not None else None
        ),
        evidence_accepted_count=(
            evidence_relevance.accepted_count if evidence_relevance is not None else None
        ),
        evidence_rejected_count=(
            evidence_relevance.rejected_count if evidence_relevance is not None else None
        ),
        evidence_rejection_reasons=(
            list(evidence_relevance.rejection_reasons[:8])
            if evidence_relevance is not None
            else None
        ),
        requested_recognition_provider=provider_selection.get("requested_recognition_provider"),
        effective_recognition_provider=provider_selection.get("effective_recognition_provider"),
        requested_comp_provider=provider_selection.get("requested_comp_provider"),
        effective_comp_provider=provider_selection.get("effective_comp_provider"),
        requested_verifier_provider=provider_selection.get("requested_verifier_provider"),
        effective_verifier_provider=provider_selection.get("effective_verifier_provider"),
        verifier_fallback_reason=provider_selection.get("verifier_fallback_reason"),
        risk_flags=list(risk_explanation.flags),
    )


def _comp_provider_diagnostics(provider: object) -> dict[str, Any]:
    source = _provider_with_attribute(provider, "last_raw_count")
    if source is None:
        return {}
    raw_count = getattr(source, "last_raw_count", None)
    accepted_count = getattr(source, "last_normalized_count", None)
    rejected_count = getattr(source, "last_rejected_count", None)
    reasons = getattr(source, "last_rejection_reasons", None)
    return {
        "sold_raw_count": raw_count if isinstance(raw_count, int) else None,
        "sold_accepted_count": (
            accepted_count if isinstance(accepted_count, int) else None
        ),
        "sold_rejected_count": (
            rejected_count if isinstance(rejected_count, int) else None
        ),
        "sold_rejection_reasons": reasons if isinstance(reasons, list) else None,
    }


def _provider_with_attribute(provider: object, attribute: str) -> object | None:
    if hasattr(provider, attribute):
        return provider
    inner = getattr(provider, "_inner", None)
    if inner is not None and inner is not provider:
        found = _provider_with_attribute(inner, attribute)
        if found is not None:
            return found
    primary = getattr(provider, "primary", None)
    if primary is not None and primary is not provider:
        found = _provider_with_attribute(primary, attribute)
        if found is not None:
            return found
    return None


def _verification_requests_repricing(
    verification: CandidateVerificationResult | None,
    candidates: list[Candidate],
) -> bool:
    if (
        verification is None
        or not verification.pricing_allowed
        or verification.status != "confirmed"
        or verification.selected_candidate_index in {None, 0}
    ):
        return False
    selected = verification.selected_candidate_index
    return isinstance(selected, int) and 0 <= selected < len(candidates)


def _candidate_for_pricing(
    candidate: Candidate,
    normalization: IdentityNormalizationResult | None,
    normalizer: IdentityNormalizerPort,
    query_plan: PricingQueryPlan | None = None,
) -> Candidate:
    if query_plan is not None and query_plan.primary_query.strip():
        return candidate.model_copy(update={"display_name": query_plan.primary_query.strip()})
    active_normalization = normalization
    if (
        active_normalization is None
        or active_normalization.original_name != candidate.display_name
    ):
        active_normalization = normalizer.normalize(candidate.display_name)
    keyword = active_normalization.pricing_keyword.strip()
    if not keyword or keyword == candidate.display_name:
        return candidate
    return candidate.model_copy(update={"display_name": keyword})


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
        return _workflow_diagnostics(
            **kwargs,
            identity_normalizer=identity_normalizer,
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
            ScanProgressResult(
                scan_id=state["request"].scan_id,
                execution_mode=state["request"].execution_mode,
                state=progress_state,
                sequence=sequence,
                candidates=merged.get("candidates", []),
                evidence=merged.get("evidence", []),
                evidence_decisions=merged.get("evidence_decisions"),
                valuation=merged.get("valuation"),
                error=merged.get("error"),
                warnings=merged.get("warnings", []),
                timings=merged.get("timings", []),
                diagnostics=merged.get("diagnostics"),
                product_identity=merged.get("product_identity"),
                pricing_query_plan=merged.get("pricing_query_plan"),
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
        warnings = list(state["warnings"])
        try:
            identity_normalization = identity_normalizer.normalize(
                candidates[0].display_name
            )
            timing_status = "success"
        except Exception:
            identity_normalization = DeterministicIdentityNormalizer().normalize(
                candidates[0].display_name
            )
            timing_status = "error"
            warnings.append(
                "Identity normalization provider failed; deterministic pricing keyword was used."
            )
        diagnostic_state = {
            **state,
            "identity_normalization": identity_normalization,
            "warnings": warnings,
        }
        updates = {
            "identity_normalization": identity_normalization,
            "product_identity": build_product_identity(
                candidate=candidates[0],
                normalization=identity_normalization,
            ),
            "warnings": warnings,
            "timings": [
                *state["timings"],
                _timing("normalize_identity", started, timing_status),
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
        query_plan = build_pricing_query_plan(identity)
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

        warnings = list(state["warnings"])
        candidates = list(state["candidates"])
        selected_candidate_index = verification.selected_candidate_index
        reprice_requested = _verification_requests_repricing(
            verification,
            candidates,
        )
        if verification.pricing_allowed:
            if verification.status != "confirmed":
                warnings.append(
                    "Exact version was not verified; the fast estimate remains available and should be manually checked."
                )
            elif reprice_requested:
                candidates = reorder_candidates_by_verification(candidates, verification)
                warnings.append(
                    "Verifier selected a different candidate; repricing with the verified candidate."
                )
            elif selected_candidate_index not in {None, 0}:
                warnings.append(
                    "Verifier suggested a different candidate, but it was not a valid repricing target."
                )
        else:
            warnings.append(
                "Exact version was not verified; verifier failure did not remove the fast estimate."
            )
        identity_normalization = state.get("identity_normalization")
        product_identity = state.get("product_identity")
        pricing_query_plan = state.get("pricing_query_plan")
        if reprice_requested and candidates:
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
            "warnings": warnings,
        }
        updates = {
            "candidates": candidates,
            "identity_normalization": identity_normalization,
            "product_identity": product_identity,
            "pricing_query_plan": pricing_query_plan,
            "candidate_verification": verification,
            "warnings": warnings,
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
            progress_state="repricing" if reprice_requested else "verified",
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
            evidence = comps.retrieve(
                CompQuery(
                    frame=state["frame"],
                    candidate=_candidate_for_pricing(
                        state["candidates"][0],
                        state.get("identity_normalization"),
                        identity_normalizer,
                        state.get("pricing_query_plan"),
                    ),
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
        comp_cache_state = _provider_cache_state(comps)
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

    def retrieve_repriced_comps(state: GraphState) -> dict[str, Any]:
        started = monotonic()
        try:
            evidence = comps.retrieve(
                CompQuery(
                    frame=state["frame"],
                    candidate=_candidate_for_pricing(
                        state["candidates"][0],
                        state.get("identity_normalization"),
                        identity_normalizer,
                        state.get("pricing_query_plan"),
                    ),
                )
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
        try:
            relevance = evidence_verifier.verify(
                normalized_identity=(
                    normalized.normalized_identity if normalized is not None else None
                ),
                evidence=state.get("evidence", []),
            )
            timing_status = "success"
            warnings = list(state["warnings"])
        except Exception:
            relevance = EvidenceRelevanceResult(
                provider_id=getattr(
                    evidence_verifier,
                    "adapter_id",
                    "unknown-evidence-relevance-verifier",
                ),
                raw_count=len(state.get("evidence", [])),
                accepted_count=len(state.get("evidence", [])),
                rejected_count=0,
                accepted_evidence=tuple(state.get("evidence", [])),
                items=(),
            )
            timing_status = "error"
            warnings = [
                *state["warnings"],
                "Evidence relevance verifier failed; provider evidence was passed through for deterministic valuation.",
            ]
        filtered_evidence = list(relevance.accepted_evidence)
        evidence_decisions = list(relevance.decisions(state.get("evidence", [])))
        diagnostic_state = {
            **state,
            "evidence": filtered_evidence,
            "evidence_decisions": evidence_decisions,
            "evidence_relevance": relevance,
            "warnings": warnings,
        }
        updates = {
            "evidence": filtered_evidence,
            "evidence_decisions": evidence_decisions,
            "evidence_relevance": relevance,
            "warnings": warnings,
            "timings": [
                *state["timings"],
                _timing("verify_evidence_relevance", started, timing_status),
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
        warnings = [
            *state["warnings"],
            "Estimate updated after verifier selected a different candidate.",
        ]
        if result.evidence_kind == "active_listing_proxy":
            warnings.append(
                (
                    "Sold listings were unavailable or insufficient; this estimate "
                    "uses active listing asking prices only and is not sold market value."
                )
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
        diagnostics=final.get("diagnostics"),
        product_identity=final.get("product_identity"),
        pricing_query_plan=final.get("pricing_query_plan"),
        candidate_verification=final.get("candidate_verification"),
        recognition_mode=recognition.recognition_mode,
        recognition_adapter=recognition.adapter_id,
    )
