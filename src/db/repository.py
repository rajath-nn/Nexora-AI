"""Validated CRUD repository operations for NEXORA AI SQLite persistence."""

from __future__ import annotations

import json
import math
import sqlite3
from datetime import datetime, timezone
from typing import Any, Iterable

from src.config import VALID_AB_OUTCOME_TYPES, VALID_DATASET_SCOPES, VALID_EVENT_TYPES


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _require_non_empty(value: str, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string.")
    return value.strip()


def create_experiment(
    conn: sqlite3.Connection,
    experiment_name: str,
    description: str = "",
    variants: Iterable[str] = ("control", "treatment"),
    status: str = "active",
) -> dict[str, Any]:
    """Create or return an existing A/B experiment definition."""
    name = _require_non_empty(experiment_name, "experiment_name")
    variant_list = [v.strip() for v in variants if isinstance(v, str) and v.strip()]
    if len(variant_list) < 2:
        raise ValueError("variants must contain at least two non-empty variant names.")
    if status not in ("active", "paused", "completed"):
        raise ValueError("status must be one of: active, paused, completed.")

    created_at = _utc_now_iso()
    conn.execute(
        """
        INSERT OR IGNORE INTO experiments (experiment_name, description, variants_json, status, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (name, description.strip(), json.dumps(variant_list), status, created_at),
    )
    conn.commit()
    row = get_experiment(conn, name)
    assert row is not None
    return row


def get_experiment(conn: sqlite3.Connection, experiment_name: str) -> dict[str, Any] | None:
    """Fetch an experiment by name."""
    name = _require_non_empty(experiment_name, "experiment_name")
    row = conn.execute(
        "SELECT * FROM experiments WHERE experiment_name = ?",
        (name,),
    ).fetchone()
    if row is None:
        return None
    result = dict(row)
    result["variants"] = json.loads(result.pop("variants_json"))
    return result


def get_or_create_ab_assignment(
    conn: sqlite3.Connection,
    customer_id: str,
    experiment_name: str,
    variant: str,
) -> dict[str, Any]:
    """Persistently assign a customer to an experiment variant (sticky on repeat calls)."""
    cid = _require_non_empty(customer_id, "customer_id")
    exp = _require_non_empty(experiment_name, "experiment_name")
    var = _require_non_empty(variant, "variant")

    existing = get_ab_assignment(conn, cid, exp)
    if existing is not None:
        return existing

    assigned_at = _utc_now_iso()
    conn.execute(
        """
        INSERT INTO ab_assignments (customer_id, experiment_name, variant, assigned_at)
        VALUES (?, ?, ?, ?)
        """,
        (cid, exp, var, assigned_at),
    )
    conn.commit()
    created = get_ab_assignment(conn, cid, exp)
    assert created is not None
    return created


def get_ab_assignment(
    conn: sqlite3.Connection,
    customer_id: str,
    experiment_name: str,
) -> dict[str, Any] | None:
    """Retrieve a customer's persistent A/B assignment for an experiment."""
    cid = _require_non_empty(customer_id, "customer_id")
    exp = _require_non_empty(experiment_name, "experiment_name")
    row = conn.execute(
        """
        SELECT * FROM ab_assignments
        WHERE customer_id = ? AND experiment_name = ?
        """,
        (cid, exp),
    ).fetchone()
    return dict(row) if row is not None else None


def log_event(
    conn: sqlite3.Connection,
    customer_id: str,
    event_type: str,
    is_synthetic: bool,
    session_id: str | None = None,
    stock_code: str | None = None,
    experiment_name: str | None = None,
    variant: str | None = None,
    metadata: dict[str, Any] | None = None,
    timestamp: str | None = None,
    commit: bool = True,
) -> int:
    """Insert an interaction event explicitly tagged as real or synthetic."""
    cid = _require_non_empty(customer_id, "customer_id")
    if event_type not in VALID_EVENT_TYPES:
        raise ValueError(f"event_type must be one of {VALID_EVENT_TYPES}, got {event_type!r}.")
    if not isinstance(is_synthetic, bool):
        raise ValueError("is_synthetic must be a boolean.")

    ts = timestamp or _utc_now_iso()
    meta_json = json.dumps(metadata or {})
    cursor = conn.execute(
        """
        INSERT INTO events (
            timestamp, customer_id, session_id, stock_code, event_type,
            is_synthetic, experiment_name, variant, metadata_json
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            ts,
            cid,
            session_id,
            stock_code,
            event_type,
            1 if is_synthetic else 0,
            experiment_name,
            variant,
            meta_json,
        ),
    )
    if commit:
        conn.commit()
    return int(cursor.lastrowid)


def get_events(
    conn: sqlite3.Connection,
    customer_id: str | None = None,
    event_type: str | None = None,
    is_synthetic: bool | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    """Query logged events with optional filtering by customer, type, and synthetic flag."""
    if limit <= 0:
        raise ValueError("limit must be positive.")

    clauses: list[str] = []
    params: list[Any] = []
    if customer_id is not None:
        clauses.append("customer_id = ?")
        params.append(_require_non_empty(customer_id, "customer_id"))
    if event_type is not None:
        if event_type not in VALID_EVENT_TYPES:
            raise ValueError(f"Invalid event_type: {event_type!r}")
        clauses.append("event_type = ?")
        params.append(event_type)
    if is_synthetic is not None:
        clauses.append("is_synthetic = ?")
        params.append(1 if is_synthetic else 0)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(limit)
    rows = conn.execute(
        f"SELECT * FROM events {where_sql} ORDER BY id DESC LIMIT ?",
        params,
    ).fetchall()

    results: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        item["is_synthetic"] = bool(item["is_synthetic"])
        item["metadata"] = json.loads(item.pop("metadata_json"))
        results.append(item)
    return results


def log_ab_outcome(
    conn: sqlite3.Connection,
    experiment_name: str,
    customer_id: str,
    variant: str,
    event_type: str,
    metric_value: float = 1.0,
    recorded_at: str | None = None,
    commit: bool = True,
) -> int:
    """Log an A/B test outcome (impression, click, add_to_cart, or purchase)."""
    exp = _require_non_empty(experiment_name, "experiment_name")
    cid = _require_non_empty(customer_id, "customer_id")
    var = _require_non_empty(variant, "variant")
    if event_type not in VALID_AB_OUTCOME_TYPES:
        raise ValueError(
            f"event_type must be one of {VALID_AB_OUTCOME_TYPES}, got {event_type!r}."
        )
    if not isinstance(metric_value, (int, float)) or not math.isfinite(metric_value):
        raise ValueError("metric_value must be a finite number.")

    ts = recorded_at or _utc_now_iso()
    cursor = conn.execute(
        """
        INSERT INTO ab_outcomes (
            experiment_name, customer_id, variant, event_type, metric_value, recorded_at
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (exp, cid, var, event_type, float(metric_value), ts),
    )
    if commit:
        conn.commit()
    return int(cursor.lastrowid)


def get_ab_summary(conn: sqlite3.Connection, experiment_name: str) -> list[dict[str, Any]]:
    """Return aggregated counts, unique users, and total value per variant and event_type."""
    exp = _require_non_empty(experiment_name, "experiment_name")
    rows = conn.execute(
        """
        SELECT
            variant,
            event_type,
            COUNT(*) AS event_count,
            COUNT(DISTINCT customer_id) AS unique_customers,
            SUM(metric_value) AS total_value
        FROM ab_outcomes
        WHERE experiment_name = ?
        GROUP BY variant, event_type
        ORDER BY variant, event_type
        """,
        (exp,),
    ).fetchall()
    return [dict(row) for row in rows]


def record_model_run(
    conn: sqlite3.Connection,
    model_name: str,
    dataset_scope: str,
    metrics: dict[str, Any],
    split_strategy: str = "chronological",
    artifact_path: str | None = None,
    run_timestamp: str | None = None,
) -> int:
    """Persist measured model evaluation metrics with explicit dataset scope."""
    name = _require_non_empty(model_name, "model_name")
    if dataset_scope not in VALID_DATASET_SCOPES:
        raise ValueError(
            f"dataset_scope must be one of {VALID_DATASET_SCOPES}, got {dataset_scope!r}."
        )
    if not isinstance(metrics, dict) or not metrics:
        raise ValueError("metrics must be a non-empty dictionary.")

    ts = run_timestamp or _utc_now_iso()
    cursor = conn.execute(
        """
        INSERT INTO model_runs (
            model_name, run_timestamp, dataset_scope, split_strategy, metrics_json, artifact_path
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (name, ts, dataset_scope, split_strategy, json.dumps(metrics), artifact_path),
    )
    conn.commit()
    return int(cursor.lastrowid)


def get_model_runs(
    conn: sqlite3.Connection,
    model_name: str | None = None,
    dataset_scope: str | None = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    """Retrieve recorded model evaluation runs."""
    if limit <= 0:
        raise ValueError("limit must be positive.")

    clauses: list[str] = []
    params: list[Any] = []
    if model_name is not None:
        clauses.append("model_name = ?")
        params.append(_require_non_empty(model_name, "model_name"))
    if dataset_scope is not None:
        if dataset_scope not in VALID_DATASET_SCOPES:
            raise ValueError(f"Invalid dataset_scope: {dataset_scope!r}")
        clauses.append("dataset_scope = ?")
        params.append(dataset_scope)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(limit)
    rows = conn.execute(
        f"SELECT * FROM model_runs {where_sql} ORDER BY id DESC LIMIT ?",
        params,
    ).fetchall()

    results: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        item["metrics"] = json.loads(item.pop("metrics_json"))
        results.append(item)
    return results
