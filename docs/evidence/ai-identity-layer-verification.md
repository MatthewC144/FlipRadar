# AI Identity Layer Verification Evidence

> Last updated: 2026-07-29
> Scope: historical AI identity-layer implementation and verification evidence.

> Current benchmark source: for the latest verification and benchmark snapshot,
> see [`docs/BENCHMARKS.md`](../BENCHMARKS.md). The pass counts below are
> retained as historical implementation evidence for the AI identity layer and
> should not be read as current project-wide status.

## Historical local evidence

| Check | Result | Notes |
|---|---|---|
| Contract generation | PASS | `node packages/contracts/scripts/generate-contracts.mjs` exited 0. |
| Contract drift | PASS | `node packages/contracts/scripts/generate-contracts.mjs --check` exited 0. |
| Agent focused tests | PASS | `test_identity`, `test_apify`, `test_app`: 72 tests OK. |
| Agent full test suite | PASS | 184 tests OK. |
| Extension typecheck | PASS | `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit` exited 0. |
| Extension Vitest | PASS | `tests/main.test.ts`: 42 tests passed. |
| Sold relevance eval | PASS | 5 samples; candidate-match FP/FN = 0/0; valuation-eligible FP/FN = 0/0. |

### 2026-07-29 Evidence relevance dataset expansion

| Check | Result | Notes |
|---|---|---|
| Evidence relevance eval | PASS | 100 samples; FP/FN = 0/0; precision/recall/F1 = 1.0; valuation contamination = 0. |
| Rejection reason metrics | PASS | 55 applicable rejected cases; exact match rate = 1.0. |
| Risk flag metrics | PASS | 45 accepted cases; exact match rate = 1.0. |
| Composition gate | PASS | Active >= 70, sold >= 25, accepted >= 40, rejected >= 50, sold accepted >= 15, marketplace-form rejects >= 30, low-match rejects >= 8, high-price supported >= 10, relative-outlier rejects >= 10, peer-context rows >= 10. |
| Package eval script | PASS | `CI=true pnpm agent:eval:evidence-relevance` exited 0. |
| Focused backend tests | PASS | `test_evidence_relevance` + `test_evidence_relevance_eval`: 16 tests OK. |
| Agent full test suite | PASS | 220 tests OK after 100-row fixture, high-price policy, listing-form guardrails, and CLI quality-gate changes. |

High-price evidence policy:

- Static high-price signals are positive support only; absence of a signal does not prove a price is invalid.
- The project intentionally does not maintain a complete Hot Wheels high-price keyword catalog because market heat changes with casting trends, social attention, hidden variants, and short-term scarcity.
- Peer distribution is the deterministic safety layer: isolated high active asking prices without specific support are rejected as `active_asking_relative_outlier_without_support`.
- Generic `premium` is not enough by itself to justify high active asking evidence.
- AI verifier work remains optional and conditional; future model-backed verification should refine high-risk scans asynchronously and must not block the fast estimate path.

Dataset limitations:

- Provider-derived rows are sanitized fixture rows derived from previous debug/log outputs, not live provider calls during CI.
- Live provider smoke remains non-CI because Serper/Apify latency, quota, network availability, and marketplace result drift are external and nondeterministic.
- The deterministic fixture gate protects valuation relevance; it does not prove that every future marketplace title or image identity will be correct.

### 2026-07-29 Conditional AI evidence refinement seam

| Check | Result | Notes |
|---|---|---|
| Conditional verifier seam | PASS | `ConditionalEvidenceRelevanceVerifier` uses deterministic evidence relevance first and only calls a delegate when accepted evidence carries risk flags. |
| Provider selection | PASS | `FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER=conditional_openai` selects the conditional wrapper when `OPENAI_API_KEY` is configured. |
| Missing-key fallback | PASS | Missing `OPENAI_API_KEY` falls back to deterministic evidence relevance and preserves diagnostics. |

Decision:

