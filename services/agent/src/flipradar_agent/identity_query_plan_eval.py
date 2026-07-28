from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from flipradar_contracts import Candidate

from .identity import (
    DeterministicIdentityNormalizer,
    build_pricing_query_plan,
    build_product_identity,
)

SCHEMA_VERSION = "identity-query-plan-v1"


class IdentityQueryPlanDatasetError(ValueError):
    pass


@dataclass(frozen=True)
class IdentityQueryPlanCase:
    case_id: str
    raw_title: str
    expected_brand: str
    expected_casting: str
    expected_release_year: int | None
    expected_color: str | None
    expected_packaging: str | None
    expected_rarity_variant: str | None
    expected_primary_query: str
    expected_required_anchors: tuple[str, ...]


def load_jsonl(path: Path) -> list[IdentityQueryPlanCase]:
    cases: list[IdentityQueryPlanCase] = []
    seen_ids: set[str] = set()
    with path.open("r", encoding="utf-8") as stream:
        for line_number, raw_line in enumerate(stream, start=1):
            if not raw_line.strip():
                continue
            try:
                item = json.loads(raw_line)
            except json.JSONDecodeError as error:
                raise IdentityQueryPlanDatasetError(
                    f"line {line_number}: invalid JSON"
                ) from error
            case = _parse_case(item, line_number=line_number)
            if case.case_id in seen_ids:
                raise IdentityQueryPlanDatasetError(
                    f"line {line_number}: duplicate case_id"
                )
            seen_ids.add(case.case_id)
            cases.append(case)
    if not cases:
        raise IdentityQueryPlanDatasetError("dataset must contain at least one case")
    return cases


def evaluate_cases(cases: list[IdentityQueryPlanCase]) -> dict[str, object]:
    if not cases:
        raise IdentityQueryPlanDatasetError("dataset must contain at least one case")
    rows: list[dict[str, object]] = []
    normalizer = DeterministicIdentityNormalizer()
    for index, case in enumerate(cases, start=1):
        candidate = Candidate(
            item_id=f"fixture-{index}",
            display_name=case.raw_title,
            condition="carded",
            confidence=0.75,
        )
        normalized = normalizer.normalize(case.raw_title)
        identity = build_product_identity(candidate=candidate, normalization=normalized)
        query_plan = build_pricing_query_plan(identity)
        checks = {
            "brand": identity.brand == case.expected_brand,
            "casting": identity.casting == case.expected_casting,
            "release_year": identity.release_year == case.expected_release_year,
            "color": identity.color == case.expected_color,
            "packaging": identity.packaging == case.expected_packaging,
            "rarity_variant": identity.rarity_variant == case.expected_rarity_variant,
            "primary_query": query_plan.primary_query == case.expected_primary_query,
            "required_anchors": tuple(query_plan.required_anchors)
            == case.expected_required_anchors,
        }
        rows.append(
            {
                "case_id": case.case_id,
                "matched": all(checks.values()),
                "checks": checks,
                "predicted": {
                    "brand": identity.brand,
                    "casting": identity.casting,
                    "release_year": identity.release_year,
                    "color": identity.color,
                    "packaging": identity.packaging,
                    "rarity_variant": identity.rarity_variant,
                    "primary_query": query_plan.primary_query,
                    "required_anchors": query_plan.required_anchors,
                },
            }
        )
    match_count = sum(1 for row in rows if row["matched"])
    return {
        "schema_version": SCHEMA_VERSION,
        "sample_count": len(rows),
        "exact_match_count": match_count,
        "exact_match_rate": round(match_count / len(rows), 4),
        "mismatch_case_ids": [
            str(row["case_id"]) for row in rows if not row["matched"]
        ],
        "rows": rows,
    }


def _parse_case(item: object, *, line_number: int) -> IdentityQueryPlanCase:
    if not isinstance(item, dict):
        raise IdentityQueryPlanDatasetError(
            f"line {line_number}: case must be an object"
        )
    if item.get("schema_version") != SCHEMA_VERSION:
        raise IdentityQueryPlanDatasetError(
            f"line {line_number}: unsupported schema_version"
        )
    allowed = {
        "schema_version",
        "case_id",
        "raw_title",
        "expected_brand",
        "expected_casting",
        "expected_release_year",
        "expected_color",
        "expected_packaging",
        "expected_rarity_variant",
        "expected_primary_query",
        "expected_required_anchors",
        "label_notes",
    }
    if set(item) - allowed:
        raise IdentityQueryPlanDatasetError(
            f"line {line_number}: unknown fields are not allowed"
        )
    return IdentityQueryPlanCase(
        case_id=_required_string(item, "case_id", line_number),
        raw_title=_required_string(item, "raw_title", line_number),
        expected_brand=_required_string(item, "expected_brand", line_number),
        expected_casting=_required_string(item, "expected_casting", line_number),
        expected_release_year=_optional_int(item, "expected_release_year", line_number),
        expected_color=_optional_string(item, "expected_color", line_number),
        expected_packaging=_optional_string(item, "expected_packaging", line_number),
        expected_rarity_variant=_optional_string(
            item, "expected_rarity_variant", line_number
        ),
        expected_primary_query=_required_string(
            item, "expected_primary_query", line_number
        ),
        expected_required_anchors=tuple(
            _required_string_list(item, "expected_required_anchors", line_number)
        ),
    )


def _required_string(item: dict[str, Any], key: str, line_number: int) -> str:
    value = item.get(key)
    if not isinstance(value, str) or not value.strip():
        raise IdentityQueryPlanDatasetError(f"line {line_number}: invalid {key}")
    return value.strip()


def _optional_string(item: dict[str, Any], key: str, line_number: int) -> str | None:
    value = item.get(key)
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise IdentityQueryPlanDatasetError(f"line {line_number}: invalid {key}")
    return value.strip()


def _optional_int(item: dict[str, Any], key: str, line_number: int) -> int | None:
    value = item.get(key)
    if value is None:
        return None
    if not isinstance(value, int):
        raise IdentityQueryPlanDatasetError(f"line {line_number}: invalid {key}")
    return value


def _required_string_list(
    item: dict[str, Any], key: str, line_number: int
) -> list[str]:
    value = item.get(key)
    if not isinstance(value, list) or not value:
        raise IdentityQueryPlanDatasetError(f"line {line_number}: invalid {key}")
    if not all(isinstance(entry, str) and entry.strip() for entry in value):
        raise IdentityQueryPlanDatasetError(f"line {line_number}: invalid {key}")
    return [entry.strip() for entry in value]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate FlipRadar ProductIdentity + PricingQueryPlan quality."
    )
    parser.add_argument("dataset", type=Path)
    arguments = parser.parse_args()
    try:
        report = evaluate_cases(load_jsonl(arguments.dataset))
    except (OSError, IdentityQueryPlanDatasetError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
