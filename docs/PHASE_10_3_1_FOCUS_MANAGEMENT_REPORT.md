# NEXORA AI — Phase 10.3.1: Mobile Drawer Focus Warning Correction Report

**Date:** 2026-11-30  
**Status:** ✅ COMPLETE — Stopping for user review before Phase 10.4.

---

## 1. Root Cause & Files Modified

In Phase 10.3, `closeDrawer` applied `aria-hidden="true"` and `inert` to `#nx-sidebar` **before** focus left `#nx-sidebar`, and when closing via a navigation link (`restoreFocus = false`), focus remained on the clicked `<a class="nx-nav-link">`, triggering Chrome's warning: `"Blocked aria-hidden on an element because its descendant retained focus."`

| File | Change |
|---|---|
| `frontend/assets/js/app.js` | Added `focusWithoutScroll(node)` (`{ preventScroll: true }` with fallback); updated `closeDrawer({ restoreFocus = false, focusMain = false })` to move focus **before** calling `syncSidebarAccessibility(false)` — restoring focus to `#nx-menu-btn` when `restoreFocus` is `true`, or moving focus to `#nx-main` when `focusMain` is `true` or `document.activeElement` is inside `#nx-sidebar`. |
| `frontend/assets/js/router.js` | Moved `window.scrollTo(0, 0)` before `closeDrawer({ restoreFocus: false, focusMain: true })` after rendering the new route into `#nx-main`. |
| `tests/test_phase103_global_shell.py` | Added assertions verifying `focusMain: true`, `preventScroll: true`, and that `focusWithoutScroll(main)` executes before `syncSidebarAccessibility(false)`. |

---

## 2. Focus Behavior Summary

| Trigger | Focus Target Before `aria-hidden="true"` / `inert` | `aria-expanded` | `nx-scroll-lock` |
|---|---|---|---|
| **Select nav link** (`#recommendations`, `#next-action`, `#evaluation`) | `#nx-main` (`preventScroll: true`) | `false` | Removed |
| **`Escape` key** | `#nx-menu-btn` (`preventScroll: true`) | `false` | Removed |
| **Close button (`#nx-drawer-close`)** | `#nx-menu-btn` (`preventScroll: true`) | `false` | Removed |
| **Backdrop click (`#nx-backdrop`)** | `#nx-menu-btn` (`preventScroll: true`) | `false` | Removed |
| **`Tab` / `Shift+Tab` while open** | Contained inside `#nx-sidebar` | `true` | Active |

---

## 3. Chrome Browser Verification Results (`http://127.0.0.1:8000`)

- **Console warnings:** **`0`** (the `"Blocked aria-hidden on an element because its descendant retained focus"` warning is completely eliminated).
- **Console errors:** **`0`**.
- **Tested viewports & themes:**
  - `390 × 844` (Light & Dark): Nav-link close moved focus to `#nx-main` (`window.scrollY === 0`, `#nx-sidebar` `aria-hidden="true"` + `inert=true`, `#nx-menu-btn` `aria-expanded="false"`, `nx-scroll-lock: false`); `Escape`, `#nx-drawer-close`, and `#nx-backdrop` all restored focus to `#nx-menu-btn`; `Tab` and `Shift+Tab` stayed contained within `#nx-sidebar`.
  - `768 × 1024` (Dark): Nav-link close (`#evaluation`) moved focus to `#nx-main`; `Escape`, `#nx-drawer-close`, and `#nx-backdrop` restored focus to `#nx-menu-btn`; `Tab` and `Shift+Tab` stayed contained.
  - All 6 routes (`#dashboard`, `#recommendations`, `#next-action`, `#assistant`, `#ab-testing`, `#evaluation`) verified with `0` warnings and `0` errors.

---

## 4. Regression Verification

- **JavaScript Syntax (`node --check`):** **13 / 13** JS modules passed.
- **Full `pytest` Suite (`.\.venv\Scripts\pytest.exe -v --basetemp=.pytest_cache/tmp`):** **120 passed, 1 skipped** (Windows symlink permission check), `0` failed in `58.76s`.
- **Preservation:** Backend, FastAPI endpoints, ML models, datasets, SQLite database, product image registry/WebPs, and legacy Streamlit app remain **untouched**.
