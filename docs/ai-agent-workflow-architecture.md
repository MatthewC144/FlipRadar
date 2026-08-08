# FlipRadar AI Agent Workflow Architecture

> Last updated: 2026-07-21  
> Mode: Lean Industrial / MVP Mode  
> Audience: resume review, interview discussion, and future implementation planning.

## One-line narrative

FlipRadar is a Chrome-first decision-support tool that turns a live commerce frame into a market-aware resale estimate by combining visual search, LangGraph orchestration, AI-ready identity/evidence verification seams, deterministic valuation, and observable eval gates.

## Current workflow

```mermaid
flowchart TD
  A["Chrome MV3 manual Scan captures current frame"] --> B["recognize_item<br/>Serper Lens or demo recognition"]
  B --> C["normalize_identity<br/>deterministic today; OpenAI-ready provider seam"]
  C --> D["retrieve_comps<br/>active asking + sold transaction evidence"]
  D --> E["verify_evidence_relevance<br/>deterministic today; OpenAI-ready provider seam"]
  E --> F["calculate_valuation<br/>deterministic pricing arithmetic"]
  F --> G["Extension dashboard<br/>active-first result, sold verification, warnings"]
  F --> H["optional verify_candidate / repricing<br/>fallback candidate verifier path"]
```

The important architectural choice is that AI improves product identity and evidence quality, while pricing arithmetic remains deterministic and auditable.

## LangGraph node map

| Node | Responsibility | Current provider | AI / agent value |
|---|---|---|---|
| `recognize_item` | Convert captured frame into product candidates. | Serper Lens for live recognition; fixture/demo recognition for local baseline. | Produces noisy visual-search candidates from real images. |
| `normalize_identity` | Convert noisy marketplace/page titles into a concise pricing keyword. | `DeterministicIdentityNormalizer`; optional `OpenAIIdentityNormalizer` seam. | Turns titles such as eBay/Fandom/Lens output into reusable product identity anchors before pricing. |
| `retrieve_comps` | Fetch active asking and sold transaction evidence. | Serper Shopping for active asking; Apify eBay sold actor for sold evidence. | Uses normalized identity so active/sold queries share the same intent. |
| `verify_evidence_relevance` | Filter unrelated, low-match, lot, multi-pack, pick-list, or mismatched marketplace evidence before valuation. | `DeterministicEvidenceRelevanceVerifier`; optional `OpenAIEvidenceRelevanceVerifier` seam. | Creates an AI-ready quality gate between retrieval and valuation. |
| `calculate_valuation` | Compute active proxy, sold estimate, warnings, and max-bid outputs. | Deterministic valuation policy. | Keeps financial outputs explainable and testable; AI does not invent prices. |
| `verify_candidate` / repricing | Optional candidate verification and repricing path when enabled. | Provider-selected verifier abstraction. | Supports future agentic refinement without rewriting the core scan loop. |

## Provider configuration seams

| Environment variable | Purpose | Safe fallback |
|---|---|---|
| `FLIPRADAR_IDENTITY_PROVIDER=deterministic\|identity_ai\|openai` | Selects the identity normalization provider. Current live-scan choice is `identity_ai`; `openai` remains a backwards-compatible alias. | Missing `OPENAI_API_KEY` or runtime failure falls back to deterministic normalization and records diagnostics. |
| `FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER=deterministic\|openai` | Selects the evidence relevance verifier provider. Keep deterministic for the current live-scan path; AI evidence checks are reserved for eval/experiments. | Missing `OPENAI_API_KEY` or runtime failure falls back to deterministic evidence filtering and records diagnostics. |
| `FLIPRADAR_VERIFIER_PROVIDER=disabled\|...` | Controls the optional candidate verifier / repricing path. | Disabled or failing verifier does not block the baseline valuation path. |

## AI owns vs deterministic owns

AI-ready layers own:

- product identity normalization from noisy visual-search titles;
- evidence relevance decisions before valuation;
- optional candidate verification / repricing suggestions;
- risk explanation and support diagnostics.

Deterministic layers own:

- valuation arithmetic;
- sold-first vs active-asking proxy policy;
- final max-bid calculation;
- safety rule: decision support only, never auto-bid and never auto-order.

This boundary is intentional. It lets the project demonstrate AI orchestration without letting the model directly control money math.

## Eval and quality gates

| Gate | Command | What it protects |
|---|---|---|
| Identity normalization eval | `pnpm agent:eval:identity-normalization` | Noisy Lens/eBay/Fandom title → expected pricing keyword. |
| Evidence relevance eval | `pnpm agent:eval:evidence-relevance` | Accepted/rejected evidence decisions before valuation. |
| Sold relevance eval | `pnpm agent:eval:sold-relevance` | Sold comp candidate-match and valuation-eligibility regressions. |
| Contract drift | `node packages/contracts/scripts/generate-contracts.mjs --check` | API schema / generated contract alignment. |
| Agent unit tests | Python unittest suite under `services/agent/tests/`. | LangGraph, providers, valuation, persistence, and API behavior. |
| Extension tests/typecheck | Vitest + TypeScript checks under `apps/extension/`. | Chrome panel rendering, diagnostics, and client contract usage. |

For the latest verification and benchmark snapshot, see
[`docs/BENCHMARKS.md`](BENCHMARKS.md). Historical pass counts in this document
are intentionally not maintained as current project status.

## Resume / interview talking points

- Built a LangGraph-based scan pipeline with explicit AI identity and evidence-verification nodes instead of a hard-coded if/else pipeline.
- Designed provider abstractions so deterministic, OpenAI-backed, and future multimodal providers can be swapped through environment configuration.
- Separated AI judgment from deterministic financial policy: models help decide what the item/evidence likely is, while valuation math stays auditable.
- Added fixture-first eval gates for identity normalization and evidence relevance so future model upgrades can be compared against a deterministic baseline.
- Implemented active-first / sold-late product behavior to improve perceived latency while still preserving sold transaction evidence as the stronger market signal.
- Exposed workflow timings and provider fallback diagnostics in the extension so failures can be debugged from user-side logs.

## Next recommended slice

Run one real live-provider smoke scan and capture sanitized diagnostics with `docs/evidence/live-provider-smoke-capture-template.md`.

The goal is not to make live providers part of required CI. The goal is to preserve a truthful portfolio trace that shows provider latency, active-first behavior, sold verification behavior, evidence filtering, and graceful degradation on a real frame.
