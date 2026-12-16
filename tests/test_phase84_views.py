"""Tests for Phase 8.4 Recommendations & Next-Best-Action frontend assets and API workflows."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.config import PROJECT_ROOT
from src.db.database import init_db


@pytest.fixture(scope="module")
def p84_client(tmp_path_factory: pytest.TempPathFactory):
    db_file = tmp_path_factory.mktemp("p84_db") / "nexora_p84_test.db"
    with TestClient(app) as client:
        app.state.db_path = db_file
        init_db(db_file)
        yield client
    if hasattr(app.state, "db_path"):
        delattr(app.state, "db_path")


def test_phase84_assets_serve_and_safe_dom_enforced(p84_client: TestClient) -> None:
    html = p84_client.get("/").text
    assert "/assets/css/recommendations.css" in html
    assert "/assets/css/next-action.css" in html

    for css_path in ("/assets/css/recommendations.css", "/assets/css/next-action.css"):
        res = p84_client.get(css_path)
        assert res.status_code == 200
        assert "text/css" in res.headers.get("content-type", "")

    for js_path in (
        "/assets/js/views/recommendations.js",
        "/assets/js/views/next-action.js",
        "/assets/js/router.js",
        "/assets/js/charts.js",
        "/assets/js/state.js",
    ):
        res = p84_client.get(js_path)
        assert res.status_code == 200
        assert "javascript" in res.headers.get("content-type", "").lower()
        assert ".innerHTML" not in res.text

    router_js = (PROJECT_ROOT / "frontend" / "assets" / "js" / "router.js").read_text(encoding="utf-8")
    assert "renderRecommendationsView" in router_js
    assert "renderNextActionView" in router_js

    charts_js = (PROJECT_ROOT / "frontend" / "assets" / "js" / "charts.js").read_text(encoding="utf-8")
    assert "...baseXAxis" in charts_js and "...baseYAxis" in charts_js

    dash_js = (PROJECT_ROOT / "frontend" / "assets" / "js" / "views" / "dashboard.js").read_text(encoding="utf-8")
    assert "body.isConnected" in dash_js

    nba_js = (PROJECT_ROOT / "frontend" / "assets" / "js" / "views" / "next-action.js").read_text(encoding="utf-8")
    assert "synthetic browsing and cart-session data" in nba_js


def test_recommendations_workflow_cold_start_and_dedup(p84_client: TestClient) -> None:
    opts = p84_client.get("/api/recommendations/customers?limit=20").json()
    assert len(opts["customers"]) == 20
    assert len(opts["seed_products"]) > 0
    seed_code = opts["seed_products"][0]["stock_code"]

    # Unknown customer cold-start
    prof = p84_client.get("/api/recommendations?customer_id=NEW_CUST_001")
    assert prof.status_code == 200
    assert prof.json()["in_catalog"] is False

    cold_rec = p84_client.post(
        "/api/recommendations",
        json={
            "customer_id": "NEW_CUST_001",
            "model_name": "Content-Based",
            "top_n": 5,
            "seed_stock_code": seed_code,
            "log_impressions": True,
            "session_id": "TEST_P84_S1",
        },
    )
    assert cold_rec.status_code == 200
    body = cold_rec.json()
    assert body["is_fallback"] is True
    assert len(body["recommendations"]) == 5
    assert body["logged_impressions"] == 5

    # Repeat in same session must not duplicate impressions
    dup_rec = p84_client.post(
        "/api/recommendations",
        json={
            "customer_id": "NEW_CUST_001",
            "model_name": "Content-Based",
            "top_n": 5,
            "seed_stock_code": seed_code,
            "log_impressions": True,
            "session_id": "TEST_P84_S1",
        },
    )
    assert dup_rec.status_code == 200
    assert dup_rec.json()["logged_impressions"] == 0


def test_next_action_presets_and_validation_workflow(p84_client: TestClient) -> None:
    presets_res = p84_client.get("/api/next-action/presets")
    assert presets_res.status_code == 200
    presets = presets_res.json()["presets"]
    assert len(presets) >= 4

    for preset_name, feat in presets.items():
        pred_res = p84_client.post("/api/next-action/predict", json=feat)
        assert pred_res.status_code == 200, f"Preset failed: {preset_name}"
        body = pred_res.json()
        assert body["predicted_action"] in body["probabilities"]
        total_prob = sum(item["probability"] for item in body["probabilities_ranked"])
        assert total_prob == pytest.approx(1.0)

    # Invalid step_index and negative view_count
    sample = dict(next(iter(presets.values())))
    assert (
        p84_client.post("/api/next-action/predict", json={**sample, "step_index": 0}).status_code
        == 422
    )
    assert (
        p84_client.post("/api/next-action/predict", json={**sample, "view_count": -1}).status_code
        == 422
    )
