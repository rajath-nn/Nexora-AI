"""Tests for Phase 8.3 HTML5/CSS3/JS frontend shell, static serving, and dashboard data."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.config import PROJECT_ROOT
from src.db.database import init_db


@pytest.fixture(scope="module")
def frontend_client(tmp_path_factory: pytest.TempPathFactory):
    db_file = tmp_path_factory.mktemp("frontend_db") / "nexora_fe_test.db"
    with TestClient(app) as client:
        app.state.db_path = db_file
        init_db(db_file)
        yield client
    if hasattr(app.state, "db_path"):
        delattr(app.state, "db_path")


def test_root_serves_frontend_shell_with_six_routes(frontend_client: TestClient) -> None:
    res = frontend_client.get("/")
    assert res.status_code == 200
    assert "text/html" in res.headers.get("content-type", "")
    html = res.text
    assert 'id="nx-sidebar"' in html
    assert 'id="nx-main"' in html
    assert "Predict. Personalize. Recommend. Optimize." in html
    for route_hash in (
        "#dashboard",
        "#recommendations",
        "#next-action",
        "#assistant",
        "#ab-testing",
        "#evaluation",
    ):
        assert route_hash in html


def test_css_and_js_assets_load_and_avoid_unsafe_innerhtml(frontend_client: TestClient) -> None:
    css_files = (
        "/assets/css/variables.css",
        "/assets/css/reset.css",
        "/assets/css/layout.css",
        "/assets/css/components.css",
        "/assets/css/dashboard.css",
        "/assets/css/responsive.css",
    )
    for path in css_files:
        res = frontend_client.get(path)
        assert res.status_code == 200, f"Failed to load {path}"
        assert "text/css" in res.headers.get("content-type", "")

    js_files = (
        "/assets/js/api.js",
        "/assets/js/app.js",
        "/assets/js/router.js",
        "/assets/js/state.js",
        "/assets/js/theme.js",
        "/assets/js/components.js",
        "/assets/js/charts.js",
        "/assets/js/views/dashboard.js",
    )
    for path in js_files:
        res = frontend_client.get(path)
        assert res.status_code == 200, f"Failed to load {path}"
        assert "javascript" in res.headers.get("content-type", "").lower()

    # Verify design tokens, responsive rules, and safe DOM construction
    vars_css = (PROJECT_ROOT / "frontend" / "assets" / "css" / "variables.css").read_text(encoding="utf-8")
    resp_css = (PROJECT_ROOT / "frontend" / "assets" / "css" / "responsive.css").read_text(encoding="utf-8")
    comp_js = (PROJECT_ROOT / "frontend" / "assets" / "js" / "components.js").read_text(encoding="utf-8")
    dash_js = (PROJECT_ROOT / "frontend" / "assets" / "js" / "views" / "dashboard.js").read_text(encoding="utf-8")

    assert "--nx-primary: #635bdb;" in vars_css
    assert "768px" in resp_css and "540px" in resp_css
    assert ".innerHTML" not in comp_js
    assert ".innerHTML" not in dash_js


def test_api_routes_not_shadowed_and_dashboard_data_intact(frontend_client: TestClient) -> None:
    assert frontend_client.get("/api/health").status_code == 200

    summary = frontend_client.get("/api/dashboard/summary")
    assert summary.status_code == 200
    s = summary.json()
    assert s["customer_count"] == 4338
    assert s["product_count"] == 3665
    assert s["transaction_count"] == 392690
    assert s["best_model"]["model"] == "Hybrid"

    analytics = frontend_client.get("/api/dashboard/analytics")
    assert analytics.status_code == 200
    a = analytics.json()
    assert len(a["top_products"]) == 10
    assert len(a["top_countries"]) == 10
    assert len(a["model_comparison"]) == 5
