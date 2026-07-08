from __future__ import annotations

import hashlib
import os
import threading
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from time import monotonic
from typing import Literal

from flipradar_contracts import Candidate, PriceEvidence

from .comp import CompProviderPort, CompQuery, canonical_comp_keyword
from .diagnostics import ProviderTiming, ProviderTimingStore
from .recognition import RecognitionPort, RecognitionResult
from .storage import AgentStorage


DEFAULT_RECOGNITION_CACHE_TTL_SECONDS = 30 * 60
DEFAULT_ACTIVE_COMP_CACHE_STALE_AFTER_SECONDS = 5 * 60
DEFAULT_ACTIVE_COMP_CACHE_TTL_SECONDS = 10 * 60
DEFAULT_SOLD_COMP_CACHE_STALE_AFTER_SECONDS = 60 * 60
DEFAULT_SOLD_COMP_CACHE_TTL_SECONDS = 6 * 60 * 60
CompEvidenceKind = Literal["active_listing_proxy", "sold_transaction"]


@dataclass(frozen=True)
class RecognitionCacheLookup:
    state: str
    value: RecognitionResult | None = None


@dataclass(frozen=True)
class CompCacheLookup:
    state: str
    value: list[PriceEvidence] | None = None


class RecognitionCache:
    """SQLite-backed recognition cache keyed by provider and frame hash."""

    def __init__(self, storage: AgentStorage) -> None:
        self.storage = storage

    def get(self, provider_id: str, frame_sha256: str) -> RecognitionCacheLookup:
        cache_key = recognition_cache_key(provider_id, frame_sha256)
        now = _now()
        with self.storage.connect() as connection:
            row = connection.execute(
                """
                SELECT result_json, expires_at
                FROM recognition_cache
                WHERE cache_key = ?
                """,
                (cache_key,),
            ).fetchone()
            if row is None:
                return RecognitionCacheLookup(state="miss")
            if _parse_time(row["expires_at"]) <= now:
                return RecognitionCacheLookup(state="expired")
            connection.execute(
                """
                UPDATE recognition_cache
                SET hit_count = hit_count + 1, last_hit_at = ?
                WHERE cache_key = ?
                """,
                (_format_time(now), cache_key),
            )
            connection.commit()
        return RecognitionCacheLookup(
            state="fresh_hit",
            value=_recognition_result_from_json(row["result_json"]),
        )

    def put(
        self,
        provider_id: str,
        frame_sha256: str,
        result: RecognitionResult,
        *,
        ttl_seconds: int = DEFAULT_RECOGNITION_CACHE_TTL_SECONDS,
    ) -> None:
        if result.disposition == "unsupported" or not result.candidates:
            return
        if ttl_seconds <= 0:
            return
        now = _now()
        expires_at = now + timedelta(seconds=ttl_seconds)
        cache_key = recognition_cache_key(provider_id, frame_sha256)
        with self.storage.connect() as connection:
            connection.execute(
                """
                INSERT INTO recognition_cache (
                  cache_key,
                  frame_sha256,
                  provider_id,
                  recognition_mode,
                  result_json,
                  created_at,
                  expires_at,
                  hit_count,
                  last_hit_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, 0, NULL)
                ON CONFLICT(cache_key) DO UPDATE SET
                  frame_sha256=excluded.frame_sha256,
                  provider_id=excluded.provider_id,
                  recognition_mode=excluded.recognition_mode,
                  result_json=excluded.result_json,
                  created_at=excluded.created_at,
                  expires_at=excluded.expires_at,
                  hit_count=0,
                  last_hit_at=NULL
                """,
                (
                    cache_key,
                    frame_sha256,
                    provider_id,
                    result.recognition_mode,
                    _recognition_result_to_json(result),
                    _format_time(now),
                    _format_time(expires_at),
                ),
            )
            connection.commit()


