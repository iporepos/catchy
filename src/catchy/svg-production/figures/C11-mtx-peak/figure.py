"""
C11-mtx-peak
============

Three panels side by side: concentration profile, breakthrough curve and
breakthrough curve with fast macropore flow, without and with decay.

Panel a needs the derived data of ``make_data.py``; run that one first.

Usage
-----
::

    python figure.py --config parameters.toml
"""

import sys
from pathlib import Path

import pandas as pd
from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lib import catalog, config as cfg, io, layout, plot


def main():
    """Builds the SVG under ``outputs/``."""
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    cfg.require_paths(config, ("vault", "data"))
    style = cfg.load_style()
    fig, canvas, ps = config["figure"], style["canvas"], style["plot"]
    if fig.get("tight", False):
        ps["title_hang"] = ps["title_hang_tight"]
        canvas["column_gap"] = canvas["column_gap_tight"]

    config["select"]["ids"] = [fig["id"]]
    notes = catalog.select(config)
    if notes.empty:
        raise SystemExit(f"{fig['id']}: note not found or concluded")
    note = notes.iloc[0]
    size, arrangement = fig.get("size", note["size"]), fig.get("layout", note["layout"])
    width = style["sizes"][size]

    half = ps["frame_stroke"] / 2
    lefts = [plot.left_block(p["y"], style) for p in config["panels"].values()]
    cells = layout.get_cells(arrangement, width, canvas["side"], canvas["column_gap"], lefts, half)
    if [c["letter"] for c in cells] != list(config["panels"]) or cells[-1]["row"] != 0:
        raise SystemExit(f"layout {arrangement} does not match this figure's panels")

    title_area = (plot.ASCENT + plot.DESCENT) * ps["title_size"]
    top = canvas["top"] + title_area + ps["letter_offset"] + half
    bottom = max(plot.xlabel_drop(p["x"], style) for p in config["panels"].values()) + plot.DESCENT * ps["axis_label_size"]
    height = layout.even_height(top + fig["plot_height"] + bottom + canvas["bottom"], canvas["height_step"])

    svg = etree.Element(f"{{{plot.NS}}}svg", nsmap={None: plot.NS}, version="1.1",
                        width=f"{width}mm", height=f"{height}mm", viewBox=f"0 0 {width} {height}")
    root = plot.add_group(svg, fig["id"])
    for cell in cells:
        panel = config["panels"][cell["letter"]]
        path = io.data_path(panel["data"], config, fig["id"])
        with io.open_input(path) as f:
            df = pd.read_csv(f).dropna()
        print(f"panel {cell['letter']}: {path.name} ({panel['data']['source']}, {len(df)} rows)")
        series = [
            {"id": k, "x": df[panel["column"]].to_numpy(), "y": df[s["column"]].to_numpy(), "color": s["color"], "line": s["line"]}
            for k, s in config["series"].items()
        ]
        box = (cell["frame_x"], top, cell["frame_width"], fig["plot_height"])
        g = plot.draw_panel(root, cell["letter"], panel, series, box, cell["x"], style)
        if cell["letter"] == "a":
            entries = [(s["label"], s["color"], s["line"]) for s in config["series"].values()]
            plot.draw_key(g, entries, box[0] + box[2] - half - 1, box[1] + half + 1, style)

    out = io.figure_out(fig["id"], f"{fig['id']}_produced.svg")
    etree.ElementTree(svg).write(str(out), encoding="utf-8", xml_declaration=True, pretty_print=True)
    print(f"size {size}, layout {arrangement}: {width} x {height} mm")
    print(f"written: {out}")


if __name__ == "__main__":
    main()
