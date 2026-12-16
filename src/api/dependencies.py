"""Application-level resource loading and dependency helpers for FastAPI."""

from __future__ import annotations

from dataclasses import dataclass, field
import logging
from pathlib import Path
import threading
from typing import Any

logger = logging.getLogger(__name__)

import pandas as pd
from fastapi import HTTPException, Request, status

from src.assistant.chatbot import ShoppingAssistant
from src.config import DB_PATH, PROCESSED_DATA_DIR
from src.db.database import init_db, managed_connection
from src.models.recommenders import HybridRecommender
from src.ui.assistant_service import create_shopping_assistant
from src.ui.next_action_service import load_nba_model
from src.ui.recommendations_service import load_hybrid_model, load_interactions_data
from src.utils.io import load_csv_file
from src.utils.product_images import load_product_image_mapping


@dataclass
class AppResources:
    """In-memory cached datasets and ML artifacts loaded once during lifespan."""

    db_path: Path = DB_PATH
    transactions_df: pd.DataFrame | None = None
    products_df: pd.DataFrame | None = None
    customers_df: pd.DataFrame | None = None
    interactions_df: pd.DataFrame | None = None
    hybrid_model: HybridRecommender | None = None
    nba_model: dict[str, Any] | None = None
    product_image_mapping: dict[str, dict[str, Any]] = field(default_factory=dict)
    assistants: dict[tuple[bool, bool], ShoppingAssistant] = field(default_factory=dict)
    assistant_lock: threading.Lock = field(default_factory=threading.Lock)
    load_errors: dict[str, str] = field(default_factory=dict)


def load_app_resources(db_path: Path | str = DB_PATH) -> AppResources:
    """Load processed datasets and trained models once for the FastAPI process."""
    res = AppResources(db_path=Path(db_path))
    init_db(res.db_path)

    loaders: list[tuple[str, Any]] = [
        (
            "transactions_df",
            lambda: _load_transactions(),
        ),
        (
            "products_df",
            lambda: load_csv_file(PROCESSED_DATA_DIR / "products.csv", dtype={"StockCode": str}),
        ),
        (
            "customers_df",
            lambda: load_csv_file(PROCESSED_DATA_DIR / "customers.csv", dtype={"CustomerID": str}),
        ),
        ("interactions_df", load_interactions_data),
        ("hybrid_model", load_hybrid_model),
        ("nba_model", load_nba_model),
    ]
    for attr_name, loader_fn in loaders:
        try:
            setattr(res, attr_name, loader_fn())
        except Exception as exc:  # pragma: no cover - defensive startup fallback
            res.load_errors[attr_name] = str(exc)

    try:
        res.product_image_mapping = load_product_image_mapping(strict_duplicates=False)
    except Exception as exc:
        logger.warning(
            "Product image mapping registry failed to load (%s); using empty fallback.",
            type(exc).__name__,
        )
        res.load_errors["product_image_mapping"] = (
            f"Product image mapping failed to load ({type(exc).__name__})."
        )
        res.product_image_mapping = {}

    return res


def _load_transactions() -> pd.DataFrame:
    df = load_csv_file(
        PROCESSED_DATA_DIR / "transactions_clean.csv",
        dtype={"StockCode": str, "InvoiceNo": str, "CustomerID": str},
    )
    if "InvoiceDate" in df.columns:
        df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
    return df


def get_resources(request: Request) -> AppResources:
    """Retrieve initialized AppResources from FastAPI app.state."""
    resources = getattr(request.app.state, "resources", None)
    if resources is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Application resources are not initialized.",
        )
    return resources


def get_db_path(request: Request) -> Path:
    """Return the active SQLite database path for the current request."""
    override = getattr(request.app.state, "db_path", None)
    if override is not None:
        return Path(override)
    resources = getattr(request.app.state, "resources", None)
    if resources is not None:
        return Path(resources.db_path)
    return DB_PATH


def get_or_create_assistant(
    resources: AppResources,
    use_semantic: bool,
    enable_llm: bool,
) -> ShoppingAssistant:
    """Return a cached ShoppingAssistant for (use_semantic, enable_llm) safely."""
    key = (bool(use_semantic), bool(enable_llm))
    with resources.assistant_lock:
        if key not in resources.assistants:
            resources.assistants[key] = create_shopping_assistant(
                use_semantic=key[0],
                enable_llm=key[1],
            )
        return resources.assistants[key]


def check_db_health(db_path: Path | str) -> bool:
    """Verify SQLite connectivity using a deterministically closed connection."""
    with managed_connection(db_path) as conn:
        row = conn.execute("SELECT 1").fetchone()
    return row is not None and int(row[0]) == 1
