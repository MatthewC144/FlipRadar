from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from flipradar_contracts import ScanProgressResult, ScanRequest, ScanResult

from .bootstrap.settings import AgentSettings
from .layered_scan_collection import (
    LayeredScanCollectionResult,
    collect_layered_scan_case_draft,
    layered_ports_from_environment,
)
from .recognition import CONFIRMATION_THRESHOLD, RecognitionResult


class ScanDatasetCollectorPort(Protocol):
    """Optional dev-only collector triggered by UI scan events."""

    def collect(
        self,
        *,
        request: ScanRequest,
        frame_bytes: bytes,
        frame_content_type: str,
        seed_scan: ScanResult | ScanProgressResult | None = None,
    ) -> LayeredScanCollectionResult:
        ...


@dataclass(frozen=True)
class LayeredScanDatasetCollector:
    """Collect deterministic + AI variant snapshots from one UI-triggered frame.

    This collector is intentionally gated by environment configuration. It is for
    local dataset collection/evaluation only and should remain disabled in the
    production-oriented scan path.
    """

    dataset_root: Path
    settings: AgentSettings
    case_id_prefix: str = "ui-scan"

    def collect(
        self,
        *,
        request: ScanRequest,
        frame_bytes: bytes,
        frame_content_type: str,
        seed_scan: ScanResult | ScanProgressResult | None = None,
    ) -> LayeredScanCollectionResult:
        ports = layered_ports_from_environment(self.settings)
        return collect_layered_scan_case_draft(
            dataset_root=self.dataset_root,
            case_id=dataset_case_id_for_scan(
                request.scan_id,
                prefix=self.case_id_prefix,
            ),
            request=request,
            frame_bytes=frame_bytes,
            frame_content_type=frame_content_type,
            ports=ports,
            recognition_result=(
                recognition_result_from_scan(
                    seed_scan,
                    fallback_adapter_id=ports.recognition.adapter_id,
                )
                if seed_scan is not None
                else None
            ),
        )


def scan_dataset_collector_from_settings(
    settings: AgentSettings,
) -> ScanDatasetCollectorPort | None:
    if not settings.scan_dataset_collection_enabled:
        return None
    return LayeredScanDatasetCollector(
        dataset_root=Path(settings.scan_dataset_collection_root),
        settings=settings,
    )


def dataset_case_id_for_scan(scan_id: str, *, prefix: str = "ui-scan") -> str:
    safe_scan_id = re.sub(r"[^A-Za-z0-9_.-]+", "-", scan_id).strip("-._")
    if not safe_scan_id:
        safe_scan_id = "unknown"
    return f"{prefix}-{safe_scan_id}"[:140]


def recognition_result_from_scan(
    scan: ScanResult | ScanProgressResult,
    *,
    fallback_adapter_id: str,
) -> RecognitionResult:
    candidates = tuple(scan.candidates)
    top_confidence = max((candidate.confidence for candidate in candidates), default=0.0)
    return RecognitionResult(
        candidates=candidates,
        disposition=(
            "unsupported"
            if not candidates
            else "confirmed"
            if top_confidence >= CONFIRMATION_THRESHOLD
            else "uncertain"
        ),
        recognition_mode=scan.recognition_mode,
        adapter_id=f"{scan.recognition_adapter or fallback_adapter_id}:seeded-ui-scan",
        artifact_id=None,
        artifact_sha256=None,
    )
