import type { Money, ScanRequest, ScanResult } from "@flipradar/contracts";

export const AGENT_SCAN_URL = "http://127.0.0.1:8765/api/v1/scans";
const HAVE_CURRENT_DATA = 2;

export type FrameTransport = (
  frame: Blob,
  metadata: ScanRequest,
) => Promise<ScanResult>;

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

export function formatDecisionPanel(scan: ScanResult): string {
  const candidates = scan.candidates.length
    ? scan.candidates
        .map(
          (candidate, index) =>
            `${index + 1}. ${candidate.display_name} (${percent(candidate.confidence)})`,
        )
        .join("\n")
    : "No candidate";

  const provenance = scan.evidence.some(
    (item) => item.source === "apify_community_actor",
  )
    ? "Experimental third-party sold evidence (Apify Community Actor; not official eBay API)"
    : scan.execution_mode === "live"
      ? "Live recognition attempt; sold evidence was not requested or unavailable"
      : "Recorded fixture sold evidence (not a live provider result)";
  const warnings = scan.warnings?.length
    ? `Warnings:\n${scan.warnings.map((warning) => `- ${warning}`).join("\n")}`
    : "";

  if (scan.status !== "complete" || !scan.valuation) {
    return [
      `Status: degraded`,
      `Candidates:\n${candidates}`,
      warnings,
      `Reason: ${scan.error?.code ?? "UNKNOWN"} — ${scan.error?.message ?? "Valuation unavailable."}`,
      "Sold range: unavailable",
      "Estimated net profit: unavailable",
      "Suggested max bid: unavailable",
      provenance,
    ]
      .filter(Boolean)
      .join("\n");
  }

  const valuation = scan.valuation;
  const interval = valuation.primary_interval;
  const parameters = valuation.effective_parameters;
  return [
    `Status: complete (${scan.execution_mode} / ${scan.recognition_mode} recognition)`,
    `Candidates:\n${candidates}`,
    warnings,
    `Recent sold range: ${usd(interval.lower.amount)} – ${usd(interval.upper.amount)}`,
    `Sold median: ${usd(interval.center.amount)} (${interval.sample_count} comps)`,
    `Estimated net profit: ${
      valuation.estimated_net_profit
        ? usd(valuation.estimated_net_profit.amount)
        : "unavailable — enter contemplated bid"
    }`,
    `Suggested max bid: ${usd(valuation.max_bid.amount)}`,
    `Overall confidence: ${percent(valuation.overall_confidence)}`,
    `Policy: ${valuation.policy_version}`,
    `Assumptions: seller fee ${parameters.seller_fee_rate ?? "n/a"}, outbound shipping ${parameters.outbound_shipping ?? "n/a"}, inbound shipping ${parameters.inbound_shipping ?? "n/a"}, purchase tax ${parameters.purchase_tax_rate ?? "n/a"}, target profit max(${parameters.target_profit_fixed ?? "n/a"}, ${parameters.target_profit_rate ?? "n/a"} × sold median), identity threshold ${parameters.identity_match_threshold ?? "n/a"}`,
    provenance,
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

export function mountManualScanUi(
  documentRef: Document = document,
  transport?: FrameTransport,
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
  const panel = documentRef.createElement("section");
  const scanButton = documentRef.createElement("button");
  const bidLabel = documentRef.createElement("label");
  const bidInput = documentRef.createElement("input");
  const status = documentRef.createElement("p");
  const result = documentRef.createElement("pre");
  const style = documentRef.createElement("style");
  const requestGate = new LatestRequestGate();
  const e2eMode =
    documentRef.documentElement.dataset.flipradarE2e === "true";

  style.textContent =
    ":host{all:initial}section{position:fixed;right:16px;bottom:16px;z-index:2147483647;width:340px;max-height:80vh;overflow:auto;padding:12px;border-radius:10px;background:#111827;color:#f9fafb;font:14px/1.4 system-ui;box-shadow:0 8px 30px #0008}label{display:block;margin-bottom:8px}input{box-sizing:border-box;width:100%;margin-top:4px;padding:7px;border:1px solid #4b5563;border-radius:6px;background:#1f2937;color:#fff}button{border:0;border-radius:7px;padding:8px 14px;background:#f97316;color:white;font-weight:700;cursor:pointer}button:disabled{opacity:.6;cursor:wait}p{margin:8px 0 0}pre{margin:8px 0 0;white-space:pre-wrap;font:12px/1.45 system-ui;color:#e5e7eb}";
  scanButton.type = "button";
  scanButton.textContent = "Scan";
  bidLabel.textContent = "Contemplated bid (USD, optional)";
  bidInput.type = "number";
  bidInput.min = "0";
  bidInput.step = "0.01";
  bidInput.inputMode = "decimal";
  bidLabel.append(bidInput);
  status.textContent = "Manual scan ready";

  scanButton.addEventListener("click", async (event) => {
    const generation = requestGate.begin();
    const e2eStartedAt = e2eMode ? performance.now() : 0;
    if (e2eMode) {
      delete host.dataset.e2eElapsedMs;
      host.dataset.e2eState = "scanning";
    }
    scanButton.disabled = true;
    status.textContent = "Scanning…";
    result.textContent = "";
    try {
      parseContemplatedBid(bidInput.value);
      const scan = await runTrustedManualScan(event, {
        transport,
        contemplatedBid: bidInput.value,
      });
      if (!requestGate.isCurrent(generation)) {
        return;
      }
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
      status.textContent = "Scan failed";
      result.textContent = "";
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

  panel.append(bidLabel, scanButton, status, result);
  shadow.append(style, panel);
  (documentRef.body ?? documentRef.documentElement).append(host);
}
