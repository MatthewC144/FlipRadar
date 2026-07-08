from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from flipradar_agent.provider_runs import ProviderRunRecord, ProviderRunStore
from flipradar_agent.storage import AgentStorage


class ProviderRunStoreTests(unittest.TestCase):
    def test_save_and_update_provider_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()
            store = ProviderRunStore(storage)

            store.save(
                ProviderRunRecord(
                    provider_id="apify-async",
                    external_run_id="run-1",
                    status="RUNNING",
                    request_json={"q": "hot wheels ferrari f40"},
                )
            )
            store.save(
                ProviderRunRecord(
                    provider_id="apify-async",
                    external_run_id="run-1",
                    status="SUCCEEDED",
                    result_json={"dataset_id": "dataset-1"},
                )
            )

            record = store.get("apify-async", "run-1")

            self.assertIsNotNone(record)
            assert record is not None
            self.assertEqual(record.status, "SUCCEEDED")
            self.assertEqual(record.request_json, {"q": "hot wheels ferrari f40"})
            self.assertEqual(record.result_json, {"dataset_id": "dataset-1"})


if __name__ == "__main__":
    unittest.main()
