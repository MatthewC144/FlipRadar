# FlipRadar MVP Platform Foundation — MVP Brief

> Mode: **Lean Industrial / MVP Mode**  
> Status: **Planning baseline**  
> Created: 2026-07-19  
> Source: `AGENTS.md`, `.ai-rules/*`, `docs/prd-flipradar-reliability-product-improvement.md`, `docs/Performance_Optimization_RFC.md`, current repo scan, and steering-level stack audit.

## 1. Product goal

FlipRadar is still an MVP, but the codebase has moved beyond a single proof-of-concept path. The next product goal is to turn the current Chrome extension + local agent implementation into a reliable, inspectable, and extensible MVP platform for live Whatnot decision support.

The platform foundation must preserve the fast user journey:

```text
manual frame capture
→ visual candidate recognition
→ active asking estimate first
→ late sold evidence refresh
→ deterministic valuation and risk display
```

while reducing the current failure modes:

- sold listing evidence is often semantically wrong even when the provider returns data;
- scan/debug logs are useful but not yet structured as a product diagnostic trail;
- AI verifier abstractions exist but should be formalized around identity/query/evidence, not final pricing arithmetic;
- older PoC steering language can mislead future agents about the current stack.

## 2. MVP platform scope

This foundation phase includes:

- Current baseline steering refresh for `.ai-rules/product.md`, `.ai-rules/tech.md`, and `.ai-rules/structure.md`.
- Sold evidence reliability improvements:
  - canonical comp query builder;
  - identity anchor preservation;
  - listing inclusion/exclusion rules;
  - accepted/rejected sold evidence logging;
  - regression fixtures for noisy Apify/eBay sold results.
- Scan diagnostics foundation:
  - scan trace id;
  - provider/stage timing summaries;
  - selected candidate and pricing keyword;
  - active/sold provider raw summary;
  - evidence inclusion and rejection reasons;
  - UI-copyable diagnostics payload.
- AI verifier provider abstraction:
  - `disabled`;
  - deterministic/local;
  - Fandom/helper;
  - future OpenAI/multimodal provider.
- Job lifecycle hardening:
  - state machine documentation;
  - retry/cancellation policy;
  - SQLite/in-memory responsibility split;
  - stale-while-revalidate behavior as an explicit product contract.
- Frontend information architecture stabilization:
  - active listings as the primary fast decision card;
  - sold verification as a late-refresh/secondary card;
  - captured frame and candidates as always-visible context;
  - diagnostics collapsed away from the main decision region.
- Minimal eval/CI foundation for the MVP:
  - contract drift;
  - extension build/typecheck/test;
  - agent unit tests;
  - sold relevance regression fixtures;
  - optional live provider smoke checks kept out of required CI.

## 3. Out-of-scope / deferred scope

This phase does not include:

- Full production deployment, hosted backend, Redis, Kafka, Kubernetes, or distributed queues.
- Provider race as the default strategy; cost and latency tradeoffs remain deferred.
- New paid provider expansion unless it directly supports the selected baseline.
- Automatic bidding, automatic checkout, Whatnot transaction tools, or pre-bid DOM scraping.
- Inventory, P&L tracking, listing automation, or seller tooling.
- Full catalog construction; the product must remain able to scan highly varied Hot Wheels items.
- OpenAI or other paid multimodal verifier as a required dependency before the abstraction is ready.
- Treating active listing asking prices as sold market value.
- Treating AI output as the final valuation formula.

## 4. Core user flows

### Flow A — Fast estimate first

1. User clicks `Scan`.
2. Extension captures the current frame.
3. Agent runs visual recognition and returns candidates.
4. Agent queries active asking provider with the best canonical query.
5. UI displays the first usable active estimate quickly.
6. Sold evidence refresh continues in the background when configured.
7. UI updates sold verification if enough relevant sold evidence is accepted.

### Flow B — Noisy sold evidence

1. Sold provider returns raw items.
2. Adapter normalizes candidate/listing fields.
3. Relevance gate evaluates each listing against identity anchors and disqualifying patterns.
4. Accepted listings can influence sold valuation.
5. Rejected listings are preserved in diagnostics with reasons but do not pollute valuation.

### Flow C — Low identity confidence

