# Manual Scan Valuation PoC — Requirements

> 狀態：**使用者已於 2026-06-28 確認**  
> Feature slug：`manual-scan-valuation-poc`  
> 上游依據：`FlipRadar_PRD.md` v0.2、`.ai-rules/{product,tech,structure}.md`、2026-06-28 PoC 決策  
> 範圍：只定義 Chrome 上以 Manual Scan 完成 carded Hot Wheels 辨識、eBay Browse active-listing 參考代理值與估值的 PoC

## 1. 名詞與驗收邊界

- **完整結果**：含候選、辨識信心、active-listing asking／current-bid 參考代理區間、預估淨利、建議最高出價、整體信心、參考資料依據與估值假設的結果。
- **降級結果**：無法誠實產生完整結果時，含已成功階段、錯誤／原因、缺失欄位與可採取下一步的結果；不得用推測值填補。
- **Cold run**：Agent service 新啟動、沒有應用層結果快取，從使用者點擊 `Scan` 到 Extension 顯示完整或降級結果；依 B10 的已確認 protocol 驗收。
- **Golden seed**：具真實 carded Hot Wheels 直播幀、人工真值標籤及來源／權利紀錄的最小評估資料集。
- 每個 R 編號只由其下方一個主要驗收測試判定；設計與 tasks 必須回指這些編號。

## 2. 功能需求

### Manual Scan 與 frame capture

**R1 — Manual Scan 入口**  
WHEN 使用者在 Chrome 的 Whatnot 直播頁面點擊 `Scan`，THE SYSTEM SHALL 只建立一個 `mode=manual` 的 scan request。  
驗收測試：在支援頁面點擊一次 `Scan`，斷言只送出一個 request 且 mode 為 `manual`。

**R2 — 當前直播幀**  
WHEN R1 的 request 建立，THE SYSTEM SHALL 從該頁面目前播放的直播影片擷取一張當下 frame 作為辨識主輸入。  
驗收測試：以帶有可辨識時間碼的測試影片點擊 `Scan`，斷言 request frame 對應點擊當下的影片畫面。

**R3 — 擷取失敗**  
IF 目前頁面沒有可擷取的直播影片或 frame capture 被拒絕，THEN THE SYSTEM SHALL 顯示 `FRAME_CAPTURE_FAILED` 且不呼叫 Agent service。  
驗收測試：在沒有可擷取 video 的頁面點擊 `Scan`，斷言 UI 顯示指定錯誤且 Agent mock 呼叫次數為零。

**R4 — Auto contract 的 PoC 行為**  
WHEN 任一 client 提交 `mode=auto` 的 scan request，THE SYSTEM SHALL 回傳 `AUTO_MODE_UNSUPPORTED` 且不啟動 frame 輪詢、observer 或背景辨識。  
驗收測試：提交 auto request，斷言錯誤碼正確且所有 recognition mock 呼叫次數為零。

**R5 — 不使用 pre-bid 清單**  
WHILE 執行 Manual Scan，THE SYSTEM SHALL 不讀取 Whatnot 左側 pre-bid 商品清單作為辨識、comp 或估值輸入。  
驗收測試：令 pre-bid DOM 在兩次相同 frame scan 間改成矛盾內容，斷言送往 Agent 的輸入與結果不受其影響。

### Recognition

**R6 — LangGraph 編排**  
WHEN Agent service 接受有效 manual scan request，THE SYSTEM SHALL 透過 LangGraph 執行可獨立觀測的 `recognize_item`、`retrieve_comps`、`calculate_valuation` 三個 node。  
驗收測試：執行一個成功 scan，斷言 trace 依序含三個不同 node 的開始與結束事件。

**R7 — Recognition port**  
WHEN `recognize_item` 執行，THE SYSTEM SHALL 只透過 provider-neutral recognition interface 呼叫內嵌於同一 Python service 的辨識實作。  
驗收測試：注入 fake recognition adapter 執行 node，斷言 node 只依賴 port contract 且能在不改 graph 的情況替換 adapter。

**R8 — 候選與分數**  
WHEN recognition 成功，THE SYSTEM SHALL 回傳排序後的 carded Hot Wheels 候選清單，且每個候選具有穩定識別欄位與介於 0 到 1 的 identification confidence。  
驗收測試：對一張已標註 golden frame 執行 recognition，斷言候選依 confidence 非遞增排列、欄位完整且所有分數位於 `[0,1]`。

**R9 — 候選數、確認門檻與低信心風險提示**
IF recognition 回傳至少一個候選，THEN THE SYSTEM SHALL 以至多 Top-K 候選繼續 comp／valuation；IF Top-1 未達使用者確認的 confidence 門檻，THEN THE SYSTEM SHALL 不宣稱已確定品項，且必須在結果中顯示低信心 valuation risk warning。
驗收測試：令 Top-1 低於 B8 確認門檻但仍有候選，斷言系統仍查詢 comp 並產生 valuation，同時回傳 warning；令 recognition 無候選時仍降級為 unsupported 且不查 comp。

