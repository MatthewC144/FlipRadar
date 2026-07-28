# FlipRadar Production-Oriented Portfolio Project PRD

**文件版本：** v1.0  
**文件狀態：** Engineering Planning Baseline  
**產品階段：** Portfolio-grade MVP / Production-oriented Technical Project  
**主要讀者：** Backend Engineer、AI Engineer、Frontend Engineer、System Architect、QA Engineer  
**最後更新：** 2026-07-28

---

# 1. 文件目的

本文件用於重新定義 FlipRadar 下一階段的產品與工程方向。

FlipRadar 暫時不以完整商業 SaaS 上線為主要目標，而是作為一個具備真實產品情境、AI Agent、System Design、資料品質控制、非同步工作流程與 production thinking 的高品質履歷專案。

專案不能只展示：

- 串接 AI API；
- 顯示辨識結果；
- 查詢商品價格；
- 建立簡單 Chrome Extension。

專案應能證明團隊具備以下能力：

1. 將模糊的 AI 產品需求轉化為可實作的 domain model。
2. 設計具備狀態、工具調用與決策邏輯的 AI Agent workflow。
3. 將 probabilistic AI output 與 deterministic business logic 分離。
4. 處理第三方資料錯誤、延遲、timeout 與 partial failure。
5. 建立可重複的 AI eval、domain regression test 與 observability。
6. 設計一套能從 local MVP 合理演進到 hosted production system 的架構。
7. 清楚說明哪些 production concerns 已實作，哪些透過 interface、RFC 或 reference implementation 預留。

---

# 2. Product Vision

FlipRadar 是一個面向直播收藏品拍賣場景的即時決策輔助工具。

使用者在 Whatnot 直播中看到商品後，可以透過 Chrome Extension 擷取目前直播畫面。系統會辨識商品、建立結構化商品身份、查詢市場價格證據、排除不相關 comparable listings，並計算可解釋的估值與建議最高出價。

核心流程：

```text
Manual frame capture
→ visual candidate retrieval
→ structured product identity
→ active asking estimate
→ sold evidence verification
→ evidence relevance filtering
→ deterministic valuation
→ risk and confidence display
→ user confirmation or correction
```

FlipRadar 是 decision-support product，而不是 transaction automation product。

系統不得：

- 自動出價；
- 自動下單；
- 自動操作 Whatnot 交易流程；
- 將 AI 生成價格直接視為市場真值；
- 將 active asking price 偽裝成 sold market value。

---

# 3. Project Success Definition

本專案成功與否，不以是否擁有完整帳號、付費、Kubernetes 或大量使用者作為主要標準。

專案成功需滿足以下條件：

## 3.1 核心能力真實落地

以下模組必須存在實際程式碼、測試與可展示流程：

- Structured Product Identity
- AI Agent orchestration
- Evidence relevance pipeline
- Active-first / sold-late progressive workflow
- Deterministic valuation engine
- Candidate correction
- Diagnostics and observability
- Domain-specific evals

## 3.2 Production concern 有清楚邊界

以下能力不一定需要完整商業化實作，但必須具備：

- interface；
- architecture decision；
- failure strategy；
- data model；
- reference implementation 或 RFC。

包括：

- hosted backend evolution；
- job queue；
- authentication boundary；
- multi-tenant data model；
- PostgreSQL migration path；
- provider circuit breaker；
- usage metering；
- security threat model。

## 3.3 系統可被工程師解釋

任何重要輸出都應能回答：

- 系統為什麼辨識成這個商品？
- 哪些欄位確定，哪些欄位不確定？
- 使用了哪些搜尋 query？
- 哪些 listing 被接受？
- 哪些 listing 被拒絕？
- 拒絕原因是什麼？
- 最終估值使用了哪些 evidence？
- 最大出價如何計算？
- 哪個 provider 失敗？
- 系統如何降級？

---

# 4. Current System Baseline

目前 FlipRadar 已具備以下技術基礎：

## 4.1 Frontend

- Chrome Manifest V3
- TypeScript
- Vite
- Vitest
- Content Script
- Background Service Worker
- Shadow DOM UI
- Whatnot livestream frame capture
- Sync scan
- Async scan
- Progress polling

Extension 目前透過 service worker 將 frame 傳送至本地 FastAPI Agent。

## 4.2 Backend

- Python 3.12
- FastAPI
- Pydantic
- HTTPX
- LangGraph
- SQLite
- Provider adapters
- ScanService orchestration
- Sync / async scan path
- Late sold refresh
- Recognition and comp cache

## 4.3 Providers