- This established the policy seam for async AI refinement before wiring the runtime background step.
- Fast estimate should remain deterministic-first.
- Optional AI evidence verification should be triggered only for high-risk evidence batches and should remain evidence-decision-only: no prices, no profit arithmetic, and no max-bid output.
- The policy seam is intentionally separable so it can later move behind a background refinement job without changing the verifier contract.

### 2026-07-29 Conditional AI evidence async runtime

| Check | Result | Notes |
|---|---|---|
| Async fast-path behavior | PASS | `/api/v1/scans/async` now runs the fast estimate with the deterministic baseline when the conditional evidence verifier is configured. |
| Background refinement | PASS | After fast progress is saved, the async background task invokes conditional evidence refinement and can advance progress from `fast_priced` to `verified`. |
| Focused backend tests | PASS | `test_app` + `test_evidence_relevance`: 67 tests OK. |
| Agent full test suite | PASS | 227 tests OK. |
| Evidence relevance eval | PASS | 100 samples; precision/recall/F1 = 1.0; valuation contamination = 0. |
| Package eval script | PASS | `CI=true pnpm agent:eval:evidence-relevance` exited 0. |

Runtime decision:

- Fast estimate remains deterministic-first and is not blocked by optional AI evidence refinement.
- The async refinement step is allowed to update evidence decisions, warnings, diagnostics, and refined valuation after the fast result.
- The AI verifier boundary remains evidence-decision-only; valuation arithmetic still runs through deterministic `SoldFirstValuationPolicy`.

### 2026-07-20 Task 5 update

| Check | Result | Notes |
|---|---|---|
| Identity normalization eval | PASS | 6 samples; exact match 6/6; exact match rate = 1.0. |
| Identity focused tests | PASS | `test_identity`, `test_identity_normalization_eval`, `test_apify`: 33 tests OK. |
| Agent full test suite | PASS | 186 tests OK after identity eval fixture and phrase-cleanup changes. |
| Extension typecheck | PASS | `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit` exited 0. |
| Extension Vitest | PASS | `tests/main.test.ts`: 42 tests passed. |
| Contract drift | PASS | `node packages/contracts/scripts/generate-contracts.mjs --check` exited 0. |
| Sold relevance eval | PASS | 5 samples; candidate-match FP/FN = 0/0; valuation-eligible FP/FN = 0/0. |

### 2026-07-20 Task 6 update

| Check | Result | Notes |
|---|---|---|
| Identity provider selector focused tests | PASS | OpenAI selection and missing-key deterministic fallback covered in app tests. |
| OpenAI identity normalizer unit test | PASS | Verifies Responses API payload, deterministic baseline inclusion, and JSON result parsing with mocked HTTP. |
| Agent full test suite | PASS | 190 tests OK after provider selector and diagnostics wiring. |
| Extension typecheck | PASS | `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit` exited 0. |
| Extension Vitest | PASS | `tests/main.test.ts`: 42 tests passed. |
| Contract drift | PASS | `node packages/contracts/scripts/generate-contracts.mjs --check` exited 0. |
| Identity normalization eval | PASS | 6 samples; exact match 6/6; exact match rate = 1.0. |
| Sold relevance eval | PASS | 5 samples; candidate-match FP/FN = 0/0; valuation-eligible FP/FN = 0/0. |

### 2026-07-21 Task 8 update

| Check | Result | Notes |
|---|---|---|
| Evidence relevance focused tests | PASS | `test_evidence_relevance` + `test_app`: 46 tests OK. |
| Contract drift | PASS | `node packages/contracts/scripts/generate-contracts.mjs --check` exited 0 after adding timing/diagnostics fields. |
| Extension typecheck | PASS | Support diagnostics accepts evidence relevance fields. |
| Agent full test suite | PASS | 192 tests OK after evidence relevance node insertion. |
| Extension Vitest | PASS | `tests/main.test.ts`: 42 tests passed. |
| Identity normalization eval | PASS | 6 samples; exact match 6/6; exact match rate = 1.0. |
| Sold relevance eval | PASS | 5 samples; candidate-match FP/FN = 0/0; valuation-eligible FP/FN = 0/0. |

### 2026-07-21 Task 9 update

