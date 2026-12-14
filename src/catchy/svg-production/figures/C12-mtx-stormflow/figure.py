"""
C12-mtx-stormflow
=================

Subsurface stormflow, connectivity and nitrate removal on a hillslope.

Panel (b) is a map, drawn from the ``map.csv`` and ``basemap.jpg`` written by ``make_data.py``.
The base map is embedded in the SVG. Panel (c) colours the ``nitrate.npz`` written by
``trace_raster.py``, in the frame and distance axis of (a), with the colour bar of the map template.

Usage
-----
::

    python make_data.py --config parameters.toml
    python trace.py --config parameters.toml
    python trace_raster.py --config parameters.toml
    python figure.py --config parameters.toml
"""

import base64
import io as memory
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from cmcrameri import cm
from contourpy import contour_generator
from lxml import etree
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lib import config as cfg, figure, io, plot


def draw_map(parent, panel, box, style, data, image):
    """Draws the base map, state borders and the site, centred in a closed frame."""
    x0, y0, w, h = box
    p, colors = style["plot"], style["colors"]
    g = {k: plot.add_group(parent, f"{k}-b") for k in ("background", "basemap", "borders", "frame", "site", "labels")}
    plot.add_path(g["background"], plot.rect_d(*box), "rect-b", fill=p["background"])

    land = data[data["layer"] == "land"]
    west, east, south, north = land["x_km"].min(), land["x_km"].max(), land["y_km"].min(), land["y_km"].max()
    scale = min((w - 2 * panel["pad"]) / (east - west), (h - 2 * panel["pad"]) / (north - south))

    def trace(d):
        x = x0 + w / 2 + (d["x_km"] - (west + east) / 2) * scale
        y = y0 + h / 2 - (d["y_km"] - (south + north) / 2) * scale
        return x.to_numpy(), y.to_numpy()

    if panel["extent"] == "land":
        shape = " ".join(plot.line_path(*trace(d.iloc[:-1])) + " Z" for _, d in land.groupby("part"))
    else:
        shape = plot.rect_d(*box)
    clip = etree.SubElement(g["basemap"], f"{{{plot.NS}}}clipPath", id="clip-b", clipPathUnits="userSpaceOnUse")
    plot.add_path(clip, shape, "clip-shape-b", fill="#000000")
    (x1, x2), (y1, y2) = trace(data[data["layer"] == "basemap"])
    href = "data:image/jpeg;base64," + base64.b64encode(image).decode()
    etree.SubElement(g["basemap"], f"{{{plot.NS}}}image", {"id": "basemap-b-image", "{http://www.w3.org/1999/xlink}href": href, "clip-path": "url(#clip-b)",
                     "x": f"{x1:.4f}", "y": f"{y2:.4f}", "width": f"{x2 - x1:.4f}", "height": f"{y1 - y2:.4f}", "preserveAspectRatio": "none"})
    for n, d in data[data["layer"] == "border"].groupby("part"):
        plot.add_path(g["borders"], plot.line_path(*trace(d)), f"border-{n}", stroke=panel["border"],
                      width=p["grid_stroke"], join="round", cap="round")
    plot.add_path(g["frame"], plot.rect_d(*box), "frame-b", stroke="#000000", width=p["frame_stroke"])

    (x,), (y,) = trace(data[data["layer"] == "site"])
    r = style["lines"]["point_radius"]
    d = f"M {x - r:.4f},{y:.4f} a {r},{r} 0 1 0 {2 * r},0 a {r},{r} 0 1 0 {-2 * r},0 Z"
    plot.add_path(g["site"], d, "site", fill=colors.get(panel["site_color"], panel["site_color"]))
    size = p["tick_label_size"]
    for n, text in enumerate(reversed(panel["site_label"])):
        plot.add_text(g["labels"], text, x + r + 0.35, y + plot.CAP * size / 2 - n * 1.15 * size, size, style["font"]["family"])
    print(f"map: 1 mm = {1 / scale:.0f} km")


def get_bar_foot(panel, style):
    """Returns the distances from the frame line to the top of the colour bar and to its lowest ink."""
    p, b = style["plot"], panel["bar"]
    top = plot.xlabel_drop(panel["x"], style) + plot.DESCENT * p["axis_label_size"] + b["gap"]
    return top, top + BAR + plot.xlabel_drop(b, style) + plot.DESCENT * p["axis_label_size"]


def draw_bar(parent, bar, center, top, cmap, style):
    """Draws the horizontal colour bar of ``templates/maps.svg``, with an arrow at both ends."""
    p, family, w = style["plot"], style["font"]["family"], bar["length"]
    g, x0, half = plot.add_group(parent, "colorbar-c"), center - bar["length"] / 2, p["frame_stroke"] / 2
    stops = etree.SubElement(g, f"{{{plot.NS}}}linearGradient", id="gradient-c", gradientUnits="userSpaceOnUse",
                             x1=f"{x0:.4f}", x2=f"{x0 + w:.4f}", y1="0", y2="0")
    for at in np.linspace(0, 1, 33):
        etree.SubElement(stops, f"{{{plot.NS}}}stop", offset=f"{at:.5f}", style=f"stop-color:{to_hex(cmap(at))};stop-opacity:1")
    # the arrows reach a little under the bar, so that no gap shows
    for name, x, s, at in (("low", x0, -1, 0.0), ("high", x0 + w, 1, 1.0)):
        d = f"M {x - s * 0.1:.4f},{top:.4f} H {x:.4f} l {s * ARROW},{BAR / 2} {-s * ARROW},{BAR / 2} H {x - s * 0.1:.4f} Z"
        plot.add_path(g, d, f"colorbar-{name}", fill=to_hex(cmap(at)))
    plot.add_path(g, plot.rect_d(x0, top, w, BAR), "colorbar-fill", fill="url(#gradient-c)")
    base, cap = top + BAR, plot.CAP * p["tick_label_size"]
    plot.add_path(g, f"M {x0 - p['tick_stroke'] / 2:.4f},{base:.4f} h {w + p['tick_stroke']:.4f}", "colorbar-axis", stroke="#000000", width=p["frame_stroke"])
    for v, s in plot.get_ticks(bar):
        x = x0 + (v - bar["min"]) / (bar["max"] - bar["min"]) * w
        plot.add_path(g, f"M {x:.4f},{base - half:.4f} v {-p['tick_length']}", stroke="#000000", width=p["tick_stroke"])
        plot.add_text(g, s, x, base + half + p["tick_label_offset"] + cap, p["tick_label_size"], family, "middle")
    plot.add_text(g, bar["label"], center, base + plot.xlabel_drop(bar, style), p["axis_label_size"], family, "middle")


