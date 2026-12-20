from __future__ import annotations

from datetime import UTC, datetime
import logging

from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, UploadFile
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool

from flipradar_contracts import (
    DomainError,
    IdentityCorrectionRequest,
    ScanAccepted,
    ScanProgressResult,
    ScanRequest,
    ScanResult,
    WorkflowDiagnostics,
)

from ...comp import CompProviderPort
from ...jobs import FINAL_PROGRESS_STATES, DuplicateScanError, ScanJobStore
from ...recognition import RecognitionPort
from ...scan_dataset_collection_runtime import ScanDatasetCollectorPort
from ...scan_service import (
    ScanService,
    _progress_from_scan_result as service_progress_from_scan_result,
)


MAX_FRAME_BYTES = 5 * 1024 * 1024
MAX_REQUEST_BYTES = MAX_FRAME_BYTES + 256 * 1024
MAX_METADATA_BYTES = 4 * 1024
ALLOWED_FRAME_TYPES = {"image/jpeg", "image/webp"}
logger = logging.getLogger(__name__)


def register_scan_routes(
    app: FastAPI,
    *,
    progress_store: dict[str, ScanProgressResult],
    job_store: ScanJobStore | None,
    scan_service: ScanService,
    recognition: RecognitionPort,
    late_sold_provider: CompProviderPort | None,
    dataset_collector: ScanDatasetCollectorPort | None = None,
) -> None:
    def claim_scan(request: ScanRequest, status: str) -> None:
        try:
            scan_service.create_job(request, status=status)
        except DuplicateScanError as error:
            raise HTTPException(status_code=409, detail="Scan ID already exists.") from error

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

        claim_scan(request, status="captured")

        def run_background_scan() -> None:
            scan_result: ScanResult | None = None
            try:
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
                scan_result = scan_service.run_scan(
                    request,
                    frame_bytes,
                    fast_progress_for_late_sold=late_sold_provider is not None,
                    fast_evidence_refinement=True,
                )
                scan_service.refresh_ai_evidence_refinement(
                    request, has_late_sold_provider=late_sold_provider is not None
                )
                scan_service.refresh_late_sold(
                    request,
                    frame_bytes,
                    late_sold_provider=late_sold_provider,
                )
            except Exception:
                logger.exception("Background scan interrupted", extra={"scan_id": request.scan_id})
                scan_service.interrupt(request)
            finally:
                if request.mode == "manual" and dataset_collector is not None:
                    try:
                        dataset_collector.collect(
                            request=request,
                            frame_bytes=frame_bytes,
                            frame_content_type=frame.content_type or "image/jpeg",
                            seed_scan=scan_result,
                        )
                    except Exception:
                        logger.exception(
                            "UI-triggered scan dataset collection failed",
                            extra={"scan_id": request.scan_id},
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
            claim_scan(request, status="running")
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

        claim_scan(request, status="running")

        try:
            return await run_in_threadpool(scan_service.run_scan, request, frame_bytes)
        except Exception:
            scan_service.interrupt(request)
            raise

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
        if scan_progress(scan_id).state not in FINAL_PROGRESS_STATES:
            raise HTTPException(status_code=409, detail="Wait for the current scan to finish.")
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
