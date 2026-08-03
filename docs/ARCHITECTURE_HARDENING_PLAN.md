# Whatnot FlipRadar Architecture Hardening Plan

> Audience: engineering implementation  
> Scope: architecture, reliability semantics, benchmark hygiene, and interview-ready system evidence  
> Date: 2026-08-02

## 1. Goal

Whatnot FlipRadar already has the right core architecture: a Chrome extension, a local FastAPI agent, typed cross-runtime contracts, a LangGraph-based scan workflow, provider adapters, evidence-quality gates, deterministic valuation, and explicit degraded results.

The next engineering goal is not to add more providers or infrastructure. The priority is to make the existing system easier to reason about, safer under asynchronous updates, and more defensible during technical review.

This plan focuses on four outcomes:

1. Make benchmark and verification evidence consistent across docs.
2. Define scan lifecycle semantics so fast results, background refresh, corrections, and stale updates are predictable.
3. Formalize timeout, retry, and provider budget policy.
4. Add replayable end-to-end traces that prove the full pricing pipeline works, not only isolated unit behavior.

## 2. Non-goals

This phase should not introduce:

- hosted production deployment;
- Redis, Kafka, Kubernetes, or distributed queues;
- additional paid provider expansion unless required for an existing reliability gap;
- automatic bidding, checkout, listing, or Whatnot transaction actions;
- AI-generated valuation arithmetic;
- Grounding DINO as a default CPU-path blocker for fast scans.

The system should remain a local decision-support tool with server-side provider credentials and no transaction automation.

## 3. Current Architecture Summary

Current intended flow:

```text
Chrome extension captures frame
-> FastAPI scan API validates local session/origin
-> optional backend subject crop
-> visual recognition provider returns candidates
-> identity normalizer builds structured product identity
-> pricing query planner builds bounded marketplace queries
-> active and sold comparable providers retrieve evidence
-> evidence relevance gate accepts/rejects comparable listings
-> deterministic valuation policy produces price guidance
-> fast result returns immediately when safe
-> background sold/AI refinement may update progress later
```

Important architectural boundary:

```text
AI / model-backed components:
- visual recognition
- optional identity normalization
- optional evidence verification
- optional candidate verification

Deterministic components:
- identity/query policy fallback
- evidence rejection rules
- degraded-result semantics
- valuation arithmetic
- max-bid calculation
- final price suppression rules
```

The key design principle is that AI may improve identity and evidence quality, but it must not directly invent prices or control final financial arithmetic.

## 4. P0 Changes

### 4.1 Make Benchmark Evidence Single-source

#### Problem

Several docs contain historical verification snapshots with different numbers. For example, older architecture docs may mention older backend/extension test counts while the latest project log and benchmark document report newer counts.

This creates avoidable confusion for reviewers and engineers.

#### Required change

Use `docs/BENCHMARKS.md` as the only current benchmark and verification source.

Update older docs so they do not maintain separate live snapshots. Replace old verification tables with a short pointer:

```md
For the latest verification and benchmark snapshot, see `docs/BENCHMARKS.md`.
Historical pass counts in this document are retained only as implementation notes.
```

#### Files to review

- `README.md`
- `docs/BENCHMARKS.md`
- `docs/PROJECT-LOG.md`
- `docs/ai-agent-workflow-architecture.md`
- `docs/evidence/ai-identity-layer-verification.md`

#### Acceptance criteria

- README does not contain a detailed current verification snapshot.
- `docs/BENCHMARKS.md` is the only document presenting current benchmark/test counts.
- Older docs either remove current-count tables or clearly mark them as historical.
- No doc claims fixed-fixture metrics as unseen/live accuracy.

### 4.2 Define Scan Lifecycle State Machine

#### Problem

The system has fast estimates, sold refresh, background AI verification, identity correction, degraded results, and stale update protection. These behaviors need a single lifecycle contract.

Without a documented state machine, engineers can accidentally introduce race conditions where late provider responses overwrite newer scans or corrected identities.

#### Required change

Add `docs/scan-lifecycle.md`.

The document should define states, allowed transitions, allowed field updates, stale update rejection rules, and terminal conditions.

Recommended state model:

```text
created
-> capturing
-> recognizing
-> identity_normalizing
-> retrieving_active
-> fast_priced
-> retrieving_sold
-> verified
-> corrected_repricing
-> degraded
-> failed_terminal
```

The implementation does not need to use these exact enum names if existing contract names differ, but the semantics must be explicit.

#### Required rules

