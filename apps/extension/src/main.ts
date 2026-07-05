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

export function formatDecisionPanel(scan: ScanResult): string {
  const candidates = formatCandidates(scan.candidates);

  const provenance = scan.evidence.some(
    (item) => item.source === "apify_community_actor",
  )
    ? "Experimental third-party sold evidence (Apify Community Actor; not official eBay API)"
    : scan.evidence.some((item) => item.evidence_kind === "active_listing_proxy")
      ? "Active listing proxy evidence (seller asking prices; not sold history)"
    : scan.execution_mode === "live"
      ? "Live recognition attempt; sold evidence was not requested or unavailable"
      : "Recorded fixture sold evidence (not a live provider result)";

  return [
    `Status: ${scan.status} (${scan.execution_mode} / ${scan.recognition_mode} recognition)`,
    formatRecognitionSection(scan, candidates),
    formatSoldListingsSection(scan),
    formatActiveListingsSection(scan),
    formatAssumptions(scan),
    `Evidence provenance: ${provenance}`,
    "Decision support only. Never auto-bids or places orders.",
  ]
    .filter(Boolean)
    .join("\n");
}

function progressToScanResult(progress: ScanProgressResult): ScanResult {
  return {
    scan_id: progress.scan_id,
    execution_mode: progress.execution_mode,
    status: progress.state === "completed" ? "complete" : "degraded",
    candidates: progress.candidates,
    evidence: progress.evidence,
    valuation: progress.valuation,
    error: progress.error,
    warnings: progress.warnings,
    timings: progress.timings,
    recognition_mode: progress.recognition_mode,
    recognition_adapter: progress.recognition_adapter,
  };
}

function isTerminalProgress(progress: ScanProgressResult): boolean {
  return progress.state === "completed" || progress.state === "degraded";
}

