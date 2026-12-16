"""A/B Testing & Experimentation router with strict demo-safety guards."""

from __future__ import annotations

import os
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Request, status

from src.api.dependencies import get_db_path
from src.api.schemas import (
    ExperimentAssignRequest,
    ExperimentCreateRequest,
    ExperimentEventRequest,
)
from src.ui.ab_testing_service import (
    assign_variant_for_customer,
    create_new_experiment,
    get_experiment_metrics,
    get_overview_stats,
    list_experiments,
    log_demo_ab_event,
)
from src.utils.io import sanitize_json_value

router = APIRouter(prefix="/experiments", tags=["experiments"])


def _allow_forced_variant() -> bool:
    return os.getenv("NEXORA_ALLOW_FORCED_VARIANT", "false").strip().lower() in {
        "1",
        "true",
        "yes",
    }


@router.get("")
def get_experiments_overview(request: Request) -> dict:
    """Return SQLite overview KPIs and all stored experiments."""
    db_path = get_db_path(request)
    overview = get_overview_stats(db_path=db_path)
    experiments = list_experiments(db_path=db_path)
    return sanitize_json_value(
        {
            "overview": overview,
            "experiments": experiments,
            "forced_variant_enabled": _allow_forced_variant(),
        }
    )


@router.post("", status_code=status.HTTP_201_CREATED)
def create_experiment_endpoint(payload: ExperimentCreateRequest, request: Request) -> dict:
    """Create a new active A/B experiment."""
    db_path = get_db_path(request)
    try:
        created = create_new_experiment(
            experiment_name=payload.experiment_name,
            description=payload.description,
            variants=payload.variants,
            db_path=db_path,
        )
    except ValueError as exc:
        msg = str(exc)
        code = status.HTTP_409_CONFLICT if "already exists" in msg.lower() else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=code, detail=msg) from exc

    return sanitize_json_value(created)


@router.post("/assign")
def assign_experiment_variant(payload: ExperimentAssignRequest, request: Request) -> dict:
    """Assign or retrieve a customer's sticky variant using SHA-256 bucketing."""
    if payload.forced_variant is not None and not _allow_forced_variant():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forced variant assignment is disabled unless NEXORA_ALLOW_FORCED_VARIANT=true.",
        )

    db_path = get_db_path(request)
    try:
        assignment = assign_variant_for_customer(
            experiment_name=payload.experiment_name,
            customer_id=payload.customer_id,
            forced_variant=payload.forced_variant,
            db_path=db_path,
        )
    except ValueError as exc:
        msg = str(exc)
        code = status.HTTP_404_NOT_FOUND if "does not exist" in msg.lower() else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=code, detail=msg) from exc

    return sanitize_json_value(assignment)


@router.post("/events", status_code=status.HTTP_201_CREATED)
def log_experiment_event(payload: ExperimentEventRequest, request: Request) -> dict:
    """Log a synthetic demo A/B funnel event (real is_synthetic=False events are blocked)."""
    if not payload.is_synthetic:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Unauthenticated demo API requests cannot create real (is_synthetic=False) event records.",
        )

    if payload.event_type != "purchase" and payload.revenue > 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Client-submitted revenue is only accepted for 'purchase' events.",
        )

    db_path = get_db_path(request)
    try:
        logged = log_demo_ab_event(
            experiment_name=payload.experiment_name,
            customer_id=payload.customer_id,
            event_type=payload.event_type,
            is_synthetic=True,
            session_id=payload.session_id,
            stock_code=payload.stock_code,
            revenue=float(payload.revenue) if payload.event_type == "purchase" else 0.0,
            db_path=db_path,
        )
    except ValueError as exc:
        msg = str(exc)
        code = status.HTTP_404_NOT_FOUND if "does not exist" in msg.lower() else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=code, detail=msg) from exc

    return sanitize_json_value(
        {
            **logged,
            "revenue_label": "unverified_demo_revenue",
        }
    )


@router.get("/{experiment_name}/results")
def get_experiment_results(
    experiment_name: str,
    request: Request,
    is_synthetic: Literal["true", "false", "all"] = Query(default="all"),
) -> dict:
    """Compute variant funnel metrics and z-test comparison for an experiment."""
    scope_map: dict[str, bool | None] = {
        "true": True,
        "false": False,
        "all": None,
    }
    scope_flag = scope_map[is_synthetic]
    db_path = get_db_path(request)

    try:
        metrics_res = get_experiment_metrics(
            experiment_name=experiment_name,
            is_synthetic=scope_flag,
            db_path=db_path,
        )
    except ValueError as exc:
        msg = str(exc)
        code = status.HTTP_404_NOT_FOUND if "not found" in msg.lower() or "does not exist" in msg.lower() else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=code, detail=msg) from exc

    variants_df = metrics_res.pop("variants_df")
    funnel_df = metrics_res.pop("funnel_df")
    return sanitize_json_value(
        {
            **metrics_res,
            "variants_table": variants_df.to_dict(orient="records"),
            "funnel": funnel_df.to_dict(orient="records"),
        }
    )
