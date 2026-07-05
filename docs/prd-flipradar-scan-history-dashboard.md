# FlipRadar Scan / History Dashboard PRD

## 1. 文件目的

本 PRD 定義 FlipRadar Browser Extension 的新一代前端介面需求。目標是將目前以純文字 `<pre>` 顯示的 scan 結果，升級為更接近專業 SaaS / auction assistant 的視覺化 Dashboard。

本版本採用推薦方案：不使用左側 Sidebar，也暫不加入 Settings。介面只保留兩個核心頁面：

1. **Scan**：即時掃描與當前商品決策面板。
2. **History**：歷史掃描紀錄與回看結果。

此 PRD 聚焦於「介面效果」與「產品資訊架構」，讓工程實作時能清楚知道每個區塊應呈現什麼內容、狀態如何變化、視覺層級如何安排，以及如何從目前文字資料轉換成可讀性更高的 UI。

---

## 2. 背景與問題

目前 FlipRadar 的結果顯示方式大致如下：

```text
Status: complete (live / live recognition)
Recognition
Status: candidate available
Candidates:
1. 2021 Kyle Busch #18 M&M's Messages "Awesome" NASCAR 1/24 Diecast (30%)
2. 1:64 Action Kyle Busch #18 M&M's Messages-Competitive | eBay (10%)
3. HOT WHEELS Treasure Hunt '10 1969 FORD MUSTANG 1:64 Diecast #12 Of 12 (2009) (10%)
Warnings:
- Product identity confidence is below 60%...
Sold Listings
Status: unavailable
...
Active Listings
Status: available
Asking range: $39.95 – $249.99
Conservative asking proxy: $224.95 (5 listings)
Approximate max bid: $96.92
Confidence: 41%
...
```

這種顯示方式雖然資訊完整，但對直播競標場景並不友善，主要問題包括：

1. **資訊密度過高**：使用者需要在短時間內判斷是否要出價，純文字不利於快速理解。
2. **重點不突出**：Max Bid、Active Listing Range、Confidence 等最重要資訊沒有視覺優先級。
3. **低信心風險不夠醒目**：confidence below 60% 的警告目前只是文字，容易被忽略。
4. **Sold / Active Listing 不易比較**：使用者需要知道 sold listing 是否可用，以及 active listing 是否只能作為 proxy。
5. **產品辨識結果不夠直覺**：最高 confidence 的候選商品應該成為 Hero Card，而不是藏在 Candidates 文字列表中。

---

## 3. 產品目標

### 3.1 核心目標

1. 將 scan 結果從純文字轉換成可快速判讀的 Dashboard。
2. 最高 confidence 的候選商品應顯示在最上方，成為產品 Hero 區塊。
3. 清楚顯示該商品的名稱與 confidence percentage。
4. 在 Hero 下方使用兩個主要卡片欄位呈現：
   - Max Sold Listing
   - Active Listings
5. 兩個價格卡片中的價格數字必須比其他文字更大、更醒目。
6. 最下方保留 sold listing 與 active listing 的詳細文字資料，但以更有結構的方式呈現。
7. 不加入 Settings，避免功能過多導致介面分散。
8. 保留 History 作為第二頁，方便直播中回看過去 scan 結果。

### 3.2 使用情境目標

使用者在直播競標時，應能在 **2 秒內** 看懂：

1. 系統辨識出的商品是什麼。
2. 辨識信心是否可靠。
3. Sold listing 是否可用。
4. Active listing 價格範圍是多少。
5. Approximate max bid 是多少。
6. 目前結果是否只是 active listing proxy，而不是 sold market value。

---

## 4. 非目標

本版本不包含以下內容：

1. Settings 頁面。
2. 自動出價。
3. 自動下單。
4. 帳號系統。
5. 雲端同步。
6. 付款、checkout、inventory 管理。
7. Seller mode。
8. 複雜圖表，例如完整價格走勢圖或統計分布圖。
9. 更改後端 scan contract。