class CachedRecognitionAdapter:
    """Recognition adapter wrapper that reuses fresh SQLite cache entries."""

    def __init__(
        self,
        inner: RecognitionPort,
        cache: RecognitionCache,
        *,
        ttl_seconds: int = DEFAULT_RECOGNITION_CACHE_TTL_SECONDS,
    ) -> None:
        self._inner = inner
        self._cache = cache
        self._ttl_seconds = ttl_seconds
        self._timings = ProviderTimingStore(cache.storage)
        self.adapter_id = inner.adapter_id
        self.recognition_mode = inner.recognition_mode
        self.last_cache_state = "not_checked"
        self.last_frame_sha256: str | None = None

    def recognize(self, frame: bytes) -> RecognitionResult:
        started = monotonic()
        frame_sha256 = hashlib.sha256(frame).hexdigest()
        self.last_frame_sha256 = frame_sha256
        lookup = self._cache.get(self.adapter_id, frame_sha256)
        self.last_cache_state = lookup.state
        if lookup.value is not None:
            self._record_recognition_timing(
                started,
                status="success",
                cache_state=lookup.state,
                candidate_count=len(lookup.value.candidates),
            )
            return lookup.value
        try:
            result = self._inner.recognize(frame)
        except Exception as error:
            self._record_recognition_timing(
                started,
                status="error",
                cache_state=lookup.state,
                error_code=getattr(error, "code", type(error).__name__),
            )
            raise
        self._cache.put(
            self.adapter_id,
            frame_sha256,
            result,
            ttl_seconds=self._ttl_seconds,
        )
        self._record_recognition_timing(
            started,
            status="success",
            cache_state=lookup.state,
            candidate_count=len(result.candidates),
        )
        return result

    def _record_recognition_timing(
        self,
        started: float,
        *,
        status: str,
        cache_state: str,
        candidate_count: int | None = None,
        error_code: str | None = None,
    ) -> None:
        self._timings.record(
            ProviderTiming(
                provider_id=self.adapter_id,
                stage="recognize_item",
                status=status,
                duration_ms=_elapsed_ms(started),
                error_code=error_code,
                raw_count=candidate_count,
                normalized_count=candidate_count,
                cache_state=cache_state,
            )
        )


class CompCache:
    """SQLite-backed comp evidence cache keyed by provider, kind and keyword."""

    def __init__(self, storage: AgentStorage) -> None:
        self.storage = storage

    def get(
        self,
        provider_id: str,
        evidence_kind: CompEvidenceKind,
        keyword: str,
    ) -> CompCacheLookup:
        cache_key = comp_cache_key(provider_id, evidence_kind, keyword)
        now = _now()
        with self.storage.connect() as connection:
            row = connection.execute(
                """
                SELECT evidence_json, stale_after, expires_at
                FROM comp_cache
                WHERE cache_key = ?
                """,
                (cache_key,),
            ).fetchone()
            if row is None:
                return CompCacheLookup(state="miss")
            expires_at = _parse_time(row["expires_at"])
            stale_after = _parse_time(row["stale_after"])
            if expires_at <= now:
                return CompCacheLookup(state="expired")
            state = "stale_hit" if stale_after <= now else "fresh_hit"
            connection.execute(
                """
                UPDATE comp_cache
                SET hit_count = hit_count + 1, last_hit_at = ?
                WHERE cache_key = ?
                """,
                (_format_time(now), cache_key),
            )
            connection.commit()
        return CompCacheLookup(
            state=state,
            value=_price_evidence_from_json(row["evidence_json"]),
        )

    def put(
        self,
        provider_id: str,
        evidence_kind: CompEvidenceKind,
        keyword: str,
        evidence: list[PriceEvidence],
        *,
        ttl_seconds: int,
        stale_after_seconds: int,
    ) -> None:
        if not evidence or ttl_seconds <= 0 or stale_after_seconds <= 0:
            return
        if stale_after_seconds > ttl_seconds:
            stale_after_seconds = ttl_seconds
        now = _now()
        cache_key = comp_cache_key(provider_id, evidence_kind, keyword)
        with self.storage.connect() as connection:
            connection.execute(
                """
                INSERT INTO comp_cache (
                  cache_key,
                  provider_id,
                  evidence_kind,
                  keyword,
                  evidence_json,
                  created_at,
                  stale_after,
                  expires_at,
                  hit_count,
                  last_hit_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, NULL)
                ON CONFLICT(cache_key) DO UPDATE SET
                  provider_id=excluded.provider_id,
                  evidence_kind=excluded.evidence_kind,
                  keyword=excluded.keyword,
                  evidence_json=excluded.evidence_json,
                  created_at=excluded.created_at,
                  stale_after=excluded.stale_after,
                  expires_at=excluded.expires_at,
                  hit_count=0,
                  last_hit_at=NULL
                """,
                (
                    cache_key,
                    provider_id,
                    evidence_kind,
                    keyword,
                    _price_evidence_to_json(evidence),
                    _format_time(now),
                    _format_time(now + timedelta(seconds=stale_after_seconds)),
                    _format_time(now + timedelta(seconds=ttl_seconds)),
                ),
            )
            connection.commit()


