"""Tests for Phase 10.4.3 AI Shopping Assistant workspace redesign."""

from __future__ import annotations

from src.config import PROJECT_ROOT


def test_assistant_redesign_contracts_and_safety() -> None:
    ast_js = (
        PROJECT_ROOT / "frontend" / "assets" / "js" / "views" / "assistant.js"
    ).read_text(encoding="utf-8")
    ast_css = (
        PROJECT_ROOT / "frontend" / "assets" / "css" / "assistant.css"
    ).read_text(encoding="utf-8")
    comp_css = (
        PROJECT_ROOT / "frontend" / "assets" / "css" / "components.css"
    ).read_text(encoding="utf-8")

    # Header & two-column layout
    assert "AI Shopping Assistant" in ast_js
    assert "nx-ast-workspace" in ast_js
    assert ".nx-ast-workspace" in ast_css
    assert "nx-ast-settings-details" in ast_js
    assert "What would you like to discover?" in ast_js

    # Compact product rows instead of wide tables
    assert "nx-ast-product-row" in ast_js
    assert "renderTable" not in ast_js
    assert ast_js.count("renderProductThumbnail") >= 2

    # Metadata, state & race protection
    assert "appState.assistantMessages" in ast_js
    assert "chatGeneration" in ast_js
    assert "llm_used" in ast_js
    assert "fallback_used" in ast_js
    assert "stream.isConnected" in ast_js
    assert "root.isConnected" in ast_js
    assert ".innerHTML" not in ast_js

    # Shared image contract preserved
    assert "object-fit: cover;" in comp_css
