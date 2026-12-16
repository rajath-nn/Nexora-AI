"""Tests for Phase 3 recommendation algorithms, temporal split, and cold-start handling."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src.data.feature_engineering import (
    build_customer_product_interactions,
    build_product_features,
)
from src.models.recommenders import (
    ContentBasedRecommender,
    HybridRecommender,
    ItemCFRecommender,
    PopularityRecommender,
    SVDRecommender,
    chronological_train_test_split,
    validate_and_normalize_weights,
)


def _sample_transactions() -> pd.DataFrame:
    rows = [
        # Invoice 1 (C1)
        ("INV001", "P1", "RED RETROSPOT MUG", 2, "2011-01-01 10:00:00", 2.5, "C1", "UK"),
        ("INV001", "P2", "BLUE RETROSPOT MUG", 1, "2011-01-01 10:00:00", 2.5, "C1", "UK"),
        # Invoice 2 (C2)
        ("INV002", "P1", "RED RETROSPOT MUG", 1, "2011-01-02 10:00:00", 2.5, "C2", "UK"),
        ("INV002", "P2", "BLUE RETROSPOT MUG", 2, "2011-01-02 10:00:00", 2.5, "C2", "UK"),
        ("INV002", "P3", "GREEN CERAMIC BOWL", 1, "2011-01-02 10:00:00", 4.0, "C2", "UK"),
        # Invoice 3 (C3)
        ("INV003", "P2", "BLUE RETROSPOT MUG", 3, "2011-01-03 10:00:00", 2.5, "C3", "UK"),
        ("INV003", "P3", "GREEN CERAMIC BOWL", 2, "2011-01-03 10:00:00", 4.0, "C3", "UK"),
        ("INV003", "P4", "WOODEN HEART DECORATION", 1, "2011-01-03 10:00:00", 1.5, "C3", "UK"),
        # Invoice 4 (C4)
        ("INV004", "P3", "GREEN CERAMIC BOWL", 1, "2011-01-04 10:00:00", 4.0, "C4", "UK"),
        ("INV004", "P4", "WOODEN HEART DECORATION", 4, "2011-01-04 10:00:00", 1.5, "C4", "UK"),
        # Invoice 5 (C1 later in test period)
        ("INV005", "P3", "GREEN CERAMIC BOWL", 1, "2011-02-01 10:00:00", 4.0, "C1", "UK"),
        ("INV005", "P4", "WOODEN HEART DECORATION", 2, "2011-02-01 10:00:00", 1.5, "C1", "UK"),
        # Invoice 6 (C5 cold-start test customer)
        ("INV006", "P5", "SILVER CANDLE HOLDER", 1, "2011-02-05 10:00:00", 5.0, "C5", "UK"),
    ]
    df = pd.DataFrame(
        rows,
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
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
    df["TotalAmount"] = df["Quantity"] * df["UnitPrice"]
    return df


def test_chronological_split_preserves_invoice_integrity_and_no_leakage() -> None:
    df = _sample_transactions()
    train_df, test_df, info = chronological_train_test_split(df, train_ratio=0.70)

    train_invoices = set(train_df["InvoiceNo"])
    test_invoices = set(test_df["InvoiceNo"])
    assert train_invoices.isdisjoint(test_invoices)
    assert train_df["InvoiceDate"].max() <= test_df["InvoiceDate"].min()
    assert info["train_rows"] + info["test_rows"] == len(df)
    assert "P5" not in set(train_df["StockCode"])


def test_popularity_cf_svd_and_content_recommenders(tmp_path: Path) -> None:
    df = _sample_transactions()
    train_df, _, _ = chronological_train_test_split(df, train_ratio=0.70)
    products = build_product_features(train_df)
    interactions = build_customer_product_interactions(train_df)

    # Popularity
    pop = PopularityRecommender().fit(products)
    pop_recs = pop.recommend(n=2, exclude_items={"P2"})
    assert len(pop_recs) == 2
    assert "P2" not in {r["StockCode"] for r in pop_recs}

    # ItemCF
    cf = ItemCFRecommender().fit(interactions)
    cf_recs = cf.recommend("C1", n=3)
    assert all(r["StockCode"] not in {"P1", "P2"} for r in cf_recs)
    assert cf.recommend("UNKNOWN_USER", n=3) == []

    # TruncatedSVD
    svd = SVDRecommender(n_components=2, random_state=42).fit(interactions)
    assert svd.is_fitted
    recon = svd.reconstruction_error()
    assert recon is not None
    assert recon["svd_reconstruction_rmse"] >= 0.0
    svd_path = svd.save(tmp_path / "svd.joblib")
    loaded_svd = SVDRecommender.load(svd_path)
    assert loaded_svd.is_fitted

    # Content-based
    content = ContentBasedRecommender().fit(products)
    sim_p1 = content.recommend_similar_items("P1", n=2)
    assert sim_p1[0]["StockCode"] == "P2"  # both are RETROSPOT MUG
    assert content.recommend_similar_items("UNKNOWN_ITEM", n=2) == []


def test_hybrid_weights_cold_start_and_exclusion() -> None:
    norm = validate_and_normalize_weights({"cf": 5.0, "svd": 3.0, "content": 2.0})
    assert sum(norm.values()) == pytest.approx(1.0)
    assert norm["cf"] == pytest.approx(0.5)

    with pytest.raises(ValueError):
        validate_and_normalize_weights({"cf": -1.0, "svd": 0.5, "content": 0.5})
    with pytest.raises(ValueError):
        validate_and_normalize_weights({"cf": 0.0, "svd": 0.0, "content": 0.0})

    df = _sample_transactions()
    train_df, _, _ = chronological_train_test_split(df, train_ratio=0.70)
    hybrid = HybridRecommender().fit_from_transactions(train_df)

    # Known customer excludes already purchased P1, P2
    c1_recs = hybrid.recommend("C1", n=3)
    assert len(c1_recs) > 0
    assert {"P1", "P2"}.isdisjoint({r["StockCode"] for r in c1_recs})

    # Cold-start unknown customer falls back to popularity
    cold_recs = hybrid.recommend("BRAND_NEW_CUST", n=3)
    assert len(cold_recs) == 3
    assert all("Popularity" in r["recommendation_reason"] for r in cold_recs)

    # Cold-start with seed product falls back to content similarity
    seed_recs = hybrid.recommend("BRAND_NEW_CUST", n=2, seed_stock_code="P1")
    assert seed_recs[0]["StockCode"] == "P2"
    assert "Content similarity" in seed_recs[0]["recommendation_reason"]


def test_empty_and_tiny_dataset_safety() -> None:
    empty_products = pd.DataFrame(
        columns=["StockCode", "Description", "order_count", "unique_customers", "total_quantity_sold"]
    )
    empty_interactions = pd.DataFrame(columns=["CustomerID", "StockCode", "purchase_frequency"])

    assert PopularityRecommender().fit(empty_products).recommend(n=5) == []
    assert ItemCFRecommender().fit(empty_interactions).recommend("C1", n=5) == []
    assert SVDRecommender(n_components=5).fit(empty_interactions).is_fitted is False
    assert ContentBasedRecommender().fit(empty_products).recommend_similar_items("P1") == []
