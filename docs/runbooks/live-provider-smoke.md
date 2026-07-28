# FlipRadar Optional Live Provider Smoke Runbook

> Last updated: 2026-07-21  
> Status: Optional / manual only  
> Purpose: verify provider wiring without making paid or flaky live APIs part of required CI.

## Why this is optional

FlipRadar depends on third-party providers for recognition and pricing:

- Serper Lens for image-to-candidate recognition.
- Serper Shopping for active asking references.
- Apify eBay sold listing actor for sold verification.

These providers can be slow, rate-limited, credit-limited, region-sensitive, or return changing marketplace results. Required CI should therefore use deterministic fixtures and mocks. Live smoke is a manual confidence check before demos or after provider adapter changes.

## Preconditions

- `.env` contains the needed provider keys.
- No API key is committed to source control.
- Debug logging is opt-in and bounded.
- The user accepts provider latency/cost for this manual run.

## Manual smoke flow

1. Start the local agent with the intended provider configuration.
2. Pair the extension session token.
3. Open a real Whatnot/TikTok/video frame with a visible carded Hot Wheels item.
4. Click `Scan`.
5. Confirm the UI produces, at minimum:
   - captured frame preview;
   - recognition candidates;
   - active listing section or a clear active provider failure;
   - sold listing section as either pending, upgraded, unavailable, or failed with a provider reason;
   - copyable diagnostics.
6. Copy diagnostics and verify these fields:
   - selected candidate name;
   - selected pricing keyword;
   - recognition provider/timing;
   - active provider raw/accepted counts and timing;
   - sold provider raw/accepted/rejected counts and timing;
   - rejection reasons when sold evidence is filtered.

## Capture protocol

Use this protocol when the goal is to create resume/demo evidence instead of only debugging a single scan.

1. Duplicate `docs/evidence/live-provider-smoke-capture-template.md` into a dated local evidence note, for example:
   - `docs/evidence/live-provider-smoke-YYYY-MM-DD.md`
2. Start the agent and extension with the exact provider configuration you want to validate.
3. Confirm debug/copy diagnostics are enabled, but do not enable raw provider payload capture unless you explicitly need it.
4. Run exactly one scan first. Do not tune the query after seeing the result; the first-run result is the most honest MVP UX signal.
5. Copy diagnostics from the extension.
6. Paste only sanitized diagnostics into the evidence note:
   - keep stage timings;
   - keep provider requested/effective/fallback fields;
   - keep selected candidate, normalized identity, pricing keyword, evidence counts, and rejection reasons;
   - remove API keys, session tokens, raw image payloads, private usernames, and full frame URLs if they expose private data.
7. Record the verdict as `PASS`, `WARN`, or `FAIL`.
8. If the verdict is `WARN` or `FAIL`, create a follow-up task tied to the weakest stage:
   - recognition issue → identity / crop / Lens provider task;
   - active listing issue → query normalization / Serper Shopping task;
   - sold listing issue → Apify actor / sold relevance task;
   - slow scan issue → performance / async UX task;
   - UI confusion → frontend task.

## Suggested evidence fields

At minimum, preserve these fields in the smoke evidence:

| Category | Fields |
|---|---|
| Workflow | final status, scan mode, execution mode, provider state |
| Identity | selected candidate, top candidate confidence, normalized identity, selected pricing keyword |
| Providers | requested/effective recognition, comp, identity, evidence verifier, candidate verifier |
| Evidence | active count, sold count, raw/accepted/rejected counts, rejection reasons |
| Timing | `recognize_item`, `normalize_identity`, `retrieve_comps`, `verify_evidence_relevance`, `calculate_valuation`, optional verifier/repricing stages |
| UX | whether active-first result appeared before sold verification, visible warnings, whether user could copy diagnostics |

## Pass / fail guidance

Pass:

- The app preserves partial value when a provider is slow or unavailable.
- Active-first result appears before sold verification when sold is slow.
- Sold verification never replaces active asking evidence with unrelated sold listings.
- Diagnostics explain provider timing and evidence filtering.

Fail:

- Pricing is blocked solely because Lens confidence is low.
- Active asking price is presented as sold market value.
- Sold evidence with irrelevant titles affects final max bid.
- API keys, session tokens, or unbounded image payloads appear in copied diagnostics.

## Resume/demo interpretation

For a portfolio walkthrough, do not present one live smoke as a benchmark. Present it as a trace:

- fixture tests prove deterministic correctness and eval gates;
- live smoke proves provider wiring, latency visibility, and graceful degradation;
- warnings and rejected evidence are product features, not necessarily failures.

## CI policy

Do not add this live smoke to required CI until FlipRadar has a stable hosted test budget, provider test accounts, and sanitized recorded fixtures.