**R10 — 非 PoC 品類降級**  
IF frame 無法辨識為 PoC 範圍內的 carded Hot Wheels，THEN THE SYSTEM SHALL 回傳 `UNSUPPORTED_OR_UNRECOGNIZED_ITEM`，且不得產生估值。  
驗收測試：輸入已標註的 loose car／非 Hot Wheels frame，斷言指定狀態且 valuation 欄位為 unavailable。

**R11 — Recognition 失敗**  
IF recognition interface timeout、拋錯或回傳 malformed response，THEN THE SYSTEM SHALL 回傳對應的 `RECOGNITION_TIMEOUT` 或 `RECOGNITION_ERROR` 降級結果且不呼叫 comp provider。  
驗收測試：參數化注入 timeout、exception、malformed 三種 adapter 行為，斷言錯誤映射正確且 comp mock 呼叫次數為零。

### eBay Browse active-listing reference proxy

**R12 — Comp provider port**  
WHEN `retrieve_comps` 執行，THE SYSTEM SHALL 只透過 provider-neutral comp interface 呼叫 eBay Browse `search_by_image` adapter，且 provider-specific response 不得離開 adapter。  
驗收測試：以 normalized fake comp adapter 取代 eBay adapter，斷言 graph 不需修改即可完成 comp node。

**R13 — Active-listing 查詢依據**  
WHEN 有達門檻的 recognition candidate，THE SYSTEM SHALL 透過 adapter 呼叫 eBay Browse API `POST /item_summary/search_by_image`，以本次 scan image 搜尋 active listings，並依候選 identity 與 `carded` 品相正規化可用參考項目。  
驗收測試：給定固定 frame 與候選執行 comp node，斷言 adapter 收到該 scan image、呼叫指定 endpoint，且輸出只含符合候選與 `carded` 條件的 normalized references。

**R14 — Active-listing reference 可追溯性**  
WHEN eBay Browse API 回傳可用 active listing，THE SYSTEM SHALL 將每筆採用資料正規化並保留 `source=eBay Browse API`、endpoint、item reference、listing status、buying option、幣別、抓取時間及 `price_basis`；auction item 有 `currentBidPrice` 時其 `price_basis=current_bid`，否則使用 `price` 並標為 `active_asking`。  
驗收測試：輸入含 auction 與非 auction ItemSummary 的固定 fixture，斷言每筆 normalized reference 具有指定 provenance，且價格欄位與 `price_basis` 映射正確。

**R15 — Active-listing references 不足**  
IF eBay Browse API 沒有回傳足以支援 B1 統計規則的合格 active-listing references，THEN THE SYSTEM SHALL 回傳 `INSUFFICIENT_ACTIVE_LISTING_REFERENCES` 且不產生代理區間、淨利或最高出價。  
驗收測試：回傳少於 B1 最低筆數的合格 references，斷言指定狀態且三個金額欄位皆為 unavailable。

**R16 — Comp provider 降級**  
IF eBay Browse API 發生 authentication failure、rate limit、timeout、provider error 或 malformed response，THEN THE SYSTEM SHALL 分別回傳 `EBAY_AUTH_FAILED`、`COMP_RATE_LIMITED`、`COMP_TIMEOUT`、`COMP_PROVIDER_ERROR` 或 `COMP_RESPONSE_INVALID`，且不得以其他來源或虛構資料替代。  
驗收測試：參數化模擬五種失敗，斷言錯誤碼與輸入一一對應且沒有替代 reference。

### Valuation

**R17 — 版本化 deterministic policy**  
WHEN `calculate_valuation` 執行，THE SYSTEM SHALL 以版本化、deterministic 的 valuation policy 計算結果，且相同 normalized input 與 policy version 產生相同輸出。  
驗收測試：對同一 fixture 與 policy version 執行兩次，斷言完整估值輸出完全相同。

**R18 — Active-listing 代理區間**  
WHEN 可用 active-listing references 達到最低筆數，THE SYSTEM SHALL 依 B1 確認的離群與統計規則，以 B2 確認的價格口徑產生代理下限、代理中心值與代理上限，且不得將其表示為 sold price 或歷史成交行情。  
驗收測試：對已知 active-listing reference fixture 套用 B1/B2，斷言三個值等於手算結果且 `lower ≤ center ≤ upper`。

**R19 — 預估淨利**  
WHEN 已取得 active-listing 代理中心值與 B3 確認的買入成本，THE SYSTEM SHALL 依目前啟用之版本化 valuation policy 內可配置的費用、運費與稅項參數計算 estimated net profit，並在輸出回顯 policy version 與實際參數。  
驗收測試：用固定代理中心值、買入成本及 policy fixture，斷言輸出等於該版本公式的手算結果，且回顯的版本與參數相同。

**R20 — 建議最高出價**  
WHEN 已取得 active-listing 代理中心值，THE SYSTEM SHALL 依目前啟用之版本化 valuation policy 內可配置的費用假設、目標利潤規則及風險折減規則計算 max bid，並在輸出回顯所用版本與參數。  
驗收測試：用固定代理中心值及 policy fixture，斷言 max bid 等於該版本公式的手算結果，且回顯的版本與參數相同。