Recognition adapters：

- Serper Google Lens
- SerpApi Google Lens
- PicImageSearch
- Deterministic demo adapter

Active pricing：

- Serper Shopping
- SerpApi Google Shopping

Sold pricing：

- Apify sold listing adapters

Verification：

- Deterministic verifier
- OpenAI-compatible verifier abstraction
- Identity normalizer
- Evidence relevance verifier

## 4.4 Contracts

- JSON Schema 作為 contract source of truth
- Generated TypeScript contracts
- Generated Python contracts
- Contract drift check

## 4.5 Existing Engineering Strengths

目前值得保留的設計包括：

- Chrome Extension 與 Agent 分離；
- provider abstraction；
- active asking 與 sold transaction 語義分離；
- deterministic valuation；
- fast result 與 late sold refresh；
- diagnostics；
- SQLite persistence；
- contract-first API；
- domain-specific eval command。

---

# 5. Primary Product and Engineering Problems

## 5.1 Recognition Result 尚未成為正式 Product Identity

目前視覺搜尋 provider 通常回傳：

- title；
- image；
- source URL；
- provider confidence；
- candidate list。

但 retrieval candidate 不等於正確商品身份。

例如 Hot Wheels 商品價格可能受到以下因素顯著影響：

- casting；
- release year；
- series；
- color；
- wheel variant；
- Treasure Hunt；
- Super Treasure Hunt；
- mainline 或 premium；
- carded 或 loose；
- region exclusive；
- condition。

若系統只依賴 candidate title 查價，會導致：

- query 過於寬泛；
- 錯誤 listing 混入；
- 高價 variant 與一般 variant 混用；
- valuation 失真。

## 5.2 Sold Evidence 可能有資料但語義錯誤

目前最主要的產品風險不是 provider 沒有資料，而是 provider 返回看似合理、實際上不相干的資料。

常見錯誤包括：

- 錯誤 casting；
- 類似車名；
- 不同年份；
- 不同 color；
- Treasure Hunt 與 mainline 混用；
- loose 與 carded 混用；
- multi-item lot；
- custom repaint；
- damaged packaging；
- listing title keyword stuffing；
- 極端 outlier。

錯誤 evidence 若進入 valuation，會直接污染最終 max bid。

## 5.3 AI Agent 責任不夠明確

專案雖然使用 LangGraph，但必須避免變成：

```text
一連串普通函式
+ LangGraph wrapper
= AI Agent
```

Agent 必須具備：

- 狀態；
- routing；
- conditional execution；
- tool selection；
- retry / fallback；
- non-blocking refinement；
- user confirmation decision。

同時，Agent 不應擁有最終 financial arithmetic。

## 5.4 User Correction Loop 不完整

目前系統可能直接使用第一候選查價。

正式 decision-support workflow 應允許：

- 確認候選；
- 選擇其他候選；
- 修改 identity；
- 修改 query；
- 排除錯誤 evidence；
- 重新估價。

若缺少 user correction，系統無法：

- 降低錯誤估價；
- 收集高品質 feedback；
- 建立未來 eval dataset；
- 展示 human-in-the-loop AI design。

## 5.5 Workflow State 尚未完全正式化

目前已有 fast pricing、late sold refresh、degraded result 和 sequence handling，但狀態邏輯仍可能散落於 service conditionals。

需要正式定義：

- state；
- allowed transition；
- terminal state；
- retryable state；
- cancellation；
- stale progress；
- late response；
- repricing condition。

## 5.6 Diagnostics 尚未完全轉化為 Observability Model

目前 diagnostics 已包含大量 provider、candidate、query、evidence 與 timing 資訊。

但仍需進一步統一為：

- scan trace；
- structured event；
- stage metrics；
- provider metrics；
- AI quality metrics；
- support-ready debug report。

---

# 6. Product Principles

所有後續工程決策必須遵守以下原則。

## 6.1 Evidence First

系統輸出必須基於可追溯 evidence。

不得只顯示 AI 推論結果而不顯示來源。

## 6.2 Human in the Loop

低信心或高影響 identity 欄位不確定時，應允許或要求使用者確認。

## 6.3 AI Handles Ambiguity

AI 適合處理：

- identity extraction；
- candidate reranking；
- query refinement；
- evidence relevance；
- risk explanation。

## 6.4 Deterministic Logic Handles Money

以下邏輯必須 deterministic：

- fee；
- shipping；
- tax；
- target profit；
- price interval；
- uncertainty buffer；
- maximum bid。

## 6.5 Fast Value Before Complete Value

第一個可用估值不應等待：

