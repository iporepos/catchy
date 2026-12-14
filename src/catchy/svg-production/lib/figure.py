"""
Figure Module
=============

Builds a whole data-based figure from its ``parameters.toml``.

Size and layout come from the figure note; ``[figure] size`` or ``layout``
override them. With layout ``0`` the figure has no panel letters, titles or
hang; its plots can still form a grid, given by ``[figure] grid`` (default
``1x1``).

Each ``[panels.<letter>]`` has ``x`` and ``y`` axis tables, a ``series`` list
and optionally ``title``, ``name`` (text inside the plot) and ``key``. A series
has ``id``, ``data``, ``x``, ``y`` (columns), ``color`` (hex, or a name in
``[colors]``), ``line``, and optionally ``label``, ``where`` (column values to
keep), ``x_date``, ``x_month``, ``dash``, ``straight``, ``fill``,
``shade`` (opacity of a fill down to zero), ``shade_color``, ``marker`` and ``key_box`` (upright box in the key).

A schematic series has ``points`` (a few control points) instead of ``data``.
``schematic = true`` in a panel gives open axes with arrows instead of a frame.
A panel can have ``notes``, short texts as ``[text, x, y]`` in axis units.

``[figure] columns`` gives relative column widths. A y axis with ``label_rows``
has its label centred over that many rows, starting at its own.

A panel with ``placeholder = true`` has only a ``title``: its area gets a
magenta border and is left for a manual drawing. A schematic panel is drawn by
a function of the figure's own script, passed to :func:`build`; ``left`` reserves
space for its symbols between the title's start and the frame, and ``foot`` below
the frame. Any panel can
set its own ``height``; the default is ``[figure] plot_height``. A panel with
``parts`` holds several plots or drawings, see :mod:`lib.parts`.

``[figure] side_titles`` puts letters and titles left of the plots instead of above
them, in a column with that much room (mm) for the titles, so that rows can sit close
together (``[figure] row_gap``). ``head`` in a panel then reserves space above its row.
This works for panels with ``parts``.

Key functions
-------------
:func:`read_series`
    Loads the data of one series.
:func:`build`
    Draws the figure and writes it under ``outputs/``.

Dependencies
------------
    ``lxml``, ``numpy``, ``pandas``.
"""

import numpy as np
import pandas as pd
from lxml import etree

from . import catalog, config as cfg, io, layout, parts, plot


def to_year(values):
    """Converts ``dd/mm/yyyy`` dates to decimal years."""
    d = pd.to_datetime(values, format="%d/%m/%Y")
    return d.dt.year + (d.dt.dayofyear - 1) / np.where(d.dt.is_leap_year, 366, 365)


def to_month(values):
    """Converts ``dd/mm/yyyy`` dates to months, 1 for 1 January to 12 for 1 December."""
    d = pd.to_datetime(values, format="%d/%m/%Y")
    return d.dt.month + (d.dt.day - 1) / d.dt.days_in_month


def read_series(s, config, style):
    """
    Loads the data of one series.

    :param s: Series table.
    :type s: dict
    :param config: Merged configuration.
    :type config: dict
    :param style: Style table.
    :type style: dict
    :returns: The table with ``x`` and ``y`` replaced by arrays and ``color`` resolved.
    :rtype: dict
    """
    color = style["colors"].get(s["color"], s["color"])
    if "shade_color" in s:
        s = {**s, "shade_color": style["colors"].get(s["shade_color"], s["shade_color"])}
    if "points" in s and (s.get("straight") or s.get("marker") or s.get("fill")):
        x, y = np.array(s["points"], float).T
        return {**s, "x": x, "y": y, "color": color}
    if "points" in s:
        x, y = plot.sample_curve(s["points"])
        corners = [s["points"][i][0] for i in plot.get_corners(s["points"])]
        return {**s, "x": x, "y": y, "color": color, "corners": corners}
    with io.open_input(io.data_path(s["data"], config, config["figure"]["id"])) as f:
        df = pd.read_csv(f)
    for column, value in s.get("where", {}).items():
        df = df[df[column] == value if isinstance(value, str) else np.isclose(df[column], value)]
    df = df[[s["x"], s["y"]]].replace([np.inf, -np.inf], np.nan).dropna()
    if df.empty:
        raise ValueError(f"series '{s['id']}' has no data")
    if s.get("x_month"):
        x = to_month(df[s["x"]])
    else:
        x = to_year(df[s["x"]]) if s.get("x_date") else df[s["x"]] * s.get("x_scale", 1)
    y = df[s["y"]] * s.get("y_scale", 1)
    return {**s, "x": x.to_numpy(float), "y": y.to_numpy(float), "color": color}


