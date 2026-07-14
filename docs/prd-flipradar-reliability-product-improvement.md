# FlipRadar Reliability、Product Experience & Engineering Improvement PRD

## 產品可靠性、使用者體驗與工程架構改善需求文件

| 項目 | 內容 |
|---|---|
| 文件版本 | v1.1 |
| 文件狀態 | Draft |
| 專案 | FlipRadar |
| Repository | `MatthewC144/flipradar` |
| 核心平台 | Whatnot Chrome Extension |
| 核心品類 | Carded Hot Wheels |
| 核心決策 | 低辨識信心時仍可進行價格檢索；Verifier 不得阻塞第一個可用估值 |

---

## 1. 背景

FlipRadar 是一個運行於 Whatnot 直播頁面的 Chrome Extension。使用者可擷取直播畫面，系統透過商品辨識、價格資料檢索與估值流程，提供商品候選、市場行情、預估淨利及建議最高出價。

目前專案已具備 Chrome Extension、FastAPI 本機 Agent、LangGraph workflow、多個 recognition/price providers、candidate verifier、progressive scan、cache、SQLite persistence、history 與共用 contracts。

隨著功能快速增加，目前主要風險已從「缺少功能」轉變為：

- 同一 Scan 在不同 API 路徑可能產生不一致結果。
- 商品身分與市場價格 evidence 的匹配仍不夠可靠。
- Confidence 缺乏正式校準與一致語義。
- Provider fallback 缺乏透明度。
- Verifier 可能拉長直播決策所需時間。
- UI 資訊層級偏向工程診斷，而不是使用者決策。
- Backend、workflow 與 Extension 核心程式逐漸集中於大型檔案。
- Background job、測試、CI 與技術債治理仍不足。

本 PRD 的目的不是大量增加 provider，而是提升結果一致性、證據可信度、首次結果速度、使用者決策效率與工程可維護性。

---

## 2. 產品定位與原則

### 2.1 一句話定位

FlipRadar 是 Whatnot 直播拍賣中的即時決策輔助工具，透過直播畫面辨識商品、取得市場價格並計算建議最高出價，幫助收藏家與轉售買家在有限時間內做出更有依據的決定。

### 2.2 核心原則

1. **首次結果速度優先**：第一個可用價格結果不得等待額外 AI verifier。
2. **低信心不等於無結果**：只要有可用候選，系統仍可進行 price retrieval。
3. **Verifier 是 refinement，不是 gate**：Verifier 為選擇性、非阻塞、可超時放棄的背景流程。
4. **Evidence-first**：估值必須由標準化且可追溯的市場 evidence 驅動。
5. **Human in the loop**：使用者可切換、修正候選並重新估價。
6. **誠實呈現不確定性**：不得將 active listing 描述為成交價，也不得隱藏 provider fallback。
7. **決策輔助而非交易代理**：不自動出價、不自動下單。

---

## 3. 核心問題

### 3.1 Sync/Async Scan 行為不一致

同步與非同步 API route 可能使用不同 verifier、routing configuration 或 dependency composition，造成相同圖片產生不同候選、價格或最高出價。

### 3.2 Verifier 阻塞首次價格結果

目前低 confidence 候選若進入 verifier，再進行 comps retrieval，會直接增加首次結果延遲。直播拍賣的決策窗口通常只有數秒，因此 verifier 不應位於 recognition 與首次 pricing 之間。

### 3.3 Confidence 缺乏一致語義

Recognition confidence、verifier confidence 與 valuation confidence 來源不同，不能直接比較，也未經正式 calibration。

### 3.4 Provider fallback 不透明

使用者要求 OpenAI verifier，但因缺少 API key、timeout 或 invalid response 改用 deterministic verifier 時，系統不得 silent fallback。

### 3.5 商品身分與市場 Evidence 匹配不足

Hot Wheels 同一 casting 可能有年份、系列、配色、Mainline、Premium、Treasure Hunt、Super Treasure Hunt、長短卡、loose/carded 等差異。僅依搜尋標題或視覺相似度容易污染估值。

