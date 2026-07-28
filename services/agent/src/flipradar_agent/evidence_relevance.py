from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import json
import re
from typing import Any
from typing import Protocol

import httpx

from flipradar_contracts import EvidenceDecision, PriceEvidence


_ACTIVE_NON_RARE_SINGLE_ITEM_CEILING = Decimal("100.00")
_HIGH_VALUE_VARIANT = re.compile(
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
    r"prototype"
    r")\b",
    re.IGNORECASE,
)
_LISTING_FORM_PATTERNS = {
    "lot": re.compile(r"\blot\b", re.IGNORECASE),
    "set_or_case": re.compile(
        r"\b(?:"
        r"complete\s+set|"
        r"factory\s+(?:sealed\s+)?set|"
        r"sealed\s+case|"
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
        r"[2-9](?:[ -](?:car|vehicle))?[ -]?(?:pk|pack)|"
        r"\d+\s*(?:car|vehicle|model)s?\s+(?:lot|set|pack)|"
        r"mix\s+\d+"
        r")\b",
        re.IGNORECASE,
    ),
    "pick_choose": re.compile(r"\b(?:pick|choose)\s+your\b", re.IGNORECASE),
    "bundle": re.compile(
        r"\b(?:bundle|multi[-\s]?pack|collection|assortment|factory\s+pack)\b",
        re.IGNORECASE,
    ),
}


@dataclass(frozen=True)
class EvidenceRelevanceItem:
    provider_item_ref: str
    accepted: bool
    rejection_reasons: tuple[str, ...]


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
            decisions.append(
                EvidenceDecision(
                    evidence_id=item.provider_item_ref,
                    accepted=item.accepted,
                    relevance_score=1.0 if item.accepted else 0.0,
                    matched_anchors=[],
                    missing_anchors=[],
                    conflicting_fields=[],
                    rejection_reasons=reasons,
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
        for item in evidence:
            reasons = self._rejection_reasons(
                normalized_identity=normalized_identity,
                evidence=item,
            )
            if reasons:
                items.append(
                    EvidenceRelevanceItem(
                        provider_item_ref=item.provider_item_ref,
                        accepted=False,
                        rejection_reasons=tuple(reasons),
                    )
                )
                continue
            accepted.append(item)
            items.append(
                EvidenceRelevanceItem(
                    provider_item_ref=item.provider_item_ref,
                    accepted=True,
                    rejection_reasons=(),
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
    ) -> list[str]:
        reasons: list[str] = []
        if evidence.identity_match < self.minimum_identity_match:
            reasons.append("identity_match_below_evidence_threshold")
        title = evidence.source_title or ""
        title_forms = _listing_forms(title)
        identity_forms = _listing_forms(normalized_identity or "")
        if title_forms - identity_forms:
            reasons.append("marketplace_listing_form_ineligible")
        if _is_extreme_active_asking_for_non_rare_single(
            normalized_identity=normalized_identity,
            evidence=evidence,
        ):
            reasons.append("active_asking_extreme_for_non_rare_identity")
        return reasons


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
            else:
                accepted_flag = decision["accepted"]
                reasons = decision["rejection_reasons"]
            if accepted_flag:
                accepted.append(by_ref[item.provider_item_ref])
            items.append(
                EvidenceRelevanceItem(
                    provider_item_ref=item.provider_item_ref,
                    accepted=accepted_flag,
                    rejection_reasons=tuple(reasons),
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


def _is_extreme_active_asking_for_non_rare_single(
    *,
    normalized_identity: str | None,
    evidence: PriceEvidence,
) -> bool:
    if (
        evidence.evidence_kind != "active_listing_proxy"
        or evidence.price_basis != "active_asking"
        or evidence.amount.currency != "USD"
    ):
        return False
    try:
        amount = Decimal(evidence.amount.amount)
    except (InvalidOperation, TypeError, ValueError):
        return False
    if amount <= _ACTIVE_NON_RARE_SINGLE_ITEM_CEILING:
        return False
    combined_identity = f"{normalized_identity or ''} {evidence.source_title or ''}"
    return not _HIGH_VALUE_VARIANT.search(combined_identity)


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
        decisions[provider_item_ref.strip()] = {
            "accepted": accepted,
            "rejection_reasons": reasons if not accepted else (),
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
