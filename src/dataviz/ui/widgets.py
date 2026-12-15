"""Reusable Streamlit widgets shared by the UI pages."""

from collections.abc import Mapping, MutableMapping

import streamlit as st


def checkbox_group(
    options: Mapping[str, str],
    *,
    store: MutableMapping,
    select_all_label: str,
    select_all_key: str,
    key_prefix: str,
    select_all_default: bool = False,
    num_columns: int = 3,
) -> tuple[list[str], bool]:
    """Render a "Select all" checkbox followed by one checkbox per option.

    `options` maps an option id to its label. `store` is a mutable mapping (a dict
    kept in `st.session_state`) holding the checkbox states between reruns.
    Returns the selected option ids and the state of the "Select all" checkbox.
    """
    states: dict[str, bool] = store.setdefault("states", {})

    # Streamlit drops widget state when a page is not rendered; restore it from `store`.
    if select_all_key not in st.session_state:
        st.session_state[select_all_key] = store.get("select_all", select_all_default)
    select_all = st.checkbox(select_all_label, key=select_all_key)

    # Only react to a change of "Select all", so individual choices stay editable.
    all_changed = select_all != store.get("select_all", False)
    store["select_all"] = select_all

    columns = st.columns(num_columns)
    selected: list[str] = []
    for i, (option_id, label) in enumerate(options.items()):
        widget_key = f"{key_prefix}{option_id}"
        if all_changed:
            st.session_state[widget_key] = select_all
        elif widget_key not in st.session_state:
            st.session_state[widget_key] = states.get(option_id, False)
        with columns[i % num_columns]:
            checked = st.checkbox(label, key=widget_key)
        states[option_id] = checked
        if checked:
            selected.append(option_id)
    return selected, select_all
