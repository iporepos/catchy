"""
Plot Module
===========

Builds data-based plot panels (closed frames) as editable SVG elements.

Distances come from ``style.toml``. Ticks start exactly at the inner edge of
the frame stroke. All lines and boxes are emitted as ``<path>``, text stays
live with inline style.

Key functions
-------------
:func:`text_width`
    Rendered width of a string, from the installed font file.
:func:`left_block`
    Space needed left of a frame for the hang, the y label and tick labels.
:func:`xlabel_drop`
    Distance from a frame line down to the x label baseline.
:func:`draw_panel`
    One panel: background, grid, series, frame, ticks and labels.
:func:`draw_placeholder`
    Magenta border around the area reserved for a manual drawing.
:func:`add_title`
    Panel letter and title above an area.
:func:`add_arrow`
    Straight arrow with the standard head.
:func:`add_guide`
    Dashed auxiliary line.
:func:`add_measure`
    Measurement line with open arrowheads.
:func:`draw_key`
    Colour key inside a panel.
:func:`sample_curve`
    Dense samples of a smooth curve through a few control points.
:func:`smooth_path`
    Bezier path through a data curve, within a tolerance.

Dependencies
------------
    ``lxml``, ``numpy``, ``Pillow``.
"""

import os
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
from lxml import etree
from PIL import ImageFont

NS = "http://www.w3.org/2000/svg"
CAP = 0.72  # cap and digit height of Helvetica LT Std, in em
ASCENT = 0.74  # top of the tallest title letters, in em
DESCENT = 0.22  # depth of letters like p and g, in em
SUPER_TOP = 0.88  # top of a raised exponent, in em
MINUS = "\u2212"  # true minus sign, never the hyphen


@lru_cache
def get_font(family, weight="Roman"):
    """
    Loads a font file from the system or user font folder.

    :param family: Font family, e.g. ``"Helvetica LT Std"``.
    :type family: str
    :param weight: ``"Roman"`` or ``"Bold"``.
    :type weight: str
    :returns: The font at 1000 units per em.
    :rtype: PIL.ImageFont.FreeTypeFont
    :raises FileNotFoundError: If the font is not installed.
    """
    for root, sub in (("WINDIR", "Fonts"), ("LOCALAPPDATA", "Microsoft/Windows/Fonts")):
        p = Path(os.environ.get(root, "")) / sub / f"{family} {weight}.otf"
        if p.is_file():
            return ImageFont.truetype(str(p), 1000)
    raise FileNotFoundError(f"font not installed: {family} {weight}")


def text_width(text, size, family):
    """
    Measures a string; ``^{...}`` and ``_{...}`` parts count at 65% size.

    :param text: String to measure.
    :type text: str
    :param size: Font size.
    :type size: float
    :param family: Font family.
    :type family: str
    :returns: Width in the units of ``size``.
    :rtype: float
    """
    font = get_font(family)
    parts = re.split(r"[\^_]\{([^}]*)\}", text)
    return sum(font.getlength(s) * (0.65 if i % 2 else 1) for i, s in enumerate(parts)) * size / 1000


def add_group(parent, gid):
    """Adds a named group and returns it."""
    return etree.SubElement(parent, f"{{{NS}}}g", id=gid)


def add_path(parent, d, pid=None, fill="none", stroke="none", width=None, join="miter", cap="butt", dash=None, opacity=None):
    """
    Adds a path with inline style and returns it; data lines use ``cap="square"``.

    A ``fill`` with eight digits (``#rrggbbaa``) carries its own opacity.
    """
    if len(fill) == 9 and fill.startswith("#"):
        fill, opacity = fill[:7], round(int(fill[7:], 16) / 255, 3)
    style = f"fill:{fill};stroke:{stroke}"
    if width is not None:
        style += f";stroke-width:{width};stroke-linecap:{cap};stroke-linejoin:{join}"
    if dash:
        style += f";stroke-dasharray:{dash}"
    if opacity is not None:
        style += f";fill-opacity:{opacity}"
    el = etree.SubElement(parent, f"{{{NS}}}path", d=d, style=style)
    if pid:
        el.set("id", pid)
    return el


