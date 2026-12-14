"""
C11-mtx-symmetry
================

Schematic of the climate and soil control of infiltration and evaporation.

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


def draw_symmetry(parent, panel, box, style):
    """
    Draws the supplies, the infiltration and evaporation rates, and the runoff.

    :param parent: Panel group.
    :param panel: Panel table.
    :type panel: dict
    :param box: Frame box ``(x, y, width, height)``.
    :type box: tuple of float
    :param style: Style table.
    :type style: dict
    """
    x0, y0, w, _ = box
    c, p = {k: style["colors"].get(v, v) for k, v in panel["colors"].items()}, style["plot"]
    tp, tr, tec, end = (panel[k] for k in ("ponding", "rain_end", "energy_end", "end"))
    ep, k = panel["potential"], panel["conductivity"]
    grid = [0, tp, tr, tec, end]

    # capacity falls as 1 / sqrt(time), shifted so that it meets the supply at tp and tec
    t1, t2 = np.linspace(tp, tr, 60), np.linspace(tec, end, 60)
    i = k + (1 - k) * np.sqrt(tp / 2 / (t1 - tp / 2))
    half = (tec - tr) / 2
    e = -ep * np.sqrt(half / (t2 - tr - half))

    y = y0 + panel["band"] + panel["gap"]
    main = Sketch(parent, "rates", (x0, y, w, panel["main"]), (0, end), (-ep * 1.15, 1), style, "cross", grid)
    low = Sketch(parent, "runoff", (x0, y + panel["main"] + panel["gap"], w, panel["runoff"]), (0, end), (0, 1 - i[-1]), style, "plot", grid)

    band = plot.add_group(parent, "supplies")
    top, foot = y0, y0 + panel["band"]
    for a, b, key, down in ((0, tr, "rain", True), (tr, end, "evaporation", False)):
        xa, xb = float(main.fx(a)), float(main.fx(b))
        plot.add_path(band, plot.rect_d(xa, top, xb - xa, foot - top), f"supply-{key}", fill=c[key + "_pale"], stroke=c[key], width=style["lines"]["detailed"])
        for n in range(panel["arrows"][key]):
            at = xa + (n + 0.5) * (xb - xa) / panel["arrows"][key]
            ends = ((at, top + 4), (at, foot - 1)) if down else ((at, foot - 1), (at, top + 4))
            plot.add_arrow(band, *ends, f"{key}-{n + 1}", c[key], style["lines"]["strong"], style)
        text = "Rainfall" if down else "Potential evaporation"
        plot.add_text(band, text, (xa + xb) / 2, top + 2.8, p["axis_label_size"], style["font"]["family"], "middle")

    def line(s, xs, ys, color, fill):
        """Draws straight and curved stretches as one line."""
        d = ""
        for a, b in zip(xs, ys):
            px, py = s.fx(a), s.fy(b)
            part = plot.smooth_path(px, py, p["curve_tolerance"])[0] if len(a) > 5 else plot.line_path(px, py)
            d += part if not d else " L " + part[2:]
        s.draw(d, color, "strong", fill, None, (float(s.fx(xs[0][0])), float(s.fx(xs[-1][-1])), float(s.fy(0))))

    line(main, ([0, tp], t1, [tr, tr]), ([1, 1], i, [i[-1], 0]), c["infiltration"], c["infiltration_pale"])
    line(main, ([tr, tr, tec], t2), ([0, -ep, -ep], e), c["evaporation"], c["evaporation_pale"])
    line(low, ([0, tp], t1, [tr, tr, end]), ([0, 0], 1 - i, [1 - i[-1], 0, 0]), c["runoff"], c["runoff_pale"])
    low.guide(tp, 1 - i[-1], 0)

    main.name_axes("t", "i")
    add_symbol(main.labels, "E", main.left - 1, main.base - 0.4, style, "end")
    low.name_axes("t", "r")
    main.symbol("t_{p}", tp, 0, "middle", dy=2.6)
    main.symbol("t_{ec}", tec, 0, "middle", dy=-1)
    low.symbol("t_{p}", tp, 0, "middle", dy=1 + 2.5)
    for text, x, v, anchor in panel["notes"]:
        main.text(text, x, v, anchor)
    for n, (text, x1, x2, v) in enumerate(panel["trends"], 1):
        main.text(text, x1, v, dy=-1)
        plot.add_arrow(main.labels, (float(main.fx(x1)), float(main.fy(v))), (float(main.fx(x2)), float(main.fy(v))), f"trend-{n}", "#000000", p["frame_stroke"], style)
    low.text("Surface runoff", tr, (1 - i[-1]) * 0.72, dx=1.5)
    low.symbol("r = p − i", tr, (1 - i[-1]) * 0.42, dx=1.5)
    print(f"at the end of the rain i = {i[-1]:.2f} p; at the end of the dry period E = {-e[-1] / ep:.2f} Ep")


if __name__ == "__main__":
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    figure.build(config, {"a": draw_symmetry})
