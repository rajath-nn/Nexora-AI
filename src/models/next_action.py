"""Next-Best-Action RandomForestClassifier trained exclusively on synthetic sessions.

IMPORTANT:
The UCI Online Retail dataset contains completed purchases only. This module
trains and evaluates exclusively on `synthetic_sessions.csv` (`is_synthetic=True`).
Reported classification metrics reflect simulated session behavior and must not
be presented as observed real-world browsing performance.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src.config import MODELS_DIR, PROCESSED_DATA_DIR, RANDOM_SEED, set_global_seed
from src.data.synthetic_sessions import SYNTHETIC_ACTIONS

NEXT_ACTION_FEATURES: tuple[str, ...] = (
    "step_index",
    "view_count",
    "cart_count",
    "previous_purchase_count",
    "dwell_seconds",
    "cart_size",
    "price_ratio",
    "session_duration",
)

ACTION_INTERVENTIONS: dict[str, str] = {
    "VIEW_PRODUCT": "Surface personalized product recommendations to deepen engagement.",
    "ADD_TO_CART": "Highlight complementary cross-sell items or bundle options.",
    "PURCHASE": "Provide frictionless checkout reminder and order summary.",
    "CONTINUE_BROWSING": "Show diverse category suggestions based on current affinity.",
    "EXIT": "Trigger retention nudge (e.g., alternative price-tier items or cart reminder).",
}


def load_synthetic_sessions(
    file_path: Path | str = PROCESSED_DATA_DIR / "synthetic_sessions.csv",
) -> pd.DataFrame:
    """Load synthetic sessions CSV and verify all rows are explicitly synthetic."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Synthetic sessions file not found at '{path}'.")

    df = pd.read_csv(path, dtype={"session_id": str, "customer_id": str, "stock_code": str})
    if df.empty:
        raise ValueError("Synthetic sessions dataset is empty.")

    required = set(NEXT_ACTION_FEATURES) | {"session_id", "next_action", "is_synthetic"}
    missing = sorted(required - set(df.columns))
    if missing:
        raise ValueError(f"Synthetic sessions dataset missing required columns: {missing}")

    if not (df["is_synthetic"].astype(bool) == True).all():  # noqa: E712
        raise ValueError(
            "Next-action training requires is_synthetic=True for all rows. "
            "Do not mix real UCI transactions with synthetic sessions."
        )
    return df


