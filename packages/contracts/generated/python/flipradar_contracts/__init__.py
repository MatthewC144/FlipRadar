"""Generated from schema/api.schema.json. Do not edit."""

from __future__ import annotations

from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field

class Money(BaseModel):
    model_config = ConfigDict(extra="forbid")
    amount: Annotated[str, Field(pattern="^-?(0|[1-9][0-9]*)(\\.[0-9]{1,2})?$")]
    currency: Literal["USD"]

class Candidate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_id: Annotated[str, Field(min_length=1, max_length=128)]
    display_name: Annotated[str, Field(min_length=1, max_length=256)]
    condition: Literal["carded"]
    confidence: Annotated[float, Field(ge=0, le=1)]
    thumbnail_url: Annotated[str, Field(max_length=2048)] | None = None
    identity_anchors: list[Annotated[str, Field(min_length=1, max_length=64)]] | None = None
    identity_aliases: list[Annotated[str, Field(min_length=1, max_length=64)]] | None = None

class PriceEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")
    evidence_kind: Literal["active_listing_proxy", "sold_transaction"]
    price_basis: Literal["active_asking", "current_bid", "sold_item_price"]
    amount: Money
    source: Annotated[str, Field(min_length=1, max_length=64)]
    provider_item_ref: Annotated[str, Field(min_length=1, max_length=256)]
    retrieved_at: str
    identity_match: Annotated[float, Field(ge=0, le=1)]
    provider_operation: Annotated[str, Field(min_length=1, max_length=128)]
    provider_endpoint: Annotated[str, Field(min_length=1, max_length=256)]
    marketplace: Annotated[str, Field(min_length=1, max_length=32)]
    sold_at: str | None = None
    source_title: Annotated[str, Field(min_length=1, max_length=512)] | None = None
    image_url: Annotated[str, Field(min_length=1, max_length=2048)] | None = None

