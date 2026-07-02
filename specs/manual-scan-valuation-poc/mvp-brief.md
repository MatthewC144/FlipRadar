# FlipRadar Manual Scan Valuation — MVP Brief

> 模式：**Lean Industrial / MVP Mode**  
> 狀態：**Execution brief，2026-07-01 QA reviewed**  
> 來源：已確認的 `requirements.md`、`design.md`、`tasks.md`；原檔保留作完整追溯，不刪除。  
> 優先級：本文件控制 MVP 的精簡交付順序；若產品邊界或安全禁區有衝突，仍以上述 confirmed 規格較嚴格者為準。

### 2026-06-30 data-source amendment

- eBay Developer application遭拒，官方 Browse adapter保留為已完成但 blocked 的歷史能力。
- 使用者確認先以 Apify Community Actor `caffein.dev/ebay-sold-listings` 作為 **experimental sold-data provider**。
- Apify不是 eBay 官方 API或合規背書；不得宣稱 official、authorized或production-ready。
- `Best Offer Accepted`只揭露 asking price，必須排除，不得冒充實際成交價。
- 此修訂先建立 sold evidence adapter；M6再以 sold transactions作 primary valuation basis。

## 1. Product goal

讓使用者在 Chrome 的 Whatnot 直播頁面手動點擊 `Scan`，在同一畫面看到：

```text
當前直播幀
→ carded Hot Wheels candidates + confidence
→ normalized product search term
→ Apify experimental recent sold evidence
→ sold range + estimated net profit + suggested max bid + confidence
```

產品只提供決策建議。使用者永遠自行出價；系統沒有自動競標、下單或交易能力。本 repo不自行實作或規避 eBay反自動化措施；experimental adapter只呼叫第三方 Apify API。

MVP 可展示成功標準：

- 至少一個真實、具合法使用權的 carded Hot Wheels frame 跑通完整 vertical slice。
- 成功與失敗皆能在 UI 顯示明確結果，不把 Best Offer asking price或第三方資料偽裝成已驗證成交價。
- 代表性 cold smoke run 目標 `<10s`；完整 30-frame performance gate 延後。

## 2. MVP scope

- Chrome Manifest V3 extension，只支援 Whatnot。
- 使用者主動觸發的單次 Manual Scan。
- 從目前播放的直播 video 擷取一張 frame；direct canvas 不可行時才採最小 tab-capture fallback。
- Carded Hot Wheels candidates、Top-3 與 `[0,1]` confidence。
- Python Agent service 中的 LangGraph：
  - `recognize_item`
  - `retrieve_comps`
  - `calculate_valuation`
- Provider-neutral recognition／comp ports。
- Apify Community Actor keyword-search adapter；eBay Browse adapter保留但因access被拒而blocked。
- Apify disclosed sale標為`sold_transaction/sold_item_price`；Best Offer結果排除。
- 至少3筆有效、USD、非Best Offer sold references才產生 primary valuation。
- UI 顯示 candidates、sold range、淨利、max bid、confidence、資料來源與 experimental third-party標示。
- 基本錯誤降級、秘密管理、輸入大小限制、測試與精簡文件。

### MVP live/demo 前置條件

1. **Experimental sold path**：具可用 `APIFY_API_TOKEN` 且 Actor可用。若尚未提供，只能以 recorded fixture展示；UI必須標為`fixture mode`。即使live smoke通過，也只能宣稱`experimental third-party provider`，不可宣稱 eBay官方或已授權。
2. **Recognition path**：
   - 優先使用具合法權利、固定版本與 checksum 的 model/catalog；
   - 若尚未核准外部 weights，使用 repo 內合法的 deterministic fixture adapter，僅辨識已知 demo frames並清楚標記 `demo recognition`。
3. **Frame capture**：direct canvas 必須能取得當前 video frame；若 Whatnot 限制導致失敗，才啟用 user-gesture tab capture。兩者都失敗時誠實回 `FRAME_CAPTURE_FAILED`。