- slow sold provider；
- optional verifier；
- deep evidence reasoning。

## 6.6 Partial Failure Must Preserve Value

Sold provider 失敗時：

- 保留 recognition；
- 保留 active asking estimate；
- 顯示 degraded state；
- 不應整個 scan failure。

## 6.7 Explain Uncertainty

系統必須區分：

- provider raw score；
- identity confidence；
- evidence confidence；
- valuation confidence。

不得用單一百分比包裝所有不確定性。

## 6.8 Build Boundaries Before Infrastructure

在沒有真實規模需求前：

- 不導入 Kubernetes；
- 不拆微服務；
- 不導入 Kafka；
- 不建立 multi-region。

應優先建立可替換 interface。

---

# 7. Required Scope

以下為本階段必須完成的內容。

---

# 8. Requirement 1 — Structured Product Identity

## 8.1 Goal

將 recognition candidate 轉化為正式、結構化、可修正的 domain identity。

## 8.2 Required Data Model

建立 `ProductIdentity`：

```text
ProductIdentity
- category
- brand
- product_family
- casting
- model_name
- release_year
- series
- subseries
- color
- finish
- wheel_variant
- rarity_variant
- packaging
- condition
- region
- retailer_exclusive
- identifiers
- source_candidate_ids
- field_confidence
- uncertain_fields
- normalization_provider
- identity_version
```

## 8.3 Example

```json
{
  "category": "diecast",
  "brand": "Hot Wheels",
  "casting": "Custom '62 Chevy",
  "release_year": 2023,
  "series": "HW Hot Trucks",
  "color": "Pink",
  "rarity_variant": "Mainline",
  "packaging": "Carded",
  "field_confidence": {
    "brand": 0.99,
    "casting": 0.88,
    "release_year": 0.46,
    "color": 0.92,
    "rarity_variant": 0.58
  },
  "uncertain_fields": [
    "release_year",
    "rarity_variant"
  ],
  "identity_version": "hotwheels-identity-v1"
}
```

## 8.4 Functional Requirements

- Recognition provider output 必須轉換為 ProductIdentity。
- Identity normalizer 必須支援 deterministic 和 AI provider。
- 必須保存 original candidate。
- 必須保存 normalized identity。
- 必須記錄 normalization provider。
- 必須記錄 fallback reason。
- 必須記錄 uncertain fields。
- Query builder 必須使用 ProductIdentity，而不是 raw candidate title。
- Evidence verifier 必須使用 ProductIdentity anchors。

## 8.5 Acceptance Criteria

- 所有 scan 都能產生 ProductIdentity 或清楚的 identity failure。
- Identity normalization 有 unit tests。
- 至少建立 30 筆 Hot Wheels identity fixtures。
- Fixture 覆蓋年份、顏色、Treasure Hunt、mainline、premium、carded、loose。
- UI 能顯示 identity summary 和 uncertain fields。
- 使用者可以修改至少 casting、year、color、rarity variant。

---

# 9. Requirement 2 — Canonical Pricing Query Plan

## 9.1 Goal

從 ProductIdentity 產生一組可解釋的 pricing query，而不是單一寬泛 keyword。

## 9.2 Query Plan Model

```text
PricingQueryPlan
- primary_query
- fallback_queries
- required_anchors
- optional_anchors
- excluded_terms
- packaging_filter
- condition_filter
- variant_filter
- query_version
```

## 9.3 Example

```json
{
  "primary_query": "Hot Wheels Custom '62 Chevy pink 2023",
  "fallback_queries": [
    "Hot Wheels Custom 62 Chevy pink",
    "Hot Wheels Custom 62 Chevy 2023"
  ],
  "required_anchors": [
    "Custom '62 Chevy"
  ],
  "optional_anchors": [
    "Pink",
    "2023"
  ],
  "excluded_terms": [
    "lot",
    "custom",
    "repaint"
  ],
  "packaging_filter": "carded",
  "query_version": "hotwheels-query-v2"
}
```

## 9.4 Requirements

- 必須保留重要 identity anchors。
- 不得因 normalization 移除 casting 名稱。
- Query plan 必須被 diagnostics 記錄。
- Primary query 失敗時可使用 fallback query。
- Fallback query 不得無限制變寬。
- 必須測試 apostrophe、年份、系列名稱與 rarity keyword。

## 9.5 Acceptance Criteria

- 至少 30 筆 query builder fixtures。
- 每筆 fixture 包含 expected required anchors。
- Query generation deterministic。
- Query version 可追蹤。
- Diagnostics 可顯示 selected query 和 fallback reason。

