import type {
  ScanAccepted,
  ScanProgressResult,
  ScanRequest,
  ScanResult,
} from "@flipradar/contracts";

export const MANUAL_SCAN_MESSAGE = "FLIPRADAR_MANUAL_SCAN";
export const ASYNC_MANUAL_SCAN_MESSAGE = "FLIPRADAR_ASYNC_MANUAL_SCAN";
export const SCAN_PROGRESS_MESSAGE = "FLIPRADAR_SCAN_PROGRESS";
const AGENT_SCAN_URL = "http://127.0.0.1:8765/api/v1/scans";
const AGENT_ASYNC_SCAN_URL = `${AGENT_SCAN_URL}/async`;
const SESSION_TOKEN_KEY = "flipradarSessionToken";
const E2E_PROXY_URL = __FLIPRADAR_E2E_PROXY_URL__;

export interface ManualScanMessage {
  type: typeof MANUAL_SCAN_MESSAGE | typeof ASYNC_MANUAL_SCAN_MESSAGE;
  metadata: ScanRequest;
  frameDataUrl: string;
}

export interface ScanProgressMessage {
  type: typeof SCAN_PROGRESS_MESSAGE;
  scanId: string;
}

export async function readSessionToken(): Promise<string> {
  const stored = await chrome.storage.session.get(SESSION_TOKEN_KEY);
  const token = stored[SESSION_TOKEN_KEY];
  if (typeof token !== "string" || token.length < 32) {
    throw new Error("Agent session is not paired.");
  }
  return token;
}

export async function handleScanProgressMessage(
  message: ScanProgressMessage,
  fetchImpl: typeof fetch = fetch,
  tokenProvider: () => Promise<string> = readSessionToken,
): Promise<
  | { ok: true; progress: ScanProgressResult }
  | { ok: false; error: string }
> {
  try {
    if (
      message.type !== SCAN_PROGRESS_MESSAGE ||
      typeof message.scanId !== "string" ||
      !message.scanId
    ) {
      throw new Error("Invalid scan progress message.");
    }

    const sessionToken = await tokenProvider();
    const response = await fetchImpl(
      `${AGENT_SCAN_URL}/${encodeURIComponent(message.scanId)}`,
      {
        method: "GET",
        headers: {
          "X-FlipRadar-Session": sessionToken,
        },
      },
    );
    if (!response.ok) {
      throw new Error(`Agent progress request failed (${response.status}).`);
    }

    const progress = (await response.json()) as ScanProgressResult;
    validateScanProgress(progress, message.scanId);
    return { ok: true, progress };
  } catch (error) {
    return {
      ok: false,
      error: error instanceof Error ? error.message : "Unexpected Agent error.",
    };
  }
}

export async function handleManualScanMessage(
  message: ManualScanMessage,
  fetchImpl: typeof fetch = fetch,
  tokenProvider: () => Promise<string> = readSessionToken,
  e2eProxyUrl: string | null = E2E_PROXY_URL,
): Promise<{ ok: true; result: ScanResult } | { ok: false; error: string }> {
  try {
    if (
      message.type !== MANUAL_SCAN_MESSAGE ||
      message.metadata.mode !== "manual" ||
      message.metadata.execution_mode !== __FLIPRADAR_EXECUTION_MODE__ ||
      !message.frameDataUrl.startsWith("data:image/jpeg;base64,")
    ) {
      throw new Error("Invalid manual scan message.");
    }

    const sessionToken = await tokenProvider();
    if (e2eProxyUrl) {
      const proxyResponse = await fetchImpl(e2eProxyUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(message),
      });
      if (!proxyResponse.ok) {
        throw new Error(`Fixture proxy request failed (${proxyResponse.status}).`);
      }
      const proxyResult = (await proxyResponse.json()) as
        | { ok: true; result: ScanResult }
        | { ok: false; error: string };
      if (!proxyResult.ok) {
        throw new Error(proxyResult.error);
      }
      validateScanResult(proxyResult.result, message.metadata);
      return proxyResult;
    }

    const frameResponse = await fetchImpl(message.frameDataUrl);
    const frame = await frameResponse.blob();
    const form = new FormData();
    form.append("metadata", JSON.stringify(message.metadata));
    form.append("frame", frame, "whatnot-frame.jpg");

    const response = await fetchImpl(AGENT_SCAN_URL, {
      method: "POST",
      body: form,
      headers: {
        "X-FlipRadar-Session": sessionToken,
      },
    });
    if (!response.ok) {
      throw new Error(`Agent request failed (${response.status}).`);
    }

    const result = (await response.json()) as ScanResult;
    validateScanResult(result, message.metadata);
    return { ok: true, result };
  } catch (error) {
    return {
      ok: false,
      error: error instanceof Error ? error.message : "Unexpected Agent error.",
    };
  }
}

