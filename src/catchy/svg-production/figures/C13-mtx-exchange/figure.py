"""
C13-mtx-exchange
================

Exchange of water between a channel and its floodplain during a flood.

Usage
-----
::

    python figure.py --config parameters.toml
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lib import config as cfg, figure, plot
from lib.sketch import add_symbol


def add_axes(parent, panel, box, style):
    """Adds arrow axes with their ``names`` along the left and bottom edges of the plan view."""
    x, y, w, h = box
    width = style["plot"]["frame_stroke"]
    half = width / 2
    g = plot.add_group(parent, "axes-a")
    plot.add_arrow(g, (x - half, y + h), (x + w + half, y + h), "axis-x-a", "#000000", width, style)
    plot.add_arrow(g, (x, y + h), (x, y - half), "axis-y-a", "#000000", width, style)
    add_symbol(g, panel["names"][0], x + w + half - 0.2, y + h + 2.5, style, "end")
    add_symbol(g, panel["names"][1], x - half - 1, y + 1.7, style, "end")


if __name__ == "__main__":
    figure.build(cfg.load_config(cfg.get_parser(__doc__).parse_args().config), {"a": add_axes})
