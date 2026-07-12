from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Protocol

from flipradar_contracts import Money, PriceEvidence, ValuationResult


_CENT = Decimal("0.01")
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
    """Return whether a sold title is ineligible under title policy v2."""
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


@dataclass(frozen=True)
class SoldValuationConfig:
    policy_version: str = "sold-transaction-v1"
    seller_fee_rate: Decimal = Decimal("0.15")
    seller_fixed_fee: Decimal = Decimal("0.30")
    outbound_shipping: Decimal = Decimal("6.00")
    inbound_shipping: Decimal = Decimal("6.00")
    purchase_tax_rate: Decimal = Decimal("0.08")
    buyer_fee_rate: Decimal = Decimal("0.00")
    target_profit_fixed: Decimal = Decimal("10.00")
    target_profit_rate: Decimal = Decimal("0.20")
    identity_match_threshold: Decimal = Decimal("0.75")
    overall_confidence_cap: Decimal = Decimal("0.90")
    minimum_references: int = 3


@dataclass(frozen=True)
class ActiveListingProxyValuationConfig:
    policy_version: str = "active-asking-proxy-v1"
    seller_fee_rate: Decimal = Decimal("0.15")
    seller_fixed_fee: Decimal = Decimal("0.30")
    outbound_shipping: Decimal = Decimal("6.00")
    inbound_shipping: Decimal = Decimal("6.00")
    purchase_tax_rate: Decimal = Decimal("0.08")
    buyer_fee_rate: Decimal = Decimal("0.00")
    target_profit_fixed: Decimal = Decimal("10.00")
    target_profit_rate: Decimal = Decimal("0.20")
    proxy_haircut_rate: Decimal = Decimal("0.20")
    identity_match_threshold: Decimal = Decimal("0.75")
    overall_confidence_cap: Decimal = Decimal("0.75")
    minimum_references: int = 3


class ValuationPolicy(Protocol):
    def evaluate(
        self,
        evidence: list[PriceEvidence],
        *,
        identification_confidence: float,
        contemplated_bid: Money | None,
    ) -> ValuationResult: ...


class InsufficientSoldEvidenceError(RuntimeError):
    code = "INSUFFICIENT_SOLD_REFERENCES"


class InsufficientActiveListingEvidenceError(RuntimeError):
    code = "INSUFFICIENT_ACTIVE_LISTING_REFERENCES"


