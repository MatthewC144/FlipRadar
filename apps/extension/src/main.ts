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

function clamp(value: number, min: number, max: number): number {
  return Math.min(Math.max(value, min), max);
}

function applyPanelPosition(panel: HTMLElement, x: number, y: number): void {
  panel.style.left = `${x}px`;
  panel.style.top = `${y}px`;
  panel.style.right = "auto";
  panel.style.bottom = "auto";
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
  const brand = documentRef.createElement("div");
  const icon = documentRef.createElement("span");
  const titleWrap = documentRef.createElement("div");
  const title = documentRef.createElement("h2");
  const subtitle = documentRef.createElement("p");
  const actions = documentRef.createElement("div");
  const minimizeButton = documentRef.createElement("button");
  const content = documentRef.createElement("div");
  const form = documentRef.createElement("div");
  const bidLabel = documentRef.createElement("label");
  const bidHelp = documentRef.createElement("span");
  const bidInput = documentRef.createElement("input");
  const scanButton = documentRef.createElement("button");
  const status = documentRef.createElement("p");
  const result = documentRef.createElement("pre");
  const requestGate = new LatestRequestGate();
  const e2eMode =
    documentRef.documentElement.dataset.flipradarE2e === "true";

  style.textContent = `
    :host{all:initial;color-scheme:dark;--fr-bg:rgba(9,13,26,.92);--fr-card:rgba(255,255,255,.08);--fr-card-strong:rgba(255,255,255,.13);--fr-border:rgba(255,255,255,.18);--fr-text:#f8fafc;--fr-muted:#a8b3c7;--fr-accent:#fb923c;--fr-accent-strong:#f97316;--fr-good:#34d399;--fr-danger:#fb7185;font-family:Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
    *,*::before,*::after{box-sizing:border-box}
    .panel{position:fixed;right:18px;bottom:18px;z-index:2147483647;width:min(380px,calc(100vw - 24px));max-height:min(82vh,720px);overflow:hidden;border:1px solid var(--fr-border);border-radius:24px;background:linear-gradient(145deg,rgba(15,23,42,.96),rgba(17,24,39,.9));color:var(--fr-text);box-shadow:0 24px 80px rgba(0,0,0,.42),0 8px 28px rgba(15,23,42,.42),inset 0 1px 0 rgba(255,255,255,.12);backdrop-filter:blur(18px) saturate(1.35)}
    .panel::before{content:"";position:absolute;inset:0;pointer-events:none;background:radial-gradient(circle at 18% 0%,rgba(251,146,60,.24),transparent 36%),radial-gradient(circle at 92% 12%,rgba(56,189,248,.16),transparent 30%)}
    .panel.is-minimized{width:min(286px,calc(100vw - 24px));max-height:none;border-radius:999px}
    .drag-handle{position:relative;display:flex;align-items:center;justify-content:space-between;gap:14px;padding:14px 14px 12px;cursor:grab;user-select:none;touch-action:none}
    .drag-handle:active{cursor:grabbing}
    .brand{display:flex;min-width:0;align-items:center;gap:11px}
    .icon{display:inline-grid;width:36px;height:36px;flex:0 0 auto;place-items:center;border-radius:14px;background:linear-gradient(135deg,var(--fr-accent),#f43f5e);box-shadow:0 12px 26px rgba(249,115,22,.32);font-size:18px;font-weight:900;color:white}
    h2{margin:0;color:var(--fr-text);font:800 15px/1.1 inherit;letter-spacing:-.01em}
    .subtitle{margin:3px 0 0;color:var(--fr-muted);font:500 11px/1.2 inherit;letter-spacing:.02em;text-transform:uppercase}
    .actions{display:flex;gap:8px;align-items:center}
    button{appearance:none;border:0;font:800 13px/1 inherit;cursor:pointer}
    .icon-button{display:grid;width:34px;height:34px;place-items:center;border:1px solid var(--fr-border);border-radius:12px;background:rgba(255,255,255,.08);color:var(--fr-text);transition:transform .16s ease,background .16s ease,border-color .16s ease}
    .icon-button:hover{background:rgba(255,255,255,.14);transform:translateY(-1px)}
    .content{position:relative;display:grid;gap:12px;padding:0 14px 14px}
    .panel.is-minimized .content,.panel.is-minimized .subtitle{display:none}
    .panel.is-minimized .drag-handle{padding:10px 10px 10px 12px}
    .form{display:grid;grid-template-columns:1fr auto;gap:10px;align-items:end;padding:12px;border:1px solid var(--fr-border);border-radius:18px;background:rgba(15,23,42,.52)}
    label{display:grid;gap:6px;color:var(--fr-text);font:750 12px/1.2 inherit}
    .help{color:var(--fr-muted);font:500 11px/1.2 inherit}
    input{width:100%;min-width:0;border:1px solid rgba(148,163,184,.24);border-radius:13px;background:rgba(2,6,23,.62);color:white;padding:10px 11px;font:700 14px/1.1 inherit;outline:none;transition:border-color .16s ease,box-shadow .16s ease,background .16s ease}
    input:focus{border-color:rgba(251,146,60,.8);box-shadow:0 0 0 4px rgba(251,146,60,.16);background:rgba(2,6,23,.76)}
    .scan-button{min-height:40px;border-radius:14px;padding:0 16px;background:linear-gradient(135deg,var(--fr-accent),var(--fr-accent-strong));color:white;box-shadow:0 12px 24px rgba(249,115,22,.25);transition:transform .16s ease,filter .16s ease,opacity .16s ease}
    .scan-button:hover:not(:disabled){transform:translateY(-1px);filter:saturate(1.08)}
    .scan-button:disabled{opacity:.62;cursor:wait;box-shadow:none}
    .status{display:flex;align-items:center;gap:8px;margin:0;color:var(--fr-muted);font:700 12px/1.35 inherit}
    .status::before{content:"";width:8px;height:8px;border-radius:999px;background:var(--fr-good);box-shadow:0 0 0 4px rgba(52,211,153,.12)}
    .status[data-state="busy"]::before{background:var(--fr-accent);animation:pulse 1.1s ease-in-out infinite}
    .status[data-state="error"]::before{background:var(--fr-danger);box-shadow:0 0 0 4px rgba(251,113,133,.14)}
    .result{max-height:44vh;margin:0;overflow:auto;white-space:pre-wrap;border:1px solid rgba(148,163,184,.18);border-radius:18px;background:rgba(2,6,23,.5);color:#dbe7ff;padding:12px;font:500 12px/1.55 ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,"Liberation Mono",monospace}
    .result:empty{display:none}
    @keyframes pulse{0%,100%{transform:scale(1);opacity:1}50%{transform:scale(.72);opacity:.58}}
    @media (max-width:480px){.panel{right:12px;bottom:12px;width:calc(100vw - 24px)}.form{grid-template-columns:1fr}.scan-button{width:100%}}
    @media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
  `;

  panel.className = "panel";
  panel.setAttribute("aria-label", "FlipRadar manual scan panel");
  header.className = "drag-handle";
  header.setAttribute("aria-label", "Drag FlipRadar panel");
  brand.className = "brand";
  icon.className = "icon";
  icon.setAttribute("aria-hidden", "true");
  icon.textContent = "↯";
  title.textContent = "FlipRadar";
  subtitle.className = "subtitle";
  subtitle.textContent = "Live pricing radar";
  actions.className = "actions";
  minimizeButton.type = "button";
  minimizeButton.className = "icon-button";
  minimizeButton.setAttribute("aria-label", "Minimize FlipRadar panel");
  minimizeButton.setAttribute("aria-expanded", "true");
  minimizeButton.textContent = "–";
  content.className = "content";
  form.className = "form";
  bidLabel.textContent = "Contemplated bid";
  bidHelp.className = "help";
  bidHelp.textContent = "Optional USD amount";
  bidInput.type = "number";
  bidInput.min = "0";
  bidInput.step = "0.01";
  bidInput.inputMode = "decimal";
  bidInput.placeholder = "0.00";
  bidInput.setAttribute("aria-describedby", "flipradar-bid-help");
  bidHelp.id = "flipradar-bid-help";
  scanButton.type = "button";
  scanButton.className = "scan-button";
  scanButton.textContent = "Scan";
  status.className = "status";
  status.setAttribute("aria-live", "polite");
  status.textContent = "Manual scan ready";
  result.className = "result";
  result.setAttribute("aria-live", "polite");

  titleWrap.append(title, subtitle);
  brand.append(icon, titleWrap);
  actions.append(minimizeButton);
  header.append(brand, actions);
  bidLabel.append(bidHelp, bidInput);
  form.append(bidLabel, scanButton);
  content.append(form, status, result);
  panel.append(header, content);

  let isMinimized = false;
  minimizeButton.addEventListener("click", () => {
    isMinimized = !isMinimized;
    panel.classList.toggle("is-minimized", isMinimized);
    minimizeButton.textContent = isMinimized ? "+" : "–";
    minimizeButton.setAttribute(
      "aria-label",
      isMinimized ? "Expand FlipRadar panel" : "Minimize FlipRadar panel",
    );
    minimizeButton.setAttribute("aria-expanded", String(!isMinimized));
  });

  let dragOffsetX = 0;
  let dragOffsetY = 0;
  let isDragging = false;

  header.addEventListener("pointerdown", (event) => {
    const target = event.target as HTMLElement | null;
    if (target?.closest("button,input")) {
      return;
    }
    const rect = panel.getBoundingClientRect();
    dragOffsetX = event.clientX - rect.left;
    dragOffsetY = event.clientY - rect.top;
    isDragging = true;
    header.setPointerCapture(event.pointerId);
  });

  header.addEventListener("pointermove", (event) => {
    if (!isDragging) {
      return;
    }
    const rect = panel.getBoundingClientRect();
    const margin = 8;
    const maxX = Math.max(margin, window.innerWidth - rect.width - margin);
    const maxY = Math.max(margin, window.innerHeight - rect.height - margin);
    applyPanelPosition(
      panel,
      clamp(event.clientX - dragOffsetX, margin, maxX),
      clamp(event.clientY - dragOffsetY, margin, maxY),
    );
  });

  const stopDragging = (event: PointerEvent) => {
    if (!isDragging) {
      return;
    }
    isDragging = false;
    if (header.hasPointerCapture(event.pointerId)) {
      header.releasePointerCapture(event.pointerId);
    }
  };
  header.addEventListener("pointerup", stopDragging);
  header.addEventListener("pointercancel", stopDragging);

  scanButton.addEventListener("click", async (event) => {
    const generation = requestGate.begin();
    const e2eStartedAt = e2eMode ? performance.now() : 0;
    if (e2eMode) {
      delete host.dataset.e2eElapsedMs;
      host.dataset.e2eState = "scanning";
    }
    scanButton.disabled = true;
    status.dataset.state = "busy";
    status.textContent = "Scanning current livestream frame…";
    result.textContent = "";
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
              result.textContent = [
                `Progress: ${update.accepted.state} (sequence ${update.accepted.sequence})`,
                `Poll: ${update.accepted.poll_url}`,
                "Recognition",
                "Status: pending",
                "Sold Listings",
                "Status: pending",
                "Active Listings",
                "Status: pending",
              ].join("\n");
            }
            if (update.progress) {
              status.dataset.state = "busy";
              status.textContent = `Manual scan ${update.progress.state}`;
              result.textContent = formatProgressPanel(update.progress);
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
        result.textContent = formatProgressPanel(progress);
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
      result.textContent = formatDecisionPanel(scan);
      if (e2eMode) {
        host.dataset.e2eState = scan.status;
      }
    } catch (error) {
      if (!requestGate.isCurrent(generation)) {
        return;
      }
      status.dataset.state = "error";
      status.textContent = "Scan failed";
      result.textContent =
        error instanceof Error ? error.message : "Unexpected scan error.";
      if (e2eMode) {
        host.dataset.e2eState = "failed";
      }
    } finally {
      if (requestGate.isCurrent(generation)) {
        scanButton.disabled = false;
        if (e2eMode) {
          host.dataset.e2eElapsedMs = (
            performance.now() - e2eStartedAt
          ).toFixed(1);
        }
      }
    }
  });

  shadow.append(style, panel);
  (documentRef.body ?? documentRef.documentElement).append(host);
}