這三項只阻塞相對應的 live capability，不阻塞 fixture-first vertical slice。

## 3. Out-of-scope / deferred scope

### Product deferred

- Auto/background scan、polling、MutationObserver。
- Loose cars、其他 diecast、Action Figure。
- Whatnot pre-bid／current-price DOM extraction。
- 自動出價、競標、下單與交易 API。
- Repo內自建 eBay crawler、反爬／CAPTCHA規避、多 provider fallback。
- Inventory、P&L persistence、listing assist。
- Spring Boot、MCP、Redis、DB、remote production deployment。
- Firefox、Safari、mobile。

### Full Industrial deferred

- 原 `tasks.md` Task 1–7 的完整多方 precondition dossier與全套簽核流程。
- 完整 model supply-chain SBOM、isolated worker hardening與惡意 artifact canary matrix。
- 全量 loopback DNS-rebinding／CSRF threat suite。
- 完整 tabCapture DPR/zoom/fullscreen/occlusion矩陣。
- 30-frame／10-item golden set、connected-component split與完整 rights evidence pipeline。
- 全量 parser fuzz/decompression-bomb suite。
- 每個安全 control 的獨立 evidence package。
- p50/p95/max performance benchmark、所有 golden frames `<10s` gate。
- 多輪 architect/security/performance review、Phase 4 evolve。

上述 deferred 不代表取消；在 MVP vertical slice 可展示後，再按風險與履歷價值逐項恢復。

## 4. Core user flows

### Flow A — Successful manual scan

1. 使用者啟動本機 Agent service並確認 extension 顯示 ready。
2. 使用者進入 Whatnot 直播頁，輸入選填 contemplated bid。
3. 使用者點擊 `Scan`。
4. Extension 擷取目前 video frame並送出 `mode=manual` request。
5. Agent 依序辨識、以候選商品名稱查詢 Apify recent sold listings、計算 valuation。
6. UI 顯示 Top-3、confidence、sold interval、淨利與 max bid。
7. UI 固定顯示「experimental third-party sold evidence；非 eBay官方 API」。

### Flow B — Uncertain recognition

- Top-1 `<0.80` 時顯示最多三個 candidates與 confidence。
- 不查價或不產生確定 valuation；提示使用者換角度重新 Scan。

### Flow C — Provider or data failure

- Apify token、timeout、rate limit、malformed response或有效 sold references `<3` 時顯示 degraded result。
- 已完成的 recognition 可保留；sold range、淨利與 max bid標為 unavailable。

### Flow D — Fixture demo

- 使用合法 demo frame、fixture recognition及 recorded provider response跑完整流程。
- UI、logs與測試報告明確顯示 `fixture mode`；不得與 live Apify結果混淆。

## 5. System architecture

```text
Chrome Extension
  ├─ Manual Scan button
  ├─ FrameCapturePort
  ├─ local Agent client
  └─ decision panel
          │ multipart request
          ▼
Python Agent Service (127.0.0.1)
  ├─ FastAPI scan endpoint
  ├─ LangGraph
  │   ├─ recognize_item ──> RecognitionPort ──> live/demo adapter
  │   ├─ retrieve_comps ──> CompProviderPort ─> Apify/eBay-blocked/fixture adapter
  │   └─ calculate_valuation ────────────────> ValuationPolicy v1
  └─ complete/degraded ScanResult
```

- 單一 Agent service／deployment；recognition不是微服務。
- Ports 保留替換能力，但 MVP 不預建多 provider或分散式基礎設施。
- LangGraph state只在單次 request記憶體中存在。
- Extension 不直接呼叫 Apify或eBay、不持有 provider credentials。

## 6. Frontend / backend boundaries

### Frontend owns

- Manual Scan與`mode=manual`。
- 唯一 video選擇、單 frame capture、frame cleanup。
- contemplated bid輸入。
- request transport、loading/error state與decision panel。
- 固定 provider／experimental disclaimer與stale-result clearing。

Frontend禁止：

