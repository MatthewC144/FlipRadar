# Manual Scan Valuation PoC — Tasks

> 狀態：**Confirmed — 使用者於 2026-06-29 確認**  
> Requirements：[requirements.md](./requirements.md)（Confirmed）  
> Design：[design.md](./design.md)（Confirmed / architect APPROVE / security APPROVE）  
> 原則：每項 task 是一次可獨立提交並附測試／驗證證據的原子變更；不得超出 PoC scope。

## 執行閘門

- Task 1–7 是 design §14 的 **Build preconditions**；Task 7 未 PASS 前，Task 8 之後不得開始。
- Security APPROVE 的 nonblocking clarifications 已拆入 Task 5、10–12、19–20、28、31。
- 任一 precondition FAIL：停止相依 tasks，回 Phase 1 更新 design；不得自行換模型、crawler、provider 或降低門檻。
- 每個 task 完成時只勾選自身 checkbox，附實際測試命令／結果；不得順手實作下一項。

## A. Build preconditions（全部阻擋）

- [ ] 1. 建立 immutable model/catalog artifact dossier 並取得核准 _(→R7,R28,R31,R38)_
  - **依賴**：無。
  - **變更檔案**：`docs/evidence/model-supply-chain/manifest.*`、`docs/decisions/ADR-model-artifact.md`。
  - **驗收標準**：`backend` 建立每個 artifact 的 publisher、repo、immutable revision、exact `.safetensors` filename、SHA-256、code/weights/data license、usage/redistribution限制與review metadata；禁止 floating tag、runtime download、pickle/joblib/`torch.load`；`security` 負責審查並明確簽核，`doc_curator` 只保存已形成的 dossier、簽核與決策，不得代替授權判斷。
  - **指派 agent**：`backend`（`security` 審查簽核，`doc_curator` 保存產物）。

- [ ] 2. 驗證 CPU cold recognition 可落在 3,000 ms budget _(→R7,R8,R11,R36,R38)_
  - **依賴**：Task 1。
  - **變更檔案**：`spikes/recognition-benchmark/`、`docs/evidence/performance/recognition-cold.md`。
  - **驗收標準**：在 B10 指定機器以 approved artifact、lazy load、固定 catalog version 執行逐樣本 benchmark，記錄 p50/p95/max、memory與失敗；max ≤3,000 ms 且無預熱。超標即 FAIL 並回 design。
  - **指派 agent**：`performance`（由 `backend` 提供最小 benchmark entrypoint）。

- [ ] 3. 驗證 eBay production access、marketplace、scope 與 quota _(→R12,R13,R14,R16,R27,R35)_
  - **依賴**：無。
  - **變更檔案**：`spikes/ebay-access/`、`docs/evidence/providers/ebay-readiness.md`。
  - **驗收標準**：server env client credentials 可取得 Application token；production OAuth/Browse exact host/path、最小 scope、`search_by_image`、marketplace與 quota均驗證；報告不含 secret/token；失敗不得改 crawler。
  - **指派 agent**：`backend`（諮詢 `security`）。

- [ ] 4. 驗證 direct canvas／tabCapture 的 video ROI 與權限必要性 _(→R1,R2,R3,R5,R29,R30,R36)_
  - **依賴**：無。
  - **變更檔案**：`spikes/frame-capture/`、`docs/evidence/browser/frame-capture-matrix.md`。
  - **驗收標準**：在真實 Whatnot 測試頁覆蓋 DPR、zoom、letterbox、fullscreen、video switch、iframe、PiP、transform/filter/occlusion；不確定案例全部 fail-closed；證明 direct canvas 是否足夠，若足夠則設計上移除 `tabCapture`，否則記錄其必要性與 Chrome indicator。
  - **指派 agent**：`frontend`（由 `qa` 保存矩陣，諮詢 `security`）。

- [ ] 5. 驗證 canonical loopback pairing 能抵禦 local web threats _(→R1,R4,R26,R27,R28,R32,R34,R35)_
  - **依賴**：無。
  - **變更檔案**：`spikes/loopback-security/`、`docs/evidence/security/loopback-threat-suite.md`。
  - **驗收標準**：覆蓋 DNS rebinding、Host/Origin/proxy spoof、preflight bypass、pair brute force/replay/expiry、token timing/restart、iframe/sender spoof、duplicate/parallel/rate/slow-body；canonical `127.0.0.1:8765` + pinned extension ID方案無 High/Critical。
  - **指派 agent**：`backend`（由 `security` 審查，`doc_curator` 保存結論）。

- [ ] 6. 整理 golden data rights policy 並取得 data steward + security 核准 _(→R29,R30,R31,R37,R38)_
  - **依賴**：無。
  - **變更檔案**：`docs/evidence/data-governance/golden-rights-policy.md`、`evals/manifests/schema.*`。
  - **驗收標準**：`doc_curator` 策展並整理 source owner、license/consent、allowed use、redistribution、repo visibility、retention、delete trigger、backup purge SLA及不可逆 redaction雙人 review規則，但不判斷權利是否成立；使用者指定的 data steward 必須核准資料權利/用途，`security` 必須核准 privacy/security controls，兩者簽核缺一即 FAIL；未授權資料只允許 controlled pointer。
  - **指派 agent**：`doc_curator`（data steward + `security` 為核准者）。

- [ ] 7. 判定並記錄全部 Build preconditions gate _(→R2,R7,R12,R27,R31,R36,R38)_
  - **依賴**：Task 1–6。
  - **變更檔案**：`docs/decisions/`、`docs/evidence/build-preconditions/manual-scan-poc.md`、`docs/PROJECT-LOG.md`。
  - **驗收標準**：逐項連結 Task 1–6 證據並給 PASS/FAIL；Build unblocked前，必須連結由 `doc_curator` 捕捉且已存在於 `docs/decisions/` 的 G1 decision record，內容完整含取捨、10x選項、最失敗點與六維評分；只有上述文件及 Task 1–6 全 PASS 才可解除阻擋，任何例外、waiver或降低門檻均判 FAIL。
  - **指派 agent**：`doc_curator`。

## B. Contracts 與安全基礎

- [ ] 8. 建立已鎖版的 monorepo/toolchain 骨架 _(→R28,R36)_
  - **依賴**：Task 7 PASS。
  - **變更檔案**：root workspace/lockfiles、`apps/extension/`、`services/agent/`、`packages/contracts/`、test config。
  - **驗收標準**：Node/Python版本符合 design，lockfile完整；空骨架 typecheck/lint/test全綠；沒有 Spring Boot/MCP/Redis/DB或未核准網路依賴。
  - **指派 agent**：`task_executor`。

- [ ] 9. 建立 JSON Schema authored source 與 generated TS/Pydantic contracts _(→R4,R8,R12,R14,R17,R22,R24,R32)_
  - **依賴**：Task 8。
  - **變更檔案**：`packages/contracts/schema/`、generated TypeScript/Pydantic artifacts、contract fixtures/tests。
  - **驗收標準**：涵蓋 request、complete/degraded results、Recognition/Comp/PriceEvidence、Money、BasisInterval、ValuationResult、StageTiming、errors與 null/unavailable invariants；generation zero-diff drift test與跨語言 positive/negative fixtures全綠。
  - **指派 agent**：`backend`。

- [ ] 10. 實作 pre-body ASGI guard、pair/session 與 stateless CORS policy _(→R1,R4,R26,R27,R28,R32,R34,R35)_
  - **依賴**：Task 9。
  - **變更檔案**：Agent HTTP boundary、pair/session module、outer-guard tests。
  - **驗收標準**：body parse前驗 exact Host/Origin/method/path/custom header/session並拒 proxy headers；pair challenge/token符合 TTL/single-use/HMAC/constant-time/restart規則；no cookies/HTTP auth/Allow-Credentials，OPTIONS exact、responses `no-store`；未授權大 body時 multipart/parser/CV/graph/eBay calls皆 0。
  - **指派 agent**：`backend`。

- [ ] 11. 建立 isolated recognition worker 的安全 IPC 與生命週期 _(→R7,R11,R28,R34,R35)_
  - **依賴**：Task 1、8、9、10。
  - **變更檔案**：`services/agent/recognition/worker/`、IPC schemas、worker lifecycle tests。
  - **驗收標準**：同一 Agent deployment內 child使用 clean env allowlist、無 secrets/network/FD、core dump off、safe cwd/private temp、data-only versioned/size-limited IPC；parent雙向驗證；hang/OOM/crash會 kill+reap/cleanup並回 recognition degraded，parent維持可用。
  - **指派 agent**：`backend`。

- [ ] 12. 建立 streaming image ingress、parser isolation 與 frame disposal _(→R2,R3,R11,R29,R30,R34,R35)_
  - **依賴**：Task 10、11。
  - **變更檔案**：scan upload/parser modules、malicious image fixtures/tests。
  - **驗收標準**：buffer前 enforcing 5 MiB frame/16 KiB metadata/5.25 MiB total、2 unique multipart parts、header/read/concurrency limits；只收單幀 JPEG/WebP，拒 animated/polyglot/metadata bombs；normalize/re-encode/strip metadata；所有成功/失敗 paths清 buffer/temp。
  - **指派 agent**：`backend`。

