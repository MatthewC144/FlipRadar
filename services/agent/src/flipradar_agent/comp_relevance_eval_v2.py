from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterable, Mapping

from .apify import title_identity_match
from .valuation import is_excluded_sold_title


SCHEMA_VERSION = "sold-comp-relevance-v2"
DEFAULT_IDENTITY_THRESHOLD = Decimal("0.75")


class TwoAxisDatasetError(ValueError):
    pass


@dataclass(frozen=True)
class TwoAxisCase:
    case_id: str
    candidate_name: str
    listing_title: str
    expected_candidate_match: bool
    expected_valuation_eligible: bool


@dataclass(frozen=True)
class IdentityProfile:
    candidate_name: str
    identity_anchors: list[str]
    identity_aliases: list[str]


def load_jsonl(path: Path) -> list[TwoAxisCase]:
    cases: list[TwoAxisCase] = []
    seen_ids: set[str] = set()
    with path.open("r", encoding="utf-8") as stream:
        for line_number, raw_line in enumerate(stream, start=1):
            if not raw_line.strip():
                continue
            try:
                item = json.loads(raw_line)
            except json.JSONDecodeError as error:
                raise TwoAxisDatasetError(
                    f"line {line_number}: invalid JSON"
                ) from error
            case = _parse_case(item, line_number=line_number)
            if case.case_id in seen_ids:
                raise TwoAxisDatasetError(
                    f"line {line_number}: duplicate case_id"
                )
            seen_ids.add(case.case_id)
            cases.append(case)
    if not cases:
        raise TwoAxisDatasetError("dataset must contain at least one case")
    return cases


def load_identity_profiles(path: Path) -> dict[str, IdentityProfile]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise TwoAxisDatasetError("identity profile manifest is invalid JSON") from error
    if (
        not isinstance(payload, dict)
        or set(payload) != {"schema_version", "profiles"}
        or payload.get("schema_version") != "sold-comp-identity-profiles-v1"
        or not isinstance(payload.get("profiles"), list)
    ):
        raise TwoAxisDatasetError("identity profile manifest is invalid")
    profiles: dict[str, IdentityProfile] = {}
    for index, item in enumerate(payload["profiles"], start=1):
        if not isinstance(item, dict) or set(item) != {
            "candidate_name",
            "identity_anchors",
            "identity_aliases",
        }:
            raise TwoAxisDatasetError(f"identity profile {index} is invalid")
        candidate_name = item["candidate_name"]
        anchors = item["identity_anchors"]
        aliases = item["identity_aliases"]
        if (
            not isinstance(candidate_name, str)
            or not candidate_name.strip()
            or not _valid_profile_terms(anchors, allow_empty=True)
            or not _valid_profile_terms(aliases, allow_empty=True)
            or not (anchors or aliases)
        ):
            raise TwoAxisDatasetError(f"identity profile {index} is invalid")
        normalized_name = candidate_name.strip()
        if normalized_name in profiles:
            raise TwoAxisDatasetError("duplicate identity profile candidate")
        profiles[normalized_name] = IdentityProfile(
            candidate_name=normalized_name,
            identity_anchors=anchors,
            identity_aliases=aliases,
        )
    if not profiles:
        raise TwoAxisDatasetError("identity profile manifest must not be empty")
    return profiles


def evaluate_cases(
    cases: Iterable[TwoAxisCase],
    *,
    identity_threshold: Decimal = DEFAULT_IDENTITY_THRESHOLD,
    identity_profiles: Mapping[str, IdentityProfile] | None = None,
) -> dict[str, object]:
    if not Decimal("0") <= identity_threshold <= Decimal("1"):
        raise ValueError("identity_threshold must be between 0 and 1")

    rows: list[dict[str, object]] = []
    profile_hits = 0
    for case in cases:
        profile = (
            identity_profiles.get(case.candidate_name)
            if identity_profiles is not None
            else None
        )
        if profile is not None:
            profile_hits += 1
        identity_match = title_identity_match(
            case.candidate_name,
            case.listing_title,
            identity_anchors=(
                profile.identity_anchors
                if profile is not None
                else None
            ),
            identity_aliases=(
                profile.identity_aliases
                if profile is not None
                else None
            ),
        )
        predicted_candidate_match = (
            Decimal(str(identity_match)) >= identity_threshold
        )
        predicted_valuation_eligible = (
            predicted_candidate_match
            and not is_excluded_sold_title(
                case.listing_title,
                candidate_name=case.candidate_name,
            )
        )
        rows.append(
            {
                "case_id": case.case_id,
                "expected_candidate_match": case.expected_candidate_match,
                "predicted_candidate_match": predicted_candidate_match,
                "expected_valuation_eligible": (
                    case.expected_valuation_eligible
                ),
                "predicted_valuation_eligible": (
                    predicted_valuation_eligible
                ),
            }
        )
    if not rows:
        raise TwoAxisDatasetError("dataset must contain at least one case")

    return {
        "schema_version": SCHEMA_VERSION,
        "identity_threshold": str(identity_threshold),
        "sample_count": len(rows),
        "identity_profile_case_count": profile_hits,
        "candidate_match": _axis_report(
            rows,
            expected_key="expected_candidate_match",
            predicted_key="predicted_candidate_match",
        ),
        "valuation_eligible": _axis_report(
            rows,
            expected_key="expected_valuation_eligible",
            predicted_key="predicted_valuation_eligible",
        ),
    }


