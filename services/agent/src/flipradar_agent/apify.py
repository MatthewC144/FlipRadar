from __future__ import annotations

import os
import re
import time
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
from .listing_forms import is_excluded_sold_title
from .provider_runs import ProviderRunRecord, ProviderRunStore


APIFY_ACTOR_ID = "caffein.dev~ebay-sold-listings"
APIFY_RUN_URL = (
    f"https://api.apify.com/v2/actors/{APIFY_ACTOR_ID}"
    "/run-sync-get-dataset-items"
)
APIFY_AUTOMATION_LAB_ACTOR_ID = "automation-lab~ebay-sold-scraper"
APIFY_AUTOMATION_LAB_RUN_URL = (
    f"https://api.apify.com/v2/actors/{APIFY_AUTOMATION_LAB_ACTOR_ID}"
    "/run-sync-get-dataset-items"
)
APIFY_MEMO23_ACTOR_ID = "memo23~ebay-search-scraper-ppe"
APIFY_MEMO23_RUN_URL = (
    f"https://api.apify.com/v2/actors/{APIFY_MEMO23_ACTOR_ID}"
    "/run-sync-get-dataset-items"
)
_CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f]")
_WHITESPACE = re.compile(r"\s+")
_TOKEN = re.compile(r"[a-z0-9]+")
_IDENTITY_TOKEN_NOISE = {
    "a",
    "all",
    "and",
    "card",
    "carded",
    "car",
    "cars",
    "collector",
    "die",
    "diecast",
    "ebay",
    "for",
    "hotwheels",
    "in",
    "listing",
    "listings",
    "mattel",
    "new",
    "nos",
    "of",
    "on",
    "sale",
    "sealed",
    "series",
    "the",
    "toy",
    "unopened",
    "vehicle",
    "vehicles",
    "vintage",
    "with",
}
_SOLD_RELEVANCE_THRESHOLD = Decimal("0.75")
_MODEL_ANCHOR_NOISE = {
    "anniversary",
    "car",
    "cars",
    "card",
    "carded",
    "collector",
    "culture",
    "diecast",
    "edition",
    "hot",
    "hunt",
    "hunts",
    "limited",
    "mainline",
    "mainlines",
    "mattel",
    "new",
    "premium",
    "scale",
    "series",
    "super",
    "t",
    "the",
    "toy",
    "treasure",
    "vehicle",
    "vehicles",
    "wheels",
}
_CATEGORY_OR_PICKLIST_TITLE = re.compile(
    r"\b(?:"
    r"for\s+sale|"
    r"cars,\s*trucks\s*&\s*vans|"
    r"contemporary\s+manufacture|"
    r"mainlines?,\s*treasure\s+hunts?|"
    r"anniversary\s+releases?|"
    r"updated|"
    r"many\s+more\s+available"
    r")\b",
    re.IGNORECASE,
)
_SPECIAL_PRODUCTION_TITLE = re.compile(
    r"\b(?:prototype|proto|factory\s+test\s+run|test\s+run|rivet)\b",
    re.IGNORECASE,
)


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

    candidate_tokens = _identity_match_tokens(candidate_name)
    if not candidate_tokens:
        return 0.0
    listing_tokens = _identity_match_tokens(listing_title)
    return round(len(candidate_tokens & listing_tokens) / len(candidate_tokens), 4)


def _identity_match_tokens(value: str) -> set[str]:
    """Return product-identity tokens after removing marketplace/page noise."""
    source = _CONTROL_CHARACTERS.sub(" ", value.split("|", 1)[0])
    return {
        token
        for token in _TOKEN.findall(source.casefold())
        if token not in _IDENTITY_TOKEN_NOISE
    }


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


@dataclass(frozen=True)
class SoldListingRelevance:
    accepted: bool
    identity_match: float
    rejection_reasons: tuple[str, ...]


def sold_listing_relevance(
    candidate_name: str,
    listing_title: str,
    *,
    identity_anchors: list[str] | None = None,
    identity_aliases: list[str] | None = None,
) -> SoldListingRelevance:
    """Return whether a sold listing is safe enough to enter valuation evidence."""
    identity_match = title_identity_match(
        candidate_name,
        listing_title,
        identity_anchors=identity_anchors,
        identity_aliases=identity_aliases,
    )
    reasons: list[str] = []
    if Decimal(str(identity_match)) < _SOLD_RELEVANCE_THRESHOLD:
        reasons.append("identity_match_below_threshold")
    if is_excluded_sold_title(listing_title, candidate_name=candidate_name):
        reasons.append("title_form_excluded")
    if _CATEGORY_OR_PICKLIST_TITLE.search(listing_title):
        reasons.append("marketplace_category_or_picklist_title")
    if _special_production_mismatch(candidate_name, listing_title):
        reasons.append("special_production_mismatch")
    missing_model_anchors = _missing_model_anchor_tokens(candidate_name, listing_title)
    if missing_model_anchors:
        reasons.append("missing_model_anchors:" + ",".join(missing_model_anchors[:4]))
    return SoldListingRelevance(
        accepted=not reasons,
        identity_match=identity_match,
        rejection_reasons=tuple(reasons),
    )