---

# 10. Requirement 3 — Evidence Relevance Pipeline

## 10.1 Goal

避免錯誤 active 或 sold listing 影響 valuation。

## 10.2 Pipeline

```text
Raw provider response
→ provider normalization
→ schema validation
→ duplicate detection
→ quantity extraction
→ listing-type classification
→ condition normalization
→ identity relevance
→ variant compatibility
→ exclusion rules
→ outlier detection
→ accepted / rejected evidence
```

## 10.3 Evidence Decision Model

```text
EvidenceDecision
- evidence_id
- accepted
- relevance_score
- matched_anchors
- missing_anchors
- conflicting_fields
- rejection_reasons
- verifier_provider
- verifier_version
```

## 10.4 Required Rejection Reasons

至少支援：

```text
wrong_brand
wrong_casting
wrong_variant
wrong_year
wrong_color
wrong_rarity
wrong_packaging
wrong_condition
multi_item_lot
custom_or_repaint
parts_only
damaged_item
duplicate_listing
quantity_unknown
price_outlier
insufficient_identity_match
unsupported_currency
```

## 10.5 Deterministic and AI Responsibilities

Deterministic rules：

- lot detection；
- quantity detection；
- keyword exclusions；
- duplicate；
- price parsing；
- currency；
- known incompatible fields；
- basic identity anchors。

AI verifier：

- ambiguous title；
- subtle variant difference；
- semantic product match；
- uncertain packaging；
- risk explanation。

AI 不得繞過 deterministic hard rejection。

## 10.6 Eval Requirements

建立 evidence relevance dataset，每筆包含：

```text
product identity
listing title
listing metadata
expected accepted/rejected
expected reason
```

必須報告：

- precision；
- recall；
- false positive rate；
- false negative rate；
- accuracy by rejection reason；
- valuation contamination rate。

## 10.7 Acceptance Criteria

- 至少 100 筆 evidence fixtures。
- 必須包含真實 noisy provider examples。
- False accepted evidence 必須可被追蹤。
- Rejected evidence 不得進入 valuation。
- UI 或 diagnostics 可查看 rejection reason。
- Eval command 可在 CI 中執行。
- Live provider smoke test 不得成為 required CI。

---

# 11. Requirement 4 — Agent Workflow and Routing

## 11.1 Goal

將 LangGraph 使用在真正需要 state 和 routing 的位置。

## 11.2 Agent Responsibilities

Agent 負責：

- recognition candidate retrieval；
- candidate ranking；
- identity normalization；
- identity uncertainty evaluation；
- verifier routing；
- pricing query planning；
- active evidence retrieval；
- sold evidence retrieval；
- evidence verification；
- repricing trigger；
- risk explanation。

Agent 不負責：

- final financial arithmetic；
- fee calculation；
- automatic bid；
- automatic transaction；
- hidden evidence selection；
- untraceable price generation。

## 11.3 Required Routing Rules

至少支援：

```text
Top candidate margin 過低
→ run verifier or ask user

Rarity variant 不確定
→ require user confirmation

Active evidence available
→ return fast estimate

Sold provider configured
→ start late refresh

Sold evidence insufficient
→ preserve active estimate

Verifier materially changes identity
→ rebuild query and reprice

No usable candidate
→ stop pricing and request recapture
```

## 11.4 Agent Decision Record

每次 routing 應記錄：

```text
decision
reason
input state
selected tool
fallback
result
duration
```

## 11.5 Acceptance Criteria

- LangGraph workflow 有正式 diagram。
- 所有 conditional branch 有測試。
- Agent decision 可從 diagnostics 查看。
- AI verifier timeout 不得阻塞 fast estimate。
- Agent 不得直接輸出 max bid。

---

# 12. Requirement 5 — Progressive Scan State Machine

## 12.1 Goal

正式定義 async scan lifecycle。

## 12.2 States

```text
CREATED
FRAME_CAPTURED
RECOGNITION_RUNNING
IDENTITY_READY
NEEDS_USER_CONFIRMATION
FAST_PRICING_RUNNING
FAST_ESTIMATE_READY
SOLD_VERIFICATION_RUNNING
VERIFIED_ESTIMATE_READY
DEGRADED
FAILED
CANCELLED
EXPIRED
```

## 12.3 State Rules

### FAST_ESTIMATE_READY

- Active pricing 可用。
- Sold verification 尚未完成。
- 結果為 provisional。
- UI 必須標示 active asking proxy。

### VERIFIED_ESTIMATE_READY

