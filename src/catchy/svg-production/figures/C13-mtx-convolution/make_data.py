"""
Computes the curves of C13-mtx-convolution
==========================================

Routes the same volume of water as concentrated upstream inflow (Eq. 13.6) and as inflow spread
along the channel after passing the hillslopes (Eq. 13.9).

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
from lib.synthetic import get_saver, respond


def main():
    """Writes the derived tables."""
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    p, save = config["derive"], get_saver(config)
    dt = 5.0
    t = np.arange(dt, 4 * 3600 + dt, dt)
    c, d, length = p["celerity"], p["dispersion"], p["length"]

    def channel(s):
        """Impulse response of the channel at distance s, Eq. 13.5."""
        return s / np.sqrt(4 * np.pi * d * t**3) * np.exp(-((s - c * t) ** 2) / (4 * d * t))

    rain = np.zeros_like(t)
    for i, v in enumerate(p["blocks"]):
        rain[(t > i * 600) & (t <= (i + 1) * 600)] = v
    inflow = rain * 1e-3 * p["area"] / 600
    conc = channel(length)
    ds = length / 590
    dist = np.mean([channel(s) for s in np.arange(ds / 2, length, ds)], axis=0)
    hill = np.clip(1 - np.abs(t - p["peak"]) / p["peak"], 0, None) / p["peak"]
    q_conc = respond(inflow, conc, dt)
    q_dist = respond(respond(inflow, hill, dt), dist, dt)
    print("volumes (m3): inflow %.0f, concentrated %.0f, distributed %.0f" % tuple(v.sum() * dt for v in (inflow, q_conc, q_dist)))
    print("peaks (m3/s): %.2f at %.2f h and %.2f at %.2f h" % (q_conc.max(), t[q_conc.argmax()] / 3600, q_dist.max(), t[q_dist.argmax()] / 3600))
    edges = np.repeat(np.arange(len(p["blocks"]) + 1), 2) * 600 / 3600
    steps = np.r_[0, np.repeat(p["blocks"], 2), 0].astype(float)
    table = {"t": np.r_[edges, 4], "rain": np.r_[steps, 0]}
    save("inputs.csv", {**table, "inflow": table["rain"] * 1e-3 * p["area"] / 600})
    keep = slice(None, None, 6)
    save("response.csv", {"t": t[keep] / 3600, "un_conc": conc[keep] * 1e3, "un_dist": dist[keep] * 1e3, "uh": hill[keep] * 1e3, "q_conc": q_conc[keep], "q_dist": q_dist[keep]})


if __name__ == "__main__":
    main()
