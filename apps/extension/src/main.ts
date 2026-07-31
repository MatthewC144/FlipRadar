import type {
  IdentityCorrectionRequest,
  Money,
  ProductIdentity,
  ScanAccepted,
  ScanProgressResult,
  ScanRequest,
  ScanResult,
} from "@flipradar/contracts";

export const AGENT_SCAN_URL = "http://127.0.0.1:8765/api/v1/scans";
export const AGENT_ASYNC_SCAN_URL = `${AGENT_SCAN_URL}/async`;
export const AGENT_CORRECTION_URL = (scanId: string): string =>
  `${AGENT_SCAN_URL}/${encodeURIComponent(scanId)}/corrections`;
const HAVE_CURRENT_DATA = 2;
const RECOGNITION_FRAME_MAX_LONG_EDGE = 960;
const RECOGNITION_FRAME_JPEG_QUALITY = 0.9;
const RECOGNITION_FRAME_CROP = {
  x: 0.14,
  y: 0.08,
  width: 0.72,
  height: 0.84,
} as const;

export type FrameTransport = (
  frame: Blob,
  metadata: ScanRequest,
) => Promise<ScanResult>;
export type AsyncFrameTransport = (
  frame: Blob,
  metadata: ScanRequest,
) => Promise<ScanAccepted>;
export type ProgressTransport = (scanId: string) => Promise<ScanProgressResult>;
export type CorrectionTransport = (
  scanId: string,
  correction: IdentityCorrectionRequest,
) => Promise<ScanProgressResult>;
export type ProgressWait = (milliseconds: number) => Promise<void>;

export interface ProgressiveScanUpdate {
  accepted?: ScanAccepted;
  progress?: ScanProgressResult;
}

export type FrameCapturedCallback = (frame: Blob, scanId: string) => void;

export class FrameCaptureError extends Error {
  constructor(message = "Unable to capture one active livestream video.") {
    super(message);
    this.name = "FrameCaptureError";
  }
}

export class LatestRequestGate {
  private generation = 0;

  begin(): number {
    this.generation += 1;
    return this.generation;
  }

  isCurrent(generation: number): boolean {
    return generation === this.generation;
  }
}

export class LatestProgressSequenceGate {
  private latestByScanId = new Map<string, number>();

  accept(progress: Pick<ScanProgressResult, "scan_id" | "sequence">): boolean {
    const latest = this.latestByScanId.get(progress.scan_id);
    if (latest !== undefined && progress.sequence < latest) {
      return false;
    }
    this.latestByScanId.set(progress.scan_id, progress.sequence);
    return true;
  }
}

export function parseContemplatedBid(value: string): Money | undefined {
  const normalized = value.trim();
  if (!normalized) {
    return undefined;
  }
  if (!/^(0|[1-9]\d*)(?:\.\d{1,2})?$/.test(normalized)) {
    throw new Error("Bid must be a non-negative USD amount with at most 2 decimals.");
  }
  return { amount: normalized, currency: "USD" };
}

export function createManualScanRequest(
  scanId: string,
  capturedAt = new Date().toISOString(),
  contemplatedBid?: string,
  executionMode: "live" | "fixture" = __FLIPRADAR_EXECUTION_MODE__,
): ScanRequest {
  const request: ScanRequest = {
    scan_id: scanId,
    mode: "manual",
    execution_mode: executionMode,
    captured_at: capturedAt,
  };
  const parsedBid = parseContemplatedBid(contemplatedBid ?? "");
  if (parsedBid) {
    request.contemplated_bid = parsedBid;
  }
  return request;
}

function usd(amount: string): string {
  return `$${amount}`;
}

function percent(value: number): string {
  return `${Math.round(value * 100)}%`;
}

function formatWarnings(warnings: Array<string> | undefined): string {
  return warnings?.length
    ? `Warnings:\n${warnings.map((warning) => `- ${warning}`).join("\n")}`
    : "";
}

function formatCandidates(candidates: ScanProgressResult["candidates"]): string {
  return candidates.length
    ? candidates
        .map(
          (candidate, index) =>
            `${index + 1}. ${candidate.display_name} (${percent(candidate.confidence)})`,
        )
        .join("\n")
    : "No candidate";
}

function formatRecognitionSection(scan: ScanResult, candidates: string): string {
  return [
    "Recognition",
    `Status: ${
      scan.candidates.length ? "candidate available" : "no usable candidate"
    }`,
    `Candidates:\n${candidates}`,
    formatWarnings(scan.warnings),
  ]
    .filter(Boolean)
    .join("\n");
}

function formatSoldListingsSection(scan: ScanResult): string {
  const valuation = scan.valuation;
  if (
    scan.status === "complete" &&
    valuation &&
    valuation.evidence_kind === "sold_transaction"
  ) {
    const interval = valuation.primary_interval;
    return [
      "Sold Listings",
      "Status: available",
      `Sold range: ${usd(interval.lower.amount)} – ${usd(interval.upper.amount)}`,
      `Sold median: ${usd(interval.center.amount)} (${interval.sample_count} comps)`,
      `Estimated net profit: ${
        valuation.estimated_net_profit
          ? usd(valuation.estimated_net_profit.amount)
          : "unavailable — enter contemplated bid"
      }`,
      `Final max bid: ${usd(valuation.max_bid.amount)}`,
      `Confidence: ${percent(valuation.overall_confidence)}`,
      `Policy: ${valuation.policy_version}`,
    ].join("\n");
  }

  const summary = soldEvidenceSummary(scan);
  if (summary) {
    return [
      "Sold Listings",
      "Status: retrieved; valuation not eligible",
      `Raw sold range: ${usd(summary.lower)} – ${usd(summary.upper)}`,
      `Raw sold median: ${usd(summary.center)} (${summary.count} comps)`,
      `Average identity match: ${percent(summary.confidence)}`,
      `Best identity match: ${percent(summary.bestMatch)}`,
      scan.status === "degraded" && scan.error
        ? `Reason: ${scan.error.code} — ${scan.error.message}`
        : "Reason: sold comps did not produce a valuation.",
      "Final max bid: unavailable until sold comps pass validation",
    ].join("\n");
  }

  return [
    "Sold Listings",
    "Status: unavailable",
    scan.status === "degraded" && scan.error
      ? `Reason: ${scan.error.code} — ${scan.error.message}`
      : "Reason: sold transaction evidence was not available.",
    "Sold range: unavailable",
    "Estimated net profit: unavailable",
    "Final max bid: unavailable",
  ].join("\n");
}

function formatActiveListingsSection(scan: ScanResult): string {
  const valuation = scan.valuation;
  if (
    scan.status === "complete" &&
    valuation &&
    valuation.evidence_kind === "active_listing_proxy"
  ) {
    const interval = valuation.primary_interval;
    return [
      "Active Listings",
      "Status: available",
      `Asking range: ${usd(interval.lower.amount)} – ${usd(interval.upper.amount)}`,
      `Conservative asking proxy: ${usd(interval.center.amount)} (${interval.sample_count} listings)`,
      `Approximate max bid: ${usd(valuation.max_bid.amount)}`,
      `Confidence: ${percent(valuation.overall_confidence)}`,
      "Warning: active listings are seller asking prices, not sold market value.",
      `Policy: ${valuation.policy_version}`,
    ].join("\n");
  }

  if (scan.status === "complete") {
    const summary = activeEvidenceSummary(scan);
    if (summary) {
      return [
        "Active Listings",
        "Status: available",
        `Asking range: ${usd(summary.lower)} – ${usd(summary.upper)}`,
        `Conservative asking proxy: ${usd(summary.center)} (${summary.count} listings)`,
        `Approximate max bid: ${usd(summary.approximateMaxBid)}`,
        `Reference confidence: ${percent(summary.confidence)}`,
        "Warning: active listings are seller asking prices, not sold market value.",
        "Policy: active-asking-proxy-v1",
      ].join("\n");
    }
  }

  return [
    "Active Listings",
    "Status: unavailable",
    "Asking range: unavailable",
    "Approximate max bid: unavailable",
    "Note: active listings are seller asking prices, not sold market value.",
  ].join("\n");
}

function formatAssumptions(scan: ScanResult): string {
  const parameters = scan.valuation?.effective_parameters;
  if (!parameters) {
    return "";
  }
  return `Assumptions: seller fee ${parameters.seller_fee_rate ?? "n/a"}, outbound shipping ${parameters.outbound_shipping ?? "n/a"}, inbound shipping ${parameters.inbound_shipping ?? "n/a"}, purchase tax ${parameters.purchase_tax_rate ?? "n/a"}, target profit max(${parameters.target_profit_fixed ?? "n/a"}, ${parameters.target_profit_rate ?? "n/a"} × price center), identity threshold ${parameters.identity_match_threshold ?? "n/a"}`;
}

function evidenceProvenance(scan: ScanResult): string {
  const hasActiveEvidence = scan.evidence.some(
    (item) => item.evidence_kind === "active_listing_proxy",
  );
  const hasApifySoldEvidence = scan.evidence.some(
    (item) => item.source === "apify_community_actor",
  );
  if (
    scan.valuation?.evidence_kind === "sold_transaction" &&
    hasActiveEvidence
  ) {
    return hasApifySoldEvidence
      ? "Sold market value upgraded from earlier active asking estimate; active listings remain visible as non-sold context. Sold evidence from Apify Community Actor is experimental and not the official eBay API."
      : "Sold market value upgraded from earlier active asking estimate; active listings remain visible as non-sold context.";
  }
  return scan.evidence.some((item) => item.source === "apify_community_actor")
    ? "Experimental third-party sold evidence (Apify Community Actor; not official eBay API)"
    : hasActiveEvidence
      ? "Active listing proxy evidence (seller asking prices; not sold history)"
    : scan.execution_mode === "live"
      ? "Live recognition attempt; sold evidence was not requested or unavailable"
      : "Recorded fixture sold evidence (not a live provider result)";
}

function formatWorkflowDiagnostics(scan: ScanResult): string {
  const diagnostics = scan.diagnostics;
  if (!diagnostics) {
    return "";
  }
  const lines = [
    "AI / Workflow",
    diagnostics.ai_identity_summary
      ? `Identity: ${diagnostics.ai_identity_summary}`
      : "",
    diagnostics.provider_state
      ? `Workflow state: ${diagnostics.provider_state}`
      : "",
    `Cache: recognition ${diagnostics.recognition_cache_state ?? "n/a"}; comps ${diagnostics.comp_cache_state ?? "n/a"}`,
    `Evidence: active ${diagnostics.active_evidence_count ?? 0}, sold ${diagnostics.sold_evidence_count ?? 0}`,
    diagnostics.selected_candidate_name
      ? `Selected candidate: ${diagnostics.selected_candidate_name}`
      : "",
    diagnostics.selected_pricing_keyword
      ? `Pricing keyword: ${diagnostics.selected_pricing_keyword}`
      : "",
    diagnostics.normalized_identity
      ? `Normalized identity: ${diagnostics.normalized_identity}`
      : "",
    diagnostics.identity_version
      ? `Identity version: ${diagnostics.identity_version}`
      : "",
    diagnostics.primary_pricing_query
      ? `Primary pricing query: ${diagnostics.primary_pricing_query}`
      : "",
    diagnostics.pricing_query_version
      ? `Pricing query version: ${diagnostics.pricing_query_version}`
      : "",
    diagnostics.required_pricing_anchors?.length
      ? `Required pricing anchors: ${diagnostics.required_pricing_anchors.join(", ")}`
      : "",
    diagnostics.identity_normalizer_provider
      ? `Identity normalizer: ${diagnostics.identity_normalizer_provider}`
      : "",
    diagnostics.requested_identity_provider || diagnostics.effective_identity_provider
      ? `Identity provider: requested ${diagnostics.requested_identity_provider ?? "n/a"}; effective ${diagnostics.effective_identity_provider ?? "n/a"}`
      : "",
    diagnostics.identity_provider_fallback_reason
      ? `Identity provider fallback: ${diagnostics.identity_provider_fallback_reason}`
      : "",
    diagnostics.risk_explanation
      ? `Risk explanation: ${diagnostics.risk_explanation}`
      : "",
    diagnostics.sold_raw_count !== undefined ||
    diagnostics.sold_accepted_count !== undefined ||
    diagnostics.sold_rejected_count !== undefined
      ? `Sold evidence gate: raw ${diagnostics.sold_raw_count ?? "n/a"}, accepted ${diagnostics.sold_accepted_count ?? diagnostics.sold_evidence_count ?? "n/a"}, rejected ${diagnostics.sold_rejected_count ?? "n/a"}`
      : "",
    diagnostics.sold_rejection_reasons?.length
      ? `Sold rejection reasons: ${diagnostics.sold_rejection_reasons.join(", ")}`
      : "",
    diagnostics.evidence_raw_count !== undefined ||
    diagnostics.evidence_accepted_count !== undefined ||
    diagnostics.evidence_rejected_count !== undefined
      ? `Evidence relevance gate: raw ${diagnostics.evidence_raw_count ?? "n/a"}, accepted ${diagnostics.evidence_accepted_count ?? diagnostics.evidence_count ?? "n/a"}, rejected ${diagnostics.evidence_rejected_count ?? "n/a"}`
      : "",
    diagnostics.evidence_relevance_provider
      ? `Evidence relevance provider: ${diagnostics.evidence_relevance_provider}`
      : "",
    diagnostics.requested_evidence_verifier_provider ||
    diagnostics.effective_evidence_verifier_provider
      ? `Evidence verifier: requested ${diagnostics.requested_evidence_verifier_provider ?? "n/a"}; effective ${diagnostics.effective_evidence_verifier_provider ?? "n/a"}`
      : "",
    diagnostics.evidence_verifier_fallback_reason
      ? `Evidence verifier fallback: ${diagnostics.evidence_verifier_fallback_reason}`
      : "",
    diagnostics.evidence_rejection_reasons?.length
      ? `Evidence rejection reasons: ${diagnostics.evidence_rejection_reasons.join(", ")}`
      : "",
    diagnostics.price_source ? `Price source: ${diagnostics.price_source}` : "",
    diagnostics.requested_recognition_provider || diagnostics.effective_recognition_provider
      ? `Recognition provider: requested ${diagnostics.requested_recognition_provider ?? "n/a"}; effective ${diagnostics.effective_recognition_provider ?? "n/a"}`
      : "",
    diagnostics.requested_comp_provider || diagnostics.effective_comp_provider
      ? `Price provider: requested ${diagnostics.requested_comp_provider ?? "n/a"}; effective ${diagnostics.effective_comp_provider ?? "n/a"}`
      : "",
    diagnostics.requested_verifier_provider || diagnostics.effective_verifier_provider
      ? `Verifier provider: requested ${diagnostics.requested_verifier_provider ?? "n/a"}; effective ${diagnostics.effective_verifier_provider ?? "n/a"}`
      : "",
    diagnostics.verifier_fallback_reason
      ? `Verifier fallback: ${diagnostics.verifier_fallback_reason}`
      : "",
    diagnostics.risk_flags?.length
      ? `AI risk flags: ${diagnostics.risk_flags.join(", ")}`
      : "",
  ];
  return lines.filter(Boolean).join("\n");
}

function formatCandidateVerification(scan: ScanResult): string {
  const verification = scan.candidate_verification;
  if (!verification) {
    return "";
  }
  const selected =
    verification.selected_candidate_index === null ||
    verification.selected_candidate_index === undefined
      ? "none"
      : String(verification.selected_candidate_index + 1);
  const lines = [
    "Candidate Verification",
    `Status: ${verification.status}`,
    `Selected candidate: ${selected}`,
    `Confidence: ${percent(verification.confidence)}`,
    `Pricing allowed: ${verification.pricing_allowed ? "yes" : "no"}`,
    verification.supporting_evidence.length
      ? `Support: ${verification.supporting_evidence.join("; ")}`
      : "",
    verification.conflicts.length
      ? `Conflicts: ${verification.conflicts.join("; ")}`
      : "",
    verification.missing_evidence.length
      ? `Missing: ${verification.missing_evidence.join("; ")}`
      : "",
  ];
  return lines.filter(Boolean).join("\n");
}

