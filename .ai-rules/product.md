# FlipRadar Product Steering

> 狀態：**G0 已由使用者於 2026-06-28 確認並更新（限 PoC 範圍）**  
> 依據：`FlipRadar_PRD.md` v0.2、`AGENTS.md`、2026-06-28 PoC 決策及 comp 基線更新  
> 原則：本文件只固化已確認的產品方向；不阻擋 PoC 的 open questions 仍保持未決。

## 2026-07-19 MVP Platform Foundation Baseline

FlipRadar 目前仍是 **MVP / 履歷專案 / 個人開發階段**，但已不再是空白 PoC。後續 agent 應以本節作為 current product baseline，早期 PoC 章節只作歷史脈絡。

### 現行產品定位

- FlipRadar 是 Whatnot 直播拍賣中的 **manual scan decision-support Chrome extension**。
- 使用者點擊 `Scan` 後，系統從直播 frame 進行 visual recognition、active asking estimate、late sold evidence refresh、deterministic valuation 與風險提示。
- 系統永遠是決策輔助工具；不得自動出價、自動下單或建立交易代理能力。
- 核心品類仍以 carded Hot Wheels / diecast 小車為 MVP 重點，但設計不依賴完整 catalog，因待掃商品非常繁雜。

### 現行產品策略

- **Active-first**：第一個可用結果優先使用 active listing asking prices，協助直播場景快速決策。
- **Sold-late-refresh**：eBay sold price 仍是長期估值基準；目前透過 Apify actor 作 experimental third-party sold evidence，並以 late refresh 補強。
- **低信心仍查價**：recognition confidence 低不代表停止 pricing；只要有可用候選，就可查 active/sold evidence 並顯示風險。
- **Verifier 不阻塞首個估值**：AI/verifier 應作 identity/query/evidence refinement，不得阻塞 fast estimate。
- **Evidence-first**：active asking、sold transaction、rejected evidence、provider provenance 必須分清楚，不得混稱。
- **Human in the loop**：候選修正、重新估價與出價決策由使用者完成。

### 當前最大產品風險

- Sold listing provider 常有資料但結果語義錯誤； broad keyword 與寬鬆 normalizer 會讓 unrelated sold comps 污染 valuation。
- Recognition confidence 尚未正式 calibration，不應被 UI 或 valuation 當作絕對正確率。
- Debug artifacts 已存在但尚未產品化成每次 scan 可讀的診斷脈絡。

### 下一階段主線

`specs/mvp-platform-foundation/mvp-brief.md` 是 2026-07-19 後的 platform foundation 規劃入口。優先處理 sold evidence reliability、diagnostics、AI verifier abstraction、job lifecycle、active-first/sold-late UI 與最小 eval/CI。

## 2026-07-14 Current-State Overlay

本文件保留早期 PoC steering 的產品邊界，但目前實作已依後續使用者決策與 PRD/RFC 演進：

- 長期估值基準仍是 **eBay sold price**；目前 live sold evidence 透過 **Apify eBay sold-listings Actor** 作 experimental third-party provider，不宣稱為 eBay 官方 API 或 production 合規背書。
- 使用者體驗採 **Active Listings fast estimate first**：先用 active asking price proxy 給可用決策，再以 late sold refresh 補強 sold market value。
- AI 核心價值聚焦於 **車型/候選辨識與驗證**，不是讓 LLM 接管 deterministic valuation arithmetic。
- 已加入 non-blocking verifier、candidate repricing、workflow diagnostics、SQLite persistence/cache 與 sync/async parity tests。
- 目前 active reliability source：`docs/prd-flipradar-reliability-product-improvement.md`；performance/cache source：`docs/Performance_Optimization_RFC.md`。早期 vNext PRD 已刪除並被上述文件接續。

下方早期章節中的「PoC 價格參考來源固定為 eBay Browse image search」屬歷史基線；現行程式保留 eBay Browse adapter 作 blocked historical capability，但 live path 以 Serper/SerpApi active provider + Apify sold provider 為主。

## 願景與定位

FlipRadar 是在 Whatnot 直播拍賣期間使用的瀏覽器擴充功能。它從直播影像辨識收藏品，結合價格參考與成本假設，在有限決策窗口內提供候選品項、參考估值、預估淨利、建議最高出價與信心分數。長期估值基準是 eBay sold price；PoC 尚未取得 sold data，只能使用 active listing asking price 作代理參考。

系統是決策輔助工具，不是交易代理。所有出價與下單行為都由使用者操作；系統永不自動出價或自動下單。

## 目標使用者

1. **轉售型買家**：需要快速辨識具轉售空間的品項並估算可接受買入價。
2. **收藏型買家**：需要判斷當前價格是否合理，降低資訊不足下的追價。

## 已確認的首個 PoC

### 產品邊界

