# Fliper MVP — Evidence Log

> 最後更新：2026-07-01  
> 模式：Lightweight Industrial MVP / Lean Industrial  
> Verdict：**FAIL — M1–M10 fixture scope完成；live quality gates未通過**

## 目前狀態

[MVP brief M1–M10](../../specs/manual-scan-valuation-poc/mvp-brief.md) 已勾選完成。M9包含unpacked production Chrome degraded path、隔離fixture complete path與241.0ms cold第一掃。Sold-comp離線閉環已達182筆／10品項，JHW21 pre-registered profile holdout通過；M10 review仍維持FAIL，因live CV、Apify cold latency及真實frame golden eval未通過。

## Evidence checklist

| 類別 | 狀態 | 命令／環境 | 結果連結 |
|---|---|---|---|
| Workspace build | PASS | `node_modules/.bin/vite build` from `apps/extension/` | Vite 8.0.16；content script 6.66 kB、service worker 1.16 kB |
| Agent package build | PASS | `uv build --project services/agent` | Uvicorn 0.49.0 locked；wheel/sdist成功 |
| Typecheck | PASS | `pnpm typecheck` | M3 後 workspace run |
| Lint | NOT RUN | TBD | TBD |
| Contract/unit tests | PASS | direct repo scripts（pnpm非互動modules檢查阻擋） | Contract drift PASS；backend/security/eval tests 48、frontend tests 14 |
| Agent fixture/API + graph tests | PASS | `pnpm test` | Fixture health/scan；recognition/comp/valuation adapters；三 nodes；complete/degraded/auto |
| Demo recognition adapter | PASS | `pnpm test` | Known confirmed/uncertain、unknown unsupported、checksum tamper reject；API/health mode與adapter ID |
| eBay adapter mock suite | PASS | `pnpm test` | Env-only client credentials、token cache、401 refresh once、429、timeout、malformed、no-data、missing credentials |
| eBay payload/normalization contract | PASS | `pnpm test` | Image Base64 payload、marketplace header、active_asking/current_bid與provider provenance |
| Apify adapter mock suite | PASS | Python unittest | Bearer auth、bounded keyword、frame non-disclosure、sold mapping、Best Offer/non-USD排除、errors、malformed/oversize |
| Apify sold evidence contract | PASS | Contract drift + Python unittest | `sold_transaction/sold_item_price`、`sold_at`、provider provenance |
| Comp port graph integration | PASS | Python unittest | LangGraph以`CompQuery(frame,candidate)`呼叫可替換provider |
| Sold valuation policy | PASS | Python unittest | eligibility/title filters、≥3、Tukey IQR、linear quantiles、profit/max bid、determinism、0.90 cap |
| Graph valuation routing | PASS | Python unittest | sold complete、insufficient-sold degraded、provider-timeout degraded且無stale valuation |
| Decision panel states | PASS | Vitest | complete sold fields、bid validation、provenance、degraded unavailable、generation gate |
| Extension unit tests | PASS | direct Vitest | Trusted click、capture、bid/production transport、isolated E2E proxy、decision states、session pairing；14 PASS |
| Production／E2E bundle isolation | PASS | Vite production + e2e builds、manifest inspection | Production無8877權限/proxy；`dist-e2e`明示local fixture且只允許8877 |
| Extension bundle structure | PASS | `pnpm build` artifact inspection | `dist` 含 manifest；content script/service worker self-contained、無 shared import |
| In-app browser fixture E2E | PASS / constrained | local fixture video + runtime-message proxy + Agent | capture→bid→sold valuation→panel；34.6ms internal fixture elapsed |
| Chrome E2E fixture flow | PASS / cold | unpacked isolated `dist-e2e`；native click；Agent/server restart＋session rotation | bid $5；sold $35–45；profit $16.30；max bid $10.83；state complete；241.0ms |
| Chrome Whatnot manual degraded flow | PASS / constrained | unpacked production extension；native click；real playing video | capture→service worker→paired Agent→degraded panel；HTTP 200；demo recognition誠實拒絕live frame |
| Loopback auth/request limits | PASS | Python unittest | not-ready fail closed；Host/Origin/session；request/metadata/frame limits |
| Secret/permission/network/no-transaction gates | PASS | Python unittest | exact manifest allowlist、repo token scan、URL allowlist、no transaction/repo crawler |
| Live eBay smoke | NOT RUN / no credential | Production credential未提供 | 不宣稱 live capability |
| Live Apify connectivity | PASS | 10-result bounded smoke；60s diagnostic budget | 5,292ms；9 normalized sold evidence；token未輸出 |
| Live Apify cold `<10s` | FAIL / retry evidence mixed | 首個8s attempt | 8,129ms `COMP_TIMEOUT`；第二次5,292ms不可抹除cold failure |
| Live Apify data quality | NOT READY | `Hot Wheels Porsche 911 Rallye carded` | US$1.99–49.00；需identity、loose/lot與outlier controls |
| Sold-comp relevance harness | PASS / synthetic | production policy + strict JSONL synthetic eval | 4 synthetic cases；precision 0.5、recall 1.0；刻意揭露1個hard-negative false positive，不可外推 |
| Live relevance eval | FAIL / provisional | 137 labels／8 products；58-case blind review＋8 reasoned policy adjudications | precision 0.7368、recall 0.7467、F1 0.7417；identity與valuation taxonomy待拆分；2 products missing |
| Two-axis relevance v2 | HARNESS PASS / LIVE FAIL | strict v2 schema＋sold-title-v2＋137 labels | candidate P/R/F1 0.7143/0.8/0.7547；valuation 0.7895/0.8108/0.8000；8/10 products |
| Structured identity profiles | DEV PASS / NOT HOLDOUT | optional bounded anchors/aliases；8 dev profiles | candidate F1 0.8690；valuation F1 0.8944；same-set development only |
| HRV90 holdout | FALLBACK PASS / PROFILE NOT RUN | 27 blind labels；frozen no-profile matcher | candidate/valuation P/R/F1 1.0/0.8333/0.9091；profile目的由JHW21替代 |
| JHW21 holdout | PROFILE HOLDOUT PASS | query前凍結profile；18 blind labels | candidate P/R/F1 1.0/1.0/1.0；valuation 0.9333/1.0/0.9655 |
| Sold-comp coverage | COMPLETE | 137 development＋27 HRV90＋18 JHW21 | 182 labels／10 products；唯一新finding為`set/multipack` title FP |
| Representative cold fixture run | PASS / fixture-only | Agent restart後browser click | 34.6ms click→final；不含live CV/Apify |
| QA review | FAIL verdict / PRODUCED | 2026-07-01 requirement coverage review | [review.md](../../specs/manual-scan-valuation-poc/review.md) |

