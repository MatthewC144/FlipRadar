from __future__ import annotations

from time import monotonic
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from flipradar_contracts import (
    Candidate,
    DomainError,
    PriceEvidence,
    ScanRequest,
    ScanResult,
    StageTiming,
    ValuationResult,
)

from .comp import CompProviderPort, CompQuery
from .fixtures import FixtureCompAdapter
from .recognition import (
    DeterministicDemoRecognitionAdapter,
    RecognitionPort,
    RecognitionProviderError,
)
from .valuation import (
    InsufficientSoldEvidenceError,
    SoldTransactionValuationPolicy,
    ValuationPolicy,
)


class GraphState(TypedDict):
    request: ScanRequest
    frame: bytes
    candidates: list[Candidate]
    evidence: list[PriceEvidence]
    valuation: ValuationResult | None
    error: DomainError | None
    timings: list[StageTiming]


def _timing(stage: str, started: float, status: str) -> StageTiming:
    return StageTiming(
        stage=stage,
        duration_ms=max(0, int((monotonic() - started) * 1000)),
        status=status,
    )


def build_fixture_graph(
    recognition: RecognitionPort | None = None,
    comps: CompProviderPort | None = None,
    valuation: ValuationPolicy | None = None,
) -> Any:
    recognition = recognition or DeterministicDemoRecognitionAdapter()
    comps = comps or FixtureCompAdapter()
    valuation = valuation or SoldTransactionValuationPolicy()

    def recognize_item(state: GraphState) -> dict[str, Any]:
        started = monotonic()
        try:
            output = recognition.recognize(state["frame"])
        except RecognitionProviderError as error:
            return {
                "candidates": [],
                "error": DomainError(
                    code=error.code,
                    message="The recognition provider could not identify this frame.",
                    retryable=error.code == "RECOGNITION_TIMEOUT",
                ),
                "timings": [
                    *state["timings"],
                    _timing("recognize_item", started, "error"),
                ],
            }
        except Exception:
            return {
                "candidates": [],
                "error": DomainError(
                    code="RECOGNITION_ERROR",
                    message="The recognition provider returned an invalid result.",
                    retryable=False,
                ),
                "timings": [
                    *state["timings"],
                    _timing("recognize_item", started, "error"),
                ],
            }
        if output.disposition == "unsupported":
            message = (
                "Demo recognition only accepts checksum-pinned synthetic "
                "fixtures; this is not live CV."
                if output.recognition_mode == "demo"
                else "The recognition provider returned no usable product candidates."
            )
            return {
                "candidates": [],
                "error": DomainError(
                    code="UNSUPPORTED_OR_UNRECOGNIZED_ITEM",
                    message=message,
                    retryable=False,
                ),
                "timings": [
                    *state["timings"],
                    _timing("recognize_item", started, "error"),
                ],
            }
        if not output.confirmed:
            message = (
                "Demo recognition confidence is below 0.80; this is not live CV."
                if output.recognition_mode == "demo"
                else (
                    "Reverse-image result consensus is below 0.80; "
                    "no valuation was attempted."
                )
            )
            return {
                "candidates": list(output.candidates),
                "error": DomainError(
                    code="IDENTIFICATION_UNCERTAIN",
                    message=message,
                    retryable=True,
                ),
                "timings": [
                    *state["timings"],
                    _timing("recognize_item", started, "error"),
                ],
            }
        return {
            "candidates": list(output.candidates),
            "timings": [
                *state["timings"],
                _timing("recognize_item", started, "success"),
            ],
        }

    def after_recognition(state: GraphState) -> str:
        return "degraded" if state.get("error") else "retrieve_comps"

    def retrieve_comps(state: GraphState) -> dict[str, Any]:
        started = monotonic()
        try:
            evidence = comps.retrieve(
                CompQuery(
                    frame=state["frame"],
                    candidate=state["candidates"][0],
                )
            )
        except Exception as error:
            allowed_codes = {
                "EBAY_AUTH_FAILED",
                "COMP_AUTH_FAILED",
                "COMP_RATE_LIMITED",
                "COMP_TIMEOUT",
                "COMP_PROVIDER_ERROR",
                "COMP_RESPONSE_INVALID",
            }
            code = getattr(error, "code", "COMP_PROVIDER_ERROR")
            if code not in allowed_codes:
                code = "COMP_PROVIDER_ERROR"
            return {
                "evidence": [],
                "error": DomainError(
                    code=code,
                    message="The configured comp provider could not return evidence.",
                    retryable=code
                    in {"COMP_RATE_LIMITED", "COMP_TIMEOUT", "COMP_PROVIDER_ERROR"},
                ),
                "timings": [
                    *state["timings"],
                    _timing("retrieve_comps", started, "error"),
                ],
            }
        return {
            "evidence": evidence,
            "timings": [
                *state["timings"],
                _timing("retrieve_comps", started, "success"),
            ],
        }

    def after_comps(state: GraphState) -> str:
        return "degraded" if state.get("error") else "calculate_valuation"

    def calculate_valuation(state: GraphState) -> dict[str, Any]:
        started = monotonic()
        try:
            result = valuation.evaluate(
                state["evidence"],
                identification_confidence=state["candidates"][0].confidence,
                contemplated_bid=state["request"].contemplated_bid,
            )
        except InsufficientSoldEvidenceError:
            return {
                "valuation": None,
                "error": DomainError(
                    code="INSUFFICIENT_SOLD_REFERENCES",
                    message=(
                        "At least three matching sold references are required "
                        "after quality and outlier filters."
                    ),
                    retryable=True,
                ),
                "timings": [
                    *state["timings"],
                    _timing("calculate_valuation", started, "error"),
                ],
            }
        except Exception:
            return {
                "valuation": None,
                "error": DomainError(
                    code="COMP_RESPONSE_INVALID",
                    message="Normalized comp evidence could not be valued safely.",
                    retryable=False,
                ),
                "timings": [
                    *state["timings"],
                    _timing("calculate_valuation", started, "error"),
                ],
            }
        return {
            "valuation": result,
            "timings": [
                *state["timings"],
                _timing("calculate_valuation", started, "success"),
            ],
        }

    graph = StateGraph(GraphState)
    graph.add_node("recognize_item", recognize_item)
    graph.add_node("retrieve_comps", retrieve_comps)
    graph.add_node("calculate_valuation", calculate_valuation)
    graph.add_node("degraded", lambda state: {})
    graph.add_edge(START, "recognize_item")
    graph.add_conditional_edges(
        "recognize_item",
        after_recognition,
        {"retrieve_comps": "retrieve_comps", "degraded": "degraded"},
    )
    graph.add_conditional_edges(
        "retrieve_comps",
        after_comps,
        {
            "calculate_valuation": "calculate_valuation",
            "degraded": "degraded",
        },
    )
    graph.add_edge("calculate_valuation", END)
    graph.add_edge("degraded", END)
    return graph.compile()


def run_fixture_scan(
    request: ScanRequest,
    frame: bytes,
    recognition: RecognitionPort | None = None,
    comps: CompProviderPort | None = None,
    valuation: ValuationPolicy | None = None,
) -> ScanResult:
    recognition = recognition or DeterministicDemoRecognitionAdapter()
    initial: GraphState = {
        "request": request,
        "frame": frame,
        "candidates": [],
        "evidence": [],
        "valuation": None,
        "error": None,
        "timings": [],
    }
    final = build_fixture_graph(
        recognition=recognition,
        comps=comps,
        valuation=valuation,
    ).invoke(initial)
    degraded = final.get("error") is not None
    return ScanResult(
        scan_id=request.scan_id,
        execution_mode=request.execution_mode,
        status="degraded" if degraded else "complete",
        candidates=final.get("candidates", []),
        evidence=final.get("evidence", []),
        valuation=None if degraded else final.get("valuation"),
        error=final.get("error"),
        timings=final.get("timings", []),
        recognition_mode=recognition.recognition_mode,
        recognition_adapter=recognition.adapter_id,
    )
