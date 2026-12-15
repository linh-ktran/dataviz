"""Synthetic example signals, in the three file formats the app accepts.

Three signals share one time range:
  - grid_frequency.csv   (ISO timestamps, 100 ms)
  - site_power.csv       (DD-Mon-YYYY timestamps, comma decimal separator, 1 s)
  - battery_soc.xlsx     (Excel, 1 s)
"""

import io

import numpy as np
import pandas as pd

DURATION_S = 600
SEED = 42


def build_frames() -> dict[str, tuple[pd.DataFrame, str]]:
    rng = np.random.default_rng(SEED)
    start = pd.Timestamp("2025-02-18 13:30:00")

    t_fast = pd.date_range(start, periods=DURATION_S * 10, freq="100ms")
    frequency = (
        50
        + 0.03 * np.sin(np.arange(len(t_fast)) / 400)
        + rng.normal(0, 0.005, len(t_fast))
    )
    freq_df = pd.DataFrame(
        {
            "Time": t_fast.strftime("%Y-%m-%d %H:%M:%S.%f").str[:-3],
            "Value": frequency.round(4),
        }
    )

    t_slow = pd.date_range(start, periods=DURATION_S, freq="1s")
    k = np.arange(len(t_slow))
    power = np.where(k < 200, 0.0, np.minimum((k - 200) * 0.05, 10.0)) + rng.normal(
        0, 0.05, len(k)
    )
    power_df = pd.DataFrame(
        {
            "Time": t_slow.strftime("%d-%b-%Y %H:%M:%S,000"),
            "Value": power.round(3),
        }
    )

    soc = np.clip(60 - np.cumsum(power) * 0.002, 0, 100)
    soc_df = pd.DataFrame({"Time": t_slow, "Value": soc.round(2)})

    return {
        "grid_frequency.csv": (freq_df, "csv"),
        "site_power.csv": (power_df, "csv"),
        "battery_soc.xlsx": (soc_df, "xlsx"),
    }


def to_bytes(frame: pd.DataFrame, kind: str) -> bytes:
    """Serialise an example frame as a CSV or XLSX file."""
    if kind == "csv":
        return frame.to_csv(index=False).encode()
    buffer = io.BytesIO()
    frame.to_excel(buffer, index=False)
    return buffer.getvalue()


def build_example_files() -> dict[str, bytes]:
    """Return the example files as `{file name: content}`."""
    return {
        name: to_bytes(frame, kind) for name, (frame, kind) in build_frames().items()
    }
