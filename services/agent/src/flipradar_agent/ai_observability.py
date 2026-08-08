from __future__ import annotations

import json
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from .storage import AgentStorage


MICRO_USD = Decimal("0.000001")
TOKENS_PER_MILLION = Decimal("1000000")


@dataclass(frozen=True)
class AITraceContext:
    scan_id: str | None = None
    operation_id: str | None = None
    routing_decision_id: int | None = None
    routing_reason_codes: tuple[str, ...] = ()


_AI_TRACE_CONTEXT: ContextVar[AITraceContext] = ContextVar(
    "flipradar_ai_trace_context",
    default=AITraceContext(),
)


@dataclass(frozen=True)
class VerificationRoutingDecisionRecord:
    stage: str
    action: str
    budget_class: str
    scan_id: str | None = None
    operation_id: str | None = None
    reason_codes: tuple[str, ...] = ()
    requested_verifiers: tuple[str, ...] = ()
    context: dict[str, Any] | None = None
    created_at: str | None = None


@dataclass(frozen=True)
class AIInvocationTraceRecord:
    call_id: str
    task_type: str
    provider: str
    prompt_id: str
    prompt_version: str
    schema_version: str
    started_at: str
    status: str
    scan_id: str | None = None
    operation_id: str | None = None
    effective_provider: str | None = None
    model: str | None = None
    routing_decision_id: int | None = None
    routing_reason_codes: tuple[str, ...] = ()
    completed_at: str | None = None
    latency_ms: int | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    reasoning_tokens: int | None = None
    total_tokens: int | None = None
    estimated_cost_usd: Decimal | str | None = None
    usage_status: str = "unavailable"
    fallback_used: bool = False
    output_parse_status: str | None = None
    decision_changed: bool = False
    valuation_recalculated: bool = False
    error_code: str | None = None
    error_message: str | None = None
    metadata: dict[str, Any] | None = None


@dataclass(frozen=True)
class PromptVersionRecord:
    prompt_id: str
    prompt_version: str
    schema_version: str
    task_type: str
    provider: str
    model: str = ""
    max_output_tokens: int | None = None
    timeout_seconds: float | None = None
    prompt_sha256: str | None = None
    created_at: str | None = None
    notes: str | None = None


@dataclass(frozen=True)
class ModelPricingRecord:
    provider: str
    model: str
    pricing_version: str
    effective_at: str
    input_token_price_per_million_usd: Decimal | str | None = None
    output_token_price_per_million_usd: Decimal | str | None = None
    reasoning_token_price_per_million_usd: Decimal | str | None = None
    currency: str = "USD"
    source_url: str | None = None
    created_at: str | None = None


class VerificationRoutingDecisionStore:
    """Persist explainable AI-routing decisions."""

    def __init__(self, storage: AgentStorage) -> None:
        self.storage = storage

    def record(self, decision: VerificationRoutingDecisionRecord) -> int:
        created_at = decision.created_at or _now()
        with self.storage.connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO verification_routing_decisions (
                  scan_id,
                  operation_id,
                  stage,
                  action,
                  budget_class,
                  reason_codes_json,
                  requested_verifiers_json,
                  context_json,
                  created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    decision.scan_id,
                    decision.operation_id,
                    decision.stage,
                    decision.action,
                    decision.budget_class,
                    _json_array(decision.reason_codes),
                    _json_array(decision.requested_verifiers),
                    _json_or_none(decision.context),
                    created_at,
                ),
            )
            connection.commit()
            return int(cursor.lastrowid)

    def get(self, decision_id: int) -> VerificationRoutingDecisionRecord | None:
        with self.storage.connect() as connection:
            row = connection.execute(
                """
                SELECT scan_id,
                       operation_id,
                       stage,
                       action,
                       budget_class,
                       reason_codes_json,
                       requested_verifiers_json,
                       context_json,
                       created_at
                FROM verification_routing_decisions
                WHERE id = ?
                """,
                (decision_id,),
            ).fetchone()
        if row is None:
            return None
        return VerificationRoutingDecisionRecord(
            scan_id=row["scan_id"],
            operation_id=row["operation_id"],
            stage=row["stage"],
            action=row["action"],
            budget_class=row["budget_class"],
            reason_codes=tuple(_json_load(row["reason_codes_json"]) or []),
            requested_verifiers=tuple(
                _json_load(row["requested_verifiers_json"]) or []
            ),
            context=_json_load(row["context_json"]),
            created_at=row["created_at"],
        )


