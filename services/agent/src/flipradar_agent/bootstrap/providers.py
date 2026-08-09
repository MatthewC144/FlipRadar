from __future__ import annotations

from dataclasses import dataclass

from ..ai_observability import (
    AICostCalculator,
    AIInvocationTraceStore,
    ModelPricingStore,
    VerificationRoutingDecisionStore,
)
from ..apify import (
    ApifyAutomationLabSoldListingsAdapter,
    ApifyCredentials,
    ApifyMemo23SoldListingsAdapter,
    ApifyRunClient,
    ApifySoldListingsAdapter,
    ApifySoldListingsAsyncProvider,
    ShadowCompareSoldProvider,
)
from ..cache import (
    CachedCompProvider,
    CachedRecognitionAdapter,
    CompCache,
    RecognitionCache,
    comp_cache_policy_from_environment,
    infer_comp_evidence_kind,
    recognition_cache_ttl_from_environment,
)
from ..comp import CompDebugLog, CompProviderPort
from ..evidence_relevance import (
    ConditionalEvidenceRelevanceVerifier,
    DeterministicEvidenceRelevanceVerifier,
    EvidenceRelevanceVerifierPort,
    OpenAIEvidenceRelevanceVerifier,
)
from ..fixtures import FixtureCompAdapter
from ..identity import (
    DeterministicIdentityNormalizer,
    IdentityNormalizerPort,
    OpenAIIdentityNormalizer,
)
from ..jobs import ScanJobStore
from ..provider_runs import ProviderRunStore
from ..recognition import (
    DeterministicDemoRecognitionAdapter,
    InMemoryFrameStaging,
    PicImageSearchBingAdapter,
    PicImageSearchGoogleImageAdapter,
    PicImageSearchGoogleLensAdapter,
    RecognitionPort,
    SerpApiDebugLog,
    SerpApiGoogleLensAdapter,
    SerperGoogleLensAdapter,
)
from ..shopping import (
    EbayHtmlActiveListingsAdapter,
    SerpApiGoogleShoppingLightAdapter,
    SerpApiShoppingCredentials,
    SerperGoogleShoppingAdapter,
    SerperShoppingCredentials,
)
from ..valuation import SoldFirstValuationPolicy, ValuationPolicy
from ..verification import (
    CandidateVerificationPort,
    CandidateVerificationRoutingConfig,
    DisabledCandidateVerifier,
    DeterministicCandidateVerifier,
    OpenAICandidateVerifier,
)
from .settings import AgentSettings, load_agent_settings


@dataclass(frozen=True)
class ProviderRuntime:
    recognition: RecognitionPort
    comps: CompProviderPort
    late_sold_provider: CompProviderPort | None
    valuation_policy: ValuationPolicy
    verifier: CandidateVerificationPort
    identity_normalizer: IdentityNormalizerPort
    evidence_verifier: EvidenceRelevanceVerifierPort
    verification_routing: CandidateVerificationRoutingConfig
    provider_selection: dict[str, str | None]
    active_price_provider_id: str
    staging: InMemoryFrameStaging | None


@dataclass(frozen=True)
class _AIObservabilityRuntime:
    trace_store: AIInvocationTraceStore | None
    routing_store: VerificationRoutingDecisionStore | None
    pricing_store: ModelPricingStore | None
    cost_calculator: AICostCalculator | None


