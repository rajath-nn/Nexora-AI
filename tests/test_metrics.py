"""Tests for Phase 3 ranking and regression metrics."""

from __future__ import annotations

import math

import pytest

from src.models.metrics import mae, ndcg_at_k, precision_at_k, recall_at_k, rmse


def test_precision_recall_ndcg_exact_values() -> None:
    recommended = ["A", "B", "C", "D", "E"]
    relevant = {"B", "D", "F"}

    assert precision_at_k(recommended, relevant, k=4) == pytest.approx(2 / 4)
    assert recall_at_k(recommended, relevant, k=4) == pytest.approx(2 / 3)

    expected_dcg = (1.0 / math.log2(1 + 2)) + (1.0 / math.log2(3 + 2))
    expected_idcg = (
        (1.0 / math.log2(0 + 2))
        + (1.0 / math.log2(1 + 2))
        + (1.0 / math.log2(2 + 2))
    )
    assert ndcg_at_k(recommended, relevant, k=4) == pytest.approx(expected_dcg / expected_idcg)


def test_ranking_metrics_empty_and_validation() -> None:
    assert precision_at_k([], {"A"}, k=5) == 0.0
    assert precision_at_k(["A"], set(), k=5) == 0.0
    assert recall_at_k([], {"A"}, k=5) == 0.0
    assert recall_at_k(["A"], set(), k=5) == 0.0
    assert ndcg_at_k([], {"A"}, k=5) == 0.0
    assert ndcg_at_k(["A"], set(), k=5) == 0.0

    with pytest.raises(ValueError):
        precision_at_k(["A"], {"A"}, k=0)
    with pytest.raises(ValueError):
        ndcg_at_k(["A"], {"A"}, k=-1)


def test_mae_and_rmse() -> None:
    y_true = [1.0, 2.0, 3.0]
    y_pred = [1.0, 3.0, 5.0]
    assert mae(y_true, y_pred) == pytest.approx(1.0)
    assert rmse(y_true, y_pred) == pytest.approx(math.sqrt((0.0 + 1.0 + 4.0) / 3.0))

    with pytest.raises(ValueError):
        mae([], [])
    with pytest.raises(ValueError):
        rmse([1.0], [1.0, 2.0])
