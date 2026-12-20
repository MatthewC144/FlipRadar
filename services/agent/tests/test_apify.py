from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import httpx

from flipradar_agent.apify import (
    APIFY_AUTOMATION_LAB_RUN_URL,
    APIFY_MEMO23_RUN_URL,
    APIFY_RUN_URL,
    ApifyAutomationLabSoldListingsAdapter,
    ApifyAdapterError,
    ApifyCredentials,
    ApifyRunClient,
    ApifySoldListingsAsyncProvider,
    ApifyMemo23SoldListingsAdapter,
    ApifySoldListingsAdapter,
    ShadowCompareSoldProvider,
    ProviderRun,
    sold_listing_relevance,
    title_identity_match,
)
from flipradar_agent.comp import CompDebugLog, CompQuery, canonical_comp_keyword
from flipradar_agent.provider_runs import ProviderRunStore
from flipradar_agent.storage import AgentStorage
from flipradar_contracts import Candidate


def query(
    display_name: str = "Hot Wheels 2024 Porsche 911 Rallye",
    *,
    identity_anchors: list[str] | None = None,
    identity_aliases: list[str] | None = None,
) -> CompQuery:
    return CompQuery(
        frame=b"not-sent-to-apify",
        candidate=Candidate(
            item_id="hw-porsche-demo",
            display_name=display_name,
            condition="carded",
            confidence=0.95,
            identity_anchors=identity_anchors,
            identity_aliases=identity_aliases,
        ),
    )


def sold_items() -> list[dict[str, object]]:
    return [
        {
            "itemId": "sold-1",
            "title": "Hot Wheels 2024 Porsche 911 Rallye New on Card",
            "endedAt": "2026-06-28T12:00:00.000Z",
            "soldPrice": "18.50",
            "soldCurrency": "USD",
            "isBestOfferAccepted": False,
        },
        {
            "itemId": "best-offer-asking-only",
            "title": "Hot Wheels Porsche 911 Rallye",
            "endedAt": "2026-06-27T12:00:00.000Z",
            "soldPrice": "99.00",
            "soldCurrency": "USD",
            "isBestOfferAccepted": True,
        },
        {
            "itemId": "wrong-currency",
            "title": "Hot Wheels Porsche 911 Rallye",
            "endedAt": "2026-06-26T12:00:00.000Z",
            "soldPrice": "20.00",
            "soldCurrency": "EUR",
            "isBestOfferAccepted": False,
        },
    ]


