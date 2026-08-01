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
    image_url: str | None = None

class ProductIdentity(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: str
    brand: str
    product_family: str | None = None
    casting: str | None = None
    model_name: str | None = None
    release_year: int | None = None
    series: str | None = None
    subseries: str | None = None
    color: str | None = None
    finish: str | None = None
    wheel_variant: str | None = None
    rarity_variant: str | None = None
    packaging: str | None = None
    condition: str | None = None
    region: str | None = None
    retailer_exclusive: str | None = None
    identifiers: list[str] | None = None
    source_candidate_ids: list[str]
    field_confidence: dict[str, str | int | float | bool]
    uncertain_fields: list[str]
    normalization_provider: str
    identity_version: str

class PricingQueryPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    primary_query: str
    fallback_queries: list[str]
    required_anchors: list[str]
    optional_anchors: list[str]
    excluded_terms: list[str]
    packaging_filter: str | None = None
    condition_filter: str | None = None
    variant_filter: str | None = None
    query_version: str

class EvidenceDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    evidence_id: str
    accepted: bool
    relevance_score: float
    matched_anchors: list[str]
    missing_anchors: list[str]
    conflicting_fields: list[str]
    rejection_reasons: list[str]
    risk_flags: list[str] | None = None
    verifier_provider: str
    verifier_version: str
    evidence_kind: Literal["active_listing_proxy", "sold_transaction"] | None = None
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
    code: Literal["AUTO_MODE_UNSUPPORTED", "IDENTIFICATION_UNCERTAIN", "NEEDS_CASTING_CONFIRMATION", "INSUFFICIENT_IDENTITY", "UNSUPPORTED_OR_UNRECOGNIZED_ITEM", "RECOGNITION_TIMEOUT", "RECOGNITION_ERROR", "EBAY_AUTH_FAILED", "COMP_AUTH_FAILED", "COMP_RATE_LIMITED", "COMP_TIMEOUT", "COMP_PROVIDER_ERROR", "COMP_RESPONSE_INVALID", "INSUFFICIENT_ACTIVE_LISTING_REFERENCES", "INSUFFICIENT_SOLD_REFERENCES", "CLIENT_DEADLINE_EXCEEDED", "SERVER_DEADLINE_EXCEEDED"]
    message: str
    retryable: bool

class StageTiming(BaseModel):
    model_config = ConfigDict(extra="forbid")
    stage: Literal["subject_crop", "recognize_item", "normalize_identity", "build_pricing_query_plan", "verify_evidence_relevance", "verify_candidate", "retrieve_comps", "calculate_valuation", "retrieve_repriced_comps", "calculate_repriced_valuation"]
    duration_ms: int
    status: Literal["success", "skipped", "error"]

class WorkflowDiagnostics(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider_state: Literal["not_started", "running", "waiting_provider", "priced_from_cache", "retrieved", "valued", "degraded"] | None = None
    recognition_cache_state: Literal["disabled", "not_checked", "miss", "fresh_hit", "stale_hit", "stale_refresh", "expired"] | None = None
    comp_cache_state: Literal["disabled", "not_checked", "miss", "fresh_hit", "stale_hit", "stale_refresh", "expired"] | None = None
    ai_identity_status: Literal["pending", "no_candidate", "low_confidence", "candidate_available", "confirmed"] | None = None
    ai_identity_summary: str | None = None
    top_candidate_confidence: float | None = None
    identity_anchor_count: int | None = None
    candidate_count: int | None = None
    evidence_count: int | None = None
    active_evidence_count: int | None = None
    sold_evidence_count: int | None = None
    price_source: Literal["none", "active_listing_proxy", "sold_transaction", "mixed"] | None = None
    selected_candidate_name: str | None = None
    selected_pricing_keyword: str | None = None
    identity_normalizer_provider: str | None = None
    requested_identity_provider: str | None = None
    effective_identity_provider: str | None = None
    identity_provider_fallback_reason: str | None = None
    normalized_identity: str | None = None
    identity_version: str | None = None
    pricing_query_version: str | None = None
    primary_pricing_query: str | None = None
    required_pricing_anchors: list[str] | None = None
    risk_explanation: str | None = None
    sold_raw_count: int | None = None
    sold_accepted_count: int | None = None
    sold_rejected_count: int | None = None
    sold_rejection_reasons: list[str] | None = None
    evidence_relevance_provider: str | None = None
    requested_evidence_verifier_provider: str | None = None
    effective_evidence_verifier_provider: str | None = None
    evidence_verifier_fallback_reason: str | None = None
    evidence_raw_count: int | None = None
    evidence_accepted_count: int | None = None
    evidence_rejected_count: int | None = None
    evidence_rejection_reasons: list[str] | None = None
    requested_recognition_provider: str | None = None
    effective_recognition_provider: str | None = None
    requested_comp_provider: str | None = None
    effective_comp_provider: str | None = None
    requested_verifier_provider: str | None = None
    effective_verifier_provider: str | None = None
    verifier_fallback_reason: str | None = None
    risk_flags: list[str] | None = None

class ProgressTraceSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lifecycle_phase: Literal["capture", "recognition", "identity", "pricing", "verification", "repricing", "late_sold", "terminal"]
    emitted_by: Literal["api_route", "langgraph", "scan_service", "identity_correction", "late_sold_refresh", "ai_refinement"]
    state_reason: Literal["frame_captured", "recognition_success", "recognition_unavailable", "identity_gate_blocked", "fast_price_ready", "valuation_ready", "verifier_pending", "verifier_completed", "repricing_started", "repricing_completed", "late_sold_completed", "late_sold_unavailable", "scan_completed", "scan_degraded", "identity_correction_priced", "ai_refinement_completed", "unknown"]
    terminal: bool
    user_visible: bool
    parent_sequence: int | None = None

class CandidateVerificationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    verifier_id: str
    status: Literal["confirmed", "ambiguous", "rejected", "insufficient_image_quality"]
    selected_candidate_index: int | None = None
    confidence: float
    pricing_allowed: bool
    supporting_evidence: list[str]
    conflicts: list[str]
    missing_evidence: list[str]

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
    warnings: list[str] | None = None
    timings: list[StageTiming]
    trace_summary: ProgressTraceSummary | None = None
    diagnostics: WorkflowDiagnostics | None = None
    product_identity: ProductIdentity | None = None
    pricing_query_plan: PricingQueryPlan | None = None
    candidate_verification: CandidateVerificationResult | None = None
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
    state: Literal["captured", "recognized", "verification_pending", "verified", "fast_priced", "repricing", "sold_priced", "completed", "degraded"]
    sequence: int
    candidates: list[Candidate]
    evidence: list[PriceEvidence]
    evidence_decisions: list[EvidenceDecision] | None = None
    valuation: ValuationResult | None = None
    error: DomainError | None = None
    warnings: list[str]
    timings: list[StageTiming]
    trace_summary: ProgressTraceSummary | None = None
    diagnostics: WorkflowDiagnostics | None = None
    product_identity: ProductIdentity | None = None
    pricing_query_plan: PricingQueryPlan | None = None
    candidate_verification: CandidateVerificationResult | None = None
    recognition_mode: Literal["demo", "live"]
    recognition_adapter: str
    updated_at: str

__all__ = ["Money", "Candidate", "PriceEvidence", "ProductIdentity", "PricingQueryPlan", "EvidenceDecision", "PriceInterval", "ValuationResult", "DomainError", "StageTiming", "WorkflowDiagnostics", "ProgressTraceSummary", "CandidateVerificationResult", "HealthResponse", "ScanRequest", "IdentityCorrectionRequest", "ScanResult", "ScanAccepted", "ScanProgressResult"]
