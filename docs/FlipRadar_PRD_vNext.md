# FlipRadar PRD vNext

## AI-Assisted Vehicle Identification and Reliable Valuation Pipeline

**Status:** Draft  
**Product stage:** MVP optimization and identity-accuracy improvement  
**Primary scope:** LangGraph workflow, vehicle identification, multimodal candidate verification, cache correctness, valuation safety, performance, and observability  
**Out of scope:** Extension UI redesign, paid-provider race, aggressive short timeouts, full job-recovery system

---

## 1. Executive Summary

FlipRadar is a decision-support tool for live auctions and rapid product evaluation.

Current flow:

```text
Chrome Extension captures livestream frame
→ Local FastAPI Agent
→ Google Lens / Serper Lens recognition
→ Active / Sold listing retrieval
→ Valuation policy
→ Suggested pricing result
```

The project already includes:

- Chrome Extension
- Local FastAPI Agent
- LangGraph pipeline
- Recognition provider abstraction
- Active and sold comp providers
- Progressive scan API
- SQLite persistence
- Recognition cache
- Comp cache
- Stale-while-revalidate
- Provider timing diagnostics
- Apify async-run feature flag
- JSON Schema generated TypeScript and Python contracts

The primary problem is no longer only external API latency. The larger product risk is inaccurate vehicle identity. General-purpose Lens results often return visually similar products rather than an exact casting, edition, year, or SKU. If a wrong candidate enters the pricing pipeline, FlipRadar may retrieve irrelevant comps, calculate a misleading max bid, and store incorrect data in cache.

The target architecture is therefore:

```text
Candidate generation
→ Evidence-based identity verification
→ Confidence routing
→ Pricing only after identity confirmation
→ Cache only verified identity
```

This PRD proposes upgrading the current three-step LangGraph pipeline into a controlled AI-assisted verification workflow. The system should prefer abstention over confident-looking wrong valuation.

---

## 2. Product Vision

FlipRadar should not only answer:

```text
What does this image resemble?
```

It should answer:

```text
What are the plausible product identities?
What visual and text evidence supports each candidate?
What evidence conflicts with each candidate?
Is identity confidence sufficient to run pricing queries safely?
```

Core product principle:

> Provide valuation only when the identity evidence is sufficient. When evidence is insufficient, stop safely instead of producing a precise-looking wrong answer.

---

## 3. Product Principles

### 3.1 Correctness over completeness

A clear `ambiguous` or `unable to verify` result is safer than a wrong product identity with a precise price.

### 3.2 AI verifies candidates instead of freely guessing

The multimodal AI should not receive an open-ended prompt such as:

```text
What car is this?
```

It should receive a bounded task:

```text
These are the top Lens candidates. Compare them against the visible evidence and determine whether one candidate is sufficiently supported.
```

### 3.3 No paid-provider race

The system must not call multiple paid recognition or pricing providers simultaneously for the same stage. This avoids:

- duplicated token/API cost
- unnecessary credit usage
- rate-limit pressure
- difficult provenance analysis

One configured provider should remain selected per stage.

### 3.4 Aggressive timeout is not the main performance strategy

External providers may legitimately require substantial time. Timeouts remain safety boundaries, but the system should improve speed through:

- conditional AI verification
- better candidate gating
- verified cache reuse
- local frame selection
- avoiding invalid comp queries

### 3.5 Cache must preserve evidence quality

A candidate result is not equivalent to a confirmed identity. Only verified identities may be reused as trusted recognition output.

---

## 4. Scope

### 4.1 Included

- LangGraph workflow expansion
- Lens candidate generation
- Multimodal AI candidate verifier
- Identity confidence gate
- Raw evidence cache
- Candidate cache
- Verified identity cache
- Safer comp-cache identity
- Multi-frame capture foundation
- Vehicle-identification evaluation dataset
- Scan-level trace and provider timing
- Stale-refresh resource control
- SQLite stability improvements

### 4.2 Excluded

- Extension UI redesign
- concurrent paid-provider race
- full restart/resume job recovery
- distributed queue infrastructure
- Redis, Kafka, or similar infrastructure
- automated bidding or purchasing
- full Hot Wheels catalog implementation in the first release
- custom model fine-tuning in the first release

SQLite remains useful for history, cache, timings, provider runs, and diagnostics, but full interrupted-job recovery is not required in this phase.

