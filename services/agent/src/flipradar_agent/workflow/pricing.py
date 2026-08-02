from __future__ import annotations

from dataclasses import dataclass

from flipradar_contracts import (
    Candidate,
    DomainError,
    EvidenceDecision,
    Money,
    PriceEvidence,
    PricingQueryPlan,
    ValuationResult,
)

from ..comp import CompProviderPort, CompQuery
from ..evidence_relevance import EvidenceRelevanceResult
from ..evidence_relevance import EvidenceRelevanceVerifierPort
from ..identity import IdentityNormalizationResult, IdentityNormalizerPort
from ..valuation import (
    InsufficientActiveListingEvidenceError,
    InsufficientSoldEvidenceError,
    ValuationPolicy,
)
from .candidates import candidate_for_pricing
from .diagnostics import provider_cache_state
from .progress import ProgressState


_ALLOWED_COMP_ERROR_CODES = {
    "EBAY_AUTH_FAILED",
    "COMP_AUTH_FAILED",
    "COMP_RATE_LIMITED",
    "COMP_TIMEOUT",
    "COMP_PROVIDER_ERROR",
    "COMP_RESPONSE_INVALID",
}
_RETRYABLE_COMP_ERROR_CODES = {
    "COMP_RATE_LIMITED",
    "COMP_TIMEOUT",
    "COMP_PROVIDER_ERROR",
}
_ALLOWED_BACKGROUND_PRICING_ERROR_CODES = {
    *_ALLOWED_COMP_ERROR_CODES,
    "INSUFFICIENT_ACTIVE_LISTING_REFERENCES",
    "INSUFFICIENT_SOLD_REFERENCES",
}
EVIDENCE_RELEVANCE_FALLBACK_WARNING = (
    "Evidence relevance verifier failed; provider evidence was passed through for deterministic valuation."
)
ACTIVE_LISTING_PROXY_WARNING = (
    "Sold listings were unavailable or insufficient; this estimate "
    "uses active listing asking prices only and is not sold market value."
)
REPRICED_ESTIMATE_UPDATED_WARNING = (
    "Estimate updated after verifier selected a different candidate."
)
REPRICED_VALUATION_FAILED_WARNING = (
    "Repriced evidence could not be valued safely; keeping the fast estimate."
)
REPRICED_RETRIEVAL_FAILED_WARNING = (
    "Repricing with the verified candidate failed; keeping the fast estimate."
)
LATE_SOLD_STILL_UNAVAILABLE_WARNING = (
    "Sold listings are still unavailable; active asking proxy remains the current estimate."
)
LATE_SOLD_BELOW_THRESHOLDS_WARNING = (
    "Sold listings were retrieved but did not meet valuation thresholds; active asking proxy remains the current estimate."
)
IDENTITY_CORRECTION_REPRICING_FAILED_WARNING = (
    "Identity correction was saved, but repricing failed."
)
IDENTITY_CORRECTION_RERUN_WARNING = (
    "Product identity was manually corrected; pricing was rerun from the corrected query."
)
AI_REFINEMENT_FAILED_WARNING = (
    "AI evidence refinement failed; keeping the fast estimate."
)
AI_REFINEMENT_RETAINED_WARNING = (
    "AI evidence refinement completed; fast estimate retained."
)
AI_REFINEMENT_VALUATION_FAILED_WARNING = (
    "AI evidence refinement changed evidence, but refined valuation failed; keeping the fast estimate."
)
AI_REFINEMENT_UPDATED_WARNING = "Estimate refined after AI evidence verification."


@dataclass(frozen=True)
class EvidenceRelevanceSelection:
    evidence: list[PriceEvidence]
    evidence_decisions: list[EvidenceDecision]
    relevance: EvidenceRelevanceResult
    warnings: list[str]
    timing_status: str


@dataclass(frozen=True)
class ValuationWorkflowResult:
    valuation: ValuationResult | None
    evidence: list[PriceEvidence] | None
    error: DomainError | None
    warnings: list[str]
    timing_status: str
    provider_state: str
    progress_state: ProgressState
    risk_flags: list[str]


@dataclass(frozen=True)
class CompRetrievalWorkflowResult:
    evidence: list[PriceEvidence]
    error: DomainError | None
    warnings: list[str]
    timing_status: str
    provider_state: str
    progress_state: ProgressState
    risk_flags: list[str]


@dataclass(frozen=True)
class AiRefinementOutcome:
    state: str
    state_reason: str
    provider_state: str
    warnings: list[str]
    risk_flag: str | None = None