**R21 — 整體信心**  
WHEN 完整估值產生，THE SYSTEM SHALL 依目前啟用之版本化 valuation policy 內可配置的 confidence 規則，從 identification confidence、reference 數量／品質與資料新鮮度計算介於 0 到 1 的 overall confidence，並回顯規則版本。  
驗收測試：輸入固定 confidence、reference metadata 與 policy fixture，斷言結果等於該版本規則的手算值、位於 `[0,1]` 且版本相同。

**R22 — 完整結果 contract**  
WHEN 三個 graph node 成功完成，THE SYSTEM SHALL 回傳候選、identification confidence、eBay active-listing references、asking／current-bid proxy 區間、estimated net profit、max bid、overall confidence、policy version、費用假設及 `not_sold_history=true` 的限制標記。  
驗收測試：用成功 fixture 跑完整 graph，斷言 response schema 的指定欄位皆存在、通過型別驗證，且任何 reference／區間欄位均未標為 sold comp 或歷史成交。

### Extension 結果呈現

**R23 — 成功結果 UI**  
WHEN Extension 收到完整結果，THE SYSTEM SHALL 在 Whatnot 決策面板呈現 R22 的所有使用者可讀欄位，並明示「eBay active listings asking/current-bid proxy；非 sold price、非歷史成交資料」。  
驗收測試：將固定完整 response 注入 Extension，斷言面板含每個指定欄位及限制說明，且不存在把數值稱為 sold comp／成交價／歷史成交的文字。

**R24 — 降級結果 UI**  
WHEN Extension 收到降級結果，THE SYSTEM SHALL 顯示已完成階段、明確原因及建議下一步，並將無法支持的金額標為 unavailable。  
驗收測試：注入 `INSUFFICIENT_ACTIVE_LISTING_REFERENCES` response，斷言 UI 顯示 recognition 已完成、原因、重試／人工查核提示，且沒有數字估值。

**R25 — 不確定辨識 UI**  
WHEN Extension 收到 `IDENTIFICATION_UNCERTAIN`，THE SYSTEM SHALL 顯示候選與各自 confidence，且不把任何候選標成確定結果。  
驗收測試：注入低信心候選 response，斷言所有候選和分數可見且不存在 confirmed 標記。

## 3. 安全、資料治理與交易邊界

**R26 — 不具交易能力**  
WHILE PoC 執行，THE SYSTEM SHALL 不提供或呼叫自動出價、自動競標、下單或其他交易 endpoint／tool。  
驗收測試：掃描 Extension 權限、網路呼叫 allowlist 與 Agent tool registry，斷言不存在交易能力或 Whatnot 交易 endpoint。

**R27 — Server-side secrets**  
WHEN Agent service 呼叫 eBay Browse API，THE SYSTEM SHALL 只從 Python server-side 環境變數取得 eBay client credentials、以 client credentials flow 取得 Application access token，且不得將 credential 或 token 傳給 Extension。  
驗收測試：以 fake OAuth／Browse server 執行 scan，斷言 Python service 從環境取得 credential 並以 Application token 呼叫 Browse API，且 Extension request、response、storage 與 bundle 均不含 credential/token。

**R28 — Secret absence**  
WHEN 建置與測試 PoC，THE SYSTEM SHALL 確保 repo 追蹤內容、fixture、log 與 Chrome Extension bundle 不含 API key、token 或 credential。  
驗收測試：對上述四類輸出執行 secret scanner，斷言零項命中。

**R29 — 直播幀最小化**  
WHEN manual scan request 結束，THE SYSTEM SHALL 刪除暫存直播 frame，除非該 frame 已依 R31 取得 golden seed 保存資格。  
驗收測試：完成一般 scan 後檢查 client／service 暫存區，斷言不存在該 frame；對授權 golden fixture 則依 manifest 保留。

**R30 — 不必要個資**  
IF 擷取 frame 含可辨識的聊天、使用者名稱或其他非辨識必要個資，THEN THE SYSTEM SHALL 在任何 golden seed 保存前裁切、遮罩或排除該 frame。  
驗收測試：提交含測試用 username overlay 的候選 fixture，斷言保存版本已遮罩／裁切，或 manifest 標記為 rejected 且檔案未入 fixture。

**R31 — Golden provenance**  
WHEN 真實直播 frame 被加入 golden seed，THE SYSTEM SHALL 在 manifest 記錄 fixture ID、來源、取得日期、保存／使用權依據、人工 item label、`carded` condition、checksum、split 與 dataset version。  
驗收測試：對每個 golden fixture 跑 manifest validator，斷言所有指定欄位存在且 checksum 與檔案一致。

## 4. 可觀測性、可靠性與效能

**R32 — Scan correlation**  
WHEN scan request 建立，THE SYSTEM SHALL 產生不含使用者個資的 scan ID，並在 Extension request、三個 node 事件與最終 response 中沿用。  
驗收測試：執行一次 scan，斷言所有邊界與事件具有同一 scan ID 且 ID 不含 fixture 的 user metadata。

