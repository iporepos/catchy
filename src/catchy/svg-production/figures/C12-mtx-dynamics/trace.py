"""
Traces the outflow curve of C12-mtx-dynamics
============================================

Takes the middle of the blue curve in every pixel column of the draft and converts it with
the axis positions in ``[trace]``. Values are approximations of the printed curve.

Usage
-----
::

    python trace.py --config parameters.toml
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lib import config as cfg, io


def trace_plot(image, p):
    """Returns the curve of one plot, without the columns of ``skip``."""
    first, last = p["rows"]
    rows = []
    for x in range(*p["columns"]):
        dark = np.clip(215 - image[first:last, x], 0, None)
        if dark.max() > 20 and not p["skip"][0] <= x <= p["skip"][1]:
            rows.append((x, first + (dark * np.arange(last - first)).sum() / dark.sum()))
    x, y = np.array(rows).T
    return pd.DataFrame({"day": p["day"][1] + (x - p["day"][0]) / p["day"][2], "flow_mm_h": (p["flow"][0] - y) / p["flow"][1]})


def main():
    """Writes the traced curve."""
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    t = config["trace"]
    with io.open_input(Path(config["vault"]["root"]) / t["image"], "rb") as f:
        image = np.asarray(Image.open(f).convert("L"), float)
    main_curve, other = (trace_plot(image, p) for p in t["plots"])
    p = t["plots"][0]
    start, end = (p["day"][1] + (x - p["day"][0]) / p["day"][2] for x in p["skip"])
    gap = other[other["day"].between(start, end)]
    df = pd.concat([main_curve, gap]).sort_values("day")
    out = io.data_path({"file": "flow_traced.csv", "source": "derived"}, config, config["figure"]["id"])
    out.parent.mkdir(parents=True, exist_ok=True)
    df.round(3).to_csv(out, index=False)
    print(f"traced: {len(df)} points, {df['flow_mm_h'].min():.2f} to {df['flow_mm_h'].max():.2f} mm/h (approximate)")


if __name__ == "__main__":
    main()
