"""Backend integration service for the A/B Testing Streamlit page (Phase 6.2.4)."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
import json
import sqlite3
from pathlib import Path
from typing import Any, Iterable

import pandas as pd

from src.config import DB_PATH, VALID_AB_OUTCOME_TYPES
from src.db.database import init_db, managed_connection
from src.db.repository import get_ab_assignment, get_experiment
from src.utils.ab_testing import (
    assign_customer_variant,
    compute_ab_metrics,
    ensure_ab_experiment,
    log_ab_event,
)


@contextmanager
def _open_db(db_path: Path | str = DB_PATH) -> Iterator[sqlite3.Connection]:
    init_db(db_path)
    with managed_connection(db_path) as conn:
        yield conn


def get_overview_stats(db_path: Path | str = DB_PATH) -> dict[str, int]:
    """Return high-level experiment, assignment, and A/B event counts from SQLite."""
    with _open_db(db_path) as conn:
        total_exp = int(conn.execute("SELECT COUNT(*) FROM experiments").fetchone()[0])
        active_exp = int(
            conn.execute("SELECT COUNT(*) FROM experiments WHERE status = 'active'").fetchone()[0]
        )
        total_assign = int(conn.execute("SELECT COUNT(*) FROM ab_assignments").fetchone()[0])
        total_events = int(
            conn.execute(
                "SELECT COUNT(*) FROM events WHERE experiment_name IS NOT NULL"
            ).fetchone()[0]
        )
        synth_events = int(
            conn.execute(
                "SELECT COUNT(*) FROM events WHERE experiment_name IS NOT NULL AND is_synthetic = 1"
            ).fetchone()[0]
        )
        real_events = int(
            conn.execute(
                "SELECT COUNT(*) FROM events WHERE experiment_name IS NOT NULL AND is_synthetic = 0"
            ).fetchone()[0]
        )
    return {
        "total_experiments": total_exp,
        "active_experiments": active_exp,
        "total_assignments": total_assign,
        "total_ab_events": total_events,
        "synthetic_ab_events": synth_events,
        "real_ab_events": real_events,
    }


def list_experiments(db_path: Path | str = DB_PATH) -> list[dict[str, Any]]:
    """List all experiments stored in SQLite ordered newest first."""
    with _open_db(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM experiments ORDER BY created_at DESC, experiment_name ASC"
        ).fetchall()
    results: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        item["variants"] = json.loads(item.pop("variants_json"))
        results.append(item)
    return results


def create_new_experiment(
    experiment_name: str,
    description: str = "",
    variants: Iterable[str] = ("control", "treatment"),
    db_path: Path | str = DB_PATH,
) -> dict[str, Any]:
    """Create a new active experiment, rejecting duplicates or invalid variant lists."""
    if not isinstance(experiment_name, str) or not experiment_name.strip():
        raise ValueError("Experiment name must be a non-empty string.")
    clean_name = experiment_name.strip()

    clean_variants = [v.strip() for v in variants if isinstance(v, str) and v.strip()]
    # Preserve order while checking uniqueness
    unique_variants = list(dict.fromkeys(clean_variants))
    if len(unique_variants) < 2:
        raise ValueError("Provide at least two distinct non-empty variant names.")

    with _open_db(db_path) as conn:
        if get_experiment(conn, clean_name) is not None:
            raise ValueError(f"Experiment '{clean_name}' already exists.")
        return ensure_ab_experiment(
            conn,
            experiment_name=clean_name,
            description=description.strip(),
            variants=tuple(unique_variants),
        )


def assign_variant_for_customer(
    experiment_name: str,
    customer_id: str,
    forced_variant: str | None = None,
    db_path: Path | str = DB_PATH,
) -> dict[str, Any]:
    """Assign or retrieve a customer's sticky variant for an experiment."""
    if not isinstance(customer_id, str) or not customer_id.strip():
        raise ValueError("Customer ID must be a non-empty string.")
    clean_cid = customer_id.strip()

    with _open_db(db_path) as conn:
        existing = get_ab_assignment(conn, clean_cid, experiment_name)
        was_existing = existing is not None
        assignment = assign_customer_variant(
            conn,
            customer_id=clean_cid,
            experiment_name=experiment_name,
            forced_variant=forced_variant,
        )
    return {
        **assignment,
        "was_existing": was_existing,
    }


