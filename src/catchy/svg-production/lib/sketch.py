"""
Sketch Module
=============

Schematic plots: open axes with arrows over the standard background and gridlines.

Key classes
-----------
:class:`Sketch`
    One schematic plot with its own scales; draws curves, steps and labels.

Dependencies
------------
    ``numpy``.
"""

import numpy as np

from . import plot

GREEK = "Times New Roman"  # Times LT Std has no Greek letters


def add_symbol(parent, text, x, y, style, anchor="start", bar=False):
    """
    Adds a variable name in the schematic font; ``bar`` draws a line over its first letter.

    :param parent: Parent SVG element.
    :param text: Symbol, with ``_{...}`` for subscripts.
    :type text: str
    :param x: Horizontal position of the anchor.
    :type x: float
    :param y: Baseline.
    :type y: float
    :param style: Style table.
    :type style: dict
    :param anchor: SVG ``text-anchor``; a bar needs ``"start"``.
    :type anchor: str
    :param bar: Draw the overbar of an average.
    :type bar: bool
    """
    size = style["plot"]["axis_label_size"]
    family = GREEK if any("Α" <= c <= "ω" for c in text) else style["font"]["schematic_variable"]
    plot.add_text(parent, text, x, y, size, family, anchor, bold=True, italic=True)
    if bar:
        plot.add_path(parent, f"M {x + 0.3:.4f},{y - 2.1:.4f} h 1.1", stroke="#000000", width=0.2)


