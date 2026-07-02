from __future__ import annotations

import base64
import json
import unittest

import httpx

from flipradar_agent.comp import CompQuery
from flipradar_agent.ebay import (
    PRODUCTION_SEARCH_URL,
    PRODUCTION_TOKEN_URL,
    EbayAdapterError,
    EbayBrowseImageAdapter,
    EbayCredentials,
)
from flipradar_contracts import Candidate


def query() -> CompQuery:
    return CompQuery(
        frame=b"image-bytes",
        candidate=Candidate(
            item_id="hw-demo",
            display_name="Demo",
            condition="carded",
            confidence=0.95,
        ),
    )


def token_response() -> httpx.Response:
    return httpx.Response(
        200,
        json={"access_token": "application-token", "expires_in": 7200},
    )


def browse_response() -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "itemSummaries": [
                {
                    "itemId": "asking-1",
                    "price": {"value": "19.99", "currency": "USD"},
                },
                {
                    "itemId": "auction-1",
                    "price": {"value": "25.00", "currency": "USD"},
                    "currentBidPrice": {"value": "12.50", "currency": "USD"},
                },
                {
                    "itemId": "ignored-currency",
                    "price": {"value": "20.00", "currency": "EUR"},
                },
            ]
        },
    )


class EbayAdapterTests(unittest.TestCase):
    credentials = EbayCredentials("client-id", "client-secret")

    def adapter(self, handler) -> EbayBrowseImageAdapter:
        client = httpx.Client(transport=httpx.MockTransport(handler))
        return EbayBrowseImageAdapter(self.credentials, client=client)

    def test_oauth_image_payload_and_price_basis_mapping(self) -> None:
        requests: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            if str(request.url) == PRODUCTION_TOKEN_URL:
                self.assertIn("Basic ", request.headers["Authorization"])
                self.assertIn(b"grant_type=client_credentials", request.content)
                return token_response()
            self.assertEqual(str(request.url), PRODUCTION_SEARCH_URL)
            self.assertEqual(request.headers["X-EBAY-C-MARKETPLACE-ID"], "EBAY_US")
            self.assertEqual(
                json.loads(request.content)["image"],
                base64.b64encode(b"image-bytes").decode("ascii"),
            )
            return browse_response()

        evidence = self.adapter(handler).retrieve(query())

        self.assertEqual(len(requests), 2)
        self.assertEqual(
            [item.price_basis for item in evidence],
            ["active_asking", "current_bid"],
        )
        self.assertEqual([item.amount.amount for item in evidence], ["19.99", "12.50"])
        self.assertTrue(all(item.source == "ebay_browse_api" for item in evidence))

    def test_token_is_cached_between_searches(self) -> None:
        token_calls = 0

        def handler(request: httpx.Request) -> httpx.Response:
            nonlocal token_calls
            if str(request.url) == PRODUCTION_TOKEN_URL:
                token_calls += 1
                return token_response()
            return browse_response()

        adapter = self.adapter(handler)
        adapter.retrieve(query())
        adapter.retrieve(query())
        self.assertEqual(token_calls, 1)

    def test_search_401_mints_one_new_token(self) -> None:
        token_calls = 0
        search_calls = 0

        def handler(request: httpx.Request) -> httpx.Response:
            nonlocal token_calls, search_calls
            if str(request.url) == PRODUCTION_TOKEN_URL:
                token_calls += 1
                return httpx.Response(
                    200,
                    json={"access_token": f"token-{token_calls}", "expires_in": 7200},
                )
            search_calls += 1
            if search_calls == 1:
                return httpx.Response(401)
            return browse_response()

        evidence = self.adapter(handler).retrieve(query())
        self.assertEqual(len(evidence), 2)
        self.assertEqual((token_calls, search_calls), (2, 2))

    def test_missing_credentials_fails_without_http(self) -> None:
        calls = 0

        def handler(_: httpx.Request) -> httpx.Response:
            nonlocal calls
            calls += 1
            return httpx.Response(500)

        adapter = EbayBrowseImageAdapter(
            None,
            client=httpx.Client(transport=httpx.MockTransport(handler)),
        )
        with self.assertRaisesRegex(EbayAdapterError, "not configured") as raised:
            adapter.retrieve(query())
        self.assertEqual(raised.exception.code, "EBAY_AUTH_FAILED")
        self.assertEqual(calls, 0)

    def test_no_data_returns_empty_evidence(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return token_response() if str(request.url) == PRODUCTION_TOKEN_URL else httpx.Response(200, json={})

        self.assertEqual(self.adapter(handler).retrieve(query()), [])

    def test_rate_limit_and_timeout_are_classified(self) -> None:
        def limited(request: httpx.Request) -> httpx.Response:
            return token_response() if str(request.url) == PRODUCTION_TOKEN_URL else httpx.Response(429)

        with self.assertRaises(EbayAdapterError) as limited_error:
            self.adapter(limited).retrieve(query())
        self.assertEqual(limited_error.exception.code, "COMP_RATE_LIMITED")

        def timeout(request: httpx.Request) -> httpx.Response:
            if str(request.url) == PRODUCTION_TOKEN_URL:
                return token_response()
            raise httpx.ReadTimeout("timeout", request=request)

        with self.assertRaises(EbayAdapterError) as timeout_error:
            self.adapter(timeout).retrieve(query())
        self.assertEqual(timeout_error.exception.code, "COMP_TIMEOUT")

    def test_malformed_responses_are_rejected(self) -> None:
        def malformed_token(_: httpx.Request) -> httpx.Response:
            return httpx.Response(200, json={"expires_in": 7200})

        with self.assertRaises(EbayAdapterError) as token_error:
            self.adapter(malformed_token).retrieve(query())
        self.assertEqual(token_error.exception.code, "COMP_RESPONSE_INVALID")

        def malformed_browse(request: httpx.Request) -> httpx.Response:
            return token_response() if str(request.url) == PRODUCTION_TOKEN_URL else httpx.Response(200, json={"itemSummaries": "wrong"})

        with self.assertRaises(EbayAdapterError) as browse_error:
            self.adapter(malformed_browse).retrieve(query())
        self.assertEqual(browse_error.exception.code, "COMP_RESPONSE_INVALID")


if __name__ == "__main__":
    unittest.main()
