from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path
from typing import Any

from flipradar_contracts import Candidate

from .identity import DeterministicIdentityNormalizer
from .real_noisy_scan_dataset import validate_dataset
from .workflow.identity_selection import select_identity_for_pricing


DEFAULT_OUTPUT_DIR = Path("docs/evidence/ai-evals/real-noisy-scan-comparison")
REPLAY_SCHEMA_VERSION = "candidate-selection-replay-v1"
REPLAY_IMPLEMENTATION_VERSION = "deterministic-candidate-gate-replay-v1"
_PRICING_SEARCH_READY_MAX_EXTRA_TOKEN_RATE = 0.5


def replay_candidate_selection(
    *,
    manifest_path: Path,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
) -> dict[str, Any]:
    dataset_report = validate_dataset(manifest_path)
    manifest = _load_json(manifest_path)
    dataset_root = manifest_path.parent
    cases = [
        _load_json(_case_path_from_manifest_entry(dataset_root, entry))
        for entry in manifest["cases"]
    ]
    evaluated_cases = [
        case
        for case in cases
        if case.get("review_status") != "excluded"
        and case.get("label_confidence") in {"confirmed", "probable"}
        and case.get("identity", {}).get("expected_pricing_keyword")
        and case.get("recognition", {}).get("raw_candidates")
    ]
    case_results = [_case_replay_result(case) for case in evaluated_cases]
    summary = _summary(
        dataset_report=dataset_report,
        evaluated_case_count=len(evaluated_cases),
        case_results=case_results,
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "candidate-selection-replay.json"
    markdown_path = output_dir / "candidate-selection-replay.md"
    csv_path = output_dir / "candidate-selection-replay.csv"
    json_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    markdown_path.write_text(_markdown_report(summary), encoding="utf-8")
    _write_csv(csv_path, case_results)
    return {
        **summary,
        "json_path": str(json_path),
        "markdown_path": str(markdown_path),
        "csv_path": str(csv_path),
    }


def _case_replay_result(case: dict[str, Any]) -> dict[str, Any]:
    recognition = case.get("recognition") or {}
    identity = case.get("identity") or {}
    expected_keyword = identity["expected_pricing_keyword"]
    expected_candidate = recognition.get("expected_candidate") or ""
    previous_snapshot = _deterministic_snapshot(case)
    previous_candidate = previous_snapshot.get("selected_candidate_name") or ""
    previous_keyword = previous_snapshot.get("selected_pricing_keyword") or ""
    candidates = [_candidate_from_raw(row) for row in recognition.get("raw_candidates") or []]
    selection = select_identity_for_pricing(
        candidates=candidates,
        identity_normalizer=DeterministicIdentityNormalizer(),
        recognition_mode="live",
    )
    selected_candidate = selection.candidates[0].display_name
    selected_keyword = selection.pricing_query_plan.primary_query
    expected_tokens = _tokens(expected_keyword)
    previous_tokens = _tokens(previous_keyword)
    selected_tokens = _tokens(selected_keyword)
    previous_recall = _safe_ratio(len(expected_tokens & previous_tokens), len(expected_tokens))
    selected_recall = _safe_ratio(len(expected_tokens & selected_tokens), len(expected_tokens))
    previous_missing_tokens = sorted(expected_tokens - previous_tokens)
    replayed_missing_tokens = sorted(expected_tokens - selected_tokens)
    previous_extra_tokens = sorted(previous_tokens - expected_tokens)
    replayed_extra_tokens = sorted(selected_tokens - expected_tokens)
    previous_extra_token_rate = _safe_ratio(len(previous_extra_tokens), len(previous_tokens))
    replayed_extra_token_rate = _safe_ratio(len(replayed_extra_tokens), len(selected_tokens))
    return {
        "case_id": case["case_id"],
        "failure_categories": list(case.get("failure_categories") or []),
        "expected_candidate": expected_candidate,
        "expected_pricing_keyword": expected_keyword,
        "previous_selected_candidate_name": previous_candidate or None,
        "previous_selected_pricing_keyword": previous_keyword or None,
        "replayed_selected_index": selection.selected_index,
        "replayed_selected_candidate_name": selected_candidate,
        "replayed_selected_pricing_keyword": selected_keyword,
        "selection_changed": (
            _normalized(selected_candidate) != _normalized(previous_candidate)
            or _normalized(selected_keyword) != _normalized(previous_keyword)
        ),
        "top_candidate_blocked": selection.selected_index > 0,
        "warnings": selection.warnings,
        "previous_exact_keyword_match": _normalized(previous_keyword)
        == _normalized(expected_keyword),
        "replayed_exact_keyword_match": _normalized(selected_keyword)
        == _normalized(expected_keyword),
        "previous_candidate_exact_match": _normalized(previous_candidate)
        == _normalized(expected_candidate),
        "replayed_candidate_exact_match": _normalized(selected_candidate)
        == _normalized(expected_candidate),
        "previous_critical_token_recall": previous_recall,
        "replayed_critical_token_recall": selected_recall,
        "token_recall_delta": selected_recall - previous_recall,
        "previous_missing_tokens": previous_missing_tokens,
        "replayed_missing_tokens": replayed_missing_tokens,
        "previous_extra_tokens": previous_extra_tokens,
        "replayed_extra_tokens": replayed_extra_tokens,
        "previous_extra_token_rate": previous_extra_token_rate,
        "replayed_extra_token_rate": replayed_extra_token_rate,
        "previous_pricing_search_ready": _pricing_search_ready(
            missing_tokens=previous_missing_tokens,
            extra_token_rate=previous_extra_token_rate,
        ),
        "replayed_pricing_search_ready": _pricing_search_ready(
            missing_tokens=replayed_missing_tokens,
            extra_token_rate=replayed_extra_token_rate,
        ),
    }


def _summary(
    *,
    dataset_report: dict[str, Any],
    evaluated_case_count: int,
    case_results: list[dict[str, Any]],
) -> dict[str, Any]:
    changed = [row for row in case_results if row["selection_changed"]]
    improved = [
        row
        for row in case_results
        if row["token_recall_delta"] > 0
        or (
            not row["previous_exact_keyword_match"]
            and row["replayed_exact_keyword_match"]
        )
        or (
            not row["previous_candidate_exact_match"]
            and row["replayed_candidate_exact_match"]
        )
        or (
            not row["previous_pricing_search_ready"]
            and row["replayed_pricing_search_ready"]
        )
    ]
    regressed = [
        row
        for row in case_results
        if row["token_recall_delta"] < 0
        or (
            row["previous_pricing_search_ready"]
            and not row["replayed_pricing_search_ready"]
        )
        or (
            row["previous_exact_keyword_match"]
            and not row["replayed_exact_keyword_match"]
            and not row["replayed_pricing_search_ready"]
        )
        or (
            row["previous_candidate_exact_match"]
            and not row["replayed_candidate_exact_match"]
            and not row["replayed_pricing_search_ready"]
        )
    ]
    return {
        "schema_version": REPLAY_SCHEMA_VERSION,
        "implementation_version": REPLAY_IMPLEMENTATION_VERSION,
        "dataset_id": dataset_report["dataset_id"],
        "dataset_version": dataset_report["dataset_version"],
        "manifest_sha256": dataset_report["manifest_sha256"],
        "evaluated_case_count": evaluated_case_count,
        "selection_changed_count": len(changed),
        "top_candidate_blocked_count": sum(
            1 for row in case_results if row["top_candidate_blocked"]
        ),
        "improved_count": len(improved),
        "regressed_count": len(regressed),
        "average_previous_critical_token_recall": _mean(
            row["previous_critical_token_recall"] for row in case_results
        ),
        "average_replayed_critical_token_recall": _mean(
            row["replayed_critical_token_recall"] for row in case_results
        ),
        "previous_exact_keyword_accuracy": _mean(
            1.0 if row["previous_exact_keyword_match"] else 0.0
            for row in case_results
        ),
        "replayed_exact_keyword_accuracy": _mean(
            1.0 if row["replayed_exact_keyword_match"] else 0.0
            for row in case_results
        ),
        "previous_pricing_search_ready_rate": _mean(
            1.0 if row["previous_pricing_search_ready"] else 0.0
            for row in case_results
        ),
        "replayed_pricing_search_ready_rate": _mean(
            1.0 if row["replayed_pricing_search_ready"] else 0.0
            for row in case_results
        ),
        "top_improvements": sorted(
            improved,
            key=lambda row: (-float(row["token_recall_delta"]), row["case_id"]),
        )[:20],
        "regression_risks": sorted(
            regressed,
            key=lambda row: (float(row["token_recall_delta"]), row["case_id"]),
        )[:20],
        "case_results": case_results,
    }


def _markdown_report(summary: dict[str, Any]) -> str:
    lines = [
        "# Candidate Selection Replay",
        "",
        f"- Dataset: `{summary['dataset_id']}` / `{summary['dataset_version']}`",
        f"- Manifest SHA-256: `{summary['manifest_sha256']}`",
        f"- Evaluated cases: {summary['evaluated_case_count']}",
        f"- Selection changed: {summary['selection_changed_count']}",
        f"- Top candidate blocked: {summary['top_candidate_blocked_count']}",
        f"- Improved: {summary['improved_count']}",
        f"- Regression risks: {summary['regressed_count']}",
        f"- Previous exact keyword accuracy: {_pct(summary['previous_exact_keyword_accuracy'])}",
        f"- Replayed exact keyword accuracy: {_pct(summary['replayed_exact_keyword_accuracy'])}",
        f"- Previous pricing-search-ready rate: {_pct(summary['previous_pricing_search_ready_rate'])}",
        f"- Replayed pricing-search-ready rate: {_pct(summary['replayed_pricing_search_ready_rate'])}",
        f"- Previous avg token recall: {_pct(summary['average_previous_critical_token_recall'])}",
        f"- Replayed avg token recall: {_pct(summary['average_replayed_critical_token_recall'])}",
        "",
        "This is an offline replay of the current deterministic identity-selection logic over stored sanitized Lens candidates. It does not call Serper, OpenAI, Apify, or eBay.",
        "",
        "## Top improvements",
        "",
        "| Case | Expected keyword | Previous keyword | Replayed keyword | Δ recall | Warnings |",
        "|---|---|---|---|---:|---|",
    ]
    for row in summary["top_improvements"]:
        lines.append(
            "| "
            f"`{row['case_id']}` | "
            f"{_md(row['expected_pricing_keyword'])} | "
            f"{_md(row.get('previous_selected_pricing_keyword'))} | "
            f"{_md(row.get('replayed_selected_pricing_keyword'))} | "
            f"{row['token_recall_delta']:+.2f} | "
            f"{_md('; '.join(row.get('warnings') or []))} |"
        )
    lines.extend(
        [
            "",
            "## Regression risks",
            "",
            "| Case | Expected keyword | Previous keyword | Replayed keyword | Δ recall | Warnings |",
            "|---|---|---|---|---:|---|",
        ]
    )
    for row in summary["regression_risks"]:
        lines.append(
            "| "
            f"`{row['case_id']}` | "
            f"{_md(row['expected_pricing_keyword'])} | "
            f"{_md(row.get('previous_selected_pricing_keyword'))} | "
            f"{_md(row.get('replayed_selected_pricing_keyword'))} | "
            f"{row['token_recall_delta']:+.2f} | "
            f"{_md('; '.join(row.get('warnings') or []))} |"
        )
    lines.extend(
        [
            "",
            "## Changed selections",
            "",
            "| Case | Previous candidate | Replayed candidate | Previous keyword | Replayed keyword |",
            "|---|---|---|---|---|",
        ]
    )
    for row in [row for row in summary["case_results"] if row["selection_changed"]][:50]:
        lines.append(
            "| "
            f"`{row['case_id']}` | "
            f"{_md(row.get('previous_selected_candidate_name'))} | "
            f"{_md(row.get('replayed_selected_candidate_name'))} | "
            f"{_md(row.get('previous_selected_pricing_keyword'))} | "
            f"{_md(row.get('replayed_selected_pricing_keyword'))} |"
        )
    return "\n".join(lines).rstrip() + "\n"


def _write_csv(csv_path: Path, rows: list[dict[str, Any]]) -> None:
    fieldnames = [
        "case_id",
        "selection_changed",
        "top_candidate_blocked",
        "token_recall_delta",
        "expected_pricing_keyword",
        "previous_selected_pricing_keyword",
        "replayed_selected_pricing_keyword",
        "previous_selected_candidate_name",
        "replayed_selected_candidate_name",
        "warnings",
        "failure_categories",
        "previous_missing_tokens",
        "replayed_missing_tokens",
        "previous_extra_tokens",
        "replayed_extra_tokens",
        "previous_extra_token_rate",
        "replayed_extra_token_rate",
        "previous_pricing_search_ready",
        "replayed_pricing_search_ready",
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            normalized = dict(row)
            normalized["warnings"] = "; ".join(row.get("warnings") or [])
            normalized["failure_categories"] = ", ".join(row.get("failure_categories") or [])
            normalized["previous_missing_tokens"] = ", ".join(
                row.get("previous_missing_tokens") or []
            )
            normalized["replayed_missing_tokens"] = ", ".join(
                row.get("replayed_missing_tokens") or []
            )
            normalized["previous_extra_tokens"] = ", ".join(
                row.get("previous_extra_tokens") or []
            )
            normalized["replayed_extra_tokens"] = ", ".join(
                row.get("replayed_extra_tokens") or []
            )
            writer.writerow({key: normalized.get(key, "") for key in fieldnames})


def _candidate_from_raw(raw: dict[str, Any]) -> Candidate:
    return Candidate(
        item_id=str(raw.get("candidate_id") or raw.get("item_id") or raw.get("rank") or ""),
        display_name=str(raw.get("display_name") or ""),
        condition="carded",
        confidence=float(raw.get("confidence") or 0.0),
    )


def _deterministic_snapshot(case: dict[str, Any]) -> dict[str, Any]:
    for snapshot in case.get("variant_snapshots") or []:
        if (snapshot.get("variant_id") or snapshot.get("mode")) == "deterministic":
            return snapshot
    return {}


def _tokens(value: str | None) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", (value or "").lower()))


def _normalized(value: str | None) -> str:
    return " ".join(sorted(_tokens(value)))


def _safe_ratio(numerator: int, denominator: int) -> float:
    return numerator / denominator if denominator else 0.0


def _pricing_search_ready(
    *,
    missing_tokens: list[str],
    extra_token_rate: float,
) -> bool:
    return (
        not missing_tokens
        and extra_token_rate <= _PRICING_SEARCH_READY_MAX_EXTRA_TOKEN_RATE
    )


def _mean(values: Any) -> float:
    rows = list(values)
    return sum(float(value or 0) for value in rows) / len(rows) if rows else 0.0


def _pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def _md(value: Any) -> str:
    return str(value or "").replace("|", "\\|").replace("\n", " ")


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _case_path_from_manifest_entry(dataset_root: Path, entry: Any) -> Path:
    if isinstance(entry, str):
        return dataset_root / entry
    if isinstance(entry, dict) and isinstance(entry.get("path"), str):
        return dataset_root / entry["path"]
    raise ValueError("manifest case entry must be a path string or object with path")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Replay current deterministic candidate selection over stored real noisy scan candidates."
    )
    parser.add_argument(
        "manifest",
        nargs="?",
        type=Path,
        default=Path("services/agent/tests/fixtures/real-noisy-scans/manifest.json"),
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
    )
    args = parser.parse_args()
    report = replay_candidate_selection(
        manifest_path=args.manifest,
        output_dir=args.output_dir,
    )
    print(
        json.dumps(
            {
                "evaluated_case_count": report["evaluated_case_count"],
                "selection_changed_count": report["selection_changed_count"],
                "top_candidate_blocked_count": report["top_candidate_blocked_count"],
                "improved_count": report["improved_count"],
                "regressed_count": report["regressed_count"],
                "previous_exact_keyword_accuracy": report[
                    "previous_exact_keyword_accuracy"
                ],
                "replayed_exact_keyword_accuracy": report[
                    "replayed_exact_keyword_accuracy"
                ],
                "previous_pricing_search_ready_rate": report[
                    "previous_pricing_search_ready_rate"
                ],
                "replayed_pricing_search_ready_rate": report[
                    "replayed_pricing_search_ready_rate"
                ],
                "json_path": report["json_path"],
                "markdown_path": report["markdown_path"],
                "csv_path": report["csv_path"],
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
