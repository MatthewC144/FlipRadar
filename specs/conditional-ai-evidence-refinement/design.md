# Conditional AI Evidence Refinement Design

Status: Draft  
Mode: Lean Industrial  
Related requirements: `requirements.md`

## Overview

FlipRadar already has two important pieces:

- deterministic evidence relevance guardrails;
- an OpenAI-compatible evidence verifier seam.

The missing product boundary is conditionality. Calling a model on every scan would slow down the price result and spend budget on boring cases. This slice adds a policy wrapper:

```text
evidence batch
  -> deterministic baseline
  -> risk trigger policy
     -> no trigger: return deterministic result immediately
     -> trigger: call optional AI verifier
```

## Trigger policy

The initial trigger is intentionally narrow:

- escalate when deterministic evidence relevance accepts evidence with risk flags, such as high active asking that needs manual verification or is supported by a high-price signal.

This avoids model calls for obvious clean listings and obvious deterministic rejects such as lots, sets, cases, damaged listings, or low identity matches.

Future triggers can include:

- active/sold price disagreement;
- recognition confidence below a product threshold;
- multiple plausible candidates with close confidence;
- evidence batch has no usable sold listings but high active asking;
- provider disagreement between Lens/Fandom/Shopping.

## Provider selection

`FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER` gains a conditional mode:

```text
conditional_openai
```

Behavior:

- no API key: deterministic fallback;
- configured API key: create an OpenAI verifier delegate, wrap it in `ConditionalEvidenceRelevanceVerifier`;
- local deterministic tests can still instantiate the wrapper with fake delegates.

## Fast estimate boundary

This slice does not yet move AI verification into a background job. It creates the separable policy seam first, so async refinement can reuse the same decision logic.

The desired next runtime shape is:

```text
fast estimate:
  deterministic evidence relevance -> valuation -> UI result

async refinement:
  conditional AI verifier -> evidence decision delta -> optional refined warnings / valuation
```

## Testing strategy

- Unit test: clean evidence does not call the delegate.
- Unit test: accepted evidence with high-price risk flag calls the delegate.
- Unit test: provider environment selects conditional OpenAI when configured.
- Unit test: provider environment falls back to deterministic when key is missing.
- Existing evidence relevance eval remains deterministic and API-free.