---

## 5. Current Problems

### 5.1 Lens confidence does not equal vehicle identity confidence

Current recognition confidence is largely derived from agreement among normalized search-result titles. This measures result-title consensus, not direct image-to-product certainty.

A group of visually similar but incorrect results can be consistently wrong.

### 5.2 Single livestream frames often contain insufficient evidence

Common problems include:

- vehicle occupies a small image region
- hand or packaging obstruction
- motion blur
- reflections
- livestream compression
- unreadable packaging text
- only one vehicle angle
- distracting background objects

### 5.3 Wrong identity contaminates the full pipeline

Current failure chain:

```text
Lens returns wrong candidate
→ wrong marketplace keyword
→ unrelated sold/active listings
→ wrong valuation
→ wrong cache entry
```

Cache can therefore accelerate an error unless identity quality is verified before trusted reuse.

### 5.4 Current comp cache identity is too broad

A simplified canonical keyword may collapse distinct variants such as:

- production year
- series
- colorway
- mainline vs premium
- chase / treasure hunt
- carded vs loose
- different casting versions
- custom or reproduction items

Search keywords and cache identity must be separate concepts.

### 5.5 LangGraph currently has limited orchestration responsibility

The current graph mainly follows:

```text
recognize_item
→ retrieve_comps
→ calculate_valuation
```

Complex workflow behavior is distributed across `app.py`, cache wrappers, background tasks, provider polling, and late sold refresh. LangGraph should become the primary identity and valuation decision workflow.

### 5.6 Stale refresh has no global concurrency limit

Current stale cache refresh uses daemon threads. Duplicate refresh for the same key is suppressed, but many different stale keys can still create many concurrent threads and provider calls.

This is not the primary product problem, but a bounded executor should eventually limit concurrent refresh work.

---

## 6. Target Architecture

Target high-level flow:

```text
Capture multiple frames
→ Evaluate frame quality
→ Select best frame
→ Generate Lens candidates
→ Extract visual/text evidence
→ Verify candidates with multimodal AI when required
→ Identity confidence gate
→ Retrieve pricing evidence
→ Validate comp identity
→ Calculate valuation
→ Cache verified identity and valid comps
```

Target LangGraph:

```text
START
  ↓
prepare_frames
  ↓
select_best_frame
  ↓
generate_lens_candidates
  ↓
extract_visual_evidence
  ↓
route_identity_confidence
  ├─ strong evidence → confirm_identity
  ├─ medium evidence → verify_candidate
  └─ weak evidence → ambiguous_result
                         ↓
verify_candidate
  ↓
route_verification
  ├─ confirmed → retrieve_comps
  ├─ ambiguous → ambiguous_result
  └─ rejected → rejected_result
                         ↓
retrieve_comps
  ↓
validate_comp_identity
  ↓
route_comp_quality
  ├─ valid → calculate_valuation
  └─ invalid → degraded_result
                         ↓
calculate_valuation
  ↓
cache_verified_identity
  ↓
END
```

The graph should use:

- deterministic nodes for capture, preprocessing, provider calls, comp validation, and valuation
- AI nodes for evidence extraction and candidate verification
- rule-based gates for confidence, conflicts, and pricing authorization

This is a controlled agentic workflow, not an unrestricted autonomous agent.

---

## 7. Identity Domain Model

### 7.1 Identity status

Add:

```text
unverified
confirmed
ambiguous
rejected
unsupported
insufficient_image_quality
```

### 7.2 Decision readiness

Add:

```text
no_result
identity_only
provisional
usable_with_warning
sold_verified
```

### 7.3 Pricing basis

Add:

```text
none
active_asking
sold_transaction
```

These fields should become explicit contract fields rather than being inferred indirectly from errors, warnings, and evidence arrays.

---

## 8. Multimodal AI Candidate Verifier

### 8.1 Purpose

The verifier compares Lens candidates against the captured image. It does not generate unrestricted new product names.

Inputs:

- one cropped and resized vehicle image
- up to three Lens candidates
- candidate confidence values
- representative Lens titles
- optional OCR text
- optional extracted visual attributes

Expected output:

```json
{
  "status": "confirmed",
  "selected_candidate_index": 0,
  "confidence": 0.83,
  "pricing_allowed": true,
  "supporting_evidence": [
    "Visible Skyline text on packaging",
    "Rear wing profile supports candidate 1"
  ],
  "conflicts": [],
  "missing_evidence": [
    "Exact production year is not readable"
  ]
}
```

