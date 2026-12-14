"""
Traces the hillslope profile of C12-mtx-stormflow
=================================================

Follows the land surface, the water table and the bedrock in every pixel column of the draft,
and smooths them. The banks of the stream are too steep for that: a few points set by hand give
the channel. Values are approximations of the printed lines.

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
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lib import config as cfg, io


def scale(v, p):
    """Converts pixels with two known points ``(pixel, value, pixel, value)``."""
    return p[1] + (v - p[0]) * (p[3] - p[1]) / (p[2] - p[0])


def follow(mask, columns, start, reach=5, thickest=9):
    """Returns the middle of a line in every column, from a known start row; gaps are interpolated."""
    xs, ys, at = [], [], start
    for x in range(*columns):
        top = int(round(at)) - reach
        rows = top + np.flatnonzero(mask[top:top + 2 * reach + 1, x])
        # columns filled from end to end are walls of a well or letters
        if len(rows) and len(rows) < thickest:
            at = (rows[0] + rows[-1]) / 2
            xs.append(x)
            ys.append(at)
    x = np.arange(*columns)
    return x, np.interp(x, xs, ys)


def smooth(x, y, sigma, step):
    """Returns a smoothed line at every ``step`` columns, ends included."""
    # the ends are continued along their slope, so that smoothing does not flatten them
    n, m = int(4 * sigma), 12
    ahead, steps = np.arange(1, n + 1), np.arange(m)
    start, end = np.polyfit(steps, y[:m], 1), np.polyfit(steps, y[-m:], 1)
    y = np.r_[np.polyval(start, -ahead[::-1]), y, np.polyval(end, m - 1 + ahead)]
    y = gaussian_filter1d(y, sigma)[n:-n]
    keep = np.unique(np.r_[np.arange(0, len(x), step), len(x) - 1])
    return np.column_stack([x[keep], y[keep]]).astype(float)


def refine(points, n=600):
    """Returns a dense curve through the points, without overshoots."""
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(points, axis=0).T))]
    return PchipInterpolator(s, points)(np.linspace(0, s[-1], n))


def main():
    """Writes one table per line and one closed area below each line."""
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    t = config["trace"]
    with io.open_input(Path(config["vault"]["root"]) / t["image"], "rb") as f:
        r, g, b = np.moveaxis(np.asarray(Image.open(f).convert("RGB"), float), 2, 0)
    dark, blue, brown = np.maximum(np.maximum(r, g), b) < 110, b > r + 50, (r > b + 30) & (r > g + 10)
    first, last = t["columns"]
    channel = np.array(t["channel"], float)

    x, y = follow(dark, (first, int(channel[0, 0])), t["starts"]["surface"])
    left = smooth(x, y, t["sigma"], t["step"])
    x, y = follow(dark, (int(channel[-1, 0]) + 1, last), channel[-1, 1])
    surface = np.vstack([left, channel, smooth(x, y, t["sigma"], t["step"])])
    bedrock = np.array(follow(brown, (first, last), t["starts"]["bedrock"]))
    hidden, meet = t["merge"]
    x, y = follow(blue, (first, hidden), t["starts"]["water"])
    # upslope the brown line hides the water table: its height above the bedrock is taken down to zero
    gap = np.interp(bedrock[0], [hidden - 1, meet], [np.mean((bedrock[1][:len(y)] - y)[-6:]), 0])
    water = bedrock[1] - np.r_[bedrock[1][:len(y)] - y, gap[len(y):]]
    lines = {"surface": surface, "water": smooth(bedrock[0], water, t["sigma"], t["step"]), "bedrock": smooth(*bedrock, t["sigma"], t["step"])}

    for name, points in lines.items():
        px, py = refine(points).T
        df = pd.DataFrame({"x_m": scale(px, t["x"]), "y_m": scale(py, t["y"])})
        ends = pd.DataFrame({"x_m": [df["x_m"].iloc[-1], df["x_m"].iloc[0]], "y_m": t["floor"]})
        for file, table in ((f"{name}.csv", df), (f"{name}_area.csv", pd.concat([df, ends]))):
            out = io.figure_out(config["figure"]["id"], "data", file)
            table.round(3).to_csv(out, index=False)
        print(f"traced: {name}, {df['x_m'].min():.1f} to {df['x_m'].max():.1f} m, {df['y_m'].min():.2f} to {df['y_m'].max():.2f} m (approximate)")


if __name__ == "__main__":
    main()