**R33 — Node telemetry**  
WHEN 任一 LangGraph node 執行，THE SYSTEM SHALL 記錄 scan ID、node 名稱、開始／結束時間、duration、status、error code、adapter/model version 與 policy version（如適用）。  
驗收測試：執行一個成功與一個失敗 scan，斷言每個實際執行 node 均有符合 schema 的 telemetry event。

**R34 — Telemetry 資料最小化**  
WHILE 產生日誌與 telemetry，THE SYSTEM SHALL 不記錄 credential、完整原始 frame、聊天內容或不必要的個資。  
驗收測試：以含 canary secret 與測試個資的 request 執行 scan，斷言輸出 logs/traces 不含 canary 或完整 frame bytes。

**R35 — 有界 timeout／retry**  
WHEN recognition 或 eBay adapter 呼叫外部／昂貴操作，THE SYSTEM SHALL 使用明確 timeout 與有上限的 retry，且 eBay rate limit 回應不得重試。  
驗收測試：用 fake clock 模擬 timeout 與 rate limit，斷言呼叫在設定時間內結束、嘗試次數不超過上限且 rate limit 只呼叫一次。

**R36 — Cold E2E latency**  
WHEN 在 B10 確認的 PoC 環境對 golden seed 執行 cold run，THE SYSTEM SHALL 讓每次被納入驗收的 scan 在 10 秒內顯示完整或誠實降級結果。  
驗收測試：依 B10 protocol 執行 cold E2E suite，斷言每個納入樣本從 Scan click 到 UI final state 的 duration `<10,000 ms`。

**R37 — 最小 golden seed**  
WHEN PoC 進入 G2／G3 驗收，THE SYSTEM SHALL 以符合 R30/R31 且達 B9 確認規模與分層的 golden seed 執行 recognition 與 E2E 測試。  
驗收測試：執行 dataset validator，斷言 fixture 數、distinct item 數及影像品質分層達 B9 門檻，且每筆通過 R30/R31。

**R38 — Recognition baseline**  
WHEN 在 golden seed 上評估 recognition，THE SYSTEM SHALL 達到 B8 確認的 Top-1／Top-K／abstain 驗收門檻並輸出逐樣本結果。  
驗收測試：對完整 golden seed 執行 recognition evaluation，依 B8 計算指標並斷言全部達標。

## 5. 已確認 baseline 與 design-confirmation items

使用者於 2026-06-28 確認整份 requirements。B1–B3、B8–B10 採原建議 baseline；B4–B7 的產品需求已確定為「版本化、可配置且輸出回顯」，具體 PoC 預設由 `design.md` 提案並需在 design 確認時一併核准，不宣稱代表 eBay 或任何平台的官方費率。

| ID | 狀態 | 已確認 baseline／後續確認點 |
|---|---|---|
| B1 | **已確認** | Active-listing references 至少 3 筆；以 IQR 排除離群；區間用 P25–P75；中心值用 median。 |
| B2 | **已確認** | 只採與候選 identity 相符且為 `carded`／相當品相的 USD active listings；auction 優先使用 `currentBidPrice`，其他使用 asking `price`；不做匯率換算；一律不得稱為 sold comp／歷史成交。 |
| B3 | **已確認** | PoC 面板由使用者手動輸入預計／當前 bid，不讀 Whatnot bid DOM；未輸入時淨利為 unavailable，但仍可算 max bid。 |
| B4 | **需求已確認；預設待 design 確認** | 費率、固定費、買入／賣出運費、稅與 buyer fee 必須是 valuation policy 的版本化配置；PoC 預設不得宣稱為真實 eBay 官方費率。 |
| B5 | **需求已確認；預設待 design 確認** | 目標利潤規則必須是 valuation policy 的版本化配置。 |
| B6 | **需求已確認；預設待 design 確認** | Active-listing proxy 的風險折減必須是 valuation policy 的版本化配置。 |
| B7 | **需求已確認；預設待 design 確認** | Overall confidence 的權重、子分數及 active-listing proxy 上限必須是 valuation policy 的版本化配置。 |
| B8 | **已確認；2026-07-03 調整** | Top-K=`3`；confirmed threshold=`0.60`；Top-1 accuracy ≥70%、Top-3 recall ≥90%。低於 0.60 不阻斷估值，但必須顯示低信心／高風險提示，且不得把候選宣稱為確定品項。 |
| B9 | **已確認** | 至少 30 幀、10 個 distinct carded Hot Wheels items、每 item 至少 3 個不同 frame，涵蓋清晰／反光／傾斜三種品質。 |
| B10 | **已確認** | 固定一台開發機與 Chrome 版本；Agent process 每個樣本重啟、無 app result cache；跑完整 B9 seed；從 Scan click 計到 final UI；所有樣本 `<10s`。 |

### 已決 provider 基線與 implementation precondition

