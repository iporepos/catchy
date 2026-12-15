# MEMORY

## 2026-06-30 (SVG export docs)

- Updated docs in `views.py` and `plot_figures.py` to cover SVG export feature.
  - `Plotter._save_figure`: added docstring — writes two files: raster (`self.suffix`, default `jpeg`) + companion `.svg` at the same path.
  - `Plotter._setup_fig`: docstring updated — notes that `svg.fonttype = 'none'` is set so SVG fonts render as editable text, not paths.
  - `Plotter` class docstring: "Saving" bullet updated to mention raster + SVG.
  - Module header (`views.py`): `Plotter` description and Notes section updated with dual-output and SVG fonttype details.
  - `plot_figures.py` header: "Key paths" extended with output file line (`<name>.jpeg + <name>.svg`); step 7 in Behaviour updated to say "saves both a JPEG and a companion SVG".

## 2026-06-30 (continued)

- Added header docstrings to all 14 modules. Replaced `"""Head docs"""` placeholders in
  `reformat_svg_flags.py` and `reformat_svg_sizes.py`. Added missing module docstrings to
  `views.py`, `plots.py`, `bench1.py`. Upgraded thin docstring in `core.py` with full
  constants list, Script description, and import-time behaviour notes.

- Added `plot_figures.py` — new `ScriptPlotFigures(Script)` for data-based figure rendering.
  - Args: `--chapter N|all`, `--figure C01-mtx-name`, `-w`.
  - Safe mode (no `-w`): renders and calls `plt.show()` per figure instead of saving.
  - Write mode (`-w`): saves via `Plotter._save_figure()`, no display.
  - Spec file: `HERE / "data" / "specs.json"` (shipped with repo, not the external DATA_DIR).
  - Per-plotter overrides set in `processing()` before `plot.run()`:
    - `plot.data_dir    = DATA_DIR / "plots" / chn`  (external project CSV data)
    - `plot.output_root = FIGURES_DIR / chn / "plots"` (created automatically on first write)
    - `plot.show = False` (show is controlled explicitly, not via ship_fig)

- Restructured `data/specs.json`: added `chapter<NN>` top-level key grouping; removed
  redundant `chapter01/` prefix from all `"path"` entries — chapter resolved from hierarchy
  key in `plot_figures.py`.

## 2026-06-30

- Analysed full structure of `src/catchy/` (14 modules): pipeline order, dependencies, and module roles documented.
- Classified all scripts for idempotency: `setup_svg` is intentionally one-pass (overwrites SVGs for stand-by notes unconditionally, write-gate does not apply). `publish_src` and `publish_main` have no safe mode. All others are safe to re-run.
- Upgraded `README.md` with: overview, pipeline execution order, general warnings, CLI conventions, and a per-module micro reference (intent, run command, re-run safety, caveats).
- Notable bug flagged: `reformat_svg_sizes.py` class is named `ScriptReformatFonts` (copy-paste artifact, should be `ScriptReformatSizes`).

## 2026-09-11 (graceful error handling in build_figures)

- Added per-figure `try/except Exception` in `ScriptBuildFigures.processing()` (`src/catchy/build_figures.py`).
  - The batch loop no longer aborts on a bad SVG — failures are caught, the loop continues.
  - Two warning summaries printed at the end of each run:
    1. Figures skipped via `SKIP_FIGS` hard-coded list.
    2. Figures that failed to build, each with its error message.
  - `send_to_drive()` still runs after the loop, distributing whatever was successfully built.

## 2026-09-11 (move SKIP_FIGS to config.local.json)

- Removed hardcoded `SKIP_FIGS` class variable from `ScriptBuildFigures` in `src/catchy/build_figures.py`.
- Added `"skip_figs"` key to `config.local.json` (project root) with the same list.
- Skip check in `processing()` now reads `config.get("skip_figs", [])` — `config` is already in scope via `from catchy.core import *`.
- The `.get(..., [])` fallback makes the key optional in the JSON.

## 2026-11-04 07:38 (--recent flag and built-only distribution in build_figures)

- Added `--recent [HOURS]` to `ScriptBuildFigures` in `src/catchy/build_figures.py` (default `RECENT_HOURS = 24`, accepts decimals).
  - Selects figures with `status != 'stand-by'` whose paired SVG modification time is inside the window. This replaces the default `concluded`/`pending` filter for that run.
  - Ignored when `--figure` is set. Figures in `skip_figs` are still skipped.
  - When nothing matches, warns and stops before rendering or distribution.
- `send_to_drive()` now takes optional `ls_names`; `None` keeps the old send-everything behavior.
- `processing()` passes the figures built in the current run, on all runs. Older files in `STD_OUTPUT` and output from figures that failed partway are no longer copied.

## 2026-11-11 15:09 (lint_purge_authornotes script)

- Added `src/catchy/tex/manuscript/lint_purge_authornotes.py`: removes every `\authornote{...}` call (macro from `config_manuscript.tex`) from a `.tex` file.
  - CLI: positional file path, optional `-o/--output`. In-place runs back up to `backup/` next to the file; `-o` runs take no backup.
  - Brace-counting parser: nested groups and multi-line notes removed whole; `\authornote` definition, `\authornotes`, notes inside `%` comments, and escaped braces are left alone.
  - Whitespace: whole-line notes drop the line (and one of two resulting consecutive blanks); inline notes drop following spaces, or preceding spaces when followed by punctuation/EOL.
  - Line endings (LF/CRLF) preserved via `newline=''`. Unbalanced braces raise `ValueError` before anything is written.
  - `backup_file()` uses `bkp_folder / (stem + ts + suffix)`. The version in `lint_purge_decorations.py` (`bkp_folder / src.with_name(...)`) puts the backup next to the file instead of in `backup/` when given an absolute path; that file was not changed.

## 2026-11-17 06:05 (fixed-width tqdm progress bars)

- Added `PBAR_FORMAT = "{l_bar}{bar:50}{r_bar}"` to `src/catchy/core.py` (constants block, after `LOG_PREFIX`).
  - Keeps tqdm's default left/right text, but the bar itself is always 50 characters, regardless of terminal width.
- Passed `bar_format=PBAR_FORMAT` to every active `tqdm(...)` call (19 calls): `build_figures.py`, `build_catalog.py`, `reformat_svg_flags.py`, `reformat_svg_fonts.py`, `reformat_svg_sizes.py`, `setup_svg.py`, `standardize_svg.py`, `update_notes.py`.
  - The constant reaches each module via the existing `from catchy.core import *`.
  - The commented-out tqdm loop in `reformat_svg_flags.py` was left as is.

## 2026-11-17 08:01 (batch-aware write gate in build_figures)

- `ScriptBuildFigures` (`src/catchy/build_figures.py`) now defers the write confirmation until the batch size is known.
  - New class constant `LARGE_BATCH = 3` and instance flag `write_confirmed`.
  - `handle_mode()` override: with `-w`, prints the WRITING MODE banner and sets `self.write = True` without prompting; safe mode delegates to `Script.handle_mode()` unchanged.
  - `processing()`: after filtering and printing the list, if `self.write` and `len(df) >= LARGE_BATCH` and not yet confirmed → `gate_keeper()`. Yes sets `write_confirmed` (no re-ask in later chapters); No sets `self.write = False` (safe mode for the rest of the run, as before).
  - Batch size is per chapter (`--chapter all` processes chapters one at a time).
- `core.py` untouched; other scripts keep the upfront prompt.
- README `build_figures` section: added a note on the batch-aware gate.

## 2026-11-18 10:20 (tolerate Inkscape crash-on-exit in build_figures)

- Cause found: Inkscape 1.2.2 writes the PDF in `FigureSVG.to_pdf` stage 2 (`_crop.svg` -> pdf), then crashes on exit with `0xC0000374` (exit 3221226356). `check=True` in `losalamos` raised, so the figure was marked failed, its JPEG was skipped, and nothing was sent to drive. Seen on `C06-mtx-force`; File > Clean Up Document did not help.
- `ScriptBuildFigures._tolerate_exit_crash(func, expected_outputs, **kwargs)` (staticmethod, `src/catchy/build_figures.py`):
  - Records `t0`, calls `func`. On `subprocess.CalledProcessError`, accepts the step only if every expected output exists, is non-empty, and has `st_mtime >= t0` (`t0` taken 2 s early: Windows file timestamps use a coarser clock than `time.time()`, a fresh file was rejected in testing without the margin); otherwise re-raises.
  - Returns a warning string when tolerated, else None.
- `processing()`: PDF step goes through the handler with expected output `STD_OUTPUT / "<fig>_T1.pdf"`; tolerated figures go into new `ls_tolerated` and still into `ls_built` (JPEG built, sent to drive). Summary prints them as "built despite a renderer crash on exit".
- JPEG/PNG steps unchanged (`to_image` does not use `check=True`). `losalamos` untouched.
- Module header and README `build_figures` section updated with a note.

