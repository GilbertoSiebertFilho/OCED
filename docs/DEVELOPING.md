# Developing OCED

For whoever continues OCED (Olds College Extract Data). README.md says what the app does for its user; this page says
how the code is built, how to run and test it, the rules a change must keep and how a version is released. Every
module also starts with a long docstring that says what it does and why: read the docstring of a module before
changing it.

The repository is public. Grower data (monitor cards, exports, boundaries, results), the names of growers, fields,
trials, machines and operators, serial numbers and the figures of real fields never go into it: not in the code, the
tests, the documents or the commit messages. `.gitignore` lets only code and documents in (a whitelist: `*.py`,
`*.md`, `*.txt`, `*.bat`, the brand assets, the replay player, the Streamlit config, the logo's assets made by
`app/logo/make_logo.py` and `app/make_shortcut.ps1`).

## Contents

1. Architecture: app and engine, the modules, the data flow
2. Install for development, run the app
3. Tests
4. The rule that cleaning results do not change, and how it is checked
5. Adding a raw format
6. The SMS 3-sigma sequence
7. The harvest replay
8. Readings removed or kept by hand
9. Small areas (plots)
10. Writing the clean harvest back: native writers and ISOXML
11. Release procedure
12. Conventions
13. Version history

## 1. Architecture

OCED has two halves:

- **`engine/`** does every calculation: it reads the inputs, imports them as Ag Leader SMS Advanced would, cleans
  them, measures the plots and writes every file. It has no Streamlit in it and has its own command line
  (`python -m engine.run`, `python -m engine.replay`, `python -m engine.clean.yield_clean`), so every result of the
  app can be made, and tested, without the app.
- **`app/`** is the Streamlit app: what the user sees, the session state, the saved works. It calls the engine and
  draws its results; it never computes a cleaning result of its own.

### Modules

