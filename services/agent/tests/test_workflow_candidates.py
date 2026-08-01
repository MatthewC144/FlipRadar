from __future__ import annotations

import unittest

from flipradar_agent.identity import IdentityNormalizationResult
from flipradar_agent.workflow.candidates import (
    AMBIGUOUS_VERIFICATION_WARNING,
    INVALID_REPRICE_TARGET_WARNING,
    REPRICE_WITH_VERIFIED_CANDIDATE_WARNING,
    VERIFICATION_BLOCKED_PRICING_WARNING,
    apply_candidate_verification,
    candidate_for_pricing,
    verification_requests_repricing,
)
from flipradar_contracts import (
    Candidate,
    CandidateVerificationResult,
    PricingQueryPlan,
)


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


def candidate(item_id: str = "candidate-1") -> Candidate:
    return Candidate(
        item_id=item_id,
        display_name="Hot Wheels Ferrari F40 Amazon.com",
        condition="carded",
        confidence=0.42,
    )


def confirmed_verification(
    selected_candidate_index: int | None,
    *,
    pricing_allowed: bool = True,
    status: str = "confirmed",
) -> CandidateVerificationResult:
    return CandidateVerificationResult(
        verifier_id="test-verifier",
        status=status,
        selected_candidate_index=selected_candidate_index,
        confidence=0.82,
        pricing_allowed=pricing_allowed,
        supporting_evidence=[],
        conflicts=[],
        missing_evidence=[],
    )


class WorkflowCandidateTests(unittest.TestCase):
    def test_verification_requests_repricing_only_for_confirmed_non_top_selection(self) -> None:
        candidates = [candidate("top"), candidate("second")]

        self.assertFalse(verification_requests_repricing(None, candidates))
        self.assertFalse(
            verification_requests_repricing(confirmed_verification(None), candidates)
        )
        self.assertFalse(
            verification_requests_repricing(confirmed_verification(0), candidates)
        )
        self.assertFalse(
            verification_requests_repricing(
                confirmed_verification(1, pricing_allowed=False),
                candidates,
            )
        )
        self.assertFalse(
            verification_requests_repricing(
                confirmed_verification(1, status="ambiguous"),
                candidates,
            )
        )
        self.assertFalse(
            verification_requests_repricing(confirmed_verification(5), candidates)
        )
        self.assertTrue(
            verification_requests_repricing(confirmed_verification(1), candidates)
        )

    def test_apply_candidate_verification_requests_repricing_and_reorders_candidates(self) -> None:
        candidates = [candidate("top"), candidate("second")]

        decision = apply_candidate_verification(
            candidates=candidates,
            verification=confirmed_verification(1),
            existing_warnings=["existing"],
        )

        self.assertTrue(decision.reprice_requested)
        self.assertEqual([item.item_id for item in decision.candidates], ["second", "top"])
        self.assertEqual(
            decision.warnings,
            ["existing", REPRICE_WITH_VERIFIED_CANDIDATE_WARNING],
        )

    def test_apply_candidate_verification_keeps_fast_estimate_for_ambiguous_result(self) -> None:
        candidates = [candidate("top"), candidate("second")]

        decision = apply_candidate_verification(
            candidates=candidates,
            verification=confirmed_verification(0, status="ambiguous"),
        )

        self.assertFalse(decision.reprice_requested)
        self.assertEqual(decision.candidates, candidates)
        self.assertEqual(decision.warnings, [AMBIGUOUS_VERIFICATION_WARNING])

    def test_apply_candidate_verification_warns_for_invalid_repricing_target(self) -> None:
        candidates = [candidate("top"), candidate("second")]

        decision = apply_candidate_verification(
            candidates=candidates,
            verification=confirmed_verification(5),
        )

        self.assertFalse(decision.reprice_requested)
        self.assertEqual(decision.candidates, candidates)
        self.assertEqual(decision.warnings, [INVALID_REPRICE_TARGET_WARNING])

    def test_apply_candidate_verification_keeps_fast_estimate_when_pricing_blocked(self) -> None:
        candidates = [candidate("top"), candidate("second")]

        decision = apply_candidate_verification(
            candidates=candidates,
            verification=confirmed_verification(1, pricing_allowed=False),
        )

        self.assertFalse(decision.reprice_requested)
        self.assertEqual(decision.candidates, candidates)
        self.assertEqual(decision.warnings, [VERIFICATION_BLOCKED_PRICING_WARNING])

    def test_candidate_for_pricing_prefers_query_plan_primary_query(self) -> None:
        normalizer = FakeNormalizer()
        query_plan = PricingQueryPlan(
            primary_query="hot wheels ferrari f40 collector edition",
            fallback_queries=[],
            required_anchors=["ferrari", "f40"],
            optional_anchors=[],
            excluded_terms=[],
            query_version="test-query-v1",
        )

        priced = candidate_for_pricing(
            candidate(),
            normalization=None,
            normalizer=normalizer,
            query_plan=query_plan,
        )

        self.assertEqual(
            priced.display_name,
            "hot wheels ferrari f40 collector edition",
        )
        self.assertEqual(normalizer.calls, [])

    def test_candidate_for_pricing_uses_existing_matching_normalization(self) -> None:
        normalizer = FakeNormalizer()
        original = candidate()
        normalization = IdentityNormalizationResult(
            provider_id="test-normalizer",
            original_name=original.display_name,
            normalized_identity="hot wheels ferrari f40",
            pricing_keyword="hot wheels ferrari f40",
            confidence=0.8,
            cleaned_title="Hot Wheels Ferrari F40",
            casting_source="Hot Wheels Ferrari F40",
        )

        priced = candidate_for_pricing(
            original,
            normalization=normalization,
            normalizer=normalizer,
        )

        self.assertEqual(priced.display_name, "hot wheels ferrari f40")
        self.assertEqual(normalizer.calls, [])

    def test_candidate_for_pricing_re_normalizes_stale_normalization(self) -> None:
        normalizer = FakeNormalizer()
        stale_normalization = IdentityNormalizationResult(
            provider_id="test-normalizer",
            original_name="Some other title",
            normalized_identity="some other title",
            pricing_keyword="some other title",
            confidence=0.8,
        )

        priced = candidate_for_pricing(
            candidate(),
            normalization=stale_normalization,
            normalizer=normalizer,
        )

        self.assertEqual(priced.display_name, "hot wheels ferrari f40")
        self.assertEqual(normalizer.calls, ["Hot Wheels Ferrari F40 Amazon.com"])


if __name__ == "__main__":
    unittest.main()
