from __future__ import annotations

import argparse
import sqlite3
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from statistics import mean
from typing import Iterable

from flipradar_agent.storage import resolve_database_path


@dataclass(frozen=True)
class TimingRow:
    provider_id: str
    stage: str
    status: str
    duration_ms: int
    keyword: str | None
    error_code: str | None
    raw_count: int | None
    normalized_count: int | None
    cache_state: str | None


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Analyze FlipRadar SQLite provider timing diagnostics."
    )
    parser.add_argument(
        "--db",
        default=None,
        help="SQLite database path. Defaults to FLIPRADAR_AGENT_DB_PATH or ~/.flipradar/agent.db.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Number of slow keywords/providers to display.",
    )
    args = parser.parse_args()

    db_path = resolve_database_path(args.db)
    print(render_timing_report(db_path, limit=args.limit))


def render_timing_report(db_path: str | Path, *, limit: int = 10) -> str:
    path = Path(db_path).expanduser()
    rows = read_timing_rows(path)
    lines = [
        "# FlipRadar Provider Timing Report",
        "",
        f"Database: {path}",
        f"Rows: {len(rows)}",
    ]
    if not rows:
        lines.extend(["", "No provider timing rows found."])
        return "\n".join(lines)

    lines.extend(
        [
            "",
            "## Provider latency",
            *_provider_latency_lines(rows),
            "",
            "## Cache hit rate",
            *_cache_hit_lines(rows),
            "",
            "## Error counts",
            *_error_count_lines(rows),
            "",
            "## Slowest keywords",
            *_slow_keyword_lines(rows, limit=limit),
            "",
            "## Evidence counts",
            *_evidence_count_lines(rows),
        ]
    )
    return "\n".join(lines)


def read_timing_rows(db_path: Path) -> list[TimingRow]:
    if not db_path.exists():
        return []
    with sqlite3.connect(db_path) as connection:
        connection.row_factory = sqlite3.Row
        try:
            rows = connection.execute(
                """
                SELECT provider_id,
                       stage,
                       status,
                       duration_ms,
                       keyword,
                       error_code,
                       raw_count,
                       normalized_count,
                       cache_state
                FROM provider_timings
                ORDER BY id
                """
            ).fetchall()
        except sqlite3.Error:
            return []
    return [
        TimingRow(
            provider_id=row["provider_id"],
            stage=row["stage"],
            status=row["status"],
            duration_ms=int(row["duration_ms"]),
            keyword=row["keyword"],
            error_code=row["error_code"],
            raw_count=row["raw_count"],
            normalized_count=row["normalized_count"],
            cache_state=row["cache_state"],
        )
        for row in rows
    ]


def _provider_latency_lines(rows: list[TimingRow]) -> list[str]:
    grouped: dict[tuple[str, str], list[int]] = defaultdict(list)
    for row in rows:
        grouped[(row.provider_id, row.stage)].append(row.duration_ms)
    lines: list[str] = []
    for (provider_id, stage), durations in sorted(grouped.items()):
        lines.append(
            "- "
            f"{provider_id} / {stage}: "
            f"count={len(durations)}, "
            f"p50={_percentile(durations, 50)}ms, "
            f"p90={_percentile(durations, 90)}ms, "
            f"p95={_percentile(durations, 95)}ms, "
            f"max={max(durations)}ms"
        )
    return lines


def _cache_hit_lines(rows: list[TimingRow]) -> list[str]:
    cache_rows = [row for row in rows if row.cache_state]
    if not cache_rows:
        return ["- No cache-state timing rows found."]
    grouped: dict[tuple[str, str], list[TimingRow]] = defaultdict(list)
    for row in cache_rows:
        grouped[(row.provider_id, row.stage)].append(row)
    lines: list[str] = []
    for (provider_id, stage), group in sorted(grouped.items()):
        counts = Counter(row.cache_state for row in group)
        usable_hits = counts["fresh_hit"] + counts["stale_hit"]
        fresh_hits = counts["fresh_hit"]
        stale_hits = counts["stale_hit"]
        hit_rate = usable_hits / len(group)
        state_text = ", ".join(
            f"{state}={count}" for state, count in sorted(counts.items())
        )
        lines.append(
            "- "
            f"{provider_id} / {stage}: "
            f"usable_hit_rate={hit_rate:.1%} "
            f"({usable_hits}/{len(group)}; fresh={fresh_hits}, stale={stale_hits}), "
            f"{state_text}"
        )
    return lines


def _error_count_lines(rows: list[TimingRow]) -> list[str]:
    errors = [
        (row.provider_id, row.stage, row.error_code or "unknown")
        for row in rows
        if row.status == "error" or row.error_code
    ]
    if not errors:
        return ["- No provider errors recorded."]
    counts = Counter(errors)
    return [
        f"- {provider_id} / {stage} / {error_code}: {count}"
        for (provider_id, stage, error_code), count in sorted(counts.items())
    ]


def _slow_keyword_lines(rows: list[TimingRow], *, limit: int) -> list[str]:
    grouped: dict[tuple[str, str, str], list[int]] = defaultdict(list)
    for row in rows:
        if row.keyword:
            grouped[(row.provider_id, row.stage, row.keyword)].append(row.duration_ms)
    if not grouped:
        return ["- No keyword timing rows found."]
    ranked = sorted(
        grouped.items(),
        key=lambda item: (max(item[1]), mean(item[1]), item[0]),
        reverse=True,
    )
    lines: list[str] = []
    for (provider_id, stage, keyword), durations in ranked[: max(1, limit)]:
        lines.append(
            "- "
            f"{provider_id} / {stage} / {keyword}: "
            f"count={len(durations)}, "
            f"avg={mean(durations):.1f}ms, "
            f"max={max(durations)}ms"
        )
    return lines


def _evidence_count_lines(rows: list[TimingRow]) -> list[str]:
    grouped: dict[tuple[str, str], list[int]] = defaultdict(list)
    for row in rows:
        if row.normalized_count is not None:
            grouped[(row.provider_id, row.stage)].append(row.normalized_count)
    if not grouped:
        return ["- No normalized evidence/candidate counts recorded."]
    lines: list[str] = []
    for (provider_id, stage), counts in sorted(grouped.items()):
        lines.append(
            "- "
            f"{provider_id} / {stage}: "
            f"avg_normalized_count={mean(counts):.1f}, "
            f"max_normalized_count={max(counts)}"
        )
    return lines


def _percentile(values: Iterable[int], percentile: int) -> int:
    ordered = sorted(values)
    if not ordered:
        return 0
    if len(ordered) == 1:
        return ordered[0]
    index = round((percentile / 100) * (len(ordered) - 1))
    return ordered[index]


if __name__ == "__main__":
    main()
