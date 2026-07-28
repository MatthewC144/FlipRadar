from __future__ import annotations

import base64
import json
from dataclasses import dataclass
from typing import Any
from typing import Protocol

import httpx

from flipradar_contracts import Candidate, CandidateVerificationResult


class CandidateVerificationPort(Protocol):
    """Provider-neutral boundary for candidate verification."""

    adapter_id: str

    def verify(
        self,
        *,
        frame: bytes,
        candidates: list[Candidate],
    ) -> CandidateVerificationResult:
        """Verify Lens candidates against the captured frame."""
        ...


@dataclass(frozen=True)
class CandidateVerificationRoutingConfig:
    direct_confirm_threshold: float = 0.85


@dataclass(frozen=True)
class DeterministicCandidateVerifier:
    """Fast verifier seam used until a multimodal AI provider is attached.

    This intentionally does not invent a new vehicle identity. It only confirms
    or abstains on the candidates supplied by the recognition node.
    """

    adapter_id: str = "deterministic-candidate-verifier-v1"
    confirmation_threshold: float = 0.35

    def verify(
        self,
        *,
        frame: bytes,
        candidates: list[Candidate],
    ) -> CandidateVerificationResult:
        del frame
        if not candidates:
            return CandidateVerificationResult(
                verifier_id=self.adapter_id,
                status="ambiguous",
                selected_candidate_index=None,
                confidence=0.0,
                pricing_allowed=False,
                supporting_evidence=[],
                conflicts=["No Lens candidates were available to verify."],
                missing_evidence=["Candidate set"],
            )

        top = candidates[0]
        if top.confidence >= self.confirmation_threshold:
            return CandidateVerificationResult(
                verifier_id=self.adapter_id,
                status="confirmed",
                selected_candidate_index=0,
                confidence=top.confidence,
                pricing_allowed=True,
                supporting_evidence=[
                    "Top Lens candidate passes the verification confidence threshold."
                ],
                conflicts=[],
                missing_evidence=[],
            )

        return CandidateVerificationResult(
            verifier_id=self.adapter_id,
            status="ambiguous",
            selected_candidate_index=0,
            confidence=top.confidence,
            pricing_allowed=True,
            supporting_evidence=[],
            conflicts=[
                "Lens title consensus is low; pricing must be treated as high-risk."
            ],
            missing_evidence=[
                "A multimodal verifier should inspect visible packaging and vehicle details before treating this as confirmed."
            ],
        )


@dataclass(frozen=True)
class DisabledCandidateVerifier:
    """Explicit no-op verifier for fast-estimate-only runs.

    Disabled verification is different from deterministic fallback: the system
    intentionally skips identity refinement while preserving the fast estimate
    and surfacing that policy through diagnostics.
    """

    adapter_id: str = "disabled-candidate-verifier-v1"

    def verify(
        self,
        *,
        frame: bytes,
        candidates: list[Candidate],
    ) -> CandidateVerificationResult:
        del frame
        selected = 0 if candidates else None
        confidence = candidates[0].confidence if candidates else 0.0
        return CandidateVerificationResult(
            verifier_id=self.adapter_id,
            status="ambiguous",
            selected_candidate_index=selected,
            confidence=confidence,
            pricing_allowed=bool(candidates),
            supporting_evidence=[],
            conflicts=[],
            missing_evidence=[
                "Candidate verifier is disabled; fast estimate remains available without AI identity refinement."
            ],
        )


