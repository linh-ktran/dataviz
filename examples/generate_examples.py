"""Generate synthetic example files in examples/.

Creates three signals sharing one time range, in the formats the app accepts:
  - grid_frequency.csv   (ISO timestamps, 100 ms)
  - site_power.csv       (DD-Mon-YYYY timestamps, comma decimal separator, 1 s)
  - battery_soc.xlsx     (Excel, 1 s)

Usage: python examples/generate_examples.py [--out DIR] [--dry-run]
"""

import argparse
from pathlib import Path

from dataviz.sample_data import build_frames, to_bytes


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=Path(__file__).parent)
    parser.add_argument(
        "--dry-run", action="store_true", help="print what would be written"
    )
    args = parser.parse_args()

    for name, (frame, kind) in build_frames().items():
        path = args.out / name
        if args.dry_run:
            print(f"[dry-run] would write {path} ({len(frame)} rows)")
            continue
        path.write_bytes(to_bytes(frame, kind))
        print(f"wrote {path} ({len(frame)} rows)")


if __name__ == "__main__":
    main()