@dataclass(frozen=True)
class IdentityCorrectionOutcome:
    state: str
    state_reason: str
    provider_state: str
    warnings: list[str]


def comp_provider_error(error: Exception) -> DomainError:
    code = getattr(error, "code", "COMP_PROVIDER_ERROR")
    if code not in _ALLOWED_COMP_ERROR_CODES:
        code = "COMP_PROVIDER_ERROR"
    return DomainError(
        code=code,
        message="The configured comp provider could not return evidence.",
        retryable=code in _RETRYABLE_COMP_ERROR_CODES,
    )


def background_pricing_error(error: Exception) -> DomainError:
    code = getattr(error, "code", "COMP_PROVIDER_ERROR")
    if code not in _ALLOWED_BACKGROUND_PRICING_ERROR_CODES:
        code = "COMP_PROVIDER_ERROR"
    return DomainError(
        code=code,
        message="The configured comp provider could not return evidence.",
        retryable=code in _RETRYABLE_COMP_ERROR_CODES,
    )


def comp_provider_state_from_cache(cache_state: str) -> str:
    return "priced_from_cache" if cache_state in {"fresh_hit", "stale_hit"} else "retrieved"


def retrieve_comp_evidence(
    *,
    provider: CompProviderPort,
    frame: bytes,
    candidate: Candidate,
    normalization: IdentityNormalizationResult | None,
    normalizer: IdentityNormalizerPort,
    query_plan: PricingQueryPlan | None = None,
) -> list[PriceEvidence]:
    return provider.retrieve(
        CompQuery(
            frame=frame,
            candidate=candidate_for_pricing(
                candidate,
                normalization,
                normalizer,
                query_plan,
            ),
        )
    )


def retrieve_comps_for_workflow(
    *,
    provider: CompProviderPort,
    frame: bytes,
    candidate: Candidate,
    normalization: IdentityNormalizationResult | None,
    normalizer: IdentityNormalizerPort,
    query_plan: PricingQueryPlan | None = None,
) -> CompRetrievalWorkflowResult:
    try:
        evidence = retrieve_comp_evidence(
            provider=provider,
            frame=frame,
            candidate=candidate,
            normalization=normalization,
            normalizer=normalizer,
            query_plan=query_plan,
        )
    except Exception as error:
        return CompRetrievalWorkflowResult(
            evidence=[],
            error=comp_provider_error(error),
            warnings=[],
            timing_status="error",
            provider_state="degraded",
            progress_state="degraded",
            risk_flags=[],
        )
    return CompRetrievalWorkflowResult(
        evidence=evidence,
        error=None,
        warnings=[],
        timing_status="success",
        provider_state=comp_provider_state_from_cache(provider_cache_state(provider)),
        progress_state="fast_priced",
        risk_flags=[],
    )


def retrieve_repriced_comps_for_workflow(
    *,
    provider: CompProviderPort,
    frame: bytes,
    candidate: Candidate,
    normalization: IdentityNormalizationResult | None,
    normalizer: IdentityNormalizerPort,
    query_plan: PricingQueryPlan | None = None,
    existing_warnings: list[str],
) -> CompRetrievalWorkflowResult:
    try:
        evidence = retrieve_comp_evidence(
            provider=provider,
            frame=frame,
            candidate=candidate,
            normalization=normalization,
            normalizer=normalizer,
            query_plan=query_plan,
        )
    except Exception:
        return CompRetrievalWorkflowResult(
            evidence=[],
            error=None,
            warnings=[*existing_warnings, REPRICED_RETRIEVAL_FAILED_WARNING],
            timing_status="error",
            provider_state="valued",
            progress_state="verified",
            risk_flags=["repricing_failed_fast_estimate_retained"],
        )
    return CompRetrievalWorkflowResult(
        evidence=evidence,
        error=None,
        warnings=list(existing_warnings),
        timing_status="success",
        provider_state="retrieved",
        progress_state="repricing",
        risk_flags=[],
    )


