from __future__ import annotations

import unittest

from flipradar_agent.valuation import (
    ActiveListingProxyValuationPolicy,
    InsufficientActiveListingEvidenceError,
    InsufficientSoldEvidenceError,
    SoldFirstValuationPolicy,
    SoldTransactionValuationPolicy,
    is_excluded_sold_title,
)
from flipradar_contracts import Money, PriceEvidence


def sold(
    reference: str,
    amount: str,
    *,
    identity_match: float = 1.0,
    title: str = "Hot Wheels Porsche 911 Rallye Carded",
    sold_at: str = "2026-06-29T00:00:00Z",
) -> PriceEvidence:
    return PriceEvidence(
        evidence_kind="sold_transaction",
        price_basis="sold_item_price",
        amount=Money(amount=amount, currency="USD"),
        source="fixture",
        provider_item_ref=reference,
        retrieved_at="2026-06-30T00:00:00Z",
        identity_match=identity_match,
        provider_operation="fixture",
        provider_endpoint="fixture://sold",
        marketplace="DEMO",
        sold_at=sold_at,
        source_title=title,
    )


def active(
    reference: str,
    amount: str,
    *,
    identity_match: float = 1.0,
    price_basis: str = "active_asking",
    retrieved_at: str = "2026-07-03T00:00:00Z",
    title: str = "Hot Wheels Porsche 911 Rallye Carded",
) -> PriceEvidence:
    return PriceEvidence(
        evidence_kind="active_listing_proxy",
        price_basis=price_basis,
        amount=Money(amount=amount, currency="USD"),
        source="fixture",
        provider_item_ref=reference,
        retrieved_at=retrieved_at,
        identity_match=identity_match,
        provider_operation="fixture",
        provider_endpoint="fixture://active",
        marketplace="DEMO",
        source_title=title,
    )


class SoldTransactionValuationPolicyTests(unittest.TestCase):
    policy = SoldTransactionValuationPolicy()

    def test_calculates_interval_profit_max_bid_and_confidence(self) -> None:
        evidence = [
            sold("one", "30.00"),
            sold("two", "40.00"),
            sold("three", "50.00"),
        ]

        result = self.policy.evaluate(
            evidence,
            identification_confidence=0.95,
            contemplated_bid=Money(amount="5.00", currency="USD"),
        )

        self.assertEqual(result.evidence_kind, "sold_transaction")
        self.assertEqual(result.primary_basis, "sold_item_price")
        self.assertEqual(result.primary_interval.lower.amount, "35.00")
        self.assertEqual(result.primary_interval.center.amount, "40.00")
        self.assertEqual(result.primary_interval.upper.amount, "45.00")
        self.assertEqual(result.primary_interval.sample_count, 3)
        self.assertEqual(result.estimated_net_profit.amount, "16.30")
        self.assertEqual(result.max_bid.amount, "10.83")
        self.assertAlmostEqual(result.overall_confidence, 0.823, places=4)
        self.assertFalse(result.not_sold_history)
        self.assertEqual(result.policy_version, "sold-transaction-v1")
        self.assertEqual(
            result.effective_parameters["sold_haircut_rate"],
            "0.00",
        )

    def test_is_deterministic_and_bid_is_optional(self) -> None:
        evidence = [
            sold("one", "30.00"),
            sold("two", "40.00"),
            sold("three", "50.00"),
        ]
        first = self.policy.evaluate(
            evidence,
            identification_confidence=0.95,
            contemplated_bid=None,
        )
        second = self.policy.evaluate(
            evidence,
            identification_confidence=0.95,
            contemplated_bid=None,
        )
        self.assertEqual(first, second)
        self.assertIsNone(first.estimated_net_profit)

    def test_tukey_filter_removes_outlier_before_quantiles(self) -> None:
        evidence = [
            sold("one", "10.00"),
            sold("two", "11.00"),
            sold("three", "12.00"),
            sold("four", "13.00"),
            sold("outlier", "100.00"),
        ]

        result = self.policy.evaluate(
            evidence,
            identification_confidence=0.90,
            contemplated_bid=None,
        )

        self.assertEqual(result.primary_interval.sample_count, 4)
        self.assertEqual(result.primary_interval.lower.amount, "10.75")
        self.assertEqual(result.primary_interval.center.amount, "11.50")
        self.assertEqual(result.primary_interval.upper.amount, "12.25")

    def test_quality_filters_reject_low_match_and_v2_title_forms(self) -> None:
        evidence = [
            sold("good-one", "30.00"),
            sold("good-two", "40.00"),
            sold("low-match", "45.00", identity_match=0.4),
            sold("multipack", "5.00", title="Hot Wheels Porsche 2-PK"),
            sold("lot", "70.00", title="Lot of Hot Wheels Porsche cars"),
        ]

        with self.assertRaises(InsufficientSoldEvidenceError):
            self.policy.evaluate(
                evidence,
                identification_confidence=0.95,
                contemplated_bid=None,
            )

    def test_title_policy_v2_matches_confirmed_forms_and_exception(self) -> None:
        self.assertTrue(is_excluded_sold_title("Lot of Hot Wheels Porsche"))
        self.assertTrue(is_excluded_sold_title("Hot Wheels Porsche 2-Pack"))
        self.assertTrue(is_excluded_sold_title("Pick Your Hot Wheels Porsche"))
        self.assertTrue(is_excluded_sold_title("Choose Your Hot Wheels Porsche"))
        self.assertTrue(
            is_excluded_sold_title("Hot Wheels Super Treasure Hunt Porsche")
        )
        self.assertTrue(is_excluded_sold_title("Hot Wheels Porsche Red Edition"))
        self.assertTrue(
            is_excluded_sold_title("Hot Wheels Porsche Target Exclusive")
        )
        self.assertTrue(
            is_excluded_sold_title("Hot Wheels Car Culture Complete Set")
        )
        self.assertFalse(is_excluded_sold_title("Hot Wheels Porsche loose"))
        self.assertFalse(is_excluded_sold_title("Hot Wheels Porsche in Protector"))
        self.assertFalse(
            is_excluded_sold_title(
                "Hot Wheels Team 2-Pack",
                candidate_name="Hot Wheels Team 2-Pack",
            )
        )

    def test_malformed_normalized_amount_is_rejected_as_ineligible(self) -> None:
        malformed = sold("malformed", "30.00").model_copy(
            update={"amount": Money.model_construct(amount="not-money", currency="USD")}
        )
        with self.assertRaises(InsufficientSoldEvidenceError):
            self.policy.evaluate(
                [
                    sold("good-one", "30.00"),
                    sold("good-two", "40.00"),
                    malformed,
                ],
                identification_confidence=0.95,
                contemplated_bid=None,
            )

    def test_confidence_is_capped_for_sold_policy(self) -> None:
        evidence = [
            sold(str(index), "40.00")
            for index in range(10)
        ]
        result = self.policy.evaluate(
            evidence,
            identification_confidence=1.0,
            contemplated_bid=None,
        )
        self.assertEqual(result.overall_confidence, 0.9)