export function formatDecisionPanel(scan: ScanResult): string {
  const candidates = formatCandidates(scan.candidates);

  return [
    `Status: ${scan.status} (${scan.execution_mode} / ${scan.recognition_mode} recognition)`,
    formatRecognitionSection(scan, candidates),
    formatActiveListingsSection(scan),
    formatSoldListingsSection(scan),
    formatCandidateVerification(scan),
    formatWorkflowDiagnostics(scan),
    formatAssumptions(scan),
    `Evidence provenance: ${evidenceProvenance(scan)}`,
    "Decision support only. Never auto-bids or places orders.",
  ]
    .filter(Boolean)
    .join("\n");
}

export type DashboardStatus = "complete" | "degraded" | "failed" | "pending";
export type ConfidenceLabel =
  | "High Confidence"
  | "Medium Confidence"
  | "Low Confidence";

export interface CandidateViewModel {
  rank: number;
  name: string;
  confidence: number;
  confidenceLabel: ConfidenceLabel;
  thumbnailUrl?: string;
}

export interface ProductImageViewModel {
  url: string;
  alt: string;
  sourceLabel: string;
}

export interface ActiveListingImageViewModel {
  evidenceId: string;
  title: string;
  priceLabel: string;
  matchLabel: string;
  imageUrl: string;
  selectedLabel: string;
}

export interface SummaryViewModel {
  status: "available" | "unavailable" | "pending" | "warning";
  badge: string;
  mainPriceLabel: string;
  lines: string[];
  reason?: string;
}

export interface ActiveListingSummaryViewModel extends SummaryViewModel {
  listingCount?: number;
  askingRangeLabel?: string;
  conservativeProxyLabel?: string;
  approximateMaxBidLabel?: string;
  confidence?: number;
  warning?: string;
  policy?: string;
}

export interface AssumptionsViewModel {
  sellerFee?: string;
  outboundShipping?: string;
  inboundShipping?: string;
  purchaseTax?: string;
  targetProfit?: string;
  identityThreshold?: string;
}

export interface ProductIdentityViewModel {
  title: string;
  rows: Array<{ label: string; value: string; uncertain: boolean }>;
  uncertainFields: string[];
  query?: string;
  version?: string;
}

export interface EvidenceDecisionViewModel {
  evidenceId: string;
  title: string;
  kind: string;
  accepted: boolean;
  reasons: string[];
  riskFlags: string[];
  score: number;
}

export interface ScanDashboardViewModel {
  scanId: string;
  status: DashboardStatus;
  statusLabel: string;
  executionMode: ScanResult["execution_mode"];
  recognitionMode: string;
  topCandidate?: CandidateViewModel;
  candidates: CandidateViewModel[];
  identity?: ProductIdentityViewModel;
  productIdentity?: ProductIdentity;
  rejectedComparisons: EvidenceDecisionViewModel[];
  primaryImage?: ProductImageViewModel;
  activeListingImages: ActiveListingImageViewModel[];
  sold: SummaryViewModel;
  active: ActiveListingSummaryViewModel;
  warnings: string[];
  assumptions?: AssumptionsViewModel;
  provenance: string;
  disclaimer: string;
  diagnostics?: ScanResult["diagnostics"];
  timings: ScanResult["timings"];
}

export interface ScanHistoryItemViewModel {
  scanId: string;
  timeLabel: string;
  productName: string;
  confidence: number | null;
  confidenceLabel: string;
  evidenceLabel: string;
  askingPriceLabel: string;
  status: DashboardStatus;
  dashboard: ScanDashboardViewModel;
}

type ConfidenceTier = "bad" | "warn" | "good" | "idle";
type SystemStatus = "idle" | "live" | "degraded";

function confidenceLabel(confidence: number): ConfidenceLabel {
  if (confidence >= 0.8) {
    return "High Confidence";
  }
  if (confidence >= 0.6) {
    return "Medium Confidence";
  }
  return "Low Confidence";
}

function confidenceTier(confidence: number | undefined): ConfidenceTier {
  if (confidence === undefined) {
    return "idle";
  }
  if (confidence < 0.3) {
    return "bad";
  }
  if (confidence < 0.6) {
    return "warn";
  }
  return "good";
}

function candidateViewModels(
  candidates: ScanResult["candidates"],
): CandidateViewModel[] {
  return [...candidates]
    .sort((left, right) => right.confidence - left.confidence)
    .map((candidate, index) => ({
      rank: index + 1,
      name: candidate.display_name,
      confidence: candidate.confidence,
      confidenceLabel: confidenceLabel(candidate.confidence),
      thumbnailUrl: candidate.thumbnail_url,
    }));
}

function productIdentityViewModel(scan: ScanResult): ProductIdentityViewModel | undefined {
  const identity = scan.product_identity;
  const diagnostics = scan.diagnostics;
  if (!identity && !diagnostics?.normalized_identity) {
    return undefined;
  }
  const uncertain = new Set(identity?.uncertain_fields ?? []);
  const rows = [
    identity?.casting || identity?.model_name
      ? {
          label: "Casting",
          value: identity.casting ?? identity.model_name ?? "",
          uncertain: uncertain.has("casting") || uncertain.has("model_name"),
        }
      : undefined,
    identity?.release_year
      ? {
          label: "Year",
          value: String(identity.release_year),
          uncertain: uncertain.has("release_year"),
        }
      : undefined,
    identity?.color
      ? { label: "Color", value: identity.color, uncertain: uncertain.has("color") }
      : undefined,
    identity?.rarity_variant
      ? {
          label: "Variant",
          value: identity.rarity_variant,
          uncertain: uncertain.has("rarity_variant"),
        }
      : undefined,
    identity?.packaging
      ? {
          label: "Packaging",
          value: identity.packaging,
          uncertain: uncertain.has("packaging"),
        }
      : undefined,
  ].filter((row): row is { label: string; value: string; uncertain: boolean } =>
    Boolean(row?.value),
  );
  const fallbackTitle = diagnostics?.normalized_identity ?? "Identity pending";
  return {
    title:
      identity?.brand && (identity.casting || identity.model_name)
        ? `${identity.brand} · ${identity.casting ?? identity.model_name}`
        : fallbackTitle,
    rows,
    uncertainFields: [...uncertain],
    query: scan.pricing_query_plan?.primary_query ?? diagnostics?.primary_pricing_query,
    version: identity?.identity_version ?? diagnostics?.identity_version,
  };
}

function evidenceDecisionViewModels(scan: ScanResult): EvidenceDecisionViewModel[] {
  return (scan.evidence_decisions ?? [])
    .filter((decision) => !decision.accepted || (decision.risk_flags?.length ?? 0) > 0)
    .slice(0, 5)
    .map((decision) => ({
      evidenceId: decision.evidence_id,
      title: decision.source_title ?? decision.evidence_id,
      kind:
        decision.evidence_kind === "sold_transaction"
          ? "Sold"
          : decision.evidence_kind === "active_listing_proxy"
            ? "Active"
            : "Evidence",
      accepted: decision.accepted,
      reasons: decision.rejection_reasons,
      riskFlags: decision.risk_flags ?? [],
      score: decision.relevance_score,
    }));
}

function priceEvidenceImage(
  evidence: ScanResult["evidence"],
  evidenceKind: "active_listing_proxy" | "sold_transaction",
): ProductImageViewModel | undefined {
  const ranked = evidence
    .filter(
      (item) =>
        item.evidence_kind === evidenceKind &&
        typeof item.image_url === "string" &&
        item.image_url.trim().length > 0,
    )
    .sort((left, right) => right.identity_match - left.identity_match);
  const selected = ranked[0];
  if (!selected?.image_url) {
    return undefined;
  }
  return {
    url: selected.image_url,
    alt: selected.source_title ?? "Matched listing product image",
    sourceLabel:
      evidenceKind === "active_listing_proxy"
        ? "Active listing image"
        : "Sold listing image",
  };
}

function activeListingImageViewModels(
  evidence: ScanResult["evidence"],
): ActiveListingImageViewModel[] {
  return evidence
    .filter(
      (item) =>
        item.evidence_kind === "active_listing_proxy" &&
        typeof item.image_url === "string" &&
        item.image_url.trim().length > 0,
    )
    .sort((left, right) => {
      const confidenceDelta = right.identity_match - left.identity_match;
      if (confidenceDelta !== 0) {
        return confidenceDelta;
      }
      return (
        (parseUsdAmount(right.amount.amount) ?? 0) -
        (parseUsdAmount(left.amount.amount) ?? 0)
      );
    })
    .slice(0, 16)
    .map((item, index) => ({
      evidenceId: item.provider_item_ref,
      title: item.source_title ?? `Active listing ${index + 1}`,
      priceLabel: usd(item.amount.amount),
      matchLabel: `${percent(item.identity_match)} title match`,
      imageUrl: item.image_url!,
      selectedLabel: `Select active listing ${index + 1}: ${
        item.source_title ?? item.provider_item_ref
      }, ${usd(item.amount.amount)}`,
    }));
}

function primaryProductImage(
  scan: ScanResult,
  candidates: CandidateViewModel[],
): ProductImageViewModel | undefined {
  const activeImage = priceEvidenceImage(scan.evidence, "active_listing_proxy");
  if (activeImage) {
    return activeImage;
  }
  const soldImage = priceEvidenceImage(scan.evidence, "sold_transaction");
  if (soldImage) {
    return soldImage;
  }
  const candidate = candidates.find((item) => item.thumbnailUrl);
  if (candidate?.thumbnailUrl) {
    return {
      url: candidate.thumbnailUrl,
      alt: candidate.name,
      sourceLabel: "Recognition result image",
    };
  }
  return undefined;
}

function unavailableSoldSummary(scan: ScanResult): SummaryViewModel {
  const reason =
    scan.status === "degraded" && scan.error
      ? `${scan.error.code} — ${scan.error.message}`
      : "Sold transaction evidence was not available.";
  return {
    status: "unavailable",
    badge: "Unavailable",
    mainPriceLabel: "N/A",
    reason,
    lines: [
      "Sold range: unavailable",
      "Estimated net profit: unavailable",
      "Final max bid: unavailable",
    ],
  };
}

interface SoldEvidenceSummary {
  lower: string;
  center: string;
  upper: string;
  count: number;
  confidence: number;
  bestMatch: number;
}

interface ActiveEvidenceSummary {
  lower: string;
  center: string;
  upper: string;
  count: number;
  approximateMaxBid: string;
  confidence: number;
}

function parseUsdAmount(value: string): number | undefined {
  const amount = Number(value);
  return Number.isFinite(amount) && amount > 0 ? amount : undefined;
}

function quantile(values: number[], percentile: number): number {
  if (!values.length) {
    return 0;
  }
  const position = (values.length - 1) * percentile;
  const lowerIndex = Math.floor(position);
  const upperIndex = Math.ceil(position);
  const weight = position - lowerIndex;
  return values[lowerIndex] * (1 - weight) + values[upperIndex] * weight;
}

function removeTukeyOutliers(values: number[]): number[] {
  if (values.length <= 3) {
    return values;
  }
  const q1 = quantile(values, 0.25);
  const q3 = quantile(values, 0.75);
  const iqr = q3 - q1;
  const lowerFence = q1 - 1.5 * iqr;
  const upperFence = q3 + 1.5 * iqr;
  return values.filter((value) => lowerFence <= value && value <= upperFence);
}

function soldEvidenceSummary(scan: ScanResult): SoldEvidenceSummary | undefined {
  const soldEvidence = scan.evidence.filter(
    (item) =>
      item.evidence_kind === "sold_transaction" &&
      item.price_basis === "sold_item_price" &&
      item.amount.currency === "USD" &&
      parseUsdAmount(item.amount.amount) !== undefined,
  );
  if (!soldEvidence.length) {
    return undefined;
  }

  const values = soldEvidence
    .map((item) => parseUsdAmount(item.amount.amount))
    .filter((amount): amount is number => amount !== undefined)
    .sort((left, right) => left - right);
  const filteredValues = removeTukeyOutliers(values);
  const lower = quantile(filteredValues, 0.25);
  const center = quantile(filteredValues, 0.5);
  const upper = quantile(filteredValues, 0.75);
  const confidence =
    soldEvidence.reduce((sum, item) => sum + item.identity_match, 0) /
    soldEvidence.length;
  const bestMatch = Math.max(...soldEvidence.map((item) => item.identity_match));

  return {
    lower: lower.toFixed(2),
    center: center.toFixed(2),
    upper: upper.toFixed(2),
    count: filteredValues.length,
    confidence,
    bestMatch,
  };
}

function calculateApproximateActiveMaxBid(center: number): number {
  const sellerFeeRate = 0.15;
  const sellerFixedFee = 0.3;
  const outboundShipping = 6;
  const inboundShipping = 6;
  const purchaseTaxRate = 0.08;
  const buyerFeeRate = 0;
  const targetProfitFixed = 10;
  const targetProfitRate = 0.2;
  const proxyHaircutRate = 0.2;

  const riskAdjustedResaleProxy = center * (1 - proxyHaircutRate);
  const saleFees = riskAdjustedResaleProxy * sellerFeeRate + sellerFixedFee;
  const netSaleProceeds =
    riskAdjustedResaleProxy - saleFees - outboundShipping;
  const targetProfit = Math.max(
    targetProfitFixed,
    riskAdjustedResaleProxy * targetProfitRate,
  );
  const acquisitionMultiplier = 1 + purchaseTaxRate + buyerFeeRate;
  return Math.max(
    0,
    (netSaleProceeds - inboundShipping - targetProfit) /
      acquisitionMultiplier,
  );
}

function soldSummaryFromEvidence(scan: ScanResult): SummaryViewModel | undefined {
  const summary = soldEvidenceSummary(scan);
  if (!summary) {
    return undefined;
  }
  return {
    status: "warning",
    badge: `Retrieved · ${summary.count} comps`,
    mainPriceLabel: "Needs review",
    reason:
      scan.error?.code === "INSUFFICIENT_SOLD_REFERENCES" ||
      scan.error?.code === "INSUFFICIENT_ACTIVE_LISTING_REFERENCES"
        ? "Sold comps were retrieved, but not enough passed identity or quality thresholds for valuation."
        : "Sold comps were retrieved, but valuation was not produced.",
    lines: [
      `Raw sold range: ${usd(summary.lower)} – ${usd(summary.upper)}`,
      `Raw sold median: ${usd(summary.center)} (${summary.count} comps)`,
      `Average identity match: ${percent(summary.confidence)}`,
      `Best identity match: ${percent(summary.bestMatch)}`,
      "Final max bid: unavailable until sold comps pass validation",
    ],
  };
}

function activeEvidenceSummary(
  scan: ScanResult,
): ActiveEvidenceSummary | undefined {
  const activeEvidence = scan.evidence.filter(
    (item) =>
      item.evidence_kind === "active_listing_proxy" &&
      item.price_basis === "active_asking" &&
      item.amount.currency === "USD" &&
      parseUsdAmount(item.amount.amount) !== undefined,
  );
  if (!activeEvidence.length) {
    return undefined;
  }

  const values = activeEvidence
    .map((item) => parseUsdAmount(item.amount.amount))
    .filter((amount): amount is number => amount !== undefined)
    .sort((left, right) => left - right);
  const filteredValues = removeTukeyOutliers(values);
  const lower = quantile(filteredValues, 0.25);
  const center = quantile(filteredValues, 0.5);
  const upper = quantile(filteredValues, 0.75);
  const confidence =
    activeEvidence.reduce((sum, item) => sum + item.identity_match, 0) /
    activeEvidence.length;

  return {
    lower: lower.toFixed(2),
    center: center.toFixed(2),
    upper: upper.toFixed(2),
    count: filteredValues.length,
    approximateMaxBid: calculateApproximateActiveMaxBid(center).toFixed(2),
    confidence,
  };
}

