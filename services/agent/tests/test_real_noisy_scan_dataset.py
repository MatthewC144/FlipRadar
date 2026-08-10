from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from flipradar_agent.scan_dataset_collection import write_scan_case_draft
from flipradar_agent.real_noisy_scan_dataset import (
    RealNoisyScanDatasetError,
    validate_dataset,
)
from flipradar_agent.real_noisy_scan_labeling import (
    _read_xlsx_rows,
    audit_balanced_acceptance,
    compare_evidence_decision_strictness,
    export_evidence_labeling_queue,
    export_labeling_queue,
    infer_evidence_decisions_from_human_identity,
    infer_failure_categories_from_identity_diff,
)
from flipradar_agent.real_noisy_scan_comparison import (
    evaluate_real_noisy_scan_variants,
)
from flipradar_agent.candidate_selection_replay import (
    replay_candidate_selection,
)
from flipradar_contracts import (
    Candidate,
    Money,
    PriceEvidence,
    ScanResult,
    StageTiming,
    WorkflowDiagnostics,
)


REPO_MANIFEST = (
    Path(__file__).parent
    / "fixtures"
    / "real-noisy-scans"
    / "manifest.json"
)


class RealNoisyScanDatasetTests(unittest.TestCase):
    @unittest.skipUnless(
        REPO_MANIFEST.exists(),
        "local real-noisy scan dataset is ignored and not included in public repo",
    )
    def test_repository_manifest_is_valid_draft_dataset(self) -> None:
        report = validate_dataset(REPO_MANIFEST)
        manifest = json.loads(REPO_MANIFEST.read_text(encoding="utf-8"))

        self.assertEqual(report["dataset_id"], "real-noisy-scans")
        self.assertEqual(report["dataset_version"], "real-noisy-scans-v1")
        self.assertEqual(report["case_count"], len(manifest["cases"]))
        self.assertFalse(report["strict_ready"])
        self.assertTrue(report["strict_errors"])

    @unittest.skipUnless(
        REPO_MANIFEST.exists(),
        "local real-noisy scan dataset is ignored and not included in public repo",
    )
    def test_strict_mode_requires_prd_minimums(self) -> None:
        with self.assertRaisesRegex(
            RealNoisyScanDatasetError,
            "human-labeled|failure categories|label every evidence row",
        ):
            validate_dataset(REPO_MANIFEST, enforce_minimum=True)

    def test_strict_mode_allows_empty_failure_categories_for_exact_keyword_match(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "cases").mkdir()
            cases: list[str] = []
            for index in range(50):
                case_id = f"hotwheels-{index:03d}"
                case = _valid_case(case_id=case_id)
                case["failure_categories"] = []
                case["variant_snapshots"] = [
                    _variant_snapshot(
                        mode="deterministic",
                        selected_pricing_keyword="hot wheels ferrari f40 red",
                        selected_candidate_name="Hot Wheels Ferrari F40 Red",
                        timings_ms={"recognize_item": 1},
                    )
                ]
                path = root / "cases" / f"{case_id}.json"
                path.write_text(json.dumps(case), encoding="utf-8")
                cases.append(f"cases/{case_id}.json")
            manifest = _manifest(cases=cases)
            manifest["minimum_failure_category_count"] = 0
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            report = validate_dataset(manifest_path, enforce_minimum=True)

        self.assertTrue(report["strict_ready"])
        self.assertEqual(report["failure_categories"], {})

    def test_validates_sanitized_case_and_reports_coverage(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "cases").mkdir()
            case = _valid_case(case_id="hotwheels-001")
            (root / "cases" / "hotwheels-001.json").write_text(
                json.dumps(case),
                encoding="utf-8",
            )
            manifest = _manifest(cases=["cases/hotwheels-001.json"])
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            report = validate_dataset(manifest_path)

        self.assertEqual(report["case_count"], 1)
        self.assertEqual(report["ordered_case_ids"], ["hotwheels-001"])
        self.assertEqual(
            report["failure_categories"],
            {"marketplace_wrapper_pollution": 1, "wrong_casting": 1},
        )
        self.assertEqual(report["label_confidence_counts"], {"confirmed": 1})

    def test_validates_local_visual_reference_without_raw_frame_payload(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "cases").mkdir()
            frame_bytes = b"fake-jpeg"
            frame_path = root / "cases" / "hotwheels-001-frame.jpg"
            frame_path.write_bytes(frame_bytes)
            case = _valid_case(case_id="hotwheels-001")
            case["visual_reference"] = {
                "frame_path": "cases/hotwheels-001-frame.jpg",
                "sha256": "5025bf2ab6d3585c08d78e3fbe0b7f77e3b4b7d2dfd8fbfd7363703b1626abde",
                "content_type": "image/jpeg",
                "size_bytes": len(frame_bytes),
                "review_status": "pending_human_label",
            }
            (root / "cases" / "hotwheels-001.json").write_text(
                json.dumps(case),
                encoding="utf-8",
            )
            manifest_path = root / "manifest.json"
            manifest_path.write_text(
                json.dumps(_manifest(cases=["cases/hotwheels-001.json"])),
                encoding="utf-8",
            )

            report = validate_dataset(manifest_path)

        self.assertEqual(report["case_count"], 1)

    def test_writes_pending_human_label_case_draft_from_scan_result(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "cases").mkdir()
            (root / "manifest.json").write_text(
                json.dumps(_manifest(cases=[])),
                encoding="utf-8",
            )

            result = write_scan_case_draft(
                dataset_root=root,
                case_id="hotwheels-001",
                scan=_scan_result(),
                frame_bytes=b"fake-jpeg",
                frame_content_type="image/jpeg",
                variant_mode="deterministic",
            )

            case = json.loads(result.case_path.read_text(encoding="utf-8"))
            report = validate_dataset(root / "manifest.json")
            manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))

        self.assertEqual(report["case_count"], 1)
        self.assertEqual(
            manifest["cases"],
            [{"case_id": "hotwheels-001", "path": "cases/hotwheels-001.json"}],
        )
        self.assertEqual(case["review_status"], "pending_human_label")
        self.assertEqual(case["failure_categories"], [])
        self.assertEqual(case["visual_reference"]["frame_path"], "cases/hotwheels-001-frame.jpg")
        self.assertEqual(case["recognition"]["raw_candidates"][0]["display_name"], "Hot Wheels Ferrari F40 Red")
        self.assertEqual(case["evidence"]["expected_decisions"], [])
        self.assertEqual(case["variant_snapshots"][0]["mode"], "deterministic")
        self.assertEqual(case["variant_snapshots"][0]["active_evidence_count"], 1)

    def test_exports_human_labeling_queue_without_inferring_ground_truth(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "cases").mkdir()
            case = _valid_case(case_id="hotwheels-001")
            case["review_status"] = "pending_human_label"
            case["label_confidence"] = "ambiguous"
            case["failure_categories"] = []
            case["recognition"]["expected_candidate"] = None
            case["identity"] = {
                "expected_brand": None,
                "expected_year": None,
                "expected_casting": None,
                "expected_series": None,
                "expected_variant": None,
                "expected_pricing_keyword": None,
                "critical_tokens": [],
            }
            case["variant_snapshots"] = [
                {
                    "mode": "deterministic",
                    "variant_id": "deterministic",
                    "status": "complete",
                    "candidate_count": 1,
                    "selected_candidate_name": "Amazon.com: Hot Wheels Ferrari F40 Red",
                    "selected_pricing_keyword": "hot wheels ferrari f40 red",
                    "identity_provider": "deterministic-identity-normalizer-v1",
                    "evidence_verifier_provider": "deterministic-evidence-relevance-v1",
                    "candidate_verifier_provider": "deterministic-candidate-verifier-v1",
                    "active_evidence_count": 1,
                    "sold_evidence_count": 0,
                    "evidence_decision_count": 0,
                    "valuation_evidence_kind": "active_listing_proxy",
                    "valuation_available": True,
                    "error_code": None,
                    "warnings": [],
                    "timings_ms": {"retrieve_comps": 12},
                }
            ]
            (root / "cases" / "hotwheels-001-frame.jpg").write_bytes(b"fake-jpeg")
            (root / "cases" / "hotwheels-001.json").write_text(
                json.dumps(case),
                encoding="utf-8",
            )
            (root / "manifest.json").write_text(
                json.dumps(_manifest(cases=["cases/hotwheels-001.json"])),
                encoding="utf-8",
            )

            result = export_labeling_queue(
                manifest_path=root / "manifest.json",
                output_dir=root / "labeling",
            )

            csv_text = result.csv_path.read_text(encoding="utf-8")
            markdown_text = result.markdown_path.read_text(encoding="utf-8")
            summary = json.loads(result.summary_path.read_text(encoding="utf-8"))
            xlsx_exists = result.xlsx_path.exists()

        self.assertEqual(result.case_count, 1)
        self.assertEqual(summary["pending_case_count"], 1)
        self.assertEqual(summary["xlsx_path"], str(result.xlsx_path))
        self.assertTrue(xlsx_exists)
        self.assertIn("human_expected_candidate", csv_text)
        self.assertIn("hotwheels-001", csv_text)
        self.assertIn("Hot Wheels Ferrari F40 Red", markdown_text)
        self.assertIn("Human label template", markdown_text)
        self.assertNotIn("human_expected_candidate,Hot Wheels", csv_text)

    def test_exports_identity_labeling_xlsx_with_existing_human_labels(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "cases").mkdir()
            case = _valid_case(case_id="hotwheels-001")
            case["review_status"] = "pending_human_label"
            case["label_notes"] = "Human identity label synced."
            case["recognition"]["expected_candidate"] = "Hot Wheels Ferrari F40 Red"
            case["identity"]["expected_brand"] = "Hot Wheels"
            case["identity"]["expected_casting"] = "Ferrari F40"
            case["identity"]["expected_variant"] = "Red"
            case["identity"]["expected_pricing_keyword"] = "hot wheels ferrari f40 red"
            (root / "cases" / "hotwheels-001-frame.jpg").write_bytes(b"fake-jpeg")
            (root / "cases" / "hotwheels-001.json").write_text(
                json.dumps(case),
                encoding="utf-8",
            )
            (root / "manifest.json").write_text(
                json.dumps(_manifest(cases=["cases/hotwheels-001.json"])),
                encoding="utf-8",
            )

            result = export_labeling_queue(
                manifest_path=root / "manifest.json",
                output_dir=root / "labeling",
            )
            rows = _read_xlsx_rows(result.xlsx_path)

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["human_expected_candidate"], "Hot Wheels Ferrari F40 Red")
        self.assertEqual(rows[0]["human_expected_brand"], "Hot Wheels")
        self.assertEqual(rows[0]["human_expected_casting"], "Ferrari F40")
        self.assertEqual(
            rows[0]["human_expected_pricing_keyword"],
            "hot wheels ferrari f40 red",
        )

    def test_exports_evidence_labeling_queue_with_existing_decisions(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "cases").mkdir()
            case = _valid_case(case_id="hotwheels-001")
            (root / "cases" / "hotwheels-001-frame.jpg").write_bytes(b"fake-jpeg")
            (root / "cases" / "hotwheels-001.json").write_text(
                json.dumps(case),
                encoding="utf-8",
            )
            (root / "manifest.json").write_text(
                json.dumps(_manifest(cases=["cases/hotwheels-001.json"])),
                encoding="utf-8",
            )

            result = export_evidence_labeling_queue(
                manifest_path=root / "manifest.json",
                output_dir=root / "evidence-labeling",
            )

            csv_text = result.csv_path.read_text(encoding="utf-8-sig")
            markdown_text = result.markdown_path.read_text(encoding="utf-8")
            xlsx_exists = result.xlsx_path.exists()

        self.assertEqual(result.case_count, 1)
        self.assertEqual(result.evidence_row_count, 1)
        self.assertTrue(xlsx_exists)
        self.assertIn("human_expected_accepted", csv_text)
        self.assertIn("active-1", csv_text)
        self.assertIn("Hot Wheels Ferrari F40 Red Carded Mainline", markdown_text)
        self.assertIn("Fill or review `human_expected_accepted`", markdown_text)
        self.assertIn("active-1,active_listing_proxy,1,6.99,USD,serper-shopping,Hot Wheels Ferrari F40 Red Carded Mainline", csv_text)
        self.assertIn("true", csv_text)

    def test_infers_evidence_decisions_from_human_identity_strictly(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "cases").mkdir()
            case = _valid_case(case_id="hotwheels-camaro")
            case["review_status"] = "pending_human_label"
            case["failure_categories"] = []
            case["identity"] = {
                "expected_brand": "Hot Wheels",
                "expected_year": None,
                "expected_casting": "1967 Chevy Camaro Offroad",
                "expected_series": "Fast & Furious",
                "expected_variant": "Premium",
                "expected_pricing_keyword": (
                    "hot wheels fast furious 1967 chevy camaro offroad premium"
                ),
                "critical_tokens": [
                    "hot wheels",
                    "fast",
                    "furious",
                    "1967",
                    "chevy",
                    "camaro",
                    "offroad",
                    "premium",
                ],
            }
            case["evidence"]["active"] = [
                {
                    "evidence_id": "active-good",
                    "title": (
                        "Hot Wheels Premium Fast & Furious 1967 Chevy Camaro "
                        "Offroad Carded"
                    ),
                    "amount": "6.99",
                    "currency": "USD",
                    "source": "serper-shopping",
                    "evidence_kind": "active_listing_proxy",
                    "provider_rank": 1,
                },
                {
                    "evidence_id": "active-sth-wrong",
                    "title": (
                        "Hot Wheels W/ Protector Red 2025 Super Treasure Hunt "
                        "Chevy Camaro"
                    ),
                    "amount": "149.99",
                    "currency": "USD",
                    "source": "serper-shopping",
                    "evidence_kind": "active_listing_proxy",
                    "provider_rank": 2,
                },
                {
                    "evidence_id": "active-lot",
                    "title": "Hot Wheels Fast & Furious Camaro Lot Set Bundle",
                    "amount": "24.99",
                    "currency": "USD",
                    "source": "serper-shopping",
                    "evidence_kind": "active_listing_proxy",
                    "provider_rank": 3,
                },
            ]
            case["evidence"]["expected_decisions"] = []
            (root / "cases" / "hotwheels-camaro.json").write_text(
                json.dumps(case),
                encoding="utf-8",
            )
            (root / "manifest.json").write_text(
                json.dumps(_manifest(cases=["cases/hotwheels-camaro.json"])),
                encoding="utf-8",
            )

            result = infer_evidence_decisions_from_human_identity(
                manifest_path=root / "manifest.json",
                write=True,
            )
            updated_case = json.loads(
                (root / "cases" / "hotwheels-camaro.json").read_text(
                    encoding="utf-8"
                )
            )
            decisions = {
                decision["evidence_id"]: decision
                for decision in updated_case["evidence"]["expected_decisions"]
            }
            validate_dataset(root / "manifest.json")

        self.assertEqual(result.evidence_row_count, 3)
        self.assertEqual(result.accepted_count, 1)
        self.assertEqual(result.rejected_count, 2)
        self.assertTrue(decisions["active-good"]["expected_accepted"])
        self.assertFalse(decisions["active-sth-wrong"]["expected_accepted"])
        self.assertIn(
            "sth_th_contamination",
            decisions["active-sth-wrong"]["expected_rejection_reasons"],
        )
        self.assertFalse(decisions["active-lot"]["expected_accepted"])
        self.assertIn(
            "lot_or_multipack",
            decisions["active-lot"]["expected_rejection_reasons"],
        )
        self.assertIn("sth_th_contamination", updated_case["failure_categories"])
        self.assertIn("lot_or_multipack", updated_case["failure_categories"])
        self.assertIn("Evidence decisions inferred", updated_case["label_notes"])

    def test_compares_strict_and_balanced_evidence_decisions(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "cases").mkdir()
            case = _valid_case(case_id="hotwheels-camaro")
            case["review_status"] = "pending_human_label"
            case["identity"] = {
                "expected_brand": "Hot Wheels",
                "expected_year": None,
                "expected_casting": "1967 Chevy Camaro Offroad",
                "expected_series": "Fast & Furious",
                "expected_variant": None,
                "expected_pricing_keyword": (
                    "hot wheels fast furious 1967 chevy camaro offroad"
                ),
                "critical_tokens": [
                    "hot wheels",
                    "fast",
                    "furious",
                    "1967",
                    "chevy",
                    "camaro",
                    "offroad",
                ],
            }
            case["evidence"]["active"] = [
                {
                    "evidence_id": "active-missing-series",
                    "title": "Hot Wheels 1967 Chevy Camaro Offroad Carded",
                    "amount": "6.99",
                    "currency": "USD",
                    "source": "serper-shopping",
                    "evidence_kind": "active_listing_proxy",
                    "provider_rank": 1,
                }
            ]
            case["evidence"]["expected_decisions"] = []
            (root / "cases" / "hotwheels-camaro.json").write_text(
                json.dumps(case),
                encoding="utf-8",
            )
            (root / "manifest.json").write_text(
                json.dumps(_manifest(cases=["cases/hotwheels-camaro.json"])),
                encoding="utf-8",
            )

            result = compare_evidence_decision_strictness(
                manifest_path=root / "manifest.json",
                output_dir=root / "evidence-comparison",
            )
            persisted_case = json.loads(
                (root / "cases" / "hotwheels-camaro.json").read_text(
                    encoding="utf-8"
                )
            )
            markdown_text = result.markdown_path.read_text(encoding="utf-8")

        self.assertEqual(result.summary["strict"]["accepted_count"], 0)
        self.assertEqual(result.summary["balanced"]["accepted_count"], 1)
        self.assertEqual(
            result.summary["delta"]["strict_rejected_balanced_accepted"],
            1,
        )
        self.assertIn("missing_expected_series", markdown_text)
        self.assertEqual(persisted_case["evidence"]["expected_decisions"], [])

    def test_audits_balanced_acceptance_priority_rows(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            comparison_csv = root / "comparison.csv"
            comparison_csv.write_text(
                "\n".join(
                    [
                        "case_id,evidence_id,amount,strict_accepted,strict_reasons,balanced_accepted,balanced_reasons,balanced_risk_flags,title",
                        "case-1,evidence-1,1500.00,False,series_mismatch,True,,\"identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series\",\"Hot Wheels RLC Gasser\"",
                        "case-1,evidence-2,6.99,False,series_mismatch,True,,\"identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series\",\"Hot Wheels Gasser\"",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            result = audit_balanced_acceptance(
                comparison_csv_path=comparison_csv,
                output_dir=root / "audit",
            )
            markdown_text = result.markdown_path.read_text(encoding="utf-8")

        self.assertEqual(result.summary["balanced_only_row_count"], 2)
        self.assertEqual(result.summary["price_summary"]["max"], 1500.0)
        self.assertEqual(len(result.summary["manual_review_priority_rows"]), 1)
        self.assertIn("Do not promote balanced wholesale", result.summary["recommendation"])
        self.assertIn("Manual-review priority rows", markdown_text)

    def test_evaluates_variant_snapshots_against_human_identity_labels(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "cases").mkdir()
            case = _valid_case(case_id="hotwheels-001")
            case["variant_snapshots"] = [
                _variant_snapshot(
                    mode="deterministic",
                    selected_pricing_keyword="hot wheels",
                    selected_candidate_name="Hot Wheels",
                    timings_ms={"retrieve_comps": 10},
                ),
                _variant_snapshot(
                    mode="identity_ai",
                    selected_pricing_keyword="hot wheels ferrari f40 red",
                    selected_candidate_name="Hot Wheels Ferrari F40 Red",
                    timings_ms={"normalize_identity": 20},
                ),
                _variant_snapshot(
                    mode="identity_conditional_evidence_ai",
                    selected_pricing_keyword="hot wheels ferrari f40 red",
                    selected_candidate_name="Hot Wheels Ferrari F40 Red",
                    timings_ms={"verify_evidence_relevance": 30},
                ),
                _variant_snapshot(
                    mode="full_multimodal_verifier",
                    selected_pricing_keyword="hot wheels ferrari f40 red",
                    selected_candidate_name="Hot Wheels Ferrari F40 Red",
                    timings_ms={"verify_candidate": 40},
                ),
            ]
            (root / "cases" / "hotwheels-001.json").write_text(
                json.dumps(case),
                encoding="utf-8",
            )
            (root / "manifest.json").write_text(
                json.dumps(_manifest(cases=["cases/hotwheels-001.json"])),
                encoding="utf-8",
            )

            report = evaluate_real_noisy_scan_variants(
                manifest_path=root / "manifest.json",
                output_dir=root / "comparison",
            )
            review_csv_exists = Path(report["review_csv_path"]).exists()
            triage_csv_exists = Path(report["triage_csv_path"]).exists()

        self.assertEqual(report["evaluated_identity_case_count"], 1)
        self.assertEqual(
            report["variant_metrics"]["deterministic"]["exact_keyword_accuracy"],
            0,
        )
        self.assertEqual(
            report["variant_metrics"]["identity_ai"]["exact_keyword_accuracy"],
            1,
        )
        self.assertEqual(
            report["variant_metrics"]["deterministic"]["pricing_search_ready_rate"],
            0,
        )
        self.assertEqual(
            report["variant_metrics"]["identity_ai"]["pricing_search_ready_rate"],
            1,
        )
        routing = report["conditional_routing_metrics"][
            "deterministic_then_identity_ai"
        ]
        self.assertEqual(routing["pricing_search_ready_rate"], 1)
        self.assertEqual(routing["selected_variant_counts"]["identity_ai"], 1)
        self.assertGreater(
            routing["average_accumulated_latency_ms"],
            report["variant_metrics"]["deterministic"]["average_latency_ms"],
        )
        self.assertLess(
            report["variant_metrics"]["deterministic"]["average_critical_token_recall"],
            report["variant_metrics"]["identity_ai"]["average_critical_token_recall"],
        )
        self.assertEqual(
            report["evidence_metrics_status"],
            "pending_human_evidence_labels",
        )
        self.assertTrue(
            report["review_buckets"]["deterministic_too_generic"]
        )
        self.assertTrue(
            report["review_buckets"]["identity_ai_improved_keyword"]
        )
        triage = report["failure_category_triage"]["marketplace_wrapper_pollution"]
        self.assertEqual(triage["case_count"], 1)
        self.assertEqual(triage["best_variant_by_recall"], "identity_ai")
        self.assertEqual(
            triage["variant_metrics"]["identity_ai"]["pricing_search_ready_rate"],
            1,
        )
        self.assertIn("recommended_next_action", triage)
        self.assertTrue(triage["top_cases"])
        self.assertTrue(review_csv_exists)
        self.assertTrue(triage_csv_exists)

    def test_replays_current_candidate_selection_against_sanitized_candidates(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "cases").mkdir()
            case = _valid_case(case_id="hotwheels-sprinter")
            case["recognition"]["raw_candidates"] = [
                {
                    "candidate_id": "lens-set",
                    "rank": 1,
                    "display_name": (
                        "HOT WHEELS DIE CAST PREMIUM SET DEUTSCHLAND DESIGN SET "
                        "INC PORSCHE AUDI MERCEDES"
                    ),
                    "confidence": 0.41,
                    "source": "Serper Lens",
                },
                {
                    "candidate_id": "lens-sprinter",
                    "rank": 2,
                    "display_name": (
                        "Hot Wheels Mercedes Benz Sprinter HCJ96 Deutschland "
                        "Design Premium"
                    ),
                    "confidence": 0.32,
                    "source": "Serper Lens",
                },
            ]
            case["recognition"]["expected_candidate"] = (
                "Hot Wheels Mercedes Benz Sprinter HCJ96 Deutschland Design Premium"
            )
            case["identity"] = {
                "expected_brand": "Hot Wheels",
                "expected_year": None,
                "expected_casting": "Mercedes Benz Sprinter",
                "expected_series": "Deutschland Design",
                "expected_variant": "Premium",
                "expected_pricing_keyword": (
                    "hot wheels mercedes benz sprinter deutschland design premium"
                ),
                "critical_tokens": [
                    "hot wheels",
                    "mercedes",
                    "benz",
                    "sprinter",
                    "deutschland",
                    "design",
                    "premium",
                ],
            }
            case["variant_snapshots"] = [
                _variant_snapshot(
                    mode="deterministic",
                    selected_pricing_keyword="hot wheels premium set deutschland design",
                    selected_candidate_name=case["recognition"]["raw_candidates"][0][
                        "display_name"
                    ],
                    timings_ms={"recognize_item": 1},
                )
            ]
            (root / "cases" / "hotwheels-sprinter.json").write_text(
                json.dumps(case),
                encoding="utf-8",
            )
            (root / "manifest.json").write_text(
                json.dumps(_manifest(cases=["cases/hotwheels-sprinter.json"])),
                encoding="utf-8",
            )

            report = replay_candidate_selection(
                manifest_path=root / "manifest.json",
                output_dir=root / "candidate-replay",
            )
            csv_exists = Path(report["csv_path"]).exists()

        self.assertEqual(report["evaluated_case_count"], 1)
        self.assertEqual(report["selection_changed_count"], 1)
        self.assertEqual(report["top_candidate_blocked_count"], 1)
        self.assertEqual(report["improved_count"], 1)
        self.assertEqual(report["regressed_count"], 0)
        row = report["case_results"][0]
        self.assertEqual(row["replayed_selected_index"], 1)
        self.assertIn("sprinter", row["replayed_selected_pricing_keyword"])
        self.assertIn(
            "Identity gate: candidate lot or set",
            row["warnings"],
        )
        self.assertTrue(csv_exists)

    def test_replay_does_not_treat_search_ready_query_form_change_as_regression(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "cases").mkdir()
            case = _valid_case(case_id="hotwheels-coronet")
            case["recognition"]["raw_candidates"] = [
                {
                    "candidate_id": "lens-coronet",
                    "rank": 1,
                    "display_name": "Hot Wheels '65 Dodge Coronet, Car Culture 1/5",
                    "confidence": 0.41,
                    "source": "Serper Lens",
                }
            ]
            case["recognition"]["expected_candidate"] = (
                "Hot Wheels '65 Dodge Coronet, Car Culture"
            )
            case["identity"] = {
                "expected_brand": "Hot Wheels",
                "expected_year": None,
                "expected_casting": "65 Dodge Coronet",
                "expected_series": "Car Culture",
                "expected_variant": None,
                "expected_pricing_keyword": "hot wheels 65 dodge coronet car culture",
                "critical_tokens": [
                    "hot wheels",
                    "65",
                    "dodge",
                    "coronet",
                    "car",
                    "culture",
                ],
            }
            case["variant_snapshots"] = [
                _variant_snapshot(
                    mode="deterministic",
                    selected_pricing_keyword="hot wheels 65 dodge coronet car culture",
                    selected_candidate_name="Hot Wheels '65 Dodge Coronet, Car Culture",
                    timings_ms={"recognize_item": 1},
                )
            ]
            (root / "cases" / "hotwheels-coronet.json").write_text(
                json.dumps(case),
                encoding="utf-8",
            )
            (root / "manifest.json").write_text(
                json.dumps(_manifest(cases=["cases/hotwheels-coronet.json"])),
                encoding="utf-8",
            )

            report = replay_candidate_selection(
                manifest_path=root / "manifest.json",
                output_dir=root / "candidate-replay",
            )

        row = report["case_results"][0]
        self.assertFalse(row["replayed_exact_keyword_match"])
        self.assertTrue(row["replayed_pricing_search_ready"])
        self.assertEqual(report["regressed_count"], 0)
        self.assertEqual(report["replayed_pricing_search_ready_rate"], 1.0)

    def test_infers_failure_categories_from_expected_vs_selected_keyword(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "cases").mkdir()
            case = _valid_case(case_id="hotwheels-pantera")
            case["failure_categories"] = []
            case["review_status"] = "pending_human_label"
            case["recognition"]["expected_candidate"] = (
                "Hot Wheels 2024 Premium Boulevard De Tomaso Pantera Gruppo 4"
            )
            case["recognition"]["raw_candidates"] = [
                {
                    "candidate_id": "lens-1",
                    "rank": 1,
                    "display_name": "1977 – MiniAuto",
                    "confidence": 0.17,
                    "source": "Serper Lens",
                },
                {
                    "candidate_id": "lens-2",
                    "rank": 2,
                    "display_name": (
                        "2022 Hot Wheels Boulevard #110 De Tomaso Pantera Gruppo 4 Yellow"
                    ),
                    "confidence": 0.22,
                    "source": "Serper Lens",
                },
            ]
            case["identity"] = {
                "expected_brand": "Hot Wheels",
                "expected_year": None,
                "expected_casting": "De Tomaso Pantera Gruppo 4",
                "expected_series": "Boulevard",
                "expected_variant": "yellow",
                "expected_pricing_keyword": (
                    "Hot Wheels 2024 Premium Boulevard De Tomaso Pantera Gruppo 4"
                ),
                "critical_tokens": [
                    "hot",
                    "wheels",
                    "2024",
                    "premium",
                    "boulevard",
                    "de",
                    "tomaso",
                    "pantera",
                    "gruppo",
                    "4",
                ],
            }
            case["variant_snapshots"] = [
                _variant_snapshot(
                    mode="deterministic",
                    selected_pricing_keyword="1977 miniauto",
                    selected_candidate_name="1977 – MiniAuto",
                    timings_ms={"retrieve_comps": 10},
                )
            ]
            case["variant_snapshots"][0]["active_evidence_count"] = 0
            case["variant_snapshots"][0]["sold_evidence_count"] = 0
            (root / "cases" / "hotwheels-pantera.json").write_text(
                json.dumps(case),
                encoding="utf-8",
            )
            (root / "manifest.json").write_text(
                json.dumps(_manifest(cases=["cases/hotwheels-pantera.json"])),
                encoding="utf-8",
            )

            result = infer_failure_categories_from_identity_diff(
                manifest_path=root / "manifest.json",
                write=True,
            )
            updated_case = json.loads(
                (root / "cases" / "hotwheels-pantera.json").read_text(
                    encoding="utf-8"
                )
            )

        self.assertEqual(result.updated_case_count, 1)
        self.assertIn("wrong_casting", updated_case["failure_categories"])
        self.assertIn("casting_token_loss", updated_case["failure_categories"])
        self.assertIn("year_mismatch", updated_case["failure_categories"])
        self.assertIn("series_mismatch", updated_case["failure_categories"])
        self.assertIn("top1_wrong_top3_correct", updated_case["failure_categories"])
        self.assertIn("sold_zero_result", updated_case["failure_categories"])
        self.assertIn("Failure categories inferred", updated_case["label_notes"])

    def test_rejects_duplicate_case_ids(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "cases").mkdir()
            for name in ("a.json", "b.json"):
                (root / "cases" / name).write_text(
                    json.dumps(_valid_case(case_id="duplicate")),
                    encoding="utf-8",
                )
            manifest_path = root / "manifest.json"
            manifest_path.write_text(
                json.dumps(_manifest(cases=["cases/a.json", "cases/b.json"])),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(
                RealNoisyScanDatasetError,
                "duplicate case_id",
            ):
                validate_dataset(manifest_path)

    def test_rejects_sensitive_raw_frame_or_provider_payload_fields(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "cases").mkdir()
            case = _valid_case(case_id="leaky")
            case["raw_provider_payload"] = {"Authorization": "Bearer secret"}
            (root / "cases" / "leaky.json").write_text(
                json.dumps(case),
                encoding="utf-8",
            )
            manifest_path = root / "manifest.json"
            manifest_path.write_text(
                json.dumps(_manifest(cases=["cases/leaky.json"])),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(
                RealNoisyScanDatasetError,
                "unknown fields",
            ):
                validate_dataset(manifest_path)

    def test_rejects_evidence_without_expected_decision(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "cases").mkdir()
            case = _valid_case(case_id="missing-decision")
            case["evidence"]["expected_decisions"] = []
            (root / "cases" / "missing-decision.json").write_text(
                json.dumps(case),
                encoding="utf-8",
            )
            manifest_path = root / "manifest.json"
            manifest_path.write_text(
                json.dumps(_manifest(cases=["cases/missing-decision.json"])),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(
                RealNoisyScanDatasetError,
                "missing expected_decisions",
            ):
                validate_dataset(manifest_path)


def _manifest(*, cases: list[str]) -> dict[str, object]:
    return {
        "schema_version": "real-noisy-scan-manifest-v1",
        "dataset_id": "real-noisy-scans",
        "dataset_version": "real-noisy-scans-v1",
        "label_version": "human-labels-v1",
        "status": "collection-in-progress",
        "cases": cases,
    }


def _valid_case(*, case_id: str) -> dict[str, object]:
    return {
        "schema_version": "real-noisy-scan-v1",
        "case_id": case_id,
        "dataset_version": "real-noisy-scans-v1",
        "source": "sanitized-live-scan",
        "captured_at": "2026-08-04T00:00:00Z",
        "failure_categories": ["marketplace_wrapper_pollution", "wrong_casting"],
        "label_confidence": "confirmed",
        "review_status": "labeled",
        "label_notes": "Human-reviewed sanitized fixture.",
        "recognition": {
            "raw_candidates": [
                {
                    "candidate_id": "lens-1",
                    "rank": 1,
                    "display_name": "Amazon.com: Hot Wheels Ferrari F40 Red",
                    "confidence": 0.42,
                    "source": "Serper Lens",
                }
            ],
            "expected_candidate": "Hot Wheels Ferrari F40 Red",
        },
        "identity": {
            "expected_brand": "Hot Wheels",
            "expected_year": None,
            "expected_casting": "Ferrari F40",
            "expected_series": None,
            "expected_variant": "Red",
            "expected_pricing_keyword": "hot wheels ferrari f40 red",
            "critical_tokens": ["hot wheels", "ferrari", "f40", "red"],
        },
        "evidence": {
            "active": [
                {
                    "evidence_id": "active-1",
                    "title": "Hot Wheels Ferrari F40 Red Carded Mainline",
                    "amount": "6.99",
                    "currency": "USD",
                    "source": "serper-shopping",
                    "evidence_kind": "active_listing_proxy",
                    "provider_rank": 1,
                }
            ],
            "sold": [],
            "expected_decisions": [
                {
                    "evidence_id": "active-1",
                    "expected_accepted": True,
                    "expected_rejection_reasons": [],
                    "expected_risk_flags": [],
                }
            ],
        },
        "valuation": {
            "eligible": True,
            "expected_evidence_kind": "active_listing_proxy",
        },
    }


def _variant_snapshot(
    *,
    mode: str,
    selected_pricing_keyword: str,
    selected_candidate_name: str,
    timings_ms: dict[str, int],
) -> dict[str, object]:
    return {
        "mode": mode,
        "variant_id": mode,
        "status": "complete",
        "candidate_count": 1,
        "selected_candidate_name": selected_candidate_name,
        "selected_pricing_keyword": selected_pricing_keyword,
        "identity_provider": "test-identity",
        "evidence_verifier_provider": "test-evidence",
        "candidate_verifier_provider": "test-candidate",
        "active_evidence_count": 1,
        "sold_evidence_count": 0,
        "evidence_decision_count": 1,
        "valuation_evidence_kind": "active_listing_proxy",
        "valuation_available": True,
        "error_code": None,
        "warnings": [],
        "timings_ms": timings_ms,
    }


def _scan_result() -> ScanResult:
    return ScanResult(
        scan_id="scan-1",
        execution_mode="live",
        status="complete",
        candidates=[
            Candidate(
                item_id="candidate-1",
                display_name="Hot Wheels Ferrari F40 Red",
                condition="carded",
                confidence=0.72,
            )
        ],
        evidence=[
            PriceEvidence(
                evidence_kind="active_listing_proxy",
                price_basis="active_asking",
                amount=Money(amount="6.99", currency="USD"),
                source="serper-shopping",
                provider_item_ref="active-1",
                retrieved_at="2026-08-04T00:00:00Z",
                identity_match=0.92,
                provider_operation="shopping",
                provider_endpoint="https://google.serper.dev/shopping",
                marketplace="google_shopping",
                source_title="Hot Wheels Ferrari F40 Red Carded Mainline",
            )
        ],
        evidence_decisions=[],
        valuation=None,
        error=None,
        warnings=[],
        timings=[
            StageTiming(stage="recognize_item", duration_ms=1200, status="success"),
            StageTiming(stage="retrieve_comps", duration_ms=800, status="success"),
        ],
        diagnostics=WorkflowDiagnostics(
            selected_candidate_name="Hot Wheels Ferrari F40 Red",
            selected_pricing_keyword="hot wheels ferrari f40 red",
            effective_identity_provider="deterministic-identity-normalizer-v1",
            effective_evidence_verifier_provider="deterministic-evidence-relevance-v1",
            effective_verifier_provider="deterministic-candidate-verifier-v1",
        ),
        recognition_mode="live",
        recognition_adapter="serper-google-lens-v1",
    )


if __name__ == "__main__":
    unittest.main()
