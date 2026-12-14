"""
Layout Module
=============

Panel arrangement from the note's ``layout`` value.

Accepted notations: ``RxC`` (``1x3``), ``nRmC`` (``1R3C``), panels per row
(``2+3``) and ``free`` (arranged by hand, refused here).

Key functions
-------------
:func:`parse_layout`
    Layout text to number of panels per row.
:func:`get_cells`
    Panel letters, left edges and widths, in mm.
:func:`even_height`
    Rounds a natural height up to the next allowed canvas height.

Dependencies
------------
    Standard library only: ``math``, ``re``.
"""

import math
import re


def parse_layout(text):
    """
    Parses a layout into panels per row.

    :param text: ``"1x3"``, ``"1R3C"`` or ``"2+3"``.
    :type text: str
    :returns: Number of panels in each row, top to bottom.
    :rtype: list of int
    :raises ValueError: If the notation is ``free``, empty or unknown.
    """
    s = str(text).strip().lower().replace(" ", "")
    m = re.fullmatch(r"(\d+)x(\d+)", s) or re.fullmatch(r"(\d+)r(\d+)c", s)
    if m:
        ls = [int(m.group(2))] * int(m.group(1))
    elif re.fullmatch(r"\d+(\+\d+)+", s):
        ls = [int(i) for i in s.split("+")]
    else:
        raise ValueError(f"layout cannot be computed: '{text}'")
    if not ls or min(ls) < 1:
        raise ValueError(f"layout has an empty row or column: '{text}'")
    return ls


def get_cells(layout, width, side, gap, lefts, right=0.0, ratios=None):
    """
    Computes the outer box (labels included) of every panel along x.

    Plot frames in a row get equal widths, so panels with narrower labels take
    less room. In a regular grid the frames also line up from row to row.

    :param layout: Layout text, see :func:`parse_layout`.
    :type layout: str
    :param width: Canvas width.
    :type width: float
    :param side: Clearance at the canvas sides.
    :type side: float
    :param gap: Space between neighbouring panels.
    :type gap: float
    :param lefts: Space left of each panel's frame line, in letter order.
    :type lefts: list of float
    :param right: Space right of each frame line.
    :type right: float
    :param ratios: Relative frame widths of the columns; equal if omitted.
    :type ratios: list of float or None
    :returns: One dict per panel with ``letter``, ``row``, ``x``, ``frame_x`` and ``frame_width``.
    :rtype: list of dict
    """
    rows = parse_layout(layout)
    if len(lefts) != sum(rows):
        raise ValueError(f"layout '{layout}' has {sum(rows)} panels, got {len(lefts)}")
    per_row = [lefts[sum(rows[:r]):sum(rows[: r + 1])] for r in range(len(rows))]
    if len(set(rows)) == 1:
        per_row = [[max(col) for col in zip(*per_row)]] * len(rows)
    cells = []
    for row, ls in enumerate(per_row):
        n = len(ls)
        if ratios and len(ratios) != n:
            raise ValueError(f"layout '{layout}' has {n} columns in a row, got {len(ratios)} ratios")
        share = [r / sum(ratios) for r in ratios] if ratios else [1 / n] * n
        free = width - 2 * side - (n - 1) * gap - sum(ls) - n * right
        x = side
        for left, part in zip(ls, share):
            w = free * part
            letter = chr(ord("a") + len(cells))
            cells.append({"letter": letter, "row": row, "x": x, "frame_x": x + left, "frame_width": w})
            x += left + w + right + gap
    return cells


def even_height(height, step):
    """
    Rounds a height up to a multiple of ``step``.

    :param height: Natural height.
    :type height: float
    :param step: Height step (2 gives even integers).
    :type step: int
    :returns: The canvas height.
    :rtype: int
    """
    return int(math.ceil(round(height / step, 6)) * step)
