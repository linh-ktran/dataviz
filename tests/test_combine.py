import numpy as np
import pandas as pd
import pytest

from dataviz.logic.combine import (
    combine_series,
    ensure_datetime_index,
    fill_nan,
    filter_time_range,
    resample_dataframe,
)


def make_series(start: str, values: list[float], freq: str) -> pd.DataFrame:
    times = pd.date_range(start, periods=len(values), freq=freq)
    return pd.DataFrame({"Time": times, "Value": values})


def test_ensure_datetime_index_drops_nat_and_duplicates():
    df = pd.DataFrame(
        {
            "Time": ["2025-01-01 00:00:00", "2025-01-01 00:00:00", "bad"],
            "Value": [1, 2, 3],
        }
    )
    out = ensure_datetime_index(df)
    assert len(out) == 1
    assert out["Value"].iloc[0] == 1
    assert df.shape == (3, 2)  # input untouched


def test_resample_ffill_vs_bfill():
    df = ensure_datetime_index(make_series("2025-01-01", [1, 3], "2s"))
    assert resample_dataframe(df, "1s", "ffill")["Value"].tolist() == [1, 1, 3]
    assert resample_dataframe(df, "1s", "bfill")["Value"].tolist() == [1, 3, 3]


def test_resample_rejects_unknown_method():
    with pytest.raises(ValueError):
        resample_dataframe(
            ensure_datetime_index(make_series("2025-01-01", [1], "1s")), "1s", "nope"
        )


def test_filter_time_range_inclusive_and_skipped_when_incomplete():
    df = ensure_datetime_index(make_series("2025-01-01 00:00:00", [1, 2, 3, 4], "1s"))
    kept = filter_time_range(df, "2025-01-01 00:00:01", "2025-01-01 00:00:02")
    assert kept["Value"].tolist() == [2, 3]
    assert len(filter_time_range(df, "2025-01-01 00:00:01", "")) == 4
    assert len(filter_time_range(df, "garbage", "garbage")) == 4


def test_combine_series_aligns_different_rates():
    fast = make_series("2025-01-01 00:00:00", [1, 2, 3, 4], "1s")
    slow = make_series("2025-01-01 00:00:00", [10, 20], "2s")
    out = combine_series({"fast": fast, "slow": slow}, "1s", "ffill")
    assert list(out.columns) == ["Time", "fast", "slow"]
    assert out["fast"].tolist() == [1, 2, 3, 4]
    # "slow" ends at t=2s, so the last row of the outer join is NaN.
    assert out["slow"].tolist()[:3] == [10, 10, 20]
    assert pd.isna(out["slow"].iloc[3])


def test_combine_series_applies_time_window_before_resampling():
    s = make_series("2025-01-01 00:00:00", [1, 2, 3, 4, 5], "1s")
    out = combine_series(
        {"a": s}, "1s", "ffill", "2025-01-01 00:00:01", "2025-01-01 00:00:03"
    )
    assert out["a"].tolist() == [2, 3, 4]


@pytest.mark.parametrize(
    ("method", "expected"),
    [
        ("0", [1.0, 0.0, 3.0]),
        ("mean", [1.0, 2.0, 3.0]),
        ("median", [1.0, 2.0, 3.0]),
        ("ffill", [1.0, 1.0, 3.0]),
        ("bfill", [1.0, 3.0, 3.0]),
    ],
)
def test_fill_nan_methods(method, expected):
    df = pd.DataFrame({"Time": [1, 2, 3], "x": [1.0, np.nan, 3.0]})
    assert fill_nan(df, method, ["x"])["x"].tolist() == expected


def test_fill_nan_none_is_noop_and_input_not_mutated():
    df = pd.DataFrame({"Time": [1, 2], "x": [1.0, np.nan]})
    assert fill_nan(df, None, ["x"])["x"].isna().sum() == 1
    fill_nan(df, "0", ["x"])
    assert df["x"].isna().sum() == 1


def test_fill_nan_mode_falls_back_to_zero_when_all_nan():
    df = pd.DataFrame({"Time": [1, 2], "x": [np.nan, np.nan]})
    assert fill_nan(df, "mode", ["x"])["x"].tolist() == [0, 0]


def test_estimate_output_rows_uses_widest_series():
    from dataviz.logic.combine import estimate_output_rows

    short = pd.DataFrame({"Time": pd.date_range("2025-01-01", periods=10, freq="1s")})
    long = pd.DataFrame({"Time": pd.date_range("2025-01-01", periods=61, freq="1s")})
    assert estimate_output_rows({"a": short, "b": long}, "1s") == 61
    assert estimate_output_rows({"a": long}, "10s") == 7
    assert estimate_output_rows({}, "1s") == 0


def test_combine_series_without_input_returns_empty_time_frame():
    from dataviz.logic.combine import combine_series

    assert list(combine_series({}, "1s", "ffill").columns) == ["Time"]


def test_fill_nan_noop_and_unknown_method():
    from dataviz.logic.combine import fill_nan

    df = pd.DataFrame({"Time": pd.date_range("2025-01-01", periods=2), "a": [1, None]})
    assert fill_nan(df, None, ["a"]).equals(df)
    with pytest.raises(ValueError, match="Unknown fill method"):
        fill_nan(df, "bogus", ["a"])
