from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from .storage import AgentStorage


@dataclass(frozen=True)
class ProviderTiming:
    provider_id: str
    stage: str
    status: str
    duration_ms: int
    scan_id: str | None = None
    keyword: str | None = None
    error_code: str | None = None
    raw_count: int | None = None
    normalized_count: int | None = None
    cache_state: str | None = None


class ProviderTimingStore:
    """Persist provider/cache stage timings for local diagnostics."""

    def __init__(self, storage: AgentStorage) -> None:
        self.storage = storage

    def record(self, timing: ProviderTiming) -> None:
        with self.storage.connect() as connection:
            connection.execute(
                """
                INSERT INTO provider_timings (
                  scan_id,
                  provider_id,
                  stage,
                  keyword,
                  status,
                  duration_ms,
                  error_code,
                  raw_count,
                  normalized_count,
                  cache_state,
                  created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    timing.scan_id,
                    timing.provider_id,
                    timing.stage,
                    timing.keyword,
                    timing.status,
                    timing.duration_ms,
                    timing.error_code,
                    timing.raw_count,
                    timing.normalized_count,
                    timing.cache_state,
                    datetime.now(UTC).isoformat(),
                ),
            )
            connection.commit()
