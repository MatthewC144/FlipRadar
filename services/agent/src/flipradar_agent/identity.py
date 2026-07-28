from __future__ import annotations

from dataclasses import dataclass
import json
import re
from typing import Any
from typing import Protocol

import httpx

from flipradar_contracts import PriceEvidence

_CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f]")
_WHITESPACE = re.compile(r"\s+")
_PIPE_SUFFIX = re.compile(r"\s+\|\s+.*$")
_PAREN_CONTENT = re.compile(r"\([^)]*\)")
_BRACKET_CONTENT = re.compile(r"\[[^\]]*\]")
_PUNCTUATION = re.compile(r"[/,:;!\"“”‘’]+")
_TOKEN = re.compile(r"[a-z0-9]+")
_MAX_KEYWORD_CHARS = 120

_NOISE_PHRASES = (
    "complete breed information",
    "dog breed info",
    "images videos faqs",
    "hd wallpaper",
    "for sale",
    "free shipping",
    "official site",
    "hot wheels wiki",
    "fandom",
    "diecast car",
)
_NOISE_TOKENS = {
    "amazon",
    "awesome",
    "blue",
    "card",
    "carded",
    "cars",
    "diecast",
    "ebay",
    "fandom",
    "free",
    "hd",
    "image",
    "images",
    "listing",
    "listings",
    "lot",
    "mercari",
    "mint",
    "moc",
    "new",
    "nip",
    "sale",
    "shipping",
    "shop",
    "toy",
    "trucks",
    "van",
    "vans",
    "vehicle",
    "vehicles",
    "vintage",
    "white",
    "wiki",
    "yellow",
}
_KEEP_BRAND_TOKENS = {"hot", "wheels", "matchbox", "johnny", "lightning"}


@dataclass(frozen=True)
class IdentityNormalizationResult:
    provider_id: str
    original_name: str
    normalized_identity: str
    pricing_keyword: str
    confidence: float
    signals: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


class IdentityNormalizerPort(Protocol):
    adapter_id: str

    def normalize(self, candidate_name: str) -> IdentityNormalizationResult:
        """Return a marketplace-searchable identity for pricing providers."""
        ...


@dataclass(frozen=True)
class DeterministicIdentityNormalizer:
    """Fast local identity normalizer for noisy Lens/page titles.

    This is intentionally deterministic: it creates the seam where an AI model
    can later refine identities, but it does not add a network call or own final
    valuation arithmetic.
    """

    adapter_id: str = "deterministic-identity-normalizer-v1"

    def normalize(self, candidate_name: str) -> IdentityNormalizationResult:
        raw = _CONTROL_CHARACTERS.sub(" ", candidate_name)
        value = _PIPE_SUFFIX.sub("", raw)
        value = _PAREN_CONTENT.sub(" ", value)
        value = _BRACKET_CONTENT.sub(" ", value)
        value = value.replace("&", " ")
        value = _PUNCTUATION.sub(" ", value)
        value = _WHITESPACE.sub(" ", value).strip().casefold()
        for phrase in _NOISE_PHRASES:
            value = value.replace(phrase, " ")
        raw_tokens = _TOKEN.findall(value)

        signals: list[str] = []
        warnings: list[str] = []
        tokens: list[str] = []
        for token in raw_tokens:
            if token in _NOISE_TOKENS and token not in _KEEP_BRAND_TOKENS:
                signals.append(f"removed_noise:{token}")
                continue
            if token.isdigit() and len(token) not in {2, 3, 4}:
                signals.append("removed_long_numeric_token")
                continue
            tokens.append(token)

        if not tokens:
            fallback = _WHITESPACE.sub(" ", raw).strip()[:_MAX_KEYWORD_CHARS]
            return IdentityNormalizationResult(
                provider_id=self.adapter_id,
                original_name=candidate_name,
                normalized_identity=fallback,
                pricing_keyword=fallback,
                confidence=0.2 if fallback else 0.0,
                signals=tuple(dict.fromkeys(signals)),
                warnings=("normalization_empty_fallback_to_raw",) if fallback else ("normalization_empty",),
            )

        tokens = _bounded_identity_tokens(tokens)
        keyword = " ".join(tokens).strip()
        if not keyword:
            keyword = _WHITESPACE.sub(" ", candidate_name).strip()
            warnings.append("normalization_empty_fallback_to_raw")

        confidence = _normalization_confidence(
            raw_tokens=raw_tokens,
            tokens=tokens,
            signals=signals,
        )
        return IdentityNormalizationResult(
            provider_id=self.adapter_id,
            original_name=candidate_name,
            normalized_identity=keyword[:_MAX_KEYWORD_CHARS],
            pricing_keyword=keyword[:_MAX_KEYWORD_CHARS],
            confidence=confidence,
            signals=tuple(dict.fromkeys(signals))[:8],
            warnings=tuple(dict.fromkeys(warnings))[:6],
        )


