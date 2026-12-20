from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from pydantic import ValidationError

from flipradar_agent.app import create_app
from flipradar_agent.jobs import DuplicateScanError, ScanJobStore
from flipradar_agent.scan_service import ScanService
from flipradar_agent.storage import AgentStorage
from flipradar_contracts import Candidate, Money, ProductIdentity

from test_app import (
    EXTENSION_ORIGIN, SESSION_TOKEN, demo_bytes, metadata, scan_service_for_late_sold,
)
from test_jobs import progress, scan_request


class ScanReliabilityTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = ScanJobStore(AgentStorage(Path(directory.name) / "scans.db"))
        self.store.initialize()
        self.request = scan_request()

    def client(self, store=None):
        return TestClient(
            create_app(
                session_token=SESSION_TOKEN, allowed_extension_origin=EXTENSION_ORIGIN,
                allowed_host="testserver", job_store=store,
            ),
            headers={"origin": EXTENSION_ORIGIN, "x-flipradar-session": SESSION_TOKEN},
        )

    def submit(self, client, endpoint="", **fields):
        return client.post(
            "/api/v1/scans" + endpoint,
            data={"metadata": metadata(**fields)},
            files={"frame": ("demo.jpg", demo_bytes("demo-confirmed.fixture"), "image/jpeg")},
        )

    def test_duplicate_id_retains_first_snapshot_with_and_without_sqlite(self):
        for store in (None, self.store):
            with self.subTest(durable=bool(store)), self.client(store) as client:
                url = "/api/v1/scans/" + self.request.scan_id
                self.assertEqual(self.submit(client, "/async").status_code, 200)
                original = client.get(url).json()
                self.assertEqual(original["state"], "completed")
                for endpoint in ("", "/async"):
                    self.assertEqual(self.submit(client, endpoint).status_code, 409)
                self.assertEqual(self.submit(client, mode="auto").status_code, 409)
                self.assertEqual(client.get(url).json(), original)
        with self.client(self.store) as restarted:
            self.assertEqual(self.submit(restarted, "/async").status_code, 409)
            self.assertEqual(restarted.get(url).json(), original)

    def test_racing_claims_have_exactly_one_winner(self):
        for store in (None, self.store):
            service = scan_service_for_late_sold({}, job_store=store)

            def claim(_):
                try:
                    service.create_job(self.request, status="captured")
                except DuplicateScanError:
                    return False
                return True

            with ThreadPoolExecutor(max_workers=4) as workers:
                self.assertEqual(sum(workers.map(claim, range(8))), 1)

    def test_atomic_commit_rejects_write_after_precheck(self):
        for store in (None, self.store):
            service = scan_service_for_late_sold({}, job_store=store)
            original = progress("fast_priced", 3)
            service.save_progress(original)
            corrected = progress("completed", 4)
            service.save_progress(corrected)
            result = service.save_background_progress_update(
                original, state="verified", emitted_by="ai_refinement",
                state_reason="ai_refinement_completed", timings=[], extra={},
            )
            self.assertEqual(result, corrected)
            self.assertEqual(service.progress_store[original.scan_id], corrected)
            if store:
                self.assertFalse(store.save_progress(progress("verified", 5), expected_sequence=3))
                self.assertEqual(store.get_progress(original.scan_id), corrected)

    def test_restart_closes_orphan_once_even_before_first_snapshot(self):
        for i, previous in enumerate((None, progress("verification_pending", 3))):
            key = f"550e8400-e29b-41d4-a716-44665544000{i}"
            self.store.create_job(self.request.model_copy(update={"scan_id": key}))
            if previous:
                self.store.save_progress(previous.model_copy(update={"scan_id": key}))
            with self.client(self.store) as client:
                output = client.get("/api/v1/scans/" + key).json()
            self.assertEqual(output["sequence"], 4 if previous else 1)
            self.assertEqual(output["state"], "degraded")
            self.assertTrue(output["trace_summary"]["terminal"])
            self.assertEqual(output["error"]["code"], "SCAN_INTERRUPTED")
            self.assertTrue(output["error"]["retryable"])
            self.assertIsNone(output["valuation"])
            self.store.recover_interrupted()
            self.assertEqual(self.store.get_progress(key).model_dump(), output)

    def test_restart_discards_legacy_payload_outside_current_contract(self):
        self.store.create_job(self.request)
        self.store.save_progress(progress("recognized", 2))
        # Older agents allowed provider titles longer than the new 256-character limit.
        with self.store.storage.connect() as connection:
            connection.execute(
                """UPDATE scan_jobs SET result_json = json_set(result_json,
                    '$.candidates', json_array(json_object('display_name', ?,
                    'item_id', 'legacy', 'condition', 'carded', 'confidence', 0.9)))
                    WHERE scan_id = ?""", ("x" * 300, self.request.scan_id)
            )
        self.store.recover_interrupted()
        recovered = self.store.get_progress(self.request.scan_id)
        self.assertEqual(recovered.sequence, 3)
        self.assertEqual(recovered.error.code, "SCAN_INTERRUPTED")
        self.assertEqual(recovered.candidates, [])

    def test_unexpected_worker_failure_has_terminal_snapshot(self):
        with self.client() as client, patch.object(
            ScanService, "run_scan", side_effect=RuntimeError("offline failure")
        ), self.assertLogs("flipradar_agent.api.routes.scans", level="ERROR"):
            self.assertEqual(self.submit(client, "/async").status_code, 200)
            result = client.get("/api/v1/scans/" + self.request.scan_id).json()
            self.assertEqual(result["error"]["code"], "SCAN_INTERRUPTED")
            self.assertTrue(result["trace_summary"]["terminal"])

    def test_memory_window_keeps_inflight_scans_and_evicts_old_completed(self):
        cache = {}
        service = scan_service_for_late_sold(cache)
        service.create_job(self.request, status="captured")
        for i in range(260):
            service.save_progress(progress("completed", 4).model_copy(update={"scan_id": str(i)}))
        self.assertEqual(len(cache), 256)
        self.assertIn(self.request.scan_id, cache)
        self.assertNotIn("0", cache)
        self.assertIn("259", cache)

    def test_invalid_inputs_fail_before_work_or_correction(self):
        with self.client() as client:
            self.assertEqual(self.submit(client, contemplated_bid="1.234").status_code, 422)
            result = self.submit(client).json()
            identity = result["product_identity"]
            for change in ({"release_year": 2101}, {"brand": ""}, {"casting": "x" * 129}):
                response = client.post(
                    f"/api/v1/scans/{result['scan_id']}/corrections",
                    json={"product_identity": {**identity, **change}},
                )
                self.assertEqual(response.status_code, 422)
            ProductIdentity.model_validate({**identity, "release_year": 1900})
        with self.assertRaises(ValidationError):
            Money(amount="NaN", currency="USD")
        with self.assertRaises(ValidationError):
            Candidate(item_id="", display_name="test", condition="carded", confidence=1.5)
