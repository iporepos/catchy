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
