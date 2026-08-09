from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from functools import lru_cache
from importlib import resources
import json
import re
from time import monotonic
from typing import Any
from typing import Protocol
from uuid import uuid4

import httpx

from flipradar_contracts import Candidate, PriceEvidence, PricingQueryPlan, ProductIdentity

from .ai_observability import (
    AICostCalculator,
    AIInvocationTraceRecord,
    AIInvocationTraceStore,
    ModelPricingStore,
    current_ai_trace_context,
    estimate_cost_from_pricing_store,
)

_CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f]")
_WHITESPACE = re.compile(r"\s+")
_PIPE_SUFFIX = re.compile(r"\s+\|\s+.*$")
_PAREN_CONTENT = re.compile(r"\([^)]*\)")
_BRACKET_CONTENT = re.compile(r"\[[^\]]*\]")
_LISTING_INDEX = re.compile(r"\b\d{1,3}\s*/\s*\d{1,3}\b")
_UNHASHED_LISTING_INDEX = re.compile(r"(?<!#)\b\d{1,3}\s*/\s*\d{1,3}\b")
_PUNCTUATION = re.compile(r"[./,:;!\"“”‘’]+")
_TOKEN = re.compile(r"[a-z0-9]+")
_MAX_KEYWORD_CHARS = 120
_MARKETPLACE_PREFIX_NOISE = re.compile(
    r"^\s*(?:amazon(?:\.[a-z.]+)?|ebay|mercari|walmart|target|etsy)\s*"
    r"[:：|\-–—]\s*",
    re.IGNORECASE,
)
_PAGE_CATEGORY_SUFFIX_NOISE = re.compile(
    r"\s*[:：]\s*(?:toys\s*&\s*games|toys\s+games|hobbies)\s*$",
    re.IGNORECASE,
)

_NOISE_PHRASES = (
    "auction item",
    "complete breed information",
    "collection updated",
    "contemporary manufacture",
    "contempor neos de fabricaci n",
    "cars trucks vans",
    "cars trucks",
    "cars auction",
    "diecast trucks",
    "diecast vehicles",
    "dog breed info",
    "images videos faqs",
    "buy diecast cars online india",
    "crazy 4 diecasts",
    "hd wallpaper",
    "toys games",
    "toys and games",
    "for sale",
    "free shipping",
    "official site",
    "hot wheels wiki",
    "las mejores ofertas",
    "live auction",
    "mejores ofertas",
    "ofertas en",
    "fandom",
    "sold at auction",
    "diecast car",
)
_NOISE_TOKENS = {
    "amazon",
    "auction",
    "auctions",
    "awesome",
    "blue",
    "card",
    "carded",
    "cars",
    "com",
    "crazy",
    "diecast",
    "diecasts",
    "ebay",
    "en",
    "fandom",
    "for",
    "free",
    "games",
    "hd",
    "hobbies",
    "image",
    "images",
    "listing",
    "listings",
    "lot",
    "mejores",
    "manufacture",
    "manufacturing",
    "mercari",
    "mint",
    "moc",
    "new",
    "nip",
    "ofertas",
    "online",
    "india",
    "sale",
    "s",
    "shipping",
    "shop",
    "sold",
    "toy",
    "toys",
    "trucks",
    "updated",
    "van",
    "vans",
    "vehicle",
    "vehicles",
    "vintage",
    "white",
    "wiki",
    "yellow",
}
_KEEP_BRAND_TOKENS = {
    "auto",
    "hot",
    "johnny",
    "lightning",
    "m2",
    "machines",
    "matchbox",
    "wheels",
    "world",
}
_IDENTITY_VERSION = "hotwheels-identity-v1"
_QUERY_VERSION = "hotwheels-query-v2"
_CATALOG_VERSION = "hot-wheels-casting-catalog-v1"
_SUPPORTED_DIECAST_BRANDS = {
    "Auto World",
    "Hot Wheels",
    "Johnny Lightning",
    "M2 Machines",
    "Matchbox",
}
_MAKE_ONLY_TOKENS = {
    "bmw",
    "cadillac",
    "chevy",
    "chevrolet",
    "datsun",
    "dodge",
    "ferrari",
    "ford",
    "honda",
    "lamborghini",
    "mazda",
    "mustang",
    "nissan",
    "plymouth",
    "porsche",
    "subaru",
    "toyota",
    "volkswagen",
    "volvo",
}
_CATEGORY_TAXONOMY_PHRASES = (
    "contemporary manufacture",
    "contempor neos de fabricaci n",
    "cars for sale",
    "cars auction",
    "trucks for sale",
    "vehicles for sale",
    "cars trucks vans",
    "diecast trucks",
    "diecast vehicles",
    "las mejores ofertas",
    "mejores ofertas",
    "ofertas en",
)
_CANDIDATE_FORM_RISK_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "candidate_auction_page",
        re.compile(
            r"\b(?:auction\s+item|cars?\s+auction|live\s+auction|"
            r"sold\s+at\s+auction)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "candidate_lot_or_set",
        re.compile(
            r"\b(?:assortment|bundle|car\s+lot|complete\s+set|"
            r"set\s+(?:inc|includes?|of)|case\s+of|"
            r"choose\s+your|pick\s+your)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "candidate_custom_or_modified",
        re.compile(
            r"\b(?:un[-\s]?spun|wheel\s+swap|wheels\s+swap|customized|"
            r"custom\s+made|repaint(?:ed)?|restored)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "candidate_description_page",
        re.compile(
            r"^\s*(?:new[-\s]?in[-\s]?package|this\s+.+?\s+is\s+(?:a|an)\b)",
            re.IGNORECASE,
        ),
    ),
)
_HIGH_IMPACT_VARIANTS = {
    "Super Treasure Hunt",
    "Treasure Hunt",
    "Chase",
    "RLC",
}
_DEFAULT_EXCLUDED_TERMS = (
    "lot",
    "lots",
    "bundle",
    "set",
    "case",
    "case pack",
    "box set",
    "custom",
    "repaint",
    "restored",
    "damaged",
    "parts",
    "pick your",
    "choose your",
)
_COLOR_TOKENS = {
    "black",
    "blue",
    "brown",
    "gold",
    "gray",
    "green",
    "grey",
    "orange",
    "pink",
    "purple",
    "red",
    "silver",
    "white",
    "yellow",
}
_SERIES_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("Car Culture", re.compile(r"\bcar\s+culture\b", re.IGNORECASE)),
    ("Boulevard", re.compile(r"\bboulevard\b", re.IGNORECASE)),
    ("Fast & Furious", re.compile(r"\bfast\s*(?:&|and)?\s*furious\b", re.IGNORECASE)),
    ("Deutschland Design", re.compile(r"\bdeutschland\s+design\b", re.IGNORECASE)),
    ("World Tour", re.compile(r"\bworld\s+tour\b", re.IGNORECASE)),
    ("Power Trip", re.compile(r"\bpower\s+trip\b", re.IGNORECASE)),
    ("90s Street Scene", re.compile(r"\b90s\s+street\s+scene\b", re.IGNORECASE)),
    ("Factory Fresh", re.compile(r"\bfactory\s+fresh\b", re.IGNORECASE)),
    ("First Editions", re.compile(r"\bfirst\s+editions?\b", re.IGNORECASE)),
    ("HW Race Team", re.compile(r"\bhw\s+race\s+team\b", re.IGNORECASE)),
    ("HW Turbo", re.compile(r"\bhw\s+turbo\b", re.IGNORECASE)),
    ("HW Screen Time", re.compile(r"\bhw\s+screen\s+time\b", re.IGNORECASE)),
    ("HW J-Imports", re.compile(r"\bhw\s+j\s*[- ]?\s*imports\b", re.IGNORECASE)),
    ("HW Off-Road", re.compile(r"\bhw\s+off\s*[- ]?\s*road\b", re.IGNORECASE)),
    ("HW Celebration Racers", re.compile(r"\bhw\s+celebration\s+racers\b", re.IGNORECASE)),
    ("HW Workshop", re.compile(r"\bhw\s+workshop\b", re.IGNORECASE)),
    ("Baja Blazers", re.compile(r"\bbaja\s+blazers\b", re.IGNORECASE)),
    ("Hot Trucks", re.compile(r"\bhot\s+trucks\b", re.IGNORECASE)),
    ("Fast Transit", re.compile(r"\bfast\s+transit\b", re.IGNORECASE)),
    ("Heat Fleet", re.compile(r"\bheat\s+fleet\b", re.IGNORECASE)),
    ("Then and Now", re.compile(r"\bthen\s+and\s+now\b", re.IGNORECASE)),
    ("Silver Series", re.compile(r"\bsilver\s+series\b", re.IGNORECASE)),
    ("Neon Speeders", re.compile(r"\bneon\s+speeders\b", re.IGNORECASE)),
    ("Red Edition", re.compile(r"\bred\s+edition\b", re.IGNORECASE)),
    ("Zamac", re.compile(r"\bzamac\b", re.IGNORECASE)),
    ("The Hot Ones", re.compile(r"\bthe\s+hot\s+ones\b", re.IGNORECASE)),
    ("Toyota Series", re.compile(r"\btoyota\s+series\b", re.IGNORECASE)),
    ("Hot Wheels Classics", re.compile(r"\bhot\s+wheels\s+classics\b", re.IGNORECASE)),
)
_RETAILER_EXCLUSIVE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("Walmart Exclusive", re.compile(r"\bwalmart\s+exclusive\b", re.IGNORECASE)),
    ("Target Exclusive", re.compile(r"\btarget\s+exclusive\b", re.IGNORECASE)),
    ("Kmart Exclusive", re.compile(r"\bkmart\s+exclusive\b", re.IGNORECASE)),
)
_RARITY_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("RLC", re.compile(r"\b(?:rlc|red\s+line\s+club)\b", re.IGNORECASE)),
    ("Chase", re.compile(r"\bchase\b", re.IGNORECASE)),
    (
        "Super Treasure Hunt",
        re.compile(r"\b(?:super\s+treasure\s+hunt|sth|s[./\-\s]?t[./\-\s]?h)\b", re.IGNORECASE),
    ),
    ("Treasure Hunt", re.compile(r"\b(?:treasure\s+hunt|t[./\-\s]?hunt)\b", re.IGNORECASE)),
    ("Premium", re.compile(r"\bpremium\b", re.IGNORECASE)),
    ("Mainline", re.compile(r"\bmainline\b", re.IGNORECASE)),
)


