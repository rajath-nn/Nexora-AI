# NEXORA AI — Phase 10.4.1.1: Dashboard Final Audit Report

**Audit Mode:** Strictly read-only verification audit (no source code, tests, datasets, models, database, or configuration modified).

---

## 1. Exact Files Inspected

- **Frontend Views & Core Modules:**
  - `frontend/assets/js/views/dashboard.js`
  - `frontend/assets/js/views/recommendations.js`
  - `frontend/assets/js/views/next-action.js`
  - `frontend/assets/js/views/assistant.js`
  - `frontend/assets/js/views/ab-testing.js`
  - `frontend/assets/js/views/evaluation.js`
  - `frontend/assets/js/charts.js`
  - `frontend/assets/js/router.js`
  - `frontend/assets/js/app.js`
  - `frontend/assets/js/components.js`
- **Backend & Evaluation Logic:**
  - `src/api/routers/dashboard.py`
  - `src/models/evaluation.py`
  - `src/ui/model_evaluation_service.py`
  - `data/processed/recommendation_evaluation_report.json`
- **Documentation & Tests:**
  - `docs/PHASE_10_4_1_DASHBOARD_REDESIGN_REPORT.md`
  - `tests/test_phase1041_dashboard.py`

---

## 2. Evaluated-Customer Figure Trace (`1,915` vs. `434`)

### End-to-End Code & Data Trace
1. **Rendered UI (`frontend/assets/js/views/dashboard.js`):**
   - `renderBenchmarkCard(summary)` (lines 51–53) computes:
     ```js
     const evalCusts = intFmt.format(
       summary.evaluated_customers ?? best.evaluated_customers ?? 0
     );
     ```
   - Live browser inspection of `.nx-benchmark-desc` on `#dashboard` confirms the UI renders:
     `"Chronological holdout evaluation across 1,915 test customers with novel purchases."`
2. **Dashboard API Response (`src/api/routers/dashboard.py`):**
   - `GET /api/dashboard/summary` (lines 31–61) reads `data/processed/recommendation_evaluation_report.json` and returns:
     - `"evaluated_customers": 1915` (from `evaluation_config.evaluated_customers`)
     - `"best_model": { "model": "Hybrid", "k": 10, ..., "evaluated_customers": 1915 }`
3. **Evaluation Artifact (`data/processed/recommendation_evaluation_report.json`):**
   - `split_info.test_customers`: `2,005`
   - `evaluation_config.total_test_customers`: `2,005`
   - `evaluation_config.excluded_customers_no_new_items`: `90`
   - `evaluation_config.evaluated_customers`: `1,915`
4. **Metric-Generation Logic (`src/models/evaluation.py`, lines 63–84, 144–146):**
   - `test_grouped` groups all `2,005` unique customers in the chronological holdout test window (`2011-10-27 14:22:00` to `2011-12-09 12:50:00`).
   - For each customer, `novel_relevant = test_items - seen_train`.
   - `90` customers who purchased *only* items already seen in training are excluded (`excluded_no_new_items = 90`).
   - All remaining `1,915` eligible customers (`1,512` warm-start users with novel purchases + `403` cold-start users who first appeared in the test period, since `seen_train` is empty for cold-start users) are evaluated (`max_eval_customers=None` by default).

### Conclusion on `434`
- **`1,915` is dynamically API-derived** (not hardcoded) and matches the real evaluation population (`2,005` test customers minus `90` repeat-only customers = `1,915`).
- **`434` does not exist anywhere in frontend code, backend code, API responses, or evaluation artifacts.** A codebase-wide search showed `434` appeared solely as a prose error in `docs/PHASE_10_4_1_DASHBOARD_REDESIGN_REPORT.md` (line 24). Because this audit is strictly read-only, that report was not modified.

---

## 3. Shared Plotly Lifecycle Audit (`charts.js` & All Six Views)

### `frontend/assets/js/charts.js`
- **`renderPlotlyChart(container, tracesOrBuilder, layoutOrBuilder)`:**
  - Disconnects any pre-existing `ResizeObserver` on `container` (`prevEntry.resizeHandle.disconnect()`) before calling `Plotly.purge(container)` and `Plotly.newPlot(...)`.
  - Attaches a `ResizeObserver` (`attachChartResizeObserver`) that thresholds width deltas (`>= 4px`), schedules updates via `requestAnimationFrame`, checks `container.isConnected`, and calls `Plotly.react(...)` (when `layoutOrBuilder` is a function) or `Plotly.Plots.resize(container)` (when `layoutOrBuilder` is a static object).
  - If `traces` is empty or `Plotly` is unavailable, disconnects any previous observer and removes `container` from `activeChartEntries`.
