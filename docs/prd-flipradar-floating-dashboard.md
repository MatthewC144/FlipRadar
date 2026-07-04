# FlipRadar Floating Dashboard PRD

## 1. Overview

FlipRadar is a browser extension that helps livestream auction buyers make faster, safer bidding decisions by scanning the active video frame, identifying the product, retrieving market evidence, and presenting decision-support pricing.

The current manual scan panel is functional but behaves like a developer utility: it is fixed to the bottom-right corner, cannot be moved, cannot be minimized, and renders dense result text inside a `<pre>` block. This PRD defines the product and UX requirements for evolving the panel into a polished, draggable, minimizable floating dashboard that supports real auction workflows without blocking the livestream.

## 2. Problem Statement

Livestream auction buyers need to evaluate products while watching fast-moving video, reading chat, and preparing bids. A fixed bottom-right panel can cover important content, and dense text output slows down interpretation. Users need a lightweight overlay that can be moved out of the way, minimized when not needed, and expanded into a clear dashboard when they need pricing guidance.

## 3. Goals

1. Provide a clean, premium floating dashboard that feels production-ready rather than debug-oriented.
2. Allow users to drag the panel anywhere within the viewport.
3. Allow users to minimize the panel when they are not actively scanning or reviewing results.
4. Preserve existing manual scan behavior and progressive scan behavior.
5. Improve scan result readability through structured dashboard sections.
6. Ensure responsive behavior on small screens.
7. Improve accessibility with semantic HTML, keyboard-friendly controls, ARIA state, and live status updates.
8. Keep implementation maintainable inside the extension architecture.

## 4. Non-Goals

1. FlipRadar must not auto-bid or place orders.
2. This PRD does not define payment, checkout, listing creation, or seller tooling.
3. This PRD does not require a backend contract change for the first UI iteration.
4. This PRD does not require replacing the existing scan transport flow.
5. This PRD does not require user accounts or cloud sync.

## 5. Target Users

### 5.1 Primary User

A livestream auction buyer who watches Whatnot or similar streams and wants quick decision support before bidding.

### 5.2 Secondary User

A reseller who wants to validate expected resale value, maximum bid, net profit, and confidence before purchasing inventory.

### 5.3 Internal User

A developer or tester validating scan behavior, fixture-mode results, progressive scan states, and degraded error paths.

## 6. User Journey

### 6.1 First Use

1. User opens a livestream auction page.
2. FlipRadar injects a compact floating panel.
3. Panel appears in the bottom-right corner by default.
4. User sees a clear title, status, optional bid input, and scan action.
5. User can drag the panel if it covers video, chat, price, or bid controls.

### 6.2 Manual Scan Flow

1. User enters an optional contemplated bid.
2. User clicks Scan.
3. Panel status changes to scanning.
4. FlipRadar captures the active livestream frame.
5. Extension sends the frame to the service worker or local Agent.
6. Panel shows progressive feedback if progressive scanning is available.
7. Final result appears as a readable decision-support dashboard.
8. User reviews product candidate, confidence, sold price range, active listing proxy, profit, and suggested max bid.

### 6.3 Minimized Flow

1. User clicks the minimize control.
2. Panel collapses to a compact pill/card.
3. User continues watching the auction without the panel blocking content.
4. User clicks expand when they need to scan again or review results.

### 6.4 Drag Flow

1. User presses the panel header.
2. User drags the panel to another location.
3. Panel follows pointer movement.
4. Panel remains clamped inside the viewport.
5. User releases pointer; panel remains in place.

## 7. UX Principles

1. Auction-safe: never hide or obscure critical auction controls unnecessarily.
2. Fast interpretation: show the most important decision metrics first.
3. Calm confidence: use visual hierarchy and risk indicators instead of overwhelming text.
4. Trustworthy: clearly label sold evidence, active listing proxies, degraded results, and confidence levels.
5. Non-invasive: panel should be easy to move, minimize, and ignore.
6. Resilient: degraded or unavailable evidence must still produce understandable output.

## 8. Information Architecture

### 8.1 Default Expanded Panel

The expanded panel should contain:

1. Header
   - FlipRadar brand
   - Connection/status indicator
   - Minimize button
   - Drag handle region
2. Input Card
   - Optional contemplated bid input
   - Scan button
