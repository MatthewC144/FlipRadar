from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from flipradar_contracts import PricingQueryPlan, ProductIdentity, ScanProgressResult

from .storage import AgentStorage


STALE_REASON_SCAN_MISMATCH = "scan_id_mismatch"
STALE_REASON_SEQUENCE_ROLLED_BACK = "sequence_rolled_back"
STALE_REASON_IDENTITY_VERSION_MISMATCH = "identity_version_mismatch"
STALE_REASON_PRICING_QUERY_MISMATCH = "pricing_query_fingerprint_mismatch"
STALE_REASON_OPERATION_ALREADY_APPLIED = "operation_already_applied"
STALE_REASON_OPERATION_NOT_FOUND = "operation_not_found"
STALE_REASON_OPERATION_CONTEXT_INCOMPLETE = "operation_context_incomplete"


@dataclass(frozen=True)
class BackgroundOperationRecord:
    operation_id: str
    scan_id: str
    operation_type: str
    parent_sequence: int
    status: str
    started_at: str
    updated_at: str
    identity_version: int | None = None
    identity_version_key: str | None = None
    pricing_query_fingerprint: str | None = None
    completed_at: str | None = None
    attempt_count: int = 0
    stale_rejection_reason: str | None = None
    error_code: str | None = None
    error_message: str | None = None
    metadata: dict[str, Any] | None = None


@dataclass(frozen=True)
class BackgroundWriteValidationResult:
    accepted: bool
    reason_code: str | None = None


class BackgroundOperationStore:
    """Persist background operation lifecycle and stale-write decisions."""

    def __init__(self, storage: AgentStorage) -> None:
        self.storage = storage

    def start(self, record: BackgroundOperationRecord) -> None:
        now = _now()
        started_at = record.started_at or now
        with self.storage.connect() as connection:
            connection.execute(
                """
                INSERT INTO background_operations (
                  operation_id,
                  scan_id,
                  operation_type,
                  parent_sequence,
                  identity_version,
                  identity_version_key,
                  pricing_query_fingerprint,
                  status,
                  started_at,
                  updated_at,
                  completed_at,
                  attempt_count,
                  stale_rejection_reason,
                  error_code,
                  error_message,
                  metadata_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(operation_id) DO UPDATE SET
                  updated_at=excluded.updated_at,
                  attempt_count=background_operations.attempt_count + 1,
                  metadata_json=COALESCE(excluded.metadata_json, background_operations.metadata_json)
                """,
                (
                    record.operation_id,
                    record.scan_id,
                    record.operation_type,
                    record.parent_sequence,
                    record.identity_version,
                    record.identity_version_key,
                    record.pricing_query_fingerprint,
                    record.status,
                    started_at,
                    now,
                    record.completed_at,
                    record.attempt_count,
                    record.stale_rejection_reason,
                    record.error_code,
                    record.error_message,
                    _json_or_none(record.metadata),
                ),
            )
            connection.execute(
                """
                INSERT INTO background_operation_events (
                  operation_id,
                  scan_id,
                  event_type,
                  sequence,
                  reason_code,
                  created_at,
                  metadata_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.operation_id,
                    record.scan_id,
                    "started",
                    record.parent_sequence,
                    None,
                    now,
                    _json_or_none(record.metadata),
                ),
            )
            connection.commit()

    def complete(self, operation_id: str, *, metadata: dict[str, Any] | None = None) -> None:
        self._finish(
            operation_id,
            status="completed",
            event_type="completed",
            reason_code=None,
            metadata=metadata,
        )

    def reject_stale(
        self,
        operation_id: str,
        *,
        reason_code: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self._finish(
            operation_id,
            status="stale_rejected",
            event_type="stale_write_rejected",
            reason_code=reason_code,
            metadata=metadata,
        )

    def get(self, operation_id: str) -> BackgroundOperationRecord | None:
        with self.storage.connect() as connection:
            row = connection.execute(
                """
                SELECT operation_id,
                       scan_id,
                       operation_type,
                       parent_sequence,
                       identity_version,
                       identity_version_key,
                       pricing_query_fingerprint,
                       status,
                       started_at,
                       updated_at,
                       completed_at,
                       attempt_count,
                       stale_rejection_reason,
                       error_code,
                       error_message,
                       metadata_json
                FROM background_operations
                WHERE operation_id = ?
                """,
                (operation_id,),
            ).fetchone()
        if row is None:
            return None
        return BackgroundOperationRecord(
            operation_id=row["operation_id"],
            scan_id=row["scan_id"],
            operation_type=row["operation_type"],
            parent_sequence=row["parent_sequence"],
            identity_version=row["identity_version"],
            identity_version_key=row["identity_version_key"],
            pricing_query_fingerprint=row["pricing_query_fingerprint"],
            status=row["status"],
            started_at=row["started_at"],
            updated_at=row["updated_at"],
            completed_at=row["completed_at"],
            attempt_count=row["attempt_count"],
            stale_rejection_reason=row["stale_rejection_reason"],
            error_code=row["error_code"],
            error_message=row["error_message"],
            metadata=_json_load(row["metadata_json"]),
        )

    def validate_before_write(
        self,
        *,
        operation_id: str,
        current: ScanProgressResult | None,
    ) -> BackgroundWriteValidationResult:
        operation = self.get(operation_id)
        if operation is None:
            return BackgroundWriteValidationResult(
                accepted=False,
                reason_code=STALE_REASON_OPERATION_NOT_FOUND,
            )
        return validate_background_write(operation=operation, current=current)

    def _finish(
        self,
        operation_id: str,
        *,
        status: str,
        event_type: str,
        reason_code: str | None,
        metadata: dict[str, Any] | None,
    ) -> None:
        now = _now()
        with self.storage.connect() as connection:
            row = connection.execute(
                "SELECT scan_id, parent_sequence FROM background_operations WHERE operation_id = ?",
                (operation_id,),
            ).fetchone()
            if row is None:
                return
            connection.execute(
                """
                UPDATE background_operations
                SET status = ?,
                    updated_at = ?,
                    completed_at = ?,
                    stale_rejection_reason = ?,
                    metadata_json = COALESCE(?, metadata_json)
                WHERE operation_id = ?
                """,
                (
                    status,
                    now,
                    now,
                    reason_code,
                    _json_or_none(metadata),
                    operation_id,
                ),
            )
            connection.execute(
                """
                INSERT INTO background_operation_events (
                  operation_id,
                  scan_id,
                  event_type,
                  sequence,
                  reason_code,
                  created_at,
                  metadata_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    operation_id,
                    row["scan_id"],
                    event_type,
                    row["parent_sequence"],
                    reason_code,
                    now,
                    _json_or_none(metadata),
                ),
            )
            connection.commit()


