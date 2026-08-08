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
    blocked_context_bundles: list[_IdentityCandidateBundle] = []
    blocked_reason_warnings: list[str] = []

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
        blocked_context_bundles.append(bundle)
        if identity_gate.decision_reasons:
            blocked_reason_warnings.extend(
                f"Identity gate: {reason.replace('_', ' ')}"
                for reason in identity_gate.decision_reasons
            )

    if selected_bundle is None:
        selected_bundle = blocked_bundle
    if selected_bundle is None:
        raise RuntimeError("Identity normalization did not produce a bundle.")

    if selected_bundle.index > 0 and blocked_context_bundles:
        selected_bundle = _graft_high_signal_blocked_context(
            selected_bundle=selected_bundle,
            blocked_context_bundles=blocked_context_bundles,
        )

    selected_candidates = list(candidates)
    if selected_bundle.index > 0:
        selected = selected_candidates.pop(selected_bundle.index)
        selected_candidates.insert(0, selected)
        warnings.append(_TOP_CANDIDATE_BLOCKED_WARNING)
        warnings.extend(blocked_reason_warnings)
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


def _graft_high_signal_blocked_context(
    *,
    selected_bundle: _IdentityCandidateBundle,
    blocked_context_bundles: list[_IdentityCandidateBundle],
) -> _IdentityCandidateBundle:
    """Borrow only non-casting price anchors from blocked candidates.

    A blocked set/assortment candidate can still carry reliable product-line
    context such as `Deutschland Design` or `Premium`, while the later selected
    candidate carries the specific casting. This function deliberately never
    borrows casting/model text from blocked candidates.
    """

    selected_identity = selected_bundle.product_identity
    updates: dict[str, object] = {}
    field_confidence = dict(selected_identity.field_confidence or {})
    uncertain_fields = set(selected_identity.uncertain_fields or [])
    source_candidate_ids = list(selected_identity.source_candidate_ids or [])

    for blocked_bundle in blocked_context_bundles:
        blocked_identity = blocked_bundle.product_identity
        if blocked_identity.brand != selected_identity.brand:
            continue
        if not _blocked_context_is_safe(
            selected_identity=selected_identity,
            blocked_identity=blocked_identity,
        ):
            continue
        if not selected_identity.series and blocked_identity.series:
            updates["series"] = blocked_identity.series
            field_confidence["series"] = max(
                float(field_confidence.get("series") or 0.0),
                float((blocked_identity.field_confidence or {}).get("series") or 0.0),
            )
            uncertain_fields.discard("series")
        if (
            selected_identity.rarity_variant in {None, "Mainline"}
            and blocked_identity.rarity_variant
            and blocked_identity.rarity_variant != "Mainline"
        ):
            updates["rarity_variant"] = blocked_identity.rarity_variant
            field_confidence["rarity_variant"] = max(
                float(field_confidence.get("rarity_variant") or 0.0),
                float(
                    (blocked_identity.field_confidence or {}).get("rarity_variant")
                    or 0.0
                ),
            )
            uncertain_fields.discard("rarity_variant")
        for candidate_id in blocked_identity.source_candidate_ids or []:
            if candidate_id not in source_candidate_ids:
                source_candidate_ids.append(candidate_id)
        if updates:
            break

    if not updates:
        return selected_bundle

    product_identity = selected_identity.model_copy(
        update={
            **updates,
            "field_confidence": field_confidence,
            "uncertain_fields": list(dict.fromkeys(uncertain_fields)),
            "source_candidate_ids": source_candidate_ids,
        }
    )
    return _IdentityCandidateBundle(
        index=selected_bundle.index,
        identity_normalization=selected_bundle.identity_normalization,
        product_identity=product_identity,
        pricing_query_plan=build_pricing_query_plan(product_identity),
        identity_gate=selected_bundle.identity_gate,
    )


def _blocked_context_is_safe(
    *,
    selected_identity: ProductIdentity,
    blocked_identity: ProductIdentity,
) -> bool:
    selected_text = " ".join(
        [
            selected_identity.casting or "",
            selected_identity.model_name or "",
        ]
    ).casefold()
    blocked_text = " ".join(
        [
            blocked_identity.casting or "",
            blocked_identity.model_name or "",
        ]
    ).casefold()
    if not selected_text or not blocked_text:
        return False
    selected_tokens = {
        token for token in selected_text.replace("-", " ").split() if len(token) >= 4
    }
    blocked_tokens = {
        token for token in blocked_text.replace("-", " ").split() if len(token) >= 4
    }
    return bool(selected_tokens & blocked_tokens)