def to_hex(color):
    """Returns a colour as hex text."""
    return "#" + "".join(f"{round(255 * v):02x}" for v in color[:3])


def draw_raster(parent, panel, box, style, data):
    """Draws the coloured raster, the zones of the hillslope and the colour bar."""
    x0, y0, w, h = box
    p, bar, cmap = style["plot"], panel["bar"], getattr(cm, panel["cmap"])
    pad, (x1, x2), (first, last) = p["inner_pad"], data["x_m"], data["month"]
    # limits such that the raster fills the whole height of the frame, with time downwards
    margin = pad / h * (last - first)
    axes = {"x": panel["x"], "y": {**panel["y"], "range": [last - margin, first + margin]}}
    g = plot.draw_panel(parent, "c", axes, [], box, box[0], style)
    g.set("id", "raster-c")
    low, high = plot.get_limits(panel["x"])

    def fx(v):
        return x0 + pad + (v - low) / (high - low) * (w - 2 * pad)

    values, empty = data["values"], np.isnan(data["values"])
    near = ndimage.distance_transform_edt(empty, return_distances=False, return_indices=True)
    fine = ndimage.zoom(values[tuple(near)], panel["zoom"], order=1, grid_mode=True, mode="nearest")
    fine = ndimage.gaussian_filter(fine, panel["zoom"] / 2)
    rgba = (cmap(np.clip((fine - bar["min"]) / (bar["max"] - bar["min"]), 0, 1)) * 255).round().astype("uint8")
    rgba[np.kron(empty, np.ones((panel["zoom"],) * 2)).astype(bool), 3] = 0
    png = memory.BytesIO()
    Image.fromarray(rgba).save(png, "PNG", optimize=True)
    layer = next(e for e in g if e.get("id") == "series-c")
    etree.SubElement(layer, f"{{{plot.NS}}}image", {
        "id": "nitrate", "{http://www.w3.org/1999/xlink}href": "data:image/png;base64," + base64.b64encode(png.getvalue()).decode(),
        "x": f"{fx(x1):.4f}", "y": f"{y0:.4f}", "width": f"{fx(x2) - fx(x1):.4f}", "height": f"{h:.4f}", "preserveAspectRatio": "none"})

    c, lines = panel["contours"], plot.add_group(layer, "contours-c")
    level = np.ma.array(ndimage.gaussian_filter(values[tuple(near)], c["smooth"]), mask=empty)
    rows, cols = values.shape
    trace = contour_generator(fx(x1 + (np.arange(cols) + 0.5) / cols * (x2 - x1)), y0 + (np.arange(rows) + 0.5) / rows * h, level)
    for v in c["levels"]:
        for n, points in enumerate(trace.lines(v), 1):
            if np.hypot(*np.diff(points, axis=0).T).sum() >= c["shortest"]:
                plot.add_path(lines, plot.smooth_path(*points.T, 0.02)[0], f"contour-{v}-{n}", stroke=c["color"],
                              width=style["lines"][c["line"]], join="round")

    zones = plot.add_group(g, "zones-c")
    for n, v in enumerate(panel["limits"], 1):
        plot.add_guide(zones, (fx(v), y0 + p["frame_stroke"] / 2), (fx(v), y0 + h - p["frame_stroke"] / 2), f"zone-limit-{n}", style)
    size = p["tick_label_size"]
    for text, v in panel["zones"]:
        plot.add_text(zones, text, fx(v) + plot.CAP * size / 2, y0 + h - p["tick_length"] - 1, size, style["font"]["family"], rotate=True)
    draw_bar(parent, bar, x0 + w / 2, y0 + h + get_bar_foot(panel, style)[0], cmap, style)


# colour bar of templates/maps.svg: thickness and length of its arrows (mm)
BAR, ARROW = 2.3, 3.28

if __name__ == "__main__":
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    fig_id, b = config["figure"]["id"], config["panels"]["b"]
    with io.open_input(io.data_path(b["data"], config, fig_id)) as f:
        table = pd.read_csv(f)
    with io.open_input(io.data_path(b["basemap"], config, fig_id), "rb") as f:
        picture = f.read()
    c = config["panels"]["c"]
    with io.open_input(io.data_path(c["data"], config, fig_id), "rb") as f:
        nitrate = dict(np.load(f))
    c["foot"] = get_bar_foot(c, cfg.load_style())[1]
    figure.build(config, {"b": lambda *args: draw_map(*args, table, picture), "c": lambda *args: draw_raster(*args, nitrate)})
