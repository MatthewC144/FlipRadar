# Whatnot FlipRadar

Evidence-backed pricing for collectibles from a single browser scan.

Whatnot FlipRadar is a Chrome extension and local FastAPI service that turns a captured product image into a traceable valuation for live resale decisions. It combines visual recognition, structured product identity, marketplace comparable retrieval, evidence-quality gates, and deterministic valuation while keeping slow or uncertain verification work off the initial response path.

> Current focus: carded Hot Wheels. The workflow and provider interfaces are designed to support additional collectible categories.

## Why this project exists

Visual-search titles and marketplace listings are noisy. A plausible Lens result may contain marketplace prefixes, collection numbers, packaging terms, or the wrong casting. Marketplace search can then return lots, loose items, customs, damaged cards, unrelated variants, or unsupported asking-price outliers.

Whatnot FlipRadar treats pricing as an evidence pipeline rather than a single model response:

1. identify the likely product;
2. normalize it into a structured identity;
3. build bounded marketplace queries;
4. reject non-comparable evidence;
5. calculate a deterministic, sold-first valuation;
6. expose warnings, rejected comparisons, and stage timings to the user.

## Architecture

```mermaid
flowchart TD
    EXT["Chrome extension<br/>capture + progressive UI"]
    API["FastAPI scan API<br/>origin, token, request validation"]
    SERVICE["ScanService<br/>lifecycle + progress + stale-write guard"]

    subgraph WF["LangGraph typed workflow"]
        REC["Visual recognition<br/>optional crop fails open"]
        ID["Identity normalization<br/>Identity AI + deterministic fallback"]
        ACTIVE["Active comps<br/>fast asking-price proxy"]
        GATE["Evidence gates<br/>relevance + listing-form checks"]
        VAL["Deterministic valuation<br/>sold preferred / active proxy"]
    end

    SOLD["Sold comps<br/>background stronger evidence"]
    VERIFY["Optional candidate verifier<br/>selective repricing"]
    CONTRACTS["Generated TypeScript / Python contracts"]

    EXT --> API --> SERVICE --> REC
    REC --> ID --> ACTIVE --> GATE --> VAL
    VAL -->|"first usable result"| SERVICE
    SERVICE --> EXT

    ID -. "late query" .-> SOLD
    SOLD -.-> GATE
    VAL -. "selective route" .-> VERIFY
    VERIFY -. "material identity change" .-> ID
    VAL -. "fresh refinement only" .-> SERVICE

    CONTRACTS --- EXT
    CONTRACTS --- API
```

The browser extension and Python service share generated contracts. Recognition, candidate verification, identity normalization, comparable providers, evidence verification, and valuation are injected behind explicit ports so fixture tests and live providers exercise the same workflow semantics.

Current implementation boundaries are documented in
`docs/architecture-layer-boundaries.md`; provider adapters normalize external
payloads while domain policy owns evidence eligibility and valuation safety.

## Key engineering decisions

- **Hybrid AI and deterministic policies.** Models handle ambiguous perception and optional verification. Identity gates, evidence rejection, degradation semantics, and valuation remain explainable and regression-testable.
- **Fast path plus background refinement.** Active listings can produce an initial result quickly; slower sold retrieval and conditional AI verification update the scan asynchronously.
- **Degraded results are explicit.** Provider timeouts, insufficient evidence, and low-confidence identity do not silently become prices. A degraded response suppresses an unsafe valuation and carries a retryable domain error when appropriate.
- **Evidence before arithmetic.** Lots, sets, loose items, damaged packaging, custom builds, parts-only listings, wrong castings, and unsupported outliers are filtered before valuation.
- **One contract across two runtimes.** Generated TypeScript and Python types prevent the extension and service from drifting as workflow state evolves.
- **Provider seams over provider lock-in.** Visual search, active prices, sold prices, candidate verification, and identity normalization can be replaced without rewriting orchestration.

## Repository layout

```text
apps/extension/                 Chrome extension, capture flow, and progressive UI
packages/contracts/             Shared schema and generated Python contracts
services/agent/                 FastAPI service, LangGraph workflow, providers, and tests
services/agent/tests/fixtures/  Deterministic evaluation datasets
docs/                           Architecture, decisions, evidence, benchmark reports, and project log
```

