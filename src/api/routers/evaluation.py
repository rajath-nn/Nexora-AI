"""Model Evaluation & Diagnostics router."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from src.ui.model_evaluation_service import load_nba_evaluation, load_rec_evaluation
from src.utils.io import sanitize_json_value

router = APIRouter(prefix="/evaluation", tags=["evaluation"])


@router.get("/recommendations")
def get_recommendation_evaluation() -> dict:
    """Return offline chronological recommendation evaluation (Real UCI only)."""
    try:
        report = load_rec_evaluation()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc

    results_df = report.pop("results_df")
    report["results"] = results_df.to_dict(orient="records")
    return sanitize_json_value(report)


@router.get("/next-action")
def get_next_action_evaluation() -> dict:
    """Return offline Next-Best-Action classification evaluation (Synthetic sessions only)."""
    try:
        report = load_nba_evaluation()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc

    per_class_df = report.pop("per_class_df")
    cm_df = report.pop("confusion_matrix_df")
    report["per_class_metrics"] = per_class_df.to_dict(orient="records")
    report["confusion_matrix"] = {
        "labels": list(cm_df.index),
        "matrix": cm_df.values.tolist(),
    }
    return sanitize_json_value(report)
