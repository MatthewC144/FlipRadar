# FlipRadar AI Agent Layer Production-Grade Hardening PRD

> Status: Proposed  
> Date: 2026-08-04  
> Priority: P0  
> Project mode: Production-oriented portfolio project  
> Primary audience: Backend Engineer, AI Engineer, Product Engineer  
> Related documents: `docs/ai-agent-verifier-guide.md`, `docs/ai-agent-workflow-architecture.md`, `docs/architecture-layer-boundaries.md`, `docs/provider-budget-policy.md`, `docs/rfcs/scan-state-machine-and-trace.md`

## 1. Executive summary

FlipRadar currently uses a bounded AI-agent workflow:

```text
image recognition
→ product identity normalization
→ active/sold evidence retrieval
→ evidence relevance verification
→ deterministic valuation
→ optional AI refinement
```

The system intentionally assigns different responsibilities to AI and deterministic code:

```text
AI handles uncertainty:
- product identity
- evidence relevance
- candidate verification

Deterministic code owns:
- pricing policy
- valuation arithmetic
- max-bid calculation
- degradation safety
```

The architecture direction is correct, but the repository still needs stronger runtime evidence showing whether the AI layer materially improves quality, how much latency and cost it adds, and how the system safely degrades when models or providers fail.

This PRD does not expand the project by adding more autonomous agents. It deepens the current implementation so FlipRadar can demonstrate:

1. measurable AI-versus-deterministic trade-offs;
2. selective and explainable AI routing;
3. per-call latency, token, cost, fallback, and decision-change observability;
4. regression coverage from real marketplace noise;
5. correct asynchronous refinement under concurrency;
6. explicit provider failure and degradation behavior;
7. reproducible architecture and live-smoke evidence for portfolio and interview use.

## 2. Problem statement

### 2.1 Core problem

FlipRadar is not fundamentally an image-to-price LLM application. Its real problem is:

```text
How can the system turn uncertain visual recognition
and noisy marketplace listings into an explainable,
traceable valuation without allowing irrelevant evidence
to contaminate the result?
```

### 2.2 Current gaps

#### AI value is now measured for identity/query quality, but not yet for evidence relevance

The repository now supports deterministic normalization, OpenAI-backed identity normalization, conditional evidence verification, and multimodal candidate verification. The current benchmark compares those variants on the same human-labeled real-noisy-scan identity dataset.

The current 101-case identity/query eval can answer:

- whether Identity AI improves pricing-search readiness and critical-token recall;
- how often AI changes identity/query output;
- how much P50/P95 latency each recorded configuration adds in replayed/layered collection;
- whether full multimodal verification improves identity metrics enough to justify its latency.

The system still cannot honestly claim Evidence AI precision/recall because active/sold evidence accept/reject labels remain pending.

#### AI escalation is not yet represented as one explicit policy

Conditional AI behavior may currently be triggered by risk flags or node-specific conditions. Without one shared routing contract, the system cannot consistently explain:

```text
Why did this scan call AI?
Why was AI skipped on another scan?
Why was Identity AI selected for live identity cleanup while Evidence AI and full multimodal stayed out of the default synchronous path?
```

#### Fixed fixtures do not represent unseen marketplace noise

Fixture tests are valuable for regression prevention, but they cannot measure unseen visual-search errors, title drift, variant mismatch, lot contamination, or real active/sold provider disagreement.

#### Background refinement can race with newer user intent

AI evidence refinement, late sold retrieval, and user identity correction may run concurrently. A result produced for an old identity must never overwrite a newer corrected identity or valuation.

#### AI runtime observability is incomplete

The system must be able to trace model, prompt version, usage, cost, fallback, latency, decision impact, and whether valuation was recalculated. Rough cost estimates are insufficient.

## 3. Product goal

Build a measurable, explainable, and safely degradable AI verification layer that demonstrates production-oriented AI system design rather than simple API integration.

After this PRD is completed, FlipRadar must be able to answer:

```text
1. Under what conditions should AI run?
2. What does AI improve over the deterministic baseline?
3. How much latency and cost does AI add?
4. What happens when AI or a provider fails?
5. Can stale background results overwrite a corrected identity?
6. Can every valuation be traced back to accepted evidence?
7. Did a model or prompt upgrade improve quality?
```

## 4. Success criteria