| ID | 狀態 | 基線／前置條件 |
|---|---|---|
| B11 | **已決，不需再次選擇** | PoC 使用官方 eBay Browse API `POST /item_summary/search_by_image` 的 active listing `price`／auction `currentBidPrice` 作參考代理值；以 Python server 環境中的 client credentials 取得 Application access token。進入實作前仍須驗證 credential 可用、目標 eBay environment／marketplace 可存取此 endpoint，並記錄 production access／quota 狀態；驗證失敗時不得改用 crawler 繞過。 |

## 6. 明確排除

- 持續背景辨識、實際 auto toggle、polling 與 MutationObserver。
- Loose Hot Wheels、其他 diecast、Action Figure 與其他品類。
- 自動出價、競標、下單及任何交易工具。
- Whatnot 左側 pre-bid 商品清單。
- eBay sold-price crawler／scraping、eBay 歷史成交資料與多 comp provider fallback；未來若要加入 sold-price crawler，必須先完成 ToS／法務評估、取得明確批准並另立 ADR。
- Spring Boot、MCP、Redis、持久庫存、P&L、listing assist。
- 完整 production eval harness／CI gate、production observability stack、GPU/serverless 正式架構。
- Firefox、Safari、原生 App 與 Whatnot 以外平台。

## 7. Requirements 確認閘門

R1–R38 與 B1–B11 已由使用者於 2026-06-28 確認，requirements 段通過。B4–B7 的具體 PoC 預設屬 design-confirmation items，不重新打開需求範圍；B11 的 credential／access／quota implementation precondition 仍須在 Build 前驗證。下一步為確認 `design.md`，並取得 `architect` 與 `security` 簽核。

## 8. 2026-06-30 Apify sold-data amendment（已確認）

本節由使用者於 2026-06-30 明確確認，僅取代 eBay access失敗後的 comp provider與證據語義；其他安全、Manual Scan與不交易需求不變。

**RA1 — Experimental provider boundary**  
WHEN 系統查詢 recent sold evidence，THE SYSTEM SHALL 只透過`CompProviderPort`呼叫 Apify Community Actor，且不得把它標示為 eBay官方、authorized或production-ready。  
驗收測試：mock provider回應並驗證 normalized evidence的source/provenance與UI／文件標示。

**RA2 — Recognition-to-query handoff**  
WHEN recognition產生confirmed candidate，THE SYSTEM SHALL 以經控制字元移除、空白正規化且最長160字元的`display_name`作為Actor keyword，且不得上傳原始frame。  
驗收測試：以含控制字元與超長名稱呼叫adapter，斷言payload只有bounded keyword且不含frame bytes。

**RA3 — Disclosed sale semantics**  
WHEN Actor回傳有效USD sold listing，THE SYSTEM SHALL 將其標為`sold_transaction/sold_item_price`並保留`itemId`、`endedAt`、retrieval time及provider endpoint。  
驗收測試：以合法fixture斷言所有欄位與Money decimal normalization。

**RA4 — Best Offer exclusion**  
IF `isBestOfferAccepted=true`，THEN THE SYSTEM SHALL 排除該筆資料，不得把未揭露的accepted offer或asking price當作成交價。  
驗收測試：混合普通成交與Best Offer fixtures，斷言只有普通成交進入evidence。

**RA5 — Untrusted response validation**  
IF Actor response超過大小上限、不是dataset array，或item缺少有效USD正值、ID、title或ISO sale time，THEN THE SYSTEM SHALL 拒絕整份response或跳過無效item，且不得虛構資料。  
驗收測試：oversize、malformed、non-USD、invalid date、negative price與missing fields fixtures。

**RA6 — Secret handling**  
WHEN 呼叫Apify，THE SYSTEM SHALL 只從server environment讀取`APIFY_API_TOKEN`並透過Bearer header傳送，不得出現在URL、repo、Extension、log或error message。  
驗收測試：檢查request URL/header與missing-token no-network path，並執行secret scan。

**RA7 — Provider failures**  
IF Apify回傳401/403、408、429、其他4xx/5xx或transport timeout，THEN THE SYSTEM SHALL 分別映射為`COMP_AUTH_FAILED`、`COMP_TIMEOUT`、`COMP_RATE_LIMITED`或`COMP_PROVIDER_ERROR`。  
驗收測試：對每個status與timeout注入mock response並斷言stable code。

**RA8 — Minimum evidence**  
IF M6收到少於3筆有效sold references，THEN THE SYSTEM SHALL 回傳insufficient-evidence degraded result，不產生max bid或淨利。  
驗收測試：以0–2筆與3筆以上evidence驗證valuation gate；本項由M6交付。

**RA9 — Two-axis comp labels**  
WHEN 人工標註sold listing quality，THE SYSTEM SHALL 分別記錄`expected_candidate_match`（listing是否包含目標商品identity）與`expected_valuation_eligible`（該成交價是否可直接作為單一卡裝目標商品估值證據），且`expected_valuation_eligible=true`時`expected_candidate_match`必須為true。  
驗收測試：strict v2 dataset loader接受兩軸合法case，拒絕未知欄位、非boolean值、重複case ID及`valuation_eligible=true/candidate_match=false`。