## C. Agent 核心迴圈

- [ ] 13. 實作 provider-neutral RecognitionPort 與 approved embedding adapter _(→R7,R8,R9,R10,R11,R38)_
  - **依賴**：Task 1、2、11、12。
  - **變更檔案**：`services/agent/recognition/`、catalog loader、unit tests。
  - **驗收標準**：只載入 digest-verified safetensors/data-only catalog；輸出排序 Top-3、stable item ID、`[0,1]` confidence、model/catalog version；<0.80 abstain；unsupported/error/timeout mapping正確；無 runtime download。
  - **指派 agent**：`backend`。

- [ ] 14. 建立三節點 LangGraph 與 deterministic degraded routing _(→R6,R9,R10,R11,R15,R16,R17,R32,R33,R35)_
  - **依賴**：Task 9、10、13。
  - **變更檔案**：graph state/nodes/router、graph tests。
  - **驗收標準**：固定 `recognize_item → retrieve_comps → calculate_valuation`，provider/evidence不在 graph branch；uncertain/error/insufficient routes停止後續 calls；internal errors依 priority選唯一 public error；三 node telemetry可觀測。
  - **指派 agent**：`backend`。

- [ ] 15. 實作 eBay OAuth parent client 與 token lifecycle _(→R16,R27,R28,R35)_
  - **依賴**：Task 3、7、10。
  - **變更檔案**：Agent eBay OAuth client、config/readiness、tests。
  - **驗收標準**：production/sandbox host pair不混用、TLS/no redirect/no proxy env、最小 scope；token `expires_in-60s`、single-flight refresh、401 refresh/replay一次；secret/token不進 child/extension/log/fixture。
  - **指派 agent**：`backend`。

- [ ] 16. 實作 provider-neutral CompProviderPort 與 eBay image-search adapter _(→R12,R13,R14,R15,R16,R35)_
  - **依賴**：Task 9、14、15。
  - **變更檔案**：`services/agent/comp/`、eBay adapter fixtures/tests。
  - **驗收標準**：port是 `CompQuery → CompResult<PriceEvidence>`；`search_by_image`只在 adapter；provenance完整；active asking/current bid不混池，asking <3即 insufficient；auth/429/timeout/5xx/malformed error映射與 retry上限全綠。
  - **指派 agent**：`backend`。

- [ ] 17. 實作已確認 ValuationPolicy v1 與 basis-aware deterministic formulas _(→R17,R18,R19,R20,R21,R22)_
  - **依賴**：Task 9、16。
  - **變更檔案**：`services/agent/valuation/`、policy config、property/golden tests。
  - **驗收標準**：DC1–DC6 exact defaults、asking primary/current-bid supplemental、IQR/P25/median/P75、20% haircut、淨利/max bid/confidence cap 0.75 deterministic；回顯 effective parameters；無 contemplated bid時只 net profit unavailable。
  - **指派 agent**：`backend`。

- [ ] 18. 實作 server deadline、bounded attempts 與 sanitized telemetry _(→R11,R16,R32,R33,R34,R35,R36)_
  - **依賴**：Task 10、14–17。
  - **變更檔案**：deadline/telemetry modules、fake-clock tests。
  - **驗收標準**：server budget只被 untrusted client hint縮短；attempt timeout公式、429 no retry、`SERVER_DEADLINE_EXCEEDED`穩定；logs含 scan/node/timing/version但無 frame hash/pixels/PII/secret/provider raw response。
  - **指派 agent**：`backend`。

## D. Chrome Manual Scan

- [ ] 19. 建立最小 MV3 extension、固定 ID 與 permission/network gate _(→R1,R4,R5,R26,R28)_
  - **依賴**：Task 4、7、8、9。
  - **變更檔案**：`apps/extension/manifest.json`、public key config、build/unit/static gate tests。
  - **驗收標準**：pinned unpacked ID、no remote code、精確 Whatnot/loopback hosts；只有核准 permissions；無 cookies/webRequest/`<all_urls>`；CI 對新增 permission/host、交易/crawler依賴或 endpoint FAIL。
  - **指派 agent**：`frontend`。

- [ ] 20. 實作 Chrome-owned capture indicator 與 page-panel integrity guard _(→R1,R3,R23,R24,R32,R34)_
  - **依賴**：Task 19。
  - **變更檔案**：extension action badge/popup或side panel、integrity monitor/tests。
  - **驗收標準**：capture/progress/failure顯示在 Chrome-owned surface；page panel被移除/hidden/covered或geometry/message異常時 abort、清結果、顯示 `UI_INTEGRITY_FAILURE`；late response不能恢復 stale UI。
  - **指派 agent**：`frontend`。

- [ ] 21. 實作可信 Manual Scan、唯一 video 選擇與 direct canvas capture _(→R1,R2,R3,R4,R5,R29,R30)_
  - **依賴**：Task 4、19、20。
  - **變更檔案**：content script、FrameCapturePort direct adapter、unit/browser tests。
  - **驗收標準**：只接受 Shadow DOM trusted click且一次一 request；auto明確拒絕；只選唯一 top-level eligible video；iframe/PiP/transform/filter/occlusion/stale layout fail；不讀 pre-bid；frame request結束清 memory。
  - **指派 agent**：`frontend`。

- [ ] 22. 依 spike 結論實作或移除 tabCapture offscreen fallback _(→R2,R3,R29,R30,R34,R36)_
  - **依賴**：Task 4、19–21。
  - **變更檔案**：service worker/offscreen capture adapter、manifest permission、browser matrix tests。
  - **驗收標準**：若需要 fallback，user gesture→single-use stream、DPR/zoom/letterbox ROI、full-tab pixels只在 offscreen ImageBitmap、crop前無 Blob/upload、finally stop/clear/close；若不需要，完全移除 code與 permission。兩路皆通過 Task 4 matrix。
  - **指派 agent**：`frontend`。

- [ ] 23. 實作 extension pairing/session、scan idempotency 與 secure transport _(→R1,R4,R27,R28,R32,R35)_
  - **依賴**：Task 9、10、19。
  - **變更檔案**：extension service worker pairing/transport、message schemas/tests。
  - **驗收標準**：session token只存 `storage.session` TRUSTED_CONTEXTS且只由 SW加 header；驗 sender/tab/URL/schema/gesture nonce；scan/attempt ID、1 in-flight、rate limit、AbortController與restart re-pair全綠。
  - **指派 agent**：`frontend`。

- [ ] 24. 實作 9.5 秒 client watchdog 與 late-response suppression _(→R24,R32,R35,R36)_
  - **依賴**：Task 20、23。
  - **變更檔案**：extension scan controller/watchdog tests。
  - **驗收標準**：從 click起算，9.5s abort、9.8s前 render `CLIENT_DEADLINE_EXCEEDED`，先清 stale UI；以 scan/attempt ID忽略所有 late response；fake-clock tests確保 `<10s` final state。
  - **指派 agent**：`frontend`。

- [ ] 25. 實作成功、不確定與降級決策面板 _(→R8,R9,R22,R23,R24,R25)_
  - **依賴**：Task 9、20、24。
  - **變更檔案**：extension Shadow DOM panel、UI fixtures/tests。
  - **驗收標準**：只用 `textContent`、bounded strings、無外部 links；完整呈現 candidates/confidence/proxy intervals/scenario max bid/sample counts/retrieved time/haircut/assumptions/confidence；immutable「非 sold history」標籤與禁詞 tests；degraded/schema error清 stale金額。
  - **指派 agent**：`frontend`。

## E. Golden data、整合與驗收

- [ ] 26. 實作 controlled golden-ingest、manifest validator 與 connected-component split _(→R29,R30,R31,R37)_
  - **依賴**：Task 6、7、8。
  - **變更檔案**：`evals/manifests/`、ingest/validator tools、tests。
  - **驗收標準**：rights/redaction/signature/retention驗證；共享 lineage/source video/session即同 component/split；exact/perceptual dedupe；catalog/eval/negative分離；產品 scan無自動保存路徑，delete/backup tombstone流程可驗證。
  - **指派 agent**：`qa`（治理證據由 `doc_curator` 維護）。

- [ ] 27. 建立已授權 golden seed 與 negative set _(→R30,R31,R37,R38)_
  - **依賴**：Task 1、6、26。
  - **變更檔案**：approved `evals/fixtures/carded-hot-wheels/` 或 controlled pointers、signed manifests。
  - **驗收標準**：至少30 positive frames、10 items、每 item≥3、clear/glare/tilted非空，另至少10 unknown/out-of-scope negatives；無 cross-split lineage/near duplicate；每筆 checksum、label、rights與catalog/dataset version有效。
  - **指派 agent**：`qa`（`doc_curator` 驗治理 metadata）。

- [ ] 28. 建立完整 security regression gates _(→R3,R5,R11,R26,R27,R28,R29,R30,R34,R35)_
  - **依賴**：Task 10–12、15、19–23、26。
  - **變更檔案**：security test suites、secret/permission/capability reports。
  - **驗收標準**：H1/H2/M1–M8/L1–L4 threat/canary tests全綠；secret scan涵蓋 repo/fixtures/logs/extension bundle；parser、loopback、worker env、XSS、permission/network、no transaction/crawler static gates零 High/Critical/Medium blocker。
  - **指派 agent**：`qa`（諮詢 `security`；必要 fixture 由既有 backend/frontend 測試入口提供）。

