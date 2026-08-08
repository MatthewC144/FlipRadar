# FlipRadar Local Verification Runbook

> Last updated: 2026-07-19  
> Mode: Lean Industrial / MVP Mode  
> Purpose: quick local gate before committing MVP platform changes.

## Required local checks

Run these checks before pushing code that touches agent workflow, contracts, or the extension UI.

```bash
node packages/contracts/scripts/generate-contracts.mjs --check
```

Confirms generated TypeScript/Python contracts still match `packages/contracts/schema/api.schema.json`.

```bash
PYTHONPATH=services/agent/src:packages/contracts/generated/python \
  services/agent/.venv/bin/python -m unittest discover -s services/agent/tests -q
```

Runs the Python agent unit/integration suite, including ScanService, valuation, verifier, comp relevance, and sync/async parity tests.

```bash
apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit
```

Runs the extension TypeScript check without producing build output.

```bash
cd apps/extension
node_modules/.bin/vitest run tests/main.test.ts
```

Runs the extension UI behavior tests.

## Sold relevance eval target

For Hot Wheels sold evidence quality, run:

```bash
pnpm agent:eval:sold-relevance
```

Equivalent direct command:

```bash
PYTHONPATH=services/agent/src:packages/contracts/generated/python \
  services/agent/.venv/bin/python -m flipradar_agent.comp_relevance_eval_v2 \
  services/agent/tests/fixtures/sold_comp_relevance_v2.hotwheels_regression.jsonl
```

Minimum pass expectation for the current MVP fixture:

- `candidate_match.false_positive` must be `0`.
- `valuation_eligible.false_positive` must be `0`.
- Any new false positive requires either fixture relabeling with evidence or relevance-gate adjustment before shipping.

## Identity normalization eval target

For Lens-title cleanup quality, run:

```bash
pnpm agent:eval:identity-normalization
```

Equivalent direct command:

```bash
PYTHONPATH=services/agent/src:packages/contracts/generated/python \
  services/agent/.venv/bin/python -m flipradar_agent.identity_normalization_eval \
  services/agent/tests/fixtures/identity_normalization.hotwheels.jsonl
```

Minimum pass expectation for the current MVP fixture:

- `exact_match_rate` should remain `1.0`.
- Any mismatch should be reviewed before changing pricing-provider query behavior.
- New real Lens failures should be appended to the JSONL fixture with a human-labeled expected keyword.

## Evidence relevance eval target

For provider evidence acceptance quality, run:

```bash
pnpm agent:eval:evidence-relevance
```

Equivalent direct command:

```bash
PYTHONPATH=services/agent/src:packages/contracts/generated/python \
  services/agent/.venv/bin/python -m flipradar_agent.evidence_relevance_eval \
  services/agent/tests/fixtures/evidence_relevance.hotwheels.jsonl
```

Minimum pass expectation for the current MVP fixture:

- `acceptance.false_positive` must be `0`.
- `acceptance.false_negative` must be `0`.
- Any false positive is high priority because it can allow unrelated price evidence into deterministic valuation.
- New active/sold evidence mistakes should be appended to the JSONL fixture with human-labeled `expected_accepted`.

## Identity provider selection

The current MVP supports an AI-ready identity provider seam without requiring a paid key:

```bash
FLIPRADAR_IDENTITY_PROVIDER=deterministic
```

Uses the local deterministic normalizer.

```bash
FLIPRADAR_IDENTITY_PROVIDER=identity_ai
FLIPRADAR_OPENAI_IDENTITY_MODEL=gpt-5.6
FLIPRADAR_OPENAI_IDENTITY_TIMEOUT_SECONDS=4
```

Uses the OpenAI-compatible identity normalizer only when `OPENAI_API_KEY` is present. `openai` is also accepted as a backwards-compatible alias, but `identity_ai` is preferred in product configuration because it describes the layer being enabled. If the key is missing, the app safely falls back to deterministic normalization and diagnostics expose `identity_provider_fallback_reason`.

## Evidence verifier provider selection

The current MVP also supports an AI-ready evidence relevance provider seam:

```bash
FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER=deterministic
```

Uses the local deterministic evidence relevance verifier.

```bash
FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER=openai
FLIPRADAR_OPENAI_EVIDENCE_MODEL=gpt-5.6
FLIPRADAR_OPENAI_EVIDENCE_TIMEOUT_SECONDS=4
```

Uses the OpenAI-compatible evidence verifier only when `OPENAI_API_KEY` is present. If the key is missing, the app safely falls back to deterministic evidence verification and diagnostics expose `evidence_verifier_fallback_reason`.

## When to use full `pnpm test`

Use `pnpm test` when the local package manager environment is ready and dependencies are already installed. In constrained sandbox runs, prefer the direct commands above because they avoid incidental registry access.
