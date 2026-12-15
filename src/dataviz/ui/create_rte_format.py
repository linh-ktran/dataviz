from datetime import datetime

import numpy as np
import streamlit as st

from dataviz.logic.rte import (
    DEFAULT_RTE_COLUMNS,
    add_columns,
    remove_columns,
    to_rte_csv,
)


def rte_format_module():
    # --- Convert to RTE format ---
    st.header("🧾 Save Data in RTE Format")

    if not (
        "combined_data" in st.session_state
        and st.session_state.combined_data is not None
        and not st.session_state.combined_data.empty
    ):
        st.info("Ensure you have combined data before save data in rte format.")
        return

    combined_data = st.session_state.combined_data

    st.subheader("Select Columns for RTE Format")

    # Initialize or fetch the list of columns stored in session_state
    if "list_rte_columns" not in st.session_state:
        st.session_state.list_rte_columns = list(DEFAULT_RTE_COLUMNS)

    # Add multiple RTE columns**
    add_new_columns = st.checkbox("Add New RTE Columns", value=False)
    if add_new_columns:
        new_col_names = st.text_area(
            "Enter New Column Names (comma separated)", key="new_rte_cols"
        )
        if st.button("Add Columns"):
            new_columns = [
                col.strip() for col in new_col_names.split(",") if col.strip()
            ]
            if new_columns:
                add_columns_to_list(new_columns)

    # Remove multiple RTE columns**
    remove_columns = st.checkbox("Remove RTE Columns", value=False)
    if remove_columns:
        cols_to_remove = st.multiselect(
            "Select Columns to Remove",
            options=st.session_state.list_rte_columns,
            key="remove_cols",
        )
        if st.button("Remove Columns") and cols_to_remove:
            remove_columns_from_list(cols_to_remove)

    # Helper function to select columns with NaN option
    def select_column(label, key):
        default = st.session_state.get(f"rte_selected_{key}", "NaN")
        selected = st.selectbox(
            label,
            ["NaN"] + list(combined_data.columns),
            index=(["NaN"] + list(combined_data.columns)).index(default),
            key=f"selectbox_{key}",
        )
        st.session_state[f"rte_selected_{key}"] = selected  # Save the selected value
        return np.nan if selected == "NaN" else combined_data[selected]

    # Restore df_rte if already stored, else initialize
    if "df_rte" in st.session_state:
        df_rte = st.session_state.df_rte.copy()
    else:
        df_rte = combined_data[["Time"]].copy()

    if "additional_cols_rte" not in st.session_state:
        st.session_state.additional_cols_rte = []

    # Dynamic column selection
    for col in st.session_state.list_rte_columns:
        df_rte[col] = select_column(f"{col}:", col)

    # --- Optional: Include additional columns directly ---
    st.markdown("#### Select Additional Columns to Include (Optional)")
    additional_cols = [
        col
        for col in combined_data.columns
        if col != "Time" and col not in st.session_state.list_rte_columns
    ]

    additional_cols_rte = []
    cols_per_row = 3
    columns_ui = st.columns(cols_per_row)

    for idx, col in enumerate(additional_cols):
        with columns_ui[idx % cols_per_row]:
            if st.checkbox(f"{col}", key=f"include_{col}"):
                additional_cols_rte.append(col)

    # Button to include selected columns ---
    if st.button("✅ Include Selected Columns"):
        for col in additional_cols_rte:
            df_rte[col] = combined_data[col]

    # Button to remove selected columns ---
    if st.button("❌ Remove Selected Columns"):
        for col in st.session_state.additional_cols_rte:
            if col in df_rte.columns:
                df_rte.drop(columns=col, inplace=True)
        st.session_state.additional_cols_rte = []

    # Save results to session_state
    st.session_state.df_rte = df_rte
    st.session_state.additional_cols_rte = additional_cols_rte

    # Show preview of transformed data
    st.write("### RTE-formatted Data Preview")

    if len(df_rte) > 1000:
        show_full = st.checkbox("Show full rte data")
        data_to_display = df_rte if show_full else df_rte.head(1000)
    else:
        data_to_display = df_rte

    st.dataframe(data_to_display, width="stretch")

    # Download RTE data
    rte_csv = to_rte_csv(df_rte)
    st.download_button(
        label="📥 Download RTE Data",
        data=rte_csv,
        file_name=f"rte_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
        mime="text/csv",
        key="download_rte_data",
    )


def add_columns_to_list(new_columns):
    """Add column names to the session's RTE column list, reporting skipped ones."""
    updated, skipped = add_columns(st.session_state.list_rte_columns, new_columns)
    st.session_state.list_rte_columns = updated
    for name in new_columns:
        name = name.strip()
        if name in skipped or not name:
            st.warning(f"Column '{name}' is empty or already exists.")
        else:
            st.success(f"Added new column: {name}")


def remove_columns_from_list(columns_to_remove):
    """Remove column names from the session's RTE column list."""
    st.session_state.list_rte_columns = remove_columns(
        st.session_state.list_rte_columns, columns_to_remove
    )
    st.success(f"Removed column(s): {', '.join(columns_to_remove)}")
