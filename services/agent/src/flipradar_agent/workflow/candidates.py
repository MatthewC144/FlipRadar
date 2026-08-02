from __future__ import annotations

from dataclasses import dataclass

from flipradar_contracts import (
    Candidate,
    CandidateVerificationResult,
    PricingQueryPlan,
    ProductIdentity,
)

from ..identity import (
    IdentityNormalizationResult,
    IdentityNormalizerPort,
    build_pricing_query_plan,
    build_product_identity,
)
from ..verification import reorder_candidates_by_verification


AMBIGUOUS_VERIFICATION_WARNING = (
    "Exact version was not verified; the fast estimate remains available and should be manually checked."
)
REPRICE_WITH_VERIFIED_CANDIDATE_WARNING = (
    "Verifier selected a different candidate; repricing with the verified candidate."
)
INVALID_REPRICE_TARGET_WARNING = (
    "Verifier suggested a different candidate, but it was not a valid repricing target."
)
VERIFICATION_BLOCKED_PRICING_WARNING = (
    "Exact version was not verified; verifier failure did not remove the fast estimate."
)


@dataclass(frozen=True)
class CandidateVerificationDecision:
    candidates: list[Candidate]
    warnings: list[str]
    reprice_requested: bool


@dataclass(frozen=True)
class CandidateVerificationPricingContext:
    candidates: list[Candidate]
    identity_normalization: IdentityNormalizationResult | None
    product_identity: ProductIdentity | None
    pricing_query_plan: PricingQueryPlan | None
    warnings: list[str]
    reprice_requested: bool


def verification_requests_repricing(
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


def apply_candidate_verification(
    *,
    candidates: list[Candidate],
    verification: CandidateVerificationResult,
    existing_warnings: list[str] | None = None,
) -> CandidateVerificationDecision:
    warnings = list(existing_warnings or [])
    active_candidates = list(candidates)
    selected_candidate_index = verification.selected_candidate_index
    reprice_requested = verification_requests_repricing(
        verification,
        active_candidates,
    )
    if verification.pricing_allowed:
        if verification.status != "confirmed":
            warnings.append(AMBIGUOUS_VERIFICATION_WARNING)
        elif reprice_requested:
            active_candidates = reorder_candidates_by_verification(
                active_candidates,
                verification,
            )
            warnings.append(REPRICE_WITH_VERIFIED_CANDIDATE_WARNING)
        elif selected_candidate_index not in {None, 0}:
            warnings.append(INVALID_REPRICE_TARGET_WARNING)
    else:
        warnings.append(VERIFICATION_BLOCKED_PRICING_WARNING)
    return CandidateVerificationDecision(
        candidates=active_candidates,
        warnings=warnings,
        reprice_requested=reprice_requested,
    )


def apply_candidate_verification_for_pricing(
    *,
    candidates: list[Candidate],
    verification: CandidateVerificationResult,
    identity_normalization: IdentityNormalizationResult | None,
    product_identity: ProductIdentity | None,
    pricing_query_plan: PricingQueryPlan | None,
    identity_normalizer: IdentityNormalizerPort,
    existing_warnings: list[str] | None = None,
) -> CandidateVerificationPricingContext:
    decision = apply_candidate_verification(
        candidates=candidates,
        verification=verification,
        existing_warnings=existing_warnings,
    )
    active_identity_normalization = identity_normalization
    active_product_identity = product_identity
    active_pricing_query_plan = pricing_query_plan
    if decision.reprice_requested and decision.candidates:
        active_identity_normalization = identity_normalizer.normalize(
            decision.candidates[0].display_name
        )
        active_product_identity = build_product_identity(
            candidate=decision.candidates[0],
            normalization=active_identity_normalization,
        )
        active_pricing_query_plan = build_pricing_query_plan(active_product_identity)
    return CandidateVerificationPricingContext(
        candidates=decision.candidates,
        identity_normalization=active_identity_normalization,
        product_identity=active_product_identity,
        pricing_query_plan=active_pricing_query_plan,
        warnings=decision.warnings,
        reprice_requested=decision.reprice_requested,
    )


def candidate_for_pricing(
    candidate: Candidate,
    normalization: IdentityNormalizationResult | None,
    normalizer: IdentityNormalizerPort,
    query_plan: PricingQueryPlan | None = None,
) -> Candidate:
    if query_plan is not None and query_plan.primary_query.strip():
        return candidate.model_copy(
            update={"display_name": query_plan.primary_query.strip()}
        )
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