class AIInvocationTraceStore:
    """Persist one sanitized AI invocation trace per provider call."""

    def __init__(self, storage: AgentStorage) -> None:
        self.storage = storage

    def record(self, trace: AIInvocationTraceRecord) -> None:
        with self.storage.connect() as connection:
            connection.execute(
                """
                INSERT INTO ai_invocation_traces (
                  call_id,
                  scan_id,
                  operation_id,
                  task_type,
                  provider,
                  effective_provider,
                  model,
                  prompt_id,
                  prompt_version,
                  schema_version,
                  routing_decision_id,
                  routing_reason_codes_json,
                  started_at,
                  completed_at,
                  latency_ms,
                  input_tokens,
                  output_tokens,
                  reasoning_tokens,
                  total_tokens,
                  estimated_cost_usd,
                  usage_status,
                  status,
                  fallback_used,
                  output_parse_status,
                  decision_changed,
                  valuation_recalculated,
                  error_code,
                  error_message,
                  metadata_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(call_id) DO UPDATE SET
                  scan_id=excluded.scan_id,
                  operation_id=excluded.operation_id,
                  task_type=excluded.task_type,
                  provider=excluded.provider,
                  effective_provider=excluded.effective_provider,
                  model=excluded.model,
                  prompt_id=excluded.prompt_id,
                  prompt_version=excluded.prompt_version,
                  schema_version=excluded.schema_version,
                  routing_decision_id=excluded.routing_decision_id,
                  routing_reason_codes_json=excluded.routing_reason_codes_json,
                  started_at=excluded.started_at,
                  completed_at=excluded.completed_at,
                  latency_ms=excluded.latency_ms,
                  input_tokens=excluded.input_tokens,
                  output_tokens=excluded.output_tokens,
                  reasoning_tokens=excluded.reasoning_tokens,
                  total_tokens=excluded.total_tokens,
                  estimated_cost_usd=excluded.estimated_cost_usd,
                  usage_status=excluded.usage_status,
                  status=excluded.status,
                  fallback_used=excluded.fallback_used,
                  output_parse_status=excluded.output_parse_status,
                  decision_changed=excluded.decision_changed,
                  valuation_recalculated=excluded.valuation_recalculated,
                  error_code=excluded.error_code,
                  error_message=excluded.error_message,
                  metadata_json=excluded.metadata_json
                """,
                (
                    trace.call_id,
                    trace.scan_id,
                    trace.operation_id,
                    trace.task_type,
                    trace.provider,
                    trace.effective_provider,
                    trace.model,
                    trace.prompt_id,
                    trace.prompt_version,
                    trace.schema_version,
                    trace.routing_decision_id,
                    _json_array(trace.routing_reason_codes),
                    trace.started_at,
                    trace.completed_at,
                    trace.latency_ms,
                    trace.input_tokens,
                    trace.output_tokens,
                    trace.reasoning_tokens,
                    trace.total_tokens,
                    _decimal_or_none(trace.estimated_cost_usd),
                    trace.usage_status,
                    trace.status,
                    _bool_int(trace.fallback_used),
                    trace.output_parse_status,
                    _bool_int(trace.decision_changed),
                    _bool_int(trace.valuation_recalculated),
                    trace.error_code,
                    trace.error_message,
                    _json_or_none(trace.metadata),
                ),
            )
            connection.commit()

    def get(self, call_id: str) -> AIInvocationTraceRecord | None:
        with self.storage.connect() as connection:
            row = connection.execute(
                """
                SELECT call_id,
                       scan_id,
                       operation_id,
                       task_type,
                       provider,
                       effective_provider,
                       model,
                       prompt_id,
                       prompt_version,
                       schema_version,
                       routing_decision_id,
                       routing_reason_codes_json,
                       started_at,
                       completed_at,
                       latency_ms,
                       input_tokens,
                       output_tokens,
                       reasoning_tokens,
                       total_tokens,
                       estimated_cost_usd,
                       usage_status,
                       status,
                       fallback_used,
                       output_parse_status,
                       decision_changed,
                       valuation_recalculated,
                       error_code,
                       error_message,
                       metadata_json
                FROM ai_invocation_traces
                WHERE call_id = ?
                """,
                (call_id,),
            ).fetchone()
        if row is None:
            return None
        return AIInvocationTraceRecord(
            call_id=row["call_id"],
            scan_id=row["scan_id"],
            operation_id=row["operation_id"],
            task_type=row["task_type"],
            provider=row["provider"],
            effective_provider=row["effective_provider"],
            model=row["model"],
            prompt_id=row["prompt_id"],
            prompt_version=row["prompt_version"],
            schema_version=row["schema_version"],
            routing_decision_id=row["routing_decision_id"],
            routing_reason_codes=tuple(
                _json_load(row["routing_reason_codes_json"]) or []
            ),
            started_at=row["started_at"],
            completed_at=row["completed_at"],
            latency_ms=row["latency_ms"],
            input_tokens=row["input_tokens"],
            output_tokens=row["output_tokens"],
            reasoning_tokens=row["reasoning_tokens"],
            total_tokens=row["total_tokens"],
            estimated_cost_usd=row["estimated_cost_usd"],
            usage_status=row["usage_status"],
            status=row["status"],
            fallback_used=bool(row["fallback_used"]),
            output_parse_status=row["output_parse_status"],
            decision_changed=bool(row["decision_changed"]),
            valuation_recalculated=bool(row["valuation_recalculated"]),
            error_code=row["error_code"],
            error_message=row["error_message"],
            metadata=_json_load(row["metadata_json"]),
        )


