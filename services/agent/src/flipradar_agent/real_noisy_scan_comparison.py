from __future__ import annotations

import argparse
import csv
import json
import re
from collections import defaultdict
from pathlib import Path
from statistics import median
from typing import Any

from .real_noisy_scan_dataset import validate_dataset


DEFAULT_OUTPUT_DIR = Path("docs/evidence/ai-evals/real-noisy-scan-comparison")
METRIC_IMPLEMENTATION_VERSION = "identity-comparison-v2"
_PRICING_SEARCH_READY_MAX_EXTRA_TOKEN_RATE = 0.5
VARIANT_ORDER = (
    "deterministic",
    "identity_ai",
    "identity_conditional_evidence_ai",
    "full_multimodal_verifier",
)
CONDITIONAL_ROUTING_POLICIES = {
    "deterministic_only": ("deterministic",),
    "deterministic_then_identity_ai": ("deterministic", "identity_ai"),
    "deterministic_then_identity_ai_then_full_multimodal": (
        "deterministic",
        "identity_ai",
        "full_multimodal_verifier",
    ),
}


def evaluate_real_noisy_scan_variants(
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
    ]
    details = [_case_result(case) for case in evaluated_cases]
    variant_metrics = {
        variant: _variant_summary(details, variant)
        for variant in VARIANT_ORDER
    }
    review_buckets = _review_buckets(details)
    failure_category_triage = _failure_category_triage(details)
    conditional_routing_metrics = _conditional_routing_metrics(details)
    summary = {
        "schema_version": "real-noisy-scan-comparison-v1",
        "metric_implementation_version": METRIC_IMPLEMENTATION_VERSION,
        "dataset_id": dataset_report["dataset_id"],
        "dataset_version": dataset_report["dataset_version"],
        "label_version": dataset_report["label_version"],
        "manifest_sha256": dataset_report["manifest_sha256"],
        "case_count": dataset_report["case_count"],
        "included_case_count": dataset_report.get("included_case_count"),
        "excluded_case_count": dataset_report.get("excluded_case_count", 0),
        "evaluated_identity_case_count": len(evaluated_cases),
        "pending_evidence_labeling": True,
        "evidence_metrics_status": "pending_human_evidence_labels",
        "variant_metrics": variant_metrics,
        "conditional_routing_metrics": conditional_routing_metrics,
        "failure_category_triage": failure_category_triage,
        "review_buckets": review_buckets,
        "case_results": details,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "comparison-report.json"
    markdown_path = output_dir / "comparison-report.md"
    review_csv_path = output_dir / "review-buckets.csv"
    triage_csv_path = output_dir / "failure-category-triage.csv"
    json_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    markdown_path.write_text(_markdown_report(summary), encoding="utf-8")
    _write_review_buckets_csv(review_csv_path, review_buckets)
    _write_failure_category_triage_csv(triage_csv_path, failure_category_triage)
    return {
        **summary,
        "json_path": str(json_path),
        "markdown_path": str(markdown_path),
        "review_csv_path": str(review_csv_path),
        "triage_csv_path": str(triage_csv_path),
    }


def _case_result(case: dict[str, Any]) -> dict[str, Any]:
    identity = case["identity"]
    expected_pricing_keyword = identity["expected_pricing_keyword"]
    expected_candidate = case["recognition"].get("expected_candidate") or ""
    expected_variant = identity.get("expected_variant") or ""
    expected_casting = identity.get("expected_casting") or ""
    expected_tokens = _tokens(expected_pricing_keyword)
    casting_tokens = _tokens(expected_casting)
    snapshots = _snapshots_by_variant(case)
    baseline = snapshots.get("deterministic", {})
    baseline_candidate = baseline.get("selected_candidate_name")
    baseline_keyword = baseline.get("selected_pricing_keyword")
    variant_results = {}
    for variant in VARIANT_ORDER:
        snapshot = snapshots.get(variant, {})
        selected_candidate = snapshot.get("selected_candidate_name") or ""
        selected_keyword = snapshot.get("selected_pricing_keyword") or ""
        prediction_text = f"{selected_candidate} {selected_keyword}"
        predicted_tokens = _tokens(selected_keyword)
        prediction_tokens = _tokens(prediction_text)
        recalled = expected_tokens & predicted_tokens
        query_missing_tokens = sorted(expected_tokens - predicted_tokens)
        query_extra_tokens = sorted(predicted_tokens - expected_tokens)
        query_extra_token_rate = _safe_ratio(
            len(query_extra_tokens),
            len(predicted_tokens),
        )
        extra = predicted_tokens - expected_tokens
        variant_results[variant] = {
            "status": snapshot.get("status"),
            "selected_candidate_name": selected_candidate or None,
            "selected_pricing_keyword": selected_keyword or None,
            "exact_keyword_match": _normalized(selected_keyword)
            == _normalized(expected_pricing_keyword),
            "candidate_exact_match": _normalized(selected_candidate)
            == _normalized(expected_candidate),
            "casting_hit": bool(casting_tokens)
            and casting_tokens.issubset(prediction_tokens),
            "critical_token_recall": _safe_ratio(len(recalled), len(expected_tokens)),
            "recalled_tokens": sorted(recalled),
            "missing_tokens": sorted(expected_tokens - predicted_tokens),
            "extra_token_rate": _safe_ratio(len(extra), len(predicted_tokens)),
            "extra_tokens": sorted(extra),
            "query_missing_tokens": query_missing_tokens,
            "query_extra_tokens": query_extra_tokens,
            "query_extra_token_rate": query_extra_token_rate,
            "pricing_search_ready": _pricing_search_ready(
                missing_tokens=query_missing_tokens,
                extra_token_rate=query_extra_token_rate,
            ),
            "latency_ms": sum(
                duration
                for duration in (snapshot.get("timings_ms") or {}).values()
                if isinstance(duration, int)
            ),
            "decision_changed_from_deterministic": (
                variant != "deterministic"
                and (
                    selected_candidate != (baseline_candidate or "")
                    or selected_keyword != (baseline_keyword or "")
                )
            ),
        }
    return {
        "case_id": case["case_id"],
        "label_confidence": case["label_confidence"],
        "expected_candidate": expected_candidate,
        "expected_pricing_keyword": expected_pricing_keyword,
        "expected_brand": identity.get("expected_brand"),
        "expected_casting": expected_casting or None,
        "expected_series": identity.get("expected_series"),
        "expected_variant": expected_variant or None,
        "expected_tokens": sorted(expected_tokens),
        "active_evidence_count": len(case.get("evidence", {}).get("active", [])),
        "sold_evidence_count": len(case.get("evidence", {}).get("sold", [])),
        "failure_categories": list(case.get("failure_categories", [])),
        "variant_results": variant_results,
    }


def _variant_summary(details: list[dict[str, Any]], variant: str) -> dict[str, Any]:
    rows = [detail["variant_results"][variant] for detail in details]
    count = len(rows)
    latencies = [row["latency_ms"] for row in rows]
    return {
        "case_count": count,
        "exact_keyword_accuracy": _mean_bool(rows, "exact_keyword_match"),
        "candidate_exact_accuracy": _mean_bool(rows, "candidate_exact_match"),
        "casting_hit_rate": _mean_bool(rows, "casting_hit"),
        "average_critical_token_recall": _mean_float(rows, "critical_token_recall"),
        "average_extra_token_rate": _mean_float(rows, "extra_token_rate"),
        "pricing_search_ready_rate": _mean_bool(rows, "pricing_search_ready"),
        "average_query_extra_token_rate": _mean_float(rows, "query_extra_token_rate"),
        "decision_change_rate": _mean_bool(rows, "decision_changed_from_deterministic"),
        "p50_latency_ms": int(median(latencies)) if latencies else 0,
        "p95_latency_ms": _percentile(latencies, 0.95),
        "average_latency_ms": int(sum(latencies) / len(latencies)) if latencies else 0,
        "failure_category_breakdown": _failure_category_breakdown(details, variant),
    }


def _conditional_routing_metrics(
    details: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    return {
        policy_name: _conditional_route_summary(details, route)
        for policy_name, route in CONDITIONAL_ROUTING_POLICIES.items()
    }


def _conditional_route_summary(
    details: list[dict[str, Any]],
    route: tuple[str, ...],
) -> dict[str, Any]:
    rows = [_conditional_route_case(detail, route) for detail in details]
    latencies = [row["accumulated_latency_ms"] for row in rows]
    variant_counts: dict[str, int] = {variant: 0 for variant in route}
    for row in rows:
        variant_counts[row["selected_variant"]] = (
            variant_counts.get(row["selected_variant"], 0) + 1
        )
    return {
        "case_count": len(rows),
        "route": list(route),
        "pricing_search_ready_rate": _mean_bool(rows, "pricing_search_ready"),
        "exact_keyword_accuracy": _mean_bool(rows, "exact_keyword_match"),
        "casting_hit_rate": _mean_bool(rows, "casting_hit"),
        "average_critical_token_recall": _mean_float(rows, "critical_token_recall"),
        "average_query_extra_token_rate": _mean_float(rows, "query_extra_token_rate"),
        "average_accumulated_latency_ms": int(sum(latencies) / len(latencies))
        if latencies
        else 0,
        "p50_accumulated_latency_ms": int(median(latencies)) if latencies else 0,
        "p95_accumulated_latency_ms": _percentile(latencies, 0.95),
        "selected_variant_counts": variant_counts,
    }


def _conditional_route_case(
    detail: dict[str, Any],
    route: tuple[str, ...],
) -> dict[str, Any]:
    accumulated_latency = 0
    selected_variant = route[-1]
    selected = detail["variant_results"][selected_variant]
    for variant in route:
        result = detail["variant_results"][variant]
        accumulated_latency += int(result.get("latency_ms") or 0)
        selected_variant = variant
        selected = result
        if result.get("pricing_search_ready"):
            break
    return {
        "case_id": detail["case_id"],
        "selected_variant": selected_variant,
        "accumulated_latency_ms": accumulated_latency,
        "pricing_search_ready": bool(selected.get("pricing_search_ready")),
        "exact_keyword_match": bool(selected.get("exact_keyword_match")),
        "casting_hit": bool(selected.get("casting_hit")),
        "critical_token_recall": float(selected.get("critical_token_recall") or 0.0),
        "query_extra_token_rate": float(selected.get("query_extra_token_rate") or 0.0),
    }


def _failure_category_breakdown(
    details: list[dict[str, Any]],
    variant: str,
) -> dict[str, Any]:
    breakdown: dict[str, dict[str, int]] = defaultdict(
        lambda: {
            "case_count": 0,
            "casting_hit_count": 0,
            "exact_keyword_match_count": 0,
            "pricing_search_ready_count": 0,
        }
    )
    for detail in details:
        categories = detail.get("failure_categories") or ["unclassified"]
        result = detail["variant_results"][variant]
        for category in categories:
            breakdown[category]["case_count"] += 1
            if result["casting_hit"]:
                breakdown[category]["casting_hit_count"] += 1
            if result["exact_keyword_match"]:
                breakdown[category]["exact_keyword_match_count"] += 1
            if result["pricing_search_ready"]:
                breakdown[category]["pricing_search_ready_count"] += 1
    return dict(sorted(breakdown.items()))


def _review_buckets(details: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    buckets: dict[str, list[dict[str, Any]]] = {
        "multimodal_improved_candidate_or_keyword": [],
        "multimodal_regression_risk": [],
        "identity_ai_improved_keyword": [],
        "identity_ai_noop": [],
        "deterministic_too_generic": [],
        "variant_tokens_missing": [],
        "high_latency_multimodal": [],
        "cases_without_pricing_evidence": [],
    }
    for detail in details:
        deterministic = detail["variant_results"]["deterministic"]
        identity_ai = detail["variant_results"]["identity_ai"]
        full = detail["variant_results"]["full_multimodal_verifier"]
        deterministic_recall = float(deterministic["critical_token_recall"])
        identity_recall = float(identity_ai["critical_token_recall"])
        full_recall = float(full["critical_token_recall"])
        if (
            (not deterministic["casting_hit"] and full["casting_hit"])
            or full_recall >= deterministic_recall + 0.2
            or (not deterministic["exact_keyword_match"] and full["exact_keyword_match"])
            or (
                not deterministic["pricing_search_ready"]
                and full["pricing_search_ready"]
            )
        ):
            buckets["multimodal_improved_candidate_or_keyword"].append(
                _bucket_row(
                    detail,
                    reason="Full multimodal improved casting hit, exact keyword, or token recall.",
                    variant="full_multimodal_verifier",
                )
            )
        if (
            (deterministic["casting_hit"] and not full["casting_hit"])
            or full_recall + 0.2 <= deterministic_recall
            or (
                deterministic["pricing_search_ready"]
                and not full["pricing_search_ready"]
            )
            or (
                deterministic["exact_keyword_match"]
                and not full["exact_keyword_match"]
                and not full["pricing_search_ready"]
            )
        ):
            buckets["multimodal_regression_risk"].append(
                _bucket_row(
                    detail,
                    reason="Full multimodal may have regressed vs deterministic.",
                    variant="full_multimodal_verifier",
                )
            )
        if identity_recall >= deterministic_recall + 0.2 or (
            not deterministic["exact_keyword_match"] and identity_ai["exact_keyword_match"]
        ) or (
            not deterministic["pricing_search_ready"]
            and identity_ai["pricing_search_ready"]
        ):
            buckets["identity_ai_improved_keyword"].append(
                _bucket_row(
                    detail,
                    reason="Identity AI improved exact keyword or critical-token recall.",
                    variant="identity_ai",
                )
            )
        if not identity_ai["decision_changed_from_deterministic"]:
            buckets["identity_ai_noop"].append(
                _bucket_row(
                    detail,
                    reason="Identity AI produced the same candidate/keyword as deterministic.",
                    variant="identity_ai",
                )
            )
        deterministic_keyword = deterministic.get("selected_pricing_keyword") or ""
        if (
            len(_tokens(deterministic_keyword)) <= 2
            or len(deterministic["query_missing_tokens"]) >= 3
        ):
            buckets["deterministic_too_generic"].append(
                _bucket_row(
                    detail,
                    reason="Deterministic keyword is very short or misses at least three expected tokens.",
                    variant="deterministic",
                )
            )
        variant_tokens = _tokens(detail.get("expected_variant") or "")
        if variant_tokens and not variant_tokens.issubset(_tokens(full.get("selected_pricing_keyword") or "")):
            buckets["variant_tokens_missing"].append(
                _bucket_row(
                    detail,
                    reason="Full multimodal keyword misses human-labeled variant tokens.",
                    variant="full_multimodal_verifier",
                )
            )
        if int(full["latency_ms"]) >= 8_000:
            buckets["high_latency_multimodal"].append(
                _bucket_row(
                    detail,
                    reason="Full multimodal latency is at or above 8 seconds.",
                    variant="full_multimodal_verifier",
                )
            )
        if not detail.get("active_evidence_count") and not detail.get("sold_evidence_count"):
            buckets["cases_without_pricing_evidence"].append(
                _bucket_row(
                    detail,
                    reason="Case has no active or sold evidence rows.",
                    variant="deterministic",
                )
            )
    return {
        bucket: sorted(rows, key=lambda row: (-int(row["priority_score"]), row["case_id"]))
        for bucket, rows in buckets.items()
    }


def _failure_category_triage(details: list[dict[str, Any]]) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for detail in details:
        categories = detail.get("failure_categories") or ["unclassified"]
        for category in categories:
            grouped[category].append(detail)

    triage: dict[str, Any] = {}
    for category, rows in grouped.items():
        variant_metrics = {
            variant: _category_variant_metric(rows, variant)
            for variant in VARIANT_ORDER
        }
        best_variant = max(
            VARIANT_ORDER,
            key=lambda variant: (
                variant_metrics[variant]["average_critical_token_recall"],
                variant_metrics[variant]["casting_hit_rate"],
                variant_metrics[variant]["exact_keyword_accuracy"],
            ),
        )
        triage[category] = {
            "case_count": len(rows),
            "best_variant_by_recall": best_variant,
            "recommended_next_action": _recommended_next_action(
                category,
                variant_metrics,
            ),
            "variant_metrics": variant_metrics,
            "top_cases": [
                _category_case_row(row, category=category)
                for row in sorted(
                    rows,
                    key=lambda detail: (
                        len(
                            detail["variant_results"]["full_multimodal_verifier"].get(
                                "missing_tokens"
                            )
                            or []
                        ),
                        -int(
                            detail["variant_results"][
                                "full_multimodal_verifier"
                            ].get("latency_ms")
                            or 0
                        ),
                    ),
                    reverse=True,
                )[:8]
            ],
        }
    return dict(
        sorted(
            triage.items(),
            key=lambda item: (-int(item[1]["case_count"]), item[0]),
        )
    )


def _category_variant_metric(
    rows: list[dict[str, Any]],
    variant: str,
) -> dict[str, Any]:
    results = [row["variant_results"][variant] for row in rows]
    return {
        "case_count": len(results),
        "exact_keyword_accuracy": _mean_bool(results, "exact_keyword_match"),
        "pricing_search_ready_rate": _mean_bool(results, "pricing_search_ready"),
        "casting_hit_rate": _mean_bool(results, "casting_hit"),
        "average_critical_token_recall": _mean_float(
            results,
            "critical_token_recall",
        ),
        "average_extra_token_rate": _mean_float(results, "extra_token_rate"),
        "p50_latency_ms": int(median([r["latency_ms"] for r in results]))
        if results
        else 0,
    }


def _recommended_next_action(
    category: str,
    variant_metrics: dict[str, dict[str, Any]],
) -> str:
    deterministic = variant_metrics["deterministic"]
    identity_ai = variant_metrics["identity_ai"]
    full = variant_metrics["full_multimodal_verifier"]
    identity_gain = (
        identity_ai["average_critical_token_recall"]
        - deterministic["average_critical_token_recall"]
    )
    multimodal_gain = (
        full["average_critical_token_recall"]
        - deterministic["average_critical_token_recall"]
    )
    if category in {
        "wrong_casting",
        "all_candidates_wrong",
        "top1_wrong_top3_correct",
        "casting_token_loss",
    }:
        if multimodal_gain >= 0.15:
            return (
                "Tune candidate/image verifier routing; multimodal shows usable "
                "recovery signal for this category."
            )
        return (
            "Prioritize recognition/candidate acquisition quality; downstream "
            "identity cleanup has limited signal when the right casting is absent."
        )
    if category in {
        "series_mismatch",
        "year_mismatch",
        "color_variant_mismatch",
        "mainline_premium_mismatch",
        "ambiguous_variant",
        "marketplace_wrapper_pollution",
        "custom_or_modified",
    }:
        if identity_gain >= 0.10:
            return (
                "Promote the Identity AI normalization pattern into deterministic "
                "query-anchor rules and prompt examples."
            )
        return (
            "Review identity/query-anchor rules; preserve high-signal year, "
            "series, color, premium/mainline, and custom tokens more deliberately."
        )
    if category in {"sold_zero_result", "active_sold_divergence", "high_price_outlier"}:
        return (
            "Inspect pricing provider query/evidence filters; identity may be "
            "usable but marketplace evidence retrieval or ranking is the limiter."
        )
    if category in {"provider_timeout"}:
        return "Treat as provider/runtime reliability work, not identity tuning."
    return "Review representative cases manually before changing runtime rules."


def _category_case_row(detail: dict[str, Any], *, category: str) -> dict[str, Any]:
    deterministic = detail["variant_results"]["deterministic"]
    identity_ai = detail["variant_results"]["identity_ai"]
    full = detail["variant_results"]["full_multimodal_verifier"]
    return {
        "case_id": detail["case_id"],
        "category": category,
        "expected_pricing_keyword": detail["expected_pricing_keyword"],
        "deterministic_keyword": deterministic.get("selected_pricing_keyword"),
        "identity_ai_keyword": identity_ai.get("selected_pricing_keyword"),
        "full_multimodal_keyword": full.get("selected_pricing_keyword"),
        "deterministic_missing_tokens": deterministic.get("missing_tokens") or [],
        "full_missing_tokens": full.get("missing_tokens") or [],
        "active_evidence_count": detail.get("active_evidence_count"),
        "sold_evidence_count": detail.get("sold_evidence_count"),
    }


def _bucket_row(
    detail: dict[str, Any],
    *,
    reason: str,
    variant: str,
) -> dict[str, Any]:
    selected = detail["variant_results"][variant]
    deterministic = detail["variant_results"]["deterministic"]
    full = detail["variant_results"]["full_multimodal_verifier"]
    priority_score = (
        2 * len(selected.get("missing_tokens") or [])
        + int(selected.get("latency_ms") or 0) // 4000
        + (3 if not selected.get("casting_hit") else 0)
        + (2 if detail.get("expected_variant") else 0)
        + (2 if detail.get("active_evidence_count") == 0 else 0)
    )
    return {
        "case_id": detail["case_id"],
        "reason": reason,
        "variant": variant,
        "priority_score": priority_score,
        "expected_candidate": detail["expected_candidate"],
        "expected_pricing_keyword": detail["expected_pricing_keyword"],
        "expected_casting": detail.get("expected_casting"),
        "expected_variant": detail.get("expected_variant"),
        "selected_candidate_name": selected.get("selected_candidate_name"),
        "selected_pricing_keyword": selected.get("selected_pricing_keyword"),
        "missing_tokens": selected.get("missing_tokens") or [],
        "query_missing_tokens": selected.get("query_missing_tokens") or [],
        "query_extra_tokens": selected.get("query_extra_tokens") or [],
        "critical_token_recall": selected.get("critical_token_recall"),
        "pricing_search_ready": selected.get("pricing_search_ready"),
        "query_extra_token_rate": selected.get("query_extra_token_rate"),
        "casting_hit": selected.get("casting_hit"),
        "latency_ms": selected.get("latency_ms"),
        "deterministic_keyword": deterministic.get("selected_pricing_keyword"),
        "full_multimodal_keyword": full.get("selected_pricing_keyword"),
        "active_evidence_count": detail.get("active_evidence_count"),
        "failure_categories": detail.get("failure_categories") or [],
    }


def _write_review_buckets_csv(
    csv_path: Path,
    review_buckets: dict[str, list[dict[str, Any]]],
) -> None:
    fieldnames = [
        "bucket",
        "case_id",
        "priority_score",
        "reason",
        "variant",
        "expected_pricing_keyword",
        "expected_casting",
        "expected_variant",
        "selected_pricing_keyword",
        "selected_candidate_name",
        "missing_tokens",
        "query_missing_tokens",
        "query_extra_tokens",
        "critical_token_recall",
        "pricing_search_ready",
        "query_extra_token_rate",
        "casting_hit",
        "latency_ms",
        "deterministic_keyword",
        "full_multimodal_keyword",
        "active_evidence_count",
        "failure_categories",
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for bucket, rows in review_buckets.items():
            for row in rows:
                normalized = dict(row)
                normalized["bucket"] = bucket
                normalized["missing_tokens"] = ", ".join(row.get("missing_tokens") or [])
                normalized["query_missing_tokens"] = ", ".join(
                    row.get("query_missing_tokens") or []
                )
                normalized["query_extra_tokens"] = ", ".join(
                    row.get("query_extra_tokens") or []
                )
                normalized["failure_categories"] = ", ".join(row.get("failure_categories") or [])
                writer.writerow({key: normalized.get(key, "") for key in fieldnames})


def _write_failure_category_triage_csv(
    csv_path: Path,
    failure_category_triage: dict[str, Any],
) -> None:
    fieldnames = [
        "failure_category",
        "case_count",
        "best_variant_by_recall",
        "recommended_next_action",
        "deterministic_exact_keyword_accuracy",
        "deterministic_pricing_search_ready_rate",
        "deterministic_casting_hit_rate",
        "deterministic_critical_token_recall",
        "identity_ai_exact_keyword_accuracy",
        "identity_ai_pricing_search_ready_rate",
        "identity_ai_casting_hit_rate",
        "identity_ai_critical_token_recall",
        "full_multimodal_exact_keyword_accuracy",
        "full_multimodal_pricing_search_ready_rate",
        "full_multimodal_casting_hit_rate",
        "full_multimodal_critical_token_recall",
        "top_case_ids",
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for category, row in failure_category_triage.items():
            deterministic = row["variant_metrics"]["deterministic"]
            identity_ai = row["variant_metrics"]["identity_ai"]
            full = row["variant_metrics"]["full_multimodal_verifier"]
            writer.writerow(
                {
                    "failure_category": category,
                    "case_count": row["case_count"],
                    "best_variant_by_recall": row["best_variant_by_recall"],
                    "recommended_next_action": row["recommended_next_action"],
                    "deterministic_exact_keyword_accuracy": _pct(
                        deterministic["exact_keyword_accuracy"]
                    ),
                    "deterministic_pricing_search_ready_rate": _pct(
                        deterministic["pricing_search_ready_rate"]
                    ),
                    "deterministic_casting_hit_rate": _pct(
                        deterministic["casting_hit_rate"]
                    ),
                    "deterministic_critical_token_recall": _pct(
                        deterministic["average_critical_token_recall"]
                    ),
                    "identity_ai_exact_keyword_accuracy": _pct(
                        identity_ai["exact_keyword_accuracy"]
                    ),
                    "identity_ai_pricing_search_ready_rate": _pct(
                        identity_ai["pricing_search_ready_rate"]
                    ),
                    "identity_ai_casting_hit_rate": _pct(
                        identity_ai["casting_hit_rate"]
                    ),
                    "identity_ai_critical_token_recall": _pct(
                        identity_ai["average_critical_token_recall"]
                    ),
                    "full_multimodal_exact_keyword_accuracy": _pct(
                        full["exact_keyword_accuracy"]
                    ),
                    "full_multimodal_pricing_search_ready_rate": _pct(
                        full["pricing_search_ready_rate"]
                    ),
                    "full_multimodal_casting_hit_rate": _pct(
                        full["casting_hit_rate"]
                    ),
                    "full_multimodal_critical_token_recall": _pct(
                        full["average_critical_token_recall"]
                    ),
                    "top_case_ids": ", ".join(
                        case["case_id"] for case in row.get("top_cases", [])
                    ),
                }
            )


def _markdown_report(summary: dict[str, Any]) -> str:
    lines = [
        "# Real Noisy Scan 4-Mode Comparison",
        "",
        f"- Dataset: `{summary['dataset_id']}` / `{summary['dataset_version']}`",
        f"- Manifest SHA-256: `{summary['manifest_sha256']}`",
        f"- Evaluated identity cases: {summary['evaluated_identity_case_count']}",
        f"- Excluded cases: {summary['excluded_case_count']}",
        f"- Evidence metrics: `{summary['evidence_metrics_status']}`",
        "",
        "This report uses human identity labels only. Evidence precision/recall is intentionally pending until active listing accept/reject labels are reviewed.",
        "",
        "## Variant metrics",
        "",
        "| Variant | Exact keyword | Search-ready | Casting hit | Critical token recall | Query extra rate | Decision change | P50 ms | P95 ms |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for variant in VARIANT_ORDER:
        metric = summary["variant_metrics"][variant]
        lines.append(
            "| "
            f"{variant} | "
            f"{_pct(metric['exact_keyword_accuracy'])} | "
            f"{_pct(metric['pricing_search_ready_rate'])} | "
            f"{_pct(metric['casting_hit_rate'])} | "
            f"{_pct(metric['average_critical_token_recall'])} | "
            f"{_pct(metric['average_query_extra_token_rate'])} | "
            f"{_pct(metric['decision_change_rate'])} | "
            f"{metric['p50_latency_ms']} | "
            f"{metric['p95_latency_ms']} |"
        )
    lines.extend(
        [
            "",
            "## Conditional AI routing policies",
            "",
            "| Policy | Route | Search-ready | Exact keyword | Token recall | Avg accumulated ms | P50 ms | P95 ms | Selected variants |",
            "|---|---|---:|---:|---:|---:|---:|---:|---|",
        ]
    )
    for policy_name, metric in summary.get("conditional_routing_metrics", {}).items():
        selected_counts = ", ".join(
            f"{variant}: {count}"
            for variant, count in metric["selected_variant_counts"].items()
            if count
        )
        lines.append(
            "| "
            f"{policy_name} | "
            f"{' → '.join(metric['route'])} | "
            f"{_pct(metric['pricing_search_ready_rate'])} | "
            f"{_pct(metric['exact_keyword_accuracy'])} | "
            f"{_pct(metric['average_critical_token_recall'])} | "
            f"{metric['average_accumulated_latency_ms']} | "
            f"{metric['p50_accumulated_latency_ms']} | "
            f"{metric['p95_accumulated_latency_ms']} | "
            f"{_md(selected_counts)} |"
        )
    lines.extend(
        [
            "",
            "## Failure category triage",
            "",
            "| Failure category | Cases | Best variant | Det search-ready | Identity AI search-ready | Full search-ready | Deterministic recall | Identity AI recall | Full multimodal recall | Recommended next action |",
            "|---|---:|---|---:|---:|---:|---:|---:|---:|---|",
        ]
    )
    for category, row in summary.get("failure_category_triage", {}).items():
        metrics = row["variant_metrics"]
        lines.append(
            "| "
            f"{category} | "
            f"{row['case_count']} | "
            f"{row['best_variant_by_recall']} | "
            f"{_pct(metrics['deterministic']['pricing_search_ready_rate'])} | "
            f"{_pct(metrics['identity_ai']['pricing_search_ready_rate'])} | "
            f"{_pct(metrics['full_multimodal_verifier']['pricing_search_ready_rate'])} | "
            f"{_pct(metrics['deterministic']['average_critical_token_recall'])} | "
            f"{_pct(metrics['identity_ai']['average_critical_token_recall'])} | "
            f"{_pct(metrics['full_multimodal_verifier']['average_critical_token_recall'])} | "
            f"{_md(row['recommended_next_action'])} |"
        )
    lines.extend(["", "### Top representative cases by failure category", ""])
    for category, row in list(summary.get("failure_category_triage", {}).items())[:8]:
        lines.extend(
            [
                f"#### {category}",
                "",
                "| Case | Expected keyword | Deterministic keyword | Full multimodal keyword |",
                "|---|---|---|---|",
            ]
        )
        for case in row.get("top_cases", [])[:5]:
            lines.append(
                "| "
                f"`{case['case_id']}` | "
                f"{_md(case['expected_pricing_keyword'])} | "
                f"{_md(case.get('deterministic_keyword'))} | "
                f"{_md(case.get('full_multimodal_keyword'))} |"
            )
        lines.append("")
    lines.extend(["", "## Review priority buckets", ""])
    for bucket, rows in summary.get("review_buckets", {}).items():
        lines.extend(
            [
                f"### {bucket}",
                "",
                f"- Cases: {len(rows)}",
                "",
                "| Priority | Case | Expected keyword | Selected keyword | Reason |",
                "|---:|---|---|---|---|",
            ]
        )
        for row in rows[:20]:
            lines.append(
                "| "
                f"{row['priority_score']} | "
                f"`{row['case_id']}` | "
                f"{_md(row['expected_pricing_keyword'])} | "
                f"{_md(row.get('selected_pricing_keyword'))} | "
                f"{_md(row['reason'])} |"
            )
        lines.append("")
    lines.extend(
        [
            "",
            "## Case-level failure highlights",
            "",
            "| Case | Expected keyword | Deterministic keyword | Identity AI keyword | Full multimodal keyword |",
            "|---|---|---|---|---|",
        ]
    )
    for detail in summary["case_results"][:80]:
        variants = detail["variant_results"]
        lines.append(
            "| "
            f"`{detail['case_id']}` | "
            f"{_md(detail['expected_pricing_keyword'])} | "
            f"{_md(variants['deterministic'].get('selected_pricing_keyword'))} | "
            f"{_md(variants['identity_ai'].get('selected_pricing_keyword'))} | "
            f"{_md(variants['full_multimodal_verifier'].get('selected_pricing_keyword'))} |"
        )
    return "\n".join(lines).rstrip() + "\n"


def _snapshots_by_variant(case: dict[str, Any]) -> dict[str, dict[str, Any]]:
    result = {}
    for snapshot in case.get("variant_snapshots", []):
        variant = snapshot.get("variant_id") or snapshot.get("mode")
        if isinstance(variant, str):
            result[variant] = snapshot
    return result


def _tokens(value: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", (value or "").lower()))


def _normalized(value: str) -> str:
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


def _mean_bool(rows: list[dict[str, Any]], key: str) -> float:
    return _safe_ratio(sum(1 for row in rows if row.get(key)), len(rows))


def _mean_float(rows: list[dict[str, Any]], key: str) -> float:
    return sum(float(row.get(key) or 0) for row in rows) / len(rows) if rows else 0.0


def _percentile(values: list[int], percentile: float) -> int:
    if not values:
        return 0
    ordered = sorted(values)
    index = min(len(ordered) - 1, int(round((len(ordered) - 1) * percentile)))
    return ordered[index]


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
        description="Evaluate real noisy scan variant snapshots against human identity labels."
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
    report = evaluate_real_noisy_scan_variants(
        manifest_path=args.manifest,
        output_dir=args.output_dir,
    )
    print(
        json.dumps(
            {
                "evaluated_identity_case_count": report["evaluated_identity_case_count"],
                "evidence_metrics_status": report["evidence_metrics_status"],
                "json_path": report["json_path"],
                "markdown_path": report["markdown_path"],
                "review_bucket_counts": {
                    bucket: len(rows)
                    for bucket, rows in report["review_buckets"].items()
                },
                "review_csv_path": report["review_csv_path"],
                "triage_csv_path": report["triage_csv_path"],
                "failure_category_triage": {
                    category: {
                        "case_count": row["case_count"],
                        "best_variant_by_recall": row["best_variant_by_recall"],
                        "recommended_next_action": row["recommended_next_action"],
                    }
                    for category, row in report["failure_category_triage"].items()
                },
                "variant_metrics": report["variant_metrics"],
                "conditional_routing_metrics": report["conditional_routing_metrics"],
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
