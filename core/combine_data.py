import io
import logging
import zipfile
from datetime import datetime

import numpy as np
import pandas as pd
import streamlit as st

logging.basicConfig(level=logging.INFO)


def combine_data_module():
    st.header("🔗 Combine Data")

    # Initialize session state for storing combined data
    if "combined_data" not in st.session_state:
        st.session_state.combined_data = None

    # Initialize session state for user config if not set
    if "user_config" not in st.session_state:
        st.session_state.user_config = {
            "select_all": False,
            "selected_files": [],
            "resampling_interval": "4s",
            "resampling_method": "ffill",
            "fill_nan_method": None,
            "start_time": "",
            "end_time": "",
            "fill_nan_selected_columns": [],
        }

    if not st.session_state.get("processed_data"):
        st.info("Upload and process files in 'Data Pretreatment' before combining.")
        return

    available_files = {
        file_key: st.session_state.processed_data[file_key]["column_name"]
        for file_key in st.session_state.processed_data.keys()
    }

    # Initialize session_state defaults
    if "user_config" not in st.session_state:
        st.session_state.user_config = {}

    # Set default for select_all only on first load
    if "select_all" not in st.session_state.user_config:
        st.session_state.user_config["select_all"] = True

    if "file_checkbox_states" not in st.session_state.user_config:
        st.session_state.user_config["file_checkbox_states"] = {}

    if "select_all_clicked_files" not in st.session_state.user_config:
        st.session_state.user_config["select_all_clicked_files"] = False

    col1, col2 = st.columns([1, 1])

    # Sidebar option to choose resampling interval
    col1.subheader("⏳ Resampling Settings")

    resampling_interval = col1.selectbox(
        "Choose Resampling Interval",
        options=["100ms", "500ms", "1s", "4s", "5s", "10s", "1H"],
        index=["100ms", "500ms", "1s", "4s", "5s", "10s", "1H"].index(
            st.session_state.user_config[
                "resampling_interval"
            ]  # Default from session_state
        ),
        help="This determines how frequently data points are interpolated.",
    )
    st.session_state.user_config["resampling_interval"] = resampling_interval

    # Show the warning only if the user selects "100ms"
    if resampling_interval == "100ms":
        col1.warning(
            "⚠️ Warning: Resampling more than 2 hours of data at 100ms may cause the app to become unresponsive.\n"
            "Consider time filtering your data before resampling."
        )

    resampling_method = col1.selectbox(
        "Choose Resampling Method",
        options=["ffill", "bfill"],
        index=["ffill", "bfill"].index(
            st.session_state.user_config["resampling_method"]
        ),  # Default from session_state
        help="Choose how to fill missing data points: forward fill (ffill) or backward fill (bfill).",
    )
    st.session_state.user_config["resampling_method"] = resampling_method

    # Display more detailed information about the selected method
    if resampling_method == "ffill":
        col1.write(
            "Forward Fill (ffill) fills missing values by **propagating the last valid value forward**."
        )
    elif resampling_method == "bfill":
        col1.write(
            "Backward Fill (bfill) fills missing values by **using the next valid value after the missing data**."
        )

    col2.subheader("⏱️ Time Filter Settings (Optional)")
    # Defaults from session or global bounds
    start_time_default = st.session_state.user_config.get("start_time", "")
    end_time_default = st.session_state.user_config.get("end_time", "")

    start_time_str = col2.text_input(
        "Start Time (YYYY-MM-DD HH:MM:SS)",
        start_time_default,
        key="start_time_combined",
    )
    end_time_str = col2.text_input(
        "End Time (YYYY-MM-DD HH:MM:SS)", end_time_default, key="end_time_combined"
    )

    # Save into session for access in filtering
    st.session_state.user_config["start_time"] = start_time_str
    st.session_state.user_config["end_time"] = end_time_str

    file_keys = list(available_files.keys())
    st.write("Select Files to Combine")

    # "Select All Files" checkbox
    select_all = st.checkbox(
        "Select All Files",
        value=st.session_state.user_config["select_all"],
        key="select_all_files",
    )
    st.session_state.user_config["select_all"] = select_all

    # Auto-check all files on first load if select_all is True and checkboxes not yet initialized
    if select_all and not st.session_state.user_config["select_all_clicked_files"]:
        for file in file_keys:
            st.session_state.user_config["file_checkbox_states"][file] = True
        st.session_state.user_config["select_all_clicked_files"] = True

    # When unchecking Select All, uncheck all boxes
    elif not select_all and st.session_state.user_config["select_all_clicked_files"]:
        for file in file_keys:
            st.session_state.user_config["file_checkbox_states"][file] = False
        st.session_state.user_config["select_all_clicked_files"] = False

    # Show checkboxes in columns
    num_columns = 3
    columns = st.columns(num_columns)
    selected_files = []

    for i, file in enumerate(file_keys):
        col = columns[i % num_columns]
        with col:
            st.session_state.user_config["file_checkbox_states"].setdefault(file, False)

            checked = st.checkbox(
                label=available_files[file],
                value=st.session_state.user_config["file_checkbox_states"][file],
                key=f"file_checkbox_{file}",
            )
            st.session_state.user_config["file_checkbox_states"][file] = checked

            if checked:
                selected_files.append(file)

    # Store selected files
    st.session_state.user_config["selected_files"] = selected_files

    if st.button("🚀 Combine Data"):
        if not selected_files:
            st.info("Select at least one file to combine.")
        else:
            dfs_to_combine = []
            for file_key in selected_files:
                column_name = st.session_state.processed_data[file_key]["column_name"]
                df = st.session_state.processed_data[file_key]["processed_df"]
                df = ensure_datetime_index(df)

                # Apply time filter BEFORE resampling
                df = apply_time_filter_to_df(df)

                # Resample the dataframe
                df = resample_dataframe(df, resampling_interval, resampling_method)
                df = df.rename(columns={"Value": column_name})
                df.set_index("Time", inplace=True)
                dfs_to_combine.append(df[column_name])

            # Merge all with outer join
            combined_df = pd.concat(dfs_to_combine, axis=1).reset_index()
            # Store combined data persistently
            st.session_state.combined_data = combined_df

    # Display combined data if it exists
    if st.session_state.get("combined_data") is not None:
        st.session_state.combined_data = apply_fill_nan_filter(
            st.session_state.combined_data
        )
        combined_data = st.session_state.combined_data
        update_time_filter(combined_data)

        st.write(f"### Combined Data Preview (Resampled at {resampling_interval})")
        if len(combined_data) > 1000:
            show_full = st.checkbox("Show full data")
            data_to_display = combined_data if show_full else combined_data.head(1000)
        else:
            data_to_display = combined_data

        st.dataframe(data_to_display, use_container_width=True)

        with st.expander("📦 Download All Combined Data", expanded=False):
            if st.button("Prepare ZIP for Download"):
                with st.spinner("Generating ZIP file..."):
                    zip_buffer = io.BytesIO()
                    with zipfile.ZipFile(
                        zip_buffer, "w", zipfile.ZIP_DEFLATED
                    ) as zip_file:
                        for column in combined_data.columns:
                            if column != "Time":
                                excel_bytes = generate_excel(combined_data, column)
                                zip_file.writestr(f"{column}.xlsx", excel_bytes)
                    zip_buffer.seek(0)
                    st.session_state["prepared_zip"] = zip_buffer.getvalue()

            # Show download button only if ZIP is ready
            if "prepared_zip" in st.session_state:
                st.download_button(
                    label="⬇️ Download All as ZIP",
                    data=st.session_state["prepared_zip"],
                    file_name="Combined_Data.zip",
                    mime="application/zip",
                    key="download_all_zip",
                )
            else:
                st.info("Click 'Prepare ZIP for Download' to enable the ZIP download.")
    else:
        st.info("Click 'Combine Data' to generate results.")


