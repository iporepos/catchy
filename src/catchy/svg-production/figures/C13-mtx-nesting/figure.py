"""
C13-mtx-nesting
===============

Streamflow, flow duration and flood frequency of nested catchments.

Usage
-----
::

    python figure.py --config parameters.toml
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lib import config as cfg, figure, plot


def add_titles(parent, panel, box, style):
    """Adds the titles of the plots inside the panel, and its red ``warning`` level with the panel title."""
    half, hang = style["plot"]["frame_stroke"] / 2, style["plot"]["title_hang"]
    for q in panel["parts"]:
        if "letter" in q:
            plot.add_title(parent, q["letter"], q["title"], box[0] + q["at"][0] * box[2] - hang, box[1] + q["top"] - half, style)
    if "warning" in panel:
        p = style["plot"]
        y = box[1] - half - p["letter_offset"] - plot.DESCENT * p["title_size"]
        g = plot.add_group(parent, "warning-b")
        el = plot.add_text(g, panel["warning"], box[0] + box[2] + half, y, p["title_size"], style["font"]["family"], "end", bold=True)
        el.set("style", el.get("style").replace("fill:#000000", "fill:#ff0000"))


if __name__ == "__main__":
    figure.build(cfg.load_config(cfg.get_parser(__doc__).parse_args().config), {"b": add_titles})
