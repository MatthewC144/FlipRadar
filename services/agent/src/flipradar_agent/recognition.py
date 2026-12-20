from __future__ import annotations

import asyncio
import hashlib
import inspect
import json
import os
import re
import secrets
import time
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Literal, Protocol
from urllib.parse import urlparse

from flipradar_contracts import Candidate

from .fandom_verifier import (
    HotWheelsFandomVerifier,
    preserve_cluster_modifiers,
)


RecognitionDisposition = Literal["confirmed", "uncertain", "unsupported"]
RecognitionMode = Literal["demo", "live"]
MAX_LIVE_FRAME_BYTES = 5 * 1024 * 1024
MAX_PROVIDER_RESULTS = 10
MAX_TITLE_CHARS = 160
CONFIRMATION_THRESHOLD = 0.60
DEFAULT_STAGING_TTL_SECONDS = 60
_CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f-\x9f]")
_TOKEN = re.compile(r"[^\W_]+", re.UNICODE)
_GENERIC_RESULT_TOKENS = {
    "amazon",
    "at",
    "auction",
    "auctions",
    "boxed",
    "buy",
    "carded",
    "car",
    "cars",
    "collection",
    "contemporary",
    "diecast",
    "ebay",
    "for",
    "hot",
    "manufacture",
    "manufacturing",
    "model",
    "new",
    "official",
    "sale",
    "scale",
    "shop",
    "sold",
    "toy",
    "trucks",
    "updated",
    "vehicle",
    "vehicles",
    "vans",
    "wheels",
}
_PRODUCT_SIGNAL_TOKENS = {
    "card",
    "carded",
    "collector",
    "collectible",
    "die",
    "diecast",
    "ebay",
    "hot",
    "hw",
    "mattel",
    "model",
    "premium",
    "scale",
    "super",
    "th",
    "treasure",
    "wheels",
}
_LOW_VALUE_RESULT_TOKENS = {
    "animal",
    "auction",
    "auctions",
    "breed",
    "complete",
    "dog",
    "faq",
    "faqs",
    "hd",
    "ideas",
    "image",
    "images",
    "info",
    "information",
    "ofertas",
    "peakpx",
    "photo",
    "photos",
    "wallpaper",
    "wallpapers",
}
_LOW_VALUE_TITLE_PHRASES = (
    "auction item",
    "breed information",
    "car lot",
    "cars auction",
    "cars for sale",
    "cars, trucks & vans",
    "cars trucks vans",
    "collection updated",
    "contemporary manufacture",
    "contemporary fabricación",
    "contemporáneos de fabricación",
    "diecast trucks",
    "diecast vehicles",
    "dog breed",
    "hd wallpaper",
    "images videos faqs",
    "las mejores ofertas",
    "live auction",
    "mejores ofertas",
    "ofertas en",
    "shop with afterpay",
    "sold at auction",
    "toy vehicles for sale",
    "trucks for sale",
    "vehicles for sale",
)
_SOCIAL_OR_VIDEO_DOMAINS = (
    "facebook.com",
    "instagram.com",
    "pinterest.",
    "reddit.com",
    "tiktok.com",
    "whatnot.com",
    "youtu.be",
    "youtube.com",
)
_SOCIAL_OR_VIDEO_TITLE_PHRASES = (
    "| tiktok",
    "| youtube",
    ": r/",
    "whatnot: shop, sell, connect",
)
_TITLE_SUFFIX_NOISE = (
    re.compile(r"\s*(?:[|·]\s*)?(?:tiktok|youtube|instagram|reddit)\s*$", re.I),
    re.compile(r"\s*(?:[|·]\s*)?ebay(?:\s+[a-z]+)?\s*$", re.I),
    re.compile(r"\s*(?:[-–—|·]\s*)?free\s+shipping!?\s*$", re.I),
    re.compile(r"\s*(?:[-–—|·]\s*)?for\s+sale\s*$", re.I),
    re.compile(r"\s*for sale online\s*$", re.I),
    re.compile(r"\s*:\s*(?:toys\s*&\s*games|toys\s+games|hobbies)\s*$", re.I),
    re.compile(r"\s*·\s*whatnot: shop, sell, connect\s*$", re.I),
    re.compile(r"\s+collection\s+updated\s+\d{1,2}/\d{1,2}/\d{2,4}\s*$", re.I),
)
_TITLE_CATEGORY_NOISE = (
    re.compile(
        r"\s+(?:ford|chevrolet|chevy|dodge|datsun|nissan|toyota|honda)?\s*"
        r"contemporary\s+manufacture\s+diecast\s+"
        r"(?:cars|trucks|vehicles)(?:\s*,?\s*(?:trucks|vans|vehicles))*\s*$",
        re.I,
    ),
    re.compile(
        r"\s+diecast\s+(?:cars|trucks|vehicles)(?:\s*,?\s*(?:trucks|vans|vehicles))*\s*$",
        re.I,
    ),
)
_TITLE_PREFIX_NOISE = re.compile(
    r"^\s*(?:(?:amazon(?:\.[a-z.]+)?|ebay|mercari|walmart|target|etsy)\s*"
    r"[:：|\-–—]\s*|"
    r"(?:unboxing|opening|reviewing?|recent addition to)\s+)",
    re.I,
)
_TITLE_TRAILING_NOISE = re.compile(
    r"\s+(?:model|video|shorts?)\s*$",
    re.I,
)
_HOT_WHEELS_BRAND = re.compile(r"\bhot\s+wheels\b", re.IGNORECASE)
_HOT_WHEELS_SERIES_ONLY = re.compile(
    r"\bhot\s+wheels\b"
    r"(?=.*\b(?:car\s+culture|premium|japan\s+historics|ronin\s+run|"
    r"fast\s+and\s+furious|boulevard|pop\s+culture|team\s+transport)\b)"
    r"(?!.*\b(?:mazda|honda|nissan|toyota|datsun|porsche|bmw|audi|"
    r"ford|chevy|chevrolet|dodge|plymouth|ferrari|lamborghini|"
    r"mitsubishi|subaru|volkswagen|volvo|cadillac|corvette|mustang|"
    r"rx[-\s]?7|cosmo|civic|skyline|lancer|evolution|barracuda|"
    r"silvia|nsx|alpine|tesla|roadster|supra|charger|coronet|"
    r"superbee)\b)",
    re.IGNORECASE,
)
_HOT_WHEELS_CASTING_SIGNAL = re.compile(
    r"\b(?:"
    r"mazda|honda|nissan|toyota|datsun|porsche|bmw|audi|ford|chevy|"
    r"chevrolet|dodge|plymouth|ferrari|lamborghini|mitsubishi|subaru|"
    r"volkswagen|volvo|cadillac|corvette|mustang|rx[-\s]?7|cosmo|"
    r"civic|skyline|lancer|evolution|barracuda|silvia|nsx|alpine|"
    r"tesla|roadster|supra|charger|coronet|superbee"
    r")\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class RecognitionResult:
    candidates: tuple[Candidate, ...]
    disposition: RecognitionDisposition
    recognition_mode: RecognitionMode
    adapter_id: str
    artifact_id: str | None
    artifact_sha256: str | None

    @property
    def confirmed(self) -> bool:
        return self.disposition == "confirmed"


@dataclass(frozen=True)
class TitleHit:
    title: str
    thumbnail_url: str | None = None
    source_domain: str | None = None


class RecognitionPort(Protocol):
    """Provider-neutral boundary for recognition implementations."""

    adapter_id: str
    recognition_mode: RecognitionMode

    def recognize(self, frame: bytes) -> RecognitionResult:
        """Return a deterministic result without mutating or retaining frame bytes."""
        ...


class LensSearchClient(Protocol):
    """Narrow PicImageSearch seam used by the live adapter and offline fakes."""

    def search(self, *, file: bytes) -> Any:
        ...


class FrameStagingPort(Protocol):
    """Single-scan image URL bridge for URL-only managed Lens providers."""

    def publish(self, frame: bytes, *, content_type: str) -> str:
        """Return an unguessable, short-lived URL for provider fetch."""
        ...

    def cleanup(self, url: str) -> None:
        """Delete or invalidate a previously staged URL."""
        ...


class RecognitionProviderError(RuntimeError):
    def __init__(self, code: Literal["RECOGNITION_TIMEOUT", "RECOGNITION_ERROR"]):
        super().__init__(code)
        self.code = code


class SerpApiDebugLog:
    """Local-only NDJSON debug log for one-off live recognition diagnosis."""

    def __init__(self, directory: Path) -> None:
        self._directory = directory
        self._directory.mkdir(parents=True, exist_ok=True)

    @classmethod
    def from_environment(cls) -> "SerpApiDebugLog | None":
        raw = os.getenv("FLIPRADAR_DEBUG_CAPTURE_DIR", "").strip()
        if not raw:
            return None
        return cls(Path(raw).expanduser())

    def new_attempt_id(self) -> str:
        return f"{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(4)}"

    def record(self, attempt_id: str, event: str, **fields: object) -> None:
        safe_fields = {
            key: value
            for key, value in fields.items()
            if "api_key" not in key.lower()
            and "token" not in key.lower()
            and not key.lower().endswith("_url")
        }
        payload = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "attempt_id": attempt_id,
            "event": event,
            **safe_fields,
        }
        path = self._directory / f"{attempt_id}.ndjson"
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, sort_keys=True) + "\n")

    def record_timing_summary(self, **fields: object) -> None:
        safe_fields = {
            key: value
            for key, value in fields.items()
            if "api_key" not in key.lower()
            and "token" not in key.lower()
            and not key.lower().endswith("_url")
        }
        payload = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            **safe_fields,
        }
        path = self._directory / "stage-timings.ndjson"
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, sort_keys=True) + "\n")

    def record_provider_payload(
        self,
        attempt_id: str,
        event: str,
        *,
        payload: object,
        **fields: object,
    ) -> None:
        if not _debug_provider_payloads_enabled():
            return
        safe_fields = {
            key: value
            for key, value in fields.items()
            if "api_key" not in key.lower()
            and "token" not in key.lower()
            and not key.lower().endswith("_url")
        }
        record = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "attempt_id": attempt_id,
            "event": event,
            **safe_fields,
            "payload": _redact_provider_payload(payload),
        }
        path = self._directory / "provider-payloads.ndjson"
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, sort_keys=True) + "\n")

    def save_frame(
        self,
        attempt_id: str,
        frame: bytes,
        *,
        content_type: str,
    ) -> str:
        suffix = ".webp" if content_type == "image/webp" else ".jpg"
        path = self._directory / f"{attempt_id}-frame{suffix}"
        path.write_bytes(frame)
        self.record(
            attempt_id,
            "frame_saved",
            path=str(path),
            size_bytes=len(frame),
            content_type=content_type,
            sha256=hashlib.sha256(frame).hexdigest(),
        )
        return str(path)


