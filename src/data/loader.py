"""UCI Online Retail dataset loader and Phase 2 pipeline entry point."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from src.config import PROCESSED_DATA_DIR, RANDOM_SEED, RAW_DATA_DIR, ensure_directories, set_global_seed
from src.data.cleaner import clean_retail_data, validate_required_columns
from src.data.feature_engineering import build_all_feature_tables
from src.data.synthetic_sessions import generate_synthetic_sessions

DEFAULT_RAW_FILE: Path = RAW_DATA_DIR / "Online Retail.xlsx"


def load_raw_retail_data(file_path: Path | str = DEFAULT_RAW_FILE) -> pd.DataFrame:
    """Load the raw UCI Online Retail Excel dataset and validate required columns."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(
            f"UCI Online Retail dataset not found at '{path}'. "
            "Place 'Online Retail.xlsx' inside data/raw/ before running the pipeline."
        )
    if not path.is_file():
        raise ValueError(f"Expected a file at '{path}', but found a directory or non-file.")

    try:
        df = pd.read_excel(
            path,
            engine="openpyxl",
            dtype={"InvoiceNo": str, "StockCode": str},
        )
    except Exception as exc:
        raise ValueError(f"Failed to read Excel dataset '{path}': {exc}") from exc

    if df.empty:
        raise ValueError(f"Loaded dataset '{path}' is empty.")

    validate_required_columns(df)
    return df


def run_data_pipeline(
    raw_file: Path | str = DEFAULT_RAW_FILE,
    processed_dir: Path | str = PROCESSED_DATA_DIR,
    n_synthetic_sessions: int = 1500,
    seed: int = RANDOM_SEED,
) -> dict[str, Any]:
    """Run the full Phase 2 pipeline: load, clean, engineer features, and generate synthetic sessions."""
    ensure_directories()
    set_global_seed(seed)

    raw_df = load_raw_retail_data(raw_file)
    clean_df, cleaning_report = clean_retail_data(raw_df)

    out_dir = Path(processed_dir)
    tables = build_all_feature_tables(clean_df, output_dir=out_dir)

    sessions_df = generate_synthetic_sessions(
        products_df=tables["products"],
        customers_df=tables["customers"],
        n_sessions=n_synthetic_sessions,
        seed=seed,
        output_dir=out_dir,
    )

    report_path = out_dir / "cleaning_report.json"
    with report_path.open("w", encoding="utf-8") as fh:
        json.dump(cleaning_report, fh, indent=2)

    return {
        "cleaning_report": cleaning_report,
        "row_counts": {
            "transactions_clean": len(tables["transactions_clean"]),
            "products": len(tables["products"]),
            "customers": len(tables["customers"]),
            "customer_product_interactions": len(tables["customer_product_interactions"]),
            "synthetic_sessions": len(sessions_df),
        },
        "output_dir": str(out_dir),
    }


if __name__ == "__main__":
    summary = run_data_pipeline()
    print("Cleaning Report:")
    print(json.dumps(summary["cleaning_report"], indent=2))
    print("\nOutput Row Counts:")
    print(json.dumps(summary["row_counts"], indent=2))
