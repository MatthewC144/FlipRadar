from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

from flipradar_contracts import (
    Candidate,
    CandidateVerificationResult,
    PriceEvidence,
    ScanRequest,
    ScanResult,
)

from .comp import CompProviderPort, CompQuery
from .bootstrap.providers import (
    build_provider_runtime,
    candidate_verifier_with_selection_from_environment,
    evidence_verifier_with_selection_from_environment,
    identity_normalizer_with_selection_from_environment,
)
from .bootstrap.settings import AgentSettings, load_agent_settings
from .evidence_relevance import DeterministicEvidenceRelevanceVerifier
from .evidence_relevance import EvidenceRelevanceResult, EvidenceRelevanceVerifierPort
from .graph import run_scan
from .identity import DeterministicIdentityNormalizer
from .identity import IdentityNormalizationResult, IdentityNormalizerPort
from .recognition import RecognitionMode, RecognitionPort, RecognitionResult
from .scan_dataset_collection import (
    build_scan_case_draft,
    register_case_in_manifest,
    variant_snapshot_from_scan,
)
from .valuation import ValuationPolicy
from .verification import (
    CandidateVerificationPort,
    CandidateVerificationRoutingConfig,
    DeterministicCandidateVerifier,
)


LAYERED_VARIANT_MODES = (
    "deterministic",
    "identity_ai",
    "identity_conditional_evidence_ai",
    "full_multimodal_verifier",
)


@dataclass(frozen=True)
class LayeredScanCollectionPorts:
    recognition: RecognitionPort
    active_comps: CompProviderPort
    valuation: ValuationPolicy
    deterministic_identity: IdentityNormalizerPort
    identity_ai: IdentityNormalizerPort
    deterministic_evidence: EvidenceRelevanceVerifierPort
    conditional_evidence_ai: EvidenceRelevanceVerifierPort
    multimodal_verifier: CandidateVerificationPort
    deterministic_verifier: CandidateVerificationPort = DeterministicCandidateVerifier()


@dataclass(frozen=True)
class LayeredScanCollectionResult:
    case_path: Path
    frame_path: Path
    case_id: str
    variant_results: dict[str, ScanResult]


class _CacheablePort(Protocol):
    adapter_id: str


def collect_layered_scan_case_draft(
    *,
    dataset_root: Path,
    case_id: str,
    request: ScanRequest,
    frame_bytes: bytes,
    ports: LayeredScanCollectionPorts,
    frame_content_type: str = "image/jpeg",
    recognition_result: RecognitionResult | None = None,
) -> LayeredScanCollectionResult:
    """Run active-only layered variants and write one pending dataset case.

    The runner captures recognition once and uses memoizing wrappers for provider
    calls that could otherwise repeat across variants. This keeps layered output
    comparable without turning every variant into a totally separate paid scan.
    """

    recognition_result = recognition_result or ports.recognition.recognize(frame_bytes)
    fixed_recognition = FixedRecognitionAdapter(
        result=recognition_result,
        recognition_mode=ports.recognition.recognition_mode,
        adapter_id=f"{ports.recognition.adapter_id}:fixed-for-layered-collection",
    )
    active_comps = ActiveOnlyMemoizingCompProvider(ports.active_comps)
    identity_ai = MemoizingIdentityNormalizer(ports.identity_ai)
    conditional_evidence_ai = MemoizingEvidenceVerifier(ports.conditional_evidence_ai)
    multimodal_verifier = MemoizingCandidateVerifier(ports.multimodal_verifier)
    deterministic_verifier = MemoizingCandidateVerifier(ports.deterministic_verifier)

    variant_results: dict[str, ScanResult] = {}
    variant_results["deterministic"] = _run_variant(
        request=request,
        frame_bytes=frame_bytes,
        recognition=fixed_recognition,
        comps=active_comps,
        valuation=ports.valuation,
        identity_normalizer=ports.deterministic_identity,
        evidence_verifier=ports.deterministic_evidence,
        verifier=deterministic_verifier,
        verification_routing=CandidateVerificationRoutingConfig(
            direct_confirm_threshold=0.0,
        ),
    )
    variant_results["identity_ai"] = _run_variant(
        request=request,
        frame_bytes=frame_bytes,
        recognition=fixed_recognition,
        comps=active_comps,
        valuation=ports.valuation,
        identity_normalizer=identity_ai,
        evidence_verifier=ports.deterministic_evidence,
        verifier=deterministic_verifier,
        verification_routing=CandidateVerificationRoutingConfig(
            direct_confirm_threshold=0.0,
        ),
    )
    variant_results["identity_conditional_evidence_ai"] = _run_variant(
        request=request,
        frame_bytes=frame_bytes,
        recognition=fixed_recognition,
        comps=active_comps,
        valuation=ports.valuation,
        identity_normalizer=identity_ai,
        evidence_verifier=conditional_evidence_ai,
        verifier=deterministic_verifier,
        verification_routing=CandidateVerificationRoutingConfig(
            direct_confirm_threshold=0.0,
        ),
    )
    variant_results["full_multimodal_verifier"] = _run_variant(
        request=request,
        frame_bytes=frame_bytes,
        recognition=fixed_recognition,
        comps=active_comps,
        valuation=ports.valuation,
        identity_normalizer=identity_ai,
        evidence_verifier=conditional_evidence_ai,
        verifier=multimodal_verifier,
        verification_routing=CandidateVerificationRoutingConfig(
            direct_confirm_threshold=1.01,
        ),
    )

    return _write_layered_case(
        dataset_root=dataset_root,
        case_id=case_id,
        frame_bytes=frame_bytes,
        frame_content_type=frame_content_type,
        variant_results=variant_results,
    )