def generate_excel(df, col):
    safe_column_name = sanitize_sheet_name(col)
    buffer = io.BytesIO()

    # Convert "Time" column to 24-hour string format without AM/PM
    export_df = df[["Time", col]].copy()
    export_df["Time"] = pd.to_datetime(
        export_df["Time"]
    )  # .dt.strftime("%Y-%m-%d %H:%M:%S")
    export_df = export_df.rename(columns={col: "Value"})

    with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
        export_df.to_excel(writer, index=False, sheet_name=safe_column_name)

    buffer.seek(0)
    return buffer.getvalue()


def sanitize_sheet_name(name, max_length=31):
    return name[:max_length]


def ensure_datetime_index(df: pd.DataFrame) -> pd.DataFrame:
    """Ensure the 'Time' column is in datetime format and set as index after
    dropping NaT."""
    df["Time"] = pd.to_datetime(
        df["Time"], format="%d-%b-%Y %H:%M:%S.%f", errors="coerce"
    )
    df = df.dropna(subset=["Time"])
    df = df.drop_duplicates(subset=["Time"]).set_index("Time")
    return df


def resample_dataframe(df: pd.DataFrame, interval: str, method: str) -> pd.DataFrame:
    """Resample dataframe using the provided interval and method."""
    resampled = df.resample(interval)
    if method == "ffill":
        resampled = resampled.ffill()
    else:  # For bfill
        resampled = resampled.bfill()
    return resampled.reset_index()


