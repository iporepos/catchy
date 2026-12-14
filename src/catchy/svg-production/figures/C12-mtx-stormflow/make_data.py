"""
Prepares the map of C12-mtx-stormflow
=====================================

Takes the Australian states from Natural Earth (1:50m), projects them to Australian Albers
and saves the land outline, the state borders and the site as ``map.csv`` (km). The base map
(Natural Earth I, with shaded relief and water) is projected alike and saved as ``basemap.jpg``,
with its extent in ``map.csv`` (layer ``basemap``, two opposite corners).

Usage
-----
::

    python make_data.py --config parameters.toml
"""

import os
import sys
from itertools import combinations
from pathlib import Path

# other programs may point these at their own old files; rasterio then finds no projections
for name in ("PROJ_LIB", "PROJ_DATA", "GDAL_DATA"):
    os.environ.pop(name, None)

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from PIL import Image
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from shapely.geometry import Point
from shapely.ops import linemerge, unary_union

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lib import config as cfg, io


def get_lines(shape):
    """Returns the single lines of a geometry, without isolated points."""
    parts = [g for g in getattr(shape, "geoms", [shape]) if g.length > 0]
    return list(getattr(linemerge(parts), "geoms", [linemerge(parts)])) if parts else []


def save_basemap(source, m, bounds, out):
    """
    Projects the base map and saves it as an image.

    :param source: Zip file with the GeoTIFF.
    :type source: pathlib.Path
    :param m: ``[map]`` table.
    :type m: dict
    :param bounds: West, south, east and north of the land (m).
    :type bounds: tuple of float
    :param out: Image to write.
    :type out: pathlib.Path
    :returns: West, south, east and north of the image (km).
    :rtype: tuple of float
    """
    cell, margin = m["cell"] * 1000, m["margin"] * 1000
    west, south, east, north = bounds[0] - margin, bounds[1] - margin, bounds[2] + margin, bounds[3] + margin
    cols, rows = int((east - west) / cell), int((north - south) / cell)
    image = np.zeros((3, rows, cols), "uint8")
    with rasterio.open(f"zip://{source.as_posix()}!{m['basemap_tif']}") as src:
        for band in range(3):
            reproject(rasterio.band(src, band + 1), image[band], dst_transform=from_origin(west, north, cell, cell),
                      dst_crs=m["crs"], resampling=Resampling.cubic)
    Image.fromarray(image.transpose(1, 2, 0)).save(out, quality=94, subsampling=0)
    print(f"base map: {cols} x {rows} pixels of {m['cell']} km")
    return tuple(v / 1000 for v in (west, north - rows * cell, west + cols * cell, north))


def main():
    """Writes the base map and ``map.csv``, with columns ``layer``, ``part``, ``x_km``, ``y_km``."""
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    m = config["map"]
    root = str(m.get("root", "")).strip()
    if not root:
        raise SystemExit("[map] root is empty: fill it in the figure's parameters.local.toml")
    with io.open_input(Path(root) / m["file"], "rb") as f:
        states = gpd.read_file(f)
    states = states[states["adm0_a3"] == m["country"]].to_crs(m["crs"])
    # territories too small to show at this scale join the state around them
    states["name"] = states["name"].replace(m["merge"])
    states = states.dissolve("name")

    land = unary_union(states.geometry)
    islands = [g for g in land.geoms if g.area / 1e6 >= m["min_area"]]
    layers = {"land": [g.exterior for g in islands], "border": []}
    for a, b in combinations(states.geometry, 2):
        layers["border"] += get_lines(a.boundary.intersection(b.boundary))
    tol = m["tolerance"] * 1000
    rows = [(layer, n, x / 1000, y / 1000) for layer, lines in layers.items()
            for n, line in enumerate(lines, 1) for x, y in line.simplify(tol).coords]
    site = gpd.GeoSeries([Point(m["site"])], crs=4326).to_crs(m["crs"]).iloc[0]
    rows.append(("site", 1, site.x / 1000, site.y / 1000))

    bounds = unary_union(islands).bounds
    w, s, e, n = save_basemap(Path(root) / m["basemap"], m, bounds, io.figure_out(config["figure"]["id"], "data", "basemap.jpg"))
    rows += [("basemap", 1, w, s), ("basemap", 1, e, n)]

    out = io.figure_out(config["figure"]["id"], "data", "map.csv")
    pd.DataFrame(rows, columns=["layer", "part", "x_km", "y_km"]).round(2).to_csv(out, index=False)
    print(f"land parts {len(islands)} of {len(land.geoms)}, borders {len(layers['border'])}, points {len(rows)}")
    print(f"written: {out}")


if __name__ == "__main__":
    main()