def session_aware_train_test_split(
    sessions_df: pd.DataFrame,
    test_size: float = 0.20,
    random_state: int = RANDOM_SEED,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Split synthetic sessions by session_id so no session spans train and test."""
    if sessions_df.empty:
        raise ValueError("sessions_df must be non-empty.")
    if not (0.0 < test_size < 1.0):
        raise ValueError("test_size must be strictly between 0 and 1.")
    if sessions_df["session_id"].nunique() < 2:
        raise ValueError("At least 2 distinct sessions are required for session-aware splitting.")

    splitter = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=random_state)
    train_idx, test_idx = next(
        splitter.split(sessions_df, sessions_df["next_action"], groups=sessions_df["session_id"])
    )

    train_df = sessions_df.iloc[train_idx].copy().reset_index(drop=True)
    test_df = sessions_df.iloc[test_idx].copy().reset_index(drop=True)

    split_info: dict[str, Any] = {
        "split_strategy": "GroupShuffleSplit_by_session_id",
        "test_size": test_size,
        "random_seed": random_state,
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "train_sessions": int(train_df["session_id"].nunique()),
        "test_sessions": int(test_df["session_id"].nunique()),
        "class_distribution_train": train_df["next_action"].value_counts().to_dict(),
        "class_distribution_test": test_df["next_action"].value_counts().to_dict(),
    }
    return train_df, test_df, split_info


def train_next_action_model(
    sessions_df: pd.DataFrame | None = None,
    test_size: float = 0.20,
    n_estimators: int = 200,
    max_depth: int | None = 12,
    seed: int = RANDOM_SEED,
    output_dir: Path | str = PROCESSED_DATA_DIR,
    models_dir: Path | str = MODELS_DIR,
) -> dict[str, Any]:
    """Train and evaluate RandomForestClassifier on synthetic sessions only."""
    set_global_seed(seed)
    df = sessions_df if sessions_df is not None else load_synthetic_sessions()

    if not (df["is_synthetic"].astype(bool) == True).all():  # noqa: E712
        raise ValueError("Refusing to train next-action model on non-synthetic rows.")

    train_df, test_df, split_info = session_aware_train_test_split(
        df, test_size=test_size, random_state=seed
    )

    X_train = train_df[list(NEXT_ACTION_FEATURES)]
    y_train = train_df["next_action"].astype(str)
    X_test = test_df[list(NEXT_ACTION_FEATURES)]
    y_test = test_df["next_action"].astype(str)

    pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            (
                "classifier",
                RandomForestClassifier(
                    n_estimators=n_estimators,
                    max_depth=max_depth,
                    min_samples_leaf=3,
                    class_weight="balanced",
                    random_state=seed,
                    n_jobs=-1,
                ),
            ),
        ]
    )
    pipeline.fit(X_train, y_train)
    y_pred = pipeline.predict(X_test)

    labels = [lbl for lbl in SYNTHETIC_ACTIONS if lbl in set(y_train) | set(y_test)]
    cm = confusion_matrix(y_test, y_pred, labels=labels)
    cm_df = pd.DataFrame(cm, index=labels, columns=labels)
    cls_report = classification_report(y_test, y_pred, labels=labels, output_dict=True, zero_division=0)

    metrics = {
        "accuracy": float(accuracy_score(y_test, y_pred)),
        "precision_macro": float(precision_score(y_test, y_pred, average="macro", zero_division=0)),
        "recall_macro": float(recall_score(y_test, y_pred, average="macro", zero_division=0)),
        "f1_macro": float(f1_score(y_test, y_pred, average="macro", zero_division=0)),
        "precision_weighted": float(precision_score(y_test, y_pred, average="weighted", zero_division=0)),
        "recall_weighted": float(recall_score(y_test, y_pred, average="weighted", zero_division=0)),
        "f1_weighted": float(f1_score(y_test, y_pred, average="weighted", zero_division=0)),
    }

    models_path = Path(models_dir)
    models_path.mkdir(parents=True, exist_ok=True)
    model_artifact_path = models_path / "next_action_rf.joblib"
    model_bundle = {
        "pipeline": pipeline,
        "features": list(NEXT_ACTION_FEATURES),
        "classes": pipeline.named_steps["classifier"].classes_.tolist(),
        "model_info": {
            "model_type": "RandomForestClassifier",
            "n_estimators": n_estimators,
            "max_depth": max_depth,
            "class_weight": "balanced",
            "random_seed": seed,
            "trained_on_synthetic_data": True,
            "dataset_scope": "synthetic_sessions",
        },
    }
    joblib.dump(model_bundle, model_artifact_path)

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    cm_path = out_path / "next_action_confusion_matrix.csv"
    cm_df.to_csv(cm_path, index_label="actual_action")

    report = {
        "dataset_scope": "synthetic_sessions",
        "is_synthetic_only": True,
        "note": (
            "Evaluated exclusively on simulated synthetic sessions; "
            "metrics do not represent observed UCI browsing behavior."
        ),
        "model_config": model_bundle["model_info"],
        "features": list(NEXT_ACTION_FEATURES),
        "split_info": split_info,
        "metrics": metrics,
        "classification_report": cls_report,
        "confusion_matrix_labels": labels,
        "confusion_matrix": cm.tolist(),
        "artifacts": {
            "model_path": str(model_artifact_path),
            "confusion_matrix_csv": str(cm_path),
        },
    }

    eval_json_path = out_path / "next_action_evaluation.json"
    with eval_json_path.open("w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)

    return report


def load_next_action_model(
    model_path: Path | str = MODELS_DIR / "next_action_rf.joblib",
) -> dict[str, Any]:
    """Load persisted RandomForest next-action model bundle."""
    path = Path(model_path)
    if not path.exists():
        raise FileNotFoundError(f"Next-action model artifact not found at '{path}'.")
    return joblib.load(path)


def validate_session_features(features: dict[str, Any]) -> pd.DataFrame:
    """Validate and convert session feature dictionary into a single-row DataFrame."""
    if not isinstance(features, dict):
        raise ValueError("features must be provided as a dictionary.")

    missing = [col for col in NEXT_ACTION_FEATURES if col not in features or features[col] is None]
    if missing:
        raise ValueError(f"Missing required session features: {missing}")

    validated: dict[str, float] = {}
    for col in NEXT_ACTION_FEATURES:
        val = features[col]
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            raise ValueError(f"Feature '{col}' must be numeric, got {val!r}.")
        fval = float(val)
        if not math.isfinite(fval) or fval < 0:
            raise ValueError(f"Feature '{col}' must be a finite non-negative number, got {val!r}.")
        validated[col] = fval

    return pd.DataFrame([validated], columns=list(NEXT_ACTION_FEATURES))


def predict_next_action(
    features: dict[str, Any],
    model_bundle: dict[str, Any] | None = None,
    model_path: Path | str = MODELS_DIR / "next_action_rf.joblib",
) -> dict[str, Any]:
    """Predict the most likely next session action with class probabilities and confidence."""
    bundle = model_bundle if model_bundle is not None else load_next_action_model(model_path)
    X = validate_session_features(features)

    pipeline: Pipeline = bundle["pipeline"]
    classes: list[str] = list(bundle["classes"])
    probs = pipeline.predict_proba(X)[0]

    prob_map = {cls: float(p) for cls, p in zip(classes, probs)}
    best_idx = int(np.argmax(probs))
    predicted_action = classes[best_idx]
    confidence = float(probs[best_idx])

    return {
        "predicted_action": predicted_action,
        "probabilities": prob_map,
        "confidence": confidence,
        "recommended_intervention": ACTION_INTERVENTIONS.get(
            predicted_action, "Continue monitoring session context."
        ),
        "model_info": bundle.get("model_info", {}),
        "probabilistic_disclaimer": (
            "Predicted action is a probabilistic estimate from simulated session patterns, "
            "not a guaranteed customer outcome."
        ),
    }


if __name__ == "__main__":
    result = train_next_action_model()
    print(json.dumps(result["metrics"], indent=2))
    print("Split:", json.dumps(result["split_info"], indent=2))
