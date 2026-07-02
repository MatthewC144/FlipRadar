from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx


ROOT = Path(__file__).resolve().parents[3]
FIXTURE_HTML = ROOT / "apps/extension/e2e/fixture.html"
CONTENT_SCRIPT = ROOT / "apps/extension/dist/content-script.js"
DEMO_FRAME = (
    ROOT
    / "services/agent/src/flipradar_agent/artifacts/demo-confirmed.fixture"
)
MAX_MESSAGE_BYTES = 2 * 1024 * 1024


class FixtureHandler(BaseHTTPRequestHandler):
    server_version = "FlipRadarFixture/1"

    def do_GET(self) -> None:
        if self.path in {"/", "/fixture.html"}:
            self._send_file(FIXTURE_HTML, "text/html; charset=utf-8")
            return
        if self.path == "/content-script.js":
            self._send_file(CONTENT_SCRIPT, "text/javascript; charset=utf-8")
            return
        self.send_error(404)

    def do_POST(self) -> None:
        if self.path != "/runtime-message":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if not 0 < length <= MAX_MESSAGE_BYTES:
            self._send_json(413, {"ok": False, "error": "Invalid fixture message."})
            return
        try:
            message = json.loads(self.rfile.read(length))
            metadata = message["metadata"]
            frame_data_url = message["frameDataUrl"]
            if (
                message.get("type") != "FLIPRADAR_FIXTURE_SCAN"
                or metadata.get("mode") != "manual"
                or not frame_data_url.startswith("data:image/jpeg;base64,")
            ):
                raise ValueError("invalid message")
        except (KeyError, TypeError, ValueError, json.JSONDecodeError):
            self._send_json(422, {"ok": False, "error": "Invalid fixture message."})
            return

        session_token = os.environ["FLIPRADAR_SESSION_TOKEN"]
        extension_origin = os.environ["FLIPRADAR_EXTENSION_ORIGIN"]
        try:
            response = httpx.post(
                "http://127.0.0.1:8765/api/v1/scans",
                data={"metadata": json.dumps(metadata)},
                files={
                    "frame": (
                        "demo-confirmed.fixture",
                        DEMO_FRAME.read_bytes(),
                        "image/jpeg",
                    )
                },
                headers={
                    "Origin": extension_origin,
                    "X-FlipRadar-Session": session_token,
                },
                timeout=5,
            )
            response.raise_for_status()
            result = response.json()
        except (OSError, httpx.HTTPError, ValueError):
            self._send_json(
                502,
                {"ok": False, "error": "Fixture Agent request failed."},
            )
            return
        self._send_json(200, {"ok": True, "result": result})

    def log_message(self, format: str, *args: object) -> None:
        return

    def _send_file(self, path: Path, content_type: str) -> None:
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, payload: dict[str, object]) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    required = {"FLIPRADAR_SESSION_TOKEN", "FLIPRADAR_EXTENSION_ORIGIN"}
    if any(not os.getenv(name) for name in required):
        raise SystemExit("Pairing environment is not configured.")
    ThreadingHTTPServer(("127.0.0.1", 8877), FixtureHandler).serve_forever()


if __name__ == "__main__":
    main()
