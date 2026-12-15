import pandas as pd
import streamlit as st

from dataviz.logic.combine import (
    FILL_NAN_METHODS,
    RESAMPLING_INTERVALS,
    RESAMPLING_METHODS,
    estimate_output_rows,
    fill_nan,
)
from dataviz.logic.exports import series_to_excel_bytes, zip_files
from dataviz.ui.cached import cached_combine_series
from dataviz.ui.widgets import checkbox_group

LARGE_OUTPUT_ROWS = 1_000_000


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
        for file_key in st.session_state.processed_data
    }

    # Initialize session_state defaults
    if "user_config" not in st.session_state:
        st.session_state.user_config = {}

    # Set default for select_all only on first load
    if "select_all" not in st.session_state.user_config:
        st.session_state.user_config["select_all"] = True

    col1, col2 = st.columns([1, 1])

    # Sidebar option to choose resampling interval
    col1.subheader("⏳ Resampling Settings")

    resampling_interval = col1.selectbox(
        "Choose Resampling Interval",
        options=list(RESAMPLING_INTERVALS),
        index=RESAMPLING_INTERVALS.index(
            st.session_state.user_config[
                "resampling_interval"
            ]  # Default from session_state
        ),
        help="This determines how frequently data points are interpolated.",
    )
    st.session_state.user_config["resampling_interval"] = resampling_interval

    resampling_method = col1.selectbox(
        "Choose Resampling Method",
        options=list(RESAMPLING_METHODS),
        index=RESAMPLING_METHODS.index(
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

    st.write("Select Files to Combine")

    selected_files, select_all = checkbox_group(
        available_files,
        store=st.session_state.user_config.setdefault("file_group", {}),
        select_all_label="Select All Files",
        select_all_key="select_all_files",
        key_prefix="file_checkbox_",
        select_all_default=st.session_state.user_config["select_all"],
    )
    st.session_state.user_config["select_all"] = select_all

    # Store selected files
    st.session_state.user_config["selected_files"] = selected_files

    selected_series = {
        st.session_state.processed_data[key]["column_name"]: (
            st.session_state.processed_data[key]["processed_df"]
        )
        for key in selected_files
    }
    estimated_rows = estimate_output_rows(selected_series, resampling_interval)
    if estimated_rows > LARGE_OUTPUT_ROWS:
        st.warning(
            f"⚠️ This will produce about {estimated_rows:,} rows per series and may be "
            "slow. Use a larger interval or a time filter."
        )

    if st.button("🚀 Combine Data"):
        if not selected_files:
            st.info("Select at least one file to combine.")
        else:
            try:
                st.session_state.combined_data = cached_combine_series(
                    selected_series,
                    resampling_interval,
                    resampling_method,
                    start=start_time_str,
                    end=end_time_str,
                )
            except Exception as e:
                st.error(f"⚠️ Combine Error: {e}")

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

        st.dataframe(data_to_display, width="stretch")

        with st.expander("📦 Download All Combined Data", expanded=False):
            if st.button("Prepare ZIP for Download"):
                with st.spinner("Generating ZIP file..."):
                    st.session_state["prepared_zip"] = zip_files(
                        {
                            f"{column}.xlsx": series_to_excel_bytes(
                                combined_data, column
                            )
                            for column in combined_data.columns
                            if column != "Time"
                        }
                    )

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


def apply_fill_nan_filter(df: pd.DataFrame) -> pd.DataFrame:
    """Apply a filter to fill NaN values in the data if enabled by the user."""
    if not df.empty:
        st.sidebar.subheader("Fill NaN Values Settings")
        fill_nan_method = st.sidebar.selectbox(
            "Choose fill NaN method",
            options=list(FILL_NAN_METHODS),
            index=FILL_NAN_METHODS.index(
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
                df = fill_nan(df, fill_nan_method, selected_columns)
            else:
                st.warning("No columns selected for filling NaN values.")

    return df


def update_time_filter(df_combined: pd.DataFrame) -> None:
    """Update time filter if needed."""
    if not df_combined.empty:
        if st.session_state.user_config["start_time"] == "":
            start_time_df = df_combined["Time"].min().strftime("%Y-%m-%d %H:%M:%S")
            st.session_state.user_config["start_time"] = start_time_df
        if st.session_state.user_config["end_time"] == "":
            end_time_df = df_combined["Time"].max().strftime("%Y-%m-%d %H:%M:%S")
            st.session_state.user_config["end_time"] = end_time_df
