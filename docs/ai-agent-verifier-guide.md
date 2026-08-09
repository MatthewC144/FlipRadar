# FlipRadar AI Agent Verifier Guide

> Status: Production-oriented working guide
> Last updated: 2026-08-09
> Audience: engineering implementation, product debugging, and portfolio/interview explanation
> Related docs: `docs/ai-agent-workflow-architecture.md`, `docs/decisions/ai-verifier-abstraction.md`, `docs/provider-budget-policy.md`, `docs/rfcs/scan-state-machine-and-trace.md`

## 1. Executive summary

FlipRadar uses an AI-agent architecture in a deliberately bounded way.

The core scan loop is orchestrated by LangGraph, but the model is not allowed to own the whole product decision. AI is used as a verifier and refiner around the highest-uncertainty parts of the workflow:

- identifying a cleaner product/search identity from noisy visual-search titles;
- deciding whether active/sold listing evidence is relevant enough for valuation;
- optionally checking the screenshot against Lens candidates before repricing.

Pricing arithmetic, max-bid calculation, sold-first policy, and the safety rule of never auto-bidding remain deterministic.

This split is intentional:

```text
AI helps answer: "What is this item, and is this evidence relevant?"
Deterministic code answers: "Given accepted evidence, what is the valuation?"
```

## 2. Why this exists

Live commerce frames are noisy. For Hot Wheels and diecast items, visual search often returns titles such as:

```text
Amazon.com: Hot Wheels Premium - Fast & Furious - 1967 Chevy Camaro Offroad...
```

or unrelated titles from marketplace, Fandom, TikTok, eBay pages, or generic image results. If these titles are passed directly into pricing providers, price retrieval becomes unstable:

- important casting tokens can be lost;
- marketplace wrappers such as `Amazon.com`, `eBay`, `free shipping`, or `collection updated` can leak into pricing queries;
- active listing prices can overstate market value;
- sold listing results can be missing, slow, or irrelevant;
- low Lens confidence is common even when the vehicle is actually correct.

The AI verifier layer exists to improve the quality of identity and evidence before deterministic valuation runs.

## 3. Current high-level workflow

```mermaid
flowchart TD
  A["Chrome Extension: manual Scan"] --> B["Frame capture"]
  B --> C["Recognition provider<br/>Serper Lens / other visual search"]
  C --> D["Identity normalization<br/>deterministic or OpenAI"]
  D --> E["Pricing query plan<br/>deterministic"]
  E --> F["Retrieve active listings<br/>Serper Shopping"]
  E --> G["Retrieve sold listings<br/>Apify eBay sold provider"]
  F --> H["Evidence relevance verification<br/>deterministic or conditional OpenAI"]
  G --> H
  H --> I["Deterministic valuation<br/>active proxy / sold verification / max bid"]
  I --> J["Dashboard result + warnings + trace"]
  I --> K["Optional candidate verifier<br/>deterministic or OpenAI multimodal"]
  K --> L["Optional repricing if candidate materially changes"]
```

The user-visible principle is:

```text
fast safe estimate first
→ slow sold evidence can arrive later
→ optional AI verification can refine but should not block everything
```

## 4. What "AI agent verifier" means in this project

In FlipRadar, "AI agent verifier" does not mean an unrestricted autonomous LLM that freely decides the whole scan.

It means:

- LangGraph owns the workflow state machine and node transitions.
- OpenAI-compatible providers are injected behind narrow ports.
- Each AI call receives a constrained task and returns structured JSON.
- If the AI provider fails, times out, or is not configured, deterministic fallbacks keep the product usable.
- AI never performs final valuation arithmetic.

This gives the project an AI-forward architecture while preserving auditability.

## 5. The three AI verifier layers

### 5.1 Identity AI

Configuration:

```env
FLIPRADAR_IDENTITY_PROVIDER=identity_ai
FLIPRADAR_OPENAI_IDENTITY_MODEL=gpt-5.6-terra
FLIPRADAR_OPENAI_IDENTITY_TIMEOUT_SECONDS=4
```

Code seam:

```text
OpenAIIdentityNormalizer
IdentityNormalizerPort
```

Purpose:

Identity AI cleans a noisy recognition title into a pricing-safe product identity.

Example input:

```text
Amazon.com: Hot Wheels Premium - Fast & Furious - Furious 7 - 2/5 - 1967 Chevy Camaro Offroad...
```

Expected output:

```text
normalized_identity: hot wheels fast furious 1967 chevy camaro offroad premium
pricing_keyword: hot wheels fast furious 1967 chevy camaro offroad premium
```

What it may do:

- remove marketplace/page wrapper noise;
- preserve casting, year, series, and variant terms;
- produce a shorter pricing keyword;
- return warnings when identity is uncertain.

