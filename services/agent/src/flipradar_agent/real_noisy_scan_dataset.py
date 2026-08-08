from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "real-noisy-scan-v1"
MANIFEST_SCHEMA_VERSION = "real-noisy-scan-manifest-v1"
MIN_CASE_COUNT = 50
TARGET_CASE_COUNT = 120
MIN_FAILURE_CATEGORY_COUNT = 12
METRIC_IMPLEMENTATION_VERSION = "ai-comparison-metrics-v1"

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

LABEL_CONFIDENCE_VALUES = {"confirmed", "probable", "ambiguous"}
CASE_REVIEW_STATUS_VALUES = {"pending_human_label", "labeled", "excluded"}
VISUAL_REVIEW_STATUS_VALUES = {"pending_human_label", "verified", "excluded"}
VARIANT_MODES = {
    "deterministic",
    "identity_ai",
    "identity_conditional_evidence_ai",
    "full_multimodal_verifier",
}
EVIDENCE_KINDS = {"active_listing_proxy", "sold_transaction"}
DATASET_STATUS_VALUES = {
    "collection-in-progress",
    "ready-for-eval",
    "archived",
}
_SENSITIVE_KEY_FRAGMENTS = (
    "api_key",
    "authorization",
    "bearer",
    "secret",
    "session",
    "cookie",
    "payload",
    "image_url",
    "thumbnail_url",
    "base64",
)
_SENSITIVE_KEY_EXACT = {
    "token",
    "tokens",
    "access_token",
    "refresh_token",
    "session_token",
    "api_token",
    "api_tokens",
    "raw_frame",
    "frame_bytes",
    "frame_base64",
    "screenshot",
    "screenshot_base64",
    "staged_frame_url",
}
_SENSITIVE_VALUE_MARKERS = (
    "Bearer ",
    "data:image",
    "api_",
    "sk-",
    "x-api-key",
)


class RealNoisyScanDatasetError(ValueError):
    pass


def validate_dataset(
    manifest_path: Path,
    *,
    enforce_minimum: bool = False,
) -> dict[str, Any]:
    manifest = _load_json(manifest_path, context="manifest")
    manifest_dir = manifest_path.parent
    _validate_manifest(manifest)
    _reject_sensitive_values(manifest, path="manifest")

    cases: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for entry_index, entry in enumerate(manifest.get("cases", []), start=1):
        case_path = _case_path_from_entry(entry, manifest_dir, entry_index)
        case = _load_json(case_path, context=f"case {case_path}")
        _validate_case(case, expected_dataset_version=manifest["dataset_version"])
        _reject_sensitive_values(case, path=f"case {case.get('case_id', case_path)}")
        case_id = case["case_id"]
        if case_id in seen_ids:
            raise RealNoisyScanDatasetError(f"duplicate case_id: {case_id}")
        seen_ids.add(case_id)
        cases.append(case)

    included_cases = [
        case for case in cases if case.get("review_status", "labeled") != "excluded"
    ]
    excluded_case_count = len(cases) - len(included_cases)
    category_counter = Counter(
        category for case in included_cases for category in case["failure_categories"]
    )
    label_counter = Counter(case["label_confidence"] for case in cases)
    strict_errors = _strict_readiness_errors(
        cases=included_cases,
        category_counter=category_counter,
        minimum_case_count=manifest.get("minimum_case_count", MIN_CASE_COUNT),
        minimum_failure_category_count=manifest.get(
            "minimum_failure_category_count",
            MIN_FAILURE_CATEGORY_COUNT,
        ),
    )
    if enforce_minimum and strict_errors:
        raise RealNoisyScanDatasetError("; ".join(strict_errors))

    return {
        "schema_version": MANIFEST_SCHEMA_VERSION,
        "dataset_id": manifest["dataset_id"],
        "dataset_version": manifest["dataset_version"],
        "label_version": manifest["label_version"],
        "metric_implementation_version": manifest.get(
            "metric_implementation_version",
            METRIC_IMPLEMENTATION_VERSION,
        ),
        "status": manifest["status"],
        "manifest_sha256": _sha256_file(manifest_path),
        "case_count": len(cases),
        "included_case_count": len(included_cases),
        "excluded_case_count": excluded_case_count,
        "ordered_case_ids": [case["case_id"] for case in cases],
        "failure_category_count": len(category_counter),
        "failure_categories": dict(sorted(category_counter.items())),
        "label_confidence_counts": dict(sorted(label_counter.items())),
        "minimum_case_count": manifest.get("minimum_case_count", MIN_CASE_COUNT),
        "target_case_count": manifest.get("target_case_count", TARGET_CASE_COUNT),
        "minimum_failure_category_count": manifest.get(
            "minimum_failure_category_count",
            MIN_FAILURE_CATEGORY_COUNT,
        ),
        "strict_ready": not strict_errors,
        "strict_errors": strict_errors,
    }


