"""Tests for Phase 6.1 Streamlit UI foundation, data loaders, and page imports."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from src.config import PROCESSED_DATA_DIR, PROJECT_ROOT
from src.ui.components import (
    load_csv_file,
    load_customers_data,
    load_json_file,
    load_products_data,
    load_recommendation_report,
    load_transactions_data,
)


def _import_by_path(name: str, file_path: Path):
    spec = importlib.util.spec_from_file_location(name, str(file_path))
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_app_and_pages_import_cleanly() -> None:
    app_mod = _import_by_path("nexora_app", PROJECT_ROOT / "app.py")
    assert hasattr(app_mod, "main")

    page_files = [
        PROJECT_ROOT / "pages" / "1_Recommendations.py",
        PROJECT_ROOT / "pages" / "2_Next_Best_Action.py",
        PROJECT_ROOT / "pages" / "3_AI_Assistant.py",
        PROJECT_ROOT / "pages" / "4_AB_Testing.py",
        PROJECT_ROOT / "pages" / "5_Model_Evaluation.py",
    ]
    for page_path in page_files:
        assert page_path.exists(), f"Missing page: {page_path}"
        _import_by_path(page_path.stem, page_path)


def test_missing_data_files_raise_readable_errors(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="Required data file not found"):
        load_csv_file(tmp_path / "missing.csv")

    with pytest.raises(FileNotFoundError, match="Required report file not found"):
        load_json_file(tmp_path / "missing.json")


def test_processed_paths_and_dashboard_metrics_match_source_files() -> None:
    tx_path = PROCESSED_DATA_DIR / "transactions_clean.csv"
    prod_path = PROCESSED_DATA_DIR / "products.csv"
    cust_path = PROCESSED_DATA_DIR / "customers.csv"
    rep_path = PROCESSED_DATA_DIR / "recommendation_evaluation_report.json"

    for p in (tx_path, prod_path, cust_path, rep_path):
        assert p.exists(), f"Expected processed file missing: {p}"

    tx_df = load_transactions_data(str(tx_path))
    prod_df = load_products_data(str(prod_path))
    cust_df = load_customers_data(str(cust_path))
    report = load_recommendation_report(str(rep_path))

    assert len(cust_df) == 4338
    assert len(prod_df) == 3665
    assert len(tx_df) == 392690
    assert tx_df["InvoiceNo"].nunique() == 18532
    assert len(report["results"]) == 5
    best = max(report["results"], key=lambda r: r["ndcg_at_k"])
    assert best["model"] == "Hybrid"


def test_phase7_design_tokens_and_light_plotly_theme() -> None:
    import plotly.graph_objects as go
    from src.ui.components import apply_plotly_theme, render_status_badge
    from src.ui.styles import GLOBAL_CSS, PALETTE

    assert PALETTE["bg"] == "#F7F8FA"
    assert PALETTE["sidebar"] == "#111827"
    assert PALETTE["primary"] == "#4F46E5"
    assert PALETTE["surface"] == "#FFFFFF"
    assert "prefers-reduced-motion: reduce" in GLOBAL_CSS

    fig = apply_plotly_theme(go.Figure())
    assert fig.layout.font.color == PALETTE["text"]

    badge = render_status_badge("Verified", "success")
    assert "nexora-status-success" in badge
    assert "Verified" in badge