def build_provider_runtime(
    *,
    settings: AgentSettings,
    job_store: ScanJobStore | None,
    recognition_adapter: RecognitionPort | None = None,
    comp_adapter: CompProviderPort | None = None,
    verifier_adapter: CandidateVerificationPort | None = None,
    identity_normalizer_adapter: IdentityNormalizerPort | None = None,
    evidence_verifier_adapter: EvidenceRelevanceVerifierPort | None = None,
) -> ProviderRuntime:
    ai_observability = _ai_observability_runtime(job_store)
    verifier, verifier_selection = _selected_candidate_verifier(
        settings=settings,
        injected=verifier_adapter,
        ai_observability=ai_observability,
    )
    identity_normalizer, identity_selection = _selected_identity_normalizer(
        settings=settings,
        injected=identity_normalizer_adapter,
        ai_observability=ai_observability,
    )
    evidence_verifier, evidence_verifier_selection = _selected_evidence_verifier(
        settings=settings,
        injected=evidence_verifier_adapter,
        ai_observability=ai_observability,
    )
    recognition, staging = _selected_recognition(
        settings=settings,
        job_store=job_store,
        injected=recognition_adapter,
    )
    comps, late_sold_provider, active_price_provider_id = _selected_comp_provider(
        settings=settings,
        recognition=recognition,
        job_store=job_store,
        injected=comp_adapter,
    )
    provider_selection = _provider_selection(
        settings=settings,
        recognition=recognition,
        comps=comps,
        verifier_selection=verifier_selection,
        identity_selection=identity_selection,
        evidence_verifier_selection=evidence_verifier_selection,
        recognition_injected=recognition_adapter is not None,
        comp_injected=comp_adapter is not None,
    )
    return ProviderRuntime(
        recognition=recognition,
        comps=comps,
        late_sold_provider=late_sold_provider,
        valuation_policy=SoldFirstValuationPolicy(),
        verifier=verifier,
        identity_normalizer=identity_normalizer,
        evidence_verifier=evidence_verifier,
        verification_routing=candidate_verification_routing_from_environment(settings),
        provider_selection=provider_selection,
        active_price_provider_id=active_price_provider_id,
        staging=staging,
    )


def _selected_candidate_verifier(
    *,
    settings: AgentSettings,
    injected: CandidateVerificationPort | None,
    ai_observability: _AIObservabilityRuntime | None = None,
) -> tuple[CandidateVerificationPort, dict[str, str | None]]:
    if injected is None:
        return candidate_verifier_with_selection_from_environment(
            settings,
            trace_store=(
                ai_observability.trace_store if ai_observability is not None else None
            ),
            pricing_store=(
                ai_observability.pricing_store if ai_observability is not None else None
            ),
            cost_calculator=(
                ai_observability.cost_calculator
                if ai_observability is not None
                else None
            ),
        )
    return injected, {
        "requested_verifier_provider": "injected",
        "effective_verifier_provider": injected.adapter_id,
        "verifier_fallback_reason": None,
    }


def _selected_identity_normalizer(
    *,
    settings: AgentSettings,
    injected: IdentityNormalizerPort | None,
    ai_observability: _AIObservabilityRuntime | None = None,
) -> tuple[IdentityNormalizerPort, dict[str, str | None]]:
    if injected is None:
        return identity_normalizer_with_selection_from_environment(
            settings,
            trace_store=(
                ai_observability.trace_store if ai_observability is not None else None
            ),
            pricing_store=(
                ai_observability.pricing_store if ai_observability is not None else None
            ),
            cost_calculator=(
                ai_observability.cost_calculator
                if ai_observability is not None
                else None
            ),
        )
    return injected, {
        "requested_identity_provider": "injected",
        "effective_identity_provider": injected.adapter_id,
        "identity_provider_fallback_reason": None,
    }


def _selected_evidence_verifier(
    *,
    settings: AgentSettings,
    injected: EvidenceRelevanceVerifierPort | None,
    ai_observability: _AIObservabilityRuntime | None = None,
) -> tuple[EvidenceRelevanceVerifierPort, dict[str, str | None]]:
    if injected is None:
        return evidence_verifier_with_selection_from_environment(
            settings,
            trace_store=(
                ai_observability.trace_store if ai_observability is not None else None
            ),
            routing_store=(
                ai_observability.routing_store
                if ai_observability is not None
                else None
            ),
            pricing_store=(
                ai_observability.pricing_store if ai_observability is not None else None
            ),
            cost_calculator=(
                ai_observability.cost_calculator
                if ai_observability is not None
                else None
            ),
        )
    return injected, {
        "requested_evidence_verifier_provider": "injected",
        "effective_evidence_verifier_provider": injected.adapter_id,
        "evidence_verifier_fallback_reason": None,
    }