3. Status Row
   - Ready, scanning, accepted, recognized, completed, degraded, failed
4. Result Dashboard
   - Recognition section
   - Decision summary
   - Sold listings section
   - Active listings section
   - Assumptions and provenance
   - Safety disclaimer

### 8.2 Minimized Panel

The minimized panel should contain:

1. FlipRadar icon
2. Product/status text or short status label
3. Expand button

### 8.3 Future Rich Dashboard Layout

The target long-term dashboard should evolve away from raw `<pre>` output into structured cards:

1. Product identity card
2. Confidence meter
3. Sold median card
4. Suggested max bid card
5. Expected profit card
6. ROI or margin indicator
7. Evidence cards
8. Risk/warning cards

## 9. Functional Requirements

### FR-1: Floating Panel Mount

The extension must inject one FlipRadar panel into the top-level page only.

Acceptance Criteria:

- Panel is not injected into iframes.
- Panel is not duplicated if already present.
- Panel is mounted into a Shadow DOM host.
- E2E mode may keep Shadow DOM open for tests.

### FR-2: Draggable Panel

The user must be able to drag the panel by its header.

Acceptance Criteria:

- Drag starts on pointer down within the header drag region.
- Drag does not start when clicking buttons or inputs.
- Panel follows pointer movement.
- Panel is clamped within the viewport with a small margin.
- Panel keeps its dropped position until page refresh.
- Pointer capture is released on pointer up or pointer cancel.

### FR-3: Minimize and Expand

The user must be able to collapse and expand the panel.

Acceptance Criteria:

- Minimize button toggles collapsed state.
- Collapsed panel hides the content area.
- Collapsed panel keeps brand/status visible.
- Button text/icon changes between minimize and expand states.
- `aria-expanded` accurately reflects expanded/collapsed state.

### FR-4: Manual Scan

The Scan button must preserve existing manual scan behavior.

Acceptance Criteria:

- User click must remain trusted.
- Optional contemplated bid is validated before scan transport.
- Scan button is disabled while a current scan is active.
- Active video frame capture behavior remains unchanged.
- Existing synchronous and progressive transports remain supported.

### FR-5: Progressive Status Updates

When progressive scan transport is available, the panel must surface intermediate states.

Acceptance Criteria:

- Accepted state is displayed after async scan acceptance.
- Progress state is updated as scan snapshots arrive.
- Stale progress snapshots are ignored through request generation checks.
- Terminal state displays final result.

### FR-6: Error Handling

The panel must clearly display scan failures.

Acceptance Criteria:

- Status changes to failed.
- Error message is shown in the result area.
- Button is re-enabled after failure.
- E2E state is updated to failed when E2E mode is active.

### FR-7: Result Presentation

The first implementation may continue to use formatted text output, but visual hierarchy must be improved. A future implementation should replace raw text with structured cards.

Acceptance Criteria for Current Iteration:

- Result area is visually separated from input and status.
- Text wraps and scrolls safely.
- Empty result area is hidden.
- Result typography is readable at small sizes.

Acceptance Criteria for Future Card Iteration:

- Recognition, sold listings, active listings, and assumptions render as separate cards.
- Key values such as max bid, profit, median, and confidence are visually emphasized.
- Warnings are visually distinct from normal information.

### FR-8: Responsive Behavior

The panel must work on narrow screens.

Acceptance Criteria:

- Panel width never exceeds viewport minus safe margins.
- On small screens, input and scan button stack vertically.
- Scan button becomes full width on small screens.
- Result area has bounded height and scrolls internally.

### FR-9: Accessibility

The panel must be usable with assistive technologies and keyboard navigation.

Acceptance Criteria:

- Panel has an accessible label.
- Status area uses `aria-live="polite"`.
- Result area uses `aria-live="polite"`.
- Minimize button has a descriptive `aria-label`.
- Minimize button exposes `aria-expanded`.
- Inputs are associated with labels and helper text.
- Controls have visible focus states.
- Reduced-motion preference is respected.

### FR-10: Visual Design Quality

The panel should feel like a premium, modern SaaS overlay.

Acceptance Criteria:

