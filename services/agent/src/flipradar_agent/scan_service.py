from __future__ import annotations

import hashlib
import json
from threading import RLock
from time import monotonic

from flipradar_contracts import (
    DomainError,
    EvidenceDecision,
    Money,
    PriceEvidence,
    PricingQueryPlan,
    ProductIdentity,
    ScanProgressResult,
    ScanRequest,
    ScanResult,
    StageTiming,
    WorkflowDiagnostics,
)

from .ai_observability import ai_trace_context
from .background_operations import (
    BackgroundOperationStore,
    BackgroundWriteValidationResult,
    background_operation_from_progress,
)
from .comp import CompProviderPort
from .comp import canonical_comp_keyword
from .evidence_relevance import (
    ConditionalEvidenceRelevanceVerifier,
    EvidenceRelevanceVerifierPort,
)
from .graph import run_scan
from .identity import (
    DeterministicIdentityNormalizer,
    IdentityNormalizerPort,
    assess_pricing_identity,
    build_pricing_query_plan,
)
from .jobs import FINAL_PROGRESS_STATES, DuplicateScanError, ScanJobStore, interrupted_progress
from .recognition import RecognitionPort
from .subject_crop import SubjectCropService
from .valuation import ValuationPolicy
from .verification import (
    CandidateVerificationPort,
    CandidateVerificationRoutingConfig,
)
from .workflow.background_updates import build_background_progress_update
from .workflow.background_updates import evaluate_background_valuation
from .workflow.progress import FAST_PROGRESS_TERMINAL_DOWNGRADE_STATES
from .workflow.progress import captured_progress as workflow_captured_progress
from .workflow.progress import progress_trace_summary
from .workflow.progress import late_sold_sequence
from .workflow.progress import now_iso as _now
from .workflow.progress import progress_from_scan_result as workflow_progress_from_scan_result
from .workflow.progress import stage_timing as _stage_timing
from .workflow.diagnostics import append_unique_risk_flags
from .workflow.diagnostics import comp_provider_diagnostics
from .workflow.diagnostics import evidence_diagnostics_summary
from .workflow.diagnostics import evidence_diagnostics_update
from .workflow.diagnostics import provider_cache_state
from .workflow.pricing import LATE_SOLD_BELOW_THRESHOLDS_WARNING
from .workflow.pricing import LATE_SOLD_STILL_UNAVAILABLE_WARNING
from .workflow.pricing import ai_refinement_retained_outcome
from .workflow.pricing import ai_refinement_success_outcome
from .workflow.pricing import ai_refinement_valuation_failed_outcome
from .workflow.pricing import background_pricing_error
from .workflow.pricing import evidence_verification_error, verify_evidence_relevance
from .workflow.pricing import identity_correction_repricing_failed_outcome
from .workflow.pricing import identity_correction_success_outcome
from .workflow.pricing import identity_correction_valuation_failed_outcome
from .workflow.pricing import late_sold_success_warnings
from .workflow.pricing import retrieve_comp_evidence


