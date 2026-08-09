# FlipRadar AI Agent System Deep Dive

> Status: production-oriented portfolio artifact
> Last updated: 2026-08-09
> Scope: current AI-agent layer, 101-case human-labeled AI evaluation, routing trade-offs, and interview narrative
> Related docs: `docs/ai-agent-layer-production-hardening-prd.md`, `docs/ai-agent-verifier-guide.md`, `docs/ai-agent-workflow-architecture.md`, `docs/provider-budget-policy.md`, `docs/rfcs/scan-state-machine-and-trace.md`, `docs/evidence/ai-evals/real-noisy-scan-comparison/comparison-report.md`, `docs/evidence/ai-evals/runtime-evidence-fast-guard.md`

## 1. Executive summary

FlipRadar is a Chrome-first decision-support tool for live commerce scanning. It turns a captured video frame into a resale-pricing estimate by combining visual search, LangGraph orchestration, marketplace evidence retrieval, optional AI verification, and deterministic valuation.

The important design decision is that AI is not the pricing engine.

```text
AI handles uncertainty:
- noisy product identity
- candidate ambiguity
- comparable-evidence relevance

Deterministic code handles safety:
- pricing query policy
- sold-first / active-proxy valuation rules
- max-bid arithmetic
- degraded-state behavior
- never auto-bid / never auto-order
```

This makes the project an AI system rather than a simple API wrapper. The architecture is designed to answer:

```text
When should AI run?
What does it improve?
How much latency and cost does it add?
How does the system degrade when AI or providers fail?
Can every valuation be traced back to accepted evidence?
```

The current measured conclusion is:

```text
Use Identity AI as the live default identity-cleanup layer.
Keep Evidence AI as a deferred research seam.
Keep full multimodal verification out of the default synchronous scan path.
```

That decision is based on the current 101-case real-noisy-scan comparison report. The report shows that Identity AI improves search readiness and critical-token recall with a much better latency trade-off than full multimodal verification.

## 2. Problem decomposition

FlipRadar's core problem is not just image recognition. A scan fails when any of these steps contaminates the final estimate:

1. The captured frame does not show the item clearly.
2. Visual search returns noisy or wrong titles.
3. A noisy title becomes a bad pricing keyword.
4. Marketplace retrieval returns lots, multipacks, wrong castings, wrong variants, or inflated active listings.
5. Irrelevant evidence enters valuation.
6. A slow sold provider blocks the user from seeing a fast estimate.
7. A late background result overwrites a newer corrected identity.

The AI-agent layer is therefore focused on reducing uncertainty before deterministic pricing runs.

```mermaid
flowchart TD
  A["Frame uncertainty"] --> B["Recognition candidates"]
  B --> C["Identity uncertainty"]
  C --> D["Pricing query"]
  D --> E["Marketplace evidence"]
  E --> F["Evidence relevance uncertainty"]
  F --> G["Deterministic valuation"]
  G --> H["Decision-support UI"]

  C -. "Identity AI improves title cleanup" .-> C1["Cleaner product identity"]
  F -. "Evidence AI can filter noisy comps" .-> F1["Accepted / rejected evidence"]
  B -. "Multimodal verifier can resolve candidate conflict" .-> B1["Candidate selection"]
```

## 3. System architecture

The live scan path is orchestrated by LangGraph, but provider implementations are injected behind ports. This keeps the graph stable while allowing providers and AI strategies to change.

```mermaid
flowchart TD
  EXT["Chrome Extension<br/>Manual Scan"] --> API["FastAPI boundary<br/>session + contract validation"]
  API --> LG["LangGraph scan workflow"]

  LG --> R["recognize_item<br/>Serper Lens / fixture"]
  R --> N["normalize_identity<br/>deterministic or Identity AI"]
  N --> Q["build_pricing_query_plan<br/>deterministic"]
  Q --> A["retrieve active listings<br/>Serper Shopping"]
  Q --> S["retrieve sold listings<br/>Apify eBay provider"]
  A --> EV["verify_evidence_relevance<br/>deterministic or Evidence AI"]
  S --> EV
  EV --> V["calculate_valuation<br/>deterministic"]
  V --> UI["Dashboard<br/>active proxy / sold-backed result + warnings"]
  V --> BG["Background refinement<br/>late sold / optional AI"]
  BG --> SAFE["stale-write validation<br/>identity version + query fingerprint"]
  SAFE --> UI
```

