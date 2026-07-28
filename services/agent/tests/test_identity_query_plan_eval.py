from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from flipradar_agent.identity_query_plan_eval import (
    IdentityQueryPlanDatasetError,
    evaluate_cases,
    load_jsonl,
)

FIXTURE_PATH = (
    Path(__file__).parent / "fixtures" / "identity_query_plan.hotwheels.jsonl"
)


class IdentityQueryPlanEvalTests(unittest.TestCase):
    def test_hot_wheels_identity_query_plan_fixture_gate_passes(self) -> None:
        report = evaluate_cases(load_jsonl(FIXTURE_PATH))

        self.assertEqual(report["schema_version"], "identity-query-plan-v1")
        self.assertEqual(report["sample_count"], 30)
        self.assertEqual(report["exact_match_count"], 30)
        self.assertEqual(report["exact_match_rate"], 1.0)
        self.assertEqual(report["mismatch_case_ids"], [])

    def test_rejects_duplicate_case_ids(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "duplicate.jsonl"
            item = {
                "schema_version": "identity-query-plan-v1",
                "case_id": "duplicate",
                "raw_title": "Hot Wheels Ferrari F40",
                "expected_brand": "Hot Wheels",
                "expected_casting": "Ferrari F40",
                "expected_release_year": None,
                "expected_color": None,
                "expected_packaging": "Carded",
                "expected_rarity_variant": None,
                "expected_primary_query": "hot wheels ferrari f40",
                "expected_required_anchors": ["Ferrari F40"],
            }
            path.write_text(
                json.dumps(item) + "\n" + json.dumps(item) + "\n",
                encoding="utf-8",
            )

            with self.assertRaisesRegex(
                IdentityQueryPlanDatasetError,
                "duplicate case_id",
            ):
                load_jsonl(path)


if __name__ == "__main__":
    unittest.main()