### 8.2 Required statuses

```text
confirmed
ambiguous
rejected
insufficient_image_quality
```

### 8.3 Required behavior

The verifier must:

- select only from supplied candidates
- abstain when evidence is insufficient
- return supporting evidence
- return conflicts
- return missing evidence
- explicitly return `pricing_allowed`
- produce strict structured output
- avoid long narrative output

### 8.4 Verifier interface

Create a provider-neutral port:

```python
class CandidateVerificationPort(Protocol):
    adapter_id: str

    def verify(
        self,
        *,
        frame: bytes,
        candidates: list[Candidate],
        evidence: list[IdentityEvidence],
    ) -> VerificationResult:
        ...
```

Supported implementations may include:

- OpenAI multimodal verifier
- Gemini multimodal verifier
- local vision-language model
- deterministic test verifier

LangGraph must depend on this interface rather than a specific SDK.

---

## 9. Conditional Verifier Routing

AI verification adds latency and cost, so it should be conditional after evaluation data is available.

### 9.1 Direct confirm path

A candidate may bypass AI verification only when all configured requirements are met, for example:

- high top-candidate confidence
- clear margin between first and second candidate
- explicit model text or strong identity evidence
- no year, series, or casting conflict
- candidate name is not generic

Initial experimental thresholds:

```text
top confidence >= 0.85
top-1 vs top-2 confidence gap >= 0.30
at least one strong identity signal
no strong identity conflict
```

These are starting points only and must be calibrated against real labeled scans.

### 9.2 Multimodal verification path

Call the verifier when:

- Lens confidence is medium
- top candidates are close
- models are visually similar
- packaging text is partially visible
- titles conflict
- evidence is promising but incomplete

### 9.3 Immediate abstention path

Do not call comp providers when:

- no candidate exists
- frame quality is insufficient
- top confidence is extremely low
- candidates cannot be visually distinguished
- verifier returns `ambiguous`
- verifier returns `rejected`
- `pricing_allowed` is false

---

## 10. Performance and Cost Impact

A multimodal verifier adds one external AI request for scans routed through verification.

However, it may reduce:

- incorrect comp-provider calls
- unnecessary Apify runs
- wrong cache entries
- repeated rescans caused by bad results
- total cost per correct result

Performance should be evaluated using:

```text
identity precision
wrong valuation rate
abstention rate
time to usable result
verifier call rate
comp API calls per scan
total cost per correct result
```

Latency controls:

- verifier is conditional
- use one cropped image
- use 640–768 px long edge where possible
- pass no more than three candidates
- require compact JSON output
- do not run comp retrieval until verification succeeds

This sequential approach may be slower on a valid medium-confidence scan but can be faster and cheaper than performing a long comp search for an incorrect identity.

---

## 11. Multi-Frame Capture

### 11.1 Goal

Improve image quality without increasing Lens provider calls.

### 11.2 Proposed behavior

Capture several nearby frames, for example:

```text
T-300 ms
T0
T+300 ms
```

Evaluate locally using:

- sharpness
- vehicle-region size
- contrast
- obstruction level where feasible

Only the best frame is sent to Lens.

Other frames may later support:

- OCR
- multimodal verification
- cross-frame consistency

### 11.3 Initial implementation

The first multi-frame version should:

- capture three frames
- select one using local sharpness/quality scoring
- call Lens once
- avoid multi-image AI input until single-image verifier evaluation is complete

---

## 12. Cache Redesign

### 12.1 Raw evidence cache

Store evidence without claiming confirmed identity:

- normalized Lens hits
- representative titles
- OCR text
- frame metadata
- provider payload summaries

### 12.2 Candidate cache

Store unverified candidate sets:

```json
{
  "status": "unverified",
  "candidates": [],
  "provider": "...",
  "created_at": "...",
  "verifier_version": null
}
```

Candidate cache can accelerate re-verification, but must not directly authorize pricing.

### 12.3 Verified identity cache

Write only when:

- `identity_status=confirmed`
- `pricing_allowed=true`
- confidence meets configured threshold
- no strong conflict exists
- verifier or strong deterministic rules passed

Suggested key inputs:

