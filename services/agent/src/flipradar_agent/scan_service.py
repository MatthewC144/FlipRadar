from __future__ import annotations

from datetime import UTC, datetime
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

from .comp import CompProviderPort, CompQuery
from .comp import canonical_comp_keyword
from .evidence_relevance import (
    ConditionalEvidenceRelevanceVerifier,
    EvidenceRelevanceVerifierPort,
)
from .graph import _candidate_for_pricing, run_fixture_scan
from .identity import IdentityNormalizerPort, build_pricing_query_plan
from .jobs import ScanJobStore
from .recognition import RecognitionPort
from .valuation import SoldFirstValuationPolicy
from .verification import (
    CandidateVerificationPort,
    CandidateVerificationRoutingConfig,
)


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
        provider_selection: dict[str, str | None],
    ) -> None:
        self.progress_store = progress_store
        self.job_store = job_store
        self.recognition = recognition
        self.verifier = verifier
        self.identity_normalizer = identity_normalizer
        self.evidence_verifier = evidence_verifier
        self.verification_routing = verification_routing
        self.comps = comps
        self.provider_selection = provider_selection

    def create_job(self, request: ScanRequest, *, status: str) -> None:
        if self.job_store is None:
            return
        self.job_store.create_job(
            request,
            recognition_mode=self.recognition.recognition_mode,
            recognition_adapter=self.recognition.adapter_id,
            status=status,
        )

    def save_progress(self, progress: ScanProgressResult) -> None:
        self.progress_store[progress.scan_id] = progress
        if self.job_store is not None:
            self.job_store.save_progress(progress)

    def save_fast_progress(
        self,
        progress: ScanProgressResult,
        *,
        has_late_sold_provider: bool,
    ) -> None:
        if not has_late_sold_provider or not progress.candidates:
            self.save_progress(progress)
            return
        if progress.state in {"completed", "verified", "degraded"}:
            progress = progress.model_copy(
                update={
                    "state": "fast_priced",
                    "error": None,
                    "updated_at": _now(),
                }
            )
        self.save_progress(progress)

    def capture(self, request: ScanRequest) -> ScanProgressResult:
        captured = _captured_progress(
            request,
            recognition_mode=self.recognition.recognition_mode,
            recognition_adapter=self.recognition.adapter_id,
            provider_selection=self.provider_selection,
        )
        self.save_progress(captured)
        return captured

    def run_scan(
        self,
        request: ScanRequest,
        frame_bytes: bytes,
        *,
        fast_progress_for_late_sold: bool = False,
        fast_evidence_refinement: bool = False,
    ) -> ScanResult:
        def progress_sink(progress: ScanProgressResult) -> None:
            if fast_progress_for_late_sold:
                self.save_fast_progress(
                    progress,
                    has_late_sold_provider=True,
                )
                return
            self.save_progress(progress)

        result = run_fixture_scan(
            request,
            frame_bytes,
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
            progress_sink=progress_sink,
            provider_selection=self.provider_selection,
        )
        if result.scan_id not in self.progress_store:
            self.save_progress(_progress_from_scan_result(result))
        return result

    def refresh_ai_evidence_refinement(self, request: ScanRequest) -> None:
        if not isinstance(
            self.evidence_verifier,
            ConditionalEvidenceRelevanceVerifier,
        ):
            return
        current = self.progress_store.get(request.scan_id)
        if current is None and self.job_store is not None:
            current = self.job_store.get_progress(request.scan_id)
        if current is None or not current.evidence:
            return

        normalized_identity = (
            current.pricing_query_plan.primary_query
            if current.pricing_query_plan is not None
            else None
        )
        started = monotonic()
        try:
            refined = self.evidence_verifier.verify(
                normalized_identity=normalized_identity,
                evidence=current.evidence,
            )
            verify_timing = _stage_timing(
                "verify_evidence_relevance",
                started,
                "success",
            )
        except Exception:
            self.save_progress(
                current.model_copy(
                    update={
                        "sequence": current.sequence + 1,
                        "warnings": list(
                            dict.fromkeys(
                                [
                                    *current.warnings,
                                    "AI evidence refinement failed; keeping the fast estimate.",
                                ]
                            )
                        ),
                        "timings": [
                            *current.timings,
                            _stage_timing(
                                "verify_evidence_relevance",
                                started,
                                "error",
                            ),
                        ],
                        "updated_at": _now(),
                    }
                )
            )
            return

        refined_evidence = list(refined.accepted_evidence)
        refined_decisions = list(refined.decisions(current.evidence))
        if _same_evidence_refs(refined_evidence, current.evidence):
            self.save_progress(
                current.model_copy(
                    update={
                        "state": "verified" if current.state == "fast_priced" else current.state,
                        "sequence": current.sequence + 1,
                        "evidence_decisions": refined_decisions,
                        "warnings": list(
                            dict.fromkeys(
                                [
                                    *current.warnings,
                                    "AI evidence refinement completed; fast estimate retained.",
                                ]
                            )
                        ),
                        "diagnostics": _refinement_diagnostics(
                            current,
                            evidence=refined_evidence,
                            evidence_decisions=refined_decisions,
                            verifier_provider=refined.provider_id,
                            provider_state="valued",
                        ),
                        "timings": [*current.timings, verify_timing],
                        "updated_at": _now(),
                    }
                )
            )
            return

        valuation_started = monotonic()
        try:
            valuation = SoldFirstValuationPolicy().evaluate(
                refined_evidence,
                identification_confidence=current.candidates[0].confidence,
                contemplated_bid=request.contemplated_bid,
            )
            valuation_timing = _stage_timing(
                "calculate_valuation",
                valuation_started,
                "success",
            )
        except Exception:
            self.save_progress(
                current.model_copy(
                    update={
                        "state": "verified" if current.state == "fast_priced" else current.state,
                        "sequence": current.sequence + 1,
                        "evidence_decisions": refined_decisions,
                        "warnings": list(
                            dict.fromkeys(
                                [
                                    *current.warnings,
                                    "AI evidence refinement changed evidence, but refined valuation failed; keeping the fast estimate.",
                                ]
                            )
                        ),
                        "diagnostics": _refinement_diagnostics(
                            current,
                            evidence=refined_evidence,
                            evidence_decisions=refined_decisions,
                            verifier_provider=refined.provider_id,
                            provider_state="degraded",
                            risk_flag="ai_refinement_valuation_failed",
                        ),
                        "timings": [
                            *current.timings,
                            verify_timing,
                            _stage_timing(
                                "calculate_valuation",
                                valuation_started,
                                "error",
                            ),
                        ],
                        "updated_at": _now(),
                    }
                )
            )
            return

        warnings = [
            *current.warnings,
            "Estimate refined after AI evidence verification.",
        ]
        if valuation.evidence_kind == "active_listing_proxy":
            warnings.append(
                "Sold listings were unavailable or insufficient; this estimate uses active listing asking prices only and is not sold market value."
            )
        self.save_progress(
            current.model_copy(
                update={
                    "state": "verified",
                    "sequence": current.sequence + 1,
                    "evidence": refined_evidence,
                    "evidence_decisions": refined_decisions,
                    "valuation": valuation,
                    "error": None,
                    "warnings": list(dict.fromkeys(warnings)),
                    "diagnostics": _refinement_diagnostics(
                        current,
                        evidence=refined_evidence,
                        evidence_decisions=refined_decisions,
                        verifier_provider=refined.provider_id,
                        provider_state="valued",
                        risk_flag="ai_evidence_refined",
                    ),
                    "timings": [*current.timings, verify_timing, valuation_timing],
                    "updated_at": _now(),
                }
            )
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
        if current is None or not current.candidates:
            return

        started = monotonic()
        try:
            sold_evidence = late_sold_provider.retrieve(
                CompQuery(
                    frame=frame_bytes,
                    candidate=_candidate_for_pricing(
                        current.candidates[0],
                        None,
                        self.identity_normalizer,
                        current.pricing_query_plan,
                    ),
                )
            )
        except Exception as error:
            timing = _stage_timing("retrieve_comps", started, "error")
            if current.valuation is not None:
                self.save_progress(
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
                            "updated_at": _now(),
                        }
                    )
                )
                return
            if _has_active_evidence(current):
                self.save_progress(
                    current.model_copy(
                        update={
                            "state": "degraded",
                            "sequence": max(current.sequence + 1, 4),
                            "error": current.error
                            or _insufficient_active_evidence_error(),
                            "warnings": [
                                *current.warnings,
                                _late_sold_unavailable_warning(error),
                            ],
                            "diagnostics": _late_sold_diagnostics(
                                current,
                                evidence=current.evidence,
                                provider=late_sold_provider,
                                provider_state="degraded",
                            ),
                            "timings": [*current.timings, timing],
                            "updated_at": _now(),
                        }
                    )
                )
                return
            self.save_progress(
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
                        "updated_at": _now(),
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
            valuation_timing = _stage_timing(
                "calculate_valuation",
                valuation_started,
                "error",
            )
            if current.valuation is not None:
                self.save_progress(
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
                            "updated_at": _now(),
                        }
                    )
                )
                return
            self.save_progress(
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
                        "updated_at": _now(),
                    }
                )
            )
            return

        valuation_timing = _stage_timing(
            "calculate_valuation",
            valuation_started,
            "success",
        )
        warnings = list(current.warnings)
        if cache_warning:
            warnings.append(cache_warning)
        if valuation.evidence_kind == "sold_transaction":
            warnings = [
                warning
                for warning in warnings
                if "active listing asking prices only" not in warning
            ]
        self.save_progress(
            ScanProgressResult(
                scan_id=request.scan_id,
                execution_mode=request.execution_mode,
                state="completed",
                sequence=max(current.sequence + 1, 4),
                candidates=current.candidates,
                evidence=combined_evidence,
                evidence_decisions=current.evidence_decisions,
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
                product_identity=current.product_identity,
                pricing_query_plan=current.pricing_query_plan,
                candidate_verification=current.candidate_verification,
                recognition_mode=self.recognition.recognition_mode,
                recognition_adapter=self.recognition.adapter_id,
                updated_at=_now(),
            )
        )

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
        retrieve_started = monotonic()
        try:
            evidence = self.comps.retrieve(
                CompQuery(
                    frame=b"",
                    candidate=current.candidates[0].model_copy(
                        update={"display_name": query_plan.primary_query}
                    ),
                )
            )
            retrieve_timing = _stage_timing("retrieve_comps", retrieve_started, "success")
        except Exception as error:
            retrieve_timing = _stage_timing("retrieve_comps", retrieve_started, "error")
            progress = current.model_copy(
                update={
                    "state": "degraded",
                    "sequence": current.sequence + 1,
                    "product_identity": product_identity,
                    "pricing_query_plan": query_plan,
                    "error": _comp_error(error),
                    "warnings": [
                        *current.warnings,
                        "Identity correction was saved, but repricing failed.",
                    ],
                    "timings": [*current.timings, retrieve_timing],
                    "updated_at": _now(),
                    "diagnostics": _correction_diagnostics(
                        current,
                        product_identity=product_identity,
                        query_plan=query_plan,
                        evidence=[],
                        evidence_decisions=[],
                        provider_state="degraded",
                    ),
                }
            )
            self.save_progress(progress)
            return progress

        verify_started = monotonic()
        relevance = self.evidence_verifier.verify(
            normalized_identity=query_plan.primary_query,
            evidence=evidence,
        )
        accepted_evidence = list(relevance.accepted_evidence)
        evidence_decisions = list(relevance.decisions(evidence))
        verify_timing = _stage_timing(
            "verify_evidence_relevance",
            verify_started,
            "success",
        )

        valuation_started = monotonic()
        warnings = [
            *current.warnings,
            "Product identity was manually corrected; pricing was rerun from the corrected query.",
        ]
        try:
            valuation = SoldFirstValuationPolicy().evaluate(
                accepted_evidence,
                identification_confidence=current.candidates[0].confidence,
                contemplated_bid=contemplated_bid,
            )
            valuation_timing = _stage_timing(
                "calculate_valuation",
                valuation_started,
                "success",
            )
            if valuation.evidence_kind == "active_listing_proxy":
                warnings.append(
                    "Sold listings were unavailable or insufficient; this estimate uses active listing asking prices only and is not sold market value."
                )
            progress = current.model_copy(
                update={
                    "state": "completed",
                    "sequence": current.sequence + 1,
                    "product_identity": product_identity,
                    "pricing_query_plan": query_plan,
                    "evidence": accepted_evidence,
                    "evidence_decisions": evidence_decisions,
                    "valuation": valuation,
                    "error": None,
                    "warnings": list(dict.fromkeys(warnings)),
                    "timings": [
                        *current.timings,
                        retrieve_timing,
                        verify_timing,
                        valuation_timing,
                    ],
                    "updated_at": _now(),
                    "diagnostics": _correction_diagnostics(
                        current,
                        product_identity=product_identity,
                        query_plan=query_plan,
                        evidence=accepted_evidence,
                        evidence_decisions=evidence_decisions,
                        provider_state="valued",
                    ),
                }
            )
            self.save_progress(progress)
            return progress
        except Exception as error:
            valuation_timing = _stage_timing(
                "calculate_valuation",
                valuation_started,
                "error",
            )
            progress = current.model_copy(
                update={
                    "state": "degraded",
                    "sequence": current.sequence + 1,
                    "product_identity": product_identity,
                    "pricing_query_plan": query_plan,
                    "evidence": accepted_evidence,
                    "evidence_decisions": evidence_decisions,
                    "valuation": None,
                    "error": _comp_error(error),
                    "warnings": list(dict.fromkeys(warnings)),
                    "timings": [
                        *current.timings,
                        retrieve_timing,
                        verify_timing,
                        valuation_timing,
                    ],
                    "updated_at": _now(),
                    "diagnostics": _correction_diagnostics(
                        current,
                        product_identity=product_identity,
                        query_plan=query_plan,
                        evidence=accepted_evidence,
                        evidence_decisions=evidence_decisions,
                        provider_state="degraded",
                    ),
                }
            )
            self.save_progress(progress)
            return progress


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
        evidence_decisions=result.evidence_decisions,
        valuation=result.valuation,
        error=result.error,
        warnings=result.warnings or [],
        timings=result.timings,
        diagnostics=result.diagnostics,
        product_identity=result.product_identity,
        pricing_query_plan=result.pricing_query_plan,
        candidate_verification=result.candidate_verification,
        recognition_mode=result.recognition_mode,
        recognition_adapter=result.recognition_adapter,
        updated_at=_now(),
    )


