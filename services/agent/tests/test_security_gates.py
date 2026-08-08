from __future__ import annotations

import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
EXCLUDED_DIRECTORIES = {
    ".pnpm-store",
    ".venv",
    "__pycache__",
    "dist",
    "node_modules",
}
SOURCE_SUFFIXES = {".json", ".md", ".py", ".toml", ".ts", ".yaml", ".yml"}


def project_text_files() -> list[Path]:
    files: list[Path] = []
    for path in ROOT.rglob("*"):
        if (
            path.is_file()
            and path.suffix in SOURCE_SUFFIXES
            and not any(part in EXCLUDED_DIRECTORIES for part in path.parts)
            and path.name != ".env"
        ):
            files.append(path)
    return files


class SecurityGateTests(unittest.TestCase):
    def test_manifest_permissions_are_exactly_allowlisted(self) -> None:
        manifest = json.loads(
            (ROOT / "apps/extension/public/manifest.json").read_text()
        )
        self.assertEqual(manifest.get("permissions"), ["storage"])
        self.assertEqual(
            set(manifest["host_permissions"]),
            {
                "https://www.whatnot.com/*",
                "http://127.0.0.1:8765/*",
            },
        )
        self.assertNotIn("<all_urls>", json.dumps(manifest))

    def test_example_environment_contains_no_secret_values(self) -> None:
        entries = {}
        for line in (ROOT / ".env.example").read_text().splitlines():
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                entries[key] = value
        self.assertEqual(
            set(entries),
            {
                "APIFY_API_TOKEN",
                "SERPAPI_API_KEY",
                "SERPER_API_KEY",
                "X_API_KEY",
                "OPENAI_API_KEY",
                "FLIPRADAR_RECOGNITION_PROVIDER",
                "FLIPRADAR_ACTIVE_PRICE_PROVIDER",
                "FLIPRADAR_FRAME_STAGING_PUBLIC_BASE_URL",
                "FLIPRADAR_SERPAPI_LENS_TIMEOUT_SECONDS",
                "FLIPRADAR_SERPER_LENS_TIMEOUT_SECONDS",
                "FLIPRADAR_ENABLE_HOTWHEELS_FANDOM_VERIFIER",
                "FLIPRADAR_HOTWHEELS_FANDOM_TIMEOUT_SECONDS",
                "FLIPRADAR_ENABLE_MULTIMODAL_VERIFIER",
                "FLIPRADAR_VERIFIER_PROVIDER",
                "FLIPRADAR_VERIFIER_DIRECT_CONFIRM_THRESHOLD",
                "FLIPRADAR_OPENAI_VERIFIER_MODEL",
                "FLIPRADAR_OPENAI_VERIFIER_TIMEOUT_SECONDS",
                "FLIPRADAR_IDENTITY_PROVIDER",
                "FLIPRADAR_OPENAI_IDENTITY_MODEL",
                "FLIPRADAR_OPENAI_IDENTITY_TIMEOUT_SECONDS",
                "FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER",
                "FLIPRADAR_OPENAI_EVIDENCE_MODEL",
                "FLIPRADAR_OPENAI_EVIDENCE_TIMEOUT_SECONDS",
                "FLIPRADAR_APIFY_SOLD_TIMEOUT_SECONDS",
                "FLIPRADAR_SOLD_PRICE_PROVIDER",
                "FLIPRADAR_COMPARE_LEGACY_SOLD_PROVIDER",
                "FLIPRADAR_DEBUG_CAPTURE_DIR",
                "FLIPRADAR_DEBUG_PROVIDER_PAYLOADS",
                "FLIPRADAR_SESSION_TOKEN",
                "FLIPRADAR_EXTENSION_ORIGIN",
                "EBAY_CLIENT_ID",
                "EBAY_CLIENT_SECRET",
            },
        )
        self.assertTrue(all(value == "" for value in entries.values()))

    def test_repo_sources_contain_no_apify_token_shape(self) -> None:
        token_pattern = re.compile(r"apify_api_[A-Za-z0-9]{20,}")
        findings = [
            str(path.relative_to(ROOT))
            for path in project_text_files()
            if token_pattern.search(path.read_text(errors="ignore"))
        ]
        self.assertEqual(findings, [])

    def test_product_source_network_urls_are_allowlisted(self) -> None:
        allowed_prefixes = (
            "http://127.0.0.1:8765/",
            "http://schemas.openxmlformats.org/",
            "https://api.apify.com/",
            "https://api.ebay.com/",
            "https://api.openai.com/",
            "https://google.serper.dev/",
            "https://hotwheels.fandom.com/",
            "https://serpapi.com/",
            "https://www.ebay.com/",
            "https://www.whatnot.com/",
        )
        allowed_exact_urls = {
            "https://lens.google.com",
            "https://www.bing.com",
            "https://www.google.com",
        }
        url_pattern = re.compile(r"https?://[^\"'\s)]+")
        findings: list[str] = []
        roots = [
            ROOT / "apps/extension/src",
            ROOT / "apps/extension/public/manifest.json",
            ROOT / "services/agent/src",
        ]
        paths: list[Path] = []
        for root in roots:
            paths.extend([root] if root.is_file() else root.rglob("*"))
        for path in paths:
            if not path.is_file() or path.suffix not in SOURCE_SUFFIXES:
                continue
            for url in url_pattern.findall(path.read_text(errors="ignore")):
                if url not in allowed_exact_urls and not url.startswith(
                    allowed_prefixes
                ):
                    findings.append(f"{path.relative_to(ROOT)}:{url}")
        self.assertEqual(findings, [])

    def test_no_transaction_or_repo_crawler_capabilities(self) -> None:
        product_paths = [
            *(
                path
                for path in (ROOT / "apps/extension/src").rglob("*")
                if path.is_file()
            ),
            *(
                path
                for path in (ROOT / "services/agent/src").rglob("*")
                if path.is_file()
            ),
        ]
        forbidden = re.compile(
            r"(?:place_order|place_bid|submit_bid|execute_purchase|"
            r"/checkout|/orders?|import\s+(?:scrapy|selenium)|"
            r"from\s+(?:bs4|scrapy|selenium)\s+import)",
            re.IGNORECASE,
        )
        findings = [
            str(path.relative_to(ROOT))
            for path in product_paths
            if forbidden.search(path.read_text(errors="ignore"))
        ]
        self.assertEqual(findings, [])

    def test_provider_tokens_are_not_sent_in_urls(self) -> None:
        provider_source = (
            ROOT / "services/agent/src/flipradar_agent/apify.py"
        ).read_text()
        self.assertNotRegex(provider_source, r"[?&]token=")
        self.assertIn('"Authorization": f"Bearer ', provider_source)


if __name__ == "__main__":
    unittest.main()