---

## 5. 目標使用者

### 5.1 直播競標買家

正在觀看 Whatnot 或類似直播拍賣平台，想快速知道某個商品是否值得出價。

### 5.2 Reseller / Flipper

希望透過 active / sold listing 資料估算轉售價格、保守 max bid 與風險。

### 5.3 測試人員 / 開發者

需要確認 recognition、sold listing、active listing、warnings、degraded state 等資料是否正確呈現。

---

## 6. 推薦資訊架構

本版本不使用 Sidebar，改用頂部 Segmented Tabs。

```text
┌──────────────────────────────────────┐
│ ⚡ FlipRadar              [ – ]       │
│                                      │
│        [ Scan ] [ History ]          │
├──────────────────────────────────────┤
│                                      │
│              Current Page            │
│                                      │
└──────────────────────────────────────┘
```

### 6.1 Tabs

| Tab | 用途 | 預設狀態 |
| --- | --- | --- |
| Scan | 即時掃描、商品辨識、價格決策 | Default active |
| History | 最近 scan 紀錄與回看 | Inactive |

### 6.2 移除 Settings 的原因

目前 FlipRadar 的核心使用者路程非常明確：

1. 看直播。
2. 掃描商品。
3. 判斷是否出價。
4. 回看剛剛掃過的商品。

Settings 在此階段不是高頻功能，若放入主導航會稀釋核心操作。因此本版本不提供 Settings 頁面。未來如需設定，可使用更低優先級入口，例如 header overflow menu 或 extension popup，而不是佔用主要 Dashboard 空間。

---

## 7. Scan 頁面總覽

Scan 頁面是主要頁面，包含以下區塊：

1. Header / Brand / Window Controls
2. Segmented Tabs
3. Scan Control Bar
4. Product Hero Card
5. Pricing Summary Cards
   - Max Sold Listing
   - Active Listings
6. Detail Sections
   - Sold Listings Details
   - Active Listings Details
   - Warnings / Provenance / Assumptions
7. Bottom Status Bar

---

## 8. Scan 頁面 Wireframe

```text
┌────────────────────────────────────────────────────┐
│ ⚡ FlipRadar                              [ – ] [×] │
│                                                    │
│              [ Scan ] [ History ]                 │
├────────────────────────────────────────────────────┤
│ Search / optional bid input        [ Capture ]     │
├────────────────────────────────────────────────────┤
│                                                    │
│ ┌────────────────────────────────────────────────┐ │
│ │ Product Hero                                  │ │
│ │ ┌──────────────┐  Top Match                   │ │
│ │ │ Product Img  │  2021 Kyle Busch #18 ...     │ │
│ │ │ or Snapshot  │  Candidate #1                │ │
│ │ └──────────────┘                              │ │
│ │                                  Confidence   │ │
│ │                                      30%       │ │
│ │                              Low Confidence   │ │
│ └────────────────────────────────────────────────┘ │
│                                                    │
│ ┌──────────────────────┐ ┌──────────────────────┐ │
│ │ Max Sold Listing     │ │ Active Listings      │ │
│ │ Unavailable          │ │ Available · 5 items  │ │
│ │                      │ │                      │ │
│ │ N/A                  │ │ $39.95 – $249.99     │ │
│ │ Sold unavailable     │ │ Approx. Max Bid      │ │
│ │                      │ │ $96.92               │ │
│ └──────────────────────┘ └──────────────────────┘ │
│                                                    │
│ ┌────────────────────────────────────────────────┐ │
│ │ Sold Listing Details | Active Listing Details  │ │
│ │ - Status: unavailable                          │ │
│ │ - Reason: sold evidence was not available      │ │
│ │                                                │ │
│ │ - Asking range: $39.95 – $249.99               │ │
│ │ - Conservative proxy: $224.95                  │ │
│ │ - Confidence: 41%                              │ │
│ └────────────────────────────────────────────────┘ │
│                                                    │
│ Status: complete · Live recognition · Candidate    │
└────────────────────────────────────────────────────┘
```

