"""SQLite-backed A/B testing engine and statistical evaluation for NEXORA AI.

Denominators:
- Exposed customers: unique customers with at least one `impression` event.
- CTR = unique clicking customers / exposed customers.
- Add-to-cart rate = unique cart-adding customers / exposed customers.
- Purchase conversion rate = unique purchasing customers / exposed customers.
- Revenue per exposed customer = total purchase revenue / exposed customers.
"""

from __future__ import annotations

import hashlib
import math
import sqlite3
from typing import Any

import numpy as np
from scipy import stats

from src.config import VALID_AB_OUTCOME_TYPES
from src.db.repository import (
    create_experiment,
    get_ab_assignment,
    get_experiment,
    get_or_create_ab_assignment,
    log_ab_outcome,
    log_event,
)

DEFAULT_VARIANTS: tuple[str, str] = ("control", "treatment")


def ensure_ab_experiment(
    conn: sqlite3.Connection,
    experiment_name: str,
    description: str = "Control (Popularity) vs Treatment (Hybrid)",
    variants: tuple[str, ...] = DEFAULT_VARIANTS,
) -> dict[str, Any]:
    """Create or retrieve an A/B experiment definition."""
    return create_experiment(
        conn,
        experiment_name=experiment_name,
        description=description,
        variants=variants,
        status="active",
    )


def assign_customer_variant(
    conn: sqlite3.Connection,
    customer_id: str,
    experiment_name: str,
    forced_variant: str | None = None,
) -> dict[str, Any]:
    """Persistently assign a customer to an experiment variant (sticky across calls)."""
    exp = get_experiment(conn, experiment_name)
    if exp is None:
        raise ValueError(f"Experiment {experiment_name!r} does not exist.")
    allowed_variants: list[str] = exp["variants"]

    existing = get_ab_assignment(conn, customer_id, experiment_name)
    if existing is not None:
        return existing

    if forced_variant is not None:
        if forced_variant not in allowed_variants:
            raise ValueError(
                f"Invalid variant {forced_variant!r} for experiment {experiment_name!r}. "
                f"Allowed: {allowed_variants}"
            )
        chosen = forced_variant
    else:
        digest = hashlib.sha256(f"{experiment_name}:{customer_id}".encode("utf-8")).hexdigest()
        chosen = allowed_variants[int(digest, 16) % len(allowed_variants)]

    return get_or_create_ab_assignment(conn, customer_id, experiment_name, chosen)