class ApifySoldListingsAdapterTests(unittest.TestCase):
    credentials = ApifyCredentials("apify-test-token")

    def adapter(self, handler, **kwargs) -> ApifySoldListingsAdapter:
        client = httpx.Client(transport=httpx.MockTransport(handler))
        return ApifySoldListingsAdapter(
            self.credentials,
            client=client,
            **kwargs,
        )

    def test_sends_keyword_and_token_then_normalizes_disclosed_sale(self) -> None:
        requests: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            return httpx.Response(200, json=sold_items())

        evidence = self.adapter(handler).retrieve(query())

        self.assertEqual(len(requests), 1)
        request = requests[0]
        self.assertTrue(str(request.url).startswith(APIFY_RUN_URL))
        self.assertEqual(request.url.params["maxItems"], "20")
        self.assertEqual(request.url.params["maxTotalChargeUsd"], "0.09")
        self.assertEqual(
            request.headers["Authorization"],
            "Bearer apify-test-token",
        )
        payload = json.loads(request.content)
        self.assertEqual(
            payload["keywords"],
            ["hot wheels 2024 porsche 911 rallye"],
        )
        self.assertEqual(payload["daysToScrape"], 30)
        self.assertEqual(payload["count"], 20)
        self.assertEqual(payload["minPrice"], 0)
        self.assertNotIn("maxPrice", payload)
        self.assertEqual(payload["itemCondition"], "any")
        self.assertNotIn(b"not-sent-to-apify", request.content)

        self.assertEqual(len(evidence), 1)
        item = evidence[0]
        self.assertEqual(item.evidence_kind, "sold_transaction")
        self.assertEqual(item.price_basis, "sold_item_price")
        self.assertEqual(item.amount.amount, "18.50")
        self.assertEqual(item.source, "apify_community_actor")
        self.assertEqual(item.sold_at, "2026-06-28T12:00:00.000Z")
        self.assertEqual(
            item.source_title,
            "Hot Wheels 2024 Porsche 911 Rallye New on Card",
        )
        self.assertGreater(item.identity_match, 0.8)

    def test_structured_identity_profile_and_safe_fallback(self) -> None:
        generic = title_identity_match(
            "Hot Wheels Premium Car Culture Prince Skyline GT",
            "Hot Wheels Premium Car Culture Nissan Skyline GT-R",
        )
        cleaned_page_title_hit = title_identity_match(
            "1997 Hot Wheels Mixed Signals Series #733 1988 Street Roader #1 Of 4 Unopened. | eBay",
            "1997 Mattel Hot Wheels Mixed Signals Street Roader Jeep Car 1 of 4 #733",
        )
        cleaned_page_title_set = title_identity_match(
            "1997 Hot Wheels Mixed Signals Series #733 1988 Street Roader #1 Of 4 Unopened. | eBay",
            "Hot Wheels Mixed Signals Complete SET OF 4 CARS #733 734 735 736 - 1997",
        )
        profiled_miss = title_identity_match(
            "Hot Wheels Premium Car Culture Prince Skyline GT",
            "Hot Wheels Premium Car Culture Nissan Skyline GT-R",
            identity_anchors=["prince", "skyline", "gt"],
        )
        profiled_hit = title_identity_match(
            "Hot Wheels Premium Car Culture Prince Skyline GT",
            "Hot Wheels Premium Car Culture Prince Skyline GT",
            identity_anchors=["prince", "skyline", "gt"],
        )
        alias_hit = title_identity_match(
            "Hot Wheels Premium Fast and Furious 1966 Impala Sport Coupe",
            "Hot Wheels Fast & Furious 66 Impala",
            identity_anchors=["1966", "impala"],
            identity_aliases=["66 impala"],
        )

        self.assertGreaterEqual(generic, 0.75)
        self.assertGreaterEqual(cleaned_page_title_hit, 0.75)
        self.assertLess(cleaned_page_title_set, 0.75)
        self.assertEqual(profiled_miss, 0.0)
        self.assertEqual(profiled_hit, 1.0)
        self.assertEqual(alias_hit, 1.0)

    def test_adapter_uses_candidate_identity_profile(self) -> None:
        adapter = self.adapter(lambda _: httpx.Response(200, json=sold_items()))
        evidence = adapter.retrieve(
            query(identity_anchors=["prince", "skyline", "gt"])
        )
        self.assertEqual(evidence, [])

    def test_sold_listing_relevance_rejects_profile_miss_and_picklists(self) -> None:
        profile_miss = sold_listing_relevance(
            "Hot Wheels Premium Car Culture Prince Skyline GT",
            "Hot Wheels Premium Car Culture Nissan Skyline GT-R",
            identity_anchors=["prince", "skyline", "gt"],
        )
        picklist = sold_listing_relevance(
            "Hot Wheels Treasure Hunt Ford Mustang GT",
            "HOT WHEELS 2026 Mainlines, Treasure Hunts, Anniversary Releases & More !UPDATED!",
        )

        self.assertFalse(profile_miss.accepted)
        self.assertIn("identity_match_below_threshold", profile_miss.rejection_reasons)
        self.assertFalse(picklist.accepted)
        self.assertIn(
            "marketplace_category_or_picklist_title",
            picklist.rejection_reasons,
        )

    def test_rejects_invalid_cost_cap(self) -> None:
        with self.assertRaisesRegex(ValueError, "max_total_charge_usd"):
            ApifySoldListingsAdapter(
                self.credentials,
                max_total_charge_usd=0,
            )

    def test_best_offer_and_non_usd_are_excluded(self) -> None:
        adapter = self.adapter(lambda _: httpx.Response(200, json=sold_items()))
        evidence = adapter.retrieve(query())
        self.assertEqual([item.provider_item_ref for item in evidence], ["sold-1"])

    def test_keyword_removes_control_characters_and_is_bounded(self) -> None:
        captured: list[dict[str, object]] = []

        def handler(request: httpx.Request) -> httpx.Response:
            captured.append(json.loads(request.content))
            return httpx.Response(200, json=[])

        self.adapter(handler).retrieve(query("Hot\x00 Wheels\n" + ("x" * 230)))
        keyword = captured[0]["keywords"][0]
        self.assertNotIn("\x00", keyword)
        self.assertNotIn("\n", keyword)
        self.assertLessEqual(len(keyword), 120)

    def test_keyword_canonicalizes_lens_page_title_to_product_core(self) -> None:
        captured: list[dict[str, object]] = []

        def handler(request: httpx.Request) -> httpx.Response:
            captured.append(json.loads(request.content))
            return httpx.Response(200, json=[])

        self.adapter(handler).retrieve(
            query("1990 Hot Wheels, Yellow SURF PATROL, Blue & White Card #102, NIP | eBay")
        )

        self.assertEqual(captured[0]["keywords"], ["1990 hot wheels surf patrol 102"])

    def test_keyword_preserves_hot_wheels_identity_anchors(self) -> None:
        self.assertEqual(
            canonical_comp_keyword(
                "Hot Wheels 2007 Treasure Hunt 2005 FORD MUSTANG GT HC27 - B"
            ),
            "hot wheels 2007 treasure hunt 2005 ford mustang gt hc27 b",
        )
        self.assertEqual(
            canonical_comp_keyword(
                "2023 Hot Wheels Premium Custom '62 Chevy Pickup Lucas Oil"
            ),
            "2023 hot wheels premium custom 62 chevy pickup lucas oil",
        )

    def test_missing_token_fails_before_network(self) -> None:
        calls = 0

        def handler(_: httpx.Request) -> httpx.Response:
            nonlocal calls
            calls += 1
            return httpx.Response(500)

        adapter = ApifySoldListingsAdapter(
            None,
            client=httpx.Client(transport=httpx.MockTransport(handler)),
        )
        with self.assertRaises(ApifyAdapterError) as raised:
            adapter.retrieve(query())
        self.assertEqual(raised.exception.code, "COMP_AUTH_FAILED")
        self.assertEqual(calls, 0)

    def test_auth_rate_limit_timeout_and_provider_errors_are_classified(self) -> None:
        cases = [
            (401, "COMP_AUTH_FAILED"),
            (403, "COMP_AUTH_FAILED"),
            (408, "COMP_TIMEOUT"),
            (429, "COMP_RATE_LIMITED"),
            (500, "COMP_PROVIDER_ERROR"),
        ]
        for status, expected in cases:
            with self.subTest(status=status):
                adapter = self.adapter(lambda _, status=status: httpx.Response(status))
                with self.assertRaises(ApifyAdapterError) as raised:
                    adapter.retrieve(query())
                self.assertEqual(raised.exception.code, expected)

        def timeout(request: httpx.Request) -> httpx.Response:
            raise httpx.ReadTimeout("timeout", request=request)

        with self.assertRaises(ApifyAdapterError) as raised:
            self.adapter(timeout).retrieve(query())
        self.assertEqual(raised.exception.code, "COMP_TIMEOUT")

    def test_malformed_and_oversized_responses_are_rejected(self) -> None:
        malformed = self.adapter(
            lambda _: httpx.Response(200, json={"not": "a dataset"})
        )
        with self.assertRaises(ApifyAdapterError) as raised:
            malformed.retrieve(query())
        self.assertEqual(raised.exception.code, "COMP_RESPONSE_INVALID")

        oversized = self.adapter(
            lambda _: httpx.Response(200, content=b"[" + (b" " * 50) + b"]"),
            max_response_bytes=10,
        )
        with self.assertRaises(ApifyAdapterError) as raised:
            oversized.retrieve(query())
        self.assertEqual(raised.exception.code, "COMP_RESPONSE_INVALID")

    def test_invalid_items_are_skipped_without_fabricating_evidence(self) -> None:
        invalid = [
            {"itemId": "missing-fields"},
            {
                "itemId": "bad-date",
                "title": "Hot Wheels Porsche",
                "endedAt": "not-a-date",
                "soldPrice": "20",
                "soldCurrency": "USD",
            },
            {
                "itemId": "negative",
                "title": "Hot Wheels Porsche",
                "endedAt": "2026-06-28T12:00:00Z",
                "soldPrice": "-1",
                "soldCurrency": "USD",
            },
        ]
        adapter = self.adapter(lambda _: httpx.Response(200, json=invalid))
        self.assertEqual(adapter.retrieve(query()), [])


