# Manual Scan Valuation PoC — G1 Decision Record

> 最後更新：2026-06-29  
> 對應 commit：N/A（依 repository steering，repo 尚未初始化 Git）  
> 狀態：**G1 PASS — requirements、design、tasks 已逐份確認**  
> Feature：`manual-scan-valuation-poc`

## 1. 來源與簽核

本文件只策展已確認規格與專家簽核，不新增架構或安全判斷：

- [Requirements](../../specs/manual-scan-valuation-poc/requirements.md)：R1–R38、B1–B11，使用者於 2026-06-28 確認。
- [Design r4](../../specs/manual-scan-valuation-poc/design.md)：使用者於 2026-06-29 確認。
- Design §17：`architect` 於 2026-06-29 **APPROVE**。
- Design §17：`security` 於 2026-06-29 **APPROVE**，0 Critical／High／Medium blocker；nonblocking clarifications 必須進入 tasks 並保留測試證據。
- [Tasks](../../specs/manual-scan-valuation-poc/tasks.md)：使用者於 2026-06-29 確認；不代表任何 task 已執行或任何 evidence 已通過。

## 2. 已接受決策與取捨

### ADR-001 — Chrome MV3 + local Python service

- **Status**：Accepted — 2026-06-29。
- **Context**：PoC 需快速驗證 frame → CV → reference → valuation，且 eBay secret 不可進入 Extension。
- **Decision**：採 Chrome MV3 Extension + 綁定 `127.0.0.1` 的單一 FastAPI Agent service；Extension 不啟動或安裝 Python、不用 Native Messaging、不新增 Spring Boot。
- **較簡單替代方案及未採理由**：
  - 全部邏輯放入 Extension：會讓 eBay credential/token 進入不適合的信任邊界。
  - 直接加入 Spring Boot／遠端 production deployment：超出 PoC 範圍。
- **影響**：秘密留在 server，PoC 開發路徑較短；代價是使用者須先啟動 Agent，並處理 offline/readiness、pairing 與 loopback 安全。

### ADR-002 — LangGraph deterministic three-node graph

- **Status**：Accepted — 2026-06-29。
- **Context**：第一版即需可擴展編排，但 PoC 不需要 LLM。
- **Decision**：固定 `recognize_item → retrieve_comps → calculate_valuation` 三節點，以 conditional degraded exits fail closed；不使用 checkpoint。
- **較簡單替代方案及未採理由**：
  - 寫死 if/else pipeline：不符合已確認的 LangGraph 編排約束與後續增加 node 的方向。
  - 加入 LLM agent：PoC 的估值核心須 deterministic，沒有必要引入不可重現算術。
- **影響**：node 可獨立測試及觀測；代價是 PoC 多一層編排複雜度。

### ADR-003 — Provider-neutral price evidence contract

- **Status**：Accepted — 2026-06-29。
- **Context**：長期估值基準是 eBay sold price，但 PoC 不做 crawler，已核准來源只有 eBay Browse active listings。
- **Decision**：Graph 只依賴 `CompQuery → CompResult<PriceEvidence>`；PoC eBay adapter 私下使用 `search_by_image`。`active_asking` 是 primary，`current_bid` 只能是 supplemental，兩者不得 raw pooling；未來 sold adapter 以新的 adapter + sold-specific policy 接入。
- **替代方案及未採理由**：
  - 直接把 eBay response 當 domain model：會讓 provider schema 洩漏到 graph，阻礙未來 sold-data adapter 替換。
  - 把 asking/current bid 合池：兩者語義不同，會扭曲估值。
  - 現階段加入 crawler：未經 ToS／法務、安全審查與獨立 ADR，且明確 out of scope。
- **影響**：base graph/schema 不綁 provider；代價是 PoC 只能輸出偏差風險較高的 proxy，因此必須保留 20% haircut、0.75 confidence cap、provenance 與「非 sold history」UI 標示。

### ADR-004 — Embedded recognition behind port

- **Status**：Accepted — 2026-06-29。
- **Context**：PoC 不拆微服務，但 model、catalog 與 CPU latency 仍高度不確定。
- **Decision**：OpenCLIP exemplar adapter 留在單一 Agent service/deployment，graph 只看 `RecognitionPort`；parent 可管理無秘密、無網路、data-only IPC 的 internal isolated recognition worker。
- **替代方案及未採理由**：
  - 獨立 recognition microservice：增加部署與跨服務複雜度，超出 PoC。
  - 把 model 實作寫入 graph：會破壞 adapter 可替換性。
- **影響**：部署較簡單且 adapter 可替換；model/catalog license、supply chain、calibration、catalog quality與 CPU cold latency 都是阻擋性 Build preconditions。

### ADR-005 — Versioned configurable valuation policy

- **Status**：Accepted — 2026-06-29。
- **Context**：沒有經確認的真實平台費率，但 PoC 仍需可重現的估值輸出。
- **Decision**：Valuation Policy v1 將費率、固定費、運費、稅、目標利潤、20% haircut 與 confidence 規則版本化、可配置並在輸出回顯；核心算術 deterministic。
- **替代方案及未採理由**：
  - 把費率視為 eBay／Whatnot 官方數值：沒有依據且會誤導。
  - 以 prompt／LLM 產生估值：不符合 deterministic 與可驗收要求。
- **影響**：結果容易測試且不冒充官方費率；代價是輸出只代表已確認參數下的情境模擬。

## 3. 已確認的估值基線

以下均來自 design §6 與 §15 的使用者確認：

