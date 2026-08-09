from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
import json
import re
from time import monotonic
from typing import Any
from typing import Protocol
from uuid import uuid4

import httpx

from flipradar_contracts import EvidenceDecision, PriceEvidence

from .ai_observability import (
    AICostCalculator,
    AIInvocationTraceRecord,
    AIInvocationTraceStore,
    ModelPricingStore,
    VerificationRoutingDecisionRecord,
    VerificationRoutingDecisionStore,
    ai_trace_context,
    current_ai_trace_context,
    estimate_cost_from_pricing_store,
)


_HIGH_ACTIVE_ASKING_SOFT_THRESHOLD = Decimal("100.00")
_HIGH_ACTIVE_ASKING_VARIANT_GUARD_THRESHOLD = Decimal("50.00")
_RELATIVE_ACTIVE_OUTLIER_MULTIPLIER = Decimal("4")
_DISTINCTIVE_IDENTITY_GATE_MAX_MATCH = 0.85
_HIGH_PRICE_SUPPORT_SIGNAL = re.compile(
    r"\b(?:"
    r"super\s+treasure\s+hunt|"
    r"treasure\s+hunt|"
    r"s[./\-\s]?t[./\-\s]?h|"
    r"t[./\-\s]?hunt|"
    r"rlc|"
    r"red\s+line\s+club|"
    r"chase|"
    r"convention|"
    r"collector\s+edition|"
    r"mail[-\s]?in|"
    r"employee\s+exclusive|"
    r"prototype|"
    r"car\s+culture|"
    r"boulevard|"
    r"team\s+transport|"
    r"pop\s+culture|"
    r"elite\s+64|"
    r"legends\s+tour|"
    r"japan\s+historics|"
    r"ronin\s+run|"
    r"mountain\s+drifters|"
    r"fast\s+&\s+furious|"
    r"godzilla|"
    r"nissan\s+skyline|"
    r"\br34\b|"
    r"supra|"
    r"datsun\s+510|"
    r"83\s+chevy|"
    r"custom\s+62\s+chevy|"
    r"ferrari\s+f40|"
    r"rwb|"
    r"liberty\s+walk"
    r")\b",
    re.IGNORECASE,
)
_LISTING_FORM_PATTERNS = {
    "lot": re.compile(r"\blot\b", re.IGNORECASE),
    "set_or_case": re.compile(
        r"\b(?:"
        r"complete\s+set|"
        r"full\s+set|"
        r"factory\s+(?:sealed\s+)?set|"
        r"sealed\s+case|"
        r"solid\s+pack|"
        r"gift\s+pack|"
        r"case\s+(?:pack|of)|"
        r"casepack|"
        r"box\s+set|"
        r"boxed\s+set|"
        r"diorama\s+set|"
        r"set\s+of|"
        r"[2-9]\s*(?:piece|pc)\s+set|"
        r"\d+\s*(?:piece|pc)\s+set"
        r")\b",
        re.IGNORECASE,
    ),
    "set_count_parenthetical": re.compile(
        r"\bset\s*\(\s*\d+\s*\)",
        re.IGNORECASE,
    ),
    "multipack": re.compile(
        r"\b(?:"
        r"\d+(?:[ -](?:car|vehicle|truck|model))?[ -]?(?:pk|pack)|"
        r"\d+\s*(?:car|vehicle|model)s?\s+(?:lot|set|pack)|"
        r"[2-9]\s+hot\s+wheels\b|"
        r"(?:two|three|four|five|six|seven|eight|nine|ten)(?:\s+\S+){0,6}\s+(?:cars|vehicles|trucks|models)|"
        r"mix\s+\d+"
        r")\b",
        re.IGNORECASE,
    ),
    "pick_choose": re.compile(r"\b(?:pick|choose)\s+your\b", re.IGNORECASE),
    "bundle": re.compile(
        r"\b(?:bundle|multi[-\s]?pack|collection|assortment|factory\s+pack)\b",
        re.IGNORECASE,
    ),
    "condition_or_parts": re.compile(
        r"\b(?:"
        r"loose|"
        r"damaged|"
        r"cracked\s+blister|"
        r"open(?:ed)?\s+card|"
        r"repaint(?:ed)?|"
        r"customized|"
        r"wheel[-\s]?swap|"
        r"parts\s+only|"
        r"for\s+parts"
        r")\b",
        re.IGNORECASE,
    ),
    "digital_collectible_or_redemption": re.compile(
        r"\b(?:"
        r"nft|"
        r"nfts|"
        r"nftgarage|"
        r"nft\s+garage|"
        r"nfth|"
        r"physical\s+redemption|"
        r"redeemable|"
        r"redemption\s+(?:car|item|token)|"
        r"series\s+3\s+redemption"
        r")\b",
        re.IGNORECASE,
    ),
    "promotional_meal_toy": re.compile(
        r"\b(?:mcdonald'?s|happy\s+meal\s+toys?)\b",
        re.IGNORECASE,
    ),
}
_HIGH_PRICE_VARIANT_SIGNAL_PATTERNS = {
    "boulevard": re.compile(r"\bboulevard\b", re.IGNORECASE),
    "car_culture": re.compile(r"\bcar\s+culture\b", re.IGNORECASE),
    "chase": re.compile(r"\bchase\b", re.IGNORECASE),
    "collector_edition": re.compile(r"\bcollector\s+edition\b", re.IGNORECASE),
    "convention": re.compile(r"\bconvention\b", re.IGNORECASE),
    "elite_64": re.compile(r"\belite\s+64\b", re.IGNORECASE),
    "employee_exclusive": re.compile(r"\bemployee\s+exclusive\b", re.IGNORECASE),
    "japan_historics": re.compile(r"\bjapan\s+historics\b", re.IGNORECASE),
    "legends_tour": re.compile(r"\blegends\s+tour\b", re.IGNORECASE),
    "mail_in": re.compile(r"\bmail[-\s]?in\b", re.IGNORECASE),
    "premium": re.compile(r"\bpremium\b", re.IGNORECASE),
    "prototype": re.compile(r"\bprototype\b", re.IGNORECASE),
    "red_line_club": re.compile(r"\b(?:rlc|red\s+line\s+club)\b", re.IGNORECASE),
    "super_treasure_hunt": re.compile(
        r"\b(?:super\s+treasure\s+hunt|s[./\-\s]?t[./\-\s]?h)\b",
        re.IGNORECASE,
    ),
    "team_transport": re.compile(r"\bteam\s+transport\b", re.IGNORECASE),
    "treasure_hunt": re.compile(
        r"\b(?:treasure\s+hunt|t[./\-\s]?hunt)\b",
        re.IGNORECASE,
    ),
}
_DISTINCTIVE_IDENTITY_TOKEN_NOISE = {
    "a",
    "and",
    "blue",
    "card",
    "carded",
    "car",
    "cars",
    "chase",
    "collectible",
    "collector",
    "diecast",
    "for",
    "green",
    "hot",
    "hw",
    "hunt",
    "mainline",
    "mattel",
    "model",
    "new",
    "of",
    "orange",
    "premium",
    "red",
    "regular",
    "series",
    "silver",
    "super",
    "the",
    "th",
    "t",
    "to",
    "treasure",
    "vehicle",
    "wheels",
    "white",
    "with",
    "yellow",
}
_TOKEN = re.compile(r"[a-z0-9]+", re.IGNORECASE)