class SoldTransactionValuationPolicy:
    def __init__(self, config: SoldValuationConfig | None = None) -> None:
        self.config = config or SoldValuationConfig()

    def evaluate(
        self,
        evidence: list[PriceEvidence],
        *,
        identification_confidence: float,
        contemplated_bid: Money | None,
    ) -> ValuationResult:
        eligible = [item for item in evidence if self._eligible(item)]
        if len(eligible) < self.config.minimum_references:
            raise InsufficientSoldEvidenceError(
                "Fewer than three eligible sold references remain after quality filters."
            )

        values = [Decimal(item.amount.amount) for item in eligible]
        filtered_values = self._remove_outliers(values)
        if len(filtered_values) < self.config.minimum_references:
            raise InsufficientSoldEvidenceError(
                "Fewer than three sold references remain after outlier filtering."
            )

        lower = _quantile(filtered_values, Decimal("0.25"))
        center = _quantile(filtered_values, Decimal("0.50"))
        upper = _quantile(filtered_values, Decimal("0.75"))
        iqr = upper - lower

        sale_fees = (
            center * self.config.seller_fee_rate
            + self.config.seller_fixed_fee
        )
        net_sale_proceeds = (
            center - sale_fees - self.config.outbound_shipping
        )
        target_profit = max(
            self.config.target_profit_fixed,
            center * self.config.target_profit_rate,
        )
        acquisition_multiplier = (
            Decimal("1")
            + self.config.purchase_tax_rate
            + self.config.buyer_fee_rate
        )
        max_bid = max(
            Decimal("0"),
            (
                net_sale_proceeds
                - self.config.inbound_shipping
                - target_profit
            )
            / acquisition_multiplier,
        )

        estimated_net_profit: Money | None = None
        if contemplated_bid is not None:
            bid = Decimal(contemplated_bid.amount)
            acquisition_cost = (
                bid * acquisition_multiplier + self.config.inbound_shipping
            )
            estimated_net_profit = _money(
                net_sale_proceeds - acquisition_cost
            )

        count_score = min(
            Decimal(len(filtered_values)) / Decimal("10"),
            Decimal("1"),
        )
        dispersion_score = _clamp(
            Decimal("1") - iqr / max(center, _CENT)
        )
        match_score = sum(
            Decimal(str(item.identity_match)) for item in eligible
        ) / Decimal(len(eligible))
        reference_score = (
            Decimal("0.40") * count_score
            + Decimal("0.40") * dispersion_score
            + Decimal("0.20") * match_score
        )
        freshness_score = sum(
            self._freshness(item) for item in eligible
        ) / Decimal(len(eligible))
        raw_confidence = (
            Decimal("0.50") * Decimal(str(identification_confidence))
            + Decimal("0.40") * reference_score
            + Decimal("0.10") * freshness_score
        )
        overall_confidence = min(
            _clamp(raw_confidence),
            self.config.overall_confidence_cap,
        )

        return ValuationResult(
            evidence_kind="sold_transaction",
            primary_basis="sold_item_price",
            primary_interval={
                "lower": _money(lower),
                "center": _money(center),
                "upper": _money(upper),
                "sample_count": len(filtered_values),
            },
            estimated_net_profit=estimated_net_profit,
            max_bid=_money(max_bid),
            overall_confidence=float(
                overall_confidence.quantize(Decimal("0.0001"))
            ),
            policy_version=self.config.policy_version,
            effective_parameters={
                "seller_fee_rate": str(self.config.seller_fee_rate),
                "seller_fixed_fee": str(self.config.seller_fixed_fee),
                "outbound_shipping": str(self.config.outbound_shipping),
                "inbound_shipping": str(self.config.inbound_shipping),
                "purchase_tax_rate": str(self.config.purchase_tax_rate),
                "buyer_fee_rate": str(self.config.buyer_fee_rate),
                "target_profit_fixed": str(self.config.target_profit_fixed),
                "target_profit_rate": str(self.config.target_profit_rate),
                "sold_haircut_rate": "0.00",
                "identity_match_threshold": str(
                    self.config.identity_match_threshold
                ),
                "overall_confidence_cap": str(
                    self.config.overall_confidence_cap
                ),
                "input_evidence_count": len(evidence),
                "eligible_evidence_count": len(eligible),
                "outlier_filtered_count": len(filtered_values),
                "title_filter_version": "sold-title-v2",
                "statistic_policy_version": "linear-quantile-tukey-v1",
            },
            not_sold_history=False,
        )

    def _eligible(self, item: PriceEvidence) -> bool:
        try:
            amount = Decimal(item.amount.amount)
            identity_match = Decimal(str(item.identity_match))
            datetime.fromisoformat(str(item.sold_at).replace("Z", "+00:00"))
        except (InvalidOperation, TypeError, ValueError):
            return False
        if (
            item.evidence_kind != "sold_transaction"
            or item.price_basis != "sold_item_price"
            or item.amount.currency != "USD"
            or item.sold_at is None
            or amount <= 0
            or identity_match < self.config.identity_match_threshold
        ):
            return False
        return not is_excluded_sold_title(item.source_title)

    def _remove_outliers(self, values: list[Decimal]) -> list[Decimal]:
        ordered = sorted(values)
        if len(ordered) <= 3:
            return ordered
        q1 = _quantile(ordered, Decimal("0.25"))
        q3 = _quantile(ordered, Decimal("0.75"))
        iqr = q3 - q1
        lower_fence = q1 - Decimal("1.5") * iqr
        upper_fence = q3 + Decimal("1.5") * iqr
        return [
            value
            for value in ordered
            if lower_fence <= value <= upper_fence
        ]

    @staticmethod
    def _freshness(item: PriceEvidence) -> Decimal:
        try:
            sold_at = datetime.fromisoformat(
                str(item.sold_at).replace("Z", "+00:00")
            )
            retrieved_at = datetime.fromisoformat(
                item.retrieved_at.replace("Z", "+00:00")
            )
        except (TypeError, ValueError):
            return Decimal("0")
        age_days = max(
            Decimal("0"),
            Decimal(str((retrieved_at - sold_at).total_seconds()))
            / Decimal("86400"),
        )
        return Decimal("1") if age_days <= Decimal("30") else Decimal("0")