### 4.1 Required shared-dataset comparison

All variants must run against the exact same immutable dataset version, case IDs, human labels, exclusion rules, and metric implementation.

Results from different dataset versions or different case subsets must not appear in the same comparison table.

The evaluation report must include the following matrix:

| Variant | Identity accuracy | Evidence precision | Evidence recall | Valuation contamination | P50 latency | P95 latency | Cost/scan |
|---|---:|---:|---:|---:|---:|---:|---:|
| Deterministic only | Required | Required | Required | Required | Required | Required | `$0` |
| Identity AI only | Required | Required | Required | Required | Required | Required | Required |
| Identity + conditional evidence AI | Required | Required | Required | Required | Required | Required | Required |
| Full multimodal verifier | Required | Required | Required | Required | Required | Required | Required |

The same report should additionally include:

- critical identity-token recall;
- evidence F1;
- AI escalation rate;
- decision-change rate;
- AI no-op rate;
- cost per changed decision;
- cost per prevented valuation contamination;
- fallback rate;
- timeout rate.

### 4.2 Routing

Every AI invocation must have stable routing reason codes, such as:

```text
candidate_conflict
low_identity_completeness
marketplace_wrapper_pollution
high_evidence_rejection_ratio
active_sold_price_divergence
high_value_item
variant_sensitive_identity
manual_deep_verification
```

Generic messages such as `risk detected`, `AI required`, or `low confidence` are not sufficient.

### 4.3 Observability

Every AI invocation must expose or persist:

- provider;
- model;
- prompt ID and version;
- schema version;
- input/output/reasoning/total token usage when available;
- estimated cost;
- latency;
- timeout or provider failure;
- fallback status;
- output parse status;
- whether the AI changed identity or evidence decisions;
- whether valuation was recalculated.

### 4.4 Dataset quality

The project has passed the original 50-case minimum and currently contains 105 raw real noisy scan cases, including 101 human-labeled identity cases and 4 excluded early cases. The next collection target is roughly 120 total raw scan cases before the next broad identity-labeling pass.

Each case must include:

- raw recognition candidates;
- expected identity;
- raw active and/or sold evidence;
- expected accepted/rejected evidence labels;
- one or more failure categories;
- expected valuation eligibility.

### 4.5 Concurrency safety

Automated tests must prove that a result created for an older identity cannot overwrite a newer user-corrected identity or pricing context.

### 4.6 Failure safety

AI provider failure, timeout, malformed output, missing API credentials, or unsupported provider configuration must never:

- remove an existing safe estimate;
- allow rejected evidence into valuation;
- allow AI to directly generate final prices or max bid;
- present active asking prices as sold market value.

## 5. Non-goals

This phase will not implement:

- multi-agent supervisor architecture;
- autonomous tool planning;
- model-controlled marketplace provider selection;
- model-generated final valuation;
- automated bidding, purchasing, or checkout;
- vector database or RAG without a proven retrieval need;
- fine-tuning;
- Kubernetes;
- microservice decomposition;
- Kafka, Temporal, or enterprise workflow infrastructure;
- mandatory SSE or WebSocket migration;
- multimodal verification on every scan;
- support for every collectible category.

## 6. Target architecture

```text
Chrome Extension
        │
        ▼
FastAPI API Boundary
        │
        ▼
LangGraph Scan Workflow
        │
        ├── Recognition Provider
        │
        ├── Identity Normalization
        │      ├── Deterministic baseline
        │      └── Optional AI normalizer
        │
        ├── Verification Routing Policy
        │      ├── Skip AI
        │      ├── Identity AI
        │      ├── Evidence AI
        │      └── Multimodal verifier
        │
        ├── Marketplace Retrieval
        │      ├── Active provider
        │      └── Sold provider
        │
        ├── Evidence Relevance Gate
        │      ├── Deterministic eligibility
        │      └── Conditional AI verification
        │
        ├── Deterministic Valuation Policy
        │
        └── Background Refinement
               ├── AI evidence refinement
               ├── Late sold refresh
               └── Identity correction protection
```

Cross-cutting components:

```text
Evaluation harness
Prompt/model versioning
Usage and cost trace
State sequence
Stale-write protection
Failure taxonomy
Regression fixtures
Provider fallback
```

## 7. Functional requirements

## FR-1: AI versus deterministic evaluation harness

