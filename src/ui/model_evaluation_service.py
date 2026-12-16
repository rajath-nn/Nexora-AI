"""Backend report loaders and validation for the Model Evaluation page (Phase 6.2.5)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from src.config import PROCESSED_DATA_DIR

REQUIRED_REC_COLUMNS: tuple[str, ...] = (
    "model",
    "k",
    "precision_at_k",
    "recall_at_k",
    "ndcg_at_k",
    "evaluated_customers",
)


def load_rec_evaluation(
    report_path: Path | str = PROCESSED_DATA_DIR / "recommendation_evaluation_report.json",
) -> dict[str, Any]:
    """Load and validate the real-UCI chronological recommendation evaluation report."""
    path = Path(report_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Recommendation evaluation report not found at '{path}'. "
            "Run `python -m src.models.evaluation` first."
        )
    try:
        with path.open("r", encoding="utf-8") as fh:
            report = json.load(fh)
    except Exception as exc:
        raise RuntimeError(f"Failed to parse recommendation evaluation JSON '{path}': {exc}") from exc

    results = report.get("results")
    if not isinstance(results, list) or not results:
        raise RuntimeError(f"Recommendation evaluation report '{path}' contains no results.")

    results_df = pd.DataFrame(results)
    missing_cols = [c for c in REQUIRED_REC_COLUMNS if c not in results_df.columns]
    if missing_cols:
        raise RuntimeError(
            f"Recommendation evaluation results missing required columns: {missing_cols}"
        )

    best_by_metric: dict[str, dict[str, Any]] = {}
    for metric_col in ("precision_at_k", "recall_at_k", "ndcg_at_k"):
        best_idx = results_df[metric_col].astype(float).idxmax()
        best_row = results_df.loc[best_idx]
        best_by_metric[metric_col] = {
            "model": str(best_row["model"]),
            "value": float(best_row[metric_col]),
            "k": int(best_row["k"]),
        }

    return {
        "dataset_scope": "real_uci",
        "results_df": results_df,
        "best_by_metric": best_by_metric,
        "split_info": report.get("split_info", {}),
        "evaluation_config": report.get("evaluation_config", {}),
        "svd_reconstruction_metrics": report.get("svd_reconstruction_metrics"),
    }


def load_nba_evaluation(
    report_path: Path | str = PROCESSED_DATA_DIR / "next_action_evaluation.json",
) -> dict[str, Any]:
    """Load and validate the synthetic-session Next-Best-Action evaluation report."""
    path = Path(report_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Next-Best-Action evaluation report not found at '{path}'. "
            "Run `python -m src.models.next_action` first."
        )
    try:
        with path.open("r", encoding="utf-8") as fh:
            report = json.load(fh)
    except Exception as exc:
        raise RuntimeError(f"Failed to parse Next-Best-Action evaluation JSON '{path}': {exc}") from exc

    if not report.get("is_synthetic_only", False):
        raise RuntimeError(
            f"Next-Best-Action evaluation report '{path}' is not marked is_synthetic_only=True."
        )

    metrics = report.get("metrics")
    labels = report.get("confusion_matrix_labels")
    cm = report.get("confusion_matrix")
    if not isinstance(metrics, dict) or not isinstance(labels, list) or not isinstance(cm, list):
        raise RuntimeError(f"Next-Best-Action evaluation report '{path}' is missing required fields.")

    if len(cm) != len(labels) or any(
        not isinstance(row, list) or len(row) != len(labels) for row in cm
    ):
        raise RuntimeError(
            f"Confusion matrix dimensions in '{path}' do not match {len(labels)} action labels."
        )

    cm_df = pd.DataFrame(cm, index=labels, columns=labels)

    split_info = report.get("split_info", {})
    test_dist = split_info.get("class_distribution_test", {})
    total_test = sum(test_dist.values()) if test_dist else 0
    majority_baseline = (max(test_dist.values()) / total_test) if total_test > 0 else None

    cls_report = report.get("classification_report", {})
    per_class_rows = []
    for lbl in labels:
        entry = cls_report.get(lbl)
        if isinstance(entry, dict):
            per_class_rows.append(
                {
                    "action": lbl,
                    "precision": float(entry.get("precision", 0.0)),
                    "recall": float(entry.get("recall", 0.0)),
                    "f1_score": float(entry.get("f1-score", 0.0)),
                    "support": int(entry.get("support", 0)),
                }
            )
    per_class_df = pd.DataFrame(per_class_rows)

    return {
        "dataset_scope": "synthetic_sessions",
        "is_synthetic_only": True,
        "metrics": metrics,
        "majority_baseline": majority_baseline,
        "split_info": split_info,
        "model_config": report.get("model_config", {}),
        "per_class_df": per_class_df,
        "confusion_matrix_df": cm_df,
        "note": report.get("note", ""),
    }
