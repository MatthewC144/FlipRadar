from __future__ import annotations

import re


_EXCLUDED_TITLE_TERMS_V1 = re.compile(
    r"\b(?:bundle|case|custom|decal|display|loose|lot|protector|replacement)\b",
    re.IGNORECASE,
)
_TITLE_FORM_PATTERNS_V2 = {
    "lot": re.compile(r"\blot\b", re.IGNORECASE),
    "set_or_case": re.compile(
        r"\b(?:complete\s+set|factory\s+sealed|sealed\s+case|case\s+of|set\s+of)\b",
        re.IGNORECASE,
    ),
    "multipack": re.compile(
        r"\b[2-9](?:[ -](?:car|vehicle))?[ -]?(?:pk|pack)\b",
        re.IGNORECASE,
    ),
    "pick_choose": re.compile(
        r"\b(?:pick|choose)\s+your\b",
        re.IGNORECASE,
    ),
    "rare_variant": re.compile(
        r"\b(?:super\s+treasure\s+hunt|treasure\s+hunt|sth|t[-\s]?hunt)\b",
        re.IGNORECASE,
    ),
    "retailer_exclusive": re.compile(
        r"\b(?:red\s+edition|target\s+exclusive|target\s+red|convention)\b",
        re.IGNORECASE,
    ),
}


def is_excluded_sold_title_v1(title: str | None) -> bool:
    """Return whether a sold title is ineligible under historical policy v1."""
    return bool(title and _EXCLUDED_TITLE_TERMS_V1.search(title))


def is_excluded_sold_title(
    title: str | None,
    *,
    candidate_name: str | None = None,
) -> bool:
    """Return whether a listing title is ineligible under title policy v2.

    The helper is intentionally outside provider adapters and valuation
    arithmetic. It describes listing-form eligibility; callers decide whether
    that eligibility is used for evidence rejection or valuation filtering.
    """
    title_forms = _title_forms_v2(title)
    if not title_forms:
        return False
    candidate_forms = _title_forms_v2(candidate_name)
    return bool(title_forms - candidate_forms)


def _title_forms_v2(value: str | None) -> set[str]:
    if not value:
        return set()
    return {
        form
        for form, pattern in _TITLE_FORM_PATTERNS_V2.items()
        if pattern.search(value)
    }