def _axis_report(
    rows: list[dict[str, object]],
    *,
    expected_key: str,
    predicted_key: str,
) -> dict[str, object]:
    true_positive = sum(
        bool(row[expected_key]) and bool(row[predicted_key])
        for row in rows
    )
    false_positive = sum(
        not bool(row[expected_key]) and bool(row[predicted_key])
        for row in rows
    )
    false_negative = sum(
        bool(row[expected_key]) and not bool(row[predicted_key])
        for row in rows
    )
    true_negative = sum(
        not bool(row[expected_key]) and not bool(row[predicted_key])
        for row in rows
    )
    precision = _ratio(true_positive, true_positive + false_positive)
    recall = _ratio(true_positive, true_positive + false_negative)
    f1 = (
        0.0
        if precision + recall == 0
        else round(2 * precision * recall / (precision + recall), 4)
    )
    return {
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
            str(row["case_id"])
            for row in rows
            if not bool(row[expected_key]) and bool(row[predicted_key])
        ],
        "false_negative_case_ids": [
            str(row["case_id"])
            for row in rows
            if bool(row[expected_key]) and not bool(row[predicted_key])
        ],
    }


def _parse_case(item: object, *, line_number: int) -> TwoAxisCase:
    if not isinstance(item, dict):
        raise TwoAxisDatasetError(
            f"line {line_number}: case must be an object"
        )
    if item.get("schema_version") != SCHEMA_VERSION:
        raise TwoAxisDatasetError(
            f"line {line_number}: unsupported schema_version"
        )
    allowed = {
        "schema_version",
        "case_id",
        "candidate_name",
        "listing_title",
        "expected_candidate_match",
        "expected_valuation_eligible",
        "label_notes",
    }
    if set(item) - allowed:
        raise TwoAxisDatasetError(
            f"line {line_number}: unknown fields are not allowed"
        )
    case_id = item.get("case_id")
    candidate_name = item.get("candidate_name")
    listing_title = item.get("listing_title")
    candidate_match = item.get("expected_candidate_match")
    valuation_eligible = item.get("expected_valuation_eligible")
    if not isinstance(case_id, str) or not case_id.strip():
        raise TwoAxisDatasetError(f"line {line_number}: invalid case_id")
    if not isinstance(candidate_name, str) or not candidate_name.strip():
        raise TwoAxisDatasetError(
            f"line {line_number}: invalid candidate_name"
        )
    if not isinstance(listing_title, str) or not listing_title.strip():
        raise TwoAxisDatasetError(
            f"line {line_number}: invalid listing_title"
        )
    if not isinstance(candidate_match, bool):
        raise TwoAxisDatasetError(
            f"line {line_number}: expected_candidate_match must be boolean"
        )
    if not isinstance(valuation_eligible, bool):
        raise TwoAxisDatasetError(
            f"line {line_number}: expected_valuation_eligible must be boolean"
        )
    if valuation_eligible and not candidate_match:
        raise TwoAxisDatasetError(
            f"line {line_number}: valuation eligible requires candidate match"
        )
    return TwoAxisCase(
        case_id=case_id.strip(),
        candidate_name=candidate_name.strip(),
        listing_title=listing_title.strip(),
        expected_candidate_match=candidate_match,
        expected_valuation_eligible=valuation_eligible,
    )


def _valid_profile_terms(value: object, *, allow_empty: bool = False) -> bool:
    return (
        isinstance(value, list)
        and (allow_empty or bool(value))
        and len(value) <= 12
        and all(
            isinstance(term, str)
            and bool(term.strip())
            and len(term) <= 64
            for term in value
        )
    )


def _ratio(numerator: int, denominator: int) -> float:
    return 0.0 if denominator == 0 else round(numerator / denominator, 4)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate FlipRadar sold-title quality on two axes."
    )
    parser.add_argument("dataset", type=Path)
    parser.add_argument(
        "--identity-threshold",
        default=str(DEFAULT_IDENTITY_THRESHOLD),
    )
    parser.add_argument("--identity-profiles", type=Path)
    arguments = parser.parse_args()
    try:
        threshold = Decimal(arguments.identity_threshold)
        profiles = (
            load_identity_profiles(arguments.identity_profiles)
            if arguments.identity_profiles is not None
            else None
        )
        report = evaluate_cases(
            load_jsonl(arguments.dataset),
            identity_threshold=threshold,
            identity_profiles=profiles,
        )
    except (
        InvalidOperation,
        OSError,
        TwoAxisDatasetError,
        ValueError,
    ) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
