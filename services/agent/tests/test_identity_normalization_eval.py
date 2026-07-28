from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from flipradar_agent.identity_normalization_eval import (
    IdentityNormalizationDatasetError,
    evaluate_cases,
    load_jsonl,
)

FIXTURE_PATH = (
    Path(__file__).parent
    / "fixtures"
    / "identity_normalization.hotwheels.jsonl"
)


class IdentityNormalizationEvalTests(unittest.TestCase):
    def test_hot_wheels_fixture_exact_match_gate_passes(self) -> None:
        report = evaluate_cases(load_jsonl(FIXTURE_PATH))

        self.assertEqual(report["schema_version"], "identity-normalization-v1")
        self.assertEqual(report["sample_count"], 6)
        self.assertEqual(report["exact_match_count"], 6)
        self.assertEqual(report["exact_match_rate"], 1.0)
        self.assertEqual(report["mismatch_case_ids"], [])

    def test_rejects_duplicate_case_ids(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "duplicate.jsonl"
            item = {
                "schema_version": "identity-normalization-v1",
                "case_id": "duplicate",
                "raw_title": "Hot Wheels Ferrari F40",
                "expected_pricing_keyword": "hot wheels ferrari f40",
            }
            path.write_text(
                json.dumps(item) + "\n" + json.dumps(item) + "\n",
                encoding="utf-8",
            )

            with self.assertRaisesRegex(
                IdentityNormalizationDatasetError,
                "duplicate case_id",
            ):
                load_jsonl(path)


if __name__ == "__main__":
    unittest.main()

