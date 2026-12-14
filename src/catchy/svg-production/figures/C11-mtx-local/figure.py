"""
C11-mtx-local
=============

Schematic of the aggregated local model and its typical results.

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



def draw_model(parent, panel, box, style):
    """
    Draws the compartments, fluxes and storages of the local model.

    :param parent: Panel group.
    :param panel: Panel table.
    :type panel: dict
    :param box: Frame box ``(x, y, width, height)``.
    :type box: tuple of float
    :param style: Style table.
    :type style: dict
    """
    x0, y0, w, h = box
    p, size, family = style["plot"], style["plot"]["tick_label_size"], style["font"]["family"]
    half, strong = p["frame_stroke"] / 2, style["lines"]["strong"]
    g = {k: plot.add_group(parent, f"{k}-a") for k in ("background", "compartments", "lines", "guides", "fluxes", "labels")}
    plot.add_path(g["background"], plot.rect_d(x0 - half, y0 - half, w + 2 * half, h + 2 * half), "rect-a", fill=p["background"])
    surface, table = y0 + panel["surface"], y0 + panel["table"]
    plot.add_path(g["background"], plot.rect_d(x0 - half, table, w + 2 * half, y0 + h + half - table), "groundwater", fill=panel["water"])

    left, right = x0 + panel["boxes"][0], x0 + panel["boxes"][1]
    for s in panel["stores"]:
        top, foot = y0 + s["top"], y0 + s["bottom"]
        plot.add_path(g["compartments"], plot.rect_d(left, top, right - left, foot - top), s["id"], fill=s["fill"], stroke=s["color"], width=style["lines"]["smooth"])
        add_symbol(g["labels"], s["symbol"], x0 + s["at"][0], y0 + s["at"][1], style, bar=s["symbol"].startswith("θ"))
        plot.add_text(g["labels"], s["name"], right + 0.8, y0 + s["name_at"], size, family) if s.get("name") else None

    plot.add_path(g["lines"], f"M {x0 - half:.4f},{surface:.4f} H {left:.4f} M {right:.4f},{surface:.4f} H {x0 + w + half:.4f}", "surface", stroke="#000000", width=style["lines"]["smooth"])
    for k, at in enumerate((x0 + 0.8, x0 + 1.9, x0 + w - 3.8, x0 + w - 2.7, x0 + w - 1.6), 1):
        plot.add_path(g["lines"], f"M {at + 1:.4f},{surface + 0.2:.4f} l -0.9,1.4", f"hatch-{k}", stroke="#000000", width=p["grid_stroke"])
    plot.add_path(g["lines"], f"M {x0 - half:.4f},{table:.4f} H {x0 + w + half:.4f}", "water-table", stroke=panel["table_color"], width=style["lines"]["strong"])
    plot.add_path(g["lines"], f"M {x0 + w - 4:.4f},{table - 0.3:.4f} l -0.75,-1.3 h 1.5 Z", "water-table-mark", fill=panel["table_color"])

    for f in panel["fluxes"]:
        x, y1, y2 = x0 + f["x"], y0 + f["from"], y0 + f["to"]
        color = style["colors"].get(f["color"], f["color"])
        arrow = plot.add_arrow(g["fluxes"], (x, y1), (x, y2), f["id"], color, strong, style)
        if f.get("dash"):
            arrow[0].set("style", arrow[0].get("style") + ";stroke-dasharray:1.2,0.8")
        add_symbol(g["labels"], f["symbol"], x + f.get("dx", 0.9), y0 + f["label"], style, f.get("anchor", "start"))
    for a in panel["lateral"]:
        y = y0 + a["y"]
        plot.add_arrow(g["fluxes"], (x0 + a["from"], y), (x0 + a["to"], y), a["id"], a["color"], strong, style)
        plot.add_text(g["labels"], a["name"], x0 + a["name_at"][0], y0 + a["name_at"][1], size, family)

    for m in panel["depths"]:
        x, a, b = x0 + m["x"], y0 + m["top"], y0 + m["bottom"]
        for n, at in enumerate((a, b), 1):
            plot.add_guide(g["guides"], (x - 0.6, at), (left - 0.3, at), f"guide-{m['id']}-{n}", style)
        plot.add_measure(g["guides"], (x, a), (x, b), m["id"], style)
        add_symbol(g["labels"], m["symbol"], x - 0.7, (a + b) / 2 + 0.8, style, "end")


def draw_results(parent, panel, box, style):
    """
    Draws five time series of the model on one time axis.

    :param parent: Panel group.
    :param panel: Panel table.
    :type panel: dict
    :param box: Frame box ``(x, y, width, height)``.
    :type box: tuple of float
    :param style: Style table.
    :type style: dict
    """
    x0, y, w, h = box
    row = (h - 4 * panel["row_gap"]) / 5
    for r in panel["rows"]:
        s = Sketch(parent, r["id"], (x0, y, w, row), (0, panel["end"]), (0, 1), style, "plot", range(panel["end"] + 1))
        color, pale = (style["colors"].get(v, v) for v in r["colors"])
        if "steps" in r:
            starts = [e[0] for e in r["steps"]] + [panel["end"]]
            for n, (a, b, values) in enumerate(r["steps"]):
                s.steps(a, b, values, color, pale, (starts[n] if n else 0, starts[n + 1]))
        if "points" in r:
            s.curve(r["points"], color, "smooth", pale)
        if "actual" in r:
            days = range(panel["end"])
            t = np.linspace(0, panel["end"], 60 * panel["end"] + 1)
            sun = np.clip(np.sin(2 * np.pi * (t - 0.25)), 0, None)
            limit = np.array([r["actual"][d] for d in np.minimum(t.astype(int), panel["end"] - 1)])
            potential = r["potential"] * sun
            for values, c, fill in ((potential, color, None), (np.minimum(potential, limit * (0.75 + 0.25 * sun)), r["actual_color"], pale)):
                d = plot.line_path(s.fx(t), s.fy(values))
                s.draw(d, c, "detailed", fill, None, (float(s.fx(0)), float(s.fx(panel["end"])), float(s.fy(0))))
            for text, at, v in r["symbols"]:
                s.symbol(text, at, v)
        s.name_axes("t" if r is panel["rows"][-1] else None, None if "actual" in r else r["symbol"], 1.9 if r["symbol"].startswith("θ") else 0)
        if "actual" in r:
            s.name_axes(None, r["symbol"])
        plot.add_text(s.labels, r["name"], s.right - 0.8, y + 0.9 + plot.CAP * style["plot"]["tick_label_size"], style["plot"]["tick_label_size"], style["font"]["family"], "end")
        y += row + panel["row_gap"]


if __name__ == "__main__":
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    figure.build(config, {"a": draw_model, "b": draw_results})