def _selected_recognition(
    *,
    settings: AgentSettings,
    job_store: ScanJobStore | None,
    injected: RecognitionPort | None,
) -> tuple[RecognitionPort, InMemoryFrameStaging | None]:
    staging = None
    if injected is not None:
        recognition = injected
    elif settings.recognition_provider == "picimagesearch":
        recognition = PicImageSearchGoogleLensAdapter()
    elif settings.recognition_provider == "picimagesearch-google":
        recognition = PicImageSearchGoogleImageAdapter()
    elif settings.recognition_provider == "picimagesearch-bing":
        recognition = PicImageSearchBingAdapter()
    elif settings.recognition_provider == "serpapi-google-lens":
        debug_log = SerpApiDebugLog.from_environment()
        staging = InMemoryFrameStaging(
            public_base_url=settings.frame_staging_public_base_url,
            debug_log=debug_log,
        )
        recognition = SerpApiGoogleLensAdapter.from_environment(
            staging=staging,
            debug_log=debug_log,
        )
    elif settings.recognition_provider == "serper-lens":
        debug_log = SerpApiDebugLog.from_environment()
        staging = InMemoryFrameStaging(
            public_base_url=settings.frame_staging_public_base_url,
            debug_log=debug_log,
        )
        recognition = SerperGoogleLensAdapter.from_environment(
            staging=staging,
            debug_log=debug_log,
        )
    elif settings.recognition_provider in {"", "demo"}:
        recognition = DeterministicDemoRecognitionAdapter()
    else:
        raise RuntimeError("Unsupported FLIPRADAR_RECOGNITION_PROVIDER value.")
    if job_store is not None:
        recognition = CachedRecognitionAdapter(
            recognition,
            RecognitionCache(job_store.storage),
            ttl_seconds=recognition_cache_ttl_from_environment(),
        )
    return recognition, staging


def _selected_comp_provider(
    *,
    settings: AgentSettings,
    recognition: RecognitionPort,
    job_store: ScanJobStore | None,
    injected: CompProviderPort | None,
) -> tuple[CompProviderPort, CompProviderPort | None, str]:
    active_price_provider_id = "none"
    late_sold_provider: CompProviderPort | None = None
    comp_debug_log = CompDebugLog.from_environment()
    if injected is not None:
        comps = injected
        active_price_provider_id = "injected"
    elif recognition.recognition_mode == "live":
        active_price_provider = settings.active_price_provider
        sold_provider = (
            None
            if _sold_provider_disabled(settings)
            else _sold_provider(
                timeout_seconds=apify_sold_timeout_seconds(
                    settings,
                    default=45.0 if active_price_provider else 8.0,
                ),
                debug_log=comp_debug_log,
                run_store=(
                    ProviderRunStore(job_store.storage)
                    if job_store is not None
                    else None
                ),
                settings=settings,
            )
        )
        if active_price_provider == "serpapi-google-shopping-light":
            active_provider = SerpApiGoogleShoppingLightAdapter(
                SerpApiShoppingCredentials.from_environment(),
                debug_log=comp_debug_log,
            )
            comps = active_provider
            late_sold_provider = sold_provider
            active_price_provider_id = active_provider.adapter_id
        elif active_price_provider == "serper-shopping":
            active_provider = SerperGoogleShoppingAdapter(
                SerperShoppingCredentials.from_environment(),
                debug_log=comp_debug_log,
            )
            comps = active_provider
            late_sold_provider = sold_provider
            active_price_provider_id = active_provider.adapter_id
        elif active_price_provider == "ebay-html-active":
            active_provider = EbayHtmlActiveListingsAdapter(
                debug_log=comp_debug_log,
            )
            comps = active_provider
            late_sold_provider = sold_provider
            active_price_provider_id = active_provider.adapter_id
        elif active_price_provider in {None, ""}:
            if sold_provider is None:
                raise RuntimeError(
                    "At least one price provider must be enabled for live recognition."
                )
            comps = sold_provider
        else:
            raise RuntimeError("Unsupported FLIPRADAR_ACTIVE_PRICE_PROVIDER value.")
    else:
        comps = FixtureCompAdapter()
    if job_store is not None:
        comp_cache = CompCache(job_store.storage)
        comps = _cached_comp_provider(comps, comp_cache)
        if late_sold_provider is not None:
            late_sold_provider = _cached_comp_provider(late_sold_provider, comp_cache)
    return comps, late_sold_provider, active_price_provider_id


