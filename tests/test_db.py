"""Tests for Phase 1 SQLite schema, constraints, validation, and repository operations."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from src.db.database import get_connection, init_db
from src.db.repository import (
    create_experiment,
    get_ab_assignment,
    get_ab_summary,
    get_events,
    get_experiment,
    get_model_runs,
    get_or_create_ab_assignment,
    log_ab_outcome,
    log_event,
    record_model_run,
)


@pytest.fixture()
def db_conn(tmp_path: Path) -> sqlite3.Connection:
    db_file = tmp_path / "test_nexora.db"
    init_db(db_file)
    conn = get_connection(db_file)
    yield conn
    conn.close()


def test_schema_tables_and_foreign_keys_enabled(db_conn: sqlite3.Connection) -> None:
    fk_status = db_conn.execute("PRAGMA foreign_keys;").fetchone()[0]
    assert fk_status == 1

    tables = {
        row["name"]
        for row in db_conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table';"
        ).fetchall()
    }
    expected = {
        "experiments",
        "ab_assignments",
        "events",
        "ab_outcomes",
        "model_runs",
    }
    assert expected.issubset(tables)


def test_sticky_ab_assignment_and_outcomes(db_conn: sqlite3.Connection) -> None:
    exp = create_experiment(
        db_conn,
        experiment_name="hybrid_vs_popularity",
        description="Compare hybrid recommender against popularity baseline",
        variants=("control", "treatment"),
    )
    assert exp["experiment_name"] == "hybrid_vs_popularity"
    assert exp["variants"] == ["control", "treatment"]

    first = get_or_create_ab_assignment(db_conn, "12345", "hybrid_vs_popularity", "treatment")
    second = get_or_create_ab_assignment(db_conn, "12345", "hybrid_vs_popularity", "control")
    assert first["variant"] == "treatment"
    assert second["variant"] == "treatment"

    fetched = get_ab_assignment(db_conn, "12345", "hybrid_vs_popularity")
    assert fetched is not None
    assert fetched["variant"] == "treatment"

    log_ab_outcome(db_conn, "hybrid_vs_popularity", "12345", "treatment", "impression", 1.0)
    log_ab_outcome(db_conn, "hybrid_vs_popularity", "12345", "treatment", "click", 1.0)
    log_ab_outcome(db_conn, "hybrid_vs_popularity", "12345", "treatment", "add_to_cart", 1.0)
    log_ab_outcome(db_conn, "hybrid_vs_popularity", "12345", "treatment", "purchase", 49.99)

    summary = get_ab_summary(db_conn, "hybrid_vs_popularity")
    by_type = {row["event_type"]: row for row in summary}
    assert by_type["impression"]["event_count"] == 1
    assert by_type["click"]["event_count"] == 1
    assert by_type["add_to_cart"]["event_count"] == 1
    assert by_type["purchase"]["total_value"] == pytest.approx(49.99)


def test_foreign_key_enforcement(db_conn: sqlite3.Connection) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        get_or_create_ab_assignment(db_conn, "999", "nonexistent_exp", "control")

    create_experiment(db_conn, "exp_1")
    with pytest.raises(sqlite3.IntegrityError):
        log_ab_outcome(db_conn, "exp_1", "unassigned_user", "control", "impression", 1.0)


def test_event_logging_separates_real_and_synthetic(db_conn: sqlite3.Connection) -> None:
    log_event(
        db_conn,
        customer_id="17850",
        event_type="purchase",
        is_synthetic=False,
        stock_code="85123A",
        metadata={"source": "uci_online_retail"},
    )
    log_event(
        db_conn,
        customer_id="17850",
        event_type="add_to_cart",
        is_synthetic=True,
        session_id="sess_001",
        stock_code="85123A",
        metadata={"source": "synthetic_session_generator"},
    )

    real_events = get_events(db_conn, is_synthetic=False)
    synthetic_events = get_events(db_conn, is_synthetic=True)

    assert len(real_events) == 1
    assert real_events[0]["event_type"] == "purchase"
    assert real_events[0]["is_synthetic"] is False

    assert len(synthetic_events) == 1
    assert synthetic_events[0]["event_type"] == "add_to_cart"
    assert synthetic_events[0]["is_synthetic"] is True


def test_model_run_persistence_and_validation(db_conn: sqlite3.Connection) -> None:
    run_id = record_model_run(
        db_conn,
        model_name="TruncatedSVD",
        dataset_scope="real_uci",
        metrics={"precision_at_10": 0.142, "ndcg_at_10": 0.189, "rmse": 0.84},
        split_strategy="chronological",
        artifact_path="models/svd.joblib",
    )
    assert run_id > 0

    runs = get_model_runs(db_conn, dataset_scope="real_uci")
    assert len(runs) == 1
    assert runs[0]["metrics"]["precision_at_10"] == pytest.approx(0.142)
    assert runs[0]["split_strategy"] == "chronological"


def test_input_validation_errors(db_conn: sqlite3.Connection) -> None:
    with pytest.raises(ValueError):
        log_event(db_conn, customer_id="  ", event_type="click", is_synthetic=True)

    with pytest.raises(ValueError):
        log_event(db_conn, customer_id="100", event_type="invalid_event", is_synthetic=True)

    with pytest.raises(ValueError):
        record_model_run(
            db_conn,
            model_name="RF",
            dataset_scope="unknown_scope",
            metrics={"f1": 0.8},
        )

    assert get_experiment(db_conn, "does_not_exist") is None
