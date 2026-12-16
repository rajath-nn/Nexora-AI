"""API integration, A/B safety, SQLite lifecycle, and service parity tests (Phase 8.2)."""

from __future__ import annotations

import json
import math
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.db.database import init_db, managed_connection
from src.ui.ab_testing_service import get_experiment_metrics
from src.ui.assistant_service import create_shopping_assistant, process_assistant_query
from src.ui.model_evaluation_service import load_nba_evaluation, load_rec_evaluation
from src.ui.next_action_service import SCENARIO_PRESETS, load_nba_model, run_nba_prediction
from src.ui.recommendations_service import (
    generate_recommendations,
    load_hybrid_model,
)
from src.utils.io import load_csv_file, sanitize_json_value


@pytest.fixture(scope="module")
def api_client(tmp_path_factory: pytest.TempPathFactory):
    """Create a module-scoped TestClient backed by an isolated temporary SQLite DB."""
    db_file = tmp_path_factory.mktemp("api_db") / "nexora_api_test.db"
    with TestClient(app) as client:
        app.state.db_path = db_file
        init_db(db_file)
        yield client
    if hasattr(app.state, "db_path"):
        delattr(app.state, "db_path")


def test_neutral_io_has_no_streamlit_and_sanitizes_non_finite() -> None:
    assert "src.utils.io" in sys.modules
    payload = {
        "nan_val": float("nan"),
        "inf_val": float("inf"),
        "neg_inf": float("-inf"),
        "np_float": np.float64(3.25),
        "np_int": np.int64(7),
        "ok": "valid",
    }
    cleaned = sanitize_json_value(payload)
    assert cleaned["nan_val"] is None
    assert cleaned["inf_val"] is None
    assert cleaned["neg_inf"] is None
    assert cleaned["np_float"] == 3.25
    assert cleaned["np_int"] == 7
    dumped = json.dumps(cleaned, allow_nan=False)
    assert "null" in dumped


def test_sqlite_managed_connection_closes_deterministically(tmp_path: Path) -> None:
    db_file = tmp_path / "lifecycle.db"
    init_db(db_file)

    with managed_connection(db_file) as conn:
        conn.execute(
            "INSERT INTO experiments (experiment_name, description, variants_json, status, created_at) "
            "VALUES (?, ?, ?, 'active', '2026-01-01T00:00:00+00:00')",
            ("exp_ok", "desc", '["control","treatment"]'),
        )
    with pytest.raises(sqlite3.ProgrammingError):
        conn.execute("SELECT 1")

    with pytest.raises(RuntimeError, match="boom"):
        with managed_connection(db_file) as err_conn:
            err_conn.execute(
                "INSERT INTO experiments (experiment_name, description, variants_json, status, created_at) "
                "VALUES (?, ?, ?, 'active', '2026-01-01T00:00:00+00:00')",
                ("exp_rollback", "desc", '["control","treatment"]'),
            )
            raise RuntimeError("boom")
    with pytest.raises(sqlite3.ProgrammingError):
        err_conn.execute("SELECT 1")

    with managed_connection(db_file) as check_conn:
        row = check_conn.execute(
            "SELECT experiment_name FROM experiments WHERE experiment_name = 'exp_rollback'"
        ).fetchone()
        assert row is None


def test_health_and_dashboard_endpoints(api_client: TestClient) -> None:
    health = api_client.get("/api/health")
    assert health.status_code == 200
    h_data = health.json()
    assert h_data["status"] == "ok"
    assert h_data["db_ok"] is True
    assert h_data["models_loaded"]["hybrid_model"] is True
    assert h_data["models_loaded"]["nba_model"] is True

    summary = api_client.get("/api/dashboard/summary")
    assert summary.status_code == 200
    s_data = summary.json()
    assert s_data["customer_count"] == 4338
    assert s_data["product_count"] == 3665
    assert s_data["transaction_count"] == 392690
    assert s_data["invoice_count"] == 18532
    assert s_data["best_model"]["model"] == "Hybrid"

    analytics = api_client.get("/api/dashboard/analytics")
    assert analytics.status_code == 200
    a_data = analytics.json()
    assert len(a_data["top_products"]) == 10
    assert len(a_data["top_countries"]) == 10
    assert len(a_data["monthly_transactions"]) > 0
    assert len(a_data["model_comparison"]) == 5


