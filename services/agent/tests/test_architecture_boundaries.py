from __future__ import annotations

import ast
import re
import unittest
from pathlib import Path


SOURCE_ROOT = Path(__file__).parents[1] / "src" / "flipradar_agent"


def _source(relative_path: str) -> str:
    return (SOURCE_ROOT / relative_path).read_text(encoding="utf-8")


def _imported_modules(relative_path: str) -> list[str]:
    tree = ast.parse(_source(relative_path))
    imports: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imports.append("." * node.level + (node.module or ""))
    return imports


class ArchitectureBoundaryTests(unittest.TestCase):
    def test_provider_adapters_do_not_import_valuation_policy(self) -> None:
        provider_files = [
            "apify.py",
            "shopping.py",
            "ebay.py",
            "recognition.py",
            "subject_crop.py",
            "verification.py",
        ]
        forbidden_policy_symbols = (
            "SoldFirstValuationPolicy",
            "SoldTransactionValuationPolicy",
            "ActiveListingProxyValuationPolicy",
            "SoldValuationConfig",
            "ActiveListingProxyValuationConfig",
        )
        for relative_path in provider_files:
            with self.subTest(file=relative_path):
                imports = _imported_modules(relative_path)
                self.assertFalse(
                    any(
                        module == ".valuation"
                        or module == "flipradar_agent.valuation"
                        or module.endswith(".valuation")
                        for module in imports
                    ),
                    imports,
                )
                text = _source(relative_path)
                for symbol in forbidden_policy_symbols:
                    self.assertNotIn(symbol, text)

    def test_langgraph_workflow_avoids_concrete_live_marketplace_adapters(self) -> None:
        imports = _imported_modules("graph.py")
        forbidden_imports = (
            ".apify",
            ".shopping",
            ".ebay",
            ".bootstrap.providers",
        )
        self.assertFalse(
            any(
                module == forbidden
                or module.startswith(forbidden + ".")
                for module in imports
                for forbidden in forbidden_imports
            ),
            imports,
        )

        graph_source = _source("graph.py")
        forbidden_live_provider_tokens = (
            "Apify",
            "SerpApi",
            "Serper",
            "SerperGoogle",
            "SerpApiGoogle",
            "EbayHtml",
            "PicImageSearch",
            "FixtureCompAdapter",
            "DeterministicDemoRecognitionAdapter",
            "DeterministicCandidateVerifier",
            "DeterministicEvidenceRelevanceVerifier",
            "DeterministicIdentityNormalizer",
            "SoldFirstValuationPolicy",
        )
        for token in forbidden_live_provider_tokens:
            self.assertNotIn(token, graph_source)

    def test_marketplace_title_cleanup_stays_out_of_graph_node_body(self) -> None:
        graph_source = _source("graph.py")
        forbidden_title_cleanup_tokens = (
            "re.compile",
            "_NOISE",
            "_TOKEN",
            "free shipping",
            "collection updated",
            "contemporary manufacture",
            "amazon.com",
            "ebay.com",
        )
        for token in forbidden_title_cleanup_tokens:
            self.assertNotIn(token, graph_source.casefold())

    def test_scan_service_receives_valuation_policy_by_injection(self) -> None:
        service_source = _source("scan_service.py")
        self.assertIn("valuation_policy: ValuationPolicy", service_source)
        self.assertNotIn("SoldFirstValuationPolicy", service_source)
        self.assertNotIn("self.valuation_policy.evaluate(", service_source)
        self.assertIn("evaluate_background_valuation", service_source)
        self.assertNotIn("valuation_started = monotonic()", service_source)
        direct_background_updates = re.findall(
            r"(?<![A-Za-z0-9_])background_progress_update\(",
            service_source,
        )
        self.assertEqual(len(direct_background_updates), 0)
        self.assertIn("build_background_progress_update", service_source)
        self.assertNotIn("BackgroundValuationAttempt", service_source)
        self.assertIn("evidence_diagnostics_update", service_source)
        self.assertNotIn("rejected_evidence_summary", service_source)
        self.assertNotIn('"evidence_raw_count"', service_source)
        self.assertNotIn('"evidence_rejected_count"', service_source)