def log_demo_ab_event(
    experiment_name: str,
    customer_id: str,
    event_type: str,
    is_synthetic: bool = True,
    session_id: str | None = None,
    stock_code: str | None = None,
    revenue: float = 0.0,
    db_path: Path | str = DB_PATH,
) -> dict[str, Any]:
    """Log an A/B event while enforcing assignment and impression-first funnel ordering."""
    if event_type not in VALID_AB_OUTCOME_TYPES:
        raise ValueError(
            f"event_type must be one of {VALID_AB_OUTCOME_TYPES}, got {event_type!r}."
        )
    if not isinstance(customer_id, str) or not customer_id.strip():
        raise ValueError("Customer ID must be a non-empty string.")
    clean_cid = customer_id.strip()

    with _open_db(db_path) as conn:
        if get_experiment(conn, experiment_name) is None:
            raise ValueError(f"Experiment '{experiment_name}' does not exist.")
        if get_ab_assignment(conn, clean_cid, experiment_name) is None:
            raise ValueError(
                f"Customer '{clean_cid}' is not assigned to '{experiment_name}'. "
                "Assign a variant first."
            )

        if event_type != "impression":
            has_impression = conn.execute(
                """
                SELECT 1 FROM events
                WHERE experiment_name = ? AND customer_id = ? AND event_type = 'impression'
                  AND is_synthetic = ?
                LIMIT 1
                """,
                (experiment_name, clean_cid, 1 if is_synthetic else 0),
            ).fetchone()
            if has_impression is None:
                raise ValueError(
                    f"No prior 'impression' logged for customer '{clean_cid}' in "
                    f"'{experiment_name}' ({'synthetic' if is_synthetic else 'real'} scope). "
                    "Log an impression first so funnel rates remain bounded."
                )

        return log_ab_event(
            conn,
            experiment_name=experiment_name,
            customer_id=clean_cid,
            event_type=event_type,
            is_synthetic=is_synthetic,
            session_id=session_id.strip() if isinstance(session_id, str) and session_id.strip() else None,
            stock_code=stock_code.strip() if isinstance(stock_code, str) and stock_code.strip() else None,
            revenue=float(revenue) if event_type == "purchase" else 0.0,
            metadata={"source": "streamlit_ab_testing_ui"},
            auto_assign=False,
        )


def get_experiment_metrics(
    experiment_name: str,
    is_synthetic: bool | None = None,
    min_sample_size: int = 30,
    db_path: Path | str = DB_PATH,
) -> dict[str, Any]:
    """Compute variant metrics and statistical tests via the Phase 4 backend."""
    with _open_db(db_path) as conn:
        metrics = compute_ab_metrics(
            conn,
            experiment_name=experiment_name,
            is_synthetic=is_synthetic,
            min_sample_size=min_sample_size,
        )

    variants_dict = metrics.get("variants", {})
    variant_rows = [{"variant": name, **vals} for name, vals in variants_dict.items()]
    variants_df = pd.DataFrame(variant_rows)

    funnel_rows: list[dict[str, Any]] = []
    for name, vals in variants_dict.items():
        for stage, count_key in (
            ("1. Exposed (Impression)", "exposed_customers"),
            ("2. Clicking Customers", "clicking_customers"),
            ("3. Cart-Adding Customers", "cart_customers"),
            ("4. Purchasing Customers", "purchasing_customers"),
        ):
            funnel_rows.append(
                {
                    "variant": name,
                    "stage": stage,
                    "unique_customers": int(vals.get(count_key, 0)),
                }
            )
    funnel_df = pd.DataFrame(funnel_rows)

    return {
        **metrics,
        "variants_df": variants_df,
        "funnel_df": funnel_df,
    }
