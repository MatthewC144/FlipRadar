"""Score paired, human-adjudicated scan outcomes without contacting providers."""

import argparse
from collections import defaultdict
from decimal import Decimal
import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Outcome(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    case_id: str = Field(min_length=1)
    strategy: str = Field(min_length=1)
    reference_cents: int | None = Field(gt=0, strict=True)
    variant_correct: bool | None = Field(strict=True)
    kind: Literal["sold", "asking", "abstain", "failure"]
    shown_cents: int | None = Field(gt=0, strict=True)
    visible_ms: int | None = Field(ge=0, strict=True)
    cost_usd: Decimal | None = Field(ge=0, allow_inf_nan=False)
    corrected: bool = Field(strict=True)

    @model_validator(mode="after")
    def check_result(self):
        if self.kind in {"asking", "sold"}:
            if None in (self.shown_cents, self.visible_ms, self.variant_correct):
                raise ValueError("Prices require a timestamp and a reviewed variant")
        elif self.shown_cents is not None or self.visible_ms is not None:
            raise ValueError("Unpriced cases cannot supply prices or display times")
        return self


def _ratio(value, count):
    return round(float(value / count), 6) if count else None


def _metrics(rows: list[Outcome], deadline_ms: int) -> dict:
    priced = [r for r in rows if r.shown_cents is not None]
    comparable = [r for r in priced if r.reference_cents and r.variant_correct]
    errors = [r.shown_cents - r.reference_cents for r in comparable]
    timely = [r for r in comparable if r.visible_ms <= deadline_ms]
    times = sorted(r.visible_ms for r in comparable)
    costs = [r.cost_usd for r in rows if r.cost_usd is not None]
    return {
        "cases": len(rows),
        "priced": len(priced),
        "coverage": _ratio(len(priced), len(rows)),
        "sold": sum(r.kind == "sold" for r in rows),
        "asking": sum(r.kind == "asking" for r in rows),
        "failures": sum(r.kind == "failure" for r in rows),
        "abstentions": sum(r.kind == "abstain" for r in rows),
        "correction_rate": _ratio(sum(r.corrected for r in rows), len(rows)),
        "wrong_variant_or_unpriceable": len(priced) - len(comparable),
        "comparable_prices": len(comparable),
        "timely_comparable_rate": _ratio(len(timely), len(rows)),
        "p95_comparable_visible_ms": times[(95 * len(times) - 1) // 100] if times else None,
        "mae_usd": _ratio(sum(map(abs, errors)), 100 * len(errors)),
        "overvaluation_rate": _ratio(sum(e > 0 for e in errors), len(errors)),
        "largest_overvaluation_usd": max([0, *errors]) / 100 if errors else None,
        "cost_per_timely_comparable_usd": (
            _ratio(sum(costs), len(timely)) if len(costs) == len(rows) else None
        ),
    }


def evaluate(rows: list[Outcome], deadline_ms: int) -> dict:
    if not rows or deadline_ms <= 0:
        raise ValueError("Provide observations and a positive deadline")
    groups = defaultdict(dict)
    references = {}
    for row in rows:
        if row.case_id in groups[row.strategy]:
            raise ValueError("Duplicate strategy/case pair")
        if references.setdefault(row.case_id, row.reference_cents) != row.reference_cents:
            raise ValueError("Conflicting reference prices for the same case")
        groups[row.strategy][row.case_id] = row
    if any(group.keys() != references.keys() for group in groups.values()):
        raise ValueError("All strategies must report the same cases, including failures")
    return {
        "deadline_ms": deadline_ms,
        "strategies": {name: _metrics(list(group.values()), deadline_ms)
                       for name, group in groups.items()},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observations", type=Path)
    parser.add_argument("--deadline-ms", type=int, required=True)
    args = parser.parse_args()
    with args.observations.open(encoding="utf-8") as stream:
        data = [Outcome.model_validate_json(line) for line in stream if line.strip()]
    print(json.dumps(evaluate(data, args.deadline_ms), indent=2, sort_keys=True))