- 模擬 seller fee `15% + USD 0.30`；買入／賣出運費各 `USD 6.00`；purchase tax `8%`；buyer fee `0%`。
- 目標利潤為 `max(USD 10.00, 20% × risk-adjusted resale proxy)`。
- Active-listing asking median 套用 `20%` haircut。
- `active_asking ≥ 3` 才能形成 primary valuation；`current_bid` 不得補足門檻或進入 net profit/max bid。
- Overall confidence 最高 `0.75`，用來表達沒有 sold history 的結構限制。
- 以上不是 eBay、Whatnot 或任何平台的官方費率。

## 4. 六維取捨評分

評級使用 `有利／中性／代價／阻擋性待驗證`。它只把 design 已寫明的 consequence 與 precondition 映射到六個維度，不是新的專家簽核，也不取代 Build 證據。

| 決策 | 性能 | 複雜度 | 工時 | 可維護性 | 安全 | 成本 |
|---|---|---|---|---|---|---|
| MV3 + local Python | 中性；E2E 仍受 `<10s` gate 約束 | 代價：readiness/pairing/loopback | 有利：不引入完整後端 | 有利：client/server 邊界清楚 | 代價：loopback threat gate | 有利：本機 PoC、無 production infra |
| LangGraph 三節點 | 中性；本身無已核准性能收益 | 代價：比直接 pipeline 多一層 | 代價：需 graph/contracts/tests | 有利：nodes 可替換、可觀測 | 中性：以 fail-closed routing 限制錯誤擴散 | 中性：PoC 不用 LLM/checkpoint |
| Provider-neutral evidence | 中性；eBay latency 仍待 gate | 代價：需 normalization/policies | 代價：需 adapter/contract fixtures | 有利：未來 sold adapter 不改 graph | 有利：provenance、basis 分離、禁止 crawler | 中性：PoC 只接一個 provider |
| Embedded recognition port | **阻擋性待驗證**：CPU cold ≤3,000 ms | 代價：isolated worker/IPC | 有利於 PoC：不拆微服務；artifact gate 仍需工時 | 有利：model 可替換 | **阻擋性待驗證**：license、digest、worker isolation | 有利：不建獨立服務；artifact/license 成本待驗證 |
| Versioned valuation policy | 有利：deterministic arithmetic | 中性：多版本與參數 contract | 有利：公式可直接測試 | 有利：參數與版本可追溯 | 有利：避免誤稱官方費率／sold history | 中性：輸出為情境模擬，非真實成本保證 |

## 5. 10x 情境

Design 沒有批准 production 擴容方案，因此此處只記錄已確認邊界在「資料量／使用頻率約 10x」時的壓力點與回退規則：

| 10x 壓力點 | 已確認的現行邊界 | 到達壓力點時可做的事 |
|---|---|---|
| Recognition 呼叫與 catalog 增長 | 單一本機 Agent、CPU-first、cold recognition ≤3,000 ms | 先量測；超標即回 Phase 1 檢討 model/index/architecture，不得自行降門檻或拆微服務 |
| eBay 查詢量與 quota | 單一官方 Browse adapter、bounded retry、429 不重試 | 由 access/quota readiness gate 判定；失敗不得改用 crawler |
| Continuous/background scan | PoC 只允許 trusted manual click，一次一個 request | 10x 自動掃描屬新產品能力，須回 Phase 0/1 規格化 polling、成本與風險 |
| Golden dataset／catalog 增長 | rights、lineage split、checksum、retention、controlled pointer | 先通過 data governance 與 leakage gates；未授權 frame 不得入 repo |
| 多使用者／遠端部署 | 只綁 `127.0.0.1`，無 tenant/production auth | 不在本 ADR 延伸；須另立 architecture/security decision |

現有規格下的 10x 策略是「量測後回到規格／架構閘門」，不是預先加入 Redis、MCP、Spring Boot、GPU、serverless 或 microservice。

## 6. 最可能失敗點與阻擋條件

以下項目直接取自 design §14 與 tasks 的 Build preconditions；尚無 evidence，不宣稱已通過：

1. **Recognition artifact 不可合法或安全使用**：OpenCLIP code、指定 weights、reference catalog 的 license、immutable revision、digest 或序列化格式未通過。
2. **CPU cold latency 超標**：recognition 無法落在 3,000 ms，導致整體 `<10s` 不可行。
3. **eBay production readiness 不成立**：credential、environment／marketplace、`search_by_image` access 或 quota 不可用。
4. **Frame ROI 無法可靠證明**：direct canvas／`tabCapture` 在 DPR、zoom、letterbox、fullscreen、video switch 等情境無法 fail closed。
5. **Loopback pairing 防護不足**：Origin、Host、pairing/session 無法抵禦 local CSRF、DNS rebinding、spoof、replay 或 brute force。
6. **Golden data 不具權利或發生 leakage**：缺少 license/consent、不可逆 redaction、connected-component split、dedupe 或刪除策略。

任一阻擋性 precondition FAIL，必須停止相依 Build task並回 Phase 1；不得改用 crawler、降低 quality/latency 門檻或杜撰 evidence。

## 7. G1 狀態

- Requirements：**Confirmed**。
- Design：**Confirmed**；Architect **APPROVE**；Security **APPROVE**。
- Decisions record：**已建立**。
- Tasks：**Confirmed — 2026-06-29**。

Requirements、design、tasks 已逐份確認，design 已取得 architect/security 雙簽，且本決策紀錄已建立，因此 **G1：PASS**。Phase 2 可依已確認依賴從 Task 1 開始；Task 1 尚未執行，Task 1–7 的 Build preconditions 也尚無通過 evidence，Task 8 之後仍未解鎖。
