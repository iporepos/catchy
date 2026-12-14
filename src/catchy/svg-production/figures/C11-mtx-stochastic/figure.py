"""
C11-mtx-stochastic
==================

Schematic of the stochastic contaminant model and travel time distribution.

Usage
-----
::

    python figure.py --config parameters.toml
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lib import config as cfg, figure, plot

HEIGHTS = (11.0, 13.0, 14.5)  # plot height of the three rows (mm)
GAP = 3.6  # between rows, holds the time symbol (mm)
RAIN, MASS = 3.4, 9.0  # arrow length for depth = 1 and for the input mass (mm)
SPAN = 7.2  # height of the travel time lines above the last axis (mm)


def draw_pulses(parent, panel, box, style):
    """
    Draws rainfall, mass input and mass arriving at the groundwater table on one time scale.

    :param parent: Panel group.
    :param panel: Panel table (``events``, ``rain``, ``mass``).
    :type panel: dict
    :param box: Frame box ``(x, y, width, height)``, shared with the plot below.
    :type box: tuple of float
    :param style: Style table.
    :type style: dict
    """
    p, strong = style["plot"], style["lines"]["strong"]
    x0, y0, w, _ = box
    half, pad, family = p["frame_stroke"] / 2, p["inner_pad"], style["font"]["family"]
    axis, over = panel["time"], style["guides"]["guide_over"]
    rain, mass = (style["colors"].get(panel[k], panel[k]) for k in ("rain", "mass"))
    left, right = x0 - half, x0 + w + half  # outer edges of the plot frame below
    tops = [y0 + sum(HEIGHTS[:n]) + n * GAP for n in range(3)]
    b1, b2, b3 = (y + h for y, h in zip(tops, HEIGHTS))

    def fx(t):
        return x0 + pad + (t - axis["min"]) / (axis["max"] - axis["min"]) * (w - 2 * pad)

    def add_symbol(g, text, x, y, anchor="start"):
        plot.add_text(g, text, x, y, p["axis_label_size"], style["font"]["schematic_variable"], anchor, bold=True, italic=True)

    back, grid, guides, axes, pulses, spans, labels = (
        plot.add_group(parent, f"{n}-a")
        for n in ("background", "grid", "guides", "axes", "pulses", "travel-times", "labels")
    )
    rows = (("p_{d}", "Rainfall"), ("m", "Mass input at the surface"), ("m", "Mass at groundwater table"))
    for n, (top, base, (symbol, name)) in enumerate(zip(tops, (b1, b2, b3), rows), 1):
        plot.add_path(back, plot.rect_d(x0, top - half, right - x0, base - top + half), f"background-a{n}", fill=p["background"])
        for t, _ in plot.get_ticks(axis):
            plot.add_path(grid, f"M {fx(t):.4f},{top - half:.4f} V {base:.4f}", stroke=p["grid_color"], width=p["grid_stroke"])
        plot.add_arrow(axes, (left, base), (right, base), f"axis-time-{n}", "#000000", p["frame_stroke"], style)
        plot.add_arrow(axes, (x0, base), (x0, top - half), f"axis-value-{n}", "#000000", p["frame_stroke"], style)
        add_symbol(labels, symbol, left - 1, top + 1.7, "end")
        add_symbol(labels, "t", right - 0.2, base + half + 2.4, "end")
        plot.add_text(labels, name, right - 1, top + 1 + plot.CAP * p["tick_label_size"], p["tick_label_size"], family, "end")

    for n, event in enumerate(panel["events"], 1):
        travel = 1 / event["depth"]
        arriving = math.exp(-travel)
        x, arrival = fx(event["time"]), fx(event["time"] + travel)
        for gid, at, y1, y2 in (("guide", x, b1, b3), ("guide-arrival", arrival, b3 - SPAN - over, b3 - MASS * arriving)):
            plot.add_guide(guides, (at, y1), (at, y2), f"{gid}-{n}", style)
        for base, at, length, color, gid, symbol in (
            (b1, x, RAIN * event["depth"], rain, "rain", f"p_{{{n}}}"),
            (b2, x, MASS, mass, "input", "m_{0}"),
            (b3, arrival, MASS * arriving, mass, "arrival", f"m_{{{n}}}"),
        ):
            plot.add_arrow(pulses, (at, base - half), (at, base - length), f"{gid}-{n}", color, strong, style)
            add_symbol(labels, symbol, at + 1, base - length + 1.8)
        plot.add_measure(spans, (x, b3 - SPAN), (arrival, b3 - SPAN), f"travel-{n}", style)
        add_symbol(labels, f"t_{{tr,{n}}}", (x + arrival) / 2, b3 - SPAN - 1.4, "middle")
        print(f"event {n}: depth {event['depth']}, travel time {travel:.2f}, arriving mass {arriving:.2f} of the input")


if __name__ == "__main__":
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    config["panels"]["a"]["time"] = config["panels"]["b"]["x"]  # same scale as panel b
    figure.build(config, {"a": draw_pulses})