def _validate_manifest(manifest: Any) -> None:
    if not isinstance(manifest, dict):
        raise RealNoisyScanDatasetError("manifest must be an object")
    allowed = {
        "schema_version",
        "dataset_id",
        "dataset_version",
        "label_version",
        "metric_implementation_version",
        "status",
        "minimum_case_count",
        "target_case_count",
        "minimum_failure_category_count",
        "description",
        "labeling_rules",
        "cases",
    }
    _reject_unknown_fields(manifest, allowed, path="manifest")
    if manifest.get("schema_version") != MANIFEST_SCHEMA_VERSION:
        raise RealNoisyScanDatasetError("manifest has unsupported schema_version")
    _required_string(manifest, "dataset_id", path="manifest")
    _required_string(manifest, "dataset_version", path="manifest")
    _required_string(manifest, "label_version", path="manifest")
    status = manifest.get("status")
    if status not in DATASET_STATUS_VALUES:
        raise RealNoisyScanDatasetError("manifest has invalid status")
    cases = manifest.get("cases")
    if not isinstance(cases, list):
        raise RealNoisyScanDatasetError("manifest cases must be an array")
    for key in (
        "minimum_case_count",
        "target_case_count",
        "minimum_failure_category_count",
    ):
        value = manifest.get(key)
        if value is not None and (
            not isinstance(value, int) or isinstance(value, bool) or value < 0
        ):
            raise RealNoisyScanDatasetError(f"manifest has invalid {key}")


def _validate_case(case: Any, *, expected_dataset_version: str) -> None:
    if not isinstance(case, dict):
        raise RealNoisyScanDatasetError("case must be an object")
    allowed = {
        "schema_version",
        "case_id",
        "dataset_version",
        "source",
        "captured_at",
        "failure_categories",
        "label_confidence",
        "review_status",
        "label_notes",
        "visual_reference",
        "recognition",
        "identity",
        "evidence",
        "valuation",
        "variant_snapshots",
    }
    _reject_unknown_fields(case, allowed, path=f"case {case.get('case_id', '<unknown>')}")
    if case.get("schema_version") != SCHEMA_VERSION:
        raise RealNoisyScanDatasetError("case has unsupported schema_version")
    _required_string(case, "case_id", path="case")
    if case.get("dataset_version") != expected_dataset_version:
        raise RealNoisyScanDatasetError(
            f"case {case['case_id']} dataset_version does not match manifest"
        )
    _required_string(case, "source", path=f"case {case['case_id']}")
    label_confidence = case.get("label_confidence")
    if label_confidence not in LABEL_CONFIDENCE_VALUES:
        raise RealNoisyScanDatasetError(f"case {case['case_id']} invalid label_confidence")
    review_status = case.get("review_status", "labeled")
    if review_status not in CASE_REVIEW_STATUS_VALUES:
        raise RealNoisyScanDatasetError(f"case {case['case_id']} invalid review_status")
    categories = _optional_string_list(
        case,
        "failure_categories",
        path=f"case {case['case_id']}",
    )
    unknown_categories = sorted(set(categories) - ALLOWED_FAILURE_CATEGORIES)
    if unknown_categories:
        raise RealNoisyScanDatasetError(
            f"case {case['case_id']} has unknown failure_categories: {unknown_categories}"
        )
    _validate_visual_reference(case["case_id"], case.get("visual_reference"))
    _validate_recognition(case["case_id"], case.get("recognition"))
    _validate_identity(
        case["case_id"],
        case.get("identity"),
        label_confidence=label_confidence,
    )
    _validate_evidence(
        case["case_id"],
        case.get("evidence"),
        review_status=review_status,
    )
    _validate_valuation(case["case_id"], case.get("valuation"))
    _validate_variant_snapshots(case["case_id"], case.get("variant_snapshots", []))


