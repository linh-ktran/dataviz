"""Resampling, time filtering, merging and NaN filling of time series."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

import pandas as pd

RESAMPLING_INTERVALS = ("100ms", "500ms", "1s", "4s", "5s", "10s", "1h")
RESAMPLING_METHODS = ("ffill", "bfill")
FILL_NAN_METHODS = (None, "0", "mean", "median", "mode", "ffill", "bfill")


def ensure_datetime_index(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy indexed by a unique, valid `Time` (NaT and duplicates dropped)."""
    out = df.copy()
    out["Time"] = pd.to_datetime(out["Time"], errors="coerce")
    out = out.dropna(subset=["Time"])
    return out.drop_duplicates(subset=["Time"]).set_index("Time")


def resample_dataframe(df: pd.DataFrame, interval: str, method: str) -> pd.DataFrame:
    """Resample a time-indexed frame on `interval`, filling gaps with `method`."""
    if method not in RESAMPLING_METHODS:
        raise ValueError(f"Unknown resampling method: {method!r}")
    resampler = df.resample(interval)
    resampled = resampler.ffill() if method == "ffill" else resampler.bfill()
    return resampled.reset_index()


def filter_time_range(
    df: pd.DataFrame, start: str | pd.Timestamp | None, end: str | pd.Timestamp | None
) -> pd.DataFrame:
    """Keep rows between `start` and `end` (inclusive) of a time-indexed frame.

    The filter is skipped unless both bounds are given and parseable.
    """
    if df.empty or not start or not end:
        return df
    start_ts = pd.to_datetime(start, errors="coerce")
    end_ts = pd.to_datetime(end, errors="coerce")
    if pd.isna(start_ts) or pd.isna(end_ts):
        return df
    return df[(df.index >= start_ts) & (df.index <= end_ts)]


def combine_series(
    series: Mapping[str, pd.DataFrame],
    interval: str,
    method: str,
    start: str | None = None,
    end: str | None = None,
) -> pd.DataFrame:
    """Align several `Time`/`Value` frames on a common grid in one wide frame.

    Args:
        series: column name -> frame with `Time` and `Value` columns.
        interval: pandas offset alias used for resampling (e.g. "4s").
        method: "ffill" or "bfill".
        start, end: optional time window applied before resampling.
    """
    columns = []
    for name, frame in series.items():
        indexed = filter_time_range(ensure_datetime_index(frame), start, end)
        resampled = resample_dataframe(indexed, interval, method)
        columns.append(resampled.set_index("Time")["Value"].rename(name))
    if not columns:
        return pd.DataFrame(columns=["Time"])
    return pd.concat(columns, axis=1).reset_index()


def estimate_output_rows(series: Mapping[str, pd.DataFrame], interval: str) -> int:
    """Rows of the widest series once resampled on `interval` (before any time filter)."""
    step = pd.Timedelta(interval)
    rows = 0
    for frame in series.values():
        times = pd.to_datetime(frame["Time"], errors="coerce").dropna()
        if not times.empty:
            rows = max(rows, int((times.max() - times.min()) / step) + 1)
    return rows


def fill_nan(
    df: pd.DataFrame, method: str | None, columns: Iterable[str]
) -> pd.DataFrame:
    """Fill NaNs of the given columns; returns a copy.

    Methods: None / "NaN" (no-op), "0", "mean", "median", "mode", "ffill", "bfill".
    """
    out = df.copy()
    if method is None or method == "NaN":
        return out
    if method not in FILL_NAN_METHODS:
        raise ValueError(f"Unknown fill method: {method!r}")

    for col in columns:
        if col == "Time":
            continue
        if method == "0":
            out[col] = out[col].fillna(0)
        elif method == "mean":
            out[col] = out[col].fillna(out[col].mean())
        elif method == "median":
            out[col] = out[col].fillna(out[col].median())
        elif method == "mode":
            modes = out[col].mode()
            out[col] = out[col].fillna(modes.iloc[0] if not modes.empty else 0)
        elif method == "ffill":
            out[col] = out[col].ffill()
        else:
            out[col] = out[col].bfill()
    return out