def _missing_model_anchor_tokens(candidate_name: str, listing_title: str) -> list[str]:
    anchors = _model_anchor_tokens(candidate_name)
    if not anchors:
        return []
    listing_tokens = set(_TOKEN.findall(listing_title.casefold()))
    return sorted(token for token in anchors if token not in listing_tokens)


def _model_anchor_tokens(value: str) -> set[str]:
    tokens = _TOKEN.findall(value.split("|", 1)[0].casefold())
    anchors: set[str] = set()
    for token in tokens:
        if token in _MODEL_ANCHOR_NOISE:
            continue
        if token.isdigit() and len(token) == 4:
            continue
        if len(token) == 1 and not token.isdigit():
            continue
        anchors.add(token)
    if len(anchors) > 5:
        return set()
    return anchors


def _special_production_mismatch(candidate_name: str, listing_title: str) -> bool:
    if not _SPECIAL_PRODUCTION_TITLE.search(listing_title):
        return False
    return not _SPECIAL_PRODUCTION_TITLE.search(candidate_name)


def _record_rejection(
    rejections: list[dict[str, object]],
    *,
    title: str | None,
    item_id: str | None,
    relevance: SoldListingRelevance,
) -> None:
    rejections.append(
        {
            "item_id": item_id[:128] if item_id else None,
            "title": title[:160] if title else None,
            "identity_match": relevance.identity_match,
            "reasons": list(relevance.rejection_reasons),
        }
    )


@dataclass(frozen=True)
class ProviderRun:
    provider_id: str
    actor_id: str
    run_id: str
    status: str
    default_dataset_id: str | None = None
    request_json: dict[str, Any] | None = None


class ApifyRunClient:
    """Async Apify actor lifecycle client: start, inspect, fetch dataset."""

    _BASE_URL = "https://api.apify.com/v2"

    def __init__(
        self,
        credentials: ApifyCredentials | None,
        *,
        client: httpx.Client | None = None,
        timeout_seconds: float = 10.0,
        max_response_bytes: int = 1_000_000,
    ) -> None:
        self._credentials = credentials
        self._client = client or httpx.Client(
            timeout=timeout_seconds,
            follow_redirects=False,
            trust_env=False,
        )
        self._max_response_bytes = max_response_bytes

    def start_run(
        self,
        *,
        actor_id: str,
        input_json: dict[str, Any],
        provider_id: str,
        max_items: int,
        max_total_charge_usd: float,
    ) -> ProviderRun:
        if self._credentials is None:
            raise ApifyAdapterError(
                "COMP_AUTH_FAILED",
                "Apify API token is not configured; async run cannot start.",
            )
        response = self._request(
            "POST",
            f"{self._BASE_URL}/actors/{actor_id}/runs",
            params={
                "maxItems": max_items,
                "maxTotalChargeUsd": max_total_charge_usd,
            },
            json=input_json,
        )
        data = self._data(response)
        run_id = data.get("id")
        status = data.get("status")
        if not isinstance(run_id, str) or not isinstance(status, str):
            raise ApifyAdapterError(
                "COMP_RESPONSE_INVALID",
                "Apify start-run response did not include run id and status.",
            )
        dataset_id = data.get("defaultDatasetId")
        return ProviderRun(
            provider_id=provider_id,
            actor_id=actor_id,
            run_id=run_id,
            status=status,
            default_dataset_id=dataset_id if isinstance(dataset_id, str) else None,
            request_json=input_json,
        )

    def get_run(
        self,
        *,
        run_id: str,
        provider_id: str,
        actor_id: str,
    ) -> ProviderRun:
        response = self._request("GET", f"{self._BASE_URL}/actor-runs/{run_id}")
        data = self._data(response)
        status = data.get("status")
        if not isinstance(status, str):
            raise ApifyAdapterError(
                "COMP_RESPONSE_INVALID",
                "Apify run response did not include status.",
            )
        dataset_id = data.get("defaultDatasetId")
        return ProviderRun(
            provider_id=provider_id,
            actor_id=actor_id,
            run_id=run_id,
            status=status,
            default_dataset_id=dataset_id if isinstance(dataset_id, str) else None,
        )

    def get_dataset_items(self, dataset_id: str) -> list[Any]:
        response = self._request(
            "GET",
            f"{self._BASE_URL}/datasets/{dataset_id}/items",
            params={"clean": "true", "format": "json"},
        )
        if len(response.content) > self._max_response_bytes:
            raise ApifyAdapterError(
                "COMP_RESPONSE_INVALID",
                "Apify dataset response exceeded the size limit.",
            )
        try:
            payload = response.json()
        except ValueError as error:
            raise ApifyAdapterError(
                "COMP_RESPONSE_INVALID",
                "Apify dataset response is not valid JSON.",
            ) from error
        if not isinstance(payload, list):
            raise ApifyAdapterError(
                "COMP_RESPONSE_INVALID",
                "Apify dataset response must be a list.",
            )
        return payload

    def _request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        if self._credentials is None:
            raise ApifyAdapterError(
                "COMP_AUTH_FAILED",
                "Apify API token is not configured.",
            )
        try:
            response = self._client.request(
                method,
                url,
                headers={
                    "Authorization": f"Bearer {self._credentials.api_token}",
                    "Content-Type": "application/json",
                },
                **kwargs,
            )
        except httpx.TimeoutException as error:
            raise ApifyAdapterError("COMP_TIMEOUT", "Apify request timed out.") from error
        except httpx.HTTPError as error:
            raise ApifyAdapterError("COMP_PROVIDER_ERROR", "Apify request failed.") from error
        ApifySoldListingsAdapter._raise_for_status(response)
        return response

    @staticmethod
    def _data(response: httpx.Response) -> dict[str, Any]:
        try:
            payload = response.json()
        except ValueError as error:
            raise ApifyAdapterError(
                "COMP_RESPONSE_INVALID", "Apify response is not valid JSON."
            ) from error
        if not isinstance(payload, dict) or not isinstance(payload.get("data"), dict):
            raise ApifyAdapterError(
                "COMP_RESPONSE_INVALID", "Apify response must include data object."
            )
        return payload["data"]


