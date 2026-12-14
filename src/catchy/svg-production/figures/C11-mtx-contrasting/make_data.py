"""
Daily outlines for C11-mtx-contrasting
======================================

At print size one day of the hourly records is about 0.06 mm wide, so the hours
of a day cannot be told apart. For each site this script saves the outline of
the hourly record: the largest hourly value of each day, as steps from zero.
Days without data stay at zero. Values are ``derived`` data.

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


def main():
    """Writes one outline per site and prints what it leaves out."""
    config = cfg.load_config(cfg.get_parser(__doc__).parse_args().config)
    cfg.require_paths(config, ("data",))
    fig_id = config["figure"]["id"]
    for site, name in config["sites"].items():
        with io.open_input(io.data_path({"file": name, "source": "authors"}, config, fig_id)) as f:
            df = pd.read_csv(f)
        date = pd.to_datetime(df[["year", "month", "day"]])
        hourly = df["ET_mm_hour"]
        top = hourly.groupby(date).max()
        days = pd.Series(top.index)
        length = np.where(days.dt.is_leap_year, 366, 365)
        start = (days.dt.year + (days.dt.dayofyear - 1) / length).to_numpy()
        height = top.fillna(0).clip(lower=0).to_numpy()
        x = np.r_[start[0], np.column_stack([start, start + 1 / length]).ravel(), start[-1] + 1 / length[-1]]
        y = np.r_[0, np.repeat(height, 2), 0]
        out = io.data_path({"file": f"{site}_outline.csv", "source": "derived"}, config, fig_id)
        pd.DataFrame({"year": x.round(6), "evaporation_mm_h": y.round(4)}).to_csv(out, index=False)
        monthly = hourly.groupby(df["month"]).mean() * 24 * 30.4
        print(f"{site}: {len(top)} days, {top.isna().sum()} without data, largest {hourly.max():.2f} mm/h, "
              f"{(hourly < 0).mean():.0%} of hours below zero (not drawn); "
              f"mean month from {monthly.min():.0f} to {monthly.max():.0f} mm (peak in month {monthly.idxmax()})")


if __name__ == "__main__":
    main()
