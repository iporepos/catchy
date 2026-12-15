"""
C13-mtx-structures
==================

Flood waves upstream and downstream of a reach, a floodplain and two kinds of reservoir.

Usage
-----
::

    python figure.py --config parameters.toml
"""

import sys
from functools import partial
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lib import config as cfg, figure, plot
from lib.parts import draw_dots, draw_texts, get_color
from lib.sketch import add_symbol

EXCHANGE = {"out": "#2f9467", "back": "#c0392b"}


def closed_path(x, y):
    """Returns a smooth closed path with one node per point."""
    n, d = len(x), f"M {x[0]:.4f},{y[0]:.4f}"
    for i in range(n):
        a, b, c, e = i - 1, i, (i + 1) % n, (i + 2) % n
        d += f" C {x[b] + (x[c] - x[a]) / 6:.4f},{y[b] + (y[c] - y[a]) / 6:.4f} {x[c] - (x[e] - x[b]) / 6:.4f},{y[c] - (y[e] - y[b]) / 6:.4f} {x[c]:.4f},{y[c]:.4f}"
    return d + " Z"


def draw_map(shared, parent, panel, box, style):
    """Draws the mini map of one panel: river, storage, arrows, gauges and axes."""
    x0, y0, w, _ = box
    h, m, letter = panel["parts"][0]["height"], panel["map"], panel["letter"]
    smooth, tol = style["lines"]["smooth"], style["plot"]["curve_tolerance"]
    g = {k: plot.add_group(parent, f"{k}-{letter}") for k in ("land", "river", "storage", "flows", "map-labels", "map-axes")}

    def fx(v):
        return x0 + np.asarray(v, float) * w

    def fy(v):
        return y0 + h - np.asarray(v, float) * h

    rx, ry = plot.sample_curve(shared["river"])
    half = shared["width"] / 2 / h

    def river(u, off=0.0):
        """Returns a point ``off`` mm left of the centreline, and the flow direction."""
        a, b = (np.interp([u - 0.02, u + 0.02], rx, v) for v in (fx(rx), fy(ry)))
        way = np.array([a[1] - a[0], b[1] - b[0]])
        way /= np.hypot(*way)
        return np.array([float(fx(u)), float(fy(np.interp(u, rx, ry)))]) + off * np.array([way[1], -way[0]]), way

    def draw_band(group, gid, top, foot, color, fill):
        """Fills the space between two lines and draws both."""
        sides = [plot.smooth_path(fx(a), fy(b), tol)[0] for a, b in (top, foot)]
        back = plot.smooth_path(fx(foot[0])[::-1], fy(foot[1])[::-1], tol)[0]
        plot.add_path(group, f"{sides[0]} L{back[1:]} Z", f"{gid}-fill", fill=get_color(fill, style))
        for d, side in zip(sides, ("left", "right")):
            plot.add_path(group, d, f"{gid}-{side}", stroke=get_color(color, style), width=smooth, join="round")

    draw_band(g["river"], f"river-{letter}", (rx, ry + half), (rx, ry - half), "flow_line", shared["water"])
    for n, a in enumerate(m.get("areas", []), 1):
        top, foot = a["top"], a["foot"]
        if "tail" in a:
            at = float(np.interp(a["tail"], rx, ry))
            top, foot = [[a["tail"], at + half], *top], [[a["tail"], at - half], *foot]
        group = g["land"] if a.get("under") else g["storage"]
        draw_band(group, f"area-{letter}-{n}", plot.sample_curve(top), plot.sample_curve(foot), a["color"], a["fill"])
    if "basin" in m:
        x, y = np.array(m["basin"]).T
        plot.add_path(g["storage"], closed_path(fx(x), fy(y)), f"basin-{letter}", fill=shared["water"], stroke=get_color("flow_line", style), width=smooth, join="round")
    if "dam" in m:
        x1, y1, x2, y2 = m["dam"]
        plot.add_path(g["storage"], plot.line_path(fx([x1, x2]), fy([y1, y2])), f"dam-{letter}", stroke=get_color("soil_line", style), width=0.9)

    def arrow(start, end, name, color):
        plot.add_arrow(g["flows"], tuple(map(float, start)), tuple(map(float, end)), f"{name}-{letter}", get_color(color, style), smooth, style)

    for n, u in enumerate(m["flow"], 1):
        at, way = river(u)
        arrow(at - 1.8 * way, at + 1.8 * way, f"flow-{n}", "blue")
    for n, (u, side, kind) in enumerate(m.get("cross", []), 1):
        near, far = (river(u, side * (shared["width"] / 2 + v))[0] for v in (0.5, 3.7))
        arrow(*((near, far) if kind == "out" else (far, near)), f"exchange-{n}", EXCHANGE[kind])
    for n, (x1, y1, x2, y2, color) in enumerate(m.get("arrows", []), 1):
        arrow((fx(x1), fy(y1)), (fx(x2), fy(y2)), f"arrow-{n}", color)

    at = {name: float(np.interp(u, rx, ry)) for name, u, _ in shared["gauges"]}
    dots = [[u, at[name], color] for name, u, color in shared["gauges"]]
    draw_dots(g["map-labels"], {"dots": dots}, f"gauge-{letter}", fx, fy, style)
    names = [[name, u, at[name] + half + 0.04, "middle"] for name, u, _ in shared["gauges"]]
    draw_texts(g["map-labels"], {"texts": names + m.get("texts", []), "symbols": m.get("symbols", [])}, fx, fy, style)

    width = style["plot"]["frame_stroke"]
    plot.add_arrow(g["map-axes"], (x0 - width / 2, y0 + h), (x0 + w + width / 2, y0 + h), f"map-x-{letter}", "#000000", width, style)
    plot.add_arrow(g["map-axes"], (x0, y0 + h), (x0, y0 - width / 2), f"map-y-{letter}", "#000000", width, style)
    add_symbol(g["map-axes"], panel["names"][0], x0 + w + width / 2 - 0.2, y0 + h + 2.5, style, "end")
    add_symbol(g["map-axes"], panel["names"][1], x0 - width / 2 - 1, y0 + 1.7, style, "end")


if __name__ == "__main__":
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    for letter, panel in config["panels"].items():
        panel["letter"] = letter
    figure.build(config, dict.fromkeys(config["panels"], partial(draw_map, config["map"])))