class ActiveListingProxyValuationPolicyTests(unittest.TestCase):
    policy = ActiveListingProxyValuationPolicy()

    def test_calculates_asking_proxy_with_haircut_and_not_sold_marker(self) -> None:
        evidence = [
            active("one", "50.00"),
            active("two", "60.00"),
            active("three", "70.00"),
        ]

        result = self.policy.evaluate(
            evidence,
            identification_confidence=0.80,
            contemplated_bid=Money(amount="10.00", currency="USD"),
        )

        self.assertEqual(result.evidence_kind, "active_listing_proxy")
        self.assertEqual(result.primary_basis, "active_asking")
        self.assertEqual(result.primary_interval.lower.amount, "55.00")
        self.assertEqual(result.primary_interval.center.amount, "60.00")
        self.assertEqual(result.primary_interval.upper.amount, "65.00")
        self.assertEqual(result.primary_interval.sample_count, 3)
        self.assertEqual(result.estimated_net_profit.amount, "17.70")
        self.assertEqual(result.max_bid.amount, "17.13")
        self.assertEqual(result.policy_version, "active-asking-proxy-v1")
        self.assertTrue(result.not_sold_history)
        self.assertEqual(
            result.effective_parameters["proxy_haircut_rate"],
            "0.20",
        )
        self.assertLessEqual(result.overall_confidence, 0.75)

    def test_requires_three_active_asking_references_and_ignores_current_bid(self) -> None:
        evidence = [
            active("one", "50.00"),
            active("bid-one", "12.00", price_basis="current_bid"),
            active("bid-two", "14.00", price_basis="current_bid"),
            active("low-match", "60.00", identity_match=0.20),
            active(
                "rare-variant",
                "500.00",
                title="Hot Wheels Super Treasure Hunt Porsche",
            ),
        ]

        with self.assertRaises(InsufficientActiveListingEvidenceError):
            self.policy.evaluate(
                evidence,
                identification_confidence=0.90,
                contemplated_bid=None,
            )


class SoldFirstValuationPolicyTests(unittest.TestCase):
    policy = SoldFirstValuationPolicy()

    def test_sold_evidence_remains_primary_when_both_lanes_are_available(self) -> None:
        evidence = [
            sold("sold-one", "30.00"),
            sold("sold-two", "40.00"),
            sold("sold-three", "50.00"),
            active("active-one", "90.00"),
            active("active-two", "100.00"),
            active("active-three", "110.00"),
        ]

        result = self.policy.evaluate(
            evidence,
            identification_confidence=0.95,
            contemplated_bid=None,
        )

        self.assertEqual(result.evidence_kind, "sold_transaction")
        self.assertFalse(result.not_sold_history)
        self.assertEqual(result.primary_interval.center.amount, "40.00")

    def test_falls_back_to_active_proxy_when_sold_is_insufficient(self) -> None:
        evidence = [
            sold("sold-one", "30.00"),
            active("active-one", "50.00"),
            active("active-two", "60.00"),
            active("active-three", "70.00"),
        ]

        result = self.policy.evaluate(
            evidence,
            identification_confidence=0.80,
            contemplated_bid=None,
        )

        self.assertEqual(result.evidence_kind, "active_listing_proxy")
        self.assertTrue(result.not_sold_history)


if __name__ == "__main__":
    unittest.main()
