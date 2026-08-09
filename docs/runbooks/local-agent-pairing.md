# Local Agent pairing runbook

## Purpose

Pair one unpacked FlipRadar extension with the loopback Agent without placing the Apify token in Chrome, source code, logs or URLs.

## Configure

1. Generate a per-launch random session value of at least 32 characters, for example with `openssl rand -hex 32`.
2. Copy `.env.example` to the ignored `.env`.
3. Set `FLIPRADAR_SESSION_TOKEN` to the generated value.
4. For live recognition, set the server-only `APIFY_API_TOKEN` when sold-listing lookup is available and choose one recognition provider:
   - `FLIPRADAR_RECOGNITION_PROVIDER=picimagesearch` for the original PicImageSearch Lens path.
   - `FLIPRADAR_RECOGNITION_PROVIDER=serpapi-google-lens` for the SerpApi managed Lens path. This also requires `SERPAPI_API_KEY` (or `SERP_API_KEY` / `SERPAPI_KEY`) and `FLIPRADAR_FRAME_STAGING_PUBLIC_BASE_URL`.
   - Leave the recognition setting empty only for deterministic demo mode.
5. Optional: set an active asking-price provider:
   - Recommended now: `FLIPRADAR_ACTIVE_PRICE_PROVIDER=serper-shopping` uses `X_API_KEY` (or `SERPER_API_KEY` / `SERPER_DEV_API_KEY`).
   - Backup only: `FLIPRADAR_ACTIVE_PRICE_PROVIDER=serpapi-google-shopping-light` uses `SERPAPI_API_KEY`.
   Both options only fill the Active Listings lane as an asking proxy; neither is sold price, market value or final sold valuation.
6. Build the production extension with `pnpm --filter @flipradar/extension build`, load `apps/extension/dist/` as the unpacked extension, and copy its 32-character extension ID. Production builds send `execution_mode=live`; `dist-e2e/` is fixture-only and must not be used for live scans.
7. Set `FLIPRADAR_EXTENSION_ORIGIN=chrome-extension://<extension-id>`.
8. In the extension service worker DevTools console, store the same pairing value:

   ```js
   await chrome.storage.session.set({
     flipradarSessionToken: "<per-launch pairing value>",
   });
   ```

9. Source `.env`, then start the Agent on the fixed address:

   ```sh
   PYTHONPATH=services/agent/src:packages/contracts/generated/python \
     services/agent/.venv/bin/python -m uvicorn \
     flipradar_agent.app:app --host 127.0.0.1 --port 8765
   ```

The Agent health endpoint reports `not_ready` until both server-side pairing settings are valid. Scan creation requests fail closed unless Host, Origin and `X-FlipRadar-Session` all match. Progress polling uses exact Host plus `X-FlipRadar-Session`; MV3 service-worker GET polling may omit `Origin`, so Origin is not required for `GET /api/v1/scans/{scan_id}`.

After restart, verify health before scanning:

```sh
curl http://127.0.0.1:8765/api/v1/health
```

For the current Serper active-price path, expect `active_price_provider` to be `serper-google-shopping-active-v1`. If it is `none`, the Agent did not load `FLIPRADAR_ACTIVE_PRICE_PROVIDER`; restart after checking `.env`.

With PicImageSearch enabled, health reports `capabilities: ["live"]` and the `picimagesearch-google-lens-3.12.11-title-consensus-v1` adapter. No frame is sent merely by starting the Agent or opening Whatnot. A trusted click on **Scan** sends the captured in-memory frame to Google Lens, then sends only the bounded candidate name to the Apify sold-listings provider. PicImageSearch is an unofficial, experimental HTML parser; provider changes may produce a safe degraded result.

With SerpApi enabled, health reports `serpapi-google-lens-products-title-consensus-v1`. The adapter uses SerpApi Google Lens Products API semantics (`engine=google_lens`, `type=products`) and reads bounded product-oriented titles from `visual_matches`. SerpApi requires an HTTPS provider-fetchable image URL, so `FLIPRADAR_FRAME_STAGING_PUBLIC_BASE_URL` must point to an HTTPS public tunnel or controlled public Agent base URL that forwards to this local Agent. The staging route is `/api/v1/staged-frames/{unguessable-token}`; frames are kept only in Agent memory, return `Cache-Control: no-store`, and remain fetchable only until the short TTL expires. The provider call's `finally` path records cleanup intent, but does not immediately invalidate the URL because SerpApi／Google may refetch the same staged frame multiple times during one scan. A plain `127.0.0.1` URL will not work because SerpApi cannot fetch your local loopback address.

For latency diagnosis, leave `FLIPRADAR_SERPAPI_LENS_TIMEOUT_SECONDS` empty so the SerpApi Lens HTTP request has no client-side timeout and can finish naturally. If you need to restore a hard cap, set it to a positive number such as `15`. When `FLIPRADAR_DEBUG_CAPTURE_DIR=debug-captures/serpapi` is set, each scan writes the raw frame and per-attempt NDJSON plus an appended `stage-timings.ndjson` summary containing frame size, staging publish latency, SerpApi elapsed time, adapter total time, result/error and candidate counts. The folder is git-ignored; remove or unset the debug env when you no longer want local frame files.

