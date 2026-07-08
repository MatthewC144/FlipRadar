from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from flipradar_agent.jobs import ScanJobStore
from flipradar_agent.storage import AgentStorage
from flipradar_contracts import ScanProgressResult, ScanRequest


def scan_request() -> ScanRequest:
    return ScanRequest.model_validate(
        {
            "scan_id": "550e8400-e29b-41d4-a716-446655440000",
            "mode": "manual",
            "captured_at": "2026-07-08T12:00:00Z",
            "execution_mode": "fixture",
        }
    )


def progress(state: str = "captured", sequence: int = 0) -> ScanProgressResult:
    return ScanProgressResult.model_validate(
        {
            "scan_id": "550e8400-e29b-41d4-a716-446655440000",
            "execution_mode": "fixture",
            "state": state,
            "sequence": sequence,
            "candidates": [],
            "evidence": [],
            "valuation": None,
            "error": None,
            "warnings": [],
            "timings": [],
            "recognition_mode": "demo",
            "recognition_adapter": "flipradar-demo-recognition-v1",
            "updated_at": "2026-07-08T12:00:00Z",
        }
    )


class ScanJobStoreTests(unittest.TestCase):
    def test_create_job_persists_request_context(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = ScanJobStore(AgentStorage(Path(tmp) / "agent.db"))
            store.initialize()
            request = scan_request()

            store.create_job(
                request,
                recognition_mode="demo",
                recognition_adapter="fixture",
                status="pending",
            )

            with store.storage.connect() as connection:
                row = connection.execute(
                    "SELECT * FROM scan_jobs WHERE scan_id = ?",
                    (request.scan_id,),
                ).fetchone()
            self.assertIsNotNone(row)
            self.assertEqual(row["status"], "pending")
            self.assertEqual(row["execution_mode"], "fixture")
            self.assertEqual(
                json.loads(row["request_json"])["scan_id"],
                request.scan_id,
            )

    def test_save_and_get_progress_round_trips_latest_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = ScanJobStore(AgentStorage(Path(tmp) / "agent.db"))
            store.initialize()
            request = scan_request()
            store.create_job(request)

            store.save_progress(progress(state="captured", sequence=0))
            store.save_progress(progress(state="recognized", sequence=1))

            loaded = store.get_progress(request.scan_id)

            self.assertIsNotNone(loaded)
            assert loaded is not None
            self.assertEqual(loaded.state, "recognized")
            self.assertEqual(loaded.sequence, 1)

            with store.storage.connect() as connection:
                row = connection.execute(
                    "SELECT status, completed_at FROM scan_jobs WHERE scan_id = ?",
                    (request.scan_id,),
                ).fetchone()
            self.assertEqual(row["status"], "recognized")
            self.assertIsNone(row["completed_at"])

    def test_final_progress_records_completion_and_error_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = ScanJobStore(AgentStorage(Path(tmp) / "agent.db"))
            store.initialize()

            final_progress = ScanProgressResult.model_validate(
                {
                    **progress(state="degraded", sequence=2).model_dump(),
                    "error": {
                        "code": "COMP_TIMEOUT",
                        "message": "provider timeout",
                        "retryable": True,
                    },
                }
            )

            store.save_progress(final_progress)

            with store.storage.connect() as connection:
                row = connection.execute(
                    """
                    SELECT status, completed_at, error_code, error_message
                    FROM scan_jobs
                    WHERE scan_id = ?
                    """,
                    (final_progress.scan_id,),
                ).fetchone()
            self.assertEqual(row["status"], "degraded")
            self.assertIsNotNone(row["completed_at"])
            self.assertEqual(row["error_code"], "COMP_TIMEOUT")
            self.assertEqual(row["error_message"], "provider timeout")

    def test_missing_progress_returns_none(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = ScanJobStore(AgentStorage(Path(tmp) / "agent.db"))
            store.initialize()

            self.assertIsNone(
                store.get_progress("550e8400-e29b-41d4-a716-446655440001")
            )


if __name__ == "__main__":
    unittest.main()
