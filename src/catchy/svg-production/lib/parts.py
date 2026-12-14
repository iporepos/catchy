"""
Parts Module
============

Draws a panel made of several parts, all described in the figure's ``parameters.toml``.

Each entry of ``parts`` has ``top`` and ``height`` (mm, from the top of the panel), and
optionally ``at`` (left and right edge, as fractions of the panel width) and ``inset``
(mm kept free at the left for symbols or labels). Its ``kind`` is one of:

``plot``
    Schematic plot with arrow axes (:class:`lib.sketch.Sketch`).
``scene``
    Free drawing in relative coordinates, 0 to 1, with y upwards (hillslopes, boxes).
``data``
    Plot with a closed frame and the same keys as a normal data panel.
    ``key_left`` and ``key_down`` (mm) move its colour key. ``now`` is an x value marked by a
    strong line over the whole height (``now_color``, default black); ``label_down`` in ``y`` centres the label that far (mm)
    below the top, to share it with the plot underneath.
``placeholder``
    Magenta border, to be drawn by hand.

Key functions
-------------
:func:`draw_parts`
    Draws all parts of one panel.
:func:`get_left`, :func:`get_foot`, :func:`get_height`
    Space needed around and by the parts.
"""

import numpy as np

from . import plot
from .sketch import Sketch, add_symbol


def get_height(panel):
    """Returns the height of a panel, from its parts."""
    return max(q["top"] + q["height"] for q in panel["parts"])


def get_left(panel, style):
    """Returns the space needed left of the frames, from the axes of the first column."""
    blocks = [plot.left_block(q["y"], style) for q in panel["parts"] if q["kind"] == "data" and not q.get("at", [0])[0]]
    return max(blocks) - style["plot"]["title_hang"] if blocks else 0


def get_foot(panel, style):
    """Returns the space needed below the lowest data part."""
    low = [q for q in panel["parts"] if q["kind"] == "data" and q["top"] + q["height"] > get_height(panel) - 0.01]
    size = style["plot"]["axis_label_size"]
    return max([plot.xlabel_drop(q["x"], style) + (plot.DESCENT * size if q["x"]["label"] else 0) for q in low], default=0)


def get_color(name, style):
    """Returns a colour given as hex or as a name in ``[colors]``."""
    return style["colors"].get(name, name)


def draw_texts(parent, part, fx, fy, style):
    """Adds the ``texts`` and ``symbols`` of a part, as ``[text, x, y, anchor]``; anchor ``bar`` gives an overbar."""
    p = style["plot"]
    for text, x, y, *anchor in part.get("texts", []):
        plot.add_text(parent, text, float(fx(x)), float(fy(y)), p["tick_label_size"], style["font"]["family"], *(anchor or ["start"]))
    for text, x, y, *anchor in part.get("symbols", []):
        if anchor == ["bar"]:
            add_symbol(parent, text, float(fx(x)), float(fy(y)), style, bar=True)
        else:
            add_symbol(parent, text, float(fx(x)), float(fy(y)), style, *(anchor or ["start"]))


def draw_dots(parent, part, gid, fx, fy, style):
    """Adds the ``dots`` of a part, as ``[x, y, color]``; a fourth value ``"open"`` leaves them white."""
    r = style["lines"]["point_radius"]
    for n, (x, y, color, *kind) in enumerate(part.get("dots", []), 1):
        color = get_color(color, style)
        d = f"M {float(fx(x)) - r:.4f},{float(fy(y)):.4f} a {r},{r} 0 1 0 {2 * r},0 a {r},{r} 0 1 0 {-2 * r},0 Z"
        open_dot = kind == ["open"]
        plot.add_path(parent, d, f"dot-{gid}-{n}", fill="#ffffff" if open_dot else color,
                      stroke=color if open_dot else "none", width=style["lines"]["detailed"] if open_dot else None)


def fit_series(x, y, tol):
    """
    Fits Bezier segments to a computed series, keeping its sharp turns (over 20 degrees).

    :param x: Horizontal positions (mm).
    :type x: numpy.ndarray
    :param y: Vertical positions (mm).
    :type y: numpy.ndarray
    :param tol: Largest accepted error.
    :type tol: float
    :returns: The path data.
    :rtype: str
    """
    keep = np.r_[True, np.hypot(np.diff(x), np.diff(y)) > 1e-6]
    x, y = x[keep], y[keep]
    way = np.unwrap(np.arctan2(np.diff(y), np.diff(x)))
    turns = np.flatnonzero(np.abs(np.diff(way)) > np.radians(20)) + 1
    s = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
    fine = np.unique(np.r_[s, np.arange(0, s[-1], 0.05)])
    return plot.cornered_path(np.interp(fine, s, x), np.interp(fine, s, y), np.searchsorted(fine, s[turns]), tol)


