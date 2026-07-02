import type { ScanRequest, ScanResult } from "@flipradar/contracts";

export const MANUAL_SCAN_MESSAGE = "FLIPRADAR_MANUAL_SCAN";
const AGENT_SCAN_URL = "http://127.0.0.1:8765/api/v1/scans";
const SESSION_TOKEN_KEY = "flipradarSessionToken";
const E2E_PROXY_URL = __FLIPRADAR_E2E_PROXY_URL__;

export interface ManualScanMessage {
  type: typeof MANUAL_SCAN_MESSAGE;
  metadata: ScanRequest;
  frameDataUrl: string;
}

export async function readSessionToken(): Promise<string> {
  const stored = await chrome.storage.session.get(SESSION_TOKEN_KEY);
  const token = stored[SESSION_TOKEN_KEY];
  if (typeof token !== "string" || token.length < 32) {
    throw new Error("Agent session is not paired.");
  }
  return token;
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

function validateScanResult(result: ScanResult, request: ScanRequest): void {
  if (
    result.scan_id !== request.scan_id ||
    result.execution_mode !== request.execution_mode ||
    !Array.isArray(result.candidates)
  ) {
    throw new Error("Agent returned an invalid scan result.");
  }
}

if (typeof chrome !== "undefined") {
  chrome.runtime.onMessage.addListener(
    (
      message: ManualScanMessage,
      _sender: chrome.runtime.MessageSender,
      sendResponse: (
        response:
          | { ok: true; result: ScanResult }
          | { ok: false; error: string },
      ) => void,
    ) => {
      if (message?.type !== MANUAL_SCAN_MESSAGE) {
        return false;
      }
      void handleManualScanMessage(message).then(sendResponse);
      return true;
    },
  );
}
