from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from flipradar_contracts import Candidate, PriceEvidence


@dataclass(frozen=True)
class CompQuery:
    frame: bytes
    candidate: Candidate


class CompProviderPort(Protocol):
    """Provider-neutral boundary for price evidence retrieval."""

    adapter_id: str

    def retrieve(self, query: CompQuery) -> list[PriceEvidence]:
        """Return normalized evidence without retaining the source frame."""
        ...


class CompositeCompProvider:
    """Combine sold and active evidence providers without mixing evidence lanes."""

    def __init__(self, providers: list[CompProviderPort]) -> None:
        if not providers:
            raise ValueError("CompositeCompProvider requires at least one provider.")
        self._providers = providers
        self.adapter_id = "+".join(provider.adapter_id for provider in providers)

    def retrieve(self, query: CompQuery) -> list[PriceEvidence]:
        evidence: list[PriceEvidence] = []
        first_error: Exception | None = None
        for provider in self._providers:
            try:
                evidence.extend(provider.retrieve(query))
            except Exception as error:
                if first_error is None:
                    first_error = error
        if evidence:
            return evidence
        if first_error is not None:
            raise first_error
        return []