class ScanService:
    """Shared scan orchestration for sync and async API routes."""

    def __init__(
        self,
        *,
        progress_store: dict[str, ScanProgressResult],
        job_store: ScanJobStore | None,
        recognition: RecognitionPort,
        verifier: CandidateVerificationPort,
        identity_normalizer: IdentityNormalizerPort,
        evidence_verifier: EvidenceRelevanceVerifierPort,
        verification_routing: CandidateVerificationRoutingConfig,
        comps: CompProviderPort,
        valuation_policy: ValuationPolicy,
        provider_selection: dict[str, str | None],
        subject_crop: SubjectCropService | None = None,
        background_operation_store: BackgroundOperationStore | None = None,
        sold_disabled: bool = False,
    ) -> None:
        self.sold_disabled = sold_disabled
        self._commit_lock = RLock()
        self.progress_store = progress_store
        self.job_store = job_store
        self.recognition = recognition
        self.verifier = verifier
        self.identity_normalizer = identity_normalizer
        self.evidence_verifier = evidence_verifier
        self.verification_routing = verification_routing
        self.comps = comps
        self.valuation_policy = valuation_policy
        self.provider_selection = provider_selection
        self.subject_crop = subject_crop or SubjectCropService.disabled()
        self.background_operation_store = background_operation_store or (
            BackgroundOperationStore(job_store.storage)
            if job_store is not None
            else None
        )

    def create_job(self, request: ScanRequest, *, status: str) -> None:
        with self._commit_lock:
            if request.scan_id in self.progress_store:
                raise DuplicateScanError(request.scan_id)
            if self.job_store is not None:
                self.job_store.create_job(
                    request,
                    recognition_mode=self.recognition.recognition_mode,
                    recognition_adapter=self.recognition.adapter_id,
                    status=status,
                )
            self.capture(request)

    def save_progress(
        self, progress: ScanProgressResult, *, parent: ScanProgressResult | None = None
    ) -> bool:
        # The local agent has one worker. Never hold this lock during provider I/O.
        with self._commit_lock:
            if parent is not None and self._latest_progress(progress.scan_id) != parent:
                return False
            if self.job_store is not None and not self.job_store.save_progress(
                progress, expected_sequence=parent.sequence if parent else None
            ):
                self.progress_store.pop(progress.scan_id, None)
                return False
            self.progress_store[progress.scan_id] = progress
            if len(self.progress_store) > 256:
                oldest = next((
                    key for key, item in self.progress_store.items()
                    if item.state in FINAL_PROGRESS_STATES and key != progress.scan_id
                ), None)
                if oldest is not None:
                    del self.progress_store[oldest]
            return True

    def interrupt(self, request: ScanRequest) -> None:
        current = self._latest_progress(request.scan_id)
        if current is None or current.state in FINAL_PROGRESS_STATES:
            return
        self.save_progress(interrupted_progress(
            scan_id=request.scan_id,
            execution_mode=request.execution_mode,
            recognition_mode=self.recognition.recognition_mode,
            recognition_adapter=self.recognition.adapter_id,
            previous_sequence=current.sequence,
        ), parent=current)

    def _commit_background(
        self, current: ScanProgressResult, progress: ScanProgressResult, operation_id: str | None
    ) -> ScanProgressResult:
        if self.save_progress(progress, parent=current):
            self.complete_background_operation(operation_id)
            return progress
        self.reject_stale_background_operation(
            operation_id=operation_id,
            validation=BackgroundWriteValidationResult(False, "parent_snapshot_changed"),
        )
        return self._latest_progress(current.scan_id) or current

    def save_background_progress_update(
        self,
        current: ScanProgressResult,
        *,
        state: str,
        emitted_by: str,
        state_reason: str,
        timings: list[StageTiming],
        extra: dict[str, object],
        sequence: int | None = None,
        operation_id: str | None = None,
        sold_pending: bool = False,
    ) -> ScanProgressResult:
        if sold_pending:
            state = "fast_priced" if extra.get("valuation", current.valuation) else "verification_pending"
        progress = build_background_progress_update(
            current,
            state=state,
            emitted_by=emitted_by,
            state_reason=state_reason,
            timings=timings,
            sequence=sequence,
            extra={**extra, "state": state},
        )
        return self._commit_background(current, progress, operation_id)

    def save_fast_progress(
        self,
        progress: ScanProgressResult,
        *,
        has_late_sold_provider: bool,
        refine_evidence: bool = False,
    ) -> None:
        sold_pending = has_late_sold_provider and _can_refresh_sold(progress)
        ai_pending = refine_evidence and bool(progress.evidence) and progress.error is None
        updates = {}
        if sold_pending or self.sold_disabled:
            diagnostics = progress.diagnostics or WorkflowDiagnostics()
            updates["diagnostics"] = diagnostics.model_copy(
                update={"sold_lookup_status": "pending" if sold_pending else "disabled"}
            )
        if (sold_pending or ai_pending) and progress.state in FAST_PROGRESS_TERMINAL_DOWNGRADE_STATES:
            state = "fast_priced" if progress.valuation else "verification_pending"
            updates.update(
                state=state,
                trace_summary=progress_trace_summary(state=state, emitted_by="scan_service"),
                updated_at=_now(),
            )
        self.save_progress(progress.model_copy(update=updates))

    def capture(self, request: ScanRequest) -> ScanProgressResult:
        captured = _captured_progress(
            request,
            recognition_mode=self.recognition.recognition_mode,
            recognition_adapter=self.recognition.adapter_id,
            provider_selection=self.provider_selection,
        )
        self.save_progress(captured)
        return captured

    def begin_background_operation(
        self,
        *,
        operation_id: str,
        operation_type: str,
        current: ScanProgressResult,
        metadata: dict[str, object] | None = None,
    ) -> str | None:
        if self.background_operation_store is None:
            return None
        operation = background_operation_from_progress(
            operation_id=operation_id,
            operation_type=operation_type,
            progress=current,
            metadata=metadata,
        )
        if (
            operation.identity_version_key is None
            or operation.pricing_query_fingerprint is None
        ):
            return None
        try:
            self.background_operation_store.start(operation)
        except Exception:
            return None
        return operation_id

    def complete_background_operation(self, operation_id: str | None) -> None:
        if operation_id is None or self.background_operation_store is None:
            return
        try:
            self.background_operation_store.complete(operation_id)
        except Exception:
            return

    def background_write_is_stale(
        self,
        *,
        operation_id: str | None,
        original: ScanProgressResult,
    ) -> bool:
        if operation_id is None or self.background_operation_store is None:
            return self._has_stale_pricing_context(original.scan_id, original)
        latest = self._latest_progress(original.scan_id)
        try:
            validation = self.background_operation_store.validate_before_write(
                operation_id=operation_id,
                current=latest,
            )
        except Exception:
            return self._has_stale_pricing_context(original.scan_id, original)
        if validation.accepted:
            return False
        self.reject_stale_background_operation(
            operation_id,
            validation=validation,
        )
        return True

    def reject_stale_background_operation(
        self,
        operation_id: str | None,
        *,
        validation: BackgroundWriteValidationResult,
    ) -> None:
        if operation_id is None or self.background_operation_store is None:
            return
        try:
            self.background_operation_store.reject_stale(
                operation_id,
                reason_code=validation.reason_code or "background_result_stale",
            )
        except Exception:
            return

    def _latest_progress(self, scan_id: str) -> ScanProgressResult | None:
        latest = self.progress_store.get(scan_id)
        if latest is None and self.job_store is not None:
            latest = self.job_store.get_progress(scan_id)
        return latest

    def run_scan(
        self,
        request: ScanRequest,
        frame_bytes: bytes,
        *,
        fast_progress_for_late_sold: bool = False,
        fast_evidence_refinement: bool = False,
    ) -> ScanResult:
        crop_result = self.subject_crop.crop(frame_bytes)
        frame_for_scan = crop_result.frame_bytes
        crop_timing = StageTiming(
            stage="subject_crop",
            duration_ms=crop_result.duration_ms,
            status=(
                "success"
                if crop_result.status == "success"
                else "skipped"
                if crop_result.status == "skipped"
                else "error"
            ),
        )
        crop_warnings = [crop_result.warning] if crop_result.warning else []

        def progress_sink(progress: ScanProgressResult) -> None:
            progress = progress.model_copy(
                update={
                    "warnings": list(
                        dict.fromkeys([*crop_warnings, *progress.warnings])
                    ),
                    "timings": [crop_timing, *progress.timings],
                }
            )
            self.save_fast_progress(
                progress,
                has_late_sold_provider=fast_progress_for_late_sold,
                refine_evidence=fast_evidence_refinement and isinstance(
                    self.evidence_verifier, ConditionalEvidenceRelevanceVerifier
                ),
            )

        result = run_scan(
            request,
            frame_for_scan,
            recognition=self.recognition,
            verifier=self.verifier,
            identity_normalizer=self.identity_normalizer,
            evidence_verifier=(
                self.evidence_verifier.baseline_verifier
                if fast_evidence_refinement
                and isinstance(
                    self.evidence_verifier,
                    ConditionalEvidenceRelevanceVerifier,
                )
                else self.evidence_verifier
            ),
            verification_routing=self.verification_routing,
            comps=self.comps,
            valuation=self.valuation_policy,
            progress_sink=progress_sink,
            provider_selection=self.provider_selection,
        )
        result = result.model_copy(
            update={
                "warnings": list(dict.fromkeys([*crop_warnings, *result.warnings])),
                "timings": [crop_timing, *result.timings],
            }
        )
        if self.sold_disabled and result.diagnostics:
            result = result.model_copy(update={
                "diagnostics": result.diagnostics.model_copy(update={"sold_lookup_status": "disabled"})
            })
        if result.scan_id not in self.progress_store:
            self.save_progress(_progress_from_scan_result(result))
        return result

    def refresh_ai_evidence_refinement(
        self, request: ScanRequest, *, has_late_sold_provider: bool = False,
    ) -> None:
        if not isinstance(
            self.evidence_verifier,
            ConditionalEvidenceRelevanceVerifier,
        ):
            return
        current = self.progress_store.get(request.scan_id)
        if current is None and self.job_store is not None:
            current = self.job_store.get_progress(request.scan_id)
        if current is None or not current.evidence or current.error is not None:
            return

        operation_id = self.begin_background_operation(
            operation_id=f"ai-evidence-refinement:{request.scan_id}:{current.sequence}",
            operation_type="ai_evidence_refinement",
            current=current,
            metadata={"evidence_count": len(current.evidence)},
        )
        normalized_identity = (
            current.pricing_query_plan.primary_query
            if current.pricing_query_plan is not None
            else None
        )
        started = monotonic()
        with ai_trace_context(scan_id=request.scan_id, operation_id=operation_id):
            refined_selection = verify_evidence_relevance(
                normalized_identity=normalized_identity,
                evidence=current.evidence,
                verifier=self.evidence_verifier,
                existing_warnings=current.warnings,
            )
        verify_timing = _stage_timing(
            "verify_evidence_relevance", started, refined_selection.timing_status
        )
        if self.background_write_is_stale(operation_id=operation_id, original=current):
            return
        if refined_selection.timing_status == "error":
            self.save_background_progress_update(
                current,
                state="degraded",
                emitted_by="ai_refinement",
                state_reason="scan_degraded",
                timings=[verify_timing],
                extra={
                    "error": evidence_verification_error(),
                    "evidence": [],
                    "valuation": None,
                    "evidence_decisions": refined_selection.evidence_decisions,
                    "warnings": refined_selection.warnings,
                    "diagnostics": _refinement_diagnostics(
                        current,
                        evidence=[],
                        evidence_decisions=refined_selection.evidence_decisions,
                        verifier_provider=refined_selection.relevance.provider_id,
                        provider_state="degraded",
                        risk_flag="ai_evidence_refinement_failed",
                    ),
                },
                operation_id=operation_id,
            )
            return
        refined_evidence = refined_selection.evidence
        refined_decisions = refined_selection.evidence_decisions
        if _same_evidence_refs(refined_evidence, current.evidence):
            if self.background_write_is_stale(
                operation_id=operation_id,
                original=current,
            ):
                return
            outcome = ai_refinement_retained_outcome(
                current_state=current.state,
                existing_warnings=current.warnings,
            )
            self.save_background_progress_update(
                current,
                state=outcome.state,
                sold_pending=has_late_sold_provider,
                emitted_by="ai_refinement",
                state_reason=outcome.state_reason,
                timings=[verify_timing],
                extra={
                    "evidence_decisions": refined_decisions,
                    "warnings": outcome.warnings,
                    "diagnostics": _refinement_diagnostics(
                        current,
                        evidence=refined_evidence,
                        evidence_decisions=refined_decisions,
                        verifier_provider=refined_selection.relevance.provider_id,
                        provider_state=outcome.provider_state,
                    )
                },
                operation_id=operation_id,
            )
            return

        valuation_attempt = evaluate_background_valuation(
            policy=self.valuation_policy,
            evidence=refined_evidence,
            identification_confidence=current.candidates[0].confidence,
            contemplated_bid=request.contemplated_bid,
        )
        if valuation_attempt.error is not None:
            if self.background_write_is_stale(
                operation_id=operation_id,
                original=current,
            ):
                return
            outcome = ai_refinement_valuation_failed_outcome(
                existing_warnings=current.warnings,
            )
            self.save_background_progress_update(
                current,
                state=outcome.state,
                sold_pending=has_late_sold_provider,
                emitted_by="ai_refinement",
                state_reason=outcome.state_reason,
                timings=[
                    verify_timing,
                    valuation_attempt.timing,
                ],
                extra={
                    "evidence": refined_evidence,
                    "evidence_decisions": refined_decisions,
                    "valuation": None,
                    "error": background_pricing_error(valuation_attempt.error),
                    "warnings": outcome.warnings,
                    "diagnostics": _refinement_diagnostics(
                        current,
                        evidence=refined_evidence,
                        evidence_decisions=refined_decisions,
                        verifier_provider=refined_selection.relevance.provider_id,
                        provider_state=outcome.provider_state,
                        risk_flag=outcome.risk_flag,
                    )
                },
                operation_id=operation_id,
            )
            return
        assert valuation_attempt.valuation is not None

        outcome = ai_refinement_success_outcome(
            existing_warnings=current.warnings,
            result=valuation_attempt.valuation,
        )
        if self.background_write_is_stale(
            operation_id=operation_id,
            original=current,
        ):
            return
        self.save_background_progress_update(
            current,
            state=outcome.state,
            sold_pending=has_late_sold_provider,
            emitted_by="ai_refinement",
            state_reason=outcome.state_reason,
            timings=[verify_timing, valuation_attempt.timing],
            extra={
                "state": outcome.state,
                "evidence": refined_evidence,
                "evidence_decisions": refined_decisions,
                "valuation": valuation_attempt.valuation,
                "error": None,
                "warnings": outcome.warnings,
                "diagnostics": _refinement_diagnostics(
                    current,
                    evidence=refined_evidence,
                    evidence_decisions=refined_decisions,
                    verifier_provider=refined_selection.relevance.provider_id,
                    provider_state=outcome.provider_state,
                    risk_flag=outcome.risk_flag,
                )
            },
            operation_id=operation_id,
        )

    def refresh_late_sold(
        self,
        request: ScanRequest,
        frame_bytes: bytes,
        *,
        late_sold_provider: CompProviderPort | None,
    ) -> None:
        if late_sold_provider is None:
            return
        current = self.progress_store.get(request.scan_id)
        if current is None or not _can_refresh_sold(current):
            return

        operation_id = self.begin_background_operation(
            operation_id=f"late-sold-refresh:{request.scan_id}:{current.sequence}",
            operation_type="late_sold_refresh",
            current=current,
            metadata={"provider_id": late_sold_provider.adapter_id},
        )
        started = monotonic()
        try:
            sold_evidence = retrieve_comp_evidence(
                provider=late_sold_provider,
                frame=frame_bytes,
                candidate=current.candidates[0],
                normalization=None,
                normalizer=self.identity_normalizer,
                query_plan=current.pricing_query_plan,
            )
        except Exception as error:
            if self.background_write_is_stale(
                operation_id=operation_id,
                original=current,
            ):
                return
            timing = _stage_timing("retrieve_comps", started, "error")
            warnings = list(current.warnings)
            if current.valuation is not None:
                failure = None
                warnings.append(LATE_SOLD_STILL_UNAVAILABLE_WARNING)
            elif _has_active_evidence(current):
                failure = current.error or _insufficient_active_evidence_error()
                warnings.append(_late_sold_unavailable_warning(error))
            else:
                failure = background_pricing_error(error)
            self.save_background_progress_update(
                current,
                state="degraded" if failure else "completed",
                emitted_by="late_sold_refresh",
                state_reason="late_sold_unavailable",
                timings=[timing],
                sequence=late_sold_sequence(current.sequence),
                extra={
                    "error": failure,
                    "warnings": warnings,
                    "diagnostics": _late_sold_diagnostics(
                        current,
                        provider=late_sold_provider,
                        provider_state="degraded",
                        sold_status="failed",
                    ),
                },
                operation_id=operation_id,
            )
            return

        timings = [_stage_timing("retrieve_comps", started, "success")]
        if self.background_write_is_stale(operation_id=operation_id, original=current):
            return
        verify_started = monotonic()
        selection = verify_evidence_relevance(
            normalized_identity=(
                current.pricing_query_plan.primary_query if current.pricing_query_plan else None
            ),
            evidence=sold_evidence,
            verifier=self.evidence_verifier,
            existing_warnings=current.warnings,
        )
        timings.append(_stage_timing(
            "verify_evidence_relevance", verify_started, selection.timing_status
        ))
        decisions = [*(current.evidence_decisions or []), *selection.evidence_decisions]
        combined = _merge_evidence(current.evidence, selection.evidence)
        cache_warning = _late_sold_cache_warning(late_sold_provider)
        warnings = list(selection.warnings)
        sold_status = "review" if sold_evidence else "unavailable"
        valuation = current.valuation
        if selection.timing_status == "error":
            failure = evidence_verification_error()
            sold_status = "failed"
        else:
            attempt = evaluate_background_valuation(
                policy=self.valuation_policy,
                evidence=combined,
                identification_confidence=current.candidates[0].confidence,
                contemplated_bid=request.contemplated_bid,
            )
            timings.append(attempt.timing)
            if attempt.error is not None:
                failure = background_pricing_error(attempt.error)
                if valuation is not None:
                    warnings.append(LATE_SOLD_BELOW_THRESHOLDS_WARNING)
            else:
                failure = None
                valuation = attempt.valuation
                assert valuation is not None
                if valuation.evidence_kind == "sold_transaction":
                    sold_status = "available"
                warnings = late_sold_success_warnings(
                    existing_warnings=warnings, result=valuation
                )
        if cache_warning:
            warnings.append(cache_warning)
        self.save_background_progress_update(
            current,
            state="completed" if valuation else "degraded",
            emitted_by="late_sold_refresh",
            state_reason=(
                "late_sold_completed" if sold_status == "available" else "late_sold_unavailable"
            ),
            timings=timings,
            sequence=late_sold_sequence(current.sequence),
            extra={
                "evidence": combined,
                "evidence_decisions": decisions,
                "valuation": valuation,
                "error": None if valuation else failure,
                "warnings": warnings,
                "diagnostics": _late_sold_diagnostics(
                    current,
                    evidence=combined,
                    decisions=decisions,
                    provider=late_sold_provider,
                    provider_state="degraded" if failure else "valued",
                    sold_status=sold_status,
                ),
            },
            operation_id=operation_id,
        )

    def _has_stale_pricing_context(
        self,
        scan_id: str,
        original: ScanProgressResult,
    ) -> bool:
        latest = self.progress_store.get(scan_id)
        if latest is None and self.job_store is not None:
            latest = self.job_store.get_progress(scan_id)
        if latest is None:
            return False
        if latest.sequence < original.sequence:
            return False
        return _pricing_context_signature(latest) != _pricing_context_signature(original)

    def apply_identity_correction(
        self,
        *,
        scan_id: str,
        product_identity: ProductIdentity,
        contemplated_bid: Money | None = None,
    ) -> ScanProgressResult:
        current = self.progress_store.get(scan_id)
        if current is None and self.job_store is not None:
            current = self.job_store.get_progress(scan_id)
        if current is None:
            raise KeyError(scan_id)
        if not current.candidates:
            raise ValueError("Identity correction requires an existing candidate.")

        query_plan = build_pricing_query_plan(product_identity)
        if current.recognition_mode == "live":
            query = query_plan.primary_query
            corrected = current.candidates[0].model_copy(update={"display_name": query})
            gate = assess_pricing_identity(
                candidate=corrected,
                normalization=DeterministicIdentityNormalizer().normalize(query),
                identity=product_identity,
                query_plan=query_plan,
                candidates=[corrected],
            )
            if not gate.pricing_allowed:
                raise ValueError(gate.message)
        operation_id = self.begin_background_operation(
            operation_id=(
                f"identity-correction:{scan_id}:{current.sequence}:"
                f"{_short_hash(query_plan.primary_query)}"
            ),
            operation_type="identity_correction",
            current=current,
            metadata={"target_query": query_plan.primary_query},
        )
        retrieve_started = monotonic()
        try:
            evidence = retrieve_comp_evidence(
                provider=self.comps,
                frame=b"",
                candidate=current.candidates[0],
                normalization=None,
                normalizer=self.identity_normalizer,
                query_plan=query_plan,
            )
            retrieve_timing = _stage_timing("retrieve_comps", retrieve_started, "success")
        except Exception as error:
            if self.background_write_is_stale(
                operation_id=operation_id,
                original=current,
            ):
                return self._latest_progress(scan_id) or current
            retrieve_timing = _stage_timing("retrieve_comps", retrieve_started, "error")
            outcome = identity_correction_repricing_failed_outcome(current.warnings)
            progress = self.save_background_progress_update(
                current,
                state=outcome.state,
                emitted_by="identity_correction",
                state_reason=outcome.state_reason,
                timings=[retrieve_timing],
                extra={
                    "state": outcome.state,
                    "product_identity": product_identity,
                    "pricing_query_plan": query_plan,
                    "evidence": [],
                    "evidence_decisions": [],
                    "valuation": None,
                    "error": background_pricing_error(error),
                    "warnings": outcome.warnings,
                    "diagnostics": _correction_diagnostics(
                        current,
                        product_identity=product_identity,
                        query_plan=query_plan,
                        evidence=[],
                        evidence_decisions=[],
                        provider_state=outcome.provider_state,
                    ),
                },
                operation_id=operation_id,
            )
            return progress

        verify_started = monotonic()
        relevance_selection = verify_evidence_relevance(
            normalized_identity=query_plan.primary_query,
            evidence=evidence,
            verifier=self.evidence_verifier,
            existing_warnings=current.warnings,
        )
        accepted_evidence = relevance_selection.evidence
        evidence_decisions = relevance_selection.evidence_decisions
        verify_timing = _stage_timing(
            "verify_evidence_relevance",
            verify_started,
            relevance_selection.timing_status,
        )
        if relevance_selection.timing_status == "error":
            if self.background_write_is_stale(operation_id=operation_id, original=current):
                return self._latest_progress(scan_id) or current
            return self.save_background_progress_update(
                current,
                state="degraded",
                emitted_by="identity_correction",
                state_reason="scan_degraded",
                timings=[retrieve_timing, verify_timing],
                extra={
                    "product_identity": product_identity,
                    "pricing_query_plan": query_plan,
                    "error": evidence_verification_error(),
                    "evidence": [],
                    "valuation": None,
                    "evidence_decisions": evidence_decisions,
                    "warnings": relevance_selection.warnings,
                    "diagnostics": _correction_diagnostics(
                        current,
                        product_identity=product_identity,
                        query_plan=query_plan,
                        evidence=[],
                        evidence_decisions=evidence_decisions,
                        provider_state="degraded",
                    ),
                },
                operation_id=operation_id,
            )

        valuation_attempt = evaluate_background_valuation(
            policy=self.valuation_policy,
            evidence=accepted_evidence,
            identification_confidence=current.candidates[0].confidence,
            contemplated_bid=contemplated_bid,
        )
        if valuation_attempt.error is None:
            if self.background_write_is_stale(
                operation_id=operation_id,
                original=current,
            ):
                return self._latest_progress(scan_id) or current
            assert valuation_attempt.valuation is not None
            outcome = identity_correction_success_outcome(
                existing_warnings=current.warnings,
                result=valuation_attempt.valuation,
            )
            progress = self.save_background_progress_update(
                current,
                state=outcome.state,
                emitted_by="identity_correction",
                state_reason=outcome.state_reason,
                timings=[
                    retrieve_timing,
                    verify_timing,
                    valuation_attempt.timing,
                ],
                extra={
                    "state": outcome.state,
                    "product_identity": product_identity,
                    "pricing_query_plan": query_plan,
                    "evidence": accepted_evidence,
                    "evidence_decisions": evidence_decisions,
                    "valuation": valuation_attempt.valuation,
                    "error": None,
                    "warnings": outcome.warnings,
                    "diagnostics": _correction_diagnostics(
                        current,
                        product_identity=product_identity,
                        query_plan=query_plan,
                        evidence=accepted_evidence,
                        evidence_decisions=evidence_decisions,
                        provider_state=outcome.provider_state,
                    ),
                },
                operation_id=operation_id,
            )
            return progress
        else:
            if self.background_write_is_stale(
                operation_id=operation_id,
                original=current,
            ):
                return self._latest_progress(scan_id) or current
            outcome = identity_correction_valuation_failed_outcome(current.warnings)
            progress = self.save_background_progress_update(
                current,
                state=outcome.state,
                emitted_by="identity_correction",
                state_reason=outcome.state_reason,
                timings=[
                    retrieve_timing,
                    verify_timing,
                    valuation_attempt.timing,
                ],
                extra={
                    "state": outcome.state,
                    "product_identity": product_identity,
                    "pricing_query_plan": query_plan,
                    "evidence": accepted_evidence,
                    "evidence_decisions": evidence_decisions,
                    "valuation": None,
                    "error": background_pricing_error(valuation_attempt.error),
                    "warnings": outcome.warnings,
                    "diagnostics": _correction_diagnostics(
                        current,
                        product_identity=product_identity,
                        query_plan=query_plan,
                        evidence=accepted_evidence,
                        evidence_decisions=evidence_decisions,
                        provider_state=outcome.provider_state,
                    ),
                },
                operation_id=operation_id,
            )
            return progress

