from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from flipradar_contracts import (
    Candidate,
    EvidenceDecision,
    PriceEvidence,
    ScanProgressResult,
    ScanResult,
    StageTiming,
)

from .real_noisy_scan_dataset import SCHEMA_VERSION, validate_dataset


VariantMode = Literal[
    "deterministic",
    "identity_ai",
    "identity_conditional_evidence_ai",
    "full_multimodal_verifier",
]


@dataclass(frozen=True)
class DatasetCaseDraftResult:
    case_path: Path
    frame_path: Path
    case_id: str


def write_scan_case_draft(
    *,
    dataset_root: Path,
    case_id: str,
    scan: ScanResult | ScanProgressResult,
    frame_bytes: bytes,
    frame_content_type: str = "image/jpeg",
    variant_mode: VariantMode = "deterministic",
    source: str = "sanitized-live-scan",
) -> DatasetCaseDraftResult:
    """Write a pending-human-label dataset case draft.

    The draft intentionally separates system output from human labels. It saves
    the captured frame as a local visual reference and records the scan result as
    a variant snapshot, but it leaves expected identity/evidence/failure labels
    empty for human review.
    """

    if not frame_bytes:
        raise ValueError("frame_bytes must not be empty")
    cases_dir = dataset_root / "cases"
    cases_dir.mkdir(parents=True, exist_ok=True)
    frame_suffix = _frame_suffix(frame_content_type)
    frame_path = cases_dir / f"{case_id}-frame{frame_suffix}"
    frame_path.write_bytes(frame_bytes)
    case = build_scan_case_draft(
        case_id=case_id,
        scan=scan,
        frame_bytes=frame_bytes,
        frame_path=frame_path.relative_to(dataset_root),
        frame_content_type=frame_content_type,
        variant_mode=variant_mode,
        source=source,
    )
    case_path = cases_dir / f"{case_id}.json"
    case_path.write_text(json.dumps(case, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    register_case_in_manifest(
        dataset_root=dataset_root,
        case_id=case_id,
        case_path=case_path,
    )
    validate_dataset(_manifest_path(dataset_root), enforce_minimum=False)
    return DatasetCaseDraftResult(
        case_path=case_path,
        frame_path=frame_path,
        case_id=case_id,
    )


def build_scan_case_draft(
    *,
    case_id: str,
    scan: ScanResult | ScanProgressResult,
    frame_bytes: bytes,
    frame_path: Path,
    frame_content_type: str,
    variant_mode: VariantMode,
    source: str,
) -> dict[str, Any]:
    active_rows = [
        _evidence_row(evidence, index=index)
        for index, evidence in enumerate(scan.evidence, start=1)
        if evidence.evidence_kind == "active_listing_proxy"
    ]
    sold_rows = [
        _evidence_row(evidence, index=index)
        for index, evidence in enumerate(scan.evidence, start=1)
        if evidence.evidence_kind == "sold_transaction"
    ]
    return {
        "schema_version": SCHEMA_VERSION,
        "case_id": case_id,
        "dataset_version": "real-noisy-scans-v1",
        "source": source,
        "captured_at": _captured_at(scan),
        "failure_categories": [],
        "label_confidence": "ambiguous",
        "review_status": "pending_human_label",
        "label_notes": "Pending human verification of exact vehicle identity, evidence labels, and failure taxonomy.",
        "visual_reference": {
            "frame_path": frame_path.as_posix(),
            "sha256": hashlib.sha256(frame_bytes).hexdigest(),
            "content_type": frame_content_type,
            "size_bytes": len(frame_bytes),
            "review_status": "pending_human_label",
        },
        "recognition": {
            "raw_candidates": [
                _candidate_row(candidate, index=index)
                for index, candidate in enumerate(scan.candidates, start=1)
            ],
            "expected_candidate": None,
        },
        "identity": {
            "expected_brand": None,
            "expected_year": None,
            "expected_casting": None,
            "expected_series": None,
            "expected_variant": None,
            "expected_pricing_keyword": None,
            "critical_tokens": [],
        },
        "evidence": {
            "active": active_rows,
            "sold": sold_rows,
            "expected_decisions": [],
        },
        "valuation": {
            "eligible": scan.valuation is not None,
            "expected_evidence_kind": (
                scan.valuation.evidence_kind if scan.valuation is not None else None
            ),
        },
        "variant_snapshots": [
            variant_snapshot_from_scan(scan=scan, mode=variant_mode),
        ],
    }


def variant_snapshot_from_scan(
    *,
    scan: ScanResult | ScanProgressResult,
    mode: VariantMode,
) -> dict[str, Any]:
    diagnostics = scan.diagnostics
    evidence = scan.evidence
    active_count = sum(1 for item in evidence if item.evidence_kind == "active_listing_proxy")
    sold_count = sum(1 for item in evidence if item.evidence_kind == "sold_transaction")
    return {
        "mode": mode,
        "variant_id": mode,
        "status": getattr(scan, "status", getattr(scan, "state", "unknown")),
        "candidate_count": len(scan.candidates),
        "selected_candidate_name": (
            diagnostics.selected_candidate_name if diagnostics is not None else None
        ),
        "selected_pricing_keyword": (
            diagnostics.selected_pricing_keyword if diagnostics is not None else None
        ),
        "identity_provider": (
            diagnostics.effective_identity_provider
            if diagnostics is not None
            else None
        ),
        "evidence_verifier_provider": (
            diagnostics.effective_evidence_verifier_provider
            if diagnostics is not None
            else None
        ),
        "candidate_verifier_provider": (
            diagnostics.effective_verifier_provider if diagnostics is not None else None
        ),
        "active_evidence_count": active_count,
        "sold_evidence_count": sold_count,
        "evidence_decision_count": len(scan.evidence_decisions or []),
        "valuation_evidence_kind": (
            scan.valuation.evidence_kind if scan.valuation is not None else None
        ),
        "valuation_available": scan.valuation is not None,
        "error_code": scan.error.code if scan.error is not None else None,
        "warnings": list(scan.warnings or []),
        "timings_ms": _timings(scan.timings),
    }


def _candidate_row(candidate: Candidate, *, index: int) -> dict[str, Any]:
    return {
        "candidate_id": candidate.item_id,
        "rank": index,
        "display_name": candidate.display_name,
        "confidence": candidate.confidence,
        "source": "recognition-provider",
    }


def _evidence_row(evidence: PriceEvidence, *, index: int) -> dict[str, Any]:
    return {
        "evidence_id": evidence.provider_item_ref or f"evidence-{index}",
        "title": evidence.source_title or evidence.provider_item_ref,
        "amount": evidence.amount.amount,
        "currency": evidence.amount.currency,
        "source": evidence.source,
        "evidence_kind": evidence.evidence_kind,
        "provider_rank": index,
    }


def _timings(timings: list[StageTiming]) -> dict[str, int]:
    return {timing.stage: timing.duration_ms for timing in timings}


def _captured_at(scan: ScanResult | ScanProgressResult) -> str:
    if isinstance(scan, ScanProgressResult):
        return scan.updated_at
    return ""


def _frame_suffix(content_type: str) -> str:
    if content_type == "image/webp":
        return ".webp"
    if content_type == "image/png":
        return ".png"
    if content_type == "image/jpeg":
        return ".jpg"
    raise ValueError("unsupported frame_content_type")


def _manifest_path(dataset_root: Path) -> Path:
    manifest = dataset_root / "manifest.json"
    if not manifest.exists():
        raise FileNotFoundError(f"dataset manifest not found: {manifest}")
    return manifest


def register_case_in_manifest(
    *,
    dataset_root: Path,
    case_id: str,
    case_path: Path,
) -> None:
    manifest_path = _manifest_path(dataset_root)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    cases = manifest.setdefault("cases", [])
    if not isinstance(cases, list):
        raise ValueError("manifest cases must be an array")
    relative_path = case_path.relative_to(dataset_root).as_posix()
    for entry in cases:
        if entry == relative_path:
            break
        if isinstance(entry, dict) and (
            entry.get("path") == relative_path or entry.get("case_id") == case_id
        ):
            break
    else:
        cases.append({"case_id": case_id, "path": relative_path})
        manifest_path.write_text(
            json.dumps(manifest, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )


def _load_scan(path: Path) -> ScanResult | ScanProgressResult:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if "state" in raw:
        return ScanProgressResult.model_validate(raw)
    return ScanResult.model_validate(raw)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create a pending-human-label real noisy scan dataset case draft."
    )
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--case-id", required=True)
    parser.add_argument("--scan-json", type=Path, required=True)
    parser.add_argument("--frame", type=Path, required=True)
    parser.add_argument("--frame-content-type", default="image/jpeg")
    parser.add_argument(
        "--variant-mode",
        choices=[
            "deterministic",
            "identity_ai",
            "identity_conditional_evidence_ai",
            "full_multimodal_verifier",
        ],
        default="deterministic",
    )
    arguments = parser.parse_args()
    result = write_scan_case_draft(
        dataset_root=arguments.dataset_root,
        case_id=arguments.case_id,
        scan=_load_scan(arguments.scan_json),
        frame_bytes=arguments.frame.read_bytes(),
        frame_content_type=arguments.frame_content_type,
        variant_mode=arguments.variant_mode,
    )
    print(
        json.dumps(
            {
                "case_id": result.case_id,
                "case_path": str(result.case_path),
                "frame_path": str(result.frame_path),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
