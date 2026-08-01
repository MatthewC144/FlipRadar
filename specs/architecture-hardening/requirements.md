# FlipRadar Architecture Hardening Requirements

> Mode: Lean Industrial / production-oriented portfolio  
> Created: 2026-08-01  
> Status: active planning spec

## Goal

Move FlipRadar from an MVP-shaped implementation into a cleaner production-oriented modular monolith without changing the user-facing scan behavior.

## Requirements

### R1 — Current baseline steering

WHEN future agents inspect the repo, THE SYSTEM SHALL expose `.ai-rules/product.md`, `.ai-rules/tech.md`, and `.ai-rules/structure.md` as production-oriented current baselines, not PoC/MVP-only baselines.

### R2 — Behavior-preserving modularization

WHEN large modules are split, THE SYSTEM SHALL preserve existing API contracts, scan behavior, UI behavior, and deterministic valuation behavior unless a separate product spec explicitly changes them.

### R3 — Backend composition boundaries

WHEN backend bootstrap is refactored, THE SYSTEM SHALL separate settings, provider construction, storage wiring, route definitions, and application orchestration from provider/domain implementation code.

### R4 — Workflow boundaries

WHEN LangGraph workflow code is refactored, THE SYSTEM SHALL separate workflow state, node implementations, routing decisions, diagnostics/progress shaping, and domain policies.

### R5 — Provider boundaries

WHEN recognition, active pricing, or sold pricing providers are refactored, THE SYSTEM SHALL keep provider-specific HTTP schemas and parsing inside provider packages and expose only provider-neutral domain contracts.

### R6 — Extension boundaries

WHEN extension code is refactored, THE SYSTEM SHALL first extract pure view-model, transport, capture, diagnostics, and state helpers before changing UI rendering behavior.

### R7 — Subject crop readiness

IF subject crop is promoted beyond disabled-by-default / experimental capability, THEN THE SYSTEM SHALL make heavyweight vision dependencies optional, enforce real timeout behavior, and document environment/runbook behavior.

### R8 — Security gate clarity

WHEN an external network host is introduced, THE SYSTEM SHALL either add it to an explicit allowlist with rationale or quarantine the provider as experimental so it does not confuse the required security gate.

### R9 — Quality gates

WHEN architecture hardening changes are made, THE SYSTEM SHALL pass backend unittest discover, contract drift check, extension typecheck, and extension unit tests unless a failure is documented as an unrelated pre-existing blocker.