### Layer boundary

| Layer | Responsibility | AI allowed? | Safety boundary |
|---|---|---:|---|
| Extension | capture frame, show result/history/diagnostics | No provider secrets | Never receives API keys |
| API | validate request, create scan job, expose progress | No business logic | Contract-safe error mapping |
| LangGraph workflow | order scan stages and emit progress | Coordinates AI nodes | Does not hard-code provider payload details |
| Provider adapters | call Serper, Apify, OpenAI, fixtures | Yes | Must translate into provider-neutral contracts |
| Domain policy | identity/query/evidence/valuation policy | Consumes AI output | Owns deterministic valuation and suppression |
| Observability | traces, timings, routing reasons, costs | Records AI impact | No secrets or base64 payloads in committed docs |

## 4. AI versus deterministic responsibility boundary

The system deliberately gives AI bounded tasks.

### AI can do

- Turn noisy visual-search titles into cleaner product identity.
- Preserve important Hot Wheels tokens such as casting, year, series, color, premium/mainline, and rarity when supported by evidence.
- Explain uncertainty and return structured warnings.
- Review active/sold evidence relevance in experimental paths.
- Optionally verify whether a screenshot matches one of the existing recognition candidates.

### AI cannot do

- Invent a price.
- Calculate estimated net profit.
- Calculate final max bid.
- Treat active asking prices as sold market value.
- Override rejected-evidence rules silently.
- Auto-bid, auto-buy, or perform any transaction.

This boundary is the strongest interview point: the model helps where rules are brittle, while deterministic code owns the money math.

## 5. Current AI verifier layers

FlipRadar has three separate AI-capable seams. They are intentionally independent.

| Layer | Runtime switch | Input | Output | Current recommendation |
|---|---|---|---|---|
| Identity AI | `FLIPRADAR_IDENTITY_PROVIDER=identity_ai` | Recognition candidate titles | Normalized identity + pricing keyword | Enable for live scan |
| Evidence AI | `FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER=openai` or conditional mode | Active/sold listing rows | Accepted/rejected evidence decisions | Keep as deferred research/eval seam |
| Candidate / image verifier | `FLIPRADAR_VERIFIER_PROVIDER=openai` | Captured frame + top candidates | Confirmed candidate or ambiguous | Use selectively, not default |

### Identity AI

Identity AI addresses the highest-leverage failure: bad pricing keywords.

Example noisy input:

```text
Amazon.com: Hot Wheels Premium - Fast & Furious - Furious 7 - 2/5 - 1967 Chevy Camaro Offroad...
```

Desired normalized output:

```text
hot wheels fast furious 1967 chevy camaro offroad premium
```

Without this cleanup, pricing providers can search for irrelevant wrapper terms such as marketplace names, shipping text, collection-update text, or page titles. That causes wrong active listing prices and wrong sold evidence.

### Evidence AI

Evidence AI reviews retrieved marketplace rows. Its job is to prevent valuation contamination.

Example risk:

```text
Target item:
Hot Wheels Bad To The Blade Treasure Hunt

Bad evidence:
HOT WHEELS NFTH SERIES PHYSICAL REDEMPTION BAD TO THE BLADE
Bad to the Blade NFT Series 31
```

Those rows may share words with the target item, but they are not the same valuation class. Evidence AI can potentially help here, but it is no longer treated as a near-term mainline feature because the labeling burden is high and generic semantic reasoning may still be unreliable on repeated castings, rare variants, customs, and seller-title noise.

### Candidate / image verifier

The multimodal verifier can inspect the captured image and choose among existing recognition candidates. It is not allowed to invent a new product outside the candidate set.

This is powerful, but expensive and slow. It belongs behind selective routing:

- high-value item;
- top candidates conflict;
- title evidence is weak;
- user manually requests deeper verification;
- dataset-collection mode.

