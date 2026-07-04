from __future__ import annotations

import hashlib
import re
import time
from dataclasses import dataclass, field
from typing import Callable

from flipradar_contracts import Candidate, PriceEvidence, ValuationResult


DEFAULT_SESSION_CACHE_TTL_SECONDS = 10 * 60
MIN_SESSION_CACHE_TTL_SECONDS = 5 * 60
MAX_SESSION_CACHE_TTL_SECONDS = 30 * 60
MAX_CACHE_COMPONENT_CHARS = 160

_CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f-\x9f]")
_WHITESPACE = re.compile(r"\s+")


@dataclass(frozen=True)
class SessionCacheKey:
    """Provider-neutral lookup key for one short-lived livestream session.

    The key deliberately stores only derived identity signals. Raw frame bytes,
    staged URLs, provider API keys and full provider payloads are out of scope.
    """

    perceptual_hash: str | None = None
    recognition_fingerprint: str | None = None
    normalized_keyword: str | None = None

    def normalized(self) -> str:
        components = {
            "phash": normalize_cache_component(self.perceptual_hash),
            "recognition": normalize_cache_component(
                self.recognition_fingerprint
            ),
            "keyword": normalize_cache_component(self.normalized_keyword),
        }
        populated = {
            name: value
            for name, value in components.items()
            if value is not None
        }
        if not populated:
            raise ValueError(
                "Session cache key requires at least one derived identity component."
            )
        return "|".join(
            f"{name}:{populated[name]}" for name in sorted(populated)
        )


@dataclass(frozen=True)
class SessionCacheValue:
    """Cacheable scan artifacts separated by evidence lane.

    This is a seam, not persistence. Values are meant to speed up nearby
    repeated scans in the same Agent process and must not include frame bytes.
    """

    candidates: tuple[Candidate, ...] = ()
    sold_evidence: tuple[PriceEvidence, ...] = ()
    active_evidence: tuple[PriceEvidence, ...] = ()
    valuation: ValuationResult | None = None
    provider_latency_ms: dict[str, int] = field(default_factory=dict)
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class SessionCacheStats:
    hits: int = 0
    misses: int = 0
    sets: int = 0
    expired: int = 0
    entries: int = 0


class InMemorySessionCache:
    """In-process TTL cache for a single local Agent session."""

    def __init__(
        self,
        *,
        ttl_seconds: int = DEFAULT_SESSION_CACHE_TTL_SECONDS,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if not (
            MIN_SESSION_CACHE_TTL_SECONDS
            <= ttl_seconds
            <= MAX_SESSION_CACHE_TTL_SECONDS
        ):
            raise ValueError(
                "Session cache TTL must be between 5 and 30 minutes."
            )
        self.ttl_seconds = ttl_seconds
        self._clock = clock
        self._entries: dict[str, tuple[float, SessionCacheValue]] = {}
        self._hits = 0
        self._misses = 0
        self._sets = 0
        self._expired = 0

    def get(self, key: SessionCacheKey) -> SessionCacheValue | None:
        normalized_key = key.normalized()
        entry = self._entries.get(normalized_key)
        now = self._clock()
        if entry is None:
            self._misses += 1
            return None
        expires_at, value = entry
        if now >= expires_at:
            self._entries.pop(normalized_key, None)
            self._misses += 1
            self._expired += 1
            return None
        self._hits += 1
        return value

    def set(self, key: SessionCacheKey, value: SessionCacheValue) -> None:
        normalized_key = key.normalized()
        self._entries[normalized_key] = (
            self._clock() + self.ttl_seconds,
            value,
        )
        self._sets += 1

    def clear_expired(self) -> int:
        now = self._clock()
        expired_keys = [
            key
            for key, (expires_at, _) in self._entries.items()
            if now >= expires_at
        ]
        for key in expired_keys:
            self._entries.pop(key, None)
        self._expired += len(expired_keys)
        return len(expired_keys)

    def clear(self) -> None:
        self._entries.clear()

    def stats(self) -> SessionCacheStats:
        self.clear_expired()
        return SessionCacheStats(
            hits=self._hits,
            misses=self._misses,
            sets=self._sets,
            expired=self._expired,
            entries=len(self._entries),
        )


def normalize_cache_component(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = _CONTROL_CHARACTERS.sub(" ", value).strip().lower()
    normalized = _WHITESPACE.sub(" ", normalized)
    if not normalized:
        return None
    return normalized[:MAX_CACHE_COMPONENT_CHARS]


def fingerprint_candidates(candidates: tuple[Candidate, ...]) -> str | None:
    """Return a stable, bounded recognition fingerprint without frame data."""

    if not candidates:
        return None
    material = "\n".join(
        "|".join(
            [
                normalize_cache_component(candidate.item_id) or "",
                normalize_cache_component(candidate.display_name) or "",
                f"{candidate.confidence:.4f}",
            ]
        )
        for candidate in candidates[:5]
    )
    if not material:
        return None
    return hashlib.sha256(material.encode("utf-8")).hexdigest()
