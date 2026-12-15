"""Ramp templates: tolerance envelopes drawn around a power signal."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

TOLERANCE_DELAY = "20s"


@dataclass(frozen=True)
class RampTrace:
    name: str
    series: pd.Series
    dash: str


def compute_ramp_traces(
    combined: pd.DataFrame,
    target: str,
    start: pd.Timestamp,
    end: pd.Timestamp,
    energy_deviation: float,
    trend: str,
) -> list[RampTrace]:
    """Compute the two envelope curves for a ramp over `[start, end]`.

    For an "up" ramp: `Pc+ev` and `Ptol-ev`; for "down": `Pc-ev` and `Ptol+ev`,
    where `Pc` is the target signal, `ev` the allowed deviation and `Ptol` the
    signal delayed by 20 s (held at its first value during the first 20 s).

    Raises:
        ValueError: for an unknown trend or an empty time window.
    """
    if trend not in {"up", "down"}:
        raise ValueError(f"trend must be 'up' or 'down', got {trend!r}")

    window = combined.set_index("Time").loc[start:end]
    if window.empty:
        raise ValueError("No data between the ramp start and end times.")

    pc = window[target]
    delay = pd.Timedelta(TOLERANCE_DELAY)
    ptol = pc.shift(freq=TOLERANCE_DELAY).reindex(window.index)
    ptol[window.index < window.index[0] + delay] = pc.iloc[0]

    sign = 1 if trend == "up" else -1
    ev = energy_deviation
    label_pc = f"Pc{'+' if sign > 0 else '-'}ev"
    label_tol = f"Ptol{'-' if sign > 0 else '+'}ev"
    return [
        RampTrace(label_pc, pc + sign * ev, "dash"),
        RampTrace(label_tol, ptol - sign * ev, "dot"),
    ]