@dataclass(frozen=True)
class RiskExplanationResult:
    provider_id: str
    summary: str
    flags: tuple[str, ...]


class RiskExplainerPort(Protocol):
    adapter_id: str

    def explain(
        self,
        *,
        flags: list[str],
        normalized_identity: str | None,
        evidence: list[PriceEvidence],
    ) -> RiskExplanationResult:
        """Explain pricing risk without changing valuation arithmetic."""
        ...


@dataclass(frozen=True)
class DeterministicRiskExplainer:
    adapter_id: str = "deterministic-risk-explainer-v1"

    def explain(
        self,
        *,
        flags: list[str],
        normalized_identity: str | None,
        evidence: list[PriceEvidence],
    ) -> RiskExplanationResult:
        unique_flags = tuple(dict.fromkeys(flags))[:8]
        has_sold = any(item.evidence_kind == "sold_transaction" for item in evidence)
        has_active = any(item.evidence_kind == "active_listing_proxy" for item in evidence)
        identity = normalized_identity or "selected candidate"
        if not evidence:
            summary = f"No pricing evidence was accepted for `{identity}`."
        elif has_sold:
            summary = f"Sold evidence is available for `{identity}`; deterministic sold-first valuation owns the price."
        elif has_active:
            summary = f"Only active asking evidence is available for `{identity}`; treat price as a proxy, not sold market value."
        else:
            summary = f"Pricing evidence for `{identity}` is incomplete."
        if "low_identity_confidence" in unique_flags:
            summary += " Identity confidence is low, so manually confirm the exact casting/version."
        return RiskExplanationResult(
            provider_id=self.adapter_id,
            summary=summary[:256],
            flags=unique_flags,
        )


def normalize_identity(candidate_name: str) -> IdentityNormalizationResult:
    return DeterministicIdentityNormalizer().normalize(candidate_name)