**RA10 — Two-stage quality evaluation**  
WHEN 對v2 sold-comp dataset執行離線評測，THE SYSTEM SHALL 分別以production identity threshold評估candidate-match，以identity通過且title eligibility policy通過評估valuation-eligible，並各自輸出confusion matrix、precision、recall、F1與錯誤case IDs。  
驗收測試：使用同時包含identity錯誤與lot／loose等valuation hard negative的fixture，斷言兩軸metrics及錯誤case IDs可獨立驗證。

**RA11 — Versioned confirmed title eligibility**  
WHEN production判斷sold title是否可進入估值，THE SYSTEM SHALL 使用版本化`sold-title-v2`規則排除`lot`、`2-pack/2-pk`、`pick your`與`choose your`；若candidate name本身明示相同商品型態則不得僅因該型態字詞排除。  
驗收測試：參數化驗證四類排除、candidate-name同型態例外，以及未列入v2排除詞的普通單品title。

**RA12 — Structured identity profile**  
WHEN recognition candidate提供`identity_anchors`或`identity_aliases`，THE SYSTEM SHALL 以bounded、大小寫不敏感的token matching判斷listing identity；所有anchors皆命中或任一完整alias命中時通過，profile存在但未命中時不得退回generic overlap；未提供profile時維持既有0.75 token-overlap fallback。  
驗收測試：驗證anchor全命中、缺一anchor、alias命中、profile miss不fallback、無profile fallback及bounded輸入。

## 9. 2026-07-01 PicImageSearch recognition amendment（已確認）

本節由使用者明確選擇 PicImageSearch 路徑後加入。它取代「本機模型＋catalog」作為目前 PoC 的 live recognition 方向；既有 Manual Scan、不得交易、provider-neutral port 與 fail-closed 要求不變。

**RA13 — Experimental reverse-image provider boundary**  
WHEN live recognition 執行，THE SYSTEM SHALL 只透過 `RecognitionPort` 呼叫 pin 版 PicImageSearch 的 Google Lens adapter，並在 UI、API 證據與文件中標示為非官方、實驗性 reverse-image search，不得宣稱為 Google 授權 API 或校準過的 CV 模型。  
驗收測試：注入 fake PicImageSearch response，斷言 adapter metadata、mode 與候選輸出；production code 不依賴 demo manifest 或 catalog。

**RA14 — Manual frame disclosure and no catalog**  
WHEN 使用者以 Manual Scan 提交 live frame，THE SYSTEM SHALL 只把 bounded JPEG／WebP bytes 直接送往固定的 Google Lens endpoint，不建立公開圖片 URL、不寫入 catalog、不持久化 frame，且 auto mode 不得觸發外部呼叫。  
驗收測試：fake client 斷言輸入只有 frame bytes；空白、超過 5 MiB 或非手動流程皆在呼叫前拒絕。

**RA15 — Bounded untrusted result normalization**  
WHEN PicImageSearch 回傳結果，THE SYSTEM SHALL 最多讀取前 10 筆具非空 title 的結果，移除控制字元、正規化空白、將每個 title 限制為 160 字元，且不得把 provider HTML、result URL 或 thumbnail 寫入 ScanResult／log。  
驗收測試：以超量、控制字元、空 title 與惡意 URL fixture 驗證 bounded candidate normalization 與無 URL 洩漏。

**RA16 — Consensus confidence and low-confidence valuation warning**
WHEN adapter 形成候選，THE SYSTEM SHALL 以版本化、deterministic 的 title-token consensus 計算 FlipRadar 自有 identification confidence；該分數只表示結果一致性，不是 Google confidence。Top-1 未達 0.60 時仍可查 comp／valuation，但必須回傳低信心高風險 warning；空結果仍不得查 comp。
驗收測試：高一致、低一致及空結果 fixtures 分別產生 confirmed、warning valuation 與 unsupported，候選排序與分數可重複。

**RA17 — Timeout and safe degradation**  
IF PicImageSearch／Google Lens timeout、network error、parser error或 malformed response，THEN THE SYSTEM SHALL 映射為 `RECOGNITION_TIMEOUT` 或 `RECOGNITION_ERROR`，不得查 comp、不得繞過 CAPTCHA、不得在同一次 scan 無限重試。  
驗收測試：注入 timeout 與一般 exception，斷言 stable error code、retryable semantics 與 comp call count 為零。

**RA18 — Provider volatility gate**  
WHEN PoC 宣稱 live recognition 可用，THE SYSTEM SHALL 以使用者有權提供的真實 frames 執行 golden eval，記錄 Top-1／Top-K／abstain、cold latency 與 provider failure；PicImageSearch adapter 單元測試通過不等同 G3 通過。  
驗收測試：eval evidence 必須含逐樣本結果、adapter/package version、時間戳與失敗分類；缺少真實 frame 時維持 NOT RUN。

