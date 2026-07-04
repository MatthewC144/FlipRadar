# Live Recognition Readiness

> Date: 2026-07-01  
> Mode: Lean Industrial  
> Verdict: **ADAPTER BUILT / LIVE EVAL PENDING — PicImageSearch Google Lens**

## Current implementation

- `RecognitionPort` and deterministic demo adapter exist and are covered by unit/integration tests.
- The graph already supports confirmed, uncertain, unsupported, timeout, and error routing.
- Demo recognition only accepts checksum-pinned project-authored synthetic fixtures; it is not live CV.

## Local runtime inventory

- Development machine: Apple Silicon M4, 16 GB memory.
- No existing Ollama executable/model was found.
- The project virtual environment does not currently contain Torch, OpenCLIP, Transformers, ONNX Runtime, OpenCV, Pillow, Tesseract bindings, or another vision inference runtime.
- No model artifact, reference catalog, or golden image was downloaded during this check.

## Selected direction

- The user explicitly selected `kitUIN/PicImageSearch` as the PoC reverse-image provider path.
- No local reference catalog will be built; the product space is intentionally open-ended.
- The adapter will send only a Manual Scan's bounded in-memory image bytes to the fixed Google Lens endpoint through exact-pinned PicImageSearch.
- The integration is unofficial and experimental. Its parsed titles are untrusted evidence; FlipRadar's deterministic consensus score is not a Google/model confidence.
- The default demo adapter remains active until offline adapter tests pass and live mode is explicitly configured.

## Implemented controls

- Exact dependency: `PicImageSearch==3.12.11`; uv lock records wheel and source hashes.
- Adapter ID: `picimagesearch-google-lens-3.12.11-title-consensus-v1`.
- Fixed `https://lens.google.com` upload and `https://www.google.com` result endpoints; TLS verification on, 3-second request timeout, no proxy configuration and no adapter retry.
- Manual live mode accepts only bounded JPEG/WebP bytes. It never accepts a caller-supplied image URL, writes a catalog, persists the frame, or returns/logs provider URLs, thumbnails or HTML.
- At most the first 10 titles are normalized; control characters are removed, whitespace is collapsed and each title is capped at 160 characters.
- `title-consensus-v1` deterministically clusters bounded identity tokens. Cluster support divided by valid title count is the FlipRadar confidence; it is not a Google confidence. Confirmed threshold is now 0.60; lower-confidence candidates can still be valued only with an explicit high-risk warning.
- Timeout and malformed/provider errors become `RECOGNITION_TIMEOUT`／`RECOGNITION_ERROR`; graph tests prove comp is not called.
- Default startup remains demo. `FLIPRADAR_RECOGNITION_PROVIDER=picimagesearch` enables live recognition and automatically selects the existing Apify sold-listings comp adapter.
- Production Extension build sends `execution_mode=live`; the isolated E2E build remains `fixture`. Service-worker validation requires the build-time mode and rejects mismatched Agent results.

## Verification