def log_ab_event(
    conn: sqlite3.Connection,
    experiment_name: str,
    customer_id: str,
    event_type: str,
    is_synthetic: bool,
    session_id: str | None = None,
    stock_code: str | None = None,
    revenue: float = 0.0,
    metadata: dict[str, Any] | None = None,
    auto_assign: bool = False,
) -> dict[str, Any]:
    """Log an A/B impression, click, add_to_cart, or purchase into SQLite."""
    if event_type not in VALID_AB_OUTCOME_TYPES:
        raise ValueError(
            f"event_type must be one of {VALID_AB_OUTCOME_TYPES}, got {event_type!r}."
        )
    if not isinstance(is_synthetic, bool):
        raise ValueError("is_synthetic must be a boolean.")
    if not isinstance(revenue, (int, float)) or not math.isfinite(revenue) or revenue < 0:
        raise ValueError("revenue must be a finite non-negative number.")

    assignment = get_ab_assignment(conn, customer_id, experiment_name)
    if assignment is None:
        if not auto_assign:
            raise ValueError(
                f"Customer {customer_id!r} is not assigned to experiment {experiment_name!r}."
            )
        assignment = assign_customer_variant(conn, customer_id, experiment_name)

    variant = assignment["variant"]
    metric_value = float(revenue) if event_type == "purchase" else 1.0

    event_meta = dict(metadata or {})
    if event_type == "purchase":
        event_meta["revenue"] = float(revenue)

    try:
        event_id = log_event(
            conn,
            customer_id=customer_id,
            event_type=event_type,
            is_synthetic=is_synthetic,
            session_id=session_id,
            stock_code=stock_code,
            experiment_name=experiment_name,
            variant=variant,
            metadata=event_meta,
            commit=False,
        )
        outcome_id = log_ab_outcome(
            conn,
            experiment_name=experiment_name,
            customer_id=customer_id,
            variant=variant,
            event_type=event_type,
            metric_value=metric_value,
            commit=False,
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return {
        "event_id": event_id,
        "outcome_id": outcome_id,
        "experiment_name": experiment_name,
        "customer_id": customer_id,
        "variant": variant,
        "event_type": event_type,
        "is_synthetic": is_synthetic,
        "metric_value": metric_value,
    }


def _two_proportion_test(
    success_a: int,
    total_a: int,
    success_b: int,
    total_b: int,
) -> dict[str, Any]:
    """Compare two conversion proportions (B minus A) with z-test and Fisher fallback."""
    if total_a <= 0 or total_b <= 0:
        return {
            "test_used": None,
            "z_statistic": None,
            "p_value": None,
            "ci_95_low": None,
            "ci_95_high": None,
        }

    p_a = success_a / total_a
    p_b = success_b / total_b
    diff = p_b - p_a

    se_unpooled = math.sqrt((p_a * (1.0 - p_a) / total_a) + (p_b * (1.0 - p_b) / total_b))
    ci_low = diff - 1.96 * se_unpooled if se_unpooled > 0 else diff
    ci_high = diff + 1.96 * se_unpooled if se_unpooled > 0 else diff

    p_pool = (success_a + success_b) / (total_a + total_b)
    se_pool = math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / total_a + 1.0 / total_b))

    # Use Fisher exact test when sample sizes are small or pooled SE is zero
    min_expected = min(
        total_a * p_pool,
        total_a * (1.0 - p_pool),
        total_b * p_pool,
        total_b * (1.0 - p_pool),
    )
    if total_a < 30 or total_b < 30 or min_expected < 5 or se_pool == 0.0:
        table = [
            [success_b, total_b - success_b],
            [success_a, total_a - success_a],
        ]
        _, p_val = stats.fisher_exact(table, alternative="two-sided")
        return {
            "test_used": "fisher_exact",
            "z_statistic": None,
            "p_value": float(p_val),
            "ci_95_low": float(ci_low),
            "ci_95_high": float(ci_high),
        }

    z_stat = diff / se_pool
    p_val = 2.0 * (1.0 - stats.norm.cdf(abs(z_stat)))
    return {
        "test_used": "two_proportion_z_test",
        "z_statistic": float(z_stat),
        "p_value": float(p_val),
        "ci_95_low": float(ci_low),
        "ci_95_high": float(ci_high),
    }