**RA19 — Google Image engine fallback**  
IF PicImageSearch Google Lens engine在live frame持續回傳0 candidates，THEN THE SYSTEM SHALL 可在相同`RecognitionPort`下改用PicImageSearch `Google` engine的bytes upload，且只執行單次bounded search、不載入thumbnail／pagination、不接受caller URL，並沿用RA15–RA18 normalization、consensus、abstention與provider-volatility gates。  
驗收測試：fake Google response驗證Top-3、0.60 confirmed threshold與低信心warning；destination只允許Google HTTPS hosts；live spike須與Lens結果分開記錄。

**RA20 — Bing engine bounded spike**  
IF Google Lens與Google Image engines皆在live spike回傳0 candidates且使用者明確授權Bing frame disclosure，THEN THE SYSTEM SHALL 可選用PicImageSearch `Bing` engine的upload＋insights流程，整體hard deadline為3秒、destination只允許`www.bing.com`、不接受caller URL、不輸出BCID／result URL／thumbnail，並只以best guess、entity、related query與result title形成bounded consensus。  
驗收測試：fake Bing response驗證欄位映射、最多10 titles、0.60 confirmed threshold、低信心warning、timeout/error與無敏感provider metadata輸出。

**RA21 — Custom Search API non-replacement decision**  
IF Google Custom Search JSON API／Programmable Search Engine被評估為recognition provider，THEN THE SYSTEM SHALL 不得把它視為frame-to-product-name替代方案，因其`cse.list`只接受文字`q`查詢且request body必須為空；`searchType=image`僅代表回傳文字查詢的圖片結果，不代表reverse-image upload。  
驗收測試：設計文件需記錄官方限制、新客戶不可用／2027-01-01 sunset風險與替代路徑；實作不得新增任何把captured frame送往Custom Search的adapter。

**RA22 — Google Cloud Vision Web Detection candidate spike**  
IF PicImageSearch engines無法從live frame產生usable candidates且使用者核准Google Cloud frame disclosure，THEN THE SYSTEM SHALL 可在`RecognitionPort`下新增Google Cloud Vision Web Detection／Text Detection adapter，直接提交bounded JPEG／WebP bytes至官方Vision API，並只使用bounded `bestGuessLabels`、`webEntities.description`、OCR文字與安全normalized text形成candidate consensus；不得使用Product Search catalog。  
驗收測試：fake Vision response驗證Web/Text fields normalization、最多10 candidates、confidence mapping、timeout/error fail-closed、無URL／page payload輸出；live啟用前需確認ADC或service-account credentials只從server environment讀取。

**RA23 — Managed Lens SERP provider spike**  
IF 使用者選擇SerpApi或Scrapeless Google Lens API作為recognition provider，THEN THE SYSTEM SHALL 先經`RecognitionPort`包裝為單一明確provider，不得與PicImageSearch／Cloud Vision自動fan-out；API key只從server environment讀取，且只讀bounded visual/product match titles與必要價格文字，不輸出provider URLs、thumbnails、raw JSON或search archive IDs。  
驗收測試：fake SerpApi／Scrapeless response驗證visual/product match normalization、最多10筆candidate text、0.60 confirmed threshold、低信心warning、timeout/error fail-closed與空候選時comp call count為零。

**RA24 — Frame staging URL gate**  
IF selected Lens SERP provider只接受image URL而不接受直接bytes upload，THEN THE SYSTEM SHALL 不得把Extension frame寫入repo、public bucket或長期可存取URL；必須先實作TTL短、不可列目錄、scan後刪除或自動過期的server-side staging URL，且staging host與provider destination皆需allowlist。  
驗收測試：unit/integration fake staging service驗證TTL、single-scan scope、cleanup、URL不進ScanResult/log；缺少staging設定時adapter啟動失敗而非降級為不受控public URL。

**RA25 — Provider fallback chain evaluation hold**
IF recognition provider fallback chain is proposed, THEN THE SYSTEM SHALL treat it as an evaluation-only backlog item and SHALL NOT automatically fan out or sequentially disclose the same frame to multiple providers in the current PoC.
Future implementation requires a separate decision record covering provider order, per-scan call limits, added latency budget, per-provider cost, frame disclosure/retention terms, user-visible consent or configuration, and failure semantics.
驗收測試：設計文件必須記錄fallback chain暫緩；任何新增自動fallback/fan-out adapter或同一scan多provider frame disclosure的實作，若缺少獨立ADR與使用者確認，應被review阻擋。

## 13. 2026-07-03 PRD v2 speed-first amendment（已確認方向）

本節承接 `FlipRadar Product Requirements Document.pdf` v2.0 與使用者後續確認；目標是從「等待單一完整結果」演進為「直播競標期間先交付可用決策，再逐步補強證據」。本節不取消既有不交易、不自動出價與資料最小化邊界。

**RA26 — Sold listings and active listings evidence separation**
WHEN 系統同時或分別取得 sold listings 與 active listings，THE SYSTEM SHALL 將兩者分成不同 evidence lane、不同 UI section 與不同 confidence；不得混池、不得把 active listing 稱為 sold comp、market value 或歷史成交。
驗收測試：固定 response 同時含 sold 與 active evidence 時，schema／UI 分別顯示 Sold Listings 與 Active Listings；禁詞測試確認 active 區塊沒有 market value／sold comp／成交價文案。