---

## 9. Scan 頁面詳細需求

## 9.1 Header

### 內容

1. FlipRadar logo / icon。
2. Product name or app title。
3. Minimize button。
4. Optional close button，若目前 extension 不支援關閉，可不做。

### 視覺效果

- 深色 glassmorphism 背景。
- 微弱紫色 glow。
- Header 高度不宜過大，避免佔據直播畫面。
- Header 可作為拖曳區域。

### 驗收標準

- Header 點擊拖曳可移動整個面板。
- 點擊 minimize 不會觸發拖曳。
- Header 在小尺寸面板下仍可顯示品牌與控制按鈕。

---

## 9.2 Segmented Tabs

### 內容

1. Scan
2. History

### 行為

- 預設顯示 Scan。
- 點擊 History 切換到歷史掃描列表。
- 點擊 Scan 回到目前 scan 結果。
- 不包含 Settings。

### 視覺效果

- 使用 pill-shaped segmented control。
- Active tab 使用紫色 / 藍紫 gradient。
- Inactive tab 使用透明深色背景與 muted text。
- Tabs 應位於 Header 下方或 Header 內次層位置。

### 驗收標準

- Active tab 明顯可辨識。
- Keyboard focus 可見。
- 使用 `aria-selected` 或等效語意標記。

---

## 9.3 Scan Control Bar

### 內容

1. Optional bid input 或 search-like input。
2. Capture / Scan button。
3. Optional Live toggle，若目前無 live toggle 實際功能則不顯示。

### 建議文案

- Input placeholder: `Contemplated bid...`
- Button text: `Capture`
- Loading state: `Scanning...`

### 行為

- User 可輸入 optional contemplated bid。
- Capture button 觸發目前 manual scan pipeline。
- Scan 過程中 button disabled。
- Scan 完成後 button 恢復。

### 視覺效果

- Button 應為主行動色，使用紫色 gradient。
- Input 應與整體 dark panel 融合。
- Button 整體比 input 更突出。

### 驗收標準

- optional bid validation 沿用既有邏輯。
- scanning 時 button disabled 且有 loading visual state。
- failed 時顯示 error status。

---

## 9.4 Product Hero Card

Product Hero Card 是 Scan 頁面最上方的主要資訊區塊。

### 內容

從 candidates 中選擇 confidence 最高的候選商品，顯示：

1. Product image / captured frame thumbnail / fallback placeholder。
2. Product name。
3. Candidate rank，例如 `Candidate #1`。
4. Confidence percentage。
5. Confidence label。
6. Recognition mode，例如 `Live recognition`，可放在底部 status bar 或 Hero metadata。

### 依照目前資料的例子

```text
Product Name:
2021 Kyle Busch #18 M&M's Messages "Awesome" NASCAR 1/24 Diecast

Confidence:
30%

Label:
Low Confidence
```

### Confidence Label 規則

| Confidence | Label | Visual State |
| --- | --- | --- |
| 80% - 100% | High Confidence | Green / success |
| 60% - 79% | Medium Confidence | Blue or amber |
| 0% - 59% | Low Confidence | Amber / warning |

### 視覺效果

- Product Hero 應是頁面中第一個大型卡片。
- 商品圖片位於左側，商品名稱位於中間，confidence 位於右側。
- Confidence 可以用 circular progress、large percentage text，或兩者並用。
- Low confidence 時，應顯示 warning badge，不能只用小字。
- 商品名稱最多顯示 2-3 行，超出使用 ellipsis 或可展開 tooltip。

### 驗收標準

- 最高 confidence candidate 一定顯示在最上方。
- Confidence percentage 必須清楚可見。
- Confidence 低於 60% 時，Hero Card 顯示 Low Confidence warning。
- 若沒有候選商品，Hero 顯示 empty state：`No confident product match`。

