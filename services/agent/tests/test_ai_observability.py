from __future__ import annotations

import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from flipradar_agent.ai_observability import (
    AICostCalculator,
    AIInvocationTraceRecord,
    AIInvocationTraceStore,
    ModelPricingRecord,
    ModelPricingStore,
    PromptVersionRecord,
    PromptVersionStore,
    VerificationRoutingDecisionRecord,
    VerificationRoutingDecisionStore,
)
from flipradar_agent.storage import AgentStorage


class AIObservabilityTests(unittest.TestCase):
    def test_records_and_reads_routing_decision(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()
            store = VerificationRoutingDecisionStore(storage)

            decision_id = store.record(
                VerificationRoutingDecisionRecord(
                    scan_id="scan-1",
                    operation_id="operation-1",
                    stage="verify_evidence_relevance",
                    action="evidence_verify",
                    budget_class="standard",
                    reason_codes=("high_value_item", "active_sold_price_divergence"),
                    requested_verifiers=("evidence_ai",),
                    context={"estimated_item_value": 120.0},
                    created_at="2026-08-04T00:00:00Z",
                )
            )

            decision = store.get(decision_id)

        self.assertIsNotNone(decision)
        assert decision is not None
        self.assertEqual(decision.action, "evidence_verify")
        self.assertEqual(decision.budget_class, "standard")
        self.assertEqual(
            decision.reason_codes,
            ("high_value_item", "active_sold_price_divergence"),
        )
        self.assertEqual(decision.requested_verifiers, ("evidence_ai",))
        self.assertEqual(decision.context, {"estimated_item_value": 120.0})

    def test_records_and_updates_ai_invocation_trace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()
            routing_store = VerificationRoutingDecisionStore(storage)
            trace_store = AIInvocationTraceStore(storage)
            decision_id = routing_store.record(
                VerificationRoutingDecisionRecord(
                    scan_id="scan-1",
                    stage="normalize_identity",
                    action="identity_only",
                    budget_class="fast",
                    reason_codes=("marketplace_wrapper_pollution",),
                    requested_verifiers=("identity_ai",),
                )
            )

            trace_store.record(
                AIInvocationTraceRecord(
                    call_id="call-1",
                    scan_id="scan-1",
                    operation_id="operation-1",
                    task_type="identity_normalization",
                    provider="openai",
                    effective_provider="openai",
                    model="gpt-5.6-terra",
                    prompt_id="identity-normalizer",
                    prompt_version="v1",
                    schema_version="v1",
                    routing_decision_id=decision_id,
                    routing_reason_codes=("marketplace_wrapper_pollution",),
                    started_at="2026-08-04T00:00:00Z",
                    completed_at="2026-08-04T00:00:01Z",
                    latency_ms=1000,
                    input_tokens=1200,
                    output_tokens=120,
                    total_tokens=1320,
                    estimated_cost_usd=Decimal("0.004800"),
                    usage_status="available",
                    status="success",
                    decision_changed=True,
                    metadata={"identity_changed_from": "baseline"},
                )
            )
            trace_store.record(
                AIInvocationTraceRecord(
                    call_id="call-1",
                    scan_id="scan-1",
                    task_type="identity_normalization",
                    provider="openai",
                    effective_provider="openai",
                    model="gpt-5.6-terra",
                    prompt_id="identity-normalizer",
                    prompt_version="v1",
                    schema_version="v1",
                    routing_decision_id=decision_id,
                    routing_reason_codes=("marketplace_wrapper_pollution",),
                    started_at="2026-08-04T00:00:00Z",
                    completed_at="2026-08-04T00:00:02Z",
                    latency_ms=2000,
                    status="timeout",
                    fallback_used=True,
                    error_code="identity_provider_timeout",
                )
            )

            trace = trace_store.get("call-1")

        self.assertIsNotNone(trace)
        assert trace is not None
        self.assertEqual(trace.status, "timeout")
        self.assertTrue(trace.fallback_used)
        self.assertEqual(trace.latency_ms, 2000)
        self.assertEqual(trace.error_code, "identity_provider_timeout")
        self.assertEqual(
            trace.routing_reason_codes,
            ("marketplace_wrapper_pollution",),
        )

    def test_prompt_version_store_upserts_and_reads_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()
            store = PromptVersionStore(storage)

            store.upsert(
                PromptVersionRecord(
                    prompt_id="evidence-relevance",
                    prompt_version="v1",
                    schema_version="v1",
                    task_type="evidence_verification",
                    provider="openai",
                    model="gpt-5.6-terra",
                    max_output_tokens=500,
                    timeout_seconds=4.0,
                    prompt_sha256="abc123",
                    notes="initial bounded JSON verifier prompt",
                    created_at="2026-08-04T00:00:00Z",
                )
            )
            store.upsert(
                PromptVersionRecord(
                    prompt_id="evidence-relevance",
                    prompt_version="v1",
                    schema_version="v1",
                    task_type="evidence_verification",
                    provider="openai",
                    model="gpt-5.6-terra",
                    max_output_tokens=450,
                    timeout_seconds=3.5,
                    prompt_sha256="abc123",
                    notes="tightened token budget",
                    created_at="2026-08-04T00:00:01Z",
                )
            )

            prompt = store.get(
                prompt_id="evidence-relevance",
                prompt_version="v1",
                schema_version="v1",
                provider="openai",
                model="gpt-5.6-terra",
            )

        self.assertIsNotNone(prompt)
        assert prompt is not None
        self.assertEqual(prompt.max_output_tokens, 450)
        self.assertEqual(prompt.timeout_seconds, 3.5)
        self.assertEqual(prompt.notes, "tightened token budget")

    def test_model_pricing_store_returns_latest_pricing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()
            store = ModelPricingStore(storage)

            store.upsert(
                ModelPricingRecord(
                    provider="openai",
                    model="gpt-5.6-terra",
                    pricing_version="2026-08-01",
                    input_token_price_per_million_usd="2.00",
                    output_token_price_per_million_usd="12.00",
                    effective_at="2026-08-01T00:00:00Z",
                    created_at="2026-08-04T00:00:00Z",
                )
            )
            store.upsert(
                ModelPricingRecord(
                    provider="openai",
                    model="gpt-5.6-terra",
                    pricing_version="2026-08-04",
                    input_token_price_per_million_usd="2.50",
                    output_token_price_per_million_usd="15.00",
                    reasoning_token_price_per_million_usd="15.00",
                    effective_at="2026-08-04T00:00:00Z",
                    source_url="https://openai.com/index/gpt-5-6/",
                    created_at="2026-08-04T00:00:01Z",
                )
            )

            pricing = store.latest(provider="openai", model="gpt-5.6-terra")

        self.assertIsNotNone(pricing)
        assert pricing is not None
        self.assertEqual(pricing.pricing_version, "2026-08-04")
        self.assertEqual(pricing.input_token_price_per_million_usd, "2.50")
        self.assertEqual(pricing.output_token_price_per_million_usd, "15.00")
        self.assertEqual(pricing.source_url, "https://openai.com/index/gpt-5-6/")

    def test_cost_calculator_estimates_micro_usd_when_usage_and_pricing_exist(self) -> None:
        pricing = ModelPricingRecord(
            provider="openai",
            model="gpt-5.6-terra",
            pricing_version="2026-08-04",
            input_token_price_per_million_usd="2.50",
            output_token_price_per_million_usd="15.00",
            reasoning_token_price_per_million_usd="15.00",
            effective_at="2026-08-04T00:00:00Z",
        )

        estimate = AICostCalculator().estimate(
            pricing=pricing,
            input_tokens=1200,
            output_tokens=120,
            reasoning_tokens=30,
        )

        self.assertEqual(estimate, Decimal("0.005250"))

    def test_cost_calculator_returns_none_when_required_price_is_unavailable(self) -> None:
        pricing = ModelPricingRecord(
            provider="openai",
            model="unknown",
            pricing_version="missing-output-price",
            input_token_price_per_million_usd="2.50",
            output_token_price_per_million_usd=None,
            effective_at="2026-08-04T00:00:00Z",
        )

        estimate = AICostCalculator().estimate(
            pricing=pricing,
            input_tokens=100,
            output_tokens=100,
        )

        self.assertIsNone(estimate)


if __name__ == "__main__":
    unittest.main()
