# Active-first / Sold-late UI Decision

> Status: Accepted for MVP baseline  
> Date: 2026-07-19  
> Related history: public specs removed; see `docs/PROJECT-LOG.md` for the original task trail.

## Context

Live auction decisions are time-constrained. Active listing data often returns faster than sold listing data, while sold listing data is more valuable but slower and noisier.

Earlier UI iterations risked making the user wait for sold comps before seeing a usable estimate. That creates poor live-auction UX.

## Decision

The Scan UI uses an **Active-first / Sold-late** information architecture.

### Primary decision area

The first available estimate should be visible as soon as active asking evidence is available:

- captured frame;
- top candidate and confidence;
- Active Listings price/range;
- active evidence count/confidence;
- risk warnings.

### Secondary verification area

Sold evidence is shown as a verification/upgrade lane:

- unavailable / verifying / available status;
- sold range only when enough relevant sold evidence survives quality gates;
- sold rejection diagnostics kept available but not dominant;
- sold market value can upgrade the result when available.

### History

History stays compact and decision-oriented:

- one row per scan;
- thumbnail or icon;
- product name;
- time;
- asking price label;
- match badge;
- no auto-bid or transaction language.

## UX language rules

- Active listings are **asking prices**, not sold market value.
- Sold evidence is **sold transaction evidence** only after relevance filtering.
- If sold is unavailable but active exists, the scan is still useful.
- Low identity confidence is a warning, not a hard stop.
- Diagnostics should be copyable for support/debugging, not the main decision surface.

## Engineering rules

- `fast_priced` with active evidence must render an available active card.
- Late sold refresh must not clear active estimate.
- Sold upgrade may update the same scan/history item with a higher sequence.
- UI must continue to suppress stale/older progress responses by sequence.
- History should prefer active asking display unless sold verification is the explicit selected historical context.

## Resume framing

This UI decision supports the broader AI-agent story:

```text
AI/visual search proposes identity
→ active evidence gives fast estimate
→ background agent verifies sold evidence
→ deterministic valuation and risk explanation stay transparent
```

The product demonstrates how to design an AI-assisted workflow around latency, uncertainty, and evidence quality rather than waiting for a perfect model answer.
