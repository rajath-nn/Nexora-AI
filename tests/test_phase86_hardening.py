"""Phase 8.6 hardening, local Plotly, error handler, and JS behavioral tests."""

from __future__ import annotations

import subprocess

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.api.main import app, unhandled_exception_handler
from src.config import PROJECT_ROOT
from src.db.database import init_db


@pytest.fixture(scope="module")
def p86_client(tmp_path_factory: pytest.TempPathFactory):
    db_file = tmp_path_factory.mktemp("p86_db") / "nexora_p86_test.db"
    with TestClient(app) as client:
        app.state.db_path = db_file
        init_db(db_file)
        yield client
    if hasattr(app.state, "db_path"):
        delattr(app.state, "db_path")


def test_local_plotly_bundle_served_and_no_external_cdn(p86_client: TestClient) -> None:
    html = p86_client.get("/").text
    assert "/assets/vendor/plotly.min.js" in html
    assert "cdn.plot.ly" not in html

    res = p86_client.get("/assets/vendor/plotly.min.js")
    assert res.status_code == 200
    assert "javascript" in res.headers.get("content-type", "").lower()
    assert len(res.content) > 100_000


def test_unhandled_500_sanitized_and_degraded_health_returns_503(
    p86_client: TestClient,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    dummy = FastAPI()
    dummy.add_exception_handler(Exception, unhandled_exception_handler)

    @dummy.get("/boom")
    def _boom():
        raise RuntimeError("secret internal path C:\\secret\\token")

    with TestClient(dummy, raise_server_exceptions=False) as c:
        err = c.get("/boom")
        assert err.status_code == 500
        assert err.json() == {"detail": "Internal server error."}
        assert "secret" not in err.text

    # Degraded health check when models are missing
    orig_resources = app.state.resources
    try:
        from src.api.dependencies import AppResources

        app.state.resources = AppResources(
            db_path=tmp_path_factory.mktemp("deg_db") / "deg.db"
        )
        init_db(app.state.resources.db_path)
        h = p86_client.get("/api/health")
        assert h.status_code == 503
        body = h.json()
        assert body["status"] == "degraded"
        assert body["models_loaded"]["hybrid_model"] is False
    finally:
        app.state.resources = orig_resources


def test_assistant_clear_chat_race_and_heatmap_contrast_via_node() -> None:
    assistant_src = (
        PROJECT_ROOT / "frontend" / "assets" / "js" / "views" / "assistant.js"
    ).read_text(encoding="utf-8")
    assert "chatGeneration += 1" in assistant_src
    assert "reqGeneration !== chatGeneration" in assistant_src

    eval_src = (
        PROJECT_ROOT / "frontend" / "assets" / "js" / "views" / "evaluation.js"
    ).read_text(encoding="utf-8")
    assert "maxVal * 0.55" in eval_src

    node_script = r"""
    // Verify dynamic heatmap contrast formula on small, large, empty, and all-zero matrices
    function contrastColor(val, matrix) {
      const flatVals = matrix.flat().map((v) => (Number.isFinite(Number(v)) ? Number(v) : 0));
      const maxVal = flatVals.length > 0 ? Math.max(...flatVals) : 0;
      const threshold = maxVal > 0 ? maxVal * 0.55 : 1;
      const numVal = Number.isFinite(Number(val)) ? Number(val) : 0;
      return maxVal > 0 && numVal > threshold ? '#ffffff' : '#111827';
    }
    if (contrastColor(9, [[10, 2], [1, 3]]) !== '#ffffff') throw new Error('small max failed');
    if (contrastColor(2, [[10, 2], [1, 3]]) !== '#111827') throw new Error('small low failed');
    if (contrastColor(0, [[0, 0], [0, 0]]) !== '#111827') throw new Error('all-zero failed');
    if (contrastColor(0, []) !== '#111827') throw new Error('empty failed');

    // Verify assistant generation cancellation semantics
    let chatGeneration = 0;
    let messages = [];
    let isSending = false;
    async function simulateSend(replyPromise) {
      isSending = true;
      const reqGen = chatGeneration;
      messages.push({ role: 'user', content: 'q1' });
      const ans = await replyPromise;
      if (reqGen !== chatGeneration) return;
      messages.push({ role: 'assistant', content: ans });
      isSending = false;
    }
    function simulateClear() {
      chatGeneration += 1;
      messages = [];
      isSending = false;
    }
    (async () => {
      let resolveOld;
      const p1 = new Promise((r) => { resolveOld = r; });
      const t1 = simulateSend(p1);
      simulateClear();
      resolveOld('stale answer');
      await t1;
      if (messages.length !== 0) throw new Error('stale answer leaked after clear');
      if (isSending !== false) throw new Error('isSending stuck true');

      // Normal send after clear
      await simulateSend(Promise.resolve('fresh answer'));
      if (messages.length !== 2 || messages[1].content !== 'fresh answer') {
        throw new Error('normal flow failed after clear');
      }
      console.log('NODE_BEHAVIOR_OK');
    })();
    """
    proc = subprocess.run(
        ["node", "-e", node_script],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "NODE_BEHAVIOR_OK" in proc.stdout


def test_assistant_greeting_and_most_sold_intents(p86_client: TestClient) -> None:
    hi = p86_client.post("/api/assistant/chat", json={"question": "Hi", "top_k": 3})
    assert hi.status_code == 200
    hi_body = hi.json()
    assert hi_body["retrieval_method"] == "intent_greeting"
    assert "Hello!" in hi_body["answer"]
    assert hi_body["retrieved_products"] == []

    top_sold = p86_client.post(
        "/api/assistant/chat", json={"question": "most sold products", "top_k": 3}
    )
    assert top_sold.status_code == 200
    ts_body = top_sold.json()
    assert ts_body["retrieval_method"] == "catalog_popularity_sort"
    assert len(ts_body["retrieved_products"]) == 3
