"""
C11-mtx-fluxes
==============

Schematic of fluxes and storages in the soil-plant-atmosphere continuum during a week.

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


def draw_rows(parent, panel, box, style):
    """
    Draws the stacked rows on one time axis.

    :param parent: Panel group.
    :param panel: Panel table (``days``, ``row_gap``, ``evaporation``, ``rows``, ``colours``).
    :type panel: dict
    :param box: Frame box ``(x, y, width, height)``.
    :type box: tuple of float
    :param style: Style table.
    :type style: dict
    """
    p, family = style["plot"], style["font"]["family"]
    x0, y, w, _ = box
    half, size = p["frame_stroke"] / 2, p["tick_label_size"]
    left, right = x0 - half, x0 + w + half
    xp = x0 + panel["pad_x"]  # day 0
    scale = (w - 3 - panel["pad_x"]) / panel["days"]  # the last 3 mm hold the arrowhead

    def add_symbol(g, text, x, y, anchor="start"):
        plot.add_text(g, text, x, y, p["axis_label_size"], style["font"]["schematic_variable"], anchor, bold=True, italic=True)

    bases = []
    for n, row in enumerate(panel["rows"], 1):
        h, below = row["height"], row.get("below", panel["pad_y"])
        top, base = y, y + h
        bases.append(base)
        g = plot.add_group(parent, f"row-{n}")
        plot.add_path(g, plot.rect_d(x0, top - half, right - x0, h + below + half), f"background-{n}", fill=p["background"])
        grid = plot.add_group(g, f"grid-{n}")
        for day in range(panel["days"] + 1):
            plot.add_path(grid, f"M {xp + day * scale:.4f},{top - half:.4f} V {base + below:.4f}", stroke=p["grid_color"], width=p["grid_stroke"])
        series = plot.add_group(g, f"series-{n}")
        for k, bars in enumerate(row.get("bars", []), 1):
            line, pale = panel["colours"][bars["color"]]
            pts = [(bars["span"][0], 0), (bars["steps"][0][0], 0)]
            for a, b, v in bars["steps"]:
                pts += [(a, v), (b, v)]
            pts += [(bars["steps"][-1][1], 0), (bars["span"][1], 0)]
            xs, ys = np.array(pts, float).T
            d = plot.line_path(xp + xs * scale, base - ys * h)
            plot.add_path(series, d + " Z", f"bars-area-{n}-{k}", fill=pale)
            plot.add_path(series, d, f"bars-{n}-{k}", stroke=line, width=style["lines"]["smooth"], join="miter", cap="square")
        for k, curve in enumerate(row.get("curves", []), 1):
            line, pale = panel["colours"][curve["color"]]
            xs, ys = plot.sample_curve(curve["points"])
            px, py = xp + xs * scale, base - ys * h
            corners = [curve["points"][i][0] for i in plot.get_corners(curve["points"])]
            d = plot.cornered_path(px, py, np.searchsorted(xs, np.array(corners) - 1e-9), p["curve_tolerance"])
            plot.add_path(series, f"{d} L {px[-1]:.4f},{base:.4f} L {px[0]:.4f},{base:.4f} Z", f"area-{n}-{k}", fill=pale)
            plot.add_path(series, d, f"curve-{n}-{k}", stroke=line, width=style["lines"]["smooth"], join="round", cap="square")
        axes = plot.add_group(g, f"axes-{n}")
        plot.add_arrow(axes, (left, base + below), (right, base + below), f"axis-time-{n}", "#000000", p["frame_stroke"], style)
        plot.add_arrow(axes, (x0, base + below), (x0, top - half), f"axis-value-{n}", "#000000", p["frame_stroke"], style)
        labels = plot.add_group(g, f"labels-{n}")
        step = 2.8
        first = (top + base + below) / 2 - (len(row["name"]) - 1) * step / 2 + plot.CAP * p["axis_label_size"] / 2
        for i, text in enumerate(row["name"]):
            plot.add_text(labels, text, left - 1.5, first + i * step, p["axis_label_size"], family, "end")
        for text, day, v in row.get("notes", []):
            ny = base - v * h if v else base + 2.4
            plot.add_text(labels, text, xp + day * scale, ny, size, family)
        y = base + below + panel["row_gap"]
    last = base + below + half + 2.4
    add_symbol(labels, "t", right - 0.2, last, "end")

    arrows = plot.add_group(parent, "evaporation")
    color = style["colors"]["evaporation"]
    for k, (n, day, foot) in enumerate(panel["evaporation"], 1):
        base = bases[n - 1]
        x = xp + day * scale
        plot.add_arrow(arrows, (x, base - foot), (x, base - foot - 5.5), f"evaporation-{k}", color, style["lines"]["strong"], style)
        add_symbol(arrows, "E", x + 1, base - foot - 2.7)
    print(f"rows end at {last:.1f} mm, frame area ends at {box[1] + box[3]:.1f} mm")


if __name__ == "__main__":
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    config["panels"]["a"]["colours"] = config["colours"]
    figure.build(config, {"a": draw_rows})
