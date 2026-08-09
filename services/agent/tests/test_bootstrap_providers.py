from __future__ import annotations

import unittest
from unittest.mock import patch

from flipradar_agent.bootstrap.providers import build_provider_runtime
from flipradar_agent.bootstrap.settings import load_agent_settings
from flipradar_agent.comp import CompQuery
from flipradar_agent.recognition import RecognitionResult
from flipradar_contracts import Candidate


class FakeRecognition:
    adapter_id = "fake-recognition"
    recognition_mode = "live"

    def recognize(self, frame: bytes) -> RecognitionResult:
        del frame
        return RecognitionResult(
            candidates=(
                Candidate(
                    item_id="fake",
                    display_name="Hot Wheels Porsche 911 GT3 RS",
                    condition="carded",
                    confidence=0.9,
                ),
            ),
            disposition="confirmed",
            recognition_mode="live",
            adapter_id=self.adapter_id,
            artifact_id=None,
            artifact_sha256=None,
        )


class FakeCompProvider:
    adapter_id = "fake-comp"

    def retrieve(self, query: CompQuery):
        del query
        return []


class ProviderBootstrapTests(unittest.TestCase):
    def test_demo_runtime_uses_fixture_comps_and_demo_recognition(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "FLIPRADAR_RECOGNITION_PROVIDER": "demo",
                "FLIPRADAR_ACTIVE_PRICE_PROVIDER": "",
                "FLIPRADAR_SOLD_PRICE_PROVIDER": "",
            },
            clear=False,
        ):
            runtime = build_provider_runtime(
                settings=load_agent_settings(),
                job_store=None,
            )

        self.assertEqual(runtime.recognition.recognition_mode, "demo")
        self.assertEqual(runtime.active_price_provider_id, "none")
        self.assertEqual(
            runtime.provider_selection["requested_recognition_provider"],
            "demo",
        )
        self.assertEqual(runtime.provider_selection["requested_comp_provider"], "default")

    def test_injected_runtime_preserves_provider_selection_labels(self) -> None:
        runtime = build_provider_runtime(
            settings=load_agent_settings(),
            job_store=None,
            recognition_adapter=FakeRecognition(),
            comp_adapter=FakeCompProvider(),
        )

        self.assertEqual(runtime.recognition.adapter_id, "fake-recognition")
        self.assertEqual(runtime.comps.adapter_id, "fake-comp")
        self.assertIsNone(runtime.late_sold_provider)
        self.assertEqual(runtime.active_price_provider_id, "injected")
        self.assertEqual(
            runtime.provider_selection["requested_recognition_provider"],
            "injected",
        )
        self.assertEqual(runtime.provider_selection["requested_comp_provider"], "injected")

    def test_live_active_provider_can_disable_late_sold_provider(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "FLIPRADAR_RECOGNITION_PROVIDER": "serper-lens",
                "FLIPRADAR_ACTIVE_PRICE_PROVIDER": "serper-shopping",
                "FLIPRADAR_SOLD_PRICE_PROVIDER": "disabled",
            },
            clear=False,
        ):
            runtime = build_provider_runtime(
                settings=load_agent_settings(),
                job_store=None,
                recognition_adapter=FakeRecognition(),
            )

        self.assertEqual(
            runtime.comps.adapter_id,
            "serper-google-shopping-active-v1",
        )
        self.assertIsNone(runtime.late_sold_provider)
        self.assertEqual(
            runtime.provider_selection["requested_comp_provider"],
            "serper-shopping",
        )


if __name__ == "__main__":
    unittest.main()