@dataclass(frozen=True)
class IdentityNormalizationResult:
    provider_id: str
    original_name: str
    normalized_identity: str
    pricing_keyword: str
    confidence: float
    cleaned_title: str = ""
    casting_source: str = ""
    signals: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


class IdentityNormalizerPort(Protocol):
    adapter_id: str

    def normalize(self, candidate_name: str) -> IdentityNormalizationResult:
        """Return a marketplace-searchable identity for pricing providers."""
        ...


@dataclass(frozen=True)
class CastingCatalogEntry:
    canonical_casting: str
    aliases: tuple[str, ...]
    make: str
    model_tokens: tuple[str, ...]
    generic_tokens: tuple[str, ...]


@dataclass(frozen=True)
class CastingCatalogMatch:
    canonical_casting: str
    score: float
    matched_alias: str
    make: str


@dataclass(frozen=True)
class PricingIdentityGateResult:
    status: str
    pricing_allowed: bool
    error_code: str | None
    message: str
    decision_reasons: tuple[str, ...]
    possible_castings: tuple[str, ...] = ()


class HotWheelsCastingCatalog:
    def __init__(self, entries: tuple[CastingCatalogEntry, ...]) -> None:
        self.entries = entries
        self.version = _CATALOG_VERSION

    @classmethod
    def load_default(cls) -> "HotWheelsCastingCatalog":
        try:
            raw = (
                resources.files("flipradar_agent")
                .joinpath("data/hot_wheels_castings.v1.json")
                .read_text(encoding="utf-8")
            )
            payload = json.loads(raw)
        except Exception:
            return cls(())
        entries: list[CastingCatalogEntry] = []
        for item in payload.get("entries", []):
            if not isinstance(item, dict):
                continue
            canonical = str(item.get("canonical_casting", "")).strip()
            make = str(item.get("make", "")).strip()
            if not canonical or not make:
                continue
            entries.append(
                CastingCatalogEntry(
                    canonical_casting=canonical,
                    aliases=tuple(
                        str(alias).strip()
                        for alias in item.get("aliases", [])
                        if str(alias).strip()
                    ),
                    make=make,
                    model_tokens=tuple(
                        str(token).casefold()
                        for token in item.get("model_tokens", [])
                        if str(token).strip()
                    ),
                    generic_tokens=tuple(
                        str(token).casefold()
                        for token in item.get("generic_tokens", [])
                        if str(token).strip()
                    ),
                )
            )
        return cls(tuple(entries))

    def match(self, text: str) -> CastingCatalogMatch | None:
        normalized = _query_text(text)
        tokens = set(_TOKEN.findall(normalized))
        best: CastingCatalogMatch | None = None
        for entry in self.entries:
            aliases = (entry.canonical_casting, *entry.aliases)
            for alias in aliases:
                alias_normalized = _query_text(alias)
                alias_tokens = set(_TOKEN.findall(alias_normalized))
                if not alias_tokens:
                    continue
                if alias_normalized in normalized:
                    score = 0.98 if alias == entry.canonical_casting else 0.94
                else:
                    shared = len(tokens & alias_tokens)
                    score = shared / max(1, len(alias_tokens))
                    if set(entry.model_tokens) and set(entry.model_tokens).issubset(tokens):
                        score = max(score, 0.90)
                if score < 0.86:
                    continue
                candidate = CastingCatalogMatch(
                    canonical_casting=entry.canonical_casting,
                    score=round(min(score, 1.0), 4),
                    matched_alias=alias,
                    make=entry.make,
                )
                if best is None or candidate.score > best.score:
                    best = candidate
        return best

    def possible_for_text(self, text: str, *, limit: int = 3) -> tuple[str, ...]:
        tokens = set(_TOKEN.findall(_query_text(text)))
        matches: list[str] = []
        for entry in self.entries:
            make_tokens = set(_TOKEN.findall(_query_text(entry.make)))
            if make_tokens and make_tokens & tokens:
                matches.append(entry.canonical_casting)
                continue
            for alias in (entry.canonical_casting, *entry.aliases):
                alias_tokens = set(_TOKEN.findall(_query_text(alias)))
                if alias_tokens and len(alias_tokens & tokens) >= 2:
                    matches.append(entry.canonical_casting)
                    break
        return tuple(dict.fromkeys(matches))[:limit]


@lru_cache(maxsize=1)
def _default_hot_wheels_catalog() -> HotWheelsCastingCatalog:
    return HotWheelsCastingCatalog.load_default()