## Local development

### Prerequisites

- Node.js 24
- pnpm 10.15.1 via Corepack
- Python 3.12 and uv
- Chrome or Chromium
- Provider credentials for live recognition/pricing; fixture and unit tests do not require paid-provider calls

### Install

```bash
corepack enable
pnpm install --frozen-lockfile

uv sync --project services/agent --locked
```

The offline checks below run without a local configuration or provider credentials.

Optional backend subject crop uses Grounding DINO and heavyweight vision
dependencies. It is disabled by default and is not required for normal tests or
local development. Install it only for crop-specific experiments:

```bash
uv sync --project services/agent --locked --extra crop
```

### Build and verify

```bash
pnpm typecheck
pnpm test
pnpm build
```

Run the deterministic quality gates individually:

```bash
pnpm agent:eval:identity-normalization
pnpm agent:eval:identity-query-plan
pnpm agent:eval:sold-relevance
pnpm agent:eval:evidence-relevance
```

### Run an offline browser scan

```bash
uv pip install --python services/agent/.venv/bin/python playwright==1.61.0
services/agent/.venv/bin/python -m playwright install chromium
pnpm test:browser
```

This runs the built extension in an isolated Chromium profile against a temporary loopback API. The test substitutes the local video host and a free loopback port in a temporary bundle copy. It delays the simulated sold provider until the first asking price reaches the page. It also checks rejected candidates, sparse sales, timeouts, corrections and a blocked scan. The production manifest stays unchanged.

### Run the local service for live scans

1. Run `pnpm build`, then load `apps/extension/dist` in Developer mode at `chrome://extensions`.
2. Follow [local pairing](docs/runbooks/local-agent-pairing.md#configure) to create a local `.env`, configure providers and set the same session value in the extension service worker. Repeat pairing after a browser restart or extension reload. The production extension sends live requests. Keep provider keys on the server.
3. From the repo root, export the configured variables and start one worker.

```bash
set -a
source .env
set +a
pnpm agent:start
```

The API uses port 8765. Check [scan lifecycle and recovery](docs/runbooks/scan-lifecycle.md) before enabling SQLite. Screenshots can leave the machine when using live recognition. Keep dataset collection and debug captures off unless you have permission to retain those frames.

## Security model

- The agent listens on loopback and validates the expected host.
- Scan writes require the configured extension origin. All scan requests require a session token, including progress polling.
- Request size is bounded before scan processing.
- API keys stay server-side and are represented only by empty placeholders in `.env.example`.
- Debug provider payload capture is opt-in and intended only for sanitized local diagnosis.

## Known limitations

- Live visual recognition is still the largest quality bottleneck; current fixed-fixture scores do not measure unseen-image top-1 casting accuracy.
- Grounding DINO subject crop is viable but too slow on the measured CPU path to enable by default without a GPU or lighter detector.
- Active asking prices are lower latency but weaker evidence than sold transactions.
- Live provider latency, quotas, and marketplace drift make paid smoke tests unsuitable as deterministic CI gates.
- Current evaluation is strongest for carded Hot Wheels and should not be generalized to every collectible category.

## Documentation

- [Benchmark methodology and results](docs/BENCHMARKS.md)
- [Provider timeout and budget policy](docs/provider-budget-policy.md)
- [Architecture layer boundaries](docs/architecture-layer-boundaries.md)
- [AI workflow architecture](docs/ai-agent-workflow-architecture.md)
- [AI agent system deep dive](docs/ai-agent-system-deep-dive.md)
- [AI identity-layer verification](docs/evidence/ai-identity-layer-verification.md)
- [Engineering project log](docs/PROJECT-LOG.md)

## Project status

Whatnot FlipRadar is an independent engineering portfolio project and local decision-support tool. It is not affiliated with, endorsed by, or sponsored by Whatnot. It does not automatically bid, purchase, or list items. Valuations are estimates derived from available evidence and should be manually verified before a transaction.
