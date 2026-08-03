from __future__ import annotations

from typing import Any

from flipradar_contracts import ScanRequest, ScanResult

from .comp import CompProviderPort
from .evidence_relevance import (
    DeterministicEvidenceRelevanceVerifier,
    EvidenceRelevanceVerifierPort,
)
from .fixtures import FixtureCompAdapter
from .graph import ProgressSink, build_scan_graph, run_scan
from .identity import DeterministicIdentityNormalizer, IdentityNormalizerPort
from .recognition import DeterministicDemoRecognitionAdapter, RecognitionPort
from .valuation import SoldFirstValuationPolicy, ValuationPolicy
from .verification import (
    CandidateVerificationPort,
    CandidateVerificationRoutingConfig,
    DeterministicCandidateVerifier,
)


def build_fixture_graph(
    recognition: RecognitionPort | None = None,
    verifier: CandidateVerificationPort | None = None,
    verification_routing: CandidateVerificationRoutingConfig | None = None,
    comps: CompProviderPort | None = None,
    valuation: ValuationPolicy | None = None,
    identity_normalizer: IdentityNormalizerPort | None = None,
    evidence_verifier: EvidenceRelevanceVerifierPort | None = None,
    progress_sink: ProgressSink | None = None,
    provider_selection: dict[str, str | None] | None = None,
) -> Any:
    recognition = recognition or DeterministicDemoRecognitionAdapter()
    verifier = verifier or DeterministicCandidateVerifier()
    comps = comps or FixtureCompAdapter()
    valuation = valuation or SoldFirstValuationPolicy()
    identity_normalizer = identity_normalizer or DeterministicIdentityNormalizer()
    evidence_verifier = evidence_verifier or DeterministicEvidenceRelevanceVerifier()
    return build_scan_graph(
        recognition=recognition,
        verifier=verifier,
        verification_routing=verification_routing,
        comps=comps,
        valuation=valuation,
        identity_normalizer=identity_normalizer,
        evidence_verifier=evidence_verifier,
        progress_sink=progress_sink,
        provider_selection=provider_selection,
    )


def run_fixture_scan(
    request: ScanRequest,
    frame: bytes,
    recognition: RecognitionPort | None = None,
    verifier: CandidateVerificationPort | None = None,
    verification_routing: CandidateVerificationRoutingConfig | None = None,
    comps: CompProviderPort | None = None,
    valuation: ValuationPolicy | None = None,
    progress_sink: ProgressSink | None = None,
    provider_selection: dict[str, str | None] | None = None,
    identity_normalizer: IdentityNormalizerPort | None = None,
    evidence_verifier: EvidenceRelevanceVerifierPort | None = None,
) -> ScanResult:
    recognition = recognition or DeterministicDemoRecognitionAdapter()
    verifier = verifier or DeterministicCandidateVerifier()
    comps = comps or FixtureCompAdapter()
    valuation = valuation or SoldFirstValuationPolicy()
    identity_normalizer = identity_normalizer or DeterministicIdentityNormalizer()
    evidence_verifier = evidence_verifier or DeterministicEvidenceRelevanceVerifier()
    return run_scan(
        request,
        frame,
        recognition=recognition,
        verifier=verifier,
        verification_routing=verification_routing,
        comps=comps,
        valuation=valuation,
        identity_normalizer=identity_normalizer,
        evidence_verifier=evidence_verifier,
        progress_sink=progress_sink,
        provider_selection=provider_selection,
    )
