from __future__ import annotations

import os
import re
import time
import unicodedata
from dataclasses import dataclass
from typing import Any, Protocol

import httpx

from flipradar_contracts import Candidate


MAX_FANDOM_RESULTS = 5
DEFAULT_FANDOM_TIMEOUT_SECONDS = 1.5
FANDOM_API_URL = "https://hotwheels.fandom.com/api.php"
_TOKEN = re.compile(r"[^\W_]+", re.UNICODE)
_PARENS = re.compile(r"\(([^)]{1,32})\)")
_CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f-\x9f]")
_WHITESPACE = re.compile(r"\s+")
_LIST_PAGE_TITLE = re.compile(
    r"\b(?:category|list of|gallery|wiki|template|file|hot wheels)$",
    re.I,
)
_HOT_WHEELS_SIGNAL = re.compile(r"\b(?:hot\s*wheels|mattel|hw)\b", re.I)
_FANDOM_TITLE_NOISE = {
    "hot",
    "wheels",
    "wiki",
}
_LOW_SIGNAL_TOKENS = {
    "carded",
    "diecast",
    "ebay",
    "model",
    "new",
    "scale",
}
_PRESERVED_MODIFIER_PHRASES = (
    "silver series",
)
_PRICING_ANCHOR_TOKEN_NOISE = {
    "amazon",
    "card",
    "carded",
    "car",
    "cars",
    "diecast",
    "ebay",
    "hot",
    "hobbies",
    "mattel",
    "model",
    "new",
    "scale",
    "sports",
    "store",
    "toys",
    "wheels",
}
_PRICING_ANCHOR_PHRASES = (
    "low n cool",
    "low 'n cool",
    "low ’n cool",
    "treasure hunt",
    "super treasure hunt",
    "car culture",
    "japan historics",
    "ronin run",
)


class FandomVerifierClient(Protocol):
    def search(self, query: str) -> list["FandomSearchResult"]:
        """Return bounded Hot Wheels Wiki search candidates."""
        ...


@dataclass(frozen=True)
class FandomSearchResult:
    title: str
    snippet: str = ""


@dataclass(frozen=True)
class FandomVerification:
    canonical_title: str
    score: float


class FandomVerifierError(RuntimeError):
    pass


class HotWheelsFandomClient:
    """Tiny MediaWiki search client for Hot Wheels Wiki canonical titles."""

    def __init__(
        self,
        *,
        api_url: str = FANDOM_API_URL,
        timeout_seconds: float = DEFAULT_FANDOM_TIMEOUT_SECONDS,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._api_url = api_url
        self._timeout_seconds = timeout_seconds
        self._http_client = http_client
        self.last_elapsed_ms: float | None = None

    def search(self, query: str) -> list[FandomSearchResult]:
        started = time.monotonic()
        params = {
            "action": "query",
            "format": "json",
            "list": "search",
            "srlimit": str(MAX_FANDOM_RESULTS),
            "srnamespace": "0",
            "srsearch": query[:120],
        }
        try:
            if self._http_client is None:
                with httpx.Client(timeout=self._timeout_seconds) as client:
                    response = client.get(self._api_url, params=params)
            else:
                response = self._http_client.get(self._api_url, params=params)
            response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPError, ValueError) as error:
            raise FandomVerifierError("FANDOM_PROVIDER_ERROR") from error
        finally:
            self.last_elapsed_ms = round((time.monotonic() - started) * 1000, 1)

        query_payload = payload.get("query") if isinstance(payload, dict) else None
        raw_results = (
            query_payload.get("search")
            if isinstance(query_payload, dict)
            else None
        )
        if not isinstance(raw_results, list):
            return []

        results: list[FandomSearchResult] = []
        for item in raw_results[:MAX_FANDOM_RESULTS]:
            if not isinstance(item, dict):
                continue
            title = _clean_text(item.get("title"))
            if not title:
                continue
            results.append(
                FandomSearchResult(
                    title=title,
                    snippet=_clean_text(item.get("snippet")),
                )
            )
        return results


