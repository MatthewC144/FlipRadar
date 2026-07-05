from __future__ import annotations

import os
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

import httpx

from flipradar_contracts import Money, PriceEvidence

from .comp import (
    CompDebugLog,
    CompProviderPort,
    CompQuery,
    canonical_comp_keyword,
    comp_elapsed_ms,
    comp_stage_started,
)


APIFY_ACTOR_ID = "caffein.dev~ebay-sold-listings"
APIFY_RUN_URL = (
    f"https://api.apify.com/v2/actors/{APIFY_ACTOR_ID}"
    "/run-sync-get-dataset-items"
)
_CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f]")
_WHITESPACE = re.compile(r"\s+")
_TOKEN = re.compile(r"[a-z0-9]+")


def title_identity_match(
    candidate_name: str,
    listing_title: str,
    *,
    identity_anchors: list[str] | None = None,
    identity_aliases: list[str] | None = None,
) -> float:
    """Return the production structured-profile or fallback identity score."""
    has_profile = bool(identity_anchors or identity_aliases)
    if has_profile:
        listing_tokens = set(_TOKEN.findall(listing_title.casefold()))
        anchors = _bounded_profile_phrases(identity_anchors)
        aliases = _bounded_profile_phrases(identity_aliases)
        anchor_match = bool(anchors) and all(
            phrase_tokens <= listing_tokens
            for phrase_tokens in anchors
        )
        alias_match = any(
            phrase_tokens <= listing_tokens
            for phrase_tokens in aliases
        )
        return 1.0 if anchor_match or alias_match else 0.0

    candidate_tokens = set(_TOKEN.findall(candidate_name.casefold()))
    if not candidate_tokens:
        return 0.0
    listing_tokens = set(_TOKEN.findall(listing_title.casefold()))
    return round(len(candidate_tokens & listing_tokens) / len(candidate_tokens), 4)


def _bounded_profile_phrases(values: list[str] | None) -> tuple[set[str], ...]:
    if not values:
        return ()
    phrases: list[set[str]] = []
    for value in values[:12]:
        if not isinstance(value, str):
            continue
        tokens = set(_TOKEN.findall(value[:64].casefold()))
        if tokens:
            phrases.append(tokens)
    return tuple(phrases)


@dataclass(frozen=True)
class ApifyCredentials:
    api_token: str

    @classmethod
    def from_environment(cls) -> ApifyCredentials | None:
        api_token = os.getenv("APIFY_API_TOKEN")
        if not api_token:
            return None
        return cls(api_token=api_token)


