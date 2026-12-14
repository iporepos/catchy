"""
Computes the curves of C13-mtx-resonance
========================================

Convolves a short and a long storm with a fast and a slow catchment response.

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
    rain = {k: np.where((t >= p[k][0]) & (t < p[k][0] + p[k][1]), p[k][2], 0.0) for k in ("short", "long")}
    table = {"t": t, "p_short": rain["short"], "p_long": rain["long"]}
    units = {k: cascade(t, *p[k]) for k in ("fast", "slow")}
    for k, u in units.items():
        table[f"u_{k}"] = u / units["fast"].max()
        flow = {s: respond(x, u, t[1]) for s, x in rain.items()}
        top = max(v.max() for v in flow.values())
        print(k, "highest flows", {s: round(v.max() / top, 2) for s, v in flow.items()})
        table |= {f"{k}_{s}": v / top for s, v in flow.items()}
    save("flow.csv", {k: v[::2] for k, v in table.items()})


if __name__ == "__main__":
    main()
