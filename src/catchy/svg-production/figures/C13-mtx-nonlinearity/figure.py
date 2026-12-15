"""
C13-mtx-nonlinearity
====================

Effect of spatial variability on the event runoff coefficient.

Usage
-----
::

    python figure.py --config parameters.toml
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lib import config as cfg, figure, plot


def add_ticks(parent, panel, box, style):
    """Adds ticks inside the axes at the special values of a plot, with symbols as tick labels."""
    p, part = style["plot"], panel["parts"][0]
    x0, y0, w, h = box
    half, size, long = p["frame_stroke"] / 2, p["tick_label_size"], p["tick_length"]
    g = plot.add_group(parent, "special-ticks")

    def add_label(text, middle, y, bar):
        family = style["font"]["schematic_variable"]
        plot.add_text(g, text, middle - bar / 2, y, size, family, "start" if bar else "middle", bold=True, italic=True)
        if bar:
            plot.add_path(g, f"M {middle - bar / 2 + 0.3:.4f},{y - 1.85:.4f} h 1.0", stroke="#000000", width=0.18)

    # same scales as lib.sketch.Sketch with its default padding
    for value, text, bar, shift in part["ticks_x"]:
        x = x0 + 1.5 + value / part["x"][1] * (w - 4.5)
        plot.add_path(g, f"M {x:.4f},{y0 + h - half:.4f} v {-long}", stroke="#000000", width=p["tick_stroke"])
        add_label(text, x + shift, y0 + h + half + p["tick_label_offset"] + 1.95, bar)
    for value, text, bar, shift in part["ticks_y"]:
        y = y0 + h - 1 - value / part["y"][1] * (h - 2)
        plot.add_path(g, f"M {x0 + half:.4f},{y:.4f} h {long}", stroke="#000000", width=p["tick_stroke"])
        middle = x0 - half - p["tick_label_offset"] - bar / 2
        add_label(text, middle, y + plot.CAP * size / 2 + shift, bar)


if __name__ == "__main__":
    figure.build(cfg.load_config(cfg.get_parser(__doc__).parse_args().config), {"b": add_ticks, "d": add_ticks})
