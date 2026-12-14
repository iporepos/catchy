"""
C11-mtx-fringe
==============

Schematic of moisture and pressure around the groundwater table.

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


def draw_fringe(parent, panel, box, style):
    """
    Draws the moisture and pressure profiles and, below them, the suction curves.

    :param parent: Panel group.
    :param panel: Panel table.
    :type panel: dict
    :param box: Frame box ``(x, y, width, height)``.
    :type box: tuple of float
    :param style: Style table.
    :type style: dict
    """
    x0, y0, w, h = box
    p, c = style["plot"], panel["colors"]
    family, size = style["font"]["family"], p["tick_label_size"]
    width = (w - panel["column_gap"]) / 2
    top = y0 + panel["heading"]
    moisture = Sketch(parent, "moisture", (x0, top, width, panel["depth"]), (0, 1), (0, 1), style, "depth")
    pressure = Sketch(parent, "pressure", (x0 + width + panel["column_gap"], top, width, panel["depth"]), (-0.6, 0.65), (0, 1), style, "depth")
    for s, symbol in ((moisture, "θ"), (pressure, "p")):
        s.name_axes(symbol, "z")
    table, fringe, raised, sat = (panel[k] for k in ("table", "fringe_top", "raised_table", "saturation"))

    for s in (moisture, pressure):
        for key, at in (("table", table), ("raised", raised)):
            y = float(s.fy(at))
            s.draw(plot.line_path([s.left + 0.15, s.right - 0.15], [y, y]), c[key], "smooth")
    y1, y2 = float(moisture.fy(fringe)), float(moisture.fy(table))
    plot.add_path(moisture.guides, plot.rect_d(moisture.box[0], y1, moisture.right - moisture.box[0], y2 - y1), "fringe", fill=c["fringe"])
    moisture.curve(panel["later"], c["raised"], "smooth")
    moisture.curve(panel["early"], c["raised"], "smooth", dash=style["guides"]["guide_dash"])
    moisture.curve(panel["equilibrium"], c["line"], "strong")
    moisture.guide(sat, 0, fringe)
    moisture.symbol("θ_{s}", sat, 0, "middle", dy=-1)
    moisture.text("Capillary fringe", 0.0, (fringe + raised) / 2, dy=0.7)
    moisture.text("Groundwater table", 0.0, table, dy=2.8)

    pressure.guide(0, 0, 1)
    pressure.symbol("p_{0}", 0, 0, "middle", dy=-1)
    pressure.curve(panel["pressure"], c["line"], "strong")
    x1, x2, y = float(pressure.fx(panel["entry"])), float(pressure.fx(0)), float(pressure.fy(fringe))
    plot.add_measure(pressure.guides, (x1, y), (x2, y), "entry-pressure", style)
    add_symbol(pressure.labels, "p_{e}", (x1 + x2) / 2, y - 1, style, "middle")

    low = top + panel["depth"] + panel["row_gap"]
    s = Sketch(parent, "suction", (x0, low, w, h - panel["heading"] - panel["depth"] - panel["row_gap"]), (0, 1), (0, 1), style)
    s.name_axes("θ", "Ψ")
    for curve in panel["suction"]:
        s.curve(curve["points"], c[curve["color"]], "strong")
        x, v = curve["points"][-1]
        s.draw(plot.line_path(s.fx([x, x]), s.fy([v, 0])), c[curve["color"]], "strong")
        s.text(curve["name"], *curve["name_at"])
    entry, at = panel["suction"][0]["points"][-1][::-1]
    y = float(s.fy(entry))
    plot.add_guide(s.guides, (s.left, y), (float(s.fx(at)), y), "guide-entry", style)
    add_symbol(s.labels, "p_{e}", s.left - 1, y + 0.7, style, "end")
    add_symbol(s.labels, "p_{0}", s.left - 1, float(s.fy(0)) + 0.7, style, "end")


if __name__ == "__main__":
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    figure.build(config, {"a": draw_fringe})
