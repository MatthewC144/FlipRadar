# Whatnot FlipRadar Architecture Layer Boundaries

> Status: active
> Last updated: 2026-08-03
> Source plan: `docs/ARCHITECTURE_HARDENING_PLAN.md` section 5.1

## Purpose

FlipRadar is no longer treated as an MVP script bundle. The project keeps a
small local footprint, but the code is expected to preserve clear production
boundaries so provider swaps, AI verifier experiments, and pricing policy
changes do not leak into one another.

This document defines the current layer split and the import rules that protect
it.

## Layers and current owners

### API layer

Responsibilities:

- request validation;
- extension session and origin checks;
- response projection;
- route-level error mapping.

Current owners:

- `services/agent/src/flipradar_agent/app.py`
- `services/agent/src/flipradar_agent/api/routes/health.py`
- `services/agent/src/flipradar_agent/api/routes/scans.py`
- `services/agent/src/flipradar_agent/bootstrap/settings.py`

Allowed dependencies:

- workflow service entry points;
- generated contracts;
- provider bootstrap/composition root.

The API layer may select the local provider runtime through bootstrap code, but
it should not contain marketplace title cleanup, valuation formulas, or provider
payload parsing.

### Workflow orchestration layer

Responsibilities:

- LangGraph stage ordering;
- sync and async scan execution;
- background update ownership;
- progress state and trace projection;
- complete/degraded/failed routing.

Current owners:

- `services/agent/src/flipradar_agent/graph.py`
- `services/agent/src/flipradar_agent/scan_service.py`
- `services/agent/src/flipradar_agent/workflow/candidates.py`
- `services/agent/src/flipradar_agent/workflow/diagnostics.py`
- `services/agent/src/flipradar_agent/workflow/background_updates.py`
- `services/agent/src/flipradar_agent/workflow/identity_selection.py`
- `services/agent/src/flipradar_agent/workflow/pricing.py`
- `services/agent/src/flipradar_agent/workflow/progress.py`
- `services/agent/src/flipradar_agent/workflow/recognition.py`

Allowed dependencies:

- provider ports;
- injected provider instances;
- domain policy modules;
- shared contract projection helpers.

The workflow layer may coordinate when recognition, comps, evidence relevance,
and valuation run. It must not depend on concrete live marketplace providers
such as Apify, eBay HTML scraping, Serper Shopping, or SerpApi Shopping.

`graph.py` owns the pure workflow builder. Runtime and fixture provider
composition happen outside the graph:

- live/local runtime composition: `bootstrap/providers.py`;
- deterministic demo and fixture composition: `fixture_scan.py`.

Valuation policy is injected into workflow/service execution from the runtime
composition root. `scan_service.py` may pass the injected policy into workflow
helpers while coordinating fast scans, late sold refresh, AI refinement, and
identity correction, but it must not construct a concrete valuation policy or
directly call policy arithmetic itself. Background valuation attempts should
flow through `workflow/background_updates.py` so valuation timing and error
capture remain consistent across background paths. Background progress
projection should likewise flow through the same workflow helper module so
sequence, trace parentage, and update timestamp stay consistent across AI
refinement, late sold refresh, and user identity correction.
Evidence-count and evidence-decision diagnostic projection should stay in the
workflow diagnostics helper layer so background flows do not each hand-build raw
/ accepted / rejected evidence fields.

### Domain policy layer

Responsibilities:

- product identity extraction and pricing query construction;
- comparable evidence relevance;
- listing-form eligibility;
- valuation arithmetic;
- degradation and suppression policy.

Current owners:

- `services/agent/src/flipradar_agent/identity.py`
- `services/agent/src/flipradar_agent/listing_forms.py`
- `services/agent/src/flipradar_agent/evidence_relevance.py`
- `services/agent/src/flipradar_agent/valuation.py`
- `services/agent/src/flipradar_agent/comp.py` for provider-neutral query
  contracts and canonical keyword helpers.

The domain layer decides whether evidence is safe enough to value and how max
bid / profit / confidence are calculated. AI and provider payloads may inform
domain inputs, but final financial arithmetic remains deterministic.

### Provider adapter layer

Responsibilities:

- call external services or local model implementations;
- translate external payloads into FlipRadar contracts;
- expose provider-specific diagnostics and failure codes;
- avoid leaking credentials or raw sensitive payloads.

Current owners:

- `services/agent/src/flipradar_agent/recognition.py`
- `services/agent/src/flipradar_agent/shopping.py`
- `services/agent/src/flipradar_agent/apify.py`
- `services/agent/src/flipradar_agent/ebay.py`
- `services/agent/src/flipradar_agent/subject_crop.py`
- `services/agent/src/flipradar_agent/verification.py`
- `services/agent/src/flipradar_agent/bootstrap/providers.py` as the
  composition root.
- `services/agent/src/flipradar_agent/fixture_scan.py` as the deterministic
  fixture/demo composition root.

Provider adapters normalize external results into candidates, evidence, crop
decisions, or verifier decisions. They must not calculate final valuation
safety, max bid, target profit, or UI suppression.

### Contract and projection layer

Responsibilities:

- shared TypeScript/Python contracts;
- progress/result projection used by sync and async paths;
- additive trace shape.

Current owners:

- `packages/contracts/`
- `services/agent/src/flipradar_agent/workflow/progress.py`
- `services/agent/src/flipradar_agent/workflow/diagnostics.py`

Sync scan responses, progress polling, late sold refresh, AI evidence
refinement, and user correction should all project through shared helpers rather
than maintaining separate response shapes.

## Import and responsibility rules

1. Provider adapters may import provider-neutral ports and domain eligibility
   helpers, but they must not import valuation policies or valuation arithmetic.
2. Valuation policies consume evidence that has already passed relevance and
   listing-form gates. Rejected evidence may remain visible as diagnostics, but
   it must not enter valuation.
3. LangGraph workflow code may depend on ports and injected provider instances,
   but live provider construction must stay in `bootstrap/providers.py`.
4. Marketplace/page-wrapper title cleanup belongs in domain policy or provider
   payload sanitization helpers. It must not be embedded inside graph node
   bodies.
5. Optional AI providers may refine identity or evidence decisions, but they
   cannot invent prices or directly set final max bid.
6. Background updates must carry enough scan and pricing context to reject stale
   writes before projection.

## Current automated guard

`services/agent/tests/test_architecture_boundaries.py` statically checks the
highest-risk boundaries:

- provider adapters do not import valuation policy modules/classes;
- `graph.py` does not depend on concrete live marketplace provider adapters or
  deterministic fixture defaults;
- `scan_service.py` receives valuation policy through injection instead of
  constructing `SoldFirstValuationPolicy`;
- `scan_service.py` delegates background valuation attempts and background
  progress projection to `workflow/background_updates.py`;
- `scan_service.py` delegates evidence-count and rejection diagnostics to
  `workflow/diagnostics.py`;
- marketplace title-cleanup token lists are not embedded in graph node bodies.

These tests are intentionally lightweight. They are not a substitute for
architecture review, but they make the most likely regressions noisy.
