# AI Agent Production Hardening Foundation Requirements

Status: Draft
Mode: Lean Industrial
Source PRD: `docs/ai-agent-layer-production-hardening-prd.md`

## Scope

This slice implements the persistence and runtime-safety foundation required before collecting the 50+ real noisy scan dataset.

It creates durable SQLite tables, writer/calculation helpers, selected runtime trace integration, and background stale-write protection for:

- AI invocation traces;
- verification routing decisions;
- prompt/model version records;
- model pricing metadata;
- background operation context and events;
- AI evaluation runs and per-case results.

This slice connects Identity AI and conditional Evidence AI runtime calls to sanitized observability, protects major background write paths against stale pricing context, and intentionally does not create the 50-case dataset yet.

It also adds a gated UI-triggered dataset collection mode for local evaluation only. This mode is disabled by default and is not part of the production user journey.

## Requirements

### R1 — Additive schema foundation

WHEN local SQLite storage is initialized, THE system SHALL create all AI production-hardening tables without removing or renaming existing tables or columns.

Acceptance: existing persistence/cache/job tests continue to pass and `PRAGMA user_version` advances monotonically.

### R2 — AI invocation trace table

WHEN the schema is initialized, THE system SHALL provide a table capable of recording provider, model, prompt/schema version, token usage, estimated cost, latency, status, fallback, parse status, decision-change, and valuation-recalculation fields for each AI call.

Acceptance: storage tests verify required `ai_invocation_traces` columns.

### R3 — Routing decision table

WHEN the schema is initialized, THE system SHALL provide a table capable of recording stable routing action, budget class, reason codes, requested verifiers, context, scan ID, and operation ID.

Acceptance: storage tests verify required `verification_routing_decisions` columns and that AI invocation traces can reference routing decisions.

### R4 — Prompt, model, and cost metadata tables

WHEN the schema is initialized, THE system SHALL provide tables for prompt/schema version records and model pricing metadata.

Acceptance: storage tests verify table creation; later slices may add writer APIs and pricing calculators.

### R5 — Background operation tables

WHEN the schema is initialized, THE system SHALL provide tables capable of recording background operation IDs, parent sequence, identity version, pricing query fingerprint, status, stale rejection reason, attempts, and operation events.

Acceptance: storage tests verify required `background_operations` columns and supporting indices.

### R6 — Evaluation run and case-result tables

WHEN the schema is initialized, THE system SHALL provide tables capable of recording immutable dataset metadata and per-mode case results for future AI-vs-deterministic comparison reports.

Acceptance: storage tests verify `ai_eval_runs` columns and enforce uniqueness for `(run_id, case_id, mode)`.

### R7 — Queryability

WHEN the schema is initialized, THE system SHALL create indices for common trace lookup paths: scan/time, task/status, background operation status/fingerprint, and eval run/mode.

Acceptance: storage tests verify the expected indices exist.

### R8 — Passive writer APIs

WHEN backend code needs to record AI routing or AI invocation metadata, THE system SHALL provide storage-backed writer APIs that can persist sanitized records without API keys, authorization headers, screenshots, or raw provider payloads.

Acceptance: focused AI observability tests verify routing decision insert/read and AI invocation trace insert/update/read.

### R9 — Prompt/model pricing and cost foundation

WHEN backend code needs to estimate AI call cost, THE system SHALL provide prompt version storage, model pricing storage, and a Decimal-based cost calculator that returns `None` rather than fabricating a precise cost when required usage or pricing metadata is unavailable.

Acceptance: focused AI observability tests verify prompt upsert/read, latest model pricing lookup, micro-USD cost estimation, and unavailable-pricing behavior.

### R10 — Identity AI runtime trace

WHEN the OpenAI identity normalizer is configured with an AI invocation trace store, THE system SHALL record success, timeout, provider-error, or parse-error traces without storing API keys, authorization headers, screenshots, or raw provider payloads.

