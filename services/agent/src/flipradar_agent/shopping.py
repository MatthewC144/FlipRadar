from __future__ import annotations

from html import unescape
import os
import re
from urllib.parse import urlencode
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

import httpx

from flipradar_contracts import Money, PriceEvidence

from .apify import title_identity_match
from .comp import (
    CompDebugLog,
    CompProviderPort,
    CompQuery,
    canonical_comp_keyword,
    comp_elapsed_ms,
    comp_stage_started,
)


SERPAPI_SHOPPING_ENDPOINT = "https://serpapi.com/search"
SERPER_SHOPPING_ENDPOINT = "https://google.serper.dev/shopping"
EBAY_SEARCH_ENDPOINT = "https://www.ebay.com/sch/i.html"
_CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f]")
_WHITESPACE = re.compile(r"\s+")
_PRICE = re.compile(r"(?<!\d)(\d+(?:,\d{3})*(?:\.\d{1,2})?)(?!\d)")
_TAG = re.compile(r"<[^>]+>")
_S_ITEM_START = re.compile(r"<(?:li|div)\b[^>]*class=[\"'][^\"']*\bs-item\b[^\"']*[\"'][^>]*>", re.I)
_HREF = re.compile(r"<a\b[^>]*class=[\"'][^\"']*s-item__link[^\"']*[\"'][^>]*href=[\"']([^\"']+)[\"']", re.I)
_IMAGE = re.compile(r"<img\b[^>]*(?:src|data-src)=[\"']([^\"']+)[\"'][^>]*>", re.I)
_ITEM_ID = re.compile(r"/itm/(?:[^/?#]+/)?(\d{9,})")
_HTML_SPACE = re.compile(r"\s+")


@dataclass(frozen=True)
class SerpApiShoppingCredentials:
    api_key: str

    @classmethod
    def from_environment(cls) -> SerpApiShoppingCredentials | None:
        api_key = (
            os.getenv("SERPAPI_API_KEY")
            or os.getenv("SERP_API_KEY")
            or os.getenv("SERPAPI_KEY")
        )
        if not api_key:
            return None
        return cls(api_key=api_key)