- **平台／用戶端**：Chrome-first Browser Extension，作用於 Whatnot 已登入直播頁面。
- **品類**：只聚焦較可辨識且 active listing 參考資料較充足的 **carded Hot Wheels**。
- **觸發**：只交付使用者主動觸發的 **Manual Scan**。
- **未來相容性**：資料模型與介面保留辨識模式／auto toggle 欄位，但 PoC 不執行持續背景辨識。
- **PoC 價格參考來源**：官方 eBay Browse API `POST /item_summary/search_by_image`。使用 `ItemSummary.price`，auction listing 可使用 `currentBidPrice`。
- **證據語義**：上述價格一律標示為 **active-listing proxy / asking price**；`currentBidPrice` 也只是進行中拍賣的當前價格，不是 sold price。
- **交易邊界**：只提供建議；永不自動出價或自動下單。

### PoC Definition of Done

一次 Manual Scan 必須完成下列可觀測流程：

```text
直播 frame capture
→ CV candidates + identification confidence
→ eBay Browse image search active-listing proxy / asking prices
→ valuation + estimated net profit + max bid + valuation confidence
```

並同時滿足：

- 冷路徑端到端延遲 **小於 10 秒**。
- 結果呈現候選、辨識信心、active-listing proxy 依據、估值、預估淨利、最高出價與估值信心。
- 使用真實 carded Hot Wheels 直播幀作為 golden seed，且資料來源／使用權可追溯。
- UI 與結果 contract 不得將 active listing、asking price 或 `currentBidPrice` 稱為 sold comp／成交價，也不得暗示已觀察到成交。
- 價格參考缺失、低信心或外部來源失敗時誠實降級，不製造確定答案。

## 產品原則

- **影像優先**：直播影像是辨識主來源；OCR／條碼只能是輔助訊號。
- **誠實呈現不確定性**：低信心時顯示候選或 abstain，不硬判品項、不硬給估值。
- **Human in the loop**：辨識修正、出價、下單與未來發布均保留人工控制。
- **即時但可降級**：優先在決策窗口內回應；部分能力失敗時提供清楚的局部降級。
- **可追溯**：估值依據、費用假設、工具調用與使用者確認需可稽核。
- **評估驅動**：AI 產物上線前仍須依 `docs/evidence/ai-evals/` 的 rubric 驗證；PoC 先建立最小 golden seed。

## PoC 明確排除

- 持續背景辨識與實際 auto toggle 行為。
- Loose Hot Wheels、其他 diecast 品牌、Action Figure 或其他品類。
- 自動競標、自動出價、自動下單或任何未經確認的財務操作。
- Whatnot 左側 pre-bid 商品清單。
- 任何 eBay crawler／scraping。未來若提議納入，必須另經 ToS／法務、安全審查並建立 ADR；目前未獲批准。
- Spring Boot 業務後端、MCP、Redis、庫存、P&L、定期重估與上架輔助。
- 完整 production-grade eval harness；PoC 只建立真實 carded Hot Wheels 幀的 golden seed 與最小驗證。
- Firefox、Safari、原生行動 App及 Whatnot 以外的平台。

## 成功指標

### PoC 已確認門檻

- 冷路徑：從 Manual Scan 取得 frame 到完整結果，端到端延遲 `< 10s`。
- 功能完整性：DoD 流程每一段都有可觀測輸入、輸出或明確錯誤／降級狀態。
- 安全性：不存在自動出價／下單路徑；OAuth client credentials 與 Application access token 不出現在 repo、Extension 或其他用戶端產物中。
- 評估種子：真實 carded Hot Wheels 幀可重複執行辨識與端到端驗證。

### Phase 1 應精確化

- Golden seed 的樣本數、品牌／系列分層及影像品質分層。
- Top-1／Top-k、confidence calibration 與 abstain 門檻。
- eBay Browse image search 命中率、active-listing proxy 覆蓋率、估值正確性與信心計算方法。
- 估值、淨利與最高出價公式中的費用、運費、利潤及風險假設。
- 延遲量測起訖、環境、樣本數與報告格式。

## 不阻擋 PoC 的後續問題

1. 完整產品是對外產品、內部工具、個人工具或作品集。
2. 何時擴展至 loose items、其他 Hot Wheels 系列、其他 diecast 與 Action Figure。
3. 完整品相分級、庫存／P&L 與 listing assist 的產品規則。
4. 未來 sold-data adapter 的合法來源與授權；長期基準仍是 eBay sold price，但目前尚未批准任何 crawler／scraping。
5. 持續辨識的成本、取樣策略與 auto toggle 上線條件。
6. 使用者資料、直播幀與確認回饋的長期保留／刪除政策。
7. Firefox／Safari 與其他平台時程。
8. Production 上線前的正式 ToS、資料授權、商標與法務檢視。
9. 完整 eval harness 與 production SLO。

## G0 判定

PoC 的產品範圍、DoD、主要排除項、硬性交易邊界，以及「eBay Browse active-listing proxy 不是 sold comp」的證據語義，已由使用者於 2026-06-28 確認並更新，**G0 對首個 PoC 已通過**。上述後續問題不得由下游擅自定案；若 Phase 1 超出本 PoC，須返回 Phase 0 更新並重新確認。