- [ ] 29. 建立 Agent contract/integration suite _(→R6,R7,R11,R12,R13,R14,R15,R16,R17,R18,R19,R20,R21,R22,R27,R32,R33,R35)_
  - **依賴**：Task 13–18、27。
  - **變更檔案**：Agent integration tests、fake OAuth/eBay fixtures。
  - **驗收標準**：三 node、replaceable ports、OAuth/eBay errors、evidence provenance/basis separation、valuation formulas、deadline/telemetry與complete/degraded contracts全綠；沒有 live secret依賴。
  - **指派 agent**：`qa`。

- [ ] 30. 建立 Chrome→Agent 手動 Scan E2E suite _(→R1,R2,R3,R4,R5,R6,R8,R9,R10,R15,R22,R23,R24,R25,R29,R32,R36)_
  - **依賴**：Task 18、21–25、27、29。
  - **變更檔案**：Playwright/unpacked Chrome E2E tests、fixture live page。
  - **驗收標準**：真實 golden frame從可信 click→capture→recognition→references→valuation→UI跑通；auto/pre-bid/unsupported/uncertain/capture/provider/deadline/integrity降級皆驗證；一般 scan後無 frame殘留。
  - **指派 agent**：`qa`。

- [ ] 31. 驗證 cold E2E latency 與 recognition quality gates _(→R8,R9,R36,R37,R38)_
  - **依賴**：Task 2、27、30。
  - **變更檔案**：eval runner、`docs/evidence/performance/cold-e2e.md`、`docs/evidence/ai-evals/recognition.md`。
  - **驗收標準**：依 B10 每樣本重啟 Agent、只等 shallow readiness、無 model/OAuth/result prewarm；30 positive + negatives逐樣本報告；全部 click→final UI `<10s`、Top-1≥70%、Top-3≥90%、<0.80 abstain；FAIL不得調低門檻。
  - **指派 agent**：`performance`（quality assertions由 `qa`）。

- [ ] 32. 對照 R1–R38 執行最終 PoC 驗收並產生 review _(→R1,R2,R3,R4,R5,R6,R7,R8,R9,R10,R11,R12,R13,R14,R15,R16,R17,R18,R19,R20,R21,R22,R23,R24,R25,R26,R27,R28,R29,R30,R31,R32,R33,R34,R35,R36,R37,R38)_
  - **依賴**：Task 28–31。
  - **變更檔案**：`specs/manual-scan-valuation-poc/review.md`、coverage/result artifacts。
  - **驗收標準**：review含 Verdict、每個 R→test→result、security findings、latency/quality結果與失敗回退階段；單元/整合/E2E全綠且 security無 Critical/High/Medium blocker才可 PASS。
  - **指派 agent**：`qa`。

- [ ] 33. 追加 G2/G3 證據、決策演進與 PROJECT-LOG _(→R1,R6,R17,R26,R28,R31,R33,R36,R38)_
  - **依賴**：Task 7、28、31、32。
  - **變更檔案**：`docs/decisions/`、`docs/evidence/`、`docs/PROJECT-LOG.md`。
  - **驗收標準**：以 Task 7 已捕捉的首次 G1 decision record 為基線，只追加 G2/G3 的 Build precondition結果、實作期間決策演進、CI/coverage、security、AI eval、latency、golden rights與最終 verdict；不得把首次 G1 捕捉延後到本 task，所有連結可追溯且不含秘密/未授權 frame。
  - **指派 agent**：`doc_curator`。

## Requirement coverage matrix

| Requirements | Tasks |
|---|---|
| R1–R5 | 4, 5, 10, 19–25, 30, 32 |
| R6 | 14, 29, 30, 32 |
| R7–R11 | 1, 2, 11–14, 27–32 |
| R12–R16 | 3, 9, 14–16, 29, 32 |
| R17–R22 | 9, 14, 17, 29, 32 |
| R23–R25 | 20, 24, 25, 30, 32 |
| R26–R28 | 1, 3, 5, 10, 15, 19, 23, 28, 32 |
| R29–R31 | 4, 6, 12, 21–22, 26–28, 30, 32–33 |
| R32–R35 | 5, 10, 14, 18, 20, 23–24, 28–32 |
| R36 | 2, 4, 18, 22, 24, 30–32 |
| R37–R38 | 1–2, 6–7, 13, 26–27, 31–33 |

## Tasks 確認閘門

使用者已於 2026-06-29 確認：

1. Task 1–33 的範圍、順序、agent 指派與驗收標準；
2. Task 1–7 全部是阻擋性 preconditions；
3. 確認閘門已通過，可交由 `task_executor` 從 Task 1 開始；仍不得跳號越過未通過的依賴。

## 2026-06-30 confirmed amendment

- [x] 34. 建立Apify experimental sold-listings adapter _(→RA1–RA7)_
  - **依賴**：M4 recognition candidate、既有`CompProviderPort`。
  - **變更檔案**：authored/generated API contract、`services/agent/src/flipradar_agent/apify.py`、mock tests、MVP brief與docs。
  - **驗收標準**：canonical Actor API、Bearer env token、bounded keyword且不傳frame、sold provenance、Best Offer/non-USD排除、response/charge limits與stable error mapping全數由mock測試覆蓋；live smoke需分開記錄connectivity與data-quality verdict。
  - **指派 agent**：`backend`；security controls因external untrusted input觸發。
  - **結果**：2026-06-30 contract drift、27 backend tests（含LangGraph `CompQuery` integration與charge cap）、8 frontend tests、typecheck與build全綠；live connectivity PASS，data-quality待M6。

- [x] 35. 建立sold-basis valuation policy與LangGraph degraded routing _(→RA8,R17–R22)_
  - **依賴**：Task 34。
  - **變更檔案**：API contract、`valuation.py`、fixture/graph、policy與integration tests、MVP/docs。
  - **驗收標準**：identity/title/IQR後至少3筆sold evidence；deterministic P25/median/P75、profit/max bid/confidence與effective parameters正確；不足資料與provider failure不產生valuation。
  - **指派 agent**：`backend`。
  - **結果**：35 backend tests與8 frontend tests全綠；contract drift、typecheck與production build PASS。

- [x] 36. 完成sold decision panel與狀態安全UX _(→R23–R25,RA1,RA8)_
  - **依賴**：Task 35。
  - **變更檔案**：Extension manual scan request、decision formatter、Shadow DOM panel與frontend tests。
  - **驗收標準**：bid validation/transport、sold interval、profit/max bid、confidence、policy assumptions、experimental provenance、degraded unavailable、stale clear與late-response suppression均可測。
  - **指派 agent**：`frontend`。
  - **結果**：12 frontend tests與36 backend tests全綠；typecheck、contract drift與production build PASS。

- [x] 37. 建立MVP loopback與靜態安全gates _(→R26–R28,RA5–RA7)_
  - **依賴**：Task 36。
  - **變更檔案**：FastAPI middleware、Extension service worker/manifest、security gate tests、`.env.example`與pairing runbook。
  - **驗收標準**：未配對fail closed；Host/Origin/session/request limits在body parse前驗證；Chrome session storage與精確permissions；secret/network/no-transaction/no-repo-crawler gates全綠。
  - **指派 agent**：`backend`／`frontend`；security controls由主流程驗證。
  - **結果**：45 backend/security tests、13 frontend tests、contract drift、typecheck與production build PASS。

- [x] 38. 執行unpacked Chrome fixture E2E與cold smoke _(→R1–R25,R36)_
  - **依賴**：Task 37。
  - **變更檔案**：Uvicorn runtime lock、fixture video/runtime-message harness、M9 evidence。
  - **驗收標準**：unpacked Chrome以真實trusted click跑通capture→Agent→valuation→panel，並保存cold click→final結果。
  - **指派 agent**：`qa`。
  - **結果**：unpacked production extension真實Whatnot degraded path PASS；隔離`dist-e2e`完整fixture valuation path PASS。bid US$5.00時profit US$16.30、max bid US$10.83、state=`complete`；Agent與fixture server重啟、session輪替後第一掃cold elapsed **241.0ms**。

- [x] 39. 產生Lean MVP QA review與G3文件結論 _(→R1–R38,RA1–RA8)_
  - **依賴**：Task 37；允許在Task 38未完成時產生誠實FAIL review，但不得藉此豁免Task 38。
  - **變更檔案**：`specs/manual-scan-valuation-poc/review.md`、MVP brief、evidence、decision與PROJECT-LOG。
  - **驗收標準**：逐組追溯requirements→evidence→result，記錄實際回歸、blocking findings、deferred項目與回退階段；未滿足M9時結論必須FAIL。
  - **指派 agent**：主流程依Lean Industrial QA步驟執行；未宣稱獨立`qa` subagent簽核。
  - **結果**：2026-07-01 review完成後已隨M9證據修訂；contract drift 1、frontend 14、backend/security/eval 48、typecheck、Extension production/E2E builds與manifest isolation PASS。M9 fixture scope已完成；live CV、Apify cold/data quality及人工golden eval仍未通過，故G3 **FAIL**。

