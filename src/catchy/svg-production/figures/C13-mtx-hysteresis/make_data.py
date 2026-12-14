"""
Computes the curves of C13-mtx-hysteresis
=========================================

Computes the loop of stage and discharge while a flood wave passes.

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


if __name__ == "__main__":
    main()