class OpenAIIdentityNormalizer:
    """OpenAI-compatible identity normalizer seam.

    This provider is deliberately narrow: it proposes a search-safe identity
    string only. It does not retrieve prices and does not perform valuation.
    """

    adapter_id = "openai-identity-normalizer-v1"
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
        self._fallback = DeterministicIdentityNormalizer()

    def normalize(self, candidate_name: str) -> IdentityNormalizationResult:
        deterministic = self._fallback.normalize(candidate_name)
        response = self._client.post(
            self.endpoint,
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            },
            json=self._payload(candidate_name=candidate_name, deterministic=deterministic),
            timeout=self._timeout_seconds,
        )
        response.raise_for_status()
        data = _json_object_from_text(_extract_response_text(response.json()))
        pricing_keyword = _bounded_identity_text(
            data.get("pricing_keyword"),
            fallback=deterministic.pricing_keyword,
        )
        normalized_identity = _bounded_identity_text(
            data.get("normalized_identity"),
            fallback=pricing_keyword,
        )
        confidence = _bounded_float(data.get("confidence"), default=deterministic.confidence)
        warnings = _bounded_string_tuple(data.get("warnings"), limit=6, max_length=96)
        signals = (
            "model_backed_identity_normalization",
            *deterministic.signals[:5],
        )
        return IdentityNormalizationResult(
            provider_id=self.adapter_id,
            original_name=candidate_name,
            normalized_identity=normalized_identity,
            pricing_keyword=pricing_keyword,
            confidence=confidence,
            signals=signals[:8],
            warnings=warnings,
        )

    def _payload(
        self,
        *,
        candidate_name: str,
        deterministic: IdentityNormalizationResult,
    ) -> dict[str, Any]:
        prompt = {
            "task": "Normalize a noisy visual-search product title into a marketplace pricing query.",
            "rules": [
                "Return JSON only.",
                "Preserve exact Hot Wheels casting/version/year/series anchors when present.",
                "Remove marketplace suffixes, page labels, condition words, and generic listing words.",
                "Do not invent details that are not present in the input.",
                "Do not output prices or valuation advice.",
            ],
            "input_title": candidate_name,
            "deterministic_baseline": {
                "normalized_identity": deterministic.normalized_identity,
                "pricing_keyword": deterministic.pricing_keyword,
                "confidence": deterministic.confidence,
            },
            "output_schema": {
                "normalized_identity": "lowercase product identity string",
                "pricing_keyword": "lowercase marketplace search query",
                "confidence": "0.0 to 1.0",
                "warnings": "short string array",
            },
        }
        return {
            "model": self._model,
            "input": [
                {
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": json.dumps(prompt)},
                    ],
                }
            ],
            "max_output_tokens": 220,
        }


def explain_pricing_risk(
    *,
    flags: list[str],
    normalized_identity: str | None,
    evidence: list[PriceEvidence],
) -> RiskExplanationResult:
    return DeterministicRiskExplainer().explain(
        flags=flags,
        normalized_identity=normalized_identity,
        evidence=evidence,
    )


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
        raise ValueError("Identity normalizer response JSON must be an object.")
    return value


def _bounded_identity_text(value: object, *, fallback: str) -> str:
    if not isinstance(value, str) or not value.strip():
        return fallback
    cleaned = _CONTROL_CHARACTERS.sub(" ", value)
    cleaned = _WHITESPACE.sub(" ", cleaned).strip().casefold()
    return cleaned[:_MAX_KEYWORD_CHARS] or fallback


def _bounded_float(value: object, *, default: float) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return default
    return min(max(parsed, 0.0), 1.0)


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


def _bounded_identity_tokens(tokens: list[str]) -> list[str]:
    hot_wheels_start = -1
    if tokens[:2] == ["hot", "wheels"]:
        hot_wheels_start = 0
    elif (
        len(tokens) >= 3
        and tokens[0].isdigit()
        and len(tokens[0]) == 4
        and tokens[1:3] == ["hot", "wheels"]
    ):
        hot_wheels_start = 1

    if hot_wheels_start >= 0:
        core = tokens[: hot_wheels_start + 2]
        for token in tokens[hot_wheels_start + 2 :]:
            if token in {"scale", "collector", "series", "mainline"}:
                continue
            core.append(token)
            if len(core) >= 14:
                break
        return core
    if tokens[:2] == ["johnny", "lightning"]:
        return tokens[:7]
    return tokens[:8]


def _normalization_confidence(
    *,
    raw_tokens: list[str],
    tokens: list[str],
    signals: list[str],
) -> float:
    if not raw_tokens or not tokens:
        return 0.0
    retained_ratio = len(tokens) / max(1, len(raw_tokens))
    brand_bonus = 0.18 if tokens[:2] == ["hot", "wheels"] else 0.0
    cleanup_penalty = min(0.25, len(signals) * 0.03)
    return round(max(0.2, min(1.0, 0.55 + retained_ratio * 0.35 + brand_bonus - cleanup_penalty)), 4)