- Agent unit/integration/security: **68 PASS**.
- Contract drift and contract typecheck: **PASS**.
- Extension: **14 PASS**, typecheck, production live build and isolated E2E fixture build **PASS**.
- Agent source/wheel build: **PASS**.
- Runtime readiness smoke: **PASS** — loopback health returned HTTP 200, `capabilities=["live"]`, `recognition_mode="live"` and adapter `picimagesearch-google-lens-3.12.11-title-consensus-v1`.
- First rights-cleared live frame provider smoke: **DEGRADED** — request completed with HTTP 200, but no usable `raw` titles were parsed; graph returned `UNSUPPORTED_OR_UNRECOGNIZED_ITEM` and did not call Apify.
- Remediation added `related_searches` as a second bounded title source under the same 10-result, sanitization, deterministic-consensus and 0.80 abstention controls. Offline verification is **69 Agent PASS / 15 Extension PASS**.
- Live remediation retest: **FAIL** — still 0 candidates and `UNSUPPORTED_OR_UNRECOGNIZED_ITEM`; no Apify call occurred.
- Upstream confirmation: PicImageSearch issue [#341](https://github.com/kitUIN/PicImageSearch/issues/341), opened 2026-03-03, remains pinned/open and shows no linked development branch or pull request.
- Google Image fallback: **FAIL** — `PicImageSearch.Google` bytes-only title parser was selected explicitly (`picimagesearch-google-image-3.12.11-title-consensus-v1`), runtime health confirmed the adapter, and the live request returned HTTP 200 with 0 candidates. No thumbnail/page fetch or Apify request occurred.
- Custom Search API review: **NOT A REPLACEMENT** — official Google docs describe Custom Search JSON API as programmatic retrieval of web/image results from a Programmable Search Engine using an API key, with `cse.list` as a GET endpoint whose request body must be empty. The required input is a text search query; `searchType=image` returns image results for that text query and does not accept captured frame bytes. Google also marks the API closed to new customers, with existing customers required to transition by 2027-01-01.
- Google Cloud Vision candidate path: **NEXT OFFICIAL API OPTION** — Vision `images:annotate` can accept base64 image content and run Web Detection/Text Detection without a product catalog. This fits the no-catalog constraint better than Product Search, but requires Google Cloud setup, billing/API enablement and server-side credentials before live frame disclosure.
- SerpApi Google Lens review: **VIABLE WITH STAGING** — official SerpApi docs expose `engine=google_lens`, with visual/product/exact-match style results, but require an image `url` parameter. It can test Lens result quality faster than another local parser, but the current bytes-only Manual Scan flow would need short-lived server-side frame staging before implementation.
- Scrapeless Google Lens review: **POSSIBLE / NEEDS SCHEMA CONFIRMATION** — Scrapeless public pages describe Deep SerpApi support for Google Lens, structured JSON, built-in proxy/CAPTCHA handling, and low-latency SERP retrieval. The accessible API reference did not expose a specific Google Lens request/response schema in this review, so adoption requires playground/API-reference confirmation before adapter work.
- Ephemeral staging decision: **BACKUP OPTION / NO LOCAL DISK PERSISTENCE** — the staging URL path is documented as a single-scan cache shim only. Default TTL must be at most 60 seconds. Because SerpApi／Google Lens may refetch the same URL multiple times during one scan, provider-call `finally` records cleanup intent but keeps the in-memory frame fetchable until TTL expiry; staged bytes and URLs must not enter the repo, browser storage, normal logs, ScanResult or UI. This avoids local screenshot buildup, but cannot prove the downstream Lens provider performs no internal caching.
- `dessant/search-by-image` review: **REFERENCE ONLY** — the repo is a mature GPL-3.0 browser extension for reverse-image search, with 30+ engines and search modes including Select image and Capture. Its value is UX/adapter-pattern reference; it is not a backend recognition provider and its GPL source must not be copied into FlipRadar.
- SerpApi adapter implementation: **PRODUCTS API BUILT / LIVE SMOKE ACTIVE** — `serpapi-google-lens-products-title-consensus-v1` is implemented behind `RecognitionPort`, using SerpApi Google Lens Products API semantics (`type=products`), in-memory short-TTL staging, bounded `visual_matches` title normalization, no provider URLs/raw JSON in `RecognitionResult`, and no forced provider no-cache. Provider refetch within the same scan is allowed until TTL expiry because Google/SerpApi can fetch the staged image more than once. Agent SerpApi/app/security regression: **43 PASS**. `.env` contains a readable `SERPAPI_API_KEY`; live smoke now uses an HTTPS ngrok staging base URL.
- SerpApi live debug result: **PIPELINE OK / LOW CONFIDENCE VALUATION ENABLED** — Manual Scan produced saved local debug frame + NDJSON under ignored `debug-captures/serpapi/`. The staged frame was fetched successfully, SerpApi returned HTTP 200 with `search_metadata.status=Success`, `visual_matches_count=59`, and no provider error. The adapter produced candidates but top consensus was only 0.20–0.30. As of 2026-07-03, the graph no longer blocks comp lookup solely because confidence is below 0.60; it continues valuation with an explicit high-risk warning. Debug logging records bounded normalized titles and candidate summaries while redacting API keys and full temporary staging URLs.

## Remaining blockers

1. No approved 30-positive/10-negative recognition golden set exists.
2. PicImageSearch 3.12.11 currently produces no usable parsed titles on both live attempts, including the bounded related-search fallback; this provider path is FAIL until upstream or a separately reviewed parser changes.
3. The separate classic Google Image engine also produced 0 parsed candidates. Trying another PicImageSearch engine would disclose the frame to another provider and requires a new provider/privacy decision.
4. Custom Search JSON API cannot consume frame bytes and is closed to new customers; it is only usable after another provider has already produced a text query, so it is not a recognition-layer solution.
5. SerpApi/Scrapeless-style Lens providers require a public or provider-fetchable image URL; `127.0.0.1` cannot be fetched by SerpApi, so a public HTTPS tunnel/base URL is required for live smoke and must be refreshed when the tunnel URL changes.
6. `dessant/search-by-image` does not solve structured result extraction; any engine idea borrowed from it still needs a fresh bounded `RecognitionPort` adapter and independent tests.
7. Google Lens HTML/provider behavior can change without notice; upstream breakage must degrade safely.

## Gate

Tasks 46 and 47 remain technically closed, but their selected provider failed the Task 48 live spike. Task 51 closes the Custom Search investigation as not suitable for frame recognition. Task 53 identifies managed Lens SERP providers as viable only if a short-lived frame staging URL is accepted. Task 55 records that staging is a no-local-disk ephemeral cache option and `dessant/search-by-image` is reference-only. Task 56 changes product behavior: low-confidence candidates can proceed to valuation with warning instead of hard abstention. Task 48 and G3 remain FAIL until live frame quality/latency/golden evidence are completed.
