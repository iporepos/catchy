"""
C11-mtx-pulse
=============

Schematic of an infiltration pulse moving to the groundwater.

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


def draw_pulse(parent, panel, box, style):
    """
    Draws moisture, position and flux of the pulse on one depth scale.

    :param parent: Panel group.
    :param panel: Panel table.
    :type panel: dict
    :param box: Frame box ``(x, y, width, height)``.
    :type box: tuple of float
    :param style: Style table.
    :type style: dict
    """
    x0, y0, w, h = box
    p, c, family = style["plot"], panel["colors"], style["font"]["family"]
    size, zc, d, power = p["tick_label_size"], 1.0, panel["thickness"], panel["exponent"]
    surface, height, gap = y0 + panel["surface"], h - panel["surface"], panel["column_gap"]
    widths = [(w - 2 * gap) * v / sum(panel["columns"]) for v in panel["columns"]]
    lefts = [x0, x0 + widths[0] + gap, x0 + widths[0] + widths[1] + 2 * gap]
    deep = zc + d + 0.12
    limits = [(0, 1.25), (-0.16, 1.08), (0, 1.2)]
    moisture, path, flux = (
        Sketch(parent, n, (x, surface, v, height), lim, (0, deep), style, "depth")
        for n, x, v, lim in zip(("moisture", "path", "flux"), lefts, widths, limits)
    )
    for s, symbol, name in ((moisture, "θ", "Soil moisture"), (path, "t", "Path of the pulse"), (flux, "i", "Flux")):
        s.name_axes(symbol, "z")
        plot.add_text(s.labels, name, s.left, y0 + 1.9, p["axis_label_size"], family)

    # time is relative to theta0 / Ur, when the roots have taken up all the water
    t = np.linspace(0, 1, 80)
    tail = zc * (1 - (1 - t) ** power)
    duration = d / (zc * power)  # the front enters with the celerity at t = 0

    storm = plot.line_path(path.fx([-duration, 0, 0]), path.fy([0, 0, d]))
    plot.add_path(path.series, storm + " Z", "storm", fill=c["storm"])
    px, up, down = path.fx(t), path.fy(tail), path.fy(tail + d)
    tol = p["curve_tolerance"]
    top, _ = plot.smooth_path(px, up, tol)
    low, _ = plot.smooth_path(px[::-1], down[::-1], tol)
    plot.add_path(path.series, f"{top} L {low[2:]} Z", "pulse", fill=c["pulse"])
    path.draw(top, c["line"], "smooth")
    front, _ = plot.smooth_path(px, down, tol)
    path.draw(f"{plot.line_path(path.fx([-duration, 0]), path.fy([0, d]))} L {front[2:]}", c["line"], "smooth")

    x1, x2, high = float(path.fx(-duration)), float(path.fx(0)), surface - 5
    plot.add_path(path.series, plot.rect_d(x1, high, x2 - x1, 5), "rain", fill=c["rain_pale"], stroke=c["rain"], width=style["lines"]["detailed"])
    for n, f in enumerate((0.27, 0.73), 1):
        at = x1 + f * (x2 - x1)
        plot.add_arrow(path.series, (at, high + 0.8), (at, surface - 0.4), f"rain-{n}", c["rain"], style["lines"]["smooth"], style)
    add_symbol(path.labels, "i_{0}", x1 - 0.8, high + 2.4, style, "end")
    for n, at in enumerate((x1, x2), 1):
        plot.add_guide(path.guides, (at, high), (at, high - 1.7), f"guide-rain-{n}", style)
    plot.add_measure(path.guides, (x1, high - 1.3), (x2, high - 1.3), "duration", style)
    add_symbol(path.labels, "t_{r}", x2 + 0.8, high - 0.6, style)

    for name, at in panel["times"].items():
        z = zc * (1 - (1 - at) ** power)
        value = 1 - at
        left, right = float(moisture.fx(0)) - moisture.pad[0], float(moisture.fx(value))
        za, zb = float(moisture.fy(z)), float(moisture.fy(z + d))
        plot.add_path(moisture.series, plot.rect_d(left, za, right - left, zb - za), f"pulse-{name}", fill=c["pulse"], stroke=c["line"], width=style["lines"]["smooth"])
        add_symbol(moisture.labels, f"θ_{{{name[1]}}}", right + 0.8, za + 2.2, style)
        add_symbol(moisture.labels, f"t_{{{name[1]}}}", right + 0.8, zb - 0.4, style)
        mark = moisture.right - 2.4
        for k, y in enumerate((za, zb)):
            if y == surface:
                continue
            plot.add_guide(moisture.guides, (left, y), (path.right if k == 0 else mark + 1, y), f"guide-{name}-{k}", style)
        plot.add_measure(moisture.guides, (mark, za), (mark, zb), f"thickness-{name}", style)
        add_symbol(moisture.labels, "d", mark - 0.8, (za + zb) / 2 + 0.8, style, "end")
        xt = float(path.fx(at))
        if at:
            path.draw(plot.line_path([xt, xt], [za, zb]), c["line"], "strong")
            plot.add_guide(path.guides, (xt, surface), (xt, za), f"guide-path-{name}", style)
        add_symbol(path.labels, f"t_{{{name[1]}}}", xt + (0.9 if not at else 0), surface - 1, style, "middle" if at else "start")
        x, y = float(flux.fx(1 - z / zc)), float(flux.fy(z))
        add_symbol(flux.labels, f"t_{{{name[1]}}}", x - (3 if not at else 1.2), y + (2.8 if not at else 0), style, "end")

    flux.draw(plot.line_path(flux.fx([1, 0]), flux.fy([0, zc])), c["line"], "strong")
    flux.draw(plot.line_path(flux.fx([1, 0]), flux.fy([d, zc + d])), c["line"], "smooth", dash=style["guides"]["guide_dash"])
    for name, at in panel["times"].items():
        z = zc * (1 - (1 - at) ** power)
        add_dot(flux.series, float(flux.fx(1 - z / zc)), float(flux.fy(z)), c["line"], style)
    flux.guide(1, 0, zc + d)
    add_symbol(flux.labels, "i_{0}", float(flux.fx(1)), surface - 1, style, "middle")
    at = panel["split"]
    cut = 1 - at
    plot.add_measure(flux.guides, (float(flux.fx(0)) - flux.pad[0], float(flux.fy(at))), (float(flux.fx(cut)), float(flux.fy(at))), "net-flux", style)
    plot.add_measure(flux.guides, (float(flux.fx(cut)), float(flux.fy(at))), (float(flux.fx(1)), float(flux.fy(at))), "uptake", style)
    flux.text("Net flux", cut / 2, at, "middle", dy=-0.8)
    flux.text("Root", 0.78, at, "middle", dy=-3.2)
    flux.text("uptake", 0.78, at, "middle", dy=-0.8)
    for symbol, z in (("z_{c}", zc), ("z_{c} + d", zc + d)):
        y = float(flux.fy(z))
        plot.add_guide(path.guides, (path.left, y), (path.right, y), f"guide-{symbol[-1]}{z}", style)
        add_symbol(path.labels, symbol, path.left + 1.2, y - 0.7, style)


if __name__ == "__main__":
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    figure.build(config, {"a": draw_pulse})
