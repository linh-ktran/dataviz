"""Serialising data to Excel files and ZIP archives."""

from __future__ import annotations

import io
import zipfile
from collections.abc import Mapping

import pandas as pd

EXCEL_SHEET_NAME_MAX = 31


def sanitize_sheet_name(name: str, max_length: int = EXCEL_SHEET_NAME_MAX) -> str:
    """Truncate to Excel's sheet-name limit."""
    return name[:max_length]


def series_to_excel_bytes(
    df: pd.DataFrame, column: str | None = None, sheet_name: str | None = None
) -> bytes:
    """Write `Time` + one value column to an .xlsx, the value column named `Value`.

    With `column=None` the frame must already have `Time` and `Value` columns.
    """
    export = (
        df[["Time", column]].rename(columns={column: "Value"})
        if column
        else df[["Time", "Value"]]
    )
    export = export.copy()
    export["Time"] = pd.to_datetime(export["Time"])
    sheet = sanitize_sheet_name(sheet_name or column or "Sheet1")

    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
        export.to_excel(writer, index=False, sheet_name=sheet)
    return buffer.getvalue()


def zip_files(files: Mapping[str, bytes]) -> bytes:
    """Pack `{file name: content}` into a ZIP archive."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return buffer.getvalue()