- Sold evidence 已通過 relevance gate。
- Valuation 已更新。
- UI 顯示 sold evidence count。

### DEGRADED

至少有部分價值，但某個 stage 失敗。

例如：

- recognition 成功；
- active pricing 成功；
- sold provider timeout。

### FAILED

沒有可提供給使用者的結果。

## 12.4 Additional Requirements

- 每個 progress event 必須有 sequence。
- 舊 sequence 不得覆蓋新結果。
- Late sold result 不得覆蓋使用者已修改的 identity。
- Scan 支援 cancellation abstraction。
- Terminal state 不得被一般 progress 回退。
- Retry 必須定義可重試 stage。
- 同一 scan retry 不得重複建立不必要 provider cost。

## 12.5 Acceptance Criteria

- State transition table 文件化。
- Illegal transition 有測試。
- Out-of-order progress 有測試。
- Sold timeout 保留 active estimate。
- User correction 後舊 sold response 不得污染新結果。

---

# 13. Requirement 6 — Deterministic Valuation Engine

## 13.1 Goal

使用 deterministic、可重現、可審計的 pricing policy。

## 13.2 Pipeline

```text
Accepted evidence
→ quantity normalization
→ currency normalization
→ shipping normalization
→ condition adjustment
→ duplicate removal
→ outlier handling
→ evidence weighting
→ price interval
→ fees
→ target profit
→ uncertainty buffer
→ maximum bid
```

## 13.3 Required Inputs

```text
accepted evidence
evidence kind
identity confidence
condition
contemplated bid
seller fee
inbound shipping
outbound shipping
purchase tax
target profit fixed
target profit rate
uncertainty buffer
```

## 13.4 Required Output

```text
ValuationResult
- evidence_kind
- lower
- center
- upper
- sample_count
- overall_confidence
- estimated_net_profit
- maximum_bid
- effective_parameters
- policy_version
- calculation_trace
- warning_codes
```

## 13.5 Policy Rules

- Sold transaction 優先於 active listing。
- Active asking 只能產生 proxy valuation。
- Relevant sold evidence 不足時，不得顯示 sold-verified value。
- AI 不得修改 arithmetic。
- 每次 policy 變更必須更新 version。
- Valuation 必須可從 input evidence 完整重建。

## 13.6 Acceptance Criteria

- Valuation 有完整 unit test。
- Edge cases 包括 empty evidence、outlier、single comp、multi-item quantity。
- 相同 input 必須產生相同 output。
- Calculation trace 可被 diagnostics 顯示。
- Rejected evidence 不得出現在 valuation input IDs。

---

# 14. Requirement 7 — User Confirmation and Correction

## 14.1 Goal

建立 human-in-the-loop product flow。

## 14.2 Required UI Actions

- Confirm candidate
- Select another candidate
- Edit product identity
- Edit search keyword
- Reject one evidence item
- Re-run pricing
- Recapture frame

## 14.3 Confirmation Trigger

以下情況應提示確認：

- top candidate margin 低；
- casting confidence 低；
- rarity variant 不確定；
- release year 不確定；
- active 與 sold price 差異過大；
- evidence 數量不足；
- 多個候選會產生顯著不同估值。

## 14.4 Feedback Data

保存：

```text
original candidate
selected candidate
original identity
corrected identity
original query
corrected query
rejected evidence
correction reason
valuation before correction
valuation after correction
```

## 14.5 Acceptance Criteria

- 使用者可以選擇其他 candidate。
- 修改 identity 後會重新建立 pricing query。
- 舊 async result 不得覆蓋新 identity。
- Correction 可保存至 SQLite。
- 至少有 workflow test 驗證 repricing。

---

# 15. Requirement 8 — Diagnostics and Observability

## 15.1 Goal

讓每次 scan 可觀察、可重現、可 debug。

## 15.2 Scan Trace

每次 scan 產生：

```text
scan_id
trace_id
execution_mode
extension_version
agent_version
workflow_version
identity_version
query_version
valuation_policy_version
```

## 15.3 Stage Event

```text
stage
provider
started_at
completed_at
duration_ms
status
result_count
cache_state
retry_count
fallback_reason
error_code
```

## 15.4 Quality Metrics

至少可計算：

- P50/P95 fast estimate latency
- Recognition candidate availability
- Identity normalization failure rate
- Active pricing availability
- Sold refresh completion rate
- Evidence acceptance ratio
- Degraded scan rate
- Cache hit rate
- Candidate correction rate
- Valuation change after correction

## 15.5 Diagnostics UI

主 decision panel 不應顯示大量技術資訊。

