from __future__ import annotations

import unittest

from flipradar_agent.evidence_relevance import EvidenceRelevanceItem, EvidenceRelevanceResult
from flipradar_agent.comp import CompQuery
from flipradar_agent.identity import IdentityNormalizationResult
from flipradar_agent.workflow.pricing import (
    ACTIVE_LISTING_PROXY_WARNING,
    AI_REFINEMENT_FAILED_WARNING,
    AI_REFINEMENT_RETAINED_WARNING,
    AI_REFINEMENT_UPDATED_WARNING,
    AI_REFINEMENT_VALUATION_FAILED_WARNING,
    EVIDENCE_RELEVANCE_FALLBACK_WARNING,
    IDENTITY_CORRECTION_REPRICING_FAILED_WARNING,
    IDENTITY_CORRECTION_RERUN_WARNING,
    LATE_SOLD_BELOW_THRESHOLDS_WARNING,
    LATE_SOLD_STILL_UNAVAILABLE_WARNING,
    REPRICED_ESTIMATE_UPDATED_WARNING,
    REPRICED_RETRIEVAL_FAILED_WARNING,
    REPRICED_VALUATION_FAILED_WARNING,
    ai_refinement_failed_outcome,
    ai_refinement_retained_outcome,
    ai_refinement_success_outcome,
    ai_refinement_valuation_failed_outcome,
    background_pricing_error,
    comp_provider_error,
    comp_provider_state_from_cache,
    evaluate_repriced_valuation_for_workflow,
    evaluate_valuation_for_workflow,
    evidence_relevance_selection_from_result,
    identity_correction_repricing_failed_warnings,
    identity_correction_repricing_failed_outcome,
    identity_correction_success_warnings,
    identity_correction_success_outcome,
    identity_correction_valuation_failed_warnings,
    identity_correction_valuation_failed_outcome,
    late_sold_success_warnings,
    retrieve_comp_evidence,
    retrieve_comps_for_workflow,
    retrieve_repriced_comps_for_workflow,
    valuation_error,
    valuation_success_warnings,
    verify_evidence_relevance,
)
from flipradar_agent.valuation import (
    InsufficientActiveListingEvidenceError,
    InsufficientSoldEvidenceError,
)
from flipradar_contracts import (
    Candidate,
    Money,
    PriceEvidence,
    PriceInterval,
    PricingQueryPlan,
    ValuationResult,
)


class CodedError(Exception):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class AcceptingVerifier:
    adapter_id = "accepting-verifier"

    def verify(
        self,
        *,
        normalized_identity: str | None,
        evidence: list[PriceEvidence],
    ) -> EvidenceRelevanceResult:
        return EvidenceRelevanceResult(
            provider_id=self.adapter_id,
            raw_count=len(evidence),
            accepted_count=1,
            rejected_count=max(0, len(evidence) - 1),
            accepted_evidence=tuple(evidence[:1]),
            items=(
                EvidenceRelevanceItem(
                    provider_item_ref=evidence[0].provider_item_ref,
                    accepted=True,
                    rejection_reasons=(),
                ),
                *(
                    EvidenceRelevanceItem(
                        provider_item_ref=item.provider_item_ref,
                        accepted=False,
                        rejection_reasons=("missing_required_anchor",),
                    )
                    for item in evidence[1:]
                ),
            ),
        )


class FailingVerifier:
    adapter_id = "failing-verifier"

    def verify(
        self,
        *,
        normalized_identity: str | None,
        evidence: list[PriceEvidence],
    ) -> EvidenceRelevanceResult:
        raise RuntimeError("verifier unavailable")


class RecordingCompProvider:
    adapter_id = "recording-comp"

    def __init__(self) -> None:
        self.query: CompQuery | None = None

    def retrieve(self, query: CompQuery) -> list[PriceEvidence]:
        self.query = query
        return [evidence()]


class FailingCompProvider:
    adapter_id = "failing-comp"

    def __init__(self, error: Exception) -> None:
        self.error = error

    def retrieve(self, query: CompQuery) -> list[PriceEvidence]:
        raise self.error


class SuccessfulValuationPolicy:
    def __init__(self, evidence_kind: str = "active_listing_proxy") -> None:
        self.evidence_kind = evidence_kind
        self.calls: list[list[PriceEvidence]] = []

    def evaluate(
        self,
        evidence: list[PriceEvidence],
        *,
        identification_confidence: float,
        contemplated_bid: Money | None,
    ) -> ValuationResult:
        self.calls.append(evidence)
        return valuation_result(self.evidence_kind)


