"""Tests for Phase 6.2.1 Recommendations page and service helpers."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd
import pytest

from src.config import PROJECT_ROOT
from src.db.database import get_connection, init_db
from src.db.repository import get_events
from src.models.recommenders import HybridRecommender
from src.ui.recommendations_service import (
    MODEL_OPTIONS,
    generate_recommendations,
    get_customer_profile,
    load_hybrid_model,
    log_recommendation_impressions,
    validate_customer_id,
)


def _sample_hybrid_and_catalog():
    tx_rows = [
        ("INV1", "P1", "RED MUG", 2, "2011-01-01 10:00:00", 2.5, "C1", "UK"),
        ("INV1", "P2", "BLUE MUG", 1, "2011-01-01 10:00:00", 2.5, "C1", "UK"),
        ("INV2", "P1", "RED MUG", 1, "2011-01-02 10:00:00", 2.5, "C2", "UK"),
        ("INV2", "P3", "GREEN BOWL", 1, "2011-01-02 10:00:00", 4.0, "C2", "UK"),
        ("INV3", "P2", "BLUE MUG", 3, "2011-01-03 10:00:00", 2.5, "C3", "UK"),
        ("INV3", "P4", "WHITE LANTERN", 1, "2011-01-03 10:00:00", 5.0, "C3", "UK"),
        ("INV4", "P3", "GREEN BOWL", 2, "2011-01-04 10:00:00", 4.0, "C4", "UK"),
        ("INV4", "P4", "WHITE LANTERN", 1, "2011-01-04 10:00:00", 5.0, "C4", "UK"),
    ]
    tx_df = pd.DataFrame(
        tx_rows,
        columns=[
            "InvoiceNo",
            "StockCode",
            "Description",
            "Quantity",
            "InvoiceDate",
            "UnitPrice",
            "CustomerID",
            "Country",
        ],
    )
    tx_df["InvoiceDate"] = pd.to_datetime(tx_df["InvoiceDate"])
    tx_df["TotalAmount"] = tx_df["Quantity"] * tx_df["UnitPrice"]

    hybrid = HybridRecommender(n_svd_components=2, random_state=42).fit_from_transactions(tx_df)

    products_df = pd.DataFrame(
        [
            {"StockCode": "P1", "Description": "RED MUG", "avg_unit_price": 2.5, "total_quantity_sold": 3, "order_count": 2},
            {"StockCode": "P2", "Description": "BLUE MUG", "avg_unit_price": 2.5, "total_quantity_sold": 4, "order_count": 2},
            {"StockCode": "P3", "Description": "GREEN BOWL", "avg_unit_price": 4.0, "total_quantity_sold": 3, "order_count": 2},
            # P4 intentionally omits avg_unit_price/total_quantity_sold to test graceful handling
            {"StockCode": "P4", "Description": "WHITE LANTERN", "avg_unit_price": None, "total_quantity_sold": None, "order_count": 2},
        ]
    )
    customers_df = pd.DataFrame(
        [
            {"CustomerID": "C1", "country": "UK", "purchase_count": 1, "total_spend": 7.5},
            {"CustomerID": "C_COLD", "country": "UK", "purchase_count": 1, "total_spend": 10.0},
        ]
    )
    return hybrid, products_df, customers_df


def test_recommendations_page_imports_cleanly() -> None:
    page_path = PROJECT_ROOT / "pages" / "1_Recommendations.py"
    assert page_path.exists()
    spec = importlib.util.spec_from_file_location("rec_page", str(page_path))
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert hasattr(module, "main")


def test_missing_model_artifact_and_invalid_customer_id(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="Saved recommendation model not found"):
        load_hybrid_model(tmp_path / "missing_model.joblib")

    with pytest.raises(ValueError, match="non-empty Customer ID"):
        validate_customer_id("   ")
    with pytest.raises(ValueError, match="non-empty Customer ID"):
        validate_customer_id(None)


def test_customer_profile_and_all_model_options() -> None:
    hybrid, products_df, customers_df = _sample_hybrid_and_catalog()

    prof_existing = get_customer_profile("C1", customers_df, hybrid)
    assert prof_existing["status"] == "existing_limited"
    assert prof_existing["train_history_count"] == 2

    prof_cold_cat = get_customer_profile("C_COLD", customers_df, hybrid)
    assert prof_cold_cat["status"] == "cold_start_catalog"

    prof_unknown = get_customer_profile("UNKNOWN_999", customers_df, hybrid)
    assert prof_unknown["status"] == "cold_start_unknown"

    # Every supported model produces valid recommendations for existing customer C1 and excludes P1, P2
    for model_name in MODEL_OPTIONS:
        res = generate_recommendations(
            hybrid_model=hybrid,
            customer_id="C1",
            model_name=model_name,
            top_n=2,
            products_df=products_df,
        )
        recs = res["recommendations"]
        assert 1 <= len(recs) <= 2
        assert {"P1", "P2"}.isdisjoint({r["StockCode"] for r in recs})
        for r in recs:
            assert r["model_used"] == model_name
            assert r["StockCode"] in {"P3", "P4"}
            if r["StockCode"] == "P4":
                # Missing price/quantity must be omitted rather than fabricated
                assert "avg_unit_price" not in r
                assert "total_quantity_sold" not in r


def test_cold_start_fallback_and_impression_logging(tmp_path: Path) -> None:
    hybrid, products_df, _ = _sample_hybrid_and_catalog()

    # Unknown customer without seed -> popularity fallback
    res_pop = generate_recommendations(
        hybrid_model=hybrid,
        customer_id="BRAND_NEW",
        model_name="Hybrid",
        top_n=2,
        products_df=products_df,
    )
    assert res_pop["is_fallback"] is True
    assert "Popularity" in res_pop["recommendations"][0]["recommendation_reason"]

    # Unknown customer with seed P1 -> content similarity fallback (P2 is BLUE MUG)
    res_seed = generate_recommendations(
        hybrid_model=hybrid,
        customer_id="BRAND_NEW",
        model_name="Content-Based",
        top_n=2,
        seed_stock_code="P1",
        products_df=products_df,
    )
    assert res_seed["is_fallback"] is True
    assert res_seed["recommendations"][0]["StockCode"] == "P2"

    # Impression logging preserves is_synthetic=True and deduplicates per session
    db_file = tmp_path / "test_rec_events.db"
    init_db(db_file)
    count1 = log_recommendation_impressions(
        customer_id="BRAND_NEW",
        model_name="Hybrid",
        recommendations=res_pop["recommendations"],
        session_id="UI_REC_SESS_1",
        db_path=db_file,
    )
    assert count1 == len(res_pop["recommendations"])

    # Repeat click in same session -> 0 new rows logged
    count_dup = log_recommendation_impressions(
        customer_id="BRAND_NEW",
        model_name="Hybrid",
        recommendations=res_pop["recommendations"],
        session_id="UI_REC_SESS_1",
        db_path=db_file,
    )
    assert count_dup == 0

    # Separate session -> logs again
    count2 = log_recommendation_impressions(
        customer_id="BRAND_NEW",
        model_name="Hybrid",
        recommendations=res_pop["recommendations"],
        session_id="UI_REC_SESS_2",
        db_path=db_file,
    )
    assert count2 == len(res_pop["recommendations"])

    with get_connection(db_file) as conn:
        events = get_events(conn, customer_id="BRAND_NEW", event_type="impression", is_synthetic=True)
        assert len(events) == count1 + count2
        assert {e["session_id"] for e in events} == {"UI_REC_SESS_1", "UI_REC_SESS_2"}

    # Verify seed dropdown formats StockCode + Description while keeping StockCode key
    page_src = (PROJECT_ROOT / "pages" / "1_Recommendations.py").read_text(encoding="utf-8")
    assert "format_func=" in page_src
    assert "UNKNOWN PRODUCT" in page_src