def add_text(parent, text, x, y, size, family, anchor="start", bold=False, rotate=False, italic=False):
    """
    Adds live text with inline style, optionally rotated 90 degrees to read upwards.

    Exponents are marked as ``^{...}`` (``"g m^{−3}"``) and subscripts as ``_{...}``;
    both become live tspans.
    """
    style = (
        f"font-family:'{family}';font-size:{size}px;font-style:{'italic' if italic else 'normal'};"
        f"font-weight:{'bold' if bold else 'normal'};text-anchor:{anchor};fill:#000000;stroke:none"
    )
    el = etree.SubElement(parent, f"{{{NS}}}text", style=style)
    if rotate:
        el.set("transform", "rotate(-90)")
        x, y = -y, x
    el.set("x", f"{x:.4f}")
    el.set("y", f"{y:.4f}")
    parts = re.split(r"([\^_])\{([^}]*)\}", text)
    el.text = parts[0]
    for i in range(1, len(parts), 3):
        shift = "super" if parts[i] == "^" else "sub"
        sup = etree.SubElement(el, f"{{{NS}}}tspan", style=f"font-size:65%;baseline-shift:{shift}")
        sup.text, sup.tail = parts[i + 1], parts[i + 2]
    return el


def rect_d(x, y, w, h):
    """Returns the path data of a rectangle."""
    return f"M {x:.4f},{y:.4f} H {x + w:.4f} V {y + h:.4f} H {x:.4f} Z"


def line_path(x, y):
    """Returns straight-segment path data, for jagged or coarse series."""
    return "M " + " L ".join(f"{a:.4f},{b:.4f}" for a, b in zip(x, y))


def get_corners(points):
    """Returns the indices of control points between a flat stretch and a sloping one."""
    y = [p[1] for p in points]
    return [i for i in range(1, len(y) - 1) if (y[i] == y[i - 1]) != (y[i] == y[i + 1])]


def cornered_path(x, y, corners, tol):
    """Builds one path, smooth between the given corner indices and straight where flat."""
    cuts, d = [0, *corners, len(x) - 1], ""
    for a, b in zip(cuts[:-1], cuts[1:]):
        px, py = x[a : b + 1], y[a : b + 1]
        if np.ptp(py) < 1e-9:
            part = line_path(px[[0, -1]], py[[0, -1]])
        else:
            part, _ = smooth_path(px, py, tol)
        d += part if not d else part[part.index(" ", 2):]  # drop the repeated start point
    return d


def sample_curve(points, n=40):
    """
    Samples a smooth curve through control points, without overshoot between them.

    Monotone cubic interpolation (Fritsch-Carlson), for schematic curves. Where a
    flat stretch meets a rising or falling one, the curve keeps a corner, see
    :func:`get_corners`.

    :param points: Control points ``(x, y)`` with increasing x.
    :type points: list
    :param n: Samples per interval.
    :type n: int
    :returns: The ``x`` and ``y`` samples, control points included.
    :rtype: tuple of numpy.ndarray
    """
    corners = get_corners(points)
    if corners:
        cuts = [0, *corners, len(points) - 1]
        parts = [sample_curve(points[a : b + 1], n) for a, b in zip(cuts[:-1], cuts[1:])]
        return tuple(np.concatenate([parts[0][k]] + [q[k][1:] for q in parts[1:]]) for k in (0, 1))
    x, y = np.array(points, float).T
    h, d = np.diff(x), np.diff(y) / np.diff(x)
    if (h <= 0).any():
        raise ValueError("control points need increasing x")
    m = np.r_[d[0], np.zeros(len(x) - 2), d[-1]]
    for i in range(1, len(x) - 1):
        if d[i - 1] * d[i] > 0:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    xs = np.unique(np.concatenate([np.linspace(a, b, n + 1) for a, b in zip(x[:-1], x[1:])]))
    k = np.clip(np.searchsorted(x, xs, side="right") - 1, 0, len(h) - 1)
    u = (xs - x[k]) / h[k]
    ys = (
        (2 * u**3 - 3 * u**2 + 1) * y[k]
        + (u**3 - 2 * u**2 + u) * h[k] * m[k]
        + (3 * u**2 - 2 * u**3) * y[k + 1]
        + (u**3 - u**2) * h[k] * m[k + 1]
    )
    return xs, ys