## 6. Routing and budget policy

FlipRadar uses a "fast safe estimate first" product strategy.

```text
Fast path:
capture → recognition → identity → active pricing → deterministic valuation

Background / optional path:
late sold retrieval → optional evidence verification → stale-write check → refinement
```

### Why not run every AI layer on every scan?

Because live commerce has a hard UX constraint: the user needs an estimate while the item is still on screen.

Full multimodal verification produced better identity metrics in the existing benchmark, but its P50/P95 latency is too high for the default path. Evidence AI may improve filtering in the future, but it is label-heavy and not reliable enough to justify becoming the next mainline task. Identity AI gives the best near-term trade-off because it improves the query before both active and sold retrieval.

### Current recommended live configuration

```env
FLIPRADAR_IDENTITY_PROVIDER=identity_ai
FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER=deterministic
FLIPRADAR_VERIFIER_PROVIDER=deterministic
```

This means:

- use AI for product-name / pricing-keyword cleanup;
- keep evidence relevance deterministic while Evidence AI remains a research seam;
- keep image verification deterministic or manual until latency is acceptable;
- keep valuation deterministic in all modes.

## 7. Evaluation results

The current AI readout uses the merged human-labeled real-noisy-scan comparison report:

- Dataset: `real-noisy-scans` / `real-noisy-scans-v1`
- Manifest SHA-256 used by the report: `cc8afd8bbb20c903d866ce272d7598d1eced8708eca0b8c8cf54c8e7298f6488`
- Evaluated identity cases: 101
- Excluded cases: 4
- Evidence metrics status: `pending_human_evidence_labels`

This replaces the earlier 51-case readout after the second human-label batch was merged. Evidence-row accept/reject labels are still pending, so the benchmark focuses on identity normalization, pricing keyword quality, and AI routing latency.

### Four-mode identity/query benchmark

| Variant | Exact keyword | Search-ready | Casting hit | Critical token recall | Query extra rate | Decision change | P50 ms | P95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| deterministic | 5.9% | 19.8% | 73.3% | 66.0% | 22.9% | 0.0% | 1034 | 2035 |
| identity_ai | 10.9% | 31.7% | 72.3% | 70.5% | 24.3% | 71.3% | 2 | 5 |
| identity_conditional_evidence_ai | 10.9% | 31.7% | 72.3% | 70.5% | 24.3% | 71.3% | 1 | 4043 |
| full_multimodal_verifier | 12.9% | 33.7% | 74.3% | 72.7% | 22.6% | 72.3% | 6463 | 12116 |

Important interpretation:

- Exact keyword is intentionally strict and often too harsh for marketplace search.
- Search-ready is more relevant to pricing because it asks whether the query preserves critical terms without excessive noise.
- Identity AI improves search-ready from 19.8% to 31.7%.
- Identity AI improves critical-token recall from 66.0% to 70.5%.
- Identity AI does not dominate every metric: deterministic has a slightly higher casting-hit rate in this 101-case run, so the product argument is specifically about pricing-query readiness and token preservation, not blanket superiority.
- Full multimodal improves further, but its latency cost is much higher.
- The very low `identity_ai` replay latency reflects cached/layered dataset snapshots, not guaranteed first-call production OpenAI latency.
- Evidence metrics are not complete because active/sold evidence accept/reject labels are still pending.

### Conditional routing benchmark

| Policy | Route | Search-ready | Exact keyword | Token recall | Avg accumulated ms | P50 ms | P95 ms | Selected variants |
|---|---|---:|---:|---:|---:|---:|---:|---|
| deterministic_only | deterministic | 19.8% | 5.9% | 66.0% | 1080 | 1034 | 2035 | deterministic: 101 |
| deterministic_then_identity_ai | deterministic → identity_ai | 32.7% | 13.9% | 70.7% | 1179 | 1046 | 2053 | deterministic: 20, identity_ai: 81 |
| deterministic_then_identity_ai_then_full_multimodal | deterministic → identity_ai → full_multimodal_verifier | 34.7% | 15.8% | 72.9% | 4613 | 1613 | 13168 | deterministic: 20, identity_ai: 13, full_multimodal_verifier: 68 |

