import { describe, expect, it, vi } from "vitest";

import type {
  ScanAccepted,
  ScanProgressResult,
  ScanResult,
} from "@flipradar/contracts";
import {
  AGENT_ASYNC_SCAN_URL,
  AGENT_SCAN_URL,
  FrameCaptureError,
  LatestProgressSequenceGate,
  LatestRequestGate,
  applyPanelPosition,
  captureScanFrame,
  clampPanelPosition,
  createProgressDashboardViewModel,
  createDiagnosticsPayload,
  createManualScanRequest,
  createScanDashboardViewModel,
  createScanHistoryItemViewModel,
  formatDecisionPanel,
  formatProgressPanel,
  getScanProgress,
  parseContemplatedBid,
  pollScanProgress,
  postManualScan,
  postManualScanAsync,
  runTrustedProgressiveManualScan,
  runTrustedManualScan,
  scanProgressUrl,
  selectSingleActiveVideo,
} from "../src/main";
import {
  IDENTITY_CORRECTION_MESSAGE,
  handleIdentityCorrectionMessage,
  ASYNC_MANUAL_SCAN_MESSAGE,
  MANUAL_SCAN_MESSAGE,
  SCAN_PROGRESS_MESSAGE,
  handleAsyncManualScanMessage,
  handleManualScanMessage,
  handleScanProgressMessage,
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
        thumbnail_url: "https://example.invalid/thumb.jpg",
      },
    ],
    evidence: [],
    evidence_decisions: [
      {
        evidence_id: "active-lot-1",
        accepted: false,
        relevance_score: 0.0,
        matched_anchors: [],
        missing_anchors: [],
        conflicting_fields: [],
        rejection_reasons: ["marketplace_listing_form_ineligible"],
        verifier_provider: "deterministic-evidence-relevance-v1",
        verifier_version: "deterministic-evidence-relevance-v1",
        evidence_kind: "active_listing_proxy",
        source_title: "Hot Wheels Fixture Lot of 5 Cars",
      },
    ],
    timings: [],
    candidate_verification: {
      verifier_id: "deterministic-candidate-verifier-v1",
      status: "confirmed",
      selected_candidate_index: 0,
      confidence: 0.94,
      pricing_allowed: true,
      supporting_evidence: ["Top Lens candidate passes verifier threshold."],
      conflicts: [],
      missing_evidence: [],
    },
    diagnostics: {
      provider_state: "valued",
      recognition_cache_state: "fresh_hit",
      comp_cache_state: "miss",
      ai_identity_status: "confirmed",
      ai_identity_summary: "AI identity confirmed: Fixture Hot Wheels (94%).",
      top_candidate_confidence: 0.94,
      identity_anchor_count: 3,
      candidate_count: 1,
      evidence_count: 0,
      active_evidence_count: 0,
      sold_evidence_count: 0,
      price_source: "none",
      selected_candidate_name: "Fixture Hot Wheels",
      selected_pricing_keyword: "fixture hot wheels",
      normalized_identity: "fixture hot wheels",
      identity_version: "hotwheels-identity-v1",
      pricing_query_version: "hotwheels-query-v2",
      primary_pricing_query: "hot wheels fixture hot wheels red 2021",
      required_pricing_anchors: ["Fixture Hot Wheels"],
      sold_raw_count: 20,
      sold_accepted_count: 3,
      sold_rejected_count: 17,
      sold_rejection_reasons: [
        "missing_model_anchors:ford,gt,mustang",
        "marketplace_category_or_picklist_title",
      ],
      requested_recognition_provider: "demo",
      effective_recognition_provider: "flipradar-demo-recognition-v1",
      requested_comp_provider: "fixture",
      effective_comp_provider: "flipradar-fixture-comp-v1",
      requested_verifier_provider: "openai",
      effective_verifier_provider: "deterministic-candidate-verifier-v1",
      verifier_fallback_reason:
        "OPENAI_API_KEY is not configured; deterministic verifier was used.",
      risk_flags: [],
    },
    product_identity: {
      category: "diecast",
      brand: "Hot Wheels",
      product_family: "Hot Wheels",
      casting: "Fixture Hot Wheels",
      model_name: "Fixture Hot Wheels",
      release_year: 2021,
      color: "Red",
      packaging: "Carded",
      condition: "carded",
      source_candidate_ids: ["hw-1"],
      field_confidence: {
        brand: 0.98,
        casting: 0.82,
        release_year: 0.72,
        color: 0.68,
        rarity_variant: 0.35,
      },
      uncertain_fields: ["rarity_variant"],
      normalization_provider: "deterministic-identity-normalizer-v1",
      identity_version: "hotwheels-identity-v1",
    },
    pricing_query_plan: {
      primary_query: "hot wheels fixture hot wheels red 2021",
      fallback_queries: [
        "hot wheels fixture hot wheels red",
        "hot wheels fixture hot wheels 2021",
        "hot wheels fixture hot wheels",
      ],
      required_anchors: ["Fixture Hot Wheels"],
      optional_anchors: ["Red", "2021"],
      excluded_terms: ["lot", "custom", "repaint"],
      packaging_filter: "Carded",
      condition_filter: "carded",
      query_version: "hotwheels-query-v2",
    },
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
        source_title: "Fixture Hot Wheels sold comp",
        image_url: "https://example.invalid/sold-image.jpg",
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

function progressResult(
  scanId = "scan-1",
  sequence = 1,
): ScanProgressResult {
  return {
    ...completeDecisionResult(scanId),
    state: "completed",
    sequence,
    warnings: [],
    updated_at: "2026-07-03T00:00:00Z",
  };
}

