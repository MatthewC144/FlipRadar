from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from flipradar_contracts import (
    Candidate,
    CandidateVerificationResult,
    EvidenceDecision,
    PriceEvidence,
    WorkflowDiagnostics,
)

from ..comp import CompProviderPort
from ..evidence_relevance import EvidenceRelevanceResult
from ..identity import IdentityNormalizationResult
from ..identity import IdentityNormalizerPort
from ..identity import explain_pricing_risk
from ..recognition import CONFIRMATION_THRESHOLD, RecognitionPort


_CACHE_STATES = {
    "disabled",
    "not_checked",
    "miss",
    "fresh_hit",
    "stale_hit",
    "stale_refresh",
    "expired",
}


@dataclass(frozen=True)
class EvidenceDiagnosticsSummary:
    evidence_count: int
    active_evidence_count: int
    sold_evidence_count: int
    price_source: str
    active_price_only: bool


def provider_cache_state(provider: object) -> str:
    state = getattr(provider, "last_cache_state", None)
    return state if isinstance(state, str) and state in _CACHE_STATES else "disabled"


def price_source(evidence: list[PriceEvidence]) -> str:
    has_active = any(item.evidence_kind == "active_listing_proxy" for item in evidence)
    has_sold = any(item.evidence_kind == "sold_transaction" for item in evidence)
    if has_active and has_sold:
        return "mixed"
    if has_sold:
        return "sold_transaction"
    if has_active:
        return "active_listing_proxy"
    return "none"


def evidence_diagnostics_summary(
    evidence: list[PriceEvidence],
) -> EvidenceDiagnosticsSummary:
    active_count = sum(
        1 for item in evidence if item.evidence_kind == "active_listing_proxy"
    )
    sold_count = sum(1 for item in evidence if item.evidence_kind == "sold_transaction")
    return EvidenceDiagnosticsSummary(
        evidence_count=len(evidence),
        active_evidence_count=active_count,
        sold_evidence_count=sold_count,
        price_source=price_source(evidence),
        active_price_only=active_count > 0 and sold_count == 0,
    )


def evidence_diagnostics_update(
    evidence: list[PriceEvidence],
    evidence_decisions: list[EvidenceDecision] | None = None,
) -> dict[str, Any]:
    summary = evidence_diagnostics_summary(evidence)
    update: dict[str, Any] = {
        "evidence_count": summary.evidence_count,
        "active_evidence_count": summary.active_evidence_count,
        "sold_evidence_count": summary.sold_evidence_count,
        "price_source": summary.price_source,
    }
    if evidence_decisions is not None:
        rejected_count, rejection_reasons = rejected_evidence_summary(evidence_decisions)
        update.update(
            {
                "evidence_raw_count": len(evidence_decisions),
                "evidence_accepted_count": summary.evidence_count,
                "evidence_rejected_count": rejected_count,
                "evidence_rejection_reasons": rejection_reasons,
            }
        )
    return update


def append_unique_risk_flags(
    existing: list[str] | tuple[str, ...] | None,
    *flags: str | None,
    limit: int = 8,
) -> list[str]:
    merged = list(existing or [])
    for flag in flags:
        if flag is not None and flag not in merged:
            merged.append(flag)
    return merged[:limit]


def rejected_evidence_summary(
    evidence_decisions: list[EvidenceDecision],
) -> tuple[int, list[str]]:
    rejected = [decision for decision in evidence_decisions if not decision.accepted]
    reasons = list(
        dict.fromkeys(
            reason for decision in rejected for reason in decision.rejection_reasons
        )
    )[:8]
    return len(rejected), reasons


def identity_status(candidates: list[Candidate]) -> str:
    if not candidates:
        return "no_candidate"
    top = candidates[0]
    if top.confidence >= CONFIRMATION_THRESHOLD:
        return "confirmed"
    if top.confidence >= 0.6:
        return "candidate_available"
    return "low_confidence"


def identity_summary(candidates: list[Candidate]) -> str:
    if not candidates:
        return "AI identity pending or unavailable; no usable candidate was returned."
    top = candidates[0]
    confidence = int(round(top.confidence * 100))
    status = identity_status(candidates).replace("_", " ")
    return f"AI identity {status}: {top.display_name} ({confidence}%)."


