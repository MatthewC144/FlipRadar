from __future__ import annotations

import argparse
import csv
import json
import re
import zipfile
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from statistics import median
from typing import Any
from xml.etree import ElementTree
from xml.sax.saxutils import escape

from .real_noisy_scan_dataset import validate_dataset


DEFAULT_OUTPUT_DIR = Path("docs/evidence/ai-evals/real-noisy-scan-labeling-queue")
DEFAULT_WORKBOOK_PATH = DEFAULT_OUTPUT_DIR / "labeling-queue.xlsx"
DEFAULT_EVIDENCE_OUTPUT_DIR = Path(
    "docs/evidence/ai-evals/real-noisy-scan-evidence-labeling-queue"
)
DEFAULT_EVIDENCE_COMPARISON_OUTPUT_DIR = DEFAULT_EVIDENCE_OUTPUT_DIR
ALLOWED_LABEL_CONFIDENCE = {"confirmed", "probable", "ambiguous"}
EVIDENCE_DECISION_STRICTNESS = {"strict", "balanced"}
ALLOWED_FAILURE_CATEGORIES = {
    "marketplace_wrapper_pollution",
    "casting_token_loss",
    "year_mismatch",
    "series_mismatch",
    "color_variant_mismatch",
    "mainline_premium_mismatch",
    "sth_th_contamination",
    "loose_carded_mismatch",
    "lot_or_multipack",
    "custom_or_modified",
    "damaged_packaging",
    "duplicate_listing",
    "wrong_casting",
    "top1_wrong_top3_correct",
    "all_candidates_wrong",
    "sold_zero_result",
    "active_sold_divergence",
    "provider_timeout",
    "high_price_outlier",
    "ambiguous_variant",
}
VARIANT_ORDER = (
    "deterministic",
    "identity_ai",
    "identity_conditional_evidence_ai",
    "full_multimodal_verifier",
)
LABELING_QUEUE_HEADERS = [
    "case_id",
    "frame_path",
    "review_status",
    "label_confidence",
    "failure_categories",
    "candidate_1",
    "candidate_1_confidence",
    "candidate_2",
    "candidate_2_confidence",
    "candidate_3",
    "candidate_3_confidence",
    "active_evidence_count",
    "sold_evidence_count",
    "deterministic_keyword",
    "identity_ai_keyword",
    "identity_conditional_evidence_ai_keyword",
    "full_multimodal_verifier_keyword",
    "full_multimodal_selected_candidate",
    "human_expected_candidate",
    "human_expected_brand",
    "human_expected_casting",
    "human_expected_series",
    "human_expected_variant",
    "human_expected_pricing_keyword",
    "human_failure_categories",
    "human_label_confidence",
    "human_notes",
]
EVIDENCE_QUEUE_HEADERS = [
    "case_id",
    "frame_path",
    "expected_candidate",
    "expected_brand",
    "expected_casting",
    "expected_series",
    "expected_variant",
    "expected_pricing_keyword",
    "failure_categories",
    "evidence_id",
    "evidence_kind",
    "provider_rank",
    "amount",
    "currency",
    "source",
    "title",
    "deterministic_keyword",
    "identity_ai_keyword",
    "identity_conditional_evidence_ai_keyword",
    "full_multimodal_verifier_keyword",
    "human_expected_accepted",
    "human_rejection_reasons",
    "human_risk_flags",
    "human_notes",
]


@dataclass(frozen=True)
class LabelingQueueExportResult:
    output_dir: Path
    csv_path: Path
    markdown_path: Path
    xlsx_path: Path
    summary_path: Path
    case_count: int
    pending_case_count: int


@dataclass(frozen=True)
class LabelingWorkbookApplyResult:
    workbook_path: Path
    applied_case_count: int
    excluded_case_count: int
    default_label_confidence: str
    missing_manifest_case_ids: tuple[str, ...]


@dataclass(frozen=True)
class EvidenceLabelingQueueExportResult:
    output_dir: Path
    csv_path: Path
    markdown_path: Path
    xlsx_path: Path
    summary_path: Path
    case_count: int
    evidence_row_count: int
    cases_without_evidence: tuple[str, ...]


@dataclass(frozen=True)
class FailureCategoryInferenceResult:
    manifest_path: Path
    variant_id: str
    updated_case_count: int
    skipped_case_count: int
    category_counts: dict[str, int]
    case_categories: dict[str, tuple[str, ...]]


@dataclass(frozen=True)
class EvidenceDecisionInferenceResult:
    manifest_path: Path
    strictness: str
    updated_case_count: int
    skipped_case_count: int
    evidence_row_count: int
    accepted_count: int
    rejected_count: int
    reason_counts: dict[str, int]
    risk_flag_counts: dict[str, int]
    case_failure_category_counts: dict[str, int]


@dataclass(frozen=True)
class EvidenceDecisionStrictnessComparisonResult:
    output_dir: Path
    json_path: Path
    markdown_path: Path
    csv_path: Path
    summary: dict[str, Any]


@dataclass(frozen=True)
class BalancedAcceptanceAuditResult:
    output_dir: Path
    json_path: Path
    markdown_path: Path
    csv_path: Path
    summary: dict[str, Any]


def export_labeling_queue(
    *,
    manifest_path: Path,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
) -> LabelingQueueExportResult:
    """Export a human-labeling queue from sanitized real noisy scan cases.

    The exporter intentionally does not infer ground truth. It only flattens
    frames, recognition candidates, evidence summaries, and variant snapshots
    into review artifacts that a human can label later.
    """

    report = validate_dataset(manifest_path)
    manifest = _load_json(manifest_path)
    dataset_root = manifest_path.parent
    cases = [
        _load_json(_case_path_from_manifest_entry(dataset_root, entry))
        for entry in manifest["cases"]
    ]
    output_dir.mkdir(parents=True, exist_ok=True)

    csv_path = output_dir / "labeling-queue.csv"
    markdown_path = output_dir / "labeling-queue.md"
    xlsx_path = output_dir / "labeling-queue.xlsx"
    summary_path = output_dir / "labeling-summary.json"

    rows = _labeling_rows(cases, dataset_root=dataset_root)
    _write_csv(csv_path, rows=rows)
    _write_simple_xlsx(
        xlsx_path,
        sheet_name="identity-labeling",
        headers=LABELING_QUEUE_HEADERS,
        rows=[[row.get(header, "") for header in LABELING_QUEUE_HEADERS] for row in rows],
    )
    _write_markdown(
        markdown_path,
        cases=cases,
        dataset_root=dataset_root,
        manifest_path=manifest_path,
        report=report,
    )
    pending_case_count = sum(
        1 for case in cases if case.get("review_status") == "pending_human_label"
    )
    summary = {
        "schema_version": "real-noisy-scan-labeling-export-v1",
        "manifest_sha256": report["manifest_sha256"],
        "case_count": len(cases),
        "pending_case_count": pending_case_count,
        "strict_ready": report["strict_ready"],
        "strict_error_count": len(report["strict_errors"]),
        "csv_path": str(csv_path),
        "markdown_path": str(markdown_path),
        "xlsx_path": str(xlsx_path),
    }
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")

    return LabelingQueueExportResult(
        output_dir=output_dir,
        csv_path=csv_path,
        markdown_path=markdown_path,
        xlsx_path=xlsx_path,
        summary_path=summary_path,
        case_count=len(cases),
        pending_case_count=pending_case_count,
    )


