from __future__ import annotations

import os
import sqlite3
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
                        "verification_routing_decisions",
                        "ai_invocation_traces",
                        "ai_prompt_versions",
                        "ai_model_pricing",
                        "background_operations",
                        "background_operation_events",
                        "ai_eval_runs",
                        "ai_eval_case_results",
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

    def test_ai_production_hardening_tables_have_required_columns(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()

            with storage.connect() as connection:
                ai_trace_columns = {
                    row["name"]
                    for row in connection.execute(
                        "PRAGMA table_info(ai_invocation_traces)"
                    )
                }
                self.assertGreaterEqual(
                    ai_trace_columns,
                    {
                        "call_id",
                        "scan_id",
                        "operation_id",
                        "task_type",
                        "provider",
                        "effective_provider",
                        "model",
                        "prompt_id",
                        "prompt_version",
                        "schema_version",
                        "routing_decision_id",
                        "routing_reason_codes_json",
                        "started_at",
                        "completed_at",
                        "latency_ms",
                        "input_tokens",
                        "output_tokens",
                        "reasoning_tokens",
                        "total_tokens",
                        "estimated_cost_usd",
                        "usage_status",
                        "status",
                        "fallback_used",
                        "output_parse_status",
                        "decision_changed",
                        "valuation_recalculated",
                        "error_code",
                        "error_message",
                        "metadata_json",
                    },
                )

                routing_columns = {
                    row["name"]
                    for row in connection.execute(
                        "PRAGMA table_info(verification_routing_decisions)"
                    )
                }
                self.assertGreaterEqual(
                    routing_columns,
                    {
                        "id",
                        "scan_id",
                        "operation_id",
                        "stage",
                        "action",
                        "budget_class",
                        "reason_codes_json",
                        "requested_verifiers_json",
                        "context_json",
                        "created_at",
                    },
                )

                background_columns = {
                    row["name"]
                    for row in connection.execute(
                        "PRAGMA table_info(background_operations)"
                    )
                }
                self.assertGreaterEqual(
                    background_columns,
                    {
                        "operation_id",
                        "scan_id",
                        "operation_type",
                        "parent_sequence",
                        "identity_version",
                        "identity_version_key",
                        "pricing_query_fingerprint",
                        "status",
                        "started_at",
                        "updated_at",
                        "completed_at",
                        "attempt_count",
                        "stale_rejection_reason",
                        "error_code",
                        "error_message",
                        "metadata_json",
                    },
                )

                eval_run_columns = {
                    row["name"]
                    for row in connection.execute("PRAGMA table_info(ai_eval_runs)")
                }
                self.assertGreaterEqual(
                    eval_run_columns,
                    {
                        "run_id",
                        "dataset_id",
                        "dataset_version",
                        "manifest_sha256",
                        "label_version",
                        "metric_version",
                        "modes_json",
                        "provider_versions_json",
                        "started_at",
                        "completed_at",
                        "status",
                        "report_json_path",
                        "report_md_path",
                        "summary_json",
                    },
                )

    def test_ai_production_hardening_indices_are_created(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()

            with storage.connect() as connection:
                indices = {
                    row["name"]
                    for row in connection.execute(
                        "SELECT name FROM sqlite_master WHERE type='index'"
                    )
                }

            self.assertGreaterEqual(
                indices,
                {
                    "idx_verification_routing_scan_created",
                    "idx_ai_invocation_scan_started",
                    "idx_ai_invocation_task_status",
                    "idx_background_operations_scan_status",
                    "idx_background_operations_fingerprint",
                    "idx_background_operation_events_operation",
                    "idx_ai_eval_runs_dataset",
                    "idx_ai_eval_case_results_run_mode",
                },
            )

    def test_ai_eval_case_results_are_unique_per_run_case_and_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()

            with storage.connect() as connection:
                connection.execute(
                    """
                    INSERT INTO ai_eval_runs (
                      run_id,
                      dataset_id,
                      dataset_version,
                      manifest_sha256,
                      label_version,
                      metric_version,
                      modes_json,
                      started_at,
                      status
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        "run-1",
                        "real-noisy-scans",
                        "v1",
                        "sha256",
                        "labels-v1",
                        "metrics-v1",
                        '["deterministic"]',
                        "2026-08-04T00:00:00Z",
                        "success",
                    ),
                )
                connection.execute(
                    """
                    INSERT INTO ai_eval_case_results (
                      run_id, case_id, mode, result_json
                    )
                    VALUES (?, ?, ?, ?)
                    """,
                    ("run-1", "case-1", "deterministic", "{}"),
                )
                with self.assertRaises(sqlite3.IntegrityError):
                    connection.execute(
                        """
                        INSERT INTO ai_eval_case_results (
                          run_id, case_id, mode, result_json
                        )
                        VALUES (?, ?, ?, ?)
                        """,
                        ("run-1", "case-1", "deterministic", "{}"),
                    )

    def test_ai_invocation_trace_can_reference_routing_decision(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()

            with storage.connect() as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO verification_routing_decisions (
                      scan_id,
                      stage,
                      action,
                      budget_class,
                      reason_codes_json,
                      requested_verifiers_json,
                      created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        "scan-1",
                        "verify_evidence_relevance",
                        "evidence_verify",
                        "standard",
                        '["high_value_item"]',
                        '["evidence_ai"]',
                        "2026-08-04T00:00:00Z",
                    ),
                )
                routing_id = cursor.lastrowid
                connection.execute(
                    """
                    INSERT INTO ai_invocation_traces (
                      call_id,
                      scan_id,
                      task_type,
                      provider,
                      model,
                      prompt_id,
                      prompt_version,
                      schema_version,
                      routing_decision_id,
                      started_at,
                      status
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        "call-1",
                        "scan-1",
                        "evidence_verification",
                        "openai",
                        "gpt-5.6-terra",
                        "evidence-relevance",
                        "v1",
                        "v1",
                        routing_id,
                        "2026-08-04T00:00:01Z",
                        "success",
                    ),
                )
                row = connection.execute(
                    """
                    SELECT routing.action AS action, trace.task_type AS task_type
                    FROM ai_invocation_traces trace
                    JOIN verification_routing_decisions routing
                      ON routing.id = trace.routing_decision_id
                    WHERE trace.call_id = ?
                    """,
                    ("call-1",),
                ).fetchone()

            self.assertEqual(row["action"], "evidence_verify")
            self.assertEqual(row["task_type"], "evidence_verification")


if __name__ == "__main__":
    unittest.main()
