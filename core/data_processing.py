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


def data_processing_module():
    st.header("🔄 Data Processing Module")
    st.write(
        "Upload your CSV or Excel files—or enter a folder path—to apply transformations and visualize raw vs. processed data."
    )

    st.subheader("1. Upload Files")
    # File uploader for individual files
    uploaded_files = st.file_uploader(
        "Upload CSV/Excel Files",
        type=["csv", "xlsx", "xls"],
        accept_multiple_files=True,
    )

    # Text input for a folder path (optional)
    folder_path = st.text_input("Or enter Folder Path (Optional)", value="")

    # Initialize session state if not already set
    if "uploaded_files" not in st.session_state:
        st.session_state.uploaded_files = {}
        st.session_state.processed_data = {}

    if "config" not in st.session_state:
        st.session_state.config = {}

    # Process files uploaded manually
    if uploaded_files:
        for file in uploaded_files:
            if file.name not in st.session_state.uploaded_files:
                st.session_state.uploaded_files[file.name] = file.getvalue()

    # Process files from folder if a valid path is provided
    if folder_path and os.path.isdir(folder_path):
        st.info(f"Loading files from subfolders in: {folder_path}")
        load_files_from_subfolders(folder_path)

    # Add configuration upload/download options
    with st.expander("⚙️ Config Management", expanded=False):
        upload_config_json()
        save_current_config_to_json()

    # Display uploaded files
    if st.session_state.uploaded_files:
        st.write("#### Uploaded Files")
        uploaded_files_df = pd.DataFrame(
            list(st.session_state.uploaded_files.keys()), columns=["File Name"]
        )
        st.dataframe(uploaded_files_df, use_container_width=True)

        # --- Remove multiple files section ---
        st.write("#### 🗑️ Remove Uploaded Files")
        files_to_remove = st.multiselect(
            "Select files to remove", list(st.session_state.uploaded_files.keys())
        )

        if st.button("Remove Uploaded Files"):
            # Remove selected files from uploaded_files
            for file in files_to_remove:
                del st.session_state.uploaded_files[file]
                # Also remove associated processed data if exists
                file_key = os.path.splitext(file)[0]
                st.session_state.processed_data.pop(file_key, None)
                st.session_state.config.pop(file_key, None)

            st.success(f"✅ Removed file(s): {', '.join(files_to_remove)}.")
            st.rerun()  # Refresh the page to reflect the changes

    # Process uploaded files
    if st.session_state.uploaded_files:
        st.subheader("2. Process Data")

        selected_files = list(st.session_state.uploaded_files.keys())

        for file in selected_files:
            # file_key = os.path.splitext(file)[0]
            file_key = os.path.splitext(file)[0].replace(" ", "_")

            if file_key not in st.session_state.config:
                st.session_state.config[file_key] = {}

            try:
                if file_key not in st.session_state.processed_data:
                    # Only process if not already done
                    file_content = st.session_state.uploaded_files[file]
                    df = load_file_content(file, file_content)
                    df = clean_dataframe(df)

                    # Store raw data
                    st.session_state.processed_data[file_key] = {
                        "raw_df": df.copy(),
                        "processed_df": df.copy(),
                        "column_name": file_key,
                    }

                st.subheader(f"⚙️ Settings for {file_key}")
                col1, col2 = st.columns([1, 3])

                # Col1: settings
                offset = col1.number_input(
                    f"Offset - {file_key}",
                    value=st.session_state.config[file_key].get("offset", 0.0),
                    step=1.0,
                    key=f"offset_{file_key}",
                    help="Offset to add to the original value. Processed value = (value + offset) * gain",
                )

                gain = col1.number_input(
                    f"Gain - {file_key}",
                    value=st.session_state.config[file_key].get("gain", 1.0),
                    step=0.1,
                    format="%.6f",
                    key=f"gain_{file_key}",
                    help="Gain to multiply the original value. Processed value = (value + offset) * gain",
                )

                column_name = col1.text_input(
                    f"Column Name - {file_key}",
                    value=st.session_state.config[file_key].get(
                        "column_name",
                        st.session_state.processed_data[file_key]["column_name"],
                    ),
                    key=f"col_name_{file_key}",
                )

                if " " in column_name:
                    st.warning(
                        f"⚠️ Column Name - {file_key} should not contain spaces as they cannot be used in formulas for calculations."
                    )

                st.session_state.config[file_key]["offset"] = offset
                st.session_state.config[file_key]["gain"] = gain
                st.session_state.config[file_key]["column_name"] = column_name

                # 🚀 Process Data
                processed_df = st.session_state.processed_data[file_key][
                    "raw_df"
                ].copy()
                processed_df["Value"] = (processed_df["Value"] + offset) * gain
                st.session_state.processed_data[file_key]["processed_df"] = processed_df
                st.session_state.processed_data[file_key]["column_name"] = column_name

                # Col2: display data
                with st.expander(f"📂 Raw data - {file_key}", expanded=False):
                    st.dataframe(
                        st.session_state.processed_data[file_key]["raw_df"],
                        use_container_width=True,
                    )

                if (
                    st.session_state.processed_data[file_key]["processed_df"]
                    is not None
                ):
                    processed_df = st.session_state.processed_data[file_key][
                        "processed_df"
                    ]

                    with st.expander(
                        f"📂 Processed data - {column_name}", expanded=False
                    ):
                        st.dataframe(
                            processed_df[["Time", "Value"]], use_container_width=True
                        )
                        csv = (
                            processed_df[["Time", "Value"]]
                            .to_csv(index=False)
                            .encode("utf-8")
                        )

                    # Plot raw and processed data together
                    raw_df = st.session_state.processed_data[file_key]["raw_df"].copy()
                    raw_df["Type"] = "Raw"
                    processed_df["Type"] = "Processed"
                    combined_plot_df = pd.concat([processed_df, raw_df])
                    combined_plot_df = combined_plot_df[["Time", "Value", "Type"]]

                    fig_combined = px.line(
                        combined_plot_df,
                        x="Time",
                        y="Value",
                        color="Type",
                        title=f"Plot - {column_name}",
                        labels={"Value": "Value", "Time": "Time"},
                        color_discrete_map={"Processed": "blue", "Raw": "orange"},
                    )

                    for trace in fig_combined.data:
                        if trace.name == "Raw":
                            # trace.update(mode="lines", line=dict(dash="dot"))
                            trace.update(visible="legendonly", line=dict(dash="dot"))

                    # fig_combined.update_layout(height=500)
                    fig_combined.update_layout(
                        autosize=True,
                        margin=dict(l=40, r=40, t=40, b=40),
                    )
                    col2.plotly_chart(fig_combined, use_container_width=True)

            except Exception as e:
                logging.exception(f"Failed to process {file_key}")
                st.error(f"⚠️ Data Processing Error {file_key}: {str(e)}")

    st.markdown(
        """
    ---
    #### Notes:
    - **Time Format**: (e.g.'18-Feb-2025 13:34:01,352').
    - **Value**: Numeric data (e.g., power, voltage, etc.).
    - **Offset**: Adds/subtracts a constant to shift the values.
    - **Gain**: Scales the values by a multiplier.
    """
    )