- Uses a dark glassmorphism surface suitable for video overlays.
- Uses clear visual hierarchy across title, status, input, action, and result.
- Uses subtle gradients and shadows without reducing readability.
- Uses consistent spacing, border radius, and type scale.
- Status states are color-coded without relying on color alone.

## 10. UI Specification

### 10.1 Expanded Panel Anatomy

```text
┌──────────────────────────────────────┐
│ ⚡ FlipRadar                 [ – ]    │
│    Live pricing radar                │
├──────────────────────────────────────┤
│ Contemplated bid                     │
│ Optional USD amount                  │
│ [ 0.00                         ] Scan│
│                                      │
│ ● Manual scan ready                  │
│                                      │
│ Result output / cards                │
└──────────────────────────────────────┘
```

### 10.2 Minimized Panel Anatomy

```text
┌──────────────────────────────┐
│ ⚡ FlipRadar            [ + ] │
└──────────────────────────────┘
```

### 10.3 Future Card-Based Dashboard Anatomy

```text
┌──────────────────────────────────────┐
│ ⚡ FlipRadar              Connected   │
├──────────────────────────────────────┤
│ Product Candidate                    │
│ Hot Wheels RLC Skyline               │
│ Confidence  ████████████ 96%         │
├──────────────────────────────────────┤
│ Sold Median      Suggested Max Bid   │
│ $68.50           $38.10              │
├──────────────────────────────────────┤
│ Expected Profit   ROI                │
│ +$18.70           49%                │
├──────────────────────────────────────┤
│ Recent Evidence                       │
│ ✓ $69  ✓ $72  ✓ $66                  │
└──────────────────────────────────────┘
```

## 11. Visual Design Tokens

### 11.1 Color Direction

- Background: near-black slate with transparency.
- Accent: orange gradient for primary action.
- Success: green status indicator.
- Warning: amber/orange risk state.
- Error: rose/red status indicator.
- Text: high-contrast white/slate.
- Muted text: cool gray-blue.

### 11.2 Typography

- System UI or Inter-like stack.
- Header: bold, compact, high contrast.
- Metadata: uppercase or compact small text.
- Result: monospace for first iteration; structured UI typography for future card version.

### 11.3 Motion

- Hover lift on buttons.
- Subtle pulse for scanning state.
- No required animation for core usability.
- Respect `prefers-reduced-motion`.

## 12. Technical Requirements

### TR-1: Framework and Architecture

The current extension is TypeScript with Vite. The UI is mounted from `apps/extension/src/main.ts` through `mountManualScanUi()` and called by the content script.

Requirements:

- Avoid adding unnecessary dependencies for the first iteration.
- Keep Shadow DOM encapsulation.
- Keep current transport types and scan functions unchanged.
- Prefer reusable helpers for panel positioning and clamping.

### TR-2: DOM Structure

The panel should use semantic elements where practical:

- `section` for the panel.
- `header` for drag handle/title/actions.
- `button` for scan and minimize actions.
- `label` and `input` for bid entry.
- `p` for status.
- Current iteration may use `pre` for formatted result output.

### TR-3: Drag Implementation

Use pointer events instead of mouse-only events.

Required events:

- `pointerdown`
- `pointermove`
- `pointerup`
- `pointercancel`

Required helpers:

- `clamp(value, min, max)`
- `applyPanelPosition(panel, x, y)`

### TR-4: State Management

Minimum local UI state:

- `isMinimized`
- `isDragging`
- `dragOffsetX`
- `dragOffsetY`
- current request generation through existing `LatestRequestGate`

Future optional state:

- persisted panel position
- last panel mode: expanded or minimized
- dock preference: left, right, free-floating

### TR-5: Testing Considerations

Existing tests validate scan formatting, transport behavior, polling, and service worker behavior. New tests should be added for UI behavior when test environment support is sufficient.

Recommended test cases:

1. Mounts only one panel.
2. Minimize button toggles panel class and `aria-expanded`.
3. Dragging applies `left/top` and clears `right/bottom`.
4. Dragging does not start from buttons or inputs.
5. Scan status changes to busy, ready, degraded, or error.
6. Empty result area remains hidden.

## 13. Data and Backend Requirements

No backend contract change is required for the current floating dashboard implementation.

Current UI can consume existing `ScanResult`, `ScanAccepted`, and `ScanProgressResult` contracts.