def merge_pulses(pulses, width, span):
    """
    Joins pulses into one stepped outline that rests on zero between them.

    Pulses closer than half a width share their edge, without returning to zero.

    :param pulses: Pairs of position and height.
    :type pulses: list
    :param width: Width of a pulse.
    :type width: float
    :param span: Start and end of the outline.
    :type span: tuple of float
    :returns: Coordinates of the outline.
    :rtype: tuple of list
    """
    points, end = [(span[0], 0)], None
    for x, v in sorted(pulses):
        start = x - width / 2
        if end is not None and start - end < width / 2:
            points.pop()
            start = end
        else:
            points.append((start, 0))
        end = x + width / 2
        points += [(start, v), (end, v), (end, 0)]
    return tuple(zip(*points, (span[1], 0)))


def draw_plot(parent, part, gid, box, style, read=None):
    """
    Draws a schematic plot.

    ``curves`` have ``color``, ``line`` and one of ``points`` (with ``straight`` for straight
    segments, and then ``shade`` for the opacity of ``fill``), ``steps`` (``[start, end, values]``) or ``pulses`` (``[position, height]`` pairs
    of width ``width``, joined in one outline along zero, over ``span``). ``measures`` are ``[x1, x2, y, symbol]``, ``heights`` ``[x, y1, y2, symbol]`` and ``guides`` ``[x, y1, y2]``.
    ``key_at`` places the key: right edge (fraction of the width) and top (mm).

    A curve can also read its points from a file (``data``, with the columns ``x`` and ``y``).
    ``areas`` fill the space between the columns ``top`` and ``foot`` of a file. ``dots`` are
    ``[x, y, color]``, ``markers`` open dots from a file, and ``arrows`` ``[x1, y1, x2, y2, color]``.

    :param parent: Parent SVG element.
    :param part: Part table.
    :type part: dict
    :param gid: Suffix of the group ids.
    :type gid: str
    :param box: Axis lines box ``(x, y, width, height)``.
    :type box: tuple of float
    :param style: Style table.
    :type style: dict
    :param read: Function that loads one data series, for curves with ``data``.
    :type read: callable or None
    """
    p, family = style["plot"], style["font"]["family"]
    s = Sketch(parent, gid, box, part.get("x", (0, 1)), part.get("y", (0, 1)), style, "cross" if part.get("cross") else "plot", part.get("grid", ()))
    s.name_axes(*part.get("names", (None, None)))
    for n, a in enumerate(part.get("areas", []), 1):
        top, foot = (read({**a, "y": a[k]}) for k in ("top", "foot"))
        d = plot.line_path(s.fx(np.r_[top["x"], foot["x"][::-1]]), s.fy(np.r_[top["y"], foot["y"][::-1]])) + " Z"
        plot.add_path(s.series, d, f"between-{gid}-{n}", fill=get_color(a["color"], style))
    for c in part["curves"]:
        color, line, fill = get_color(c["color"], style), c.get("line", "smooth"), get_color(c.get("fill"), style)
        if "data" in c:
            q = read(c)
            px, py = s.fx(q["x"]), s.fy(q["y"])
            d = plot.line_path(px, py) if c.get("straight") else fit_series(px, py, p["curve_tolerance"])
            s.draw(d, color, line, fill, c.get("dash"), (px[0], px[-1], float(s.fy(0))))
        elif "steps" in c:
            s.steps(*c["steps"], color, fill, c.get("span"), line)
        elif "pulses" in c:
            px, py = merge_pulses(c["pulses"], c["width"], c.get("span", (0, 1)))
            px, py = s.fx(px), s.fy(py)
            s.draw(plot.line_path(px, py), color, line, fill, None, (px[0], px[-1], float(s.fy(0))))
        elif c.get("straight"):
            px, py = np.array(c["points"], float).T
            px = s.fx(px)
            s.draw(plot.line_path(px, s.fy(py)), color, line, fill, c.get("dash"), (px[0], px[-1], float(s.fy(0))), c.get("shade"))
        else:
            s.curve(c["points"], color, line, fill, c.get("dash"))
    for x, y1, y2 in part.get("guides", []):
        s.guide(x, y1, y2)
    for n, (x1, x2, y, symbol) in enumerate(part.get("measures", [])):
        a, b, at = float(s.fx(x1)), float(s.fx(x2)), float(s.fy(y))
        plot.add_measure(s.guides, (a, at), (b, at), f"measure-{gid}-{n}", style)
        add_symbol(s.labels, symbol, (a + b) / 2, at - 0.9, style, "middle")
    for n, (x, y1, y2, symbol) in enumerate(part.get("heights", [])):
        at, a, b = float(s.fx(x)), float(s.fy(y1)), float(s.fy(y2))
        plot.add_measure(s.guides, (at, a), (at, b), f"height-{gid}-{n}", style)
        add_symbol(s.labels, symbol, at + 0.9, (a + b) / 2 + 0.8, style)
    for n, (x1, y1, x2, y2, color) in enumerate(part.get("arrows", []), 1):
        plot.add_arrow(s.labels, (float(s.fx(x1)), float(s.fy(y1))), (float(s.fx(x2)), float(s.fy(y2))), f"arrow-{gid}-{n}", get_color(color, style), style["lines"]["smooth"], style)
    if "markers" in part:
        q = read(part["markers"])
        draw_dots(s.series, {"dots": [[a, b, q["color"], "open"] for a, b in zip(q["x"], q["y"])]}, f"series-{gid}", s.fx, s.fy, style)
    draw_dots(s.labels, part, gid, s.fx, s.fy, style)
    draw_texts(s.labels, part, s.fx, s.fy, style)
    top, size = box[1] + 1 + plot.CAP * p["tick_label_size"], p["tick_label_size"]
    if "tag" in part:
        plot.add_text(s.labels, part["tag"], box[0] + 1.6, top, size, family)
    if "name" in part:
        plot.add_text(s.labels, part["name"], s.right - 1, top, size, family, "end")
    if "key" in part:
        entries = [(t, get_color(c, style), line, None) for t, c, line in part["key"]]
        edge, drop = part.get("key_at", (1, 1))
        plot.draw_key(s.labels, entries, s.left + edge * (s.right - s.left) - 1, box[1] + drop, style)


