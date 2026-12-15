from datetime import datetime

import pandas as pd
import plotly.express as px
import plotly.io as pio
import streamlit as st

from dataviz.logic.ramps import compute_ramp_traces
from dataviz.ui.widgets import checkbox_group


def plot_data_module():
    st.header("📊 Plot Data")

    # Ensure session state for ramps
    if "ramps" not in st.session_state:
        st.session_state.ramps = []
    if "plots" not in st.session_state:
        st.session_state.plots = []

    # Function to add a new ramp template (called by button)
    def add_ramp_template():
        if (
            "combined_data" in st.session_state
            and not st.session_state.combined_data.empty
        ):
            combined_df = st.session_state.combined_data
            st.session_state.ramps.append(
                {
                    "trend": "up",
                    "target_name": combined_df.columns[1]
                    if len(combined_df.columns) > 1
                    else None,
                    "start_time": combined_df["Time"].min()
                    if not combined_df.empty
                    else pd.Timestamp.now(),
                    "end_time": combined_df["Time"].max()
                    if not combined_df.empty
                    else pd.Timestamp.now(),
                    "ev": 1.0,
                }
            )

    if (
        "combined_data" in st.session_state
        and st.session_state.combined_data is not None
        and not st.session_state.combined_data.empty
    ):
        plot_key = "plot_1"
        st.subheader("Plot 1")
        combined_df = st.session_state.combined_data
        available_columns = list(combined_df.columns[1:])

        st.write("Select Data for Plot 1")
        selected_columns, _ = checkbox_group(
            {col: col for col in available_columns},
            store=st.session_state.setdefault(f"checkbox_group_{plot_key}", {}),
            select_all_label="Select All",
            select_all_key=f"select_all_{plot_key}",
            key_prefix=f"checkbox_{plot_key}_",
        )
        st.session_state.setdefault(f"selected_columns_{plot_key}", [])

        # Store selected columns in session state
        if st.button("Update selected data", key=f"update_button_{plot_key}"):
            st.session_state[f"selected_columns_{plot_key}"] = selected_columns

        if st.session_state[f"selected_columns_{plot_key}"]:
            default_title = f"Plot 1 - {', '.join(st.session_state[f'selected_columns_{plot_key}'])}"
            plot_title = st.text_input(
                "Enter plot title for Plot 1", value=default_title
            )
            plot_df = combined_df[
                ["Time"] + st.session_state[f"selected_columns_{plot_key}"]
            ].melt(id_vars=["Time"], var_name="Series", value_name="Value")
            fig = px.line(
                plot_df,
                x="Time",
                y="Value",
                color="Series",
                title=plot_title if plot_title else default_title,
                labels={"Value": "Value", "Time": "Time"},
                color_discrete_sequence=px.colors.qualitative.Set1,  # Ensures distinct colors
            )

            # Sidebar Inputs for Ramp Template
            st.sidebar.subheader("📈 Ramp Template Settings")
            st.sidebar.info("Ramp Template is only applied for Plot 1.")

            # ➕ Add Ramp Template Button AFTER settings
            st.sidebar.button("➕ Add Ramp Template", on_click=add_ramp_template)

            # ❌ Reset all ramps
            if st.sidebar.button("❌ Reset All Ramps"):
                st.session_state.ramps = []
                st.rerun()

            # Iterate over stored ramps
            for i, ramp in enumerate(st.session_state.ramps):
                st.sidebar.markdown(f"### Ramp {i + 1}")
                ramp["trend"] = st.sidebar.selectbox(
                    f"Trend - Ramp {i + 1}", ["up", "down"], index=0, key=f"trend_{i}"
                )
                ramp["target_name"] = st.sidebar.selectbox(
                    f"Target Column - Ramp {i + 1}",
                    combined_df.columns[1:],
                    index=combined_df.columns[1:].tolist().index(ramp["target_name"])
                    if ramp["target_name"] in combined_df.columns[1:]
                    else 0,
                    key=f"target_{i}",
                )
                ramp["start_time"] = pd.to_datetime(
                    st.sidebar.text_input(
                        f"Start Time - Ramp {i + 1} (YYYY-MM-DD HH:MM:SS.s)",
                        ramp["start_time"].strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
                        key=f"start_{i}",
                    )
                )
                ramp["end_time"] = pd.to_datetime(
                    st.sidebar.text_input(
                        f"End Time - Ramp {i + 1} (YYYY-MM-DD HH:MM:SS.s)",
                        ramp["end_time"].strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
                        key=f"end_{i}",
                    )
                )
                ramp["ev"] = st.sidebar.number_input(
                    f"Energy Deviation - Ramp {i + 1} (MW)",
                    value=ramp["ev"],
                    step=0.1,
                    key=f"ev_{i}",
                )

                try:
                    traces = compute_ramp_traces(
                        combined_df,
                        ramp["target_name"],
                        ramp["start_time"],
                        ramp["end_time"],
                        ramp["ev"],
                        ramp["trend"],
                    )
                except ValueError as e:
                    st.sidebar.warning(f"Ramp {i + 1}: {e}")
                    continue
                for trace in traces:
                    fig.add_scatter(
                        x=trace.series.index,
                        y=trace.series,
                        mode="lines",
                        name=f"Ramp {i + 1} {trace.name}",
                        line=dict(dash=trace.dash),
                    )

            fig.update_layout(template="plotly_white", height=500, width=1000)
            st.plotly_chart(fig, width="stretch")

            # Generate HTML for the plot
            html_plot = pio.to_html(fig, full_html=True, include_plotlyjs="cdn")

            # Provide a download button for the HTML plot
            st.download_button(
                label="📥 Download Plot 1 as HTML",
                data=html_plot,
                file_name=f"plot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html",
                mime="text/html",
                key="download_html_plot",
            )

        else:
            st.info("Select at least one data to plot.")

        # More plots
        for plot_id, _ in enumerate(st.session_state.plots):
            plot_key = f"plot_{plot_id + 2}"
            selected_columns_key = f"selected_columns_{plot_key}"

            if plot_key not in st.session_state:
                st.session_state[plot_key] = {}

            st.subheader(f"Plot {plot_id + 2}")
            selected_columns, _ = checkbox_group(
                {col: col for col in available_columns},
                store=st.session_state.setdefault(f"checkbox_group_{plot_key}", {}),
                select_all_label="Select All",
                select_all_key=f"select_all_{plot_key}",
                key_prefix=f"checkbox_{plot_key}_",
            )
            st.session_state.setdefault(selected_columns_key, [])

            # Save selected columns to session state

            # Store selected columns in session state
            if st.button(
                "Update selected data", key=f"update_button_plot_{plot_id + 2}"
            ):
                st.session_state[selected_columns_key] = selected_columns
                st.session_state.plots[plot_id] = selected_columns

            if st.session_state[selected_columns_key]:
                default_title = f"Plot {plot_id + 2} - {', '.join(st.session_state[selected_columns_key])}"
                plot_title = st.text_input(
                    f"Enter plot title for Plot {plot_id + 2}", default_title
                )
                plot_df = combined_df[
                    ["Time"] + st.session_state[selected_columns_key]
                ].melt(id_vars=["Time"], var_name="Series", value_name="Value")
                fig = px.line(
                    plot_df,
                    x="Time",
                    y="Value",
                    color="Series",
                    title=plot_title if plot_title else default_title,
                    labels={"Value": "Value", "Time": "Time"},
                    color_discrete_sequence=px.colors.qualitative.Set1,
                )
                fig.update_layout(template="plotly_white", height=500, width=1000)
                st.plotly_chart(fig, width="stretch")

                # Generate HTML for download
                html_plot = pio.to_html(fig, full_html=True, include_plotlyjs="cdn")
                st.download_button(
                    label=f"📥 Download Plot {plot_id + 2} as HTML",
                    data=html_plot,
                    file_name=f"plot_{plot_id + 2}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html",
                    mime="text/html",
                    key=f"download_html_plot_{plot_id}",
                )

            else:
                st.info("Select at least one data to plot.")

            # Remove last plot option
            if (
                st.button(
                    f"❌ Remove Plot {plot_id + 2}", key=f"remove_plot_{plot_id + 2}"
                )
                and st.session_state.plots
            ):
                st.session_state.plots.pop()
                st.rerun()

        # Add more plots without ramp
        if st.button("➕ Add New Plot", key="add_new_plot_button"):
            st.session_state.plots.append([])

    else:
        st.info("Ensure you have combined data before plotting.")
