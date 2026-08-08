# Real Noisy Scan Dataset

Status: collection-in-progress

This directory is the sanitized dataset target for the AI-agent production hardening work. The current collection window is 100–120 scan cases; broad human labeling should happen after enough diverse cases exist.

Rules:

- Store only human-reviewed, sanitized JSON cases and local frame files needed for manual verification.
- Do not commit base64 screenshots, staged-frame URLs, provider payloads, cookies, tokens, API keys, or authorization headers.
- Ground truth must come from human review, not from the current system output.
- Ambiguous exact variants should use `label_confidence: "ambiguous"` and must not be forced into exact-match accuracy.
- Raw debug material belongs in ignored locations such as `debug-captures/`; convert it into sanitized cases before adding it here.
- New scan drafts should start as `review_status: "pending_human_label"` and must not be used as ground truth until manually verified.
- Evidence AI is not the current live-scan objective. Keep collecting layered variant snapshots, but defer broad evidence-row labeling until the dataset reaches the 100–120 case collection window or a focused benchmark slice is explicitly selected.

Validation:

```bash
pnpm agent:eval:real-noisy-scans:validate
```

Milestone gate:

```bash
PYTHONPATH=services/agent/src:packages/contracts/generated/python \
  services/agent/.venv/bin/python -m flipradar_agent.real_noisy_scan_dataset \
  services/agent/tests/fixtures/real-noisy-scans/manifest.json \
  --enforce-minimum
```

The strict gate is expected to fail until at least 50 real, labeled cases cover at least 12 failure categories. The broader portfolio dataset target is 100–120 collected cases before another large manual-labeling pass.

Draft collection:

```bash
pnpm agent:dataset:collect-draft \
  --dataset-root services/agent/tests/fixtures/real-noisy-scans \
  --case-id hotwheels-001 \
  --scan-json /path/to/scan-result.json \
  --frame /path/to/frame.jpg \
  --frame-content-type image/jpeg \
  --variant-mode deterministic
```

The first live collection pass should run active-only / sold-disabled scans. Variant snapshots should be layered from the same captured frame and recognition result whenever possible:

1. `deterministic`
2. `identity_ai`
3. `identity_conditional_evidence_ai`
4. `full_multimodal_verifier`

If the full multimodal verifier changes the selected candidate, only the necessary downstream identity/evidence lookup should be rerun for that variant snapshot.

Layered live collection:

```bash
pnpm agent:dataset:collect-layered-live \
  --dataset-root services/agent/tests/fixtures/real-noisy-scans \
  --case-id hotwheels-001 \
  --frame /path/to/frame.jpg \
  --frame-content-type image/jpeg
```

Requirements:

- `FLIPRADAR_RECOGNITION_PROVIDER` must point to a live recognition provider.
- `FLIPRADAR_ACTIVE_PRICE_PROVIDER` must be configured.
- Sold retrieval is intentionally not used by this collector.
- OpenAI-backed Identity/Evidence/Candidate verifier layers use the existing `OPENAI_API_KEY` and model env vars; if missing, provider selection falls back according to backend rules and the snapshot records the effective provider.