---

## 9.5 Pricing Summary Cards

Hero 下方固定顯示兩個並排卡片：

1. Max Sold Listing
2. Active Listings

在較窄畫面時改為上下堆疊。

---

### 9.5.1 Max Sold Listing Card

### 用途

顯示 sold transaction evidence 的最高價或可用 sold listing 摘要。

### 當 Sold Listing 可用時

顯示：

1. Title: `Max Sold Listing`
2. Status badge: `Available`
3. Main price: sold range upper 或 max sold listing price。
4. Sold range。
5. Sold median。
6. Estimated net profit。
7. Final max bid。
8. Confidence。

### 當 Sold Listing 不可用時

依照目前資料顯示：

```text
Max Sold Listing
Unavailable
N/A
Sold range: unavailable
Reason: sold transaction evidence was not available.
```

### 視覺效果

- 若 unavailable，卡片仍保留，但主數字顯示 `N/A`。
- `Unavailable` badge 使用 red / muted danger style。
- Reason 放在卡片內較小區塊，避免使用者誤以為資料遺漏。
- 不可用時不要使用鮮明綠色，避免造成 positive signal。

### 驗收標準

- Sold listing unavailable 時，不顯示假價格。
- Sold listing unavailable 時，主數字為 `N/A` 或 `Unavailable`。
- Reason 必須可見。
- 若未來有 sold transaction，主價格必須比其他文字大至少 1.8 倍。

---

### 9.5.2 Active Listings Card

### 用途

顯示 active listing asking price proxy。當 sold listing 不足時，這張卡片通常是主要決策資訊。

### 根據目前資料顯示

```text
Active Listings
Available · 5 listings
$39.95 – $249.99
Asking range
Approx. Max Bid
$96.92
Conservative asking proxy: $224.95
Confidence: 41%
```

### 必要欄位

1. Title: `Active Listings`
2. Status badge: `Available` / `Unavailable`
3. Listing count，例如 `5 listings`
4. Main price: asking range，例如 `$39.95 – $249.99`
5. Approximate max bid，例如 `$96.92`
6. Conservative asking proxy，例如 `$224.95`
7. Confidence，例如 `41%`
8. Warning：`Asking prices are not sold market value.`

### 價格視覺層級

Active Listing Card 中的以下數字必須高度可見：

1. Asking range：最大字級。
2. Approximate max bid：第二大字級。
3. Conservative asking proxy：第三層級。
4. Confidence：搭配 badge 或 meter。

### 視覺效果

- Available 狀態可使用 blue / green accent。
- Price range 使用大字體與高亮文字。
- Approx. Max Bid 可使用藍色或紫色高亮。
- Warning 區塊使用 amber icon 與深色 warning container。

### 驗收標準

- `$39.95 – $249.99` 必須是 Active Listings Card 中最醒目的文字。
- `$96.92` 必須明確標示為 Approx. Max Bid。
- Active listing proxy warning 必須顯示在卡片或 detail 區塊中。
- Listing count 若可取得，必須顯示。

---

## 9.6 Details 區塊

最下方顯示 sold listing 與 active listing 的其他資料。

### 內容結構

Details 區塊分為三個部分：

1. Sold Listings Details
2. Active Listings Details
3. Risk / Provenance / Assumptions

可以採用雙欄 + 右側補充欄，或在窄版中改為單欄。

### 9.6.1 Sold Listings Details

根據目前資料顯示：

```text
Sold Listings Details
- Status: unavailable
- Reason: sold transaction evidence was not available.
- Sold range: unavailable
- Estimated net profit: unavailable
- Final max bid: unavailable
```

### 9.6.2 Active Listings Details

根據目前資料顯示：

```text
Active Listings Details
- Status: available
- Asking range: $39.95 – $249.99
- Conservative asking proxy: $224.95
- Approximate max bid: $96.92
- Confidence: 41%
- Policy: active-asking-proxy-v1
```