def _validate_visual_reference(case_id: str, visual_reference: Any) -> None:
    if visual_reference is None:
        return
    if not isinstance(visual_reference, dict):
        raise RealNoisyScanDatasetError(
            f"case {case_id} visual_reference must be an object"
        )
    allowed = {
        "frame_path",
        "sha256",
        "content_type",
        "size_bytes",
        "review_status",
    }
    _reject_unknown_fields(
        visual_reference,
        allowed,
        path=f"case {case_id}.visual_reference",
    )
    frame_path = _required_string(
        visual_reference,
        "frame_path",
        path=f"case {case_id}.visual_reference",
    )
    path = Path(frame_path)
    if path.is_absolute() or ".." in path.parts:
        raise RealNoisyScanDatasetError(
            f"case {case_id} visual_reference.frame_path must be relative"
        )
    sha256 = _required_string(
        visual_reference,
        "sha256",
        path=f"case {case_id}.visual_reference",
    )
    if len(sha256) != 64 or any(char not in "0123456789abcdef" for char in sha256):
        raise RealNoisyScanDatasetError(
            f"case {case_id} visual_reference.sha256 must be lowercase SHA-256"
        )
    content_type = visual_reference.get("content_type")
    if content_type not in {"image/jpeg", "image/webp", "image/png"}:
        raise RealNoisyScanDatasetError(
            f"case {case_id} visual_reference invalid content_type"
        )
    size_bytes = visual_reference.get("size_bytes")
    if not isinstance(size_bytes, int) or isinstance(size_bytes, bool) or size_bytes <= 0:
        raise RealNoisyScanDatasetError(
            f"case {case_id} visual_reference invalid size_bytes"
        )
    review_status = visual_reference.get("review_status")
    if review_status not in VISUAL_REVIEW_STATUS_VALUES:
        raise RealNoisyScanDatasetError(
            f"case {case_id} visual_reference invalid review_status"
        )


def _validate_recognition(case_id: str, recognition: Any) -> None:
    if not isinstance(recognition, dict):
        raise RealNoisyScanDatasetError(f"case {case_id} recognition must be an object")
    allowed = {"raw_candidates", "expected_candidate"}
    _reject_unknown_fields(recognition, allowed, path=f"case {case_id}.recognition")
    candidates = recognition.get("raw_candidates")
    if not isinstance(candidates, list):
        raise RealNoisyScanDatasetError(
            f"case {case_id} recognition.raw_candidates must be an array"
        )
    for index, candidate in enumerate(candidates, start=1):
        if not isinstance(candidate, dict):
            raise RealNoisyScanDatasetError(
                f"case {case_id} recognition candidate {index} must be an object"
            )
        _reject_unknown_fields(
            candidate,
            {"candidate_id", "rank", "display_name", "confidence", "source"},
            path=f"case {case_id}.recognition.raw_candidates[{index}]",
        )
        _required_string(
            candidate,
            "display_name",
            path=f"case {case_id}.recognition.raw_candidates[{index}]",
        )
        confidence = candidate.get("confidence")
        if confidence is not None and not _is_number_between_zero_and_one(confidence):
            raise RealNoisyScanDatasetError(
                f"case {case_id} recognition candidate {index} invalid confidence"
            )
    expected = recognition.get("expected_candidate")
    if expected is not None and (not isinstance(expected, str) or not expected.strip()):
        raise RealNoisyScanDatasetError(
            f"case {case_id} recognition.expected_candidate must be null or string"
        )