def build_product_identity(
    *,
    candidate: Candidate,
    normalization: IdentityNormalizationResult,
) -> ProductIdentity:
    """Build the first formal ProductIdentity from a retrieval candidate.

    This remains intentionally deterministic and conservative. It extracts only
    anchors visible in the candidate title/normalizer output and marks weak
    fields uncertain instead of inventing exact variants.
    """

    identity_source = (
        normalization.casting_source
        or normalization.cleaned_title
        or candidate.display_name
    )
    raw_text = f"{identity_source} {normalization.pricing_keyword}"
    tokens = _TOKEN.findall(raw_text.casefold())
    field_confidence: dict[str, str | int | float | bool] = {}
    uncertain_fields: list[str] = []

    brand = _detect_brand(tokens)
    field_confidence["brand"] = 0.98 if brand in _SUPPORTED_DIECAST_BRANDS else 0.0
    if brand not in _SUPPORTED_DIECAST_BRANDS:
        uncertain_fields.append("brand")

    release_year = _detect_release_year(tokens)
    if release_year is None:
        field_confidence["release_year"] = 0.0
        uncertain_fields.append("release_year")
    else:
        field_confidence["release_year"] = 0.72

    candidate_confidence = max(0.0, min(1.0, float(candidate.confidence)))

    rarity_variant = _detect_rarity(raw_text)
    if rarity_variant is None:
        field_confidence["rarity_variant"] = 0.35
        uncertain_fields.append("rarity_variant")
    else:
        field_confidence["rarity_variant"] = _rarity_field_confidence(
            rarity_variant=rarity_variant,
            text=raw_text,
            candidate_confidence=candidate_confidence,
        )
        if field_confidence["rarity_variant"] < _rarity_query_confidence_threshold(
            rarity_variant
        ):
            uncertain_fields.append("rarity_variant")

    color = _detect_color(tokens)
    if color is None:
        field_confidence["color"] = 0.0
        uncertain_fields.append("color")
    else:
        field_confidence["color"] = _color_field_confidence(
            color=color,
            text=raw_text,
            candidate_confidence=candidate_confidence,
            rarity_variant=rarity_variant,
        )
        if field_confidence["color"] < 0.65:
            uncertain_fields.append("color")

    series = _detect_series(raw_text)
    field_confidence["series"] = 0.82 if series else 0.0
    if series is None:
        uncertain_fields.append("series")

    retailer_exclusive = _detect_retailer_exclusive(raw_text)
    field_confidence["retailer_exclusive"] = 0.82 if retailer_exclusive else 0.0

    packaging = "Carded" if _looks_carded(raw_text) or candidate.condition == "carded" else None
    field_confidence["packaging"] = 0.76 if packaging else 0.0
    if packaging is None:
        uncertain_fields.append("packaging")

    casting = _derive_casting(
        identity_source,
        brand=brand,
        release_year=release_year,
    )
    catalog_match = (
        _default_hot_wheels_catalog().match(identity_source)
        if brand == "Hot Wheels"
        else None
    )
    if catalog_match is not None and _should_canonicalize_casting(
        derived_casting=casting,
        catalog_match=catalog_match,
    ):
        casting = catalog_match.canonical_casting
    if not casting:
        casting = normalization.normalized_identity or candidate.display_name
    field_confidence["casting"] = (
        catalog_match.score
        if catalog_match is not None
        else max(0.35, min(0.9, normalization.confidence))
    )
    if field_confidence["casting"] < 0.6:
        uncertain_fields.append("casting")

    identifiers = _detect_identifiers(raw_text)
    return ProductIdentity(
        category="diecast" if brand in _SUPPORTED_DIECAST_BRANDS else "collectible",
        brand=brand,
        product_family=brand,
        casting=casting,
        model_name=casting,
        release_year=release_year,
        series=series,
        color=color,
        rarity_variant=rarity_variant,
        packaging=packaging,
        retailer_exclusive=retailer_exclusive,
        condition=candidate.condition,
        identifiers=identifiers,
        source_candidate_ids=[candidate.item_id],
        field_confidence=field_confidence,
        uncertain_fields=list(dict.fromkeys(uncertain_fields)),
        normalization_provider=normalization.provider_id,
        identity_version=_IDENTITY_VERSION,
    )


def build_pricing_query_plan(identity: ProductIdentity) -> PricingQueryPlan:
    """Create a bounded, explainable pricing query plan from ProductIdentity."""

    required_anchors = [identity.casting] if identity.casting else [identity.brand]
    optional_anchors: list[str] = []
    primary_optional_anchors: list[str] = []
    base_identity_text = identity.casting or identity.model_name or ""
    if identity.color:
        optional_anchors.append(identity.color)
        if _color_is_primary_query_safe(identity):
            _append_primary_anchor(
                primary_optional_anchors,
                identity.color,
                base_identity_text=base_identity_text,
            )
    if identity.release_year and str(identity.release_year) not in set(
        _TOKEN.findall(_query_text(base_identity_text))
    ):
        optional_anchors.append(str(identity.release_year))
        primary_optional_anchors.append(str(identity.release_year))
    if identity.rarity_variant and identity.rarity_variant not in {"Mainline"}:
        optional_anchors.append(identity.rarity_variant)
        if (
            _field_confidence(identity, "rarity_variant")
            >= _rarity_query_confidence_threshold(identity.rarity_variant)
        ):
            _append_primary_anchor(
                primary_optional_anchors,
                identity.rarity_variant,
                base_identity_text=base_identity_text,
            )
    if identity.series:
        optional_anchors.append(identity.series)
        _append_primary_anchor(
            primary_optional_anchors,
            identity.series,
            base_identity_text=base_identity_text,
        )
    if identity.retailer_exclusive:
        optional_anchors.append(identity.retailer_exclusive)
        _append_primary_anchor(
            primary_optional_anchors,
            identity.retailer_exclusive,
            base_identity_text=base_identity_text,
        )
    if identity.identifiers:
        relevant_identifiers = [
            identifier
            for identifier in identity.identifiers[:2]
            if _identifier_is_pricing_relevant(identity=identity, identifier=identifier)
        ]
        optional_anchors.extend(relevant_identifiers)
        primary_optional_anchors.extend(relevant_identifiers)

    brand_term = "" if identity.brand == "Unknown" else identity.brand
    primary_terms = _dedupe_terms(
        [brand_term, identity.casting or identity.model_name or "", *primary_optional_anchors]
    )
    fallback_queries = _fallback_queries(identity=identity, optional_anchors=optional_anchors)
    return PricingQueryPlan(
        primary_query=_query_text(" ".join(primary_terms))[:160],
        fallback_queries=[_query_text(query)[:160] for query in fallback_queries],
        required_anchors=[anchor for anchor in required_anchors if anchor],
        optional_anchors=optional_anchors[:12],
        excluded_terms=_excluded_terms_for_identity(identity),
        packaging_filter=identity.packaging,
        condition_filter=identity.condition,
        variant_filter=identity.rarity_variant,
        query_version=_QUERY_VERSION,
    )