### 9.6.3 Risk / Provenance / Assumptions

根據目前資料顯示：

```text
Warnings
- Product identity confidence is below 60%; pricing was still retrieved, but valuation is high-risk and should be manually verified.
- Sold listings were unavailable or insufficient; this estimate uses active listing asking prices only and is not sold market value.

Assumptions
- Seller fee: 0.15
- Outbound shipping: $6.00
- Inbound shipping: $6.00
- Purchase tax: 0.08
- Target profit: max($10.00, 0.20 × price center)
- Identity threshold: 0.75

Evidence provenance
Active listing proxy evidence (seller asking prices; not sold history)
```

### 視覺效果

- Details 不應搶走 Hero 與 Pricing Cards 的注意力。
- 使用小字、列表、divider、muted text。
- Warnings 使用 amber / red badge。
- Provenance 使用 informational badge。
- Assumptions 可收合，預設可顯示簡短摘要。

### 驗收標準

- 所有目前純文字中的資訊都能在 Details 中找到。
- Warning 不可被隱藏到使用者完全看不到。
- Assumptions 若收合，必須有清楚入口。
- Details 區塊應可 scroll，不應撐爆整個 panel。

---

## 9.7 Bottom Status Bar

### 內容

顯示 scan 狀態與安全聲明。

根據目前資料：

```text
Status: complete
Live recognition
Candidate available
Decision support only. Never auto-bids or places orders.
```

### 視覺效果

- 位於 panel 最底部。
- 使用低高度 sticky footer 或普通 footer。
- 狀態點使用 green / amber / red。
- 安全聲明使用 muted text。

### 驗收標準

- complete 狀態清楚顯示。
- degraded / failed 狀態使用不同 visual state。
- `Never auto-bids or places orders` 必須保留。

---

## 10. History 頁面需求

History 是第二頁，用於回看最近 scan 結果。

## 10.1 History 頁面目的

直播中商品流動很快，使用者可能需要回看剛剛掃過的商品，而不需要重新 scan。

## 10.2 History Layout

```text
┌──────────────────────────────────────┐
│              [ Scan ] [ History ]    │
├──────────────────────────────────────┤
│ Recent Scans                         │
│                                      │
│ ┌──────────────────────────────────┐ │
│ │ 10:31 PM                         │ │
│ │ 2021 Kyle Busch #18 ...          │ │
│ │ Confidence 30% · Active proxy    │ │
│ │ Max bid $96.92                   │ │
│ └──────────────────────────────────┘ │
│                                      │
│ ┌──────────────────────────────────┐ │
│ │ 10:26 PM                         │ │
│ │ Another product                  │ │
│ │ Confidence 82% · Sold available  │ │
│ │ Max bid $42.10                   │ │
│ └──────────────────────────────────┘ │
└──────────────────────────────────────┘
```

## 10.3 History Item Content

每筆 history item 顯示：

1. Scan time。
2. Product name。
3. Confidence。
4. Evidence type：Sold / Active proxy / Unavailable。
5. Suggested max bid。
6. Status：complete / degraded / failed。
7. Thumbnail if available。

## 10.4 History Interaction

1. 點擊 history item 後，切回 Scan tab 並顯示該次結果。
2. Current scan result 不應被刪除，除非 user 開始新的 scan。
3. History 預設保留最近 10 或 20 筆。
4. 若尚無紀錄，顯示 empty state。

## 10.5 History Empty State

```text
No scans yet
Capture a livestream frame to start building your scan history.
```

## 10.6 History 驗收標準

- Scan 完成後會新增一筆 history item。
- History item 點擊後可回看結果。
- History item 的 confidence 與 max bid 不得與原結果不一致。
- Failed scan 可選擇是否記錄；若記錄，必須明確標示 failed。

---

## 11. 主要資料轉換需求