- [x] 40. 建立sold-comp relevance離線評測閉環 _(→R12–R22,RA1–RA8)_
  - **依賴**：Task 39的live data-quality finding。
  - **變更檔案**：production共用identity/title判定、`comp_relevance_eval.py`、JSONL schema、synthetic harness tests與`docs/evidence/ai-evals/`。
  - **驗收標準**：runner使用與production相同的0.75 identity及title policy，嚴格驗證標註資料，輸出confusion matrix、precision、recall、F1與錯誤case IDs；synthetic harness全綠。至少100筆／10品項的人工標註live set執行前保持未完成，不得宣稱quality PASS。
  - **指派 agent**：主流程依Lean QA remediation執行。
  - **目前結果**：runner、schema、synthetic hard-negative fixture與tests已實作。137筆人工labels、58筆blind二審及8筆具理由的policy裁決已匯入並通過結構驗證；最終provisional eval為precision 0.7368、recall 0.7467、F1 0.7417，仍判定FAIL。Notes揭露`candidate_match`與`valuation_eligible`被單一label混用，且只有8/10品項，因此Task保持未勾選。
  - **採樣進度（2026-07-01）**：新增10個Mattel官方候選manifest與bounded Apify→TSV採樣器；每個候選只查一次，最大總費用US$1.30。首輪8/10 queries成功，取得137筆去重titles；HRV90、HKC76 timeout且未超預算重試。Excel人工標註已完成首輪，但需rubric audit。
  - **二審進度**：58/58 blind disagreements已完成，18筆labels變更；8/8 policy conflicts亦已裁決，3筆改false、5筆維持true，所有true例外皆有Notes。全程不揭露prediction或score。Backend/security/eval回歸52 PASS。
  - **Holdout進度**：使用者授權額外最高US$0.26後，只對HRV90、HKC76各重試一次。HRV90成功取得並完成27筆blind雙軸labels，HKC76再次`COMP_TIMEOUT`；目前資料涵蓋9/10品項。HRV90 frozen fallback兩軸P/R/F1皆為1.0/0.8333/0.9091；因無pre-registered HRV90 profile，不宣稱profile泛化。
  - **完成結果**：以查詢前凍結profile的JHW21替代連續逾時HKC76；18筆labels完成後，profiled candidate P/R/F1為1.0/1.0/1.0，valuation為0.9333/1.0/0.9655。三份資料合計182筆／10品項，達成離線評測coverage驗收；此Task技術閉環完成，但不解除live CV、Apify cold latency與真實frame golden eval的G3 blockers。

- [x] 41. 拆分candidate-match與valuation-eligible評測軸 _(→RA9,RA10)_
  - **依賴**：Task 40 policy rationale的taxonomy finding。
  - **變更檔案**：v2 JSON schema、`comp_relevance_eval_v2.py`、synthetic v2 fixture/tests、雙軸人工標註工作簿、AI eval evidence。
  - **驗收標準**：strict loader強制兩軸boolean與eligibility implication；runner以production identity/title函式分別輸出兩軸metrics與錯誤case IDs；137筆工作簿不顯示model prediction／score／v1 label，兩軸皆有`true/false`下拉及完成度公式；完整回歸全綠。
  - **指派 agent**：主流程依Lean backend＋QA步驟執行。
  - **結果**：v2 schema、runner、4筆synthetic fixture與3個專屬tests已完成；完整backend/security/eval回歸55 PASS。依使用者規則完成137/137雙軸labels：candidate 75/62、valuation 74/63、invalid implication 0。Live v2結果為candidate precision 0.7143／recall 0.8／F1 0.7547；valuation precision 0.7368／recall 0.7568／F1 0.7467。工作簿公式、視覺QA與XLSX完整性PASS；Task 41技術交付完成，但Task 40與G3仍因quality及8/10 coverage維持FAIL。

- [x] 42. 版本化並驗證confirmed sold-title-v2 filter _(→RA11)_
  - **依賴**：Task 41 live v2 error analysis。
  - **變更檔案**：`valuation.py`、v1/v2 eval imports、valuation/eval tests、AI eval evidence。
  - **驗收標準**：保留sold-title-v1歷史重跑；production valuation與v2 evaluator共用sold-title-v2；四類排除及candidate同型態例外有單元測試；0.75 identity threshold不變；完整回歸全綠並重跑137筆v2 metrics。
  - **指派 agent**：主流程依Lean backend＋QA步驟執行。
  - **結果**：sold-title-v1歷史函式保留；production valuation與v2 evaluator改用sold-title-v2，涵蓋lot、2-pack/2-pk、2-car pack、pick/choose your及candidate同型態例外。完整回歸56 PASS；identity threshold維持0.75。137筆valuation metrics改善為TP60／FP16／FN14／TN47，precision 0.7895、recall 0.8108、F1 0.8000。Task技術交付完成；identity quality與8/10 coverage仍阻擋Task40/G3。

- [x] 43. 新增可選structured identity profile與安全fallback _(→RA12)_
  - **依賴**：Task 42剩餘identity error analysis。
  - **變更檔案**：Candidate contract/generated types、Apify matcher、v2 profile loader/eval、development profile manifest、tests與AI eval evidence。
  - **驗收標準**：profile bounded且contract drift為零；anchor／alias／profile miss／no-profile fallback皆有測試；Apify與v2 eval共用matcher；development metrics與無profile baseline並列，禁止當作holdout或G3 PASS。
  - **指派 agent**：主流程依Lean contract＋backend＋QA步驟執行。
  - **結果**：Candidate contract新增optional anchors/aliases；matcher bounded為12項×64字元，有profile miss不fallback、無profile維持0.75 overlap。Apify與v2 evaluator共用實作，8品項dev manifest結果candidate P/R/F1 0.7849/0.9733/0.8690、valuation 0.8276/0.9730/0.8944。Contract drift 1、frontend 14、backend/security/eval 59與雙端typecheck PASS。因profiles使用同一dataset設計，只標示development-only；Task完成但不解除G3。

- [x] 44. 建立HRV90 product-level holdout並裁定profile泛化 _(→RA9–RA12)_
  - **依賴**：Task 43；使用者已授權兩次bounded Apify retry。
  - **變更檔案**：holdout retry manifest/TSV/result、HRV90 blind workbook、holdout v2 JSONL/result與AI eval evidence。
  - **驗收標準**：不顯示prediction／score／dev profile；27筆兩軸label完整且無invalid implication；凍結後才以未針對HRV90調整的profile執行metrics。HKC76 timeout需誠實記錄，不得追加未授權重試。
  - **指派 agent**：主流程依Lean QA步驟執行。
  - **完成結果**：27/27 labels完整，6 true／21 false、invalid implication 0；protected fields驗證PASS。Frozen fallback兩軸皆TP5／FP0／FN1／TN21，precision 1.0、recall 0.8333、F1 0.9091。HRV90沒有預先註冊profile，故誠實裁定profile泛化NOT RUN；其profile驗證目的由pre-registered JHW21 Task 45取代，本Task以記錄限制與替代路徑完成。

- [x] 45. 以JHW21替代逾時品項建立pre-registered product holdout _(→RA9–RA12)_
  - **依賴**：Task 44的HKC76連續`COMP_TIMEOUT`與9/10 coverage finding。
  - **變更檔案**：JHW21候選manifest、pre-registered identity profile、freeze registration、後續blind labels與holdout result。
  - **驗收標準**：查詢前以SHA-256凍結candidate與profile；profile固定要求`koenigsegg`及`cc850`；取得新的單次最高US$0.13授權後才可呼叫Apify；人工工作簿不得顯示prediction／score／profile；凍結後不得依label修改profile；完成第10品項兩軸metrics。
  - **指派 agent**：主流程依Lean QA步驟執行。
  - **完成結果**：18/18 labels完整，Candidate 17 true／1 false；Valuation 14 true／4 false；invalid implication 0。依先前confirmed lot policy校正1筆`Lot of 2`誤標並留下Note。Frozen profile涵蓋18/18 cases；candidate TP17／FP0／FN0／TN1，P/R/F1全1.0；valuation TP14／FP1／FN0／TN3，P/R/F1 0.9333/1.0/0.9655。唯一FP為五車`Set`，只記為下一版policy finding，不用本holdout立即調參。完整回歸60 PASS。

- [x] 46. 選定並核准live recognition provider/artifact path _(→R7–R11,R28–R31,R36–R38,RA13–RA18)_
  - **依賴**：Task 40／45 sold-comp閉環完成；Task 1／2／6既有recognition preconditions。
  - **變更檔案**：`docs/evidence/ai-evals/live-recognition-readiness.md`、後續provider/model ADR與security/data evidence。
  - **驗收標準**：使用者明確選擇外部Vision API或本機模型＋rights-cleared catalog。外部路徑需確認provider/model、frame disclosure、retention、env-only credential、單次成本與timeout；本機路徑需補齊immutable model/runtime、catalog rights、digest與cold benchmark。選擇前不得下載模型、送出frame或寫live adapter。
  - **指派 agent**：主流程依Lean planning執行；外部frame disclosure觸發security controls。
  - **完成結果**：使用者於2026-07-01明確選擇PicImageSearch Google Lens路徑並要求導入；frame disclosure限Manual Scan、in-memory bytes與固定provider endpoint。此選擇關閉provider decision gate，但不代表live adapter或G3已通過。

