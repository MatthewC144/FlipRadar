from __future__ import annotations

from flipradar_contracts import Money, PriceEvidence

from .comp import CompQuery


class FixtureCompAdapter:
    """Recorded-shape demo evidence. It never represents a live eBay call."""

    adapter_id = "flipradar-fixture-comp-v1"

    def retrieve(self, query: CompQuery) -> list[PriceEvidence]:
        del query
        rows = [
            ("fixture-sold-1", "30.00"),
            ("fixture-sold-2", "40.00"),
            ("fixture-sold-3", "50.00"),
        ]
        return [
            PriceEvidence(
                evidence_kind="sold_transaction",
                price_basis="sold_item_price",
                amount=Money(amount=amount, currency="USD"),
                source="fixture",
                provider_item_ref=reference,
                retrieved_at="2026-06-30T00:00:00Z",
                identity_match=1.0,
                provider_operation="recorded_fixture",
                provider_endpoint="fixture://sold-transactions",
                marketplace="DEMO",
                sold_at="2026-06-29T00:00:00Z",
                source_title="Synthetic Demo Carded Car",
            )
            for reference, amount in rows
        ]