def _validate_identity(
    case_id: str,
    identity: Any,
    *,
    label_confidence: str,
) -> None:
    if not isinstance(identity, dict):
        raise RealNoisyScanDatasetError(f"case {case_id} identity must be an object")
    allowed = {
        "expected_brand",
        "expected_year",
        "expected_casting",
        "expected_series",
        "expected_variant",
        "expected_pricing_keyword",
        "critical_tokens",
    }
    _reject_unknown_fields(identity, allowed, path=f"case {case_id}.identity")
    if label_confidence != "ambiguous":
        for key in ("expected_brand", "expected_casting", "expected_pricing_keyword"):
            _required_string(identity, key, path=f"case {case_id}.identity")
    for key in (
        "expected_brand",
        "expected_casting",
        "expected_series",
        "expected_variant",
        "expected_pricing_keyword",
    ):
        value = identity.get(key)
        if value is not None and (not isinstance(value, str) or not value.strip()):
            raise RealNoisyScanDatasetError(f"case {case_id} identity invalid {key}")
    expected_year = identity.get("expected_year")
    if expected_year is not None and (
        not isinstance(expected_year, int) or isinstance(expected_year, bool)
    ):
        raise RealNoisyScanDatasetError(f"case {case_id} identity invalid expected_year")
    critical_tokens = identity.get("critical_tokens", [])
    if not isinstance(critical_tokens, list) or not all(
        isinstance(token, str) and token.strip() for token in critical_tokens
    ):
        raise RealNoisyScanDatasetError(
            f"case {case_id} identity.critical_tokens must be a string array"
        )


def _validate_evidence(
    case_id: str,
    evidence: Any,
    *,
    review_status: str,
) -> None:
    if not isinstance(evidence, dict):
        raise RealNoisyScanDatasetError(f"case {case_id} evidence must be an object")
    allowed = {"active", "sold", "expected_decisions"}
    _reject_unknown_fields(evidence, allowed, path=f"case {case_id}.evidence")
    evidence_ids: set[str] = set()
    for kind in ("active", "sold"):
        rows = evidence.get(kind)
        if not isinstance(rows, list):
            raise RealNoisyScanDatasetError(
                f"case {case_id} evidence.{kind} must be an array"
            )
        for index, row in enumerate(rows, start=1):
            evidence_id = _validate_evidence_row(case_id, kind, index, row)
            if evidence_id in evidence_ids:
                raise RealNoisyScanDatasetError(
                    f"case {case_id} duplicate evidence_id: {evidence_id}"
                )
            evidence_ids.add(evidence_id)
    decisions = evidence.get("expected_decisions")
    if not isinstance(decisions, list):
        raise RealNoisyScanDatasetError(
            f"case {case_id} evidence.expected_decisions must be an array"
        )
    decision_ids: set[str] = set()
    for index, decision in enumerate(decisions, start=1):
        if not isinstance(decision, dict):
            raise RealNoisyScanDatasetError(
                f"case {case_id} evidence decision {index} must be an object"
            )
        _reject_unknown_fields(
            decision,
            {
                "evidence_id",
                "expected_accepted",
                "expected_rejection_reasons",
                "expected_risk_flags",
            },
            path=f"case {case_id}.evidence.expected_decisions[{index}]",
        )
        evidence_id = _required_string(
            decision,
            "evidence_id",
            path=f"case {case_id}.evidence.expected_decisions[{index}]",
        )
        if evidence_id not in evidence_ids:
            raise RealNoisyScanDatasetError(
                f"case {case_id} decision references unknown evidence_id: {evidence_id}"
            )
        if evidence_id in decision_ids:
            raise RealNoisyScanDatasetError(
                f"case {case_id} duplicate decision evidence_id: {evidence_id}"
            )
        decision_ids.add(evidence_id)
        if not isinstance(decision.get("expected_accepted"), bool):
            raise RealNoisyScanDatasetError(
                f"case {case_id} decision {evidence_id} invalid expected_accepted"
            )
        for key in ("expected_rejection_reasons", "expected_risk_flags"):
            value = decision.get(key, [])
            if not isinstance(value, list) or not all(
                isinstance(entry, str) and entry.strip() for entry in value
            ):
                raise RealNoisyScanDatasetError(
                    f"case {case_id} decision {evidence_id} invalid {key}"
                )
    if review_status != "pending_human_label" and evidence_ids != decision_ids:
        missing = sorted(evidence_ids - decision_ids)
        raise RealNoisyScanDatasetError(
            f"case {case_id} evidence rows missing expected_decisions: {missing}"
        )


