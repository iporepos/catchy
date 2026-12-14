"""
C11-mtx-derivation
==================

Schematic of the control volume behind the Richards equation.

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


def add_dot(parent, x, y, color, style):
    """Adds a filled point."""
    r = style["lines"]["point_radius"]
    plot.add_path(parent, f"M {x - r:.4f},{y:.4f} a {r},{r} 0 1 0 {2 * r},0 a {r},{r} 0 1 0 {-2 * r},0 Z", fill=color)


def draw_derivation(parent, panel, box, style):
    """
    Draws the control volume and the profiles of flux and hydraulic head.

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
    family, strong, half = style["font"]["family"], style["lines"]["strong"], p["frame_stroke"] / 2
    surface = y0 + panel["surface"]
    depth = h - panel["surface"]
    cube_width, gap = panel["volume_width"], panel["column_gap"]
    width = (w - cube_width - 2 * gap) / 2
    g = {k: plot.add_group(parent, f"{k}-volume") for k in ("background", "guides", "volume", "fluxes", "labels")}
    for text, x in (("Control volume", x0), ("Mass balance", x0 + cube_width + gap), ("Darcy", x0 + cube_width + width + 2 * gap)):
        plot.add_text(g["labels"], text, x - half, y0 + 1.75, p["axis_label_size"], family)

    plot.add_path(g["background"], plot.rect_d(x0 - half, surface, cube_width + half, depth + half), "rect-volume", fill=p["background"])
    plot.add_path(g["volume"], f"M {x0 - half:.4f},{surface:.4f} h {cube_width + half:.4f}", "surface", stroke="#000000", width=style["lines"]["smooth"])
    for k in range(3):
        plot.add_path(g["volume"], f"M {x0 + cube_width - 4 + 1.1 * k:.4f},{surface + 0.2:.4f} l -0.9,1.4", f"hatch-{k + 1}", stroke="#000000", width=p["grid_stroke"])
    plot.add_arrow(g["volume"], (x0 + 2, surface), (x0 + 2, surface + 6), "axis-z", "#000000", p["frame_stroke"], style)
    add_symbol(g["labels"], "z", x0 + 3, surface + 5.6, style)

    a, side, dx, dy = x0 + panel["cube_x"], panel["cube_side"], panel["cube_shift"], panel["cube_rise"]
    top, foot = surface + panel["cube_top"], surface + panel["cube_top"] + side
    faces = (
        ("face-top", f"M {a},{top} l {dx},{-dy} h {side} l {-dx},{dy} Z", c["light"]),
        ("face-side", f"M {a + side},{top} l {dx},{-dy} v {side} l {-dx},{dy} Z", c["dark"]),
        ("face-front", f"M {a},{top} h {side} v {side} h {-side} Z", c["face"]),
    )
    for name, d, fill in faces:
        plot.add_path(g["volume"], d, name, fill=fill, stroke=c["edge"], width=style["lines"]["smooth"], join="round")
    add_symbol(g["labels"], "∂θ/∂t", a + side / 2, (top + foot) / 2 + 0.8, style, "middle")

    x = a + side / 2 + dx / 2
    plot.add_arrow(g["fluxes"], (x, top - dy / 2 - 10), (x, top - dy / 2), "flux-in", c["flux"], strong, style)
    add_symbol(g["labels"], "q(z)", x + 1, top - dy / 2 - 6, style)
    x = a + side / 2
    plot.add_arrow(g["fluxes"], (x, foot + 0.4), (x, foot + 8.5), "flux-out", c["flux"], strong, style)
    add_symbol(g["labels"], "q(z + dz)", x + 1, foot + 4, style)
    add_symbol(g["labels"], "= q(z) + (∂q/∂z) dz", x + 1, foot + 7.4, style)
    m = a - 2.2
    for n, y in enumerate((top, foot), 1):
        plot.add_guide(g["guides"], (m - 0.6, y), (a - 0.3, y), f"guide-{n}", style)
    plot.add_measure(g["guides"], (m, top), (m, foot), "thickness", style)
    add_symbol(g["labels"], "dz", m - 0.8, (top + foot) / 2 + 0.8, style, "end")

    flux = Sketch(parent, "flux", (x0 + cube_width + gap, surface, width, depth), (0, 1), (0, 1), style, "depth")
    head = Sketch(parent, "head", (x0 + cube_width + width + 2 * gap, surface, width, depth), (0, 1), (0, 1), style, "depth")
    flux.name_axes("q", None)
    head.name_axes("h", None)
    for s, (v1, v2), color in ((flux, panel["flux"], c["flux"]), (head, panel["head"], c["head"])):
        s.draw(plot.line_path(s.fx([v1, v2]), s.fy([0, 1])), color, "strong")
    v1, v2 = panel["flux"]
    for symbol, y in (("q(z)", top), ("q(z + dz)", foot)):
        u = (y - surface) / (depth - 3)
        at = float(flux.fx(v1 + (v2 - v1) * u))
        plot.add_guide(flux.guides, (flux.left, y), (at, y), f"guide-{symbol}", style)
        add_dot(flux.series, at, y, c["flux"], style)
        add_symbol(flux.labels, symbol, flux.left + 1, y - 0.8, style)
    v1, v2 = panel["head"]
    u = panel["slope_at"]
    at = v1 + (v2 - v1) * u
    head.guide(at, u, u - 0.26)
    add_dot(head.series, float(head.fx(at)), float(head.fy(u)), c["head"], style)
    head.symbol("∂h/∂z", at, u, dx=1.3, dy=2.2)


if __name__ == "__main__":
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    figure.build(config, {"a": draw_derivation})
