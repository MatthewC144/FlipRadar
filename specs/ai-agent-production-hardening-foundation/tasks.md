# AI Agent Production Hardening Foundation Tasks

Status: Draft
Mode: Lean Industrial
Source PRD: `docs/ai-agent-layer-production-hardening-prd.md`

- [x] 1. Pull latest GitHub PRD into local `main`. _(→R1)_
  - Files: `docs/ai-agent-layer-production-hardening-prd.md`
  - Acceptance: local branch contains the PRD from `origin/main`.

- [x] 2. Add AI production-hardening SQLite tables. _(→R1,R2,R3,R4,R5,R6,R7)_
  - Files: `services/agent/src/flipradar_agent/storage.py`
  - Acceptance: `AgentStorage.initialize()` creates AI invocation, routing, prompt/model, pricing, background operation, and eval tables additively.

- [x] 3. Add schema tests for required tables, columns, indices, and relationships. _(→R2,R3,R5,R6,R7)_
  - Files: `services/agent/tests/test_storage.py`
  - Acceptance: focused storage tests pass.

- [x] 4. Document this Lean slice. _(→R1)_
  - Files: `specs/ai-agent-production-hardening-foundation/*`
  - Acceptance: requirements/design/tasks describe table foundation and mark 50-case dataset as out of scope for this slice.

- [x] 5. Add writer APIs for AI invocation traces and routing decisions. _(→R2,R3,R8)_
  - Files: `services/agent/src/flipradar_agent/ai_observability.py`, `services/agent/tests/test_ai_observability.py`
  - Acceptance: backend code can persist sanitized routing and AI invocation trace records without provider secrets; focused tests cover insert/update/read behavior.

- [x] 6. Add cost calculator and prompt/model registry helpers. _(→R4,R9)_
  - Files: `services/agent/src/flipradar_agent/ai_observability.py`, `services/agent/tests/test_ai_observability.py`
  - Acceptance: prompt versions and model pricing can be upserted/read; `AICostCalculator` uses Decimal math and returns `None` when pricing is incomplete.

- [x] 7. Add runtime integration for Identity AI and conditional Evidence AI traces. _(→R2,R3,R4,R10,R11)_
  - Files: `services/agent/src/flipradar_agent/identity.py`, `services/agent/src/flipradar_agent/evidence_relevance.py`, `services/agent/src/flipradar_agent/graph.py`, `services/agent/src/flipradar_agent/scan_service.py`, `services/agent/src/flipradar_agent/bootstrap/providers.py`
  - Acceptance: OpenAI identity/evidence providers can persist sanitized runtime traces when SQLite/job-store observability is available; conditional Evidence AI records routing decisions and links OpenAI invocation traces to them; focused/full backend tests pass.

- [x] 8. Add background operation stale-write validation APIs. _(→R5,R12)_
  - Files: `services/agent/src/flipradar_agent/background_operations.py`, `services/agent/tests/test_background_operations.py`, `services/agent/src/flipradar_agent/storage.py`
  - Acceptance: reusable operation store and validation helpers can persist operation lifecycle, compute pricing query fingerprints, reject stale/duplicate/missing operation contexts, and record append-only events; focused tests pass.

- [x] 9. Add Candidate/Image AI trace integration. _(→R2,R3,R4,R14)_
  - Files: `services/agent/src/flipradar_agent/verification.py`, `services/agent/src/flipradar_agent/bootstrap/providers.py`, `services/agent/tests/test_verification.py`
  - Acceptance: `OpenAICandidateVerifier` records image verifier status, latency, usage/cost when available, fallback, and candidate decision-change without storing raw image payloads.

- [x] 10. Integrate background stale-write validation into runtime write paths. _(→R5,R12,R13)_
  - Files: `services/agent/src/flipradar_agent/scan_service.py`, `services/agent/tests/test_background_operations.py`
  - Acceptance: late sold, AI refinement, and identity correction use persisted operation context when available; stale writes are rejected before progress updates and record `stale_write_rejected` events; legacy fallback remains for incomplete older progress context.

