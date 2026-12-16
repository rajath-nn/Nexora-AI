"""Tests for Phase 4 SQLite-backed A/B testing engine and statistical metrics."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from src.db.database import get_connection, init_db
from src.utils.ab_testing import (
    assign_customer_variant,
    compute_ab_metrics,
    ensure_ab_experiment,
    log_ab_event,
)


@pytest.fixture()
def ab_conn(tmp_path: Path) -> sqlite3.Connection:
    db_file = tmp_path / "test_ab.db"
    init_db(db_file)
    conn = get_connection(db_file)
    yield conn
    conn.close()


def test_persistent_assignment_and_validation(ab_conn: sqlite3.Connection) -> None:
    ensure_ab_experiment(ab_conn, "rec_algo_v1")

    a1 = assign_customer_variant(ab_conn, "SYN_CUST_0001", "rec_algo_v1", forced_variant="treatment")
    # Repeat call must keep the first persisted variant even if forced_variant differs
    a2 = assign_customer_variant(ab_conn, "SYN_CUST_0001", "rec_algo_v1", forced_variant="control")
    assert a1["variant"] == "treatment"
    assert a2["variant"] == "treatment"

    with pytest.raises(ValueError, match="Invalid variant"):
        assign_customer_variant(ab_conn, "SYN_CUST_0002", "rec_algo_v1", forced_variant="bogus")

    with pytest.raises(ValueError, match="does not exist"):
        assign_customer_variant(ab_conn, "SYN_CUST_0002", "unknown_exp")


def test_funnel_tracking_revenue_and_real_vs_synthetic_separation(ab_conn: sqlite3.Connection) -> None:
    ensure_ab_experiment(ab_conn, "rec_algo_v1")

    # Control customer (synthetic)
    assign_customer_variant(ab_conn, "SYN_CUST_0001", "rec_algo_v1", forced_variant="control")
    log_ab_event(ab_conn, "rec_algo_v1", "SYN_CUST_0001", "impression", is_synthetic=True, session_id="S1", stock_code="P1")
    log_ab_event(ab_conn, "rec_algo_v1", "SYN_CUST_0001", "click", is_synthetic=True, session_id="S1", stock_code="P1")

    # Treatment customer (synthetic)
    assign_customer_variant(ab_conn, "SYN_CUST_0002", "rec_algo_v1", forced_variant="treatment")
    log_ab_event(ab_conn, "rec_algo_v1", "SYN_CUST_0002", "impression", is_synthetic=True, session_id="S2", stock_code="P2")
    log_ab_event(ab_conn, "rec_algo_v1", "SYN_CUST_0002", "click", is_synthetic=True, session_id="S2", stock_code="P2")
    log_ab_event(ab_conn, "rec_algo_v1", "SYN_CUST_0002", "add_to_cart", is_synthetic=True, session_id="S2", stock_code="P2")
    log_ab_event(
        ab_conn, "rec_algo_v1", "SYN_CUST_0002", "purchase",
        is_synthetic=True, session_id="S2", stock_code="P2", revenue=25.50
    )

    # Real customer (non-synthetic)
    assign_customer_variant(ab_conn, "17850", "rec_algo_v1", forced_variant="control")
    log_ab_event(ab_conn, "rec_algo_v1", "17850", "impression", is_synthetic=False, stock_code="P1")

    synth_metrics = compute_ab_metrics(ab_conn, "rec_algo_v1", is_synthetic=True, min_sample_size=30)
    assert synth_metrics["data_scope"] == "synthetic_only"
    assert synth_metrics["variants"]["control"]["exposed_customers"] == 1
    assert synth_metrics["variants"]["control"]["ctr"] == pytest.approx(1.0)
    assert synth_metrics["variants"]["control"]["purchase_conversion_rate"] == pytest.approx(0.0)

    trt = synth_metrics["variants"]["treatment"]
    assert trt["exposed_customers"] == 1
    assert trt["add_to_cart_rate"] == pytest.approx(1.0)
    assert trt["purchase_conversion_rate"] == pytest.approx(1.0)
    assert trt["revenue_per_exposed_customer"] == pytest.approx(25.50)

    comp = synth_metrics["comparison"]
    assert comp["sample_size_warning"] is True
    assert comp["statistical_test"]["test_used"] == "fisher_exact"
    assert comp["relative_uplift"] is None  # control rate is 0.0

    real_metrics = compute_ab_metrics(ab_conn, "rec_algo_v1", is_synthetic=False)
    assert real_metrics["data_scope"] == "real_only"
    assert real_metrics["variants"]["control"]["exposed_customers"] == 1
    assert real_metrics["variants"]["treatment"]["exposed_customers"] == 0


def test_zero_denominator_and_large_sample_z_test(ab_conn: sqlite3.Connection) -> None:
    ensure_ab_experiment(ab_conn, "exp_large")

    # Empty experiment -> zero denominators handled safely
    empty_res = compute_ab_metrics(ab_conn, "exp_large", is_synthetic=True)
    assert empty_res["variants"]["control"]["ctr"] == 0.0
    assert empty_res["comparison"]["statistical_test"]["p_value"] is None

    # Populate 40 control (4 conversions) and 40 treatment (12 conversions)
    for i in range(40):
        cid_c = f"SYN_C_{i}"
        assign_customer_variant(ab_conn, cid_c, "exp_large", forced_variant="control")
        log_ab_event(ab_conn, "exp_large", cid_c, "impression", is_synthetic=True)
        if i < 4:
            log_ab_event(ab_conn, "exp_large", cid_c, "purchase", is_synthetic=True, revenue=10.0)

        cid_t = f"SYN_T_{i}"
        assign_customer_variant(ab_conn, cid_t, "exp_large", forced_variant="treatment")
        log_ab_event(ab_conn, "exp_large", cid_t, "impression", is_synthetic=True)
        if i < 12:
            log_ab_event(ab_conn, "exp_large", cid_t, "purchase", is_synthetic=True, revenue=10.0)

    res = compute_ab_metrics(ab_conn, "exp_large", is_synthetic=True, min_sample_size=30)
    comp = res["comparison"]
    assert comp["sample_size_warning"] is False
    assert comp["control_conversion_rate"] == pytest.approx(0.10)
    assert comp["treatment_conversion_rate"] == pytest.approx(0.30)
    assert comp["absolute_conversion_diff"] == pytest.approx(0.20)
    assert comp["relative_uplift"] == pytest.approx(2.0)
    assert comp["statistical_test"]["test_used"] == "two_proportion_z_test"
    assert comp["statistical_test"]["p_value"] < 0.05


def test_atomic_ab_event_logging_rollback(ab_conn: sqlite3.Connection, monkeypatch: pytest.MonkeyPatch) -> None:
    ensure_ab_experiment(ab_conn, "atomic_exp")
    assign_customer_variant(ab_conn, "SYN_CUST_99", "atomic_exp", forced_variant="control")

    import src.utils.ab_testing as ab_mod

    def _fail_outcome(*args, **kwargs):
        raise RuntimeError("Simulated outcome insert failure")

    monkeypatch.setattr(ab_mod, "log_ab_outcome", _fail_outcome)

    with pytest.raises(RuntimeError, match="Simulated outcome insert failure"):
        log_ab_event(
            ab_conn,
            "atomic_exp",
            "SYN_CUST_99",
            "impression",
            is_synthetic=True,
            stock_code="P1",
        )

    # Both events and ab_outcomes must be rolled back cleanly
    evt_count = ab_conn.execute(
        "SELECT COUNT(*) FROM events WHERE experiment_name = 'atomic_exp'"
    ).fetchone()[0]
    out_count = ab_conn.execute(
        "SELECT COUNT(*) FROM ab_outcomes WHERE experiment_name = 'atomic_exp'"
    ).fetchone()[0]
    assert evt_count == 0
    assert out_count == 0
