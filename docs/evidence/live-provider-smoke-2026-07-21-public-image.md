# Live Provider Smoke — 2026-07-21 Public Image URL

> Verdict: `WARN`  
> Scope: provider-chain smoke using a public image URL, not the full Chrome extension frame-capture path.  
> Safety: API keys, session tokens, raw image payloads, provider payloads, and the full image URL are intentionally omitted.

## Run metadata

| Field | Value |
|---|---|
| Date/time | 2026-07-21 14:22 America/New_York |
| Operator | local developer via Codex |
| Page/source type | public marketplace image URL smoke |
| Item class | non-Hot-Wheels toy result from public image |
| Agent path | direct `run_fixture_scan` provider-chain invocation |
| Extension path | not exercised |

## Provider configuration

| Provider role | Requested | Effective | Fallback reason |
|---|---|---|---|
| Recognition | `serper-lens-public-url-smoke` | `serper-google-lens-title-consensus-v1` | none |
| Identity normalizer | `deterministic` | `deterministic-identity-normalizer-v1` | none |
| Active listing | `serper-shopping` | `serper-google-shopping-active-v1` | none |
| Sold listing | configured Apify sold provider | `apify-memo23-ebay-search-scraper-ppe-v1` | none |
| Evidence verifier | `deterministic` | `deterministic-evidence-relevance-v1` | none |
| Candidate verifier | `not-run` | `not-run` | none |

## Sanitized scan result

| Field | Value |
|---|---|
| Final status | `complete` |
| Total elapsed | `20532.0 ms` |
| Selected candidate | `DC Multiverse McFarlane Toys New | Mercari` |
| Selected pricing keyword | `dc multiverse mcfarlane toys` |
| Normalized identity | `dc multiverse mcfarlane toys` |
| Top candidate confidence | `0.34` |
| Candidate count | `3` |
| Price source | `mixed` |
| Active evidence count | `5` |
| Sold evidence count | `8` |
| Evidence raw / accepted / rejected | `48 / 13 / 35` |
| Main warning(s) | `low_identity_confidence`; public smoke image did not exercise the Hot Wheels target category |

## Candidate summary

| Rank | Candidate | Confidence | Thumbnail present |
|---:|---|---:|---|
| 1 | `DC Multiverse McFarlane Toys New | Mercari` | `0.34` | yes |
| 2 | `DC Multiverse Batman Endless Winter 7" Action Figure with Build-A Frost King Piece and Accessories : Toys & Games - Amazon.com` | `0.1111` | yes |
| 3 | `DC MULTIVERSE BATMAN MCFLARANE 7 INCH FIGURE WITH 22 MOVING PARTS BRAND NEW` | `0.1111` | yes |

## Timing sample

| Stage | Duration | Status |
|---|---:|---|
| `recognize_item` | `2539 ms` | success |
| `normalize_identity` | `0 ms` | success |
| `retrieve_comps` | `17976 ms` | success |
| `verify_evidence_relevance` | `0 ms` | success |
| `calculate_valuation` | `0 ms` | success |
| `verify_candidate` | `0 ms` | success |

Provider-level timing from local sanitized comp debug:

| Provider | Evidence kind | Duration | Raw | Normalized / accepted before graph filter | Rejected |
|---|---|---:|---:|---:|---:|
| `serper-google-shopping-active-v1` | active listing proxy | `905.9 ms` | `40` | `40` | n/a |
| `apify-memo23-ebay-search-scraper-ppe-v1` | sold transaction | `17069.2 ms` | `21` | `8` | `12` |

## Valuation summary

| Field | Value |
|---|---|
| Evidence kind | `sold_transaction` |
| Primary basis | `sold_item_price` |
| Sold range | `$20.74 – $49.24` |
| Center | `$32.98` |
| Sample count | `8` |
| Max bid | `$5.30` |
| Overall confidence | `0.4872` |
| Policy | `sold-transaction-v1` |

## Evidence quality notes

| Area | Observation |
|---|---|
| Recognition candidate relevance | Provider returned coherent toy/action-figure candidates, but not Hot Wheels. This is acceptable for provider-chain smoke and insufficient for Hot Wheels product-quality evidence. |
| Active listing relevance | Active provider returned quickly and produced usable active evidence. |
| Sold listing relevance | Apify sold provider completed but dominated total latency at about 17.1 seconds. |
| Rejection reasons | `identity_match_below_evidence_threshold`, `marketplace_listing_form_ineligible`; provider debug also showed missing model-anchor rejections. |
| Price reasonableness vs visual item | Not evaluated for Hot Wheels because this smoke image produced a DC Multiverse identity. |
| UX behavior | Extension UI was not exercised; this run validates provider wiring and LangGraph timing only. |

## Verdict rationale

`WARN`, not `PASS`, because:

- provider chain worked end-to-end;
- active and sold providers both returned without error;
- LangGraph diagnostics and evidence filtering worked;
- but the input did not validate the target Hot Wheels extension capture path;
- total latency was still about 20.5 seconds, mostly from Apify sold retrieval.

## Follow-up tasks

- [ ] Run a true Chrome extension scan on a visible carded Hot Wheels frame and capture sanitized Copy diagnostics.
- [ ] Compare extension capture-path timings against this public-URL provider-chain smoke.
- [ ] Continue improving sold latency / UX so active-first result is visibly useful while sold verification is pending.