def build(config, drawings=None):
    """
    Draws the figure and writes ``outputs/<id>/<id>_produced.svg``.

    :param config: Merged configuration.
    :type config: dict
    :param drawings: Functions drawing schematic panels, by panel letter. Each is
        called with the parent element, the panel table, the frame box and the style.
        In a panel with ``parts`` they are drawn on top of these.
    :type drawings: dict or None
    :returns: Path of the SVG.
    :rtype: pathlib.Path
    """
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
    size = fig.get("size", notes.iloc[0]["size"])
    arrangement = str(fig["layout"] if "layout" in fig else notes.iloc[0]["layout"]).strip()
    width, panels = style["sizes"][size], config["panels"]

    lettered = arrangement != "0"
    grid = arrangement if lettered else fig.get("grid", "1x1")
    if any(bool(p.get("title")) != lettered for p in panels.values()):
        raise SystemExit(f"{fig['id']}: layout {arrangement} and panel titles do not match")
    if not lettered:
        ps["title_hang"] = 0

    drawings = drawings or {}
    for p in panels.values():
        if "parts" in p:
            p.setdefault("left", parts.get_left(p, style))
            p.setdefault("foot", parts.get_foot(p, style))
            p.setdefault("height", parts.get_height(p))
    half, beside = ps["frame_stroke"] / 2, fig.get("side_titles", 0)
    row_gap = fig.get("row_gap", canvas["row_gap"])
    if beside and not all("parts" in p for p in panels.values()):
        raise SystemExit(f"{fig['id']}: side_titles needs panels with parts")
    lefts = [ps["title_hang"] + p.get("left", 0) if "y" not in p else plot.left_block(p["y"], style) for p in panels.values()]
    lefts = [left + beside for left in lefts]
    cells = layout.get_cells(grid, width, canvas["side"], canvas["column_gap"], lefts, half, fig.get("columns"))
    head = half
    if lettered and not beside:
        head += (plot.ASCENT + plot.DESCENT) * ps["title_size"] + ps["letter_offset"]

    tops, feet, heights, y = [], [], [], canvas["top"]
    for row in range(cells[-1]["row"] + 1):
        axes = [p["x"] for p, c in zip(panels.values(), cells) if c["row"] == row and "x" in p]
        foot = max(plot.xlabel_drop(a, style) + (plot.DESCENT * ps["axis_label_size"] if a["label"] else 0) for a in axes) if axes else 0
        foot = max([foot] + [p.get("foot", 0) for p, c in zip(panels.values(), cells) if c["row"] == row])
        y += max(p.get("head", 0) for p, c in zip(panels.values(), cells) if c["row"] == row)
        heights.append(max(p.get("height", fig.get("plot_height", 0)) for p, c in zip(panels.values(), cells) if c["row"] == row))
        tops.append(y + head)
        feet.append(foot)
        y += head + heights[-1] + foot + row_gap
    height = layout.even_height(y - row_gap + canvas["bottom"], canvas["height_step"])

    svg = etree.Element(f"{{{plot.NS}}}svg", nsmap={None: plot.NS}, version="1.1",
                        width=f"{width}mm", height=f"{height}mm", viewBox=f"0 0 {width} {height}")
    root = plot.add_group(svg, fig["id"])
    files = {}
    for (letter, panel), cell in zip(panels.items(), cells):
        box = (cell["frame_x"], tops[cell["row"]], cell["frame_width"], heights[cell["row"]])
        if letter in drawings or "parts" in panel:
            g = plot.add_group(root, f"plot-{letter}")
            if "parts" in panel:
                parts.draw_parts(g, letter, panel, box, style, lambda s: read_series(s, config, style))
            if letter in drawings:
                drawings[letter](g, panel, box, style)
            if beside:
                # capitals start level with the top of the frame
                level = box[1] - half + (plot.CAP + plot.DESCENT) * ps["title_size"] + ps["letter_offset"]
                plot.add_title(g, letter, panel["title"], cell["x"], level, style)
            elif lettered:
                plot.add_title(g, letter, panel["title"], cell["x"], box[1] - half, style)
            if "parts" not in panel:
                print(f"schematic: panel {letter}, drawn without data")
            continue
        if panel.get("placeholder"):
            x, y = cell["x"] + ps["title_hang"], tops[cell["row"]] - half
            area = (x, y, cell["frame_x"] + cell["frame_width"] + half - x, box[3] + feet[cell["row"]] + half)
            plot.draw_placeholder(root, letter, panel, area, cell["x"], style)
            print(f"placeholder: panel {letter}, {area[2]:.1f} x {area[3]:.1f} mm, to be drawn by hand")
            continue
        series = [read_series(s, config, style) for s in panel["series"]]
        files.update({s["data"]["file"]: s["data"]["source"] for s in series if "data" in s})
        if "label_rows" in panel["y"]:
            last = cell["row"] + panel["y"]["label_rows"] - 1
            panel["y"]["label_at"] = (box[1] + tops[last] + heights[last]) / 2
        g = plot.draw_panel(root, letter, panel, series, box, cell["x"], style)
        if "key" in panel:
            key = panel["key"]
            entries = [(s["label"], s["color"], s["line"], s.get("dash"), s.get("key_box")) for s in series if s.get("label")]
            left = box[0] + half + ps["tick_length"] + 1 if key.get("side", "right") == "left" else None
            plot.draw_key(g, entries, box[0] + box[2] - half - 1, box[1] + half + 1 + key.get("down", 0),
                          style, left, key.get("columns", 1), key.get("header"))

    out = io.figure_out(fig["id"], f"{fig['id']}_produced.svg")
    etree.ElementTree(svg).write(str(out), encoding="utf-8", xml_declaration=True, pretty_print=True)
    for name, source in files.items():
        print(f"read: {name} ({source})")
    print(f"{fig['id']}: size {size}, layout {arrangement}, {width} x {height} mm")
    print(f"written: {out}")
    return out
