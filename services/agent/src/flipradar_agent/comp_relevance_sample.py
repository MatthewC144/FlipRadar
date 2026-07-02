from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from flipradar_contracts import Candidate

from .apify import (
    ApifyAdapterError,
    ApifyCredentials,
    ApifySoldListingsAdapter,
)
from .comp import CompQuery


SCHEMA_VERSION = "sold-comp-candidates-v1"
MAX_CANDIDATES = 10
MAX_TOTAL_BUDGET_USD = 1.30
MAX_CHARGE_PER_QUERY_USD = 0.13
_WHITESPACE = re.compile(r"\s+")


class SamplingConfigError(ValueError):
    pass


@dataclass(frozen=True)
class SamplingCandidate:
    candidate_name: str
    mattel_product_code: str
    official_source: str


def load_candidates(path: Path) -> list[SamplingCandidate]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise SamplingConfigError("candidate manifest is unreadable") from error
    if not isinstance(payload, dict) or payload.get("schema_version") != SCHEMA_VERSION:
        raise SamplingConfigError("unsupported candidate manifest")
    items = payload.get("items")
    if not isinstance(items, list) or not 1 <= len(items) <= MAX_CANDIDATES:
        raise SamplingConfigError("candidate manifest must contain 1 to 10 items")

    candidates: list[SamplingCandidate] = []
    names: set[str] = set()
    codes: set[str] = set()
    for item in items:
        if not isinstance(item, dict) or set(item) != {
            "candidate_name",
            "mattel_product_code",
            "official_source",
        }:
            raise SamplingConfigError("candidate item fields are invalid")
        name = item["candidate_name"]
        code = item["mattel_product_code"]
        source = item["official_source"]
        parsed_source = urlparse(source) if isinstance(source, str) else None
        if (
            not isinstance(name, str)
            or not name.strip()
            or len(name) > 160
            or not isinstance(code, str)
            or not code.strip()
            or parsed_source is None
            or parsed_source.scheme != "https"
            or parsed_source.hostname != "shop.mattel.com"
        ):
            raise SamplingConfigError("candidate item value is invalid")
        normalized_name = _single_line(name)
        normalized_code = _single_line(code).upper()
        if normalized_name in names or normalized_code in codes:
            raise SamplingConfigError("candidate names and product codes must be unique")
        names.add(normalized_name)
        codes.add(normalized_code)
        candidates.append(
            SamplingCandidate(
                candidate_name=normalized_name,
                mattel_product_code=normalized_code,
                official_source=source,
            )
        )
    return candidates


def make_rows(
    candidate: SamplingCandidate,
    listing_titles: list[str],
) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    seen_titles: set[str] = set()
    for title in listing_titles:
        normalized_title = _single_line(title)[:512]
        fingerprint = normalized_title.casefold()
        if not normalized_title or fingerprint in seen_titles:
            continue
        seen_titles.add(fingerprint)
        digest = hashlib.sha256(
            f"{candidate.candidate_name}\0{fingerprint}".encode()
        ).hexdigest()[:16]
        rows.append(
            {
                "case_id": f"live-{digest}",
                "candidate_name": candidate.candidate_name,
                "mattel_product_code": candidate.mattel_product_code,
                "listing_title": normalized_title,
                "expected_relevant": "",
                "label_notes": "",
            }
        )
    return rows


def write_tsv(path: Path, rows: list[dict[str, str]]) -> None:
    if path.exists():
        raise SamplingConfigError("output already exists; refusing to overwrite")
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "case_id",
        "candidate_name",
        "mattel_product_code",
        "listing_title",
        "expected_relevant",
        "label_notes",
    ]
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)


def sample(
    candidates: list[SamplingCandidate],
    adapter: ApifySoldListingsAdapter,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    rows: list[dict[str, str]] = []
    errors: list[dict[str, str]] = []
    for index, candidate in enumerate(candidates, start=1):
        query = CompQuery(
            frame=b"",
            candidate=Candidate(
                item_id=f"eval-{index:02d}",
                display_name=candidate.candidate_name,
                condition="carded",
                confidence=1.0,
            ),
        )
        try:
            evidence = adapter.retrieve(query)
        except ApifyAdapterError as error:
            errors.append(
                {
                    "mattel_product_code": candidate.mattel_product_code,
                    "error_code": error.code,
                }
            )
            continue
        rows.extend(
            make_rows(
                candidate,
                [
                    item.source_title
                    for item in evidence
                    if item.source_title is not None
                ],
            )
        )
    return rows, errors


def _single_line(value: str) -> str:
    return _WHITESPACE.sub(" ", value).strip()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create a human-labeling TSV from bounded Apify sold queries."
    )
    parser.add_argument("candidate_manifest", type=Path)
    parser.add_argument("output_tsv", type=Path)
    arguments = parser.parse_args()
    credentials = ApifyCredentials.from_environment()
    if credentials is None:
        parser.error("APIFY_API_TOKEN is not configured")

    candidates = load_candidates(arguments.candidate_manifest)
    adapter = ApifySoldListingsAdapter(credentials)
    rows, errors = sample(candidates, adapter)
    write_tsv(arguments.output_tsv, rows)
    print(
        json.dumps(
            {
                "candidate_count": len(candidates),
                "row_count": len(rows),
                "query_error_count": len(errors),
                "query_errors": errors,
                "maximum_total_charge_usd": min(
                    MAX_TOTAL_BUDGET_USD,
                    round(
                        len(candidates) * MAX_CHARGE_PER_QUERY_USD,
                        2,
                    ),
                ),
                "contains_prices": False,
                "contains_token": False,
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 2 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