應提供：

```text
Technical details
Copy diagnostics
```

Copy payload 包含：

- trace ID；
- candidate；
- normalized identity；
- query；
- provider；
- timing；
- accepted/rejected counts；
- warning；
- error；
- valuation version。

## 15.6 Acceptance Criteria

- 每個 scan 都有 trace ID。
- Diagnostics 不得包含 API key。
- Provider payload logging 預設關閉。
- Debug data 有大小上限。
- 至少建立一個 local diagnostics report。
- Metrics 可從 test fixture 或 local scan 聚合。

---

# 16. Requirement 9 — Testing Strategy

## 16.1 Unit Tests

必須覆蓋：

- ProductIdentity normalization
- Canonical query builder
- Evidence exclusion rules
- Quantity parsing
- Currency parsing
- Condition normalization
- Outlier handling
- Valuation arithmetic
- State transitions
- Cache key generation

## 16.2 Workflow Tests

至少包含：

1. Recognition success + active success
2. Recognition low confidence
3. No usable candidate
4. Active failure + sold success
5. Active success + sold timeout
6. Verifier changes identity
7. User correction triggers repricing
8. Stale progress ignored
9. Rejected evidence does not enter valuation
10. Cache stale result + background refresh

## 16.3 Contract Tests

- JSON Schema generation
- TypeScript/Python parity
- Contract drift
- Additive compatibility
- Serialized scan fixture

## 16.4 AI Eval

- identity normalization eval
- evidence relevance eval
- risk explanation fixture
- deterministic baseline vs AI verifier comparison

## 16.5 Browser E2E

至少建立一條完整 E2E：

```text
mock Whatnot video
→ capture frame
→ send async scan
→ show candidate
→ show active estimate
→ receive sold refresh
→ update verified result
```

## 16.6 CI Requirements

Pull Request CI 至少執行：

```text
contracts check
TypeScript typecheck
Extension unit test
Extension build
Agent unit test
Domain eval regression
Browser E2E smoke
```

Live provider smoke：

- manual 或 scheduled；
- 不阻擋一般 PR；
- 避免 API cost 和 flaky dependency。

---

# 17. Recommended Minimal Production-Oriented Scope

以下應有最小實作，但不要求完整商業化。

---

# 18. Queue Abstraction

定義：

```python
class ScanJobQueue(Protocol):
    def enqueue_scan(...)
    def enqueue_sold_refresh(...)
    def cancel(...)
    def status(...)
```

目前可使用：

- FastAPI BackgroundTasks；
- in-process executor；
- SQLite-backed job state。

Production evolution：

- Redis queue；
- Celery；
- SQS；
- Cloud Tasks。

Acceptance：

- ScanService 不直接依賴特定 queue implementation。
- Queue interface 有 fake implementation。
- Cancellation 有 interface，即使 provider 不一定立即停止。

---

# 19. Repository Abstraction

定義：

```text
ScanRepository
JobRepository
EvidenceRepository
ValuationRepository
FeedbackRepository
```

目前 implementation：

- SQLite。

Future implementation：

- PostgreSQL。

Acceptance：

- Domain/application layer 不直接使用 SQLite SQL。
- Repository 有 interface 和 integration test。
- 文件說明 SQLite → PostgreSQL migration。

---

# 20. Hosted Architecture RFC

需要建立一份 RFC，說明：

## Current

```text
Chrome Extension
→ Local FastAPI Agent
→ SQLite
→ Third-party providers
```

## Future

```text
Chrome Extension
→ HTTPS API
→ Auth
→ Scan API
→ Job Queue
→ Worker
→ PostgreSQL
→ Object Storage
→ Third-party providers
```

RFC 必須說明：

- 為什麼目前 local-first；
- 哪些 interface 可以保留；
- 哪些 component 必須替換；
- 如何支援 horizontal scaling；
- frame 如何改成 signed URL；
- progress 如何改成 SSE/WebSocket/polling；
- user/tenant boundary；
- provider rate limiting；
- secrets management；
- estimated cost drivers。

不要求實際部署完整 hosted system。

---

# 21. Authentication Boundary

本階段不要求完整 OAuth。

需要：

- auth middleware interface；
- current local token implementation；
- future bearer token design；
- request context 中預留 user_id；
- scan ownership check interface；
- cross-user access test fixture。

Future design：

- OAuth + PKCE；
- short-lived access token；
- refresh token；
- device registration。

---

# 22. Provider Reliability

## Required Minimal Features

- timeout；
- bounded retry；
- retry backoff；
- fallback provider；
- provider health state；
- requested/effective provider；
- fallback reason；
- circuit-breaker-like temporary disable。