def smooth_path(x, y, tol):
    """
    Fits a chain of Bezier segments to a densely sampled curve.

    The curve is followed along its length, so steep and vertical parts are
    allowed. Nodes are added until the largest error is below ``tol``.

    :param x: Horizontal positions, in drawing order.
    :type x: numpy.ndarray
    :param y: Vertical positions.
    :type y: numpy.ndarray
    :param tol: Largest accepted error.
    :type tol: float
    :returns: The path data and its largest error.
    :rtype: tuple of (str, float)
    """
    step = np.hypot(np.diff(x), np.diff(y))
    keep = np.r_[True, step > 1e-9]
    xy = np.column_stack([x, y])[keep]
    s = np.r_[0, np.cumsum(step[step > 1e-9])]
    if len(xy) < 3:
        return line_path(*xy.T), 0.0
    slope = np.gradient(xy, s, axis=0)
    for n in range(4, 400, 4):
        i = np.unique(np.searchsorted(s, np.linspace(0, s[-1], n)).clip(0, len(s) - 1))
        p, m, h = xy[i], slope[i], np.diff(s[i])
        k = np.clip(np.searchsorted(s[i], s, side="right") - 1, 0, len(h) - 1)
        u, hk = ((s - s[i][k]) / h[k])[:, None], h[k][:, None]
        fit = (
            (2 * u**3 - 3 * u**2 + 1) * p[k]
            + (u**3 - 2 * u**2 + u) * hk * m[k]
            + (3 * u**2 - 2 * u**3) * p[k + 1]
            + (u**3 - u**2) * hk * m[k + 1]
        )
        err = float(np.hypot(*(fit - xy).T).max())
        if err <= tol:
            break
    d = f"M {p[0][0]:.4f},{p[0][1]:.4f}"
    for j in range(len(h)):
        a, b, c = p[j] + m[j] * h[j] / 3, p[j + 1] - m[j + 1] * h[j] / 3, p[j + 1]
        d += f" C {a[0]:.4f},{a[1]:.4f} {b[0]:.4f},{b[1]:.4f} {c[0]:.4f},{c[1]:.4f}"
    return d, err


def clip_curve(x, y, ax, ay):
    """
    Cuts a curve at the axis limits, ending it exactly on the limit.

    :param x: Data x values.
    :type x: numpy.ndarray
    :param y: Data y values.
    :type y: numpy.ndarray
    :param ax: X axis table.
    :type ax: dict
    :param ay: Y axis table.
    :type ay: dict
    :returns: The pieces inside the limits, as ``(x, y)`` pairs.
    :rtype: list of tuple
    """
    pts = np.column_stack([x, y]).astype(float)
    (x0, x1), (y0, y1) = (sorted(get_limits(a)) for a in (ax, ay))
    lo, hi = np.array([x0, y0]), np.array([x1, y1])
    eps = (hi - lo) * 1e-9
    pieces, run = [], []
    for a, b in zip(pts[:-1], pts[1:]):
        t0, t1 = 0.0, 1.0
        for k in (0, 1):
            d = b[k] - a[k]
            if d == 0:
                if not lo[k] - eps[k] <= a[k] <= hi[k] + eps[k]:
                    t1 = -1.0
                continue
            q = sorted(((lo[k] - eps[k] - a[k]) / d, (hi[k] + eps[k] - a[k]) / d))
            t0, t1 = max(t0, q[0]), min(t1, q[1])
        if t0 > t1:
            continue
        if t0 > 0 or not run:
            run = [a + t0 * (b - a)]
            pieces.append(run)
        run.append(a + t1 * (b - a))
        if t1 < 1:
            run = []
    return [tuple(np.array(q).T) for q in pieces]


