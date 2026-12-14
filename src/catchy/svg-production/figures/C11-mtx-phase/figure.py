"""
C11-mtx-phase
=============

Schematic of recharge when precipitation and available energy are in or out of phase.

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
from lib import config as cfg, figure
from lib.sketch import Sketch


def draw_steps(s, events, end, color, fill):
    """Draws half-month steps of events ``[start month, values]``, resting at zero."""
    starts = [e[0] for e in events] + [end]
    for n, (start, values) in enumerate(events):
        s.steps(start, start + len(values) / 2, values, color, fill, (starts[n] if n else 0, starts[n + 1]))


def draw_phase(parent, panel, box, style, shared):
    """
    Draws four variables on top of each other, with and without trees.

    :param parent: Panel group.
    :param panel: Panel table.
    :type panel: dict
    :param box: Frame box ``(x, y, width, height)``.
    :type box: tuple of float
    :param style: Style table.
    :type style: dict
    :param shared: Settings shared by the panels.
    :type shared: dict
    """
    x, y, width, _ = box
    colors, end, plots = style["colors"], shared["end"], {}
    name = panel["title"].lower().replace(" ", "-")
    for key, symbol in (("rain", "P"), ("energy", "E_{p}"), ("moisture", "θ"), ("recharge", "R")):
        s = plots[key] = Sketch(parent, f"{key}-{name}", (x, y, width, shared["row"]), (0, end), (0, 1), style, "plot", range(0, end + 1, 3))
        s.name_axes("t" if key == "recharge" else None, symbol)
        y += shared["row"] + shared["row_gap"]
    draw_steps(plots["rain"], panel["rain"], end, colors["rain"], shared["rain_pale"])
    months = np.linspace(0, end, 181)
    plots["energy"].curve([[m, 0.5 + 0.42 * np.cos(2 * np.pi * m / 12)] for m in months], colors["evaporation"])
    plots["moisture"].curve(panel["removed"], shared["removed"], "strong")
    plots["moisture"].curve(panel["moisture"], shared["trees"], "strong")
    for key, color in (("recharge_removed", "removed"), ("recharge", "trees")):
        draw_steps(plots["recharge"], panel[key], end, shared[color], shared[color + "_pale"])
    for text, at, v in panel.get("notes", []):
        plots["moisture"].text(text, at, v)
    for (_, with_trees), (_, without) in zip(panel["recharge"], panel["recharge_removed"]):
        assert all(a <= b for a, b in zip(with_trees, without)), "recharge without trees must not be smaller"


if __name__ == "__main__":
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    draw = partial(draw_phase, shared=config["shared"])
    figure.build(config, {"a": draw, "b": draw})
