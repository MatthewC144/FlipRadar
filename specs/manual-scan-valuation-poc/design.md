# Manual Scan Valuation PoC — Design

> 狀態：**Confirmed / APPROVED — 使用者於 2026-06-29 確認；architect 與 security 已簽核**  
> Feature：`manual-scan-valuation-poc`  
> Requirements：[requirements.md](./requirements.md)（使用者已於 2026-06-28 確認）  
> 本文件只做規劃，不代表已建立任何產品程式碼、依賴或外部帳號。

## Revision / Findings resolution

| Revision | Finding | Resolution |
|---|---|---|
| 2026-06-28-r2 | Provider leakage | `CompProviderPort` 改為 `CompQuery → CompResult<PriceEvidence>`；eBay endpoint 只存在 adapter 內；base contract 預留 sold evidence |
| 2026-06-28-r2 | Basis raw pooling | asking／current bid 分層；只有 asking ≥3 才形成 primary valuation，current bid 只作 supplemental |
| 2026-06-28-r2 | MV3 capture context incomplete | 補 service worker、offscreen document、user gesture、ROI 座標轉換與 stale/fullscreen/video-switch fail-closed |
| 2026-06-28-r2 | Contract underspecified | 補完整 discriminated JSON Schema model、null/unavailable invariants、generated artifacts 與 drift test |
| 2026-06-28-r2 | Deadline ambiguous | 分開 client click→UI 與 server receive→response deadline，定義 attempt timeout、reserve 與 B10 restart boundary |
| 2026-06-28-r2 | Dataset leakage | 改按 session/source video/item lineage group split，加入 perceptual dedupe、negative set 與 catalog version |
| 2026-06-28-r2 | Disposal vague | 補 request disposal 與受控 golden-ingest 狀態流程 |
| 2026-06-28-r2 | Local runtime / preconditions | 明定 Extension 不啟動 Python、readiness UX；license 與 CPU latency 設 Build precondition/owner |

### 2026-06-28-r3 — Architect findings

| ID | Resolution |
|---|---|
| A1 | `PriceEvidence.provenance` 成為 provider-neutral envelope，保留 provider/operation/endpoint/marketplace/environment/retrieved time；graph 不依 provider branch |
| A2 | 定義 `BasisInterval`、`EffectiveParameters`、`IdentityMatch`、`Provenance`；internal errors 以固定 priority 選唯一 public error |
| A3 | client watchdog 以 click 為唯一權威 deadline；固定 cutoff abort/忽略 late response並先 render degraded；client elapsed 只是 server 的不可信縮短 hint |
| A4 | Dataset split 改為 lineage/session/video 關係的 connected-component union；active `observed_at` 明定為 snapshot time；移除所有 frame hash telemetry |

### 2026-06-28-r3 — Security findings

| ID | Resolution |
|---|---|
| H1 | Canonical loopback、stable extension ID、pair/token protocol、sender/user-gesture/idempotency/limits/restart rules與 threat tests完整化 |
| H2 | Model/weights 選定模板、immutable artifact/digest/license gate、禁止危險序列化/runtime download、least-privilege model process |
| M1 | Multipart streaming cap、單幀影像驗證、metadata strip/re-encode、資源上限與 parser isolation tests |
| M2 | 唯一 video、iframe/PiP/transform/occlusion fail-closed、capture indicator、offscreen pre-crop/no Blob、tabCapture spike gate |
| M3 | eBay environment/host/TLS/scope/token lifecycle/401/rotation規則 |
| M4 | Shadow DOM + `textContent`、字串/URL/message schema 與 XSS/integrity behavior |
| M5 | Golden license/consent/redistribution/visibility/retention/delete/backups/signing/verification完整化 |
| M6 | Proxy labels/assumptions不可變、禁詞 tests、degraded 清 stale |
| L1/L2 | Permission/network gate與禁止交易/crawler dependency/tool/endpoint的 static gate |

### 2026-06-29-r4 — Architect/Security follow-up

| ID | Resolution |
|---|---|
| A-M1 | 1.3 與 architecture 統一為單一 Agent service/deployment，可含 parent 管理的 internal isolated recognition worker；非 microservice |
| A-M2 | Latency table 合併 response/cleanup 項並重新驗算為 10,000 ms |
| A-L1 | 9.3 直接引用 5.4 connected-component union 規則 |
| A-L2 | 新增 `SERVER_DEADLINE_EXCEEDED` stable public error及 deterministic selection |
| M7 | Capture/integrity status 移至 Chrome-owned surface；page panel integrity失敗即清結果 |
| M8 | ASGI outer guard 在 body parse 前完成 request/auth/header checks；multipart cardinality/unique-name/header限制及 zero-work unauthorized tests |
| L3 | 明定 no cookie/HTTP auth/credentialed CORS、精確 OPTIONS 與 `no-store` |
| L4 | Child process clean env、core dump off、safe cwd/temp、validated data-only IPC 與 crash degradation |

## 1. Overview

### 1.1 目標

在 Chrome 的 Whatnot 直播頁面，由使用者點擊 `Scan`，取得當下 carded Hot Wheels 直播幀，交給本機 Python Agent service：

1. 以內嵌 CV adapter 產生 Top-3 candidates 與 identification confidence；
2. 透過 provider-neutral comp port 取得 `PriceEvidence`；PoC adapter 內部使用官方 eBay Browse API `POST /item_summary/search_by_image`；
3. 將 active listing asking price／auction current bid 明確標成「非 sold history」的參考代理值；
4. 以版本化 deterministic policy 產生代理區間、預估淨利、最高出價與 overall confidence；
5. 在 10 秒內顯示完整或誠實降級結果。

系統不讀 pre-bid 商品清單、不執行持續掃描、不具交易工具、不使用 crawler，也不把 active listings 說成成交資料。（R1–R5、R22–R26、R36）

### 1.2 設計原則

- **User gesture first**：只有使用者點擊 Scan 才擷取一幀。（R1–R4）
- **Ports over providers**：graph 只依賴 `RecognitionPort` 與 `CompProviderPort<CompQuery, CompResult<PriceEvidence>>`；eBay endpoint、OAuth 與 provider schema 全留在 adapter。（R7、R12）
- **Deterministic core**：PoC 不需要 LLM；LangGraph 負責狀態、條件路由與觀測，估值是可重現算術。（R6、R17–R21）
- **Fail closed**：辨識或參考資料不足即 abstain／unavailable，不補虛構數值。（R9–R16、R24–R25）
- **Proxy honesty**：每層 contract、UI 與 telemetry 都保留 `active_asking`／`current_bid` 與 `not_sold_history=true`。（R14、R18、R22–R23）
- **Data minimization**：原始 frame 只在記憶體中存在到 request 結束；golden data 走獨立授權流程。（R29–R34）

### 1.3 PoC 部署形態

- Chrome Extension：unpacked Manifest V3 extension。
- Agent：只綁定 `127.0.0.1` 的**單一 Python Agent service／單一 deployment**。Agent parent 擁有 FastAPI、LangGraph、eBay/OAuth、comp與valuation；recognition 仍是同一 service內的 interface/adapter，但可由 parent 啟動 internal isolated worker child process，隔離 image parser/model runtime。Worker 無 secrets、無 network、不可對外尋址或獨立部署／擴縮，因此不是 microservice。
- 無 Spring Boot、MCP、Redis、DB、容器編排或遠端 production deployment。

## 2. Runtime / Framework / Tooling 建議

以下是 2026-06-28 的具體建議。Build 時以 lockfile 固定 patch version；升版須重跑 R1–R38。

| 邊界 | 建議 | 理由／限制 |
|---|---|---|
| Extension runtime | Node.js `24.x LTS`、pnpm `10.x`、TypeScript `6.0.3` | Node 24 已進 LTS；不用 TypeScript 7 RC |
| Extension platform | Chrome Manifest V3、vanilla TypeScript UI | PoC UI 小，避免引入 React runtime；MV3 禁止 remote code |
| Build / unit test | Vite `8.0.16`、Vitest `4.1.9` | 小型多入口 extension build 與快速 DOM tests |
| Browser E2E | `@playwright/test 1.61.1`，使用其 bundled Chromium 並另跑已記錄版本的本機 Chrome | 驗證 unpacked extension、Whatnot-like fixture page 與 UI |
| Agent runtime | CPython `3.12.x`、`uv 0.11.x` | 兼顧 LangGraph 與 CV/PyTorch wheel 相容性 |
| API / schema | FastAPI `0.138.1`、Pydantic `2.13.4`、Uvicorn `0.38.x` | multipart upload、OpenAPI、嚴格 schema |
| Graph | LangGraph `1.2.6` | 穩定 1.x line；不使用預建 agent abstraction |
| HTTP / test | HTTPX `0.28.1`、pytest `9.x`、pytest-asyncio `1.x`、respx `0.22.x` | eBay OAuth/Browse adapter 與 deterministic fake |
| CV proposal | OpenCV `4.x`、PyTorch `2.x`、open-clip-torch `3.3.0`、`ViT-B-32` class model | CPU-first exemplar retrieval；model weights 仍須 license/security review |
| Quality | Ruff `0.14.x`、mypy `1.x`、ESLint `9.x`、Prettier `3.x`、gitleaks `8.x` | 型別、格式、secret scan |

