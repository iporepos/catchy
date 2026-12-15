"""
Computes the curves of C13-mtx-hysteresis
=========================================

Computes the loop of stage and discharge while a flood wave passes, and prints the control points
of the same wave along the river, for the scene of panel (a).

Usage
-----
::

    python make_data.py --config parameters.toml
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lib import config as cfg
from lib.synthetic import cascade, get_saver


def main():
    """Writes the derived tables."""
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    p, save = config["derive"], get_saver(config)
    t = np.linspace(0, 1.4, 2801)
    low, rise = p["stage"]
    u = cascade(t, *p["wave"])
    h = low + rise * u / u.max()
    q = h ** (5 / 3) * np.sqrt(1 + p["effect"] * np.gradient(h, t))
    top = q.max()
    peak = h.argmax()
    for name, part in (("A (rising)", slice(0, peak)), ("B (falling)", slice(peak, None))):
        i = np.abs(h[part] - p["level"]).argmin()
        print(f"{name}: stage {h[part][i]:.3f}, discharge {q[part][i] / top:.3f}")
    for v in (0.35, 0.45, 0.5, 0.75, 0.8, 0.9):
        print(v, [round(float(q[s][np.abs(h[s] - v).argmin()] / top), 3) for s in (slice(0, peak), slice(peak, None))])
    save("loop.csv", {"q": q[::7] / top, "h": h[::7]})

    # along the river the wave is the same curve with time reversed: what comes later is further upstream
    start, end = p["bed"]
    x = np.linspace(0, 1, 2001)
    depth = p["depth"] * np.interp(p["front"] - x, t, h)
    surface = start + (end - start) * x + depth
    slope = -np.gradient(surface, x)
    print(f"S_0 {start - end:.3f}, S_f from {slope.min():.3f} to {slope.max():.3f}")
    print("surface", [[round(float(x[i]), 3), round(float(surface[i]), 4)] for i in p["points"] for i in [np.abs(x - i).argmin()]])
    crest = depth.argmax()
    for name, part in (("B", slice(0, crest)), ("A", slice(crest, None))):
        i = np.abs(depth[part] - p["depth"] * p["level"]).argmin() + (part.start or 0)
        print(f"{name}: x {x[i]:.3f}, z {surface[i]:.4f}, depth {depth[i]:.4f}, S_f {slope[i]:.3f}")


if __name__ == "__main__":
    main()
