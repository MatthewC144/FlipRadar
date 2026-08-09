# Evidence AI Research Deferral Decision

> Status: Accepted  
> Date: 2026-08-08  
> Scope: live scan AI strategy, evidence labeling, dataset growth  
> Related docs: `docs/ai-agent-system-deep-dive.md`, `docs/ai-agent-verifier-guide.md`, `docs/evidence/ai-evals/evidence-labeling-priority-plan.md`

## Context

FlipRadar's current AI layer has three seams:

- Identity AI: cleans noisy Lens / marketplace titles into pricing-safe search keywords.
- Evidence AI: judges whether active/sold listing rows are relevant enough for valuation.
- Candidate / image verifier: optionally checks the captured frame against existing candidates.

The real product pain is uneven:

- Common diecast items often retrieve acceptable active listings once the pricing keyword is reasonable.
- Popular castings and repeatedly manufactured models are much harder: the same casting can have many years, colors, series, Treasure Hunt / Super Treasure Hunt, RLC, premium, custom, error, loose, set, and card variants.

Evidence AI would need to resolve this long-tail variant problem from noisy listing titles. That requires substantial human labeling, adds runtime cost/latency, and may still be unstable because marketplace titles are often incomplete or misleading.

## Decision

Evidence AI is not a near-term production/runtime objective.

The project will:

1. Keep the Evidence AI abstraction and tests as a research/experiment seam.
2. Keep live scan evidence verification deterministic by default.
3. Prefer deterministic high-risk guardrails and UX risk disclosure for known contamination patterns.
4. Continue collecting AI dataset cases toward roughly 120 raw scan cases before the next broad identity-labeling pass.
5. Defer broad evidence-row human labeling until enough hard-negative evidence rows exist to justify a focused benchmark.

Current recommended live configuration remains:

```env
FLIPRADAR_IDENTITY_PROVIDER=identity_ai
FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER=deterministic
FLIPRADAR_VERIFIER_PROVIDER=deterministic
```

## Rationale

Identity AI is the highest-leverage AI layer because it improves the search query before both active and sold retrieval. It is text-only, relatively cheap, and fails safely to deterministic cleanup.

Evidence AI has a worse near-term trade-off:

- It requires many accept/reject labels before quality can be measured honestly.
- It adds latency and model cost to a live-auction workflow.
- It may over-trust semantically similar but economically different variants.
- It is hardest exactly where Hot Wheels pricing is most volatile: popular castings, rare variants, customs, RLC, Treasure Hunt / Super Treasure Hunt, and repeated releases.

This is not a rejection of AI. It is a bounded-AI product decision:

```text
Use AI where it improves quality with acceptable cost.
Do not use AI where labels, latency, and uncertainty make it a poor default.
```

## Consequences

### Immediate product behavior

- Live scans continue to use deterministic evidence relevance.
- Evidence AI is not required to complete the current production-oriented portfolio milestone.
- Evidence labeling of all 812 existing rows is no longer a next-step blocker.
- High-risk listing evidence should be handled by deterministic guardrails and user-visible warnings.

### Dataset strategy

- Continue collecting layered AI scan data.
- Current dataset state: 105 raw scan cases, 101 human-labeled identity cases, and 4 excluded early cases.
- Next target: roughly 120 total raw scan cases before the next broad identity-labeling pass.
- New cases should remain `pending_human_label` until manually verified.
- Ground truth must still be human-owned; system output must not auto-fill labels.
- Human labeling should happen after the dataset has enough diversity, instead of forcing a large labeling pass too early.

### Future Evidence AI evaluation

Evidence AI can be revisited when:

- the dataset reaches roughly 120 raw cases and includes enough hard-negative marketplace evidence rows;
- enough hard negatives exist for repeated casting / variant contamination;
- the team can label a focused subset with clear expected accept/reject decisions;
- deterministic guardrails have reached an obvious plateau.

When revisited, Evidence AI should be benchmarked on a focused hard-negative slice rather than all rows at once.

## Interview framing

A strong interview framing is:

> I evaluated where AI should and should not own decisions. Identity AI became the live path because it improves pricing-query quality with acceptable cost. Evidence AI remained a research seam because evidence relevance for collectible variants is label-heavy, latency-sensitive, and not reliably solved by generic semantic reasoning. I kept deterministic valuation and evidence guardrails as the production path while continuing to collect data for a later focused benchmark.

This shows production judgment, not just model enthusiasm.
