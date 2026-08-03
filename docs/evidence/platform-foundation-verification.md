# Platform Foundation Verification Evidence

> Last updated: 2026-07-19  
> Scope: MVP platform foundation Tasks 16–18.

> Current benchmark source: for the latest verification and benchmark snapshot,
> see [`docs/BENCHMARKS.md`](../BENCHMARKS.md). The pass counts below are
> retained as historical platform-foundation evidence and should not be read as
> current project-wide status.

## Verification gates

| Gate | Command | Required? | Notes |
|---|---|---:|---|
| Contract drift | `node packages/contracts/scripts/generate-contracts.mjs --check` | Yes | Ensures generated TS/Python contracts match JSON Schema. |
| Agent tests | `PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest discover -s services/agent/tests -q` | Yes | Covers agent workflow, valuation, verifier, comp relevance, and ScanService behavior. |
| Extension typecheck | `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit` | Yes | Ensures Chrome extension TypeScript still compiles. |
| Extension UI tests | `cd apps/extension && node_modules/.bin/vitest run tests/main.test.ts` | Yes | Covers injected panel behavior and UI state mapping. |
| Sold relevance eval | `pnpm agent:eval:sold-relevance` | Yes for sold-filter changes | Fixture gate for noisy Hot Wheels sold evidence. |
| Live provider smoke | `docs/runbooks/live-provider-smoke.md` | Optional | Manual only; excluded from CI because APIs are paid/flaky. |

## Sold relevance eval acceptance

Current MVP fixture: `services/agent/tests/fixtures/sold_comp_relevance_v2.hotwheels_regression.jsonl`

The eval is considered passing when:

- candidate-match false positives are `0`;
- valuation-eligible false positives are `0`;
- any false negative is reviewed before changing production thresholds;
- new marketplace failure examples are appended as JSONL rows instead of being handled only by ad hoc code.

## Historical local evidence

Updated after each implementation round with command results from the developer workstation or Codex sandbox.

### 2026-07-19

| Check | Result | Notes |
|---|---|---|
| `package.json` parse | PASS | Root script additions are valid JSON. |
| Sold relevance eval | PASS | 5 samples; candidate-match FP/FN = 0/0; valuation-eligible FP/FN = 0/0; F1 = 1.0 on both axes. |
| Contract drift | PASS | `node packages/contracts/scripts/generate-contracts.mjs --check` exited 0. |