## 2026-11-19 12:18 (status report, decoupled from build_catalog)

- New `src/catchy/report_status.py` — `ScriptReportStatus(Script)`, read-only.
  - Per chapter: globs `chapterNN/C*-*-*.md`, loads with `NoteCollFigure`, counts `status` via module function `classify_status()` into concluded / pending / standby / undefined.
  - `classify_status()` duplicates the MVP rule of `build_catalog.get_status_mvp` on purpose (no import, to stay decoupled). Missing status → stand-by. If the catalog rule changes, update both.
  - `run()` override: after the chapter loop, `get_report()` builds the table (counts + `%` columns + TOTAL row) and prints it. `--sort progress` (default, highest %concluded first) or `chapter`.
  - `--plot`: `plot_report()` saves a 100% stacked barh chart to `STD_OUTPUT/status_report.png` (status colors: concluded green, pending yellow, standby orange, undefined gray). matplotlib imported lazily.
  - `--chapter` defaults to `all` (`parser.set_defaults`). `handle_mode` overridden: no write gate, no "press any key".
- `build_catalog.py` and `core.py` untouched.
- README: new `report_status` section after `build_catalog`.
- First run (all chapters): 563 figures, 69.4% concluded, 2.8% pending, 27.5% standby; one undefined (`C15-mtx-precipitation`, status `on going`).

## 2026-11-19 12:30 (status report chart: absolute numbers)

- `ScriptReportStatus.plot_report` (`src/catchy/report_status.py`): segment labels now show absolute counts instead of % (axis stays in %); label threshold lowered from 8% to 6% of bar width.
- Right of each bar: `n=<total>`, plus `| <N> pending` when the chapter has pending figures (pending segments are usually too narrow for an inside label). `xlim` widened 110 → 125 to fit it.

## 2026-11-19 12:31 (status report chart: stand-by count instead of pending)

- `plot_report`: the right-of-bar annotation now shows `| <N> stand-by` (was pending; misread request). Inside-segment count labels unchanged.

## 2026-12-12 18:08 (README: --chapter all --recent example)

- README `build_figures` examples: added `python build_figures.py --chapter all --recent -w`. Docs only; the combination already worked (no code change).

## 2026-12-14 07:42 (svg-production: first setup)

- Environment check (Kaiohshin, Py 3.13.5): numpy, Pillow, lxml, geopandas, shapely, cartopy, pandas, matplotlib, rasterio, losalamos present; renderer = Inkscape CLI (no cairosvg, not needed); Helvetica LT Std and Times LT Std installed. Nothing installed.
- Real note fields differ from svg-production/CLAUDE.md proposals: status values are `stand-by` / `pending <x>` / `concluded` (no `standby`/`drafted`); `size` empty in 91 of 439 mtx notes; no `layout` field (`panels` is always 1); kind = `category` (+ `subcategory`).
- Book source (`manuscript-2026-11-09`) has no `\label{fig:...}`: figures are `\figplaceholder{<id>}{<id>}{caption}` and cited `\Cref{<id>}`, so the note `name` (e.g. `C02-mtx-snow`) is the label.
- New in `src/catchy/svg-production/`: `parameters.toml` (global, anonymous), `parameters.local.toml` (real vault/book/data roots, git-ignored), `style.toml` (`[sizes]`, canvas, provisional plot/map values from CLAUDE.md, placeholder `[colors]`).
- New `lib/config.py` (4-layer deep merge, `require_paths`, `load_style`, `get_parser`), `lib/io.py` (`open_input` read-only, `out_path`/`figure_out` refuse paths outside `outputs/`, `data_path` for authors/derived refs), `lib/catalog.py` (`load`/`select` over `NoteCollFigure`; reuses `classify_status` and `ScriptBuildFigures.get_chapter_from_label`; concluded always dropped).
- `.gitignore`: added `*.local.toml`. Open issue: `lib/` and `catalog*` patterns also ignore `svg-production/lib/`.

## 2026-12-14 07:48 (svg-production: gitignore re-include, layout field check)

- `.gitignore`: appended `!src/catchy/svg-production/lib/` and `!src/catchy/svg-production/lib/catalog.py` (the Python-template `lib/` and custom `catalog*` patterns were hiding the helpers).
- Checked that a new `layout: RxC` YAML field in figure notes needs no losalamos change: `NoteBasic.load_metadata` keeps non-template keys (appended alphabetically), and `NoteCollFigure.catalog` gets a `layout` column (NaN for notes without it). Tested on scratchpad copies of two C02 notes; vault untouched.

## 2026-12-14 08:02 (svg-production: CLAUDE.md updated for the new templates)

- `src/catchy/svg-production/CLAUDE.md` only, no code: written rules now win over the templates (visual reference, ticks always snapped exactly); folder name corrected to `templates/`; colorbar lives in `maps.svg` (thickness 2.30 mm fixed, length adjustable).
- Missing `layout`/`size`: proposed per chapter from the `T0` drafts and captions, confirmed in chat, recorded in the figure's `parameters.toml`. Layout notation extended with `2+3` (panels per row) and `free` (irregular, placed by hand).

## 2026-12-14 08:04 (svg-production: CLAUDE.md, manual layout/size and placeholders)

- `src/catchy/svg-production/CLAUDE.md` only, no code. Replaces the 08:02 "propose from T0 drafts" step: the user sets `layout` and `size` in the notes, chapter by chapter, and names the chapter when it is ready.
- Mixed figures: a manual drawing counts as a panel in `layout`; its area gets a magenta (`#ff00ff`) path in a group `placeholder-<letter>`, listed in the report.

## 2026-12-14 08:11 (svg-production: first figure, C11-mtx-peak)

- New `lib/layout.py` (`parse_layout` accepts `1x3`, `1R3C`, `2+3`; `get_cells`, `even_height`) and `lib/plot.py` (closed-frame panels, exact ticks, live text, Bezier curves within 0.01 mm, color key). Only single-row figures are exercised so far.
- `style.toml` `[plot]`: added `inner_pad`, `ylabel_gap`, `series_stroke`, `curve_tolerance`, `key_length`, `key_spacing` (not in the templates, provisional).
- New `figures/C11-mtx-peak/` (`parameters.toml`, `make_data.py`, `figure.py`). The folder uses the full id because `mtx-<name>` repeats across chapters (e.g. `puzzle`). Output: 126 x 46 mm, panels b and c from the authors' CSVs.
- Panel a is computed: the authors' `Figure11-31-1` CSV is empty. Equation and parameters from the book; they reproduce panel b's file to 1e-14.
- Open with the authors: the T0 draft's panel a used a 30-day decay time (book: 15 days); panel c's file used D_L = 5.8e-8 (Pe = 250), the book says Pe = 25 (D_L = 5.8e-7).
- Not done yet: `run_batch.py`, `manifest.json`, `report.md`.

## 2026-12-14 08:34 (svg-production: tighter margins, hanging panel letter)

- `style.toml`: `[canvas] top` 3.0 -> 1.0, `bottom` 3.0 -> 1.0 (minimum, grows to the even height); `letter_offset` 1.25 -> 1.0, now measured to the frame's outer edge; `title_x` replaced by `title_hang = 3.5`.
- `lib/plot.py`: the panel letter hangs alone at the panel's left edge; title and y label align `title_hang` further in.
- `C11-mtx-peak`: `plot_height` 30 -> 28 to keep the frames square; figure is now 126 x 40 mm. Trial values: svg-production/CLAUDE.md still lists the old ones.

## 2026-12-14 08:36 (svg-production: side margin 0.3 mm, spacing rules updated)

- `style.toml` `[canvas] side` 1.0 -> 0.3. `C11-mtx-peak` rebuilt, still 126 x 40 mm.
- svg-production/CLAUDE.md spacing rules now match `style.toml` (side 0.3, top 1, bottom at least 1, title 1 mm above the plot). Hanging panel letter is the preferred style, not mandatory; there is no per-figure switch in the code yet.

## 2026-12-14 08:38 (svg-production: top margin 0.3 mm, gap measured from the title area)

- `style.toml`: `[canvas] top` 1.0 -> 0.3; `letter_offset` (1.0) is now measured from the bottom of the title area, descenders of p and g included, instead of the baseline.
- `lib/plot.py`: new `ASCENT` (0.74) and `DESCENT` (0.22) constants, from the Helvetica LT Std font file. The space is reserved even when a title has no descenders, so plots stay aligned.
- `C11-mtx-peak` rebuilt, still 126 x 40 mm. svg-production/CLAUDE.md rules updated to match.

## 2026-12-14 08:43 (svg-production: axis label gap, unit exponents, true minus)