- CV、Apify token、eBay OAuth、valuation arithmetic。
- pre-bid list讀取。
- provider secret或交易能力。

### Backend owns

- Request/schema validation。
- LangGraph state與三個 nodes。
- RecognitionPort、CompProviderPort及其 adapters。
- Apify Actor call、eBay OAuth/Browse歷史adapter與response normalization。
- Deterministic valuation與confidence。
- Sanitized logs、timeouts、degraded errors。

Backend禁止：

- Whatnot DOM操作。
- 自建crawler、Best Offer偽裝成sold或交易 endpoint。

## 7. Tech stack assumptions

| Area | MVP choice |
|---|---|
| Extension | Chrome MV3、TypeScript、Vite、vanilla Shadow DOM UI |
| Frontend tests | Vitest；一條 Playwright unpacked-extension E2E |
| Agent | Python 3.12、FastAPI、Pydantic |
| Orchestration | LangGraph，固定三 nodes |
| HTTP | HTTPX |
| Recognition | OpenCV + approved model/catalog；否則 deterministic fixture adapter |
| Valuation | Python `Decimal`、版本化 deterministic policy |
| Python tests | pytest |
| Package locking | pnpm lock + Python lockfile |

版本沿用 confirmed `design.md`，MVP 不在本輪重新追逐最新版。

## 8. Data model

```text
ScanRequest
  scan_id
  mode = "manual"
  contemplated_bid?: Money
  captured_at
  frame
  execution_mode = "live" | "fixture"

Candidate
  item_id
  display_name
  condition = "carded"
  confidence [0,1]

PriceEvidence
  evidence_kind = "active_listing_proxy" | "sold_transaction"
  price_basis = "active_asking" | "current_bid" | "sold_item_price"
  amount: Money
  source
  provider_item_ref
  retrieved_at
  sold_at?
  identity_match

ValuationResult
  evidence_kind = "sold_transaction"
  primary_basis = "sold_item_price"
  primary_interval {lower, center, upper, sample_count}
  estimated_net_profit?
  max_bid
  overall_confidence
  policy_version
  effective_parameters
  not_sold_history = false

ScanResult
  status = "complete" | "degraded"
  candidates[]
  evidence[]
  valuation?
  error?
  timings[]
```

Money跨 API 使用 USD decimal string，不用 binary float。

## 9. API contracts

### `GET /api/v1/health`

- 回傳 service readiness與`live|fixture` capabilities。
- 不回傳 credentials、token或內部 stack。

### `POST /api/v1/scans`

- `multipart/form-data`
  - `metadata`: `ScanRequest` JSON
  - `frame`: 單張 JPEG/WebP
- 最大 encoded frame 5 MiB，拒絕未知/重複 parts。
- `mode=auto` 回 `AUTO_MODE_UNSUPPORTED`。
- 成功與領域降級皆回 schema-valid `ScanResult`。

### Adapter contracts

```text
RecognitionPort.recognize(frame) -> RecognitionResult
CompProviderPort.retrieve(CompQuery) -> CompResult<PriceEvidence>
ValuationPolicy.evaluate(evidence, contemplated_bid?) -> ValuationResult
```

Apify Actor與eBay `search_by_image` endpoint只存在各自adapter內，不洩漏到 graph/base contract。

## 10. Error handling

| Error | MVP behavior |
|---|---|
| `FRAME_CAPTURE_FAILED` | 不送 Agent；提示重新定位直播畫面 |
| `AUTO_MODE_UNSUPPORTED` | 明確拒絕，不啟動背景工作 |
| `IDENTIFICATION_UNCERTAIN` | 顯示 Top-3，不產生確定 valuation |
| `UNSUPPORTED_OR_UNRECOGNIZED_ITEM` | 顯示不支援，不查價 |
| `RECOGNITION_TIMEOUT/ERROR` | 停止後續 nodes，回 degraded |
| `EBAY_AUTH_FAILED` | 顯示官方eBay provider被blocked，不切自建crawler |
| `COMP_AUTH_FAILED` | 顯示Apify token缺失或無效 |
| `COMP_RATE_LIMITED/TIMEOUT/PROVIDER_ERROR` | 回 degraded，無虛構數值 |
| `INSUFFICIENT_ACTIVE_LISTING_REFERENCES` | asking `<3` 時 valuation unavailable |
| `INSUFFICIENT_SOLD_REFERENCES` | quality／IQR後sold evidence `<3` 時 valuation unavailable |
| Client/server deadline | `<10s` 前優先回 degraded；忽略 late response |