@dataclass(frozen=True)
class EvidenceRelevanceItem:
    provider_item_ref: str
    accepted: bool
    rejection_reasons: tuple[str, ...]
    risk_flags: tuple[str, ...] = ()


@dataclass(frozen=True)
class EvidenceRelevanceResult:
    provider_id: str
    raw_count: int
    accepted_count: int
    rejected_count: int
    accepted_evidence: tuple[PriceEvidence, ...]
    items: tuple[EvidenceRelevanceItem, ...]

    @property
    def rejection_reasons(self) -> tuple[str, ...]:
        reasons: list[str] = []
        for item in self.items:
            reasons.extend(item.rejection_reasons)
        return tuple(dict.fromkeys(reasons))

    def decisions(self, evidence: list[PriceEvidence]) -> tuple[EvidenceDecision, ...]:
        by_ref = {item.provider_item_ref: item for item in evidence}
        decisions: list[EvidenceDecision] = []
        for item in self.items:
            evidence_item = by_ref.get(item.provider_item_ref)
            reasons = list(item.rejection_reasons)
            risk_flags = list(item.risk_flags)
            decisions.append(
                EvidenceDecision(
                    evidence_id=item.provider_item_ref,
                    accepted=item.accepted,
                    relevance_score=0.85 if item.accepted and risk_flags else 1.0 if item.accepted else 0.0,
                    matched_anchors=[],
                    missing_anchors=[],
                    conflicting_fields=[],
                    rejection_reasons=reasons,
                    risk_flags=risk_flags,
                    verifier_provider=self.provider_id,
                    verifier_version=self.provider_id,
                    evidence_kind=(
                        evidence_item.evidence_kind if evidence_item is not None else None
                    ),
                    source_title=(
                        evidence_item.source_title if evidence_item is not None else None
                    ),
                )
            )
        return tuple(decisions)


