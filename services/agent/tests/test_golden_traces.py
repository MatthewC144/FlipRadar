from __future__ import annotations

import json
import unittest
from pathlib import Path
from typing import Any

from flipradar_agent.comp import CompQuery
from flipradar_agent.fixture_scan import run_fixture_scan
from flipradar_agent.recognition import RecognitionResult
from flipradar_contracts import Candidate, Money, PriceEvidence, ScanRequest


FIXTURE_PATH = (
    Path(__file__).parent
    / "fixtures"
    / "golden_traces"
    / "hotwheels_pricing_pipeline.v1.json"
)


class TraceCompError(RuntimeError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class TraceRecognitionAdapter:
    adapter_id = "golden-trace-recognition-v1"

    def __init__(self, trace: dict[str, Any]) -> None:
        self._trace = trace
        self.recognition_mode = trace["recognition"].get("mode", "live")

    def recognize(self, frame: bytes) -> RecognitionResult:
        del frame
        recognition = self._trace["recognition"]
        return RecognitionResult(
            candidates=tuple(
                Candidate.model_validate(candidate)
                for candidate in recognition.get("candidates", [])
            ),
            disposition=recognition.get("disposition", "confirmed"),
            recognition_mode=self.recognition_mode,
            adapter_id=self.adapter_id,
            artifact_id=self._trace["case_id"],
            artifact_sha256=None,
        )


class TraceCompAdapter:
    adapter_id = "golden-trace-comp-v1"

    def __init__(self, trace: dict[str, Any]) -> None:
        self._trace = trace
        self.queries: list[CompQuery] = []

    def retrieve(self, query: CompQuery) -> list[PriceEvidence]:
        self.queries.append(query)
        if self._trace.get("provider_error_code"):
            raise TraceCompError(str(self._trace["provider_error_code"]))
        return [
            *_evidence_from_rows(
                self._trace.get("raw_active_evidence", []),
                evidence_kind="active_listing_proxy",
                price_basis="active_asking",
            ),
            *_evidence_from_rows(
                self._trace.get("raw_sold_evidence", []),
                evidence_kind="sold_transaction",
                price_basis="sold_item_price",
            ),
        ]


def _evidence_from_rows(
    rows: list[dict[str, Any]],
    *,
    evidence_kind: str,
    price_basis: str,
) -> list[PriceEvidence]:
    evidence: list[PriceEvidence] = []
    for row in rows:
        provider_item_ref = str(row["provider_item_ref"])
        evidence.append(
            PriceEvidence(
                evidence_kind=evidence_kind,
                price_basis=price_basis,
                amount=Money(amount=str(row["amount"]), currency="USD"),
                source="golden_trace",
                provider_item_ref=provider_item_ref,
                retrieved_at=row.get("retrieved_at", "2026-08-02T12:00:00Z"),
                identity_match=float(row.get("identity_match", 0.95)),
                provider_operation="golden-trace-replay",
                provider_endpoint="fixture://golden-traces",
                marketplace=row.get("marketplace", "ebay.com"),
                source_title=row.get("source_title"),
                sold_at=(
                    row.get("sold_at", "2026-08-01T12:00:00Z")
                    if evidence_kind == "sold_transaction"
                    else None
                ),
            )
        )
    return evidence


def _request_for_trace(trace: dict[str, Any]) -> ScanRequest:
    metadata = trace.get("input_metadata", {})
    return ScanRequest.model_validate(
        {
            "scan_id": f"00000000-0000-4000-8000-{_case_suffix(trace['case_id'])}",
            "mode": "manual",
            "captured_at": metadata.get("captured_at", "2026-08-02T12:00:00Z"),
            "execution_mode": metadata.get("execution_mode", "fixture"),
        }
    )


def _case_suffix(case_id: str) -> str:
    value = abs(hash(case_id)) % 1_000_000_000_000
    return f"{value:012d}"


class GoldenTraceReplayTests(unittest.TestCase):
    def test_hot_wheels_pricing_pipeline_golden_traces_replay(self) -> None:
        payload = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
        self.assertEqual(payload["schema_version"], "golden-trace-v1")
        self.assertGreaterEqual(len(payload["traces"]), 10)
        for trace in payload["traces"]:
            with self.subTest(case_id=trace["case_id"]):
                self._assert_trace(trace)

    def _assert_trace(self, trace: dict[str, Any]) -> None:
        comps = TraceCompAdapter(trace)
        result = run_fixture_scan(
            _request_for_trace(trace),
            frame=f"golden-trace:{trace['case_id']}".encode("utf-8"),
            recognition=TraceRecognitionAdapter(trace),
            comps=comps,
        )
        expected = trace["expected"]

        self.assertEqual(result.status, expected["status"])
        if expected.get("error_code"):
            self.assertIsNotNone(result.error)
            self.assertEqual(result.error.code, expected["error_code"])
        else:
            self.assertIsNone(result.error)

        self.assertTrue(result.candidates)
        self.assertEqual(result.candidates[0].item_id, expected["selected_candidate_id"])
        self._assert_product_identity(result.product_identity, expected)
        self._assert_pricing_query_plan(result.pricing_query_plan, expected)
        self._assert_evidence_decisions(result.evidence_decisions, expected)
        self._assert_valuation(result, expected)
        self._assert_required_warnings(result.warnings, expected)
        self._assert_diagnostics(result.diagnostics, expected)
        if not trace.get("provider_error_code"):
            self.assertEqual(len(comps.queries), 1)

    def _assert_product_identity(
        self,
        product_identity: Any,
        expected: dict[str, Any],
    ) -> None:
        identity_expectation = expected.get("product_identity")
        if identity_expectation is None:
            return
        self.assertIsNotNone(product_identity)
        for field, value in identity_expectation.items():
            self.assertEqual(getattr(product_identity, field), value)

    def _assert_pricing_query_plan(
        self,
        pricing_query_plan: Any,
        expected: dict[str, Any],
    ) -> None:
        query_expectation = expected.get("pricing_query_plan")
        if query_expectation is None:
            return
        self.assertIsNotNone(pricing_query_plan)
        for field, value in query_expectation.items():
            self.assertEqual(getattr(pricing_query_plan, field), value)

    def _assert_evidence_decisions(
        self,
        decisions: list[Any],
        expected: dict[str, Any],
    ) -> None:
        accepted_ids = {
            decision.evidence_id
            for decision in decisions
            if decision.accepted
        }
        self.assertEqual(accepted_ids, set(expected["accepted_evidence_ids"]))
        by_id = {decision.evidence_id: decision for decision in decisions}
        for evidence_id, reasons in expected.get("rejected_evidence", {}).items():
            self.assertIn(evidence_id, by_id)
            self.assertFalse(by_id[evidence_id].accepted)
            for reason in reasons:
                self.assertIn(reason, by_id[evidence_id].rejection_reasons)
        for evidence_id, risk_flags in expected.get("accepted_risk_flags", {}).items():
            self.assertIn(evidence_id, by_id)
            self.assertTrue(by_id[evidence_id].accepted)
            for risk_flag in risk_flags:
                self.assertIn(risk_flag, by_id[evidence_id].risk_flags)

    def _assert_valuation(self, result: Any, expected: dict[str, Any]) -> None:
        expected_kind = expected.get("valuation_evidence_kind")
        if expected_kind is None:
            self.assertIsNone(result.valuation)
            return
        self.assertIsNotNone(result.valuation)
        self.assertEqual(result.valuation.evidence_kind, expected_kind)
        self.assertEqual(
            result.valuation.primary_interval.sample_count,
            expected["valuation_sample_count"],
        )
        valuation_input_count = result.valuation.effective_parameters.get(
            "input_evidence_count"
        )
        if valuation_input_count is not None:
            self.assertEqual(
                int(valuation_input_count),
                len(expected["accepted_evidence_ids"]),
            )

    def _assert_required_warnings(
        self,
        warnings: list[str],
        expected: dict[str, Any],
    ) -> None:
        for substring in expected.get("required_warning_substrings", []):
            self.assertTrue(
                any(substring in warning for warning in warnings),
                f"missing warning substring {substring!r} in {warnings!r}",
            )

    def _assert_diagnostics(
        self,
        diagnostics: Any,
        expected: dict[str, Any],
    ) -> None:
        self.assertIsNotNone(diagnostics)
        if expected["status"] == "degraded":
            self.assertNotEqual(diagnostics.provider_state, "valued")
        if expected.get("valuation_evidence_kind") == "sold_transaction":
            self.assertIn(
                diagnostics.price_source,
                {"sold_transaction", "mixed"},
            )
        if expected.get("valuation_evidence_kind") == "active_listing_proxy":
            self.assertEqual(diagnostics.price_source, "active_listing_proxy")


if __name__ == "__main__":
    unittest.main()