不要求 distributed circuit breaker。

Acceptance：

- Timeout 不得無限制等待。
- Retry 不得重複超過設定次數。
- Provider failure 可產生 degraded result。
- Diagnostics 顯示 fallback。
- 有 provider failure workflow tests。

---

# 23. Cache Strategy

現有 recognition cache 和 comp cache 應保留。

必須文件化：

- cache key；
- TTL；
- stale-while-revalidate；
- cache provenance；
- invalidation；
- stale warning；
- provider version impact。

不要求 Redis。

Acceptance：

- Cache hit/miss/stale 可觀察。
- Cache 不得混淆 active 與 sold evidence。
- ProductIdentity 或 query 變更時 cache key 必須不同。

---

# 24. Security Threat Model

本階段不要求 SOC 2 或正式 penetration test。

必須建立 threat model，至少包含：

- provider secret leakage；
- malicious frame upload；
- oversized image；
- image decompression bomb；
- SSRF；
- prompt injection through listing title；
- public frame URL leakage；
- debug log secret leakage；
- replay request；
- cross-user access；
- provider response poisoning。

## Required Implemented Controls

- frame byte size limit；
- MIME validation；
- decoded image dimension limit；
- short-lived frame token；
- origin validation；
- host validation；
- session authentication；
- API key redaction；
- bounded debug logging；
- frame cleanup；
- no automatic transaction endpoint。

---

# 25. Usage and Cost Model

不要求 Stripe。

需要建立 usage ledger model：

```text
scan_id
provider
request_type
request_count
estimated_cost
cache_hit
duration
timestamp
```

目標：

- 能估算每次 scan 成本；
- 能比較 provider；
- 能說明 future pricing plan；
- 能分析 cache 節省的成本。

Acceptance：

- 每次 provider call 可選擇記錄 usage。
- 建立簡單 cost report。
- 不需要真實收費。

---

# 26. Out of Scope

以下項目暫時不做：

- Stripe billing
- 完整 OAuth UI
- Email verification
- Password reset
- MFA
- Kubernetes
- Kafka
- Microservices
- Multi-region deployment
- 99.99% SLA
- Full admin dashboard
- SOC 2
- Formal penetration test
- Multiple collectible categories
- Custom-trained vision model
- Automatic bidding
- Automatic checkout
- Inventory management
- Seller automation
- Full mobile application

---

# 27. UX Requirements

## 27.1 Main Decision Region

主畫面只顯示：

```text
Product identity
Current contemplated bid
Quick or verified market value
Suggested maximum bid
Potential net profit
Confidence level
Primary risk
```

## 27.2 Estimate Types

### Quick Estimate

```text
Quick estimate
Based on active seller asking prices
Sold verification in progress
```

### Verified Estimate

```text
Sold-price verified
Based on accepted completed sales
```

### Uncertain Estimate

```text
Low-confidence estimate
Confirm the product identity before bidding
```

## 27.3 Evidence Panel

Expandable sections：

- Active Listings
- Sold Transactions
- Rejected Comparisons

每筆 rejected evidence 顯示簡短原因。

## 27.4 Candidate Panel

顯示：

- Top candidate
- Alternative candidates
- Match level
- Uncertain fields
- Confirm
- Change
- Edit identity

## 27.5 Diagnostics

放在 collapsed technical section，不應干擾主 decision flow。

---

# 28. Engineering Architecture Principles

## 28.1 Modular Monolith

目前保持：

```text
apps/extension
services/agent
packages/contracts
```

Agent 內部模組化：

```text
api/
application/
domain/
infrastructure/
evals/
```

不拆微服務。

## 28.2 Ports and Adapters

必須保留：

```text
RecognitionPort
IdentityNormalizerPort
CandidateVerificationPort
CompProviderPort
EvidenceRelevanceVerifierPort
JobQueuePort
RepositoryPort
```

## 28.3 Composition Root

目前 provider selection 和 app bootstrap 邏輯較集中。

應逐步拆分：

```text
bootstrap/settings.py
bootstrap/providers.py
bootstrap/storage.py
bootstrap/application.py
```

避免 `create_app()` 持續膨脹。

## 28.4 Contract First

跨 Extension / Agent 邊界的資料：

- 先更新 JSON Schema；
- 再 generate TS/Python；
- 再修改 implementation。

## 28.5 Version Everything Important

至少版本化：

- workflow；
- identity；
- query；
- evidence verifier；
- valuation policy；
- contract；
- extension；
- agent。

