import type {
  ProductIdentity,
  ScanProgressResult,
  ScanResult,
} from "@flipradar/contracts";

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
  priceAmount: number | null;
  matchLabel: string;
  identityMatch: number;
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
  traceSummary?: ScanResult["trace_summary"];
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

function usd(amount: string): string {
  return `$${amount}`;
}

function percent(value: number): string {
  return `${Math.round(value * 100)}%`;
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

function productIdentityViewModel(
  scan: ScanResult,
): ProductIdentityViewModel | undefined {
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
      priceAmount: parseUsdAmount(item.amount.amount) ?? null,
      matchLabel: `${percent(item.identity_match)} title match`,
      identityMatch: item.identity_match,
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

export function soldEvidenceSummary(
  scan: ScanResult,
): SoldEvidenceSummary | undefined {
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

export function calculateApproximateActiveMaxBid(center: number): number {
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

export function activeEvidenceSummary(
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
    traceSummary: scan.trace_summary,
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
    traceSummary: progress.trace_summary,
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
        trace_summary: dashboard.traceSummary ?? null,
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

export function progressToScanResult(progress: ScanProgressResult): ScanResult {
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
    trace_summary: progress.trace_summary,
    product_identity: progress.product_identity,
    pricing_query_plan: progress.pricing_query_plan,
    candidate_verification: progress.candidate_verification,
    recognition_mode: progress.recognition_mode,
    recognition_adapter: progress.recognition_adapter,
  };
}

export function isTerminalProgress(progress: ScanProgressResult): boolean {
  if (progress.trace_summary?.terminal !== undefined) {
    return progress.trace_summary.terminal;
  }
  return (
    progress.state === "completed" ||
    progress.state === "verified" ||
    progress.state === "degraded"
  );
}