Future card dashboard may benefit from derived UI view models:

```ts
interface DecisionViewModel {
  productName: string;
  confidence: number;
  soldRange?: string;
  soldMedian?: string;
  suggestedMaxBid?: string;
  estimatedNetProfit?: string;
  evidenceKind: "sold_transaction" | "active_listing_proxy" | "unavailable";
  warnings: string[];
  provenance: string;
}
```

## 14. Success Metrics

### Product Metrics

1. Time from scan completion to user understanding recommended max bid.
2. Percentage of scans where user expands result after minimizing.
3. Frequency of panel drag interactions.
4. Frequency of repeated scans per session.
5. Reduction in user complaints about panel blocking video or auction controls.

### Quality Metrics

1. No regression in existing scan tests.
2. No duplicate panel injection.
3. No viewport overflow on common screen sizes.
4. No accessibility violations for core controls.
5. No degraded performance in livestream page interaction.

## 15. Release Plan

### Phase 1: Floating Panel Foundation

Scope:

- Modern floating panel visual redesign.
- Draggable header.
- Minimize/expand state.
- Responsive layout.
- A11y labels and live regions.
- Preserve current result formatting.

Status:

- Implemented in `apps/extension/src/main.ts`.

### Phase 2: Structured Result Cards

Scope:

- Replace raw `<pre>` result rendering with semantic cards.
- Create scan result view model helpers.
- Add confidence meter, max bid card, profit card, evidence cards, and warning cards.
- Add loading skeleton states for progressive scan.

### Phase 3: Persistence and Docking

Scope:

- Persist panel position.
- Persist minimized/expanded state.
- Add dock-left, dock-right, and free-floating options.
- Add reset-position affordance.

### Phase 4: Advanced Auction Dashboard

Scope:

- Product thumbnail if available.
- Price distribution visualization.
- Evidence source badges.
- ROI and risk score visualizations.
- Keyboard shortcuts for scan/minimize.

## 16. Risks and Mitigations

### Risk 1: Panel blocks auction controls

Mitigation:

- Draggable panel.
- Minimized state.
- Future docking and persistence.

### Risk 2: Drag behavior conflicts with page interactions

Mitigation:

- Drag only from header.
- Ignore pointer starts from buttons and inputs.
- Use pointer capture only during drag.

### Risk 3: Shadow DOM styles are hard to test

Mitigation:

- Keep E2E mode open Shadow DOM.
- Use stable class names and ARIA attributes.

### Risk 4: Dense scan output remains hard to understand

Mitigation:

- Phase 1 improves visual container.
- Phase 2 replaces raw text with structured cards.

### Risk 5: Small screens have limited space

Mitigation:

- Responsive panel width.
- Stacked form layout.
- Internal result scrolling.
- Minimized state.

## 17. Open Questions

1. Should panel position persist per domain, per tab, or globally?
2. Should minimized state persist across reloads?
3. Should there be a keyboard shortcut for Scan?
4. Should FlipRadar provide a reset-position command if users lose the panel?
5. Should the future dashboard use custom DOM only or migrate to a component framework?
6. Should result cards be built directly from `ScanResult` or through a dedicated view model layer?
7. Should active listing proxy results be visually separated more strongly from sold transaction evidence?

## 18. Definition of Done

The floating dashboard is considered complete for Phase 1 when:

1. The panel mounts once on top-level pages.
2. The panel is visually redesigned as a polished floating dashboard.
3. The user can drag the panel by its header.
4. The panel cannot be dragged outside the viewport.
5. The user can minimize and expand the panel.
6. Existing manual scan and progressive scan behavior still works.
7. Scan, progress, completion, degradation, and failure states are visible.
8. Controls have accessible labels and live status updates.
9. The panel works on narrow screens.
10. Existing build/typecheck/test flows remain compatible.

## 19. Appendix: Current Implementation Notes

Current implementation lives primarily in:

- `apps/extension/src/content.ts`
- `apps/extension/src/main.ts`

The content script calls `mountManualScanUi(document, sendFrameToServiceWorker, { asyncTransport, progressTransport })`.

The previous UI was a fixed bottom-right panel with inline CSS and raw text output. Phase 1 updates this into a modern floating dashboard while preserving the scan pipeline.