1. Recognition returns a low-confidence candidate.
2. Pricing is still attempted; low confidence alone must not block pricing.
3. UI shows high-risk language and candidate alternatives.
4. Optional verifier may refine identity in the background.
5. If verifier materially changes the pricing identity, repricing may run.

### Flow D — Debuggable failure

1. Any provider or stage can fail, timeout, or return insufficient data.
2. User sees a degraded product message.
3. Diagnostics expose the precise failed stage, request keyword, timing, provider, result counts, and evidence rejection reasons.
4. Logs never expose API keys, session tokens, or unbounded sensitive frame data.

## 5. System architecture

```text
Chrome MV3 Extension
  ├─ frame capture
  ├─ active-first result panel
  ├─ sold verification section
  ├─ history
  └─ diagnostics copy
          │
          ▼
FastAPI Local Agent
  ├─ ScanService
  │   ├─ shared sync/async orchestration
  │   ├─ job/progress repository
  │   └─ late sold refresh
  ├─ LangGraph workflow
  │   ├─ recognize_item
  │   ├─ retrieve_comps
  │   └─ calculate_valuation
  ├─ RecognitionPort
  │   └─ Serper Lens primary live adapter
  ├─ CompProviderPort
  │   ├─ Serper Shopping active asking adapter
  │   └─ Apify sold listing adapter
  ├─ VerifierPort
  │   ├─ deterministic/local
  │   ├─ Fandom/helper
  │   └─ future OpenAI provider
  ├─ deterministic valuation policy
  └─ SQLite cache/persistence/diagnostics
```

## 6. Frontend / backend boundaries

### Frontend owns

- Chrome/Whatnot integration and frame capture.
- User-triggered scan state.
- Captured frame preview and candidate display.
- Active-first pricing layout.
- Sold verification/late-refresh layout.
- History panel and diagnostics copy affordance.

Frontend must not own:

- provider secrets;
- recognition provider calls;
- Apify/Serper calls;
- valuation arithmetic;
- automatic bidding or checkout.

### Backend owns

- Session-protected local API boundary.
- Scan lifecycle and progress states.
- Recognition, active pricing, sold pricing, verifier, cache, and valuation orchestration.
- Canonical query construction and evidence relevance filtering.
- Provider timing, diagnostics, and local persistence.
- Deterministic valuation and risk/provenance semantics.

Backend must not own:

- Whatnot DOM mutation or user transaction actions;
- storing provider secrets in source-controlled files;
- presenting active asking prices as sold transactions.

## 7. Tech stack assumptions

| Area | Current MVP baseline |
|---|---|
| Monorepo | pnpm workspace-style root scripts |
| Extension | Chrome MV3, TypeScript, Vite, vanilla Shadow DOM |
| Contracts | JSON Schema → generated TypeScript/Python contracts |
| Agent | Python 3.12, FastAPI, Pydantic, HTTPX |
| Workflow | LangGraph via `ScanService` |
| Recognition | Serper Lens primary live path; SerpApi/PicImageSearch as replaceable adapters |
| Active pricing | Serper Shopping primary active asking provider |
| Sold pricing | Apify sold listing actor adapters, late refresh, cacheable |
| Persistence | SQLite local DB behind feature flags/env |
| Debugging | NDJSON debug captures plus SQLite provider timings |
| Valuation | deterministic sold-first / active-proxy-aware policy |
| Tests | Vitest, TypeScript typecheck, Python unittest, contract drift tests |

## 8. Data model focus

This phase should not invent a large domain database. The important MVP data contracts are:

- `ScanProgressResult`
- `Candidate`
- `PriceEvidence`
- `ValuationResult`
- `WorkflowDiagnostics`
- provider timing rows
- provider run rows
- recognition/comp cache entries
- evidence relevance evaluation fixtures

New or refined diagnostic fields should prefer contracts first when they affect Extension/Agent boundaries. Local-only debug additions can remain NDJSON/SQLite-only until they are proven useful.

## 9. API contracts

Existing API routes remain:

- `GET /api/v1/health`
- `POST /api/v1/scans`
- async/progressive scan progress routes already backed by `ScanService`
- frame staging routes for provider image URL access

Contract changes should be additive and focused on:

- diagnostics summary;
- active/sold evidence counts;
- selected pricing keyword;
- evidence rejection summaries;
- cache/provider state.

Do not make the first result wait for optional verifier or sold late-refresh completion.