目前 scan 結果是文字，但 UI 應基於資料物件生成，而不是解析文字。

建議建立 ViewModel：

```ts
interface ScanDashboardViewModel {
  status: "complete" | "degraded" | "failed" | "pending";
  executionMode: "live" | "fixture";
  recognitionMode: string;
  topCandidate?: CandidateViewModel;
  candidates: CandidateViewModel[];
  sold: SoldListingSummaryViewModel;
  active: ActiveListingSummaryViewModel;
  warnings: string[];
  assumptions?: AssumptionsViewModel;
  provenance: string;
  disclaimer: string;
}

interface CandidateViewModel {
  rank: number;
  name: string;
  confidence: number;
  confidenceLabel: "High Confidence" | "Medium Confidence" | "Low Confidence";
  thumbnailUrl?: string;
}

interface SoldListingSummaryViewModel {
  status: "available" | "unavailable";
  mainPriceLabel: string;
  rangeLabel?: string;
  medianLabel?: string;
  estimatedNetProfitLabel?: string;
  finalMaxBidLabel?: string;
  reason?: string;
}

interface ActiveListingSummaryViewModel {
  status: "available" | "unavailable";
  listingCount?: number;
  askingRangeLabel?: string;
  conservativeProxyLabel?: string;
  approximateMaxBidLabel?: string;
  confidence?: number;
  warning?: string;
  policy?: string;
}
```

### 11.1 由目前資料產生的 ViewModel 範例

```ts
const example: ScanDashboardViewModel = {
  status: "complete",
  executionMode: "live",
  recognitionMode: "live",
  topCandidate: {
    rank: 1,
    name: "2021 Kyle Busch #18 M&M's Messages \"Awesome\" NASCAR 1/24 Diecast",
    confidence: 0.3,
    confidenceLabel: "Low Confidence",
  },
  candidates: [
    {
      rank: 1,
      name: "2021 Kyle Busch #18 M&M's Messages \"Awesome\" NASCAR 1/24 Diecast",
      confidence: 0.3,
      confidenceLabel: "Low Confidence",
    },
    {
      rank: 2,
      name: "1:64 Action Kyle Busch #18 M&M's Messages-Competitive | eBay",
      confidence: 0.1,
      confidenceLabel: "Low Confidence",
    },
  ],
  sold: {
    status: "unavailable",
    mainPriceLabel: "N/A",
    rangeLabel: "Sold range: unavailable",
    estimatedNetProfitLabel: "Estimated net profit: unavailable",
    finalMaxBidLabel: "Final max bid: unavailable",
    reason: "Sold transaction evidence was not available.",
  },
  active: {
    status: "available",
    listingCount: 5,
    askingRangeLabel: "$39.95 – $249.99",
    conservativeProxyLabel: "$224.95",
    approximateMaxBidLabel: "$96.92",
    confidence: 0.41,
    warning: "Active listings are seller asking prices, not sold market value.",
    policy: "active-asking-proxy-v1",
  },
  warnings: [
    "Product identity confidence is below 60%; pricing was still retrieved, but valuation is high-risk and should be manually verified.",
    "Sold listings were unavailable or insufficient; this estimate uses active listing asking prices only and is not sold market value.",
  ],
  provenance: "Active listing proxy evidence (seller asking prices; not sold history)",
  disclaimer: "Decision support only. Never auto-bids or places orders.",
};
```

---

## 12. 視覺設計規格

## 12.1 整體風格

介面風格參考：

- Dark glassmorphism
- Purple / blue neon accent
- Soft card borders
- High contrast price numbers
- Compact but readable dashboard
- Similar to premium trading / collectible scanner tools

## 12.2 色彩

