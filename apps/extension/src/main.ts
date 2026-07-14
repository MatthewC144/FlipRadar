import type {
  Money,
  ScanAccepted,
  ScanProgressResult,
  ScanRequest,
  ScanResult,
} from "@flipradar/contracts";

export const AGENT_SCAN_URL = "http://127.0.0.1:8765/api/v1/scans";
export const AGENT_ASYNC_SCAN_URL = `${AGENT_SCAN_URL}/async`;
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
export type ProgressWait = (milliseconds: number) => Promise<void>;

export interface ProgressiveScanUpdate {
  accepted?: ScanAccepted;
  progress?: ScanProgressResult;
}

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

export interface ScanDashboardViewModel {
  scanId: string;
  status: DashboardStatus;
  statusLabel: string;
  executionMode: ScanResult["execution_mode"];
  recognitionMode: string;
  topCandidate?: CandidateViewModel;
  candidates: CandidateViewModel[];
  sold: SummaryViewModel;
  active: ActiveListingSummaryViewModel;
  warnings: string[];
  assumptions?: AssumptionsViewModel;
  provenance: string;
  disclaimer: string;
}

export interface ScanHistoryItemViewModel {
  scanId: string;
  timeLabel: string;
  productName: string;
  confidenceLabel: string;
  evidenceLabel: string;
  maxBidLabel: string;
  status: DashboardStatus;
  dashboard: ScanDashboardViewModel;
}

function confidenceLabel(confidence: number): ConfidenceLabel {
  if (confidence >= 0.8) {
    return "High Confidence";
  }
  if (confidence >= 0.6) {
    return "Medium Confidence";
  }
  return "Low Confidence";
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
    sold,
    active,
    warnings: scan.warnings ?? [],
    assumptions: createAssumptionsViewModel(scan),
    provenance: evidenceProvenance(scan),
    disclaimer: "Decision support only. Never auto-bids or places orders.",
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
    sold: pendingSoldSummary(progress),
    active,
    warnings: progress.warnings ?? [],
    provenance:
      active.status === "available"
        ? "Fast estimate uses active asking prices; sold verification runs in the background."
        : "Progressive scan in progress.",
    disclaimer: "Decision support only. Never auto-bids or places orders.",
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
    confidenceLabel: dashboard.topCandidate
      ? percent(dashboard.topCandidate.confidence)
      : "No candidate",
    evidenceLabel,
    maxBidLabel: historyMaxBidLabel(dashboard),
    status: dashboard.status,
    dashboard,
  };
}

function historyMaxBidLabel(dashboard: ScanDashboardViewModel): string {
  const soldMaxBid = dashboard.sold.lines
    .find((line) => line.startsWith("Final max bid:"))
    ?.replace("Final max bid: ", "");
  if (dashboard.sold.status === "available" && soldMaxBid) {
    return soldMaxBid;
  }
  return (
    dashboard.active.approximateMaxBidLabel ??
    soldMaxBid ??
    "Max bid unavailable"
  );
}