function acceptedResult(scanId = "scan-1"): ScanAccepted {
  return {
    scan_id: scanId,
    execution_mode: "fixture",
    state: "captured",
    sequence: 0,
    poll_url: `/api/v1/scans/${scanId}`,
    poll_after_ms: 100,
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

function inspectableCanvasReturning(blob: Blob | null): {
  canvas: HTMLCanvasElement;
  drawImage: ReturnType<typeof vi.fn>;
  toBlob: ReturnType<typeof vi.fn>;
} {
  const drawImage = vi.fn();
  const toBlob = vi.fn((callback: BlobCallback) => callback(blob));
  return {
    canvas: {
      width: 0,
      height: 0,
      getContext: () => ({ drawImage }),
      toBlob,
      remove: vi.fn(),
    } as unknown as HTMLCanvasElement,
    drawImage,
    toBlob,
  };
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
    expect(panel).toContain("Recognition");
    expect(panel).toContain("Sold Listings");
    expect(panel).toContain("Active Listings");
    expect(panel.indexOf("Active Listings")).toBeLessThan(
      panel.indexOf("Sold Listings"),
    );
    expect(panel).toContain("Sold range: $35.00 – $45.00");
    expect(panel).toContain("Sold median: $40.00 (3 comps)");
    expect(panel).toContain("Estimated net profit: $16.30");
    expect(panel).toContain("Final max bid: $10.83");
    expect(panel).toContain("Confidence: 82%");
    expect(panel).toContain("Active Listings\nStatus: unavailable");
    expect(panel).toContain("Candidate Verification");
    expect(panel).toContain("Pricing allowed: yes");
    expect(panel).toContain("AI / Workflow");
    expect(panel).toContain("Identity: AI identity confirmed");
    expect(panel).toContain("Cache: recognition fresh_hit; comps miss");
    expect(panel).toContain("Selected candidate: Fixture Hot Wheels");
    expect(panel).toContain("Pricing keyword: fixture hot wheels");
    expect(panel).toContain("Sold evidence gate: raw 20, accepted 3, rejected 17");
    expect(panel).toContain("Sold rejection reasons: missing_model_anchors");
    expect(panel).toContain(
      "Verifier provider: requested openai; effective deterministic-candidate-verifier-v1",
    );
    expect(panel).toContain("Verifier fallback: OPENAI_API_KEY is not configured");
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
    expect(panel).toContain("Sold range: $35.00 – $45.00");
    expect(panel).toContain("Final max bid: $10.83");
  });

  it("formats active-only proxy valuation in a separate non-sold section", () => {
    const activeOnly: ScanResult = {
      ...completeDecisionResult(),
      evidence: [
        {
          evidence_kind: "active_listing_proxy",
          price_basis: "active_asking",
          amount: { amount: "55.00", currency: "USD" },
          source: "active_provider_fixture",
          provider_item_ref: "active-1",
          retrieved_at: "2026-06-30T00:00:00Z",
          identity_match: 0.82,
          provider_operation: "active-search",
          provider_endpoint: "/active/listings",
          marketplace: "ebay.com",
        },
      ],
      valuation: {
        ...completeDecisionResult().valuation!,
        evidence_kind: "active_listing_proxy",
        primary_basis: "active_asking",
        primary_interval: {
          lower: { amount: "45.00", currency: "USD" },
          center: { amount: "52.00", currency: "USD" },
          upper: { amount: "65.00", currency: "USD" },
          sample_count: 5,
        },
        max_bid: { amount: "14.25", currency: "USD" },
        overall_confidence: 0.52,
        policy_version: "active-asking-proxy-v1",
        not_sold_history: true,
      },
    };

    const panel = formatDecisionPanel(activeOnly);

    expect(panel).toContain("Sold Listings\nStatus: unavailable");
    expect(panel).toContain("Active Listings\nStatus: available");
    expect(panel).toContain("Asking range: $45.00 – $65.00");
    expect(panel).toContain("Conservative asking proxy: $52.00 (5 listings)");
    expect(panel).toContain("Approximate max bid: $14.25");
    expect(panel).toContain("seller asking prices, not sold market value");
    expect(panel).toContain("Active listing proxy evidence");
    expect(panel).toContain("not sold history");
    expect(panel).not.toContain("Active Listings\nStatus: available\nSold range");
  });

  it("builds a sold listing dashboard view model with hero and pricing cards", () => {
    const dashboard = createScanDashboardViewModel(completeDecisionResult());

    expect(dashboard.topCandidate?.name).toBe("Fixture Hot Wheels");
    expect(dashboard.topCandidate?.confidenceLabel).toBe("High Confidence");
    expect(dashboard.topCandidate?.thumbnailUrl).toBe("https://example.invalid/thumb.jpg");
    expect(dashboard.identity?.title).toBe("Hot Wheels · Fixture Hot Wheels");
    expect(dashboard.identity?.rows).toContainEqual({
      label: "Year",
      value: "2021",
      uncertain: false,
    });
    expect(dashboard.identity?.rows).toContainEqual({
      label: "Color",
      value: "Red",
      uncertain: false,
    });
    expect(dashboard.identity?.uncertainFields).toContain("rarity_variant");
    expect(dashboard.identity?.query).toBe("hot wheels fixture hot wheels red 2021");
    expect(dashboard.rejectedComparisons).toHaveLength(1);
    expect(dashboard.rejectedComparisons[0].title).toBe(
      "Hot Wheels Fixture Lot of 5 Cars",
    );
    expect(dashboard.rejectedComparisons[0].reasons).toContain(
      "marketplace_listing_form_ineligible",
    );
    expect(dashboard.primaryImage?.url).toBe("https://example.invalid/sold-image.jpg");
    expect(dashboard.primaryImage?.sourceLabel).toBe("Sold listing image");
    expect(dashboard.sold.status).toBe("available");
    expect(dashboard.sold.mainPriceLabel).toBe("$40.00");
    expect(dashboard.sold.sampleCount).toBe(3);
    expect(dashboard.sold.confidence).toBe(0.823);
    expect(dashboard.sold.lines).toContain("Final max bid: $10.83");
    expect(dashboard.active.status).toBe("unavailable");
    expect(dashboard.provenance).toContain("Apify Community Actor");
    expect(dashboard.diagnostics?.selected_pricing_keyword).toBe("fixture hot wheels");
    expect(dashboard.diagnostics?.sold_rejected_count).toBe(17);
  });

  it("creates copyable diagnostics payload with workflow and timing details", () => {
    const dashboard = createScanDashboardViewModel({
      ...completeDecisionResult(),
      trace_summary: {
        lifecycle_phase: "terminal",
        emitted_by: "langgraph",
        state_reason: "scan_completed",
        terminal: true,
        user_visible: true,
      },
      timings: [
        {
          stage: "recognize_item",
          status: "success",
          duration_ms: 250,
        },
        {
          stage: "retrieve_comps",
          status: "success",
          duration_ms: 1200,
        },
      ],
    });

    const payload = JSON.parse(createDiagnosticsPayload(dashboard));

    expect(payload.workflow.trace_summary).toEqual({
      lifecycle_phase: "terminal",
      emitted_by: "langgraph",
      state_reason: "scan_completed",
      terminal: true,
      user_visible: true,
    });
    expect(payload.workflow.selected_pricing_keyword).toBe("fixture hot wheels");
    expect(payload.workflow.normalized_identity).toBe("fixture hot wheels");
    expect(payload.workflow.identity_version).toBe("hotwheels-identity-v1");
    expect(payload.workflow.primary_pricing_query).toBe(
      "hot wheels fixture hot wheels red 2021",
    );
    expect(payload.workflow.pricing_query_version).toBe("hotwheels-query-v2");
    expect(payload.workflow.required_pricing_anchors).toEqual(["Fixture Hot Wheels"]);
    expect(payload.evidence_decisions).toEqual([
      {
        evidence_id: "active-lot-1",
        title: "Hot Wheels Fixture Lot of 5 Cars",
        kind: "Active",
        relevance_score: 0,
        rejection_reasons: ["marketplace_listing_form_ineligible"],
        risk_flags: [],
      },
    ]);
    expect(payload.workflow.sold_raw_count).toBe(20);
    expect(payload.workflow.sold_accepted_count).toBe(3);
    expect(payload.workflow.sold_rejected_count).toBe(17);
    expect(payload.workflow.sold_rejection_reasons).toContain(
      "marketplace_category_or_picklist_title",
    );
    expect(payload.timings).toEqual([
      {
        stage: "recognize_item",
        status: "success",
        duration_ms: 250,
      },
      {
        stage: "retrieve_comps",
        status: "success",
        duration_ms: 1200,
      },
    ]);
  });

  it("posts corrected product identity for repricing", async () => {
    const fetchImpl = vi.fn(async (_url: RequestInfo | URL, init?: RequestInit) => {
      expect(String(_url)).toBe(
        "http://127.0.0.1:8765/api/v1/scans/scan-1/corrections",
      );
      expect(init?.method).toBe("POST");
      expect((init?.headers as Record<string, string>)["X-FlipRadar-Session"]).toBe(
        "session-token",
      );
      const body = JSON.parse(String(init?.body));
      expect(body.product_identity.casting).toBe("Corrected Fixture");
      return new Response(
        JSON.stringify({
          ...progressResult("scan-1", 4),
          product_identity: {
            ...fixtureResult().product_identity,
            casting: "Corrected Fixture",
            model_name: "Corrected Fixture",
          },
          pricing_query_plan: {
            ...fixtureResult().pricing_query_plan,
            primary_query: "hot wheels corrected fixture red 2021",
          },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      );
    });

    const result = await handleIdentityCorrectionMessage(
      {
        type: IDENTITY_CORRECTION_MESSAGE,
        scanId: "scan-1",
        correction: {
          product_identity: {
            ...fixtureResult().product_identity!,
            casting: "Corrected Fixture",
            model_name: "Corrected Fixture",
          },
        },
      },
      fetchImpl as typeof fetch,
      async () => "session-token",
    );
    if (!result.ok) throw new Error(result.error);
    const { progress } = result;
    expect(progress.product_identity?.casting).toBe("Corrected Fixture");
    expect(progress.pricing_query_plan?.primary_query).toBe(
      "hot wheels corrected fixture red 2021",
    );
  });

  it("refuses unpaired and mismatched corrections in the worker", async () => {
    const message = {
      type: IDENTITY_CORRECTION_MESSAGE,
      scanId: "scan-1",
      correction: { product_identity: fixtureResult().product_identity! },
    } as const;
    const fetchImpl = vi.fn(async () => Response.json(progressResult("other")));
    await expect(handleIdentityCorrectionMessage(message, fetchImpl, async () => {
      throw new Error("Agent session is not paired.");
    })).resolves.toEqual({ ok: false, error: "Agent session is not paired." });
    expect(fetchImpl).not.toHaveBeenCalled();
    await expect(handleIdentityCorrectionMessage(message, fetchImpl, async () => "session-token"))
      .resolves.toMatchObject({ ok: false, error: "Agent returned an invalid scan progress result." });
  });

  it("rejects a stale same-scan correction response for a different identity", async () => {
    const corrected = { ...fixtureResult().product_identity!, casting: "Corrected" };
    await expect(handleIdentityCorrectionMessage({
      type: IDENTITY_CORRECTION_MESSAGE,
      scanId: "scan-1",
      correction: { product_identity: corrected },
    }, async () => Response.json(progressResult()), async () => "session-token"))
      .resolves.toMatchObject({ ok: false, error: expect.stringContaining("different product identity") });
    const history = createScanHistoryItemViewModel(createProgressDashboardViewModel({
      ...progressResult(),
      product_identity: corrected,
      diagnostics: { risk_flags: ["user_identity_correction"] },
    }));
    expect(history.productName).toBe("Hot Wheels · Corrected");
    expect(history.confidence).toBeNull();
  });

  it("preserves the selected candidate over a higher-scoring taxonomy result", () => {
    const scan = completeDecisionResult();
    scan.candidates[0].confidence = 0.42;
    scan.candidates.push({ ...scan.candidates[0], item_id: "category", display_name: "All cars", confidence: 0.45 });
    expect(createScanDashboardViewModel(scan).topCandidate?.name).toBe("Fixture Hot Wheels");
    expect(createProgressDashboardViewModel({
      ...progressResult(), state: "fast_priced", candidates: scan.candidates,
    }).topCandidate?.name).toBe("Fixture Hot Wheels");
  });

  it("does not derive a proxy from raw active listings when sold valuation is primary", () => {
    const soldWithActiveEvidence: ScanResult = {
      ...completeDecisionResult(),
      evidence: [
        ...completeDecisionResult().evidence,
        ...["80.00", "90.00", "100.00", "110.00", "120.00"].map(
          (amount, index) => ({
            evidence_kind: "active_listing_proxy" as const,
            price_basis: "active_asking" as const,
            amount: { amount, currency: "USD" as const },
            source: "serper_google_shopping",
            provider_item_ref: `active-${index + 1}`,
            retrieved_at: "2026-06-30T00:00:00Z",
            identity_match: 0.7,
            provider_operation: "shopping-search",
            provider_endpoint: "https://google.serper.dev/shopping",
            marketplace: "google-shopping",
          }),
        ),
      ],
    };

    const panel = formatDecisionPanel(soldWithActiveEvidence);
    const dashboard = createScanDashboardViewModel(soldWithActiveEvidence);
    const history = createScanHistoryItemViewModel(
      dashboard,
      new Date("2026-07-05T02:31:00Z"),
    );

    expect(panel).toContain("Sold Listings\nStatus: available");
    expect(panel).toContain("Active Listings\nStatus: unavailable");
    expect(panel).not.toContain("$36.76");
    expect(dashboard.sold.status).toBe("available");
    expect(dashboard.active.status).toBe("unavailable");
    expect(dashboard.active.approximateMaxBidLabel).toBeUndefined();
    expect(history.evidenceLabel).toBe("Sold");
    expect(history.askingPriceLabel).toBe("Unavailable");
  });

  it("builds an active proxy dashboard view model with visible risk labels", () => {
    const activeOnly: ScanResult = {
      ...completeDecisionResult(),
      evidence: [
        {
          evidence_kind: "active_listing_proxy",
          price_basis: "active_asking",
          amount: { amount: "55.00", currency: "USD" },
          source: "active_provider_fixture",
          provider_item_ref: "active-1",
          retrieved_at: "2026-06-30T00:00:00Z",
          identity_match: 0.82,
          provider_operation: "active-search",
          provider_endpoint: "/active/listings",
          marketplace: "ebay.com",
          source_title: "Fixture Hot Wheels active listing",
          image_url: "https://example.invalid/active-image.jpg",
        },
      ],
      valuation: {
        ...completeDecisionResult().valuation!,
        evidence_kind: "active_listing_proxy",
        primary_basis: "active_asking",
        primary_interval: {
          lower: { amount: "45.00", currency: "USD" },
          center: { amount: "52.00", currency: "USD" },
          upper: { amount: "65.00", currency: "USD" },
          sample_count: 5,
        },
        max_bid: { amount: "14.25", currency: "USD" },
        overall_confidence: 0.52,
        policy_version: "active-asking-proxy-v1",
        not_sold_history: true,
      },
    };

    const dashboard = createScanDashboardViewModel(activeOnly);

    expect(dashboard.sold.mainPriceLabel).toBe("N/A");
    expect(dashboard.active.status).toBe("available");
    expect(dashboard.active.mainPriceLabel).toBe("$45.00 – $65.00");
    expect(dashboard.active.approximateMaxBidLabel).toBe("$14.25");
    expect(dashboard.active.warning).toContain("not sold market value");
    expect(dashboard.active.badge).toBe("Available · 5 listings");
    expect(dashboard.primaryImage?.url).toBe("https://example.invalid/active-image.jpg");
    expect(dashboard.primaryImage?.alt).toBe("Fixture Hot Wheels active listing");
    expect(dashboard.primaryImage?.sourceLabel).toBe("Active listing image");
    expect(dashboard.activeListingImages).toEqual([
      {
        evidenceId: "active-1",
        title: "Fixture Hot Wheels active listing",
        priceLabel: "$55.00",
        priceAmount: 55,
        matchLabel: "82% title match",
        identityMatch: 0.82,
        imageUrl: "https://example.invalid/active-image.jpg",
        selectedLabel:
          "Select active listing 1: Fixture Hot Wheels active listing, $55.00",
      },
    ]);
  });

  it("builds progress and history view models without parsing formatted text", () => {
    const pending = createProgressDashboardViewModel({
      ...progressResult("scan-progress", 1),
      state: "recognized",
      valuation: null,
      evidence: [],
    });

    expect(pending.status).toBe("pending");
    expect(pending.sold.mainPriceLabel).toBe("Pending");

    const history = createScanHistoryItemViewModel(
      createScanDashboardViewModel(completeDecisionResult("scan-history")),
      new Date("2026-07-05T02:31:00Z"),
    );

    expect(history.scanId).toBe("scan-history");
    expect(history.productName).toBe("Fixture Hot Wheels");
    expect(history.confidence).toBe(0.94);
    expect(history.confidenceLabel).toBe("94%");
    expect(history.evidenceLabel).toBe("Sold");
    expect(history.askingPriceLabel).toBe("Unavailable");
  });

  it("retains an approved asking reference only for a sold upgrade of the same item", () => {
    const progress = progressResult("scan-fast", 2);
    const fast = createProgressDashboardViewModel({
      ...progress,
      state: "fast_priced",
      diagnostics: { sold_lookup_status: "pending" },
      valuation: {
        ...progress.valuation!,
        evidence_kind: "active_listing_proxy",
        primary_basis: "active_asking",
        not_sold_history: true,
        overall_confidence: 0.51,
      },
    });
    expect(fast.active.conservativeProxyLabel).toBe("$40.00");
    expect(fast.sold.status).toBe("pending");
    const sold = progressResult("scan-fast", 3);
    const final = createProgressDashboardViewModel(sold, fast);
    expect(final.sold.confidence).toBe(0.823);
    expect(final.active.confidence).toBe(0.51);
    expect(final.active.approximateMaxBidLabel).toBeUndefined();
    expect(createProgressDashboardViewModel(progressResult("another", 3), fast).active.status).toBe("unavailable");
    expect(createProgressDashboardViewModel({
      ...sold, product_identity: { ...sold.product_identity!, color: "Blue" },
    }, fast).active.status).toBe("unavailable");
  });

  it.each(["disabled", "failed", "review", "unavailable"] as const)(
    "does not show a sold valuation when lookup status is %s",
    (status) => {
      const scan = { ...completeDecisionResult(), evidence: [], diagnostics: { sold_lookup_status: status } };
      const dashboard = createScanDashboardViewModel(scan);
      expect(dashboard.sold.status).toBe(status === "review" ? "warning" : status);
      expect(dashboard.sold.confidence).toBeUndefined();
      expect(formatDecisionPanel(scan)).not.toContain("$40.00");
    },
  );

  it("does not turn raw active prices into estimates while sold evidence is loading", () => {
    const fastPriced: ScanProgressResult = {
      ...progressResult("scan-fast", 2),
      state: "fast_priced",
      valuation: null,
      evidence: ["80.00", "90.00", "100.00", "110.00", "120.00"].map(
        (amount, index) => ({
          evidence_kind: "active_listing_proxy" as const,
          price_basis: "active_asking" as const,
          amount: { amount, currency: "USD" as const },
          source: "serper_google_shopping",
          provider_item_ref: `active-${index + 1}`,
          retrieved_at: "2026-07-10T00:00:00Z",
          identity_match: 0.62,
          provider_operation: "shopping",
          provider_endpoint: "/shopping",
          marketplace: "google.serper.dev/shopping",
        }),
      ),
    };

    const dashboard = createProgressDashboardViewModel(fastPriced);
    const panel = formatProgressPanel(fastPriced);

    expect(dashboard.status).toBe("pending");
    expect(dashboard.statusLabel).toBe("Pricing evidence loading");
    expect(dashboard.active.status).toBe("pending");
    expect(dashboard.active.approximateMaxBidLabel).toBeUndefined();
    expect(dashboard.sold.status).toBe("pending");
    expect(panel).not.toContain("$36.76");
    expect(panel).not.toContain("$90.00");
    const degraded = createProgressDashboardViewModel({ ...fastPriced, state: "degraded" });
    expect(degraded.active.status).toBe("unavailable");
    expect(degraded.active.approximateMaxBidLabel).toBeUndefined();
  });

  it("shows verification pending without claiming a fast estimate", () => {
    const pending: ScanProgressResult = {
      ...progressResult("scan-verify", 3),
      state: "verification_pending",
      valuation: null,
      evidence: ["80.00", "90.00", "100.00"].map((amount, index) => ({
        evidence_kind: "active_listing_proxy" as const,
        price_basis: "active_asking" as const,
        amount: { amount, currency: "USD" as const },
        source: "serper_google_shopping",
        provider_item_ref: `active-${index + 1}`,
        retrieved_at: "2026-07-10T00:00:00Z",
        identity_match: 0.62,
        provider_operation: "shopping",
        provider_endpoint: "/shopping",
        marketplace: "google.serper.dev/shopping",
      })),
    };

    const dashboard = createProgressDashboardViewModel(pending);
    const panel = formatProgressPanel(pending);

    expect(dashboard.status).toBe("pending");
    expect(dashboard.statusLabel).toBe(
      "Checking exact version",
    );
    expect(dashboard.sold.status).toBe("pending");
    expect(panel).toContain("Progress: verification_pending (sequence 3)");
    expect(panel).toContain("Sold Listings\nStatus: pending");
  });

  it("formats degraded results without stale monetary values", () => {
    const degraded: ScanResult = {
      ...completeDecisionResult(),
      status: "degraded",
      evidence: [],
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
    expect(panel).toContain("Final max bid: unavailable");
    expect(panel).toContain("Active Listings\nStatus: unavailable");
    expect(panel).not.toContain("$35.00");
    expect(panel).not.toContain("$10.83");
  });

  it("shows retrieved sold evidence separately when sold valuation is not eligible", () => {
    const degradedWithSoldEvidence: ScanResult = {
      ...completeDecisionResult(),
      status: "degraded",
      valuation: null,
      evidence: ["3.50", "4.99", "4.60", "10.99"].map((amount, index) => ({
        evidence_kind: "sold_transaction" as const,
        price_basis: "sold_item_price" as const,
        amount: { amount, currency: "USD" as const },
        source: "apify_memo23_actor",
        provider_item_ref: `sold-${index + 1}`,
        retrieved_at: "2026-07-10T00:00:00Z",
        identity_match: [0.91, 0.82, 0.8, 0.63][index],
        provider_operation: "run-sync-get-dataset-items",
        provider_endpoint: "/v2/actors/memo23",
        marketplace: "ebay.com",
        sold_at: "2026-07-03T00:00:00Z",
        source_title: `Sold comp ${index + 1}`,
      })),
      error: {
        code: "INSUFFICIENT_SOLD_REFERENCES",
        message: "At least three matching sold references are required.",
        retryable: false,
      },
    };

    const dashboard = createScanDashboardViewModel(degradedWithSoldEvidence);
    const panel = formatDecisionPanel(degradedWithSoldEvidence);

    expect(dashboard.status).toBe("degraded");
    expect(dashboard.sold.status).toBe("warning");
    expect(dashboard.sold.badge).toContain("4 retrieved");
    expect(dashboard.sold.mainPriceLabel).toBe("Needs review");
    expect(panel).toContain("Sold Listings\nStatus: warning");
    expect(panel).not.toContain("$");
    const payload = JSON.parse(createDiagnosticsPayload(dashboard));
    expect(payload.sold.representative_price).toBeNull();
    expect(payload.sold.sold_range).toBeNull();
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

  it("guards stale progressive snapshots by scan id and sequence", () => {
    const gate = new LatestProgressSequenceGate();

    expect(gate.accept({ scan_id: "scan-1", sequence: 1 })).toBe(true);
    expect(gate.accept({ scan_id: "scan-1", sequence: 3 })).toBe(true);
    expect(gate.accept({ scan_id: "scan-1", sequence: 3 })).toBe(false);
    expect(gate.accept({ scan_id: "scan-1", sequence: 2 })).toBe(false);
    expect(gate.accept({ scan_id: "scan-2", sequence: 1 })).toBe(true);
  });

  it("clamps and applies floating dashboard positions inside the viewport", () => {
    expect(
      clampPanelPosition(
        { left: -120, top: 999 },
        { width: 100, height: 80 },
        { width: 320, height: 240 },
      ),
    ).toEqual({ left: 12, top: 148 });

    const panel = {
      style: { left: "", top: "", right: "", bottom: "" },
    } as unknown as HTMLElement;
    applyPanelPosition(panel, { left: 28.4, top: 42.6 });

    expect(panel.style.left).toBe("28px");
    expect(panel.style.top).toBe("43px");
    expect(panel.style.right).toBe("auto");
    expect(panel.style.bottom).toBe("auto");
  });

  it("formats nonterminal progressive snapshots with pending valuation sections", () => {
    const progress: ScanProgressResult = {
      ...progressResult("scan-progress", 1),
      state: "recognized",
      valuation: null,
      evidence: [],
    };

    const panel = formatProgressPanel(progress);

    expect(panel).toContain("Progress: recognized (sequence 1)");
    expect(panel).toContain("Fixture Hot Wheels");
    expect(panel).toContain("Sold Listings\nStatus: pending");
    expect(panel).toContain("Sold range: pending");
    expect(panel).toContain("Active Listings\nStatus: pending");
    expect(panel).toContain("Approximate max bid: pending");
    expect(panel).toContain("AI / Workflow");
    expect(panel).toContain("Never auto-bids or places orders");
  });

  it("polls progressive scan snapshots until a terminal result", async () => {
    const recognized: ScanProgressResult = {
      ...progressResult("scan-1", 1),
      state: "recognized",
      valuation: null,
      evidence: [],
    };
    const completed = progressResult("scan-1", 2);
    const progressTransport = vi
      .fn()
      .mockResolvedValueOnce(recognized)
      .mockResolvedValueOnce(completed);
    const wait = vi.fn(async () => undefined);
    const updates: ScanProgressResult[] = [];

    await expect(
      pollScanProgress(acceptedResult("scan-1"), {
        progressTransport,
        wait,
        onProgress: (progress) => updates.push(progress),
      }),
    ).resolves.toMatchObject({ state: "completed", sequence: 2 });

    expect(progressTransport).toHaveBeenCalledTimes(2);
    expect(wait).toHaveBeenCalledWith(100);
    expect(updates.map((update) => update.state)).toEqual([
      "recognized",
      "completed",
    ]);
  });

  it("ignores progressive snapshots for a different scan id", async () => {
    const wrongScan = progressResult("scan-a", 2);
    const rightScan = progressResult("scan-b", 2);
    const progressTransport = vi
      .fn()
      .mockResolvedValueOnce(wrongScan)
      .mockResolvedValueOnce(rightScan);
    const updates: ScanProgressResult[] = [];

    await expect(
      pollScanProgress(acceptedResult("scan-b"), {
        progressTransport,
        wait: vi.fn(async () => undefined),
        onProgress: (progress) => updates.push(progress),
      }),
    ).resolves.toMatchObject({ scan_id: "scan-b", state: "completed" });

    expect(progressTransport).toHaveBeenCalledTimes(2);
    expect(updates.map((update) => update.scan_id)).toEqual(["scan-b"]);
  });

  it("ignores stale trace flags and uses the workflow state for termination", async () => {
    const fastWithStaleTrace: ScanProgressResult = {
      ...progressResult("scan-trace", 2),
      state: "fast_priced",
      trace_summary: {
        lifecycle_phase: "pricing",
        emitted_by: "langgraph",
        state_reason: "fast_price_ready",
        terminal: true,
        user_visible: true,
      },
    };
    const traceTerminal: ScanProgressResult = {
      ...progressResult("scan-trace", 3),
      trace_summary: {
        lifecycle_phase: "terminal",
        emitted_by: "late_sold_refresh",
        state_reason: "late_sold_completed",
        terminal: false,
        user_visible: true,
        parent_sequence: 2,
      },
    };
    const progressTransport = vi
      .fn()
      .mockResolvedValueOnce(fastWithStaleTrace)
      .mockResolvedValueOnce(traceTerminal);

    await expect(
      pollScanProgress(acceptedResult("scan-trace"), {
        progressTransport,
        wait: vi.fn(async () => undefined),
      }),
    ).resolves.toMatchObject({ sequence: 3 });

    expect(progressTransport).toHaveBeenCalledTimes(2);
  });

  it("keeps polling through verification pending until verified", async () => {
    const fastPriced: ScanProgressResult = {
      ...progressResult("scan-verify", 2),
      state: "fast_priced",
    };
    const pending: ScanProgressResult = {
      ...progressResult("scan-verify", 3),
      state: "verification_pending",
    };
    const verified: ScanProgressResult = {
      ...progressResult("scan-verify", 4),
      state: "verified",
    };
    const progressTransport = vi
      .fn()
      .mockResolvedValueOnce(fastPriced)
      .mockResolvedValueOnce(pending)
      .mockResolvedValueOnce(verified);
    const updates: ScanProgressResult[] = [];

    await expect(
      pollScanProgress(acceptedResult("scan-verify"), {
        progressTransport,
        wait: vi.fn(async () => undefined),
        onProgress: (progress) => updates.push(progress),
      }),
    ).resolves.toMatchObject({ state: "verified", sequence: 4 });

    expect(updates.map((update) => update.state)).toEqual([
      "fast_priced",
      "verification_pending",
      "verified",
    ]);
  });

  it("keeps polling through repricing until verified", async () => {
    const pending: ScanProgressResult = {
      ...progressResult("scan-reprice", 3),
      state: "verification_pending",
    };
    const repricing: ScanProgressResult = {
      ...progressResult("scan-reprice", 4),
      state: "repricing",
    };
    const verified: ScanProgressResult = {
      ...progressResult("scan-reprice", 6),
      state: "verified",
    };
    const progressTransport = vi
      .fn()
      .mockResolvedValueOnce(pending)
      .mockResolvedValueOnce(repricing)
      .mockResolvedValueOnce(verified);
    const updates: ScanProgressResult[] = [];

    await expect(
      pollScanProgress(acceptedResult("scan-reprice"), {
        progressTransport,
        wait: vi.fn(async () => undefined),
        onProgress: (progress) => updates.push(progress),
      }),
    ).resolves.toMatchObject({ state: "verified", sequence: 6 });

    expect(updates.map((update) => update.state)).toEqual([
      "verification_pending",
      "repricing",
      "verified",
    ]);
    expect(createProgressDashboardViewModel(repricing).statusLabel).toBe(
      "Verified candidate · repricing",
    );
  });

  it("bounds polling even when a progress request never settles", async () => {
    vi.useFakeTimers();
    try {
      const poll = pollScanProgress(acceptedResult(), {
        progressTransport: () => new Promise(() => {}),
      });
      const check = expect(poll).rejects.toThrow("did not complete in time");
      await vi.advanceTimersByTimeAsync(120_000);
      await check;
      expect(vi.getTimerCount()).toBe(0);
    } finally {
      vi.useRealTimers();
    }
  });

  it("stops dispatching polls after the view switches to a different scan", async () => {
    const transport = vi.fn(async () => ({ ...progressResult(), state: "captured" as const }));
    const gate = new LatestRequestGate();
    const generation = gate.begin();
    await expect(pollScanProgress(acceptedResult(), {
      progressTransport: transport,
      isCurrent: () => gate.isCurrent(generation),
      wait: async () => { gate.begin(); },
    })).rejects.toThrow("superseded");
    expect(transport).toHaveBeenCalledTimes(1);
  });

  it("keeps polling long enough for live provider timeout degradation", async () => {
    const captured: ScanProgressResult = {
      ...progressResult("scan-slow", 0),
      state: "captured",
      valuation: null,
      evidence: [],
    };
    const degraded: ScanProgressResult = {
      ...progressResult("scan-slow", 1),
      state: "degraded",
      valuation: null,
      evidence: [],
      error: {
        code: "RECOGNITION_TIMEOUT",
        message: "The recognition provider could not identify this frame.",
        retryable: true,
      },
    };
    const progressTransport = vi.fn(async () =>
      progressTransport.mock.calls.length < 90 ? captured : degraded,
    );
    const wait = vi.fn(async () => undefined);

    await expect(
      pollScanProgress(acceptedResult("scan-slow"), {
        progressTransport,
        wait,
      }),
    ).resolves.toMatchObject({
      state: "degraded",
      error: { code: "RECOGNITION_TIMEOUT" },
    });

    expect(progressTransport).toHaveBeenCalledTimes(90);
  });

  it("runs trusted progressive manual scan through async transport and polling", async () => {
    const updates: Array<"accepted" | string> = [];
    const asyncTransport = vi.fn(async (frame: Blob, metadata) => {
      expect(frame.type).toBe("image/jpeg");
      expect(metadata.scan_id).toBe("scan-1");
      return acceptedResult(metadata.scan_id);
    });
    const progressTransport = vi.fn(async () => progressResult("scan-1", 2));

    await expect(
      runTrustedProgressiveManualScan(
        { isTrusted: true },
        {
          videos: [fakeVideo()],
          visible: () => true,
          createCanvas: () =>
            canvasReturning(new Blob(["jpeg"], { type: "image/jpeg" })),
          asyncTransport,
          progressTransport,
          scanId: "scan-1",
          wait: vi.fn(async () => undefined),
          onUpdate: (update) => {
            if (update.accepted) {
              updates.push("accepted");
            }
            if (update.progress) {
              updates.push(update.progress.state);
            }
          },
        },
      ),
    ).resolves.toMatchObject({ state: "completed", sequence: 2 });

    expect(asyncTransport).toHaveBeenCalledOnce();
    expect(progressTransport).toHaveBeenCalledWith("scan-1");
    expect(updates).toEqual(["accepted", "completed"]);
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
      captureScanFrame(fakeVideo(), () => canvas),
    ).rejects.toThrow("could not be encoded");
    expect(canvas.width).toBe(0);
    expect(canvas.height).toBe(0);
    expect(canvas.remove).toHaveBeenCalledOnce();
  });

  it("captures the full frame and downsizes it before backend subject crop", async () => {
    const blob = new Blob(["jpeg"], { type: "image/jpeg" });
    const fixture = inspectableCanvasReturning(blob);

    await expect(
      captureScanFrame(
        fakeVideo({ videoWidth: 1920, videoHeight: 1080 }),
        () => fixture.canvas,
      ),
    ).resolves.toMatchObject({
      lensFrame: blob,
      previewFrame: blob,
      cropDecision: {
        strategy: "backend_subject_crop_v1",
        crop: {
          x: 0,
          y: 0,
          width: 1920,
          height: 1080,
        },
      },
    });

    expect(fixture.drawImage).toHaveBeenCalledWith(
      expect.anything(),
      0,
      0,
      1920,
      1080,
      0,
      0,
      960,
      540,
    );
    expect(fixture.toBlob).toHaveBeenCalledWith(
      expect.any(Function),
      "image/jpeg",
      0.9,
    );
    expect(fixture.canvas.width).toBe(0);
    expect(fixture.canvas.height).toBe(0);
  });

  it("uploads the full frame so backend subject crop owns Lens cropping", async () => {
    const frameBlob = new Blob(["frame"], { type: "image/jpeg" });
    const canvases = [canvasReturning(frameBlob)];

    const captured = await captureScanFrame(
      fakeVideo({ videoWidth: 1920, videoHeight: 1080 }),
      () => canvases.shift() ?? canvasReturning(null),
    );

    expect(captured.lensFrame).toBe(frameBlob);
    expect(captured.previewFrame).toBe(frameBlob);
    expect(captured.cropDecision.strategy).toBe("backend_subject_crop_v1");
    expect(captured.cropDecision.crop).toEqual({
      x: 0,
      y: 0,
      width: 1920,
      height: 1080,
    });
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

  it("posts async metadata and one frame then validates acceptance", async () => {
    const fetchImpl = vi.fn(async (_url: RequestInfo | URL, init?: RequestInit) => {
      const form = init?.body as FormData;
      expect(JSON.parse(String(form.get("metadata")))).toEqual({
        scan_id: "scan-1",
        mode: "manual",
        execution_mode: "fixture",
        captured_at: "2026-06-30T00:00:00.000Z",
      });
      expect(form.get("frame")).toBeInstanceOf(Blob);
      expect(init?.headers).toEqual({
        "X-FlipRadar-Session": "t".repeat(32),
      });
      return new Response(JSON.stringify(acceptedResult()), {
        status: 200,
        headers: { "content-type": "application/json" },
      });
    });

    await expect(
      postManualScanAsync(new Blob(["jpeg"], { type: "image/jpeg" }), {
        fetchImpl: fetchImpl as typeof fetch,
        scanId: "scan-1",
        capturedAt: "2026-06-30T00:00:00.000Z",
        sessionToken: "t".repeat(32),
      }),
    ).resolves.toMatchObject({ state: "captured", sequence: 0 });
    expect(fetchImpl).toHaveBeenCalledWith(
      AGENT_ASYNC_SCAN_URL,
      expect.objectContaining({ method: "POST", body: expect.any(FormData) }),
    );
  });

  it("rejects malformed async scan acceptance", async () => {
    const malformed = vi.fn(async () =>
      new Response(JSON.stringify({ ...acceptedResult(), scan_id: "other" })),
    );

    await expect(
      postManualScanAsync(new Blob(["jpeg"], { type: "image/jpeg" }), {
        fetchImpl: malformed as typeof fetch,
        scanId: "scan-1",
      }),
    ).rejects.toThrow("invalid async scan acceptance");
  });

  it("fetches scan progress with session header and validates the snapshot", async () => {
    const fetchImpl = vi.fn(async (url: RequestInfo | URL, init?: RequestInit) => {
      expect(String(url)).toBe(`${AGENT_SCAN_URL}/scan-1`);
      expect(init).toEqual({
        method: "GET",
        headers: { "X-FlipRadar-Session": "t".repeat(32) },
      });
      return new Response(JSON.stringify(progressResult()), {
        status: 200,
        headers: { "content-type": "application/json" },
      });
    });

    await expect(
      getScanProgress("scan-1", {
        fetchImpl: fetchImpl as typeof fetch,
        sessionToken: "t".repeat(32),
      }),
    ).resolves.toMatchObject({ state: "completed", sequence: 1 });
  });

  it("encodes scan progress URLs and rejects malformed progress", async () => {
    expect(scanProgressUrl("scan/with space")).toBe(
      `${AGENT_SCAN_URL}/scan%2Fwith%20space`,
    );

    const malformed = vi.fn(async () =>
      new Response(JSON.stringify({ ...progressResult(), scan_id: "other" })),
    );
    await expect(
      getScanProgress("scan-1", { fetchImpl: malformed as typeof fetch }),
    ).rejects.toThrow("invalid scan progress result");

    const unavailable = vi.fn(async () => new Response("", { status: 404 }));
    await expect(
      getScanProgress("scan-1", { fetchImpl: unavailable as typeof fetch }),
    ).rejects.toThrow("404");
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

  it("has the service worker build the async loopback multipart request", async () => {
    const fetchImpl = vi.fn(
      async (input: RequestInfo | URL, init?: RequestInit) => {
        if (String(input).startsWith("data:")) {
          return new Response(new Blob(["jpeg"], { type: "image/jpeg" }));
        }
        const form = init?.body as FormData;
        expect(String(input)).toBe(AGENT_ASYNC_SCAN_URL);
        expect(JSON.parse(String(form.get("metadata"))).mode).toBe("manual");
        expect(form.get("frame")).toBeInstanceOf(Blob);
        return new Response(JSON.stringify(acceptedResult()), { status: 200 });
      },
    );

    await expect(
      handleAsyncManualScanMessage(
        {
          type: ASYNC_MANUAL_SCAN_MESSAGE,
          metadata: createManualScanRequest("scan-1"),
          frameDataUrl: "data:image/jpeg;base64,anBlZw==",
        },
        fetchImpl as typeof fetch,
        async () => "t".repeat(32),
      ),
    ).resolves.toMatchObject({
      ok: true,
      accepted: { state: "captured", sequence: 0 },
    });
    expect(fetchImpl).toHaveBeenCalledTimes(2);
    expect(fetchImpl).toHaveBeenLastCalledWith(
      AGENT_ASYNC_SCAN_URL,
      expect.objectContaining({
        headers: { "X-FlipRadar-Session": "t".repeat(32) },
      }),
    );
  });

  it("fails closed for malformed service worker async acceptance", async () => {
    const malformed = vi.fn(
      async (input: RequestInfo | URL) =>
        String(input).startsWith("data:")
          ? new Response(new Blob(["jpeg"], { type: "image/jpeg" }))
          : new Response(JSON.stringify({ ...acceptedResult(), scan_id: "other" })),
    );

    await expect(
      handleAsyncManualScanMessage(
        {
          type: ASYNC_MANUAL_SCAN_MESSAGE,
          metadata: createManualScanRequest("scan-1"),
          frameDataUrl: "data:image/jpeg;base64,anBlZw==",
        },
        malformed as typeof fetch,
        async () => "t".repeat(32),
      ),
    ).resolves.toEqual({
      ok: false,
      error: "Agent returned an invalid async scan acceptance.",
    });
  });

  it("has the service worker poll scan progress with the paired session", async () => {
    const fetchImpl = vi.fn(
      async (input: RequestInfo | URL, init?: RequestInit) => {
        expect(String(input)).toBe(`${AGENT_SCAN_URL}/scan-1`);
        expect(init).toEqual({
          method: "GET",
          signal: expect.any(AbortSignal),
          headers: { "X-FlipRadar-Session": "t".repeat(32) },
        });
        return new Response(JSON.stringify(progressResult()), { status: 200 });
      },
    );

    await expect(
      handleScanProgressMessage(
        { type: SCAN_PROGRESS_MESSAGE, scanId: "scan-1" },
        fetchImpl as typeof fetch,
        async () => "t".repeat(32),
      ),
    ).resolves.toMatchObject({
      ok: true,
      progress: { state: "completed", sequence: 1 },
    });
  });

  it("fails closed for unpaired or malformed service worker progress polling", async () => {
    const fetchImpl = vi.fn();
    await expect(
      handleScanProgressMessage(
        { type: SCAN_PROGRESS_MESSAGE, scanId: "scan-1" },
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

    const malformed = vi.fn(async () =>
      new Response(JSON.stringify({ ...progressResult(), scan_id: "other" })),
    );
    await expect(
      handleScanProgressMessage(
        { type: SCAN_PROGRESS_MESSAGE, scanId: "scan-1" },
        malformed as typeof fetch,
        async () => "t".repeat(32),
      ),
    ).resolves.toEqual({
      ok: false,
      error: "Agent returned an invalid scan progress result.",
    });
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