所有 degraded state先清除上一筆金額，避免 stale decision。

## 11. Basic security notes

MVP 必做：

- Agent只綁 `127.0.0.1` 固定 port；只接受 extension origin。
- Apify/eBay credentials只從 server environment讀取，不進 repo、extension、logs或fixtures。
- Request body/frame大小、MIME與單幀格式驗證。
- Extension使用 bundled code、精確 host permissions，不使用`<all_urls>`。
- Provider/UI文字以`textContent`呈現，禁止外部 HTML。
- Logs不記錄 frame、secret、聊天或username。
- 每次 scan完成後釋放 frame buffer。
- Apify token只放`Authorization: Bearer` header，不放URL、logs或錯誤訊息。
- 第三方response有大小上限、型別驗證、USD/正值/日期驗證與結果數上限。
- Static check禁止交易與repo內自建crawler endpoint、tool與dependency。
- UI固定標示fixture/live mode、provider provenance與experimental third-party evidence。

MVP 可簡化但不可取消：

- Loopback使用一個啟動期 session token；完整 pairing threat suite deferred。
- 若使用 external model，必須有明確 license與checksum；完整 SBOM/canary suite deferred。
- 若使用 tab capture，只能由user gesture啟動並在擷取後立即stop。

## 12. Testing strategy

### 必做 MVP tests

- Contract tests：request、complete/degraded response、Money與errors。
- Valuation unit tests：sold eligibility、sold≥3、IQR/median、淨利/max bid、determinism與confidence cap。
- Recognition tests：Top-3排序、<0.80 abstain、fixture/live mode標記。
- eBay adapter tests：OAuth mock、asking/current-bid mapping、no data、401、429、timeout、malformed。
- Apify adapter tests：Bearer auth、keyword payload、sold mapping、Best Offer排除、USD/日期驗證、401/403/408/429/5xx、timeout、malformed與response size limit。
- Graph integration test：三 nodes成功與每個early-exit。
- Extension tests：單次 click、auto拒絕、capture failure、UI disclaimer、stale clear。
- 一條 unpacked Chrome E2E：demo frame→完整 valuation UI。
- Basic gates：typecheck、lint、secret scan、permission/network allowlist、no transaction/crawler static scan。

### MVP exit criteria

- Unit/contract/integration/E2E全綠。
- Fixture vertical slice必須可重複。
- 有`APIFY_API_TOKEN`時，另有一條付費live Actor smoke；未提供token時保持NOT RUN。
- 代表性 cold run記錄 `<10s` 或明確指出瓶頸；完整 performance gate deferred。
- `qa` 產生精簡 PASS/FAIL review；`doc_curator` 更新 decision與PROJECT-LOG。

## 13. Implementation tasks

以下取代舊 33-task清單作為 Lean MVP執行順序；舊 `tasks.md` 保留作 deferred/backlog追溯。

- [x] M1. 建立 workspace、lockfiles與 authored API schemas
  - **Agent**：`task_executor`
  - **驗收**：Extension/Agent空骨架可 build；generated TS/Pydantic contracts drift test通過。
  - **完成證據（2026-06-29）**：`pnpm build`、`pnpm typecheck`、`pnpm test` 全綠；`uv build --project services/agent` 成功產生 wheel/sdist。

