from __future__ import annotations

import unittest
from unittest.mock import patch

import httpx

from flipradar_agent.comp import CompositeCompProvider, CompQuery
from flipradar_agent.shopping import (
    EBAY_SEARCH_ENDPOINT,
    SERPAPI_SHOPPING_ENDPOINT,
    SERPER_SHOPPING_ENDPOINT,
    EbayHtmlActiveListingsAdapter,
    EbayHtmlActiveListingsError,
    SerpApiGoogleShoppingLightAdapter,
    SerpApiShoppingCredentials,
    SerpApiShoppingError,
    SerperGoogleShoppingAdapter,
    SerperShoppingCredentials,
    SerperShoppingError,
)
from flipradar_contracts import Candidate, Money, PriceEvidence


def query(
    display_name: str = "Hot Wheels 2024 Porsche 911 Rallye",
    *,
    identity_anchors: list[str] | None = None,
) -> CompQuery:
    return CompQuery(
        frame=b"not-sent-to-shopping-provider",
        candidate=Candidate(
            item_id="hw-porsche-demo",
            display_name=display_name,
            condition="carded",
            confidence=0.82,
            identity_anchors=identity_anchors,
        ),
    )


def active(
    reference: str = "active-1",
    amount: str = "19.99",
) -> PriceEvidence:
    return PriceEvidence(
        evidence_kind="active_listing_proxy",
        price_basis="active_asking",
        amount=Money(amount=amount, currency="USD"),
        source="fixture",
        provider_item_ref=reference,
        retrieved_at="2026-07-04T00:00:00Z",
        identity_match=1.0,
        provider_operation="fixture",
        provider_endpoint="fixture://active",
        marketplace="DEMO",
        source_title="Hot Wheels 2024 Porsche 911 Rallye",
    )


