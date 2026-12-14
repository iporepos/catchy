"""
C11-mtx-retention
=================

Water retention and hydraulic conductivity curves of sand, silt and clay.

Needs the derived data of ``make_data.py``; run that one first.

Usage
-----
::

    python figure.py --config parameters.toml
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lib import config as cfg, figure

if __name__ == "__main__":
    figure.build(cfg.load_config(cfg.get_parser(__doc__).parse_args().config))