**RA27 — Sold-first valuation fallback rule**
IF sold listings 足以支援估值，THEN THE SYSTEM SHALL 以 sold listings 產生 primary valuation；即使 recognition confidence 低於 0.60，也可輸出估值，但必須顯示商品身份低信心 warning。
IF sold listings 不足但 active listings 足夠，THEN THE SYSTEM SHALL 只輸出 fast estimate／asking proxy／approximate bid，並顯示 active-listing risk warning；不得稱為 final valuation 或 market value。
IF sold listings 與 active listings 都不足但 recognition 有候選，THEN THE SYSTEM SHALL 只顯示 recognition candidates 與 confidence，不輸出 max bid。
驗收測試：三組 fixture 分別覆蓋 sold-available、active-only、recognition-only；斷言金額欄位、label、warning 與 confidence lane 符合上述規則。

**RA28 — Progressive result contract**
WHEN scan 被建立，THE SYSTEM SHALL 支援 progressive result model，使前端能在 recognition、fast estimate、sold valuation 等階段逐步更新 UI，而不是等待全部 provider 完成後才顯示第一個有用結果。
驗收測試：fake slow sold provider 情境下，前端先收到 recognized 或 fast_priced 狀態並顯示候選／active proxy；sold provider 完成後再更新 Sold Listings 區塊，且 late response 不覆蓋較新的 scan。

**RA29 — Session cache is temporary, not a catalog**
WHEN session cache 被導入，THE SYSTEM SHALL 將其限制為直播 session 內的短TTL快取；cache key 可包含 perceptual image hash、recognition result 與 normalized keyword，cache content 可包含 recognition result、sold listings、active listings、fast estimate、final valuation與provider latency；不得把它擴張為長期商品資料庫或catalog。
驗收測試：cache TTL、manual invalidation、no-repo persistence、no-cross-session leakage 與 provider latency metadata 均有測試；過期後必須重新查詢provider。

**RA30 — Speed-first latency tiers**
WHEN progressive architecture enabled，THE SYSTEM SHALL 以 Initial Decision `<2s`、Fast Estimate `<4s`、Complete Valuation `<8s` 作為 PRD v2 目標；未達標時仍需回傳可解釋的 partial/degraded state。
驗收測試：以 fake provider latency 執行 E2E，斷言 recognized/initial decision、fast estimate 與 final valuation 各自落在目標budget或誠實降級。

**RA31 — Managed shopping active-price provider candidates**
IF active listings provider使用SerpApi Google Shopping Light API或Serper Shopping API，THEN THE SYSTEM SHALL 將其視為`active_listing_proxy`來源，只能用於Active Listings lane與asking proxy／approximate bid，不得與Sold Listings混池，也不得稱為sold price、market value或歷史成交。
驗收測試：fake SerpApi Shopping Light與Serper Shopping response皆正規化為`active_listing_proxy/active_asking` evidence；UI只填Active Listings區塊，且禁詞測試確認沒有sold／market-value文案。

**RA32 — Lens-to-shopping chained provider boundary**
IF 系統使用Lens/Image Lens先取得候選商品名稱再呼叫Shopping API查active price，THEN THE SYSTEM SHALL 將兩次provider call視為同一scan內的明確chain，最多使用Top-1或少量bounded候選query，記錄各階段latency與provenance，且不得自動fan-out到多個recognition providers或多個shopping providers；URL-only Lens仍必須遵守RA24 staging gate。
驗收測試：fake chain驗證Top-N query cap、provider call count、separate recognition/active evidence provenance、timeout partial degradation與staging cleanup；低信心候選仍可查active proxy但必須顯示identity warning。

**RA25 — Ephemeral staging cleanup and latency budget**  
WHEN URL-only Lens provider path啟用，THE SYSTEM SHALL 將staged frame視為single-scan ephemeral cache：不得落本機硬碟、不得寫入瀏覽器storage／repo／log／ScanResult，TTL預設不得超過60秒，provider request完成、timeout或error時皆必須在`finally`路徑嘗試立即清除，且metrics需分開記錄staging latency與provider latency。  
驗收測試：fake provider success、timeout與exception皆觸發cleanup；assert staged bytes與URL未進任何API response/log fixture；performance evidence輸出staging_ms、provider_ms與total_ms。

**RA26 — Third-party extension repository as reference-only**  
IF `dessant/search-by-image`或類似GPL browser-extension repo被用於方案研究，THEN THE SYSTEM SHALL 僅把其search modes、engine matrix與upload/capture UX作設計參考，不得直接複製GPL source code或把它視為server-side recognition provider；任何採用的engine仍需通過`RecognitionPort`、provider disclosure與bounded result normalization。  
驗收測試：review evidence需記錄license、repo用途與不可直接導入原因；實作diff不得包含該repo source copy。