- [x] 11a. Add real noisy scan dataset contract and validator. _(→R6,R15)_
  - Files: `services/agent/src/flipradar_agent/real_noisy_scan_dataset.py`, `services/agent/tests/test_real_noisy_scan_dataset.py`, `services/agent/tests/fixtures/real-noisy-scans/*`, `package.json`
  - Acceptance: dataset manifest/case schema can be validated in draft mode; strict mode enforces at least 50 cases and 12 failure categories; validator rejects duplicate case IDs, missing evidence decisions, and sensitive raw payload fields.

- [x] 11b. Add pending live-scan case draft collector. _(→R6,R15,R16)_
  - Files: `services/agent/src/flipradar_agent/scan_dataset_collection.py`, `services/agent/tests/test_real_noisy_scan_dataset.py`, `services/agent/tests/fixtures/real-noisy-scans/README.md`, `package.json`
  - Acceptance: one scan result/progress plus local frame bytes can produce a pending-human-label case JSON, local frame reference, and sanitized variant snapshot without storing raw provider payloads or treating system output as ground truth.

- [x] 11c. Add active-only layered live-scan collection runner. _(→R6,R16)_
  - Files: `services/agent/src/flipradar_agent/layered_scan_collection.py`, `services/agent/tests/test_layered_scan_collection.py`, `services/agent/tests/fixtures/real-noisy-scans/README.md`, `package.json`
  - Acceptance: collector can run deterministic → Identity AI → Identity + conditional Evidence AI → Full multimodal verifier from one captured frame/recognition pass, with sold retrieval disabled and variant snapshots recorded; memoized wrappers avoid repeated recognition, identity AI, evidence AI, candidate verifier, and active provider calls for identical inputs.

- [x] 11d. Add dev-only UI-triggered layered dataset collection. _(→R16,R17)_
  - Files: `services/agent/src/flipradar_agent/scan_dataset_collection_runtime.py`, `services/agent/src/flipradar_agent/api/routes/scans.py`, `services/agent/src/flipradar_agent/app.py`, `services/agent/src/flipradar_agent/bootstrap/settings.py`, `services/agent/tests/test_app.py`
  - Acceptance: when a dataset collector is configured, async manual scan invokes it with the original request, frame bytes, content type, and seed scan result while preserving the normal scan progress result; seeded layered collection does not call the recognition provider again; production remains disabled by default through `FLIPRADAR_ENABLE_SCAN_DATASET_COLLECTION=0`.

- [x] 11e-1. Export human labeling queue for collected real noisy cases. _(→R6,R15)_
  - Files: `services/agent/src/flipradar_agent/real_noisy_scan_labeling.py`, `services/agent/tests/test_real_noisy_scan_dataset.py`, `docs/evidence/ai-evals/real-noisy-scan-labeling-queue/*`, `package.json`
  - Acceptance: current sanitized manifest can be exported into CSV/Markdown/summary review artifacts with frame paths, recognition candidates, active evidence samples, variant snapshots, and blank human-label columns; exporter does not infer ground truth.

- [x] 11e-2. Import first-pass human identity labels from XLSX. _(→R6,R15)_
  - Files: `services/agent/src/flipradar_agent/real_noisy_scan_labeling.py`, `services/agent/src/flipradar_agent/real_noisy_scan_dataset.py`, `services/agent/tests/fixtures/real-noisy-scans/cases/*`
  - Acceptance: XLSX labeling queue can be read without CSV encoding loss; 51 human identity labels are imported with `label_confidence=confirmed`; 4 early collection cases are marked `excluded`; cases remain `pending_human_label` until evidence decisions are reviewed.

- [x] 11e-3. Export evidence accept/reject labeling queue. _(→R6,R15)_
  - Files: `services/agent/src/flipradar_agent/real_noisy_scan_labeling.py`, `services/agent/tests/test_real_noisy_scan_dataset.py`, `docs/evidence/ai-evals/real-noisy-scan-evidence-labeling-queue/*`, `package.json`
  - Acceptance: non-excluded cases are flattened into CSV/Markdown/XLSX evidence rows with blank human accept/reject fields; exporter skips excluded cases and does not infer evidence relevance.

