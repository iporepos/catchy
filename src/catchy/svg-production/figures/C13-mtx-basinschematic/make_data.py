"""
Computes the curves of C13-mtx-basinschematic
=============================================

The rain of both subcatchments passes a fast store and a slow one (groundwater). The period
shown repeats itself, so that the flow has no start-up.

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
    u = (1 - p["share"]) * cascade(t, p["fast"], 1.5) + p["share"] * cascade(t, p["slow"])
    flows = {}
    for letter, name in (("a", "async"), ("b", "sync")):
        rain = sum(storms(t, q["curves"][0]["pulses"], p["width"]) for q in config["panels"][letter]["parts"])
        flows[name] = respond(rain / rain.mean(), u, t[1], periodic=True)
    top = max(v.max() for v in flows.values())
    print("mean flows", {k: round(v.mean() / top, 3) for k, v in flows.items()}, "lowest", {k: round(v.min() / top, 3) for k, v in flows.items()})
    save("flow.csv", {"t": t[::5], **{k: v[::5] / top for k, v in flows.items()}})


if __name__ == "__main__":
    main()
