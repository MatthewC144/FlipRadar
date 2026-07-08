from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from .storage import AgentStorage


@dataclass(frozen=True)
class ProviderRunRecord:
    provider_id: str
    status: str
    scan_id: str | None = None
    external_run_id: str | None = None
    request_json: dict[str, Any] | None = None
    result_json: dict[str, Any] | list[Any] | None = None
    error_code: str | None = None
    error_message: str | None = None


class ProviderRunStore:
    """Durable provider-run metadata for async external lifecycles."""

    def __init__(self, storage: AgentStorage) -> None:
        self.storage = storage

    def save(self, record: ProviderRunRecord) -> None:
        now = _now()
        completed_at = now if record.status in {"SUCCEEDED", "FAILED", "TIMED-OUT"} else None
        with self.storage.connect() as connection:
            connection.execute(
                """
                INSERT INTO provider_runs (
                  scan_id,
                  provider_id,
                  external_run_id,
                  status,
                  request_json,
                  result_json,
                  created_at,
                  updated_at,
                  completed_at,
                  error_code,
                  error_message
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(provider_id, external_run_id) DO UPDATE SET
                  scan_id=excluded.scan_id,
                  status=excluded.status,
                  request_json=COALESCE(excluded.request_json, provider_runs.request_json),
                  result_json=COALESCE(excluded.result_json, provider_runs.result_json),
                  updated_at=excluded.updated_at,
                  completed_at=excluded.completed_at,
                  error_code=excluded.error_code,
                  error_message=excluded.error_message
                """,
                (
                    record.scan_id,
                    record.provider_id,
                    record.external_run_id,
                    record.status,
                    _json_or_none(record.request_json),
                    _json_or_none(record.result_json),
                    now,
                    now,
                    completed_at,
                    record.error_code,
                    record.error_message,
                ),
            )
            connection.commit()

    def get(self, provider_id: str, external_run_id: str) -> ProviderRunRecord | None:
        with self.storage.connect() as connection:
            row = connection.execute(
                """
                SELECT scan_id,
                       provider_id,
                       external_run_id,
                       status,
                       request_json,
                       result_json,
                       error_code,
                       error_message
                FROM provider_runs
                WHERE provider_id = ? AND external_run_id = ?
                """,
                (provider_id, external_run_id),
            ).fetchone()
        if row is None:
            return None
        return ProviderRunRecord(
            scan_id=row["scan_id"],
            provider_id=row["provider_id"],
            external_run_id=row["external_run_id"],
            status=row["status"],
            request_json=_json_load_or_none(row["request_json"]),
            result_json=_json_load_or_none(row["result_json"]),
            error_code=row["error_code"],
            error_message=row["error_message"],
        )


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _json_or_none(value: object) -> str | None:
    if value is None:
        return None
    return json.dumps(value, sort_keys=True)


def _json_load_or_none(value: str | None) -> Any:
    if value is None:
        return None
    return json.loads(value)