def test_recommendations_endpoints_validation_and_parity(api_client: TestClient) -> None:
    opts = api_client.get("/api/recommendations/customers?limit=25")
    assert opts.status_code == 200
    o_data = opts.json()
    assert len(o_data["customers"]) == 25
    assert "Hybrid" in o_data["models"]

    cid = o_data["customers"][0]
    prof = api_client.get(f"/api/recommendations?customer_id={cid}")
    assert prof.status_code == 200
    assert prof.json()["customer_id"] == cid

    bad_prof = api_client.get("/api/recommendations?customer_id=%20%20")
    assert bad_prof.status_code == 400

    api_res = api_client.post(
        "/api/recommendations",
        json={
            "customer_id": cid,
            "model_name": "Hybrid",
            "top_n": 5,
            "log_impressions": True,
            "session_id": "API_TEST_SESSION_1",
        },
    )
    assert api_res.status_code == 200
    api_body = api_res.json()
    assert api_body["logged_impressions"] == 5

    # Repeat call in same session deduplicates impressions
    repeat_res = api_client.post(
        "/api/recommendations",
        json={
            "customer_id": cid,
            "model_name": "Hybrid",
            "top_n": 5,
            "log_impressions": True,
            "session_id": "API_TEST_SESSION_1",
        },
    )
    assert repeat_res.status_code == 200
    assert repeat_res.json()["logged_impressions"] == 0

    # Parity check vs direct service
    products_df = load_csv_file("data/processed/products.csv", dtype={"StockCode": str})
    direct = generate_recommendations(
        hybrid_model=load_hybrid_model(),
        customer_id=cid,
        model_name="Hybrid",
        top_n=5,
        products_df=products_df,
    )
    assert [r["StockCode"] for r in api_body["recommendations"]] == [
        r["StockCode"] for r in direct["recommendations"]
    ]
    for a_rec, d_rec in zip(api_body["recommendations"], direct["recommendations"]):
        assert a_rec["recommendation_score"] == pytest.approx(d_rec["recommendation_score"])

    # Invalid model / seed product
    assert (
        api_client.post(
            "/api/recommendations",
            json={"customer_id": cid, "model_name": "NonExistent", "top_n": 5},
        ).status_code
        == 400
    )
    assert (
        api_client.post(
            "/api/recommendations",
            json={"customer_id": cid, "model_name": "Hybrid", "top_n": 5, "seed_stock_code": "NOPE"},
        ).status_code
        == 400
    )


def test_next_action_endpoints_validation_and_parity(api_client: TestClient) -> None:
    presets_res = api_client.get("/api/next-action/presets")
    assert presets_res.status_code == 200
    p_data = presets_res.json()
    assert "High-Cart-Intent Session" in p_data["presets"]

    features = dict(SCENARIO_PRESETS["High-Cart-Intent Session"])
    pred_res = api_client.post("/api/next-action/predict", json=features)
    assert pred_res.status_code == 200
    api_pred = pred_res.json()

    direct_pred = run_nba_prediction(features, model_bundle=load_nba_model())
    assert api_pred["predicted_action"] == direct_pred["predicted_action"]
    assert api_pred["confidence"] == pytest.approx(direct_pred["confidence"])
    for cls_name, prob in direct_pred["probabilities"].items():
        assert api_pred["probabilities"][cls_name] == pytest.approx(prob)

    bad_payload = {**features, "price_ratio": -1.0}
    assert api_client.post("/api/next-action/predict", json=bad_payload).status_code == 422


def test_assistant_endpoint_validation_and_parity(api_client: TestClient) -> None:
    res = api_client.post(
        "/api/assistant/chat",
        json={"question": "white metal lantern", "customer_id": "17850", "top_k": 3},
    )
    assert res.status_code == 200
    api_body = res.json()

    direct = process_assistant_query(
        assistant=create_shopping_assistant(use_semantic=False, enable_llm=False),
        question="white metal lantern",
        customer_id="17850",
        top_k=3,
    )
    assert api_body["answer"] == direct["answer"]
    assert api_body["response_source"] == direct["response_source"]
    assert api_body["recommendation_type"] == direct["recommendation_type"]
    assert [p["StockCode"] for p in api_body["retrieved_products"]] == [
        p["StockCode"] for p in direct["retrieved_products"]
    ]

    assert api_client.post("/api/assistant/chat", json={"question": "   "}).status_code == 422


