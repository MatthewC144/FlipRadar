# AI Agent Production Hardening Foundation Design

Status: Draft
Mode: Lean Industrial
Source PRD: `docs/ai-agent-layer-production-hardening-prd.md`

## Overview

This slice extends the existing SQLite storage foundation with durable tables, writer helpers, selected runtime observability integration, and stale-background-operation safety.

The schema and writer APIs are additive:

```text
AgentStorage.initialize()
  -> creates existing scan/cache/provider tables
  -> creates AI production-hardening tables
  -> creates lookup indices
  -> updates user_version
```

Runtime integration is intentionally narrow: Identity AI, conditional Evidence AI, and stale background write paths are wired into observability/safety without changing Extension contracts or valuation policy.

## Architecture

Existing owner:

```text
services/agent/src/flipradar_agent/storage.py
```

continues to own SQLite schema initialization. This keeps persistence DDL in one composition-independent location and avoids scattering migrations across provider, graph, or API layers.

New passive writer/cost helpers live in:

```text
services/agent/src/flipradar_agent/ai_observability.py
```

This module intentionally does not import LangGraph, provider adapters, OpenAI clients, or valuation policy. It only handles sanitized trace metadata, prompt/model metadata, and Decimal cost calculation.

Runtime trace context is carried with Python `contextvars`:

```text
run_scan(request.scan_id)
  -> ai_trace_context(scan_id=...)
  -> OpenAIIdentityNormalizer / OpenAIEvidenceRelevanceVerifier
  -> AIInvocationTraceStore
```

This avoids changing the domain provider ports just to thread scan metadata through every call.

Background AI evidence refinement also carries an operation ID:

```text
ai-evidence-refinement:<scan_id>:<parent_sequence>
```

This is a stepping stone for the later stale-write validation slice.

## Data model

### `verification_routing_decisions`

Records why AI was selected or skipped.

Important fields:

- `scan_id`
- `operation_id`
- `stage`
- `action`
- `budget_class`
- `reason_codes_json`
- `requested_verifiers_json`
- `context_json`

### `ai_invocation_traces`

Records one AI provider call or attempted call.

Important fields:

- `call_id`
- `task_type`
- `provider`
- `effective_provider`
- `model`
- `prompt_id`
- `prompt_version`
- `schema_version`
- token usage fields
- `estimated_cost_usd`
- `status`
- `fallback_used`
- `decision_changed`
- `valuation_recalculated`

### `ai_prompt_versions`

Stores prompt/schema metadata so traces can be tied back to a stable prompt contract.

### `ai_model_pricing`

Stores model pricing metadata used later by a cost calculator. Prices are stored as text to avoid floating-point money precision issues.

### `background_operations`

Stores operation context required for stale-write prevention:

- `operation_id`
- `scan_id`
- `operation_type`
- `parent_sequence`
- `identity_version`
- `identity_version_key`
- `pricing_query_fingerprint`
- `status`
- `stale_rejection_reason`

### `background_operation_events`

Stores append-only lifecycle events for background operations.

## Background stale-write validation

Reusable stale-write helpers live in:

```text
services/agent/src/flipradar_agent/background_operations.py
```

The module provides:

- `pricing_query_fingerprint(...)`
- `pricing_query_fingerprint_from_progress(...)`
- `background_operation_from_progress(...)`
- `validate_background_write(...)`
- `BackgroundOperationStore`

The fingerprint is generated from stable identity/query fields:

- identity version;
- brand/casting/model/release year/rarity/packaging;
- source candidate IDs;
- pricing query version;
- primary/fallback queries;
- required anchors;
- excluded terms.

Validation rejects stale writes when:

- operation context is missing;
- scan ID mismatches;
- sequence rolls back;
- operation was already completed or stale-rejected;
- identity version key differs;
- pricing query fingerprint differs.

This slice exposes the reusable API and tests it directly. Full replacement of all late-sold / AI-refinement / identity-correction write paths is intentionally left for a later integration slice.

## Runtime integration

`ScanService` now owns an optional `BackgroundOperationStore` when a SQLite-backed `ScanJobStore` is available.

Runtime operation IDs:

```text
late-sold-refresh:<scan_id>:<parent_sequence>
ai-evidence-refinement:<scan_id>:<parent_sequence>
identity-correction:<scan_id>:<parent_sequence>:<target-query-hash>
```

Runtime write paths now use:

```text
begin_background_operation(...)
→ provider / verifier / valuation work
→ background_write_is_stale(...)
→ save progress + complete operation
```

