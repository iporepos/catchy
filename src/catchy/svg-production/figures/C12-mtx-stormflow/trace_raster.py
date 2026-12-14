"""
Rebuilds the nitrate raster of C12-mtx-stormflow
================================================

Reads concentrations back from the colours of the draft. Each box of its colour bar stands for
0.5 mg/L; boxes of the same colour form one class. Every pixel gets the class of the nearest
colour, the printed ink (contours, letters, dashes) is filled from its neighbours, and the steps
are smoothed without leaving the range of each class. Values are approximations. The draft has
one colour for everything above 7.75 mg/L, so higher values are not resolved.

Usage
-----
::

    python trace_raster.py --config parameters.toml
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lib import config as cfg, io


def to_lab(rgb):
    """Converts sRGB colours (0 to 255) to CIE Lab, where distances follow perception."""
    c = np.asarray(rgb, float) / 255
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    to_xyz = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ to_xyz.T / [0.9505, 1, 1.089]
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def read_classes(image, t):
    """Returns colour, lowest and highest value of each class of the colour bar."""
    first, last, count = t["boxes"]
    step = t["top_value"] / (count - 1)
    rows = slice(*t["bar_rows"])
    boxes = np.array([np.median(image[rows, int(c) - 1:int(c) + 2].reshape(-1, 3), axis=0) for c in np.linspace(first, last, count)])
    lab, groups = to_lab(boxes), [[0]]
    for i in range(1, count):
        if np.linalg.norm(lab[i] - lab[groups[-1]].mean(0)) < t["same_color"]:
            groups[-1].append(i)
        else:
            groups.append([i])
    low = np.array([(g[0] - 0.5) * step for g in groups]).clip(0)
    high = np.array([(g[-1] + 0.5) * step for g in groups]).clip(None, t["top_value"])
    return np.array([np.median(boxes[g], axis=0) for g in groups]), low, high


def main():
    """Writes ``nitrate.npz``: values (mg/L, rows downwards in time) and the edges of the raster."""
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    t = config["raster"]
    with io.open_input(Path(config["vault"]["root"]) / t["image"], "rb") as f:
        image = np.asarray(Image.open(f).convert("RGB"), float)
    colors, low, high = read_classes(image, t)

    (x1, y1, x2, y2), (a, b, c, d) = t["box"], t["empty"]
    rgb = image[y1:y2, x1:x2]
    lab = to_lab(rgb)
    distance = np.linalg.norm(lab[:, :, None] - to_lab(colors)[None, None], axis=-1)
    kind, miss = distance.argmin(-1), distance.min(-1)
    empty = np.zeros(kind.shape, bool)
    empty[max(b - y1, 0):d - y1, max(a - x1, 0):c - x1] = True
    ink = (rgb.max(2) < 90) | ((rgb[..., 2] - rgb[..., 0] < 45) & (lab[..., 0] < 45))
    unclear = ink | (miss > t["unclear"]) | empty
    # blends of ink and paper can look like another class: thin slivers next to ink are not trusted
    near_ink = ndimage.binary_dilation(ink, iterations=2)
    for n in range(len(colors)):
        unclear |= near_ink & (kind == n) & ~ndimage.binary_opening((kind == n) & ~unclear, np.ones((3, 3)))
    print(f"classes: {len(colors)}, from {low[0]} to {high[-1]} mg/L; filled under ink: {100 * unclear[~empty].mean():.0f}%")

    # share of each class among the clear pixels around; ink has no say
    weight = (~unclear).astype(float)
    share = np.stack([ndimage.gaussian_filter((kind == n) * weight, t["around"]) for n in range(len(colors))])
    kind = np.where(unclear, share.argmax(0), kind)
    far = share.sum(0) < 1e-4
    nearest = ndimage.distance_transform_edt(far, return_distances=False, return_indices=True)
    kind = kind[tuple(nearest)]
    # specks left by letters and dots take the class around them
    for n in range(len(colors)):
        label, count = ndimage.label(kind == n)
        size = ndimage.sum(kind == n, label, range(1, count + 1))
        speck = np.isin(label, 1 + np.flatnonzero(size < t["speck"]))
        if speck.any():
            kind = kind[tuple(ndimage.distance_transform_edt(speck, return_distances=False, return_indices=True))]
    kind = np.stack([ndimage.gaussian_filter((kind == n).astype(float), t["edges"]) for n in range(len(colors))]).argmax(0)

    values, floor, ceiling = ((low + high) / 2)[kind], low[kind], high[kind]
    for _ in range(t["rounds"]):
        values = np.clip(ndimage.gaussian_filter(values, 1.2, mode="nearest"), floor, ceiling)
    values[empty] = np.nan

    def scale(v, p):
        return p[1] + (v - p[0]) * (p[3] - p[1]) / (p[2] - p[0])

    out = io.figure_out(config["figure"]["id"], "data", "nitrate.npz")
    np.savez_compressed(out, values=values.astype("float32"), x_m=scale(np.array([x1, x2]), t["x"]), month=scale(np.array([y1, y2]), t["y"]))
    print(f"traced: nitrate.npz, {values.shape[1]} x {values.shape[0]} cells, {np.nanmin(values):.2f} to {np.nanmax(values):.2f} mg/L (approximate)")


if __name__ == "__main__":
    main()