def _progress_from_scan_result(
    result: ScanResult,
    *,
    sequence: int = 1,
) -> ScanProgressResult:
    return workflow_progress_from_scan_result(result, sequence=sequence)


def _pricing_context_signature(
    progress: ScanProgressResult,
) -> tuple[str | None, str | None]:
    return (
        _stable_model_signature(progress.product_identity),
        _stable_model_signature(progress.pricing_query_plan),
    )


def _stable_model_signature(model: object | None) -> str | None:
    if model is None:
        return None
    if hasattr(model, "model_dump"):
        return json.dumps(model.model_dump(mode="json"), sort_keys=True)
    return json.dumps(model, sort_keys=True)


def _short_hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:12]


def _captured_progress(
    request: ScanRequest,
    *,
    recognition_mode: str,
    recognition_adapter: str,
    provider_selection: dict[str, str | None],
) -> ScanProgressResult:
    return workflow_captured_progress(
        request,
        recognition_mode=recognition_mode,
        recognition_adapter=recognition_adapter,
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
            requested_recognition_provider=provider_selection.get(
                "requested_recognition_provider"
            ),
            effective_recognition_provider=provider_selection.get(
                "effective_recognition_provider"
            ),
            requested_comp_provider=provider_selection.get("requested_comp_provider"),
            effective_comp_provider=provider_selection.get("effective_comp_provider"),
            requested_verifier_provider=provider_selection.get(
                "requested_verifier_provider"
            ),
            effective_verifier_provider=provider_selection.get(
                "effective_verifier_provider"
            ),
            verifier_fallback_reason=provider_selection.get(
                "verifier_fallback_reason"
            ),
            requested_identity_provider=provider_selection.get(
                "requested_identity_provider"
            ),
            effective_identity_provider=provider_selection.get(
                "effective_identity_provider"
            ),
            identity_provider_fallback_reason=provider_selection.get(
                "identity_provider_fallback_reason"
            ),
            requested_evidence_verifier_provider=provider_selection.get(
                "requested_evidence_verifier_provider"
            ),
            effective_evidence_verifier_provider=provider_selection.get(
                "effective_evidence_verifier_provider"
            ),
            evidence_verifier_fallback_reason=provider_selection.get(
                "evidence_verifier_fallback_reason"
            ),
            risk_flags=[],
        ),
    )