With Serper Lens enabled, set `FLIPRADAR_RECOGNITION_PROVIDER=serper-lens` and provide `X_API_KEY` (or `SERPER_API_KEY` / `SERPER_DEV_API_KEY`) server-side. This path calls `POST https://google.serper.dev/lens` with header `X-API-KEY` and JSON body containing the staged frame URL plus bounded search parameters (`gl=us`, `hl=en`, `num=10`). It uses the same short-TTL `/api/v1/staged-frames/{unguessable-token}` route and the same debug capture folder. Candidate normalization uses title-like result text and intentionally ignores platform/source metadata such as `source` and `displayedLink`. Leave `FLIPRADAR_SERPER_LENS_TIMEOUT_SECONDS` empty for no client-side timeout, or set a positive number to cap the request.

With `FLIPRADAR_ACTIVE_PRICE_PROVIDER=serper-shopping`, the Agent queries Serper Google Shopping with the normalized Top-1 recognition candidate name. This is the current recommended active-price provider. It calls `POST https://google.serper.dev/shopping` with server-only `X-API-KEY` and JSON body `{"q": "<normalized keyword>", "num": 40}`. `FLIPRADAR_ACTIVE_PRICE_PROVIDER=serpapi-google-shopping-light` remains implemented as a backup. These requests send text only, not the frame bytes. The adapters read bounded title/source/price-like fields and emit `active_listing_proxy` / `active_asking` evidence. Product links, thumbnails/images, raw provider JSON and provider archive IDs must not appear in `ScanResult`, logs or UI. If sold evidence is unavailable or insufficient but at least three active asking references survive filters, the UI may show an Active Listings asking proxy / approximate bid with risk warning.

When an active provider is enabled, live async scans use a late sold refresh: recognition and Active Listings can render first as `fast_priced`, while sold listings continue in the background and update the same scan to `completed` when sold evidence is ready. If sold lookup fails after Active Listings are available, the scan completes with the active proxy and a warning instead of blocking forever.

For API-mode sold listings, set `FLIPRADAR_SOLD_PRICE_PROVIDER=apify-memo23-ebay-search-scraper-ppe`. During active-only dataset collection, set `FLIPRADAR_SOLD_PRICE_PROVIDER=disabled` to skip late sold refresh while keeping recognition, Identity AI, and active-price evidence collection enabled. The sold lane uses Apify through the server-side `APIFY_API_TOKEN`; no project-local browser scraper is used. Other API providers remain available as fallbacks: `apify-automation-lab-ebay-sold` and `apify-caffein-ebay-sold-listings`. `FLIPRADAR_APIFY_ASYNC_RUNS=1` applies to Apify providers and can keep sold refresh asynchronous when Active Listings are rendered first. Set `FLIPRADAR_COMPARE_LEGACY_SOLD_PROVIDER=1` only when intentionally running Apify shadow comparison. Shadow evidence is logged for comparison but is not used for valuation. In debug mode, compare:

- `comp-timings.ndjson`: per-provider `raw_count`, `normalized_count`, `elapsed_ms`, `status`, `error_code`.
- `provider-payloads.ndjson`: `apify_memo23_sold_response_payload`, `apify_automation_lab_sold_response_payload` or `apify_sold_response_payload`.
- `sold_provider_shadow_compare`: primary and shadow normalized-count comparison summary.

SerpApi Shopping Light active proxy intentionally does not force provider `no_cache`. A live smoke showed cold/no-cache lookup timing out beyond 8 seconds, while the normal cached/light path returned shopping results in sub-second latency. This is a speed-first active asking proxy, not sold evidence.

For local SerpApi smoke, Cloudflare Tunnel can replace ngrok:

```sh
cloudflared tunnel --protocol http2 --edge-ip-version 4 --url http://127.0.0.1:8765
```

Use the printed `https://*.trycloudflare.com` URL as `FLIPRADAR_FRAME_STAGING_PUBLIC_BASE_URL`, then start the Agent with `FLIPRADAR_RECOGNITION_PROVIDER=serpapi-google-lens`. The `--protocol http2 --edge-ip-version 4` flags avoid common quick-tunnel QUIC/IPv6 instability. Account-less quick tunnels are temporary; update the environment value whenever cloudflared prints a new URL.

## Cache and timing diagnostics

When `FLIPRADAR_ENABLE_SQLITE_PERSISTENCE=1` or `FLIPRADAR_AGENT_DB_PATH` is set, the Agent uses SQLite-backed recognition and comp caches. This is a local performance cache, not a product catalog.

