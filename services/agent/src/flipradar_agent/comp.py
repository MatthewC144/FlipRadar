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
