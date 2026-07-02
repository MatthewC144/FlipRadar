# ADR — Recognition model and reference catalog artifacts

- **Status:** Proposed / BLOCKED
- **Date:** 2026-06-29
- **Feature:** `manual-scan-valuation-poc`
- **Task:** 1
- **Decision owners:** backend proposes; security and the user-designated data steward approve

## Context

The confirmed design proposes OpenCLIP ViT-B-32 embeddings and a separate carded Hot Wheels reference catalog. Task 1 requires immutable, digest-verifiable, non-executable artifacts before any benchmark or product implementation. A repository label alone is not sufficient: the dossier must distinguish code, model-weight, training-data, and catalog-data rights, and it must preserve model-card use restrictions.

No model weights were downloaded while preparing this ADR.

## Decision

Record `laion/CLIP-ViT-B-32-laion2B-s34B-b79K` as the sole current **candidate**, pinned to:

- revision `08f73555f1b2fb7c82058aebbd492887a94968ef`;
- file `open_clip_pytorch_model.safetensors`;
- 605,143,316 bytes;
- SHA-256 `ac4f8c4b88af6d963118cbf40ad93176d092abbedfcb752601ae1866352656e6`.

The digest and size come from the Git LFS pointer committed by the publisher at that immutable revision. A later approved provisioning step must download by the full commit URL, compute SHA-256 locally, check the byte size, and install only on an exact match. Runtime download is forbidden.

The candidate is **not approved** by this ADR. Although the repository/model card labels it MIT and OpenCLIP code is MIT, the same model card says deployed use is out of scope and constrained image search is not recommended without thorough in-domain testing against a fixed taxonomy. LAION also states that LAION-5B metadata is CC-BY-4.0 while source images remain under copyright, and recommends the dataset for research rather than ready-to-go industrial products. Security plus the rights owner must decide whether the PoC use is acceptable; this ADR does not make that legal or security determination.

No lawful immutable carded Hot Wheels reference catalog was identified. Do not fabricate one, scrape one, or reuse golden evaluation frames as their own nearest-neighbor references. Task 1 therefore remains `FAIL/BLOCKED`.

## Loader and supply-chain invariants

- Accept only the manifest's full immutable revision, exact filename, expected size, and SHA-256.
- Accept weights/catalog tensors only through a safetensors data API after digest verification.
- Never use floating tags or branches in provisioning or runtime configuration.
- Never perform model or catalog network download at runtime.
- Never load pickle, joblib, arbitrary Python objects, or `torch.load`.
- Keep the catalog data-only; executable code, paths, commands, file descriptors, and secrets are invalid.
- Fail closed when either artifact is absent, unapproved, or mismatched.
- Preserve model/catalog identity and digest in benchmark and evaluation evidence.

## Alternatives considered

1. **Use `main` or an OpenCLIP pretrained alias.** Rejected because both float and can resolve to different bytes later.
2. **Use the repository's `.bin` checkpoint.** Rejected because the design explicitly prohibits pickle/object deserialization and requires safetensors.
3. **Treat the repository's MIT label as complete deployment clearance.** Rejected because it would erase explicit model-card warnings and unresolved training-image rights.
4. **Create a catalog from public web or marketplace images.** Rejected absent item-level rights, allowed-use, retention, and redistribution evidence.
5. **Use golden evaluation frames as the catalog.** Rejected because it leaks evaluation examples into nearest-neighbor references and invalidates the required evaluation.

## Consequences

- Task 2 cannot begin because Task 1 has not passed.
- Product code and recognition benchmarks remain blocked.
- The exact model candidate can be reviewed without repeatedly resolving a moving repository head.
- A rights-cleared catalog remains a necessary user/data-steward input.
- Approval may select a different model; that change must produce a new immutable manifest entry and ADR revision rather than silently replacing bytes.

## Approval record

| Reviewer | Scope | Status | Date | Evidence |
|---|---|---|---|---|
| backend | Candidate identity and technical dossier | Prepared, not an approval | 2026-06-29 | `docs/evidence/model-supply-chain/manifest.yaml` |
| security | Supply-chain, loader, and deployment risk | PENDING | — | — |
| User-designated data steward | Model/catalog rights and allowed use/redistribution | PENDING | — | — |

## Primary sources

- [Immutable safetensors commit and Git LFS SHA-256](https://huggingface.co/laion/CLIP-ViT-B-32-laion2B-s34B-b79K/commit/08f73555f1b2fb7c82058aebbd492887a94968ef)
- [LAION model card/repository](https://huggingface.co/laion/CLIP-ViT-B-32-laion2B-s34B-b79K)
- [OpenCLIP MIT license](https://github.com/mlfoundations/open_clip/blob/main/LICENSE)
- [LAION-5B purpose, warnings, and data licensing](https://laion.ai/blog/laion-5b/)
- [Hugging Face immutable revision download behavior](https://huggingface.co/docs/huggingface_hub/guides/download)
