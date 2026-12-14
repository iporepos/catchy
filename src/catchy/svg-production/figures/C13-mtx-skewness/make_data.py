"""
Computes the curves of C13-mtx-skewness
=======================================

Convolves a hillslope response with the channel travel times of a small and a large catchment.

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
from lib.synthetic import cascade, get_saver, respond


def main():
    """Writes the derived tables."""
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    p, save = config["derive"], get_saver(config)
    t = np.linspace(0, 1, 2000, endpoint=False)
    rise, k = p["hillslope"]
    hill = np.where(t < rise, t / rise, np.exp(-(t - rise) / k))
    units = {"hillslope": hill / (hill.sum() * t[1])}
    m, n = p["area_function"]
    for name in ("small", "large"):
        s = np.clip(t / p[name], 0, 1)
        v = s**m * (1 - s) ** n
        units[f"channel_{name}"] = v / (v.sum() * t[1])
    for name in ("small", "large"):
        units[name] = respond(units["hillslope"], units[f"channel_{name}"], t[1])
    ground = p["share"] * cascade(t, *p["groundwater"])
    total = units["large"] + ground
    for name, v in {**units, "large with groundwater": total}.items():
        w = v / v.sum()
        d = t - (t * w).sum()
        print(f"skewness of {name}: {(d**3 * w).sum() / (d**2 * w).sum() ** 1.5:.2f}")
    top = {"hillslope": units["hillslope"].max(), "large": units["small"].max(), "channel_large": units["channel_small"].max()}
    table = {"t": t, **{name: v / top.get(name, v.max()) for name, v in units.items()}}
    table |= {"ground": ground, "large_e": units["large"], "total": total}
    table |= {name: table[name] / units["large"].max() for name in ("ground", "large_e", "total")}
    save("flow.csv", {name: v[::3] for name, v in table.items()})


if __name__ == "__main__":
    main()
