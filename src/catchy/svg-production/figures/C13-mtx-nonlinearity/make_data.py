"""
Computes the curves of C13-mtx-nonlinearity
===========================================

Evaluates Eq. 13.3 over normal distributions of K_s and P_d.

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
from lib.synthetic import get_saver


def main():
    """Writes the derived tables."""
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    p, save = config["derive"], get_saver(config)
    e, sd, upper = p["epsilon"], p["deviation"], p["upper"]

    def coefficient(ratio):
        """Eq. 13.3; ratio is K_s over its mean, or the mean of P_d over P_d. No runoff above 1/e."""
        return 1 - np.sqrt(1 - np.clip(1 - e * ratio, 0, None) ** 2)

    v = np.linspace(0.001, upper, 4801)
    f = np.exp(-0.5 * ((v - 1) / sd) ** 2)
    save("pdf.csv", {"t": v[::20], "f": f[::20] / f.max()})
    share = (np.cumsum(f) - 0.5 * f) / f.sum()
    at = np.interp((np.arange(p["samples"]) + 0.5) / p["samples"], share, v)
    for name, curve, top in (("ks", coefficient(v), 0.4), ("pd", coefficient(1 / v), 0.4)):
        mean = float((curve * f).sum() / f.sum())
        order = np.argsort(curve, kind="stable")
        effective = float(np.interp(mean, curve[order], v[order]))
        low, mid, high = np.interp([1 - sd, 1, 1 + sd], v, curve)
        print(f"{name}: {mean:.4f} {effective:.3f} {low:.4f} {mid:.4f} {high:.4f}  (mean C_Q, effective value, C_Q at -1 sd, mean, +1 sd)")
        keep = curve <= top
        save(f"{name}.csv", {"t": v[keep][::20], "c": curve[keep][::20]})
        shown = np.interp(at, v, curve) <= top
        save(f"{name}_dots.csv", {"t": at[shown], "c": np.interp(at, v, curve)[shown]})


if __name__ == "__main__":
    main()