class ApifySoldListingsAsyncProvider:
    """Async-capable Apify sold provider companion behind a feature flag."""

    adapter_id = "apify-memo23-ebay-search-scraper-ppe-async-v1"
    actor_id = APIFY_MEMO23_ACTOR_ID

    def __init__(
        self,
        client: ApifyRunClient,
        *,
        run_store: ProviderRunStore | None = None,
        marketplace: str = "ebay.com",
        result_count: int = 20,
        max_request_retries: int = 5,
        max_total_charge_usd: float | None = None,
        poll_interval_seconds: float = 0.5,
        max_wait_seconds: float = 45.0,
    ) -> None:
        self._client = client
        self._run_store = run_store
        self._marketplace = marketplace
        self._result_count = result_count
        self._max_request_retries = max_request_retries
        self._max_total_charge_usd = (
            max_total_charge_usd
            if max_total_charge_usd is not None
            else round((result_count * 0.003) + 0.03, 2)
        )
        self._poll_interval_seconds = poll_interval_seconds
        self._max_wait_seconds = max_wait_seconds
        self._normalizer = ApifyMemo23SoldListingsAdapter(
            ApifyCredentials("normalizer-only"),
            marketplace=marketplace,
            result_count=result_count,
        )

    @classmethod
    def from_environment(
        cls,
        *,
        run_store: ProviderRunStore | None = None,
    ) -> "ApifySoldListingsAsyncProvider":
        return cls(
            ApifyRunClient(ApifyCredentials.from_environment()),
            run_store=run_store,
        )

    def retrieve(self, query: CompQuery) -> list[PriceEvidence]:
        run = self.start(query)
        deadline = time.monotonic() + self._max_wait_seconds
        current = run
        while current.status not in {"SUCCEEDED", "FAILED", "TIMED-OUT", "ABORTED"}:
            if time.monotonic() >= deadline:
                raise ApifyAdapterError("COMP_TIMEOUT", "Apify async run polling timed out.")
            time.sleep(self._poll_interval_seconds)
            current = self.get_run(run.run_id)
        return self.collect(current, query)

    def start(self, query: CompQuery) -> ProviderRun:
        input_json = self._input_json(query)
        run = self._client.start_run(
            actor_id=self.actor_id,
            input_json=input_json,
            provider_id=self.adapter_id,
            max_items=self._result_count,
            max_total_charge_usd=self._max_total_charge_usd,
        )
        self._save_run(run)
        return run

    def get_run(self, run_id: str) -> ProviderRun:
        run = self._client.get_run(
            run_id=run_id,
            provider_id=self.adapter_id,
            actor_id=self.actor_id,
        )
        self._save_run(run)
        return run

    def collect(self, run: ProviderRun, query: CompQuery) -> list[PriceEvidence]:
        current = self.get_run(run.run_id) if run.status not in {"SUCCEEDED"} else run
        if current.status != "SUCCEEDED":
            if current.status == "TIMED-OUT":
                raise ApifyAdapterError("COMP_TIMEOUT", "Apify async run timed out.")
            raise ApifyAdapterError(
                "COMP_PROVIDER_ERROR",
                f"Apify async run is not ready: {current.status}.",
            )
        if not current.default_dataset_id:
            raise ApifyAdapterError(
                "COMP_RESPONSE_INVALID",
                "Apify async run did not provide a dataset id.",
            )
        items = self._client.get_dataset_items(current.default_dataset_id)
        evidence = self._normalizer._normalize_items(items, query=query)
        if self._run_store is not None:
            self._run_store.save(
                ProviderRunRecord(
                    provider_id=self.adapter_id,
                    external_run_id=current.run_id,
                    status="SUCCEEDED",
                    result_json={
                        "default_dataset_id": current.default_dataset_id,
                        "raw_count": len(items),
                        "normalized_count": len(evidence),
                    },
                )
            )
        return evidence

    def _input_json(self, query: CompQuery) -> dict[str, Any]:
        keyword = ApifySoldListingsAdapter._keyword(query)
        return {
            "searchQuery": keyword,
            "marketplace": self._marketplace,
            "mode": "sold",
            "detailedItems": False,
            "maxItems": self._result_count,
            "minPrice": 0,
            "maxRequestRetries": self._max_request_retries,
            "proxy": {
                "useApifyProxy": True,
                "apifyProxyGroups": ["RESIDENTIAL"],
                "apifyProxyCountry": "US",
            },
        }

    def _save_run(self, run: ProviderRun) -> None:
        if self._run_store is None:
            return
        self._run_store.save(
            ProviderRunRecord(
                provider_id=self.adapter_id,
                external_run_id=run.run_id,
                status=run.status,
                request_json=run.request_json,
                result_json={
                    "actor_id": run.actor_id,
                    "default_dataset_id": run.default_dataset_id,
                },
            )
        )


