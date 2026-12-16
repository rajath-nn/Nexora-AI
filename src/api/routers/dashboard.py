"""Executive Dashboard summary and analytics router."""

from __future__ import annotations

import pandas as pd
from fastapi import APIRouter, HTTPException, Request, status

from src.api.dependencies import get_resources
from src.config import PROCESSED_DATA_DIR
from src.utils.io import load_json_file, sanitize_json_value
from src.utils.product_images import enrich_products_with_images

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


def _require_dashboard_data(request: Request):
    resources = get_resources(request)
    if (
        resources.transactions_df is None
        or resources.products_df is None
        or resources.customers_df is None
    ):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Processed UCI datasets are not loaded.",
        )
    return resources.transactions_df, resources.products_df, resources.customers_df


@router.get("/summary")
def get_dashboard_summary(request: Request) -> dict:
    """Return executive KPI counts and top offline recommendation benchmark."""
    transactions_df, products_df, customers_df = _require_dashboard_data(request)
    try:
        eval_report = load_json_file(PROCESSED_DATA_DIR / "recommendation_evaluation_report.json")
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    eval_results = eval_report.get("results", [])
    eval_cfg = eval_report.get("evaluation_config", {})
    split_info = eval_report.get("split_info", {})
    best_model = (
        max(eval_results, key=lambda r: r.get("ndcg_at_k", 0.0))
        if eval_results
        else None
    )

    return sanitize_json_value(
        {
            "customer_count": int(len(customers_df)),
            "product_count": int(len(products_df)),
            "transaction_count": int(len(transactions_df)),
            "invoice_count": int(transactions_df["InvoiceNo"].nunique()),
            "date_range": {
                "train_date_min": str(split_info.get("train_date_min", ""))[:10],
                "test_date_max": str(split_info.get("test_date_max", ""))[:10],
            },
            "evaluated_customers": int(eval_cfg.get("evaluated_customers", 0)),
            "best_model": best_model,
        }
    )


@router.get("/analytics")
def get_dashboard_analytics(request: Request) -> dict:
    """Return monthly trends, top products, top countries, and model comparisons."""
    transactions_df, products_df, customers_df = _require_dashboard_data(request)
    try:
        eval_report = load_json_file(PROCESSED_DATA_DIR / "recommendation_evaluation_report.json")
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    monthly = (
        transactions_df.assign(
            Month=pd.to_datetime(transactions_df["InvoiceDate"]).dt.to_period("M").dt.to_timestamp()
        )
        .groupby("Month", as_index=False)
        .agg(Transactions=("InvoiceNo", "count"), Invoices=("InvoiceNo", "nunique"))
        .sort_values("Month")
    )
    monthly_records = [
        {
            "month": row["Month"].strftime("%Y-%m-%d"),
            "transactions": int(row["Transactions"]),
            "invoices": int(row["Invoices"]),
        }
        for _, row in monthly.iterrows()
    ]

    top_products_df = products_df.nlargest(10, "total_quantity_sold").copy()
    top_products = enrich_products_with_images(
        top_products_df[["StockCode", "Description", "total_quantity_sold"]].to_dict(
            orient="records"
        ),
        mapping=get_resources(request).product_image_mapping,
    )

    country_counts = (
        customers_df["country"]
        .value_counts()
        .head(10)
        .rename_axis("country")
        .reset_index(name="customers")
        .to_dict(orient="records")
        if "country" in customers_df.columns
        else []
    )

    return sanitize_json_value(
        {
            "monthly_transactions": monthly_records,
            "top_products": top_products,
            "top_countries": country_counts,
            "model_comparison": eval_report.get("results", []),
        }
    )
