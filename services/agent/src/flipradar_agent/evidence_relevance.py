from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import json
import re
from typing import Any
from typing import Protocol

import httpx

from flipradar_contracts import EvidenceDecision, PriceEvidence


_HIGH_ACTIVE_ASKING_SOFT_THRESHOLD = Decimal("100.00")
_RELATIVE_ACTIVE_OUTLIER_MULTIPLIER = Decimal("4")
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
    "multipack": re.compile(
        r"\b(?:"
        r"\d+(?:[ -](?:car|vehicle|truck|model))?[ -]?(?:pk|pack)|"
        r"\d+\s*(?:car|vehicle|model)s?\s+(?:lot|set|pack)|"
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
}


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
    ) -> None:
        self._delegate = delegate
        self._baseline = baseline or DeterministicEvidenceRelevanceVerifier()
        self._config = config or ConditionalEvidenceRelevanceConfig()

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
            return baseline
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
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._client = client or httpx.Client(timeout=timeout_seconds)
        self._timeout_seconds = timeout_seconds
        self._fallback = DeterministicEvidenceRelevanceVerifier()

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
        data = _json_object_from_text(_extract_response_text(response.json()))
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
        return EvidenceRelevanceResult(
            provider_id=self.adapter_id,
            raw_count=len(evidence),
            accepted_count=len(accepted),
            rejected_count=len(evidence) - len(accepted),
            accepted_evidence=tuple(accepted),
            items=tuple(items),
        )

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


def _listing_forms(value: str) -> set[str]:
    if not value:
        return set()
    return {
        name
        for name, pattern in _LISTING_FORM_PATTERNS.items()
        if pattern.search(value)
    }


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
    if (
        evidence.evidence_kind != "active_listing_proxy"
        or evidence.price_basis != "active_asking"
        or evidence.amount.currency != "USD"
    ):
        return False
    try:
        return Decimal(evidence.amount.amount) > _HIGH_ACTIVE_ASKING_SOFT_THRESHOLD
    except (InvalidOperation, TypeError, ValueError):
        return False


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