class ApifySoldListingsAdapter(CompProviderPort):
    """Legacy Caffein Community Actor adapter for disclosed eBay sold listings."""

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
        rejected_count: int | None = None
        rejection_sample: list[dict[str, object]] | None = None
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
            if self._debug_log is not None:
                self._debug_log.record_payload(
                    "apify_sold_response_payload",
                    provider=self.adapter_id,
                    evidence_kind="sold_transaction",
                    keyword=keyword,
                    http_status=response.status_code,
                    raw_count=raw_count,
                    payload=items,
                )
            evidence = self._normalize_items(items, query=query)
            normalized_count = len(evidence)
            rejection_sample = getattr(self, "_last_rejection_sample", [])
            rejected_count = getattr(self, "_last_rejected_count", 0)
            self.last_raw_count = raw_count
            self.last_normalized_count = normalized_count
            self.last_rejected_count = rejected_count
            self.last_rejection_reasons = _rejection_reasons(rejection_sample)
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
                    rejected_count=rejected_count,
                    rejection_sample=rejection_sample,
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
        rejections: list[dict[str, object]] = []
        rejected_count = 0
        for item in items[: self._result_count]:
            normalized = self._normalize_item(
                item,
                query=query,
                retrieved_at=retrieved_at,
                rejections=rejections,
            )
            if normalized is not None:
                evidence.append(normalized)
            elif rejections:
                rejected_count = max(rejected_count, len(rejections))
        self._last_rejection_sample = rejections[:5]
        self._last_rejected_count = rejected_count
        return evidence

    def _normalize_item(
        self,
        item: object,
        *,
        query: CompQuery,
        retrieved_at: str,
        rejections: list[dict[str, object]] | None = None,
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
        relevance = sold_listing_relevance(
            query.candidate.display_name,
            title,
            identity_anchors=query.candidate.identity_anchors,
            identity_aliases=query.candidate.identity_aliases,
        )
        if not relevance.accepted:
            if rejections is not None:
                _record_rejection(
                    rejections,
                    title=title,
                    item_id=item_id,
                    relevance=relevance,
                )
            return None

        return PriceEvidence(
            evidence_kind="sold_transaction",
            price_basis="sold_item_price",
            amount=Money(amount=f"{amount:.2f}", currency="USD"),
            source="apify_community_actor",
            provider_item_ref=item_id[:256],
            retrieved_at=retrieved_at,
            identity_match=relevance.identity_match,
            provider_operation="run-sync-get-dataset-items",
            provider_endpoint=(
                f"/v2/actors/{APIFY_ACTOR_ID}/run-sync-get-dataset-items"
            ),
            marketplace=self._ebay_site,
            sold_at=sold_at,
            source_title=title[:512],
        )


class ApifyAutomationLabSoldListingsAdapter(CompProviderPort):
    """Automation Lab eBay sold listings adapter under evaluation."""

    adapter_id = "apify-automation-lab-ebay-sold-scraper-v1"

    def __init__(
        self,
        credentials: ApifyCredentials | None,
        *,
        client: httpx.Client | None = None,
        run_url: str = APIFY_AUTOMATION_LAB_RUN_URL,
        result_count: int = 20,
        max_search_pages: int = 1,
        sort: str = "newly_listed",
        listing_type: str = "all",
        condition: list[str] | None = None,
        timeout_seconds: float = 45.0,
        max_response_bytes: int = 1_000_000,
        max_total_charge_usd: float | None = None,
        debug_log: CompDebugLog | None = None,
    ) -> None:
        if not 3 <= result_count <= 100:
            raise ValueError("result_count must be between 3 and 100")
        if not 1 <= max_search_pages <= 20:
            raise ValueError("max_search_pages must be between 1 and 20")
        self._credentials = credentials
        self._client = client or httpx.Client(
            timeout=timeout_seconds,
            follow_redirects=False,
            trust_env=False,
        )
        self._run_url = run_url
        self._result_count = result_count
        self._max_search_pages = max_search_pages
        self._sort = sort
        self._listing_type = listing_type
        self._condition = condition or []
        self._timeout_seconds = timeout_seconds
        self._max_response_bytes = max_response_bytes
        self._max_total_charge_usd = (
            max_total_charge_usd
            if max_total_charge_usd is not None
            else round((result_count * 0.00345) + 0.01, 2)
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
        keyword = ApifySoldListingsAdapter._keyword(query)
        started = comp_stage_started()
        status = "error"
        raw_count: int | None = None
        normalized_count: int | None = None
        rejected_count: int | None = None
        rejection_sample: list[dict[str, object]] | None = None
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
                    "searchQueries": [keyword],
                    "maxListingsPerSearch": self._result_count,
                    "maxSearchPages": self._max_search_pages,
                    "sort": self._sort,
                    "condition": self._condition,
                    "listingType": self._listing_type,
                    "minPrice": 0,
                    "maxRequestRetries": 5,
                },
                headers={
                    "Authorization": f"Bearer {self._credentials.api_token}",
                    "Content-Type": "application/json",
                },
            )
        except httpx.TimeoutException as error:
            error_code = "COMP_TIMEOUT"
            raise ApifyAdapterError(
                "COMP_TIMEOUT", "Apify Automation Lab sold scraper timed out."
            ) from error
        except httpx.HTTPError as error:
            error_code = "COMP_PROVIDER_ERROR"
            raise ApifyAdapterError(
                "COMP_PROVIDER_ERROR",
                "Apify Automation Lab sold scraper request failed.",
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
                    result_count=self._result_count,
                    max_search_pages=self._max_search_pages,
                )

        try:
            ApifySoldListingsAdapter._raise_for_status(response)
            if len(response.content) > self._max_response_bytes:
                raise ApifyAdapterError(
                    "COMP_RESPONSE_INVALID",
                    "Apify Automation Lab response exceeded the size limit.",
                )
            items = ApifySoldListingsAdapter._items(response)
            raw_count = len(items)
            if self._debug_log is not None:
                self._debug_log.record_payload(
                    "apify_automation_lab_sold_response_payload",
                    provider=self.adapter_id,
                    evidence_kind="sold_transaction",
                    keyword=keyword,
                    http_status=response.status_code,
                    raw_count=raw_count,
                    payload=items,
                )
            evidence = self._normalize_items(items, query=query)
            normalized_count = len(evidence)
            rejection_sample = getattr(self, "_last_rejection_sample", [])
            rejected_count = getattr(self, "_last_rejected_count", 0)
            self.last_raw_count = raw_count
            self.last_normalized_count = normalized_count
            self.last_rejected_count = rejected_count
            self.last_rejection_reasons = _rejection_reasons(rejection_sample)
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
                    result_count=self._result_count,
                    max_search_pages=self._max_search_pages,
                    raw_count=raw_count,
                    normalized_count=normalized_count,
                    rejected_count=rejected_count,
                    rejection_sample=rejection_sample,
                )

    def _normalize_items(
        self, items: list[Any], *, query: CompQuery
    ) -> list[PriceEvidence]:
        retrieved_at = datetime.now(UTC).isoformat()
        evidence: list[PriceEvidence] = []
        rejections: list[dict[str, object]] = []
        rejected_count = 0
        for item in items[: self._result_count]:
            normalized = self._normalize_item(
                item,
                query=query,
                retrieved_at=retrieved_at,
                rejections=rejections,
            )
            if normalized is not None:
                evidence.append(normalized)
            elif rejections:
                rejected_count = max(rejected_count, len(rejections))
        self._last_rejection_sample = rejections[:5]
        self._last_rejected_count = rejected_count
        return evidence

    def _normalize_item(
        self,
        item: object,
        *,
        query: CompQuery,
        retrieved_at: str,
        rejections: list[dict[str, object]] | None = None,
    ) -> PriceEvidence | None:
        if not isinstance(item, dict):
            return None
        item_id = item.get("itemId")
        title = item.get("title")
        sold_at = _automation_lab_sold_at(item.get("soldDate"))
        if (
            not isinstance(item_id, str)
            or not item_id
            or not isinstance(title, str)
            or not title
            or sold_at is None
            or not _automation_lab_usd(item)
        ):
            return None
        try:
            amount = Decimal(str(item["soldPrice"]))
        except (InvalidOperation, KeyError, TypeError, ValueError):
            return None
        if amount <= 0:
            return None
        relevance = sold_listing_relevance(
            query.candidate.display_name,
            title,
            identity_anchors=query.candidate.identity_anchors,
            identity_aliases=query.candidate.identity_aliases,
        )
        if not relevance.accepted:
            if rejections is not None:
                _record_rejection(
                    rejections,
                    title=title,
                    item_id=item_id,
                    relevance=relevance,
                )
            return None

        return PriceEvidence(
            evidence_kind="sold_transaction",
            price_basis="sold_item_price",
            amount=Money(amount=f"{amount:.2f}", currency="USD"),
            source="apify_automation_lab_actor",
            provider_item_ref=item_id[:256],
            retrieved_at=retrieved_at,
            identity_match=relevance.identity_match,
            provider_operation="run-sync-get-dataset-items",
            provider_endpoint=(
                f"/v2/actors/{APIFY_AUTOMATION_LAB_ACTOR_ID}/run-sync-get-dataset-items"
            ),
            marketplace="ebay.com",
            sold_at=sold_at,
            source_title=title[:512],
        )