def _late_sold_cache_warning(provider: CompProviderPort) -> str | None:
    state = getattr(provider, "last_cache_state", None)
    if state == "fresh_hit":
        return "Sold listings were served from local cache; no live sold provider call was needed."
    if state == "stale_hit":
        return "Sold listings were served from local cache while fresh sold comps refresh in the background."
    return None


def _can_refresh_sold(progress: ScanProgressResult) -> bool:
    if not progress.candidates or progress.state in {"captured", "recognized"}:
        return False
    if progress.error and progress.error.code in {
        "IDENTIFICATION_UNCERTAIN",
        "NEEDS_CASTING_CONFIRMATION",
        "INSUFFICIENT_IDENTITY",
        "UNSUPPORTED_OR_UNRECOGNIZED_ITEM",
        "RECOGNITION_TIMEOUT",
        "RECOGNITION_ERROR",
    }:
        return False
    return not any(
        timing.stage == "verify_evidence_relevance" and timing.status == "error"
        for timing in progress.timings
    )


def _has_active_evidence(progress: ScanProgressResult) -> bool:
    return any(
        item.evidence_kind == "active_listing_proxy" for item in progress.evidence
    )


def _late_sold_unavailable_warning(error: Exception) -> str:
    code = getattr(error, "code", "COMP_PROVIDER_ERROR")
    if code == "COMP_TIMEOUT":
        return "Sold listings timed out; active asking evidence remains available but could not produce a valuation."
    return "Sold listings are unavailable; active asking evidence remains available but could not produce a valuation."