---

# 29. Priority Plan

## P0 — Core Technical Depth

必須先完成：

1. ProductIdentity schema
2. Field-level confidence
3. Canonical PricingQueryPlan
4. EvidenceDecision schema
5. Evidence relevance pipeline
6. Evidence eval dataset
7. Formal scan state machine
8. Deterministic valuation trace
9. Candidate correction flow
10. Repricing after correction

## P1 — Production-Oriented Engineering

P0 完成後執行：

11. Structured scan trace
12. Provider timeout/retry/fallback
13. Queue abstraction
14. Repository abstraction
15. Cache policy documentation
16. Security threat model
17. Docker environment
18. CI pipeline
19. Browser E2E
20. Usage/cost ledger

## P2 — System Design Demonstration

最後完成：

21. Hosted architecture RFC
22. Multi-tenant schema design
23. Authentication RFC
24. Scaling analysis
25. Failure mode document
26. Architecture decision records
27. Portfolio README deep dives
28. Demo video and technical walkthrough

---

# 30. Recommended Deep Dive Documents

專案最終至少應包含四份 deep dive。

## Deep Dive 1

**From Visual Retrieval to Structured Product Identity**

內容：

- Lens output 問題；
- candidate retrieval；
- field extraction；
- confidence；
- uncertainty；
- user correction；
- query generation。

## Deep Dive 2

**Preventing Noisy Marketplace Listings from Polluting Valuation**

內容：

- noisy sold data；
- deterministic gate；
- AI verifier；
- accepted/rejected evidence；
- precision/recall；
- contamination tests。

## Deep Dive 3

**Designing an Active-First, Sold-Late Agent Workflow**

內容：

- latency constraint；
- fast path；
- slow path；
- state machine；
- partial failure；
- stale progress；
- cancellation；
- late result merge。

## Deep Dive 4

**Keeping AI Out of Final Pricing Arithmetic**

內容：

- AI responsibility；
- deterministic valuation；
- policy versioning；
- evidence trace；
- uncertainty buffer；
- reproducibility。

---

# 31. Deliverables

工程完成後應交付：

## Code

- ProductIdentity implementation
- PricingQueryPlan implementation
- Evidence relevance pipeline
- Agent routing
- State machine
- Valuation policy
- Correction workflow
- Diagnostics
- Queue interface
- Repository interface
- Tests and evals

## Documentation

- Updated README
- System architecture
- Agent workflow diagram
- State machine diagram
- Hosted architecture RFC
- Threat model
- Failure mode analysis
- Eval methodology
- Valuation policy document
- Architecture decision records

## Demo

至少展示：

1. 正確辨識與 active estimate
2. Sold result late refresh
3. Noisy sold comp 被拒絕
4. Low-confidence candidate correction
5. Correction 後重新查價
6. Sold provider timeout graceful degradation
7. Diagnostics report
8. Eval result

---

# 32. Definition of Done

本階段只有在以下條件全部滿足時才視為完成：

- ProductIdentity 不再只是 title string。
- Query builder 使用結構化 identity。
- Evidence 有 accepted/rejected decision。
- Rejected evidence 不會進入 valuation。
- Agent 有實際 routing decision。
- Fast estimate 不等待 optional verifier。
- Sold failure 保留 active result。
- User correction 可觸發 repricing。
- Valuation deterministic 且可重現。
- 每次 valuation 有 policy version。
- 每次 scan 有 trace ID。
- Domain eval 可重複執行。
- 至少有一條 browser E2E。
- CI 自動執行核心 tests。
- Hosted production evolution 有 RFC。
- Security 有 threat model。
- README 能清楚解釋 trade-offs，而非只列技術名稱。

---

# 33. Final Engineering Direction

FlipRadar 不需要透過大量 infrastructure 證明自己不是 toy project。

真正需要證明的是：

- 系統能處理 AI 不確定性；
- 系統能區分 retrieval 與 truth；
- 系統能控制錯誤 evidence；
- 系統能在 slow provider 和 partial failure 下保留使用價值；
- 系統能將 AI reasoning 與 deterministic valuation 分離；
- 系統能被測試、觀察與重現；
- 系統有清楚的 production evolution path。

最終工程原則：

> 實作最能證明核心技術風險的部分，為未來 production 建立乾淨邊界，並推遲與核心技術價值無關的營運複雜度。

此專案應被定位為：

> A production-oriented AI decision-support system implemented as a portfolio-grade modular MVP, with real agent orchestration, domain-specific evaluation, progressive system design, deterministic financial guardrails, and a documented path to hosted production.