版本依據：Chrome 官方目前要求 Manifest V3；Node 官方列 v24 為 LTS；TypeScript 6.0 為 stable、7.0 尚為 RC；2026-06-28 查得 LangGraph `1.2.6`、FastAPI `0.138.1`、Pydantic `2.13.4`、Vite `8.0.16`、Vitest `4.1.9`、Playwright `1.61.1`。參考：[Chrome MV3](https://developer.chrome.com/docs/extensions/develop/migrate/what-is-mv3)、[Node releases](https://nodejs.org/en/about/previous-releases)、[TypeScript 6.0](https://devblogs.microsoft.com/typescript/announcing-typescript-6-0/)、[LangGraph](https://pypi.org/project/langgraph/)、[FastAPI](https://pypi.org/project/fastapi/)。

## 3. Architecture

```mermaid
flowchart LR
    U["User clicks Scan"] --> CS["Extension content script"]
    CS --> FC["FrameCapturePort"]
    FC --> API["FastAPI POST /api/v1/scans"]
    API --> G["LangGraph ScanState v1"]
    G --> N1["recognize_item"]
    N1 --> RP["RecognitionPort"]
    RP --> CV["Embedded recognition adapter<br/>(Agent parent)"]
    CV --> IPC["Versioned data-only IPC"]
    IPC --> RW["Internal isolated recognition worker<br/>no network / no secrets"]
    N1 -->|"confirmed"| N2["retrieve_comps"]
    N1 -->|"uncertain/error"| D["Degraded result"]
    N2 --> CP["CompProviderPort<br/>CompQuery → CompResult"]
    CP --> PE["CompResult<PriceEvidence>"]
    EA["PoC eBay adapter<br/>(endpoint is private)"] -.implements.-> CP
    EA --> EO["eBay OAuth client"]
    N2 -->|"references sufficient"| N3["calculate_valuation"]
    N2 -->|"insufficient/error"| D
    N3 --> VP["ValuationPolicy v1"]
    VP --> RES["ScanResult v1"]
    D --> RES
    RES --> UI["Injected decision panel"]
```

### 3.1 Extension 邊界

建議元件：

- `content-script`：只辨識目前播放的 `<video>` 與其 geometry、渲染 panel、接收 Scan click；不讀 pre-bid DOM。點擊時建立不可變 `CaptureLayoutSnapshot`：`tabId`、`video.currentSrc`、`currentTime`、element rect、`videoWidth/videoHeight`、CSS `object-fit/object-position`、`devicePixelRatio`、`visualViewport.scale/offset`、page zoom、fullscreen element 與 layout revision。
- `service worker`：接收明確 user gesture，建立 scan ID；direct canvas 不可用時，由它呼叫 `chrome.tabCapture.getMediaStreamId({targetTabId})`。Service worker 不可直接使用 DOM/MediaStream，也不可在沒有本次 click gesture 時重用舊 stream ID。
- `offscreen document`（或具同等 extension origin 的 extension page）：只在 fallback capture 期間存在，以單次 stream ID 呼叫 `getUserMedia`、取一個 video frame、裁切後立即 stop 所有 tracks 並關閉；它不渲染產品 UI、不持久化 frame。
- `frame-capture adapter`：
  1. 優先從當前 video frame 畫到記憶體 canvas；
  2. 若 canvas 因來源限制不可讀，在同一次 user gesture 下走 service worker → offscreen document 的 `tabCapture`；
  3. ROI 轉換先由 CSS viewport coordinates 扣除 `visualViewport.offset`，乘 `devicePixelRatio × pageZoom/visualViewport.scale` 映射到 captured-frame pixels；再依 video intrinsic aspect ratio、`object-fit` 與 `object-position` 去除 letterbox/pillarbox，只保留實際影像內容；
  4. crop 前重新讀取 layout snapshot。若 `currentSrc`、fullscreen state、video element identity、layout revision、DPR/zoom、rect 任一改變，或 `currentTime` 倒退／切換到另一影片，視為 stale layout 並 fail；
  5. ROI 越界、像素比例無法證明、video 被遮蔽或無法判定實際影像矩形時，回 `FRAME_CAPTURE_FAILED`；不得猜測 crop、不得上傳全頁 screenshot。
- `service worker transport`：把裁切後 frame、`mode=manual`、schema version、選填 `contemplated_bid` 送到固定 loopback Agent endpoint；不接觸 provider token。
- `decision panel`：顯示 candidates、proxy labels、policy assumptions、降級原因與 scan duration；它不是 capture/integrity trust anchor。Capture狀態與integrity failure另由 `chrome.action` badge + popup/side panel等 Chrome-owned surface顯示（8.2 M7）。

最小權限 proposal：Whatnot 精確 host permission、`activeTab`、`tabCapture`、`storage`（僅 session pairing token）及固定 loopback endpoint host permission。不得要求 tabs history、cookies、webRequest 或廣泛 `<all_urls>`。（R1–R5、R23–R30）

`chrome.tabCapture` 只允許使用者叫用 extension 後啟動，符合 Manual Scan 邊界；stream ID 單次使用且逾時丟棄。它仍是高敏感權限，需 security 審查是否能在實測證明 canvas path 穩定後移除。

Extension **不能自行啟動、下載或安裝 Python service**，也不使用 Native Messaging。面板有四態 readiness UX：`checking`、`agent_offline`（顯示使用者執行本機啟動命令的說明與 Retry）、`pairing_required`、`ready`；只有 `ready` 可啟用 Scan。這個 UX 不把 service process startup 算成一次 scan 的互動步驟。

### 3.2 Agent API 邊界

- 單一入口：`POST /api/v1/scans`
- Content-Type：`multipart/form-data`
  - `metadata`：`ScanRequestV1` JSON
  - `frame`：JPEG/WebP；解碼後最大 1920×1080，encoded 最大 5 MiB
- 成功或領域降級均回 `ScanResultV1`；無效 schema／過大 frame 使用 HTTP 4xx。
- Service canonical origin 固定 `http://127.0.0.1:8765`，Host與pinned extension Origin/pairing細節依 8.2 H1；`localhost`、IPv6與proxy headers一律拒絕。
- 以 per-launch pairing/session protocol 防止一般網頁濫用 loopback API；CORS只提供瀏覽器隔離，不作 authentication。

### 3.3 LangGraph topology

固定三個核心 nodes，不合併：

1. `recognize_item`
   - 驗證 frame；
   - 呼叫 `RecognitionPort`；
   - 排序 Top-3；
   - 若無可用候選或 unsupported，路由到 degraded end；
   - 若 Top-1 `<0.60` 但仍有候選，保留候選並加上低信心高風險 warning，繼續查 comp／valuation。
2. `retrieve_comps`
   - 建立 provider-neutral `CompQuery` 並呼叫 `CompProviderPort.retrieve(query, deadline)`；
   - port 回 `CompResult<PriceEvidence>`；PoC eBay adapter 內部才取得 Application token、呼叫 Browse API、正規化 active listings；
   - 套用 evidence-kind-specific eligibility policy；
   - `active_listing_proxy/active_asking` 少於 3 筆即路由到 degraded end；`current_bid` 不得補足此門檻。
3. `calculate_valuation`
   - 呼叫 provider-neutral `ValuationPolicyRegistry.evaluate(evidence)`；registry 依 `evidence_kind` dispatch，PoC 註冊 `ActiveListingProxyPolicy v1`，graph 本身不對 provider/evidence 寫 branch；
   - 各 price basis 分層計算，禁止 raw pooling；
   - 計算淨利、max bid、overall confidence；
   - 組成完整結果。

Graph 與 base contracts 不知道 eBay endpoint。未來加入 `sold_transaction` adapter 時，只新增 adapter 與 evidence-specific valuation policy；三個 node、`CompQuery`、`CompResult`、`PriceEvidence` base contract 均不改。Graph 不含交易、crawler、LLM node，也不持久化 checkpoint。（R6、R9–R22、R32–R35）

Parent/worker contract：IPC 只接受版本化 allowlisted schema、固定 message type、frame/candidate 大小與數量上限的 data-only payload；parent 在送出前與收到後都驗 schema/size/version。禁止任意 Python object、pickle、file descriptor、path、command或 secret。Parent 設 hard timeout、CPU/memory limit與 kill/reap path；worker hang/crash/schema violation 映射為 `RECOGNITION_TIMEOUT`／`RECOGNITION_ERROR` degraded result，不終止 Agent parent。所有 eBay/OAuth/network呼叫只在 parent。

### 3.4 Recognition adapter proposal

PoC 使用「授權 reference catalog + image embedding nearest-neighbor」：

- OpenCV 做方向修正、縮放與 card package ROI；
- OpenCLIP `ViT-B-32` 在 CPU 產生 embedding；
- 對獨立 reference catalog 的 embeddings 做 cosine similarity；
- 用固定 temperature／calibration config 映射成 `[0,1]` PoC identification confidence；
- 回傳 Top-3 stable item IDs。

Golden evaluation frames 不得直接成為其自身 nearest-neighbor reference；catalog 與 eval split 必須在 manifest 分離，避免資料洩漏。若 Top-1 accuracy／Top-3 recall 不達 R38，回 Phase 1 檢討模型、索引或可行性，不得調低已確認門檻。（R7–R11、R31、R37–R38）

目前 live reverse-image PoC 的 confirmed threshold 為 `0.60`。此分數是 PoC calibration／consensus score，不可宣稱為真實機率；低於 `0.60` 仍允許查價，但 UI 必須顯示高風險提示。

### 3.5 eBay adapter

- OAuth client 從 server environment 讀 `client_id/client_secret`，以 client credentials grant 取得 Application access token；token 只在 Agent 記憶體快取到安全到期時間。
- 呼叫官方 `POST /item_summary/search_by_image`。
- `ItemSummary.currentBidPrice` 存為 `price_basis=current_bid`；其餘 `price` 存為 `active_asking`。
- `ReferenceEligibilityPolicy v1` 只接受：
  - active listing；
  - USD；
  - price > 0；
  - title/aspects 與 selected candidate 的品牌、model identity token 相符；
  - carded／相當品相可由 title/aspects 支持；
  - item ID 不重複。
- 原始 eBay response 只在 request 記憶體中使用；跨 node 僅傳 normalized contract。
- UI 與 schema 一律帶 `not_sold_history=true`。

官方文件確認 eBay OAuth credential 分 Sandbox／Production，client credentials flow 產生 Application access token；`ItemSummary` 用於 `search_by_image`。參考：[OAuth credentials](https://developer.ebay.com/api-docs/static/oauth-credentials.html)、[token types](https://developer.ebay.com/api-docs/static/oauth-token-types.html)、[ItemSummary](https://developer.ebay.com/api-docs/buy/browse/types/gct%3AItemSummary)。（R12–R16、R22–R23、R27）

### 3.6 Latency budget

有兩個不可混用的 monotonic deadline：

1. **Client E2E deadline**：`t_click`（Scan click handler 第一行）到 `t_ui_final`（complete/degraded DOM commit 後下一個 animation frame）必須 `<10,000 ms`。
2. **Server deadline**：request 被 FastAPI 接收時的 `s_receive` 到 response body 完成時的 `s_response`。Extension 送出 `client_elapsed_ms`；server 設 `server_budget_ms = min(8,700, 9,700 - client_elapsed_ms)`，再以自己的 monotonic clock 設絕對 `server_deadline=s_receive+server_budget_ms`。跨機器不比較 wall clock。

因此 capture + encode + transport 預留 1,000 ms，UI commit 預留 300 ms；server 最多使用 8,700 ms。若 request 抵達時剩餘 budget ≤ response/cleanup reserve，立即回 deadline degraded result。

Client watchdog 才是 R36 的權威：在 `t_click+9,500 ms` 固定 cutoff 觸發 `AbortController.abort()`，清除舊 valuation UI，並最遲於 `t_click+9,800 ms` render `CLIENT_DEADLINE_EXCEEDED` degraded state，保留 200 ms render margin。其後任何 response 都以 `(scan_id, attempt_id)` 判定為 late 並忽略，絕不可覆寫 degraded UI。`client_elapsed_ms` 可被 client 操作，只允許 server **縮短**本地 cap，不得延長 8,700 ms、影響授權或作 telemetry 真值。

| 階段 | Hard budget |
|---|---:|
| Extension capture + encode + transport | 1,000 ms |
| Model load + recognition | 3,000 ms |
| OAuth token | 700 ms |
| eBay Browse call + normalize | 3,500 ms |
| Validation + valuation + serialization + server response/cleanup | 1,500 ms |
| Client UI reserve | 300 ms |
| **Total** | **10,000 ms（實際必須 `<10,000`）** |

驗算：`1,000 + 3,000 + 700 + 3,500 + 1,500 + 300 = 10,000 ms`。其中 server工作與reserve合計 `8,700 ms`，沒有第二筆重複 reserve。

每次 attempt 開始前：

```text
remaining = server_deadline - monotonic_now
attempt_timeout = min(adapter_cap, remaining - response_cleanup_reserve)
```

`attempt_timeout<=0` 時不得啟動 attempt。Retry 也重新套用同式；eBay adapter cap 3.5 秒，只在 connect failure 且算式仍容許時 retry 一次，429 不 retry。

B10 的「每 sample 重啟 Agent」定義 cold state，不改 stopwatch 起點：runner 終止舊 process、啟動新 process，等待只證明 HTTP process alive 的 shallow readiness；不得 pre-load model、pre-mint OAuth token 或 precompute result。之後才觸發 `t_click`，所以 Python interpreter boot 在 click 前、lazy model load 與首次 OAuth token 在 click 後並納入 `<10s`。人工輸入 bid 時間不納入。（R11、R16、R35–R36）

## 4. Interfaces

以下 contract 的 **authored source of truth 是 `packages/contracts/schema/*.json` 的 JSON Schema 2020-12**。TypeScript types 與 Pydantic models 都是 generated artifacts，不接受手改；CI 重新生成後執行 zero-diff drift test，並以相同 positive/negative JSON fixtures 驗證兩端語意一致。

### 4.1 Scan API

```text
ScanRequestV1
  schema_version: "1"
  scan_id: UUID
  mode: "manual" | "auto"
  contemplated_bid?: Money
  frame_media_type: "image/jpeg" | "image/webp"
  captured_at: RFC3339

ScanResultV1
  schema_version: "1"
  scan_id: UUID
  oneOf:
    CompleteScanResult
      status: const "complete"
      completed_stage: const "valuation"
      recognition: RecognitionResult(status="confirmed")
      comp: CompResult(status="ok")
      valuation: ValuationResult
      unavailable: [] | ["net_profit"]
      error: forbidden
    DegradedScanResult
      status: const "degraded"
      completed_stage: "capture" | "recognition" | "reference_retrieval"
      recognition: RecognitionResult | null
      comp: CompResult | null
      valuation: null
      unavailable: non-empty enum[]  # proxy_range/net_profit/max_bid/overall_confidence
      error: DomainError
  timings: StageTiming[]  # executed stages exactly once; no overlapping duplicate names
```

`mode=auto` 通過 schema 但在 API boundary 回 `AUTO_MODE_UNSUPPORTED`，確保未來 contract 相容而不偷偷啟動能力。（R1–R4、R22、R32）

### 4.2 Ports

```text
RecognitionPort.recognize(frame, deadline) -> RecognitionResult
  RecognitionResult
    status: "confirmed" | "uncertain" | "unsupported" | "error"
    candidates: Candidate[0..3]
    selected_candidate: Candidate | null
    adapter_version, model_version, catalog_version
  Candidate
    item_id, display_name, variant?, condition="carded", confidence [0,1]

CompProviderPort.retrieve(query: CompQuery, deadline) -> CompResult
  CompQuery
    query_id, candidate_identity, condition, image: RequestScopedImageRef,
    accepted_evidence_kinds: EvidenceKind[]
  CompResult
    status: "ok" | "error"
    evidence: PriceEvidence[]
    provider_adapter_version
    error: DomainError | null

PriceEvidence
  evidence_kind: "active_listing_proxy" | "sold_transaction"
  source, provider_item_ref, amount: Money, observed_at, retrieved_at
  condition, identity_match, provenance
  active_listing?: { price_basis: "active_asking" | "current_bid", listing_status, buying_options[] }
  sold_transaction?: { sold_at, transaction_ref }

ValuationPolicy.evaluate(evidence, contemplated_bid?, policy_config)
  -> ValuationResult

Money
  amount: signed decimal-string matching ^-?(0|[1-9][0-9]*)(\.[0-9]{1,2})?$
  currency: const "USD"

ValuationResult
  policy_version, evidence_kind
  primary_basis: "active_asking" | "sold_transaction"
  primary_interval: { lower: Money, center: Money, upper: Money, sample_count >=3 }
  supplemental_intervals: BasisInterval[]
  estimated_net_profit: Money | null
  max_bid: Money
  overall_confidence: number [0,1]
  effective_parameters
  not_sold_history: boolean

BasisInterval
  basis: "active_asking" | "current_bid" | "sold_transaction"
  lower, center, upper: Money
  sample_count: integer >=1
  statistic_policy_version

EffectiveParameters
  policy_version
  seller_fee_rate, seller_fixed_fee, outbound_shipping, inbound_shipping
  purchase_tax_rate, buyer_fee_rate, target_profit_fixed, target_profit_rate
  proxy_haircut_rate, confidence_weights, overall_confidence_cap

IdentityMatch
  candidate_item_id
  required_tokens: bounded string[1..16]
  matched_tokens: bounded string[0..16]
  match_score: number [0,1]
  matcher_version

Provenance
  provider: bounded enum/string
  operation: bounded string
  endpoint: bounded path string
  marketplace: bounded enum
  environment: "sandbox" | "production"
  retrieved_at: RFC3339
  provider_schema_version

StageTiming
  stage, started_offset_ms >=0, duration_ms >=0, status
```

Schema invariants：

- `active_listing_proxy` 必須有 `active_listing` 且不得有 `sold_transaction`；`sold_transaction` 反之。
- Active listing 的 `observed_at` 是「本次 API snapshot 觀測時間」，不是 listing start、sale 或 transaction time；sold evidence 才可使用 `sold_at`。
- PoC evidence 的 provenance 必保留 `provider=ebay`、`operation=search_by_image`、`endpoint=/item_summary/search_by_image`、marketplace、environment、retrieved time；這些是 envelope data，不得造成 graph branch。
- PoC complete result 的 `evidence_kind=active_listing_proxy`、`primary_basis=active_asking`、`not_sold_history=true`。
- `current_bid` 只能出現在 `supplemental_intervals`，不得成為 primary 或與 asking 合併。
- `estimated_net_profit=null` 當且僅當 request 沒有 `contemplated_bid`，且 `unavailable` 必須含 `net_profit`；其他 complete monetary fields 不得為 null。
- degraded result 的 `valuation` 必為 null，不能同時帶數字估值與 unavailable。
- `CompResult.status=error` 必有 error 且 evidence 為空；`ok` 不得有 error（evidence 可為空，是否足量由 evidence-specific policy 判斷）。
- Evidence amount、interval 與 max bid 必須非負；只有 `estimated_net_profit` 可為負值 Money。
- 所有 error code 只引用 4.3 的單一 enum；HTTP mapping 與 domain result 不另造名稱。

Ports 以 protocol/interface 定義並透過 constructor injection 注入 graph runtime；tests 使用 fake adapters，禁止在 node 內 import provider singleton。`search_by_image` 不是 port method，也不出現在 `CompQuery`／base schema。（R7、R12、R17）

### 4.3 Error contract

`DomainError`：

```text
code: stable enum
message: safe user-facing summary
retryable: boolean
stage: enum
details?: allowlisted non-sensitive map
```

穩定 codes：`FRAME_CAPTURE_FAILED`、`UI_INTEGRITY_FAILURE`、`AUTO_MODE_UNSUPPORTED`、`CLIENT_DEADLINE_EXCEEDED`、`SERVER_DEADLINE_EXCEEDED`、`IDENTIFICATION_UNCERTAIN`、`UNSUPPORTED_OR_UNRECOGNIZED_ITEM`、`RECOGNITION_TIMEOUT`、`RECOGNITION_ERROR`、`EBAY_AUTH_FAILED`、`COMP_RATE_LIMITED`、`COMP_TIMEOUT`、`COMP_PROVIDER_ERROR`、`COMP_RESPONSE_INVALID`、`INSUFFICIENT_ACTIVE_LISTING_REFERENCES`。（R3–R4、R9–R16、R24–R25）

## 5. Data Models

### 5.1 `ScanStateV1`

```text
scan_id, mode, contemplated_bid
frame: request-scoped bytes (never serialized to telemetry/checkpoint)
candidates, selected_candidate
comp_query, price_evidence
valuation
status, completed_stage, errors
client_elapsed_at_send_ms
server_started_monotonic, server_deadline_monotonic, stage_timings
recognition_adapter_version
recognition_model_version
catalog_version
comp_adapter_version
evidence_policy_version
valuation_policy_version
schema_version
```

`ScanStateV1` 不含 eBay endpoint、OAuth type 或 `ItemSummary`。Provider-specific metadata 只能存在 adapter local variables；state 只保存 `PriceEvidence` base contract。

State 可累積 `InternalError[]`（stage、code、occurred_at_offset、retryable、safe_context），但公開 response 只能有一個 `DomainError`。Deterministic selector 依 priority `security/input validation > client deadline > server deadline > recognition > provider auth/rate-limit > provider timeout/error > insufficient evidence > internal`，同 priority 取最早 occurred；server monotonic deadline 到期固定選 `SERVER_DEADLINE_EXCEEDED`，client watchdog本地固定選 `CLIENT_DEADLINE_EXCEEDED`。其餘只進不含敏感內容的 telemetry，不因 exception ordering 改變 public result。

### 5.2 `PriceEvidence` hierarchy

```text
PriceEvidence (base)
  evidence_kind, source, provider_item_ref
  amount: Money
  observed_at, retrieved_at
  condition, identity_match, provenance

ActiveListingProxyEvidence
  evidence_kind = "active_listing_proxy"
  active_listing.price_basis
  active_listing.listing_status
  active_listing.buying_options

SoldTransactionEvidence (future contract only)
  evidence_kind = "sold_transaction"
  sold_transaction.sold_at
  sold_transaction.transaction_ref
```

PoC eBay adapter 把 endpoint 與 provider payload 映射到 `ActiveListingProxyEvidence` 後即丟棄原 schema。未來 sold provider 產生 `SoldTransactionEvidence`，由 `SoldTransactionValuationPolicy` 處理；不修改 graph、port 或 base evidence schema。金額不使用 binary float。（R14、R18–R23）

### 5.3 `ValuationPolicyConfigV1`

```text
policy_version
seller_fee_rate
seller_fixed_fee
outbound_shipping
inbound_shipping
purchase_tax_rate
buyer_fee_rate
target_profit_fixed
target_profit_rate
proxy_haircut_rate
confidence_weights
overall_confidence_cap
```

Policy config 是 repo 內不含秘密的版本化檔案；啟動時嚴格驗證，結果完整回顯 effective parameters。它不是 eBay 官方費率表。（R17–R22、R28）

### 5.4 Golden manifest

每筆包含 R31 指定欄位，並額外記錄：

- `quality_bucket`: clear／glare／tilted；
- `capture_session_id`、`source_video_id`、`physical_item_lineage_id`；
- `dataset_split`: catalog_reference／evaluation_positive／evaluation_negative；
- `catalog_version` 與 `dataset_version`；
- `perceptual_hash` 與 dedupe algorithm/version；
- `pii_review_status` 與 redaction method；
- positive 的 expected Top-1 item ID；negative 的 `negative_kind=unknown|out_of_scope`；
- rights reviewer 與 reviewed_at。

Split 使用 graph connected-component union：兩個 asset 只要共享 `physical_item_lineage_id`，**或**共享 `source_video_id`，**或**共享 `capture_session_id`，就 union；關係具傳遞性，整個 connected component 必須落在同一 split，不得逐欄 tuple 比較後拆開。除了 exact checksum，還要以固定 perceptual-hash threshold 排除近重複，命中者由 dataset reviewer 決定只保留一側。至少 30 positive frames、10 items、每 item ≥3 frames，三種 quality bucket 都非空；另有至少 10 張不計入 B9 positive 數量的 unknown/out-of-scope negatives。每次 catalog 變更都產生新 `catalog_version` 並重跑全部 R38 指標。（R30–R31、R37–R38）

### 5.5 Frame disposal 與 controlled golden ingest

一般 scan：

1. Extension canvas/offscreen bitmap、Blob、Object URL 與 tab stream 都是 request-scoped；
2. upload 完成或失敗後 `finally` 清 canvas、revoke URL、stop tracks、關 offscreen document；
3. Agent 僅在 memory 接收 bytes，不建立 temp file；graph 結束／deadline／exception 時 release buffer，request state 不進 checkpoint；
4. telemetry 只留 allowlisted dimensions/counts/timings，不留 pixels，也不留 full/partial/derived frame hash；
5. disposal failure 產生安全 telemetry，但不得把 frame 留作 debug artifact。

Golden seed **不能由產品 scan 自動保存**。受控 ingest 是獨立人工流程：

```text
external controlled staging
→ rights/consent review
→ crop/redact PII
→ malware/image decode validation
→ lineage + split + perceptual dedupe check
→ human label review
→ manifest/checksum signing
→ approved fixture or access-controlled pointer
→ delete/reject staging copy per recorded retention rule
```

每個 transition 記 reviewer、timestamp、decision；rights、PII、lineage 或 label 任一未通過即 rejected，不得進 repo。Repo 只收 approved/redacted fixture 或受控 pointer + manifest。（R29–R31）

## 6. Valuation Policy v1 — Design-confirmation items

下列是保守 PoC 預設，**不是 eBay、Whatnot 或任何平台的官方費率**。使用者確認 design 時需逐項接受或替換；無論取值為何，R19–R22 的版本化、可配置、回顯與 deterministic 要求不變。

### DC1 — 費用與成本預設（B4）

```text
seller_fee_rate       = 0.15
seller_fixed_fee      = USD 0.30
outbound_shipping     = USD 6.00
inbound_shipping      = USD 6.00
purchase_tax_rate     = 0.08
buyer_fee_rate        = 0.00
```

這是一組壓低 max bid 的保守模擬參數，不宣稱反映真實帳戶、品類或州稅率。

### DC2 — 目標利潤（B5）

```text
target_profit = max(USD 10.00, 0.20 × risk_adjusted_resale_proxy)
```

### DC3 — Active-listing proxy haircut（B6）

```text
asking_primary_center = median(active_asking_after_IQR)
risk_adjusted_resale_proxy = asking_primary_center × (1 - 0.20)
```

`active_asking` 與 `current_bid` **不可 raw pooling**：

- `active_asking` 合格筆數 ≥3：asking P25/median/P75 是 primary interval，才允許完整估值；
- `current_bid` 若有資料，只獨立產生 supplemental interval 與 sample count，不參與 primary center、haircut、net profit 或 max bid；
- asking <3：回 `INSUFFICIENT_ACTIVE_LISTING_REFERENCES`，即使 current bid ≥3 也不得升格為完整估值。

理由：asking 可能高估、current bid 尚未結束且語意不同；20% haircut 只是一個可測的 PoC guardrail。

### DC4 — 算式

```text
sale_fees =
  risk_adjusted_resale_proxy × seller_fee_rate + seller_fixed_fee

net_sale_proceeds =
  risk_adjusted_resale_proxy - sale_fees - outbound_shipping

acquisition_cost(bid) =
  bid × (1 + purchase_tax_rate + buyer_fee_rate) + inbound_shipping

estimated_net_profit =
  net_sale_proceeds - acquisition_cost(contemplated_bid)

max_bid =
  max(
    0,
    (net_sale_proceeds - inbound_shipping - target_profit)
    / (1 + purchase_tax_rate + buyer_fee_rate)
  )
```

未輸入 `contemplated_bid` 時 `estimated_net_profit=unavailable`，但仍計算 max bid。（B3、R19–R20）

### DC5 — Overall confidence（B7）

```text
asking_count_score      = min(active_asking_count / 10, 1)
asking_dispersion_score = clamp(1 - asking_IQR / max(asking_median, 0.01), 0, 1)
match_score      = accepted_identity_tokens / required_identity_tokens
reference_score  = 0.40×asking_count_score + 0.40×asking_dispersion_score + 0.20×match_score
freshness_score  = 1 if response age <= 60 seconds else 0

raw_confidence =
  0.50×identification_confidence
  + 0.40×reference_score
  + 0.10×freshness_score

overall_confidence = min(raw_confidence, 0.75)
```

`0.75` cap 表達「只有 active-listing proxy、沒有 sold history」的結構性限制。

### DC6 — Basis-aware quantile 定義

- 先依 `evidence_kind` 分派 policy，再依 B2 eligibility 過濾。
- 在 `active_asking`、`current_bid` 各自分層內使用 Tukey 1.5×IQR fences；絕不跨 basis 計算 IQR／quantile。
- 單一 basis 只有 3 筆時不做 outlier removal，避免刪到低於最低筆數。
- 每層 quantile 使用線性插值、固定算法版本；輸出保留兩位小數但中間計算不先 round。
- PoC primary 永遠是 `active_asking`；future `sold_transaction` 由另一 policy 定義 primary semantics。

## 7. Error Handling

| 場景 | 行為 | Retry |
|---|---|---|
| 無 video／ROI 不可證明／stale layout／fullscreen 或 video switch／capture 失敗 | `FRAME_CAPTURE_FAILED`；stop stream、清 buffer、不送 Agent | 使用者重新 Scan |
| Page panel被移除/隱藏/覆蓋或geometry/message integrity失敗 | abort、清 page結果，Chrome-owned surface顯示 `UI_INTEGRITY_FAILURE` | 使用者恢復頁面後重新 Scan |
| `mode=auto` | `AUTO_MODE_UNSUPPORTED`；不執行 graph | 否 |
| Top-1 <0.60 且有候選 | 繼續查價與估值，但在結果中顯示低信心／高風險 warning；不得宣稱確定品項 | 使用者人工核對候選與價格 |
| 無可用候選 | `UNSUPPORTED_OR_UNRECOGNIZED_ITEM` | 換角度再 Scan |
| 非 carded Hot Wheels | `UNSUPPORTED_OR_UNRECOGNIZED_ITEM` | 否 |
| CV timeout／malformed | recognition error；不呼叫 eBay | 至多 adapter 內 1 次，受 deadline 限制 |
| OAuth credential 缺失／無效 | `EBAY_AUTH_FAILED` | 不對同一 request retry |
| eBay 429 | `COMP_RATE_LIMITED` | 否，尊重 retry metadata |
| eBay timeout | `COMP_TIMEOUT` | 只有 connect failure 且 budget 足夠時一次 |
| eBay 5xx／malformed | provider error／invalid | 至多一次且受 deadline 限制 |
| 合格 active asking <3 | `INSUFFICIENT_ACTIVE_LISTING_REFERENCES`；current bid 即使 ≥3 仍只可 supplemental、不得估值 | 使用者可換 frame 重試 |
| policy config invalid | service readiness fail；不接受 scan | 修正配置後重啟 |
| Server monotonic deadline到期 | 中止未完成 adapter/worker、kill/reap child，回 `SERVER_DEADLINE_EXCEEDED` degraded result | 否 |
| Client watchdog cutoff | abort request、清 stale UI、回本地 `CLIENT_DEADLINE_EXCEEDED`；忽略 late response | 否 |

所有 exception 在 API boundary 映射成 allowlisted error；response/log 不含 stack trace、token、frame bytes。（R3–R4、R9–R16、R24、R33–R36）

## 8. Security Notes

### 8.1 Threat boundaries

1. Whatnot page 是不可信 DOM；page script 不得取得 extension pairing nonce。
2. Frame 是不可信 binary input；須驗證 MIME、magic bytes、dimensions、decode timeout 與 decompression limits。
3. Loopback API 可能被惡意網站探測；必須 exact Origin allowlist + pairing nonce，不只依賴 CORS。
4. eBay response 是不可信外部 JSON；Pydantic strict validation、長度上限、未知欄位忽略／隔離。
5. CV model／weights 與 reference images 是 supply-chain/data-license 邊界。

### 8.2 Controls

#### H1 — Canonical loopback and pairing

- 唯一 service origin 是 `http://127.0.0.1:8765`；server bind/Host allowlist 都只接受 `127.0.0.1:8765`。拒絕 `localhost`、`[::1]`、其他 IP/port、絕對 URI authority 不符、`Forwarded`／`X-Forwarded-*`／`X-Original-*` proxy headers及 redirect。
- Extension ID 以 manifest 中非秘密 public key 固定；unpacked/test build 也使用同一 approved key，exact Origin 固定為 `chrome-extension://<pinned-extension-id>`。CORS 只回該 Origin且 `Vary: Origin`；**CORS 不是 authentication**。
- Pairing endpoint 固定 `POST /api/v1/pair`、`Content-Type: application/json`，並要求 `X-FlipRadar-Pairing: 1` custom header/preflight。Service 顯示 ≥128-bit high-entropy challenge；若 UI 同時顯示短碼，TTL 2 分鐘、最多 5 次失敗、指數 backoff、成功 single-use。
- Pair 成功只回一次 ≥128-bit per-launch session token。Server 只存 keyed HMAC digest於記憶體，以 constant-time compare；Extension service worker 存 `chrome.storage.session` 並設 `TRUSTED_CONTEXTS` access level，content script/page 不可讀。只有 service worker 加 `X-FlipRadar-Session`。
- Content-script message 必驗 `sender.id`、top-level tab ID、精確 Whatnot HTTPS URL allowlist、schema version、scan ID、attempt ID及由 extension Shadow DOM Scan button 產生的 `event.isTrusted` user-gesture nonce（2 秒 TTL、single-use）。拒絕 iframe/PiP/page-script 合成事件。
- Scan ID 在 per-launch memory registry 保證 idempotency；duplicate/replay 回 generic conflict，不重跑。每 extension session只允許 1 個 in-flight scan、最多 6 scans/min；request body有 streaming cap、1 秒 idle read timeout與 3.6 deadline。
- Agent restart 使 pairing challenge、token、scan registry 全失效；auth failure一律相同 status/body/timing envelope，不洩漏 challenge/token狀態。
- Threat tests：DNS rebinding、Host spoof、Origin missing/null/evil、proxy header、preflight bypass、pair brute force/replay/expiry、token timing/restart、content-script spoof、iframe sender、duplicate scan、parallel/rate/body-slowloris。

#### H2 — Model/catalog supply chain

具體 pretrained artifact **尚未核准，Build blocked**。選定時必須在 immutable manifest 填滿：publisher、canonical repository、model architecture、exact immutable revision/commit、exact `.safetensors` filename、artifact SHA-256、model-card URL、code license、weights license、training-data/use restrictions、review owner/date。不得只寫 `ViT-B-32`、floating tag或 latest。

- 禁止 runtime download、網路 model hub、floating revision、pickle/joblib、`torch.load` 或任何可執行反序列化。
- 只接受 digest-verified `safetensors`；catalog 只可 JSON／CSV／NPY data，schema/shape/dtype/size allowlist，NPY 必須 `allow_pickle=false`。
- Lockfile 含 hashes並產 SBOM；啟動前逐一驗 digest，失敗 fail readiness。
- Recognition worker 是同一 Agent deployment 內的 least-privilege child process：non-root、read-only model/catalog mount、無 network、無 eBay/env secrets、固定 CPU/memory/time limit。
- Canary tests：惡意 pickle副檔名、偽 safetensors、digest mismatch、NPY object array、oversized dimensions、path traversal、symlink、catalog formula/CSV injection、worker network attempt。

#### M1 — Image parser/resource controls

- 在 multipart buffering **之前**計數 streaming bytes：encoded frame ≤5 MiB、metadata ≤16 KiB、total body ≤5.25 MiB；有/無 Content-Length 或 chunked 都同樣執行。
- 只接受一個 single-frame JPEG/WebP。先查 magic/header dimensions/frame count，再 decode；拒 animated/multi-frame、polyglot/trailing payload、尺寸 >1920×1080、pixel count超限、EXIF/ICC/XMP oversized或不一致。
- Parser 在受限 worker執行：單 worker concurrency、CPU 2 秒、memory 256 MiB、無網路。Decode 後轉 RGB、重新 encode成內部標準 single-frame format並 strip全部 metadata，後續 CV只看 normalized pixels。
- Tests：decompression bomb、animated WebP、JPEG polyglot、truncated file、huge EXIF/ICC、zero/huge dimensions、slow stream、concurrency flood、parser crash isolation。

#### M2 — Capture boundary

- Eligible video 必須是 top-level document 中唯一一個 playing、readyState≥2、可見且主要畫面占比達門檻的 video；多個符合、iframe video、Picture-in-Picture、CSS 3D/non-axis transform、filter、clip-path或不透明 overlay/occlusion grid 檢查失敗即 `FRAME_CAPTURE_FAILED`。
- 只有 extension Shadow DOM button 的可信 click 可 capture；capture期間顯示不可偽造 indicator，完成/失敗即關閉。
- tabCapture full-tab pixels 只存在 offscreen document 的 MediaStream/ImageBitmap；**crop 前不得建立 Blob、Object URL、上傳或傳給 content script**。ROI crop後才 encode單幀。所有 paths `finally` stop tracks/clear bitmap/close offscreen。
- Build spike gate 必覆蓋 zoom/DPR/letterbox/fullscreen/video switch/occlusion；若 direct canvas 足以通過矩陣，移除 `tabCapture` permission與fallback，而非保留閒置高權限。

#### M3 — eBay OAuth/Browse

- Production pair：OAuth `https://api.ebay.com/identity/v1/oauth2/token` + Browse `https://api.ebay.com/buy/browse/v1/item_summary/search_by_image`；Sandbox pair同時改為 `https://api.sandbox.ebay.com/...`。禁止跨 environment混用。
- Exact scheme/host/path allowlist、TLS certificate verification、禁止 redirects/proxy env；scope只允許 Browse要求的最小 application scope（proposal：`https://api.ebay.com/oauth/api_scope`，Build spike需以官方文件驗證）。
- Client secret/token只在 server env/process memory。Token cache以 `expires_in-60s` skew失效，single-flight refresh；Browse 401只允許 invalidate + refresh + replay一次。Rotation runbook涵蓋 dual credential window、revoke、restart invalidation、audit與 failure rollback。
- Tests：wrong environment、host redirect、TLS failure、scope escalation、expiry boundary、concurrent refresh、401 replay once、secret/token log canary、rotation。

#### M4 — UI/message integrity

- Panel 使用 closed Shadow DOM；所有 provider/title/error文字只用 `textContent`，禁止 `innerHTML`/HTML template injection。字串逐欄長度上限與控制字元正規化。
- 不渲染外部 HTML或可點 provider URL；若未來加 link 必先獨立 allowlist design。Extension internal message全走 discriminated JSON Schema、unknown fields拒絕、sender驗證。
- Schema/integrity failure立即清空舊 candidates/valuation，顯示 generic degraded；tests含 HTML/SVG/script URL、Unicode bidi/control、oversized string、prototype pollution、forged message。

#### M5 — Golden data governance

- Manifest必含 source owner、license、consent basis、allowed use、redistribution權、repo visibility(public/private/controlled pointer)、retention期限、deletion trigger、backup purge SLA、redaction method/version、reviewer與不可逆 redaction確認。
- Redaction需由第二 reviewer確認不可逆；使用者指定的 data steward 是簽署 owner，`security` 核准 rights/privacy gate，`doc_curator` 只保存證據。Approved manifest由 data steward以簽章/attestation簽署；eval前驗 signature、checksum、rights state與retention未到期。
- Delete流程涵蓋 repo history可否存在、object store、local staging、CI artifact與backup tombstone；無 redistribution權的 frame只能用 controlled pointer，不進 repo。Telemetry禁止任何 frame hash。

#### M6 — Decision integrity

- Complete UI固定不可變 labels：`eBay active listing asking/current-bid proxy`、`not sold history`、scenario max bid、primary/supplemental sample counts、retrieved time、20% haircut、全部 effective assumptions、overall confidence及0.75 cap。
- 禁詞 tests禁止 `sold comp`、`sold price`、`成交價`、`歷史成交` 用於 proxy數值。Degraded/schema/late response一律先 clear stale valuation/candidates，不可保留上一次金額。

#### M7 — Chrome-owned capture/integrity surface

- Capture active/progress/failure 必須顯示在 Chrome-owned extension surface（`chrome.action` badge + popup或side panel）；使用 tabCapture時同時依賴 Chrome browser capture indicator。頁面內 panel不是可信 capture indicator。
- 每次 scan期間監測 injected panel host、Shadow DOM root、visibility/size/stacking、video geometry與message channel。若 page移除/hidden/covered panel、geometry改變或 integrity check失敗，立即 abort/clear page結果；Chrome-owned surface顯示 `UI_INTEGRITY_FAILURE`，且 late response不得恢復頁面結果。
- Tests：page刪除host、`display:none`/opacity/zero-size、overlay cover、z-index/transform改變、SPA replace、message disconnect；斷言 page清空且action badge/popup/side panel仍顯示 failure。

#### M8 — Pre-body ASGI outer guard

- 最外層 ASGI guard 必在任何 request body/multipart parsing前驗：canonical Host、禁止 proxy headers、exact Origin、method/path allowlist、必需 custom header、session token；失敗立即 generic reject並停止 receive body。
- `/api/v1/scans` multipart 僅允許 **2 parts**，name唯一且恰為 `metadata`、`frame`；拒 duplicate/unknown/missing part。Request/header count、單一 header name/value、multipart boundary與part header各有固定上限。
- 未授權或 outer-guard失敗的大 body測試必證明 multipart parser、image worker/CV、LangGraph、OAuth/eBay呼叫次數全為 0；slow body也不得繞過 body idle timeout。

#### L3 — Stateless browser auth/CORS/cache

- 不使用/接受 cookies、HTTP Basic/Digest/Bearer auth或 ambient browser credentials；session token只在 `X-FlipRadar-Session` custom header。
- 所有 response不設 `Access-Control-Allow-Credentials`（或明確 `false` 語意），並帶 `Cache-Control: no-store`、`Pragma: no-cache`。
- OPTIONS只對 exact approved Origin + exact approved path/method/headers回應；其他 preflight拒絕，且 OPTIONS不建立 pairing/session/scan state。

#### L4 — Worker process hygiene

- Parent以 clean environment啟動 child，只 allowlist locale與必要 runtime變數；明確移除 eBay/client/token/proxy/home/cloud credential等 env。Child關閉 core dump，使用不可寫安全 cwd、每次 request私有受限 temp dir並於 finally清除。
- IPC schema/size/version由 parent雙向驗證；child無network、無繼承listen socket/file descriptor、無 shell。Timeout/resource exceed/crash時 parent kill+reap、清 temp/IPC，回 `RECOGNITION_TIMEOUT`／`RECOGNITION_ERROR`，Agent readiness與其他 endpoint保持可用。
- Tests：env canary、core-dump setting、cwd/temp traversal、FD/network probe、malformed/oversized IPC、hang/OOM/crash/kill cleanup與parent存活。

#### L1/L2 — Capability gates

- Build/CI比對 MV3 permission與network destination allowlist；新增 permission/host即 FAIL並需 security review。
- Static dependency/import/route/tool registry scan禁止交易/crawler/scraping package、browser automation runtime、Whatnot transaction endpoint、bid/order tool與未核准外部 host；Extension與Agent都執行。（R26）

### 8.3 明確禁止

- 自動出價、下單、Whatnot transaction endpoint。
- eBay sold-price crawler／HTML scraping。
- 把 client secret 放入 MV3 manifest、source map 或 bundle。
- 保存未授權直播 frame 或聊天／username。
- 用 active listing proxy 文案暗示 sold history。

## 9. Testing Strategy

### 9.1 Test pyramid

| 層 | 內容 | Requirements |
|---|---|---|
| Extension unit | click dedupe、manual contract、auto rejection、SW→offscreen lifecycle、DPR/zoom/letterbox transforms、stale layout/fullscreen/video-switch failure、UI labels | R1–R5、R23–R25 |
| Contracts | authored JSON Schema → Pydantic/TS generation zero-diff、complete/degraded discriminators、Money/null/unavailable/evidence/error invariants | R8、R14、R22、R32 |
| Recognition unit/eval | fake port、Top-3 ordering、threshold、unsupported、timeout、golden metrics | R7–R11、R37–R38 |
| Comp port/eBay adapter unit | provider-neutral fake sold/active adapters；OAuth、private endpoint、asking/current-bid mapping、basis separation、429/timeout/5xx/malformed | R12–R16、R27、R35 |
| Graph unit | 三 node topology、conditional edges、node telemetry、deadline | R6、R11、R15–R17、R33–R35 |
| Valuation property/golden | determinism、per-basis IQR/quantile、asking-primary rule、no raw pooling、formulas、rounding、confidence cap | R17–R22 |
| Security | permissions allowlist、loopback CSRF/DNS rebinding、upload limits、secret scan、log canaries、frame disposal | R26–R30、R34 |
| E2E | unpacked Chrome → fixture live video → local Agent → fake/live eBay → UI | R1–R38 |

### 9.2 External provider separation

- Deterministic suite：fake OAuth + recorded/synthetic eBay JSON fixtures；每次 PR 可重跑。
- Live contract smoke：使用 server env credential 驗證 token、production endpoint access、quota 與 schema；不提交 response 中不必要資料。
- Cold latency gate：固定開發機／Chrome，30-frame golden seed；依 3.6 重啟 Agent、只等 shallow readiness、無 model/OAuth/result prewarm，再從 click 起算。使用 live eBay 時記錄 provider latency與 quota。所有 sample `<10s`，否則 R36 FAIL。

Live eBay 的網路波動可能讓「所有樣本 <10s」不穩定；不能用 mock latency 取代 G3 證據，但需同時保存 deterministic 與 live 報告以區分內部回歸和 provider 風險。

### 9.3 Golden seed hygiene

- 30 frames／10 items／每 item ≥3，三種品質 bucket。
- Split **直接套用 5.4 定義的 connected-component union**：共享 physical lineage、source video 或 capture session 任一關係即 union，整個 component 同 split；Evaluation fixtures及其近重複不作 reference exemplar。
- Perceptual dedupe 報告列 exact/near duplicate disposition；另跑至少 10 張 unknown/out-of-scope negatives。
- 報告固定 `catalog_version`；catalog 任一變更視為新的 eval run。
- 每筆產生逐樣本 candidate、score、latency、status 與 model version。
- Top-1 ≥70%、Top-3 ≥90%；低於 0.80 必須 abstain。
- AI/CV 產物仍須在 G3 寫入 `docs/evidence/ai-evals/` rubric；本 PoC 不建立完整 production harness。

## 10. Observability

Structured JSON event：

```text
timestamp, scan_id, event_name, node, status, duration_ms,
error_code, schema_version, adapter_version, model_version,
reference_policy_version, valuation_policy_version,
reference_count, price_basis_counts
```

不得記錄 frame、candidate raw image、eBay token、client credential、chat、username、完整 provider response。Extension 以 Performance API 記 Scan click、capture end、response received、UI final；Agent 以 monotonic clock 記 node durations。（R32–R36）

## 11. Requirements Traceability

| Requirements | Design location |
|---|---|
| R1–R5 | 3.1、4.1、7 |
| R6 | 3.3 |
| R7–R11 | 3.3–3.4、4.2、7 |
| R12–R16 | 3.5、4.2–4.3、7 |
| R17–R22 | 3.3、5.2–5.3、6 |
| R23–R25 | 3.1、4.1、7 |
| R26–R28 | 3.1–3.2、8 |
| R29–R31 | 3.1、5.4、8 |
| R32–R35 | 3.3、4.1、5.1、7、10 |
| R36 | 3.6、9.2、10 |
| R37–R38 | 3.4、5.4、9.3 |

## 12. ADR（Proposed）

### ADR-001 — Chrome MV3 + local Python service

- **Status**：Accepted — 2026-06-29
- **Context**：PoC 要快速驗證 frame→CV→reference→valuation，且 eBay secret 不可進 extension。
- **Decision**：MV3 extension + loopback FastAPI service；Extension 不能啟動/安裝 Python，不用 Native Messaging，只提供 readiness/pairing/啟動說明 UX；不新增 Spring Boot。
- **Consequences**：開發快、秘密留 server；使用者須先自行啟動 Agent，需處理 offline/readiness、pairing 與 loopback 安全。

### ADR-002 — LangGraph deterministic three-node graph

- **Status**：Accepted — 2026-06-29
- **Context**：從第一版保留可擴展編排，但 PoC 不需要 LLM。
- **Decision**：三個明確 nodes + conditional degraded exits；無 checkpoint。
- **Consequences**：可測、可觀測；LangGraph 對 PoC 稍有額外複雜度，但符合後續擴展方向。

### ADR-003 — Provider-neutral price evidence contract

- **Status**：Accepted — 2026-06-29（provider 已由 requirements 決定）
- **Context**：PoC 不做 crawler，長期 sold-price data 尚未可得。
- **Decision**：Graph 使用 `CompQuery → CompResult<PriceEvidence>`，以 `evidence_kind` 區分 `active_listing_proxy` 與 future `sold_transaction`。PoC eBay adapter 私下使用 `search_by_image`；future sold adapter 只新增 adapter + sold-specific valuation policy。
- **Consequences**：graph/base schema 不綁 provider；不同 evidence semantics 不可 raw pooling。PoC proxy 偏差風險高，須 asking-primary、haircut、confidence cap 與 UI disclaimer。

### ADR-004 — Embedded recognition behind port

- **Status**：Accepted — 2026-06-29
- **Context**：PoC 不拆微服務，但模型與索引高度不確定。
- **Decision**：OpenCLIP exemplar adapter 內嵌 Agent，graph 只看 RecognitionPort。
- **Consequences**：部署簡單且未來可替換；CPU latency、model/catalog license、calibration 與 catalog quality 是 Build 前置條件，不通過不得下載/提交 weights 或進入功能實作。

### ADR-005 — Versioned configurable valuation policy

- **Status**：Accepted — 2026-06-29
- **Context**：沒有獲確認的真實平台費率，仍需 deterministic PoC 輸出。
- **Decision**：所有費用／利潤／haircut／confidence 皆在 policy v1 配置並回顯。
- **Consequences**：不冒充真實費率、測試容易；結果只代表情境模擬，使用者須在 design 確認 DC1–DC6。

正式 ADR 檔與 `docs/decisions/` 取捨記錄應由 `doc_curator` 在 G1 捕捉。

## 13. Out of Scope

- Auto/background scan、polling、MutationObserver。
- Loose car、其他品牌、Action Figure。
- Whatnot pre-bid／current-bid DOM extraction。
- 自動出價、競標、下單、交易 API。
- eBay sold history、crawler、scraping、多 provider fallback。
- Spring Boot、MCP、Redis、DB、inventory、P&L、listing assist。
- Remote production deployment、完整 auth/tenant、GPU/serverless。
- Full production eval harness、LangSmith／production observability stack。
- Firefox、Safari、mobile。

若要加入 sold-price crawler，必須先完成 ToS／法務評估、使用者批准及獨立 ADR，並回寫 requirements/design。

## 14. Build preconditions and owners

以下不是可延後到 G3 的風險；任一未通過不得開始其相依 Build task：

| Precondition | Owner | Required evidence |
|---|---|---|
| OpenCLIP code、指定 weights、reference catalog 每一來源的 license/usage rights 可用於此 PoC | `security` 審查；`doc_curator` 保存決策；使用者核准 | model card/license、catalog provenance、審查結論；不通過則 architect 選替代 adapter |
| CPU cold recognition 能在 3,000 ms budget 內完成且全 E2E 有機會 `<10s` | `performance` 量測；`backend` 提供 benchmark entrypoint | 在 B10 指定機器、lazy model load、catalog version 固定下的逐樣本 p50/p95/max；超標回 design |
| eBay credential、target environment/marketplace、`search_by_image` access/quota 可用 | 使用者提供 credential；`backend` 驗證；`security` 查 secret handling | 不含秘密的 readiness report、quota/access 結果 |
| MV3 direct canvas／tabCapture ROI 在 Whatnot 實頁可證明座標正確 | `frontend` spike；`security` 審權限；`qa` 保存測試證據 | DPR/zoom/letterbox/fullscreen/video-switch matrix；不確定案例均 fail-closed |
| Loopback Origin + pairing nonce 能抵禦 local CSRF/DNS rebinding | `security` 審查；`backend` 實作驗證 | threat tests 與無 High/Critical finding |

## 15. Design confirmation items（已確認）

使用者已於 2026-06-29 確認：

1. **DC1–DC6 valuation policy v1 預設**，或提供替代參數；
2. **CV proposal**：OpenCLIP `ViT-B-32` + 授權 reference catalog；model weights／catalog license 審查未通過則不得 Build；
3. **Frame capture fallback**：接受 service worker + offscreen document 的 `tabCapture` 權限與 3.1 fail-closed geometry 規則，或要求 PoC 僅允許 direct video canvas；
4. **Loopback pairing**：接受 per-launch pairing nonce 與 `chrome.storage.session`；
5. **Runtime/tooling version lines**；
6. **B11 implementation precondition**：Build 前提供可用 eBay credential，驗證 target environment／marketplace、`search_by_image` production access 與 quota。

以上 DC1–DC6、CV proposal、frame capture fallback、loopback pairing、runtime/tooling與 B11 implementation precondition 均納入已確認 design；其中 §14 preconditions 仍是 Build 前硬閘門。

## 16. Architect／Security 已審查重點

### Architect

- content-script canvas + `tabCapture` fallback 是否能穩定取得「video ROI」且不超出 R2/R30；
- LangGraph degraded exit、deadline propagation 與三 port 邊界是否足夠清楚；
- OpenCLIP reference catalog 與 golden evaluation split 是否避免 leakage；
- 驗證 `active_asking` primary／`current_bid` supplemental 的分層規則已完全禁止 raw pooling；
- JSON Schema single source 與 TS/Pydantic generation 方向。

### Security

- `tabCapture` 權限與完整 tab frame 在 client memory 的暴露；
- loopback API 的 Origin + pairing nonce 是否足以抵禦 DNS rebinding／local CSRF；
- eBay client secret/token lifecycle、OAuth environment separation 與 logs；
- image parser／model file supply-chain、decompression bomb、malicious payload；
- OpenCLIP weights和 reference catalog 的 license／資料使用權；
- UI 文案是否充分避免把 active listing proxy 誤導成 sold price。

## 17. Sign-off

| Approver | Date | Verdict | Notes |
|---|---|---|---|
| User | 2026-06-29 | **CONFIRMED** | 確認 design r4 全部基線、DC1–DC6 與 §15 confirmation items |
| `architect` | 2026-06-29 | **APPROVE** | 架構、介面、deadline、資料 split 與單一 Agent deployment／internal worker 邊界通過 |
| `security` | 2026-06-29 | **APPROVE** | 0 Critical／High／Medium blockers；nonblocking implementation clarifications 必須逐項進入 `tasks.md` 並保留測試證據 |

Design 段閘門已通過；下一步只可依已確認 requirements/design 建立並確認 `tasks.md`。

## 18. 2026-06-30 Apify sold-data design amendment

### Overview

eBay Developer application遭拒後，MVP以Apify Community Actor作為experimental sold-data provider。既有eBay Browse adapter保留但不作目前live path；LangGraph三節點與`CompProviderPort`不變。

### Interface and flow

```text
confirmed Candidate.display_name
  → bounded keyword normalization
  → ApifySoldListingsAdapter
  → POST /v2/actors/caffein.dev~ebay-sold-listings/run-sync-get-dataset-items
  → validate/filter/normalize
  → PriceEvidence[sold_transaction]
```

Adapter使用canonical`/v2/actors/`路徑、Bearer header、8秒client budget與bounded `maxItems`。2026-07-04現行sold-listing查詢filters為`daysToScrape=10`、`count=20`、`minPrice=0`、不送`maxPrice`、`ebaySite=ebay.com`、`sortOrder=endedRecently`、`itemLocation=default`、`itemCondition=any`。原始frame不離開Agent；Actor只收到keyword與固定filters。

### Data model

`PriceEvidence`新增：

- `evidence_kind="sold_transaction"`
- `price_basis="sold_item_price"`
- optional `sold_at`

`Best Offer Accepted`不產生evidence。`soldPrice`只接受USD正值；M6以至少3筆有效sold evidence作primary basis。

### Error handling and security

- `APIFY_API_TOKEN`只從server environment讀取，URL不帶token。
- 401/403→`COMP_AUTH_FAILED`；408/transport timeout→`COMP_TIMEOUT`；429→`COMP_RATE_LIMITED`；其他error→`COMP_PROVIDER_ERROR`。
- Response最大1MB、dataset最多正規化設定的result count；不可信欄位逐項驗證。
- Provider為Community Actor，provenance固定標示`apify_community_actor`，不得宣稱eBay官方或法律合規背書。
- Repo不實作eBay crawler、CAPTCHA或反爬規避。

### Testing strategy

Mock suite覆蓋payload、Bearer auth、frame non-disclosure、sold mapping、Best Offer與non-USD排除、identity score、missing token、status mapping、timeout、malformed/oversize及invalid items。Live smoke只有在使用者提供token並接受實際Actor費用時執行。

### SoldTransactionValuationPolicy v1

- Eligibility：`sold_transaction/sold_item_price`、USD、具`sold_at`、`identity_match≥0.75`。
- Title exclusion：`bundle|case|custom|decal|display|loose|lot|protector|replacement` whole-word match。
- 至少3筆eligible evidence；4筆以上使用Tukey 1.5×IQR，filter後仍須至少3筆。
- Primary interval：filter後P25／median／P75，linear interpolation，輸出Money才round至兩位。
- DC1 seller fee、shipping、tax與buyer fee沿用；DC2 target profit沿用。
- Sold evidence不套active proxy haircut：`sold_haircut_rate=0.00`。
- DC4 profit/max-bid公式沿用，resale center直接使用sold median。
- Confidence沿用identification/reference/freshness權重，sold policy cap=`0.90`。
- `not_sold_history=false`；所有effective parameters、input/eligible/filtered counts及policy versions回顯。

### 2026-07-01 sold-comp relevance eval amendment

- Production token-overlap identity function與`sold-title-v1`排除函式各自只有一個共用實作；adapter、valuation與eval不得複製判定邏輯。
- 離線runner讀取strict JSONL人工標籤，使用production `identity_match≥0.75`與title policy輸出confusion matrix、precision、recall、F1及錯誤case IDs。
- Dataset schema禁止未知欄位；case ID需唯一。報告不輸出token、完整provider payload或frame。
- Synthetic hard-negative只驗證harness可抓到false positive，不作live accuracy證據。
- 真實quality gate需先凍結至少100筆、10品項的人工標註集；precision／recall門檻屬產品決策，未確認前只報告、不調production threshold。

### 2026-07-01 two-axis relevance amendment

Policy adjudication Notes證明單一`expected_relevant`混合了兩個不同問題：

1. `candidate_match`：listing title是否含目標商品identity；這是retrieval／identity品質。
2. `valuation_eligible`：該sold transaction是否可直接代表單一卡裝目標商品價格；lot、multipack、loose、wrong variant或不可拆分附加價值即使包含candidate，也可為false。

v2 JSONL使用`schema_version=sold-comp-relevance-v2`、stable case ID、candidate、listing title、`expected_candidate_match`與`expected_valuation_eligible`。Strict loader禁止未知欄位與重複ID，並強制valuation eligibility蘊含candidate match。v1 runner與資料保留為歷史證據，不就地改寫。

Evaluator以相同production函式形成兩個prediction：

- `predicted_candidate_match = identity_match >= configured threshold`
- `predicted_valuation_eligible = predicted_candidate_match AND NOT sold-title-policy-excluded`

報告分別輸出`candidate_match`與`valuation_eligible`的confusion matrix、precision、recall、F1、FP/FN case IDs；不得用candidate recall掩蓋valuation precision。人工工作簿不顯示model prediction、identity score或v1 label，兩軸皆由reviewer獨立填寫。

使用者後續確認可由既有final human labels初始化`candidate_match`；`valuation_eligible`需先滿足candidate match，再排除listing title中的`lot`、`2-pack/2-pk`、`pick your`與`choose your`，除非candidate name本身明示同一商品型態。此為人工ground-truth labeling policy，不等同production title-policy已通過quality gate。

離線what-if顯示把production filter對齊此規則可改善valuation品質；實作後在不改0.75 identity threshold下，valuation F1由0.7467提升至0.8000。`sold-title-v2`辨識lot、2-pack/2-pk、2-car pack與pick/choose your，並保留`sold-title-v1`供歷史eval重跑；valuation與v2 eval使用v2，v1 eval固定使用v1。Identity matcher不在本 amendment 以8品項資料硬調：Prince Skyline／Meyers Manx需要variant anchor，Impala／Sauber需要alias profile，應先讓recognition candidate提供結構化identity anchors，再另行驗證。

### 2026-07-01 structured identity profile amendment

Candidate contract新增optional `identity_anchors`與`identity_aliases`；每組最多12項、每項最多64字元。Matcher行為：

- 有profile：所有anchor phrase的tokens皆須存在，或任一alias phrase完整命中；成功分數1.0，失敗0.0，不fallback。
- 無profile：維持既有generic token-overlap分數與0.75 threshold。
- Apify normalization只使用candidate提供的profile，不從provider title反向學習或變更profile。
- v2 evaluator可由獨立strict profile manifest注入同一matcher；profile檔不進API response。

8品項development profile模擬為candidate P/R/F1 0.7849/0.9733/0.8690、valuation 0.8276/0.9730/0.8944。此資料同時參與profile設計，故只作development evidence，不是holdout或G3 PASS證據。Mercedes／Sauber／Meyers仍有ground-truth或variant ambiguity；補齊10品項並建立product-level holdout前不得宣稱泛化。

### 2026-07-01 unpacked Chrome fixture isolation

- Production build仍只匹配Whatnot並直連`127.0.0.1:8765`；permissions與network allowlist不變。
- `vite --mode e2e`輸出獨立`dist-e2e/`，manifest只匹配`127.0.0.1:8877`，名稱明示local-only fixture。
- E2E service worker把實際captured JPEG data URL送至fixture proxy；proxy確認capture message後才以checksum-pinned demo artifact呼叫Agent。
- Production bundle不包含fixture proxy URL或localhost fixture permission；兩個artifact不得混用。
- 真實Whatnot degraded run負責證明native trusted click、capture與direct loopback pairing；local E2E build負責證明完整fixture valuation UI。兩份證據合併仍不代表live CV通過。

### 2026-07-01 PicImageSearch live-recognition amendment

- 選用 exact-pinned `PicImageSearch==3.12.11` 的 Google Lens engine，包在既有 `RecognitionPort` 後；此為非官方 HTML parser／reverse-image integration，不是 Google 官方 API。
- adapter 只接受 in-memory JPEG／WebP bytes，使用 library 固定 Google Lens upload endpoint；不接受使用者提供的 URL／endpoint，不建立 public image URL，不寫 frame、HTML、thumbnail 或 provider result URL。
- 不建立或維護 catalog。候選名稱來自最多前 10 筆 bounded result titles，經控制字元移除、空白正規化與 160 字元上限。
- `title-consensus-v1` 對 normalized title token sets 作 deterministic clustering；cluster support 除以有效結果數為 FlipRadar confidence。它只表示搜尋結果一致性，不是 provider／模型 confidence。Top-1 `<0.60` 時仍可 valuation，但結果必須帶低信心高風險 warning。
- provider timeout 固定受 recognition budget 約束且不做 CAPTCHA bypass；timeout 映射 `RECOGNITION_TIMEOUT`，其他 transport／parser／shape failure 映射 `RECOGNITION_ERROR`，兩者均直接離開 graph 且不查 comp。
- dependency import 延後到 live adapter 建構，demo／離線測試不需 provider network。client 以 protocol 注入，單元測試不得呼叫外網。
- live adapter 初始不作為 default app adapter；先完成離線 contract tests，再以明確 live configuration 啟用。真實 frame spike 與 golden eval 完成前，G3 保持 FAIL。
- 已知風險：上游 Google HTML 可無預告變更，PicImageSearch issue tracker亦有 Lens breakage 報告。這是 provider volatility，不得以 retry storm、selector monkey patch 或 CAPTCHA bypass 掩蓋。

#### Google Image engine fallback

- Lens live spike失敗後，新增獨立`PicImageSearch.Google` adapter；endpoint為固定`https://www.google.com/searchbyimage/upload`，不與Lens adapter混淆版本或證據。
- 仍只傳in-memory frame bytes；自訂title-only engine停用PicImageSearch的thumbnail補抓與pagination，因此每次scan最多一次upload request。
- Google Image response的`raw[].title`進入既有`title-consensus-v1`；result URL、content、thumbnail及HTML全部丟棄。
- Environment值`picimagesearch-google`明確選擇此engine；`picimagesearch`保留為已知FAIL的Lens adapter，方便重現而非自動fallback。

#### Bing engine bounded spike

- Environment值`picimagesearch-bing`選擇`PicImageSearch.Bing`；不與Google engines自動fan-out。
- PicImageSearch所需的upload＋insights兩個requests共用同一in-memory client，並由`asyncio.wait_for`施加3秒整體deadline；只允許HTTPS `www.bing.com`。
- Normalizer只讀`best_guess`、`entities[].name`、`related_searches[].text`、`pages_including[].name`與`visual_search[].name`，最多10筆；BCID、URL、thumbnail、description與raw JSON不離開client boundary。
- 上述titles仍使用`title-consensus-v1`與0.60 confirmed threshold；低於門檻時帶warning繼續valuation，Bing best guess不被人工複製加權。

#### Custom Search API decision

- Google Custom Search JSON API／Programmable Search Engine不是frame-to-product-name provider。官方`cse.list`介面是`GET https://customsearch.googleapis.com/customsearch/v1`，接受文字`q`與`cx`等query parameters，且request body必須為空；`searchType=image`只表示「用文字query回傳圖片搜尋結果」，不是reverse-image upload。
- 這代表它無法直接接收Extension captured frame bytes，也無法替代PicImageSearch／Cloud Vision這一層。若已有另一個vision/OCR provider先產出商品名稱，它可作文字query輔助，但本PoC已有Apify sold-listings comp provider，額外價值有限。
- 官方文件亦標示Custom Search JSON API已對新客戶關閉，既有客戶需於2027-01-01前轉移；因此不新增`RecognitionPort` adapter、不申請key、不把frame送至Custom Search。

#### Google Cloud Vision Web Detection candidate path

- 下一個官方API候選是Google Cloud Vision `images:annotate`，使用`WEB_DETECTION`與`TEXT_DETECTION`直接處理bounded JPEG／WebP bytes；它不需要catalog，符合使用者「商品太繁雜、不建catalog」的約束。
- Adapter仍掛在`RecognitionPort`後，輸入只接受Manual Scan captured bytes；credentials只從server environment／ADC讀取，Extension不持有任何Google credential。
- Normalizer只讀bounded文字欄位：`webDetection.bestGuessLabels[].label`、`webDetection.webEntities[].description`、必要時OCR text snippets；page URLs、matching image URLs、full OCR payload與raw JSON不得離開provider client boundary。
- Candidate consensus沿用`title-consensus-v1`或後續版本化`vision-text-consensus-v1`，並保留0.60 confirmed threshold與低信心warning；recognition failure或空候選仍不查comp。
- Google Cloud Vision Product Search不採用，因其需要product set／reference catalog，與目前PoC約束相反。

#### Managed Google Lens SERP providers: SerpApi / Serper / Scrapeless

- SerpApi Google Lens Products API比Custom Search更貼近需求：它使用`engine=google_lens`且`type=products`，可回傳產品導向的`visual_matches`，欄位包含`title`、`source`、`price`、`rating`與`in_stock`等；但官方參數仍要求`url`為image URL，而非直接上傳captured frame bytes。
- SerpApi可作bounded spike，但需要新增server-side frame staging：Manual Scan bytes先放到短TTL、不可列目錄、scan完成即刪或自動過期的私有URL，再把該URL交給SerpApi。這會新增一個資料外洩面，因此不能直接複用目前bytes-only adapter。
- Serper Lens API使用`POST https://google.serper.dev/lens`、`X-API-KEY` header與JSON body。2026-07-04依使用者要求新增`serper-lens`顯式recognition provider，沿用同一短TTL staged image URL，body只送staged URL與bounded search parameters：`{"url": staged_url, "gl": "us", "hl": "en", "num": 10}`；adapter只讀bounded title-like fields，且不把`source`／`displayedLink`等平台或URL metadata納入候選名稱，不輸出link、image URL、raw JSON或provider metadata。`X_API_KEY`、`SERPER_API_KEY`或`SERPER_DEV_API_KEY`只允許server environment。
- Scrapeless Deep SerpApi／Google Lens方向也可列入同一類managed Lens SERP provider。其公開產品頁宣稱支援Google Lens API與structured JSON、內建proxy/CAPTCHA能力，但可檢索文件主要描述Deep SerpApi與API token；採用前需以其官方API reference或playground確認Google Lens參數、是否只接受URL、回傳schema與計費。
- 兩者都不是Google官方Vision API；它們本質上是代管SERP/Lens scraping服務。若選用，adapter必須只讀bounded product title-like fields，丟棄link、thumbnail、image URL、raw JSON與search archive metadata，並清楚標記provider provenance。Products API中的`price`只可作debug evidence候選，不可取代後續eBay sold comp valuation。
- 2026-07-04診斷模式：為量測SerpApi Lens完整耗時，SerpApi Lens client預設不設HTTP client-side timeout；可用`FLIPRADAR_SERPAPI_LENS_TIMEOUT_SECONDS=<positive>`恢復硬上限。Extension progressive polling在診斷模式下不以attempt count截斷，等待Agent terminal snapshot。Debug capture啟用時，除per-attempt NDJSON與frame外，另append `stage-timings.ndjson`摘要，用於計算staging publish、SerpApi elapsed與adapter total平均值。
- 在目前PoC下，優先排序建議為：先以Serper Lens與SerpApi Lens做單provider顯式切換比較；若想避免staging URL與SERP scraping供應商風險，選Google Cloud Vision Web/Text Detection。

#### Provider fallback chain evaluation hold

- Provider fallback chain目前只保留為評估項，不進近期PoC實作。系統不得在同一次Manual Scan中自動fan-out或依序把同一frame送往多個recognition providers。
- 原因：每增加一個provider都會增加frame disclosure面、provider retention不確定性、單次成本、延遲與debug複雜度；這與PRD的speed-first目標和目前privacy controls互相拉扯。
- 若未來要導入fallback chain，必須先新增獨立ADR／spec amendment，至少定義provider順序、最大fallback次數、單次scan總timeout、每provider成本、使用者是否可見／可選、provider資料保存條款、以及不同provider結果衝突時的裁決規則。
- 允許的近期行為是「顯式切換單一provider並做bounded spike」，例如`serpapi-google-lens`、`serper-lens`或未來`google-cloud-vision-web-text`；不允許默默同時呼叫SerpApi、Serper、Bing、Google Vision等多個provider。

#### Managed active-price provider candidates: SerpApi Shopping Light / Serper Shopping

- SerpApi Google Shopping Light API是文字query到Google Shopping結果的managed SERP API，endpoint為`https://serpapi.com/search?engine=google_shopping_light`，必填`q`，可用`gl=us`、`hl=en`等localization參數。文件顯示其回傳`shopping_results`／`inline_shopping_results`，欄位包含`title`、`price`、`extracted_price`、`source`、`product_link`與`product_id`等。PoC只能讀取title/source/price-like fields形成`active_listing_proxy` evidence；`product_link`、thumbnail、完整raw JSON與archive metadata不得進ScanResult或log。此路徑目前降為備用。
- Serper playground公開bundle顯示Google endpoint模式為`https://google.serper.dev/{type}`，`type=shopping`使用POST JSON body，header為`X-API-KEY`；使用者提供的Shopping實測格式為`POST https://google.serper.dev/shopping`，body只需`{"q": <normalized keyword>, "num": 40}`，回傳`shopping[]`且每筆可能包含`title`、`source`、`link`、`price`、`imageUrl`、`rating`、`ratingCount`、`productId`與`position`。因此`serper-google-shopping-active-v1`現在是主要active asking provider。Adapter只讀bounded title/source/price-like fields，丟棄link、image URL與raw provider payload；API key可由server-only `X_API_KEY`、`SERPER_API_KEY`或`SERPER_DEV_API_KEY`提供。
- 目前active provider主路徑改為`serper-google-shopping-active-v1`，原因是上一輪實機中SerpApi Shopping Light active path timeout且未產出Active Listings，而使用者已提供Serper Shopping playground實測回傳。SerpApi Shopping Light保留為顯式切換備用。兩者輸入都只使用recognition Top-1 normalized display name，輸出只進Active Listings lane。
- Agent live comp wiring在未啟用active provider時仍可只跑Apify sold provider；設定`FLIPRADAR_ACTIVE_PRICE_PROVIDER=serper-shopping`或`serpapi-google-shopping-light`時，active provider會成為初始fast pricing provider，輸出Active Listings lane。
- 2026-07-05更新：live async scan在active provider啟用時不再把Apify sold與active provider放在同一個blocking composite。初始graph只跑recognition + active provider，progress以`fast_priced`顯示Active Listings；Apify sold listings作為late refresh背景執行，完成後以sequence 4更新同一`scan_id`為`completed` sold valuation。不同evidence lanes合併後交給`SoldFirstValuationPolicy`。若late sold失敗但active valuation已存在，系統以active proxy完成並加warning，避免UI無限等待。
- 2026-07-05 sold provider spike：`FLIPRADAR_SOLD_PRICE_PROVIDER=apify-automation-lab-ebay-sold`將primary sold provider切到`automation-lab~ebay-sold-scraper`，input使用`searchQueries`、`maxListingsPerSearch=20`、`maxSearchPages=1`、`sort=newly_listed`、`listingType=all`、`minPrice=0`。Legacy `caffein.dev~ebay-sold-listings` adapter保留，可透過`FLIPRADAR_COMPARE_LEGACY_SOLD_PROVIDER=1`作shadow compare；shadow evidence只寫debug log，不參與valuation。Automation Lab output將`Apr 2, 2026`類human `soldDate`轉為UTC ISO，並以`$`/非EUR/GBP/CAD/AUD檢查約束USD。
- 2026-07-06 speed-first sold provider spike：實測同query `hot wheels FERRARI F40`、sold、20筆時，Automation Lab約23.9秒、`khadinakbar~ebay-all-in-one-scraper`約44.6秒且0筆、`trakk~ebay-seller-intelligence`約23.2秒且0筆、`memo23~ebay-search-scraper-ppe`約15.0秒且21 raw rows。因此新增`apify-memo23-ebay-search-scraper-ppe` provider作為目前速度優先候選。本 adapter input使用`searchQuery`、`marketplace=ebay.com`、`mode=sold`、`detailedItems=false`、`maxItems=20`、`minPrice=0`、`maxRequestRetries=5`與US residential proxy；normalization只接受USD sold rows，跳過summary/active rows，並記錄first 5 titles、raw/normalized/skipped counts與elapsed ms。
- 這不是provider fallback chain。一次scan只能選定一個active provider；若未來要在SerpApi與Serper間fallback，需先補ADR與明確成本／延遲／資料揭露規則。
- Active provider成功不代表sold market value。若sold evidence不足，active asking proxy可以產生Fast Estimate／Approximate Bid與risk warning；若sold evidence後續完成，Sold Listings仍覆蓋為primary valuation。
- SerpApi Shopping Light live smoke顯示強制`no_cache=true`會導致cold lookup超過8秒並timeout；移除no-cache後同一文字query約218ms回HTTP 200，adapter正式smoke約92ms正規化10筆active evidence。因此active asking proxy provider預設不強制provider cold/no-cache，以符合speed-first `<4s`目標；這是active proxy取捨，不適用於image staging cleanup或sold evidence語義。
- Agent health response now includes non-sensitive `active_price_provider`, allowing local smoke checks to confirm whether the restarted Agent actually loaded `serpapi-google-shopping-light-active-v1`, `serper-google-shopping-active-v1`, `none` or an injected test adapter. The field must never contain API keys, full provider URLs, staged URLs or raw provider payloads.

#### PRD v2 speed-first roadmap

- Product priority changes from "one complete answer" to "useful decision before auction ends". Target tiers are Initial Decision `<2s`, Fast Estimate `<4s`, Complete Valuation `<8s`.
- Current synchronous `POST /api/v1/scans → ScanResult` remains valid for the existing PoC, but the next architecture target is a scan session model:
  1. `POST /api/v1/scans` accepts the frame and returns a `scan_id` plus first available state when possible.
  2. First implementation uses polling via `GET /api/v1/scans/{scan_id}` rather than SSE, because loopback polling is simpler to secure, test and debug in the MV3/local-Agent PoC.
  3. `GET /api/v1/scans/{scan_id}` returns progressive states such as `captured`, `recognized`, `fast_priced`, `sold_priced`, `completed`, `degraded`.
  4. Extension renders partial results immediately and updates only the affected section; late responses remain guarded by `scan_id` plus monotonic `sequence`.
- Progressive contract baseline:
  - `ScanAccepted`: returned by future async POST path, containing `scan_id`, `execution_mode`, initial `state=captured`, `sequence`, `poll_url` and `poll_after_ms`.
  - `ScanProgressResult`: returned by polling, containing `state`, monotonic `sequence`, candidates, evidence, valuation, error, warnings, timings, recognition metadata and `updated_at`.
  - Clients must ignore any progress response whose `sequence` is lower than the latest rendered sequence for the same `scan_id`.
  - Degraded partial states may still contain useful candidates, warnings, evidence or section-specific unavailable reasons; UI must clear only the affected stale section rather than erasing newer sections.
- First implementation seam keeps `POST /api/v1/scans` synchronous for compatibility, then writes a process-local final snapshot that `GET /api/v1/scans/{scan_id}` returns as `ScanProgressResult`. This endpoint uses the same exact Host and session-token pairing as POST and stores no frame bytes. MV3 service-worker simple GET polling may omit the browser `Origin` header, so Origin remains mandatory for POST/async scan creation but is not required for GET progress polling. GET still fails closed without the session token. It is intentionally a final-snapshot polling seam; background execution and intermediate `recognized` / `fast_priced` updates remain a later task.
- Agent graph now has a `ProgressSink` seam. During the still-synchronous scan, node completions emit monotonic snapshots: `recognized` after recognition, `fast_priced` after comp retrieval, and `completed` / `degraded` after valuation or failure. The app stores the latest snapshot in the process-local progress store, so a concurrent poll can observe intermediate state once the server is later moved to background execution.
- Agent exposes an opt-in async path at `POST /api/v1/scans/async`. It validates the same pairing, metadata, frame type and size rules as synchronous scan, writes a `captured/0` snapshot, returns `ScanAccepted` with a poll URL, then runs the existing graph in a background task. The original `POST /api/v1/scans` remains synchronous for backward compatibility.
- Extension transport now has a matching polling seam: it can construct encoded progress URLs, pass the existing session token header, validate the basic `ScanProgressResult` shape and suppress lower `sequence` updates per `scan_id`. The visible manual scan UI uses progressive rendering when content provides async/polling transports: accepted state is shown immediately, nonterminal snapshots render pending Recognition/Sold/Active sections, and final `completed`/`degraded` snapshots reuse the stable decision panel. The synchronous `ScanResult` path remains as a fallback for tests or constrained environments that do not provide progressive transports.
- Service worker now exposes a matching `FLIPRADAR_SCAN_PROGRESS` runtime message. Content scripts do not read `chrome.storage.session` directly; they ask the service worker, which injects the paired session token and validates the progress response before returning it. This keeps the token boundary identical to manual scan transport.
- Extension also has an async manual scan seam: shared transport can call `/api/v1/scans/async`, the service worker exposes `FLIPRADAR_ASYNC_MANUAL_SCAN`, and content wires that helper plus `FLIPRADAR_SCAN_PROGRESS` into the visible Manual Scan panel. The panel preserves the existing click-generation guard and adds `scan_id + sequence` suppression so stale progress cannot overwrite newer UI state.
- UI should be split into three stable sections:
  - `Recognition`: candidate, candidate confidence, low-confidence warning.
  - `Sold Listings`: sold range, sold median, sample count, final max bid and final confidence when sold evidence is sufficient.
  - `Active Listings`: asking range, conservative asking proxy, approximate max bid and active-listing risk warning when sold evidence is unavailable or still pending.
- Sold listings and active listings are separate lanes. Sold listings are primary evidence for market value/final valuation. Active listings are fallback/proxy evidence only; active-only output must use language such as `Fast Estimate`, `Asking Proxy`, or `Approximate Bid`, never `Market Value` or `Sold Comp`.
- Implementation now uses `SoldFirstValuationPolicy`: sold evidence is evaluated first and remains primary whenever sufficient; only `INSUFFICIENT_SOLD_REFERENCES` can fall through to `ActiveListingProxyValuationPolicy`. The active policy only accepts `active_listing_proxy/active_asking`, requires at least three eligible USD references, ignores `current_bid` for the primary estimate, applies the 20% proxy haircut, returns `not_sold_history=true`, and adds an active-listing warning to the scan result.
- Decision fallback order:
  1. Sold listings sufficient: show sold valuation; if recognition confidence `<0.60`, include identity warning.
  2. Sold listings insufficient and active listings sufficient: show active asking proxy / approximate bid with medium-or-lower confidence and explicit active-listing warning.
  3. No sold or active evidence but recognition candidates exist: show recognition only; no formal max bid.
  4. Recognition failed or no candidates: show degraded state and actionable retry guidance.
- Session cache is a short-lived livestream helper, not a catalog. Allowed keys include perceptual image hash, recognition result and normalized keyword. Allowed values include recognition result, sold listings, active listings, fast estimate, final valuation and provider latency. Default TTL target is 5-30 minutes, with no repo persistence and no cross-session leakage.
- The first backend implementation is an in-process seam (`flipradar_agent.session_cache`) for later progressive/session API wiring. It stores only derived identity keys and normalized scan artifacts, splits sold and active evidence lanes, exposes hit/miss/set/expired counts, and intentionally does not retain frame bytes, staged URLs, raw provider payloads, API keys or cross-session state.
- Implementation order should be: update contracts/UI sections first, then add progressive scan session API, then session cache, then active listing provider lane. Provider fallback chain remains evaluation-only until a separate ADR approves it.

##### Ephemeral staging URL design note

- Staging URL不是新的資料庫或本機圖片保存功能，而是URL-only provider的single-scan cache shim。預設設計為Agent process memory或受控短TTL object，TTL不超過60秒；因SerpApi／Google Lens可能在同一次scan內多次fetch同一URL，`finally`路徑只能提出cleanup request並記錄debug event，實際frame bytes保留到TTL過期或下一次publish清理expired entries。這避免provider重抓時404，同時仍不落disk／repo／browser storage。
- 目標是不讓截圖落到使用者電腦硬碟、repo、瀏覽器storage、log、ScanResult、CI artifact或長期bucket。URL本身也不得出現在API response、UI或普通log，只能在受控debug時以redacted形式記錄。
- 延遲預估：staging publish約增加0.2–2秒，provider再抓取URL約增加0.5–2秒；Task 54必須把`staging_ms`、`provider_ms`與`total_ms`分開記錄，避免把staging開銷誤算成provider辨識慢。
- 風險邊界：FlipRadar可以立即刪除自己的staging copy與URL，但無法保證SerpApi／Scrapeless／下游Lens provider完全不做內部快取。因此這條路線解決「不在本機留下圖片負擔」，不等於解決「第三方完全不保留任何副本」。

#### Reference-only repo review: dessant/search-by-image

- `dessant/search-by-image`是成熟的多瀏覽器reverse-image-search extension，支援Chrome／Edge／Safari等，README列出30+ search engines與多種search modes：Select URL、Select image、Capture、Browse與URL。
- 對FlipRadar有參考價值的部分是：capture area UX、file-input upload模式、engine registry／per-engine adapter分層，以及「private sites可用Select image／Capture避免直接link image URL」這類使用者流程。
- 它不是可直接替換`RecognitionPort`的backend provider：repo主要負責把圖片送到各搜尋引擎UI或服務頁，並不提供穩定JSON candidate extraction、valuation-ready product normalization或LangGraph node。
- 其Google Lens engine走browser DOM/file input upload流程，需等待Google頁面、處理consent popup與canvas access；這更像互動式擴充功能自動化，不適合我們的headless Agent API迴圈與<10秒PoC SLA。
- 授權是GPL-3.0-only；本PoC不得直接複製其source code。可保留為架構與UX參考，若吸收想法需重新實作、保持provider allowlist、bounded result normalization與secret/logging controls。
