import { describe, expect, it, vi } from "vitest";

import type { ScanResult } from "@flipradar/contracts";
import {
  AGENT_SCAN_URL,
  FrameCaptureError,
  LatestRequestGate,
  captureVideoFrame,
  createManualScanRequest,
  formatDecisionPanel,
  parseContemplatedBid,
  postManualScan,
  runTrustedManualScan,
  selectSingleActiveVideo,
} from "../src/main";
import {
  MANUAL_SCAN_MESSAGE,
  handleManualScanMessage,
} from "../src/service-worker";

function fakeVideo(overrides: Partial<HTMLVideoElement> = {}): HTMLVideoElement {
  return {
    paused: false,
    ended: false,
    readyState: 4,
    videoWidth: 1280,
    videoHeight: 720,
    ...overrides,
  } as HTMLVideoElement;
}

function fixtureResult(scanId = "scan-1"): ScanResult {
  return {
    scan_id: scanId,
    execution_mode: "fixture",
    status: "complete",
    candidates: [
      {
        item_id: "hw-1",
        display_name: "Fixture Hot Wheels",
        condition: "carded",
        confidence: 0.94,
      },
    ],
    evidence: [],
    timings: [],
    recognition_mode: "demo",
    recognition_adapter: "flipradar-demo-recognition-v1",
  };
}

function completeDecisionResult(scanId = "scan-1"): ScanResult {
  return {
    ...fixtureResult(scanId),
    evidence: [
      {
        evidence_kind: "sold_transaction",
        price_basis: "sold_item_price",
        amount: { amount: "40.00", currency: "USD" },
        source: "apify_community_actor",
        provider_item_ref: "sold-1",
        retrieved_at: "2026-06-30T00:00:00Z",
        identity_match: 0.95,
        provider_operation: "run-sync-get-dataset-items",
        provider_endpoint: "/v2/actors/example",
        marketplace: "ebay.com",
        sold_at: "2026-06-29T00:00:00Z",
      },
    ],
    valuation: {
      evidence_kind: "sold_transaction",
      primary_basis: "sold_item_price",
      primary_interval: {
        lower: { amount: "35.00", currency: "USD" },
        center: { amount: "40.00", currency: "USD" },
        upper: { amount: "45.00", currency: "USD" },
        sample_count: 3,
      },
      estimated_net_profit: { amount: "16.30", currency: "USD" },
      max_bid: { amount: "10.83", currency: "USD" },
      overall_confidence: 0.823,
      policy_version: "sold-transaction-v1",
      effective_parameters: {
        seller_fee_rate: "0.15",
        outbound_shipping: "6.00",
        inbound_shipping: "6.00",
        purchase_tax_rate: "0.08",
        target_profit_fixed: "10.00",
        target_profit_rate: "0.20",
        identity_match_threshold: "0.75",
      },
      not_sold_history: false,
    },
  };
}

function canvasReturning(blob: Blob | null): HTMLCanvasElement {
  return {
    width: 0,
    height: 0,
    getContext: () => ({ drawImage: vi.fn() }),
    toBlob: (callback: BlobCallback) => callback(blob),
    remove: vi.fn(),
  } as unknown as HTMLCanvasElement;
}