class ActiveListingProxyValuationPolicy:
    def __init__(
        self,
        config: ActiveListingProxyValuationConfig | None = None,
    ) -> None:
        self.config = config or ActiveListingProxyValuationConfig()

    def evaluate(
        self,
        evidence: list[PriceEvidence],
        *,
        identification_confidence: float,
        contemplated_bid: Money | None,
    ) -> ValuationResult:
        eligible = [item for item in evidence if self._eligible(item)]
        if len(eligible) < self.config.minimum_references:
            raise InsufficientActiveListingEvidenceError(
                "Fewer than three eligible active asking references remain after quality filters."
            )

        values = [Decimal(item.amount.amount) for item in eligible]
        filtered_values = self._remove_outliers(values)
        if len(filtered_values) < self.config.minimum_references:
            raise InsufficientActiveListingEvidenceError(
                "Fewer than three active asking references remain after outlier filtering."
            )

        lower = _quantile(filtered_values, Decimal("0.25"))
        center = _quantile(filtered_values, Decimal("0.50"))
        upper = _quantile(filtered_values, Decimal("0.75"))
        iqr = upper - lower
        risk_adjusted_resale_proxy = (
            center * (Decimal("1") - self.config.proxy_haircut_rate)
        )

        sale_fees = (
            risk_adjusted_resale_proxy * self.config.seller_fee_rate
            + self.config.seller_fixed_fee
        )
        net_sale_proceeds = (
            risk_adjusted_resale_proxy
            - sale_fees
            - self.config.outbound_shipping
        )
        target_profit = max(
            self.config.target_profit_fixed,
            risk_adjusted_resale_proxy * self.config.target_profit_rate,
        )
        acquisition_multiplier = (
            Decimal("1")
            + self.config.purchase_tax_rate
            + self.config.buyer_fee_rate
        )
        max_bid = max(
            Decimal("0"),
            (
                net_sale_proceeds
                - self.config.inbound_shipping
                - target_profit
            )
            / acquisition_multiplier,
        )

        estimated_net_profit: Money | None = None
        if contemplated_bid is not None:
            bid = Decimal(contemplated_bid.amount)
            acquisition_cost = (
                bid * acquisition_multiplier + self.config.inbound_shipping
            )
            estimated_net_profit = _money(
                net_sale_proceeds - acquisition_cost
            )

        count_score = min(
            Decimal(len(filtered_values)) / Decimal("10"),
            Decimal("1"),
        )
        dispersion_score = _clamp(
            Decimal("1") - iqr / max(center, _CENT)
        )
        match_score = sum(
            Decimal(str(item.identity_match)) for item in eligible
        ) / Decimal(len(eligible))
        reference_score = (
            Decimal("0.40") * count_score
            + Decimal("0.40") * dispersion_score
            + Decimal("0.20") * match_score
        )
        freshness_score = Decimal("1")
        raw_confidence = (
            Decimal("0.50") * Decimal(str(identification_confidence))
            + Decimal("0.40") * reference_score
            + Decimal("0.10") * freshness_score
        )
        overall_confidence = min(
            _clamp(raw_confidence),
            self.config.overall_confidence_cap,
        )

        return ValuationResult(
            evidence_kind="active_listing_proxy",
            primary_basis="active_asking",
            primary_interval={
                "lower": _money(lower),
                "center": _money(center),
                "upper": _money(upper),
                "sample_count": len(filtered_values),
            },
            estimated_net_profit=estimated_net_profit,
            max_bid=_money(max_bid),
            overall_confidence=float(
                overall_confidence.quantize(Decimal("0.0001"))
            ),
            policy_version=self.config.policy_version,
            effective_parameters={
                "seller_fee_rate": str(self.config.seller_fee_rate),
                "seller_fixed_fee": str(self.config.seller_fixed_fee),
                "outbound_shipping": str(self.config.outbound_shipping),
                "inbound_shipping": str(self.config.inbound_shipping),
                "purchase_tax_rate": str(self.config.purchase_tax_rate),
                "buyer_fee_rate": str(self.config.buyer_fee_rate),
                "target_profit_fixed": str(self.config.target_profit_fixed),
                "target_profit_rate": str(self.config.target_profit_rate),
                "proxy_haircut_rate": str(self.config.proxy_haircut_rate),
                "identity_match_threshold": str(
                    self.config.identity_match_threshold
                ),
                "overall_confidence_cap": str(
                    self.config.overall_confidence_cap
                ),
                "input_evidence_count": len(evidence),
                "eligible_active_asking_count": len(eligible),
                "outlier_filtered_count": len(filtered_values),
                "statistic_policy_version": "linear-quantile-tukey-v1",
            },
            not_sold_history=True,
        )

    def _eligible(self, item: PriceEvidence) -> bool:
        try:
            amount = Decimal(item.amount.amount)
            identity_match = Decimal(str(item.identity_match))
            datetime.fromisoformat(item.retrieved_at.replace("Z", "+00:00"))
        except (InvalidOperation, TypeError, ValueError):
            return False
        return (
            item.evidence_kind == "active_listing_proxy"
            and item.price_basis == "active_asking"
            and item.amount.currency == "USD"
            and amount > 0
            and identity_match >= self.config.identity_match_threshold
            and not is_excluded_sold_title(item.source_title)
        )

    def _remove_outliers(self, values: list[Decimal]) -> list[Decimal]:
        ordered = sorted(values)
        if len(ordered) <= 3:
            return ordered
        q1 = _quantile(ordered, Decimal("0.25"))
        q3 = _quantile(ordered, Decimal("0.75"))
        iqr = q3 - q1
        lower_fence = q1 - Decimal("1.5") * iqr
        upper_fence = q3 + Decimal("1.5") * iqr
        return [
            value
            for value in ordered
            if lower_fence <= value <= upper_fence
        ]


