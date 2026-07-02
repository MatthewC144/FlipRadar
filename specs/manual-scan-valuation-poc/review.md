# Manual Scan Valuation PoC — Lean MVP QA Review

> 日期：2026-07-01  
> 範圍：M1–M10；以 2026-06-30 Apify／sold-basis amendment 為現行 comp contract  
> Verdict：**FAIL — G3 不放行**

## 1. 結論

M1–M10的fixture scope已完成：unpacked production Chrome在真實Whatnot頁通過native click／capture／paired Agent的誠實degraded path，隔離fixture build則通過完整valuation與241.0ms cold第一掃。Sold-comp離線閉環現已涵蓋182筆／10品項；pre-registered JHW21 profile holdout的candidate F1為1.0、valuation F1為0.9655。PicImageSearch live adapter現已通過離線測試但尚未送出真實frame；live Apify cold attempt曾在8秒client budget下timeout，真實frame golden eval也未執行。依全有或全無閘門，G3與live MVP仍不可宣稱驗收完成。

M9 fixture scope PASS不構成對live CV、provider quality或G3的豁免。

## 2. 本輪回歸

| Gate | 結果 |
|---|---|
| Authored/generated contract drift | PASS（1） |
| Contracts與Extension typecheck | PASS |
| Frontend Vitest | PASS（14） |
| Backend／security／eval unittest | PASS（68） |
| Python lockfile offline check | PASS（50 packages resolved） |
| Extension production＋E2E builds | PASS（Vite 8.0.16；manifest isolation PASS） |
| Agent wheel inspection | PASS（模組、demo artifacts與`uvicorn==0.49.0` metadata存在） |

非阻擋警告：FastAPI TestClient目前觸發 Starlette/httpx deprecation warning，應在後續依賴升級時處理。

## 3. Requirements → evidence → result

| Requirements | 主要證據 | 結果 |
|---|---|---|
| R1–R5 Manual Scan／auto禁用／不讀pre-bid | frontend unit、Agent auto test、unpacked Chrome Whatnot＋fixture | **PASS / constrained**：native click、live-frame degraded與fixture complete均PASS |
| R6 LangGraph | graph unit/integration三節點順序與degraded routing | **PASS** |
| R7–R11／RA13–RA18 Recognition | provider-neutral port、checksum-pinned demo、PicImageSearch fake-response／abstain／error tests | **PARTIAL**：adapter離線PASS；live provider smoke與真實golden frame NOT RUN |
| R12–R16 Comp | eBay mock adapter、Apify amendment RA1–RA7、live connectivity與182筆／10品項relevance evidence | **PASS / experimental provider**：adapter與離線relevance閉環PASS；live cold latency另列FAIL |
| R17–R22 Valuation | sold policy unit與graph integration | **PASS**（現行sold-basis amendment） |
| R23–R25 UI | formatter/unit tests與unpacked Chrome fixture panel | **PASS**：complete與degraded Chrome states均已觀察 |
| R26–R28 Security | loopback outer guard、session、secret／permission／network／no-transaction gates | **PASS / constrained**：Lean gates PASS；獨立完整security review deferred |
| R29–R31 Frame／golden governance | synthetic fixture checksum與即時frame cleanup paths | **PARTIAL**：真實30-frame rights manifest、PII redaction與golden seed NOT RUN |
| R32–R35 Correlation／telemetry／timeout | contracts、graph timings、bounded provider calls與sanitized static gates | **PARTIAL**：基本路徑 PASS；完整telemetry與deadline threat matrix deferred |
| R36 Cold `<10s` | browser fixture 34.6ms；Apify live cold evidence | **FAIL**：fixture-only PASS；首次live Actor attempt 8,129ms後`COMP_TIMEOUT` |
| R37–R38 Golden quality baseline | 182筆／10品項comp labels；JHW21 pre-registered profile holdout；recognition golden仍缺 | **PARTIAL**：comp coverage與profile holdout PASS；真實frame recognition golden NOT RUN |
| RA1–RA7 Apify adapter | mock suite、provenance／Bearer／limits／error mapping、live smoke | **PASS / experimental**：connectivity PASS；不代表官方授權或production readiness |
| RA8 Minimum sold evidence | 0–2筆degraded與≥3筆valuation tests | **PASS**；live relevance quality為provisional FAIL |

## 4. Findings與回退路徑

1. **Resolved — Chrome E2E**：unpacked Chrome的真實Whatnot degraded path、完整fixture valuation與重啟後第一掃均通過；cold click→final為241.0ms。此結果只證明fixture/demo path，不代表live CV或live Apify。
2. **Blocking — live latency**：Apify cold attempt已出現timeout；不得以第二次5,292ms成功覆蓋第一次失敗。Sold-comp relevance已完成182筆／10品項離線閉環，但仍需回到Phase 2／M5A評估Actor非同步執行與deadline配置。
3. **Major — live recognition未驗證**：PicImageSearch Google Lens adapter已完成，但尚無具權利證據的真實Hot Wheels golden set，且非官方HTML parser可能隨上游變更。須以有權使用的真實frames執行Task 48 smoke／golden評測；失敗則回Phase 1／2調整，不得以離線fake tests放行。
4. **Minor — TestClient deprecation**：目前不影響功能，但依賴更新前應加入相容性處理。

