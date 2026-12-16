"""Evaluation metrics for ranking recommendations and regression reconstruction."""

from __future__ import annotations

import math
from typing import Collection, Sequence

import numpy as np


def _validate_k(k: int) -> int:
    if not isinstance(k, int) or k <= 0:
        raise ValueError(f"k must be a positive integer, got {k!r}.")
    return k


def _deduplicate_preserve_order(items: Sequence[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def precision_at_k(
    recommended: Sequence[str],
    relevant: Collection[str],
    k: int = 10,
) -> float:
    """Compute Precision@K: fraction of top-K recommended items that are relevant.

    Returns 0.0 when either `recommended` or `relevant` is empty.
    """
    k = _validate_k(k)
    if not recommended or not relevant:
        return 0.0
    relevant_set = set(relevant)
    top_k = _deduplicate_preserve_order(recommended)[:k]
    hits = sum(1 for item in top_k if item in relevant_set)
    return float(hits / k)


def recall_at_k(
    recommended: Sequence[str],
    relevant: Collection[str],
    k: int = 10,
) -> float:
    """Compute Recall@K: fraction of relevant items captured in top-K recommendations.

    Returns 0.0 when either `recommended` or `relevant` is empty.
    """
    k = _validate_k(k)
    if not recommended or not relevant:
        return 0.0
    relevant_set = set(relevant)
    top_k = _deduplicate_preserve_order(recommended)[:k]
    hits = sum(1 for item in top_k if item in relevant_set)
    return float(hits / len(relevant_set))


def ndcg_at_k(
    recommended: Sequence[str],
    relevant: Collection[str],
    k: int = 10,
) -> float:
    """Compute Normalized Discounted Cumulative Gain (NDCG@K) with binary relevance.

    Returns 0.0 when either `recommended` or `relevant` is empty.
    """
    k = _validate_k(k)
    if not recommended or not relevant:
        return 0.0
    relevant_set = set(relevant)
    top_k = _deduplicate_preserve_order(recommended)[:k]

    dcg = 0.0
    for rank, item in enumerate(top_k):
        if item in relevant_set:
            dcg += 1.0 / math.log2(rank + 2)

    ideal_hits = min(len(relevant_set), k)
    if ideal_hits == 0:
        return 0.0
    idcg = sum(1.0 / math.log2(rank + 2) for rank in range(ideal_hits))
    return float(dcg / idcg) if idcg > 0 else 0.0


def mae(y_true: Sequence[float] | np.ndarray, y_pred: Sequence[float] | np.ndarray) -> float:
    """Compute Mean Absolute Error for meaningfully comparable numeric targets."""
    true_arr = np.asarray(y_true, dtype=float)
    pred_arr = np.asarray(y_pred, dtype=float)
    if true_arr.size == 0 or pred_arr.size == 0:
        raise ValueError("y_true and y_pred must be non-empty.")
    if true_arr.shape != pred_arr.shape:
        raise ValueError(f"Shape mismatch: {true_arr.shape} vs {pred_arr.shape}.")
    return float(np.mean(np.abs(true_arr - pred_arr)))


def rmse(y_true: Sequence[float] | np.ndarray, y_pred: Sequence[float] | np.ndarray) -> float:
    """Compute Root Mean Squared Error for meaningfully comparable numeric targets."""
    true_arr = np.asarray(y_true, dtype=float)
    pred_arr = np.asarray(y_pred, dtype=float)
    if true_arr.size == 0 or pred_arr.size == 0:
        raise ValueError("y_true and y_pred must be non-empty.")
    if true_arr.shape != pred_arr.shape:
        raise ValueError(f"Shape mismatch: {true_arr.shape} vs {pred_arr.shape}.")
    return float(np.sqrt(np.mean((true_arr - pred_arr) ** 2)))