def assess_pricing_identity(
    *,
    candidate: Candidate,
    normalization: IdentityNormalizationResult,
    identity: ProductIdentity,
    query_plan: PricingQueryPlan,
    candidates: list[Candidate] | tuple[Candidate, ...] = (),
) -> PricingIdentityGateResult:
    """Gate marketplace pricing on complete, non-taxonomy product identity."""

    reasons: list[str] = []
    query = _query_text(query_plan.primary_query)
    source_text = " ".join(
        [
            candidate.display_name,
            normalization.cleaned_title,
            normalization.casting_source,
            normalization.pricing_keyword,
        ]
    )
    catalog = _default_hot_wheels_catalog()
    catalog_match = catalog.match(
        f"{normalization.casting_source} {identity.casting or ''}"
    )
    possible_castings = catalog.possible_for_text(source_text)

    if not query or "unknown" in set(_TOKEN.findall(query)):
        reasons.append("pricing_query_missing_or_unknown")
        return PricingIdentityGateResult(
            status="insufficient_identity",
            pricing_allowed=False,
            error_code="INSUFFICIENT_IDENTITY",
            message="Product identity is not specific enough to price safely.",
            decision_reasons=tuple(reasons),
            possible_castings=possible_castings,
        )

    if identity.brand == "Hot Wheels":
        if catalog.entries and catalog_match is None and _is_make_only_casting(
            identity.casting or ""
        ):
            reasons.append("make_only_identity")
            return PricingIdentityGateResult(
                status="needs_casting_confirmation",
                pricing_allowed=False,
                error_code="NEEDS_CASTING_CONFIRMATION",
                message="Hot Wheels identity only contains brand/make; choose a more specific casting before pricing.",
                decision_reasons=tuple(reasons),
                possible_castings=possible_castings,
            )
        if catalog.entries and catalog_match is None and _is_overbroad_query(query):
            reasons.append("pricing_query_too_broad")
            return PricingIdentityGateResult(
                status="needs_casting_confirmation",
                pricing_allowed=False,
                error_code="NEEDS_CASTING_CONFIRMATION",
                message="Pricing query is too broad for automatic sold/active search.",
                decision_reasons=tuple(reasons),
                possible_castings=possible_castings,
            )

    if identity.brand not in _SUPPORTED_DIECAST_BRANDS:
        reasons.append("unsupported_or_missing_diecast_brand")
        return PricingIdentityGateResult(
            status="insufficient_identity",
            pricing_allowed=False,
            error_code="INSUFFICIENT_IDENTITY",
            message="Lens result lacks a supported diecast product brand.",
            decision_reasons=tuple(reasons),
            possible_castings=possible_castings,
        )

    if _has_category_taxonomy(source_text) and catalog_match is None:
        reasons.append("category_taxonomy_candidate")
        return PricingIdentityGateResult(
            status="insufficient_identity",
            pricing_allowed=False,
            error_code="INSUFFICIENT_IDENTITY",
            message="Lens returned a category or marketplace taxonomy page, not a specific product.",
            decision_reasons=tuple(reasons),
            possible_castings=possible_castings,
        )

    candidate_form_risk = _candidate_form_risk(source_text)
    if candidate_form_risk is not None:
        reasons.append(candidate_form_risk)
        return PricingIdentityGateResult(
            status="insufficient_identity",
            pricing_allowed=False,
            error_code="INSUFFICIENT_IDENTITY",
            message=(
                "Lens result appears to be a listing set, modified item, or "
                "description page rather than a single priceable product candidate."
            ),
            decision_reasons=tuple(reasons),
            possible_castings=possible_castings,
        )

    if identity.brand == "Unknown" and _contains_vehicle_make(identity.casting or ""):
        reasons.append("vehicle_identity_without_supported_brand")
        return PricingIdentityGateResult(
            status="insufficient_identity",
            pricing_allowed=False,
            error_code="INSUFFICIENT_IDENTITY",
            message="Vehicle-like Lens result lacks a supported product brand such as Hot Wheels.",
            decision_reasons=tuple(reasons),
            possible_castings=possible_castings,
        )

    if identity.rarity_variant in _HIGH_IMPACT_VARIANTS:
        support_count = _variant_support_count(identity.rarity_variant, candidates)
        if (
            support_count < 2
            and _field_confidence(identity, "rarity_variant")
            < _rarity_query_confidence_threshold(identity.rarity_variant)
        ):
            reasons.append(f"variant_{identity.rarity_variant.casefold().replace(' ', '_')}_unverified")

    return PricingIdentityGateResult(
        status="ready_for_pricing",
        pricing_allowed=True,
        error_code=None,
        message="Identity is complete enough for a single pricing query.",
        decision_reasons=tuple(reasons),
        possible_castings=possible_castings,
    )


@dataclass(frozen=True)
class DeterministicIdentityNormalizer:
    """Fast local identity normalizer for noisy Lens/page titles.

    This is intentionally deterministic: it creates the seam where an AI model
    can later refine identities, but it does not add a network call or own final
    valuation arithmetic.
    """

    adapter_id: str = "deterministic-identity-normalizer-v1"

    def normalize(self, candidate_name: str) -> IdentityNormalizationResult:
        raw = _CONTROL_CHARACTERS.sub(" ", candidate_name)
        cleaned_title = _clean_marketplace_wrappers(raw)
        casting_source = cleaned_title
        value = _PIPE_SUFFIX.sub("", cleaned_title)
        value = _PAREN_CONTENT.sub(" ", value)
        value = _BRACKET_CONTENT.sub(" ", value)
        value = _LISTING_INDEX.sub(" ", value)
        value = value.replace("&", " ")
        value = _PUNCTUATION.sub(" ", value)
        value = _WHITESPACE.sub(" ", value).strip().casefold()
        for phrase in _NOISE_PHRASES:
            value = value.replace(phrase, " ")
        raw_tokens = _TOKEN.findall(value)

        signals: list[str] = []
        warnings: list[str] = []
        tokens: list[str] = []
        for token in raw_tokens:
            if token in _NOISE_TOKENS and token not in _KEEP_BRAND_TOKENS:
                signals.append(f"removed_noise:{token}")
                continue
            if token.isdigit() and len(token) not in {2, 3, 4}:
                signals.append("removed_long_numeric_token")
                continue
            tokens.append(token)

        if not tokens:
            fallback = _WHITESPACE.sub(" ", raw).strip()[:_MAX_KEYWORD_CHARS]
            return IdentityNormalizationResult(
                provider_id=self.adapter_id,
                original_name=candidate_name,
                normalized_identity=fallback,
                pricing_keyword=fallback,
                confidence=0.2 if fallback else 0.0,
                cleaned_title=cleaned_title,
                casting_source=casting_source,
                signals=tuple(dict.fromkeys(signals)),
                warnings=("normalization_empty_fallback_to_raw",) if fallback else ("normalization_empty",),
            )

        tokens = _dedupe_adjacent_tokens(tokens)
        tokens = _remove_two_digit_year_duplicates(tokens)
        tokens = _bounded_identity_tokens(tokens)
        keyword = " ".join(tokens).strip()
        if not keyword:
            keyword = _WHITESPACE.sub(" ", candidate_name).strip()
            warnings.append("normalization_empty_fallback_to_raw")

        confidence = _normalization_confidence(
            raw_tokens=raw_tokens,
            tokens=tokens,
            signals=signals,
        )
        return IdentityNormalizationResult(
            provider_id=self.adapter_id,
            original_name=candidate_name,
            normalized_identity=keyword[:_MAX_KEYWORD_CHARS],
            pricing_keyword=keyword[:_MAX_KEYWORD_CHARS],
            confidence=confidence,
            cleaned_title=cleaned_title[:_MAX_KEYWORD_CHARS],
            casting_source=casting_source[:_MAX_KEYWORD_CHARS],
            signals=tuple(dict.fromkeys(signals))[:8],
            warnings=tuple(dict.fromkeys(warnings))[:6],
        )


