# FlipRadar Technical Steering

> 狀態：**G0 已由使用者於 2026-06-28 確認，並於 2026-06-29 更新確認（限 PoC 範圍）**  
> 依據：`FlipRadar_PRD.md` v0.2、repo 掃描、2026-06-28 PoC／comp 決策及 2026-06-29 recognition 隔離決策  
> 注意：目前 repo 尚無 FlipRadar 依賴檔或產品程式碼；本文件是 Phase 1 必須遵守的技術基線。

## 2026-07-19 MVP Platform Foundation Baseline

本節是目前技術棧的 current baseline。早期「尚無產品碼」、「eBay Browse-only」、「不使用 crawler/scraper」等語句屬歷史 PoC baseline；後續 agent 不得用它們覆蓋已確認的現行實作與使用者決策。

### 現行技術棧

| Layer | Current MVP baseline |
|---|---|
| Monorepo | Root pnpm scripts with `apps/`, `services/`, `packages/`, `specs/`, `docs/` |
| Extension | Chrome MV3, TypeScript, Vite, vanilla Shadow DOM |
| Agent | Python 3.12, FastAPI, Pydantic, HTTPX |
| Workflow | LangGraph orchestrated through shared `ScanService` |
| Contracts | JSON Schema source with generated TypeScript/Python contracts |
| Recognition | Serper Lens primary live adapter; SerpApi/PicImageSearch retained as replaceable adapters |
| Active pricing | Serper Shopping active asking provider |
| Sold pricing | Apify sold listing actor adapters; late refresh; cacheable; experimental third-party evidence |
| Verifier | deterministic/Fandom helper today; future OpenAI/multimodal provider through `FLIPRADAR_VERIFIER_PROVIDER` abstraction |
| Persistence | SQLite local storage for jobs, provider runs, provider timings, recognition cache, comp cache |
| Valuation | deterministic policy; AI must not own final arithmetic |
| Testing | TypeScript typecheck/Vitest, contract drift tests, Python unittest |

### 技術原則

- First estimate must not wait for optional verifier or slow sold refresh.
- Low recognition confidence may add risk warnings but must not automatically block pricing.
- Recognition, verifier, active provider, sold provider, and valuation remain separate ports/interfaces.
- Active asking evidence and sold transaction evidence must stay semantically distinct in contracts, logs, UI, and valuation.
- Sold evidence must pass relevance checks before affecting valuation.
- Provider payload logging remains opt-in, sanitized, and bounded.
- Frame staging remains short-lived and debug-oriented; public URLs must not become durable storage.
- No automatic bidding, checkout, or transaction API may be introduced.

### P0 技術缺口

- Canonical pricing query builder is still too lossy for Hot Wheels identity anchors.
- Sold listing inclusion/exclusion gate is not strict enough for noisy Apify/eBay results.
- Diagnostics need accepted/rejected evidence summaries and selected query visibility.
- `.ai-rules` and specs must point future work to the platform foundation plan instead of old PoC assumptions.

### Platform foundation source

Use `specs/mvp-platform-foundation/mvp-brief.md` as the execution entrypoint for sold evidence reliability, diagnostics, verifier abstraction, lifecycle hardening, UI information architecture, and eval/CI improvements.

## 2026-07-14 Current-State Overlay

本文件保留早期技術 steering 的硬邊界；以下為目前已落地的實作狀態，後續 agent 應以此 overlay + active specs/docs 為準：

- Repo 已有完整產品碼、測試、contracts、docs/evals，並已初始化 GitHub remote。
- Chrome Extension 使用 Vite/TypeScript/MV3；實際 bundle entrypoints 是 `apps/extension/src/content.ts` 與 `apps/extension/src/service-worker.ts`，測試直接 import `apps/extension/src/main.ts`。
- Agent 使用 FastAPI + LangGraph；sync/async scan orchestration 已收斂到 `ScanService`。
- Recognition live path 目前以 Serper Lens / SerpApi / PicImageSearch adapters 為可替換實作；Fandom verifier 是保守 canonical helper，不是 catalog。
- Active asking provider 目前支援 Serper Shopping / SerpApi Google Shopping Light；Sold provider 目前支援 Apify actors（memo23 / Automation Lab / legacy Caffein）與 async lifecycle。
- eBay Browse image-search adapter 仍保留並測試，但因 eBay Developer access 被拒，屬 blocked historical capability，不是目前 live default path。
- Valuation 仍必須 deterministic；LLM/OpenAI verifier 只可用於 candidate identity verification，不能成為最終估值算術來源。
- Reliability Phase 1 已落地：fast active estimate、late sold refresh、non-blocking verifier、verified-candidate repricing、provider diagnostics、SQLite cache/persistence 與 parity tests。

下方「目前 repo 尚無產品程式碼」與「PoC provider 固定 eBay Browse」等語句屬 2026-06-28 歷史基線；不得覆蓋本 overlay 與後續已確認 docs/specs。