def _validate_evidence_row(case_id: str, kind: str, index: int, row: Any) -> str:
    if not isinstance(row, dict):
        raise RealNoisyScanDatasetError(
            f"case {case_id} evidence.{kind}[{index}] must be an object"
        )
    _reject_unknown_fields(
        row,
        {
            "evidence_id",
            "title",
            "amount",
            "currency",
            "source",
            "evidence_kind",
            "provider_rank",
        },
        path=f"case {case_id}.evidence.{kind}[{index}]",
    )
    evidence_id = _required_string(
        row,
        "evidence_id",
        path=f"case {case_id}.evidence.{kind}[{index}]",
    )
    _required_string(row, "title", path=f"case {case_id}.evidence.{kind}[{index}]")
    evidence_kind = row.get("evidence_kind")
    expected_kind = "active_listing_proxy" if kind == "active" else "sold_transaction"
    if evidence_kind != expected_kind:
        raise RealNoisyScanDatasetError(
            f"case {case_id} evidence.{kind}[{index}] invalid evidence_kind"
        )
    amount = row.get("amount")
    if amount is not None and not isinstance(amount, str):
        raise RealNoisyScanDatasetError(
            f"case {case_id} evidence.{kind}[{index}] invalid amount"
        )
    currency = row.get("currency")
    if currency is not None and currency != "USD":
        raise RealNoisyScanDatasetError(
            f"case {case_id} evidence.{kind}[{index}] invalid currency"
        )
    provider_rank = row.get("provider_rank")
    if provider_rank is not None and (
        not isinstance(provider_rank, int) or isinstance(provider_rank, bool)
    ):
        raise RealNoisyScanDatasetError(
            f"case {case_id} evidence.{kind}[{index}] invalid provider_rank"
        )
    return evidence_id


def _validate_valuation(case_id: str, valuation: Any) -> None:
    if not isinstance(valuation, dict):
        raise RealNoisyScanDatasetError(f"case {case_id} valuation must be an object")
    _reject_unknown_fields(
        valuation,
        {"eligible", "expected_evidence_kind"},
        path=f"case {case_id}.valuation",
    )
    if not isinstance(valuation.get("eligible"), bool):
        raise RealNoisyScanDatasetError(f"case {case_id} valuation invalid eligible")
    expected_kind = valuation.get("expected_evidence_kind")
    if expected_kind is not None and expected_kind not in EVIDENCE_KINDS:
        raise RealNoisyScanDatasetError(
            f"case {case_id} valuation invalid expected_evidence_kind"
        )