def layered_ports_from_environment(
    settings: AgentSettings | None = None,
) -> LayeredScanCollectionPorts:
    settings = settings or load_agent_settings()
    if not settings.active_price_provider:
        raise RuntimeError(
            "Active-only dataset collection requires FLIPRADAR_ACTIVE_PRICE_PROVIDER."
        )
    base_runtime = build_provider_runtime(
        settings=replace(
            settings,
            sold_price_provider="",
            identity_provider="deterministic",
            evidence_verifier_provider="deterministic",
            verifier_provider="deterministic",
        ),
        job_store=None,
    )
    identity_ai, _ = identity_normalizer_with_selection_from_environment(
        replace(settings, identity_provider="openai"),
    )
    conditional_evidence_ai, _ = evidence_verifier_with_selection_from_environment(
        replace(settings, evidence_verifier_provider="conditional_openai"),
    )
    multimodal_verifier, _ = candidate_verifier_with_selection_from_environment(
        replace(settings, verifier_provider="openai"),
    )
    return LayeredScanCollectionPorts(
        recognition=base_runtime.recognition,
        active_comps=base_runtime.comps,
        valuation=base_runtime.valuation_policy,
        deterministic_identity=DeterministicIdentityNormalizer(),
        identity_ai=identity_ai,
        deterministic_evidence=DeterministicEvidenceRelevanceVerifier(),
        conditional_evidence_ai=conditional_evidence_ai,
        multimodal_verifier=multimodal_verifier,
        deterministic_verifier=DeterministicCandidateVerifier(),
    )


class FixedRecognitionAdapter:
    def __init__(
        self,
        *,
        result: RecognitionResult,
        recognition_mode: RecognitionMode,
        adapter_id: str,
    ) -> None:
        self._result = result
        self.recognition_mode = recognition_mode
        self.adapter_id = adapter_id

    def recognize(self, frame: bytes) -> RecognitionResult:
        del frame
        return self._result


class ActiveOnlyMemoizingCompProvider:
    def __init__(self, delegate: CompProviderPort) -> None:
        self.delegate = delegate
        self.adapter_id = f"active-only-memoized({delegate.adapter_id})"
        self._cache: dict[str, list[PriceEvidence]] = {}

    def retrieve(self, query: CompQuery) -> list[PriceEvidence]:
        key = _comp_key(query)
        if key not in self._cache:
            evidence = [
                item
                for item in self.delegate.retrieve(query)
                if item.evidence_kind == "active_listing_proxy"
            ]
            self._cache[key] = evidence
        return list(self._cache[key])


class MemoizingIdentityNormalizer:
    def __init__(self, delegate: IdentityNormalizerPort) -> None:
        self.delegate = delegate
        self.adapter_id = delegate.adapter_id
        self._cache: dict[str, IdentityNormalizationResult] = {}

    def normalize(self, candidate_name: str) -> IdentityNormalizationResult:
        if candidate_name not in self._cache:
            self._cache[candidate_name] = self.delegate.normalize(candidate_name)
        return self._cache[candidate_name]


class MemoizingEvidenceVerifier:
    def __init__(self, delegate: EvidenceRelevanceVerifierPort) -> None:
        self.delegate = delegate
        self.adapter_id = delegate.adapter_id
        self._cache: dict[str, EvidenceRelevanceResult] = {}

    def verify(
        self,
        *,
        normalized_identity: str | None,
        evidence: list[PriceEvidence],
    ) -> EvidenceRelevanceResult:
        key = _evidence_key(normalized_identity=normalized_identity, evidence=evidence)
        if key not in self._cache:
            self._cache[key] = self.delegate.verify(
                normalized_identity=normalized_identity,
                evidence=evidence,
            )
        return self._cache[key]


class MemoizingCandidateVerifier:
    def __init__(self, delegate: CandidateVerificationPort) -> None:
        self.delegate = delegate
        self.adapter_id = delegate.adapter_id
        self._cache: dict[str, CandidateVerificationResult] = {}

    def verify(
        self,
        *,
        frame: bytes,
        candidates: list[Candidate],
    ) -> CandidateVerificationResult:
        key = _candidate_verification_key(frame=frame, candidates=candidates)
        if key not in self._cache:
            self._cache[key] = self.delegate.verify(frame=frame, candidates=candidates)
        return self._cache[key]


