import os
from datetime import datetime

import pandas as pd
import plotly.express as px
import streamlit as st

from dataviz.logic.combine import RESAMPLING_INTERVALS
from dataviz.logic.exports import series_to_excel_bytes, zip_files
from dataviz.ui.cached import cached_compute_new_series
from dataviz.ui.widgets import checkbox_group


def create_data_module():
    st.header("➕ Create New Data Module")
    st.write("Module to create new data.")

    if not st.session_state.get("processed_data"):
        st.info(
            "Upload and process files in 'Data Pretreatment' before create new data."
        )
        return

    # Section for Creating New Series Dynamically
    st.subheader("1. Create New Data")
    if "new_data" not in st.session_state:
        st.session_state.new_data = {}

    if "selected_datasets" not in st.session_state.new_data:
        st.session_state.new_data["selected_datasets"] = []

    available_files = {
        file_key: st.session_state.processed_data[file_key]["column_name"]
        for file_key in st.session_state.processed_data
    }

    selected_datasets, _ = checkbox_group(
        available_files,
        store=st.session_state.new_data.setdefault("dataset_group", {}),
        select_all_label="Select All Datasets",
        select_all_key="select_all_datasets_checkbox",
        key_prefix="new_data_checkbox_",
    )

    # Store selected datasets
    st.session_state.new_data["selected_datasets"] = selected_datasets

    # Options for resampling frequencies
    options = list(RESAMPLING_INTERVALS)

    # Get default value from session_state, or fallback to "4s"
    default_index = options.index(
        st.session_state.new_data.get("resample_freq", "4s")
        if st.session_state.new_data.get("resample_freq", "4s") in options
        else "4s"
    )

    # Resample Frequency selectbox
    resample_freq = st.selectbox(
        "Resample Frequency",
        options=options,
        index=default_index,
        help="Select frequency for resampling",
    )
    st.session_state.new_data["resample_freq"] = resample_freq

    # Get default Series Name from session_state
    default_series_name = st.session_state.new_data.get("new_data_name", "New_Series")
    new_data_name = st.text_input("Series Name", value=default_series_name)
    st.session_state.new_data["new_data_name"] = new_data_name

    # Get default formula from session_state
    default_formula = st.session_state.new_data.get("new_data_formula", "")
    new_data_formula = st.text_area(
        "Enter formula (e.g., `Power_1 + Power_2 * 0.5`)",
        value=default_formula,
        help="Use the dataset names above. Supports numbers, + - * / // % ** and parentheses; wrap names with spaces or dashes in backticks.",
    )
    st.session_state.new_data["new_data_formula"] = new_data_formula

    if st.button("➕ Add New Data"):
        try:
            new_series = cached_compute_new_series(
                {
                    st.session_state.processed_data[key]["column_name"]: (
                        st.session_state.processed_data[key]["processed_df"]
                    )
                    for key in selected_datasets
                },
                resample_freq,
                new_data_formula,
            )

            st.session_state.processed_data[f"Calculated_{new_data_name}"] = {
                "raw_df": new_series,
                "processed_df": new_series,
                "column_name": new_data_name,
            }
            st.success(f"✅ New data `{new_data_name}` added successfully!")
        except Exception as e:
            st.error(f"⚠️ Add Series Error: {str(e)}")

    st.subheader("2. Processed Data Overview")
    available_files = {
        file_key: st.session_state.processed_data[file_key]["column_name"]
        for file_key in st.session_state.processed_data
    }
    available_files_df = pd.DataFrame(
        available_files.items(),
        columns=["Original Column Name", "Processed Column Name"],
    )
    st.dataframe(available_files_df, width="stretch")

    # --- Remove multiple files section ---
    st.write("#### 🗑️ Remove Processed Data")
    data_to_remove = st.multiselect(
        "Select data to remove",
        options=list(available_files.keys()),
        format_func=lambda x: f"{available_files[x]}",
    )

    if st.button("Remove Calculated Data"):
        # Remove selected data from processed data
        for selected_file in data_to_remove:
            del st.session_state.processed_data[selected_file]
            # Also remove associated processed data if exists
            file_key = os.path.splitext(selected_file)[0]
            st.session_state.uploaded_files.pop(file_key, None)
            st.session_state.config.pop(file_key, None)

        st.success(f"✅ Successfully removed data: {', '.join(data_to_remove)}.")
        st.rerun()

    st.write("#### Show processed data")
    selected_files = st.multiselect(
        "Select data to show",
        options=list(available_files.keys()),
        format_func=lambda x: f"{available_files[x]}",
    )

    if selected_files:
        combined_plot_df = pd.DataFrame()
        for selected_file in selected_files:
            selected_file_df = st.session_state.processed_data[selected_file][
                "processed_df"
            ][["Time", "Value"]].copy()
            selected_file_column_name = st.session_state.processed_data[selected_file][
                "column_name"
            ]
            selected_file_df["Dataset"] = selected_file_column_name
            combined_plot_df = pd.concat([combined_plot_df, selected_file_df])

        fig = px.line(
            combined_plot_df,
            x="Time",
            y="Value",
            color="Dataset",
            title="Combined Plot of Selected Data",
            labels={"Value": "Value", "Time": "Time", "Dataset": "Dataset"},
        )
        st.plotly_chart(fig, width="stretch")

    st.write("#### Download processed data")
    # Button to download all processed data
    if st.button("📥 Download All Processed Data"):
        zip_bytes = zip_files(
            {
                f"{data['column_name']}.xlsx": series_to_excel_bytes(
                    data["processed_df"], sheet_name="Sheet1"
                )
                for data in st.session_state.processed_data.values()
            }
        )

        st.download_button(
            label="⬇️ Click to download ZIP",
            data=zip_bytes,
            file_name=f"all_processed_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip",
            mime="application/zip",
        )