class ShadowCompareSoldProvider(CompProviderPort):
    """Return primary evidence while logging legacy shadow-provider results."""

    def __init__(
        self,
        primary: CompProviderPort,
        shadow: CompProviderPort,
        *,
        debug_log: CompDebugLog | None = None,
    ) -> None:
        self.primary = primary
        self.shadow = shadow
        self.adapter_id = f"{primary.adapter_id}+shadow-{shadow.adapter_id}"
        self._debug_log = debug_log

    def retrieve(self, query: CompQuery) -> list[PriceEvidence]:
        primary_evidence = self.primary.retrieve(query)
        started = comp_stage_started()
        status = "error"
        error_code: str | None = None
        shadow_normalized_count: int | None = None
        try:
            shadow_evidence = self.shadow.retrieve(query)
            shadow_normalized_count = len(shadow_evidence)
            status = "success"
        except Exception as error:
            error_code = getattr(error, "code", "COMP_PROVIDER_ERROR")
        finally:
            if self._debug_log is not None:
                self._debug_log.record(
                    "sold_provider_shadow_compare",
                    provider=self.primary.adapter_id,
                    shadow_provider=self.shadow.adapter_id,
                    evidence_kind="sold_transaction",
                    status=status,
                    error_code=error_code,
                    primary_normalized_count=len(primary_evidence),
                    shadow_normalized_count=shadow_normalized_count,
                    elapsed_ms=comp_elapsed_ms(started),
                )
        return primary_evidence