def candidate_verification_routing_from_environment(
    settings: AgentSettings | None = None,
) -> CandidateVerificationRoutingConfig:
    settings = settings or load_agent_settings()
    if not settings.multimodal_verifier_enabled:
        return CandidateVerificationRoutingConfig(
            direct_confirm_threshold=0.0,
        )
    return CandidateVerificationRoutingConfig(
        direct_confirm_threshold=settings.verifier_direct_confirm_threshold
    )


def candidate_verifier_from_environment() -> CandidateVerificationPort:
    verifier, _ = candidate_verifier_with_selection_from_environment()
    return verifier


def candidate_verifier_with_selection_from_environment(
    settings: AgentSettings | None = None,
    *,
    trace_store: AIInvocationTraceStore | None = None,
    pricing_store: ModelPricingStore | None = None,
    cost_calculator: AICostCalculator | None = None,
) -> tuple[CandidateVerificationPort, dict[str, str | None]]:
    settings = settings or load_agent_settings()
    provider = settings.verifier_provider
    requested = provider or "deterministic"
    if provider in {"disabled", "off"}:
        verifier = DisabledCandidateVerifier()
        return verifier, {
            "requested_verifier_provider": requested,
            "effective_verifier_provider": verifier.adapter_id,
            "verifier_fallback_reason": None,
        }
    if provider in {"", "deterministic", "none"}:
        verifier = DeterministicCandidateVerifier()
        return verifier, {
            "requested_verifier_provider": requested,
            "effective_verifier_provider": verifier.adapter_id,
            "verifier_fallback_reason": None,
        }
    if provider == "openai":
        if not settings.openai_api_key:
            verifier = DeterministicCandidateVerifier()
            return verifier, {
                "requested_verifier_provider": requested,
                "effective_verifier_provider": verifier.adapter_id,
                "verifier_fallback_reason": "OPENAI_API_KEY is not configured; deterministic verifier was used.",
            }
        verifier = OpenAICandidateVerifier(
            api_key=settings.openai_api_key,
            model=settings.openai_verifier_model or "gpt-5.6",
            timeout_seconds=settings.openai_verifier_timeout_seconds,
            trace_store=trace_store,
            pricing_store=pricing_store,
            cost_calculator=cost_calculator,
        )
        return verifier, {
            "requested_verifier_provider": requested,
            "effective_verifier_provider": verifier.adapter_id,
            "verifier_fallback_reason": None,
        }
    verifier = DeterministicCandidateVerifier()
    return verifier, {
        "requested_verifier_provider": requested,
        "effective_verifier_provider": verifier.adapter_id,
        "verifier_fallback_reason": f"Unsupported verifier provider '{requested}'; deterministic verifier was used.",
    }


def identity_normalizer_with_selection_from_environment(
    settings: AgentSettings | None = None,
    *,
    trace_store: AIInvocationTraceStore | None = None,
    pricing_store: ModelPricingStore | None = None,
    cost_calculator: AICostCalculator | None = None,
) -> tuple[IdentityNormalizerPort, dict[str, str | None]]:
    settings = settings or load_agent_settings()
    provider = settings.identity_provider
    requested = provider or "deterministic"
    if provider in {"", "deterministic", "none"}:
        normalizer = DeterministicIdentityNormalizer()
        return normalizer, {
            "requested_identity_provider": requested,
            "effective_identity_provider": normalizer.adapter_id,
            "identity_provider_fallback_reason": None,
        }
    if provider in {"openai", "identity_ai", "identity-ai"}:
        if not settings.openai_api_key:
            normalizer = DeterministicIdentityNormalizer()
            return normalizer, {
                "requested_identity_provider": requested,
                "effective_identity_provider": normalizer.adapter_id,
                "identity_provider_fallback_reason": "OPENAI_API_KEY is not configured; deterministic identity normalizer was used.",
            }
        normalizer = OpenAIIdentityNormalizer(
            api_key=settings.openai_api_key,
            model=settings.openai_identity_model or "gpt-5.6",
            timeout_seconds=settings.openai_identity_timeout_seconds,
            trace_store=trace_store,
            pricing_store=pricing_store,
            cost_calculator=cost_calculator,
        )
        return normalizer, {
            "requested_identity_provider": requested,
            "effective_identity_provider": normalizer.adapter_id,
            "identity_provider_fallback_reason": None,
        }
    normalizer = DeterministicIdentityNormalizer()
    return normalizer, {
        "requested_identity_provider": requested,
        "effective_identity_provider": normalizer.adapter_id,
        "identity_provider_fallback_reason": f"Unsupported identity provider '{requested}'; deterministic identity normalizer was used.",
    }


