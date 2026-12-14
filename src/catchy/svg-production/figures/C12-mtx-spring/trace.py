"""
Traces the curves of C12-mtx-spring
===================================

Takes the middle of the blue curves, and the upper edges of the coloured areas of the sewer,
in every pixel column of the draft. Values are approximations of the printed curves.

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


def save(config, name, df):
    """Writes one derived table."""
    out = io.data_path({"file": name, "source": "derived"}, config, config["figure"]["id"])
    out.parent.mkdir(parents=True, exist_ok=True)
    df.round(3).to_csv(out, index=False)
    value = df.iloc[:, 1]
    print(f"traced: {name}, {len(df)} points, {value.min():.2f} to {value.max():.2f} (approximate)")


def scale(v, p):
    """Converts pixels with two known points ``(pixel, value, pixel, value)``."""
    return p[1] + (v - p[0]) * (p[3] - p[1]) / (p[2] - p[0])


def trace_spring(rgb, p):
    """Returns month (1 is 1 January) and discharge of one spring."""
    r, g, b = rgb
    mask, points = b > r + 60, []
    for x in range(*p["columns"]):
        rows = np.flatnonzero(mask[p["rows"][0]:p["rows"][1], x])
        if len(rows):
            points.append((x, p["rows"][0] + (rows[0] + rows[-1]) / 2))
    x, y = np.array(points).T
    start, end = pd.Timestamp(p["year"], 1, 1), pd.Timestamp(p["year"] + 1, 1, 1)
    days = (x - p["days"][0]) / (p["days"][1] - p["days"][0]) * (end - start).days
    date = pd.Series(start + pd.to_timedelta(days, unit="D"))
    month = 12 * (date.dt.year - p["year"]) + date.dt.month + (date.dt.day - 1 + date.dt.hour / 24) / date.dt.days_in_month
    return pd.DataFrame({"month": month, "l_s": scale(y, p["flow"])})


def trace_sewer(rgb, p):
    """Returns day, total flow and flow without the response to rainfall."""
    r, g, b = rgb
    gray, rows = (r + g + b) / 3, []
    for x in range(*p["columns"]):
        first = p["legend"][1] if x > p["legend"][0] else p["rows"][0]
        if abs(scale(x, p["days"]) - round(scale(x, p["days"]))) < 0.05:
            first = max(first, p["ticks"])
        top = np.flatnonzero(gray[first:p["rows"][1], x] < 235)[0]
        tan = np.flatnonzero((r - b)[first:p["rows"][1], x] > 14)[0]
        rows.append((x, first + top, first + max(top, tan - 1)))
    x, total, waste = np.array(rows, float).T
    return scale(x, p["days"]), scale(total, p["flow"]), scale(waste, p["flow"])


def main():
    """Writes one table per spring and one per area of the sewer."""
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    t = config["trace"]
    with io.open_input(Path(config["vault"]["root"]) / t["image"], "rb") as f:
        rgb = np.moveaxis(np.asarray(Image.open(f).convert("RGB"), float), 2, 0)
    for name, p in t["springs"].items():
        save(config, f"spring_{name}.csv", trace_spring(rgb, p))
    day, total, waste = trace_sewer(rgb, t["sewer"])
    day = np.r_[11, 11, day[1:-1], 21, 21]
    for name, flow in (("total", total), ("waste", waste), ("seepage", np.full(len(total), t["sewer"]["seepage"]))):
        # the areas are closed along zero
        save(config, f"sewer_{name}.csv", pd.DataFrame({"day": day, "m3_s": np.r_[0, flow, 0]}))


if __name__ == "__main__":
    main()