function activeSummaryFromValuation(
  valuation: NonNullable<ScanResult["valuation"]>,
): ActiveListingSummaryViewModel {
  return {
    status: "available",
    badge: `Available · ${valuation.primary_interval.sample_count} listings`,
    mainPriceLabel: `${usd(valuation.primary_interval.lower.amount)} – ${usd(valuation.primary_interval.upper.amount)}`,
    listingCount: valuation.primary_interval.sample_count,
    askingRangeLabel: `${usd(valuation.primary_interval.lower.amount)} – ${usd(valuation.primary_interval.upper.amount)}`,
    conservativeProxyLabel: usd(valuation.primary_interval.center.amount),
    approximateMaxBidLabel: usd(valuation.max_bid.amount),
    confidence: valuation.overall_confidence,
    warning: "Active listings are seller asking prices, not sold market value.",
    policy: valuation.policy_version,
    lines: [
      `Asking range: ${usd(valuation.primary_interval.lower.amount)} – ${usd(valuation.primary_interval.upper.amount)}`,
      `Conservative asking proxy: ${usd(valuation.primary_interval.center.amount)}`,
      `Approximate max bid: ${usd(valuation.max_bid.amount)}`,
      `Confidence: ${percent(valuation.overall_confidence)}`,
      `Policy: ${valuation.policy_version}`,
    ],
  };
}

function activeSummaryFromEvidence(
  scan: ScanResult,
): ActiveListingSummaryViewModel | undefined {
  const summary = activeEvidenceSummary(scan);
  if (!summary) {
    return undefined;
  }

  return {
    status: "available",
    badge: `Available · ${summary.count} listings`,
    mainPriceLabel: `${usd(summary.lower)} – ${usd(summary.upper)}`,
    listingCount: summary.count,
    askingRangeLabel: `${usd(summary.lower)} – ${usd(summary.upper)}`,
    conservativeProxyLabel: usd(summary.center),
    approximateMaxBidLabel: usd(summary.approximateMaxBid),
    confidence: summary.confidence,
    warning: "Active listings are seller asking prices, not sold market value.",
    policy: "active-asking-proxy-v1",
    lines: [
      `Asking range: ${usd(summary.lower)} – ${usd(summary.upper)}`,
      `Conservative asking proxy: ${usd(summary.center)}`,
      `Approximate max bid: ${usd(summary.approximateMaxBid)}`,
      `Reference confidence: ${percent(summary.confidence)}`,
      "Policy: active-asking-proxy-v1",
    ],
  };
}

function unavailableActiveSummary(): ActiveListingSummaryViewModel {
  return {
    status: "unavailable",
    badge: "Unavailable",
    mainPriceLabel: "N/A",
    reason: "Active listing evidence was not available.",
    lines: [
      "Asking range: unavailable",
      "Approximate max bid: unavailable",
      "Note: active listings are seller asking prices, not sold market value.",
    ],
  };
}

function pendingSoldSummary(progress: ScanProgressResult): SummaryViewModel {
  const soldCount = progress.evidence.filter(
    (item) => item.evidence_kind === "sold_transaction",
  ).length;
  if (soldCount > 0) {
    return {
      status: "pending",
      badge: `Reviewing · ${soldCount} comps`,
      mainPriceLabel: "Reviewing",
      lines: [
        `${soldCount} sold references retrieved`,
        "Sold valuation is checking identity quality.",
        "Final max bid: pending",
      ],
    };
  }
  const fastEstimateReady =
    progress.state === "fast_priced" ||
    progress.state === "verification_pending" ||
    progress.state === "verified";
  return {
    status: "pending",
    badge: fastEstimateReady ? "Verifying" : "Pending",
    mainPriceLabel: fastEstimateReady ? "Sold verifying" : "Pending",
    lines: [
      fastEstimateReady
        ? "Fast estimate is ready; sold comps continue in the background."
        : "Sold range: pending",
      fastEstimateReady
        ? "Use the Active Listings estimate until sold comps update."
        : "Final max bid: pending",
    ],
  };
}

function pendingActiveSummary(
  progress: ScanProgressResult,
): ActiveListingSummaryViewModel {
  return {
    status: "pending",
    badge:
      progress.state === "fast_priced" ||
      progress.state === "verification_pending" ||
      progress.state === "verified"
        ? "Fast Estimate"
        : "Pending",
    mainPriceLabel: "Pending",
    lines: ["Asking range: pending", "Approximate max bid: pending"],
  };
}

function progressStatusLabel(progress: ScanProgressResult): string {
  if (progress.state === "fast_priced") {
    return activeEvidenceSummary(progressToScanResult(progress))
      ? "Fast estimate ready"
      : "Pricing evidence loading";
  }
  if (progress.state === "verification_pending") {
    return "Fast estimate ready · checking exact version";
  }
  if (progress.state === "repricing") {
    return "Verified candidate · repricing";
  }
  if (progress.state === "verified") {
    return "Exact version check complete";
  }
  if (progress.state === "recognized") {
    return "Product recognized";
  }
  return progress.state;
}

function optionalText(value: unknown): string | undefined {
  return value === undefined || value === null || value === ""
    ? undefined
    : String(value);
}

function optionalUsd(value: unknown): string | undefined {
  const text = optionalText(value);
  return text ? usd(text) : undefined;
}

function createAssumptionsViewModel(
  scan: ScanResult,
): AssumptionsViewModel | undefined {
  const parameters = scan.valuation?.effective_parameters;
  if (!parameters) {
    return undefined;
  }
  return {
    sellerFee: optionalText(parameters.seller_fee_rate),
    outboundShipping: optionalUsd(parameters.outbound_shipping),
    inboundShipping: optionalUsd(parameters.inbound_shipping),
    purchaseTax: optionalText(parameters.purchase_tax_rate),
    targetProfit:
      parameters.target_profit_fixed && parameters.target_profit_rate
        ? `max(${optionalUsd(parameters.target_profit_fixed)}, ${String(parameters.target_profit_rate)} × price center)`
        : undefined,
    identityThreshold: optionalText(parameters.identity_match_threshold),
  };
}

export function createScanDashboardViewModel(
  scan: ScanResult,
): ScanDashboardViewModel {
  const candidates = candidateViewModels(scan.candidates);
  const valuation = scan.valuation;
  const hasActiveEvidence = scan.evidence.some(
    (item) => item.evidence_kind === "active_listing_proxy",
  );
  const upgradedFromActiveEstimate =
    scan.status === "complete" &&
    valuation?.evidence_kind === "sold_transaction" &&
    hasActiveEvidence;
  const sold: SummaryViewModel =
    scan.status === "complete" &&
    valuation?.evidence_kind === "sold_transaction"
      ? {
          status: "available",
          badge: upgradedFromActiveEstimate ? "Sold verified" : "Available",
          mainPriceLabel: usd(valuation.primary_interval.upper.amount),
          lines: [
            `Sold range: ${usd(valuation.primary_interval.lower.amount)} – ${usd(valuation.primary_interval.upper.amount)}`,
            `Sold median: ${usd(valuation.primary_interval.center.amount)} (${valuation.primary_interval.sample_count} comps)`,
            ...(upgradedFromActiveEstimate
              ? ["Updated from active asking proxy to sold market value."]
              : []),
            `Estimated net profit: ${
              valuation.estimated_net_profit
                ? usd(valuation.estimated_net_profit.amount)
                : "unavailable — enter contemplated bid"
            }`,
            `Final max bid: ${usd(valuation.max_bid.amount)}`,
            `Confidence: ${percent(valuation.overall_confidence)}`,
            `Policy: ${valuation.policy_version}`,
          ],
        }
      : soldSummaryFromEvidence(scan) ?? unavailableSoldSummary(scan);

  const active: ActiveListingSummaryViewModel =
    scan.status === "complete" &&
    valuation?.evidence_kind === "active_listing_proxy"
      ? activeSummaryFromValuation(valuation)
      : activeSummaryFromEvidence(scan) ?? unavailableActiveSummary();

  return {
    scanId: scan.scan_id,
    status: scan.status === "complete" ? "complete" : "degraded",
    statusLabel: upgradedFromActiveEstimate
      ? "Sold verified · upgraded from active estimate"
      : scan.status,
    executionMode: scan.execution_mode,
    recognitionMode: scan.recognition_mode,
    topCandidate: candidates[0],
    candidates,
    identity: productIdentityViewModel(scan),
    productIdentity: scan.product_identity,
    rejectedComparisons: evidenceDecisionViewModels(scan),
    primaryImage: primaryProductImage(scan, candidates),
    activeListingImages: activeListingImageViewModels(scan.evidence),
    sold,
    active,
    warnings: scan.warnings ?? [],
    assumptions: createAssumptionsViewModel(scan),
    provenance: evidenceProvenance(scan),
    disclaimer: "Decision support only. Never auto-bids or places orders.",
    diagnostics: scan.diagnostics,
    timings: scan.timings,
  };
}

export function createProgressDashboardViewModel(
  progress: ScanProgressResult,
): ScanDashboardViewModel {
  if (isTerminalProgress(progress)) {
    return createScanDashboardViewModel(progressToScanResult(progress));
  }
  const candidates = candidateViewModels(progress.candidates);
  const scan = progressToScanResult(progress);
  const active = activeSummaryFromEvidence(scan) ?? pendingActiveSummary(progress);
  return {
    scanId: progress.scan_id,
    status: "pending",
    statusLabel: progressStatusLabel(progress),
    executionMode: progress.execution_mode,
    recognitionMode: progress.recognition_mode,
    topCandidate: candidates[0],
    candidates,
    identity: productIdentityViewModel(scan),
    productIdentity: scan.product_identity,
    rejectedComparisons: evidenceDecisionViewModels(scan),
    primaryImage: primaryProductImage(scan, candidates),
    activeListingImages: activeListingImageViewModels(scan.evidence),
    sold: pendingSoldSummary(progress),
    active,
    warnings: progress.warnings ?? [],
    provenance:
      active.status === "available"
        ? "Fast estimate uses active asking prices; sold verification runs in the background."
        : "Progressive scan in progress.",
    disclaimer: "Decision support only. Never auto-bids or places orders.",
    diagnostics: progress.diagnostics,
    timings: progress.timings,
  };
}

export function createScanHistoryItemViewModel(
  dashboard: ScanDashboardViewModel,
  scannedAt = new Date(),
): ScanHistoryItemViewModel {
  const evidenceLabel =
    dashboard.sold.status === "available"
      ? "Sold"
      : dashboard.sold.status === "warning"
        ? "Sold review"
      : dashboard.active.status === "available"
        ? "Active"
        : "No evidence";
  return {
    scanId: dashboard.scanId,
    timeLabel: scannedAt.toLocaleTimeString([], {
      hour: "numeric",
      minute: "2-digit",
    }),
    productName: dashboard.topCandidate?.name ?? "No confident product match",
    confidence: dashboard.topCandidate?.confidence ?? null,
    confidenceLabel: dashboard.topCandidate
      ? percent(dashboard.topCandidate.confidence)
      : "No candidate",
    evidenceLabel,
    askingPriceLabel: historyAskingPriceLabel(dashboard),
    status: dashboard.status,
    dashboard,
  };
}

function historyAskingPriceLabel(dashboard: ScanDashboardViewModel): string {
  if (dashboard.active.status !== "available") {
    return "Unavailable";
  }
  return (
    dashboard.active.conservativeProxyLabel ??
    dashboard.active.askingRangeLabel ??
    dashboard.active.mainPriceLabel
  );
}

function dashboardHeroPriceLabel(dashboard: ScanDashboardViewModel): string {
  return (
    dashboard.active.conservativeProxyLabel ??
    dashboard.active.askingRangeLabel ??
    dashboard.active.mainPriceLabel
  );
}

function dashboardSoldRangeLabel(dashboard: ScanDashboardViewModel): string {
  const line = dashboard.sold.lines.find(
    (item) =>
      item.startsWith("Sold range:") || item.startsWith("Raw sold range:"),
  );
  return line?.replace(/^Raw sold range: |^Sold range: /, "") ?? "Unavailable";
}

function dashboardSoldRepresentativeLabel(
  dashboard: ScanDashboardViewModel,
): string {
  const median = dashboard.sold.lines
    .find(
      (line) =>
        line.startsWith("Sold median:") || line.startsWith("Raw sold median:"),
    )
    ?.replace(/^Raw sold median: |^Sold median: /, "")
    .replace(/\s+\(.+\)$/, "");
  return median ?? dashboardSoldRangeLabel(dashboard);
}

export function createDiagnosticsPayload(
  dashboard: ScanDashboardViewModel,
): string {
  return JSON.stringify(
    {
      scan_id: dashboard.scanId,
      status: dashboard.status,
      status_label: dashboard.statusLabel,
      candidate: dashboard.topCandidate
        ? {
            name: dashboard.topCandidate.name,
            confidence: dashboard.topCandidate.confidence,
            thumbnail_url: dashboard.topCandidate.thumbnailUrl ?? null,
          }
        : null,
      active: {
        status: dashboard.active.status,
        asking_price: dashboardHeroPriceLabel(dashboard),
        asking_range: dashboard.active.askingRangeLabel ?? null,
        listing_count: dashboard.active.listingCount ?? null,
        reference_confidence: dashboard.active.confidence ?? null,
        policy: dashboard.active.policy ?? null,
      },
      sold: {
        status: dashboard.sold.status,
        representative_price:
          dashboard.sold.status === "available"
            ? dashboardSoldRepresentativeLabel(dashboard)
            : null,
        sold_range: dashboardSoldRangeLabel(dashboard),
        reason: dashboard.sold.reason ?? null,
      },
      workflow: {
        provider_state: dashboard.diagnostics?.provider_state ?? null,
        price_source: dashboard.diagnostics?.price_source ?? null,
        selected_candidate_name:
          dashboard.diagnostics?.selected_candidate_name ??
          dashboard.topCandidate?.name ??
          null,
        selected_pricing_keyword:
          dashboard.diagnostics?.selected_pricing_keyword ?? null,
        normalized_identity: dashboard.diagnostics?.normalized_identity ?? null,
        identity_version: dashboard.diagnostics?.identity_version ?? null,
        primary_pricing_query:
          dashboard.diagnostics?.primary_pricing_query ?? null,
        pricing_query_version:
          dashboard.diagnostics?.pricing_query_version ?? null,
        required_pricing_anchors:
          dashboard.diagnostics?.required_pricing_anchors ?? [],
        recognition_cache_state:
          dashboard.diagnostics?.recognition_cache_state ?? null,
        comp_cache_state: dashboard.diagnostics?.comp_cache_state ?? null,
        active_evidence_count:
          dashboard.diagnostics?.active_evidence_count ?? null,
        sold_evidence_count:
          dashboard.diagnostics?.sold_evidence_count ?? null,
        sold_raw_count: dashboard.diagnostics?.sold_raw_count ?? null,
        sold_accepted_count:
          dashboard.diagnostics?.sold_accepted_count ?? null,
        sold_rejected_count:
          dashboard.diagnostics?.sold_rejected_count ?? null,
        sold_rejection_reasons:
          dashboard.diagnostics?.sold_rejection_reasons ?? [],
        risk_flags: dashboard.diagnostics?.risk_flags ?? [],
      },
      evidence_decisions: dashboard.rejectedComparisons.map((decision) => ({
        evidence_id: decision.evidenceId,
        title: decision.title,
        kind: decision.kind,
        relevance_score: decision.score,
        rejection_reasons: decision.reasons,
        risk_flags: decision.riskFlags,
      })),
      timings: dashboard.timings.map((timing) => ({
        stage: timing.stage,
        status: timing.status,
        duration_ms: timing.duration_ms,
      })),
      provenance: dashboard.provenance,
      warnings: dashboard.warnings,
    },
    null,
    2,
  );
}