### 3.6 Active 與 Sold 資料對使用者不夠直覺

內部 enum 不應直接作為主要 UI 文案。使用者需要清楚知道有多少實際成交與目前刊登資料。

### 3.7 估值缺乏完整拆解

使用者需要理解 resale value、平台費用、運費、風險準備、目標利潤如何形成 max bid。

### 3.8 核心模組責任過度集中

`create_app()`、LangGraph workflow 與 Extension `main.ts` 同時承擔過多 configuration、provider、state、UI 與 orchestration 責任。

### 3.9 BackgroundTasks 與 In-memory Store 可靠性不足

目前缺少完整 queue、concurrency、cancellation、retry、restart recovery、TTL 與最大容量限制。

### 3.10 Frame Staging 安全政策不足

透過 public URL 暫存直播 frame 時，需要明確的高熵 token、短 TTL、讀取次數、刪除與容量政策。

### 3.11 缺少正式 CI、E2E 與 AI evaluation

現有測試仍偏向字串與單元行為，缺少 sync/async parity、race condition、restart recovery、provider matrix 與 golden dataset。

---

## 4. 專案目標

- **G1：首次可用估值不被 Verifier 阻塞。**
- **G2：同步與非同步 Scan 共用相同 ScanService。**
- **G3：建立 Fast Estimate → Optional Background Verification → Optional Repricing 流程。**
- **G4：每筆市場 evidence 具備 identity match 與 inclusion reason。**
- **G5：建立可校準的 recognition、verification 與 valuation 指標。**
- **G6：主要 UI 優先展示商品、價格、最高出價與風險。**
- **G7：建立可靠 job lifecycle、retention、CI 與版本協商。**

---

## 5. 非目標

本 PRD 不包含：

- 低 confidence 時停止 price retrieval。
- 強制等待 verifier 完成後才顯示估值。
- 自動出價或自動下單。
- 大量新增 price provider。
- 導入 Kafka、Kubernetes 或複雜微服務。
- Firefox、Safari 或行動 App。
- 完整庫存與自動上架功能。

---

## 6. 核心產品決策：Non-blocking Verifier

### 6.1 新的 Scan 主流程

```text
Frame capture
→ Recognition / Lens candidates
→ Local candidate normalization and clustering
→ Fast comp retrieval
→ Fast valuation
→ Return Fast Estimate to UI
→ Decide whether background verification is valuable
   ├─ No: complete
   └─ Yes: run verifier asynchronously with short timeout
       ├─ Same identity: update verification status only
       ├─ Changed material identity: rerun comps and valuation
       └─ Timeout/failure: preserve Fast Estimate and show degraded verification
```

### 6.2 Fast Estimate

Fast Estimate 是第一次可用的市場結果，必須：

- 不等待 verifier。
- 以 Lens Top-1、candidate cluster 或共同 casting 建立查價 query。
- 明確標示為基於 visual search candidates。
- 保留 identity confidence、candidate alternatives 與主要風險。
- 在 verifier timeout 或 failure 時仍保持可用。

### 6.3 Background Verification

Verifier 必須：

- 在 Fast Estimate 已回傳後執行。
- 不阻塞首次價格。
- 可被 configuration 關閉。
- 使用嚴格短 timeout，建議 2–3 秒。
- 僅在有決策價值時觸發。
- Failure 不得使 Fast Estimate 消失。

### 6.4 Verifier Trigger Policy

不應只因 confidence 低就啟動 verifier。應根據「身分不確定性 × 價格影響」決定。

建議觸發條件：

- Top candidates 為不同 casting。
- Mainline、Premium、Treasure Hunt、Super Treasure Hunt 等版本可能造成顯著價差。
- Top candidates 的預估價格差距超過設定門檻。
- 缺少關鍵 identity anchors。
- 商品價格或建議 max bid 高於風險門檻。
- 使用者主動點擊 Verify。

建議不觸發條件：

- Top 3 候選屬於相同 casting。
- 候選價格差異很小。
- Cache 已有相同或近似 identity 的可信驗證結果。
- Verifier 預估完成時間已超過直播決策價值。