function progressToScanResult(progress: ScanProgressResult): ScanResult {
  return {
    scan_id: progress.scan_id,
    execution_mode: progress.execution_mode,
    status: progress.state === "degraded" ? "degraded" : "complete",
    candidates: progress.candidates,
    evidence: progress.evidence,
    valuation: progress.valuation,
    error: progress.error,
    warnings: progress.warnings,
    timings: progress.timings,
    diagnostics: progress.diagnostics,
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
  } = {},
): Promise<ScanResult> {
  if (!event.isTrusted) {
    throw new Error("Scan requires a trusted user click.");
  }

  const videos =
    options.videos ?? document.querySelectorAll<HTMLVideoElement>("video");
  const video = selectSingleActiveVideo(videos, options.visible);
  let frame: Blob | null = await captureVideoFrame(
    video,
    options.createCanvas,
  );

  try {
    if (options.transport) {
      return await options.transport(
        frame,
        createManualScanRequest(
          options.scanId ?? crypto.randomUUID(),
          options.capturedAt,
          options.contemplatedBid,
        ),
      );
    }
    return await postManualScan(frame, options);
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
  } = {},
): Promise<ScanProgressResult> {
  if (!event.isTrusted) {
    throw new Error("Scan requires a trusted user click.");
  }

  const videos =
    options.videos ?? document.querySelectorAll<HTMLVideoElement>("video");
  const video = selectSingleActiveVideo(videos, options.visible);
  let frame: Blob | null = await captureVideoFrame(
    video,
    options.createCanvas,
  );

  try {
    const metadata = createManualScanRequest(
      options.scanId ?? crypto.randomUUID(),
      options.capturedAt,
      options.contemplatedBid,
    );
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
  const status = documentRef.createElement("p");
  const result = documentRef.createElement("pre");
  const requestGate = new LatestRequestGate();
  const e2eMode =
    documentRef.documentElement.dataset.flipradarE2e === "true";
  let activeTab: "scan" | "history" = "scan";
  let isMinimized = false;
  let currentDashboard: ScanDashboardViewModel | undefined;
  const scanHistory: ScanHistoryItemViewModel[] = [];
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
    minimizeButton.textContent = isMinimized ? "+" : "–";
    minimizeButton.setAttribute(
      "aria-label",
      isMinimized ? "Expand FlipRadar panel" : "Minimize FlipRadar panel",
    );
    minimizeButton.setAttribute("aria-expanded", String(!isMinimized));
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

    const root = createElement("div", "flipradar-dashboard");
    const hero = createElement("section", "flipradar-card flipradar-hero");
    const topCandidate = dashboard.topCandidate;
    const heroImage = createElement("div", "flipradar-hero-image", "▧");
    if (topCandidate?.thumbnailUrl) {
      const thumbnail = document.createElement("img");
      thumbnail.src = topCandidate.thumbnailUrl;
      thumbnail.alt = topCandidate.name;
      thumbnail.loading = "lazy";
      thumbnail.referrerPolicy = "no-referrer";
      heroImage.replaceChildren(thumbnail);
      heroImage.classList.add("flipradar-hero-image--photo");
    }
    const heroBody = createElement("div", "flipradar-hero-body");
    heroBody.append(
      createElement("p", "flipradar-eyebrow", topCandidate ? "Top Match" : "Product Match"),
      createElement(
        "h3",
        "flipradar-product-name",
        topCandidate?.name ?? "No confident product match",
      ),
      createElement(
        "p",
        "flipradar-muted",
        topCandidate
          ? `Candidate #${topCandidate.rank} · ${dashboard.recognitionMode} recognition`
          : `${dashboard.recognitionMode} recognition`,
      ),
    );
    const confidence = createElement("div", "flipradar-confidence");
    confidence.append(
      createElement("strong", undefined, topCandidate ? percent(topCandidate.confidence) : "—"),
      renderBadge(topCandidate?.confidenceLabel ?? "No Candidate", topCandidate ? (topCandidate.confidence < 0.6 ? "warning" : "available") : "unavailable"),
    );
    hero.append(heroImage, heroBody, confidence);

    const pricing = createElement("div", "flipradar-pricing-grid");
    pricing.append(
      renderSummaryCard("Active Listings", dashboard.active, "active"),
      renderSummaryCard("Sold Verification", dashboard.sold, "sold"),
    );

    const details = createElement("section", "flipradar-card flipradar-details");
    details.append(createElement("h3", undefined, "Details"));
    const detailsGrid = createElement("div", "flipradar-details-grid");
    const soldDetails = createElement("div");
    soldDetails.append(createElement("h4", undefined, "Sold Listings Details"));
    const soldLines = createElement("ul", "flipradar-detail-list");
    appendLines(soldLines, [
      `Status: ${dashboard.sold.status}`,
      ...(dashboard.sold.reason ? [`Reason: ${dashboard.sold.reason}`] : []),
      ...dashboard.sold.lines,
    ]);
    soldDetails.append(soldLines);
    const activeDetails = createElement("div");
    activeDetails.append(createElement("h4", undefined, "Active Listings Details"));
    const activeLines = createElement("ul", "flipradar-detail-list");
    appendLines(activeLines, [
      `Status: ${dashboard.active.status}`,
      ...dashboard.active.lines,
    ]);
    activeDetails.append(activeLines);
    const riskDetails = createElement("div");
    riskDetails.append(createElement("h4", undefined, "Risk / Provenance"));
    const riskLines = createElement("ul", "flipradar-detail-list");
    appendLines(riskLines, [
      ...dashboard.warnings.map((warning) => `Warning: ${warning}`),
      `Evidence provenance: ${dashboard.provenance}`,
      ...(dashboard.assumptions
        ? [
            `Seller fee: ${dashboard.assumptions.sellerFee ?? "n/a"}`,
            `Outbound shipping: ${dashboard.assumptions.outboundShipping ?? "n/a"}`,
            `Inbound shipping: ${dashboard.assumptions.inboundShipping ?? "n/a"}`,
            `Purchase tax: ${dashboard.assumptions.purchaseTax ?? "n/a"}`,
            `Target profit: ${dashboard.assumptions.targetProfit ?? "n/a"}`,
            `Identity threshold: ${dashboard.assumptions.identityThreshold ?? "n/a"}`,
          ]
        : []),
    ]);
    riskDetails.append(riskLines);
    detailsGrid.append(activeDetails, soldDetails, riskDetails);
    details.append(detailsGrid);

    const footer = createElement("footer", "flipradar-bottom-status");
    footer.append(
      createElement(
        "span",
        undefined,
        `Status: ${dashboard.statusLabel} · ${dashboard.executionMode} · ${dashboard.recognitionMode} recognition`,
      ),
      createElement("span", undefined, dashboard.disclaimer),
    );

    root.append(hero, pricing, details, footer);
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
      const button = createElement("button", "flipradar-history-item");
      button.type = "button";
      button.append(
        createElement("span", "flipradar-history-time", item.timeLabel),
        createElement("strong", "flipradar-history-name", item.productName),
        createElement(
          "span",
          "flipradar-history-meta",
          `${item.confidenceLabel} · ${item.evidenceLabel}`,
        ),
        createElement("span", "flipradar-history-bid", item.maxBidLabel),
      );
      button.addEventListener("click", () => {
        switchTab("scan");
        renderDashboard(item.dashboard);
        status.textContent = `Viewing history item · ${item.status}`;
        connection.textContent = "History";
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
    scanHistory.splice(10);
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
    :host{all:initial;color-scheme:dark}
    *,*::before,*::after{box-sizing:border-box}
    .flipradar-panel{position:fixed;right:16px;top:12px;bottom:12px;z-index:2147483647;width:min(380px,calc(100vw - 24px));min-width:0;max-width:calc(100vw - 24px);height:calc(100vh - 24px);max-height:calc(100vh - 24px);display:flex;flex-direction:column;overflow:hidden;border:1px solid rgba(255,255,255,.14);border-radius:18px;background:linear-gradient(145deg,rgba(15,23,42,.94),rgba(2,6,23,.9));color:#f8fafc;font:13px/1.45 Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;box-shadow:0 24px 70px rgba(0,0,0,.48),inset 0 1px 0 rgba(255,255,255,.08);backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px)}
    .flipradar-panel.is-minimized{width:min(320px,calc(100vw - 24px));height:72px;min-height:72px;bottom:auto}
    .flipradar-header{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:13px 14px 11px;cursor:grab;touch-action:none;user-select:none;border-bottom:1px solid rgba(148,163,184,.16);background:linear-gradient(135deg,rgba(251,146,60,.18),rgba(15,23,42,0))}
    .flipradar-header:active{cursor:grabbing}
    .flipradar-title-group{min-width:0;display:grid;gap:2px}
    .flipradar-brand-row{display:flex;align-items:center;gap:8px;min-width:0}
    .flipradar-logo{display:grid;place-items:center;width:24px;height:24px;border-radius:9px;background:linear-gradient(135deg,#fb923c,#f97316);box-shadow:0 0 24px rgba(249,115,22,.38);font-size:13px}
    h2{margin:0;color:#fff;font:800 15px/1.15 Inter,ui-sans-serif,system-ui,sans-serif;letter-spacing:.01em}
    p{margin:0}
    .flipradar-subtitle{color:#94a3b8;font-size:11px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
    .flipradar-connection{align-self:start;margin-top:2px;border:1px solid rgba(34,197,94,.24);border-radius:999px;padding:3px 8px;color:#bbf7d0;background:rgba(22,163,74,.12);font-size:10px;font-weight:800;letter-spacing:.08em;text-transform:uppercase}
    .flipradar-icon-button,.flipradar-scan-button{border:0;font:inherit;font-weight:800;cursor:pointer}
    .flipradar-icon-button{display:grid;place-items:center;flex:0 0 auto;width:30px;height:30px;border-radius:10px;background:rgba(15,23,42,.72);color:#f8fafc;border:1px solid rgba(148,163,184,.24)}
    .flipradar-icon-button:hover,.flipradar-icon-button:focus-visible{background:rgba(30,41,59,.92);outline:2px solid rgba(251,146,60,.7);outline-offset:2px}
    .flipradar-tabs{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin:0 12px 4px;padding:4px;border:1px solid rgba(148,163,184,.14);border-radius:999px;background:rgba(2,6,23,.36)}
    .flipradar-tab{border:0;border-radius:999px;padding:7px 10px;background:transparent;color:#94a3b8;font:800 12px/1 ui-sans-serif,system-ui;cursor:pointer}
    .flipradar-tab[aria-selected="true"]{color:white;background:linear-gradient(135deg,#7c3aed,#2563eb);box-shadow:0 10px 24px rgba(37,99,235,.24)}
    .flipradar-tab:focus-visible,.flipradar-history-item:focus-visible{outline:2px solid rgba(129,140,248,.8);outline-offset:2px}
    .flipradar-body{display:grid;gap:10px;padding:12px;overflow-y:auto;overflow-x:hidden;min-height:0;flex:1}
    .flipradar-panel.is-minimized .flipradar-body{display:none}
    .flipradar-page{display:grid;gap:10px;min-width:0;min-height:0}
    .flipradar-input-card,.flipradar-result-shell{border:1px solid rgba(148,163,184,.14);border-radius:14px;background:rgba(15,23,42,.54);box-shadow:inset 0 1px 0 rgba(255,255,255,.04)}
    .flipradar-input-card{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:10px;align-items:center;padding:8px 9px}
    .flipradar-help{min-width:0;color:#94a3b8;font-size:11px;line-height:1.25;overflow-wrap:anywhere}
    .flipradar-scan-button{min-height:34px;border-radius:12px;padding:0 18px;color:white;background:linear-gradient(135deg,#fb923c,#f97316);box-shadow:0 12px 28px rgba(249,115,22,.28);white-space:nowrap}
    .flipradar-scan-button:hover,.flipradar-scan-button:focus-visible{filter:brightness(1.06);outline:2px solid rgba(251,146,60,.55);outline-offset:2px}
    .flipradar-scan-button:disabled{opacity:.64;cursor:wait;filter:saturate(.8)}
    .flipradar-status{margin:0;padding:0 2px;color:#e2e8f0;font-size:12px;font-weight:800}
    .flipradar-result-shell{display:grid;gap:8px;padding:10px;overflow-y:visible;overflow-x:hidden;min-width:0}
    .flipradar-result-shell:empty{display:none}
    .flipradar-dashboard{display:grid;gap:10px;min-width:0}
    .flipradar-card{min-width:0;border:1px solid rgba(148,163,184,.16);border-radius:16px;background:rgba(2,6,23,.42);padding:12px;box-shadow:inset 0 1px 0 rgba(255,255,255,.04)}
    .flipradar-hero{display:grid;grid-template-columns:52px minmax(0,1fr) auto;gap:12px;align-items:center;border-color:rgba(129,140,248,.34);min-width:0}
    .flipradar-hero-image{display:grid;place-items:center;width:52px;height:52px;border-radius:14px;background:linear-gradient(135deg,rgba(124,58,237,.34),rgba(37,99,235,.2));color:#c4b5fd;font-size:24px;overflow:hidden}
    .flipradar-hero-image img{width:100%;height:100%;object-fit:cover;display:block}
    .flipradar-hero-image--photo{background:rgba(15,23,42,.72);border:1px solid rgba(148,163,184,.28)}
    .flipradar-hero-body{min-width:0;display:grid;gap:3px}
    .flipradar-eyebrow{color:#a5b4fc;font-size:10px;font-weight:900;letter-spacing:.08em;text-transform:uppercase}
    .flipradar-product-name{margin:0;color:#fff;font-size:14px;line-height:1.25;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
    .flipradar-confidence{display:grid;gap:6px;justify-items:end;text-align:right}
    .flipradar-confidence strong{font-size:28px;line-height:1;color:#fde68a}
    .flipradar-badge{display:inline-flex;align-items:center;width:max-content;border-radius:999px;padding:4px 8px;font-size:10px;font-weight:900;letter-spacing:.04em}
    .flipradar-badge.available{color:#bbf7d0;background:rgba(22,163,74,.16);border:1px solid rgba(34,197,94,.22)}
    .flipradar-badge.unavailable{color:#fecdd3;background:rgba(225,29,72,.14);border:1px solid rgba(251,113,133,.22)}
    .flipradar-badge.pending{color:#bfdbfe;background:rgba(37,99,235,.14);border:1px solid rgba(96,165,250,.2)}
    .flipradar-badge.warning{color:#fde68a;background:rgba(245,158,11,.15);border:1px solid rgba(251,191,36,.24)}
    .flipradar-pricing-grid{display:grid;grid-template-columns:1fr;gap:10px;min-width:0}
    .flipradar-card-header{display:flex;align-items:center;justify-content:space-between;gap:8px;min-width:0;flex-wrap:wrap}
    .flipradar-card h3,.flipradar-card h4{margin:0;color:#e2e8f0}
    .flipradar-card h3{font-size:12px}
    .flipradar-card h4{font-size:11px}
    .flipradar-main-price{margin:10px 0 2px;color:#fff;font-size:clamp(20px,5vw,24px);font-weight:900;letter-spacing:-.03em;overflow-wrap:anywhere}
    .flipradar-price-card.active .flipradar-main-price{color:#bfdbfe}
    .flipradar-price-card.active{border-color:rgba(96,165,250,.28);background:linear-gradient(145deg,rgba(37,99,235,.18),rgba(2,6,23,.42))}
    .flipradar-price-card.sold{background:rgba(2,6,23,.32)}
    .flipradar-price-card.unavailable .flipradar-main-price{color:#94a3b8}
    .flipradar-price-card.warning .flipradar-main-price{color:#fde68a}
    .flipradar-max-bid{display:grid;gap:2px;margin:8px 0;color:#c4b5fd}
    .flipradar-max-bid span{font-size:10px;font-weight:900;text-transform:uppercase;letter-spacing:.08em;color:#a5b4fc}
    .flipradar-max-bid strong{font-size:20px;color:#ddd6fe}
    .flipradar-warning-note{margin:8px 0 0;border-radius:10px;padding:8px;color:#fde68a;background:rgba(245,158,11,.12);font-size:11px}
    .flipradar-muted{color:#94a3b8;font-size:11px}
    .flipradar-detail-list{margin:8px 0 0;padding-left:17px;color:#cbd5e1;font-size:11px;overflow-wrap:anywhere}
    .flipradar-details-grid{display:grid;grid-template-columns:1fr;gap:10px;min-width:0}
    .flipradar-bottom-status{display:grid;gap:4px;color:#94a3b8;font-size:10px;border-top:1px solid rgba(148,163,184,.12);padding-top:10px}
    .flipradar-history-list{--flipradar-history-item-height:38px;--flipradar-history-gap:4px;display:grid;gap:var(--flipradar-history-gap);max-height:calc((var(--flipradar-history-item-height) * 6) + (var(--flipradar-history-gap) * 5));overflow-y:auto;overflow-x:hidden;padding-right:2px;overscroll-behavior:contain}
    .flipradar-history-empty{display:grid;gap:4px;border:1px dashed rgba(148,163,184,.24);border-radius:10px;padding:9px;color:#94a3b8;text-align:center}
    .flipradar-history-item{display:grid;grid-template-columns:auto minmax(0,1fr) auto;grid-template-areas:"time name bid" "meta meta bid";align-items:center;column-gap:7px;row-gap:0;width:100%;text-align:left;border:1px solid rgba(148,163,184,.12);border-radius:9px;background:rgba(2,6,23,.38);color:#f8fafc;padding:3px 7px;cursor:pointer;min-height:var(--flipradar-history-item-height);height:var(--flipradar-history-item-height)}
    .flipradar-history-time{grid-area:time;color:#94a3b8;font-size:9px;line-height:1.1;white-space:nowrap}
    .flipradar-history-name{grid-area:name;color:#f8fafc;font-size:10px;line-height:1.15;font-weight:800;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0}
    .flipradar-history-meta{grid-area:meta;color:#94a3b8;font-size:9px;line-height:1.15;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0}
    .flipradar-history-bid{grid-area:bid;color:#c4b5fd;font-size:10px;line-height:1.1;font-weight:900;white-space:nowrap;max-width:74px;overflow:hidden;text-overflow:ellipsis;text-align:right}
    [hidden]{display:none!important}
    pre{margin:0;white-space:pre-wrap;overflow-wrap:anywhere;color:#dbeafe;font:12px/1.55 ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,"Liberation Mono",monospace}
    pre:empty{display:none}
    @media (max-width:420px){.flipradar-panel{right:12px;bottom:12px;width:calc(100vw - 24px);min-width:0}.flipradar-input-card,.flipradar-pricing-grid,.flipradar-details-grid,.flipradar-hero{grid-template-columns:1fr}.flipradar-confidence{justify-items:start;text-align:left}.flipradar-scan-button{width:100%}}
    @media (prefers-reduced-motion:no-preference){.flipradar-scan-button,.flipradar-icon-button{transition:filter .16s ease,background .16s ease,transform .16s ease}.flipradar-scan-button:hover{transform:translateY(-1px)}}
  `;
  panel.className = "flipradar-panel";
  panel.setAttribute("aria-label", "FlipRadar floating decision dashboard");
  panel.dataset.state = "expanded";
  header.className = "flipradar-header";
  titleGroup.className = "flipradar-title-group";
  brandRow.className = "flipradar-brand-row";
  logo.className = "flipradar-logo";
  logo.textContent = "⌁";
  logo.setAttribute("aria-hidden", "true");
  title.textContent = "FlipRadar";
  subtitle.className = "flipradar-subtitle";
  subtitle.textContent = "Live pricing radar";
  connection.className = "flipradar-connection";
  connection.textContent = "Ready";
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
  scanButton.textContent = "Capture";
  body.className = "flipradar-body";
  scanPage.className = "flipradar-page";
  historyPage.className = "flipradar-page";
  inputCard.className = "flipradar-input-card";
  resultShell.className = "flipradar-result-shell";
  historyList.className = "flipradar-history-list";
  scanHelp.className = "flipradar-help";
  scanHelp.textContent = "Capture current livestream frame. Decision support only — FlipRadar never bids or orders.";
  status.className = "flipradar-status";
  status.setAttribute("role", "status");
  status.setAttribute("aria-live", "polite");
  status.textContent = "Manual scan ready";
  result.setAttribute("aria-live", "polite");
  result.setAttribute("aria-label", "FlipRadar scan result");
  resultShell.hidden = true;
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
    connection.textContent = "Scanning";
    scanButton.textContent = "Scanning...";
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
          onUpdate: (update) => {
            if (!requestGate.isCurrent(generation)) {
              return;
            }
            if (update.accepted) {
              status.dataset.state = "busy";
              status.textContent = "Manual scan accepted";
              connection.textContent = "Accepted";
            }
            if (update.progress) {
              status.dataset.state = "busy";
              status.textContent = `Manual scan ${update.progress.state}`;
              connection.textContent = update.progress.state;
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
        connection.textContent =
          progressSucceeded ? "Complete" : "Degraded";
        const dashboard = createProgressDashboardViewModel(progress);
        renderDashboard(dashboard);
        rememberDashboard(dashboard);
        if (e2eMode) {
          host.dataset.e2eState = progressSucceeded ? "complete" : "degraded";
        }
        return;
      }
      const scan = await runTrustedManualScan(event, {
        transport,
      });
      if (!requestGate.isCurrent(generation)) {
        return;
      }
      status.dataset.state = "ready";
      status.textContent =
        scan.status === "complete" ? "Manual scan complete" : "Manual scan degraded";
      connection.textContent = scan.status === "complete" ? "Complete" : "Degraded";
      const dashboard = createScanDashboardViewModel(scan);
      renderDashboard(dashboard);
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
      connection.textContent = "Failed";
      renderResult(error instanceof Error ? error.message : "Unexpected scan error.");
      if (e2eMode) {
        host.dataset.e2eState = "failed";
      }
    } finally {
      if (requestGate.isCurrent(generation)) {
        scanButton.disabled = false;
        scanButton.textContent = "Capture";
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
  scanPage.append(inputCard, status, resultShell);
  historyPage.append(historyList);
  body.append(scanPage, historyPage);
  panel.append(header, tabs, body);
  shadow.append(style, panel);
  (documentRef.body ?? documentRef.documentElement).append(host);
  keepPanelInViewport();
  if (typeof ResizeObserver !== "undefined") {
    new ResizeObserver(() => keepPanelInViewport()).observe(panel);
  }
}