def compute_ab_metrics(
    conn: sqlite3.Connection,
    experiment_name: str,
    is_synthetic: bool | None = None,
    min_sample_size: int = 30,
) -> dict[str, Any]:
    """Compute per-variant funnel metrics and statistical comparison from logged events."""
    exp = get_experiment(conn, experiment_name)
    if exp is None:
        raise ValueError(f"Experiment {experiment_name!r} does not exist.")

    clauses = ["experiment_name = ?"]
    params: list[Any] = [experiment_name]
    if is_synthetic is not None:
        clauses.append("is_synthetic = ?")
        params.append(1 if is_synthetic else 0)

    where_sql = " AND ".join(clauses)
    rows = conn.execute(
        f"""
        SELECT variant, customer_id, event_type, metadata_json
        FROM events
        WHERE {where_sql} AND event_type IN ('impression', 'click', 'add_to_cart', 'purchase')
        """,
        params,
    ).fetchall()

    variant_stats: dict[str, dict[str, Any]] = {}
    for v in exp["variants"]:
        variant_stats[v] = {
            "impressions": 0,
            "clicks": 0,
            "add_to_carts": 0,
            "purchases": 0,
            "exposed_customers": set(),
            "clicking_customers": set(),
            "cart_customers": set(),
            "purchasing_customers": set(),
            "total_revenue": 0.0,
        }

    import json

    for row in rows:
        var = row["variant"]
        if var not in variant_stats:
            continue
        cid = row["customer_id"]
        etype = row["event_type"]
        bucket = variant_stats[var]

        if etype == "impression":
            bucket["impressions"] += 1
            bucket["exposed_customers"].add(cid)
        elif etype == "click":
            bucket["clicks"] += 1
            bucket["clicking_customers"].add(cid)
        elif etype == "add_to_cart":
            bucket["add_to_carts"] += 1
            bucket["cart_customers"].add(cid)
        elif etype == "purchase":
            bucket["purchases"] += 1
            bucket["purchasing_customers"].add(cid)
            meta = json.loads(row["metadata_json"] or "{}")
            bucket["total_revenue"] += float(meta.get("revenue", 0.0))

    metrics_by_variant: dict[str, dict[str, Any]] = {}
    for v, b in variant_stats.items():
        exposed = len(b["exposed_customers"])
        clicking = len(b["clicking_customers"])
        carting = len(b["cart_customers"])
        purchasing = len(b["purchasing_customers"])
        rev = float(b["total_revenue"])

        metrics_by_variant[v] = {
            "impressions": b["impressions"],
            "clicks": b["clicks"],
            "add_to_carts": b["add_to_carts"],
            "purchases": b["purchases"],
            "exposed_customers": exposed,
            "clicking_customers": clicking,
            "cart_customers": carting,
            "purchasing_customers": purchasing,
            "total_revenue": rev,
            "ctr": float(clicking / exposed) if exposed > 0 else 0.0,
            "add_to_cart_rate": float(carting / exposed) if exposed > 0 else 0.0,
            "purchase_conversion_rate": float(purchasing / exposed) if exposed > 0 else 0.0,
            "revenue_per_exposed_customer": float(rev / exposed) if exposed > 0 else 0.0,
        }

    comparison: dict[str, Any] = {}
    if "control" in metrics_by_variant and "treatment" in metrics_by_variant:
        ctrl = metrics_by_variant["control"]
        trt = metrics_by_variant["treatment"]
        ctrl_rate = ctrl["purchase_conversion_rate"]
        trt_rate = trt["purchase_conversion_rate"]
        abs_diff = trt_rate - ctrl_rate
        rel_uplift = float(abs_diff / ctrl_rate) if ctrl_rate > 0 else None

        stat_test = _two_proportion_test(
            success_a=ctrl["purchasing_customers"],
            total_a=ctrl["exposed_customers"],
            success_b=trt["purchasing_customers"],
            total_b=trt["exposed_customers"],
        )

        small_sample = (
            ctrl["exposed_customers"] < min_sample_size
            or trt["exposed_customers"] < min_sample_size
        )
        warnings: list[str] = []
        if small_sample:
            warnings.append(
                f"Sample size below {min_sample_size} exposed customers per variant; "
                "results are not statistically reliable."
            )
        if is_synthetic is True:
            warnings.append(
                "Metrics are computed from synthetic/simulated events and do not prove causal uplift."
            )

        comparison = {
            "control_exposed": ctrl["exposed_customers"],
            "treatment_exposed": trt["exposed_customers"],
            "control_conversion_rate": ctrl_rate,
            "treatment_conversion_rate": trt_rate,
            "absolute_conversion_diff": float(abs_diff),
            "relative_uplift": rel_uplift,
            "statistical_test": stat_test,
            "sample_size_warning": small_sample,
            "warnings": warnings,
        }

    return {
        "experiment_name": experiment_name,
        "data_scope": (
            "synthetic_only"
            if is_synthetic is True
            else ("real_only" if is_synthetic is False else "all_events")
        ),
        "variants": metrics_by_variant,
        "comparison": comparison,
    }