function progressToScanResult(progress: ScanProgressResult): ScanResult {
  return {
    scan_id: progress.scan_id,
    execution_mode: progress.execution_mode,
    status: progress.state === "degraded" ? "degraded" : "complete",
    candidates: progress.candidates,
    evidence: progress.evidence,
    evidence_decisions: progress.evidence_decisions,
    valuation: progress.valuation,
    error: progress.error,
    warnings: progress.warnings,
    timings: progress.timings,
    diagnostics: progress.diagnostics,
    product_identity: progress.product_identity,
    pricing_query_plan: progress.pricing_query_plan,
    candidate_verification: progress.candidate_verification,
    recognition_mode: progress.recognition_mode,
    recognition_adapter: progress.recognition_adapter,
  };
}

function isTerminalProgress(progress: ScanProgressResult): boolean {
  return (
    progress.state === "completed" ||
    progress.state === "verified" ||
    progress.state === "degraded"
  );
}

export function formatProgressPanel(progress: ScanProgressResult): string {
  if (isTerminalProgress(progress)) {
    return formatDecisionPanel(progressToScanResult(progress));
  }

  const candidates = formatCandidates(progress.candidates);
  const scan = progressToScanResult(progress);
  const activeSummary = activeEvidenceSummary(scan);
  const soldCount = progress.evidence.filter(
    (item) => item.evidence_kind === "sold_transaction",
  ).length;
  return [
    `Progress: ${progress.state} (sequence ${progress.sequence})`,
    "Recognition",
    `Status: ${
      progress.candidates.length ? "candidate available" : "pending"
    }`,
    `Candidates:\n${candidates}`,
    formatWarnings(progress.warnings),
    formatWorkflowDiagnostics(scan),
    "Active Listings",
    `Status: ${activeSummary ? "available" : "pending"}`,
    activeSummary
      ? `Asking range: ${usd(activeSummary.lower)} – ${usd(activeSummary.upper)}`
      : "Asking range: pending",
    activeSummary
      ? `Approximate max bid: ${usd(activeSummary.approximateMaxBid)}`
      : "Approximate max bid: pending",
    "Sold Listings",
    `Status: ${
      soldCount
        ? `retrieved ${soldCount} comps; valuation pending`
        : progress.state === "fast_priced" ||
            progress.state === "verification_pending"
          ? "verifying in background"
          : "pending"
    }`,
    soldCount
      ? "Sold range: reviewing identity quality"
      : progress.state === "fast_priced" ||
          progress.state === "verification_pending"
        ? "Sold range: verifying; fast estimate is already available"
        : "Sold range: pending",
    progress.state === "fast_priced" ||
    progress.state === "verification_pending"
      ? "Final sold-verified max bid: pending"
      : "Final max bid: pending",
    "Decision support only. Never auto-bids or places orders.",
  ]
    .filter(Boolean)
    .join("\n");
}

function isVisible(video: HTMLVideoElement): boolean {
  const rect = video.getBoundingClientRect();
  const style = globalThis.getComputedStyle(video);
  return (
    rect.width > 0 &&
    rect.height > 0 &&
    style.display !== "none" &&
    style.visibility !== "hidden"
  );
}

export function selectSingleActiveVideo(
  videos: Iterable<HTMLVideoElement>,
  visible: (video: HTMLVideoElement) => boolean = isVisible,
): HTMLVideoElement {
  const candidates = Array.from(videos).filter(
    (video) =>
      visible(video) &&
      !video.paused &&
      !video.ended &&
      video.readyState >= HAVE_CURRENT_DATA &&
      video.videoWidth > 0 &&
      video.videoHeight > 0,
  );

  if (candidates.length !== 1) {
    throw new FrameCaptureError(
      candidates.length === 0
        ? "No visible, playing livestream video is ready."
        : "More than one visible, playing video was found.",
    );
  }

  return candidates[0];
}

export async function captureVideoFrame(
  video: HTMLVideoElement,
  createCanvas: () => HTMLCanvasElement = () =>
    document.createElement("canvas"),
): Promise<Blob> {
  const canvas = createCanvas();
  const crop = recognitionFrameCrop(video.videoWidth, video.videoHeight);
  const scale = Math.min(
    1,
    RECOGNITION_FRAME_MAX_LONG_EDGE / Math.max(crop.width, crop.height),
  );
  canvas.width = Math.max(1, Math.round(crop.width * scale));
  canvas.height = Math.max(1, Math.round(crop.height * scale));

  try {
    const context = canvas.getContext("2d");
    if (!context) {
      throw new FrameCaptureError("Canvas capture is unavailable.");
    }

    context.drawImage(
      video,
      crop.x,
      crop.y,
      crop.width,
      crop.height,
      0,
      0,
      canvas.width,
      canvas.height,
    );
    const blob = await new Promise<Blob | null>((resolve) =>
      canvas.toBlob(resolve, "image/jpeg", RECOGNITION_FRAME_JPEG_QUALITY),
    );
    if (!blob) {
      throw new FrameCaptureError("The livestream frame could not be encoded.");
    }
    return blob;
  } catch (error) {
    if (error instanceof FrameCaptureError) {
      throw error;
    }
    throw new FrameCaptureError("The livestream blocked direct frame capture.");
  } finally {
    canvas.width = 0;
    canvas.height = 0;
    canvas.remove();
  }
}

function recognitionFrameCrop(
  videoWidth: number,
  videoHeight: number,
): { x: number; y: number; width: number; height: number } {
  const width = Math.max(1, Math.round(videoWidth * RECOGNITION_FRAME_CROP.width));
  const height = Math.max(
    1,
    Math.round(videoHeight * RECOGNITION_FRAME_CROP.height),
  );
  const x = Math.max(0, Math.round(videoWidth * RECOGNITION_FRAME_CROP.x));
  const y = Math.max(0, Math.round(videoHeight * RECOGNITION_FRAME_CROP.y));
  return {
    x: Math.min(x, Math.max(0, videoWidth - width)),
    y: Math.min(y, Math.max(0, videoHeight - height)),
    width: Math.min(width, videoWidth),
    height: Math.min(height, videoHeight),
  };
}

export async function postManualScan(
  frame: Blob,
  options: {
    fetchImpl?: typeof fetch;
    scanId?: string;
    capturedAt?: string;
    contemplatedBid?: string;
  } = {},
): Promise<ScanResult> {
  const fetchImpl = options.fetchImpl ?? fetch;
  const scanId = options.scanId ?? crypto.randomUUID();
  const metadata = createManualScanRequest(
    scanId,
    options.capturedAt,
    options.contemplatedBid,
  );
  const form = new FormData();
  form.append("metadata", JSON.stringify(metadata));
  form.append("frame", frame, "whatnot-frame.jpg");

  const response = await fetchImpl(AGENT_SCAN_URL, {
    method: "POST",
    body: form,
  });
  if (!response.ok) {
    throw new Error(`Agent request failed (${response.status}).`);
  }

  const result = (await response.json()) as ScanResult;
  if (
    result.scan_id !== scanId ||
    result.execution_mode !== metadata.execution_mode ||
    !Array.isArray(result.candidates)
  ) {
    throw new Error("Agent returned an invalid scan result.");
  }
  return result;
}

export async function postManualScanAsync(
  frame: Blob,
  options: {
    fetchImpl?: typeof fetch;
    scanId?: string;
    capturedAt?: string;
    contemplatedBid?: string;
    sessionToken?: string;
  } = {},
): Promise<ScanAccepted> {
  const fetchImpl = options.fetchImpl ?? fetch;
  const scanId = options.scanId ?? crypto.randomUUID();
  const metadata = createManualScanRequest(
    scanId,
    options.capturedAt,
    options.contemplatedBid,
  );
  const form = new FormData();
  form.append("metadata", JSON.stringify(metadata));
  form.append("frame", frame, "whatnot-frame.jpg");

  const response = await fetchImpl(AGENT_ASYNC_SCAN_URL, {
    method: "POST",
    body: form,
    headers: options.sessionToken
      ? { "X-FlipRadar-Session": options.sessionToken }
      : undefined,
  });
  if (!response.ok) {
    throw new Error(`Agent async request failed (${response.status}).`);
  }

  const accepted = (await response.json()) as ScanAccepted;
  if (
    accepted.scan_id !== scanId ||
    accepted.execution_mode !== metadata.execution_mode ||
    accepted.state !== "captured" ||
    accepted.sequence !== 0 ||
    typeof accepted.poll_url !== "string"
  ) {
    throw new Error("Agent returned an invalid async scan acceptance.");
  }
  return accepted;
}

export function scanProgressUrl(scanId: string): string {
  return `${AGENT_SCAN_URL}/${encodeURIComponent(scanId)}`;
}

export async function getScanProgress(
  scanId: string,
  options: {
    fetchImpl?: typeof fetch;
    sessionToken?: string;
  } = {},
): Promise<ScanProgressResult> {
  const fetchImpl = options.fetchImpl ?? fetch;
  const response = await fetchImpl(scanProgressUrl(scanId), {
    method: "GET",
    headers: options.sessionToken
      ? { "X-FlipRadar-Session": options.sessionToken }
      : undefined,
  });
  if (!response.ok) {
    throw new Error(`Agent progress request failed (${response.status}).`);
  }

  const progress = (await response.json()) as ScanProgressResult;
  if (
    progress.scan_id !== scanId ||
    typeof progress.sequence !== "number" ||
    !Array.isArray(progress.candidates) ||
    !Array.isArray(progress.warnings)
  ) {
    throw new Error("Agent returned an invalid scan progress result.");
  }
  return progress;
}

export async function postIdentityCorrection(
  scanId: string,
  correction: IdentityCorrectionRequest,
  options: {
    fetchImpl?: typeof fetch;
    sessionToken?: string;
  } = {},
): Promise<ScanProgressResult> {
  const fetchImpl = options.fetchImpl ?? fetch;
  const response = await fetchImpl(AGENT_CORRECTION_URL(scanId), {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(options.sessionToken
        ? { "X-FlipRadar-Session": options.sessionToken }
        : {}),
    },
    body: JSON.stringify(correction),
  });
  if (!response.ok) {
    throw new Error(`Agent correction request failed (${response.status}).`);
  }
  const progress = (await response.json()) as ScanProgressResult;
  if (
    progress.scan_id !== scanId ||
    typeof progress.sequence !== "number" ||
    !Array.isArray(progress.candidates)
  ) {
    throw new Error("Agent returned an invalid correction result.");
  }
  return progress;
}

