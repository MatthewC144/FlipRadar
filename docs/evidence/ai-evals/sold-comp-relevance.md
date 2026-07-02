# Sold Comp Relevance Eval

> 最後更新：2026-07-01  
> 狀態：**LIVE HUMAN-LABELED EVAL PROVISIONAL FAIL**

## 目的

量測Apify sold listing title經production `identity_match >= 0.75`與`sold-title-v1`排除規則後的precision、recall、F1與錯誤案例。此評測不呼叫Apify、不讀token，也不把synthetic fixture當成live準確度證據。

## Dataset contract

- JSONL；每行符合[`schema.json`](../../../evals/comp-relevance/schema.json)。
- 每筆包含candidate name、listing title、人工`expected_relevant`與不含個資的stable case ID。
- 真實驗收集最低100筆，涵蓋至少10個carded Hot Wheels品項；每個品項至少3筆relevant與3筆hard negative。
- Best Offer、非USD及malformed item在adapter normalization層另行測試，不混入title relevance分母。
- 建議雙人覆核歧義標籤；未完成一致性處理前不得調整production threshold。

## 執行

```bash
PYTHONPATH=services/agent/src:packages/contracts/generated/python \
services/agent/.venv/bin/python -m flipradar_agent.comp_relevance_eval \
<human-labeled.jsonl>
```

報告只輸出aggregate metrics與false-positive／false-negative case IDs，不輸出credential或provider payload。

### Live labeling queue

`candidates.json`保存10個Mattel官方商品名、product code與官方來源。採樣器每個candidate最多執行一次既有bounded Actor query，10次的程式費用硬上限合計US$1.30：

```bash
PYTHONPATH=services/agent/src:packages/contracts/generated/python \
services/agent/.venv/bin/python -m flipradar_agent.comp_relevance_sample \
evals/comp-relevance/candidates.json \
evals/comp-relevance/live-labeling.tsv
```

TSV只保存candidate、Mattel code、listing title、stable case ID及空白人工標籤；不保存sold price、provider ID、token、frame或完整response。`expected_relevant`必須由人工填`true`／`false`後才能轉成正式eval JSONL。

### 2026-07-01 live sampling result

- 執行10個bounded Actor queries；程式宣告的最大總費用US$1.30。
- 8個queries成功，產生137筆去重後待標註titles。
- `HRV90` Hummer H1與`HKC76` Lamborghini Reventon Roadster回`COMP_TIMEOUT`；未在未新增預算下重試。
- 每品項筆數：JBM16 16、JKD84 14、JKD83 17、HRV77 20、HRV70 18、JBL17 20、JBL95 12、HRT57 20。
- TSV欄位數、case ID唯一性與敏感字串scan PASS；輸出不含sold price、provider reference、frame或token。
- [人工標註工作簿](../../../outputs/task40/sold-comp-relevance-labeling.xlsx)含`true/false`下拉、完成度公式與10個Mattel官方來源；其137筆已完成首輪標註，後續結果如下。

### 2026-07-01 human labels and production evaluation

- Artifact-tool重新匯入137筆：96 relevant、41 irrelevant；受保護欄位與原TSV逐列一致，case ID無重複。
- Excel將`true/false`保存為布林數值`1/0`；匯入器只接受`true/false`、`1/0`四種精確表示，其他值fail closed。
- Production `identity_match>=0.75`＋`sold-title-v1`結果：TP 57、FP 19、FN 39、TN 22。
- Precision `0.7500`、recall `0.5938`、F1 `0.6628`：**FAIL / 不可直接用於max-bid production decision**。
- Ground-truth spot-check發現exact-product rubric疑義：例如Mercedes W15 #44候選中，#63、lot/2-pack與mainline titles被標為relevant。需第二次人工audit，不得以目前labels調低threshold或訓練matcher。
- 覆蓋仍只有8品項；HRV90與HKC76尚無samples。完整可重跑摘要見`evals/comp-relevance/live-result.json`。

### Independent second review

- 從19 false positives與39 false negatives產生58筆disagreement queue。
- 工作簿不顯示production prediction、identity score或錯誤類別，只顯示candidate、listing title與目前label，降低confirmation bias。
- `Second Review`欄只接受`true/false`；rubric要求exact casting/model、series/tier、driver/team/number或named variant，以及單一packaged/card-appropriate unit。
- Wrong variant、mainline/premium mismatch、lot、2-pack、bundle、loose或accessory皆標false。
- 58/58已完成；Artifact-tool匯入時驗證受保護欄位、case ID與首輪label逐列一致，18筆變更、40筆維持。
- 二審後labels為78 relevant／59 irrelevant；production結果TP 57、FP 19、FN 21、TN 40。
- Precision `0.7500`、recall `0.7308`、F1 `0.7403`：recall與F1改善，但precision未改善，仍為**provisional FAIL**。
- 仍有8筆relevant labels直接命中single-carded-unit排除語意：2個lot、2個multipack、1個loose、3個protector。已產生8筆最終policy adjudication工作簿；完成前不得凍結ground truth。
- 完整二審結果見`evals/comp-relevance/live-reviewed-result.json`；HRV90與HKC76仍缺samples。