describe("manual scan", () => {
  it("creates only a fixture-mode manual request", () => {
    expect(
      createManualScanRequest("scan-1", "2026-06-30T00:00:00.000Z"),
    ).toEqual({
      scan_id: "scan-1",
      mode: "manual",
      execution_mode: "fixture",
      captured_at: "2026-06-30T00:00:00.000Z",
    });
    expect(
      createManualScanRequest(
        "scan-1",
        "2026-06-30T00:00:00.000Z",
        "12.50",
      ).contemplated_bid,
    ).toEqual({ amount: "12.50", currency: "USD" });
    expect(
      createManualScanRequest(
        "scan-live",
        "2026-06-30T00:00:00.000Z",
        undefined,
        "live",
      ).execution_mode,
    ).toBe("live");
  });

  it("validates contemplated bid before transport", () => {
    expect(parseContemplatedBid("")).toBeUndefined();
    expect(parseContemplatedBid("0.25")).toEqual({
      amount: "0.25",
      currency: "USD",
    });
    expect(() => parseContemplatedBid("-1")).toThrow("non-negative");
    expect(() => parseContemplatedBid("1.234")).toThrow("at most 2 decimals");
  });

  it("formats complete sold valuation with provenance and assumptions", () => {
    const panel = formatDecisionPanel(completeDecisionResult());
    expect(panel).toContain("Recent sold range: $35.00 – $45.00");
    expect(panel).toContain("Sold median: $40.00 (3 comps)");
    expect(panel).toContain("Estimated net profit: $16.30");
    expect(panel).toContain("Suggested max bid: $10.83");
    expect(panel).toContain("Overall confidence: 82%");
    expect(panel).toContain("not official eBay API");
    expect(panel).toContain("seller fee 0.15");
    expect(panel).toContain("Never auto-bids or places orders");
  });

  it("formats low-confidence valuation warnings without hiding prices", () => {
    const result: ScanResult = {
      ...completeDecisionResult(),
      warnings: [
        "Product identity confidence is below 60%; pricing was still retrieved, but valuation is high-risk and should be manually verified.",
      ],
    };

    const panel = formatDecisionPanel(result);

    expect(panel).toContain("Warnings:");
    expect(panel).toContain("below 60%");
    expect(panel).toContain("high-risk");
    expect(panel).toContain("Recent sold range: $35.00 – $45.00");
    expect(panel).toContain("Suggested max bid: $10.83");
  });

  it("formats degraded results without stale monetary values", () => {
    const degraded: ScanResult = {
      ...completeDecisionResult(),
      status: "degraded",
      valuation: null,
      error: {
        code: "INSUFFICIENT_SOLD_REFERENCES",
        message: "At least three matching sold references are required.",
        retryable: true,
      },
    };
    const panel = formatDecisionPanel(degraded);
    expect(panel).toContain("Status: degraded");
    expect(panel).toContain("INSUFFICIENT_SOLD_REFERENCES");
    expect(panel).toContain("Sold range: unavailable");
    expect(panel).toContain("Suggested max bid: unavailable");
    expect(panel).not.toContain("$35.00");
    expect(panel).not.toContain("$10.83");
  });

  it("labels a live recognition abstention without fixture provenance", () => {
    const degraded: ScanResult = {
      ...completeDecisionResult(),
      execution_mode: "live",
      recognition_mode: "live",
      status: "degraded",
      evidence: [],
      valuation: null,
      error: {
        code: "UNSUPPORTED_OR_UNRECOGNIZED_ITEM",
        message: "The recognition provider returned no usable product candidates.",
        retryable: false,
      },
    };

    const panel = formatDecisionPanel(degraded);

    expect(panel).toContain("Live recognition attempt");
    expect(panel).not.toContain("Recorded fixture");
  });

  it("suppresses results from older request generations", () => {
    const gate = new LatestRequestGate();
    const first = gate.begin();
    const second = gate.begin();
    expect(gate.isCurrent(first)).toBe(false);
    expect(gate.isCurrent(second)).toBe(true);
  });

  it("rejects an untrusted click before capture or transport", async () => {
    const fetchImpl = vi.fn();
    await expect(
      runTrustedManualScan(
        { isTrusted: false },
        { videos: [fakeVideo()], fetchImpl: fetchImpl as typeof fetch },
      ),
    ).rejects.toThrow("trusted user click");
    expect(fetchImpl).not.toHaveBeenCalled();
  });

  it("requires exactly one visible, playing, ready video", () => {
    const visible = () => true;
    expect(() => selectSingleActiveVideo([], visible)).toThrow(
      FrameCaptureError,
    );
    expect(() =>
      selectSingleActiveVideo([fakeVideo(), fakeVideo()], visible),
    ).toThrow("More than one");
    expect(() =>
      selectSingleActiveVideo([fakeVideo({ paused: true })], visible),
    ).toThrow("No visible");
    expect(selectSingleActiveVideo([fakeVideo()], visible)).toBeTruthy();
  });

  it("reports capture failure and always clears the canvas", async () => {
    const canvas = canvasReturning(null);
    await expect(
      captureVideoFrame(fakeVideo(), () => canvas),
    ).rejects.toThrow("could not be encoded");
    expect(canvas.width).toBe(0);
    expect(canvas.height).toBe(0);
    expect(canvas.remove).toHaveBeenCalledOnce();
  });

  it("posts metadata and one frame as multipart form data", async () => {
    const fetchImpl = vi.fn(async (_url: RequestInfo | URL, init?: RequestInit) => {
      const form = init?.body as FormData;
      expect(JSON.parse(String(form.get("metadata")))).toEqual({
        scan_id: "scan-1",
        mode: "manual",
        execution_mode: "fixture",
        captured_at: "2026-06-30T00:00:00.000Z",
      });
      const frame = form.get("frame");
      expect(frame).toBeInstanceOf(Blob);
      expect((frame as Blob).type).toBe("image/jpeg");
      return new Response(JSON.stringify(fixtureResult()), {
        status: 200,
        headers: { "content-type": "application/json" },
      });
    });

    await expect(
      postManualScan(new Blob(["jpeg"], { type: "image/jpeg" }), {
        fetchImpl: fetchImpl as typeof fetch,
        scanId: "scan-1",
        capturedAt: "2026-06-30T00:00:00.000Z",
      }),
    ).resolves.toMatchObject({ status: "complete", execution_mode: "fixture" });
    expect(fetchImpl).toHaveBeenCalledWith(
      AGENT_SCAN_URL,
      expect.objectContaining({ method: "POST", body: expect.any(FormData) }),
    );
  });

  it("has the service worker build the loopback multipart request", async () => {
    const fetchImpl = vi.fn(
      async (input: RequestInfo | URL, init?: RequestInit) => {
        if (String(input).startsWith("data:")) {
          return new Response(new Blob(["jpeg"], { type: "image/jpeg" }));
        }
        const form = init?.body as FormData;
        expect(JSON.parse(String(form.get("metadata"))).mode).toBe("manual");
        expect(form.get("frame")).toBeInstanceOf(Blob);
        return new Response(JSON.stringify(fixtureResult()), { status: 200 });
      },
    );

    await expect(
      handleManualScanMessage(
        {
          type: MANUAL_SCAN_MESSAGE,
          metadata: createManualScanRequest("scan-1"),
          frameDataUrl: "data:image/jpeg;base64,anBlZw==",
        },
        fetchImpl as typeof fetch,
        async () => "t".repeat(32),
      ),
    ).resolves.toMatchObject({
      ok: true,
      result: { execution_mode: "fixture" },
    });
    expect(fetchImpl).toHaveBeenCalledTimes(2);
    expect(fetchImpl).toHaveBeenLastCalledWith(
      AGENT_SCAN_URL,
      expect.objectContaining({
        headers: { "X-FlipRadar-Session": "t".repeat(32) },
      }),
    );
  });

  it("uses the explicit E2E proxy without changing production transport", async () => {
    const fetchImpl = vi.fn(
      async (_input: RequestInfo | URL, init?: RequestInit) => {
        expect(init?.headers).toEqual({ "Content-Type": "application/json" });
        const message = JSON.parse(String(init?.body));
        expect(message.frameDataUrl).toBe("data:image/jpeg;base64,anBlZw==");
        return new Response(
          JSON.stringify({ ok: true, result: fixtureResult() }),
          { status: 200 },
        );
      },
    );

    await expect(
      handleManualScanMessage(
        {
          type: MANUAL_SCAN_MESSAGE,
          metadata: createManualScanRequest("scan-1"),
          frameDataUrl: "data:image/jpeg;base64,anBlZw==",
        },
        fetchImpl as typeof fetch,
        async () => "t".repeat(32),
        "http://127.0.0.1:8877/runtime-message",
      ),
    ).resolves.toMatchObject({
      ok: true,
      result: { status: "complete" },
    });
    expect(fetchImpl).toHaveBeenCalledTimes(1);
  });

  it("fails closed when the Agent session is not paired", async () => {
    const fetchImpl = vi.fn();
    await expect(
      handleManualScanMessage(
        {
          type: MANUAL_SCAN_MESSAGE,
          metadata: createManualScanRequest("scan-1"),
          frameDataUrl: "data:image/jpeg;base64,anBlZw==",
        },
        fetchImpl as typeof fetch,
        async () => {
          throw new Error("Agent session is not paired.");
        },
      ),
    ).resolves.toEqual({
      ok: false,
      error: "Agent session is not paired.",
    });
    expect(fetchImpl).not.toHaveBeenCalled();
  });

  it("runs capture and renders fixture success through the client result", async () => {
    const fetchImpl = vi.fn(async () =>
      new Response(JSON.stringify(fixtureResult()), { status: 200 }),
    );
    const result = await runTrustedManualScan(
      { isTrusted: true },
      {
        videos: [fakeVideo()],
        visible: () => true,
        createCanvas: () =>
          canvasReturning(new Blob(["jpeg"], { type: "image/jpeg" })),
        fetchImpl: fetchImpl as typeof fetch,
        scanId: "scan-1",
      },
    );
    expect(result.candidates[0]?.display_name).toBe("Fixture Hot Wheels");
  });

  it("surfaces Agent HTTP and malformed fixture errors", async () => {
    const unavailable = vi.fn(async () => new Response("", { status: 503 }));
    await expect(
      postManualScan(new Blob(["jpeg"], { type: "image/jpeg" }), {
        fetchImpl: unavailable as typeof fetch,
        scanId: "scan-1",
      }),
    ).rejects.toThrow("503");

    const malformed = vi.fn(async () =>
      new Response(JSON.stringify({ ...fixtureResult(), execution_mode: "live" })),
    );
    await expect(
      postManualScan(new Blob(["jpeg"], { type: "image/jpeg" }), {
        fetchImpl: malformed as typeof fetch,
        scanId: "scan-1",
      }),
    ).rejects.toThrow("invalid scan result");
  });
});
