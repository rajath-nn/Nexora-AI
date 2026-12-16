"""Feature engineering for products, customers, and customer-product interactions."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.config import PROCESSED_DATA_DIR


def _most_common_description(series: pd.Series) -> str:
    cleaned = series.dropna().astype(str).str.strip()
    if cleaned.empty:
        return "UNKNOWN PRODUCT"
    modes = cleaned.mode()
    return str(modes.iloc[0]) if not modes.empty else str(cleaned.iloc[0])


def build_product_features(df_clean: pd.DataFrame) -> pd.DataFrame:
    """Aggregate product-level features from cleaned transactions."""
    if df_clean.empty:
        return pd.DataFrame(
            columns=[
                "StockCode",
                "Description",
                "avg_unit_price",
                "min_unit_price",
                "max_unit_price",
                "total_quantity_sold",
                "total_revenue",
                "unique_customers",
                "order_count",
            ]
        )

    products = (
        df_clean.groupby("StockCode", as_index=False)
        .agg(
            Description=("Description", _most_common_description),
            avg_unit_price=("UnitPrice", "mean"),
            min_unit_price=("UnitPrice", "min"),
            max_unit_price=("UnitPrice", "max"),
            total_quantity_sold=("Quantity", "sum"),
            total_revenue=("TotalAmount", "sum"),
            unique_customers=("CustomerID", "nunique"),
            order_count=("InvoiceNo", "nunique"),
        )
        .sort_values("total_revenue", ascending=False)
        .reset_index(drop=True)
    )
    return products


def build_customer_features(
    df_clean: pd.DataFrame,
    reference_date: pd.Timestamp | None = None,
) -> pd.DataFrame:
    """Aggregate customer-level RFM and purchase features from cleaned transactions.

    Pass only training-period transactions when constructing features for temporal
    evaluation so future test-period purchases never leak into customer features.
    """
    if df_clean.empty:
        return pd.DataFrame(
            columns=[
                "CustomerID",
                "country",
                "purchase_count",
                "total_quantity",
                "total_spend",
                "avg_order_value",
                "distinct_products_purchased",
                "first_purchase_date",
                "last_purchase_date",
                "recency_days",
            ]
        )

    ref_ts = reference_date if reference_date is not None else df_clean["InvoiceDate"].max()

    customers = (
        df_clean.groupby("CustomerID", as_index=False)
        .agg(
            country=("Country", _most_common_description),
            purchase_count=("InvoiceNo", "nunique"),
            total_quantity=("Quantity", "sum"),
            total_spend=("TotalAmount", "sum"),
            distinct_products_purchased=("StockCode", "nunique"),
            first_purchase_date=("InvoiceDate", "min"),
            last_purchase_date=("InvoiceDate", "max"),
        )
    )
    customers["avg_order_value"] = customers["total_spend"] / customers["purchase_count"]
    customers["recency_days"] = (
        pd.to_datetime(ref_ts) - pd.to_datetime(customers["last_purchase_date"])
    ).dt.days.astype("int64")

    ordered_cols = [
        "CustomerID",
        "country",
        "purchase_count",
        "total_quantity",
        "total_spend",
        "avg_order_value",
        "distinct_products_purchased",
        "first_purchase_date",
        "last_purchase_date",
        "recency_days",
    ]
    return customers[ordered_cols].sort_values("total_spend", ascending=False).reset_index(drop=True)


def build_customer_product_interactions(df_clean: pd.DataFrame) -> pd.DataFrame:
    """Aggregate customer-product purchase frequency, quantity, and spend."""
    if df_clean.empty:
        return pd.DataFrame(
            columns=[
                "CustomerID",
                "StockCode",
                "purchase_frequency",
                "total_quantity",
                "total_spend",
                "last_purchase_date",
            ]
        )

    interactions = (
        df_clean.groupby(["CustomerID", "StockCode"], as_index=False)
        .agg(
            purchase_frequency=("InvoiceNo", "nunique"),
            total_quantity=("Quantity", "sum"),
            total_spend=("TotalAmount", "sum"),
            last_purchase_date=("InvoiceDate", "max"),
        )
        .sort_values(["CustomerID", "purchase_frequency", "total_quantity"], ascending=[True, False, False])
        .reset_index(drop=True)
    )
    return interactions


def build_all_feature_tables(
    df_clean: pd.DataFrame,
    output_dir: Path | str = PROCESSED_DATA_DIR,
) -> dict[str, pd.DataFrame]:
    """Build and persist cleaned transactions and feature tables as CSVs."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    products = build_product_features(df_clean)
    customers = build_customer_features(df_clean)
    interactions = build_customer_product_interactions(df_clean)

    df_clean.to_csv(out_path / "transactions_clean.csv", index=False)
    products.to_csv(out_path / "products.csv", index=False)
    customers.to_csv(out_path / "customers.csv", index=False)
    interactions.to_csv(out_path / "customer_product_interactions.csv", index=False)

    return {
        "transactions_clean": df_clean,
        "products": products,
        "customers": customers,
        "customer_product_interactions": interactions,
    }
