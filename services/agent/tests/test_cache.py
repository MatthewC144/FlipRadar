from __future__ import annotations

import threading
import time
import tempfile
import unittest
from pathlib import Path

from flipradar_agent.cache import (
    CachedCompProvider,
    CachedRecognitionAdapter,
    CompCache,
    RecognitionCache,
    comp_cache_key,
    recognition_cache_key,
)
from flipradar_agent.comp import CompQuery
from flipradar_agent.recognition import RecognitionResult
from flipradar_agent.storage import AgentStorage
from flipradar_contracts import Candidate, Money, PriceEvidence


def recognition_result(
    *,
    disposition: str = "confirmed",
    candidates: tuple[Candidate, ...] | None = None,
) -> RecognitionResult:
    return RecognitionResult(
        candidates=candidates
        if candidates is not None
        else (
            Candidate(
                item_id="hot-wheels-test",
                display_name="Hot Wheels Ferrari F40",
                condition="carded",
                confidence=0.92,
            ),
        ),
        disposition=disposition,
        recognition_mode="live",
        adapter_id="test-recognition",
        artifact_id="test-artifact",
        artifact_sha256=None,
    )


class CountingRecognitionAdapter:
    adapter_id = "test-recognition"
    recognition_mode = "live"

    def __init__(self) -> None:
        self.calls = 0

    def recognize(self, frame: bytes) -> RecognitionResult:
        self.calls += 1
        return recognition_result()


def price_evidence(
    *,
    evidence_kind: str = "active_listing_proxy",
    amount: str = "12.99",
) -> PriceEvidence:
    return PriceEvidence(
        evidence_kind=evidence_kind,
        price_basis="active_asking"
        if evidence_kind == "active_listing_proxy"
        else "sold_item_price",
        amount=Money(amount=amount, currency="USD"),
        source="test",
        provider_item_ref="test-1",
        retrieved_at="2026-07-08T12:00:00+00:00",
        identity_match=0.9,
        provider_operation="test",
        provider_endpoint="test",
        marketplace="ebay.com",
        sold_at="2026-07-07T12:00:00+00:00"
        if evidence_kind == "sold_transaction"
        else None,
        source_title="Hot Wheels Ferrari F40",
    )


class CountingCompProvider:
    adapter_id = "test-active-shopping-provider"

    def __init__(self) -> None:
        self.calls = 0

    def retrieve(self, query: CompQuery) -> list[PriceEvidence]:
        self.calls += 1
        return [price_evidence()]


class BlockingRefreshCompProvider:
    adapter_id = "test-active-shopping-provider"

    def __init__(self) -> None:
        self.calls = 0
        self.started = threading.Event()
        self.release = threading.Event()

    def retrieve(self, query: CompQuery) -> list[PriceEvidence]:
        del query
        self.calls += 1
        self.started.set()
        self.release.wait(timeout=2)
        return [price_evidence(amount="99.99")]