| Module | What it does |
|---|---|
| `app/oced.py` | The app: the six steps as tabs (`step1_files`, `step2_raw`, `step3_cleaning`, `step4_cleanmap`, `step5_plots`, `step6_final`), the sidebar (saved works, action tree), the session state and its save / restore (`work_record`, `restore_work`). One large file, in sections marked by `# ----` comment rules. |
| `app/brand.py` | Name, `VERSION`, the Olds College palette, the logos, the page CSS (`inject()`), the step headers and the openers. |
| `app/logo.py`, `app/logo/make_logo.py` | OCED's logo (0.4.10): `logo.inject(splash=True)` puts the turning globe in Streamlit's spinners (`st.spinner`, the cache's, a running `st.status`) on every run and the splash once per browser session, called at the top of `oced.py` before the imports that take seconds; `wait_html()` for a long wait. `make_logo.py` draws every asset from synthetic maps (fixed seeds, byte-identical run to run): `app/logo/` (splash, spinner CSS, the starting page of `run_oced.bat`, the icons), `app/static/` (the animated WebPs and the still SVG, served by Streamlit: `enableStaticServing`; the pages and the CSS hold marks where they go, so each is in the repository once) and `app/oced.ico`. Run it again after a change of the logo and commit what it writes; `tests/test_logo.py` checks the committed files against a fresh run. |
| `app/replay_view.py` | *Play the harvest* in the app: the player of `engine/replay.py` embedded in the page, with the two-way component for *Edit points*. |
| `engine/run.py` | The one API from the files to the clean shapefile (`open_input`, `list_units`, `decode`, `import_as_sms`, `clean`), used by the app and by the command line (`main`). Holds `__version__`. |
| `engine/formats/detect.py` | What an input holds: `unpack` (zips, zips inside zips, safety limits), `detect` (point exports and raw candidates), `DECODERS` (the raw decoders). |
| `engine/formats/common.py` | The decoders' contract: the standard schema (`STANDARD_COLUMNS`, `OPTIONAL_COLUMNS`), the decode report keys, `write_standard`, shared constants. |
| `engine/formats/cnh_cn1.py`, `jd_jdl.py`, `jd_gs3_rcd.py`, `isoxml.py`, `adapt_adm.py` | The raw decoders: Case IH / New Holland `.cn1` cards, John Deere Gen4 / G5 / X9 `.jdl` logs, GreenStar 3 cards, ISOXML task data, ADAPT exports. |
| `engine/formats/*_write.py`, `native_write.py` | The writers of the clean harvest in the monitor's own format, and the dispatcher that offers them (section 10). |
| `engine/formats/kml_points.py`, `ops_sections.py` | `.kml` / `.kmz` yield points converted to a point shapefile; Operations Center section exports. |
| `engine/sms_import.py` | Import as SMS: the Processing Settings SMS applies per source and product (`settings`, `resolve`, `apply`) and where each value came from. |
| `engine/clean/yield_clean.py` | The cleaning of a harvest point file (`run`): reads the columns, runs the method, writes the clean and flagged files, the record and the figures. Also holds the older OCCD cascade (method `occd`), kept for comparison. |
| `engine/clean/sms3sigma.py`, `sms_swath.py` | The SMS 3-sigma sequence (`run_cascade`) and Optimize Swath Widths (section 6). |
| `engine/clean/applied3s.py` | The 3-sigma cleaning of planter, sprayer and other point files. |
| `engine/clean/aoi.py` | Field boundaries: read any polygon file, choose the field, inside / outside. |
| `engine/clean/manual_edits.py` | Readings removed or kept by hand: the edits file, the keys of the readings, the step SM (section 8). |
| `engine/clean/small_area.py`, `small_area_figures.py` | Plots measured after the whole-field cleaning (section 9). |
| `engine/clean/sessions.py`, `machines.py`, `references.py` | Moisture basis and harvest sessions, the machines of a file, the literature the report cites. |
| `engine/difm.py` | The clean file as a shapefile for DIFM (the layout of an SMS shapefile export). |
| `engine/report/` | The PDF reports (`clean_report.py` harvest, `applied_report.py` the others, `limits_shown.py`). |
| `engine/replay.py`, `engine/replay_player.html`, `engine/replay_motion.py`, `engine/zones.py` | The harvest replay (section 7) and management zones. |
| `engine/works.py` | Saved works: one `oced_work.json` per work folder. |
| `tests/` | The tests, on synthetic data only (section 3). |
| `docs/literature/` | The verified list of references the reports cite. |

### Data flow, from an upload to the final files

1. **Open** (step 1). The app saves the uploads into a new work folder (`workspace/<date-time>_<name>/`, or under
   `OCED_WORKSPACE`), then `run.open_input` calls `detect.unpack` (every zip unpacked into `input/`) and
   `detect.detect`, which gives a list of candidates: an *export* (a point shapefile, a converted `.kml`) or a *raw*
   dataset of one of the `DECODERS`. A raw candidate lists its units (`run.list_units`: tasks, machines, logs, loads);
   the units chosen are grouped one point file per field, season and crop.
2. **Decode.** `run.decode` calls the format's `decode`, which returns one table in the standard schema plus a
   decode report; `common.write_standard` writes it as `decoded/<tag>_decoded.shp` with
   `<tag>_decode_report.json`. From here on a decoded card and an SMS export go through the same code.
3. **Import as SMS.** `run.import_as_sms` resolves the Processing Settings of the source (`sms_import.resolve`: the
   file's crop definition, SMS's values for that source, the product table, the user's values) and writes
   `<tag>_imported.shp`, the data as SMS holds it after its import. Step 2 draws it (Map 2) beside every reading of
   the file (Map 1).
4. **Clean** (step 3). `run.clean` runs `yield_clean.run` with method `sms3sigma` for a harvest file (or
   `applied3s.run` for a planter or sprayer file) into `clean/<tag>/`: the clean file (kept readings), the flagged
   file (every reading with `Keep` and `Rem_By`), the cleaning record (JSON), the figures and the PDF report. With
   the grower's weight it also validates (L = grower / monitor) or adjusts (`Yld_Level`).
5. **Look and edit** (step 4). The replay plays the flagged file; *Edit points* writes an edits file and cleans again.
6. **Plots** (step 5). `small_area.run` measures each polygon of the plot boundary on the flagged file.
7. **Final files** (step 6). `clean_shapefiles/` gets the clean zip and the file for DIFM (`difm.write_zip`);
   `native_write.write` writes the clean harvest in the monitor's format into `native/<tag>/`.
8. **Save.** `works.save_work` writes `oced_work.json` after every extraction and cleaning; *Open* in the sidebar
   restores the session from it without running anything again.

## 2. Install for development and run the app

Python 3.12, 3.13 or 3.14 (the tested versions are in `constraints.txt`, with Python 3.14 on Windows 11; the pinned
packages are not published for 3.15 yet). From a clone:

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -c constraints.txt
.venv\Scripts\python -m streamlit run app\oced.py --server.port 8502 --server.address localhost
```

`install_oced.bat` and `run_oced.bat` do the same with a double click. The app opens at http://localhost:8502 (8502,
so that another Streamlit app can keep 8501), on this computer only: `.streamlit/config.toml` and `run_oced.bat` bind
it to localhost (the app has no login; tests/test_audit_048_app.py checks both).

Set `OCED_WORKSPACE` to keep the work folders of development outside the
clone. The theme is `.streamlit/config.toml`, read only when Streamlit starts from the project folder.

Work in a clone or a git worktree of your own, never in an installed copy that someone uses.

The command line takes the same route as the app:

```
python -m engine.run <file|folder|zip> --out <folder> [--aoi boundary.zip] [--list]
python -m engine.replay <shapefile or zip> --out replay.html
```

## 3. Tests

Every test runs on synthetic data made by the `tests/synthetic*.py` modules (made-up fields near Olds, Alberta, and
made-up cards, logs and task data of each format). Never copy a real file into `tests/`: a test that needs the shape of
a real file gets a synthetic one built from what the format holds.

- **One file or a few** (the way to work):
  `python -m pytest tests/test_sms3sigma.py tests/test_manual_edits.py -q -p no:cacheprovider --basetemp=<a scratch folder>`
- **One test:** add `-k <part of its name>`.
- **The whole suite:** `python -m pytest -q tests -p no:cacheprovider --basetemp=<a scratch folder>`. It takes about
  two hours on a laptop; run it once before a release, not after every change.

Use `--basetemp` with a short folder of your own: the tests write work folders, and the default temporary folder of
Windows can run past the 259 characters a path may have. `-p no:cacheprovider` keeps `.pytest_cache` out of the
clone. Run the tests in the foreground and wait for them.

The replay player tests (marker `needs_node`) run the player's JavaScript with node.js. Without node they are skipped
and the end of the run says how many did not run; `OCED_REQUIRE_NODE=1` makes them fail instead (a computer that must
run them all). The tests of `install_oced.bat`, `run_oced.bat` and `atualizar_oced.bat`
(`tests/test_audit_048_install.py`) run the scripts with `OCED_DRY_RUN=1`: they say which Python they would use and
stop, so nothing is installed and no app is started.

What is where:

- `tests/test_<module>.py`: the engine module of that name (decoders, writers, cleaning, replay, small area ...).
- `tests/test_app_*.py`: the app through Streamlit's `AppTest` (slow: each runs the whole app). `tests/conftest.py`
  sets `OCED_ALL_STEPS=1`, which draws every tab in one run; a test marked `lazy_tabs` runs the app as the user sees
  it (only the open tab drawn). `tests/app_steps.py` holds the helpers.
- `tests/test_v0xx_*.py`: the changes of one version, kept as tests after it.
- `tests/test_release.py`: one version everywhere and documents that agree with the writers (section 11).

A change adds tests for what it changes, and runs the tests of the modules around it.

## 4. Cleaning results do not change

**The rule.** A version that does not set out to change the cleaning must give the same files, byte for byte, as the
version before it: for an automatic cleaning (no hand edits) of every input, the clean file, the flagged file and the
file for DIFM. A display change, a new view, a new reader of another format, a new option that is off by default: none
of them may move a single reading. When a change is meant to change results (a reader brought closer to SMS, for
example), the README's notes of that version say so and which files change, and the files of every other input stay
the same.

**How it is checked.** Beside the repository, privately, is a comparison harness: a set of real harvests (raw cards,
logs and exports, with their boundaries and the settings each was cleaned with in SMS) that is never published. It
takes the engine as a parameter (the path of a clone), runs every harvest through it, one process each, and keeps the
md5 of every member of the clean, flagged and DIFM shapefiles. A second script compares two runs harvest by harvest:
byte-identical or not, and, for one that differs, what moved (readings per combine, limits and SDs of every 3-sigma
step, yield passes, area and yield of the DIFM file). A release candidate is run and compared with the run of the
version before it; it passes when every harvest is byte-identical.

Two details of that comparison:

- A `.dbf` holds the date of its last update in its header (bytes 1 to 3), written from the UTC date of the run. Two
  runs on different days differ there and nowhere else, so the `.dbf` is compared with those three bytes set to 0.
- Byte identity assumes the same Python and the same packages (`constraints.txt`).

The same harness scores OCED against SMS's own cleaning of the same harvests (the field's final yield, paired cells of
the field): that is how OCED was validated against SMS, and it is run again when a change is meant to bring OCED
closer to SMS.

## 5. Adding a raw format

A raw decoder is one module `engine/formats/<format id>.py` (the module name is its `FORMAT_ID`) with the interface of
`engine/formats/common.py`:

```
FORMAT_ID = "my_format"
LABEL = "Maker / display (what the user recognises)"
def probe(root) -> common.Probe | None     # cheap: header reads only; is this folder my format?
def list_units(root) -> list[common.Unit]  # what the user can pick (field x year x task, machine x day, load ...)
def decode(root, unit_ids, opts, log=print) -> (pandas.DataFrame, dict)
def explain(root) -> str                   # optional: why a dataset of this format holds no harvest (a planter log)
```

1. **Decode into the standard schema.** The DataFrame has every column of `common.STANDARD_COLUMNS` (the names, units
   and meaning of an SMS / Operations Center point export: `Yld_Vol_Dr` in bu/ac, `Swth_Wdth_` in ft, `Speed_mph_`,
   `Track_deg_` from true north, `Time`, `Machine`, `Src_Fmt` ...) plus `lon` / `lat` (WGS 84), and may add the
   `OPTIONAL_COLUMNS`. The decode report carries `common.DECODE_REPORT_KEYS` and `monitor_product` (the crop
   definition the file carries, for the import as SMS). Records the decoder leaves out are counted in `pre_step` with
   the reason; never drop data without saying so.
2. **Register it.** Add the module name to `detect.DECODERS` and its dry-yield convention to `detect.VENDOR_SHRINK`;
   add a line to `detect.SUPPORTED_TEXT`. Decoders are imported lazily, so a broken decoder disables only its own
   format. If the format can hold other operations (planting, spraying), give it `explain` and wire it as
   `detect.py` does for ISOXML and ADAPT, so that such a dataset is named with the reason instead of passed over.
3. **Import as SMS.** Give the source its values in `engine/sms_import.py` (what SMS gives that source: the file's
   crop definition, the product table, or the generic import of a point file). When how SMS reads the format has not
   been compared, use the generic import of a point file and say so in the README's limitations.
4. **Writer** (optional): `engine/formats/<format id>_write.py` with `can_write(source)` and `write_clean(...)`
   (section 10). Without one, the clean file is offered as ISOXML.
5. **Replay motion** (optional): `engine/replay_motion.py` reads the machines' positions between readings (header up,
   turns) when the format logs them.
6. **Tests and documents.** A synthetic generator `tests/synthetic_<format>.py` that writes a small file of the
   format, tests of probe / list_units / decode / the import, the README (formats, import, limitations) and
   `INSTALAR.txt`.

Validate a decoder against SMS's read of the same raw file (SMS's raw map, reading by reading), never against a
shapefile someone exported or imported: those have been through other software.

## 6. The SMS 3-sigma sequence

The cleaning reproduces, step by step, the 3-sigma method the Olds College OFPE team runs by hand in Ag Leader SMS
Advanced. It lives in `engine/clean/sms3sigma.py` (`run_cascade`, the settings and their validation, the limits) and
`engine/clean/sms_swath.py` (Optimize Swath Widths), and is called by `engine/clean/yield_clean.py` (`run`, with
settings `method = "sms3sigma"`, the app's and the command line's default). The order:

| Step | What it does |
|---|---|
| S1 Clip To Field Boundary | Keeps a reading only when its logged point is inside the boundary (edge tolerance 0, as SMS; `clip_tolerance_m` widens it). Shown first. |
| S0 import check | No position, no yield, a negative dry yield, a dry yield below the import's minimum. After an import as SMS it normally finds nothing. |
| S2 Optimize Swath Widths | SMS's option *individual swath rectangles* with *Scale Per Area attribute values* on: overlapping strips removed or narrowed, in harvest time order (or a point file's row order), `swath_passes` 1 to 3. The combine of every reading goes with it (`labels`): a reading narrower than its own combine's full header (`full_headers`: the widest width that at least 1 % of that combine's readings reach) has sections off and gets the larger dead band (rule R7: 3.75 ft against 2.75 ft). A reading is shortened at the back (Distance) where it overlaps its predecessor by 2.75 ft or more (R4). Per-area values scale by the area kept, (W x D) / (W' x D'), or by W / W' when the reading has no usable Distance. |
| SM edits by hand | Only with an edits file (section 8). |
| S3 moisture, S4 speed | Mean ± 3 SD of the readings still alive; a negative lower limit is typed as 0 (0.00, as SMS shows it). `filter_order` can put speed first, the older order. |
| S5 dry yield | Mean ± 3 SD, repeated while the SD falls by more than 25 %. |

How to change the swath step: `engine/clean/sms_swath.py` documents every rule (R1 to R10) with the SMS behaviour it
reproduces. A change there is measured against SMS reading by reading (SMS raw and swath-only exports of the same
instance, all the combines of a trial in one instance, joined in record order on attributes the step does not change,
never on `Obj__Id`), on John Deere and GreenStar 3 trials together, by its effect on the first dry-yield pass of every
combine (SD, limits, number of passes) and on the field's area and yield; then the frozen harness shows which trials
change. Tests: `tests/test_sms3sigma.py`, `tests/test_swath_full_header.py`, `tests/test_app_swath_passes.py`
(synthetic data only).

The mean and SD are recomputed before every step on the readings still alive, one group per combine by default
(`group`: per combine, task or field). Limits are typed as in SMS: from the mean and SD as SMS's Edit Legend shows
them (3 decimals below 10, 2 from 10 up; `limit_basis` "shown", "exact" = full precision), mean +/- 3 SD rounded half
up to two decimals in decimal arithmetic, and the 25 % rule compares the SDs as shown; a reading on a limit is kept;
a limit never leaves out its own group's mean; when mean - 3 SD of the dry yield is negative nothing is cut below it.
A reading kept by hand stays in the mean and SD (Edit Legend counts every point on the map); a warning says when it
moves a step's limits. The step
names, the record keys and the report all come from the same tables of `sms3sigma.py`.

## 7. The harvest replay

*Play the harvest* plays the readings back on the satellite map, combine by combine, on the readings' own clock.

- `engine/replay.py` builds the payload (`replay_payload`: readings, strips, limits, kept / removed, zones, the
  clock of each dataset and machine) and the self-contained HTML page (`replay_html`) from the template
  `engine/replay_player.html` (inline JavaScript, no build step, no library from the internet besides the map tiles).
- `engine/replay_motion.py` adds the machines' motion read from the raw logs (`.jdl`, `.cn1`, GreenStar 3): every
  logged position, header up, turns, reversing, the tractor with the grain cart and the unloadings when the logs show
  them; files without positions between passes get estimated turns and paths, drawn as such.
- `engine/zones.py` reads a management zone map made elsewhere and gives the yield of each zone.
- `app/replay_view.py` embeds the page in the app and talks to it through a two-way Streamlit component
  (`st.components.v2`) for *Edit points* and the cards.

The replay only reads files: nothing in it may change a reading, a cleaning or any file the cleaning writes.

## 8. Readings removed or kept by hand

`engine/clean/manual_edits.py`. The user marks readings in the replay of a cleaning (step 4): kept readings to remove,
readings the moisture, speed or yield filter removed to keep. The marks become an edits file
(`edits/<tag>/<tag>_manual_edits.json`: `{"format": "oced-manual-edits", "version": 1, "remove": [...],
"keep": [...]}`) whose keys name a reading by combine, dataset, record id and time (`reading_keys`). While that file
is there, every cleaning of the file applies it: the readings removed by hand leave at step SM, after Optimize Swath
Widths and before the moisture, speed and yield steps; the readings kept by hand are never cut by those steps and stay
in their statistics. The import range, the clip and the swath step cannot be undone by hand. The flagged file then
carries `Man_Edit` and `Rem_Auto`, and the record, the report and the DIFM notes give the automatic result beside the
edited one. *Remove all edits* gives the automatic cleaning back, byte for byte. Command line: `--manual-edits`.

## 9. Small areas (plots)

`engine/clean/small_area.py` measures each polygon of a plot boundary **after** the whole-field cleaning, so the
3-sigma limits stay those of the field (the field boundary of step 1, by contrast, cuts before the cleaning). It works
on the flagged file (and the decoded file, for the readings the import left out) and gives three figures per plot:

- **grain / ground** (the default): every reading's strip as logged, clipped by the polygon; grain = dry yield x
  logged area x the share inside, ground = the area the clipped strips cover with overlaps counted once;
- **the cleaned map average**: the readings the cleaning kept, under an edge rule (`clip`, `full`, `point`);
- **as SMS's query**: the kept readings whose whole strip is inside, their grain over their own area.

Plus a moving-block bootstrap range, an optional calibration range from the combine's CV, and an interior cut.
`small_area_figures.py` draws the report's figures. Step 5 of the app adds edits by hand per plot (*Remove from this
plot*, *Put back in this plot*, *Put back these values*, *Undo*): only that plot is measured again, and the outputs
are those a full measure gives, byte for byte. A plot edit never changes the whole-field cleaning.

## 10. Writing the clean harvest back: native writers and ISOXML

`engine/formats/native_write.py` is the only entry the app uses: `options(source)` lists the formats a clean file can
be written in and `write(fmt_id, source, clean_shp, out_dir, ...)` writes one. A writer is
`engine/formats/<format id>_write.py` with:

```
def can_write(source) -> (bool, str)        # e.g. the raw input is still on this computer; else the reason
def write_clean(source, clean_shp, out_dir, *, widths=True, factors=None, new_ids=True, log=print, ...) -> dict
```

The result carries `path`, `zip`, `n_kept`, `n_removed`, `files_changed`, `notes`, `warnings`. The native writers
(`cnh_cn1_write.py`, `jd_gs3_rcd_write.py`, `jd_jdl_write.py`) rewrite a copy of the monitor's own card or logs so
that only the clean readings remain, with the logged crop, calibration and moisture. `isoxml_write.py` writes a new
ISO 11783-10 TASKDATA set from the clean readings of any clean file (the fallback where no native writer applies): one
time log per combine, every reading at its own time and place, its width set in whole sections so that SMS's reading
gives the clean area; `verify` reads the set back and compares it with the clean file. Every writer's output is
marked *not yet tested in SMS* until SMS has read it back; the README's limitations say what has been tried.

## 11. Release procedure

1. **Integration branch.** A round of changes is built on `release/<x.y.z>-int`, cut from the published commit of the
   version before, one commit per step, each checked before the next builds on it. These branches are local only:
   their history may hold words that must not be public, so they are never pushed.
2. **Version.** One version string, in these places (`tests/test_release.py` checks they agree): `VERSION` in
   `app/brand.py` (title bar, sidebar, saved works), `__version__` in `engine/run.py` (also written into every ISOXML
   set OCED writes), `**Version x.y.z**` and the *Changes in x.y.z* notes in `README.md`, `Versão x.y.z` and the
   *Novidades* in `INSTALAR.txt`.
3. **Checks.** The tests of every step, then the whole suite once; the private harness (section 4): every harvest
   byte-identical with the version before, unless the version is meant to change results (then the differences are
   explained harvest by harvest); an independent review of the round.
4. **Squash.** The release is ONE commit on the previous release commit with the tree of the integration branch
   (`release/<x.y.z>`), its message `OCED x.y.z: <what changed, in the user's words>`. Only this commit is published.
5. **Install.** The installed copy is a git clone; it is moved to the release commit by a fast-forward
   (`git merge --ff-only`). From 0.4.6 on, a backup tag is a required step before it: the commit being replaced is
   tagged `backup-<its version>` in the installed clone. (0.3.2 to 0.3.7 were tagged this way; 0.3.8 to 0.4.5 were
   installed by the fast-forward alone, without a tag.) `atualizar_oced.bat` updates a copy that is not a clone from
   GitHub's `main` zip (it keeps a backup and rolls back on any failure; the workspace and `.venv` are never touched).
6. **Publish.** Pushed to GitHub `main` as a fast-forward, with the owner's OK.
7. **USB installer.** A folder for a USB drive: the app tree from `git archive` of the published commit, an
   `INSTALL_OCED.bat` that finds Python 3.12+, copies the app into a local folder, makes `.venv`, installs the
   tested packages and puts a shortcut on the desktop (from 0.4.10 with the icon `app\oced.ico` of the installed
   folder, as `app/make_shortcut.ps1` does), an icon and a `README.txt` (English and Portuguese) with the
   notes of the version.

## 12. Conventions

- **Texts.** Plain English in the app, the reports and the documents, said to the user: what happened and what to do.
  Name SMS's own settings and steps by SMS's names (*Optimize Swath Widths*, *Clip To Field Boundary*). A warning
  says what it is about and changes no number. Long docstrings say what a function does and why. `INSTALAR.txt` is
  the Portuguese install guide.
- **Numbers.** Two decimals and the unit on every number shown (made-up examples: 56.78 bu/ac, 12.30 %, 40.00 ft,
  1,234.50 lb), with thousands separators; never round a shown value to a whole number. Files keep their own
  precision (the file for DIFM has 6 decimals).
- **Units.** Imperial as SMS shows them: bu/ac, lb, ac, ft, mph, %; metres only inside the geometry.
- **Colours.** The Olds College blues: navy `#00358E` (primary: headings, buttons, lines) and light blue `#009CDE`
  (accent: icons, outlines, selected states), in `app/brand.py` and `.streamlit/config.toml`. New report pages, PDFs
  and charts are drawn in these blues, never in greens. What already uses other colours carries a meaning and keeps
  it: the status colours of `brand.py` (kept / success, removed / warning) and the red-yellow-green ramp of the yield
  maps (the same ramp in the app and the report). Text in light blue uses its darker shade `LIGHT_BLUE_TEXT` for
  contrast. An applied rate (the as-applied cleaning) is drawn light blue to navy, never on the yield ramp.
- **Report text (0.4.8).** A gap to the grower's weight is said in words (`yield_clean.vs_weight`: '0.07 % below the
  weight compared'), never as a signed share of it; a figure that rounds to zero is '0.00 %', never '-0.00 %'; a
  setting that is not set prints '-'. Letters the PDF's Helvetica lacks go through `clean_report._e`, which prints
  them in the Unicode font. A heading or a table's intro (styles `H2`, `BODYK`, `SUBK`) is kept with the first rows
  of what follows by `_keep_heads` (a conditional page break), never by reportlab's keepWithNext, which carries a
  long table whole.
- **Nothing silent.** Data left out, a value guessed, a setting not established against SMS: each is said (a note, a
  warning, the record, the report).
- **No real data** anywhere in the repository (see the top of this page).

## 13. Version history

From the commit messages of the published versions (`git log` of `main`, which starts at 0.3.0: the versions
before it are not in the published history); the README's *Changes in* notes give the details.

| Version | What it brought |
|---|---|
| 0.3.0 | Validated against SMS; ISOXML read; the shapefile for DIFM; the clean file in the monitor's format. |
| 0.3.1 | SMS's default import for every file, step-by-step screens, point exports imported as SMS imports them. |
| 0.3.2 | The files made at the end carry the cleaning's crop and moisture. |
| 0.3.3 | Closer to SMS (clip tolerance 0, logged speed and distance of Gen4 logs), manual values used as shown, warnings. |
| 0.3.4 | The harvest replay, management zones, readings removed or kept by hand. |
| 0.3.5 | Tasks of more than one crop read as one crop. |
| 0.3.6 | The small area cut after the cleaning, the total in bushels, boxes that follow the attribute. |
| 0.3.7 | Field files at the start, *Play* and *Edit points* after the raw data, the small area reading by reading, grain / ground. |
| 0.3.8 | John Deere raw files read as SMS reads them; a notice for Operations Center section exports; the small area map's hover. |
| 0.4.0 | Six steps as tabs; the plots in a step of their own; the grower's weight with its decimals, dry by default. |
| 0.4.1 | A Case IH / New Holland "no value" mass-flow count read as no flow; GreenStar 3 moisture matched as SMS matches it. |
| 0.4.2 | The machines' logged motion in the replay for `.jdl` (tractor with grain cart, unloadings, header up). |
| 0.4.3 | Step 1's inputs in one numbered sequence, every map titled and numbered, the zone map given once. |
| 0.4.4 | Step 2's two maps (every reading, ready for the cleaning); plot edits by hand in step 5; light hover cards. |
| 0.4.5 | The small-area map follows the figure shown; step 1's yield data never folded. |
| 0.4.6 | ISOXML writer with one time log per combine; replay motion of `.cn1` and GreenStar 3 cards and estimated turns; replay clock per dataset and machine; ADAPT exports read; step 5 on many plots and put back by value; this page. |
| 0.4.7 | Optimize Swath Widths takes the full header of each combine, not of the whole operation (combines of different headers cleaned together). |
| 0.4.8 | Fixes from a full review of 0.4.7 (app on localhost only, settings reset, safe folder clean-up, replay totals and gaps, reader messages, crop conversion, report texts, installers on Python 3.15, as-applied per product, blues only); clean, flagged and DIFM files unchanged. |
| 0.4.9 | Closer to SMS, so the clean, flagged and DIFM files change: Optimize Swath Widths' dead bands (2.75 ft along the track, 3.75 ft for sections off) and full header (1 % of a combine's readings), limits typed from the mean and SD as SMS shows them, GreenStar 3 grain on a measured triangle and the GreenStar 3 writer keeping the clean area; the limits tables print the shown values. |
| 0.4.10 | OCED's own logo (the turning farm globe) on the splash, the spinners, the starting page, the browser tab and the desktop icon; clean, flagged and DIFM files unchanged. |