class HotWheelsFandomVerifier:
    """Conservative canonical-title verifier; never required for scan success."""

    def __init__(self, client: FandomVerifierClient) -> None:
        self._client = client

    @classmethod
    def from_environment(cls) -> "HotWheelsFandomVerifier | None":
        enabled = os.getenv("FLIPRADAR_ENABLE_HOTWHEELS_FANDOM_VERIFIER", "1")
        if enabled.strip().casefold() in {"0", "false", "no", "off"}:
            return None
        timeout = _timeout_from_environment(
            "FLIPRADAR_HOTWHEELS_FANDOM_TIMEOUT_SECONDS",
            DEFAULT_FANDOM_TIMEOUT_SECONDS,
        )
        return cls(HotWheelsFandomClient(timeout_seconds=timeout))

    def verify(self, candidate: Candidate) -> Candidate:
        query = _candidate_search_query(candidate.display_name)
        if not query:
            return candidate
        try:
            verification = self._best_match(
                query=query,
                candidate_name=candidate.display_name,
            )
        except FandomVerifierError:
            return candidate
        if verification is None:
            return candidate

        merged_name = _merge_canonical_name(
            original=candidate.display_name,
            canonical=verification.canonical_title,
        )
        if not merged_name:
            return candidate

        display_name = _display_name_after_canonical_merge(
            original=candidate.display_name,
            merged_canonical=merged_name,
        )
        anchors = _identity_anchors(display_name)
        aliases = _identity_aliases(candidate.display_name, merged_name)
        confidence = min(0.95, round(candidate.confidence + 0.05, 4))
        return candidate.model_copy(
            update={
                "display_name": display_name,
                "confidence": confidence,
                "identity_anchors": anchors or candidate.identity_anchors,
                "identity_aliases": aliases or candidate.identity_aliases,
            }
        )

    def _best_match(
        self,
        *,
        query: str,
        candidate_name: str,
    ) -> FandomVerification | None:
        candidate_tokens = _identity_tokens(candidate_name)
        if not candidate_tokens:
            return None
        best: FandomVerification | None = None
        for result in self._client.search(query):
            canonical = _canonical_fandom_title(result.title)
            if not canonical or _LIST_PAGE_TITLE.search(canonical):
                continue
            result_tokens = _identity_tokens(canonical)
            if not result_tokens:
                continue
            shared = len(candidate_tokens & result_tokens)
            overlap = shared / max(1, min(len(candidate_tokens), len(result_tokens)))
            jaccard = shared / max(1, len(candidate_tokens | result_tokens))
            score = max(overlap, jaccard)
            if shared >= 2 and (best is None or score > best.score):
                best = FandomVerification(canonical_title=canonical, score=score)
        if best is None or best.score < 0.55:
            return None
        return best


def preserve_cluster_modifiers(display_name: str, cluster_titles: list[str]) -> str:
    """Keep bounded pricing-relevant modifiers that representative-title ranking drops."""

    lowered_display = display_name.casefold()
    additions: list[str] = []
    for phrase in _PRESERVED_MODIFIER_PHRASES:
        if phrase in lowered_display:
            continue
        if any(phrase in title.casefold() for title in cluster_titles):
            additions.append(phrase.title())
    if not additions:
        return display_name
    return f"{display_name} {' '.join(additions)}"


def _candidate_search_query(candidate_name: str) -> str:
    cleaned = _clean_text(candidate_name)
    if not cleaned:
        return ""
    if not _HOT_WHEELS_SIGNAL.search(cleaned):
        return ""
    tokens = [
        token
        for token in _TOKEN.findall(cleaned)
        if token.casefold() not in _LOW_SIGNAL_TOKENS
    ]
    return " ".join(tokens)[:120]


