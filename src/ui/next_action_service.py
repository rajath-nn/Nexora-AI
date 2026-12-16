"""Backend integration helpers for the Next-Best-Action Streamlit page (Phase 6.2.2)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from src.config import MODELS_DIR, PROCESSED_DATA_DIR
from src.models.next_action import (
    NEXT_ACTION_FEATURES,
    load_next_action_model,
    predict_next_action,
)

SCENARIO_PRESETS: dict[str, dict[str, float | int]] = {
    "Browsing Session": {
        "step_index": 3,
        "view_count": 3,
        "cart_count": 0,
        "previous_purchase_count": 1,
        "dwell_seconds": 45.0,
        "cart_size": 0,
        "price_ratio": 1.2,
        "session_duration": 135.0,
    },
    "High-Cart-Intent Session": {
        "step_index": 4,
        "view_count": 4,
        "cart_count": 2,
        "previous_purchase_count": 5,
        "dwell_seconds": 120.0,
        "cart_size": 2,
        "price_ratio": 0.75,
        "session_duration": 360.0,
    },
    "Returning Customer": {
        "step_index": 2,
        "view_count": 2,
        "cart_count": 1,
        "previous_purchase_count": 8,
        "dwell_seconds": 85.0,
        "cart_size": 1,
        "price_ratio": 0.65,
        "session_duration": 150.0,
    },
    "Short Session": {
        "step_index": 1,
        "view_count": 1,
        "cart_count": 0,
        "previous_purchase_count": 1,
        "dwell_seconds": 15.0,
        "cart_size": 0,
        "price_ratio": 3.0,
        "session_duration": 15.0,
    },
}


def load_nba_model(
    model_path: Path | str = MODELS_DIR / "next_action_rf.joblib",
) -> dict[str, Any]:
    """Load the persisted RandomForest next-action model bundle safely."""
    path = Path(model_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Saved Next-Best-Action model not found at '{path}'. "
            "Run `python -m src.models.next_action` to train and save the model."
        )
    try:
        bundle = load_next_action_model(path)
    except Exception as exc:
        raise RuntimeError(f"Failed to load Next-Best-Action model from '{path}': {exc}") from exc

    if not isinstance(bundle, dict) or "pipeline" not in bundle or "classes" not in bundle:
        raise RuntimeError(
            f"Model artifact at '{path}' is invalid or missing required keys ('pipeline', 'classes')."
        )
    return bundle


def load_nba_evaluation_summary(
    eval_path: Path | str = PROCESSED_DATA_DIR / "next_action_evaluation.json",
) -> dict[str, Any] | None:
    """Load offline Next-Best-Action evaluation metrics and compute majority baseline."""
    path = Path(eval_path)
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8") as fh:
        report = json.load(fh)

    test_dist = report.get("split_info", {}).get("class_distribution_test", {})
    total_test = sum(test_dist.values()) if test_dist else 0
    majority_baseline = (max(test_dist.values()) / total_test) if total_test > 0 else None

    return {
        "metrics": report.get("metrics", {}),
        "split_info": report.get("split_info", {}),
        "model_config": report.get("model_config", {}),
        "majority_baseline": majority_baseline,
        "note": report.get("note", ""),
    }


def run_nba_prediction(
    features: dict[str, Any],
    model_bundle: dict[str, Any],
) -> dict[str, Any]:
    """Validate session features, run RandomForest inference, and format probability table."""
    filtered_features = {k: features[k] for k in NEXT_ACTION_FEATURES if k in features}
    result = predict_next_action(filtered_features, model_bundle=model_bundle)

    probs = result.get("probabilities", {})
    prob_rows = [
        {"action": action, "probability": float(prob)}
        for action, prob in sorted(probs.items(), key=lambda x: x[1], reverse=True)
    ]
    prob_df = pd.DataFrame(prob_rows, columns=["action", "probability"])

    return {
        **result,
        "probabilities_df": prob_df,
        "input_features": filtered_features,
    }