class PromptVersionStore:
    """Persist prompt/schema version metadata for traceability."""

    def __init__(self, storage: AgentStorage) -> None:
        self.storage = storage

    def upsert(self, prompt: PromptVersionRecord) -> None:
        created_at = prompt.created_at or _now()
        with self.storage.connect() as connection:
            connection.execute(
                """
                INSERT INTO ai_prompt_versions (
                  prompt_id,
                  prompt_version,
                  schema_version,
                  task_type,
                  provider,
                  model,
                  max_output_tokens,
                  timeout_seconds,
                  prompt_sha256,
                  created_at,
                  notes
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(
                  prompt_id,
                  prompt_version,
                  schema_version,
                  provider,
                  model
                ) DO UPDATE SET
                  task_type=excluded.task_type,
                  max_output_tokens=excluded.max_output_tokens,
                  timeout_seconds=excluded.timeout_seconds,
                  prompt_sha256=excluded.prompt_sha256,
                  notes=excluded.notes
                """,
                (
                    prompt.prompt_id,
                    prompt.prompt_version,
                    prompt.schema_version,
                    prompt.task_type,
                    prompt.provider,
                    prompt.model,
                    prompt.max_output_tokens,
                    prompt.timeout_seconds,
                    prompt.prompt_sha256,
                    created_at,
                    prompt.notes,
                ),
            )
            connection.commit()

    def get(
        self,
        *,
        prompt_id: str,
        prompt_version: str,
        schema_version: str,
        provider: str,
        model: str = "",
    ) -> PromptVersionRecord | None:
        with self.storage.connect() as connection:
            row = connection.execute(
                """
                SELECT prompt_id,
                       prompt_version,
                       schema_version,
                       task_type,
                       provider,
                       model,
                       max_output_tokens,
                       timeout_seconds,
                       prompt_sha256,
                       created_at,
                       notes
                FROM ai_prompt_versions
                WHERE prompt_id = ?
                  AND prompt_version = ?
                  AND schema_version = ?
                  AND provider = ?
                  AND model = ?
                """,
                (prompt_id, prompt_version, schema_version, provider, model),
            ).fetchone()
        if row is None:
            return None
        return PromptVersionRecord(
            prompt_id=row["prompt_id"],
            prompt_version=row["prompt_version"],
            schema_version=row["schema_version"],
            task_type=row["task_type"],
            provider=row["provider"],
            model=row["model"],
            max_output_tokens=row["max_output_tokens"],
            timeout_seconds=row["timeout_seconds"],
            prompt_sha256=row["prompt_sha256"],
            created_at=row["created_at"],
            notes=row["notes"],
        )


