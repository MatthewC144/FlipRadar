# Local Agent pairing runbook

## Purpose

Pair one unpacked FlipRadar extension with the loopback Agent without placing the Apify token in Chrome, source code, logs or URLs.

## Configure

1. Generate a per-launch random session value of at least 32 characters, for example with `openssl rand -hex 32`.
2. Copy `.env.example` to the ignored `.env`.
3. Set `FLIPRADAR_SESSION_TOKEN` to the generated value.
4. For live recognition, set the server-only `APIFY_API_TOKEN` and choose one recognition provider:
   - `FLIPRADAR_RECOGNITION_PROVIDER=picimagesearch` for the original PicImageSearch Lens path.
   - `FLIPRADAR_RECOGNITION_PROVIDER=serpapi-google-lens` for the SerpApi managed Lens path. This also requires `SERPAPI_API_KEY` (or `SERP_API_KEY` / `SERPAPI_KEY`) and `FLIPRADAR_FRAME_STAGING_PUBLIC_BASE_URL`.
   - Leave the recognition setting empty only for deterministic demo mode.
5. Build the production extension with `pnpm --filter @flipradar/extension build`, load `apps/extension/dist/` as the unpacked extension, and copy its 32-character extension ID. Production builds send `execution_mode=live`; `dist-e2e/` is fixture-only and must not be used for live scans.
6. Set `FLIPRADAR_EXTENSION_ORIGIN=chrome-extension://<extension-id>`.
7. In the extension service worker DevTools console, store the same pairing value:

   ```js
   await chrome.storage.session.set({
     flipradarSessionToken: "<per-launch pairing value>",
   });
   ```

8. Source `.env`, then start the Agent on the fixed address:

   ```sh
   PYTHONPATH=services/agent/src:packages/contracts/generated/python \
     services/agent/.venv/bin/python -m uvicorn \
     flipradar_agent.app:app --host 127.0.0.1 --port 8765
   ```

The Agent health endpoint reports `not_ready` until both server-side pairing settings are valid. Scan requests fail closed unless Host, Origin and `X-FlipRadar-Session` all match.

With PicImageSearch enabled, health reports `capabilities: ["live"]` and the `picimagesearch-google-lens-3.12.11-title-consensus-v1` adapter. No frame is sent merely by starting the Agent or opening Whatnot. A trusted click on **Scan** sends the captured in-memory frame to Google Lens, then sends only the bounded candidate name to the Apify sold-listings provider. PicImageSearch is an unofficial, experimental HTML parser; provider changes may produce a safe degraded result.

With SerpApi enabled, health reports `serpapi-google-lens-products-title-consensus-v1`. The adapter uses SerpApi Google Lens Products API semantics (`engine=google_lens`, `type=products`) and reads bounded product-oriented titles from `visual_matches`. SerpApi requires an HTTPS provider-fetchable image URL, so `FLIPRADAR_FRAME_STAGING_PUBLIC_BASE_URL` must point to an HTTPS public tunnel or controlled public Agent base URL that forwards to this local Agent. The staging route is `/api/v1/staged-frames/{unguessable-token}`; frames are kept only in Agent memory, are single-use/short-lived, return `Cache-Control: no-store`, and are cleaned in the provider call's `finally` path. A plain `127.0.0.1` URL will not work because SerpApi cannot fetch your local loopback address.

For local SerpApi smoke, Cloudflare Tunnel can replace ngrok:

```sh
cloudflared tunnel --protocol http2 --edge-ip-version 4 --url http://127.0.0.1:8765
```

Use the printed `https://*.trycloudflare.com` URL as `FLIPRADAR_FRAME_STAGING_PUBLIC_BASE_URL`, then start the Agent with `FLIPRADAR_RECOGNITION_PROVIDER=serpapi-google-lens`. The `--protocol http2 --edge-ip-version 4` flags avoid common quick-tunnel QUIC/IPv6 instability. Account-less quick tunnels are temporary; update the environment value whenever cloudflared prints a new URL.

## Rotation

- Generate a new value on each Agent restart.
- Replace the server environment value and the `chrome.storage.session` value.
- Never store `APIFY_API_TOKEN` in `chrome.storage`, the Extension bundle or this runbook.
- If a token appears in chat, logs, source or a URL, revoke it at the provider and replace it.

## Symptoms

| Symptom | Likely cause | Action |
|---|---|---|
| Health is `not_ready` | Missing/short session value or invalid extension origin | Correct both environment values and restart |
| HTTP 401 | Pairing values differ | Rotate and set the same new value on both sides |
| HTTP 403 | Extension origin differs | Recheck the unpacked extension ID |
| HTTP 400 invalid host | Request used `localhost` or another host | Use exactly `127.0.0.1:8765` |
| HTTP 413 | Missing/invalid length or oversized body/frame/metadata | Retry one bounded JPEG/WebP frame |
| Agent startup fails for SerpApi | Missing key or missing HTTPS staging public base URL | Set `SERPAPI_API_KEY` and `FLIPRADAR_FRAME_STAGING_PUBLIC_BASE_URL=https://<public-tunnel>` |
| Cloudflare URL returns NXDOMAIN | Account-less quick tunnel hostname was not published or tunnel disconnected | Restart `cloudflared tunnel --protocol http2 --edge-ip-version 4 --url http://127.0.0.1:8765` and update the staging base URL |
| HTTP 409 mode mismatch | Agent and Extension use different demo/live modes | Use production `dist/` with a live provider, or `dist-e2e/` with demo mode; restart/reload both |
| `RECOGNITION_TIMEOUT` | Google Lens did not finish inside the request budget | Retry manually once later; do not loop or enable auto scan |
| Low-confidence warning | Reverse-image titles did not reach 0.60 consensus, but candidates existed | Treat valuation as high-risk reference only; manually verify candidate identity and sold evidence before bidding |
| `UNSUPPORTED_OR_UNRECOGNIZED_ITEM` | Reverse-image provider returned no usable product candidates | Retry with a clearer frame; no valuation is attempted |