def _validate_variant_snapshots(case_id: str, snapshots: Any) -> None:
    if not isinstance(snapshots, list):
        raise RealNoisyScanDatasetError(
            f"case {case_id} variant_snapshots must be an array"
        )
    seen_modes: set[str] = set()
    for index, snapshot in enumerate(snapshots, start=1):
        if not isinstance(snapshot, dict):
            raise RealNoisyScanDatasetError(
                f"case {case_id} variant_snapshots[{index}] must be an object"
            )
        allowed = {
            "mode",
            "variant_id",
            "status",
            "candidate_count",
            "selected_candidate_name",
            "selected_pricing_keyword",
            "identity_provider",
            "evidence_verifier_provider",
            "candidate_verifier_provider",
            "active_evidence_count",
            "sold_evidence_count",
            "evidence_decision_count",
            "valuation_evidence_kind",
            "valuation_available",
            "error_code",
            "warnings",
            "timings_ms",
        }
        _reject_unknown_fields(
            snapshot,
            allowed,
            path=f"case {case_id}.variant_snapshots[{index}]",
        )
        mode = snapshot.get("mode")
        if mode not in VARIANT_MODES:
            raise RealNoisyScanDatasetError(
                f"case {case_id} variant_snapshots[{index}] invalid mode"
            )
        variant_id = snapshot.get("variant_id")
        if variant_id is not None and variant_id != mode:
            raise RealNoisyScanDatasetError(
                f"case {case_id} variant_snapshots[{index}] variant_id must match mode"
            )
        if mode in seen_modes:
            raise RealNoisyScanDatasetError(
                f"case {case_id} duplicate variant snapshot mode: {mode}"
            )
        seen_modes.add(mode)
        for key in (
            "candidate_count",
            "active_evidence_count",
            "sold_evidence_count",
            "evidence_decision_count",
        ):
            value = snapshot.get(key)
            if value is not None and (
                not isinstance(value, int) or isinstance(value, bool) or value < 0
            ):
                raise RealNoisyScanDatasetError(
                    f"case {case_id} variant_snapshots[{index}] invalid {key}"
                )
        valuation_available = snapshot.get("valuation_available")
        if valuation_available is not None and not isinstance(valuation_available, bool):
            raise RealNoisyScanDatasetError(
                f"case {case_id} variant_snapshots[{index}] invalid valuation_available"
            )
        warnings = snapshot.get("warnings", [])
        if not isinstance(warnings, list) or not all(
            isinstance(value, str) for value in warnings
        ):
            raise RealNoisyScanDatasetError(
                f"case {case_id} variant_snapshots[{index}] invalid warnings"
            )
        timings = snapshot.get("timings_ms", {})
        if not isinstance(timings, dict) or not all(
            isinstance(key, str)
            and isinstance(value, int)
            and not isinstance(value, bool)
            and value >= 0
            for key, value in timings.items()
        ):
            raise RealNoisyScanDatasetError(
                f"case {case_id} variant_snapshots[{index}] invalid timings_ms"
            )


def _strict_readiness_errors(
    *,
    cases: list[dict[str, Any]],
    category_counter: Counter[str],
    minimum_case_count: int = MIN_CASE_COUNT,
    minimum_failure_category_count: int = MIN_FAILURE_CATEGORY_COUNT,
) -> list[str]:
    errors: list[str] = []
    if len(cases) < minimum_case_count:
        errors.append(f"dataset must contain at least {minimum_case_count} cases")
    if len(category_counter) < minimum_failure_category_count:
        errors.append(
            "dataset must cover at least "
            f"{minimum_failure_category_count} failure categories"
        )
    for case in cases:
        if case.get("review_status", "labeled") != "labeled":
            errors.append(f"case {case['case_id']} must be human-labeled")
        if (
            _case_requires_failure_categories(case)
            and not case.get("failure_categories")
        ):
            errors.append(f"case {case['case_id']} must include failure categories")
        evidence = case["evidence"]
        if not evidence["active"] and not evidence["sold"]:
            errors.append(f"case {case['case_id']} must include active or sold evidence")
        evidence_ids = {
            row["evidence_id"]
            for row in [*evidence.get("active", []), *evidence.get("sold", [])]
        }
        decision_ids = {
            decision["evidence_id"]
            for decision in evidence.get("expected_decisions", [])
        }
        if evidence_ids != decision_ids:
            errors.append(f"case {case['case_id']} must label every evidence row")
    return errors


def _case_requires_failure_categories(case: dict[str, Any]) -> bool:
    """Return whether a strict-ready case needs failure categories.

    Failure categories describe why a system-selected pricing keyword diverged
    from the human expected pricing keyword. A case whose deterministic keyword
    already exactly matches the human expected keyword is a non-failure identity
    example, so forcing a category would create noisy labels.
    """

    expected_keyword = _normalized_keyword(
        case.get("identity", {}).get("expected_pricing_keyword")
    )
    if not expected_keyword:
        return True
    selected_keyword = ""
    for snapshot in case.get("variant_snapshots", []):
        if (
            isinstance(snapshot, dict)
            and snapshot.get("variant_id") == "deterministic"
        ):
            selected_keyword = _normalized_keyword(
                snapshot.get("selected_pricing_keyword")
            )
            break
    if selected_keyword and selected_keyword == expected_keyword:
        return False
    return True


