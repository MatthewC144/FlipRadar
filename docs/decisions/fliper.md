# Fliper Manual Scan MVP — Decision Record

> 最後更新：2026-07-01  
> 模式：**Lightweight Industrial MVP / Lean Industrial**  
> 狀態：Execution decisions captured；尚無 MVP build/test verdict

## 來源

- 執行入口：[MVP brief](../../specs/manual-scan-valuation-poc/mvp-brief.md)
- 完整追溯：[confirmed requirements](../../specs/manual-scan-valuation-poc/requirements.md)、[confirmed design](../../specs/manual-scan-valuation-poc/design.md)、[原 33-task backlog](../../specs/manual-scan-valuation-poc/tasks.md)
- 既有完整取捨：[Full Spec decision record](manual-scan-valuation-poc.md)

若 MVP brief 與既有產品／安全禁區衝突，以 confirmed 規格較嚴格者為準。

## 已確認選擇

| 選擇 | 原因 | 替代方案 | 影響 |
|---|---|---|---|
| Chrome MV3 + 本機單一 Python Agent | 保持 Extension／server 邊界，provider secret 不進 Extension | 全部放 Extension；Spring Boot／遠端服務 | 需本機啟動與 readiness；不引入 production infra |
| LangGraph 固定三節點 | 保留可測編排，估值仍 deterministic | 寫死 pipeline；LLM 估值 | 多一層編排，但 nodes 與 early exits 可獨立測試 |
| Provider-neutral recognition／comp ports | MVP adapter 可替換，不讓 eBay schema 洩漏至 graph | Graph 直接依賴 provider response | 支援 fixture-first；未來 sold adapter 不必改 base graph |
| Apify experimental sold provider | eBay Developer application遭拒；使用者確認先用Community Actor驗證sold-data流程 | 停留fixture；自建crawler；手動匯入 | 可取得keyword-based recent sold evidence，但不代表eBay官方授權或production合規 |
| 排除Best Offer結果 | Actor明示此類`soldPrice`其實是asking price | 當成成交價或任意估算accepted offer | 降低樣本數但避免虛假成交證據 |
| SoldTransactionValuationPolicy v1 | 未過濾live結果US$1.99–49.00，不能直接估值 | raw median；沿用active proxy policy | identity≥0.75、title exclusions、Tukey IQR後至少3筆；sold haircut=0、confidence cap=0.90 |
| Text-only normalized decision panel | 第三方title是不可信輸入，且MVP需避免stale金額誤導 | render raw provider HTML；只顯示candidate | 只用`textContent`顯示contract欄位；degraded清空金額，generation gate忽略late response |
| Per-launch loopback pairing | localhost不是信任邊界，任意網頁可能嘗試呼叫Agent | 無auth localhost；把固定secret打包進Extension | Host+exact Origin+session header三者皆須匹配；token只在server env與`chrome.storage.session` |
| Fixture-first vertical slice | Live credential、model/catalog 或 capture 尚未就緒時仍可驗證產品迴圈 | 等所有 Full Industrial preconditions 完成才開發 | 必須標記 `fixture mode`／`demo recognition`，不得宣稱 live capability |
| Versioned deterministic valuation | 費用與 haircut 是已確認的情境參數，不是官方費率 | Prompt/LLM 算術；硬編未回顯參數 | 可重複測試；結果只代表 policy v1 情境 |
| M10可記錄FAIL但不可豁免M9 | QA文件本身可在缺口存在時完成；把文件完成等同產品通過會破壞全有或全無閘門 | 等Chrome環境出現前不產生review；把fixture視為Chrome PASS | 先留下可追溯阻擋與解鎖清單；M9、G3及MVP acceptance仍維持FAIL |

## MVP 不可跨越的邊界

- Manual Scan only；無 auto/background scan。
- 不讀 Whatnot pre-bid DOM。
- 無自動出價、下單或交易 endpoint/tool。
- Repo不自建crawler、CAPTCHA或反爬規避；第三方Actor固定標示experimental provenance。
- Credential 僅來自 Agent server environment，不進 repo、Extension、logs 或 fixtures。
- Quality與IQR後有效sold references `<3` 時不產生 primary valuation。
- Live capability 未通過相應 precondition時只能使用明確標記的 fixture/demo path。

## Deferred reviews

以下依 [MVP brief §3](../../specs/manual-scan-valuation-poc/mvp-brief.md) 延後至 vertical slice 後按風險與履歷價值恢復；`deferred` 不代表完成或取消：

- 原 Task 1–7 的完整多方 precondition dossier與全套簽核。
- 完整 model supply-chain SBOM、isolated worker hardening與 artifact canary matrix。
- 全量 loopback DNS-rebinding／CSRF threat suite。
- 完整 `tabCapture` DPR/zoom/fullscreen/occlusion矩陣。
- 30-frame／10-item golden set、rights pipeline與 connected-component split。
- Parser fuzz/decompression-bomb suite與每個安全 control 的獨立 evidence。
- p50/p95/max benchmark及所有 golden frames `<10s` gate。
- 多輪 architect/security/performance review與 Phase 4 evolve。

既有 design 曾取得 architect/security sign-off；模式切換後的 MVP 實作尚未接受新的 architect/security/performance review，不能沿用舊簽核宣稱新 build 已驗證。

## MVP 驗收路徑

以 `mvp-brief.md` M1–M10 為順序，最低出口是：

- Unit、contract、integration與一條 unpacked Chrome E2E 全綠。
- Fixture vertical slice 可重複，且 UI 明確標記 fixture／experimental provider。
- 有`APIFY_API_TOKEN`時才執行付費live Actor smoke；無token不得宣稱live provider完成。
- 代表性 cold run記錄結果；完整 performance gate deferred。
- `qa` 產生 PASS/FAIL review，之後才由 `doc_curator` 更新 evidence。