class CachedCompProvider:
    """Comp provider wrapper that reuses fresh cached evidence by canonical keyword."""

    _refresh_lock = threading.Lock()
    _refresh_inflight: set[str] = set()

    def __init__(
        self,
        inner: CompProviderPort,
        cache: CompCache,
        *,
        evidence_kind: CompEvidenceKind,
        ttl_seconds: int,
        stale_after_seconds: int,
    ) -> None:
        self._inner = inner
        self._cache = cache
        self._evidence_kind: CompEvidenceKind = evidence_kind
        self._ttl_seconds = ttl_seconds
        self._stale_after_seconds = stale_after_seconds
        self._timings = ProviderTimingStore(cache.storage)
        self.adapter_id = inner.adapter_id
        self.last_cache_state = "not_checked"
        self.last_keyword: str | None = None

    def retrieve(self, query: CompQuery) -> list[PriceEvidence]:
        started = monotonic()
        keyword = canonical_comp_keyword(query.candidate.display_name)
        self.last_keyword = keyword
        lookup = self._cache.get(self.adapter_id, self._evidence_kind, keyword)
        self.last_cache_state = lookup.state
        if lookup.state == "fresh_hit" and lookup.value is not None:
            self._record_comp_timing(
                started,
                status="success",
                keyword=keyword,
                cache_state=lookup.state,
                evidence_count=len(lookup.value),
            )
            return lookup.value
        if lookup.state == "stale_hit" and lookup.value is not None:
            self._schedule_stale_refresh(query, keyword)
            self._record_comp_timing(
                started,
                status="success",
                keyword=keyword,
                cache_state=lookup.state,
                evidence_count=len(lookup.value),
            )
            return lookup.value
        try:
            evidence = self._inner.retrieve(query)
        except Exception as error:
            self._record_comp_timing(
                started,
                status="error",
                keyword=keyword,
                cache_state=lookup.state,
                error_code=getattr(error, "code", type(error).__name__),
            )
            raise
        self._cache.put(
            self.adapter_id,
            self._evidence_kind,
            keyword,
            evidence,
            ttl_seconds=self._ttl_seconds,
            stale_after_seconds=self._stale_after_seconds,
        )
        self._record_comp_timing(
            started,
            status="success",
            keyword=keyword,
            cache_state=lookup.state,
            evidence_count=len(evidence),
        )
        return evidence

    def _record_comp_timing(
        self,
        started: float,
        *,
        status: str,
        keyword: str,
        cache_state: str,
        evidence_count: int | None = None,
        error_code: str | None = None,
    ) -> None:
        self._timings.record(
            ProviderTiming(
                provider_id=self.adapter_id,
                stage="retrieve_comps",
                keyword=keyword,
                status=status,
                duration_ms=_elapsed_ms(started),
                error_code=error_code,
                raw_count=evidence_count,
                normalized_count=evidence_count,
                cache_state=cache_state,
            )
        )

    def _schedule_stale_refresh(self, query: CompQuery, keyword: str) -> None:
        cache_key = comp_cache_key(self.adapter_id, self._evidence_kind, keyword)
        with self._refresh_lock:
            if cache_key in self._refresh_inflight:
                return
            self._refresh_inflight.add(cache_key)
        thread = threading.Thread(
            target=self._refresh_stale_cache,
            args=(query, keyword, cache_key),
            daemon=True,
        )
        thread.start()

    def _refresh_stale_cache(
        self,
        query: CompQuery,
        keyword: str,
        cache_key: str,
    ) -> None:
        started = monotonic()
        try:
            evidence = self._inner.retrieve(query)
            self._cache.put(
                self.adapter_id,
                self._evidence_kind,
                keyword,
                evidence,
                ttl_seconds=self._ttl_seconds,
                stale_after_seconds=self._stale_after_seconds,
            )
        except Exception as error:
            self._record_comp_timing(
                started,
                status="error",
                keyword=keyword,
                cache_state="stale_refresh",
                error_code=getattr(error, "code", type(error).__name__),
            )
        else:
            self._record_comp_timing(
                started,
                status="success",
                keyword=keyword,
                cache_state="stale_refresh",
                evidence_count=len(evidence),
            )
        finally:
            with self._refresh_lock:
                self._refresh_inflight.discard(cache_key)