- [ ] 11e. Collect and label 50 real noisy scan cases. _(future →R6)_
  - Acceptance: dataset is sanitized, labeled by human review, includes at least 50 cases and 12 failure categories, and `--enforce-minimum` passes.

- [x] 12a. Add identity/candidate-only offline 4-mode comparison harness. _(→R6,R8,R14,R15)_
  - Files: `services/agent/src/flipradar_agent/real_noisy_scan_comparison.py`, `services/agent/tests/test_real_noisy_scan_dataset.py`, `docs/evidence/ai-evals/real-noisy-scan-comparison/*`, `package.json`
  - Acceptance: deterministic, identity AI, identity+conditional evidence AI, and full multimodal verifier snapshots can be evaluated against the same manifest SHA and human identity labels without rerunning providers; evidence metrics are explicitly marked pending until accept/reject labels exist.

- [x] 12b. Add review-priority error bucket report. _(→R6,R8,R14,R15)_
  - Files: `services/agent/src/flipradar_agent/real_noisy_scan_comparison.py`, `services/agent/tests/test_real_noisy_scan_dataset.py`, `docs/evidence/ai-evals/real-noisy-scan-comparison/*`
  - Acceptance: comparison report emits prioritized buckets for deterministic-too-generic keywords, Identity AI improvements/no-ops, multimodal improvements/regressions, missing variant tokens, high latency, and cases without pricing evidence so the next prompt/rule tuning pass can review targeted cases instead of labeling every evidence rejection row first.

- [x] 12c. Tune identity selection and pricing-query anchors from review buckets. _(→R6,R8,R14,R15)_
  - Files: `services/agent/src/flipradar_agent/identity.py`, `services/agent/tests/test_identity.py`, `services/agent/tests/test_workflow_identity_selection.py`
  - Acceptance: unsupported generic Lens titles such as `1977 – MiniAuto` are blocked so selection can advance to a later specific supported diecast candidate; supported non-Hot-Wheels diecast brands such as M2 Machines and Auto World remain priceable; pricing query plans preserve high-signal series/retailer anchors such as Boulevard and Walmart Exclusive; OpenAI Identity prompt explicitly corrects generic deterministic baselines without inventing unavailable details.

- [x] 12d. Infer first-pass failure categories from human expected keyword diffs. _(→R6,R15)_
  - Files: `services/agent/src/flipradar_agent/real_noisy_scan_labeling.py`, `services/agent/src/flipradar_agent/real_noisy_scan_dataset.py`, `services/agent/tests/test_real_noisy_scan_dataset.py`, `services/agent/tests/fixtures/real-noisy-scans/cases/*`, `docs/evidence/ai-evals/real-noisy-scan-comparison/*`
  - Acceptance: CLI can infer deterministic selected-pricing-keyword failure categories without marking cases fully labeled or inferring evidence decisions; exact keyword matches are allowed to remain non-failure examples; 51 included cases get reviewable first-pass categories where applicable and validator reports at least 12 failure category types.

- [x] 12e. Add failure-category triage to offline AI comparison. _(→R6,R8,R14,R15)_
  - Files: `services/agent/src/flipradar_agent/real_noisy_scan_comparison.py`, `services/agent/tests/test_real_noisy_scan_dataset.py`, `docs/evidence/ai-evals/real-noisy-scan-comparison/*`
  - Acceptance: comparison report groups evaluated cases by human-reviewed failure categories, compares deterministic / Identity AI / Identity + conditional Evidence AI / Full multimodal verifier recall per category, writes `failure-category-triage.csv`, and recommends whether the next fix should target identity/query anchors, recognition/candidate acquisition, pricing evidence retrieval, or provider reliability.

