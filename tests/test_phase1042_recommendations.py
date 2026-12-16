"""Tests for Phase 10.4.2 Product Recommendations workspace redesign."""

from __future__ import annotations

from src.config import PROJECT_ROOT


def test_recommendations_redesign_contracts_and_deduplication() -> None:
    rec_js = (
        PROJECT_ROOT / "frontend" / "assets" / "js" / "views" / "recommendations.js"
    ).read_text(encoding="utf-8")
    rec_css = (
        PROJECT_ROOT / "frontend" / "assets" / "css" / "recommendations.css"
    ).read_text(encoding="utf-8")
    comp_css = (
        PROJECT_ROOT / "frontend" / "assets" / "css" / "components.css"
    ).read_text(encoding="utf-8")

    # Header and hierarchy
    assert "Product Recommendations" in rec_js
    assert "renderStatStrip(" in rec_js
    assert "renderKpiCard" not in rec_js
    assert "aria-pressed" in rec_js

    # Top-3 featured and remaining slice without duplication
    assert "recs.slice(0, 3)" in rec_js
    assert "recs.slice(3)" in rec_js
    assert "rows: remainingRecs" in rec_js

    # Request race & state safety
    assert "profileRequestSeq" in rec_js
    assert "recRequestSeq" in rec_js
    assert "getRecSessionId()" in rec_js
    assert ".innerHTML" not in rec_js

    # Product image integration & CSS containment
    assert rec_js.count("renderProductThumbnail") >= 3
    assert "nx-product-media-stage" in rec_js
    assert ".nx-product-media-stage .nx-product-img" in rec_css
    assert "object-fit: contain" in rec_css
    assert "object-fit: cover;" in comp_css