def _canonical_fandom_title(title: str) -> str:
    cleaned = _clean_text(title)
    if not cleaned:
        return ""
    paren_values = [match.group(1) for match in _PARENS.finditer(cleaned)]
    cleaned = _PARENS.sub(lambda match: f" {match.group(1)} ", cleaned)
    cleaned = _WHITESPACE.sub(" ", cleaned).strip()
    if not _HOT_WHEELS_SIGNAL.search(cleaned):
        cleaned = f"Hot Wheels {cleaned}"
    for value in paren_values:
        if value and value not in cleaned:
            cleaned = f"{cleaned} {value}"
    return cleaned[:160].strip()


def _merge_canonical_name(*, original: str, canonical: str) -> str:
    merged = _canonical_fandom_title(canonical)
    if not merged:
        return original
    merged = preserve_cluster_modifiers(merged, [original])
    return merged[:160].strip()


def _display_name_after_canonical_merge(
    *,
    original: str,
    merged_canonical: str,
) -> str:
    """Avoid replacing a specific marketplace/Lens title with a shorter wiki title.

    Fandom is useful for canonical casting names, but many Hot Wheels prices
    depend on details that Fandom titles omit: year, collector/card number,
    series mix, colorway, or fractional series position. If the original title
    carries those anchors and the canonical title does not, keep the original
    display name for pricing and expose the canonical title as an alias.
    """

    original_anchors = _pricing_anchor_tokens(original)
    canonical_anchors = _pricing_anchor_tokens(merged_canonical)
    missing = original_anchors - canonical_anchors
    if len(missing) >= 2:
        return _clean_text(original)[:160].strip()
    return merged_canonical[:160].strip()


def _pricing_anchor_tokens(value: str) -> set[str]:
    cleaned = _clean_text(value).casefold()
    tokens = {
        token
        for token in _TOKEN.findall(cleaned)
        if token not in _PRICING_ANCHOR_TOKEN_NOISE
        and token not in _FANDOM_TITLE_NOISE
        and token not in _LOW_SIGNAL_TOKENS
    }
    anchors: set[str] = set()
    for token in tokens:
        if token.isdigit() and len(token) in {2, 3, 4}:
            anchors.add(token)
        elif len(token) >= 3:
            anchors.add(token)
    for phrase in _PRICING_ANCHOR_PHRASES:
        if phrase in cleaned:
            anchors.add(phrase.replace("'", "").replace("’", ""))
    for left, right in re.findall(r"\b([1-9])\s*/\s*([1-9])\b", cleaned):
        anchors.add(f"{left}/{right}")
    return anchors


def _identity_tokens(value: str) -> set[str]:
    text = unicodedata.normalize("NFKC", value)
    return {
        token.casefold()
        for token in _TOKEN.findall(text)
        if token.casefold() not in _FANDOM_TITLE_NOISE
        and token.casefold() not in _LOW_SIGNAL_TOKENS
    }


def _identity_anchors(value: str) -> list[str]:
    anchors = [
        token
        for token in _TOKEN.findall(value.casefold())
        if token not in _FANDOM_TITLE_NOISE and token not in _LOW_SIGNAL_TOKENS
    ]
    return anchors[:8]


def _identity_aliases(original: str, canonical: str) -> list[str]:
    aliases: list[str] = []
    for value in (canonical, original):
        cleaned = _clean_text(value)
        if cleaned and cleaned not in aliases:
            aliases.append(cleaned[:80])
    return aliases[:4]


def _clean_text(value: object) -> str:
    if not isinstance(value, str):
        return ""
    text = _CONTROL_CHARACTERS.sub(" ", value)
    text = re.sub(r"<[^>]+>", " ", text)
    text = text.replace("&quot;", '"').replace("&#039;", "'").replace("&amp;", "&")
    return _WHITESPACE.sub(" ", text).strip()


def _timeout_from_environment(name: str, default: float) -> float:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        value = float(raw)
    except ValueError:
        return default
    return min(5.0, max(0.1, value))
