"""
Traces the curve of C11-mtx-actual
==================================

Follows the dark curve of the draft scan column by column, converts pixels with
the axis ticks in ``[trace]`` and saves the result as ``derived`` data, with an
overlay image to check it. Values are approximations of the printed curve.

Usage
-----
::

    python trace.py --config parameters.toml
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lib import config as cfg, io


def simplify(pts, tol):
    """Drops points that lie within ``tol`` of the line through their neighbours (Douglas-Peucker)."""
    a, b = pts[0], pts[-1]
    if len(pts) < 3:
        return [a, b]
    u = (b - a) / np.hypot(*(b - a))
    q = pts[1:-1] - a
    dist = np.abs(q[:, 0] * u[1] - q[:, 1] * u[0])
    k = int(dist.argmax()) + 1
    if dist[k - 1] <= tol:
        return [a, b]
    return simplify(pts[: k + 1], tol)[:-1] + simplify(pts[k:], tol)


def main():
    """Writes the traced curve and the overlay image."""
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    cfg.require_paths(config, ("vault",))
    fig_id, t = config["figure"]["id"], config["trace"]
    with io.open_input(Path(config["vault"]["root"]) / t["image"], "rb") as f:
        image = Image.open(f).convert("L")
        image.load()
    dark = np.asarray(image) < t["threshold"]

    ticks = np.array(t["x_ticks"], float)
    zero_x, zero_y = np.array(t["zero_line"], float).T
    columns = np.arange(int(ticks[0]) + 5, int(ticks[-1]) - 14)  # clear of the side axes
    half = t["line_width"] / 2
    top, bottom = np.full(len(columns), np.nan), np.full(len(columns), np.nan)
    for i, x in enumerate(columns):
        zero = np.interp(x, zero_x, zero_y)
        rows = np.where(dark[: int(round(zero - 1.5)), x])[0]
        rows = rows[rows > t["y_left"][-1] + 8]  # below the upper frame line
        if x < ticks[0] + 13:  # short ticks of the left axis
            rows = rows[np.abs(rows[:, None] - np.array(t["y_left"])).min(axis=1) > 2]
        if np.abs(ticks - x).min() <= 3.5:  # ticks of the lower axis
            rows = rows[rows < zero - 10]
            if not rows.size:
                continue
        if rows.size:
            runs = np.split(rows, np.where(np.diff(rows) > 3)[0] + 1)
            run = max(runs, key=len)
            top[i], bottom[i] = run[0], run[-1]
        else:
            top[i] = bottom[i] = zero
    ok = ~np.isnan(top)
    x, top, bottom = columns[ok], top[ok], bottom[ok]
    y = (top + bottom) / 2
    for i in range(3, len(x) - 3):  # sharp tips: the line centre is half a width inside the edge
        near = slice(i - 3, i + 4)
        if bottom[i] - top[i] > 2 * t["line_width"]:
            if top[i] == top[near].min() and top[i] < min(top[i - 3], top[i + 3]) - 2:
                y[i] = top[i] + half
            elif bottom[i] == bottom[near].max() and bottom[i] > max(bottom[i - 3], bottom[i + 3]) + 2:
                y[i] = bottom[i] - half
    x, y = np.r_[ticks[0], x, ticks[-1]], np.r_[y[0], y, y[-1] + zero_y[-1] - np.interp(x[-1], zero_x, zero_y)]
    pts = np.array(simplify(np.column_stack([x, y]).astype(float), t["tolerance"]))

    days = np.interp(pts[:, 0], ticks, np.arange(len(ticks)) / 2)
    levels = np.arange(len(t["y_left"])) / (len(t["y_left"]) - 1) * t["y_max"]
    share = (pts[:, 0] - ticks[0]) / (ticks[-1] - ticks[0])
    values = []
    for (px, py), s in zip(pts, share):
        rows = (1 - s) * np.array(t["y_left"], float) + s * np.array(t["y_right"], float)
        rows = rows + (np.interp(px, zero_x, zero_y) - rows[0]) * (1 - levels / t["y_max"])  # sag of the lower axis
        values.append(np.interp(-py, -rows, levels))
    df = pd.DataFrame({"day": days + t["first_day"], "evaporation_mm_h": np.round(values, 4)})
    out = io.data_path({"file": "evaporation_traced.csv", "source": "derived"}, config, fig_id)
    df.round(4).to_csv(out, index=False)

    check = image.convert("RGB").resize((image.width * 2, image.height * 2), Image.LANCZOS)
    ImageDraw.Draw(check).line([(2 * a + 1, 2 * b + 1) for a, b in pts], fill=(230, 30, 30), width=1)
    check.save(io.figure_out(fig_id, "data", "trace_check.png"))
    print(f"traced: {len(df)} points, {df['evaporation_mm_h'].min():.3f} to {df['evaporation_mm_h'].max():.3f} mm/h (approximate)")
    for d in range(14):
        part = df[(df["day"] >= t["first_day"] + d + 0.25) & (df["day"] < t["first_day"] + d + 0.85)]
        print(f"  day {t['first_day'] + d}: peak {part['evaporation_mm_h'].max():.2f}")
    print(f"written: {out}")


if __name__ == "__main__":
    main()
