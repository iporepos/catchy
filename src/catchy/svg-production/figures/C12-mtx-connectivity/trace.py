"""
Traces the curves of C12-mtx-connectivity
=========================================

Takes the middle of each coloured curve in every pixel column of the draft. Values are
approximations of the printed curves.

Usage
-----
::

    python trace.py --config parameters.toml
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lib import config as cfg, io


HUES = {
    "blue": lambda r, g, b: b > r + 50,
    "brown": lambda r, g, b: (r - b > 40) & (g - b > 15) & (r >= g),
    "green": lambda r, g, b: (g > r + 30) & (g > b + 30),
}


def main():
    """Writes one table per curve."""
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    t = config["trace"]
    with io.open_input(Path(config["vault"]["root"]) / t["image"], "rb") as f:
        rgb = np.moveaxis(np.asarray(Image.open(f).convert("RGB"), float), 2, 0)
    for c in t["curves"]:
        mask, points = HUES[c["hue"]](*rgb), []
        for x1, x2, y1, y2 in c["boxes"]:
            for x in range(x1, x2):
                rows = np.flatnonzero(mask[y1:y2, x])
                if len(rows) > 1:
                    points.append((x, y1 + (rows[0] + rows[-1]) / 2))
        x, y = np.array(points).T
        # straight line over hidden columns, then a moving average over 5 columns, against the steps of the pixels
        every = np.arange(x[0], x[-1] + 1)
        x, y = every, np.interp(every, x, y)
        y = np.convolve(np.pad(y, 2, "edge"), np.ones(5) / 5, "valid")
        df = pd.DataFrame({"hour": np.interp(x, *t["hour"]), c["column"]: np.interp(y, *c["y"])})
        # np.interp stops at the last tick: extend both scales linearly
        (px, hours), (py, values) = t["hour"], c["y"]
        late, high = x > px[-1], y < py[0]
        df.loc[late, "hour"] = hours[-1] + (x[late] - px[-1]) * (hours[-1] - hours[-2]) / (px[-1] - px[-2])
        df.loc[high, c["column"]] = values[0] + (y[high] - py[0]) * (values[1] - values[0]) / (py[1] - py[0])
        out = io.data_path({"file": c["file"], "source": "derived"}, config, config["figure"]["id"])
        out.parent.mkdir(parents=True, exist_ok=True)
        df.round(3).to_csv(out, index=False)
        print(f"traced: {c['file']}, {len(df)} points, hours {df['hour'].min():.1f} to {df['hour'].max():.1f}, {df[c['column']].min():.2f} to {df[c['column']].max():.2f} (approximate)")


if __name__ == "__main__":
    main()
