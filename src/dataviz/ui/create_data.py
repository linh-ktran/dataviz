import io
import json
import logging
import os
import zipfile
from datetime import datetime

import pandas as pd
import plotly.express as px
import streamlit as st

logging.basicConfig(level=logging.INFO)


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

    if "select_all_new_data" not in st.session_state.new_data:
        st.session_state.new_data["select_all_new_data"] = False

    if "new_data_checkbox_states" not in st.session_state.new_data:
        st.session_state.new_data["new_data_checkbox_states"] = {}

    if "select_all_clicked_new_data" not in st.session_state.new_data:
        st.session_state.new_data["select_all_clicked_new_data"] = False

    available_files = {
        file_key: st.session_state.processed_data[file_key]["column_name"]
        for file_key in st.session_state.processed_data.keys()
    }
    file_keys = list(available_files.keys())

    # "Select All" checkbox
    select_all = st.checkbox(
        "Select All Datasets",
        value=st.session_state.new_data["select_all_new_data"],
        key="select_all_datasets_checkbox",
    )
    st.session_state.new_data["select_all_new_data"] = select_all

    # Select All logic
    if select_all and not st.session_state.new_data["select_all_clicked_new_data"]:
        for file in file_keys:
            st.session_state.new_data["new_data_checkbox_states"][file] = True
        st.session_state.new_data["select_all_clicked_new_data"] = True
    elif not select_all and st.session_state.new_data["select_all_clicked_new_data"]:
        for file in file_keys:
            st.session_state.new_data["new_data_checkbox_states"][file] = False
        st.session_state.new_data["select_all_clicked_new_data"] = False

    # Display checkboxes in columns
    num_columns = 3
    columns = st.columns(num_columns)
    selected_datasets = []

    for i, file in enumerate(file_keys):
        col = columns[i % num_columns]
        with col:
            if file not in st.session_state.new_data["new_data_checkbox_states"]:
                st.session_state.new_data["new_data_checkbox_states"][file] = False

            checked = st.checkbox(
                label=available_files[file],
                value=st.session_state.new_data["new_data_checkbox_states"][file],
                key=f"new_data_checkbox_{file}",
            )
            st.session_state.new_data["new_data_checkbox_states"][file] = checked

            if checked:
                selected_datasets.append(file)

    # Store selected datasets
    st.session_state.new_data["selected_datasets"] = selected_datasets

    # Options for resampling frequencies
    options = ["100ms", "500ms", "1s", "4s", "5s", "10s", "1H"]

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
        "Enter formula (e.g., `Value_1 + Value_2 * 0.5`)",
        value=default_formula,
        help="Use column names like `Value_1`, `Value_2`, etc.",
    )
    st.session_state.new_data["new_data_formula"] = new_data_formula

    if st.button("➕ Add New Data"):
        try:
            combined_df = None
            for file_key in selected_datasets:
                column_name = st.session_state.processed_data[file_key]["column_name"]
                df = st.session_state.processed_data[file_key]["processed_df"][
                    ["Time", "Value"]
                ].copy()
                df = df.rename(
                    columns={"Value": column_name}
                )  # Standardize names to avoid confusion
                df["Time"] = pd.to_datetime(df["Time"])

                df = df.drop_duplicates(subset="Time")
                df = df.set_index("Time")
                df = df.resample(resample_freq).ffill()
                df = df[
                    ~df.index.duplicated(keep="first")
                ]  # Ensure the resampled index is unique
                df = df.reset_index()

                if combined_df is None:
                    combined_df = df
                else:
                    combined_df = pd.merge(combined_df, df, on="Time", how="outer")

            required_columns = [available_files[file] for file in selected_datasets]
            missing_columns = [
                col for col in required_columns if col not in combined_df.columns
            ]

            if missing_columns:
                raise ValueError(f"Missing columns in data: {missing_columns}")

            combined_df[new_data_name] = combined_df.eval(new_data_formula)
            new_series = combined_df[["Time", new_data_name]].copy()
            new_series = new_series.rename(columns={new_data_name: "Value"})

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
        for file_key in st.session_state.processed_data.keys()
    }
    available_files_df = pd.DataFrame(
        available_files.items(),
        columns=["Original Column Name", "Processed Column Name"],
    )
    st.dataframe(available_files_df, use_container_width=True)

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
        st.plotly_chart(fig, use_container_width=True)

    st.write("#### Download processed data")
    # Button to download all processed data
    if st.button("📥 Download All Processed Data"):
        zip_buffer = io.BytesIO()

        with zipfile.ZipFile(zip_buffer, "w") as zip_file:
            for file_key, data in st.session_state.processed_data.items():
                processed_df = data["processed_df"]
                col_name = data["column_name"]
                xlsx_buffer = io.BytesIO()
                with pd.ExcelWriter(xlsx_buffer, engine="xlsxwriter") as writer:
                    processed_df[["Time", "Value"]].to_excel(
                        writer, index=False, sheet_name="Sheet1"
                    )
                xlsx_buffer.seek(0)
                zip_file.writestr(f"{col_name}.xlsx", xlsx_buffer.read())

        zip_buffer.seek(0)

        st.download_button(
            label="⬇️ Click to download ZIP",
            data=zip_buffer,
            file_name=f"all_processed_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip",
            mime="application/zip",
        )
