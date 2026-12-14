"""
C11-mtx-upscaling
=================

Schematic of the upscaling of vertical water movement in the soil.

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



def draw_setting(parent, panel, box, style, letter):
    """Draws surface, water table and vertical fluxes; returns the groups and main positions."""
    x0, y0, w, h = box
    p, half = style["plot"], style["plot"]["frame_stroke"] / 2
    g = {k: plot.add_group(parent, f"{k}-{letter}") for k in ("background", "lines", "curves", "fluxes", "labels")}
    surface, table = y0 + panel["surface"], y0 + panel["table"]
    plot.add_path(g["background"], plot.rect_d(x0 - half, y0 - half, w + 2 * half, h + 2 * half), f"rect-{letter}", fill=p["background"])
    plot.add_path(g["background"], plot.rect_d(x0 - half, table, w + 2 * half, y0 + h + half - table), f"groundwater-{letter}", fill=panel["water"])
    plot.add_path(g["lines"], f"M {x0 - half:.4f},{surface:.4f} H {x0 + w + half:.4f}", f"surface-{letter}", stroke="#000000", width=style["lines"]["smooth"])
    for k, at in enumerate((x0 + 0.8, x0 + 1.9, x0 + w - 3.8, x0 + w - 2.7, x0 + w - 1.6), 1):
        plot.add_path(g["lines"], f"M {at + 1:.4f},{surface + 0.2:.4f} l -0.9,1.4", f"hatch-{letter}{k}", stroke="#000000", width=p["grid_stroke"])
    plot.add_path(g["lines"], f"M {x0 - half:.4f},{table:.4f} H {x0 + w + half:.4f}", f"water-table-{letter}", stroke=panel["table_color"], width=style["lines"]["strong"])
    plot.add_path(g["lines"], f"M {x0 + w - 4:.4f},{table - 0.3:.4f} l -0.75,-1.3 h 1.5 Z", f"water-table-mark-{letter}", fill=panel["table_color"])
    x = x0 + panel["flux_x"]
    for gid, symbol, a, b, color in (
        ("supply", "p − E", surface - 8, surface - 0.6, style["colors"]["rain"]),
        ("infiltration", "i", surface + 0.6, surface + 7, panel["flux_color"]),
        ("recharge", "r_{g,m}", table + 0.6, table + 7, panel["flux_color"]),
    ):
        plot.add_arrow(g["fluxes"], (x, a), (x, b), f"{gid}-{letter}", color, style["lines"]["strong"], style)
        add_symbol(g["labels"], symbol, x + 1, (a + b) / 2 + 0.8, style)
    return g, surface, table


def draw_resolved(parent, panel, box, style):
    """
    Draws the soil moisture profile between surface and water table.

    :param parent: Panel group.
    :param panel: Panel table.
    :type panel: dict
    :param box: Frame box ``(x, y, width, height)``.
    :type box: tuple of float
    :param style: Style table.
    :type style: dict
    """
    g, surface, table = draw_setting(parent, panel, box, style, "a")
    x0, _, w, _ = box
    zero, width = x0 + panel["zero"], panel["theta_width"]
    black, stroke = "#000000", style["plot"]["frame_stroke"]
    plot.add_arrow(g["lines"], (zero, surface), (zero, table - 0.2), "axis-z", black, stroke, style)
    plot.add_arrow(g["lines"], (zero, surface), (zero + width + 5, surface), "axis-theta", black, stroke, style)
    add_symbol(g["labels"], "z", zero - 1, table - 1.2, style, "end")
    add_symbol(g["labels"], "θ", zero + width + 4.8, surface - 1, style, "end")
    for n, c in enumerate(panel["profiles"], 1):
        depth, value = plot.sample_curve(c["points"])
        d, _ = plot.smooth_path(zero + value * width, surface + depth * (table - surface), style["plot"]["curve_tolerance"])
        plot.add_path(g["curves"], d, f"profile-{n}", stroke=c["color"], width=style["lines"][c["line"]], join="round", cap="square")


def draw_lumped(parent, panel, box, style):
    """
    Draws the soil as one lumped store.

    :param parent: Panel group.
    :param panel: Panel table.
    :type panel: dict
    :param box: Frame box ``(x, y, width, height)``.
    :type box: tuple of float
    :param style: Style table.
    :type style: dict
    """
    g, surface, table = draw_setting(parent, panel, box, style, "b")
    x0, _, w, _ = box
    a, b = (x0 + v for v in panel["store"])
    top, foot, r = surface + 1, table - 1, 4
    k = r * 0.5523
    d = (f"M {a + r:.4f},{top:.4f} H {b - r:.4f} c {k:.4f},0 {r},{r - k:.4f} {r},{r} V {foot - r:.4f} c 0,{k:.4f} {k - r:.4f},{r} {-r},{r} "
         f"H {a + r:.4f} c {-k:.4f},0 {-r},{k - r:.4f} {-r},{-r} V {top + r:.4f} c 0,{-k:.4f} {r - k:.4f},{-r} {r},{-r} Z")
    plot.add_path(g["curves"], d, "store", fill=panel["fill"], stroke=panel["color"], width=style["lines"]["smooth"], dash="1.2,0.8")
    x, y = (a + b) / 2, (top + foot) / 2 + 2
    add_symbol(g["labels"], "θ", x - 7, y, style, bar=True)
    plot.add_text(g["labels"], "lumped", x - 4.8, y, style["plot"]["axis_label_size"], style["font"]["family"])


def draw_closure(parent, panel, box, style):
    """
    Draws the hysteresis loop between recharge and average soil moisture.

    :param parent: Panel group.
    :param panel: Panel table.
    :type panel: dict
    :param box: Frame box ``(x, y, width, height)``.
    :type box: tuple of float
    :param style: Style table.
    :type style: dict
    """
    s = Sketch(parent, "closure", box, (0, 1), (0, 1), style, "plot", (0.25, 0.5, 0.75, 1.0))
    s.name_axes(None, "r_{g,m}")
    add_symbol(s.labels, "θ", s.right - 2, s.base + 3.1, style, bar=True)
    points = [(float(s.fx(x)), float(s.fy(y))) for x, y in panel["loop"]]
    q = " ".join(f"{x:.4f},{y:.4f}" for x, y in points[1:])
    s.draw(f"M {points[0][0]:.4f},{points[0][1]:.4f} C {q} Z", panel["color"], "strong")
    pts = np.array(points)
    for n, (start, t) in enumerate(panel["heads"], 1):
        a, b, c, d = pts[start:start + 4]
        at = (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t**2 * c + t**3 * d
        u = (1 - t) ** 2 * (b - a) + 2 * (1 - t) * t * (c - b) + t**2 * (d - c)
        u /= np.hypot(*u)
        plot.add_arrow(s.series, tuple(at - u * 1.2), tuple(at + u), f"direction-{n}", panel["color"], style["lines"]["strong"], style)


if __name__ == "__main__":
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    figure.build(config, {"a": draw_resolved, "b": draw_lumped, "c": draw_closure})