This explains the current product choice:

```text
Identity AI captures most of the measurable improvement without paying the full multimodal latency cost.
```

### Current failure-shape readout

The 101-case dataset also makes the remaining problem clearer. Most failures are not simple marketplace-wrapper cleanup anymore; they are Hot Wheels variant ambiguity problems.

| Failure bucket | Cases | What it means for the next iteration |
|---|---:|---|
| series_mismatch | 77 | Preserve series / line signals more deliberately before pricing. |
| ambiguous_variant | 67 | Do not over-trust one title when several plausible variants exist. |
| year_mismatch | 46 | Separate release year, casting year, and listing year more carefully. |
| color_variant_mismatch | 27 | Color should become a stronger but still evidence-bounded query anchor. |
| casting_token_loss | 23 | Recognition acquisition still loses important model tokens; identity cleanup cannot recover what is absent. |
| sold_zero_result | 22 | Query/evidence provider behavior still needs follow-up, especially for narrow variants. |

The key product implication is that the next eval improvement should focus on candidate acquisition and variant-aware query construction, not broad Evidence AI rollout.

## 8. Why `identity_ai` is the selected live strategy

The live strategy is not "use the most accurate AI path." It is "maximize useful pricing quality under live-scan latency and cost constraints."

### Reasons to select Identity AI

1. It attacks the earliest high-leverage error.

   If the pricing keyword is wrong, both active and sold providers are wrong. Improving identity before retrieval improves every downstream stage.

2. It is text-only.

   It does not need to send screenshots to OpenAI, which keeps cost, privacy exposure, and latency lower than multimodal verification.

3. It improves search readiness.

   The current 101-case eval shows search-ready improvement from 19.8% to 31.7% for the standalone Identity AI variant, and 32.7% for the conditional deterministic→Identity AI routing policy.

4. It preserves deterministic valuation.

   Even when AI cleans the identity, valuation still depends on accepted marketplace evidence and deterministic arithmetic.

5. It fails safely.

   Missing API key, timeout, malformed output, or provider error falls back to deterministic identity normalization.

### Why Evidence AI is deferred

Evidence AI is intentionally deferred as a research seam. It needs completed evidence labels before becoming a credible live feature, and the hardest cases are exactly where Hot Wheels pricing is most ambiguous: repeated castings, multiple series, STH/TH/RLC/chase variants, customs, color variants, card variants, loose versus carded items, and seller-title noise.

For common items, deterministic evidence filtering is usually good enough once Identity AI produces a decent pricing keyword. For the difficult long-tail cases, Evidence AI may still be unstable without a much larger labeled benchmark.

Current position:

```text
Evidence AI remains an abstraction and future benchmark candidate.
It is not the next production-oriented build milestone.
Continue collecting toward the 120-case target before the next broad identity-labeling pass.
```

### What replaced broad Evidence AI rollout in the fast path

The evidence-labeling work still produced a useful production improvement. Instead of enabling Evidence AI for every live scan, the project used the labeled/audited data to identify a narrower risk pattern:

```text
Most active rows are normal low-price asking prices.
The dangerous failures are concentrated in the high-price tail.
```

The balanced evidence-labeling audit showed many additional rows could be accepted for coverage, but the highest-risk rows were expensive variants where title overlap alone was misleading. Examples include base casting queries accidentally accepting RLC, STH, premium, chase, convention, NFT, or other high-price variant/channel rows.

The runtime decision was therefore:

```text
Keep Evidence AI as a seam.
Do not pay LLM latency on every evidence row.
Promote only the learned high-risk pattern into a local deterministic fast guard.
```

The current deterministic evidence verifier now adds two high-price guards:

| Guard | Trigger | Purpose |
|---|---|---|
| `high_active_asking_variant_signal_not_in_identity` | Active asking row is at least `$50` and the title contains a high-price signal not present in the normalized identity. | Prevents a normal casting query from accepting rare/premium/RLC/STH/chase evidence. |
| `high_active_asking_distinctive_identity_gap` | Active asking row is at least `$50` and the title lacks enough distinctive identity tokens. | Prevents short overlapping titles from driving valuation with inflated evidence. |

