---
name: spec-dev-loop
description: 規格驅動的開發閉環,支援兩種模式。預設 Lean Industrial(履歷專案/MVP/Side Project/個人開發:保留工業級架構、完整 Spec、前後端分層、API Contract 與 QA,但降低多 Agent 交叉審查與 token 消耗);使用者說「使用 Full Industrial Workflow」時恢復完整 5 階段 5 閘門。規劃並交付新功能時使用,協調 .codex/agents 角色,產出 specs/ 與 docs/。
---

# Skill: spec-dev-loop · 規格驅動開發閉環

把模糊的功能請求,變成可驗收、可追溯、可被拷問的交付。本 skill 有**兩種模式**:預設 **Lean Industrial**(精簡但仍工業級),與 **Full Industrial**(完整 5 階段、5 道閘門)。角色定義見 `.codex/agents/*.toml`,團隊契約見根 `AGENTS.md`。

---

## 開發模式(Development Modes)

### 1. Lean Industrial(預設)
**適用:** 履歷專案、MVP、Side Project、快速產品驗證、個人開發。
**目標:** 保留工業級架構、完整 Spec 與文檔、前後端分層、API Contract、QA 品質;同時**降低多 Agent 重複審查、降低 token 消耗**(Codex 每多 spawn 一個 subagent 都額外吃 token 與時間)。

**預設 Agent(主動使用)**
```
strategic_planner → task_executor → frontend / backend → qa → doc_curator
```

**非預設 Agent(不主動 spawn,僅在使用者要求或觸發條件時啟用)**

| Agent | 啟用時機 |
|---|---|
| steering_architect | 新 repo 建立、架構盤點 |
| architect | 大型架構調整、模組邊界爭議 |
| security | Authentication / Payment / 敏感資料 / 不可信外部輸入 |
| performance | 出現效能瓶頸,或需確認效能預算 |
| analyzer | 難以定位的 bug |
| refactorer | MVP 完成後整理程式、技術債累積 |
| mentor | 需要解釋概念 / onboarding |

**Lean Workflow**
```
功能請求(feature brief,如 Fliper.md)
    ↓
strategic_planner
    ↓
Spec(requirements → design → tasks)
    ↓
task_executor
    ↓
frontend / backend
    ↓
qa
    ↓
doc_curator
```

**Lean 模式下:**
- ✅ 保留:Requirements、Design、Tasks、前後端分層、API Contract、QA、Documentation、Project Log
- ❌ 不強制:architect review、security review、performance review、多輪交叉 review、Phase 0 steering、Phase 4 evolve
- → 以上只在**被觸發**(見上表)或使用者**明確要求**時恢復。

### 2. Full Industrial
**觸發:** 使用者明確說「**使用 Full Industrial Workflow**」(或要求完整 review / 啟用所有 Gate)。
**效果:** 恢復下方完整 5 階段、5 道閘門、所有交叉 review 與回饋邊。

> 下方「流程總覽 / 各階段 / 閘門判定」描述 **Full Industrial** 的完整形態。**Lean 預設只走其中子集**(`strategic_planner → task_executor → frontend/backend → qa → doc_curator`,對應 Phase 1–3 + 文檔),其餘階段與 review 按需啟用。

---

## 流程總覽(Full Industrial)
```
Phase 0 STEERING   steering_architect          → G0
Phase 1 SPEC       strategic_planner (+architect/security 諮詢) → G1
Phase 2 BUILD      task_executor → frontend/backend            → G2
Phase 3 VERIFY     qa (+security/performance)                  → G3
Phase 4 EVOLVE     refactorer/performance                      → G4
橫切             doc_curator(P1/P3/P4 與事故後捕捉)、mentor、analyzer(隨需)
```
**回饋邊:** G3 失敗→回 P2(實作錯)或 P1(設計錯);P4 架構變更→回寫 P1+ADR;P4 產品取捨→回寫 P0。事故復盤教訓→回灌 runbook,必要時回寫 specs。

## 各階段如何驅動(顯式 spawn)
> 標記:**[預設]** = Lean 與 Full 都走;**[按需]** = Lean 不主動 spawn,使用者要求或觸發條件時才啟用。

