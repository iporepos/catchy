"""
Computes the soil curves of C11-mtx-retention
=============================================

Evaluates the van Genuchten relationships of Chapter 10 (water content and
hydraulic conductivity against suction) with the parameters in ``[soils]`` and
saves them as ``derived`` data. The conductivity is compared with the authors'
points for Figure 10.20a, and the largest differences are printed.

Usage
-----
::

    python make_data.py --config parameters.toml
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lib import config as cfg, io


def water_content(suction, p):
    """Returns the water content at a suction (cm)."""
    m = 1 - 1 / p["n"]
    return p["theta_r"] + (p["theta_s"] - p["theta_r"]) * (1 + (p["alpha"] * suction) ** p["n"]) ** -m


def conductivity(theta, p):
    """Returns the hydraulic conductivity (cm/d) at a water content."""
    m = 1 - 1 / p["n"]
    e = np.clip((theta - p["theta_r"]) / (p["theta_s"] - p["theta_r"]), 0, 1)
    return p["k_s"] * np.sqrt(e) * (1 - (1 - e ** (1 / m)) ** m) ** 2


def main():
    """Writes the curves and prints the comparison with the authors' points."""
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    cfg.require_paths(config, ("data",))
    fig_id = config["figure"]["id"]

    suction = np.r_[0, np.logspace(-6, 1, 6000)]  # m
    df = pd.DataFrame({"suction_m": suction})
    for soil, p in config["soils"].items():
        theta = water_content(suction * 100, p)
        df[f"theta_{soil}"], df[f"k_{soil}"] = theta, conductivity(theta, p)

    with io.open_input(io.data_path(config["check"], config, fig_id)) as f:
        ref = pd.read_csv(f)
    for soil, p in config["soils"].items():
        r = ref[(ref["type"].str.lower() == soil) & (ref["Y"] > 1e-3)]
        if r.empty:
            print(f"check {soil}: no authors' points")
            continue
        theta = np.interp(np.log10(r["Y"]), *np.log10(df[[f"k_{soil}"]][::-1].clip(lower=1e-12)).T.to_numpy(), df[f"theta_{soil}"][::-1])
        diff = np.abs(theta - r["X"])
        print(f"check {soil}: {len(r)} points, water content differs by {diff.median():.4f} (median), {diff.max():.4f} (max)")

    out = io.data_path({"file": "curves_computed.csv", "source": "derived"}, config, fig_id)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(f"written: {out}")


if __name__ == "__main__":
    main()