| Token | 用途 | 建議 |
| --- | --- | --- |
| Background | Panel 背景 | Navy / near-black |
| Surface | Card 背景 | rgba dark slate |
| Accent Primary | Capture button / active tab | Purple gradient |
| Accent Blue | Active listing card | Blue |
| Success | Available / complete | Green |
| Warning | Low confidence / proxy warning | Amber |
| Danger | Unavailable / failed | Red / Rose |
| Text Primary | 商品名與價格 | White |
| Text Secondary | metadata | Slate / lavender gray |

## 12.3 Typography

價格數字需要明顯大於其他內容：

| Element | Relative Size |
| --- | --- |
| Active asking range | Largest |
| Sold max price / N/A | Largest or equivalent |
| Approx. Max Bid | Large |
| Product name | Medium-large |
| Section title | Medium |
| Details text | Small |
| Metadata | Extra small |

## 12.4 卡片樣式

所有卡片應有：

1. Rounded corners。
2. Subtle border。
3. Transparent dark fill。
4. Shadow 或 glow。
5. Clear internal spacing。

重要卡片可使用 accent border：

- Hero Card: purple border。
- Sold Card: green if available, red/muted if unavailable。
- Active Card: blue / purple border。

## 12.5 狀態 Badge

### Available

```text
Available
```

- Green text。
- Green translucent background。

### Unavailable

```text
Unavailable
```

- Rose/red text。
- Red translucent background。

### Low Confidence

```text
Low Confidence
```

- Amber text。
- Amber translucent background。
- 必須出現在 Hero Card 或附近。

### Active Proxy

```text
Active listing proxy
```

- Blue or amber informational badge。
- 必須避免讓使用者誤解為 sold market value。

---

## 13. 互動狀態

## 13.1 Ready

- Capture button enabled。
- Status bar 顯示 `Ready`。
- 沒有結果時顯示 empty dashboard 或引導文字。

## 13.2 Scanning

- Capture button disabled。
- Button text: `Scanning...`。
- Hero Card 顯示 loading skeleton。
- Pricing cards 顯示 pending skeleton。
- Status bar 顯示 `Scanning livestream frame...`。

## 13.3 Complete

- Status bar 顯示 `Status: complete`。
- Product Hero 顯示 top candidate。
- Pricing cards 顯示 sold / active 資料。
- Details 顯示完整資料。

## 13.4 Degraded

- Status bar 顯示 `Status: degraded`。
- Hero 仍顯示候選商品，如果有。
- 缺失資料的卡片顯示 unavailable state。
- Warning 區塊更醒目。

## 13.5 Failed

- Hero 顯示 error empty state。
- Pricing cards 可隱藏或顯示 unavailable。
- Details 顯示 error message。
- Capture button 恢復可點擊。

---

## 14. RWD 規格

## 14.1 Desktop / Wide Floating Panel

- Hero Card：圖片 + 商品名稱 + confidence 三欄。
- Pricing Cards：兩欄並排。
- Details：雙欄或三欄。

## 14.2 Narrow Floating Panel

當寬度不足時：

- Hero Card 改為垂直排列。
- Confidence 移到 Hero 下方或右上角小卡。
- Pricing Cards 改為上下堆疊。
- Details 改為 accordion 或單欄列表。

## 14.3 最小寬度建議

- Expanded panel 最小可用寬度：360px。
- 理想寬度：520px - 720px。
- 大型 dashboard mockup 可使用 900px+，但 extension 實際 overlay 應支援小尺寸。

---

## 15. Accessibility 規格

1. Tabs 使用 tablist / tab / tabpanel 語意或等效 ARIA。
2. Active tab 使用 `aria-selected="true"`。
3. Status bar 使用 `aria-live="polite"`。
4. Loading state 不應只靠動畫表示。
5. Warning 不應只靠顏色表示，需有文字 label。
6. Capture button disabled state 必須可被 assistive tech 理解。
7. Price cards 需要清楚 label，例如 `Approximate max bid: $96.92`。
8. Minimize button 使用明確 `aria-label`。
9. 支援 `prefers-reduced-motion`。
10. Keyboard focus ring 必須可見。