class Sketch:
    """
    One schematic plot.

    :param parent: Parent SVG element.
    :param name: Suffix of the group ids.
    :type name: str
    :param box: Axis lines box ``(x, y, width, height)``.
    :type box: tuple of float
    :param x: Limits of the horizontal scale.
    :type x: tuple of float
    :param y: Limits of the vertical scale.
    :type y: tuple of float
    :param style: Style table.
    :type style: dict
    :param kind: ``"plot"`` (axes left and bottom), ``"depth"`` (horizontal axis on top,
        vertical axis downwards) or ``"cross"`` (horizontal axis at zero, vertical axis
        with two arrows).
    :type kind: str
    :param grid_x: Positions of the vertical gridlines.
    :type grid_x: list
    :param pad: Inner padding: left, and below the lowest value.
    :type pad: tuple of float
    """

    def __init__(self, parent, name, box, x, y, style, kind="plot", grid_x=(), pad=(1.5, 1.0)):
        self.name, self.box, self.style, self.kind = name, box, style, kind
        self.xlim, self.ylim, self.pad, self.count = x, y, pad, 0
        p = style["plot"]
        x0, y0, w, h = box
        half = p["frame_stroke"] / 2
        self.left, self.right, self.base = x0 - half, x0 + w + half, y0 + h
        g = plot.add_group(parent, f"sketch-{name}")
        back, grid, self.guides, self.series, axes, self.labels = (
            plot.add_group(g, f"{n}-{name}") for n in ("background", "grid", "guides", "series", "axes", "labels")
        )
        top = y0 if kind == "depth" else y0 - half
        low = self.base if kind == "plot" else self.base + half
        plot.add_path(back, plot.rect_d(x0, top, self.right - x0, low - top), f"rect-{name}", fill=p["background"])
        for at in grid_x:
            plot.add_path(grid, f"M {self.fx(at):.4f},{top:.4f} V {low:.4f}", stroke=p["grid_color"], width=p["grid_stroke"])

        def axis(start, end, gid):
            plot.add_arrow(axes, start, end, f"{gid}-{name}", "#000000", p["frame_stroke"], style)

        if kind == "cross":
            zero = self.fy(0)
            axis((x0, zero), (self.right, zero), "axis-x")
            axis((x0, zero), (x0, y0 - half), "axis-up")
            axis((x0, zero), (x0, self.base + half), "axis-down")
        elif kind == "depth":
            axis((self.left, y0), (self.right, y0), "axis-x")
            axis((x0, y0), (x0, self.base + half), "axis-y")
        else:
            axis((self.left, self.base), (self.right, self.base), "axis-x")
            axis((x0, self.base), (x0, y0 - half), "axis-y")

    def fx(self, v):
        """Converts horizontal values to mm; the last 3 mm hold the arrowhead."""
        (a, b), (x0, _, w, _) = self.xlim, self.box
        return x0 + self.pad[0] + (np.asarray(v, float) - a) / (b - a) * (w - self.pad[0] - 3)

    def fy(self, v):
        """Converts vertical values to mm."""
        (a, b), (_, y0, _, h) = self.ylim, self.box
        u = (np.asarray(v, float) - a) / (b - a)
        if self.kind == "depth":
            return y0 + u * (h - 3)
        return y0 + h - self.pad[1] - u * (h - self.pad[1] - 1)

    def draw(self, d, color, line, fill=None, dash=None, zero=None, shade=None):
        """Adds one data line and, with ``fill``, the area between it and zero (``shade`` is its opacity)."""
        self.count += 1
        if fill:
            x1, x2, base = zero
            plot.add_path(self.series, f"{d} L {x2:.4f},{base:.4f} L {x1:.4f},{base:.4f} Z", f"area-{self.name}-{self.count}", fill=fill, opacity=shade)
        width = self.style["lines"][line]
        plot.add_path(self.series, d, f"curve-{self.name}-{self.count}", stroke=color, width=width,
                      join="miter" if line == "detailed" else "round", cap="butt" if dash else "square", dash=dash)

    def curve(self, points, color, line="smooth", fill=None, dash=None):
        """
        Draws a smooth curve through control points ``[x, y]``.

        In a ``"depth"`` plot the points are ``[depth, value]``.

        :param points: Control points, with increasing first value.
        :type points: list
        :param color: Line colour.
        :type color: str
        :param line: ``[lines]`` name.
        :type line: str
        :param fill: Colour of the area down to zero, or None.
        :type fill: str or None
        :param dash: Dash pattern, or None.
        :type dash: str or None
        """
        a, b = plot.sample_curve(points)
        px, py = (self.fx(b), self.fy(a)) if self.kind == "depth" else (self.fx(a), self.fy(b))
        tol = self.style["plot"]["curve_tolerance"]
        if self.kind == "depth":
            d, _ = plot.smooth_path(px, py, tol)
        else:
            corners = [points[i][0] for i in plot.get_corners(points)]
            d = plot.cornered_path(px, py, np.searchsorted(a, np.array(corners) - 1e-9), tol)
        self.draw(d, color, line, fill, dash, (px[0], px[-1], float(self.fy(0))) if fill else None)

    def steps(self, start, end, values, color, fill, span=None, line="detailed"):
        """Draws equal steps between ``start`` and ``end``, resting at zero over ``span``."""
        edges = np.linspace(start, end, len(values) + 1)
        a, b = span or (start, end)
        pts = [(a, 0), (start, 0)]
        for x1, x2, v in zip(edges[:-1], edges[1:], values):
            pts += [(x1, v), (x2, v)]
        xs, ys = np.array(pts + [(end, 0), (b, 0)], float).T
        px = self.fx(xs)
        self.draw(plot.line_path(px, self.fy(ys)), color, line, fill, None, (px[0], px[-1], float(self.fy(0))))

    def guide(self, x, y1, y2):
        """Adds a vertical auxiliary line at ``x`` between two values."""
        at = float(self.fx(x))
        plot.add_guide(self.guides, (at, float(self.fy(y1))), (at, float(self.fy(y2))), f"guide-{self.name}-{x}", self.style)

    def text(self, text, x, y, anchor="start", dx=0.0, dy=0.0):
        """Adds a short text at data position ``(x, y)``, moved by ``dx``, ``dy`` mm."""
        p = self.style["plot"]
        plot.add_text(self.labels, text, float(self.fx(x)) + dx, float(self.fy(y)) + dy, p["tick_label_size"], self.style["font"]["family"], anchor)

    def symbol(self, text, x, y, anchor="start", dx=0.0, dy=0.0, bar=False):
        """Adds a variable name at data position ``(x, y)``, moved by ``dx``, ``dy`` mm."""
        add_symbol(self.labels, text, float(self.fx(x)) + dx, float(self.fy(y)) + dy, self.style, anchor, bar)

    def name_axes(self, x=None, y=None, bar=0.0):
        """
        Names the axes at their arrow ends.

        :param x: Symbol of the horizontal axis, or None.
        :type x: str or None
        :param y: Symbol of the vertical axis, or None.
        :type y: str or None
        :param bar: Width of the vertical symbol when it has an overbar, 0 without one.
        :type bar: float
        """
        y0 = self.box[1]
        if x:
            line = float(self.fy(0)) if self.kind == "cross" else self.base
            at = y0 - 1 if self.kind == "depth" else line + 2.5
            add_symbol(self.labels, x, self.right - 0.2, at, self.style, "end")
        if y:
            at = self.base if self.kind == "depth" else y0 + 1.7
            if bar:
                add_symbol(self.labels, y, self.left - 1 - bar, at + 0.5, self.style, bar=True)
            else:
                add_symbol(self.labels, y, self.left - 1, at, self.style, "end")
