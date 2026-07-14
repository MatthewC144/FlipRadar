from __future__ import annotations

import os
import re
import secrets
from datetime import UTC, datetime
from time import monotonic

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
    PriceEvidence,
    ScanAccepted,
    ScanProgressResult,
    ScanRequest,
    ScanResult,
    StageTiming,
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
from .comp import CompDebugLog, CompProviderPort, CompQuery
from .fixtures import FixtureCompAdapter
from .graph import run_fixture_scan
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
from .shopping import (
    SerpApiGoogleShoppingLightAdapter,
    SerpApiShoppingCredentials,
    SerperGoogleShoppingAdapter,
    SerperShoppingCredentials,
)
from .valuation import SoldFirstValuationPolicy
from .verification import (
    CandidateVerificationPort,
    CandidateVerificationRoutingConfig,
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
    job_store: ScanJobStore | None = None,
) -> FastAPI:
    app = FastAPI(title="FlipRadar Agent", version="0.1.0")
    progress_store: dict[str, ScanProgressResult] = {}
    if job_store is None and _sqlite_persistence_enabled_from_environment():
        job_store = ScanJobStore.from_environment()
    if job_store is not None:
        job_store.initialize()
    verifier = _candidate_verifier_from_environment()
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

        if job_store is not None:
            job_store.create_job(
                request,
                recognition_mode=recognition.recognition_mode,
                recognition_adapter=recognition.adapter_id,
                status="captured",
            )
        captured = _captured_progress(
            request,
            recognition_mode=recognition.recognition_mode,
            recognition_adapter=recognition.adapter_id,
        )
        progress_store[request.scan_id] = captured
        if job_store is not None:
            job_store.save_progress(captured)

        def save_progress(progress: ScanProgressResult) -> None:
            progress_store[progress.scan_id] = progress
            if job_store is not None:
                job_store.save_progress(progress)

        def save_fast_progress(progress: ScanProgressResult) -> None:
            if late_sold_provider is None or not progress.candidates:
                save_progress(progress)
                return
            if progress.state in {"completed", "degraded"}:
                progress = progress.model_copy(
                    update={
                        "state": "fast_priced",
                        "error": None,
                        "updated_at": datetime.now(UTC).isoformat(),
                    }
                )
            save_progress(progress)

        def run_background_scan() -> None:
            if request.mode == "auto":
                result = _auto_mode_result(
                    request,
                    recognition_mode=recognition.recognition_mode,
                    recognition_adapter=recognition.adapter_id,
                )
                progress = _progress_from_scan_result(result, sequence=1)
                progress_store[result.scan_id] = progress
                if job_store is not None:
                    job_store.save_progress(progress)
                return
            result = run_fixture_scan(
                request,
                frame_bytes,
                recognition=recognition,
                verifier=verifier,
                verification_routing=_candidate_verification_routing_from_environment(),
                comps=comps,
                progress_sink=save_fast_progress,
            )
            if result.scan_id not in progress_store:
                progress = _progress_from_scan_result(result)
                progress_store[result.scan_id] = progress
                if job_store is not None:
                    job_store.save_progress(progress)
            _refresh_late_sold_progress(
                request=request,
                frame_bytes=frame_bytes,
                recognition_mode=recognition.recognition_mode,
                recognition_adapter=recognition.adapter_id,
                late_sold_provider=late_sold_provider,
                progress_store=progress_store,
                job_store=job_store,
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
            progress = _progress_from_scan_result(result)
            progress_store[result.scan_id] = progress
            if job_store is not None:
                job_store.save_progress(progress)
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

        def save_progress(progress: ScanProgressResult) -> None:
            progress_store[progress.scan_id] = progress
            if job_store is not None:
                job_store.save_progress(progress)

        if job_store is not None:
            job_store.create_job(
                request,
                recognition_mode=recognition.recognition_mode,
                recognition_adapter=recognition.adapter_id,
                status="running",
            )

        result = await run_in_threadpool(
            run_fixture_scan,
            request,
            frame_bytes,
            recognition=recognition,
            comps=comps,
            progress_sink=save_progress,
        )
        if result.scan_id not in progress_store:
            progress = _progress_from_scan_result(result)
            progress_store[result.scan_id] = progress
            if job_store is not None:
                job_store.save_progress(progress)
        return result

    @app.get("/api/v1/scans/{scan_id}", response_model=ScanProgressResult)
    def scan_progress(scan_id: str) -> ScanProgressResult:
        progress = progress_store.get(scan_id)
        if progress is None and job_store is not None:
            progress = job_store.get_progress(scan_id)
        if progress is None:
            raise HTTPException(status_code=404, detail="Scan progress is unavailable.")
        return progress

    return app


def _progress_from_scan_result(
    result: ScanResult,
    *,
    sequence: int = 1,
) -> ScanProgressResult:
    return ScanProgressResult(
        scan_id=result.scan_id,
        execution_mode=result.execution_mode,
        state="degraded" if result.status == "degraded" else "completed",
        sequence=sequence,
        candidates=result.candidates,
        evidence=result.evidence,
        valuation=result.valuation,
        error=result.error,
        warnings=result.warnings or [],
        timings=result.timings,
        diagnostics=result.diagnostics,
        candidate_verification=result.candidate_verification,
        recognition_mode=result.recognition_mode,
        recognition_adapter=result.recognition_adapter,
        updated_at=datetime.now(UTC).isoformat(),
    )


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
    provider = os.getenv("FLIPRADAR_VERIFIER_PROVIDER", "deterministic").strip().lower()
    if provider in {"", "deterministic", "none"}:
        return DeterministicCandidateVerifier()
    if provider == "openai":
        api_key = os.getenv("OPENAI_API_KEY", "").strip()
        if not api_key:
            return DeterministicCandidateVerifier()
        return OpenAICandidateVerifier(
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
    return DeterministicCandidateVerifier()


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


def _captured_progress(
    request: ScanRequest,
    *,
    recognition_mode: str,
    recognition_adapter: str,
) -> ScanProgressResult:
    return ScanProgressResult(
        scan_id=request.scan_id,
        execution_mode=request.execution_mode,
        state="captured",
        sequence=0,
        candidates=[],
        evidence=[],
        valuation=None,
        error=None,
        warnings=[],
        timings=[],
        diagnostics=WorkflowDiagnostics(
            provider_state="not_started",
            recognition_cache_state="disabled",
            comp_cache_state="disabled",
            ai_identity_status="pending",
            ai_identity_summary="Frame captured; AI recognition has not started yet.",
            candidate_count=0,
            evidence_count=0,
            active_evidence_count=0,
            sold_evidence_count=0,
            price_source="none",
            risk_flags=[],
        ),
        recognition_mode=recognition_mode,
        recognition_adapter=recognition_adapter,
        updated_at=datetime.now(UTC).isoformat(),
    )


def _refresh_late_sold_progress(
    *,
    request: ScanRequest,
    frame_bytes: bytes,
    recognition_mode: str,
    recognition_adapter: str,
    late_sold_provider: CompProviderPort | None,
    progress_store: dict[str, ScanProgressResult],
    job_store: ScanJobStore | None = None,
) -> None:
    if late_sold_provider is None:
        return
    current = progress_store.get(request.scan_id)
    if current is None or not current.candidates:
        return

    def persist(progress: ScanProgressResult) -> None:
        progress_store[request.scan_id] = progress
        if job_store is not None:
            job_store.save_progress(progress)

    started = monotonic()
    try:
        sold_evidence = late_sold_provider.retrieve(
            CompQuery(
                frame=frame_bytes,
                candidate=current.candidates[0],
            )
        )
    except Exception as error:
        timing = _stage_timing("retrieve_comps", started, "error")
        if current.valuation is not None:
            persist(
                current.model_copy(
                    update={
                        "state": "completed",
                        "sequence": max(current.sequence + 1, 4),
                        "warnings": [
                            *current.warnings,
                            "Sold listings are still unavailable; active asking proxy remains the current estimate.",
                        ],
                        "diagnostics": _late_sold_diagnostics(
                            current,
                            provider=late_sold_provider,
                            provider_state="degraded",
                        ),
                        "timings": [*current.timings, timing],
                        "updated_at": datetime.now(UTC).isoformat(),
                    }
                )
            )
            return
        persist(
            current.model_copy(
                update={
                    "state": "degraded",
                    "sequence": max(current.sequence + 1, 4),
                    "error": _comp_error(error),
                    "diagnostics": _late_sold_diagnostics(
                        current,
                        provider=late_sold_provider,
                        provider_state="degraded",
                    ),
                    "timings": [*current.timings, timing],
                    "updated_at": datetime.now(UTC).isoformat(),
                }
            )
        )
        return

    retrieve_timing = _stage_timing("retrieve_comps", started, "success")
    combined_evidence = _merge_evidence(current.evidence, sold_evidence)
    cache_warning = _late_sold_cache_warning(late_sold_provider)
    valuation_started = monotonic()
    try:
        valuation = SoldFirstValuationPolicy().evaluate(
            combined_evidence,
            identification_confidence=current.candidates[0].confidence,
            contemplated_bid=request.contemplated_bid,
        )
    except Exception as error:
        valuation_timing = _stage_timing("calculate_valuation", valuation_started, "error")
        if current.valuation is not None:
            persist(
                current.model_copy(
                    update={
                        "state": "completed",
                        "sequence": max(current.sequence + 1, 4),
                        "evidence": combined_evidence,
                        "warnings": [
                            *current.warnings,
                            *([cache_warning] if cache_warning else []),
                            "Sold listings were retrieved but did not meet valuation thresholds; active asking proxy remains the current estimate.",
                        ],
                        "diagnostics": _late_sold_diagnostics(
                            current,
                            evidence=combined_evidence,
                            provider=late_sold_provider,
                            provider_state="retrieved",
                        ),
                        "timings": [
                            *current.timings,
                            retrieve_timing,
                            valuation_timing,
                        ],
                        "updated_at": datetime.now(UTC).isoformat(),
                    }
                )
            )
            return
        persist(
            current.model_copy(
                update={
                    "state": "degraded",
                    "sequence": max(current.sequence + 1, 4),
                    "evidence": combined_evidence,
                    "error": _comp_error(error),
                    "warnings": [
                        *current.warnings,
                        *([cache_warning] if cache_warning else []),
                    ],
                    "diagnostics": _late_sold_diagnostics(
                        current,
                        evidence=combined_evidence,
                        provider=late_sold_provider,
                        provider_state="degraded",
                    ),
                    "timings": [
                        *current.timings,
                        retrieve_timing,
                        valuation_timing,
                    ],
                    "updated_at": datetime.now(UTC).isoformat(),
                }
            )
        )
        return

    valuation_timing = _stage_timing("calculate_valuation", valuation_started, "success")
    warnings = list(current.warnings)
    if cache_warning:
        warnings.append(cache_warning)
    if valuation.evidence_kind == "sold_transaction":
        warnings = [
            warning
            for warning in warnings
            if "active listing asking prices only" not in warning
        ]
    persist(
        ScanProgressResult(
            scan_id=request.scan_id,
            execution_mode=request.execution_mode,
            state="completed",
            sequence=max(current.sequence + 1, 4),
            candidates=current.candidates,
            evidence=combined_evidence,
            valuation=valuation,
            error=None,
            warnings=warnings,
            timings=[*current.timings, retrieve_timing, valuation_timing],
            diagnostics=_late_sold_diagnostics(
                current,
                evidence=combined_evidence,
                provider=late_sold_provider,
                provider_state="valued",
            ),
            candidate_verification=current.candidate_verification,
            recognition_mode=recognition_mode,
            recognition_adapter=recognition_adapter,
            updated_at=datetime.now(UTC).isoformat(),
        )
    )


def _late_sold_cache_warning(provider: CompProviderPort) -> str | None:
    state = getattr(provider, "last_cache_state", None)
    if state == "fresh_hit":
        return "Sold listings were served from local cache; no live sold provider call was needed."
    if state == "stale_hit":
        return "Sold listings were served from local cache while fresh sold comps refresh in the background."
    return None


def _late_sold_diagnostics(
    current: ScanProgressResult,
    *,
    provider: CompProviderPort,
    provider_state: str,
    evidence: list[PriceEvidence] | None = None,
) -> WorkflowDiagnostics | None:
    diagnostics = current.diagnostics
    if diagnostics is None:
        return None
    merged_evidence = list(current.evidence if evidence is None else evidence)
    active_count = sum(
        1 for item in merged_evidence if item.evidence_kind == "active_listing_proxy"
    )
    sold_count = sum(
        1 for item in merged_evidence if item.evidence_kind == "sold_transaction"
    )
    has_active = active_count > 0
    has_sold = sold_count > 0
    price_source = (
        "mixed"
        if has_active and has_sold
        else "sold_transaction"
        if has_sold
        else "active_listing_proxy"
        if has_active
        else "none"
    )
    comp_cache_state = getattr(provider, "last_cache_state", None)
    if comp_cache_state not in {
        "disabled",
        "not_checked",
        "miss",
        "fresh_hit",
        "stale_hit",
        "stale_refresh",
        "expired",
    }:
        comp_cache_state = diagnostics.comp_cache_state
    risk_flags = list(diagnostics.risk_flags or [])
    if has_active and not has_sold and "active_price_only" not in risk_flags:
        risk_flags.append("active_price_only")
    if comp_cache_state == "stale_hit" and "stale_comp_cache" not in risk_flags:
        risk_flags.append("stale_comp_cache")
    return diagnostics.model_copy(
        update={
            "provider_state": provider_state,
            "comp_cache_state": comp_cache_state,
            "evidence_count": len(merged_evidence),
            "active_evidence_count": active_count,
            "sold_evidence_count": sold_count,
            "price_source": price_source,
            "risk_flags": risk_flags[:8],
        }
    )


def _stage_timing(stage: str, started: float, status: str) -> StageTiming:
    return StageTiming(
        stage=stage,
        duration_ms=max(0, int((monotonic() - started) * 1000)),
        status=status,
    )


def _merge_evidence(
    first: list[PriceEvidence],
    second: list[PriceEvidence],
) -> list[PriceEvidence]:
    evidence: list[PriceEvidence] = []
    seen: set[tuple[str, str, str]] = set()
    for item in [*first, *second]:
        key = (item.evidence_kind, item.source, item.provider_item_ref)
        if key in seen:
            continue
        seen.add(key)
        evidence.append(item)
    return evidence


def _comp_error(error: Exception) -> DomainError:
    allowed_codes = {
        "EBAY_AUTH_FAILED",
        "COMP_AUTH_FAILED",
        "COMP_RATE_LIMITED",
        "COMP_TIMEOUT",
        "COMP_PROVIDER_ERROR",
        "COMP_RESPONSE_INVALID",
        "INSUFFICIENT_ACTIVE_LISTING_REFERENCES",
        "INSUFFICIENT_SOLD_REFERENCES",
    }
    code = getattr(error, "code", "COMP_PROVIDER_ERROR")
    if code not in allowed_codes:
        code = "COMP_PROVIDER_ERROR"
    return DomainError(
        code=code,
        message="The configured comp provider could not return evidence.",
        retryable=code
        in {"COMP_RATE_LIMITED", "COMP_TIMEOUT", "COMP_PROVIDER_ERROR"},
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