- [x] 47. 實作 PicImageSearch Google Lens recognition adapter _(→RA13–RA17)_
  - **依賴**：Task 46 provider decision。
  - **變更檔案**：`services/agent/pyproject.toml`／lock、`recognition.py`、graph error routing與unit/integration tests。
  - **驗收標準**：exact-pinned dependency；bytes-only、無catalog、bounded normalization、deterministic consensus、0.80 abstention、timeout/error fail-closed；測試不呼叫外網且comp在recognition failure時為零次。
  - **指派 agent**：主流程依Lean Build與QA步驟執行。
  - **完成結果**：`PicImageSearch==3.12.11`與hash lock完成；新增bytes-only Google Lens adapter、`title-consensus-v1`、live env switch、Apify live comp wiring與graph安全降級。Production Extension固定送live、E2E build固定送fixture。68個Agent tests、contract drift/typecheck、14個Extension tests/typecheck、production＋E2E builds及Agent wheel build全綠；未執行live frame query。

- [ ] 48. 執行真實 frame live spike 與 recognition golden eval _(→R36–R38,RA18)_
  - **依賴**：Task 47完成；使用者提供有權使用的真實frame並明確執行live query。
  - **變更檔案**：`docs/evidence/ai-evals/recognition.md`、`docs/evidence/performance/recognition-cold.md`。
  - **驗收標準**：逐樣本Top-1／Top-K／abstain、cold latency、provider failure與版本證據完成；未達門檻即回Phase 1／2，不得宣稱G3通過。
  - **指派 agent**：主流程執行；QA依requirements驗收。
  - **目前結果**：production live Agent health PASS；真實直播frame首次與`related_searches` remediation重測皆HTTP 200但0 candidates，安全回`UNSUPPORTED_OR_UNRECOGNIZED_ITEM`且未查Apify。PicImageSearch upstream issue #341自2026-03-03維持pinned/open且無關聯修復branch／PR，故目前provider spike裁定FAIL並停止重複送圖。Task 48未完成，需回Phase 1選替代vision provider。

- [x] 49. 執行 PicImageSearch Google Image bounded fallback spike _(→RA19)_
  - **依賴**：Task 48 Lens engine live FAIL。
  - **變更檔案**：recognition adapter／app env selection、unit tests、live recognition evidence。
  - **驗收標準**：bytes-only單次Google Image upload；不載thumbnail／pagination；bounded title consensus與安全降級測試全綠；以一張有權使用的live frame完成一次spike。
  - **指派 agent**：主流程依Lean Build／QA執行。
  - **完成結果**：新增獨立Google Image adapter與`picimagesearch-google` env selection；70個Agent tests全綠，health確認正確adapter。真實直播frame request回HTTP 200但0 candidates，故spike verdict為FAIL；未呼叫Apify。Task完成代表實驗已執行，不代表provider或G3通過。

- [ ] 50. 執行 PicImageSearch Bing bounded spike _(→RA20)_
  - **依賴**：Task 49 Google Image FAIL；使用者已明確授權繼續Bing。
  - **變更檔案**：recognition adapter／app env selection、unit tests、live evidence。
  - **驗收標準**：bytes-only upload＋insights受3秒整體deadline；固定Bing host；最多10個安全title fields；不洩漏BCID／URL／raw JSON；一次live frame spike。
  - **指派 agent**：主流程依Lean Build／QA執行。
  - **目前結果**：Bing adapter、field normalization、env selection與fixed-host／deadline controls完成；72個Agent tests全綠，runtime health確認`picimagesearch-bing-3.12.11-title-consensus-v1`。等待一次使用者Manual Scan完成live verdict。

- [x] 51. 評估Google Custom Search API能否替代recognition layer _(→RA21)_
  - **依賴**：PicImageSearch Lens／Google Image live FAIL；使用者提供Custom Search參考文章並要求確認。
  - **變更檔案**：requirements／design／tasks／AI eval evidence／PROJECT-LOG。
  - **驗收標準**：以官方文件確認API是否接受圖片bytes、是否適合reverse-image recognition、產品可用性／sunset風險；不得依第三方文章新增不符合API語義的adapter。
  - **指派 agent**：主流程依Lean planning執行。
  - **完成結果**：官方`cse.list`是文字query API，request body必須為空；`searchType=image`只回傳文字query的圖片結果，不是反向圖片搜尋。官方亦標示Custom Search JSON API對新客戶關閉，既有客戶需於2027-01-01前轉移。裁定不作為frame-to-product-name替代方案，不新增adapter。

- [ ] 52. 實作Google Cloud Vision Web/Text recognition bounded adapter _(→RA22)_
  - **依賴**：Task 51裁定Custom Search不可替代；使用者核准Google Cloud Vision frame disclosure並完成Google Cloud project／billing／Vision API／ADC或service-account設定。
  - **變更檔案**：Agent dependency/config、`recognition.py`、`app.py` env selection、unit/integration tests、runbook、live recognition evidence。
  - **驗收標準**：`WEB_DETECTION`＋`TEXT_DETECTION` fake-response tests全綠；只輸出bounded candidate text與FlipRadar confidence，不輸出URLs/raw payload；timeout/error fail-closed且不查comp；health顯示明確adapter ID；一次有權使用的live frame smoke完成。
  - **指派 agent**：主流程依Lean backend＋QA執行。
  - **目前結果**：尚未開始實作；等待使用者確認是否改用Google Cloud Vision並完成憑證環境。

- [x] 53. 評估SerpApi與Scrapeless Google Lens API替代方案 _(→RA23,RA24)_
  - **依賴**：Task 51 Custom Search否決；使用者提供SerpApi Google Lens API與Scrapeless／CSDN參考。
  - **變更檔案**：requirements／design／tasks／AI eval evidence／PROJECT-LOG。
  - **驗收標準**：確認是否屬真正reverse-image/Lens結果provider、輸入是bytes或URL、主要回傳欄位、成本／可用性與新增資料外洩面；不得在未處理frame staging前實作URL-only provider。
  - **指派 agent**：主流程依Lean planning執行。
  - **完成結果**：SerpApi官方文件確認`engine=google_lens`可回傳visual/product/exact match，但必填`url` image URL，不是直接bytes upload；Scrapeless公開產品頁宣稱Deep SerpApi支援Google Lens與structured JSON，但需再以官方playground/API reference確認Lens schema。兩者均可作managed Lens SERP spike，但需先完成TTL frame staging URL與secret/env controls。

- [ ] 54. 實作managed Lens SERP adapter spike（SerpApi優先） _(→RA23,RA24)_
  - **依賴**：Task 53；使用者選擇SerpApi或Scrapeless並提供API key；若provider只接受URL，需先核准並實作短TTL frame staging。
  - **變更檔案**：staging service／recognition adapter／app env selection／tests／runbook／live evidence。
  - **驗收標準**：staging URL不寫repo/log/ScanResult、scan後刪除或TTL過期；provider response只取最多10筆title-like fields；timeout/error fail-closed；一次有權使用live frame smoke完成。
  - **指派 agent**：主流程依Lean backend＋QA執行；staging URL觸發security controls。
  - **目前結果**：SerpApi Products API provider selection、in-memory short-TTL staging route、`serpapi-google-lens` env selection、`type=products` GET request、bounded `visual_matches` title normalization與cleanup tests已完成。Google/SerpApi會在同一scan內重抓staged frame，因此staging由single-use調整為「TTL內可fetch、adapter finally cleanup」。已新增local-only debug capture：保存frame與NDJSON事件、記錄staging/provider/adapter狀態、bounded normalized titles與candidate summaries，並redact API key與完整temporary URL。ngrok staging live path已跑通：SerpApi HTTP 200、`visual_matches_count=59`，但top consensus僅0.20–0.30。2026-07-03依使用者要求，confirmed threshold降為0.60，且低於0.60時仍查價／估值但回傳高風險warning；空候選、timeout、provider error仍fail-closed且不查comp。Agent full unittest **80 PASS**，Extension tests **16 PASS**，contract drift/typecheck PASS。

- [x] 55. 記錄ephemeral frame staging備選與`dessant/search-by-image`參考價值 _(→RA25,RA26)_
  - **依賴**：Task 53的URL-only Lens provider finding；使用者要求先記錄備選並研究repo。
  - **變更檔案**：requirements／design／tasks／AI eval evidence／PROJECT-LOG。
  - **驗收標準**：staging方案明確記錄不落本機硬碟、不進log/ScanResult、TTL與finally cleanup；延遲需拆分staging/provider；repo研究需裁定是否可直接導入、授權風險與可參考模組。
  - **指派 agent**：主流程依Lean planning/doc執行。
  - **完成結果**：staging定位為single-scan ephemeral cache shim，TTL≤60秒且success/timeout/error皆cleanup；解決本機圖片負擔但不保證第三方無內部cache。`dessant/search-by-image`裁定為reference-only：可借鑑capture/upload UX與engine registry，不直接複製GPL-3.0 source，也不視為backend recognition provider。

