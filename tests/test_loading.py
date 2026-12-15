import io

import pandas as pd
import pytest

from dataviz.logic.loading import (
    apply_offset_gain,
    clean_dataframe,
    load_file_content,
    parse_time_column,
)


def test_parse_time_column_handles_all_supported_formats():
    times = pd.Series(
        [
            "2025-02-18 13:34:01.352",
            "18-Feb-2025 13:34:01,352",
            "18-Feb-2025 13:34:01",
            "18-Feb-2025 01:34:01 PM",
        ]
    )
    parsed = parse_time_column(times)
    assert parsed.notna().all()
    assert parsed.dt.hour.tolist() == [13, 13, 13, 13]


def test_parse_time_column_unparseable_becomes_nat():
    assert parse_time_column(pd.Series(["not a date"])).isna().all()


def test_clean_dataframe_sorts_and_parses_numbers():
    raw = pd.DataFrame(
        {
            "Time": ["2025-02-18 10:00:02.000", "2025-02-18 10:00:01.000", None],
            "Value": ["12.5 MW", "-3", "1"],
            "Extra": [1, 2, 3],
        }
    )
    clean = clean_dataframe(raw)
    assert list(clean.columns) == ["Time", "Value"]
    assert clean["Value"].tolist() == [-3.0, 12.5]
    assert clean["Time"].is_monotonic_increasing


def test_clean_dataframe_requires_time_and_value():
    with pytest.raises(ValueError, match="Missing required column"):
        clean_dataframe(pd.DataFrame({"Time": ["2025-01-01 00:00:00.000"]}))


def test_apply_offset_gain_does_not_mutate_input():
    df = pd.DataFrame({"Time": [pd.Timestamp("2025-01-01")], "Value": [2.0]})
    out = apply_offset_gain(df, offset=1.0, gain=10.0)
    assert out["Value"].iloc[0] == 30.0
    assert df["Value"].iloc[0] == 2.0


def test_load_file_content_reads_csv_and_excel_bytes():
    frame = pd.DataFrame({"Time": ["2025-01-01 00:00:00"], "Value": [1.5]})
    csv = frame.to_csv(index=False).encode()
    assert load_file_content("a.CSV", csv)["Value"].tolist() == [1.5]

    buffer = io.BytesIO()
    frame.to_excel(buffer, index=False)
    assert load_file_content("a.xlsx", buffer.getvalue())["Value"].tolist() == [1.5]


def test_load_file_content_reraises_unreadable_files():
    with pytest.raises(Exception):  # noqa: B017 - pandas raises several types
        load_file_content("broken.xlsx", b"not an excel file")
