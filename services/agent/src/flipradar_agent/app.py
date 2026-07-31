from __future__ import annotations

import os
import re
import secrets
from datetime import UTC, datetime

from fastapi import (
    BackgroundTasks,
    FastAPI,
    File,
    Form,
    HTTPException,
    Request,
    UploadFile,
)
from fastapi.responses import Response, JSONResponse
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool

from flipradar_contracts import (
    DomainError,
    HealthResponse,
    IdentityCorrectionRequest,
    ScanAccepted,
    ScanProgressResult,
    ScanRequest,
    ScanResult,
    WorkflowDiagnostics,
)

from .apify import (
    ApifyAutomationLabSoldListingsAdapter,
    ApifyCredentials,
    ApifyMemo23SoldListingsAdapter,
    ApifyRunClient,
    ApifySoldListingsAsyncProvider,
    ApifySoldListingsAdapter,
    ShadowCompareSoldProvider,
)
from .cache import (
    CachedRecognitionAdapter,
    CachedCompProvider,
    CompCache,
    RecognitionCache,
    comp_cache_policy_from_environment,
    infer_comp_evidence_kind,
    recognition_cache_ttl_from_environment,
)
from .comp import CompDebugLog, CompProviderPort
from .evidence_relevance import (
    ConditionalEvidenceRelevanceVerifier,
    DeterministicEvidenceRelevanceVerifier,
    EvidenceRelevanceVerifierPort,
    OpenAIEvidenceRelevanceVerifier,
)
from .fixtures import FixtureCompAdapter
from .identity import (
    DeterministicIdentityNormalizer,
    IdentityNormalizerPort,
    OpenAIIdentityNormalizer,
)
from .jobs import ScanJobStore
from .provider_runs import ProviderRunStore
from .recognition import (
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
from .scan_service import ScanService, _progress_from_scan_result as service_progress_from_scan_result
from .shopping import (
    EbayHtmlActiveListingsAdapter,
    SerpApiGoogleShoppingLightAdapter,
    SerpApiShoppingCredentials,
    SerperGoogleShoppingAdapter,
    SerperShoppingCredentials,
)
from .verification import (
    CandidateVerificationPort,
    CandidateVerificationRoutingConfig,
    DisabledCandidateVerifier,
    DeterministicCandidateVerifier,
    OpenAICandidateVerifier,
)


MAX_FRAME_BYTES = 5 * 1024 * 1024
MAX_REQUEST_BYTES = MAX_FRAME_BYTES + 256 * 1024
MAX_METADATA_BYTES = 4 * 1024
ALLOWED_FRAME_TYPES = {"image/jpeg", "image/webp"}
_EXTENSION_ORIGIN = re.compile(r"^chrome-extension://[a-p]{32}$")


def create_app(
    *,
    session_token: str | None = None,
    allowed_extension_origin: str | None = None,
    allowed_host: str = "127.0.0.1:8765",
    recognition_adapter: RecognitionPort | None = None,
    comp_adapter: CompProviderPort | None = None,
    verifier_adapter: CandidateVerificationPort | None = None,
    identity_normalizer_adapter: IdentityNormalizerPort | None = None,
    evidence_verifier_adapter: EvidenceRelevanceVerifierPort | None = None,
    job_store: ScanJobStore | None = None,
) -> FastAPI:
    app = FastAPI(title="FlipRadar Agent", version="0.1.0")
    progress_store: dict[str, ScanProgressResult] = {}
    if job_store is None and _sqlite_persistence_enabled_from_environment():
        job_store = ScanJobStore.from_environment()
    if job_store is not None:
        job_store.initialize()
    if verifier_adapter is not None:
        verifier = verifier_adapter
        verifier_selection = {
            "requested_verifier_provider": "injected",
            "effective_verifier_provider": verifier.adapter_id,
            "verifier_fallback_reason": None,
        }
    else:
        verifier, verifier_selection = _candidate_verifier_with_selection_from_environment()
    if identity_normalizer_adapter is not None:
        identity_normalizer = identity_normalizer_adapter
        identity_selection = {
            "requested_identity_provider": "injected",
            "effective_identity_provider": identity_normalizer.adapter_id,
            "identity_provider_fallback_reason": None,
        }
    else:
        identity_normalizer, identity_selection = (
            _identity_normalizer_with_selection_from_environment()
        )
    if evidence_verifier_adapter is not None:
        evidence_verifier = evidence_verifier_adapter
        evidence_verifier_selection = {
            "requested_evidence_verifier_provider": "injected",
            "effective_evidence_verifier_provider": evidence_verifier.adapter_id,
            "evidence_verifier_fallback_reason": None,
        }
    else:
        evidence_verifier, evidence_verifier_selection = (
            _evidence_verifier_with_selection_from_environment()
        )
    staging = None
    if recognition_adapter is not None:
        recognition = recognition_adapter
    elif os.getenv("FLIPRADAR_RECOGNITION_PROVIDER") == "picimagesearch":
        recognition = PicImageSearchGoogleLensAdapter()
    elif os.getenv("FLIPRADAR_RECOGNITION_PROVIDER") == "picimagesearch-google":
        recognition = PicImageSearchGoogleImageAdapter()
    elif os.getenv("FLIPRADAR_RECOGNITION_PROVIDER") == "picimagesearch-bing":
        recognition = PicImageSearchBingAdapter()
    elif os.getenv("FLIPRADAR_RECOGNITION_PROVIDER") == "serpapi-google-lens":
        public_base_url = os.getenv("FLIPRADAR_FRAME_STAGING_PUBLIC_BASE_URL", "")
        debug_log = SerpApiDebugLog.from_environment()
        staging = InMemoryFrameStaging(
            public_base_url=public_base_url,
            debug_log=debug_log,
        )
        recognition = SerpApiGoogleLensAdapter.from_environment(
            staging=staging,
            debug_log=debug_log,
        )
    elif os.getenv("FLIPRADAR_RECOGNITION_PROVIDER") == "serper-lens":
        public_base_url = os.getenv("FLIPRADAR_FRAME_STAGING_PUBLIC_BASE_URL", "")
        debug_log = SerpApiDebugLog.from_environment()
        staging = InMemoryFrameStaging(
            public_base_url=public_base_url,
            debug_log=debug_log,
        )
        recognition = SerperGoogleLensAdapter.from_environment(
            staging=staging,
            debug_log=debug_log,
        )
    elif os.getenv("FLIPRADAR_RECOGNITION_PROVIDER") in {None, "", "demo"}:
        recognition = DeterministicDemoRecognitionAdapter()
    else:
        raise RuntimeError("Unsupported FLIPRADAR_RECOGNITION_PROVIDER value.")
    if job_store is not None:
        recognition = CachedRecognitionAdapter(
            recognition,
            RecognitionCache(job_store.storage),
            ttl_seconds=recognition_cache_ttl_from_environment(),
        )
    active_price_provider_id = "none"
    late_sold_provider: CompProviderPort | None = None
    comp_debug_log = CompDebugLog.from_environment()
    if comp_adapter is not None:
        comps = comp_adapter
        active_price_provider_id = "injected"
    elif recognition.recognition_mode == "live":
        active_price_provider = os.getenv("FLIPRADAR_ACTIVE_PRICE_PROVIDER")
        sold_provider = _sold_provider(
            timeout_seconds=_apify_sold_timeout_seconds(
                default=45.0 if active_price_provider else 8.0
            ),
            debug_log=comp_debug_log,
            run_store=ProviderRunStore(job_store.storage) if job_store is not None else None,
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
    provider_selection = _provider_selection(
        recognition=recognition,
        comps=comps,
        verifier_selection=verifier_selection,
        identity_selection=identity_selection,
        evidence_verifier_selection=evidence_verifier_selection,
        recognition_injected=recognition_adapter is not None,
        comp_injected=comp_adapter is not None,
    )
    scan_service = ScanService(
        progress_store=progress_store,
        job_store=job_store,
        recognition=recognition,
        verifier=verifier,
        identity_normalizer=identity_normalizer,
        evidence_verifier=evidence_verifier,
        verification_routing=_candidate_verification_routing_from_environment(),
        comps=comps,
        provider_selection=provider_selection,
    )
    configured_token = session_token or os.getenv("FLIPRADAR_SESSION_TOKEN")
    configured_origin = allowed_extension_origin or os.getenv(
        "FLIPRADAR_EXTENSION_ORIGIN"
    )
    security_ready = bool(
        configured_token
        and len(configured_token) >= 32
        and configured_origin
        and _EXTENSION_ORIGIN.fullmatch(configured_origin)
    )

    @app.middleware("http")
    async def protect_scan_endpoint(
        request: Request,
        call_next,
    ):
        if (
            request.url.path != "/api/v1/scans"
            and not request.url.path.startswith("/api/v1/scans/")
        ):
            return await call_next(request)
        if not security_ready:
            return JSONResponse(
                status_code=503,
                content={"detail": "Agent pairing is not configured."},
            )
        if request.headers.get("host") != allowed_host:
            return JSONResponse(
                status_code=400,
                content={"detail": "Invalid loopback host."},
            )
        origin = request.headers.get("origin")
        if request.method != "GET" and origin != configured_origin:
            return JSONResponse(
                status_code=403,
                content={"detail": "Extension origin is not allowed."},
            )
        supplied_token = request.headers.get("x-flipradar-session", "")
        if not secrets.compare_digest(supplied_token, configured_token or ""):
            return JSONResponse(
                status_code=401,
                content={"detail": "Agent pairing failed."},
            )
        if request.method in {"POST", "PUT", "PATCH"}:
            raw_length = request.headers.get("content-length")
            try:
                content_length = int(raw_length or "")
            except ValueError:
                content_length = -1
            if content_length < 0 or content_length > MAX_REQUEST_BYTES:
                return JSONResponse(
                    status_code=413,
                    content={"detail": "Request body exceeds the allowed size."},
                )
        return await call_next(request)

    @app.get("/api/v1/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(
            status="ready" if security_ready else "not_ready",
            capabilities=["live" if recognition.recognition_mode == "live" else "fixture"],
            recognition_mode=recognition.recognition_mode,
            recognition_adapter=recognition.adapter_id,
            active_price_provider=active_price_provider_id,
        )

    @app.get("/api/v1/staged-frames/{token}")
    def staged_frame(token: str) -> Response:
        if staging is None:
            raise HTTPException(status_code=404, detail="Frame staging is disabled.")
        entry = staging.get(token)
        if entry is None:
            raise HTTPException(status_code=404, detail="Staged frame is unavailable.")
        frame_bytes, content_type = entry
        return Response(
            content=frame_bytes,
            media_type=content_type,
            headers={
                "Cache-Control": "no-store, max-age=0",
                "X-Content-Type-Options": "nosniff",
            },
        )

    @app.post("/api/v1/scans/async", response_model=ScanAccepted)
    async def scan_async(
        background_tasks: BackgroundTasks,
        metadata: str = Form(...),
        frame: UploadFile = File(...),
    ) -> ScanAccepted:
        if len(metadata.encode("utf-8")) > MAX_METADATA_BYTES:
            raise HTTPException(status_code=413, detail="Scan metadata is too large.")
        try:
            request = ScanRequest.model_validate_json(metadata)
        except ValidationError as error:
            raise HTTPException(status_code=422, detail="Invalid scan metadata.") from error

        expected_mode = "live" if recognition.recognition_mode == "live" else "fixture"
        if request.execution_mode != expected_mode:
            raise HTTPException(
                status_code=409,
                detail=f"Agent recognition is configured for {expected_mode} mode.",
            )
        if frame.content_type not in ALLOWED_FRAME_TYPES:
            raise HTTPException(status_code=415, detail="Frame must be JPEG or WebP.")

        frame_bytes = await frame.read(MAX_FRAME_BYTES + 1)
        if len(frame_bytes) > MAX_FRAME_BYTES:
            raise HTTPException(status_code=413, detail="Frame exceeds 5 MiB.")
        if not frame_bytes:
            raise HTTPException(status_code=422, detail="Frame is empty.")

        scan_service.create_job(request, status="captured")
        scan_service.capture(request)

        def run_background_scan() -> None:
            if request.mode == "auto":
                result = _auto_mode_result(
                    request,
                    recognition_mode=recognition.recognition_mode,
                    recognition_adapter=recognition.adapter_id,
                )
                scan_service.save_progress(
                    service_progress_from_scan_result(result, sequence=1)
                )
                return
            scan_service.run_scan(
                request,
                frame_bytes,
                fast_progress_for_late_sold=late_sold_provider is not None,
                fast_evidence_refinement=True,
            )
            scan_service.refresh_ai_evidence_refinement(request)
            scan_service.refresh_late_sold(
                request,
                frame_bytes,
                late_sold_provider=late_sold_provider,
            )

        background_tasks.add_task(run_background_scan)
        return ScanAccepted(
            scan_id=request.scan_id,
            execution_mode=request.execution_mode,
            state="captured",
            sequence=0,
            poll_url=f"/api/v1/scans/{request.scan_id}",
            poll_after_ms=100,
        )

    @app.post("/api/v1/scans", response_model=ScanResult)
    async def scan(
        metadata: str = Form(...),
        frame: UploadFile = File(...),
    ) -> ScanResult:
        if len(metadata.encode("utf-8")) > MAX_METADATA_BYTES:
            raise HTTPException(status_code=413, detail="Scan metadata is too large.")
        try:
            request = ScanRequest.model_validate_json(metadata)
        except ValidationError as error:
            raise HTTPException(status_code=422, detail="Invalid scan metadata.") from error

        if request.mode == "auto":
            result = _auto_mode_result(
                request,
                recognition_mode=recognition.recognition_mode,
                recognition_adapter=recognition.adapter_id,
            )
            scan_service.save_progress(service_progress_from_scan_result(result))
            return result
        expected_mode = "live" if recognition.recognition_mode == "live" else "fixture"
        if request.execution_mode != expected_mode:
            raise HTTPException(
                status_code=409,
                detail=f"Agent recognition is configured for {expected_mode} mode.",
            )
        if frame.content_type not in ALLOWED_FRAME_TYPES:
            raise HTTPException(status_code=415, detail="Frame must be JPEG or WebP.")

        frame_bytes = await frame.read(MAX_FRAME_BYTES + 1)
        if len(frame_bytes) > MAX_FRAME_BYTES:
            raise HTTPException(status_code=413, detail="Frame exceeds 5 MiB.")
        if not frame_bytes:
            raise HTTPException(status_code=422, detail="Frame is empty.")

        scan_service.create_job(request, status="running")

        result = await run_in_threadpool(
            scan_service.run_scan,
            request,
            frame_bytes,
        )
        return result

    @app.get("/api/v1/scans/{scan_id}", response_model=ScanProgressResult)
    def scan_progress(scan_id: str) -> ScanProgressResult:
        progress = progress_store.get(scan_id)
        if progress is None and job_store is not None:
            progress = job_store.get_progress(scan_id)
        if progress is None:
            raise HTTPException(status_code=404, detail="Scan progress is unavailable.")
        return progress

    @app.post(
        "/api/v1/scans/{scan_id}/corrections",
        response_model=ScanProgressResult,
    )
    def correct_identity(
        scan_id: str,
        correction: IdentityCorrectionRequest,
    ) -> ScanProgressResult:
        try:
            return scan_service.apply_identity_correction(
                scan_id=scan_id,
                product_identity=correction.product_identity,
                contemplated_bid=correction.contemplated_bid,
            )
        except KeyError as error:
            raise HTTPException(
                status_code=404,
                detail="Scan progress is unavailable.",
            ) from error
        except ValueError as error:
            raise HTTPException(status_code=409, detail=str(error)) from error

    return app


def _sqlite_persistence_enabled_from_environment() -> bool:
    raw = os.getenv("FLIPRADAR_ENABLE_SQLITE_PERSISTENCE", "").strip().lower()
    if raw in {"1", "true", "yes", "on"}:
        return True
    if raw in {"0", "false", "no", "off"}:
        return False
    return bool(os.getenv("FLIPRADAR_AGENT_DB_PATH", "").strip())


def _candidate_verification_routing_from_environment() -> CandidateVerificationRoutingConfig:
    enabled = os.getenv("FLIPRADAR_ENABLE_MULTIMODAL_VERIFIER", "1").strip().lower()
    if enabled in {"0", "false", "no", "off"}:
        return CandidateVerificationRoutingConfig(
            direct_confirm_threshold=0.0,
        )
    return CandidateVerificationRoutingConfig(
        direct_confirm_threshold=_bounded_float_from_environment(
            "FLIPRADAR_VERIFIER_DIRECT_CONFIRM_THRESHOLD",
            default=0.85,
            minimum=0.0,
            maximum=1.0,
        )
    )


def _candidate_verifier_from_environment() -> CandidateVerificationPort:
    verifier, _ = _candidate_verifier_with_selection_from_environment()
    return verifier


def _candidate_verifier_with_selection_from_environment() -> tuple[
    CandidateVerificationPort,
    dict[str, str | None],
]:
    provider = os.getenv("FLIPRADAR_VERIFIER_PROVIDER", "deterministic").strip().lower()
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
        api_key = os.getenv("OPENAI_API_KEY", "").strip()
        if not api_key:
            verifier = DeterministicCandidateVerifier()
            return verifier, {
                "requested_verifier_provider": requested,
                "effective_verifier_provider": verifier.adapter_id,
                "verifier_fallback_reason": "OPENAI_API_KEY is not configured; deterministic verifier was used.",
            }
        verifier = OpenAICandidateVerifier(
            api_key=api_key,
            model=os.getenv("FLIPRADAR_OPENAI_VERIFIER_MODEL", "gpt-5.6").strip()
            or "gpt-5.6",
            timeout_seconds=_bounded_float_from_environment(
                "FLIPRADAR_OPENAI_VERIFIER_TIMEOUT_SECONDS",
                default=8.0,
                minimum=1.0,
                maximum=30.0,
            ),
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


def _identity_normalizer_with_selection_from_environment() -> tuple[
    IdentityNormalizerPort,
    dict[str, str | None],
]:
    provider = os.getenv("FLIPRADAR_IDENTITY_PROVIDER", "deterministic").strip().lower()
    requested = provider or "deterministic"
    if provider in {"", "deterministic", "none"}:
        normalizer = DeterministicIdentityNormalizer()
        return normalizer, {
            "requested_identity_provider": requested,
            "effective_identity_provider": normalizer.adapter_id,
            "identity_provider_fallback_reason": None,
        }
    if provider == "openai":
        api_key = os.getenv("OPENAI_API_KEY", "").strip()
        if not api_key:
            normalizer = DeterministicIdentityNormalizer()
            return normalizer, {
                "requested_identity_provider": requested,
                "effective_identity_provider": normalizer.adapter_id,
                "identity_provider_fallback_reason": "OPENAI_API_KEY is not configured; deterministic identity normalizer was used.",
            }
        normalizer = OpenAIIdentityNormalizer(
            api_key=api_key,
            model=os.getenv("FLIPRADAR_OPENAI_IDENTITY_MODEL", "gpt-5.6").strip()
            or "gpt-5.6",
            timeout_seconds=_bounded_float_from_environment(
                "FLIPRADAR_OPENAI_IDENTITY_TIMEOUT_SECONDS",
                default=4.0,
                minimum=1.0,
                maximum=15.0,
            ),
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


def _evidence_verifier_with_selection_from_environment() -> tuple[
    EvidenceRelevanceVerifierPort,
    dict[str, str | None],
]:
    provider = (
        os.getenv("FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER", "deterministic")
        .strip()
        .lower()
    )
    requested = provider or "deterministic"
    if provider in {"", "deterministic", "none"}:
        verifier = DeterministicEvidenceRelevanceVerifier()
        return verifier, {
            "requested_evidence_verifier_provider": requested,
            "effective_evidence_verifier_provider": verifier.adapter_id,
            "evidence_verifier_fallback_reason": None,
        }
    if provider in {"openai", "conditional_openai", "conditional-openai"}:
        api_key = os.getenv("OPENAI_API_KEY", "").strip()
        if not api_key:
            verifier = DeterministicEvidenceRelevanceVerifier()
            return verifier, {
                "requested_evidence_verifier_provider": requested,
                "effective_evidence_verifier_provider": verifier.adapter_id,
                "evidence_verifier_fallback_reason": "OPENAI_API_KEY is not configured; deterministic evidence verifier was used.",
            }
        openai_verifier = OpenAIEvidenceRelevanceVerifier(
            api_key=api_key,
            model=os.getenv("FLIPRADAR_OPENAI_EVIDENCE_MODEL", "gpt-5.6").strip()
            or "gpt-5.6",
            timeout_seconds=_bounded_float_from_environment(
                "FLIPRADAR_OPENAI_EVIDENCE_TIMEOUT_SECONDS",
                default=4.0,
                minimum=1.0,
                maximum=15.0,
            ),
        )
        verifier: EvidenceRelevanceVerifierPort
        if provider in {"conditional_openai", "conditional-openai"}:
            verifier = ConditionalEvidenceRelevanceVerifier(delegate=openai_verifier)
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


def _provider_selection(
    *,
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
        else os.getenv("FLIPRADAR_RECOGNITION_PROVIDER", "demo").strip() or "demo"
    )
    requested_comp = (
        "injected"
        if comp_injected
        else (
            os.getenv("FLIPRADAR_ACTIVE_PRICE_PROVIDER", "").strip()
            or os.getenv("FLIPRADAR_SOLD_PRICE_PROVIDER", "").strip()
            or "default"
        )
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


def _bounded_float_from_environment(
    name: str,
    *,
    default: float,
    minimum: float,
    maximum: float,
) -> float:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        value = float(raw)
    except ValueError:
        return default
    return min(max(value, minimum), maximum)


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


def _apify_sold_timeout_seconds(*, default: float) -> float:
    raw = os.getenv("FLIPRADAR_APIFY_SOLD_TIMEOUT_SECONDS", "").strip()
    if not raw:
        return default
    try:
        value = float(raw)
    except ValueError:
        return default
    if value <= 0:
        return default
    return min(value, 120.0)


def _sold_provider(
    *,
    timeout_seconds: float,
    debug_log: CompDebugLog | None,
    run_store: ProviderRunStore | None = None,
) -> CompProviderPort:
    provider = os.getenv(
        "FLIPRADAR_SOLD_PRICE_PROVIDER",
        "apify-automation-lab-ebay-sold",
    ).strip()
    credentials = ApifyCredentials.from_environment()
    if _apify_async_runs_enabled():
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
        if _legacy_sold_shadow_enabled():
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
        if _legacy_sold_shadow_enabled():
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


def _legacy_sold_shadow_enabled() -> bool:
    return os.getenv("FLIPRADAR_COMPARE_LEGACY_SOLD_PROVIDER", "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _apify_async_runs_enabled() -> bool:
    return os.getenv("FLIPRADAR_APIFY_ASYNC_RUNS", "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _auto_mode_result(
    request: ScanRequest,
    *,
    recognition_mode: str,
    recognition_adapter: str,
) -> ScanResult:
    return ScanResult(
        scan_id=request.scan_id,
        execution_mode=request.execution_mode,
        status="degraded",
        candidates=[],
        evidence=[],
        valuation=None,
        error=DomainError(
            code="AUTO_MODE_UNSUPPORTED",
            message="Auto mode is outside the MVP.",
            retryable=False,
        ),
        warnings=[],
        timings=[],
        diagnostics=WorkflowDiagnostics(
            provider_state="degraded",
            recognition_cache_state="disabled",
            comp_cache_state="disabled",
            ai_identity_status="no_candidate",
            ai_identity_summary="Auto mode is outside the MVP; no AI recognition was run.",
            candidate_count=0,
            evidence_count=0,
            active_evidence_count=0,
            sold_evidence_count=0,
            price_source="none",
            risk_flags=[],
        ),
        recognition_mode=recognition_mode,
        recognition_adapter=recognition_adapter,
    )


app = create_app()