def evidence_verifier_with_selection_from_environment(
    settings: AgentSettings | None = None,
    *,
    trace_store: AIInvocationTraceStore | None = None,
    routing_store: VerificationRoutingDecisionStore | None = None,
    pricing_store: ModelPricingStore | None = None,
    cost_calculator: AICostCalculator | None = None,
) -> tuple[EvidenceRelevanceVerifierPort, dict[str, str | None]]:
    settings = settings or load_agent_settings()
    provider = settings.evidence_verifier_provider
    requested = provider or "deterministic"
    if provider in {"", "deterministic", "none"}:
        verifier = DeterministicEvidenceRelevanceVerifier()
        return verifier, {
            "requested_evidence_verifier_provider": requested,
            "effective_evidence_verifier_provider": verifier.adapter_id,
            "evidence_verifier_fallback_reason": None,
        }
    if provider in {"openai", "conditional_openai", "conditional-openai"}:
        if not settings.openai_api_key:
            verifier = DeterministicEvidenceRelevanceVerifier()
            return verifier, {
                "requested_evidence_verifier_provider": requested,
                "effective_evidence_verifier_provider": verifier.adapter_id,
                "evidence_verifier_fallback_reason": "OPENAI_API_KEY is not configured; deterministic evidence verifier was used.",
            }
        openai_verifier = OpenAIEvidenceRelevanceVerifier(
            api_key=settings.openai_api_key,
            model=settings.openai_evidence_model or "gpt-5.6",
            timeout_seconds=settings.openai_evidence_timeout_seconds,
            trace_store=trace_store,
            pricing_store=pricing_store,
            cost_calculator=cost_calculator,
        )
        verifier: EvidenceRelevanceVerifierPort
        if provider in {"conditional_openai", "conditional-openai"}:
            verifier = ConditionalEvidenceRelevanceVerifier(
                delegate=openai_verifier,
                routing_store=routing_store,
            )
        else:
            verifier = openai_verifier
        return verifier, {
            "requested_evidence_verifier_provider": requested,
            "effective_evidence_verifier_provider": verifier.adapter_id,
            "evidence_verifier_fallback_reason": None,
        }
    verifier = DeterministicEvidenceRelevanceVerifier()
    return verifier, {
        "requested_evidence_verifier_provider": requested,
        "effective_evidence_verifier_provider": verifier.adapter_id,
        "evidence_verifier_fallback_reason": f"Unsupported evidence verifier provider '{requested}'; deterministic evidence verifier was used.",
    }


def _ai_observability_runtime(
    job_store: ScanJobStore | None,
) -> _AIObservabilityRuntime | None:
    if job_store is None:
        return None
    storage = job_store.storage
    return _AIObservabilityRuntime(
        trace_store=AIInvocationTraceStore(storage),
        routing_store=VerificationRoutingDecisionStore(storage),
        pricing_store=ModelPricingStore(storage),
        cost_calculator=AICostCalculator(),
    )