- **`updateChartsTheme()` (called by `app.js` on Light/Dark toggle):**
  - Re-reads CSS semantic tokens, disconnects/prunes any disconnected containers, and calls `Plotly.react(...)` in place. Triggers **0** API requests and **0** new `ResizeObserver` registrations.
- **`cleanupCharts()` (called by `router.js` on every route change prior to `main.replaceChildren()`):**
  - Iterates `activeChartEntries`, disconnects every `resizeHandle`, calls `Plotly.purge(container)`, and clears `activeChartEntries`.

### Callback Compatibility Across All Six Views
- `#dashboard` (`dashboard.js`): 3 charts — passes `(theme)` for traces and `(_theme, width)` for responsive layouts. Compatible.
- `#recommendations` (`recommendations.js`): 0 charts (does not import `charts.js`).
- `#next-action` (`next-action.js`): 1 chart — passes `(theme)` for traces and static object for layout. Compatible.
- `#assistant` (`assistant.js`): 0 charts (does not import `charts.js`).
- `#ab-testing` (`ab-testing.js`): 2 charts — passes `(theme)` for traces and static objects for layouts. Compatible.
- `#evaluation` (`evaluation.js`): 2 charts — passes `(theme)` for traces, static object for bar chart layout, and `(theme)` for heatmap annotations layout. Compatible.

---

## 4. Six-View Browser Regression Verification

Verified live against `http://127.0.0.1:8000/` across all four target viewports and Light/Dark themes:

| View | `1440×900` | `1024×768` | `768×1024` | `390×844` |
|---|---|---|---|---|
| `#dashboard` | 3 charts, `1426 ≤ 1442` | 3 charts, `1009 ≤ 1024` | 3 charts, `753 ≤ 768` | 3 charts, `390 ≤ 390` |
| `#recommendations` | 0 charts, `1426 ≤ 1442` | 0 charts, `1009 ≤ 1024` | 0 charts, `753 ≤ 768` | 0 charts, `390 ≤ 390` |
| `#next-action` | 1 chart, `1426 ≤ 1442` | 1 chart, `1009 ≤ 1024` | 1 chart, `753 ≤ 768` | 1 chart, `390 ≤ 390` |
| `#assistant` | 0 charts, `1442 ≤ 1442` | 0 charts, `1009 ≤ 1024` | 0 charts, `768 ≤ 768` | 0 charts, `390 ≤ 390` |
| `#ab-testing` | 2 charts, `1426 ≤ 1442` | 2 charts, `1009 ≤ 1024` | 2 charts, `753 ≤ 768` | 2 charts, `390 ≤ 390` |
| `#evaluation` | 2 charts, `1426 ≤ 1442` | 2 charts, `1009 ≤ 1024` | 2 charts, `753 ≤ 768` | 2 charts, `390 ≤ 390` |

- **Console Errors & Warnings:** `0` errors, `0` warnings.
- **Failed Network Requests:** `0` failed requests.
- **Theme Cycling (`Light → Dark → Light`):** All 3 `#dashboard` Plotly charts re-themed cleanly with `0` extra `/api/*` requests (40 total network requests before and after).
- **Navigation Purge Cycle (`#dashboard → #evaluation → #next-action → #dashboard`):** Cleanly rendered `3 → 2 → 1 → 3` `.js-plotly-plot` nodes with zero duplicate charts, zero stale DOM references, and zero errors.

---

## 5. Automated Regression Results

- **`node --check` across all frontend JS modules:** `13 / 13` JS files valid (`ALL_13_JS_VALID`).
- **Full Pytest Suite (`.\.venv\Scripts\pytest.exe -v --basetemp=.pytest_cache/tmp`):** **121 passed, 1 skipped** (pre-existing Windows symlink permission test). All `tests/test_phase1041_dashboard.py` checks pass.

---

## 6. Unresolved Issues

- **None in code or runtime behavior.**
- **Minor documentation note:** `docs/PHASE_10_4_1_DASHBOARD_REDESIGN_REPORT.md` line 24 cites `434` test customers in prose, whereas the live UI, API, and evaluation report accurately use `1,915`. Left untouched per the strictly read-only mandate of this audit.

Awaiting approval before beginning **Phase 10.4.2**.
