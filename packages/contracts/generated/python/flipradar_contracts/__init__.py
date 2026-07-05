"""Generated from schema/api.schema.json. Do not edit."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, ConfigDict

class Money(BaseModel):
    model_config = ConfigDict(extra="forbid")
    amount: str
    currency: Literal["USD"]

class Candidate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_id: str
    display_name: str
    condition: Literal["carded"]
    confidence: float
    thumbnail_url: str | None = None
    identity_anchors: list[str] | None = None
    identity_aliases: list[str] | None = None

class PriceEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")
    evidence_kind: Literal["active_listing_proxy", "sold_transaction"]
    price_basis: Literal["active_asking", "current_bid", "sold_item_price"]
    amount: Money
    source: str
    provider_item_ref: str
    retrieved_at: str
    identity_match: float
    provider_operation: str
    provider_endpoint: str
    marketplace: str
    sold_at: str | None = None
    source_title: str | None = None

class PriceInterval(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lower: Money
    center: Money
    upper: Money
    sample_count: int

class ValuationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    evidence_kind: Literal["active_listing_proxy", "sold_transaction"]
    primary_basis: Literal["active_asking", "sold_item_price"]
    primary_interval: PriceInterval
    estimated_net_profit: Money | None = None
    max_bid: Money
    overall_confidence: float
    policy_version: str
    effective_parameters: dict[str, str | int | float | bool]
    not_sold_history: bool

class DomainError(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Literal["AUTO_MODE_UNSUPPORTED", "IDENTIFICATION_UNCERTAIN", "UNSUPPORTED_OR_UNRECOGNIZED_ITEM", "RECOGNITION_TIMEOUT", "RECOGNITION_ERROR", "EBAY_AUTH_FAILED", "COMP_AUTH_FAILED", "COMP_RATE_LIMITED", "COMP_TIMEOUT", "COMP_PROVIDER_ERROR", "COMP_RESPONSE_INVALID", "INSUFFICIENT_ACTIVE_LISTING_REFERENCES", "INSUFFICIENT_SOLD_REFERENCES", "CLIENT_DEADLINE_EXCEEDED", "SERVER_DEADLINE_EXCEEDED"]
    message: str
    retryable: bool

class StageTiming(BaseModel):
    model_config = ConfigDict(extra="forbid")
    stage: Literal["recognize_item", "retrieve_comps", "calculate_valuation"]
    duration_ms: int
    status: Literal["success", "skipped", "error"]

class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["ready", "not_ready"]
    capabilities: list[Literal["live", "fixture"]]
    recognition_mode: Literal["demo", "live"]
    recognition_adapter: str
    active_price_provider: str

class ScanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scan_id: str
    mode: Literal["manual", "auto"]
    contemplated_bid: Money | None = None
    captured_at: str
    execution_mode: Literal["live", "fixture"]

class ScanResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scan_id: str
    execution_mode: Literal["live", "fixture"]
    status: Literal["complete", "degraded"]
    candidates: list[Candidate]
    evidence: list[PriceEvidence]
    valuation: ValuationResult | None = None
    error: DomainError | None = None
    warnings: list[str] | None = None
    timings: list[StageTiming]
    recognition_mode: Literal["demo", "live"]
    recognition_adapter: str

class ScanAccepted(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scan_id: str
    execution_mode: Literal["live", "fixture"]
    state: Literal["captured"]
    sequence: int
    poll_url: str
    poll_after_ms: int

class ScanProgressResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scan_id: str
    execution_mode: Literal["live", "fixture"]
    state: Literal["captured", "recognized", "fast_priced", "sold_priced", "completed", "degraded"]
    sequence: int
    candidates: list[Candidate]
    evidence: list[PriceEvidence]
    valuation: ValuationResult | None = None
    error: DomainError | None = None
    warnings: list[str]
    timings: list[StageTiming]
    recognition_mode: Literal["demo", "live"]
    recognition_adapter: str
    updated_at: str

__all__ = ["Money", "Candidate", "PriceEvidence", "PriceInterval", "ValuationResult", "DomainError", "StageTiming", "HealthResponse", "ScanRequest", "ScanResult", "ScanAccepted", "ScanProgressResult"]
