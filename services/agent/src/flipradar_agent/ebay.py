from __future__ import annotations

import base64
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from time import monotonic

import httpx

from flipradar_contracts import Money, PriceEvidence

from .comp import CompProviderPort, CompQuery


OAUTH_SCOPE = "https://api.ebay.com/oauth/api_scope"
PRODUCTION_TOKEN_URL = "https://api.ebay.com/identity/v1/oauth2/token"
PRODUCTION_SEARCH_URL = (
    "https://api.ebay.com/buy/browse/v1/item_summary/search_by_image"
)


@dataclass(frozen=True)
class EbayCredentials:
    client_id: str
    client_secret: str

    @classmethod
    def from_environment(cls) -> EbayCredentials | None:
        client_id = os.getenv("EBAY_CLIENT_ID")
        client_secret = os.getenv("EBAY_CLIENT_SECRET")
        if not client_id or not client_secret:
            return None
        return cls(client_id=client_id, client_secret=client_secret)


@dataclass(frozen=True)
class _Token:
    value: str
    expires_at: float


class EbayAdapterError(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class EbayBrowseImageAdapter(CompProviderPort):
    adapter_id = "ebay-browse-search-by-image-v1"

    def __init__(
        self,
        credentials: EbayCredentials | None,
        *,
        client: httpx.Client | None = None,
        marketplace_id: str = "EBAY_US",
        token_url: str = PRODUCTION_TOKEN_URL,
        search_url: str = PRODUCTION_SEARCH_URL,
        timeout_seconds: float = 3.5,
    ) -> None:
        self._credentials = credentials
        self._client = client or httpx.Client(
            timeout=timeout_seconds,
            follow_redirects=False,
            trust_env=False,
        )
        self._marketplace_id = marketplace_id
        self._token_url = token_url
        self._search_url = search_url
        self._token: _Token | None = None

    def retrieve(self, query: CompQuery) -> list[PriceEvidence]:
        token = self._get_token()
        response = self._search(query.frame, token.value)
        if response.status_code == 401:
            self._token = None
            response = self._search(query.frame, self._get_token().value)
        self._raise_for_status(response, provider="Browse")
        return self._normalize(response)

    def _get_token(self) -> _Token:
        if self._token and self._token.expires_at > monotonic():
            return self._token
        if self._credentials is None:
            raise EbayAdapterError(
                "EBAY_AUTH_FAILED",
                "eBay credentials are not configured; live provider is unavailable.",
            )
        try:
            response = self._client.post(
                self._token_url,
                data={
                    "grant_type": "client_credentials",
                    "scope": OAUTH_SCOPE,
                },
                auth=httpx.BasicAuth(
                    self._credentials.client_id,
                    self._credentials.client_secret,
                ),
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
        except httpx.TimeoutException as error:
            raise EbayAdapterError("COMP_TIMEOUT", "eBay OAuth timed out.") from error
        except httpx.HTTPError as error:
            raise EbayAdapterError(
                "COMP_PROVIDER_ERROR", "eBay OAuth request failed."
            ) from error
        self._raise_for_status(response, provider="OAuth")
        try:
            payload = response.json()
            token_value = payload["access_token"]
            expires_in = int(payload["expires_in"])
        except (ValueError, KeyError, TypeError) as error:
            raise EbayAdapterError(
                "COMP_RESPONSE_INVALID", "eBay OAuth response is malformed."
            ) from error
        if not isinstance(token_value, str) or not token_value or expires_in <= 0:
            raise EbayAdapterError(
                "COMP_RESPONSE_INVALID", "eBay OAuth response is malformed."
            )
        self._token = _Token(
            value=token_value,
            expires_at=monotonic() + max(1, expires_in - 60),
        )
        return self._token

    def _search(self, frame: bytes, token: str) -> httpx.Response:
        try:
            return self._client.post(
                self._search_url,
                json={"image": base64.b64encode(frame).decode("ascii")},
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                    "X-EBAY-C-MARKETPLACE-ID": self._marketplace_id,
                },
            )
        except httpx.TimeoutException as error:
            raise EbayAdapterError("COMP_TIMEOUT", "eBay Browse timed out.") from error
        except httpx.HTTPError as error:
            raise EbayAdapterError(
                "COMP_PROVIDER_ERROR", "eBay Browse request failed."
            ) from error

    @staticmethod
    def _raise_for_status(response: httpx.Response, *, provider: str) -> None:
        if response.status_code in {401, 403}:
            raise EbayAdapterError(
                "EBAY_AUTH_FAILED", f"eBay {provider} authentication failed."
            )
        if response.status_code == 429:
            raise EbayAdapterError(
                "COMP_RATE_LIMITED", f"eBay {provider} rate limit was reached."
            )
        if response.status_code >= 400:
            raise EbayAdapterError(
                "COMP_PROVIDER_ERROR", f"eBay {provider} returned an error."
            )

    def _normalize(self, response: httpx.Response) -> list[PriceEvidence]:
        try:
            payload = response.json()
            items = payload.get("itemSummaries", [])
        except (ValueError, TypeError) as error:
            raise EbayAdapterError(
                "COMP_RESPONSE_INVALID", "eBay Browse response is malformed."
            ) from error
        if not isinstance(items, list):
            raise EbayAdapterError(
                "COMP_RESPONSE_INVALID", "eBay Browse response is malformed."
            )

        retrieved_at = datetime.now(UTC).isoformat()
        evidence: list[PriceEvidence] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            price_basis = "current_bid" if "currentBidPrice" in item else "active_asking"
            raw_price = item.get("currentBidPrice") or item.get("price")
            item_id = item.get("itemId")
            if not isinstance(raw_price, dict) or not isinstance(item_id, str):
                continue
            if raw_price.get("currency") != "USD":
                continue
            try:
                amount = Decimal(str(raw_price["value"]))
            except (InvalidOperation, KeyError, TypeError):
                continue
            if amount <= 0:
                continue
            evidence.append(
                PriceEvidence(
                    evidence_kind="active_listing_proxy",
                    price_basis=price_basis,
                    amount=Money(amount=f"{amount:.2f}", currency="USD"),
                    source="ebay_browse_api",
                    provider_item_ref=item_id,
                    retrieved_at=retrieved_at,
                    identity_match=1.0,
                    provider_operation="search_by_image",
                    provider_endpoint="/buy/browse/v1/item_summary/search_by_image",
                    marketplace=self._marketplace_id,
                )
            )
        return evidence