@dataclass(frozen=True)
class RiskExplanationResult:
    provider_id: str
    summary: str
    flags: tuple[str, ...]


class RiskExplainerPort(Protocol):
    adapter_id: str

    def explain(
        self,
        *,
        flags: list[str],
        normalized_identity: str | None,
        evidence: list[PriceEvidence],
    ) -> RiskExplanationResult:
        """Explain pricing risk without changing valuation arithmetic."""
        ...


@dataclass(frozen=True)
class DeterministicRiskExplainer:
    adapter_id: str = "deterministic-risk-explainer-v1"

    def explain(
        self,
        *,
        flags: list[str],
        normalized_identity: str | None,
        evidence: list[PriceEvidence],
    ) -> RiskExplanationResult:
        unique_flags = tuple(dict.fromkeys(flags))[:8]
        has_sold = any(item.evidence_kind == "sold_transaction" for item in evidence)
        has_active = any(item.evidence_kind == "active_listing_proxy" for item in evidence)
        identity = normalized_identity or "selected candidate"
        if not evidence:
            summary = f"No pricing evidence was accepted for `{identity}`."
        elif has_sold:
            summary = f"Sold evidence is available for `{identity}`; deterministic sold-first valuation owns the price."
        elif has_active:
            summary = f"Only active asking evidence is available for `{identity}`; treat price as a proxy, not sold market value."
        else:
            summary = f"Pricing evidence for `{identity}` is incomplete."
        if "low_identity_confidence" in unique_flags:
            summary += " Identity confidence is low, so manually confirm the exact casting/version."
        return RiskExplanationResult(
            provider_id=self.adapter_id,
            summary=summary[:256],
            flags=unique_flags,
        )


def normalize_identity(candidate_name: str) -> IdentityNormalizationResult:
    return DeterministicIdentityNormalizer().normalize(candidate_name)


