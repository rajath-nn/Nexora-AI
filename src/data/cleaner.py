"""Transaction cleaning and validation for the UCI Online Retail dataset."""

from __future__ import annotations

from typing import Any

import pandas as pd

REQUIRED_COLUMNS: tuple[str, ...] = (
    "InvoiceNo",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "UnitPrice",
    "CustomerID",
    "Country",
)

DUPLICATE_SUBSET: list[str] = [
    "InvoiceNo",
    "StockCode",
    "Quantity",
    "InvoiceDate",
    "UnitPrice",
    "CustomerID",
]


def validate_required_columns(df: pd.DataFrame) -> None:
    """Raise ValueError if any required UCI Online Retail column is missing."""
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")


def _normalize_customer_id(series: pd.Series) -> pd.Series:
    """Convert numeric or string CustomerIDs into clean identifier strings."""
    cleaned = series.astype(str).str.strip()
    return cleaned.str.replace(r"\.0$", "", regex=True)


def clean_retail_data(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Clean raw UCI Online Retail transactions and return (clean_df, cleaning_report).

    Rows are filtered sequentially so each dropped row is counted once under its
    primary removal reason, preventing double-counting in the cleaning report.
    Duplicate rule: exact duplicates on (InvoiceNo, StockCode, Quantity,
    InvoiceDate, UnitPrice, CustomerID) keeping the first occurrence.
    """
    validate_required_columns(df)
    working = df.copy()
    original_rows = len(working)

    # 1. Missing CustomerID
    missing_cid_mask = working["CustomerID"].isna() | (
        working["CustomerID"].astype(str).str.strip().isin(["", "nan", "None", "NA"])
    )
    removed_missing_customer_id = int(missing_cid_mask.sum())
    working = working.loc[~missing_cid_mask].copy()

    # 2. Cancellation invoices (InvoiceNo starting with 'C' or 'c')
    working["InvoiceNo"] = working["InvoiceNo"].astype(str).str.strip()
    cancel_mask = working["InvoiceNo"].str.upper().str.startswith("C")
    removed_cancellation_invoices = int(cancel_mask.sum())
    working = working.loc[~cancel_mask].copy()

    # 3. Invalid Quantity (non-numeric or <= 0)
    qty_num = pd.to_numeric(working["Quantity"], errors="coerce")
    invalid_qty_mask = qty_num.isna() | (qty_num <= 0)
    removed_invalid_quantity = int(invalid_qty_mask.sum())
    working = working.loc[~invalid_qty_mask].copy()
    working["Quantity"] = qty_num.loc[working.index].astype("int64")

    # 4. Invalid UnitPrice (non-numeric or <= 0)
    price_num = pd.to_numeric(working["UnitPrice"], errors="coerce")
    invalid_price_mask = price_num.isna() | (price_num <= 0)
    removed_invalid_unit_price = int(invalid_price_mask.sum())
    working = working.loc[~invalid_price_mask].copy()
    working["UnitPrice"] = price_num.loc[working.index].astype("float64")

    # 5. Invalid InvoiceDate
    parsed_dates = pd.to_datetime(working["InvoiceDate"], errors="coerce")
    invalid_date_mask = parsed_dates.isna()
    removed_invalid_invoice_date = int(invalid_date_mask.sum())
    working = working.loc[~invalid_date_mask].copy()
    working["InvoiceDate"] = parsed_dates.loc[working.index]

    # Normalize identifiers and text fields before deduplication
    working["StockCode"] = working["StockCode"].astype(str).str.strip()
    working["CustomerID"] = _normalize_customer_id(working["CustomerID"])

    desc_raw = working["Description"]
    missing_desc_mask = desc_raw.isna() | (desc_raw.astype(str).str.strip() == "")
    missing_descriptions_filled = int(missing_desc_mask.sum())
    working["Description"] = (
        desc_raw.fillna("UNKNOWN PRODUCT")
        .astype(str)
        .str.strip()
        .replace("", "UNKNOWN PRODUCT")
    )

    working["Country"] = (
        working["Country"]
        .fillna("Unknown")
        .astype(str)
        .str.strip()
        .replace("", "Unknown")
    )

    # 6. Duplicate records
    dup_mask = working.duplicated(subset=DUPLICATE_SUBSET, keep="first")
    removed_duplicates = int(dup_mask.sum())
    working = working.loc[~dup_mask].copy()

    working["TotalAmount"] = (working["Quantity"] * working["UnitPrice"]).astype("float64")
    working = working.sort_values("InvoiceDate").reset_index(drop=True)

    final_rows = len(working)
    total_removed = (
        removed_missing_customer_id
        + removed_cancellation_invoices
        + removed_invalid_quantity
        + removed_invalid_unit_price
        + removed_invalid_invoice_date
        + removed_duplicates
    )

    report: dict[str, Any] = {
        "original_rows": original_rows,
        "removed_missing_customer_id": removed_missing_customer_id,
        "removed_cancellation_invoices": removed_cancellation_invoices,
        "removed_invalid_quantity": removed_invalid_quantity,
        "removed_invalid_unit_price": removed_invalid_unit_price,
        "removed_invalid_invoice_date": removed_invalid_invoice_date,
        "removed_duplicates": removed_duplicates,
        "total_removed": total_removed,
        "final_rows": final_rows,
        "missing_descriptions_filled": missing_descriptions_filled,
        "unique_customers": int(working["CustomerID"].nunique()),
        "unique_products": int(working["StockCode"].nunique()),
        "unique_invoices": int(working["InvoiceNo"].nunique()),
        "duplicate_rule": (
            "Exact duplicates on (InvoiceNo, StockCode, Quantity, InvoiceDate, "
            "UnitPrice, CustomerID) keeping first occurrence"
        ),
    }
    return working, report