- Recognition cache key is provider id + frame hash.
- Comp cache key is provider id + evidence kind + canonical keyword.
- Sold comp cache defaults to longer TTL than active asking cache because sold history changes slower than seller asking prices.
- Fresh comp cache hits return immediately.
- Stale comp cache hits return cached evidence immediately and refresh the same cache key in the background.
- Cache stats are limited to hit/miss/stale/expired/entry counts. Do not log frame bytes, staged URLs, provider API keys or raw provider payloads as cache telemetry.
- Use the timing analyzer to confirm speed and cache behavior:

```bash
PYTHONPATH=services/agent/src:packages/contracts/generated/python \
  services/agent/.venv/bin/python services/agent/scripts/analyze_timings.py \
  --db .flipradar/agent.db --limit 10
```

Expected cache states in the report:

- `miss`: provider was called.
- `fresh_hit`: cached evidence was used; no live provider call was needed.
- `stale_hit`: cached evidence was used immediately; a background refresh was scheduled.
- `stale_refresh`: background refresh completed or failed and was recorded separately.

## Rotation

- Generate a new value on each Agent restart.
- Replace the server environment value and the `chrome.storage.session` value.
- Never store `APIFY_API_TOKEN` in `chrome.storage`, the Extension bundle or this runbook.
- If a token appears in chat, logs, source or a URL, revoke it at the provider and replace it.

## Symptoms

| Symptom | Likely cause | Action |
|---|---|---|
| Health is `not_ready` | Missing/short session value or invalid extension origin | Correct both environment values and restart |
| Health shows `active_price_provider: none` | Agent was started before setting active provider, or `.env` was not sourced | Set `FLIPRADAR_ACTIVE_PRICE_PROVIDER=serper-shopping`, source `.env`, restart Agent |
| HTTP 401 | Pairing values differ | Rotate and set the same new value on both sides |
| HTTP 403 | Extension origin differs | Recheck the unpacked extension ID |
| `Agent progress request failed (403)` | Older Agent build required Origin on progress GET | Restart the latest Agent; progress polling should use Host + session token and no longer require Origin |
| `Agent progress polling did not complete in time` | Older extension polling window was shorter than live Lens timeout, or Agent was not restarted after the polling fix | Rebuild/reload the latest extension, restart Agent, then retry once; backend should return terminal `RECOGNITION_TIMEOUT` degraded instead of client polling timeout |
| HTTP 400 invalid host | Request used `localhost` or another host | Use exactly `127.0.0.1:8765` |
| HTTP 413 | Missing/invalid length or oversized body/frame/metadata | Retry one bounded JPEG/WebP frame |
| Agent startup fails for SerpApi | Missing key or missing HTTPS staging public base URL | Set `SERPAPI_API_KEY` and `FLIPRADAR_FRAME_STAGING_PUBLIC_BASE_URL=https://<public-tunnel>` |
| Active Listings stays unavailable | Active provider disabled, missing provider key, or fewer than three usable asking references | Set `FLIPRADAR_ACTIVE_PRICE_PROVIDER=serper-shopping` with `X_API_KEY` / `SERPER_API_KEY`, or fallback to `serpapi-google-shopping-light` with `SERPAPI_API_KEY`; treat unavailable active proxy as safe degradation |
| Active Listings provider times out | Provider cold/no-cache path or external SERP delay | Keep the default Shopping Light path without forced `no_cache`; retry once manually if needed |
| Apify actor shows results later but UI initially shows no sold listings | Sold refresh is intentionally late; Active Listings render first and Sold Listings update after Apify completes | Keep polling open; ensure latest extension is loaded and `FLIPRADAR_APIFY_SOLD_TIMEOUT_SECONDS` is high enough, e.g. `45` |
| Need to compare new vs legacy sold scraper quality | Shadow compare is disabled or debug logs are off | Set `FLIPRADAR_SOLD_PRICE_PROVIDER=apify-automation-lab-ebay-sold`, `FLIPRADAR_COMPARE_LEGACY_SOLD_PROVIDER=1`, `FLIPRADAR_DEBUG_CAPTURE_DIR=debug-captures/serper`, and optionally `FLIPRADAR_DEBUG_PROVIDER_PAYLOADS=1` |
| Cloudflare URL returns NXDOMAIN | Account-less quick tunnel hostname was not published or tunnel disconnected | Restart `cloudflared tunnel --protocol http2 --edge-ip-version 4 --url http://127.0.0.1:8765` and update the staging base URL |
| HTTP 409 mode mismatch | Agent and Extension use different demo/live modes | Use production `dist/` with a live provider, or `dist-e2e/` with demo mode; restart/reload both |
| `RECOGNITION_TIMEOUT` | Google Lens did not finish inside the request budget | Retry manually once later; do not loop or enable auto scan |
| Low-confidence warning | Reverse-image titles did not reach 0.60 consensus, but candidates existed | Treat valuation as high-risk reference only; manually verify candidate identity and sold evidence before bidding |
| `UNSUPPORTED_OR_UNRECOGNIZED_ITEM` | Reverse-image provider returned no usable product candidates | Retry with a clearer frame; no valuation is attempted |
