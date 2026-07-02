# AGENTS.md — Spec-Driven 多 Agent 開發體系

本 repo 採**規格驅動**的多 agent 工作流。所有決策沉澱成文件(`.ai-rules/` + `specs/` + `docs/`),程式碼是文件的實現。下游只信任上游的**產物**,不信口頭描述。

## 自訂 Agent(`.codex/agents/*.toml`)
Codex 只在你**明確要求**時才 spawn subagent。13 個角色,以名字呼叫:
`steering_architect` `strategic_planner` `task_executor` `architect` `security` `frontend` `backend` `qa` `performance` `analyzer` `refactorer` `mentor` `doc_curator`

呼叫範例:
- 「用 `strategic_planner` 規劃 X 功能」
- 「spawn `architect` 與 `security` 並行審 `design.md`,等兩者結果再彙整」
- 「用 `task_executor` 執行 `specs/<feature>/tasks.md` 的 Task 1」
- 「用 `qa` 對照 requirements 驗收」

> 權限邊界已落在 `sandbox_mode`:`architect / security / analyzer / mentor` 為 **read-only**(只建議不改檔);其餘為 **workspace-write**。「不寫程式碼」這類約束寫在各 agent 的 `developer_instructions` 裡。

## 分工(Owner / 諮詢 / 禁區)
| 角色 | 主產物 | 諮詢 | 禁區 |
|---|---|---|---|
| steering_architect | `.ai-rules/*` | 全 repo 掃描 | 寫業務碼 |
| strategic_planner | `specs/*/{requirements,design,tasks}.md` | architect, security | 寫任何碼 |
| task_executor | 程式碼、勾選 tasks | design.md | 改需求、越界改動 |
| architect | design 架構段、ADR | steering, security | 寫實作碼 |
| security | 威脅模型、review 資安段 | design, code | 密鑰落地 |
| frontend / backend | 前端 / 後端實作 + 測試 | design.md | 跨界(前↔後) |
| qa | 測試套件、review.md | requirements | 放行未測試功能 |
| performance | 基準、優化 | profiling | 未量測就優化 |
| analyzer | 根因報告 | logs, code | 沒驗證就改碼 |
| refactorer | 行為不變的重構 | 既有測試 | 新增/改變功能 |
| mentor | 解釋、onboarding | 全體 | 代寫交付碼 |
| doc_curator | `docs/*`(決策/runbook/證據/日誌) | 全體專家 | 杜撰判斷、寫碼、跑測試 |

## 開發閉環與閘門
`Phase 0 Steering` →G0→ `Phase 1 Spec` →G1→ `Phase 2 Build` →G2→ `Phase 3 Verify` →G3→ `Phase 4 Evolve` →G4(回寫 specs)
**回饋邊(這才是閉環):** G3 失敗 → 回退 P2(實作錯)/ P1(設計錯);P4 架構或產品變更 → 回寫 P0/P1。

**預設模式 = Lean Industrial**:預設只主動用 `strategic_planner → task_executor → frontend/backend → qa → doc_curator`(對應 Phase 1–3 + 文檔),並走 skill 內的精簡閘門(G1*/G2/G3*)。`steering_architect / architect / security / performance / analyzer / refactorer / mentor` **不主動 spawn**,僅在觸發條件(新 repo、敏感資料、效能瓶頸、難解 bug 等)或使用者要求時啟用。使用者說「**使用 Full Industrial Workflow**」才恢復下方完整 5 階段 5 閘門。

閘門速查(Full Industrial;全有或全無,任一不過不得推進):
```
G0  .ai-rules 三檔齊全且使用者確認
G1  requirements 全 EARS 可驗收;design 經 architect+security 簽核;tasks 原子化回指需求;[doc_curator] decisions/ 有取捨記錄(含 10x、最失敗點)
G2  tasks 全勾選;每項驗收標準有測試通過;無越界改動
G3  單元+集成+E2E 全綠;security 無 High/Critical;performance 在預算內;[doc_curator] evidence/ 更新,AI 產物有 eval 結果
G4  重構/優化前後行為一致;架構或產品有變則回寫 specs+ADR;[doc_curator] PROJECT-LOG 追加,過期文檔刷新
事故  [doc_curator] runbooks/ 有手冊,postmortems/ 有無責復盤
```
> 完整生命週期、產物 schema、回饋邊規約見 skill **`spec-dev-loop`**(`.codex/skills/spec-dev-loop/SKILL.md`)。

## 鐵律
- 規劃/審查角色(planner / architect / security / analyzer / mentor)**不寫產品碼**。
- 任一 AI 產物(RAG 回答、Agent 工具調用、AI 生成 diff)上線前必過 `docs/evidence/ai-evals/` 的 rubric。
- `doc_curator` 全程維護 `docs/`,在 G1/G3/G4 與事故後捕捉對應產物——專案隨時可被拷問、可被接手。