### Objective

Create one evaluation framework that compares provider configurations against the same immutable labeled dataset.

### Required modes

```text
deterministic
identity_openai
identity_openai_conditional_evidence
full_ai_verification
```

Suggested command:

```bash
pnpm agent:eval:ai-comparison \
  --dataset real-noisy-scans-v1 \
  --modes deterministic,identity_openai,conditional_evidence,full_ai
```

### Dataset immutability requirements

Each evaluation run must record:

- dataset ID;
- dataset version;
- manifest SHA-256;
- ordered case IDs;
- label version;
- metric implementation version;
- excluded or ambiguous case IDs;
- provider/model/prompt versions.

The comparison runner must reject or clearly separate results when dataset hashes differ.

### Input structure

Each evaluation case must support at least:

```json
{
  "case_id": "hotwheels-001",
  "dataset_version": "real-noisy-scans-v1",
  "failure_categories": ["marketplace_wrapper_pollution"],
  "recognition_candidates": [],
  "expected_identity": {},
  "active_evidence": [],
  "sold_evidence": [],
  "expected_evidence_decisions": [],
  "expected_valuation_eligibility": true
}
```

### Required metrics

#### Identity metrics

- exact identity accuracy;
- critical-token recall for brand, year, casting, series, and variant;
- hallucinated critical-token rate;
- ambiguous-case abstention accuracy.

#### Evidence metrics

- precision;
- recall;
- F1;
- risky accepted evidence count;
- false rejection count;
- false acceptance count.

#### Valuation safety metrics

- valuation contamination count;
- valuation suppression correctness;
- active-proxy versus sold-backed classification accuracy;
- number of cases where incorrect evidence changed the valuation.

#### Operational metrics

- P50 latency;
- P95 latency;
- average cost per scan;
- AI escalation rate;
- decision-change rate;
- AI no-op rate;
- fallback and timeout rates;
- cost per changed decision;
- cost per prevented contamination.

### Required output

```text
reports/ai-comparison/<timestamp>.json
reports/ai-comparison/<timestamp>.md
```

The Markdown report must include the mandatory four-variant matrix from Section 4.1.

### Acceptance criteria

- All four variants can run against the same case list.
- Deterministic evaluation requires no API credentials.
- CI does not depend on live paid-provider calls.
- Mocked AI tests cover payload generation, structured output parsing, and fallback.
- Live AI evaluation is optional and produces explicit artifacts.
- Results from different dataset hashes cannot be silently merged.
- Every report records provider, model, prompt, and dataset versions.

## FR-2: Selective AI verification routing policy

### Objective

Centralize AI escalation decisions so that routing is explainable, measurable, and testable.

### Suggested interface

```python
class VerificationRoutingPolicyPort(Protocol):
    def decide(
        self,
        context: VerificationRoutingContext,
    ) -> VerificationRoutingDecision:
        ...
```

### Routing context

The context should include, when available:

```text
recognition_confidence
candidate_count
candidate_score_gap
identity_completeness
variant_sensitive_tokens
raw_evidence_count
accepted_evidence_count
rejected_evidence_count
evidence_rejection_ratio
sold_evidence_available
active_sold_price_divergence
price_dispersion
estimated_item_value
provider_degradation_flags
manual_deep_verification_requested
```

### Routing decision contract

```json
{
  "action": "skip",
  "reason_codes": [],
  "budget_class": "fast",
  "requested_verifiers": []
}
```

Supported actions:

```text
skip
identity_only
evidence_verify
candidate_multimodal_verify
deep_verify
```

Supported budget classes:

```text
fast
standard
deep
```

### Initial routing guidance

#### Skip AI

Skip optional AI when identity completeness is high, candidate conflict is low, evidence rejection ratio is low, sold evidence is adequate, dispersion is reasonable, and no variant-sensitive term requires deeper verification.

#### Identity AI

Escalate to Identity AI when recognition titles contain marketplace wrapper noise, important casting tokens are missing, titles are excessively long or page-oriented, deterministic normalization emits warnings, or identity completeness is low.

#### Evidence AI

Escalate to Evidence AI when deterministic evidence verification accepts risky rows, evidence rejection ratio is high, active/sold identity tokens disagree, listing form or variant is ambiguous, or active and sold prices diverge materially.

#### Multimodal candidate verifier

