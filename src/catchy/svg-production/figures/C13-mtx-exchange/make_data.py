"""
Computes the curves of C13-mtx-exchange
=======================================

Routes a flood wave along a reach, with and without a floodplain that fills above bank full.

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
    without = p["base"] + respond(inflow - p["base"], cascade(t, *p["channel"]), t[1])
    channel = np.minimum(without, p["threshold"])
    floodplain = respond(without - channel, cascade(t, *p["floodplain"]), t[1])
    total = channel + floodplain
    exchange = without - channel - floodplain
    above = np.flatnonzero(inflow > p["threshold"])
    print(f"dots: {t[above[0]]:.3f} {t[inflow.argmax()]:.3f} {t[above[-1]]:.3f}")
    print(f"volumes: without {without.sum():.1f}, with {total.sum():.1f}; peaks {without.max():.2f} and {total.max():.2f}")
    over, back = exchange > 0, (exchange < 0) & (t > t[without.argmax()])
    hide = lambda v, mask: np.where(mask, v, np.nan)
    table = {
        "t": t, "inflow": inflow, "without": without, "with": total, "exchange": exchange, "channel": channel, "floodplain": floodplain,
        "over": hide(without, over), "over_foot": hide(total, over), "back": hide(total, back), "back_foot": hide(without, back),
    }
    save("flow.csv", {k: v[::4] for k, v in table.items()})


if __name__ == "__main__":
    main()