function defaultProgressWait(milliseconds: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

const DEFAULT_PROGRESS_MAX_ATTEMPTS = Number.POSITIVE_INFINITY;
const FLOATING_PANEL_SAFE_MARGIN = 12;

export interface PanelPosition {
  left: number;
  top: number;
}

export interface PanelRect {
  width: number;
  height: number;
}

export interface ViewportRect {
  width: number;
  height: number;
}

function clamp(value: number, min: number, max: number): number {
  return Math.min(Math.max(value, min), max);
}

export function clampPanelPosition(
  position: PanelPosition,
  panel: PanelRect,
  viewport: ViewportRect,
  margin = FLOATING_PANEL_SAFE_MARGIN,
): PanelPosition {
  const maxLeft = Math.max(margin, viewport.width - panel.width - margin);
  const maxTop = Math.max(margin, viewport.height - panel.height - margin);
  return {
    left: clamp(position.left, margin, maxLeft),
    top: clamp(position.top, margin, maxTop),
  };
}

export function applyPanelPosition(
  panel: HTMLElement,
  position: PanelPosition,
): void {
  panel.style.left = `${Math.round(position.left)}px`;
  panel.style.top = `${Math.round(position.top)}px`;
  panel.style.right = "auto";
  panel.style.bottom = "auto";
}

export async function pollScanProgress(
  accepted: ScanAccepted,
  options: {
    progressTransport?: ProgressTransport;
    fetchImpl?: typeof fetch;
    sessionToken?: string;
    wait?: ProgressWait;
    maxAttempts?: number;
    onProgress?: (progress: ScanProgressResult) => void;
    sequenceGate?: LatestProgressSequenceGate;
  } = {},
): Promise<ScanProgressResult> {
  const progressTransport =
    options.progressTransport ??
    ((scanId: string) =>
      getScanProgress(scanId, {
        fetchImpl: options.fetchImpl,
        sessionToken: options.sessionToken,
      }));
  const wait = options.wait ?? defaultProgressWait;
  const maxAttempts = options.maxAttempts ?? DEFAULT_PROGRESS_MAX_ATTEMPTS;
  const sequenceGate = options.sequenceGate ?? new LatestProgressSequenceGate();

  for (let attempt = 0; attempt < maxAttempts; attempt += 1) {
    if (attempt > 0) {
      await wait(accepted.poll_after_ms);
    }
    const progress = await progressTransport(accepted.scan_id);
    if (!sequenceGate.accept(progress)) {
      continue;
    }
    options.onProgress?.(progress);
    if (isTerminalProgress(progress)) {
      return progress;
    }
  }

  throw new Error("Agent progress polling did not complete in time.");
}

export async function runTrustedManualScan(
  event: Pick<MouseEvent, "isTrusted">,
  options: {
    videos?: Iterable<HTMLVideoElement>;
    visible?: (video: HTMLVideoElement) => boolean;
    createCanvas?: () => HTMLCanvasElement;
    fetchImpl?: typeof fetch;
    transport?: FrameTransport;
    scanId?: string;
    capturedAt?: string;
    contemplatedBid?: string;
    onFrameCaptured?: FrameCapturedCallback;
  } = {},
): Promise<ScanResult> {
  if (!event.isTrusted) {
    throw new Error("Scan requires a trusted user click.");
  }

  const videos =
    options.videos ?? document.querySelectorAll<HTMLVideoElement>("video");
  const scanId = options.scanId ?? crypto.randomUUID();
  const capturedAt = options.capturedAt;
  const video = selectSingleActiveVideo(videos, options.visible);
  let frame: Blob | null = await captureVideoFrame(
    video,
    options.createCanvas,
  );
  options.onFrameCaptured?.(frame, scanId);

  try {
    if (options.transport) {
      return await options.transport(
        frame,
        createManualScanRequest(
          scanId,
          capturedAt,
          options.contemplatedBid,
        ),
      );
    }
    return await postManualScan(frame, { ...options, scanId, capturedAt });
  } finally {
    frame = null;
  }
}

export async function runTrustedProgressiveManualScan(
  event: Pick<MouseEvent, "isTrusted">,
  options: {
    videos?: Iterable<HTMLVideoElement>;
    visible?: (video: HTMLVideoElement) => boolean;
    createCanvas?: () => HTMLCanvasElement;
    fetchImpl?: typeof fetch;
    asyncTransport?: AsyncFrameTransport;
    progressTransport?: ProgressTransport;
    scanId?: string;
    capturedAt?: string;
    contemplatedBid?: string;
    sessionToken?: string;
    wait?: ProgressWait;
    maxAttempts?: number;
    onUpdate?: (update: ProgressiveScanUpdate) => void;
    onFrameCaptured?: FrameCapturedCallback;
  } = {},
): Promise<ScanProgressResult> {
  if (!event.isTrusted) {
    throw new Error("Scan requires a trusted user click.");
  }

  const videos =
    options.videos ?? document.querySelectorAll<HTMLVideoElement>("video");
  const metadata = createManualScanRequest(
    options.scanId ?? crypto.randomUUID(),
    options.capturedAt,
    options.contemplatedBid,
  );
  const video = selectSingleActiveVideo(videos, options.visible);
  let frame: Blob | null = await captureVideoFrame(
    video,
    options.createCanvas,
  );
  options.onFrameCaptured?.(frame, metadata.scan_id);

  try {
    const accepted = options.asyncTransport
      ? await options.asyncTransport(frame, metadata)
      : await postManualScanAsync(frame, {
          fetchImpl: options.fetchImpl,
          scanId: metadata.scan_id,
          capturedAt: metadata.captured_at,
          contemplatedBid: options.contemplatedBid,
          sessionToken: options.sessionToken,
        });
    options.onUpdate?.({ accepted });
    return await pollScanProgress(accepted, {
      progressTransport: options.progressTransport,
      fetchImpl: options.fetchImpl,
      sessionToken: options.sessionToken,
      wait: options.wait,
      maxAttempts: options.maxAttempts,
      onProgress: (progress) => options.onUpdate?.({ progress }),
    });
  } finally {
    frame = null;
  }
}

export function mountManualScanUi(
  documentRef: Document = document,
  transport?: FrameTransport,
  progressive?: {
    asyncTransport: AsyncFrameTransport;
    progressTransport: ProgressTransport;
  },
): void {
  if (window.top !== window.self || documentRef.querySelector("#flipradar-m3")) {
    return;
  }

  const host = documentRef.createElement("div");
  host.id = "flipradar-m3";
  const shadow = host.attachShadow({
    mode:
      documentRef.documentElement.dataset.flipradarE2e === "true"
        ? "open"
        : "closed",
  });
  const style = documentRef.createElement("style");
  const panel = documentRef.createElement("section");
  const header = documentRef.createElement("header");
  const titleGroup = documentRef.createElement("div");
  const brandRow = documentRef.createElement("div");
  const logo = documentRef.createElement("span");
  const title = documentRef.createElement("h2");
  const subtitle = documentRef.createElement("p");
  const connection = documentRef.createElement("span");
  const minimizeButton = documentRef.createElement("button");
  const body = documentRef.createElement("div");
  const tabs = documentRef.createElement("div");
  const scanTab = documentRef.createElement("button");
  const historyTab = documentRef.createElement("button");
  const scanPage = documentRef.createElement("section");
  const historyPage = documentRef.createElement("section");
  const inputCard = documentRef.createElement("div");
  const resultShell = documentRef.createElement("div");
  const historyList = documentRef.createElement("div");
  const scanButton = documentRef.createElement("button");
  const scanHelp = documentRef.createElement("p");
  const scanFooter = documentRef.createElement("div");
  const status = documentRef.createElement("p");
  const result = documentRef.createElement("pre");
  const requestGate = new LatestRequestGate();
  const e2eMode =
    documentRef.documentElement.dataset.flipradarE2e === "true";
  let activeTab: "scan" | "history" = "scan";
  let isMinimized = false;
  let currentDashboard: ScanDashboardViewModel | undefined;
  const scanHistory: ScanHistoryItemViewModel[] = [];
  const framePreviewUrls = new Map<string, string>();
  const selectedActiveEvidenceByScanId = new Map<string, string>();
  let dragState:
    | {
        pointerId: number;
        offsetX: number;
        offsetY: number;
      }
    | undefined;

  const updateMinimizedState = (): void => {
    panel.classList.toggle("is-minimized", isMinimized);
    panel.dataset.state = isMinimized ? "minimized" : "expanded";
    minimizeButton.replaceChildren(
      isMinimized
        ? createElement("span", undefined, "+")
        : minusGlyph(),
    );
    minimizeButton.setAttribute(
      "aria-label",
      isMinimized ? "Expand FlipRadar panel" : "Minimize FlipRadar panel",
    );
    minimizeButton.setAttribute("aria-expanded", String(!isMinimized));
      };

  const readSessionToken = async (): Promise<string | undefined> => {
    const chromeApi = globalThis.chrome;
    if (!chromeApi?.storage?.session?.get) {
      return undefined;
    }
    try {
      const values = await chromeApi.storage.session.get("flipradarSessionToken");
      const token = values?.flipradarSessionToken;
      return typeof token === "string" && token ? token : undefined;
    } catch {
      return undefined;
    }
  };

  const promptCorrectedIdentity = (
    identity: ProductIdentity | undefined,
  ): ProductIdentity | undefined => {
    if (!identity) {
      return undefined;
    }
    const casting = window.prompt("Casting / model name", identity.casting ?? "")?.trim();
    if (casting === undefined) {
      return undefined;
    }
    const yearText = window.prompt(
      "Release year (blank if unknown)",
      identity.release_year ? String(identity.release_year) : "",
    )?.trim();
    if (yearText === undefined) {
      return undefined;
    }
    const color = window.prompt("Color (blank if unknown)", identity.color ?? "")?.trim();
    if (color === undefined) {
      return undefined;
    }
    const rarity = window.prompt(
      "Variant / rarity (blank if unknown)",
      identity.rarity_variant ?? "",
    )?.trim();
    if (rarity === undefined) {
      return undefined;
    }
    const releaseYear = yearText ? Number.parseInt(yearText, 10) : undefined;
    const uncertain = new Set(identity.uncertain_fields ?? []);
    if (casting) uncertain.delete("casting");
    if (releaseYear && Number.isFinite(releaseYear)) uncertain.delete("release_year");
    if (color) uncertain.delete("color");
    if (rarity) uncertain.delete("rarity_variant");
    return {
      ...identity,
      casting: casting || undefined,
      model_name: casting || identity.model_name,
      release_year:
        releaseYear && Number.isFinite(releaseYear) ? releaseYear : undefined,
      color: color || undefined,
      rarity_variant: rarity || undefined,
      uncertain_fields: [...uncertain],
    };
  };

  const applyIdentityCorrection = async (
    dashboard: ScanDashboardViewModel,
  ): Promise<void> => {
    const corrected = promptCorrectedIdentity(dashboard.productIdentity);
    if (!corrected) {
      status.textContent = dashboard.productIdentity
        ? "Identity correction cancelled"
        : "No structured identity is available to edit yet.";
      return;
    }
    status.dataset.state = "busy";
    status.textContent = "Repricing corrected identity…";
    setSystemStatus("live");
    try {
      const progress = await postIdentityCorrection(
        dashboard.scanId,
        { product_identity: corrected },
        { sessionToken: await readSessionToken() },
      );
      const nextDashboard = createProgressDashboardViewModel(progress);
      renderDashboard(nextDashboard);
      rememberDashboard(nextDashboard);
      status.dataset.state = "ready";
      status.textContent =
        progress.state === "completed" || progress.state === "verified"
          ? "Identity correction repriced"
          : "Identity correction degraded";
      setSystemStatus(
        progress.state === "completed" || progress.state === "verified"
          ? "live"
          : "degraded",
      );
    } catch (error) {
      status.dataset.state = "error";
      status.textContent =
        error instanceof Error ? error.message : "Identity correction failed.";
      setSystemStatus("degraded");
    }
  };

  const renderResult = (text: string): void => {
    resultShell.replaceChildren();
    result.textContent = text;
    if (text) {
      resultShell.append(result);
    }
    resultShell.hidden = text.length === 0;
  };

  const createElement = <K extends keyof HTMLElementTagNameMap>(
    tag: K,
    className?: string,
    text?: string,
  ): HTMLElementTagNameMap[K] => {
    const element = documentRef.createElement(tag);
    if (className) {
      element.className = className;
    }
    if (text !== undefined) {
      element.textContent = text;
    }
    return element;
  };

  const setSystemStatus = (state: SystemStatus): void => {
    connection.className = `flipradar-system-pill ${state}`;
    connection.replaceChildren(
      createElement("span", "flipradar-system-dot"),
      createElement(
        "span",
        undefined,
        state === "idle" ? "Idle" : state === "live" ? "Live" : "Degraded",
      ),
    );
  };

  const setScanButtonLabel = (label: string): void => {
    scanButton.replaceChildren(cameraGlyph(), createElement("span", undefined, label));
  };

  const inlineSvg = (markup: string): HTMLElement => {
    const wrapper = createElement("span", "flipradar-svg");
    wrapper.innerHTML = markup;
    wrapper.setAttribute("aria-hidden", "true");
    return wrapper;
  };

  const logoGlyph = (): HTMLElement =>
    inlineSvg(
      '<svg width="15" height="15" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="9" stroke="#fff" stroke-width="1.6" opacity=".55"/><circle cx="12" cy="12" r="4.5" stroke="#fff" stroke-width="1.6" opacity=".85"/><circle cx="12" cy="12" r="1.4" fill="#fff"/></svg>',
    );

  const carGlyph = (): HTMLElement =>
    inlineSvg(
      '<svg width="24" height="24" viewBox="0 0 24 24" fill="none"><path d="M3 15.5 4.4 10a2 2 0 0 1 1.9-1.4h11.4a2 2 0 0 1 1.9 1.4L21 15.5" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/><rect x="2.5" y="15.3" width="19" height="3.6" rx="1.6" stroke="currentColor" stroke-width="1.4"/><circle cx="7.2" cy="19.2" r="1.6" fill="currentColor"/><circle cx="16.8" cy="19.2" r="1.6" fill="currentColor"/></svg>',
    );

  const cameraGlyph = (): HTMLElement =>
    inlineSvg(
      '<svg width="14" height="14" viewBox="0 0 24 24" fill="none"><path d="M4 8h3l1.5-2h7L17 8h3a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1Z" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><circle cx="12" cy="13.5" r="3.2" stroke="currentColor" stroke-width="1.6"/></svg>',
    );

  const chevronGlyph = (): HTMLElement =>
    inlineSvg(
      '<svg width="10" height="6" viewBox="0 0 10 6" fill="none"><path d="M1 1l4 4 4-4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    );

  const minusGlyph = (): HTMLElement =>
    inlineSvg(
      '<svg width="10" height="10" viewBox="0 0 10 10"><line x1="1" y1="5" x2="9" y2="5" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>',
    );

  const heroPriceLabel = (dashboard: ScanDashboardViewModel): string => {
    if (dashboard.active.status !== "available") {
      return "—";
    }
    return (
      dashboard.active.conservativeProxyLabel ??
      dashboard.active.mainPriceLabel ??
      "—"
    );
  };

  const activeRangeSubtext = (dashboard: ScanDashboardViewModel): string => {
    if (dashboard.active.status !== "available") {
      return "Capture a frame to see current asking prices.";
    }
    const range =
      dashboard.active.askingRangeLabel ?? dashboard.active.mainPriceLabel;
    const count = dashboard.active.listingCount ?? 0;
    return `Range ${range} · ${count} active listings`;
  };

  const referenceConfidence = (dashboard: ScanDashboardViewModel): number | undefined =>
    dashboard.active.confidence ?? dashboard.topCandidate?.confidence;

  const soldCompsAvailable = (dashboard: ScanDashboardViewModel): boolean =>
    dashboard.sold.status === "available" || dashboard.sold.status === "warning";

  const soldRangeLabel = (dashboard: ScanDashboardViewModel): string => {
    const line = dashboard.sold.lines.find(
      (item) =>
        item.startsWith("Sold range:") || item.startsWith("Raw sold range:"),
    );
    return line?.replace(/^Raw sold range: |^Sold range: /, "") ?? "Unavailable";
  };

  const soldRepresentativeLabel = (dashboard: ScanDashboardViewModel): string => {
    const median = dashboard.sold.lines
      .find((line) => line.startsWith("Sold median:") || line.startsWith("Raw sold median:"))
      ?.replace(/^Raw sold median: |^Sold median: /, "")
      .replace(/\s+\(.+\)$/, "");
    return median ?? soldRangeLabel(dashboard);
  };

  const previewUrlForDashboard = (dashboard: ScanDashboardViewModel): string | undefined =>
    dashboard.primaryImage?.url ??
    framePreviewUrls.get(dashboard.scanId) ??
    dashboard.topCandidate?.thumbnailUrl;

  const copyDiagnostics = async (dashboard: ScanDashboardViewModel): Promise<void> => {
    const payload = createDiagnosticsPayload(dashboard);
    await navigator.clipboard.writeText(payload);
  };

  const renderFooter = (dashboard?: ScanDashboardViewModel): void => {
    scanFooter.replaceChildren();
    scanFooter.append(
      createElement(
        "span",
        undefined,
        "Decision support only. FlipRadar never bids or places orders.",
      ),
    );
    if (!dashboard) {
      return;
    }
    const copy = createElement(
      "button",
      "flipradar-copy-diagnostics",
      "Copy diagnostic info for support",
    );
    copy.type = "button";
    copy.addEventListener("click", async () => {
      try {
        await copyDiagnostics(dashboard);
        status.textContent = "Diagnostic info copied.";
      } catch {
        status.textContent = "Could not copy diagnostic info.";
      }
    });
    scanFooter.append(copy);
  };

  const openImageLightbox = (
    imageUrl: string | undefined,
    caption: string,
  ): void => {
    if (!imageUrl) {
      return;
    }
    const overlay = createElement("div", "flipradar-lightbox");
    const dialog = createElement("div", "flipradar-lightbox-dialog");
    dialog.setAttribute("role", "dialog");
    dialog.setAttribute("aria-modal", "true");
    dialog.setAttribute("aria-label", "Compare captured item image");
    const close = createElement("button", "flipradar-lightbox-close", "×");
    close.type = "button";
    close.setAttribute("aria-label", "Close image preview");
    const image = documentRef.createElement("img");
    image.src = imageUrl;
    image.alt = caption;
    const text = createElement(
      "p",
      undefined,
      "Compare this active listing image against the item on stream before trusting the price.",
    );
    const closeLightbox = (): void => overlay.remove();
    close.addEventListener("click", closeLightbox);
    overlay.addEventListener("click", (event) => {
      if (event.target === overlay) {
        closeLightbox();
      }
    });
    dialog.append(close, image, text);
    overlay.append(dialog);
    shadow.append(overlay);
  };

  const renderMeter = (
    label: string,
    valueLabel: string,
    value: number,
    tier: ConfidenceTier,
    ariaLabel: string,
  ): HTMLElement => {
    const row = createElement("div", "flipradar-meter-row");
    const track = createElement("div", "flipradar-meter-track");
    track.setAttribute("role", "progressbar");
    track.setAttribute("aria-label", ariaLabel);
    track.setAttribute("aria-valuemin", "0");
    track.setAttribute("aria-valuemax", "100");
    track.setAttribute("aria-valuenow", String(Math.round(value)));
    const fill = createElement("span", `flipradar-meter-fill ${tier}`);
    fill.style.width = `${Math.max(0, Math.min(100, value))}%`;
    track.append(fill);
    row.append(
      createElement("span", "flipradar-meter-label", label),
      track,
      createElement("span", `flipradar-meter-value ${tier}`, valueLabel),
    );
    return row;
  };

  const renderIdentityCard = (
    dashboard: ScanDashboardViewModel,
  ): HTMLElement | undefined => {
    const identity = dashboard.identity;
    if (!identity) {
      return undefined;
    }
    const card = createElement("section", "flipradar-identity-card");
    const headerRow = createElement("div", "flipradar-identity-header");
    headerRow.append(
      createElement("p", "flipradar-identity-eyebrow", "Product identity"),
      createElement("p", "flipradar-identity-version", identity.version ?? "unversioned"),
    );
    card.append(headerRow, createElement("h4", "flipradar-identity-title", identity.title));
    if (dashboard.productIdentity) {
      const action = createElement(
        "button",
        "flipradar-identity-action",
        "Edit & re-run pricing",
      );
      action.type = "button";
      action.addEventListener("click", () => {
        void applyIdentityCorrection(dashboard);
      });
      card.append(action);
    }
    if (identity.rows.length > 0) {
      const grid = createElement("div", "flipradar-identity-grid");
      for (const row of identity.rows) {
        const item = createElement(
          "div",
          `flipradar-identity-field ${row.uncertain ? "uncertain" : "confirmed"}`,
        );
        item.append(
          createElement("span", "flipradar-identity-label", row.label),
          createElement("strong", undefined, row.value),
        );
        grid.append(item);
      }
      card.append(grid);
    }
    if (identity.uncertainFields.length > 0) {
      card.append(
        createElement(
          "p",
          "flipradar-identity-uncertain",
          `Uncertain: ${identity.uncertainFields.slice(0, 5).join(", ")}`,
        ),
      );
    }
    if (identity.query) {
      card.append(
        createElement(
          "p",
          "flipradar-identity-query",
          `Pricing query: ${identity.query}`,
        ),
      );
    }
    return card;
  };

  const renderActiveListingGallery = (
    dashboard: ScanDashboardViewModel,
    selectedEvidenceId: string | undefined,
  ): HTMLElement | undefined => {
    if (!dashboard.activeListingImages.length) {
      return undefined;
    }
    const selected =
      dashboard.activeListingImages.find(
        (item) => item.evidenceId === selectedEvidenceId,
      ) ?? dashboard.activeListingImages[0];
    const card = createElement("section", "flipradar-active-gallery-card");
    const headerRow = createElement("div", "flipradar-active-gallery-header");
    headerRow.append(
      createElement("p", "flipradar-identity-eyebrow", "Active listing images"),
      createElement(
        "p",
        "flipradar-active-gallery-selected",
        `Selected listing ${selected.priceLabel}`,
      ),
    );
    const strip = createElement("div", "flipradar-active-gallery-strip");
    for (const item of dashboard.activeListingImages) {
      const isSelected = item.evidenceId === selected.evidenceId;
      const button = createElement(
        "button",
        `flipradar-active-gallery-item ${isSelected ? "selected" : ""}`,
      );
      button.type = "button";
      button.setAttribute("aria-label", item.selectedLabel);
      button.setAttribute("aria-pressed", String(isSelected));
      const image = documentRef.createElement("img");
      image.src = item.imageUrl;
      image.alt = item.title;
      image.loading = "lazy";
      image.referrerPolicy = "no-referrer";
      const meta = createElement("span", "flipradar-active-gallery-meta");
      meta.append(
        createElement("strong", undefined, item.priceLabel),
        createElement("span", undefined, item.matchLabel),
      );
      button.append(image, meta);
      button.addEventListener("click", () => {
        selectedActiveEvidenceByScanId.set(dashboard.scanId, item.evidenceId);
        status.textContent = `Selected active listing · ${item.priceLabel}`;
        renderDashboard(dashboard);
      });
      strip.append(button);
    }
    const title = createElement("p", "flipradar-active-gallery-title", selected.title);
    card.append(headerRow, strip, title);
    return card;
  };

  const renderIdleDashboard = (): void => {
    resultShell.replaceChildren();
    resultShell.hidden = false;
    renderFooter();
    const root = createElement("div", "flipradar-dashboard");
    const visual = createElement("section", "flipradar-visual-confirm idle");
    const placeholder = createElement("div", "flipradar-product-preview placeholder");
    placeholder.append(carGlyph());
    visual.append(
      placeholder,
      createElement("h3", "flipradar-product-name", "Capture a frame to identify the item"),
      createElement("p", "flipradar-visual-helper", "No product match yet."),
    );

    const activeHero = createElement("section", "flipradar-price-area single");
    const activeCell = createElement("div", "flipradar-price-cell active");
    activeCell.append(
      createElement("span", "flipradar-hero-glow"),
      createElement("p", "flipradar-hero-eyebrow", "Active listings price"),
      createElement("div", "flipradar-hero-number", "—"),
      createElement(
        "p",
        "flipradar-hero-subtext",
        "Capture a frame to see current asking prices.",
      ),
    );
    activeHero.append(activeCell);

    root.append(visual, activeHero);
    resultShell.append(root);
  };

  const appendLines = (container: HTMLElement, lines: string[]): void => {
    for (const line of lines) {
      const item = createElement("li", undefined, line);
      container.append(item);
    }
  };

  const renderBadge = (text: string, kind: string): HTMLElement => {
    return createElement("span", `flipradar-badge ${kind}`, text);
  };

  const renderSummaryCard = (
    titleText: string,
    summary: SummaryViewModel | ActiveListingSummaryViewModel,
    kind: "sold" | "active",
  ): HTMLElement => {
    const card = createElement(
      "section",
      `flipradar-card flipradar-price-card ${kind} ${summary.status}`,
    );
    const headerRow = createElement("div", "flipradar-card-header");
    headerRow.append(
      createElement("h3", undefined, titleText),
      renderBadge(summary.badge, summary.status),
    );
    const main = createElement("p", "flipradar-main-price", summary.mainPriceLabel);
    const lines = createElement("ul", "flipradar-detail-list");
    appendLines(lines, summary.lines);
    card.append(headerRow, main);
    if ("approximateMaxBidLabel" in summary && summary.approximateMaxBidLabel) {
      const maxBid = createElement("p", "flipradar-max-bid");
      maxBid.append(
        createElement("span", undefined, "Approx. Max Bid"),
        createElement("strong", undefined, summary.approximateMaxBidLabel),
      );
      card.append(maxBid);
    }
    if ("warning" in summary && summary.warning) {
      card.append(createElement("p", "flipradar-warning-note", `⚠ ${summary.warning}`));
    }
    if (summary.reason) {
      card.append(createElement("p", "flipradar-muted", summary.reason));
    }
    card.append(lines);
    return card;
  };

  const renderDashboard = (dashboard: ScanDashboardViewModel): void => {
    currentDashboard = dashboard;
    resultShell.replaceChildren();
    resultShell.hidden = false;
    renderFooter(dashboard);

    const root = createElement("div", "flipradar-dashboard");
    const topCandidate = dashboard.topCandidate;
    const confidencePct = topCandidate ? Math.round(topCandidate.confidence * 100) : 0;
    const tier = confidenceTier(topCandidate?.confidence);
    const selectedActiveEvidenceId = selectedActiveEvidenceByScanId.get(dashboard.scanId);
    const selectedActiveListing = dashboard.activeListingImages.find(
      (item) => item.evidenceId === selectedActiveEvidenceId,
    );
    const selectedImage: ProductImageViewModel | undefined = selectedActiveListing
      ? {
          url: selectedActiveListing.imageUrl,
          alt: selectedActiveListing.title,
          sourceLabel: "Selected active listing image",
        }
      : undefined;
    const framePreviewUrl = framePreviewUrls.get(dashboard.scanId);
    const previewUrl =
      selectedImage?.url ??
      framePreviewUrl ??
      dashboard.primaryImage?.url ??
      dashboard.topCandidate?.thumbnailUrl;
    const previewCaption =
      selectedImage?.alt ??
      (framePreviewUrl ? "Captured scan frame" : topCandidate?.name) ??
      "Captured item frame";
    const soldAvailable = soldCompsAvailable(dashboard);

    const visual = createElement("section", "flipradar-visual-confirm");
    const previewButton = createElement("button", `flipradar-product-preview ${tier}`);
    previewButton.type = "button";
    previewButton.setAttribute("aria-label", "Open matched product image preview");
    if (previewUrl) {
      const preview = documentRef.createElement("img");
      preview.src = previewUrl;
      preview.alt = previewCaption;
      preview.loading = "lazy";
      preview.referrerPolicy = "no-referrer";
      previewButton.append(preview);
    } else {
      previewButton.append(carGlyph());
    }
    previewButton.addEventListener("click", () =>
      openImageLightbox(previewUrl, previewCaption),
    );
    const matchMeta = createElement("div", "flipradar-match-meta");
    matchMeta.append(
      createElement(
        "h3",
        "flipradar-product-name",
        topCandidate?.name ?? "No confident product match",
      ),
    );
    const chips = createElement("div", "flipradar-chip-row");
    chips.append(
      createElement(
        "span",
        "flipradar-category-chip",
        topCandidate ? `Candidate #${topCandidate.rank}` : "No candidate",
      ),
      createElement(
        "span",
        "flipradar-category-chip",
        selectedImage?.sourceLabel ??
          (framePreviewUrl ? "Captured scan frame" : dashboard.primaryImage?.sourceLabel) ??
          "Captured frame fallback",
      ),
      createElement(
        "span",
        `flipradar-match-chip ${tier}`,
        topCandidate ? `${confidencePct}% match` : "No match",
      ),
    );
    matchMeta.append(chips);
    visual.append(previewButton, matchMeta);

    const priceArea = createElement(
      "section",
      `flipradar-price-area ${soldAvailable ? "split" : "single"}`,
    );
    const activeCell = createElement("div", "flipradar-price-cell active");
    const heroValue = heroPriceLabel(dashboard);
    const activePrice = createElement("div", "flipradar-hero-number");
    if (heroValue.startsWith("$")) {
      activePrice.append(
        createElement("span", "flipradar-currency", "$"),
        documentRef.createTextNode(heroValue.slice(1)),
      );
    } else {
      activePrice.textContent = heroValue;
    }
    activeCell.append(
      createElement("span", "flipradar-hero-glow"),
      createElement("p", "flipradar-hero-eyebrow", "Active listings price"),
      activePrice,
      createElement("p", "flipradar-hero-subtext", activeRangeSubtext(dashboard)),
    );
    priceArea.append(activeCell);

    if (soldAvailable) {
      const soldCell = createElement("div", "flipradar-price-cell sold");
      const soldPrice = createElement(
        "div",
        "flipradar-hero-number sold",
        soldRepresentativeLabel(dashboard),
      );
      soldCell.append(
        createElement("p", "flipradar-hero-eyebrow", "Sold (30d)"),
        soldPrice,
        createElement(
          "p",
          "flipradar-hero-subtext",
          `${soldRangeLabel(dashboard)} · ${referenceConfidence(dashboard) === undefined ? "—" : percent(referenceConfidence(dashboard)!)} reference`,
        ),
      );
      priceArea.append(soldCell);
    }

    const notices = createElement("section", "flipradar-notices");
    if (topCandidate && topCandidate.confidence < 0.6) {
      const notice = createElement("div", `flipradar-notice ${tier}`);
      const action = createElement("button", "flipradar-inline-action", "View image");
      action.type = "button";
      action.addEventListener("click", () =>
        openImageLightbox(previewUrl, topCandidate.name),
      );
      notice.append(
        createElement("span", "flipradar-notice-icon", "⚠"),
        createElement(
          "p",
          undefined,
          `Low match confidence (${confidencePct}%) — this price may be for a different item. `,
        ),
      );
      notice.querySelector("p")?.append(action);
      notices.append(notice);
    }
    if (!soldAvailable && dashboard.active.status === "available") {
      const notice = createElement("div", "flipradar-notice bad");
      const action = createElement("button", "flipradar-inline-action", "Reconnect in Settings");
      action.type = "button";
      action.addEventListener("click", () => {
        status.textContent = "Settings deep link is not configured yet.";
      });
      notice.append(
        createElement("span", "flipradar-notice-icon", "⚠"),
        createElement(
          "p",
          undefined,
          "Sold verification failed — shown price is active asking only, not confirmed sold market value. ",
        ),
      );
      notice.querySelector("p")?.append(action);
      notices.append(notice);
    }

    const meters = createElement("section", "flipradar-meters");
    meters.append(
      renderMeter(
        "ID match",
        topCandidate ? `${confidencePct}%` : "—",
        confidencePct,
        tier,
        "ID match confidence",
      ),
      renderMeter(
        "Sold comps",
        soldAvailable ? "Available" : "Offline",
        soldAvailable ? 100 : 0,
        soldAvailable ? "good" : "bad",
        `Sold comps: ${soldAvailable ? "Available" : "Offline"}`,
      ),
    );

    root.append(visual);
    root.append(priceArea);
    const activeGallery = renderActiveListingGallery(
      dashboard,
      selectedActiveListing?.evidenceId,
    );
    if (activeGallery) {
      root.append(activeGallery);
    }
    if (notices.childElementCount > 0) {
      root.append(notices);
    }
    root.append(meters);
    resultShell.append(root);
  };

  const renderHistory = (): void => {
    historyList.replaceChildren();
    if (!scanHistory.length) {
      const empty = createElement("div", "flipradar-history-empty");
      empty.append(
        createElement("strong", undefined, "No scans yet"),
        createElement(
          "p",
          undefined,
          "Capture a livestream frame to start building your scan history.",
        ),
      );
      historyList.append(empty);
      return;
    }
    for (const item of scanHistory) {
      const tier = confidenceTier(item.confidence ?? undefined);
      const button = createElement("button", `flipradar-history-item ${tier}`);
      button.type = "button";
      const thumb = createElement("span", `flipradar-history-thumb ${tier}`);
      const thumbnailUrl = previewUrlForDashboard(item.dashboard);
      if (thumbnailUrl) {
        const thumbnail = documentRef.createElement("img");
        thumbnail.src = thumbnailUrl;
        thumbnail.alt = "";
        thumbnail.loading = "lazy";
        thumbnail.referrerPolicy = "no-referrer";
        thumb.append(thumbnail);
      } else {
        thumb.append(carGlyph());
      }
      const copy = createElement("span", "flipradar-history-copy");
      copy.append(
        createElement("strong", "flipradar-history-name", item.productName),
        createElement("span", "flipradar-history-time", item.timeLabel),
      );
      const priceGroup = createElement("span", "flipradar-history-price-group");
      priceGroup.append(
        createElement("span", "flipradar-history-price", `${item.askingPriceLabel} asking`),
        createElement("span", `flipradar-history-badge ${tier}`, `${item.confidenceLabel} match`),
      );
      button.append(
        thumb,
        copy,
        priceGroup,
      );
      button.addEventListener("click", () => {
        switchTab("scan");
        renderDashboard(item.dashboard);
        status.textContent = `Viewing history item · ${item.status}`;
        setSystemStatus(item.status === "complete" ? "live" : "degraded");
      });
      historyList.append(button);
    }
  };

  const switchTab = (tab: "scan" | "history"): void => {
    activeTab = tab;
    scanTab.setAttribute("aria-selected", String(activeTab === "scan"));
    historyTab.setAttribute("aria-selected", String(activeTab === "history"));
    scanPage.hidden = activeTab !== "scan";
    historyPage.hidden = activeTab !== "history";
    if (activeTab === "history") {
      renderHistory();
    } else if (currentDashboard) {
      renderDashboard(currentDashboard);
    }
  };

  const rememberDashboard = (dashboard: ScanDashboardViewModel): void => {
    scanHistory.unshift(createScanHistoryItemViewModel(dashboard));
    const removed = scanHistory.splice(10);
    for (const item of removed) {
      const previewUrl = framePreviewUrls.get(item.scanId);
      if (previewUrl) {
        URL.revokeObjectURL(previewUrl);
        framePreviewUrls.delete(item.scanId);
      }
    }
  };

  const rememberFramePreview = (frame: Blob, scanId: string): void => {
    const previous = framePreviewUrls.get(scanId);
    if (previous) {
      URL.revokeObjectURL(previous);
    }
    framePreviewUrls.set(scanId, URL.createObjectURL(frame));
  };

  const keepPanelInViewport = (): void => {
    const rect = panel.getBoundingClientRect();
    applyPanelPosition(
      panel,
      clampPanelPosition(
        { left: rect.left, top: rect.top },
        { width: rect.width, height: rect.height },
        { width: window.innerWidth, height: window.innerHeight },
      ),
    );
  };

  style.textContent = `
    :host{all:initial;color-scheme:dark;--ink-900:#131418;--ink-850:#191b20;--ink-800:#20222a;--ink-750:#282b34;--border:rgba(255,255,255,.07);--border-strong:rgba(255,255,255,.14);--text-1:#f4f3f1;--text-2:#9d9b9f;--text-3:#63626b;--indigo:#6e8bf7;--violet:#8b6ef7;--violet-glow:rgba(139,110,247,.22);--teal:#2fbfa0;--teal-bg:rgba(47,191,160,.14);--teal-text:#5fe0c4;--good:#45bd7f;--good-lt:#8de6b0;--good-bg:rgba(69,189,127,.14);--warn:#e0a23f;--warn-lt:#ffcf7d;--warn-bg:rgba(224,162,63,.14);--bad:#ea6f6a;--bad-lt:#ff9d8f;--bad-bg:rgba(234,111,106,.14)}
    *,*::before,*::after{box-sizing:border-box}
    .flipradar-panel{position:fixed;right:16px;top:12px;bottom:0;z-index:2147483647;width:392px;max-width:calc(100vw - 24px);height:calc(100vh - 12px);display:flex;flex-direction:column;overflow:hidden;border:1px solid var(--border);border-radius:18px;background:linear-gradient(180deg,var(--ink-850),var(--ink-900) 40%);color:var(--text-1);font:400 12px/1.45 Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;box-shadow:0 1px 0 rgba(255,255,255,.05) inset,0 50px 90px -40px rgba(0,0,0,.75),0 12px 30px -15px rgba(0,0,0,.5)}
    .flipradar-panel.is-minimized{height:58px;bottom:auto}
    .flipradar-header{display:flex;align-items:center;gap:10px;padding:16px 19px 15px;cursor:grab;touch-action:none;user-select:none}
    .flipradar-header:active{cursor:grabbing}
    .flipradar-title-group{min-width:0;display:grid;gap:2px;margin-right:auto}
    .flipradar-brand-row{display:flex;align-items:center;gap:8px;min-width:0}
    .flipradar-logo{display:grid;place-items:center;width:26px;height:26px;border-radius:8px;background:linear-gradient(135deg,var(--indigo),var(--violet));box-shadow:0 4px 10px -3px rgba(139,110,247,.55)}
    .flipradar-svg{display:inline-grid;place-items:center;line-height:0}
    h2{margin:0;color:var(--text-1);font:600 14px/1.15 Inter,ui-sans-serif,system-ui,sans-serif;letter-spacing:-.01em}
    p{margin:0}
    .flipradar-subtitle{color:var(--text-3);font-size:10.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
    .flipradar-system-pill{display:inline-flex;align-items:center;gap:6px;border-radius:20px;padding:4px 8px;font-size:10.5px;font-weight:500;white-space:nowrap}
    .flipradar-system-dot{width:6px;height:6px;border-radius:50%;background:currentColor}
    .flipradar-system-pill.idle{color:var(--text-3);background:transparent}
    .flipradar-system-pill.live{color:var(--good-lt);background:var(--good-bg)}
    .flipradar-system-pill.degraded{color:var(--bad-lt);background:var(--bad-bg)}
    .flipradar-icon-button,.flipradar-scan-button,.flipradar-tab,.flipradar-diagnostic-toggle,.flipradar-history-item{font:inherit;cursor:pointer}
    .flipradar-icon-button{display:grid;place-items:center;flex:0 0 auto;width:24px;height:24px;border-radius:7px;border:1px solid var(--border-strong);background:var(--ink-800);color:var(--text-1)}
    .flipradar-icon-button:hover,.flipradar-icon-button:focus-visible{background:var(--ink-750);outline:2px solid rgba(110,139,247,.6);outline-offset:2px}
    .flipradar-tabs{display:flex;gap:22px;border-bottom:1px solid var(--border);padding:0 19px}
    .flipradar-tab{position:relative;border:0;background:transparent;color:var(--text-3);padding:0 0 12px;font-size:12.5px;font-weight:500}
    .flipradar-tab[aria-selected="true"]{color:var(--text-1)}
    .flipradar-tab[aria-selected="true"]::after{content:"";position:absolute;left:0;right:0;bottom:-1px;height:2px;border-radius:2px;background:linear-gradient(90deg,var(--indigo),var(--violet))}
    .flipradar-tab:hover{color:var(--text-2)}
    .flipradar-tab:focus-visible,.flipradar-history-item:focus-visible,.flipradar-diagnostic-toggle:focus-visible{outline:2px solid rgba(110,139,247,.65);outline-offset:2px}
    .flipradar-body{display:grid;padding:20px 19px 4px;overflow-y:auto;overflow-x:hidden;min-height:0;flex:1}
    .flipradar-panel.is-minimized .flipradar-body,.flipradar-panel.is-minimized .flipradar-tabs,.flipradar-panel.is-minimized .flipradar-input-card{display:none}
    .flipradar-page{display:flex;flex-direction:column;min-width:0;min-height:0}
    .flipradar-page.history-page{margin:-20px -19px -4px}
    .flipradar-result-shell{display:block;overflow:visible;min-width:0}
    .flipradar-dashboard{display:block;min-width:0}
    .flipradar-match-block{display:flex;gap:13px;align-items:center;min-width:0}
    .flipradar-match-block.is-idle{visibility:hidden}
    .flipradar-gauge{position:relative;width:54px;height:54px;border-radius:50%;padding:3.5px;background:conic-gradient(from 0deg,var(--bad) 0deg 108deg,var(--warn) 108deg 216deg,var(--good) 216deg 360deg)}
    .flipradar-gauge-inner{display:grid;place-items:center;width:100%;height:100%;border-radius:50%;overflow:hidden;background:var(--ink-850);color:var(--text-2)}
    .flipradar-gauge-inner img{width:100%;height:100%;display:block;object-fit:contain;object-position:center;background:var(--ink-900)}
    .flipradar-gauge-pointer{position:absolute;inset:0;border-radius:50%;transition:transform .35s ease}
    .flipradar-gauge-pointer::after{content:"";position:absolute;left:50%;top:1px;width:6px;height:6px;margin-left:-3px;border-radius:50%;background:var(--text-1);box-shadow:0 0 0 2px var(--ink-900)}
    .flipradar-match-copy{min-width:0;display:grid;gap:6px}
    .flipradar-product-name{margin:0;color:var(--text-1);font-size:12.5px;font-weight:500;letter-spacing:-.005em;line-height:1.4;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
    .flipradar-category-chip{width:max-content;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;border-radius:20px;padding:2.5px 8px;margin-top:5px;color:var(--teal-text);background:var(--teal-bg);font-size:10px;font-weight:500}
    .flipradar-active-hero{position:relative;text-align:center;padding:24px 6px 4px;overflow:hidden}
    .flipradar-hero-glow{position:absolute;top:6px;left:50%;width:190px;height:96px;border-radius:50%;background:var(--violet-glow);filter:blur(40px);transform:translateX(-50%);pointer-events:none}
    .flipradar-hero-eyebrow{position:relative;color:var(--text-3);font-size:10.5px;font-weight:500;letter-spacing:.09em;text-transform:uppercase}
    .flipradar-hero-number{position:relative;margin-top:6px;color:var(--text-1);font-size:42px;font-weight:700;line-height:1;letter-spacing:-.03em;font-variant-numeric:tabular-nums}
    .flipradar-currency{font-size:23px;font-weight:600;vertical-align:7px;margin-right:1px;opacity:.8}
    .flipradar-hero-subtext{position:relative;margin-top:8px;color:var(--text-2);font-size:12px;font-variant-numeric:tabular-nums}
    .flipradar-confidence-banner{position:relative;display:flex;gap:8px;align-items:flex-start;margin:14px 0 0;border-radius:9px;padding:9px 12px;text-align:left;font-size:11.5px;line-height:1.5}
    .flipradar-confidence-banner.bad{color:var(--bad-lt);background:var(--bad-bg)}
    .flipradar-confidence-banner.warn{color:var(--warn-lt);background:var(--warn-bg)}
    .flipradar-warning-glyph{display:grid;place-items:center;flex:0 0 auto;width:16px;height:16px;border-radius:50%;border:1px solid currentColor;font-weight:700;font-size:10px}
    .flipradar-meters{margin-top:20px;display:flex;flex-direction:column;gap:12px}
    .flipradar-meter-row{display:grid;grid-template-columns:76px minmax(0,1fr) 58px;gap:11px;align-items:center}
    .flipradar-meter-label{color:var(--text-2);font-size:11.5px}
    .flipradar-meter-value{font-size:11.5px;font-weight:500;text-align:right}
    .flipradar-meter-value.good{color:var(--good-lt)}.flipradar-meter-value.warn{color:var(--warn-lt)}.flipradar-meter-value.bad{color:var(--bad-lt)}.flipradar-meter-value.idle{color:var(--text-3)}
    .flipradar-meter-track{height:6px;border-radius:4px;background:var(--ink-800);overflow:hidden}
    .flipradar-meter-fill{display:block;height:100%;border-radius:4px;transition:width .35s ease,background .2s}
    .flipradar-meter-fill.good{background:linear-gradient(90deg,var(--good-lt),var(--good))}
    .flipradar-meter-fill.warn{background:linear-gradient(90deg,var(--warn-lt),var(--warn))}
    .flipradar-meter-fill.bad{background:linear-gradient(90deg,var(--bad-lt),var(--bad))}
    .flipradar-meter-fill.idle{background:linear-gradient(90deg,var(--text-3),var(--text-2))}
    .flipradar-stats{margin-top:20px;display:grid;gap:9px;border-top:1px solid var(--border);padding-top:15px}
    .flipradar-stat-row{display:flex;justify-content:space-between;gap:12px;color:var(--text-3);font-size:12px}
    .flipradar-stat-row strong{color:var(--text-2);font-weight:500;text-align:right;font-variant-numeric:tabular-nums}
    .flipradar-diagnostics{margin-top:15px;border-top:1px solid var(--border)}
    .flipradar-diagnostic-toggle{display:flex;width:100%;align-items:center;justify-content:space-between;border:0;background:transparent;color:var(--text-2);padding:14px 0;font-size:12px;font-weight:500}
    .flipradar-diagnostic-toggle .flipradar-svg{transition:transform .18s ease}
    .flipradar-diagnostics.open .flipradar-diagnostic-toggle .flipradar-svg{transform:rotate(180deg)}
    .flipradar-diagnostic-body{max-height:0;overflow:hidden;transition:max-height .22s ease}
    .flipradar-diagnostics.open .flipradar-diagnostic-body{max-height:200px}
    .flipradar-diagnostic-body p{padding-bottom:15px;color:var(--text-3);font-size:11.5px;line-height:1.85;text-align:left;overflow-wrap:anywhere}
    .flipradar-diagnostic-body b{color:var(--text-2);font-weight:500}
    .flipradar-input-card{display:block;padding:0 19px 14px;border-bottom:1px solid var(--border)}
    .flipradar-help{display:none}
    .flipradar-scan-button{display:inline-flex;align-items:center;justify-content:center;gap:7px;width:100%;border:0;border-radius:10px;padding:12px 0;color:#fff;background:linear-gradient(135deg,var(--indigo),var(--violet));box-shadow:0 10px 22px -8px rgba(139,110,247,.55),0 1px 0 rgba(255,255,255,.25) inset;font-size:12.5px;font-weight:600}
    .flipradar-scan-button.has-result{color:var(--text-1);background:var(--ink-800);border:1px solid var(--border-strong);box-shadow:none;font-weight:500}
    .flipradar-scan-button.has-result:hover{background:var(--ink-750)}
    .flipradar-scan-button:hover,.flipradar-scan-button:focus-visible{filter:brightness(1.06);outline:2px solid rgba(110,139,247,.55);outline-offset:2px}
    .flipradar-scan-button:disabled{opacity:.64;cursor:wait;filter:saturate(.8)}
    .flipradar-status{margin:0;color:var(--text-2);font-size:11.5px;font-weight:500}
    .flipradar-footer{border-top:1px solid var(--border);color:var(--text-3);font-size:10.5px;text-align:center;padding:13px 19px 18px}
    .flipradar-history-list{display:flex;flex-direction:column;gap:8px;padding:15px 19px 19px;max-height:calc((54px * 6) + (8px * 5) + 34px);overflow-y:auto;overflow-x:hidden;overscroll-behavior:contain}
    .flipradar-history-empty{display:grid;gap:4px;border:1px dashed var(--border-strong);border-radius:10px;padding:12px;color:var(--text-3);text-align:center}
    .flipradar-history-item{display:grid;grid-template-columns:32px minmax(0,1fr) auto;gap:11px;align-items:center;width:100%;border:1px solid var(--border);border-radius:11px;background:var(--ink-850);color:var(--text-1);padding:10px 11px;text-align:left}
    .flipradar-history-thumb{display:grid;place-items:center;width:32px;height:32px;border-radius:9px;overflow:hidden}
    .flipradar-history-thumb img{width:100%;height:100%;object-fit:cover;display:block}
    .flipradar-history-thumb.good{color:var(--good-lt);background:var(--good-bg)}.flipradar-history-thumb.warn{color:var(--warn-lt);background:var(--warn-bg)}.flipradar-history-thumb.bad{color:var(--bad-lt);background:var(--bad-bg)}.flipradar-history-thumb.idle{color:var(--text-2);background:var(--ink-800)}
    .flipradar-history-copy{display:grid;min-width:0;gap:1px}
    .flipradar-history-name{color:var(--text-1);font-size:11.5px;font-weight:500;line-height:1.18;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
    .flipradar-history-time{color:var(--text-3);font-size:10px;margin-top:2px}
    .flipradar-history-price-group{display:grid;justify-items:end;gap:2px;min-width:70px}
    .flipradar-history-price{color:var(--text-2);font-size:11.5px;font-variant-numeric:tabular-nums;white-space:nowrap}
    .flipradar-history-badge{border-radius:20px;padding:2px 7px;font-size:9.5px;font-weight:500;white-space:nowrap;margin-top:4px}
    .flipradar-history-badge.good{color:var(--good-lt);background:var(--good-bg)}.flipradar-history-badge.warn{color:var(--warn-lt);background:var(--warn-bg)}.flipradar-history-badge.bad{color:var(--bad-lt);background:var(--bad-bg)}.flipradar-history-badge.idle{color:var(--text-3);background:var(--ink-800)}
    .flipradar-visual-confirm{display:grid;justify-items:center;text-align:center;gap:10px}
    .flipradar-product-preview{display:grid;place-items:center;width:136px;height:136px;border:1.5px solid var(--border-strong);border-radius:18px;background:var(--ink-850);color:var(--text-2);overflow:hidden;padding:0}
    .flipradar-product-preview.good{border-color:rgba(141,230,176,.72);box-shadow:0 0 0 4px rgba(69,189,127,.08)}
    .flipradar-product-preview.warn{border-color:rgba(255,207,125,.74);box-shadow:0 0 0 4px rgba(224,162,63,.08)}
    .flipradar-product-preview.bad{border-color:rgba(255,157,143,.74);box-shadow:0 0 0 4px rgba(234,111,106,.08)}
    .flipradar-product-preview.idle{border-color:var(--border);box-shadow:none}
    button.flipradar-product-preview{cursor:pointer}
    button.flipradar-product-preview:hover,button.flipradar-product-preview:focus-visible{outline:2px solid rgba(110,139,247,.65);outline-offset:3px}
    .flipradar-product-preview img{width:100%;height:100%;display:block;object-fit:contain;object-position:center;background:var(--ink-900)}
    .flipradar-product-preview.placeholder{opacity:.55}
    .flipradar-match-meta{display:grid;gap:6px;justify-items:center;max-width:100%}
    .flipradar-chip-row{display:flex;justify-content:center;gap:7px;max-width:100%;flex-wrap:wrap}
    .flipradar-match-chip{border-radius:20px;padding:2.5px 8px;font-size:10px;font-weight:500}
    .flipradar-match-chip.good{color:var(--good-lt);background:var(--good-bg)}.flipradar-match-chip.warn{color:var(--warn-lt);background:var(--warn-bg)}.flipradar-match-chip.bad{color:var(--bad-lt);background:var(--bad-bg)}.flipradar-match-chip.idle{color:var(--text-3);background:var(--ink-800)}
    .flipradar-visual-helper{color:var(--text-3);font-size:11.5px}
    .flipradar-identity-card{margin-top:14px;border:1px solid var(--border);border-radius:13px;background:rgba(255,255,255,.022);padding:11px 12px;display:grid;gap:8px;min-width:0}
    .flipradar-identity-header{display:flex;align-items:center;justify-content:space-between;gap:10px;min-width:0}
    .flipradar-identity-eyebrow{color:var(--text-3);font-size:10px;font-weight:600;letter-spacing:.08em;text-transform:uppercase}
    .flipradar-identity-version{color:var(--text-3);font-size:9.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:118px}
    .flipradar-identity-title{margin:0;color:var(--text-1);font-size:12.5px;font-weight:600;line-height:1.3;overflow-wrap:anywhere}
    .flipradar-identity-action{justify-self:start;border:1px solid var(--border-strong);border-radius:9px;background:var(--ink-800);color:var(--text-2);font:inherit;font-size:10.5px;font-weight:600;padding:6px 8px;cursor:pointer}
    .flipradar-identity-action:hover,.flipradar-identity-action:focus-visible{background:var(--ink-750);color:var(--text-1);outline:2px solid rgba(110,139,247,.55);outline-offset:2px}
    .flipradar-identity-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}
    .flipradar-identity-field{display:grid;gap:2px;border-radius:9px;background:var(--ink-850);padding:7px 8px;min-width:0}
    .flipradar-identity-field.uncertain{background:var(--warn-bg)}
    .flipradar-identity-label{color:var(--text-3);font-size:9.5px}
    .flipradar-identity-field strong{color:var(--text-2);font-size:11px;font-weight:600;line-height:1.25;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
    .flipradar-identity-field.uncertain strong{color:var(--warn-lt)}
    .flipradar-identity-uncertain,.flipradar-identity-query{color:var(--text-3);font-size:10.5px;line-height:1.45;overflow-wrap:anywhere}
    .flipradar-identity-query{border-top:1px solid var(--border);padding-top:7px}
    .flipradar-price-area{position:relative;margin-top:20px;border:1px solid var(--border);border-radius:15px;background:rgba(255,255,255,.025);overflow:hidden}
    .flipradar-price-area.single{display:block}
    .flipradar-price-area.split{display:grid;grid-template-columns:1fr 1fr}
    .flipradar-price-cell{position:relative;text-align:center;padding:18px 10px 16px;min-width:0;overflow:hidden}
    .flipradar-price-area.split .flipradar-price-cell + .flipradar-price-cell{border-left:1px solid var(--border)}
    .flipradar-price-cell.sold{background:linear-gradient(180deg,rgba(69,189,127,.10),rgba(69,189,127,.025))}
    .flipradar-price-cell.sold .flipradar-hero-eyebrow{color:var(--good-lt)}
    .flipradar-price-cell.sold .flipradar-hero-number{font-size:32px}
    .flipradar-price-area.split .flipradar-hero-number{font-size:32px}
    .flipradar-price-area.split .flipradar-currency{font-size:18px;vertical-align:5px}
    .flipradar-active-gallery-card{margin-top:14px;border:1px solid var(--border);border-radius:13px;background:rgba(255,255,255,.022);padding:11px 0 11px;display:grid;gap:9px;min-width:0}
    .flipradar-active-gallery-header{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:0 12px;min-width:0}
    .flipradar-active-gallery-selected{color:var(--teal-text);font-size:10.5px;font-weight:600;white-space:nowrap}
    .flipradar-active-gallery-strip{display:flex;gap:8px;overflow-x:auto;overflow-y:hidden;overscroll-behavior-x:contain;padding:0 12px 2px;scroll-snap-type:x proximity}
    .flipradar-active-gallery-item{flex:0 0 82px;display:grid;gap:5px;border:1px solid var(--border);border-radius:11px;background:var(--ink-850);color:var(--text-2);padding:6px;cursor:pointer;scroll-snap-align:start;text-align:left}
    .flipradar-active-gallery-item.selected{border-color:rgba(95,224,196,.74);box-shadow:0 0 0 3px rgba(47,191,160,.10)}
    .flipradar-active-gallery-item:hover,.flipradar-active-gallery-item:focus-visible{background:var(--ink-750);outline:2px solid rgba(110,139,247,.55);outline-offset:2px}
    .flipradar-active-gallery-item img{width:100%;height:62px;display:block;object-fit:contain;object-position:center;border-radius:8px;background:var(--ink-900)}
    .flipradar-active-gallery-meta{display:grid;gap:1px;min-width:0}
    .flipradar-active-gallery-meta strong{color:var(--text-1);font-size:11px;font-weight:700;font-variant-numeric:tabular-nums;white-space:nowrap}
    .flipradar-active-gallery-meta span{color:var(--text-3);font-size:9.5px;white-space:nowrap}
    .flipradar-active-gallery-title{padding:0 12px;color:var(--text-3);font-size:10.5px;line-height:1.4;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
    .flipradar-notices{display:grid;gap:8px;margin-top:14px}
    .flipradar-notice{display:flex;align-items:flex-start;gap:8px;border-radius:9px;padding:9px 12px;font-size:11.5px;line-height:1.5}
    .flipradar-notice.good{color:var(--good-lt);background:var(--good-bg)}
    .flipradar-notice.warn{color:var(--warn-lt);background:var(--warn-bg)}
    .flipradar-notice.bad{color:var(--bad-lt);background:var(--bad-bg)}
    .flipradar-notice-icon{flex:0 0 auto;line-height:1.5}
    .flipradar-inline-action{border:0;background:transparent;color:currentColor;font:inherit;font-weight:600;text-decoration:underline;text-underline-offset:2px;cursor:pointer;padding:0}
    .flipradar-footer{display:grid;gap:7px}
    .flipradar-copy-diagnostics{justify-self:center;border:0;background:transparent;color:var(--text-3);font:inherit;font-size:10.5px;text-decoration:underline;text-underline-offset:2px;cursor:pointer;padding:0}
    .flipradar-copy-diagnostics:hover,.flipradar-copy-diagnostics:focus-visible{color:var(--text-2);outline:0}
    .flipradar-lightbox{position:fixed;inset:0;z-index:2147483647;display:grid;place-items:center;background:rgba(0,0,0,.72);padding:24px}
    .flipradar-lightbox-dialog{position:relative;width:min(520px,calc(100vw - 48px));border:1px solid var(--border-strong);border-radius:18px;background:var(--ink-900);padding:18px;box-shadow:0 30px 90px rgba(0,0,0,.65)}
    .flipradar-lightbox-dialog img{width:100%;max-height:62vh;object-fit:contain;border-radius:12px;background:var(--ink-850);display:block}
    .flipradar-lightbox-dialog p{margin-top:12px;color:var(--text-2);font-size:12px;line-height:1.5;text-align:center}
    .flipradar-lightbox-close{position:absolute;right:10px;top:10px;width:28px;height:28px;border-radius:9px;border:1px solid var(--border-strong);background:var(--ink-800);color:var(--text-1);font-size:18px;line-height:1;cursor:pointer}
    [hidden]{display:none!important}
    pre{margin:0;white-space:pre-wrap;overflow-wrap:anywhere;color:var(--text-2);font:12px/1.55 ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,"Liberation Mono",monospace}
    @media (prefers-reduced-motion:reduce){.flipradar-gauge-pointer,.flipradar-meter-fill,.flipradar-diagnostic-body,.flipradar-diagnostic-toggle .flipradar-svg{transition:none}}
  `;
  panel.className = "flipradar-panel";
  panel.setAttribute("aria-label", "FlipRadar floating decision dashboard");
  panel.dataset.state = "expanded";
  header.className = "flipradar-header";
  titleGroup.className = "flipradar-title-group";
  brandRow.className = "flipradar-brand-row";
  logo.className = "flipradar-logo";
  logo.replaceChildren(logoGlyph());
  logo.setAttribute("aria-hidden", "true");
  title.textContent = "FlipRadar";
  subtitle.className = "flipradar-subtitle";
  subtitle.textContent = "Live pricing radar";
  setSystemStatus("idle");
  minimizeButton.type = "button";
  minimizeButton.className = "flipradar-icon-button";
  tabs.className = "flipradar-tabs";
  tabs.setAttribute("role", "tablist");
  scanTab.type = "button";
  scanTab.className = "flipradar-tab";
  scanTab.textContent = "Scan";
  scanTab.setAttribute("role", "tab");
  historyTab.type = "button";
  historyTab.className = "flipradar-tab";
  historyTab.textContent = "History";
  historyTab.setAttribute("role", "tab");
  scanButton.type = "button";
  scanButton.className = "flipradar-scan-button";
  setScanButtonLabel("Capture frame");
  body.className = "flipradar-body";
  scanPage.className = "flipradar-page";
  historyPage.className = "flipradar-page history-page";
  inputCard.className = "flipradar-input-card";
  resultShell.className = "flipradar-result-shell";
  historyList.className = "flipradar-history-list";
  scanFooter.className = "flipradar-footer";
  scanFooter.textContent = "Decision support only. FlipRadar never bids or places orders.";
  scanHelp.className = "flipradar-help";
  scanHelp.textContent = "Capture current livestream frame. Decision support only — FlipRadar never bids or orders.";
  status.className = "flipradar-status";
  status.setAttribute("role", "status");
  status.setAttribute("aria-live", "polite");
  status.textContent = "Manual scan ready";
  result.setAttribute("aria-live", "polite");
  result.setAttribute("aria-label", "FlipRadar scan result");
  renderIdleDashboard();
  scanButton.classList.remove("has-result");
  updateMinimizedState();
  switchTab("scan");

  scanTab.addEventListener("click", () => switchTab("scan"));
  historyTab.addEventListener("click", () => switchTab("history"));

  minimizeButton.addEventListener("click", () => {
    isMinimized = !isMinimized;
    updateMinimizedState();
    keepPanelInViewport();
  });

  header.addEventListener("pointerdown", (event) => {
    const target = event.target as Element | null;
    if (target?.closest("button,input,label")) {
      return;
    }
    const rect = panel.getBoundingClientRect();
    dragState = {
      pointerId: event.pointerId,
      offsetX: event.clientX - rect.left,
      offsetY: event.clientY - rect.top,
    };
    header.setPointerCapture?.(event.pointerId);
  });

  header.addEventListener("pointermove", (event) => {
    if (!dragState || event.pointerId !== dragState.pointerId) {
      return;
    }
    const rect = panel.getBoundingClientRect();
    applyPanelPosition(
      panel,
      clampPanelPosition(
        {
          left: event.clientX - dragState.offsetX,
          top: event.clientY - dragState.offsetY,
        },
        { width: rect.width, height: rect.height },
        { width: window.innerWidth, height: window.innerHeight },
      ),
    );
  });

  const stopDrag = (event: PointerEvent): void => {
    if (!dragState || event.pointerId !== dragState.pointerId) {
      return;
    }
    header.releasePointerCapture?.(event.pointerId);
    dragState = undefined;
    keepPanelInViewport();
  };

  header.addEventListener("pointerup", stopDrag);
  header.addEventListener("pointercancel", stopDrag);
  window.addEventListener("resize", keepPanelInViewport);

  scanButton.addEventListener("click", async (event) => {
    const generation = requestGate.begin();
    const e2eStartedAt = e2eMode ? performance.now() : 0;
    if (e2eMode) {
      delete host.dataset.e2eElapsedMs;
      host.dataset.e2eState = "scanning";
    }
    scanButton.disabled = true;
    status.textContent = "Scanning…";
    setSystemStatus("live");
    setScanButtonLabel("Scanning...");
    renderDashboard(createProgressDashboardViewModel({
      scan_id: "pending",
      execution_mode: __FLIPRADAR_EXECUTION_MODE__,
      state: "captured",
      sequence: 0,
      candidates: [],
      evidence: [],
      valuation: null,
      error: null,
      warnings: [],
      timings: [],
      recognition_mode: "live",
      recognition_adapter: "pending",
      updated_at: new Date().toISOString(),
    }));
    status.dataset.state = "busy";
    try {
      if (progressive) {
        const progress = await runTrustedProgressiveManualScan(event, {
          asyncTransport: progressive.asyncTransport,
          progressTransport: progressive.progressTransport,
          onFrameCaptured: rememberFramePreview,
          onUpdate: (update) => {
            if (!requestGate.isCurrent(generation)) {
              return;
            }
            if (update.accepted) {
              status.dataset.state = "busy";
              status.textContent = "Manual scan accepted";
              setSystemStatus("live");
            }
            if (update.progress) {
              status.dataset.state = "busy";
              status.textContent = `Manual scan ${update.progress.state}`;
              setSystemStatus(update.progress.state === "degraded" ? "degraded" : "live");
              renderDashboard(createProgressDashboardViewModel(update.progress));
            }
          },
        });
        if (!requestGate.isCurrent(generation)) {
          return;
        }
        status.dataset.state = "ready";
        const progressSucceeded =
          progress.state === "completed" || progress.state === "verified";
        status.textContent =
          progressSucceeded
            ? "Manual scan complete"
            : "Manual scan degraded";
        setSystemStatus(progressSucceeded ? "live" : "degraded");
        const dashboard = createProgressDashboardViewModel(progress);
        renderDashboard(dashboard);
        scanButton.classList.add("has-result");
        rememberDashboard(dashboard);
        if (e2eMode) {
          host.dataset.e2eState = progressSucceeded ? "complete" : "degraded";
        }
        return;
      }
      const scan = await runTrustedManualScan(event, {
        transport,
        onFrameCaptured: rememberFramePreview,
      });
      if (!requestGate.isCurrent(generation)) {
        return;
      }
      status.dataset.state = "ready";
      status.textContent =
        scan.status === "complete" ? "Manual scan complete" : "Manual scan degraded";
      setSystemStatus(scan.status === "complete" ? "live" : "degraded");
      const dashboard = createScanDashboardViewModel(scan);
      renderDashboard(dashboard);
      scanButton.classList.add("has-result");
      rememberDashboard(dashboard);
      if (e2eMode) {
        host.dataset.e2eState = scan.status;
      }
    } catch (error) {
      if (!requestGate.isCurrent(generation)) {
        return;
      }
      status.dataset.state = "error";
      status.textContent = "Scan failed";
      setSystemStatus("degraded");
      renderResult(error instanceof Error ? error.message : "Unexpected scan error.");
      if (e2eMode) {
        host.dataset.e2eState = "failed";
      }
    } finally {
      if (requestGate.isCurrent(generation)) {
        scanButton.disabled = false;
        setScanButtonLabel(scanButton.classList.contains("has-result") ? "Recapture frame" : "Capture frame");
        keepPanelInViewport();
        if (e2eMode) {
          host.dataset.e2eElapsedMs = (
            performance.now() - e2eStartedAt
          ).toFixed(1);
        }
      }
    }
  });

  brandRow.append(logo, title);
  titleGroup.append(brandRow, subtitle);
  header.append(titleGroup, connection, minimizeButton);
  tabs.append(scanTab, historyTab);
  inputCard.append(scanHelp, scanButton);
  resultShell.append(result);
  scanPage.append(resultShell, scanFooter, status);
  historyPage.append(historyList);
  body.append(scanPage, historyPage);
  panel.append(header, inputCard, tabs, body);
  shadow.append(style, panel);
  (documentRef.body ?? documentRef.documentElement).append(host);
  keepPanelInViewport();
  if (typeof ResizeObserver !== "undefined") {
    new ResizeObserver(() => keepPanelInViewport()).observe(panel);
  }
}