## 已確認的 PoC 技術基線

| 層 | PoC 選型 | 邊界 |
|---|---|---|
| 用戶端 | Chrome-first Browser Extension | Manual Scan、frame capture 與結果 UI；保留 auto toggle contract，但不實作持續掃描 |
| Agent 服務 | Python + LangGraph | 從第一版使用 LangGraph，graph 至少包含 3 個 nodes |
| 辨識 | 內嵌於單一本機 Python Agent service／單一 deployment | 只處理 carded Hot Wheels；可由 service 啟動隔離的 least-privilege worker child process，但不是獨立服務／微服務 |
| 價格參考 | eBay Browse API `POST /item_summary/search_by_image` | 以 active listing `ItemSummary.price`，auction 可含 `currentBidPrice`；透過可替換 comp provider port 呼叫 |
| 估值 | 可測試、具版本的 deterministic policy | 輸出 valuation、estimated net profit、max bid、confidence 與假設 |
| 評估資料 | 真實 carded Hot Wheels 直播幀 golden seed | 來源／使用權可追溯；Phase 1 定義 manifest 與最小樣本 |
| OAuth | eBay Application access token | OAuth client credentials 僅由 server-side environment 注入；Agent service 取得／使用 token，Extension 不持有 client secret 或 access token |

## LangGraph 最小拓撲

PoC 從一開始使用 LangGraph，至少具備下列 3 個可獨立測試的 nodes：

1. `recognize_item`：呼叫 recognition interface，輸出 candidates 與 identification confidence。
2. `retrieve_comps`：以 frame／候選呼叫 eBay Browse image-search adapter，輸出明確標記為 active-listing proxy 的價格參考或降級狀態。
3. `calculate_valuation`：依版本化規則輸出 valuation、estimated net profit、max bid 與 valuation confidence。

Frame capture 位於 Extension 邊界；Agent graph 接收已定義的 frame request。Phase 1 可增加 validation／result formatting nodes，但不得把三個責任重新揉成不可測試的單一節點。

## 必須保留的介面

- **Recognition port**：Agent 只依賴候選／信心 contract，不直接依賴特定 CV library 或 model。
- **Comp provider port**：Agent 只依賴 comp query／result contract；eBay Browse image-search 是 PoC adapter，不得把 provider-specific response 散落到 graph。Port 必須可由未來合法的 sold-data adapter 替換。
- **Evidence semantics**：normalized result 必須攜帶 `active_listing_proxy` 類型；`price` 是 asking price，`currentBidPrice` 是進行中 auction 的當前價格，兩者都不得正規化為 sold／成交。
- **Scan mode contract**：request／state 明確表示 `manual`；schema 保留未來 `auto` 值，但 PoC 對 `auto` 必須拒絕或回報未支援，不能靜默啟動。
- **Valuation policy**：費用、運費、目標利潤、離群處理與信心算法具版本，可由單元測試驗證。

這些 interface 是邏輯／程式邊界，不代表 PoC 要拆成多個部署服務。PoC 維持單一本機 Agent service 與單一 deployment。

## Recognition Worker 隔離邊界

Agent service **可以**在內部啟動 recognition worker child process，以隔離 model runtime、影像 decoder／parser 與可能不可信的輸入。此 worker 屬於同一 service／deployment 的內部實作，不是可獨立部署、對外可尋址或獨立擴縮的微服務。

Worker 必須遵守：

- **Least privilege**：只取得辨識所需的 CPU／memory、輸入 frame 與必要的唯讀 model artifacts。
- **無秘密**：不繼承 OAuth client credentials、Application access token 或其他 provider secrets；啟動時必須清理環境。
- **無網路**：不得建立 inbound／outbound network connection；eBay Browse 呼叫只由 Agent parent process 執行。
- **Data-only IPC**：parent 與 worker 只交換具 schema、大小上限與版本的純資料訊息；禁止傳遞 executable payload、任意物件反序列化、檔案描述符、shell command 或秘密。
- **驗證邊界**：parent 必須把 worker 輸出視為不可信資料，驗證 schema、大小、candidate 數量、confidence 範圍與錯誤碼。
- **生命週期限制**：設 timeout、資源上限與強制終止路徑；worker crash／hang 只能讓 recognition 顯式降級，不得拖垮 Agent service。

## PoC 硬性技術約束

