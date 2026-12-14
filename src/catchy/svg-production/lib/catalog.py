"""
Catalog Module
==============

Thin adapter over the existing figure-note machinery: notes are discovered
under ``[vault] root`` and loaded with :class:`losalamos.notes.NoteCollFigure`,
exactly as ``catchy.build_figures`` and ``catchy.report_status`` do. Status
classification reuses :func:`catchy.report_status.classify_status` and chapter
inference reuses ``ScriptBuildFigures.get_chapter_from_label``. No parsing
logic lives here.

Only main-text figures (``C<nn>-mtx-<name>``) are handled. The note ``name``
is the figure identity; the book source cites it as ``\\Cref{<name>}``.

Key functions
-------------
:func:`load`
    All ``mtx`` notes of the selected chapter(s), any status.
:func:`select`
    The notes matching ``[select]``; concluded figures are always dropped.

Dependencies
------------
    ``pandas``, ``losalamos.notes``, ``catchy.report_status``,
    ``catchy.build_figures``.
"""

from pathlib import Path

import pandas as pd
from losalamos.notes import NoteCollFigure
from catchy.build_figures import ScriptBuildFigures
from catchy.report_status import classify_status


def chapter_number(value):
    """
    Parses a chapter given as ``"C05"``, ``"5"`` or a figure id.

    :param value: Chapter token or figure id.
    :type value: str or int
    :returns: The chapter number.
    :rtype: int
    """
    return ScriptBuildFigures.get_chapter_from_label(str(value))


def load(config):
    """
    Loads every ``mtx`` note of the chapter(s) implied by ``[select]``.

    With ``ids`` set, only the chapters of those ids are read; otherwise
    ``chapter`` (empty = all chapters).

    :param config: Merged configuration (needs ``[vault] root``).
    :type config: dict
    :returns: Catalog with one row per note (quotes stripped from text values).
    :rtype: pandas.DataFrame
    """
    vault = Path(config["vault"]["root"])
    dc_sel = config.get("select", {})
    ls_ids = dc_sel.get("ids") or []

    if ls_ids:
        ls_chn = sorted({chapter_number(i) for i in ls_ids})
    elif str(dc_sel.get("chapter", "")).strip():
        ls_chn = [chapter_number(dc_sel["chapter"])]
    else:
        ls_chn = None

    if ls_chn is None:
        ls_notes = sorted(vault.glob("chapter*/C*-mtx-*.md"))
    else:
        ls_notes = []
        for c in ls_chn:
            chn = ScriptBuildFigures.get_chapter_folder_name(c)
            ls_notes += sorted(vault.glob(f"{chn}/C*-mtx-*.md"))

    if not ls_notes:
        return pd.DataFrame()

    nc = NoteCollFigure()
    nc.load_list(ls_notes)
    df = nc.catalog.copy()
    for c in df.columns:
        df[c] = df[c].apply(lambda v: v.replace('"', "").strip() if isinstance(v, str) else v)
    df["status_class"] = df["status"].apply(classify_status)
    df["chapter"] = df["name"].apply(lambda n: f"C{chapter_number(n):02d}")
    return df.reset_index(drop=True)


def select(config):
    """
    Returns the notes matching ``[select]``.

    ``ids`` overrides the other filters. Otherwise ``status`` (compared via
    ``classify_status``, so ``"pending"`` matches every ``pending ...``) and
    ``category`` (exact, empty = all) apply. Concluded figures are always
    dropped, even when listed in ``ids``.

    :param config: Merged configuration.
    :type config: dict
    :returns: The selected catalog rows.
    :rtype: pandas.DataFrame
    """
    df = load(config)
    if df.empty:
        return df

    dc_sel = config.get("select", {})
    ls_ids = dc_sel.get("ids") or []

    if ls_ids:
        df = df[df["name"].isin(ls_ids)]
    else:
        status = str(dc_sel.get("status", "")).strip()
        if status:
            df = df[df["status_class"] == classify_status(status)]
        category = str(dc_sel.get("category", "")).strip()
        if category:
            df = df[df["category"] == category]

    df = df[df["status_class"] != "concluded"]
    return df.reset_index(drop=True)