This is a good interview example because it shows the project did not treat AI as magic. The workflow used AI/eval infrastructure to discover where rules were failing, then converted the finding into a cheaper deterministic guard when that was the better latency and reliability trade-off.

Measured local speed impact:

```text
1,640 evidence rows checked in about 37ms.
Average cost: about 0.023ms per row.
```

So the scan path remains provider-bound, not verifier-bound.

### Why full multimodal is not the default yet

Full multimodal verification improves some identity metrics, but the current benchmark shows a much larger latency cost:

- full multimodal P50: 6463ms;
- full multimodal P95: 12116ms.

That is too slow for every live scan. It is better suited for:

- manual deep verification;
- high-value or high-risk items;
- dataset collection;
- background refinement;
- future provider/model comparison.

## 9. Failure and degradation model

The system is designed so optional AI failure does not erase safe output.

| Failure | Expected behavior |
|---|---|
| Missing OpenAI key | Use deterministic fallback and record provider fallback |
| Identity AI timeout | Use deterministic identity |
| Identity AI malformed JSON | Record parse failure and use deterministic identity |
| Evidence AI timeout | Retain deterministic evidence decisions |
| Candidate verifier timeout | Retain fast estimate |
| Active succeeds, sold is slow | Show active asking proxy with warning |
| Sold succeeds, active fails | Use sold-backed valuation |
| Active and sold both fail | Return degraded result without valuation |
| Rejected evidence exists | Show diagnostics, but never use it for valuation |
| Background result is stale | Discard it and record stale-write reason |

The user-visible result must remain explicit:

```text
active listing = seller asking price proxy
sold listing = stronger market evidence
AI output = identity/evidence support, not final price authority
```

## 10. Background refinement and stale-write protection

Late sold retrieval and optional AI refinement may finish after the UI already has a fast active-backed estimate. This creates a race: a result for an old identity must not overwrite a newer corrected identity.

FlipRadar protects this with:

- `scan_id`;
- monotonic `sequence`;
- `identity_version`;
- `pricing_query_fingerprint`;
- background `operation_id`;
- idempotent duplicate-operation checks.

```mermaid
sequenceDiagram
  participant U as User
  participant E as Extension
  participant S as ScanService
  participant A as Active Provider
  participant L as Late Sold Provider
  participant DB as Progress Store

  U->>E: Click Scan
  E->>S: POST /scans with frame
  S->>DB: Save captured sequence 0
  S->>A: Retrieve active evidence for identity A
  A-->>S: Active evidence returns
  S->>DB: Save fast estimate sequence 2, identity_version A1
  S->>L: Start late sold lookup for query fingerprint QA
  U->>E: Correct/select different identity B
  E->>S: Apply correction
  S->>DB: Save identity B, sequence 3, fingerprint QB
  L-->>S: Late sold result for old query QA
  S->>DB: Validate scan_id + identity_version + fingerprint
  DB-->>S: Reject stale write
  S-->>E: Preserve current identity B result
```

This is an important production-oriented detail: asynchronous AI and provider calls are allowed, but they cannot violate newer user intent.

## 11. Observability and traceability

The system is expected to expose or persist enough information to debug a scan:

- scan ID;
- sequence;
- provider requested and effective provider;
- routing decision and reason codes;
- selected identity;
- pricing keyword;
- active/sold query;
- raw, accepted, and rejected evidence counts;
- rejection reasons;
- stage timings;
- AI model and prompt version;
- fallback status;
- whether AI changed the decision;
- whether valuation was recalculated.

The product should be able to answer:

```text
Which stage was slowest?
Why was AI called or skipped?
Did AI change identity?
Did the final valuation use active or sold evidence?
Was any stale background result rejected?
```

## 12. Current implementation versus future design

### Current implementation

- LangGraph scan workflow exists.
- Provider abstraction exists for recognition, identity, evidence, active pricing, sold pricing, and candidate verification.
- Identity AI is the selected live AI strategy.
- Evidence AI and full multimodal verification exist as research/deeper verification paths.
- Dataset comparison exists for identity/query quality across four variants.
- Background stale-write protection exists and has focused tests.
- Active-first / sold-late UX policy exists.

