from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

from .identity import DeterministicIdentityNormalizer
from .identity import IdentityNormalizerPort

SCHEMA_VERSION = "identity-normalization-v1"


class IdentityNormalizationDatasetError(ValueError):
    pass


@dataclass(frozen=True)
class IdentityNormalizationCase:
    case_id: str
    raw_title: str
    expected_pricing_keyword: str


def load_jsonl(path: Path) -> list[IdentityNormalizationCase]:
    cases: list[IdentityNormalizationCase] = []
    seen_ids: set[str] = set()
    with path.open("r", encoding="utf-8") as stream:
        for line_number, raw_line in enumerate(stream, start=1):
            if not raw_line.strip():
                continue
            try:
                item = json.loads(raw_line)
            except json.JSONDecodeError as error:
                raise IdentityNormalizationDatasetError(
                    f"line {line_number}: invalid JSON"
                ) from error
            case = _parse_case(item, line_number=line_number)
            if case.case_id in seen_ids:
                raise IdentityNormalizationDatasetError(
                    f"line {line_number}: duplicate case_id"
                )
            seen_ids.add(case.case_id)
            cases.append(case)
    if not cases:
        raise IdentityNormalizationDatasetError("dataset must contain at least one case")
    return cases


def evaluate_cases(
    cases: list[IdentityNormalizationCase],
    *,
    normalizer: IdentityNormalizerPort | None = None,
) -> dict[str, object]:
    if not cases:
        raise IdentityNormalizationDatasetError("dataset must contain at least one case")
    normalizer = normalizer or DeterministicIdentityNormalizer()
    rows: list[dict[str, object]] = []
    for case in cases:
        result = normalizer.normalize(case.raw_title)
        matched = result.pricing_keyword == case.expected_pricing_keyword
        rows.append(
            {
                "case_id": case.case_id,
                "expected_pricing_keyword": case.expected_pricing_keyword,
                "predicted_pricing_keyword": result.pricing_keyword,
                "matched": matched,
            }
        )

    match_count = sum(1 for row in rows if row["matched"])
    return {
        "schema_version": SCHEMA_VERSION,
        "normalizer_provider": normalizer.adapter_id,
        "sample_count": len(rows),
        "exact_match_count": match_count,
        "exact_match_rate": round(match_count / len(rows), 4),
        "mismatch_case_ids": [
            str(row["case_id"]) for row in rows if not row["matched"]
        ],
        "rows": rows,
    }


def _parse_case(item: object, *, line_number: int) -> IdentityNormalizationCase:
    if not isinstance(item, dict):
        raise IdentityNormalizationDatasetError(
            f"line {line_number}: case must be an object"
        )
    if item.get("schema_version") != SCHEMA_VERSION:
        raise IdentityNormalizationDatasetError(
            f"line {line_number}: unsupported schema_version"
        )
    allowed = {
        "schema_version",
        "case_id",
        "raw_title",
        "expected_pricing_keyword",
        "label_notes",
    }
    if set(item) - allowed:
        raise IdentityNormalizationDatasetError(
            f"line {line_number}: unknown fields are not allowed"
        )
    case_id = item.get("case_id")
    raw_title = item.get("raw_title")
    expected = item.get("expected_pricing_keyword")
    if not isinstance(case_id, str) or not case_id.strip():
        raise IdentityNormalizationDatasetError(f"line {line_number}: invalid case_id")
    if not isinstance(raw_title, str) or not raw_title.strip():
        raise IdentityNormalizationDatasetError(f"line {line_number}: invalid raw_title")
    if not isinstance(expected, str):
        raise IdentityNormalizationDatasetError(
            f"line {line_number}: invalid expected_pricing_keyword"
        )
    return IdentityNormalizationCase(
        case_id=case_id.strip(),
        raw_title=raw_title.strip(),
        expected_pricing_keyword=expected.strip(),
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate FlipRadar identity normalization quality."
    )
    parser.add_argument("dataset", type=Path)
    arguments = parser.parse_args()
    try:
        report = evaluate_cases(load_jsonl(arguments.dataset))
    except (OSError, IdentityNormalizationDatasetError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