Acceptance: focused identity tests verify scan ID propagation, token usage, estimated cost when pricing metadata exists, provider/model/prompt metadata, status, and decision-change recording.

### R11 — Conditional Evidence AI runtime trace and routing decision

WHEN conditional Evidence AI escalates from deterministic evidence verification to OpenAI evidence verification, THE system SHALL record a routing decision and associate the AI invocation trace with that decision.

Acceptance: focused evidence relevance tests verify routing action/reason codes, scan ID propagation, token usage, estimated cost when pricing metadata exists, and trace-to-routing association.

### R12 — Background stale-write validation API

WHEN a background operation is started from a scan progress snapshot, THE system SHALL be able to persist operation context and later validate writes using scan ID, parent sequence, identity version key, pricing query fingerprint, and idempotent operation status.

Acceptance: focused background operation tests verify stable fingerprints, identity mismatch rejection, pricing-query mismatch rejection, duplicate/completed operation rejection, missing/incomplete context rejection, and append-only lifecycle events.

### R13 — Runtime background stale-write protection

WHEN late sold refresh, AI evidence refinement, or identity correction completes after a newer pricing context has been written, THE system SHALL reject the stale write, preserve the newer progress state, and record a `stale_write_rejected` background operation event when operation context is available.

Acceptance: focused runtime tests verify stale late-sold, stale AI-refinement, and stale identity-correction writes are rejected and emit stale-write events.

### R14 — Candidate/Image AI runtime trace

WHEN the OpenAI candidate/image verifier is configured with an AI invocation trace store, THE system SHALL record sanitized success, timeout, provider-error, or parse-error traces without storing API keys, authorization headers, screenshots, base64 frame payloads, or raw provider payloads.

Acceptance: focused candidate verifier tests verify scan ID propagation, token usage, estimated cost when pricing metadata exists, provider/model/prompt metadata, status, decision-change recording, and sanitized metadata.

### R15 — Real noisy scan dataset contract

WHEN real noisy scan cases are collected, THE system SHALL provide a versioned manifest, sanitized per-case JSON schema, and validator that can run in draft mode during collection and strict mode for the 50-case milestone gate.

Acceptance: focused dataset tests verify manifest validation, duplicate case rejection, evidence-decision coverage, sensitive raw payload rejection, draft readiness reporting, and strict minimum enforcement.

### R16 — Live scan dataset draft collection

WHEN a live scan is collected for dataset labeling, THE system SHALL be able to write a pending-human-label case draft that includes a local visual reference, raw recognition candidates, active/sold evidence summaries, and layered variant snapshots without treating system output as ground truth.

Acceptance: focused dataset collection tests verify local frame writing, visual reference metadata, pending label status, empty human labels, and sanitized variant snapshot summaries.

### R17 — Dev-only UI-triggered layered dataset collection

WHEN `FLIPRADAR_ENABLE_SCAN_DATASET_COLLECTION=1` is configured and a manual async UI scan is accepted, THE system SHALL run an additional best-effort layered dataset collection pass that records deterministic, Identity AI, Identity + conditional Evidence AI, and full multimodal verifier snapshots for the same captured frame.

THE system SHALL seed the layered collection pass from the normal scan's recognition candidates when available, so dataset collection does not re-query the reverse-image provider and accidentally collect a different recognition result for the same user click.

Acceptance: focused API tests verify an async manual scan can invoke the dataset collector with the original scan request, frame bytes, frame content type, and seed scan result without changing the normal scan progress result; focused layered collection tests verify seeded collection does not call the recognition provider again.

## Non-goals

- No Extension UI changes.
- No production-enabled dataset collection mode; UI-triggered dataset collection remains disabled by default and must be explicitly enabled for local evaluation.
- No fabricated 50-case dataset creation; real human-labeled case collection remains in progress.
- No automated human-label inference from current system output.
- No evaluation CLI implementation.
- No contract/schema API exposure to the Extension.
- No complete removal of the legacy `_has_stale_pricing_context()` fallback yet.
