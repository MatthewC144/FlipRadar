from __future__ import annotations

import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from flipradar_agent.comp_relevance_eval_v2 import (
    IdentityProfile,
    TwoAxisCase,
    TwoAxisDatasetError,
    evaluate_cases,
    load_identity_profiles,
    load_jsonl,
)


FIXTURE = (
    Path(__file__).parent
    / "fixtures"
    / "sold_comp_relevance_v2.synthetic.jsonl"
)
HOT_WHEELS_REGRESSION_FIXTURE = (
    Path(__file__).parent
    / "fixtures"
    / "sold_comp_relevance_v2.hotwheels_regression.jsonl"
)


class SoldCompRelevanceEvalV2Tests(unittest.TestCase):
    def test_fixture_reports_independent_axis_metrics(self) -> None:
        report = evaluate_cases(load_jsonl(FIXTURE))

        self.assertEqual(report["sample_count"], 4)
        self.assertEqual(
            report["candidate_match"]["confusion_matrix"],
            {
                "true_positive": 2,
                "false_positive": 1,
                "false_negative": 0,
                "true_negative": 1,
            },
        )
        self.assertEqual(report["candidate_match"]["precision"], 0.6667)
        self.assertEqual(report["candidate_match"]["recall"], 1.0)
        self.assertEqual(
            report["valuation_eligible"]["confusion_matrix"],
            {
                "true_positive": 1,
                "false_positive": 1,
                "false_negative": 0,
                "true_negative": 2,
            },
        )
        self.assertEqual(report["valuation_eligible"]["precision"], 0.5)
        self.assertEqual(report["valuation_eligible"]["recall"], 1.0)

    def test_loader_rejects_invalid_implication_and_unknown_fields(self) -> None:
        invalid = {
            "schema_version": "sold-comp-relevance-v2",
            "case_id": "invalid",
            "candidate_name": "Hot Wheels Porsche",
            "listing_title": "Hot Wheels Porsche Carded",
            "expected_candidate_match": False,
            "expected_valuation_eligible": True,
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.jsonl"
            path.write_text(json.dumps(invalid), encoding="utf-8")
            with self.assertRaisesRegex(
                TwoAxisDatasetError,
                "valuation eligible requires candidate match",
            ):
                load_jsonl(path)

            path.write_text(
                json.dumps(
                    {
                        **invalid,
                        "expected_candidate_match": True,
                        "unexpected": "field",
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(
                TwoAxisDatasetError,
                "unknown fields",
            ):
                load_jsonl(path)

    def test_threshold_is_configurable_and_bounded(self) -> None:
        cases = [
            TwoAxisCase(
                case_id="partial",
                candidate_name="Hot Wheels Porsche 911 Rallye",
                listing_title="Hot Wheels Porsche",
                expected_candidate_match=True,
                expected_valuation_eligible=True,
            )
        ]
        report = evaluate_cases(cases, identity_threshold=Decimal("0.40"))
        self.assertEqual(
            report["candidate_match"]["confusion_matrix"]["true_positive"],
            1,
        )
        with self.assertRaisesRegex(ValueError, "between 0 and 1"):
            evaluate_cases(cases, identity_threshold=Decimal("1.01"))

    def test_profile_manifest_and_evaluation_use_structured_matcher(self) -> None:
        manifest = {
            "schema_version": "sold-comp-identity-profiles-v1",
            "profiles": [
                {
                    "candidate_name": "Hot Wheels Prince Skyline GT",
                    "identity_anchors": ["prince", "skyline", "gt"],
                    "identity_aliases": [],
                }
            ],
        }
        cases = [
            TwoAxisCase(
                case_id="profile-miss",
                candidate_name="Hot Wheels Prince Skyline GT",
                listing_title="Hot Wheels Nissan Skyline GT-R",
                expected_candidate_match=False,
                expected_valuation_eligible=False,
            )
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "profiles.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            profiles = load_identity_profiles(path)
        report = evaluate_cases(cases, identity_profiles=profiles)
        self.assertIsInstance(
            profiles["Hot Wheels Prince Skyline GT"],
            IdentityProfile,
        )
        self.assertEqual(report["identity_profile_case_count"], 1)
        self.assertEqual(
            report["candidate_match"]["confusion_matrix"]["true_negative"],
            1,
        )

    def test_hot_wheels_regression_fixture_rejects_recent_sold_pollution(self) -> None:
        report = evaluate_cases(load_jsonl(HOT_WHEELS_REGRESSION_FIXTURE))

        self.assertEqual(report["sample_count"], 5)
        self.assertEqual(report["candidate_match"]["false_positive_case_ids"], [])
        self.assertEqual(report["valuation_eligible"]["false_positive_case_ids"], [])
        self.assertEqual(report["valuation_eligible"]["confusion_matrix"]["true_positive"], 2)
        self.assertEqual(report["valuation_eligible"]["confusion_matrix"]["true_negative"], 3)