def recognition_cache_key(provider_id: str, frame_sha256: str) -> str:
    return f"recognition:{provider_id}:{frame_sha256}"


def comp_cache_key(
    provider_id: str,
    evidence_kind: CompEvidenceKind,
    keyword: str,
) -> str:
    canonical = canonical_comp_keyword(keyword)
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return f"comp:{provider_id}:{evidence_kind}:{digest}"


def recognition_cache_ttl_from_environment() -> int:
    raw = os.getenv("FLIPRADAR_RECOGNITION_CACHE_TTL_SECONDS", "").strip()
    if not raw:
        return DEFAULT_RECOGNITION_CACHE_TTL_SECONDS
    try:
        value = int(raw)
    except ValueError as error:
        raise ValueError(
            "FLIPRADAR_RECOGNITION_CACHE_TTL_SECONDS must be a positive integer."
        ) from error
    if value <= 0:
        raise ValueError(
            "FLIPRADAR_RECOGNITION_CACHE_TTL_SECONDS must be a positive integer."
        )
    return value


def comp_cache_policy_from_environment(
    evidence_kind: CompEvidenceKind,
) -> tuple[int, int]:
    if evidence_kind == "active_listing_proxy":
        ttl_default = DEFAULT_ACTIVE_COMP_CACHE_TTL_SECONDS
        stale_default = DEFAULT_ACTIVE_COMP_CACHE_STALE_AFTER_SECONDS
        ttl_env = "FLIPRADAR_ACTIVE_COMP_CACHE_TTL_SECONDS"
        stale_env = "FLIPRADAR_ACTIVE_COMP_CACHE_STALE_AFTER_SECONDS"
    else:
        ttl_default = DEFAULT_SOLD_COMP_CACHE_TTL_SECONDS
        stale_default = DEFAULT_SOLD_COMP_CACHE_STALE_AFTER_SECONDS
        ttl_env = "FLIPRADAR_SOLD_COMP_CACHE_TTL_SECONDS"
        stale_env = "FLIPRADAR_SOLD_COMP_CACHE_STALE_AFTER_SECONDS"
    ttl_seconds = _positive_int_from_environment(ttl_env, ttl_default)
    stale_after_seconds = _positive_int_from_environment(stale_env, stale_default)
    return ttl_seconds, min(stale_after_seconds, ttl_seconds)


def infer_comp_evidence_kind(provider_id: str) -> CompEvidenceKind | None:
    lowered = provider_id.casefold()
    if "active" in lowered or "shopping" in lowered:
        return "active_listing_proxy"
    if "sold" in lowered or "apify" in lowered or "fixture" in lowered:
        return "sold_transaction"
    return None


def _recognition_result_to_json(result: RecognitionResult) -> str:
    import json

    return json.dumps(
        {
            "candidates": [candidate.model_dump(mode="json") for candidate in result.candidates],
            "disposition": result.disposition,
            "recognition_mode": result.recognition_mode,
            "adapter_id": result.adapter_id,
            "artifact_id": result.artifact_id,
            "artifact_sha256": result.artifact_sha256,
        },
        sort_keys=True,
    )


def _recognition_result_from_json(raw: str) -> RecognitionResult:
    import json

    payload = json.loads(raw)
    return RecognitionResult(
        candidates=tuple(
            Candidate.model_validate(candidate)
            for candidate in payload.get("candidates", [])
        ),
        disposition=payload["disposition"],
        recognition_mode=payload["recognition_mode"],
        adapter_id=payload["adapter_id"],
        artifact_id=payload.get("artifact_id"),
        artifact_sha256=payload.get("artifact_sha256"),
    )


def _price_evidence_to_json(evidence: list[PriceEvidence]) -> str:
    import json

    return json.dumps(
        [item.model_dump(mode="json") for item in evidence],
        sort_keys=True,
    )


def _price_evidence_from_json(raw: str) -> list[PriceEvidence]:
    import json

    payload = json.loads(raw)
    if not isinstance(payload, list):
        return []
    return [PriceEvidence.model_validate(item) for item in payload]


def _positive_int_from_environment(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError as error:
        raise ValueError(f"{name} must be a positive integer.") from error
    if value <= 0:
        raise ValueError(f"{name} must be a positive integer.")
    return value


def _elapsed_ms(started: float) -> int:
    return max(0, int((monotonic() - started) * 1000))


def _now() -> datetime:
    return datetime.now(UTC)


def _format_time(value: datetime) -> str:
    return value.isoformat()


def _parse_time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed
