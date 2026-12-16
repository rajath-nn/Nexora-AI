# NEXORA AI — Phase 10.4.0: Core Commerce Experience Technical & Design Audit

**Audit Date:** 2026-11-30  
**Mode:** Strictly READ-ONLY inspection (no source, test, config, model, dataset, or database files modified).  
**Scope:** Dashboard (`#dashboard`), Recommendations (`#recommendations`), and AI Shopping Assistant (`#assistant`), plus shared components, accessibility/responsiveness across `1440×900`–`390×844`, regression contracts, and implementation blueprints for Phases 10.4.1–10.4.3.

---

## 1. Inspected Files & Existing Architecture

### Frontend
- `frontend/assets/js/views/dashboard.js` (`371` lines) & `frontend/assets/css/dashboard.css` (`3` lines after Phase 10.3 grid centralization)
- `frontend/assets/js/views/recommendations.js` (`671` lines) & `frontend/assets/css/recommendations.css` (`129` lines)
- `frontend/assets/js/views/assistant.js` (`499` lines) & `frontend/assets/css/assistant.css` (`156` lines)
- `frontend/assets/js/components.js` (`357` lines), `charts.js` (`176` lines), `api.js` (`131` lines), `state.js` (`34` lines), `router.js` (`79` lines), `app.js` (`207` lines)
- `frontend/assets/css/variables.css`, `components.css`, `layout.css`, `responsive.css`

### Backend & Tests
- `src/api/routers/dashboard.py` (`116` lines), `src/api/routers/recommendations.py` (`170` lines), `src/api/routers/assistant.py` (`67` lines)
- `src/ui/assistant_service.py` (`132` lines), `src/assistant/chatbot.py` (`390` lines)
- `tests/test_frontend_shell.py`, `tests/test_phase84_views.py`, `tests/test_phase85_views.py`, `tests/test_phase94_frontend_images.py`, `tests/test_product_images_api.py`

---

## 2. Dashboard Audit (`#dashboard`)

### Existing Functionality
- **API Calls (`dashboard.js:68-71`):** Concurrent `Promise.all([apiClient.getDashboardSummary(), apiClient.getDashboardAnalytics()])` hitting `GET /api/dashboard/summary` and `GET /api/dashboard/analytics`.
- **KPIs (`dashboard.js:105-186`):**
  - Row 1 (Dataset Scale): `customer_count` (`4,338`), `product_count` (`3,665`), `transaction_count` (`392,690`), `invoice_count` (from `transactions_df["InvoiceNo"].nunique()`).
  - Row 2 (Best Model Benchmark): `best_model.model` (`Hybrid`), `Precision@10`, `Recall@10`, `NDCG@10` across `evaluated_customers`.
- **Charts & Product Table (`dashboard.js:196-370`):**
  - `monthlyCard`: Plotly area/line (`scatter`, `lines+markers`, `fill: 'tozeroy'`) over `analytics.monthly_transactions`.
  - `evalCard`: Plotly grouped bar (`Precision@10`, `Recall@10`, `NDCG@10`) over `analytics.model_comparison` (5 models).
  - `countryCard`: Plotly horizontal bar (`orientation: 'h'`) over `analytics.top_countries` (Top 10).
  - `topProductsCard`: 4-column `renderTable` (48×48 `renderProductThumbnail`, `StockCode`, `Description`, `total_quantity_sold`) for `analytics.top_products` (Top 10).
- **States:** Skeleton loading (`4` KPI skeletons + `2` `320px` skeletons with inline `height: 20px;` spacer, `lines 61-65`), `renderErrorState` with retry (`lines 80-82`), `renderEmptyState` for empty products/charts (`lines 236-238`, `charts.js:119-123`).
- **Disclosures:** `renderInfoBanner('Dataset Context', ...)` at bottom (`lines 267-273`).

### Chart Behavior
- Uses `renderPlotlyChart()` with theme-builder trace callbacks (`(theme) => [...]`) added in Phase 10.2 (`lines 284, 311, 350`).
- Lifecycle: `router.js:68` calls `cleanupCharts()` on navigation; `charts.js:146-168` updates active charts via `Plotly.react()` on theme change.
- **Observation:** `dashboard.js:301, 338, 365` hardcode `height: 370`, and `line 366` hardcodes `margin: { l: 130, r: 22, t: 24, b: 44 }` for country labels.

### Design Problems
1. **KPI Repetition (`lines 105-186`):** Two consecutive 4-card `.nx-kpi-grid` rows (8 identical cards) treat dataset counts and model metrics with identical visual weight.
2. **Row 2 Height Asymmetry (`lines 210-264`):** `countryCard` (`370px` chart) sits next to `topProductsCard` (10 rows × 48px thumbnails + padding ≈ `680px`), leaving ~`300px` of empty card space below the country chart.
3. **Mobile Country Chart Margin (`line 366`):** `margin.l = 130` compresses horizontal bars on `390×844` screens.
4. **Inline Spacer (`line 63`):** `style: 'height: 20px;'` used in loading skeleton instead of CSS gap.

### Proposed Dashboard Wireframe & Hierarchy (Phase 10.4.1)
```
+-------------------------------------------------------------------+
| Editorial Header: Executive Overview              [UCI Real Data] |
+-------------------------------------------------------------------+
| Compact Metric Strip (4 inline stat cells in 1 unified bar/card)  |
| Customers: 4,338 | Products: 3,665 | Line Items: 392,690 | Inv: ..|
+-------------------------------------------------------------------+
| Best Benchmark Strip (1 unified horizontal callout card)          |
| Top Model: Hybrid  |  P@10: ..  |  R@10: ..  |  NDCG@10: ..       |
+-------------------------------------------------------------------+
| [ Monthly Clean Transactions (1.35fr) ] | [ Top 10 Countries (1fr)]|
+-------------------------------------------------------------------+
| [ Offline Model Comparison (1fr) ]      | [ Top 10 Products (1.2fr)]
|   (or Top 10 Products full-width merchant table below 2-chart row)|
+-------------------------------------------------------------------+
| Dataset Context Note (subtle footer disclosure)                   |
+-------------------------------------------------------------------+
```
*(Pairing `Monthly Transactions` + `Offline Model Comparison` in Row 1 and `Top 10 Countries` + `Top 10 Products`—or making Top 10 Products a dedicated compact commerce table—eliminates the 300px whitespace mismatch while preserving every metric and disclosure.)*

---

## 3. Recommendations Audit (`#recommendations`)

### Existing Functionality
- **API Calls:** `GET /api/recommendations/customers?limit=500` (`recommendations.js:68`), `GET /api/recommendations?customer_id=...` (`line 353`), `POST /api/recommendations` (`line 470`).
- **Controls (`lines 100-228`):** Mode toggle (`Catalog Customer` vs `Custom / New ID`), Customer ID filter input + `<select>` (or custom text input), Model `<select>` (`Hybrid`, `Item-Based CF`, `TruncatedSVD`, `Content-Based`, `Popularity`), Seed StockCode `<select>` (`100` seed products), Top-N `<select>` (`5, 10, 15, 20`), `Log UI demo impressions` checkbox (uses `getRecSessionId()`), and `Generate Recommendations` button.
- **Customer Profile (`lines 334-439`):** Sequence-guarded (`profileRequestSeq`) fetch rendering 4 KPI cards (`Customer Status`, `Historical Orders`, `Historical Spend`, `Country`) + collapsible `<details>` table of up to `25` `recent_purchases` with 48×48 thumbnails and `Total Spend (£)`.
- **Results (`lines 500-671`):** Metadata banner (`Model`, `Recommendations`, `Impression Log`), 3-column `.nx-rec-featured` hero cards (Ranks 1–3 with `variant: 'card', showMatchBadge: true`), and full ranked `renderTable` (Ranks 1–N with 48×48 thumbnails, `StockCode`, `Description`, `Model Score`, `Avg. Historical Price (£)`, `Historical Qty Sold`, `Historical Orders`, `Reason / Strategy`).

### Product Presentation & Design Problems
1. **Unbalanced 3-Column Controls (`recommendations.css:1-12`):** Column 1 has segmented tabs + search input + select (3 stacked items), Column 2 has 2 selects, Column 3 has 1 select + checkbox + button, causing ragged vertical alignment.
2. **Duplicate Top-3 Display (`lines 572-669`):** Ranks #1–#3 appear as large cards AND are immediately repeated identically in rows 1–3 of the table below.
3. **16:10 `object-fit: cover` Cropping (`components.css:364-376`):** Tall/narrow product photos (`cat_soft_lunch_bag.webp` at `185px`) get top/bottom edges cropped on `16/10` cards.
4. **Customer Profile Footprint (`lines 370-393`):** Four full `.nx-kpi-card` boxes push the actual product recommendations further down the page.
5. **Missing `aria-pressed` on Mode Tabs (`lines 109-118`):** `.nx-mode-btn` uses `.is-active` visually without `aria-pressed`.

### Proposed Recommendations Redesign (Phase 10.4.2)
- **Horizontal Control Toolbar:** Clean 2-row or flex-wrap toolbar with aligned `40px` controls and primary `Generate` CTA anchored right.
- **Compact Customer Context Strip:** Inline 4-part summary bar (`Status`, `Orders`, `Spend`, `Country`) + collapsible `Recent Historical Purchases` drawer.
- **Commerce Product Grid + Table:**
  - Keep Top-3 Featured Cards (with `4/3` or `1/1` contained neutral photo stage + crisp `StockCode`, `Description`, `Avg. Historical Price (£)`, `Model Score`, and `Reason` cleanly separated) and render Ranks `4–N` in the ranked table below (or show a clean segmented `Cards | Table` view / clearly label `Top Picks` vs `Full Ranked List (#1–#N)` if tests/users expect all `N` rows in the table). *Note: Verify no test requires Top-3 duplication in the table; `test_product_images_api.py` tests the API directly, while `test_phase94_frontend_images.py:22` only checks `rec_src.count("renderProductThumbnail") >= 3` (recent, featured cards, ranked table).*
- **Strict Grounding:** Never display ratings, stock counts, or live delivery promises; label prices `Avg. Historical Price (£)`.

---

## 4. AI Shopping Assistant Audit (`#assistant`)

### Existing Functionality
- **API Calls:** `POST /api/assistant/chat` (`assistant.js:422`), plus background `GET /api/recommendations/customers?limit=500` (`line 487`) for optional personalization dropdown.
- **Configuration (`lines 73-152`):** Personalization Mode (`guest`, `catalog`, `custom`), Top-K (`3`, `5`, `10`), `Semantic Search` checkbox, `Local FLAN-T5` checkbox, `Clear Chat` button, and 4 clickable `DEFAULT_EXAMPLES` prompt chips.
- **Chat Stream & Concurrency (`lines 230-480`):**
  - Stores messages in `appState.assistantMessages` (persists across route switches within the tab session).
  - `chatGeneration` counter (`lines 70, 399, 430, 449, 457, 474`) prevents stale in-flight replies from rendering after `Clear Chat`.
  - Renders user bubbles (`.nx-msg-user`) and assistant responses (`.nx-msg-assistant`) with `response_source` + `retrieval_method` badges, text bubble, `Retrieved Catalog Products` table (`renderProductThumbnail` thumb + `StockCode` + `Description` + `Avg. Historical Price (£)` + `Relevance Score`), and `Recommended Products` table (`Recommendation Score` + `Strategy / Reason`).

### Design Problems
1. **Nested Scrollbars (`assistant.css:45-53`):** `.nx-chat-stream` caps height at `540px` (`overflow-y: auto`), while embedded 5-column product tables inside `.nx-msg-block` trigger horizontal scrolling on `<1024px` viewports.
2. **Unbalanced 4-Column Config Bar (`assistant.css:1-7`):** `2fr 1fr 1.2fr 1.2fr` leaves Column 4 (`Clear Chat`) floating awkwardly when Column 1 expands with a customer dropdown/input.
3. **Generic Chat Bubble Width (`assistant.css:100-105`):** `.nx-msg-assistant .nx-bubble` spans `100%` width and stacks large tables inside the chat stream, making long conversations hard to scan.
4. **Top-down Scroll Clutter:** The `Catalog Grounding` banner + 4-column config card + chips sit above `.nx-chat-box`, pushing the input bar below the fold on `768×1024` and `390×844`.

### Proposed Assistant Redesign (Phase 10.4.3)
- **2-Column Commerce Assistant Workspace (Desktop `>1024px`):**
  - Left Settings Rail (`280px`): Personalization Mode, Top-K, Semantic/FLAN-T5 toggles, Suggested Catalog Queries, and `Clear Chat` + compact Catalog Grounding note.
  - Right Conversation Canvas: Clean message thread (no cramped `540px` nested box on desktop, or generous `min-height` with sticky composer at bottom), rendering retrieved/recommended products as **compact commerce product rows/mini-cards** (48×48 thumbnail, Title, StockCode, Avg. Historical Price, Score/Reason) that stack cleanly on mobile without horizontal table overflow!
- **Mobile (`<=1024px`):** Collapsible `<details>` or compact top drawer for Assistant Settings so the conversation and composer remain immediately accessible.

---

## 5. Shared Component Opportunities

| Component | Opportunity | Recommendation |
|---|---|---|
| **Compact Metric Strip / Stat Bar** | Dashboard (`lines 105-186`) & Recommendations Profile (`lines 370-393`) both overuse 4 giant `.nx-kpi-card` boxes | Add a lightweight `renderStatStrip(items)` helper in `components.js` for secondary/summary metrics, keeping `.nx-kpi-card` for primary hero KPIs. |
| **Product Thumbnail Stage** | `recommendations.js` (`variant: 'card'`) crops `16/10` images; `assistant.js` only uses tables | Add optional `objectFit: 'contain'` / `.nx-product-media-stage` option in `components.css` for `4/3` commerce cards so no product photo clips. |
| **Chart Card Wrapper** | `makeChartCard` is local to `dashboard.js:28-42` | Move `renderChartCard({ title, subtitle, badgeText })` to `components.js` for consistent chart headers across Dashboard (and later Evaluation/A/B). |
| **Page-Specific Keep** | Dashboard analytics, Recommendations controls/featured grid, Assistant chat/stream | Keep view state and layout logic inside each view module; avoid over-abstracting into generic config frameworks. |

---

## 6. Accessibility & Responsiveness Audit Summary

- **Light / Dark / System Contrast:** All Phase 10.2.2 contrast tokens (`--nx-primary-solid`, `--nx-muted: #59606d`) pass WCAG AA `>= 4.5:1`.
- **Keyboard & ARIA Gaps to Fix in 10.4.x:**
  - `recommendations.js:109-118`: Add `aria-pressed` to `.nx-mode-btn` (`Catalog Customer` / `Custom / New ID`).
  - `assistant.js:156`: Add `aria-live="polite"` / `role="log"` on `#nx-ast-stream` and `aria-label` on `Clear Chat` / prompt chips.
  - `charts.js`: Add `role="img"` / descriptive `aria-label` on Plotly chart containers and a `ResizeObserver` so charts resize smoothly when layout containers change width.
- **Viewport Risks (`1440×900` → `390×844`):**
  - `dashboard.js:366`: Country chart `margin.l = 130` squeezes bars at `390×844`; adapt `margin.l` / `height` for narrow viewports.
  - `recommendations.css:115-128`: At `1024×768` (`764px` workspace), 2-column `.nx-rec-controls` and `.nx-rec-featured` are tight; tune breakpoint & spacing.
  - `assistant.css:46, 140-155`: Embedded 5-column tables overflow at `540×900` and `390×844`; switch assistant product results to responsive flex/grid rows instead of wide tables.

---

## 7. Regression Contracts (Must Preserve)

1. **Test Assertions (`tests/test_frontend_shell.py`):**
   - `id="nx-sidebar"`, `id="nx-main"`, `"Predict. Personalize. Recommend. Optimize."`, all 6 hash routes, `--nx-primary: #635bdb;`, `768px`/`540px` in `responsive.css`, **zero `.innerHTML`** in `components.js` and `dashboard.js` (and `test_phase84_views.py`/`test_phase85_views.py` also assert **zero `.innerHTML`** in `recommendations.js` and `assistant.js`!).
2. **Product Image Contracts (`tests/test_phase94_frontend_images.py`):**
   - `renderProductThumbnail` called `>= 1` in `dashboard.js`, `>= 3` in `recommendations.js`, `>= 2` in `assistant.js`, `0` in `next-action.js`, `ab-testing.js`, `evaluation.js`.
   - Preserve `.nx-product-media`, `.nx-product-media-thumb`, `.nx-product-media-card`, `.nx-product-img`, `object-fit: cover` (keep `.nx-product-img { object-fit: cover; }` in `components.css` and override only via a modifier class if needed!), `prefers-reduced-motion`, and `resolveSafeImageUrl()`.
3. **Router & Concurrency Contracts (`tests/test_phase84_views.py`, `test_phase85_views.py`):**
   - `dashboard.js` must guard async renders with `body.isConnected`.
   - `recommendations.js` must keep `profileRequestSeq` and `reqId !== profileRequestSeq`.
   - `assistant.js` must keep `chatGeneration` race protection on `Clear Chat` and `submitQuestion`.
4. **API Contracts:** Zero changes to `/api/dashboard/*`, `/api/recommendations*`, `/api/assistant/chat`, or schemas.