If operation context is unavailable, the runtime falls back to the existing `_has_stale_pricing_context()` check for compatibility with older progress snapshots that do not yet contain full product identity metadata.

### `ai_eval_runs`

Stores immutable dataset metadata for one comparison run.

### `ai_eval_case_results`

Stores per-case, per-mode metric results. `(run_id, case_id, mode)` is unique so deterministic and AI variants cannot overwrite each other accidentally.

## Runtime tracing

### Identity AI

`OpenAIIdentityNormalizer` optionally accepts:

- `AIInvocationTraceStore`
- `ModelPricingStore`
- `AICostCalculator`
- prompt ID/version/schema metadata

When configured, it records:

- `success`
- `timeout`
- `provider_error`
- `parse_error`

The trace includes token usage when the OpenAI-compatible response exposes it. Estimated cost is only calculated when pricing metadata exists.

### Conditional Evidence AI

`ConditionalEvidenceRelevanceVerifier` optionally accepts `VerificationRoutingDecisionStore`.

When deterministic baseline evidence does not require escalation, the wrapper may record a `skip` routing decision. When escalation is required, it records:

```text
action=evidence_verify
budget_class=standard
requested_verifiers=["evidence_ai"]
reason_codes=[...]
```

The nested `OpenAIEvidenceRelevanceVerifier` then records the actual AI invocation trace and links it to the routing decision ID.

### Candidate/Image AI

`OpenAICandidateVerifier` optionally accepts:

- `AIInvocationTraceStore`
- `ModelPricingStore`
- `AICostCalculator`
- prompt ID/version/schema metadata

When configured through `bootstrap/providers.py`, it records one sanitized trace per OpenAI candidate/image verification call.

Trace metadata intentionally stores only bounded decision context:

- candidate count;
- candidate IDs;
- candidate title lengths;
- Lens confidences;
- selected candidate index;
- verifier status/confidence;
- deterministic baseline status/selection/confidence.

It does not store the captured frame, base64 image payload, authorization headers, API keys, or raw provider JSON.

`decision_changed` compares the OpenAI verifier result with the deterministic candidate verifier baseline, so later evals can quantify when multimodal AI changed the selected candidate or pricing permission.

## Error handling

Schema initialization remains idempotent via `CREATE TABLE IF NOT EXISTS` and `CREATE INDEX IF NOT EXISTS`.

Writer APIs preserve deterministic behavior by only writing sanitized metadata. Provider/model failures continue to use existing timeout/error/fallback behavior; best-effort trace writes must not change scan outcomes.

The cost calculator returns `None` when usage or model-pricing metadata is insufficient. It must not fabricate precise cost numbers.

## Real noisy scan dataset contract

The real noisy scan dataset foundation lives in:

```text
services/agent/tests/fixtures/real-noisy-scans/
  README.md
  manifest.json
  cases/
```

Validation logic lives in:

```text
services/agent/src/flipradar_agent/real_noisy_scan_dataset.py
```

The validator supports two modes:

- draft mode: validates schema/privacy and reports whether the dataset is strict-ready;
- strict mode: additionally enforces the PRD gate of at least 50 cases and at least 12 represented failure categories.

The dataset case contract keeps one whole scan together:

- raw recognition candidates;
- expected human-labeled identity;
- raw active and/or sold evidence summaries;
- expected accept/reject evidence decisions;
- valuation eligibility and expected evidence kind;
- failure categories and label confidence.

The repo manifest is intentionally `collection-in-progress` until real human-labeled cases are added. This avoids fabricating data while still giving future captures a stable, testable landing zone.

Dataset draft collection lives in:

```text
services/agent/src/flipradar_agent/scan_dataset_collection.py
services/agent/src/flipradar_agent/layered_scan_collection.py
```

The draft collector writes:

- `cases/<case_id>.json`
- `cases/<case_id>-frame.jpg|webp|png`

Draft cases start as:

```text
review_status=pending_human_label
label_confidence=ambiguous
failure_categories=[]
evidence.expected_decisions=[]
```

This is deliberate: the current system output is recorded as `variant_snapshots`, while ground-truth identity, evidence labels, valuation eligibility, and failure categories remain empty until manual review.

The live collection strategy for the first pass is active-only / sold-disabled. It should capture the frame once, run recognition once, then record layered snapshots:

1. deterministic;
2. Identity AI only;
3. Identity AI + conditional Evidence AI;
4. full multimodal verifier.