### Remaining PRD hardening work

- Complete manual evidence accept/reject labeling if Evidence AI is revisited.
- Add evidence precision, recall, F1, and valuation-contamination metrics to the comparison report before enabling Evidence AI in the default path.
- Aggregate token/cost usage into the benchmark matrix.
- Centralize all AI escalation behind one explicit `VerificationRoutingPolicyPort`.
- Package at least one sanitized real Chrome-extension scan trace.
- Keep expanding toward the 100-case dataset target.

## 13. Interview narrative

A strong 10-minute explanation can follow this structure.

### 1. Start with the problem

Live commerce scans are noisy. The hard problem is not simply recognizing a toy car; it is preventing noisy visual-search titles and irrelevant marketplace listings from contaminating valuation.

### 2. Explain the architecture split

FlipRadar uses LangGraph to orchestrate the scan workflow. AI is injected behind narrow ports for identity cleanup, evidence relevance, and optional candidate verification. Deterministic code owns pricing arithmetic, evidence-source labeling, max-bid calculation, and safe degradation.

### 3. Explain the product trade-off

The system has to return a useful result quickly. Sold listings are stronger evidence but slower. Active listings are faster but only asking-price proxies. The UI therefore shows an active-first estimate when appropriate and allows sold evidence to refine later.

### 4. Explain the AI evaluation

The project compares deterministic, Identity AI, Identity + Evidence AI, and full multimodal verifier on the same 101-case human-labeled real-noisy-scan benchmark. Identity AI improved search-ready from 19.8% to 31.7% and critical-token recall from 66.0% to 70.5%. Full multimodal improved more, but had much worse latency.

### 5. Explain why Identity AI was selected

Identity AI fixes the highest-leverage stage: the pricing keyword before marketplace retrieval. It is text-only, cheaper, easier to fall back from, and improves downstream active/sold query quality without letting AI control final valuation.

### 6. Explain safety

AI failures fall back to deterministic behavior. Rejected evidence never enters valuation. Active asking prices are labeled as proxy evidence. Background late-sold and AI refinement results must pass identity-version and query-fingerprint validation before writing progress.

### 7. Be honest about what is deferred

Evidence AI is not the live default because evidence-row labeling is expensive and generic model reasoning may still fail on repeated diecast variants. The near-term plan is to collect from the current 105 raw cases toward roughly 120, then run another focused labeling/eval pass rather than broad Evidence AI rollout.

### 8. Explain the production lesson from Evidence AI research

The evidence work still shipped value: it found that the major valuation risk was not every evidence row, but high-price variant contamination. I converted that into a deterministic fast guard that rejects expensive listings when rare/premium signals are not supported by the product identity. That kept the latency budget intact while improving valuation-input quality.

## 14. Resume-ready bullet

Designed and evaluated a bounded LangGraph AI workflow for FlipRadar, using OpenAI selectively for product-identity normalization while keeping valuation deterministic and auditable. Built a four-mode real-noisy-scan benchmark comparing deterministic, Identity AI, Evidence AI, and multimodal verification across search readiness, token recall, latency, and routing trade-offs; selected Identity AI as the live strategy, deferred broad Evidence AI rollout, and converted evidence-eval findings into a low-latency deterministic high-price guard that protects valuation from rare-variant contamination.

## 15. Source evidence

- AI hardening PRD: `docs/ai-agent-layer-production-hardening-prd.md`
- AI verifier guide: `docs/ai-agent-verifier-guide.md`
- Workflow architecture: `docs/ai-agent-workflow-architecture.md`
- Provider budget policy: `docs/provider-budget-policy.md`
- State machine and trace RFC: `docs/rfcs/scan-state-machine-and-trace.md`
- Current AI comparison report: `docs/evidence/ai-evals/real-noisy-scan-comparison/comparison-report.md`
- Runtime evidence fast guard: `docs/evidence/ai-evals/runtime-evidence-fast-guard.md`
- Dataset manifest: `services/agent/tests/fixtures/real-noisy-scans/manifest.json`
