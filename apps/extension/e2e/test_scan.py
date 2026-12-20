"""Offline Chromium smoke test against the real extension bundle and loopback API."""

import json
import os
import secrets
import shutil
import socket
import tempfile
import threading
import time
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

import uvicorn
from playwright.sync_api import expect, sync_playwright

from flipradar_agent.app import create_app
from flipradar_agent.recognition import RecognitionResult
from flipradar_contracts import Candidate, Money, PriceEvidence

HERE = Path(__file__).resolve().parent
TITLE = "Hot Wheels 2020 Ford Mustang Shelby GT500"


class Recognition:
    recognition_mode = "live"
    adapter_id = "offline-recognition"
    blocked = False

    def recognize(self, frame):
        assert frame.startswith(b"\xff\xd8")
        titles = ["Hot Wheels Datsun Diecast Trucks for sale"] if self.blocked else [
            "Ford Mustang Shelby GT500 Ford Contemporary Manufacture Diecast Cars for sale",
            TITLE,
        ]
        return RecognitionResult(
            tuple(Candidate(
                item_id=str(i), display_name=name, condition="carded", confidence=score
            ) for i, (name, score) in enumerate(zip(titles, (0.45, 0.42)))),
            "uncertain", "live", self.adapter_id, None, None,
        )


class Market:
    def __init__(self, sold):
        self.sold = sold
        self.adapter_id = "offline-sold" if sold else "offline-active"
        self.release = threading.Event()
        self.queries = []
        self.count = 3
        self.fail = False

    def retrieve(self, query):
        self.queries.append(query.candidate.display_name)
        if self.sold and not self.release.wait(15):
            raise TimeoutError("Browser did not observe active estimate")
        if self.fail:
            raise TimeoutError("Offline failure scenario")
        return [
            PriceEvidence(
                evidence_kind="sold_transaction" if self.sold else "active_listing_proxy",
                price_basis="sold_item_price" if self.sold else "active_asking",
                amount=Money(amount=str(value), currency="USD"),
                source=self.adapter_id, provider_item_ref=f"{self.adapter_id}-{i}",
                retrieved_at="2026-08-03T00:00:00Z", identity_match=0.96,
                provider_operation="search", provider_endpoint="/offline",
                marketplace="offline", source_title=TITLE,
                sold_at="2026-08-02T00:00:00Z" if self.sold else None,
            ) for i, value in enumerate(([12, 14, 16] if self.sold else [20, 25, 30])[:self.count])
        ]


@contextmanager
def agent(listener, origin, token, recognition, active, sold):
    with patch.dict(os.environ, {}, clear=True), patch(
        "flipradar_agent.bootstrap.providers._selected_comp_provider",
        return_value=(active, sold, active.adapter_id),
    ):
        app = create_app(session_token=token, allowed_extension_origin=origin,
                         recognition_adapter=recognition, allowed_host=f"127.0.0.1:{listener.getsockname()[1]}")
    server = uvicorn.Server(uvicorn.Config(app, ws="none", log_level="error"))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
    thread.start()
    try:
        deadline = time.monotonic() + 5
        while not server.started:
            if not thread.is_alive() or time.monotonic() > deadline:
                raise RuntimeError("Test API failed to start")
            time.sleep(0.02)
        yield
    finally:
        sold.release.set()
        server.should_exit = True
        thread.join(5)


class BrowserScan(unittest.TestCase):
    def test_scan_and_correct(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            socket.socket() as listener,
            sync_playwright() as playwright,
        ):
            listener.bind(("127.0.0.1", 0))
            address = f"127.0.0.1:{listener.getsockname()[1]}"
            extension = Path(tmp) / "extension"
            shutil.copytree(HERE.parent / "dist", extension)
            # Keep an existing local agent isolated from the test.
            for bundle in extension.glob("*.js"):
                bundle.write_text(bundle.read_text().replace("127.0.0.1:8765", address))
            manifest = extension / "manifest.json"
            config = json.loads(manifest.read_text())
            # Restrict the production bundle to our offline video page.
            local = "http://127.0.0.1:8877/*"
            config["content_scripts"][0]["matches"] = [local]
            config["host_permissions"] = [local, f"http://{address}/*"]
            manifest.write_text(json.dumps(config))
            browser = playwright.chromium.launch_persistent_context(
                str(Path(tmp) / "profile"), channel="chromium", headless=True,
                args=[f"--disable-extensions-except={extension}", f"--load-extension={extension}"],
            )
            try:
                worker = (browser.service_workers or [browser.wait_for_event("serviceworker")])[0]
                token = secrets.token_hex(32)
                origin = worker.url.rsplit("/", 1)[0]
                worker.evaluate("key => chrome.storage.session.set({flipradarSessionToken:key})", token)
                recognition, active, sold = Recognition(), Market(False), Market(True)
                with agent(listener, origin, token, recognition, active, sold):
                    page = browser.new_page()
                    page.route(local, lambda route: route.fulfill(path=HERE / "fixture.html"))
                    page.goto("http://127.0.0.1:8877/fixture.html")
                    expect(page.locator("#fixture-status")).to_have_text("Fixture video ready")
                    panel = page.locator("#flipradar-m3")
                    scan = panel.locator(".flipradar-scan-button")
                    status = panel.locator(".flipradar-sold-status")
                    sold_card = panel.locator(".flipradar-price-cell.sold")
                    asking = panel.locator(".flipradar-price-cell.active")
                    scan.click()
                    expect(asking).to_contain_text("$25.00")
                    expect(status).to_have_attribute("data-status", "pending")
                    expect(panel.locator(".flipradar-product-name")).to_have_text(TITLE)
                    self.assertEqual(active.queries, [TITLE.lower()])
                    sold.release.set()
                    expect(status).to_have_attribute("data-status", "available")
                    expect(sold_card).to_contain_text("$14.00")
                    expect(sold_card).to_contain_text("3 comps")
                    self.assertEqual(sold.queries, active.queries)

                    sold.count = 1
                    scan.click()
                    expect(status).to_have_attribute("data-status", "warning")
                    expect(sold_card).to_have_count(0)
                    sold.fail = True
                    scan.click()
                    expect(status).to_have_attribute("data-status", "failed")
                    expect(sold_card).to_have_count(0)
                    expect(asking).to_contain_text("$25.00")

                    answers = iter(["2020 Ford Mustang Shelby GT500", "2020", "Red", "",
                                    "Ferrari F40", "", "", ""])
                    page.on("dialog", lambda dialog: dialog.accept(next(answers)))
                    panel.locator(".flipradar-identity-action").click()
                    expect(panel.locator(".flipradar-status")).to_have_text("Identity correction repriced")
                    expect(sold_card).to_have_count(0)
                    active.fail = True
                    panel.locator(".flipradar-identity-action").click()
                    expect(panel.locator(".flipradar-status")).to_have_text("Identity correction degraded")
                    self.assertIn("ferrari", active.queries[-1])
                    expect(asking).not_to_contain_text("$25.00")
                    expect(sold_card).to_have_count(0)

                    recognition.blocked = True
                    calls = (len(active.queries), len(sold.queries))
                    scan.click()
                    expect(panel).to_have_attribute("data-e2e-state", "degraded")
                    expect(sold_card).to_have_count(0)
                    self.assertEqual(calls, (len(active.queries), len(sold.queries)))
            finally:
                browser.close()


if __name__ == "__main__":
    unittest.main()