def get_ticks(axis):
    """
    Returns tick values and labels of an axis table (``min``, ``max``, ``step``, ``decimals``).

    ``labels`` replaces the numbers with given texts, one per step from ``min``.

    :param axis: Axis table from the figure's ``.toml``.
    :type axis: dict
    :returns: Pairs of value and label.
    :rtype: list of tuple
    """
    if "labels" in axis:
        return [(axis["min"] + i * axis["step"], s) for i, s in enumerate(axis["labels"])]
    n = round((axis["max"] - axis["min"]) / axis["step"])
    values = [axis["min"] + i * axis["step"] for i in range(n + 1)]
    return [(v, "0" if abs(v) < 1e-12 else f"{v:.{axis.get('decimals', 0)}f}".replace("-", MINUS)) for v in values]


def tick_label_reach(axis, style):
    """
    Computes how far the widest y tick label reaches left of the frame line centre.

    :param axis: Y axis table.
    :type axis: dict
    :param style: Style table.
    :type style: dict
    :returns: Distance to the ink of the label.
    :rtype: float
    """
    p = style["plot"]
    font = get_font(style["font"]["family"])
    ink = max(font.getlength(s) - font.getbbox(s, anchor="ls")[0] for _, s in get_ticks(axis))
    return p["frame_stroke"] / 2 + p["tick_label_offset"] + ink * p["tick_label_size"] / 1000


def xlabel_drop(axis, style):
    """
    Computes the distance from the frame line centre down to the x label baseline.

    :param axis: X axis table.
    :type axis: dict
    :param style: Style table.
    :type style: dict
    :returns: Distance to the baseline.
    :rtype: float
    """
    p = style["plot"]
    ticks = p["frame_stroke"] / 2 + p["tick_label_offset"] + CAP * p["tick_label_size"]
    if not axis["label"]:
        return ticks
    top = SUPER_TOP if "^{" in axis["label"] else ASCENT
    return ticks + p["axis_label_gap"] + top * p["axis_label_size"]


def get_limits(axis):
    """Returns the data limits of an axis: ``range`` if given, else first and last tick."""
    return tuple(axis.get("range", (axis["min"], axis["max"])))


def left_block(axis, style):
    """
    Computes the space from a panel's left edge to the centre of its frame line.

    Includes ``title_hang``, the blank column below the hanging panel letter.

    :param axis: Y axis table.
    :type axis: dict
    :param style: Style table.
    :type style: dict
    :returns: Width of the block.
    :rtype: float
    """
    p = style["plot"]
    # without a hang there is no blank column to take the raised exponents
    top = SUPER_TOP if "^{" in axis["label"] and not p["title_hang"] else ASCENT
    label = (top + DESCENT) * p["axis_label_size"] + p["axis_label_gap"] if axis["label"] else 0
    return p["title_hang"] + label + tick_label_reach(axis, style)


