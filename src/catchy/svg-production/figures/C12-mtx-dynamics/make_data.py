"""
Takes the water table wells of C12-mtx-dynamics
===============================================

Reads the wells of the authors' table at the moments marked in its ``TIMING`` column and saves
them as ``wells.csv``: panel, distance from the toe ``x_m``, position across the slope ``y_m``
and height of the water above the base ``water_m``.

Usage
-----
::

    python make_data.py --config parameters.toml
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lib import config as cfg, io


def main():
    """Writes the wells of every moment."""
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    w, fig_id = config["wells"], config["figure"]["id"]
    with io.open_input(io.data_path(w["data"], config, fig_id), "rb") as f:
        table = pd.read_excel(f, header=None)
    names, rows = table.iloc[0].astype(str), table.iloc[1:]
    wells = names.index[names.str.startswith("WT [m]")]
    marked = rows[rows[names.index[names == "TIMING"][0]].notna()]
    if len(marked) != len(config["panels"]):
        raise SystemExit(f"{len(marked)} marked moments for {len(config['panels'])} panels")
    out = []
    for panel, (_, row) in zip(config["panels"], marked.iterrows()):
        print(f"panel {panel}: {row[0]}")
        for n, i in enumerate(wells):
            # E_LEO-E_<distance>_<across>_0
            x, y = w["first"] if n == 0 else [float(v) for v in names[i].split("_")[2:4]]
            out.append((panel, x, y, row[i]))
    df = pd.DataFrame(out, columns=["panel", "x_m", "y_m", "water_m"])
    path = io.data_path({"file": "wells.csv", "source": "derived"}, config, fig_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    print(f"written: wells.csv, {len(wells)} wells")


if __name__ == "__main__":
    main()