- [x] 12f. Preserve high-signal identity/query anchors in deterministic pricing queries. _(→R6,R8,R15)_
  - Files: `services/agent/src/flipradar_agent/identity.py`, `services/agent/tests/test_identity.py`, `services/agent/tests/test_workflow_identity_selection.py`, `services/agent/tests/fixtures/identity_query_plan.hotwheels.jsonl`, `services/agent/tests/fixtures/golden_traces/hotwheels_pricing_pipeline.v1.json`
  - Acceptance: deterministic query planning recognizes additional Hot Wheels series/variant anchors, promotes series/retailer and low-risk color anchors into primary pricing queries without duplicating color tokens, keeps low-confidence high-risk rarity claims such as STH/TH out of primary queries, and preserves query-plan/golden-trace gates.

- [x] 12g. Add deterministic candidate-quality gate for noisy Lens candidate acquisition. _(→R6,R8,R15)_
  - Files: `services/agent/src/flipradar_agent/identity.py`, `services/agent/src/flipradar_agent/workflow/identity_selection.py`, `services/agent/tests/test_workflow_identity_selection.py`
  - Acceptance: live identity selection skips top Lens candidates that are clearly set/assortment pages, custom/modified/un-spun items, or prose description pages, then promotes the next priceable single-product candidate; blocked candidate reasons are surfaced in warnings for debugability while demo mode remains unchanged.

- [x] 12h. Replay current candidate selection against stored noisy Lens candidates. _(→R6,R8,R15)_
  - Files: `services/agent/src/flipradar_agent/candidate_selection_replay.py`, `services/agent/tests/test_real_noisy_scan_dataset.py`, `services/agent/tests/test_workflow_identity_selection.py`, `docs/evidence/ai-evals/real-noisy-scan-comparison/candidate-selection-replay.*`
  - Acceptance: offline CLI replays the current deterministic identity-selection logic against sanitized `recognition.raw_candidates`, compares previous deterministic snapshots with replayed candidate/keyword choices, writes JSON/Markdown/CSV evidence, and exposes improvement/regression counts without calling Serper/OpenAI/Apify/eBay.

- [x] 12i. Add high-impact variant confidence policy for pricing query anchors. _(→R6,R8,R15)_
  - Files: `services/agent/src/flipradar_agent/identity.py`, `services/agent/tests/test_identity.py`, `services/agent/tests/test_workflow_identity_selection.py`, `docs/evidence/ai-evals/real-noisy-scan-comparison/candidate-selection-replay.*`
  - Acceptance: deterministic query planning no longer ties every rarity/variant anchor solely to noisy Lens confidence; explicit textual support can promote `Treasure Hunt` and `Premium` into primary pricing queries, high-confidence explicit `Super Treasure Hunt` can promote into primary, low-confidence STH/color remains optional, and replay evidence shows reduced regression risk without provider calls.

- [x] 12j. Add explicit low-risk color confidence policy for pricing query anchors. _(→R6,R8,R15)_
  - Files: `services/agent/src/flipradar_agent/identity.py`, `services/agent/tests/test_identity.py`, `docs/evidence/ai-evals/real-noisy-scan-comparison/candidate-selection-replay.*`
  - Acceptance: deterministic query planning can promote explicit low-risk color tokens into primary pricing queries even when Lens overall confidence is low, high-risk STH/TH/Chase/RLC colors remain optional, identifier handling stays conservative, and replay evidence reduces color-driven regression risk without provider calls.

- [x] 12k. Preserve safe blocked-candidate context during candidate selection. _(→R6,R8,R15)_
  - Files: `services/agent/src/flipradar_agent/workflow/identity_selection.py`, `services/agent/src/flipradar_agent/identity.py`, `services/agent/tests/test_workflow_identity_selection.py`, `services/agent/tests/test_identity.py`, `docs/evidence/ai-evals/real-noisy-scan-comparison/candidate-selection-replay.*`
  - Acceptance: when a blocked set/page candidate carries high-signal series/variant context and the selected lower-ranked candidate carries the specific casting, identity selection can borrow only safe non-casting context such as `Deutschland Design` / `Premium`; store/page suffix noise is removed; `Super Pursuit Mode` keeps `super` as model context; replay evidence shows remaining regression risks are non-negative token-recall deltas.