可使用簡化 priority：

```text
verification_priority = identity_uncertainty × candidate_price_spread × decision_value
```

### 6.5 Repricing Policy

Verifier 完成後：

- 若只確認原 Top-1，不重新查價，只更新 verification status、confidence 與 warning。
- 若改選候選但 canonical identity 的 pricing query 不變，不重新查價。
- 若改變 casting、series、special edition、package type 或其他重大價格屬性，才重新執行 comps 與 valuation。

### 6.6 Verifier Failure Policy

必須區分：

- `ambiguous_identity`
- `provider_timeout`
- `provider_unavailable`
- `invalid_response`
- `misconfigured`
- `unsupported_item`

Verifier provider failure 不代表商品完全無法估價；Fast Estimate 應保留，UI 顯示「Exact version not verified」。

---

## 7. 使用者流程

### 7.1 標準 Scan

```text
使用者點擊 Scan
→ Extension 擷取 frame
→ Agent 建立 job
→ Lens 回傳候選
→ 系統立即查詢 Fast comps
→ UI 顯示 Fast Estimate
→ 系統選擇性進行背景 verifier
→ 必要時更新 identity 與價格
```

### 7.2 候選修正

```text
使用者查看 Top 3
→ 選擇正確候選或輸入修正
→ 保留原 frame
→ 不重新執行 recognition
→ 重新執行 identity matching
→ 重用可相容 cache 或重新查價
→ 更新 valuation
```

### 7.3 Verifier Timeout

```text
Fast Estimate 已顯示
→ Verifier 超時
→ Job 不失敗
→ UI 保留 Fast Estimate
→ 顯示 Exact version not verified
```

---

## 8. 功能需求

### FR-1：Unified ScanService

建立單一 `ScanService`，統一處理 sync/async、recognition、fast comps、valuation、background verifier、progress 與 final result mapping。

驗收條件：

- Sync/async 共用同一 service。
- 相同輸入與設定的 final result 一致。
- Verifier configuration 在所有路徑一致。
- 有 automated parity test。

### FR-2：Progressive Result State

新增或明確化：

- `captured`
- `recognized`
- `fast_pricing`
- `fast_priced`
- `verification_pending`
- `verified`
- `repricing`
- `completed`
- `degraded`
- `failed`
- `cancelled`

Fast Estimate 必須在 `fast_priced` 即可完整呈現。

### FR-3：Non-blocking Background Verifier

- Verifier 不得位於首次 comp retrieval 前。
- Verifier timeout/failure 不得覆蓋或移除 Fast Estimate。
- Verifier 可依 trigger policy 選擇性啟動。
- Verifier 改變重大 identity 時才 repricing。

### FR-4：Typed Configuration

集中定義 recognition、verifier、active/sold providers、timeouts、cache、queue、retention、security 與 contract versions。

### FR-5：Requested/Effective Provider State

記錄 requested provider、effective provider、status 與 fallback reason，禁止 silent fallback。

### FR-6：Canonical Product Identity

至少包含 brand、casting、series、release year、color、package type、special edition、identity anchors 與 aliases。

### FR-7：Candidate Clustering

在呼叫 verifier 前先執行低成本本地 clustering：

- 正規化 title。
- 提取 casting、series、year、edition。
- 判斷候選是否共享共同 casting。
- 估算 candidate disagreement。

### FR-8：Listing Normalization

所有 Active/Sold provider payload 必須轉換成統一 listing model，再進入 valuation。

### FR-9：Listing-to-Product Matcher

每筆 evidence 產生 match score、match/mismatch reasons、included flag 與 exclusion reason。

### FR-10：Confidence Evaluation

建立 golden dataset 並追蹤 Top-1 accuracy、Top-3 recall、calibration、verifier override accuracy、wrong-item-pricing rate 與 p50/p95 latency。

### FR-11：Valuation Breakdown

結果需顯示 resale value、fees、shipping、packaging、risk reserve、target profit 與 max bid。

