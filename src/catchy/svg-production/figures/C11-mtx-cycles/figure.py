"""
C11-mtx-cycles
==============

Schematic of wetting and drying fronts during two rain events.

Usage
-----
::

    python figure.py --config parameters.toml
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lib import config as cfg, figure, plot
from lib.sketch import Sketch, add_symbol


def draw_cycles(parent, panel, box, style):
    """
    Draws the time series of two events and, below them, the moisture profiles.

    :param parent: Panel group.
    :param panel: Panel table.
    :type panel: dict
    :param box: Frame box ``(x, y, width, height)``.
    :type box: tuple of float
    :param style: Style table.
    :type style: dict
    """
    x0, y, w, _ = box
    c, p, t = panel["colors"], style["plot"], panel["times"]
    family, size = style["font"]["family"], p["tick_label_size"]
    end = panel["end"]
    marks = [v for k, v in t.items()]
    rows = {}
    for row in panel["rows"]:
        s = rows[row["id"]] = Sketch(parent, row["id"], (x0, y, w, row["height"]), (0, end), (0, 1), style, "plot", marks)
        color, pale = (style["colors"].get(v, v) for v in c[row["id"]])
        if "steps" in row:
            (a1, b1, v1), (a2, b2, v2) = row["steps"]
            s.steps(a1, b1, v1, color, pale, (a1, a2))
            s.steps(a2, b2, v2, color, pale, (a2, end))
        else:
            s.curve(row["points"], color, "smooth", pale)
        s.name_axes(None, row["symbol"])
        s.text(row["name"], *row["name_at"], "middle")
        y += row["height"] + panel["row_gap"]
    for key in ("tp1", "tp2"):
        rows["runoff"].guide(t[key], 1, 0)
    last = rows["infiltration"]
    last.name_axes("t")
    for key, at in t.items():
        x, foot = float(last.fx(at)), last.base + p["frame_stroke"] / 2
        plot.add_path(last.labels, f"M {x:.4f},{last.base:.4f} v {-p['tick_length']}", stroke="#000000", width=p["tick_stroke"])
        if key.startswith("tp"):
            add_symbol(last.labels, "t_{p}", x, foot + 1 + plot.CAP * size, style, "middle")
        else:
            plot.add_text(last.labels, key[1:], x, foot + 1 + plot.CAP * size, size, family, "middle")

    top = y + panel["heading"]
    width = (w - 2 * panel["column_gap"]) / 3
    for n, profile in enumerate(panel["profiles"]):
        s = Sketch(parent, f"profile-{n + 1}", (x0 + n * (width + panel["column_gap"]), top, width, panel["depth"]), (0, 1), (0, 1), style, "depth", (0.25, 0.5, 0.75, 1.0))
        s.name_axes("θ", "z")
        plot.add_text(s.labels, profile["name"], s.left, top - 1.1, p["axis_label_size"], family)
        base = plot.sample_curve(panel["curves"][profile["base"]])
        for curve in profile["curves"]:
            points = panel["curves"][curve["id"]]
            # a point without a value sits on the profile from before the event
            points = [q if len(q) == 2 else [q[0], float(np.interp(q[0], *base))] for q in points]
            s.curve(points, curve["color"], "smooth", dash=style["guides"]["guide_dash"] if curve.get("dash") else None)
        for text, value, depth in profile["labels"]:
            (s.symbol if text.startswith("t") else s.text)(text, value, depth)


if __name__ == "__main__":
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    figure.build(config, {"a": draw_cycles})
