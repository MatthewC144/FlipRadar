# FlipRadar Project Log

> 最後更新：2026-08-09
> 對應 commit：見 Git history；本檔保留早期未初始化 Git 時期的原始紀錄。

## 2026-08-08 — Dataset collection runtime：disable late sold while collecting AI scan cases

- 使用者確認目前仍要繼續 collect dataset，因此保留 `FLIPRADAR_ENABLE_SCAN_DATASET_COLLECTION=1`。
- 觀察最近 scan timings 後，確認 live scan 變慢主因是 dataset collection 會額外記錄四個 variant，其中 `full_multimodal_verifier` 常見 5–16 秒；Active pricing 本身多數約 0.8–3 秒。
- 決策：資料收集期間先關閉 live late-sold / Apify sold listing refresh，避免 Apify background sold lane 造成 scan job 長時間 pending 或干擾連續收集體感。
- 決策補充：dataset collection 仍需要讓 provider 有足夠時間完整回傳，但不應無限卡住，因此本機 collection runtime 將 Serper Lens 與 OpenAI Identity AI timeout 都改為 40 秒。
- 實作：
  - provider selector 支援 `FLIPRADAR_SOLD_PRICE_PROVIDER=disabled|off|none`，此時 active provider 仍可使用，但 `late_sold_provider=None`。
  - 本機 `.env` 改為 `FLIPRADAR_SOLD_PRICE_PROVIDER=disabled`，dataset collection 與 `identity_ai` 仍保持啟用。
  - 本機 `.env` 設定 `FLIPRADAR_SERPER_LENS_TIMEOUT_SECONDS=40`、`FLIPRADAR_OPENAI_IDENTITY_TIMEOUT_SECONDS=40`，避免單筆 scan 無限停在 Scanning。
  - `.env.example`、`docs/provider-budget-policy.md`、`docs/runbooks/local-agent-pairing.md` 補上 sold-disabled 語意。
- 邊界：這是 dataset collection mode 的 runtime 開關；正式產品若要 sold market value，仍可切回 Apify sold provider。

## 2026-08-08 — AI strategy：Evidence AI deferred, dataset collection target expanded

- 根據使用者產品判斷，Evidence AI 不再作為近期主線功能推進：
  - 常見車款在 Identity AI 產生合理 pricing keyword 後，多數 active listing 已可由 deterministic guardrails 處理。
  - 熱門/重複製造/多系列 Hot Wheels casting 的錯誤多集中在長尾 variant：STH/TH/RLC、premium/mainline、年份、顏色、card、custom/error/loose/set 等。
  - Evidence AI 在這些長尾問題上標注成本高、延遲/成本高，且不一定比 deterministic guardrails 穩定。
- 新增 `docs/decisions/evidence-ai-research-deferral.md`：
  - 保留 Evidence AI abstraction 與測試 seam。
  - live scan 繼續使用 deterministic evidence relevance。
  - 近期主線改為 Identity AI + deterministic guardrails + UX risk disclosure。
- dataset 策略調整：
  - `target_case_count` 從 100 調整為 120，產品語意為 100–120 case collection window。
  - 後續繼續記錄 layered AI scan cases；新資料維持 `pending_human_label`。
  - broad evidence-row labeling 延後，等 dataset 達 100–120 且有足夠 hard negatives 後再做人工標注與 focused benchmark。
- 更新 `ai-agent-system-deep-dive.md`、`ai-agent-verifier-guide.md`、`evidence-labeling-priority-plan.md`、`.env.example`、real noisy scan dataset README/manifest，讓文件與 runtime default 一致。

## 2026-08-08 — Docs cleanup：documentation index and obsolete MVP doc removal

- 新增 `docs/README.md` 作為文檔入口，將目前文檔整理為 Read first、Product/Architecture、Benchmarks/Checklists、Decisions、Runbooks/RFCs、Evidence。
- 保留所有 AI、LangGraph、eval、provider、pricing-safety、architecture 相關文件，包含 `ai-agent-system-deep-dive.md`、AI hardening PRD、AI verifier guide、real noisy scan eval evidence。
- 刪除本機 OS artifact：`docs/.DS_Store`、`docs/evidence/.DS_Store`、`docs/evidence/ai-evals/.DS_Store`。
- 刪除早期 typo 命名且已被後續 production-oriented docs 取代的 `docs/decisions/fliper.md` 與 `docs/evidence/fliper-mvp.md`；早期歷史仍保留在 Git history 與 `PROJECT-LOG` 中。

## 2026-08-08 — AI eval hardening：evidence labeling priority plan

- 盤點既有 `real-noisy-scan-evidence-labeling-queue`：
  - evidence rows：812。
  - cases with evidence：42。
  - cases without evidence：9。
  - `human_expected_accepted`：目前 812 筆皆待人工標注。
- 新增 `docs/evidence/ai-evals/evidence-labeling-priority-plan.md`，定義最小可執行 evidence labeling slice。
- 決策：先不一次標完 812 rows；先處理最容易造成 valuation contamination 的 P0 3 cases / 93 rows：
  - `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70`：Custom '01 Acura Integra，custom / real-riders / high-price contamination。
  - `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41`：'62 Corvette Gasser，STH/RLC/high-price contamination。
  - `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76`：Birthday Burner Treasure Hunt，TH + extreme outlier contamination。
- 邊界：不使用 deterministic verifier、provider output 或 AI output 自動填 ground truth；`human_expected_accepted` 仍由人工標注決定。
- 後續 2026-08-08 AI strategy 決策已將此 plan 降級為 future focused benchmark plan；目前不把 93-row P0 labeling 當作近期 blocker。

## 2026-08-08 — AI agent production hardening：architecture deep dive artifact

- 根據 `docs/ai-agent-layer-production-hardening-prd.md` 補上面試導向的 AI system deep dive 文件：
  - 新增 `docs/ai-agent-system-deep-dive.md`。
  - 保留既有 51 筆 real noisy scan comparison baseline，不重新 merge 目前較新的未完整標注 dataset。
  - 彙整目前 AI eval 結果、routing trade-off、`identity_ai` 被選為 live default 的原因。
  - 明確區分已完成的 identity/query 層 benchmark，以及尚未完成的 evidence precision / recall / valuation contamination benchmark。
- 產品/架構決策：
  - AI 負責不確定性最高的 identity cleanup、evidence relevance、candidate verification。
  - deterministic code 持續負責 pricing policy、valuation arithmetic、max bid、安全降級與 no-auto-bid 原則。
  - live scan 目前維持 Identity AI only + deterministic Evidence/Candidate verifier；Evidence AI 與 Full multimodal 保留為 eval/experiment/manual-deep-verification 路徑。

## 2026-08-06 — AI agent production hardening：Identity AI selected for live identity cleanup

- 根據 51 筆 real noisy scan dataset/eval 與使用者產品取捨，正式收斂 live scan AI 策略：
  - 不把 `pricing-search-ready` 作為 runtime routing gate；它保留為 offline eval metric。
  - 不把 Evidence AI 放進目前 live default；該層對 price evidence selection 仍較不穩定，保留為 eval/experiment。
  - 不把 Full multimodal verifier 放進目前 live default；品質提升有限但同步延遲過高，保留給 manual retry / 高風險複查 / dataset collection。
  - 現階段 live scan 採用 Identity AI 作為 identity/title cleanup layer，重點改善 Lens title noise → pricing keyword 的最高槓桿問題。
- 調整 runtime provider selection：
  - `FLIPRADAR_IDENTITY_PROVIDER=identity_ai` 現在會選用 `OpenAIIdentityNormalizer`。
  - `FLIPRADAR_IDENTITY_PROVIDER=openai` 保留為 backwards-compatible alias。
  - 若 `OPENAI_API_KEY` 缺失或 provider runtime 失敗，仍 fallback 到 deterministic identity normalizer 並在 diagnostics 顯示 fallback reason。
- 本機 `.env` 已補 `FLIPRADAR_IDENTITY_PROVIDER=identity_ai`，重啟 agent 後 live scan 會使用 Identity AI；未改動任何 API key 值。
- 更新 `.env.example`、AI verifier guide、provider budget policy、local verification runbook、workflow architecture docs，將推薦配置改為 Identity AI only + deterministic Evidence/Candidate verifier。
- 驗證：
  - focused app/security/settings tests PASS：72 tests。

## 2026-08-06 — AI agent production hardening：conditional AI routing policy eval

- 接續 `pricing-search-ready` metric，新增離線 conditional routing policy eval，用既有 51 筆 real noisy scan dataset 模擬正式產品的 AI fallback 策略，不新增任何 provider/API 呼叫。
- 調整 `real_noisy_scan_comparison.py`：
  - 新增三種 routing policy：deterministic-only、deterministic→Identity AI、deterministic→Identity AI→Full multimodal。
  - 每個 policy 以 `pricing-search-ready` 作為 stop condition：前一層已足夠查價就停止，否則才進下一層。
  - 報告 selected variant counts 與 accumulated latency，避免只看單一 variant quality，忽略實際產品路徑的時間成本。
- Routing eval 結果（51 筆 identity-labeled cases）：
  - Deterministic-only：search-ready 23.5%，exact keyword 5.9%，平均累積延遲 1201ms，p95 2051ms。
  - Deterministic→Identity AI：search-ready 31.4%，exact keyword 9.8%，平均累積延遲 1202ms，p95 2053ms；12 筆停在 deterministic，39 筆進 Identity AI。
  - Deterministic→Identity AI→Full multimodal：search-ready 33.3%，exact keyword 11.8%，平均累積延遲 4989ms，p95 13541ms；12 筆停在 deterministic，4 筆停在 Identity AI，35 筆進 Full multimodal。
- 產品判斷：此 routing policy 只作為 offline eval/readout，不作為 runtime pricing-search-ready gate。Identity AI 是目前最划算的 live identity cleanup candidate；Full multimodal 有小幅 quality gain，但 latency trade-off 明顯，較適合高價/高風險商品、manual retry、或後台 dataset collection，而不是每次 scan 預設必跑。
- 驗證：
  - `test_real_noisy_scan_dataset` PASS：15 tests。
  - real noisy scan comparison CLI PASS，已更新 `comparison-report.json` / `comparison-report.md`。

## 2026-08-06 — AI agent production hardening：pricing-search-ready in 4-mode comparison

- 接續 replay metric，將 `pricing-search-ready` 正式納入四模式 AI comparison，不再只在 candidate-selection replay 中使用。
- 調整 `real_noisy_scan_comparison.py`：
  - 每個 variant result 新增 `pricing_search_ready`、`query_missing_tokens`、`query_extra_tokens`、`query_extra_token_rate`。
  - `variant_metrics` 新增 `pricing_search_ready_rate` 與 `average_query_extra_token_rate`。
  - `failure_category_triage` CSV / Markdown 新增各 variant 的 search-ready rate。
  - Review buckets 的 AI improvement/regression 判斷納入 search-ready，避免 exact keyword string difference 造成假 regression。
- 四模式 comparison 更新結果（51 筆 identity-labeled cases）：
  - Deterministic search-ready：23.5%。
  - Identity AI search-ready：31.4%。
  - Identity + conditional Evidence AI search-ready：31.4%。
  - Full multimodal verifier search-ready：33.3%。
  - Exact keyword 仍是 deterministic 5.9%、Identity AI 7.8%、Full multimodal 9.8%；search-ready 則更貼近 marketplace search 可用性。
- 產品判斷：AI agent layer 的提升在 search-ready metric 下更清楚：Identity AI / Full multimodal 不只是 exact keyword 稍微提升，也讓更多 case 進入「可拿去查價」狀態。不過 full multimodal 仍有明顯 latency trade-off（p50 約 7.9s）。
- 驗證：
  - `test_real_noisy_scan_dataset` PASS：15 tests。
  - real noisy scan comparison CLI PASS，已更新 `comparison-report.json`、`comparison-report.md`、`review-buckets.csv`、`failure-category-triage.csv`。

## 2026-08-06 — AI agent production hardening：pricing-search-ready replay metric

- 接續 candidate source quality replay 結果，修正 eval metric 本身的判讀問題：exact keyword accuracy 對 marketplace 查價太嚴格，會把 `hot wheels 65 dodge coronet car culture 1/5` 這種「多了可接受 collector fraction、但沒有少任何人工 critical token」的 query form difference 誤列為 regression。
- 調整 `candidate_selection_replay.py`：
  - 新增 `previous_pricing_search_ready` / `replayed_pricing_search_ready`。
  - 定義：missing critical tokens 為空，且 extra token rate ≤ 50%，即視為 pricing-search-ready。
  - CSV/JSON/Markdown 都輸出 search-ready rate、extra tokens、extra token rate。
  - Regression 判斷改為 material regression：若 replayed query 已 search-ready，單純 exact keyword/candidate 字串不同不再算 regression。
- Replay 結果更新（不呼叫 Serper/OpenAI/Apify/eBay）：
  - Evaluated cases：50。
  - Improved：11。
  - Material regression risks：0（上一輪 exact/form regression 2）。
  - Previous pricing-search-ready rate：24.0%；replayed pricing-search-ready rate：28.0%。
  - Previous average token recall：73.5%；replayed average token recall：80.2%。
  - Exact keyword accuracy 仍為 previous 6.0%、replayed 4.0%，但此 metric 現在被標記為輔助指標，不能單獨代表查價可用性。
- 產品決策：後續 identity/query eval 應同時看 exact keyword、critical-token recall、pricing-search-ready。Exact keyword 適合 regression fixture；pricing-search-ready 更接近真實 search/valuation 使用者旅程。
- 驗證：
  - `test_real_noisy_scan_dataset` PASS：15 tests。
  - candidate-selection replay CLI PASS，已更新 JSON/Markdown/CSV evidence。

## 2026-08-06 — AI agent production hardening：candidate source quality and safe context grafting

- 接續 replay 剩餘 regression，處理「top candidate 被 gate 擋掉後，selected candidate 車型較精準但丟掉 series/variant context」的問題。
- 調整 `workflow/identity_selection.py`：
  - 新增 safe blocked-context grafting。
  - 若被擋 candidate 是 set/assortment/page 類，但帶有高信號 context（例如 `Deutschland Design`、`Premium`），而 selected lower-ranked candidate 帶有更具體 casting（例如 `Mercedes Benz Sprinter HCJ96`），則只借用非 casting context。
  - 明確安全邊界：不借用 blocked candidate 的 casting/model text，避免拼出 Frankenstein query。
  - 只有同品牌、且 blocked/selected identity 文字有 shared make/model token 時才 graft。
- 調整 `identity.py`：
  - 清理 `Crazy 4 Diecasts`、`Buy Diecast Cars Online India` 等 store/page suffix noise。
  - 補 `HCJ96` code casing。
  - 保護 `Super Pursuit Mode`：`super` 在 `super pursuit` phrase 中是車型/version context，不應被當成 Super Treasure Hunt noise 移除。
- Replay 結果更新（不呼叫 Serper/OpenAI/Apify/eBay）：
  - Evaluated cases：50。
  - Improved：11。
  - Regression risks：2（上一輪 4），且剩餘兩筆 token recall delta 皆為 0、missing tokens 皆為空，屬 query form difference，不是實質 token loss。
  - Selection changed：32。
  - Top candidate blocked：4。
  - Previous average token recall：73.5%；replayed average token recall：80.2%。
  - Previous exact keyword accuracy：6.0%；replayed exact keyword accuracy：4.0%。
- 產品決策：candidate selection 不應只二選一使用某個 Lens title；對被擋 candidate 的高信號 context 可做 bounded graft，但必須保證不改 selected casting。這個策略比重跑 provider 或多模態 AI 更便宜，延遲接近零。
- 驗證：
  - `test_identity` + `test_workflow_identity_selection` PASS：36 tests。
  - candidate-selection replay CLI PASS，已更新 JSON/Markdown/CSV evidence。

## 2026-08-06 — AI agent production hardening：color/collector anchor policy + AI dataset readout

- 接續 high-impact variant confidence policy，處理 candidate-selection replay 剩餘 regression 中最明確的 color token loss：例如 `Hot Wheels 2000 Chevy Nomad Orange #196 NIB` replay query 缺少 `orange`。
- 調整 `identity.py`：
  - 新增 `_color_field_confidence()`，把 color confidence 從「單純 Lens confidence」改成「Lens confidence + explicit color text」。
  - 若 title 明確包含 low-risk color，且不是 STH/TH/Chase/RLC 這類高價/高誤判風險 rarity，color 可進 primary pricing query。
  - 若是 `Super Treasure Hunt` / `Treasure Hunt` / `Chase` / `RLC`，color 即使被偵測到仍保持 optional，避免高價 rarity 場景中把錯色也塞進查價。
  - Collector/identifier policy 保持保守：只收 `#123`、`3/12` 這類明確 identifier；不把所有裸數字都當 collector number，避免年份、比例、價格、listing rank 污染 query。
- Replay 結果更新（不呼叫 Serper/OpenAI/Apify/eBay）：
  - Evaluated cases：50。
  - Improved：10。
  - Regression risks：4（上一輪 6）。
  - Selection changed：33。
  - Top candidate blocked：4。
  - Previous average token recall：73.5%；replayed average token recall：79.4%。
  - Previous exact keyword accuracy：6.0%；replayed exact keyword accuracy：4.0%。
- AI agent dataset readout（基於 `comparison-report.json` 中已收集的 51 筆 identity-labeled cases）：
  - Deterministic exact keyword accuracy：5.9%；Identity AI：7.8%；Identity + conditional Evidence AI：7.8%；Full multimodal verifier：9.8%。
  - Deterministic average critical-token recall：72.1%；Identity AI：76.2%；Full multimodal verifier：77.6%。
  - Deterministic casting hit rate：76.5%；Full multimodal verifier：78.4%。
  - 結論：AI agent layer 有提升，尤其 Full multimodal 在 exact keyword / token recall / casting hit 都比 deterministic 好；但提升仍是「早期可觀察訊號」而非可宣稱 production-ready accuracy。主要瓶頸仍在 Lens candidate quality、variant/color exactness、以及 evidence/pricing label 尚未完整標注。
  - Trade-off：Identity AI 幾乎不增加 latency（目前 snapshots p50 約 2ms，很多是 cache/離線結果）；Full multimodal p50 約 7.9s、平均約 5.6s，品質較好但速度成本不適合作為每次 scan 的預設同步路徑。
- 驗證：
  - `test_identity` + `test_workflow_identity_selection` PASS：34 tests。
  - identity query-plan eval PASS：30/30 exact。
  - candidate-selection replay CLI PASS，已更新 JSON/Markdown/CSV evidence。

## 2026-08-06 — AI agent production hardening：high-impact variant confidence policy

- 接續 candidate-selection replay 中的 regression risks，優先處理 `Treasure Hunt`、`Super Treasure Hunt`、`Premium` 這類價格敏感 variant token。核心問題：Lens overall confidence 常偏低，但 title 文字裡的 explicit variant phrase 仍可能是強訊號；若完全跟 Lens confidence 綁死，會把 TH/Premium 留在 optional，造成 pricing query 低估高價 variant。
- 調整 `identity.py`：
  - 新增 `_rarity_field_confidence()`，把 rarity/variant confidence 從「單純 candidate confidence」改為 hybrid policy。
  - `Treasure Hunt`：若 title 明確包含 `treasure hunt`，即使 Lens confidence 低，也可達到 query threshold 並進 primary query。
  - `Premium`：若 title 明確包含 `premium`，尤其同時帶 `Car Culture` / `Boulevard` / `World Tour` / `Deutschland Design` 等 premium-context series，可進 primary query。
  - `Super Treasure Hunt`：提高 primary threshold；只有 explicit `super treasure hunt` 且 candidate confidence 夠高時進 primary。低信心 STH 仍留 optional，避免誤把普通車當 STH 推高估值。
  - `uncertain_fields` 改用各 variant 自己的 query threshold，而不是固定 0.75。
- 產品決策：這不是「所有高價詞都放回 primary」。本輪只允許有明確文字支持且風險可解釋的 variant 進 primary；顏色、collector number、First Editions 等仍保留為後續獨立政策。
- Replay 結果更新（不呼叫 Serper/OpenAI/Apify/eBay）：
  - Evaluated cases：50。
  - Improved：10（上一輪 9）。
  - Regression risks：6（上一輪 9）。
  - Selection changed：33。
  - Top candidate blocked：4。
  - Previous average token recall：73.5%；replayed average token recall：78.6%。
  - Previous exact keyword accuracy：6.0%；replayed exact keyword accuracy：4.0%。
- 剩餘 regression 主要集中在 color、First Editions、candidate source quality、collector number，而非 TH/Premium；下一步建議處理 color/series/collector-number confidence policy 或 candidate source quality。
- 驗證：
  - `test_identity` + `test_workflow_identity_selection` PASS：33 tests。
  - identity query-plan eval PASS：30/30 exact。
  - candidate-selection replay CLI PASS，已更新 JSON/Markdown/CSV evidence。

## 2026-08-06 — AI agent production hardening：candidate-selection replay evidence

- 接續 candidate-quality gate，新增離線 replay 工具，目的不是重跑 provider，而是把「目前最新 deterministic identity-selection code」套回已保存的 sanitized Lens candidates，量化 runtime rule 對歷史資料的改善與風險。
- 新增 `services/agent/src/flipradar_agent/candidate_selection_replay.py`：
  - 讀取 `services/agent/tests/fixtures/real-noisy-scans/manifest.json`。
  - 對每筆 labeled case 的 `recognition.raw_candidates` 重跑 `select_identity_for_pricing()`。
  - 比較舊 deterministic snapshot vs replayed selection：candidate 是否改選、top candidate 是否被 gate 擋、pricing keyword token recall 是否改善或退步。
  - 輸出 `candidate-selection-replay.json`、`candidate-selection-replay.md`、`candidate-selection-replay.csv` 至 `docs/evidence/ai-evals/real-noisy-scan-comparison/`。
- Replay 結果（不呼叫 Serper/OpenAI/Apify/eBay）：
  - Evaluated cases：50。
  - Selection changed：36。
  - Top candidate blocked：4。
  - Improved：9。
  - Regression risks：9。
  - Previous exact keyword accuracy：6.0%；replayed exact keyword accuracy：4.0%。
  - Previous average token recall：73.5%；replayed average token recall：76.9%。
- 決策調整：原本 candidate gate 把 `lot` 當作硬擋，replay 顯示這會錯殺 `Lot Of 2 - NEW` 但仍包含完整車名的 title，導致選到更差候選。因此本輪把 simple `lot` 從 candidate-selection hard block 移除；真正的 set/assortment/choose/pick/case-of 仍維持硬擋，`lot` 仍可在 pricing query / evidence valuation 層被清理或降權。
- 產品判斷：candidate selection gate 必須比 evidence valuation 更保守。Lens candidate 的 `lot` 可能是「帶有髒 wrapper 的有用 identity source」，不能等同於「可估值 evidence」。
- 後續風險：replay 仍顯示 Treasure Hunt / Premium / collector number 等高價 variant 在 exact keyword 上有 regression risk；下一步應獨立做 high-impact variant confidence policy，而不是把所有高價詞無條件放回 primary query。
- 驗證：
  - `test_workflow_identity_selection` + `test_real_noisy_scan_dataset` PASS：22 tests。
  - candidate-selection replay CLI PASS，已生成 JSON/Markdown/CSV evidence。

## 2026-08-05 — AI agent production hardening：failure category first-pass inference

- 使用者確認 failure category 可由「此前最終拿來查價的 deterministic pricing keyword」與「human expected pricing keyword」差異推導；本輪因此先協助標注 identity/query 失敗類型，而不人工逐筆補 812 筆 evidence reject reason。
- 新增 `real_noisy_scan_labeling.py --infer-failure-categories`，支援：
  - `--failure-category-variant`：預設比較 deterministic variant 的 `selected_pricing_keyword`。
  - `--dry-run`：先輸出 category counts / case categories，不寫入 case JSON。
  - 寫入時只更新 `failure_categories` 與追加 audit `label_notes`；不把 `review_status` 改成 `labeled`，也不推斷 evidence accept/reject。
- 推導規則以 token 差異為核心，分類包含 marketplace wrapper pollution、casting token loss、year mismatch、series mismatch、color/variant mismatch、mainline/premium mismatch、STH/TH contamination、lot/multipack、wrong casting、top1 wrong/top3 correct、all candidates wrong、sold zero result、ambiguous variant 等。
- 套用結果：55 total cases；4 early cases excluded；51 included cases 中可推導者已更新 first-pass failure categories。分類覆蓋 13 類：ambiguous_variant 34、series_mismatch 36、year_mismatch 24、color_variant_mismatch 17、casting_token_loss 10、sold_zero_result 9、lot_or_multipack 7、all_candidates_wrong 6、wrong_casting 5、mainline_premium_mismatch 5、top1_wrong_top3_correct 4、marketplace_wrapper_pollution 1、custom_or_modified 1。
- 修正 dataset validator：如果 deterministic selected pricing keyword 已與 human expected pricing keyword 完全一致，該 case 可作為 non-failure identity example，不強迫填 failure category，避免製造假錯誤標籤；同時讓 strict readiness 使用 manifest 中的 `minimum_case_count` / `minimum_failure_category_count`。
- 更新 offline comparison report；目前 evidence metrics 仍標記為 `pending_human_evidence_labels`，這是刻意保留的人工作業邊界。
- 驗證：dataset draft validation PASS（51 included / 13 failure categories）；real noisy scan comparison CLI PASS（51 evaluated identity cases）；focused real noisy scan dataset tests PASS（13 tests）；完整 backend unittest discover PASS（368 tests）；`git diff --check` PASS。

## 2026-08-05 — AI agent production hardening：failure-category triage report

- 接續 first-pass failure categories，新增 failure-category-driven eval/triage，讓下一輪優化不只看 overall exact accuracy，而是能看到每一類錯誤在 deterministic / Identity AI / Identity + conditional Evidence AI / Full multimodal verifier 下的差異。
- 擴充 `real_noisy_scan_comparison.py`：
  - JSON report 新增 `failure_category_triage`。
  - Markdown report 新增 `Failure category triage` 與各 category 的 representative top cases。
  - CSV 新增 `docs/evidence/ai-evals/real-noisy-scan-comparison/failure-category-triage.csv`。
- Triage 維度：case count、best variant by recall、deterministic / Identity AI / Full multimodal critical-token recall、casting hit / exact keyword metrics，以及 recommended next action。
- 目前 51 筆 human identity labeled cases 的主要訊號：
  - `series_mismatch` 36 cases、`ambiguous_variant` 34 cases、`year_mismatch` 24 cases、`color_variant_mismatch` 17 cases 是最大宗；建議下一輪優先加強 identity/query anchor rules，保留 year、series、color、premium/mainline、custom 等價格敏感 token。
  - `casting_token_loss` 10 cases、`all_candidates_wrong` 6 cases、`wrong_casting` 5 cases、`top1_wrong_top3_correct` 4 cases 更偏 recognition/candidate acquisition 問題；下游 identity cleanup 在 right casting 缺席時幫助有限。
  - `sold_zero_result` 9 cases 指向 pricing provider query/evidence retrieval，而不是單純 identity 模型問題。
- 決策：下一個工程切片建議先處理 identity/query-anchor 規則與 prompt examples，因為這是最高頻問題且不需要每次額外呼叫昂貴/慢速 provider；recognition/candidate acquisition 和 evidence labeling 仍保留為後續並行方向。
- 驗證：focused real noisy scan dataset tests PASS（13 tests）；comparison CLI PASS 並產出 `comparison-report.json`、`comparison-report.md`、`review-buckets.csv`、`failure-category-triage.csv`。

## 2026-08-05 — AI agent production hardening：deterministic query-anchor preservation

- 接續 failure-category triage 的結論，優先處理 `series_mismatch`、`ambiguous_variant`、`year_mismatch`、`color_variant_mismatch` 中可由 deterministic query planning 低成本改善的部分。
- 擴充 `identity.py` 的 Hot Wheels series / variant detection patterns，新增或強化：Fast & Furious、Power Trip、90s Street Scene、First Editions、HW Celebration Racers、HW Workshop、Heat Fleet、Red Edition、Zamac、The Hot Ones、Toyota Series 等。
- 調整 `build_pricing_query_plan()`：
  - series / retailer-exclusive 會被視為高信號 pricing anchors，若 casting 中尚未包含，會進 primary query。
  - 一般低風險 color 在有 series/retailer context 時可進 primary query，以改善 color/variant mismatch。
  - `Super Treasure Hunt` / `Treasure Hunt` / `Chase` / `RLC` 仍維持高信心才進 primary query；低信心時只留在 optional anchors，避免高價 claim 過度推高 pricing。
  - 若 color token 已包含在 series 中，例如 `Silver Series`，primary query 不再重複輸出 `silver silver series`。
  - query text 會把 `&` 正規化為空白，讓 marketplace search query 更穩定。
- 更新 golden expectations：`Honda Civic Type R Silver Series` 現在保留 `silver series` 這個價格敏感 series anchor；`Fast & Furious 1967 Chevy Camaro Offroad Premium` 現在 primary query 也保留 `fast furious`。
- 產品決策：本輪沒有把所有 Lens title token 無限制塞回 query；仍以 bounded anchors 為原則，保留價格敏感詞，同時避免 STH/TH 這類高價 variant 在低信心時主導 primary pricing。
- 驗證：
  - identity query-plan eval PASS：30/30 exact。
  - identity normalization eval PASS：6/6 exact。
  - focused golden/query/identity/workflow tests PASS：31 tests。
  - full backend unittest discover PASS：370 tests。
  - `git diff --check` PASS。

## 2026-08-05 — AI agent production hardening：candidate-quality gate for noisy Lens candidates

- 接續 recognition/candidate acquisition triage，處理 `casting_token_loss`、`wrong_casting`、`all_candidates_wrong`、`top1_wrong_top3_correct` 中可由 candidate selection 低成本改善的一部分。
- 背景：`select_identity_for_pricing()` 原本採用「第一個通過 identity gate 的 Lens candidate」；若 top1 是 set/assortment、custom/un-spun、或 prose description page，但仍含 supported diecast brand，就可能直接拿去 pricing，阻止 lower-ranked 更精準候選被選中。
- 調整 `identity.py`：
  - 新增 candidate form risk gate：`candidate_lot_or_set`、`candidate_custom_or_modified`、`candidate_description_page`。
  - 明確擋：assortment / complete set / set inc / set of / case of / pick your / choose your、un-spun / wheel swap / customized / custom made / repaint / restored、`New-in-package...` 類描述型頁面；simple `lot` 後續依 2026-08-06 replay 結果改為不硬擋。
  - 不把 Hot Wheels 正式 casting 裡的 `Custom` 一律視為 modified；例如 `Custom '62 Chevy Pickup` 仍可通過。
- 調整 `workflow/identity_selection.py`：當 top Lens candidate 被 gate 擋掉並選用後續候選時，warnings 會帶出被擋原因，方便 debug log / UI diagnostics 解釋「為什麼沒有用 top1」。
- Regression 覆蓋：
  - Deutschland Design premium set page 會被跳過，改選 Mercedes-Benz Sprinter 單品候選。
  - `'83 Chevy Silverado Un-Spun with Real Riders Wheels` 會被跳過，改選 stock/product candidate。
  - demo mode 不受 identity gate 影響。
- 決策：本輪不新增 provider、不重跑 Lens、不引入多模態 AI；先把明顯不應 pricing 的候選擋在 deterministic gate，成本為零、延遲近乎零，且 debug 可解釋。
- 驗證：
  - identity query-plan eval PASS：30/30 exact。
  - identity normalization eval PASS：6/6 exact。
  - focused app/identity/workflow tests PASS：91 tests。
  - full backend unittest discover PASS：372 tests。
  - `git diff --check` PASS。

## 2026-08-05 — AI agent production hardening：review-priority error buckets

- 使用者確認暫時不逐筆標注 812 筆 active/sold evidence reject reason；決策改為先用 offline comparison 產生「高價值人工複查 bucket」，避免資料整理成本卡住 AI identity/verifier 優化。
- 擴充 `services/agent/src/flipradar_agent/real_noisy_scan_comparison.py`：在既有 deterministic / Identity AI / Identity + conditional Evidence AI / Full multimodal verifier 四層 comparison 基礎上，新增 `review_buckets` 與 `review-buckets.csv` 輸出。
- 新增 bucket 類型：`deterministic_too_generic`、`identity_ai_improved_keyword`、`identity_ai_noop`、`multimodal_improved_candidate_or_keyword`、`multimodal_regression_risk`、`variant_tokens_missing`、`high_latency_multimodal`、`cases_without_pricing_evidence`。
- 目前 51 筆 included identity cases 的 bucket counts：deterministic too generic 18、Identity AI improved 5、Identity AI no-op 17、Full multimodal improved 7、Full multimodal regression risk 1、variant tokens missing 30、high-latency multimodal 25、no pricing evidence 9。
- 產物：`docs/evidence/ai-evals/real-noisy-scan-comparison/comparison-report.json`、`comparison-report.md`、`review-buckets.csv`。
- 決策：本輪不重新呼叫 Serper/OpenAI/Apify provider，不產生額外 API cost；先用已收集的 sanitized snapshots 做離線診斷。下一步優先檢查 bucket 前 10–20 筆，決定要調 deterministic keyword cleaner、Identity AI prompt，還是 multimodal candidate verifier routing。
- 驗證：focused real noisy scan dataset tests PASS（11 tests）；real noisy scan comparison CLI PASS（51 evaluated cases）。

## 2026-08-05 — AI agent production hardening：identity selection and query-anchor tuning

- 接續 review-priority buckets，優先處理 `deterministic_too_generic`、`identity_ai_noop`、`variant_tokens_missing` 中最影響查價的 identity/query 問題。
- 調整 `identity.py`：
  - `1977 – MiniAuto` 這類缺少 supported diecast brand 的 Lens 結果不再允許直接 pricing；live selection 會往後找下一個可 pricing 的候選，避免把通用/錯誤圖庫頁拿去查價。
  - 新增 supported diecast brands：`M2 Machines`、`Auto World`，避免 dataset 中非 Hot Wheels 但仍是 diecast 的樣本被一律誤擋。
  - 新增 series / retailer-exclusive 偵測：Boulevard、Car Culture、Deutschland Design、World Tour、Factory Fresh、HW Race Team、HW Turbo、HW Screen Time、HW J-Imports、HW Off-Road、Baja Blazers、Hot Trucks、Then and Now、Silver Series、Neon Speeders、Hot Wheels Classics、Walmart/Target/Kmart Exclusive 等會進入 query plan anchors。
  - Casting 清理移除 `#110` 這類純 collector number，保留 `Gruppo 4` 的單位數 variant token，並補常見 acronym 格式如 `BRZ`、`GTR`、`VW`、`USA`。
- 調整 OpenAI Identity prompt：明確要求模型不要盲從過短/generic deterministic baseline；看到 supported diecast brand、casting、series、retailer-exclusive 時要保留，且不得發明輸入不存在的細節。
- 產品取捨：低信心候選仍不自動把顏色塞進 primary query，避免 Lens 誤讀顏色時放大錯價；顏色可以等 candidate/evidence 支援更強或人工點選 listing 後再進一步使用。
- 補 security gate allowlist：`http://schemas.openxmlformats.org/` 是 XLSX writer/reader 使用的靜態 OpenXML namespace，不是 runtime product-source fetch endpoint。
- 驗證：focused identity + workflow identity-selection tests PASS（26 tests）；identity/golden/query-plan gate PASS（29 tests）；完整 backend unittest discover PASS（366 tests）；`git diff --check` PASS。

## 2026-08-04 — AI agent production hardening：table foundation

- 先執行 `git pull --ff-only origin main`，同步 GitHub 上新增的 `docs/ai-agent-layer-production-hardening-prd.md` 到本機。
- 依 PRD 與使用者要求，先建立後續 AI layer 紀錄所需的 SQLite table foundation；明確暫緩 50 筆 real noisy scan dataset，避免在缺少 trace/eval 落點前先累積難以比較的資料。
- 新增 `specs/ai-agent-production-hardening-foundation/requirements.md`、`design.md`、`tasks.md`，把本輪 scope 定義為 passive persistence schema：AI invocation traces、verification routing decisions、prompt/model versions、model pricing metadata、background operations/events、AI eval runs/case results。
- `services/agent/src/flipradar_agent/storage.py` schema 升級至 v4，使用 additive `CREATE TABLE IF NOT EXISTS` / `CREATE INDEX IF NOT EXISTS`，不改現有 scan jobs、cache、provider timings、provider runs 行為。
- 新增 tables：
  - `verification_routing_decisions`
  - `ai_invocation_traces`
  - `ai_prompt_versions`
  - `ai_model_pricing`
  - `background_operations`
  - `background_operation_events`
  - `ai_eval_runs`
  - `ai_eval_case_results`
- 決策：本輪只建立 table 與 tests，不接 runtime OpenAI call、不新增 Extension UI、不建立 dataset、不實作 cost calculator；下一步應接 writer APIs + cost/prompt registry，再進入 runtime trace integration。
- 驗證：focused storage tests PASS（10 tests）；完整 backend unittest PASS（327 tests）；contract drift check PASS；`git diff --check` PASS。

## 2026-08-04 — AI agent production hardening：writer APIs and cost registry foundation

- 接續 table foundation，執行 `specs/ai-agent-production-hardening-foundation/tasks.md` Task 5–6：新增 passive writer APIs 與 prompt/model pricing/cost foundation。
- 新增 `services/agent/src/flipradar_agent/ai_observability.py`，提供：
  - `VerificationRoutingDecisionStore`：記錄 AI routing action、budget class、reason codes、requested verifiers、context。
  - `AIInvocationTraceStore`：記錄每次 AI call 的 provider/model/prompt/schema、usage、estimated cost、latency、fallback、parse status、decision change、valuation recalculation 與 metadata。
  - `PromptVersionStore`：保存 prompt/schema version metadata。
  - `ModelPricingStore`：保存 model pricing metadata，支援 latest effective lookup。
  - `AICostCalculator`：使用 `Decimal` 依 input/output/reasoning tokens 與 per-million-token pricing 計算 micro-USD 成本；pricing/usage 不足時回 `None`，不杜撰精準成本。
- 決策：本輪仍不把 runtime OpenAI calls 接入 store、不改 LangGraph、不改 Extension UI、不建立 dataset；先讓後續 Identity AI / Evidence AI runtime trace integration 有穩定 API。
- 更新 `specs/ai-agent-production-hardening-foundation/requirements.md`、`design.md`、`tasks.md`，新增 R8/R9 並將 Task 5–6 標記完成。
- 新增 `services/agent/tests/test_ai_observability.py`，覆蓋 routing decision insert/read、AI invocation upsert/read、prompt upsert/read、latest model pricing lookup、cost calculation 與 incomplete pricing fallback。
- 驗證：focused AI observability + storage tests PASS（16 tests）；完整 backend unittest PASS（333 tests）；contract drift check PASS；`git diff --check` PASS。

## 2026-08-04 — AI agent production hardening：Identity/Evidence AI runtime trace integration

- 接續 writer/cost foundation，執行 `specs/ai-agent-production-hardening-foundation/tasks.md` Task 7：把 Identity AI 與 conditional Evidence AI runtime 接入 `AIInvocationTraceStore`。
- 新增 `ai_trace_context` / `current_ai_trace_context`，透過 `contextvars` 從 workflow 外層傳遞 `scan_id`、`operation_id`、routing decision ID 與 reason codes；決策是不改 `IdentityNormalizerPort` / `EvidenceRelevanceVerifierPort` 介面，避免把 observability metadata 污染到 domain ports。
- `graph.run_scan()` 現在以 `ai_trace_context(scan_id=request.scan_id)` 包住 LangGraph invocation，讓同步 scan 中的 OpenAI identity/evidence calls 可寫入 scan-scoped trace。
- `ScanService.refresh_ai_evidence_refinement()` 現在用 `operation_id=ai-evidence-refinement:<scan_id>:<sequence>` 包住 background Evidence AI call，為後續 stale-write validation 鋪路。
- `OpenAIIdentityNormalizer` 支援 optional trace/cost dependencies；成功時記錄 provider/model/prompt/schema、token usage、latency、estimated cost（當 pricing metadata 存在）、status 與 decision_changed；timeout/provider error/parse error 也會 best-effort 寫 trace 後維持既有 exception/fallback 行為。
- `ConditionalEvidenceRelevanceVerifier` 支援 optional `VerificationRoutingDecisionStore`；skip/escalate 時可寫 routing decision，escalate 到 OpenAI 時會把 routing decision ID 和 reason codes 傳給 `OpenAIEvidenceRelevanceVerifier`。
- `OpenAIEvidenceRelevanceVerifier` 支援 optional trace/cost dependencies；成功/timeout/provider error/parse error 都可寫入 sanitized AI invocation trace，並用 baseline accepted refs vs model accepted refs 判斷 `decision_changed`。
- `bootstrap/providers.py` 在 SQLite/job-store persistence 啟用時建立 AI observability stores 並注入 OpenAI identity/evidence providers；未啟用 SQLite 或測試直接注入 provider 時行為不變。
- 決策：本輪不接 Candidate/Image verifier trace、不新增 Extension UI、不改 valuation、不把 runtime trace 暴露到 contracts；下一步可做 background stale-write validation 或 Candidate/Image verifier trace。
- 驗證：focused identity/evidence/app/ai-observability tests PASS（97 tests）；完整 backend unittest PASS（335 tests）；contract drift check PASS；`git diff --check` PASS。

## 2026-08-04 — AI agent production hardening：background stale-write validation APIs

- 接續 runtime trace integration，執行 `specs/ai-agent-production-hardening-foundation/tasks.md` Task 8：新增 background operation stale-write validation APIs。
- 新增 `services/agent/src/flipradar_agent/background_operations.py`，提供：
  - `BackgroundOperationStore`：persist operation start/complete/stale-rejected lifecycle。
  - `background_operation_from_progress()`：從 `ScanProgressResult` 建立 operation context。
  - `pricing_query_fingerprint()` / `pricing_query_fingerprint_from_progress()`：用 stable identity/query fields 建立 SHA-256 fingerprint。
  - `validate_background_write()`：用 scan ID、parent sequence、identity version key、pricing query fingerprint 與 operation status 判斷是否可寫入。
- `background_operations` schema additive 新增 `identity_version_key TEXT`，避免把目前 `ProductIdentity.identity_version` 的字串版本硬塞進舊的 INTEGER 欄位。
- Validation reason codes 覆蓋：`scan_id_mismatch`、`sequence_rolled_back`、`identity_version_mismatch`、`pricing_query_fingerprint_mismatch`、`operation_already_applied`、`operation_not_found`、`operation_context_incomplete`。
- 決策：本輪先建立可共用、可測試的 operation-level contract，不立即替換 late-sold / AI-refinement / identity-correction runtime write paths；下一步可做 runtime integration，讓舊 `_has_stale_pricing_context()` 逐步退場。
- 新增 `services/agent/tests/test_background_operations.py`，覆蓋 stable fingerprint、identity mismatch、query mismatch、duplicate/completed operation rejection、missing/incomplete context、start/complete/stale-rejected event lifecycle。
- 驗證：focused background/storage/ai-observability tests PASS（24 tests）；完整 backend unittest PASS（343 tests）；contract drift check PASS；`git diff --check` PASS。

## 2026-08-04 — AI agent production hardening：runtime background stale-write integration

- 接續 background operation API，執行 `specs/ai-agent-production-hardening-foundation/tasks.md` Task 10：把 stale-write validation 接進主要 runtime background write paths。
- `ScanService` 現在會在 SQLite-backed job store 可用時建立 `BackgroundOperationStore`，並為 late sold refresh、AI evidence refinement、identity correction 建立可追蹤 operation context。
- Runtime operation ID 採穩定命名：`late-sold-refresh:<scan_id>:<parent_sequence>`、`ai-evidence-refinement:<scan_id>:<parent_sequence>`、`identity-correction:<scan_id>:<parent_sequence>:<target-query-hash>`。
- 背景寫入前會用 persisted operation context 檢查 scan ID、parent sequence、identity version key、pricing query fingerprint 與 operation status；若已被新 pricing context 取代，會保留較新的 progress 並寫入 `stale_write_rejected` event。
- 決策：保留舊 `_has_stale_pricing_context()` 作為 compatibility fallback，因為舊 progress snapshot 可能尚未包含完整 identity/query metadata；完全移除 legacy fallback 留待後續資料遷移或 snapshot coverage 完成後再做。
- 更新 `requirements.md` / `design.md` / `tasks.md`，修正文檔漂移：本 slice 已包含 Identity/Evidence runtime trace 與 background stale-write runtime integration，但仍不包含 Candidate/Image AI trace、Extension contract/API 暴露、50-case dataset 或 eval CLI。

## 2026-08-04 — AI agent production hardening：Candidate/Image AI trace integration

- 接續 runtime trace integration，執行 `specs/ai-agent-production-hardening-foundation/tasks.md` Task 9：把 `OpenAICandidateVerifier` 接入 `AIInvocationTraceStore`。
- `OpenAICandidateVerifier` 現在支援 optional `trace_store`、`pricing_store`、`cost_calculator` 與 prompt/schema metadata；成功、timeout、provider error、parse error 都會 best-effort 記錄 trace，且維持既有 OpenAI exception/fallback 行為。
- `bootstrap/providers.py` 現在會在 SQLite-backed job store 可用時，把 observability runtime 注入 OpenAI candidate/image verifier；deterministic / disabled verifier 行為不變。
- Trace 只記錄 sanitized metadata：candidate count、candidate IDs、title length、Lens confidence、selected index、verifier status/confidence、deterministic baseline selection/status/confidence；明確不存 frame screenshot、base64 image payload、raw provider response、authorization header 或 API key。
- 決策：`decision_changed` 以 OpenAI verifier vs deterministic candidate verifier baseline 判斷，讓後續 50-case eval 可以量化「多模態 AI 是否真的改變候選排序/是否允許 pricing」。

## 2026-08-04 — AI agent production hardening：real noisy scan dataset contract

- 接續 Task 9/10，開始 Task 11；因 PRD 要求「real noisy scan」且 ground truth 必須由 human review 決定，本輪不偽造 50 筆資料，而是先建立可收集、可驗證、可進 milestone gate 的 dataset contract。
- 新增 `services/agent/tests/fixtures/real-noisy-scans/manifest.json` 與 README；manifest 狀態為 `collection-in-progress`，目標 100 筆、最小 gate 50 筆、至少 12 類 failure category。
- 新增 `services/agent/src/flipradar_agent/real_noisy_scan_dataset.py`，提供 draft/strict 兩種 validator：draft 模式允許資料收集中但回報 `strict_ready=false`；`--enforce-minimum` 則會要求至少 50 cases 與 12 failure categories。
- Case schema 將 recognition candidates、expected identity、active/sold evidence、expected evidence decisions、valuation eligibility、failure categories 與 label confidence 放在同一筆 scan case，方便後續四模式 AI comparison harness 使用相同 case list。
- 隱私決策：validator 會拒絕 raw frame/base64 image、screenshot、staged-frame URL、provider payload、API key、authorization、session token、cookie 等高風險欄位；raw captures 仍留在 `.gitignore` 的 `debug-captures/`，只有 sanitized JSON case 能進 repo。
- 新增 `pnpm agent:eval:real-noisy-scans:validate`，作為 dataset draft validation 入口；真正 milestone gate 使用同一 module 加 `--enforce-minimum`。

## 2026-08-04 — AI agent production hardening：pending live-scan dataset draft collector

- 使用者確認 live scan collection 目標是累積 dataset，不先追 runtime；本輪因此先建立「可人工 verify」的 pending draft collection，而不是直接批量掃描。
- 調整 dataset schema：允許 `visual_reference.frame_path` 指向 repo 內 local frame file，並用 `sha256`、`content_type`、`size_bytes`、`review_status` 保持可驗證；仍禁止 base64 image、staged URL、raw provider payload、token/cookie/API key。
- 新增 `review_status=pending_human_label|labeled|excluded`；pending draft 可以先保留空的 `failure_categories` 與 `evidence.expected_decisions`，但 strict 50-case gate 仍要求 human-labeled、failure categories、每筆 evidence accept/reject label。
- 新增 `variant_snapshots`，用來在同一 case 中記錄 deterministic、Identity AI、Identity + conditional Evidence AI、Full multimodal verifier 的中間結果摘要；這些是 system output，不是 ground truth。
- 新增 `services/agent/src/flipradar_agent/scan_dataset_collection.py` 與 `pnpm agent:dataset:collect-draft`，可由一份 scan JSON + local frame file 寫出 pending-human-label case draft 與 frame reference。
- 決策：第一輪 live collection 應使用 active-only / sold-disabled；同一 frame 先跑 deterministic baseline，再順序記錄 AI 分層結果。若 full multimodal verifier 沒改變候選，可重用前面 active evidence；若改變候選，只重跑必要下游 identity/evidence。

## 2026-08-04 — AI agent production hardening：active-only layered live-scan runner

- 接續 pending draft collector，完成 Task 11c：新增 `services/agent/src/flipradar_agent/layered_scan_collection.py` 與 `pnpm agent:dataset:collect-layered-live`。
- Runner 以 active-only / sold-disabled 為原則：先呼叫 recognition provider 一次，再用 `FixedRecognitionAdapter` 將同一組候選餵給四個 variant，避免不同 provider response 造成比較不公平。
- 四層 variant 順序為 deterministic → Identity AI → Identity + conditional Evidence AI → Full multimodal verifier；每層結果都寫入同一 case 的 `variant_snapshots`。
- 為避免浪費 token/API cost，runner 使用 memoizing wrappers：`ActiveOnlyMemoizingCompProvider`、`MemoizingIdentityNormalizer`、`MemoizingEvidenceVerifier`、`MemoizingCandidateVerifier`。相同 frame/candidate/evidence/identity 輸入只呼叫底層 provider 一次。
- Full multimodal verifier variant 會把 `direct_confirm_threshold` 設成 `1.01`，使低信心/一般信心候選在可 valuation 時都能跑 candidate verifier，方便 dataset 比較多模態層是否改變候選與後續價格。

## 2026-08-04 — AI agent verifier guide documentation

- 使用者提供 OpenAI API key 後，要求整理 AI agent verifier 的完整說明，包括流程、與不使用 AI/agent 的差別、成本/延遲 trade-off，以及各 provider 開關的責任邊界。
- 新增 `docs/ai-agent-verifier-guide.md`，把 Identity AI、Evidence AI、Image/Candidate verifier 三層分開說明，並明確指出 `FLIPRADAR_VERIFIER_PROVIDER` 只控制 candidate/image verifier，不是所有 AI verifier 的總開關。
- 文件補上 deterministic-only flow 與 AI-assisted verifier flow 的差異：AI 負責 identity/evidence/candidate refinement；valuation arithmetic、max-bid、sold-first/active-proxy policy 與 never-auto-bid safety rule 仍由 deterministic code 負責。
- 決策：建議近期使用 `FLIPRADAR_IDENTITY_PROVIDER=openai` + `FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER=conditional_openai`，並保持 `FLIPRADAR_VERIFIER_PROVIDER=deterministic`，避免每次 scan 都承擔圖片 verifier 的成本與延遲。
- 文件補上 Terra 粗估成本、timeout/fallback policy、observability expectations、eval gates 與 portfolio/interview talking points，讓 AI 層從「用了 API」變成可被面試說清楚的架構主題。

## 2026-08-03 — Architecture hardening plan adoption：P1 layer boundary cleanup

- 接續 `docs/ARCHITECTURE_HARDENING_PLAN.md` 的 P1「Make Layer Boundaries Explicit」。
- 新增 `docs/architecture-layer-boundaries.md`，明確拆分 API layer、Workflow orchestration layer、Domain policy layer、Provider adapter layer、Contract/projection layer 的責任、owner files、允許依賴與禁止事項。
- 邊界修正：新增 `services/agent/src/flipradar_agent/listing_forms.py`，將 listing-form eligibility 從 `valuation.py` 抽成 domain helper；`apify.py` 改為引用該 domain helper，不再從 provider adapter import valuation module。
- 新增 `services/agent/tests/test_architecture_boundaries.py`，用 AST/static checks 保護三個高風險邊界：
  - provider adapters 不 import valuation policy module/classes；
  - `graph.py` 不依賴 Apify / eBay HTML / Serper Shopping / SerpApi Shopping 等 concrete live marketplace adapters；
  - marketplace title-cleanup token lists 不嵌入 LangGraph node bodies。
- 決策：本輪允許 `graph.py` 保留 fixture/demo default adapters，因為 live provider composition 已集中在 `bootstrap/providers.py`；不在此切片強拆 fixture graph，以避免擴大變更面。
- 驗證：
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest services/agent/tests/test_architecture_boundaries.py`：PASS，3 tests。
  - `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit`：PASS。
  - `CI=true pnpm --filter @flipradar/extension test -- --run`：PASS，46 tests。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest discover -s services/agent/tests`：PASS，318 tests。
  - `node packages/contracts/scripts/generate-contracts.mjs --check`：PASS。
  - `git diff --check`：PASS。

## 2026-08-03 — Architecture hardening plan adoption：P1 fixture composition root cleanup

- 接續 P1 layer boundary cleanup，進一步清理 `graph.py` 中 deterministic fixture/demo provider defaults。
- 新增 `services/agent/src/flipradar_agent/fixture_scan.py` 作為 deterministic fixture/demo composition root，集中建立 `DeterministicDemoRecognitionAdapter`、`FixtureCompAdapter`、`SoldFirstValuationPolicy`、`DeterministicIdentityNormalizer`、`DeterministicEvidenceRelevanceVerifier`、`DeterministicCandidateVerifier`。
- `graph.py` 改為 provider-explicit workflow builder：
  - `build_scan_graph()` 只接受已注入的 ports/policies；
  - `run_scan()` 只執行已注入 provider 的 scan；
  - 保留 backward-compatible `build_fixture_graph()` / `run_fixture_scan()` wrapper，舊 caller 仍可運作，但 fixture defaults 不再由 graph module 持有。
- `ScanService.scan()` 改用 `run_scan()`，讓 production path 語意上不再是 fixture scan。
- `services/agent/tests/test_architecture_boundaries.py` 調嚴：如果 `FixtureCompAdapter`、`DeterministicDemoRecognitionAdapter`、`DeterministicCandidateVerifier`、`DeterministicEvidenceRelevanceVerifier`、`DeterministicIdentityNormalizer`、`SoldFirstValuationPolicy` 回到 `graph.py`，static boundary test 會失敗。
- 文件更新：`docs/architecture-layer-boundaries.md` 移除「graph owns fixture defaults」例外，改記錄 `bootstrap/providers.py` 與 `fixture_scan.py` 分別作為 runtime / fixture composition root。
- 驗證：
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest services/agent/tests/test_architecture_boundaries.py services/agent/tests/test_golden_traces.py`：PASS，4 tests。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest services.agent.tests.test_app.AppTests.test_graph_passes_provider_neutral_comp_query services.agent.tests.test_app.AppTests.test_graph_emits_progressive_snapshots_after_each_node services.agent.tests.test_app.AppTests.test_graph_returns_active_proxy_when_sold_is_unavailable services.agent.tests.test_app.AppTests.test_graph_returns_rejected_evidence_decisions_without_valuation_input`：PASS，4 tests。
  - `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit`：PASS。
  - `CI=true pnpm --filter @flipradar/extension test -- --run`：PASS，46 tests。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest discover -s services/agent/tests`：PASS，318 tests。
  - `node packages/contracts/scripts/generate-contracts.mjs --check`：PASS。
  - `git diff --check`：PASS。

## 2026-08-03 — Architecture hardening plan adoption：P1 valuation policy injection

- 接續 P1 boundary cleanup，把 valuation policy 從 service 內部 direct construction 改成 runtime dependency injection。
- `ProviderRuntime` 新增 `valuation_policy`，目前由 `bootstrap/providers.py` 建立 `SoldFirstValuationPolicy()` 作為 composition root 責任。
- `create_app()` 將 `providers.valuation_policy` 注入 `ScanService`。
- `ScanService` 新增 `valuation_policy: ValuationPolicy` constructor dependency，並在四條 valuation path 共用同一注入 policy：
  - initial scan / fast path；
  - AI evidence refinement repricing；
  - late sold refresh；
  - identity correction repricing。
- `scan_service.py` 不再 import 或建構 `SoldFirstValuationPolicy()`，讓 service 更像 orchestration layer；valuation concrete policy 留在 domain/composition root。
- `services/agent/tests/test_architecture_boundaries.py` 新增 regression，若 `scan_service.py` 再出現 `SoldFirstValuationPolicy` 會失敗。
- 文件更新：`docs/architecture-layer-boundaries.md` 記錄 valuation policy 必須由 runtime composition 注入，service 只能 evaluate injected policy。
- 驗證：
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest services/agent/tests/test_architecture_boundaries.py`：PASS，4 tests。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest services.agent.tests.test_app.AppTests.test_fast_evidence_refinement_run_scan_uses_baseline_without_delegate services.agent.tests.test_app.AppTests.test_ai_evidence_refinement_updates_fast_progress_after_delegate services.agent.tests.test_app.AppTests.test_ai_evidence_refinement_reprices_when_delegate_changes_evidence`：PASS，3 tests。
  - `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit`：PASS。
  - `CI=true pnpm --filter @flipradar/extension test -- --run`：PASS，46 tests。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest discover -s services/agent/tests`：PASS，319 tests。
  - `node packages/contracts/scripts/generate-contracts.mjs --check`：PASS。
  - `git diff --check`：PASS。

## 2026-08-03 — Architecture hardening plan adoption：P1 background valuation helper

- 接續 P1 valuation policy injection，整理 `ScanService` 三條 background valuation flow 的重複計時/求值邏輯。
- 新增 `BackgroundValuationAttempt` 與 `ScanService._evaluate_background_valuation()`，集中處理：
  - `calculate_valuation` timing start；
  - injected `valuation_policy.evaluate(...)`；
  - success/error `StageTiming`；
  - exception capture for existing error mapping。
- 三條 path 改為共用該 helper：
  - AI evidence refinement repricing；
  - late sold refresh sold-upgrade valuation；
  - identity correction repricing valuation。
- 決策：本輪不改 valuation formulas、不改 contemplated bid 傳入、不改 stale-context guard 位置、不改 progress state / warnings / diagnostics / evidence merge；只縮小 service 內背景估值的重複實作面。
- `services/agent/tests/test_architecture_boundaries.py` 補 regression：`scan_service.py` 中 `self.valuation_policy.evaluate(` 只能出現一次，且不得再散落 `valuation_started = monotonic()` blocks。
- 文件更新：`docs/architecture-layer-boundaries.md` 記錄 background valuation attempts 必須透過 shared helper，以維持 timing/error semantics 一致。
- 驗證：
  - `python3 -m py_compile services/agent/src/flipradar_agent/scan_service.py`：PASS。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest services.agent.tests.test_app.AppTests.test_fast_evidence_refinement_run_scan_uses_baseline_without_delegate services.agent.tests.test_app.AppTests.test_ai_evidence_refinement_updates_fast_progress_after_delegate services.agent.tests.test_app.AppTests.test_ai_evidence_refinement_reprices_when_delegate_changes_evidence services.agent.tests.test_app.AppTests.test_late_sold_timeout_preserves_active_evidence_error services.agent.tests.test_app.AppTests.test_late_sold_refresh_does_not_overwrite_identity_correction services.agent.tests.test_app.AppTests.test_identity_correction_endpoint_rebuilds_query_and_reprices`：PASS，6 tests。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest services/agent/tests/test_architecture_boundaries.py`：PASS，4 tests。
  - `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit`：PASS。
  - `CI=true pnpm --filter @flipradar/extension test -- --run`：PASS，46 tests。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest discover -s services/agent/tests`：PASS，319 tests。
  - `node packages/contracts/scripts/generate-contracts.mjs --check`：PASS。
  - `git diff --check`：PASS。

## 2026-08-03 — Architecture hardening plan adoption：P1 background progress save helper

- 接續 P1 background valuation helper，整理 `ScanService` 中多個 background branches 重複的 `current.model_copy(update=background_progress_update(...))` + `save_progress()` 模板。
- 新增 `ScanService.save_background_progress_update()`，集中處理：
  - `background_progress_update()` projection；
  - `current.model_copy(update=...)`；
  - `save_progress()`，因此仍同步寫入 memory progress store 與 SQLite job store。
- AI evidence refinement、late sold refresh fallback/error branches、identity correction repricing branches 改用該 helper。
- 決策：late sold 完整成功分支仍保留 `graph_progress()`，因為它是完整 progress projection 而不是 patch-style background update；本輪不改該語意。
- 保留 late-sold explicit sequence override：所有 late-sold fallback/error 分支仍傳 `sequence=late_sold_sequence(current.sequence)`。
- `services/agent/tests/test_architecture_boundaries.py` 補 regression：`scan_service.py` 只能在 helper 內直接呼叫一次 `background_progress_update()`。
- 文件更新：`docs/architecture-layer-boundaries.md` 記錄 background progress persistence 必須透過 shared save helper，以維持 sequence、trace parentage、updated_at 與 job-store persistence 一致。
- 驗證：
  - `python3 -m py_compile services/agent/src/flipradar_agent/scan_service.py`：PASS。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest services.agent.tests.test_app.AppTests.test_fast_evidence_refinement_run_scan_uses_baseline_without_delegate services.agent.tests.test_app.AppTests.test_ai_evidence_refinement_updates_fast_progress_after_delegate services.agent.tests.test_app.AppTests.test_ai_evidence_refinement_reprices_when_delegate_changes_evidence services.agent.tests.test_app.AppTests.test_late_sold_timeout_preserves_active_evidence_error services.agent.tests.test_app.AppTests.test_late_sold_refresh_does_not_overwrite_identity_correction services.agent.tests.test_app.AppTests.test_identity_correction_endpoint_rebuilds_query_and_reprices`：PASS，6 tests。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest services/agent/tests/test_architecture_boundaries.py`：PASS，4 tests。
  - `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit`：PASS。
  - `CI=true pnpm --filter @flipradar/extension test -- --run`：PASS，46 tests。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest discover -s services/agent/tests`：PASS，319 tests。
  - `node packages/contracts/scripts/generate-contracts.mjs --check`：PASS。
  - `git diff --check`：PASS。

## 2026-08-03 — Architecture hardening plan adoption：P1 evidence diagnostics projection helper

- 接續 P1 background progress save helper，整理 background diagnostics builder 中重複的 evidence count / price source / evidence decision count 欄位。
- `workflow/diagnostics.py` 新增 `evidence_diagnostics_update()`，集中產生可直接用於 `WorkflowDiagnostics.model_copy(update=...)` 的 evidence diagnostic fields：
  - `evidence_count`
  - `active_evidence_count`
  - `sold_evidence_count`
  - `price_source`
  - `evidence_raw_count`
  - `evidence_accepted_count`
  - `evidence_rejected_count`
  - `evidence_rejection_reasons`
- `scan_service.py` 的 `_late_sold_diagnostics()`、`_correction_diagnostics()`、`_refinement_diagnostics()` 改用該 helper；保留各自原本的 provider state、cache state、risk flags、sold provider stats、selected candidate、identity/query metadata。
- 決策：本輪不改 diagnostics contract、不新增 UI 欄位、不改 risk flag 合併規則、不改 sold provider stats fallback；只把 evidence diagnostics projection 收斂到 workflow diagnostics layer。
- `services/agent/tests/test_workflow_diagnostics.py` 新增 helper unit test，確認 active/sold counts 與 evidence decision raw/accepted/rejected/reasons projection。
- `services/agent/tests/test_architecture_boundaries.py` 補 regression：`scan_service.py` 不得 import `rejected_evidence_summary` 或直接手寫 `evidence_raw_count` / `evidence_rejected_count`。
- 文件更新：`docs/architecture-layer-boundaries.md` 記錄 evidence-count / evidence-decision diagnostic projection 屬於 workflow diagnostics helper layer。
- 驗證：
  - `python3 -m py_compile services/agent/src/flipradar_agent/workflow/diagnostics.py services/agent/src/flipradar_agent/scan_service.py`：PASS。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest services/agent/tests/test_workflow_diagnostics.py`：PASS，8 tests。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest services.agent.tests.test_app.AppTests.test_ai_evidence_refinement_reprices_when_delegate_changes_evidence services.agent.tests.test_app.AppTests.test_late_sold_refresh_marks_cached_sold_evidence_for_ui services.agent.tests.test_app.AppTests.test_late_sold_refresh_marks_stale_cache_refresh_for_ui services.agent.tests.test_app.AppTests.test_identity_correction_endpoint_rebuilds_query_and_reprices`：PASS，4 tests。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest services/agent/tests/test_architecture_boundaries.py`：PASS，4 tests。
  - `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit`：PASS。
  - `CI=true pnpm --filter @flipradar/extension test -- --run`：PASS，46 tests。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest discover -s services/agent/tests`：PASS，320 tests。
  - `node packages/contracts/scripts/generate-contracts.mjs --check`：PASS。
  - `git diff --check`：PASS。

## 2026-08-03 — Architecture hardening plan adoption：P1 workflow background update helpers

- 接續 P1 evidence diagnostics projection helper，把 background update 的低階 primitives 從 `ScanService` 下沉到 workflow layer。
- 新增 `services/agent/src/flipradar_agent/workflow/background_updates.py`：
  - `BackgroundValuationAttempt`
  - `evaluate_background_valuation()`
  - `build_background_progress_update()`
- `ScanService` 現在只負責：
  - 傳入 injected `valuation_policy`；
  - 決定 AI refinement / late sold / identity correction 的分支與 business fields；
  - 呼叫 helper 取得 valuation attempt 或 progress projection；
  - 保存 progress。
- `ScanService` 不再直接呼叫 `self.valuation_policy.evaluate()`，也不再直接呼叫 `background_progress_update()`。
- 新增 `services/agent/tests/test_workflow_background_updates.py`，覆蓋：
  - valuation helper success timing；
  - valuation helper error timing；
  - background progress projection / model copy / trace parent。
- `services/agent/tests/test_architecture_boundaries.py` 更新 regression：`scan_service.py` 不得直接持有 `BackgroundValuationAttempt`、不得直接呼叫 injected valuation policy arithmetic、不得直接呼叫 `background_progress_update()`。
- 文件更新：`docs/architecture-layer-boundaries.md` 記錄 background valuation attempts 與 background progress projection 由 `workflow/background_updates.py` 擁有。
- 驗證：
  - `python3 -m py_compile services/agent/src/flipradar_agent/workflow/background_updates.py services/agent/src/flipradar_agent/scan_service.py`：PASS。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest services/agent/tests/test_workflow_background_updates.py services/agent/tests/test_architecture_boundaries.py`：PASS，7 tests。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest services.agent.tests.test_app.AppTests.test_ai_evidence_refinement_reprices_when_delegate_changes_evidence services.agent.tests.test_app.AppTests.test_late_sold_refresh_marks_cached_sold_evidence_for_ui services.agent.tests.test_app.AppTests.test_identity_correction_endpoint_rebuilds_query_and_reprices`：PASS，3 tests。
  - `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit`：PASS。
  - `CI=true pnpm --filter @flipradar/extension test -- --run`：PASS，46 tests。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest discover -s services/agent/tests`：PASS，323 tests。
  - `node packages/contracts/scripts/generate-contracts.mjs --check`：PASS。
  - `git diff --check`：PASS。

## 2026-08-03 — Architecture hardening plan adoption：Slice 3 provider budget policy

- 接續 `docs/ARCHITECTURE_HARDENING_PLAN.md` 的 Slice 3「Provider Timeout and Budget Policy」。
- 新增 `docs/provider-budget-policy.md`，正式定義 frame capture、subject crop、recognition、Fandom cleanup、identity normalization、pricing query planning、active comps、sold comps、candidate verifier、evidence verifier、valuation 的 timeout / target、是否阻塞 first usable estimate、以及失敗/timeout 時的 partial-output preservation 規則。
- 決策：本輪只文件化既有 runtime policy，不更動 provider 呼叫順序、不新增 provider race、不調整 valuation arithmetic、不把 Grounding DINO 開進 CPU fast path。
- 明確化 active-first / sold-late：Active Listings 可以作為快速 proxy estimate；Apify sold evidence 是 preferred source 但在 active provider 存在時不得阻塞首屏，後續以 late refresh 改善結果。
- 明確化 optional AI：candidate verifier、identity normalizer、evidence verifier 可提升品質，但缺 key、timeout、ambiguous 或 provider failure 時必須 deterministic fallback / fail-open-safe，不能讓使用者等不到第一個安全估值。
- README 新增 provider budget policy 入口；scan lifecycle runbook 新增 related policy，並分清 lifecycle doc 管 transition、provider policy 管 stage budget。
- 驗證：
  - `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit`：PASS。
  - `CI=true pnpm --filter @flipradar/extension test -- --run`：PASS，45 tests。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest discover -s services/agent/tests`：PASS，312 tests。
  - `node packages/contracts/scripts/generate-contracts.mjs --check`：PASS。
  - `git diff --check`：PASS。

## 2026-08-03 — Architecture hardening plan adoption：Slice 4 golden trace replay baseline

- 接續 `docs/ARCHITECTURE_HARDENING_PLAN.md` 的 Slice 4「End-to-end Golden Trace Dataset」。
- 新增 `services/agent/tests/fixtures/golden_traces/hotwheels_pricing_pipeline.v1.json`，第一版放入 10 條 Hot Wheels pricing pipeline traces，全部為 synthetic / sanitized fixture data，不需要 live provider 或 paid API。
- 新增 `services/agent/tests/test_golden_traces.py`，用 trace-provided Recognition adapter 與 Comp adapter replay `run_fixture_scan()`，實際走 LangGraph recognition → identity normalization → pricing query plan → comp retrieval → evidence relevance → valuation/degraded projection。
- 覆蓋場景包含：正常 sold valuation、低 confidence 但 active/sold 仍查價、lot/set/loose rejected、active asking relative outlier rejected、provider timeout degraded、wrong sold casting rejected、高價但有 Godzilla/Skyline support signal、sold-first over active proxy、empty provider result degraded。
- 決策：第一版 golden trace 先鎖 price/evidence decision pipeline，不使用 live debug captures、不引入 paid provider replay、不把 Qombee/Treasure Hunt sold-title rare-variant policy 洞混入 baseline；該問題可成為後續獨立 trace/policy task。
- 測試會失敗於兩種安全違規：rejected evidence 進入 valuation input，或 degraded result 仍暴露 unsafe valuation。
- `docs/BENCHMARKS.md` 新增 Golden trace replay row，並將 backend unit count 更新為 313。
- 驗證：
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest services/agent/tests/test_golden_traces.py`：PASS。
  - `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit`：PASS。
  - `CI=true pnpm --filter @flipradar/extension test -- --run`：PASS，45 tests。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest discover -s services/agent/tests`：PASS，313 tests。
  - `node packages/contracts/scripts/generate-contracts.mjs --check`：PASS。
  - `git diff --check`：PASS。

## 2026-08-03 — Architecture hardening plan adoption：Slice 5 optional crop dependency cleanup

- 接續 `docs/ARCHITECTURE_HARDENING_PLAN.md` 的 Slice 5「Optional Crop Dependency Cleanup」。
- 更新 `services/agent/pyproject.toml`：將 `pillow`、`transformers`、`torch` 從 default dependencies 移到 `[project.optional-dependencies].crop`。
- 使用 `uv lock` 重新產生 `services/agent/uv.lock`，lock metadata 現在以 `extra == 'crop'` 標記三個 crop dependencies，default backend install 不再宣告重模型依賴。
- 補 `services/agent/tests/test_subject_crop.py` regression：在 `FLIPRADAR_SUBJECT_CROP_ENABLED=1` 且缺少 `PIL` / `torch` / `transformers` 時，`SubjectCropService.from_environment()` 仍可建立服務，執行 crop 會 fail-open 回原 frame，並回傳可診斷的 fallback reason / warning。
- README 新增 crop extra 安裝說明：`services/agent/.venv/bin/pip install -e 'services/agent[crop]'`；`docs/provider-budget-policy.md` 補充 subject crop heavy deps behind `crop` extra 與 disabled-by-default policy。
- 決策：本輪不啟用 Grounding DINO fast path、不下載模型、不新增 GPU/worker 架構；只清理 dependency boundary，保留 lazy-load + fail-open 行為。
- `docs/BENCHMARKS.md` 將 backend unit count 更新為 314。
- 驗證：
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest services/agent/tests/test_subject_crop.py`：PASS，4 tests。
  - `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit`：PASS。
  - `CI=true pnpm --filter @flipradar/extension test -- --run`：PASS，45 tests。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest discover -s services/agent/tests`：PASS，314 tests。
  - `node packages/contracts/scripts/generate-contracts.mjs --check`：PASS。
  - `git diff --check`：PASS。

## 2026-08-03 — Architecture hardening P1：concurrency and stale-background guards

- 接續 `docs/ARCHITECTURE_HARDENING_PLAN.md` 的 P1 stale-update / concurrency 測試建議。
- 後端修正：`ScanService.refresh_ai_evidence_refinement()` 現在和 late-sold refresh 一樣，在 evidence verifier 成功/失敗回來後、以及 valuation 成功/失敗寫回前，檢查最新 saved progress 的 `product_identity` / `pricing_query_plan` 是否仍與開始時一致；若 identity correction 已更動 query context，會丟棄 stale AI refinement result。
- 後端 regression：新增 `test_ai_evidence_refinement_does_not_overwrite_identity_correction`，模擬 evidence delegate 執行期間 progress 已被 identity correction 改成 corrected query，確認 AI refinement 不覆蓋 correction。
- 前端修正：`pollScanProgress()` 會忽略 `scan_id` 不等於 async accepted scan 的 progress payload，避免 Scan A 的 late payload 進入 Scan B 的 polling update。
- 前端 regression：新增「ignores progressive snapshots for a different scan id」，確認 wrong scan payload 不觸發 `onProgress`，且會繼續 poll 到正確 scan。
- 文件更新：`docs/runbooks/scan-lifecycle.md` 與 `docs/rfcs/scan-state-machine-and-trace.md` 補上 AI evidence refinement 的 stale context guard ownership；`docs/BENCHMARKS.md` 更新 backend 315 / Extension 46。
- 決策：本輪不引入 background cancellation token / queue ownership layer；先以 context signature guard + UI scan_id guard 鎖住目前 async-capable local architecture 的核心 race。
- 驗證：
  - `CI=true pnpm --filter @flipradar/extension test -- --run main.test.ts -t "ignores progressive snapshots"`：PASS。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest services.agent.tests.test_app.AppTests.test_ai_evidence_refinement_does_not_overwrite_identity_correction`：PASS。
  - `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit`：PASS。
  - `CI=true pnpm --filter @flipradar/extension test -- --run`：PASS，46 tests。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest discover -s services/agent/tests`：PASS，315 tests。
  - `node packages/contracts/scripts/generate-contracts.mjs --check`：PASS。
  - `git diff --check`：PASS。

## 2026-08-02 — Architecture hardening plan adoption：Slice 1 benchmark consistency

- 查詢遠端 branch `origin/agent/add-architecture-hardening-plan`，確認其新增 `docs/ARCHITECTURE_HARDENING_PLAN.md`。
- 採納 plan 方向：先做 Slice 1「Documentation Consistency」，不一次性新增 provider 或大改 workflow。
- 決策：`docs/BENCHMARKS.md` 作為唯一 current benchmark / verification snapshot source；其他歷史架構或 evidence 文件只能保留過去任務的 implementation evidence，不再宣稱 current project-wide pass counts。
- 更新 `docs/ai-agent-workflow-architecture.md`：移除舊的 latest verification snapshot 數字，改指向 `docs/BENCHMARKS.md`。
- 更新 `docs/evidence/ai-identity-layer-verification.md` 與 `docs/evidence/platform-foundation-verification.md`：新增 current benchmark source 提示，並將「Latest local evidence」改為 historical local evidence。
- 注意：plan 建議新增 `docs/scan-lifecycle.md`，但 repo 已有 `docs/runbooks/scan-lifecycle.md` 與 `docs/rfcs/scan-state-machine-and-trace.md`；後續 Slice 2 應優先整合/更新既有文件，而不是新增重複 lifecycle 文檔。
- 驗證：
  - `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit`：PASS。
  - `CI=true pnpm --filter @flipradar/extension test -- --run`：PASS，45 tests。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest discover -s services/agent/tests`：PASS，311 tests。
  - `node packages/contracts/scripts/generate-contracts.mjs --check`：PASS。
  - `git diff --check`：PASS。

## 2026-08-02 — Architecture hardening plan adoption：Slice 2 scan lifecycle stale-update semantics

- 接續 `docs/ARCHITECTURE_HARDENING_PLAN.md` 的 Slice 2。因 repo 已有 `docs/runbooks/scan-lifecycle.md` 與 `docs/rfcs/scan-state-machine-and-trace.md`，本輪選擇整合既有 lifecycle 文件，不新增重複的 `docs/scan-lifecycle.md`。
- 更新 `docs/runbooks/scan-lifecycle.md`：補 allowed transitions、update ownership、Extension stale gate、Agent background guard、identity correction invalidation、degraded valuation suppression 與 safe partial data preservation 規則。
- 更新 `docs/rfcs/scan-state-machine-and-trace.md`：將 sequence policy 明確改為同 scan 僅接受 strictly newer payload；late sold refresh 必須在寫回前確認 identity/query context 仍是原本版本。
- 前端調整：`LatestProgressSequenceGate` 對同一 `scan_id` 改為拒絕 older or equal sequence payload，避免 identity correction 與 late refresh 同 sequence 時被舊 payload 覆蓋。
- 後端調整：`ScanService.refresh_late_sold()` 在 provider 成功或錯誤回來後，若最新 saved progress 的 `product_identity` 或 `pricing_query_plan` 已不同，會丟棄該 stale late-sold update。
- Regression：新增測試覆蓋 same-sequence stale UI payload rejection，以及 late sold provider 回來前 identity correction 已寫入時，不覆蓋 corrected query/result。
- 驗證：
  - `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit`：PASS。
  - `CI=true pnpm --filter @flipradar/extension test -- --run`：PASS，45 tests。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest discover -s services/agent/tests`：PASS，312 tests。
  - `node packages/contracts/scripts/generate-contracts.mjs --check`：PASS。
  - `git diff --check`：PASS。

## 2026-08-02 — Repository README merge and hygiene pass

- 合併遠端 branch `origin/agent/add-whatnot-flipradar-readme`，新增 portfolio-facing `README.md` 與 `docs/BENCHMARKS.md`。
- Repo cleanup 掃描結果：
  - `outputs/task40/` 與 `outputs/task45/` 雖然看起來像產物，但仍被 `docs/evidence/ai-evals/sold-comp-relevance.md` 與既有 Project Log 用作 AI/eval evidence；本輪保留，不當作垃圾檔刪除。
  - `.DS_Store`、`.tmp/`、`dist/`、`node_modules/`、`.venv/`、`__pycache__/` 都是 ignored local artifacts，不屬於 GitHub tracked repo；本輪不把它們納入 commit。
  - PRD / RFC / specs docs 仍被 specs、README 或 Project Log 引用；本輪保留作為決策/需求脈絡。
- 刪除 `services/agent/scripts/apify_smoke.py`：該 tracked smoke script 沒有 package script、test、README 或 runbook 引用；Apify 行為已有 provider tests 與 `docs/runbooks/live-provider-smoke.md` 作為正式驗證入口，保留孤立 script 會讓 smoke 流程有兩套來源。
- 驗證：
  - `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit`：PASS。
  - `CI=true pnpm --filter @flipradar/extension test -- --run`：PASS，45 tests。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest discover -s services/agent/tests`：PASS，311 tests。
  - `node packages/contracts/scripts/generate-contracts.mjs --check`：PASS。
  - `git diff --check`：PASS。

## 2026-08-02 — Architecture hardening Task 40：extension capture API cleanup

- 接續 Task 39，專門檢查 extension capture API 的殘留路徑。
- 發現 `captureVideoFrame()` / `recognitionFrameCrop()` / lower-center fallback crop constants 只剩 unit tests 直接引用；runtime scan path 已全部走 `captureScanFrame()`，並上傳 full-frame capture 給 backend `SubjectCropService`。
- 決策：刪除舊 exported `captureVideoFrame()` 與 normalized lower-center crop helper，讓 manual scan capture API 收斂為單一路徑；保留 private `captureVideoFrameRegion()`，因它仍負責 full-frame draw/resize/JPEG encode/canvas cleanup。
- 測試更新：原本驗證 lower-center crop 的測試改為驗證目前真實行為：full-frame source rect、長邊縮到 960、lensFrame 與 previewFrame 使用同一個 captured blob、cropDecision 為 `backend_subject_crop_v1`。
- 驗證：
  - `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit`：PASS。
  - `CI=true pnpm --filter @flipradar/extension test -- --run`：PASS，45 tests。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest discover -s services/agent/tests`：PASS，311 tests。
  - `node packages/contracts/scripts/generate-contracts.mjs --check`：PASS。
  - `git diff --check`：PASS。

## 2026-08-02 — Architecture hardening Task 38：final LangGraph ScanResult projection

- 接續 architecture-hardening Task 37，繼續縮小 `graph.py` 對回傳契約的直接責任。
- 新增 `scan_result_from_graph_state()`，把 final graph state → `ScanResult` 的 projection 搬到 `workflow/progress.py`，讓 `run_fixture_scan()` 只負責執行 graph 並交給 shared projection helper。
- 決策：本輪不改 LangGraph node routing、不改 complete/degraded 判斷、不改 degraded 時 valuation suppression、不改 candidates/evidence/evidence_decisions/warnings/timings/diagnostics/product_identity/pricing_query_plan/candidate_verification/recognition metadata 的回傳語義；只整理最後結果組裝的位置。
- 補 regression tests：確認 complete result 保留 valuation；degraded result 即使 graph state 有 valuation，也不會把 valuation 外露給 UI。
- 驗證：
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest services/agent/tests/test_workflow_progress.py`：PASS，11 tests。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest discover -s services/agent/tests`：PASS，311 tests。
  - `node packages/contracts/scripts/generate-contracts.mjs --check`：PASS。
  - `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit`：PASS。
  - `CI=true pnpm --filter @flipradar/extension test -- --run`：PASS，45 tests。

## 2026-08-02 — Architecture hardening Task 39：frontend subject-crop strategy residue cleanup

- 接續 Task 38 的 residual cleanup，檢查 `graph.py` / `scan_service.py` / workflow helpers / extension capture path 是否還有已抽離後的低風險殘留。
- 發現前端 `SubjectCropDecision.strategy` type union 仍宣稱支援舊 browser-side `saliency_grid_v1` 與 `fallback_lower_center_v1`，但目前 active scan path 已改成上傳 full frame，由 backend `SubjectCropService` 負責 crop。
- 決策：先移除已不會輸出的 stale strategy 值，只保留 `backend_subject_crop_v1`；不刪 `captureVideoFrame()` 舊 helper，因它仍是 exported helper 且有測試覆蓋，若要移除需另開 extension capture API cleanup 切片。
- 驗證：
  - `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit`：PASS。
  - `CI=true pnpm --filter @flipradar/extension test -- --run`：PASS，45 tests。
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest discover -s services/agent/tests`：PASS，311 tests。
  - `node packages/contracts/scripts/generate-contracts.mjs --check`：PASS。
  - `git diff --check`：PASS。

## 2026-07-31 — Subject crop PRD v1.0 MVP implementation

- 讀取 GitHub `docs/FlipRadar_Subject_Crop_PRD_v1.0.docx`，確認產品目標是「Lens 查詢前先定位使用者真正想查價的商品」，而不是在此階段直接解決 Hot Wheels 型號辨識。
- 決策：PRD 的 production target 是 Grounding DINO + Bounding Box Crop + Padding；目前仍為 MVP/local extension 流程，暫不引入 GPU worker、checkpoint 下載、object storage analysis endpoint 或多候選 overlay API。
- 本輪先實作可替換的 browser-side subject crop baseline：
  - 在 Chrome extension capture 階段新增 `captureScanFrame()`，區分送給 Lens 的 `lensFrame` 與 UI/History 保留的 `previewFrame`。
  - `lensFrame` 使用 subject crop selector：優先嘗試縮小 frame 的 saliency grid（邊緣/色彩紋理）找主體區域，再加 15% padding；若 pixel analysis 不可用或 crop 無效，fail-open 至 lower-center collectible crop。
  - `previewFrame` 保持完整原始截圖，避免使用者點 Scan 後主圖直接被替換成外部 listing 圖或裁切圖，保留可回溯的第一現場。
- 可觀測性：每次 capture 會在 Console 印出 `[FlipRadar] subject crop selected`，並在 panel dataset 暫存 `subjectCropStrategy`、`subjectCropAreaRatio`、`subjectCropRect`，方便下一輪真實直播 frame debug。
- 調整固定 fallback crop：由原本偏上大框改為偏下置中 collectible crop，降低直播畫面上方空白或背景文字主導 Lens 的機率。
- 風險記錄：browser-side saliency 不是 Grounding DINO，不會回傳 detector score/box candidate semantics；後續若導入 PRD 的正式 Subject Crop Service，應以同一個 `lensFrame` 邊界替換 selector，並新增 analysis_id、candidate_id、prompt_config_version 與 backend observability。
- 驗證：
  - `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit`：PASS。
  - `CI=true pnpm --filter @flipradar/extension test`：44 PASS。
  - `CI=true pnpm --filter @flipradar/extension build`：PASS。
- 下一步：
  - 用真實直播 frame 對比 crop 前/後 Serper Lens Top-1 title 是否更穩。
  - 若仍常聚焦錯誤，進入 PRD Stage 0 Spike：以 50–100 張 debug captures 評估 Grounding DINO/HF local worker 或手動框選 fallback。

## 2026-07-31 — Backend Grounding DINO SubjectCropService spike

- 根據使用者要求，從 browser-side workaround 回到 `FlipRadar_Subject_Crop_PRD_v1.0.docx` 的方案 B：backend Subject Crop Service + Grounding DINO detector + bounding box crop + 15% padding。
- Contract 更新：`StageTiming.stage` 新增 `subject_crop`，scan result/progress 可以直接呈現 crop stage 耗時。
- 後端新增 `services/agent/src/flipradar_agent/subject_crop.py`：
  - `SubjectCropService`：在 recognition 前處理 frame bytes，成功輸出 cropped JPEG，失敗 fail-open 原圖。
  - `GroundingDinoDetector`：Hugging Face `AutoModelForZeroShotObjectDetection` lazy provider seam，支援 `IDEA-Research/grounding-dino-tiny`。
  - `PillowImageProcessor`：EXIF orientation、RGB convert、original-coordinate crop、JPEG encode。
  - Prompt presets：`diecast / figure / card / collectible / generic_product`。
  - Ranking：`0.60 detector_score + 0.20 center_score + 0.15 area_score + 0.05 prompt_priority`，與 PRD 初始公式一致。
  - Padding：使用 PRD 的 15% box padding + clamp。
- Scan pipeline 更新：
  - `ScanService.run_scan()` 開頭執行 subject crop，sync/async 走同一套。
  - crop 成功後，recognition adapter 收到 cropped bytes；後端 debug capture 會保存實際送 Lens 的 crop frame。
  - crop disabled / no detection / error 都會加入 `subject_crop` timing，並用原圖繼續，不阻斷查價。
- Frontend 修正：
  - Chrome extension 不再先做 browser-side saliency crop；現在上傳完整 frame，由 backend SubjectCropService 負責裁切，避免前端 crop 污染 DINO 的原圖判斷。
  - Console/dataset strategy 改為 `backend_subject_crop_v1`，表示前端只是上傳完整 frame。
- Dependency 更新：`services/agent` 新增 `pillow`、`torch`、`transformers`，並更新 `uv.lock`。
- 本機時間測試（Mac CPU，`IDEA-Research/grounding-dino-tiny`，debug frame `20260731-195611-e2feb746-frame.jpg`）：
  - PRD 預設 `box_threshold=0.30 / text_threshold=0.25`：可跑模型，但該直播 frame 無 usable detection，fail-open 原圖；warm 約 3.0–3.2s。
  - 探測 threshold `0.05 / 0.05`：成功偵測 `selected_box=(143,334,437,532)`，`padded_box=(99,304,482,562)`，crop size `383×258`。
  - CPU cold/model load：首次約 12.8–39.3s（含 HF metadata/cache/model load）。
  - CPU warm runs：約 2.94–5.85s，p50 約 3.6–3.8s。
  - 結論：CPU spike 可證明流程可行，但不達 PRD production GPU gate（warm p50 ≤400ms / p95 ≤800ms）；若要上線預設啟用，需要 GPU 或更輕量 detector。
- 驗證：
  - `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit`：PASS。
  - `CI=true pnpm --filter @flipradar/extension test`：44 PASS。
  - `CI=true pnpm --filter @flipradar/extension build`：PASS。
  - `node packages/contracts/scripts/generate-contracts.mjs --check`：PASS。
  - `PYTHONPATH="services/agent/src:packages/contracts/generated/python" services/agent/.venv/bin/python -m unittest services.agent.tests.test_subject_crop services.agent.tests.test_app.AppTests.test_live_scan_applies_subject_crop_before_recognition services.agent.tests.test_recognition services.agent.tests.test_identity`：48 PASS。
- 下一步：
  - 若繼續使用 DINO，建議先以 `GDINO_BOX_THRESHOLD=0.05` 做 shadow/debug，不直接開正式估值；收集 20–50 張真實 frame 的 detection boxes。
  - 評估更輕 detector 或手動框選 fallback，避免每次 scan 增加 3–5 秒。

## 2026-07-31 — Marketplace prefix cleanup and vehicle-casting query preservation

- Log diagnosis：第二筆 scan 的 Serper Lens top candidate 為 `Amazon.com: Hot Wheels Premium - Fast & Furious - Furious 7 - 2/5 - 1967 Chevy Camaro Offroad : Toys & Games`，但 pricing keyword 變成 `hot wheels com fast furious furious 1967 premium`，導致 `1967 Chevy Camaro Offroad` 這個主體車名沒有進入查價 query。
- Root cause：
  - recognition title sanitizer 只清理 suffix / social-video noise，未清 `Amazon.com:` 這類 marketplace prefix，也未清 `: Toys & Games` 類末端分類。
  - deterministic identity normalizer 將 `Amazon.com` 拆成 `amazon` / `com`；`amazon` 已被移除，但 `com` 未列為 noise。
  - normalizer 以 bounded token 截斷時，若 marketplace token 出現在 `Hot Wheels` 前，可能提前吃掉 token budget；再加上 `2/5` 被當成 identifier 加回 pricing query，造成 evidence gate 要求不合理 anchors。
- Fix：
  - Recognition 顯示名稱會移除 marketplace prefix（Amazon/eBay/Walmart/Target）與尾端 `Toys & Games` / `Hobbies` 類分類。
  - Identity normalizer 新增 `com/toys/games/hobbies` noise token，並在 bounded identity tokens 中從合法 `Hot Wheels` anchor 起算；若四位年份緊貼品牌前方則保留。
  - `x/y` 系列位置（如 `2/5`）仍保留在 identity debug identifiers，但不再加入 pricing query anchors。
- Sample after fix：
  - Normalized identity：`hot wheels premium fast furious furious 1967 chevy camaro offroad`
  - Casting：`1967 Chevy Camaro Offroad`
  - Primary pricing query：`hot wheels 1967 chevy camaro offroad premium`
- 驗證：`PYTHONPATH="services/agent/src:packages/contracts/generated/python" services/agent/.venv/bin/python -m unittest services.agent.tests.test_recognition services.agent.tests.test_identity` PASS，44 tests。

## 2026-07-28 — Production portfolio P0 kickoff: structured identity and query plan

- 依 `docs/FlipRadar_Production_Oriented_Portfolio_PRD.md` 啟動 P0 Core Technical Depth；本輪採 Lean Industrial，不啟動額外 subagent。
- 新增 `specs/production-portfolio-core/` 三件套，將 PRD 的 Structured Product Identity、Canonical PricingQueryPlan、pricing traceability 與 repricing consistency 切成可驗收需求/設計/任務。
- Contract 新增 `ProductIdentity` 與 `PricingQueryPlan`，並在 `ScanResult` / `ScanProgressResult` 中以 optional 欄位回傳；`WorkflowDiagnostics` 新增 identity/query version、primary pricing query 與 required anchors。
- 後端新增 deterministic `build_product_identity` 與 `build_pricing_query_plan`：將 Lens candidate 轉成有 field confidence、uncertain fields、source candidate ids 與 bounded query anchors 的 domain object。
- LangGraph workflow 新增 `build_pricing_query_plan` stage；comp provider 收到 `PricingQueryPlan.primary_query`，不再直接使用 raw visual-search title 查價。
- Repricing path 補強：若 candidate verifier 選擇不同候選，會重新建立 identity/query plan 後再查價，避免舊 query 污染新候選。
- Extension diagnostics 與 Copy diagnostics payload 顯示 primary pricing query、query version 與 required anchors，便於後續分析 active/sold 價格失準。

## 2026-07-28 — Product identity visible in decision dashboard

- 接續 production portfolio P0，將 `ProductIdentity` 從 API/debug payload 推進到主 decision dashboard 可見區塊。
- Frontend 新增 `ProductIdentityViewModel`，顯示 Casting、Year、Color、Variant、Packaging、uncertain fields、identity version 與實際 pricing query。
- Sync 與 async progress dashboard 都透過同一個 `productIdentityViewModel()` fallback：若舊 scan 尚無 `product_identity`，會退回 diagnostics 的 `normalized_identity`。
- 主 UI 在 candidate image/name 下方新增 compact Product identity card；欄位採兩欄網格與 `overflow-wrap:anywhere`，避免撐寬 floating dashboard。
- `createDiagnosticsPayload()` 測試補強 identity/query trace assertions，確保 Copy diagnostics 可以回報實際查價 query 與 required anchors。

## 2026-07-28 — EvidenceDecision trace and rejected comparisons UI

- Contract 新增 `EvidenceDecision`，並讓 `ScanResult` / `ScanProgressResult` 以 optional `evidence_decisions` 回傳 accepted/rejected evidence gate 結果。
- Evidence relevance pipeline 現在會把每筆 provider evidence 轉成 decision record：`evidence_id`、accepted、relevance score、rejection reasons、verifier provider/version、evidence kind 與 source title。
- LangGraph `verify_evidence_relevance` node 保留 `evidence_decisions`，但 valuation 仍只接收 accepted evidence，確保 rejected listing 不污染 max bid。
- Async progress、job store derived progress、late sold refresh path 會保留既有 evidence decisions，避免背景 sold update 清掉前端可觀測性。
- Extension dashboard 新增 compact `Rejected comparisons` 區塊，顯示最多 5 筆 rejected evidence title/kind/reason；Copy diagnostics payload 同步包含 rejected comparison 摘要。
- 補強 frontend/backend tests，覆蓋 rejected evidence decision 回傳、UI view model 與 diagnostics payload。

## 2026-07-28 — User-editable identity correction and repricing loop

- Contract 新增 `IdentityCorrectionRequest`，支援前端送出 corrected `ProductIdentity` 與 optional contemplated bid。
- Agent 新增 `POST /api/v1/scans/{scan_id}/corrections`：讀取既有 scan progress，保存 corrected identity，重建 `PricingQueryPlan`，重新 retrieve comps，重新跑 evidence relevance gate，再用 deterministic valuation 產生更新後 progress。
- Correction path 的 valuation 仍只接收 accepted evidence；若 repricing 或 valuation 失敗，會保留 corrected identity/query plan 並回 degraded result。
- `WorkflowDiagnostics` 會更新 corrected primary pricing query、identity/query version、evidence counts、rejection reasons 與 `user_identity_correction` risk flag。
- Extension Product identity card 新增 `Edit & re-run pricing`，目前用 minimal prompt flow 編輯 casting、release year、color、rarity variant；後續可替換為專用 modal，不需改 backend contract。
- 補強 tests：backend endpoint 驗證 correction 會 rebuild query/reprice；frontend client test 驗證 correction URL/header/body 與 progress response。

## 2026-07-28 — Hot Wheels identity/query plan regression dataset

- 新增 `identity_query_plan_eval.py`，把 PRD 要求的 structured `ProductIdentity` 與 canonical `PricingQueryPlan` 轉成可重跑 domain eval。
- 新增 `services/agent/tests/fixtures/identity_query_plan.hotwheels.jsonl`，共 30 筆 cases，覆蓋 Honda Civic、Ferrari F40、Custom '62 Chevy、Treasure Hunt / Super Treasure Hunt、Mini Truck、Mazda RX7/Cosmo、JDM、premium/mainline、screen-time、color/year/identifier 與 Matchbox control case。
- 新增 `test_identity_query_plan_eval.py`，驗證 dataset schema、duplicate case id 防呆與 30/30 exact match gate。
- `package.json` 新增 `agent:eval:identity-query-plan`，供 CI 或本地 regression gate 執行。
- 驗證：Identity query plan eval 30/30 PASS，exact match rate 1.0。

## 2026-07-19 — MVP platform foundation planning baseline

### 做了什麼

- 依使用者要求使用 `spec-dev-loop` 的 **Lean Industrial / MVP Mode** 執行下一階段技術棧與基礎建設規劃。
- 讀取 repo 現況、`.codex/agents` prompt、`.ai-rules/*`、`docs/Performance_Optimization_RFC.md`、`docs/prd-flipradar-reliability-product-improvement.md`、現有 `specs/` 與主要 package/pyproject。
- 啟用 `steering_architect` 做 high-level stack audit；結論指出 FlipRadar 已從空 PoC 進入 Chrome Extension + FastAPI/LangGraph Agent + Contracts + SQLite/cache + provider adapters 的 MVP platform 階段。
- 新增 [MVP Platform Foundation brief](../specs/mvp-platform-foundation/mvp-brief.md)，作為後續技術棧/基礎建設工作的主控規劃。
- 更新 `.ai-rules/product.md`、`.ai-rules/tech.md`、`.ai-rules/structure.md` 的 2026-07-19 current baseline，避免後續 agent 誤用早期 PoC-only / eBay Browse-only / 空 repo 描述。

### 判斷

- 下一階段不應先大量新增 provider；P0 應優先解決 sold evidence reliability、diagnostics、canonical query builder 與 evidence relevance gate。
- AI 的最大價值應放在 identity/query/evidence refinement，不應阻塞 first estimate，也不應負責 deterministic valuation arithmetic。
- Active-first / sold-late-refresh 是目前最適合 MVP 直播決策旅程的產品形態。

### 驗證方式

- 本輪為規劃/文件變更，未修改產品碼。
- 已保留既有未提交前端/UI 變更，不覆蓋使用者或前序工作。

### 下一步

- 執行 `specs/mvp-platform-foundation/mvp-brief.md` Tasks 3–6：canonical query builder、sold evidence relevance gate、noisy sold regression fixtures、diagnostics rejection summary。

## 2026-07-19 — Sold evidence relevance gate

### 做了什麼

- 執行 `specs/mvp-platform-foundation/mvp-brief.md` Tasks 3–6。
- 調整 `canonical_comp_keyword()`：Hot Wheels title 不再過早截斷 7 個 token，並支援「年份 + Hot Wheels」開頭的 title，保留 `Ford Mustang GT HC27`、`Custom '62 Chevy Pickup Lucas Oil` 等價格關鍵 identity anchors。
- 新增 `sold_listing_relevance()`：
  - 低於 identity threshold 的 sold listing 不進入 `PriceEvidence`。
  - 排除 category / pick-list / broad Mainlines 類 title。
  - 排除 lot / choose / set / multipack 等 valuation-ineligible title form。
  - 排除未在 candidate 中出現的 prototype / factory test run 等特殊高價 outlier。
  - 要求短 model anchor token 在 listing title 中可找到，降低 broad query 的錯誤污染。
- 將 relevance gate 接入 Apify sold adapters 的 normalization 階段；rejected sold rows 不會再進入 valuation。
- Apify debug timing log 新增 `rejected_count` 與 `rejection_sample`，可看到 rejected item id、title、identity score 與原因。
- 新增 Hot Wheels regression fixture：`sold_comp_relevance_v2.hotwheels_regression.jsonl`，覆蓋 Mustang/Plymouth GTX、Mainlines pick-list、Custom '62 Chevy prototype outlier 與正例。
- `comp_relevance_eval_v2` 改用同一套 sold listing relevance 判斷，避免 eval 與 production filter 分叉。

### 為什麼

- 近期 log 顯示 Apify sold provider 常有回傳，但 broad keyword 與 permissive normalization 會讓 unrelated sold comps 進入估值，例如 Mustang query 命中 Plymouth GTX / Mainlines pick-list，或 Custom '62 Chevy query 命中 prototype/factory-test 高價 outlier。
- MVP 階段寧可讓 sold verification 顯示 insufficient relevant evidence，也不要用錯誤成交價污染 active-first 決策。

### 驗證方式與結果

- `PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest services.agent.tests.test_apify services.agent.tests.test_comp_relevance_eval services.agent.tests.test_comp_relevance_eval_v2 -q`：**36 PASS**。
- `PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest discover -s services/agent/tests -q`：**177 PASS**。

### 狀態與留下的債

- Tasks 3–6：**完成**。
- 下一步：Tasks 7–9，定義更正式的 scan diagnostics summary，並讓 UI copy diagnostics 更完整地呈現 selected keyword、accepted/rejected evidence 與 provider timing。

## 2026-07-19 — Scan diagnostics summary contract and copy payload

### 做了什麼

- 執行 `specs/mvp-platform-foundation/mvp-brief.md` Tasks 7–9。
- 擴充 `WorkflowDiagnostics` contract，新增 compact scan diagnostics 欄位：
  - `selected_candidate_name`
  - `selected_pricing_keyword`
  - `sold_raw_count`
  - `sold_accepted_count`
  - `sold_rejected_count`
  - `sold_rejection_reasons`
- 重新生成 TypeScript/Python contracts。
- LangGraph workflow diagnostics 現在會帶出 selected candidate、canonical pricing keyword 與 sold gate summary。
- Late sold refresh diagnostics 也會合併 sold provider raw/accepted/rejected summary，避免 fast estimate 與 late sold refresh 兩條路徑診斷不一致。
- Extension dashboard view model 保留原始 `diagnostics` 與 `timings`。
- 新增可測的 `createDiagnosticsPayload(...)`，Copy diagnostics 會輸出 workflow、provider evidence counts、sold rejection reasons 與 stage timings。
- `formatWorkflowDiagnostics(...)` 文字版也顯示 selected keyword 與 sold evidence gate summary。

### 為什麼

- 之前 debug log 已能看到 provider 細節，但使用者在 UI 或貼回診斷時不容易知道「這次 scan 為什麼價格/候選/售價證據長這樣」。
- 這輪把 diagnostics 變成跨 Agent/Extension contract 的 MVP 能力，支援後續 AI verifier、query builder 與 evidence filter 調優。

### 驗證方式與結果

- `node packages/contracts/scripts/generate-contracts.mjs --check`：**PASS**。
- `PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest services.agent.tests.test_app services.agent.tests.test_apify services.agent.tests.test_comp_relevance_eval_v2 -q`：**72 PASS**。
- `PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest discover -s services/agent/tests -q`：**178 PASS**。
- `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit`：**PASS**。
- `node_modules/.bin/vitest run tests/main.test.ts` from `apps/extension/`：**42 PASS**。

### 狀態與留下的債

- Tasks 7–9：**完成**。
- 下一步：Tasks 10–12，正式化 `FLIPRADAR_VERIFIER_PROVIDER` 的 AI verifier abstraction，讓 AI 專注 identity/query/evidence refinement，而不是 deterministic valuation arithmetic。

## 2026-07-19 — AI verifier abstraction and execution checklist

### 做了什麼

- 新增 [Platform Foundation Checklist](platform-foundation-checklist.md)，讓每輪都能看到已完成、當前焦點與下一步。
- 執行 `specs/mvp-platform-foundation/mvp-brief.md` Tasks 10–12。
- 新增 `DisabledCandidateVerifier`，正式支援 `FLIPRADAR_VERIFIER_PROVIDER=disabled|off`。
- `disabled` verifier 是明確 no-op policy，不是 silent fallback：它保留 fast estimate，回報 verifier disabled，不阻塞 pricing。
- `FLIPRADAR_VERIFIER_PROVIDER` 現在 MVP 支援：
  - unset / `deterministic`
  - `disabled` / `off`
  - `openai` with deterministic fallback when API key is missing
- 新增 [AI verifier abstraction decision](decisions/ai-verifier-abstraction.md)，記錄 AI 的責任邊界：identity/query/evidence refinement 可以 AI 化，valuation arithmetic 不交給 AI。
- 補測試確認 disabled provider selection 與 disabled verifier 行為。
- 既有 OpenAI verifier 測試使用 mocked HTTP client 與 synthetic frame，不需要真實 OpenAI API key。

### 為什麼

- 這讓 FlipRadar 的 AI 層更適合履歷說明：AI verifier 是 LangGraph workflow 的 optional refinement node，而不是阻塞首個估值或取代 deterministic valuation 的黑盒。
- `disabled` provider 讓後續可做 performance / UX 對照：fast estimate only vs. deterministic verifier vs. future OpenAI verifier。

### 驗證方式與結果

- `PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest services.agent.tests.test_verification services.agent.tests.test_app -q`：**44 PASS**。
- `PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest discover -s services/agent/tests -q`：**180 PASS**。
- `node packages/contracts/scripts/generate-contracts.mjs --check`：**PASS**。
- `apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit`：**PASS**。
- `node_modules/.bin/vitest run tests/main.test.ts` from `apps/extension/`：**42 PASS**。

### 狀態與留下的債

- Tasks 10–12：**完成**。
- 下一步：Tasks 13–15，整理 scan state machine、SQLite/in-memory progress ownership，以及 active-first/sold-late UI 穩定化。

## 2026-07-19 — Scan lifecycle and UX stabilization docs

### 做了什麼

- 執行 `specs/mvp-platform-foundation/mvp-brief.md` Tasks 13–15。
- 新增 [Scan lifecycle runbook](runbooks/scan-lifecycle.md)，正式記錄 `captured → recognized → fast_priced → verification_pending/verified/repricing → completed/degraded` 的 state machine 與 late sold refresh 行為。
- 新增 [Progress persistence ownership decision](decisions/progress-persistence-ownership.md)，釐清 MVP 階段 in-memory `progress_store` 與 SQLite `ScanJobStore` 的責任分工。
- 新增 [Active-first / Sold-late UI decision](decisions/active-first-sold-late-ui.md)，固定 UI 語義：Active Listings 是快速決策主卡，Sold Listings 是下方驗證/升級 lane，History 保持緊湊。
- 更新 [Platform Foundation Checklist](platform-foundation-checklist.md)，Tasks 13–15 已完成，下一步為 Tasks 16–18。

### 為什麼

- 這些文件讓後續 LangGraph/Agent 優化可以安全推進：每個狀態、儲存責任、UI 區塊語義都可被引用，不需要每次從程式碼反推。
- 對履歷敘事而言，這讓 FlipRadar 更像一個可觀測、可演進的 AI decision-support workflow，而不是臨時拼接的 API demo。

### 驗證方式與結果

- 本輪為文件/架構決策更新，未修改產品碼。
- 依據現有程式碼與已通過測試的行為整理：`ScanService`、`ScanJobStore`、Extension active-first dashboard/history、late sold refresh 與 diagnostics。

### 狀態與留下的債

- Tasks 13–15：**完成**。
- 下一步：Tasks 16–18，將 sold relevance fixtures、local verification commands 與 optional live provider smoke test 整理成可重複執行的 MVP verification gate。

## 2026-07-14 — Repo cleanliness audit and conservative cleanup

### 做了什麼

- 依使用者要求啟用 `steering_architect` / `analyzer` 方向的完整盤點，主線同步檢查 tracked source、ignored runtime artifacts、docs/spec references 與 test/import evidence。
- 刪除未使用 extension skeleton entrypoint：`apps/extension/src/index.ts`。
  - `apps/extension/index.html` 實際入口為 `/src/main.ts`。
  - Chrome manifest 實際載入 built `content-script.js` / `service-worker.js`。
  - `EXTENSION_SKELETON_READY` 無任何引用。
- 清理 ignored local artifacts：`.DS_Store` 與 Python `__pycache__/`。
- 新增 repo cleanliness audit（後續 docs cleanup 未保留獨立檔案；相關整理結果回寫至本檔與 `docs/README.md`），記錄保留 / 可刪 / 文件債 / regression checks。
- 修正仍指向已刪除 `docs/FlipRadar_PRD_vNext.md` 的文件引用，改為標示 superseded 並指向 current reliability PRD。
- `.ai-rules/product.md`、`.ai-rules/structure.md`、`.ai-rules/tech.md` 加入 2026-07-14 current-state overlay，避免後續 agent 誤用早期「尚無產品碼／eBay Browse-only」steering 基線。

### 判斷

- `outputs/task40/`、`outputs/task45/`、`evals/comp-relevance/`、`comp_relevance_eval*` 暫不刪除；它們是 AI/eval evidence 與 sold-comp relevance tooling，不是 runtime 垃圾。
- generated contracts 暫不刪除；目前是 Python/TypeScript shared contract 的 committed source of truth。

## 2026-07-08 — vNext Performance Cache & Persistence Steps 1–9

### 做了什麼

- 確認 GitHub `main` 上的新文件：
  - FlipRadar PRD vNext（後續已由 git commit `61f320a` 刪除／由 reliability PRD 接續）
  - [Performance Optimization RFC](Performance_Optimization_RFC.md)
- 依 RFC §18 的建議順序，執行 Step 1：SQLite storage foundation、Step 2：scan job persistence、Step 3：recognition cache、Step 4：comp cache、Step 5：cache pipeline diagnostics/timing integration、Step 6：timing analyzer、Step 7：stale-while-revalidate、Step 8：Apify async lifecycle companion、Step 9：app-level Apify async feature flag。
- 新增 [performance-cache-persistence spec](../specs/performance-cache-persistence/requirements.md)，把 vNext performance 工作拆成 storage、scan jobs、recognition cache、comp cache、timing analyzer、stale-while-revalidate 與 Apify async lifecycle。
- 新增 `services/agent/src/flipradar_agent/storage.py`：
  - `FLIPRADAR_AGENT_DB_PATH` path resolution。
  - 預設 `~/.flipradar/agent.db`。
  - SQLite schema initialization。
  - `scan_jobs`、`recognition_cache`、`comp_cache`、`provider_timings`、`provider_runs` tables。
  - file-backed database 啟用 WAL 與 foreign keys。
- 新增 `services/agent/tests/test_storage.py` 覆蓋 path resolution、schema creation、WAL/foreign keys、idempotent initialization。
- 新增 `services/agent/src/flipradar_agent/jobs.py`：
  - `ScanJobStore` create/save/read API。
  - `ScanProgressResult` durable snapshot persistence。
  - final/degraded progress 的 completion/error metadata。
- 新增 `services/agent/tests/test_jobs.py` 覆蓋 create job、save progress、read progress、final error metadata。
- `create_app(...)` 新增 optional `job_store` integration；啟用時寫入 SQLite，同時保留既有 in-memory `progress_store` 行為。
- 新增 `services/agent/src/flipradar_agent/cache.py`：
  - `RecognitionCache` 以 `recognition:{provider_id}:{frame_sha256}` 作為 key。
  - 只儲存 usable recognition result；`unsupported` 不寫入 cache。
  - 支援 TTL、fresh hit、expired、hit count 與 last hit timestamp。
  - `CachedRecognitionAdapter` 在 cache miss 時呼叫原 recognition provider，fresh hit 時直接返回 cached result。
- `create_app(...)` 在 SQLite persistence 啟用時會自動包上 recognition cache；可由 `FLIPRADAR_ENABLE_SQLITE_PERSISTENCE=1` 或 `FLIPRADAR_AGENT_DB_PATH` 啟用。
- 擴充 `services/agent/src/flipradar_agent/cache.py`：
  - `CompCache` 以 `comp:{provider_id}:{evidence_kind}:{canonical_keyword_hash}` 作為 key。
  - 支援 active listing 與 sold transaction 不同 TTL/stale policy。
  - 支援 `miss`、`fresh_hit`、`stale_hit`、`expired` 狀態。
  - `CachedCompProvider` 在 fresh hit 時直接返回 cached evidence；miss/stale/expired 仍走原 provider 並更新 cache。
- `create_app(...)` 在 SQLite persistence 啟用時會自動包上 cacheable comp providers，包括 active provider、sold provider 與 late sold provider。
- 新增 `services/agent/src/flipradar_agent/diagnostics.py`：
  - `ProviderTimingStore` 寫入 SQLite `provider_timings`。
  - cache-backed recognition/comp stages 會記錄 provider ID、stage、status、duration、keyword、result count、error code 與 cache state。
  - app 層測試驗證 manual scan 後可看到 recognition 與 comp 的 `miss` / `fresh_hit` timing rows。
- 新增 `services/agent/scripts/analyze_timings.py`：
  - 讀取 SQLite `provider_timings`。
  - 輸出 provider latency p50/p90/p95/max、cache fresh hit rate、error counts、slowest keywords 與 average normalized result count。
  - 支援 `--db` 與 `--limit`。
- 新增 `services/agent/tests/test_analyze_timings.py` 覆蓋報表摘要與 missing database case。
- `CachedCompProvider` 新增 stale-while-revalidate：
  - `stale_hit` 且未 expired 時立即返回 cached evidence。
  - 使用背景 thread 透過原 provider path refresh cache。
  - 使用 in-memory refresh lock 避免同 provider/evidence kind/keyword 重複 refresh。
  - refresh success/error 會寫入 `provider_timings`，cache_state=`stale_refresh`。
- `services/agent/tests/test_cache.py` 新增 stale return、background refresh 與 duplicate refresh suppression 測試。
- 新增 `services/agent/src/flipradar_agent/provider_runs.py`：
  - `ProviderRunStore` durable provider run metadata。
  - 支援 start/poll/collect lifecycle 的 upsert 與讀取。
- 擴充 `services/agent/src/flipradar_agent/apify.py`：
  - `ApifyRunClient.start_run(...)`
  - `ApifyRunClient.get_run(...)`
  - `ApifyRunClient.get_dataset_items(...)`
  - `ApifySoldListingsAsyncProvider` 使用 Memo23 actor input shape 與既有 normalization path。
  - 現有 sync Apify adapter 保持預設可用，未被替換。
- 新增 `services/agent/tests/test_provider_runs.py` 與 Apify async lifecycle 測試，覆蓋 start/poll/fetch/normalize/persist。
- `FLIPRADAR_APIFY_ASYNC_RUNS=1` 現在會讓 app sold provider factory 選用 async sold provider。
- `ApifySoldListingsAsyncProvider.retrieve(...)` 新增 bounded polling path，讓目前 graph 可端到端使用 async lifecycle provider；未設定 flag 時仍使用 sync provider。
- 新增測試覆蓋 app-level feature flag provider selection 與 async polling retrieve。
- 移除使用者要求刪除的本機未追蹤 PDF：`FlipRadar Product Requirements Document.pdf`。

### 為什麼

- PRD/RFC 指出目前性能瓶頸不是 UI，而是 critical scan path 過度依賴 live external providers。
- 先建立本機 persistence/cache 基礎，可在不增加 provider race、不重做 UI、不依賴短 timeout 的前提下，逐步降低重複等待與 API 消耗。

### 驗證方式與結果

- `PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest discover -s services/agent/tests -q`：**151 PASS**。
- `services/agent/.venv/bin/python -m compileall -q services/agent/src`：**PASS**。

### 狀態與留下的債

- RFC Step 1：**完成**。
- RFC Step 2 `scan_jobs` persistence：**完成**。
- RFC Step 3 recognition cache：**完成**。
- RFC Step 4 comp cache：**完成**。
- RFC Step 5 cache pipeline diagnostics/timing integration：**完成**。
- RFC Step 6 timing analyzer：**完成**。
- RFC Step 7 stale-while-revalidate：**完成**。
- RFC Step 8 Apify async lifecycle companion：**完成**。
- Step 9 app-level Apify async feature flag：**完成**。
- 下一步：commit/push 本輪 feature-flag 接入，或用真實 token 做一次本機端到端 smoke。
- 本輪沒有改 Extension UI，也沒有改 provider selection/race 策略。

## 2026-06-28 — Phase 0 Steering / G0

### 做了什麼

- 從 `FlipRadar_PRD.md` 與使用者決策建立並確認：
  - [Product steering](../.ai-rules/product.md)
  - [Technical steering](../.ai-rules/tech.md)
  - [Repository structure steering](../.ai-rules/structure.md)
- 確認 Chrome-first monorepo、單一本機 Python Agent service、LangGraph 三節點、carded Hot Wheels Manual Scan 與 `<10s` cold E2E 目標。
- 確認 PoC 使用 eBay Browse `search_by_image` active-listing proxy；不得把 asking/current bid 稱為 sold price，crawler 不在 PoC。
- 使用者表示 `reference_project` 已移除；steering 記錄先前暴露過的 credential 仍須由擁有者在 provider 端確認撤銷／輪替，專案文件不宣稱外部處置已完成。

### 為什麼

- 將產品範圍、技術信任邊界與 repo 模組責任固化，避免 Phase 1/2 偷渡交易能力、crawler、Spring Boot、MCP、Redis 或 production infra。

### 狀態

- `.ai-rules/` 三檔齊全且使用者確認。
- **G0：PASS（限首個 PoC 範圍）**。

### 留下的債

- 長期合法 sold-data provider、production auth/tenant、auto mode、其他品類與完整 eval/observability 均未定案，不能由下游自行擴張。

## 2026-06-28 — Phase 1 Requirements

### 做了什麼

- 建立 [requirements.md](../specs/manual-scan-valuation-poc/requirements.md)，包含 R1–R38 與 B1–B11。
- 將 Manual Scan、recognition、provider-neutral comp、active-listing proxy、valuation、UI、安全／資料治理、telemetry、cold latency 與 golden seed 寫成可驗收 contract。
- 使用者於 2026-06-28 確認整份 requirements。

### 為什麼

- 讓每條需求可由單一主要測試驗收，並明確保留「非 sold history」、不交易、低信心 abstain 與無證據不估值的邊界。

### 狀態

- Requirements：**CONFIRMED**。

### 留下的債

- eBay access/quota、model/catalog license、CPU cold latency、frame capture 可行性與 golden rights 仍是 Build 前置驗證，不得被 requirements 確認誤解為已通過。

## 2026-06-29 — Phase 1 Design r4

### 做了什麼

- 建立並修訂 [design.md](../specs/manual-scan-valuation-poc/design.md) 至 r4。
- 根據 architect findings 補強：
  - provider-neutral `PriceEvidence` 與 future sold adapter 邊界；
  - asking primary／current-bid supplemental，禁止 raw pooling；
  - MV3 capture context、ROI 與 fail-closed；
  - JSON Schema single source、deadline、dataset leakage 與 frame disposal。
- 根據 security findings 補強 canonical loopback/pairing、model supply chain、image parser、capture、OAuth、UI、golden governance、capability gates、Chrome-owned integrity surface、pre-body ASGI guard、stateless CORS 與 isolated worker hygiene。
- 使用者於 2026-06-29 確認 design r4、DC1–DC6、CV proposal、capture fallback、pairing、tooling 與 B11 precondition。
- `architect`：**APPROVE**。
- `security`：**APPROVE**，0 Critical／High／Medium blocker；nonblocking clarifications 必須進入 tasks 並保留證據。
- 建立 [G1 decision record](decisions/manual-scan-valuation-poc.md)，策展 Accepted ADR-001–005、取捨、10x 壓力點、最可能失敗點與六維評分。

### 為什麼

- 在 Build 前封閉架構、證據語義、安全邊界與 failure routing，並讓未來 sold-data adapter 可替換而不改 graph/base contract。

### 狀態

- Design：**CONFIRMED / APPROVED**。
- Architect/Security 雙簽：**完成**。
- 未建立任何測試、security、performance、provider、model 或 golden-data 的通過 evidence。

### 留下的債

- Design §14 的 Build preconditions 尚未執行。
- Security nonblocking clarifications 尚待依 tasks 實作並保存測試證據。

## 2026-06-29 — Phase 1 Tasks / G1

### 做了什麼

- [tasks.md](../specs/manual-scan-valuation-poc/tasks.md) 已建立 33 個原子 tasks，回指 R1–R38。
- Task 1–7 被定義為阻擋性 Build preconditions；任一 FAIL 必須停止相依工作並回 Phase 1。
- 使用者於 2026-06-29 確認 tasks 的範圍、順序、agent 指派、驗收標準與 Task 1–7 的阻擋性。

### 狀態

- Tasks：**CONFIRMED — 2026-06-29**。
- Requirements、design、tasks 已逐份確認；design 已取得 architect/security 雙簽，且 decisions record 已建立。
- **G1：PASS**。
- Phase 2 可從 Task 1 開始；Task 1 尚未執行，沒有任何 Build precondition 或 evidence 被標為通過。
- Task 1–7 全部 PASS 前，Task 8 之後的產品實作仍未解鎖。

### 下一步

1. 進入 Phase 2，依已確認順序從 Task 1 開始。
2. 每項只在實際證據存在時勾選，不得建立假 evidence。
3. Task 1–7 任一 FAIL 時停止相依工作並回 Phase 1，不得以 waiver、crawler 或降低門檻繞過。

## 2026-06-29 — Workflow Mode Switch

### 做了什麼

- 使用者明確將開發流程由 **Full Spec Mode** 切換為 **Lightweight Industrial MVP Mode（Lean Industrial）**。
- 新增 [MVP brief](../specs/manual-scan-valuation-poc/mvp-brief.md)，以 M1–M10 作為精簡交付順序；原 requirements、design 與 33-task 清單保留作完整追溯與 post-MVP backlog。
- 新增精簡 MVP decision record 與 MVP evidence log（早期 `fliper` typo 命名文件已於 2026-08-08 docs cleanup 刪除；歷史內容見 Git history）。

### 為什麼

- 保留 Requirements、Design、API Contract、前後端分層、QA 與文件，同時降低 MVP 前的多方重複審查、完整 dossier 與效能矩陣成本。

### 驗證方式

- 本輪只比對新版 `AGENTS.md`、`spec-dev-loop`、`doc_curator.toml`、既有 confirmed decision record 與 `mvp-brief.md`。
- 未執行 build、typecheck、test、manual flow 或 live provider smoke。

### 狀態與留下的債

- MVP 執行入口：`mvp-brief.md` M1–M10。
- Fixture-first vertical slice 可先行；live eBay、live recognition 與 live frame capture 各自仍受 brief 中的 capability precondition 約束。
- Full Industrial 的完整 artifact dossier、threat suite、capture matrix、30-frame golden eval、p50/p95/max benchmark與多輪 architect/security/performance review皆為 **deferred**，不是已完成或取消。
- 目前沒有 MVP build/test evidence；既有 Full Spec 文件與 model manifest 不等於 MVP PASS。

### 下一步

1. 由 `task_executor` 依 `mvp-brief.md` 從 M1 開始。
2. 實際命令與結果產生後，由 `qa` 判定 PASS/FAIL。
3. `doc_curator` 只把可追溯結果寫入當時的 MVP evidence log（早期 `docs/evidence/fliper-mvp.md` 已於 2026-08-08 docs cleanup 刪除；歷史內容見 Git history）。

## 2026-06-29 — Lean MVP M1

### 做了什麼

- 完成並勾選 [MVP brief M1](../specs/manual-scan-valuation-poc/mvp-brief.md)：workspace、lockfiles與 authored API schemas。
- M2 尚未開始。

### 為什麼

- 先建立 Extension／Agent 的可建置骨架與 contract source，作為後續 FastAPI、LangGraph與 UI vertical slice 的共同邊界。

### 驗證方式與結果

- `pnpm build`：**PASS**。
- `pnpm typecheck`：**PASS**。
- `pnpm test`：**PASS**；包含 contract drift 1、Vitest 1、Python unittest 1。
- `uv build services/agent`：**PASS**；產生 wheel 與 sdist。
- 詳見當時的 MVP evidence log（早期 `evidence/fliper-mvp.md` 已於 2026-08-08 docs cleanup 刪除；歷史內容見 Git history）。

### 留下的債

- 尚未執行 lint。
- M2 尚未開始；FastAPI scan flow、fixture adapters、三節點 LangGraph、Agent integration、Chrome E2E、manual flow、live eBay與 cold latency均未驗證。
- M1 PASS 不代表 MVP、G2或 G3* 已通過。

### 下一步

1. 依 `mvp-brief.md` 開始 M2。
2. 保留 fixture/live mode區分，不得以 M1 package或 contract tests宣稱核心 flow完成。

## 2026-06-30 — Lean MVP M2

### 做了什麼

- 完成並勾選 [MVP brief M2](../specs/manual-scan-valuation-poc/mvp-brief.md)。
- 建立 FastAPI fixture health/scan paths。
- 建立 fixture recognition、comp與valuation adapters。
- 建立 `recognize_item → retrieve_comps → calculate_valuation` 三節點 LangGraph skeleton。
- 覆蓋 complete、degraded與 `mode=auto` backend paths。
- M3 尚未完成。

### 為什麼

- 先以 deterministic fixtures驗證 Agent API、ports、graph routing與結果 contract，讓前端 vertical slice不依賴尚未就緒的 live CV或 eBay credential。

### 驗證方式與結果

- Backend unittest：**5 PASS**，涵蓋 fixture health/scan、adapters、三節點 graph與 complete/degraded/auto paths。
- `pnpm build`：**PASS**。
- `pnpm typecheck`：**PASS**。
- `pnpm test`：**PASS**。
- 詳見當時的 MVP evidence log（早期 `evidence/fliper-mvp.md` 已於 2026-08-08 docs cleanup 刪除；歷史內容見 Git history）。

### 留下的債

- M3 尚未完成。
- Live CV、live eBay、Chrome E2E、manual flow與 representative cold run均為 **NOT RUN**。
- M2 fixture backend PASS 不代表完整 vertical slice、MVP、G2或 G3* 已通過。

### 下一步

1. 依 `mvp-brief.md` 完成 M3 Chrome Manual Scan vertical slice。
2. 保持 fixture/live mode標示，直到相應 live capability有獨立證據。

## 2026-06-30 — Lean MVP M3

### 做了什麼

- 完成並勾選 [MVP brief M3](../specs/manual-scan-valuation-poc/mvp-brief.md)。
- 建立 Chrome MV3 content script與service worker。
- 建立 trusted click觸發、唯一 playing/visible video選擇與 direct-canvas單幀擷取。
- 建立 fixture multipart transport及 basic loading/error/success panel。
- Build產物 `dist` 包含 manifest；content script與service worker為 self-contained bundle，無 shared import。

### 為什麼

- 接通 Manual Scan 的前端 vertical slice骨架，並先以 fixture transport驗證 Extension 邊界，不依賴尚未完成的 live CV/eBay。

### 驗證方式與結果

- Frontend tests：**8 PASS**。
- `pnpm build`：**PASS**。
- `pnpm typecheck`：**PASS**。
- `pnpm test`：**PASS**。
- Build artifact inspection：`dist` 含 manifest；content script/service worker self-contained且無 shared import。
- 詳見當時的 MVP evidence log（早期 `evidence/fliper-mvp.md` 已於 2026-08-08 docs cleanup 刪除；歷史內容見 Git history）。

### 留下的債

- Chrome E2E與真實 Whatnot/live page manual flow均為 **NOT RUN**。
- Live CV與live eBay尚未實作或驗證。
- M3 unit/build PASS 不代表瀏覽器整合、完整 MVP、G2或 G3* 已通過。

### 下一步

1. 依 `mvp-brief.md` 進入 M4。
2. 在 E2E／manual flow產生真實證據前，不把 fixture transport稱為完整瀏覽器流程。

## 2026-06-30 — Lean MVP M4

### 做了什麼

- 完成並勾選 [MVP brief M4](../specs/manual-scan-valuation-poc/mvp-brief.md)。
- 建立 provider-neutral `RecognitionPort`。
- 建立 checksum-pinned、project-authored CC0 synthetic demo adapter。
- 覆蓋 known confirmed／uncertain fixtures、unknown unsupported與 artifact tamper reject。
- API與health response要求 `recognition_mode=demo` 及 adapter ID，不把 demo recognition冒充 live model。
- Agent wheel包含 manifest與demo artifacts。

### 為什麼

- 在外部 model/catalog尚未核准時，以合法、可重複且明確標記的 synthetic demo path推進 vertical slice，同時保留未來替換 live adapter的 port。

### 驗證方式與結果

- Backend tests：**11 PASS**。
- Frontend tests：**8 PASS**。
- Contract drift：**PASS**。
- `pnpm build`：**PASS**。
- `pnpm typecheck`：**PASS**。
- `pnpm test`：**PASS**。
- Wheel inspection：manifest與demo artifacts存在。
- 詳見當時的 MVP evidence log（早期 `evidence/fliper-mvp.md` 已於 2026-08-08 docs cleanup 刪除；歷史內容見 Git history）。

### 留下的債

- Live CV/model仍為 **NOT RUN / deferred**。
- Chrome E2E、真實頁面 manual flow、live eBay與 cold run仍未驗證。
- M4 demo adapter PASS 不代表 live recognition capability或完整 MVP通過。

### 下一步

1. 依 `mvp-brief.md` 進入 M5。
2. 持續在 API、health與 UI區分 demo/live capability。

## 2026-06-30 — Lean MVP M5

### 做了什麼

- 完成並勾選 [MVP brief M5](../specs/manual-scan-valuation-poc/mvp-brief.md)。
- 建立 provider-neutral `CompProviderPort`。
- 建立 eBay production OAuth client-credentials client；credentials只從 server environment讀取。
- 建立 token cache與一次性的 401 refresh/replay。
- 建立官方 `search_by_image` image Base64 payload與marketplace header。
- 將 provider response正規化為 `active_asking`／`current_bid`，並保留 provider provenance。

### 為什麼

- 讓 graph只依賴 normalized comp evidence，同時以 mock完整驗證 OAuth與provider錯誤路徑；在沒有 credential時不阻塞 fixture-first開發，也不冒充 live eBay。

### 驗證方式與結果

- Backend tests：**18 PASS**；涵蓋 token/cache、401 refresh once、429、timeout、malformed、no-data與 missing credentials。
- Frontend tests：**8 PASS**。
- Contract drift：**PASS**。
- `pnpm build`：**PASS**。
- `pnpm typecheck`：**PASS**。
- `pnpm test`：**PASS**。
- 詳見當時的 MVP evidence log（早期 `evidence/fliper-mvp.md` 已於 2026-08-08 docs cleanup 刪除；歷史內容見 Git history）。

### 留下的債

- 未提供 eBay credential，因此 live eBay smoke為 **NOT RUN**，不得宣稱 live provider capability。
- Live CV/model、Chrome E2E、真實頁面 manual flow與 cold run仍未驗證。
- M5 mock PASS 不代表 production access、quota、marketplace資料品質或 live latency已通過。

### 下一步

1. 依 `mvp-brief.md` 進入 M6。
2. 取得 credential後，另行執行並記錄 live eBay smoke；在此之前保持 fixture/demo標示。

## 2026-06-30 — Lean MVP M5A：Apify experimental sold provider

### 做了什麼

- 因eBay Developer application遭拒，依使用者確認新增Apify Community Actor sold-listings adapter。
- 擴充authored/generated contract，加入`sold_transaction`、`sold_item_price`、optional`sold_at`及`COMP_AUTH_FAILED`。
- 新增`ApifySoldListingsAdapter`：只上傳bounded candidate keyword，不上傳frame；token只從`APIFY_API_TOKEN`讀取並放Bearer header。
- 排除Best Offer、non-USD與invalid items；限制30筆、8秒client budget及1MB response。
- 回寫requirements/design/tasks與MVP brief，保留eBay adapter但標記access blocked。

### 驗證方式與結果

- Backend tests：**27 PASS**，包含LangGraph傳遞provider-neutral `CompQuery`與Apify費用硬上限。
- Frontend tests：**8 PASS**。
- Contract drift：**PASS**。
- Contracts與Extension typecheck：**PASS**。
- Extension production build：**PASS**。
- Live Apify Actor：首個8秒attempt於8,129ms回`COMP_TIMEOUT`；60秒diagnostic budget重跑於5,292ms PASS，取得9筆normalized sold evidence。
- Live價格範圍US$1.99–49.00；connectivity PASS，但data-quality NOT READY。

### 留下的債

- Community Actor不代表eBay官方授權；cold latency已有失敗證據，持續availability、準確度與合規狀態尚未驗證。
- Best Offer資料因actual accepted price未揭露而排除。
- M6尚需將valuation primary basis由active listing改為至少3筆通過identity、loose/lot及outlier controls的sold evidence。

### 下一步

1. 進入M6，實作identity threshold、loose/lot排除、IQR與不足3筆時的degraded path。
2. 將8秒cold timeout視為真實瓶頸，不以第二次較快結果覆蓋。

## 2026-06-30 — Lean MVP M6：Sold-basis valuation

### 做了什麼

- 將`ValuationResult`改為provider-neutral `evidence_kind`、`primary_basis`與`primary_interval`。
- 新增版本化`SoldTransactionValuationPolicy v1`。
- Eligibility要求USD sold transaction、sale time與identity match≥0.75，並排除loose/lot/bundle等title。
- 4筆以上使用Tukey 1.5×IQR，filter後少於3筆回`INSUFFICIENT_SOLD_REFERENCES`。
- 沿用已確認fee/shipping/tax/target-profit公式；sold median不套active proxy haircut。
- LangGraph現在處理provider failure與insufficient evidence degraded routing，不留下數字估值。

### 驗證方式與結果

- Backend tests：**35 PASS**。
- Frontend tests：**8 PASS**。
- Contract drift與兩端typecheck：**PASS**。
- Extension production build：**PASS**。
- Policy tests涵蓋determinism、linear quantiles、IQR outlier、quality filters、profit、max bid、optional bid與0.90 confidence cap。

### 留下的債

- 尚未建立人工標註的live comp relevance set，identity/title filters的precision/recall仍未知。
- Apify cold attempt曾超過8秒；完整`<10s` E2E尚未通過。
- M7 UI仍只顯示candidate，尚未呈現sold interval、profit、max bid、provider與assumptions。

### 下一步

1. 進入M7，完成sold decision panel及所有complete/degraded文案。
2. UI固定顯示experimental third-party provenance，不把Community Actor稱為eBay官方API。

## 2026-06-30 — Lean MVP M7：Sold decision panel

### 做了什麼

- 新增選填 contemplated bid USD輸入、格式驗證與ScanRequest傳遞。
- Decision panel顯示Top-3、sold range/median/sample count、net profit、max bid、overall confidence、policy與effective assumptions。
- Apify evidence固定標示`Experimental third-party sold evidence`與`not official eBay API`；fixture結果分開標示。
- Degraded/uncertain結果固定顯示所有金額unavailable，Scan開始與error時清除舊結果。
- 使用generation gate禁止late response覆蓋較新的request state。
- Provider文字只透過`textContent`呈現，不render第三方HTML或raw title。

### 驗證方式與結果

- Frontend tests：**12 PASS**。
- Backend tests：**36 PASS**，包含bid→estimated profit API整合。
- Contract drift、兩端typecheck與Extension production build：**PASS**。
- Bundle：content script 6.32kB，service worker 0.93kB。

### 留下的債

- 尚未以unpacked Chrome執行M9 E2E與真實Whatnot頁面manual flow。
- 面板仍是fixture execution mode；live CV與完整Apify-in-graph runtime尚未宣稱完成。
- Accessibility與Chrome-owned integrity完整矩陣仍依MVP brief deferred。

### 下一步

1. 進入M8，補localhost/session、body limits、secret/permission/network與no-transaction gates。
2. M8通過後再進M9 unpacked Chrome E2E。

## 2026-06-30 — Lean MVP M8：Security and reliability gates

### 做了什麼

- FastAPI scan endpoint在pairing未設定時回503 fail closed。
- Body parse前驗證固定Host、精確Chrome Extension Origin、constant-time session token與總request大小。
- 保留metadata 4KiB、frame 5MiB及JPEG/WebP獨立限制。
- Extension service worker從`chrome.storage.session`取得per-launch pairing token並送`X-FlipRadar-Session`；provider token從不進Chrome。
- Manifest權限固定為`storage`，host permissions只有Whatnot與`127.0.0.1:8765`。
- 新增repo secret shape、network URL allowlist、provider token URL、no transaction與no repo crawler gates。
- 新增[local pairing runbook](runbooks/local-agent-pairing.md)。

### 驗證方式與結果

- Backend/security tests：**45 PASS**。
- Frontend tests：**13 PASS**。
- Contract drift、兩端typecheck與Extension production build：**PASS**。
- Secret gate未讀取ignored `.env`內容，也未輸出任何實際token。

### 留下的債

- 完整DNS rebinding、CSRF、slowloris與parser fuzz矩陣仍依Lean brief deferred。
- Pairing目前需由service-worker DevTools人工寫入`chrome.storage.session`；production onboarding UX尚未建立。
- Security controls PASS不等於獨立security agent或外部滲透測試簽核。

### 下一步

1. 進入M9，依runbook設定配對後執行unpacked Chrome fixture E2E。
2. 記錄代表性cold latency，保留Apify首個8秒timeout證據。

## 2026-06-30 — Lean MVP M9 partial：Browser fixture E2E

### 做了什麼

- 補上並鎖定Uvicorn 0.49.0，Agent現在可由固定loopback ASGI server啟動。
- 修正Extension build驗證位置：unpacked artifact必須從`apps/extension/`執行Vite build，避免誤用root `dist/`舊產物。
- 建立本機fixture livestream頁與runtime-message proxy。
- Fixture頁實際產生並播放WebM，content script擷取JPEG；proxy確認capture message後才換成checksum-pinned demo bytes呼叫Agent。
- E2E-only標記允許open Shadow DOM、測試手勢與UI內部elapsed；一般Whatnot頁仍維持closed Shadow DOM與native trusted-click要求。

### 瀏覽器結果

- Browser fixture vertical slice：**PASS**。
- 輸入bid：US$5.00。
- 顯示sold range：US$35.00–45.00；median US$40.00／3 comps。
- 顯示net profit：US$16.30；max bid：US$10.83；confidence：82%。
- Agent restart後UI內部click→final：**34.6ms**（fixture-only）。
- Browser console error/warning：0。

### 回歸結果

- Backend/security tests：**45 PASS**。
- Frontend tests：**13 PASS**。
- Contract drift、typecheck、Extension build與Agent wheel/sdist：**PASS**。

### 未完成／不得放行

- 執行環境只有Codex內建瀏覽器，沒有Chrome connector；無法安裝或控制unpacked extension。
- 因此M9保持未勾選，unpacked Chrome E2E與真實Whatnot manual flow為**NOT RUN**。
- 34.6ms不得外推至live CV或Apify；Apify首個8秒timeout仍是有效cold failure evidence。

### 下一步

1. 在具Chrome connector的環境載入`apps/extension/dist/`並依pairing runbook重跑同一fixture。
2. Chrome-specific PASS前不得產生PASS verdict；可先產生M10 FAIL review以保存阻擋與回退路徑。

## 2026-07-01 — Lean MVP M10：QA review（FAIL）

### 做了什麼

- 對照R1–R38與RA1–RA8建立[Lean MVP QA review](../specs/manual-scan-valuation-poc/review.md)。
- 明確區分fixture browser PASS、unpacked Chrome NOT RUN、live Apify connectivity PASS及cold/data-quality FAIL。
- 記錄「M10文件完成不豁免M9」決策，保留全有或全無G3閘門。

### 驗證方式與結果

- Contract drift：**1 PASS**。
- Frontend：**13 PASS**；backend/security：**45 PASS**。
- Contracts與Extension typecheck、Python offline lock check：**PASS**。
- 從`apps/extension/`執行Vite production build：**PASS**。
- Agent wheel檢查：模組、demo artifacts與`uvicorn==0.49.0` metadata皆存在。

### Verdict與回退

- M1–M8 PASS；M9 incomplete；M10文件產出PASS。
- **G3 / MVP acceptance：FAIL**。
- 回Phase 3／M9補unpacked Chrome trusted-click E2E；live latency與comp relevance回Phase 2／M5A–M6；真實recognition rights/golden evidence回Phase 1後再建置。

## 2026-07-01 — Post-review remediation：Sold-comp relevance harness

### 做了什麼

- 將Apify production token-overlap identity與valuation title exclusion抽成可共用判定，既有行為不變。
- 新增strict JSONL schema與離線runner，輸出confusion matrix、precision、recall、F1及錯誤case IDs。
- 新增4筆明確標示的synthetic fixture，刻意放入一筆高token-overlap hard negative，避免「測試只會通過」的假安全感。
- 新增[AI eval evidence](evidence/ai-evals/sold-comp-relevance.md)與Task 40追蹤。

### 驗證方式與結果

- Targeted backend/eval tests：**17 PASS**。
- Full backend/security/eval tests：**48 PASS**；frontend：**13 PASS**。
- Contract drift、兩端typecheck、Python compileall與eval schema JSON parse：**PASS**。
- 本輪shell沒有`uv` executable，故offline lock check未重跑；依賴未變，沿用M10已記錄的上一輪PASS，不宣稱本輪執行。
- Synthetic report：precision 0.5、recall 1.0、1個預期false positive；只證明runner能揭露heuristic弱點。

### 未完成

- 至少100筆／10品項的人工標註live set尚未建立，Task 40維持未勾選。
- Precision／recall acceptance threshold尚未經產品確認，不得以synthetic數字調production threshold或宣稱資料品質PASS。
- M9 unpacked Chrome gate仍未完成；G3 verdict不變。

## 2026-07-01 — M9 progress：Unpacked Chrome live-frame degraded path

### 實際結果

- 使用者載入`apps/extension/dist/`並完成per-launch session pairing；Agent health為`ready`，capability明示`fixture/demo`。
- 在真實Whatnot播放中直播頁以native click觸發Scan。
- Chrome成功擷取frame、經service worker送至Agent；Agent回HTTP 200。
- UI顯示`UNSUPPORTED_OR_UNRECOGNIZED_ITEM`及所有金額unavailable，沒有把live frame冒充synthetic demo item。

### 判定與後續

- Chrome trusted-click、capture、direct loopback pairing與degraded UI：**PASS**。
- 完整candidate→sold comps→valuation仍未通過，Task 38保持未勾選。
- 新增production隔離的`dist-e2e` build設計；下一次人工Chrome run將以local fixture proxy驗證完整估值面板。
- Build isolation驗證PASS：production bundle沒有8877 fixture permission/proxy；`dist-e2e`才包含local-only manifest。
- 回歸為frontend **14 PASS**、backend/security/eval **48 PASS**。

## 2026-07-01 — M9 progress：Unpacked Chrome fixture complete（warm）

- `dist-e2e`以native click擷取播放中的local fixture video，經extension service worker與fixture proxy進入Agent。
- UI state=`complete`；bid US$5.00、sold range US$35–45、median US$40／3 comps、net profit US$16.30、max bid US$10.83、confidence 82%。
- Chrome UI click→final elapsed為**529.4ms**，但Agent已處理過先前請求，故只記為warm evidence。
- Task 38仍差一次Agent重啟後第一掃的cold elapsed；不得把529.4ms改稱cold。

## 2026-07-01 — M9 complete：Unpacked Chrome cold fixture E2E

- 停止並重啟Agent與fixture server，輪替per-launch session後執行第一個Scan。
- Chrome UI state=`complete`；cold click→final為**241.0ms**。
- 完整結果：bid US$5.00、sold range US$35–45、median US$40／3 comps、net profit US$16.30、max bid US$10.83、confidence 82%。
- M9／Task 38在fixture scope正式PASS；真實Whatnot live frame仍只通過誠實degraded path。
- G3仍FAIL：live CV、Apify cold/data quality與人工golden relevance eval尚未通過。

## 2026-07-01 — Task 40 partial：Live relevance labeling queue

### 做了什麼

- 以Mattel官方商品頁建立10個精確carded/premium候選manifest，保留product code與source URL。
- 新增bounded Apify採樣器；10次query的程式費用硬上限合計US$1.30。
- 只保存stable case ID、candidate、Mattel code與listing title；不保存價格、provider ID、token、frame或完整response。
- 產生具`true/false`下拉、完成度公式與來源頁的Excel人工標註工作簿。

### 結果

- 8/10 queries成功，取得137筆去重title；HRV90與HKC76為`COMP_TIMEOUT`，未追加付費重試。
- Queue結構、case ID去重與敏感欄位scan PASS。
- Backend/security/eval **51 PASS**；frontend **14 PASS**；typecheck PASS。
- Workbook公式error scan與三頁視覺QA PASS。

### 未完成

- 人工標註為0/137，precision／recall尚不可計算。
- 目前只有8/10品項；兩個timeout品項仍需在追加預算後補採樣。
- Task 40與G3保持未通過。

## 2026-07-01 — Task 40：First human-labeled eval（FAIL）

### 匯入驗證

- Artifact-tool重新讀取Excel；137/137 labels存在，Excel布林`1/0`正規化為true/false。
- 96 relevant、41 irrelevant；8個品項；case ID唯一且candidate/code/title皆與原始TSV逐列一致。
- 產生strict`live-labeled.jsonl`與可重跑`live-result.json`。

### Production metrics

- TP 57、FP 19、FN 39、TN 22。
- Precision **0.7500**、recall **0.5938**、F1 **0.6628**。
- Verdict：**FAIL**；現行token overlap＋title exclusion不可直接支援production max-bid。

### Label quality與coverage

- Spot-check發現#44候選將#63、lot/2-pack與mainline標為relevant，與exact-product rubric有衝突；需第二次人工audit。
- HRV90與HKC76仍缺samples，只有8/10品項。
- 不調低0.75 threshold、不以有疑義labels訓練matcher；Task 40與G3維持FAIL。

## 2026-07-01 — Task 40：Blind disagreement review prepared

- 將首輪19 FP＋39 FN完整轉為58筆二審queue。
- 二審工作簿不顯示model prediction、identity score或error class，避免reviewer被模型答案引導。
- Rubric明確要求same casting/model、series/tier、driver/team/number或named variant，並排除lot、2-pack、bundle、loose、accessory與mainline/premium mismatch。
- Summary與Review Queue公式、下拉、壓縮檔及視覺QA PASS；0/58待人工複審。
- Backend/security/eval tests：**52 PASS**。

## 2026-07-01 — Task 40：Second review imported；policy adjudication pending

### 二審匯入與結果

- Artifact-tool重新讀取58筆blind disagreement review；58/58完整，受保護欄位與來源逐列一致，case ID無重複。
- 18筆labels變更、40筆維持；合併後dataset共137筆、8個品項。
- Production metrics更新為TP 57、FP 19、FN 21、TN 40；precision **0.7500**、recall **0.7308**、F1 **0.7403**。
- Backend/security/eval完整回歸：**52 PASS**；敏感字串scan未發現token、價格、provider reference或frame內容。

### 尚未凍結ground truth

- 8筆reviewed relevant labels仍直接命中single-carded-unit排除語意：2個lot、2個multipack、1個loose、3個protector。
- 已產生只含這8筆的policy conflict adjudication工作簿；不顯示model prediction或identity score。
- HRV90與HKC76仍缺samples，因此目前只有8/10品項。
- Task 40與G3維持**FAIL / 未完成**；不得以recall改善取代precision、政策一致性與coverage gate。

## 2026-07-01 — Task 40：Policy adjudication imported（仍 FAIL）

### 匯入與驗證

- Artifact-tool讀取8筆policy conflict裁決；Excel的`1/0`正規化為boolean，8/8完整。
- 受保護欄位與reviewed dataset逐列一致，case ID無重複；3筆改false、5筆維持true。
- 5筆true政策例外未填Notes；保留人工裁決，但明確記錄為缺少rationale。
- 產生strict`live-labeled-final.jsonl`與可重跑`live-final-result.json`。

### Final provisional metrics

- TP 56、FP 20、FN 19、TN 42。
- Precision **0.7368**、recall **0.7467**、F1 **0.7417**。
- Backend/security/eval **52 PASS**；XLSX壓縮完整性、137行JSONL與敏感字串scan PASS。

### Gate

- HRV90與HKC76仍缺samples，只有8/10品項。
- 5筆true policy exceptions缺少理由；ground truth尚不可視為完全凍結。
- Task 40與G3維持**FAIL / 未完成**。

## 2026-07-01 — Task 40：Policy rationale completed；taxonomy finding

- 重新匯入裁決工作簿；5/5個true policy exceptions皆已補Notes，8/8裁決具理由。
- 受保護欄位一致、case ID無重複、Summary為8/8與100%；公式error scan及視覺QA PASS。
- Metrics不變：precision **0.7368**、recall **0.7467**、F1 **0.7417**；backend/security/eval **52 PASS**。
- Notes揭露核心taxonomy問題：`candidate_match`（搜尋結果是否包含候選商品）與`valuation_eligible`（成交價是否可直接比較）被單一`expected_relevant`混用。
- 下一輪應拆成兩軸label與兩段filter；在此之前，lot／multipack／loose即使包含candidate，也不得自動成為max-bid估值證據。
- HRV90與HKC76仍缺samples；Task 40與G3維持**FAIL / 未完成**。

## 2026-07-01 — Task 41 partial：Two-axis eval harness與label queue

### Spec與實作

- 新增RA9／RA10，明確拆分`candidate_match`與`valuation_eligible`。
- 新增strict v2 JSON schema與獨立runner；保留v1資料／runner作歷史證據。
- Runner直接使用production identity threshold與sold-title exclusion函式，分別輸出兩軸confusion matrix、precision、recall、F1與錯誤case IDs。
- Strict loader拒絕unknown fields、non-boolean、duplicate ID與`valuation=true/candidate=false`。

### 驗證

- 4筆synthetic fixture：candidate precision 0.6667／recall 1.0／F1 0.8；valuation precision 0.5／recall 1.0／F1 0.6667。
- 3個v2專屬tests PASS；完整backend/security/eval **55 PASS**。
- 產生137筆blind雙軸工作簿；不顯示prediction、score或v1 label。
- Summary初始0/137、invalid implication 0；公式error scan、兩頁視覺QA與XLSX壓縮完整性PASS。

### Gate

- 人工雙軸標註目前0/137；Task 41未完成。
- HRV90與HKC76仍缺samples；未執行需額外付費的Apify重試。
- Task 40、Task 41與G3維持**FAIL / 未完成**。

## 2026-07-01 — Task 41 complete：Confirmed-rule two-axis labels

- 使用者確認Candidate Match複用final human labels；75 true／62 false。
- Valuation Eligible要求candidate=true，並排除listing title的lot、2-pack/2-pk、pick your、choose your；candidate name明示相同型態時例外。
- 17筆title命中排除詞；16筆candidate本已false，實際額外排除1筆2-PK。Valuation labels為74 true／63 false，invalid implication 0。
- Live v2 candidate metrics：TP 60／FP 24／FN 15／TN 38；precision 0.7143、recall 0.8、F1 0.7547。
- Live v2 valuation metrics：TP 56／FP 20／FN 18／TN 43；precision 0.7368、recall 0.7568、F1 0.7467。
- 完整backend/security/eval **55 PASS**；137行strict JSONL、workbook公式／視覺／壓縮完整性及敏感資料scan PASS。
- Task 41技術交付勾選完成；Task 40與G3仍因live quality不足及HRV90／HKC76 coverage gap維持**FAIL**。

## 2026-07-01 — Task 42 complete：sold-title-v2

- Error analysis確認production v1 title policy與使用者confirmed valuation labels不一致；先修正policy，不調低0.75 identity threshold。
- 新增版本化sold-title-v2：lot、2-pack/2-pk、2-car pack、pick/choose your，並支援candidate同型態例外。
- sold-title-v1保留供v1歷史eval；production valuation與v2 evaluator共用v2。
- 137筆valuation metrics由P/R/F1 0.7368/0.7568/0.7467改善為**0.7895/0.8108/0.8000**；TP60／FP16／FN14／TN47。
- Candidate metrics維持P/R/F1 0.7143/0.8/0.7547；Prince Skyline／Meyers Manx缺variant anchor，Impala／Sauber缺alias profile，未以8品項資料硬調threshold。
- 完整backend/security/eval **56 PASS**；Task 42完成。
- Task 40與G3仍因identity quality及HRV90／HKC76 coverage gap維持**FAIL**。

## 2026-07-01 — Task 43 complete：Structured identity profiles

- Candidate contract新增optional identity anchors/aliases；schema與runtime皆bounded為12項×64字元。
- Profile matcher要求全部anchors或任一完整alias；profile存在但miss時回0.0，不退回generic overlap；無profile維持原0.75 fallback。
- Apify normalization與v2 evaluator共用matcher；新增strict 8品項development profile manifest。
- Dev結果：candidate P/R/F1 **0.7849/0.9733/0.8690**；valuation **0.8276/0.9730/0.8944**。
- Contract drift **1 PASS**、frontend **14 PASS**、backend/security/eval **59 PASS**、contracts與extension typecheck PASS。
- pnpm wrapper因non-TTY modules purge／registry metadata check失敗，改以既有本機依賴直接執行等價測試與typecheck；未下載或修改依賴。
- Profile由同一137筆／8品項資料設計，僅為development evidence；不是holdout或G3 PASS。
- HRV90／HKC76仍缺samples，Task 40與G3維持**FAIL**。

## 2026-07-01 — Task 44 partial：Bounded holdout retry

- 使用者授權HRV90、HKC76各一次Apify retry，總費用硬上限US$0.26。
- Sampler摘要依實際candidate數計算charge cap；新增測試後backend/security/eval共60 tests。
- HRV90成功取得27筆去重titles；HKC76再次`COMP_TIMEOUT`，未追加未授權重試。
- 產物不含價格、token、provider payload或frame；敏感字串scan PASS。
- 產生27筆HRV90 blind雙軸工作簿；prediction、score、dev profile與舊labels皆隱藏。公式、兩頁視覺QA及XLSX完整性PASS。
- Coverage提升至9/10；holdout labels目前0/27，Task 44與G3維持**FAIL / 未完成**。

## 2026-07-01 — Task 44 partial：HRV90 labels與fallback holdout

- Artifact-tool重新讀取HRV90工作簿；27/27兩軸labels完整，6 true／21 false，invalid implication 0。
- Candidate、Mattel code、listing title與case ID逐列符合採樣TSV；無重複ID。
- Frozen fallback＋sold-title-v2兩軸皆TP5／FP0／FN1／TN21；precision **1.0**、recall **0.8333**、F1 **0.9091**。
- 唯一FN未明示Hummer H1；未因單一case調低threshold或修改matcher。
- HRV90沒有pre-registered structured profile，故只宣稱fallback holdout PASS；profile泛化NOT RUN。
- HKC76仍缺資料，coverage 9/10；Task 44與G3維持**FAIL / 未完成**。

## 2026-07-01 — Task 45 partial：JHW21 replacement holdout pre-registration

- 因HKC76連續兩次`COMP_TIMEOUT`，選定Mattel官方Hot Wheels Boulevard Koenigsegg CC850（JHW21）補足第10品項。
- 在任何Apify查詢或label data出現前，凍結candidate manifest與identity profile；profile anchors固定為`koenigsegg`、`cc850`，不設alias。
- Freeze registration保存UTC時間與兩份SHA-256；兩份manifest均通過strict loader。
- Registration保留freeze當下尚未查詢、未看labels、授權US$0.00的pre-query assertions。
- 使用者另行授權單次最高US$0.13後，Apify查詢成功取得18筆去重titles、0 errors；無價格、token或provider payload落地。
- Blind雙軸工作簿已產生並隱藏prediction、score與profile；人工labels目前0/18。Task 45停在標注閘門，G3仍為**FAIL**。

## 2026-07-01 — Task 40／45 complete：JHW21 pre-registered profile holdout

- Artifact-tool匯入18/18 labels並驗證protected fields；Candidate為17 true／1 false，Valuation為14 true／4 false，invalid implication 0。
- 發現`Sealed Lot of 2`被誤標valuation true；依使用者先前confirmed lot exclusion校正為false，Candidate維持true，並在工作簿留下Note。
- Query前凍結的`koenigsegg`＋`cc850` profile涵蓋18/18 cases。Candidate TP17／FP0／FN0／TN1，P/R/F1全1.0；Valuation TP14／FP1／FN0／TN3，P/R/F1 0.9333/1.0/0.9655。
- 唯一valuation FP為五車`Set`；不以本holdout立即修改sold-title policy，避免污染測試。
- 137 development＋27 HRV90 fallback holdout＋18 JHW21 profile holdout合計182筆／10品項，Task 40 coverage與Task 45完成；HRV90 Task 44以誠實NOT RUN裁定並由Task 45替代profile驗證目的。
- 專案虛擬環境完整backend/security/eval **60 PASS**；系統Python曾因缺少`langgraph`出現環境型ImportError，不計為產品回歸失敗。
- G3仍因live recognition demo-only、Apify cold timeout及真實frame golden eval維持**FAIL**；下一步停止重複人工comp標注，回到live recognition／latency blockers。

## 2026-07-01 — Task 46 partial：Live recognition readiness

- 盤點確認`RecognitionPort`與demo routing已存在，但本機沒有已安裝的vision inference runtime/model。
- OpenCLIP candidate仍未核准，rights-cleared reference catalog與recognition golden set皆不存在；未下載任何模型或圖片。
- 外部Vision API可繞過reference-image catalog並較快驗證frame→商品名稱，但會新增frame disclosure、provider retention、credential、成本與timeout邊界；屬需使用者明確核准的架構/安全選擇。
- Task 46停在「外部Vision API」或「本機模型＋rights-cleared catalog」決策閘門；選定前不實作live adapter，G3維持**FAIL**。

## 2026-07-01 — Task 46／47 complete：PicImageSearch adapter

- 使用者選擇`kitUIN/PicImageSearch`，並明確不要建立reference catalog；Task 46 provider decision gate關閉。
- Exact-pin `PicImageSearch==3.12.11`及uv hashes；adapter只傳Manual Scan的bounded in-memory bytes至固定Google Lens endpoint，不接受image URL、不持久化frame、不輸出provider URL／thumbnail／HTML。
- 新增`title-consensus-v1`：最多10筆、title控制字元／空白／160字元正規化、deterministic token clustering；confidence只代表cluster support，非Google confidence，低於0.80 abstain。
- `FLIPRADAR_RECOGNITION_PROVIDER=picimagesearch`啟用live adapter並接既有Apify sold comp；預設仍為demo。Timeout／malformed結果安全降級且不進comp。
- 修正Extension原先寫死fixture的mode mismatch：production build固定`live`，隔離E2E build固定`fixture`；service worker雙向驗mode，避免live Agent收到fixture request或接受錯誤mode response。
- Agent **68 PASS**、contract drift/typecheck PASS、Extension **14 PASS**＋typecheck/build PASS、Agent wheel build PASS。
- 本輪所有provider response皆為fake；未送出真實frame。Task 48與G3仍因live smoke、golden recognition及既有Apify cold timeout維持**NOT RUN／FAIL**。

## 2026-07-01 — Task 48 partial：Live runtime readiness

- `.env`新增`FLIPRADAR_RECOGNITION_PROVIDER=picimagesearch`；既有Apify token、session token與Extension origin均保持server-side設定。
- 以project `PYTHONPATH`及venv Python啟動Agent於`127.0.0.1:8765`；health HTTP 200，回報`capabilities=["live"]`、`recognition_mode="live"`與預期adapter ID。
- Production `dist/`已驗證為live mode；repo與`/tmp`未找到真實JPEG／WebP frame，因此未送圖至Google Lens、未呼叫Apify、未產生費用。
- Task 48停在真實直播frame的Manual Scan；runtime readiness PASS不等於provider smoke、golden eval或G3 PASS。

## 2026-07-01 — Task 48 partial：First PicImageSearch live frame

- Extension pairing完成（session token length 64）；三次Manual Scan均到達Agent並回HTTP 200。
- 使用者回報`UNSUPPORTED_OR_UNRECOGNIZED_ITEM`、0 candidates；代表capture／pairing／live transport與provider request完成，但PicImageSearch `raw`未提供可用title。Graph安全停止，未呼叫Apify、未顯示估值。
- 發現degraded panel在live且0 evidence時誤標fixture provenance；修正為live recognition／sold evidence unavailable。
- Adapter新增PicImageSearch `related_searches` bounded fallback，仍共用最多10筆、160字元清洗、deterministic consensus與0.80 abstention。
- Agent **69 PASS**、Extension **15 PASS**＋typecheck/build PASS；Agent已重啟套用修正。等待live重測，G3維持FAIL。

## 2026-07-01 — Task 48 provider verdict：PicImageSearch FAIL

- 使用者以真實直播frame重測`related_searches` fallback，仍為0 candidates與`UNSUPPORTED_OR_UNRECOGNIZED_ITEM`；UI舊fixture provenance來自尚未reload的舊Extension bundle，不影響backend verdict。
- PicImageSearch upstream pinned/open issue #341（2026-03-03）描述Google Lens demo圖片／結果為空，且目前無關聯development branch／PR。
- 停止對同一frame重複送圖；不降低confidence、不把空結果送Apify、不以fixture資料偽裝live成功。
- Task 48與G3維持FAIL，回Phase 1重新選擇vision provider。下一候選應優先是具結構化response與明確SLA的Vision API，或可直接輸出商品名稱的multimodal model，而非另一個未維護的Lens HTML selector wrapper。

## 2026-07-02 — Task 49 complete：Google Image fallback FAIL

- 依使用者指出的多engine能力，新增獨立`PicImageSearch.Google` adapter；只允許單次bytes upload，停用thumbnail補抓與pagination，沿用bounded title consensus。
- `.env`切換`picimagesearch-google`；health確認`picimagesearch-google-image-3.12.11-title-consensus-v1`，Agent 70 tests PASS。
- 真實直播frame到達新Agent並回HTTP 200，但仍為0 candidates／`UNSUPPORTED_OR_UNRECOGNIZED_ITEM`；未進Apify。
- Task 49實驗本身完成但provider verdict FAIL。Bing／Yandex／Baidu等其他engine會新增第三方frame disclosure，不在未核准情況自動fan-out。

## 2026-07-02 — Task 50 partial：Bing bounded adapter

- 使用者明確授權繼續Bing；新增`picimagesearch-bing`選擇與獨立adapter，不自動串接其他engine。
- PicImageSearch Bing upload＋insights共用client並受3秒整體deadline；destination固定HTTPS `www.bing.com`。
- 只正規化best guess、entity name、related query及result titles，最多10筆；BCID、URL、thumbnail、description與raw JSON不離開boundary。
- Agent 72 tests PASS；runtime health確認Bing adapter。等待真實Manual Scan裁定Task 50。

## 2026-07-02 — Task 51 complete：Custom Search API verdict

- 使用者要求依參考文章確認Google Custom Search API能否替代目前失效的reverse-image recognition層。
- 依Google官方文件，Custom Search JSON API／Programmable Search Engine的`cse.list`是文字query搜尋API：HTTP GET、request body必須為空，`searchType=image`只代表用文字query取得圖片搜尋結果，不支援上傳captured frame bytes做反向圖片搜尋。
- 官方亦標示Custom Search JSON API已對新客戶關閉，既有客戶需於2027-01-01前轉移；因此不適合作為PoC新的recognition provider。
- 已回寫RA21與Task 51；下一個官方API候選收斂為Google Cloud Vision Web Detection＋Text Detection，不採用需要catalog的Product Search。Task 52等待使用者核准Google Cloud frame disclosure與完成Google Cloud credentials設定。

## 2026-07-02 — Task 53 complete：SerpApi／Scrapeless Lens provider review

- 使用者要求額外確認SerpApi Google Lens API與Scrapeless Google Lens方案。
- SerpApi官方文件確認`engine=google_lens`，可回傳Google Lens visual matches、products、exact matches等結果；這比Custom Search更接近frame→candidate需求。但必填輸入是image `url`，不是直接bytes upload。
- 因目前Extension／Agent設計是Manual Scan bounded bytes-only，若導入SerpApi需先新增server-side短TTL frame staging URL；該URL不可寫repo／log／ScanResult，scan後需刪除或自動過期。
- Scrapeless公開產品頁宣稱Deep SerpApi支援Google Lens API、structured JSON、內建proxy/CAPTCHA與1–2秒平均回應；但本輪可檢索API reference未直接暴露Google Lens request/response schema，採用前需用官方playground/API docs確認參數與欄位。
- 已回寫RA23／RA24、Task 53／54。決策排序：若可接受staging URL且想最快驗證Lens品質，SerpApi優先；若不想新增staging與SERP scraping供應商風險，仍建議Google Cloud Vision Web/Text Detection。

## 2026-07-02 — Task 55 complete：Ephemeral staging與search-by-image repo review

- 使用者要求先把圖片暫存URL方案記錄為備選，並研究`dessant/search-by-image`是否有參考價值。
- Staging URL正式定義為single-scan ephemeral cache shim，不是本機圖片保存：預設TTL≤60秒，success／timeout／error皆在`finally`嘗試cleanup；staged bytes與URL不得進repo、瀏覽器storage、一般log、ScanResult或UI。
- 延遲需拆成`staging_ms`、`provider_ms`與`total_ms`；預估staging publish與provider fetch會增加約1–4秒，因此Task 54需量測是否仍守住PoC `<10秒`目標。
- `dessant/search-by-image`是GPL-3.0-only、多瀏覽器reverse-image-search extension，README與wiki顯示支援30+ engines及Select URL／Select image／Capture／Browse／URL等模式。Google Lens engine實作走瀏覽器DOM與file input upload，不是穩定server JSON API。
- 裁定：該repo有UX／engine registry／upload flow參考價值，但不直接導入、不複製source、不當作`RecognitionPort` backend。已回寫RA25／RA26與Task 55。

## 2026-07-02 — Task 54 partial：SerpApi Google Lens adapter built

- 使用者選擇先執行SerpApi方案；初始實作SerpApi Lens adapter並新增`FLIPRADAR_RECOGNITION_PROVIDER=serpapi-google-lens`；後續已對齊Products API adapter ID。
- 新增`InMemoryFrameStaging`與`/api/v1/staged-frames/{token}`：staged frame只留在Agent記憶體、token不可猜、single-use、`Cache-Control: no-store`；SerpApi call的success／timeout／error皆走`finally cleanup`。
- SerpApi request使用`POST https://serpapi.com/search`，將`api_key`放form body而非URL；後續依使用者指定Products API改為`engine=google_lens`、`type=products`、`safe=active`、`auto_crop=true`、`no_cache=true`、`output=json`。
- Normalizer優先讀Products API的`visual_matches`中的`title`／`name`，最多10筆，丟棄provider link、thumbnail、image、search metadata與raw JSON，再進既有`title-consensus-v1`與0.80 abstention。
- `.env.example`與runbook已新增SerpApi設定。Agent unittest discover **78 PASS**。
- Live smoke尚未執行：SerpApi無法抓`127.0.0.1`，需設定`FLIPRADAR_FRAME_STAGING_PUBLIC_BASE_URL=https://<public-tunnel>`。

## 2026-07-02 — Task 54 update：SerpApi Products API alignment

- 使用者指出應參考`https://serpapi.com/google-lens-products-api`；官方文件確認仍使用`https://serpapi.com/search?engine=google_lens`，但Search Type需設為`type=products`，Products API結果主要在`visual_matches`並包含title、source、price、rating、in_stock等欄位。
- Adapter改為`serpapi-google-lens-products-title-consensus-v1`，request使用`type=products`；normalizer優先讀`visual_matches[].title/name`，`products`與`exact_matches`僅作備援。`price`欄位不進valuation，不取代eBay sold comp。
- `.env`已偵測到`SERPAPI_API_KEY`；Agent SerpApi/app/security tests **41 PASS**，Agent full unittest discover **78 PASS**。
- Live smoke仍未執行：`.env`尚未設定`FLIPRADAR_FRAME_STAGING_PUBLIC_BASE_URL`，SerpApi無法抓取`127.0.0.1`，需先啟動HTTPS public tunnel指向`127.0.0.1:8765`。

## 2026-07-02 — Cloudflared tunnel replaces ngrok for staging URL

- 使用者要求改用cloudflared；透過Homebrew安裝`cloudflared 2026.6.1`。
- 首兩次account-less quick tunnel因QUIC／hostname發布問題失敗：一個hostname為NXDOMAIN，另一個後續回`Unauthorized: Tunnel not found`。
- 改用`cloudflared tunnel --protocol http2 --edge-ip-version 4 --url http://127.0.0.1:8765`後成功建立quick tunnel：`https://solomon-sets-jazz-basic.trycloudflare.com`。
- Agent以`FLIPRADAR_FRAME_STAGING_PUBLIC_BASE_URL=https://solomon-sets-jazz-basic.trycloudflare.com`與`FLIPRADAR_RECOGNITION_PROVIDER=serpapi-google-lens`重啟，local與public health皆回`serpapi-google-lens-products-title-consensus-v1`、`status=ready`。
- Runbook已補cloudflared命令與NXDOMAIN處理；quick tunnel URL為臨時值，重啟cloudflared後需更新`.env`或啟動命令中的staging base URL。

## 2026-07-03 — Task 54 update：SerpApi live transport OK, identity uncertain

- 切換至ngrok HTTPS staging URL後，Manual Scan已成功走完frame capture → in-memory staging → SerpApi Google Lens Products API call → title consensus路徑。
- Debug evidence顯示frame保存於ignored `debug-captures/serpapi/`，staged image被外部provider成功fetch，SerpApi回HTTP 200、`search_metadata.status=Success`、`visual_matches_count=59`。
- 初始staging single-use假設不符合provider行為；Google/SerpApi可能同一scan fetch同一URL多次。已改為TTL內可重抓、adapter `finally` cleanup，避免第二次fetch 404。
- 新增local-only SerpApi debug log：記錄frame/staging/provider/adapter事件、bounded normalized titles與candidate summaries；API key與完整temporary staging URL不寫入debug log。
- 當時低信心結果不是transport/API錯誤，而是identity consensus未達0.80：top candidate僅0.20–0.30，graph回`IDENTIFICATION_UNCERTAIN`並停止valuation。此硬阻斷策略已由後續Task 56依使用者要求改為60%確認門檻＋低於60%仍估值但顯示高風險warning。
- 回歸：Agent recognition/app/security unittest **43 PASS**；live Agent已以`serpapi-google-lens-products-title-consensus-v1`重啟並health ready。

## 2026-07-03 — Task 56 complete：Lower confidence gate to 60% and warn-risk valuation

- 使用者明確要求將商品身份確認閾值降為60%，且低於60%仍查詢價格但顯示風險提示。
- `CONFIRMATION_THRESHOLD`改為0.60；`RecognitionResult.confirmed`仍表示候選達到確認門檻，但LangGraph不再因有候選的uncertain結果停止comp lookup。
- 新增`ScanResult.warnings` contract欄位；Top-1 `<0.60` 且有候選時，Graph繼續`retrieve_comps → calculate_valuation`，並加入「低信心、高風險、需人工核對」warning。空候選、unsupported、timeout與provider error仍fail-closed且不查comp。
- Extension panel在complete與degraded結果都會顯示warnings；低信心估值仍保留價格、淨利與max bid，但使用者會看到風險提示。
- 規格已回寫R9/B8/RA16與design graph/error handling；Task 54現況更新，新增Task 56完成紀錄。
- 回歸：Agent full unittest **80 PASS**；Extension **16 PASS**；contract drift check PASS；contracts與extension typecheck PASS。

## 2026-07-03 — Task 57 complete：Provider fallback chain evaluation hold

- PRD提出recognition provider unavailable時可用fallback provider chain；使用者確認此點目前先保留評估。
- 已新增RA25與design note：近期PoC不得在同一次Manual Scan中自動fan-out或依序把同一frame送往多個recognition providers。
- 保留原因：多provider會擴大frame disclosure、provider retention不確定性、成本、延遲與debug複雜度；這會和speed-first及privacy controls衝突。
- 未來若要實作fallback chain，必須另立ADR／spec amendment，定義provider順序、最大fallback次數、總timeout、每provider成本、使用者可見／可選、retention條款與結果衝突裁決。
- 近期允許的形式仍是顯式切換單一provider做bounded spike，例如SerpApi或未來Google Cloud Vision；不做默默串接。

## 2026-07-03 — Task 58 complete：PRD v2 speed-first roadmap captured

- 使用者確認Sold Listings與Active Listings應在UI分成兩個格子；Sold為primary evidence，Active為fallback/proxy evidence。
- 已記錄決策規則：有sold listings時可給正式估值；無sold但有active listings時可給asking proxy／approximate bid並顯示風險提示；只有recognition時不給formal max bid。
- PRD v2的speed-first目標已寫入requirements/design：Initial Decision `<2s`、Fast Estimate `<4s`、Complete Valuation `<8s`；後續架構應支援progressive result而非只等待單一完整response。
- Session cache被定義為短TTL livestream helper，不是catalog；允許暫存recognition、sold、active、fast estimate、final valuation與provider latency，TTL目標5–30分鐘。
- 後續tasks排序：Task 59三區塊UI、Task 60 progressive scan contract、Task 61 session cache seam、Task 62 Active Listings proxy lane。Provider fallback chain仍保留評估，不進近期實作。

## 2026-07-03 — Task 59 complete：Three-section decision panel

- Extension decision panel formatter已重構為三個穩定區塊：Recognition、Sold Listings、Active Listings。
- Recognition區顯示候選、confidence與低信心warnings；Sold Listings區顯示sold range、median、estimated net profit、final max bid與confidence；Active Listings區目前在sold-only結果顯示unavailable placeholder。
- 新增active-only proxy fixture測試，確認Active區使用`Asking range`、`Conservative asking proxy`與`Approximate max bid`文案，並提示active listings是seller asking prices、不是sold market value。
- 回歸：Extension tests **17 PASS**、Extension typecheck PASS、production build PASS。

## 2026-07-03 — Task 60 complete：Progressive scan contract baseline

- 第一階段progressive API選擇polling而非SSE，原因是MV3＋loopback local Agent下更容易保護、測試與debug。
- 新增`ScanAccepted` contract：future async POST path可回`scan_id`、`state=captured`、`sequence`、`poll_url`與`poll_after_ms`。
- 新增`ScanProgressResult` contract：polling path回`state`、monotonic `sequence`、candidates、evidence、valuation、error、warnings、timings、recognition metadata與`updated_at`。
- 狀態列為`captured`、`recognized`、`fast_priced`、`sold_priced`、`completed`、`degraded`；client以`scan_id + sequence`忽略late/stale progress response。
- Design補充degraded partial語義：partial degraded仍可保留有用section資料，只清理受影響的stale section。
- 回歸：contract generation／drift check PASS，contracts與extension typecheck PASS。

## 2026-07-03 — Task 61 complete：Short TTL session cache seam

- 新增`flipradar_agent.session_cache` in-memory cache seam，供後續progressive/session API接入；目前未改變既有manual scan pipeline行為。
- `SessionCacheKey`只接受derived identity components：perceptual hash、recognition fingerprint與normalized keyword；空key會fail fast，文字會去控制字元、壓縮空白、lowercase並限制長度。
- `SessionCacheValue`分離candidates、sold evidence、active evidence、valuation、provider latency與warnings，避免sold/active混池。
- TTL限制為5–30分鐘，預設10分鐘；cache存在於單一Agent process，重啟即清空，無repo/disk/browser/cross-session persistence。
- Telemetry目前只暴露hit/miss/set/expired/entry counts，不含frame bytes、staged URL、API key或raw provider payload。
- Runbook已補session cache操作邊界。回歸：`test_session_cache.py` **5 PASS**。

## 2026-07-03 — Task 62 complete：Active Listings proxy evidence lane

- 新增`ActiveListingProxyValuationPolicy`，只接受`active_listing_proxy/active_asking` USD evidence，至少3筆合格reference；`current_bid`不參與primary interval、不補足估值門檻。
- 新增`SoldFirstValuationPolicy`並設為graph預設：sold references足夠時仍回`sold_transaction`正式估值；只有sold不足時才fallback到active asking proxy。
- Active proxy沿用PoC fee/shipping/tax/target profit公式，對asking median先套20% proxy haircut，輸出`active-asking-proxy-v1`、`not_sold_history=true`、approximate max bid與低信心上限`0.75`。
- Graph在active-only complete result中追加warning：「使用active listing asking prices，不是sold market value」；若active asking不足則回`INSUFFICIENT_ACTIVE_LISTING_REFERENCES`。
- Extension provenance補`Active listing proxy evidence (seller asking prices; not sold history)`，避免active-only結果被誤讀為sold evidence。
- 回歸：Agent full unittest **90 PASS**、Extension tests **17 PASS**、Extension typecheck PASS。

## 2026-07-03 — Task 63 complete：Progressive polling final snapshot seam

- 新增process-local scan progress store；現有`POST /api/v1/scans`仍回同步`ScanResult`以維持Extension相容，但scan完成後會保存對應`ScanProgressResult` final snapshot。
- 新增`GET /api/v1/scans/{scan_id}`，回傳`state=completed`或`state=degraded`、`sequence=1`、candidates/evidence/valuation/error/warnings/timings/recognition metadata與`updated_at`。
- Poll endpoint套用與POST相同的Host、Origin與`X-FlipRadar-Session` pairing保護；GET不要求body length，missing scan回404且不洩漏其他內容。
- 此步不保存frame bytes，也尚未引入background worker或中間`recognized`／`fast_priced`更新；它是後續真正progressive async execution的可測API seam。
- 回歸：Agent app tests **18 PASS**。

## 2026-07-03 — Task 64 complete：Extension progressive polling transport seam

- Extension shared transport新增`scanProgressUrl`與`getScanProgress`，可呼叫`GET /api/v1/scans/{scan_id}`並選擇性帶`X-FlipRadar-Session`。
- 新增`LatestProgressSequenceGate`，以`scan_id + sequence`拒收同一scan較舊progress response，對齊Task 60 late response suppression設計。
- `getScanProgress`會驗證scan id、sequence、candidates與warnings基本shape；HTTP錯誤與malformed progress都fail closed。
- 現有Manual Scan UI仍使用同步`ScanResult`，避免在server尚無中間states前增加UI節奏複雜度；真正progressive rendering留待下一階段。
- 回歸：Extension tests **20 PASS**、Extension typecheck PASS。

## 2026-07-03 — Task 65 complete：Service Worker progressive polling bridge

- 新增`FLIPRADAR_SCAN_PROGRESS` runtime message與`handleScanProgressMessage`，讓content未來可透過service worker查詢`GET /api/v1/scans/{scan_id}`。
- Service worker沿用`flipradarSessionToken`，在polling request帶`X-FlipRadar-Session`；content script不直接讀`chrome.storage.session`，維持和manual scan相同的token boundary。
- 新增content seam `sendProgressRequestToServiceWorker`，供後續progressive panel rendering接入。
- Progress polling對未配對session、HTTP錯誤與malformed response皆fail closed；目前仍不改現有同步Manual Scan UI。
- 回歸：Extension tests **22 PASS**、Extension typecheck PASS。

## 2026-07-03 — Task 66 complete：Agent graph intermediate progress snapshots

- 新增`ProgressSink` callback seam；`run_fixture_scan`在LangGraph節點完成後可emit `ScanProgressResult`。
- Snapshot sequence現在具備單調遞增語義：recognition後`recognized/1`，comp retrieval後`fast_priced/2`，valuation成功後`completed/3`，任一節點錯誤則emit對應序列的`degraded`。
- Agent app把progress sink接到process-local `progress_store`，因此`GET /api/v1/scans/{scan_id}`會保留最高序列snapshot；完整成功scan final snapshot sequence由1更新為3。
- 此步仍不保存frame bytes，也不改同步`POST /api/v1/scans`回傳；它為下一步background execution／真正concurrent polling鋪路。
- 回歸：Agent app tests **19 PASS**。

## 2026-07-03 — Task 67 complete：Opt-in async scan endpoint

- 新增`POST /api/v1/scans/async`，不破壞既有同步`POST /api/v1/scans → ScanResult`行為。
- Async endpoint套用相同pairing、metadata、execution mode、frame type與size validation；accepted後先寫入`captured/0` progress snapshot，回`ScanAccepted`、`poll_url`與`poll_after_ms=100`。
- Accepted scan透過FastAPI background task執行既有LangGraph與`ProgressSink`，後續polling可看到`recognized/1`、`fast_priced/2`、`completed/3`或`degraded`。
- Frame bytes只留在request/background task記憶體生命週期，不落disk/repo；progress store仍只保存normalized candidates/evidence/valuation/error/warnings/timings。
- 回歸：Agent app tests **20 PASS**。

## 2026-07-03 — Task 68 complete：Extension async manual scan transport seam

- 新增shared transport `postManualScanAsync`，可送multipart metadata/frame到`POST /api/v1/scans/async`並驗證`ScanAccepted(captured/0)`。
- Service worker新增`FLIPRADAR_ASYNC_MANUAL_SCAN`與`handleAsyncManualScanMessage`，沿用`flipradarSessionToken`帶`X-FlipRadar-Session`呼叫async endpoint。
- Content新增`sendAsyncFrameToServiceWorker` seam；未來progressive UI可先送async scan取得accepted，再透過既有`FLIPRADAR_SCAN_PROGRESS` polling bridge更新面板。
- Malformed acceptance與HTTP錯誤fail closed；現有Manual Scan UI仍走同步transport，避免未測UX節奏變更。

## 2026-07-04 — Task 69 complete：Extension visible progressive Manual Scan UI

- Manual Scan panel在content提供progressive transports時改走`POST /api/v1/scans/async → ScanAccepted`，再透過`GET /api/v1/scans/{scan_id}` polling渲染progress snapshots。
- UI會先顯示accepted/pending，再顯示nonterminal `recognized`／`fast_priced`等pending sections，terminal `completed`／`degraded`則復用Recognition／Sold Listings／Active Listings三區塊decision panel。
- 保留兩層stale guard：click generation防止舊請求覆蓋新點擊，`scan_id + sequence`防止較舊progress snapshot倒灌。
- 同步`ScanResult` transport仍保留為fallback；content script已接上`FLIPRADAR_ASYNC_MANUAL_SCAN`與`FLIPRADAR_SCAN_PROGRESS`。

## 2026-07-04 — Active price provider candidates：SerpApi Shopping Light / Serper Shopping

- 使用者提出兩個active price候選：SerpApi Google Shopping Light API與Serper playground內建Shopping／Image Lens API。
- SerpApi官方文件確認`google_shopping_light`是文字query到Google Shopping結果的fast/light API，回傳shopping result price fields；此路徑適合做`active_listing_proxy`，不適合替代sold price。
- Serper playground public bundle確認`https://google.serper.dev/{type}`支援`shopping`與`lens`；`lens`輸入為public image URL，因此若作reverse-image仍需沿用短TTL staging URL gate。
- 決策：近期不做provider fallback chain；先新增Task 70，以既有SerpApi secret plumbing實作單一`serpapi-google-shopping-light-active` spike。Serper保留為第二候選，等需要比較品質/延遲/成本時再接。
- 已回寫RA31／RA32、design provider candidates與Task 70。
- 回歸：Extension tests **26 PASS**、Extension typecheck PASS。

## 2026-07-04 — Task 70 complete：SerpApi Google Shopping Light active-price provider

- 新增`SerpApiGoogleShoppingLightAdapter`，以recognition Top-1 normalized商品名稱查SerpApi `engine=google_shopping_light`，只產出`active_listing_proxy`／`active_asking` evidence。
- Adapter只讀bounded title/price-like fields；`product_link`、thumbnail、raw provider JSON與search archive metadata不會進入`ScanResult`。
- 新增`CompositeCompProvider`讓live comp可同時取得Apify sold與SerpApi active evidence。設定`FLIPRADAR_ACTIVE_PRICE_PROVIDER=serpapi-google-shopping-light`時啟用；若sold provider缺token或失敗但active provider回到足夠evidence，仍可輸出Active Listings asking proxy。
- `.env.example`與local pairing runbook已補active provider開關與語義限制：active price不是sold price、market value或歷史成交。
- 回歸：Agent full unittest **102 PASS**；Extension tests **29 PASS**；Extension typecheck PASS；Extension production build PASS。

## 2026-07-04 — Task 71 complete：Serper Shopping active-price provider candidate

- 新增`SerperGoogleShoppingAdapter`，可透過`FLIPRADAR_ACTIVE_PRICE_PROVIDER=serper-shopping`顯式切換；API key只讀server-side `SERPER_API_KEY`。
- Adapter使用recognition Top-1 normalized商品名稱POST到`https://google.serper.dev/shopping`，只產出`active_listing_proxy`／`active_asking` evidence。
- Normalizer支援Serper `shopping` response與price/extractedPrice-like欄位；link、imageUrl、raw provider JSON與provider archive metadata不會進入`ScanResult`。
- Serper Shopping不替代目前SerpApi Lens image→商品名稱路徑；Serper Lens仍保留為URL-only reverse-image候選，需要另走staging gate與獨立task。
- 回歸：Agent full unittest **105 PASS**；Extension tests **29 PASS**；Extension typecheck PASS；Extension production build PASS。

## 2026-07-04 — Active provider decision：SerpApi primary, Serper backup

- 使用者決策：先使用`serpapi-google-shopping-light`作Active Listings／active asking price provider；`serper-shopping`先擱置為備用。
- 文件已收斂：`.env.example`與runbook標示SerpApi Shopping Light為目前推薦；Serper保持已實作但backup-only，不進近期實機驗證主路徑。
- 新增Task 72，下一步聚焦SerpApi Shopping Light live smoke：確認文字query→active evidence normalization、Active Listings UI語義、latency與safe unavailable原因。

## 2026-07-04 — Task 72 complete：SerpApi Shopping Light active provider smoke

- `.env`已加入`FLIPRADAR_ACTIVE_PRICE_PROVIDER=serpapi-google-shopping-light`；`SERPAPI_API_KEY`存在且未輸出。
- 第一次adapter smoke因強制`no_cache=true`，8秒內timeout，安全映射為`COMP_TIMEOUT`。
- 診斷請求移除provider no-cache後，SerpApi Shopping Light以文字query約218ms回HTTP 200，payload含`shopping_results_count=40`。
- Adapter已改為不強制`no_cache`，以符合speed-first active asking proxy目標；修正後正式smoke約92ms，正規化10筆`active_listing_proxy/active_asking` evidence。request只含文字query，不含frame bytes；輸出不含links、thumbnails或raw JSON。
- 回歸：Agent full unittest **105 PASS**；Extension tests **29 PASS**；Extension typecheck PASS；Extension production build PASS。

## 2026-07-04 — Task 73 complete：Health exposes active provider status

- `HealthResponse`新增非敏感`active_price_provider`欄位，用於確認Agent重啟後是否真的載入active price provider。
- Fixture/default回`none`；測試注入comp回`injected`；SerpApi active path會回`serpapi-google-shopping-light-active-v1`。
- Runbook已新增health檢查：若仍是`none`，代表`.env`未被Agent process載入或需要重啟。
- 回歸：contract drift PASS；Agent full unittest **105 PASS**；Extension tests **29 PASS**；Extension typecheck PASS；Extension production build PASS。

## 2026-07-04 — Live config switch：SerpApi Lens + SerpApi Shopping Light

- `.env`已切換為`FLIPRADAR_RECOGNITION_PROVIDER=serpapi-google-lens`與`FLIPRADAR_ACTIVE_PRICE_PROVIDER=serpapi-google-shopping-light`。
- 目前ngrok staging URL為`https://thrower-dutiful-amendable.ngrok-free.dev`，已寫入`FLIPRADAR_FRAME_STAGING_PUBLIC_BASE_URL`；該URL由ngrok process提供，重啟ngrok後需重新更新。
- Agent已重啟並通過health確認：`recognition_adapter=serpapi-google-lens-products-title-consensus-v1`，`active_price_provider=serpapi-google-shopping-light-active-v1`。
- Extension production build已重建；下一步需在Chrome `chrome://extensions` reload unpacked extension並刷新Whatnot頁面後再按Scan。

## 2026-07-04 — Task 74 complete：Fix progress polling 403 in MV3

- 使用者實機回報`Scan failed / Agent progress request failed (403)`。
- 根因：MV3 service worker的progress GET只帶`X-FlipRadar-Session`，簡單GET可能不帶`Origin`；Agent middleware此前對所有`/api/v1/scans/*`都強制Origin，因此async accepted後polling被403擋住。
- 修正：POST/async scan creation仍要求exact Origin、Host與session token；`GET /api/v1/scans/{scan_id}`允許缺Origin，但仍要求exact Host與valid session token。錯token仍401、missing scan仍404。

## 2026-07-04 — Task 75 complete：Fix live polling timeout and Lens staged-frame refetch

- 使用者實機回報`Scan failed / Agent progress polling did not complete in time`。
- 根因一：Extension預設只poll 30次；目前Agent回`poll_after_ms=100`，等於約3秒，但SerpApi Lens recognition timeout budget是8秒，導致前端常在後端寫入terminal degraded前先放棄。
- 根因二：SerpApi／Google Lens會在同一次scan多次fetch staged frame；舊`finally cleanup`會立刻invalidate URL，log中可見前幾次fetch 200、後續refetch 404。
- 修正：Extension progress polling預設提高到150次，約15秒；足以拿到`RECOGNITION_TIMEOUT`等terminal degraded結果。`InMemoryFrameStaging.cleanup()`改為記錄cleanup intent但保留frame到TTL過期／下一次publish清expired entries，避免同scan refetch 404；frame仍只在Agent記憶體短TTL存在，不落disk/repo/browser storage/API response/UI。
- 回歸：Agent full unittest **105 PASS**；Extension tests **30 PASS**；Extension typecheck PASS；Extension production build PASS；`git diff --check` PASS。

## 2026-07-04 — Task 76 complete：SerpApi Lens no-timeout diagnostic timing log

- 使用者要求暫時不要限制SerpApi timeout，讓Lens完整跑完，並建立檔案記錄每個環節耗時以便計算平均。
- `SerpApiGoogleLensClient`預設改為`timeout=None`；`FLIPRADAR_SERPAPI_LENS_TIMEOUT_SECONDS`為空、`0`、`none`或`off`皆代表不設client-side timeout，正數可恢復硬上限。
- Extension progressive polling預設不再以attempt count截斷，會等Agent回terminal `completed`／`degraded` snapshot。
- Debug capture啟用時，除每次scan的frame與attempt NDJSON外，會append `debug-captures/serpapi/stage-timings.ndjson`，欄位包含`attempt_id`、`frame_bytes`、`staging_publish_ms`、`serpapi_elapsed_ms`、`adapter_total_ms`、`result/error_code`、candidate與title counts。
- 回歸：Agent full unittest **106 PASS**；Extension tests **30 PASS**；Extension typecheck PASS；Extension production build PASS；`git diff --check` PASS。

## 2026-07-04 — Task 77 complete：Apify sold-listings Actor filters updated

- 使用者提供第六步Apify eBay Sold Listings Actor基線，要求`daysToScrape=10`、`count=20`、`minPrice=0`、`maxPrice`無上限。
- `ApifySoldListingsAdapter`預設改為10天、20筆；Actor payload新增`minPrice: 0`，不送`maxPrice`，並將`itemCondition`改為`any`。
- Apify run params `maxItems`同步20；預設`maxTotalChargeUsd`依既有公式由0.13降為0.09。
- 測試新增payload斷言：`daysToScrape=10`、`count=20`、`minPrice=0`、`maxPrice`缺席、`itemCondition=any`。

## 2026-07-04 — Task 78 complete：Serper Lens recognition provider

- 使用者要求把目前SerpApi Lens API改為Serper API Images Search／Lens API，並提供`POST https://google.serper.dev/lens`與`X-API-KEY` template；`X_API_KEY`已在`.env`。
- 新增`SerperGoogleLensClient`：只用server-side `X_API_KEY`／`SERPER_API_KEY`／`SERPER_DEV_API_KEY`，POST JSON body為`{"url": staged_url}`，不把API key放URL。
- 新增`SerperGoogleLensAdapter`，adapter id為`serper-google-lens-title-consensus-v1`，沿用短TTL staged frame、bounded title consensus、debug capture與stage timing summary。
- Agent新增`FLIPRADAR_RECOGNITION_PROVIDER=serper-lens`顯式provider selection；不啟用provider fan-out或fallback chain。
- 測試覆蓋Serper POST header/body、bounded title normalization、staging cleanup與health adapter id；SerpApi debug error path也修正為正確捕捉`RecognitionProviderError.code`。

## 2026-07-04 — Task 78 follow-up：Serper Lens request/parser hardening

- 依使用者提供的Serper playground Lens實際回傳，確認`/lens`主要結果位於`organic[]`，每筆包含`title`、`source`、`link`、`imageUrl`、`thumbnailUrl`與可能的`credits`。
- Serper Lens request body補入bounded search parameters：`gl=us`、`hl=en`、`num=10`，仍只傳短TTL staged image URL，不傳本機frame path或raw image bytes。
- Serper Lens candidate normalization改為忽略`source`與`displayedLink`，避免`eBay`、`Amazon.com`、`Mercari`等平台名污染商品名稱consensus；debug response summary只記result counts與credits，不保存raw JSON。

## 2026-07-04 — Floating dashboard Phase 1 integration

- 依GitHub `docs/prd-flipradar-floating-dashboard.md`確認Phase 1 scope：保留既有manual/progressive scan transport與文字結果格式，先完成floating panel foundation。
- Extension UI改為Shadow DOM內的深色glassmorphism floating dashboard，包含語意`section/header`、品牌/狀態列、bid input card、scan action、bounded result area與decision-support disclaimer。
- 新增最小化/展開控制，維護`aria-expanded`與`data-state`；新增pointer-event header drag，拖曳位置透過`clampPanelPosition`限制在viewport安全邊界內，避免遮住頁面後拖出螢幕。
- Result shell在無內容時隱藏，掃描中、accepted、progress、complete/degraded與failed狀態仍沿用現有request generation gate與progressive polling，不改backend contract。
- QA：Extension tests **31 PASS**；Extension typecheck PASS。

## 2026-07-05 — Scan / History dashboard PRD implementation

- 依GitHub `docs/prd-flipradar-scan-history-dashboard.md`執行：不新增Settings、不改backend scan contract，改為Scan與History兩個segmented tabs。
- 新增資料驅動ViewModel層：`createScanDashboardViewModel`、`createProgressDashboardViewModel`與`createScanHistoryItemViewModel`，UI不再解析formatted text來產生卡片。
- Scan tab將結果渲染為Product Hero、Max Sold Listing、Active Listings、Details與Bottom Status；低於60% confidence顯示Low Confidence badge，sold unavailable顯示`N/A`，active proxy顯示asking range、Approx. Max Bid、proxy warning與listing count。
- History tab使用process-local memory保存最近10筆scan dashboard；完成或degraded結果會加入history，點擊history item會回到Scan tab並回看該次結果。未有紀錄時顯示empty state。
- 保留既有manual/progressive transport、request generation gate、progress polling與文字formatter作為fallback/debug。
- QA：Extension tests **34 PASS**；Extension typecheck PASS；Extension production build PASS。


## 2026-07-05 — Live scan diagnosis follow-up：candidate thumbnail、canonical comp query、comp timings

- 使用者實機回報Serper Lens可回候選但低信心、Hero無候選圖片、Apify actor run成功但sold results為0；判定主要風險為Lens page title直接作為comp keyword，造成`| eBay`、顏色、狀態詞與類目詞污染搜尋。
- Candidate contract新增optional `thumbnail_url`；Serper Lens normalizer從`organic[]`擷取HTTPS `thumbnailUrl`／`thumbnail`／`imageUrl`，前端Hero Card有圖時顯示候選縮圖，無圖時維持placeholder。
- 新增共用`canonical_comp_keyword`，Apify sold、SerpApi Shopping Light與Serper Shopping active provider共用乾淨搜尋詞；移除平台尾巴、頁面/賣場噪音、控制字元與過長描述，避免以完整Lens頁面標題查價。
- Apify sold listings預設`daysToScrape`依使用者要求由10天改回30天；`count=20`、`minPrice=0`、無`maxPrice`維持不變。
- `FLIPRADAR_DEBUG_CAPTURE_DIR`現在同時輸出`comp-timings.ndjson`，逐provider記錄provider id、evidence kind、canonical keyword、elapsed ms、raw count、normalized count與error code；不記錄API key/token/frame bytes。
- 驗證：backend targeted unittest 48 PASS；extension Vitest 34 PASS；contract drift check PASS；contracts/extension TypeScript typecheck PASS；Python compileall PASS。

## 2026-07-05 — Floating panel UX adjustment：compact capture bar and resizable results

- 依使用者回饋移除`Contemplated bid (USD, optional)`輸入；Manual Scan UI不再從面板傳入contemplated bid，避免掃描前佔用主要空間。
- Scan頁在`Scan / History` tabs下方改為精簡橫向Capture control bar：左側一句安全提示，右側小型`Capture` button。
- Floating panel新增CSS `resize: both`、明確min/max width/height與flex body；使用者可自由拉寬／拉高面板，不再只能靠內部上下捲動。
- Result shell與dashboard grid改為`overflow-x:hidden`、`min-width:0`、`auto-fit/minmax`卡片布局與文字斷行，降低放大或窄寬時仍需左右滑動的機率。
- 驗證：Extension Vitest 34 PASS；Extension typecheck PASS；Extension production build PASS。

## 2026-07-05 — Active Listings provider switch：Serper Shopping

- 使用者提供Serper Shopping playground實測回傳，要求Active Listings／active asking price改用`POST https://google.serper.dev/shopping`。
- `SerperShoppingCredentials`新增讀取`X_API_KEY`，保留`SERPER_API_KEY`／`SERPER_DEV_API_KEY`；API key只在server-side header使用，不進extension、URL、ScanResult或UI。
- `SerperGoogleShoppingAdapter` request body對齊使用者模板，只送`q`與`num=40`；不再為Serper Shopping附加`gl/hl`。
- 本機`.env`切換為`FLIPRADAR_ACTIVE_PRICE_PROVIDER=serper-shopping`；SerpApi Shopping Light保留為備用顯式provider。
- 文件更新：design、tasks、runbook與`.env.example`均標記Serper Shopping為目前推薦active provider。
- Agent已用auto-export `.env`方式重啟；health確認`recognition_adapter=serper-google-lens-title-consensus-v1`且`active_price_provider=serper-google-shopping-active-v1`。
- 驗證：Agent shopping/app targeted unittest 33 PASS；Python compileall PASS。

## 2026-07-05 — Async late sold refresh for Apify sold listings

- 使用者回報Apify console可看到Actor完成，但UI沒有Sold Listings；debug log顯示Agent當次scan在`run-sync-get-dataset-items`等待超過8秒後以`COMP_TIMEOUT`結束sold lane，而Active Listings已成功回40筆。
- 調整live async scan orchestration：當`FLIPRADAR_ACTIVE_PRICE_PROVIDER`啟用時，初始graph只跑active provider，先用`fast_priced`progress顯示Active Listings；Apify sold provider轉為late refresh，完成後用同一`scan_id`與sequence 4更新為`completed` sold valuation。
- Late sold refresh若失敗但active valuation已存在，會保留active proxy並加warning，不讓polling卡死。若sold evidence足夠，會以`SoldFirstValuationPolicy`升級為`sold_transaction` valuation。
- `FLIPRADAR_APIFY_SOLD_TIMEOUT_SECONDS`新增為可調設定；active provider啟用時late sold預設45秒，無active provider時保留原8秒同步行為。
- Extension `progressToScanResult`現在將非`degraded`progress視為可渲染結果，讓`fast_priced`可以直接顯示Active Listings，而不是被誤判為degraded藏起valuation。
- 驗證：Agent app/shopping/apify targeted unittest 45 PASS；Python compileall PASS；Extension Vitest 34 PASS；Extension typecheck PASS；Extension production build PASS；`git diff --check` PASS。

## 2026-07-05 — Automation Lab sold scraper primary with legacy shadow compare

- 使用者提供`automation-lab/ebay-sold-scraper` readme並要求保留原sold listing adapter、目前主路徑直接替換為新版本測試，同時記錄log比較兩個爬取結果。
- 新增`ApifyAutomationLabSoldListingsAdapter`，actor id為`automation-lab~ebay-sold-scraper`，input使用`searchQueries`、`maxListingsPerSearch=20`、`maxSearchPages=1`、`sort=newly_listed`、`listingType=all`、`minPrice=0`與`maxRequestRetries=5`。
- Automation Lab output normalization支援`itemId/title/soldPrice/soldPriceString/soldDate`；`soldDate`如`Apr 2, 2026`會轉為UTC ISO；缺日期、非USD price string或無效價格會被丟棄。
- Legacy `ApifySoldListingsAdapter`保留，可用`FLIPRADAR_SOLD_PRICE_PROVIDER=apify-caffein-ebay-sold-listings`切回。預設主路徑改為`FLIPRADAR_SOLD_PRICE_PROVIDER=apify-automation-lab-ebay-sold`。
- 新增`ShadowCompareSoldProvider`；`FLIPRADAR_COMPARE_LEGACY_SOLD_PROVIDER=1`時會在primary Automation Lab回傳後跑legacy Caffein actor作shadow compare。Shadow evidence只寫`comp-timings.ndjson`、`provider-payloads.ndjson`與`sold_provider_shadow_compare`摘要，不進valuation。
- 本機`.env`已切換：`FLIPRADAR_SOLD_PRICE_PROVIDER=apify-automation-lab-ebay-sold`、`FLIPRADAR_COMPARE_LEGACY_SOLD_PROVIDER=1`、`FLIPRADAR_APIFY_SOLD_TIMEOUT_SECONDS=45`。
- 最小live smoke：`hot wheels turbo streak 104`使用Automation Lab actor最多3筆，HTTP 201，raw_count=3，normalized_count=3，約6.7秒；樣本sold dates可轉為ISO，price string為USD。先前一次normalized_count=0顯示actor run存在波動，因此後續需用多keyword比較raw/normalized/latency分布。
- 同keyword legacy smoke最多3筆，normalized_count=3，約5.4秒；legacy結果較寬泛，包含部分非Turbo Streak 104精確目標，需用identity/outlier filters比較最終eligible count。
- 驗證：Agent apify/app/shopping/security targeted unittest 54 PASS；Python compileall PASS；`git diff --check` PASS。

## 2026-07-06 — Speed-first sold provider spike：memo23 Apify adapter

- 使用者指出目前sold listing約22秒才返回，要求比較返回速度並執行最快替代方案。
- 同query `hot wheels FERRARI F40`、sold、20筆、US marketplace實測：Automation Lab `automation-lab~ebay-sold-scraper`約23.90秒／20 rows；`khadinakbar~ebay-all-in-one-scraper`約44.64秒／0 rows；`trakk~ebay-seller-intelligence`約23.17秒／0 rows；`memo23~ebay-search-scraper-ppe`約14.96秒／21 rows。
- 新增`ApifyMemo23SoldListingsAdapter`，provider id為`apify-memo23-ebay-search-scraper-ppe-v1`，actor id為`memo23~ebay-search-scraper-ppe`。Input使用`searchQuery`、`marketplace=ebay.com`、`mode=sold`、`detailedItems=false`、`maxItems=20`、`minPrice=0`、`maxRequestRetries=5`與US residential proxy。
- Memo23 normalization只接受USD sold rows，跳過summary row、active row與非USD row；支援`itemId/listingId`、`priceValue/priceAmount/soldPrice/price`、human或ISO `soldDate`欄位，輸出標準`sold_transaction` evidence。
- Live payload smoke確認memo23實際`soldDate`格式可能為`Sold  6 Jul 2026`，parser已移除`Sold`前綴並轉為UTC ISO。`hot wheels FERRARI F40`、maxItems=3、maxTotalChargeUsd=0.04實跑約8.62秒，normalized_count=3；其中`5 Pack` rows會在後續valuation title-form filter中被判為不合格。
- Debug log增加memo23 provider的`raw_count`、`normalized_count`、`skipped_count`、`first_titles`與elapsed ms；raw payload只在`FLIPRADAR_DEBUG_PROVIDER_PAYLOADS=1`時寫入。
- Provider selector新增`FLIPRADAR_SOLD_PRICE_PROVIDER=apify-memo23-ebay-search-scraper-ppe`；`FLIPRADAR_COMPARE_LEGACY_SOLD_PROVIDER=1`在memo23 primary時會shadow run Automation Lab，shadow evidence不進valuation。
- 本機`.env`切換到`FLIPRADAR_SOLD_PRICE_PROVIDER=apify-memo23-ebay-search-scraper-ppe`，方便下一次extension scan直接測速。
- 驗證：Agent Apify adapter unittest 18 PASS；Agent full unittest 121 PASS；Python compileall PASS；Extension Vitest 35 PASS；Extension typecheck PASS；Extension production build PASS；`git diff --check` PASS。

## 2026-07-10 — Fast active display and late sold persistence fix

- 使用者實機觀察Active Listings明明約1–2秒回來，但UI體感仍等待10秒以上；log確認最新scan中`serper-google-shopping-active-v1`約1.4秒成功，`apify-memo23-ebay-search-scraper-ppe-async-v1`約12.2秒完成，慢點其實是late sold lane。
- 釐清目前recognition confidence為title consensus ratio：`cluster title count / normalized title count`，不是Serper/Google原生視覺信心分數；低confidence代表Lens titles共識低，後續comp keyword容易偏泛。
- Extension progressive dashboard調整：`fast_priced`非terminal snapshot若已有active evidence，立即顯示Active Listings為`Available`、區間與approx max bid；Sold Listings同時顯示`Loading sold comps`，避免active結果被late sold等待遮蔽。
- `formatProgressPanel`同步顯示fast active結果：active ready時列出asking range與approx max bid，sold未回時顯示loading，sold已回但未valuation時顯示reviewing comps。
- Agent late sold refresh修正：`_refresh_late_sold_progress()`所有成功／失敗分支都同步寫入`progress_store`與SQLite `ScanJobStore`，避免live memory有sold evidence但history／DB仍停在`fast_priced` active snapshot。
- 補測試：backend新增late sold refresh持久化測試；extension新增`fast_priced` active-ready / sold-loading dashboard與text panel測試。
- 驗證：Agent `services.agent.tests.test_app` 28 PASS；Extension Vitest `apps/extension/tests/main.test.ts` 36 PASS；Extension typecheck PASS。

## 2026-07-10 — Rule-based comp identity validation upgrade

- 使用者詢問是否可提升`identity_match`驗證且避免增加耗時；決策為先做本地rule-based改善，不加入LLM／vision verifier，避免active/sold latency增加。
- `title_identity_match()`不再直接用完整Lens/eBay頁面標題token當分母；新增identity token cleaner，移除`| eBay`尾巴、`unopened/new/card/diecast/series/for/of`等頁面與包裝噪音，但保留品牌、型號、collector number與車名等核心tokens。
- 最新實例試算：`1997 Hot Wheels Mixed Signals Series #733 ... | eBay`對`1997 Mattel Hot Wheels Mixed Signals Street Roader Jeep Car 1 of 4 #733`由低於0.75提升至0.91；`Complete SET OF 4`仍低於0.75，避免set/lot類結果誤進valuation。
- Extension terminal degraded UI新增「retrieved but not valuation eligible」顯示：有raw sold evidence但valuation未通過時，Sold card顯示`Retrieved · N comps`、raw sold range、raw median、average/best identity match與needs-review原因，不再誤顯示為完全Unavailable。
- History evidence label新增`Sold needs review`，區分sold valuation成功、sold evidence待審、active proxy與完全無evidence。
- 驗證：Agent apify/valuation/app targeted unittest 61 PASS；Extension Vitest `apps/extension/tests/main.test.ts` 37 PASS；Extension typecheck PASS；Extension production build PASS。

## 2026-07-10 — Recognition frame and candidate ranking optimization

- 使用者要求優化Recognition；決策先做低延遲方案，不新增LLM／vision agent、不增加Serper Lens呼叫次數。
- Extension `captureVideoFrame()`改為送出中央偏下商品主體crop，而非完整直播frame：預設裁掉左右UI/背景與部分上下邊界，並將長邊限制為960px、JPEG quality調整為0.90。目標是讓Lens少看聊天室、主播背景、桌面與非商品區域。
- Recognition title consensus新增本地candidate verifier/reranker：Hot Wheels／diecast／collector／Treasure Hunt／1:64等商品訊號加權，dog breed、wallpaper、FAQ、generic image result等低價值Lens結果降權。Confidence從純`cluster size / title count`改為品質加權比例。
- 補測試覆蓋：frame crop/downsize drawImage參數；Serper Lens若同時回傳Australian Terrier / wallpaper與Hot Wheels商品title，應優先選Hot Wheels候選。
- 驗證：Agent recognition/apify/app targeted unittest 78 PASS；Extension Vitest `apps/extension/tests/main.test.ts` 38 PASS；Extension typecheck PASS。

## 2026-07-10 — Sold cache observability and stale-while-revalidate UX

- 使用者要求開始實作Performance建議並確認沒有provider race；本機`.env`確認`FLIPRADAR_COMPARE_LEGACY_SOLD_PROVIDER=`為空，當前sold只使用`apify-memo23-ebay-search-scraper-ppe`單一primary provider。Active與Sold為不同evidence lanes，不是同一任務競速。
- 既有`CompCache`／`CachedCompProvider`已支援fresh hit、stale hit與background stale refresh；本次將late sold refresh接上使用者可見提示：fresh sold cache會在warnings顯示「served from local cache」，stale hit會顯示「served from local cache while fresh sold comps refresh in the background」。
- `services/agent/scripts/analyze_timings.py`的cache section改為`usable_hit_rate`，將`fresh_hit`與`stale_hit`都視為可用快取命中，同時分列fresh/stale次數；provider_timings仍保留miss/expired/stale_refresh等狀態，便於追蹤重複scan是否真的避免Apify等待。
- 目前本地baseline報告顯示：Apify memo23 async sold平均約12.4秒、Serper Lens約2.6秒、Serper Shopping active約1.7秒；既有18筆timing皆為miss，代表還沒有重複商品命中cache的實測樣本。
- 驗證：Agent cache/app/analyze_timings targeted unittest 41 PASS；本機timing analyzer可成功輸出provider latency、usable cache hit rate、slow keywords與evidence counts。

## 2026-07-11 — Local fast sold scraper provider

- 使用者新增`/scraper_fast.py`並要求替換目前sold listing；新增`LocalFastEbaySoldScraperAdapter`，透過既有`CompProviderPort`輸出標準`sold_transaction` evidence，provider id為`local-fast-ebay-sold-scraper-v1`。
- Provider selector新增`FLIPRADAR_SOLD_PRICE_PROVIDER=local-fast-ebay-sold-scraper`；此選項優先於`FLIPRADAR_APIFY_ASYNC_RUNS`，因此不會被Apify async路徑攔截。Apify memo23／Automation Lab／Caffein provider仍保留可切回。
- 本機`.env`已切換到`FLIPRADAR_SOLD_PRICE_PROVIDER=local-fast-ebay-sold-scraper`，並設定`MYSHOPPINGBAY_BASE_URL=https://www.ebay.com`。使用`http://ebay.com` smoke會遇到HTTP 403；https base smoke曾在約3.4秒內回傳sold-page rows。
- `scraper_fast.py`修正generic fallback：過濾`Shop on eBay`與`results matching fewer words` placeholder；並新增URL challenge guard，遇到`/splashui/challenge`／captcha/security challenge URL時直接視為challenge，不讓challenge頁結果進valuation。
- 針對`/splashui/challenge`補強本機scraper：預設base URL改為`https://www.ebay.com`以降低redirect風險；搜尋前先warm-up eBay首頁以穩定persistent profile/session/locale；Chrome context加入`Accept-Language: en-US,en;q=0.9`；challenge會儲存diagnostics並在agent中映射為`COMP_RATE_LIMITED`。此處不解CAPTCHA、不繞過access control；若需要人工暖session，可用`scraper_fast.py --show-browser --manual-challenge`讓使用者自行完成驗證後重試。
- Live validation：`hot wheels ferrari f40` headless smoke warm-up首頁200，但sold search被導向`/splashui/challenge`且安全中止；接著以`--show-browser --manual-challenge`使用同一persistent profile重跑，sold search回到正常結果頁並在約6.7秒內抓到5筆sold rows。這驗證challenge主因偏session/risk state，而非DOM parser本身失效。
- 新增Python依賴`playwright==1.57.0`並透過`uv sync`安裝；預設使用本機Google Chrome，不下載Playwright Chromium。新增`.browser-profile/`、`diagnostics/`與ad-hoc sold listing輸出到`.gitignore`。
- 限制：目前`scraper_fast.py`未解析實際sold date，adapter暫以`retrieved_at`作為`sold_at`以通過現有sold valuation freshness contract；後續應擴充DOM parser抓取真正sold date text。
- 驗證：local scraper/app/cache targeted unittest 41 PASS；Agent full unittest 157 PASS；Python compileall PASS；Playwright import OK；Chrome app found；Extension typecheck PASS。

## 2026-07-11 — Revert sold listings to API mode

- 使用者要求調整回API模式並刪除local scraper程式；移除`/scraper_fast.py`、`LocalFastEbaySoldScraperAdapter`與對應測試，不再維護本機Playwright/eBay browser scraping路徑。
- Agent sold provider selector移除`local-fast-ebay-sold-scraper`分支；本機`.env`切回`FLIPRADAR_SOLD_PRICE_PROVIDER=apify-memo23-ebay-search-scraper-ppe`，使用Apify API作為sold listing primary。
- 移除local scraper相關`.env.example`設定與`playwright`依賴；runbook更新為API-mode sold listings，保留Apify memo23 primary、Automation Lab/Caffein fallback與shadow compare說明。

## 2026-07-11 — Fast-estimate-first UX for slow sold APIs

- 使用者指出API sold listings無法穩定5秒內返回，導致多數scan長時間停在pending；產品旅程調整為「Active/Fast Estimate先可用，Sold Verification背景驗證」，避免直播拍賣決策被慢速sold provider阻塞。
- Extension progressive UI更新：`fast_priced`且active evidence可用時，footer顯示`Fast estimate ready`，Sold區塊顯示`Verifying`／`Sold verifying`，文案明確說明fast estimate已可使用、sold comps會背景更新。
- Text progress panel同步更新：fast priced時Sold Listings顯示`verifying in background`與`Sold range: verifying; fast estimate is already available`，避免使用者把sold pending理解成整體結果未產生。
- History list壓縮密度：每筆history從較高三行卡片改為40px左右的compact layout，縮短confidence/evidence文字如`94% · Active`／`94% · Sold`，同一畫面可容納更多scan。
- 驗證：Extension Vitest `main.test.ts` 38 PASS；Extension typecheck PASS。

## 2026-07-11 — Active-first dashboard ordering

- 使用者確認後續UI以Active Listings為主，Sold Listings移到下方作背景驗證；Scan dashboard pricing cards改為Active Listings在上、Sold Verification在下。
- Details與text progress/decision panel同步調整為Active Listings先於Sold Listings，避免debug文字與視覺順序不一致。
- Active card加入更明顯的藍色主卡背景；Sold Verification卡片降低視覺權重，符合「fast estimate先決策、sold稍後驗證」的使用者旅程。
- 驗證：Extension Vitest `main.test.ts` 38 PASS；Extension typecheck PASS；Extension production build PASS。

## 2026-07-11 — Social Lens title cleanup and variant-price guardrails

- 使用者指出前一次Top recognition指向TikTok影片`deanhornet/video/...`；根因是Lens把社群影片頁 title 當商品名，導致comp query帶入`Unboxing`/`TikTok`等頁面噪音，並混入Super Treasure Hunt、Red Edition、2-pack、lot/set等高價變體。
- Recognition title cleanup新增社群/影片/marketplace suffix移除：`Unboxing Hot Wheels '99 Honda Civic Type R EK9 Model | TikTok`會正規化為`Hot Wheels '99 Honda Civic Type R EK9`；Serper Lens hit會記錄source domain供本地排序降權，但不輸出provider URL。
- Valuation title-form filter升級：除既有lot、multipack、pick/choose外，新增`super treasure hunt/STH/treasure hunt`、`red edition/target exclusive/convention`、`complete set/factory sealed/sealed case`等高價變體排除；Active Listings lane也套用相同title-form eligibility，降低active asking proxy被高價變體拉高的風險。
- 離線重算前次Honda Civic scan：Active eligible由40降至9，center約`$15.00`；Sold eligible由20降至7，Tukey後center約`$9.49`，明顯低於原本混入STH/Red Edition/2-pack時的偏高估值。
- 驗證：Agent full unittest 156 PASS；`git diff --check` PASS。

## 2026-07-11 — MVP Hot Wheels Fandom canonical verifier

- 使用者詢問Fandom是否能協助解決Lens title污染與`Silver Series`等關鍵modifier遺失；決策為維持MVP邊界，不建立catalog、不下載Fandom圖片、不做本地圖片索引，只加入可關閉的輕量canonical verifier。
- 新增`HotWheelsFandomVerifier`：透過Hot Wheels Fandom MediaWiki search API查Top candidate文字，僅在page title與candidate tokens有保守重疊時才改寫`Candidate.display_name`，失敗／timeout時原樣回退，不阻塞scan成功。
- Serper Lens candidate生成時新增cluster modifier保留：若同一cluster內出現`Silver Series`，代表title較短時仍會把modifier帶入查價query，避免`Hot Wheels '99 Honda Civic Type R EK9`丟失成普通車型。
- Verifier會補`identity_anchors`與`identity_aliases`，讓後續active/sold identity match不只依賴污染過的頁面title；目前不把Fandom作為正式價格來源，也不輸出Fandom URL或raw payload。
- 新增設定：`FLIPRADAR_ENABLE_HOTWHEELS_FANDOM_VERIFIER`預設啟用，可設`0/false/off`關閉；`FLIPRADAR_HOTWHEELS_FANDOM_TIMEOUT_SECONDS`預設1.5秒並上限5秒。

## 2026-07-12 — LangGraph AI workflow diagnostics

- 使用者強調本專案AI是核心價值；本次先不擴大成完整多agent workflow，而是把現有LangGraph scan流程補上結構化`WorkflowDiagnostics`，讓AI identity、cache/provider、evidence與風險狀態能被API、UI與history一致消費。
- Contract新增`WorkflowDiagnostics`並掛到`ScanResult`與`ScanProgressResult`；欄位包含`ai_identity_status`、`ai_identity_summary`、top confidence、identity anchor count、active/sold evidence counts、price source、recognition/comp cache state與risk flags。
- LangGraph三個node現在會在progressive snapshot中更新diagnostics：recognition完成後標記identity狀態；comp retrieval完成後標記price source與cache hit/miss；valuation完成後標記`valued`與active-only等風險。
- Extension text panel新增`AI / Workflow`小節，讓使用者在一次scan內直接看到AI判斷摘要、workflow state、cache狀態、active/sold evidence數量與風險旗標；這是後續加入AI verifier/agent前的可觀測性基礎。

## 2026-07-12 — LangGraph candidate verification routing

- 使用者澄清AI層應用在車型辨識，而非價格evidence驗證；撤回`verify_price_evidence`方向，改為在LangGraph recognition與comp retrieval之間加入候選車型驗證路由。
- 新增`CandidateVerificationResult` contract與`verification.py`介面；Graph只依賴`CandidateVerificationPort`，目前預設使用`deterministic-candidate-verifier-v1`，未來可替換為OpenAI/Gemini/local multimodal verifier。
- Graph流程調整為高Lens confidence直接進comps；其餘有候選的scan進`verify_candidate`；Lens confidence低不再直接停止pricing，因Hot Wheels直播frame常見低title-consensus。只有無候選或verifier明確`pricing_allowed=false`時才阻止pricing。
- Extension text panel新增`Candidate Verification`小節，顯示verification status、selected candidate、confidence、pricing_allowed與support/conflict/missing evidence摘要。
- 新增環境參數：`FLIPRADAR_ENABLE_MULTIMODAL_VERIFIER`、`FLIPRADAR_VERIFIER_DIRECT_CONFIRM_THRESHOLD`，讓MVP可在不改code的情況下調整高信心直通routing。

## 2026-07-13 — Abstract multimodal verifier provider

- 使用者要求以抽象`FLIPRADAR_VERIFIER_PROVIDER`方式加入AI；新增provider selector，支援`deterministic`與`openai`，未知provider或缺少`OPENAI_API_KEY`時安全fallback到deterministic verifier。
- 新增`OpenAICandidateVerifier`，透過既有`CandidateVerificationPort`接入LangGraph；Graph不依賴OpenAI SDK或特定provider，後續可新增Gemini/local verifier而不改graph流程。
- OpenAI verifier使用Responses API的`input_text`＋base64 `input_image`請求形態；prompt明確要求只在Lens候選中選擇、不可發明第四個車名、證據不足時回`ambiguous`，並回傳嚴格JSON映射到`CandidateVerificationResult`。
- 新增環境參數：`OPENAI_API_KEY`、`FLIPRADAR_VERIFIER_PROVIDER`、`FLIPRADAR_OPENAI_VERIFIER_MODEL`、`FLIPRADAR_OPENAI_VERIFIER_TIMEOUT_SECONDS`。

## 2026-07-14 — Reliability PRD Phase 1: non-blocking verifier

- 讀取`docs/prd-flipradar-reliability-product-improvement.md`後，優先落地Phase 1中最影響直播體驗的規則：Verifier不得阻塞首次價格結果，低信心候選仍可先查價並產生Fast Estimate。
- LangGraph主流程由`recognize → verify → comps → valuation`改為`recognize → comps → valuation → optional verify`；Fast Estimate會先於verifier完成出現，讓Extension可先呈現可用估值。
- Verifier failure或`pricing_allowed=false`不再把已產生的valuation改成degraded；系統保留Fast Estimate並新增warning，說明exact version未驗證。
- 若後段verifier選到非Top-1候選，暫不自動重排候選或改估值，避免UI顯示A商品但價格其實來自B商品；後續需依PRD補上material identity changed時的repricing policy。
- 驗證：Agent full unittest 167 PASS；Extension Vitest `main.test.ts` 38 PASS；Extension typecheck PASS；Extension production build PASS。

## 2026-07-14 — Verification progress semantics

- Contract新增`verification_pending` progress state，語義為Fast Estimate已可使用，但exact version verifier正在非阻塞執行；`verified`則成為成功terminal state之一。
- LangGraph對需要驗證的低／中信心候選改為`recognized → fast_priced → verification_pending → verified`；高信心直通候選仍保持`recognized → fast_priced → completed`。
- Extension polling不再於`verification_pending`停止，會持續等到`verified`或其他terminal state；UI文案顯示`Fast estimate ready · checking exact version`，避免使用者誤以為估值還不可用。
- 驗證：Contract drift check PASS；Agent full unittest 167 PASS；Extension Vitest `main.test.ts` 40 PASS；Extension typecheck PASS；Extension production build PASS。

## 2026-07-14 — Verified-candidate repricing

- Contract新增`repricing` progress state；當verifier明確confirmed且選中非Top-1有效候選時，Fast Estimate保留，workflow進入`repricing`並用verified candidate重新查價與估值。
- Repricing採保守替換策略：repriced evidence先存在暫存state，只有`calculate_repriced_valuation`成功後才替換正式`evidence`與`valuation`；若repricing provider或valuation失敗，保留原Fast Estimate並加warning，不讓scan degraded。
- Extension新增`Verified candidate · repricing`狀態文案，polling會穿過`verification_pending`與`repricing`直到`verified`。
- 驗證：Contract drift check PASS；Agent full unittest 167 PASS；Extension Vitest `main.test.ts` 41 PASS；Extension typecheck PASS；Extension production build PASS。

## 2026-07-14 — Requested/effective provider diagnostics

- WorkflowDiagnostics新增provider selection欄位：requested/effective recognition provider、requested/effective price provider、requested/effective verifier provider與verifier fallback reason。
- Verifier selector不再silent fallback：當`FLIPRADAR_VERIFIER_PROVIDER=openai`但`OPENAI_API_KEY`缺失時，仍安全使用deterministic verifier，但API/UI會顯示fallback reason；未知verifier provider也會記錄fallback原因。
- 修正sync scan route未傳入app factory verifier的問題；sync與async現在共用同一個verifier instance、routing config與provider_selection metadata，降低PRD指出的sync/async行為分裂風險。
- Extension `AI / Workflow`小節新增provider requested/effective與fallback顯示，方便使用者直接確認是否真的用到OpenAI verifier或已 fallback。
- 驗證：Contract drift check PASS；Agent full unittest 168 PASS；Extension Vitest `main.test.ts` 41 PASS；Extension typecheck PASS；Extension production build PASS。

## 2026-07-14 — Unified ScanService first slice

- 新增`services/agent/src/flipradar_agent/scan_service.py`，把sync/async共用的progress store、job store、captured snapshot、graph invocation與progress persistence收斂到`ScanService`。
- `app.py` route現在主要負責HTTP validation與background task wiring；sync與async正常scan都透過`ScanService.run_scan()`，共用recognition、verifier、routing config、comps與provider_selection。
- `ScanService.capture()`會建立包含provider selection metadata的captured progress snapshot，讓`captured`階段也能看到requested/effective provider狀態。
- SQLite job final states新增`verified`，避免non-blocking verifier成功終態未被標記完成。
- Late sold refresh暫時仍保留在`app.py` helper，作為下一步抽取目標，避免一次性搬移過多狀態邏輯。
- 驗證：Contract drift check PASS；Agent full unittest 168 PASS；Extension Vitest `main.test.ts` 41 PASS；Extension typecheck PASS；Extension production build PASS。

## 2026-07-14 — ScanService owns late sold refresh

- 將late sold refresh orchestration從`app.py`搬入`ScanService.refresh_late_sold()`，包含sold provider retrieval、active fast estimate fallback、sold valuation upgrade、cache warning、diagnostics更新與job persistence。
- `app.py`不再保留`_refresh_late_sold_progress`、late-sold diagnostics、merge evidence與comp error helper；route只在background task中呼叫`scan_service.refresh_late_sold(...)`。
- Late sold refresh tests改為透過`ScanService`驗證，避免測試依賴app route private helper；保留既有行為：sold成功升級為completed，cache/stale warning仍會顯示。
- 驗證：Contract drift check PASS；Agent full unittest 168 PASS；Extension Vitest `main.test.ts` 41 PASS；Extension typecheck PASS；Extension production build PASS。

## 2026-07-14 — Sync/async fixture parity test

- 新增`test_sync_and_async_fixture_scans_have_parity`，以同一fixture frame、同一app config分別呼叫`POST /api/v1/scans`與`POST /api/v1/scans/async`，再比較final candidates、evidence、valuation、warnings、candidate verification、diagnostics與timing stage序列。
- Parity test使用不同scan_id避免job/progress store collision，但保證輸入frame與provider配置一致；這保護PRD Phase 1要求的sync/async final result一致性。
- 目前測試覆蓋fixture穩定路徑；後續可擴充live active+late sold與verifier repricing parity。
- 驗證：Agent full unittest 169 PASS；Contract drift check PASS；Extension Vitest `main.test.ts` 41 PASS；Extension typecheck PASS；Extension production build PASS。

## 2026-07-14 — Sync/async verifier repricing parity test

- `create_app()`新增可選`verifier_adapter`注入點，production預設仍從`FLIPRADAR_VERIFIER_PROVIDER`與環境變數選擇verifier；測試可用deterministic adapter覆蓋低信心與repricing分支。
- 新增`test_sync_and_async_repricing_scans_have_parity`，模擬live recognition先以Candidate A產生Fast Estimate，後段verifier confirmed Candidate B，再進入`repricing → verified`。
- 測試比較sync與async final snapshot的candidate排序、sold evidence、valuation、warnings、candidate verification、provider diagnostics與timing stage序列，確保ScanService重構後兩條API路徑在AI verifier/repricing分支一致。
- 驗證：Agent full unittest 170 PASS；Contract drift check PASS；Contracts typecheck PASS；Extension Vitest `main.test.ts` 41 PASS；Extension typecheck PASS；Extension production build PASS。

## 2026-07-14 — Active fast snapshot / late sold refresh parity

- 新增`test_sync_active_result_matches_async_fast_snapshot_before_late_sold_refresh`，覆蓋live active provider先出Fast Estimate、async背景再執行late sold refresh的實際使用路徑。
- 測試以fake Serper active provider與fake Apify sold provider避免外部API；sync route回傳active-only結果，async route在sold provider被呼叫前從SQLite job store捕捉`fast_priced` snapshot。
- 驗證sync active result與async fast snapshot的candidates、active evidence、valuation、warnings、provider diagnostics核心欄位與timing stage一致；cache state則明確允許sync為`miss`、async為`fresh_hit`，符合SQLite comp cache行為。
- Async final progress仍會升級為`sold_transaction` valuation，並保留active與sold evidence，確保「先快出active proxy，再補sold market value」的UX路徑被測試鎖住。
- 驗證：Agent full unittest 171 PASS；Contract drift check PASS；Contracts typecheck PASS；Contracts Node test PASS；Extension Vitest `main.test.ts` 41 PASS；Extension typecheck PASS；Extension production build PASS。

## 2026-07-14 — UI sold-upgrade clarity for active-fast flow

- Extension dashboard在sold valuation與active evidence同時存在時，狀態文案改為`Sold verified · upgraded from active estimate`，Sold card badge改為`Sold verified`，並在sold details加入「Updated from active asking proxy to sold market value」。
- Evidence provenance在active-fast後補sold的情境改為明確說明「sold market value upgraded from earlier active asking estimate」，避免使用者把active asking price與sold market value混為同一種價格。
- 修正history max bid選擇邏輯：當sold evidence已available時，history優先顯示sold `Final max bid`；只有sold不可用時才使用active approximate max bid，避免late sold升級後history仍顯示active proxy價格。
- 補強extension test，鎖住active evidence保留、sold upgrade文案、dashboard provenance與history sold max bid優先順序。
- 驗證：Agent full unittest 171 PASS；Contract drift check PASS；Contracts typecheck PASS；Contracts Node test PASS；Extension Vitest `main.test.ts` 41 PASS；Extension typecheck PASS；Extension production build PASS。

## 2026-07-18 — Frontend active-listings redesign

- 依`flipradar-frontend-spec.md`重構Chrome extension injected panel：固定392px overlay、indigo/violet品牌色、semantic status colors、Inter字體設定與完整頁高版面。
- Scan tab改為Active-first決策支援介面：product match gauge、Active listings hero price、低信心banner、ID match/Sold comps meters、Sold range/Reference confidence stats與單一Diagnostic details accordion。
- Header system status pill改為`idle/live/degraded`，與單次scan的match confidence及sold availability解耦；Sold comps unavailable不再阻塞Active listings price的呈現。
- History tab改為緊湊row：32px thumbnail/icon chip、商品名稱、時間、asking price與match% badge；history語意由舊的max bid改為active asking price，符合「最大數字不代表建議出價」的產品要求。
- 驗證：Extension Vitest `main.test.ts` 41 PASS；Extension typecheck PASS；Extension production build PASS。

## 2026-07-18 — Scan Panel PRD v7 optimization

- 依`/Users/yuchen/Downloads/flipradar-prd.md`將Scan tab從v5 gauge/accordion版推進到v7產品流：大圖視覺確認、Active-first price area、visible notices與support-only diagnostics copy。
- Capture流程新增session-local frame preview object URL；每次frame capture成功後以本地blob URL顯示136px商品/畫面確認圖，並提供lightbox讓使用者放大比較直播商品。
- Pricing display改為：無sold資料時單一Active listings price；有sold資料時Active listings與Sold (30d)左右split顯示，避免把active asking與sold transaction混淆。
- 低信心與sold verification failed改為always-visible notices，移除primary flow中的diagnostic accordion；footer新增低調`Copy diagnostic info for support`，複製structured debug JSON。
- History thumbnail優先使用本次captured frame preview，其次才 fallback 到provider thumbnail；history仍維持asking price與match badge，不顯示任何bid建議。
- 驗證：Extension Vitest `main.test.ts` 41 PASS；Extension typecheck PASS；Extension production build PASS。

## 2026-07-19 — MVP platform verification gate

- 完成`specs/mvp-platform-foundation/mvp-brief.md` Tasks 16–18：sold relevance fixture已升級為可重跑eval target，本地驗證流程與live provider smoke策略已文件化。
- Root script新增`pnpm agent:eval:sold-relevance`，用`services/agent/tests/fixtures/sold_comp_relevance_v2.hotwheels_regression.jsonl`驗證Hot Wheels sold evidence relevance，避免不相關sold listing污染估值。
- 新增`docs/runbooks/local-verification.md`，明確列出contract drift、agent tests、extension typecheck、extension Vitest與sold relevance eval的本地命令。
- 新增`docs/runbooks/live-provider-smoke.md`，把Serper Lens、Serper Shopping與Apify sold listing live smoke定義為手動/可選，避免API成本、限流與市場資料波動進入required CI。
- 新增`docs/evidence/platform-foundation-verification.md`作為MVP foundation驗證證據索引。

## 2026-07-20 — AI identity layer first slice

- 新增`specs/ai-identity-layer/`，定義AI身份層的Lean requirements/design/tasks：normalize noisy Lens titles、保持pricing non-blocking、只解釋風險不接管估值公式、保留provider abstraction。
- 新增`services/agent/src/flipradar_agent/identity.py`，提供`IdentityNormalizerPort`、deterministic identity normalizer、`RiskExplainerPort`與deterministic risk explainer；目前不新增外部API call，作為未來OpenAI/多模態provider接入點。
- `canonical_comp_keyword()`改為透過identity normalizer產生pricing keyword，因此Serper Shopping active與Apify sold provider會共用同一個正規化入口。
- `WorkflowDiagnostics`新增`identity_normalizer_provider`、`normalized_identity`、`risk_explanation`，Extension support diagnostics會顯示實際normalized identity與風險說明。
- 新增`services/agent/tests/test_identity.py`與`docs/ai-identity-layer-checklist.md`、`docs/evidence/ai-identity-layer-verification.md`。
- 驗證：Contract generation PASS；Contract drift check PASS；Agent focused tests 72 PASS；Agent full unittest 184 PASS；Extension typecheck PASS；Extension Vitest `main.test.ts` 42 PASS；Sold relevance eval PASS。

## 2026-07-20 — Identity normalization eval gate

- 新增`services/agent/src/flipradar_agent/identity_normalization_eval.py`，把`raw Lens/page title → expected pricing keyword`升級為可重跑eval target。
- 新增`services/agent/tests/fixtures/identity_normalization.hotwheels.jsonl`，覆蓋eBay suffix、Hot Wheels Honda Civic Type R、Ferrari F40、Treasure Hunt Mustang、Custom '62 Chevy與Fandom page title等MVP高風險案例。
- Root script新增`pnpm agent:eval:identity-normalization`，未來接入OpenAI/多模態identity provider前可先和deterministic normalizer比較。
- Eval首次暴露`Diecast Car`未被清理的問題；最終採用`diecast car`片語清理，而非全域刪除`car`單字，避免誤傷`Synthetic Demo Car`等合理標題。
- 驗證：Identity normalization eval 6/6 exact match PASS；Agent full unittest 186 PASS；Extension typecheck PASS；Extension Vitest `main.test.ts` 42 PASS；Contract drift check PASS；Sold relevance eval PASS。

## 2026-07-20 — Model-backed identity provider seam

- 新增`OpenAIIdentityNormalizer`，作為OpenAI-compatible identity provider seam；它只輸出`normalized_identity`與`pricing_keyword`，不查價、不估值、不接管max-bid arithmetic。
- 新增`FLIPRADAR_IDENTITY_PROVIDER=deterministic|openai`、`FLIPRADAR_OPENAI_IDENTITY_MODEL`與`FLIPRADAR_OPENAI_IDENTITY_TIMEOUT_SECONDS`；若設定`openai`但`OPENAI_API_KEY`缺失，安全fallback到deterministic normalizer。
- `create_app()`、`ScanService`與LangGraph workflow新增`identity_normalizer`注入點，sync/async/captured diagnostics都能顯示requested/effective identity provider與fallback reason。
- Extension support diagnostics新增Identity provider requested/effective與fallback顯示，方便確認實際是否啟用AI identity seam。
- 補強mock HTTP/unit tests與app fallback tests，確保目前沒有OpenAI key也可完整執行。
- 驗證：Agent full unittest 190 PASS；Extension typecheck PASS；Extension Vitest `main.test.ts` 42 PASS；Contract drift check PASS；Identity normalization eval 6/6 PASS；Sold relevance eval PASS。

## 2026-07-21 — LangGraph normalize_identity node

- 將identity normalization從diagnostics/helper提升為LangGraph顯式node：`recognize_item → normalize_identity → retrieve_comps → calculate_valuation`。
- Contract `StageTiming.stage`新增`normalize_identity`，讓debug/timing與履歷架構圖都能看到AI identity layer的實際運行位置。
- `retrieve_comps`與late sold refresh現在都使用normalized pricing keyword建立`CompQuery`，確保active/sold查價路徑一致。
- 若identity provider runtime失敗，workflow會記錄`normalize_identity` error timing，fallback到deterministic normalizer並繼續pricing，不讓AI provider阻塞MVP估值。
- 驗證：App focused tests 44 PASS；Agent full unittest 190 PASS；Extension typecheck PASS；Extension Vitest `main.test.ts` 42 PASS；Contract drift check PASS；Identity normalization eval 6/6 PASS；Sold relevance eval PASS。

## 2026-07-21 — LangGraph verify_evidence_relevance node

- 新增`services/agent/src/flipradar_agent/evidence_relevance.py`，提供`EvidenceRelevanceVerifierPort`與deterministic verifier；目前拒絕低identity match與lot/set/multipack/pick-list等不適合單品估值的marketplace listing form。
- LangGraph workflow新增`verify_evidence_relevance` node，執行位置為`retrieve_comps → verify_evidence_relevance → calculate_valuation`；valuation只接收accepted evidence。
- Contract `StageTiming.stage`新增`verify_evidence_relevance`，`WorkflowDiagnostics`新增evidence relevance provider、raw/accepted/rejected counts與rejection reasons。
- Extension support diagnostics顯示Evidence relevance gate，方便複製log時確認價格evidence在進入valuation前是否被過濾。
- Verifier runtime失敗時會記錄error timing並pass-through provider evidence，避免非核心AI gate阻塞MVP估值。
- 驗證：Evidence relevance focused tests 46 PASS；Agent full unittest 192 PASS；Extension typecheck PASS；Extension Vitest `main.test.ts` 42 PASS；Contract drift check PASS；Identity normalization eval 6/6 PASS；Sold relevance eval PASS。

## 2026-07-21 — Evidence relevance eval gate

- 新增`services/agent/src/flipradar_agent/evidence_relevance_eval.py`，將`normalized_identity + source_title + identity_match → expected_accepted`變成可重跑eval target。
- 新增`services/agent/tests/fixtures/evidence_relevance.hotwheels.jsonl`，覆蓋Honda Civic active positive、lot、pick-your、Ferrari F40 low match、Mustang sold positive與set identity允許set listing等案例。
- Root script新增`pnpm agent:eval:evidence-relevance`，作為未來model-backed evidence verifier的比較基準。
- 新增`services/agent/tests/test_evidence_relevance_eval.py`，鎖住fixture品質與duplicate case id防呆。
- 驗證：Evidence relevance eval 6/6 PASS；evidence relevance focused tests 4 PASS；Agent full unittest 194 PASS；Extension typecheck PASS；Extension Vitest `main.test.ts` 42 PASS；Contract drift check PASS；Identity normalization eval 6/6 PASS；Sold relevance eval PASS。

## 2026-07-21 — Model-backed evidence verifier seam

- 新增`OpenAIEvidenceRelevanceVerifier`，作為OpenAI-compatible evidence verifier seam；它只回傳每筆evidence accepted/rejected與rejection reasons，不輸出價格、不估值、不接管max-bid arithmetic。
- 新增`FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER=deterministic|openai`、`FLIPRADAR_OPENAI_EVIDENCE_MODEL`與`FLIPRADAR_OPENAI_EVIDENCE_TIMEOUT_SECONDS`；若設定`openai`但`OPENAI_API_KEY`缺失，安全fallback到deterministic evidence verifier。
- `create_app()`、`ScanService`與LangGraph workflow新增`evidence_verifier`注入點；captured/final diagnostics會顯示requested/effective evidence verifier與fallback reason。
- Extension support diagnostics新增Evidence verifier requested/effective與fallback顯示。
- 補強mock HTTP/unit tests與app fallback tests，確保目前沒有OpenAI key也可完整執行。
- 驗證：Focused backend tests 52 PASS；Agent full unittest 198 PASS；Extension typecheck PASS；Extension Vitest `main.test.ts` 42 PASS；Contract drift check PASS；Identity normalization eval 6/6 PASS；Evidence relevance eval 6/6 PASS；Sold relevance eval PASS。

## 2026-07-21 — AI agent workflow architecture documentation

- 新增`docs/ai-agent-workflow-architecture.md`，把Chrome manual scan、Serper Lens recognition、LangGraph `normalize_identity`、active/sold evidence retrieval、`verify_evidence_relevance`、deterministic valuation與UI decision-support輸出整理成可展示的架構圖。
- 明確記錄AI邊界：AI/model-ready層負責identity normalization、evidence relevance、candidate verification與risk explanation；估值公式、final max bid與「永不自動出價/下單」政策仍由deterministic層控制。
- 文件補上`FLIPRADAR_IDENTITY_PROVIDER`、`FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER`與`FLIPRADAR_VERIFIER_PROVIDER`的provider seam/fallback說明，以及面試可用的resume talking points。
- 更新`docs/ai-identity-layer-checklist.md`、`specs/ai-identity-layer/tasks.md`與`docs/evidence/ai-identity-layer-verification.md`，將Task 11標記完成。
- 驗證：documentation-only update；沿用上一輪已記錄的Agent full unittest 198 PASS、Extension Vitest 42 PASS、Extension typecheck PASS、Contract drift PASS、Identity normalization eval 6/6 PASS、Evidence relevance eval 6/6 PASS與Sold relevance eval PASS。

## 2026-07-21 — AI identity layer runtime fixture trace

- 依`docs/ai-agent-workflow-architecture.md`的下一步，使用`demo-confirmed.fixture`執行本地`run_fixture_scan`，不呼叫外部Serper/Apify API。
- Runtime timings確認LangGraph路徑為`recognize_item → normalize_identity → retrieve_comps → verify_evidence_relevance → calculate_valuation`，五個stage皆為`success`。
- Diagnostics確認`normalized_identity=synthetic demo car`、`selected_pricing_keyword=synthetic demo car`、`evidence_raw_count=3`、`evidence_accepted_count=3`、`evidence_rejected_count=0`、`price_source=sold_transaction`。
- Fixture valuation確認sold interval `$35.00–$45.00`、center `$40.00`、sample count `3`、max bid `$10.83`、overall confidence `0.818`。
- 補充`docs/evidence/ai-identity-layer-verification.md`與`docs/ai-identity-layer-checklist.md`；fixture path為in-process synthetic run，因此stage duration為`0ms`屬預期，這筆證據驗證runtime ordering與diagnostics wiring，不代表live API latency。

## 2026-07-21 — Live provider smoke capture protocol

- 更新`docs/runbooks/live-provider-smoke.md`，將原本的optional manual smoke checklist升級為可重複執行的capture protocol。
- 新增`docs/evidence/live-provider-smoke-capture-template.md`，用於記錄真實scan的sanitized provider configuration、selected candidate、normalized identity、pricing keyword、evidence counts、stage timings、UX觀察與PASS/WARN/FAIL verdict。
- 明確規定live smoke不是required CI benchmark，而是portfolio/demo trace：fixture tests證明deterministic correctness與eval gates；live smoke證明provider wiring、latency visibility、active-first UX與graceful degradation。
- 安全約束：template與runbook要求移除API keys、session tokens、raw image/base64 payloads、私人username/order data，以及可能暴露私人資料的完整frame URL。
- 下一步：由使用者執行一次真實extension scan，複製sanitized diagnostics到dated evidence note，再根據結果建立recognition/query/sold/performance/frontend後續任務。

## 2026-07-21 — Public-image live provider-chain smoke

- 新增`.gitignore`的`.tmp/`規則，避免本地smoke腳本與provider debug payload被誤提交。
- 使用公開marketplace圖片URL執行一次受控provider-chain smoke：`Serper Lens → deterministic normalize_identity → Serper Shopping active + Apify sold → deterministic evidence relevance → deterministic valuation`。
- 產出`docs/evidence/live-provider-smoke-2026-07-21-public-image.md`，僅保存sanitized摘要，不保存API key、session token、raw image payload、provider payload或完整圖片URL。
- 結果為`WARN`：provider chain完整跑通且active/sold都無error；總耗時約`20.5s`，其中`recognize_item≈2.5s`、`retrieve_comps≈18.0s`，provider debug顯示Serper Shopping約`0.9s`、Apify sold約`17.1s`。
- 這次public image被Serper Lens識別為`DC Multiverse McFarlane Toys`而非Hot Wheels，因此只能作為provider wiring/latency trace，不能作為目標Hot Wheels product-quality evidence。
- 下一步：執行真正Chrome extension capture-path scan，使用可見carded Hot Wheels frame，比較extension capture timings與public-URL provider-chain timings。

## 2026-07-21 — Active listing price inflation guardrails

- 根據`debug-captures/serper`最新log確認active listing偏高主因：Serper Lens titles包含具體`Mazda Cosmo Sport`/`1995 Mazda RX7`，但候選被壓縮成`Hot Wheels 2020/2022 Car Culture`系列級identity，導致Serper Shopping查詢整個系列並抓到box set、factory set、case pack、diorama與multi-item listings。
- Recognition ranking新增Hot Wheels casting specificity：對包含具體casting/車型信號的title加權，對只有`Hot Wheels + Car Culture/Premium/Japan Historics/Ronin Run`等系列級但缺少casting的title降權，避免pricing keyword退化成過寬系列 query。
- Evidence relevance擴充listing form filter：拒絕`box set`、`boxed set`、`factory set`、`case pack`、`case of`、`diorama set`、`5 piece set`、`bundle`、`collection`、`assortment`、`multi-pack`與`mix N`等不適合單台carded車估值的active/sold evidence。
- 新增log-derived regression tests：Mazda Cosmo/RX7 Serper payload不應選成`Hot Wheels YYYY Car Culture`；RX7 active listing中的box/case/5-piece set不應進入valuation evidence。
- 更新`services/agent/tests/fixtures/evidence_relevance.hotwheels.jsonl`，sample count從6增至8，加入active box-set/diorama與case-pack負例。
- 驗證：Focused recognition/evidence tests 38 PASS；Evidence relevance eval 8 samples PASS，FP/FN=0/0；Agent full unittest 201 PASS。

## 2026-07-21 — Mini Truck pricing-anchor preservation

- 根據最新log確認第二層問題：`Hot Wheels Mini Truck #697 HW '98 Low 'N Cool Series 1/4...` 類 Lens title 會被 Fandom canonical title 壓成較短的`Hot Wheels Mini Truck`，導致 pricing keyword 過寬並混入 Monster Trucks、10-pack、RLC Chevy 454 SS 等 active listing。
- 調整`HotWheelsFandomVerifier` canonical merge：當原始 Lens title 含有年份、2/3/4位編號、系列 phrase、分數序號等 pricing anchors，而 Fandom canonical title 缺少這些資訊時，保留原始 display name 作為定價 identity，並把 Fandom canonical title 放進 aliases。
- 補強 deterministic identity normalizer regression，確認`#697`、`'98`、`Low N Cool`等 token 不會在 pricing keyword 中被移除。
- 新增 recognition regression：當 Fandom 只回`Mini Truck`時，Serper adapter 不應把具體`1998 Low N Cool Mini Truck` title 壓短成`Hot Wheels Mini Truck`。
- 驗證：Focused recognition/identity tests 39 PASS；Agent full unittest 203 PASS。

## 2026-07-22 — Listing image as scan primary visual

- Contract `PriceEvidence`新增optional `image_url`，讓active/sold evidence可以攜帶provider listing product image。
- Serper Shopping active adapter保留`imageUrl`作為accepted active evidence image；Apify memo23 sold adapter保留`image`作為accepted sold evidence image，仍不保存provider product/listing link。
- Extension dashboard主圖來源調整為`active listing image → sold listing image → recognition thumbnail → captured frame fallback`，並在candidate chips顯示圖片來源，避免scan後主圖仍顯示無法代表商品的直播截圖。
- Lightbox文字從captured-frame導向改成matched-product-image導向，提醒使用者仍需和直播商品人工比對。
- 驗證：Contract drift check PASS；Agent focused shopping/apify tests 38 PASS；Extension typecheck PASS；Extension Vitest `main.test.ts` 42 PASS。Agent full unittest在本機Python環境缺`langgraph`時停止於`test_app` import，與本次image_url改動無關。

## 2026-07-28 — Active asking extreme-price evidence guardrail

- 根據最新`debug-captures/serper`紀錄確認：active provider通常約`0.7–1.6s`返回，價格偏高主因不是API速度，而是普通單台Hot Wheels active listing中混入`$50+`甚至`$320`等非合理mainline asking。
- 在deterministic evidence relevance verifier新增active-only guardrail：若證據是active asking、價格超過`$100`、且identity/title未明確包含`Super Treasure Hunt`、`Treasure Hunt`、`RLC`、`chase`、`convention`等高價variant訊號，則拒絕進入valuation evidence，原因為`active_asking_extreme_for_non_rare_identity`。
- 保留稀有款例外：STH/RLC/chase等高價variant仍可通過，不把高價本身視為錯誤。
- 更新`evidence_relevance.hotwheels.jsonl`，加入Kowloon’d Hypervan `$320.90`負例與Cadillac Cien Super Treasure Hunt `$149.00`正例，讓未來deterministic或AI-backed verifier都能用同一eval追蹤。

## 2026-07-29 — Soft high-price active evidence handling

- 根據使用者回饋調整上一版過硬的`$100` guardrail：Hot Wheels高價不只來自STH/RLC/chase，也可能來自Godzilla Premium、熱門casting、IP授權、短期炒作或稀缺series。
- `EvidenceDecision` contract新增optional `risk_flags`，將「hard reject」與「accepted with warning」分離，避免高價但合理的active evidence被直接移除。
- Evidence relevance改為peer-context aware：單筆`$100+` active asking不再因絕對價格被拒絕；只有同批active evidence中存在足夠價格peer、該listing明顯超過`max($100, peer median × 4)`、且title/identity沒有高價支持訊號時，才拒絕為`active_asking_relative_outlier_without_support`。
- 高價支持訊號擴充為rarity + premium/collector series + 少量熱門casting/IP seed，例如`premium`、`car culture`、`team transport`、`godzilla`、`nissan skyline/R34`、`supra`、`RX-7`、`Datsun 510`、`Honda Civic`、`83 Chevy`、`Custom 62 Chevy`、`Ferrari F40`、`RWB`、`Liberty Walk`。
- Extension evidence checks會顯示accepted-with-warning evidence，讓使用者知道某筆高價active asking被保留但需要人工驗證。
- 驗證：Contract drift check PASS；Agent full unittest 213 PASS；Evidence relevance eval 10 samples PASS，precision/recall/F1 = 1.0；Extension typecheck PASS；Extension Vitest `main.test.ts` 43 PASS；`git diff --check` PASS。

## 2026-07-29 — Evidence relevance dataset expansion planning

- 對照`docs/FlipRadar_Production_Oriented_Portfolio_PRD.md` Requirement 3，確認目前evidence relevance pipeline架構已落地，但eval dataset只有10筆，距離PRD要求的至少100筆真實noisy provider fixtures仍有明確缺口。
- 決策：下一個Lean Industrial slice優先做`evidence-relevance-dataset-expansion`，而不是先擴更多provider或改valuation公式；理由是目前最大產品風險是錯誤比較物污染估值，dataset/eval能直接提升AI quality與可面試說明性。
- 新增`specs/evidence-relevance-dataset-expansion/{requirements,design,tasks}.md`，將工作拆為eval schema擴充、reason/risk metrics、分批導入provider-derived fixtures、100-row composition gate、package script與evidence documentation。
- 邊界：本輪是G1*規劃產物，不宣稱100筆dataset已完成；live provider smoke仍保留為手動證據，不變成required CI。

## 2026-07-29 — Evidence relevance eval reason/risk metrics

- 完成`specs/evidence-relevance-dataset-expansion/tasks.md` Task 1–2：`EvidenceRelevanceCase`新增`expected_rejection_reasons`與`expected_risk_flags`，並保留unknown-field、duplicate-case與accept/reject語義防呆。
- Evidence relevance eval report新增`rejection_reasons`與`risk_flags`兩組reason-level report，包含applicable count、exact match rate、mismatch case ids、missing labels與unexpected labels。
- Acceptance report新增`valuation_contamination_case_ids`，把「應拒絕但被接受」的case明確標出，對應PRD Requirement 3的valuation contamination trace。
- 現有10筆Hot Wheels fixture已補上rejection reason/risk flag期望；高價mainline no-peer case標為accepted-with-warning，STH高價case標為supported high active asking。
- 驗證：`test_evidence_relevance_eval` 6 PASS；evidence relevance eval 10 samples PASS，acceptance precision/recall/F1 = 1.0，reason exact match rate = 1.0，risk flag exact match rate = 1.0，valuation contamination cases = 0。

## 2026-07-29 — First provider-derived evidence relevance batch

- 完成`specs/evidence-relevance-dataset-expansion/tasks.md` Task 3：從既有sanitized `debug-captures/serper` logs加入20筆provider-derived noisy fixture rows，dataset從10筆擴至30筆。
- 新增資料覆蓋Serper Shopping active與Apify sold timing中的Nissan Skyline、Honda CR-X、Qombee、Ford Mustang、Custom '62 Chevy、Lancer Evolution、Car Culture、Rockster、Mini Truck與Haulers examples。
- 第一輪eval暴露出`HOT WHEELS Premium Car Culture WILD TERRAIN 1 - 5 Full Set...`未被listing form regex拒絕，造成1筆`valuation_contamination_case_ids`；已將`full set`加入deterministic marketplace form hard reject並補focused unit test。
- 驗證：Evidence relevance eval 30 samples PASS，acceptance precision/recall/F1 = 1.0，reason exact match rate = 1.0，risk flag exact match rate = 1.0，valuation contamination cases = 0。

## 2026-07-29 — Second provider-derived evidence relevance batch

- 完成`specs/evidence-relevance-dataset-expansion/tasks.md` Task 4：從既有`debug-captures/serper/provider-payloads.ndjson`抽取第二批20筆provider-derived noisy fixture rows，dataset從30筆擴至50筆。
- 新增資料重點覆蓋Serper Shopping active中的Honda CR-X、Nissan Skyline、Mini Truck、Haulers與Kowloon'd Hypervan examples，包含wrong casting、wrong variant、bulk lot、case/box set、10-pack、英文數字多件組與high active asking supported identity cases。
- Eval第一輪暴露`Two Hot Wheels Haulers Telephone Maintenance Bucket Trucks`未被listing form regex拒絕，造成1筆`valuation_contamination_case_ids`；已將英文數字多件組與雙位數pack pattern補入deterministic marketplace form hard reject並補focused unit test。
- 驗證：Evidence relevance eval 50 samples PASS，acceptance precision/recall/F1 = 1.0，reason exact match rate = 1.0，risk flag exact match rate = 1.0，valuation contamination cases = 0。

## 2026-07-29 — High-price evidence relevance coverage

- 完成`specs/evidence-relevance-dataset-expansion/tasks.md` Task 5：新增10筆high-price supported accepted-with-warning examples與10筆high-price unsupported relative-outlier reject examples，dataset從50筆擴至70筆。
- 決策：高價不再由generic `premium` 一詞直接支持；高價active asking必須有更具體訊號（例如RLC、STH、Godzilla、Convention、Elite 64、Team Transport、Datsun 510、Skyline、Supra、Custom '62 Chevy、'83 Chevy等）或通過peer context，否則若相對同批active peers極端偏高則拒絕進估值。
- Eval schema新增`peer_amounts`，讓fixture可以模擬同一批active listing中的相對價格脈絡；這比單筆row硬判斷relative outlier更貼近實際valuation pipeline。
- 驗證：Evidence relevance eval 70 samples PASS，acceptance precision/recall/F1 = 1.0，reason exact match rate = 1.0，risk flag exact match rate = 1.0，valuation contamination cases = 0。

## 2026-07-29 — High-price policy before 100-row gate

- 決策：不建立完整Hot Wheels高價keyword catalog。原因是Hot Wheels價格會隨社群熱度、短期缺貨、casting流行度與隱性variant快速變動，硬編完整關鍵字表會很快過期。
- Policy回寫`specs/evidence-relevance-dataset-expansion/design.md`：static high-price signals只作為positive support；沒有訊號不代表價格必然錯；真正的deterministic安全閘門是peer distribution relative-outlier filtering。
- 產品路徑決策：Fast estimate不得等待AI verifier；AI verifier未來只在高價、低信心、active/sold衝突或variant不明確時做conditional async refinement。
- 下一步：執行Task 6，將fixture dataset擴至100 rows並加入composition checks，避免後續只追總筆數而忽略active/sold、accepted/rejected、high-price supported/unsupported與peer-context覆蓋。

## 2026-07-29 — 100-row evidence relevance composition gate

- 完成`specs/evidence-relevance-dataset-expansion/tasks.md` Task 6：fixture dataset從70筆擴至100筆，新增sold accepted、sold/active condition rejects、wrong casting rejects、gift/solid pack rejects、additional high-price supported/unsupported與peer-context rows。
- 新增deterministic listing-form guardrail：`loose`、`damaged`、`cracked blister`、`opened/open card`、`repainted`、`customized`、`wheel swap`、`parts only/for parts`會被視為不適合 clean carded valuation 的 marketplace form；同時保留`Custom '62 Chevy`這種casting名稱不被誤傷。
- Eval暴露`gift pack`與`solid pack`漏網、以及`Honda Civic`/`RX-7` broad casting過度支持高價；已補`gift pack`/`solid pack` hard reject，並移除broad `Honda Civic`與`RX-7`作為單獨high-price support signal。
- Composition gate新增最低覆蓋檢查：active >= 70、sold >= 25、accepted >= 40、rejected >= 50、sold accepted >= 15、marketplace-form rejects >= 30、low-match rejects >= 8、high-price supported >= 10、relative-outlier rejects >= 10、peer-context rows >= 10。

## 2026-07-29 — Evidence relevance eval package gate behavior

- 完成`specs/evidence-relevance-dataset-expansion/tasks.md` Task 7：root `package.json`已存在`agent:eval:evidence-relevance` script，並補強CLI quality gate行為。
- 決策：eval CLI不只印出report；若出現false positive、false negative、valuation contamination、rejection reason mismatch或risk flag mismatch，CLI會exit 1，讓package script可作為真正的local/CI-style gate。
- 新增`quality_gate_passed(report)`並補單元測試，確認正常100-row fixture會通過、reason/risk mismatch report會失敗。
- 驗證：`CI=true pnpm agent:eval:evidence-relevance` PASS。未帶`CI=true`時，pnpm runtime wrapper會在非TTY環境嘗試依賴狀態檢查並因`ERR_PNPM_ABORTED_REMOVE_MODULES_DIR_NO_TTY`中止；這不是evidence eval本身失敗。

## 2026-07-29 — Evidence relevance documentation refresh

- 完成`specs/evidence-relevance-dataset-expansion/tasks.md` Task 8：更新`docs/evidence/ai-identity-layer-verification.md`，記錄100-row evidence relevance dataset、composition gate、package eval script、測試結果與限制。
- 明確記錄live provider smoke仍為non-CI：Serper/Apify latency、quota、network與marketplace result drift皆屬外部不穩定因素；CI/local deterministic gate使用sanitized fixture rows。
- 文件同步高價政策：static signals是positive support、peer distribution是deterministic safety layer、AI verifier未來僅做conditional async refinement且不得阻塞fast estimate。

## 2026-07-29 — Conditional AI evidence verifier seam

- 啟動`specs/conditional-ai-evidence-refinement/` slice，建立requirements/design/tasks三件套，目標是讓AI evidence verifier成為risk-triggered refinement，而不是每次scan的同步依賴。
- 完成Task 1：新增`ConditionalEvidenceRelevanceVerifier`。它先跑deterministic baseline，只有accepted evidence帶risk flags時才呼叫delegate verifier；乾淨evidence不呼叫AI delegate，保留fast path。
- 完成Task 2：新增`FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER=conditional_openai` provider selection mode。有`OPENAI_API_KEY`時選擇conditional wrapper；缺key時回退deterministic並保留diagnostics fallback reason。
- 完成Task 3：更新`docs/evidence/ai-identity-layer-verification.md`，記錄這是走向async AI refinement的第一步；目前先建立separable policy seam，未把AI verifier放進背景job。
- 決策：暫不直接把OpenAI verifier放到每次scan同步主路徑。原因是目前產品目標仍是fast estimate優先，AI層應只處理高風險、高價、衝突或variant不明確情境。
- 完成Task 4驗證：`CI=true pnpm agent:eval:evidence-relevance` PASS、100-row evidence eval PASS、focused backend tests 64 tests OK、agent full suite 224 tests OK、`git diff --check` PASS。

## 2026-07-29 — Conditional AI evidence async runtime

- 完成`specs/conditional-ai-evidence-refinement/tasks.md` Task 5：把conditional evidence verifier接入async scan背景流程，而不是只停留在provider seam。
- Runtime決策：async fast estimate使用conditional verifier的deterministic baseline，避免AI delegate阻塞第一個可用估值；fast progress保存後，再由background refinement呼叫完整conditional verifier。
- 若refinement後evidence不變，progress可從`fast_priced`推進到`verified`並追加「fast estimate retained」warning；若evidence改變，系統會用deterministic `SoldFirstValuationPolicy`重算valuation，AI仍不輸出價格、profit或max bid。
- Diagnostics補強：refinement會更新`evidence_relevance_provider`、effective verifier provider、raw/accepted/rejected counts、rejection reasons與risk flags，方便下一輪log檢查。
- 驗證：focused backend tests 67 PASS；agent full suite 227 PASS；`CI=true pnpm agent:eval:evidence-relevance` PASS；100-row evidence eval precision/recall/F1 = 1.0，valuation contamination = 0。

## 2026-07-30 — Active listing image gallery MVP

- 根據實測回饋，確認單一截圖/單一preview不足以讓使用者判斷價格是否對到正確車型；特別是直播截圖常有上方空白，且Lens/Shopping title可能命中錯variant。
- 決策：先做UI層human-in-the-loop evidence review，不立即改後端pricing contract。Active listing evidence已有`image_url`、price、title與identity match，因此前端可直接渲染可滑動圖片列，讓使用者用圖片選擇最像直播商品的listing。
- 主圖展示策略調整：listing/preview圖片改用`object-fit: contain`，避免carded Hot Wheels直式圖被方形容器裁掉車身或卡面；選中active listing後，主圖切換為該listing image，並顯示`Selected listing $X`。
- 邊界：選中listing目前不覆寫系統估值，也不偽裝成market proxy；它是人工核對輔助。下一步若要讓選中listing重新計算active price，應新增明確的correction/reprice action與後端audit log。
- 驗證：Extension typecheck PASS；`CI=true pnpm --filter @flipradar/extension test` PASS，43 tests。

## 2026-07-30 — Scan panel preview and control placement correction

- 根據使用者回饋修正gallery MVP的互動邏輯：主圖預設必須保留使用者剛截取的scan frame；active listing image只在使用者明確點選gallery item後才覆蓋主圖，避免一開始就把原始觀察畫面換成provider結果。
- UI精簡：`Product identity` card先從主流程畫面移除；identity normalization資料仍保留在dashboard view model、diagnostics與copy payload中，用於debug和後續「edit & re-run pricing」能力，但不佔用MVP面板版面。
- UI精簡：`Evidence checks` card也從主流程畫面移除；rejected/accepted-with-warning evidence仍保留在dashboard view model與diagnostic copy payload中，避免面板被內部debug資訊佔滿。
- 操作位置調整：Scan button移到`Scan / History` tabs上方，使用者不用往下拉即可重新capture；minimized狀態會同步隱藏scan control。
- 驗證：Extension typecheck PASS；`CI=true pnpm --filter @flipradar/extension test` PASS，43 tests；`CI=true pnpm --filter @flipradar/extension build` PASS。

## 2026-07-31 — Experimental eBay HTML active provider

- 根據使用者提出的`Simple-Python-Scrapy-Scrapers/ebay-scrapy-scraper`方案，新增輕量版`EbayHtmlActiveListingsAdapter`作為實驗active listing provider；它借鑑該repo的eBay search HTML解析路徑，但不把Scrapy spider放進同步scan path，避免每次scan啟動爬蟲框架造成額外延遲。
- Provider切換方式：`FLIPRADAR_ACTIVE_PRICE_PROVIDER=ebay-html-active`。預設仍保留`serper-shopping`，因為目前MVP需要快速回應；eBay HTML provider先作為eBay-only comparison/fallback候選。
- 實測`hot wheels dodge viper`：本機直連eBay `/sch/i.html`在約0.17秒返回`403`，server為`AkamaiGHost`，body為eBay Error Page；這代表直接HTML scraping在目前環境會被eBay/Akamai阻擋，若要走此路線需要proxy/anti-bot層（該repo README亦建議ScrapeOps Proxy）。
- 決策：不直接用eBay HTML provider取代Serper active provider；下一步若要繼續此路線，應新增可配置proxy/ScrapeOps模式並與Serper做速度/成功率對照。

## 2026-07-31 — Additional GitHub eBay scraper smoke tests

- 測試`alexis-brosseau/Ebay-Scraper`：該repo README已標註不再維護，原因是不同國家eBay UI class變動；其active `Items`與sold `Average`皆使用`urllib`直連`/sch/i.html`並用BeautifulSoup解析HTML。
- 測試`DannyRivasDev/Ebay-Sold-Listings-Scraper`：該repo使用`requests`直連`/sch/i.html?LH_Sold=1&LH_Complete=1`，再用BeautifulSoup解析sold title、price、date、link。
- 實測`hot wheels dodge viper`：兩個repo的原始URL pattern在約68–119ms內被eBay/Akamai返回`403`；加常見browser headers後仍為`403`。sold URL會先導向`signin.ebay.com`，再被`AkamaiGHost`返回Error Page。
- 決策：這兩個repo不適合作為可直接導入的active/sold provider；它們可作為HTML selector參考，但真正可用仍需要proxy/browser/session/anti-bot層，且sold listing同步查價不應依賴這類直連HTML路徑。

## 2026-07-31 — Apify memo23 actor recovery smoke test

- 重新測試Apify `memo23/ebay-search-scraper-ppe`（eBay: Active & Sold Listings, Prices & Analytics (17 Markets)），確認先前`Bearer token expired/invalid`問題已恢復。
- Raw actor測試`hot wheels dodge viper`：`mode=active`成功，HTTP 201，21 listing rows，約9.0秒；`mode=sold`成功，HTTP 201，21 sold listing rows + 1 analytics row，約7.2秒，analytics median/recommended price為$4.99。
- 專案內`ApifyMemo23SoldListingsAdapter`測試同一query：成功，raw 22 rows、normalized 7 sold evidence、rejected 14，約11.9秒。Rejected reasons包含`title_form_excluded`、`identity_match_below_threshold`、`missing_model_anchors:dodge/viper`，符合目前evidence relevance guardrail。
- 決策：memo23 actor可恢復作為sold provider，但仍視為external fragile dependency；UI/log仍需保留provider error可觀測性，避免未來token再次失效時被誤判為「沒有sold listings」。

## 2026-07-31 — Apify memo23 pricing/input confirmation

- 依據Apify actor pricing metadata確認：`Fast item (search-card / sold)`是計費event，不是`mode`。每筆search-card或sold listing收費$0.003；`Detailed item (full item page)`為$0.005；`Sold-price analytics summary`為每個sold search summary row收費$0.02；actor start另計。
- 實測文件範例中的`searchQueries`/`marketplace:"US"`與目前actor build不完全一致：`marketplace`實際接受`ebay.com`等domain；`searchQueries`會被忽略並導致`No input — provide searchQuery or startUrls`，目前應使用`searchQuery`。
- 實測`computeAnalytics:false` + `detailedItems:false` + `searchQuery:"hot wheels dodge viper"`仍返回1筆`_analytics:true/type:"sold-price-summary"` row，代表目前actor build可能忽略`computeAnalytics`或仍強制輸出sold summary。成本估算需把summary event納入。

## 2026-07-31 — Active listing gallery title-match labeling

- 根據使用者確認，Active listing images目前只需要呈現title match，不加入visual check。Gallery中的`match`文案改為`title match`，明確表示分數來自listing title與candidate/anchors的文字相關性，而不是圖片相似度或AI視覺驗證。
- Lightbox提示同步改為`active listing image`，避免「matched product image」讓使用者誤以為已完成視覺比對。
- 驗證：Extension typecheck PASS；`CI=true pnpm --filter @flipradar/extension test` PASS，43 tests。

## 2026-07-31 — Active listing image selection updates active display

- 根據使用者回饋，Active listing gallery不只切換主圖；使用者點選底下active listing image後，主active price hero也改顯示該listing的單筆asking price，eyebrow改為`Selected active listing`，subtext顯示該listing的title match。
- Sold listing不再是此互動的必要條件；即使sold provider unavailable，使用者仍可透過gallery人工選擇較正確的active listing作為asking-price reference。
- 保留語義邊界：選圖只代表使用者選擇active asking reference，不會把它偽裝成sold market value，也不改後端valuation provenance。
- 驗證：Extension typecheck PASS；`CI=true pnpm --filter @flipradar/extension test` PASS，43 tests。

## 2026-07-31 — Selected active listing hides sold price

- 修正上一版互動不足：使用者選取Active listing image後，dashboard進入manual active reference display；sold price hero強制隱藏，Active price hero只顯示被選listing的asking price，避免畫面同時展示aggregate active/sold價格造成混淆。
- 選取後提示改為說明「Using the selected active listing image as the asking-price reference」，而不是錯誤顯示`Sold verification failed`。
- 驗證：Extension typecheck PASS；`CI=true pnpm --filter @flipradar/extension test` PASS，43 tests。

## 2026-07-31 — Original scan recovery after active image selection

- 修正human-in-the-loop gallery的狀態問題：選取active listing image後，gallery現在提供`Original scan`卡片，可清除人工選擇並回到原始scan結果、captured frame與aggregate active estimate。
- History行為修正：history縮圖優先使用captured frame，不再優先使用active listing evidence image；點擊history item時會清除該scan的manual active selection，避免history被上一次點選的listing price/image污染。
- Build紀律修正：本次同步執行extension build並確認`apps/extension/dist/content-script.js`包含`Original scan`、`Selected active listing`與新selection reset邏輯，避免Chrome載入舊bundle。
- 驗證：Extension typecheck PASS；`CI=true pnpm --filter @flipradar/extension test` PASS，43 tests；`CI=true pnpm --filter @flipradar/extension build` PASS。

## 2026-07-31 — Recognition title marketplace-noise cleanup

- Log diagnosis：latest Serper Lens attempt `20260731-155441-75b77f51` returned low confidence (`top_confidence=0.1846`) and candidate title `1970 Ford Mustang G-Machines 1/50 Hot Wheels DieCast Free Shipping!`; pricing keyword had already been normalized to `hot wheels ford mustang g machines 50 1970 50`, so `Free Shipping` was coming from Lens organic result title / display name, not from the Apify query.
- Root cause：Lens frame search is whole-frame reverse image retrieval; livestream frame often includes small/oblique carded cars, glare, background, hands, overlay, multiple diecast-like visual patterns, and no crop/segmentation step. Serper Lens returns web page titles, not canonical product identities, so marketplace copy can leak into candidate names.
- Fix：recognition title sanitizer now strips trailing `free shipping` and generic `for sale` marketplace suffixes before candidate creation.
- 驗證：`PYTHONPATH="services/agent/src:packages/contracts/generated/python" services/agent/.venv/bin/python -m unittest services.agent.tests.test_recognition` PASS，34 tests。

## 2026-07-31 — Pricing keyword identity-source cleanup

- 根據使用者回饋，確認原流程把`normalization.pricing_keyword`反推為casting source會導致商品身份被壓縮後再二次推論；例如`Amazon.com: Hot Wheels Fast & Furious 1967 Chevy Camaro Offroad Premium`可能清掉`amazon`但留下`com`，且`Chevy Camaro Offroad`這類核心casting資訊容易在keyword壓縮階段丟失。
- 決策：拆分三層文字欄位與責任邊界：`cleaned_title`只清marketplace/page wrapper；`casting_source`保留車型、系列、年份等身份資訊；`pricing_keyword`再從清理後token生成較短的查價query。`build_product_identity()`改由`casting_source/cleaned_title`推casting，不再從`pricing_keyword`反推商品身份。
- 清理規則：在punctuation tokenization前移除`Amazon.com:`、`eBay:`、`Walmart -`、`Mercari |`、`Etsy:`、`Target:`等marketplace prefix；並把`com/www/html/toys/games/hobbies`等domain/page wrapper token作為防守性noise處理。
- Hot Wheels casting保護：保留`Camaro`、`Offroad`、`Civic`、`RX7`、`Mini Truck`、`Custom Camaro`、`Chevy Pickup`、`Mustang`、`Skyline`、`Supra`等核心車型token；`custom`若出現在casting中，不再放入pricing query excluded terms。
- Identifier規則收窄：裸`x/y`系列索引不進casting；帶`#`的收藏編號（例如`#8/10`）維持既有golden行為；`Fast & Furious 2/5`不會污染`1967 Chevy Camaro Offroad`的pricing query。
- Regression：新增`amazon-prefix-camaro-offroad`與`camaro-offroad-casting`測試，期望輸出`cleaned_title=Hot Wheels Fast & Furious 1967 Chevy Camaro Offroad Premium`、`casting=1967 Chevy Camaro Offroad`、`pricing_keyword=hot wheels fast furious 1967 chevy camaro offroad premium`、primary query=`hot wheels 1967 chevy camaro offroad premium`。
- 驗證：`PYTHONPATH="services/agent/src:packages/contracts/generated/python" services/agent/.venv/bin/python -m unittest -q services.agent.tests.test_identity services.agent.tests.test_recognition services.agent.tests.test_identity_query_plan_eval services.agent.tests.test_evidence_relevance_eval services.agent.tests.test_comp_relevance_eval_v2 services.agent.tests.test_subject_crop services.agent.tests.test_app.AppTests.test_live_scan_applies_subject_crop_before_recognition` PASS，63 tests；`node packages/contracts/scripts/generate-contracts.mjs --check` PASS。

## 2026-07-31 — Lens title hygiene and low-confidence variant gating

- Log diagnosis：latest live captures showed several bad pricing inputs: `collection updated 28 28` from page-maintenance text, `Super Treasure Hunt / red / protector` from a low-confidence Lens title, `contemporary manufacture` from eBay category pages, and overly broad `hot wheels datsun` after category title cleanup.
- Root cause：Serper Lens is returning web page titles, not canonical Hot Wheels identities. The current recognition strategy is title-consensus based; it does not perform image similarity verification, so marketplace category titles can win when they appear repeatedly or contain many product-like tokens.
- Fix：recognition title sanitizer now removes `collection updated <date>` and category suffixes like `contemporary manufacture diecast cars/trucks/vehicles`; title quality scoring penalizes category/page-listing phrases; titles that clean down to only a make-level identity such as `Datsun` or `Hot Wheels Datsun` are discarded as over-broad.
- Fix：identity/query planning now treats low-confidence high-price variants more conservatively. `Premium` remains query-eligible at a lower confidence threshold, but `Treasure Hunt` / `Super Treasure Hunt` require stronger confidence before entering pricing query anchors. Low-confidence colors are no longer appended to pricing queries, preventing `red` from becoming a required sold-evidence anchor.
- Fix：`w/ protector`, `protector`, `rare`, `HTF`, and similar packaging/listing terms are removed from casting. `Unknown` brand is no longer emitted into pricing query text.
- Regression examples locked:
  - `HOT WHEELS 1957 '57 CHEVY BEL AIR COLLECTION UPDATED 3/28/26` → `hot wheels 1957 chevy bel air`.
  - low-confidence `Hot Wheels 2025 Super Treasure Hunt '71 Mustang Funny Car Red STH w/ Protector` → `hot wheels 71 mustang funny car 2025`.
  - `Ford Mustang Shelby GT500 Ford Contemporary Manufacture Diecast Cars for sale` → `ford mustang shelby gt500`.
  - Serper category titles no longer outrank specific `Datsun 620` candidates.
- 驗證：`PYTHONPATH="services/agent/src:packages/contracts/generated/python" services/agent/.venv/bin/python -m unittest -q services.agent.tests.test_identity services.agent.tests.test_recognition services.agent.tests.test_identity_query_plan_eval services.agent.tests.test_evidence_relevance_eval services.agent.tests.test_comp_relevance_eval_v2` PASS，63 tests；`PYTHONPATH="services/agent/src:packages/contracts/generated/python" services/agent/.venv/bin/python -m unittest -q services.agent.tests.test_subject_crop services.agent.tests.test_app.AppTests.test_live_scan_applies_subject_crop_before_recognition` PASS，4 tests。

## 2026-08-01 — Pricing Identity PRD v1 gate implementation

- Source：讀取 GitHub branch `agent/add-pricing-identity-prd` 的 `docs/prd/flipradar_pricing_identity_prd_v1.pdf`，採 Lean Industrial 執行；本輪明確不開主體裁切、不新增大型 vision/LLM call、不以第二次 Sold query 驗證 identity。
- PRD 核心決策：Sold/Active provider 只負責價格，不負責辨識商品身份；查價前必須先通過本地 identity completeness gate。
- 新增 versioned Hot Wheels catalog seed：`services/agent/src/flipradar_agent/data/hot_wheels_castings.v1.json`，支援 canonical casting、aliases、make、model_tokens、generic_tokens。第一版只覆蓋目前 regression/常見 case，例如 `Datsun 620`、`71 Mustang Funny Car`、`2020 Ford Mustang Shelby GT500`、`1967 Chevy Camaro Offroad`、`Custom Camaro` 等。
- Identity reconciliation：`build_product_identity()` 可用 catalog match 補 canonical casting，但不會 aggressive 覆寫含價格意義的 extra tokens；例如 `Lucas Oil`、`HW Exotics`、`Muscle Mania` 仍保留，避免 catalog 反而降低查價精度。
- Pricing gate：新增 `assess_pricing_identity()`，阻止 `hot wheels datsun`、`hot wheels mustang` 等 brand+make-only keyword 進入 pricing；遇到這類情況回 `NEEDS_CASTING_CONFIRMATION` 並提供最多 3 個 possible castings，不呼叫 Active/Sold。
- Taxonomy filter：`Ford Mustang Shelby GT500 Ford Contemporary Manufacture Diecast Cars for sale` 這類 category/taxonomy candidate 會被 gate 擋下；若後面 Lens candidate 有更具體且通過 catalog/gate 的候選，LangGraph 會自動改選下一候選再查價。
- Variant safety：單一 candidate 的 STH/TH/Chase/RLC 等高價 variant claim 不會自動進 pricing query；`Premium` 以較低門檻保留，因其常是產品線/系列資訊。未確認 high-impact variant 只作 warning/reason，不增加第二次 Sold call。
- Contract：DomainError enum 新增 `NEEDS_CASTING_CONFIRMATION` 與 `INSUFFICIENT_IDENTITY`，用於區分 identity gate 主動停止與 provider 技術錯誤。
- Regression：新增 `hot wheels datsun` 不查價、`Datsun 620` 可查價、低信心 STH query 降級、taxonomy Top1 被下一候選取代等測試。
- 驗證：PRD focused suite PASS（73 tests）；`node packages/contracts/scripts/generate-contracts.mjs --check` PASS；`apps/extension/node_modules/.bin/tsc -p apps/extension/tsconfig.json --noEmit` PASS。完整 backend discover 另有既有 failure：subject_crop timing expectation 與 experimental eBay HTML URL security allowlist，非本輪 PRD gate 引入。

## 2026-08-01 — Post-MVP production-oriented architecture audit

- 使用者確認目前已不是 MVP，要求調用 agents 檢查並整理截至目前的所有程式；本輪採 Lean Industrial / production-oriented portfolio 方式執行。
- 調用 `steering_architect` 進行 read-only 架構盤點：結論為 FlipRadar 已是 production-oriented portfolio modular monolith，但 `.ai-rules` 與部分 specs/docs 仍停在 PoC/MVP 語言。
- 調用 `analyzer` 進行 read-only 程式/測試風險盤點：確認 full backend discover 有 5 個 failure，主因是 `subject_crop` stage 已整合但舊測試仍期待 `recognize_item` 為第一 stage，以及 eBay HTML active provider URL 未列入 security allowlist。
- 決策：將 `.ai-rules/{product,tech,structure}.md` 重新基線化為 production-oriented portfolio-grade local-first AI decision-support system；早期 PoC/MVP spec 保留為歷史紀錄，不再作 current scope ceiling。
- 決策：新增 `specs/architecture-hardening/` 作為後續正式架構整理主線，優先拆 `app.py` bootstrap、provider construction、API routes，再拆 extension transport/view-model；避免一次性大搬家。
- Fix：更新 backend timing 測試，承認 `ScanService` 現在會在 workflow timing 前插入 `subject_crop` stage；更新 security allowlist 明確允許 experimental/comparison eBay HTML active provider 的 `https://www.ebay.com/`。
- Cleanup：移除 Extension 中已不被主流程呼叫的前端 saliency crop 實驗 helpers，保留目前 full-frame upload + backend subject crop ownership 的行為。
- 驗證：backend full discover PASS（247 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（44 tests）。

## 2026-08-01 — Architecture hardening Task 4：backend settings bootstrap

- 執行 `specs/architecture-hardening/tasks.md` Task 4，先做低風險 bootstrap extraction，不搬 provider construction、不改 scan UX、不改 provider selection semantics。
- 新增 `services/agent/src/flipradar_agent/bootstrap/settings.py` 與 `AgentSettings`，集中讀取 session/origin、SQLite persistence、recognition/active/sold provider selection、Apify async/shadow flags、verifier/identity/evidence OpenAI settings 與 bounded timeout/threshold。
- `app.py` 改為在 `create_app()` 開頭載入 settings object；provider construction 暫留 composition root，下一步再抽 `bootstrap/providers.py`，避免同一輪同時搬環境解析與 adapter 組裝。
- 保留 `_candidate_verifier_from_environment()` 等既有測試 wrapper，避免破壞現有單元測試/內部診斷入口。
- 新增 `services/agent/tests/test_settings.py`，覆蓋 SQLite persistence default、explicit disable override、provider values 與 timeout/threshold bounding。
- 驗證：backend full discover PASS（250 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（44 tests）。

## 2026-08-01 — Architecture hardening Task 5：backend provider bootstrap

- 執行 `specs/architecture-hardening/tasks.md` Task 5，將 backend provider construction 從 `app.py` 抽到 `services/agent/src/flipradar_agent/bootstrap/providers.py`。
- 新增 `ProviderRuntime`，集中回傳 recognition、comps、late_sold_provider、verifier、identity_normalizer、evidence_verifier、verification_routing、provider_selection、active_price_provider_id 與 frame staging。
- `app.py` 現在只載入 settings、初始化 job store、呼叫 `build_provider_runtime()`，再建立 `ScanService` 與 HTTP routes；provider-specific imports 不再留在 `app.py`。
- 保留 `app.py` 對 `_candidate_verifier_from_environment`、`_identity_normalizer_with_selection_from_environment`、`_evidence_verifier_with_selection_from_environment` 的相容 alias，避免破壞既有測試/內部診斷入口；實作已移到 provider bootstrap。
- 更新舊測試 patch target，從 `flipradar_agent.app.*Adapter` 改為 `flipradar_agent.bootstrap.providers.*Adapter`，讓測試邊界跟新的 composition ownership 一致。
- 新增 `services/agent/tests/test_bootstrap_providers.py`，覆蓋 demo runtime 與 injected provider selection labels。
- 驗證：backend full discover PASS（252 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（44 tests）。

## 2026-08-01 — Architecture hardening Task 6：FastAPI route modules

- 執行 `specs/architecture-hardening/tasks.md` Task 6，將 FastAPI route definitions 從 `services/agent/src/flipradar_agent/app.py` 拆到 `services/agent/src/flipradar_agent/api/routes/`。
- 新增 `api/routes/health.py`，承接 `/api/v1/health` 與 `/api/v1/staged-frames/{token}`；health 仍回報 security readiness、recognition adapter 與 active provider。
- 新增 `api/routes/scans.py`，承接 sync scan、async scan、progress polling、identity correction 與 auto-mode degraded result；scan metadata/frame validation constants 同步移到該 route module。
- `app.py` 現在保留 composition root、provider runtime 建立、ScanService 建立與 scan endpoint security middleware；routes 透過 `register_health_routes()` / `register_scan_routes()` 掛載。
- 決策：security middleware 暫留 `app.py`，因其依賴 pairing token/origin/host 與 request body 上限，是 application-level cross-cutting concern；下一輪若要拆 security 可另立 task。
- 驗證：backend full discover PASS（252 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（44 tests）。

## 2026-08-01 — Architecture hardening Task 7：Extension Agent transport module

- 執行 `specs/architecture-hardening/tasks.md` Task 7，將 Extension 中純 Agent HTTP/request helpers 從 `apps/extension/src/main.ts` 抽到 `apps/extension/src/api/agent.ts`。
- 新 module 集中管理 Agent URLs、transport types、`parseContemplatedBid()`、`createManualScanRequest()`、sync/async manual scan POST、progress GET 與 identity correction POST。
- `main.ts` 保留既有 public API re-export，因此現有 tests/callers 仍可從 `../src/main` import `AGENT_SCAN_URL`、`postManualScan`、`postManualScanAsync`、`getScanProgress`、`postIdentityCorrection` 等，不需要大範圍改測試。
- 決策：`pollScanProgress()` 暫留 `main.ts`，因它仍依賴 `LatestProgressSequenceGate` 與 terminal-progress/view-model state；後續 Task 8/狀態拆分時再處理比現在強搬更乾淨。
- 驗證：Extension typecheck PASS；Extension unit PASS（44 tests）；backend full discover PASS（252 tests）；contract drift check PASS。

## 2026-08-01 — Architecture hardening Task 8：Extension dashboard view-model module

- 執行 `specs/architecture-hardening/tasks.md` Task 8，將 Extension dashboard/history/diagnostics 的純 view-model shaping 從 `apps/extension/src/main.ts` 抽到 `apps/extension/src/view-models/dashboard.ts`。
- 新 module 集中管理 dashboard public types、candidate/product image/active listing gallery view models、sold/active summary shaping、history item shaping、diagnostics payload、progress-to-scan conversion 與 terminal progress 判斷。
- `main.ts` 現在保留 capture、文字版 panel formatting、DOM render、scan orchestration；既有 public API 維持 re-export，因此測試與既有 callers 仍可從 `../src/main` import dashboard helpers。
- 決策：`soldEvidenceSummary()` / `activeEvidenceSummary()` 也改由 dashboard module 匯出，讓文字版 progress panel 與 dashboard UI 共用同一套 pricing summary 計算，避免 summary logic 分岔。
- 驗證：Extension typecheck PASS；Extension unit PASS（44 tests）；backend full discover PASS（252 tests）；contract drift check PASS。

## 2026-08-01 — Architecture hardening Task 9：scan state-machine / trace RFC

- 執行 `specs/architecture-hardening/tasks.md` Task 9，新增 `docs/rfcs/scan-state-machine-and-trace.md`，在改動 `ScanProgressResult.state`、`StageTiming.stage` 或 trace schema 前先凍結目前語義。
- RFC 梳理目前四層狀態來源：contract enum、LangGraph progress emit、`ScanService` async/late sold/AI refinement paths、Extension polling/view-model terminal policy。
- 明確決策：`ScanProgressResult.state` 是 user-visible lifecycle state，不等於 LangGraph node、provider status 或 timing stage；`StageTiming` 只作 performance telemetry。
- 明確決策：terminal states 暫維持 `completed`、`verified`、`degraded`；`fast_priced` / `verification_pending` / `repricing` 必須繼續 polling；`sold_priced` 保留為 reserved，不在正式定義前 emit。
- RFC 提出 additive trace migration：未來先新增 optional `trace_summary` / `trace_events`，再讓 backend populate，最後 Extension 才消費 explicit terminal flag；避免 enum/schema churn 直接破壞 generated TS/Python contracts。
- 同步更新 `docs/runbooks/scan-lifecycle.md` header，從舊 MVP baseline 調整為 production-oriented operational baseline，並連回本 RFC。
- 驗證：contract drift check PASS；Extension typecheck PASS；Extension unit PASS（44 tests）；backend full discover PASS（252 tests）。

## 2026-08-01 — Architecture hardening Task 10：backend progress projection module

- 執行 Task 9 RFC 的第一個 follow-up，新增 `services/agent/src/flipradar_agent/workflow/progress.py` 與 `workflow/__init__.py`，集中管理 progress lifecycle 語義。
- 新 module 定義 `ProgressState`、active/reserved/terminal state sets、`sold_priced` reserved policy、capture/recognized/comp/valuation/late-sold sequence constants、`late_sold_sequence()`、`stage_timing()`、`progress_from_graph_state()`、`progress_from_scan_result()`、`captured_progress()` 與 `graph_progress()`。
- `graph.py` 不再本地定義 `ProgressState` / `_timing()` / `ScanProgressResult(...)`；`emit_progress()` 改由 `progress_from_graph_state()` 投影，LangGraph routing 與 state transition 行為不變。
- `scan_service.py` 的 fast-progress terminal downgrade set、late-sold sequence policy、captured/result progress projection 與 late-sold final progress constructor 改由 `workflow.progress` 提供；保留 `_progress_from_scan_result()` / `_captured_progress()` wrapper 讓 route import 相容。
- 新增 `services/agent/tests/test_workflow_progress.py`，鎖住 terminal states、reserved `sold_priced`、late sold sequence floor、stage timing non-negative、captured projection 與 complete/degraded result projection。
- 決策：本輪不新增 `trace_summary` / `trace_events` contract；先完成 runtime centralization，再進行 additive schema migration。
- 驗證：focused progress/late-sold/verifier tests PASS（14 tests）；完整 backend discover PASS；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（44 tests）。

## 2026-08-01 — Architecture hardening Task 11：optional trace summary contract

- 接續 Task 9 RFC / Task 10 progress projection，新增 additive `ProgressTraceSummary` contract，並在 `ScanResult` / `ScanProgressResult` 加入 optional `trace_summary` 欄位；不移除既有欄位、不改 `state` enum、不新增 required field。
- `ProgressTraceSummary` 第一版包含 `lifecycle_phase`、`emitted_by`、`state_reason`、`terminal`、`user_visible`、optional `parent_sequence`，用來回答「誰 emit 這個 progress？為何 emit？前端是否應停止 polling？」。
- `workflow/progress.py` 現在會在 `graph_progress()`、`progress_from_graph_state()`、`progress_from_scan_result()`、`captured_progress()` 自動產生 trace summary；sync `ScanResult` final response 也會帶 terminal summary。
- `scan_service.py` 的 AI evidence refinement、late sold refresh、identity correction 分支補上專屬 `emitted_by` / `state_reason`，避免 background update 沿用舊 trace。
- Extension dashboard view model 保留 `traceSummary`，Copy diagnostics payload 的 `workflow.trace_summary` 會輸出完整 summary；polling 會優先使用 `trace_summary.terminal`，缺少 trace 時 fallback 舊 terminal state list，因此仍相容舊 Agent。
- 決策：本輪仍不做 `trace_events[]`，因 summary 已解決 terminal / emitter / reason 的最高價值問題，events 會增加資料量與測試面，留到下一輪。
- 驗證：focused backend trace tests PASS；Extension typecheck PASS；Extension unit PASS（45 tests）；contract drift check PASS。

## 2026-08-01 — Architecture hardening Task 12：backend workflow diagnostics module

- 接續 Task 10/11 的 workflow centralization，執行 `specs/architecture-hardening/tasks.md` Task 12，把 `graph.py` 內的 diagnostics 支援函式抽到 `services/agent/src/flipradar_agent/workflow/diagnostics.py`。
- 新 module 集中管理 provider cache state、active/sold/mixed price source 判斷、AI identity status/summary、risk flags、nested provider diagnostics 與 `WorkflowDiagnostics` projection。
- `graph.py` 現在只保留 LangGraph state、node、routing 與 final result assembly；diagnostics projection 透過 workflow module 呼叫，node 執行順序、provider selection、pricing gate 與 valuation 行為不變。
- 決策：本輪不搬整個 LangGraph node 到多檔案，先抽純函式與可單測邏輯；這能降低回歸面，並為後續 AI verifier / identity / evidence trace 擴展保留清楚切入點。
- 新增 `services/agent/tests/test_workflow_diagnostics.py`，覆蓋 identity status threshold、price source、wrapped provider stats 與 runtime diagnostics summary。
- 驗證：focused backend diagnostics/progress tests PASS（10 tests）；完整 backend discover PASS（262 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 13：candidate pricing/repricing helpers

- 接續 Task 12，執行 `specs/architecture-hardening/tasks.md` Task 13，把 `graph.py` 內的候選查價與 verifier repricing 判斷抽到 `services/agent/src/flipradar_agent/workflow/candidates.py`。
- 新 module 提供 `verification_requests_repricing()` 與 `candidate_for_pricing()`，分別封裝「AI verifier 選到非 top candidate 時是否應重新查價」與「實際傳給 comp provider 的 candidate display_name 應使用 pricing query plan / normalized keyword」。
- `graph.py` 保留既有 alias import，因此 LangGraph node 呼叫點維持不變；provider 執行順序、identity gate、valuation 與 progress emit 行為不變。
- 決策：本輪仍不搬 `verify_candidate` / `retrieve_comps` node 本體。先把可單測 decision seam 抽出，讓後續 AI verifier 或 human-selected active listing repricing 可以重用同一個行為核心。
- 新增 `services/agent/tests/test_workflow_candidates.py`，覆蓋 repricing eligibility、query plan precedence、existing normalization reuse 與 stale normalization fallback。
- 驗證：focused backend workflow helper tests PASS（14 tests）；完整 backend discover PASS（266 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 14：identity selection seam

- 接續 Task 13，執行 `specs/architecture-hardening/tasks.md` Task 14，把 `normalize_identity_node` 中的多候選身份選擇邏輯抽到 `services/agent/src/flipradar_agent/workflow/identity_selection.py`。
- 新 module 提供 `select_identity_for_pricing()` 與 `IdentitySelectionResult`，集中封裝：逐一 normalize 前 5 個 Lens candidates、建立 `ProductIdentity`、建立 `PricingQueryPlan`、執行 identity gate、在 top candidate 被 gate 擋下時選下一個可查價候選、保留 warnings、以及 normalizer 失敗時 deterministic fallback。
- `graph.py` 的 `normalize_identity_node` 現在只負責 timing、diagnostic state assembly 與回傳 LangGraph updates；identity selection decision 已變成可單測 domain seam。
- 決策：本輪仍不新增 LLM / vision API，也不改 identity gate 規則；先把「哪個 candidate 進入 pricing」的核心選擇器變成可測接口，之後 AI identity/verifier 可接在這個 seam 前後。
- Regression：新增 `services/agent/tests/test_workflow_identity_selection.py`，覆蓋「Hot Wheels Datsun generic top result 被擋後選 Datsun 620」、「demo mode bypass identity gate」、「normalizer failure fallback」與「empty candidate defensive error」。
- 驗證：focused backend workflow tests PASS（18 tests）；完整 backend discover PASS（270 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 15：pricing/evidence seam

- 接續 Task 14，執行 `specs/architecture-hardening/tasks.md` Task 15，把 `graph.py` 中 pricing/evidence orchestration 的純決策抽到 `services/agent/src/flipradar_agent/workflow/pricing.py`。
- 新 module 集中管理：comp provider exception → `DomainError` 映射、cache state → provider_state 投影、evidence relevance verifier fail-open fallback、valuation exception → `DomainError` 映射，以及 active-only / repriced valuation warnings。
- `graph.py` 的 `retrieve_comps`、`verify_evidence_relevance_node`、`calculate_valuation`、`calculate_repriced_valuation` 改呼叫 helper；provider 呼叫順序、evidence relevance verifier 策略、valuation policy 公式與 progress routing 不變。
- 決策：本輪不移動 comp provider adapter、不更動 evidence relevance scoring、不調整 valuation arithmetic。先把「錯誤與 warning 語義」變成可測 seam，為後續 active/sold price debug 與 AI evidence verifier 接入鋪路。
- 新增 `services/agent/tests/test_workflow_pricing.py`，覆蓋 provider error retryability、cache provider-state、evidence verifier success/fail-open、valuation error mapping 與 active/repriced warning 組合。
- 驗證：focused backend workflow tests PASS（24 tests）；完整 backend discover PASS（276 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 16：AI verifier candidate decision seam

- 接續 Task 15，執行 `specs/architecture-hardening/tasks.md` Task 16，把 `verify_candidate` 中「AI verifier 結果如何影響 candidates、repricing 與 warnings」的決策抽到 `services/agent/src/flipradar_agent/workflow/candidates.py`。
- 新增 `CandidateVerificationDecision` 與 `apply_candidate_verification()`，集中封裝 verifier status、`pricing_allowed`、`selected_candidate_index` 對應的四類 outcome：保留 fast estimate、重排 candidates 並 reprice、invalid reprice target warning、以及 verifier blocked pricing warning。
- `graph.py` 的 `verify_candidate` 現在只負責呼叫 verifier、在 reprice 時重建 identity/query bundle、組裝 diagnostics/progress；AI decision seam 本身已可單測。
- 決策：本輪不改 verifier prompt、不改 verifier provider，也不調整何時觸發 verifier；只把結果解讀標準化，讓後續 OpenAI/其他 multimodal verifier 接入時不會把 orchestration 邏輯散在 graph node。
- 更新 `services/agent/tests/test_workflow_candidates.py`，新增 confirmed non-top candidate repricing、ambiguous keeps fast estimate、invalid selected index、pricing blocked 等 regression。
- 驗證：focused backend workflow tests PASS（28 tests）；完整 backend discover PASS（280 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 17：comp retrieval query-shaping seam

- 接續 Task 16，執行 `specs/architecture-hardening/tasks.md` Task 17，把 `retrieve_comps` 與 `retrieve_repriced_comps` 共用的 `CompQuery` shaping 抽到 `services/agent/src/flipradar_agent/workflow/pricing.py`。
- 新增 `retrieve_comp_evidence()`，集中封裝：根據 frame、目前 selected candidate、identity normalization、identity normalizer 與 `PricingQueryPlan` 建立 provider-neutral `CompQuery`，再呼叫 comp provider。
- `graph.py` 現在不再直接建 `CompQuery`，兩條 retrieval path 都透過同一 helper；fast retrieval 的 provider error degrade 行為與 repriced retrieval 失敗時保留 fast estimate 的行為不變。
- `scan_service.py` 的 late-sold refresh 與 identity-correction repricing 也改用同一 helper，避免 background path 與 LangGraph path 對 query shaping 的理解分岔。
- 決策：本輪不移動 provider adapter、不改 provider timeout/cache、不改 query plan 生成規則；只把「查價 provider 實際收到什麼 candidate display_name」變成可單測 seam，方便後續 debug active/sold 價格偏高或 query 太廣。
- 更新 `services/agent/tests/test_workflow_pricing.py`，新增 query plan precedence 與 normalizer fallback 的 retrieval tests。
- 驗證：focused backend workflow tests PASS（30 tests）；完整 backend discover PASS（282 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 18：background pricing warnings

- 接續 Task 17，執行 `specs/architecture-hardening/tasks.md` Task 18，把 `scan_service.py` 中 late-sold refresh 與 identity-correction repricing 的 user-facing warning 組裝抽到 `services/agent/src/flipradar_agent/workflow/pricing.py`。
- 新增 centralized constants/helpers：late-sold unavailable / below-threshold warnings、late-sold sold upgrade 後移除 active-only warning、identity correction repricing failed / rerun / valuation failed warnings。
- `scan_service.py` 現在復用 workflow pricing helpers；background progress state、trace summary、diagnostics、provider calls 與 valuation policy 不變。
- 決策：本輪不調整 warning 文案、不改 late-sold fallback state、不改 identity-correction valuation 行為；只集中語義，避免 background path 和 LangGraph path 未來分岔。
- 更新 `services/agent/tests/test_workflow_pricing.py`，新增 late-sold sold-upgrade warning cleanup、late-sold warning constants、identity-correction warning de-dup tests。
- 驗證：focused backend workflow tests PASS（33 tests）；完整 backend discover PASS（285 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 19：ScanService diagnostics summary helpers

- 接續 Task 18，執行 `specs/architecture-hardening/tasks.md` Task 19，把 `scan_service.py` 中 late-sold refresh、identity correction、AI refinement 三條 background diagnostics path 的 evidence summary / risk flag / rejected evidence reason 組裝收斂到 `services/agent/src/flipradar_agent/workflow/diagnostics.py`。
- 新增 `EvidenceDiagnosticsSummary`、`evidence_diagnostics_summary()`、`append_unique_risk_flags()`、`rejected_evidence_summary()`，並讓既有 `workflow_diagnostics()` 也復用同一 evidence summary 規則。
- `scan_service.py` 移除本地 `_comp_provider_diagnostics()` / `_provider_with_attribute()` duplicate implementation，改用 workflow diagnostics module 的 provider diagnostics helper。
- 決策：本輪不改 diagnostics contract、不新增欄位、不改 UI、不調整 pricing/valuation 策略；只收斂重複規則，避免 active/sold count、price_source、risk_flags 在 graph path 與 background path 分岔。
- 更新 `services/agent/tests/test_workflow_diagnostics.py`，新增 evidence summary、risk flag 去重與上限、rejected evidence reason 去重 regression。
- 驗證：focused backend workflow tests PASS（36 tests）；完整 backend discover PASS（288 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 20：recognition workflow outcome mapping

- 接續 Task 19，執行 `specs/architecture-hardening/tasks.md` Task 20，把 `graph.py` 中 `recognize_item` node 的 provider outcome mapping 抽到 `services/agent/src/flipradar_agent/workflow/recognition.py`。
- 新增 `RecognitionWorkflowResult` 與 `recognize_frame_for_workflow()`，集中封裝 recognition provider timeout、generic provider error、unsupported result、confirmed result、uncertain low-confidence warning 對應的 candidates / error / warnings / timing status / provider state / progress state。
- `graph.py` 的 `recognize_item` 現在只負責 monotonic timing、diagnostic state projection 與 progress emit；LangGraph routing、sequence=1、provider 執行順序與 diagnostics contract 不變。
- 決策：本輪不改 Serper/Google Lens provider、不調整 confidence threshold、不新增 AI verifier；先把 AI recognition 入口的 failure/success semantics 變成可測 seam，後續要加入更強的車型辨識 AI provider 時會更好接。
- 新增 `services/agent/tests/test_workflow_recognition.py`，覆蓋 confirmed success、uncertain low-confidence warning、timeout retryable degraded error、unsupported live no-candidate error。
- 驗證：focused backend workflow tests PASS（40 tests）；完整 backend discover PASS（292 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 21：verifier repricing context rebuild

- 接續 Task 20，執行 `specs/architecture-hardening/tasks.md` Task 21，把 `graph.py` 中 `verify_candidate` node 的「AI verifier 選到不同 candidate 後重建 identity normalization / product identity / pricing query plan」抽到 `services/agent/src/flipradar_agent/workflow/candidates.py`。
- 新增 `CandidateVerificationPricingContext` 與 `apply_candidate_verification_for_pricing()`，將 verifier candidate reorder、repricing request、warnings、identity rebuild、query plan rebuild 收斂到同一個可測 seam。
- `graph.py` 的 `verify_candidate` 現在只負責呼叫 verifier、呼叫 workflow helper、組裝 diagnostics/progress；`build_product_identity()` 不再由 LangGraph node 直接呼叫。
- 決策：本輪不改 verifier prompt、不改 selected_candidate_index 規則、不改 repriced provider retrieval；只把「AI verifier 影響 pricing context」這段行為變成可測 domain helper，讓後續多模態 verifier / agent verifier 接入時更清楚。
- 更新 `services/agent/tests/test_workflow_candidates.py`，新增 repricing 時重建 context、非 repricing 時保留 context 且不呼叫 normalizer 的 regression。
- 驗證：focused backend workflow tests PASS（42 tests）；完整 backend discover PASS（294 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 22：valuation workflow outcome mapping

- 接續 Task 21，執行 `specs/architecture-hardening/tasks.md` Task 22，把 `graph.py` 中 `calculate_valuation` / `calculate_repriced_valuation` 的 valuation 成功與失敗 mapping 抽到 `services/agent/src/flipradar_agent/workflow/pricing.py`。
- 新增 `ValuationWorkflowResult`、`evaluate_valuation_for_workflow()`、`evaluate_repriced_valuation_for_workflow()`，集中封裝 valuation result、error、warnings、timing status、provider state、progress state 與 repricing risk flags。
- `graph.py` 的 valuation nodes 現在只負責 timing、diagnostic state projection、verification_pending routing 與 progress emit；估值公式、primary valuation degraded 行為、repriced valuation 失敗時保留 fast estimate 的 verified fallback 行為不變。
- 決策：本輪不改 `SoldFirstValuationPolicy`、不調整 active/sold valuation formulas、不改 warning copy；只把「估值結果如何映射成 workflow state」變成可測 seam，方便後續針對 price evaluation 加入更完整的策略層。
- 更新 `services/agent/tests/test_workflow_pricing.py`，新增 primary valuation success/error、repriced valuation success/error regression，特別鎖住 repriced failure 不設 error、加 warning/risk flag、回 verified 的行為。
- 驗證：focused backend workflow tests PASS（46 tests）；完整 backend discover PASS（298 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 23：comp retrieval workflow outcome mapping

- 接續 Task 22，執行 `specs/architecture-hardening/tasks.md` Task 23，把 `graph.py` 中 `retrieve_comps` / `retrieve_repriced_comps` 的 comp retrieval 成功與失敗 mapping 抽到 `services/agent/src/flipradar_agent/workflow/pricing.py`。
- 新增 `CompRetrievalWorkflowResult`、`retrieve_comps_for_workflow()`、`retrieve_repriced_comps_for_workflow()`，集中封裝 evidence、DomainError、warnings、timing status、provider state、progress state 與 repricing risk flags。
- `graph.py` 的 retrieval nodes 現在只負責 timing、diagnostic state projection 與 progress emit；`CompQuery` shaping 仍沿用 `retrieve_comp_evidence()`，provider cache-state projection 維持既有規則。
- 決策：本輪不改 comp provider adapter、不調整 provider timeout/cache、不改 pricing query 生成；只把 primary retrieval degraded 行為與 repriced retrieval 失敗時保留 fast estimate 的 verified fallback 行為集中到可測 seam。
- 更新 `services/agent/tests/test_workflow_pricing.py`，新增 primary retrieval success/error、repriced retrieval success/error regression，特別鎖住 repriced retrieval failure 不設 error、加 warning/risk flag、回 verified 的行為。
- 驗證：focused backend workflow tests PASS（50 tests）；完整 backend discover PASS（302 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 24：evidence relevance decision assembly

- 接續 Task 23，執行 `specs/architecture-hardening/tasks.md` Task 24，把 `graph.py` 中 `verify_evidence_relevance_node` 的 `EvidenceDecision` assembly 收斂到 `services/agent/src/flipradar_agent/workflow/pricing.py`。
- 擴充 `EvidenceRelevanceSelection`，讓 `verify_evidence_relevance()` 同時回傳 accepted evidence、`EvidenceRelevanceResult`、warnings、timing status 與 `evidence_decisions`。
- `graph.py` 的 evidence relevance node 現在只負責 timing、diagnostic state projection 與 updates；不再直接知道 `relevance.decisions(raw_evidence)` 的組裝細節。
- 決策：本輪不改 evidence relevance verifier 規則、不改 fail-open 策略、不改 diagnostics contract；只集中 evidence filtering 與 decision projection，避免 graph path 與 background path 未來分岔。
- 更新 `services/agent/tests/test_workflow_pricing.py`，讓 fake verifier 產出 accepted/rejected items，並驗證 selection helper 會回傳對應 `EvidenceDecision`；fail-open path 維持 empty decisions。
- 驗證：focused backend workflow tests PASS（50 tests）；完整 backend discover PASS（302 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 25：ScanService background evidence selection reuse

- 接續 Task 24，執行 `specs/architecture-hardening/tasks.md` Task 25，讓 `scan_service.py` 的 AI evidence refinement 與 identity-correction repricing path 復用 workflow pricing 的 evidence relevance selection helper。
- 新增 `evidence_relevance_selection_from_result()`，封裝「已有 `EvidenceRelevanceResult` → accepted evidence / `EvidenceDecision[]` / warnings / timing status」的 projection；`verify_evidence_relevance()` 也改用同一 helper。
- `scan_service.py` 不再直接呼叫 `refined.accepted_evidence` / `refined.decisions(current.evidence)` 或 `relevance.accepted_evidence` / `relevance.decisions(evidence)`；改由 shared workflow helper 產生。
- 決策：本輪不改 AI refinement verifier exception handling、不改 identity correction verifier exception propagation、不改 fail-open 行為、不改 warnings/progress state/diagnostics contract；只統一 accepted evidence 與 decision projection。
- 更新 `services/agent/tests/test_workflow_pricing.py`，新增 direct projection helper regression，確保 background paths 可重用同一 accepted/rejected decision assembly。
- 驗證：focused backend workflow tests PASS（51 tests）；完整 backend discover PASS（303 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 26：ScanService background pricing error projection

- 接續 Task 25，執行 `specs/architecture-hardening/tasks.md` Task 26，把 `scan_service.py` 本地 `_comp_error()` 搬到 `services/agent/src/flipradar_agent/workflow/pricing.py` 的 `background_pricing_error()`。
- `background_pricing_error()` 保留原 ScanService 行為：允許 comp provider error codes 與 `INSUFFICIENT_ACTIVE_LISTING_REFERENCES` / `INSUFFICIENT_SOLD_REFERENCES`，未知 code fallback 成 `COMP_PROVIDER_ERROR`，message 維持 `"The configured comp provider could not return evidence."`，retryable 只對 `COMP_RATE_LIMITED` / `COMP_TIMEOUT` / `COMP_PROVIDER_ERROR` 為 true。
- `scan_service.py` 的 late-sold 與 identity-correction background error path 改用 shared helper，刪除本地 `_comp_error()`。
- 決策：本輪不改 insufficient evidence 的背景錯誤 message/retryability，不把 background path 直接切到 graph `valuation_error()`；先完成 centralization，避免 user-visible behavior 在架構整理時被偷偷改動。
- 更新 `services/agent/tests/test_workflow_pricing.py`，新增 `background_pricing_error()` regression，鎖住 comp timeout、insufficient active references 與 unknown code 的 code/message/retryable。
- 驗證：focused backend workflow tests PASS（52 tests）；完整 backend discover PASS（304 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 27：AI evidence refinement outcomes

- 接續 Task 26，執行 `specs/architecture-hardening/tasks.md` Task 27，把 `scan_service.py` 中 AI evidence refinement 的 failed / retained-fast-estimate / refined-valuation-failed / refined-success 四種 outcome 語意抽到 `services/agent/src/flipradar_agent/workflow/pricing.py`。
- 新增 `AiRefinementOutcome` 與 `ai_refinement_failed_outcome()`、`ai_refinement_retained_outcome()`、`ai_refinement_valuation_failed_outcome()`、`ai_refinement_success_outcome()`，集中封裝 state、state_reason、provider_state、warnings、risk_flag。
- `scan_service.py` 的 `refresh_ai_evidence_refinement()` 現在復用 outcome helpers；仍由 service 負責 timing、trace_summary、diagnostics projection 與 progress persistence。
- 決策：本輪不改 AI refinement verifier、valuation policy、progress state、trace reason 或 warning copy；只集中 outcome 語意，避免 background path 字串與 risk flag 未來分岔。
- 更新 `services/agent/tests/test_workflow_pricing.py`，新增 AI refinement outcome regression，覆蓋 failed、retained、valuation failed、active success、sold success。
- 驗證：focused backend workflow tests PASS（53 tests）；完整 backend discover PASS（305 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 28：identity-correction outcomes

- 接續 Task 27，執行 `specs/architecture-hardening/tasks.md` Task 28，把 `scan_service.py` 中 identity correction 的 repricing-failed / valuation-failed / success 三種 outcome 語意抽到 `services/agent/src/flipradar_agent/workflow/pricing.py`。
- 新增 `IdentityCorrectionOutcome` 與 `identity_correction_repricing_failed_outcome()`、`identity_correction_success_outcome()`、`identity_correction_valuation_failed_outcome()`，集中封裝 state、state_reason、provider_state、warnings。
- `scan_service.py` 的 `apply_identity_correction()` 現在復用 outcome helpers；仍由 service 負責 retrieval、evidence verification、valuation、timing、trace_summary、diagnostics projection 與 progress persistence。
- 決策：本輪不改 correction endpoint 行為、不改 error projection、不改 valuation policy、不改 trace reason 或 warning copy；只集中 outcome 語意，避免 identity correction path 與其他 background pricing path 分岔。
- 更新 `services/agent/tests/test_workflow_pricing.py`，新增 identity correction outcome regression，覆蓋 repricing failed、active-listing success、valuation failed。
- 驗證：focused backend workflow tests PASS（54 tests）；完整 backend discover PASS（306 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 29：background progress update builder

- 接續 Task 28，執行 `specs/architecture-hardening/tasks.md` Task 29，把 `scan_service.py` 中 background progress update 的共通樣板抽到 `services/agent/src/flipradar_agent/workflow/progress.py`。
- 新增 `background_progress_update()`，集中處理 sequence +1、timings append、`trace_summary.parent_sequence`、`updated_at`；caller 只提供各自的 state、warning、diagnostics、evidence、valuation、error 等業務欄位。
- `scan_service.py` 的 AI evidence refinement 與 identity-correction background paths 改用 shared builder；late-sold refresh 暫時保留既有 `_progress_trace()` wrapper，避免本輪順手改動 late-sold 行為。
- 決策：本輪不改 progress state、不改 trace reason、不改 warning copy、不改 diagnostics contract、不改 valuation 或 pricing provider 行為；只集中 progress metadata construction，降低日後新增 Agent/LangGraph trace 時的重複與漏欄位風險。
- 更新 `services/agent/tests/test_workflow_progress.py`，新增 background progress update regression，鎖住 sequence/timings/trace parent/updated_at/extra fields。
- 驗證：focused backend workflow tests PASS（55 tests）；完整 backend discover PASS（307 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 30：late-sold background progress reuse

- 接續 Task 29，執行 `specs/architecture-hardening/tasks.md` Task 30，讓 `scan_service.py` 的 late-sold refresh fallback/error updates 也復用 `workflow/progress.py` 的 `background_progress_update()`。
- 擴充 `background_progress_update(sequence=...)`，預設仍是 `current.sequence + 1`；late-sold path 則明確傳入既有 `late_sold_sequence(current.sequence)`，保留 late-sold 最小 sequence=4 的 reserved policy。
- 替換 late-sold provider error、active fallback retained、comp error degraded、valuation error retained-fast-estimate、valuation error degraded 五條 update dict；成功 valuation path 仍使用既有 `graph_progress()`，因為它本身已是集中化 progress projection。
- 刪除 `scan_service.py` 本地 `_progress_trace()` wrapper 與對 `progress_trace_summary` 的直接 import，background trace construction 現在集中在 workflow progress helper。
- 決策：本輪不改 sold provider 呼叫、不改 cache warning、不改 active/sold evidence merge、不改 valuation policy、不改 user-visible warning copy；只統一 background progress metadata。
- 更新 `services/agent/tests/test_workflow_progress.py`，新增 reserved sequence policy regression，鎖住 late-sold 使用自訂 sequence 時仍保留 parent_sequence。
- 驗證：late-sold focused app/progress tests PASS（66 tests）；完整 backend discover PASS（308 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 31：LangGraph valuation node update metadata

- 接續 Task 30，執行 `specs/architecture-hardening/tasks.md` Task 31，把 `graph.py` 中 primary valuation 與 repriced valuation nodes 的 timing append + diagnostics update 樣板抽到 `workflow/progress.py`。
- 新增 `graph_node_update()`，caller 提供業務欄位與 diagnostics，helper 統一回傳 `{extra..., timings: previous + timing, diagnostics}`。
- `calculate_valuation` 與 `calculate_repriced_valuation` 四條 success/error branch 改用 `graph_node_update()`；`evaluate_valuation_for_workflow()` / `evaluate_repriced_valuation_for_workflow()` 的 outcome 語意、progress_state、sequence、warnings、risk_flags、evidence/error 行為不變。
- 決策：本輪不改 LangGraph routing、不改 verifier pending 判斷、不改 valuation policy、不把所有 node 一次性改完；先以 valuation nodes 作為低風險模板，確認 helper seam 穩定。
- 更新 `services/agent/tests/test_workflow_progress.py`，新增 graph node update regression，鎖住 timing append、diagnostics passthrough 與 extra fields。
- 驗證：focused app/progress/pricing tests PASS（90 tests）；完整 backend discover PASS（309 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 32：LangGraph comp retrieval node update metadata

- 接續 Task 31，執行 `specs/architecture-hardening/tasks.md` Task 32，讓 `graph.py` 中 primary comp retrieval 與 repriced comp retrieval nodes 也復用 `workflow/progress.py` 的 `graph_node_update()`。
- `retrieve_comps` 的 success/error branches 現在只保留業務欄位：`evidence` / `error`，timing append 與 diagnostics passthrough 交給 shared helper。
- `retrieve_repriced_comps` 的 success/error branches 現在只保留業務欄位：`repriced_evidence` / `warnings`，timing append、diagnostics passthrough、risk_flags diagnostics input 維持既有邏輯。
- 決策：本輪不改 provider call、不改 `retrieve_comps_for_workflow()` / `retrieve_repriced_comps_for_workflow()` outcome semantics、不改 progress sequence 2/5、不改 after_repriced_comps routing；只統一 graph node update metadata。
- 驗證：focused app/progress/pricing tests PASS（90 tests）；完整 backend discover PASS（309 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 33：LangGraph evidence relevance node update metadata

- 接續 Task 32，執行 `specs/architecture-hardening/tasks.md` Task 33，讓 `graph.py` 中 `verify_evidence_relevance_node` 也復用 `workflow/progress.py` 的 `graph_node_update()`。
- `verify_evidence_relevance_node` 現在只保留業務欄位：`evidence`、`evidence_decisions`、`evidence_relevance`、`warnings`；timing append 與 diagnostics passthrough 交給 shared helper。
- 決策：本輪不改 evidence relevance verifier、不改 fail-open/filtering 行為、不改 accepted/rejected decision assembly、不改 provider_state=`retrieved`、不改 valuation routing；只統一 graph node update metadata。
- 驗證：focused evidence-relevance/app/pricing tests PASS（93 tests）；完整 backend discover PASS（309 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 34：LangGraph candidate verification node update metadata

- 接續 Task 33，執行 `specs/architecture-hardening/tasks.md` Task 34，讓 `graph.py` 中 `verify_candidate` node 也復用 `workflow/progress.py` 的 `graph_node_update()`。
- `verify_candidate` 現在只保留業務欄位：`candidates`、`identity_normalization`、`product_identity`、`pricing_query_plan`、`candidate_verification`、`warnings`；timing append 與 diagnostics passthrough 交給 shared helper。
- 決策：本輪不改 verifier provider call、不改 exception fallback 的 ambiguous verifier result、不改 `apply_candidate_verification_for_pricing()`、不改 candidate reorder / identity rebuild / query rebuild、不改 progress_state `repricing|verified`、不改 sequence=`valuation_sequence + 1`、不改 repricing routing。
- 驗證：focused candidate/pricing/app tests PASS（91 tests）；完整 backend discover PASS（309 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 35：LangGraph identity normalization node update metadata

- 接續 Task 34，執行 `specs/architecture-hardening/tasks.md` Task 35，讓 `graph.py` 中 `normalize_identity_node` 也復用 `workflow/progress.py` 的 `graph_node_update()`。
- no-candidate skipped path 現在只保留業務欄位：`identity_normalization=None`；timing append 與 diagnostics passthrough 交給 shared helper。
- normal selection path 現在只保留業務欄位：`candidates`、`identity_normalization`、`product_identity`、`pricing_query_plan`、`identity_gate`、`warnings`；timing append 與 diagnostics passthrough 交給 shared helper。
- 決策：本輪不改 `select_identity_for_pricing()`、不改 identity normalizer、不改 deterministic fallback、不改 pricing query plan selection、不改 identity gate、不改 provider_state=`running`、不改 downstream routing；只統一 graph node update metadata。
- 驗證：focused identity/app tests PASS（79 tests）；完整 backend discover PASS（309 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 36：LangGraph pricing-query-plan node update metadata

- 接續 Task 35，執行 `specs/architecture-hardening/tasks.md` Task 36，讓 `graph.py` 中 `build_pricing_query_plan_node` 也復用 `workflow/progress.py` 的 `graph_node_update()`。
- identity-gate blocked path 現在只保留業務欄位：`error` 與 possible-casting `warnings`；timing append 與 diagnostics passthrough 交給 shared helper。
- missing-identity skipped path 現在只保留業務欄位：`pricing_query_plan=None`；timing append 與 diagnostics passthrough 交給 shared helper。
- success path 現在只保留業務欄位：`pricing_query_plan`；timing append 與 diagnostics passthrough 交給 shared helper。
- 決策：本輪不改 identity-gate blocked semantics、不改 possible-casting warning copy、不改 risk_flags=`identity_gate.decision_reasons`、不改 degraded progress emission sequence=2、不改 `build_pricing_query_plan()`、不改 provider_state、不中斷下游 routing；只統一 graph node update metadata。
- 驗證：focused identity/app tests PASS（79 tests）；完整 backend discover PASS（309 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-01 — Architecture hardening Task 37：LangGraph recognition node update metadata

- 接續 Task 36，執行 `specs/architecture-hardening/tasks.md` Task 37，讓 `graph.py` 中 `recognize_item` node 也復用 `workflow/progress.py` 的 `graph_node_update()`。
- `recognize_item` 現在只保留業務欄位：`candidates`，並在原有分支中附加 `warnings` 或 `error`；timing append 與 diagnostics passthrough 交給 shared helper。
- 決策：本輪不改 recognition provider execution、不改 `recognize_frame_for_workflow()`、不改 timeout/generic/unsupported/confirmed/low-confidence outcome mapping、不改 progress_state、不改 sequence=1、不改 downstream routing；只統一 graph node update metadata。
- 驗證：focused recognition/app tests PASS（62 tests）；完整 backend discover PASS（309 tests）；contract drift check PASS；Extension typecheck PASS；Extension unit PASS（45 tests）。

## 2026-08-04 — AI agent hardening：real noisy scan dataset smoke collection

- 接續 `specs/ai-agent-production-hardening-foundation/tasks.md` Task 11c/11d，使用 active-only layered live-scan collector 執行第一筆 smoke draft collection。
- 輸入 frame：`debug-captures/serper/20260801-131224-7f8d97ee-frame.jpg`；輸出 dataset case：`services/agent/tests/fixtures/real-noisy-scans/cases/hotwheels-smoke-001.json`；輸出本地 frame reference：`services/agent/tests/fixtures/real-noisy-scans/cases/hotwheels-smoke-001-frame.jpg`。
- 決策：本次 live-scan collection 目標是累積 AI variant dataset，不做 runtime gate；依使用者要求暫停 sold listing retrieval，先只收集 deterministic、Identity AI、Identity + conditional Evidence AI、Full multimodal verifier 四層 snapshot。各層共用同一次 recognition/active evidence input，避免把分層比較變成重複燒 token/provider 的四次 scan。
- 執行觀察：第一次在 sandbox 內呼叫 Serper Lens 失敗，debug log 記錄 `ConnectError`；經授權使用網路後第二次 provider call 成功返回 HTTP 200，但 Serper Lens `organic=0`，因此 adapter 產生 `candidate_count=0`，四層 snapshot 都沒有 candidate/evidence/valuation。此筆可保留為 pending failure draft，但目前不能視為可用 pricing/accuracy 樣本。
- 測試調整：repository manifest 測試不再假設 fixture 永遠 0 筆，改為驗證 validator report 與 manifest cases 數量一致，讓 dataset 可以逐步累積。
- 驗證：focused dataset/runner tests PASS（9 tests）；`npm run agent:eval:real-noisy-scans:validate` 對 draft manifest PASS；strict gate 預期仍未通過，原因是尚未達 50 cases、12 failure categories、human labels 與 evidence 覆蓋。

## 2026-08-04 — AI agent hardening：dev-only UI-triggered layered dataset collection

- 接續使用者確認：一般 UI Scan 目前只會跑當前 runtime 的一套 verifier/identity/evidence 流程，不會自動產生 deterministic baseline；為了收集 dataset，需要讓點 Scan 後額外記錄 deterministic + AI variants。
- 新增 `FLIPRADAR_ENABLE_SCAN_DATASET_COLLECTION` 與 `FLIPRADAR_SCAN_DATASET_ROOT`。預設關閉；只有 local/dev evaluation 明確打開時，async manual scan 才會觸發 dataset collector。
- 新增 `scan_dataset_collection_runtime.py`，封裝 dev-only collector port、env-gated construction 與穩定 case ID 生成：`ui-scan-<scan_id>`。
- `/api/v1/scans/async` 的 background task 現在保留正常產品 scan 路徑，並在 `finally` 中 best-effort 呼叫 dataset collector。collector 失敗只記 log，不覆蓋正常 scan progress，也不讓使用者面板變失敗。
- 決策：不改 Extension UI、不新增正式產品 toggle、不讓 collection 模式成為產品功能；這只是 50 筆 real noisy scan dataset 前的本地資料收集入口。
- 驗證：focused async scan + layered collection tests PASS（3 tests）。

## 2026-08-04 — AI agent hardening：seed UI dataset collection from normal scan recognition

- 使用者連續點三筆 Scan 後，dataset case 有建立，但四層 variant 都是 no-candidate；debug log 顯示 normal UI scan 的第一輪 Serper Lens 有 candidates，dataset collector 額外第二輪 Serper Lens 對同一 frame 回 `organic=0`，導致 collection 寫入失敗的 recognition 結果。
- 調整 `layered_scan_collection.py`：`collect_layered_scan_case_draft()` 支援外部傳入 `recognition_result`，有 seed 時不再呼叫 recognition provider。
- 調整 `scan_dataset_collection_runtime.py`：從 normal `ScanResult` / `ScanProgressResult` 建立 seeded `RecognitionResult`，以 normal scan candidates 作為 deterministic + AI variants 的共同起點。
- 調整 `/api/v1/scans/async` background：保存 `scan_service.run_scan()` 的 normal result，並傳給 dataset collector 的 `seed_scan`。
- 決策：dataset collection 必須比較「同一次使用者點擊的同一份 recognition 候選」下 deterministic 與 AI layers 的差異；不應該二次呼叫 reverse-image provider，否則會多花 Serper 成本且可能收集到不同 recognition 結果。
- 驗證：focused API/dataset/layered tests PASS（11 tests）。

## 2026-08-04 — AI agent hardening：disable Identity AI timeout for dataset collection

- 使用者確認本階段目標是 dataset collection，不要求即時回應，因此 `FLIPRADAR_OPENAI_IDENTITY_TIMEOUT_SECONDS` 不應限制 Identity AI 完整跑完。
- 原行為：`bootstrap/settings.py` 將 identity timeout clamp 在 1–15 秒，即使 `.env` 填很大也無法真正放寬；本次 OpenAI Identity normalizer 在 `identity_ai` variant 中觸發 `httpx.ReadTimeout`，導致整筆 dataset case 未落盤。
- 調整：新增 `optional_positive_env_float()`，支援 `FLIPRADAR_OPENAI_IDENTITY_TIMEOUT_SECONDS=none|0|unlimited|no-limit|off` 時回傳 `None`；`OpenAIIdentityNormalizer` 接受 `timeout_seconds=None` 並傳給 httpx，代表不設 timeout。
- 本機 `.env` 設定 `FLIPRADAR_OPENAI_IDENTITY_TIMEOUT_SECONDS=none`，只用於本地資料收集；正式產品不應使用無限制 timeout。
- 驗證：focused settings/identity/layered tests PASS（8 tests）；real noisy scan validator PASS。

## 2026-08-04 — AI agent hardening：variant snapshot ID contract

- 使用者檢查 UI-triggered dataset case 後，確認四層 AI variant 的 timing 已寫入 `variant_snapshots[].timings_ms`，但 snapshot 只有 `mode`，缺少更直覺、方便分析的 `variant_id` 欄位。
- 調整：`variant_snapshot_from_scan()` 現在以 additive contract 同時寫入 `mode` 與 `variant_id`，兩者值一致；dataset validator 允許舊資料不含 `variant_id`，但若新資料有填則必須等於 `mode`。
- 決策：保留 `mode` 避免破壞既有 fixtures / validator，相容舊資料；新增 `variant_id` 讓後續 50 筆 dataset 做 latency / accuracy 分析時不用靠 provider 組合反推層級。
- 說明：layered collector 會 memoize 同一 frame / same candidate / same evidence 下的重複 provider input，因此後續 variant 出現多個階段 0–1ms 是預期行為；這代表共用前一層已完成的 deterministic / AI output，而不是漏跑。

## 2026-08-05 — AI agent hardening：real noisy scan labeling queue

- 使用者已收集超過 50 筆 real noisy scan cases；manifest 與 cases 目錄目前皆為 55 筆，已達到 Task 11e 的數量門檻，但所有 case 仍是 `pending_human_label`，不能當作 ground truth。
- 新增 `services/agent/src/flipradar_agent/real_noisy_scan_labeling.py` 與 `pnpm agent:dataset:export-labeling-queue`，可將 sanitized manifest 匯出成人工 review queue。
- 產出 `docs/evidence/ai-evals/real-noisy-scan-labeling-queue/labeling-queue.csv`、`labeling-queue.md`、`labeling-summary.json`；內容包含 frame path、recognition candidates、active evidence sample、四層 variant snapshot keyword/timing，以及空白 human-label 欄位。
- 決策：exporter 不推論 ground truth、不自動修改 case JSON、不把 system output 複製成 expected identity；人工標注後才可將 `review_status` 改為 `labeled` 並補 evidence decisions / failure categories。
- 測試調整：repository manifest 已超過 50 cases，因此 strict-mode tests 不再假設會出現 `at least 50 cases` 錯誤，而是檢查尚未人工標注造成的 strict failure。
- 驗證：focused real noisy scan dataset tests PASS（9 tests）；direct labeling exporter PASS，輸出 55 cases / 55 pending human labels。

## 2026-08-05 — AI agent hardening：import first-pass identity labels from XLSX

- 使用者回傳 `docs/evidence/ai-evals/real-noisy-scan-labeling-queue/labeling-queue.xlsx`，要求改讀 XLSX 版本以避開 CSV 編碼異常；XLSX 內含 51 筆人工 identity label，缺少的 4 筆為早期 collection cases，使用者指定不納入。
- 新增 XLSX reader / label importer 到 `real_noisy_scan_labeling.py`，使用 stdlib zip+xml 讀取 workbook，避免 agent venv 額外依賴 `openpyxl`。
- 依使用者指示，51 筆人工 identity label 已回寫至 case JSON，`label_confidence=confirmed`；4 筆早期 case 已標 `review_status=excluded`、`visual_reference.review_status=excluded`，並保留在 repo 中供追溯但不納入 eval minimum。
- 決策：因 workbook 尚未包含逐筆 evidence accept/reject，51 筆 case 仍保持 `review_status=pending_human_label`；只有補完 `evidence.expected_decisions[]` 後才可改成 `labeled`，避免把 pricing evidence relevance 自動當 ground truth。
- 調整 dataset validator：strict readiness 的 minimum / failure category 統計現在排除 `review_status=excluded` cases，符合「保留資料但不納入 eval」的語義。
- 驗證：XLSX import applied 51 cases / excluded 4 cases；draft dataset validator PASS，摘要為 included=51、excluded=4、confirmed=51、ambiguous=4；focused real noisy scan dataset tests PASS（9 tests）；`git diff --check` PASS。

## 2026-08-05 — AI agent hardening：evidence accept/reject labeling queue

- 接續 first-pass identity labels，開始 Task 11e 的 evidence labeling 子步驟：將 51 筆 non-excluded cases 的 active/sold evidence rows 展平成人工 accept/reject queue。
- 新增 `export_evidence_labeling_queue()` 與 `pnpm agent:dataset:export-evidence-labeling-queue`，輸出 `docs/evidence/ai-evals/real-noisy-scan-evidence-labeling-queue/evidence-labeling-queue.csv`、`.md`、`.xlsx`、`evidence-labeling-summary.json`。
- 本輪輸出：51 included cases、812 evidence rows、9 included cases without evidence、4 excluded cases skipped。XLSX 使用 repo 內 stdlib OOXML writer 產生，並用同 module 的 reader 回讀驗證 812 rows。
- 決策：`human_expected_accepted`、`human_rejection_reasons`、`human_risk_flags`、`human_notes` 全部保持空白；不使用 deterministic/Evidence AI 既有判斷預填，避免污染 ground truth。
- 驗證：focused real noisy scan dataset tests PASS（10 tests）；evidence queue direct export PASS；xlsx readback PASS（812 rows）。

## 2026-08-05 — AI agent hardening：identity-only 4-mode comparison harness

- 使用者確認 812 筆 evidence reject reason 標注成本太高；本輪因此先執行較高槓桿的 Task 12a：用 51 筆已完成的 human identity labels 評估四層 variant snapshot，不重跑 provider、不花 API。
- 新增 `services/agent/src/flipradar_agent/real_noisy_scan_comparison.py` 與 `pnpm agent:eval:real-noisy-scans:compare`，輸出 `docs/evidence/ai-evals/real-noisy-scan-comparison/comparison-report.json` 與 `.md`。
- Metrics v1 定義：`exact_keyword_accuracy`、`candidate_exact_accuracy`、`casting_hit_rate`、`average_critical_token_recall`、`average_extra_token_rate`、`decision_change_rate`、P50/P95/average latency；evidence precision/recall 明確標記為 `pending_human_evidence_labels`。
- 本輪結果摘要（51 cases）：deterministic casting hit 76.5% / token recall 72.1% / p50 1111ms；Identity AI token recall 76.2% / p50 2ms（多數為 layered cache）；Identity+Evidence AI token recall同 Identity AI / p95 4045ms；Full multimodal casting hit 78.4% / token recall 77.6% / decision change 68.6% / p50 7858ms。
- 決策：這份報告用保守 exact keyword metric，因此 exact accuracy 偏低；這是刻意設計，避免把近似同款、不同 variant 的 keyword 誤算為完全正確。後續若要展示產品價值，應同時看 casting hit / critical-token recall / decision-change，而不是只看 exact string match。
- 驗證：focused real noisy scan dataset tests PASS（11 tests）；comparison CLI PASS；dataset validator PASS；`git diff --check` PASS。

## 2026-08-06 — Recognition ranking hardening：prevent auction/category clusters from driving pricing

- 使用者回報 `HOT WHEELS TREASURE HUNTS Gangster Grin 6/12-50/240-R7439 2010 Mattel T-Hunt` 顯示 `$169.50` active estimate；debug payload 顯示真正 Gangster Grin shopping median 約 `$10.00`，而 `$169.50` 來自錯誤 pricing keyword `auction` 的 Serper Shopping 結果。
- 根因：Serper Lens raw titles 中有正確 Gangster Grin，但 recognition title-cluster ranking 使用 cluster score 加總，讓兩筆 generic auction titles（`Diecast treasure hunt cars auction` / `Sold at Auction: HOT WHEELS TREASURE HUNT 4 CAR LOT`）因文字共識勝出；另一個西文 eBay category page 因含 `Ford` 被錯加 product quality bonus。
- 調整 `recognition.py`：新增 auction / live auction / sold at auction / 西文 marketplace-category page 等低品質 title phrases；cluster ranking 改為「best title score + bounded consensus bonus + small average score」，避免多筆 generic page 用加總分數壓過單筆具體商品。
- 調整 `identity.py`：新增 auction page 與西文 category taxonomy gate；`car lot`/auction page 不可進 pricing；保留既有「具體商品 + Lot Of 2」可作 identity source、pricing keyword 自行去除 lot 的行為。
- 新增 regression tests：重播 Gangster Grin Lens titles 時，`candidate[0]` 必須是 Gangster Grin，不可被 auction cluster 或 `Las mejores ofertas...` category page 取代；auction/category fallback candidate 也不可通過 pricing gate。
- 驗證：focused recognition/identity/identity-selection unittest PASS（75 tests）；完整 backend unittest discover PASS（384 tests）。真實 titles 本地重播後 candidate[0] 為 `HOT WHEELS TREASURE HUNTS Gangster Grin 6/12-50/240-R7439 2010 Mattel T-Hunt`。

## 2026-08-08 — Evidence relevance hardening：exclude NFT/redemption/set rows from single-card valuation

- 使用者回報 Bad To The Blade scan 的 active valuation 被 `HOT WHEELS NFTH SERIES PHYSICAL REDEMPTION BAD TO THE BLADE series 3`、`Bad to the Blade - NFT series 31` 等高價結果拉高；這些 listing 與直播中要估的單一卡裝車不是同一商品形態。
- 檢查 `debug-captures/serper/provider-payloads.ndjson` 後確認，同一 query `hot wheels bad to the blade 2013 treasure hunt` 的 Serper Shopping raw 40 筆混入 NFT/NFTH/redemption、RLC Treasure Hunt Set (15)、lot / multi-item、McDonald’s Happy Meal toy 與跨車型 Treasure Hunt row。
- 調整 `evidence_relevance.py`：新增 digital collectible / redemption listing-form gate（NFT、NFTH、NFT Garage、physical redemption、redeemable 等），並補 `Set (15)`、`2 Hot Wheels ...`、McDonald’s/Happy Meal toy 等不適合單一卡裝估值的 evidence form。
- 新增 borderline distinctive identity token gate：只在 identity match 低於 0.85 且沒有其他 rejection reason 時，要求 listing title 保留 query 中非泛用 casting token；避免 `Chevy Camaro`、`Bread Box`、`Chicane`、`Bad To The Bone` 只因共享 `2013 / Hot Wheels / Treasure Hunt` 而進入 Bad To The Blade 的 active evidence pool。
- 真實 Bad To The Blade payload 重播：兩份 raw 40 筆 active payload 都收斂為 accepted 13 / rejected 27；accepted range 約 `$3.99–$24.00` / `$3.99–$20.00`，median 均為 `$10.00`，NFT/NFTH/Set(15)/跨車型高價 row 已排除。
- 驗證：focused evidence relevance unittest PASS（15 tests）；evidence relevance eval gate PASS（precision/recall/F1=1.0，reason exact match=1.0）；完整 backend unittest discover PASS（386 tests）。

## 2026-08-08 — AI dataset：sync first-pass human identity labels into current manifest

- 使用者確認先前已人工標注約 50 筆，要求同步；重新讀取 `docs/evidence/ai-evals/real-noisy-scan-labeling-queue/labeling-queue.xlsx` 後確認有 51 筆 `human_expected_*` identity / pricing keyword label。
- 將 51 筆 human identity label 回寫到目前 `services/agent/tests/fixtures/real-noisy-scans/cases/*.json`：更新 `recognition.expected_candidate`、`identity.expected_brand/casting/series/variant/pricing_keyword`、`identity.critical_tokens`、`label_confidence=confirmed` 與 `label_notes`。
- 決策：仍保留 `review_status=pending_human_label`，因 workbook 尚未包含逐筆 active/sold evidence accept/reject；這代表 identity label 已 confirmed，但 evidence labeling gate 尚未完成，避免把未標注的價格 evidence 誤當 ground truth。
- 目前 manifest/cases 總數為 105，label confidence 分佈為 confirmed 51 / ambiguous 54，excluded 4；距離 120 筆 dataset target 尚差 15 筆 raw scan。
- 驗證：dataset validator PASS（strict_ready=false 為預期，原因是 evidence labels 尚未完成）；focused real noisy scan dataset tests PASS（15 tests）。

## 2026-08-08 — AI dataset：refresh identity labeling workbook for new cases

- 使用者指出既有 `labeling-queue.xlsx` 只有舊的 51 筆，無法標注新收集資料；本輪調整 identity labeling exporter，讓 `export_labeling_queue()` 也輸出 `.xlsx`，並從 case JSON 預填已同步的 human identity labels。
- 重新匯出 `docs/evidence/ai-evals/real-noisy-scan-labeling-queue/labeling-queue.xlsx`：目前 105 rows，其中 51 rows 已預填 `human_expected_pricing_keyword`，54 rows 尚未填；另產出 `labeling-queue-new-unlabeled.xlsx`，只包含非 excluded 且尚未填 human pricing keyword 的 50 筆新待標注 cases。
- 決策：完整 workbook 保留歷史與新資料，new-unlabeled workbook 作為使用者下一輪人工標注入口；仍不匯出 evidence accept/reject 表，避免擴大標注工作量。
- 驗證：focused real noisy scan dataset tests PASS（16 tests）；identity labeling exporter PASS（105 cases）；new-unlabeled workbook readback PASS（50 rows）；`git diff --check` PASS。

## 2026-08-08 — AI dataset：merge second human-label batch and rerun 101-case eval

- 使用者完成 `labeling-queue-new-unlabeled.xlsx` 的 50 筆 human identity labels；本輪將該 workbook 合併回 `real-noisy-scans/cases/*.json`，與既有 51 筆舊 labels 合併成 101 筆 confirmed identity labels。
- 重新推斷 deterministic-vs-human failure categories：101 included cases、4 excluded cases；failure category coverage 目前 14 類，符合 identity error analysis 的廣度需求，但 evidence accept/reject labels 仍未標注。
- 重新匯出完整 `labeling-queue.xlsx`：105 rows、101 rows 已填 `human_expected_pricing_keyword`、4 rows excluded；`label_confidence_counts` 為 confirmed 101 / ambiguous 4。
- 重新跑 `real_noisy_scan_comparison`：evaluated identity case count 101。Deterministic exact keyword 5.9% / casting hit 73.3% / critical token recall 66.0% / search-ready 19.8%；Identity AI exact keyword 10.9% / casting hit 72.3% / critical token recall 70.5% / search-ready 31.7%；Full multimodal exact keyword 12.9% / casting hit 74.3% / critical token recall 72.7% / search-ready 33.7%，但 p50/p95 latency 約 6.5s / 12.1s。
- 決策維持：live runtime 仍偏向 Identity AI，因它在 search-ready 與 token recall 明顯優於 deterministic，且比 full multimodal 快很多；full multimodal 保留作離線分析/高風險 case 研究，不作預設 live path。
- 驗證：dataset validator PASS（strict_ready=false 為預期，因 evidence labels 尚未完成）；focused real noisy scan dataset tests PASS（16 tests）；comparison exporter PASS；`git diff --check` PASS。

## 2026-08-09 — AI eval docs：refresh deep-dive from 51-case to 101-case benchmark

- 使用者要求進一步更新先前 eval；本輪將 `docs/ai-agent-system-deep-dive.md` 從舊的 frozen 51-case 敘述更新為目前合併後的 101-case human-labeled benchmark。
- 同步目前 `comparison-report.json` 數據：evaluated identity cases 101、excluded 4、manifest SHA `cc8afd8bbb20c903d866ce272d7598d1eced8708eca0b8c8cf54c8e7298f6488`、evidence metrics 仍為 `pending_human_evidence_labels`。
- 更新四模式結果摘要：Deterministic search-ready 19.8% / token recall 66.0%；Identity AI search-ready 31.7% / token recall 70.5%；Full multimodal search-ready 33.7% / token recall 72.7%，但 p50/p95 latency 約 6.5s / 12.1s。
- 更新 routing tradeoff：`deterministic_then_identity_ai` 在 101 cases 上達到 search-ready 32.7%、exact keyword 13.9%、token recall 70.7%，平均累積延遲 1179ms；full multimodal routing 雖升至 search-ready 34.7%，但平均累積延遲 4613ms / p95 13168ms。
- 補充 failure-shape readout：主要錯誤集中於 `series_mismatch`、`ambiguous_variant`、`year_mismatch`、`color_variant_mismatch`、`casting_token_loss` 與 `sold_zero_result`；結論是下一輪應優先改善候選取得與 variant-aware query construction，而不是擴大 Evidence AI。
- 決策維持：live strategy 仍選 Identity AI；Evidence AI 保留為 research seam；full multimodal verifier 保留作離線分析、高風險 case 或未來模型比較。

## 2026-08-09 — AI eval docs：synchronize PRD, guide, decision docs, and docs index

- 使用者補充要求 doc 中相關文件都要更新；本輪全域搜尋非 generated docs/specs 中的舊 51-case / 100–120 目標 / 舊 metrics 表述，並同步至目前 101-case eval 口徑。
- 更新 `docs/ai-agent-layer-production-hardening-prd.md`：將「AI value 尚未 measured end to end」改為「identity/query 已有 101-case eval；Evidence AI precision/recall 尚未完成」，並把 dataset 狀態改為 105 raw / 101 human-labeled / 4 excluded / 下一目標約 120 raw cases。
- 更新 `docs/decisions/evidence-ai-research-deferral.md`：Evidence AI 仍 deferred，但 dataset strategy 改為從目前 105 raw cases 繼續 toward ~120，而不是尚未達 100–120。
- 更新 `docs/ai-agent-verifier-guide.md` 與 `docs/README.md`：同步 roadmap / docs index，標示 current 101-case eval 與下一輪 collection target。
- 保留 `PROJECT-LOG.md` 中過去 51-case entries 作為歷史紀錄，不回寫舊事件；新結論集中在 2026-08-09 entries。

## 2026-08-09 — Candidate selection replay：patch Fast Transit query-anchor regression

- 接續 101-case eval 結論，執行下一步 query/candidate acquisition 小切片：先用 `candidate_selection_replay` 重跑目前 deterministic identity-selection over stored Lens candidates，不呼叫 Serper/OpenAI/Apify/eBay。
- Replay baseline 顯示現行 deterministic candidate selection 已比舊 snapshot 明顯改善：evaluated 91 cases、previous pricing-search-ready 22.0% → replayed 34.1%、previous exact keyword 6.6% → replayed 9.9%、avg token recall 73.2% → 81.1%、improved 24、regression risk 1。
- 發現唯一 regression risk：`Fast Transit` case 中 `_derive_casting()` 先前把 `fast` 一律視為 noise，導致正式 series/casting token 被弱化。
- 嘗試過較大改動：全域將 detected series phrase 從 casting source 移除，再由 query plan 以 series anchor 加回；但 replay 立刻顯示 search-ready 從 34.1% 掉到 25.3%、regression risk 升至 10，因此否決該方案。
- 最終採用窄修正：新增 `Fast Transit` series pattern；`fast/furious` 只在相鄰 `Fast Furious` phrase 中作為 series wrapper 處理，不再無條件移除 `fast`；保留 `HW` 高信號 token 並在 casting formatter 中輸出為 acronym。
- 更新 `docs/evidence/ai-evals/real-noisy-scan-comparison/candidate-selection-replay.*`：最終 replay 維持 pricing-search-ready 34.1%、exact 9.9%、regression risk 1、top candidate blocked 5、selection changed 59。
- 更新 `specs/ai-agent-production-hardening-foundation/tasks.md`：將舊 duplicate future harness task 改為已完成的 12p，反映 101-case replay refresh 與 Fast Transit regression test。
- 驗證：focused identity tests PASS（30 tests）；candidate-selection replay PASS；後續仍需跑 broader backend/dataset tests。

## 2026-08-09 — Evidence labeling：strict identity-derived listing decisions

- 使用者已提供每筆 scan 的 human expected keyword、casting、series、variant 等 identity labels，要求直接用這些資料逐筆比對 active/sold listing，並以稍嚴格門檻填入 fail category。
- 新增 `infer_evidence_decisions_from_human_identity()` 與 CLI `--infer-evidence-decisions-from-identity`：不呼叫 Evidence AI，將人類標注 identity 作為 source of truth，逐筆 listing title 做 deterministic strict matching。
- 嚴格規則涵蓋：brand/casting token recall、series/variant token、year/color、STH/Treasure Hunt、Premium/Mainline、lot/multipack、loose/opened、custom/modified、damaged packaging、NFT/redemption、accessory/playset，以及高價但缺乏高價支持訊號的 risk flag。
- 寫入 `evidence.expected_decisions[]`：目前 105 cases 中 79 cases 有 evidence rows，1,640 筆 listing 全部已 decisioned；identity-derived accepted 96、rejected 1,544，22 個 included cases 無 active/sold evidence 可標。
- 更新 `docs/evidence/ai-evals/real-noisy-scan-evidence-labeling-queue/*`：CSV/XLSX/Markdown 會回填 `human_expected_accepted`、rejection reasons、risk flags，summary 增加 accepted/rejected/unlabeled counts。
- 決策：`review_status` 仍不自動改成 `labeled`，因本輪 labels 是「identity-derived strict evidence labels」而非使用者逐筆人工 evidence review；這讓 dataset 可用於 benchmark，但不偽裝成 fully human-reviewed evidence ground truth。
- 驗證：focused real noisy scan dataset unittest PASS（17 tests）；dataset validator PASS（draft schema；strict_ready=false 為預期，因仍未人工逐筆 evidence review）；evidence queue exporter PASS；comparison exporter PASS。

## 2026-08-09 — Evidence labeling：strict vs balanced decision threshold comparison

- 接續 strict evidence labels 結果，新增 `balanced` mode 與 `--compare-evidence-decision-strictness`，用來比較更 marketplace-tolerant 的門檻，但不覆蓋目前 persisted strict `evidence.expected_decisions[]`。
- Balanced 保留 hard rejection gates：wrong casting、lot/multipack、NFT/redemption、loose/opened、custom/modified、damaged/accessory/playset、conflicting year/color、Treasure Hunt/STH contamination、Premium/Mainline mismatch。
- Balanced 放寬 soft mismatch：title 沒完整寫出 series、color 或一般 variant 時，改為 risk flag，而不是直接 reject；這反映 marketplace listing title 常常不完整，但仍可能是正確商品。
- 105-case dataset 比較結果：strict accepted 96/1640（5.9%）；balanced accepted 962/1640（58.7%）；strict rejected but balanced accepted 856；balanced rejected but strict accepted 0。Balanced 因此是 strict 的單向放寬版本，不是互相矛盾的新分類器。
- 輸出 artifacts：`docs/evidence/ai-evals/real-noisy-scan-evidence-labeling-queue/evidence-decision-strictness-comparison.{json,md,csv}`，可檢查每筆 changed row 的 strict/balanced 差異與 balanced risk flags。
- 決策：暫不把 balanced 寫回 dataset ground truth；下一步應抽樣檢查 balanced 多接受的 856 筆，確認它是否真的改善估值覆蓋而沒有重新引入錯價 listing。
- 驗證：focused real noisy scan dataset unittest PASS（18 tests）；comparison CLI PASS。

## 2026-08-09 — Evidence labeling：balanced-only acceptance audit

- 執行 strict-rejected / balanced-accepted 856 筆 listing 的 audit，新增 `--audit-balanced-acceptance` 與 artifacts：`balanced-acceptance-audit.{json,md}`、`balanced-acceptance-audit-priority-rows.csv`。
- Balanced-only 分布：856 rows / 63 cases；price min `$1.00`、median `$9.84`、p90 `$24.99`、max `$1500.00`。價格 bucket：`<10` 477、`10-24.99` 298、`25-49.99` 62、`50-99.99` 16、`>=100` 3。
- 主要風險形狀：`missing_expected_series` 369、`missing_expected_series | missing_expected_variant` 219、`missing_expected_color | missing_expected_series | missing_expected_variant` 182；代表 balanced 多接受的主要不是 wrong casting，而是 marketplace title 缺少 series/variant/color 描述。
- Manual-review priority rows：32 筆，集中在 high-price balanced acceptance 或 high identity gap with nontrivial price；代表 balanced 對覆蓋率有幫助，但高價尾端會重新帶來錯價風險。
- 決策：不要 wholesale promote balanced。建議作為候選 evidence coverage mode，但 high-price 或 high-identity-gap rows 必須走 manual review / stricter variant verification / price outlier guard。
- 驗證：focused real noisy scan dataset unittest PASS（19 tests）；balanced audit CLI PASS。

## 2026-08-09 — Runtime evidence fast guard：protect high-price balanced tail without latency

- 使用者要求根據 balanced audit 優化 live 鏈路，但必須保證返回速度；本輪選擇只在 `DeterministicEvidenceRelevanceVerifier` 增加本地 O(n) guard，不新增 provider call、不呼叫 Evidence AI、不增加 blocking background work。
- 新增高價 active asking guard：`>= $50` 的 active listing 若 title 有 RLC / premium / chase / TH/STH / Boulevard / Car Culture / Team Transport 等高價 variant/channel signal，而 normalized identity 沒有對應 signal，拒絕為 `high_active_asking_variant_signal_not_in_identity`。
- 新增高價 identity gap guard：`>= $50` 的 active listing 若 title 缺少 normalized identity 的 distinctive casting tokens，即使 provider `identity_match` 高，也拒絕為 `high_active_asking_distinctive_identity_gap`。
- 保留合理高價車款：若 identity 本身包含 Godzilla / RLC / STH / Premium 等高價訊號，仍可接受並附既有 risk flag；避免把 Hot Wheels 市場中確實昂貴的熱門 casting/variant 一刀切排除。
- 本地速度量測：對目前 1,640 筆 real noisy scan evidence 逐筆跑 deterministic verifier，總耗時約 37ms、平均約 0.023ms/row；live scan 通常只有數十筆 evidence，因此新增 guard 對返回時間幾乎不可感。
- 新增 `docs/evidence/ai-evals/runtime-evidence-fast-guard.md` 記錄 dataset 結論、runtime 決策、速度理由與 follow-up。
- 驗證：focused evidence relevance unittest PASS（17 tests）；後續仍需跑 evidence relevance eval 與 broader backend tests。
