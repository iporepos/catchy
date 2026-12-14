"""
Computes the curves of C13-mtx-puzzle
=====================================

The same storms pass a fast store (small catchment) and slow stores (large basin).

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
from lib.synthetic import cascade, get_saver, respond, storms


def main():
    """Writes the derived tables."""
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    p, save = config["derive"], get_saver(config)
    t = np.linspace(0, 1, 2000, endpoint=False)
    rain = storms(t, p["storms"] + p["small"], 0.008)
    quick, ground = p["slow"]
    small = 0.95 * cascade(t, p["fast"], 1.3) + 0.05 * cascade(t, ground)
    large = (1 - p["share"]) * cascade(t, quick, 1.2) + p["share"] * cascade(t, ground)
    a, b = (respond(rain, u, t[1], periodic=True) for u in (small, large))
    print(f"lowest over highest flow: {a.min() / a.max():.2f} and {b.min() / b.max():.2f}")
    save("flow.csv", {"t": t[::4], "small": a[::4] / a.max(), "large": b[::4] / b.max()})


if __name__ == "__main__":
    main()
