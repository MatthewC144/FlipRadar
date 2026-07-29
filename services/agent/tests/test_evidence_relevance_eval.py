from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from flipradar_agent.evidence_relevance_eval import (
    EvidenceRelevanceDatasetError,
    evaluate_cases,
    load_jsonl,
    quality_gate_passed,
)

FIXTURE_PATH = (
    Path(__file__).parent
    / "fixtures"
    / "evidence_relevance.hotwheels.jsonl"
)


class EvidenceRelevanceEvalTests(unittest.TestCase):
    def test_hot_wheels_fixture_gate_passes(self) -> None:
        cases = load_jsonl(FIXTURE_PATH)
        report = evaluate_cases(cases)

        self.assertEqual(report["schema_version"], "evidence-relevance-v1")
        self.assertEqual(report["sample_count"], 100)
        self.assertGreaterEqual(
            sum(case.case_id.startswith("provider-") for case in cases),
            90,
        )
        self.assertGreaterEqual(
            sum(case.evidence_kind == "active_listing_proxy" for case in cases),
            70,
        )
        self.assertGreaterEqual(
            sum(case.evidence_kind == "sold_transaction" for case in cases),
            25,
        )
        self.assertGreaterEqual(sum(case.expected_accepted for case in cases), 40)
        self.assertGreaterEqual(sum(not case.expected_accepted for case in cases), 50)
        self.assertGreaterEqual(
            sum(
                case.evidence_kind == "sold_transaction" and case.expected_accepted
                for case in cases
            ),
            15,
        )
        self.assertGreaterEqual(
            sum(
                "marketplace_listing_form_ineligible"
                in case.expected_rejection_reasons
                for case in cases
            ),
            30,
        )
        self.assertGreaterEqual(
            sum(
                "identity_match_below_evidence_threshold"
                in case.expected_rejection_reasons
                for case in cases
            ),
            8,
        )
        self.assertGreaterEqual(
            sum(
                "high_active_asking_supported_by_identity_signal"
                in case.expected_risk_flags
                for case in cases
            ),
            10,
        )
        self.assertGreaterEqual(
            sum(
                "active_asking_relative_outlier_without_support"
                in case.expected_rejection_reasons
                for case in cases
            ),
            10,
        )
        self.assertGreaterEqual(
            sum(bool(case.peer_amounts) for case in cases),
            10,
        )
        acceptance = report["acceptance"]
        self.assertEqual(acceptance["confusion_matrix"]["false_positive"], 0)
        self.assertEqual(acceptance["confusion_matrix"]["false_negative"], 0)
        self.assertEqual(acceptance["precision"], 1.0)
        self.assertEqual(acceptance["recall"], 1.0)
        self.assertEqual(acceptance["f1"], 1.0)
        self.assertEqual(acceptance["valuation_contamination_case_ids"], [])
        reasons = report["rejection_reasons"]
        self.assertEqual(reasons["applicable_count"], 55)
        self.assertEqual(reasons["exact_match_rate"], 1.0)
        self.assertEqual(reasons["mismatch_case_ids"], [])
        self.assertIn(
            "marketplace_listing_form_ineligible",
            reasons["labels"],
        )
        self.assertIn(
            "identity_match_below_evidence_threshold",
            reasons["labels"],
        )
        self.assertIn(
            "active_asking_relative_outlier_without_support",
            reasons["labels"],
        )
        risk_flags = report["risk_flags"]
        self.assertEqual(risk_flags["applicable_count"], 45)
        self.assertEqual(risk_flags["exact_match_rate"], 1.0)
        self.assertEqual(risk_flags["mismatch_case_ids"], [])
        self.assertIn(
            "high_active_asking_needs_manual_verification",
            risk_flags["labels"],
        )
        self.assertIn(
            "high_active_asking_supported_by_identity_signal",
            risk_flags["labels"],
        )
        self.assertTrue(quality_gate_passed(report))

    def test_reports_reason_and_risk_mismatches(self) -> None:
        cases = load_jsonl(FIXTURE_PATH)
        mutated = [
            case
            for case in cases
            if case.case_id
            in {"honda-civic-active-lot", "cadillac-cien-sth-high-price"}
        ]
        mutated[0] = mutated[0].__class__(
            **{
                **mutated[0].__dict__,
                "expected_rejection_reasons": ("wrong_casting",),
            }
        )
        mutated[1] = mutated[1].__class__(
            **{
                **mutated[1].__dict__,
                "expected_risk_flags": ("needs_manual_price_verification",),
            }
        )

        report = evaluate_cases(mutated)

        self.assertEqual(
            report["rejection_reasons"]["mismatch_case_ids"],
            ["honda-civic-active-lot"],
        )
        self.assertEqual(
            report["rejection_reasons"]["missing_by_label"],
            {"wrong_casting": 1},
        )
        self.assertEqual(
            report["rejection_reasons"]["unexpected_by_label"],
            {"marketplace_listing_form_ineligible": 1},
        )
        self.assertEqual(
            report["risk_flags"]["mismatch_case_ids"],
            ["cadillac-cien-sth-high-price"],
        )
        self.assertEqual(
            report["risk_flags"]["missing_by_label"],
            {"needs_manual_price_verification": 1},
        )
        self.assertEqual(
            report["risk_flags"]["unexpected_by_label"],
            {"high_active_asking_supported_by_identity_signal": 1},
        )
        self.assertFalse(quality_gate_passed(report))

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

    def test_rejects_invalid_expected_reason_shape(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid-reasons.jsonl"
            item = {
                "schema_version": "evidence-relevance-v1",
                "case_id": "invalid-reasons",
                "normalized_identity": "hot wheels ferrari f40",
                "source_title": "Hot Wheels Ferrari F40",
                "identity_match": 0.9,
                "evidence_kind": "active_listing_proxy",
                "expected_accepted": False,
                "expected_rejection_reasons": "wrong_casting",
            }
            path.write_text(json.dumps(item) + "\n", encoding="utf-8")

            with self.assertRaisesRegex(
                EvidenceRelevanceDatasetError,
                "expected_rejection_reasons must be an array",
            ):
                load_jsonl(path)

    def test_rejects_accepted_case_with_expected_rejection_reason(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "accepted-with-reason.jsonl"
            item = {
                "schema_version": "evidence-relevance-v1",
                "case_id": "accepted-with-reason",
                "normalized_identity": "hot wheels ferrari f40",
                "source_title": "Hot Wheels Ferrari F40",
                "identity_match": 0.9,
                "evidence_kind": "active_listing_proxy",
                "expected_accepted": True,
                "expected_rejection_reasons": ["wrong_casting"],
            }
            path.write_text(json.dumps(item) + "\n", encoding="utf-8")

            with self.assertRaisesRegex(
                EvidenceRelevanceDatasetError,
                "accepted cases cannot expect rejection reasons",
            ):
                load_jsonl(path)

    def test_rejects_rejected_case_with_expected_risk_flag(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rejected-with-risk.jsonl"
            item = {
                "schema_version": "evidence-relevance-v1",
                "case_id": "rejected-with-risk",
                "normalized_identity": "hot wheels ferrari f40",
                "source_title": "Hot Wheels Ferrari F40",
                "identity_match": 0.1,
                "evidence_kind": "active_listing_proxy",
                "expected_accepted": False,
                "expected_risk_flags": ["high_active_asking_needs_manual_verification"],
            }
            path.write_text(json.dumps(item) + "\n", encoding="utf-8")

            with self.assertRaisesRegex(
                EvidenceRelevanceDatasetError,
                "rejected cases cannot expect risk flags",
            ):
                load_jsonl(path)


if __name__ == "__main__":
    unittest.main()