def _insufficient_active_evidence_error() -> DomainError:
    return DomainError(
        code="INSUFFICIENT_ACTIVE_LISTING_REFERENCES",
        message=(
            "Active listing evidence was available, but fewer than three references "
            "met valuation thresholds."
        ),
        retryable=False,
    )


def _late_sold_diagnostics(
    current: ScanProgressResult,
    *,
    provider: CompProviderPort,
    provider_state: str,
    sold_status: str,
    evidence: list[PriceEvidence] | None = None,
    decisions: list[EvidenceDecision] | None = None,
) -> WorkflowDiagnostics:
    diagnostics = current.diagnostics or WorkflowDiagnostics()
    merged_evidence = list(current.evidence if evidence is None else evidence)
    evidence_summary = evidence_diagnostics_summary(merged_evidence)
    evidence_update = evidence_diagnostics_update(merged_evidence, decisions)
    raw_comp_cache_state = getattr(provider, "last_cache_state", None)
    comp_cache_state = provider_cache_state(provider)
    if raw_comp_cache_state is None or comp_cache_state == "disabled":
        comp_cache_state = diagnostics.comp_cache_state
    risk_flags = append_unique_risk_flags(
        diagnostics.risk_flags,
        "active_price_only" if evidence_summary.active_price_only else None,
        "stale_comp_cache" if comp_cache_state == "stale_hit" else None,
    )
    provider_stats = comp_provider_diagnostics(provider)
    selected = current.candidates[0] if current.candidates else None
    return diagnostics.model_copy(
        update={
            "provider_state": provider_state,
            "sold_lookup_status": sold_status,
            "comp_cache_state": comp_cache_state,
            **evidence_update,
            "selected_candidate_name": (
                selected.display_name
                if selected is not None
                else diagnostics.selected_candidate_name
            ),
            "selected_pricing_keyword": (
                canonical_comp_keyword(selected.display_name)
                if selected is not None
                else diagnostics.selected_pricing_keyword
            ),
            "sold_raw_count": provider_stats.get(
                "sold_raw_count",
                diagnostics.sold_raw_count,
            ),
            "sold_accepted_count": provider_stats.get(
                "sold_accepted_count",
                evidence_summary.sold_evidence_count,
            ),
            "sold_rejected_count": provider_stats.get(
                "sold_rejected_count",
                diagnostics.sold_rejected_count,
            ),
            "sold_rejection_reasons": provider_stats.get(
                "sold_rejection_reasons",
                diagnostics.sold_rejection_reasons,
            ),
            "risk_flags": risk_flags[:8],
        }
    )


