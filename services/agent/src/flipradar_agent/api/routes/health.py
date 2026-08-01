from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.responses import Response

from flipradar_contracts import HealthResponse

from ...recognition import InMemoryFrameStaging, RecognitionPort


def register_health_routes(
    app: FastAPI,
    *,
    security_ready: bool,
    recognition: RecognitionPort,
    active_price_provider_id: str,
    staging: InMemoryFrameStaging | None,
) -> None:
    @app.get("/api/v1/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(
            status="ready" if security_ready else "not_ready",
            capabilities=[
                "live" if recognition.recognition_mode == "live" else "fixture"
            ],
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