export async function handleAsyncManualScanMessage(
  message: ManualScanMessage,
  fetchImpl: typeof fetch = fetch,
  tokenProvider: () => Promise<string> = readSessionToken,
): Promise<
  | { ok: true; accepted: ScanAccepted }
  | { ok: false; error: string }
> {
  try {
    if (
      message.type !== ASYNC_MANUAL_SCAN_MESSAGE ||
      message.metadata.mode !== "manual" ||
      message.metadata.execution_mode !== __FLIPRADAR_EXECUTION_MODE__ ||
      !message.frameDataUrl.startsWith("data:image/jpeg;base64,")
    ) {
      throw new Error("Invalid async manual scan message.");
    }

    const sessionToken = await tokenProvider();
    const frameResponse = await fetchImpl(message.frameDataUrl);
    const frame = await frameResponse.blob();
    const form = new FormData();
    form.append("metadata", JSON.stringify(message.metadata));
    form.append("frame", frame, "whatnot-frame.jpg");

    const response = await fetchImpl(AGENT_ASYNC_SCAN_URL, {
      method: "POST",
      body: form,
      headers: {
        "X-FlipRadar-Session": sessionToken,
      },
    });
    if (!response.ok) {
      throw new Error(`Agent async request failed (${response.status}).`);
    }

    const accepted = (await response.json()) as ScanAccepted;
    validateScanAccepted(accepted, message.metadata);
    return { ok: true, accepted };
  } catch (error) {
    return {
      ok: false,
      error: error instanceof Error ? error.message : "Unexpected Agent error.",
    };
  }
}

function validateScanResult(result: ScanResult, request: ScanRequest): void {
  if (
    result.scan_id !== request.scan_id ||
    result.execution_mode !== request.execution_mode ||
    !Array.isArray(result.candidates)
  ) {
    throw new Error("Agent returned an invalid scan result.");
  }
}

function validateScanAccepted(
  accepted: ScanAccepted,
  request: ScanRequest,
): void {
  if (
    accepted.scan_id !== request.scan_id ||
    accepted.execution_mode !== request.execution_mode ||
    accepted.state !== "captured" ||
    accepted.sequence !== 0 ||
    typeof accepted.poll_url !== "string"
  ) {
    throw new Error("Agent returned an invalid async scan acceptance.");
  }
}

function validateScanProgress(
  progress: ScanProgressResult,
  scanId: string,
): void {
  if (
    progress.scan_id !== scanId ||
    typeof progress.sequence !== "number" ||
    !Array.isArray(progress.candidates) ||
    !Array.isArray(progress.warnings)
  ) {
    throw new Error("Agent returned an invalid scan progress result.");
  }
}

if (typeof chrome !== "undefined") {
  chrome.runtime.onMessage.addListener(
    (
      message: ManualScanMessage | ScanProgressMessage,
      _sender: chrome.runtime.MessageSender,
      sendResponse: (
        response:
          | { ok: true; result: ScanResult }
          | { ok: true; accepted: ScanAccepted }
          | { ok: true; progress: ScanProgressResult }
          | { ok: false; error: string },
      ) => void,
    ) => {
      if (message?.type === MANUAL_SCAN_MESSAGE) {
        void handleManualScanMessage(message).then(sendResponse);
        return true;
      }
      if (message?.type === ASYNC_MANUAL_SCAN_MESSAGE) {
        void handleAsyncManualScanMessage(message).then(sendResponse);
        return true;
      }
      if (message?.type === SCAN_PROGRESS_MESSAGE) {
        void handleScanProgressMessage(message).then(sendResponse);
        return true;
      }
      return false;
    },
  );
}