| Check | Result | Notes |
|---|---|---|
| Evidence relevance eval | PASS | 6 samples; acceptance FP/FN = 0/0; precision/recall/F1 = 1.0. |
| Evidence relevance eval tests | PASS | `test_evidence_relevance` + `test_evidence_relevance_eval`: 4 tests OK. |
| Agent full test suite | PASS | 194 tests OK after eval target addition. |
| Extension typecheck | PASS | `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit` exited 0. |
| Extension Vitest | PASS | `tests/main.test.ts`: 42 tests passed. |
| Contract drift | PASS | `node packages/contracts/scripts/generate-contracts.mjs --check` exited 0. |
| Identity normalization eval | PASS | 6 samples; exact match 6/6; exact match rate = 1.0. |
| Sold relevance eval | PASS | 5 samples; candidate-match FP/FN = 0/0; valuation-eligible FP/FN = 0/0. |

### 2026-07-21 Task 10 update

| Check | Result | Notes |
|---|---|---|
| Evidence verifier selector focused tests | PASS | OpenAI selection and missing-key deterministic fallback covered in app tests. |
| OpenAI evidence verifier unit test | PASS | Verifies Responses API payload, deterministic baseline inclusion, and JSON decision parsing with mocked HTTP. |
| Focused backend tests | PASS | `test_evidence_relevance`, `test_evidence_relevance_eval`, `test_app`: 52 tests OK. |
| Extension typecheck | PASS | Support diagnostics accepts evidence verifier requested/effective/fallback fields. |
| Contract drift | PASS | `node packages/contracts/scripts/generate-contracts.mjs --check` exited 0. |
| Agent full test suite | PASS | 198 tests OK after model-backed evidence verifier seam. |
| Extension Vitest | PASS | `tests/main.test.ts`: 42 tests passed. |
| Identity normalization eval | PASS | 6 samples; exact match 6/6; exact match rate = 1.0. |
| Evidence relevance eval | PASS | 6 samples; acceptance FP/FN = 0/0; precision/recall/F1 = 1.0. |
| Sold relevance eval | PASS | 5 samples; candidate-match FP/FN = 0/0; valuation-eligible FP/FN = 0/0. |

### 2026-07-21 Task 11 update

| Check | Result | Notes |
|---|---|---|
| Architecture documentation | PASS | Added `docs/ai-agent-workflow-architecture.md` covering LangGraph nodes, provider seams, AI/deterministic boundaries, eval gates, and interview talking points. |
| Code impact | PASS | Documentation-only update; no runtime code or contract changes. |

### 2026-07-21 Runtime fixture trace update

| Check | Result | Notes |
|---|---|---|
| Local fixture scan | PASS | Ran `run_fixture_scan` with `demo-confirmed.fixture`, deterministic identity normalizer, deterministic evidence verifier, and fixture comp adapter. |
| Scan outcome | PASS | `status=complete`, `execution_mode=fixture`, `recognition_mode=demo`, `recognition_adapter=flipradar-demo-recognition-v1`. |
| LangGraph timing path | PASS | Runtime timings included `recognize_item → normalize_identity → retrieve_comps → verify_evidence_relevance → calculate_valuation`, all with `status=success`. |
| Diagnostics | PASS | `normalized_identity=synthetic demo car`, `selected_pricing_keyword=synthetic demo car`, `evidence_raw_count=3`, `evidence_accepted_count=3`, `evidence_rejected_count=0`, `price_source=sold_transaction`. |
| Fixture valuation | PASS | Sold interval `$35.00 – $45.00`, center `$40.00`, sample count `3`, max bid `$10.83`, overall confidence `0.818`. |

Timing sample:

| Stage | Duration | Status |
|---|---:|---|
| `recognize_item` | 0 ms | success |
| `normalize_identity` | 0 ms | success |
| `retrieve_comps` | 0 ms | success |
| `verify_evidence_relevance` | 0 ms | success |
| `calculate_valuation` | 0 ms | success |

The zero-millisecond durations are expected for the synthetic in-process fixture path. This trace verifies runtime node ordering and diagnostics wiring, not live provider latency.

### 2026-07-21 Active price inflation regression update

