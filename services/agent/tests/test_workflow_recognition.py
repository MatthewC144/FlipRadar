from __future__ import annotations

import unittest

from flipradar_agent.recognition import RecognitionProviderError, RecognitionResult
from flipradar_agent.workflow.recognition import recognize_frame_for_workflow
from flipradar_contracts import Candidate


def candidate(confidence: float = 0.94) -> Candidate:
    return Candidate(
        item_id="candidate-1",
        display_name="Hot Wheels Ferrari F40",
        condition="carded",
        confidence=confidence,
        identity_anchors=["hot wheels", "ferrari", "f40"],
    )


class FakeRecognitionProvider:
    adapter_id = "fake-recognition"
    recognition_mode = "live"

    def __init__(
        self,
        result: RecognitionResult | None = None,
        error: Exception | None = None,
    ) -> None:
        self.result = result
        self.error = error

    def recognize(self, frame: bytes) -> RecognitionResult:
        if self.error is not None:
            raise self.error
        if self.result is None:
            raise RuntimeError("missing fake result")
        return self.result


def recognition_result(
    *,
    disposition: str = "confirmed",
    confidence: float = 0.94,
    recognition_mode: str = "live",
) -> RecognitionResult:
    return RecognitionResult(
        candidates=(candidate(confidence),) if disposition != "unsupported" else (),
        disposition=disposition,  # type: ignore[arg-type]
        recognition_mode=recognition_mode,  # type: ignore[arg-type]
        adapter_id="fake-recognition",
        artifact_id=None,
        artifact_sha256=None,
    )


class WorkflowRecognitionTests(unittest.TestCase):
    def test_confirmed_result_returns_recognized_without_warning(self) -> None:
        outcome = recognize_frame_for_workflow(
            recognition=FakeRecognitionProvider(result=recognition_result()),
            frame=b"frame",
            existing_warnings=[],
        )

        self.assertEqual(outcome.progress_state, "recognized")
        self.assertEqual(outcome.provider_state, "running")
        self.assertEqual(outcome.timing_status, "success")
        self.assertEqual(outcome.error, None)
        self.assertEqual([item.display_name for item in outcome.candidates], ["Hot Wheels Ferrari F40"])
        self.assertEqual(outcome.warnings, [])

    def test_uncertain_result_keeps_candidate_and_adds_low_confidence_warning(self) -> None:
        outcome = recognize_frame_for_workflow(
            recognition=FakeRecognitionProvider(
                result=recognition_result(disposition="uncertain", confidence=0.42)
            ),
            frame=b"frame",
            existing_warnings=["existing warning"],
        )

        self.assertEqual(outcome.progress_state, "recognized")
        self.assertEqual(outcome.provider_state, "running")
        self.assertEqual(outcome.timing_status, "success")
        self.assertEqual(len(outcome.candidates), 1)
        self.assertEqual(outcome.warnings[0], "existing warning")
        self.assertIn("below 60%", outcome.warnings[1])

    def test_timeout_error_maps_to_retryable_degraded_domain_error(self) -> None:
        outcome = recognize_frame_for_workflow(
            recognition=FakeRecognitionProvider(
                error=RecognitionProviderError("RECOGNITION_TIMEOUT")
            ),
            frame=b"frame",
            existing_warnings=[],
        )

        self.assertEqual(outcome.progress_state, "degraded")
        self.assertEqual(outcome.provider_state, "degraded")
        self.assertEqual(outcome.timing_status, "error")
        self.assertEqual(outcome.candidates, [])
        self.assertIsNotNone(outcome.error)
        self.assertEqual(outcome.error.code, "RECOGNITION_TIMEOUT")
        self.assertTrue(outcome.error.retryable)

    def test_unsupported_live_result_maps_to_unrecognized_domain_error(self) -> None:
        outcome = recognize_frame_for_workflow(
            recognition=FakeRecognitionProvider(
                result=recognition_result(disposition="unsupported")
            ),
            frame=b"frame",
            existing_warnings=[],
        )

        self.assertEqual(outcome.progress_state, "degraded")
        self.assertEqual(outcome.provider_state, "degraded")
        self.assertEqual(outcome.timing_status, "error")
        self.assertEqual(outcome.candidates, [])
        self.assertIsNotNone(outcome.error)
        self.assertEqual(outcome.error.code, "UNSUPPORTED_OR_UNRECOGNIZED_ITEM")
        self.assertIn("no usable product candidates", outcome.error.message)
        self.assertFalse(outcome.error.retryable)


if __name__ == "__main__":
    unittest.main()