- [x] 56. 調整低信心 recognition 的估值策略與風險提示 _(→R8,R9,RA16,RA23)
  - **依賴**：Task 54 live debug確認transport/API OK但identity consensus偏低；使用者明確要求將閾值降至60%，且低於60%仍查價但提示風險。
  - **變更檔案**：contracts schema/generated TS/Python、recognition threshold、LangGraph routing、Extension panel、tests、requirements/design/evidence/project log。
  - **驗收標準**：`CONFIRMATION_THRESHOLD=0.60`；有候選時即使低於0.60也會進入comp與valuation；低於0.60的完整結果必須包含warning並在UI顯示；unsupported／timeout／provider error仍不查comp；contract drift與前後端測試通過。
  - **指派 agent**：主流程依Lean backend＋frontend＋QA＋doc執行。
  - **完成結果**：`ScanResult.warnings`加入contract；Graph對低信心候選繼續`retrieve_comps → calculate_valuation`並加入高風險warning；Extension complete/degraded panel皆可顯示warnings。Regression：Agent full unittest **80 PASS**、Extension **16 PASS**、contract check PASS、contracts/extension typecheck PASS。

- [x] 57. 記錄provider fallback chain暫緩策略 _(→RA25)
  - **依賴**：PRD提出fallback provider chain風險緩解；使用者確認此點先保留評估。
  - **變更檔案**：requirements／design／PROJECT-LOG。
  - **驗收標準**：明確記錄目前不做自動fan-out或同一scan多provider frame disclosure；未來若要實作fallback chain，需另立ADR並定義provider順序、最大fallback次數、延遲／成本預算、使用者可見同意、retention與衝突裁決。
  - **指派 agent**：主流程依Lean planning/doc執行。
  - **完成結果**：新增RA25與design evaluation hold；近期只允許顯式切換單一provider做bounded spike，不允許默默串接SerpApi／Bing／Google Vision等多provider fallback。

- [x] 58. 回寫PRD v2 speed-first產品規則與優先級 _(→RA26–RA30)
  - **依賴**：使用者確認Sold/Active UI分區、active-only可作proxy並提示風險、provider fallback chain先保留評估。
  - **變更檔案**：requirements／design／PROJECT-LOG。
  - **驗收標準**：文件明確記錄Sold Listings與Active Listings分lane；active-only不得稱為market value；recognition-only不給formal max bid；progressive result、session cache與latency tiers被列為後續優先級；provider fallback chain仍不進近期實作。
  - **指派 agent**：主流程依Lean planning/doc執行。
  - **完成結果**：新增PRD v2 amendment RA26–RA30；design補speed-first roadmap、三區塊UI、decision fallback order、session cache邊界與實作順序。

- [x] 59. 重構Extension決策面板為Recognition／Sold Listings／Active Listings三區塊 _(→RA26,RA27)
  - **依賴**：Task 58。
  - **變更檔案**：Extension UI formatter／tests／build artifact。
  - **驗收標準**：現有sold evidence顯示在Sold Listings區；Active Listings區可顯示unavailable placeholder；低信心warning在Recognition區可見；active相關區塊不得出現market value／sold comp文案；Extension tests與typecheck通過。
  - **指派 agent**：主流程依Lean frontend＋QA執行。
  - **完成結果**：`formatDecisionPanel`改為穩定輸出Recognition、Sold Listings、Active Listings三區塊；現有sold valuation只填Sold區，Active區顯示unavailable placeholder；active-only proxy fixture會填Active區並使用asking proxy／approximate max bid文案；低信心warning移入Recognition區。Extension tests **17 PASS**、typecheck PASS、production build PASS。

- [x] 60. 設計progressive scan contract與session state API _(→RA28,RA30)
  - **依賴**：Task 58；Task 59可並行但contract命名需對齊UI區塊。
  - **變更檔案**：contracts schema/generated TS/Python、Agent API design、Extension transport tests、docs。
  - **驗收標準**：定義scan state enum、partial result payload、polling或SSE選型、late response suppression、degraded partial semantics；contract drift／typecheck通過；不要求一次完成後端非同步實作。
  - **指派 agent**：主流程依Lean contract＋backend＋frontend planning執行。
  - **完成結果**：選定第一階段使用polling而非SSE；新增`ScanAccepted`與`ScanProgressResult` contracts，狀態包含`captured`、`recognized`、`fast_priced`、`sold_priced`、`completed`、`degraded`；以monotonic `sequence`支援late response suppression；design記錄degraded partial仍可攜帶有用section資料。Contract drift check PASS，contracts/extension typecheck PASS。

- [x] 61. 實作短TTL session cache seam _(→RA29,RA30)
  - **依賴**：Task 60。
  - **變更檔案**：Agent cache port/in-memory implementation、cache key normalization、tests、runbook。
  - **驗收標準**：cache只在process/session內存在，TTL 5–30分鐘可配置；key可含perceptual hash／recognition／keyword；value可含recognition、sold、active、valuation與provider latency；無repo persistence、無cross-session leakage；cache hit/miss telemetry不含frame bytes。
  - **指派 agent**：主流程依Lean backend＋QA執行。
  - **完成結果**：新增`flipradar_agent.session_cache` in-memory TTL seam；`SessionCacheKey`只接受derived identity components並正規化，`SessionCacheValue`分離recognition/sold/active/valuation/provider latency/warnings，`SessionCacheStats`只含hit/miss/set/expired/entry counts。TTL限制為5–30分鐘，重啟Agent即清空；新增unit tests覆蓋key normalization、TTL過期、process-local特性、sold/active lane separation與telemetry不含frame bytes/provider payload。Runbook已補session cache操作邊界。

- [x] 62. 新增Active Listings proxy evidence lane _(→RA26,RA27)
  - **依賴**：Task 59與Task 60；若provider需新增frame/query disclosure，需另行確認。
  - **變更檔案**：Comp/evidence contract、active provider adapter seam、valuation policy、Extension UI、tests、docs。
  - **驗收標準**：active listings只進Active Listings區與asking proxy policy；不與sold evidence混池；active-only結果輸出approximate bid與risk warning，不稱market value；sold available時sold valuation為primary；完整回歸通過。
  - **指派 agent**：主流程依Lean backend＋frontend＋QA執行。
  - **完成結果**：新增`ActiveListingProxyValuationPolicy`與`SoldFirstValuationPolicy`；graph預設先嘗試sold valuation，sold不足時才fallback到active asking proxy，sold與active evidence不混池。Active policy只採`active_listing_proxy/active_asking`且至少3筆合格reference，套20% proxy haircut並輸出`not_sold_history=true`、`active-asking-proxy-v1`、approximate max bid與risk warning；`current_bid`不得補足估值門檻。Extension provenance補active proxy文案。Regression：Agent full unittest **90 PASS**、Extension tests **17 PASS**、Extension typecheck PASS。

- [x] 63. 實作最小progressive scan polling snapshot seam _(→RA28,RA30)
  - **依賴**：Task 60；Task 61 cache seam已完成。
  - **變更檔案**：Agent app/session progress store、tests、design、PROJECT-LOG。
  - **驗收標準**：`POST /api/v1/scans`仍相容同步`ScanResult`；scan完成後可由`GET /api/v1/scans/{scan_id}`取得`ScanProgressResult` final snapshot；poll endpoint套用同一Host／Origin／session pairing保護；GET不要求request body length；404不洩漏未知scan內容；不保存frame bytes。
  - **指派 agent**：主流程依Lean backend＋QA＋doc執行。
  - **完成結果**：新增process-local `progress_store`；同步manual scan與auto-mode degraded結果會寫入`ScanProgressResult` snapshot，state為`completed`或`degraded`、sequence=1、含candidates/evidence/valuation/error/warnings/timings與`updated_at`。新增polling tests覆蓋POST後GET、pairing保護與missing scan 404。Regression：Agent app tests **18 PASS**。

- [x] 64. 新增Extension progressive polling transport seam _(→RA28,RA30)
  - **依賴**：Task 63。
  - **變更檔案**：Extension shared transport helpers、tests、PROJECT-LOG。
  - **驗收標準**：Extension可建構encoded polling URL、以optional session token呼叫`GET /api/v1/scans/{scan_id}`、驗證`ScanProgressResult`基本shape；新增sequence guard忽略同一scan較舊progress response；不改現有同步manual scan主流程。
  - **指派 agent**：主流程依Lean frontend＋QA＋doc執行。
  - **完成結果**：新增`scanProgressUrl`、`getScanProgress`與`LatestProgressSequenceGate`；測試覆蓋URL encoding、session header、malformed progress拒收、404錯誤與stale sequence suppression。Regression：Extension tests **20 PASS**、Extension typecheck PASS。

