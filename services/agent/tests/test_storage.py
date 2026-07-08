from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from flipradar_agent.storage import (
    DEFAULT_AGENT_DB_PATH,
    SCHEMA_VERSION,
    AgentStorage,
    resolve_database_path,
)


class AgentStorageTests(unittest.TestCase):
    def test_resolves_default_and_environment_database_path(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(
                resolve_database_path(),
                Path(DEFAULT_AGENT_DB_PATH).expanduser(),
            )

        with patch.dict(
            os.environ,
            {"FLIPRADAR_AGENT_DB_PATH": "~/custom/flipradar.db"},
            clear=True,
        ):
            self.assertEqual(
                resolve_database_path(),
                Path("~/custom/flipradar.db").expanduser(),
            )

    def test_explicit_path_takes_precedence_over_environment(self) -> None:
        with patch.dict(
            os.environ,
            {"FLIPRADAR_AGENT_DB_PATH": "/ignored/agent.db"},
            clear=True,
        ):
            self.assertEqual(
                resolve_database_path("/tmp/flipradar-test.db"),
                Path("/tmp/flipradar-test.db"),
            )

    def test_initialize_creates_parent_directory_and_schema(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "nested" / "agent.db"
            storage = AgentStorage(db_path)

            storage.initialize()

            self.assertTrue(db_path.exists())
            with storage.connect() as connection:
                tables = {
                    row["name"]
                    for row in connection.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    )
                }
                self.assertGreaterEqual(
                    tables,
                    {
                        "scan_jobs",
                        "recognition_cache",
                        "comp_cache",
                        "provider_timings",
                        "provider_runs",
                    },
                )
                self.assertEqual(
                    connection.execute("PRAGMA user_version").fetchone()[0],
                    SCHEMA_VERSION,
                )

    def test_connection_enables_foreign_keys_and_wal_for_file_db(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()

            with storage.connect() as connection:
                self.assertEqual(
                    connection.execute("PRAGMA foreign_keys").fetchone()[0],
                    1,
                )
                self.assertEqual(
                    connection.execute("PRAGMA journal_mode").fetchone()[0],
                    "wal",
                )

    def test_initialize_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")

            storage.initialize()
            storage.initialize()

            with storage.connect() as connection:
                connection.execute(
                    """
                    INSERT INTO provider_timings (
                      provider_id, stage, status, duration_ms, created_at
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    ("provider", "recognize_item", "success", 12, "2026-07-08T00:00:00Z"),
                )
                connection.commit()
                count = connection.execute(
                    "SELECT COUNT(*) FROM provider_timings"
                ).fetchone()[0]
                self.assertEqual(count, 1)

    def test_initialize_migrates_missing_scan_job_request_json_column(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.path.parent.mkdir(parents=True, exist_ok=True)
            with storage.connect() as connection:
                connection.executescript(
                    """
                    CREATE TABLE scan_jobs (
                      scan_id TEXT PRIMARY KEY,
                      status TEXT NOT NULL,
                      execution_mode TEXT NOT NULL,
                      recognition_mode TEXT,
                      recognition_adapter TEXT,
                      created_at TEXT NOT NULL,
                      updated_at TEXT NOT NULL,
                      completed_at TEXT,
                      error_code TEXT,
                      error_message TEXT,
                      result_json TEXT
                    );
                    """
                )
                connection.commit()

            storage.initialize()

            with storage.connect() as connection:
                columns = {
                    row["name"]
                    for row in connection.execute("PRAGMA table_info(scan_jobs)")
                }
            self.assertIn("request_json", columns)


if __name__ == "__main__":
    unittest.main()