def draw_panel(parent, letter, panel, series, box, left, style):
    """
    Draws one panel. Without a ``title`` the panel letter is not drawn either.
    With ``schematic = true`` the frame is open and both axes end in arrows.

    :param parent: Parent SVG element.
    :param letter: Panel letter.
    :type letter: str
    :param panel: Panel table (``title``, ``x``, ``y``). ``pad`` in ``y`` replaces the inner
        padding below and above (mm), for data that rest on the frame.
    :type panel: dict
    :param series: Dicts with ``id``, ``x``, ``y``, ``color`` and ``line`` (a ``[lines]`` name),
        optionally ``dash``, ``straight``, ``fill`` (closed area instead of a line),
        ``shade`` (opacity of a fill from the line down to zero; ``shade_color`` gives it another colour) and ``marker`` (points instead of a line, with
        an optional ``radius`` in mm);
        drawn in order.
    :type series: list of dict
    :param box: Frame line box ``(x, y, width, height)``.
    :type box: tuple of float
    :param left: Left edge of the whole panel, labels included.
    :type left: float
    :param style: Style table.
    :type style: dict
    :returns: The panel group.
    """
    p, family = style["plot"], style["font"]["family"]
    x0, y0, w, h = box
    pad, half = p["inner_pad"], p["frame_stroke"] / 2
    ax, ay = panel["x"], panel["y"]
    (ax0, ax1), (ay0, ay1) = get_limits(ax), get_limits(ay)
    below, above = ay.get("pad", (pad, pad))

    def fx(v):
        return x0 + pad + (v - ax0) / (ax1 - ax0) * (w - 2 * pad)

    def fy(v):
        return y0 + h - below - (v - ay0) / (ay1 - ay0) * (h - below - above)

    g = add_group(parent, f"plot-{letter}")
    add_path(g, rect_d(x0, y0, w, h), f"background-{letter}", fill=p["background"])
    grid = add_group(g, f"grid-{letter}")
    data = add_group(g, f"series-{letter}")
    axes = add_group(g, f"axes-{letter}")
    ticks = add_group(g, f"ticks-{letter}")
    labels = add_group(g, f"labels-{letter}")

    for s in series:
        if s.get("marker"):
            r = s.get("radius", style["lines"]["point_radius"])
            d = " ".join(
                f"M {a - r:.4f},{b:.4f} a {r},{r} 0 1 0 {2 * r},0 a {r},{r} 0 1 0 {-2 * r},0 Z"
                for a, b in zip(fx(s["x"]), fy(s["y"]))
            )
            add_path(data, d, f"series-{s['id']}-{letter}", fill=s["color"])
            continue
        if s.get("fill"):
            add_path(data, line_path(fx(s["x"]), fy(s["y"])) + " Z", f"series-{s['id']}-{letter}", fill=s["color"])
            continue
        for n, (x, y) in enumerate(clip_curve(s["x"], s["y"], ax, ay)):
            if s.get("straight"):
                d = line_path(fx(x), fy(y))
            elif s.get("corners"):
                d = cornered_path(fx(x), fy(y), np.searchsorted(x, np.array(s["corners"]) - 1e-9), p["curve_tolerance"])
            else:
                d, _ = smooth_path(fx(x), fy(y), p["curve_tolerance"])
            if s.get("shade") or s.get("shade_color"):
                zero = fy(0)
                add_path(data, f"{d} L {fx(x[-1]):.4f},{zero:.4f} L {fx(x[0]):.4f},{zero:.4f} Z", f"shade-{s['id']}-{letter}" + (f"-{n + 1}" if n else ""), fill=s.get("shade_color", s["color"]), opacity=s.get("shade"))
            add_path(data, d, f"series-{s['id']}-{letter}" + (f"-{n + 1}" if n else ""), stroke=s["color"],
                     width=style["lines"][s["line"]], join="round", cap="square", dash=s.get("dash"))

    if panel.get("schematic"):
        add_arrow(axes, (x0 - half, y0 + h), (x0 + w + half, y0 + h), f"axis-x-{letter}", "#000000", p["frame_stroke"], style)
        add_arrow(axes, (x0, y0 + h), (x0, y0 - half), f"axis-y-{letter}", "#000000", p["frame_stroke"], style)
    else:
        add_path(axes, rect_d(x0, y0, w, h), f"frame-{letter}", stroke="#000000", width=p["frame_stroke"])

    base, size, cap = y0 + h, p["tick_label_size"], CAP * p["tick_label_size"]
    for v, s in get_ticks(ax):
        x = fx(v)
        add_path(grid, f"M {x:.4f},{y0:.4f} V {base:.4f}", stroke=p["grid_color"], width=p["grid_stroke"])
        add_path(ticks, f"M {x:.4f},{base - half:.4f} v {-p['tick_length']}", stroke="#000000", width=p["tick_stroke"])
        if s:
            add_text(labels, s, x, base + half + p["tick_label_offset"] + cap, size, family, "middle")
    for v, s in get_ticks(ay):
        y = fy(v)
        add_path(grid, f"M {x0:.4f},{y:.4f} H {x0 + w:.4f}", stroke=p["grid_color"], width=p["grid_stroke"])
        add_path(ticks, f"M {x0 + half:.4f},{y:.4f} h {p['tick_length']}", stroke="#000000", width=p["tick_stroke"])
        if s:
            add_text(labels, s, x0 - half - p["tick_label_offset"], y + cap / 2, size, family, "end")

    content = left + p["title_hang"]
    yl = x0 - tick_label_reach(ay, style) - p["axis_label_gap"] - DESCENT * p["axis_label_size"]
    title_y = y0 - half - p["letter_offset"] - DESCENT * p["title_size"]
    if ax["label"]:
        add_text(labels, ax["label"], x0 + w / 2, base + xlabel_drop(ax, style), p["axis_label_size"], family, "middle")
    if ay["label"]:
        add_text(labels, ay["label"], yl, ay.get("label_at", y0 + h / 2), p["axis_label_size"], family, "middle", rotate=True)
    if panel.get("title"):
        add_text(labels, letter, left, title_y, p["letter_size"], family, bold=True)
        add_text(labels, panel["title"], content, title_y, p["title_size"], family)
    for text, x, y in panel.get("notes", []):
        add_text(labels, text, fx(x), fy(y), p["tick_label_size"], family, "middle")
    if panel.get("name"):
        right = panel.get("name_side", "left") == "right"
        x = x0 + w - half - 1 if right else x0 + half + p["tick_length"] + 1
        y = y0 + half + 1 + CAP * p["axis_label_size"]
        add_text(labels, panel["name"], x, y, p["axis_label_size"], family, "end" if right else "start")
    return g


