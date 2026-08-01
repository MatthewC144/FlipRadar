from __future__ import annotations

from dataclasses import dataclass

from flipradar_contracts import Candidate, PricingQueryPlan, ProductIdentity

from ..identity import DeterministicIdentityNormalizer
from ..identity import IdentityNormalizationResult
from ..identity import IdentityNormalizerPort
from ..identity import PricingIdentityGateResult
from ..identity import assess_pricing_identity
from ..identity import build_pricing_query_plan
from ..identity import build_product_identity


_NORMALIZER_FALLBACK_WARNING = (
    "Identity normalization provider failed; deterministic pricing keyword was used."
)
_TOP_CANDIDATE_BLOCKED_WARNING = (
    "Top Lens result was blocked by identity gate; pricing candidate was selected from another Lens result."
)


@dataclass(frozen=True)
class IdentitySelectionResult:
    candidates: list[Candidate]
    selected_index: int
    identity_normalization: IdentityNormalizationResult
    product_identity: ProductIdentity
    pricing_query_plan: PricingQueryPlan
    identity_gate: PricingIdentityGateResult | None
    warnings: list[str]
    timing_status: str


@dataclass(frozen=True)
class _IdentityCandidateBundle:
    index: int
    identity_normalization: IdentityNormalizationResult
    product_identity: ProductIdentity
    pricing_query_plan: PricingQueryPlan
    identity_gate: PricingIdentityGateResult | None


def select_identity_for_pricing(
    *,
    candidates: list[Candidate],
    identity_normalizer: IdentityNormalizerPort,
    recognition_mode: str,
    existing_warnings: list[str] | None = None,
    max_candidates: int = 5,
) -> IdentitySelectionResult:
    if not candidates:
        raise ValueError("Identity selection requires at least one candidate.")

    warnings = list(existing_warnings or [])
    timing_status = "success"
    selected_bundle: _IdentityCandidateBundle | None = None
    blocked_bundle: _IdentityCandidateBundle | None = None

    for index, candidate in enumerate(candidates[:max_candidates]):
        try:
            identity_normalization = identity_normalizer.normalize(candidate.display_name)
        except Exception:
            identity_normalization = DeterministicIdentityNormalizer().normalize(
                candidate.display_name
            )
            timing_status = "error"
            warnings.append(_NORMALIZER_FALLBACK_WARNING)
        product_identity = build_product_identity(
            candidate=candidate,
            normalization=identity_normalization,
        )
        query_plan = build_pricing_query_plan(product_identity)
        identity_gate = (
            None
            if recognition_mode == "demo"
            else assess_pricing_identity(
                candidate=candidate,
                normalization=identity_normalization,
                identity=product_identity,
                query_plan=query_plan,
                candidates=candidates,
            )
        )
        bundle = _IdentityCandidateBundle(
            index=index,
            identity_normalization=identity_normalization,
            product_identity=product_identity,
            pricing_query_plan=query_plan,
            identity_gate=identity_gate,
        )
        if blocked_bundle is None:
            blocked_bundle = bundle
        if identity_gate is None or identity_gate.pricing_allowed:
            selected_bundle = bundle
            break

    if selected_bundle is None:
        selected_bundle = blocked_bundle
    if selected_bundle is None:
        raise RuntimeError("Identity normalization did not produce a bundle.")

    selected_candidates = list(candidates)
    if selected_bundle.index > 0:
        selected = selected_candidates.pop(selected_bundle.index)
        selected_candidates.insert(0, selected)
        warnings.append(_TOP_CANDIDATE_BLOCKED_WARNING)
    if (
        selected_bundle.identity_gate is not None
        and selected_bundle.identity_gate.decision_reasons
    ):
        warnings.extend(
            f"Identity gate: {reason.replace('_', ' ')}"
            for reason in selected_bundle.identity_gate.decision_reasons
        )

    return IdentitySelectionResult(
        candidates=selected_candidates,
        selected_index=selected_bundle.index,
        identity_normalization=selected_bundle.identity_normalization,
        product_identity=selected_bundle.product_identity,
        pricing_query_plan=selected_bundle.pricing_query_plan,
        identity_gate=selected_bundle.identity_gate,
        warnings=warnings,
        timing_status=timing_status,
    )