def validate_background_write(
    *,
    operation: BackgroundOperationRecord,
    current: ScanProgressResult | None,
) -> BackgroundWriteValidationResult:
    if current is None:
        return BackgroundWriteValidationResult(
            accepted=False,
            reason_code=STALE_REASON_OPERATION_CONTEXT_INCOMPLETE,
        )
    if current.scan_id != operation.scan_id:
        return BackgroundWriteValidationResult(
            accepted=False,
            reason_code=STALE_REASON_SCAN_MISMATCH,
        )
    if current.sequence < operation.parent_sequence:
        return BackgroundWriteValidationResult(
            accepted=False,
            reason_code=STALE_REASON_SEQUENCE_ROLLED_BACK,
        )
    if operation.status in {"completed", "stale_rejected"}:
        return BackgroundWriteValidationResult(
            accepted=False,
            reason_code=STALE_REASON_OPERATION_ALREADY_APPLIED,
        )
    if not operation.identity_version_key or not operation.pricing_query_fingerprint:
        return BackgroundWriteValidationResult(
            accepted=False,
            reason_code=STALE_REASON_OPERATION_CONTEXT_INCOMPLETE,
        )
    if _identity_version_key(current) != operation.identity_version_key:
        return BackgroundWriteValidationResult(
            accepted=False,
            reason_code=STALE_REASON_IDENTITY_VERSION_MISMATCH,
        )
    if pricing_query_fingerprint_from_progress(current) != (
        operation.pricing_query_fingerprint
    ):
        return BackgroundWriteValidationResult(
            accepted=False,
            reason_code=STALE_REASON_PRICING_QUERY_MISMATCH,
        )
    return BackgroundWriteValidationResult(accepted=True)


def background_operation_from_progress(
    *,
    operation_id: str,
    operation_type: str,
    progress: ScanProgressResult,
    metadata: dict[str, Any] | None = None,
) -> BackgroundOperationRecord:
    return BackgroundOperationRecord(
        operation_id=operation_id,
        scan_id=progress.scan_id,
        operation_type=operation_type,
        parent_sequence=progress.sequence,
        identity_version_key=_identity_version_key(progress),
        pricing_query_fingerprint=pricing_query_fingerprint_from_progress(progress),
        status="running",
        started_at=_now(),
        updated_at=_now(),
        metadata=metadata,
    )


def pricing_query_fingerprint(
    *,
    product_identity: ProductIdentity | None,
    pricing_query_plan: PricingQueryPlan | None,
) -> str | None:
    if product_identity is None and pricing_query_plan is None:
        return None
    payload = {
        "identity_version": (
            product_identity.identity_version if product_identity is not None else None
        ),
        "brand": product_identity.brand if product_identity is not None else None,
        "casting": product_identity.casting if product_identity is not None else None,
        "model_name": (
            product_identity.model_name if product_identity is not None else None
        ),
        "release_year": (
            product_identity.release_year if product_identity is not None else None
        ),
        "rarity_variant": (
            product_identity.rarity_variant if product_identity is not None else None
        ),
        "packaging": product_identity.packaging if product_identity is not None else None,
        "source_candidate_ids": (
            product_identity.source_candidate_ids if product_identity is not None else []
        ),
        "query_version": (
            pricing_query_plan.query_version if pricing_query_plan is not None else None
        ),
        "primary_query": (
            pricing_query_plan.primary_query if pricing_query_plan is not None else None
        ),
        "fallback_queries": (
            pricing_query_plan.fallback_queries if pricing_query_plan is not None else []
        ),
        "required_anchors": (
            pricing_query_plan.required_anchors if pricing_query_plan is not None else []
        ),
        "excluded_terms": (
            pricing_query_plan.excluded_terms if pricing_query_plan is not None else []
        ),
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def pricing_query_fingerprint_from_progress(
    progress: ScanProgressResult,
) -> str | None:
    return pricing_query_fingerprint(
        product_identity=progress.product_identity,
        pricing_query_plan=progress.pricing_query_plan,
    )


def _identity_version_key(progress: ScanProgressResult) -> str | None:
    if progress.product_identity is None:
        return None
    return progress.product_identity.identity_version


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _json_or_none(value: object) -> str | None:
    if value is None:
        return None
    return json.dumps(value, sort_keys=True)


def _json_load(value: str | None) -> Any:
    if value is None:
        return None
    return json.loads(value)