### FR-12：Decision-first UI

首屏順序：

1. Likely item
2. Identity confidence / verification status
3. Fast or updated max bid
4. Market range
5. Sold/Active evidence count
6. Main risk
7. Candidate actions

Cache、provider enum 與內部 workflow diagnostics 移入摺疊區。

### FR-13：Fast/Verified Estimate UI

Fast Estimate 範例：

```text
Fast estimate
Likely item: Hot Wheels Honda Civic EK9
Estimated max bid: $9–$15
Based on visual search candidates
Checking exact version in background…
```

Verifier 確認後：

```text
Visual match confirmed
Exact version: Silver Series Honda Civic EK9
Updated max bid: $14–$18
```

Verifier failure：

```text
Exact version not verified
Fast estimate remains available
```

### FR-14：Candidate Selection & Correction

提供 Top 3、AI recommendation、手動切換、文字修正、重新估價與重新 Scan。

### FR-15：Reliable Job Queue

支援 queue、configurable concurrency、stage timeout、retry、cancellation、graceful shutdown、restart recovery 與 maximum queued jobs。

### FR-16：Monotonic Progress Revision

由 job store 管理單調遞增 revision，Extension 忽略舊 revision，避免背景 verifier 舊事件覆蓋較新結果。

### FR-17：Retention

In-memory progress store 預設最多 200 scans 或 24 小時；frame staging 使用短 TTL、最大讀取次數與容量限制。

### FR-18：Contract Versioning

Health response 提供 API、contract、agent 與 minimum extension version，Extension 啟動時檢查相容性。

### FR-19：Backend/Extension 模組拆分

拆分 configuration、provider factories、routes、services、workflow nodes、diagnostics、API client、scan reducer、components 與 styles。

### FR-20：Scan History Feedback Loop

逐步支援 original/corrected identity、recommended max bid、actual purchase price、resold price、net profit 與 provider/model version。

---

## 9. 非功能需求

### 9.1 效能

- Scan accepted：p95 < 300 ms。
- Recognition result：p95 < 4 秒。
- Fast Estimate：p95 < 8 秒，目標 3–6 秒。
- Verifier 不納入 Fast Estimate SLO。
- Background verifier timeout：預設 2–3 秒。
- Candidate switch UI response：< 100 ms，不含外部 provider latency。

### 9.2 可靠性

- 單一 provider failure 不得導致無回應。
- Fast Estimate 一旦產生，不得因 verifier failure 消失。
- 所有 provider call 有 timeout。
- Restart 後 running job 不得永久卡住。
- Extension reload 後可恢復目前 scan。

### 9.3 安全與隱私

- 僅允許配對 Extension origin。
- Session token 使用 constant-time comparison。
- Secrets 不進入 Extension bundle 或 logs。
- Frame staging 使用高熵 token、短 TTL、no-store 與自動刪除。
- Frame 不永久保存，也不在未經同意下用於模型訓練。

### 9.4 可觀測性

每次 scan 記錄：

- Scan/correlation ID
- Stage duration
- Time to Fast Estimate
- 是否啟動 verifier
- Verifier trigger reason
- Requested/effective provider
- Verifier latency/outcome
- 是否 repricing
- Evidence count
- Final status
- User correction

---

## 10. Testing Requirements

### Backend

- Sync/async parity。
- Fast Estimate 不等待 verifier。
- Verifier timeout 後 Fast Estimate 保留。
- Verifier 改變重大 identity 時觸發 repricing。
- Verifier 確認原 identity 時不重新查價。
- Provider missing key、timeout、invalid response、rate limit。
- Cache stale、restart recovery、concurrent scans、cancellation。
- Frame staging expiry 與讀取限制。

### Extension

- Loading → fast result → verification pending → verified/repriced。
- Verifier failure 不移除價格。
- 舊 background event 不覆蓋新 scan。
- Candidate switch、manual correction、retry、cancel、version mismatch。

### AI Evaluation

資料需涵蓋清晰、斜角、反光、遮擋、商品過小、多商品、相似 casting、不同 colorway、Mainline/Premium、Regular/TH/STH、長短卡。

