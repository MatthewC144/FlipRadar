from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

from flipradar_agent.diagnostics import ProviderTiming, ProviderTimingStore
from flipradar_agent.storage import AgentStorage


SCRIPT_PATH = (
    Path(__file__).parents[1]
    / "scripts"
    / "analyze_timings.py"
)


def load_analyzer_module():
    spec = importlib.util.spec_from_file_location("analyze_timings", SCRIPT_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not load analyze_timings.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["analyze_timings"] = module
    spec.loader.exec_module(module)
    return module


class AnalyzeTimingsTests(unittest.TestCase):
    def test_render_timing_report_summarizes_provider_cache_and_errors(self) -> None:
        analyzer = load_analyzer_module()
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()
            timings = ProviderTimingStore(storage)
            timings.record(
                ProviderTiming(
                    provider_id="serper-lens",
                    stage="recognize_item",
                    status="success",
                    duration_ms=100,
                    normalized_count=3,
                    cache_state="miss",
                )
            )
            timings.record(
                ProviderTiming(
                    provider_id="serper-lens",
                    stage="recognize_item",
                    status="success",
                    duration_ms=5,
                    normalized_count=3,
                    cache_state="fresh_hit",
                )
            )
            timings.record(
                ProviderTiming(
                    provider_id="serper-lens",
                    stage="recognize_item",
                    status="success",
                    duration_ms=6,
                    normalized_count=3,
                    cache_state="stale_hit",
                )
            )
            timings.record(
                ProviderTiming(
                    provider_id="apify-sold",
                    stage="retrieve_comps",
                    status="error",
                    duration_ms=22000,
                    keyword="hot wheels ferrari f40",
                    error_code="COMP_TIMEOUT",
                    normalized_count=0,
                    cache_state="miss",
                )
            )

            report = analyzer.render_timing_report(storage.path)

        self.assertIn("Rows: 4", report)
        self.assertIn("serper-lens / recognize_item", report)
        self.assertIn("usable_hit_rate=66.7% (2/3; fresh=1, stale=1)", report)
        self.assertIn("apify-sold / retrieve_comps / COMP_TIMEOUT: 1", report)
        self.assertIn("hot wheels ferrari f40", report)
        self.assertIn("avg_normalized_count", report)

    def test_render_timing_report_handles_missing_database(self) -> None:
        analyzer = load_analyzer_module()
        report = analyzer.render_timing_report(Path("/tmp/does-not-exist-flipradar.db"))

        self.assertIn("Rows: 0", report)
        self.assertIn("No provider timing rows found.", report)


if __name__ == "__main__":
    unittest.main()