class SerpApiGoogleShoppingLightAdapterTests(unittest.TestCase):
    credentials = SerpApiShoppingCredentials("serpapi-test-key")

    def adapter(self, handler, **kwargs) -> SerpApiGoogleShoppingLightAdapter:
        client = httpx.Client(transport=httpx.MockTransport(handler))
        return SerpApiGoogleShoppingLightAdapter(
            self.credentials,
            client=client,
            **kwargs,
        )

    def test_sends_bounded_text_query_and_normalizes_active_asking(self) -> None:
        requests: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            return httpx.Response(
                200,
                json={
                    "shopping_results": [
                        {
                            "position": 1,
                            "title": "Hot Wheels 2024 Porsche 911 Rallye New Card",
                            "price": "$18.50",
                            "extracted_price": 18.5,
                            "source": "Toy Store",
                            "product_link": "https://example.invalid/product",
                            "thumbnail": "https://example.invalid/image.jpg",
                            "product_id": "product-1",
                        },
                        {
                            "position": 2,
                            "title": "Hot Wheels Porsche 911 Rallye",
                            "price": "EUR 20.00",
                            "product_id": "wrong-currency",
                        },
                    ],
                    "inline_shopping_results": [
                        {
                            "position": 3,
                            "title": "Hot Wheels 2024 Porsche 911 Rallye",
                            "price": "$21.00",
                            "product_id": "inline-1",
                        }
                    ],
                },
            )

        evidence = self.adapter(handler).retrieve(query())

        self.assertEqual(len(requests), 1)
        request = requests[0]
        self.assertEqual(str(request.url).split("?")[0], SERPAPI_SHOPPING_ENDPOINT)
        self.assertEqual(request.url.params["engine"], "google_shopping_light")
        self.assertEqual(request.url.params["q"], "hot wheels 2024 porsche 911 rallye")
        self.assertEqual(request.url.params["gl"], "us")
        self.assertEqual(request.url.params["hl"], "en")
        self.assertEqual(request.url.params["num"], "40")
        self.assertNotIn("no_cache", request.url.params)
        self.assertNotIn(b"not-sent-to-shopping-provider", request.content)

        self.assertEqual(len(evidence), 2)
        first = evidence[0]
        self.assertEqual(first.evidence_kind, "active_listing_proxy")
        self.assertEqual(first.price_basis, "active_asking")
        self.assertEqual(first.amount.amount, "18.50")
        self.assertEqual(first.source, "serpapi_google_shopping_light")
        self.assertEqual(first.provider_item_ref, "product-1")
        self.assertEqual(first.provider_operation, "google_shopping_light")
        self.assertEqual(
            first.provider_endpoint,
            "/search?engine=google_shopping_light",
        )
        self.assertEqual(first.marketplace, "google.com/shopping")
        self.assertIsNone(first.sold_at)
        self.assertEqual(
            first.source_title,
            "Hot Wheels 2024 Porsche 911 Rallye New Card",
        )
        self.assertEqual(first.image_url, "https://example.invalid/image.jpg")
        self.assertGreater(first.identity_match, 0.8)
        serialized = first.model_dump_json()
        self.assertNotIn("product_link", serialized)
        self.assertNotIn("thumbnail", serialized)
        self.assertIn("https://example.invalid/image.jpg", serialized)

    def test_uses_candidate_identity_profile_and_filters_bad_prices(self) -> None:
        adapter = self.adapter(
            lambda _: httpx.Response(
                200,
                json={
                    "shopping_results": [
                        {
                            "position": 1,
                            "title": "Hot Wheels Premium Nissan Skyline GT-R",
                            "price": "$20.00",
                        },
                        {
                            "position": 2,
                            "title": "Hot Wheels Premium Prince Skyline GT",
                            "price": "$24.99",
                        },
                        {
                            "position": 3,
                            "title": "Hot Wheels Premium Prince Skyline GT",
                            "price": "$0.00",
                        },
                    ]
                },
            )
        )

        evidence = adapter.retrieve(
            query(
                "Hot Wheels Premium Prince Skyline GT",
                identity_anchors=["prince", "skyline", "gt"],
            )
        )

        self.assertEqual(len(evidence), 2)
        self.assertEqual(evidence[0].identity_match, 0.0)
        self.assertEqual(evidence[1].identity_match, 1.0)
        self.assertEqual(evidence[1].provider_item_ref, "shopping-position-2")

    def test_keyword_removes_control_characters_and_is_bounded(self) -> None:
        captured: list[httpx.QueryParams] = []

        def handler(request: httpx.Request) -> httpx.Response:
            captured.append(request.url.params)
            return httpx.Response(200, json={"shopping_results": []})

        self.adapter(handler).retrieve(query("Hot\x00 Wheels\n" + ("x" * 300)))
        keyword = captured[0]["q"]
        self.assertNotIn("\x00", keyword)
        self.assertNotIn("\n", keyword)
        self.assertLessEqual(len(keyword), 120)

    def test_missing_key_fails_before_network(self) -> None:
        calls = 0

        def handler(_: httpx.Request) -> httpx.Response:
            nonlocal calls
            calls += 1
            return httpx.Response(500)

        adapter = SerpApiGoogleShoppingLightAdapter(
            None,
            client=httpx.Client(transport=httpx.MockTransport(handler)),
        )
        with self.assertRaises(SerpApiShoppingError) as raised:
            adapter.retrieve(query())
        self.assertEqual(raised.exception.code, "COMP_AUTH_FAILED")
        self.assertEqual(calls, 0)

    def test_http_timeout_and_malformed_responses_are_classified(self) -> None:
        cases = [
            (401, "COMP_AUTH_FAILED"),
            (403, "COMP_AUTH_FAILED"),
            (408, "COMP_TIMEOUT"),
            (429, "COMP_RATE_LIMITED"),
            (500, "COMP_PROVIDER_ERROR"),
        ]
        for status, expected in cases:
            with self.subTest(status=status):
                adapter = self.adapter(
                    lambda _, status=status: httpx.Response(status)
                )
                with self.assertRaises(SerpApiShoppingError) as raised:
                    adapter.retrieve(query())
                self.assertEqual(raised.exception.code, expected)

        def timeout(request: httpx.Request) -> httpx.Response:
            raise httpx.ReadTimeout("timeout", request=request)

        with self.assertRaises(SerpApiShoppingError) as raised:
            self.adapter(timeout).retrieve(query())
        self.assertEqual(raised.exception.code, "COMP_TIMEOUT")

        malformed = self.adapter(lambda _: httpx.Response(200, json=[]))
        with self.assertRaises(SerpApiShoppingError) as raised:
            malformed.retrieve(query())
        self.assertEqual(raised.exception.code, "COMP_RESPONSE_INVALID")

        oversized = self.adapter(
            lambda _: httpx.Response(200, content=b"{" + (b" " * 50) + b"}"),
            max_response_bytes=10,
        )
        with self.assertRaises(SerpApiShoppingError) as raised:
            oversized.retrieve(query())
        self.assertEqual(raised.exception.code, "COMP_RESPONSE_INVALID")