- [x] M2. 建立 FastAPI scan endpoint、fixture adapters與三節點 LangGraph skeleton
  - **Agent**：`backend`
  - **驗收**：以合法 fixture frame/response回傳 schema-valid complete/degraded result；三 node順序可測。
  - **完成證據（2026-06-29）**：FastAPI health/scan API、deterministic fixture recognition/comp/valuation adapters與 LangGraph 三節點完成；5 個 backend tests 全綠，並通過 workspace build/typecheck/test。

- [x] M3. 建立 Chrome Manual Scan vertical slice
  - **Agent**：`frontend`
  - **驗收**：可信 click擷取一張frame、送本機Agent、顯示fixture result；auto/pre-bid路徑不存在。
  - **完成證據（2026-06-30）**：MV3 content script/service worker、唯一播放中 video direct-canvas capture、fixture multipart transport與基本 loading/error/success panel完成；8 個前端測試及全 workspace build/typecheck/test通過，產物為自包含 content script。

- [x] M4. 實作 RecognitionPort 的合法 live adapter或 deterministic demo adapter
  - **Agent**：`backend`
  - **驗收**：Top-3/confidence/abstain可重複；artifact有license/checksum，或UI/API明確標記demo recognition。
  - **完成證據（2026-06-30）**：完成 provider-neutral `RecognitionPort` 與 checksum-pinned、project-authored CC0 synthetic demo adapter；已知 fixture提供排序Top-3，低於0.80 abstain，未知bytes回unsupported，API/health固定回顯demo adapter；11個backend tests及全workspace回歸全綠，wheel包含manifest與demo artifacts。

- [x] M5. 實作 eBay OAuth與`search_by_image` adapter
  - **Agent**：`backend`
  - **驗收**：mock tests全綠；有credential時live smoke可取得normalized active-listing evidence；無credential時fixture mode仍可開發但不冒充live。
  - **完成證據（2026-06-30）**：完成 provider-neutral `CompProviderPort`、server-side OAuth client-credentials、token cache/401 refresh及官方 image Base64 payload；active asking/current bid normalization含provider provenance，auth/429/timeout/malformed/no-data mock tests全綠。未提供credential，因此live smoke維持NOT RUN，fixture capability未宣稱live。

- [x] M5A. 新增 Apify experimental sold-listings adapter
  - **Agent**：`backend`
  - **驗收**：以辨識候選名稱呼叫canonical Apify Actor endpoint；只輸出有效USD、非Best Offer成交證據；token與第三方response安全控制及mock tests全綠。
  - **完成證據（2026-06-30）**：新增`ApifySoldListingsAdapter`、`APIFY_API_TOKEN`環境設定、canonical `/v2/actors/.../run-sync-get-dataset-items`、8秒client budget、30筆result cap及`maxTotalChargeUsd`費用硬上限；sold evidence保留`sold_at`與identity match，排除Best Offer/non-USD/無效資料。Live smoke首個8秒cold attempt timeout；60秒診斷budget下於5,292ms取得9筆normalized evidence，API connectivity／contract PASS，但US$1.99–49.00分散度顯示identity／outlier quality尚未通過M6估值閘門。

- [x] M6. 實作 sold-basis ValuationPolicy並接通完整 graph
  - **Agent**：`backend`
  - **驗收**：有效sold references≥3才有primary valuation；active listing不作主要估值；DC1–DC6算式與errors單測全綠。
  - **完成證據（2026-06-30）**：新增版本化`SoldTransactionValuationPolicy`；以identity≥0.75、loose/lot/bundle等title filter與Tukey 1.5×IQR控制資料品質，輸出sold P25/median/P75。DC1/DC2/DC4費用與利潤算式沿用、sold haircut=0、confidence cap=0.90；LangGraph覆蓋complete、insufficient與provider-error degraded paths。35個backend tests、8個frontend tests、contract drift、typecheck與build全綠。