class ApifyAdapterError(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class ApifySoldListingsAdapter(CompProviderPort):
    """Experimental Community Actor adapter for disclosed eBay sold listings."""

    adapter_id = "apify-caffein-ebay-sold-listings-v1"

    def __init__(
        self,
        credentials: ApifyCredentials | None,
        *,
        client: httpx.Client | None = None,
        run_url: str = APIFY_RUN_URL,
        ebay_site: str = "ebay.com",
        days_to_scrape: int = 30,
        result_count: int = 20,
        timeout_seconds: float = 8.0,
        max_response_bytes: int = 1_000_000,
        max_total_charge_usd: float | None = None,
        debug_log: CompDebugLog | None = None,
    ) -> None:
        if not 1 <= days_to_scrape <= 90:
            raise ValueError("days_to_scrape must be between 1 and 90")
        if not 3 <= result_count <= 100:
            raise ValueError("result_count must be between 3 and 100")
        self._credentials = credentials
        self._client = client or httpx.Client(
            timeout=timeout_seconds,
            follow_redirects=False,
            trust_env=False,
        )
        self._run_url = run_url
        self._ebay_site = ebay_site
        self._days_to_scrape = days_to_scrape
        self._result_count = result_count
        self._timeout_seconds = timeout_seconds
        self._max_response_bytes = max_response_bytes
        self._max_total_charge_usd = (
            max_total_charge_usd
            if max_total_charge_usd is not None
            else round((result_count * 0.004) + 0.01, 2)
        )
        self._debug_log = debug_log
        if self._max_total_charge_usd <= 0:
            raise ValueError("max_total_charge_usd must be positive")

    def retrieve(self, query: CompQuery) -> list[PriceEvidence]:
        if self._credentials is None:
            raise ApifyAdapterError(
                "COMP_AUTH_FAILED",
                "Apify API token is not configured; sold provider is unavailable.",
            )
        keyword = self._keyword(query)
        started = comp_stage_started()
        status = "error"
        raw_count: int | None = None
        normalized_count: int | None = None
        error_code: str | None = None
        try:
            response = self._client.post(
                self._run_url,
                params={
                    "timeout": self._timeout_seconds,
                    "maxItems": self._result_count,
                    "maxTotalChargeUsd": self._max_total_charge_usd,
                },
                json={
                    "keywords": [keyword],
                    "daysToScrape": self._days_to_scrape,
                    "count": self._result_count,
                    "ebaySite": self._ebay_site,
                    "sortOrder": "endedRecently",
                    "minPrice": 0,
                    "itemLocation": "default",
                    "itemCondition": "any",
                },
                headers={
                    "Authorization": f"Bearer {self._credentials.api_token}",
                    "Content-Type": "application/json",
                },
            )
        except httpx.TimeoutException as error:
            error_code = "COMP_TIMEOUT"
            raise ApifyAdapterError(
                "COMP_TIMEOUT", "Apify sold-listings Actor timed out."
            ) from error
        except httpx.HTTPError as error:
            error_code = "COMP_PROVIDER_ERROR"
            raise ApifyAdapterError(
                "COMP_PROVIDER_ERROR", "Apify sold-listings request failed."
            ) from error
        finally:
            if self._debug_log is not None and error_code is not None:
                self._debug_log.record(
                    "comp_provider_result",
                    provider=self.adapter_id,
                    evidence_kind="sold_transaction",
                    status=status,
                    error_code=error_code,
                    keyword=keyword,
                    elapsed_ms=comp_elapsed_ms(started),
                    days_to_scrape=self._days_to_scrape,
                    result_count=self._result_count,
                )

        try:
            self._raise_for_status(response)
            if len(response.content) > self._max_response_bytes:
                raise ApifyAdapterError(
                    "COMP_RESPONSE_INVALID", "Apify response exceeded the size limit."
                )
            items = self._items(response)
            raw_count = len(items)
            evidence = self._normalize_items(items, query=query)
            normalized_count = len(evidence)
            status = "success"
            return evidence
        except ApifyAdapterError as error:
            error_code = error.code
            raise
        finally:
            if self._debug_log is not None:
                self._debug_log.record(
                    "comp_provider_result",
                    provider=self.adapter_id,
                    evidence_kind="sold_transaction",
                    status=status,
                    error_code=error_code,
                    keyword=keyword,
                    elapsed_ms=comp_elapsed_ms(started),
                    days_to_scrape=self._days_to_scrape,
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
            raise ApifyAdapterError(
                "COMP_RESPONSE_INVALID", "Recognition produced an empty search term."
            )
        return value[:160]

    @staticmethod
    def _raise_for_status(response: httpx.Response) -> None:
        if response.status_code in {401, 403}:
            raise ApifyAdapterError(
                "COMP_AUTH_FAILED", "Apify authentication failed."
            )
        if response.status_code == 429:
            raise ApifyAdapterError(
                "COMP_RATE_LIMITED", "Apify rate limit was reached."
            )
        if response.status_code == 408:
            raise ApifyAdapterError(
                "COMP_TIMEOUT", "Apify sold-listings Actor timed out."
            )
        if response.status_code >= 400:
            raise ApifyAdapterError(
                "COMP_PROVIDER_ERROR", "Apify sold-listings Actor returned an error."
            )

    @staticmethod
    def _items(response: httpx.Response) -> list[Any]:
        try:
            items = response.json()
        except ValueError as error:
            raise ApifyAdapterError(
                "COMP_RESPONSE_INVALID", "Apify response is not valid JSON."
            ) from error
        if not isinstance(items, list):
            raise ApifyAdapterError(
                "COMP_RESPONSE_INVALID", "Apify response must be a dataset array."
            )
        return items

    def _normalize_items(
        self, items: list[Any], *, query: CompQuery
    ) -> list[PriceEvidence]:
        retrieved_at = datetime.now(UTC).isoformat()
        evidence: list[PriceEvidence] = []
        for item in items[: self._result_count]:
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
        if not isinstance(item, dict) or item.get("isBestOfferAccepted") is True:
            return None
        item_id = item.get("itemId")
        title = item.get("title")
        sold_at = item.get("endedAt")
        if (
            not isinstance(item_id, str)
            or not item_id
            or not isinstance(title, str)
            or not title
            or not isinstance(sold_at, str)
            or not sold_at
            or item.get("soldCurrency") != "USD"
        ):
            return None
        try:
            amount = Decimal(str(item["soldPrice"]))
            datetime.fromisoformat(sold_at.replace("Z", "+00:00"))
        except (InvalidOperation, KeyError, TypeError, ValueError):
            return None
        if amount <= 0:
            return None

        return PriceEvidence(
            evidence_kind="sold_transaction",
            price_basis="sold_item_price",
            amount=Money(amount=f"{amount:.2f}", currency="USD"),
            source="apify_community_actor",
            provider_item_ref=item_id[:256],
            retrieved_at=retrieved_at,
            identity_match=title_identity_match(
                query.candidate.display_name,
                title,
                identity_anchors=query.candidate.identity_anchors,
                identity_aliases=query.candidate.identity_aliases,
            ),
            provider_operation="run-sync-get-dataset-items",
            provider_endpoint=(
                f"/v2/actors/{APIFY_ACTOR_ID}/run-sync-get-dataset-items"
            ),
            marketplace=self._ebay_site,
            sold_at=sold_at,
            source_title=title[:512],
        )
