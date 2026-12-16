"""Tests for Phase 6.2.5 Model Evaluation page and report loaders."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from src.config import PROCESSED_DATA_DIR, PROJECT_ROOT
from src.ui.model_evaluation_service import load_nba_evaluation, load_rec_evaluation


def test_model_evaluation_page_imports_cleanly() -> None:
    page_path = PROJECT_ROOT / "pages" / "5_Model_Evaluation.py"
    assert page_path.exists()
    spec = importlib.util.spec_from_file_location("model_eval_page", str(page_path))
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert hasattr(module, "main")


def test_load_real_uci_and_synthetic_nba_evaluations() -> None:
    rec_eval = load_rec_evaluation(PROCESSED_DATA_DIR / "recommendation_evaluation_report.json")
    assert rec_eval["dataset_scope"] == "real_uci"
    assert len(rec_eval["results_df"]) == 5
    assert rec_eval["best_by_metric"]["ndcg_at_k"]["model"] == "Hybrid"
    assert rec_eval["best_by_metric"]["precision_at_k"]["model"] == "Hybrid"
    assert rec_eval["best_by_metric"]["recall_at_k"]["model"] == "Hybrid"
    assert rec_eval["evaluation_config"]["evaluated_customers"] == 1915

    nba_eval = load_nba_evaluation(PROCESSED_DATA_DIR / "next_action_evaluation.json")
    assert nba_eval["dataset_scope"] == "synthetic_sessions"
    assert nba_eval["is_synthetic_only"] is True
    assert nba_eval["metrics"]["accuracy"] == pytest.approx(0.2649402390438247)
    assert nba_eval["majority_baseline"] == pytest.approx(242 / 1004)
    assert nba_eval["confusion_matrix_df"].shape == (5, 5)
    assert nba_eval["confusion_matrix_df"].values.sum() == 1004
    assert len(nba_eval["per_class_df"]) == 5


def test_missing_and_corrupt_report_handling(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_rec_evaluation(tmp_path / "missing_rec.json")
    with pytest.raises(FileNotFoundError):
        load_nba_evaluation(tmp_path / "missing_nba.json")

    corrupt_rec = tmp_path / "corrupt_rec.json"
    corrupt_rec.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(RuntimeError, match="Failed to parse"):
        load_rec_evaluation(corrupt_rec)

    bad_cols_rec = tmp_path / "bad_cols_rec.json"
    bad_cols_rec.write_text(json.dumps({"results": [{"model": "Hybrid"}]}), encoding="utf-8")
    with pytest.raises(RuntimeError, match="missing required columns"):
        load_rec_evaluation(bad_cols_rec)

    non_synth_nba = tmp_path / "non_synth_nba.json"
    non_synth_nba.write_text(json.dumps({"is_synthetic_only": False}), encoding="utf-8")
    with pytest.raises(RuntimeError, match="is_synthetic_only=True"):
        load_nba_evaluation(non_synth_nba)

    bad_cm_nba = tmp_path / "bad_cm_nba.json"
    bad_cm_nba.write_text(
        json.dumps(
            {
                "is_synthetic_only": True,
                "metrics": {"accuracy": 0.25},
                "confusion_matrix_labels": ["VIEW_PRODUCT", "EXIT"],
                "confusion_matrix": [[1, 2, 3], [4, 5, 6]],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(RuntimeError, match="Confusion matrix dimensions"):
        load_nba_evaluation(bad_cm_nba)

    page_src = (PROJECT_ROOT / "pages" / "5_Model_Evaluation.py").read_text(encoding="utf-8")
    assert "300 Held-Out" not in page_src
    assert "0.2649" not in page_src
    assert "0.2410" not in page_src