2026-07-01 remediation進度：已建立使用production identity/title policy的sold-comp relevance runner、strict JSONL schema與synthetic hard-negative test；137筆live labels及58筆blind二審也已執行。Harness PASS，但live quality仍FAIL，不改變本review的FAIL verdict。

2026-07-01 live eval更新：137筆首輪labels、58筆blind二審及8筆具理由的policy裁決已執行。最終provisional結果為precision 0.7368、recall 0.7467、F1 0.7417，仍判定FAIL；Notes揭露candidate search relevance與sold-price valuation eligibility需拆為兩軸，且只有8/10品項。此結果加強而非解除data-quality blocker。

2026-07-01 two-axis remediation更新：v2 strict schema、獨立雙軸runner、synthetic fixture與tests已完成，完整backend/security/eval回歸55 PASS；137筆blind雙軸工作簿已產生但尚未人工標註，因此live v2 quality仍為PENDING，G3 verdict不變。

2026-07-01 confirmed-rule labeling更新：依final human labels與使用者確認的valuation title rule完成137/137雙軸labels。Candidate precision 0.7143／recall 0.8／F1 0.7547；valuation precision 0.7368／recall 0.7568／F1 0.7467，判定LIVE FAIL；且仍只有8/10品項。Task 41技術交付完成，不解除Task 40 data-quality blocker或G3 FAIL。

2026-07-01 sold-title-v2更新：production與v2 evaluator已對齊confirmed title forms，v1函式保留供歷史重跑。0.75 identity threshold不變；valuation precision提升至0.7895、recall 0.8108、F1 0.8000，完整回歸56 PASS。Identity precision仍0.7143，且只有8/10品項，因此live quality與G3仍FAIL。

2026-07-01 identity-profile更新：Candidate contract、Apify與v2 evaluator已支援bounded anchors/aliases及profile-miss fail-closed；dev profiles將candidate F1提升到0.8690、valuation F1提升到0.8944。Contract drift、frontend 14、backend/security/eval 59與雙端typecheck PASS。但profiles使用同一8品項資料設計，非holdout；兩品項缺失與variant ambiguity仍在，故G3不變。

2026-07-01 holdout retry更新：在額外US$0.26硬上限內，HRV90成功取得27 titles，HKC76再次timeout；coverage成為9/10。HRV90 blind雙軸labels尚為0/27，因此profile泛化仍NOT RUN，G3不變。

2026-07-01 HRV90 holdout更新：27/27 blind labels已凍結；frozen no-profile fallback兩軸precision 1.0、recall 0.8333、F1 0.9091。因HRV90無pre-registered profile，structured-profile泛化仍NOT RUN；HKC76缺失使coverage只有9/10，故G3不變。

2026-07-01 JHW21 replacement holdout更新：query前凍結`koenigsegg`＋`cc850` profile，18/18 blind labels完成。Profiled candidate P/R/F1全1.0；valuation P/R/F1為0.9333/1.0/0.9655。三份資料合計182筆／10品項，Task 40/45離線閉環完成。唯一valuation FP為五車`Set`，不以本holdout立即調policy。G3仍因live CV、Apify cold timeout及真實frame golden eval維持FAIL。

2026-07-01 PicImageSearch更新：使用者明確選擇非catalog的外部reverse-image路徑；`PicImageSearch==3.12.11`、bytes-only adapter、`title-consensus-v1`、0.80 abstention、固定endpoint allowlist與recognition error routing完成。Agent 68、contract 1、Extension 14、雙端typecheck/build與Agent wheel均PASS。未送出真實frame；Task 48與G3仍為NOT RUN／FAIL。

2026-07-01 PicImageSearch live spike更新：真實直播frame首次與`related_searches` remediation重測皆回HTTP 200但0 candidates；兩次均安全停止於recognition，未呼叫Apify。Upstream pinned/open issue #341記錄相同Google Lens空結果問題且無關聯fix。PicImageSearch provider path裁定LIVE FAIL，回Phase 1選替代vision provider；不得以繼續放寬selector、降低0.80門檻或重複送圖放行。

2026-07-02 Google Image fallback更新：獨立`PicImageSearch.Google` adapter通過70個離線tests，runtime health確認`picimagesearch-google-image-3.12.11-title-consensus-v1`，但真實frame仍為HTTP 200／0 candidates。Task 49實驗完成、verdict FAIL；未查Apify。其他PicImageSearch engines屬新的frame disclosure provider，不自動串成fan-out fallback。

## 5. 解鎖清單

- 對合法的真實carded Hot Wheels frame執行Whatnot manual flow；不保存未授權frame。
- 以新的獨立資料驗證下一版`set/multipack` title policy；不得回頭調整本次JHW21 holdout結果。
- 決定live Actor latency策略並重新執行cold protocol；被納入驗收的每次scan皆須在10秒內完整或誠實降級。

## 6. Gate verdict

- M1–M8：PASS
- M9：**PASS / fixture scope**
- M10文件產出：PASS
- G3：**FAIL；不得進入MVP acceptance或Phase 4**