def _normalized_keyword(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(value.lower().split())


def _case_path_from_entry(entry: Any, manifest_dir: Path, entry_index: int) -> Path:
    if isinstance(entry, str):
        relative = entry
    elif isinstance(entry, dict):
        _reject_unknown_fields(
            entry,
            {"path", "case_id"},
            path=f"manifest.cases[{entry_index}]",
        )
        relative = _required_string(
            entry,
            "path",
            path=f"manifest.cases[{entry_index}]",
        )
    else:
        raise RealNoisyScanDatasetError(
            f"manifest.cases[{entry_index}] must be a path string or object"
        )
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts:
        raise RealNoisyScanDatasetError(
            f"manifest.cases[{entry_index}] must be a relative path inside the dataset"
        )
    return manifest_dir / path


def _load_json(path: Path, *, context: str) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise RealNoisyScanDatasetError(f"{context}: invalid JSON") from error


def _required_string(item: dict[str, Any], key: str, *, path: str) -> str:
    value = item.get(key)
    if not isinstance(value, str) or not value.strip():
        raise RealNoisyScanDatasetError(f"{path} invalid {key}")
    return value.strip()


def _required_string_list(
    item: dict[str, Any],
    key: str,
    *,
    path: str,
) -> list[str]:
    value = item.get(key)
    if not isinstance(value, list) or not value:
        raise RealNoisyScanDatasetError(f"{path} invalid {key}")
    if not all(isinstance(entry, str) and entry.strip() for entry in value):
        raise RealNoisyScanDatasetError(f"{path} invalid {key}")
    return [entry.strip() for entry in value]


def _optional_string_list(
    item: dict[str, Any],
    key: str,
    *,
    path: str,
) -> list[str]:
    value = item.get(key)
    if value is None:
        return []
    if not isinstance(value, list):
        raise RealNoisyScanDatasetError(f"{path} invalid {key}")
    if not all(isinstance(entry, str) and entry.strip() for entry in value):
        raise RealNoisyScanDatasetError(f"{path} invalid {key}")
    return [entry.strip() for entry in value]


def _reject_unknown_fields(item: dict[str, Any], allowed: set[str], *, path: str) -> None:
    unknown = sorted(set(item) - allowed)
    if unknown:
        raise RealNoisyScanDatasetError(f"{path} unknown fields: {unknown}")


def _reject_sensitive_values(value: Any, *, path: str) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            lowered = str(key).lower()
            if lowered in _SENSITIVE_KEY_EXACT or any(
                fragment in lowered for fragment in _SENSITIVE_KEY_FRAGMENTS
            ):
                raise RealNoisyScanDatasetError(f"{path}.{key} may contain sensitive data")
            _reject_sensitive_values(child, path=f"{path}.{key}")
        return
    if isinstance(value, list):
        for index, child in enumerate(value):
            _reject_sensitive_values(child, path=f"{path}[{index}]")
        return
    if isinstance(value, str) and any(marker in value for marker in _SENSITIVE_VALUE_MARKERS):
        raise RealNoisyScanDatasetError(f"{path} may contain sensitive data")


def _is_number_between_zero_and_one(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return 0.0 <= float(value) <= 1.0


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate the FlipRadar real noisy scan dataset manifest."
    )
    parser.add_argument("manifest", type=Path)
    parser.add_argument(
        "--enforce-minimum",
        action="store_true",
        help="Require PRD readiness: at least 50 cases and 12 failure categories.",
    )
    arguments = parser.parse_args()
    try:
        report = validate_dataset(
            arguments.manifest,
            enforce_minimum=arguments.enforce_minimum,
        )
    except (OSError, RealNoisyScanDatasetError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