class SerperGoogleShoppingAdapterTests(unittest.TestCase):
    credentials = SerperShoppingCredentials("serper-test-key")

    def adapter(self, handler, **kwargs) -> SerperGoogleShoppingAdapter:
        client = httpx.Client(transport=httpx.MockTransport(handler))
        return SerperGoogleShoppingAdapter(
            self.credentials,
            client=client,
            **kwargs,
        )

    def test_posts_bounded_text_query_and_normalizes_shopping_results(self) -> None:
        requests: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            return httpx.Response(
                200,
                json={
                    "shopping": [
                        {
                            "position": 1,
                            "title": "Hot Wheels 2024 Porsche 911 Rallye Carded",
                            "price": "$19.99",
                            "source": "Toy Shop",
                            "link": "https://example.invalid/product",
                            "imageUrl": "https://example.invalid/image.jpg",
                            "productId": "serper-product-1",
                        },
                        {
                            "position": 2,
                            "title": "Hot Wheels Porsche",
                            "price": "EUR 20.00",
                            "productId": "wrong-currency",
                        },
                    ]
                },
            )

        evidence = self.adapter(handler).retrieve(query())

        self.assertEqual(len(requests), 1)
        request = requests[0]
        self.assertEqual(str(request.url), SERPER_SHOPPING_ENDPOINT)
        self.assertEqual(request.headers["X-API-KEY"], "serper-test-key")
        self.assertEqual(request.headers["Content-Type"], "application/json")
        self.assertEqual(
            request.content,
            b'{"q":"hot wheels 2024 porsche 911 rallye","num":40}',
        )
        self.assertNotIn(b"not-sent-to-shopping-provider", request.content)

        self.assertEqual(len(evidence), 1)
        item = evidence[0]
        self.assertEqual(item.evidence_kind, "active_listing_proxy")
        self.assertEqual(item.price_basis, "active_asking")
        self.assertEqual(item.amount.amount, "19.99")
        self.assertEqual(item.source, "serper_google_shopping")
        self.assertEqual(item.provider_item_ref, "serper-product-1")
        self.assertEqual(item.provider_operation, "shopping")
        self.assertEqual(item.provider_endpoint, "/shopping")
        self.assertEqual(item.marketplace, "google.serper.dev/shopping")
        self.assertEqual(
            item.source_title,
            "Hot Wheels 2024 Porsche 911 Rallye Carded",
        )
        self.assertEqual(item.image_url, "https://example.invalid/image.jpg")
        serialized = item.model_dump_json()
        self.assertNotIn("link", serialized)
        self.assertNotIn("imageUrl", serialized)
        self.assertIn("https://example.invalid/image.jpg", serialized)

    def test_supports_extracted_price_and_serper_position_fallback_ref(self) -> None:
        adapter = self.adapter(
            lambda _: httpx.Response(
                200,
                json={
                    "shopping": [
                        {
                            "position": 4,
                            "title": "Hot Wheels 2024 Porsche 911 Rallye",
                            "extractedPrice": "21.50",
                        }
                    ]
                },
            )
        )

        evidence = adapter.retrieve(query())

        self.assertEqual(len(evidence), 1)
        self.assertEqual(evidence[0].amount.amount, "21.50")
        self.assertEqual(
            evidence[0].provider_item_ref,
            "serper-shopping-position-4",
        )

    def test_missing_key_and_provider_errors_are_classified(self) -> None:
        calls = 0

        def handler(_: httpx.Request) -> httpx.Response:
            nonlocal calls
            calls += 1
            return httpx.Response(500)

        adapter = SerperGoogleShoppingAdapter(
            None,
            client=httpx.Client(transport=httpx.MockTransport(handler)),
        )
        with self.assertRaises(SerperShoppingError) as raised:
            adapter.retrieve(query())
        self.assertEqual(raised.exception.code, "COMP_AUTH_FAILED")
        self.assertEqual(calls, 0)

        cases = [
            (401, "COMP_AUTH_FAILED"),
            (403, "COMP_AUTH_FAILED"),
            (408, "COMP_TIMEOUT"),
            (429, "COMP_RATE_LIMITED"),
            (500, "COMP_PROVIDER_ERROR"),
        ]
        for status, expected in cases:
            with self.subTest(status=status):
                with self.assertRaises(SerperShoppingError) as error:
                    self.adapter(
                        lambda _, status=status: httpx.Response(status)
                    ).retrieve(query())
                self.assertEqual(error.exception.code, expected)

        def timeout(request: httpx.Request) -> httpx.Response:
            raise httpx.ReadTimeout("timeout", request=request)

        with self.assertRaises(SerperShoppingError) as timeout_error:
            self.adapter(timeout).retrieve(query())
        self.assertEqual(timeout_error.exception.code, "COMP_TIMEOUT")

        malformed = self.adapter(lambda _: httpx.Response(200, json=[]))
        with self.assertRaises(SerperShoppingError) as malformed_error:
            malformed.retrieve(query())
        self.assertEqual(malformed_error.exception.code, "COMP_RESPONSE_INVALID")

    def test_credentials_can_read_playground_style_x_api_key(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "X_API_KEY": "x-api-key-from-env",
                "SERPER_API_KEY": "",
                "SERPER_DEV_API_KEY": "",
            },
            clear=False,
        ):
            credentials = SerperShoppingCredentials.from_environment()

        self.assertIsNotNone(credentials)
        self.assertEqual(credentials.api_key, "x-api-key-from-env")