def risk_flags(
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


def workflow_diagnostics(
    *,
    state: Mapping[str, Any],
    recognition: RecognitionPort,
    comps: CompProviderPort,
    provider_state: str,
    identity_normalizer: IdentityNormalizerPort,
    risk_flags_override: list[str] | None = None,
    provider_selection: dict[str, str | None] | None = None,
) -> WorkflowDiagnostics:
    candidates = state.get("candidates", [])
    candidate_verification = state.get("candidate_verification")
    evidence_relevance = state.get("evidence_relevance")
    evidence = state.get("evidence", [])
    top = candidates[0] if candidates else None
    recognition_cache_state = provider_cache_state(recognition)
    comp_cache_state = provider_cache_state(comps)
    evidence_summary = evidence_diagnostics_summary(evidence)
    provider_selection = provider_selection or {}
    provider_stats = comp_provider_diagnostics(comps)
    normalized = state.get("identity_normalization")
    if normalized is None and top is not None:
        normalized = identity_normalizer.normalize(top.display_name)
    active_risk_flags = risk_flags(
        candidates=candidates,
        evidence=evidence,
        recognition_cache_state=recognition_cache_state,
        comp_cache_state=comp_cache_state,
        existing=risk_flags_override,
        candidate_verification=candidate_verification,
    )
    risk_explanation = explain_pricing_risk(
        flags=active_risk_flags,
        normalized_identity=(
            normalized.normalized_identity
            if isinstance(normalized, IdentityNormalizationResult)
            else None
        ),
        evidence=evidence,
    )
    product_identity = state.get("product_identity")
    pricing_query_plan = state.get("pricing_query_plan")
    return WorkflowDiagnostics(
        provider_state=provider_state,
        recognition_cache_state=recognition_cache_state,
        comp_cache_state=comp_cache_state,
        ai_identity_status=identity_status(candidates),
        ai_identity_summary=identity_summary(candidates),
        top_candidate_confidence=top.confidence if top is not None else None,
        identity_anchor_count=len(top.identity_anchors or []) if top is not None else 0,
        candidate_count=len(candidates),
        evidence_count=evidence_summary.evidence_count,
        active_evidence_count=evidence_summary.active_evidence_count,
        sold_evidence_count=evidence_summary.sold_evidence_count,
        price_source=evidence_summary.price_source,
        selected_candidate_name=top.display_name if top is not None else None,
        selected_pricing_keyword=(
            normalized.pricing_keyword
            if isinstance(normalized, IdentityNormalizationResult)
            else None
        ),
        identity_normalizer_provider=(
            normalized.provider_id
            if isinstance(normalized, IdentityNormalizationResult)
            else None
        ),
        requested_identity_provider=provider_selection.get("requested_identity_provider"),
        effective_identity_provider=provider_selection.get("effective_identity_provider"),
        identity_provider_fallback_reason=provider_selection.get(
            "identity_provider_fallback_reason"
        ),
        normalized_identity=(
            normalized.normalized_identity
            if isinstance(normalized, IdentityNormalizationResult)
            else None
        ),
        identity_version=(
            product_identity.identity_version if product_identity is not None else None
        ),
        pricing_query_version=(
            pricing_query_plan.query_version if pricing_query_plan is not None else None
        ),
        primary_pricing_query=(
            pricing_query_plan.primary_query if pricing_query_plan is not None else None
        ),
        required_pricing_anchors=(
            pricing_query_plan.required_anchors
            if pricing_query_plan is not None
            else None
        ),
        risk_explanation=risk_explanation.summary,
        sold_raw_count=provider_stats.get("sold_raw_count"),
        sold_accepted_count=provider_stats.get("sold_accepted_count"),
        sold_rejected_count=provider_stats.get("sold_rejected_count"),
        sold_rejection_reasons=provider_stats.get("sold_rejection_reasons"),
        evidence_relevance_provider=(
            evidence_relevance.provider_id
            if isinstance(evidence_relevance, EvidenceRelevanceResult)
            else None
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
            evidence_relevance.raw_count
            if isinstance(evidence_relevance, EvidenceRelevanceResult)
            else None
        ),
        evidence_accepted_count=(
            evidence_relevance.accepted_count
            if isinstance(evidence_relevance, EvidenceRelevanceResult)
            else None
        ),
        evidence_rejected_count=(
            evidence_relevance.rejected_count
            if isinstance(evidence_relevance, EvidenceRelevanceResult)
            else None
        ),
        evidence_rejection_reasons=(
            list(evidence_relevance.rejection_reasons[:8])
            if isinstance(evidence_relevance, EvidenceRelevanceResult)
            else None
        ),
        requested_recognition_provider=provider_selection.get(
            "requested_recognition_provider"
        ),
        effective_recognition_provider=provider_selection.get(
            "effective_recognition_provider"
        ),
        requested_comp_provider=provider_selection.get("requested_comp_provider"),
        effective_comp_provider=provider_selection.get("effective_comp_provider"),
        requested_verifier_provider=provider_selection.get("requested_verifier_provider"),
        effective_verifier_provider=provider_selection.get("effective_verifier_provider"),
        verifier_fallback_reason=provider_selection.get("verifier_fallback_reason"),
        risk_flags=list(risk_explanation.flags),
    )


def comp_provider_diagnostics(provider: object) -> dict[str, Any]:
    source = provider_with_attribute(provider, "last_raw_count")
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


def provider_with_attribute(provider: object, attribute: str) -> object | None:
    if hasattr(provider, attribute):
        return provider
    inner = getattr(provider, "_inner", None)
    if inner is not None and inner is not provider:
        found = provider_with_attribute(inner, attribute)
        if found is not None:
            return found
    primary = getattr(provider, "primary", None)
    if primary is not None and primary is not provider:
        found = provider_with_attribute(primary, attribute)
        if found is not None:
            return found
    return None