Escalate to multimodal verification when top candidates are close, top-1 confidence is low but multiple candidates remain plausible, the item exceeds a configured value threshold, a variant-sensitive token such as STH/TH/premium is present, or the user explicitly requests deep verification.

### Acceptance criteria

- Every AI call has one routing decision.
- Every non-skip decision includes at least one stable reason code.
- The policy is covered by deterministic unit tests.
- LangGraph nodes do not duplicate routing thresholds.
- Routing output is recorded in diagnostics or trace.
- Routing-policy failure defaults to skipping optional AI rather than blocking the scan.

## FR-3: AI usage, cost, and latency trace

### Objective

Record actual AI usage and impact instead of relying only on rough estimates.

### Suggested trace model

```json
{
  "call_id": "uuid",
  "scan_id": "uuid",
  "task_type": "identity_normalization",
  "provider": "openai",
  "model": "model-name",
  "prompt_id": "identity-normalizer",
  "prompt_version": "v3",
  "schema_version": "v1",
  "routing_reason_codes": [],
  "started_at": "",
  "latency_ms": 0,
  "input_tokens": 0,
  "output_tokens": 0,
  "reasoning_tokens": 0,
  "total_tokens": 0,
  "estimated_cost_usd": 0,
  "status": "success",
  "fallback_used": false,
  "decision_changed": false,
  "valuation_recalculated": false
}
```

Supported statuses:

```text
success
timeout
provider_error
parse_error
schema_error
fallback
skipped
```

### Cost calculation

Cost calculation must be centralized behind components such as:

```text
ModelPricingRegistry
AICostCalculator
```

Pricing metadata must include provider, model, pricing version, input-token price, output-token price, and reasoning-token treatment where applicable.

When usage is unavailable:

```text
estimated_cost_usd = null
usage_status = unavailable
```

The system must not fabricate precise token or cost values.

### Storage

Portfolio local mode may store trace records in SQLite or a sanitized JSONL debug file.

Trace storage must not include API keys, authorization headers, full base64 screenshots, or unsanitized private provider payloads.

### Acceptance criteria

- Every AI call has a trace record.
- Timeout and fallback calls are also recorded.
- Evaluation reports can aggregate cost and latency from traces.
- AI no-op rate can be computed.
- Cost per changed decision can be computed.
- Cost per prevented contamination can be computed when ground truth is available.
- Extension diagnostics may expose a summary while full traces remain backend-only.

## FR-4: Real noisy scan regression dataset

### Objective

Create a regression dataset based on real Lens, active-provider, and sold-provider output.

### Dataset size

Minimum:

```text
50 cases
```

Current:

```text
105 raw cases
101 human-labeled identity cases
4 excluded early cases
```

Next target:

```text
~120 raw cases before the next broad identity-labeling pass
```

### Required failure taxonomy

Cases should cover at least 12 of the following categories:

```text
marketplace_wrapper_pollution
casting_token_loss
year_mismatch
series_mismatch
color_variant_mismatch
mainline_premium_mismatch
sth_th_contamination
loose_carded_mismatch
lot_or_multipack
custom_or_modified
damaged_packaging
duplicate_listing
wrong_casting
top1_wrong_top3_correct
all_candidates_wrong
sold_zero_result
active_sold_divergence
provider_timeout
high_price_outlier
ambiguous_variant
```

### Suggested repository structure

```text
services/agent/tests/fixtures/real-noisy-scans/
  manifest.json
  cases/
    hotwheels-001.json
    hotwheels-002.json
```

### Suggested case structure

```json
{
  "case_id": "hotwheels-001",
  "source": "sanitized-live-scan",
  "failure_categories": [],
  "label_confidence": "confirmed",
  "recognition": {
    "raw_candidates": [],
    "expected_candidate": ""
  },
  "identity": {
    "expected_brand": "",
    "expected_year": "",
    "expected_casting": "",
    "expected_series": "",
    "expected_variant": "",
    "expected_pricing_keyword": ""
  },
  "evidence": {
    "active": [],
    "sold": [],
    "expected_decisions": []
  },
  "valuation": {
    "eligible": true,
    "expected_evidence_kind": "sold_transaction"
  }
}
```

### Labeling rules