class SoldFirstValuationPolicy:
    """Primary sold valuation with active asking proxy fallback."""

    def __init__(
        self,
        sold_policy: SoldTransactionValuationPolicy | None = None,
        active_policy: ActiveListingProxyValuationPolicy | None = None,
    ) -> None:
        self.sold_policy = sold_policy or SoldTransactionValuationPolicy()
        self.active_policy = active_policy or ActiveListingProxyValuationPolicy()

    def evaluate(
        self,
        evidence: list[PriceEvidence],
        *,
        identification_confidence: float,
        contemplated_bid: Money | None,
    ) -> ValuationResult:
        try:
            return self.sold_policy.evaluate(
                evidence,
                identification_confidence=identification_confidence,
                contemplated_bid=contemplated_bid,
            )
        except InsufficientSoldEvidenceError as sold_error:
            try:
                return self.active_policy.evaluate(
                    evidence,
                    identification_confidence=identification_confidence,
                    contemplated_bid=contemplated_bid,
                )
            except InsufficientActiveListingEvidenceError:
                has_active_evidence = any(
                    item.evidence_kind == "active_listing_proxy"
                    for item in evidence
                )
                if has_active_evidence:
                    raise
                raise sold_error


def _quantile(values: list[Decimal], quantile: Decimal) -> Decimal:
    ordered = sorted(values)
    if not ordered:
        raise ValueError("quantile requires at least one value")
    position = Decimal(len(ordered) - 1) * quantile
    lower_index = int(position.to_integral_value(rounding=ROUND_FLOOR))
    upper_index = min(lower_index + 1, len(ordered) - 1)
    fraction = position - Decimal(lower_index)
    return (
        ordered[lower_index] * (Decimal("1") - fraction)
        + ordered[upper_index] * fraction
    )


def _money(value: Decimal) -> Money:
    return Money(
        amount=f"{value.quantize(_CENT, rounding=ROUND_HALF_UP):.2f}",
        currency="USD",
    )


def _clamp(value: Decimal) -> Decimal:
    return min(max(value, Decimal("0")), Decimal("1"))
