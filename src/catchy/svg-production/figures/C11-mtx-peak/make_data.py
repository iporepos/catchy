"""
Computes the panel a profile of C11-mtx-peak
============================================

Evaluates the book's advection-dispersion-decay solution with the parameters
in ``[derive]`` and saves it as ``derived`` data. The equation is first checked
against the authors' file for panel b; a mismatch stops the script.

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


def concentration(depth, time, p, decay):
    """Returns the concentration (g/m3) at a depth (m) and time (s)."""
    v, disp = p["velocity"], p["dispersion"]
    peak = p["mass"] / (p["theta"] * np.sqrt(4 * np.pi * disp * time))
    loss = time / p["decay_time"] if decay else 0
    return peak * np.exp(-((depth - v * time) ** 2) / (4 * disp * time) - loss)


def main():
    """Validates the equation and writes the profile."""
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    cfg.require_paths(config, ("data",))
    p, fig_id = config["derive"], config["figure"]["id"]

    with io.open_input(io.data_path(config["panels"]["b"]["data"], config, fig_id)) as f:
        ref = pd.read_csv(f).dropna()
    for key, decay in (("without", False), ("with", True)):
        c = concentration(p["check_depth"], ref["time_days"].to_numpy() * 86400, p, decay)
        err = np.abs(c - ref[config["series"][key]["column"]]).max()
        print(f"check against panel b, {key} decay: max difference {err:.1e} g/m3")
        if err > 1e-6:
            raise SystemExit("equation does not reproduce the authors' panel b")

    z = np.linspace(0, p["depth_max"], 2001)
    df = pd.DataFrame({"depth_m": z})
    for key, decay in (("without", False), ("with", True)):
        df[config["series"][key]["column"]] = concentration(z, p["time"], p, decay)
    out = io.data_path(config["panels"]["a"]["data"], config, fig_id)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(f"written: {out}")


if __name__ == "__main__":
    main()