- Human review defines ground truth.
- Current system output must not automatically become ground truth.
- Uncertain exact variants must be labeled ambiguous.
- Ambiguous cases must not be forced into exact-match accuracy.
- Label confidence values are `confirmed`, `probable`, or `ambiguous`.

### Acceptance criteria

- At least 50 cases exist.
- At least 12 failure categories are represented.
- Every evidence row has an expected accept/reject label.
- Dataset artifacts are sanitized.
- The evaluation harness can run the dataset directly.
- New real failures are converted into regression cases.

## FR-5: Background stale-write prevention

### Objective

Prevent AI refinement, late sold retrieval, and retries from overwriting newer identity or pricing state.

### Required background context

Each background operation must carry:

```text
scan_id
operation_id
parent_sequence
identity_version
pricing_query_fingerprint
operation_type
started_at
```

### Pricing query fingerprint

The fingerprint should be generated from stable normalized fields such as:

- normalized identity;
- primary pricing query;
- alternative query;
- candidate identifier;
- product form;
- variant-sensitive fields.

### Write validation

Before writing a background result, the service must reload current progress and validate:

```text
scan_id matches
current sequence is not older than parent sequence
identity_version matches
pricing query fingerprint matches
operation has not already been applied
```

When validation fails:

```text
discard stale result
record stale_write_rejected trace event
do not update evidence or valuation
```

### Required test scenarios

#### Scenario A: User correction wins

```text
scan starts with identity A
→ late sold request for A starts
→ user corrects identity to B
→ pricing for B completes
→ late sold A returns
→ A result is discarded
```

#### Scenario B: AI refinement returns after correction

```text
AI evidence refinement for A starts
→ user corrects identity to B
→ AI result for A returns
→ AI result for A is discarded
```

#### Scenario C: Late sold and AI refinement finish in reverse order

The final state must remain monotonic, use the newest identity, avoid duplicate evidence, and preserve trace records for both operations.

#### Scenario D: Duplicate retry

The same operation may be retried but must not duplicate evidence, sequence increments, or valuation updates.

#### Scenario E: Process restart

When sufficient operation context is unavailable, the system must skip safely and record a recovery warning rather than guessing the prior query.

### Acceptance criteria

- All scenarios have automated tests.
- A stale result cannot modify identity, evidence, or valuation.
- Stale rejection has a stable reason code.
- Background writes do not rely only on `scan_id`.
- Sequence remains monotonic per scan.
- Duplicate operations are idempotent.

## FR-6: Failure and degradation matrix

### Objective

Define consistent behavior for provider, model, persistence, and contract failures.

### Required matrix

| Failure | Expected behavior |
|---|---|
| Recognition timeout | Return retryable degraded result; do not invent identity |
| Recognition zero candidate | Suppress valuation and expose identification failure |
| Identity AI timeout | Use deterministic identity fallback |
| Identity AI malformed JSON | Record parse failure and use deterministic fallback |
| Evidence AI timeout | Retain deterministic evidence decisions |
| Evidence AI rejects all evidence | Follow explicit suppression/retention policy; never value rejected rows |
| Candidate verifier timeout | Retain fast estimate |
| Active succeeds, sold times out | Return active asking proxy with warning |
| Sold succeeds, active fails | Continue with sold-backed valuation |
| Active and sold both fail | Return degraded result without valuation |
| All evidence rejected | Suppress valuation |
| Provider rate limit | Apply bounded retry or explicit degradation according to provider policy |
| SQLite write failure | Return result when possible, but expose persistence degradation |
| Unsupported provider configuration | Use deterministic fallback and diagnostics |
| Missing API key | Use deterministic fallback |
| AI cost budget exceeded | Skip optional AI and retain deterministic baseline |
| Background result is stale | Discard and record trace reason |
| Contract parsing failure | Return explicit error; do not use unsafe partial payload |

### Stable domain error codes

```text
recognition_timeout
recognition_no_candidate
identity_provider_timeout
identity_provider_parse_error
evidence_verifier_timeout
all_evidence_rejected
active_provider_unavailable
sold_provider_unavailable
valuation_suppressed
ai_budget_exceeded
background_result_stale
persistence_degraded
```

### Retry policy

Retry only transient conditions:

```text
timeout
temporary network error
429 rate limit
selected 5xx responses
```

Do not automatically retry:

```text
schema error
malformed model output
invalid provider configuration
identity gate failure
all evidence rejected
```

