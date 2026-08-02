from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from flipradar_contracts import Candidate, DomainError

from ..recognition import (
    CONFIRMATION_THRESHOLD,
    RecognitionPort,
    RecognitionProviderError,
)
from .progress import ProgressState


RecognitionTimingStatus = Literal["success", "error"]
RecognitionProviderState = Literal["running", "degraded"]


@dataclass(frozen=True)
class RecognitionWorkflowResult:
    candidates: list[Candidate]
    error: DomainError | None
    warnings: list[str]
    timing_status: RecognitionTimingStatus
    provider_state: RecognitionProviderState
    progress_state: ProgressState


def recognize_frame_for_workflow(
    *,
    recognition: RecognitionPort,
    frame: bytes,
    existing_warnings: list[str],
) -> RecognitionWorkflowResult:
    try:
        output = recognition.recognize(frame)
    except RecognitionProviderError as error:
        return RecognitionWorkflowResult(
            candidates=[],
            error=DomainError(
                code=error.code,
                message="The recognition provider could not identify this frame.",
                retryable=error.code == "RECOGNITION_TIMEOUT",
            ),
            warnings=list(existing_warnings),
            timing_status="error",
            provider_state="degraded",
            progress_state="degraded",
        )
    except Exception:
        return RecognitionWorkflowResult(
            candidates=[],
            error=DomainError(
                code="RECOGNITION_ERROR",
                message="The recognition provider returned an invalid result.",
                retryable=False,
            ),
            warnings=list(existing_warnings),
            timing_status="error",
            provider_state="degraded",
            progress_state="degraded",
        )

    if output.disposition == "unsupported":
        message = (
            "Demo recognition only accepts checksum-pinned synthetic "
            "fixtures; this is not live CV."
            if output.recognition_mode == "demo"
            else "The recognition provider returned no usable product candidates."
        )
        return RecognitionWorkflowResult(
            candidates=[],
            error=DomainError(
                code="UNSUPPORTED_OR_UNRECOGNIZED_ITEM",
                message=message,
                retryable=False,
            ),
            warnings=list(existing_warnings),
            timing_status="error",
            provider_state="degraded",
            progress_state="degraded",
        )

    warnings = list(existing_warnings)
    candidates = list(output.candidates)
    if not output.confirmed and candidates:
        warnings.append(
            (
                "Product identity confidence is below "
                f"{int(CONFIRMATION_THRESHOLD * 100)}%; pricing was still "
                "retrieved, but valuation is high-risk and should be manually verified."
            )
        )
    return RecognitionWorkflowResult(
        candidates=candidates,
        error=None,
        warnings=warnings,
        timing_status="success",
        provider_state="running",
        progress_state="recognized",
    )
