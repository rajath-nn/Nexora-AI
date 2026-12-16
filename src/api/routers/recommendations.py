"""Personalized Recommendations router."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Query, Request, status

from src.api.dependencies import get_db_path, get_resources
from src.api.schemas import RecommendationRequest
from src.ui.recommendations_service import (
    MODEL_OPTIONS,
    generate_recommendations,
    get_customer_profile,
    log_recommendation_impressions,
    validate_customer_id,
)
from src.utils.io import sanitize_json_value
from src.utils.product_images import enrich_products_with_images

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


@router.get("/customers")
def list_recommendation_options(
    request: Request,
    limit: int = Query(default=500, ge=1, le=5000),
) -> dict:
    """Return customer IDs, seed product choices, and supported model names."""
    resources = get_resources(request)
    if resources.customers_df is None or resources.products_df is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Customer or product catalog is not loaded.",
        )

    customers = resources.customers_df["CustomerID"].astype(str).head(limit).tolist()
    seed_products = []
    for row in resources.products_df[["StockCode", "Description"]].head(100).itertuples(index=False):
        code = str(row.StockCode)
        desc = str(row.Description).strip() if row.Description is not None else ""
        seed_products.append(
            {
                "stock_code": code,
                "description": desc or "UNKNOWN PRODUCT",
            }
        )

    return sanitize_json_value(
        {
            "customers": customers,
            "seed_products": seed_products,
            "models": list(MODEL_OPTIONS),
        }
    )


@router.get("")
def get_customer_recommendation_profile(
    request: Request,
    customer_id: str = Query(..., min_length=1, max_length=128),
) -> dict:
    """Return customer profile summary and recent historical interactions."""
    resources = get_resources(request)
    if (
        resources.customers_df is None
        or resources.products_df is None
        or resources.interactions_df is None
        or resources.hybrid_model is None
    ):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Recommendation engine resources are not loaded.",
        )

    try:
        cid = validate_customer_id(customer_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    profile = get_customer_profile(cid, resources.customers_df, resources.hybrid_model)
    cust_interactions = resources.interactions_df.loc[
        resources.interactions_df["CustomerID"].astype(str) == cid
    ]
    recent_purchases: list[dict] = []
    if not cust_interactions.empty:
        merged = cust_interactions.merge(
            resources.products_df[["StockCode", "Description", "avg_unit_price"]],
            on="StockCode",
            how="left",
        ).sort_values("purchase_frequency", ascending=False)
        recent_purchases = enrich_products_with_images(
            merged[
                ["StockCode", "Description", "purchase_frequency", "total_quantity", "total_spend"]
            ]
            .head(25)
            .to_dict(orient="records"),
            mapping=resources.product_image_mapping,
        )

    return sanitize_json_value(
        {
            "customer_id": profile["customer_id"],
            "in_catalog": profile["in_catalog"],
            "status": profile["status"],
            "status_label": profile["status_label"],
            "train_history_count": profile["train_history_count"],
            "catalog_summary": profile["catalog_summary"],
            "recent_purchases": recent_purchases,
        }
    )


@router.post("")
def create_recommendations(payload: RecommendationRequest, request: Request) -> dict:
    """Generate ranked recommendations and optionally log deduplicated demo impressions."""
    resources = get_resources(request)
    if resources.hybrid_model is None or resources.products_df is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Hybrid recommendation model or catalog is not loaded.",
        )

    if payload.seed_stock_code is not None:
        known_codes = set(resources.products_df["StockCode"].astype(str))
        if payload.seed_stock_code not in known_codes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown seed_stock_code: {payload.seed_stock_code!r}.",
            )

    try:
        result = generate_recommendations(
            hybrid_model=resources.hybrid_model,
            customer_id=payload.customer_id,
            model_name=payload.model_name,
            top_n=payload.top_n,
            seed_stock_code=payload.seed_stock_code,
            products_df=resources.products_df,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    logged_count = 0
    if payload.log_impressions and result["recommendations"]:
        session_id = (
            payload.session_id.strip()
            if isinstance(payload.session_id, str) and payload.session_id.strip()
            else f"API_REC_{uuid.uuid4().hex[:12]}"
        )
        logged_count = log_recommendation_impressions(
            customer_id=result["customer_id"],
            model_name=payload.model_name,
            recommendations=result["recommendations"],
            session_id=session_id,
            db_path=get_db_path(request),
        )

    enriched_recommendations = enrich_products_with_images(
        list(result.get("recommendations", [])),
        mapping=resources.product_image_mapping,
    )

    return sanitize_json_value(
        {
            **result,
            "recommendations": enriched_recommendations,
            "logged_impressions": logged_count,
        }
    )
