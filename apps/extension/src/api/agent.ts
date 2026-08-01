import type {
  IdentityCorrectionRequest,
  Money,
  ScanAccepted,
  ScanProgressResult,
  ScanRequest,
  ScanResult,
} from "@flipradar/contracts";

export const AGENT_SCAN_URL = "http://127.0.0.1:8765/api/v1/scans";
export const AGENT_ASYNC_SCAN_URL = `${AGENT_SCAN_URL}/async`;
export const AGENT_CORRECTION_URL = (scanId: string): string =>
  `${AGENT_SCAN_URL}/${encodeURIComponent(scanId)}/corrections`;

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

