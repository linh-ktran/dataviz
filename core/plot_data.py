import logging
from datetime import datetime

import pandas as pd
import plotly.express as px
import plotly.io as pio
import streamlit as st

logging.basicConfig(level=logging.INFO)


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
        # if plot_key not in st.session_state:
        #     st.session_state[plot_key] = {}
        if f"checkbox_states_{plot_key}" not in st.session_state:
            st.session_state[f"checkbox_states_{plot_key}"] = {}
        if f"select_all_clicked_{plot_key}" not in st.session_state:
            st.session_state[f"select_all_clicked_{plot_key}"] = False

        st.subheader("Plot 1")
        combined_df = st.session_state.combined_data
        available_columns = list(combined_df.columns[1:])

        st.write("Select Data for Plot 1")

        # Create the "Select All" checkbox
        select_all = st.checkbox("Select All", key=f"select_all_{plot_key}")

        # If Select All is clicked now but wasn't clicked before, check all individual checkboxes
        if select_all and not st.session_state[f"select_all_clicked_{plot_key}"]:
            for col in available_columns:
                st.session_state[f"checkbox_states_{plot_key}"][col] = True
            st.session_state[f"select_all_clicked_{plot_key}"] = True

        # If Select All is unchecked and was previously clicked, uncheck all
        elif not select_all and st.session_state[f"select_all_clicked_{plot_key}"]:
            for col in available_columns:
                st.session_state[f"checkbox_states_{plot_key}"][col] = False
            st.session_state[f"select_all_clicked_{plot_key}"] = False

        # Layout the checkboxes in multiple columns
        num_columns = 3
        columns = st.columns(num_columns)
        selected_columns = []
        if f"selected_columns_{plot_key}" not in st.session_state:
            st.session_state[f"selected_columns_{plot_key}"] = []

        for i, col in enumerate(available_columns):
            column = columns[i % num_columns]
            with column:
                # Default state is False unless already set
                if col not in st.session_state[f"checkbox_states_{plot_key}"]:
                    st.session_state[f"checkbox_states_{plot_key}"][col] = False

                checked = st.checkbox(
                    col,
                    value=st.session_state[f"checkbox_states_{plot_key}"][col],
                    key=f"checkbox_{col}",
                )
                st.session_state[f"checkbox_states_{plot_key}"][col] = checked

                if checked:
                    selected_columns.append(col)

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

                # Compute Ramp Template
                df_ramp = (
                    combined_df.set_index("Time")
                    .loc[ramp["start_time"] : ramp["end_time"]]
                    .copy()
                )
                Pc = df_ramp[ramp["target_name"]]

                if ramp["trend"] == "up":
                    df_ramp["Pc+ev"] = Pc + ramp["ev"]
                    df_ramp["Ptol"] = Pc.shift(freq="20s")
                    df_ramp.loc[
                        df_ramp.index < (df_ramp.index[0] + pd.Timedelta(seconds=20)),
                        "Ptol",
                    ] = Pc.iloc[0]
                    df_ramp["Ptol-ev"] = df_ramp["Ptol"] - ramp["ev"]
                    fig.add_scatter(
                        x=df_ramp.index,
                        y=df_ramp["Pc+ev"],
                        mode="lines",
                        name=f"Ramp {i + 1} Pc+ev",
                        line=dict(dash="dash"),
                    )
                    fig.add_scatter(
                        x=df_ramp.index,
                        y=df_ramp["Ptol-ev"],
                        mode="lines",
                        name=f"Ramp {i + 1} Ptol-ev",
                        line=dict(dash="dot"),
                    )
                else:
                    df_ramp["Pc-ev"] = Pc - ramp["ev"]
                    df_ramp["Ptol"] = Pc.shift(freq="20s")
                    df_ramp.loc[
                        df_ramp.index < (df_ramp.index[0] + pd.Timedelta(seconds=20)),
                        "Ptol",
                    ] = Pc.iloc[0]
                    df_ramp["Ptol+ev"] = df_ramp["Ptol"] + ramp["ev"]
                    fig.add_scatter(
                        x=df_ramp.index,
                        y=df_ramp["Pc-ev"],
                        mode="lines",
                        name=f"Ramp {i + 1} Pc-ev",
                        line=dict(dash="dash"),
                    )
                    fig.add_scatter(
                        x=df_ramp.index,
                        y=df_ramp["Ptol+ev"],
                        mode="lines",
                        name=f"Ramp {i + 1} Ptol+ev",
                        line=dict(dash="dot"),
                    )

            fig.update_layout(template="plotly_white", height=500, width=1000)
            st.plotly_chart(fig, use_container_width=True)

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
        for plot_id, plot_selection in enumerate(st.session_state.plots):
            plot_key = f"plot_{plot_id + 2}"
            check_key_prefix = f"checkbox_{plot_key}"
            select_all_key = f"select_all_{plot_key}"
            checkbox_states_key = f"checkbox_states_{plot_key}"
            select_all_clicked_key = f"select_all_clicked_{plot_key}"
            selected_columns_key = f"selected_columns_{plot_key}"

            # Initialize session state for the plot
            if plot_key not in st.session_state:
                st.session_state[plot_key] = {}

            if checkbox_states_key not in st.session_state:
                st.session_state[checkbox_states_key] = {}

            if select_all_clicked_key not in st.session_state:
                st.session_state[select_all_clicked_key] = False

            st.subheader(f"Plot {plot_id + 2}")

            # Select All checkbox
            select_all = st.checkbox("Select All", key=select_all_key)

            # When Select All is clicked (and not clicked before), check all checkboxes
            if select_all and not st.session_state[select_all_clicked_key]:
                for col in available_columns:
                    st.session_state[checkbox_states_key][col] = True
                st.session_state[select_all_clicked_key] = True

            # If Select All is unchecked and was previously clicked, uncheck all
            elif not select_all and st.session_state[select_all_clicked_key]:
                for col in available_columns:
                    st.session_state[checkbox_states_key][col] = False
                st.session_state[select_all_clicked_key] = False

            # Create checkboxes in columns
            num_columns = 3
            columns = st.columns(num_columns)
            selected_columns = []
            if selected_columns_key not in st.session_state:
                st.session_state[selected_columns_key] = []

            for i, col in enumerate(available_columns):
                column = columns[i % num_columns]
                with column:
                    if col not in st.session_state[checkbox_states_key]:
                        st.session_state[checkbox_states_key][col] = False

                    checked = st.checkbox(
                        col,
                        value=st.session_state[checkbox_states_key][col],
                        key=f"{check_key_prefix}{col}",
                    )
                    st.session_state[checkbox_states_key][col] = checked
                    if checked:
                        selected_columns.append(col)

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
                st.plotly_chart(fig, use_container_width=True)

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
