"""Backend integration helpers for the Recommendations Streamlit page (Phase 6.2.1)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from src.config import DB_PATH, MODELS_DIR, PROCESSED_DATA_DIR
from src.db.database import init_db, managed_connection
from src.db.repository import log_event
from src.models.recommenders import HybridRecommender
from src.utils.io import load_csv_file

MODEL_OPTIONS: tuple[str, ...] = (
    "Hybrid",
    "Item-Based Collaborative Filtering",
    "TruncatedSVD",
    "Content-Based",
    "Popularity Baseline",
)


def load_hybrid_model(
    model_path: Path | str = MODELS_DIR / "hybrid_recommender.joblib",
) -> HybridRecommender:
    """Load the persisted HybridRecommender artifact using Joblib."""
    path = Path(model_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Saved recommendation model not found at '{path}'. "
            "Run `python -m src.models.evaluation` to generate model artifacts."
        )
    return HybridRecommender.load(path)


def load_interactions_data(
    path: Path | str = PROCESSED_DATA_DIR / "customer_product_interactions.csv",
) -> pd.DataFrame:
    """Load customer-product interaction history CSV with string IDs."""
    return load_csv_file(
        path,
        dtype={"CustomerID": str, "StockCode": str},
        parse_dates=["last_purchase_date"],
    )


def validate_customer_id(customer_id: str | None) -> str:
    """Validate and normalize a user-supplied customer ID."""
    if customer_id is None or not isinstance(customer_id, str) or not customer_id.strip():
        raise ValueError("Please select or enter a non-empty Customer ID.")
    return customer_id.strip()


def get_customer_profile(
    customer_id: str,
    customers_df: pd.DataFrame,
    hybrid_model: HybridRecommender,
) -> dict[str, Any]:
    """Inspect customer catalog status and training-history availability."""
    cid = customer_id.strip()
    in_catalog = False
    catalog_row: dict[str, Any] = {}
    if not customers_df.empty and "CustomerID" in customers_df.columns:
        matches = customers_df.loc[customers_df["CustomerID"].astype(str) == cid]
        if not matches.empty:
            in_catalog = True
            catalog_row = matches.iloc[0].to_dict()

    train_history = hybrid_model.customer_history.get(cid, set())
    history_count = len(train_history)

    if history_count >= 4:
        status = "existing_rich"
        status_label = f"Existing Customer ({history_count} training products)"
    elif history_count >= 1:
        status = "existing_limited"
        status_label = f"Limited History Customer ({history_count} training product{'s' if history_count > 1 else ''})"
    elif in_catalog:
        status = "cold_start_catalog"
        status_label = "Cold-Start Customer (in catalog, 0 training-period purchases)"
    else:
        status = "cold_start_unknown"
        status_label = "Unknown / New Customer (Cold-Start)"

    return {
        "customer_id": cid,
        "in_catalog": in_catalog,
        "status": status,
        "status_label": status_label,
        "train_history_count": history_count,
        "train_purchased_items": train_history,
        "catalog_summary": catalog_row,
    }


def generate_recommendations(
    hybrid_model: HybridRecommender,
    customer_id: str,
    model_name: str,
    top_n: int = 10,
    seed_stock_code: str | None = None,
    products_df: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Dispatch recommendation generation to the selected backend model and enrich with catalog facts."""
    cid = validate_customer_id(customer_id)
    if model_name not in MODEL_OPTIONS:
        raise ValueError(f"Unsupported model selection: {model_name!r}. Choose from {MODEL_OPTIONS}.")
    if isinstance(top_n, bool) or not isinstance(top_n, int) or top_n <= 0:
        raise ValueError(f"top_n must be a positive integer, got {top_n!r}.")

    purchased = hybrid_model.customer_history.get(cid, set())
    desc_map = hybrid_model.product_descriptions
    is_fallback = False

    if model_name == "Hybrid":
        recs = hybrid_model.recommend(
            cid,
            n=top_n,
            exclude_items=purchased,
            seed_stock_code=seed_stock_code,
        )
        is_fallback = any(
            "fallback" in str(r.get("recommendation_reason", "")).lower() for r in recs
        )

    elif model_name == "Item-Based Collaborative Filtering":
        recs = hybrid_model.item_cf.recommend(
            cid,
            n=top_n,
            exclude_items=purchased,
            product_descriptions=desc_map,
        )
        if not recs:
            recs = hybrid_model.popularity.recommend(n=top_n, exclude_items=purchased)
            for r in recs:
                r["recommendation_reason"] = "Cold-start fallback: Popularity (no CF history)"
            is_fallback = True

    elif model_name == "TruncatedSVD":
        recs = hybrid_model.svd.recommend(
            cid,
            n=top_n,
            exclude_items=purchased,
            product_descriptions=desc_map,
        )
        if not recs:
            recs = hybrid_model.popularity.recommend(n=top_n, exclude_items=purchased)
            for r in recs:
                r["recommendation_reason"] = "Cold-start fallback: Popularity (no SVD history)"
            is_fallback = True

    elif model_name == "Content-Based":
        if purchased:
            recs = hybrid_model.content.recommend_for_customer(
                purchased, n=top_n, exclude_items=purchased
            )
        elif seed_stock_code and seed_stock_code in hybrid_model.content.item_to_idx:
            recs = hybrid_model.content.recommend_similar_items(
                seed_stock_code, n=top_n, exclude_items=purchased
            )
            for r in recs:
                r["recommendation_reason"] = (
                    f"Cold-start fallback: Content similarity to {seed_stock_code}"
                )
            is_fallback = True
        else:
            recs = []

        if not recs:
            recs = hybrid_model.popularity.recommend(n=top_n, exclude_items=purchased)
            for r in recs:
                r["recommendation_reason"] = "Cold-start fallback: Popularity (no content seed)"
            is_fallback = True

    else:  # Popularity Baseline
        recs = hybrid_model.popularity.recommend(n=top_n, exclude_items=purchased)
        for r in recs:
            r["recommendation_reason"] = "Popularity baseline (non-personalized)"
        is_fallback = True

    # Enrich with real catalog fields from products.csv if provided (never invent missing fields)
    catalog_lookup: dict[str, dict[str, Any]] = {}
    if products_df is not None and not products_df.empty and "StockCode" in products_df.columns:
        for row in products_df.itertuples(index=False):
            catalog_lookup[str(row.StockCode)] = row._asdict()

    enriched: list[dict[str, Any]] = []
    for rank, item in enumerate(recs, start=1):
        code = str(item.get("StockCode", ""))
        cat = catalog_lookup.get(code, {})
        record: dict[str, Any] = {
            "rank": rank,
            "StockCode": code,
            "Description": cat.get("Description") or item.get("Description") or "UNKNOWN PRODUCT",
            "model_used": model_name,
            "recommendation_reason": item.get("recommendation_reason", model_name),
        }
        if "recommendation_score" in item and item["recommendation_score"] is not None:
            record["recommendation_score"] = float(item["recommendation_score"])
        if "avg_unit_price" in cat and pd.notna(cat["avg_unit_price"]):
            record["avg_unit_price"] = float(cat["avg_unit_price"])
        if "total_quantity_sold" in cat and pd.notna(cat["total_quantity_sold"]):
            record["total_quantity_sold"] = int(cat["total_quantity_sold"])
        if "order_count" in cat and pd.notna(cat["order_count"]):
            record["order_count"] = int(cat["order_count"])
        enriched.append(record)

    return {
        "customer_id": cid,
        "model_used": model_name,
        "is_fallback": is_fallback,
        "excluded_purchased_count": len(purchased),
        "recommendations": enriched,
    }


