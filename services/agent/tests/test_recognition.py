from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import httpx
from httpx import ReadTimeout

from flipradar_agent import recognition
from flipradar_agent.fandom_verifier import FandomSearchResult, HotWheelsFandomVerifier
from flipradar_agent.recognition import (
    DemoArtifactError,
    DeterministicDemoRecognitionAdapter,
    InMemoryFrameStaging,
    PicImageSearchBingAdapter,
    PicImageSearchGoogleImageAdapter,
    PicImageSearchGoogleLensAdapter,
    RecognitionPort,
    RecognitionProviderError,
    SerpApiDebugLog,
    SerpApiGoogleLensClient,
    SerpApiGoogleLensAdapter,
    SerperGoogleLensAdapter,
    SerperGoogleLensClient,
    SerperLensCredentials,
    _normalize_bing_response,
    _normalize_serper_lens_titles,
    _normalize_serpapi_lens_titles,
)


ARTIFACTS = Path(recognition.__file__).with_name("artifacts")
JPEG_FRAME = b"\xff\xd8\xff\xe0" + b"live-frame"


class FakeLensClient:
    def __init__(
        self,
        titles: list[object] | None = None,
        error: Exception | None = None,
        related_titles: list[object] | None = None,
    ):
        self._titles = titles or []
        self._error = error
        self._related_titles = related_titles or []
        self.frames: list[bytes] = []

    def search(self, *, file: bytes):
        self.frames.append(file)
        if self._error is not None:
            raise self._error
        return SimpleNamespace(
            raw=[
                SimpleNamespace(
                    title=title,
                    url="https://untrusted.example/result",
                    thumbnail="data:image/jpeg;base64,untrusted",
                )
                for title in self._titles
            ],
            related_searches=[
                SimpleNamespace(
                    title=title,
                    url="https://untrusted.example/related",
                    thumbnail="data:image/jpeg;base64,untrusted",
                )
                for title in self._related_titles
            ],
        )


class FakeFrameStaging:
    def __init__(self) -> None:
        self.published: list[tuple[bytes, str]] = []
        self.cleaned: list[str] = []
        self.url = "https://staging.example.test/api/v1/staged-frames/token"

    def publish(self, frame: bytes, *, content_type: str) -> str:
        self.published.append((frame, content_type))
        return self.url

    def cleanup(self, url: str) -> None:
        self.cleaned.append(url)


class FakeSerpApiClient:
    def __init__(self, payload=None, error: Exception | None = None) -> None:
        self.payload = payload if payload is not None else {}
        self.error = error
        self.urls: list[str] = []

    def search(self, *, image_url: str):
        self.urls.append(image_url)
        if self.error is not None:
            raise self.error
        return self.payload


class FakeSerperLensClient(FakeSerpApiClient):
    pass


class FakeFandomClient:
    def __init__(self, results: list[FandomSearchResult]) -> None:
        self.results = results

    def search(self, query: str) -> list[FandomSearchResult]:
        del query
        return self.results