def _debug_provider_payloads_enabled() -> bool:
    return os.getenv("FLIPRADAR_DEBUG_PROVIDER_PAYLOADS", "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _redact_provider_payload(value: object) -> object:
    if isinstance(value, dict):
        redacted: dict[str, object] = {}
        for key, item in value.items():
            lowered = str(key).lower()
            if "api_key" in lowered or "token" in lowered:
                redacted[str(key)] = "{redacted}"
            elif lowered == "url" and isinstance(item, str) and "/api/v1/staged-frames/" in item:
                redacted[str(key)] = "{staged-frame-url-redacted}"
            else:
                redacted[str(key)] = _redact_provider_payload(item)
        return redacted
    if isinstance(value, list):
        return [_redact_provider_payload(item) for item in value]
    return value


class InMemoryFrameStaging:
    """Ephemeral single-process staging; bytes are never written to disk."""

    def __init__(
        self,
        *,
        public_base_url: str,
        ttl_seconds: int = DEFAULT_STAGING_TTL_SECONDS,
        debug_log: SerpApiDebugLog | None = None,
    ) -> None:
        parsed = urlparse(public_base_url)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError("Frame staging public base URL must be an HTTPS URL.")
        if ttl_seconds <= 0 or ttl_seconds > DEFAULT_STAGING_TTL_SECONDS:
            raise ValueError("Frame staging TTL must be between 1 and 60 seconds.")
        self.public_base_url = public_base_url.rstrip("/")
        self.ttl_seconds = ttl_seconds
        self._debug_log = debug_log
        self._entries: dict[str, tuple[bytes, str, float, str | None]] = {}

    def _clear_expired(self) -> None:
        now = time.monotonic()
        expired_tokens = [
            token
            for token, (_, _, expires_at, _) in self._entries.items()
            if now > expires_at
        ]
        for token in expired_tokens:
            self._entries.pop(token, None)

    def publish(
        self,
        frame: bytes,
        *,
        content_type: str,
        debug_attempt_id: str | None = None,
    ) -> str:
        self._clear_expired()
        token = secrets.token_urlsafe(32)
        expires_at = time.monotonic() + self.ttl_seconds
        self._entries[token] = (bytes(frame), content_type, expires_at, debug_attempt_id)
        staged_url = f"{self.public_base_url}/api/v1/staged-frames/{token}"
        if self._debug_log is not None and debug_attempt_id is not None:
            parsed = urlparse(staged_url)
            self._debug_log.record(
                debug_attempt_id,
                "staging_publish",
                staged_url_host=parsed.netloc,
                staged_url_route="/api/v1/staged-frames/{redacted}",
                token_sha256=hashlib.sha256(token.encode()).hexdigest(),
                ttl_seconds=self.ttl_seconds,
                size_bytes=len(frame),
                content_type=content_type,
            )
        return staged_url

    def get(self, token: str) -> tuple[bytes, str] | None:
        entry = self._entries.get(token)
        if entry is None:
            return None
        frame, content_type, expires_at, debug_attempt_id = entry
        if time.monotonic() > expires_at:
            self._entries.pop(token, None)
            if self._debug_log is not None and debug_attempt_id is not None:
                self._debug_log.record(
                    debug_attempt_id,
                    "staging_fetch",
                    hit=False,
                    expired=True,
                    token_sha256=hashlib.sha256(token.encode()).hexdigest(),
                )
            return None
        if self._debug_log is not None and debug_attempt_id is not None:
            self._debug_log.record(
                debug_attempt_id,
                "staging_fetch",
                hit=True,
                expired=False,
                token_sha256=hashlib.sha256(token.encode()).hexdigest(),
                size_bytes=len(frame),
                content_type=content_type,
            )
        return frame, content_type

    def cleanup(self, url: str) -> None:
        token = url.rstrip("/").rsplit("/", 1)[-1]
        entry = self._entries.get(token)
        if self._debug_log is not None and entry is not None and entry[3] is not None:
            self._debug_log.record(
                entry[3],
                "staging_cleanup",
                token_sha256=hashlib.sha256(token.encode()).hexdigest(),
                deferred_until_ttl=True,
            )


def _ensure_live_frame(frame: bytes) -> str:
    if not frame or len(frame) > MAX_LIVE_FRAME_BYTES:
        raise RecognitionProviderError("RECOGNITION_ERROR")
    is_jpeg = frame.startswith(b"\xff\xd8\xff")
    is_webp = (
        len(frame) >= 12 and frame.startswith(b"RIFF") and frame[8:12] == b"WEBP"
    )
    if is_jpeg:
        return "image/jpeg"
    if is_webp:
        return "image/webp"
    raise RecognitionProviderError("RECOGNITION_ERROR")


def _default_lens_client() -> LensSearchClient:
    return _PicImageSearchClient()


class _PicImageSearchClient:
    """Own the HTTP lifecycle while reusing PicImageSearch's engine and parser."""

    _ALLOWED_HOSTS = {"lens.google.com", "www.google.com"}

    def search(self, *, file: bytes) -> Any:
        async def execute() -> Any:
            import httpx
            from PicImageSearch import GoogleLens

            async def enforce_destination(request: httpx.Request) -> None:
                if (
                    request.url.scheme != "https"
                    or request.url.host not in self._ALLOWED_HOSTS
                ):
                    raise RecognitionProviderError("RECOGNITION_ERROR")

            async with httpx.AsyncClient(
                timeout=3.0,
                verify=True,
                http2=True,
                follow_redirects=True,
                trust_env=False,
                event_hooks={"request": [enforce_destination]},
            ) as client:
                engine = GoogleLens(
                    client=client,
                    base_url="https://lens.google.com",
                    search_url="https://www.google.com",
                    search_type="all",
                    hl="en",
                    country="US",
                )
                return await engine.search(file=file)

        return asyncio.run(execute())


class _PicImageSearchGoogleImageClient:
    """Run PicImageSearch's classic Google Image parser without thumbnail retries."""

    _ALLOWED_HOSTS = {"www.google.com", "lens.google.com"}

    def search(self, *, file: bytes) -> Any:
        async def execute() -> Any:
            import httpx
            from PicImageSearch import Google

            class TitleOnlyGoogle(Google):
                async def _ensure_thumbnail_data(self, response: Any) -> Any:
                    return response

            async def enforce_destination(request: httpx.Request) -> None:
                if (
                    request.url.scheme != "https"
                    or request.url.host not in self._ALLOWED_HOSTS
                ):
                    raise RecognitionProviderError("RECOGNITION_ERROR")

            async with httpx.AsyncClient(
                timeout=3.0,
                verify=True,
                http2=True,
                follow_redirects=True,
                trust_env=False,
                event_hooks={"request": [enforce_destination]},
            ) as client:
                engine = TitleOnlyGoogle(
                    client=client,
                    base_url="https://www.google.com",
                )
                return await engine.search(file=file)

        return asyncio.run(execute())


def _normalize_bing_response(response: Any) -> Any:
    titles: list[str] = []

    def append(value: object) -> None:
        if len(titles) < MAX_PROVIDER_RESULTS and isinstance(value, str):
            titles.append(value)

    append(getattr(response, "best_guess", None))
    for item in getattr(response, "entities", ()) or ():
        append(getattr(item, "name", None))
    for item in getattr(response, "related_searches", ()) or ():
        append(getattr(item, "text", None))
    for collection_name in ("pages_including", "visual_search"):
        for item in getattr(response, collection_name, ()) or ():
            append(getattr(item, "name", None))

    return SimpleNamespace(
        raw=[SimpleNamespace(title=title) for title in titles],
        related_searches=(),
    )


class _PicImageSearchBingClient:
    """Normalize bounded Bing insight fields without exposing provider metadata."""

    _ALLOWED_HOSTS = {"www.bing.com"}

    def search(self, *, file: bytes) -> Any:
        async def execute() -> Any:
            import httpx
            from PicImageSearch import Bing

            async def enforce_destination(request: httpx.Request) -> None:
                if (
                    request.url.scheme != "https"
                    or request.url.host not in self._ALLOWED_HOSTS
                ):
                    raise RecognitionProviderError("RECOGNITION_ERROR")

            async with httpx.AsyncClient(
                timeout=3.0,
                verify=True,
                http2=True,
                follow_redirects=False,
                trust_env=False,
                event_hooks={"request": [enforce_destination]},
            ) as client:
                response = await asyncio.wait_for(
                    Bing(client=client).search(file=file),
                    timeout=3.0,
                )

            return _normalize_bing_response(response)

        return asyncio.run(execute())


def _sanitize_title(value: object) -> str:
    if not isinstance(value, str):
        return ""
    normalized = unicodedata.normalize("NFKC", value)
    normalized = _CONTROL_CHARACTERS.sub(" ", normalized)
    normalized = " ".join(normalized.split()).strip()
    for pattern in _TITLE_SUFFIX_NOISE:
        previous = None
        while previous != normalized:
            previous = normalized
            normalized = pattern.sub("", normalized).strip()
    normalized = _TITLE_PREFIX_NOISE.sub("", normalized).strip()
    normalized = _TITLE_TRAILING_NOISE.sub("", normalized).strip()
    for pattern in _TITLE_CATEGORY_NOISE:
        normalized = pattern.sub("", normalized).strip()
    normalized = re.sub(r"\b(RX)\s*-\s*([378])\b", r"\1\2", normalized, flags=re.I)
    if _is_overbroad_product_title(normalized):
        return ""
    return normalized[:MAX_TITLE_CHARS].strip()


def _is_overbroad_product_title(title: str) -> bool:
    lowered = title.casefold()
    tokens = [
        token.casefold()
        for token in _TOKEN.findall(unicodedata.normalize("NFKC", title))
    ]
    meaningful = [token for token in tokens if token not in _GENERIC_RESULT_TOKENS]
    if not meaningful:
        return True
    if len(meaningful) == 1 and _HOT_WHEELS_CASTING_SIGNAL.fullmatch(meaningful[0]):
        return True
    if _HOT_WHEELS_BRAND.search(title):
        core = [token for token in meaningful if token not in {"hot", "wheels"}]
        has_model_number = any(token.isdigit() and 2 <= len(token) <= 4 for token in core)
        has_model_phrase = bool(
            re.search(
                r"\b(?:bluebird|fairlady|skyline|mustang|camaro|civic|supra|"
                r"rx[-\s]?7|gt500|bel\s+air|funny\s+car|pickup|truck)\b",
                lowered,
            )
        )
        if len(core) <= 1 and not has_model_number and not has_model_phrase:
            return True
    return False


def _identity_tokens(title: str) -> frozenset[str]:
    tokens = {
        token.casefold()
        for token in _TOKEN.findall(unicodedata.normalize("NFKC", title))
    }
    return frozenset(token for token in tokens if token not in _GENERIC_RESULT_TOKENS)


def _titles_match(left: frozenset[str], right: frozenset[str]) -> bool:
    if not left or not right:
        return False
    shared = len(left & right)
    union = len(left | right)
    overlap = shared / min(len(left), len(right))
    jaccard = shared / union
    return jaccard >= 0.60 or (shared >= 3 and overlap >= 0.80)


def _title_quality_score(title: str, source_domain: str | None = None) -> float:
    """Score whether a Lens title looks like a product candidate.

    This is intentionally a local, rule-based verifier: it improves ranking
    without adding another external call or retaining raw provider payloads.
    """

    lowered = title.casefold()
    tokens = set(_TOKEN.findall(unicodedata.normalize("NFKC", lowered)))
    if not tokens:
        return 0.0

    score = 1.0
    product_hits = len(tokens & _PRODUCT_SIGNAL_TOKENS)
    low_value_hits = len(tokens & _LOW_VALUE_RESULT_TOKENS)
    score += min(0.8, product_hits * 0.12)
    score -= min(0.8, low_value_hits * 0.18)
    if any(phrase in lowered for phrase in _LOW_VALUE_TITLE_PHRASES):
        score -= 1.10
    if any(
        phrase in lowered
        for phrase in (
            "collection updated",
            "contemporary manufacture",
            "diecast trucks",
            "diecast vehicles",
            "toy vehicles",
            "cars trucks vans",
            "cars, trucks & vans",
            "for sale",
        )
    ):
        score -= 0.85
    if any(phrase in lowered for phrase in _SOCIAL_OR_VIDEO_TITLE_PHRASES):
        score -= 0.35
    if source_domain and any(
        domain in source_domain.casefold() for domain in _SOCIAL_OR_VIDEO_DOMAINS
    ):
        score -= 0.35
    if "|" in title:
        score += 0.06
    if re.search(r"\b(1[/:]64|collector\s*#|#\d+|t[-\s]?hunt|sth)\b", lowered):
        score += 0.18
    if re.search(r"\b(?:datsun\s+620|bluebird|510|240z|260z|280z)\b", lowered):
        score += 0.32
    if _HOT_WHEELS_BRAND.search(title):
        if _HOT_WHEELS_CASTING_SIGNAL.search(title):
            score += 0.65
        if _HOT_WHEELS_SERIES_ONLY.search(title):
            score -= 0.75
    return max(0.05, min(1.75, score))


def _cluster_titles(titles: list[str]) -> list[list[int]]:
    parents = list(range(len(titles)))
    token_sets = [_identity_tokens(title) for title in titles]

    def find(index: int) -> int:
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    def union(left: int, right: int) -> None:
        left_root = find(left)
        right_root = find(right)
        if left_root != right_root:
            parents[right_root] = left_root

    for left in range(len(titles)):
        for right in range(left + 1, len(titles)):
            if _titles_match(token_sets[left], token_sets[right]):
                union(left, right)

    clusters: dict[int, list[int]] = {}
    for index in range(len(titles)):
        clusters.setdefault(find(index), []).append(index)
    return list(clusters.values())


def _representative_title(titles: list[str], cluster: list[int]) -> str:
    token_sets = [_identity_tokens(titles[index]) for index in cluster]

    def rank(position: int) -> tuple[float, int, str]:
        current = token_sets[position]
        similarity = sum(
            len(current & other) / max(1, len(current | other))
            for other in token_sets
        )
        title = titles[cluster[position]]
        specificity = _title_specificity_score(title)
        return (-specificity, -similarity, len(title), title.casefold())

    return titles[cluster[min(range(len(cluster)), key=rank)]]


def _title_specificity_score(title: str) -> float:
    score = 0.0
    if _HOT_WHEELS_CASTING_SIGNAL.search(title):
        score += 2.0
    if re.search(r"\b(?:19|20)\d{2}\b", title):
        score += 0.35
    if re.search(r"\b(?:rx[-\s]?7|#\d+|[1-5]/5|t[-\s]?hunt|sth)\b", title, re.I):
        score += 0.4
    if _HOT_WHEELS_SERIES_ONLY.search(title):
        score -= 1.4
    return score


def _recognition_from_titles(
    *,
    titles: list[str],
    adapter_id: str,
    artifact_id: str,
    item_id_prefix: str,
) -> RecognitionResult:
    return _recognition_from_title_hits(
        hits=[TitleHit(title=title) for title in titles],
        adapter_id=adapter_id,
        artifact_id=artifact_id,
        item_id_prefix=item_id_prefix,
    )


def _recognition_from_title_hits(
    *,
    hits: list[TitleHit],
    adapter_id: str,
    artifact_id: str,
    item_id_prefix: str,
    verifier: HotWheelsFandomVerifier | None = None,
) -> RecognitionResult:
    titles = [hit.title for hit in hits]
    if not titles:
        return RecognitionResult(
            candidates=(),
            disposition="unsupported",
            recognition_mode="live",
            adapter_id=adapter_id,
            artifact_id=None,
            artifact_sha256=None,
        )

    clusters = _cluster_titles(titles)
    title_scores = [
        _title_quality_score(hit.title, hit.source_domain) for hit in hits
    ]
    ranked_clusters = sorted(
        clusters,
        key=lambda cluster: (
            -_cluster_ranking_score(title_scores, cluster),
            -len(cluster),
            _representative_title(titles, cluster).casefold(),
        ),
    )
    candidates: list[Candidate] = []
    total_score = sum(title_scores) or float(len(titles))
    for cluster in ranked_clusters[:3]:
        display_name = preserve_cluster_modifiers(
            _representative_title(titles, cluster),
            [titles[index] for index in cluster],
        )
        confidence = round(
            sum(title_scores[index] for index in cluster) / total_score,
            4,
        )
        identity = " ".join(sorted(_identity_tokens(display_name)))
        item_id = (
            f"{item_id_prefix}-"
            f"{hashlib.sha256(identity.encode()).hexdigest()[:16]}"
        )
        thumbnail_url = next(
            (
                hits[index].thumbnail_url
                for index in cluster
                if hits[index].title == display_name and hits[index].thumbnail_url
            ),
            None,
        ) or next(
            (hits[index].thumbnail_url for index in cluster if hits[index].thumbnail_url),
            None,
        )
        candidate = Candidate(
            item_id=item_id,
            display_name=display_name,
            condition="carded",
            confidence=confidence,
            thumbnail_url=thumbnail_url,
        )
        if verifier is not None:
            candidate = verifier.verify(candidate)
        candidates.append(candidate)

    disposition: RecognitionDisposition = (
        "confirmed"
        if candidates[0].confidence >= CONFIRMATION_THRESHOLD
        else "uncertain"
    )
    return RecognitionResult(
        candidates=tuple(candidates),
        disposition=disposition,
        recognition_mode="live",
        adapter_id=adapter_id,
        artifact_id=artifact_id,
        artifact_sha256=None,
    )


def _cluster_ranking_score(title_scores: list[float], cluster: list[int]) -> float:
    """Rank clusters without letting repeated generic pages swamp one good title.

    Lens often returns several category/auction pages that share generic tokens
    like `treasure hunt` and `auction`. Summing every title score made those
    clusters outrank a single specific product title. The ranking score keeps
    consensus as a bounded bonus, but anchors the cluster on its best title.
    """

    if not cluster:
        return 0.0
    scores = [title_scores[index] for index in cluster]
    best_score = max(scores)
    average_score = sum(scores) / len(scores)
    consensus_bonus = min(0.60, 0.08 * max(0, len(cluster) - 1))
    return best_score + consensus_bonus + 0.05 * average_score


class PicImageSearchGoogleLensAdapter:
    """Experimental bytes-only Google Lens adapter with deterministic abstention."""

    adapter_id = "picimagesearch-google-lens-3.12.11-title-consensus-v1"
    artifact_id = "picimagesearch-google-lens-3.12.11:title-consensus-v1"
    item_id_prefix = "lens"
    recognition_mode: Literal["live"] = "live"

    def __init__(self, client: LensSearchClient | None = None) -> None:
        self._client = client or _default_lens_client()

    def recognize(self, frame: bytes) -> RecognitionResult:
        _ensure_live_frame(frame)

        try:
            response = self._client.search(file=frame)
            if inspect.isawaitable(response):
                if inspect.iscoroutine(response):
                    response.close()
                raise RuntimeError("Synchronous search client used inside an event loop.")
        except (TimeoutError,) as error:
            raise RecognitionProviderError("RECOGNITION_TIMEOUT") from error
        except RecognitionProviderError as error:
            raise
        except Exception as error:
            try:
                from httpx import TimeoutException

                is_timeout = isinstance(error, TimeoutException)
            except ImportError:
                is_timeout = False
            code = "RECOGNITION_TIMEOUT" if is_timeout else "RECOGNITION_ERROR"
            raise RecognitionProviderError(code) from error

        raw = getattr(response, "raw", None)
        related = getattr(response, "related_searches", ())
        if not isinstance(raw, (list, tuple)) or not isinstance(
            related, (list, tuple)
        ):
            raise RecognitionProviderError("RECOGNITION_ERROR")
        titles: list[str] = []
        for items in (raw, related):
            for item in items:
                title = _sanitize_title(getattr(item, "title", None))
                if title:
                    titles.append(title)
                if len(titles) == MAX_PROVIDER_RESULTS:
                    break
                if len(titles) == MAX_PROVIDER_RESULTS:
                    break

        return _recognition_from_titles(
            titles=titles,
            adapter_id=self.adapter_id,
            artifact_id=self.artifact_id,
            item_id_prefix=self.item_id_prefix,
        )


class PicImageSearchGoogleImageAdapter(PicImageSearchGoogleLensAdapter):
    """Experimental classic Google Image reverse-search adapter."""

    adapter_id = "picimagesearch-google-image-3.12.11-title-consensus-v1"
    artifact_id = "picimagesearch-google-image-3.12.11:title-consensus-v1"
    item_id_prefix = "google-image"

    def __init__(self, client: LensSearchClient | None = None) -> None:
        self._client = client or _PicImageSearchGoogleImageClient()


class PicImageSearchBingAdapter(PicImageSearchGoogleLensAdapter):
    """Experimental Bing visual-search adapter with a total request deadline."""

    adapter_id = "picimagesearch-bing-3.12.11-title-consensus-v1"
    artifact_id = "picimagesearch-bing-3.12.11:title-consensus-v1"
    item_id_prefix = "bing"

    def __init__(self, client: LensSearchClient | None = None) -> None:
        self._client = client or _PicImageSearchBingClient()


DEFAULT_LENS_TIMEOUT_SECONDS = 10.0


class SerpApiGoogleLensClient:
    """Call SerpApi Google Lens JSON API without leaking key in URLs/logs."""

    _ENDPOINT = "https://serpapi.com/search"

    def __init__(
        self,
        *,
        api_key: str,
        timeout_seconds: float | None = DEFAULT_LENS_TIMEOUT_SECONDS,
        debug_log: SerpApiDebugLog | None = None,
    ) -> None:
        if not api_key:
            raise ValueError("SERPAPI_API_KEY is required.")
        self._api_key = api_key
        self._timeout_seconds = timeout_seconds
        self._debug_log = debug_log
        self.last_elapsed_ms: float | None = None

    def search(self, *, image_url: str, debug_attempt_id: str | None = None) -> dict[str, Any]:
        import httpx

        request_started = time.monotonic()
        try:
            if self._debug_log is not None and debug_attempt_id is not None:
                parsed = urlparse(image_url)
                self._debug_log.record(
                    debug_attempt_id,
                    "serpapi_request",
                    method="GET",
                    endpoint=self._ENDPOINT,
                    image_url_host=parsed.netloc,
                    image_url_route="/api/v1/staged-frames/{redacted}",
                    query_type="products",
                    timeout_seconds=self._timeout_seconds,
                )
            response = httpx.get(
                self._ENDPOINT,
                params={
                    "engine": "google_lens",
                    "url": image_url,
                    "type": "products",
                    "hl": "en",
                    "country": "us",
                    "safe": "active",
                    "auto_crop": "true",
                    "no_cache": "true",
                    "async": "false",
                    "output": "json",
                    "api_key": self._api_key,
                },
                timeout=self._timeout_seconds,
                follow_redirects=False,
            )
            response.raise_for_status()
            payload = response.json()
            self.last_elapsed_ms = round((time.monotonic() - request_started) * 1000, 1)
        except httpx.TimeoutException as error:
            self.last_elapsed_ms = round((time.monotonic() - request_started) * 1000, 1)
            if self._debug_log is not None and debug_attempt_id is not None:
                self._debug_log.record(
                    debug_attempt_id,
                    "serpapi_exception",
                    error_class=type(error).__name__,
                    elapsed_ms=self.last_elapsed_ms,
                    mapped_code="RECOGNITION_TIMEOUT",
                )
            raise RecognitionProviderError("RECOGNITION_TIMEOUT") from error
        except (httpx.HTTPError, ValueError) as error:
            self.last_elapsed_ms = round((time.monotonic() - request_started) * 1000, 1)
            status_code = (
                error.response.status_code
                if isinstance(error, httpx.HTTPStatusError)
                else None
            )
            if self._debug_log is not None and debug_attempt_id is not None:
                self._debug_log.record(
                    debug_attempt_id,
                    "serpapi_exception",
                    error_class=type(error).__name__,
                    http_status=status_code,
                    elapsed_ms=self.last_elapsed_ms,
                    mapped_code="RECOGNITION_ERROR",
                )
            raise RecognitionProviderError("RECOGNITION_ERROR") from error
        if not isinstance(payload, dict):
            raise RecognitionProviderError("RECOGNITION_ERROR")
        if self._debug_log is not None and debug_attempt_id is not None:
            metadata = payload.get("search_metadata")
            self._debug_log.record(
                debug_attempt_id,
                "serpapi_response",
                http_status=response.status_code,
                elapsed_ms=self.last_elapsed_ms,
                payload_keys=sorted(str(key) for key in payload.keys())[:20],
                search_status=metadata.get("status") if isinstance(metadata, dict) else None,
                error_present=isinstance(payload.get("error"), str),
                visual_matches_count=(
                    len(payload["visual_matches"])
                    if isinstance(payload.get("visual_matches"), list)
                    else 0
                ),
                products_count=(
                    len(payload["products"])
                    if isinstance(payload.get("products"), list)
                    else 0
                ),
                exact_matches_count=(
                    len(payload["exact_matches"])
                    if isinstance(payload.get("exact_matches"), list)
                    else 0
                ),
            )
        return payload


SERPER_LENS_ENDPOINT = "https://google.serper.dev/lens"
SERPER_LENS_DEFAULT_GL = "us"
SERPER_LENS_DEFAULT_HL = "en"
SERPER_LENS_DEFAULT_NUM = 10


@dataclass(frozen=True)
class SerperLensCredentials:
    api_key: str

    @classmethod
    def from_environment(cls) -> "SerperLensCredentials | None":
        api_key = (
            os.getenv("X_API_KEY")
            or os.getenv("SERPER_API_KEY")
            or os.getenv("SERPER_DEV_API_KEY")
        )
        if not api_key:
            return None
        return cls(api_key=api_key)


class SerperGoogleLensClient:
    """Call Serper Google Lens API with staged image URLs."""

    _ENDPOINT = SERPER_LENS_ENDPOINT

    def __init__(
        self,
        credentials: SerperLensCredentials | None,
        *,
        timeout_seconds: float | None = DEFAULT_LENS_TIMEOUT_SECONDS,
        debug_log: SerpApiDebugLog | None = None,
    ) -> None:
        if credentials is None:
            raise ValueError("X_API_KEY or SERPER_API_KEY is required.")
        self._credentials = credentials
        self._timeout_seconds = timeout_seconds
        self._debug_log = debug_log
        self.last_elapsed_ms: float | None = None

    def search(
        self,
        *,
        image_url: str,
        debug_attempt_id: str | None = None,
    ) -> dict[str, Any]:
        import httpx

        request_started = time.monotonic()
        try:
            if self._debug_log is not None and debug_attempt_id is not None:
                parsed = urlparse(image_url)
                self._debug_log.record(
                    debug_attempt_id,
                    "serper_request",
                    method="POST",
                    endpoint=self._ENDPOINT,
                    image_url_host=parsed.netloc,
                    image_url_route="/api/v1/staged-frames/{redacted}",
                    gl=SERPER_LENS_DEFAULT_GL,
                    hl=SERPER_LENS_DEFAULT_HL,
                    num=SERPER_LENS_DEFAULT_NUM,
                    timeout_seconds=self._timeout_seconds,
                )
            response = httpx.post(
                self._ENDPOINT,
                json={
                    "url": image_url,
                    "gl": SERPER_LENS_DEFAULT_GL,
                    "hl": SERPER_LENS_DEFAULT_HL,
                    "num": SERPER_LENS_DEFAULT_NUM,
                },
                headers={
                    "X-API-KEY": self._credentials.api_key,
                    "Content-Type": "application/json",
                },
                timeout=self._timeout_seconds,
                follow_redirects=False,
            )
            response.raise_for_status()
            payload = response.json()
            self.last_elapsed_ms = round((time.monotonic() - request_started) * 1000, 1)
        except httpx.TimeoutException as error:
            self.last_elapsed_ms = round((time.monotonic() - request_started) * 1000, 1)
            if self._debug_log is not None and debug_attempt_id is not None:
                self._debug_log.record(
                    debug_attempt_id,
                    "serper_exception",
                    error_class=type(error).__name__,
                    elapsed_ms=self.last_elapsed_ms,
                    mapped_code="RECOGNITION_TIMEOUT",
                )
            raise RecognitionProviderError("RECOGNITION_TIMEOUT") from error
        except (httpx.HTTPError, ValueError) as error:
            self.last_elapsed_ms = round((time.monotonic() - request_started) * 1000, 1)
            status_code = (
                error.response.status_code
                if isinstance(error, httpx.HTTPStatusError)
                else None
            )
            if self._debug_log is not None and debug_attempt_id is not None:
                self._debug_log.record(
                    debug_attempt_id,
                    "serper_exception",
                    error_class=type(error).__name__,
                    http_status=status_code,
                    elapsed_ms=self.last_elapsed_ms,
                    mapped_code="RECOGNITION_ERROR",
                )
            raise RecognitionProviderError("RECOGNITION_ERROR") from error
        if not isinstance(payload, dict):
            raise RecognitionProviderError("RECOGNITION_ERROR")
        if self._debug_log is not None and debug_attempt_id is not None:
            self._debug_log.record(
                debug_attempt_id,
                "serper_response",
                http_status=response.status_code,
                elapsed_ms=self.last_elapsed_ms,
                payload_keys=sorted(str(key) for key in payload.keys())[:20],
                result_counts=_serper_lens_collection_counts(payload),
                credits=payload.get("credits") if isinstance(payload.get("credits"), int) else None,
                error_present=isinstance(payload.get("error"), str),
            )
            self._debug_log.record_provider_payload(
                debug_attempt_id,
                "serper_response_payload",
                provider="serper",
                http_status=response.status_code,
                payload=payload,
            )
        return payload


def _serpapi_lens_timeout_from_environment() -> float | None:
    raw = os.getenv("FLIPRADAR_SERPAPI_LENS_TIMEOUT_SECONDS", "").strip().lower()
    if not raw:
        return DEFAULT_LENS_TIMEOUT_SECONDS
    if raw in {"none", "off", "0"}:
        return None
    try:
        value = float(raw)
    except ValueError as error:
        raise ValueError("FLIPRADAR_SERPAPI_LENS_TIMEOUT_SECONDS must be positive or empty.") from error
    if value <= 0:
        return None
    return value


def _serper_lens_timeout_from_environment() -> float | None:
    raw = os.getenv("FLIPRADAR_SERPER_LENS_TIMEOUT_SECONDS", "").strip().lower()
    if not raw:
        return DEFAULT_LENS_TIMEOUT_SECONDS
    if raw in {"none", "off", "0"}:
        return None
    try:
        value = float(raw)
    except ValueError as error:
        raise ValueError("FLIPRADAR_SERPER_LENS_TIMEOUT_SECONDS must be positive or empty.") from error
    if value <= 0:
        return None
    return value


class SerpApiGoogleLensAdapter:
    """Managed Google Lens SERP adapter using ephemeral image URL staging."""

    adapter_id = "serpapi-google-lens-products-title-consensus-v1"
    artifact_id = "serpapi-google-lens-products:title-consensus-v1"
    item_id_prefix = "serpapi-lens"
    recognition_mode: Literal["live"] = "live"

    def __init__(
        self,
        *,
        staging: FrameStagingPort,
        client: SerpApiGoogleLensClient | Any,
        debug_log: SerpApiDebugLog | None = None,
    ) -> None:
        self._staging = staging
        self._client = client
        self._debug_log = debug_log

    @classmethod
    def from_environment(
        cls,
        *,
        staging: FrameStagingPort,
        debug_log: SerpApiDebugLog | None = None,
    ) -> "SerpApiGoogleLensAdapter":
        api_key = (
            os.getenv("SERPAPI_API_KEY")
            or os.getenv("SERP_API_KEY")
            or os.getenv("SERPAPI_KEY")
            or ""
        )
        return cls(
            staging=staging,
            client=SerpApiGoogleLensClient(
                api_key=api_key,
                timeout_seconds=_serpapi_lens_timeout_from_environment(),
                debug_log=debug_log,
            ),
            debug_log=debug_log,
        )

    def recognize(self, frame: bytes) -> RecognitionResult:
        started = time.monotonic()
        debug_attempt_id = (
            self._debug_log.new_attempt_id() if self._debug_log is not None else None
        )
        content_type = _ensure_live_frame(frame)
        staging_publish_ms: float | None = None
        if self._debug_log is not None and debug_attempt_id is not None:
            self._debug_log.record(
                debug_attempt_id,
                "frame_received",
                size_bytes=len(frame),
                content_type=content_type,
                sha256=hashlib.sha256(frame).hexdigest(),
            )
            self._debug_log.save_frame(
                debug_attempt_id,
                frame,
                content_type=content_type,
            )
        publish = getattr(self._staging, "publish")
        publish_started = time.monotonic()
        try:
            staged_url = publish(
                frame,
                content_type=content_type,
                debug_attempt_id=debug_attempt_id,
            )
        except TypeError:
            staged_url = publish(frame, content_type=content_type)
        staging_publish_ms = round((time.monotonic() - publish_started) * 1000, 1)
        try:
            try:
                payload = self._client.search(
                    image_url=staged_url,
                    debug_attempt_id=debug_attempt_id,
                )
            except TypeError:
                payload = self._client.search(image_url=staged_url)
        except RecognitionProviderError as error:
            elapsed_ms = round((time.monotonic() - started) * 1000, 1)
            if self._debug_log is not None and debug_attempt_id is not None:
                self._debug_log.record(
                    debug_attempt_id,
                    "adapter_error",
                    stage="provider_call",
                    elapsed_ms=elapsed_ms,
                )
                self._debug_log.record_timing_summary(
                    attempt_id=debug_attempt_id,
                    adapter_id=self.adapter_id,
                    result="error",
                    error_code=error.code,
                    frame_bytes=len(frame),
                    staging_publish_ms=staging_publish_ms,
                    serpapi_elapsed_ms=getattr(self._client, "last_elapsed_ms", None),
                    adapter_total_ms=elapsed_ms,
                )
            raise
        except Exception as error:
            elapsed_ms = round((time.monotonic() - started) * 1000, 1)
            if self._debug_log is not None and debug_attempt_id is not None:
                self._debug_log.record(
                    debug_attempt_id,
                    "adapter_error",
                    stage="provider_call",
                    error_class=type(error).__name__,
                    elapsed_ms=elapsed_ms,
                )
                self._debug_log.record_timing_summary(
                    attempt_id=debug_attempt_id,
                    adapter_id=self.adapter_id,
                    result="error",
                    error_code="RECOGNITION_ERROR",
                    frame_bytes=len(frame),
                    staging_publish_ms=staging_publish_ms,
                    serpapi_elapsed_ms=getattr(self._client, "last_elapsed_ms", None),
                    adapter_total_ms=elapsed_ms,
                )
            raise RecognitionProviderError("RECOGNITION_ERROR") from error
        finally:
            self._staging.cleanup(staged_url)

        error = payload.get("error")
        metadata = payload.get("search_metadata")
        if isinstance(error, str) and error:
            if self._debug_log is not None and debug_attempt_id is not None:
                self._debug_log.record(
                    debug_attempt_id,
                    "adapter_error",
                    stage="provider_payload",
                    error_message=error[:240],
                    elapsed_ms=round((time.monotonic() - started) * 1000, 1),
                )
            raise RecognitionProviderError("RECOGNITION_ERROR")
        if isinstance(metadata, dict) and metadata.get("status") == "Error":
            if self._debug_log is not None and debug_attempt_id is not None:
                self._debug_log.record(
                    debug_attempt_id,
                    "adapter_error",
                    stage="provider_metadata",
                    search_status=metadata.get("status"),
                    elapsed_ms=round((time.monotonic() - started) * 1000, 1),
                )
            raise RecognitionProviderError("RECOGNITION_ERROR")

        titles = _normalize_serpapi_lens_titles(payload)
        result = _recognition_from_titles(
            titles=titles,
            adapter_id=self.adapter_id,
            artifact_id=self.artifact_id,
            item_id_prefix=self.item_id_prefix,
        )
        if self._debug_log is not None and debug_attempt_id is not None:
            self._debug_log.record(
                debug_attempt_id,
                "adapter_result",
                disposition=result.disposition,
                candidate_count=len(result.candidates),
                normalized_title_count=len(titles),
                normalized_titles=titles[:MAX_PROVIDER_RESULTS],
                candidates=[
                    {
                        "display_name": candidate.display_name,
                        "confidence": candidate.confidence,
                        "has_thumbnail": bool(candidate.thumbnail_url),
                    }
                    for candidate in result.candidates
                ],
                top_confidence=(
                    result.candidates[0].confidence if result.candidates else None
                ),
                elapsed_ms=round((time.monotonic() - started) * 1000, 1),
            )
            self._debug_log.record_timing_summary(
                attempt_id=debug_attempt_id,
                adapter_id=self.adapter_id,
                result=result.disposition,
                frame_bytes=len(frame),
                staging_publish_ms=staging_publish_ms,
                serpapi_elapsed_ms=getattr(self._client, "last_elapsed_ms", None),
                adapter_total_ms=round((time.monotonic() - started) * 1000, 1),
                candidate_count=len(result.candidates),
                normalized_title_count=len(titles),
                top_confidence=(
                    result.candidates[0].confidence if result.candidates else None
                ),
            )
        return result


class SerperGoogleLensAdapter:
    """Managed Google Lens adapter via Serper Lens API and image URL staging."""

    adapter_id = "serper-google-lens-title-consensus-v1"
    artifact_id = "serper-google-lens:title-consensus-v1"
    item_id_prefix = "serper-lens"
    recognition_mode: Literal["live"] = "live"

    def __init__(
        self,
        *,
        staging: FrameStagingPort,
        client: SerperGoogleLensClient | Any,
        debug_log: SerpApiDebugLog | None = None,
        verifier: HotWheelsFandomVerifier | None = None,
    ) -> None:
        self._staging = staging
        self._client = client
        self._debug_log = debug_log
        self._verifier = verifier

    @classmethod
    def from_environment(
        cls,
        *,
        staging: FrameStagingPort,
        debug_log: SerpApiDebugLog | None = None,
    ) -> "SerperGoogleLensAdapter":
        return cls(
            staging=staging,
            client=SerperGoogleLensClient(
                SerperLensCredentials.from_environment(),
                timeout_seconds=_serper_lens_timeout_from_environment(),
                debug_log=debug_log,
            ),
            debug_log=debug_log,
            verifier=HotWheelsFandomVerifier.from_environment(),
        )

    def recognize(self, frame: bytes) -> RecognitionResult:
        started = time.monotonic()
        debug_attempt_id = (
            self._debug_log.new_attempt_id() if self._debug_log is not None else None
        )
        content_type = _ensure_live_frame(frame)
        if self._debug_log is not None and debug_attempt_id is not None:
            self._debug_log.record(
                debug_attempt_id,
                "frame_received",
                size_bytes=len(frame),
                content_type=content_type,
                sha256=hashlib.sha256(frame).hexdigest(),
            )
            self._debug_log.save_frame(
                debug_attempt_id,
                frame,
                content_type=content_type,
            )
        publish = getattr(self._staging, "publish")
        publish_started = time.monotonic()
        try:
            staged_url = publish(
                frame,
                content_type=content_type,
                debug_attempt_id=debug_attempt_id,
            )
        except TypeError:
            staged_url = publish(frame, content_type=content_type)
        staging_publish_ms = round((time.monotonic() - publish_started) * 1000, 1)
        try:
            try:
                payload = self._client.search(
                    image_url=staged_url,
                    debug_attempt_id=debug_attempt_id,
                )
            except TypeError:
                payload = self._client.search(image_url=staged_url)
        except RecognitionProviderError as error:
            elapsed_ms = round((time.monotonic() - started) * 1000, 1)
            if self._debug_log is not None and debug_attempt_id is not None:
                self._debug_log.record(
                    debug_attempt_id,
                    "adapter_error",
                    stage="provider_call",
                    elapsed_ms=elapsed_ms,
                )
                provider_elapsed_ms = getattr(self._client, "last_elapsed_ms", None)
                self._debug_log.record_timing_summary(
                    attempt_id=debug_attempt_id,
                    adapter_id=self.adapter_id,
                    provider="serper",
                    result="error",
                    error_code=error.code,
                    frame_bytes=len(frame),
                    staging_publish_ms=staging_publish_ms,
                    provider_elapsed_ms=provider_elapsed_ms,
                    serper_elapsed_ms=provider_elapsed_ms,
                    adapter_total_ms=elapsed_ms,
                )
            raise
        except Exception as error:
            elapsed_ms = round((time.monotonic() - started) * 1000, 1)
            if self._debug_log is not None and debug_attempt_id is not None:
                self._debug_log.record(
                    debug_attempt_id,
                    "adapter_error",
                    stage="provider_call",
                    error_class=type(error).__name__,
                    elapsed_ms=elapsed_ms,
                )
                provider_elapsed_ms = getattr(self._client, "last_elapsed_ms", None)
                self._debug_log.record_timing_summary(
                    attempt_id=debug_attempt_id,
                    adapter_id=self.adapter_id,
                    provider="serper",
                    result="error",
                    error_code="RECOGNITION_ERROR",
                    frame_bytes=len(frame),
                    staging_publish_ms=staging_publish_ms,
                    provider_elapsed_ms=provider_elapsed_ms,
                    serper_elapsed_ms=provider_elapsed_ms,
                    adapter_total_ms=elapsed_ms,
                )
            raise RecognitionProviderError("RECOGNITION_ERROR") from error
        finally:
            self._staging.cleanup(staged_url)

        if isinstance(payload.get("error"), str) and payload["error"]:
            if self._debug_log is not None and debug_attempt_id is not None:
                self._debug_log.record(
                    debug_attempt_id,
                    "adapter_error",
                    stage="provider_payload",
                    error_message=payload["error"][:240],
                    elapsed_ms=round((time.monotonic() - started) * 1000, 1),
                )
            raise RecognitionProviderError("RECOGNITION_ERROR")

        title_hits = _normalize_serper_lens_title_hits(payload)
        titles = [hit.title for hit in title_hits]
        result = _recognition_from_title_hits(
            hits=title_hits,
            adapter_id=self.adapter_id,
            artifact_id=self.artifact_id,
            item_id_prefix=self.item_id_prefix,
            verifier=self._verifier,
        )
        if self._debug_log is not None and debug_attempt_id is not None:
            self._debug_log.record(
                debug_attempt_id,
                "adapter_result",
                disposition=result.disposition,
                candidate_count=len(result.candidates),
                normalized_title_count=len(titles),
                normalized_titles=titles[:MAX_PROVIDER_RESULTS],
                candidates=[
                    {
                        "display_name": candidate.display_name,
                        "confidence": candidate.confidence,
                        "has_thumbnail": bool(candidate.thumbnail_url),
                    }
                    for candidate in result.candidates
                ],
                top_confidence=(
                    result.candidates[0].confidence if result.candidates else None
                ),
                elapsed_ms=round((time.monotonic() - started) * 1000, 1),
            )
            provider_elapsed_ms = getattr(self._client, "last_elapsed_ms", None)
            self._debug_log.record_timing_summary(
                attempt_id=debug_attempt_id,
                adapter_id=self.adapter_id,
                provider="serper",
                result=result.disposition,
                frame_bytes=len(frame),
                staging_publish_ms=staging_publish_ms,
                provider_elapsed_ms=provider_elapsed_ms,
                serper_elapsed_ms=provider_elapsed_ms,
                adapter_total_ms=round((time.monotonic() - started) * 1000, 1),
                candidate_count=len(result.candidates),
                normalized_title_count=len(titles),
                top_confidence=(
                    result.candidates[0].confidence if result.candidates else None
                ),
            )
        return result


def _normalize_serpapi_lens_titles(payload: dict[str, Any]) -> list[str]:
    titles: list[str] = []

    def append(value: object) -> None:
        if len(titles) >= MAX_PROVIDER_RESULTS:
            return
        title = _sanitize_title(value)
        if title:
            titles.append(title)

    for collection_name in ("visual_matches", "products", "exact_matches"):
        collection = payload.get(collection_name)
        if not isinstance(collection, list):
            continue
        for item in collection:
            if not isinstance(item, dict):
                continue
            append(item.get("title"))
            append(item.get("name"))
            if len(titles) >= MAX_PROVIDER_RESULTS:
                break
        if len(titles) >= MAX_PROVIDER_RESULTS:
            break
    return titles


def _serper_lens_collection_counts(payload: dict[str, Any]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for collection_name in (
        "organic",
        "images",
        "imageResults",
        "visualMatches",
        "visual_matches",
        "products",
        "exactMatches",
        "exact_matches",
    ):
        collection = payload.get(collection_name)
        if isinstance(collection, list):
            counts[collection_name] = len(collection)
    return counts


def _safe_provider_image_url(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if len(text) > 2048:
        return None
    parsed = urlparse(text)
    if parsed.scheme != "https" or not parsed.netloc:
        return None
    return text


def _normalize_serper_lens_title_hits(payload: dict[str, Any]) -> list[TitleHit]:
    hits: list[TitleHit] = []

    def append(
        value: object,
        thumbnail_url: str | None = None,
        source_domain: str | None = None,
    ) -> None:
        if len(hits) >= MAX_PROVIDER_RESULTS:
            return
        title = _sanitize_title(value)
        if title:
            hits.append(
                TitleHit(
                    title=title,
                    thumbnail_url=thumbnail_url,
                    source_domain=source_domain,
                )
            )

    def source_domain_from_item(item: dict[str, object]) -> str | None:
        for key in ("link", "url", "displayedLink", "source"):
            value = item.get(key)
            if not isinstance(value, str) or not value.strip():
                continue
            parsed = urlparse(value if "://" in value else f"//{value}")
            domain = parsed.netloc or parsed.path
            if domain:
                return domain.casefold()
        return None

    def append_from_item(item: object) -> None:
        if len(hits) >= MAX_PROVIDER_RESULTS or not isinstance(item, dict):
            return
        source_domain = source_domain_from_item(item)
        thumbnail_url = _safe_provider_image_url(
            item.get("thumbnailUrl")
            or item.get("thumbnail")
            or item.get("imageUrl")
            or item.get("image")
        )
        for field_name in (
            "title",
            "name",
            "snippet",
        ):
            append(item.get(field_name), thumbnail_url, source_domain)
        nested = item.get("richSnippet")
        if isinstance(nested, dict):
            append(nested.get("title"), thumbnail_url, source_domain)
            append(nested.get("name"), thumbnail_url, source_domain)

    for collection_name in (
        "organic",
        "images",
        "imageResults",
        "visualMatches",
        "visual_matches",
        "products",
        "exactMatches",
        "exact_matches",
    ):
        collection = payload.get(collection_name)
        if not isinstance(collection, list):
            continue
        for item in collection:
            append_from_item(item)
            if len(hits) >= MAX_PROVIDER_RESULTS:
                break
        if len(hits) >= MAX_PROVIDER_RESULTS:
            break

    knowledge_graph = payload.get("knowledgeGraph")
    if len(hits) < MAX_PROVIDER_RESULTS and isinstance(knowledge_graph, dict):
        append(knowledge_graph.get("title"))
        append(knowledge_graph.get("type"))

    answer_box = payload.get("answerBox")
    if len(hits) < MAX_PROVIDER_RESULTS and isinstance(answer_box, dict):
        append(answer_box.get("title"))
        append(answer_box.get("answer"))

    return hits[:MAX_PROVIDER_RESULTS]


def _normalize_serper_lens_titles(payload: dict[str, Any]) -> list[str]:
    return [hit.title for hit in _normalize_serper_lens_title_hits(payload)]


class DemoArtifactError(RuntimeError):
    pass


class DeterministicDemoRecognitionAdapter:
    """Recognizes only checksum-pinned, project-authored synthetic demo bytes."""

    recognition_mode: Literal["demo"] = "demo"

    def __init__(self, artifact_dir: Path | None = None) -> None:
        self._artifact_dir = artifact_dir or Path(__file__).with_name("artifacts")
        manifest_path = self._artifact_dir / "manifest.json"
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise DemoArtifactError("Demo recognition manifest is unavailable.") from error

        if (
            manifest.get("recognition_mode") != "demo"
            or manifest.get("license") != "CC0-1.0"
            or not str(manifest.get("ownership", "")).startswith("Project-authored")
        ):
            raise DemoArtifactError("Demo recognition rights metadata is invalid.")

        self.adapter_id = str(manifest.get("artifact_set_id", ""))
        if not self.adapter_id:
            raise DemoArtifactError("Demo recognition adapter ID is missing.")

        entries_by_digest: dict[str, dict[str, object]] = {}
        for raw_entry in manifest.get("artifacts", []):
            if not isinstance(raw_entry, dict):
                raise DemoArtifactError("Demo recognition artifact entry is invalid.")
            filename = raw_entry.get("filename")
            expected_digest = raw_entry.get("sha256")
            expected_size = raw_entry.get("size_bytes")
            if (
                not isinstance(filename, str)
                or filename != Path(filename).name
                or not isinstance(expected_digest, str)
                or len(expected_digest) != 64
                or not isinstance(expected_size, int)
            ):
                raise DemoArtifactError("Demo recognition artifact identity is invalid.")
            try:
                artifact_bytes = (self._artifact_dir / filename).read_bytes()
            except OSError as error:
                raise DemoArtifactError(
                    f"Demo recognition artifact {filename!r} is unavailable."
                ) from error
            actual_digest = hashlib.sha256(artifact_bytes).hexdigest()
            if len(artifact_bytes) != expected_size or actual_digest != expected_digest:
                raise DemoArtifactError(
                    f"Demo recognition artifact {filename!r} failed checksum verification."
                )
            self._validate_entry(raw_entry)
            if expected_digest in entries_by_digest:
                raise DemoArtifactError("Duplicate demo recognition checksum.")
            entries_by_digest[expected_digest] = raw_entry

        if not entries_by_digest:
            raise DemoArtifactError("Demo recognition manifest has no artifacts.")
        self._entries_by_digest = entries_by_digest

    @staticmethod
    def _validate_entry(entry: dict[str, object]) -> None:
        disposition = entry.get("disposition")
        raw_candidates = entry.get("candidates")
        if disposition not in {"confirmed", "uncertain"} or not isinstance(
            raw_candidates, list
        ):
            raise DemoArtifactError("Demo recognition result metadata is invalid.")
        try:
            candidates = tuple(Candidate.model_validate(item) for item in raw_candidates)
        except Exception as error:
            raise DemoArtifactError("Demo recognition candidate is invalid.") from error
        confidences = [candidate.confidence for candidate in candidates]
        if (
            not 1 <= len(candidates) <= 3
            or any(confidence < 0 or confidence > 1 for confidence in confidences)
            or confidences != sorted(confidences, reverse=True)
            or len({candidate.item_id for candidate in candidates}) != len(candidates)
        ):
            raise DemoArtifactError(
                "Demo candidates must be unique Top-3 in descending confidence order."
            )
        top_confidence = confidences[0]
        if (disposition == "confirmed") != (
            top_confidence >= CONFIRMATION_THRESHOLD
        ):
            raise DemoArtifactError(
                "Demo abstention metadata violates the confirmation threshold."
            )
        if not isinstance(entry.get("artifact_id"), str) or not entry["artifact_id"]:
            raise DemoArtifactError("Demo recognition artifact ID is missing.")

    def recognize(self, frame: bytes) -> RecognitionResult:
        digest = hashlib.sha256(frame).hexdigest()
        entry = self._entries_by_digest.get(digest)
        if entry is None:
            return RecognitionResult(
                candidates=(),
                disposition="unsupported",
                recognition_mode="demo",
                adapter_id=self.adapter_id,
                artifact_id=None,
                artifact_sha256=None,
            )

        candidates = tuple(
            Candidate.model_validate(candidate) for candidate in entry["candidates"]
        )
        return RecognitionResult(
            candidates=candidates,
            disposition=entry["disposition"],
            recognition_mode="demo",
            adapter_id=self.adapter_id,
            artifact_id=str(entry["artifact_id"]),
            artifact_sha256=digest,
        )