class EvidenceRelevanceVerifierPort(Protocol):
    adapter_id: str

    def verify(
        self,
        *,
        normalized_identity: str | None,
        evidence: list[PriceEvidence],
    ) -> EvidenceRelevanceResult:
        """Filter provider evidence before deterministic valuation."""
        ...


@dataclass(frozen=True)
class DeterministicEvidenceRelevanceVerifier:
    adapter_id: str = "deterministic-evidence-relevance-v1"
    minimum_identity_match: float = 0.60

    def verify(
        self,
        *,
        normalized_identity: str | None,
        evidence: list[PriceEvidence],
    ) -> EvidenceRelevanceResult:
        accepted: list[PriceEvidence] = []
        items: list[EvidenceRelevanceItem] = []
        active_peer_center = _active_peer_center(evidence)
        for item in evidence:
            reasons = self._rejection_reasons(
                normalized_identity=normalized_identity,
                evidence=item,
                active_peer_center=active_peer_center,
            )
            risk_flags = self._risk_flags(
                normalized_identity=normalized_identity,
                evidence=item,
                rejection_reasons=reasons,
            )
            if reasons:
                items.append(
                    EvidenceRelevanceItem(
                        provider_item_ref=item.provider_item_ref,
                        accepted=False,
                        rejection_reasons=tuple(reasons),
                        risk_flags=tuple(risk_flags),
                    )
                )
                continue
            accepted.append(item)
            items.append(
                EvidenceRelevanceItem(
                    provider_item_ref=item.provider_item_ref,
                    accepted=True,
                    rejection_reasons=(),
                    risk_flags=tuple(risk_flags),
                )
            )
        return EvidenceRelevanceResult(
            provider_id=self.adapter_id,
            raw_count=len(evidence),
            accepted_count=len(accepted),
            rejected_count=len(evidence) - len(accepted),
            accepted_evidence=tuple(accepted),
            items=tuple(items),
        )

    def _rejection_reasons(
        self,
        *,
        normalized_identity: str | None,
        evidence: PriceEvidence,
        active_peer_center: Decimal | None,
    ) -> list[str]:
        reasons: list[str] = []
        if evidence.identity_match < self.minimum_identity_match:
            reasons.append("identity_match_below_evidence_threshold")
        title = evidence.source_title or ""
        title_forms = _listing_forms(title)
        identity_forms = _listing_forms(normalized_identity or "")
        if title_forms - identity_forms:
            reasons.append("marketplace_listing_form_ineligible")
        if (
            not reasons
            and evidence.identity_match < _DISTINCTIVE_IDENTITY_GATE_MAX_MATCH
            and _missing_distinctive_identity_tokens(
                normalized_identity=normalized_identity,
                listing_title=title,
            )
        ):
            reasons.append("distinctive_identity_tokens_missing")
        if (
            _is_guarded_high_active_asking(evidence)
            and _missing_distinctive_identity_tokens(
                normalized_identity=normalized_identity,
                listing_title=title,
            )
        ):
            reasons.append("high_active_asking_distinctive_identity_gap")
        if _has_unsupported_high_price_variant_signal(
            normalized_identity=normalized_identity,
            evidence=evidence,
        ):
            reasons.append("high_active_asking_variant_signal_not_in_identity")
        if _is_unsupported_relative_active_outlier(
            normalized_identity=normalized_identity,
            evidence=evidence,
            active_peer_center=active_peer_center,
        ):
            reasons.append("active_asking_relative_outlier_without_support")
        return reasons

    def _risk_flags(
        self,
        *,
        normalized_identity: str | None,
        evidence: PriceEvidence,
        rejection_reasons: list[str],
    ) -> list[str]:
        flags: list[str] = []
        if not _is_high_active_asking(evidence):
            return flags
        if _has_high_price_support_signal(
            normalized_identity=normalized_identity,
            evidence=evidence,
        ):
            flags.append("high_active_asking_supported_by_identity_signal")
        elif "active_asking_relative_outlier_without_support" not in rejection_reasons:
            flags.append("high_active_asking_needs_manual_verification")
        return flags


