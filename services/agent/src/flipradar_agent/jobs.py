from __future__ import annotations

from datetime import UTC, datetime

from flipradar_contracts import (
    DomainError,
    ScanProgressResult,
    ScanRequest,
    ScanResult,
)

from .storage import AgentStorage
from .workflow.progress import progress_trace_summary


FINAL_PROGRESS_STATES = {"completed", "verified", "degraded", "failed"}


class DuplicateScanError(ValueError):
    """This scan ID has already been claimed."""


class ScanJobStore:
    """Durable scan progress store backed by SQLite."""

    def __init__(self, storage: AgentStorage) -> None:
        self.storage = storage

    @classmethod
    def from_environment(cls) -> ScanJobStore:
        return cls(AgentStorage.from_environment())

    def initialize(self) -> None:
        self.storage.initialize()

    def create_job(
        self,
        request: ScanRequest,
        *,
        recognition_mode: str | None = None,
        recognition_adapter: str | None = None,
        status: str = "pending",
    ) -> None:
        now = _now()
        with self.storage.connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO scan_jobs (
                  scan_id,
                  status,
                  execution_mode,
                  recognition_mode,
                  recognition_adapter,
                  request_json,
                  created_at,
                  updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(scan_id) DO NOTHING
                """,
                (
                    request.scan_id,
                    status,
                    request.execution_mode,
                    recognition_mode,
                    recognition_adapter,
                    request.model_dump_json(),
                    now,
                    now,
                ),
            )
            if not cursor.rowcount:
                raise DuplicateScanError("Scan ID already used. Poll the existing scan.")

    def recover_interrupted(self) -> None:
        """Single-worker startup only. Frames are never replayed or billed again."""
        with self.storage.connect() as connection:
            rows = connection.execute(
                "SELECT scan_id, execution_mode, recognition_mode, recognition_adapter, "
                "json_extract(result_json, '$.sequence') AS sequence "
                "FROM scan_jobs WHERE completed_at IS NULL"
            ).fetchall()
        for row in rows:
            # Old snapshots can predate today's validation rules. Only the
            # sequence is needed to atomically replace interrupted work.
            sequence = row["sequence"]
            self.save_progress(interrupted_progress(
                scan_id=row["scan_id"],
                execution_mode=row["execution_mode"],
                recognition_mode=row["recognition_mode"] or "demo",
                recognition_adapter=row["recognition_adapter"] or "unknown",
                previous_sequence=sequence,
            ), expected_sequence=sequence if sequence is not None else -1)

    def save_progress(
        self, progress: ScanProgressResult, *, expected_sequence: int | None = None
    ) -> bool:
        completed_at = _now() if progress.state in FINAL_PROGRESS_STATES else None
        error_code = progress.error.code if progress.error is not None else None
        error_message = progress.error.message if progress.error is not None else None
        return self._upsert_snapshot(
            expected_sequence=expected_sequence,
            scan_id=progress.scan_id,
            status=progress.state,
            execution_mode=progress.execution_mode,
            recognition_mode=progress.recognition_mode,
            recognition_adapter=progress.recognition_adapter,
            result_json=progress.model_dump_json(),
            completed_at=completed_at,
            error_code=error_code,
            error_message=error_message,
        )

    def save_result(self, result: ScanResult) -> None:
        progress = _progress_from_result(result)
        self.save_progress(progress)

    def get_progress(self, scan_id: str) -> ScanProgressResult | None:
        with self.storage.connect() as connection:
            row = connection.execute(
                "SELECT result_json FROM scan_jobs WHERE scan_id = ?",
                (scan_id,),
            ).fetchone()
        if row is None or not row["result_json"]:
            return None
        return ScanProgressResult.model_validate_json(row["result_json"])

    def _upsert_snapshot(
        self,
        *,
        scan_id: str,
        status: str,
        execution_mode: str,
        recognition_mode: str | None,
        recognition_adapter: str | None,
        result_json: str,
        completed_at: str | None,
        error_code: str | None,
        error_message: str | None,
        expected_sequence: int | None,
    ) -> bool:
        now = _now()
        with self.storage.connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO scan_jobs (
                  scan_id,
                  status,
                  execution_mode,
                  recognition_mode,
                  recognition_adapter,
                  created_at,
                  updated_at,
                  completed_at,
                  error_code,
                  error_message,
                  result_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(scan_id) DO UPDATE SET
                  status=excluded.status,
                  execution_mode=excluded.execution_mode,
                  recognition_mode=excluded.recognition_mode,
                  recognition_adapter=excluded.recognition_adapter,
                  updated_at=excluded.updated_at,
                  completed_at=excluded.completed_at,
                  error_code=excluded.error_code,
                  error_message=excluded.error_message,
                  result_json=excluded.result_json
                WHERE ? IS NULL
                   OR COALESCE(json_extract(scan_jobs.result_json, '$.sequence'), -1) = ?
                """,
                (
                    scan_id,
                    status,
                    execution_mode,
                    recognition_mode,
                    recognition_adapter,
                    now,
                    now,
                    completed_at,
                    error_code,
                    error_message,
                    result_json,
                    expected_sequence,
                    expected_sequence,
                ),
            )
            return cursor.rowcount == 1


def interrupted_progress(
    *, scan_id: str, execution_mode: str, recognition_mode: str,
    recognition_adapter: str, previous_sequence: int | None,
) -> ScanProgressResult:
    return ScanProgressResult(
        scan_id=scan_id,
        execution_mode=execution_mode,
        recognition_mode=recognition_mode,
        recognition_adapter=recognition_adapter,
        state="degraded",
        sequence=(previous_sequence or 0) + 1,
        candidates=[], evidence=[], valuation=None, warnings=[], timings=[],
        error=DomainError(
            code="SCAN_INTERRUPTED",
            message="Scan interrupted. Capture again with a new scan ID.",
            retryable=True,
        ),
        trace_summary=progress_trace_summary(
            state="degraded", emitted_by="scan_service",
            parent_sequence=previous_sequence,
        ),
        updated_at=_now(),
    )


def _progress_from_result(result: ScanResult) -> ScanProgressResult:
    return ScanProgressResult(
        scan_id=result.scan_id,
        execution_mode=result.execution_mode,
        state="degraded" if result.status == "degraded" else "completed",
        sequence=3,
        candidates=result.candidates,
        evidence=result.evidence,
        evidence_decisions=result.evidence_decisions,
        valuation=result.valuation,
        error=result.error,
        warnings=result.warnings or [],
        timings=result.timings,
        diagnostics=result.diagnostics,
        product_identity=result.product_identity,
        pricing_query_plan=result.pricing_query_plan,
        candidate_verification=result.candidate_verification,
        recognition_mode=result.recognition_mode,
        recognition_adapter=result.recognition_adapter,
        updated_at=_now(),
    )


def _now() -> str:
    return datetime.now(UTC).isoformat()