class FailingValuationPolicy:
    def __init__(self, error: Exception) -> None:
        self.error = error

    def evaluate(
        self,
        evidence: list[PriceEvidence],
        *,
        identification_confidence: float,
        contemplated_bid: Money | None,
    ) -> ValuationResult:
        raise self.error


class FakeNormalizer:
    adapter_id = "fake-normalizer"

    def __init__(self) -> None:
        self.calls: list[str] = []

    def normalize(self, candidate_name: str) -> IdentityNormalizationResult:
        self.calls.append(candidate_name)
        return IdentityNormalizationResult(
            provider_id=self.adapter_id,
            original_name=candidate_name,
            normalized_identity="hot wheels ferrari f40",
            pricing_keyword="hot wheels ferrari f40",
            confidence=0.8,
            cleaned_title="Hot Wheels Ferrari F40",
            casting_source="Hot Wheels Ferrari F40",
        )


def candidate() -> Candidate:
    return Candidate(
        item_id="candidate-1",
        display_name="Hot Wheels Ferrari F40 Amazon.com",
        condition="carded",
        confidence=0.42,
    )


def evidence(reference: str = "active-1") -> PriceEvidence:
    return PriceEvidence(
        evidence_kind="active_listing_proxy",
        price_basis="active_asking",
        amount=Money(amount="24.99", currency="USD"),
        source="test-active-provider",
        provider_item_ref=reference,
        retrieved_at="2026-08-01T12:00:00Z",
        identity_match=0.82,
        provider_operation="shopping-search",
        provider_endpoint="/shopping",
        marketplace="ebay.com",
        source_title="Hot Wheels Ferrari F40",
    )


def valuation_result(evidence_kind: str = "active_listing_proxy") -> ValuationResult:
    return ValuationResult(
        evidence_kind=evidence_kind,
        primary_basis=(
            "active_asking"
            if evidence_kind == "active_listing_proxy"
            else "sold_item_price"
        ),
        primary_interval=PriceInterval(
            lower=Money(amount="20.00", currency="USD"),
            center=Money(amount="25.00", currency="USD"),
            upper=Money(amount="30.00", currency="USD"),
            sample_count=3,
        ),
        estimated_net_profit=None,
        max_bid=Money(amount="5.00", currency="USD"),
        overall_confidence=0.6,
        policy_version="test-policy-v1",
        effective_parameters={"input_evidence_count": 3},
        not_sold_history=evidence_kind == "active_listing_proxy",
    )


