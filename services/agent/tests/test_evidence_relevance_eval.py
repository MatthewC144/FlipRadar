from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from flipradar_agent.evidence_relevance_eval import (
    EvidenceRelevanceDatasetError,
    evaluate_cases,
    load_jsonl,
)

FIXTURE_PATH = (
    Path(__file__).parent
    / "fixtures"
    / "evidence_relevance.hotwheels.jsonl"
)


class EvidenceRelevanceEvalTests(unittest.TestCase):
    def test_hot_wheels_fixture_gate_passes(self) -> None:
        report = evaluate_cases(load_jsonl(FIXTURE_PATH))

        self.assertEqual(report["schema_version"], "evidence-relevance-v1")
        self.assertEqual(report["sample_count"], 10)
        acceptance = report["acceptance"]
        self.assertEqual(acceptance["confusion_matrix"]["false_positive"], 0)
        self.assertEqual(acceptance["confusion_matrix"]["false_negative"], 0)
        self.assertEqual(acceptance["precision"], 1.0)
        self.assertEqual(acceptance["recall"], 1.0)
        self.assertEqual(acceptance["f1"], 1.0)

    def test_rejects_duplicate_case_ids(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "duplicate.jsonl"
            item = {
                "schema_version": "evidence-relevance-v1",
                "case_id": "duplicate",
                "normalized_identity": "hot wheels ferrari f40",
                "source_title": "Hot Wheels Ferrari F40",
                "identity_match": 0.9,
                "evidence_kind": "active_listing_proxy",
                "expected_accepted": True,
            }
            path.write_text(
                json.dumps(item) + "\n" + json.dumps(item) + "\n",
                encoding="utf-8",
            )

            with self.assertRaisesRegex(
                EvidenceRelevanceDatasetError,
                "duplicate case_id",
            ):
                load_jsonl(path)


if __name__ == "__main__":
    unittest.main()
