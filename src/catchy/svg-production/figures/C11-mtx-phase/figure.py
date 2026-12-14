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
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lib import config as cfg, figure, plot
from lib.sketch import Sketch


def draw_steps(s, events, end, color, fill):
    """Draws half-month steps of events ``[start month, values]``, resting at zero."""
    starts = [e[0] for e in events] + [end]
    for n, (start, values) in enumerate(events):
        s.steps(start, start + len(values) / 2, values, color, fill, (starts[n] if n else 0, starts[n + 1]))


def draw_phase(parent, panel, box, style):
    """
    Draws four variables in two columns, with and without trees.

    :param parent: Panel group.
    :param panel: Panel table.
    :type panel: dict
    :param box: Frame box ``(x, y, width, height)``.
    :type box: tuple of float
    :param style: Style table.
    :type style: dict
    """
    x0, y0, w, _ = box
    p, colors = style["plot"], style["colors"]
    width = (w - panel["column_gap"]) / 2
    for n, column in enumerate(panel["columns"], 1):
        x, y = x0 + (n - 1) * (width + panel["column_gap"]), y0 + panel["heading"]
        plots = {}
        for key, symbol in (("rain", "P"), ("energy", "E_{p}"), ("moisture", "θ"), ("recharge", "R")):
            s = plots[key] = Sketch(parent, f"{key}-{n}", (x, y, width, panel["row"]), (0, panel["end"]), (0, 1), style, "plot", range(0, panel["end"] + 1, 3))
            s.name_axes("t" if key == "recharge" else None, symbol)
            y += panel["row"] + panel["row_gap"]
        plot.add_text(plots["rain"].labels, column["name"], x - p["frame_stroke"] / 2, y0 + 1.75, p["axis_label_size"], style["font"]["family"])
        rain, energy = colors["rain"], colors["evaporation"]
        draw_steps(plots["rain"], column["rain"], panel["end"], rain, panel["rain_pale"])
        months = np.linspace(0, panel["end"], 181)
        plots["energy"].curve([[m, 0.5 + 0.42 * np.cos(2 * np.pi * m / 12)] for m in months], energy)
        plots["moisture"].curve(column["removed"], panel["removed"], "strong")
        plots["moisture"].curve(column["moisture"], panel["trees"], "strong")
        for key, color in (("recharge_removed", "removed"), ("recharge", "trees")):
            draw_steps(plots["recharge"], column[key], panel["end"], panel[color], panel[color + "_pale"])
        for text, at, v in column.get("notes", []):
            plots["moisture"].text(text, at, v)
        for (_, with_trees), (_, without) in zip(column["recharge"], column["recharge_removed"]):
            assert all(a <= b for a, b in zip(with_trees, without)), "recharge without trees must not be smaller"


if __name__ == "__main__":
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    figure.build(config, {"a": draw_phase})
