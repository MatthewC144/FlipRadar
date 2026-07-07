from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import re
from time import monotonic
from typing import Protocol

from flipradar_contracts import Candidate, PriceEvidence

_CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f]")
_WHITESPACE = re.compile(r"\s+")
_PIPE_SUFFIX = re.compile(r"\s+\|\s+.*$")
_PAREN_CONTENT = re.compile(r"\([^)]*\)")
_BRACKET_CONTENT = re.compile(r"\[[^\]]*\]")
_PUNCTUATION = re.compile(r"[/,:;!\"“”‘’]+")
_TOKEN = re.compile(r"[a-z0-9]+")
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
_MAX_KEYWORD_CHARS = 120


@dataclass(frozen=True)
class CompQuery:
    frame: bytes
    candidate: Candidate


class CompProviderPort(Protocol):
    """Provider-neutral boundary for price evidence retrieval."""

    adapter_id: str

    def retrieve(self, query: CompQuery) -> list[PriceEvidence]:
        """Return normalized evidence without retaining the source frame."""
        ...


class CompDebugLog:
    """Local-only NDJSON debug log for comp provider diagnosis."""

    def __init__(self, directory: Path) -> None:
        self._directory = directory
        self._directory.mkdir(parents=True, exist_ok=True)

    @classmethod
    def from_environment(cls) -> "CompDebugLog | None":
        raw = os.getenv("FLIPRADAR_DEBUG_CAPTURE_DIR", "").strip()
        if not raw:
            return None
        return cls(Path(raw).expanduser())

    def record(self, event: str, **fields: object) -> None:
        safe_fields = {
            key: value
            for key, value in fields.items()
            if value is not None
            and key.lower() not in {"api_key", "x_api_key", "authorization"}
            and "token" not in key.lower()
        }
        payload = {
            "ts": datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "event": event,
            **safe_fields,
        }
        path = self._directory / "comp-timings.ndjson"
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, sort_keys=True) + "\n")

    def record_payload(self, event: str, **fields: object) -> None:
        if not debug_provider_payloads_enabled():
            return
        safe_fields = {
            key: value
            for key, value in fields.items()
            if value is not None
            and key.lower() not in {"api_key", "x_api_key", "authorization"}
            and "token" not in key.lower()
        }
        payload = {
            "ts": datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "event": event,
            **safe_fields,
        }
        path = self._directory / "provider-payloads.ndjson"
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, sort_keys=True) + "\n")


def comp_stage_started() -> float:
    return monotonic()


def comp_elapsed_ms(started: float) -> float:
    return round(max(0.0, (monotonic() - started) * 1000), 1)


def debug_provider_payloads_enabled() -> bool:
    return os.getenv("FLIPRADAR_DEBUG_PROVIDER_PAYLOADS", "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def canonical_comp_keyword(candidate_name: str) -> str:
    """Reduce Lens/page titles to a marketplace-searchable product phrase."""
    value = _CONTROL_CHARACTERS.sub(" ", candidate_name)
    value = _PIPE_SUFFIX.sub("", value)
    value = _PAREN_CONTENT.sub(" ", value)
    value = _BRACKET_CONTENT.sub(" ", value)
    value = value.replace("&", " ")
    value = _PUNCTUATION.sub(" ", value)
    value = _WHITESPACE.sub(" ", value).strip().casefold()
    for phrase in _NOISE_PHRASES:
        value = value.replace(phrase, " ")
    raw_tokens = _TOKEN.findall(value)
    if not raw_tokens:
        return ""

    tokens: list[str] = []
    for token in raw_tokens:
        if token in _NOISE_TOKENS and token not in _KEEP_BRAND_TOKENS:
            continue
        if token.isdigit() and len(token) not in {2, 3, 4}:
            continue
        tokens.append(token)

    if tokens[:2] == ["hot", "wheels"]:
        core = tokens[:2]
        for token in tokens[2:]:
            if token in {"scale", "collector", "series", "mainline"}:
                continue
            core.append(token)
            if len(core) >= 7:
                break
        tokens = core
    elif tokens[:2] == ["johnny", "lightning"]:
        tokens = tokens[:7]
    else:
        tokens = tokens[:8]

    keyword = " ".join(tokens).strip()
    if not keyword:
        keyword = _WHITESPACE.sub(" ", candidate_name).strip()
    return keyword[:_MAX_KEYWORD_CHARS]


class CompositeCompProvider:
    """Combine sold and active evidence providers without mixing evidence lanes."""

    def __init__(self, providers: list[CompProviderPort]) -> None:
        if not providers:
            raise ValueError("CompositeCompProvider requires at least one provider.")
        self._providers = providers
        self.adapter_id = "+".join(provider.adapter_id for provider in providers)

    def retrieve(self, query: CompQuery) -> list[PriceEvidence]:
        evidence: list[PriceEvidence] = []
        first_error: Exception | None = None
        for provider in self._providers:
            try:
                evidence.extend(provider.retrieve(query))
            except Exception as error:
                if first_error is None:
                    first_error = error
        if evidence:
            return evidence
        if first_error is not None:
            raise first_error
        return []
