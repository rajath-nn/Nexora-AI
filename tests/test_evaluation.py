"""Tests for Phase 3 temporal evaluation runner."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from src.models.evaluation import evaluate_recommenders


def test_evaluate_recommenders_temporal_pipeline(tmp_path: Path) -> None:
    rows = [
        ("INV1", "P1", "RED MUG", 1, "2011-01-01 10:00:00", 2.0, "C1", "UK"),
        ("INV1", "P2", "BLUE MUG", 1, "2011-01-01 10:00:00", 2.0, "C1", "UK"),
        ("INV2", "P1", "RED MUG", 1, "2011-01-02 10:00:00", 2.0, "C2", "UK"),
        ("INV2", "P3", "GREEN BOWL", 1, "2011-01-02 10:00:00", 3.0, "C2", "UK"),
        ("INV3", "P2", "BLUE MUG", 1, "2011-01-03 10:00:00", 2.0, "C3", "UK"),
        ("INV3", "P3", "GREEN BOWL", 1, "2011-01-03 10:00:00", 3.0, "C3", "UK"),
        # Test period: C1 buys new item P3; C2 repeats only P1 (excluded from novel-item ranking)
        ("INV4", "P3", "GREEN BOWL", 1, "2011-02-01 10:00:00", 3.0, "C1", "UK"),
        ("INV5", "P1", "RED MUG", 1, "2011-02-02 10:00:00", 2.0, "C2", "UK"),
    ]
    df = pd.DataFrame(
        rows,
        columns=[
            "InvoiceNo",
            "StockCode",
            "Description",
            "Quantity",
            "InvoiceDate",
            "UnitPrice",
            "CustomerID",
            "Country",
        ],
    )
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
    df["TotalAmount"] = df["Quantity"] * df["UnitPrice"]

    out_dir = tmp_path / "processed"
    models_dir = tmp_path / "models"
    report = evaluate_recommenders(
        transactions_df=df,
        train_ratio=0.60,
        k=3,
        n_svd_components=2,
        output_dir=out_dir,
        models_dir=models_dir,
    )

    assert report["evaluation_config"]["evaluated_customers"] == 1
    assert report["evaluation_config"]["excluded_customers_no_new_items"] == 1
    assert len(report["results"]) == 5

    eval_csv = out_dir / "recommendation_evaluation.csv"
    eval_json = out_dir / "recommendation_evaluation_report.json"
    assert eval_csv.exists()
    assert eval_json.exists()
    assert (models_dir / "hybrid_recommender.joblib").exists()
    assert (models_dir / "svd_recommender.joblib").exists()

    loaded_json = json.loads(eval_json.read_text(encoding="utf-8"))
    assert loaded_json["split_info"]["split_strategy"] == "chronological_invoice_split"