def add_title(parent, letter, title, left, top, style):
    """Adds the panel letter and title above an area whose outer top edge is ``top``."""
    p, family = style["plot"], style["font"]["family"]
    y = top - p["letter_offset"] - DESCENT * p["title_size"]
    add_text(parent, letter, left, y, p["letter_size"], family, bold=True)
    add_text(parent, title, left + p["title_hang"], y, p["title_size"], family)


def add_arrow(parent, start, end, gid, color, width, style):
    """
    Adds a straight arrow as a group: shaft and filled head of the standard size.

    :param parent: Parent SVG element.
    :param start: Start point ``(x, y)``.
    :type start: tuple of float
    :param end: Tip of the arrow ``(x, y)``.
    :type end: tuple of float
    :param gid: Group id.
    :type gid: str
    :param color: Colour of shaft and head.
    :type color: str
    :param width: Shaft width.
    :type width: float
    :param style: Style table (``arrow_base`` and ``arrow_body`` in ``[lines]``).
    :type style: dict
    :returns: The arrow group.
    """
    half, body = style["lines"]["arrow_base"] / 2, style["lines"]["arrow_body"]
    a, b = np.array(start, float), np.array(end, float)
    u = (b - a) / np.hypot(*(b - a))
    side, cut = np.array([-u[1], u[0]]) * half, u * body * 0.9
    g = add_group(parent, gid)
    add_path(g, line_path(*zip(a, b - cut)), stroke=color, width=width)
    add_path(g, line_path(*zip(b, b - u * body + side, b - u * body - side)) + " Z", fill=color)
    return g


def add_guide(parent, start, end, pid, style):
    """Adds a dashed auxiliary line between two points and returns it."""
    s = style["guides"]
    return add_path(parent, line_path(*zip(start, end)), pid, stroke=s["guide_color"],
                    width=s["guide_stroke"], cap="round", dash=s["guide_dash"])


