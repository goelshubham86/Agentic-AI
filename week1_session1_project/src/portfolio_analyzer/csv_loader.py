"""Load and validate historical transaction CSVs."""

from __future__ import annotations

from io import BytesIO, StringIO
from pathlib import Path
from typing import BinaryIO, TextIO

import pandas as pd

from portfolio_analyzer.config import (
    ALLOWED_TRANSACTION_TYPES,
    REQUIRED_COLUMNS,
)


class CsvValidationError(ValueError):
    """Raised when a transactions CSV cannot be used."""


def load_transactions(source: str | Path | BinaryIO | TextIO | bytes) -> pd.DataFrame:
    """Read a CSV and return a normalized, validated trades table."""
    frame = _read_csv(source)
    frame = _normalize_columns(frame)
    _validate_required_columns(frame)
    frame = _normalize_values(frame)
    _validate_rows(frame)
    return frame.sort_values(["date", "row_number"], kind="mergesort").reset_index(drop=True)


def _read_csv(source: str | Path | BinaryIO | TextIO | bytes) -> pd.DataFrame:
    try:
        if isinstance(source, bytes):
            return pd.read_csv(BytesIO(source))
        if isinstance(source, (str, Path)):
            return pd.read_csv(source)
        if hasattr(source, "read"):
            content = source.read()
            if isinstance(content, bytes):
                return pd.read_csv(BytesIO(content))
            return pd.read_csv(StringIO(content))
    except Exception as exc:  # noqa: BLE001 - surface parse failures as validation errors
        raise CsvValidationError(f"Could not read CSV: {exc}") from exc
    raise CsvValidationError("Unsupported CSV source.")


def _normalize_columns(frame: pd.DataFrame) -> pd.DataFrame:
    renamed = frame.copy()
    renamed.columns = [str(column).strip().lower() for column in renamed.columns]
    return renamed


def _validate_required_columns(frame: pd.DataFrame) -> None:
    missing = [column for column in REQUIRED_COLUMNS if column not in frame.columns]
    if missing:
        raise CsvValidationError(
            "CSV is missing required columns: " + ", ".join(missing)
        )
    if frame.empty:
        raise CsvValidationError("CSV has no transaction rows.")


def _normalize_values(frame: pd.DataFrame) -> pd.DataFrame:
    normalized = frame.loc[:, list(REQUIRED_COLUMNS)].copy()
    normalized["row_number"] = range(1, len(normalized) + 1)
    normalized["ticker"] = normalized["ticker"].astype(str).str.strip().str.upper()
    normalized["transaction_type"] = (
        normalized["transaction_type"].astype(str).str.strip().str.upper()
    )
    normalized["date"] = pd.to_datetime(normalized["date"], errors="coerce")
    normalized["quantity"] = pd.to_numeric(normalized["quantity"], errors="coerce")
    normalized["price"] = pd.to_numeric(normalized["price"], errors="coerce")
    return normalized


def _validate_rows(frame: pd.DataFrame) -> None:
    errors: list[str] = []

    if frame["ticker"].eq("").any() or frame["ticker"].eq("NAN").any():
        errors.append("Every row needs a ticker symbol.")
    if frame["date"].isna().any():
        errors.append("Every row needs a valid date in YYYY-MM-DD format.")
    invalid_types = sorted(
        set(frame["transaction_type"]) - set(ALLOWED_TRANSACTION_TYPES)
    )
    if invalid_types:
        errors.append(
            "transaction_type must be BUY or SELL. Found: " + ", ".join(invalid_types)
        )
    if frame["quantity"].isna().any() or (frame["quantity"] <= 0).any():
        errors.append("quantity must be a positive number.")
    if frame["price"].isna().any() or (frame["price"] <= 0).any():
        errors.append("price must be a positive number.")

    if errors:
        raise CsvValidationError(" ".join(errors))
