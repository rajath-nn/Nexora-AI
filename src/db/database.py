"""SQLite database connection and schema initialization for NEXORA AI."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from src.config import DB_PATH

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS experiments (
    experiment_name TEXT PRIMARY KEY,
    description TEXT NOT NULL DEFAULT '',
    variants_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'paused', 'completed')),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ab_assignments (
    customer_id TEXT NOT NULL,
    experiment_name TEXT NOT NULL,
    variant TEXT NOT NULL,
    assigned_at TEXT NOT NULL,
    PRIMARY KEY (customer_id, experiment_name),
    FOREIGN KEY (experiment_name) REFERENCES experiments(experiment_name) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    customer_id TEXT NOT NULL,
    session_id TEXT,
    stock_code TEXT,
    event_type TEXT NOT NULL CHECK (
        event_type IN ('impression', 'click', 'view', 'add_to_cart', 'purchase', 'exit')
    ),
    is_synthetic INTEGER NOT NULL CHECK (is_synthetic IN (0, 1)),
    experiment_name TEXT,
    variant TEXT,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    FOREIGN KEY (experiment_name) REFERENCES experiments(experiment_name) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS ab_outcomes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    experiment_name TEXT NOT NULL,
    customer_id TEXT NOT NULL,
    variant TEXT NOT NULL,
    event_type TEXT NOT NULL CHECK (
        event_type IN ('impression', 'click', 'add_to_cart', 'purchase')
    ),
    metric_value REAL NOT NULL DEFAULT 1.0,
    recorded_at TEXT NOT NULL,
    FOREIGN KEY (experiment_name) REFERENCES experiments(experiment_name) ON DELETE CASCADE,
    FOREIGN KEY (customer_id, experiment_name)
        REFERENCES ab_assignments(customer_id, experiment_name) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS model_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    model_name TEXT NOT NULL,
    run_timestamp TEXT NOT NULL,
    dataset_scope TEXT NOT NULL CHECK (
        dataset_scope IN ('real_uci', 'synthetic_sessions', 'hybrid_eval')
    ),
    split_strategy TEXT NOT NULL DEFAULT 'chronological',
    metrics_json TEXT NOT NULL,
    artifact_path TEXT
);

CREATE INDEX IF NOT EXISTS idx_events_customer_id ON events(customer_id);
CREATE INDEX IF NOT EXISTS idx_events_type_synthetic ON events(event_type, is_synthetic);
CREATE INDEX IF NOT EXISTS idx_events_session_id ON events(session_id);
CREATE INDEX IF NOT EXISTS idx_ab_outcomes_exp_variant_type
    ON ab_outcomes(experiment_name, variant, event_type);
CREATE INDEX IF NOT EXISTS idx_model_runs_name_scope ON model_runs(model_name, dataset_scope);
"""


def get_connection(db_path: Path | str = DB_PATH, timeout: float = 30.0) -> sqlite3.Connection:
    """Open a SQLite connection with foreign keys, busy timeout, and WAL mode enabled."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=timeout)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


@contextmanager
def managed_connection(
    db_path: Path | str = DB_PATH,
    timeout: float = 30.0,
) -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection, commit/rollback transaction, and deterministically close it."""
    conn = get_connection(db_path, timeout=timeout)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | str = DB_PATH) -> Path:
    """Initialize the SQLite database schema and indexes."""
    path = Path(db_path)
    with managed_connection(path) as conn:
        conn.executescript(SCHEMA_SQL)
    return path


if __name__ == "__main__":
    initialized_path = init_db()
    print(f"Initialized SQLite database at: {initialized_path}")