def _run_variant(
    *,
    request: ScanRequest,
    frame_bytes: bytes,
    recognition: RecognitionPort,
    comps: CompProviderPort,
    valuation: ValuationPolicy,
    identity_normalizer: IdentityNormalizerPort,
    evidence_verifier: EvidenceRelevanceVerifierPort,
    verifier: CandidateVerificationPort,
    verification_routing: CandidateVerificationRoutingConfig,
) -> ScanResult:
    return run_scan(
        request,
        frame_bytes,
        recognition=recognition,
        verifier=verifier,
        verification_routing=verification_routing,
        comps=comps,
        valuation=valuation,
        identity_normalizer=identity_normalizer,
        evidence_verifier=evidence_verifier,
    )


def _write_layered_case(
    *,
    dataset_root: Path,
    case_id: str,
    frame_bytes: bytes,
    frame_content_type: str,
    variant_results: dict[str, ScanResult],
) -> LayeredScanCollectionResult:
    cases_dir = dataset_root / "cases"
    cases_dir.mkdir(parents=True, exist_ok=True)
    frame_path = cases_dir / f"{case_id}-frame{_frame_suffix(frame_content_type)}"
    frame_path.write_bytes(frame_bytes)
    base_scan = variant_results["deterministic"]
    case = build_scan_case_draft(
        case_id=case_id,
        scan=base_scan,
        frame_bytes=frame_bytes,
        frame_path=frame_path.relative_to(dataset_root),
        frame_content_type=frame_content_type,
        variant_mode="deterministic",
        source="sanitized-live-scan",
    )
    case["variant_snapshots"] = [
        variant_snapshot_from_scan(
            scan=variant_results[mode],
            mode=mode,  # type: ignore[arg-type]
        )
        for mode in LAYERED_VARIANT_MODES
    ]
    case_path = cases_dir / f"{case_id}.json"
    case_path.write_text(json.dumps(case, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    register_case_in_manifest(
        dataset_root=dataset_root,
        case_id=case_id,
        case_path=case_path,
    )
    return LayeredScanCollectionResult(
        case_path=case_path,
        frame_path=frame_path,
        case_id=case_id,
        variant_results=variant_results,
    )


def _comp_key(query: CompQuery) -> str:
    return json.dumps(
        {
            "frame_sha256": hashlib.sha256(query.frame).hexdigest(),
            "candidate_id": query.candidate.item_id,
            "display_name": query.candidate.display_name,
        },
        sort_keys=True,
    )


def _evidence_key(
    *,
    normalized_identity: str | None,
    evidence: list[PriceEvidence],
) -> str:
    return json.dumps(
        {
            "normalized_identity": normalized_identity,
            "evidence": [
                {
                    "ref": item.provider_item_ref,
                    "title": item.source_title,
                    "amount": item.amount.amount,
                    "kind": item.evidence_kind,
                }
                for item in evidence
            ],
        },
        sort_keys=True,
    )


def _candidate_verification_key(
    *,
    frame: bytes,
    candidates: list[Candidate],
) -> str:
    return json.dumps(
        {
            "frame_sha256": hashlib.sha256(frame).hexdigest(),
            "candidates": [
                {
                    "id": candidate.item_id,
                    "name": candidate.display_name,
                    "confidence": candidate.confidence,
                }
                for candidate in candidates
            ],
        },
        sort_keys=True,
    )


def _frame_suffix(content_type: str) -> str:
    if content_type == "image/webp":
        return ".webp"
    if content_type == "image/png":
        return ".png"
    if content_type == "image/jpeg":
        return ".jpg"
    raise ValueError("unsupported frame_content_type")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Collect one active-only layered live-scan dataset draft."
    )
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--case-id", required=True)
    parser.add_argument("--frame", type=Path, required=True)
    parser.add_argument("--frame-content-type", default="image/jpeg")
    parser.add_argument("--scan-id", default="")
    arguments = parser.parse_args()
    settings = load_agent_settings()
    request = ScanRequest(
        scan_id=arguments.scan_id or f"dataset-{arguments.case_id}",
        mode="manual",
        contemplated_bid=None,
        captured_at=datetime.now(UTC).isoformat(),
        execution_mode=(
            "live"
            if settings.recognition_provider not in {"", "demo", "fixture"}
            else "fixture"
        ),
    )
    result = collect_layered_scan_case_draft(
        dataset_root=arguments.dataset_root,
        case_id=arguments.case_id,
        request=request,
        frame_bytes=arguments.frame.read_bytes(),
        frame_content_type=arguments.frame_content_type,
        ports=layered_ports_from_environment(settings),
    )
    print(
        json.dumps(
            {
                "case_id": result.case_id,
                "case_path": str(result.case_path),
                "frame_path": str(result.frame_path),
                "variant_modes": list(result.variant_results),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
