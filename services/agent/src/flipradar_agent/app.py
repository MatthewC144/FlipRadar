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
    ScanAccepted,
    ScanProgressResult,
    ScanRequest,
    ScanResult,
)

from .apify import ApifyCredentials, ApifySoldListingsAdapter
from .comp import CompDebugLog, CompositeCompProvider, CompProviderPort
from .fixtures import FixtureCompAdapter
from .graph import run_fixture_scan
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
) -> FastAPI:
    app = FastAPI(title="FlipRadar Agent", version="0.1.0")
    progress_store: dict[str, ScanProgressResult] = {}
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
    active_price_provider_id = "none"
    comp_debug_log = CompDebugLog.from_environment()
    if comp_adapter is not None:
        comps = comp_adapter
        active_price_provider_id = "injected"
    elif recognition.recognition_mode == "live":
        sold_provider = ApifySoldListingsAdapter(
            ApifyCredentials.from_environment(),
            debug_log=comp_debug_log,
        )
        active_price_provider = os.getenv("FLIPRADAR_ACTIVE_PRICE_PROVIDER")
        if active_price_provider == "serpapi-google-shopping-light":
            active_provider = SerpApiGoogleShoppingLightAdapter(
                SerpApiShoppingCredentials.from_environment(),
                debug_log=comp_debug_log,
            )
            comps = CompositeCompProvider(
                [
                    sold_provider,
                    active_provider,
                ]
            )
            active_price_provider_id = active_provider.adapter_id
        elif active_price_provider == "serper-shopping":
            active_provider = SerperGoogleShoppingAdapter(
                SerperShoppingCredentials.from_environment(),
                debug_log=comp_debug_log,
            )
            comps = CompositeCompProvider(
                [
                    sold_provider,
                    active_provider,
                ]
            )
            active_price_provider_id = active_provider.adapter_id
        elif active_price_provider in {None, ""}:
            comps = sold_provider
        else:
            raise RuntimeError("Unsupported FLIPRADAR_ACTIVE_PRICE_PROVIDER value.")
    else:
        comps = FixtureCompAdapter()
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

        progress_store[request.scan_id] = _captured_progress(
            request,
            recognition_mode=recognition.recognition_mode,
            recognition_adapter=recognition.adapter_id,
        )

        def save_progress(progress: ScanProgressResult) -> None:
            progress_store[progress.scan_id] = progress

        def run_background_scan() -> None:
            if request.mode == "auto":
                result = _auto_mode_result(
                    request,
                    recognition_mode=recognition.recognition_mode,
                    recognition_adapter=recognition.adapter_id,
                )
                progress_store[result.scan_id] = _progress_from_scan_result(
                    result,
                    sequence=1,
                )
                return
            result = run_fixture_scan(
                request,
                frame_bytes,
                recognition=recognition,
                comps=comps,
                progress_sink=save_progress,
            )
            if result.scan_id not in progress_store:
                progress_store[result.scan_id] = _progress_from_scan_result(result)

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
            progress_store[result.scan_id] = _progress_from_scan_result(result)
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

        result = await run_in_threadpool(
            run_fixture_scan,
            request,
            frame_bytes,
            recognition=recognition,
            comps=comps,
            progress_sink=save_progress,
        )
        if result.scan_id not in progress_store:
            progress_store[result.scan_id] = _progress_from_scan_result(result)
        return result

    @app.get("/api/v1/scans/{scan_id}", response_model=ScanProgressResult)
    def scan_progress(scan_id: str) -> ScanProgressResult:
        progress = progress_store.get(scan_id)
        if progress is None:
            raise HTTPException(status_code=404, detail="Scan progress is unavailable.")
        return progress

    return app


app = create_app()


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
        recognition_mode=result.recognition_mode,
        recognition_adapter=result.recognition_adapter,
        updated_at=datetime.now(UTC).isoformat(),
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
        recognition_mode=recognition_mode,
        recognition_adapter=recognition_adapter,
        updated_at=datetime.now(UTC).isoformat(),
    )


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
        recognition_mode=recognition_mode,
        recognition_adapter=recognition_adapter,
    )
