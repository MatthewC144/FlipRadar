from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from flipradar_agent.comp_relevance_sample import (
    MAX_CHARGE_PER_QUERY_USD,
    SamplingCandidate,
    SamplingConfigError,
    load_candidates,
    make_rows,
    write_tsv,
)


class SoldCompSamplingTests(unittest.TestCase):
    def test_charge_cap_is_bounded_per_query(self) -> None:
        self.assertEqual(MAX_CHARGE_PER_QUERY_USD, 0.13)

    def test_manifest_requires_unique_official_mattel_items(self) -> None:
        item = {
            "candidate_name": "Hot Wheels Boulevard Porsche 935",
            "mattel_product_code": "JBL17",
            "official_source": "https://shop.mattel.com/products/example",
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "candidates.json"
            path.write_text(
                json.dumps(
                    {
                        "schema_version": "sold-comp-candidates-v1",
                        "items": [item, item],
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(SamplingConfigError, "unique"):
                load_candidates(path)

    def test_rows_are_deduplicated_and_start_unlabeled(self) -> None:
        candidate = SamplingCandidate(
            candidate_name="Hot Wheels Boulevard Porsche 935",
            mattel_product_code="JBL17",
            official_source="https://shop.mattel.com/products/example",
        )
        rows = make_rows(
            candidate,
            [
                "Hot Wheels Porsche 935 Carded",
                " Hot Wheels  Porsche 935 Carded ",
                "Hot Wheels Porsche 935 Loose",
            ],
        )
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["expected_relevant"], "")
        self.assertTrue(rows[0]["case_id"].startswith("live-"))

    def test_writer_refuses_to_overwrite_existing_queue(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "labels.tsv"
            write_tsv(output, [])
            with self.assertRaisesRegex(SamplingConfigError, "overwrite"):
                write_tsv(output, [])
