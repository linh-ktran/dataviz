import io
import zipfile

import pandas as pd

from dataviz.logic.exports import series_to_excel_bytes, zip_files
from dataviz.logic.rte import add_columns, remove_columns, to_rte_csv


def test_series_to_excel_roundtrip():
    df = pd.DataFrame(
        {"Time": pd.date_range("2025-01-01", periods=2, freq="1s"), "sig": [1.0, 2.0]}
    )
    data = series_to_excel_bytes(df, "sig")
    back = pd.read_excel(io.BytesIO(data))
    assert list(back.columns) == ["Time", "Value"]
    assert back["Value"].tolist() == [1.0, 2.0]


def test_zip_files_contains_all_entries():
    archive = zip_files({"a.xlsx": b"1", "b.xlsx": b"2"})
    with zipfile.ZipFile(io.BytesIO(archive)) as zf:
        assert sorted(zf.namelist()) == ["a.xlsx", "b.xlsx"]
        assert zf.read("a.xlsx") == b"1"


def test_rte_add_and_remove_columns():
    cols, skipped = add_columns(["a"], [" b ", "a", ""])
    assert cols == ["a", "b"]
    assert skipped == ["a", ""]
    assert remove_columns(cols, ["a", "zzz"]) == ["b"]


def test_to_rte_csv_is_semicolon_separated():
    df = pd.DataFrame({"Time": ["t"], "F_Hz": [50.0]})
    assert to_rte_csv(df).decode() == "Time;F_Hz\nt;50.0\n"
