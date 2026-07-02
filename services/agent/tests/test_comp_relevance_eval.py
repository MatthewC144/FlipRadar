from __future__ import annotations

import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from flipradar_agent.comp_relevance_eval import (
    RelevanceCase,
    RelevanceDatasetError,
    evaluate_cases,
    load_jsonl,
    write_disagreement_tsv,
)


FIXTURE = (
    Path(__file__).parent
    / "fixtures"
    / "sold_comp_relevance.synthetic.jsonl"
)


class SoldCompRelevanceEvalTests(unittest.TestCase):
    def test_fixture_reports_confusion_matrix_and_failure_ids(self) -> None:
        report = evaluate_cases(load_jsonl(FIXTURE))

        self.assertEqual(report["sample_count"], 4)
        self.assertEqual(
            report["confusion_matrix"],
            {
                "true_positive": 1,
                "false_positive": 1,
                "false_negative": 0,
                "true_negative": 2,
            },
        )
        self.assertEqual(report["precision"], 0.5)
        self.assertEqual(report["recall"], 1.0)
        self.assertEqual(
            report["false_positive_case_ids"],
            ["false-positive-overlap"],
        )

    def test_threshold_is_configurable_and_bounded(self) -> None:
        cases = [
            RelevanceCase(
                case_id="partial",
                candidate_name="Hot Wheels Porsche 911 Rallye",
                listing_title="Hot Wheels Porsche",
                expected_relevant=True,
            )
        ]
        report = evaluate_cases(cases, identity_threshold=Decimal("0.40"))
        self.assertEqual(report["confusion_matrix"]["true_positive"], 1)

        with self.assertRaisesRegex(ValueError, "between 0 and 1"):
            evaluate_cases(cases, identity_threshold=Decimal("1.01"))

    def test_loader_rejects_duplicate_ids_and_unknown_fields(self) -> None:
        valid = {
            "schema_version": "sold-comp-relevance-v1",
            "case_id": "duplicate",
            "candidate_name": "Hot Wheels Porsche",
            "listing_title": "Hot Wheels Porsche Carded",
            "expected_relevant": True,
        }
        with tempfile.TemporaryDirectory() as directory:
            duplicate_path = Path(directory) / "duplicate.jsonl"
            duplicate_path.write_text(
                f"{json.dumps(valid)}\n{json.dumps(valid)}\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(
                RelevanceDatasetError, "duplicate case_id"
            ):
                load_jsonl(duplicate_path)

            unknown_path = Path(directory) / "unknown.jsonl"
            unknown_path.write_text(
                json.dumps({**valid, "unexpected": "field"}),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(
                RelevanceDatasetError, "unknown fields"
            ):
                load_jsonl(unknown_path)

    def test_disagreement_review_excludes_model_answers(self) -> None:
        cases = load_jsonl(FIXTURE)
        report = evaluate_cases(cases)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "review.tsv"
            write_disagreement_tsv(output, cases, report)
            text = output.read_text(encoding="utf-8")
        self.assertIn("false-positive-overlap", text)
        self.assertIn("review_label", text)
        self.assertNotIn("predicted_relevant", text)
        self.assertNotIn("identity_match", text)
