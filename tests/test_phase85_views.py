"""Tests for Phase 8.5 AI Assistant, A/B Testing, Model Evaluation, and Phase 8.4 fixes."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.config import PROJECT_ROOT
from src.db.database import init_db


@pytest.fixture(scope="module")
def p85_client(tmp_path_factory: pytest.TempPathFactory):
    db_file = tmp_path_factory.mktemp("p85_db") / "nexora_p85_test.db"
    with TestClient(app) as client:
        app.state.db_path = db_file
        init_db(db_file)
        yield client
    if hasattr(app.state, "db_path"):
        delattr(app.state, "db_path")


def test_phase85_assets_router_and_phase84_fixes(p85_client: TestClient) -> None:
    html = p85_client.get("/").text
    for css_path in (
        "/assets/css/assistant.css",
        "/assets/css/ab-testing.css",
        "/assets/css/evaluation.css",
    ):
        assert css_path in html
        res = p85_client.get(css_path)
        assert res.status_code == 200
        assert "text/css" in res.headers.get("content-type", "")

    for js_path in (
        "/assets/js/views/assistant.js",
        "/assets/js/views/ab-testing.js",
        "/assets/js/views/evaluation.js",
        "/assets/js/router.js",
    ):
        res = p85_client.get(js_path)
        assert res.status_code == 200
        assert "javascript" in res.headers.get("content-type", "").lower()
        assert ".innerHTML" not in res.text

    router_js = (PROJECT_ROOT / "frontend" / "assets" / "js" / "router.js").read_text(encoding="utf-8")
    for fn_name in ("renderAssistantView", "renderAbTestingView", "renderEvaluationView"):
        assert fn_name in router_js

    # Phase 8.4 audit fixes verified in source
    rec_js = (PROJECT_ROOT / "frontend" / "assets" / "js" / "views" / "recommendations.js").read_text(encoding="utf-8")
    assert "profileRequestSeq" in rec_js
    assert "reqId !== profileRequestSeq" in rec_js

    nba_js = (PROJECT_ROOT / "frontend" / "assets" / "js" / "views" / "next-action.js").read_text(encoding="utf-8")
    assert "rawText === ''" in nba_js
    assert "Number.isFinite(Number(r.probability))" in nba_js
    assert "Number.isFinite(Number(rawConf))" in nba_js


def test_assistant_api_workflow(p85_client: TestClient) -> None:
    # Empty question rejected
    assert p85_client.post("/api/assistant/chat", json={"question": "   "}).status_code == 422

    # Guest query
    guest = p85_client.post(
        "/api/assistant/chat",
        json={"question": "white metal lantern", "customer_id": None, "top_k": 3},
    )
    assert guest.status_code == 200
    g_body = guest.json()
    assert g_body["answer"]
    assert len(g_body["retrieved_products"]) > 0
    assert g_body["retrieval_method"] == "tfidf"

    # Personalized query
    pers = p85_client.post(
        "/api/assistant/chat",
        json={"question": "jumbo bag", "customer_id": "17850", "top_k": 3},
    )
    assert pers.status_code == 200
    p_body = pers.json()
    assert p_body["recommendation_type"] == "personalized"
    assert len(p_body["recommended_products"]) > 0


def test_ab_testing_api_workflow_and_safety(p85_client: TestClient) -> None:
    assert p85_client.get("/api/experiments").status_code == 200

    created = p85_client.post(
        "/api/experiments",
        json={
            "experiment_name": "p85_ui_exp",
            "description": "Control vs Treatment",
            "variants": ["control", "treatment"],
        },
    )
    assert created.status_code == 201

    assigned = p85_client.post(
        "/api/experiments/assign",
        json={"experiment_name": "p85_ui_exp", "customer_id": "P85_CUST_1"},
    )
    assert assigned.status_code == 200
    variant = assigned.json()["variant"]

    # Real event blocked
    assert (
        p85_client.post(
            "/api/experiments/events",
            json={
                "experiment_name": "p85_ui_exp",
                "customer_id": "P85_CUST_1",
                "event_type": "impression",
                "is_synthetic": False,
            },
        ).status_code
        == 403
    )

    # Impression -> Purchase
    assert (
        p85_client.post(
            "/api/experiments/events",
            json={
                "experiment_name": "p85_ui_exp",
                "customer_id": "P85_CUST_1",
                "event_type": "impression",
                "is_synthetic": True,
            },
        ).status_code
        == 201
    )
    purch = p85_client.post(
        "/api/experiments/events",
        json={
            "experiment_name": "p85_ui_exp",
            "customer_id": "P85_CUST_1",
            "event_type": "purchase",
            "is_synthetic": True,
            "revenue": 42.0,
        },
    )
    assert purch.status_code == 201
    assert purch.json()["revenue_label"] == "unverified_demo_revenue"

    res = p85_client.get("/api/experiments/p85_ui_exp/results?is_synthetic=true")
    assert res.status_code == 200
    r_body = res.json()
    assert r_body["variants"][variant]["purchases"] == 1
    assert r_body["comparison"]["sample_size_warning"] is True


def test_evaluation_api_workflow(p85_client: TestClient) -> None:
    rec = p85_client.get("/api/evaluation/recommendations")
    assert rec.status_code == 200
    rec_body = rec.json()
    assert rec_body["dataset_scope"] == "real_uci"
    assert len(rec_body["results"]) == 5
    assert rec_body["best_by_metric"]["ndcg_at_k"]["model"] == "Hybrid"
    assert rec_body["svd_reconstruction_metrics"] is not None

    nba = p85_client.get("/api/evaluation/next-action")
    assert nba.status_code == 200
    nba_body = nba.json()
    assert nba_body["is_synthetic_only"] is True
    cm = nba_body["confusion_matrix"]
    assert len(cm["matrix"]) == len(cm["labels"])
    assert len(nba_body["per_class_metrics"]) == len(cm["labels"])
