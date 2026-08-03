from __future__ import annotations

import argparse
import csv
import json
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterable

from .apify import title_identity_match
from .listing_forms import is_excluded_sold_title_v1


SCHEMA_VERSION = "sold-comp-relevance-v1"
DEFAULT_IDENTITY_THRESHOLD = Decimal("0.75")


class RelevanceDatasetError(ValueError):
    pass


@dataclass(frozen=True)
class RelevanceCase:
    case_id: str
    candidate_name: str
    listing_title: str
    expected_relevant: bool


@dataclass(frozen=True)
class RelevancePrediction:
    case_id: str
    expected_relevant: bool
    predicted_relevant: bool
    identity_match: float
    excluded_by_title_policy: bool


def load_jsonl(path: Path) -> list[RelevanceCase]:
    cases: list[RelevanceCase] = []
    seen_ids: set[str] = set()
    with path.open("r", encoding="utf-8") as stream:
        for line_number, raw_line in enumerate(stream, start=1):
            if not raw_line.strip():
                continue
            try:
                item = json.loads(raw_line)
            except json.JSONDecodeError as error:
                raise RelevanceDatasetError(
                    f"line {line_number}: invalid JSON"
                ) from error
            case = _parse_case(item, line_number=line_number)
            if case.case_id in seen_ids:
                raise RelevanceDatasetError(
                    f"line {line_number}: duplicate case_id"
                )
            seen_ids.add(case.case_id)
            cases.append(case)
    if not cases:
        raise RelevanceDatasetError("dataset must contain at least one case")
    return cases


def evaluate_cases(
    cases: Iterable[RelevanceCase],
    *,
    identity_threshold: Decimal = DEFAULT_IDENTITY_THRESHOLD,
) -> dict[str, object]:
    if not Decimal("0") <= identity_threshold <= Decimal("1"):
        raise ValueError("identity_threshold must be between 0 and 1")

    predictions: list[RelevancePrediction] = []
    for case in cases:
        score = title_identity_match(case.candidate_name, case.listing_title)
        excluded = is_excluded_sold_title_v1(case.listing_title)
        predicted = Decimal(str(score)) >= identity_threshold and not excluded
        predictions.append(
            RelevancePrediction(
                case_id=case.case_id,
                expected_relevant=case.expected_relevant,
                predicted_relevant=predicted,
                identity_match=score,
                excluded_by_title_policy=excluded,
            )
        )
    if not predictions:
        raise RelevanceDatasetError("dataset must contain at least one case")

    true_positive = sum(
        prediction.expected_relevant and prediction.predicted_relevant
        for prediction in predictions
    )
    false_positive = sum(
        not prediction.expected_relevant and prediction.predicted_relevant
        for prediction in predictions
    )
    false_negative = sum(
        prediction.expected_relevant and not prediction.predicted_relevant
        for prediction in predictions
    )
    true_negative = sum(
        not prediction.expected_relevant and not prediction.predicted_relevant
        for prediction in predictions
    )
    precision = _ratio(true_positive, true_positive + false_positive)
    recall = _ratio(true_positive, true_positive + false_negative)
    f1 = (
        0.0
        if precision + recall == 0
        else round(2 * precision * recall / (precision + recall), 4)
    )

    return {
        "schema_version": SCHEMA_VERSION,
        "identity_threshold": str(identity_threshold),
        "sample_count": len(predictions),
        "confusion_matrix": {
            "true_positive": true_positive,
            "false_positive": false_positive,
            "false_negative": false_negative,
            "true_negative": true_negative,
        },
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "false_positive_case_ids": [
            prediction.case_id
            for prediction in predictions
            if not prediction.expected_relevant
            and prediction.predicted_relevant
        ],
        "false_negative_case_ids": [
            prediction.case_id
            for prediction in predictions
            if prediction.expected_relevant
            and not prediction.predicted_relevant
        ],
    }


def write_disagreement_tsv(
    path: Path,
    cases: Iterable[RelevanceCase],
    report: dict[str, object],
) -> None:
    if path.exists():
        raise RelevanceDatasetError(
            "review output already exists; refusing to overwrite"
        )
    disagreement_ids = {
        *report["false_positive_case_ids"],
        *report["false_negative_case_ids"],
    }
    rows = [
        case
        for case in cases
        if case.case_id in disagreement_ids
    ]
    if len(rows) != len(disagreement_ids):
        raise RelevanceDatasetError(
            "review cases do not match evaluation disagreements"
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=[
                "case_id",
                "candidate_name",
                "listing_title",
                "current_label",
                "review_label",
                "review_notes",
            ],
            delimiter="\t",
        )
        writer.writeheader()
        for case in rows:
            writer.writerow(
                {
                    "case_id": case.case_id,
                    "candidate_name": case.candidate_name,
                    "listing_title": case.listing_title,
                    "current_label": str(case.expected_relevant).lower(),
                    "review_label": "",
                    "review_notes": "",
                }
            )


def _parse_case(item: object, *, line_number: int) -> RelevanceCase:
    if not isinstance(item, dict):
        raise RelevanceDatasetError(
            f"line {line_number}: case must be an object"
        )
    if item.get("schema_version") != SCHEMA_VERSION:
        raise RelevanceDatasetError(
            f"line {line_number}: unsupported schema_version"
        )
    allowed = {
        "schema_version",
        "case_id",
        "candidate_name",
        "listing_title",
        "expected_relevant",
        "label_notes",
    }
    if set(item) - allowed:
        raise RelevanceDatasetError(
            f"line {line_number}: unknown fields are not allowed"
        )
    case_id = item.get("case_id")
    candidate_name = item.get("candidate_name")
    listing_title = item.get("listing_title")
    expected_relevant = item.get("expected_relevant")
    if not isinstance(case_id, str) or not case_id.strip():
        raise RelevanceDatasetError(f"line {line_number}: invalid case_id")
    if not isinstance(candidate_name, str) or not candidate_name.strip():
        raise RelevanceDatasetError(
            f"line {line_number}: invalid candidate_name"
        )
    if not isinstance(listing_title, str) or not listing_title.strip():
        raise RelevanceDatasetError(
            f"line {line_number}: invalid listing_title"
        )
    if not isinstance(expected_relevant, bool):
        raise RelevanceDatasetError(
            f"line {line_number}: expected_relevant must be boolean"
        )
    return RelevanceCase(
        case_id=case_id.strip(),
        candidate_name=candidate_name.strip(),
        listing_title=listing_title.strip(),
        expected_relevant=expected_relevant,
    )


def _ratio(numerator: int, denominator: int) -> float:
    return 0.0 if denominator == 0 else round(numerator / denominator, 4)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate FlipRadar sold-title relevance against JSONL labels."
    )
    parser.add_argument("dataset", type=Path)
    parser.add_argument(
        "--identity-threshold",
        default=str(DEFAULT_IDENTITY_THRESHOLD),
    )
    parser.add_argument("--review-tsv", type=Path)
    arguments = parser.parse_args()
    try:
        threshold = Decimal(arguments.identity_threshold)
        cases = load_jsonl(arguments.dataset)
        report = evaluate_cases(
            cases,
            identity_threshold=threshold,
        )
        if arguments.review_tsv is not None:
            write_disagreement_tsv(arguments.review_tsv, cases, report)
    except (InvalidOperation, OSError, RelevanceDatasetError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