## Known limitations / deferred

- Unpacked Chrome已跑通真實Whatnot degraded path與隔離fixture complete path；重啟後第一掃為241.0ms。
- M4 只證明明確標記的 synthetic demo recognition；live CV/model仍為 `NOT RUN / deferred`。
- M5 只證明 eBay OAuth/Browse adapter mock behavior與normalization；live eBay仍為 `NOT RUN`。
- M5A live smoke證明API可連線及正常化；一次8秒timeout與價格高度分散，表示cold latency和估值資料品質仍未通過。Community Actor的持續availability、準確度及合規狀態不受本專案背書。
- M6 policy controls已由fixtures驗證，並已對137筆live labels執行precision/recall evaluation；目前precision 0.7368，不能把unit PASS誤稱為live valuation accuracy。
- Relevance runner與schema已建立；三份人工資料合計182筆／10品項。前137筆為development evidence，HRV90為fallback holdout，JHW21為pre-registered profile holdout，角色不得混稱。
- JHW21唯一valuation FP是五車`Set`；需在新的獨立資料上驗證`set/multipack` policy，不能使用本holdout立即調參。
- Fixture backend/API/graph paths不代表 live provider或 live frame capture可用。
- Live CV與live eBay仍為`NOT RUN`；Chrome fixture cold E2E已PASS；Apify connectivity已跑，但live cold latency FAIL、data quality NOT READY。
- Full model supply-chain、security threat、capture matrix、golden dataset與performance evidence依 [MVP brief](../../specs/manual-scan-valuation-poc/mvp-brief.md) deferred。
- 核心 flow、Chrome E2E、manual flow、live provider與 cold latency不得在沒有實際命令、環境與結果的情況下改為 PASS。

## 下一步

1. 建立合法真實frame，重跑live recognition與真實carded Hot Wheels golden eval。
2. 解決Apify live cold timeout後重新產生QA verdict；fixture與離線relevance PASS不自動放行G3。
