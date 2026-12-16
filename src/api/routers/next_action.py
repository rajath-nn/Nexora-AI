"""Next-Best-Action prediction router."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, status

from src.api.dependencies import get_resources
from src.api.schemas import NextActionPredictRequest
from src.ui.next_action_service import (
    SCENARIO_PRESETS,
    load_nba_evaluation_summary,
    run_nba_prediction,
)
from src.utils.io import sanitize_json_value

router = APIRouter(prefix="/next-action", tags=["next-action"])


@router.get("/presets")
def get_next_action_presets() -> dict:
    """Return scenario presets and offline synthetic evaluation summary."""
    return sanitize_json_value(
        {
            "presets": SCENARIO_PRESETS,
            "evaluation_summary": load_nba_evaluation_summary(),
        }
    )


@router.post("/predict")
def predict_next_best_action(payload: NextActionPredictRequest, request: Request) -> dict:
    """Run RandomForest next-action prediction on validated session features."""
    resources = get_resources(request)
    if resources.nba_model is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Next-Best-Action model is not loaded.",
        )

    try:
        prediction = run_nba_prediction(payload.model_dump(), model_bundle=resources.nba_model)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    prob_df = prediction.pop("probabilities_df")
    prediction["probabilities_ranked"] = prob_df.to_dict(orient="records")
    return sanitize_json_value(prediction)