class ModelPricingStore:
    """Persist model pricing metadata used by AI cost estimation."""

    def __init__(self, storage: AgentStorage) -> None:
        self.storage = storage

    def upsert(self, pricing: ModelPricingRecord) -> None:
        created_at = pricing.created_at or _now()
        with self.storage.connect() as connection:
            connection.execute(
                """
                INSERT INTO ai_model_pricing (
                  provider,
                  model,
                  pricing_version,
                  input_token_price_per_million_usd,
                  output_token_price_per_million_usd,
                  reasoning_token_price_per_million_usd,
                  currency,
                  effective_at,
                  source_url,
                  created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(provider, model, pricing_version) DO UPDATE SET
                  input_token_price_per_million_usd=excluded.input_token_price_per_million_usd,
                  output_token_price_per_million_usd=excluded.output_token_price_per_million_usd,
                  reasoning_token_price_per_million_usd=excluded.reasoning_token_price_per_million_usd,
                  currency=excluded.currency,
                  effective_at=excluded.effective_at,
                  source_url=excluded.source_url
                """,
                (
                    pricing.provider,
                    pricing.model,
                    pricing.pricing_version,
                    _decimal_or_none(pricing.input_token_price_per_million_usd),
                    _decimal_or_none(pricing.output_token_price_per_million_usd),
                    _decimal_or_none(pricing.reasoning_token_price_per_million_usd),
                    pricing.currency,
                    pricing.effective_at,
                    pricing.source_url,
                    created_at,
                ),
            )
            connection.commit()

    def latest(self, *, provider: str, model: str) -> ModelPricingRecord | None:
        with self.storage.connect() as connection:
            row = connection.execute(
                """
                SELECT provider,
                       model,
                       pricing_version,
                       input_token_price_per_million_usd,
                       output_token_price_per_million_usd,
                       reasoning_token_price_per_million_usd,
                       currency,
                       effective_at,
                       source_url,
                       created_at
                FROM ai_model_pricing
                WHERE provider = ? AND model = ?
                ORDER BY effective_at DESC, created_at DESC
                LIMIT 1
                """,
                (provider, model),
            ).fetchone()
        if row is None:
            return None
        return ModelPricingRecord(
            provider=row["provider"],
            model=row["model"],
            pricing_version=row["pricing_version"],
            input_token_price_per_million_usd=row[
                "input_token_price_per_million_usd"
            ],
            output_token_price_per_million_usd=row[
                "output_token_price_per_million_usd"
            ],
            reasoning_token_price_per_million_usd=row[
                "reasoning_token_price_per_million_usd"
            ],
            currency=row["currency"],
            effective_at=row["effective_at"],
            source_url=row["source_url"],
            created_at=row["created_at"],
        )


class AICostCalculator:
    """Estimate AI call cost from persisted token usage and pricing metadata."""

    def estimate(
        self,
        *,
        pricing: ModelPricingRecord,
        input_tokens: int | None,
        output_tokens: int | None,
        reasoning_tokens: int | None = None,
    ) -> Decimal | None:
        total = Decimal("0")
        for tokens, price in (
            (input_tokens, pricing.input_token_price_per_million_usd),
            (output_tokens, pricing.output_token_price_per_million_usd),
            (reasoning_tokens, pricing.reasoning_token_price_per_million_usd),
        ):
            if tokens is None:
                continue
            if tokens < 0:
                return None
            if tokens == 0:
                continue
            decimal_price = _decimal_value(price)
            if decimal_price is None:
                return None
            total += (Decimal(tokens) / TOKENS_PER_MILLION) * decimal_price
        return total.quantize(MICRO_USD)


@contextmanager
def ai_trace_context(
    *,
    scan_id: str | None = None,
    operation_id: str | None = None,
    routing_decision_id: int | None = None,
    routing_reason_codes: tuple[str, ...] = (),
):
    existing = current_ai_trace_context()
    token = _AI_TRACE_CONTEXT.set(
        AITraceContext(
            scan_id=scan_id if scan_id is not None else existing.scan_id,
            operation_id=(
                operation_id if operation_id is not None else existing.operation_id
            ),
            routing_decision_id=(
                routing_decision_id
                if routing_decision_id is not None
                else existing.routing_decision_id
            ),
            routing_reason_codes=(
                routing_reason_codes or existing.routing_reason_codes
            ),
        )
    )
    try:
        yield
    finally:
        _AI_TRACE_CONTEXT.reset(token)


def current_ai_trace_context() -> AITraceContext:
    return _AI_TRACE_CONTEXT.get()


def estimate_cost_from_pricing_store(
    *,
    pricing_store: ModelPricingStore | None,
    cost_calculator: AICostCalculator | None,
    provider: str,
    model: str | None,
    input_tokens: int | None,
    output_tokens: int | None,
    reasoning_tokens: int | None,
) -> Decimal | None:
    if pricing_store is None or cost_calculator is None or not model:
        return None
    pricing = pricing_store.latest(provider=provider, model=model)
    if pricing is None:
        return None
    return cost_calculator.estimate(
        pricing=pricing,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        reasoning_tokens=reasoning_tokens,
    )


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _json_array(value: tuple[str, ...]) -> str:
    return json.dumps(list(value), sort_keys=True)


def _json_or_none(value: object) -> str | None:
    if value is None:
        return None
    return json.dumps(value, sort_keys=True)


def _json_load(value: str | None) -> Any:
    if value is None:
        return None
    return json.loads(value)


def _bool_int(value: bool) -> int:
    return 1 if value else 0


def _decimal_or_none(value: Decimal | str | None) -> str | None:
    decimal_value = _decimal_value(value)
    if decimal_value is None:
        return None
    return format(decimal_value, "f")


def _decimal_value(value: Decimal | str | None) -> Decimal | None:
    if value is None:
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
