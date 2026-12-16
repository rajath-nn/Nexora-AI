"""Temporal evaluation runner for NEXORA AI recommendation models."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.config import MODELS_DIR, PROCESSED_DATA_DIR, RANDOM_SEED, set_global_seed
from src.data.feature_engineering import (
    build_customer_product_interactions,
    build_product_features,
)
from src.models.metrics import ndcg_at_k, precision_at_k, recall_at_k
from src.models.recommenders import (
    DEFAULT_HYBRID_WEIGHTS,
    HybridRecommender,
    chronological_train_test_split,
    load_clean_transactions,
)


def evaluate_recommenders(
    transactions_df: pd.DataFrame | None = None,
    train_ratio: float = 0.80,
    cutoff_date: str | pd.Timestamp | None = None,
    k: int = 10,
    n_svd_components: int = 50,
    weights: dict[str, float] | None = None,
    max_eval_customers: int | None = None,
    seed: int = RANDOM_SEED,
    output_dir: Path | str = PROCESSED_DATA_DIR,
    models_dir: Path | str = MODELS_DIR,
) -> dict[str, Any]:
    """Train recommenders on chronological training data and evaluate on held-out test purchases.

    Only customers with at least one *new* product purchased in the test period
    (not previously bought in the training period) are included in ranking averages,
    because all models exclude already-purchased products. The count of excluded
    test customers is explicitly reported.
    """
    set_global_seed(seed)
    df = transactions_df if transactions_df is not None else load_clean_transactions()

    train_df, test_df, split_info = chronological_train_test_split(
        df, train_ratio=train_ratio, cutoff_date=cutoff_date
    )

    # Build features strictly from training-period transactions (zero test leakage)
    train_products = build_product_features(train_df)
    train_interactions = build_customer_product_interactions(train_df)

    hybrid = HybridRecommender(
        weights=weights or DEFAULT_HYBRID_WEIGHTS,
        n_svd_components=n_svd_components,
        random_state=seed,
    ).fit(train_products, train_interactions)

    train_history = hybrid.customer_history
    test_grouped = (
        test_df.groupby(test_df["CustomerID"].astype(str))["StockCode"]
        .apply(lambda s: set(s.astype(str)))
        .to_dict()
    )

    eligible_customers: dict[str, set[str]] = {}
    excluded_no_new_items = 0
    for cid, test_items in test_grouped.items():
        seen_train = train_history.get(cid, set())
        novel_relevant = test_items - seen_train
        if novel_relevant:
            eligible_customers[cid] = novel_relevant
        else:
            excluded_no_new_items += 1

    eval_ids = sorted(eligible_customers.keys())
    if max_eval_customers is not None and len(eval_ids) > max_eval_customers:
        rng = np.random.default_rng(seed)
        eval_ids = sorted(
            rng.choice(eval_ids, size=max_eval_customers, replace=False).tolist()
        )

    model_scores: dict[str, dict[str, list[float]]] = {
        name: {"precision": [], "recall": [], "ndcg": []}
        for name in ("Popularity", "ItemCF", "TruncatedSVD", "ContentBased", "Hybrid")
    }

    for cid in eval_ids:
        relevant = eligible_customers[cid]
        seen = train_history.get(cid, set())

        recs_map = {
            "Popularity": [r["StockCode"] for r in hybrid.popularity.recommend(n=k, exclude_items=seen)],
            "ItemCF": [r["StockCode"] for r in hybrid.item_cf.recommend(cid, n=k, exclude_items=seen)],
            "TruncatedSVD": [r["StockCode"] for r in hybrid.svd.recommend(cid, n=k, exclude_items=seen)],
            "ContentBased": [
                r["StockCode"]
                for r in hybrid.content.recommend_for_customer(seen, n=k, exclude_items=seen)
            ],
            "Hybrid": [r["StockCode"] for r in hybrid.recommend(cid, n=k, exclude_items=seen)],
        }

        for model_name, rec_codes in recs_map.items():
            model_scores[model_name]["precision"].append(precision_at_k(rec_codes, relevant, k=k))
            model_scores[model_name]["recall"].append(recall_at_k(rec_codes, relevant, k=k))
            model_scores[model_name]["ndcg"].append(ndcg_at_k(rec_codes, relevant, k=k))

    rows: list[dict[str, Any]] = []
    for model_name, metrics_lists in model_scores.items():
        rows.append(
            {
                "model": model_name,
                "k": k,
                "precision_at_k": float(np.mean(metrics_lists["precision"])) if eval_ids else 0.0,
                "recall_at_k": float(np.mean(metrics_lists["recall"])) if eval_ids else 0.0,
                "ndcg_at_k": float(np.mean(metrics_lists["ndcg"])) if eval_ids else 0.0,
                "evaluated_customers": len(eval_ids),
            }
        )

    eval_df = pd.DataFrame(rows)
    svd_recon = hybrid.svd.reconstruction_error()

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    eval_csv_path = out_path / "recommendation_evaluation.csv"
    eval_df.to_csv(eval_csv_path, index=False)

    models_path = Path(models_dir)
    models_path.mkdir(parents=True, exist_ok=True)
    svd_artifact = hybrid.svd.save(models_path / "svd_recommender.joblib")
    hybrid_artifact = hybrid.save(models_path / "hybrid_recommender.joblib")

    report = {
        "split_info": split_info,
        "evaluation_config": {
            "k": k,
            "n_svd_components": n_svd_components,
            "hybrid_weights": hybrid.weights,
            "random_seed": seed,
            "total_test_customers": len(test_grouped),
            "evaluated_customers": len(eval_ids),
            "excluded_customers_no_new_items": excluded_no_new_items,
        },
        "svd_reconstruction_metrics": svd_recon,
        "results": rows,
        "artifacts": {
            "evaluation_csv": str(eval_csv_path),
            "svd_model": str(svd_artifact),
            "hybrid_model": str(hybrid_artifact),
        },
    }

    report_json_path = out_path / "recommendation_evaluation_report.json"
    with report_json_path.open("w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)

    return report


if __name__ == "__main__":
    result = evaluate_recommenders()
    print(json.dumps(result, indent=2))
