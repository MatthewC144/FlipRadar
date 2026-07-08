from __future__ import annotations

import os
import sqlite3
from pathlib import Path


DEFAULT_AGENT_DB_PATH = Path("~/.flipradar/agent.db")
SCHEMA_VERSION = 3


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

            CREATE INDEX IF NOT EXISTS idx_comp_cache_lookup
              ON comp_cache(provider_id, evidence_kind, keyword);
            CREATE INDEX IF NOT EXISTS idx_provider_timings_provider_created
              ON provider_timings(provider_id, created_at);
            CREATE INDEX IF NOT EXISTS idx_provider_runs_external_run
              ON provider_runs(provider_id, external_run_id);
            """
        )
        self._add_column_if_missing(
            connection,
            table_name="scan_jobs",
            column_name="request_json",
            column_definition="request_json TEXT",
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
