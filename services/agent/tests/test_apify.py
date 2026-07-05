from __future__ import annotations

import json
import unittest

import httpx

from flipradar_agent.apify import (
    APIFY_RUN_URL,
    ApifyAdapterError,
    ApifyCredentials,
    ApifySoldListingsAdapter,
    title_identity_match,
)
from flipradar_agent.comp import CompQuery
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
        self.assertEqual(profiled_miss, 0.0)
        self.assertEqual(profiled_hit, 1.0)
        self.assertEqual(alias_hit, 1.0)

    def test_adapter_uses_candidate_identity_profile(self) -> None:
        adapter = self.adapter(lambda _: httpx.Response(200, json=sold_items()))
        evidence = adapter.retrieve(
            query(identity_anchors=["prince", "skyline", "gt"])
        )
        self.assertEqual(evidence[0].identity_match, 0.0)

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

        self.adapter(handler).retrieve(query("Hot\x00 Wheels\n" + ("x" * 300)))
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


if __name__ == "__main__":
    unittest.main()
