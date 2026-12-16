"""Tests for Phase 2 data ingestion, cleaning, feature engineering, and synthetic sessions."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src.data.cleaner import clean_retail_data, validate_required_columns
from src.data.feature_engineering import (
    build_all_feature_tables,
    build_customer_features,
    build_customer_product_interactions,
    build_product_features,
)
from src.data.loader import load_raw_retail_data, run_data_pipeline
from src.data.synthetic_sessions import SYNTHETIC_ACTIONS, generate_synthetic_sessions


def _sample_raw_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            # Valid row 1
            {
                "InvoiceNo": "536365",
                "StockCode": "85123A",
                "Description": "WHITE HANGING HEART T-LIGHT HOLDER",
                "Quantity": 6,
                "InvoiceDate": "2010-12-01 08:26:00",
                "UnitPrice": 2.55,
                "CustomerID": 17850.0,
                "Country": "United Kingdom",
            },
            # Exact duplicate of row 1 -> removed_duplicates = 1
            {
                "InvoiceNo": "536365",
                "StockCode": "85123A",
                "Description": "WHITE HANGING HEART T-LIGHT HOLDER",
                "Quantity": 6,
                "InvoiceDate": "2010-12-01 08:26:00",
                "UnitPrice": 2.55,
                "CustomerID": 17850.0,
                "Country": "United Kingdom",
            },
            # Valid row 2 (missing description -> filled safely)
            {
                "InvoiceNo": "536366",
                "StockCode": "71053",
                "Description": None,
                "Quantity": 2,
                "InvoiceDate": "2010-12-02 09:00:00",
                "UnitPrice": 3.39,
                "CustomerID": 17850.0,
                "Country": "United Kingdom",
            },
            # Valid row 3 (different customer)
            {
                "InvoiceNo": "536367",
                "StockCode": "85123A",
                "Description": "WHITE HANGING HEART T-LIGHT HOLDER",
                "Quantity": 4,
                "InvoiceDate": "2010-12-03 10:15:00",
                "UnitPrice": 2.55,
                "CustomerID": 13047.0,
                "Country": "France",
            },
            # Missing CustomerID -> removed_missing_customer_id = 1
            {
                "InvoiceNo": "536368",
                "StockCode": "84879",
                "Description": "ASSORTED COLOUR BIRD ORNAMENT",
                "Quantity": 8,
                "InvoiceDate": "2010-12-03 11:00:00",
                "UnitPrice": 1.69,
                "CustomerID": None,
                "Country": "United Kingdom",
            },
            # Cancellation invoice -> removed_cancellation_invoices = 1
            {
                "InvoiceNo": "C536369",
                "StockCode": "85123A",
                "Description": "WHITE HANGING HEART T-LIGHT HOLDER",
                "Quantity": -1,
                "InvoiceDate": "2010-12-03 12:00:00",
                "UnitPrice": 2.55,
                "CustomerID": 17850.0,
                "Country": "United Kingdom",
            },
            # Invalid quantity (<= 0) -> removed_invalid_quantity = 1
            {
                "InvoiceNo": "536370",
                "StockCode": "84879",
                "Description": "ASSORTED COLOUR BIRD ORNAMENT",
                "Quantity": 0,
                "InvoiceDate": "2010-12-03 12:30:00",
                "UnitPrice": 1.69,
                "CustomerID": 13047.0,
                "Country": "France",
            },
            # Invalid unit price (<= 0) -> removed_invalid_unit_price = 1
            {
                "InvoiceNo": "536371",
                "StockCode": "84879",
                "Description": "ASSORTED COLOUR BIRD ORNAMENT",
                "Quantity": 3,
                "InvoiceDate": "2010-12-03 13:00:00",
                "UnitPrice": 0.0,
                "CustomerID": 13047.0,
                "Country": "France",
            },
        ]
    )


def test_required_column_validation() -> None:
    df = pd.DataFrame({"InvoiceNo": ["536365"], "StockCode": ["85123A"]})
    with pytest.raises(ValueError, match="Missing required columns"):
        validate_required_columns(df)


def test_missing_dataset_file_error(tmp_path: Path) -> None:
    missing_file = tmp_path / "does_not_exist.xlsx"
    with pytest.raises(FileNotFoundError):
        load_raw_retail_data(missing_file)


def test_clean_retail_data_filters_and_report_no_double_counting() -> None:
    raw = _sample_raw_df()
    clean, report = clean_retail_data(raw)

    assert report["original_rows"] == 8
    assert report["removed_missing_customer_id"] == 1
    assert report["removed_cancellation_invoices"] == 1
    assert report["removed_invalid_quantity"] == 1
    assert report["removed_invalid_unit_price"] == 1
    assert report["removed_invalid_invoice_date"] == 0
    assert report["removed_duplicates"] == 1
    assert report["total_removed"] == 5
    assert report["final_rows"] == 3
    assert report["original_rows"] - report["total_removed"] == report["final_rows"]

    assert report["missing_descriptions_filled"] == 1
    assert report["unique_customers"] == 2
    assert report["unique_products"] == 2
    assert report["unique_invoices"] == 3

    assert pd.api.types.is_datetime64_any_dtype(clean["InvoiceDate"])
    assert (clean["Quantity"] > 0).all()
    assert (clean["UnitPrice"] > 0).all()
    assert "UNKNOWN PRODUCT" in set(clean["Description"])
    assert set(clean["CustomerID"]) == {"17850", "13047"}


def test_feature_engineering_aggregations() -> None:
    clean, _ = clean_retail_data(_sample_raw_df())

    products = build_product_features(clean)
    assert set(products["StockCode"]) == {"85123A", "71053"}
    row_85123a = products.loc[products["StockCode"] == "85123A"].iloc[0]
    assert row_85123a["total_quantity_sold"] == 10
    assert row_85123a["unique_customers"] == 2
    assert row_85123a["order_count"] == 2
    assert row_85123a["avg_unit_price"] == pytest.approx(2.55)

    customers = build_customer_features(clean)
    assert set(customers["CustomerID"]) == {"17850", "13047"}
    c_17850 = customers.loc[customers["CustomerID"] == "17850"].iloc[0]
    assert c_17850["purchase_count"] == 2
    assert c_17850["total_quantity"] == 8
    assert c_17850["distinct_products_purchased"] == 2
    assert c_17850["total_spend"] == pytest.approx(6 * 2.55 + 2 * 3.39)

    interactions = build_customer_product_interactions(clean)
    assert len(interactions) == 3
    inter_row = interactions.loc[
        (interactions["CustomerID"] == "17850") & (interactions["StockCode"] == "85123A")
    ].iloc[0]
    assert inter_row["purchase_frequency"] == 1
    assert inter_row["total_quantity"] == 6


def test_synthetic_sessions_schema_labels_and_reproducibility() -> None:
    clean, _ = clean_retail_data(_sample_raw_df())
    products = build_product_features(clean)
    customers = build_customer_features(clean)

    s1 = generate_synthetic_sessions(products, customers, n_sessions=25, seed=42)
    s2 = generate_synthetic_sessions(products, customers, n_sessions=25, seed=42)

    expected_cols = {
        "session_id",
        "customer_id",
        "stock_code",
        "step_index",
        "view_count",
        "cart_count",
        "previous_purchase_count",
        "dwell_seconds",
        "cart_size",
        "price_ratio",
        "session_duration",
        "next_action",
        "is_synthetic",
    }
    assert expected_cols.issubset(set(s1.columns))
    assert (s1["is_synthetic"] == True).all()  # noqa: E712
    assert s1["customer_id"].astype(str).str.startswith("SYN_CUST_").all()
    real_customer_ids = set(customers["CustomerID"].astype(str))
    assert set(s1["customer_id"].astype(str)).isdisjoint(real_customer_ids)
    assert set(s1["next_action"]).issubset(set(SYNTHETIC_ACTIONS))
    pd.testing.assert_frame_equal(s1, s2)


def test_idempotent_pipeline_run_with_excel(tmp_path: Path) -> None:
    raw_xlsx = tmp_path / "Online Retail.xlsx"
    _sample_raw_df().to_excel(raw_xlsx, index=False, engine="openpyxl")
    out_dir = tmp_path / "processed"

    res1 = run_data_pipeline(raw_file=raw_xlsx, processed_dir=out_dir, n_synthetic_sessions=20, seed=42)
    res2 = run_data_pipeline(raw_file=raw_xlsx, processed_dir=out_dir, n_synthetic_sessions=20, seed=42)

    assert res1["row_counts"] == res2["row_counts"]
    assert (out_dir / "transactions_clean.csv").exists()
    assert (out_dir / "products.csv").exists()
    assert (out_dir / "customers.csv").exists()
    assert (out_dir / "customer_product_interactions.csv").exists()
    assert (out_dir / "synthetic_sessions.csv").exists()
    assert (out_dir / "cleaning_report.json").exists()

    saved_clean = pd.read_csv(out_dir / "transactions_clean.csv")
    assert len(saved_clean) == 3
