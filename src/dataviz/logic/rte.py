"""Export to a fixed-column, semicolon-separated format (RTE style).

RTE is the French transmission system operator; the default columns are the
signals used in its frequency-regulation test data.
"""

from __future__ import annotations

import pandas as pd

DEFAULT_RTE_COLUMNS = (
    "F_Hz",
    "N",
    "P_MW",
    "Psite_MW",
    "Pc_MW",
    "Alert_state",
    "RPH_MW",
    "RPB_MW",
    "KH_MWperHz",
    "KB_MWperHz",
    "SoC_percent",
    "RSB_MW",
    "RSH_MW",
)


def add_columns(current: list[str], new: list[str]) -> tuple[list[str], list[str]]:
    """Append `new` names to `current`.

    Returns the updated list and the names skipped as duplicates or empty.
    """
    updated = list(current)
    skipped = []
    for name in new:
        name = name.strip()
        if not name or name in updated:
            skipped.append(name)
        else:
            updated.append(name)
    return updated, skipped


def remove_columns(current: list[str], to_remove: list[str]) -> list[str]:
    drop = set(to_remove)
    return [col for col in current if col not in drop]


def to_rte_csv(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False, sep=";").encode("utf-8")