- [x] 65. 新增Service Worker progressive polling bridge _(→RA28,RA30)
  - **依賴**：Task 64。
  - **變更檔案**：Extension service worker、content helper、tests、PROJECT-LOG。
  - **驗收標準**：content未來可透過`chrome.runtime.sendMessage`要求progress polling；service worker讀取session token後呼叫Agent polling endpoint；成功回`ScanProgressResult`，未配對、HTTP錯誤或malformed progress皆fail closed；不改現有Manual Scan同步主流程。
  - **指派 agent**：主流程依Lean frontend＋QA＋doc執行。
  - **完成結果**：新增`FLIPRADAR_SCAN_PROGRESS` message與`handleScanProgressMessage`，以同一`flipradarSessionToken`呼叫`GET /api/v1/scans/{scan_id}`；content新增`sendProgressRequestToServiceWorker` seam供後續UI使用。測試覆蓋paired session成功poll、未配對不呼叫fetch、malformed progress拒收。Regression：Extension tests **22 PASS**、Extension typecheck PASS。

- [x] 66. 讓Agent graph寫入中間progress snapshots _(→RA28,RA30)
  - **依賴**：Task 63。
  - **變更檔案**：Agent graph progress callback、app progress store wiring、tests、design、PROJECT-LOG。
  - **驗收標準**：LangGraph節點完成後可輸出monotonic `ScanProgressResult` snapshots；recognition後為`recognized`、comp retrieval後為`fast_priced`、valuation成功後為`completed`、錯誤後為`degraded`；app polling store保留最高序列snapshot；不保存frame bytes；既有同步`POST /api/v1/scans`回傳相容。
  - **指派 agent**：主流程依Lean backend＋QA＋doc執行。
  - **完成結果**：新增`ProgressSink` callback seam；`run_fixture_scan`可在三個graph node後emit snapshots，sequence依序為1/2/3。Agent app把sink接到process-local `progress_store`，polling final snapshot sequence從1升為3。新增測試覆蓋`recognized → fast_priced → completed` sequence與app polling final state。Regression：Agent app tests **19 PASS**。

- [x] 67. 新增opt-in async scan endpoint _(→RA28,RA30)
  - **依賴**：Task 66。
  - **變更檔案**：Agent app async endpoint、tests、design、PROJECT-LOG。
  - **驗收標準**：新增不破壞既有同步`POST /api/v1/scans`的opt-in endpoint；request accepted後立即回`ScanAccepted(state=captured, sequence=0, poll_url, poll_after_ms)`；process-local progress store先寫入`captured` snapshot，再由background task執行既有graph並更新progress；endpoint套用既有pairing/body/frame validation；不保存frame bytes到disk/repo。
  - **指派 agent**：主流程依Lean backend＋QA＋doc執行。
  - **完成結果**：新增`POST /api/v1/scans/async`，回`ScanAccepted`並排入FastAPI background task；accepted後progress store先有`captured/0`，背景scan沿用`ProgressSink`更新至`recognized/1`、`fast_priced/2`、`completed/3`或`degraded`。同步endpoint仍回`ScanResult`。新增測試覆蓋async accepted payload與polling final snapshot。Regression：Agent app tests **20 PASS**。

- [x] 68. 新增Extension async manual scan transport seam _(→RA28,RA30)
  - **依賴**：Task 67。
  - **變更檔案**：Extension shared transport、service worker、content helper、tests、design、PROJECT-LOG。
  - **驗收標準**：Extension可將frame與metadata送到`POST /api/v1/scans/async`並驗證`ScanAccepted`；service worker可用paired session token呼叫async endpoint；content有async scan seam供後續progressive UI使用；malformed acceptance與HTTP錯誤fail closed；不改現有同步Manual Scan UI。
  - **指派 agent**：主流程依Lean frontend＋QA＋doc執行。
  - **完成結果**：新增`postManualScanAsync`、`FLIPRADAR_ASYNC_MANUAL_SCAN`、`handleAsyncManualScanMessage`與`sendAsyncFrameToServiceWorker`；async flow回`ScanAccepted(captured/0)`後可搭配既有progress polling bridge。測試覆蓋shared helper、service worker async multipart request、paired token header與malformed acceptance拒收。Regression：Extension tests **26 PASS**、Extension typecheck PASS。

- [x] 69. 切換Extension Manual Scan UI至async polling progressive rendering _(→RA28,RA30)
  - **依賴**：Task 68。
  - **變更檔案**：Extension UI runner／content wiring／tests／design／PROJECT-LOG。
  - **驗收標準**：visible Manual Scan UI在提供progressive transports時先呼叫async scan取得`ScanAccepted`，再poll progress並渲染accepted／intermediate／final狀態；`scan_id + sequence` stale guard與同一click generation guard保留；未提供progressive transports時仍可回退同步scan；完整回歸通過。
  - **指派 agent**：主流程依Lean frontend＋QA＋doc執行。
  - **完成結果**：Manual Scan UI新增progressive branch；content script接上`FLIPRADAR_ASYNC_MANUAL_SCAN`與`FLIPRADAR_SCAN_PROGRESS`；panel會顯示accepted/pending、nonterminal progress與final三區塊結果。新增測試覆蓋nonterminal panel、poll loop與trusted progressive runner；sync fallback保留。

- [x] 70. 實作SerpApi Google Shopping Light active-price provider spike _(→RA31,RA32,RA26,RA27)
  - **依賴**：Task 62 active evidence lane；Task 69 progressive UI；現有SerpApi secret/env plumbing。
  - **變更檔案**：Agent active provider adapter／config／graph wiring／valuation tests／provider fixtures／runbook／design／PROJECT-LOG。
  - **驗收標準**：以recognition Top-1 normalized商品名稱查`engine=google_shopping_light`；只讀bounded title/source/price-like fields並正規化為`active_listing_proxy/active_asking` evidence；不輸出product links、thumbnails、raw JSON或archive IDs；sold不足且active足夠時產生asking proxy／approximate bid與warning；timeout/error可partial degrade；Agent full tests通過。
  - **指派 agent**：主流程依Lean backend＋QA＋doc執行。
  - **完成結果**：新增`SerpApiGoogleShoppingLightAdapter`與`FLIPRADAR_ACTIVE_PRICE_PROVIDER=serpapi-google-shopping-light`開關；live模式可用`CompositeCompProvider`合併Apify sold與SerpApi active evidence，且任一provider失敗但另一方有evidence時可partial成功。Shopping Light只用Top-1 normalized商品名稱查`engine=google_shopping_light`，正規化bounded title/price fields為`active_listing_proxy/active_asking`；product links、thumbnails、raw JSON與archive IDs不進ScanResult。新增adapter與app wiring tests；Serper保留為第二候選。

- [x] 71. 實作Serper Shopping active-price provider candidate _(→RA31,RA32,RA26,RA27)
  - **依賴**：Task 70；Serper playground確認`https://google.serper.dev/shopping` POST JSON API。
  - **變更檔案**：Agent active provider adapter／config／tests／runbook／design／PROJECT-LOG。
  - **驗收標準**：以recognition Top-1 normalized商品名稱POST到Serper Shopping；只讀bounded title/source/price-like fields並正規化為`active_listing_proxy/active_asking` evidence；不輸出links、image URLs、raw JSON或provider archive metadata；可透過env顯式切換，不與SerpApi自動fallback/fan-out；tests通過。
  - **指派 agent**：主流程依Lean backend＋QA＋doc執行。
  - **完成結果**：新增`SerperGoogleShoppingAdapter`與`FLIPRADAR_ACTIVE_PRICE_PROVIDER=serper-shopping`開關；使用server-only `X_API_KEY`／`SERPER_API_KEY`／`SERPER_DEV_API_KEY` header呼叫`POST https://google.serper.dev/shopping`。Adapter支援`shopping`／shopping-like response shapes、`price`與`extractedPrice`，並丟棄link/image/raw payload。2026-07-05依使用者提供的Serper Shopping playground實測結果，Active Listings主路徑改為Serper Shopping；request body對齊模板，只送`q`與`num`，不自動fallback/fan-out。

- [x] 72. 執行SerpApi Shopping Light active provider live smoke _(→RA31,RA32,RA30)
  - **依賴**：Task 70；使用者決策先使用`serpapi-google-shopping-light`；`.env`需設定`SERPAPI_API_KEY`與`FLIPRADAR_ACTIVE_PRICE_PROVIDER=serpapi-google-shopping-light`。
  - **變更檔案**：runbook／PROJECT-LOG／可選debug evidence；若發現schema差異才調整adapter與tests。
  - **驗收標準**：以至少一個recognition candidate文字query觸發SerpApi Shopping Light；確認request不含frame bytes；response normalized evidence至少可安全顯示或誠實unavailable；Active Listings區只顯示asking proxy語義；記錄latency、sample count、provider error或insufficient原因。
  - **指派 agent**：主流程依Lean QA＋doc執行；若schema不符再回backend patch。
  - **完成結果**：已在本機`.env`加入`FLIPRADAR_ACTIVE_PRICE_PROVIDER=serpapi-google-shopping-light`。首次adapter smoke因強制`no_cache=true`在8秒timeout；診斷移除cold/no-cache後，SerpApi Shopping Light以文字query於約218ms回HTTP 200且有40筆`shopping_results`。Adapter已改為不強制`no_cache`，修正後正式smoke約92ms，正規化10筆`active_listing_proxy/active_asking` evidence；request不含frame bytes，輸出不含links/thumbnails/raw JSON。

