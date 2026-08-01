# FlipRadar Technical Steering

> Current baseline: **production-oriented modular monolith**  
> Updated: **2026-08-01**  
> Status: supersedes the PoC/MVP-only technical baseline as the active engineering source.

FlipRadar should now be engineered as a local-first, production-oriented portfolio system: one repo, one local agent service, one Chrome extension, clear domain boundaries, typed contracts, deterministic valuation, optional AI providers, and repeatable quality gates.

## Current technical stack

| Layer | Current baseline |
|---|---|
| Monorepo | pnpm workspace root with `apps/`, `services/`, `packages/`, `specs/`, `docs/`, `evals/` |
| Extension | Chrome MV3, TypeScript, Vite, vanilla Shadow DOM, Vitest |
| Agent | Python 3.12, FastAPI, Pydantic, HTTPX |
| Workflow | LangGraph orchestration behind `ScanService` |
| Contracts | JSON Schema source of truth with generated TypeScript/Python contracts |
| Persistence | SQLite local job/progress/provider/cache storage |
| Recognition | Provider-neutral recognition port; current live route uses visual-search providers such as Serper Lens |
| Identity | deterministic identity normalizer/query planner with optional AI/verifier seams |
| Active pricing | Serper Shopping active asking provider by default; eBay HTML active adapter remains experimental/comparison-only unless promoted by ADR |
| Sold pricing | Apify sold listing actor adapters; sold evidence may arrive late |
| Evidence relevance | deterministic gate plus optional AI refinement; rejected evidence must not enter valuation |
| Valuation | deterministic sold-first / active-proxy policy; no LLM-owned arithmetic |

## Engineering principles

- Ports first: recognition, identity, active pricing, sold pricing, evidence relevance, verifier, valuation, and persistence stay independently replaceable.
- Contracts first: cross-boundary fields are added to `packages/contracts/schema/api.schema.json` before generated TypeScript/Python outputs.
- LangGraph owns workflow shape, not provider details.
- Provider adapters own provider-specific request/response parsing.
- Scan state, progress, timings, and diagnostics are first-class product outputs.
- Live provider smoke tests are optional/non-CI; deterministic tests and eval fixtures are required quality gates.
- AI providers must be optional, observable, timeout-bounded, and safe to bypass.

## Current architecture risks

- `apps/extension/src/main.ts`, `services/agent/src/flipradar_agent/app.py`, `graph.py`, `recognition.py`, `identity.py`, `apify.py`, and `scan_service.py` are too large and should be split along stable boundaries.
- `subject_crop` is integrated but disabled by default; if promoted, it needs true timeout enforcement, optional dependency packaging, and clearer runbook/env behavior.
- eBay HTML active scraping is not the default provider and should remain explicitly experimental unless a security/design ADR promotes it.
- Contract/state-machine naming still contains MVP-era terms; migrate additively through an RFC rather than breaking clients.
- Torch/Transformers vision dependencies should not become mandatory local install cost unless subject crop is formally enabled.

## Required local quality gates

At minimum, production-oriented changes should keep these checks green or explicitly document why not:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python \
  services/agent/.venv/bin/python -m unittest discover -s services/agent/tests

node packages/contracts/scripts/generate-contracts.mjs --check

apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit

pnpm --dir apps/extension test -- --run
```

Domain evals for identity/evidence relevance should run when touching pricing identity, evidence gating, valuation, or verifier logic.

## Security and reliability boundaries

- Extension never receives provider secrets or access tokens.
- Agent secrets are only injected through environment variables.
- Logs and debug payloads must redact tokens, public staging URLs, raw provider secrets, and unnecessary personal data.
- Public frame staging must be short-lived and debug-oriented.
- Provider calls require explicit timeout/retry/backoff policy.
- No automatic bidding or purchase code may be introduced.

## Historical context

The 2026-06 PoC baseline and 2026-07 MVP platform foundation docs remain historical references. Do not use old “PoC provider fixed to eBay Browse,” “repo has no product code,” or “MVP-only” statements as current engineering constraints.
