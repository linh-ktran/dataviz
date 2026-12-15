"""Cached wrappers around the heavy pandas operations (keyed on their inputs)."""

import pandas as pd
import streamlit as st

from dataviz.logic import combine, formulas


@st.cache_data(show_spinner="Combining series...", max_entries=8)
def cached_combine_series(
    series: dict[str, pd.DataFrame],
    interval: str,
    method: str,
    start: str | None = None,
    end: str | None = None,
) -> pd.DataFrame:
    return combine.combine_series(series, interval, method, start=start, end=end)


@st.cache_data(show_spinner="Computing new series...", max_entries=8)
def cached_compute_new_series(
    series: dict[str, pd.DataFrame], interval: str, formula: str
) -> pd.DataFrame:
    return formulas.compute_new_series(series, interval, formula)