def fill_nan_all_columns(df: pd.DataFrame, method: str) -> pd.DataFrame:
    """Apply the NaN filling method to all columns except 'Time'.

    Supported methods: "NaN" (do nothing), "0", "mean", "median",
    "mode", "ffill", "bfill".
    """
    if method == "NaN":
        # Do nothing if 'NaN' is selected.
        return df

    for col in df.columns:
        if col == "Time":
            continue
        if method == "0":
            df[col] = df[col].fillna(0)
        elif method == "mean":
            df[col] = df[col].fillna(df[col].mean())
        elif method == "median":
            df[col] = df[col].fillna(df[col].median())
        elif method == "mode":
            mode_values = df[col].mode()
            df[col] = df[col].fillna(mode_values[0] if not mode_values.empty else 0)
        elif method in {"ffill", "bfill"}:
            df[col] = df[col].fillna(method=method)
    return df


def apply_fill_nan_filter(df: pd.DataFrame) -> pd.DataFrame:
    """Apply a filter to fill NaN values in the data if enabled by the user."""
    if not df.empty:
        st.sidebar.subheader("Fill NaN Values Settings")
        fill_nan_method = st.sidebar.selectbox(
            "Choose fill NaN method",
            options=[None, "0", "mean", "median", "mode", "ffill", "bfill"],
            index=[None, "0", "mean", "median", "mode", "ffill", "bfill"].index(
                st.session_state.user_config[
                    "fill_nan_method"
                ]  # Default from session_state
            ),
            help="This determines how NaN values are filled.",
        )
        st.session_state.user_config["fill_nan_method"] = fill_nan_method

        col_list = [col for col in df.columns if col != "Time"]

        # Get the stored selected columns or fallback to an empty list
        stored_selected = st.session_state.user_config.get(
            "fill_nan_selected_columns", []
        )

        # If stored_selected is empty, select all columns by default
        if not stored_selected:
            stored_selected = col_list  # Select all by default

        # Filter to keep only valid columns
        default_selection = [col for col in stored_selected if col in col_list]

        st.sidebar.markdown("**Select Columns to Fill NaN**")
        selected_columns = []

        # Loop through each column and create checkboxes
        for col in col_list:
            default_checked = col in default_selection
            if st.sidebar.checkbox(col, value=default_checked, key=f"checkbox_{col}"):
                selected_columns.append(col)

        st.session_state.user_config["fill_nan_selected_columns"] = selected_columns

        if st.sidebar.button("Fill NaN"):
            if selected_columns:
                for col in selected_columns:
                    df[col] = fill_nan_all_columns(df[[col]], fill_nan_method)[col]
            else:
                st.warning("No columns selected for filling NaN values.")

    return df


def apply_time_filter_to_df(df: pd.DataFrame) -> pd.DataFrame:
    """Applies time filter to a given DataFrame using session config values."""
    if df.empty:
        return df

    start_time_str = st.session_state.user_config.get("start_time", "")
    end_time_str = st.session_state.user_config.get("end_time", "")

    if start_time_str and end_time_str:
        start_time = pd.to_datetime(start_time_str, errors="coerce")
        end_time = pd.to_datetime(end_time_str, errors="coerce")

        if pd.notnull(start_time) and pd.notnull(end_time):
            df = df[(df.index >= start_time) & (df.index <= end_time)]

    return df


def update_time_filter(df_combined: pd.DataFrame) -> pd.DataFrame:
    """Update time filter if needed."""
    if not df_combined.empty:
        if st.session_state.user_config["start_time"] == "":
            start_time_df = df_combined["Time"].min().strftime("%Y-%m-%d %H:%M:%S")
            st.session_state.user_config["start_time"] = start_time_df
        if st.session_state.user_config["end_time"] == "":
            end_time_df = df_combined["Time"].max().strftime("%Y-%m-%d %H:%M:%S")
            st.session_state.user_config["end_time"] = end_time_df