export function formatProgressPanel(progress: ScanProgressResult): string {
  if (isTerminalProgress(progress)) {
    return formatDecisionPanel(progressToScanResult(progress));
  }

  const candidates = formatCandidates(progress.candidates);
  const evidenceCount = progress.evidence.length;
  return [
    `Progress: ${progress.state} (sequence ${progress.sequence})`,
    "Recognition",
    `Status: ${
      progress.candidates.length ? "candidate available" : "pending"
    }`,
    `Candidates:\n${candidates}`,
    formatWarnings(progress.warnings),
    "Sold Listings",
    `Status: ${evidenceCount ? "retrieved; valuation pending" : "pending"}`,
    "Sold range: pending",
    "Final max bid: pending",
    "Active Listings",
    `Status: ${evidenceCount ? "retrieved or pending classification" : "pending"}`,
    "Asking range: pending",
    "Approximate max bid: pending",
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
  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;

  try {
    const context = canvas.getContext("2d");
    if (!context) {
      throw new FrameCaptureError("Canvas capture is unavailable.");
    }

    context.drawImage(video, 0, 0, canvas.width, canvas.height);
    const blob = await new Promise<Blob | null>((resolve) =>
      canvas.toBlob(resolve, "image/jpeg", 0.88),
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
  const inputCard = documentRef.createElement("div");
  const resultShell = documentRef.createElement("div");
  const bidLabel = documentRef.createElement("label");
  const bidInput = documentRef.createElement("input");
  const scanButton = documentRef.createElement("button");
  const bidHelp = documentRef.createElement("p");
  const status = documentRef.createElement("p");
  const result = documentRef.createElement("pre");
  const requestGate = new LatestRequestGate();
  const e2eMode =
    documentRef.documentElement.dataset.flipradarE2e === "true";
  let isMinimized = false;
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
    result.textContent = text;
    resultShell.hidden = text.length === 0;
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
    .flipradar-panel{position:fixed;right:16px;bottom:16px;z-index:2147483647;width:min(380px,calc(100vw - 24px));max-height:min(82vh,720px);display:flex;flex-direction:column;overflow:hidden;border:1px solid rgba(255,255,255,.14);border-radius:18px;background:linear-gradient(145deg,rgba(15,23,42,.94),rgba(2,6,23,.9));color:#f8fafc;font:13px/1.45 Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;box-shadow:0 24px 70px rgba(0,0,0,.48),inset 0 1px 0 rgba(255,255,255,.08);backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px)}
    .flipradar-panel.is-minimized{width:min(320px,calc(100vw - 24px));max-height:72px}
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
    .flipradar-body{display:grid;gap:10px;padding:12px;overflow:auto}
    .flipradar-panel.is-minimized .flipradar-body{display:none}
    .flipradar-input-card,.flipradar-result-shell{border:1px solid rgba(148,163,184,.14);border-radius:14px;background:rgba(15,23,42,.54);box-shadow:inset 0 1px 0 rgba(255,255,255,.04)}
    .flipradar-input-card{display:grid;grid-template-columns:1fr auto;gap:10px;align-items:end;padding:11px}
    label{display:grid;gap:5px;color:#cbd5e1;font-size:11px;font-weight:800;letter-spacing:.05em;text-transform:uppercase}
    input{width:100%;min-width:0;border:1px solid rgba(148,163,184,.28);border-radius:11px;background:rgba(2,6,23,.78);color:#fff;padding:9px 10px;font:700 14px/1.2 ui-sans-serif,system-ui}
    input:focus{outline:2px solid rgba(251,146,60,.7);outline-offset:2px;border-color:rgba(251,146,60,.7)}
    .flipradar-help{grid-column:1/-1;color:#64748b;font-size:11px}
    .flipradar-scan-button{min-height:38px;border-radius:12px;padding:0 16px;color:white;background:linear-gradient(135deg,#fb923c,#f97316);box-shadow:0 12px 28px rgba(249,115,22,.28)}
    .flipradar-scan-button:hover,.flipradar-scan-button:focus-visible{filter:brightness(1.06);outline:2px solid rgba(251,146,60,.55);outline-offset:2px}
    .flipradar-scan-button:disabled{opacity:.64;cursor:wait;filter:saturate(.8)}
    .flipradar-status{margin:0;padding:0 2px;color:#e2e8f0;font-size:12px;font-weight:800}
    .flipradar-result-shell{display:grid;gap:8px;padding:11px;max-height:46vh;overflow:auto}
    .flipradar-result-shell:empty{display:none}
    [hidden]{display:none!important}
    pre{margin:0;white-space:pre-wrap;overflow-wrap:anywhere;color:#dbeafe;font:12px/1.55 ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,"Liberation Mono",monospace}
    pre:empty{display:none}
    @media (max-width:420px){.flipradar-panel{right:12px;bottom:12px;width:calc(100vw - 24px)}.flipradar-input-card{grid-template-columns:1fr}.flipradar-scan-button{width:100%}.flipradar-result-shell{max-height:42vh}}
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
  scanButton.type = "button";
  scanButton.className = "flipradar-scan-button";
  scanButton.textContent = "Scan";
  body.className = "flipradar-body";
  inputCard.className = "flipradar-input-card";
  resultShell.className = "flipradar-result-shell";
  bidLabel.textContent = "Contemplated bid (USD, optional)";
  bidLabel.htmlFor = "flipradar-bid";
  bidInput.id = "flipradar-bid";
  bidInput.type = "number";
  bidInput.min = "0";
  bidInput.step = "0.01";
  bidInput.inputMode = "decimal";
  bidInput.setAttribute("aria-describedby", "flipradar-bid-help");
  bidLabel.append(bidInput);
  bidHelp.id = "flipradar-bid-help";
  bidHelp.className = "flipradar-help";
  bidHelp.textContent = "Decision support only — FlipRadar never bids or orders.";
  status.className = "flipradar-status";
  status.setAttribute("role", "status");
  status.setAttribute("aria-live", "polite");
  status.textContent = "Manual scan ready";
  result.setAttribute("aria-live", "polite");
  result.setAttribute("aria-label", "FlipRadar scan result");
  resultShell.hidden = true;
  updateMinimizedState();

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
    renderResult("");
    status.dataset.state = "busy";
    try {
      parseContemplatedBid(bidInput.value);
      if (progressive) {
        const progress = await runTrustedProgressiveManualScan(event, {
          asyncTransport: progressive.asyncTransport,
          progressTransport: progressive.progressTransport,
          contemplatedBid: bidInput.value,
          onUpdate: (update) => {
            if (!requestGate.isCurrent(generation)) {
              return;
            }
            if (update.accepted) {
              status.dataset.state = "busy";
              status.textContent = "Manual scan accepted";
              connection.textContent = "Accepted";
              renderResult([
                `Progress: ${update.accepted.state} (sequence ${update.accepted.sequence})`,
                `Poll: ${update.accepted.poll_url}`,
                "Recognition",
                "Status: pending",
                "Sold Listings",
                "Status: pending",
                "Active Listings",
                "Status: pending",
              ].join("\n"));
            }
            if (update.progress) {
              status.dataset.state = "busy";
              status.textContent = `Manual scan ${update.progress.state}`;
              connection.textContent = update.progress.state;
              renderResult(formatProgressPanel(update.progress));
            }
          },
        });
        if (!requestGate.isCurrent(generation)) {
          return;
        }
        status.dataset.state = "ready";
        status.textContent =
          progress.state === "completed"
            ? "Manual scan complete"
            : "Manual scan degraded";
        connection.textContent =
          progress.state === "completed" ? "Complete" : "Degraded";
        renderResult(formatProgressPanel(progress));
        if (e2eMode) {
          host.dataset.e2eState =
            progress.state === "completed" ? "complete" : "degraded";
        }
        return;
      }
      const scan = await runTrustedManualScan(event, {
        transport,
        contemplatedBid: bidInput.value,
      });
      if (!requestGate.isCurrent(generation)) {
        return;
      }
      status.dataset.state = "ready";
      status.textContent =
        scan.status === "complete" ? "Manual scan complete" : "Manual scan degraded";
      connection.textContent = scan.status === "complete" ? "Complete" : "Degraded";
      renderResult(formatDecisionPanel(scan));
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
  inputCard.append(bidLabel, scanButton, bidHelp);
  resultShell.append(result);
  body.append(inputCard, status, resultShell);
  panel.append(header, body);
  shadow.append(style, panel);
  (documentRef.body ?? documentRef.documentElement).append(host);
}