Retries must be bounded, carry attempt counts, fit within stage budgets, avoid blocking the fast estimate, and remain idempotent.

### Acceptance criteria

- The failure matrix is documented in a runbook.
- Each P0 failure has a unit or integration test.
- Degraded responses contain user-visible warnings and machine-readable reason codes.
- AI failure cannot erase a safe estimate.
- Active asking prices remain explicitly labeled as proxy evidence.

## FR-7: Architecture deep-dive document

### Objective

Create an interview-ready deep dive at:

```text
docs/ai-agent-system-deep-dive.md
```

### Required sections

- problem decomposition;
- AI versus deterministic responsibility boundary;
- alternatives considered: deterministic-only, LLM-everywhere, bounded conditional AI, multi-agent;
- routing and budget policy;
- fast estimate and asynchronous refinement;
- sequence and stale-write protection;
- evaluation results using the four-variant matrix;
- failure and degradation model;
- trigger-based scaling path for queues, Postgres, workers, and service separation;
- current implementation versus future design.

### Acceptance criteria

- Includes at least one workflow diagram.
- Includes at least one race/sequence diagram.
- Includes actual benchmark data.
- Avoids unverifiable production claims.
- Supports a 10–15 minute interview deep dive.

## FR-8: Reproducible live-provider smoke trace

### Objective

Preserve sanitized evidence that a real scan passes through the complete workflow.

### Required trace fields

```text
scan_id
capture metadata
recognition provider
raw candidate count
selected identity
routing decision
active query
sold query
provider latency
raw evidence count
accepted evidence count
rejected evidence count
valuation evidence kind
AI invocation status
fallback status
total latency
warnings
final state
```

### Suggested package

```text
docs/evidence/live-scan-001/
  README.md
  trace.json
  sanitized-provider-summary.json
  evaluation-notes.md
  optional-redacted-screenshot.png
```

### Privacy requirements

Do not store API keys, authorization headers, session tokens, private extension secrets, unsanitized private URLs, or unreviewed raw provider payloads.

### Acceptance criteria

- At least one active-first plus late-sold trace exists.
- At least one conditional AI skip or fallback trace exists.
- All stages have timing information.
- Trace evidence maps back to the architecture deep dive.
- Live smoke evidence is not treated as a deterministic CI gate or an accuracy guarantee.

## 8. Prompt and model versioning

Every AI task must define:

```text
prompt_id
prompt_version
schema_version
provider
model
timeout
max_output_tokens
```

Prompt modifications must increment the prompt version and rerun relevant evaluation. Existing versions must remain traceable.

## 9. Data and contract requirements

### Additive changes

Changes to shared contracts should remain additive and optional. Do not remove or rename current state, sequence, timing, diagnostics, or evidence-decision fields during this phase.

Suggested optional fields:

```text
ai_summary?: AIInvocationSummary
verification_routing?: VerificationRoutingDecision
identity_version?: integer
pricing_query_fingerprint?: string
background_operation_id?: string
```

Full AI call traces may remain backend-only while the Extension receives a summary.

All schema changes must pass:

```bash
node packages/contracts/scripts/generate-contracts.mjs --check
```

## 10. Security and privacy requirements

- Provider credentials remain backend-only.
- The Extension never receives API credentials.
- AI traces exclude authorization headers and secrets.
- Screenshot sharing follows explicit provider configuration.
- Debug provider payload capture remains opt-in.
- Live fixtures are sanitized before commit.
- Screenshot retention is documented.
- Users can clear scan history and debug captures.

## 11. Performance and budget requirements

### Fast path

The first usable estimate must not wait for multimodal verification, conditional Evidence AI, or slow sold retrieval.

Engineering targets:

```text
P50 fast estimate < 2 seconds
P95 fast estimate < 4 seconds
```

These are targets and must not be presented as achieved until measured.

### Background path

AI refinement and late sold retrieval may be slower, but must not block the fast result. Each has an independent timeout, budget, operation ID, and stale-write validation.

### AI budget

Support per-scan budget classes:

```text
fast
standard
deep
```

When budget is exceeded:

```text
skip optional AI
retain deterministic baseline
record ai_budget_exceeded
```

Budget exhaustion must not fail the whole scan.

## 12. Testing requirements

### Unit tests