class ApifyAsyncLifecycleTests(unittest.TestCase):
    credentials = ApifyCredentials("apify-test-token")

    def test_run_client_starts_polls_and_fetches_dataset_items(self) -> None:
        requests: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            if request.url.path.endswith("/actors/memo23~ebay-search-scraper-ppe/runs"):
                return httpx.Response(
                    201,
                    json={
                        "data": {
                            "id": "run-1",
                            "status": "RUNNING",
                            "defaultDatasetId": "dataset-1",
                        }
                    },
                )
            if request.url.path.endswith("/actor-runs/run-1"):
                return httpx.Response(
                    200,
                    json={
                        "data": {
                            "id": "run-1",
                            "status": "SUCCEEDED",
                            "defaultDatasetId": "dataset-1",
                        }
                    },
                )
            if request.url.path.endswith("/datasets/dataset-1/items"):
                return httpx.Response(200, json=memo23_items())
            return httpx.Response(404)

        client = ApifyRunClient(
            self.credentials,
            client=httpx.Client(transport=httpx.MockTransport(handler)),
        )
        provider = ApifySoldListingsAsyncProvider(client)

        run = provider.start(query("Hot Wheels Ferrari F40"))
        current = provider.get_run(run.run_id)
        evidence = provider.collect(current, query("Hot Wheels Ferrari F40"))

        self.assertEqual(run.run_id, "run-1")
        self.assertEqual(run.status, "RUNNING")
        self.assertEqual(current.status, "SUCCEEDED")
        self.assertEqual(len(evidence), 1)
        self.assertEqual(evidence[0].provider_operation, "run-sync-get-dataset-items")
        self.assertEqual(evidence[0].provider_item_ref, "memo-sold-1")
        start_request = requests[0]
        self.assertEqual(start_request.method, "POST")
        self.assertIn("maxItems=20", str(start_request.url))
        self.assertIn("maxTotalChargeUsd=0.09", str(start_request.url))
        self.assertEqual(
            start_request.headers["Authorization"],
            "Bearer apify-test-token",
        )
        payload = json.loads(start_request.content)
        self.assertEqual(payload["searchQuery"], "hot wheels ferrari f40")
        self.assertEqual(payload["mode"], "sold")

    def test_async_provider_persists_run_lifecycle(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path.endswith("/actors/memo23~ebay-search-scraper-ppe/runs"):
                return httpx.Response(
                    201,
                    json={
                        "data": {
                            "id": "run-1",
                            "status": "RUNNING",
                            "defaultDatasetId": "dataset-1",
                        }
                    },
                )
            if request.url.path.endswith("/actor-runs/run-1"):
                return httpx.Response(
                    200,
                    json={
                        "data": {
                            "id": "run-1",
                            "status": "SUCCEEDED",
                            "defaultDatasetId": "dataset-1",
                        }
                    },
                )
            if request.url.path.endswith("/datasets/dataset-1/items"):
                return httpx.Response(200, json=memo23_items())
            return httpx.Response(404)

        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()
            run_store = ProviderRunStore(storage)
            provider = ApifySoldListingsAsyncProvider(
                ApifyRunClient(
                    self.credentials,
                    client=httpx.Client(transport=httpx.MockTransport(handler)),
                ),
                run_store=run_store,
            )

            run = provider.start(query("Hot Wheels Ferrari F40"))
            evidence = provider.collect(run, query("Hot Wheels Ferrari F40"))
            record = run_store.get(provider.adapter_id, "run-1")

            self.assertEqual(len(evidence), 1)
            self.assertIsNotNone(record)
            assert record is not None
            self.assertEqual(record.status, "SUCCEEDED")
            self.assertEqual(record.request_json["searchQuery"], "hot wheels ferrari f40")
            self.assertEqual(record.result_json["raw_count"], 4)
            self.assertEqual(record.result_json["normalized_count"], 1)

    def test_async_provider_retrieve_polls_until_succeeded(self) -> None:
        statuses = ["RUNNING", "SUCCEEDED"]

        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path.endswith("/actors/memo23~ebay-search-scraper-ppe/runs"):
                return httpx.Response(
                    201,
                    json={
                        "data": {
                            "id": "run-1",
                            "status": "RUNNING",
                            "defaultDatasetId": "dataset-1",
                        }
                    },
                )
            if request.url.path.endswith("/actor-runs/run-1"):
                status = statuses.pop(0)
                return httpx.Response(
                    200,
                    json={
                        "data": {
                            "id": "run-1",
                            "status": status,
                            "defaultDatasetId": "dataset-1",
                        }
                    },
                )
            if request.url.path.endswith("/datasets/dataset-1/items"):
                return httpx.Response(200, json=memo23_items())
            return httpx.Response(404)

        provider = ApifySoldListingsAsyncProvider(
            ApifyRunClient(
                self.credentials,
                client=httpx.Client(transport=httpx.MockTransport(handler)),
            ),
            poll_interval_seconds=0,
            max_wait_seconds=1,
        )

        evidence = provider.retrieve(query("Hot Wheels Ferrari F40"))

        self.assertEqual(len(evidence), 1)
        self.assertEqual(evidence[0].provider_item_ref, "memo-sold-1")

    def test_async_collect_requires_succeeded_run(self) -> None:
        client = ApifyRunClient(
            self.credentials,
            client=httpx.Client(
                transport=httpx.MockTransport(
                    lambda _: httpx.Response(
                        200,
                        json={
                            "data": {
                                "id": "run-1",
                                "status": "RUNNING",
                                "defaultDatasetId": "dataset-1",
                            }
                        },
                    )
                )
            ),
        )
        provider = ApifySoldListingsAsyncProvider(client)

        with self.assertRaises(ApifyAdapterError) as raised:
            provider.collect(
                ProviderRun(
                    provider_id=provider.adapter_id,
                    actor_id=provider.actor_id,
                    run_id="run-1",
                    status="RUNNING",
                    default_dataset_id="dataset-1",
                ),
                query("Hot Wheels Ferrari F40"),
            )

        self.assertEqual(raised.exception.code, "COMP_PROVIDER_ERROR")


def automation_lab_items() -> list[dict[str, object]]:
    return [
        {
            "itemId": "auto-sold-1",
            "title": "Hot Wheels Turbo Streak 104 Blue Card",
            "soldPrice": 14.25,
            "soldPriceString": "$14.25",
            "soldDate": "Apr 2, 2026",
            "condition": "Pre-Owned",
            "listingType": "Buy It Now",
            "bidsCount": None,
            "shippingCost": "+$5.99 delivery",
            "sellerName": "diecast_seller",
            "url": "https://www.ebay.com/itm/auto-sold-1",
        },
        {
            "itemId": "wrong-currency",
            "title": "Hot Wheels Turbo Streak 104",
            "soldPrice": 14.25,
            "soldPriceString": "EUR 14.25",
            "soldDate": "Apr 2, 2026",
        },
        {
            "itemId": "missing-date",
            "title": "Hot Wheels Turbo Streak 104",
            "soldPrice": 14.25,
            "soldPriceString": "$14.25",
        },
    ]


class ApifyAutomationLabSoldListingsAdapterTests(unittest.TestCase):
    credentials = ApifyCredentials("apify-test-token")

    def adapter(self, handler, **kwargs) -> ApifyAutomationLabSoldListingsAdapter:
        client = httpx.Client(transport=httpx.MockTransport(handler))
        return ApifyAutomationLabSoldListingsAdapter(
            self.credentials,
            client=client,
            **kwargs,
        )

    def test_sends_search_queries_and_normalizes_human_sold_date(self) -> None:
        requests: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            return httpx.Response(200, json=automation_lab_items())

        evidence = self.adapter(handler).retrieve(query("Hot Wheels Turbo Streak 104"))

        self.assertEqual(len(requests), 1)
        request = requests[0]
        self.assertTrue(str(request.url).startswith(APIFY_AUTOMATION_LAB_RUN_URL))
        self.assertEqual(request.url.params["maxItems"], "20")
        self.assertEqual(request.url.params["maxTotalChargeUsd"], "0.08")
        self.assertEqual(
            request.headers["Authorization"],
            "Bearer apify-test-token",
        )
        payload = json.loads(request.content)
        self.assertEqual(payload["searchQueries"], ["hot wheels turbo streak 104"])
        self.assertEqual(payload["maxListingsPerSearch"], 20)
        self.assertEqual(payload["maxSearchPages"], 1)
        self.assertEqual(payload["sort"], "newly_listed")
        self.assertEqual(payload["listingType"], "all")
        self.assertEqual(payload["condition"], [])
        self.assertEqual(payload["minPrice"], 0)
        self.assertNotIn(b"not-sent-to-apify", request.content)

        self.assertEqual(len(evidence), 1)
        item = evidence[0]
        self.assertEqual(item.evidence_kind, "sold_transaction")
        self.assertEqual(item.price_basis, "sold_item_price")
        self.assertEqual(item.amount.amount, "14.25")
        self.assertEqual(item.source, "apify_automation_lab_actor")
        self.assertEqual(item.provider_item_ref, "auto-sold-1")
        self.assertEqual(item.sold_at, "2026-04-02T00:00:00Z")
        self.assertEqual(item.marketplace, "ebay.com")
        self.assertEqual(item.provider_operation, "run-sync-get-dataset-items")
        self.assertGreater(item.identity_match, 0.8)

    def test_rejects_missing_token_before_network(self) -> None:
        calls = 0

        def handler(_: httpx.Request) -> httpx.Response:
            nonlocal calls
            calls += 1
            return httpx.Response(500)

        adapter = ApifyAutomationLabSoldListingsAdapter(
            None,
            client=httpx.Client(transport=httpx.MockTransport(handler)),
        )
        with self.assertRaises(ApifyAdapterError) as raised:
            adapter.retrieve(query())
        self.assertEqual(raised.exception.code, "COMP_AUTH_FAILED")
        self.assertEqual(calls, 0)

    def test_shadow_compare_returns_primary_evidence_only(self) -> None:
        class Provider:
            def __init__(self, adapter_id: str, refs: list[str]) -> None:
                self.adapter_id = adapter_id
                self.refs = refs

            def retrieve(self, _: CompQuery):
                return [
                    ApifyAutomationLabSoldListingsAdapter(
                        ApifyCredentials("x"),
                        client=httpx.Client(
                            transport=httpx.MockTransport(
                                lambda __: httpx.Response(200, json=[])
                            )
                        ),
                    )._normalize_item(
                        {
                            "itemId": ref,
                            "title": "Hot Wheels Turbo Streak 104",
                            "soldPrice": 10,
                            "soldPriceString": "$10.00",
                            "soldDate": "Apr 2, 2026",
                        },
                        query=query("Hot Wheels Turbo Streak 104"),
                        retrieved_at="2026-07-05T00:00:00Z",
                    )
                    for ref in self.refs
                ]

        provider = ShadowCompareSoldProvider(
            Provider("primary", ["primary-1"]),
            Provider("shadow", ["shadow-1", "shadow-2"]),
        )

        evidence = provider.retrieve(query("Hot Wheels Turbo Streak 104"))

        self.assertEqual([item.provider_item_ref for item in evidence], ["primary-1"])


def memo23_items() -> list[dict[str, object]]:
    return [
        {
            "itemId": "memo-sold-1",
            "title": "Hot Wheels Ferrari F40 White Collector 442",
            "priceValue": 18.75,
            "currency": "USD",
            "sold": True,
            "soldDate": "Apr 2, 2026",
            "url": "https://www.ebay.com/itm/memo-sold-1",
            "image": "https://i.ebayimg.com/images/g/demo/s-l225.jpg",
        },
        {
            "itemId": "memo-summary",
            "title": "Sold-price analytics summary",
            "currency": "USD",
        },
        {
            "itemId": "active-row",
            "title": "Hot Wheels Ferrari F40 Active Listing",
            "priceValue": 40.00,
            "currency": "USD",
            "sold": False,
            "soldDate": "Apr 2, 2026",
        },
        {
            "itemId": "wrong-currency",
            "title": "Hot Wheels Ferrari F40",
            "priceValue": 20.00,
            "currency": "GBP",
            "sold": True,
            "soldDate": "Apr 2, 2026",
        },
    ]


class ApifyMemo23SoldListingsAdapterTests(unittest.TestCase):
    credentials = ApifyCredentials("apify-test-token")

    def adapter(self, handler, **kwargs) -> ApifyMemo23SoldListingsAdapter:
        client = httpx.Client(transport=httpx.MockTransport(handler))
        return ApifyMemo23SoldListingsAdapter(
            self.credentials,
            client=client,
            **kwargs,
        )

    def test_sends_fast_sold_search_and_normalizes_listing_rows(self) -> None:
        requests: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            return httpx.Response(200, json=memo23_items())

        evidence = self.adapter(handler).retrieve(query("Hot Wheels Ferrari F40"))

        self.assertEqual(len(requests), 1)
        request = requests[0]
        self.assertTrue(str(request.url).startswith(APIFY_MEMO23_RUN_URL))
        self.assertEqual(request.url.params["maxItems"], "20")
        self.assertEqual(request.url.params["maxTotalChargeUsd"], "0.09")
        self.assertEqual(
            request.headers["Authorization"],
            "Bearer apify-test-token",
        )
        payload = json.loads(request.content)
        self.assertEqual(payload["searchQuery"], "hot wheels ferrari f40")
        self.assertEqual(payload["marketplace"], "ebay.com")
        self.assertEqual(payload["mode"], "sold")
        self.assertEqual(payload["detailedItems"], False)
        self.assertEqual(payload["maxItems"], 20)
        self.assertEqual(payload["minPrice"], 0)
        self.assertEqual(payload["maxRequestRetries"], 5)
        self.assertEqual(payload["proxy"]["apifyProxyGroups"], ["RESIDENTIAL"])
        self.assertEqual(payload["proxy"]["apifyProxyCountry"], "US")
        self.assertNotIn(b"not-sent-to-apify", request.content)

        self.assertEqual(len(evidence), 1)
        item = evidence[0]
        self.assertEqual(item.evidence_kind, "sold_transaction")
        self.assertEqual(item.price_basis, "sold_item_price")
        self.assertEqual(item.amount.amount, "18.75")
        self.assertEqual(item.source, "apify_memo23_actor")
        self.assertEqual(item.provider_item_ref, "memo-sold-1")
        self.assertEqual(item.provider_operation, "run-sync-get-dataset-items")
        self.assertEqual(item.marketplace, "ebay.com")
        self.assertEqual(item.sold_at, "2026-04-02T00:00:00Z")
        self.assertEqual(
            item.provider_endpoint,
            "/v2/actors/memo23~ebay-search-scraper-ppe/run-sync-get-dataset-items",
        )
        self.assertEqual(
            item.image_url,
            "https://i.ebayimg.com/images/g/demo/s-l225.jpg",
        )
        self.assertGreater(item.identity_match, 0.8)

    def test_accepts_string_price_and_iso_sold_date(self) -> None:
        adapter = self.adapter(
            lambda _: httpx.Response(
                200,
                json=[
                    {
                        "listingId": "memo-sold-2",
                        "title": "Hot Wheels Ferrari F40",
                        "price": "$21.50",
                        "currency": "USD",
                        "soldDate": "2026-06-28T12:00:00.000Z",
                    }
                ],
            )
        )

        evidence = adapter.retrieve(query("Hot Wheels Ferrari F40"))

        self.assertEqual(evidence[0].amount.amount, "21.50")
        self.assertEqual(evidence[0].sold_at, "2026-06-28T12:00:00Z")

    def test_accepts_memo23_sold_prefix_date(self) -> None:
        adapter = self.adapter(
            lambda _: httpx.Response(
                200,
                json=[
                    {
                        "itemId": "memo-sold-3",
                        "title": "Hot Wheels Ferrari F40",
                        "priceValue": 8,
                        "currency": "USD",
                        "sold": True,
                        "soldDate": "Sold  6 Jul 2026",
                    }
                ],
            )
        )

        evidence = adapter.retrieve(query("Hot Wheels Ferrari F40"))

        self.assertEqual(evidence[0].sold_at, "2026-07-06T00:00:00Z")

    def test_rejects_noisy_sold_results_before_valuation(self) -> None:
        items = [
            {
                "itemId": "plymouth-gtx",
                "title": "HOT WHEELS 2002 LIMITED EDITION TREASURE HUNT **1971 PLYMOUTH GTX**",
                "priceValue": 17.95,
                "currency": "USD",
                "sold": True,
                "soldDate": "Apr 2, 2026",
            },
            {
                "itemId": "picklist-mainlines",
                "title": "HOT WHEELS 2026 Mainlines, Treasure Hunts, Anniversary Releases & More !UPDATED!",
                "priceValue": 0.99,
                "currency": "USD",
                "sold": True,
                "soldDate": "Apr 2, 2026",
            },
            {
                "itemId": "mustang-gt",
                "title": "2008 Hot Wheels Treasure Hunt #4/12 2005 Ford Mustang GT Gold #164/196",
                "priceValue": 12.50,
                "currency": "USD",
                "sold": True,
                "soldDate": "Apr 2, 2026",
            },
        ]
        evidence = self.adapter(lambda _: httpx.Response(200, json=items)).retrieve(
            query("Hot Wheels Treasure Hunt Ford Mustang GT")
        )

        self.assertEqual([item.provider_item_ref for item in evidence], ["mustang-gt"])

    def test_rejects_custom_chevy_variant_outliers(self) -> None:
        items = [
            {
                "itemId": "prototype",
                "title": "2026 HOT WHEELS PROTO FACTORY TEST RUN RIVET Custom '62 Chevy",
                "priceValue": 250.00,
                "currency": "USD",
                "sold": True,
                "soldDate": "Apr 2, 2026",
            },
            {
                "itemId": "lucas-oil",
                "title": "2023 Hot Wheels Premium Custom '62 Chevy Pickup Lucas Oil",
                "priceValue": 9.99,
                "currency": "USD",
                "sold": True,
                "soldDate": "Apr 2, 2026",
            },
        ]
        evidence = self.adapter(lambda _: httpx.Response(200, json=items)).retrieve(
            query("2023 Hot Wheels Premium Custom '62 Chevy Pickup Lucas Oil")
        )

        self.assertEqual([item.provider_item_ref for item in evidence], ["lucas-oil"])

    def test_debug_log_records_rejected_sold_evidence_summary(self) -> None:
        items = [
            {
                "itemId": "wrong",
                "title": "HOT WHEELS 2002 LIMITED EDITION TREASURE HUNT **1971 PLYMOUTH GTX**",
                "priceValue": 17.95,
                "currency": "USD",
                "sold": True,
                "soldDate": "Apr 2, 2026",
            },
            {
                "itemId": "right",
                "title": "2008 Hot Wheels Treasure Hunt 2005 Ford Mustang GT Gold",
                "priceValue": 12.50,
                "currency": "USD",
                "sold": True,
                "soldDate": "Apr 2, 2026",
            },
        ]
        with tempfile.TemporaryDirectory() as directory:
            adapter = self.adapter(
                lambda _: httpx.Response(200, json=items),
                debug_log=CompDebugLog(Path(directory)),
            )
            adapter.retrieve(query("Hot Wheels Treasure Hunt Ford Mustang GT"))
            rows = [
                json.loads(line)
                for line in (Path(directory) / "comp-timings.ndjson")
                .read_text(encoding="utf-8")
                .splitlines()
            ]

        result = rows[-1]
        self.assertEqual(result["normalized_count"], 1)
        self.assertEqual(result["rejected_count"], 1)
        self.assertEqual(result["rejection_sample"][0]["item_id"], "wrong")
        self.assertIn(
            "missing_model_anchors:ford,gt,mustang",
            result["rejection_sample"][0]["reasons"],
        )

    def test_missing_token_fails_before_network(self) -> None:
        calls = 0

        def handler(_: httpx.Request) -> httpx.Response:
            nonlocal calls
            calls += 1
            return httpx.Response(500)

        adapter = ApifyMemo23SoldListingsAdapter(
            None,
            client=httpx.Client(transport=httpx.MockTransport(handler)),
        )
        with self.assertRaises(ApifyAdapterError) as raised:
            adapter.retrieve(query())
        self.assertEqual(raised.exception.code, "COMP_AUTH_FAILED")
        self.assertEqual(calls, 0)


if __name__ == "__main__":
    unittest.main()