---

## 16. 工程實作建議

## 16.1 Component 拆分

即使目前 extension 未使用 React，也建議以 function / renderer 結構拆分：

```text
mountManualScanUi()
  createShell()
  createTabs()
  createScanPage()
  createHistoryPage()
  renderDashboard(viewModel)
  renderProductHero(viewModel.topCandidate)
  renderPricingCards(viewModel.sold, viewModel.active)
  renderDetails(viewModel)
  renderHistory(historyItems)
```

## 16.2 避免繼續擴大 `<pre>`

`<pre>` 可以暫時保留作為 fallback 或 debug，但正式 Dashboard 應改為 DOM sections：

```html
<section class="product-hero"></section>
<section class="pricing-grid"></section>
<section class="details-panel"></section>
<footer class="status-bar"></footer>
```

## 16.3 ViewModel 層

新增資料轉換函式：

```ts
function createScanDashboardViewModel(scan: ScanResult): ScanDashboardViewModel;
function createProgressDashboardViewModel(progress: ScanProgressResult): ScanDashboardViewModel;
```

這樣 UI 不需要知道太多原始 contract 細節，也能避免到處處理 unavailable / degraded / proxy 等邏輯。

## 16.4 History State

初期可存在 memory：

```ts
const scanHistory: ScanDashboardViewModel[] = [];
```

未來再改為 chrome storage：

```ts
chrome.storage.local.set({ flipradarScanHistory });
```

---

## 17. 驗收標準總覽

### 17.1 Scan Dashboard

- Top candidate 出現在最上方 Hero Card。
- Product name 清楚顯示。
- Confidence percentage 清楚顯示。
- Confidence below 60% 時顯示 Low Confidence。
- Max Sold Listing 與 Active Listings 為 Hero 下方的兩個主要卡片。
- Active Listings 的 `$39.95 – $249.99` 必須醒目。
- Approx. Max Bid `$96.92` 必須醒目且有 label。
- Sold unavailable 時顯示 `N/A`，不顯示假價格。
- Detail 區塊完整保留 sold / active / assumptions / provenance / disclaimer。
- 不顯示 Settings。

### 17.2 History

- History tab 可切換。
- Scan 完成後新增 history item。
- History item 顯示 product name、confidence、max bid、status。
- 點擊 history item 可回看該次結果。
- 無 history 時顯示 empty state。

### 17.3 Visual Quality

- 整體風格接近 dark premium dashboard。
- 價格與 confidence 有明確視覺層級。
- Warning / unavailable / proxy 狀態不會被忽略。
- 卡片間距一致。
- 不同 viewport 寬度下不破版。

### 17.4 Accessibility

- Tabs 可鍵盤操作。
- Button focus 可見。
- Status 有 live region。
- Warning 有文字 label。
- 價格資訊有語意 label。

---

## 18. 未來延伸但本版不做

1. Settings page。
2. Dock left / dock right。
3. Persist panel position。
4. Persist minimized state。
5. Product thumbnail from marketplace provider。
6. Full evidence cards with outbound links。
7. ROI chart。
8. Price distribution chart。
9. Export CSV。
10. Keyboard shortcut。

---

## 19. Definition of Done

本 PRD 對應的 UI 版本完成時，必須滿足：

1. 使用者看到的不是純文字結果，而是 Dashboard。
2. 最上方顯示最高 confidence 商品。
3. 商品名稱與 confidence 顯示清楚。
4. Hero 下方有 Max Sold Listing 與 Active Listings 兩張主要卡片。
5. Active listing price range 與 approximate max bid 是視覺重點。
6. Sold unavailable 狀態清楚且不誤導。
7. 詳細資料完整保留在底部。
8. 只有 Scan 與 History，沒有 Settings。
9. 介面符合暗色、紫藍 neon、glassmorphism 風格。
10. RWD、A11y、狀態處理與現有 scan pipeline 皆可正常運作。