def verify_evidence_relevance(
    *,
    normalized_identity: str | None,
    evidence: list[PriceEvidence],
    verifier: EvidenceRelevanceVerifierPort,
    existing_warnings: list[str] | None = None,
) -> EvidenceRelevanceSelection:
    try:
        relevance = verifier.verify(
            normalized_identity=normalized_identity,
            evidence=evidence,
        )
        return evidence_relevance_selection_from_result(
            relevance=relevance,
            evidence=evidence,
            existing_warnings=existing_warnings,
            timing_status="success",
        )
    except Exception:
        relevance = EvidenceRelevanceResult(
            provider_id=getattr(
                verifier,
                "adapter_id",
                "unknown-evidence-relevance-verifier",
            ),
            raw_count=len(evidence),
            accepted_count=len(evidence),
            rejected_count=0,
            accepted_evidence=tuple(evidence),
            items=(),
        )
        timing_status = "error"
        warnings = [
            *(existing_warnings or []),
            EVIDENCE_RELEVANCE_FALLBACK_WARNING,
        ]
        return evidence_relevance_selection_from_result(
            relevance=relevance,
            evidence=evidence,
            existing_warnings=warnings,
            timing_status="error",
        )


def evidence_relevance_selection_from_result(
    *,
    relevance: EvidenceRelevanceResult,
    evidence: list[PriceEvidence],
    existing_warnings: list[str] | None = None,
    timing_status: str,
) -> EvidenceRelevanceSelection:
    return EvidenceRelevanceSelection(
        evidence=list(relevance.accepted_evidence),
        evidence_decisions=list(relevance.decisions(evidence)),
        relevance=relevance,
        warnings=list(existing_warnings or []),
        timing_status=timing_status,
    )


def valuation_error(error: Exception) -> DomainError:
    if isinstance(error, InsufficientSoldEvidenceError):
        return DomainError(
            code="INSUFFICIENT_SOLD_REFERENCES",
            message=(
                "At least three matching sold references are required "
                "after quality and outlier filters."
            ),
            retryable=True,
        )
    if isinstance(error, InsufficientActiveListingEvidenceError):
        return DomainError(
            code="INSUFFICIENT_ACTIVE_LISTING_REFERENCES",
            message=(
                "At least three matching active asking references are required "
                "for an asking proxy estimate."
            ),
            retryable=True,
        )
    return DomainError(
        code="COMP_RESPONSE_INVALID",
        message="Normalized comp evidence could not be valued safely.",
        retryable=False,
    )


def valuation_success_warnings(
    *,
    existing_warnings: list[str],
    result: ValuationResult,
    repriced: bool = False,
) -> list[str]:
    warnings = list(existing_warnings)
    if repriced:
        warnings.append(REPRICED_ESTIMATE_UPDATED_WARNING)
    if result.evidence_kind == "active_listing_proxy":
        warnings.append(ACTIVE_LISTING_PROXY_WARNING)
    return warnings


def evaluate_valuation_for_workflow(
    *,
    policy: ValuationPolicy,
    evidence: list[PriceEvidence],
    identification_confidence: float,
    contemplated_bid: Money | None,
    existing_warnings: list[str],
) -> ValuationWorkflowResult:
    try:
        result = policy.evaluate(
            evidence,
            identification_confidence=identification_confidence,
            contemplated_bid=contemplated_bid,
        )
    except Exception as error:
        return ValuationWorkflowResult(
            valuation=None,
            evidence=None,
            error=valuation_error(error),
            warnings=list(existing_warnings),
            timing_status="error",
            provider_state="degraded",
            progress_state="degraded",
            risk_flags=[],
        )
    return ValuationWorkflowResult(
        valuation=result,
        evidence=None,
        error=None,
        warnings=valuation_success_warnings(
            existing_warnings=existing_warnings,
            result=result,
        ),
        timing_status="success",
        provider_state="valued",
        progress_state="completed",
        risk_flags=[],
    )


def evaluate_repriced_valuation_for_workflow(
    *,
    policy: ValuationPolicy,
    repriced_evidence: list[PriceEvidence],
    identification_confidence: float,
    contemplated_bid: Money | None,
    existing_warnings: list[str],
) -> ValuationWorkflowResult:
    try:
        result = policy.evaluate(
            repriced_evidence,
            identification_confidence=identification_confidence,
            contemplated_bid=contemplated_bid,
        )
    except Exception:
        return ValuationWorkflowResult(
            valuation=None,
            evidence=None,
            error=None,
            warnings=[*existing_warnings, REPRICED_VALUATION_FAILED_WARNING],
            timing_status="error",
            provider_state="valued",
            progress_state="verified",
            risk_flags=["repricing_failed_fast_estimate_retained"],
        )
    return ValuationWorkflowResult(
        valuation=result,
        evidence=list(repriced_evidence),
        error=None,
        warnings=valuation_success_warnings(
            existing_warnings=existing_warnings,
            result=result,
            repriced=True,
        ),
        timing_status="success",
        provider_state="valued",
        progress_state="verified",
        risk_flags=[],
    )