## 10. Error handling

Errors should preserve partial value:

- Recognition no-candidate: show no usable product candidate and skip pricing.
- Low-confidence recognition: still attempt pricing and show risk warning.
- Active provider failure: show recognition and attempt sold if configured.
- Sold provider failure: preserve active estimate.
- Sold evidence rejected: show insufficient relevant sold evidence, not provider failure.
- Verifier timeout/failure: preserve fast estimate.
- Cache stale hit: show stale risk/provenance and refresh in background where appropriate.

## 11. Basic security notes

- API keys remain server-side environment variables.
- Extension must only use the paired local agent session token.
- Debug payloads must redact token-like fields.
- Frame staging URLs must remain high-entropy, short-lived, and local/debug-oriented.
- No automatic bidding, checkout, or transaction endpoint may be introduced.
- Provider payload logging should remain opt-in and bounded.

Formal security review is deferred unless this phase changes authentication, public networking, frame retention, or transaction boundaries.

## 12. Testing strategy

Required for this foundation phase:

- contract generation drift check;
- extension typecheck/build/unit tests;
- agent unit tests;
- sold evidence relevance tests using known noisy fixtures;
- canonical query builder tests;
- diagnostic serialization tests;
- scan sync/async parity tests where contracts are affected.

Deferred but tracked:

- larger golden frame dataset;
- browser E2E matrix;
- provider live smoke in scheduled/manual workflow;
- confidence calibration report.

## 13. Implementation tasks

### P0 — Foundation alignment

- [x] 1. Update `.ai-rules/*` to clearly mark the 2026-07-19 MVP platform baseline. _(doc_curator / steering_architect)_
- [x] 2. Create this `specs/mvp-platform-foundation/mvp-brief.md` and make it the planning entrypoint for platform work. _(strategic_planner)_

### P0 — Sold evidence reliability

- [x] 3. Add canonical query builder tests for Hot Wheels titles with year, casting, series, Treasure Hunt/Super Treasure Hunt, color, and packaging anchors. _(backend)_
- [x] 4. Add sold listing relevance gate with accepted/rejected reasons and no valuation pollution from rejected items. _(backend)_
- [x] 5. Add regression fixtures from recent wrong sold examples: Mustang/Plymouth GTX pollution, broad Mainlines lists, Custom '62 Chevy variant/outlier pollution. _(backend / qa)_
- [x] 6. Surface sold evidence rejection summaries in diagnostics. _(backend / frontend)_

### P0 — Diagnostics foundation

- [x] 7. Define a compact scan diagnostics summary contract or local debug schema. _(backend / contracts)_
- [x] 8. Log selected candidate, canonical pricing keyword, provider result counts, accepted/rejected evidence counts, rejection reasons, and timings. _(backend)_
- [x] 9. Add UI copy diagnostics action that does not crowd the main decision panel. _(frontend)_

### P1 — AI verifier abstraction

- [x] 10. Formalize `FLIPRADAR_VERIFIER_PROVIDER` values and fallback semantics. _(backend)_
- [x] 11. Keep verifier non-blocking for first estimate; use it for identity/query/evidence refinement. _(backend)_
- [x] 12. Add test doubles for future OpenAI verifier without requiring an OpenAI API key. _(backend / qa)_

### P1 — Job lifecycle and UX stabilization

- [x] 13. Document scan state machine and late-refresh behavior. _(doc_curator / backend)_
- [x] 14. Confirm SQLite/in-memory progress ownership and restart behavior. _(backend / qa)_
- [x] 15. Stabilize active-first / sold-late UI sections and compact history layout. _(frontend)_

### P1 — Eval and CI

- [x] 16. Promote sold relevance fixtures into a repeatable eval/test target. _(qa / backend)_
- [x] 17. Add a minimal local verification checklist for `pnpm test`, contracts check, and agent tests. _(qa / doc_curator)_
- [x] 18. Track optional live provider smoke separately from required CI to avoid API cost/flakiness. _(qa / doc_curator)_

## 14. Immediate next execution recommendation

The MVP platform foundation checklist is complete. Next recommended optimization slice: make the AI layer more explicit by splitting verifier responsibilities into identity normalization, evidence relevance verification, and risk explanation, then guard those steps with fixture-first evals before introducing a paid multimodal model.