def export_evidence_labeling_queue(
    *,
    manifest_path: Path,
    output_dir: Path = DEFAULT_EVIDENCE_OUTPUT_DIR,
) -> EvidenceLabelingQueueExportResult:
    """Export evidence rows for human accept/reject labeling.

    The queue includes only non-excluded cases. It does not infer accepted
    evidence; the human columns are intentionally blank.
    """

    report = validate_dataset(manifest_path)
    manifest = _load_json(manifest_path)
    dataset_root = manifest_path.parent
    cases = [
        _load_json(_case_path_from_manifest_entry(dataset_root, entry))
        for entry in manifest["cases"]
    ]
    included_cases = [
        case for case in cases if case.get("review_status") != "excluded"
    ]
    rows = _evidence_labeling_rows(included_cases, dataset_root=dataset_root)
    accepted_rows = sum(
        1 for row in rows if row.get("human_expected_accepted") == "true"
    )
    rejected_rows = sum(
        1 for row in rows if row.get("human_expected_accepted") == "false"
    )
    cases_without_evidence = tuple(
        case["case_id"]
        for case in included_cases
        if not case.get("evidence", {}).get("active")
        and not case.get("evidence", {}).get("sold")
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "evidence-labeling-queue.csv"
    markdown_path = output_dir / "evidence-labeling-queue.md"
    xlsx_path = output_dir / "evidence-labeling-queue.xlsx"
    summary_path = output_dir / "evidence-labeling-summary.json"

    _write_evidence_csv(csv_path, rows)
    _write_evidence_markdown(
        markdown_path,
        rows=rows,
        cases_without_evidence=cases_without_evidence,
        manifest_path=manifest_path,
        report=report,
    )
    _write_simple_xlsx(
        xlsx_path,
        sheet_name="evidence-labeling",
        headers=EVIDENCE_QUEUE_HEADERS,
        rows=[[row.get(header, "") for header in EVIDENCE_QUEUE_HEADERS] for row in rows],
    )
    summary = {
        "schema_version": "real-noisy-scan-evidence-labeling-export-v1",
        "manifest_sha256": report["manifest_sha256"],
        "case_count": len(included_cases),
        "excluded_case_count": report.get("excluded_case_count", 0),
        "evidence_row_count": len(rows),
        "identity_derived_accepted_count": accepted_rows,
        "identity_derived_rejected_count": rejected_rows,
        "identity_derived_unlabeled_count": len(rows) - accepted_rows - rejected_rows,
        "cases_without_evidence": list(cases_without_evidence),
        "cases_without_evidence_count": len(cases_without_evidence),
        "csv_path": str(csv_path),
        "markdown_path": str(markdown_path),
        "xlsx_path": str(xlsx_path),
    }
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")

    return EvidenceLabelingQueueExportResult(
        output_dir=output_dir,
        csv_path=csv_path,
        markdown_path=markdown_path,
        xlsx_path=xlsx_path,
        summary_path=summary_path,
        case_count=len(included_cases),
        evidence_row_count=len(rows),
        cases_without_evidence=cases_without_evidence,
    )


def apply_labeling_workbook(
    *,
    manifest_path: Path,
    workbook_path: Path = DEFAULT_WORKBOOK_PATH,
    excluded_case_ids: set[str] | None = None,
    default_label_confidence: str = "confirmed",
) -> LabelingWorkbookApplyResult:
    """Apply human identity labels from an XLSX labeling queue to case JSON.

    Evidence decisions are intentionally not inferred here. Cases imported from
    the workbook remain `pending_human_label` until a human labels every evidence
    row, which keeps draft validation honest.
    """

    if default_label_confidence not in ALLOWED_LABEL_CONFIDENCE:
        raise ValueError(f"invalid default_label_confidence: {default_label_confidence}")
    excluded_case_ids = excluded_case_ids or set()
    manifest = _load_json(manifest_path)
    dataset_root = manifest_path.parent
    case_paths = {
        _case_id_from_manifest_entry(entry): _case_path_from_manifest_entry(
            dataset_root,
            entry,
        )
        for entry in manifest["cases"]
    }
    rows = _read_xlsx_rows(workbook_path)
    by_case_id = {
        str(row["case_id"]).strip(): row
        for row in rows
        if str(row.get("case_id") or "").strip()
    }

    unknown_case_ids = sorted(set(by_case_id) - set(case_paths))
    if unknown_case_ids:
        raise ValueError(f"workbook contains unknown case_ids: {unknown_case_ids}")

    applied = 0
    for case_id, row in by_case_id.items():
        if case_id in excluded_case_ids:
            continue
        case_path = case_paths[case_id]
        case = _load_json(case_path)
        _apply_identity_row(
            case,
            row,
            default_label_confidence=default_label_confidence,
        )
        case_path.write_text(
            json.dumps(case, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        applied += 1

    for case_id in sorted(excluded_case_ids):
        case_path = case_paths.get(case_id)
        if case_path is None:
            raise ValueError(f"excluded case_id is not in manifest: {case_id}")
        case = _load_json(case_path)
        _exclude_case(case)
        case_path.write_text(
            json.dumps(case, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    return LabelingWorkbookApplyResult(
        workbook_path=workbook_path,
        applied_case_count=applied,
        excluded_case_count=len(excluded_case_ids),
        default_label_confidence=default_label_confidence,
        missing_manifest_case_ids=tuple(sorted(set(case_paths) - set(by_case_id))),
    )


def infer_failure_categories_from_identity_diff(
    *,
    manifest_path: Path,
    variant_id: str = "deterministic",
    write: bool = True,
) -> FailureCategoryInferenceResult:
    """Infer first-pass failure categories from expected-vs-used pricing keywords.

    This is a labeling assistant, not ground truth. It compares the human
    expected product identity against the selected pricing keyword for one
    recorded variant and writes only `failure_categories` plus an audit note.
    Evidence accept/reject labels remain human-owned.
    """

    manifest = _load_json(manifest_path)
    dataset_root = manifest_path.parent
    category_counts: Counter[str] = Counter()
    case_categories: dict[str, tuple[str, ...]] = {}
    updated = 0
    skipped = 0
    for entry in manifest["cases"]:
        case_path = _case_path_from_manifest_entry(dataset_root, entry)
        case = _load_json(case_path)
        if case.get("review_status") == "excluded":
            skipped += 1
            continue
        expected_keyword = _clean(
            case.get("identity", {}).get("expected_pricing_keyword")
        )
        if not expected_keyword:
            skipped += 1
            continue
        variants = _variants_by_id(case)
        selected_keyword = _variant_keyword(variants, variant_id)
        categories = _infer_case_failure_categories(
            case,
            selected_keyword=selected_keyword,
            variant_id=variant_id,
        )
        case_categories[case["case_id"]] = tuple(categories)
        category_counts.update(categories)
        if write:
            case["failure_categories"] = categories
            case["label_notes"] = _append_label_note(
                case.get("label_notes"),
                (
                    f"Failure categories inferred from {variant_id} selected_pricing_keyword "
                    "vs human expected_pricing_keyword; evidence decisions still pending."
                ),
            )
            case_path.write_text(
                json.dumps(case, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
        updated += 1

    return FailureCategoryInferenceResult(
        manifest_path=manifest_path,
        variant_id=variant_id,
        updated_case_count=updated,
        skipped_case_count=skipped,
        category_counts=dict(sorted(category_counts.items())),
        case_categories=case_categories,
    )


def infer_evidence_decisions_from_human_identity(
    *,
    manifest_path: Path,
    strictness: str = "strict",
    write: bool = True,
) -> EvidenceDecisionInferenceResult:
    """Infer evidence accept/reject labels from human-labeled product identity.

    This is intentionally deterministic and conservative. It does not call the
    Evidence AI verifier. The user-provided expected brand/casting/series/
    variant/pricing keyword fields are treated as the source of truth, then each
    active/sold evidence row title is compared against that identity.
    """

    if strictness not in EVIDENCE_DECISION_STRICTNESS:
        raise ValueError(f"unsupported evidence decision strictness: {strictness}")

    manifest = _load_json(manifest_path)
    dataset_root = manifest_path.parent
    updated = 0
    skipped = 0
    evidence_row_count = 0
    accepted_count = 0
    rejected_count = 0
    reason_counts: Counter[str] = Counter()
    risk_flag_counts: Counter[str] = Counter()
    case_failure_category_counts: Counter[str] = Counter()

    for entry in manifest["cases"]:
        case_path = _case_path_from_manifest_entry(dataset_root, entry)
        case = _load_json(case_path)
        if case.get("review_status") == "excluded":
            skipped += 1
            continue
        identity = case.get("identity", {})
        if not _clean(identity.get("expected_pricing_keyword")):
            skipped += 1
            continue

        evidence = case.get("evidence", {})
        evidence_rows = [
            *evidence.get("active", []),
            *evidence.get("sold", []),
        ]
        if not evidence_rows:
            skipped += 1
            continue

        decisions: list[dict[str, Any]] = []
        case_categories = list(case.get("failure_categories", []))
        for row in evidence_rows:
            decision, categories = _infer_evidence_decision(
                case=case,
                evidence_row=row,
                strictness=strictness,
            )
            decisions.append(decision)
            evidence_row_count += 1
            if decision["expected_accepted"]:
                accepted_count += 1
            else:
                rejected_count += 1
            reason_counts.update(decision["expected_rejection_reasons"])
            risk_flag_counts.update(decision["expected_risk_flags"])
            for category in categories:
                if category not in case_categories:
                    case_categories.append(category)

        case_failure_category_counts.update(case_categories)
        if write:
            evidence["expected_decisions"] = decisions
            case["evidence"] = evidence
            case["failure_categories"] = case_categories
            case["label_notes"] = _append_label_note(
                case.get("label_notes"),
                (
                    "Evidence decisions inferred with strict deterministic "
                    "title-vs-human-identity matching; review_status intentionally "
                    "unchanged because these are identity-derived labels, not manual "
                    "evidence review."
                ),
            )
            case_path.write_text(
                json.dumps(case, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
        updated += 1

    return EvidenceDecisionInferenceResult(
        manifest_path=manifest_path,
        strictness=strictness,
        updated_case_count=updated,
        skipped_case_count=skipped,
        evidence_row_count=evidence_row_count,
        accepted_count=accepted_count,
        rejected_count=rejected_count,
        reason_counts=dict(sorted(reason_counts.items())),
        risk_flag_counts=dict(sorted(risk_flag_counts.items())),
        case_failure_category_counts=dict(sorted(case_failure_category_counts.items())),
    )


def compare_evidence_decision_strictness(
    *,
    manifest_path: Path,
    output_dir: Path = DEFAULT_EVIDENCE_COMPARISON_OUTPUT_DIR,
) -> EvidenceDecisionStrictnessComparisonResult:
    """Compare strict and balanced identity-derived evidence decisions.

    This is read-only for case JSON. It lets us inspect how many additional
    listing rows would be retained by a more marketplace-tolerant threshold
    before deciding whether to replace the persisted strict labels.
    """

    manifest = _load_json(manifest_path)
    dataset_root = manifest_path.parent
    summaries: dict[str, dict[str, Any]] = {}
    decisions_by_mode: dict[str, dict[str, dict[str, Any]]] = {}
    case_rows: list[dict[str, Any]] = []
    comparison_rows: list[dict[str, Any]] = []

    for strictness in ("strict", "balanced"):
        summary, decisions = _summarize_evidence_decisions(
            manifest=manifest,
            dataset_root=dataset_root,
            strictness=strictness,
        )
        summaries[strictness] = summary
        decisions_by_mode[strictness] = decisions

    strict_decisions = decisions_by_mode["strict"]
    balanced_decisions = decisions_by_mode["balanced"]
    strict_rejected_balanced_accepted = 0
    balanced_rejected_strict_accepted = 0
    unchanged = 0
    for evidence_id, strict_decision in strict_decisions.items():
        balanced_decision = balanced_decisions.get(evidence_id)
        if balanced_decision is None:
            continue
        strict_accepted = bool(strict_decision["expected_accepted"])
        balanced_accepted = bool(balanced_decision["expected_accepted"])
        if not strict_accepted and balanced_accepted:
            strict_rejected_balanced_accepted += 1
        elif strict_accepted and not balanced_accepted:
            balanced_rejected_strict_accepted += 1
        else:
            unchanged += 1
        if strict_accepted != balanced_accepted:
            comparison_rows.append(
                {
                    "case_id": strict_decision["_case_id"],
                    "evidence_id": evidence_id,
                    "title": strict_decision["_title"],
                    "amount": strict_decision["_amount"],
                    "strict_accepted": strict_accepted,
                    "strict_reasons": ", ".join(
                        strict_decision["expected_rejection_reasons"]
                    ),
                    "balanced_accepted": balanced_accepted,
                    "balanced_reasons": ", ".join(
                        balanced_decision["expected_rejection_reasons"]
                    ),
                    "balanced_risk_flags": ", ".join(
                        balanced_decision["expected_risk_flags"]
                    ),
                }
            )

    for case_id in sorted(
        {
            decision["_case_id"]
            for decision in strict_decisions.values()
            if isinstance(decision.get("_case_id"), str)
        }
    ):
        strict_case = [
            decision
            for decision in strict_decisions.values()
            if decision.get("_case_id") == case_id
        ]
        balanced_case = [
            decision
            for decision in balanced_decisions.values()
            if decision.get("_case_id") == case_id
        ]
        case_rows.append(
            {
                "case_id": case_id,
                "strict_accepted": sum(
                    1 for decision in strict_case if decision["expected_accepted"]
                ),
                "strict_rejected": sum(
                    1 for decision in strict_case if not decision["expected_accepted"]
                ),
                "balanced_accepted": sum(
                    1 for decision in balanced_case if decision["expected_accepted"]
                ),
                "balanced_rejected": sum(
                    1 for decision in balanced_case if not decision["expected_accepted"]
                ),
            }
        )

    summary = {
        "schema_version": "evidence-decision-strictness-comparison-v1",
        "manifest_path": str(manifest_path),
        "strict": summaries["strict"],
        "balanced": summaries["balanced"],
        "delta": {
            "strict_rejected_balanced_accepted": strict_rejected_balanced_accepted,
            "balanced_rejected_strict_accepted": balanced_rejected_strict_accepted,
            "unchanged": unchanged,
        },
        "changed_rows": comparison_rows[:250],
        "case_rows": case_rows,
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "evidence-decision-strictness-comparison.json"
    markdown_path = output_dir / "evidence-decision-strictness-comparison.md"
    csv_path = output_dir / "evidence-decision-strictness-comparison.csv"
    json_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    markdown_path.write_text(
        _evidence_decision_comparison_markdown(summary),
        encoding="utf-8",
    )
    _write_evidence_decision_comparison_csv(csv_path, comparison_rows)
    return EvidenceDecisionStrictnessComparisonResult(
        output_dir=output_dir,
        json_path=json_path,
        markdown_path=markdown_path,
        csv_path=csv_path,
        summary=summary,
    )


def audit_balanced_acceptance(
    *,
    comparison_csv_path: Path = (
        DEFAULT_EVIDENCE_COMPARISON_OUTPUT_DIR
        / "evidence-decision-strictness-comparison.csv"
    ),
    output_dir: Path = DEFAULT_EVIDENCE_COMPARISON_OUTPUT_DIR,
) -> BalancedAcceptanceAuditResult:
    """Audit rows that strict rejected but balanced accepted.

    The audit is a review aid, not a new ground-truth label source. It
    highlights the coverage gain, risk signatures, price distribution, and
    high-priority manual review rows before balanced can be promoted.
    """

    rows = _read_comparison_csv(comparison_csv_path)
    balanced_only_rows = [
        row
        for row in rows
        if _csv_bool(row.get("balanced_accepted"))
        and not _csv_bool(row.get("strict_accepted"))
    ]
    prices = [
        _decimal_amount(row.get("amount"))
        for row in balanced_only_rows
        if _decimal_amount(row.get("amount")) is not None
    ]
    numeric_prices = [price for price in prices if price is not None]
    risk_flag_counts: Counter[str] = Counter()
    signature_counts: Counter[str] = Counter()
    case_counts: Counter[str] = Counter()
    price_buckets: Counter[str] = Counter()
    for row in balanced_only_rows:
        flags = _audit_flags(row.get("balanced_risk_flags"))
        risk_flag_counts.update(flags)
        signature_counts.update([_risk_signature(flags)])
        case_counts.update([_clean(row.get("case_id"))])
        price = _decimal_amount(row.get("amount"))
        price_buckets.update([_price_bucket(price)])

    priority_rows = _priority_audit_rows(balanced_only_rows)
    stratified_sample = _stratified_audit_sample(balanced_only_rows)
    summary = {
        "schema_version": "balanced-evidence-acceptance-audit-v1",
        "comparison_csv_path": str(comparison_csv_path),
        "balanced_only_row_count": len(balanced_only_rows),
        "case_count": len(case_counts),
        "price_summary": _price_summary(numeric_prices),
        "price_buckets": dict(sorted(price_buckets.items())),
        "risk_flag_counts": dict(
            sorted(risk_flag_counts.items(), key=lambda item: (-item[1], item[0]))
        ),
        "risk_signature_counts": dict(
            sorted(signature_counts.items(), key=lambda item: (-item[1], item[0]))
        ),
        "top_cases": [
            {"case_id": case_id, "balanced_only_count": count}
            for case_id, count in case_counts.most_common(20)
        ],
        "manual_review_priority_rows": priority_rows,
        "stratified_sample_rows": stratified_sample,
        "recommendation": _balanced_audit_recommendation(
            balanced_only_rows=balanced_only_rows,
            priority_rows=priority_rows,
        ),
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "balanced-acceptance-audit.json"
    markdown_path = output_dir / "balanced-acceptance-audit.md"
    csv_path = output_dir / "balanced-acceptance-audit-priority-rows.csv"
    json_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    markdown_path.write_text(_balanced_audit_markdown(summary), encoding="utf-8")
    _write_balanced_audit_priority_csv(csv_path, priority_rows)
    return BalancedAcceptanceAuditResult(
        output_dir=output_dir,
        json_path=json_path,
        markdown_path=markdown_path,
        csv_path=csv_path,
        summary=summary,
    )


def _read_comparison_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _csv_bool(value: Any) -> bool:
    return _clean(value).casefold() == "true"


def _audit_flags(raw: Any) -> list[str]:
    ignored = {
        "identity_derived_balanced",
        "accepted_balanced_identity_match",
    }
    return [
        flag
        for flag in (_clean(part) for part in _clean(raw).split(","))
        if flag and flag not in ignored
    ]


def _risk_signature(flags: list[str]) -> str:
    return "none" if not flags else " | ".join(sorted(flags))


def _price_bucket(price: float | None) -> str:
    if price is None:
        return "unknown"
    if price < 10:
        return "<10"
    if price < 25:
        return "10-24.99"
    if price < 50:
        return "25-49.99"
    if price < 100:
        return "50-99.99"
    return ">=100"


def _price_summary(prices: list[float]) -> dict[str, Any]:
    if not prices:
        return {
            "count": 0,
            "min": None,
            "median": None,
            "p90": None,
            "max": None,
        }
    ordered = sorted(prices)
    return {
        "count": len(prices),
        "min": round(ordered[0], 2),
        "median": round(float(median(ordered)), 2),
        "p90": round(_percentile(ordered, 0.90), 2),
        "max": round(ordered[-1], 2),
    }


def _percentile(values: list[float], percentile: float) -> float:
    if not values:
        return 0.0
    index = min(len(values) - 1, max(0, int(round((len(values) - 1) * percentile))))
    return values[index]


def _priority_audit_rows(rows: list[dict[str, str]]) -> list[dict[str, Any]]:
    priority: list[dict[str, Any]] = []
    for row in rows:
        price = _decimal_amount(row.get("amount"))
        flags = _audit_flags(row.get("balanced_risk_flags"))
        signature = _risk_signature(flags)
        reasons: list[str] = []
        if price is not None and price >= 50:
            reasons.append("high_price_balanced_acceptance")
        if "high_price_outlier_without_supporting_signal" in flags:
            reasons.append("high_price_without_supporting_signal")
        if (
            {"missing_expected_color", "missing_expected_series", "missing_expected_variant"}
            .issubset(set(flags))
            and price is not None
            and price >= 25
        ):
            reasons.append("high_identity_gap_with_nontrivial_price")
        if not reasons:
            continue
        priority.append(
            {
                "case_id": row.get("case_id", ""),
                "evidence_id": row.get("evidence_id", ""),
                "amount": row.get("amount", ""),
                "priority_reasons": ", ".join(reasons),
                "risk_signature": signature,
                "title": row.get("title", ""),
            }
        )
    return sorted(
        priority,
        key=lambda row: (
            -(_decimal_amount(row.get("amount")) or 0.0),
            row.get("case_id", ""),
        ),
    )[:100]


def _stratified_audit_sample(rows: list[dict[str, str]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        signature = _risk_signature(_audit_flags(row.get("balanced_risk_flags")))
        grouped.setdefault(signature, []).append(row)
    sample: list[dict[str, Any]] = []
    for signature, group in sorted(
        grouped.items(),
        key=lambda item: (-len(item[1]), item[0]),
    )[:12]:
        ordered = sorted(
            group,
            key=lambda row: -(_decimal_amount(row.get("amount")) or 0.0),
        )
        for row in ordered[:5]:
            sample.append(
                {
                    "case_id": row.get("case_id", ""),
                    "evidence_id": row.get("evidence_id", ""),
                    "amount": row.get("amount", ""),
                    "risk_signature": signature,
                    "title": row.get("title", ""),
                }
            )
    return sample


def _balanced_audit_recommendation(
    *,
    balanced_only_rows: list[dict[str, str]],
    priority_rows: list[dict[str, Any]],
) -> str:
    if not balanced_only_rows:
        return "No balanced-only rows; keep strict."
    high_price_count = sum(
        1
        for row in balanced_only_rows
        if (_decimal_amount(row.get("amount")) or 0.0) >= 50
    )
    if high_price_count:
        return (
            "Do not promote balanced wholesale yet. Use balanced as a candidate "
            "coverage mode, but keep high-price or high-identity-gap rows behind "
            "manual review / stricter variant verification."
        )
    if len(priority_rows) == 0:
        return (
            "Balanced appears safe enough for a pilot comparison, but should still "
            "be validated against manually reviewed price outcomes before runtime use."
        )
    return (
        "Balanced needs targeted review of priority rows before promotion."
    )


def _balanced_audit_markdown(summary: dict[str, Any]) -> str:
    price = summary["price_summary"]
    lines = [
        "# Balanced Acceptance Audit",
        "",
        f"- Comparison CSV: `{summary['comparison_csv_path']}`",
        f"- Balanced-only rows: {summary['balanced_only_row_count']}",
        f"- Cases represented: {summary['case_count']}",
        f"- Price median / p90 / max: `${price['median']}` / `${price['p90']}` / `${price['max']}`",
        f"- Recommendation: {summary['recommendation']}",
        "",
        "## Price buckets",
        "",
        "| Bucket | Count |",
        "|---|---:|",
    ]
    for bucket, count in summary["price_buckets"].items():
        lines.append(f"| `{bucket}` | {count} |")
    lines.extend(["", "## Risk signatures", "", "| Signature | Count |", "|---|---:|"])
    for signature, count in list(summary["risk_signature_counts"].items())[:15]:
        lines.append(f"| `{_md(signature)}` | {count} |")
    lines.extend(["", "## Top cases", "", "| Case | Balanced-only rows |", "|---|---:|"])
    for row in summary["top_cases"][:12]:
        lines.append(f"| `{_md(row['case_id'])}` | {row['balanced_only_count']} |")
    lines.extend(
        [
            "",
            "## Manual-review priority rows",
            "",
            "| Amount | Reasons | Case | Title |",
            "|---:|---|---|---|",
        ]
    )
    for row in summary["manual_review_priority_rows"][:40]:
        lines.append(
            "| "
            f"{_md(row['amount'])} | "
            f"{_md(row['priority_reasons'])} | "
            f"`{_md(row['case_id'])}` | "
            f"{_md(row['title'])} |"
        )
    lines.extend(
        [
            "",
            "## Stratified sample rows",
            "",
            "| Amount | Risk signature | Case | Title |",
            "|---:|---|---|---|",
        ]
    )
    for row in summary["stratified_sample_rows"][:60]:
        lines.append(
            "| "
            f"{_md(row['amount'])} | "
            f"`{_md(row['risk_signature'])}` | "
            f"`{_md(row['case_id'])}` | "
            f"{_md(row['title'])} |"
        )
    return "\n".join(lines).rstrip() + "\n"


def _write_balanced_audit_priority_csv(
    csv_path: Path,
    rows: list[dict[str, Any]],
) -> None:
    headers = [
        "case_id",
        "evidence_id",
        "amount",
        "priority_reasons",
        "risk_signature",
        "title",
    ]
    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({header: row.get(header, "") for header in headers})


def _summarize_evidence_decisions(
    *,
    manifest: dict[str, Any],
    dataset_root: Path,
    strictness: str,
) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    decisions: dict[str, dict[str, Any]] = {}
    case_count = 0
    skipped_case_count = 0
    evidence_row_count = 0
    accepted_count = 0
    rejected_count = 0
    reason_counts: Counter[str] = Counter()
    risk_flag_counts: Counter[str] = Counter()
    for entry in manifest["cases"]:
        case = _load_json(_case_path_from_manifest_entry(dataset_root, entry))
        if case.get("review_status") == "excluded":
            skipped_case_count += 1
            continue
        if not _clean(case.get("identity", {}).get("expected_pricing_keyword")):
            skipped_case_count += 1
            continue
        evidence_rows = [
            *case.get("evidence", {}).get("active", []),
            *case.get("evidence", {}).get("sold", []),
        ]
        if not evidence_rows:
            skipped_case_count += 1
            continue
        case_count += 1
        for row in evidence_rows:
            decision, _categories = _infer_evidence_decision(
                case=case,
                evidence_row=row,
                strictness=strictness,
            )
            evidence_id = decision["evidence_id"]
            decision["_case_id"] = case["case_id"]
            decision["_title"] = _clean(row.get("title"))
            decision["_amount"] = _clean(row.get("amount"))
            decisions[evidence_id] = decision
            evidence_row_count += 1
            if decision["expected_accepted"]:
                accepted_count += 1
            else:
                rejected_count += 1
            reason_counts.update(decision["expected_rejection_reasons"])
            risk_flag_counts.update(decision["expected_risk_flags"])
    summary = {
        "case_count": case_count,
        "skipped_case_count": skipped_case_count,
        "evidence_row_count": evidence_row_count,
        "accepted_count": accepted_count,
        "rejected_count": rejected_count,
        "acceptance_rate": _safe_ratio(accepted_count, evidence_row_count),
        "reason_counts": dict(sorted(reason_counts.items())),
        "risk_flag_counts": dict(sorted(risk_flag_counts.items())),
    }
    return summary, decisions


def _evidence_labeling_rows(
    cases: list[dict[str, Any]],
    *,
    dataset_root: Path,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for case in cases:
        evidence = case.get("evidence", {})
        decisions_by_id = {
            decision.get("evidence_id"): decision
            for decision in evidence.get("expected_decisions", [])
            if isinstance(decision, dict)
        }
        variants = _variants_by_id(case)
        base = {
            "case_id": case["case_id"],
            "frame_path": str(_frame_path(case, dataset_root)),
            "expected_candidate": case.get("recognition", {}).get("expected_candidate")
            or "",
            "expected_brand": case.get("identity", {}).get("expected_brand") or "",
            "expected_casting": case.get("identity", {}).get("expected_casting") or "",
            "expected_series": case.get("identity", {}).get("expected_series") or "",
            "expected_variant": case.get("identity", {}).get("expected_variant") or "",
            "expected_pricing_keyword": case.get("identity", {}).get(
                "expected_pricing_keyword"
            )
            or "",
            "failure_categories": ", ".join(case.get("failure_categories", [])),
            "deterministic_keyword": _variant_keyword(variants, "deterministic"),
            "identity_ai_keyword": _variant_keyword(variants, "identity_ai"),
            "identity_conditional_evidence_ai_keyword": _variant_keyword(
                variants,
                "identity_conditional_evidence_ai",
            ),
            "full_multimodal_verifier_keyword": _variant_keyword(
                variants,
                "full_multimodal_verifier",
            ),
            "human_expected_accepted": "",
            "human_rejection_reasons": "",
            "human_risk_flags": "",
            "human_notes": "",
        }
        for kind in ("active", "sold"):
            for item in evidence.get(kind, []):
                decision = decisions_by_id.get(item.get("evidence_id"))
                row = dict(base)
                row.update(
                    {
                        "evidence_id": item.get("evidence_id", ""),
                        "evidence_kind": item.get("evidence_kind", ""),
                        "provider_rank": item.get("provider_rank", ""),
                        "amount": item.get("amount", ""),
                        "currency": item.get("currency", ""),
                        "source": item.get("source", ""),
                        "title": item.get("title", ""),
                        "human_expected_accepted": (
                            str(decision.get("expected_accepted")).lower()
                            if decision is not None
                            else ""
                        ),
                        "human_rejection_reasons": (
                            ", ".join(decision.get("expected_rejection_reasons", []))
                            if decision is not None
                            else ""
                        ),
                        "human_risk_flags": (
                            ", ".join(decision.get("expected_risk_flags", []))
                            if decision is not None
                            else ""
                        ),
                        "human_notes": (
                            "identity-derived strict label"
                            if decision is not None
                            else ""
                        ),
                    }
                )
                rows.append(row)
    return rows


def _write_evidence_csv(csv_path: Path, rows: list[dict[str, Any]]) -> None:
    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=EVIDENCE_QUEUE_HEADERS,
            lineterminator="\n",
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _write_evidence_markdown(
    markdown_path: Path,
    *,
    rows: list[dict[str, Any]],
    cases_without_evidence: tuple[str, ...],
    manifest_path: Path,
    report: dict[str, Any],
) -> None:
    lines = [
        "# Real Noisy Scan Evidence Labeling Queue",
        "",
        f"- Manifest: `{manifest_path}`",
        f"- Included cases: {report.get('included_case_count', report['case_count'])}",
        f"- Excluded cases: {report.get('excluded_case_count', 0)}",
        f"- Evidence rows: {len(rows)}",
        f"- Prefilled accepted rows: {sum(1 for row in rows if row.get('human_expected_accepted') == 'true')}",
        f"- Prefilled rejected rows: {sum(1 for row in rows if row.get('human_expected_accepted') == 'false')}",
        f"- Cases without evidence: {len(cases_without_evidence)}",
        "",
        "Fill or review `human_expected_accepted` with `true` or `false`.",
        "",
        "Recommended rejection reasons:",
        "",
        "- `wrong_casting`",
        "- `wrong_series_or_variant`",
        "- `lot_or_multipack`",
        "- `loose_vs_carded_mismatch`",
        "- `accessory_or_playset`",
        "- `duplicate_listing`",
        "- `price_outlier`",
        "- `unclear_or_ambiguous`",
        "",
        "Do not mark a row accepted just because the provider accepted it. Use the human expected identity columns as the source of truth.",
        "",
    ]
    if cases_without_evidence:
        lines.extend(["## Cases without evidence", ""])
        for case_id in cases_without_evidence:
            lines.append(f"- `{case_id}`")
        lines.append("")

    lines.extend(
        [
            "## Evidence rows",
            "",
            "| Case | Evidence | Price | Expected identity | Title | Human accepted |",
            "|---|---|---:|---|---|---|",
        ]
    )
    for row in rows:
        price = row.get("amount", "")
        if price:
            price = f"${price}"
        expected = row.get("expected_pricing_keyword") or row.get("expected_candidate")
        lines.append(
            "| "
            f"`{_md(row.get('case_id'))}` | "
            f"`{_md(row.get('evidence_id'))}` | "
            f"{price} | "
            f"{_md(expected)} | "
            f"{_md(row.get('title'))} | "
            " |"
        )
    markdown_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def _evidence_decision_comparison_markdown(summary: dict[str, Any]) -> str:
    strict = summary["strict"]
    balanced = summary["balanced"]
    delta = summary["delta"]
    lines = [
        "# Evidence Decision Strictness Comparison",
        "",
        f"- Manifest: `{summary['manifest_path']}`",
        f"- Strict accepted: {strict['accepted_count']} / {strict['evidence_row_count']} ({strict['acceptance_rate']:.1%})",
        f"- Balanced accepted: {balanced['accepted_count']} / {balanced['evidence_row_count']} ({balanced['acceptance_rate']:.1%})",
        f"- Strict rejected but balanced accepted: {delta['strict_rejected_balanced_accepted']}",
        f"- Balanced rejected but strict accepted: {delta['balanced_rejected_strict_accepted']}",
        "",
        "Balanced keeps hard gates for wrong casting, lot/multipack, NFT/redemption, loose/opened, custom/modified, damaged/accessory/playset, conflicting year/color, Treasure Hunt/STH contamination, and Premium/Mainline mismatch. It relaxes missing series/color/variant wording into risk flags when the core casting identity still matches.",
        "",
        "## Top strict rejection reasons",
        "",
        "| Reason | Count |",
        "|---|---:|",
    ]
    for reason, count in sorted(
        strict["reason_counts"].items(),
        key=lambda item: (-int(item[1]), item[0]),
    )[:12]:
        lines.append(f"| `{_md(reason)}` | {count} |")
    lines.extend(
        [
            "",
            "## Top balanced rejection reasons",
            "",
            "| Reason | Count |",
            "|---|---:|",
        ]
    )
    for reason, count in sorted(
        balanced["reason_counts"].items(),
        key=lambda item: (-int(item[1]), item[0]),
    )[:12]:
        lines.append(f"| `{_md(reason)}` | {count} |")
    lines.extend(
        [
            "",
            "## Changed rows sample",
            "",
            "| Case | Evidence | Amount | Strict | Balanced | Title | Balanced risk flags |",
            "|---|---|---:|---|---|---|---|",
        ]
    )
    for row in summary["changed_rows"][:60]:
        lines.append(
            "| "
            f"`{_md(row['case_id'])}` | "
            f"`{_md(row['evidence_id'])}` | "
            f"{_md(row['amount'])} | "
            f"{str(row['strict_accepted']).lower()} | "
            f"{str(row['balanced_accepted']).lower()} | "
            f"{_md(row['title'])} | "
            f"{_md(row['balanced_risk_flags'])} |"
        )
    return "\n".join(lines).rstrip() + "\n"


def _write_evidence_decision_comparison_csv(
    csv_path: Path,
    rows: list[dict[str, Any]],
) -> None:
    headers = [
        "case_id",
        "evidence_id",
        "amount",
        "strict_accepted",
        "strict_reasons",
        "balanced_accepted",
        "balanced_reasons",
        "balanced_risk_flags",
        "title",
    ]
    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({header: row.get(header, "") for header in headers})


def _write_csv(csv_path: Path, *, rows: list[dict[str, Any]]) -> None:
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=LABELING_QUEUE_HEADERS,
            lineterminator="\n",
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _labeling_rows(
    cases: list[dict[str, Any]],
    *,
    dataset_root: Path,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for case in cases:
        candidates = case.get("recognition", {}).get("raw_candidates", [])
        variants = _variants_by_id(case)
        frame_path = _frame_path(case, dataset_root)
        identity = case.get("identity", {})
        recognition = case.get("recognition", {})
        row = {
            "case_id": case["case_id"],
            "frame_path": str(frame_path),
            "review_status": case.get("review_status", ""),
            "label_confidence": case.get("label_confidence", ""),
            "failure_categories": ", ".join(case.get("failure_categories", [])),
            "active_evidence_count": len(case.get("evidence", {}).get("active", [])),
            "sold_evidence_count": len(case.get("evidence", {}).get("sold", [])),
            "deterministic_keyword": _variant_keyword(variants, "deterministic"),
            "identity_ai_keyword": _variant_keyword(variants, "identity_ai"),
            "identity_conditional_evidence_ai_keyword": _variant_keyword(
                variants,
                "identity_conditional_evidence_ai",
            ),
            "full_multimodal_verifier_keyword": _variant_keyword(
                variants,
                "full_multimodal_verifier",
            ),
            "full_multimodal_selected_candidate": variants.get(
                "full_multimodal_verifier",
                {},
            ).get("selected_candidate_name"),
            "human_expected_candidate": recognition.get("expected_candidate") or "",
            "human_expected_brand": identity.get("expected_brand") or "",
            "human_expected_casting": identity.get("expected_casting") or "",
            "human_expected_series": identity.get("expected_series") or "",
            "human_expected_variant": identity.get("expected_variant") or "",
            "human_expected_pricing_keyword": identity.get("expected_pricing_keyword")
            or "",
            "human_failure_categories": ", ".join(case.get("failure_categories", [])),
            "human_label_confidence": (
                case.get("label_confidence")
                if case.get("label_confidence") == "confirmed"
                else ""
            ),
            "human_notes": case.get("label_notes", ""),
        }
        for index in range(3):
            candidate = candidates[index] if index < len(candidates) else {}
            row[f"candidate_{index + 1}"] = candidate.get("display_name", "")
            row[f"candidate_{index + 1}_confidence"] = candidate.get("confidence", "")
        rows.append(row)
    return rows


def _write_markdown(
    markdown_path: Path,
    *,
    cases: list[dict[str, Any]],
    dataset_root: Path,
    manifest_path: Path,
    report: dict[str, Any],
) -> None:
    lines = [
        "# Real Noisy Scan Labeling Queue",
        "",
        f"- Manifest: `{manifest_path}`",
        f"- Case count: {len(cases)}",
        f"- Pending human label: {sum(1 for c in cases if c.get('review_status') == 'pending_human_label')}",
        f"- Strict ready: {str(report['strict_ready']).lower()}",
        "",
        "Ground truth must be filled by human review. Do not copy system output into expected fields without checking the frame.",
        "",
        "Suggested label fields per case:",
        "",
        "- `recognition.expected_candidate`",
        "- `identity.expected_brand / expected_casting / expected_series / expected_variant / expected_pricing_keyword`",
        "- `failure_categories`",
        "- `evidence.expected_decisions[]` accept/reject for each evidence row",
        "- `review_status=labeled` only after the above are reviewed",
        "",
    ]

    for case in cases:
        lines.extend(_case_markdown(case, dataset_root=dataset_root))

    markdown_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def _case_markdown(case: dict[str, Any], *, dataset_root: Path) -> list[str]:
    frame_path = _frame_path(case, dataset_root)
    candidates = case.get("recognition", {}).get("raw_candidates", [])
    evidence = case.get("evidence", {})
    active = evidence.get("active", [])
    sold = evidence.get("sold", [])
    variants = _variants_by_id(case)
    lines = [
        f"## {case['case_id']}",
        "",
        f"![frame]({frame_path})",
        "",
        f"- Review status: `{case.get('review_status')}`",
        f"- Label confidence: `{case.get('label_confidence')}`",
        f"- Active evidence rows: {len(active)}",
        f"- Sold evidence rows: {len(sold)}",
        "",
        "### Recognition candidates",
        "",
        "| Rank | Confidence | Candidate |",
        "|---:|---:|---|",
    ]
    for candidate in candidates[:5]:
        confidence = candidate.get("confidence")
        confidence_text = "" if confidence is None else f"{float(confidence):.2%}"
        lines.append(
            "| "
            f"{candidate.get('rank', '')} | "
            f"{confidence_text} | "
            f"{_md(candidate.get('display_name', ''))} |"
        )
    if not candidates:
        lines.append("|  |  | No candidate |")

    lines.extend(
        [
            "",
            "### Variant snapshots",
            "",
            "| Variant | Status | Selected candidate | Pricing keyword | Timings ms |",
            "|---|---|---|---|---|",
        ]
    )
    for variant_id in VARIANT_ORDER:
        snapshot = variants.get(variant_id, {})
        lines.append(
            "| "
            f"{variant_id} | "
            f"{snapshot.get('status', '')} | "
            f"{_md(snapshot.get('selected_candidate_name', ''))} | "
            f"`{_md(snapshot.get('selected_pricing_keyword', ''))}` | "
            f"`{json.dumps(snapshot.get('timings_ms', {}), sort_keys=True)}` |"
        )

    lines.extend(
        [
            "",
            "### Active evidence sample",
            "",
            "| Rank | Evidence ID | Price | Title |",
            "|---:|---|---:|---|",
        ]
    )
    for row in active[:8]:
        amount = row.get("amount")
        price = "" if amount is None else f"${amount}"
        lines.append(
            "| "
            f"{row.get('provider_rank', '')} | "
            f"`{_md(row.get('evidence_id', ''))}` | "
            f"{price} | "
            f"{_md(row.get('title', ''))} |"
        )
    if not active:
        lines.append("|  |  |  | No active evidence |")

    lines.extend(
        [
            "",
            "### Human label template",
            "",
            "```yaml",
            "review_status: labeled | excluded",
            "label_confidence: confirmed | probable | ambiguous",
            "recognition.expected_candidate:",
            "identity.expected_brand:",
            "identity.expected_year:",
            "identity.expected_casting:",
            "identity.expected_series:",
            "identity.expected_variant:",
            "identity.expected_pricing_keyword:",
            "identity.critical_tokens: []",
            "failure_categories: []",
            "valuation.eligible:",
            "valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null",
            "label_notes:",
            "```",
            "",
        ]
    )
    return lines


def _variants_by_id(case: dict[str, Any]) -> dict[str, dict[str, Any]]:
    variants: dict[str, dict[str, Any]] = {}
    for snapshot in case.get("variant_snapshots", []):
        variant_id = snapshot.get("variant_id") or snapshot.get("mode")
        if isinstance(variant_id, str):
            variants[variant_id] = snapshot
    return variants


def _variant_keyword(variants: dict[str, dict[str, Any]], variant_id: str) -> str:
    value = variants.get(variant_id, {}).get("selected_pricing_keyword")
    return value if isinstance(value, str) else ""


_TOKEN_PATTERN = re.compile(r"[a-z0-9']+")
_COLOR_TOKENS = {
    "black",
    "blue",
    "brown",
    "gold",
    "gray",
    "green",
    "grey",
    "orange",
    "pink",
    "purple",
    "red",
    "silver",
    "white",
    "yellow",
}
_MARKETPLACE_OR_PAGE_NOISE = {
    "amazon",
    "com",
    "contemporary",
    "collection",
    "ebay",
    "etsy",
    "fandom",
    "for",
    "free",
    "ireland",
    "manufacture",
    "mercari",
    "sale",
    "shipping",
    "shop",
    "store",
    "updated",
}
_MULTIPACK_TOKENS = {"bundle", "case", "lot", "lots", "pack", "set"}
_CUSTOM_MODIFIED_TOKENS = {
    "custom",
    "customized",
    "modified",
    "repaint",
    "restored",
    "unspun",
    "un",
    "spun",
}
_DAMAGED_PACKAGING_TOKENS = {"bent", "cracked", "damaged", "loose", "open", "opened"}
_LOOSE_OR_OPENED_TOKENS = {"loose", "open", "opened"}
_GENERIC_IDENTITY_TOKENS = {
    "card",
    "carded",
    "car",
    "cars",
    "diecast",
    "hot",
    "model",
    "new",
    "toy",
    "trucks",
    "vehicle",
    "vehicles",
    "wheels",
}
_YEAR_PATTERN = re.compile(r"\b(?:19|20)\d{2}\b")
_HIGH_SIGNAL_SERIES_OR_VARIANT_TOKENS = {
    "boulevard",
    "car",
    "culture",
    "chase",
    "fast",
    "furious",
    "mainline",
    "premium",
    "rlc",
    "super",
    "t",
    "th",
    "treasure",
    "hunt",
    "zamac",
}
_DIGITAL_OR_REDEMPTION_TOKENS = {
    "digital",
    "nft",
    "physical",
    "redeemable",
    "redemption",
}
_ACCESSORY_OR_PLAYSET_TOKENS = {
    "accessory",
    "case",
    "display",
    "launcher",
    "playset",
    "protector",
    "track",
}
_HIGH_PRICE_SUPPORT_TOKENS = {
    "chase",
    "convention",
    "limited",
    "premium",
    "rlc",
    "sth",
    "super",
    "treasure",
    "hunt",
}


def _infer_case_failure_categories(
    case: dict[str, Any],
    *,
    selected_keyword: str,
    variant_id: str,
) -> list[str]:
    identity = case.get("identity", {})
    expected_keyword = _clean(identity.get("expected_pricing_keyword"))
    expected_casting = _clean(identity.get("expected_casting"))
    expected_series = _clean(identity.get("expected_series"))
    expected_variant = _clean(identity.get("expected_variant"))
    expected_candidate = _clean(case.get("recognition", {}).get("expected_candidate"))
    selected_snapshot = _variants_by_id(case).get(variant_id, {})
    selected_candidate = _clean(selected_snapshot.get("selected_candidate_name"))
    expected_tokens = _tokens(expected_keyword)
    selected_tokens = _tokens(selected_keyword)
    selected_text_tokens = _tokens(f"{selected_keyword} {selected_candidate}")
    expected_core = _core_tokens(expected_casting or expected_keyword)
    categories: list[str] = []

    if selected_tokens & _MARKETPLACE_OR_PAGE_NOISE:
        categories.append("marketplace_wrapper_pollution")

    if not selected_keyword or not selected_tokens:
        categories.append("casting_token_loss")
    elif expected_core:
        missing_core = expected_core - selected_text_tokens
        if len(missing_core) >= max(1, len(expected_core) // 2):
            categories.append("casting_token_loss")
        if missing_core and _has_wrong_casting_signal(
            expected_core=expected_core,
            selected_tokens=selected_text_tokens,
        ):
            categories.append("wrong_casting")

    if _years(expected_keyword) != _years(selected_keyword) and (
        _years(expected_keyword) or _years(selected_keyword)
    ):
        categories.append("year_mismatch")

    expected_series_tokens = _tokens(expected_series)
    if expected_series_tokens and not expected_series_tokens.issubset(selected_text_tokens):
        categories.append("series_mismatch")

    expected_variant_tokens = _tokens(expected_variant)
    selected_color_tokens = selected_text_tokens & _COLOR_TOKENS
    expected_color_tokens = (expected_tokens | expected_variant_tokens) & _COLOR_TOKENS
    if expected_color_tokens and not expected_color_tokens.issubset(selected_color_tokens):
        categories.append("color_variant_mismatch")

    if _premium_mainline_mismatch(expected_tokens, selected_text_tokens):
        categories.append("mainline_premium_mismatch")

    if _sth_treasure_mismatch(expected_tokens, selected_text_tokens):
        categories.append("sth_th_contamination")

    if (selected_text_tokens & _MULTIPACK_TOKENS) - (expected_tokens & _MULTIPACK_TOKENS):
        categories.append("lot_or_multipack")

    if (selected_text_tokens & _CUSTOM_MODIFIED_TOKENS) - (
        expected_tokens & _CUSTOM_MODIFIED_TOKENS
    ):
        categories.append("custom_or_modified")

    if selected_text_tokens & _DAMAGED_PACKAGING_TOKENS:
        categories.append("damaged_packaging")

    raw_candidates = case.get("recognition", {}).get("raw_candidates", [])
    if raw_candidates:
        first_candidate = _clean(raw_candidates[0].get("display_name"))
        if not _candidate_matches_expected(
            first_candidate,
            expected_candidate=expected_candidate,
            expected_keyword=expected_keyword,
            expected_casting=expected_casting,
        ):
            if any(
                _candidate_matches_expected(
                    _clean(candidate.get("display_name")),
                    expected_candidate=expected_candidate,
                    expected_keyword=expected_keyword,
                    expected_casting=expected_casting,
                )
                for candidate in raw_candidates[1:3]
            ):
                categories.append("top1_wrong_top3_correct")
            else:
                categories.append("all_candidates_wrong")

    error_code = _clean(selected_snapshot.get("error_code")).casefold()
    if "timeout" in error_code:
        categories.append("provider_timeout")
    if (
        selected_snapshot.get("active_evidence_count") == 0
        and selected_snapshot.get("sold_evidence_count") == 0
    ) or "zero" in error_code:
        categories.append("sold_zero_result")

    if (
        expected_core
        and expected_core.issubset(selected_text_tokens)
        and (
            "series_mismatch" in categories
            or "color_variant_mismatch" in categories
            or "mainline_premium_mismatch" in categories
            or "sth_th_contamination" in categories
        )
    ):
        categories.append("ambiguous_variant")

    if not categories and selected_tokens != expected_tokens:
        categories.append("ambiguous_variant")

    return [
        category
        for category in ALLOWED_FAILURE_CATEGORIES
        if category in set(categories)
    ]


def _tokens(value: str) -> set[str]:
    return set(_TOKEN_PATTERN.findall(_clean(value).casefold()))


def _core_tokens(value: str) -> set[str]:
    return _tokens(value) - _GENERIC_IDENTITY_TOKENS - _MARKETPLACE_OR_PAGE_NOISE


def _infer_evidence_decision(
    *,
    case: dict[str, Any],
    evidence_row: dict[str, Any],
    strictness: str,
) -> tuple[dict[str, Any], tuple[str, ...]]:
    if strictness not in EVIDENCE_DECISION_STRICTNESS:
        raise ValueError(f"unsupported evidence decision strictness: {strictness}")

    identity = case.get("identity", {})
    expected_brand = _clean(identity.get("expected_brand"))
    expected_casting = _clean(identity.get("expected_casting"))
    expected_series = _clean(identity.get("expected_series"))
    expected_variant = _clean(identity.get("expected_variant"))
    expected_keyword = _clean(identity.get("expected_pricing_keyword"))
    title = _clean(evidence_row.get("title"))

    title_tokens = _tokens(title)
    expected_tokens = _tokens(expected_keyword)
    expected_brand_tokens = _core_tokens(expected_brand)
    casting_tokens = _core_tokens(expected_casting)
    series_tokens = _core_tokens(expected_series)
    variant_tokens = _core_tokens(expected_variant)
    expected_color_tokens = (expected_tokens | variant_tokens) & _COLOR_TOKENS
    title_color_tokens = title_tokens & _COLOR_TOKENS

    reasons: list[str] = []
    risk_flags: list[str] = [f"identity_derived_{strictness}"]

    if not title_tokens:
        _append_unique(reasons, "wrong_casting")
        _append_unique(risk_flags, "empty_listing_title")

    if expected_brand_tokens and not expected_brand_tokens.issubset(title_tokens):
        _append_unique(reasons, "wrong_casting")
        _append_unique(risk_flags, "missing_expected_brand")

    if casting_tokens:
        casting_overlap = casting_tokens & title_tokens
        casting_recall = _safe_ratio(len(casting_overlap), len(casting_tokens))
        minimum_overlap = min(2, len(casting_tokens)) if strictness == "strict" else 1
        minimum_recall = 0.75 if strictness == "strict" else 0.60
        if casting_recall < minimum_recall or len(casting_overlap) < minimum_overlap:
            _append_unique(reasons, "wrong_casting")
            _append_unique(
                risk_flags,
                f"casting_recall_below_{strictness}:{casting_recall:.2f}",
            )
    elif expected_tokens:
        expected_core = _core_tokens(expected_keyword)
        expected_overlap = expected_core & title_tokens
        expected_recall = _safe_ratio(len(expected_overlap), len(expected_core))
        minimum_recall = 0.65 if strictness == "strict" else 0.55
        if expected_core and expected_recall < minimum_recall:
            _append_unique(reasons, "wrong_casting")
            _append_unique(
                risk_flags,
                f"keyword_recall_below_{strictness}:{expected_recall:.2f}",
            )

    if expected_color_tokens:
        if title_color_tokens and not expected_color_tokens.issubset(title_color_tokens):
            _append_unique(reasons, "color_variant_mismatch")
            _append_unique(risk_flags, "conflicting_color")
        elif (
            strictness == "strict"
            and not expected_color_tokens.issubset(title_tokens)
        ):
            _append_unique(reasons, "color_variant_mismatch")
            _append_unique(risk_flags, "missing_expected_color")
        elif not expected_color_tokens.issubset(title_tokens):
            _append_unique(risk_flags, "missing_expected_color")

    if series_tokens and not _series_or_variant_match(
        expected_tokens=series_tokens,
        title_tokens=title_tokens,
        strictness=strictness,
    ):
        _append_unique(risk_flags, "missing_expected_series")
        if strictness == "strict":
            _append_unique(reasons, "series_mismatch")

    if variant_tokens and not _series_or_variant_match(
        expected_tokens=variant_tokens,
        title_tokens=title_tokens,
        strictness=strictness,
    ):
        _append_unique(risk_flags, "missing_expected_variant")
        category = _variant_mismatch_category(variant_tokens)
        if strictness == "strict" or category in {
            "sth_th_contamination",
            "mainline_premium_mismatch",
        }:
            _append_unique(reasons, category)

    expected_years = _years(f"{identity.get('expected_year') or ''} {expected_keyword}")
    title_years = _years(title)
    if expected_years and title_years and not (expected_years & title_years):
        _append_unique(reasons, "year_mismatch")
        _append_unique(risk_flags, "conflicting_year")

    if _sth_treasure_mismatch(expected_tokens, title_tokens):
        _append_unique(reasons, "sth_th_contamination")
        _append_unique(risk_flags, "treasure_hunt_signal_mismatch")

    if _premium_mainline_mismatch(expected_tokens, title_tokens):
        _append_unique(reasons, "mainline_premium_mismatch")
        _append_unique(risk_flags, "premium_mainline_signal_mismatch")

    if (title_tokens & _MULTIPACK_TOKENS) - (expected_tokens & _MULTIPACK_TOKENS):
        _append_unique(reasons, "lot_or_multipack")
        _append_unique(risk_flags, "lot_or_multipack_title")

    if (title_tokens & _CUSTOM_MODIFIED_TOKENS) - (
        expected_tokens & _CUSTOM_MODIFIED_TOKENS
    ):
        _append_unique(reasons, "custom_or_modified")
        _append_unique(risk_flags, "custom_or_modified_title")

    if title_tokens & _LOOSE_OR_OPENED_TOKENS:
        _append_unique(reasons, "loose_carded_mismatch")
        _append_unique(risk_flags, "loose_or_opened_title")
    elif title_tokens & (_DAMAGED_PACKAGING_TOKENS - _LOOSE_OR_OPENED_TOKENS):
        _append_unique(reasons, "damaged_packaging")
        _append_unique(risk_flags, "damaged_packaging_title")

    if title_tokens & _DIGITAL_OR_REDEMPTION_TOKENS:
        _append_unique(reasons, "ambiguous_variant")
        _append_unique(risk_flags, "digital_or_redemption_listing")

    if title_tokens & _ACCESSORY_OR_PLAYSET_TOKENS:
        _append_unique(reasons, "wrong_casting")
        _append_unique(risk_flags, "accessory_or_playset_title")

    amount = _decimal_amount(evidence_row.get("amount"))
    if (
        amount is not None
        and amount >= 100
        and not ((expected_tokens | title_tokens) & _HIGH_PRICE_SUPPORT_TOKENS)
    ):
        _append_unique(risk_flags, "high_price_outlier_without_supporting_signal")

    accepted = not reasons
    if accepted:
        risk_flags = [
            f"identity_derived_{strictness}",
            f"accepted_{strictness}_identity_match",
            *[
                flag
                for flag in risk_flags
                if flag != f"identity_derived_{strictness}"
            ],
        ]
    else:
        _append_unique(risk_flags, f"rejected_{strictness}_identity_match")

    decision = {
        "evidence_id": _clean(evidence_row.get("evidence_id")),
        "expected_accepted": accepted,
        "expected_rejection_reasons": reasons,
        "expected_risk_flags": risk_flags,
    }
    categories = tuple(reason for reason in reasons if reason in ALLOWED_FAILURE_CATEGORIES)
    return decision, categories


def _series_or_variant_match(
    *,
    expected_tokens: set[str],
    title_tokens: set[str],
    strictness: str,
) -> bool:
    if not expected_tokens:
        return True
    overlap = expected_tokens & title_tokens
    high_signal = expected_tokens & _HIGH_SIGNAL_SERIES_OR_VARIANT_TOKENS
    if high_signal and not high_signal.issubset(title_tokens):
        return strictness == "balanced" and bool(high_signal & title_tokens)
    if len(expected_tokens) <= 2:
        return expected_tokens.issubset(title_tokens)
    minimum_recall = 0.75 if strictness == "strict" else 0.50
    return _safe_ratio(len(overlap), len(expected_tokens)) >= minimum_recall


def _variant_mismatch_category(variant_tokens: set[str]) -> str:
    if variant_tokens & {"super", "treasure", "hunt", "sth", "t", "th"}:
        return "sth_th_contamination"
    if variant_tokens & {"premium", "mainline"}:
        return "mainline_premium_mismatch"
    if variant_tokens & _COLOR_TOKENS:
        return "color_variant_mismatch"
    return "ambiguous_variant"


def _safe_ratio(numerator: int, denominator: int) -> float:
    if denominator <= 0:
        return 0.0
    return numerator / denominator


def _append_unique(values: list[str], value: str) -> None:
    if value not in values:
        values.append(value)


def _decimal_amount(value: Any) -> float | None:
    try:
        cleaned = re.sub(r"[^0-9.]", "", str(value or ""))
        return float(cleaned) if cleaned else None
    except ValueError:
        return None


def _years(value: str) -> set[str]:
    return set(_YEAR_PATTERN.findall(value))


def _has_wrong_casting_signal(
    *,
    expected_core: set[str],
    selected_tokens: set[str],
) -> bool:
    selected_core = selected_tokens - _GENERIC_IDENTITY_TOKENS
    if not selected_core:
        return False
    overlap = len(expected_core & selected_core) / max(1, len(expected_core))
    return overlap < 0.5


def _premium_mainline_mismatch(
    expected_tokens: set[str],
    selected_tokens: set[str],
) -> bool:
    watched = {"mainline", "premium"}
    return bool((expected_tokens ^ selected_tokens) & watched)


def _sth_treasure_mismatch(
    expected_tokens: set[str],
    selected_tokens: set[str],
) -> bool:
    terms = {"sth", "super", "treasure", "hunt", "t", "th"}
    return bool((expected_tokens ^ selected_tokens) & terms)


def _candidate_matches_expected(
    value: str,
    *,
    expected_candidate: str,
    expected_keyword: str,
    expected_casting: str,
) -> bool:
    candidate_tokens = _tokens(value)
    expected_basis = _core_tokens(expected_candidate or expected_keyword)
    casting_basis = _core_tokens(expected_casting)
    if casting_basis and casting_basis.issubset(candidate_tokens):
        return True
    if not expected_basis:
        return False
    overlap = len(candidate_tokens & expected_basis) / max(1, len(expected_basis))
    return overlap >= 0.62


def _append_label_note(existing: Any, note: str) -> str:
    current = _clean(existing)
    if not current:
        return note
    if note in current:
        return current
    return f"{current} {note}"


def _frame_path(case: dict[str, Any], dataset_root: Path) -> Path:
    frame_path = case.get("visual_reference", {}).get("frame_path", "")
    return dataset_root / frame_path


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _case_path_from_manifest_entry(dataset_root: Path, entry: Any) -> Path:
    if isinstance(entry, str):
        return dataset_root / entry
    if isinstance(entry, dict) and isinstance(entry.get("path"), str):
        return dataset_root / entry["path"]
    raise ValueError("manifest case entry must be a path string or object with path")


def _case_id_from_manifest_entry(entry: Any) -> str:
    if isinstance(entry, dict) and isinstance(entry.get("case_id"), str):
        return entry["case_id"]
    path = entry.get("path") if isinstance(entry, dict) else entry
    if isinstance(path, str):
        return Path(path).stem
    raise ValueError("manifest case entry must include case_id or path")


def _apply_identity_row(
    case: dict[str, Any],
    row: dict[str, Any],
    *,
    default_label_confidence: str,
) -> None:
    confidence = _clean(row.get("human_label_confidence")) or default_label_confidence
    if confidence not in ALLOWED_LABEL_CONFIDENCE:
        raise ValueError(f"case {case['case_id']} invalid human_label_confidence: {confidence}")
    expected_candidate = _required_label(row, "human_expected_candidate", case["case_id"])
    expected_brand = _required_label(row, "human_expected_brand", case["case_id"])
    expected_casting = _required_label(row, "human_expected_casting", case["case_id"])
    expected_pricing_keyword = _required_label(
        row,
        "human_expected_pricing_keyword",
        case["case_id"],
    )
    failure_categories = _parse_failure_categories(
        _clean(row.get("human_failure_categories")),
        case_id=case["case_id"],
    )
    notes = _clean(row.get("human_notes"))
    case["label_confidence"] = confidence
    case["review_status"] = "pending_human_label"
    case["label_notes"] = (
        notes
        or "Human identity label imported from labeling queue workbook; evidence decisions still pending."
    )
    case["failure_categories"] = failure_categories
    case["recognition"]["expected_candidate"] = expected_candidate
    case["identity"] = {
        "expected_brand": expected_brand,
        "expected_year": case.get("identity", {}).get("expected_year"),
        "expected_casting": expected_casting,
        "expected_series": _clean(row.get("human_expected_series")) or None,
        "expected_variant": _clean(row.get("human_expected_variant")) or None,
        "expected_pricing_keyword": expected_pricing_keyword,
        "critical_tokens": _critical_tokens(expected_pricing_keyword),
    }


def _exclude_case(case: dict[str, Any]) -> None:
    case["review_status"] = "excluded"
    case["label_confidence"] = "ambiguous"
    case["label_notes"] = "Excluded from evaluation per human instruction; early collection case not included in labeled dataset."
    case["failure_categories"] = []
    case["recognition"]["expected_candidate"] = None
    case["identity"] = {
        "expected_brand": None,
        "expected_year": None,
        "expected_casting": None,
        "expected_series": None,
        "expected_variant": None,
        "expected_pricing_keyword": None,
        "critical_tokens": [],
    }
    case["valuation"]["eligible"] = False
    case["valuation"]["expected_evidence_kind"] = None
    if case.get("visual_reference") is not None:
        case["visual_reference"]["review_status"] = "excluded"


def _parse_failure_categories(raw: str, *, case_id: str) -> list[str]:
    if not raw:
        return []
    categories = [
        part.strip()
        for part in raw.replace(";", ",").split(",")
        if part.strip()
    ]
    unknown = sorted(set(categories) - ALLOWED_FAILURE_CATEGORIES)
    if unknown:
        raise ValueError(f"case {case_id} has unknown failure categories: {unknown}")
    return categories


def _required_label(row: dict[str, Any], key: str, case_id: str) -> str:
    value = _clean(row.get(key))
    if not value:
        raise ValueError(f"case {case_id} missing required label: {key}")
    return value


def _critical_tokens(pricing_keyword: str) -> list[str]:
    seen: set[str] = set()
    tokens: list[str] = []
    for token in re.findall(r"[a-z0-9']+", pricing_keyword.lower()):
        if token not in seen:
            seen.add(token)
            tokens.append(token)
    return tokens


def _clean(value: Any) -> str:
    return str(value or "").strip()


def _read_xlsx_rows(workbook_path: Path) -> list[dict[str, Any]]:
    with zipfile.ZipFile(workbook_path) as archive:
        shared_strings = _read_shared_strings(archive)
        sheet_path = _first_sheet_path(archive)
        root = ElementTree.fromstring(archive.read(sheet_path))
    namespace = {"x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    rows: list[list[Any]] = []
    for row in root.findall(".//x:sheetData/x:row", namespace):
        values: dict[int, Any] = {}
        max_column = 0
        for cell in row.findall("x:c", namespace):
            ref = cell.attrib.get("r", "")
            column_index = _column_index(ref)
            max_column = max(max_column, column_index)
            values[column_index] = _cell_value(cell, shared_strings)
        rows.append([values.get(index, "") for index in range(1, max_column + 1)])
    if not rows:
        return []
    headers = [str(value or "").strip() for value in rows[0]]
    result: list[dict[str, Any]] = []
    for row in rows[1:]:
        if not any(str(value or "").strip() for value in row):
            continue
        result.append(
            {
                headers[index]: row[index] if index < len(row) else ""
                for index in range(len(headers))
                if headers[index]
            }
        )
    return result


def _write_simple_xlsx(
    workbook_path: Path,
    *,
    sheet_name: str,
    headers: list[str],
    rows: list[list[Any]],
) -> None:
    workbook_path.parent.mkdir(parents=True, exist_ok=True)
    sheet_xml = _sheet_xml(headers=headers, rows=rows)
    with zipfile.ZipFile(workbook_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            "[Content_Types].xml",
            """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
  <Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
  <Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
</Types>""",
        )
        archive.writestr(
            "_rels/.rels",
            """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>""",
        )
        archive.writestr(
            "xl/workbook.xml",
            f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <sheets>
    <sheet name="{escape(sheet_name)}" sheetId="1" r:id="rId1"/>
  </sheets>
</workbook>""",
        )
        archive.writestr(
            "xl/_rels/workbook.xml.rels",
            """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>""",
        )
        archive.writestr(
            "xl/styles.xml",
            """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <fonts count="1"><font><sz val="11"/><name val="Calibri"/></font></fonts>
  <fills count="1"><fill><patternFill patternType="none"/></fill></fills>
  <borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>
  <cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
  <cellXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/></cellXfs>
</styleSheet>""",
        )
        archive.writestr("xl/worksheets/sheet1.xml", sheet_xml)


def _sheet_xml(*, headers: list[str], rows: list[list[Any]]) -> str:
    all_rows = [headers, *rows]
    xml_rows = []
    for row_index, values in enumerate(all_rows, start=1):
        cells = []
        for column_index, value in enumerate(values, start=1):
            cell_ref = f"{_column_letter(column_index)}{row_index}"
            cell_text = escape(str(value or ""))
            cells.append(
                f'<c r="{cell_ref}" t="inlineStr"><is><t>{cell_text}</t></is></c>'
            )
        xml_rows.append(f'<row r="{row_index}">{"".join(cells)}</row>')
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">\n'
        '  <sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>\n'
        f'  <dimension ref="A1:{_column_letter(len(headers))}{len(all_rows)}"/>\n'
        '  <sheetData>\n'
        f'    {"".join(xml_rows)}\n'
        '  </sheetData>\n'
        '</worksheet>'
    )


def _read_shared_strings(archive: zipfile.ZipFile) -> list[str]:
    try:
        root = ElementTree.fromstring(archive.read("xl/sharedStrings.xml"))
    except KeyError:
        return []
    namespace = {"x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    strings: list[str] = []
    for item in root.findall("x:si", namespace):
        strings.append("".join(node.text or "" for node in item.findall(".//x:t", namespace)))
    return strings


def _first_sheet_path(archive: zipfile.ZipFile) -> str:
    workbook = ElementTree.fromstring(archive.read("xl/workbook.xml"))
    relationships = ElementTree.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
    workbook_ns = {"x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    rel_ns = {"r": "http://schemas.openxmlformats.org/package/2006/relationships"}
    first_sheet = workbook.find(".//x:sheets/x:sheet", workbook_ns)
    if first_sheet is None:
        raise ValueError("workbook has no sheets")
    relationship_id = first_sheet.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]
    for relationship in relationships.findall("r:Relationship", rel_ns):
        if relationship.attrib.get("Id") == relationship_id:
            target = relationship.attrib["Target"]
            return f"xl/{target}" if not target.startswith("/") else target.lstrip("/")
    raise ValueError("workbook first sheet relationship not found")


def _cell_value(cell: ElementTree.Element, shared_strings: list[str]) -> Any:
    namespace = {"x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    cell_type = cell.attrib.get("t")
    if cell_type == "inlineStr":
        return "".join(node.text or "" for node in cell.findall(".//x:t", namespace))
    value = cell.find("x:v", namespace)
    if value is None or value.text is None:
        return ""
    if cell_type == "s":
        return shared_strings[int(value.text)]
    return value.text


def _column_index(cell_ref: str) -> int:
    letters = "".join(char for char in cell_ref if char.isalpha())
    result = 0
    for char in letters:
        result = result * 26 + ord(char.upper()) - ord("A") + 1
    return result


def _column_letter(index: int) -> str:
    letters = ""
    while index:
        index, remainder = divmod(index - 1, 26)
        letters = chr(ord("A") + remainder) + letters
    return letters


def _md(value: Any) -> str:
    return str(value or "").replace("|", "\\|").replace("\n", " ")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Export a human-labeling queue for real noisy scan cases."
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
    parser.add_argument(
        "--export-evidence-queue",
        action="store_true",
        help="Export active/sold evidence rows for human accept/reject labeling.",
    )
    parser.add_argument(
        "--infer-failure-categories",
        action="store_true",
        help="Infer case failure categories from human expected keyword vs selected pricing keyword.",
    )
    parser.add_argument(
        "--infer-evidence-decisions-from-identity",
        action="store_true",
        help=(
            "Infer evidence.expected_decisions by strictly comparing each listing "
            "title against human expected identity fields."
        ),
    )
    parser.add_argument(
        "--compare-evidence-decision-strictness",
        action="store_true",
        help="Compare strict vs balanced identity-derived evidence decisions without modifying cases.",
    )
    parser.add_argument(
        "--audit-balanced-acceptance",
        action="store_true",
        help="Audit strict-rejected/balanced-accepted rows from the strictness comparison CSV.",
    )
    parser.add_argument(
        "--comparison-csv",
        type=Path,
        default=(
            DEFAULT_EVIDENCE_COMPARISON_OUTPUT_DIR
            / "evidence-decision-strictness-comparison.csv"
        ),
        help="Comparison CSV to audit when --audit-balanced-acceptance is set.",
    )
    parser.add_argument(
        "--evidence-decision-strictness",
        default="strict",
        choices=sorted(EVIDENCE_DECISION_STRICTNESS),
        help="Strictness to use when writing identity-derived evidence decisions.",
    )
    parser.add_argument(
        "--failure-category-variant",
        default="deterministic",
        choices=VARIANT_ORDER,
        help="Variant snapshot whose selected_pricing_keyword should be compared.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Do not write inferred failure categories to case files.",
    )
    parser.add_argument(
        "--apply-labels-from-xlsx",
        type=Path,
        default=None,
        help="Apply human identity labels from an XLSX labeling queue.",
    )
    parser.add_argument(
        "--exclude-case-id",
        action="append",
        default=[],
        help="Case ID to mark as excluded when applying labels.",
    )
    parser.add_argument(
        "--default-label-confidence",
        default="confirmed",
        choices=sorted(ALLOWED_LABEL_CONFIDENCE),
    )
    args = parser.parse_args()
    if args.infer_evidence_decisions_from_identity:
        result = infer_evidence_decisions_from_human_identity(
            manifest_path=args.manifest,
            strictness=args.evidence_decision_strictness,
            write=not args.dry_run,
        )
        print(
            json.dumps(
                {
                    "accepted_count": result.accepted_count,
                    "case_failure_category_counts": result.case_failure_category_counts,
                    "dry_run": args.dry_run,
                    "evidence_row_count": result.evidence_row_count,
                    "reason_counts": result.reason_counts,
                    "rejected_count": result.rejected_count,
                    "risk_flag_counts": result.risk_flag_counts,
                    "skipped_case_count": result.skipped_case_count,
                    "strictness": result.strictness,
                    "updated_case_count": result.updated_case_count,
                },
                indent=2,
                sort_keys=True,
            )
        )
        return
    if args.compare_evidence_decision_strictness:
        result = compare_evidence_decision_strictness(
            manifest_path=args.manifest,
            output_dir=args.output_dir,
        )
        print(
            json.dumps(
                {
                    "balanced": result.summary["balanced"],
                    "csv_path": str(result.csv_path),
                    "delta": result.summary["delta"],
                    "json_path": str(result.json_path),
                    "markdown_path": str(result.markdown_path),
                    "strict": result.summary["strict"],
                },
                indent=2,
                sort_keys=True,
            )
        )
        return
    if args.audit_balanced_acceptance:
        result = audit_balanced_acceptance(
            comparison_csv_path=args.comparison_csv,
            output_dir=args.output_dir,
        )
        print(
            json.dumps(
                {
                    "csv_path": str(result.csv_path),
                    "json_path": str(result.json_path),
                    "markdown_path": str(result.markdown_path),
                    "summary": {
                        "balanced_only_row_count": result.summary[
                            "balanced_only_row_count"
                        ],
                        "case_count": result.summary["case_count"],
                        "price_summary": result.summary["price_summary"],
                        "recommendation": result.summary["recommendation"],
                    },
                },
                indent=2,
                sort_keys=True,
            )
        )
        return
    if args.infer_failure_categories:
        result = infer_failure_categories_from_identity_diff(
            manifest_path=args.manifest,
            variant_id=args.failure_category_variant,
            write=not args.dry_run,
        )
        print(
            json.dumps(
                {
                    "category_counts": result.category_counts,
                    "case_categories": {
                        case_id: list(categories)
                        for case_id, categories in result.case_categories.items()
                    },
                    "dry_run": args.dry_run,
                    "skipped_case_count": result.skipped_case_count,
                    "updated_case_count": result.updated_case_count,
                    "variant_id": result.variant_id,
                },
                indent=2,
                sort_keys=True,
            )
        )
        return
    if args.export_evidence_queue:
        result = export_evidence_labeling_queue(
            manifest_path=args.manifest,
            output_dir=args.output_dir,
        )
        print(
            json.dumps(
                {
                    "case_count": result.case_count,
                    "cases_without_evidence": list(result.cases_without_evidence),
                    "csv_path": str(result.csv_path),
                    "evidence_row_count": result.evidence_row_count,
                    "markdown_path": str(result.markdown_path),
                    "summary_path": str(result.summary_path),
                    "xlsx_path": str(result.xlsx_path),
                },
                indent=2,
                sort_keys=True,
            )
        )
        return
    if args.apply_labels_from_xlsx is not None:
        result = apply_labeling_workbook(
            manifest_path=args.manifest,
            workbook_path=args.apply_labels_from_xlsx,
            excluded_case_ids=set(args.exclude_case_id),
            default_label_confidence=args.default_label_confidence,
        )
        print(
            json.dumps(
                {
                    "applied_case_count": result.applied_case_count,
                    "default_label_confidence": result.default_label_confidence,
                    "excluded_case_count": result.excluded_case_count,
                    "missing_manifest_case_ids": list(result.missing_manifest_case_ids),
                    "workbook_path": str(result.workbook_path),
                },
                indent=2,
                sort_keys=True,
            )
        )
        return
    result = export_labeling_queue(
        manifest_path=args.manifest,
        output_dir=args.output_dir,
    )
    print(
        json.dumps(
            {
                "case_count": result.case_count,
                "pending_case_count": result.pending_case_count,
                "csv_path": str(result.csv_path),
                "markdown_path": str(result.markdown_path),
                "summary_path": str(result.summary_path),
                "xlsx_path": str(result.xlsx_path),
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