- A background update must include the scan id and the identity/query version it was computed from.
- A background sold refresh must not overwrite a newer user correction.
- A late candidate verifier result must not overwrite a newer active scan in the extension UI.
- A degraded result may include diagnostics and warnings, but unsafe valuation must remain suppressed.
- User correction creates a new pricing-query version and invalidates stale background pricing updates from the old version.
- Terminal failures should preserve any safe partial data already produced.

#### Acceptance criteria

- A new scan lifecycle doc exists.
- Every async update path can be mapped to an allowed transition.
- Tests cover at least:
  - late sold refresh after user correction;
  - stale scan result arriving after a newer scan;
  - degraded result with internal valuation object still suppressing UI valuation;
  - provider timeout preserving safe partial output.

### 4.3 Define Provider Timeout and Budget Policy

#### Problem

Provider latency is central to the product. Active retrieval is fast enough for initial guidance; sold retrieval is slower; subject crop can be too slow on CPU; AI verification should not block the first result.

This policy should be explicit so future changes do not accidentally make the user wait for slow optional stages.

#### Required change

Add `docs/provider-budget-policy.md`.

Recommended baseline:

| Stage | Default path | Budget | Blocks first result? | Notes |
|---|---|---:|---|---|
| Frame capture | Extension | local | Yes | Must complete before scan request |
| Subject crop | Backend optional | target <= 800ms p95 before default enablement | No, unless proven fast | CPU Grounding DINO remains shadow/debug |
| Recognition | Live provider or fixture | 2-4s | Yes | No recognition means no safe product identity |
| Identity normalization | Deterministic or optional AI | <500ms deterministic | Yes | AI fallback must not break deterministic path |
| Active comps | Live provider | 1-2s target | Yes, when available | Primary fast estimate source |
| Sold comps | Live provider | 8-10s observed | No | Background refinement |
| Evidence verifier | Deterministic first, optional AI | deterministic first | No for optional AI | AI verifier refines evidence decisions only |
| Valuation | Deterministic | local | Yes | No AI arithmetic |

#### Acceptance criteria

- Provider timeout values are documented.
- Fast-path code and tests reflect that sold retrieval and optional AI verification do not block the initial result.
- Subject crop remains disabled or shadow-only unless measured latency meets target.
- Diagnostics expose timeout stage, provider name, elapsed time, and whether partial output was preserved.

### 4.4 Keep Grounding DINO Out of the Default CPU Fast Path

#### Problem

Grounding DINO validates the backend crop seam, but measured CPU warm latency is several seconds. That is too expensive for the core scan UX.

#### Required change

Document and enforce subject crop modes:

```text
disabled
shadow_debug
enabled_fast_path
manual_crop_fallback
```

Default should remain `disabled` or `shadow_debug` until latency targets are met.

#### Acceptance criteria

- CPU Grounding DINO is not enabled by default for fast scans.
- If enabled in shadow mode, original frame still proceeds when crop fails or times out.
- Debug output records crop decision, box, latency, model, and fail-open reason.
- A lighter detector, GPU worker, or manual crop fallback is evaluated before default enablement.

## 5. P1 Changes

### 5.1 Make Layer Boundaries Explicit

#### Required architecture split

```text
API layer:
- request validation
- auth/session/origin checks
- response projection

Workflow orchestration layer:
- stage ordering
- async/background updates
- progress state
- degraded/complete routing

Domain policy layer:
- product identity rules
- pricing query construction
- evidence relevance rules
- valuation policy
- suppression/degradation policy

Provider adapter layer:
- Serper Lens
- active marketplace provider
- sold marketplace provider
- optional AI verifier
- subject crop detector
```

#### Acceptance criteria

- Provider adapters do not decide final valuation safety.
- Valuation policy consumes only accepted evidence.
- Workflow layer does not contain marketplace-specific title cleanup rules unless delegated to domain policy.
- Contract projection is shared between sync and async paths.

### 5.2 Add End-to-end Golden Trace Dataset

#### Problem

Unit tests and fixture evals protect individual behaviors, but they do not fully prove the entire scan decision pipeline.

#### Required change

Add a small replayable golden trace dataset under:

```text
services/agent/tests/fixtures/golden_traces/
```

Each trace should capture:

```text
input metadata
recognition candidates
selected product identity
pricing query plan
raw active evidence
raw sold evidence
evidence decisions
valuation or degraded reason
warnings
diagnostics summary
```

Start with 10-20 representative traces.

#### Case coverage

- correct carded Hot Wheels item;
- low-confidence recognition but usable pricing;
- wrong Lens casting rejected or degraded;
- active evidence available, sold unavailable;
- sold evidence available but rejected as lot/set/loose/custom;
- high active asking outlier rejected;
- user identity correction and repricing;
- provider timeout with partial result;
- subject crop fail-open;
- background refinement updating a fast result.

