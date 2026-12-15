# DataViz

[![CI](https://github.com/linh-ktran/dataviz/actions/workflows/ci.yml/badge.svg)](https://github.com/linh-ktran/dataviz/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

A Streamlit tool to clean, align, combine and plot time-series measurements exported from
industrial and energy systems (CSV / Excel), without writing code.

It was built to compare signals recorded at different sampling rates
and in different file formats. The pain point it solves: every export had its own timestamp
format, decimal separator and sampling period, so merging them by hand in Excel was slow
and error-prone.

![Data processing](docs/img/processing.png)

## Features

| Module | What it does |
| --- | --- |
| **Data Processing** | Upload CSV/XLSX files, auto-detect timestamp formats, clean values, apply offset and gain per signal |
| **Create New Data** | Derive a new series from a formula over existing series (e.g. `site_power * 2 - battery_soc`) |
| **Combine Data** | Resample every signal to a common interval (1 s … 1 h), choose the method (ffill, mean, …), filter a time range, fill NaN, export Excel/ZIP |
| **RTE Format** | Export a series to a configurable fixed-column CSV (originally a grid-operator format) |
| **Plot Data** | Interactive Plotly charts, several plots per page, ramp-rate tolerance templates |

![Combine data](docs/img/combine.png)
![Plot data](docs/img/plot.png)

## Quick start

Requires Python 3.11+.

```bash
git clone https://github.com/linh-ktran/dataviz.git
cd dataviz
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
dataviz
```

Then click **Load example data** on the Data Processing page (or upload the files in
[`examples/`](examples/): synthetic signals in three different formats) and try
Data Processing → Combine Data → Plot Data.
Regenerate the files with `python examples/generate_examples.py` (supports `--dry-run`).

### Docker

```bash
docker build -t dataviz .
docker run --rm -p 8501:8501 dataviz   # http://localhost:8501
```

### Windows (non-developers)

Double-click `scripts/windows/install.bat`, then `scripts/windows/run_streamlit.bat`.

## Architecture

```
src/dataviz/
├── app.py        # Streamlit entry point, sidebar navigation
├── cli.py        # `dataviz` console command
├── ui/           # Streamlit pages: widgets and session state only
└── logic/        # Pure pandas functions, no Streamlit import
    ├── loading.py   # file reading, timestamp parsing, cleaning, offset/gain
    ├── combine.py   # resampling, time filter, NaN filling, combining
    ├── formulas.py  # formula evaluation on aligned series
    ├── ramps.py     # ramp tolerance traces
    ├── rte.py       # RTE column handling and CSV export
    └── exports.py   # Excel / ZIP bytes
```
`sample_data.py` generates the synthetic example signals, `ui/widgets.py` holds shared widgets
(the "select all" checkbox group) and `ui/cached.py` the cached heavy operations.

The UI layer only handles widgets and `st.session_state`; all data work lives in `logic/`,
which is unit-tested without a browser. The UI is covered by smoke tests using Streamlit's
`AppTest`.

## Development

```bash
ruff check . && ruff format --check .
mypy
pytest --cov
```

CI (GitHub Actions) runs lint, type checking, tests with a coverage gate on Python
3.11–3.13, and a Docker build. Pushing a `v*` tag publishes the image to GitHub Container
Registry (`.github/workflows/release.yml`). Dependabot keeps dependencies and actions
current. Optional: `pre-commit install` to run ruff on every commit.
See the [changelog](CHANGELOG.md).

## Known limitations

- Formulas are parsed by a restricted evaluator (numbers, column names, `+ - * / // % **`,
  parentheses); functions are not supported.
- The "folder path" input in Data Processing reads from the machine running the app, so only
  expose the app to users you trust.
- State lives in the Streamlit session: reloading the page clears uploaded data.

## License

[MIT](LICENSE)
