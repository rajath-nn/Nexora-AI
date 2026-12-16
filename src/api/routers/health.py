"""Health check router."""

from __future__ import annotations

from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse

from src.api.dependencies import check_db_health, get_db_path, get_resources
from src.api.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(request: Request) -> JSONResponse:
    """Report SQLite connectivity, loaded models, and processed datasets."""
    resources = get_resources(request)
    db_path = get_db_path(request)
    errors = dict(resources.load_errors)

    db_ok = False
    try:
        db_ok = check_db_health(db_path)
    except Exception as exc:
        errors["database"] = str(exc)

    models_loaded = {
        "hybrid_model": resources.hybrid_model is not None,
        "nba_model": resources.nba_model is not None,
    }
    datasets_loaded = {
        "transactions_df": resources.transactions_df is not None,
        "products_df": resources.products_df is not None,
        "customers_df": resources.customers_df is not None,
        "interactions_df": resources.interactions_df is not None,
    }

    all_ok = db_ok and all(models_loaded.values()) and all(datasets_loaded.values())
    payload = HealthResponse(
        status="ok" if all_ok else "degraded",
        db_ok=db_ok,
        models_loaded=models_loaded,
        datasets_loaded=datasets_loaded,
        errors=errors,
    )
    http_status = status.HTTP_200_OK if all_ok else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(status_code=http_status, content=payload.model_dump())
