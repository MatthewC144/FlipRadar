// Generated from schema/api.schema.json. Do not edit.

export interface Money {
  amount: string;
  currency: "USD";
}

export interface Candidate {
  item_id: string;
  display_name: string;
  condition: "carded";
  confidence: number;
  thumbnail_url?: string;
  identity_anchors?: Array<string>;
  identity_aliases?: Array<string>;
}

export interface PriceEvidence {
  evidence_kind: "active_listing_proxy" | "sold_transaction";
  price_basis: "active_asking" | "current_bid" | "sold_item_price";
  amount: Money;
  source: string;
  provider_item_ref: string;
  retrieved_at: string;
  identity_match: number;
  provider_operation: string;
  provider_endpoint: string;
  marketplace: string;
  sold_at?: string;
  source_title?: string;
  image_url?: string;
}

export interface ProductIdentity {
  category: string;
  brand: string;
  product_family?: string;
  casting?: string;
  model_name?: string;
  release_year?: number;
  series?: string;
  subseries?: string;
  color?: string;
  finish?: string;
  wheel_variant?: string;
  rarity_variant?: string;
  packaging?: string;
  condition?: string;
  region?: string;
  retailer_exclusive?: string;
  identifiers?: Array<string>;
  source_candidate_ids: Array<string>;
  field_confidence: Record<string, string | number | boolean>;
  uncertain_fields: Array<string>;
  normalization_provider: string;
  identity_version: string;
}

export interface PricingQueryPlan {
  primary_query: string;
  fallback_queries: Array<string>;
  required_anchors: Array<string>;
  optional_anchors: Array<string>;
  excluded_terms: Array<string>;
  packaging_filter?: string;
  condition_filter?: string;
  variant_filter?: string;
  query_version: string;
}

export interface EvidenceDecision {
  evidence_id: string;
  accepted: boolean;
  relevance_score: number;
  matched_anchors: Array<string>;
  missing_anchors: Array<string>;
  conflicting_fields: Array<string>;
  rejection_reasons: Array<string>;
  risk_flags?: Array<string>;
  verifier_provider: string;
  verifier_version: string;
  evidence_kind?: "active_listing_proxy" | "sold_transaction";
  source_title?: string;
}

export interface PriceInterval {
  lower: Money;
  center: Money;
  upper: Money;
  sample_count: number;
}

export interface ValuationResult {
  evidence_kind: "active_listing_proxy" | "sold_transaction";
  primary_basis: "active_asking" | "sold_item_price";
  primary_interval: PriceInterval;
  estimated_net_profit?: Money | null;
  max_bid: Money;
  overall_confidence: number;
  policy_version: string;
  effective_parameters: Record<string, string | number | boolean>;
  not_sold_history: boolean;
}

export interface DomainError {
  code: "AUTO_MODE_UNSUPPORTED" | "IDENTIFICATION_UNCERTAIN" | "NEEDS_CASTING_CONFIRMATION" | "INSUFFICIENT_IDENTITY" | "UNSUPPORTED_OR_UNRECOGNIZED_ITEM" | "RECOGNITION_TIMEOUT" | "RECOGNITION_ERROR" | "EBAY_AUTH_FAILED" | "COMP_AUTH_FAILED" | "COMP_RATE_LIMITED" | "COMP_TIMEOUT" | "COMP_PROVIDER_ERROR" | "COMP_RESPONSE_INVALID" | "INSUFFICIENT_ACTIVE_LISTING_REFERENCES" | "INSUFFICIENT_SOLD_REFERENCES" | "CLIENT_DEADLINE_EXCEEDED" | "SCAN_INTERRUPTED" | "SERVER_DEADLINE_EXCEEDED";
  message: string;
  retryable: boolean;
}

export interface StageTiming {
  stage: "subject_crop" | "recognize_item" | "normalize_identity" | "build_pricing_query_plan" | "verify_evidence_relevance" | "verify_candidate" | "retrieve_comps" | "calculate_valuation" | "retrieve_repriced_comps" | "calculate_repriced_valuation";
  duration_ms: number;
  status: "success" | "skipped" | "error";
}

