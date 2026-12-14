import streamlit as st
from combine_data import combine_data_module
from create_data import create_data_module
from create_rte_format import rte_format_module
from data_processing import data_processing_module
from docs import show_documentation
from plot_data import plot_data_module

MODULES = {
    "🔄 Data Processing": data_processing_module,
    "➕ Create New Data": create_data_module,
    "🔗 Combine Data": combine_data_module,
    "🧾 RTE Format": rte_format_module,
    "📊 Plot Data": plot_data_module,
    "📖 Documentation": show_documentation,
}


def main():
    st.set_page_config(page_title="DataViz", layout="wide")
    st.title("DataViz Tool")

    st.sidebar.header("Navigation")
    selected_module = st.sidebar.radio("Select Module", list(MODULES.keys()))

    # Call the corresponding module function
    MODULES[selected_module]()


if __name__ == "__main__":
    main()