---

## 11. CI 與 Repository Governance

GitHub Actions 至少包含：

- TypeScript install、contract check、typecheck、test、build。
- Python install、unit tests、static analysis、type checking。
- Contract generation drift 與 compatibility check。
- Secret/dependency scanning。
- 最小 golden dataset regression。

Main branch 應禁止直接 push，所有變更經 PR、CI 與 review。

建議 labels：`P0-correctness`、`P1-reliability`、`P1-security`、`P1-ux`、`P1-evaluation`、`tech-debt`、`extension`、`agent`、`provider`、`contracts`。

---

## 12. Success Metrics

### 速度

- Time to Fast Estimate p50/p95。
- Verifier 啟動率。
- Verifier 對首次結果延遲貢獻：0 ms。
- Repricing rate。

### 結果品質

- Sync/async parity：100%。
- Top-3 recall。
- Wrong-item-pricing rate。
- Verifier override accuracy。
- Verifier changed-price precision。
- Evidence identity match precision。

### 使用者體驗

- Scan completion rate。
- Fast Estimate completion rate。
- Candidate correction rate。
- Re-scan rate。
- Verifier result 在拍賣結束前完成比例。

### 工程品質

- CI pass rate。
- Contract drift incidents。
- Provider failure diagnosis time。
- Core module size trend。
- Regression count。

---

## 13. 執行階段

### Phase 1：Correctness & Fast Result

1. Unified ScanService。
2. Sync/async parity。
3. 將 verifier 移出首次 pricing 關鍵路徑。
4. Fast Estimate state。
5. Background verifier trigger/timeout policy。
6. Verifier failure 保留 Fast Estimate。
7. Progress revision。
8. Typed configuration 與 provider state。
9. 基本 CI。

### Phase 2：Evidence Trust & UX

1. Canonical identity。
2. Candidate clustering。
3. Listing normalization/matcher。
4. Valuation breakdown。
5. Fast/Verified Estimate UI。
6. Candidate correction。
7. Diagnostics drawer。

### Phase 3：Reliability & Maintainability

1. Job queue、cancellation、retry、recovery。
2. Retention 與 frame staging security。
3. Backend/workflow/Extension 模組拆分。
4. E2E tests 與跨平台 toolchain。

### Phase 4：Evaluation & Feedback Loop

1. Golden dataset。
2. Confidence calibration。
3. Wrong-item-pricing metric。
4. Verifier trigger policy backtesting。
5. Purchase/resale outcome feedback。

---

## 14. 最終驗收標準

1. Sync 與 async 共用相同 ScanService。
2. 相同輸入與設定得到一致 final result。
3. Fast Estimate 在 verifier 前回傳。
4. Verifier 對首次結果延遲貢獻為零。
5. Verifier timeout/failure 不移除 Fast Estimate。
6. 只有重大 identity 改變才重新查價。
7. 低 confidence、有可用候選時仍可進行 pricing。
8. 無有效候選時才要求重新 Scan。
9. 所有 fallback 可追蹤，不 silent fallback。
10. 每筆 evidence 有 identity match 與 inclusion reason。
11. Active 與 Sold 在 UI 中明確區分。
12. 使用者可查看估值拆解並切換候選。
13. Diagnostics 不占據主要決策畫面。
14. Job 支援 queue、timeout、cancel 與 recovery。
15. Progress、frame staging 與 history 有 retention policy。
16. Extension 與 Agent 有 contract compatibility check。
17. GitHub Actions 驗證 build、tests、contracts、security 與最小 eval。
18. 保持人工出價、不自動交易的產品邊界。

---

## 15. 最終成果

完成本 PRD 後，FlipRadar 應由「多個 AI 與市場 provider 串接的技術 PoC」提升為：

> 能在直播決策窗口內先提供快速估值，再以非阻塞背景驗證選擇性提高商品身分與價格精度，並具備一致結果、可追溯證據、人工修正、正式評估與可靠工程流程的決策輔助產品。