def ai_refinement_failed_outcome(
    *,
    current_state: str,
    existing_warnings: list[str],
) -> AiRefinementOutcome:
    return AiRefinementOutcome(
        state=current_state,
        state_reason="unknown",
        provider_state="valued",
        warnings=list(dict.fromkeys([*existing_warnings, AI_REFINEMENT_FAILED_WARNING])),
    )


def ai_refinement_retained_outcome(
    *,
    current_state: str,
    existing_warnings: list[str],
) -> AiRefinementOutcome:
    state = "verified" if current_state == "fast_priced" else current_state
    return AiRefinementOutcome(
        state=state,
        state_reason="ai_refinement_completed",
        provider_state="valued",
        warnings=list(dict.fromkeys([*existing_warnings, AI_REFINEMENT_RETAINED_WARNING])),
    )


def ai_refinement_valuation_failed_outcome(
    *,
    current_state: str,
    existing_warnings: list[str],
) -> AiRefinementOutcome:
    state = "verified" if current_state == "fast_priced" else current_state
    return AiRefinementOutcome(
        state=state,
        state_reason="ai_refinement_completed",
        provider_state="degraded",
        warnings=list(
            dict.fromkeys([*existing_warnings, AI_REFINEMENT_VALUATION_FAILED_WARNING])
        ),
        risk_flag="ai_refinement_valuation_failed",
    )


def ai_refinement_success_outcome(
    *,
    existing_warnings: list[str],
    result: ValuationResult,
) -> AiRefinementOutcome:
    warnings = [*existing_warnings, AI_REFINEMENT_UPDATED_WARNING]
    if result.evidence_kind == "active_listing_proxy":
        warnings.append(ACTIVE_LISTING_PROXY_WARNING)
    return AiRefinementOutcome(
        state="verified",
        state_reason="ai_refinement_completed",
        provider_state="valued",
        warnings=list(dict.fromkeys(warnings)),
        risk_flag="ai_evidence_refined",
    )


def late_sold_success_warnings(
    *,
    existing_warnings: list[str],
    result: ValuationResult,
    cache_warning: str | None = None,
) -> list[str]:
    warnings = list(existing_warnings)
    if cache_warning:
        warnings.append(cache_warning)
    if result.evidence_kind == "sold_transaction":
        warnings = [
            warning
            for warning in warnings
            if "active listing asking prices only" not in warning
        ]
    return warnings


def identity_correction_repricing_failed_warnings(
    existing_warnings: list[str],
) -> list[str]:
    return [*existing_warnings, IDENTITY_CORRECTION_REPRICING_FAILED_WARNING]


def identity_correction_success_warnings(
    *,
    existing_warnings: list[str],
    result: ValuationResult,
) -> list[str]:
    return list(
        dict.fromkeys(
            valuation_success_warnings(
                existing_warnings=[*existing_warnings, IDENTITY_CORRECTION_RERUN_WARNING],
                result=result,
            )
        )
    )


def identity_correction_valuation_failed_warnings(
    existing_warnings: list[str],
) -> list[str]:
    return list(dict.fromkeys([*existing_warnings, IDENTITY_CORRECTION_RERUN_WARNING]))


def identity_correction_repricing_failed_outcome(
    existing_warnings: list[str],
) -> IdentityCorrectionOutcome:
    return IdentityCorrectionOutcome(
        state="degraded",
        state_reason="identity_correction_priced",
        provider_state="degraded",
        warnings=identity_correction_repricing_failed_warnings(existing_warnings),
    )


def identity_correction_success_outcome(
    *,
    existing_warnings: list[str],
    result: ValuationResult,
) -> IdentityCorrectionOutcome:
    return IdentityCorrectionOutcome(
        state="completed",
        state_reason="identity_correction_priced",
        provider_state="valued",
        warnings=identity_correction_success_warnings(
            existing_warnings=existing_warnings,
            result=result,
        ),
    )


def identity_correction_valuation_failed_outcome(
    existing_warnings: list[str],
) -> IdentityCorrectionOutcome:
    return IdentityCorrectionOutcome(
        state="degraded",
        state_reason="identity_correction_priced",
        provider_state="degraded",
        warnings=identity_correction_valuation_failed_warnings(existing_warnings),
    )