What it must not do:

- invent a vehicle model not present in the source title;
- output prices;
- decide max bid;
- call active or sold providers.

Primary value:

This is currently the highest-value AI layer because many pricing errors start from a bad query.

### 5.2 Evidence AI

Configuration:

```env
FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER=deterministic
FLIPRADAR_OPENAI_EVIDENCE_MODEL=gpt-5.6-terra
FLIPRADAR_OPENAI_EVIDENCE_TIMEOUT_SECONDS=4
```

Code seam:

```text
OpenAIEvidenceRelevanceVerifier
ConditionalEvidenceRelevanceVerifier
EvidenceRelevanceVerifierPort
```

Purpose:

Evidence AI reviews retrieved active/sold evidence and decides which rows are relevant enough to feed into valuation.

Current product decision:

Evidence AI is kept as a research/eval seam, not a near-term live-scan objective. The live product uses deterministic evidence relevance because common scans are usually handled once Identity AI produces a usable pricing keyword, while the difficult cases are long-tail variant problems that require more labels than the current project should spend immediately.

This means Evidence AI remains valuable architecturally, but it is not a blocker for the next production-oriented milestone.

Example evidence rows:

```text
Hot Wheels Datsun 510 Lot of 5
Hot Wheels Datsun Bluebird Wagon
Hot Wheels Datsun Diecast
Hot Wheels Custom '62 Chevy Pickup Super Treasure Hunt
```

Expected decision:

```text
accept rows that match the normalized identity
reject lots, pick-your listings, mismatched castings, multipacks, or unsupported variants
flag accepted-but-risky rows when confidence is not perfect
```

Provider modes:

| Mode | Behavior | Recommended use |
|---|---|---|
| `deterministic` | Local rules only. | Current live-scan default, fast baseline, CI, demos without API key. |
| `openai` | Every evidence batch goes through OpenAI when evidence exists. | Research only; expensive for live scans and not yet proven by labels. |
| `conditional_openai` | Deterministic verification runs first; OpenAI is called only when risk flags justify deeper reasoning. | Future focused benchmark or manual deep review; not the current live default. |

What it may do:

- accept/reject evidence rows;
- explain rejection reasons;
- flag risky but accepted evidence;
- help avoid price contamination from unrelated listings.

What it must not do:

- output estimated price;
- calculate net profit;
- calculate max bid;
- silently override deterministic valuation policy.

Primary value:

This layer is a future quality lever for noisy or high-priced evidence, but the current product path should first strengthen deterministic guardrails and continue collecting more diverse cases.

The current summary is:

```text
Identity AI is production path.
Evidence AI is research path.
Valuation stays deterministic.
```

#### Runtime evidence fast guard

The evidence research path has already influenced production behavior, but not by enabling Evidence AI on every scan.

The current live path uses a deterministic fast guard derived from evidence-labeling analysis. It targets the most expensive failure shape: high-price active listings that share some casting words with the target but actually refer to a rarer variant, premium line, RLC, STH, chase, convention item, NFT redemption, or other high-value channel.

The guard is intentionally local and cheap:

```text
already retrieved listing rows
→ token / regex checks
→ reject risky high-price evidence before valuation
```

It does not call OpenAI, does not call another provider, and does not block the UI.

Current high-price rejection examples:

| Reason | Meaning |
|---|---|
| `high_active_asking_variant_signal_not_in_identity` | Listing title has a high-price variant signal that the selected product identity does not support. |
| `high_active_asking_distinctive_identity_gap` | Listing price is high and the title lacks enough distinctive identity terms to safely value the target item. |

This keeps the portfolio story honest:

```text
AI/eval identified the weakness.
Deterministic policy shipped the fast fix.
Evidence AI remains available for future benchmark work.
```

### 5.3 Image / candidate verifier

Configuration:

```env
FLIPRADAR_VERIFIER_PROVIDER=openai
FLIPRADAR_OPENAI_VERIFIER_MODEL=gpt-5.6-terra
FLIPRADAR_OPENAI_VERIFIER_TIMEOUT_SECONDS=8
FLIPRADAR_VERIFIER_DIRECT_CONFIRM_THRESHOLD=0.85
```

Code seam:

```text
OpenAICandidateVerifier
CandidateVerificationPort
```

Purpose:

The image verifier receives the captured frame plus the top visual-search candidates. It asks the model to choose among the provided candidates or return ambiguous.

It is not allowed to invent a fourth product candidate.

Request shape:

```text
input_text: constrained JSON prompt with top candidates
input_image: base64 JPEG frame
max_output_tokens: 350
```

What it may do:

- confirm one of the existing candidates;
- mark the match as ambiguous;
- reject candidates if visual evidence conflicts;
- trigger repricing only when the selected candidate materially changes.