```text
recognition provider
normalized frame fingerprint
candidate-set hash
verifier adapter/version
identity schema version
```

### 12.4 Comp cache

Comp cache identity should include:

- provider
- provider operation/version
- marketplace
- normalized verified identity
- brand/model/casting
- year or edition when known
- condition
- identity anchors
- evidence kind
- cache schema version

Search keyword and cache identity must be generated separately.

---

## 13. Proposed LangGraph State

```python
class GraphState(TypedDict):
    request: ScanRequest

    frames: list[bytes]
    selected_frame: bytes
    selected_frame_sha256: str

    lens_hits: list[RecognitionHit]
    candidates: list[Candidate]

    visual_evidence: list[IdentityEvidence]
    ocr_texts: list[str]

    verification: VerificationResult | None
    identity_status: str
    identity_confidence: float
    identity_conflicts: list[str]

    evidence: list[PriceEvidence]
    valuation: ValuationResult | None

    decision_readiness: str
    pricing_basis: str

    warnings: list[str]
    error: DomainError | None
    timings: list[StageTiming]
```

Recommended nodes:

```text
prepare_frames
select_best_frame
generate_lens_candidates
extract_visual_evidence
route_identity_confidence
verify_candidate
route_verification
build_comp_query
retrieve_active_comps
retrieve_sold_comps
validate_comp_identity
route_comp_quality
calculate_valuation
cache_verified_identity
```

---

## 14. Comp Validation

Identity confirmation does not automatically make all marketplace results valid.

Validate each comp for:

- brand match
- model/casting match
- identity-anchor coverage
- edition/year consistency
- lot vs single item
- carded vs loose condition
- scale mismatch
- custom item
- reproduction item
- materially different variant

When valid sold references are insufficient:

- do not produce a sold-verified valuation
- optionally retain an active-asking provisional estimate
- explicitly set `pricing_basis`
- explicitly set `decision_readiness`

---

## 15. Stale Refresh Resource Control

Current stale refresh can remain asynchronous, but should move from unlimited daemon-thread creation to a bounded executor.

Recommended initial implementation:

```python
ThreadPoolExecutor(max_workers=2)
```

Requirements:

- maximum two concurrent stale refreshes
- duplicate refresh suppression per cache key
- refresh failure must not fail the user scan
- provider timing records refresh status

This is an engineering hardening item, not the primary identity-accuracy feature.

---

## 16. Persistence Scope

SQLite remains in scope for:

- scan history
- caches
- provider timings
- provider-run metadata
- diagnostics

Full job recovery is not required in this phase. Incomplete provider work may result in a degraded/unavailable response and a later user rescan.

---

## 17. Observability

### 17.1 Standard timing stages

Use a consistent taxonomy:

```text
scan.total
capture.frame_selection
recognition.cache_lookup
recognition.provider
recognition.normalize
identity.rule_gate
identity.ai_verifier
comp.cache_lookup
comp.provider
comp.validation
valuation.calculate
```

### 17.2 Required dimensions

Each timing event should include where applicable:

- scan_id
- provider_id
- stage
- duration_ms
- status
- cache_state
- identity_status
- candidate_count
- error_code

### 17.3 Core metrics

Track:

- Lens-only identity accuracy
- verified identity accuracy
- wrong valuation rate
- abstention rate
- verifier call rate
- verifier confirmation rate
- verifier rejection/ambiguity rate
- cold-scan p50/p90
- warm-scan p50/p90
- recognition cache hit rate
- verified identity cache hit rate
- comp cache hit rate
- external API calls per correct result

---

## 18. Evaluation Dataset

Before optimizing thresholds, build a labeled dataset of at least 100–300 real livestream captures.

Each sample should include:

- original frame
- correct brand
- correct model/casting
- correct year/series when known
- Lens candidates
- Lens confidence
- verifier result
- final identity status
- whether pricing was allowed
- generated comp query
- final valuation correctness
- stage latency

Error taxonomy:

```text
wrong_brand
wrong_model
wrong_casting
wrong_year
wrong_edition
wrong_condition
ambiguous_image
insufficient_text
similar_visual_match
```

The dataset should be versioned and used for repeatable regression evaluation.

---

## 19. Success Criteria

### 19.1 Accuracy

Initial target:

```text
confirmed identity precision >= 90%
wrong valuation rate reduced by at least 50% relative to Lens-only baseline
```