class WorkflowPricingTests(unittest.TestCase):
    def test_comp_provider_error_preserves_known_retryability(self) -> None:
        timeout = comp_provider_error(CodedError("COMP_TIMEOUT"))
        auth = comp_provider_error(CodedError("COMP_AUTH_FAILED"))
        unknown = comp_provider_error(CodedError("SOMETHING_ELSE"))

        self.assertEqual(timeout.code, "COMP_TIMEOUT")
        self.assertTrue(timeout.retryable)
        self.assertEqual(auth.code, "COMP_AUTH_FAILED")
        self.assertFalse(auth.retryable)
        self.assertEqual(unknown.code, "COMP_PROVIDER_ERROR")
        self.assertTrue(unknown.retryable)

    def test_background_pricing_error_preserves_scan_service_projection(self) -> None:
        timeout = background_pricing_error(CodedError("COMP_TIMEOUT"))
        insufficient = background_pricing_error(
            CodedError("INSUFFICIENT_ACTIVE_LISTING_REFERENCES")
        )
        unknown = background_pricing_error(CodedError("SOMETHING_ELSE"))

        self.assertEqual(timeout.code, "COMP_TIMEOUT")
        self.assertTrue(timeout.retryable)
        self.assertEqual(
            timeout.message,
            "The configured comp provider could not return evidence.",
        )
        self.assertEqual(insufficient.code, "INSUFFICIENT_ACTIVE_LISTING_REFERENCES")
        self.assertFalse(insufficient.retryable)
        self.assertEqual(
            insufficient.message,
            "The configured comp provider could not return evidence.",
        )
        self.assertEqual(unknown.code, "COMP_PROVIDER_ERROR")
        self.assertTrue(unknown.retryable)

    def test_comp_provider_state_from_cache(self) -> None:
        self.assertEqual(comp_provider_state_from_cache("fresh_hit"), "priced_from_cache")
        self.assertEqual(comp_provider_state_from_cache("stale_hit"), "priced_from_cache")
        self.assertEqual(comp_provider_state_from_cache("miss"), "retrieved")

    def test_retrieve_comp_evidence_prefers_query_plan_candidate_name(self) -> None:
        provider = RecordingCompProvider()
        normalizer = FakeNormalizer()
        query_plan = PricingQueryPlan(
            primary_query="hot wheels ferrari f40 collector edition",
            fallback_queries=[],
            required_anchors=[],
            optional_anchors=[],
            excluded_terms=[],
            query_version="test-query-v1",
        )

        result = retrieve_comp_evidence(
            provider=provider,
            frame=b"frame",
            candidate=candidate(),
            normalization=None,
            normalizer=normalizer,
            query_plan=query_plan,
        )

        self.assertEqual(result, [evidence()])
        self.assertIsNotNone(provider.query)
        assert provider.query is not None
        self.assertEqual(provider.query.frame, b"frame")
        self.assertEqual(
            provider.query.candidate.display_name,
            "hot wheels ferrari f40 collector edition",
        )
        self.assertEqual(normalizer.calls, [])

    def test_retrieve_comp_evidence_uses_normalizer_without_query_plan(self) -> None:
        provider = RecordingCompProvider()
        normalizer = FakeNormalizer()

        retrieve_comp_evidence(
            provider=provider,
            frame=b"frame",
            candidate=candidate(),
            normalization=None,
            normalizer=normalizer,
        )

        self.assertIsNotNone(provider.query)
        assert provider.query is not None
        self.assertEqual(provider.query.candidate.display_name, "hot wheels ferrari f40")
        self.assertEqual(normalizer.calls, ["Hot Wheels Ferrari F40 Amazon.com"])

    def test_retrieve_comps_for_workflow_maps_success_to_fast_priced(self) -> None:
        provider = RecordingCompProvider()

        outcome = retrieve_comps_for_workflow(
            provider=provider,
            frame=b"frame",
            candidate=candidate(),
            normalization=None,
            normalizer=FakeNormalizer(),
        )

        self.assertEqual(outcome.evidence, [evidence()])
        self.assertEqual(outcome.error, None)
        self.assertEqual(outcome.warnings, [])
        self.assertEqual(outcome.timing_status, "success")
        self.assertEqual(outcome.provider_state, "retrieved")
        self.assertEqual(outcome.progress_state, "fast_priced")
        self.assertEqual(outcome.risk_flags, [])

    def test_retrieve_comps_for_workflow_maps_provider_error_to_degraded(self) -> None:
        outcome = retrieve_comps_for_workflow(
            provider=FailingCompProvider(CodedError("COMP_TIMEOUT")),
            frame=b"frame",
            candidate=candidate(),
            normalization=None,
            normalizer=FakeNormalizer(),
        )

        self.assertEqual(outcome.evidence, [])
        self.assertIsNotNone(outcome.error)
        self.assertEqual(outcome.error.code, "COMP_TIMEOUT")
        self.assertEqual(outcome.warnings, [])
        self.assertEqual(outcome.timing_status, "error")
        self.assertEqual(outcome.provider_state, "degraded")
        self.assertEqual(outcome.progress_state, "degraded")

    def test_retrieve_repriced_comps_for_workflow_maps_success_to_repricing(self) -> None:
        outcome = retrieve_repriced_comps_for_workflow(
            provider=RecordingCompProvider(),
            frame=b"frame",
            candidate=candidate(),
            normalization=None,
            normalizer=FakeNormalizer(),
            existing_warnings=["existing"],
        )

        self.assertEqual(outcome.evidence, [evidence()])
        self.assertEqual(outcome.error, None)
        self.assertEqual(outcome.warnings, ["existing"])
        self.assertEqual(outcome.timing_status, "success")
        self.assertEqual(outcome.provider_state, "retrieved")
        self.assertEqual(outcome.progress_state, "repricing")
        self.assertEqual(outcome.risk_flags, [])

    def test_retrieve_repriced_comps_for_workflow_retains_fast_estimate_on_failure(self) -> None:
        outcome = retrieve_repriced_comps_for_workflow(
            provider=FailingCompProvider(RuntimeError("provider down")),
            frame=b"frame",
            candidate=candidate(),
            normalization=None,
            normalizer=FakeNormalizer(),
            existing_warnings=["existing"],
        )

        self.assertEqual(outcome.evidence, [])
        self.assertEqual(outcome.error, None)
        self.assertEqual(
            outcome.warnings,
            ["existing", REPRICED_RETRIEVAL_FAILED_WARNING],
        )
        self.assertEqual(outcome.timing_status, "error")
        self.assertEqual(outcome.provider_state, "valued")
        self.assertEqual(outcome.progress_state, "verified")
        self.assertEqual(outcome.risk_flags, ["repricing_failed_fast_estimate_retained"])

    def test_verify_evidence_relevance_filters_accepted_evidence(self) -> None:
        selection = verify_evidence_relevance(
            normalized_identity="hot wheels ferrari f40",
            evidence=[evidence("one"), evidence("two")],
            verifier=AcceptingVerifier(),
            existing_warnings=["existing"],
        )

        self.assertEqual(selection.timing_status, "success")
        self.assertEqual([item.provider_item_ref for item in selection.evidence], ["one"])
        self.assertEqual([item.evidence_id for item in selection.evidence_decisions], ["one", "two"])
        self.assertEqual(
            [item.accepted for item in selection.evidence_decisions],
            [True, False],
        )
        self.assertEqual(selection.relevance.provider_id, "accepting-verifier")
        self.assertEqual(selection.warnings, ["existing"])

    def test_evidence_relevance_selection_from_result_projects_decisions_for_background_paths(self) -> None:
        provider_evidence = [evidence("one"), evidence("two")]
        relevance = AcceptingVerifier().verify(
            normalized_identity="hot wheels ferrari f40",
            evidence=provider_evidence,
        )

        selection = evidence_relevance_selection_from_result(
            relevance=relevance,
            evidence=provider_evidence,
            existing_warnings=["existing"],
            timing_status="success",
        )

        self.assertEqual([item.provider_item_ref for item in selection.evidence], ["one"])
        self.assertEqual([item.evidence_id for item in selection.evidence_decisions], ["one", "two"])
        self.assertEqual(
            [item.accepted for item in selection.evidence_decisions],
            [True, False],
        )
        self.assertEqual(selection.relevance.provider_id, "accepting-verifier")
        self.assertEqual(selection.warnings, ["existing"])
        self.assertEqual(selection.timing_status, "success")

    def test_verify_evidence_relevance_fails_open_with_warning(self) -> None:
        provider_evidence = [evidence("one"), evidence("two")]

        selection = verify_evidence_relevance(
            normalized_identity="hot wheels ferrari f40",
            evidence=provider_evidence,
            verifier=FailingVerifier(),
            existing_warnings=["existing"],
        )

        self.assertEqual(selection.timing_status, "error")
        self.assertEqual(selection.evidence, provider_evidence)
        self.assertEqual(selection.relevance.provider_id, "failing-verifier")
        self.assertEqual(selection.relevance.raw_count, 2)
        self.assertEqual(selection.relevance.accepted_count, 2)
        self.assertEqual(selection.relevance.rejected_count, 0)
        self.assertEqual([item.evidence_id for item in selection.evidence_decisions], [])
        self.assertEqual(
            selection.warnings,
            ["existing", EVIDENCE_RELEVANCE_FALLBACK_WARNING],
        )

    def test_valuation_error_maps_domain_errors(self) -> None:
        sold = valuation_error(InsufficientSoldEvidenceError())
        active = valuation_error(InsufficientActiveListingEvidenceError())
        invalid = valuation_error(RuntimeError("bad valuation"))

        self.assertEqual(sold.code, "INSUFFICIENT_SOLD_REFERENCES")
        self.assertTrue(sold.retryable)
        self.assertEqual(active.code, "INSUFFICIENT_ACTIVE_LISTING_REFERENCES")
        self.assertTrue(active.retryable)
        self.assertEqual(invalid.code, "COMP_RESPONSE_INVALID")
        self.assertFalse(invalid.retryable)

    def test_valuation_success_warnings_adds_active_and_repriced_context(self) -> None:
        active_warnings = valuation_success_warnings(
            existing_warnings=["existing"],
            result=valuation_result("active_listing_proxy"),
        )
        repriced_sold_warnings = valuation_success_warnings(
            existing_warnings=[],
            result=valuation_result("sold_transaction"),
            repriced=True,
        )

        self.assertEqual(active_warnings, ["existing", ACTIVE_LISTING_PROXY_WARNING])
        self.assertEqual(
            repriced_sold_warnings,
            [REPRICED_ESTIMATE_UPDATED_WARNING],
        )

    def test_evaluate_valuation_for_workflow_maps_success_and_active_warning(self) -> None:
        policy = SuccessfulValuationPolicy("active_listing_proxy")
        source_evidence = [evidence("one")]

        outcome = evaluate_valuation_for_workflow(
            policy=policy,
            evidence=source_evidence,
            identification_confidence=0.42,
            contemplated_bid=None,
            existing_warnings=["existing"],
        )

        self.assertIsNotNone(outcome.valuation)
        self.assertEqual(policy.calls, [source_evidence])
        self.assertEqual(outcome.error, None)
        self.assertEqual(outcome.evidence, None)
        self.assertEqual(outcome.timing_status, "success")
        self.assertEqual(outcome.provider_state, "valued")
        self.assertEqual(outcome.progress_state, "completed")
        self.assertEqual(outcome.warnings, ["existing", ACTIVE_LISTING_PROXY_WARNING])

    def test_evaluate_valuation_for_workflow_maps_failure_to_degraded_domain_error(self) -> None:
        outcome = evaluate_valuation_for_workflow(
            policy=FailingValuationPolicy(InsufficientSoldEvidenceError()),
            evidence=[evidence("one")],
            identification_confidence=0.42,
            contemplated_bid=None,
            existing_warnings=["existing"],
        )

        self.assertEqual(outcome.valuation, None)
        self.assertEqual(outcome.evidence, None)
        self.assertIsNotNone(outcome.error)
        self.assertEqual(outcome.error.code, "INSUFFICIENT_SOLD_REFERENCES")
        self.assertEqual(outcome.warnings, ["existing"])
        self.assertEqual(outcome.timing_status, "error")
        self.assertEqual(outcome.provider_state, "degraded")
        self.assertEqual(outcome.progress_state, "degraded")

    def test_evaluate_repriced_valuation_for_workflow_updates_evidence_on_success(self) -> None:
        policy = SuccessfulValuationPolicy("sold_transaction")
        repriced_evidence = [
            evidence("sold-one").model_copy(update={"evidence_kind": "sold_transaction"})
        ]

        outcome = evaluate_repriced_valuation_for_workflow(
            policy=policy,
            repriced_evidence=repriced_evidence,
            identification_confidence=0.72,
            contemplated_bid=None,
            existing_warnings=["existing"],
        )

        self.assertIsNotNone(outcome.valuation)
        self.assertEqual(outcome.evidence, repriced_evidence)
        self.assertEqual(outcome.error, None)
        self.assertEqual(outcome.timing_status, "success")
        self.assertEqual(outcome.provider_state, "valued")
        self.assertEqual(outcome.progress_state, "verified")
        self.assertEqual(
            outcome.warnings,
            ["existing", REPRICED_ESTIMATE_UPDATED_WARNING],
        )

    def test_evaluate_repriced_valuation_for_workflow_retains_fast_estimate_on_failure(self) -> None:
        outcome = evaluate_repriced_valuation_for_workflow(
            policy=FailingValuationPolicy(RuntimeError("bad repriced evidence")),
            repriced_evidence=[evidence("one")],
            identification_confidence=0.72,
            contemplated_bid=None,
            existing_warnings=["existing"],
        )

        self.assertEqual(outcome.valuation, None)
        self.assertEqual(outcome.evidence, None)
        self.assertEqual(outcome.error, None)
        self.assertEqual(
            outcome.warnings,
            ["existing", REPRICED_VALUATION_FAILED_WARNING],
        )
        self.assertEqual(outcome.timing_status, "error")
        self.assertEqual(outcome.provider_state, "valued")
        self.assertEqual(outcome.progress_state, "verified")
        self.assertEqual(outcome.risk_flags, ["repricing_failed_fast_estimate_retained"])

    def test_late_sold_success_warnings_removes_active_only_warning_after_sold_upgrade(self) -> None:
        warnings = late_sold_success_warnings(
            existing_warnings=["existing", ACTIVE_LISTING_PROXY_WARNING],
            result=valuation_result("sold_transaction"),
            cache_warning="cache hit",
        )

        self.assertEqual(warnings, ["existing", "cache hit"])

    def test_late_sold_warning_constants_preserve_user_facing_copy(self) -> None:
        self.assertIn("still unavailable", LATE_SOLD_STILL_UNAVAILABLE_WARNING)
        self.assertIn("did not meet valuation thresholds", LATE_SOLD_BELOW_THRESHOLDS_WARNING)

    def test_ai_refinement_outcomes_preserve_copy_state_and_risk_flags(self) -> None:
        failed = ai_refinement_failed_outcome(
            current_state="fast_priced",
            existing_warnings=["existing"],
        )
        retained = ai_refinement_retained_outcome(
            current_state="fast_priced",
            existing_warnings=["existing"],
        )
        valuation_failed = ai_refinement_valuation_failed_outcome(
            current_state="completed",
            existing_warnings=["existing"],
        )
        active_success = ai_refinement_success_outcome(
            existing_warnings=["existing"],
            result=valuation_result("active_listing_proxy"),
        )
        sold_success = ai_refinement_success_outcome(
            existing_warnings=["existing"],
            result=valuation_result("sold_transaction"),
        )

        self.assertEqual(failed.state, "fast_priced")
        self.assertEqual(failed.state_reason, "unknown")
        self.assertEqual(failed.warnings, ["existing", AI_REFINEMENT_FAILED_WARNING])
        self.assertEqual(failed.risk_flag, None)

        self.assertEqual(retained.state, "verified")
        self.assertEqual(retained.provider_state, "valued")
        self.assertEqual(
            retained.warnings,
            ["existing", AI_REFINEMENT_RETAINED_WARNING],
        )
        self.assertEqual(retained.risk_flag, None)

        self.assertEqual(valuation_failed.state, "completed")
        self.assertEqual(valuation_failed.provider_state, "degraded")
        self.assertEqual(
            valuation_failed.warnings,
            ["existing", AI_REFINEMENT_VALUATION_FAILED_WARNING],
        )
        self.assertEqual(
            valuation_failed.risk_flag,
            "ai_refinement_valuation_failed",
        )

        self.assertEqual(active_success.state, "verified")
        self.assertEqual(active_success.provider_state, "valued")
        self.assertEqual(
            active_success.warnings,
            ["existing", AI_REFINEMENT_UPDATED_WARNING, ACTIVE_LISTING_PROXY_WARNING],
        )
        self.assertEqual(active_success.risk_flag, "ai_evidence_refined")
        self.assertEqual(
            sold_success.warnings,
            ["existing", AI_REFINEMENT_UPDATED_WARNING],
        )

    def test_identity_correction_warning_helpers_preserve_deduped_copy(self) -> None:
        failed = identity_correction_repricing_failed_warnings(["existing"])
        success = identity_correction_success_warnings(
            existing_warnings=[IDENTITY_CORRECTION_RERUN_WARNING],
            result=valuation_result("active_listing_proxy"),
        )
        valuation_failed = identity_correction_valuation_failed_warnings(
            [IDENTITY_CORRECTION_RERUN_WARNING]
        )

        self.assertEqual(
            failed,
            ["existing", IDENTITY_CORRECTION_REPRICING_FAILED_WARNING],
        )
        self.assertEqual(
            success,
            [IDENTITY_CORRECTION_RERUN_WARNING, ACTIVE_LISTING_PROXY_WARNING],
        )
        self.assertEqual(valuation_failed, [IDENTITY_CORRECTION_RERUN_WARNING])

    def test_identity_correction_outcomes_preserve_state_provider_and_warnings(self) -> None:
        repricing_failed = identity_correction_repricing_failed_outcome(["existing"])
        success = identity_correction_success_outcome(
            existing_warnings=["existing"],
            result=valuation_result("active_listing_proxy"),
        )
        valuation_failed = identity_correction_valuation_failed_outcome(["existing"])

        self.assertEqual(repricing_failed.state, "degraded")
        self.assertEqual(repricing_failed.state_reason, "identity_correction_priced")
        self.assertEqual(repricing_failed.provider_state, "degraded")
        self.assertEqual(
            repricing_failed.warnings,
            ["existing", IDENTITY_CORRECTION_REPRICING_FAILED_WARNING],
        )

        self.assertEqual(success.state, "completed")
        self.assertEqual(success.state_reason, "identity_correction_priced")
        self.assertEqual(success.provider_state, "valued")
        self.assertEqual(
            success.warnings,
            [
                "existing",
                IDENTITY_CORRECTION_RERUN_WARNING,
                ACTIVE_LISTING_PROXY_WARNING,
            ],
        )

        self.assertEqual(valuation_failed.state, "degraded")
        self.assertEqual(valuation_failed.state_reason, "identity_correction_priced")
        self.assertEqual(valuation_failed.provider_state, "degraded")
        self.assertEqual(
            valuation_failed.warnings,
            ["existing", IDENTITY_CORRECTION_RERUN_WARNING],
        )


if __name__ == "__main__":
    unittest.main()