@dataclass(frozen=True)
class ConditionalEvidenceRelevanceConfig:
    escalate_on_accepted_risk_flags: bool = True


class ConditionalEvidenceRelevanceVerifier:
    """Risk-triggered wrapper for optional model-backed evidence verification.

    The deterministic verifier is always executed first. The delegate verifier is
    only called when policy says the evidence batch is worth slower/deeper
    reasoning. This keeps clean scans on the fast deterministic path while
    preserving a seam for future async refinement.
    """

    adapter_id = "conditional-evidence-relevance-v1"

    def __init__(
        self,
        *,
        delegate: EvidenceRelevanceVerifierPort,
        baseline: EvidenceRelevanceVerifierPort | None = None,
        config: ConditionalEvidenceRelevanceConfig | None = None,
        routing_store: VerificationRoutingDecisionStore | None = None,
    ) -> None:
        self._delegate = delegate
        self._baseline = baseline or DeterministicEvidenceRelevanceVerifier()
        self._config = config or ConditionalEvidenceRelevanceConfig()
        self._routing_store = routing_store

    def verify(
        self,
        *,
        normalized_identity: str | None,
        evidence: list[PriceEvidence],
    ) -> EvidenceRelevanceResult:
        baseline = self._baseline.verify(
            normalized_identity=normalized_identity,
            evidence=evidence,
        )
        if not self._should_escalate(baseline):
            self._record_routing_decision(
                baseline=baseline,
                action="skip",
                budget_class="fast",
                requested_verifiers=(),
            )
            return baseline
        reason_codes = _routing_reason_codes_for_evidence(baseline)
        decision_id = self._record_routing_decision(
            baseline=baseline,
            action="evidence_verify",
            budget_class="standard",
            requested_verifiers=("evidence_ai",),
            reason_codes=reason_codes,
        )
        with ai_trace_context(
            routing_decision_id=decision_id,
            routing_reason_codes=reason_codes,
        ):
            return self._delegate.verify(
                normalized_identity=normalized_identity,
                evidence=evidence,
            )

    @property
    def baseline_verifier(self) -> EvidenceRelevanceVerifierPort:
        return self._baseline

    def _should_escalate(self, baseline: EvidenceRelevanceResult) -> bool:
        if not self._config.escalate_on_accepted_risk_flags:
            return False
        return any(item.accepted and item.risk_flags for item in baseline.items)

    def _record_routing_decision(
        self,
        *,
        baseline: EvidenceRelevanceResult,
        action: str,
        budget_class: str,
        requested_verifiers: tuple[str, ...],
        reason_codes: tuple[str, ...] | None = None,
    ) -> int | None:
        if self._routing_store is None:
            return None
        context = current_ai_trace_context()
        try:
            return self._routing_store.record(
                VerificationRoutingDecisionRecord(
                    scan_id=context.scan_id,
                    operation_id=context.operation_id,
                    stage="verify_evidence_relevance",
                    action=action,
                    budget_class=budget_class,
                    reason_codes=(
                        reason_codes
                        if reason_codes is not None
                        else ("clean_evidence_baseline",)
                    ),
                    requested_verifiers=requested_verifiers,
                    context={
                        "raw_count": baseline.raw_count,
                        "accepted_count": baseline.accepted_count,
                        "rejected_count": baseline.rejected_count,
                    },
                )
            )
        except Exception:
            return None


def verify_evidence_relevance(
    *,
    normalized_identity: str | None,
    evidence: list[PriceEvidence],
) -> EvidenceRelevanceResult:
    return DeterministicEvidenceRelevanceVerifier().verify(
        normalized_identity=normalized_identity,
        evidence=evidence,
    )