What it must not do:

- invent an unseen candidate;
- decide final valuation;
- auto-bid;
- block a safe fast estimate if it fails.

Primary value:

This layer can help when Lens returns several plausible but conflicting candidates. It is also the most expensive and latency-sensitive OpenAI path because it includes image input.

## 6. What `FLIPRADAR_VERIFIER_PROVIDER` is and is not

`FLIPRADAR_VERIFIER_PROVIDER` controls only the candidate/image verifier.

It does not control all AI behavior.

These are separate switches:

| Variable | Controls | Sends image? |
|---|---|---|
| `FLIPRADAR_IDENTITY_PROVIDER` | Product-name / pricing-keyword normalization. | No |
| `FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER` | Active/sold evidence relevance filtering. | No |
| `FLIPRADAR_VERIFIER_PROVIDER` | Screenshot-to-candidate verification. | Yes when `openai` |

So this:

```env
FLIPRADAR_VERIFIER_PROVIDER=openai
```

means "use OpenAI for candidate verification." It does not automatically enable Identity AI or Evidence AI.

## 7. Difference from not using AI

### 7.1 Deterministic-only flow

```text
Lens title
→ local title cleanup rules
→ deterministic pricing query plan
→ active/sold provider retrieval
→ deterministic evidence filters
→ deterministic valuation
```

Strengths:

- fastest;
- cheapest;
- reproducible;
- easy to test in CI;
- no model dependency;
- no image sent to OpenAI.

Weaknesses:

- brittle against new marketplace title patterns;
- hard to cover every Hot Wheels casting/variant edge case with rules;
- can over-filter or under-filter evidence;
- cannot reason semantically across messy titles;
- quality plateaus as provider noise changes.

### 7.2 AI-assisted verifier flow

```text
Lens title
→ deterministic baseline
→ optional AI identity normalization
→ provider retrieval
→ deterministic evidence baseline
→ optional AI evidence verification
→ deterministic valuation
→ optional image/candidate verification and repricing
```

Strengths:

- better semantic cleanup of noisy recognition titles;
- better handling of ambiguous variants and marketplace wording;
- stronger rejection of unrelated evidence;
- better portfolio narrative: LangGraph + provider abstraction + eval gates + deterministic financial boundary;
- future-ready for OpenAI, Gemini, local multimodal, or domain-specific model providers.

Weaknesses:

- higher latency;
- API cost;
- model output can be inconsistent unless constrained and evaluated;
- requires API key and observability;
- if used too broadly, perceived scan speed can degrade.

## 8. Recommended configuration strategy

For current production-oriented development, the recommended setup is:

```env
OPENAI_API_KEY=<server-side only>

FLIPRADAR_IDENTITY_PROVIDER=identity_ai
FLIPRADAR_OPENAI_IDENTITY_MODEL=gpt-5.6-terra
FLIPRADAR_OPENAI_IDENTITY_TIMEOUT_SECONDS=4

FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER=deterministic

FLIPRADAR_VERIFIER_PROVIDER=deterministic
```

Why:

- Identity AI attacks the highest-leverage problem: bad search keywords.
- Evidence AI is intentionally not the live default right now: the layer is useful as a research/eval seam, but the labeling burden, latency, and long-tail variant ambiguity make it a poor near-term production default.
- Full multimodal candidate verification remains too slow for every scan and should stay reserved for manual retry, high-risk review, or dataset collection.
- Candidate/image verifier stays deterministic by default to avoid making every scan slower and more expensive.

Use OpenAI candidate verifier selectively when:

- Lens candidates conflict;
- the active/sold price is unusually high;
- the candidate image is visually similar but title evidence is weak;
- the user explicitly requests deeper verification.

## 9. Cost and latency trade-off

OpenAI charges by input and output tokens. GPT-5.6 pricing is model-tier dependent; as of the current project guidance, Terra is the balanced option:

```text
GPT-5.6 Terra: $2.50 / 1M input tokens, $15.00 / 1M output tokens
```

Approximate Terra cost per scan:

| Enabled AI path | Rough cost per scan | Why |
|---|---:|---|
| No OpenAI provider enabled | `$0` | API key alone does not call OpenAI. |
| Identity AI only | `$0.003 – $0.007` | One short text-only structured call. |
| Identity AI + Evidence AI | `$0.015 – $0.030` | Identity call plus evidence rows, up to 12 rows in evidence verifier payload. |
| Identity AI + Evidence AI + image verifier | `$0.03 – $0.08+` | Adds screenshot image tokens and candidate verification output. |

Latency impact:

| Layer | Default timeout | Product guidance |
|---|---:|---|
| Identity AI | 4s | Can be synchronous if it falls back safely. |
| Evidence AI | 4s | Research/eval only for now; do not put on the default live path. |
| Image verifier | 8s | Avoid running on every scan; use selectively. |