Cover routing policy, cost calculator, token parser, prompt versioning, identity version, query fingerprint, stale-write validation, retry classification, and domain error mapping.

### Provider tests

Using mocked clients, cover valid structured responses, malformed JSON, missing fields, timeout, 429, 500, partial usage objects, and unavailable usage objects.

### Workflow tests

Cover deterministic-only scan, identity fallback, conditional skip, conditional escalation, evidence changed with deterministic revaluation, evidence unchanged with baseline retained, candidate timeout, active-first then late sold, stale late-sold result, stale AI refinement, and duplicate background operation.

### Evaluation tests

CI runs deterministic fixture evaluation. Live AI evaluation is optional, produces artifacts, and records provider/model/prompt versions.

## 13. Observability requirements

Each scan should expose or persist:

```text
scan_id
sequence
state
emitted_by
parent_sequence
identity_version
pricing_query_fingerprint
stage
provider
effective_provider
fallback
duration_ms
routing_reason
evidence_counts
AI usage
valuation source
warning codes
```

The system must be able to answer:

```text
Which stage was slowest?
Which provider timed out?
Why was AI called?
Did AI change identity or evidence?
Was valuation recalculated?
Was a stale background result rejected?
Did the final valuation use sold or active evidence?
```

## 14. Milestones

### Milestone 1: Measurement foundation

Deliver AI invocation trace, prompt/model versioning, token/cost calculation, and routing decision contract.

### Milestone 2: Evaluation dataset

Deliver at least 50 real noisy cases, failure taxonomy, manifest, and deterministic baseline report.

### Milestone 3: AI comparison harness

Deliver multi-mode CLI, JSON report, Markdown report, and the mandatory four-variant matrix.

### Milestone 4: Routing and background safety

Deliver centralized routing, identity version, query fingerprint, stale-write protection, and concurrency tests.

### Milestone 5: Failure hardening

Deliver failure/degradation matrix, stable domain errors, retry policy, and fallback tests.

### Milestone 6: Portfolio evidence

Deliver architecture deep dive, benchmark report, sanitized live smoke trace, and README summary updates.

## 15. Definition of done

- [ ] At least 50 real noisy regression cases exist.
- [ ] Deterministic and all AI variants run against the same immutable dataset.
- [ ] The comparison report includes the required four-variant matrix.
- [ ] The report includes quality, contamination, P50/P95 latency, and cost per scan.
- [ ] Every AI call has a routing reason.
- [ ] Every AI call records model and prompt version.
- [ ] Usage, latency, fallback, and decision-change traces exist.
- [ ] AI no-op rate can be calculated.
- [ ] Cost per changed decision can be calculated.
- [ ] Background operations carry identity version and query fingerprint.
- [ ] Stale late-sold results are rejected.
- [ ] Stale AI refinement results are rejected.
- [ ] Duplicate background operations are idempotent.
- [ ] The failure/degradation matrix is complete.
- [ ] AI failure cannot erase a safe estimate.
- [ ] Rejected evidence never enters valuation.
- [ ] Active asking prices remain labeled as proxy evidence.
- [ ] Architecture deep dive is complete.
- [ ] At least one sanitized live smoke trace exists.
- [ ] Contract drift, backend tests, and Extension tests pass.

## 16. Resume and interview outcomes

After completion, the repository should support truthful claims such as:

> Designed a bounded LangGraph AI workflow that uses models selectively for product identity and marketplace-evidence verification while keeping financial valuation deterministic and auditable.

> Built a risk-based AI routing layer that escalates only ambiguous or high-risk scans, reducing unnecessary multimodal calls while preserving deterministic fallbacks.

> Developed an evaluation harness comparing deterministic and model-backed verification across identity accuracy, evidence precision/recall, valuation contamination, latency, and per-scan cost.

> Implemented asynchronous AI and sold-price refinement with monotonic state sequencing, idempotent background updates, and stale-result rejection after user identity corrections.

> Added per-call model, prompt, token, latency, cost, fallback, and decision-change tracing to measure whether AI invocations materially improved pricing evidence.

## 17. Final product principle

FlipRadar should not measure progress by the number of AI features added.

The project is complete when:

```text
Every AI call has a reason.
Every AI decision is traceable.
Every model upgrade is measurable.
Every provider failure degrades safely.
Every valuation maps back to accepted evidence.
Every background update respects newer user intent.
```
