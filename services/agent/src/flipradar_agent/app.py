from __future__ import annotations

import os
import re
import secrets

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import Response, JSONResponse
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool

from flipradar_contracts import (
    DomainError,
    HealthResponse,
    ScanRequest,
    ScanResult,
)

from .apify import ApifyCredentials, ApifySoldListingsAdapter
from .comp import CompProviderPort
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
    elif os.getenv("FLIPRADAR_RECOGNITION_PROVIDER") in {None, "", "demo"}:
        recognition = DeterministicDemoRecognitionAdapter()
    else:
        raise RuntimeError("Unsupported FLIPRADAR_RECOGNITION_PROVIDER value.")
    if comp_adapter is not None:
        comps = comp_adapter
    elif recognition.recognition_mode == "live":
        comps = ApifySoldListingsAdapter(ApifyCredentials.from_environment())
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
        if request.url.path != "/api/v1/scans":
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
        if request.headers.get("origin") != configured_origin:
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
                recognition_mode=recognition.recognition_mode,
                recognition_adapter=recognition.adapter_id,
            )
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
        return await run_in_threadpool(
            run_fixture_scan,
            request,
            frame_bytes,
            recognition=recognition,
            comps=comps,
        )

    return app


app = create_app()