class OpenAIEvidenceRelevanceVerifier:
    """OpenAI-compatible evidence relevance verifier seam.

    This provider only decides whether retrieved evidence should be accepted
    before deterministic valuation. It must not output prices or valuation
    arithmetic.
    """

    adapter_id = "openai-evidence-relevance-v1"
    endpoint = "https://api.openai.com/v1/responses"

    def __init__(
        self,
        *,
        api_key: str,
        model: str = "gpt-5.6",
        client: httpx.Client | None = None,
        timeout_seconds: float = 4.0,
        trace_store: AIInvocationTraceStore | None = None,
        pricing_store: ModelPricingStore | None = None,
        cost_calculator: AICostCalculator | None = None,
        prompt_id: str = "evidence-relevance",
        prompt_version: str = "v1",
        schema_version: str = "v1",
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._client = client or httpx.Client(timeout=timeout_seconds)
        self._timeout_seconds = timeout_seconds
        self._fallback = DeterministicEvidenceRelevanceVerifier()
        self._trace_store = trace_store
        self._pricing_store = pricing_store
        self._cost_calculator = cost_calculator
        self._prompt_id = prompt_id
        self._prompt_version = prompt_version
        self._schema_version = schema_version

    def verify(
        self,
        *,
        normalized_identity: str | None,
        evidence: list[PriceEvidence],
    ) -> EvidenceRelevanceResult:
        baseline = self._fallback.verify(
            normalized_identity=normalized_identity,
            evidence=evidence,
        )
        if not evidence:
            return EvidenceRelevanceResult(
                provider_id=self.adapter_id,
                raw_count=0,
                accepted_count=0,
                rejected_count=0,
                accepted_evidence=(),
                items=(),
            )
        started_at = _now()
        started = monotonic()
        usage: _UsageTokens | None = None
        try:
            response = self._client.post(
                self.endpoint,
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Content-Type": "application/json",
                },
                json=self._payload(
                    normalized_identity=normalized_identity,
                    evidence=evidence,
                    baseline=baseline,
                ),
                timeout=self._timeout_seconds,
            )
            response.raise_for_status()
            response_payload = response.json()
            usage = _usage_tokens(response_payload)
            data = _json_object_from_text(_extract_response_text(response_payload))
            decisions = _parse_decisions(data.get("decisions"))
            by_ref = {item.provider_item_ref: item for item in evidence}
            baseline_by_ref = {item.provider_item_ref: item for item in baseline.items}
            accepted: list[PriceEvidence] = []
            items: list[EvidenceRelevanceItem] = []
            for item in evidence:
                decision = decisions.get(item.provider_item_ref)
                if decision is None:
                    baseline_item = baseline_by_ref[item.provider_item_ref]
                    accepted_flag = baseline_item.accepted
                    reasons = baseline_item.rejection_reasons
                    risk_flags = baseline_item.risk_flags
                else:
                    accepted_flag = decision["accepted"]
                    reasons = decision["rejection_reasons"]
                    risk_flags = decision["risk_flags"]
                if accepted_flag:
                    accepted.append(by_ref[item.provider_item_ref])
                items.append(
                    EvidenceRelevanceItem(
                        provider_item_ref=item.provider_item_ref,
                        accepted=accepted_flag,
                        rejection_reasons=tuple(reasons),
                        risk_flags=tuple(risk_flags),
                    )
                )
            result = EvidenceRelevanceResult(
                provider_id=self.adapter_id,
                raw_count=len(evidence),
                accepted_count=len(accepted),
                rejected_count=len(evidence) - len(accepted),
                accepted_evidence=tuple(accepted),
                items=tuple(items),
            )
            self._record_trace(
                started_at=started_at,
                latency_ms=_elapsed_ms(started),
                status="success",
                output_parse_status="success",
                usage=usage,
                decision_changed=_accepted_refs(result) != _accepted_refs(baseline),
                metadata={
                    "raw_count": result.raw_count,
                    "baseline_accepted_count": baseline.accepted_count,
                    "model_accepted_count": result.accepted_count,
                },
            )
            return result
        except httpx.TimeoutException as error:
            self._record_trace(
                started_at=started_at,
                latency_ms=_elapsed_ms(started),
                status="timeout",
                fallback_used=True,
                usage=usage,
                error_code="evidence_verifier_timeout",
                error_message=str(error),
            )
            raise
        except httpx.HTTPStatusError as error:
            self._record_trace(
                started_at=started_at,
                latency_ms=_elapsed_ms(started),
                status="provider_error",
                fallback_used=True,
                usage=usage,
                error_code="evidence_verifier_provider_error",
                error_message=str(error),
            )
            raise
        except (json.JSONDecodeError, ValueError, TypeError) as error:
            self._record_trace(
                started_at=started_at,
                latency_ms=_elapsed_ms(started),
                status="parse_error",
                output_parse_status="parse_error",
                fallback_used=True,
                usage=usage,
                error_code="evidence_verifier_parse_error",
                error_message=str(error),
            )
            raise

    def _payload(
        self,
        *,
        normalized_identity: str | None,
        evidence: list[PriceEvidence],
        baseline: EvidenceRelevanceResult,
    ) -> dict[str, Any]:
        baseline_by_ref = {item.provider_item_ref: item for item in baseline.items}
        prompt = {
            "task": "Decide whether each marketplace evidence row is relevant to the normalized product identity.",
            "rules": [
                "Return JSON only.",
                "Do not output prices, valuation arithmetic, or max bid advice.",
                "Reject lots, pick-your listings, multipacks, and sets unless the normalized identity explicitly indicates that form.",
                "Reject evidence that clearly refers to a different casting/version.",
                "When unsure, prefer rejection for valuation safety.",
            ],
            "normalized_identity": normalized_identity,
            "evidence": [
                {
                    "provider_item_ref": item.provider_item_ref,
                    "evidence_kind": item.evidence_kind,
                    "source_title": item.source_title,
                    "identity_match": item.identity_match,
                    "deterministic_baseline": {
                        "accepted": baseline_by_ref[item.provider_item_ref].accepted,
                        "rejection_reasons": list(
                            baseline_by_ref[item.provider_item_ref].rejection_reasons
                        ),
                        "risk_flags": list(
                            baseline_by_ref[item.provider_item_ref].risk_flags
                        ),
                    },
                }
                for item in evidence[:12]
            ],
            "output_schema": {
                "decisions": [
                    {
                        "provider_item_ref": "string from input",
                        "accepted": "boolean",
                        "rejection_reasons": "short string array",
                        "risk_flags": "short string array for accepted-but-risky evidence",
                    }
                ]
            },
        }
        return {
            "model": self._model,
            "input": [
                {
                    "role": "user",
                    "content": [{"type": "input_text", "text": json.dumps(prompt)}],
                }
            ],
            "max_output_tokens": 500,
        }

    def _record_trace(
        self,
        *,
        started_at: str,
        latency_ms: int,
        status: str,
        usage: _UsageTokens | None,
        output_parse_status: str | None = None,
        fallback_used: bool = False,
        decision_changed: bool = False,
        error_code: str | None = None,
        error_message: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        if self._trace_store is None:
            return
        context = current_ai_trace_context()
        reason_codes = context.routing_reason_codes or ("evidence_provider_configured",)
        try:
            self._trace_store.record(
                AIInvocationTraceRecord(
                    call_id=str(uuid4()),
                    scan_id=context.scan_id,
                    operation_id=context.operation_id,
                    task_type="evidence_verification",
                    provider="openai",
                    effective_provider="openai",
                    model=self._model,
                    prompt_id=self._prompt_id,
                    prompt_version=self._prompt_version,
                    schema_version=self._schema_version,
                    routing_decision_id=context.routing_decision_id,
                    routing_reason_codes=reason_codes,
                    started_at=started_at,
                    completed_at=_now(),
                    latency_ms=latency_ms,
                    input_tokens=usage.input_tokens if usage is not None else None,
                    output_tokens=usage.output_tokens if usage is not None else None,
                    reasoning_tokens=(
                        usage.reasoning_tokens if usage is not None else None
                    ),
                    total_tokens=usage.total_tokens if usage is not None else None,
                    estimated_cost_usd=estimate_cost_from_pricing_store(
                        pricing_store=self._pricing_store,
                        cost_calculator=self._cost_calculator,
                        provider="openai",
                        model=self._model,
                        input_tokens=usage.input_tokens if usage is not None else None,
                        output_tokens=usage.output_tokens if usage is not None else None,
                        reasoning_tokens=(
                            usage.reasoning_tokens if usage is not None else None
                        ),
                    ),
                    usage_status="available" if usage is not None else "unavailable",
                    status=status,
                    fallback_used=fallback_used,
                    output_parse_status=output_parse_status,
                    decision_changed=decision_changed,
                    valuation_recalculated=False,
                    error_code=error_code,
                    error_message=error_message,
                    metadata=metadata,
                )
            )
        except Exception:
            return


def _listing_forms(value: str) -> set[str]:
    if not value:
        return set()
    return {
        name
        for name, pattern in _LISTING_FORM_PATTERNS.items()
        if pattern.search(value)
    }


def _missing_distinctive_identity_tokens(
    *,
    normalized_identity: str | None,
    listing_title: str,
) -> bool:
    """Reject cross-casting matches that only share generic Hot Wheels terms."""
    identity_tokens = _distinctive_identity_tokens(normalized_identity or "")
    if len(identity_tokens) < 2:
        return False
    listing_tokens = set(_TOKEN.findall(listing_title.casefold()))
    matched = identity_tokens & listing_tokens
    required = max(2, (len(identity_tokens) * 2 + 2) // 3)
    return len(matched) < required


def _distinctive_identity_tokens(value: str) -> set[str]:
    tokens: set[str] = set()
    for token in _TOKEN.findall(value.casefold()):
        if token.isdigit() and len(token) == 4:
            continue
        if token in _DISTINCTIVE_IDENTITY_TOKEN_NOISE:
            continue
        tokens.add(token)
    return tokens


def _active_peer_center(evidence: list[PriceEvidence]) -> Decimal | None:
    values: list[Decimal] = []
    for item in evidence:
        if item.evidence_kind != "active_listing_proxy" or item.amount.currency != "USD":
            continue
        try:
            amount = Decimal(item.amount.amount)
        except (InvalidOperation, TypeError, ValueError):
            continue
        if amount > 0:
            values.append(amount)
    if len(values) < 3:
        return None
    return _median(values)


def _is_high_active_asking(evidence: PriceEvidence) -> bool:
    amount = _active_asking_amount(evidence)
    return amount is not None and amount > _HIGH_ACTIVE_ASKING_SOFT_THRESHOLD


def _is_guarded_high_active_asking(evidence: PriceEvidence) -> bool:
    amount = _active_asking_amount(evidence)
    return amount is not None and amount >= _HIGH_ACTIVE_ASKING_VARIANT_GUARD_THRESHOLD


def _active_asking_amount(evidence: PriceEvidence) -> Decimal | None:
    if (
        evidence.evidence_kind != "active_listing_proxy"
        or evidence.price_basis != "active_asking"
        or evidence.amount.currency != "USD"
    ):
        return None
    try:
        return Decimal(evidence.amount.amount)
    except (InvalidOperation, TypeError, ValueError):
        return None


def _is_unsupported_relative_active_outlier(
    *,
    normalized_identity: str | None,
    evidence: PriceEvidence,
    active_peer_center: Decimal | None,
) -> bool:
    if active_peer_center is None or active_peer_center <= 0:
        return False
    try:
        amount = Decimal(evidence.amount.amount)
    except (InvalidOperation, TypeError, ValueError):
        return False
    if amount <= max(
        _HIGH_ACTIVE_ASKING_SOFT_THRESHOLD,
        active_peer_center * _RELATIVE_ACTIVE_OUTLIER_MULTIPLIER,
    ):
        return False
    return not _has_high_price_support_signal(
        normalized_identity=normalized_identity,
        evidence=evidence,
    )


def _has_high_price_support_signal(
    *,
    normalized_identity: str | None,
    evidence: PriceEvidence,
) -> bool:
    combined_identity = f"{normalized_identity or ''} {evidence.source_title or ''}"
    return bool(_HIGH_PRICE_SUPPORT_SIGNAL.search(combined_identity))


def _has_unsupported_high_price_variant_signal(
    *,
    normalized_identity: str | None,
    evidence: PriceEvidence,
) -> bool:
    if not _is_guarded_high_active_asking(evidence):
        return False
    title_signals = _high_price_variant_signals(evidence.source_title or "")
    if not title_signals:
        return False
    identity_signals = _high_price_variant_signals(normalized_identity or "")
    unsupported = title_signals - identity_signals
    if "super_treasure_hunt" in identity_signals:
        unsupported.discard("treasure_hunt")
    if "red_line_club" in identity_signals:
        unsupported.discard("collector_edition")
    if "japan_historics" in identity_signals:
        unsupported.discard("car_culture")
    return bool(unsupported)


def _high_price_variant_signals(value: str) -> set[str]:
    return {
        name
        for name, pattern in _HIGH_PRICE_VARIANT_SIGNAL_PATTERNS.items()
        if pattern.search(value)
    }


def _median(values: list[Decimal]) -> Decimal:
    ordered = sorted(values)
    midpoint = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[midpoint]
    return (ordered[midpoint - 1] + ordered[midpoint]) / Decimal("2")


def _extract_response_text(payload: dict[str, Any]) -> str:
    direct = payload.get("output_text")
    if isinstance(direct, str) and direct.strip():
        return direct
    texts: list[str] = []
    for output in payload.get("output", []):
        if not isinstance(output, dict):
            continue
        for content in output.get("content", []):
            if not isinstance(content, dict):
                continue
            text = content.get("text")
            if isinstance(text, str):
                texts.append(text)
    return "\n".join(texts)


def _json_object_from_text(text: str) -> dict[str, Any]:
    raw = text.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        raw = raw.removeprefix("json").strip()
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        start = raw.find("{")
        end = raw.rfind("}")
        if start < 0 or end <= start:
            raise
        value = json.loads(raw[start : end + 1])
    if not isinstance(value, dict):
        raise ValueError("Evidence relevance response JSON must be an object.")
    return value


def _parse_decisions(value: object) -> dict[str, dict[str, object]]:
    if not isinstance(value, list):
        return {}
    decisions: dict[str, dict[str, object]] = {}
    for item in value[:12]:
        if not isinstance(item, dict):
            continue
        provider_item_ref = item.get("provider_item_ref")
        if not isinstance(provider_item_ref, str) or not provider_item_ref.strip():
            continue
        accepted = bool(item.get("accepted"))
        reasons = _bounded_string_tuple(
            item.get("rejection_reasons"),
            limit=6,
            max_length=96,
        )
        risk_flags = _bounded_string_tuple(
            item.get("risk_flags"),
            limit=6,
            max_length=96,
        )
        decisions[provider_item_ref.strip()] = {
            "accepted": accepted,
            "rejection_reasons": reasons if not accepted else (),
            "risk_flags": risk_flags if accepted else (),
        }
    return decisions


def _bounded_string_tuple(
    value: object,
    *,
    limit: int,
    max_length: int,
) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    items: list[str] = []
    for item in value[:limit]:
        if isinstance(item, str) and item.strip():
            items.append(item.strip()[:max_length])
    return tuple(items)


@dataclass(frozen=True)
class _UsageTokens:
    input_tokens: int | None
    output_tokens: int | None
    reasoning_tokens: int | None
    total_tokens: int | None


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _elapsed_ms(started: float) -> int:
    return max(0, int((monotonic() - started) * 1000))


def _usage_tokens(payload: dict[str, Any]) -> _UsageTokens | None:
    usage = payload.get("usage")
    if not isinstance(usage, dict):
        return None
    input_tokens = _int_or_none(
        usage.get("input_tokens", usage.get("prompt_tokens"))
    )
    output_tokens = _int_or_none(
        usage.get("output_tokens", usage.get("completion_tokens"))
    )
    total_tokens = _int_or_none(usage.get("total_tokens"))
    output_details = usage.get("output_tokens_details")
    completion_details = usage.get("completion_tokens_details")
    reasoning_tokens = None
    if isinstance(output_details, dict):
        reasoning_tokens = _int_or_none(output_details.get("reasoning_tokens"))
    if reasoning_tokens is None and isinstance(completion_details, dict):
        reasoning_tokens = _int_or_none(completion_details.get("reasoning_tokens"))
    if all(value is None for value in (input_tokens, output_tokens, total_tokens)):
        return None
    return _UsageTokens(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        reasoning_tokens=reasoning_tokens,
        total_tokens=total_tokens,
    )


def _int_or_none(value: object) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return None


def _accepted_refs(result: EvidenceRelevanceResult) -> tuple[str, ...]:
    return tuple(
        sorted(item.provider_item_ref for item in result.items if item.accepted)
    )


def _routing_reason_codes_for_evidence(
    result: EvidenceRelevanceResult,
) -> tuple[str, ...]:
    reason_codes: list[str] = []
    if result.raw_count and result.rejected_count / result.raw_count >= 0.5:
        reason_codes.append("high_evidence_rejection_ratio")
    accepted_risk_flags = {
        flag
        for item in result.items
        if item.accepted
        for flag in item.risk_flags
    }
    if accepted_risk_flags:
        if any("high_active_asking" in flag for flag in accepted_risk_flags):
            reason_codes.append("high_value_item")
        reason_codes.extend(sorted(accepted_risk_flags))
    if not reason_codes:
        reason_codes.append("evidence_risk_flag")
    return tuple(dict.fromkeys(reason_codes))