- [x] 73. 在Agent health暴露active provider設定狀態 _(→RA31,RA30)
  - **依賴**：Task 70–72。
  - **變更檔案**：contracts schema/generated TS/Python、Agent health response、tests、runbook、PROJECT-LOG。
  - **驗收標準**：`GET /api/v1/health`回傳非敏感`active_price_provider`欄位；值只允許adapter id、`none`或`injected`類狀態，不包含API key、完整URL或provider payload；contract drift與Agent tests通過。
  - **指派 agent**：主流程依Lean backend＋QA＋doc執行。
  - **完成結果**：`HealthResponse`新增`active_price_provider`；fixture/default回`none`，測試注入comp回`injected`，live active provider回adapter id如`serpapi-google-shopping-light-active-v1`。新增測試確認live health可見active provider；contract drift、Agent full tests、Extension tests/typecheck/build皆通過。

- [x] 79. 將Apify sold listings改為live async late refresh _(→RA31,RA33,RA30)
  - **依賴**：Task 69 progressive polling；Task 71 Serper Shopping active provider；使用者確認採用「先Active、後Sold」方案。
  - **變更檔案**：Agent app progress orchestration／Extension progress ViewModel／tests／runbook／design／PROJECT-LOG。
  - **驗收標準**：live async scan在active provider啟用時，初始估值不被Apify sold timeout阻塞；先以`fast_priced`顯示Active Listings；Apify sold完成後以同一`scan_id`較高sequence更新為sold valuation；若Apify失敗但active valuation存在，scan安全完成且帶warning；tests/typecheck/build通過。
  - **指派 agent**：主流程依Lean backend＋frontend＋QA＋doc執行。
  - **完成結果**：live async path將active provider作為初始comp provider，Apify sold provider改為late refresh；late sold預設timeout在active provider啟用時提高到45秒，可由`FLIPRADAR_APIFY_SOLD_TIMEOUT_SECONDS`調整。前端`progressToScanResult`改為非`degraded` progress皆可渲染有效valuation，因此`fast_priced`可即時顯示Active Listings。新增回歸測試覆蓋active先回、sold後升級為`completed` sold valuation。

- [x] 80. 導入Automation Lab eBay Sold Scraper作primary並保留legacy compare _(→RA31,RA33,RA30)
  - **依賴**：Task 79 late sold refresh；使用者提供`automation-lab/ebay-sold-scraper` readme並要求保留原adapter、目前直接替換為新版測試、記錄log比較兩者。
  - **變更檔案**：Agent Apify adapters／provider selection／tests／runbook／design／PROJECT-LOG。
  - **驗收標準**：legacy `caffein.dev~ebay-sold-listings` adapter保留；新增Automation Lab adapter並作primary；可用env切回legacy；可開啟shadow compare同時記錄兩個provider的latency/raw/normalized/payload；shadow evidence不得進valuation；tests通過。
  - **指派 agent**：主流程依Lean backend＋QA＋doc執行。
  - **完成結果**：新增`ApifyAutomationLabSoldListingsAdapter`，呼叫`automation-lab~ebay-sold-scraper/run-sync-get-dataset-items`，input為`searchQueries`與bounded result/page settings；新增`ShadowCompareSoldProvider`，primary返回Automation Lab evidence、legacy只記錄比較log。本機`.env`設為`FLIPRADAR_SOLD_PRICE_PROVIDER=apify-automation-lab-ebay-sold`與`FLIPRADAR_COMPARE_LEGACY_SOLD_PROVIDER=1`。

- [x] 74. 修正MV3 progress polling GET缺Origin造成403 _(→RA28,RA30)
  - **依賴**：Task 69；使用者實機回報`Agent progress request failed (403)`。
  - **變更檔案**：Agent middleware／tests／design／runbook／PROJECT-LOG。
  - **驗收標準**：POST/async scan creation仍要求exact Origin、Host與session token；GET progress polling允許缺Origin但仍要求exact Host與valid `X-FlipRadar-Session`；錯token仍401；missing scan仍404；Agent tests通過。
  - **指派 agent**：主流程依Lean backend＋QA＋doc執行。
  - **完成結果**：middleware改為只對非GET scan requests強制Origin；progress GET保留Host與session token保護。新增測試覆蓋POST missing origin仍403、GET missing origin可進入404/正常流程、wrong token仍401。

- [x] 75. 修正live recognition timeout超過Extension polling窗口 _(→RA28,RA30,RA35)
  - **依賴**：Task 69、Task 74；使用者實機回報`Agent progress polling did not complete in time`。
  - **變更檔案**：Extension polling loop／Agent in-memory frame staging／tests／design／runbook／PROJECT-LOG。
  - **驗收標準**：Extension polling預設窗口必須覆蓋SerpApi Lens 8秒recognition timeout並能拿到terminal degraded結果；staged frame在TTL內允許Google/SerpApi同一scan多次fetch但不落disk/repo/browser storage；TTL仍≤60秒；Agent與Extension回歸通過。
  - **指派 agent**：主流程依Lean frontend＋backend＋QA＋doc執行。
  - **完成結果**：Extension progress polling預設由30次提高到150次（`poll_after_ms=100`時約15秒），可等到`RECOGNITION_TIMEOUT` terminal degraded。`InMemoryFrameStaging.cleanup()`改為記錄cleanup request但延後到TTL過期清除，避免SerpApi/Lens同一scan重抓staged URL時遇到404；frames仍只在Agent記憶體短暫存在且不進API response/log/UI。新增測試覆蓋長輪詢與cleanup後TTL內可重抓；Agent full unittest **105 PASS**、Extension tests **30 PASS**、typecheck/build/diff check PASS。

- [x] 76. 開啟SerpApi Lens完整耗時診斷與stage timing summary _(→RA30,RA35)
  - **依賴**：Task 75；使用者要求暫時不要限制SerpApi timeout並記錄各環節耗時。
  - **變更檔案**：SerpApi Lens client／debug log／Extension polling／tests／env example／runbook／PROJECT-LOG。
  - **驗收標準**：SerpApi Lens HTTP request預設不設client-side timeout；可用`FLIPRADAR_SERPAPI_LENS_TIMEOUT_SECONDS=<positive>`恢復上限；Extension polling預設不以attempt count截斷；debug capture啟用時追加`stage-timings.ndjson`，包含staging publish、SerpApi elapsed、adapter total、result/error、candidate count等非敏感欄位；回歸通過。
  - **指派 agent**：主流程依Lean backend＋frontend＋QA＋doc執行。
  - **完成結果**：`SerpApiGoogleLensClient`預設`timeout=None`，環境值為空／0／none／off皆代表無client timeout；正數可恢復timeout。Extension `pollScanProgress`預設使用`Number.POSITIVE_INFINITY`，等待Agent terminal snapshot。`SerpApiDebugLog`新增`stage-timings.ndjson` append-only summary。Regression：Agent full unittest **106 PASS**、Extension tests **30 PASS**、typecheck/build/diff check PASS。

- [x] 77. 調整Apify eBay Sold Listings Actor查詢filters _(→RA12,RA23,RA31)
  - **依賴**：使用者提供Actor input基線。
  - **變更檔案**：Apify sold adapter／tests／design／PROJECT-LOG。
  - **驗收標準**：Actor input使用`daysToScrape=10`、`count=20`、`minPrice=0`、不送`maxPrice`；`itemCondition=any`；frame仍不得送到Apify；Bearer token不進URL/log；回歸通過。
  - **指派 agent**：主流程依Lean backend＋QA＋doc執行。
  - **完成結果**：`ApifySoldListingsAdapter`預設改為10天、20筆、最低價0、無最高價上限且item condition為any；query params `maxItems`同步20，預設`maxTotalChargeUsd`依20筆降為0.09。測試新增payload斷言`maxPrice`缺席。

- [x] 78. 新增Serper Lens recognition provider並切換實機路徑 _(→RA24,RA30,RA35)
  - **依賴**：使用者提供Serper Lens endpoint template與`.env`中的`X_API_KEY`。
  - **變更檔案**：Recognition adapter／Agent provider wiring／tests／env example／runbook／design／PROJECT-LOG。
  - **驗收標準**：`FLIPRADAR_RECOGNITION_PROVIDER=serper-lens`可啟動；只透過server-side `X_API_KEY`/`SERPER_API_KEY`/`SERPER_DEV_API_KEY`呼叫`POST https://google.serper.dev/lens`；body只送短TTL staged image URL與bounded search parameters；不輸出link、image URL、raw JSON或provider metadata；debug/timing保留；回歸通過。
  - **指派 agent**：主流程依Lean backend＋QA＋doc執行。
  - **完成結果**：新增`SerperGoogleLensClient`與`SerperGoogleLensAdapter`，adapter id為`serper-google-lens-title-consensus-v1`。Agent新增`serper-lens` provider selection；`.env.example`新增`X_API_KEY`與`FLIPRADAR_SERPER_LENS_TIMEOUT_SECONDS`；tests覆蓋POST header/body、bounded normalization、忽略platform source metadata、staging cleanup與health adapter id。
