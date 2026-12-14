"""
Computes the curves of C13-mtx-nesting
======================================

One series of storms passes three catchments with growing response time and groundwater share.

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
    t = np.linspace(0, 1, 3000, endpoint=False)
    rain = storms(t, p["storms"], 0.008)
    flows = {}
    for area, k, share in zip((1, 10, 100), p["response"], p["share"]):
        u = (1 - share) * cascade(t, k, 1.4) + share * cascade(t, p["slow"])
        flows[f"a{area}"] = respond(rain, u, t[1], periodic=True)
    top = max(v.max() for v in flows.values())
    print("highest flows", [round(v.max() / top, 2) for v in flows.values()], "means", [round(v.mean() / top, 3) for v in flows.values()])
    save("flow.csv", {"t": t[::5], **{k: v[::5] / top for k, v in flows.items()}})
    save("duration.csv", {"t": t[::15], **{k: np.sort(v)[::-1][::15] / top for k, v in flows.items()}})


if __name__ == "__main__":
    main()
