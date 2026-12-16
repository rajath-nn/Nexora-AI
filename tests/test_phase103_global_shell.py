"""Phase 10.3 Global Application Shell, Accessibility, and Layout Tests."""

from __future__ import annotations

from src.config import PROJECT_ROOT


def test_html_skip_link_drawer_and_landmarks() -> None:
    html = (PROJECT_ROOT / "frontend" / "index.html").read_text(encoding="utf-8")

    assert '<a href="#nx-main" class="nx-skip-link">Skip to main content</a>' in html
    assert 'id="nx-main" class="nx-content" tabindex="-1"' in html
    assert 'id="nx-drawer-close"' in html
    assert 'aria-label="Close navigation menu"' in html
    assert 'id="nx-menu-btn"' in html
    assert 'aria-controls="nx-sidebar"' in html


def test_shell_css_and_shared_grid_contracts() -> None:
    css_dir = PROJECT_ROOT / "frontend" / "assets" / "css"
    layout_css = (css_dir / "layout.css").read_text(encoding="utf-8")
    comp_css = (css_dir / "components.css").read_text(encoding="utf-8")
    resp_css = (css_dir / "responsive.css").read_text(encoding="utf-8")

    assert ".nx-skip-link" in layout_css
    assert "body.nx-scroll-lock" in layout_css
    assert ".nx-drawer-close" in layout_css
    assert "backdrop-filter" not in layout_css

    assert ".nx-header-actions" in comp_css
    assert ".nx-grid-2" in comp_css
    assert ".nx-chart-card" in comp_css
    assert ".nx-details summary::after" in comp_css

    for bp in ("1200px", "1024px", "768px", "540px"):
        assert bp in resp_css


def test_app_drawer_accessibility_and_header_builder() -> None:
    js_dir = PROJECT_ROOT / "frontend" / "assets" / "js"
    app_js = (js_dir / "app.js").read_text(encoding="utf-8")
    comp_js = (js_dir / "components.js").read_text(encoding="utf-8")
    router_js = (js_dir / "router.js").read_text(encoding="utf-8")

    assert "aria-hidden" in app_js
    assert "inert" in app_js
    assert "nx-scroll-lock" in app_js
    assert "restoreFocus" in app_js
    assert "focusMain" in app_js
    assert "preventScroll: true" in app_js
    assert "evt.key === 'Escape'" in app_js
    assert "evt.key === 'Tab'" in app_js

    # Focus must move out of #nx-sidebar before syncSidebarAccessibility(false) sets aria-hidden/inert
    focus_pos = app_js.find("focusWithoutScroll(main)")
    sync_pos = app_js.find("syncSidebarAccessibility(false);", app_js.find("const closeDrawer"))
    assert focus_pos != -1 and sync_pos != -1 and focus_pos < sync_pos

    assert "actions = null" in comp_js
    assert "nx-header-actions" in comp_js
    assert "window.scrollTo(0, 0)" in router_js
    assert "focusMain: true" in router_js
