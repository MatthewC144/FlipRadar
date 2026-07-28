# FlipRadar Repository Structure Steering

> 狀態：**G0 已由使用者於 2026-06-28 確認，並於 2026-06-29 更新確認（限 PoC 範圍）**  
> 本文件記錄已驗證 repo 現況與已確認的 Chrome-first monorepo 邊界。

## 2026-07-19 MVP Platform Foundation Baseline

本 repo 現在是已成形的 Chrome-first MVP monorepo。後續結構調整應以「保持邊界清楚、讓平台能力可測可診斷」為目標，不應再以早期空 repo / PoC-only 結構作為 current fact。

### Current source structure

```text
/
├── .ai-rules/                         # product / tech / structure steering
├── .codex/                            # custom agents + spec-dev-loop skill
├── apps/extension/                    # Chrome MV3 extension, content UI, service worker, tests
├── services/agent/                    # FastAPI + LangGraph local agent
│   ├── src/flipradar_agent/
│   │   ├── app.py                     # HTTP boundary and provider selection
│   │   ├── scan_service.py            # shared sync/async orchestration
│   │   ├── graph.py                   # LangGraph workflow
│   │   ├── recognition.py             # visual search recognition adapters
│   │   ├── comp.py                    # provider-neutral comp query/debug utilities
│   │   ├── apify.py                   # sold listing provider adapters
│   │   ├── shopping.py                # active asking provider adapters
│   │   ├── valuation.py               # deterministic valuation
│   │   ├── verification.py            # verifier provider abstraction
│   │   ├── cache.py                   # recognition/comp cache wrappers
│   │   ├── storage.py                 # SQLite storage foundation
│   │   ├── jobs.py                    # scan job/progress persistence
│   │   └── provider_runs.py           # provider lifecycle metadata
│   └── tests/
├── packages/contracts/                # JSON schema and generated TS/Python contracts
├── specs/                             # Lean Industrial feature/platform specs
├── docs/                              # project log, PRDs/RFCs, decisions, runbooks, evidence
├── evals/                             # retained evaluation fixtures/tools
└── outputs/                           # retained labeling/evidence artifacts
```

### Structural rules for next phase

- `specs/mvp-platform-foundation/mvp-brief.md` owns the next platform foundation task list.
- Product code should not move just to look cleaner; refactors must preserve behavior and tests.
- Provider-specific response parsing stays inside provider adapters.
- Cross-boundary data belongs in `packages/contracts/schema/api.schema.json` first, then generated outputs.
- Local runtime artifacts (`debug-captures/`, `.venv/`, `.uv-cache/`, `dist/`, `.flipradar/`, `node_modules/`, `__pycache__/`) are not source structure.
- Debug/eval artifacts may be retained when they support sold relevance or AI-eval evidence; do not delete them as “noise” without checking their role.

## 2026-07-14 Current-State Overlay

下方早期掃描結論保留為歷史 steering，但 repo 現已是已初始化並推送 GitHub 的 Chrome-first monorepo。現行高層結構為：

```text
/
├── .ai-rules/                         # steering docs；本 overlay 標記後續演進
├── .codex/                            # agents + spec-dev-loop skill
├── apps/extension/                    # Chrome MV3 extension UI/content/service-worker
├── services/agent/                    # FastAPI + LangGraph local agent
│   ├── src/flipradar_agent/
│   │   ├── app.py                     # HTTP boundary / provider selection
│   │   ├── scan_service.py            # shared sync/async orchestration
│   │   ├── graph.py                   # LangGraph workflow
│   │   ├── recognition.py             # Lens/Serper/SerpApi/PicImageSearch adapters
│   │   ├── apify.py / shopping.py     # sold and active price providers
│   │   ├── valuation.py               # deterministic sold-first valuation
│   │   └── verification.py            # candidate verifier provider port
│   └── tests/
├── packages/contracts/                # JSON schema + generated Python/TS contracts
├── specs/                             # spec-dev-loop feature specs
├── docs/                              # decisions, PRDs/RFCs, runbooks, evidence, logs
├── evals/comp-relevance/              # retained AI/eval datasets
└── outputs/task*/                     # retained labeling workbooks/evidence
```

