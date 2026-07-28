# Live Provider Smoke Capture Template

> Status: template — copy this file when recording a real live-provider smoke sample.  
> Do not commit API keys, session tokens, full frame payloads, or private marketplace/user data.

## Run metadata

| Field | Value |
|---|---|
| Date/time | `YYYY-MM-DD HH:mm TZ` |
| Operator | `local developer` |
| Page/source type | `Whatnot / TikTok / local test video / other` |
| Item class | `carded Hot Wheels / other diecast / unknown` |
| Agent base URL | `http://127.0.0.1:<port>` |
| Extension build | `local unpacked extension` |

## Provider configuration

| Provider role | Requested | Effective | Fallback reason |
|---|---|---|---|
| Recognition | `serper_lens` |  |  |
| Identity normalizer | `deterministic / openai` |  |  |
| Active listing | `serper_shopping` |  |  |
| Sold listing | `apify_ebay_sold` |  |  |
| Evidence verifier | `deterministic / openai` |  |  |
| Candidate verifier | `disabled / deterministic / openai` |  |  |

## Sanitized scan result

| Field | Value |
|---|---|
| Final status | `complete / degraded / failed` |
| Selected candidate |  |
| Selected pricing keyword |  |
| Normalized identity |  |
| Top candidate confidence |  |
| Price source | `active_listing_proxy / sold_transaction / mixed / none` |
| Active evidence count |  |
| Sold evidence count |  |
| Evidence accepted / rejected |  |
| Main warning(s) |  |

## Timing sample

Paste stage timings from Copy diagnostics or server output:

| Stage | Duration | Status |
|---|---:|---|
| `recognize_item` |  |  |
| `normalize_identity` |  |  |
| `retrieve_comps` |  |  |
| `verify_evidence_relevance` |  |  |
| `calculate_valuation` |  |  |
| `verify_candidate` |  |  |
| `retrieve_repriced_comps` |  |  |
| `calculate_repriced_valuation` |  |  |

## Evidence quality notes

| Area | Observation |
|---|---|
| Recognition candidate relevance |  |
| Active listing relevance |  |
| Sold listing relevance |  |
| Rejection reasons |  |
| Price reasonableness vs visual item |  |
| UX behavior | Did active-first value appear before sold verification? |

## Copied diagnostics summary

Paste only sanitized diagnostics. Remove:

- API keys;
- session tokens;
- full image/frame URLs if they expose private data;
- raw base64/image payloads;
- private usernames/order data.

```text
<sanitized diagnostics here>
```

## Verdict

| Result | Meaning |
|---|---|
| `PASS` | Live providers returned partial or complete value, UI stayed usable, and diagnostics explain timing/evidence quality. |
| `WARN` | Product was usable but provider latency, low confidence, or weak evidence needs follow-up. |
| `FAIL` | Scan failed, pricing was blocked incorrectly, or irrelevant evidence drove valuation. |

Verdict: `PASS / WARN / FAIL`

Follow-up tasks:

- [ ] 