def _captured_progress(
    request: ScanRequest,
    *,
    recognition_mode: str,
    recognition_adapter: str,
    provider_selection: dict[str, str | None],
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
        recognition_mode=recognition_mode,
        recognition_adapter=recognition_adapter,
        updated_at=_now(),
    )


def _late_sold_cache_warning(provider: CompProviderPort) -> str | None:
    state = getattr(provider, "last_cache_state", None)
    if state == "fresh_hit":
        return "Sold listings were served from local cache; no live sold provider call was needed."
    if state == "stale_hit":
        return "Sold listings were served from local cache while fresh sold comps refresh in the background."
    return None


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
    provider_stats = _comp_provider_diagnostics(provider)
    selected = current.candidates[0] if current.candidates else None
    return diagnostics.model_copy(
        update={
            "provider_state": provider_state,
            "comp_cache_state": comp_cache_state,
            "evidence_count": len(merged_evidence),
            "active_evidence_count": active_count,
            "sold_evidence_count": sold_count,
            "price_source": price_source,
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
                sold_count,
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


def _comp_provider_diagnostics(provider: object) -> dict[str, object]:
    source = _provider_with_attribute(provider, "last_raw_count")
    if source is None:
        return {}
    raw_count = getattr(source, "last_raw_count", None)
    accepted_count = getattr(source, "last_normalized_count", None)
    rejected_count = getattr(source, "last_rejected_count", None)
    reasons = getattr(source, "last_rejection_reasons", None)
    return {
        "sold_raw_count": raw_count if isinstance(raw_count, int) else None,
        "sold_accepted_count": (
            accepted_count if isinstance(accepted_count, int) else None
        ),
        "sold_rejected_count": (
            rejected_count if isinstance(rejected_count, int) else None
        ),
        "sold_rejection_reasons": reasons if isinstance(reasons, list) else None,
    }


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
    active_count = sum(
        1 for item in evidence if item.evidence_kind == "active_listing_proxy"
    )
    sold_count = sum(1 for item in evidence if item.evidence_kind == "sold_transaction")
    rejected = [decision for decision in evidence_decisions if not decision.accepted]
    risk_flags = list(diagnostics.risk_flags or [])
    if "user_identity_correction" not in risk_flags:
        risk_flags.append("user_identity_correction")
    if active_count and not sold_count and "active_price_only" not in risk_flags:
        risk_flags.append("active_price_only")
    price_source = "none"
    if active_count and sold_count:
        price_source = "mixed"
    elif sold_count:
        price_source = "sold_transaction"
    elif active_count:
        price_source = "active_listing_proxy"
    return diagnostics.model_copy(
        update={
            "provider_state": provider_state,
            "evidence_count": len(evidence),
            "active_evidence_count": active_count,
            "sold_evidence_count": sold_count,
            "price_source": price_source,
            "selected_pricing_keyword": query_plan.primary_query,
            "normalized_identity": query_plan.primary_query,
            "identity_version": product_identity.identity_version,
            "pricing_query_version": query_plan.query_version,
            "primary_pricing_query": query_plan.primary_query,
            "required_pricing_anchors": query_plan.required_anchors,
            "evidence_raw_count": len(evidence_decisions),
            "evidence_accepted_count": len(evidence),
            "evidence_rejected_count": len(rejected),
            "evidence_rejection_reasons": list(
                dict.fromkeys(
                    reason
                    for decision in rejected
                    for reason in decision.rejection_reasons
                )
            )[:8],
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
    active_count = sum(
        1 for item in evidence if item.evidence_kind == "active_listing_proxy"
    )
    sold_count = sum(1 for item in evidence if item.evidence_kind == "sold_transaction")
    rejected = [decision for decision in evidence_decisions if not decision.accepted]
    risk_flags = list(diagnostics.risk_flags or [])
    if risk_flag is not None and risk_flag not in risk_flags:
        risk_flags.append(risk_flag)
    price_source = "none"
    if active_count and sold_count:
        price_source = "mixed"
    elif sold_count:
        price_source = "sold_transaction"
    elif active_count:
        price_source = "active_listing_proxy"
    return diagnostics.model_copy(
        update={
            "provider_state": provider_state,
            "evidence_relevance_provider": verifier_provider,
            "effective_evidence_verifier_provider": verifier_provider,
            "evidence_count": len(evidence),
            "active_evidence_count": active_count,
            "sold_evidence_count": sold_count,
            "price_source": price_source,
            "evidence_raw_count": len(evidence_decisions),
            "evidence_accepted_count": len(evidence),
            "evidence_rejected_count": len(rejected),
            "evidence_rejection_reasons": list(
                dict.fromkeys(
                    reason
                    for decision in rejected
                    for reason in decision.rejection_reasons
                )
            )[:8],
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


def _provider_with_attribute(provider: object, attribute: str) -> object | None:
    if hasattr(provider, attribute):
        return provider
    inner = getattr(provider, "_inner", None)
    if inner is not None and inner is not provider:
        found = _provider_with_attribute(inner, attribute)
        if found is not None:
            return found
    primary = getattr(provider, "primary", None)
    if primary is not None and primary is not provider:
        found = _provider_with_attribute(primary, attribute)
        if found is not None:
            return found
    return None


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


def _now() -> str:
    return datetime.now(UTC).isoformat()