### Policy adjudication and final provisional result

- 8/8筆裁決已填入；Excel以`1/0`保存，匯入器正規化為boolean。受保護欄位逐列一致，case ID無重複。
- 3筆改為false、5筆維持true；最終labels為75 relevant／62 irrelevant。
- Production結果TP 56、FP 20、FN 19、TN 42；precision `0.7368`、recall `0.7467`、F1 `0.7417`，仍為**provisional FAIL**。
- 5筆true政策例外皆已補Notes；8/8裁決具可追溯理由，ground-truth audit的缺理由問題已解除。
- Notes揭露taxonomy混淆：部分理由是在判斷「搜尋結果包含candidate」，但valuation需要判斷「此成交價可直接與單一卡裝商品比較」。後續eval應拆成`candidate_match`與`valuation_eligible`兩軸，不能再以單一`expected_relevant`同時表示兩件事。
- 52個backend/security/eval tests PASS；XLSX壓縮完整性、137行strict JSONL與敏感字串scan PASS。
- 可重跑摘要見`evals/comp-relevance/live-final-result.json`；HRV90與HKC76仍缺samples。

## Acceptance rubric

本輪先固定reporting protocol，不假造live gate。人工labels已完成首輪、58筆blind二審與8筆具理由的policy裁決；仍需把identity relevance與valuation eligibility拆成兩軸，並補齊10品項後才能凍結可用於估值的ground truth。之後再由產品確認precision／recall門檻。基於錯誤comp會直接污染max bid，建議優先要求valuation precision，但未確認前不得把建議值寫成PASS標準。現行單軸heuristic的precision 0.7368不足以宣稱quality PASS。

## Harness evidence

Synthetic fixture刻意包含一筆高token-overlap hard negative。Runner正確回報：

- sample count：4
- precision：0.5
- recall：1.0
- false-positive case：`false-positive-overlap`

這證明runner可揭露目前heuristic的已知弱點，不代表production資料品質為0.5。

## Two-axis v2 remediation

Policy rationale後新增`schema-v2.json`與獨立v2 runner；v1資料與runner保留為歷史證據，不就地改寫。v2強制：

- `expected_candidate_match`與`expected_valuation_eligible`皆為boolean。
- `valuation_eligible=true`必須蘊含`candidate_match=true`。
- 未知欄位、重複case ID、invalid implication皆fail closed。
- Candidate prediction只使用production identity threshold；valuation prediction另加production sold-title eligibility policy。

4筆synthetic fixture結果：

- Candidate match：TP 2、FP 1、FN 0、TN 1；precision 0.6667、recall 1.0、F1 0.8。
- Valuation eligible：TP 1、FP 1、FN 0、TN 2；precision 0.5、recall 1.0、F1 0.6667。
- 同一筆token-overlap hard negative在兩軸皆被正確揭露為false positive；2-PK candidate則只在valuation軸被排除。

137筆blind雙軸工作簿不顯示model prediction、identity score或v1 label；兩軸皆提供`true/false`下拉、完成度、invalid implication與Notes。Backend/security/eval共55 tests PASS；工作簿公式error scan、兩頁視覺QA與XLSX壓縮完整性PASS。

### 2026-07-01 confirmed-rule labels and live v2 result

- Candidate Match依使用者指示直接複用final human labels：75 true／62 false。
- Valuation Eligible先要求candidate=true，再排除listing title的`lot`、`2-pack/2-pk`、`pick your`、`choose your`；candidate name本身明示相同型態時例外。
- 17筆title命中排除詞；其中16筆candidate本已false，因此實際額外將1筆2-PK case標為valuation false。
- Valuation labels為74 true／63 false；137/137完成，invalid implication為0。
- Candidate metrics：TP 60、FP 24、FN 15、TN 38；precision 0.7143、recall 0.8、F1 0.7547。
- Valuation metrics：TP 56、FP 20、FN 18、TN 43；precision 0.7368、recall 0.7568、F1 0.7467。
- 結果仍為**provisional FAIL**：production heuristic品質不足，且只有8/10品項。完整摘要見`evals/comp-relevance/live-v2-result.json`。

### sold-title-v2 remediation result

- 保留`sold-title-v1`供v1歷史結果重跑；production valuation與v2 evaluator共用版本化`sold-title-v2`。
- v2排除lot、2-pack/2-pk、2-car pack、pick your與choose your；candidate name明示同型態時例外。
- Identity threshold固定0.75，candidate metrics不變：precision 0.7143、recall 0.8、F1 0.7547。
- Valuation改善為TP 60、FP 16、FN 14、TN 47；precision 0.7895、recall 0.8108、F1 0.8000。
- 相較remediation前，valuation增加4 TP、減少4 FP與4 FN；未透過調低threshold換取recall。
- 完整backend/security/eval 56 tests PASS。結果仍為**provisional FAIL**：identity profile／alias尚未結構化，且coverage只有8/10品項。

### Structured identity profile development result

