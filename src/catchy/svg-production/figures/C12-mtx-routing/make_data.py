"""
Computes the hydrographs and characteristics of C12-mtx-routing
===============================================================

Every flow rate travels down the hillslope at its own kinematic celerity, 5/3 of the Manning
velocity (worked example 12.1). The outflow times are checked against Table 12.1.

Where fast flow overtakes slow flow, this gives several flows at one moment. The outflow is
therefore drawn with a steep front (kinematic shock), placed so that the volume of water is
conserved (equal areas on both sides of the front). The slope is taken to carry the first
inflow value already before the start.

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


def celerity(q, p):
    """Returns the kinematic celerity (m/min) of a discharge in 1e-3 m2/s."""
    depth = (q * 1e-3 * p["roughness"] / np.sqrt(p["slope"])) ** 0.6
    return 60 * 5 / 3 * q * 1e-3 / depth


def get_front(length, p):
    """Returns time and highest flow of the front at the outlet, and the overlapping part."""
    ti, qi = np.array(p["inflow"], float).T
    q = np.linspace(qi[1], qi[2], 20001)
    t = np.interp(q, qi[1:3], ti[1:3]) + length / celerity(q, p)
    # area between the curve and a vertical line at t, from the lowest flow up to q
    area = np.r_[0, np.cumsum((t[1:] + t[:-1]) / 2 * np.diff(q))] - t * (q - q[0])
    turn = int(np.argmin(t))
    after = turn + np.flatnonzero(area[turn:] <= 0)
    if not len(after):
        raise SystemExit("the front has reached the peak: not covered by this script")
    n = int(after[0])
    return t[n], q[n], t[: n + 1], q[: n + 1]


def save_lines(length, p, save):
    """Saves the path of the front and the characteristic lines, which cross where it forms."""
    ti, qi = np.array(p["inflow"], float).T
    x = np.linspace(0, length, 801)
    front, top = np.array([get_front(v, p)[:2] for v in x]).T
    formed = top > qi[0] + 0.01
    begin = int(np.argmax(formed))
    print(f"front: forms at {x[begin]:.0f} m, {front[begin]:.1f} min")
    # speed at the outlet against the conservation of water: change of flow over change of depth
    q = np.array([qi[0], top[-1]])
    depth = 60 * 5 / 3 * q * 1e-3 / celerity(q, p)
    print(f"front: speed at {length} m {np.diff(x[-9:])[0] * 8 / (front[-1] - front[-9]) / 60:.3f} m/s, from conservation {np.diff(q)[0] * 1e-3 / np.diff(depth)[0]:.3f} m/s")
    keep = np.unique(np.r_[np.arange(begin, len(x), 20), len(x) - 1])
    save(f"front_{length}.csv", {"x_m": x[keep], "time_min": front[keep]})
    ends = np.array([0, length])
    lines = {f"time_{s}": s + ends / celerity(np.interp(s, ti, qi), p) for s in p["starts"]}
    save(f"characteristics_{length}.csv", {"x_m": ends, **lines})


def main():
    """Writes the derived tables."""
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    p, fig_id = config["derive"], config["figure"]["id"]
    ti, qi = np.array(p["inflow"], float).T
    for start, end in p["table"]:
        out = start + 800 / celerity(np.interp(start, ti, qi), p)
        print(f"check: inflow at {start:.0f} min leaves at {out:.1f} min (table {end})")
        if abs(out - end) > 1:
            raise SystemExit("the equations do not reproduce Table 12.1")

    def save(name, table):
        out = io.data_path({"file": name, "source": "derived"}, config, fig_id)
        out.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(table).round(4).to_csv(out, index=False)

    save("inflow.csv", {"time_min": ti, "q": qi})
    t = np.unique(np.r_[np.linspace(0, ti[-1], 121), ti])
    q = np.interp(t, ti, qi)
    for length in p["lengths"]:
        front, top, t_over, q_over = get_front(length, p)
        out = t + length / celerity(q, p)
        kept = (t > ti[2]) | ((t > ti[1]) & (q > top))
        time, flow = np.r_[0, front, front, out[kept]], np.r_[qi[0], qi[0], top, q[kept]]
        volume = np.trapezoid(flow - qi[0], time)
        print(f"front: {length} m, at {front:.1f} min, from {qi[0]:.0f} to {top:.1f}; volume {volume:.1f}, inflow {np.trapezoid(qi - qi[0], ti):.1f}")
        save(f"outflow_{length}.csv", {"time_min": time, "q": flow})
        save(f"overlap_{length}.csv", {"time_min": t_over[::50], "q": q_over[::50]})
        save_lines(length, p, save)


if __name__ == "__main__":
    main()