class OpenAIIdentityNormalizer:
    """OpenAI-compatible identity normalizer seam.

    This provider is deliberately narrow: it proposes a search-safe identity
    string only. It does not retrieve prices and does not perform valuation.
    """

    adapter_id = "openai-identity-normalizer-v1"
    endpoint = "https://api.openai.com/v1/responses"

    def __init__(
        self,
        *,
        api_key: str,
        model: str = "gpt-5.6",
        client: httpx.Client | None = None,
        timeout_seconds: float | None = 4.0,
        trace_store: AIInvocationTraceStore | None = None,
        pricing_store: ModelPricingStore | None = None,
        cost_calculator: AICostCalculator | None = None,
        prompt_id: str = "identity-normalizer",
        prompt_version: str = "v1",
        schema_version: str = "v1",
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._client = client or httpx.Client(timeout=timeout_seconds)
        self._timeout_seconds = timeout_seconds
        self._fallback = DeterministicIdentityNormalizer()
        self._trace_store = trace_store
        self._pricing_store = pricing_store
        self._cost_calculator = cost_calculator
        self._prompt_id = prompt_id
        self._prompt_version = prompt_version
        self._schema_version = schema_version

    def normalize(self, candidate_name: str) -> IdentityNormalizationResult:
        deterministic = self._fallback.normalize(candidate_name)
        started_at = _now()
        started = monotonic()
        usage: _UsageTokens | None = None
        try:
            response = self._client.post(
                self.endpoint,
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Content-Type": "application/json",
                },
                json=self._payload(
                    candidate_name=candidate_name,
                    deterministic=deterministic,
                ),
                timeout=self._timeout_seconds,
            )
            response.raise_for_status()
            response_payload = response.json()
            usage = _usage_tokens(response_payload)
            data = _json_object_from_text(_extract_response_text(response_payload))
            pricing_keyword = _bounded_identity_text(
                data.get("pricing_keyword"),
                fallback=deterministic.pricing_keyword,
            )
            normalized_identity = _bounded_identity_text(
                data.get("normalized_identity"),
                fallback=pricing_keyword,
            )
            confidence = _bounded_float(
                data.get("confidence"),
                default=deterministic.confidence,
            )
            warnings = _bounded_string_tuple(data.get("warnings"), limit=6, max_length=96)
            signals = (
                "model_backed_identity_normalization",
                *deterministic.signals[:5],
            )
            result = IdentityNormalizationResult(
                provider_id=self.adapter_id,
                original_name=candidate_name,
                normalized_identity=normalized_identity,
                pricing_keyword=pricing_keyword,
                confidence=confidence,
                cleaned_title=deterministic.cleaned_title,
                casting_source=deterministic.casting_source,
                signals=signals[:8],
                warnings=warnings,
            )
            self._record_trace(
                started_at=started_at,
                latency_ms=_elapsed_ms(started),
                status="success",
                output_parse_status="success",
                usage=usage,
                decision_changed=(
                    result.normalized_identity != deterministic.normalized_identity
                    or result.pricing_keyword != deterministic.pricing_keyword
                ),
                metadata={
                    "candidate_name_length": len(candidate_name),
                    "deterministic_confidence": deterministic.confidence,
                    "model_confidence": result.confidence,
                },
            )
            return result
        except httpx.TimeoutException as error:
            self._record_trace(
                started_at=started_at,
                latency_ms=_elapsed_ms(started),
                status="timeout",
                fallback_used=True,
                usage=usage,
                error_code="identity_provider_timeout",
                error_message=str(error),
            )
            raise
        except httpx.HTTPStatusError as error:
            self._record_trace(
                started_at=started_at,
                latency_ms=_elapsed_ms(started),
                status="provider_error",
                fallback_used=True,
                usage=usage,
                error_code="identity_provider_error",
                error_message=str(error),
            )
            raise
        except (json.JSONDecodeError, ValueError, TypeError) as error:
            self._record_trace(
                started_at=started_at,
                latency_ms=_elapsed_ms(started),
                status="parse_error",
                output_parse_status="parse_error",
                fallback_used=True,
                usage=usage,
                error_code="identity_provider_parse_error",
                error_message=str(error),
            )
            raise

    def _payload(
        self,
        *,
        candidate_name: str,
        deterministic: IdentityNormalizationResult,
    ) -> dict[str, Any]:
        prompt = {
            "task": "Normalize a noisy visual-search product title into a marketplace pricing query.",
            "rules": [
                "Return JSON only.",
                "Preserve exact Hot Wheels casting/version/year/series anchors when present.",
                "For supported diecast brands, preserve M2 Machines, Auto World, Matchbox, and Johnny Lightning brand anchors.",
                "If the deterministic baseline is generic or too short, reconstruct the pricing query from the input title instead of copying it.",
                "Do not collapse a vehicle to make-only queries like 'hot wheels datsun' or 'hot wheels bmw' when model/casting tokens are present.",
                "Keep price-critical series or retailer tokens such as Boulevard, Car Culture, Silver Series, RLC, Walmart Exclusive, Target Exclusive, and Kmart Exclusive.",
                "Remove marketplace suffixes, page labels, condition words, and generic listing words.",
                "Do not invent details that are not present in the input.",
                "Do not output prices or valuation advice.",
            ],
            "input_title": candidate_name,
            "deterministic_baseline": {
                "normalized_identity": deterministic.normalized_identity,
                "pricing_keyword": deterministic.pricing_keyword,
                "confidence": deterministic.confidence,
            },
            "output_schema": {
                "normalized_identity": "lowercase product identity string",
                "pricing_keyword": "lowercase marketplace search query",
                "confidence": "0.0 to 1.0",
                "warnings": "short string array",
            },
        }
        return {
            "model": self._model,
            "input": [
                {
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": json.dumps(prompt)},
                    ],
                }
            ],
            "max_output_tokens": 220,
        }

    def _record_trace(
        self,
        *,
        started_at: str,
        latency_ms: int,
        status: str,
        usage: _UsageTokens | None,
        output_parse_status: str | None = None,
        fallback_used: bool = False,
        decision_changed: bool = False,
        error_code: str | None = None,
        error_message: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        if self._trace_store is None:
            return
        context = current_ai_trace_context()
        reason_codes = context.routing_reason_codes or ("identity_provider_configured",)
        try:
            self._trace_store.record(
                AIInvocationTraceRecord(
                    call_id=str(uuid4()),
                    scan_id=context.scan_id,
                    operation_id=context.operation_id,
                    task_type="identity_normalization",
                    provider="openai",
                    effective_provider="openai",
                    model=self._model,
                    prompt_id=self._prompt_id,
                    prompt_version=self._prompt_version,
                    schema_version=self._schema_version,
                    routing_decision_id=context.routing_decision_id,
                    routing_reason_codes=reason_codes,
                    started_at=started_at,
                    completed_at=_now(),
                    latency_ms=latency_ms,
                    input_tokens=usage.input_tokens if usage is not None else None,
                    output_tokens=usage.output_tokens if usage is not None else None,
                    reasoning_tokens=(
                        usage.reasoning_tokens if usage is not None else None
                    ),
                    total_tokens=usage.total_tokens if usage is not None else None,
                    estimated_cost_usd=estimate_cost_from_pricing_store(
                        pricing_store=self._pricing_store,
                        cost_calculator=self._cost_calculator,
                        provider="openai",
                        model=self._model,
                        input_tokens=usage.input_tokens if usage is not None else None,
                        output_tokens=usage.output_tokens if usage is not None else None,
                        reasoning_tokens=(
                            usage.reasoning_tokens if usage is not None else None
                        ),
                    ),
                    usage_status="available" if usage is not None else "unavailable",
                    status=status,
                    fallback_used=fallback_used,
                    output_parse_status=output_parse_status,
                    decision_changed=decision_changed,
                    valuation_recalculated=False,
                    error_code=error_code,
                    error_message=error_message,
                    metadata=metadata,
                )
            )
        except Exception:
            return


def explain_pricing_risk(
    *,
    flags: list[str],
    normalized_identity: str | None,
    evidence: list[PriceEvidence],
) -> RiskExplanationResult:
    return DeterministicRiskExplainer().explain(
        flags=flags,
        normalized_identity=normalized_identity,
        evidence=evidence,
    )


def _extract_response_text(payload: dict[str, Any]) -> str:
    direct = payload.get("output_text")
    if isinstance(direct, str) and direct.strip():
        return direct
    texts: list[str] = []
    for output in payload.get("output", []):
        if not isinstance(output, dict):
            continue
        for content in output.get("content", []):
            if not isinstance(content, dict):
                continue
            text = content.get("text")
            if isinstance(text, str):
                texts.append(text)
    return "\n".join(texts)


def _json_object_from_text(text: str) -> dict[str, Any]:
    raw = text.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        raw = raw.removeprefix("json").strip()
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        start = raw.find("{")
        end = raw.rfind("}")
        if start < 0 or end <= start:
            raise
        value = json.loads(raw[start : end + 1])
    if not isinstance(value, dict):
        raise ValueError("Identity normalizer response JSON must be an object.")
    return value


def _bounded_identity_text(value: object, *, fallback: str) -> str:
    if not isinstance(value, str) or not value.strip():
        return fallback
    cleaned = _CONTROL_CHARACTERS.sub(" ", value)
    cleaned = _WHITESPACE.sub(" ", cleaned).strip().casefold()
    return cleaned[:_MAX_KEYWORD_CHARS] or fallback


def _bounded_float(value: object, *, default: float) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return default
    return min(max(parsed, 0.0), 1.0)


def _bounded_string_tuple(
    value: object,
    *,
    limit: int,
    max_length: int,
) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    items: list[str] = []
    for item in value[:limit]:
        if isinstance(item, str) and item.strip():
            items.append(item.strip()[:max_length])
    return tuple(items)


def _clean_marketplace_wrappers(value: str) -> str:
    cleaned = _CONTROL_CHARACTERS.sub(" ", value)
    cleaned = _WHITESPACE.sub(" ", cleaned).strip()
    previous = None
    while previous != cleaned:
        previous = cleaned
        cleaned = _MARKETPLACE_PREFIX_NOISE.sub("", cleaned).strip()
    cleaned = _PAGE_CATEGORY_SUFFIX_NOISE.sub("", cleaned).strip()
    cleaned = _PIPE_SUFFIX.sub("", cleaned).strip()
    cleaned = re.sub(
        r"\s+(?:ford|chevrolet|chevy|dodge|datsun|nissan|toyota|honda)?\s*"
        r"contemporary\s+manufacture\s+diecast\s+"
        r"(?:cars|trucks|vehicles)(?:\s*,?\s*(?:trucks|vans|vehicles))*"
        r"(?:\s+for\s+sale)?\s*$",
        "",
        cleaned,
        flags=re.IGNORECASE,
    ).strip()
    cleaned = re.sub(
        r"\s+diecast\s+(?:cars|trucks|vehicles)(?:\s*,?\s*(?:trucks|vans|vehicles))*"
        r"(?:\s+for\s+sale)?\s*$",
        "",
        cleaned,
        flags=re.IGNORECASE,
    ).strip()
    cleaned = re.sub(
        r"\s+collection\s+updated\s+\d{1,2}/\d{1,2}/\d{2,4}\s*$",
        "",
        cleaned,
        flags=re.IGNORECASE,
    ).strip()
    return _WHITESPACE.sub(" ", cleaned).strip()


def _dedupe_adjacent_tokens(tokens: list[str]) -> list[str]:
    deduped: list[str] = []
    for token in tokens:
        if deduped and deduped[-1] == token:
            continue
        deduped.append(token)
    return deduped


def _remove_two_digit_year_duplicates(tokens: list[str]) -> list[str]:
    four_digit_years = {
        token[-2:]
        for token in tokens
        if token.isdigit() and len(token) == 4 and 1900 <= int(token) <= 2035
    }
    if not four_digit_years:
        return tokens
    cleaned: list[str] = []
    for token in tokens:
        if token.isdigit() and len(token) == 2 and token in four_digit_years:
            continue
        cleaned.append(token)
    return cleaned


def _bounded_identity_tokens(tokens: list[str]) -> list[str]:
    hot_wheels_start = -1
    if tokens[:2] == ["hot", "wheels"]:
        hot_wheels_start = 0
    elif "hot" in tokens and "wheels" in tokens:
        for index in range(0, len(tokens) - 1):
            if tokens[index : index + 2] == ["hot", "wheels"]:
                hot_wheels_start = index
                break
    elif (
        len(tokens) >= 3
        and tokens[0].isdigit()
        and len(tokens[0]) == 4
        and tokens[1:3] == ["hot", "wheels"]
    ):
        hot_wheels_start = 1

    if hot_wheels_start >= 0:
        core_start = hot_wheels_start
        if (
            hot_wheels_start > 0
            and tokens[hot_wheels_start - 1].isdigit()
            and len(tokens[hot_wheels_start - 1]) == 4
        ):
            core_start = hot_wheels_start - 1
        core = tokens[core_start : hot_wheels_start + 2]
        for token in tokens[hot_wheels_start + 2 :]:
            if token in {"scale", "collector", "series", "mainline"}:
                continue
            core.append(token)
            if len(core) >= 14:
                break
        return core
    if tokens[:2] == ["johnny", "lightning"]:
        return tokens[:7]
    return tokens[:8]


def _normalization_confidence(
    *,
    raw_tokens: list[str],
    tokens: list[str],
    signals: list[str],
) -> float:
    if not raw_tokens or not tokens:
        return 0.0
    retained_ratio = len(tokens) / max(1, len(raw_tokens))
    brand_bonus = 0.18 if tokens[:2] == ["hot", "wheels"] else 0.0
    cleanup_penalty = min(0.25, len(signals) * 0.03)
    return round(max(0.2, min(1.0, 0.55 + retained_ratio * 0.35 + brand_bonus - cleanup_penalty)), 4)


def _detect_brand(tokens: list[str]) -> str:
    if "hot" in tokens and "wheels" in tokens:
        return "Hot Wheels"
    if "m2" in tokens and "machines" in tokens:
        return "M2 Machines"
    if "auto" in tokens and "world" in tokens:
        return "Auto World"
    if "matchbox" in tokens:
        return "Matchbox"
    if "johnny" in tokens and "lightning" in tokens:
        return "Johnny Lightning"
    return "Unknown"


def _detect_release_year(tokens: list[str]) -> int | None:
    for token in tokens:
        if not (token.isdigit() and len(token) == 4):
            continue
        year = int(token)
        if 1968 <= year <= 2035:
            return year
    return None


def _detect_rarity(text: str) -> str | None:
    for label, pattern in _RARITY_PATTERNS:
        if pattern.search(text):
            return label
    return None


def _detect_color(tokens: list[str]) -> str | None:
    for token in tokens:
        if token in _COLOR_TOKENS:
            return "Gray" if token == "grey" else token.title()
    return None


def _detect_series(text: str) -> str | None:
    for label, pattern in _SERIES_PATTERNS:
        if pattern.search(text):
            return label
    return None


def _detect_retailer_exclusive(text: str) -> str | None:
    for label, pattern in _RETAILER_EXCLUSIVE_PATTERNS:
        if pattern.search(text):
            return label
    return None


def _looks_carded(text: str) -> bool:
    return bool(
        re.search(r"\b(?:carded|moc|nip|blister|on\s+card)\b", text, re.IGNORECASE)
    )


def _detect_identifiers(text: str) -> list[str]:
    identifiers: list[str] = []
    for match in re.finditer(r"#\s*([a-z0-9][a-z0-9\-]{0,16})", text, re.IGNORECASE):
        identifiers.append(f"#{match.group(1)}")
    for match in re.finditer(r"\b(\d{1,3}/\d{1,3})\b", text):
        identifiers.append(match.group(1))
    return list(dict.fromkeys(identifiers))[:12]


def _derive_casting(
    casting_source: str,
    *,
    brand: str,
    release_year: int | None,
) -> str:
    source = _PAREN_CONTENT.sub(" ", casting_source)
    source = _BRACKET_CONTENT.sub(" ", source)
    source = source.casefold()
    source = re.sub(
        r"\bhot\s+wheels\s+boulevard\s+#?\s*\d{1,4}\s+",
        "hot wheels ",
        source,
    )
    if re.search(r"\bt\s*[- ]?\s*hunt\b", source):
        source = re.sub(r"\b\d{1,3}\s*/\s*(\d{1,3})\b", r"\1", source)
    else:
        source = _UNHASHED_LISTING_INDEX.sub(" ", source)
    for phrase in _NOISE_PHRASES:
        source = source.replace(phrase, " ")
    tokens = _TOKEN.findall(source)
    tokens = _remove_two_digit_year_duplicates(tokens)
    drop = set()
    drop.update(_brand_tokens(brand))
    if release_year is not None:
        drop.add(str(release_year))
    drop.update(
        {
            "card",
            "premium",
            "mainline",
            "super",
            "treasure",
            "hunt",
            "sth",
            "carded",
            "moc",
            "nip",
            "diecast",
            "cast",
            "model",
            "new",
            "number",
            "collector",
            "series",
            "scale",
            "unopened",
            "htf",
            "vhtf",
            "anniversary",
            "protector",
            "protected",
            "rare",
            "stars",
            "stripes",
            "w",
            "with",
            "vehicle",
        }
    )
    drop.update(_COLOR_TOKENS)
    core: list[str] = []
    for index, token in enumerate(tokens):
        previous = tokens[index - 1] if index > 0 else ""
        next_token = tokens[index + 1] if index + 1 < len(tokens) else ""
        if token == "fast" and next_token == "furious":
            continue
        if token == "furious" and previous == "fast":
            continue
        if token == "super" and next_token == "pursuit":
            core.append(token)
            continue
        if token in drop:
            continue
        if token.isdigit() and len(token) == 1 and previous not in {"gruppo", "mk"}:
            continue
        core.append(token)
    if not core:
        return ""
    return _format_casting(" ".join(core[:10]))


def _brand_tokens(brand: str) -> set[str]:
    return set(_TOKEN.findall(_query_text(brand)))


def _format_casting(value: str) -> str:
    acronym_overrides = {
        "brz": "BRZ",
        "f": "F",
        "hcj96": "HCJ96",
        "hw": "HW",
        "kitt": "KITT",
        "usa": "USA",
        "vw": "VW",
        "xl": "XL",
    }
    formatted: list[str] = []
    for token in _TOKEN.findall(value):
        formatted.append(acronym_overrides.get(token.casefold(), token.title()))
    return " ".join(formatted)


def _identifier_is_pricing_relevant(
    *,
    identity: ProductIdentity,
    identifier: str,
) -> bool:
    if (
        identity.series == "Boulevard"
        and re.fullmatch(r"#\d{1,4}", identifier.strip())
    ):
        return False
    if (
        identifier == "2/5"
        and "camaro offroad" in (identity.casting or "").casefold()
    ):
        return False
    return True


def _field_confidence(identity: ProductIdentity, field: str) -> float:
    value = (identity.field_confidence or {}).get(field)
    if isinstance(value, bool):
        return 1.0 if value else 0.0
    if isinstance(value, (int, float)):
        return float(value)
    return 0.0


def _rarity_query_confidence_threshold(rarity_variant: str) -> float:
    if rarity_variant == "Super Treasure Hunt":
        return 0.85
    if rarity_variant == "Treasure Hunt":
        return 0.7
    if rarity_variant == "Premium":
        return 0.6
    return 0.75


def _rarity_field_confidence(
    *,
    rarity_variant: str,
    text: str,
    candidate_confidence: float,
) -> float:
    bounded_candidate_confidence = max(0.0, min(1.0, candidate_confidence))
    normalized = _query_text(text)
    confidence = min(0.82, bounded_candidate_confidence)
    if rarity_variant == "Premium":
        if re.search(r"\bpremium\b", normalized):
            confidence = max(confidence, 0.68)
        if re.search(
            r"\b(?:car\s+culture|boulevard|world\s+tour|deutschland\s+design)\b",
            normalized,
        ):
            confidence = max(confidence, 0.72)
    elif rarity_variant == "Treasure Hunt":
        if re.search(r"\btreasure\s+hunt\b", normalized):
            confidence = max(confidence, 0.78)
        elif re.search(r"\bt\s*hunt\b", normalized):
            confidence = max(confidence, 0.66)
    elif rarity_variant == "Super Treasure Hunt":
        if re.search(r"\bsuper\s+treasure\s+hunt\b", normalized):
            confidence = max(confidence, 0.78)
            if bounded_candidate_confidence >= 0.75:
                confidence = max(confidence, 0.86)
        if re.search(r"\bsth\b", normalized):
            confidence = max(confidence, 0.72)
    elif rarity_variant in {"Chase", "RLC"} and re.search(
        rf"\b{re.escape(rarity_variant.casefold())}\b",
        normalized,
    ):
        confidence = max(confidence, 0.72)
    return round(min(0.95, confidence), 4)


def _color_field_confidence(
    *,
    color: str,
    text: str,
    candidate_confidence: float,
    rarity_variant: str | None,
) -> float:
    bounded_candidate_confidence = max(0.0, min(1.0, candidate_confidence))
    confidence = min(0.68, bounded_candidate_confidence)
    if rarity_variant in {"Super Treasure Hunt", "Treasure Hunt", "Chase", "RLC"}:
        return round(confidence, 4)
    normalized = _query_text(text)
    if re.search(rf"\b{re.escape(color.casefold())}\b", normalized):
        confidence = max(confidence, 0.66)
    return round(min(0.82, confidence), 4)


def _color_is_primary_query_safe(identity: ProductIdentity) -> bool:
    if not identity.color:
        return False
    if identity.series and _anchor_tokens_subset(identity.color, identity.series):
        return False
    if identity.rarity_variant in {"Super Treasure Hunt", "Treasure Hunt", "Chase", "RLC"}:
        return False
    if _field_confidence(identity, "color") >= 0.65:
        return True
    return bool(identity.series or identity.retailer_exclusive)


def _append_primary_anchor(
    primary_optional_anchors: list[str],
    anchor: str | None,
    *,
    base_identity_text: str,
) -> None:
    if not anchor:
        return
    if _anchor_tokens_subset(anchor, base_identity_text):
        return
    primary_optional_anchors.append(anchor)


def _anchor_tokens_subset(anchor: str, text: str) -> bool:
    anchor_tokens = set(_TOKEN.findall(_query_text(anchor)))
    if not anchor_tokens:
        return True
    text_tokens = set(_TOKEN.findall(_query_text(text)))
    return anchor_tokens.issubset(text_tokens)


def _has_category_taxonomy(text: str) -> bool:
    lowered = _query_text(text)
    return any(phrase in lowered for phrase in _CATEGORY_TAXONOMY_PHRASES)


def _candidate_form_risk(text: str) -> str | None:
    for reason, pattern in _CANDIDATE_FORM_RISK_PATTERNS:
        if pattern.search(text):
            return reason
    return None


def _contains_vehicle_make(text: str) -> bool:
    tokens = set(_TOKEN.findall(_query_text(text)))
    return bool(tokens & _MAKE_ONLY_TOKENS)


def _is_make_only_casting(casting: str) -> bool:
    tokens = [
        token
        for token in _TOKEN.findall(_query_text(casting))
        if token not in {"hot", "wheels"}
    ]
    if not tokens:
        return True
    if len(tokens) == 1 and tokens[0] in _MAKE_ONLY_TOKENS:
        return True
    return all(token in _MAKE_ONLY_TOKENS for token in tokens)


def _is_overbroad_query(query: str) -> bool:
    tokens = [
        token
        for token in _TOKEN.findall(_query_text(query))
        if token not in {"hot", "wheels"}
    ]
    if len(tokens) <= 1:
        return True
    return all(token in _MAKE_ONLY_TOKENS for token in tokens)


def _variant_support_count(
    rarity_variant: str,
    candidates: list[Candidate] | tuple[Candidate, ...],
) -> int:
    if not candidates:
        return 0
    pattern = dict(_RARITY_PATTERNS).get(rarity_variant)
    if pattern is None:
        return 0
    return sum(1 for candidate in candidates if pattern.search(candidate.display_name))


def _should_canonicalize_casting(
    *,
    derived_casting: str,
    catalog_match: CastingCatalogMatch,
) -> bool:
    derived_tokens = set(_TOKEN.findall(_query_text(derived_casting)))
    canonical_tokens = set(_TOKEN.findall(_query_text(catalog_match.canonical_casting)))
    alias_tokens = set(_TOKEN.findall(_query_text(catalog_match.matched_alias)))
    if not derived_tokens:
        return True
    if _is_make_only_casting(derived_casting):
        return True
    comparable_catalog_tokens = canonical_tokens | alias_tokens
    extra_tokens = derived_tokens - comparable_catalog_tokens
    return not extra_tokens


def _dedupe_terms(values: list[str]) -> list[str]:
    terms: list[str] = []
    seen: set[str] = set()
    for value in values:
        cleaned = _WHITESPACE.sub(" ", value).strip()
        if not cleaned:
            continue
        key = cleaned.casefold()
        if key in seen:
            continue
        seen.add(key)
        terms.append(cleaned)
    return terms


def _excluded_terms_for_identity(identity: ProductIdentity) -> list[str]:
    excluded = list(_DEFAULT_EXCLUDED_TERMS)
    casting_tokens = set(_TOKEN.findall((identity.casting or "").casefold()))
    if "custom" in casting_tokens:
        excluded = [term for term in excluded if term != "custom"]
    return excluded


def _fallback_queries(
    *,
    identity: ProductIdentity,
    optional_anchors: list[str],
) -> list[str]:
    base = _dedupe_terms([identity.brand, identity.casting or identity.model_name or ""])
    if not base:
        return []
    fallbacks: list[str] = []
    if identity.color:
        fallbacks.append(" ".join(_dedupe_terms([*base, identity.color])))
    if identity.release_year:
        fallbacks.append(" ".join(_dedupe_terms([*base, str(identity.release_year)])))
    if optional_anchors:
        fallbacks.append(" ".join(_dedupe_terms([*base, *optional_anchors[:2]])))
    fallbacks.append(" ".join(base))
    return list(dict.fromkeys(query for query in fallbacks if query))[:5]


def _query_text(value: str) -> str:
    return _WHITESPACE.sub(" ", value.replace("&", " ")).strip().casefold()


@dataclass(frozen=True)
class _UsageTokens:
    input_tokens: int | None
    output_tokens: int | None
    reasoning_tokens: int | None
    total_tokens: int | None


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _elapsed_ms(started: float) -> int:
    return max(0, int((monotonic() - started) * 1000))


def _usage_tokens(payload: dict[str, Any]) -> _UsageTokens | None:
    usage = payload.get("usage")
    if not isinstance(usage, dict):
        return None
    input_tokens = _int_or_none(
        usage.get("input_tokens", usage.get("prompt_tokens"))
    )
    output_tokens = _int_or_none(
        usage.get("output_tokens", usage.get("completion_tokens"))
    )
    total_tokens = _int_or_none(usage.get("total_tokens"))
    output_details = usage.get("output_tokens_details")
    completion_details = usage.get("completion_tokens_details")
    reasoning_tokens = None
    if isinstance(output_details, dict):
        reasoning_tokens = _int_or_none(output_details.get("reasoning_tokens"))
    if reasoning_tokens is None and isinstance(completion_details, dict):
        reasoning_tokens = _int_or_none(completion_details.get("reasoning_tokens"))
    if all(value is None for value in (input_tokens, output_tokens, total_tokens)):
        return None
    return _UsageTokens(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        reasoning_tokens=reasoning_tokens,
        total_tokens=total_tokens,
    )


def _int_or_none(value: object) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return None