class CompositeCompProviderTests(unittest.TestCase):
    def test_returns_active_evidence_when_sold_provider_fails(self) -> None:
        class FailingSoldProvider:
            adapter_id = "failing-sold"

            def retrieve(self, _: CompQuery) -> list[PriceEvidence]:
                raise SerpApiShoppingError("COMP_AUTH_FAILED", "missing token")

        class ActiveProvider:
            adapter_id = "active"

            def retrieve(self, _: CompQuery) -> list[PriceEvidence]:
                return [active()]

        evidence = CompositeCompProvider(
            [FailingSoldProvider(), ActiveProvider()]
        ).retrieve(query())

        self.assertEqual(len(evidence), 1)
        self.assertEqual(evidence[0].evidence_kind, "active_listing_proxy")

    def test_raises_first_error_when_all_providers_fail(self) -> None:
        class FailingProvider:
            adapter_id = "failing"

            def retrieve(self, _: CompQuery) -> list[PriceEvidence]:
                raise SerpApiShoppingError("COMP_TIMEOUT", "timeout")

        with self.assertRaises(SerpApiShoppingError) as raised:
            CompositeCompProvider([FailingProvider()]).retrieve(query())
        self.assertEqual(raised.exception.code, "COMP_TIMEOUT")


class EbayHtmlActiveListingsAdapterTests(unittest.TestCase):
    def adapter(self, handler, **kwargs) -> EbayHtmlActiveListingsAdapter:
        client = httpx.Client(transport=httpx.MockTransport(handler))
        return EbayHtmlActiveListingsAdapter(client=client, **kwargs)

    def test_gets_ebay_buy_it_now_search_and_normalizes_results(self) -> None:
        requests: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            return httpx.Response(
                200,
                html="""
                <html><body>
                  <li class="s-item">
                    <a class="s-item__link" href="https://www.ebay.com/itm/123456789012?hash=abc">
                      <div class="s-item__title"><span>New Listing Hot Wheels Dodge Viper RT/10 Blue Carded</span></div>
                    </a>
                    <span class="s-item__price">$6.99</span>
                    <div class="s-item__image">
                      <img src="https://i.ebayimg.com/images/g/demo/s-l225.jpg" />
                    </div>
                  </li>
                  <li class="s-item">
                    <a class="s-item__link" href="https://www.ebay.com/itm/987654321098">
                      <div class="s-item__title">Hot Wheels Dodge Viper Lot of 4</div>
                    </a>
                    <span class="s-item__price">EUR 10.00</span>
                  </li>
                </body></html>
                """,
            )

        evidence = self.adapter(handler).retrieve(
            query("Hot Wheels Dodge Viper", identity_anchors=["dodge", "viper"])
        )

        self.assertEqual(len(requests), 1)
        request = requests[0]
        self.assertEqual(str(request.url).split("?")[0], EBAY_SEARCH_ENDPOINT)
        self.assertEqual(request.url.params["_nkw"], "hot wheels dodge viper")
        self.assertEqual(request.url.params["LH_BIN"], "1")
        self.assertNotIn(b"not-sent-to-shopping-provider", request.content)

        self.assertEqual(len(evidence), 1)
        item = evidence[0]
        self.assertEqual(item.evidence_kind, "active_listing_proxy")
        self.assertEqual(item.price_basis, "active_asking")
        self.assertEqual(item.amount.amount, "6.99")
        self.assertEqual(item.source, "ebay_html_search")
        self.assertEqual(item.provider_item_ref, "123456789012")
        self.assertEqual(item.provider_operation, "search_html")
        self.assertEqual(item.provider_endpoint, "/sch/i.html")
        self.assertEqual(item.marketplace, "ebay.com")
        self.assertEqual(
            item.source_title,
            "Hot Wheels Dodge Viper RT/10 Blue Carded",
        )
        self.assertEqual(
            item.image_url,
            "https://i.ebayimg.com/images/g/demo/s-l225.jpg",
        )
        self.assertGreater(item.identity_match, 0.8)

    def test_classifies_ebay_blocks_challenges_and_timeouts(self) -> None:
        cases = [
            (403, "COMP_AUTH_FAILED"),
            (408, "COMP_TIMEOUT"),
            (429, "COMP_RATE_LIMITED"),
            (500, "COMP_PROVIDER_ERROR"),
        ]
        for status, expected in cases:
            with self.subTest(status=status):
                with self.assertRaises(EbayHtmlActiveListingsError) as error:
                    self.adapter(lambda _, status=status: httpx.Response(status)).retrieve(
                        query("Hot Wheels Dodge Viper")
                    )
                self.assertEqual(error.exception.code, expected)

        challenge = self.adapter(
            lambda _: httpx.Response(200, html="<html>/splashui/challenge</html>")
        )
        with self.assertRaises(EbayHtmlActiveListingsError) as challenge_error:
            challenge.retrieve(query("Hot Wheels Dodge Viper"))
        self.assertEqual(challenge_error.exception.code, "COMP_PROVIDER_ERROR")

        def timeout(request: httpx.Request) -> httpx.Response:
            raise httpx.ReadTimeout("timeout", request=request)

        with self.assertRaises(EbayHtmlActiveListingsError) as timeout_error:
            self.adapter(timeout).retrieve(query("Hot Wheels Dodge Viper"))
        self.assertEqual(timeout_error.exception.code, "COMP_TIMEOUT")


if __name__ == "__main__":
    unittest.main()