class RecognitionCacheTests(unittest.TestCase):
    def test_recognition_cache_miss_put_and_fresh_hit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()
            cache = RecognitionCache(storage)

            lookup = cache.get("test-recognition", "a" * 64)
            self.assertEqual(lookup.state, "miss")
            self.assertIsNone(lookup.value)

            cache.put("test-recognition", "a" * 64, recognition_result())

            lookup = cache.get("test-recognition", "a" * 64)
            self.assertEqual(lookup.state, "fresh_hit")
            self.assertIsNotNone(lookup.value)
            assert lookup.value is not None
            self.assertEqual(
                lookup.value.candidates[0].display_name,
                "Hot Wheels Ferrari F40",
            )

            with storage.connect() as connection:
                row = connection.execute(
                    """
                    SELECT hit_count, last_hit_at
                    FROM recognition_cache
                    WHERE cache_key = ?
                    """,
                    (recognition_cache_key("test-recognition", "a" * 64),),
                ).fetchone()
            self.assertEqual(row["hit_count"], 1)
            self.assertIsNotNone(row["last_hit_at"])

    def test_recognition_cache_does_not_store_unsupported_results(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()
            cache = RecognitionCache(storage)

            cache.put(
                "test-recognition",
                "b" * 64,
                recognition_result(disposition="unsupported", candidates=()),
            )

            self.assertEqual(cache.get("test-recognition", "b" * 64).state, "miss")

    def test_expired_recognition_cache_is_not_returned(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()
            cache = RecognitionCache(storage)

            cache.put("test-recognition", "c" * 64, recognition_result(), ttl_seconds=1)
            with storage.connect() as connection:
                connection.execute(
                    """
                    UPDATE recognition_cache
                    SET expires_at = '2026-01-01T00:00:00+00:00'
                    WHERE cache_key = ?
                    """,
                    (recognition_cache_key("test-recognition", "c" * 64),),
                )
                connection.commit()

            lookup = cache.get("test-recognition", "c" * 64)

            self.assertEqual(lookup.state, "expired")
            self.assertIsNone(lookup.value)

    def test_cached_recognition_adapter_reuses_cached_result(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()
            inner = CountingRecognitionAdapter()
            adapter = CachedRecognitionAdapter(
                inner,
                RecognitionCache(storage),
                ttl_seconds=60,
            )
            frame = b"same-frame"

            first = adapter.recognize(frame)
            first_cache_state = adapter.last_cache_state
            second = adapter.recognize(frame)

            self.assertEqual(first_cache_state, "miss")
            self.assertEqual(adapter.last_cache_state, "fresh_hit")
            self.assertEqual(inner.calls, 1)
            self.assertEqual(first.candidates[0], second.candidates[0])
            with storage.connect() as connection:
                rows = connection.execute(
                    """
                    SELECT provider_id, stage, status, cache_state, normalized_count
                    FROM provider_timings
                    WHERE provider_id = ?
                    ORDER BY id
                    """,
                    (inner.adapter_id,),
                ).fetchall()
            self.assertEqual([row["cache_state"] for row in rows], ["miss", "fresh_hit"])
            self.assertEqual([row["stage"] for row in rows], ["recognize_item", "recognize_item"])
            self.assertEqual([row["status"] for row in rows], ["success", "success"])
            self.assertEqual([row["normalized_count"] for row in rows], [1, 1])


class CompCacheTests(unittest.TestCase):
    def test_comp_cache_miss_put_and_fresh_hit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()
            cache = CompCache(storage)
            keyword = "Hot Wheels Ferrari F40"

            lookup = cache.get(
                "test-active-shopping-provider",
                "active_listing_proxy",
                keyword,
            )
            self.assertEqual(lookup.state, "miss")

            cache.put(
                "test-active-shopping-provider",
                "active_listing_proxy",
                keyword,
                [price_evidence()],
                ttl_seconds=600,
                stale_after_seconds=300,
            )

            lookup = cache.get(
                "test-active-shopping-provider",
                "active_listing_proxy",
                keyword,
            )

            self.assertEqual(lookup.state, "fresh_hit")
            self.assertIsNotNone(lookup.value)
            assert lookup.value is not None
            self.assertEqual(lookup.value[0].amount.amount, "12.99")
            with storage.connect() as connection:
                row = connection.execute(
                    """
                    SELECT hit_count, last_hit_at
                    FROM comp_cache
                    WHERE cache_key = ?
                    """,
                    (
                        comp_cache_key(
                            "test-active-shopping-provider",
                            "active_listing_proxy",
                            keyword,
                        ),
                    ),
                ).fetchone()
            self.assertEqual(row["hit_count"], 1)
            self.assertIsNotNone(row["last_hit_at"])

    def test_comp_cache_reports_stale_and_expired_states(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()
            cache = CompCache(storage)
            keyword = "Hot Wheels Ferrari F40"
            key = comp_cache_key(
                "test-active-shopping-provider",
                "active_listing_proxy",
                keyword,
            )
            cache.put(
                "test-active-shopping-provider",
                "active_listing_proxy",
                keyword,
                [price_evidence()],
                ttl_seconds=600,
                stale_after_seconds=300,
            )
            with storage.connect() as connection:
                connection.execute(
                    """
                    UPDATE comp_cache
                    SET stale_after = '2026-01-01T00:00:00+00:00',
                        expires_at = '2099-01-01T00:00:00+00:00'
                    WHERE cache_key = ?
                    """,
                    (key,),
                )
                connection.commit()

            stale = cache.get(
                "test-active-shopping-provider",
                "active_listing_proxy",
                keyword,
            )

            self.assertEqual(stale.state, "stale_hit")
            self.assertIsNotNone(stale.value)

            with storage.connect() as connection:
                connection.execute(
                    """
                    UPDATE comp_cache
                    SET expires_at = '2026-01-01T00:00:00+00:00'
                    WHERE cache_key = ?
                    """,
                    (key,),
                )
                connection.commit()

            expired = cache.get(
                "test-active-shopping-provider",
                "active_listing_proxy",
                keyword,
            )

            self.assertEqual(expired.state, "expired")
            self.assertIsNone(expired.value)

    def test_cached_comp_provider_reuses_fresh_cached_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()
            inner = CountingCompProvider()
            provider = CachedCompProvider(
                inner,
                CompCache(storage),
                evidence_kind="active_listing_proxy",
                ttl_seconds=600,
                stale_after_seconds=300,
            )
            query = CompQuery(
                frame=b"frame",
                candidate=Candidate(
                    item_id="candidate",
                    display_name="Hot Wheels Ferrari F40 | eBay",
                    condition="carded",
                    confidence=0.9,
                ),
            )

            first = provider.retrieve(query)
            first_cache_state = provider.last_cache_state
            second = provider.retrieve(query)

            self.assertEqual(first_cache_state, "miss")
            self.assertEqual(provider.last_cache_state, "fresh_hit")
            self.assertEqual(inner.calls, 1)
            self.assertEqual(first[0], second[0])
            with storage.connect() as connection:
                rows = connection.execute(
                    """
                    SELECT provider_id, stage, status, keyword, cache_state, normalized_count
                    FROM provider_timings
                    WHERE provider_id = ?
                    ORDER BY id
                    """,
                    (inner.adapter_id,),
                ).fetchall()
            self.assertEqual([row["cache_state"] for row in rows], ["miss", "fresh_hit"])
            self.assertEqual([row["stage"] for row in rows], ["retrieve_comps", "retrieve_comps"])
            self.assertEqual([row["status"] for row in rows], ["success", "success"])
            self.assertEqual([row["keyword"] for row in rows], ["hot wheels ferrari f40", "hot wheels ferrari f40"])
            self.assertEqual([row["normalized_count"] for row in rows], [1, 1])

    def test_cached_comp_provider_returns_stale_evidence_and_refreshes_in_background(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()
            cache = CompCache(storage)
            keyword = "Hot Wheels Ferrari F40"
            cache.put(
                "test-active-shopping-provider",
                "active_listing_proxy",
                keyword,
                [price_evidence(amount="12.99")],
                ttl_seconds=600,
                stale_after_seconds=300,
            )
            key = comp_cache_key(
                "test-active-shopping-provider",
                "active_listing_proxy",
                keyword,
            )
            with storage.connect() as connection:
                connection.execute(
                    """
                    UPDATE comp_cache
                    SET stale_after = '2026-01-01T00:00:00+00:00',
                        expires_at = '2099-01-01T00:00:00+00:00'
                    WHERE cache_key = ?
                    """,
                    (key,),
                )
                connection.commit()
            inner = BlockingRefreshCompProvider()
            provider = CachedCompProvider(
                inner,
                cache,
                evidence_kind="active_listing_proxy",
                ttl_seconds=600,
                stale_after_seconds=300,
            )
            query = CompQuery(
                frame=b"frame",
                candidate=Candidate(
                    item_id="candidate",
                    display_name="Hot Wheels Ferrari F40 | eBay",
                    condition="carded",
                    confidence=0.9,
                ),
            )

            returned = provider.retrieve(query)

            self.assertEqual(provider.last_cache_state, "stale_hit")
            self.assertEqual(returned[0].amount.amount, "12.99")
            self.assertTrue(inner.started.wait(timeout=1))
            inner.release.set()
            refreshed = _wait_for_comp_cache_amount(cache, keyword, "99.99")
            self.assertTrue(refreshed)
            with storage.connect() as connection:
                rows = connection.execute(
                    """
                    SELECT status, cache_state, normalized_count
                    FROM provider_timings
                    WHERE provider_id = ?
                    ORDER BY id
                    """,
                    (inner.adapter_id,),
                ).fetchall()
            self.assertEqual(
                [row["cache_state"] for row in rows],
                ["stale_hit", "stale_refresh"],
            )
            self.assertEqual([row["status"] for row in rows], ["success", "success"])
            self.assertEqual([row["normalized_count"] for row in rows], [1, 1])

    def test_cached_comp_provider_avoids_duplicate_stale_refreshes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()
            cache = CompCache(storage)
            keyword = "Hot Wheels Ferrari F40"
            cache.put(
                "test-active-shopping-provider",
                "active_listing_proxy",
                keyword,
                [price_evidence(amount="12.99")],
                ttl_seconds=600,
                stale_after_seconds=300,
            )
            key = comp_cache_key(
                "test-active-shopping-provider",
                "active_listing_proxy",
                keyword,
            )
            with storage.connect() as connection:
                connection.execute(
                    """
                    UPDATE comp_cache
                    SET stale_after = '2026-01-01T00:00:00+00:00',
                        expires_at = '2099-01-01T00:00:00+00:00'
                    WHERE cache_key = ?
                    """,
                    (key,),
                )
                connection.commit()
            inner = BlockingRefreshCompProvider()
            provider = CachedCompProvider(
                inner,
                cache,
                evidence_kind="active_listing_proxy",
                ttl_seconds=600,
                stale_after_seconds=300,
            )
            query = CompQuery(
                frame=b"frame",
                candidate=Candidate(
                    item_id="candidate",
                    display_name="Hot Wheels Ferrari F40",
                    condition="carded",
                    confidence=0.9,
                ),
            )

            first = provider.retrieve(query)
            second = provider.retrieve(query)

            self.assertEqual(first[0].amount.amount, "12.99")
            self.assertEqual(second[0].amount.amount, "12.99")
            self.assertTrue(inner.started.wait(timeout=1))
            self.assertEqual(inner.calls, 1)
            inner.release.set()
            self.assertTrue(_wait_for_comp_cache_amount(cache, keyword, "99.99"))


def _wait_for_comp_cache_amount(
    cache: CompCache,
    keyword: str,
    amount: str,
) -> bool:
    for _ in range(100):
        lookup = cache.get(
            "test-active-shopping-provider",
            "active_listing_proxy",
            keyword,
        )
        if lookup.value is not None and lookup.value[0].amount.amount == amount:
            return True
        time.sleep(0.01)
    return False


if __name__ == "__main__":
    unittest.main()