- [x] 12l. Add pricing-search-ready replay metric. _(→R6,R8,R15)_
  - Files: `services/agent/src/flipradar_agent/candidate_selection_replay.py`, `services/agent/tests/test_real_noisy_scan_dataset.py`, `docs/evidence/ai-evals/real-noisy-scan-comparison/candidate-selection-replay.*`
  - Acceptance: replay reports distinguish exact keyword accuracy from pricing-search readiness, treat exact-string query form changes with full critical-token recall and bounded extra tokens as non-regressions, write search-ready fields to JSON/Markdown/CSV evidence, and show material regression count separately from exact keyword mismatch.

- [x] 12m. Add pricing-search-ready to four-mode AI comparison. _(→R6,R8,R15)_
  - Files: `services/agent/src/flipradar_agent/real_noisy_scan_comparison.py`, `services/agent/tests/test_real_noisy_scan_dataset.py`, `docs/evidence/ai-evals/real-noisy-scan-comparison/comparison-report.*`, `docs/evidence/ai-evals/real-noisy-scan-comparison/review-buckets.csv`, `docs/evidence/ai-evals/real-noisy-scan-comparison/failure-category-triage.csv`
  - Acceptance: four-mode comparison reports pricing-search-ready rate per variant and per failure category, review buckets use search-ready to avoid exact-string-only regression noise, and generated Markdown/CSV evidence can compare deterministic / Identity AI / Identity + Evidence AI / Full multimodal on marketplace-search usability.

- [x] 12n. Add conditional AI routing policy eval. _(→R6,R8,R15)_
  - Files: `services/agent/src/flipradar_agent/real_noisy_scan_comparison.py`, `services/agent/tests/test_real_noisy_scan_dataset.py`, `docs/evidence/ai-evals/real-noisy-scan-comparison/comparison-report.*`
  - Acceptance: comparison report simulates deterministic-only, deterministic→Identity AI, and deterministic→Identity AI→Full multimodal policies offline using pricing-search-ready as an eval stop condition, reports selected variant counts and accumulated latency, and supports product strategy comparison without introducing a runtime pricing-search-ready gate or new provider calls.

- [x] 12o. Promote Identity AI as the live identity cleanup strategy. _(→R6,R8,R15)_
  - Files: `services/agent/src/flipradar_agent/bootstrap/providers.py`, `.env.example`, `services/agent/tests/test_app.py`, `services/agent/tests/test_security_gates.py`, `docs/ai-agent-verifier-guide.md`, `docs/provider-budget-policy.md`, `docs/runbooks/local-verification.md`, `docs/ai-agent-workflow-architecture.md`
  - Acceptance: `FLIPRADAR_IDENTITY_PROVIDER=identity_ai` selects the OpenAI-backed identity normalizer with deterministic fallback when the API key is unavailable; `openai` remains a backwards-compatible alias; live-scan docs recommend Identity AI only while keeping Evidence AI and Full multimodal verifier out of the default synchronous path.

- [x] 12p. Refresh candidate-selection replay after 101-case eval and patch Fast Transit query-anchor regression. _(→R6,R8,R15)_
  - Files: `services/agent/src/flipradar_agent/identity.py`, `services/agent/tests/test_identity.py`, `docs/evidence/ai-evals/real-noisy-scan-comparison/candidate-selection-replay.*`, `docs/PROJECT-LOG.md`
  - Acceptance: current deterministic candidate-selection replay is regenerated against the 101-case human-labeled manifest, `Fast Transit` remains a protected series/casting token instead of losing `fast`, `HW` is formatted as an acronym, replay keeps pricing-search-ready at 34.1% with only one regression risk, and focused identity / dataset tests pass without provider calls.
