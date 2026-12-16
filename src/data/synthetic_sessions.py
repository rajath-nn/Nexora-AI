"""Clearly labelled synthetic session generator for Next-Best-Action demonstration.

IMPORTANT:
The UCI Online Retail dataset contains completed transactions only — it does NOT
contain browsing views, dwell time, or add-to-cart events. This module generates
explicitly labelled synthetic sessions (`is_synthetic = True`) sampled from real
product/customer distributions solely to demonstrate and evaluate Next-Best-Action
classification. Never treat these simulated events as observed UCI behavior.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from src.config import PROCESSED_DATA_DIR, RANDOM_SEED

SYNTHETIC_ACTIONS: tuple[str, ...] = (
    "VIEW_PRODUCT",
    "ADD_TO_CART",
    "PURCHASE",
    "CONTINUE_BROWSING",
    "EXIT",
)


def _sample_next_action(
    rng: np.random.Generator,
    view_count: int,
    cart_count: int,
    cart_size: int,
    dwell_seconds: float,
    price_ratio: float,
    previous_purchase_count: int,
) -> str:
    """Sample a plausible next action from session state probabilities."""
    scores = np.array([1.2, 1.0, 0.4, 1.0, 0.7], dtype=float)  # VIEW, CART, PURCHASE, CONT, EXIT

    if cart_size > 0:
        scores[2] += 1.6 + 0.35 * min(cart_size, 4)  # higher PURCHASE likelihood
        scores[1] -= 0.3
    if dwell_seconds > 90:
        scores[1] += 1.1  # ADD_TO_CART
        scores[2] += 0.6  # PURCHASE
    if view_count >= 4 and cart_count == 0:
        scores[4] += 1.2  # EXIT
        scores[3] += 0.5  # CONTINUE_BROWSING
    if price_ratio > 2.5:
        scores[4] += 0.9  # price resistance -> EXIT
        scores[2] -= 0.4
    if previous_purchase_count >= 5:
        scores[2] += 0.6  # loyal customer -> PURCHASE
        scores[4] -= 0.2

    scores = np.maximum(scores, 0.05)
    probs = scores / scores.sum()
    return str(rng.choice(SYNTHETIC_ACTIONS, p=probs))


def generate_synthetic_sessions(
    products_df: pd.DataFrame,
    customers_df: pd.DataFrame,
    n_sessions: int = 1000,
    seed: int = RANDOM_SEED,
    output_dir: Path | str | None = None,
) -> pd.DataFrame:
    """Generate reproducible synthetic customer browsing/cart sessions.

    Every generated row is tagged with `is_synthetic = True`.
    """
    if products_df.empty or customers_df.empty:
        raise ValueError("products_df and customers_df must be non-empty to generate sessions.")
    if n_sessions <= 0:
        raise ValueError("n_sessions must be positive.")

    rng = np.random.default_rng(seed)
    n_profiles = len(customers_df)
    synthetic_customer_ids = [f"SYN_CUST_{idx + 1:04d}" for idx in range(n_profiles)]
    cust_purchases = customers_df["purchase_count"].to_numpy()
    cust_aov = customers_df["avg_order_value"].to_numpy()

    stock_codes = products_df["StockCode"].astype(str).to_numpy()
    prod_prices = products_df.set_index(products_df["StockCode"].astype(str))[
        "avg_unit_price"
    ].to_dict()
    median_price = float(products_df["avg_unit_price"].median()) or 1.0

    rows: list[dict[str, object]] = []
    for session_idx in range(1, n_sessions + 1):
        session_id = f"SYNTH_S{session_idx:06d}"
        profile_idx = int(rng.integers(0, n_profiles))
        customer_id = synthetic_customer_ids[profile_idx]
        prev_purchases = int(cust_purchases[profile_idx])
        aov = float(cust_aov[profile_idx])
        aov = max(aov, 0.01)

        n_steps = int(rng.integers(2, 7))
        view_count = 0
        cart_count = 0
        cart_size = 0
        session_duration = 0.0

        for step_index in range(1, n_steps + 1):
            stock_code = str(rng.choice(stock_codes))
            unit_price = float(prod_prices.get(stock_code, median_price))
            price_ratio = round(float(np.clip(unit_price / aov, 0.01, 20.0)), 4)

            dwell_seconds = round(float(rng.gamma(shape=2.2, scale=35.0)), 2)
            session_duration = round(session_duration + dwell_seconds, 2)
            view_count += 1

            next_action = _sample_next_action(
                rng=rng,
                view_count=view_count,
                cart_count=cart_count,
                cart_size=cart_size,
                dwell_seconds=dwell_seconds,
                price_ratio=price_ratio,
                previous_purchase_count=prev_purchases,
            )

            rows.append(
                {
                    "session_id": session_id,
                    "customer_id": customer_id,
                    "stock_code": stock_code,
                    "step_index": step_index,
                    "view_count": view_count,
                    "cart_count": cart_count,
                    "previous_purchase_count": prev_purchases,
                    "dwell_seconds": dwell_seconds,
                    "cart_size": cart_size,
                    "price_ratio": price_ratio,
                    "session_duration": session_duration,
                    "next_action": next_action,
                    "is_synthetic": True,
                }
            )

            if next_action == "ADD_TO_CART":
                cart_count += 1
                cart_size += 1
            elif next_action == "PURCHASE":
                cart_size = 0
            elif next_action == "EXIT":
                break

    sessions_df = pd.DataFrame(rows)
    if output_dir is not None:
        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        sessions_df.to_csv(out_path / "synthetic_sessions.csv", index=False)

    return sessions_df


def save_synthetic_sessions(
    sessions_df: pd.DataFrame,
    output_dir: Path | str = PROCESSED_DATA_DIR,
) -> Path:
    """Save synthetic sessions DataFrame to CSV."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    target = out_path / "synthetic_sessions.csv"
    sessions_df.to_csv(target, index=False)
    return target