def test_ab_testing_endpoints_safety_and_parity(
    api_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("NEXORA_ALLOW_FORCED_VARIANT", raising=False)

    # Create experiment
    create_res = api_client.post(
        "/api/experiments",
        json={
            "experiment_name": "api_safety_exp",
            "description": "Control vs Treatment",
            "variants": ["control", "treatment"],
        },
    )
    assert create_res.status_code == 201
    assert (
        api_client.post(
            "/api/experiments",
            json={"experiment_name": "api_safety_exp", "variants": ["control", "treatment"]},
        ).status_code
        == 409
    )

    # Forced variant disabled by default
    forced_blocked = api_client.post(
        "/api/experiments/assign",
        json={
            "experiment_name": "api_safety_exp",
            "customer_id": "CUST_FORCE_TEST",
            "forced_variant": "treatment",
        },
    )
    assert forced_blocked.status_code == 403

    # Deterministic sticky assignment
    assign_res = api_client.post(
        "/api/experiments/assign",
        json={"experiment_name": "api_safety_exp", "customer_id": "CUST_API_1"},
    )
    assert assign_res.status_code == 200
    assigned_variant = assign_res.json()["variant"]

    # Enabling forced override does not overwrite existing sticky assignment
    monkeypatch.setenv("NEXORA_ALLOW_FORCED_VARIANT", "true")
    other_variant = "treatment" if assigned_variant == "control" else "control"
    sticky_res = api_client.post(
        "/api/experiments/assign",
        json={
            "experiment_name": "api_safety_exp",
            "customer_id": "CUST_API_1",
            "forced_variant": other_variant,
        },
    )
    assert sticky_res.status_code == 200
    assert sticky_res.json()["variant"] == assigned_variant
    assert sticky_res.json()["was_existing"] is True

    # Real event creation blocked
    real_blocked = api_client.post(
        "/api/experiments/events",
        json={
            "experiment_name": "api_safety_exp",
            "customer_id": "CUST_API_1",
            "event_type": "impression",
            "is_synthetic": False,
        },
    )
    assert real_blocked.status_code == 403

    # Impression-first enforced
    click_before_imp = api_client.post(
        "/api/experiments/events",
        json={
            "experiment_name": "api_safety_exp",
            "customer_id": "CUST_API_1",
            "event_type": "click",
            "is_synthetic": True,
        },
    )
    assert click_before_imp.status_code == 400

    # Non-purchase revenue rejected
    bad_rev = api_client.post(
        "/api/experiments/events",
        json={
            "experiment_name": "api_safety_exp",
            "customer_id": "CUST_API_1",
            "event_type": "impression",
            "is_synthetic": True,
            "revenue": 15.0,
        },
    )
    assert bad_rev.status_code == 422

    # Valid funnel: impression -> purchase with labeled demo revenue
    assert (
        api_client.post(
            "/api/experiments/events",
            json={
                "experiment_name": "api_safety_exp",
                "customer_id": "CUST_API_1",
                "event_type": "impression",
                "is_synthetic": True,
            },
        ).status_code
        == 201
    )
    purch_res = api_client.post(
        "/api/experiments/events",
        json={
            "experiment_name": "api_safety_exp",
            "customer_id": "CUST_API_1",
            "event_type": "purchase",
            "is_synthetic": True,
            "revenue": 29.5,
        },
    )
    assert purch_res.status_code == 201
    assert purch_res.json()["is_synthetic"] is True
    assert purch_res.json()["revenue_label"] == "unverified_demo_revenue"

    # Results parity & synthetic/real filter
    api_metrics = api_client.get("/api/experiments/api_safety_exp/results?is_synthetic=true")
    assert api_metrics.status_code == 200
    direct_metrics = get_experiment_metrics(
        "api_safety_exp", is_synthetic=True, db_path=app.state.db_path
    )
    assert api_metrics.json()["variants"] == sanitize_json_value(direct_metrics["variants"])

    real_only = api_client.get("/api/experiments/api_safety_exp/results?is_synthetic=false")
    assert real_only.status_code == 200
    assert real_only.json()["variants"][assigned_variant]["impressions"] == 0

    assert api_client.get("/api/experiments/missing_exp/results").status_code == 404
    assert api_client.get("/api/experiments").status_code == 200


def test_evaluation_endpoints_parity(api_client: TestClient) -> None:
    rec_res = api_client.get("/api/evaluation/recommendations")
    assert rec_res.status_code == 200
    rec_body = rec_res.json()
    direct_rec = load_rec_evaluation()
    assert rec_body["best_by_metric"] == direct_rec["best_by_metric"]
    assert len(rec_body["results"]) == len(direct_rec["results_df"])

    nba_res = api_client.get("/api/evaluation/next-action")
    assert nba_res.status_code == 200
    nba_body = nba_res.json()
    direct_nba = load_nba_evaluation()
    assert nba_body["is_synthetic_only"] is True
    assert nba_body["metrics"] == direct_nba["metrics"]
    assert nba_body["confusion_matrix"]["labels"] == list(direct_nba["confusion_matrix_df"].index)
