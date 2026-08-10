# AI Verifier Abstraction Decision

> Status: Accepted for MVP platform foundation  
> Date: 2026-07-19  
> Related history: public specs removed; see `docs/PROJECT-LOG.md` for the original task trail.

## Context

FlipRadar needs stronger AI positioning for the resume narrative, but the product must stay fast and evidence-grounded in a live auction setting. The first estimate cannot wait for a slow or unavailable multimodal model, and final valuation arithmetic must remain deterministic.

## Decision

`FLIPRADAR_VERIFIER_PROVIDER` is the configuration seam for optional candidate identity verification.

Supported MVP values:

| Value | Effective behavior | Use case |
|---|---|---|
| `deterministic` / unset | Fast local verifier confirms or abstains from existing Lens candidates | Default local development and demos |
| `disabled` / `off` | Explicit no-op verifier; fast estimate remains available without identity refinement | Performance comparison, debugging, or verifier isolation |
| `openai` | Multimodal verifier through the OpenAI Responses API when `OPENAI_API_KEY` exists | Future AI identity refinement |

Fallback behavior:

- `openai` without `OPENAI_API_KEY` falls back to deterministic verifier and exposes the fallback in diagnostics.
- Unsupported values fall back to deterministic verifier and expose the fallback in diagnostics.
- `disabled` is not a fallback; it is an explicit policy choice.

## Non-blocking policy

The verifier is a refinement node, not a gate:

```text
recognition candidates
→ fast pricing / valuation
→ optional verifier
→ optional repricing only if material identity changes
```

Low confidence must not stop price retrieval by itself. If the verifier fails, times out, is disabled, or returns ambiguous, the fast estimate stays available and the UI should show risk/provenance.

## AI responsibility boundary

AI may help with:

- candidate identity verification;
- visible packaging / model evidence explanation;
- future query normalization;
- future evidence relevance refinement.

AI must not own:

- final valuation arithmetic;
- automatic bidding or checkout;
- hidden provider fallback decisions;
- unsupported product invention outside provided candidates.

## Testing approach

OpenAI verifier behavior is covered with mocked HTTP clients and synthetic frames, so the agent workflow can be tested without a real OpenAI API key or network call. This keeps the MVP reliable while preserving a clear upgrade path for paid multimodal AI.