def _automation_lab_sold_at(value: object) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip()
    for fmt in ("%b %d, %Y", "%B %d, %Y"):
        try:
            parsed = datetime.strptime(raw, fmt).replace(tzinfo=UTC)
            return parsed.isoformat().replace("+00:00", "Z")
        except ValueError:
            continue
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _automation_lab_usd(item: dict[str, Any]) -> bool:
    price_string = item.get("soldPriceString")
    if isinstance(price_string, str):
        non_usd = re.search(r"\b(?:EUR|GBP|CAD|AUD)\b", price_string)
        return "$" in price_string and non_usd is None
        return isinstance(item.get("soldPrice"), int | float)


class ApifyMemo23SoldListingsAdapter(CompProviderPort):
    """Memo23 eBay search scraper adapter optimized for faster sold comps."""

    adapter_id = "apify-memo23-ebay-search-scraper-ppe-v1"

    def __init__(
        self,
        credentials: ApifyCredentials | None,
        *,
        client: httpx.Client | None = None,
        run_url: str = APIFY_MEMO23_RUN_URL,
        marketplace: str = "ebay.com",
        result_count: int = 20,
        max_request_retries: int = 5,
        timeout_seconds: float = 45.0,
        max_response_bytes: int = 1_000_000,
        max_total_charge_usd: float | None = None,
        debug_log: CompDebugLog | None = None,
    ) -> None:
        if not 3 <= result_count <= 100:
            raise ValueError("result_count must be between 3 and 100")
        if not 0 <= max_request_retries <= 100:
            raise ValueError("max_request_retries must be between 0 and 100")
        self._credentials = credentials
        self._client = client or httpx.Client(
            timeout=timeout_seconds,
            follow_redirects=False,
            trust_env=False,
        )
        self._run_url = run_url
        self._marketplace = marketplace
        self._result_count = result_count
        self._max_request_retries = max_request_retries
        self._timeout_seconds = timeout_seconds
        self._max_response_bytes = max_response_bytes
        self._max_total_charge_usd = (
            max_total_charge_usd
            if max_total_charge_usd is not None
            else round((result_count * 0.003) + 0.03, 2)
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
        keyword = ApifySoldListingsAdapter._keyword(query)
        started = comp_stage_started()
        status = "error"
        raw_count: int | None = None
        normalized_count: int | None = None
        skipped_count: int | None = None
        rejected_count: int | None = None
        rejection_sample: list[dict[str, object]] | None = None
        first_titles: list[str] | None = None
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
                    "searchQuery": keyword,
                    "marketplace": self._marketplace,
                    "mode": "sold",
                    "detailedItems": False,
                    "maxItems": self._result_count,
                    "minPrice": 0,
                    "maxRequestRetries": self._max_request_retries,
                    "proxy": {
                        "useApifyProxy": True,
                        "apifyProxyGroups": ["RESIDENTIAL"],
                        "apifyProxyCountry": "US",
                    },
                },
                headers={
                    "Authorization": f"Bearer {self._credentials.api_token}",
                    "Content-Type": "application/json",
                },
            )
        except httpx.TimeoutException as error:
            error_code = "COMP_TIMEOUT"
            raise ApifyAdapterError(
                "COMP_TIMEOUT", "Apify memo23 sold scraper timed out."
            ) from error
        except httpx.HTTPError as error:
            error_code = "COMP_PROVIDER_ERROR"
            raise ApifyAdapterError(
                "COMP_PROVIDER_ERROR", "Apify memo23 sold scraper request failed."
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
                    result_count=self._result_count,
                    marketplace=self._marketplace,
                )

        try:
            ApifySoldListingsAdapter._raise_for_status(response)
            if len(response.content) > self._max_response_bytes:
                raise ApifyAdapterError(
                    "COMP_RESPONSE_INVALID",
                    "Apify memo23 response exceeded the size limit.",
                )
            items = ApifySoldListingsAdapter._items(response)
            raw_count = len(items)
            first_titles = _first_titles(items)
            if self._debug_log is not None:
                self._debug_log.record_payload(
                    "apify_memo23_sold_response_payload",
                    provider=self.adapter_id,
                    evidence_kind="sold_transaction",
                    keyword=keyword,
                    http_status=response.status_code,
                    raw_count=raw_count,
                    first_titles=first_titles,
                    payload=items,
                )
            evidence = self._normalize_items(items, query=query)
            normalized_count = len(evidence)
            rejection_sample = getattr(self, "_last_rejection_sample", [])
            rejected_count = getattr(self, "_last_rejected_count", 0)
            self.last_raw_count = raw_count
            self.last_normalized_count = normalized_count
            self.last_rejected_count = rejected_count
            self.last_rejection_reasons = _rejection_reasons(rejection_sample)
            skipped_count = raw_count - normalized_count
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
                    result_count=self._result_count,
                    marketplace=self._marketplace,
                    raw_count=raw_count,
                    normalized_count=normalized_count,
                    skipped_count=skipped_count,
                    rejected_count=rejected_count,
                    rejection_sample=rejection_sample,
                    first_titles=first_titles,
                )

    def _normalize_items(
        self, items: list[Any], *, query: CompQuery
    ) -> list[PriceEvidence]:
        retrieved_at = datetime.now(UTC).isoformat()
        evidence: list[PriceEvidence] = []
        rejections: list[dict[str, object]] = []
        rejected_count = 0
        for item in items:
            if len(evidence) >= self._result_count:
                break
            normalized = self._normalize_item(
                item,
                query=query,
                retrieved_at=retrieved_at,
                rejections=rejections,
            )
            if normalized is not None:
                evidence.append(normalized)
            elif rejections:
                rejected_count = max(rejected_count, len(rejections))
        self._last_rejection_sample = rejections[:5]
        self._last_rejected_count = rejected_count
        return evidence

    def _normalize_item(
        self,
        item: object,
        *,
        query: CompQuery,
        retrieved_at: str,
        rejections: list[dict[str, object]] | None = None,
    ) -> PriceEvidence | None:
        if not isinstance(item, dict):
            return None
        item_id = _memo23_string(item, "itemId", "id", "listingId")
        title = _memo23_string(item, "title", "name")
        sold_at = _memo23_sold_at(
            _memo23_string(item, "soldDate", "endedAt", "endDate")
        )
        amount = _memo23_amount(item)
        currency = _memo23_string(item, "currency")
        sold_flag = item.get("sold")
        if sold_flag is False:
            return None
        if (
            item_id is None
            or title is None
            or sold_at is None
            or amount is None
            or currency != "USD"
        ):
            return None
        if amount <= 0:
            return None
        relevance = sold_listing_relevance(
            query.candidate.display_name,
            title,
            identity_anchors=query.candidate.identity_anchors,
            identity_aliases=query.candidate.identity_aliases,
        )
        if not relevance.accepted:
            if rejections is not None:
                _record_rejection(
                    rejections,
                    title=title,
                    item_id=item_id,
                    relevance=relevance,
                )
            return None

        return PriceEvidence(
            evidence_kind="sold_transaction",
            price_basis="sold_item_price",
            amount=Money(amount=f"{amount:.2f}", currency="USD"),
            source="apify_memo23_actor",
            provider_item_ref=item_id[:256],
            retrieved_at=retrieved_at,
            identity_match=relevance.identity_match,
            provider_operation="run-sync-get-dataset-items",
            provider_endpoint=(
                f"/v2/actors/{APIFY_MEMO23_ACTOR_ID}/run-sync-get-dataset-items"
            ),
            marketplace=self._marketplace,
            sold_at=sold_at,
            source_title=title[:512],
            image_url=_safe_listing_image_url(item),
        )


