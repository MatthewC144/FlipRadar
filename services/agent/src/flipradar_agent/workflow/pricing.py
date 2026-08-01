from __future__ import annotations

from dataclasses import dataclass

from flipradar_contracts import (
    Candidate,
    DomainError,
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
)
from .candidates import candidate_for_pricing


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


@dataclass(frozen=True)
class EvidenceRelevanceSelection:
    evidence: list[PriceEvidence]
    relevance: EvidenceRelevanceResult
    warnings: list[str]
    timing_status: str


def comp_provider_error(error: Exception) -> DomainError:
    code = getattr(error, "code", "COMP_PROVIDER_ERROR")
    if code not in _ALLOWED_COMP_ERROR_CODES:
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
        timing_status = "success"
        warnings = list(existing_warnings or [])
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
    return EvidenceRelevanceSelection(
        evidence=list(relevance.accepted_evidence),
        relevance=relevance,
        warnings=warnings,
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