If the full multimodal verifier selects the same top candidate, downstream active evidence can be reused. If it changes the selected candidate, only the necessary downstream identity/evidence lookup should be rerun for that variant snapshot.

`layered_scan_collection.py` provides the first runnable implementation. It calls the live recognition provider once, wraps that result in `FixedRecognitionAdapter`, filters marketplace evidence through `ActiveOnlyMemoizingCompProvider`, and memoizes Identity AI, Evidence AI, and Candidate verifier calls by stable input key. This keeps the four snapshots comparable without turning one dataset collection into four unrelated paid scans.

## UI-triggered collection mode

The Extension does not expose a production UI toggle for dataset collection. Instead, the Agent can be started with a local-only environment gate:

```text
FLIPRADAR_ENABLE_SCAN_DATASET_COLLECTION=1
FLIPRADAR_SCAN_DATASET_ROOT=services/agent/tests/fixtures/real-noisy-scans
```

When enabled, the existing async manual scan route keeps its normal user-facing behavior:

```text
POST /api/v1/scans/async
  -> captured progress is saved
  -> normal background scan runs
  -> normal scan recognition candidates seed the collection pass
  -> UI continues polling the normal scan progress
  -> best-effort layered dataset collection runs for the same frame
```

The collection pass is intentionally best-effort. If dataset writing or a provider call fails, the exception is logged, but the user-facing scan result is not overwritten or failed. This preserves a clean separation between:

- product scan path: one configured runtime, optimized for user experience;
- dataset collection path: deterministic + AI variants, optimized for offline evaluation.

The runtime wiring lives in:

```text
services/agent/src/flipradar_agent/scan_dataset_collection_runtime.py
services/agent/src/flipradar_agent/api/routes/scans.py
```

`scan_dataset_collection_runtime.py` owns the env-gated collector construction and deterministic case ID generation:

```text
scan_id=<uuid>
case_id=ui-scan-<uuid>
```

This mode must remain disabled by default. It is meant to collect real noisy cases before the 50-case AI comparison milestone, not to become a permanent production feature.

The UI-triggered collector must not call the reverse-image recognition provider a second time when the normal scan has already produced candidates. The runtime converts the normal `ScanResult` / `ScanProgressResult` into a seeded `RecognitionResult` and passes it into `layered_scan_collection.py`. This keeps deterministic and AI variants comparable to the user-visible scan, avoids an extra Serper Lens charge, and prevents flaky second Lens calls from writing no-candidate dataset cases when the normal scan had usable candidates.

## Security and privacy

The new tables are designed for sanitized metadata and summaries.

They must not store:

- API keys;
- authorization headers;
- full base64 screenshots;
- unsanitized provider payloads;
- raw frame screenshots or base64 image payloads;
- extension session tokens.
- staged-frame URLs, provider payloads, cookies, or private debug URLs.

## Testing strategy

Focused tests live in:

```text
services/agent/tests/test_storage.py
```

They verify:

- AI production-hardening tables are created;
- required columns exist;
- lookup indices exist;
- eval case result uniqueness works;
- AI invocation traces can reference routing decisions.
- routing decision writer/read behavior works;
- AI invocation trace writer/update/read behavior works;
- prompt version metadata can be upserted/read;
- model pricing lookup returns the latest effective record;
- cost calculation uses Decimal math and returns `None` when pricing is incomplete.
- Identity AI runtime trace records usage/cost/status without storing secrets.
- Conditional Evidence AI records routing decision and invocation trace association.
- Candidate/Image AI records sanitized invocation trace, usage/cost, status, and decision-change when enabled.
- Background stale-write validation rejects identity/query drift and duplicate operations.
- Runtime stale-write integration protects late-sold, AI-refinement, and identity-correction write paths when complete operation context exists.
- Real noisy scan dataset validation checks manifest/case schema, privacy guardrails, evidence-decision coverage, duplicate IDs, and strict 50-case readiness.
- Dataset draft collection writes local visual references and sanitized variant snapshots without converting system predictions into labels.
- Async manual scan can invoke the dev-only dataset collector with the original request/frame/seed scan while preserving normal progress output.
- Seeded layered collection reuses existing recognition candidates and does not call the recognition provider again.

## Future slices

1. Add human-labeled real noisy scan cases until the strict 50-case gate passes.
2. Add the four-mode AI comparison harness.
3. Retire legacy `_has_stale_pricing_context()` after all persisted progress snapshots carry full identity/query context.