def _first_titles(items: list[Any]) -> list[str]:
    titles: list[str] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        title = _memo23_string(item, "title", "name")
        if title:
            titles.append(title[:160])
        if len(titles) >= 5:
            break
    return titles


def _rejection_reasons(
    rejection_sample: list[dict[str, object]] | None,
) -> list[str]:
    reasons: list[str] = []
    for item in rejection_sample or []:
        raw_reasons = item.get("reasons")
        if not isinstance(raw_reasons, list):
            continue
        for reason in raw_reasons:
            if isinstance(reason, str) and reason not in reasons:
                reasons.append(reason[:96])
    return reasons[:8]


def _memo23_string(item: dict[str, Any], *keys: str) -> str | None:
    for key in keys:
        value = item.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _safe_listing_image_url(item: dict[str, Any]) -> str | None:
    for key in ("image", "imageUrl", "thumbnail", "thumbnailUrl", "pictureUrl"):
        value = item.get(key)
        if not isinstance(value, str):
            continue
        url = value.strip()
        if url.startswith(("https://", "http://")):
            return url[:2048]
    return None


def _memo23_amount(item: dict[str, Any]) -> Decimal | None:
    for key in ("priceValue", "priceAmount", "soldPrice", "price"):
        value = item.get(key)
        if value is None:
            continue
        if isinstance(value, str):
            value = re.sub(r"[^0-9.]", "", value)
        try:
            return Decimal(str(value))
        except (InvalidOperation, TypeError, ValueError):
            continue
    return None


def _memo23_sold_at(value: str | None) -> str | None:
    if value is None:
        return None
    raw = re.sub(r"^\s*sold\s+", "", value, flags=re.IGNORECASE).strip()
    raw = _WHITESPACE.sub(" ", raw)
    for fmt in ("%b %d, %Y", "%B %d, %Y", "%d %b %Y", "%d %B %Y"):
        try:
            parsed = datetime.strptime(raw, fmt).replace(tzinfo=UTC)
            return parsed.isoformat().replace("+00:00", "Z")
        except ValueError:
            continue
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC).isoformat().replace("+00:00", "Z")