| Check | Result | Notes |
|---|---|---|
| Recognition regression | PASS | Added log-derived Serper Lens cases so Mazda Cosmo/RX7 casting titles outrank broad `Hot Wheels YYYY Car Culture` series-only titles. |
| Evidence relevance regression | PASS | Added active listing filters for `box set`, `factory set`, `case pack`, `diorama set`, `5 piece set`, bundles/collections, and similar non-single-item forms. |
| Focused tests | PASS | `test_recognition`, `test_evidence_relevance`, and `test_evidence_relevance_eval`: 38 tests OK. |
| Evidence relevance eval | PASS | 8 samples; acceptance FP/FN = 0/0; precision/recall/F1 = 1.0. |
| Agent full test suite | PASS | 201 tests OK after active price inflation guardrails. |

### 2026-07-21 Mini Truck pricing-anchor preservation update

| Check | Result | Notes |
|---|---|---|
| Fandom canonical merge regression | PASS | If Fandom returns a shorter canonical title, the verifier now keeps the richer Lens title when it contains pricing anchors such as year, series, card number, or fractional series position. |
| Identity normalization regression | PASS | `Hot Wheels Mini Truck #697 HW '98 Low 'N Cool Series 1/4 ...` keeps `mini truck`, `697`, `98`, and `low n cool` in the pricing keyword. |
| Focused tests | PASS | `test_recognition` + `test_identity`: 39 tests OK. |
| Agent full test suite | PASS | 203 tests OK after Fandom/identity anchor preservation changes. |

### 2026-07-21 Task 7 update

| Check | Result | Notes |
|---|---|---|
| LangGraph identity node focused tests | PASS | `test_app`: 44 tests OK after adding `normalize_identity` timing stage and normalized late-sold queries. |
| Agent full test suite | PASS | 190 tests OK after LangGraph node insertion. |
| Extension typecheck | PASS | `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit` exited 0. |
| Extension Vitest | PASS | `tests/main.test.ts`: 42 tests passed. |
| Contract drift | PASS | `node packages/contracts/scripts/generate-contracts.mjs --check` exited 0. |
| Identity normalization eval | PASS | 6 samples; exact match 6/6; exact match rate = 1.0. |
| Sold relevance eval | PASS | 5 samples; candidate-match FP/FN = 0/0; valuation-eligible FP/FN = 0/0. |

## Behavior protected

- Noisy Lens/eBay title suffixes are normalized before pricing provider calls.
- Hot Wheels identity anchors such as year, casting, Treasure Hunt/Super Treasure Hunt style tokens, and version tokens remain searchable.
- Risk explanation is diagnostic/user-support text only; it does not modify max-bid arithmetic.
- Identity normalization fixture now captures noisy eBay/Lens/Fandom page titles as a measurable quality gate.
- `FLIPRADAR_IDENTITY_PROVIDER=openai` can be configured without breaking local runs; missing `OPENAI_API_KEY` falls back safely and is visible in diagnostics.
- Runtime timings now include `normalize_identity` between `recognize_item` and `retrieve_comps`.
- Active/sold comp provider queries use normalized pricing keywords, including late sold refresh.
- Runtime timings now include `verify_evidence_relevance` between `retrieve_comps` and `calculate_valuation`.
- Evidence relevance diagnostics expose raw, accepted, rejected counts and rejection reasons before valuation.
- Evidence relevance JSONL fixture now captures active/sold acceptance decisions as a model-comparison baseline.
- `FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER=openai` can be configured without breaking local runs; missing `OPENAI_API_KEY` falls back safely and is visible in diagnostics.
- AI agent workflow architecture is now documented for resume/interview review, including the boundary between model-backed judgment and deterministic valuation policy.
- Runtime fixture evidence now confirms the five-stage LangGraph path and diagnostics fields appear in actual scan output.
- Active price inflation regressions are now covered: broad series-only Lens candidates are downranked, and active set/box/case/diorama listings are rejected before valuation.
- Fandom canonical verification now avoids replacing richer Lens titles with shorter wiki titles when pricing anchors would be lost.
