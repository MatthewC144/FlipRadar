import type { ScanRequest, ScanResult } from "@flipradar/contracts";

import { mountManualScanUi } from "./main";

const MESSAGE_TYPE = "FLIPRADAR_MANUAL_SCAN";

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

mountManualScanUi(document, sendFrameToServiceWorker);
