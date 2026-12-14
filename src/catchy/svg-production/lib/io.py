"""
IO Module
=========

Read and write guards for svg-production scripts.

Everything outside ``svg-production/outputs/`` is read-only: the vault, the
sidecar SVGs, the book source, the author data and the rest of the repo.
Scripts open inputs through :func:`open_input` and build every output path
through :func:`out_path`, which refuses anything that does not resolve under
``outputs/``.

Key functions
-------------
:func:`open_input`
    Opens a file for reading only.
:func:`out_path`
    Returns a path under ``outputs/`` and creates its parent folders.
:func:`figure_out`
    Shortcut for ``outputs/<figure-id>/...``.
:func:`data_path`
    Resolves a ``{file, source}`` data reference (``authors`` or ``derived``).

Dependencies
------------
    Standard library only: ``pathlib``.
"""

from pathlib import Path

OUTPUTS_DIR = Path(__file__).resolve().parents[1] / "outputs"

SOURCES = ("authors", "derived")


def open_input(path, mode="r", **kwargs):
    """
    Opens a file for reading; any writing mode is refused.

    :param path: File to open.
    :type path: str or pathlib.Path
    :param mode: ``"r"`` or ``"rb"``.
    :type mode: str
    :param kwargs: Passed to :func:`open` (e.g. ``encoding``).
    :returns: The open file object.
    :raises PermissionError: If ``mode`` would write.
    """
    if any(c in mode for c in "wax+"):
        raise PermissionError(f"inputs are read-only (mode '{mode}'): {path}")
    return open(path, mode, **kwargs)


def out_path(*parts):
    """
    Builds a path under ``outputs/`` and creates its parent folders.

    :param parts: Path parts relative to ``outputs/``.
    :type parts: str or pathlib.Path
    :returns: The resolved output path.
    :rtype: pathlib.Path
    :raises PermissionError: If the path does not resolve under ``outputs/``.
    """
    root = OUTPUTS_DIR.resolve()
    p = root.joinpath(*parts).resolve()
    if p == root or not p.is_relative_to(root):
        raise PermissionError(f"refusing to write outside outputs/: {p}")
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def figure_out(fig_id, *parts):
    """
    Builds a path under ``outputs/<fig_id>/``.

    :param fig_id: Figure id, e.g. ``"C02-mtx-snow"``.
    :type fig_id: str
    :param parts: Path parts relative to the figure folder.
    :type parts: str
    :returns: The resolved output path.
    :rtype: pathlib.Path
    """
    return out_path(fig_id, *parts)


def data_path(ref, config, fig_id):
    """
    Resolves a data reference from a figure's ``.toml``.

    ``authors`` files are relative to ``[data] root`` (read-only);
    ``derived`` files are relative to ``outputs/<fig_id>/data/``.

    :param ref: Table with ``file`` and ``source`` keys.
    :type ref: dict
    :param config: Merged configuration.
    :type config: dict
    :param fig_id: Figure id.
    :type fig_id: str
    :returns: The resolved path (existence is not checked).
    :rtype: pathlib.Path
    :raises ValueError: If ``source`` is unknown or ``[data] root`` is empty.
    """
    source = ref.get("source")
    if source not in SOURCES:
        raise ValueError(f"data source must be one of {SOURCES}, got '{source}'")
    if source == "derived":
        return figure_out(fig_id, "data", ref["file"])
    root = str(config.get("data", {}).get("root", "")).strip()
    if not root:
        raise ValueError("[data] root is empty")
    return Path(root) / ref["file"]
