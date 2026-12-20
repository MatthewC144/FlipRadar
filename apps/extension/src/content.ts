import type {
  IdentityCorrectionRequest,
  ScanAccepted,
  ScanProgressResult,
  ScanRequest,
  ScanResult,
} from "@flipradar/contracts";

import { mountManualScanUi } from "./main";

const MESSAGE_TYPE = "FLIPRADAR_MANUAL_SCAN";
const ASYNC_MESSAGE_TYPE = "FLIPRADAR_ASYNC_MANUAL_SCAN";
const PROGRESS_MESSAGE_TYPE = "FLIPRADAR_SCAN_PROGRESS";

function blobToDataUrl(blob: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.addEventListener("load", () => resolve(String(reader.result)), {
      once: true,
    });
    reader.addEventListener(
      "error",
      () => reject(new Error("The captured frame could not be prepared.")),
      { once: true },
    );
    reader.readAsDataURL(blob);
  });
}

async function sendFrameToServiceWorker(
  frame: Blob,
  metadata: ScanRequest,
): Promise<ScanResult> {
  const frameDataUrl = await blobToDataUrl(frame);
  const response = (await chrome.runtime.sendMessage({
    type: MESSAGE_TYPE,
    metadata,
    frameDataUrl,
  })) as { ok: true; result: ScanResult } | { ok: false; error: string };

  if (!response?.ok) {
    throw new Error(response?.error ?? "Agent service worker request failed.");
  }
  return response.result;
}

export async function sendAsyncFrameToServiceWorker(
  frame: Blob,
  metadata: ScanRequest,
): Promise<ScanAccepted> {
  const frameDataUrl = await blobToDataUrl(frame);
  const response = (await chrome.runtime.sendMessage({
    type: ASYNC_MESSAGE_TYPE,
    metadata,
    frameDataUrl,
  })) as { ok: true; accepted: ScanAccepted } | { ok: false; error: string };

  if (!response?.ok) {
    throw new Error(response?.error ?? "Agent async service worker request failed.");
  }
  return response.accepted;
}

export async function sendProgressRequestToServiceWorker(
  scanId: string,
): Promise<ScanProgressResult> {
  const response = (await chrome.runtime.sendMessage({
    type: PROGRESS_MESSAGE_TYPE,
    scanId,
  })) as
    | { ok: true; progress: ScanProgressResult }
    | { ok: false; error: string };

  if (!response?.ok) {
    throw new Error(response?.error ?? "Agent progress request failed.");
  }
  return response.progress;
}

async function sendCorrectionToServiceWorker(
  scanId: string,
  correction: IdentityCorrectionRequest,
): Promise<ScanProgressResult> {
  const response = (await chrome.runtime.sendMessage({
    type: "FLIPRADAR_IDENTITY_CORRECTION",
    scanId,
    correction,
  })) as { ok: true; progress: ScanProgressResult } | { ok: false; error: string };
  if (!response?.ok) {
    throw new Error(response?.error ?? "Identity correction failed.");
  }
  return response.progress;
}

mountManualScanUi(document, sendFrameToServiceWorker, {
  correctionTransport: sendCorrectionToServiceWorker,
  asyncTransport: sendAsyncFrameToServiceWorker,
  progressTransport: sendProgressRequestToServiceWorker,
});