def log_recommendation_impressions(
    customer_id: str,
    model_name: str,
    recommendations: list[dict[str, Any]],
    session_id: str | None = None,
    db_path: Path | str = DB_PATH,
) -> int:
    """Log UI-displayed recommendation impressions into SQLite, deduplicated per session."""
    if not recommendations:
        return 0
    clean_session = (
        session_id.strip()
        if isinstance(session_id, str) and session_id.strip()
        else "REC_UI_DEFAULT"
    )
    init_db(db_path)
    logged = 0
    with managed_connection(db_path) as conn:
        for item in recommendations:
            code = str(item["StockCode"])
            already_logged = conn.execute(
                """
                SELECT 1 FROM events
                WHERE customer_id = ? AND session_id = ? AND stock_code = ?
                  AND event_type = 'impression' AND is_synthetic = 1
                LIMIT 1
                """,
                (customer_id, clean_session, code),
            ).fetchone()
            if already_logged is not None:
                continue

            log_event(
                conn,
                customer_id=customer_id,
                event_type="impression",
                is_synthetic=True,
                session_id=clean_session,
                stock_code=code,
                metadata={
                    "source": "streamlit_recommendations_ui",
                    "model": model_name,
                    "rank": item.get("rank"),
                },
            )
            logged += 1
    return logged
