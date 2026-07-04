from __future__ import annotations

import unittest

from flipradar_agent.session_cache import (
    InMemorySessionCache,
    MAX_SESSION_CACHE_TTL_SECONDS,
    MIN_SESSION_CACHE_TTL_SECONDS,
    SessionCacheKey,
    SessionCacheValue,
    fingerprint_candidates,
)
from flipradar_contracts import (
    Candidate,
    Money,
    PriceEvidence,
    PriceInterval,
    ValuationResult,
)


def candidate(
    item_id: str = "hw-porsche-911-rallye",
    display_name: str = "Hot Wheels Porsche 911 Rallye",
    confidence: float = 0.84,
) -> Candidate:
    return Candidate(
        item_id=item_id,
        display_name=display_name,
        condition="carded",
        confidence=confidence,
    )


def evidence(
    evidence_kind: str,
    price_basis: str,
    reference: str,
    amount: str,
) -> PriceEvidence:
    return PriceEvidence(
        evidence_kind=evidence_kind,
        price_basis=price_basis,
        amount=Money(amount=amount, currency="USD"),
        source="fixture",
        provider_item_ref=reference,
        retrieved_at="2026-07-03T00:00:00Z",
        identity_match=0.92,
        provider_operation="fixture",
        provider_endpoint="fixture://pricing",
        marketplace="DEMO",
        sold_at=(
            "2026-07-01T00:00:00Z"
            if evidence_kind == "sold_transaction"
            else None
        ),
        source_title="Hot Wheels Porsche 911 Rallye Carded",
    )


def valuation() -> ValuationResult:
    return ValuationResult(
        evidence_kind="sold_transaction",
        primary_basis="sold_item_price",
        primary_interval=PriceInterval(
            lower=Money(amount="30.00", currency="USD"),
            center=Money(amount="40.00", currency="USD"),
            upper=Money(amount="50.00", currency="USD"),
            sample_count=3,
        ),
        estimated_net_profit=None,
        max_bid=Money(amount="10.83", currency="USD"),
        overall_confidence=0.76,
        policy_version="sold-transaction-v1",
        effective_parameters={"input_evidence_count": 3},
        not_sold_history=False,
    )


class MutableClock:
    def __init__(self, value: float = 1000.0) -> None:
        self.value = value

    def __call__(self) -> float:
        return self.value

    def advance(self, seconds: float) -> None:
        self.value += seconds


class SessionCacheTests(unittest.TestCase):
    def test_key_requires_at_least_one_component_and_normalizes_text(self) -> None:
        with self.assertRaises(ValueError):
            SessionCacheKey().normalized()

        key = SessionCacheKey(
            perceptual_hash="  ABCD  ",
            recognition_fingerprint="\tHot   Wheels\nPorsche ",
            normalized_keyword="  HOT WHEELS   PORSCHE  ",
        )

        self.assertEqual(
            key.normalized(),
            "keyword:hot wheels porsche|phash:abcd|recognition:hot wheels porsche",
        )

    def test_in_memory_cache_hits_and_expires_without_persistence(self) -> None:
        clock = MutableClock()
        cache = InMemorySessionCache(
            ttl_seconds=MIN_SESSION_CACHE_TTL_SECONDS,
            clock=clock,
        )
        key = SessionCacheKey(normalized_keyword="Hot Wheels Porsche")
        value = SessionCacheValue(candidates=(candidate(),))

        self.assertIsNone(cache.get(key))
        cache.set(key, value)
        self.assertEqual(cache.get(key), value)

        clock.advance(MIN_SESSION_CACHE_TTL_SECONDS)

        self.assertIsNone(cache.get(key))
        self.assertEqual(
            cache.stats(),
            cache.stats().__class__(
                hits=1,
                misses=2,
                sets=1,
                expired=1,
                entries=0,
            ),
        )

        fresh_cache = InMemorySessionCache(
            ttl_seconds=MIN_SESSION_CACHE_TTL_SECONDS,
            clock=clock,
        )
        self.assertIsNone(fresh_cache.get(key))

    def test_ttl_must_stay_between_5_and_30_minutes(self) -> None:
        InMemorySessionCache(ttl_seconds=MIN_SESSION_CACHE_TTL_SECONDS)
        InMemorySessionCache(ttl_seconds=MAX_SESSION_CACHE_TTL_SECONDS)

        with self.assertRaises(ValueError):
            InMemorySessionCache(
                ttl_seconds=MIN_SESSION_CACHE_TTL_SECONDS - 1
            )
        with self.assertRaises(ValueError):
            InMemorySessionCache(
                ttl_seconds=MAX_SESSION_CACHE_TTL_SECONDS + 1
            )

    def test_value_splits_sold_and_active_evidence(self) -> None:
        sold = evidence(
            "sold_transaction",
            "sold_item_price",
            "sold-1",
            "35.00",
        )
        active = evidence(
            "active_listing_proxy",
            "active_asking",
            "active-1",
            "50.00",
        )
        value = SessionCacheValue(
            candidates=(candidate(),),
            sold_evidence=(sold,),
            active_evidence=(active,),
            valuation=valuation(),
            provider_latency_ms={"serpapi": 450, "apify": 1200},
            warnings=("Active listings are asking prices, not sold comps.",),
        )

        self.assertEqual(value.sold_evidence, (sold,))
        self.assertEqual(value.active_evidence, (active,))
        self.assertEqual(value.provider_latency_ms["serpapi"], 450)
        self.assertEqual(value.valuation.max_bid.amount, "10.83")

    def test_stats_and_fingerprint_do_not_include_frame_bytes_or_payload(self) -> None:
        cache = InMemorySessionCache()
        stats = cache.stats()

        self.assertNotIn("frame", stats.__dict__)
        self.assertNotIn("bytes", stats.__dict__)
        self.assertNotIn("payload", stats.__dict__)

        first = fingerprint_candidates((candidate(),))
        second = fingerprint_candidates((candidate(),))

        self.assertIsNotNone(first)
        self.assertEqual(first, second)
        self.assertNotIn("Hot Wheels", first or "")
        self.assertNotIn("frame", first or "")


if __name__ == "__main__":
    unittest.main()