class ProductIdentity(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: Annotated[str, Field(min_length=1, max_length=64)]
    brand: Annotated[str, Field(min_length=1, max_length=64)]
    product_family: Annotated[str, Field(min_length=1, max_length=96)] | None = None
    casting: Annotated[str, Field(min_length=1, max_length=128)] | None = None
    model_name: Annotated[str, Field(min_length=1, max_length=128)] | None = None
    release_year: Annotated[int, Field(ge=1900, le=2100)] | None = None
    series: Annotated[str, Field(min_length=1, max_length=128)] | None = None
    subseries: Annotated[str, Field(min_length=1, max_length=128)] | None = None
    color: Annotated[str, Field(min_length=1, max_length=64)] | None = None
    finish: Annotated[str, Field(min_length=1, max_length=64)] | None = None
    wheel_variant: Annotated[str, Field(min_length=1, max_length=96)] | None = None
    rarity_variant: Annotated[str, Field(min_length=1, max_length=96)] | None = None
    packaging: Annotated[str, Field(min_length=1, max_length=64)] | None = None
    condition: Annotated[str, Field(min_length=1, max_length=64)] | None = None
    region: Annotated[str, Field(min_length=1, max_length=64)] | None = None
    retailer_exclusive: Annotated[str, Field(min_length=1, max_length=96)] | None = None
    identifiers: list[Annotated[str, Field(min_length=1, max_length=64)]] | None = None
    source_candidate_ids: list[Annotated[str, Field(min_length=1, max_length=128)]]
    field_confidence: dict[str, str | int | float | bool]
    uncertain_fields: list[Annotated[str, Field(min_length=1, max_length=64)]]
    normalization_provider: Annotated[str, Field(min_length=1, max_length=128)]
    identity_version: Annotated[str, Field(min_length=1, max_length=64)]

class PricingQueryPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    primary_query: Annotated[str, Field(min_length=1, max_length=160)]
    fallback_queries: list[Annotated[str, Field(min_length=1, max_length=160)]]
    required_anchors: list[Annotated[str, Field(min_length=1, max_length=96)]]
    optional_anchors: list[Annotated[str, Field(min_length=1, max_length=96)]]
    excluded_terms: list[Annotated[str, Field(min_length=1, max_length=64)]]
    packaging_filter: Annotated[str, Field(min_length=1, max_length=64)] | None = None
    condition_filter: Annotated[str, Field(min_length=1, max_length=64)] | None = None
    variant_filter: Annotated[str, Field(min_length=1, max_length=96)] | None = None
    query_version: Annotated[str, Field(min_length=1, max_length=64)]

class EvidenceDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    evidence_id: Annotated[str, Field(min_length=1, max_length=256)]
    accepted: bool
    relevance_score: Annotated[float, Field(ge=0, le=1)]
    matched_anchors: list[Annotated[str, Field(min_length=1, max_length=96)]]
    missing_anchors: list[Annotated[str, Field(min_length=1, max_length=96)]]
    conflicting_fields: list[Annotated[str, Field(min_length=1, max_length=96)]]
    rejection_reasons: list[Annotated[str, Field(min_length=1, max_length=96)]]
    risk_flags: list[Annotated[str, Field(min_length=1, max_length=96)]] | None = None
    verifier_provider: Annotated[str, Field(min_length=1, max_length=128)]
    verifier_version: Annotated[str, Field(min_length=1, max_length=64)]
    evidence_kind: Literal["active_listing_proxy", "sold_transaction"] | None = None
    source_title: Annotated[str, Field(min_length=1, max_length=512)] | None = None

class PriceInterval(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lower: Money
    center: Money
    upper: Money
    sample_count: Annotated[int, Field(ge=1)]

class ValuationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    evidence_kind: Literal["active_listing_proxy", "sold_transaction"]
    primary_basis: Literal["active_asking", "sold_item_price"]
    primary_interval: PriceInterval
    estimated_net_profit: Money | None = None
    max_bid: Money
    overall_confidence: Annotated[float, Field(ge=0, le=1)]
    policy_version: Annotated[str, Field(min_length=1)]
    effective_parameters: dict[str, str | int | float | bool]
    not_sold_history: bool

class DomainError(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Literal["AUTO_MODE_UNSUPPORTED", "IDENTIFICATION_UNCERTAIN", "NEEDS_CASTING_CONFIRMATION", "INSUFFICIENT_IDENTITY", "UNSUPPORTED_OR_UNRECOGNIZED_ITEM", "RECOGNITION_TIMEOUT", "RECOGNITION_ERROR", "EBAY_AUTH_FAILED", "COMP_AUTH_FAILED", "COMP_RATE_LIMITED", "COMP_TIMEOUT", "COMP_PROVIDER_ERROR", "COMP_RESPONSE_INVALID", "INSUFFICIENT_ACTIVE_LISTING_REFERENCES", "INSUFFICIENT_SOLD_REFERENCES", "CLIENT_DEADLINE_EXCEEDED", "SCAN_INTERRUPTED", "SERVER_DEADLINE_EXCEEDED"]
    message: Annotated[str, Field(min_length=1, max_length=256)]
    retryable: bool

class StageTiming(BaseModel):
    model_config = ConfigDict(extra="forbid")
    stage: Literal["subject_crop", "recognize_item", "normalize_identity", "build_pricing_query_plan", "verify_evidence_relevance", "verify_candidate", "retrieve_comps", "calculate_valuation", "retrieve_repriced_comps", "calculate_repriced_valuation"]
    duration_ms: Annotated[int, Field(ge=0)]
    status: Literal["success", "skipped", "error"]

class WorkflowDiagnostics(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider_state: Literal["not_started", "running", "waiting_provider", "priced_from_cache", "retrieved", "valued", "degraded"] | None = None
    recognition_cache_state: Literal["disabled", "not_checked", "miss", "fresh_hit", "stale_hit", "stale_refresh", "expired"] | None = None
    comp_cache_state: Literal["disabled", "not_checked", "miss", "fresh_hit", "stale_hit", "stale_refresh", "expired"] | None = None
    ai_identity_status: Literal["pending", "no_candidate", "low_confidence", "candidate_available", "confirmed"] | None = None
    ai_identity_summary: Annotated[str, Field(min_length=1, max_length=256)] | None = None
    top_candidate_confidence: Annotated[float, Field(ge=0, le=1)] | None = None
    identity_anchor_count: Annotated[int, Field(ge=0)] | None = None
    candidate_count: Annotated[int, Field(ge=0)] | None = None
    evidence_count: Annotated[int, Field(ge=0)] | None = None
    active_evidence_count: Annotated[int, Field(ge=0)] | None = None
    sold_lookup_status: Literal["disabled", "pending", "failed", "unavailable", "review", "available"] | None = None
    sold_evidence_count: Annotated[int, Field(ge=0)] | None = None
    price_source: Literal["none", "active_listing_proxy", "sold_transaction", "mixed"] | None = None
    selected_candidate_name: Annotated[str, Field(min_length=1, max_length=256)] | None = None
    selected_pricing_keyword: Annotated[str, Field(min_length=1, max_length=160)] | None = None
    identity_normalizer_provider: Annotated[str, Field(min_length=1, max_length=128)] | None = None
    requested_identity_provider: Annotated[str, Field(min_length=1, max_length=128)] | None = None
    effective_identity_provider: Annotated[str, Field(min_length=1, max_length=128)] | None = None
    identity_provider_fallback_reason: Annotated[str, Field(min_length=1, max_length=256)] | None = None
    normalized_identity: Annotated[str, Field(min_length=1, max_length=160)] | None = None
    identity_version: Annotated[str, Field(min_length=1, max_length=64)] | None = None
    pricing_query_version: Annotated[str, Field(min_length=1, max_length=64)] | None = None
    primary_pricing_query: Annotated[str, Field(min_length=1, max_length=160)] | None = None
    required_pricing_anchors: list[Annotated[str, Field(min_length=1, max_length=96)]] | None = None
    risk_explanation: Annotated[str, Field(min_length=1, max_length=256)] | None = None
    sold_raw_count: Annotated[int, Field(ge=0)] | None = None
    sold_accepted_count: Annotated[int, Field(ge=0)] | None = None
    sold_rejected_count: Annotated[int, Field(ge=0)] | None = None
    sold_rejection_reasons: list[Annotated[str, Field(min_length=1, max_length=96)]] | None = None
    evidence_relevance_provider: Annotated[str, Field(min_length=1, max_length=128)] | None = None
    requested_evidence_verifier_provider: Annotated[str, Field(min_length=1, max_length=128)] | None = None
    effective_evidence_verifier_provider: Annotated[str, Field(min_length=1, max_length=128)] | None = None
    evidence_verifier_fallback_reason: Annotated[str, Field(min_length=1, max_length=256)] | None = None
    evidence_raw_count: Annotated[int, Field(ge=0)] | None = None
    evidence_accepted_count: Annotated[int, Field(ge=0)] | None = None
    evidence_rejected_count: Annotated[int, Field(ge=0)] | None = None
    evidence_rejection_reasons: list[Annotated[str, Field(min_length=1, max_length=96)]] | None = None
    requested_recognition_provider: Annotated[str, Field(min_length=1, max_length=128)] | None = None
    effective_recognition_provider: Annotated[str, Field(min_length=1, max_length=128)] | None = None
    requested_comp_provider: Annotated[str, Field(min_length=1, max_length=128)] | None = None
    effective_comp_provider: Annotated[str, Field(min_length=1, max_length=128)] | None = None
    requested_verifier_provider: Annotated[str, Field(min_length=1, max_length=128)] | None = None
    effective_verifier_provider: Annotated[str, Field(min_length=1, max_length=128)] | None = None
    verifier_fallback_reason: Annotated[str, Field(min_length=1, max_length=256)] | None = None
    risk_flags: list[Annotated[str, Field(min_length=1, max_length=64)]] | None = None

class ProgressTraceSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lifecycle_phase: Literal["capture", "recognition", "identity", "pricing", "verification", "repricing", "late_sold", "terminal"]
    emitted_by: Literal["api_route", "langgraph", "scan_service", "identity_correction", "late_sold_refresh", "ai_refinement"]
    state_reason: Literal["frame_captured", "recognition_success", "recognition_unavailable", "identity_gate_blocked", "fast_price_ready", "valuation_ready", "verifier_pending", "verifier_completed", "repricing_started", "repricing_completed", "late_sold_completed", "late_sold_unavailable", "scan_completed", "scan_degraded", "identity_correction_priced", "ai_refinement_completed", "unknown"]
    terminal: bool
    user_visible: bool
    parent_sequence: Annotated[int, Field(ge=0)] | None = None

class CandidateVerificationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    verifier_id: Annotated[str, Field(min_length=1, max_length=128)]
    status: Literal["confirmed", "ambiguous", "rejected", "insufficient_image_quality"]
    selected_candidate_index: Annotated[int, Field(ge=0, le=2)] | None = None
    confidence: Annotated[float, Field(ge=0, le=1)]
    pricing_allowed: bool
    supporting_evidence: list[Annotated[str, Field(min_length=1, max_length=160)]]
    conflicts: list[Annotated[str, Field(min_length=1, max_length=160)]]
    missing_evidence: list[Annotated[str, Field(min_length=1, max_length=160)]]

class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["ready", "not_ready"]
    capabilities: list[Literal["live", "fixture"]]
    recognition_mode: Literal["demo", "live"]
    recognition_adapter: Annotated[str, Field(min_length=1, max_length=128)]
    active_price_provider: Annotated[str, Field(min_length=1, max_length=160)]

class ScanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scan_id: str
    mode: Literal["manual", "auto"]
    contemplated_bid: Money | None = None
    captured_at: str
    execution_mode: Literal["live", "fixture"]

class IdentityCorrectionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    product_identity: ProductIdentity
    contemplated_bid: Money | None = None

class ScanResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scan_id: str
    execution_mode: Literal["live", "fixture"]
    status: Literal["complete", "degraded"]
    candidates: list[Candidate]
    evidence: list[PriceEvidence]
    evidence_decisions: list[EvidenceDecision] | None = None
    valuation: ValuationResult | None = None
    error: DomainError | None = None
    warnings: list[Annotated[str, Field(min_length=1, max_length=256)]] | None = None
    timings: list[StageTiming]
    trace_summary: ProgressTraceSummary | None = None
    diagnostics: WorkflowDiagnostics | None = None
    product_identity: ProductIdentity | None = None
    pricing_query_plan: PricingQueryPlan | None = None
    candidate_verification: CandidateVerificationResult | None = None
    recognition_mode: Literal["demo", "live"]
    recognition_adapter: Annotated[str, Field(min_length=1, max_length=128)]

class ScanAccepted(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scan_id: str
    execution_mode: Literal["live", "fixture"]
    state: Literal["captured"]
    sequence: Annotated[int, Field(ge=0)]
    poll_url: Annotated[str, Field(min_length=1, max_length=256)]
    poll_after_ms: Annotated[int, Field(ge=0, le=5000)]

class ScanProgressResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scan_id: str
    execution_mode: Literal["live", "fixture"]
    state: Literal["captured", "recognized", "verification_pending", "verified", "fast_priced", "repricing", "sold_priced", "completed", "degraded"]
    sequence: Annotated[int, Field(ge=0)]
    candidates: list[Candidate]
    evidence: list[PriceEvidence]
    evidence_decisions: list[EvidenceDecision] | None = None
    valuation: ValuationResult | None = None
    error: DomainError | None = None
    warnings: list[Annotated[str, Field(min_length=1, max_length=256)]]
    timings: list[StageTiming]
    trace_summary: ProgressTraceSummary | None = None
    diagnostics: WorkflowDiagnostics | None = None
    product_identity: ProductIdentity | None = None
    pricing_query_plan: PricingQueryPlan | None = None
    candidate_verification: CandidateVerificationResult | None = None
    recognition_mode: Literal["demo", "live"]
    recognition_adapter: Annotated[str, Field(min_length=1, max_length=128)]
    updated_at: str

__all__ = ["Money", "Candidate", "PriceEvidence", "ProductIdentity", "PricingQueryPlan", "EvidenceDecision", "PriceInterval", "ValuationResult", "DomainError", "StageTiming", "WorkflowDiagnostics", "ProgressTraceSummary", "CandidateVerificationResult", "HealthResponse", "ScanRequest", "IdentityCorrectionRequest", "ScanResult", "ScanAccepted", "ScanProgressResult"]
