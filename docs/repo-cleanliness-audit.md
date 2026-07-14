# FlipRadar Repo Cleanliness Audit

Date: 2026-07-14

## Summary

The project is structurally clean enough for the current MVP stage. Runtime code is concentrated in three expected areas:

- `services/agent/src/flipradar_agent/` for FastAPI, LangGraph orchestration, providers, cache, persistence, valuation, and verifier ports.
- `apps/extension/src/` for Chrome extension content UI and service worker transport.
- `packages/contracts/` for generated API contracts shared by agent and extension.

The main cleanup performed in this pass was conservative: remove a dead extension skeleton entrypoint and delete ignored local runtime artifacts. Evaluation data and labeled outputs were retained because they are referenced by AI/evaluation evidence.

## Removed

- `apps/extension/src/index.ts`
  - Reason: unused skeleton export (`EXTENSION_SKELETON_READY`) with no imports, no manifest reference, and no Vite entrypoint role.
  - Evidence: `apps/extension/index.html` points to `/src/main.ts`; Chrome manifests point to built `content-script.js` and `service-worker.js`; `rg EXTENSION_SKELETON_READY` only matched the deleted file.

- Local ignored artifacts:
  - `.DS_Store`
  - Python `__pycache__/` directories
  - Reason: generated local files, ignored by `.gitignore`, not part of source or evidence.

## Keep

- `outputs/task40/` and `outputs/task45/`
  - Reason: tracked labeling workbooks and inspection files.
  - Evidence: `docs/evidence/ai-evals/sold-comp-relevance.md` links to `outputs/task40/sold-comp-relevance-labeling.xlsx`; these files document the sold-comp relevance labeling process.

- `evals/comp-relevance/`
  - Reason: tracked regression/evaluation inputs and outputs for sold-comp relevance.
  - Evidence: tests cover `comp_relevance_eval.py`, `comp_relevance_eval_v2.py`, and `comp_relevance_sample.py`; PRD reliability work requires AI/eval evidence.

- `services/agent/src/flipradar_agent/comp_relevance_eval*.py` and `comp_relevance_sample.py`
  - Reason: not runtime path, but intentionally retained as evaluation tooling.
  - Evidence: covered by `services/agent/tests/test_comp_relevance_eval*.py` and `test_comp_relevance_sample.py`.

- `FlipRadar_PRD.md`
  - Reason: tracked original upstream PRD for the manual scan valuation PoC.
  - Evidence: `specs/manual-scan-valuation-poc/requirements.md` cites it as source.

## Document debt fixed

- Replaced stale references to deleted `docs/FlipRadar_PRD_vNext.md` with explicit supersession notes and current reliability PRD reference.
- Added 2026-07-14 current-state overlays to `.ai-rules/product.md`, `.ai-rules/structure.md`, and `.ai-rules/tech.md` so future agents do not treat the original 2026-06-28 no-code/eBay-Browse-only steering baseline as the current implementation state.
- Preserved historical PROJECT-LOG entries while clarifying that the deleted vNext PRD is no longer an active file.

## Risks / do not delete without a separate decision

- Generated contract files under `packages/contracts/generated/`
  - They are generated, but intentionally committed so Python and TypeScript consumers share a stable contract.

- `docs/PROJECT-LOG.md`
  - Large, but it is the chronological audit trail. Consider future archival/splitting, not deletion.

- Ignored runtime directories such as `.browser-profile/`, `.flipradar/`, `debug-captures/`, `diagnostics/`, and `dist*/`
  - Safe to delete locally when not actively debugging, but they are intentionally ignored and not part of Git cleanliness.

## Suggested regression checks

Run after cleanup:

```bash
pnpm --filter @flipradar/extension test
pnpm --filter @flipradar/extension typecheck
pnpm --filter @flipradar/extension build
pnpm --filter @flipradar/contracts check
pnpm --filter @flipradar/contracts typecheck
pnpm --filter @flipradar/contracts test
PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest discover -s services/agent/tests
```
