"""Streamlit entry point: sidebar navigation between the tool's modules."""

import streamlit as st

from dataviz.ui.combine_data import combine_data_module
from dataviz.ui.create_data import create_data_module
from dataviz.ui.create_rte_format import rte_format_module
from dataviz.ui.data_processing import data_processing_module
from dataviz.ui.docs import show_documentation
from dataviz.ui.plot_data import plot_data_module

MODULES = {
    "🔄 Data Processing": data_processing_module,
    "➕ Create New Data": create_data_module,
    "🔗 Combine Data": combine_data_module,
    "🧾 RTE Format": rte_format_module,
    "📊 Plot Data": plot_data_module,
    "📖 Documentation": show_documentation,
}


def main() -> None:
    st.set_page_config(page_title="DataViz", layout="wide")
    st.title("DataViz Tool")

    st.sidebar.header("Navigation")
    selected_module = st.sidebar.radio("Select Module", list(MODULES))
    MODULES[selected_module]()


if __name__ == "__main__":
    main()
