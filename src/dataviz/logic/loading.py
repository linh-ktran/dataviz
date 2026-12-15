"""Reading and cleaning raw time-series files (CSV / Excel)."""

from __future__ import annotations

import io
import logging

import pandas as pd

logger = logging.getLogger(__name__)

# Tried in order; the first format that parses a given value wins.
TIME_FORMATS = (
    "%Y-%m-%d %H:%M:%S.%f",
    "%d-%b-%Y %H:%M:%S.%f",
    "%d-%b-%Y %H:%M:%S",
    "%d-%b-%Y %I:%M:%S %p",
)

REQUIRED_COLUMNS = ("Time", "Value")


def load_file_content(file_name: str, content: bytes) -> pd.DataFrame:
    """Read a CSV or Excel file from raw bytes."""
    try:
        if file_name.lower().endswith(".csv"):
            return pd.read_csv(io.BytesIO(content), sep=",")
        return pd.read_excel(io.BytesIO(content))
    except Exception:
        logger.exception("Failed to read %s", file_name)
        raise


def parse_time_column(time: pd.Series) -> pd.Series:
    """Parse a column of timestamps, trying each of `TIME_FORMATS` in turn.

    Commas are accepted as the decimal separator of the seconds. Values that
    match no format become NaT.
    """
    if pd.api.types.is_datetime64_any_dtype(time):
        return time

    cleaned = time.astype(str).str.replace(",", ".", regex=False)
    parsed = pd.Series(pd.NaT, index=cleaned.index, dtype="datetime64[ns]")
    for fmt in TIME_FORMATS:
        missing = parsed.isna()
        if not missing.any():
            break
        parsed[missing] = pd.to_datetime(cleaned[missing], format=fmt, errors="coerce")
    return parsed


def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Keep `Time`/`Value`, parse both to proper dtypes and sort by time.

    Raises:
        ValueError: if the `Time` or `Value` column is missing.
    """
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(
            f"Missing required column(s): {', '.join(missing)}. "
            f"Expected columns: {', '.join(REQUIRED_COLUMNS)}."
        )

    df = df[list(REQUIRED_COLUMNS)].dropna().copy()
    df["Time"] = parse_time_column(df["Time"])

    cleaned_value = df["Value"].astype(str).str.replace(r"[^\d\.\-eE]", "", regex=True)
    df["Value"] = pd.to_numeric(cleaned_value, errors="coerce")

    df = df.dropna(subset=["Time", "Value"])
    return df.sort_values("Time").reset_index(drop=True)


def apply_offset_gain(df: pd.DataFrame, offset: float, gain: float) -> pd.DataFrame:
    """Return a copy with `Value = (Value + offset) * gain`."""
    out = df.copy()
    out["Value"] = (out["Value"] + offset) * gain
    return out
