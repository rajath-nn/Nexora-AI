"""Tests for Phase 4 Next-Best-Action RandomForestClassifier and session-aware split."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.data.synthetic_sessions import SYNTHETIC_ACTIONS
from src.models.next_action import (
    NEXT_ACTION_FEATURES,
    load_synthetic_sessions,
    predict_next_action,
    session_aware_train_test_split,
    train_next_action_model,
)


def _sample_synthetic_sessions(n_sessions: int = 30) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    rows = []
    for s in range(1, n_sessions + 1):
        sid = f"SYNTH_S{s:06d}"
        cid = f"SYN_CUST_{(s % 10) + 1:04d}"
        for step in range(1, 5):
            action = SYNTHETIC_ACTIONS[(s + step) % len(SYNTHETIC_ACTIONS)]
            rows.append(
                {
                    "session_id": sid,
                    "customer_id": cid,
                    "stock_code": "85123A",
                    "step_index": step,
                    "view_count": step,
                    "cart_count": 1 if step > 2 else 0,
                    "previous_purchase_count": (s % 5) + 1,
                    "dwell_seconds": float(20 + step * 25 + rng.uniform(0, 10)),
                    "cart_size": 1 if action == "PURCHASE" else 0,
                    "price_ratio": round(float(rng.uniform(0.2, 2.0)), 3),
                    "session_duration": float(step * 45),
                    "next_action": action,
                    "is_synthetic": True,
                }
            )
    return pd.DataFrame(rows)


def test_synthetic_only_enforcement(tmp_path: Path) -> None:
    df = _sample_synthetic_sessions(10)
    df.loc[0, "is_synthetic"] = False
    bad_csv = tmp_path / "bad_sessions.csv"
    df.to_csv(bad_csv, index=False)

    with pytest.raises(ValueError, match="is_synthetic=True"):
        load_synthetic_sessions(bad_csv)

    with pytest.raises(ValueError, match="non-synthetic"):
        train_next_action_model(sessions_df=df, output_dir=tmp_path, models_dir=tmp_path)


def test_session_aware_split_prevents_leakage() -> None:
    df = _sample_synthetic_sessions(30)
    train_df, test_df, info = session_aware_train_test_split(df, test_size=0.25, random_state=42)

    train_sessions = set(train_df["session_id"])
    test_sessions = set(test_df["session_id"])
    assert train_sessions.isdisjoint(test_sessions)
    assert info["train_sessions"] + info["test_sessions"] == 30


def test_train_predict_and_input_validation(tmp_path: Path) -> None:
    df = _sample_synthetic_sessions(40)
    report = train_next_action_model(
        sessions_df=df,
        test_size=0.20,
        n_estimators=20,
        seed=42,
        output_dir=tmp_path / "processed",
        models_dir=tmp_path / "models",
    )

    assert report["is_synthetic_only"] is True
    assert "accuracy" in report["metrics"]
    assert "f1_macro" in report["metrics"]
    assert (tmp_path / "processed" / "next_action_evaluation.json").exists()
    assert (tmp_path / "processed" / "next_action_confusion_matrix.csv").exists()
    model_path = tmp_path / "models" / "next_action_rf.joblib"
    assert model_path.exists()

    valid_features = {
        "step_index": 2,
        "view_count": 2,
        "cart_count": 1,
        "previous_purchase_count": 3,
        "dwell_seconds": 65.0,
        "cart_size": 1,
        "price_ratio": 0.85,
        "session_duration": 110.0,
    }
    pred = predict_next_action(valid_features, model_path=model_path)
    assert pred["predicted_action"] in pred["probabilities"]
    assert sum(pred["probabilities"].values()) == pytest.approx(1.0)
    assert 0.0 <= pred["confidence"] <= 1.0
    assert pred["model_info"]["trained_on_synthetic_data"] is True

    # Missing feature
    incomplete = {k: v for k, v in valid_features.items() if k != "dwell_seconds"}
    with pytest.raises(ValueError, match="Missing required session features"):
        predict_next_action(incomplete, model_path=model_path)

    # Invalid negative feature
    negative = dict(valid_features, dwell_seconds=-5.0)
    with pytest.raises(ValueError, match="finite non-negative"):
        predict_next_action(negative, model_path=model_path)

    # Ensure identifier columns are not in feature list
    assert "session_id" not in NEXT_ACTION_FEATURES
    assert "customer_id" not in NEXT_ACTION_FEATURES