class OpenAICandidateVerifier:
    """OpenAI-compatible multimodal verifier for Lens candidate validation."""

    adapter_id = "openai-candidate-verifier-v1"
    endpoint = "https://api.openai.com/v1/responses"

    def __init__(
        self,
        *,
        api_key: str,
        model: str = "gpt-5.6",
        client: httpx.Client | None = None,
        timeout_seconds: float = 8.0,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._client = client or httpx.Client(timeout=timeout_seconds)
        self._timeout_seconds = timeout_seconds

    def verify(
        self,
        *,
        frame: bytes,
        candidates: list[Candidate],
    ) -> CandidateVerificationResult:
        if not candidates:
            return DeterministicCandidateVerifier().verify(
                frame=frame,
                candidates=candidates,
            )
        response = self._client.post(
            self.endpoint,
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            },
            json=self._payload(frame=frame, candidates=candidates[:3]),
            timeout=self._timeout_seconds,
        )
        response.raise_for_status()
        return self._parse_response(response.json(), candidate_count=len(candidates[:3]))

    def _payload(self, *, frame: bytes, candidates: list[Candidate]) -> dict[str, Any]:
        prompt = {
            "task": "Verify which candidate model car is supported by the image.",
            "rules": [
                "Do not invent a new fourth product name.",
                "Only choose among the provided candidates.",
                "If visual evidence is insufficient, return status ambiguous.",
                "pricing_allowed may be true for ambiguous results when there is at least one plausible candidate, but confidence must stay low.",
                "Return JSON only.",
            ],
            "output_schema": {
                "status": "confirmed | ambiguous | rejected | insufficient_image_quality",
                "selected_candidate_index": "0-based integer or null",
                "confidence": "0.0 to 1.0",
                "pricing_allowed": "boolean",
                "supporting_evidence": "short string array",
                "conflicts": "short string array",
                "missing_evidence": "short string array",
            },
            "candidates": [
                {
                    "index": index,
                    "name": candidate.display_name,
                    "lens_confidence": candidate.confidence,
                    "identity_anchors": candidate.identity_anchors or [],
                    "identity_aliases": candidate.identity_aliases or [],
                }
                for index, candidate in enumerate(candidates)
            ],
        }
        encoded = base64.b64encode(frame).decode("ascii")
        return {
            "model": self._model,
            "input": [
                {
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": json.dumps(prompt)},
                        {
                            "type": "input_image",
                            "image_url": f"data:image/jpeg;base64,{encoded}",
                        },
                    ],
                }
            ],
            "max_output_tokens": 350,
        }

    def _parse_response(
        self,
        payload: dict[str, Any],
        *,
        candidate_count: int,
    ) -> CandidateVerificationResult:
        text = _extract_response_text(payload)
        data = _json_object_from_text(text)
        status = data.get("status")
        if status not in {
            "confirmed",
            "ambiguous",
            "rejected",
            "insufficient_image_quality",
        }:
            status = "ambiguous"
        selected = data.get("selected_candidate_index")
        if not isinstance(selected, int) or selected < 0 or selected >= candidate_count:
            selected = None
        confidence = _bounded_float(data.get("confidence"), default=0.0)
        pricing_allowed = bool(data.get("pricing_allowed"))
        if selected is None and status == "confirmed":
            status = "ambiguous"
            pricing_allowed = False
        return CandidateVerificationResult(
            verifier_id=self.adapter_id,
            status=status,
            selected_candidate_index=selected,
            confidence=confidence,
            pricing_allowed=pricing_allowed,
            supporting_evidence=_bounded_string_list(data.get("supporting_evidence")),
            conflicts=_bounded_string_list(data.get("conflicts")),
            missing_evidence=_bounded_string_list(data.get("missing_evidence")),
        )


def reorder_candidates_by_verification(
    candidates: list[Candidate],
    verification: CandidateVerificationResult,
) -> list[Candidate]:
    selected = verification.selected_candidate_index
    if selected is None or selected < 0 or selected >= len(candidates):
        return candidates
    selected_candidate = candidates[selected]
    return [
        selected_candidate,
        *[
            candidate
            for index, candidate in enumerate(candidates)
            if index != selected
        ],
    ]


def _extract_response_text(payload: dict[str, Any]) -> str:
    direct = payload.get("output_text")
    if isinstance(direct, str) and direct.strip():
        return direct
    texts: list[str] = []
    for output in payload.get("output", []):
        if not isinstance(output, dict):
            continue
        for content in output.get("content", []):
            if not isinstance(content, dict):
                continue
            text = content.get("text")
            if isinstance(text, str):
                texts.append(text)
    return "\n".join(texts)


def _json_object_from_text(text: str) -> dict[str, Any]:
    raw = text.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        raw = raw.removeprefix("json").strip()
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        start = raw.find("{")
        end = raw.rfind("}")
        if start < 0 or end <= start:
            raise
        value = json.loads(raw[start : end + 1])
    if not isinstance(value, dict):
        raise ValueError("Verifier response JSON must be an object.")
    return value


def _bounded_float(value: object, *, default: float) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return default
    return min(max(parsed, 0.0), 1.0)


def _bounded_string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    items: list[str] = []
    for item in value[:6]:
        if isinstance(item, str) and item.strip():
            items.append(item.strip()[:160])
    return items