The product should favor:

```text
active-first estimate
→ sold evidence late
→ optional AI refinement late or conditional
```

instead of forcing every scan to wait for every possible verifier.

## 10. Fallback and safety behavior

Required invariants:

- Missing `OPENAI_API_KEY` falls back to deterministic behavior.
- Unsupported provider values fall back to deterministic behavior and expose diagnostics.
- AI verifier failures must not erase an existing safe estimate.
- Low recognition confidence alone must not stop pricing when evidence exists.
- Active listing prices must be labeled as asking-price proxy, not sold market value.
- Rejected evidence must not enter valuation.
- AI must never auto-bid, auto-order, or directly produce max-bid arithmetic.

The safe failure model is:

```text
AI unavailable
→ deterministic baseline continues
→ UI shows provider fallback / warning
→ pricing remains evidence-grounded
```

## 11. Observability requirements

Every scan should make it possible to answer:

- which provider was requested;
- which provider actually ran;
- whether the provider fell back;
- how long each stage took;
- which query was sent to active/sold providers;
- how many evidence rows were raw, accepted, and rejected;
- whether AI verification was skipped, used, timed out, or failed;
- whether repricing happened after candidate verification.

Relevant debug surfaces:

- dashboard provider diagnostics;
- scan stage timings;
- trace summary;
- provider payload logs when `FLIPRADAR_DEBUG_PROVIDER_PAYLOADS=1`;
- local capture logs when `FLIPRADAR_DEBUG_CAPTURE_DIR` is configured.

For OpenAI-specific cost tracking, future instrumentation should record the Responses API `usage` object:

```text
usage.input_tokens
usage.output_tokens
usage.total_tokens
usage.output_tokens_details.reasoning_tokens
```

Those fields allow per-scan cost calculation instead of relying on rough estimates.

## 12. Testing and eval expectations

AI-backed behavior should be evaluated against deterministic baselines before becoming default.

Existing or expected eval gates:

| Gate | Purpose |
|---|---|
| Identity normalization eval | Prevent regressions in pricing keyword cleanup. |
| Evidence relevance eval | Prevent unrelated active/sold rows from entering valuation. |
| Sold relevance eval | Protect sold listing candidate-match and valuation-eligibility behavior. |
| Mocked OpenAI provider tests | Verify request payloads, JSON parsing, and deterministic fallback without spending API credits. |
| Live provider smoke evidence | Capture real-world provider latency and quality without making live providers required in CI. |

The most important rule:

```text
Model upgrades must be measured, not assumed better.
```

## 13. Product and interview framing

Strong explanation:

> FlipRadar uses LangGraph as a workflow orchestrator and treats AI as a bounded verifier, not as an unchecked pricing engine. The model improves identity and evidence quality, while deterministic code owns valuation and safety-critical policy.

Useful talking points:

- AI value is concentrated where deterministic rules struggle: noisy titles, ambiguous variants, and relevance filtering.
- The architecture uses ports/adapters, so OpenAI can be swapped for another model provider without rewriting the graph.
- The system is cost-aware: expensive multimodal verification is not run by default on every scan.
- The system is observable: provider selection, fallback reasons, stage timings, and evidence counts are exposed for debugging.
- The system is safe: no AI component can place bids or control final arithmetic.

## 14. Future improvement roadmap

Recommended next slices:

1. Add OpenAI usage logging per call.
   - Store input/output/total tokens in debug logs.
   - Add per-scan estimated OpenAI cost.

2. Continue real noisy scan dataset collection toward roughly 120 raw cases.
   - Current state: 105 raw cases, 101 human-labeled identity cases, 4 excluded early cases.
   - Keep new cases as `pending_human_label`.
   - Use future labeling passes only after enough diverse hard negatives exist.

3. Add selective candidate verifier routing.
   - Trigger image verifier only for high-risk or high-value cases.
   - Avoid sending every frame to OpenAI.

4. Add provider-quality eval rows from real noisy scans.
   - Convert past bad Lens/active/sold examples into regression fixtures.

5. Add model comparison harness.
   - Compare deterministic vs Terra vs Luna vs future local model.
   - Measure accuracy, latency, and cost together.

6. Add dashboard disclosure for AI involvement.
   - Show whether Identity AI, Evidence AI, or Candidate AI ran.
   - Show fallback reason and manual verification warnings.

## 15. Summary decision

The recommended near-term position is:

```text
Enable Identity AI.
Keep Evidence AI as a research/eval seam.
Keep image/candidate verifier deterministic by default.
Measure before widening AI usage.
Keep valuation deterministic.
```

This makes FlipRadar more AI-native without turning it into a slow, expensive, or unauditable black box.