def save_current_config_to_json():
    st.write("Current Config:", st.session_state.config)

    config_data = {}
    for file_key, file_data in st.session_state.processed_data.items():
        config_data[file_key] = {
            "offset": st.session_state.config.get(file_key, {}).get("offset", 0.0),
            "gain": st.session_state.config.get(file_key, {}).get("gain", 1.0),
            "column_name": file_data["column_name"],
        }

    json_str = json.dumps(config_data, indent=4)
    st.download_button(
        label="💾 Download Current Config JSON",
        data=json_str,
        file_name="data_processing_config.json",
        mime="application/json",
    )


def upload_config_json():
    """Allow user to upload a configuration JSON that updates
    st.session_state.config only when values are provided."""

    config_file = st.file_uploader(
        "Upload Configuration JSON", type=["json"], key="config_upload"
    )
    # if config_file:
    #     st.write("Uploaded Config:", json.load(config_file))
    if config_file and st.button("Apply Configuration"):
        try:
            config_data = json.load(config_file)
            for file_key, config in config_data.items():
                # Ensure the file_key exists in session_state.config
                if file_key not in st.session_state.config:
                    st.session_state.config[file_key] = {}

                # Update only if value is present in uploaded JSON
                if "offset" in config and config["offset"] is not None:
                    st.session_state.config[file_key]["offset"] = config["offset"]
                if "gain" in config and config["gain"] is not None:
                    st.session_state.config[file_key]["gain"] = config["gain"]
                if "column_name" in config and config["column_name"]:
                    st.session_state.config[file_key]["column_name"] = config[
                        "column_name"
                    ]

            st.success("✅ Configuration loaded successfully!")
        except Exception as e:
            st.error(f"⚠️ Error loading configuration: {str(e)}")


def load_files_from_subfolders(parent_folder):
    """Recursively loads all CSV/Excel files from subfolders in the given
    folder path."""
    for root, dirs, files in os.walk(parent_folder):
        folder_name = os.path.basename(root)
        for file in files:
            if file.lower().endswith((".csv", ".xlsx", ".xls")):
                full_path = os.path.join(root, file)
                with open(full_path, "rb") as f:
                    content = f.read()
                new_file_name = f"{folder_name}_{file}"
                if new_file_name not in st.session_state.uploaded_files:
                    st.session_state.uploaded_files[new_file_name] = content


def load_file_content(file_key, content):
    try:
        if file_key.lower().endswith(".csv"):
            return pd.read_csv(pd.io.common.BytesIO(content), sep=",")
        else:
            return pd.read_excel(pd.io.common.BytesIO(content))
    except Exception as e:
        logging.error(f"Failed to read {file_key}: {e}")
        raise


def clean_dataframe(df):
    df = df[["Time", "Value"]].dropna()

    if pd.api.types.is_datetime64_any_dtype(df["Time"]):
        time_parsed = df["Time"]
    else:
        time_str = df["Time"].astype(str).str.replace(",", ".", regex=False)

        # Try ISO format: 24-hour with milliseconds
        time_parsed = pd.to_datetime(
            time_str, format="%Y-%m-%d %H:%M:%S.%f", errors="coerce"
        )

        # Fallbacks
        mask = time_parsed.isna()
        time_parsed[mask] = pd.to_datetime(
            time_str[mask], format="%d-%b-%Y %H:%M:%S.%f", errors="coerce"
        )

        mask = time_parsed.isna()
        time_parsed[mask] = pd.to_datetime(
            time_str[mask], format="%d-%b-%Y %H:%M:%S", errors="coerce"
        )

        mask = time_parsed.isna()
        time_parsed[mask] = pd.to_datetime(
            time_str[mask], format="%d-%b-%Y %I:%M:%S %p", errors="coerce"
        )

    df["Time"] = time_parsed

    df["Value"] = (
        df["Value"]
        .astype(str)
        .str.replace(r"[^\d\.-]", "", regex=True)
        .replace("", pd.NA)
        .dropna()
        .astype(float)
    )

    return df.sort_values("Time").reset_index(drop=True)
