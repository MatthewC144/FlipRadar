from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

from flipradar_agent.apify import ApifyAdapterError
from flipradar_agent.app import (
    create_app,
    _candidate_verifier_from_environment,
    _evidence_verifier_with_selection_from_environment,
    _identity_normalizer_with_selection_from_environment,
)
from flipradar_agent.comp import CompQuery
from flipradar_agent.evidence_relevance import (
    ConditionalEvidenceRelevanceVerifier,
    DeterministicEvidenceRelevanceVerifier,
    EvidenceRelevanceItem,
    EvidenceRelevanceResult,
    OpenAIEvidenceRelevanceVerifier,
)
from flipradar_agent.fixtures import FixtureCompAdapter
from flipradar_agent.fixture_scan import run_fixture_scan
from flipradar_agent.identity import (
    DeterministicIdentityNormalizer,
    OpenAIIdentityNormalizer,
)
from flipradar_agent.jobs import ScanJobStore
from flipradar_agent.scan_service import ScanService
from flipradar_agent.storage import AgentStorage
from flipradar_agent.subject_crop import SubjectCropResult, SubjectCropService
from flipradar_agent.valuation import SoldFirstValuationPolicy
from flipradar_agent import recognition
from flipradar_agent.recognition import (
    DeterministicDemoRecognitionAdapter,
    RecognitionProviderError,
    RecognitionResult,
)
from flipradar_contracts import (
    Candidate,
    CandidateVerificationResult,
    DomainError,
    Money,
    PriceEvidence,
    PricingQueryPlan,
    ProductIdentity,
    ScanAccepted,
    ScanProgressResult,
    ScanRequest,
    ScanResult,
    WorkflowDiagnostics,
)
from flipradar_agent.verification import (
    CandidateVerificationRoutingConfig,
    DisabledCandidateVerifier,
    DeterministicCandidateVerifier,
    OpenAICandidateVerifier,
)


def metadata(
    mode: str = "manual",
    contemplated_bid: str | None = None,
    execution_mode: str = "fixture",
    scan_id: str = "550e8400-e29b-41d4-a716-446655440000",
) -> str:
    value = {
        "scan_id": scan_id,
        "mode": mode,
        "captured_at": "2026-06-29T12:00:00Z",
        "execution_mode": execution_mode,
    }
    if contemplated_bid is not None:
        value["contemplated_bid"] = {
            "amount": contemplated_bid,
            "currency": "USD",
        }
    return json.dumps(value)


ARTIFACTS = Path(recognition.__file__).with_name("artifacts")
SESSION_TOKEN = "t" * 32
EXTENSION_ORIGIN = f"chrome-extension://{'a' * 32}"


def demo_bytes(name: str) -> bytes:
    return (ARTIFACTS / name).read_bytes()


def scan_service_for_late_sold(
    progress_store: dict[str, ScanProgressResult],
    *,
    job_store: ScanJobStore | None = None,
) -> ScanService:
    recognition_adapter = DeterministicDemoRecognitionAdapter()
    verifier = DeterministicCandidateVerifier()
    identity_normalizer = DeterministicIdentityNormalizer()
    evidence_verifier = DeterministicEvidenceRelevanceVerifier()
    comps = FixtureCompAdapter()
    return ScanService(
        progress_store=progress_store,
        job_store=job_store,
        recognition=recognition_adapter,
        verifier=verifier,
        identity_normalizer=identity_normalizer,
        evidence_verifier=evidence_verifier,
        verification_routing=CandidateVerificationRoutingConfig(),
        comps=comps,
        valuation_policy=SoldFirstValuationPolicy(),
        provider_selection={
            "requested_recognition_provider": "demo",
            "effective_recognition_provider": recognition_adapter.adapter_id,
            "requested_comp_provider": "fixture",
            "effective_comp_provider": comps.adapter_id,
            "requested_verifier_provider": verifier.adapter_id,
            "effective_verifier_provider": verifier.adapter_id,
            "verifier_fallback_reason": None,
            "requested_identity_provider": identity_normalizer.adapter_id,
            "effective_identity_provider": identity_normalizer.adapter_id,
            "identity_provider_fallback_reason": None,
            "requested_evidence_verifier_provider": evidence_verifier.adapter_id,
            "effective_evidence_verifier_provider": evidence_verifier.adapter_id,
            "evidence_verifier_fallback_reason": None,
        },
    )


class RecordingEvidenceDelegate:
    adapter_id = "recording-evidence-delegate-v1"

    def __init__(self) -> None:
        self.calls: list[tuple[str | None, list[PriceEvidence]]] = []

    def verify(
        self,
        *,
        normalized_identity: str | None,
        evidence: list[PriceEvidence],
    ) -> EvidenceRelevanceResult:
        self.calls.append((normalized_identity, evidence))
        result = DeterministicEvidenceRelevanceVerifier().verify(
            normalized_identity=normalized_identity,
            evidence=evidence,
        )
        return EvidenceRelevanceResult(
            provider_id=self.adapter_id,
            raw_count=result.raw_count,
            accepted_count=result.accepted_count,
            rejected_count=result.rejected_count,
            accepted_evidence=result.accepted_evidence,
            items=result.items,
        )


class TrimmingEvidenceDelegate:
    adapter_id = "trimming-evidence-delegate-v1"

    def __init__(self) -> None:
        self.calls: list[tuple[str | None, list[PriceEvidence]]] = []

    def verify(
        self,
        *,
        normalized_identity: str | None,
        evidence: list[PriceEvidence],
    ) -> EvidenceRelevanceResult:
        self.calls.append((normalized_identity, evidence))
        accepted = tuple(evidence[:3])
        items = [
            EvidenceRelevanceItem(
                provider_item_ref=item.provider_item_ref,
                accepted=index < 3,
                rejection_reasons=(
                    ()
                    if index < 3
                    else ("ai_relevance_refinement_rejected",)
                ),
                risk_flags=("high_active_asking_supported_by_identity_signal",)
                if index < 3
                else (),
            )
            for index, item in enumerate(evidence)
        ]
        return EvidenceRelevanceResult(
            provider_id=self.adapter_id,
            raw_count=len(evidence),
            accepted_count=len(accepted),
            rejected_count=len(evidence) - len(accepted),
            accepted_evidence=accepted,
            items=tuple(items),
        )


class StableSoldCompAdapter:
    adapter_id = "stable-sold-comp"

    def __init__(self) -> None:
        self.queries: list[CompQuery] = []

    def retrieve(self, query: CompQuery):
        self.queries.append(query)
        return [
            PriceEvidence(
                evidence_kind="sold_transaction",
                price_basis="sold_item_price",
                amount=Money(amount=amount, currency="USD"),
                source="test_sold_provider",
                provider_item_ref=reference,
                retrieved_at="2026-07-04T00:00:00Z",
                sold_at="2026-07-03T00:00:00Z",
                identity_match=0.95,
                provider_operation="sold-search",
                provider_endpoint="/sold",
                marketplace="ebay.com",
                source_title=query.candidate.display_name,
            )
            for reference, amount in [
                ("sold-one", "35.00"),
                ("sold-two", "40.00"),
                ("sold-three", "45.00"),
            ]
        ]


class DiagnosticSoldCompAdapter(StableSoldCompAdapter):
    adapter_id = "diagnostic-sold-comp"

    def retrieve(self, query: CompQuery):
        evidence = super().retrieve(query)
        self.last_raw_count = 20
        self.last_normalized_count = len(evidence)
        self.last_rejected_count = 17
        self.last_rejection_reasons = [
            "missing_model_anchors:ford,gt,mustang",
            "marketplace_category_or_picklist_title",
        ]
        return evidence


class RecordingDatasetCollector:
    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []

    def collect(
        self,
        *,
        request: ScanRequest,
        frame_bytes: bytes,
        frame_content_type: str,
        seed_scan: ScanResult | ScanProgressResult | None = None,
    ) -> object:
        self.calls.append(
            {
                "request": request,
                "frame_bytes": frame_bytes,
                "frame_content_type": frame_content_type,
                "seed_scan": seed_scan,
            }
        )
        return object()


class AppTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(
            create_app(
                session_token=SESSION_TOKEN,
                allowed_extension_origin=EXTENSION_ORIGIN,
                allowed_host="testserver",
            ),
            headers={
                "origin": EXTENSION_ORIGIN,
                "x-flipradar-session": SESSION_TOKEN,
            },
        )

    def test_health_only_advertises_fixture_capability(self) -> None:
        response = self.client.get("/api/v1/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "status": "ready",
                "capabilities": ["fixture"],
                "recognition_mode": "demo",
                "recognition_adapter": "flipradar-demo-recognition-v1",
                "active_price_provider": "none",
            },
        )

    def test_verifier_provider_environment_selects_openai_when_configured(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "FLIPRADAR_VERIFIER_PROVIDER": "openai",
                "OPENAI_API_KEY": "test-key",
                "FLIPRADAR_OPENAI_VERIFIER_MODEL": "test-model",
            },
            clear=False,
        ):
            verifier = _candidate_verifier_from_environment()

        self.assertIsInstance(verifier, OpenAICandidateVerifier)

    def test_verifier_provider_environment_falls_back_without_openai_key(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "FLIPRADAR_VERIFIER_PROVIDER": "openai",
                "OPENAI_API_KEY": "",
            },
            clear=False,
        ):
            verifier = _candidate_verifier_from_environment()

        self.assertIsInstance(verifier, DeterministicCandidateVerifier)

    def test_verifier_provider_environment_can_disable_verification(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "FLIPRADAR_VERIFIER_PROVIDER": "disabled",
            },
            clear=False,
        ):
            verifier = _candidate_verifier_from_environment()

        self.assertIsInstance(verifier, DisabledCandidateVerifier)

    def test_identity_provider_environment_selects_openai_when_configured(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "FLIPRADAR_IDENTITY_PROVIDER": "openai",
                "OPENAI_API_KEY": "test-key",
                "FLIPRADAR_OPENAI_IDENTITY_MODEL": "test-model",
            },
            clear=False,
        ):
            normalizer, selection = _identity_normalizer_with_selection_from_environment()

        self.assertIsInstance(normalizer, OpenAIIdentityNormalizer)
        self.assertEqual(selection["requested_identity_provider"], "openai")
        self.assertEqual(
            selection["effective_identity_provider"],
            "openai-identity-normalizer-v1",
        )
        self.assertIsNone(selection["identity_provider_fallback_reason"])

    def test_identity_provider_environment_accepts_identity_ai_alias(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "FLIPRADAR_IDENTITY_PROVIDER": "identity_ai",
                "OPENAI_API_KEY": "test-key",
                "FLIPRADAR_OPENAI_IDENTITY_MODEL": "test-model",
            },
            clear=False,
        ):
            normalizer, selection = _identity_normalizer_with_selection_from_environment()

        self.assertIsInstance(normalizer, OpenAIIdentityNormalizer)
        self.assertEqual(selection["requested_identity_provider"], "identity_ai")
        self.assertEqual(
            selection["effective_identity_provider"],
            "openai-identity-normalizer-v1",
        )
        self.assertIsNone(selection["identity_provider_fallback_reason"])

    def test_identity_provider_environment_falls_back_without_openai_key(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "FLIPRADAR_IDENTITY_PROVIDER": "openai",
                "OPENAI_API_KEY": "",
            },
            clear=False,
        ):
            normalizer, selection = _identity_normalizer_with_selection_from_environment()

        self.assertIsInstance(normalizer, DeterministicIdentityNormalizer)
        self.assertEqual(selection["requested_identity_provider"], "openai")
        self.assertEqual(
            selection["effective_identity_provider"],
            "deterministic-identity-normalizer-v1",
        )
        self.assertIn(
            "OPENAI_API_KEY",
            selection["identity_provider_fallback_reason"] or "",
        )

    def test_evidence_verifier_provider_environment_selects_openai_when_configured(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER": "openai",
                "OPENAI_API_KEY": "test-key",
                "FLIPRADAR_OPENAI_EVIDENCE_MODEL": "test-model",
            },
            clear=False,
        ):
            verifier, selection = _evidence_verifier_with_selection_from_environment()

        self.assertIsInstance(verifier, OpenAIEvidenceRelevanceVerifier)
        self.assertEqual(selection["requested_evidence_verifier_provider"], "openai")
        self.assertEqual(
            selection["effective_evidence_verifier_provider"],
            "openai-evidence-relevance-v1",
        )
        self.assertIsNone(selection["evidence_verifier_fallback_reason"])

    def test_evidence_verifier_provider_environment_selects_conditional_openai_when_configured(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER": "conditional_openai",
                "OPENAI_API_KEY": "test-key",
                "FLIPRADAR_OPENAI_EVIDENCE_MODEL": "test-model",
            },
            clear=False,
        ):
            verifier, selection = _evidence_verifier_with_selection_from_environment()

        self.assertIsInstance(verifier, ConditionalEvidenceRelevanceVerifier)
        self.assertEqual(
            selection["requested_evidence_verifier_provider"],
            "conditional_openai",
        )
        self.assertEqual(
            selection["effective_evidence_verifier_provider"],
            "conditional-evidence-relevance-v1",
        )
        self.assertIsNone(selection["evidence_verifier_fallback_reason"])

    def test_evidence_verifier_provider_environment_falls_back_without_openai_key(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER": "openai",
                "OPENAI_API_KEY": "",
            },
            clear=False,
        ):
            verifier, selection = _evidence_verifier_with_selection_from_environment()

        self.assertIsInstance(verifier, DeterministicEvidenceRelevanceVerifier)
        self.assertEqual(selection["requested_evidence_verifier_provider"], "openai")
        self.assertEqual(
            selection["effective_evidence_verifier_provider"],
            "deterministic-evidence-relevance-v1",
        )
        self.assertIn(
            "OPENAI_API_KEY",
            selection["evidence_verifier_fallback_reason"] or "",
        )

    def test_conditional_evidence_verifier_provider_falls_back_without_openai_key(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER": "conditional_openai",
                "OPENAI_API_KEY": "",
            },
            clear=False,
        ):
            verifier, selection = _evidence_verifier_with_selection_from_environment()

        self.assertIsInstance(verifier, DeterministicEvidenceRelevanceVerifier)
        self.assertEqual(
            selection["requested_evidence_verifier_provider"],
            "conditional_openai",
        )
        self.assertEqual(
            selection["effective_evidence_verifier_provider"],
            "deterministic-evidence-relevance-v1",
        )
        self.assertIn(
            "OPENAI_API_KEY",
            selection["evidence_verifier_fallback_reason"] or "",
        )

    def test_verifier_fallback_is_exposed_in_diagnostics(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "FLIPRADAR_VERIFIER_PROVIDER": "openai",
                "OPENAI_API_KEY": "",
            },
            clear=False,
        ):
            client = TestClient(
                create_app(
                    session_token=SESSION_TOKEN,
                    allowed_extension_origin=EXTENSION_ORIGIN,
                    allowed_host="testserver",
                ),
                headers={
                    "origin": EXTENSION_ORIGIN,
                    "x-flipradar-session": SESSION_TOKEN,
                },
            )

        response = client.post(
            "/api/v1/scans",
            data={"metadata": metadata()},
            files={
                "frame": (
                    "demo.fixture",
                    demo_bytes("demo-confirmed.fixture"),
                    "image/jpeg",
                )
            },
        )

        result = ScanResult.model_validate(response.json())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(result.status, "complete")
        self.assertEqual(
            result.diagnostics.effective_identity_provider,
            "deterministic-identity-normalizer-v1",
        )
        self.assertEqual(
            result.diagnostics.identity_normalizer_provider,
            "deterministic-identity-normalizer-v1",
        )
        self.assertEqual(result.diagnostics.requested_verifier_provider, "openai")
        self.assertEqual(
            result.diagnostics.effective_verifier_provider,
            "deterministic-candidate-verifier-v1",
        )
        self.assertIn(
            "OPENAI_API_KEY",
            result.diagnostics.verifier_fallback_reason,
        )

    def test_identity_fallback_is_exposed_in_diagnostics(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "FLIPRADAR_IDENTITY_PROVIDER": "openai",
                "OPENAI_API_KEY": "",
            },
            clear=False,
        ):
            client = TestClient(
                create_app(
                    session_token=SESSION_TOKEN,
                    allowed_extension_origin=EXTENSION_ORIGIN,
                    allowed_host="testserver",
                ),
                headers={
                    "origin": EXTENSION_ORIGIN,
                    "x-flipradar-session": SESSION_TOKEN,
                },
            )

        response = client.post(
            "/api/v1/scans",
            data={"metadata": metadata()},
            files={
                "frame": (
                    "demo.fixture",
                    demo_bytes("demo-confirmed.fixture"),
                    "image/jpeg",
                )
            },
        )

        result = ScanResult.model_validate(response.json())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(result.status, "complete")
        self.assertEqual(result.diagnostics.requested_identity_provider, "openai")
        self.assertEqual(
            result.diagnostics.effective_identity_provider,
            "deterministic-identity-normalizer-v1",
        )
        self.assertIn(
            "OPENAI_API_KEY",
            result.diagnostics.identity_provider_fallback_reason,
        )

    def test_evidence_verifier_fallback_is_exposed_in_diagnostics(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER": "openai",
                "OPENAI_API_KEY": "",
            },
            clear=False,
        ):
            client = TestClient(
                create_app(
                    session_token=SESSION_TOKEN,
                    allowed_extension_origin=EXTENSION_ORIGIN,
                    allowed_host="testserver",
                ),
                headers={
                    "origin": EXTENSION_ORIGIN,
                    "x-flipradar-session": SESSION_TOKEN,
                },
            )

        response = client.post(
            "/api/v1/scans",
            data={"metadata": metadata()},
            files={
                "frame": (
                    "demo.fixture",
                    demo_bytes("demo-confirmed.fixture"),
                    "image/jpeg",
                )
            },
        )

        result = ScanResult.model_validate(response.json())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(result.status, "complete")
        self.assertEqual(
            result.diagnostics.requested_evidence_verifier_provider,
            "openai",
        )
        self.assertEqual(
            result.diagnostics.effective_evidence_verifier_provider,
            "deterministic-evidence-relevance-v1",
        )
        self.assertIn(
            "OPENAI_API_KEY",
            result.diagnostics.evidence_verifier_fallback_reason,
        )

    def test_scan_diagnostics_include_selected_keyword_and_sold_gate_summary(self) -> None:
        client = TestClient(
            create_app(
                session_token=SESSION_TOKEN,
                allowed_extension_origin=EXTENSION_ORIGIN,
                allowed_host="testserver",
                comp_adapter=DiagnosticSoldCompAdapter(),
            ),
            headers={
                "origin": EXTENSION_ORIGIN,
                "x-flipradar-session": SESSION_TOKEN,
            },
        )

        response = client.post(
            "/api/v1/scans",
            data={"metadata": metadata()},
            files={
                "frame": (
                    "demo.fixture",
                    demo_bytes("demo-confirmed.fixture"),
                    "image/jpeg",
                )
            },
        )

        result = ScanResult.model_validate(response.json())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(result.status, "complete")
        self.assertIsNotNone(result.diagnostics)
        assert result.diagnostics is not None
        self.assertEqual(
            result.diagnostics.selected_candidate_name,
            "Synthetic Demo Carded Car",
        )
        self.assertEqual(
            result.diagnostics.selected_pricing_keyword,
            "synthetic demo car",
        )
        self.assertEqual(result.diagnostics.sold_raw_count, 20)
        self.assertEqual(result.diagnostics.sold_accepted_count, 3)
        self.assertEqual(result.diagnostics.sold_rejected_count, 17)
        self.assertIn(
            "marketplace_category_or_picklist_title",
            result.diagnostics.sold_rejection_reasons,
        )

    def test_identity_correction_endpoint_rebuilds_query_and_reprices(self) -> None:
        response = self.client.post(
            "/api/v1/scans",
            data={"metadata": metadata()},
            files={
                "frame": (
                    "demo.fixture",
                    demo_bytes("demo-confirmed.fixture"),
                    "image/jpeg",
                )
            },
        )
        result = ScanResult.model_validate(response.json())
        self.assertEqual(result.status, "complete")
        self.assertIsNotNone(result.product_identity)
        assert result.product_identity is not None

        corrected_identity = result.product_identity.model_copy(
            update={
                "casting": "Corrected Demo Car",
                "model_name": "Corrected Demo Car",
                "color": "Red",
                "uncertain_fields": [],
            }
        )
        correction = self.client.post(
            f"/api/v1/scans/{result.scan_id}/corrections",
            json={"product_identity": corrected_identity.model_dump()},
        )

        self.assertEqual(correction.status_code, 200)
        progress = ScanProgressResult.model_validate(correction.json())
        self.assertEqual(progress.state, "completed")
        self.assertEqual(progress.product_identity.casting, "Corrected Demo Car")
        self.assertIn("corrected demo car", progress.pricing_query_plan.primary_query)
        self.assertEqual(progress.sequence, 4)
        self.assertIsNotNone(progress.valuation)
        self.assertIn("user_identity_correction", progress.diagnostics.risk_flags)

    def test_injected_live_adapter_runs_bytes_to_fixture_comp_in_test(self) -> None:
        class LiveRecognitionAdapter:
            adapter_id = "test-live-recognition"
            recognition_mode = "live"

            def __init__(self) -> None:
                self.frames: list[bytes] = []

            def recognize(self, frame: bytes) -> RecognitionResult:
                self.frames.append(frame)
                return RecognitionResult(
                    candidates=(
                        Candidate(
                            item_id="lens-test",
                            display_name="Hot Wheels Porsche 911 GT3 RS",
                            condition="carded",
                            confidence=0.9,
                        ),
                    ),
                    disposition="confirmed",
                    recognition_mode="live",
                    adapter_id=self.adapter_id,
                    artifact_id="test",
                    artifact_sha256=None,
                )

        adapter = LiveRecognitionAdapter()
        client = TestClient(
            create_app(
                session_token=SESSION_TOKEN,
                allowed_extension_origin=EXTENSION_ORIGIN,
                allowed_host="testserver",
                recognition_adapter=adapter,
                comp_adapter=FixtureCompAdapter(),
            ),
            headers={
                "origin": EXTENSION_ORIGIN,
                "x-flipradar-session": SESSION_TOKEN,
            },
        )
        frame = b"\xff\xd8\xff\xe0live-frame"

        response = client.post(
            "/api/v1/scans",
            data={"metadata": metadata(execution_mode="live")},
            files={"frame": ("frame.jpg", frame, "image/jpeg")},
        )

        result = ScanResult.model_validate(response.json())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(result.status, "complete")
        self.assertEqual(result.execution_mode, "live")
        self.assertEqual(result.recognition_mode, "live")
        self.assertEqual(adapter.frames, [frame])

    def test_live_scan_applies_subject_crop_before_recognition(self) -> None:
        class LiveRecognitionAdapter:
            adapter_id = "test-live-recognition"
            recognition_mode = "live"

            def __init__(self) -> None:
                self.frames: list[bytes] = []

            def recognize(self, frame: bytes) -> RecognitionResult:
                self.frames.append(frame)
                return RecognitionResult(
                    candidates=(
                        Candidate(
                            item_id="lens-test",
                            display_name="Hot Wheels Porsche 911 GT3 RS",
                            condition="carded",
                            confidence=0.9,
                        ),
                    ),
                    disposition="confirmed",
                    recognition_mode="live",
                    adapter_id=self.adapter_id,
                    artifact_id="test",
                    artifact_sha256=None,
                )

        class FakeSubjectCrop:
            def crop(self, frame_bytes: bytes) -> SubjectCropResult:
                self.original = frame_bytes
                return SubjectCropResult(
                    frame_bytes=b"cropped-frame",
                    status="success",
                    duration_ms=17,
                    provider_id="fake-grounding-dino",
                    selected_box=(100, 100, 500, 400),
                    padded_box=(40, 55, 560, 445),
                    image_size=(1000, 800),
                    crop_size=(520, 390),
                    prompt_config_version="test",
                )

        adapter = LiveRecognitionAdapter()
        subject_crop = FakeSubjectCrop()
        client = TestClient(
            create_app(
                session_token=SESSION_TOKEN,
                allowed_extension_origin=EXTENSION_ORIGIN,
                allowed_host="testserver",
                recognition_adapter=adapter,
                comp_adapter=FixtureCompAdapter(),
                subject_crop_service=subject_crop,  # type: ignore[arg-type]
            ),
            headers={
                "origin": EXTENSION_ORIGIN,
                "x-flipradar-session": SESSION_TOKEN,
            },
        )
        frame = b"\xff\xd8\xff\xe0original-frame"

        response = client.post(
            "/api/v1/scans",
            data={"metadata": metadata(execution_mode="live")},
            files={"frame": ("frame.jpg", frame, "image/jpeg")},
        )

        result = ScanResult.model_validate(response.json())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(subject_crop.original, frame)
        self.assertEqual(adapter.frames, [b"cropped-frame"])
        self.assertEqual(result.timings[0].stage, "subject_crop")
        self.assertEqual(result.timings[0].duration_ms, 17)
        self.assertEqual(result.timings[0].status, "success")

    def test_live_active_price_provider_can_supply_active_proxy_when_sold_unavailable(self) -> None:
        class LiveRecognitionAdapter:
            adapter_id = "test-live-recognition"
            recognition_mode = "live"

            def recognize(self, frame: bytes) -> RecognitionResult:
                del frame
                return RecognitionResult(
                    candidates=(
                        Candidate(
                            item_id="lens-test",
                            display_name="Hot Wheels Porsche 911 GT3 RS",
                            condition="carded",
                            confidence=0.9,
                        ),
                    ),
                    disposition="confirmed",
                    recognition_mode="live",
                    adapter_id=self.adapter_id,
                    artifact_id="test",
                    artifact_sha256=None,
                )

        class FakeSerpApiActiveProvider:
            adapter_id = "fake-serpapi-active"

            def __init__(self, credentials, **_: object) -> None:
                del credentials

            def retrieve(self, query: CompQuery):
                del query
                return [
                    PriceEvidence(
                        evidence_kind="active_listing_proxy",
                        price_basis="active_asking",
                        amount=Money(amount=amount, currency="USD"),
                        source="serpapi_google_shopping_light",
                        provider_item_ref=reference,
                        retrieved_at="2026-07-04T00:00:00Z",
                        identity_match=0.95,
                        provider_operation="google_shopping_light",
                        provider_endpoint="/search?engine=google_shopping_light",
                        marketplace="google.com/shopping",
                        source_title="Hot Wheels Porsche 911 GT3 RS",
                    )
                    for reference, amount in [
                        ("active-one", "50.00"),
                        ("active-two", "60.00"),
                        ("active-three", "70.00"),
                    ]
                ]

        with (
            patch.dict(
                "os.environ",
                {
                    "APIFY_API_TOKEN": "",
                    "FLIPRADAR_SOLD_PRICE_PROVIDER": "disabled",
                    "FLIPRADAR_ACTIVE_PRICE_PROVIDER": (
                        "serpapi-google-shopping-light"
                    ),
                },
                clear=False,
            ),
            patch(
                "flipradar_agent.bootstrap.providers.SerpApiGoogleShoppingLightAdapter",
                FakeSerpApiActiveProvider,
            ),
        ):
            client = TestClient(
                create_app(
                    session_token=SESSION_TOKEN,
                    allowed_extension_origin=EXTENSION_ORIGIN,
                    allowed_host="testserver",
                    recognition_adapter=LiveRecognitionAdapter(),
                ),
                headers={
                    "origin": EXTENSION_ORIGIN,
                    "x-flipradar-session": SESSION_TOKEN,
                },
            )

        response = client.post(
            "/api/v1/scans",
            data={"metadata": metadata(execution_mode="live")},
            files={
                "frame": (
                    "frame.jpg",
                    b"\xff\xd8\xff\xe0live-frame",
                    "image/jpeg",
                )
            },
        )

        self.assertEqual(
            client.get("/api/v1/health").json()["active_price_provider"],
            "fake-serpapi-active",
        )
        self.assertEqual(response.status_code, 200)
        result = ScanResult.model_validate(response.json())
        self.assertEqual(result.status, "complete")
        self.assertEqual(result.diagnostics.sold_lookup_status, "disabled")
        self.assertEqual(result.execution_mode, "live")
        self.assertEqual(result.valuation.evidence_kind, "active_listing_proxy")
        self.assertTrue(result.valuation.not_sold_history)
        self.assertEqual(result.valuation.primary_interval.center.amount, "60.00")
        self.assertEqual(result.evidence[0].source, "serpapi_google_shopping_light")
        self.assertIn("active listing asking prices", result.warnings[-1])

    def test_async_live_scan_late_sold_provider_upgrades_active_proxy(self) -> None:
        calls: list[str] = []

        class LiveRecognitionAdapter:
            adapter_id = "test-live-recognition"
            recognition_mode = "live"

            def recognize(self, frame: bytes) -> RecognitionResult:
                del frame
                return RecognitionResult(
                    candidates=(
                        Candidate(
                            item_id="lens-test",
                            display_name="Hot Wheels Turbo Streak 104",
                            condition="carded",
                            confidence=0.9,
                        ),
                    ),
                    disposition="confirmed",
                    recognition_mode="live",
                    adapter_id=self.adapter_id,
                    artifact_id="test",
                    artifact_sha256=None,
                )

        class FakeApifySoldProvider:
            adapter_id = "fake-apify-sold"

            def __init__(self, credentials, **_: object) -> None:
                del credentials

            def retrieve(self, query: CompQuery):
                calls.append("sold")
                assert query.candidate.display_name == "hot wheels turbo streak 104"
                return [
                    PriceEvidence(
                        evidence_kind="sold_transaction",
                        price_basis="sold_item_price",
                        amount=Money(amount=amount, currency="USD"),
                        source="apify_community_actor",
                        provider_item_ref=reference,
                        retrieved_at="2026-07-05T00:00:00Z",
                        identity_match=0.95,
                        provider_operation="run-sync-get-dataset-items",
                        provider_endpoint="/v2/actors/caffein.dev~ebay-sold-listings/run-sync-get-dataset-items",
                        marketplace="ebay.com",
                        sold_at="2026-07-04T00:00:00Z",
                        source_title="Hot Wheels Turbo Streak 104",
                    )
                    for reference, amount in [
                        ("sold-one", "12.00"),
                        ("sold-two", "14.00"),
                        ("sold-three", "16.00"),
                    ]
                ]

        class FakeSerperActiveProvider:
            adapter_id = "fake-serper-active"

            def __init__(self, credentials, **_: object) -> None:
                del credentials

            def retrieve(self, query: CompQuery):
                calls.append("active")
                assert query.candidate.display_name == "hot wheels turbo streak 104"
                return [
                    PriceEvidence(
                        evidence_kind="active_listing_proxy",
                        price_basis="active_asking",
                        amount=Money(amount=amount, currency="USD"),
                        source="serper_google_shopping",
                        provider_item_ref=reference,
                        retrieved_at="2026-07-05T00:00:00Z",
                        identity_match=0.95,
                        provider_operation="shopping",
                        provider_endpoint="/shopping",
                        marketplace="google.serper.dev/shopping",
                        source_title="Hot Wheels Turbo Streak 104",
                    )
                    for reference, amount in [
                        ("active-one", "40.00"),
                        ("active-two", "50.00"),
                        ("active-three", "60.00"),
                    ]
                ]

        with (
            patch.dict(
                "os.environ",
                {
                    "APIFY_API_TOKEN": "test-apify-token",
                    "X_API_KEY": "test-serper-key",
                    "FLIPRADAR_ACTIVE_PRICE_PROVIDER": "serper-shopping",
                },
                clear=False,
            ),
            patch(
                "flipradar_agent.bootstrap.providers.ApifyAutomationLabSoldListingsAdapter",
                FakeApifySoldProvider,
            ),
            patch(
                "flipradar_agent.bootstrap.providers.SerperGoogleShoppingAdapter",
                FakeSerperActiveProvider,
            ),
        ):
            client = TestClient(
                create_app(
                    session_token=SESSION_TOKEN,
                    allowed_extension_origin=EXTENSION_ORIGIN,
                    allowed_host="testserver",
                    recognition_adapter=LiveRecognitionAdapter(),
                ),
                headers={
                    "origin": EXTENSION_ORIGIN,
                    "x-flipradar-session": SESSION_TOKEN,
                },
            )

        scan_id = "550e8400-e29b-41d4-a716-446655440000"
        response = client.post(
            "/api/v1/scans/async",
            data={"metadata": metadata(execution_mode="live")},
            files={
                "frame": (
                    "frame.jpg",
                    b"\xff\xd8\xff\xe0live-frame",
                    "image/jpeg",
                )
            },
        )
        self.assertEqual(response.status_code, 200)

        progress = ScanProgressResult.model_validate(
            client.get(f"/api/v1/scans/{scan_id}").json()
        )

        self.assertEqual(calls, ["active", "sold"])
        self.assertEqual(progress.state, "completed")
        self.assertEqual(progress.sequence, 4)
        self.assertEqual(progress.valuation.evidence_kind, "sold_transaction")
        self.assertFalse(progress.valuation.not_sold_history)
        self.assertEqual(progress.valuation.primary_interval.center.amount, "14.00")
        self.assertTrue(
            any(item.evidence_kind == "active_listing_proxy" for item in progress.evidence)
        )
        self.assertTrue(
            any(item.evidence_kind == "sold_transaction" for item in progress.evidence)
        )

    def test_sync_active_result_matches_async_fast_snapshot_before_late_sold_refresh(self) -> None:
        calls: list[str] = []
        captured_fast_snapshots: list[ScanProgressResult] = []
        async_id = "550e8400-e29b-41d4-a716-446655440021"

        class LiveRecognitionAdapter:
            adapter_id = "test-live-recognition"
            recognition_mode = "live"

            def recognize(self, frame: bytes) -> RecognitionResult:
                del frame
                return RecognitionResult(
                    candidates=(
                        Candidate(
                            item_id="lens-test",
                            display_name="Hot Wheels Turbo Streak 104",
                            condition="carded",
                            confidence=0.9,
                        ),
                    ),
                    disposition="confirmed",
                    recognition_mode="live",
                    adapter_id=self.adapter_id,
                    artifact_id="test",
                    artifact_sha256=None,
                )

        class FakeSerperActiveProvider:
            adapter_id = "fake-serper-active"

            def __init__(self, credentials, **_: object) -> None:
                del credentials

            def retrieve(self, query: CompQuery):
                calls.append("active")
                assert query.candidate.display_name == "hot wheels turbo streak 104"
                return [
                    PriceEvidence(
                        evidence_kind="active_listing_proxy",
                        price_basis="active_asking",
                        amount=Money(amount=amount, currency="USD"),
                        source="serper_google_shopping",
                        provider_item_ref=reference,
                        retrieved_at="2026-07-05T00:00:00Z",
                        identity_match=0.95,
                        provider_operation="shopping",
                        provider_endpoint="/shopping",
                        marketplace="google.serper.dev/shopping",
                        source_title="Hot Wheels Turbo Streak 104",
                    )
                    for reference, amount in [
                        ("active-one", "40.00"),
                        ("active-two", "50.00"),
                        ("active-three", "60.00"),
                    ]
                ]

        with tempfile.TemporaryDirectory() as tmp:
            job_store = ScanJobStore(AgentStorage(Path(tmp) / "agent.db"))

            class FakeApifySoldProvider:
                adapter_id = "fake-apify-sold"

                def __init__(self, credentials, **_: object) -> None:
                    del credentials

                def retrieve(self, query: CompQuery):
                    calls.append("sold")
                    assert query.candidate.display_name == "hot wheels turbo streak 104"
                    progress = job_store.get_progress(async_id)
                    assert progress is not None
                    captured_fast_snapshots.append(progress)
                    return [
                        PriceEvidence(
                            evidence_kind="sold_transaction",
                            price_basis="sold_item_price",
                            amount=Money(amount=amount, currency="USD"),
                            source="apify_community_actor",
                            provider_item_ref=reference,
                            retrieved_at="2026-07-05T00:00:00Z",
                            identity_match=0.95,
                            provider_operation="run-sync-get-dataset-items",
                            provider_endpoint="/v2/actors/caffein.dev~ebay-sold-listings/run-sync-get-dataset-items",
                            marketplace="ebay.com",
                            sold_at="2026-07-04T00:00:00Z",
                            source_title="Hot Wheels Turbo Streak 104",
                        )
                        for reference, amount in [
                            ("sold-one", "12.00"),
                            ("sold-two", "14.00"),
                            ("sold-three", "16.00"),
                        ]
                    ]

            with (
                patch.dict(
                    "os.environ",
                    {
                        "APIFY_API_TOKEN": "test-apify-token",
                        "X_API_KEY": "test-serper-key",
                        "FLIPRADAR_ACTIVE_PRICE_PROVIDER": "serper-shopping",
                        "FLIPRADAR_APIFY_ASYNC_RUNS": "0",
                    },
                    clear=False,
                ),
                patch(
                    "flipradar_agent.bootstrap.providers.ApifyAutomationLabSoldListingsAdapter",
                    FakeApifySoldProvider,
                ),
                patch(
                    "flipradar_agent.bootstrap.providers.SerperGoogleShoppingAdapter",
                    FakeSerperActiveProvider,
                ),
            ):
                client = TestClient(
                    create_app(
                        session_token=SESSION_TOKEN,
                        allowed_extension_origin=EXTENSION_ORIGIN,
                        allowed_host="testserver",
                        recognition_adapter=LiveRecognitionAdapter(),
                        job_store=job_store,
                    ),
                    headers={
                        "origin": EXTENSION_ORIGIN,
                        "x-flipradar-session": SESSION_TOKEN,
                    },
                )

            frame = b"\xff\xd8\xff\xe0live-frame"
            sync_response = client.post(
                "/api/v1/scans",
                data={
                    "metadata": metadata(
                        execution_mode="live",
                        scan_id="550e8400-e29b-41d4-a716-446655440020",
                    )
                },
                files={"frame": ("frame.jpg", frame, "image/jpeg")},
            )
            self.assertEqual(sync_response.status_code, 200)
            sync_result = ScanResult.model_validate(sync_response.json())

            async_response = client.post(
                "/api/v1/scans/async",
                data={"metadata": metadata(execution_mode="live", scan_id=async_id)},
                files={"frame": ("frame.jpg", frame, "image/jpeg")},
            )
            self.assertEqual(async_response.status_code, 200)
            async_progress = ScanProgressResult.model_validate(
                client.get(f"/api/v1/scans/{async_id}").json()
            )

        self.assertEqual(calls, ["active", "sold"])
        self.assertEqual(len(captured_fast_snapshots), 1)
        fast_snapshot = captured_fast_snapshots[0]
        self.assertEqual(fast_snapshot.state, "fast_priced")
        self.assertFalse(fast_snapshot.trace_summary.terminal)
        self.assertEqual(fast_snapshot.diagnostics.sold_lookup_status, "pending")
        self.assertTrue(async_progress.trace_summary.terminal)
        self.assertEqual(async_progress.diagnostics.sold_lookup_status, "available")
        self.assertEqual(sync_result.status, "complete")
        self.assertEqual(sync_result.valuation.evidence_kind, "active_listing_proxy")
        self.assertEqual(fast_snapshot.valuation.evidence_kind, "active_listing_proxy")
        self.assertEqual(
            [candidate.model_dump(exclude={"thumbnail_url"}) for candidate in sync_result.candidates],
            [candidate.model_dump(exclude={"thumbnail_url"}) for candidate in fast_snapshot.candidates],
        )
        self.assertEqual(
            [item.model_dump() for item in sync_result.evidence],
            [item.model_dump() for item in fast_snapshot.evidence],
        )
        self.assertEqual(sync_result.valuation.model_dump(), fast_snapshot.valuation.model_dump())
        self.assertEqual(sync_result.warnings, fast_snapshot.warnings)
        self.assertEqual(sync_result.diagnostics.comp_cache_state, "miss")
        self.assertEqual(fast_snapshot.diagnostics.comp_cache_state, "fresh_hit")
        self.assertEqual(
            sync_result.diagnostics.model_dump(
                exclude={
                    "provider_state",
                    "recognition_cache_state",
                    "comp_cache_state",
                    "sold_lookup_status",
                }
            ),
            fast_snapshot.diagnostics.model_dump(
                exclude={
                    "provider_state",
                    "recognition_cache_state",
                    "comp_cache_state",
                    "sold_lookup_status",
                }
            ),
        )
        self.assertEqual(
            [timing.stage for timing in sync_result.timings],
            [timing.stage for timing in fast_snapshot.timings],
        )
        self.assertEqual(async_progress.state, "completed")
        self.assertEqual(async_progress.valuation.evidence_kind, "sold_transaction")
        self.assertFalse(async_progress.valuation.not_sold_history)
        self.assertEqual(async_progress.valuation.primary_interval.center.amount, "14.00")
        self.assertTrue(
            any(item.evidence_kind == "active_listing_proxy" for item in async_progress.evidence)
        )
        self.assertTrue(
            any(item.evidence_kind == "sold_transaction" for item in async_progress.evidence)
        )

    def test_sync_and_async_fixture_scans_have_parity(self) -> None:
        client = TestClient(
            create_app(
                session_token=SESSION_TOKEN,
                allowed_extension_origin=EXTENSION_ORIGIN,
                allowed_host="testserver",
            ),
            headers={
                "origin": EXTENSION_ORIGIN,
                "x-flipradar-session": SESSION_TOKEN,
            },
        )
        frame = demo_bytes("demo-confirmed.fixture")
        sync_id = "550e8400-e29b-41d4-a716-446655440010"
        async_id = "550e8400-e29b-41d4-a716-446655440011"

        sync_response = client.post(
            "/api/v1/scans",
            data={"metadata": metadata(scan_id=sync_id)},
            files={"frame": ("demo.fixture", frame, "image/jpeg")},
        )
        self.assertEqual(sync_response.status_code, 200)
        sync_result = ScanResult.model_validate(sync_response.json())

        async_response = client.post(
            "/api/v1/scans/async",
            data={"metadata": metadata(scan_id=async_id)},
            files={"frame": ("demo.fixture", frame, "image/jpeg")},
        )
        self.assertEqual(async_response.status_code, 200)
        async_progress = ScanProgressResult.model_validate(
            client.get(f"/api/v1/scans/{async_id}").json()
        )

        self.assertEqual(sync_result.status, "complete")
        self.assertEqual(async_progress.state, "completed")
        self.assertEqual(
            [candidate.model_dump(exclude={"thumbnail_url"}) for candidate in sync_result.candidates],
            [candidate.model_dump(exclude={"thumbnail_url"}) for candidate in async_progress.candidates],
        )
        self.assertEqual(
            [item.model_dump() for item in sync_result.evidence],
            [item.model_dump() for item in async_progress.evidence],
        )
        self.assertEqual(
            sync_result.valuation.model_dump(),
            async_progress.valuation.model_dump(),
        )
        self.assertEqual(sync_result.warnings, async_progress.warnings)
        self.assertEqual(
            sync_result.candidate_verification.model_dump()
            if sync_result.candidate_verification
            else None,
            async_progress.candidate_verification.model_dump()
            if async_progress.candidate_verification
            else None,
        )
        self.assertEqual(
            sync_result.diagnostics.model_dump(exclude={"provider_state"}),
            async_progress.diagnostics.model_dump(exclude={"provider_state"}),
        )
        self.assertEqual(
            [timing.stage for timing in sync_result.timings],
            [timing.stage for timing in async_progress.timings],
        )

    def test_sync_and_async_repricing_scans_have_parity(self) -> None:
        class MediumConfidenceRecognition:
            adapter_id = "test-medium-recognition"
            recognition_mode = "live"

            def recognize(self, frame: bytes):
                del frame
                return RecognitionResult(
                    candidates=(
                        Candidate(
                            item_id="candidate-a",
                            display_name="Hot Wheels Candidate A",
                            condition="carded",
                            confidence=0.50,
                        ),
                        Candidate(
                            item_id="candidate-b",
                            display_name="Hot Wheels Candidate B",
                            condition="carded",
                            confidence=0.48,
                        ),
                    ),
                    disposition="uncertain",
                    recognition_mode="live",
                    adapter_id=self.adapter_id,
                    artifact_id=None,
                    artifact_sha256=None,
                )

        class SelectSecondVerifier:
            adapter_id = "test-select-second-verifier"

            def verify(self, *, frame: bytes, candidates: list[Candidate]):
                del frame
                self.candidates = candidates
                return CandidateVerificationResult(
                    verifier_id=self.adapter_id,
                    status="confirmed",
                    selected_candidate_index=1,
                    confidence=0.82,
                    pricing_allowed=True,
                    supporting_evidence=["Candidate 2 is supported by visible details."],
                    conflicts=[],
                    missing_evidence=[],
                )

        client = TestClient(
            create_app(
                session_token=SESSION_TOKEN,
                allowed_extension_origin=EXTENSION_ORIGIN,
                allowed_host="testserver",
                recognition_adapter=MediumConfidenceRecognition(),
                comp_adapter=StableSoldCompAdapter(),
                verifier_adapter=SelectSecondVerifier(),
            ),
            headers={
                "origin": EXTENSION_ORIGIN,
                "x-flipradar-session": SESSION_TOKEN,
            },
        )
        frame = b"\xff\xd8\xff\xe0medium-confidence-frame"
        sync_id = "550e8400-e29b-41d4-a716-446655440012"
        async_id = "550e8400-e29b-41d4-a716-446655440013"

        sync_response = client.post(
            "/api/v1/scans",
            data={"metadata": metadata(execution_mode="live", scan_id=sync_id)},
            files={"frame": ("frame.jpg", frame, "image/jpeg")},
        )
        self.assertEqual(sync_response.status_code, 200)
        sync_result = ScanResult.model_validate(sync_response.json())

        async_response = client.post(
            "/api/v1/scans/async",
            data={"metadata": metadata(execution_mode="live", scan_id=async_id)},
            files={"frame": ("frame.jpg", frame, "image/jpeg")},
        )
        self.assertEqual(async_response.status_code, 200)
        async_progress = ScanProgressResult.model_validate(
            client.get(f"/api/v1/scans/{async_id}").json()
        )

        self.assertEqual(sync_result.status, "complete")
        self.assertEqual(async_progress.state, "verified")
        self.assertEqual(sync_result.candidates[0].item_id, "candidate-b")
        self.assertEqual(async_progress.candidates[0].item_id, "candidate-b")
        self.assertTrue(
            any("Estimate updated" in warning for warning in sync_result.warnings)
        )
        self.assertEqual(sync_result.warnings, async_progress.warnings)
        self.assertEqual(
            [candidate.model_dump(exclude={"thumbnail_url"}) for candidate in sync_result.candidates],
            [candidate.model_dump(exclude={"thumbnail_url"}) for candidate in async_progress.candidates],
        )
        self.assertEqual(
            [item.model_dump() for item in sync_result.evidence],
            [item.model_dump() for item in async_progress.evidence],
        )
        self.assertEqual(
            sync_result.valuation.model_dump(),
            async_progress.valuation.model_dump(),
        )
        self.assertEqual(
            sync_result.candidate_verification.model_dump(),
            async_progress.candidate_verification.model_dump(),
        )
        self.assertEqual(
            sync_result.diagnostics.model_dump(exclude={"provider_state"}),
            async_progress.diagnostics.model_dump(exclude={"provider_state"}),
        )
        self.assertEqual(
            [timing.stage for timing in sync_result.timings],
            [
                "subject_crop",
                "recognize_item",
                "normalize_identity",
                "build_pricing_query_plan",
                "retrieve_comps",
                "verify_evidence_relevance",
                "calculate_valuation",
                "verify_candidate",
                "retrieve_repriced_comps",
                "verify_evidence_relevance",
                "calculate_repriced_valuation",
            ],
        )
        self.assertEqual(
            [timing.stage for timing in sync_result.timings],
            [timing.stage for timing in async_progress.timings],
        )

    def test_async_apify_feature_flag_uses_async_sold_provider(self) -> None:
        calls: list[str] = []

        class LiveRecognitionAdapter:
            adapter_id = "test-live-recognition"
            recognition_mode = "live"

            def recognize(self, frame: bytes) -> RecognitionResult:
                del frame
                return RecognitionResult(
                    candidates=(
                        Candidate(
                            item_id="lens-test",
                            display_name="Hot Wheels Turbo Streak 104",
                            condition="carded",
                            confidence=0.9,
                        ),
                    ),
                    disposition="confirmed",
                    recognition_mode="live",
                    adapter_id=self.adapter_id,
                    artifact_id="test",
                    artifact_sha256=None,
                )

        class FakeAsyncSoldProvider:
            adapter_id = "fake-apify-async-sold"

            def __init__(self, *args: object, **kwargs: object) -> None:
                calls.append("constructed")

            def retrieve(self, query: CompQuery):
                calls.append("retrieve")
                assert query.candidate.display_name == "hot wheels turbo streak 104"
                return [
                    PriceEvidence(
                        evidence_kind="sold_transaction",
                        price_basis="sold_item_price",
                        amount=Money(amount=amount, currency="USD"),
                        source="apify_async_actor",
                        provider_item_ref=reference,
                        retrieved_at="2026-07-05T00:00:00Z",
                        identity_match=0.95,
                        provider_operation="runs+dataset-items",
                        provider_endpoint="/v2/actors/memo23~ebay-search-scraper-ppe/runs",
                        marketplace="ebay.com",
                        sold_at="2026-07-04T00:00:00Z",
                        source_title="Hot Wheels Turbo Streak 104",
                    )
                    for reference, amount in [
                        ("sold-one", "12.00"),
                        ("sold-two", "14.00"),
                        ("sold-three", "16.00"),
                    ]
                ]

        with (
            patch.dict(
                "os.environ",
                {
                    "APIFY_API_TOKEN": "test-apify-token",
                    "FLIPRADAR_APIFY_ASYNC_RUNS": "1",
                    "FLIPRADAR_SOLD_PRICE_PROVIDER": "apify-memo23-ebay-search-scraper-ppe",
                },
                clear=False,
            ),
            patch(
                "flipradar_agent.bootstrap.providers.ApifySoldListingsAsyncProvider",
                FakeAsyncSoldProvider,
            ),
        ):
            client = TestClient(
                create_app(
                    session_token=SESSION_TOKEN,
                    allowed_extension_origin=EXTENSION_ORIGIN,
                    allowed_host="testserver",
                    recognition_adapter=LiveRecognitionAdapter(),
                ),
                headers={
                    "origin": EXTENSION_ORIGIN,
                    "x-flipradar-session": SESSION_TOKEN,
                },
            )

        response = client.post(
            "/api/v1/scans",
            data={"metadata": metadata(execution_mode="live")},
            files={
                "frame": (
                    "frame.jpg",
                    b"\xff\xd8\xff\xe0live-frame",
                    "image/jpeg",
                )
            },
        )

        self.assertEqual(response.status_code, 200)
        result = ScanResult.model_validate(response.json())
        self.assertEqual(calls, ["constructed", "retrieve"])
        self.assertEqual(result.status, "complete")
        self.assertEqual(result.valuation.evidence_kind, "sold_transaction")
        self.assertEqual(result.evidence[0].source, "apify_async_actor")

    def test_missing_pairing_configuration_is_not_ready_and_fails_closed(self) -> None:
        client = TestClient(create_app(allowed_host="testserver"))
        self.assertEqual(
            client.get("/api/v1/health").json()["status"],
            "not_ready",
        )
        response = client.post(
            "/api/v1/scans",
            data={"metadata": metadata()},
            files={"frame": ("demo.jpg", b"fixture", "image/jpeg")},
        )
        self.assertEqual(response.status_code, 503)

    def test_serpapi_provider_health_and_staged_frame_route_are_bounded(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "FLIPRADAR_RECOGNITION_PROVIDER": "serpapi-google-lens",
                "FLIPRADAR_FRAME_STAGING_PUBLIC_BASE_URL": "https://frames.example.test",
                "SERPAPI_API_KEY": "test-key",
            },
            clear=False,
        ):
            client = TestClient(
                create_app(
                    session_token=SESSION_TOKEN,
                    allowed_extension_origin=EXTENSION_ORIGIN,
                    allowed_host="testserver",
                    comp_adapter=FixtureCompAdapter(),
                ),
                headers={
                    "origin": EXTENSION_ORIGIN,
                    "x-flipradar-session": SESSION_TOKEN,
                },
            )

        self.assertEqual(
            client.get("/api/v1/health").json()["recognition_adapter"],
            "serpapi-google-lens-products-title-consensus-v1",
        )
        self.assertEqual(
            client.get("/api/v1/staged-frames/not-a-real-token").status_code,
            404,
        )

    def test_serper_lens_provider_health_and_staged_frame_route_are_bounded(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "FLIPRADAR_RECOGNITION_PROVIDER": "serper-lens",
                "FLIPRADAR_FRAME_STAGING_PUBLIC_BASE_URL": "https://frames.example.test",
                "X_API_KEY": "test-key",
            },
            clear=False,
        ):
            client = TestClient(
                create_app(
                    session_token=SESSION_TOKEN,
                    allowed_extension_origin=EXTENSION_ORIGIN,
                    allowed_host="testserver",
                    comp_adapter=FixtureCompAdapter(),
                ),
                headers={
                    "origin": EXTENSION_ORIGIN,
                    "x-flipradar-session": SESSION_TOKEN,
                },
            )

        self.assertEqual(
            client.get("/api/v1/health").json()["recognition_adapter"],
            "serper-google-lens-title-consensus-v1",
        )
        self.assertEqual(
            client.get("/api/v1/staged-frames/not-a-real-token").status_code,
            404,
        )

    def test_scan_rejects_wrong_origin_token_and_host(self) -> None:
        frame = {
            "frame": (
                "demo.fixture",
                demo_bytes("demo-confirmed.fixture"),
                "image/jpeg",
            )
        }
        wrong_origin = self.client.post(
            "/api/v1/scans",
            data={"metadata": metadata()},
            files=frame,
            headers={"origin": f"chrome-extension://{'b' * 32}"},
        )
        self.assertEqual(wrong_origin.status_code, 403)

        missing_origin = self.client.post(
            "/api/v1/scans",
            data={"metadata": metadata()},
            files=frame,
            headers={"origin": ""},
        )
        self.assertEqual(missing_origin.status_code, 403)

        wrong_token = self.client.post(
            "/api/v1/scans",
            data={"metadata": metadata()},
            files=frame,
            headers={"x-flipradar-session": "x" * 32},
        )
        self.assertEqual(wrong_token.status_code, 401)

        wrong_host = self.client.post(
            "/api/v1/scans",
            data={"metadata": metadata()},
            files=frame,
            headers={"host": "localhost:8765"},
        )
        self.assertEqual(wrong_host.status_code, 400)

    def test_request_and_metadata_limits_fail_before_graph(self) -> None:
        oversized = self.client.post(
            "/api/v1/scans",
            content=b"x",
            headers={
                "content-type": "multipart/form-data; boundary=x",
                "content-length": str(6 * 1024 * 1024),
            },
        )
        self.assertEqual(oversized.status_code, 413)

        metadata_too_large = self.client.post(
            "/api/v1/scans",
            data={"metadata": metadata() + (" " * 5000)},
            files={"frame": ("demo.jpg", b"fixture", "image/jpeg")},
        )
        self.assertEqual(metadata_too_large.status_code, 413)

    def test_fixture_scan_runs_three_nodes_in_order(self) -> None:
        response = self.client.post(
            "/api/v1/scans",
            data={"metadata": metadata()},
            files={
                "frame": (
                    "demo.fixture",
                    demo_bytes("demo-confirmed.fixture"),
                    "image/jpeg",
                )
            },
        )
        self.assertEqual(response.status_code, 200)
        result = ScanResult.model_validate(response.json())
        self.assertEqual(result.status, "complete")
        self.assertEqual(result.execution_mode, "fixture")
        self.assertEqual(result.recognition_mode, "demo")
        self.assertEqual(
            result.recognition_adapter, "flipradar-demo-recognition-v1"
        )
        self.assertEqual(len(result.candidates), 3)
        self.assertEqual(
            [candidate.confidence for candidate in result.candidates],
            sorted(
                [candidate.confidence for candidate in result.candidates],
                reverse=True,
            ),
        )
        self.assertEqual(
            [timing.stage for timing in result.timings],
            [
                "subject_crop",
                "recognize_item",
                "normalize_identity",
                "build_pricing_query_plan",
                "retrieve_comps",
                "verify_evidence_relevance",
                "calculate_valuation",
            ],
        )
        self.assertFalse(result.valuation.not_sold_history)
        self.assertEqual(result.valuation.evidence_kind, "sold_transaction")
        self.assertEqual(result.valuation.primary_basis, "sold_item_price")
        self.assertEqual(
            result.valuation.primary_interval.center.amount,
            "40.00",
        )

    def test_scan_progress_can_be_polled_after_manual_scan(self) -> None:
        scan_id = "550e8400-e29b-41d4-a716-446655440000"
        response = self.client.post(
            "/api/v1/scans",
            data={"metadata": metadata()},
            files={
                "frame": (
                    "demo.fixture",
                    demo_bytes("demo-confirmed.fixture"),
                    "image/jpeg",
                )
            },
        )
        self.assertEqual(response.status_code, 200)

        progress_response = self.client.get(f"/api/v1/scans/{scan_id}")

        self.assertEqual(progress_response.status_code, 200)
        progress = ScanProgressResult.model_validate(progress_response.json())
        self.assertEqual(progress.scan_id, scan_id)
        self.assertEqual(progress.state, "completed")
        self.assertEqual(progress.sequence, 3)
        self.assertEqual(progress.execution_mode, "fixture")
        self.assertEqual(progress.valuation.evidence_kind, "sold_transaction")
        self.assertEqual(progress.timings[-1].stage, "calculate_valuation")
        self.assertRegex(progress.updated_at, r"^\d{4}-\d{2}-\d{2}T")

    def test_manual_scan_can_write_progress_to_sqlite_job_store(self) -> None:
        scan_id = "550e8400-e29b-41d4-a716-446655440000"
        with tempfile.TemporaryDirectory() as tmp:
            job_store = ScanJobStore(AgentStorage(Path(tmp) / "agent.db"))
            client = TestClient(
                create_app(
                    session_token=SESSION_TOKEN,
                    allowed_extension_origin=EXTENSION_ORIGIN,
                    allowed_host="testserver",
                    job_store=job_store,
                ),
                headers={
                    "origin": EXTENSION_ORIGIN,
                    "x-flipradar-session": SESSION_TOKEN,
                },
            )

            response = client.post(
                "/api/v1/scans",
                data={"metadata": metadata()},
                files={
                    "frame": (
                        "demo.fixture",
                        demo_bytes("demo-confirmed.fixture"),
                        "image/jpeg",
                    )
                },
            )

            self.assertEqual(response.status_code, 200)
            persisted = job_store.get_progress(scan_id)
            self.assertIsNotNone(persisted)
            assert persisted is not None
            self.assertEqual(persisted.state, "completed")
            self.assertEqual(persisted.valuation.evidence_kind, "sold_transaction")

    def test_late_sold_refresh_persists_final_progress_to_sqlite_job_store(self) -> None:
        scan_id = "550e8400-e29b-41d4-a716-446655440000"
        request = ScanRequest.model_validate_json(metadata())
        current = ScanProgressResult(
            scan_id=scan_id,
            execution_mode="fixture",
            state="fast_priced",
            sequence=2,
            candidates=[
                Candidate(
                    item_id="demo-carded-car",
                    display_name="Synthetic Demo Carded Car",
                    condition="carded",
                    confidence=0.94,
                )
            ],
            evidence=[],
            valuation=None,
            error=None,
            warnings=[],
            timings=[],
            diagnostics=WorkflowDiagnostics(
                provider_state="retrieved",
                recognition_cache_state="disabled",
                comp_cache_state="disabled",
                ai_identity_status="confirmed",
                ai_identity_summary="AI identity confirmed: Synthetic Demo Carded Car (94%).",
                top_candidate_confidence=0.94,
                identity_anchor_count=0,
                candidate_count=1,
                evidence_count=0,
                active_evidence_count=0,
                sold_evidence_count=0,
                price_source="none",
                risk_flags=[],
            ),
            recognition_mode="demo",
            recognition_adapter="flipradar-demo-recognition-v1",
            updated_at="2026-07-03T00:00:00Z",
        )
        with tempfile.TemporaryDirectory() as tmp:
            job_store = ScanJobStore(AgentStorage(Path(tmp) / "agent.db"))
            job_store.initialize()
            job_store.create_job(
                request,
                recognition_mode="demo",
                recognition_adapter="flipradar-demo-recognition-v1",
                status="fast_priced",
            )
            job_store.save_progress(current)
            progress_store = {scan_id: current}

            scan_service_for_late_sold(
                progress_store,
                job_store=job_store,
            ).refresh_late_sold(
                request,
                demo_bytes("demo-confirmed.fixture"),
                late_sold_provider=FixtureCompAdapter(),
            )

            persisted = job_store.get_progress(scan_id)
            self.assertIsNotNone(persisted)
            assert persisted is not None
            self.assertEqual(persisted.state, "completed")
            self.assertEqual(persisted.sequence, 4)
            self.assertEqual(persisted.valuation.evidence_kind, "sold_transaction")
            self.assertEqual(len(persisted.evidence), 3)
            self.assertEqual(persisted.diagnostics.sold_evidence_count, 3)

    def test_fast_evidence_refinement_run_scan_uses_baseline_without_delegate(self) -> None:
        delegate = RecordingEvidenceDelegate()
        evidence_verifier = ConditionalEvidenceRelevanceVerifier(delegate=delegate)
        progress_store: dict[str, ScanProgressResult] = {}
        recognition_adapter = DeterministicDemoRecognitionAdapter()
        comps = FixtureCompAdapter()
        scan_service = ScanService(
            progress_store=progress_store,
            job_store=None,
            recognition=recognition_adapter,
            verifier=DeterministicCandidateVerifier(),
            identity_normalizer=DeterministicIdentityNormalizer(),
            evidence_verifier=evidence_verifier,
            verification_routing=CandidateVerificationRoutingConfig(),
            comps=comps,
            valuation_policy=SoldFirstValuationPolicy(),
            provider_selection={
                "requested_recognition_provider": "demo",
                "effective_recognition_provider": recognition_adapter.adapter_id,
                "requested_comp_provider": "fixture",
                "effective_comp_provider": comps.adapter_id,
                "requested_verifier_provider": "deterministic",
                "effective_verifier_provider": "deterministic-candidate-verifier-v1",
                "verifier_fallback_reason": None,
                "requested_identity_provider": "deterministic",
                "effective_identity_provider": "deterministic-identity-normalizer-v1",
                "identity_provider_fallback_reason": None,
                "requested_evidence_verifier_provider": "conditional_openai",
                "effective_evidence_verifier_provider": evidence_verifier.adapter_id,
                "evidence_verifier_fallback_reason": None,
            },
        )

        result = scan_service.run_scan(
            ScanRequest.model_validate_json(metadata()),
            demo_bytes("demo-confirmed.fixture"),
            fast_evidence_refinement=True,
        )

        self.assertEqual(result.status, "complete")
        self.assertEqual(delegate.calls, [])

    def test_ai_evidence_refinement_updates_fast_progress_after_delegate(self) -> None:
        delegate = RecordingEvidenceDelegate()
        evidence_verifier = ConditionalEvidenceRelevanceVerifier(delegate=delegate)
        recognition_adapter = DeterministicDemoRecognitionAdapter()
        comps = FixtureCompAdapter()
        progress_store: dict[str, ScanProgressResult] = {}
        scan_service = ScanService(
            progress_store=progress_store,
            job_store=None,
            recognition=recognition_adapter,
            verifier=DeterministicCandidateVerifier(),
            identity_normalizer=DeterministicIdentityNormalizer(),
            evidence_verifier=evidence_verifier,
            verification_routing=CandidateVerificationRoutingConfig(),
            comps=comps,
            valuation_policy=SoldFirstValuationPolicy(),
            provider_selection={},
        )
        request = ScanRequest.model_validate_json(metadata())
        risky_evidence = PriceEvidence(
            evidence_kind="active_listing_proxy",
            price_basis="active_asking",
            amount=Money(amount="129.99", currency="USD"),
            source="test",
            provider_item_ref="risky-active",
            retrieved_at="2026-07-29T00:00:00Z",
            identity_match=0.95,
            provider_operation="shopping",
            provider_endpoint="/shopping",
            marketplace="fixture",
            source_title="Hot Wheels Premium Godzilla Nissan Skyline GT-R BNR34",
        )
        progress_store[request.scan_id] = ScanProgressResult(
            scan_id=request.scan_id,
            execution_mode=request.execution_mode,
            state="fast_priced",
            sequence=3,
            candidates=[
                Candidate(
                    item_id="candidate-1",
                    display_name="Hot Wheels Premium Godzilla Nissan Skyline GT-R BNR34",
                    condition="carded",
                    confidence=0.9,
                )
            ],
            evidence=[risky_evidence],
            evidence_decisions=[],
            valuation=None,
            error=None,
            warnings=[],
            timings=[],
            diagnostics=WorkflowDiagnostics(
                provider_state="valued",
                recognition_cache_state="disabled",
                comp_cache_state="disabled",
                ai_identity_status="confirmed",
                ai_identity_summary="candidate",
                candidate_count=1,
                evidence_count=1,
                active_evidence_count=1,
                sold_evidence_count=0,
                price_source="active_listing_proxy",
                risk_flags=[],
            ),
            product_identity=None,
            pricing_query_plan=PricingQueryPlan(
                primary_query="hot wheels premium godzilla nissan skyline gt-r bnr34",
                fallback_queries=[],
                required_anchors=[],
                optional_anchors=[],
                excluded_terms=[],
                query_version="test-query-v1",
            ),
            candidate_verification=None,
            recognition_mode="demo",
            recognition_adapter=recognition_adapter.adapter_id,
            updated_at="2026-07-29T00:00:00Z",
        )

        scan_service.refresh_ai_evidence_refinement(request)

        progress = progress_store[request.scan_id]
        self.assertEqual(len(delegate.calls), 1)
        self.assertEqual(progress.state, "verified")
        self.assertEqual(progress.sequence, 4)
        self.assertIn(
            "AI evidence refinement completed; fast estimate retained.",
            progress.warnings,
        )
        self.assertEqual(
            progress.diagnostics.evidence_relevance_provider,
            "recording-evidence-delegate-v1",
        )

    def test_ai_evidence_refinement_reprices_when_delegate_changes_evidence(self) -> None:
        delegate = TrimmingEvidenceDelegate()
        evidence_verifier = ConditionalEvidenceRelevanceVerifier(delegate=delegate)
        recognition_adapter = DeterministicDemoRecognitionAdapter()
        progress_store: dict[str, ScanProgressResult] = {}
        scan_service = ScanService(
            progress_store=progress_store,
            job_store=None,
            recognition=recognition_adapter,
            verifier=DeterministicCandidateVerifier(),
            identity_normalizer=DeterministicIdentityNormalizer(),
            evidence_verifier=evidence_verifier,
            verification_routing=CandidateVerificationRoutingConfig(),
            comps=FixtureCompAdapter(),
            valuation_policy=SoldFirstValuationPolicy(),
            provider_selection={},
        )
        request = ScanRequest.model_validate_json(metadata())
        evidence = [
            PriceEvidence(
                evidence_kind="active_listing_proxy",
                price_basis="active_asking",
                amount=Money(amount=amount, currency="USD"),
                source="test",
                provider_item_ref=f"active-{index}",
                retrieved_at="2026-07-29T00:00:00Z",
                identity_match=0.95,
                provider_operation="shopping",
                provider_endpoint="/shopping",
                marketplace="fixture",
                source_title="Hot Wheels Godzilla Nissan Skyline R34",
            )
            for index, amount in enumerate(
                ["129.99", "119.99", "109.99", "249.99"],
                start=1,
            )
        ]
        progress_store[request.scan_id] = ScanProgressResult(
            scan_id=request.scan_id,
            execution_mode=request.execution_mode,
            state="fast_priced",
            sequence=7,
            candidates=[
                Candidate(
                    item_id="candidate-1",
                    display_name="Hot Wheels Godzilla Nissan Skyline R34",
                    condition="carded",
                    confidence=0.9,
                )
            ],
            evidence=evidence,
            evidence_decisions=[],
            valuation=None,
            error=None,
            warnings=[],
            timings=[],
            diagnostics=WorkflowDiagnostics(
                provider_state="valued",
                recognition_cache_state="disabled",
                comp_cache_state="disabled",
                ai_identity_status="confirmed",
                ai_identity_summary="candidate",
                candidate_count=1,
                evidence_count=4,
                active_evidence_count=4,
                sold_evidence_count=0,
                price_source="active_listing_proxy",
                risk_flags=[],
            ),
            product_identity=None,
            pricing_query_plan=PricingQueryPlan(
                primary_query="hot wheels godzilla nissan skyline r34",
                fallback_queries=[],
                required_anchors=[],
                optional_anchors=[],
                excluded_terms=[],
                query_version="test-query-v1",
            ),
            candidate_verification=None,
            recognition_mode="demo",
            recognition_adapter=recognition_adapter.adapter_id,
            updated_at="2026-07-29T00:00:00Z",
        )

        scan_service.refresh_ai_evidence_refinement(request)

        progress = progress_store[request.scan_id]
        self.assertEqual(len(delegate.calls), 1)
        self.assertEqual(progress.state, "verified")
        self.assertEqual(progress.sequence, 8)
        self.assertEqual(len(progress.evidence), 3)
        self.assertIsNotNone(progress.valuation)
        assert progress.valuation is not None
        self.assertEqual(progress.valuation.evidence_kind, "active_listing_proxy")
        self.assertIn(
            "Estimate refined after AI evidence verification.",
            progress.warnings,
        )
        self.assertIn("ai_evidence_refined", progress.diagnostics.risk_flags)
        self.assertEqual(progress.diagnostics.evidence_accepted_count, 3)
        self.assertEqual(progress.diagnostics.evidence_rejected_count, 1)
        self.assertEqual(
            progress.diagnostics.evidence_relevance_provider,
            "trimming-evidence-delegate-v1",
        )

    def test_ai_evidence_refinement_does_not_overwrite_identity_correction(
        self,
    ) -> None:
        scan_id = "550e8400-e29b-41d4-a716-446655440000"
        request = ScanRequest.model_validate_json(metadata(scan_id=scan_id))
        original_query = PricingQueryPlan(
            primary_query="hot wheels premium godzilla nissan skyline gt-r bnr34",
            fallback_queries=[],
            required_anchors=["skyline"],
            optional_anchors=[],
            excluded_terms=[],
            query_version="test-query-v1",
        )
        corrected_query = PricingQueryPlan(
            primary_query="hot wheels corrected skyline",
            fallback_queries=[],
            required_anchors=["corrected"],
            optional_anchors=[],
            excluded_terms=[],
            query_version="test-query-v1",
        )
        risky_evidence = PriceEvidence(
            evidence_kind="active_listing_proxy",
            price_basis="active_asking",
            amount=Money(amount="129.99", currency="USD"),
            source="test",
            provider_item_ref="risky-active",
            retrieved_at="2026-07-29T00:00:00Z",
            identity_match=0.95,
            provider_operation="shopping",
            provider_endpoint="/shopping",
            marketplace="fixture",
            source_title="Hot Wheels Premium Godzilla Nissan Skyline GT-R BNR34",
        )
        current = ScanProgressResult(
            scan_id=scan_id,
            execution_mode=request.execution_mode,
            state="fast_priced",
            sequence=3,
            candidates=[
                Candidate(
                    item_id="candidate-1",
                    display_name="Hot Wheels Premium Godzilla Nissan Skyline GT-R BNR34",
                    condition="carded",
                    confidence=0.9,
                )
            ],
            evidence=[risky_evidence],
            evidence_decisions=[],
            valuation=None,
            error=None,
            warnings=[],
            timings=[],
            diagnostics=WorkflowDiagnostics(
                provider_state="valued",
                recognition_cache_state="disabled",
                comp_cache_state="disabled",
                ai_identity_status="confirmed",
                ai_identity_summary="candidate",
                candidate_count=1,
                evidence_count=1,
                active_evidence_count=1,
                sold_evidence_count=0,
                price_source="active_listing_proxy",
                risk_flags=[],
            ),
            product_identity=None,
            pricing_query_plan=original_query,
            candidate_verification=None,
            recognition_mode="demo",
            recognition_adapter="flipradar-demo-recognition-v1",
            updated_at="2026-07-29T00:00:00Z",
        )
        progress_store = {scan_id: current}

        class MutatingEvidenceDelegate:
            adapter_id = "mutating-evidence-delegate-v1"

            def __init__(self) -> None:
                self.calls = 0

            def verify(
                self,
                *,
                normalized_identity: str | None,
                evidence: list[PriceEvidence],
            ) -> EvidenceRelevanceResult:
                del normalized_identity
                self.calls += 1
                progress_store[scan_id] = current.model_copy(
                    update={
                        "state": "completed",
                        "sequence": 5,
                        "pricing_query_plan": corrected_query,
                        "warnings": ["identity correction applied"],
                    }
                )
                return DeterministicEvidenceRelevanceVerifier().verify(
                    normalized_identity=corrected_query.primary_query,
                    evidence=evidence,
                )

        delegate = MutatingEvidenceDelegate()
        evidence_verifier = ConditionalEvidenceRelevanceVerifier(delegate=delegate)
        recognition_adapter = DeterministicDemoRecognitionAdapter()
        scan_service = ScanService(
            progress_store=progress_store,
            job_store=None,
            recognition=recognition_adapter,
            verifier=DeterministicCandidateVerifier(),
            identity_normalizer=DeterministicIdentityNormalizer(),
            evidence_verifier=evidence_verifier,
            verification_routing=CandidateVerificationRoutingConfig(),
            comps=FixtureCompAdapter(),
            valuation_policy=SoldFirstValuationPolicy(),
            provider_selection={},
        )

        scan_service.refresh_ai_evidence_refinement(request)

        progress = progress_store[scan_id]
        self.assertEqual(delegate.calls, 1)
        self.assertEqual(progress.sequence, 5)
        self.assertEqual(progress.pricing_query_plan.primary_query, corrected_query.primary_query)
        self.assertEqual(progress.warnings, ["identity correction applied"])
        self.assertIsNone(progress.valuation)

    def test_late_sold_timeout_preserves_active_evidence_error(self) -> None:
        class TimeoutSoldProvider:
            adapter_id = "timeout-sold-provider"

            def retrieve(self, query: CompQuery):
                raise ApifyAdapterError("COMP_TIMEOUT", "sold provider timed out")

        scan_id = "550e8400-e29b-41d4-a716-446655440000"
        request = ScanRequest.model_validate_json(metadata())
        active_evidence = [
            PriceEvidence(
                evidence_kind="active_listing_proxy",
                price_basis="active_asking",
                amount=Money(amount=amount, currency="USD"),
                source="test_active_provider",
                provider_item_ref=reference,
                retrieved_at="2026-07-04T00:00:00Z",
                identity_match=0.66,
                provider_operation="shopping",
                provider_endpoint="/shopping",
                marketplace="google.serper.dev/shopping",
                source_title="Synthetic Demo Carded Car active listing",
            )
            for reference, amount in [
                ("active-one", "2.54"),
                ("active-two", "5.00"),
                ("active-three", "9.64"),
            ]
        ]
        current = ScanProgressResult(
            scan_id=scan_id,
            execution_mode="fixture",
            state="fast_priced",
            sequence=2,
            candidates=[
                Candidate(
                    item_id="demo-carded-car",
                    display_name="Synthetic Demo Carded Car",
                    condition="carded",
                    confidence=0.76,
                )
            ],
            evidence=active_evidence,
            valuation=None,
            error=None,
            warnings=[],
            timings=[],
            diagnostics=WorkflowDiagnostics(
                provider_state="degraded",
                recognition_cache_state="disabled",
                comp_cache_state="disabled",
                ai_identity_status="confirmed",
                ai_identity_summary="AI identity confirmed: Synthetic Demo Carded Car (76%).",
                top_candidate_confidence=0.76,
                identity_anchor_count=0,
                candidate_count=1,
                evidence_count=len(active_evidence),
                active_evidence_count=len(active_evidence),
                sold_evidence_count=0,
                price_source="active_listing_proxy",
                risk_flags=["active_price_only"],
            ),
            recognition_mode="demo",
            recognition_adapter="flipradar-demo-recognition-v1",
            updated_at="2026-07-03T00:00:00Z",
        )
        progress_store = {scan_id: current}

        scan_service_for_late_sold(progress_store).refresh_late_sold(
            request,
            demo_bytes("demo-confirmed.fixture"),
            late_sold_provider=TimeoutSoldProvider(),
        )

        progress = progress_store[scan_id]
        self.assertEqual(progress.state, "degraded")
        self.assertEqual(progress.sequence, 4)
        self.assertIsNotNone(progress.error)
        assert progress.error is not None
        self.assertEqual(
            progress.error.code,
            "INSUFFICIENT_ACTIVE_LISTING_REFERENCES",
        )
        self.assertNotEqual(progress.error.code, "COMP_TIMEOUT")
        self.assertEqual(progress.evidence, active_evidence)
        self.assertEqual(progress.diagnostics.price_source, "active_listing_proxy")
        self.assertEqual(progress.diagnostics.active_evidence_count, 3)
        self.assertEqual(progress.diagnostics.sold_evidence_count, 0)
        self.assertEqual(progress.diagnostics.sold_lookup_status, "failed")
        self.assertTrue(
            any("Sold listings timed out" in warning for warning in progress.warnings)
        )

    def test_late_sold_refresh_does_not_overwrite_identity_correction(
        self,
    ) -> None:
        scan_id = "550e8400-e29b-41d4-a716-446655440000"
        request = ScanRequest.model_validate_json(metadata(scan_id=scan_id))
        original_query = PricingQueryPlan(
            primary_query="hot wheels original casting",
            fallback_queries=[],
            required_anchors=["original"],
            optional_anchors=[],
            excluded_terms=[],
            query_version="test-query-v1",
        )
        corrected_query = PricingQueryPlan(
            primary_query="hot wheels corrected casting",
            fallback_queries=[],
            required_anchors=["corrected"],
            optional_anchors=[],
            excluded_terms=[],
            query_version="test-query-v1",
        )
        current = ScanProgressResult(
            scan_id=scan_id,
            execution_mode="fixture",
            state="fast_priced",
            sequence=2,
            candidates=[
                Candidate(
                    item_id="demo-carded-car",
                    display_name="Synthetic Demo Carded Car",
                    condition="carded",
                    confidence=0.76,
                )
            ],
            evidence=[],
            evidence_decisions=[],
            valuation=None,
            error=None,
            warnings=[],
            timings=[],
            diagnostics=WorkflowDiagnostics(
                provider_state="retrieved",
                recognition_cache_state="disabled",
                comp_cache_state="disabled",
                ai_identity_status="confirmed",
                ai_identity_summary="candidate",
                candidate_count=1,
                evidence_count=0,
                active_evidence_count=0,
                sold_evidence_count=0,
                price_source="none",
                risk_flags=[],
            ),
            product_identity=None,
            pricing_query_plan=original_query,
            recognition_mode="demo",
            recognition_adapter="flipradar-demo-recognition-v1",
            updated_at="2026-07-03T00:00:00Z",
        )
        progress_store = {scan_id: current}

        class MutatingSoldProvider:
            adapter_id = "mutating-sold-provider"

            def retrieve(self, query: CompQuery):
                progress_store[scan_id] = current.model_copy(
                    update={
                        "state": "completed",
                        "sequence": 4,
                        "pricing_query_plan": corrected_query,
                        "warnings": ["identity correction applied"],
                    }
                )
                return FixtureCompAdapter().retrieve(query)

        scan_service_for_late_sold(progress_store).refresh_late_sold(
            request,
            demo_bytes("demo-confirmed.fixture"),
            late_sold_provider=MutatingSoldProvider(),
        )

        progress = progress_store[scan_id]
        self.assertEqual(progress.sequence, 4)
        self.assertEqual(progress.pricing_query_plan.primary_query, corrected_query.primary_query)
        self.assertEqual(progress.warnings, ["identity correction applied"])
        self.assertIsNone(progress.valuation)

    def test_late_sold_refresh_marks_cached_sold_evidence_for_ui(self) -> None:
        class CachedFixtureSoldProvider:
            adapter_id = "test-cached-sold-provider"

            def __init__(self, cache_state: str) -> None:
                self.last_cache_state = cache_state
                self._fixture = FixtureCompAdapter()

            def retrieve(self, query: CompQuery):
                return self._fixture.retrieve(query)

        scan_id = "550e8400-e29b-41d4-a716-446655440000"
        request = ScanRequest.model_validate_json(metadata())
        current = ScanProgressResult(
            scan_id=scan_id,
            execution_mode="fixture",
            state="fast_priced",
            sequence=2,
            candidates=[
                Candidate(
                    item_id="demo-carded-car",
                    display_name="Synthetic Demo Carded Car",
                    condition="carded",
                    confidence=0.94,
                )
            ],
            evidence=[],
            valuation=None,
            error=None,
            warnings=[],
            timings=[],
            recognition_mode="demo",
            recognition_adapter="flipradar-demo-recognition-v1",
            updated_at="2026-07-03T00:00:00Z",
        )
        progress_store = {scan_id: current}

        scan_service_for_late_sold(progress_store).refresh_late_sold(
            request,
            demo_bytes("demo-confirmed.fixture"),
            late_sold_provider=CachedFixtureSoldProvider("fresh_hit"),
        )

        progress = progress_store[scan_id]
        self.assertEqual(progress.state, "completed")
        self.assertTrue(
            any("served from local cache" in warning for warning in progress.warnings)
        )

    def test_late_sold_refresh_marks_stale_cache_refresh_for_ui(self) -> None:
        class StaleCachedFixtureSoldProvider:
            adapter_id = "test-stale-cached-sold-provider"
            last_cache_state = "stale_hit"

            def retrieve(self, query: CompQuery):
                return FixtureCompAdapter().retrieve(query)

        scan_id = "550e8400-e29b-41d4-a716-446655440000"
        request = ScanRequest.model_validate_json(metadata())
        current = ScanProgressResult(
            scan_id=scan_id,
            execution_mode="fixture",
            state="fast_priced",
            sequence=2,
            candidates=[
                Candidate(
                    item_id="demo-carded-car",
                    display_name="Synthetic Demo Carded Car",
                    condition="carded",
                    confidence=0.94,
                )
            ],
            evidence=[],
            valuation=None,
            error=None,
            warnings=[],
            timings=[],
            recognition_mode="demo",
            recognition_adapter="flipradar-demo-recognition-v1",
            updated_at="2026-07-03T00:00:00Z",
        )
        progress_store = {scan_id: current}

        scan_service_for_late_sold(progress_store).refresh_late_sold(
            request,
            demo_bytes("demo-confirmed.fixture"),
            late_sold_provider=StaleCachedFixtureSoldProvider(),
        )

        progress = progress_store[scan_id]
        self.assertEqual(progress.state, "completed")
        self.assertTrue(
            any("refresh in the background" in warning for warning in progress.warnings)
        )

    def test_manual_scan_reuses_sqlite_recognition_cache_when_enabled(self) -> None:
        class CountingLiveRecognitionAdapter:
            adapter_id = "test-live-recognition-cache"
            recognition_mode = "live"

            def __init__(self) -> None:
                self.calls = 0

            def recognize(self, frame: bytes) -> RecognitionResult:
                self.calls += 1
                if frame != b"\xff\xd8\xff\xe0same-live-frame":
                    raise AssertionError("unexpected frame bytes")
                return RecognitionResult(
                    candidates=(
                        Candidate(
                            item_id="cached-lens-test",
                            display_name="Hot Wheels Ferrari F40",
                            condition="carded",
                            confidence=0.9,
                        ),
                    ),
                    disposition="confirmed",
                    recognition_mode="live",
                    adapter_id=self.adapter_id,
                    artifact_id="test",
                    artifact_sha256=None,
                )

        with tempfile.TemporaryDirectory() as tmp:
            recognition_adapter = CountingLiveRecognitionAdapter()
            job_store = ScanJobStore(AgentStorage(Path(tmp) / "agent.db"))
            client = TestClient(
                create_app(
                    session_token=SESSION_TOKEN,
                    allowed_extension_origin=EXTENSION_ORIGIN,
                    allowed_host="testserver",
                    recognition_adapter=recognition_adapter,
                    comp_adapter=FixtureCompAdapter(),
                    job_store=job_store,
                ),
                headers={
                    "origin": EXTENSION_ORIGIN,
                    "x-flipradar-session": SESSION_TOKEN,
                },
            )
            frame = b"\xff\xd8\xff\xe0same-live-frame"

            for index in range(2):
                scan_id = f"550e8400-e29b-41d4-a716-44665544000{index}"
                response = client.post(
                    "/api/v1/scans",
                    data={"metadata": metadata(execution_mode="live", scan_id=scan_id)},
                    files={"frame": ("frame.jpg", frame, "image/jpeg")},
                )
                self.assertEqual(response.status_code, 200)

            self.assertEqual(recognition_adapter.calls, 1)

    def test_manual_scan_reuses_sqlite_comp_cache_when_enabled(self) -> None:
        class CountingFixtureCompProvider:
            adapter_id = "test-fixture-sold-provider"

            def __init__(self) -> None:
                self.calls = 0
                self._fixture = FixtureCompAdapter()

            def retrieve(self, query: CompQuery):
                self.calls += 1
                return self._fixture.retrieve(query)

        with tempfile.TemporaryDirectory() as tmp:
            comp_adapter = CountingFixtureCompProvider()
            job_store = ScanJobStore(AgentStorage(Path(tmp) / "agent.db"))
            client = TestClient(
                create_app(
                    session_token=SESSION_TOKEN,
                    allowed_extension_origin=EXTENSION_ORIGIN,
                    allowed_host="testserver",
                    comp_adapter=comp_adapter,
                    job_store=job_store,
                ),
                headers={
                    "origin": EXTENSION_ORIGIN,
                    "x-flipradar-session": SESSION_TOKEN,
                },
            )

            for index in range(2):
                scan_id = f"550e8400-e29b-41d4-a716-44665544000{index}"
                response = client.post(
                    "/api/v1/scans",
                    data={"metadata": metadata(scan_id=scan_id)},
                    files={
                        "frame": (
                            "demo.fixture",
                            demo_bytes("demo-confirmed.fixture"),
                            "image/jpeg",
                        )
                    },
                )
                self.assertEqual(response.status_code, 200)

            self.assertEqual(comp_adapter.calls, 1)
            with job_store.storage.connect() as connection:
                rows = connection.execute(
                    """
                    SELECT stage, status, cache_state, normalized_count
                    FROM provider_timings
                    ORDER BY id
                    """
                ).fetchall()
            self.assertIn(
                ("recognize_item", "success", "miss", 3),
                [
                    (
                        row["stage"],
                        row["status"],
                        row["cache_state"],
                        row["normalized_count"],
                    )
                    for row in rows
                ],
            )
            self.assertIn(
                ("recognize_item", "success", "fresh_hit", 3),
                [
                    (
                        row["stage"],
                        row["status"],
                        row["cache_state"],
                        row["normalized_count"],
                    )
                    for row in rows
                ],
            )
            self.assertIn(
                ("retrieve_comps", "success", "miss", 3),
                [
                    (
                        row["stage"],
                        row["status"],
                        row["cache_state"],
                        row["normalized_count"],
                    )
                    for row in rows
                ],
            )
            self.assertIn(
                ("retrieve_comps", "success", "fresh_hit", 3),
                [
                    (
                        row["stage"],
                        row["status"],
                        row["cache_state"],
                        row["normalized_count"],
                    )
                    for row in rows
                ],
            )

    def test_async_scan_accepts_then_updates_polling_snapshot(self) -> None:
        scan_id = "550e8400-e29b-41d4-a716-446655440000"
        response = self.client.post(
            "/api/v1/scans/async",
            data={"metadata": metadata()},
            files={
                "frame": (
                    "demo.fixture",
                    demo_bytes("demo-confirmed.fixture"),
                    "image/jpeg",
                )
            },
        )

        self.assertEqual(response.status_code, 200)
        accepted = ScanAccepted.model_validate(response.json())
        self.assertEqual(accepted.scan_id, scan_id)
        self.assertEqual(accepted.state, "captured")
        self.assertEqual(accepted.sequence, 0)
        self.assertEqual(accepted.poll_url, f"/api/v1/scans/{scan_id}")
        self.assertEqual(accepted.poll_after_ms, 100)

        progress_response = self.client.get(f"/api/v1/scans/{scan_id}")
        progress = ScanProgressResult.model_validate(progress_response.json())
        self.assertEqual(progress.state, "completed")
        self.assertEqual(progress.sequence, 3)
        self.assertEqual(progress.valuation.evidence_kind, "sold_transaction")

    def test_async_scan_can_trigger_dev_only_dataset_collection(self) -> None:
        collector = RecordingDatasetCollector()
        client = TestClient(
            create_app(
                session_token=SESSION_TOKEN,
                allowed_extension_origin=EXTENSION_ORIGIN,
                allowed_host="testserver",
                dataset_collector=collector,
            ),
            headers={
                "origin": EXTENSION_ORIGIN,
                "x-flipradar-session": SESSION_TOKEN,
            },
        )
        frame_bytes = demo_bytes("demo-confirmed.fixture")

        response = client.post(
            "/api/v1/scans/async",
            data={"metadata": metadata()},
            files={
                "frame": (
                    "demo.fixture",
                    frame_bytes,
                    "image/jpeg",
                )
            },
        )

        self.assertEqual(response.status_code, 200)
        accepted = ScanAccepted.model_validate(response.json())
        progress_response = client.get(f"/api/v1/scans/{accepted.scan_id}")
        progress = ScanProgressResult.model_validate(progress_response.json())
        self.assertEqual(progress.state, "completed")
        self.assertEqual(len(collector.calls), 1)
        call = collector.calls[0]
        self.assertEqual(call["request"].scan_id, accepted.scan_id)
        self.assertEqual(call["frame_bytes"], frame_bytes)
        self.assertEqual(call["frame_content_type"], "image/jpeg")
        seed_scan = call["seed_scan"]
        self.assertIsInstance(seed_scan, ScanResult)
        assert isinstance(seed_scan, ScanResult)
        self.assertEqual(seed_scan.scan_id, accepted.scan_id)
        self.assertGreater(len(seed_scan.candidates), 0)

    def test_scan_progress_is_pairing_protected_and_404_for_missing_scan(self) -> None:
        missing = self.client.get(
            "/api/v1/scans/550e8400-e29b-41d4-a716-446655440001",
            headers={"origin": ""},
        )
        self.assertEqual(missing.status_code, 404)

        wrong_token = self.client.get(
            "/api/v1/scans/550e8400-e29b-41d4-a716-446655440000",
            headers={"x-flipradar-session": "x" * 32},
        )
        self.assertEqual(wrong_token.status_code, 401)

    def test_low_confidence_fixture_still_values_with_warning(self) -> None:
        response = self.client.post(
            "/api/v1/scans",
            data={"metadata": metadata()},
            files={
                "frame": (
                    "uncertain.fixture",
                    demo_bytes("demo-uncertain.fixture"),
                    "image/jpeg",
                )
            },
        )
        self.assertEqual(response.status_code, 200)
        result = ScanResult.model_validate(response.json())
        self.assertEqual(result.status, "complete")
        self.assertIsNone(result.error)
        self.assertLess(result.candidates[0].confidence, 0.60)
        self.assertEqual(result.recognition_mode, "demo")
        self.assertEqual(
            [timing.stage for timing in result.timings],
            [
                "subject_crop",
                "recognize_item",
                "normalize_identity",
                "build_pricing_query_plan",
                "retrieve_comps",
                "verify_evidence_relevance",
                "calculate_valuation",
                "verify_candidate",
            ],
        )
        self.assertEqual(result.candidate_verification.status, "confirmed")
        self.assertTrue(result.candidate_verification.pricing_allowed)
        self.assertIsNotNone(result.valuation)
        self.assertEqual(len(result.warnings), 1)
        self.assertIn("below 60%", result.warnings[0])
        self.assertIn("high-risk", result.warnings[0])

    def test_fixture_scan_uses_optional_contemplated_bid_for_profit(self) -> None:
        response = self.client.post(
            "/api/v1/scans",
            data={"metadata": metadata(contemplated_bid="5.00")},
            files={
                "frame": (
                    "demo.fixture",
                    demo_bytes("demo-confirmed.fixture"),
                    "image/jpeg",
                )
            },
        )
        result = ScanResult.model_validate(response.json())
        self.assertEqual(result.status, "complete")
        self.assertEqual(result.valuation.estimated_net_profit.amount, "16.30")

    def test_unknown_bytes_are_unsupported_and_never_reach_comps(self) -> None:
        response = self.client.post(
            "/api/v1/scans",
            data={"metadata": metadata()},
            files={"frame": ("unknown.jpg", b"not-a-demo-artifact", "image/jpeg")},
        )
        self.assertEqual(response.status_code, 200)
        result = ScanResult.model_validate(response.json())
        self.assertEqual(result.status, "degraded")
        self.assertEqual(result.error.code, "UNSUPPORTED_OR_UNRECOGNIZED_ITEM")
        self.assertEqual(result.candidates, [])
        self.assertEqual(
            [timing.stage for timing in result.timings],
            ["subject_crop", "recognize_item"],
        )
        self.assertIn("not live CV", result.error.message)

    def test_auto_mode_is_explicitly_rejected(self) -> None:
        response = self.client.post(
            "/api/v1/scans",
            data={"metadata": metadata(mode="auto")},
            files={"frame": ("demo.jpg", b"not-read", "image/jpeg")},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["error"]["code"], "AUTO_MODE_UNSUPPORTED")
        self.assertEqual(response.json()["recognition_mode"], "demo")

    def test_graph_passes_provider_neutral_comp_query(self) -> None:
        class RecordingCompAdapter:
            adapter_id = "recording-comp"

            def __init__(self) -> None:
                self.query: CompQuery | None = None

            def retrieve(self, query: CompQuery):
                self.query = query
                return FixtureCompAdapter().retrieve(query)

        adapter = RecordingCompAdapter()
        frame = demo_bytes("demo-confirmed.fixture")
        request = ScanRequest.model_validate_json(metadata())

        result = run_fixture_scan(request, frame, comps=adapter)

        self.assertEqual(result.status, "complete")
        self.assertIsNotNone(adapter.query)
        self.assertEqual(adapter.query.frame, frame)
        self.assertEqual(
            adapter.query.candidate.item_id,
            result.candidates[0].item_id,
        )
        self.assertIsNotNone(result.product_identity)
        self.assertIsNotNone(result.pricing_query_plan)
        self.assertEqual(
            adapter.query.candidate.display_name,
            result.pricing_query_plan.primary_query,
        )
        self.assertEqual(
            result.diagnostics.primary_pricing_query,
            result.pricing_query_plan.primary_query,
        )

    def test_graph_blocks_make_only_hot_wheels_before_comp_provider(self) -> None:
        class MakeOnlyRecognition:
            adapter_id = "test-make-only-recognition"
            recognition_mode = "live"

            def recognize(self, frame: bytes):
                del frame
                return RecognitionResult(
                    candidates=(
                        Candidate(
                            item_id="candidate-datsun",
                            display_name="Hot Wheels Datsun Diecast Trucks for sale",
                            condition="carded",
                            confidence=0.42,
                        ),
                    ),
                    disposition="uncertain",
                    recognition_mode="live",
                    adapter_id=self.adapter_id,
                    artifact_id=None,
                    artifact_sha256=None,
                )

        comps = StableSoldCompAdapter()
        request = ScanRequest.model_validate_json(metadata(execution_mode="live"))

        result = run_fixture_scan(
            request,
            b"make-only-frame",
            recognition=MakeOnlyRecognition(),
            comps=comps,
        )

        self.assertEqual(result.status, "degraded")
        self.assertEqual(result.error.code, "NEEDS_CASTING_CONFIRMATION")
        self.assertEqual(comps.queries, [])
        self.assertIsNotNone(result.pricing_query_plan)
        self.assertEqual(result.pricing_query_plan.primary_query, "hot wheels datsun")
        self.assertTrue(any("Possible casting: Datsun 620" in warning for warning in result.warnings))
        self.assertNotIn("retrieve_comps", [timing.stage for timing in result.timings])

        service = scan_service_for_late_sold({})
        service.recognition = MakeOnlyRecognition()
        service.comps = comps
        service.run_scan(request, b"make-only-frame", fast_progress_for_late_sold=True)
        snapshot = service.progress_store[request.scan_id]
        self.assertEqual(snapshot.state, "degraded")
        self.assertTrue(snapshot.trace_summary.terminal)
        self.assertEqual(snapshot.error.code, "NEEDS_CASTING_CONFIRMATION")
        service.refresh_late_sold(request, b"make-only-frame", late_sold_provider=comps)
        self.assertEqual(comps.queries, [])
        self.assertEqual(snapshot, service.progress_store[request.scan_id])

    def test_evidence_verifier_exception_never_publishes_unverified_price(self) -> None:
        class BrokenVerifier:
            adapter_id = "broken-test-verifier"

            def verify(self, **kwargs):
                raise TimeoutError("unavailable")

        service = scan_service_for_late_sold({})
        service.evidence_verifier = BrokenVerifier()
        request = ScanRequest.model_validate_json(metadata())
        frame = demo_bytes("demo-confirmed.fixture")
        snapshots = []
        with patch.object(service, "save_progress", side_effect=snapshots.append):
            result = service.run_scan(request, frame, fast_progress_for_late_sold=True)
        self.assertEqual(result.status, "degraded")
        self.assertIsNone(result.valuation)
        self.assertEqual(result.evidence, [])
        self.assertTrue(result.error.retryable)
        self.assertEqual(result.timings[-1].status, "error")
        self.assertEqual(result.timings[-1].stage, "verify_evidence_relevance")
        self.assertTrue(result.evidence_decisions)
        self.assertFalse(any(item.accepted for item in result.evidence_decisions))
        self.assertTrue(snapshots[-1].trace_summary.terminal)
        self.assertTrue(all(not item.evidence and not item.valuation for item in snapshots))

    def test_ai_refinement_closes_only_after_last_requested_stage(self) -> None:
        for late_sold in (False, True):
            with self.subTest(late_sold=late_sold):
                service = scan_service_for_late_sold({})
                service.evidence_verifier = ConditionalEvidenceRelevanceVerifier(
                    delegate=RecordingEvidenceDelegate()
                )
                request = ScanRequest.model_validate_json(metadata())
                frame = demo_bytes("demo-confirmed.fixture")
                service.run_scan(
                    request, frame, fast_progress_for_late_sold=late_sold,
                    fast_evidence_refinement=True,
                )
                initial = service.progress_store[request.scan_id]
                self.assertEqual(initial.state, "fast_priced")
                self.assertIsNotNone(initial.valuation)
                self.assertFalse(initial.trace_summary.terminal)
                service.refresh_ai_evidence_refinement(
                    request, has_late_sold_provider=late_sold
                )
                refined = service.progress_store[request.scan_id]
                self.assertGreater(refined.sequence, initial.sequence)
                self.assertEqual(refined.trace_summary.terminal, not late_sold)
                if late_sold:
                    self.assertEqual(refined.state, "fast_priced")
                    service.refresh_late_sold(request, frame, late_sold_provider=StableSoldCompAdapter())
                    final = service.progress_store[request.scan_id]
                    self.assertGreater(final.sequence, refined.sequence)
                    self.assertEqual(final.diagnostics.sold_lookup_status, "available")
                    self.assertTrue(final.trace_summary.terminal)

    def test_sold_refresh_distinguishes_empty_review_and_verifier_failure(self) -> None:
        class SparseProvider(StableSoldCompAdapter):
            def __init__(self, count):
                super().__init__()
                self.count = count

            def retrieve(self, query):
                return super().retrieve(query)[:self.count]

        for count, status in ((0, "unavailable"), (1, "review"), (3, "failed")):
            with self.subTest(status=status):
                request = ScanRequest.model_validate_json(metadata())
                service = scan_service_for_late_sold({})
                service.comps = SparseProvider(0)
                frame = demo_bytes("demo-confirmed.fixture")
                service.run_scan(request, frame, fast_progress_for_late_sold=True)
                first = service.progress_store[request.scan_id]
                self.assertEqual(first.state, "verification_pending")
                self.assertFalse(first.trace_summary.terminal)
                self.assertIsNone(first.valuation)
                if status == "failed":
                    service.evidence_verifier = Mock(adapter_id="broken")
                    service.evidence_verifier.verify.side_effect = TimeoutError()
                service.refresh_late_sold(request, frame, late_sold_provider=SparseProvider(count))
                final = service.progress_store[request.scan_id]
                self.assertTrue(final.trace_summary.terminal)
                self.assertEqual(final.state, "degraded")
                self.assertEqual(final.diagnostics.sold_lookup_status, status)
                self.assertIsNone(final.valuation)
                if status == "failed":
                    self.assertEqual(final.evidence, [])
                    self.assertEqual(len(final.evidence_decisions), count)
                    self.assertFalse(any(item.accepted for item in final.evidence_decisions))

    def test_ai_failure_revokes_provisional_price_and_skips_sold(self) -> None:
        service = scan_service_for_late_sold({})
        service.evidence_verifier = ConditionalEvidenceRelevanceVerifier(
            delegate=RecordingEvidenceDelegate()
        )
        request = ScanRequest.model_validate_json(metadata())
        frame = demo_bytes("demo-confirmed.fixture")
        service.run_scan(
            request, frame, fast_progress_for_late_sold=True, fast_evidence_refinement=True
        )
        self.assertIsNotNone(service.progress_store[request.scan_id].valuation)
        with patch.object(service.evidence_verifier, "verify", side_effect=TimeoutError()):
            service.refresh_ai_evidence_refinement(request, has_late_sold_provider=True)
        sold = StableSoldCompAdapter()
        service.refresh_late_sold(request, frame, late_sold_provider=sold)
        final = service.progress_store[request.scan_id]
        self.assertEqual(sold.queries, [])
        self.assertTrue(final.trace_summary.terminal)
        self.assertEqual(final.state, "degraded")
        self.assertIsNone(final.valuation)
        self.assertEqual(final.evidence, [])
        self.assertNotEqual(final.diagnostics.sold_lookup_status, "pending")

    def test_failed_correction_removes_previous_valuation_and_evidence_in_storage(self) -> None:
        for stage in ("retrieve", "verify"):
            with self.subTest(stage=stage), tempfile.TemporaryDirectory() as tmp:
                jobs = ScanJobStore(AgentStorage(Path(tmp) / "agent.db"))
                jobs.initialize()
                service = scan_service_for_late_sold({}, job_store=jobs)
                request = ScanRequest.model_validate_json(metadata())
                service.create_job(request, status="running")
                original = service.run_scan(request, demo_bytes("demo-confirmed.fixture"))
                self.assertIsNotNone(original.valuation)
                self.assertTrue(original.evidence)
                corrected = original.product_identity.model_copy(
                    update={"casting": "Another Car", "model_name": "Another Car"}
                )
                target = service.comps if stage == "retrieve" else service.evidence_verifier
                with patch.object(type(target), stage, side_effect=TimeoutError()):
                    result = service.apply_identity_correction(
                        scan_id=request.scan_id, product_identity=corrected
                    )
                self.assertEqual(jobs.get_progress(request.scan_id), result)
                self.assertEqual(result.state, "degraded")
                self.assertTrue(result.trace_summary.terminal)
                self.assertEqual(result.product_identity, corrected)
                self.assertIsNone(result.valuation)
                self.assertEqual(result.evidence, [])
                self.assertFalse(any(item.accepted for item in result.evidence_decisions))
                self.assertEqual(result.diagnostics.evidence_count, 0)
                self.assertEqual(result.diagnostics.price_source, "none")

    def test_graph_uses_next_candidate_when_top_candidate_is_taxonomy(self) -> None:
        class MixedRecognition:
            adapter_id = "test-mixed-recognition"
            recognition_mode = "live"

            def recognize(self, frame: bytes):
                del frame
                return RecognitionResult(
                    candidates=(
                        Candidate(
                            item_id="candidate-taxonomy",
                            display_name=(
                                "Ford Mustang Shelby GT500 Ford Contemporary "
                                "Manufacture Diecast Cars for sale"
                            ),
                            condition="carded",
                            confidence=0.45,
                        ),
                        Candidate(
                            item_id="candidate-specific",
                            display_name="Hot Wheels 2020 Ford Mustang Shelby GT500",
                            condition="carded",
                            confidence=0.42,
                        ),
                    ),
                    disposition="uncertain",
                    recognition_mode="live",
                    adapter_id=self.adapter_id,
                    artifact_id=None,
                    artifact_sha256=None,
                )

        comps = StableSoldCompAdapter()
        request = ScanRequest.model_validate_json(metadata(execution_mode="live"))

        result = run_fixture_scan(
            request,
            b"mixed-frame",
            recognition=MixedRecognition(),
            comps=comps,
        )

        self.assertEqual(result.status, "complete")
        self.assertEqual(result.candidates[0].item_id, "candidate-specific")
        self.assertEqual(len(comps.queries), 1)
        self.assertEqual(
            comps.queries[0].candidate.display_name,
            "hot wheels 2020 ford mustang shelby gt500",
        )
        self.assertTrue(
            any("selected from another Lens result" in warning for warning in result.warnings)
        )

    def test_graph_publishes_verified_evidence_only_after_valuation(self) -> None:
        request = ScanRequest.model_validate_json(metadata())
        progress: list[ScanProgressResult] = []

        result = run_fixture_scan(
            request,
            demo_bytes("demo-confirmed.fixture"),
            progress_sink=progress.append,
        )

        self.assertEqual(result.status, "complete")
        self.assertEqual(
            [(item.state, item.sequence) for item in progress],
            [("recognized", 1), ("completed", 3)],
        )
        self.assertEqual(
            [timing.stage for timing in result.timings],
            [
                "recognize_item",
                "normalize_identity",
                "build_pricing_query_plan",
                "retrieve_comps",
                "verify_evidence_relevance",
                "calculate_valuation",
            ],
        )
        self.assertIsNotNone(progress[-1].product_identity)
        self.assertIsNotNone(progress[-1].pricing_query_plan)
        self.assertEqual(progress[0].candidates[0].display_name, "Synthetic Demo Carded Car")
        self.assertIsNotNone(progress[0].diagnostics)
        self.assertEqual(progress[0].diagnostics.ai_identity_status, "confirmed")
        self.assertEqual(progress[0].diagnostics.provider_state, "running")
        self.assertEqual(progress[1].evidence[0].evidence_kind, "sold_transaction")
        self.assertEqual(progress[1].diagnostics.price_source, "sold_transaction")
        self.assertEqual(progress[1].valuation.evidence_kind, "sold_transaction")
        self.assertEqual(progress[1].diagnostics.provider_state, "valued")
        self.assertEqual(result.diagnostics.sold_evidence_count, 3)
        self.assertEqual(progress[1].timings[-1].stage, "calculate_valuation")

    def test_graph_prices_medium_confidence_candidate_before_verification(self) -> None:
        class MediumConfidenceRecognition:
            adapter_id = "test-medium-recognition"
            recognition_mode = "live"

            def recognize(self, frame: bytes):
                del frame
                return RecognitionResult(
                    candidates=(
                        Candidate(
                            item_id="candidate-a",
                            display_name="Hot Wheels Candidate A",
                            condition="carded",
                            confidence=0.50,
                        ),
                        Candidate(
                            item_id="candidate-b",
                            display_name="Hot Wheels Candidate B",
                            condition="carded",
                            confidence=0.48,
                        ),
                    ),
                    disposition="uncertain",
                    recognition_mode="live",
                    adapter_id=self.adapter_id,
                    artifact_id=None,
                    artifact_sha256=None,
                )

        class SelectSecondVerifier:
            adapter_id = "test-select-second-verifier"

            def verify(self, *, frame: bytes, candidates: list[Candidate]):
                self.frame = frame
                self.candidates = candidates
                return CandidateVerificationResult(
                    verifier_id=self.adapter_id,
                    status="confirmed",
                    selected_candidate_index=1,
                    confidence=0.82,
                    pricing_allowed=True,
                    supporting_evidence=["Candidate 2 is supported by visible details."],
                    conflicts=[],
                    missing_evidence=[],
                )

        verifier = SelectSecondVerifier()
        request = ScanRequest.model_validate_json(metadata(execution_mode="live"))
        progress: list[ScanProgressResult] = []

        result = run_fixture_scan(
            request,
            b"medium-confidence-frame",
            recognition=MediumConfidenceRecognition(),
            verifier=verifier,
            verification_routing=CandidateVerificationRoutingConfig(
                direct_confirm_threshold=0.85
            ),
            comps=StableSoldCompAdapter(),
            progress_sink=progress.append,
        )

        self.assertEqual(result.status, "complete")
        self.assertEqual(result.candidates[0].item_id, "candidate-b")
        self.assertEqual(result.candidate_verification.status, "confirmed")
        self.assertTrue(result.candidate_verification.pricing_allowed)
        self.assertEqual(result.candidate_verification.selected_candidate_index, 1)
        self.assertTrue(
            any("Estimate updated" in warning for warning in result.warnings)
        )
        self.assertEqual(
            [(item.state, item.sequence) for item in progress],
            [
                ("recognized", 1),
                ("verification_pending", 3),
                ("repricing", 4),
                ("verified", 6),
            ],
        )
        self.assertEqual(progress[1].candidates[0].item_id, "candidate-a")
        self.assertEqual(progress[-1].candidates[0].item_id, "candidate-b")
        self.assertIsNone(progress[-2].valuation)
        self.assertEqual(progress[-2].evidence, [])
        self.assertTrue(all(
            decision.source_title == "hot wheels candidate b"
            for decision in progress[-1].evidence_decisions
        ))
        self.assertEqual(
            [timing.stage for timing in result.timings],
            [
                "recognize_item",
                "normalize_identity",
                "build_pricing_query_plan",
                "retrieve_comps",
                "verify_evidence_relevance",
                "calculate_valuation",
                "verify_candidate",
                "retrieve_repriced_comps",
                "verify_evidence_relevance",
                "calculate_repriced_valuation",
            ],
        )

    def test_graph_still_prices_low_confidence_candidate_with_verification_warning(self) -> None:
        class LowConfidenceRecognition:
            adapter_id = "test-low-recognition"
            recognition_mode = "live"

            def recognize(self, frame: bytes):
                del frame
                return RecognitionResult(
                    candidates=(
                        Candidate(
                            item_id="candidate-low",
                            display_name="Hot Wheels Low Consensus Candidate",
                            condition="carded",
                            confidence=0.20,
                        ),
                    ),
                    disposition="uncertain",
                    recognition_mode="live",
                    adapter_id=self.adapter_id,
                    artifact_id=None,
                    artifact_sha256=None,
                )

        request = ScanRequest.model_validate_json(metadata(execution_mode="live"))
        result = run_fixture_scan(
            request,
            b"low-confidence-frame",
            recognition=LowConfidenceRecognition(),
            verification_routing=CandidateVerificationRoutingConfig(
                direct_confirm_threshold=0.85
            ),
            comps=StableSoldCompAdapter(),
        )

        self.assertEqual(result.status, "complete")
        self.assertEqual(result.candidate_verification.status, "ambiguous")
        self.assertTrue(result.candidate_verification.pricing_allowed)
        self.assertIsNotNone(result.valuation)
        self.assertEqual(
            [timing.stage for timing in result.timings],
            [
                "recognize_item",
                "normalize_identity",
                "build_pricing_query_plan",
                "retrieve_comps",
                "verify_evidence_relevance",
                "calculate_valuation",
                "verify_candidate",
            ],
        )
        self.assertTrue(any("Exact version" in warning for warning in result.warnings))

    def test_graph_preserves_fast_estimate_when_verifier_fails(self) -> None:
        class LowConfidenceRecognition:
            adapter_id = "test-low-recognition"
            recognition_mode = "live"

            def recognize(self, frame: bytes):
                del frame
                return RecognitionResult(
                    candidates=(
                        Candidate(
                            item_id="candidate-low",
                            display_name="Hot Wheels Low Consensus Candidate",
                            condition="carded",
                            confidence=0.20,
                        ),
                    ),
                    disposition="uncertain",
                    recognition_mode="live",
                    adapter_id=self.adapter_id,
                    artifact_id=None,
                    artifact_sha256=None,
                )

        class FailingVerifier:
            adapter_id = "test-failing-verifier"

            def verify(self, *, frame: bytes, candidates: list[Candidate]):
                del frame, candidates
                raise RuntimeError("verifier unavailable")

        request = ScanRequest.model_validate_json(metadata(execution_mode="live"))
        progress: list[ScanProgressResult] = []

        result = run_fixture_scan(
            request,
            b"low-confidence-frame",
            recognition=LowConfidenceRecognition(),
            verifier=FailingVerifier(),
            verification_routing=CandidateVerificationRoutingConfig(
                direct_confirm_threshold=0.85
            ),
            comps=StableSoldCompAdapter(),
            progress_sink=progress.append,
        )

        self.assertEqual(result.status, "complete")
        self.assertIsNotNone(result.valuation)
        self.assertIsNone(result.error)
        self.assertEqual(result.candidate_verification.status, "ambiguous")
        self.assertFalse(result.candidate_verification.pricing_allowed)
        self.assertEqual(
            [(item.state, item.sequence) for item in progress],
            [
                ("recognized", 1),
                ("verification_pending", 3),
                ("verified", 4),
            ],
        )
        self.assertTrue(any("did not remove the fast estimate" in warning for warning in result.warnings))

    def test_graph_degrades_when_sold_evidence_is_insufficient(self) -> None:
        class SparseCompAdapter:
            adapter_id = "sparse-comp"

            def retrieve(self, query: CompQuery):
                return FixtureCompAdapter().retrieve(query)[:2]

        request = ScanRequest.model_validate_json(metadata())
        result = run_fixture_scan(
            request,
            demo_bytes("demo-confirmed.fixture"),
            comps=SparseCompAdapter(),
        )

        self.assertEqual(result.status, "degraded")
        self.assertEqual(result.error.code, "INSUFFICIENT_SOLD_REFERENCES")
        self.assertIsNone(result.valuation)
        self.assertEqual(
            [timing.stage for timing in result.timings],
            [
                "recognize_item",
                "normalize_identity",
                "build_pricing_query_plan",
                "retrieve_comps",
                "verify_evidence_relevance",
                "calculate_valuation",
            ],
        )
        self.assertEqual(result.timings[-1].status, "error")

    def test_graph_returns_active_proxy_when_sold_is_unavailable(self) -> None:
        class ActiveOnlyCompAdapter:
            adapter_id = "active-only-comp"

            def retrieve(self, query: CompQuery):
                return [
                    PriceEvidence(
                        evidence_kind="active_listing_proxy",
                        price_basis="active_asking",
                        amount=Money(amount=amount, currency="USD"),
                        source="active_provider_fixture",
                        provider_item_ref=reference,
                        retrieved_at="2026-07-03T00:00:00Z",
                        identity_match=0.95,
                        provider_operation="active-search",
                        provider_endpoint="/active/listings",
                        marketplace="ebay.com",
                        source_title=query.candidate.display_name,
                    )
                    for reference, amount in [
                        ("active-one", "50.00"),
                        ("active-two", "60.00"),
                        ("active-three", "70.00"),
                    ]
                ]

        request = ScanRequest.model_validate_json(metadata())
        result = run_fixture_scan(
            request,
            demo_bytes("demo-confirmed.fixture"),
            comps=ActiveOnlyCompAdapter(),
        )

        self.assertEqual(result.status, "complete")
        self.assertIsNone(result.error)
        self.assertEqual(result.valuation.evidence_kind, "active_listing_proxy")
        self.assertEqual(result.valuation.primary_basis, "active_asking")
        self.assertTrue(result.valuation.not_sold_history)
        self.assertEqual(result.valuation.primary_interval.center.amount, "60.00")
        self.assertEqual(result.valuation.max_bid.amount, "17.13")
        self.assertIn("active listing asking prices", result.warnings[-1])
        self.assertEqual(
            [timing.stage for timing in result.timings],
            [
                "recognize_item",
                "normalize_identity",
                "build_pricing_query_plan",
                "retrieve_comps",
                "verify_evidence_relevance",
                "calculate_valuation",
            ],
        )

    def test_graph_degrades_on_provider_failure_without_valuation(self) -> None:
        class TimeoutCompAdapter:
            adapter_id = "timeout-comp"

            def retrieve(self, _: CompQuery):
                raise ApifyAdapterError("COMP_TIMEOUT", "provider detail")

        request = ScanRequest.model_validate_json(metadata())
        result = run_fixture_scan(
            request,
            demo_bytes("demo-confirmed.fixture"),
            comps=TimeoutCompAdapter(),
        )

        self.assertEqual(result.status, "degraded")
        self.assertEqual(result.error.code, "COMP_TIMEOUT")
        self.assertNotIn("provider detail", result.error.message)
        self.assertIsNone(result.valuation)
        self.assertEqual(
            [timing.stage for timing in result.timings],
            ["recognize_item", "normalize_identity", "build_pricing_query_plan", "retrieve_comps"],
        )
        self.assertEqual(result.timings[-1].status, "error")

    def test_graph_returns_rejected_evidence_decisions_without_valuation_input(self) -> None:
        class MixedEvidenceCompAdapter:
            adapter_id = "mixed-evidence-comp"

            def retrieve(self, query: CompQuery):
                del query
                return [
                    PriceEvidence(
                        evidence_kind="sold_transaction",
                        price_basis="sold_item_price",
                        amount=Money(amount=amount, currency="USD"),
                        source="test_sold_provider",
                        provider_item_ref=reference,
                        retrieved_at="2026-07-04T00:00:00Z",
                        sold_at="2026-07-03T00:00:00Z",
                        identity_match=0.95,
                        provider_operation="sold-search",
                        provider_endpoint="/sold",
                        marketplace="ebay.com",
                        source_title="Synthetic Demo Carded Car",
                    )
                    for reference, amount in [
                        ("sold-one", "35.00"),
                        ("sold-two", "40.00"),
                        ("sold-three", "45.00"),
                    ]
                ] + [
                    PriceEvidence(
                        evidence_kind="sold_transaction",
                        price_basis="sold_item_price",
                        amount=Money(amount="999.00", currency="USD"),
                        source="test_sold_provider",
                        provider_item_ref="sold-lot",
                        retrieved_at="2026-07-04T00:00:00Z",
                        sold_at="2026-07-03T00:00:00Z",
                        identity_match=0.95,
                        provider_operation="sold-search",
                        provider_endpoint="/sold",
                        marketplace="ebay.com",
                        source_title="Synthetic Demo Carded Car Lot of 5",
                    )
                ]

        request = ScanRequest.model_validate_json(metadata())
        result = run_fixture_scan(
            request,
            demo_bytes("demo-confirmed.fixture"),
            comps=MixedEvidenceCompAdapter(),
        )

        self.assertEqual(result.status, "complete")
        self.assertEqual(len(result.evidence), 3)
        self.assertTrue(result.evidence_decisions)
        rejected = [
            decision
            for decision in result.evidence_decisions
            if decision.evidence_id == "sold-lot"
        ][0]
        self.assertFalse(rejected.accepted)
        self.assertIn("marketplace_listing_form_ineligible", rejected.rejection_reasons)
        self.assertEqual(rejected.source_title, "Synthetic Demo Carded Car Lot of 5")

    def test_graph_stops_before_comps_on_recognition_timeout(self) -> None:
        class TimeoutRecognitionAdapter:
            adapter_id = "timeout-recognition"
            recognition_mode = "live"

            def recognize(self, frame: bytes):
                raise RecognitionProviderError("RECOGNITION_TIMEOUT")

        class RecordingCompAdapter:
            adapter_id = "must-not-run"

            def __init__(self) -> None:
                self.calls = 0

            def retrieve(self, query: CompQuery):
                self.calls += 1
                return []

        comps = RecordingCompAdapter()
        request = ScanRequest.model_validate_json(metadata(execution_mode="live"))

        result = run_fixture_scan(
            request,
            b"\xff\xd8\xff\xe0frame",
            recognition=TimeoutRecognitionAdapter(),
            comps=comps,
        )

        self.assertEqual(result.status, "degraded")
        self.assertEqual(result.error.code, "RECOGNITION_TIMEOUT")
        self.assertEqual(result.recognition_mode, "live")
        self.assertEqual(result.execution_mode, "live")
        self.assertEqual(comps.calls, 0)
        self.assertEqual([timing.stage for timing in result.timings], ["recognize_item"])


if __name__ == "__main__":
    unittest.main()
