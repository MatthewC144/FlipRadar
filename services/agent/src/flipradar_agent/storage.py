from __future__ import annotations

import os
import sqlite3
from pathlib import Path


DEFAULT_AGENT_DB_PATH = Path("~/.flipradar/agent.db")
SCHEMA_VERSION = 4


def resolve_database_path(raw_path: str | os.PathLike[str] | None = None) -> Path:
    """Return the SQLite database path from an explicit value or environment."""
    value = (
        str(raw_path)
        if raw_path is not None
        else os.getenv("FLIPRADAR_AGENT_DB_PATH", "")
    ).strip()
    if not value:
        value = str(DEFAULT_AGENT_DB_PATH)
    return Path(value).expanduser()


class AgentStorage:
    """SQLite storage foundation for scan jobs, caches and provider timings."""

    def __init__(self, path: str | os.PathLike[str] | Path | None = None) -> None:
        self.path = resolve_database_path(path)

    @classmethod
    def from_environment(cls) -> AgentStorage:
        return cls(resolve_database_path())

    def initialize(self) -> None:
        if self.path != Path(":memory:"):
            self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as connection:
            self._initialize_schema(connection)

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        if self.path != Path(":memory:"):
            connection.execute("PRAGMA journal_mode=WAL")
        return connection

    def _initialize_schema(self, connection: sqlite3.Connection) -> None:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS scan_jobs (
              scan_id TEXT PRIMARY KEY,
              status TEXT NOT NULL,
              execution_mode TEXT NOT NULL,
              recognition_mode TEXT,
              recognition_adapter TEXT,
              request_json TEXT,
              created_at TEXT NOT NULL,
              updated_at TEXT NOT NULL,
              completed_at TEXT,
              error_code TEXT,
              error_message TEXT,
              result_json TEXT
            );

            CREATE TABLE IF NOT EXISTS recognition_cache (
              cache_key TEXT PRIMARY KEY,
              frame_sha256 TEXT NOT NULL,
              provider_id TEXT NOT NULL,
              recognition_mode TEXT NOT NULL,
              result_json TEXT NOT NULL,
              created_at TEXT NOT NULL,
              expires_at TEXT NOT NULL,
              hit_count INTEGER NOT NULL DEFAULT 0,
              last_hit_at TEXT
            );

            CREATE TABLE IF NOT EXISTS comp_cache (
              cache_key TEXT PRIMARY KEY,
              provider_id TEXT NOT NULL,
              evidence_kind TEXT NOT NULL,
              keyword TEXT NOT NULL,
              evidence_json TEXT NOT NULL,
              created_at TEXT NOT NULL,
              expires_at TEXT NOT NULL,
              stale_after TEXT NOT NULL,
              hit_count INTEGER NOT NULL DEFAULT 0,
              last_hit_at TEXT
            );

            CREATE TABLE IF NOT EXISTS provider_timings (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              scan_id TEXT,
              provider_id TEXT NOT NULL,
              stage TEXT NOT NULL,
              keyword TEXT,
              status TEXT NOT NULL,
              duration_ms INTEGER NOT NULL,
              error_code TEXT,
              raw_count INTEGER,
              normalized_count INTEGER,
              cache_state TEXT,
              created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS provider_runs (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              scan_id TEXT,
              provider_id TEXT NOT NULL,
              external_run_id TEXT,
              status TEXT NOT NULL,
              request_json TEXT,
              result_json TEXT,
              created_at TEXT NOT NULL,
              updated_at TEXT NOT NULL,
              completed_at TEXT,
              error_code TEXT,
              error_message TEXT
            );

            CREATE TABLE IF NOT EXISTS verification_routing_decisions (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              scan_id TEXT,
              operation_id TEXT,
              stage TEXT NOT NULL,
              action TEXT NOT NULL,
              budget_class TEXT NOT NULL,
              reason_codes_json TEXT NOT NULL DEFAULT '[]',
              requested_verifiers_json TEXT NOT NULL DEFAULT '[]',
              context_json TEXT,
              created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS ai_invocation_traces (
              call_id TEXT PRIMARY KEY,
              scan_id TEXT,
              operation_id TEXT,
              task_type TEXT NOT NULL,
              provider TEXT NOT NULL,
              effective_provider TEXT,
              model TEXT,
              prompt_id TEXT NOT NULL,
              prompt_version TEXT NOT NULL,
              schema_version TEXT NOT NULL,
              routing_decision_id INTEGER,
              routing_reason_codes_json TEXT NOT NULL DEFAULT '[]',
              started_at TEXT NOT NULL,
              completed_at TEXT,
              latency_ms INTEGER,
              input_tokens INTEGER,
              output_tokens INTEGER,
              reasoning_tokens INTEGER,
              total_tokens INTEGER,
              estimated_cost_usd TEXT,
              usage_status TEXT NOT NULL DEFAULT 'unavailable',
              status TEXT NOT NULL,
              fallback_used INTEGER NOT NULL DEFAULT 0,
              output_parse_status TEXT,
              decision_changed INTEGER NOT NULL DEFAULT 0,
              valuation_recalculated INTEGER NOT NULL DEFAULT 0,
              error_code TEXT,
              error_message TEXT,
              metadata_json TEXT,
              FOREIGN KEY(routing_decision_id)
                REFERENCES verification_routing_decisions(id)
            );

            CREATE TABLE IF NOT EXISTS ai_prompt_versions (
              prompt_id TEXT NOT NULL,
              prompt_version TEXT NOT NULL,
              schema_version TEXT NOT NULL,
              task_type TEXT NOT NULL,
              provider TEXT NOT NULL,
              model TEXT NOT NULL DEFAULT '',
              max_output_tokens INTEGER,
              timeout_seconds REAL,
              prompt_sha256 TEXT,
              created_at TEXT NOT NULL,
              notes TEXT,
              PRIMARY KEY (
                prompt_id,
                prompt_version,
                schema_version,
                provider,
                model
              )
            );

            CREATE TABLE IF NOT EXISTS ai_model_pricing (
              provider TEXT NOT NULL,
              model TEXT NOT NULL,
              pricing_version TEXT NOT NULL,
              input_token_price_per_million_usd TEXT,
              output_token_price_per_million_usd TEXT,
              reasoning_token_price_per_million_usd TEXT,
              currency TEXT NOT NULL DEFAULT 'USD',
              effective_at TEXT NOT NULL,
              source_url TEXT,
              created_at TEXT NOT NULL,
              PRIMARY KEY (provider, model, pricing_version)
            );

            CREATE TABLE IF NOT EXISTS background_operations (
              operation_id TEXT PRIMARY KEY,
              scan_id TEXT NOT NULL,
              operation_type TEXT NOT NULL,
              parent_sequence INTEGER NOT NULL,
              identity_version INTEGER,
              identity_version_key TEXT,
              pricing_query_fingerprint TEXT,
              status TEXT NOT NULL,
              started_at TEXT NOT NULL,
              updated_at TEXT NOT NULL,
              completed_at TEXT,
              attempt_count INTEGER NOT NULL DEFAULT 0,
              stale_rejection_reason TEXT,
              error_code TEXT,
              error_message TEXT,
              metadata_json TEXT
            );

            CREATE TABLE IF NOT EXISTS background_operation_events (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              operation_id TEXT NOT NULL,
              scan_id TEXT,
              event_type TEXT NOT NULL,
              sequence INTEGER,
              reason_code TEXT,
              created_at TEXT NOT NULL,
              metadata_json TEXT,
              FOREIGN KEY(operation_id)
                REFERENCES background_operations(operation_id)
            );

            CREATE TABLE IF NOT EXISTS ai_eval_runs (
              run_id TEXT PRIMARY KEY,
              dataset_id TEXT NOT NULL,
              dataset_version TEXT NOT NULL,
              manifest_sha256 TEXT NOT NULL,
              label_version TEXT NOT NULL,
              metric_version TEXT NOT NULL,
              modes_json TEXT NOT NULL,
              provider_versions_json TEXT,
              started_at TEXT NOT NULL,
              completed_at TEXT,
              status TEXT NOT NULL,
              report_json_path TEXT,
              report_md_path TEXT,
              summary_json TEXT
            );

            CREATE TABLE IF NOT EXISTS ai_eval_case_results (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              run_id TEXT NOT NULL,
              case_id TEXT NOT NULL,
              mode TEXT NOT NULL,
              identity_correct INTEGER,
              critical_token_recall REAL,
              evidence_precision REAL,
              evidence_recall REAL,
              evidence_f1 REAL,
              valuation_contaminated INTEGER,
              latency_ms INTEGER,
              estimated_cost_usd TEXT,
              fallback_used INTEGER,
              result_json TEXT NOT NULL,
              FOREIGN KEY(run_id) REFERENCES ai_eval_runs(run_id),
              UNIQUE(run_id, case_id, mode)
            );

            CREATE INDEX IF NOT EXISTS idx_comp_cache_lookup
              ON comp_cache(provider_id, evidence_kind, keyword);
            CREATE INDEX IF NOT EXISTS idx_provider_timings_provider_created
              ON provider_timings(provider_id, created_at);
            CREATE INDEX IF NOT EXISTS idx_provider_runs_external_run
              ON provider_runs(provider_id, external_run_id);
            CREATE INDEX IF NOT EXISTS idx_verification_routing_scan_created
              ON verification_routing_decisions(scan_id, created_at);
            CREATE INDEX IF NOT EXISTS idx_ai_invocation_scan_started
              ON ai_invocation_traces(scan_id, started_at);
            CREATE INDEX IF NOT EXISTS idx_ai_invocation_task_status
              ON ai_invocation_traces(task_type, status);
            CREATE INDEX IF NOT EXISTS idx_background_operations_scan_status
              ON background_operations(scan_id, status);
            CREATE INDEX IF NOT EXISTS idx_background_operations_fingerprint
              ON background_operations(
                scan_id,
                pricing_query_fingerprint,
                identity_version
              );
            CREATE INDEX IF NOT EXISTS idx_background_operation_events_operation
              ON background_operation_events(operation_id, created_at);
            CREATE INDEX IF NOT EXISTS idx_ai_eval_runs_dataset
              ON ai_eval_runs(dataset_id, dataset_version, started_at);
            CREATE INDEX IF NOT EXISTS idx_ai_eval_case_results_run_mode
              ON ai_eval_case_results(run_id, mode);
            """
        )
        self._add_column_if_missing(
            connection,
            table_name="scan_jobs",
            column_name="request_json",
            column_definition="request_json TEXT",
        )
        self._add_column_if_missing(
            connection,
            table_name="background_operations",
            column_name="identity_version_key",
            column_definition="identity_version_key TEXT",
        )
        self._ensure_provider_runs_unique_index(connection)
        connection.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
        connection.commit()

    def _add_column_if_missing(
        self,
        connection: sqlite3.Connection,
        *,
        table_name: str,
        column_name: str,
        column_definition: str,
    ) -> None:
        columns = {
            row["name"]
            for row in connection.execute(f"PRAGMA table_info({table_name})")
        }
        if column_name not in columns:
            connection.execute(
                f"ALTER TABLE {table_name} ADD COLUMN {column_definition}"
            )

    def _ensure_provider_runs_unique_index(self, connection: sqlite3.Connection) -> None:
        connection.execute("DROP INDEX IF EXISTS idx_provider_runs_external_run")
        connection.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_provider_runs_external_run
              ON provider_runs(provider_id, external_run_id)
            """
        )
