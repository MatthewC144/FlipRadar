# FlipRadar Repository Structure Steering

> Current baseline: **production-oriented Chrome-first monorepo**  
> Updated: **2026-08-01**  
> Status: active structure source for future agents and refactors.

FlipRadar is now a production-oriented portfolio monorepo. The goal is not to create many services prematurely; the goal is a clean modular monolith with clear package boundaries, replaceable providers, typed contracts, and inspectable workflow state.

## Current top-level structure

```text
/
├── .ai-rules/                 # current product/tech/structure steering
├── .codex/                    # custom agents and spec-dev-loop skill
├── apps/extension/            # Chrome MV3 extension UI/content/service worker
├── services/agent/            # local FastAPI + LangGraph agent
├── packages/contracts/        # JSON Schema + generated TS/Python contracts
├── specs/                     # spec-driven feature/platform work
├── docs/                      # PRDs, decisions, runbooks, evidence, project log
├── evals/                     # retained evaluation datasets/tools
└── outputs/                   # retained labeling/evidence artifacts
```

Ignored runtime folders such as `node_modules/`, `apps/extension/dist/`, `.venv/`, `.uv-cache/`, `.tmp/`, `debug-captures/`, `.flipradar/`, and `__pycache__/` are not source structure. They may be cleaned locally when not needed, but they should not be treated as architecture.

## Desired backend package direction

The current `services/agent/src/flipradar_agent/` package can evolve incrementally toward:

```text
flipradar_agent/
├── api/                       # FastAPI route modules and request/response boundary
├── application/               # scan services, correction, late refresh, orchestration services
├── bootstrap/                 # settings, provider construction, storage wiring
├── domain/                    # identity, evidence, valuation policies, query planning
├── workflow/                  # LangGraph state, nodes, routing, diagnostics
├── providers/                 # recognition, active pricing, sold pricing adapters
├── infrastructure/            # SQLite, cache, HTTP clients, frame staging
└── evals/                     # executable eval helpers, not test fixture data
```

This is a migration target, not permission for a risky one-shot move. Refactors must be behavior-preserving and test-backed.

## Desired extension package direction

`apps/extension/src/main.ts` should be split incrementally into:

```text
apps/extension/src/
├── api/                       # Agent transport, async polling, corrections
├── capture/                   # frame capture and capture diagnostics
├── components/                # Shadow DOM rendering helpers
├── state/                     # dashboard state/history/latest-request gate
├── view-models/               # ScanResult -> UI models
├── diagnostics/               # copy/debug payload shaping
├── content.ts
└── service-worker.ts
```

Initial extension refactors should extract pure functions first and avoid changing UI behavior.

## Ownership rules

- `apps/extension` owns browser integration, capture, UI state, history, gallery, and agent transport.
- `services/agent` owns API boundary, LangGraph workflow, provider orchestration, identity, evidence relevance, and valuation.
- `packages/contracts` owns any field that crosses Extension/Agent or persisted scan boundaries.
- Provider-specific schemas stay inside provider adapters.
- Product modules must not depend on docs/evals/outputs.
- Test fixtures are source when they guard behavior; local debug captures are runtime artifacts unless promoted into sanitized eval fixtures.

## Current specs and docs status

- `specs/production-portfolio-core/` is the active production-oriented platform baseline.
- `specs/ai-identity-layer/`, `specs/conditional-ai-evidence-refinement/`, and `specs/evidence-relevance-dataset-expansion/` are active AI/pricing quality specs.
- `specs/manual-scan-valuation-poc/` and `specs/mvp-platform-foundation/` are historical or completed foundation specs unless explicitly re-opened.
- `docs/FlipRadar_Production_Oriented_Portfolio_PRD.md` is the current portfolio product direction.

## Cleanup policy

Safe to remove locally:

- `.DS_Store`
- `__pycache__/`
- `.pyc`
- stale `.tmp/` logs when not actively diagnosing

Do not delete without explicit review:

- `debug-captures/` contents that may feed sanitized eval fixtures
- `outputs/` labeling/evidence artifacts
- disabled experimental source modules that still have tests/spec references
- dependency folders or virtualenvs needed for local operation

## Historical context

Earlier PoC/MVP directory diagrams remain as historical records only. Future agents should not propose Spring Boot, MCP, Redis, or separate recognition microservices merely because those appeared as future possibilities in old docs; they require a fresh spec and architecture decision.
