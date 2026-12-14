"""
C12-mtx-dynamics
================

Rainfall, outflow and water table during a hillslope experiment.

The 3D views are drawn here, from the terrain of the authors and the ``wells.csv`` written by
``make_data.py``. The water table is made of flat triangles between the wells, cut where it
meets the base.

Usage
-----
::

    python make_data.py --config parameters.toml
    python trace.py --config parameters.toml
    python figure.py --config parameters.toml
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from contourpy import contour_generator
from scipy import ndimage
from scipy.interpolate import LinearNDInterpolator, RegularGridInterpolator
from scipy.spatial import Delaunay
from shapely.geometry import MultiPoint, Polygon
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lib import config as cfg, figure, io, parts, plot


def get_base(v, values):
    """Returns the function ``base(x, y)`` with the height of the base under the soil (m)."""
    rows, cols = v["shape"]
    # cell centres; the first row is the upper end of the slope
    x, y = (np.arange(rows) + 0.5) * v["cell"], (np.arange(cols) - (cols - 1) / 2) * v["cell"]
    grid = values.reshape(rows, cols)[::-1] - v["datum"]
    f = RegularGridInterpolator((x, y), grid, bounds_error=False, fill_value=None)
    return lambda a, b: f(np.column_stack([np.ravel(a), np.ravel(b)])).reshape(np.shape(a))


def draw_view(parent, letter, v, box, style, base, wells):
    """
    Draws the hillslope and its water table in 3D (parallel projection).

    :param parent: Panel group.
    :param letter: Panel letter.
    :type letter: str
    :param v: ``[view]`` table.
    :type v: dict
    :param box: Space for the view ``(x, y, width, height)``.
    :type box: tuple of float
    :param style: Style table.
    :type style: dict
    :param base: Function returned by :func:`get_base`.
    :type base: callable
    :param wells: Wells of this panel.
    :type wells: pandas.DataFrame
    """
    p, lines, family = style["plot"], style["lines"], style["font"]["family"]
    c = {k: parts.get_color(s, style) for k, s in v["colors"].items()}
    long, half = v["length"], v["width"] / 2
    ax, ay, az = (np.array(v[k]) for k in ("axis_x", "axis_y", "axis_z"))
    root = plot.add_group(parent, f"view-{letter}")
    g = {k: plot.add_group(root, f"{k}-{letter}3d") for k in ("soil", "base", "water", "edges", "ticks", "labels")}

    def raw(x, y, z):
        x, y, z = np.broadcast_arrays(*(np.asarray(q, float) for q in (x, y, z)))
        return tuple((long - x) * ax[i] + (y + half) * ay[i] + z * az[i] for i in (0, 1))

    # scale that fits the block between the labels
    thick = v["soil"] * v["stretch"]
    cx, cy = np.meshgrid([0, long], [-half, half])
    corners = [raw(cx, cy, z) for z in (np.zeros((2, 2)), base(cx, cy) + thick)]
    px, py = (np.concatenate([q[i].ravel() for q in corners]) for i in (0, 1))
    ml, mr, mb = v["margin_left"], v["margin_right"], v["margin_bottom"]
    scale = min((box[2] - ml - mr) / np.ptp(px), (box[3] - mb) / np.ptp(py))
    ox, oy = box[0] + ml - px.min() * scale, box[1] + box[3] - mb - py.max() * scale

    def to(x, y, z):
        a, b = raw(x, y, z)
        return ox + a * scale, oy + b * scale

    def close(points):
        return plot.line_path(*(np.concatenate([q[i] for q in points]) for i in (0, 1))) + " Z"

    sx, sy = np.linspace(0, long, 61), np.linspace(-half, half, 45)

    def along(y, dz=0.0):
        return to(sx, y, base(sx, np.full_like(sx, y)) + dz)

    def across(x, dz=0.0):
        return to(x, sy, base(np.full_like(sy, x), sy) + dz)

    def back(q):
        return tuple(i[::-1] for i in q)

    # soil: the two walls behind the block
    plot.add_path(g["soil"], close([along(half), back(along(half, thick))]), f"soil-side-{letter}", fill=c["soil"])
    plot.add_path(g["soil"], close([across(long), back(across(long, thick))]), f"soil-end-{letter}", fill=c["soil_end"])
    # base: its surface with a mesh, and the two cut faces
    plot.add_path(g["base"], close([back(along(-half)), across(0), along(half), back(across(long))]), f"base-{letter}", fill=c["base"])
    for x in np.arange(v["mesh"], long, v["mesh"]):
        plot.add_path(g["base"], plot.smooth_path(*across(x), p["curve_tolerance"])[0], f"mesh-x{x:g}-{letter}", stroke=c["mesh"], width=v["mesh_stroke"])
    for y in np.arange(-np.floor(half), half, v["mesh"]):
        plot.add_path(g["base"], plot.smooth_path(*along(y), p["curve_tolerance"])[0], f"mesh-y{y:g}-{letter}", stroke=c["mesh"], width=v["mesh_stroke"])
    plot.add_path(g["base"], close([along(-half), to([long, 0], -half, 0)]), f"cut-side-{letter}", fill=c["cut"])
    plot.add_path(g["base"], close([across(0), to(0, [half, -half], 0)]), f"cut-toe-{letter}", fill=c["cut_toe"])

    # water table: flat triangles between the wells
    wx, wy = wells["x_m"].to_numpy(), wells["y_m"].to_numpy()
    wz = base(wx, wy) + v["stretch"] * wells["water_m"].to_numpy()
    mesh = Delaunay(np.column_stack([wx, wy]))
    table = LinearNDInterpolator(mesh, wz)
    inside = np.array(raw(wx.mean(), wy.mean(), 0))
    for n, (i, j) in enumerate(mesh.convex_hull, 1):
        # only the faces towards the reader: those with the water behind them on the page
        (x1, y1), (x2, y2) = (raw(wx[k], wy[k], 0) for k in (i, j))
        if y1 + (inside[0] - x1) * (y2 - y1) / (x2 - x1) < inside[1]:
            continue
        t = np.linspace(0, 1, 121)
        x, y = wx[i] + t * (wx[j] - wx[i]), wy[i] + t * (wy[j] - wy[i])
        top, low = wz[i] + t * (wz[j] - wz[i]), base(x, y)
        wet = np.flatnonzero(top > low)
        for run in np.split(wet, np.flatnonzero(np.diff(wet) > 1) + 1):
            if len(run) > 1:
                plot.add_path(g["water"], close([to(x[run], y[run], top[run]), back(to(x[run], y[run], low[run]))]), f"water-face-{n}-{letter}", fill=c["water_face"])
    # cut where the table meets the base, then at the straight lines between the outer wells
    hull = MultiPoint(np.column_stack([wx, wy])).convex_hull
    middle = np.array(hull.centroid.coords[0])

    def height(q):
        return table(middle + (np.asarray(q) - middle) * (1 - 1e-6))

    gx, gy = np.arange(0, long + 0.01, 0.1), np.arange(-half, half + 0.01, 0.1)
    mx, my = np.meshgrid(gx, gy)
    depth = table(mx, my) - base(mx, my)
    near = ndimage.distance_transform_edt(np.isnan(depth), return_distances=False, return_indices=True)
    shapes, offsets = contour_generator(gx, gy, depth[tuple(near)], fill_type="OuterOffset").filled(0, np.inf)
    wet = unary_union([Polygon(q[o[0]:o[1]], [q[a:b] for a, b in zip(o[1:-1], o[2:])]).buffer(0) for q, o in zip(shapes, offsets)])
    wet = wet.intersection(hull)
    for n, shape in enumerate((q for q in getattr(wet, "geoms", [wet]) if q.area > 0.01), 1):
        rings = [np.array(r.coords) for r in (shape.exterior, *shape.interiors)]
        d = " ".join(plot.line_path(*to(r[:, 0], r[:, 1], height(r))) + " Z" for r in rings)
        plot.add_path(g["water"], d, f"water-{n}-{letter}", fill=c["water"], stroke=c["water_line"], width=lines["noisy"], join="round")
    edges = {tuple(sorted((s[i], s[j]))) for s in mesh.simplices for i, j in ((0, 1), (1, 2), (0, 2))} - {tuple(sorted(e)) for e in mesh.convex_hull}
    for n, (i, j) in enumerate(sorted(edges), 1):
        t = np.linspace(0, 1, 201)
        x, y, z = (q[i] + t * (q[j] - q[i]) for q in (wx, wy, wz))
        wet = np.flatnonzero(z > base(x, y))
        if len(wet) > 1:
            ends = wet[[0, -1]]
            plot.add_path(g["water"], plot.line_path(*to(x[ends], y[ends], z[ends])), f"water-edge-{n}-{letter}", stroke=c["water_line"], width=v["mesh_stroke"])
    r = v["well_radius"]
    for a, b in zip(*(q[wells["water_m"] > 0] for q in to(wx, wy, wz))):
        plot.add_path(g["water"], f"M {a - r:.4f},{b:.4f} a {r},{r} 0 1 0 {2 * r},0 a {r},{r} 0 1 0 {-2 * r},0 Z", fill=c["water_line"])

    # outline of the soil block and the base
    for name, q in (("rim-front", along(-half, thick)), ("rim-back", along(half, thick)), ("rim-toe", across(0, thick)), ("rim-end", across(long, thick)),
                    ("base-front", along(-half)), ("base-back", along(half)), ("base-toe", across(0)), ("base-end", across(long))):
        plot.add_path(g["edges"], plot.smooth_path(*q, p["curve_tolerance"])[0], f"{name}-{letter}", stroke=c["outline"], width=lines["noisy"], join="round", cap="round")
    for n, (x, y) in enumerate(((long, half), (long, -half), (0, -half), (0, half)), 1):
        z = float(base(np.array([x]), np.array([y]))[0])
        plot.add_path(g["edges"], plot.line_path(*to([x, x], y, [z, z + thick])), f"corner-{n}-{letter}", stroke=c["outline"], width=lines["noisy"], cap="round")

    # axes along the lower edges and the left corner
    plot.add_path(g["ticks"], plot.line_path(*to([long, long, 0, 0], [-half, -half, -half, half], [v["z"]["max"], 0, 0, 0])), f"axes-{letter}3d",
                  stroke="#000000", width=p["frame_stroke"], join="miter", cap="square")
    size, tick, cap = p["tick_label_size"], p["tick_length"], plot.CAP * p["tick_label_size"]
    for key, place in (("x", lambda q: (q, -half, 0)), ("y", lambda q: (0, q, 0)), ("z", lambda q: (long, -half, q))):
        a = v[key]
        dx, dy = {"x": (-0.6, 0.8), "y": (0.6, 0.8), "z": (-1, 0)}[key]
        for val, text in plot.get_ticks(a):
            x, y = (float(q) for q in to(*place(val)))
            plot.add_path(g["ticks"], f"M {x:.4f},{y:.4f} l {dx * tick:.4f},{dy * tick:.4f}", stroke="#000000", width=p["tick_stroke"])
            if key == "z":
                plot.add_text(g["labels"], text, x - tick - 0.6, y + cap / 2, size, family, "end")
            else:
                plot.add_text(g["labels"], text, x + dx * tick * 1.5, y + dy * tick + 0.5 + cap, size, family, "end" if key == "x" else "start")
        x, y = (float(q) for q in to(*place(a["at"])))
        # the label across the slope ends at the right edge of the view
        x, y = box[0] + box[2] if key == "y" else x + a["shift"][0], y + a["shift"][1]
        plot.add_text(g["labels"], a["label"], x, y, p["axis_label_size"], family, "middle" if key == "z" else "end", rotate=key == "z")
    for n, text in enumerate(v["note"]):
        plot.add_text(g["labels"], text, box[0] + box[2], box[1] + cap + n * 1.25 * size, size, family, "end")
    print(f"3D view {letter}: {scale:.3f} of the view axes, water in {(wells['water_m'] > 0).sum()} of {len(wells)} wells")


if __name__ == "__main__":
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    fig_id, view = config["figure"]["id"], config["view"]
    with io.open_input(io.data_path(view["data"], config, fig_id)) as f:
        base = get_base(view, np.loadtxt(f))
    with io.open_input(io.data_path({"file": "wells.csv", "source": "derived"}, config, fig_id)) as f:
        wells = pd.read_csv(f)

    def draw(letter):
        def run(parent, panel, box, style):
            area = (box[0] - view["left"], box[1] - style["plot"]["frame_stroke"] / 2, view["space"], box[3] + view["foot"])
            draw_view(parent, letter, view, area, style, base, wells[wells["panel"] == letter])
        return run

    figure.build(config, {k: draw(k) for k in config["panels"]})
