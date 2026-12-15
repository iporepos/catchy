"""
Computes the curves of C13-mtx-structures
=========================================

One flood wave passes a reach, a floodplain, a linear reservoir (on-line) and a regulated basin (off-line).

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
    wave = cascade(t, *p["inflow"])
    inflow = p["base"] + (1 - p["base"]) * wave / wave.max()
    reach = p["base"] + respond(inflow - p["base"], cascade(t, *p["reach"]), t[1])
    online = p["base"] + respond(inflow - p["base"], cascade(t, p["reservoir"]), t[1])
    level = p["threshold"]
    offline = np.minimum(inflow, level)
    floodplain = offline + respond(inflow - offline, cascade(t, *p["floodplain"]), t[1])
    over = np.flatnonzero(inflow > level)
    stored = (inflow - offline).sum()
    for i in range(over[-1] + 1, len(t)):
        release = min(level - inflow[i], stored)
        offline[i] += release
        stored -= release
        if stored <= 0:
            break
    print(f"diverted from {t[over[0]]:.3f} to {t[over[-1]]:.3f}, released until {t[i]:.3f}; volumes {inflow.sum():.1f} and {offline.sum():.1f}")
    print(f"on-line peak {online.max():.2f} at {t[online.argmax()]:.3f}, inflow there {inflow[online.argmax()]:.2f}")
    table = {"t": t, "inflow": inflow}
    for name, v in {"reach": reach, "floodplain": floodplain, "online": online, "offline": offline}.items():
        stored, back = inflow - v > 1e-4, v - inflow > 1e-4
        table[name] = v
        table |= {f"{name}_over_top": np.where(stored, inflow, np.nan), f"{name}_over_foot": np.where(stored, v, np.nan)}
        table |= {f"{name}_back_top": np.where(back, v, np.nan), f"{name}_back_foot": np.where(back, inflow, np.nan)}
        print(f"{name}: peak {v.max():.2f} at {t[v.argmax()]:.3f}, volume {v.sum() / inflow.sum():.3f} of the inflow")
    save("flow.csv", {k: v[::2] for k, v in table.items()})


if __name__ == "__main__":
    main()
