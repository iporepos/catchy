"""
Config Module
=============

Layered TOML configuration for svg-production scripts.

Every script runs as ``python figure.py --config parameters.toml``. The
configuration is built from up to four layers, later layers winning on
conflicts (deep merge):

1. global ``svg-production/parameters.toml``
2. global ``svg-production/parameters.local.toml`` (git-ignored, real paths)
3. the file given with ``--config``
4. the ``parameters.local.toml`` next to that file, if it exists

The global files are found from this module's location, not from the current
directory, so scripts work from anywhere. When ``--config`` points at the
global file itself (as ``run_batch.py`` does), layers 3 and 4 are skipped.

Key functions
-------------
:func:`load_config`
    Builds the merged configuration dict.
:func:`require_paths`
    Stops with a clear message when a needed root path is empty or missing.
:func:`load_style`
    Reads ``style.toml``.
:func:`get_parser`
    Standard ``--config`` argument parser.

Dependencies
------------
    Standard library only: ``argparse``, ``copy``, ``pathlib``, ``tomllib``.
"""

import argparse
import copy
import tomllib
from pathlib import Path

SVG_ROOT = Path(__file__).resolve().parents[1]
GLOBAL_PARAMS = SVG_ROOT / "parameters.toml"
GLOBAL_LOCAL = SVG_ROOT / "parameters.local.toml"
STYLE = SVG_ROOT / "style.toml"


class ConfigError(Exception):
    """Raised when a configuration value is missing or invalid."""


def read_toml(path):
    """
    Reads one TOML file.

    :param path: File to read.
    :type path: str or pathlib.Path
    :returns: The parsed table.
    :rtype: dict
    """
    with open(path, "rb") as f:
        return tomllib.load(f)


def deep_merge(base, override):
    """
    Merges ``override`` into a copy of ``base``; nested tables merge, other values replace.

    :param base: Lower-priority table.
    :type base: dict
    :param override: Higher-priority table.
    :type override: dict
    :returns: A new merged dict; inputs are not modified.
    :rtype: dict
    """
    out = copy.deepcopy(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def get_layers(path=None):
    """
    Lists the existing config files in merge order.

    :param path: The ``--config`` file, or None for the global layers only.
    :type path: str or pathlib.Path or None
    :returns: Existing files, lowest priority first.
    :rtype: list of pathlib.Path
    """
    ls = [GLOBAL_PARAMS, GLOBAL_LOCAL]
    if path is not None:
        p = Path(path).resolve()
        if p not in (GLOBAL_PARAMS, GLOBAL_LOCAL):
            ls += [p, p.with_name("parameters.local.toml")]
    return [f for f in ls if f.is_file()]


def load_config(path=None):
    """
    Builds the merged configuration from all existing layers.

    The list of files actually merged is stored under ``config["_layers"]``.

    :param path: The ``--config`` file, or None for the global layers only.
    :type path: str or pathlib.Path or None
    :returns: The merged configuration.
    :rtype: dict
    :raises ConfigError: If ``path`` is given but does not exist.
    """
    if path is not None and not Path(path).is_file():
        raise ConfigError(f"config file not found: {path}")
    config = {}
    ls_layers = get_layers(path)
    for f in ls_layers:
        config = deep_merge(config, read_toml(f))
    config["_layers"] = [f.as_posix() for f in ls_layers]
    return config


def require_paths(config, keys=("vault", "book", "data")):
    """
    Checks that ``[<key>] root`` is set and exists for each key.

    Paths are never guessed: an empty or missing root stops the script and
    asks for ``svg-production/parameters.local.toml`` to be filled in.

    :param config: Merged configuration.
    :type config: dict
    :param keys: Section names whose ``root`` is required.
    :type keys: tuple of str
    :returns: The resolved roots, keyed by section name.
    :rtype: dict of pathlib.Path
    :raises ConfigError: Listing every empty or non-existent root.
    """
    dc_roots = {}
    ls_errors = []
    for k in keys:
        root = str(config.get(k, {}).get("root", "")).strip()
        if not root:
            ls_errors.append(f"[{k}] root is empty")
        elif not Path(root).is_dir():
            ls_errors.append(f"[{k}] root does not exist: {root}")
        else:
            dc_roots[k] = Path(root)
    if ls_errors:
        msg = "; ".join(ls_errors)
        raise ConfigError(f"{msg}. Fill in {GLOBAL_LOCAL.as_posix()}")
    return dc_roots


def load_style():
    """
    Reads ``svg-production/style.toml``.

    :returns: The style table.
    :rtype: dict
    """
    return read_toml(STYLE)


def get_parser(description=None):
    """
    Returns the standard argument parser with ``--config``.

    :param description: Parser description.
    :type description: str or None
    :returns: Parser; scripts may add their own arguments.
    :rtype: argparse.ArgumentParser
    """
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument(
        "--config",
        default=str(GLOBAL_PARAMS),
        help="Figure parameters.toml (global layers are always merged first).",
    )
    return parser