def _correction_diagnostics(
    current: ScanProgressResult,
    *,
    product_identity: ProductIdentity,
    query_plan: PricingQueryPlan,
    evidence: list[PriceEvidence],
    evidence_decisions: list[EvidenceDecision],
    provider_state: str,
) -> WorkflowDiagnostics:
    diagnostics = current.diagnostics or WorkflowDiagnostics()
    evidence_summary = evidence_diagnostics_summary(evidence)
    evidence_update = evidence_diagnostics_update(evidence, evidence_decisions)
    risk_flags = append_unique_risk_flags(
        diagnostics.risk_flags,
        "user_identity_correction",
        "active_price_only" if evidence_summary.active_price_only else None,
    )
    return diagnostics.model_copy(
        update={
            "provider_state": provider_state,
            **evidence_update,
            "sold_lookup_status": (
                "disabled" if diagnostics.sold_lookup_status == "disabled" else None
            ),
            "sold_raw_count": None,
            "sold_accepted_count": None,
            "sold_rejected_count": None,
            "sold_rejection_reasons": None,
            "selected_pricing_keyword": query_plan.primary_query,
            "normalized_identity": query_plan.primary_query,
            "identity_version": product_identity.identity_version,
            "pricing_query_version": query_plan.query_version,
            "primary_pricing_query": query_plan.primary_query,
            "required_pricing_anchors": query_plan.required_anchors,
            "risk_flags": risk_flags[:8],
        }
    )


def _refinement_diagnostics(
    current: ScanProgressResult,
    *,
    evidence: list[PriceEvidence],
    evidence_decisions: list[EvidenceDecision],
    verifier_provider: str,
    provider_state: str,
    risk_flag: str | None = None,
) -> WorkflowDiagnostics:
    diagnostics = current.diagnostics or WorkflowDiagnostics()
    evidence_update = evidence_diagnostics_update(evidence, evidence_decisions)
    risk_flags = append_unique_risk_flags(diagnostics.risk_flags, risk_flag)
    return diagnostics.model_copy(
        update={
            "provider_state": provider_state,
            "sold_lookup_status": (
                None if risk_flag == "ai_evidence_refinement_failed"
                and diagnostics.sold_lookup_status == "pending" else diagnostics.sold_lookup_status
            ),
            "evidence_relevance_provider": verifier_provider,
            "effective_evidence_verifier_provider": verifier_provider,
            **evidence_update,
            "risk_flags": risk_flags[:8],
        }
    )


def _same_evidence_refs(
    left: list[PriceEvidence],
    right: list[PriceEvidence],
) -> bool:
    return [item.provider_item_ref for item in left] == [
        item.provider_item_ref for item in right
    ]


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
