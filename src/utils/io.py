"""Streamlit-free CSV, JSON, and serialization helpers for NEXORA AI."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


def load_csv_file(path: Path | str, **read_csv_kwargs: Any) -> pd.DataFrame:
    """Load a CSV file or raise a descriptive FileNotFoundError."""
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(
            f"Required data file not found: {file_path}. "
            "Run the Phase 2 preprocessing pipeline before launching the application."
        )
    return pd.read_csv(file_path, **read_csv_kwargs)


def load_json_file(path: Path | str) -> dict[str, Any]:
    """Load a JSON report file or raise a descriptive FileNotFoundError."""
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(
            f"Required report file not found: {file_path}. "
            "Ensure offline model evaluation artifacts have been generated."
        )
    return json.loads(file_path.read_text(encoding="utf-8"))


def load_json_artifact(path: Path | str) -> dict[str, Any]:
    """Safely load a JSON artifact file, returning {} if missing."""
    file_path = Path(path)
    if not file_path.exists():
        return {}
    return json.loads(file_path.read_text(encoding="utf-8"))


def sanitize_json_value(value: Any) -> Any:
    """Recursively convert NaN/Inf and NumPy/Pandas scalars into strict JSON-safe Python values."""
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, np.bool_):
        return bool(value)
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.floating):
        fval = float(value)
        return fval if math.isfinite(fval) else None
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(k): sanitize_json_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [sanitize_json_value(v) for v in value]
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    return value
