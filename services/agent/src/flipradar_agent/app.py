from __future__ import annotations

import re
import secrets

from fastapi import (
    FastAPI,
    Request,
)
from fastapi.responses import JSONResponse

from flipradar_contracts import (
    ScanProgressResult,
)

from .api.routes.health import register_health_routes
from .api.routes.scans import MAX_REQUEST_BYTES, register_scan_routes
from .bootstrap.providers import (
    build_provider_runtime,
    candidate_verifier_from_environment as _candidate_verifier_from_environment,
    evidence_verifier_with_selection_from_environment as _evidence_verifier_with_selection_from_environment,
    identity_normalizer_with_selection_from_environment as _identity_normalizer_with_selection_from_environment,
)
from .bootstrap.settings import load_agent_settings
from .comp import CompProviderPort
from .evidence_relevance import EvidenceRelevanceVerifierPort
from .identity import IdentityNormalizerPort
from .jobs import ScanJobStore
from .recognition import RecognitionPort
from .scan_service import ScanService
from .scan_dataset_collection_runtime import (
    ScanDatasetCollectorPort,
    scan_dataset_collector_from_settings,
)
from .subject_crop import SubjectCropService
from .verification import CandidateVerificationPort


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
    subject_crop_service: SubjectCropService | None = None,
    job_store: ScanJobStore | None = None,
    dataset_collector: ScanDatasetCollectorPort | None = None,
) -> FastAPI:
    app = FastAPI(title="FlipRadar Agent", version="0.1.0")
    settings = load_agent_settings()
    progress_store: dict[str, ScanProgressResult] = {}
    if job_store is None and settings.sqlite_persistence_enabled:
        job_store = ScanJobStore.from_environment()
    if job_store is not None:
        job_store.initialize()
        job_store.recover_interrupted()
    providers = build_provider_runtime(
        settings=settings,
        job_store=job_store,
        recognition_adapter=recognition_adapter,
        comp_adapter=comp_adapter,
        verifier_adapter=verifier_adapter,
        identity_normalizer_adapter=identity_normalizer_adapter,
        evidence_verifier_adapter=evidence_verifier_adapter,
    )
    subject_crop = subject_crop_service or SubjectCropService.from_environment()
    scan_service = ScanService(
        progress_store=progress_store,
        job_store=job_store,
        recognition=providers.recognition,
        verifier=providers.verifier,
        identity_normalizer=providers.identity_normalizer,
        evidence_verifier=providers.evidence_verifier,
        verification_routing=providers.verification_routing,
        comps=providers.comps,
        valuation_policy=providers.valuation_policy,
        provider_selection=providers.provider_selection,
        subject_crop=subject_crop,
        sold_disabled=(
            providers.active_price_provider_id not in {"none", "injected"}
            and providers.late_sold_provider is None
        ),
    )
    dataset_collector = dataset_collector or scan_dataset_collector_from_settings(
        settings
    )
    recognition = providers.recognition
    late_sold_provider = providers.late_sold_provider
    staging = providers.staging
    active_price_provider_id = providers.active_price_provider_id
    configured_token = session_token or settings.session_token
    configured_origin = allowed_extension_origin or settings.extension_origin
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

    register_health_routes(
        app,
        security_ready=security_ready,
        recognition=recognition,
        active_price_provider_id=active_price_provider_id,
        staging=staging,
    )
    register_scan_routes(
        app,
        progress_store=progress_store,
        job_store=job_store,
        scan_service=scan_service,
        recognition=recognition,
        late_sold_provider=late_sold_provider,
        dataset_collector=dataset_collector,
    )

    return app


app = create_app()
