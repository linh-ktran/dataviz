import streamlit as st


def show_documentation():
    st.header("Documentation")
    st.write(
        """
        ## DataViz Tool Documentation

        The DataViz Tool is designed to streamline data processing, merging, and visualization tasks. 
        It provides an intuitive interface for working with datasets and generating insights.

        ### Features:
        - **Data Processing**: Clean, preprocess, and transform your data for analysis.
        - **Combine Data**: Merge multiple datasets into a dataframe with one Time column.
        - **Create New Data**: Calculate new datasets from given formula.
        - **RTE Format**: Convert datasets into the RTE-specific format.
        - **Plot Data**: Create interactive visualizations to explore and analyze your data.
        """
    )
