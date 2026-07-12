from __future__ import annotations

import unittest

from flipradar_agent.fandom_verifier import (
    FandomSearchResult,
    HotWheelsFandomVerifier,
    preserve_cluster_modifiers,
)
from flipradar_contracts import Candidate


class FakeFandomClient:
    def __init__(self, results: list[FandomSearchResult]) -> None:
        self.results = results
        self.queries: list[str] = []

    def search(self, query: str) -> list[FandomSearchResult]:
        self.queries.append(query)
        return self.results


class HotWheelsFandomVerifierTests(unittest.TestCase):
    def test_verifier_canonicalizes_matching_hot_wheels_page(self) -> None:
        client = FakeFandomClient(
            [
                FandomSearchResult(title="Hot Wheels"),
                FandomSearchResult(title="'99 Honda Civic Type R (EK9)"),
            ]
        )
        verifier = HotWheelsFandomVerifier(client)

        candidate = Candidate(
            item_id="lens-honda",
            display_name="Hot Wheels '99 Honda Civic Type R EK9 Silver Series",
            condition="carded",
            confidence=0.72,
        )

        verified = verifier.verify(candidate)

        self.assertEqual(
            verified.display_name,
            "Hot Wheels '99 Honda Civic Type R EK9 Silver Series",
        )
        self.assertGreater(verified.confidence, candidate.confidence)
        self.assertIn("honda", verified.identity_anchors or [])
        self.assertIn(candidate.display_name, verified.identity_aliases or [])
        self.assertEqual(
            client.queries,
            ["Hot Wheels 99 Honda Civic Type R EK9 Silver Series"],
        )

    def test_verifier_falls_back_when_match_is_weak(self) -> None:
        client = FakeFandomClient([FandomSearchResult(title="Twin Mill")])
        verifier = HotWheelsFandomVerifier(client)
        candidate = Candidate(
            item_id="lens-honda",
            display_name="Hot Wheels '99 Honda Civic Type R EK9",
            condition="carded",
            confidence=0.72,
        )

        self.assertEqual(verifier.verify(candidate), candidate)

    def test_preserves_cluster_silver_series_modifier(self) -> None:
        self.assertEqual(
            preserve_cluster_modifiers(
                "Hot Wheels '99 Honda Civic Type R EK9",
                [
                    "Hot Wheels '99 Honda Civic Type R EK9",
                    "Hot Wheels '99 Honda Civic Type R EK9 Silver Series",
                ],
            ),
            "Hot Wheels '99 Honda Civic Type R EK9 Silver Series",
        )


if __name__ == "__main__":
    unittest.main()