class RecognitionTests(unittest.TestCase):
    def test_picimagesearch_adapter_confirms_high_title_consensus(self) -> None:
        titles = [
            "Hot Wheels Premium Porsche 911 GT3 RS",
            "Porsche 911 GT3 RS Hot Wheels Premium",
            "Hot Wheels Porsche 911 GT3 RS Premium",
            "Porsche 911 GT3 RS - Hot Wheels",
            "Hot Wheels Premium Porsche 911 GT3 RS Carded",
            "Hot Wheels Porsche 911 GT3 RS",
            "Porsche 911 GT3 RS Hot Wheels",
            "Hot Wheels Premium Porsche 911 GT3 RS New",
            "Matchbox Ford Bronco",
            "LEGO Technic McLaren",
        ]
        client = FakeLensClient(titles)

        result = PicImageSearchGoogleLensAdapter(client).recognize(JPEG_FRAME)

        self.assertEqual(client.frames, [JPEG_FRAME])
        self.assertEqual(result.disposition, "confirmed")
        self.assertEqual(result.recognition_mode, "live")
        self.assertGreaterEqual(result.candidates[0].confidence, 0.8)
        self.assertIn("Porsche 911 GT3 RS", result.candidates[0].display_name)
        self.assertEqual(len(result.candidates), 3)
        self.assertNotIn("untrusted.example", repr(result))

    def test_google_image_adapter_reuses_bounded_consensus_contract(self) -> None:
        client = FakeLensClient(
            ["Hot Wheels Premium Nissan Skyline GT-R R34"] * 8
            + ["Matchbox Ford Bronco", "LEGO Technic McLaren"]
        )

        result = PicImageSearchGoogleImageAdapter(client).recognize(JPEG_FRAME)

        self.assertEqual(result.disposition, "confirmed")
        self.assertGreaterEqual(result.candidates[0].confidence, 0.8)
        self.assertTrue(result.candidates[0].item_id.startswith("google-image-"))
        self.assertEqual(
            result.adapter_id,
            "picimagesearch-google-image-3.12.11-title-consensus-v1",
        )
        self.assertEqual(
            result.artifact_id,
            "picimagesearch-google-image-3.12.11:title-consensus-v1",
        )

    def test_bing_adapter_reuses_bounded_consensus_contract(self) -> None:
        result = PicImageSearchBingAdapter(
            FakeLensClient(
                ["Hot Wheels Premium Nissan Skyline GT-R R34"] * 8
                + ["Matchbox Ford Bronco", "LEGO Technic McLaren"]
            )
        ).recognize(JPEG_FRAME)

        self.assertEqual(result.disposition, "confirmed")
        self.assertGreaterEqual(result.candidates[0].confidence, 0.8)
        self.assertTrue(result.candidates[0].item_id.startswith("bing-"))
        self.assertEqual(
            result.adapter_id,
            "picimagesearch-bing-3.12.11-title-consensus-v1",
        )

    def test_bing_response_normalization_is_bounded_and_discards_metadata(self) -> None:
        response = SimpleNamespace(
            best_guess="Hot Wheels Nissan Skyline",
            entities=[SimpleNamespace(name="Nissan Skyline")],
            related_searches=[
                SimpleNamespace(
                    text=f"Hot Wheels Nissan Skyline {index}",
                    thumbnail="https://untrusted.example/thumb",
                )
                for index in range(12)
            ],
            pages_including=[
                SimpleNamespace(
                    name="Page title",
                    url="https://untrusted.example/page",
                )
            ],
            visual_search=[],
            bcid="secret-provider-correlation",
        )

        normalized = _normalize_bing_response(response)

        self.assertEqual(len(normalized.raw), 10)
        self.assertFalse(hasattr(normalized, "bcid"))
        self.assertNotIn("untrusted.example", repr(normalized))

    def test_serpapi_adapter_confirms_visual_match_consensus_and_cleans_stage(self) -> None:
        staging = FakeFrameStaging()
        client = FakeSerpApiClient(
            {
                "search_metadata": {
                    "status": "Success",
                    "id": "provider-id-not-output",
                    "json_endpoint": "https://serpapi.com/searches/redacted.json",
                },
                "visual_matches": [
                    {
                        "title": "Hot Wheels Premium Porsche 911 GT3 RS",
                        "link": "https://untrusted.example/result",
                        "thumbnail": "https://untrusted.example/thumb.jpg",
                    }
                ]
                * 8
                + [{"title": "LEGO Technic McLaren"}, {"title": "Matchbox Bronco"}],
            }
        )

        result = SerpApiGoogleLensAdapter(staging=staging, client=client).recognize(
            JPEG_FRAME
        )

        self.assertEqual(staging.published, [(JPEG_FRAME, "image/jpeg")])
        self.assertEqual(client.urls, [staging.url])
        self.assertEqual(staging.cleaned, [staging.url])
        self.assertEqual(result.disposition, "confirmed")
        self.assertGreaterEqual(result.candidates[0].confidence, 0.8)
        self.assertTrue(result.candidates[0].item_id.startswith("serpapi-lens-"))
        self.assertEqual(
            result.adapter_id,
            "serpapi-google-lens-products-title-consensus-v1",
        )
        self.assertNotIn("untrusted.example", repr(result))
        self.assertNotIn("provider-id-not-output", repr(result))

    def test_serpapi_adapter_cleans_stage_on_provider_timeout(self) -> None:
        staging = FakeFrameStaging()
        client = FakeSerpApiClient(error=RecognitionProviderError("RECOGNITION_TIMEOUT"))

        with self.assertRaises(RecognitionProviderError) as caught:
            SerpApiGoogleLensAdapter(staging=staging, client=client).recognize(
                JPEG_FRAME
            )

        self.assertEqual(caught.exception.code, "RECOGNITION_TIMEOUT")
        self.assertEqual(staging.cleaned, [staging.url])

    def test_serper_adapter_confirms_lens_consensus_and_cleans_stage(self) -> None:
        staging = FakeFrameStaging()
        client = FakeSerperLensClient(
            {
                "organic": [
                    {
                        "title": "Hot Wheels Premium Porsche 911 GT3 RS",
                        "link": "https://untrusted.example/result",
                        "thumbnailUrl": "https://untrusted.example/thumb.jpg",
                    }
                ]
                * 8
                + [{"title": "LEGO Technic McLaren"}, {"title": "Matchbox Bronco"}],
                "searchParameters": {"q": "secret-provider-correlation"},
            }
        )

        result = SerperGoogleLensAdapter(staging=staging, client=client).recognize(
            JPEG_FRAME
        )

        self.assertEqual(staging.published, [(JPEG_FRAME, "image/jpeg")])
        self.assertEqual(client.urls, [staging.url])
        self.assertEqual(staging.cleaned, [staging.url])
        self.assertEqual(result.disposition, "confirmed")
        self.assertGreaterEqual(result.candidates[0].confidence, 0.8)
        self.assertEqual(
            result.candidates[0].thumbnail_url,
            "https://untrusted.example/thumb.jpg",
        )
        self.assertTrue(result.candidates[0].item_id.startswith("serper-lens-"))
        self.assertEqual(result.adapter_id, "serper-google-lens-title-consensus-v1")
        self.assertNotIn("secret-provider-correlation", repr(result))

    def test_serper_adapter_reranks_low_value_lens_titles_below_product_titles(
        self,
    ) -> None:
        staging = FakeFrameStaging()
        client = FakeSerperLensClient(
            {
                "organic": [
                    {"title": "Australian Terrier - Complete Breed Information"},
                    {"title": "Australian Terrier - Dog Breed Info, Images, Videos, FAQs"},
                    {"title": "Dogs, Dog, Animal, HD wallpaper | Peakpx"},
                    {"title": "Hot Wheels 2011 Super Treasure Hunt 57 Chevy | eBay"},
                ]
            }
        )

        result = SerperGoogleLensAdapter(staging=staging, client=client).recognize(
            JPEG_FRAME
        )

        self.assertTrue(result.candidates)
        self.assertEqual(
            result.candidates[0].display_name,
            "Hot Wheels 2011 Super Treasure Hunt 57 Chevy",
        )
        self.assertGreater(result.candidates[0].confidence, 0.6)

    def test_serper_adapter_removes_marketplace_noise_from_product_titles(
        self,
    ) -> None:
        staging = FakeFrameStaging()
        client = FakeSerperLensClient(
            {
                "organic": [
                    {
                        "title": "1970 Ford Mustang G-Machines 1/50 Hot Wheels DieCast Free Shipping!",
                        "thumbnailUrl": "https://untrusted.example/mustang.jpg",
                    },
                    {
                        "title": "Hot Wheels Vintage Racing Dodge Diecast & Toy Vehicles for sale",
                    },
                    {
                        "title": "1970 Ford Mustang G-Machines 1/50 Hot Wheels DieCast - Free Shipping",
                    },
                ]
            }
        )

        result = SerperGoogleLensAdapter(staging=staging, client=client).recognize(
            JPEG_FRAME
        )

        self.assertTrue(result.candidates)
        self.assertEqual(
            result.candidates[0].display_name,
            "1970 Ford Mustang G-Machines 1/50 Hot Wheels DieCast",
        )
        self.assertNotIn("Free Shipping", result.candidates[0].display_name)
        self.assertNotIn("for sale", result.candidates[1].display_name)

    def test_serper_adapter_removes_marketplace_prefix_from_product_titles(
        self,
    ) -> None:
        staging = FakeFrameStaging()
        client = FakeSerperLensClient(
            {
                "organic": [
                    {
                        "title": "Amazon.com: Hot Wheels Premium - Fast & Furious - Furious 7 - 2/5 - 1967 Chevy Camaro Offroad : Toys & Games",
                        "thumbnailUrl": "https://untrusted.example/camaro.jpg",
                    },
                    {
                        "title": "1967 Chevy Camaro Offroad - Pocket Cars",
                    },
                ]
            }
        )

        result = SerperGoogleLensAdapter(staging=staging, client=client).recognize(
            JPEG_FRAME
        )

        self.assertTrue(result.candidates)
        self.assertEqual(
            result.candidates[0].display_name,
            "Hot Wheels Premium - Fast & Furious - Furious 7 - 2/5 - 1967 Chevy Camaro Offroad",
        )
        self.assertNotIn("Amazon.com", result.candidates[0].display_name)
        self.assertNotIn("Toys & Games", result.candidates[0].display_name)

    def test_serper_adapter_discards_category_titles_before_datsun_model(self) -> None:
        staging = FakeFrameStaging()
        client = FakeSerperLensClient(
            {
                "organic": [
                    {"title": "Datsun Contemporary Manufacture Diecast Trucks for sale"},
                    {"title": "Hot Wheels Datsun Diecast Trucks for sale"},
                    {"title": "Hot Wheels Datsun Diecast Pickup Trucks for sale"},
                    {
                        "title": (
                            "Hot Wheels Treasure Hunt Hot Wheels Datsun Diecast "
                            "Cars, Trucks & Vans for sale"
                        )
                    },
                    {
                        "title": "Datsun 620 | Hot Wheels Wiki | Fandom",
                        "link": "https://hotwheels.fandom.com/wiki/Datsun_620",
                    },
                    {"title": "Hot Wheels Datsun 620"},
                ]
            }
        )

        result = SerperGoogleLensAdapter(staging=staging, client=client).recognize(
            JPEG_FRAME
        )

        self.assertTrue(result.candidates)
        self.assertIn("Datsun 620", result.candidates[0].display_name)
        self.assertNotEqual(result.candidates[0].display_name, "Hot Wheels Datsun")
        self.assertNotIn("Contemporary Manufacture", result.candidates[0].display_name)
        self.assertNotIn("for sale", result.candidates[0].display_name)

    def test_serper_adapter_prefers_specific_product_over_auction_cluster(
        self,
    ) -> None:
        staging = FakeFrameStaging()
        client = FakeSerperLensClient(
            {
                "organic": [
                    {
                        "title": (
                            "Amazon.com: HOT WHEELS TREASURE HUNTS Gangster Grin "
                            "6/12-50/240-R7439 2010 Mattel T-Hunt : Toys & Games"
                        ),
                        "thumbnailUrl": "https://untrusted.example/gangster.jpg",
                    },
                    {
                        "title": (
                            "NEW ON CARD GANGSTER GRIN HOTWHEELS CAR MATTEL "
                            "2009 TREASURE HUNTS DIECAST NOC | eBay"
                        )
                    },
                    {
                        "title": (
                            "Hot Wheels 2009 TREASURE HUNT SERIES GANGSTER GRIN "
                            "#6 OF 12 | eBay"
                        )
                    },
                    {
                        "title": (
                            "Las mejores ofertas en Hot Wheels Treasure Hunt Ford "
                            "Coches Diecast contemporáneos de fabricación | eBay"
                        )
                    },
                    {"title": "Diecast treasure hunt cars auction"},
                    {"title": "Sold at Auction: HOT WHEELS TREASURE HUNT 4 CAR LOT"},
                    {"title": "Hot Wheels 2010 Treasure Hunts - HWtreasure.com"},
                ]
            }
        )

        result = SerperGoogleLensAdapter(staging=staging, client=client).recognize(
            JPEG_FRAME
        )

        self.assertTrue(result.candidates)
        self.assertIn("Gangster Grin", result.candidates[0].display_name)
        self.assertNotIn("auction", result.candidates[0].display_name.casefold())
        self.assertNotIn(
            "Las mejores ofertas", result.candidates[0].display_name
        )

    def test_serper_adapter_cleans_and_downranks_social_video_titles(
        self,
    ) -> None:
        staging = FakeFrameStaging()
        client = FakeSerperLensClient(
            {
                "organic": [
                    {
                        "title": "Unboxing Hot Wheels '99 Honda Civic Type R EK9 Model | TikTok",
                        "link": "https://www.tiktok.com/@deanhornet/video/7579741013040712981",
                    },
                    {
                        "title": "Hot Wheels '99 Honda Civic Type R EK9",
                        "link": "https://www.ebay.com/itm/123",
                    },
                    {
                        "title": "Hot Wheels '99 Honda Civic Type R EK9 White",
                        "link": "https://www.ebay.com/itm/456",
                    },
                    {
                        "title": "Hot Wheels Silver Series Compact Kings 5 Car Set / Civic / Sentra · Whatnot: Shop, Sell, Connect",
                        "link": "https://www.whatnot.com/listing/789",
                    },
                ]
            }
        )

        result = SerperGoogleLensAdapter(staging=staging, client=client).recognize(
            JPEG_FRAME
        )

        self.assertTrue(result.candidates)
        self.assertEqual(
            result.candidates[0].display_name,
            "Hot Wheels '99 Honda Civic Type R EK9",
        )
        self.assertNotIn("Unboxing", result.candidates[0].display_name)
        self.assertNotIn("TikTok", result.candidates[0].display_name)

    def test_serper_adapter_prefers_casting_over_series_only_car_culture_title(
        self,
    ) -> None:
        staging = FakeFrameStaging()
        client = FakeSerperLensClient(
            {
                "organic": [
                    {
                        "title": "Hot Wheels '68 Mazda Cosmo Sport white Japan Historics 3 2020 new in package | eBay",
                        "link": "https://www.ebay.com/itm/1",
                    },
                    {
                        "title": "1968 Mazda Cosmo Sport | Hot Wheels Wiki | Fandom",
                        "link": "https://hotwheels.fandom.com/wiki/1968_Mazda_Cosmo_Sport",
                    },
                    {
                        "title": "68 MAZDA COSMO SPORT #5☆white☆JAPAN HISTORICS 3☆2020 Hot Wheels CAR CULTURE | eBay",
                        "link": "https://www.ebay.com/itm/2",
                    },
                    {
                        "title": "2020 Hot Wheels Premium Japan Historics 3 '68 | Mercari",
                        "link": "https://www.mercari.com/us/item/demo",
                    },
                ]
            }
        )

        result = SerperGoogleLensAdapter(staging=staging, client=client).recognize(
            JPEG_FRAME
        )

        self.assertTrue(result.candidates)
        self.assertIn("Mazda Cosmo", result.candidates[0].display_name)
        self.assertNotEqual(
            result.candidates[0].display_name,
            "Hot Wheels 2020 Car Culture",
        )

    def test_serper_adapter_prefers_rx7_casting_over_2022_car_culture_series(
        self,
    ) -> None:
        staging = FakeFrameStaging()
        client = FakeSerperLensClient(
            {
                "organic": [
                    {
                        "title": "Hot Wheels Car Culture Ronin Run 1995 Mazda RX7 1:64 Model Car - Blue (HCK13)",
                        "link": "https://www.ebay.com/p/20057988904",
                    },
                    {
                        "title": "Amazon.co.jp: Hot Wheels '95 MAZDA RX7 RONIN RUN MAZDA 2 PACK : Hobbies",
                        "link": "https://www.amazon.co.jp/dp/demo",
                    },
                    {
                        "title": "Hot Wheels '95 Mazda RX-7 Dark Blue 2017 #336 Then and Now #3 New | eBay",
                        "link": "https://www.ebay.com/itm/1",
                    },
                    {
                        "title": "Hot Wheels '95 Mazda RX7 – Car Culture Series 1/5 Diecast Mazda 787b",
                        "link": "https://example.test/rx7",
                    },
                ]
            }
        )

        result = SerperGoogleLensAdapter(staging=staging, client=client).recognize(
            JPEG_FRAME
        )

        self.assertTrue(result.candidates)
        self.assertIn("mazda", result.candidates[0].display_name.casefold())
        self.assertIn("rx7", result.candidates[0].display_name.casefold())
        self.assertNotEqual(
            result.candidates[0].display_name,
            "Hot Wheels 2022 Car Culture",
        )

    def test_serper_adapter_uses_fandom_verifier_and_preserves_silver_series(
        self,
    ) -> None:
        staging = FakeFrameStaging()
        client = FakeSerperLensClient(
            {
                "organic": [
                    {
                        "title": "Unboxing Hot Wheels '99 Honda Civic Type R EK9 Model | TikTok",
                        "link": "https://www.tiktok.com/@demo/video/1",
                    },
                    {
                        "title": "Hot Wheels '99 Honda Civic Type R EK9 Silver Series | eBay",
                        "link": "https://www.ebay.com/itm/1",
                        "thumbnailUrl": "https://img.example.test/honda.jpg",
                    },
                    {
                        "title": "Hot Wheels Honda Civic Type R EK9 Silver Series",
                        "link": "https://example.test/honda",
                    },
                ]
            }
        )
        verifier = HotWheelsFandomVerifier(
            FakeFandomClient(
                [FandomSearchResult(title="'99 Honda Civic Type R (EK9)")]
            )
        )

        result = SerperGoogleLensAdapter(
            staging=staging,
            client=client,
            verifier=verifier,
        ).recognize(JPEG_FRAME)

        self.assertEqual(
            result.candidates[0].display_name,
            "Hot Wheels '99 Honda Civic Type R EK9 Silver Series",
        )
        self.assertIn("honda", result.candidates[0].identity_anchors or [])
        self.assertIn(
            "Hot Wheels '99 Honda Civic Type R EK9 Silver Series",
            result.candidates[0].identity_aliases or [],
        )

    def test_serper_adapter_keeps_specific_pricing_anchors_when_fandom_is_shorter(
        self,
    ) -> None:
        staging = FakeFrameStaging()
        client = FakeSerperLensClient(
            {
                "organic": [
                    {
                        "title": "Hot Wheels Mini Truck #697 HW '98 Low 'N Cool Series 1/4 Yellow VHTF! | eBay",
                        "link": "https://www.ebay.com/itm/1",
                        "thumbnailUrl": "https://img.example.test/mini-truck.jpg",
                    },
                    {
                        "title": "Hot Wheels - 1998 Low N Cool Series Mini Truck Yellow Custom 18779-0910G1 | eBay",
                        "link": "https://www.ebay.com/itm/2",
                    },
                    {
                        "title": "Hot Wheels Low N Cool Series Mini Truck",
                        "link": "https://www.whatnot.com/listing/3",
                    },
                ]
            }
        )
        verifier = HotWheelsFandomVerifier(
            FakeFandomClient([FandomSearchResult(title="Mini Truck")])
        )

        result = SerperGoogleLensAdapter(
            staging=staging,
            client=client,
            verifier=verifier,
        ).recognize(JPEG_FRAME)

        self.assertTrue(result.candidates)
        display_name = result.candidates[0].display_name.casefold()
        self.assertIn("mini truck", display_name)
        self.assertIn("1998", display_name)
        self.assertIn("low", display_name)
        self.assertIn("cool", display_name)
        self.assertNotEqual(result.candidates[0].display_name, "Hot Wheels Mini Truck")
        self.assertIn(
            "Hot Wheels Mini Truck",
            result.candidates[0].identity_aliases or [],
        )

    def test_serpapi_adapter_rejects_invalid_frame_before_staging(self) -> None:
        staging = FakeFrameStaging()

        with self.assertRaises(RecognitionProviderError) as caught:
            SerpApiGoogleLensAdapter(
                staging=staging,
                client=FakeSerpApiClient(),
            ).recognize(b"not-an-image")

        self.assertEqual(caught.exception.code, "RECOGNITION_ERROR")
        self.assertEqual(staging.published, [])
        self.assertEqual(staging.cleaned, [])

    def test_serpapi_title_normalization_is_bounded_and_discards_metadata(self) -> None:
        titles = _normalize_serpapi_lens_titles(
            {
                "visual_matches": [
                    {
                        "title": f"\x00 Hot Wheels Nissan Skyline {index}",
                        "link": "https://untrusted.example/product",
                        "thumbnail": "https://untrusted.example/thumb.jpg",
                    }
                    for index in range(12)
                ],
                "products": [{"title": "Should not be read"}],
                "search_metadata": {"id": "secret-provider-correlation"},
            }
        )

        self.assertEqual(len(titles), 10)
        self.assertNotIn("\x00", "".join(titles))
        self.assertNotIn("untrusted.example", repr(titles))
        self.assertNotIn("secret-provider-correlation", repr(titles))

    def test_serper_lens_title_normalization_is_bounded_and_discards_metadata(self) -> None:
        titles = _normalize_serper_lens_titles(
            {
                "organic": [
                    {
                        "title": f"\x00 Hot Wheels Cadillac Cien {index}",
                        "source": "eBay",
                        "displayedLink": "www.ebay.com",
                        "link": "https://untrusted.example/product",
                        "imageUrl": "https://untrusted.example/thumb.jpg",
                    }
                    for index in range(12)
                ],
                "searchParameters": {"url": "https://frames.example.test/secret"},
            }
        )

        self.assertEqual(len(titles), 10)
        self.assertNotIn("\x00", "".join(titles))
        self.assertNotIn("eBay", titles)
        self.assertNotIn("www.ebay.com", titles)
        self.assertNotIn("untrusted.example", repr(titles))
        self.assertNotIn("frames.example.test", repr(titles))

    def test_serper_lens_title_normalization_ignores_platform_sources(self) -> None:
        titles = _normalize_serper_lens_titles(
            {
                "organic": [
                    {
                        "source": "eBay",
                        "displayedLink": "www.ebay.com",
                    },
                    {
                        "title": 'DC Multiverse Batman Endless Winter 7" Action Figure',
                        "source": "Amazon.com",
                        "displayedLink": "www.amazon.com",
                    },
                ],
                "credits": 3,
            }
        )

        self.assertEqual(
            titles,
            ['DC Multiverse Batman Endless Winter 7" Action Figure'],
        )

    def test_serpapi_client_uses_products_get_without_key_in_endpoint(self) -> None:
        request = httpx.Request("GET", "https://serpapi.com/search")
        response = httpx.Response(
            200,
            request=request,
            json={"search_metadata": {"status": "Success"}, "visual_matches": []},
        )
        calls = []

        def fake_get(url: str, **kwargs):
            calls.append((url, kwargs))
            return response

        with patch("httpx.get", fake_get):
            payload = SerpApiGoogleLensClient(api_key="secret-test-key").search(
                image_url="https://frames.example.test/api/v1/staged-frames/token"
            )

        self.assertEqual(payload["search_metadata"]["status"], "Success")
        self.assertEqual(calls[0][0], "https://serpapi.com/search")
        self.assertNotIn("secret-test-key", calls[0][0])
        params = calls[0][1]["params"]
        self.assertEqual(params["engine"], "google_lens")
        self.assertEqual(params["type"], "products")
        self.assertEqual(params["api_key"], "secret-test-key")
        self.assertEqual(calls[0][1]["timeout"], 10.0)

    def test_serper_client_uses_lens_post_without_key_in_endpoint(self) -> None:
        request = httpx.Request("POST", "https://google.serper.dev/lens")
        response = httpx.Response(
            200,
            request=request,
            json={"organic": [{"title": "Hot Wheels Cadillac Cien"}]},
        )
        calls = []

        def fake_post(url: str, **kwargs):
            calls.append((url, kwargs))
            return response

        with patch("httpx.post", fake_post):
            payload = SerperGoogleLensClient(
                SerperLensCredentials("secret-test-key")
            ).search(
                image_url="https://frames.example.test/api/v1/staged-frames/token"
            )

        self.assertEqual(payload["organic"][0]["title"], "Hot Wheels Cadillac Cien")
        self.assertEqual(calls[0][0], "https://google.serper.dev/lens")
        self.assertNotIn("secret-test-key", calls[0][0])
        self.assertEqual(calls[0][1]["headers"]["X-API-KEY"], "secret-test-key")
        self.assertEqual(
            calls[0][1]["json"],
            {
                "url": "https://frames.example.test/api/v1/staged-frames/token",
                "gl": "us",
                "hl": "en",
                "num": 10,
            },
        )
        self.assertEqual(calls[0][1]["timeout"], 10.0)

    def test_serpapi_client_timeout_can_be_enabled_by_environment(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "SERPAPI_API_KEY": "secret-test-key",
                "FLIPRADAR_SERPAPI_LENS_TIMEOUT_SECONDS": "15",
            },
            clear=False,
        ):
            client = SerpApiGoogleLensAdapter.from_environment(
                staging=FakeFrameStaging(),
                debug_log=None,
            )._client

        self.assertEqual(client._timeout_seconds, 15.0)

    def test_in_memory_frame_staging_allows_provider_refetch_until_cleanup(self) -> None:
        staging = InMemoryFrameStaging(
            public_base_url="https://frames.example.test",
            ttl_seconds=1,
        )

        url = staging.publish(JPEG_FRAME, content_type="image/jpeg")
        token = url.rsplit("/", 1)[-1]

        self.assertEqual(staging.get(token), (JPEG_FRAME, "image/jpeg"))
        self.assertEqual(staging.get(token), (JPEG_FRAME, "image/jpeg"))
        staging.cleanup(url)
        self.assertEqual(staging.get(token), (JPEG_FRAME, "image/jpeg"))

    def test_serpapi_debug_log_records_frame_staging_and_provider_summary(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            debug_log = SerpApiDebugLog(Path(directory))
            staging = InMemoryFrameStaging(
                public_base_url="https://frames.example.test",
                debug_log=debug_log,
            )
            client = FakeSerpApiClient(
                {
                    "search_metadata": {"status": "Success"},
                    "visual_matches": [
                        {"title": "Hot Wheels Premium Porsche 911 GT3 RS"}
                    ]
                    * 8,
                }
            )

            result = SerpApiGoogleLensAdapter(
                staging=staging,
                client=client,
                debug_log=debug_log,
            ).recognize(JPEG_FRAME)

            self.assertEqual(result.disposition, "confirmed")
            event_files = [
                path
                for path in Path(directory).glob("*.ndjson")
                if path.name != "stage-timings.ndjson"
            ]
            frame_files = list(Path(directory).glob("*-frame.jpg"))
            self.assertEqual(len(event_files), 1)
            self.assertEqual(len(frame_files), 1)
            timing_summary = Path(directory) / "stage-timings.ndjson"
            self.assertTrue(timing_summary.exists())
            self.assertEqual(frame_files[0].read_bytes(), JPEG_FRAME)
            events = [
                json.loads(line)
                for line in event_files[0].read_text(encoding="utf-8").splitlines()
            ]
            event_names = [event["event"] for event in events]
            self.assertIn("frame_received", event_names)
            self.assertIn("frame_saved", event_names)
            self.assertIn("staging_publish", event_names)
            self.assertIn("staging_cleanup", event_names)
            self.assertIn("adapter_result", event_names)
            debug_text = event_files[0].read_text(encoding="utf-8")
            self.assertNotIn("secret", debug_text)
            self.assertNotIn("api_key", debug_text)
            self.assertNotIn("https://frames.example.test/api/v1/staged-frames/", debug_text)
            self.assertNotIn("/api/v1/staged-frames/token", debug_text)
            adapter_result = next(
                event for event in events if event["event"] == "adapter_result"
            )
            self.assertEqual(
                adapter_result["normalized_titles"][0],
                "Hot Wheels Premium Porsche 911 GT3 RS",
            )
            self.assertEqual(
                adapter_result["candidates"][0]["display_name"],
                "Hot Wheels Premium Porsche 911 GT3 RS",
            )
            timing_events = [
                json.loads(line)
                for line in timing_summary.read_text(encoding="utf-8").splitlines()
            ]
            self.assertEqual(timing_events[0]["result"], "confirmed")
            self.assertEqual(timing_events[0]["frame_bytes"], len(JPEG_FRAME))
            self.assertEqual(timing_events[0]["candidate_count"], 1)

    def test_picimagesearch_adapter_abstains_on_low_consensus(self) -> None:
        client = FakeLensClient(
            [
                "Hot Wheels Nissan Skyline R34",
                "Nissan Skyline R34 Hot Wheels",
                "Matchbox Ford Bronco",
                "LEGO Technic McLaren",
                "Pokemon Pikachu Card",
            ]
        )

        result = PicImageSearchGoogleLensAdapter(client).recognize(JPEG_FRAME)

        self.assertEqual(result.disposition, "uncertain")
        self.assertLess(result.candidates[0].confidence, 0.80)

    def test_picimagesearch_adapter_returns_unsupported_for_no_titles(self) -> None:
        result = PicImageSearchGoogleLensAdapter(
            FakeLensClient(["", None, "\x00 \n"])
        ).recognize(JPEG_FRAME)

        self.assertEqual(result.disposition, "unsupported")
        self.assertEqual(result.candidates, ())

    def test_picimagesearch_adapter_uses_bounded_related_search_fallback(self) -> None:
        result = PicImageSearchGoogleLensAdapter(
            FakeLensClient(
                related_titles=["Hot Wheels Porsche 911 GT3 RS"] * 12,
            )
        ).recognize(JPEG_FRAME)

        self.assertEqual(result.disposition, "confirmed")
        self.assertEqual(result.candidates[0].confidence, 1.0)
        self.assertIn("Porsche 911 GT3 RS", result.candidates[0].display_name)

    def test_picimagesearch_adapter_bounds_and_sanitizes_untrusted_titles(self) -> None:
        client = FakeLensClient(
            ["\x00  Hot   Wheels " + ("Porsche " * 30)] * 12
        )

        result = PicImageSearchGoogleLensAdapter(client).recognize(JPEG_FRAME)

        self.assertEqual(result.candidates[0].confidence, 1.0)
        self.assertLessEqual(len(result.candidates[0].display_name), 160)
        self.assertNotIn("\x00", result.candidates[0].display_name)

    def test_picimagesearch_adapter_maps_timeout_without_retry(self) -> None:
        client = FakeLensClient(error=ReadTimeout("timed out"))

        with self.assertRaises(RecognitionProviderError) as caught:
            PicImageSearchGoogleLensAdapter(client).recognize(JPEG_FRAME)

        self.assertEqual(caught.exception.code, "RECOGNITION_TIMEOUT")
        self.assertEqual(len(client.frames), 1)

    def test_picimagesearch_adapter_rejects_invalid_frame_before_network(self) -> None:
        client = FakeLensClient(["Hot Wheels Porsche"])

        with self.assertRaises(RecognitionProviderError) as caught:
            PicImageSearchGoogleLensAdapter(client).recognize(b"not-an-image")

        self.assertEqual(caught.exception.code, "RECOGNITION_ERROR")
        self.assertEqual(client.frames, [])

    def test_adapter_satisfies_port_and_is_repeatable(self) -> None:
        adapter: RecognitionPort = DeterministicDemoRecognitionAdapter()
        frame = (ARTIFACTS / "demo-confirmed.fixture").read_bytes()

        first = adapter.recognize(frame)
        second = adapter.recognize(frame)

        self.assertEqual(first, second)
        self.assertEqual(first.disposition, "confirmed")
        self.assertEqual(first.recognition_mode, "demo")
        self.assertEqual(first.artifact_id, "demo-confirmed-v1")
        self.assertEqual(
            first.artifact_sha256,
            "b4c0b88c679f988e5bb839c63344e74554b37300fe320eade744179d7d915f06",
        )
        self.assertEqual(len(first.candidates), 3)
        confidences = [candidate.confidence for candidate in first.candidates]
        self.assertEqual(confidences, sorted(confidences, reverse=True))
        self.assertGreaterEqual(confidences[0], 0.60)

    def test_checksum_pinned_low_confidence_fixture_is_uncertain(self) -> None:
        adapter = DeterministicDemoRecognitionAdapter()
        frame = (ARTIFACTS / "demo-uncertain.fixture").read_bytes()

        result = adapter.recognize(frame)

        self.assertEqual(result.disposition, "uncertain")
        self.assertFalse(result.confirmed)
        self.assertLess(result.candidates[0].confidence, 0.60)
        self.assertEqual(len(result.candidates), 3)

    def test_unknown_input_is_unsupported_without_candidates(self) -> None:
        result = DeterministicDemoRecognitionAdapter().recognize(
            b"arbitrary-unknown-frame"
        )

        self.assertEqual(result.disposition, "unsupported")
        self.assertEqual(result.candidates, ())
        self.assertIsNone(result.artifact_id)
        self.assertIsNone(result.artifact_sha256)

    def test_adapter_rejects_tampered_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            copied = Path(directory)
            for path in ARTIFACTS.iterdir():
                shutil.copyfile(path, copied / path.name)
            (copied / "demo-confirmed.fixture").write_bytes(b"tampered")

            with self.assertRaisesRegex(
                DemoArtifactError, "failed checksum verification"
            ):
                DeterministicDemoRecognitionAdapter(copied)

    def test_manifest_records_project_owned_cc0_checksums(self) -> None:
        manifest = json.loads((ARTIFACTS / "manifest.json").read_text())

        self.assertEqual(manifest["recognition_mode"], "demo")
        self.assertEqual(manifest["license"], "CC0-1.0")
        self.assertIn("Project-authored", manifest["ownership"])
        for entry in manifest["artifacts"]:
            path = ARTIFACTS / entry["filename"]
            self.assertEqual(path.stat().st_size, entry["size_bytes"])
            self.assertEqual(
                __import__("hashlib").sha256(path.read_bytes()).hexdigest(),
                entry["sha256"],
            )


if __name__ == "__main__":
    unittest.main()