export interface WorkflowDiagnostics {
  provider_state?: "not_started" | "running" | "waiting_provider" | "priced_from_cache" | "retrieved" | "valued" | "degraded";
  recognition_cache_state?: "disabled" | "not_checked" | "miss" | "fresh_hit" | "stale_hit" | "stale_refresh" | "expired";
  comp_cache_state?: "disabled" | "not_checked" | "miss" | "fresh_hit" | "stale_hit" | "stale_refresh" | "expired";
  ai_identity_status?: "pending" | "no_candidate" | "low_confidence" | "candidate_available" | "confirmed";
  ai_identity_summary?: string;
  top_candidate_confidence?: number;
  identity_anchor_count?: number;
  candidate_count?: number;
  evidence_count?: number;
  active_evidence_count?: number;
  sold_lookup_status?: "disabled" | "pending" | "failed" | "unavailable" | "review" | "available";
  sold_evidence_count?: number;
  price_source?: "none" | "active_listing_proxy" | "sold_transaction" | "mixed";
  selected_candidate_name?: string;
  selected_pricing_keyword?: string;
  identity_normalizer_provider?: string;
  requested_identity_provider?: string;
  effective_identity_provider?: string;
  identity_provider_fallback_reason?: string;
  normalized_identity?: string;
  identity_version?: string;
  pricing_query_version?: string;
  primary_pricing_query?: string;
  required_pricing_anchors?: Array<string>;
  risk_explanation?: string;
  sold_raw_count?: number;
  sold_accepted_count?: number;
  sold_rejected_count?: number;
  sold_rejection_reasons?: Array<string>;
  evidence_relevance_provider?: string;
  requested_evidence_verifier_provider?: string;
  effective_evidence_verifier_provider?: string;
  evidence_verifier_fallback_reason?: string;
  evidence_raw_count?: number;
  evidence_accepted_count?: number;
  evidence_rejected_count?: number;
  evidence_rejection_reasons?: Array<string>;
  requested_recognition_provider?: string;
  effective_recognition_provider?: string;
  requested_comp_provider?: string;
  effective_comp_provider?: string;
  requested_verifier_provider?: string;
  effective_verifier_provider?: string;
  verifier_fallback_reason?: string;
  risk_flags?: Array<string>;
}

export interface ProgressTraceSummary {
  lifecycle_phase: "capture" | "recognition" | "identity" | "pricing" | "verification" | "repricing" | "late_sold" | "terminal";
  emitted_by: "api_route" | "langgraph" | "scan_service" | "identity_correction" | "late_sold_refresh" | "ai_refinement";
  state_reason: "frame_captured" | "recognition_success" | "recognition_unavailable" | "identity_gate_blocked" | "fast_price_ready" | "valuation_ready" | "verifier_pending" | "verifier_completed" | "repricing_started" | "repricing_completed" | "late_sold_completed" | "late_sold_unavailable" | "scan_completed" | "scan_degraded" | "identity_correction_priced" | "ai_refinement_completed" | "unknown";
  terminal: boolean;
  user_visible: boolean;
  parent_sequence?: number;
}

export interface CandidateVerificationResult {
  verifier_id: string;
  status: "confirmed" | "ambiguous" | "rejected" | "insufficient_image_quality";
  selected_candidate_index?: number | null;
  confidence: number;
  pricing_allowed: boolean;
  supporting_evidence: Array<string>;
  conflicts: Array<string>;
  missing_evidence: Array<string>;
}

export interface HealthResponse {
  status: "ready" | "not_ready";
  capabilities: Array<"live" | "fixture">;
  recognition_mode: "demo" | "live";
  recognition_adapter: string;
  active_price_provider: string;
}

export interface ScanRequest {
  scan_id: string;
  mode: "manual" | "auto";
  contemplated_bid?: Money;
  captured_at: string;
  execution_mode: "live" | "fixture";
}

export interface IdentityCorrectionRequest {
  product_identity: ProductIdentity;
  contemplated_bid?: Money;
}

export interface ScanResult {
  scan_id: string;
  execution_mode: "live" | "fixture";
  status: "complete" | "degraded";
  candidates: Array<Candidate>;
  evidence: Array<PriceEvidence>;
  evidence_decisions?: Array<EvidenceDecision>;
  valuation?: ValuationResult | null;
  error?: DomainError | null;
  warnings?: Array<string>;
  timings: Array<StageTiming>;
  trace_summary?: ProgressTraceSummary;
  diagnostics?: WorkflowDiagnostics;
  product_identity?: ProductIdentity;
  pricing_query_plan?: PricingQueryPlan;
  candidate_verification?: CandidateVerificationResult;
  recognition_mode: "demo" | "live";
  recognition_adapter: string;
}

export interface ScanAccepted {
  scan_id: string;
  execution_mode: "live" | "fixture";
  state: "captured";
  sequence: number;
  poll_url: string;
  poll_after_ms: number;
}

export interface ScanProgressResult {
  scan_id: string;
  execution_mode: "live" | "fixture";
  state: "captured" | "recognized" | "verification_pending" | "verified" | "fast_priced" | "repricing" | "sold_priced" | "completed" | "degraded";
  sequence: number;
  candidates: Array<Candidate>;
  evidence: Array<PriceEvidence>;
  evidence_decisions?: Array<EvidenceDecision>;
  valuation?: ValuationResult | null;
  error?: DomainError | null;
  warnings: Array<string>;
  timings: Array<StageTiming>;
  trace_summary?: ProgressTraceSummary;
  diagnostics?: WorkflowDiagnostics;
  product_identity?: ProductIdentity;
  pricing_query_plan?: PricingQueryPlan;
  candidate_verification?: CandidateVerificationResult;
  recognition_mode: "demo" | "live";
  recognition_adapter: string;
  updated_at: string;
}

