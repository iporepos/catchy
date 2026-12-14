"""
C10-mtx-equilibrium
===================

Equilibrium profiles of soil water for zero, upward and downward flux.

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
from lib.sketch import Sketch, add_symbol


def solve_profile(soil, height, flux, n=3000):
    """
    Integrates Eq. 10.77 upwards from the water table.

    :param soil: Van Genuchten parameters ``alpha``, ``n``, ``ks``.
    :type soil: dict
    :param height: Height of the soil surface above the water table (cm).
    :type height: float
    :param flux: Vertical flux, positive upwards (cm per day).
    :type flux: float
    :param n: Number of steps.
    :type n: int
    :returns: Heights and matric potentials (cm).
    :rtype: tuple of numpy.ndarray
    """
    m = 1 - 1 / soil["n"]

    def slope(psi):
        s = (1 + (soil["alpha"] * max(-psi, 0)) ** soil["n"]) ** -m
        k = soil["ks"] * s**0.5 * (1 - (1 - s ** (1 / m)) ** m) ** 2
        return -(1 + flux / max(k, 1e-12))

    z, dz = np.linspace(0, height, n + 1, retstep=True)
    psi = np.zeros(n + 1)
    for i in range(n):
        a = slope(psi[i])
        psi[i + 1] = psi[i] + dz * slope(psi[i] + dz / 2 * a)
        if psi[i + 1] < -20 * height:  # the soil cannot carry this flux
            psi[i + 1:] = -20 * height
            break
    return z, psi


def find_flux(soil, height, target):
    """Returns the flux that gives the matric potential ``target`` (cm) at the surface."""
    low, high = -soil["ks"], soil["ks"]
    for _ in range(50):
        mid = (low + high) / 2
        low, high = (mid, high) if solve_profile(soil, height, mid)[1][-1] > target else (low, mid)
    return (low + high) / 2


def solve_cases(config):
    """
    Solves the profiles of all cases.

    :param config: Configuration with the ``soil`` and ``cases`` tables.
    :type config: dict
    :returns: Relative height, relative total potential and moisture, by case.
    :rtype: dict
    """
    soil, solved = config["soil"], {}
    height, m = soil["height"], 1 - 1 / soil["n"]
    for name, case in config["cases"].items():
        flux = find_flux(soil, height, -case["suction"] * height) if case["suction"] != 1 else 0.0
        z, psi = solve_profile(soil, height, flux)
        theta = soil["theta_r"] + (soil["theta_s"] - soil["theta_r"]) * (1 + (soil["alpha"] * -psi) ** soil["n"]) ** -m
        solved[name] = {"z": z / height, "head": (psi + z) / height, "theta": theta}
        print(f"{name}: flux {flux * 10:+.2f} mm per day upwards, moisture at the surface {theta[-1]:.2f}")
    return solved


def draw_curve(s, x, z, color, line="strong", dash=None):
    """Draws a profile as a smooth path."""
    d, _ = plot.smooth_path(s.fx(x[::10]), s.fy(z[::10]), s.style["plot"]["curve_tolerance"])
    s.draw(d, color, line, dash=dash)


def mark_table(parent, x, y, color, name):
    """Marks the water table with a triangle standing on ``y``."""
    plot.add_path(parent, f"M {x:.4f},{y - 0.4:.4f} l -0.75,-1.3 h 1.5 Z", f"water-table-{name}", fill=color)


def draw_potentials(parent, panel, box, style):
    """
    Draws z, matric and total potential at zero flux on three small axes.

    :param parent: Panel group.
    :param panel: Panel table.
    :type panel: dict
    :param box: Frame box ``(x, y, width, height)``.
    :type box: tuple of float
    :param style: Style table.
    :type style: dict
    """
    x0, y0, w, h = box
    p, lines, c = style["plot"], style["lines"], panel["colors"]
    half, size, family = p["frame_stroke"] / 2, p["tick_label_size"], style["font"]["family"]
    base, right = y0 + h, x0 + w + half
    surface = base - (h - 1) / panel["top"]  # same scale as the other panels
    back, guides, axes, series, labels = (plot.add_group(parent, f"{n}-potentials") for n in ("background", "guides", "axes", "series", "labels"))
    plot.add_path(back, plot.rect_d(x0, y0 - half, right - x0, h + half), "rect-potentials", fill=p["background"])
    plot.add_arrow(axes, (x0, base), (x0, y0 - half), "axis-z", "#000000", p["frame_stroke"], style)
    add_symbol(labels, "z", x0 - half - 1, y0 + 1.7, style, "end")
    for n, part in enumerate(panel["parts"], 1):
        start, end = x0 + part["axis"][0], x0 + part["axis"][1]
        zero, top = x0 + part["zero"], x0 + part["at_surface"]
        plot.add_arrow(axes, (start, surface), (end, surface), f"axis-{n}", "#000000", p["frame_stroke"], style)
        add_symbol(labels, part["symbol"], end, surface - 1.2, style, "end")
        if zero > x0 and zero != top:
            plot.add_path(axes, f"M {zero:.4f},{surface:.4f} V {base:.4f}", f"zero-{n}", stroke="#000000", width=p["frame_stroke"])
        plot.add_path(series, plot.line_path([zero, top], [base, surface]), f"potential-{n}", stroke=c[part["color"]], width=lines["strong"], cap="square")
        if "sign" in part:
            plot.add_text(labels, part["sign"], (zero + top) / 2 + part["sign_dx"], surface + 4, size, family, "middle")
        if "note" in part:
            plot.add_text(labels, part["note"], zero + 1, (surface + base) / 2, size, family)
    plot.add_path(axes, f"M {x0 - half:.4f},{base:.4f} H {right:.4f}", "water-table", stroke=c["water"], width=lines["smooth"])
    mark_table(labels, right - 2, base, c["water"], "potentials")
    plot.add_text(labels, "Groundwater table", right, base + 1 + plot.CAP * size, size, family, "end")


def draw_profiles(parent, panel, box, style, config, solved):
    """
    Draws one quantity for all cases.

    :param parent: Panel group.
    :param panel: Panel table.
    :type panel: dict
    :param box: Frame box ``(x, y, width, height)``.
    :type box: tuple of float
    :param style: Style table.
    :type style: dict
    :param config: Configuration with the ``cases`` and ``colors`` tables.
    :type config: dict
    :param solved: Result of :func:`solve_cases`.
    :type solved: dict
    """
    s = Sketch(parent, panel["value"], box, panel["limits"], (0, panel["top"]), style, pad=(1.5, 0))
    s.name_axes(panel["symbol"], "z")
    for name, values in solved.items():
        x = values[panel["value"]]
        case = config["cases"][name]
        draw_curve(s, x, values["z"], config["colors"][name], case["line"], case.get("dash"))
        if "name" in case:
            s.text(case["name"], float(x[-1]), 1.0, "middle", dx=panel["shift"][name], dy=-0.9)
    mark_table(s.labels, s.right - 4, s.base, config["colors"]["water"], s.name)


if __name__ == "__main__":
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    profiles = partial(draw_profiles, config=config, solved=solve_cases(config))
    figure.build(config, {"a": draw_potentials, "b": profiles, "c": profiles})