- [x] M7. 完成 decision panel與成功/不確定/降級 UX
  - **Agent**：`frontend`
  - **驗收**：完整欄位、fixture/live標籤、experimental provider disclaimer、stale clear與late-response suppression全通過。
  - **完成證據（2026-06-30）**：新增選填USD contemplated bid、sold range/median/sample count、淨利、max bid、confidence、policy與effective assumptions顯示；Apify結果固定標示Community Actor且非eBay官方API。Degraded/uncertain固定清空上一筆並將金額標為unavailable；generation gate忽略late response。12個frontend tests、36個backend tests、contract drift、typecheck與build全綠。

- [x] M8. 補基本安全與可靠性 gates
  - **Agent**：`task_executor`（按邊界交給frontend/backend）
  - **驗收**：localhost/session、body limits、secret scan、permission/network allowlist、no transaction/crawler static checks全綠。
  - **完成證據（2026-06-30）**：scan endpoint在pairing未設定時fail closed，並於body parse前驗證固定`127.0.0.1:8765` Host、精確`chrome-extension://<32-char-id>` Origin、constant-time session header與總request size；metadata/frame另有獨立上限。Extension只從`chrome.storage.session`取得pairing token。自動gates驗證manifest只有`storage`及兩個精確host permissions、repo無Apify token形狀、網路URL allowlist、token不進URL、無交易／repo crawler能力。45個backend/security tests、13個frontend tests、contract drift、typecheck與build全綠。

- [x] M9. 建立 integration與一條 Chrome E2E demo
  - **Agent**：`qa`
  - **驗收**：fixture vertical slice可重複；若token可用則live Apify connectivity另行記錄；記錄代表性cold latency。
  - **完成證據（2026-07-01）**：unpacked production extension在真實Whatnot直播頁以native click跑通capture→paired Agent→誠實degraded UI；HTTP 200。隔離`dist-e2e`亦以native click完成fixture video capture→service worker→proxy→Agent→sold valuation→panel；bid=US$5.00時顯示sold range US$35–45、net profit US$16.30、max bid US$10.83、state=`complete`。Agent與fixture server重啟並輪替session後的第一掃click→final為**241.0ms**，通過fixture cold `<10s`。

- [x] M10. 產生 MVP review與精簡專案文件
  - **Agent**：`qa` → `doc_curator`
  - **驗收**：review含 PASS/FAIL、核心測試結果、deferred清單；docs/decision與PROJECT-LOG更新。
  - **完成證據（2026-07-01）**：[Lean MVP QA review](./review.md)已產生，完整回歸為contract drift 1、frontend 13、backend/security 45、typecheck、offline lock check、Extension build與Agent wheel inspection全數PASS。Review verdict為**FAIL**：M9 unpacked Chrome E2E仍NOT RUN，live Apify cold/data-quality及真實recognition golden gates未通過。M10完成只代表審查文件已交付，不代表MVP或G3獲准。

### 舊 33 tasks 的 deferred 對照

| Lean MVP | 舊 tasks吸收 | 主要 deferred |
|---|---|---|
| M1 | 8–9 | 完整跨語言negative schema corpus |
| M2 | 10、12、14部分 | 完整pre-body threat/slowloris/parser isolation matrix |
| M3 | 19、21、23部分 | 全套pairing、Chrome-owned integrity與capture matrix |
| M4 | 13 | Task 1–2完整artifact dossier、SBOM、cold benchmark |
| M5 | 3、15–16 | 完整quota/access evidence與rotation runbook |
| M6 | 14、17–18 | 全量deadline/telemetry evidence |
| M7 | 20、24–25 | 全套M7 integrity attack matrix |
| M8 | 5、10–12、28部分 | H1/H2/M1–M8/L1–L4完整security regression |
| M9 | 29–31部分 | 30-frame golden eval、全樣本`<10s`、p50/p95/max |
| M10 | 32–33 | Full G2/G3 evidence bundle與多輪review |

舊 Task 4、6–7、26–27 的完整ROI/golden-rights/precondition gate，以及所有Full Industrial多方簽核，整體移至 post-MVP backlog；live demo仍必須使用有合法權利的frame與artifact。