1. **不得讀取 Whatnot 左側 pre-bid 商品清單**。
2. **不得自動出價或自動下單**；不得建立可被 Agent 呼叫的交易工具。
3. 只支援 Manual Scan；資料模型／介面保留 auto toggle，相應執行能力 out of PoC。
4. 直播影像是辨識主來源；PoC 輸出 candidates 與 confidence，不得只回傳無信心的單一 label。
5. PoC provider 固定為官方 eBay Browse API image search；輸出只能稱 active-listing proxy／asking price。
6. active listing 或 `currentBidPrice` 不得被當作 sold comp、成交價或長期 sold-price 基準的等價資料。
7. 長期估值基準是 eBay sold price；comp provider port 須保持可替換，讓未來合法 sold-data adapter 可在不改 graph／domain contract 的前提下接入。
8. 任何 crawler／scraping 都不在 PoC，也未獲批准。未來須先完成 ToS／法務、安全審查並另立 ADR，才能進入規格。
9. Recognition 與 comp 必須經獨立 interface 封裝。Recognition 與 Agent 維持同一 service／deployment，但可在內部使用上述隔離 worker child process。
10. 冷路徑端到端延遲必須 `< 10s`；Phase 1 必須定義量測起訖與環境。
11. OAuth client ID／client secret 僅能由 server-side 環境變數注入；不得寫入設定檔、文件、fixture、log 或 Chrome Extension bundle。
12. Extension 不得持有 eBay client secret、Application access token 或其他 provider token。
13. 低信心、無價格參考、rate limit、timeout 與 provider error 必須顯式降級。
14. 估值輸出保留 evidence type、來源／時間、篩選條件、公式版本、費用假設與信心。
15. 真實 golden frame 必須具授權／來源記錄；不得把不明權利或含不必要個資的直播資料提交到 repo。

## PoC Out of Scope 技術

- Spring Boot／Java 業務後端。
- MCP。
- Redis、semantic cache、分散式 rate limiting 與持久庫存。
- Server-side GPU／serverless scale-to-zero 的正式架構。
- 完整 Agentic RAG／CRAG、多 provider fallback 與 production reranking。
- 完整 production eval harness、CI eval gate 與 production observability stack。

以上是完整產品可能採用的方向，不得在 PoC tasks 中偷渡。若要提前納入，必須回到 Phase 0／1 更新範圍與取捨。

## 測試與驗證最低要求

- Extension：Manual Scan、frame capture、`manual` request contract、auto 未支援行為與結果 UI。
- Recognition：以 golden seed 驗證 candidates、confidence、錯誤與低信心路徑。
- Comp：eBay Browse image-search adapter contract、Application token 失敗、無資料、rate limit、timeout、malformed response，以及 `active_listing_proxy` 語義不變量。
- Agent：至少 3 nodes 的路由、state contract、node failure 與降級結果。
- Valuation：估值、淨利、max bid、confidence 與公式版本的 deterministic tests。
- E2E：真實 golden frame 完成完整 DoD，並記錄 cold latency 是否 `< 10s`。
- Secret check：repo 與 Extension build artifact 不含 OAuth client credentials 或 access token。

## 可靠性與安全慣例

- 對 recognition 與 eBay Browse 呼叫設定明確 timeout；retry 必須有上限並尊重 rate limit。
- Extension 不持有 OAuth client credentials 或 access token；由 Agent service 使用 server-side environment 中的 client credentials 取得 Application access token。
- Recognition worker 不得繼承 secrets 或網路能力；所有 provider 呼叫留在 Agent parent process。
- 日誌與 trace 不記錄 token、憑證、完整敏感影像或不必要個資。
- LangGraph state 與結果 schema 版本化；每個 node 可被隔離測試。
- LLM 如被採用只能協助編排／解釋，不得成為無法重現的最終估值算術來源。

## Repo 安全現況

使用者表示 `reference_project` 已移除，2026-06-28 掃描確認該路徑不存在。先前在該參考內容中觀察到的明文憑證不能因刪檔就視為失效；須由憑證擁有者到各 provider 端確認撤銷／輪替。本文不聲稱該外部處置已完成。

## 不阻擋 PoC 的後續技術問題

1. Extension 的 Manifest 版本、語言、UI framework、build 與 test tooling。
2. Python、LangGraph、CV runtime 與 HTTP framework 的確切版本。
3. CV／embedding 模型、索引來源、授權與 golden seed 樣本規模。
4. eBay Browse image search 的 marketplace、篩選、分頁、rate limit、token cache、active-listing 聚合方法與測試替身。
5. 估值公式、confidence calibration 與低信心門檻。
6. 完整產品的 Spring Boot、MCP、Redis、資料庫、部署與 observability 選型。
7. auto mode 的幀率、場景變化、去重、成本上限與 client/server 分流。
8. Production 身分、租戶、資料生命週期與 secret manager。

其中第 1–5 項若直接阻擋 requirements／design 可驗收，須由 Phase 1 明確化；不得自行引入超出本 steering 的產品範圍。

## G0 判定

PoC 的技術邊界、核心服務形態、LangGraph 最小拓撲、eBay Browse active-listing proxy、延遲門檻、OAuth 秘密處理及 crawler 排除項已由使用者於 2026-06-28 確認；「單一本機 Agent service／單一 deployment，可含無秘密、無網路、data-only IPC 的內部隔離 recognition worker」於 2026-06-29 經使用者要求繼續並確認，**G0 對首個 PoC 仍通過**。