Ignored local runtime/debug directories such as `.browser-profile/`, `debug-captures/`, `diagnostics/`, `.flipradar/`, `dist*/`, `.venv/`, and `node_modules/` are not source structure. They may be deleted locally when not actively debugging, except `.env`, `.flipradar/agent.db`, dependency folders, and virtualenvs should not be removed without explicit user confirmation because they affect local operation/history.

## Repo 現況

```text
/
├── .ai-rules/                   # 已確認的 steering 單一事實來源
├── .codex/
│   ├── config.toml
│   ├── agents/                  # 13 個自訂 agent 定義
│   └── skills/spec-dev-loop/
├── AGENTS.md
└── FlipRadar_PRD.md
```

2026-06-28 掃描結論：

- `reference_project` 已移除，路徑不存在。
- 根目錄目前不是 Git repository。
- 尚無 FlipRadar 依賴檔、進入點、產品程式碼、測試、`specs/` 或 `docs/`。
- 本 repo 已確認採 **monorepo**，首個實作僅建立 PoC 所需邊界。

## 已確認的 PoC 目標結構

```text
/
├── .ai-rules/
├── .codex/
├── specs/<feature>/
│   ├── requirements.md
│   ├── design.md
│   ├── tasks.md
│   └── review.md
├── docs/
│   ├── decisions/
│   └── evidence/
│       └── ai-evals/
├── apps/
│   └── extension/               # Chrome Extension：Manual Scan/frame/UI
├── services/
│   └── agent/                   # 單一本機 Python + LangGraph service/deployment
│       ├── recognition/         # CV adapter + 可選 isolated worker；不是微服務
│       ├── comp/                # eBay Browse image-search adapter
│       └── valuation/           # deterministic policy
├── packages/
│   └── contracts/               # scan/result/recognition/comp schema
├── evals/
│   ├── fixtures/
│   │   └── carded-hot-wheels/   # 經授權真實幀或受控引用
│   └── manifests/               # 來源、權利、標籤與資料版本
├── AGENTS.md
├── FlipRadar_PRD.md
└── README.md
```

目錄可依 Phase 1 選定語言工具調整生態慣例，但不得改變以下模組邊界。不要為 out-of-PoC 能力預先建立空的 Spring Boot、MCP、Redis 或庫存服務。

## 模組邊界

### `apps/extension`

- 擁有：Chrome 整合、Manual Scan、直播 frame capture、request 發送與結果 UI。
- Contract 保留 scan mode／auto toggle 欄位；PoC 只送出 `manual`。
- 不擁有：CV 實作、eBay OAuth secret／token、價格 retrieval、估值規則或交易能力。
- 禁止：讀取 pre-bid 商品清單、自動出價或自動下單。

### `services/agent`

- 擁有：Python API 邊界、LangGraph state／routing、recognition 與 comp port、估值流程及結果組裝。
- LangGraph 從第一版至少含 `recognize_item`、`retrieve_comps`、`calculate_valuation` 三個 nodes。
- Recognition 內嵌於同一 service／deployment，並由獨立 interface 呼叫。實作可啟動內部隔離 worker child process，但不形成第二個 deployment 或微服務。
- eBay Browse image search 只能由 comp provider interface／adapter 呼叫；active-listing proxy 語義不得被改稱 sold comp。
- 不擁有：瀏覽器 DOM、交易執行、Spring Boot／MCP／Redis／庫存。

### `services/agent/recognition`

- 擁有：carded Hot Wheels 的 CV／embedding 處理、candidate ranking 與 identification confidence。
- 對 graph 暴露 provider-neutral recognition contract。
- 可包含由 Agent parent process 管理的 isolated worker child process，用於隔離 model runtime 與影像 parser。
- Worker 無 secrets、無網路，只以具 schema／大小上限／版本的 data-only IPC 接收 frame 並回傳 candidates、confidence 或錯誤。
- Parent 驗證所有 worker output，並負責 timeout、資源上限、終止與 crash／hang 降級。
- 不擁有：comp、估值或 UI。
- PoC 不將此模組拆成獨立部署或微服務；若未來提案拆分，呼叫方 contract 應可保持不變，並須重新走架構決策。

### `services/agent/comp`

