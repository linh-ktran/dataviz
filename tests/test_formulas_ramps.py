import pandas as pd
import pytest

from dataviz.logic.formulas import compute_new_series, evaluate_formula
from dataviz.logic.ramps import compute_ramp_traces


def series(values):
    return pd.DataFrame(
        {
            "Time": pd.date_range("2025-01-01", periods=len(values), freq="1s"),
            "Value": values,
        }
    )


def test_compute_new_series_applies_formula_on_aligned_data():
    out = compute_new_series(
        {"A": series([1, 2, 3]), "B": series([10, 20, 30])}, "1s", "A + B * 0.5"
    )
    assert list(out.columns) == ["Time", "Value"]
    assert out["Value"].tolist() == [6.0, 12.0, 18.0]


@pytest.mark.parametrize(
    "formula",
    [
        "",
        "   ",
        "A + @x",
        "A +",
        "B + 1",
        "__import__('os').system('id')",
        "A.sum()",
        "A[0]",
        "abs(A)",
        "A > 1",
    ],
)
def test_evaluate_formula_rejects_unsafe_or_invalid(formula):
    with pytest.raises(ValueError):
        evaluate_formula(pd.DataFrame({"A": [1]}), formula)


@pytest.mark.parametrize(
    ("formula", "expected"),
    [
        ("A + B * 2", [21, 42]),
        ("(A + B) / 2", [5.5, 11]),
        ("-A + 2 ** 2", [3, 2]),
        ("`my col` - 1", [0, 1]),
        ("5", [5, 5]),
    ],
)
def test_evaluate_formula_supported_expressions(formula, expected):
    df = pd.DataFrame({"A": [1, 2], "B": [10, 20], "my col": [1, 2]})
    assert evaluate_formula(df, formula).tolist() == expected


def test_compute_new_series_requires_input():
    with pytest.raises(ValueError, match="at least one"):
        compute_new_series({}, "1s", "A")


def test_ramp_up_envelope():
    t = pd.date_range("2025-01-01", periods=60, freq="1s")
    combined = pd.DataFrame({"Time": t, "P": [float(i) for i in range(60)]})
    traces = {
        tr.name: tr.series
        for tr in compute_ramp_traces(combined, "P", t[0], t[-1], 2.0, "up")
    }
    assert set(traces) == {"Pc+ev", "Ptol-ev"}
    assert traces["Pc+ev"].iloc[10] == 12.0
    # Before 20 s the tolerance curve is held at the first value, then delayed by 20 s.
    assert traces["Ptol-ev"].iloc[5] == 0.0 - 2.0
    assert traces["Ptol-ev"].iloc[30] == 10.0 - 2.0


def test_ramp_down_labels_and_signs():
    t = pd.date_range("2025-01-01", periods=30, freq="1s")
    combined = pd.DataFrame({"Time": t, "P": 5.0})
    traces = {
        tr.name: tr.series
        for tr in compute_ramp_traces(combined, "P", t[0], t[-1], 1.0, "down")
    }
    assert set(traces) == {"Pc-ev", "Ptol+ev"}
    assert traces["Pc-ev"].iloc[0] == 4.0
    assert traces["Ptol+ev"].iloc[0] == 6.0


def test_ramp_rejects_bad_trend_and_empty_window():
    t = pd.date_range("2025-01-01", periods=5, freq="1s")
    combined = pd.DataFrame({"Time": t, "P": 1.0})
    with pytest.raises(ValueError, match="trend"):
        compute_ramp_traces(combined, "P", t[0], t[-1], 1.0, "sideways")
    with pytest.raises(ValueError, match="No data"):
        compute_ramp_traces(
            combined,
            "P",
            pd.Timestamp("2030-01-01"),
            pd.Timestamp("2030-01-02"),
            1.0,
            "up",
        )
