"""Tests for Phase 10.4.1 Executive Dashboard redesign and stat strip component."""

from __future__ import annotations

from src.config import PROJECT_ROOT


def test_dashboard_uses_stat_strip_and_benchmark_callout() -> None:
    dash_js = (
        PROJECT_ROOT / "frontend" / "assets" / "js" / "views" / "dashboard.js"
    ).read_text(encoding="utf-8")
    comp_js = (
        PROJECT_ROOT / "frontend" / "assets" / "js" / "components.js"
    ).read_text(encoding="utf-8")
    comp_css = (
        PROJECT_ROOT / "frontend" / "assets" / "css" / "components.css"
    ).read_text(encoding="utf-8")
    dash_css = (
        PROJECT_ROOT / "frontend" / "assets" / "css" / "dashboard.css"
    ).read_text(encoding="utf-8")

    # Reusable stat strip exported and used
    assert "export function renderStatStrip" in comp_js
    assert "renderStatStrip(" in dash_js
    assert "renderKpiCard" not in dash_js

    # Benchmark callout replaces 4 redundant KPI cards
    assert "renderBenchmarkCard" in dash_js
    assert "nx-benchmark-card" in dash_js
    assert ".nx-benchmark-card" in dash_css
    assert ".nx-stat-strip" in comp_css

    # No inline height spacer hack in loading skeleton
    assert "height: 20px" not in dash_js
    assert "nx-dash-skeleton" in dash_js

    # Safe DOM construction & product image integration preserved
    assert ".innerHTML" not in dash_js
    assert ".innerHTML" not in comp_js
    assert "renderProductThumbnail" in dash_js
    assert "body.isConnected" in dash_js