def draw_scene(parent, part, gid, box, style):
    """
    Draws lines, areas, boxes and arrows in relative coordinates.

    ``areas`` have ``top``, ``foot`` (points), ``color`` and optionally ``span`` (cuts both at two
    positions); ``lines`` have ``points``, ``color``,
    ``line`` and optionally ``dash``, ``straight`` and ``hatch`` (marks a land surface or bedrock);
    ``boxes`` are ``[x1, y1, x2, y2, color, fill]``; ``arrows`` ``[x1, y1, x2, y2, color]``;
    ``tables`` are the positions ``[x, y]`` of water table triangles and ``dots`` are ``[x, y, color]``.

    :param parent: Parent SVG element.
    :param part: Part table.
    :type part: dict
    :param gid: Suffix of the group ids.
    :type gid: str
    :param box: Box ``(x, y, width, height)``.
    :type box: tuple of float
    :param style: Style table.
    :type style: dict
    """
    x0, y0, w, h = box
    p, half, lines = style["plot"], style["plot"]["frame_stroke"] / 2, style["lines"]
    g = {k: plot.add_group(parent, f"{k}-{gid}") for k in ("background", "areas", "lines", "labels")}
    plot.add_path(g["background"], plot.rect_d(x0 - half, y0 - half, w + 2 * half, h + 2 * half), f"rect-{gid}", fill=p["background"])

    def fx(v):
        return x0 + np.asarray(v, float) * w

    def fy(v):
        return y0 + h - np.asarray(v, float) * h

    def trace(points, straight, span=None):
        x, y = np.array(points, float).T if straight or len(points) < 3 else plot.sample_curve(points)
        if span:
            inside = (x > span[0]) & (x < span[1])
            x, y = np.r_[span[0], x[inside], span[1]], np.r_[np.interp(span[0], x, y), y[inside], np.interp(span[1], x, y)]
        return fx(x), fy(y)

    for n, a in enumerate(part.get("areas", []), 1):
        (ax, ay), (bx, by) = (trace(a[k], a.get("straight"), a.get("span")) for k in ("top", "foot"))
        d = plot.line_path(np.r_[ax, bx[::-1]], np.r_[ay, by[::-1]]) + " Z"
        plot.add_path(g["areas"], d, f"area-{gid}-{n}", fill=get_color(a["color"], style))
    for n, (x1, y1, x2, y2, color, fill) in enumerate(part.get("boxes", []), 1):
        d = plot.rect_d(float(fx(x1)), float(fy(y2)), (x2 - x1) * w, (y2 - y1) * h)
        plot.add_path(g["areas"], d, f"box-{gid}-{n}", fill=get_color(fill, style), stroke=get_color(color, style), width=lines["smooth"])
    for n, c in enumerate(part.get("lines", []), 1):
        x, y = trace(c["points"], c.get("straight"))
        d = plot.line_path(x, y) if c.get("straight") or len(c["points"]) < 3 else plot.smooth_path(x, y, p["curve_tolerance"])[0]
        plot.add_path(g["lines"], d, f"line-{gid}-{n}", stroke=get_color(c["color"], style), width=lines[c.get("line", "smooth")],
                      join="round", cap="butt", dash=c.get("dash"))
        if c.get("hatch"):
            for at in (0.12, 0.16, 0.2):
                hx = x[0] + at * (x[-1] - x[0])
                plot.add_path(g["lines"], f"M {hx:.4f},{float(np.interp(hx, x, y)) + 0.25:.4f} l -0.9,1.4", f"hatch-{gid}-{n}-{round(at * 100)}", stroke=get_color(c["color"], style), width=p["grid_stroke"])
    for n, (x, y) in enumerate(part.get("tables", []), 1):
        plot.add_path(g["lines"], f"M {float(fx(x)):.4f},{float(fy(y)) - 0.3:.4f} l -0.75,-1.3 h 1.5 Z", f"water-table-{gid}-{n}", fill=style["colors"]["groundwater_line"])
    for n, (x1, y1, x2, y2, color) in enumerate(part.get("arrows", []), 1):
        plot.add_arrow(g["lines"], (float(fx(x1)), float(fy(y1))), (float(fx(x2)), float(fy(y2))), f"arrow-{gid}-{n}", get_color(color, style), lines["smooth"], style)
    draw_dots(g["lines"], part, gid, fx, fy, style)
    draw_texts(g["labels"], part, fx, fy, style)