- 擁有：可替換 comp provider port、eBay Browse `search_by_image` adapter、response normalization、timeout／rate-limit／OAuth 錯誤映射。
- Provider-specific schema 不得洩漏至其他 LangGraph nodes。
- Normalized evidence 必須標記為 `active_listing_proxy`；`ItemSummary.price` 是 asking price，`currentBidPrice` 是進行中 auction 的當前價格，均不得標為 sold。
- Port 必須允許未來合法 sold-data adapter 替換，不把 active-listing schema 當成永久 domain model。
- 任何 crawler／scraping 不得出現在此模組；未來提案須另經 ToS／法務、安全審查與 ADR，目前未獲批准。

### `services/agent/valuation`

- 擁有：版本化、deterministic 的 valuation、net profit、max bid 與 confidence policy。
- 不得把核心算術只放在 prompt 或不可重現的模型輸出中。
- 輸出必須帶公式版本、evidence type／provenance 與費用假設，並明示 active-listing proxy 的限制。

### `packages/contracts`

- 只放跨 Extension／Agent 邊界及 Agent ports 的 schema、錯誤碼與版本策略。
- Scan contract 保留 `manual`／`auto` 模式；PoC 對 `auto` 明確回報未支援。
- 不放共享業務實作或 provider-specific response。

### `evals`

- `fixtures/carded-hot-wheels/` 放可合法保存的真實 golden frames；不適合提交的資料改存受控引用。
- `manifests/` 記錄資料來源、權利／同意、標籤、split 與版本。
- PoC eval 只覆蓋 DoD 與 cold latency；完整 harness 仍 out of scope。

## 依賴方向

```text
apps/extension ──packages/contracts──> services/agent
                                              │
                                  LangGraph orchestration
                                   ├─> recognition port ─> embedded CV adapter
                                   │                         └─ data-only IPC ─> optional isolated worker
                                   ├─> comp port ────────> eBay Browse image-search adapter
                                   └─> valuation policy

evals 可依賴 contracts 與公開測試入口；
產品模組不得反向依賴 evals 或 docs。
```

Extension 不得直接持有或使用 eBay OAuth client credentials／Application access token。Agent parent process 從 server-side environment 取得 client credentials，再呼叫 eBay Browse API。Recognition 與 comp 是同一 Agent service／deployment 內的獨立邏輯介面；recognition worker 即使採 child process 隔離，也不是獨立部署或微服務，且不得取得秘密或網路能力。

## 命名與文件慣例

- Feature slug：小寫 kebab-case，例如 `carded-hot-wheels-manual-scan`。
- 規格：`specs/<feature>/{requirements,design,tasks,review}.md`。
- Requirement ID：`R<number>`；task 以 `_(→R1,R3)_` 回指需求。
- ADR：`ADR-<number>-<kebab-case-title>.md`，含 Status／Context／Decision／Consequences。
- LangGraph node 使用動詞片語 snake_case，例如 `recognize_item`。
- Provider adapter 明確冠名，例如 `ebay_browse_image_search_adapter`；domain port 不使用 provider 名稱。
- API／event schema 使用領域詞與版本，不以 `data`、`common`、`util` 作為核心邊界。
- OAuth client credentials、access token、production dump、未授權影像與個資不得入 repo；server-side 秘密僅由環境變數注入。

## PoC 結構性排除

- `services/backend` 或其他 Spring Boot 模組。
- MCP server／gateway。
- Redis、持久資料庫、庫存／P&L 模組。
- 獨立部署的 recognition service／微服務；內部 least-privilege child process 不在此排除之列。
- 任何 eBay crawler／scraping adapter。
- production infra 與完整 eval platform。

## 不阻擋 PoC 的後續結構問題

1. 語言 workspace／root task runner、package manager 與 code generation 工具。
2. Extension 與 Agent contract 的 source of truth 及生成方向。
3. 真實 golden frames 直接保存或以受控 object storage 引用。
4. Git 初始化、CI 平台與 production infrastructure。
5. 何時把 recognition 拆成獨立部署服務。
6. Spring Boot／MCP／Redis 等完整產品模組的進場條件。

## G0 判定

Chrome-first monorepo、PoC 目錄邊界、可替換 comp port、eBay Browse image-search adapter 與 active-listing proxy 語義，以及 out-of-PoC 結構，已由使用者於 2026-06-28 確認；recognition 維持單一本機 Agent service／單一 deployment、但可使用無秘密、無網路、data-only IPC 的內部隔離 worker child process，已於 2026-06-29 經使用者要求繼續並確認，**G0 對首個 PoC 仍通過**。