---

## 8. Independent Implementation Plans

**Recommended Order:** `10.4.1 (Dashboard)` → `10.4.2 (Recommendations)` → `10.4.3 (AI Shopping Assistant)` (establishes shared `renderStatStrip`, `renderChartCard`, and commerce product card/stage patterns cleanly from simplest to most interactive).

### Phase 10.4.1 — Dashboard Redesign
- **Files:** `frontend/assets/js/components.js` (add `renderStatStrip`, `renderChartCard`), `frontend/assets/css/components.css`, `frontend/assets/css/dashboard.css`, `frontend/assets/js/views/dashboard.js`, `frontend/assets/js/charts.js` (add `ResizeObserver` + responsive narrow margins).
- **Specs:** Replace 8 identical KPI boxes with a 4-metric compact `renderStatStrip` + 1 unified `Best Model Benchmark` strip; balance Row 1 (`Monthly Transactions` + `Offline Model Comparison`) and Row 2 (`Top 10 Countries` + `Top 10 Products` compact commerce table); remove inline `height: 20px;` spacer.
- **Dependencies:** `GET /api/dashboard/summary`, `GET /api/dashboard/analytics`, `body.isConnected` guard, `renderProductThumbnail`.
- **Acceptance Criteria:** Zero `innerHTML`, Plotly theme reactivity preserved, zero horizontal overflow across all 6 viewports in Light & Dark modes, all 120+ tests pass.

### Phase 10.4.2 — Recommendations Redesign
- **Files:** `frontend/assets/js/views/recommendations.js`, `frontend/assets/css/recommendations.css`, `frontend/assets/css/components.css` (commerce media stage modifier).
- **Specs:** Align horizontal control toolbar; replace 4 giant profile KPI cards with `renderStatStrip` + collapsible `Recent Historical Purchases`; upgrade Top-3 Featured Cards with contained `4/3` commerce media stage (preserving `.nx-product-media-card` class and `object-fit: cover` default in `components.css` for `test_phase94_frontend_images.py` compatibility, or using `.nx-product-media-stage .nx-product-img { object-fit: contain; padding: 8px; }`); add `aria-pressed` on mode buttons.
- **Dependencies:** `GET /api/recommendations/customers`, `GET /api/recommendations`, `POST /api/recommendations`, `profileRequestSeq`, `getRecSessionId()`, `>= 3` `renderProductThumbnail` calls.
- **Acceptance Criteria:** All existing models (`Hybrid`, `Item-CF`, `SVD`, `Content-Based`, `Popularity`), cold-start fallback, impression dedup, and `test_phase94_frontend_images.py` pass unchanged.

### Phase 10.4.3 — AI Shopping Assistant Redesign
- **Files:** `frontend/assets/js/views/assistant.js`, `frontend/assets/css/assistant.css`.
- **Specs:** 2-column desktop workspace (`280px` left settings rail + right conversation canvas; collapsible settings on `<=1024px`); render retrieved and recommended items as clean responsive commerce product cards/rows using `renderProductThumbnail` (`>= 2` call sites preserved) instead of 5-column horizontal-scrolling tables; add `role="log"` / `aria-live="polite"` on `#nx-ast-stream`.
- **Dependencies:** `POST /api/assistant/chat`, `appState.assistantMessages`, `chatGeneration` race protection, `CATALOG_DISCLAIMER` & `DEFAULT_EXAMPLES`.
- **Acceptance Criteria:** Grounded output, Semantic/FLAN-T5 toggles, `Clear Chat` race protection, and `>= 2` `renderProductThumbnail` calls pass; zero double scrollbars on `390×844` and `768×1024`.

---

## 9. Known Risks

1. **`test_phase94_frontend_images.py:36` asserts `"object-fit: cover" in css_src` and `.nx-product-media-card` in `components.css`:** Never remove `.nx-product-img { object-fit: cover; }`; instead add a scoped modifier (e.g., `.nx-product-media-stage .nx-product-img { object-fit: contain; }`) if contained product framing is used in Phase 10.4.2.
2. **Chart `ResizeObserver` loop/cleanup:** Any `ResizeObserver` added in `charts.js` must disconnect cleanly in `cleanupCharts()` to avoid memory leaks across route changes.
3. **No files modified in Phase 10.4.0:** This audit created only `docs/PHASE_10_4_0_CORE_COMMERCE_AUDIT.md`.
