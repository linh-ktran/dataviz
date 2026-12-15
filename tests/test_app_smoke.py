"""End-to-end smoke test: drive the Streamlit app headlessly with sample data."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from dataviz.app import MODULES

EXAMPLES = Path(__file__).parent.parent / "examples"


def make_app() -> AppTest:
    return AppTest.from_function(_run, default_timeout=60)


def _run():
    from dataviz.app import main

    main()


@pytest.mark.parametrize("module", list(MODULES))
def test_every_module_renders_without_exception(module):
    at = make_app().run()
    at.sidebar.radio[0].set_value(module).run()
    assert not at.exception


def test_pipeline_process_combine_from_example_files():
    from dataviz.logic.loading import clean_dataframe, load_file_content

    at = make_app()
    # The Data Processing page resets state unless these keys already exist.
    at.session_state["uploaded_files"] = {}
    at.session_state["config"] = {}
    at.session_state["processed_data"] = {}
    for name in ("site_power.csv", "grid_frequency.csv"):
        df = clean_dataframe(load_file_content(name, (EXAMPLES / name).read_bytes()))
        key = name.removesuffix(".csv")
        at.session_state["processed_data"][key] = {
            "raw_df": df,
            "processed_df": df,
            "column_name": key,
        }
    at.run()
    at.sidebar.radio[0].set_value("🔗 Combine Data").run()
    for key in ("site_power", "grid_frequency"):
        at.checkbox(key=f"file_checkbox_{key}").check()
    at.run()
    next(b for b in at.button if "Combine Data" in b.label).click().run()
    assert not at.exception
    assert not at.error
    combined = at.session_state["combined_data"]
    assert list(combined.columns) == ["Time", "site_power", "grid_frequency"]
    assert len(combined) > 0

    # Downstream modules work on the combined data.
    for module in ("📊 Plot Data", "🧾 RTE Format"):
        at.sidebar.radio[0].set_value(module).run()
        assert not at.exception


def test_create_new_data_from_formula():
    at = make_app()
    at.session_state["uploaded_files"] = {}
    at.session_state["config"] = {}
    at.session_state["processed_data"] = {}
    from dataviz.logic.loading import clean_dataframe, load_file_content

    df = clean_dataframe(
        load_file_content("site_power.csv", (EXAMPLES / "site_power.csv").read_bytes())
    )
    at.session_state["processed_data"]["p"] = {
        "raw_df": df,
        "processed_df": df,
        "column_name": "P",
    }
    at.run()
    at.sidebar.radio[0].set_value("➕ Create New Data").run()
    at.checkbox(key="new_data_checkbox_p").check().run()
    at.text_input[0].set_value("Double").run()
    at.text_area[0].set_value("P * 2").run()
    next(b for b in at.button if "Add New Data" in b.label).click().run()
    assert not at.exception
    assert not at.error
    assert "Calculated_Double" in at.session_state["processed_data"]


def test_select_all_checks_then_unchecks_every_file():
    from dataviz.logic.loading import clean_dataframe, load_file_content

    at = make_app()
    at.session_state["uploaded_files"] = {}
    at.session_state["config"] = {}
    at.session_state["processed_data"] = {}
    for name in ("site_power.csv", "grid_frequency.csv"):
        df = clean_dataframe(load_file_content(name, (EXAMPLES / name).read_bytes()))
        key = name.removesuffix(".csv")
        at.session_state["processed_data"][key] = {
            "raw_df": df,
            "processed_df": df,
            "column_name": key,
        }
    at.run()
    at.sidebar.radio[0].set_value("🔗 Combine Data").run()

    at.checkbox(key="select_all_files").check().run()
    assert at.checkbox(key="file_checkbox_site_power").value
    assert at.checkbox(key="file_checkbox_grid_frequency").value

    # Unticking one file keeps the others ticked.
    at.checkbox(key="file_checkbox_site_power").uncheck().run()
    assert not at.checkbox(key="file_checkbox_site_power").value
    assert at.checkbox(key="file_checkbox_grid_frequency").value

    at.checkbox(key="select_all_files").uncheck().run()
    assert not at.checkbox(key="file_checkbox_grid_frequency").value

    # Selections survive a visit to another page.
    at.checkbox(key="file_checkbox_site_power").check().run()
    at.sidebar.radio[0].set_value("📊 Plot Data").run()
    at.sidebar.radio[0].set_value("🔗 Combine Data").run()
    assert at.checkbox(key="file_checkbox_site_power").value
    assert not at.checkbox(key="file_checkbox_grid_frequency").value


def test_load_example_data_button_feeds_processing_page():
    at = make_app().run()
    next(b for b in at.button if "Load example data" in b.label).click().run()
    assert not at.exception
    assert set(at.session_state["processed_data"]) == {
        "grid_frequency",
        "site_power",
        "battery_soc",
    }