#### Acceptance criteria

- Golden traces can be replayed locally without paid provider calls.
- Expected output includes both accepted and rejected evidence decisions.
- A trace fails if rejected evidence enters valuation.
- A trace fails if a degraded result exposes unsafe valuation.

### 5.3 Add Concurrency and Stale-update Tests

#### Required test cases

- Scan A sold refresh returns after Scan B starts; UI/progress for Scan B is not overwritten.
- User correction creates query version 2; query version 1 background sold refresh is rejected.
- AI verifier returns a new candidate after valuation; repricing happens only if the result matches current scan/query version.
- Provider timeout produces a degraded or partial result with diagnostics, not a silent success.
- Repeated correction request with same identity is idempotent or explicitly versioned.

#### Acceptance criteria

- Tests exist at service layer for job/progress state.
- Extension tests verify stale progress payloads are ignored or displayed only for the matching scan.
- Diagnostics include stale update rejection reason.

### 5.4 Split Heavy Optional Dependencies

#### Problem

`torch` and `transformers` are heavy dependencies. If subject crop is optional and not default, normal backend development should not require installing model dependencies.

#### Required change

Move optional crop dependencies into an extra:

```toml
[project.optional-dependencies]
crop = [
  "torch>=2.13.0",
  "transformers>=5.14.1",
  "pillow>=12.3.0"
]
```

Keep lightweight image handling only if it is used by default runtime paths.

#### Acceptance criteria

- Default backend install can run unit tests that do not require DINO.
- Crop-specific tests either skip cleanly when the extra is missing or run in a dedicated optional test target.
- README setup clearly states when to install crop extras.

## 6. P2 Changes

### 6.1 Keep Public Name and Internal Namespace Separate

Public display name:

```text
Whatnot FlipRadar
```

Internal package/repo namespace:

```text
flipradar
@flipradar/*
flipradar_agent
FLIPRADAR_*
```

Do not rename internal packages unless there is a strong reason. Renaming code namespaces creates churn and risk without improving the architecture.

README and docs should include the non-affiliation disclaimer:

```text
Whatnot FlipRadar is an independent engineering portfolio project and is not affiliated with, endorsed by, or sponsored by Whatnot.
```

### 6.2 Add Real Evaluation Metrics Before Adding More Features

Do not expand feature scope until at least one held-out benchmark exists.

Recommended next benchmark targets:

- unseen-image recognition top-1/top-3 accuracy;
- casting exact-match accuracy;
- identity field precision/recall/F1;
- irrelevant-comparable acceptance precision;
- valuation error against human-reviewed sold comps;
- degraded scan rate;
- fast estimate P50/P95;
- sold refinement P50/P95;
- AI verifier lift over deterministic evidence gate.

## 7. Suggested Implementation Order

### Slice 1: Documentation Consistency

- Update benchmark references.
- Remove or mark historical verification snapshots.
- Ensure README links only to current benchmark source.

### Slice 2: Scan Lifecycle Contract

- Add `docs/scan-lifecycle.md`.
- Identify existing scan/progress states.
- Add tests for stale updates and correction invalidation.

### Slice 3: Provider Budget Policy

- Add `docs/provider-budget-policy.md`.
- Confirm timeout values in code/config.
- Add diagnostics for timeout and partial-result behavior.

### Slice 4: Golden Trace Dataset

- Add trace fixture schema.
- Add replay test harness.
- Start with 10 representative traces.

### Slice 5: Optional Crop Dependency Cleanup

- Move DINO dependencies behind optional extra.
- Update setup docs.
- Make crop tests optional or skip-safe.

## 8. Engineering Acceptance Checklist

- Current verification numbers appear in one place only.
- Every scan update has a clear lifecycle transition.
- Background results cannot overwrite newer scans or corrected identities.
- Sold retrieval and optional AI verification do not block first usable estimate.
- CPU Grounding DINO is not default fast path.
- Provider failures preserve safe partial results.
- Valuation consumes only accepted evidence.
- Degraded results suppress unsafe valuation.
- Golden traces replay full pipeline behavior.
- Heavy optional model dependencies do not burden default development setup.

## 9. Interview Narrative This Enables

After this hardening pass, the project can be described as:

```text
Whatnot FlipRadar is a latency-aware pricing decision system for collectibles. It handles noisy visual recognition and marketplace data by separating workflow orchestration, provider adapters, domain policy, and deterministic valuation. The fast path returns safe evidence-backed guidance quickly, while sold comps and AI verification refine the result asynchronously. Stale update protection, degraded-result semantics, contract generation, and replayable golden traces make the system testable under real provider uncertainty.
```

This is the core story engineers and interviewers should be able to verify from the repository.
