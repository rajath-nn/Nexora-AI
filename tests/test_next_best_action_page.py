"""Tests for Phase 6.2.2 Next-Best-Action page and service helpers."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest

from src.config import PROJECT_ROOT
from src.data.synthetic_sessions import SYNTHETIC_ACTIONS
from src.models.next_action import NEXT_ACTION_FEATURES, train_next_action_model
from src.ui.next_action_service import (
    SCENARIO_PRESETS,
    load_nba_evaluation_summary,
    load_nba_model,
    run_nba_prediction,
)


def _train_temp_nba_model(tmp_path: Path) -> Path:
    rng = np.random.default_rng(42)
    rows = []
    for s in range(1, 31):
        for step in range(1, 5):
            action = SYNTHETIC_ACTIONS[(s + step) % len(SYNTHETIC_ACTIONS)]
            rows.append(
                {
                    "session_id": f"SYNTH_S{s:04d}",
                    "customer_id": f"SYN_CUST_{(s % 8) + 1:04d}",
                    "stock_code": "85123A",
                    "step_index": step,
                    "view_count": step,
                    "cart_count": 1 if step > 2 else 0,
                    "previous_purchase_count": (s % 5) + 1,
                    "dwell_seconds": float(20 + step * 20 + rng.uniform(0, 5)),
                    "cart_size": 1 if step > 2 else 0,
                    "price_ratio": round(float(rng.uniform(0.3, 2.0)), 3),
                    "session_duration": float(step * 40),
                    "next_action": action,
                    "is_synthetic": True,
                }
            )
    df = pd.DataFrame(rows)
    train_next_action_model(
        sessions_df=df,
        n_estimators=15,
        seed=42,
        output_dir=tmp_path / "processed",
        models_dir=tmp_path / "models",
    )
    return tmp_path / "models" / "next_action_rf.joblib"


def test_nba_page_imports_cleanly() -> None:
    page_path = PROJECT_ROOT / "pages" / "2_Next_Best_Action.py"
    assert page_path.exists()
    spec = importlib.util.spec_from_file_location("nba_page", str(page_path))
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert hasattr(module, "main")


def test_missing_and_corrupt_model_handling(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="Saved Next-Best-Action model not found"):
        load_nba_model(tmp_path / "missing.joblib")

    corrupt_path = tmp_path / "corrupt.joblib"
    corrupt_path.write_text("not a joblib archive", encoding="utf-8")
    with pytest.raises(RuntimeError, match="Failed to load Next-Best-Action model"):
        load_nba_model(corrupt_path)

    invalid_bundle_path = tmp_path / "invalid_bundle.joblib"
    joblib.dump({"unexpected": 123}, invalid_bundle_path)
    with pytest.raises(RuntimeError, match="missing required keys"):
        load_nba_model(invalid_bundle_path)


def test_presets_prediction_and_probability_integrity(tmp_path: Path) -> None:
    model_path = _train_temp_nba_model(tmp_path)
    bundle = load_nba_model(model_path)

    eval_summary = load_nba_evaluation_summary(tmp_path / "processed" / "next_action_evaluation.json")
    assert eval_summary is not None
    assert "accuracy" in eval_summary["metrics"]
    assert 0.0 < eval_summary["majority_baseline"] <= 1.0
    assert load_nba_evaluation_summary(tmp_path / "no_eval.json") is None

    for preset_name, preset_features in SCENARIO_PRESETS.items():
        assert set(preset_features.keys()) == set(NEXT_ACTION_FEATURES), preset_name
        pred = run_nba_prediction(preset_features, model_bundle=bundle)
        assert pred["predicted_action"] in SYNTHETIC_ACTIONS
        assert sum(pred["probabilities"].values()) == pytest.approx(1.0)
        assert 0.0 <= pred["confidence"] <= 1.0
        assert pred["confidence"] == pytest.approx(max(pred["probabilities"].values()))

        prob_df = pred["probabilities_df"]
        assert list(prob_df.columns) == ["action", "probability"]
        assert prob_df["probability"].sum() == pytest.approx(1.0)
        assert pred["model_info"]["trained_on_synthetic_data"] is True


def test_invalid_inputs_rejected_by_prediction(tmp_path: Path) -> None:
    model_path = _train_temp_nba_model(tmp_path)
    bundle = load_nba_model(model_path)

    bad_missing = {"step_index": 1, "view_count": 1}
    with pytest.raises(ValueError, match="Missing required session features"):
        run_nba_prediction(bad_missing, model_bundle=bundle)

    bad_negative = dict(SCENARIO_PRESETS["Browsing Session"], dwell_seconds=-10.0)
    with pytest.raises(ValueError, match="finite non-negative"):
        run_nba_prediction(bad_negative, model_bundle=bundle)


def test_nba_preset_state_keys_present() -> None:
    page_src = (PROJECT_ROOT / "pages" / "2_Next_Best_Action.py").read_text(encoding="utf-8")
    assert "nba_last_preset" in page_src
    for feat in NEXT_ACTION_FEATURES:
        assert f"nba_input_{feat}" in page_src