A higher abstention rate is acceptable if wrong valuations fall materially.

### 19.2 Cost

- verifier must not run on every scan after threshold calibration
- no concurrent paid-provider race
- verifier should reduce invalid comp calls
- report total cost per correct result

### 19.3 Performance

- verifier receives one small image
- no more than three candidates
- structured short output only
- comp retrieval begins only after pricing authorization
- cold and warm latency reported separately

---

## 20. Feature Flags

Add:

```text
FLIPRADAR_ENABLE_MULTIMODAL_VERIFIER
FLIPRADAR_VERIFIER_PROVIDER
FLIPRADAR_VERIFIER_MODEL
FLIPRADAR_VERIFIER_MIN_LENS_CONFIDENCE
FLIPRADAR_VERIFIER_DIRECT_CONFIRM_THRESHOLD
FLIPRADAR_VERIFIER_MIN_PRICING_CONFIDENCE
FLIPRADAR_ENABLE_MULTI_FRAME_CAPTURE
FLIPRADAR_FRAME_CAPTURE_COUNT
FLIPRADAR_ENABLE_VERIFIED_IDENTITY_CACHE
```

All new identity features should initially be feature-flagged for controlled evaluation.

---

## 21. Implementation Roadmap

### Phase 0: Evaluation foundation

- collect real recognition failures
- define annotation format
- establish Lens-only baseline
- measure identity accuracy
- measure wrong valuation rate
- record cold/warm latency

### Phase 1: Identity state and safety gate

- add `identity_status`
- add `decision_readiness`
- add `pricing_basis`
- block low-confidence candidates from comp search
- separate raw evidence from verified identity
- prevent unverified candidate results from entering trusted cache

### Phase 2: Multimodal candidate verifier

- add `verification.py`
- add verification port
- add one multimodal adapter
- add deterministic fake verifier for tests
- add LangGraph `verify_candidate` node
- add conditional routing
- require structured output
- add feature flags
- add evaluation logging

### Phase 3: Multi-frame input

- capture three frames
- add local quality selection
- call Lens only once
- compare single-frame and selected-frame accuracy
- defer multi-frame AI input until results justify it

### Phase 4: Comp-cache correctness

- separate search query from cache identity
- include condition
- include identity anchors
- include provider/version and schema version
- prevent cross-casting cache collisions

### Phase 5: Local catalog retrieval

- build an initial catalog subset
- add local embedding search
- return top-N local candidates
- merge Lens and catalog candidate evidence
- use AI verifier as a reranker

Local catalog retrieval does not count as paid-provider race because it runs locally and does not add external provider tokens.

### Phase 6: Engineering hardening

- replace stale daemon-thread fan-out with bounded executor
- add SQLite busy timeout
- add schema migrations
- add data-retention cleanup
- standardize timing taxonomy
- improve readiness health reporting
- separate `app.py` provider factory and scan-service responsibilities

---

## 22. Recommended First Release

The first evaluable release should contain only:

```text
Lens candidate generation
→ identity confidence gate
→ multimodal candidate verifier
→ confirmed identity only enters comp retrieval
→ only verified identity enters trusted cache
```

Do not include in the first release:

- full OCR pipeline
- complete local catalog
- embedding retrieval
- fine-tuning
- full multi-frame AI input
- full job recovery
- paid-provider race

This release should answer:

- Does verifier precision materially exceed Lens-only precision?
- Does wrong valuation rate decline?
- What latency does verification add?
- How often can direct-confirm bypass AI?
- Does verification reduce invalid comp calls?
- Is total cost per correct result improved?

---

## 23. Final Recommendation

FlipRadar should prioritize:

```text
identity verification
evidence quality
confidence routing
safe abstention
verified cache correctness
```

It should not prioritize additional providers, shorter timeouts, or higher raw cache-hit rate until identity precision is controlled.

Recommended product architecture:

```text
Lens candidates
+ cropped product image
+ optional multi-frame/local evidence
→ LangGraph multimodal verifier
→ identity safety gate
→ confirmed identity only
→ comp retrieval and validation
→ valuation
```

LangGraph should remain and become the main controlled workflow layer, using:

```text
fixed workflow skeleton
+ AI verification nodes
+ deterministic safety gates
```

This approach preserves the AI-agent nature of the project while maintaining cost control, testability, reproducibility, and user decision safety.
