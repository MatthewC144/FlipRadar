from __future__ import annotations

from dataclasses import dataclass
from time import monotonic

from flipradar_contracts import (
    Money,
    PriceEvidence,
    ScanProgressResult,
    StageTiming,
    ValuationResult,
)

from ..valuation import ValuationPolicy
from .progress import background_progress_update
from .progress import stage_timing


@dataclass(frozen=True)
class BackgroundValuationAttempt:
    valuation: ValuationResult | None
    error: Exception | None
    timing: StageTiming


def evaluate_background_valuation(
    *,
    policy: ValuationPolicy,
    evidence: list[PriceEvidence],
    identification_confidence: float,
    contemplated_bid: Money | None,
) -> BackgroundValuationAttempt:
    started = monotonic()
    try:
        valuation = policy.evaluate(
            evidence,
            identification_confidence=identification_confidence,
            contemplated_bid=contemplated_bid,
        )
    except Exception as error:
        return BackgroundValuationAttempt(
            valuation=None,
            error=error,
            timing=stage_timing("calculate_valuation", started, "error"),
        )
    return BackgroundValuationAttempt(
        valuation=valuation,
        error=None,
        timing=stage_timing("calculate_valuation", started, "success"),
    )


def build_background_progress_update(
    current: ScanProgressResult,
    *,
    state: str,
    emitted_by: str,
    state_reason: str,
    timings: list[StageTiming],
    extra: dict[str, object],
    sequence: int | None = None,
) -> ScanProgressResult:
    return current.model_copy(
        update=background_progress_update(
            current,
            state=state,
            emitted_by=emitted_by,
            state_reason=state_reason,
            timings=timings,
            sequence=sequence,
            extra=extra,
        )
    )
