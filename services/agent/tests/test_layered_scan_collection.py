from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from flipradar_agent.comp import CompQuery
from flipradar_agent.evidence_relevance import (
    DeterministicEvidenceRelevanceVerifier,
    EvidenceRelevanceResult,
)
from flipradar_agent.identity import (
    DeterministicIdentityNormalizer,
    IdentityNormalizationResult,
)
from flipradar_agent.layered_scan_collection import (
    LayeredScanCollectionPorts,
    collect_layered_scan_case_draft,
)
from flipradar_agent.real_noisy_scan_dataset import validate_dataset
from flipradar_agent.recognition import RecognitionResult
from flipradar_agent.valuation import SoldFirstValuationPolicy
from flipradar_agent.verification import DeterministicCandidateVerifier
from flipradar_contracts import (
    Candidate,
    CandidateVerificationResult,
    Money,
    PriceEvidence,
    ScanRequest,
)


class LayeredScanCollectionTests(unittest.TestCase):
    def test_collects_active_only_layered_case_without_repeating_expensive_ports(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            dataset_root = Path(directory)
            (dataset_root / "cases").mkdir()
            (dataset_root / "manifest.json").write_text(
                json.dumps(
                    {
                        "schema_version": "real-noisy-scan-manifest-v1",
                        "dataset_id": "real-noisy-scans",
                        "dataset_version": "real-noisy-scans-v1",
                        "label_version": "human-labels-v1",
                        "status": "collection-in-progress",
                        "cases": [],
                    }
                ),
                encoding="utf-8",
            )
            recognition = CountingRecognition()
            comps = CountingCompProvider()
            identity_ai = CountingIdentityNormalizer()
            evidence_ai = CountingEvidenceVerifier()
            verifier = CountingCandidateVerifier()

            result = collect_layered_scan_case_draft(
                dataset_root=dataset_root,
                case_id="hotwheels-001",
                request=ScanRequest(
                    scan_id="scan-1",
                    mode="manual",
                    contemplated_bid=None,
                    captured_at="2026-08-04T00:00:00Z",
                    execution_mode="live",
                ),
                frame_bytes=b"fake-jpeg",
                ports=LayeredScanCollectionPorts(
                    recognition=recognition,
                    active_comps=comps,
                    valuation=SoldFirstValuationPolicy(),
                    deterministic_identity=DeterministicIdentityNormalizer(),
                    identity_ai=identity_ai,
                    deterministic_evidence=DeterministicEvidenceRelevanceVerifier(),
                    conditional_evidence_ai=evidence_ai,
                    multimodal_verifier=verifier,
                    deterministic_verifier=DeterministicCandidateVerifier(),
                ),
            )

            report = validate_dataset(dataset_root / "manifest.json")
            manifest = json.loads(
                (dataset_root / "manifest.json").read_text(encoding="utf-8")
            )
            case = json.loads(result.case_path.read_text(encoding="utf-8"))

        self.assertEqual(report["case_count"], 1)
        self.assertEqual(
            manifest["cases"],
            [{"case_id": "hotwheels-001", "path": "cases/hotwheels-001.json"}],
        )
        self.assertEqual(recognition.calls, 1)
        self.assertEqual(comps.calls, 1)
        self.assertEqual(identity_ai.calls, 1)
        self.assertEqual(evidence_ai.calls, 1)
        self.assertEqual(verifier.calls, 1)
        self.assertEqual(case["review_status"], "pending_human_label")
        self.assertEqual(case["visual_reference"]["frame_path"], "cases/hotwheels-001-frame.jpg")
        self.assertEqual(len(case["evidence"]["active"]), 3)
        self.assertEqual(case["evidence"]["sold"], [])
        self.assertEqual(case["evidence"]["expected_decisions"], [])
        self.assertEqual(
            [snapshot["mode"] for snapshot in case["variant_snapshots"]],
            [
                "deterministic",
                "identity_ai",
                "identity_conditional_evidence_ai",
                "full_multimodal_verifier",
            ],
        )
        self.assertEqual(
            [snapshot["variant_id"] for snapshot in case["variant_snapshots"]],
            [
                "deterministic",
                "identity_ai",
                "identity_conditional_evidence_ai",
                "full_multimodal_verifier",
            ],
        )
        self.assertTrue(
            all(
                snapshot["valuation_available"]
                for snapshot in case["variant_snapshots"]
            )
        )

    def test_seeded_collection_reuses_existing_recognition_candidates(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            dataset_root = Path(directory)
            (dataset_root / "cases").mkdir()
            (dataset_root / "manifest.json").write_text(
                json.dumps(
                    {
                        "schema_version": "real-noisy-scan-manifest-v1",
                        "dataset_id": "real-noisy-scans",
                        "dataset_version": "real-noisy-scans-v1",
                        "label_version": "human-labels-v1",
                        "status": "collection-in-progress",
                        "cases": [],
                    }
                ),
                encoding="utf-8",
            )
            recognition = CountingRecognition()
            seeded = RecognitionResult(
                candidates=(
                    Candidate(
                        item_id="seeded-candidate-1",
                        display_name="Hot Wheels '82 Toyota Supra Red",
                        condition="carded",
                        confidence=0.51,
                    ),
                ),
                disposition="uncertain",
                recognition_mode="live",
                adapter_id="seeded-recognition-v1",
                artifact_id=None,
                artifact_sha256=None,
            )

            result = collect_layered_scan_case_draft(
                dataset_root=dataset_root,
                case_id="hotwheels-seeded-001",
                request=ScanRequest(
                    scan_id="scan-seeded-1",
                    mode="manual",
                    contemplated_bid=None,
                    captured_at="2026-08-04T00:00:00Z",
                    execution_mode="live",
                ),
                frame_bytes=b"fake-jpeg",
                ports=LayeredScanCollectionPorts(
                    recognition=recognition,
                    active_comps=CountingCompProvider(),
                    valuation=SoldFirstValuationPolicy(),
                    deterministic_identity=DeterministicIdentityNormalizer(),
                    identity_ai=CountingIdentityNormalizer(),
                    deterministic_evidence=DeterministicEvidenceRelevanceVerifier(),
                    conditional_evidence_ai=CountingEvidenceVerifier(),
                    multimodal_verifier=CountingCandidateVerifier(),
                    deterministic_verifier=DeterministicCandidateVerifier(),
                ),
                recognition_result=seeded,
            )

            case = json.loads(result.case_path.read_text(encoding="utf-8"))

        self.assertEqual(recognition.calls, 0)
        self.assertEqual(
            case["recognition"]["raw_candidates"][0]["display_name"],
            "Hot Wheels '82 Toyota Supra Red",
        )
        self.assertEqual(
            [snapshot["candidate_count"] for snapshot in case["variant_snapshots"]],
            [1, 1, 1, 1],
        )


class CountingRecognition:
    adapter_id = "counting-recognition-v1"
    recognition_mode = "live"

    def __init__(self) -> None:
        self.calls = 0

    def recognize(self, frame: bytes) -> RecognitionResult:
        self.calls += 1
        return RecognitionResult(
            candidates=(
                Candidate(
                    item_id="candidate-1",
                    display_name="Hot Wheels Ferrari F40 Red",
                    condition="carded",
                    confidence=0.42,
                ),
            ),
            disposition="confirmed",
            recognition_mode="live",
            adapter_id=self.adapter_id,
            artifact_id=None,
            artifact_sha256=None,
        )


class CountingCompProvider:
    adapter_id = "counting-active-provider-v1"

    def __init__(self) -> None:
        self.calls = 0

    def retrieve(self, query: CompQuery) -> list[PriceEvidence]:
        self.calls += 1
        return [
            _active("active-1", "6.99"),
            _active("active-2", "7.99"),
            _active("active-3", "8.99"),
            _sold("sold-ignored", "9.99"),
        ]


class CountingIdentityNormalizer:
    adapter_id = "counting-identity-ai-v1"

    def __init__(self) -> None:
        self.calls = 0
        self._delegate = DeterministicIdentityNormalizer()

    def normalize(self, candidate_name: str) -> IdentityNormalizationResult:
        self.calls += 1
        return self._delegate.normalize(candidate_name)


class CountingEvidenceVerifier:
    adapter_id = "counting-conditional-evidence-ai-v1"

    def __init__(self) -> None:
        self.calls = 0
        self._delegate = DeterministicEvidenceRelevanceVerifier()

    def verify(
        self,
        *,
        normalized_identity: str | None,
        evidence: list[PriceEvidence],
    ) -> EvidenceRelevanceResult:
        self.calls += 1
        return self._delegate.verify(
            normalized_identity=normalized_identity,
            evidence=evidence,
        )


class CountingCandidateVerifier:
    adapter_id = "counting-multimodal-verifier-v1"

    def __init__(self) -> None:
        self.calls = 0

    def verify(
        self,
        *,
        frame: bytes,
        candidates: list[Candidate],
    ) -> CandidateVerificationResult:
        self.calls += 1
        return CandidateVerificationResult(
            verifier_id=self.adapter_id,
            status="confirmed",
            selected_candidate_index=0,
            confidence=0.84,
            pricing_allowed=True,
            supporting_evidence=["Fixture verifier selected the top candidate."],
            conflicts=[],
            missing_evidence=[],
        )


def _active(provider_item_ref: str, amount: str) -> PriceEvidence:
    return PriceEvidence(
        evidence_kind="active_listing_proxy",
        price_basis="active_asking",
        amount=Money(amount=amount, currency="USD"),
        source="test-active",
        provider_item_ref=provider_item_ref,
        retrieved_at="2026-08-04T00:00:00Z",
        identity_match=0.95,
        provider_operation="active-only-fixture",
        provider_endpoint="fixture://active",
        marketplace="fixture",
        source_title=f"Hot Wheels Ferrari F40 Red {provider_item_ref}",
    )


def _sold(provider_item_ref: str, amount: str) -> PriceEvidence:
    return PriceEvidence(
        evidence_kind="sold_transaction",
        price_basis="sold_item_price",
        amount=Money(amount=amount, currency="USD"),
        source="test-sold",
        provider_item_ref=provider_item_ref,
        retrieved_at="2026-08-04T00:00:00Z",
        identity_match=0.95,
        provider_operation="sold-fixture",
        provider_endpoint="fixture://sold",
        marketplace="fixture",
        sold_at="2026-08-03T00:00:00Z",
        source_title="Hot Wheels Ferrari F40 Red Sold",
    )


if __name__ == "__main__":
    unittest.main()