class SerpApiShoppingError(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class SerperShoppingCredentials:
    api_key: str

    @classmethod
    def from_environment(cls) -> SerperShoppingCredentials | None:
        api_key = (
            os.getenv("SERPER_API_KEY")
            or os.getenv("SERPER_DEV_API_KEY")
            or os.getenv("X_API_KEY")
        )
        if not api_key:
            return None
        return cls(api_key=api_key)


class SerperShoppingError(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class EbayHtmlActiveListingsError(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class SerpApiGoogleShoppingLightAdapter(CompProviderPort):
    """Active asking-price proxy via SerpApi Google Shopping Light."""

    adapter_id = "serpapi-google-shopping-light-active-v1"

    def __init__(
        self,
        credentials: SerpApiShoppingCredentials | None,
        *,
        client: httpx.Client | None = None,
        endpoint: str = SERPAPI_SHOPPING_ENDPOINT,
        timeout_seconds: float = 4.0,
        result_count: int = 40,
        max_response_bytes: int = 1_000_000,
        google_domain: str = "google.com",
        gl: str = "us",
        hl: str = "en",
        debug_log: CompDebugLog | None = None,
    ) -> None:
        if not 3 <= result_count <= 40:
            raise ValueError("result_count must be between 3 and 40")
        self._credentials = credentials
        self._client = client or httpx.Client(
            timeout=timeout_seconds,
            follow_redirects=False,
            trust_env=False,
        )
        self._endpoint = endpoint
        self._timeout_seconds = timeout_seconds
        self._result_count = result_count
        self._max_response_bytes = max_response_bytes
        self._google_domain = google_domain
        self._gl = gl
        self._hl = hl
        self._debug_log = debug_log

    def retrieve(self, query: CompQuery) -> list[PriceEvidence]:
        if self._credentials is None:
            raise SerpApiShoppingError(
                "COMP_AUTH_FAILED",
                "SerpApi API key is not configured; active provider is unavailable.",
            )
        keyword = self._keyword(query)
        started = comp_stage_started()
        status = "error"
        raw_count: int | None = None
        normalized_count: int | None = None
        error_code: str | None = None
        try:
            response = self._client.get(
                self._endpoint,
                params={
                    "engine": "google_shopping_light",
                    "q": keyword,
                    "google_domain": self._google_domain,
                    "gl": self._gl,
                    "hl": self._hl,
                    "num": self._result_count,
                    "output": "json",
                    "api_key": self._credentials.api_key,
                },
            )
        except httpx.TimeoutException as error:
            error_code = "COMP_TIMEOUT"
            raise SerpApiShoppingError(
                "COMP_TIMEOUT", "SerpApi Google Shopping Light request timed out."
            ) from error
        except httpx.HTTPError as error:
            error_code = "COMP_PROVIDER_ERROR"
            raise SerpApiShoppingError(
                "COMP_PROVIDER_ERROR",
                "SerpApi Google Shopping Light request failed.",
            ) from error
        finally:
            if self._debug_log is not None and error_code is not None:
                self._debug_log.record(
                    "comp_provider_result",
                    provider=self.adapter_id,
                    evidence_kind="active_listing_proxy",
                    status=status,
                    error_code=error_code,
                    keyword=keyword,
                    elapsed_ms=comp_elapsed_ms(started),
                    result_count=self._result_count,
                )

        try:
            self._raise_for_status(response)
            if len(response.content) > self._max_response_bytes:
                raise SerpApiShoppingError(
                    "COMP_RESPONSE_INVALID", "SerpApi response exceeded the size limit."
                )
            payload = self._payload(response)
            items = _shopping_items(payload)
            raw_count = len(items)
            if self._debug_log is not None:
                self._debug_log.record_payload(
                    "serpapi_shopping_response_payload",
                    provider=self.adapter_id,
                    evidence_kind="active_listing_proxy",
                    keyword=keyword,
                    http_status=response.status_code,
                    raw_count=raw_count,
                    payload=payload,
                )
            evidence = self._normalize_payload(payload, query=query)
            normalized_count = len(evidence)
            status = "success"
            return evidence
        except SerpApiShoppingError as error:
            error_code = error.code
            raise
        finally:
            if self._debug_log is not None:
                self._debug_log.record(
                    "comp_provider_result",
                    provider=self.adapter_id,
                    evidence_kind="active_listing_proxy",
                    status=status,
                    error_code=error_code,
                    keyword=keyword,
                    elapsed_ms=comp_elapsed_ms(started),
                    result_count=self._result_count,
                    raw_count=raw_count,
                    normalized_count=normalized_count,
                )

    @staticmethod
    def _keyword(query: CompQuery) -> str:
        value = canonical_comp_keyword(query.candidate.display_name)
        value = _CONTROL_CHARACTERS.sub(" ", value)
        value = _WHITESPACE.sub(" ", value).strip()
        if not value:
            raise SerpApiShoppingError(
                "COMP_RESPONSE_INVALID", "Recognition produced an empty search term."
            )
        return value[:160]

    @staticmethod
    def _raise_for_status(response: httpx.Response) -> None:
        if response.status_code in {401, 403}:
            raise SerpApiShoppingError(
                "COMP_AUTH_FAILED", "SerpApi authentication failed."
            )
        if response.status_code == 408:
            raise SerpApiShoppingError(
                "COMP_TIMEOUT", "SerpApi Google Shopping Light request timed out."
            )
        if response.status_code == 429:
            raise SerpApiShoppingError(
                "COMP_RATE_LIMITED", "SerpApi rate limit was reached."
            )
        if response.status_code >= 400:
            raise SerpApiShoppingError(
                "COMP_PROVIDER_ERROR",
                "SerpApi Google Shopping Light returned an error.",
            )

    @staticmethod
    def _payload(response: httpx.Response) -> dict[str, Any]:
        try:
            payload = response.json()
        except ValueError as error:
            raise SerpApiShoppingError(
                "COMP_RESPONSE_INVALID", "SerpApi response is not valid JSON."
            ) from error
        if not isinstance(payload, dict):
            raise SerpApiShoppingError(
                "COMP_RESPONSE_INVALID", "SerpApi response must be a JSON object."
            )
        return payload

    def _normalize_payload(
        self,
        payload: dict[str, Any],
        *,
        query: CompQuery,
    ) -> list[PriceEvidence]:
        retrieved_at = datetime.now(UTC).isoformat()
        evidence: list[PriceEvidence] = []
        for item in _shopping_items(payload)[: self._result_count]:
            normalized = self._normalize_item(
                item,
                query=query,
                retrieved_at=retrieved_at,
            )
            if normalized is not None:
                evidence.append(normalized)
        return evidence

    def _normalize_item(
        self,
        item: object,
        *,
        query: CompQuery,
        retrieved_at: str,
    ) -> PriceEvidence | None:
        if not isinstance(item, dict):
            return None
        title = item.get("title")
        if not isinstance(title, str) or not title.strip():
            return None
        amount = _extract_usd_amount(item)
        if amount is None or amount <= 0:
            return None
        provider_ref = _provider_ref(item)
        if provider_ref is None:
            return None

        return PriceEvidence(
            evidence_kind="active_listing_proxy",
            price_basis="active_asking",
            amount=Money(amount=f"{amount:.2f}", currency="USD"),
            source="serpapi_google_shopping_light",
            provider_item_ref=provider_ref,
            retrieved_at=retrieved_at,
            identity_match=title_identity_match(
                query.candidate.display_name,
                title,
                identity_anchors=query.candidate.identity_anchors,
                identity_aliases=query.candidate.identity_aliases,
            ),
            provider_operation="google_shopping_light",
            provider_endpoint="/search?engine=google_shopping_light",
            marketplace="google.com/shopping",
            source_title=title[:512],
            image_url=_safe_listing_image_url(item),
        )


class SerperGoogleShoppingAdapter(CompProviderPort):
    """Active asking-price proxy via Serper Google Shopping API."""

    adapter_id = "serper-google-shopping-active-v1"

    def __init__(
        self,
        credentials: SerperShoppingCredentials | None,
        *,
        client: httpx.Client | None = None,
        endpoint: str = SERPER_SHOPPING_ENDPOINT,
        timeout_seconds: float = 4.0,
        result_count: int = 40,
        max_response_bytes: int = 1_000_000,
        debug_log: CompDebugLog | None = None,
    ) -> None:
        if not 3 <= result_count <= 40:
            raise ValueError("result_count must be between 3 and 40")
        self._credentials = credentials
        self._client = client or httpx.Client(
            timeout=timeout_seconds,
            follow_redirects=False,
            trust_env=False,
        )
        self._endpoint = endpoint
        self._result_count = result_count
        self._max_response_bytes = max_response_bytes
        self._debug_log = debug_log

    def retrieve(self, query: CompQuery) -> list[PriceEvidence]:
        if self._credentials is None:
            raise SerperShoppingError(
                "COMP_AUTH_FAILED",
                "Serper API key is not configured; active provider is unavailable.",
            )
        keyword = SerpApiGoogleShoppingLightAdapter._keyword(query)
        started = comp_stage_started()
        status = "error"
        raw_count: int | None = None
        normalized_count: int | None = None
        error_code: str | None = None
        try:
            response = self._client.post(
                self._endpoint,
                json={
                    "q": keyword,
                    "num": self._result_count,
                },
                headers={
                    "X-API-KEY": self._credentials.api_key,
                    "Content-Type": "application/json",
                },
            )
        except httpx.TimeoutException as error:
            error_code = "COMP_TIMEOUT"
            raise SerperShoppingError(
                "COMP_TIMEOUT", "Serper Shopping request timed out."
            ) from error
        except httpx.HTTPError as error:
            error_code = "COMP_PROVIDER_ERROR"
            raise SerperShoppingError(
                "COMP_PROVIDER_ERROR", "Serper Shopping request failed."
            ) from error
        finally:
            if self._debug_log is not None and error_code is not None:
                self._debug_log.record(
                    "comp_provider_result",
                    provider=self.adapter_id,
                    evidence_kind="active_listing_proxy",
                    status=status,
                    error_code=error_code,
                    keyword=keyword,
                    elapsed_ms=comp_elapsed_ms(started),
                    result_count=self._result_count,
                )

        try:
            self._raise_for_status(response)
            if len(response.content) > self._max_response_bytes:
                raise SerperShoppingError(
                    "COMP_RESPONSE_INVALID", "Serper response exceeded the size limit."
                )
            payload = self._payload(response)
            items = _serper_shopping_items(payload)
            raw_count = len(items)
            if self._debug_log is not None:
                self._debug_log.record_payload(
                    "serper_shopping_response_payload",
                    provider=self.adapter_id,
                    evidence_kind="active_listing_proxy",
                    keyword=keyword,
                    http_status=response.status_code,
                    raw_count=raw_count,
                    payload=payload,
                )
            evidence = self._normalize_payload(payload, query=query)
            normalized_count = len(evidence)
            status = "success"
            return evidence
        except SerperShoppingError as error:
            error_code = error.code
            raise
        finally:
            if self._debug_log is not None:
                self._debug_log.record(
                    "comp_provider_result",
                    provider=self.adapter_id,
                    evidence_kind="active_listing_proxy",
                    status=status,
                    error_code=error_code,
                    keyword=keyword,
                    elapsed_ms=comp_elapsed_ms(started),
                    result_count=self._result_count,
                    raw_count=raw_count,
                    normalized_count=normalized_count,
                )

    @staticmethod
    def _raise_for_status(response: httpx.Response) -> None:
        if response.status_code in {401, 403}:
            raise SerperShoppingError(
                "COMP_AUTH_FAILED", "Serper authentication failed."
            )
        if response.status_code == 408:
            raise SerperShoppingError(
                "COMP_TIMEOUT", "Serper Shopping request timed out."
            )
        if response.status_code == 429:
            raise SerperShoppingError(
                "COMP_RATE_LIMITED", "Serper rate limit was reached."
            )
        if response.status_code >= 400:
            raise SerperShoppingError(
                "COMP_PROVIDER_ERROR", "Serper Shopping returned an error."
            )

    @staticmethod
    def _payload(response: httpx.Response) -> dict[str, Any]:
        try:
            payload = response.json()
        except ValueError as error:
            raise SerperShoppingError(
                "COMP_RESPONSE_INVALID", "Serper response is not valid JSON."
            ) from error
        if not isinstance(payload, dict):
            raise SerperShoppingError(
                "COMP_RESPONSE_INVALID", "Serper response must be a JSON object."
            )
        return payload

    def _normalize_payload(
        self,
        payload: dict[str, Any],
        *,
        query: CompQuery,
    ) -> list[PriceEvidence]:
        retrieved_at = datetime.now(UTC).isoformat()
        evidence: list[PriceEvidence] = []
        for item in _serper_shopping_items(payload)[: self._result_count]:
            normalized = _normalize_active_item(
                item,
                query=query,
                retrieved_at=retrieved_at,
                source="serper_google_shopping",
                provider_operation="shopping",
                provider_endpoint="/shopping",
                marketplace="google.serper.dev/shopping",
                fallback_ref_prefix="serper-shopping-position",
            )
            if normalized is not None:
                evidence.append(normalized)
        return evidence


class EbayHtmlActiveListingsAdapter(CompProviderPort):
    """Experimental active asking-price proxy via eBay public search HTML.

    This adapter intentionally implements the lightweight search-page approach used by
    common Scrapy eBay examples without embedding Scrapy in the request path. It is
    meant for eBay-only comparison/fallback, not as the default fast provider.
    """

    adapter_id = "ebay-html-active-v1"

    def __init__(
        self,
        *,
        client: httpx.Client | None = None,
        endpoint: str = EBAY_SEARCH_ENDPOINT,
        timeout_seconds: float = 8.0,
        result_count: int = 40,
        max_response_bytes: int = 2_000_000,
        debug_log: CompDebugLog | None = None,
    ) -> None:
        if not 3 <= result_count <= 60:
            raise ValueError("result_count must be between 3 and 60")
        self._client = client or httpx.Client(
            timeout=timeout_seconds,
            follow_redirects=True,
            trust_env=False,
        )
        self._endpoint = endpoint
        self._result_count = result_count
        self._max_response_bytes = max_response_bytes
        self._debug_log = debug_log

    def retrieve(self, query: CompQuery) -> list[PriceEvidence]:
        keyword = SerpApiGoogleShoppingLightAdapter._keyword(query)
        started = comp_stage_started()
        status = "error"
        raw_count: int | None = None
        normalized_count: int | None = None
        error_code: str | None = None
        url = self._search_url(keyword)
        try:
            response = self._client.get(url, headers=_ebay_search_headers())
        except httpx.TimeoutException as error:
            error_code = "COMP_TIMEOUT"
            raise EbayHtmlActiveListingsError(
                "COMP_TIMEOUT", "eBay active search HTML request timed out."
            ) from error
        except httpx.HTTPError as error:
            error_code = "COMP_PROVIDER_ERROR"
            raise EbayHtmlActiveListingsError(
                "COMP_PROVIDER_ERROR", "eBay active search HTML request failed."
            ) from error
        finally:
            if self._debug_log is not None and error_code is not None:
                self._debug_log.record(
                    "comp_provider_result",
                    provider=self.adapter_id,
                    evidence_kind="active_listing_proxy",
                    status=status,
                    error_code=error_code,
                    keyword=keyword,
                    elapsed_ms=comp_elapsed_ms(started),
                    result_count=self._result_count,
                )

        try:
            self._raise_for_status(response)
            if len(response.content) > self._max_response_bytes:
                raise EbayHtmlActiveListingsError(
                    "COMP_RESPONSE_INVALID", "eBay active search response exceeded the size limit."
                )
            html = response.text
            if _looks_like_ebay_challenge(response, html):
                raise EbayHtmlActiveListingsError(
                    "COMP_PROVIDER_ERROR",
                    "eBay returned a security challenge for active listing search.",
                )
            items = _parse_ebay_search_items(html, max_items=self._result_count)
            raw_count = len(items)
            if self._debug_log is not None:
                self._debug_log.record_payload(
                    "ebay_html_active_response_payload",
                    provider=self.adapter_id,
                    evidence_kind="active_listing_proxy",
                    keyword=keyword,
                    http_status=response.status_code,
                    raw_count=raw_count,
                    payload={"items": items[: self._result_count]},
                )
            retrieved_at = datetime.now(UTC).isoformat()
            evidence = [
                normalized
                for item in items[: self._result_count]
                if (
                    normalized := _normalize_active_item(
                        item,
                        query=query,
                        retrieved_at=retrieved_at,
                        source="ebay_html_search",
                        provider_operation="search_html",
                        provider_endpoint="/sch/i.html",
                        marketplace="ebay.com",
                        fallback_ref_prefix="ebay-html-position",
                    )
                )
                is not None
            ]
            normalized_count = len(evidence)
            status = "success"
            return evidence
        except EbayHtmlActiveListingsError as error:
            error_code = error.code
            raise
        finally:
            if self._debug_log is not None:
                self._debug_log.record(
                    "comp_provider_result",
                    provider=self.adapter_id,
                    evidence_kind="active_listing_proxy",
                    status=status,
                    error_code=error_code,
                    keyword=keyword,
                    elapsed_ms=comp_elapsed_ms(started),
                    result_count=self._result_count,
                    raw_count=raw_count,
                    normalized_count=normalized_count,
                )

    def _search_url(self, keyword: str) -> str:
        params = {
            "_nkw": keyword,
            "_sop": "12",
            "_from": "R40",
            "_sacat": "0",
            "LH_BIN": "1",
            "rt": "nc",
            "_udlo": "0",
        }
        return f"{self._endpoint}?{urlencode(params)}"

    @staticmethod
    def _raise_for_status(response: httpx.Response) -> None:
        if response.status_code in {401, 403}:
            raise EbayHtmlActiveListingsError(
                "COMP_AUTH_FAILED", "eBay active search was blocked or unauthorized."
            )
        if response.status_code == 408:
            raise EbayHtmlActiveListingsError(
                "COMP_TIMEOUT", "eBay active search timed out."
            )
        if response.status_code == 429:
            raise EbayHtmlActiveListingsError(
                "COMP_RATE_LIMITED", "eBay active search rate limit was reached."
            )
        if response.status_code >= 400:
            raise EbayHtmlActiveListingsError(
                "COMP_PROVIDER_ERROR", "eBay active search returned an error."
            )


def _shopping_items(payload: dict[str, Any]) -> list[object]:
    items: list[object] = []
    for key in ("shopping_results", "inline_shopping_results"):
        value = payload.get(key)
        if isinstance(value, list):
            items.extend(value)
    return items


def _serper_shopping_items(payload: dict[str, Any]) -> list[object]:
    items: list[object] = []
    for key in ("shopping", "shopping_results", "inline_shopping_results"):
        value = payload.get(key)
        if isinstance(value, list):
            items.extend(value)
    return items


def _extract_usd_amount(item: dict[str, Any]) -> Decimal | None:
    for key in ("extracted_price", "extractedPrice"):
        extracted = item.get(key)
        if isinstance(extracted, int | float | str):
            try:
                amount = Decimal(str(extracted).replace(",", ""))
                return amount if amount > 0 else None
            except InvalidOperation:
                pass

    price = item.get("price")
    if not isinstance(price, str) or "$" not in price:
        return None
    match = _PRICE.search(price)
    if match is None:
        return None
    try:
        amount = Decimal(match.group(1).replace(",", ""))
    except InvalidOperation:
        return None
    return amount if amount > 0 else None


def _provider_ref(
    item: dict[str, Any],
    *,
    fallback_ref_prefix: str = "shopping-position",
) -> str | None:
    for key in ("product_id", "serpapi_product_id", "productId"):
        value = item.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()[:256]
    position = item.get("position")
    title = item.get("title")
    if isinstance(position, int) and isinstance(title, str) and title.strip():
        return f"{fallback_ref_prefix}-{position}"
    return None


def _safe_listing_image_url(item: dict[str, Any]) -> str | None:
    for key in ("imageUrl", "thumbnail", "thumbnailUrl", "image"):
        value = item.get(key)
        if not isinstance(value, str):
            continue
        url = value.strip()
        if url.startswith(("https://", "http://")):
            return url[:2048]
    return None


def _normalize_active_item(
    item: object,
    *,
    query: CompQuery,
    retrieved_at: str,
    source: str,
    provider_operation: str,
    provider_endpoint: str,
    marketplace: str,
    fallback_ref_prefix: str = "shopping-position",
) -> PriceEvidence | None:
    if not isinstance(item, dict):
        return None
    title = item.get("title")
    if not isinstance(title, str) or not title.strip():
        return None
    amount = _extract_usd_amount(item)
    if amount is None or amount <= 0:
        return None
    provider_ref = _provider_ref(item, fallback_ref_prefix=fallback_ref_prefix)
    if provider_ref is None:
        return None

    return PriceEvidence(
        evidence_kind="active_listing_proxy",
        price_basis="active_asking",
        amount=Money(amount=f"{amount:.2f}", currency="USD"),
        source=source,
        provider_item_ref=provider_ref,
        retrieved_at=retrieved_at,
        identity_match=title_identity_match(
            query.candidate.display_name,
            title,
            identity_anchors=query.candidate.identity_anchors,
            identity_aliases=query.candidate.identity_aliases,
        ),
        provider_operation=provider_operation,
        provider_endpoint=provider_endpoint,
        marketplace=marketplace,
        source_title=title[:512],
        image_url=_safe_listing_image_url(item),
    )


def _ebay_search_headers() -> dict[str, str]:
    return {
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Connection": "keep-alive",
        "Referer": "https://www.ebay.com/",
        "Upgrade-Insecure-Requests": "1",
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/119.0.0.0 Safari/537.36"
        ),
    }


def _looks_like_ebay_challenge(response: httpx.Response, html: str) -> bool:
    url = str(response.url).lower()
    sample = html[:20_000].lower()
    return (
        "sec.ebay.com" in url
        or "splashui/challenge" in url
        or "splashui/challenge" in sample
        or "verify yourself to continue" in sample
    )


def _parse_ebay_search_items(html: str, *, max_items: int) -> list[dict[str, Any]]:
    starts = [match.start() for match in _S_ITEM_START.finditer(html)]
    items: list[dict[str, Any]] = []
    for index, start in enumerate(starts):
        end = starts[index + 1] if index + 1 < len(starts) else min(len(html), start + 60_000)
        fragment = html[start:end]
        item = _parse_ebay_search_fragment(fragment, position=len(items) + 1)
        if item is None:
            continue
        items.append(item)
        if len(items) >= max_items:
            break
    return items


def _parse_ebay_search_fragment(fragment: str, *, position: int) -> dict[str, Any] | None:
    title = _extract_ebay_title(fragment)
    if not title or title.lower() in {"shop on ebay", "new listing"}:
        return None
    price = _extract_ebay_price(fragment)
    if not price:
        return None
    url = _extract_first_match(_HREF, fragment)
    item_id = _extract_ebay_item_id(url) if url else None
    image_url = _extract_ebay_image(fragment)
    item: dict[str, Any] = {
        "title": title,
        "price": price,
        "position": position,
    }
    if url:
        item["link"] = url[:2048]
    if item_id:
        item["product_id"] = item_id
    if image_url:
        item["image"] = image_url
    return item


def _extract_ebay_title(fragment: str) -> str | None:
    patterns = (
        r"<div\b[^>]*class=[\"'][^\"']*s-item__title[^\"']*[\"'][^>]*>(.*?)</div>",
        r"<span\b[^>]*role=[\"']heading[\"'][^>]*>(.*?)</span>",
        r"<h3\b[^>]*class=[\"'][^\"']*s-item__title[^\"']*[\"'][^>]*>(.*?)</h3>",
    )
    for pattern in patterns:
        match = re.search(pattern, fragment, re.I | re.S)
        if match is None:
            continue
        title = _clean_html_text(match.group(1))
        title = re.sub(r"^New Listing\s*", "", title, flags=re.I).strip()
        if title:
            return title
    return None


def _extract_ebay_price(fragment: str) -> str | None:
    match = re.search(
        r"<span\b[^>]*class=[\"'][^\"']*s-item__price[^\"']*[\"'][^>]*>(.*?)</span>",
        fragment,
        re.I | re.S,
    )
    if match is None:
        return None
    text = _clean_html_text(match.group(1))
    if "$" not in text:
        return None
    amount = _PRICE.search(text)
    if amount is None:
        return None
    return f"${amount.group(1)}"


def _extract_ebay_image(fragment: str) -> str | None:
    for match in _IMAGE.finditer(fragment):
        url = unescape(match.group(1)).strip()
        if url.startswith(("https://", "http://")) and "ir.ebaystatic.com" not in url:
            return url[:2048]
    return None


def _extract_first_match(pattern: re.Pattern[str], value: str) -> str | None:
    match = pattern.search(value)
    if match is None:
        return None
    return unescape(match.group(1)).strip()


def _extract_ebay_item_id(url: str | None) -> str | None:
    if not url:
        return None
    match = _ITEM_ID.search(url)
    return match.group(1) if match else None


def _clean_html_text(value: str) -> str:
    text = _TAG.sub(" ", value)
    text = unescape(text)
    return _HTML_SPACE.sub(" ", text).strip()