- `style.toml` `[plot]`: new `axis_label_gap = 1.0` (axis label to nearest tick label, both axes) replaces `xlabel_offset`, `ylabel_x` and `ylabel_gap`.
- `lib/plot.py`: new `tick_label_reach` and `xlabel_drop`; `add_text` turns `^{...}` into raised live tspans (65%, super, as in the concluded sidecars); tick labels use the true minus (U+2212).
- `lib/layout.py`: `get_cells` now takes the left space of each panel and gives equal frame widths in a row, so panels with narrow tick labels take less room. Multi-row layouts are still untested.
- `C11-mtx-peak`: units now g m^-3 with exponent; still 126 x 40 mm. svg-production/CLAUDE.md rules updated; `templates/maps.svg` not edited (its colorbar still has hyphens and `mm/yr/decade`).

## 2026-12-14 08:45 (svg-production: standard line widths, square caps)

- `style.toml`: new `[lines]` (`noisy` 0.15, `detailed` 0.2, `smooth` 0.3, `strong` 0.4) replaces `series_stroke`. Each series picks one with `line` in the figure's `parameters.toml`.
- `lib/plot.py`: data lines and key samples use square caps. Frames, gridlines and ticks keep butt caps, as in the templates, because a square cap would lengthen ticks past the frame edge.
- `C11-mtx-peak`: both series set to `smooth`. svg-production/CLAUDE.md rule added.

## 2026-12-14 08:47 (svg-production: standard letter-to-title distance)

- `style.toml`: `title_hang` 3.5 -> 3.7 (default, start of letter to start of title); new `title_hang_tight = 3.0`, used when a figure sets `tight = true` under `[figure]`.
- `C11-mtx-peak` uses the default and is still 126 x 40 mm. svg-production/CLAUDE.md rule updated.

## 2026-12-14 08:50 (svg-production: column gap)

- `style.toml` `[canvas]`: `panel_gap` (4.0) split into `column_gap = 2.0`, `column_gap_tight = 1.0` and `row_gap = 4.0` (not used by the code yet). `tight = true` under `[figure]` now selects both the 3 mm hang and the 1 mm column gap.
- `C11-mtx-peak` rendered with all defaults, still 126 x 40 mm. svg-production/CLAUDE.md rule updated.

## 2026-12-14 08:51 (svg-production: default column gap 3 mm)

- `style.toml` `column_gap` 2.0 -> 3.0 (tight stays 1.0); svg-production/CLAUDE.md rule updated; `C11-mtx-peak` rebuilt.

## 2026-12-14 09:04 (svg-production: four chapter 11 figures, layout 0, _produced suffix)

- New figures: `C11-mtx-puzzle` (M, 2R1C, 126 x 70 mm), `C11-mtx-travel` (M, 2R1C, 126 x 86), `C11-mtx-infiltration` (S, layout 0, 83.5 x 48), `C11-mtx-propagation` (S, layout 0, grid 1x2, 83.5 x 52). All from the authors' CSVs; waiting for review. `C11-mtx-peak` was approved earlier and renders the same.
- `layout: 0` in a note = not panel-based: no letters, titles or hang. Plots can still form a grid, set with `grid` under `[figure]`.
- Outputs renamed to `<id>_produced.svg` / `.png`, so they are not confused with the canonical sidecars.
- New `lib/figure.py`: builds a figure from its `.toml` alone (multi-row layouts, `row_gap` now used). `C11-mtx-peak` keeps its own `figure.py`.
- `lib/plot.py`: `smooth_path` follows the curve length (steep and vertical curves), `clip_curve` cuts at axis limits, subscripts `_{...}`, dashed and straight-segment lines, reversed axes, names inside plots, color key with header and columns.

## 2026-12-14 09:08 (svg-production: travel and propagation updated from the notes)

- `C11-mtx-travel`: size M -> S in the note; rebuilt at 83.5 x 86 mm.
- `C11-mtx-propagation`: layout 0 -> 1R2C in the note; now lettered panels "Sand" and "Silt", 83.5 x 56 mm.

## 2026-12-14 09:10 (svg-production: travel plots at 2:3)

- `C11-mtx-travel`: `plot_height` 30 -> 47.26 mm, so each plot is 2:3 (height to width). Set by hand in its `parameters.toml`; recompute it if the size or margins change.

## 2026-12-14 09:15 (svg-production: C11-mtx-retention)

- New figure, same setup as `C11-mtx-travel`: S, 2R1C, 2:3 plots, 83.5 x 122 mm. Size S comes from the chat; the note still says M.
- No author data: `make_data.py` computes the curves from Chapter 10 (van Genuchten equations, Table 10.3). Checked against the authors' points for Figure 10.20a: median water content difference about 0.001.
- Open with the authors: Chapter 11 says silt falls "only marginally to 0.15" at -1 m; the Table 10.3 values give 0.42. An author note in Chapter 10 also says Table 10.3 is not consistent with Table 11.2.

## 2026-12-14 09:21 (svg-production: distribution and stochastic, placeholder panels)

- `C11-mtx-retention` approved.
- New figures: `C11-mtx-distribution` (M, 1R2C, 126 x 56 mm) and `C11-mtx-stochastic` (M, 2R1C, 126 x 110 mm). Panel b from the authors' CSVs; panel a is a magenta placeholder for the user's drawing. Waiting for review.
- `lib/figure.py` / `lib/plot.py`: `placeholder = true` in a panel draws letter, title and a magenta path in a group `placeholder-<letter>`, and prints its size. Series can use `marker = true` (filled points, `point_radius` in `style.toml` `[lines]`) and text values in `where`.
- The other chapter 11 figures built with `lib/figure.py` render exactly as before.

## 2026-12-14 09:55 (svg-production: schematic draft for stochastic, placeholder border)

- Placeholders are now a magenta border without fill (`lib/plot.py`); `C11-mtx-distribution` re-rendered.
- `C11-mtx-stochastic` is now size S. Panel a is a schematic drafted by its `figure.py` instead of a placeholder, aligned with panel b and on the same time scale (calendar time in a, travel time in b). Travel times and arriving masses follow Eqs. 11.68 and 11.73; only the events are chosen by hand, in `parameters.toml`.
- `lib/figure.py`: `build(config, drawings)` accepts functions that draw schematic panels; a panel can set its own `height`.

## 2026-12-14 10:03 (svg-production: schematic standard)

- Schematic plots use the same grey background and gridlines as data plots, with axes on the edges of a box aligned with the other panels' frames.
- Standard arrowhead: 1 mm base, 2 mm body (`arrow_base`, `arrow_body` in `style.toml`; `plot.add_arrow`).
- `C11-mtx-stochastic` rebuilt with both, now 83.5 x 106 mm. Third event raised from 0.625 to 0.8 of the mean depth so its arrow is longer than the arrowhead.

## 2026-12-14 10:05 (svg-production: auxiliary and measurement lines)

- Styles read from the user's updated `templates/plots.svg` into `[guides]` of `style.toml`; `plot.add_guide` and `plot.add_measure` draw them. The template's gaps between arrow tip and dashed line are uneven, so one value (0.3 mm) is used.
- `C11-mtx-stochastic` rebuilt with both.

## 2026-12-14 10:08 (svg-production: letter to title blank corrected)

- The standard 3.7 mm (3 mm tight) is the full blank between the letter area and the title. It had been applied from letter start to title start. `title_hang` is now 5.1 mm (4.4 tight), calibrated on the visible ink.
- Rebuilt: `C11-mtx-stochastic` and `C11-mtx-distribution`. The concluded figures with panels (peak, puzzle, travel, propagation, retention) still have the old spacing.

## 2026-12-14 10:15 (svg-production: schematic draft for distribution)