1. **[按需] Steering** —「用 `steering_architect` 掃描 repo 建立 `.ai-rules/`」(新 repo 才需要)。
2. **[預設] Spec** —「用 `strategic_planner` 規劃 `<feature>`」;**[按需]** Full 模式或敏感場景時「spawn `architect` 與 `security` 並行審 design」。逐份(requirements→design→tasks)請使用者確認。
3. **[預設] Build** —「用 `task_executor` 執行 `tasks.md` 的 Task N」;executor 視任務 spawn `frontend` 或 `backend`。
4. **[預設] Verify** —「用 `qa` 對照 requirements 驗收」;**[按需]** 涉敏感/效能時再「spawn `security`、`performance` 並行檢查」。
5. **[按需] Evolve** —「用 `refactorer` 清理重複碼」「用 `performance` 依基準優化」(通常 MVP 完成後或 Full 模式)。
6. **隨需** — 卡 bug 時「用 `analyzer` 找根因」;**[預設]** 每個里程碑後「用 `doc_curator` 更新 docs/」。

> Codex 預設 `max_depth = 1`,executor 再 spawn frontend/backend 需要 `max_depth >= 2`。見 `.codex/config.toml`。

## 產物 Schema(交接契約)
> Lean 與 Full 都產出 specs 三件套 + `docs/`;`review.md` 由 qa 產出。`ADR`、`runbooks/`、Security Notes 在對應 agent 被觸發時才填。

- `specs/<feature>/requirements.md` — EARS:`WHEN <事件> THE SYSTEM SHALL <可觀測行為>` / `IF <條件> THEN …` / `WHILE <狀態> …`。每條可被一個測試驗收。
- `specs/<feature>/design.md` — Overview / Architecture / Interfaces / Data Models / Error Handling / Security Notes / Testing Strategy / ADR(Lean 下 Security Notes、ADR 視需要)。
- `specs/<feature>/tasks.md` — `- [ ] N. <祈使任務> _(→R1,R3)_`,附 變更檔案 / 驗收標準 / 指派 agent。
- `specs/<feature>/review.md` — Verdict(PASS/FAIL)/ Coverage(需求→測試→結果)/ Findings(含回退階段)/ Carry-to-Phase4。
- `ADR-<n>` — Status / Context / Decision / Consequences。
- `docs/` — 由 `doc_curator` 維護:`decisions/`(取捨+10x+最失敗點+六維評分)、`runbooks/`(observability+症狀手冊+postmortems)、`evidence/`(覆蓋+CI+`ai-evals/` rubric)、`PROJECT-LOG.md`。

## 閘門判定

### Lean Industrial(預設,精簡閘門)
```
G1*  requirements 全 EARS 可驗收;design 涵蓋 Overview/Architecture/Interfaces/Data Models/Error Handling/Testing Strategy(Security Notes 視敏感度);tasks 原子化回指需求;三份確認;decisions/ 有取捨記錄
G2   tasks 全勾選;每項驗收標準有測試通過;無編譯/型別錯誤;無越界改動
G3*  單元+集成+E2E 全綠;qa review PASS;evidence/ 與 ai-eval 更新;PROJECT-LOG 追加
```
> G0(steering)、Phase 4(evolve)、architect / security / performance 簽核 → **被觸發時才納入閘門**。

### Full Industrial(完整閘門)
```
G0  .ai-rules 三檔齊全且使用者確認;技術棧/約束無未決
G1  requirements 全 EARS 可驗收;design 涵蓋八段且 architect+security 簽核;tasks 原子化回指需求;三份逐一確認;decisions/ 有取捨記錄
G2  tasks 全勾選;每項驗收標準有測試通過;無編譯/型別錯誤;無越界改動
G3  單元+集成+E2E 全綠;無 High/Critical 資安項;效能在預算內;review 列出 Minor;evidence/ 與 ai-eval 更新
G4  重構/優化前後行為一致;架構/介面/產品有變則回寫 design/product+ADR;PROJECT-LOG 追加;過期文檔刷新
```