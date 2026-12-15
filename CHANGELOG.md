# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project
uses [Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-12-14

First public version.

### Added
- Installable `dataviz` package (`src/` layout, `pyproject.toml`) with a `dataviz` command.
- Pure, unit-tested `logic/` layer separated from the Streamlit `ui/` pages.
- "Load example data" button and synthetic example files in three formats.
- Large-output warning and cached resampling in Combine Data.
- Tests (pytest + Streamlit `AppTest`), ruff, mypy, coverage gate.
- GitHub Actions CI, Docker image, release workflow publishing to GHCR, Dependabot.

### Changed
- Formulas are now parsed by a restricted AST evaluator (numbers, column names and
  arithmetic operators only) instead of `DataFrame.eval`.
- "Select all" checkboxes share one helper and now correctly propagate to every item.
- Updated for pandas 3 (`1h` alias, `ffill()`/`bfill()`).

### Fixed
- Processed data was mutated in place when adding the `Type` column.
- Combine and ramp errors are now displayed instead of being swallowed.
