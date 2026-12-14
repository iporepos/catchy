"""
C11-mtx-distribution
====================

Schematic of event precipitation and interception, and scaled interception loss.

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

GAP = 4.4  # between the two plots, holds the symbols below the upper axis (mm)
PEAK = 15.0  # height of the density at zero depth (mm)
BAR, START = 4.2, 6.0  # width of a bar and distance from the axis to the first one (mm)
DEPTH = 5.0  # height of a bar of depth 1 (mm)


def draw_event(parent, panel, box, style):
    """
    Draws the density of event depth and, below it, an event hyetograph split at capacity.

    :param parent: Panel group.
    :param panel: Panel table (``rain``, ``net_rain``, ``range``, ``bars``, ``capacity``).
    :type panel: dict
    :param box: Frame box ``(x, y, width, height)``, level with the plot beside it.
    :type box: tuple of float
    :param style: Style table.
    :type style: dict
    """
    p = style["plot"]
    x0, y0, w, h = box
    half, family, size = p["frame_stroke"] / 2, style["font"]["family"], p["axis_label_size"]
    rain, pale = (style["colors"].get(panel[k], panel[k]) for k in ("rain", "net_rain"))
    left, right, height = x0 - half, x0 + w + half, (h - GAP) / 2
    tops = (y0, y0 + height + GAP)
    b1, b2 = (y + height for y in tops)
    scale = w / panel["range"]

    def add_symbol(text, x, y, anchor="start"):
        plot.add_text(labels, text, x, y, size, style["font"]["schematic_variable"], anchor, bold=True, italic=True)

    back, grid, series, guides, axes, labels = (
        plot.add_group(parent, f"{n}-a") for n in ("background", "grid", "series", "guides", "axes", "labels")
    )
    rows = (("f", "p_{d}", "Event depth"), ("p", "t", "Event hyetograph"))
    for n, (top, base, (sy, sx, name)) in enumerate(zip(tops, (b1, b2), rows), 1):
        plot.add_path(back, plot.rect_d(x0, top - half, right - x0, base - top + half), f"background-a{n}", fill=p["background"])
        for k in range(1, int(panel["range"]) + 1):
            plot.add_path(grid, f"M {x0 + k * scale:.4f},{top - half:.4f} V {base:.4f}", stroke=p["grid_color"], width=p["grid_stroke"])
        plot.add_arrow(axes, (left, base), (right, base), f"axis-x-{n}", "#000000", p["frame_stroke"], style)
        plot.add_arrow(axes, (x0, base), (x0, top - half), f"axis-y-{n}", "#000000", p["frame_stroke"], style)
        add_symbol(sy, left - 1, top + 1.7, "end")
        add_symbol(sx, right - 0.2, base + half + 2.4, "end")
        plot.add_text(labels, name, right - 1, top + 1 + plot.CAP * p["tick_label_size"], p["tick_label_size"], family, "end")

    depth = np.linspace(0, panel["range"] - 0.25, 400)
    d, _ = plot.smooth_path(x0 + depth * scale, b1 - half - PEAK * np.exp(-depth), p["curve_tolerance"])
    plot.add_path(series, d, "density", stroke=rain, width=style["lines"]["smooth"], join="round", cap="square")
    mean = x0 + scale
    plot.add_guide(guides, (mean, b1 - half - PEAK * np.exp(-1)), (mean, b1), "guide-mean", style)
    plot.add_text(labels, "Mean", mean, b1 + half + 1 + plot.CAP * p["tick_label_size"], p["tick_label_size"], family, "middle")

    stored = 0
    for n, v in enumerate(panel["bars"], 1):
        x, share = x0 + START + (n - 1) * BAR, min(max((panel["capacity"] - stored) / v, 0), 1)
        for gid, start, part, color in (("interception", x, share, rain), ("net-rain", x + share * BAR, 1 - share, pale)):
            if part > 0:
                plot.add_path(series, plot.rect_d(start, b2 - v * DEPTH, part * BAR, v * DEPTH), f"{gid}-{n}", fill=color,
                              stroke=rain, width=style["lines"]["detailed"])
        stored += v
    add_symbol("S_{max}", x0 + START + 0.75 * BAR, b2 - panel["bars"][1] * DEPTH + 0.6, "end")
    add_symbol("p_{net}", x0 + START + 4.6 * BAR, b2 - panel["bars"][4] * DEPTH - 1.4)
    print(f"event: depth {stored:.1f}, capacity {panel['capacity']}, net rain {stored - panel['capacity']:.1f} (schematic)")


if __name__ == "__main__":
    figure.build(cfg.load_config(cfg.get_parser(__doc__).parse_args().config), {"a": draw_event})