def add_measure(parent, start, end, gid, style):
    """
    Adds a measurement line between two auxiliary lines, as a group.

    The tips of the open arrowheads stop ``measure_gap`` short of both points.

    :param parent: Parent SVG element.
    :param start: Point ``(x, y)`` on the first auxiliary line.
    :type start: tuple of float
    :param end: Point ``(x, y)`` on the second auxiliary line.
    :type end: tuple of float
    :param gid: Group id.
    :type gid: str
    :param style: Style table (``[guides]``).
    :type style: dict
    :returns: The group.
    """
    s = style["guides"]
    a, b = np.array(start, float), np.array(end, float)
    u = (b - a) / np.hypot(*(b - a))
    a, b, back = a + u * s["measure_gap"], b - u * s["measure_gap"], u * s["measure_head"]
    side = np.array([-back[1], back[0]])
    g = add_group(parent, gid)
    for pts in ((a, b), (a + back + side, a, a + back - side), (b - back + side, b, b - back - side)):
        add_path(g, line_path(*zip(*pts)), stroke=s["measure_color"], width=s["measure_stroke"], cap="round")
    return g


def draw_placeholder(parent, letter, panel, box, left, style):
    """
    Draws the panel letter, the title and a magenta border for a manual drawing.

    :param parent: Parent SVG element.
    :param letter: Panel letter.
    :type letter: str
    :param panel: Panel table (``title``).
    :type panel: dict
    :param box: Reserved area, border included ``(x, y, width, height)``.
    :type box: tuple of float
    :param left: Left edge of the whole panel.
    :type left: float
    :param style: Style table.
    :type style: dict
    :returns: The panel group.
    """
    (x, y, w, h), stroke = box, style["plot"]["frame_stroke"]
    g = add_group(parent, f"plot-{letter}")
    d = rect_d(x + stroke / 2, y + stroke / 2, w - stroke, h - stroke)
    add_path(add_group(g, f"placeholder-{letter}"), d, stroke="#ff00ff", width=stroke)
    if panel.get("title"):
        add_title(g, letter, panel["title"], left, y, style)
    return g


def draw_key(parent, entries, right, top, style, left=None, columns=1, header=None):
    """
    Draws a colour key, filled row by row.

    :param parent: Parent SVG element.
    :param entries: Label, colour, ``[lines]`` name, and optionally dash and whether to draw a box (a well) instead of a line.
    :type entries: list of tuple
    :param right: Right edge of the key, used when ``left`` is None.
    :type right: float
    :param top: Top edge of the key.
    :type top: float
    :param style: Style table.
    :type style: dict
    :param left: Left edge of the key.
    :type left: float or None
    :param columns: Number of columns.
    :type columns: int
    :param header: Text above the entries.
    :type header: str or None
    :returns: The key group.
    """
    p, family = style["plot"], style["font"]["family"]
    size, sample = p["tick_label_size"], p["key_length"] + 1
    g = add_group(parent, f"key-{parent.get('id')}")
    widths = [max(text_width(e[0], size, family) for e in entries[c::columns]) + sample for c in range(columns)]
    total = sum(widths) + 3 * (columns - 1)
    if header:
        total = max(total, text_width(header, size, family))
    x0 = left if left is not None else right - total
    y = top + CAP * size
    if header:
        add_text(g, header, x0, y, size, family)
        y += p["key_spacing"]
    for i, (s, color, line, *dash) in enumerate(entries):
        row, c = divmod(i, columns)
        x, yi = x0 + sum(widths[:c]) + 3 * c, y + row * p["key_spacing"]
        if len(dash) > 1 and dash[1]:
            add_path(g, rect_d(x + p["key_length"] / 2 - 0.35, yi - CAP * size, 0.7, CAP * size), stroke=color, width=style["lines"][line])
        else:
            add_path(g, f"M {x:.4f},{yi - CAP * size / 2:.4f} h {p['key_length']}", stroke=color,
                     width=style["lines"][line], cap="square", dash=dash[0] if dash else None)
        add_text(g, s, x + sample, yi, size, family)
    return g