- `C11-mtx-distribution` panel a is now a schematic drafted by its `figure.py` (no placeholder left): exponential density of event depth, and an event hyetograph split at the interception capacity. Symbols follow the book (`p_net` instead of the sketch's `p_tr`).
- `lib/figure.py`: a schematic panel can reserve space for its axis symbols with `left` (mm).

## 2026-12-14 10:27 (svg-production: contrasting and actual)

- `C11-mtx-distribution` approved.
- `C11-mtx-contrasting` (L, layout 0, 172 x 112 mm): four sites, hourly record beside seasonal curves. `make_data.py` reduces the hourly files to daily maxima (same look at print size). Same vertical scales for all sites. Peak months from the hourly files (120, 118, 61, 85 mm) agree with the digitized curves (113, 120, 58, 85 mm).
- `C11-mtx-actual` (S, layout 0, 83.5 x 52 mm): INTERIM, traced from the draft scan by `trace.py`; overlay in `outputs/C11-mtx-actual/data/trace_check.png`. To be replaced by the HOAL data the authors plan to send.
- Shared library: column ratios, shared y labels, text tick labels, month axes, filled series. Earlier figures render the same before and after.

## 2026-12-14 10:33 (svg-production: fluxes and diurnal drafted)

- `C11-mtx-contrasting` and `C11-mtx-actual` (interim) approved.
- `C11-mtx-fluxes` (M, layout 0, 126 x 104 mm): seven schematic rows on one week, drawn by its own `figure.py`.
- `C11-mtx-diurnal` (M, layout 0, 126 x 88 mm): 2 x 2 grid with closed frames, because the sketch has numbers and units.
- Both follow the authors' sketches through control points in `parameters.toml`; no data exists. Waiting for review.
- For the authors: with the caption's relation (92.6 W m-2 = 1 mm/h), the energy curves of `diurnal` day 2 add up to about 9.8 mm/h at noon, but the sketch draws 4 mm/h of melt.

## 2026-12-14 10:39 (svg-production: open axes for schematics with numbers)

- `schematic = true` in a panel draws open axes ending in arrows instead of a closed frame; ticks and labels stay. `C11-mtx-diurnal` rebuilt with it.

## 2026-12-14 10:42 (svg-production: zero stretches in diurnal)

- `C11-mtx-diurnal`: short-wave, melt and outflow curves now run along zero when the process is at rest, over the full 24 hours.

## 2026-12-14 10:43 (svg-production: corners in schematic curves)

- `plot.get_corners`: where a flat stretch (two control points with equal y) meets a slope, the curve keeps a sharp corner. To avoid a corner, give the two points slightly different values.
- `C11-mtx-diurnal` day 2: melt and outflow both total 23.0 mm. Waiting for review.

## 2026-12-14 10:50 (svg-production: fluxes at size S)

- `C11-mtx-fluxes`: size changed to S by the author (83.5 x 104 mm). Rain and snow bars now have an outline and a pale fill, like the other series. "Capillary rise" and "Depression storage" labels moved to fit.

## 2026-12-14 10:52 (svg-production: zero floor and padding in fluxes)

- `C11-mtx-fluxes`: series run along zero when at rest; inner padding of 1.5 mm (left) and 1 mm (below zero), `pad_x` and `pad_y` in its `.toml`. Rows 10.8 mm instead of 11.5, so the figure stays 83.5 x 104 mm.
- `plot.cornered_path`: shared helper for curves with corners (same output as before for `diurnal`).

## 2026-12-14 10:52 (svg-production: fluxes and diurnal approved)

- `C11-mtx-fluxes` (S) and `C11-mtx-diurnal` (M) approved by the author.

## 2026-12-14 11:13 (svg-production: five schematics of chapter 11 drafted)

- Drafted from the authors' sketches, waiting for review: `C11-mtx-symmetry`, `C11-mtx-cycles`, `C11-mtx-phase` (M, layout 0), `C11-mtx-local` (M, 1R2C), `C11-mtx-upscaling` (L, 1R3C). No data exists for them.
- Symbols follow the book text, not the older notation of the sketches.
- New `lib/sketch.py` with the class `Sketch` for schematic plots; `figure.build` accepts `foot` in a panel.
- θ is set in Times New Roman Bold Italic because Times LT Std has no Greek letters.
- Without layout, not started: `C11-mtx-derivation`, `C11-mtx-fringe`, `C11-mtx-pulse`.
- For the authors: captions of `cycles` and `phase` mention (a), (b), (c), but their layout is 0 (no letters). The caption of `local` mentions contrasting soils, but the sketch has one line per plot.

## 2026-12-14 11:21 (svg-production: steps in phase)

- `C11-mtx-phase`: precipitation and recharge are now half-month steps with an outline and a pale fill, like the rain in the other schematics. Waiting for review.

## 2026-12-14 11:24 (svg-production: five schematics approved)

- `C11-mtx-symmetry`, `C11-mtx-cycles`, `C11-mtx-phase`, `C11-mtx-local` and `C11-mtx-upscaling` approved by the author.

## 2026-12-14 11:30 (svg-production: last chapter 11 schematics and C10 equilibrium)

- Drafted as bases for manual editing: `C11-mtx-derivation` (S), `C11-mtx-fringe` (S), `C11-mtx-pulse` (M), `C10-mtx-equilibrium` (M), all layout 0. Approved as bases on 2026-12-14 12:21.
- `C11-mtx-pulse` is computed from Eqs. 11.44 to 11.53 with c = 2 (the book gives 4 to 12; 2 is closer to the sketch).
- `C10-mtx-equilibrium` integrates Eq. 10.77 for a loam (Carsel and Parrish 1988), water table at 150 cm. Its note has no layout yet; the override is in its `.toml`.
- For the authors: in `derivation`, z points downwards as in the sketch, but the equations have z upwards, and the root uptake of the caption is not in the sketch; in `fringe`, the sketch has a question mark at the clay curve; in `pulse`, the text cites panels (a), (b), (c).

## 2026-12-14 13:48 (svg-production: rule for an empty layout)

- New rule in `svg-production/CLAUDE.md`: when a note's `layout` is empty (absent, `None` or an empty string), evaluate from the caption and context whether the plot needs panels, and record the result with its reason in the figure's `parameters.toml`. `0` still means no panels, and an empty `size` still waits for the user. No code changed.

## 2026-12-14 13:52 (svg-production: C10-mtx-equilibrium with panels)

- Rebuilt with layout 3+2 (M, 126 x 86 mm), evaluated under the new rule and confirmed by the user: (a) zero flux, (b) upward flux, (c) downward flux, (d) matric potential, (e) soil moisture. Same curves as before. Approved on 2026-12-14 13:52.
- The note still has no layout. For the authors: the text cites (b,c) as downward then upward, while the caption has upward in the centre (followed here), and the caption has no letters.

## 2026-12-14 13:58 (svg-production: draft before caption, C10-mtx-equilibrium with three panels)

- New rule in `svg-production/CLAUDE.md`: when draft and caption disagree on content or arrangement, follow the draft and report it. The caption gains weight only in critical cases, when the two clearly drift too far apart.
- `C10-mtx-equilibrium` rebuilt from the draft, replacing the five-panel version: layout 1R3C (M, 126 x 50 mm), (a) zero flux on three small axes, (b) total potential, (c) soil moisture, for upward (dashed), zero and two downward fluxes. Approved on 2026-12-14 13:59.
- Correction of the 13:52 entry: the text cites (b,c) as potential and moisture, not as downward and upward flux, so its order needs no change. For the authors: the caption still describes five parts, and the text speaks of matric potential where the draft has total potential.

## 2026-12-14 14:05 (new module: open_figure)

- Added `src/catchy/open_figure.py`: `--figure <name>` opens the canonical SVG from the vault in Inkscape; `--produced` also opens the one in `svg-production/outputs`. README entry added. No other code changed.
- Names come from the figure notes, so SVG files without a note (old versions) are ignored. A name that is not found gives up to 5 close names, compared by the short name, and opens nothing.
- Inkscape runs as a single program: when it is already open, new files appear as windows of the running session.

## 2026-12-14 14:26 (svg-production: C11-mtx-phase with panels)

- `C11-mtx-phase` rebuilt with layout 1R2C (M, 126 x 72 mm), asked for by the user: (a) in phase, (b) out of phase, as in the draft, the caption and the text. Same curves. The note still has layout 0; the override is in the figure's `.toml`. Frames moved right (0.36 and 0.22 mm) so the axis lines start exactly under the visible start of the titles. Approved on 2026-12-14 14:27.

## 2026-12-14 15:07 (svg-production: symbols follow the book)

- New rule in `svg-production/CLAUDE.md`: variable names come from the chapter's text and equations, even when the draft uses others. Every change is reported and noted in the figure's `.toml`.
- `C11-mtx-pulse` keeps i and i0 for the flux (the draft has f and f0), confirmed by the user. Note added to its `.toml`; the figure did not change.

## 2026-12-14 15:26 (svg-production: chapter 12, first pass)

- First drafts of the eleven stand-by figures, not approved yet: `C12-mtx-` clearing (L, 1R2C), combination (M, 1R3C), connection (S, 3R1C), dynamics (M, 2R1C), interaction (M, 1R2C), response (S, 1R2C), routing (M, 3R1C), scale (L, 1R3C), sensitivity (M, 1R2C), stormflow (M, 2R2C), yearly (M, 2R1C). The notes have no layout; these were evaluated from the drafts.
- Left as placeholders for later: clearing map, dynamics 3D views (and its moisture raster), scale 3D hillslope, stormflow map and nitrate raster.
- New `lib/parts.py` draws panels made of several parts from the `.toml`; `lib/figure.py` calls it. Five concluded figures rebuilt identical.
- Data: clearing and response from the authors; routing computed by its `make_data.py` and checked against Table 12.1; dynamics (`trace.py`) and stormflow read from the drafts, approximate.
- For the authors: response data give months while the caption says 1 day; the routing outflow for 800 m folds over itself, "not strictly correct" in the text; dynamics has three moments in the caption and two in the draft; stormflow letters differ between text and draft, and its second water table has no label or date.
- `C12-mtx-connectivity` and `C12-mtx-spring` are "pending plots", not included.

## 2026-12-14 15:58 (svg-production: chapter 12, the two pending plots)

- First drafts, asked for by the user, not approved yet: `C12-mtx-connectivity` (L, 1R2C, 172 x 88 mm) and `C12-mtx-spring` (M, 4R1C, 126 x 140 mm). Layouts evaluated from the drafts; their notes are still "pending plots". This replaces the last line of the 15:26 entry.
- Interim data: no author files, so all curves are traced from the drafts by each figure's `trace.py` (approximate). In connectivity the saturation area from 12:00 to about 12:30 is a straight line, because the red arrow of the draft hides it.
- Photos (two and four) are placeholders. Waiting for the authors: Dusan's help with connectivity; Muschalla's data, a photo from Graz and the period for spring (d).

## 2026-12-14 16:00 (svg-production: C12-mtx-yearly at size S)

- `C12-mtx-yearly` rebuilt at size S (83.5 x 70 mm, was M, 126 x 72 mm), asked for by the user, whose note now says S. Same curves, texts and layout. Not approved yet.

## 2026-12-14 16:02 (svg-production: merged bars)

- `C12-mtx-yearly`: the red series is now one stepped outline with a pale fill, resting on zero between the bars, like the earlier rain plots. Bars that nearly touch share an edge. Asked for by the user; same bar positions and heights.
- Done in `lib/parts.py` (`pulses`), so the rain plots of `C12-mtx-scale` (c) changed the same way. No other figure uses it.

## 2026-12-14 16:03 (svg-production: joined bars in scale and yearly)

- `C12-mtx-scale` (c): rain redrawn as joined bars per event, as in the draft (clusters), each just before the flow peak it causes. Heights are schematic. Flow curves unchanged.
- `C12-mtx-yearly`: the three close pairs that still had a thin gap are joined (bars moved by 0.005 to 0.009 of the time axis). Both asked for by the user; not approved yet.

## 2026-12-14 16:03 (svg-production: approvals in chapter 12)

- Approved by the user: `C12-mtx-yearly`, and the rain plots of `C12-mtx-scale` (c). The rest of scale is still a first draft, with the 3D hillslope (a) as a placeholder.

## 2026-12-14 16:06 (svg-production: fills in the sections of C12-mtx-interaction)

- `C12-mtx-interaction`, row A of both panels: pale brown for the soil, pale blue for the saturated zone below the water table, stronger blue for the stream and for the water the event adds (bank storage, recharge). Asked for by the user; not approved yet.
- Left of the stream the saturated zone is drawn level with the initial stage (t_0); the draft shows no water table there.
- `lib/parts.py`: areas of a scene accept `span`, which cuts them at two positions. combination, scale and sensitivity rebuilt identical.

## 2026-12-14 16:10 (svg-production: C12-mtx-interaction approved)

- `C12-mtx-interaction` approved by the user with the filled sections, as it is (no line from the "Bank storage" label to its wedge).

## 2026-12-14 16:16 (svg-production: C12-mtx-routing revised)

- `C12-mtx-routing` (M, 126 x 86 mm, was 104): the caption gives (a), (b), (c) to the rows, so they stay; the slope lengths are headings above the two columns. Plots closer, with shared axis labels; (b) lower (18 mm) and with 11 characteristic lines, one every 10 min of inflow.
- The outflow no longer folds back in time, as the user asked about: it has the steep front (shock) described in the text, placed by conservation of volume (800 m: at 68.0 min, from 1 to 10.7; 160 m: at 25.6 min, from 1 to 2.6). The fold of the draft stays as a thin dashed line. Assumes the slope already carries the base flow before the start. Not approved yet.
- For the authors: the text says the hydrograph in the figure is "not strictly correct", which now only holds for the dashed part.
- `lib/plot.py`: empty tick labels write no text element. All other figures of chapter 12 and five of chapter 11 rebuilt.

## 2026-12-14 16:24 (svg-production: front path in C12-mtx-routing)

- `C12-mtx-routing` (b): path of the steep front added, asked for by the user. It forms at about 64 m and 16.7 min and reaches 800 m at 68.0 min. The characteristic lines stop where they meet it; in the draft they cross. One line added at 0 min (12 in total), to show slow water caught by the front.
- Check in `make_data.py`: speed of the front at the outlet 0.294 m/s from its path, 0.295 m/s from conservation of water (160 m: 0.196 and 0.197). Not approved yet.
- For the authors: the text says faster flow overtakes slower flow "for the hillslope of 800 m"; in (b) the lines now merge into the front. The caption does not mention the front.

## 2026-12-14 16:27 (svg-production: side titles, C12-mtx-routing)

- `C12-mtx-routing` (M, 126 x 72 mm, was 86): panel letters and titles now stand in a column left of the plots, and the three rows are 1 mm apart, asked for by the user. Plots narrower (45 mm each, were 55); legends shortened. Same curves. Not approved yet.
- `lib/figure.py`: new `[figure] side_titles` and `row_gap`, and `head` in a panel, for panels with `parts`. The other twelve figures of chapter 12 and five of chapter 11 rebuilt identical.

## 2026-12-14 16:31 (svg-production: C12-mtx-routing, crossing flow lines and fills)

- `C12-mtx-routing` (M, 126 x 72 mm), asked for by the user: (b) is now "Propagation" (was "Characteristics"); both of its plots show the slope base (black, at 160 and 800 m), thin blue flow lines every 5 min of inflow that cross freely, and the steep front in navy on top. This replaces the dashed lines that stopped at the front.
- Inflow and outflow have a light transparent fill down to zero. Plots 47 mm wide. Not approved yet.
- For the authors: the caption says the characteristic lines are dashed; they are thin blue lines now. The only dashed line is the outflow without a front, in (c).
- `lib/plot.py`: `shade` for a series; `lib/parts.py`: `key_down`. The other twelve figures of chapter 12 and five of chapter 11 rebuilt identical.

## 2026-12-14 16:32 (svg-production: C12-mtx-routing approved)

- `C12-mtx-routing` approved by the user. Open for the authors: the caption (dashed lines, no mention of the front) and the "not strictly correct" sentence in the text.

## 2026-12-14 16:35 (svg-production: fills in stormflow and sensitivity)

- `C12-mtx-stormflow` (a): soil in pale brown and groundwater in pale blue below the water table of 1 June, down to the frame. `C12-mtx-sensitivity`: soil, groundwater below the lower water table, and a stronger blue for the extra water below the higher one. Same colours as interaction. Asked for by the user; not approved yet.
- `C12-mtx-sensitivity`: navy and teal replace the red and green of the draft, which neither caption nor text names. Navy is the intense or second storm, teal the weak or first one. All storms have a light transparent fill. A thin line marks the saturated length A in (b), a brace in the draft.
- For the authors: the text says both storms of (a) have the same total depth; the draft does not draw them with equal areas, and neither does the figure.
- `lib/sketch.py` and `lib/parts.py`: `shade` (opacity) for filled straight curves. The other figures of chapter 12 and five of chapter 11 rebuilt identical.

## 2026-12-14 16:41 (svg-production: equal storms in C12-mtx-sensitivity)

- `C12-mtx-sensitivity` (a): the long storm is lowered from 0.5 to 0.4156, so both storms have the same area (total depth), as the text says. Asked for by the user. The runoff p A (t_r - t_sat) stays larger for the intense storm, also as in the text. This settles the note to the authors of the previous entry.

## 2026-12-14 16:42 (svg-production: bedrock in C12-mtx-sensitivity)

- `C12-mtx-sensitivity`: light grey fill for the bedrock below both hillslopes, asked for by the user. Not approved yet.

## 2026-12-14 16:43 (svg-production: bedrock in C12-mtx-stormflow)

- `C12-mtx-stormflow` (a): light grey bedrock below the perched layer, as in sensitivity, asked for by the user. The groundwater fill now lies between the water table of 1 June and the bedrock.
- Correction of the earlier entries: the brown line of the draft is read as the top of the bedrock (base of the perched layer), not as a second water table. It has no legend in the draft, and the water table thins out onto it upslope, as the text says for June. Drawn black. To be confirmed by the authors.
- Labels "Flat" and "Steep" added to the two hillslopes, as in the draft; panel (d) uses the same names. Not approved yet.

## 2026-12-14 16:44 (svg-production: C12-mtx-sensitivity approved)

- `C12-mtx-sensitivity` approved by the user. The profile of `C12-mtx-stormflow` (a) is not approved yet.

## 2026-12-14 16:47 (svg-production: location map in C12-mtx-stormflow)

- `C12-mtx-stormflow` (b): the magenta placeholder is replaced by a minimal map of Australia: land, state borders and the site. No scale bar, north arrow, cities or state names. More can be added later; not approved yet.
- Data: Natural Earth 1:50m states (already on disk), projected to Australian Albers (EPSG:3577). New `make_data.py` writes `map.csv` under `outputs/`; islands under 1500 km2 are left out. The real folder is in the figure's own git-ignored `parameters.local.toml` (`[map] root`).
- Site at 31.833 S, 116.133 E, the locator given in chapter 12 (problem 4C). Red as the Susannah Brook circles in (d).
- The map is drawn by the figure's `figure.py`; nothing changed in `lib/`.

## 2026-12-14 16:50 (svg-production: base map in C12-mtx-stormflow)

- `C12-mtx-stormflow` (b): the Natural Earth I base map (1:50m, land cover colours with shaded relief) replaces the flat grey land, asked for by the user. Projected like the outlines by `make_data.py` and embedded in the SVG as a JPEG, cut to the coast with a clip path.
- `extent` in the figure's `parameters.toml`: `"land"` (current) or `"frame"`, which also shows the ocean and the neighbouring islands. Not approved yet.
- A Windows variable `PROJ_LIB`, set by another program (VTP), breaks `rasterio` projections. `make_data.py` ignores it for its own run; the system setting is untouched.

## 2026-12-14 16:50 (svg-production: whole-frame base map in C12-mtx-stormflow)

- `C12-mtx-stormflow` (b): the user chose the base map over the whole frame (`extent = "frame"`), with ocean and neighbouring islands.

## 2026-12-14 16:53 (svg-production: traced profile in C12-mtx-stormflow)

- `C12-mtx-stormflow` (a): land surface, water table and bedrock are traced from the draft by the new `trace.py` (approximate; tables under `outputs/`), with a rounded stream channel from a few hand-set points. Checked as an overlay on the draft. Added "Shallow well" in the key and "Stream" with a dashed line at 0 m, as in the draft. Not approved yet.
- Axis ticks of the draft are slightly uneven (up to 4 m along the slope); the outer ones are used. Wells moved by about 1 m to the same scale. Beyond about 115 m the draft hides the water table under the bedrock line; it is assumed to reach the bedrock at about 129 m.
- `lib/plot.py` and `lib/figure.py`: `key_box = true` in a series draws an upright box in the key instead of a line. The other twelve figures of chapter 12 and five of chapter 11 rebuilt identical.

## 2026-12-14 16:55 (svg-production: stormflow (a) and (b) approved)

- `C12-mtx-stormflow`: the profile (a) and the map (b) are approved by the user. Panel (c), the nitrate raster, is next: same size as (a), because both share the distance axis.

## 2026-12-14 17:00 (svg-production: nitrate raster in C12-mtx-stormflow)

- `C12-mtx-stormflow` (c): the placeholder is replaced by the nitrate field, rebuilt from the colours of the draft by the new `trace_raster.py` (values in mg/L in `nitrate.npz` under `outputs/`, approximate). About 29% of the raster was under ink and is filled from its neighbours. Not approved yet.
- Colour map `lapaz` (Crameri), reversed, chosen by the user; `cmap` in `parameters.toml` changes it. Colour bar with the geometry of `templates/maps.svg`, from 1 to 8 mg/L: the draft goes from 0 to 10 but has one colour above 7.75, so the arrows stand for lower and higher values.
- Same frame and distance axis as (a). Zone names and limits redrawn as text and paths. The grey block of the draft is left empty (read as missing data) and its arrow is left out (not explained anywhere); both for the authors to confirm. The labels 1 Oct and 1 Nov continue the draft's scale.
- The figure grows from 106 to 116 mm for the colour bar. No placeholders left in it. Nothing changed in `lib/` for this.

## 2026-12-14 17:01 (svg-production: contours in C12-mtx-stormflow)

- `C12-mtx-stormflow` (c): thin light grey contours every 1 mg/L from 2 to 8, asked for by the user. They are computed from the rebuilt values, slightly smoothed, not copied from the printed contours; levels, colour and width are in `parameters.toml`. Zone names moved a few metres to sit between them. Not approved yet.

## 2026-12-14 17:03 (svg-production: stormflow (c) approved)

- `C12-mtx-stormflow`: the nitrate raster (c) is approved by the user, as (a) and (b) before. Only (d), the removal plot, is still as in the first pass.

## 2026-12-14 17:04 (svg-production: fills in C12-mtx-combination)

- `C12-mtx-combination`: pale brown soil and light grey bedrock added to the three hillslopes, same colours as sensitivity and stormflow. Asked for by the user. Not approved yet.

## 2026-12-14 17:05 (svg-production: C12-mtx-combination approved)

- `C12-mtx-combination` approved by the user with two fixes: H_i ≈ 1 in (c), as in the book text, instead of the draft's ~, and the figure is 58 mm high instead of 60 (less empty space at the bottom).

## 2026-12-14 17:06 (svg-production: more room in C12-mtx-combination (b))

- `C12-mtx-combination` (b): the soil layer is thinner, so there are 6.2 mm above the land surface (2.9 before) and 4.8 mm of bedrock (2.4 before). Asked for by the user, who will add a tree by hand. Same figure height.

## 2026-12-14 17:08 (svg-production: rain and flow merged in C12-mtx-dynamics)

- `C12-mtx-dynamics`: in both panels the rain plot sits directly on the flow plot and they share the date axis; no date labels under the rain. Asked for by the user. They also share the unit (mm h^-1, missing before), have their names inside, and the line of the current time runs through both. Rain got its pale fill. The figure is 102 mm high instead of 110. Not approved yet.
- `lib/parts.py`: `now` (strong vertical line) and `label_down` (shared y label) for data parts. The other twelve figures of chapter 12 and five of chapter 11 rebuilt identical.

## 2026-12-14 17:10 (svg-production: rain, flow and snapshot line in C12-mtx-dynamics)

- `C12-mtx-dynamics`, asked for by the user: the line of the moment shown is dark red (#8b1a1a) instead of black, so it is not taken for an axis; zero sits on the floor of the rain and flow plots, which are stretched to their largest values; rain has a thicker line (0.3) and both have a fill. The flow plot is taller, so the figure is 108 mm high. Not approved yet.
- For the authors: the caption says "the vertical black line indicates the time in the experiment"; it must become dark red.
- `lib/plot.py`: `pad` in a y axis replaces the inner padding below and above. `lib/parts.py`: `now_color`. Eleven other figures of chapter 12 and five of chapter 11 rebuilt identical; `C12-mtx-connectivity` differs only by rounding in the fourth decimal (0.0001 mm).

## 2026-12-14 17:11 (svg-production: equal rain and flow plots in C12-mtx-dynamics)

- `C12-mtx-dynamics`, asked for by the user: rain and flow plots have the same height (9 mm), the 0.5 tick of the flow keeps no label, and the rain plot has no padding below zero, so the white gridline no longer crosses the ticks. The figure is back to 102 mm. Not approved yet.

## 2026-12-14 17:13 (svg-production: zero floor of the rain in C12-mtx-dynamics)

- `C12-mtx-dynamics`: the zero line of the rain is visible again, 1.5 mm above the frame and clear of the ticks. This is what the user meant, and it replaces the zero padding of the previous entry. Not approved yet.

## 2026-12-14 17:14 (svg-production: gap and soil fill in C12-mtx-dynamics)

- `C12-mtx-dynamics`, asked for by the user: 1 mm between the rain and flow plots, same plot sizes and figure height, so the date label is closer to the section. The section is soil (#efe6da) above the water table and groundwater (#d2e2f1) below it. Past the outer wells the groundwater fill is extrapolated with the slope of the last two wells; the line itself stops at the wells, as in the draft. Not approved yet.

## 2026-12-14 17:16 (svg-production: water table line and height axis in C12-mtx-dynamics)

- `C12-mtx-dynamics`, asked for by the user: the water table is a line of 0.3 mm (was 0.4) without dots, and the height axis goes from 0 to 6 m (was 0 to 9), which cuts the upper part of the hillslope from 17 m upslope. Trial, not approved yet.

## 2026-12-14 17:17 (svg-production: taller section with bedrock in C12-mtx-dynamics)

- `C12-mtx-dynamics`, asked for by the user: the water table plot is 19 mm high, the same as the rain and flow plots together with their gap; the full hillslope is shown again (replaces the cut at 6 m); the area below the base has the bedrock fill (#d6d4d1) down to the frame. The figure is 116 mm high. Not approved yet.
- For the authors: the Landscape Evolution Observatory is a built hillslope, so what lies under its soil is the base of the structure, not natural bedrock.

## 2026-12-14 17:19 (svg-production: small dots and previous water table in C12-mtx-dynamics)

- `C12-mtx-dynamics`, asked for by the user: the dots of the wells are back, smaller (radius 0.4 mm instead of 0.6), and panel (b) shows the water table of panel (a) as a thin dashed line (0.2 mm). The dashed line is not in the draft, so the caption should mention it. Not approved yet.
- `lib/plot.py`: optional `radius` (mm) for series with `marker`. The other twelve figures of chapter 12 and five of chapter 11 rebuilt identical.

## 2026-12-14 17:26 (svg-production: 3D water table views in C12-mtx-dynamics)

- `C12-mtx-dynamics`: plots on the right approved by the user. The two placeholders are replaced by 3D views drawn as paths from the authors' data (folder `Chapter 12/Minseok_Peter_Fig12.12`, named by the user): terrain grid `LEO-DEM.csv` (60 x 24 cells) and 15 wells in `Data(East)_export.xlsx`. `make_data.py` takes the wells at the two marked moments (5 December 09:15, 8 December 08:00). First version, not approved yet.
- As in the draft, soil and water depths are drawn three times deeper; checked against the data (soil 1 m, drawn as 3 m). The section on the right has the same stretch, without saying so.
- The table also has the measured rain and discharge per minute and the soil moisture sensors. The traced flow differs 0.015 mm/h on average from the measured one. The red lines (day 5.55 and 8.27) were read from the draft; the marked moments are day 5.39 and 8.33.
- For the authors: the first well has the same name as the fourth (3 m, -1.5 m); placed at 1 m, 0 m because its values match that point of the draft.
- `lib/figure.py`: a drawing function can be added to a panel with `parts`. The other twelve figures of chapter 12 and five of chapter 11 rebuilt identical.

## 2026-12-14 17:30 (svg-production: larger 3D views in C12-mtx-dynamics)

- `C12-mtx-dynamics`: the 3D views are 16 % larger and run to the left edge of the figure, under the panel letter (no hanging layout for them; asked for by the user, who is happy with the data and the result). Figure size unchanged, 126 x 116 mm.
- The user will give the colours of the 3D views later; they are all in `colors` under `[view]` in the figure's `parameters.toml`.

## 2026-12-14 17:34 (svg-production: canonical bedrock colour)

- Canonical bedrock colour given by the user: #bab7c0, stored as `bedrock` in `style.toml`. Applied in `C12-mtx-dynamics`: section and side of the 3D block; the base surface (#dddbe0) and the toe (#a5a1ad) are lighter and darker tones of it. Other figures unchanged.

## 2026-12-14 17:34 (svg-production: canonical colours)

- Canonical colours given by the user, stored in `style.toml` `[colors]`: soil #ede6e2, soil_line #483737, groundwater_fill #378bab at 38 %, groundwater_line #3e7099, blue (generic) #28479f, rain_line #6050bf, rain_fill #c6bbe2 at 45 %, flow_line (and open water) #6a91c7, flow_fill #376eab at 38 %. The user listed #3e7099 as a second "groundwater fill"; taken as the line.
- Applied in `C12-mtx-dynamics` only. The old names (rain, streamflow, groundwater) and the other figures keep their colours until the user asks.
- `lib/plot.py`: fills with eight digits carry their opacity, and `shade_color` gives the fill under a line its own colour. The other twelve figures of chapter 12 and five of chapter 11 rebuilt identical.

## 2026-12-14 17:38 (svg-production: canonical colours in chapter 12)

- The canonical colours are now in all chapter 12 figures, and recorded as a rule in `svg-production/CLAUDE.md` (asked for by the user). Only colours changed, except in `C12-mtx-interaction` and `C12-mtx-sensitivity`: their water areas were cut to meet at the edges, because the new fills are transparent.
- `groundwater_added` (#3e7099 at 60 %) is derived, not given by the user: water that an event adds above the old water table. In `C12-mtx-response` the four levels are tones of the groundwater line. In `C12-mtx-spring` (d) the areas are opaque versions.
- Kept: red, green and blue hues named in the caption of `C12-mtx-yearly`; red and teal of `C12-mtx-clearing`; teal of `C12-mtx-sensitivity`; purple inflow of `C12-mtx-routing` (it is not rain); nitrate colours and red site in `C12-mtx-stormflow`.
- `lib/parts.py`: fills may be colour names, hatches take the colour of their line, water table triangles use `groundwater_line`. Five chapter 11 figures rebuilt identical.
- `C12-mtx-dynamics`, asked for by the user: date axis label is "Days"; everything of the 3D views stays left of 58.1 mm, 1 mm clear of the plots on the right, so a clean rectangle can be cut around them (views 2 % smaller).

## 2026-12-14 17:40 (svg-production: water table line corrected)

- The user corrected the groundwater colours: #28479f is the standard water table line (`groundwater_line`), and #3e7099 is the solid groundwater fill (`groundwater_solid`). This replaces the earlier reading of #3e7099 as the line. Applied in all chapter 12 figures with groundwater; `C12-mtx-response` uses tones of the new blue, the seepage area in `C12-mtx-spring` (d) the solid fill.

## 2026-12-14 17:41 (svg-production: flow fill in C12-mtx-spring)

- `C12-mtx-spring`, asked for by the user: the flow of the three springs (a to c) has the canonical flow fill down to zero. Not approved yet.

## 2026-12-14 17:41 (svg-production: fills in C12-mtx-connection)

- `C12-mtx-connection`, asked for by the user: both recharge curves are filled down to the zero floor, (b) with its own green at the opacity of the canonical fills, (c) with the canonical groundwater fill. Not approved yet.

## 2026-12-14 17:42 (svg-production: zero gap kept)

- Decided by the user: `C12-mtx-spring` keeps the gap between zero and the frame, also with the fills.

## 2026-12-14 17:43 (svg-production: side titles in C12-mtx-spring)

- `C12-mtx-spring`, asked for by the user: letters and titles stand left of the plots (`side_titles`, as in `C12-mtx-routing`), rows 1 mm apart. Height 110 mm instead of 140; plots keep their 24 mm height but are narrower, photo areas 26 x 24.2 mm instead of 32 x 24.2.
- Follows from that: (a) to (c) share the month labels below (c), and the key of (d) is stacked because three columns no longer fit. Not approved yet.

## 2026-12-14 17:44 (svg-production: months in every panel of C12-mtx-spring)

- `C12-mtx-spring`, asked for by the user: (a), (b) and (c) each have their own month labels again. This replaces the shared labels below (c).

## 2026-12-14 17:46 (svg-production: fills in C12-mtx-connectivity)

- `C12-mtx-connectivity`, asked for by the user: the three series of (a) are filled down to zero with the canonical rain, groundwater and flow fills. Not approved yet.

## 2026-12-14 17:47 (svg-production: no fill under the cumulative curve)

- `C12-mtx-connectivity`, asked for by the user: the cumulative precipitation has no fill; saturation area and runoff keep theirs.

## 2026-12-14 18:06 (svg-production: flow fill in C12-mtx-scale)

- `C12-mtx-scale`, asked for by the user: the three flow curves of (c) are filled down to zero with the canonical flow fill. Not approved yet.

## 2026-12-14 19:23 (svg-production: first pass of chapter 13)

- New rule given by the user: a missing `size` is decided by us. S: one topic, small components, simple curves. M: the most common, several panels without much detail. L: mostly horizontal, with a lot of information, never for two simple themes. Recorded in `svg-production/CLAUDE.md`, section 4.
- First pass of the 12 stand-by figures, none approved yet. Sizes decided: S `basinschematic`, `puzzle`; M `convolution`, `exchange`, `nesting`, `nonlinearity`, `resonance`, `skewness`, `structures`; L `coarsegraining`. From the notes: M `continuum`, L `hysteresis`.
- Placeholders for complex panels (asked for by the user): `coarsegraining` (a) and (b, with its five small plots in place), `continuum` (c), `convolution` (a) and (b), `nesting` (a), `structures` plan views in (a) and (b).
- Curves are computed by each figure's `make_data.py` with the new `lib/synthetic.py`, so that panels agree (same storms, same volumes). `convolution` uses the book's numbers and the c_k (0.14 m/s) and D (1.98 m2/s) recovered from the authors' fitted distribution at 590 m; the base of the hillslope triangle (7500 s) is assumed. `nesting` and `puzzle` are invented series until there are measurements.
- Symbols changed to the book's: p (draft P or i), C_Q and P_d (r_c, P), u_h and f_c (Q), u_c (u_f), T_r (T).
- `lib/parts.py`: `dots`, `markers`, `arrows`, `areas` between curves and curves from derived data. Chapter 12 (13 figures) and five chapter 11 figures rebuilt identical.

## 2026-12-15 07:26 (svg-production: depth notation)

- Decided by the user: z is elevation, positive upward, zero at the ground surface (as in the text of chapters 10 and 11 and the symbol list). A depth axis pointing down is named **−z**.
- Figures listed for the change (not done yet, "not now"): C11 pulse, cycles, fringe, upscaling (a), derivation (z up, swap q(z) labels), propagation ("Elevation (m)", 0 to −4); vault only: C10-mtx-horizons, C10-mtx-plant, C11-mtx-series (label only). Unchanged: C11-mtx-peak (positive depth, as in the solute text), C10-box-lysimeter (already −z).

## 2026-12-15 11:22 (svg-production: second pass of C13-mtx-nesting)

- `C13-mtx-nesting`, asked for by the user: the map alone in the first column; the second column is wider (47.5 to 64.5) and holds the three hydrographs above (c) and (d), now side by side and square (28.2 mm). Size stays M, 126 x 88 mm. Not approved yet.
- The hydrographs share one colour (`flow_line`) with a subtle fill (the flow fill at half its opacity).
- (c) and (d) are parts of panel b with their own `letter` and `title`, drawn by `add_titles` in the figure's `figure.py`; `lib/` is unchanged.

## 2026-12-15 11:26 (svg-production: colours of C13-mtx-nesting)

- `C13-mtx-nesting`, decided by the user: (c) and (d) keep three colours. The 10 km2 curve is now plum (`#a3568f`, proposed, not approved yet), because its light blue is the colour of all the hydrographs in (b).

## 2026-12-15 11:26 (svg-production: only blues in C13-mtx-nesting)

- `C13-mtx-nesting`, decided by the user: colours by catchment size, only blues, replacing the single colour of (b) and the plum and teal of (c) and (d). Light blue (`#97c5ec`) for 1 km2, the canonical `flow_line` for 10 km2, navy (`#1b2c66`) for 100 km2, the same in (b), (c) and (d). The fills are the line colours made transparent. The two new tones are proposed, not approved yet.

## 2026-12-15 11:27 (svg-production: small catchment toward rain in C13-mtx-nesting)

- `C13-mtx-nesting`, asked for by the user: the 1 km2 catchment goes from light blue to a light purple-blue (`#a7a3ea`), toward the canonical rain colour, because the flow of a small catchment is close to rainfall. Same in (b), (c) and (d). Tone not approved yet.

## 2026-12-15 11:28 (svg-production: stronger lines in C13-mtx-nesting)

- `C13-mtx-nesting`, asked for by the user: stronger lines for the first two catchments, in (b), (c) and (d): 1 km2 `#7d74dc`, 10 km2 `#3f76bf` (a stronger `flow_line`; the canonical colour in `style.toml` is unchanged). Fills and navy unchanged. Tones not approved yet.

## 2026-12-15 11:31 (svg-production: C13-mtx-nesting needs real data)

- The caption says "Observed time series" (Erlauf subcatchments, 3 months, HOAL) and the authors' chapter 13 folder has no file named for it. Needed: streamflow at the 1, 10 and 100 km2 gauges for the same 3 months, catchment areas, annual flood peaks or fitted curves, and catchment outlines.
- Asked for by the user: red text "Schematic plots, missing data" above the hydrographs (group `warning-b` in the SVG). It comes from `warning` under `[panels.b]` in the figure's `parameters.toml`; delete that line when the data arrives.

## 2026-12-15 13:20 (svg-production: map axes in C13-mtx-exchange)

- `C13-mtx-exchange`, asked for by the user: the plan view (a) has x and y arrow axes along its left and bottom edges, to show that it is a map. Drawn by `add_axes` in the figure's `figure.py`; `lib/` is unchanged. Not approved yet.
- Same figure: no space reserved below (b) to (d), as their t sits inside the plots; the size stays 126 x 76 mm.

## 2026-12-15 13:44 (svg-production: C13-mtx-hysteresis at size S)

- `C13-mtx-hysteresis`, asked for by the user: size S instead of the note's L, with the panels stacked (2R1C). The flood wave is more landscape (77.7 x 28 mm) and the rating curve closer to a square (77.7 x 58 mm). Curves unchanged; labels moved to fit. The caption and the text mention no left or right. Not approved yet. The note still says L.

## 2026-12-15 13:45 (svg-production: axes in C13-mtx-hysteresis)

- `C13-mtx-hysteresis`, asked for by the user: the flood wave (a) has z (elevation, positive upward) and x arrow axes, drawn by `add_axes` in the figure's `figure.py` (same function as in `C13-mtx-exchange`). Size now 83.5 x 104 mm. Not approved yet.
- In (a) the water at B is about 14% shallower than at A, while (b) puts them at the same stage. Reported; the user said it is fine, so B stays.

## 2026-12-15 13:47 (svg-production: C13-mtx-hysteresis made physically consistent)

- `C13-mtx-hysteresis`, asked for by the user (replaces "B stays" above): the wave in (a) is now the stage curve of (b) placed along the river, computed by `make_data.py`. A and B have the same depth in (a) and the same stage in (b), and the water surface falls downstream everywhere (before, it rose behind the crest, so S_f was negative at B). Slopes: S_0 0.54, S_f 0.15 at B and 1.46 at A, in panel fractions.
- The slopes in (a) are exaggerated and not those used for the loop in (b). The rating curve is unchanged. The shape departs from the draft: steeper bed, shallower water, no hump. The separate S_f label is gone. Not approved yet.

## 2026-12-15 14:07 (svg-production: special ticks in C13-mtx-nonlinearity)

- `C13-mtx-nonlinearity`, asked for by the user: the special values on the axes of (b) and (d) have standard ticks (inside, 0.9 mm) and tick labels (2.2 px, 1 mm from the axis): K_s,eff and mean K_s; mean P_d and P_d,eff. Drawn by `add_ticks` in the figure's `figure.py` from `ticks_x` and `ticks_y`; `lib/` is unchanged.
- Added the average of C_Q on the y axis of both, which the draft has and the first pass missed. Size now 126 x 64 mm. Not approved yet.

## 2026-12-15 14:12 (svg-production: sigma in C13-mtx-nonlinearity)

- `C13-mtx-nonlinearity`, asked for by the user: standard measurement lines with σ on each side of the mean in the four plots, with dashed guides at one standard deviation (0.55 and 1.45 of the mean), where the red arrows stand. One standard deviation, and its value of 0.45 of the mean, are our assumptions, for the authors to confirm. Not approved yet.
- The user turns the red horizontal lines of (b) and (d) into auxiliary dashed lines by hand, up to the y axis: the value of C_Q at the mean. They are unchanged here.

## 2026-12-15 14:34 (svg-production: C13-mtx-skewness at size S, in scale)

- `C13-mtx-skewness`, asked for by the user: size S (83.5 x 114 mm), five stacked panels with letters, one time axis long enough for the groundwater tail, curves in scale. Vertical scale: one for (a) and (b), another for (c), (d) and (e), so the panel heights differ.
- Toy values changed so that small curves stay readable: slower hillslope (0.03, 0.06), longer channel times (0.16 and 0.62), groundwater volume 0.5 of the event. Skewness: hillslope 1.94, channels -0.46, small catchment 1.27, large -0.18, large with groundwater 1.28. Not approved yet.

## 2026-12-15 14:43 (svg-production: groundwater of C13-mtx-skewness)

- `C13-mtx-skewness`, asked for by the user: the groundwater is a more centred curve that peaks after the event, under its recession, so (e) is a typical hydrograph with a long right tail. Before, it peaked early and lifted the rising limb. Groundwater is now 1.2 times the event volume (0.5 before).
- Values now: hillslope (0.03, 0.05), channel times 0.16 and 0.5, groundwater (0.18, 4). These and the skewness below replace those of the entry above: hillslope 1.91, channels -0.46, small 1.07, large -0.16, large with groundwater 1.25. Not approved yet.

## 2026-12-15 14:45 (svg-production: sharper peak in C13-mtx-skewness)

- `C13-mtx-skewness`, asked for by the user: a sharper final hydrograph, through the large catchment. The area function is more peaked (exponents 3 and 0.4) and the large channel time is 0.45; the small catchment uses the same area function, so it is sharper too. Hillslope and groundwater unchanged. Size now 83.5 x 116 mm.
- Skewness now: channels -0.75, small 1.21, large -0.13, large with groundwater 1.34. Not approved yet.

## 2026-12-15 14:48 (svg-production: smooth recession in C13-mtx-skewness)

- `C13-mtx-skewness`, asked for by the user: groundwater delayed for a smooth recession limb. It is now a slow store (0.3, 1.5) routed through the large catchment's channels, so it starts later (about twice as late) but peaks at about the same time, and then drains steadily. Volume 1.5 times the event.
- Only moving its peak later was tried and left out: it makes a flat shelf after the event. Checked: the total always falls after the peak and its recession has no hump. Skewness of the large catchment with groundwater 1.27. Size 83.5 x 118 mm. Not approved yet.

## 2026-12-15 14:49 (svg-production: equal heights in C13-mtx-skewness)

- `C13-mtx-skewness`, asked for by the user: the five plots have the same height (15.8 mm, the mean of before, so the figure stays 83.5 x 118 mm). (a) and (b) share one vertical axis, and (c), (d) and (e) share another. Curves unchanged. Not approved yet.

## 2026-12-15 15:09 (svg-production: C13-mtx-structures with four panels)

- `C13-mtx-structures`, size and arrangement from the user: L (172 x 60 mm), four panels side by side in the caption's order (unregulated reach, floodplain storage, on-line reservoir, off-line reservoir). Each has a mini map with x and y axes over the hydrographs of A and B. The maps are first sketches that the user will refine.
- `figure.py` draws the maps from settings in the `.toml`; one river is shared by the four. `lib/` unchanged. `make_data.py` also computes the reach and the floodplain, from the same inflow.
- Colours (not locked by the authors): A `flow_line`, B `blue` (was red); green for water into storage and red for water back, as in `C13-mtx-exchange`. Not approved yet.
