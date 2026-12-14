"""
svg-production shared helpers
=============================

Helpers shared by the figure scripts under ``svg-production/``.

Figure scripts put ``svg-production/`` on ``sys.path`` and import from here::

    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from lib import config, io, catalog

Modules
-------
:mod:`lib.config`
    Layered TOML configuration (global, global local, figure, figure local).
:mod:`lib.io`
    Read-only input and ``outputs/``-only output guards.
:mod:`lib.catalog`
    Thin adapter over the catchy / losalamos figure-note catalog.
"""