def _provider_selection(
    *,
    settings: AgentSettings,
    recognition: RecognitionPort,
    comps: CompProviderPort,
    verifier_selection: dict[str, str | None],
    identity_selection: dict[str, str | None],
    evidence_verifier_selection: dict[str, str | None],
    recognition_injected: bool,
    comp_injected: bool,
) -> dict[str, str | None]:
    requested_recognition = (
        "injected"
        if recognition_injected
        else settings.recognition_provider or "demo"
    )
    requested_comp = (
        "injected"
        if comp_injected
        else (settings.active_price_provider or settings.sold_price_provider or "default")
    )
    return {
        "requested_recognition_provider": requested_recognition,
        "effective_recognition_provider": recognition.adapter_id,
        "requested_comp_provider": requested_comp,
        "effective_comp_provider": getattr(comps, "adapter_id", "unknown-comp-provider"),
        **verifier_selection,
        **identity_selection,
        **evidence_verifier_selection,
    }


def _cached_comp_provider(
    provider: CompProviderPort,
    cache: CompCache,
) -> CompProviderPort:
    evidence_kind = infer_comp_evidence_kind(provider.adapter_id)
    if evidence_kind is None:
        return provider
    ttl_seconds, stale_after_seconds = comp_cache_policy_from_environment(evidence_kind)
    return CachedCompProvider(
        provider,
        cache,
        evidence_kind=evidence_kind,
        ttl_seconds=ttl_seconds,
        stale_after_seconds=stale_after_seconds,
    )


def apify_sold_timeout_seconds(
    settings: AgentSettings | None = None,
    *,
    default: float,
) -> float:
    settings = settings or load_agent_settings()
    return settings.apify_sold_timeout_seconds or default


def _sold_provider(
    *,
    timeout_seconds: float,
    debug_log: CompDebugLog | None,
    run_store: ProviderRunStore | None = None,
    settings: AgentSettings | None = None,
) -> CompProviderPort:
    settings = settings or load_agent_settings()
    provider = settings.sold_price_provider
    credentials = ApifyCredentials.from_environment()
    if _apify_async_runs_enabled(settings):
        return ApifySoldListingsAsyncProvider(
            ApifyRunClient(
                credentials,
                timeout_seconds=min(timeout_seconds, 10.0),
            ),
            run_store=run_store,
            max_wait_seconds=timeout_seconds,
        )
    if provider == "apify-memo23-ebay-search-scraper-ppe":
        primary = ApifyMemo23SoldListingsAdapter(
            credentials,
            timeout_seconds=timeout_seconds,
            debug_log=debug_log,
        )
        if _legacy_sold_shadow_enabled(settings):
            return ShadowCompareSoldProvider(
                primary,
                ApifyAutomationLabSoldListingsAdapter(
                    credentials,
                    timeout_seconds=timeout_seconds,
                    debug_log=debug_log,
                ),
                debug_log=debug_log,
            )
        return primary
    if provider in {"", "apify-automation-lab-ebay-sold"}:
        primary: CompProviderPort = ApifyAutomationLabSoldListingsAdapter(
            credentials,
            timeout_seconds=timeout_seconds,
            debug_log=debug_log,
        )
        if _legacy_sold_shadow_enabled(settings):
            return ShadowCompareSoldProvider(
                primary,
                ApifySoldListingsAdapter(
                    credentials,
                    timeout_seconds=timeout_seconds,
                    debug_log=debug_log,
                ),
                debug_log=debug_log,
            )
        return primary
    if provider == "apify-caffein-ebay-sold-listings":
        return ApifySoldListingsAdapter(
            credentials,
            timeout_seconds=timeout_seconds,
            debug_log=debug_log,
        )
    raise RuntimeError("Unsupported FLIPRADAR_SOLD_PRICE_PROVIDER value.")


def _sold_provider_disabled(settings: AgentSettings | None = None) -> bool:
    settings = settings or load_agent_settings()
    return settings.sold_price_provider.lower() in {"disabled", "off", "none"}


def _legacy_sold_shadow_enabled(settings: AgentSettings | None = None) -> bool:
    settings = settings or load_agent_settings()
    return settings.compare_legacy_sold_provider


def _apify_async_runs_enabled(settings: AgentSettings | None = None) -> bool:
    settings = settings or load_agent_settings()
    return settings.apify_async_runs
