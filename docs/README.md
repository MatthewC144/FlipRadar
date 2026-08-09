# FlipRadar Documentation Index

> Last updated: 2026-08-09
> Purpose: keep project documentation interview-ready and easy to navigate.

## Read first

| Document | Purpose |
|---|---|
| [`ai-agent-system-deep-dive.md`](ai-agent-system-deep-dive.md) | Interview-ready AI architecture narrative: LangGraph workflow, AI vs deterministic boundary, 101-case eval results, routing trade-offs, and why `identity_ai` is the current live strategy. |
| [`ai-agent-layer-production-hardening-prd.md`](ai-agent-layer-production-hardening-prd.md) | Production hardening PRD for the AI-agent layer: measurable evals, routing, observability, stale-write safety, and portfolio evidence. |
| [`ai-agent-verifier-guide.md`](ai-agent-verifier-guide.md) | Practical guide to Identity AI, Evidence AI, and candidate/image verifier behavior and configuration. |
| [`ai-agent-workflow-architecture.md`](ai-agent-workflow-architecture.md) | Current LangGraph workflow map and provider seam overview. |
| [`PROJECT-LOG.md`](PROJECT-LOG.md) | Chronological project log and decision history. |

## Product and architecture sources

| Document | Purpose |
|---|---|
| [`FlipRadar_Production_Oriented_Portfolio_PRD.md`](FlipRadar_Production_Oriented_Portfolio_PRD.md) | Portfolio-oriented product and engineering roadmap. |
| [`ARCHITECTURE_HARDENING_PLAN.md`](ARCHITECTURE_HARDENING_PLAN.md) | Architecture hardening plan and implementation slices. |
| [`architecture-layer-boundaries.md`](architecture-layer-boundaries.md) | Current layer ownership and import/responsibility rules. |
| [`provider-budget-policy.md`](provider-budget-policy.md) | Provider timeout, blocking, budget, fallback, and active-first/sold-late policy. |
| [`Performance_Optimization_RFC.md`](Performance_Optimization_RFC.md) | Performance/cache/persistence optimization source for earlier performance slices. |
| [`FlipRadar_Subject_Crop_PRD_v1.0.docx`](FlipRadar_Subject_Crop_PRD_v1.0.docx) | Subject-crop/vision PRD. Kept as a future recognition-quality reference; crop remains disabled/shadow until benchmarked. |

## Benchmarks and checklists

| Document | Purpose |
|---|---|
| [`BENCHMARKS.md`](BENCHMARKS.md) | Current benchmark interpretation, quality gates, latency snapshots, and benchmark integrity rules. |
| [`ai-identity-layer-checklist.md`](ai-identity-layer-checklist.md) | Historical AI identity-layer task checklist. Kept because it documents the evolution of the current AI seams. |
| [`platform-foundation-checklist.md`](platform-foundation-checklist.md) | Historical platform foundation checklist. Kept as project-stage evidence, but not the current execution source of truth. |

## Decisions

| Document | Purpose |
|---|---|
| [`decisions/manual-scan-valuation-poc.md`](decisions/manual-scan-valuation-poc.md) | Original manual-scan valuation PoC decision record. |
| [`decisions/ADR-model-artifact.md`](decisions/ADR-model-artifact.md) | Model/reference artifact ADR. |
| [`decisions/ai-verifier-abstraction.md`](decisions/ai-verifier-abstraction.md) | Decision record for verifier abstraction. |
| [`decisions/evidence-ai-research-deferral.md`](decisions/evidence-ai-research-deferral.md) | Decision record explaining why Evidence AI is kept as a research seam while live scan uses deterministic evidence guardrails. |
| [`decisions/active-first-sold-late-ui.md`](decisions/active-first-sold-late-ui.md) | Product decision for active-first/sold-late UX. |
| [`decisions/progress-persistence-ownership.md`](decisions/progress-persistence-ownership.md) | Progress persistence ownership decision. |

## Runbooks and RFCs

| Document | Purpose |
|---|---|
| [`runbooks/local-verification.md`](runbooks/local-verification.md) | Local verification commands and scope. |
| [`runbooks/local-agent-pairing.md`](runbooks/local-agent-pairing.md) | Extension-to-agent pairing instructions. |
| [`runbooks/live-provider-smoke.md`](runbooks/live-provider-smoke.md) | Optional live-provider smoke test protocol. |
| [`runbooks/scan-lifecycle.md`](runbooks/scan-lifecycle.md) | Scan lifecycle operational guide. |
| [`rfcs/scan-state-machine-and-trace.md`](rfcs/scan-state-machine-and-trace.md) | Scan state machine and additive trace semantics. |

## Evidence

| Path | Purpose |
|---|---|
| [`evidence/ai-evals/`](evidence/ai-evals/) | AI and evidence evaluation outputs, labeling queues, and comparison reports. |
| [`evidence/ai-identity-layer-verification.md`](evidence/ai-identity-layer-verification.md) | AI identity-layer verification evidence. |
| [`evidence/architecture-audit-2026-08-01.md`](evidence/architecture-audit-2026-08-01.md) | Architecture audit evidence. |
| [`evidence/platform-foundation-verification.md`](evidence/platform-foundation-verification.md) | Platform foundation verification evidence. |
| [`evidence/live-provider-smoke-capture-template.md`](evidence/live-provider-smoke-capture-template.md) | Template for future sanitized live-smoke traces. |
| [`evidence/live-provider-smoke-2026-07-21-public-image.md`](evidence/live-provider-smoke-2026-07-21-public-image.md) | Historical public-image live-provider smoke evidence. |
| [`evidence/model-supply-chain/manifest.yaml`](evidence/model-supply-chain/manifest.yaml) | Model artifact supply-chain manifest. |

## Cleanup policy

- Keep AI, LangGraph, evaluation, provider, pricing-safety, and architecture documents.
- Keep historical checklists only when they explain why the current architecture exists.
- Delete local OS artifacts such as `.DS_Store`.
- Move obsolete PRDs or superseded docs out of `docs/` only after their replacement is listed here.
