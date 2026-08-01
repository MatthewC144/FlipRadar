# FlipRadar Architecture Hardening Design

> Mode: Lean Industrial / production-oriented portfolio  
> Created: 2026-08-01

## Design summary

FlipRadar should evolve as a modular monolith. The near-term target is cleaner code ownership, not service explosion. The current runtime shape remains:

```text
Chrome Extension → Local FastAPI Agent → LangGraph Workflow → Providers / Domain Policies
```

## Target backend package direction

```text
flipradar_agent/
├── api/
├── application/
├── bootstrap/
├── domain/
├── workflow/
├── providers/
├── infrastructure/
└── evals/
```

Initial backend refactors should prioritize low-risk extraction:

1. `bootstrap/settings.py` for environment parsing.
2. `bootstrap/providers.py` for adapter construction.
3. `api/routes/*.py` for FastAPI route modules.
4. `workflow/state.py` and `workflow/nodes/*.py` after tests cover current progress/timing order.
5. `domain/identity/*` after identity/pricing evals remain green.

## Target extension direction

```text
apps/extension/src/
├── api/
├── capture/
├── components/
├── state/
├── view-models/
├── diagnostics/
├── content.ts
└── service-worker.ts
```

Extract pure functions first. UI behavior and user journey should not change during structural cleanup.

## Subject crop status

Subject crop is present in the workflow timing model but remains disabled unless explicitly configured. It is not yet a fully production-ready vision subsystem because heavyweight dependencies and timeout behavior still need a formal design pass.

## Provider status

- Serper Lens and Serper Shopping are current fast live-provider paths.
- Apify sold providers are late/slow evidence providers.
- eBay HTML active provider is experimental/comparison-only unless promoted by ADR.
- Old demo/fixture adapters remain valid test boundaries, not product claims.

## Migration rule

Every refactor slice should be small enough to pass quality gates before the next slice starts. Large file movement without tests is forbidden.