def draw_parts(parent, letter, panel, box, style, read):
    """
    Draws all parts of one panel.

    :param parent: Panel group.
    :param letter: Panel letter.
    :type letter: str
    :param panel: Panel table with ``parts``.
    :type panel: dict
    :param box: Panel box ``(x, y, width, height)``.
    :type box: tuple of float
    :param style: Style table.
    :type style: dict
    :param read: Function that loads one data series.
    :type read: callable
    """
    x0, y0, w, _ = box
    half, p = style["plot"]["frame_stroke"] / 2, style["plot"]
    for n, part in enumerate(panel["parts"], 1):
        a, b = part.get("at", (0, 1))
        x, gid = x0 + a * w + part.get("inset", 0), f"{letter}{n}"
        area = (x, y0 + part["top"], x0 + b * w - x, part["height"])
        kind = part["kind"]
        if kind == "plot":
            draw_plot(parent, part, gid, area, style, read)
        elif kind == "scene":
            draw_scene(parent, part, gid, area, style)
        elif kind == "placeholder":
            outer = (area[0] - half, area[1] - half, area[2] + 2 * half, area[3] + 2 * half)
            plot.draw_placeholder(parent, gid, {}, outer, 0, style)
            plot.add_text(parent, part["name"], x + 1.5, area[1] + 3, p["tick_label_size"], style["font"]["family"])
            print(f"placeholder: {gid} ({part['name']}), {outer[2]:.1f} x {outer[3]:.1f} mm, to be drawn by hand")
        elif kind == "data":
            series = [read(s) for s in part["series"]]
            if "label_down" in part["y"]:
                part["y"]["label_at"] = area[1] + part["y"]["label_down"]
            g = plot.draw_panel(parent, gid, part, series, area, 0, style)
            if "now" in part:
                low, high = plot.get_limits(part["x"])
                at = area[0] + p["inner_pad"] + (part["now"] - low) / (high - low) * (area[2] - 2 * p["inner_pad"])
                plot.add_path(g, f"M {at:.4f},{area[1]:.4f} v {area[3]:.4f}", f"now-{gid}", stroke=get_color(part.get("now_color", "#000000"), style), width=style["lines"]["strong"])
            entries = [(s["label"], s["color"], s["line"], s.get("dash")) for s in series if s.get("label")]
            if entries:
                plot.draw_key(parent, entries, area[0] + area[2] - half - 1, area[1] + half + 1 + part.get("key_down", 0), style,
                              area[0] + half + p["tick_length"] + 1 if part.get("key_left") else None, part.get("key_columns", 1))
        else:
            raise ValueError(f"unknown kind of part: {kind}")
        for text, dx, v in part.get("beside", []):
            plot.add_text(parent, text, area[0] + area[2] + dx, area[1] + (1 - v) * area[3] + 0.9, p["title_size"], style["font"]["family"], "middle")