- Candidate contract新增optional `identity_anchors`／`identity_aliases`；schema限制各12項、每項64字元，matcher亦在runtime截斷至相同邊界。
- 有profile時，所有anchor phrase命中或任一alias phrase完整命中才給1.0；profile miss為0.0，不退回generic overlap。無profile才維持既有token overlap與0.75 threshold。
- Apify normalization與v2 evaluator共用同一matcher；profile manifest strict拒絕unknown fields、duplicate candidate、空profile與超界字串。
- 8品項development manifest結果：candidate TP73／FP20／FN2／TN42，precision 0.7849、recall 0.9733、F1 0.8690。
- 搭配sold-title-v2：valuation TP72／FP15／FN2／TN48，precision 0.8276、recall 0.9730、F1 0.8944。
- Contract drift 1、frontend 14、backend/security/eval 59與contracts/extension typecheck PASS。
- **不可當作holdout或G3 PASS**：profiles是在檢視同一137筆／8品項dataset後建立；HRV90、HKC76仍缺樣本，且Mercedes／Sauber／Meyers標籤仍有variant ambiguity。完整摘要見`evals/comp-relevance/live-v2-profiled-dev-result.json`。

### HRV90／HKC76 bounded holdout retry

- 使用者授權只對兩個缺失品項各查一次，總費用硬上限US$0.26。
- HRV90成功取得27筆去重titles；HKC76再次`COMP_TIMEOUT`。未追加重試。
- TSV與工作簿只含stable case ID、candidate、Mattel code與listing title；不含價格、token、provider payload或frame。
- HRV90 blind雙軸工作簿不顯示prediction、identity score、development profile或既有labels；產生時0/27，後續完成結果如下。
- Coverage由8/10提升至9/10品項；HKC76仍缺資料，因此Task 40／G3保持FAIL。

### HRV90 independent holdout result

- Artifact-tool匯入27/27雙軸labels；6 candidate/valuation true、21 false，invalid implication 0，受保護欄位逐列一致。
- Frozen no-profile fallback與sold-title-v2結果：兩軸皆TP 5、FP 0、FN 1、TN 21；precision 1.0、recall 0.8333、F1 0.9091。
- 唯一FN title只寫`Terra Trek 1:64 Die-Cast Real Riders Truck/SUV`，未明示Hummer H1；未為此case調低threshold或事後修改matcher。
- Dev profile manifest在HRV90上命中0 cases，因此這是fallback holdout PASS，不是structured-profile泛化PASS。
- Coverage為9/10；HKC76仍缺資料。完整摘要見`evals/comp-relevance/hrv90-holdout-result.json`。

### JHW21 replacement holdout pre-registration

- HKC76連續兩次`COMP_TIMEOUT`後，選定Mattel官方`Hot Wheels Boulevard Koenigsegg CC850`（JHW21）作為第10個替代品項。
- 查詢與人工labels產生前，candidate manifest及structured profile已於`2026-07-01T18:21:13Z`凍結；profile固定為anchors `koenigsegg`＋`cc850`、無aliases。
- Candidate SHA-256：`8c0f1a1926b1ad097bf8d16e38d09788b34004f6bfffbfb28e0ac3021b7502da`。
- Profile SHA-256：`fb5ccad4f072a69f4b51b80e526f6d42ba353ed05e0aa5af00f4334d7ecce413`。
- 兩份manifest已通過production sampling/profile strict loaders；registration保存pre-query assertions：`query_executed=false`、`label_data_seen=false`、授權US$0.00。
- 使用者隨後明確授權單次最高US$0.13；查詢成功取得18筆去重titles、0 errors，輸出不含價格、token、provider payload或frame。
- Blind雙軸工作簿不顯示prediction、identity score或pre-registered profile；18/18 labels已完成。

### JHW21 pre-registered profile holdout result

- Candidate labels為17 true／1 false；Valuation labels為14 true／4 false；invalid implication 0，protected fields逐列符合採樣TSV。
- 一筆`Sealed Lot of 2`原被標為valuation true，依使用者先前confirmed lot exclusion校正為false並在工作簿留下Note；Candidate Match維持true。
- Pre-registered profile涵蓋18/18 cases。Candidate TP17／FP0／FN0／TN1，precision／recall／F1均為**1.0**。
- Valuation TP14／FP1／FN0／TN3，precision **0.9333**、recall **1.0**、F1 **0.9655**。
- 無profilefallback的candidate F1為0.9697、valuation F1為0.9286；pre-registered profile改善candidate recall且未增加identity FP。
- 唯一valuation FP為五車`Set`；`sold-title-v2`尚未排除set/multipack。為避免holdout contamination，本輪不修改policy，finding留待獨立資料驗證的下一版本。
- 137筆development＋27筆HRV90 fallback holdout＋18筆JHW21 profile holdout合計**182筆／10品項**，Task 40 coverage完成。G3仍因live recognition、Apify cold timeout與真實frame golden eval維持FAIL。
- 完整backend/security/eval **60 PASS**；JSONL strict loader、profile/fallback重跑、工作簿公式／視覺／壓縮完整性及敏感資料scan PASS。
