# -*- coding: utf-8 -*-
"""OCED — Olds College Extract Data: the data of combines, planters and sprayers -> maps of every attribute -> the
3-sigma cleaning (with the clip to the field boundary; for a harvest also the grower's data) -> clean point shapefiles
and reports.

    python -m streamlit run app/oced.py --server.port 8502 --server.address localhost   (or double-click run_oced.bat)

Six steps, as tabs across the top of the page (only the open one is drawn):

  1 Raw data: upload the files or type a file or folder on this computer. Combines: a raw monitor dataset (a
    zipped Case IH / New Holland card, a John Deere JD-Data folder, the files of a GreenStar 3 card, the TASKDATA
    sets of ISOXML harvest task data) lists its units
    (tasks / machines / loads), and the chosen units are extracted as ONE POINT SHAPEFILE PER FIELD, SEASON AND CROP
    (engine.run.decode on each group); a yield point export (or its .kml / .kmz) is imported as SMS's generic import
    of a point file holds it (Import as SMS below: every reading kept, its dry yield computed again from its wet
    mass when its crop names a product; else the file's own yields: said in its import note and in step 1's import settings when it
    carries its own dry yield and dry mass, as SMS's exports do, with a warning when it does not). Planters and
    sprayers: the as-applied point export (a shapefile); any other point shapefile of a machine too. What a point
    file is (harvest, seeding, application, other points) is read from its columns (engine.clean.applied3s.
    detect_operation). Step 2 (Raw map, 0.4.4) shows two maps of a harvest file: Map 1, every reading of the file for
    viewing (all_view: SMS's default import with the yield volume limits at 0 and 10,000 bu/ac), the readings Map 2's
    import settings leave out in light blue and counted under it; Map 2, the import in use that the cleaning starts
    from (SMS's default import, or the user's settings with what they change). Each has its import line with a badge,
    its strip of cards and its map (one button per attribute colours the strips the header swept over
    the satellite image, or the points; the legend, the statistics and the histogram beside it; the field boundary,
    when given, drawn on it), then the details in compact expanders (the header width as logged, the import record,
    the decoder's report, the attributes, the first records, the extracted points).
  Step 1 (Files) also holds, folded, the import settings: the switch 'Use SMS's default settings' (on: the data is
    SMS's default import). Off: the import settings of
    the file, editable, with Apply (this file, or every harvest file on its own SMS default), or no import as SMS
    ('None': an export as written, raw data decoded again as the monitor logged it); applied, step 2's Map 2 is that
    data, with the settings changed from SMS's default and its cards against Map 1. Back on: back to the default,
    asked first in a dialog when the file has a cleaning (it is set aside). Planter and sprayer files have no import
    settings.
  3 Cleaning. A harvest file: the SMS 3-sigma sequence of Ag Leader SMS Advanced (engine.run.clean, method
    sms3sigma): S0 import check, S1 Clip To Field Boundary, S2 Optimize Swath Widths (once; 2 or 3 passes repeat
    an SMS chain where Clip + Optimize Swath Widths was added that many times), S3 moisture, S4 speed (the
    order of the filters is a setting: speed then moisture, the earlier order of the SMS sequence), S5 dry yield
    (mean +/- k SD on the points still alive, one mean and SD per combine by default, another yield pass while the SD
    falls by more than 25 %); with several combines, the combine factor when the user switches it on (Yld_Harm); the
    grower's data (total weight with its unit and basis, the grain moisture, the bushel weight) VALIDATE the yields
    (monitor total against the grower's on the same basis, compared as a mass in the file's bushels, L = grower /
    monitor, a verdict; nothing in the clean file changes) or also ADJUST them (Yld_Level = the dry yield x the combine
    factor x L in the clean file). Any other file (planter, sprayer, other points):
    the same 3-sigma rule on the attributes chosen (engine.clean.applied3s: S0 import check with the minimum of the
    main attribute, S1 clip, one 3-sigma step per attribute, the speed first, the main one repeated while its SD
    falls). Each file keeps its own boundary (.zip / .shp / .geojson / .gpkg / .kml / .kmz; a file of several fields
    asks which one) and its own settings. One file or every file. On screen: the import the cleaning starts from
    (with S0's minimum) and the sequence in one line each, the settings (folded into one line once the file is
    cleaned; the grower's weight folded while empty), then the strip of the result, the clean map under it (six
    attributes on pills and the others under 'More', the statistics and the histogram at its side; a corrected yield
    one pill away, compared with the clean map) and the details in tabs (yield path, steps, limits, removed points,
    grower's data, combines). The maps of step 2 open unfolded, before and after the cleaning. Step 4
    (Clean map): the clean map with the field boundary and the harvest replay of the cleaning (Edit points,
    Reprocess, which measures the plots again). Step 5 (Plots): the clean map with the plot boundary given in step 1
    and each plot's name, the small area cut after the cleaning (Measure: its figures, tables, map and files) and a
    replay of the cleaning that shows the plots; without a plot boundary one line says so, and the step is not
    needed (the title bar counts the other five).
  6 Final files: the clean shapefile of each file (the kept points with every attribute), all of
    them in one zip, the flagged points (every point with Keep and the step that removed it, Rem_By), the cleaning
    report (PDF) and the cleaning record (JSON). A clean file also comes as a shapefile for DIFM (engine/difm.py: a
    harvest's readings in the layout of an SMS shapefile export, <tag>_sms3s_clean_DIFM.zip, a planter / sprayer
    file's with its own columns and its dates as dBASE dates, <tag>_3s_clean_DIFM.zip, in clean_shapefiles/; written
    with the cleaning or, for a work cleaned before, when step 6 shows it; none for a cleaning to clean again). Its
    numbers have 6 decimals; a field the clean file does not hold (an Operations Center export: Yld_Mass_D,
    Yld_Vol_We, Duration_s, Field, Dataset, Product) is filled only with what follows exactly from the clean file and
    the file's import (difm_basis), else left empty: readings without Yld_Mass_D or Yld_Vol_Dr, and a zip over
    10 MB, are warnings of step 6. When
    the cleaning adjusted the yield (a combine factor applied, the grower's weight used to adjust), step 6 asks which
    yield the harvest's file carries: 3-sigma only (the monitor's, <tag>_sms3s_clean_DIFM.zip) or the adjusted one
    (the default, <tag>_sms3s_clean_adjusted_DIFM.zip); the cleaning record says which was generated. A
    clean harvest can also be saved in the same raw format it was imported from (the monitor's own card or logs, a
    new TASKDATA set for ISOXML task data: engine/formats/native_write.py options / write), with ISOXML TASKDATA as
    the fallback (the only format besides the
    shapefile for a point export); every such output is marked not yet tested in SMS. They are written to native/<tag>/
    in the work folder (never inside the input), each with a small record (native/<tag>/<format>.json) that brings its
    result back when the work is opened again. On screen: 'What each file is' folded at the top, the table of the
    cleaned files (with the import each cleaning started from), then per file its downloads, one line on the file for
    DIFM (the rest under 'About the file for DIFM') and the box to save the clean file in the monitor's format.

Import as SMS: every harvest file opens with SMS's default import (its Processing Settings untouched), kept as the
file's default import beside the active one (import_default / import_mode); the import settings of each file (step 1)
apply own values to that file (or to every harvest file), go back to the default, or use the file with no import as
SMS (an export as written, a raw file as the monitor logged it). The values SMS gives the source when a setting is
left empty (engine/sms_import.py resolve): John Deere files (GreenStar 3 cards, Gen4 .jdl logs) the crop
definition of the file, min 5 / max 10,000 bu/ac; ISOXML task data what SMS gives the task's crop, min 5 / max 10,000;
Case IH / New Holland cards SMS's product table by the crop name; point exports (shapefiles, .kml / .kmz, Operations
Center and SMS exports) as SMS's generic import of a point file: every reading kept (min 0, no max), the weight to
volume and dry moisture of SMS's product table; expand dry moisture off. A value typed by the user wins; the panels
say where each value came from ('from the file', 'SMS product table', 'SMS's generic import of a point file', 'you'
...). A work saved by an older version that imported a point export with other values says so when it is opened.

Work folder: workspace/<YYYYmmdd-HHMMSS>_<name>/ (OCED_WORKSPACE moves it), with uploads/ (the files uploaded; an
uploaded zip is removed once unpacked) or input/ (what was unpacked), decoded/ (the extracted files: <tag>_decoded.shp,
<tag>_decode_report.json and <tag>_imported.shp, the file as SMS imports it), imported/ (point exports as SMS imports
them), <tag>_imported_custom.* (an import with the user's settings), <tag>_imported_default.* (SMS's default import
built again for a work of an earlier version), as_logged/decoded/ (a raw file decoded again as the monitor logged it),
sections/ (Operations Center section exports collapsed to one reading per second), boundary/<tag>/ (the boundary
files uploaded), clean/<tag>/ (the cleaning outputs), clean_shapefiles/ (what step 6 hands out), superseded/ (the
outputs of a cleaning that an import or an extraction made obsolete), native/<tag>/ (the clean harvest in the
monitor's format) and oced_work.json (the saved work). An input left out when the data was opened (a damaged zip
among the zips of a zip or of a folder given; engine.run.open_input) is warned about in step 1 and named, with the
reason, in every decode report, cleaning record and report of the work and in the saved work, which says it again
when it is opened. Every value
on the maps is a reading's own value: nothing is interpolated or smoothed.
"""
import base64
import copy
import dataclasses
import datetime as dt
import functools
import hashlib
import html
import json
import ntpath
import os
import re
import shutil
import sys
import tempfile
import threading
import zipfile

import streamlit as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
APP_DIR = os.path.dirname(os.path.abspath(__file__))
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)
import brand  # noqa: E402
import logo  # noqa: E402

# 0.4.10: the page and the splash before the imports that take seconds the first time (numpy, pandas, the engine and
# what it needs), so the splash follows run_oced.bat's starting page and not Streamlit's empty page. Nothing above
# this line may take long, and no st.* command may come before st.set_page_config
st.set_page_config(page_title=brand.NAME, page_icon=brand.page_icon(), layout="wide")
if os.path.exists(brand.LOGO_H):
    st.logo(brand.LOGO_H, icon_image=brand.LOGO_SHIELD if os.path.exists(brand.LOGO_SHIELD) else None, size="large")
brand.inject()                       # the page's CSS, all of it in brand.py (light / dark pairs)
with st.empty():                     # one place on every run, the splash in it on the first run of a session only
    logo.inject(splash=True)         # 0.4.10: the globe in Streamlit's spinners, the splash when the app opens

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402


def _drop_stale_engine() -> None:
    """An engine whose source files changed since it was imported (an update while the app runs) is dropped, so that
    the imports below read the new code."""
    eng = sys.modules.get("engine")
    if eng is None:
        return
    stamp, now = getattr(eng, "SOURCE_STAMP", None), getattr(eng, "source_stamp", None)
    try:
        stale = stamp is None or now is None or now() != stamp
    except OSError:                                      # pragma: no cover
        stale = False
    if stale:
        for name in [n for n in sys.modules if n == "engine" or n.startswith("engine.")]:
            sys.modules.pop(name, None)


@st.cache_resource(show_spinner=False)
def _engine_lock():
    return threading.RLock()


@st.cache_resource(show_spinner=False)
def server_token() -> str:
    """What this start of the app's server writes into its cleaning locks: the process id and when it started, so
    that a lock left by a server that was closed (a process id used again later included) is known as stale."""
    return f"{os.getpid()} {dt.datetime.now().strftime('%Y%m%d%H%M%S%f')}"


with _engine_lock():
    _drop_stale_engine()
    from engine import run as er  # noqa: E402
    from engine import works as ew  # noqa: E402
    from engine import sms_import as si  # noqa: E402
    from engine.clean import applied3s as a3  # noqa: E402
    from engine.clean import manual_edits as me  # noqa: E402
    from engine.clean import small_area as sarea  # noqa: E402
    from engine.clean import sms3sigma as sms  # noqa: E402
    from engine.clean import sms_swath as sswath  # noqa: E402
    from engine.clean import yield_clean as yc  # noqa: E402
    from engine.formats import common, detect  # noqa: E402
    from engine.formats import native_write as nw  # noqa: E402
    from engine import difm as ed  # noqa: E402
    from engine.report import limits_shown as lshow  # noqa: E402
import replay_view  # noqa: E402

try:
    import pydeck as pdk
except ImportError:                                      # pragma: no cover
    pdk = None

NAME, VERSION, TAGLINE = brand.NAME, brand.VERSION, brand.TAGLINE
WORKSPACE = os.path.abspath(os.environ.get("OCED_WORKSPACE") or os.path.join(ROOT, "workspace"))
MAP_N = 60000                    # strips or points drawn on a map; above it a random sample of this size
FROM_MONITOR = "from the monitor"
PALETTE_CAT = ["#FFC20E", "#00E5FF", "#FF4FA3", "#76FF03", "#FF8F00", "#B388FF", "#FFFFFF", "#00B373", "#FF5252",
               "#90A4AE", "#1DE9B6", "#F4FF81"]
MAX_CATEGORIES = 40              # a text attribute with more distinct values is listed, not mapped

# the attributes OCED knows by name: (label, unit, colour map); "cat" = categories, "time" = time of the reading
STD_INFO = {c[0]: c for c in common.STANDARD_COLUMNS}
ATTR_INFO = {
    "Yld_Vol_Dr": ("Dry yield", "bu/ac", "RdYlGn"), "Yld_Vol_We": ("Wet yield", "bu/ac", "RdYlGn"),
    "Yld_Mass_D": ("Dry mass", "lb/ac", "RdYlGn"), "Yld_Mass_W": ("Wet mass", "lb/ac", "RdYlGn"),
    "Moisture__": ("Moisture", "%", "YlGnBu"), "Speed_mph_": ("Speed", "mph", "plasma"),
    "Swth_Wdth_": ("Swath width", "ft", "viridis"), "Distance_f": ("Distance", "ft", "viridis"),
    "Track_deg_": ("Heading", "deg", "twilight"), "Elevation_": ("Elevation", "ft", "terrain"),
    "Duration_s": ("Duration", "s", "viridis"), "Time": ("Time", "", "time"), "Obj__Id": ("Record", "", "viridis"),
    "Machine": ("Machine", "", "cat"), "Dataset": ("Dataset", "", "cat"), "Field": ("Field", "", "cat"),
    "Product": ("Product", "", "cat"), "Crop": ("Crop", "", "cat"), "Src_Fmt": ("Format", "", "cat"),
    "Wdth_Raw": ("Width as imported (before Optimize Swath Widths)", "ft", "viridis"), "Swath_Scl": ("Swath scale (old / new area)", "", "viridis"),
    "Keep": ("Kept", "", "cat"), "Rem_By": ("Removed by step", "", "cat"),
    "Yld_Level": ("Dry yield adjusted to the grower's weight", "bu/ac", "RdYlGn"),
    "Yld_Lvl_Sy": ("Dry yield adjusted, symmetric shrink", "bu/ac", "RdYlGn"),
    "Yld_Dry_Sy": ("Dry yield, symmetric shrink", "bu/ac", "RdYlGn"), "Harv_Day": ("Harvest day", "", "cat"),
    "Yld_Harm": ("Dry yield x the combine factor", "bu/ac", "RdYlGn"),
    "Session": ("Harvest session", "", "cat"), "In_AOI": ("Inside the boundary", "", "cat"),
    "Rt_Apd_Ct_": ("Applied rate (count)", "seeds/ac", "RdYlGn"), "Rt_Apd_Ms_": ("Applied rate (mass)", "lb/ac", "RdYlGn"),
    "Rt_Apd_Vol": ("Applied rate (volume)", "gal/ac", "RdYlGn"), "Rt_Tgt_Ct_": ("Target rate (count)", "seeds/ac", "RdYlGn"),
    "Rt_Tgt_Ms_": ("Target rate (mass)", "lb/ac", "RdYlGn"), "Rt_Tgt_Vol": ("Target rate (volume)", "gal/ac", "RdYlGn"),
}
LEVEL_COLUMNS = ("Yld_Level", "Yld_Lvl_Sy")      # what "adjust the yields" adds; "validate only" leaves them out
BOUNDARY_TYPES = ["zip", "shp", "shx", "dbf", "prj", "cpg", "geojson", "json", "gpkg", "kml", "kmz"]
OUTLINE_RGB = [0, 229, 255]                      # the field boundary on the satellite image (cyan)
# 0.4.6: the plot lines in white, told apart from the cyan field boundary and from the light blue #009CDE of the
# readings the import left out (the plots' names are white too, on a dark outline)
PLOT_LINE_RGB = [255, 255, 255]
TICKET_UNIT_LABEL = {"lb": "lb", "kg": "kg", "bu": "bu", "t": "t (1,000 kg)", "bu/ac": "bu/ac"}
GROWER_USE = {"validate": "Validate only", "adjust": "Validate and adjust the yields"}
GROWER_BUSHELS = {"given": "As given (trade bushels)", "grower": "Bushels of the bushel weight above"}
BUSHEL_FROM_LABEL = {"file": "The file's (wet mass / wet volume)", "declared": "The declared one (import / crop)"}
# the SMS 3-sigma panel: the mean and SD groups, the scope of Optimize Swath Widths, the lateral offset check
GROUP_LABEL = {"auto": "auto: one mean and SD per combine (one for the field with one combine)",
               "task": "task: each dataset / combine-day",
               "machine": "combine", "field": "field (all readings)"}
SWATH_SCOPE_LABEL = {"operation": "all combines (one SMS instance)",
                     "machine": "each combine alone (one SMS instance per combine)"}
SWATH_BIAS_LABEL = {"warn": "warn", "auto": "auto (move back before the swath step)", "off": "off"}
# the combine factor (OCCD's, engine/clean/machines.py combine_factors): how it is computed
CF_METHODS = ["auto", "cells", "track", "point", "machine"]
CF_LABEL = {"auto": "Auto (recommended)", "cells": "Paired cells", "track": "Track × track", "point": "Point × point",
            "machine": "Machine × machine"}
CF_HELP = {
    "auto": "Auto: the paired cells where the combines met on interleaved or mixed passes (the most conservative "
            "method); no factor where each combine cut its own block or they never met - then only the grower's weight "
            "levels the field.",
    "cells": "Paired cells: 30 m and 50 m squares where both combines cut neighbouring passes, proven at both sizes "
             "and in both halves of the field. Green on interleaved and mixed passes, yellow in blocks.",
    "track": "Track × track: every pair of adjacent passes (one of each combine) compares its yield along the common "
             "edge, all pairs together. Green on interleaved and mixed passes, yellow in blocks.",
    "point": "Point × point: every point against the nearest point of the other combine. Finds a real difference "
             "more often on interleaved passes but is noisier: green interleaved, yellow mixed, red in blocks.",
    "machine": "Machine × machine: the whole-field mean of each combine (Maldaner et al. 2016; the LSU AgCenter "
               "normalisation). Right only when the combines alternated passes: green interleaved, yellow mixed, red "
               "in blocks, where it mixes the machine with the ground each combine cut."}
# the same for the columns of a vendor export, by the key yield_clean.detect_columns gives them
DET_INFO = {"yield": ("Dry yield", "bu/ac", "RdYlGn"), "yield_wet": ("Wet yield", "bu/ac", "RdYlGn"),
            "moisture": ("Moisture", "%", "YlGnBu"), "speed_mph": ("Speed", "mph", "plasma"),
            "width_ft": ("Swath width", "ft", "viridis"), "distance_ft": ("Distance", "ft", "viridis"),
            "heading": ("Heading", "deg", "twilight"), "duration_s": ("Duration", "s", "viridis"),
            "wet_mass_lbac": ("Wet mass", "lb/ac", "RdYlGn"), "dataset": ("Dataset", "", "cat"),
            "machine": ("Machine", "", "cat"), "time": ("Time", "", "time"), "order": ("Record", "", "viridis")}
FIRST = ["Yld_Vol_Dr", "Yld_Vol_We", "Moisture__", "Speed_mph_", "Swth_Wdth_", "Distance_f", "Track_deg_",
         "Elevation_", "Time", "Duration_s", "Yld_Mass_W", "Yld_Mass_D", "Machine", "Dataset", "Field", "Product"]
DET_FIRST = ["yield", "yield_wet", "moisture", "speed_mph", "width_ft", "distance_ft", "heading", "time", "duration_s",
             "wet_mass_lbac", "machine", "dataset"]          # the same order for the columns of a vendor export
HIDDEN = {"Src_Fmt", "X_log", "Y_log"}          # never offered as a button (still in the attribute table)
# the map of the removed points: the kept readings in the Olds College light blue (brand.KEPT, never green), so the
# step drawn in cyan before is amber now and the moisture step, a dark blue before, magenta (no second blue next
# to the kept readings)
STEP_COLORS = {"kept": brand.KEPT, "S0": "#90A4AE", "S1": "#B0BEC5", "S2": "#B388FF", "S3": "#E040FB",
               "S4": "#FFC20E", "S5": "#FF5252"}
# the moisture and speed filters keep their colour whatever their place (S3 / S4 follow the order of the filters)
ATTR_COLORS = {"moisture": "#E040FB", "speed": "#FFC20E", "dry yield": "#FF5252"}

ss = st.session_state
for k, v in {"workdir": None, "cands": None, "open_error": None, "open_exc": None, "open_request": None,
             "open_log": [], "units": {}, "datasets": {}, "cleaned": {}, "active": None, "boundary": {},
             "grower": {}, "a3set": {}, "smsset": None, "input_label": None, "work_saved": None, "cfset": {},
             "work_saved_at": None, "work_msg": None, "work_nonce": 0, "last_cand": None, "open_fail_log": [],
             "last_open_path": None, "left_out": [], "away": {}, "away_order": [], "small_area": {},
             "field_files": None, "ff_nonce": 0, "asis_make": {}, "plot_area": {}, "imp_pending": {}}.items():
    ss.setdefault(k, v)


# ------------------------------------------------------------------------------------------------ helpers
def key_of(s: str) -> str:
    return hashlib.md5(str(s).encode("utf-8")).hexdigest()[:8]


def file_key(tag: str) -> str:
    """The key of the widgets of one file of the work on screen. Every new work (Open, Start over, a saved work
    opened) gets new keys, so a file of another work with the same name never starts with the values typed for this
    one, neither on the server nor in the browser."""
    return key_of(f"{int(ss.get('work_nonce') or 0)}|{tag}")


def mtime(p: str) -> float:
    return os.path.getmtime(p) if p and os.path.exists(p) else 0.0


def content_sig(shp: str | None) -> str | None:
    """The md5 of a shapefile's .shp and .dbf (None when it is not there): the same file whatever its time on disk (a
    work copied or unzipped without its files' times) and whatever day it was written (the date of the last update
    in the .dbf header, bytes 1-3, is left out: the same import written again on another day is the same import)."""
    if not shp or not os.path.exists(str(shp)):
        return None
    h = hashlib.md5()
    for e in (".shp", ".dbf"):
        p = os.path.splitext(str(shp))[0] + e
        try:
            with open(p, "rb") as fh:
                if e == ".dbf":
                    h.update(fh.read(1))                 # the version byte; the date after it is left out
                    fh.read(3)
                for chunk in iter(lambda: fh.read(1 << 20), b""):
                    h.update(chunk)
        except OSError:
            return None
    return h.hexdigest()


@st.cache_data(max_entries=32, show_spinner=False)
def _content_sig_cached(shp: str, mt: float, size: int) -> str | None:
    return content_sig(shp)


def content_sig_of(shp: str | None) -> str | None:
    """content_sig, computed once per file version (its path, modification time and size): the files of step 2's
    'Without cleaning' check it on every run."""
    if not shp or not os.path.exists(str(shp)):
        return None
    dbf = os.path.splitext(str(shp))[0] + ".dbf"
    try:
        st_s, st_d = os.stat(shp), os.stat(dbf)
    except OSError:
        return content_sig(shp)
    return _content_sig_cached(str(shp), max(st_s.st_mtime, st_d.st_mtime), st_s.st_size + st_d.st_size)


def stamp(shp: str | None) -> dict:
    """{mtime, sig} of the file of an import (a default import's block keeps them: default_needs_build)."""
    return {"mtime": mtime(shp), "sig": content_sig(shp)}


# the import settings of a value: where the value came from (engine/sms_import.py resolve, R["sources"])
SOURCE_LABEL = {"you": "you", "file": "from the file", "SMS product table": "SMS product table",
                "SMS for this John Deere crop": "SMS's value for this John Deere crop, not the file's own",
                "SMS for John Deere files": "SMS for John Deere files", "crop table": "crop table",
                "SMS for this crop in ISOXML task data": "SMS's value for this crop in ISOXML task data, not the "
                                                         "log's own",
                "SMS for ISOXML task data": "SMS for ISOXML task data",
                "SMS for ISOXML task data without a product": "SMS's value for an ISOXML dataset without a product",
                "SMS generic import of point files": "SMS's generic import of a point file, which keeps every reading",
                "OCED default": "OCED default"}
WORK_PER_FILE_KEYS = ("cand_idx", "units_", "attr_", "draw_", "bnd_", "gw_", "a3_", "cf_", "fi_", "cnh_tot_", "cal_",
                      "tb_", "fd_", "md_", "al_", "pts_", "isl_", "extract_", "src_collapse_", "set_box_", "gw_box_",
                      "src_box_", "map_box_", "sa_")
# the widgets of step 3's SMS 3-sigma settings (k, mean and SD per, passes, S0 minimum, S1-S5 switches, the order of
# the filters, the swath options) and step 3's own S0 minimum kept for the runs that do not draw it: a new work (Start
# over, Open) starts from SMS's defaults, a saved work opened from its own settings (_forget_work, restore_work)
SMS_WIDGET_KEYS = ("k_sd", "group_by", "max_passes", "min_yield", "t_clip", "t_swath", "t_speed", "t_moist", "t_yield",
                   "filter_order", "swath_scope", "swath_bias", "swath_passes", "min_yield_v")
PATH_LIMIT = 250                 # the longest path written in a work folder (Windows opens a file up to 259)
LONGEST_OUTPUT = "_sms3s_cleaning_report.pdf"     # the longest name the cleaning writes after the tag
TAG_FLOOR = 12                   # the fewest characters tag_budget gives a tag, however deep the work folder
_GUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)
RAW_FILE_EXTS = (".jdl", ".fdd", ".fdl", ".fdr", ".tso", ".tlo", ".tlh", ".vy1")


def tag_budget(workdir: str | None = None) -> int:
    """The most characters a file's tag may have in this work folder: the cleaning writes
    clean/<tag>/<tag>_sms3s_cleaning_report.pdf, which must stay within PATH_LIMIT (12 to 60 characters), and the
    ISOXML set of step 6, native/<tag>/isoxml_<stamp>/TASKDATA/LINKLIST.XML (a card written in the monitor's format
    also holds the card's own tree: write_native checks its depth before writing)."""
    return tag_budget_for(len(os.path.abspath(workdir or ss.get("workdir") or WORKSPACE)))


def tag_budget_for(n: int) -> int:
    """tag_budget of a work folder of n characters. n + tag_budget_for(n) never falls as n grows."""
    room = PATH_LIMIT - n - len(os.sep + "clean" + os.sep + os.sep + LONGEST_OUTPUT)
    room_iso = PATH_LIMIT - n - len(os.sep + "native" + os.sep + os.sep + "isoxml") - 37
    return int(max(TAG_FLOOR, min(60, room // 2, room_iso)))


def fit_tag(tag: str, budget: int | None = None) -> str:
    """A tag shortened to the path budget of the work folder (tag_budget)."""
    b = budget or tag_budget()
    t = yc.sanitise_tag(str(tag or ""))
    return (t[:b].rstrip("_-") or t[:b]) or "file"


def free_tag(base: str, src: str | None = None, also=()) -> str:
    """A tag no other file of the work (nor any of `also`) has, ignoring case (tags become file and folder names, and
    Windows does not tell 'Harvest' from 'harvest'): the base tag; else the base with the folder of src (the folder
    itself for a raw dataset's folder, the parent folder of a file); else base_2, base_3 ..."""
    taken = {str(t).casefold() for t in list(ss.datasets) + list(ss.get("away") or {}) + list(also)}
    b = tag_budget()
    t = fit_tag(base, b)
    if t.casefold() not in taken:
        return t
    par = ""
    if src:
        par = yc.sanitise_tag(os.path.basename(os.path.normpath(src)) if os.path.isdir(src)
                              else os.path.basename(os.path.dirname(src)))
    if par:
        t2 = fit_tag(f"{fit_tag(base, max(6, b - len(par[:20]) - 1))}_{par[:20]}", b)
        if t2.casefold() not in taken:
            return t2
    i = 2
    while f"{fit_tag(t, b - 3)}_{i}".casefold() in taken:
        i += 1
    return f"{fit_tag(t, b - 3)}_{i}"


def src_of(cand: dict) -> str:
    """The file a point-export candidate comes from (the export itself, before a section export is collapsed)."""
    return os.path.normcase(os.path.abspath(cand.get("source_path") or cand["path"]))


def cand_labels(cands) -> list:
    """The labels of the candidates of an input. Exports whose file names (or tags) are the same name their folder
    too, so that the list tells them apart."""
    keys = []
    for c in cands:
        if c.get("kind") == "export":
            p = c.get("source_path") or c["path"]
            keys.append(yc.sanitise_tag(os.path.splitext(os.path.basename(p))[0]).casefold())
        else:
            keys.append(("raw", str(c.get("label") or "")))
    out = []
    for c, k in zip(cands, keys):
        lab = str(c.get("label") or "")
        group = [x for x, kx in zip(cands, keys) if k and kx == k]
        if len(group) > 1 and c.get("kind") != "export":         # two raw datasets that read alike: their folders
            roots = [os.path.dirname(os.path.normpath(x["probe"].root)) for x in group]
            try:
                common_ = os.path.commonpath(roots)
            except ValueError:
                common_ = ""
            rel = os.path.relpath(os.path.dirname(os.path.normpath(c["probe"].root)), common_) if common_ else ""
            out.append(lab + (f" · in {rel}" if rel not in ("", ".") else f" · {c['probe'].root}"))
            continue
        if len(group) > 1:
            p = c.get("source_path") or c["path"]
            dirs = [os.path.dirname(x.get("source_path") or x["path"]) for x in group]
            try:
                common_ = os.path.commonpath(dirs)
            except ValueError:
                common_ = ""
            rel = os.path.relpath(os.path.dirname(p), common_) if common_ else os.path.dirname(p)
            if rel not in (".", ""):
                name = os.path.basename(p)
                lab = (lab.replace(name, os.path.join(rel, name), 1) if name in lab else f"{lab} · in {rel}")
        out.append(lab)
    return out


CAND_LINE_MAX = 150


def cand_line(label: str) -> str:
    """Step 1's line of the dataset opened: its label, or, when longer than CAND_LINE_MAX, its format and first clause
    ('<format> · 53 log file(s), 1 machine(s) (...)'); the rest (field, crop, farm) is in the units table and the
    Unpacking log."""
    lab = str(label or "")
    if len(lab) <= CAND_LINE_MAX:
        return lab
    head, sep, rest = lab.partition(" · ")
    s = head + sep + rest.split("; ")[0]
    return s if len(s) <= CAND_LINE_MAX else s[:CAND_LINE_MAX - 2].rsplit(" ", 1)[0] + " …"


def totals_only_of(cand: dict, chosen) -> list:
    """The Case IH / New Holland tasks of the chosen units' fields and seasons whose totals are on the card without
    their log (engine/formats/cnh_cn1.totals_only_tasks), read once per card and choice of units."""
    ids = tuple(sorted(str(u.id) for u in chosen or []))
    if not ids:
        return []
    k = ("totals_only", os.path.normcase(cand["probe"].root), ids)
    cache = ss.setdefault("_totals_only", {})
    if k not in cache:
        try:
            from engine.formats import cnh_cn1
            cache[k] = list(cnh_cn1.totals_only_tasks(cand["probe"].root, list(ids)) or [])
        except Exception:                                # an older decoder, or a card it cannot list: no option
            cache[k] = []
    return cache[k]


def same_harvest_warning(cands):
    """Under the list of datasets: two raw datasets of one format whose units name the same field, season and crop
    (one combine's logs zipped and the other's loose, say) are two parts of one harvest."""
    by = {}
    for c in cands:
        if c.get("kind") == "raw":
            by.setdefault(c["decoder"], []).append(c)
    for fid, cs in by.items():
        if len(cs) < 2:
            continue
        seen = {}
        for c in cs:
            root = c["probe"].root
            if root not in ss.units:
                try:
                    ss.units[root] = er.list_units(c)
                except Exception:                        # a listing problem is shown when the dataset is chosen
                    ss.units[root] = []
            for u in ss.units[root]:
                seen.setdefault((u.field or "(no field)", u.year, str(u.crop or "").strip().lower()), set()).add(root)
        dup = sorted((k for k, v in seen.items() if len(v) > 1), key=lambda k: (k[0], k[1] or 0, k[2]))
        if dup:
            st.warning(f"{len(cs)} datasets of this input ({cs[0]['probe'].label}) hold units of the same field, "
                       "season and crop: " + "; ".join(f"{f} {y or ''} {c or ''}".strip() for f, y, c in dup[:4])
                       + (" ..." if len(dup) > 4 else "") + ". They may be two parts of one harvest. Each one "
                       "extracts to its own file (the second one with a suffix); to clean them as one field, give "
                       "their files together in one folder.", icon=":material/warning:")


def _forget_work(clear_inputs: bool = False):
    """The session forgets the work on screen: its files, cleanings, boundaries, grower's data and settings (step 3's
    SMS 3-sigma settings included: the next work starts from SMS's defaults), and the widgets of its files; the next
    work gets new widget keys (work_nonce)."""
    for k in ("cands", "open_error", "open_exc", "open_request", "active", "last_cand"):
        ss[k] = None
    ss.open_log, ss.units, ss.datasets, ss.cleaned, ss.boundary, ss.grower, ss.a3set = [], {}, {}, {}, {}, {}, {}
    ss.cfset, ss.open_fail_log = {}, []
    ss.away, ss.away_order = {}, []   # files of the work set aside while their points are away (restore_work)
    ss.field_files = {"boundary": None, "zones": None, "found": [], "use": {}, "feature": {}}   # step 1 (0.3.7)
    ss.small_area = {}               # the small area kept per harvest file, measured again after every cleaning
    ss.asis_make = {}                # step 2's files without cleaning asked for (or edits made) in this session
    ss.plot_area = {}                # step 1's plot boundary per harvest file, measured by step 5's Measure
    ss.imp_pending = {}              # step 1's import values typed and not applied, per file (step 3 says so)
    # step 3's SMS 3-sigma settings (k, mean and SD per, passes, S0 minimum, the switches, the swath options) belong to
    # the work too: a new work starts from SMS's defaults (sset_for), a saved work opened takes its own (restore_work)
    ss.smsset = None
    for k in SMS_WIDGET_KEYS:
        ss.pop(k, None)
    for k in ("_ff_variants", "ff_change_b", "ff_change_z"):
        ss.pop(k, None)
    ss.left_out = []                 # the inputs left out when this work's data was opened (a damaged zip)
    ss.workdir = None
    ss.input_label = ss.work_saved = ss.work_saved_at = ss.work_msg = None
    for k in ("work_name", "work_name_for", "active_pick", "save_request", "default_failed", "all_views"):
        ss.pop(k, None)
    prefixes = WORK_PER_FILE_KEYS + (("path_in", "uploads", "ff_path_", "ff_up_") if clear_inputs else ())
    for k in [k for k in ss if str(k).startswith(prefixes)]:
        ss.pop(k, None)
    # a file's own boundary chosen in step 3 and held (held_uploader) belongs to this work's file; the field files
    # panel's (ff_up_) wait for the next Open and stay: pending_field_files reads them, take_field_files drops them
    drop_held("bnd_up_")
    ss.work_nonce = int(ss.get("work_nonce") or 0) + 1


def drop_unused_workdir(wd: str | None, keep_recent_s: float = 0.0) -> bool:
    """Removes a work folder of the workspace that nothing can open again (no saved work, nothing extracted, imported
    or cleaned: ew.load_work is None and imported/, decoded/, clean/ and sections/ are empty), e.g. an input opened and
    left before anything was made of it. keep_recent_s: a folder made less than that many seconds ago stays (another
    tab may be opening it). Returns True when it was removed."""
    try:
        if not wd or not os.path.isdir(wd):
            return False
        if os.path.normcase(os.path.dirname(os.path.abspath(wd))) != os.path.normcase(os.path.abspath(WORKSPACE)):
            return False
        if keep_recent_s and (dt.datetime.now().timestamp() - os.path.getmtime(wd)) < keep_recent_s:
            return False
        if ew.load_work(wd) is not None:
            return False
        for sub in ("imported", "decoded", "clean", "clean_shapefiles", "sections"):
            p = os.path.join(wd, sub)
            if os.path.isdir(p) and os.listdir(p):
                return False
        shutil.rmtree(wd, ignore_errors=True)
        return not os.path.exists(wd)
    except OSError:
        return False


def start_over():
    drop_unused_workdir(ss.get("workdir"))
    _forget_work(clear_inputs=True)
    # a file uploader keeps its files until it is created again: a new key empties the upload fields
    ss.up_nonce = int(ss.get("up_nonce") or 0) + 1
    ss.ff_nonce = int(ss.get("ff_nonce") or 0) + 1     # the field files panel's uploaders too
    ss.pop(HELD_UP, None)                                # and the small files held for them (held_uploader)


def request_open(source):
    ss.open_request = source


def upload_names(names: list, folder: str) -> list:
    """The names the uploaded files are written under in `folder`: their own, or, where folder + name would pass
    PATH_LIMIT, the stem cut to fit (the same cut for every part of a shapefile, so its .shp, .shx, .dbf and .prj stay
    together)."""
    out, cut = [], {}
    for n in names:
        stem, ext = os.path.splitext(n)
        room = PATH_LIMIT - len(os.path.join(folder, "")) - len(ext)
        if len(stem) > room and stem.lower() not in cut:
            s = stem[:max(8, room - 3)].rstrip(" ._-") or stem[:8]
            taken = {v.lower() for v in cut.values()} | {os.path.splitext(x)[0].lower() for x in names}
            i, s0 = 2, s
            while s.lower() in taken:
                s, i = f"{s0}_{i}", i + 1
            cut[stem.lower()] = s
        out.append(cut.get(stem.lower(), stem) + ext)
    return out


def _work_folder_name(kind: str, val) -> str:
    """The name part of a new work folder: the first zip, shapefile or KML of an upload (a loose log is called by a
    GUID or a serial number, which says nothing), the file or folder of a path; else a neutral 'upload' / 'data'."""
    if kind == "upload":
        for f in val:
            b, e = os.path.splitext(os.path.basename(f.name))
            if e.lower() in (".zip", ".shp", ".kml", ".kmz") and not _GUID.match(b):
                return b[:WORK_FOLDER_CHARS]
        return "upload"
    p = str(val).strip().strip('"').rstrip("\\/")
    b, e = os.path.splitext(os.path.basename(p))
    if (e.lower() in RAW_FILE_EXTS and os.path.isfile(p)) or _GUID.match(b) or not b:
        return "data"
    return b[:WORK_FOLDER_CHARS]


WORK_FOLDER_CHARS = 20           # of the input's name in a new work folder's name (the rest of the path is for the
                                 # files written below it; the work's name on screen comes from its files)


NOTHING_TO_OPEN = ("Nothing to open: upload files or type a file or folder on this computer in 1 Yield data, then "
                   "Open.")
NOT_DATA_EXTS = (".geojson", ".json", ".gpkg")     # read as boundaries and zone maps, never as the yield data
NOT_DATA_SCAN = 2000                                # the most files looked at for not_data_files


def not_data_files(roots: list) -> list:
    """Why an input in which nothing was recognised holds no data, for its .geojson / .json / .gpkg files (OCED reads
    them as a field boundary, zone map or plot boundary, never as the logged points of a machine): one line per file,
    naming a polygon file as such (a boundary given as the yield data). Empty when there is none. A file is named once
    (the lines carry its name only): the input given by its path and its copy in the work folder are one file."""
    out, seen, n = [], set(), 0
    for r in roots:
        r = str(r or "")
        if os.path.isfile(r):
            walk = [(os.path.dirname(r), [os.path.basename(r)])]
        elif os.path.isdir(r):
            walk = ((dp, fn) for dp, _dn, fn in os.walk(r))
        else:
            continue
        for dp, fn in walk:
            for f in fn:
                n += 1
                if n > NOT_DATA_SCAN:
                    return out
                p = os.path.join(dp, f)
                if not f.lower().endswith(NOT_DATA_EXTS) or f.lower() in seen:
                    continue
                seen.add(f.lower())
                try:
                    import pyogrio
                    gt = str(pyogrio.read_info(p).get("geometry_type") or "")
                except Exception:
                    gt = ""
                if "polygon" in gt.lower():
                    out.append(f"{f}: a polygon file ({gt}), not the logged points of a machine; give it in step 1 as "
                               "the field boundary, zone map or plot boundary")
                else:
                    out.append(f"{f}: OCED does not read a {os.path.splitext(f)[1].lower()} file as the data of a "
                               "machine (a point shapefile, a .kml / .kmz or the raw files of the monitor); a polygon "
                               "file is given in step 1 as the field boundary, zone map or plot boundary")
    return out


def do_open(source) -> bool:
    """source: ('upload', [UploadedFile]) or ('path', str). Opens the input into a new work folder and detects what
    it holds (engine.run.open_input). The work on screen is replaced only when something usable was found: a path
    that does not exist, an input that cannot be unpacked or in which nothing is recognised leaves it as it is (the
    error is shown) and removes the new folder. The outgoing work is saved first (its files on screen), an outgoing
    folder with nothing in it is removed. Returns True when the input was opened."""
    kind, val = source
    log, wd, cands, err, exc = [], None, None, None, None
    ss.open_error = ss.open_exc = None
    try:
        if kind == "upload":
            names = [os.path.basename(f.name) for f in val]
            low = [n.lower() for n in names]
            dup = sorted({n for n in names if low.count(n.lower()) > 1})
            if dup:
                raise ValueError(f"two uploaded files are named {dup[0]}: OCED cannot tell which set each part "
                                 "belongs to. Zip each set (one zip per folder), or open the folder by its path.")
            wd = er.new_workdir(WORKSPACE, _work_folder_name(kind, val))
            up = os.path.join(wd, "uploads")
            os.makedirs(up, exist_ok=True)
            short = upload_names(names, up)
            for f, n in zip(val, short):
                with open(os.path.join(up, n), "wb") as fh:
                    fh.write(f.getbuffer())
            if short != names:
                log.append("the names of the uploaded files were shortened to fit Windows' path limit under the work "
                           "folder: " + ", ".join(f"{a} -> {b}" for a, b in zip(names, short) if a != b))
            paths, label = [up], ", ".join(names)
        else:
            p = str(val).strip().strip('"')
            if not p or not os.path.exists(p):
                raise ValueError(f"not found on this computer: {p or '(empty)'}")
            wd = er.new_workdir(WORKSPACE, _work_folder_name(kind, p))
            paths, label = [p], p
        cands = er.open_input(paths, wd, log=log.append)
    except ValueError as e:
        err = str(e)
    except Exception as e:                               # shown with its traceback, never swallowed
        err, exc = f"Opening failed ({_error_reason(e)})", e
    if err is None and not cands:
        notes = list(getattr(cands, "notes", None) or [])
        msg = str(getattr(cands, "message", "") or "Nothing that OCED can read was found.")
        head, _, rest = msg.partition("\n")
        names = [os.path.basename(f.name) for f in val] if kind == "upload" else [str(val)]
        arch = [n for n in names if n.lower().endswith((".7z", ".rar", ".tar", ".tar.gz", ".tgz", ".gz", ".bz2",
                                                        ".xz"))]
        why = [f"{n}: this archive type is not unpacked; make a .zip of it or give the unpacked folder" for n in arch]
        why += notes[:max(0, 5 - len(why))]
        said = head.startswith("ISOXML task data was found")    # the message names what was found and why already
        if not why and not said:
            why = not_data_files(list(paths) + ([wd] if wd else []))[:5]   # a boundary or zone map given as data
        if not why and not said:
            why = ["the input holds no file OCED reads (an empty zip or folder?)"]
        more = len(notes) + len(arch) - len(why)
        err = (head + (" Why: " + "; ".join(why) if why else "")
               + (f"; ... and {more} more (Details below)" if more > 0 else "") + ("\n" + rest if rest else ""))
    if err is not None:
        if wd:
            shutil.rmtree(wd, ignore_errors=True)        # the folder this call made: nothing in it to keep
        ss.open_error, ss.open_exc, ss.open_fail_log = err, exc, log
        return False
    if ss.get("workdir") and ss.datasets:
        save_current(quiet=True)                         # the outgoing work, as it is on screen
    elif ss.get("workdir"):
        drop_unused_workdir(ss.workdir)
    _forget_work(clear_inputs=False)
    ss.workdir, ss.cands, ss.open_log, ss.input_label = wd, cands, log, label
    ss.left_out = [str(w) for w in (getattr(cands, "left_out", None) or [])]   # kept with the work (work_record)
    if kind == "upload":
        for n in os.listdir(os.path.join(wd, "uploads")):    # an uploaded zip is unpacked into input/: its copy goes
            if n.lower().endswith(".zip"):
                try:
                    os.remove(os.path.join(wd, "uploads", n))
                except OSError:
                    pass
    else:
        ss.last_open_path = label
    return True


@st.cache_data(max_entries=12, show_spinner="Reading the points ...")
def read_points(path: str, mt: float) -> pd.DataFrame:
    """Every point of a point shapefile with every attribute, plus lon / lat (WGS 84)."""
    import pyogrio
    g = pyogrio.read_dataframe(path)
    if g.crs is not None and not g.crs.equals("EPSG:4326"):
        g = g.to_crs("EPSG:4326")
    df = pd.DataFrame(g.drop(columns="geometry"))
    df["lon"], df["lat"] = g.geometry.x.to_numpy(float), g.geometry.y.to_numpy(float)
    return df


NO_PRJ_LINE = ("This file has no coordinate system (no .prj next to its .shp): the cleaning takes its positions as "
               "WGS 84 longitude / latitude when they are degrees, and refuses it in any other coordinates (it cannot "
               "measure distances without them). Put the file's .prj next to it and open it again to be sure.")


@st.cache_data(max_entries=64, show_spinner=False)
def has_crs(path: str, mt: float) -> bool | None:
    """True when the point shapefile `path` has a coordinate system (its .prj), False when it has none (the cleaning
    takes such a file as WGS 84 when its positions are degrees and refuses it otherwise: engine/clean/yield_clean.py
    points_without_crs), None when it cannot be read here."""
    try:
        import pyogrio
        return pyogrio.read_info(path).get("crs") is not None
    except Exception:
        return None


@st.cache_data(max_entries=12, show_spinner="Building the strips the header swept ...")
def strips_of(path: str, mt: float) -> pd.DataFrame:
    """The readings as the strips they swept (engine.run.preview_swaths, MAP_N at most), each with its file row."""
    try:
        return er.preview_swaths(path, None, n_max=MAP_N)
    except Exception:                                    # a preview problem never takes the page down: the points
        return pd.DataFrame()


def attributes(df: pd.DataFrame) -> list:
    """[(column, label, unit, kind)] of the attributes worth a button: the known ones first (FIRST), then the other
    numeric columns, then the text columns with few distinct values. kind: 'num' (with its colour map), 'cat' or
    'time'."""
    cols = [c for c in df.columns if c not in ("lon", "lat")]
    det = yc.detect_columns(cols)
    by_det = {v: k for k, v in det.items() if v}
    out = {}
    for c in cols:
        if c in HIDDEN:
            continue
        if c in ATTR_INFO:
            lab, unit, cmap = ATTR_INFO[c]
        elif c in by_det and by_det[c] in DET_INFO:
            lab, unit, cmap = DET_INFO[by_det[c]]
        else:
            num = pd.api.types.is_numeric_dtype(df[c])
            if num:
                lab, unit, cmap = c, "", "viridis"
            else:
                n = df[c].astype(str).nunique()
                if n > MAX_CATEGORIES or n < 1:
                    continue
                lab, unit, cmap = c, "", "cat"
        if cmap not in ("cat", "time") and not pd.api.types.is_numeric_dtype(df[c]):
            if pd.to_numeric(df[c], errors="coerce").notna().mean() < 0.5:
                continue                                 # a text column that is not numbers
        if cmap == "cat" and df[c].astype(str).nunique() > MAX_CATEGORIES:
            continue
        v = df[c]
        if cmap not in ("cat", "time") and not np.isfinite(pd.to_numeric(v, errors="coerce").to_numpy(float)).any():
            continue                                     # all empty
        out[c] = (c, lab, unit, cmap)
    known = [c for c in FIRST if c in out] + [det[k] for k in DET_FIRST if det.get(k) in out]
    known = list(dict.fromkeys(known))
    order = known + [c for c in out if c not in known]
    return [out[c] for c in order]


def values_of(df: pd.DataFrame, col: str, kind: str):
    """(numeric values, categories or None, time origin or None) of one attribute: numbers as they are; a time as
    minutes since the first reading; categories as their codes."""
    if kind == "cat":
        s = df[col].astype(str).replace({"": "(empty)", "nan": "(empty)", "None": "(empty)"})
        cats = s.value_counts().index.tolist()
        return s.map({c: i for i, c in enumerate(cats)}).to_numpy(float), cats, None
    if kind == "time":
        t = pd.to_datetime(df[col], errors="coerce")
        if t.notna().any():
            t0 = t.min()
            return ((t - t0).dt.total_seconds() / 60.0).to_numpy(float), None, t0
        return pd.to_numeric(df[col], errors="coerce").to_numpy(float), None, None
    return pd.to_numeric(df[col], errors="coerce").to_numpy(float), None, None


def rgba_of(v, kind, cmap, lo, hi, cats) -> np.ndarray:
    """(n, 4) uint8 colours: categories from PALETTE_CAT; numbers through the colour map between lo and hi; no value
    grey."""
    import matplotlib
    n = len(v)
    out = np.zeros((n, 4), np.uint8)
    fin = np.isfinite(v)
    if kind == "cat":
        pal = np.array([[int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)] for h in PALETTE_CAT], np.uint8)
        idx = np.where(fin, v, 0).astype(int) % len(pal)
        out[:, :3] = pal[idx]
    else:
        cm = matplotlib.colormaps["viridis" if cmap == "time" else cmap]
        t = np.clip((np.where(fin, v, lo) - lo) / (hi - lo if hi > lo else 1.0), 0, 1)
        out[:, :3] = (cm(t)[:, :3] * 255).astype(np.uint8)
    out[:, 3] = 220
    out[~fin] = [158, 158, 158, 150]
    return out


def fmt_value(x, unit="", kind="num", t0=None, cats=None) -> str:
    if x is None or not np.isfinite(x):
        return "—"
    if kind == "cat" and cats is not None:
        return str(cats[int(x)])
    if kind == "time" and t0 is not None:
        return (t0 + pd.Timedelta(minutes=float(x))).strftime("%Y-%m-%d %H:%M")
    a = abs(x)
    s = f"{x:,.2f}" if a >= 0.1 or a == 0 else f"{x:.3g}"   # two decimals, never one
    return f"{s} {unit}".strip()


# satellite basemap: Esri World Imagery as a one-source MapLibre style sent as a data URL
SATELLITE_STYLE = {
    "version": 8,
    "sources": {"satellite": {
        "type": "raster", "tileSize": 256, "maxzoom": 19,
        "tiles": ["https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"],
        "attribution": "Imagery © Esri, Maxar, Earthstar Geographics, and the GIS User Community"}},
    "layers": [{"id": "satellite", "type": "raster", "source": "satellite"}]}
SATELLITE_STYLE_URL = "data:application/json;base64," + base64.b64encode(json.dumps(SATELLITE_STYLE).encode()).decode()

if pdk is not None:
    class _CompactDeck(pdk.Deck):
        """Compact JSON: 60,000 strips in about a third of pydeck's indented payload."""

        def to_json(self):
            from pydeck.bindings.json_tools import default_serialize
            return json.dumps(self, sort_keys=True, default=default_serialize, separators=(",", ":"))


def outline_layer(outline):
    """The field boundary as a cyan line over the strips (outline: [[[lon, lat], ...], ...], one ring per path)."""
    if pdk is None or not outline:
        return None
    # the width in metres, held between 2 and 4 pixels (a string such as width_units="pixels" would reach deck.gl
    # as a pydeck expression, not as the word)
    return pdk.Layer("PathLayer", data=pd.DataFrame({"path": outline}), get_path="path", get_color=OUTLINE_RGB,
                     get_width=1, width_min_pixels=2, width_max_pixels=4, pickable=False)


# the names of the plots on a map: sized in metres to fit inside each polygon along its long side, at most
# PLOT_NAME_MAX_PX high on screen and hidden under PLOT_NAME_MIN_PX (deck.gl's content box cut-off: with many small
# plots the names appear as the map is zoomed in, never as a blur); white with a dark outline (it reads on the
# satellite image and on the yield colours)
PLOT_NAME_MAX_PX, PLOT_NAME_MIN_PX = 18, 9
PLOT_NAME_EM = 0.62                  # the width of one character of the bold sans-serif, in its height (an estimate)
PLOT_NAME_FILL = 0.85                # the share of the polygon's long side a name may take
PLOT_NAME_HIGH = 0.55                # the share of its short side a name may take


def plot_marks(polys) -> dict:
    """The plots of a plot boundary for the maps (polys: small_area.read_polygons' polygons, named as the small area
    table names them): {'rings': [{'path': [[lon, lat], ...], 'plot': name}, ...] (a ring per part), 'labels':
    [{'name', 'pos': [lon, lat], 'size' (m), 'angle' (degrees counter-clockwise, along the long side, never upside
    down), 'box' (m, the content box of the cut-off)}, ...] (one per polygon, at the point farthest inside its
    largest part), 'cutoff' (px)}. A polygon too small for a name 0.05 m high has no label (its hover names it)."""
    import math
    from shapely.ops import polylabel
    rings, labels = [], []
    if polys is None or not len(polys):
        return {"rings": rings, "labels": labels, "cutoff": 0.0}
    from shapely import affinity
    ll = polys.to_crs(4326)
    # metres in a local frame (east, north) at each polygon: the angles as the map draws them (Web Mercator keeps
    # the local angles; a UTM grid would turn them by its convergence)
    M_DEG = 111_320.0

    def parts(g):
        if g is None or g.is_empty:
            return []
        if g.geom_type == "Polygon":
            return [g]
        return [p for g_ in getattr(g, "geoms", []) for p in parts(g_)]
    for name, g_ll in zip(polys["name"].astype(str).tolist(), ll.geometry):
        for p in parts(g_ll):
            rings.append({"path": [[float(x), float(y)] for x, y in p.exterior.coords], "plot": name})
        if g_ll is None or g_ll.is_empty:
            continue
        c0 = g_ll.centroid
        lon0, lat0, kx = float(c0.x), float(c0.y), M_DEG * math.cos(math.radians(float(c0.y)))
        g_m = affinity.affine_transform(g_ll, [kx, 0.0, 0.0, M_DEG, -kx * lon0, -M_DEG * lat0])
        pm = [p for p in parts(g_m) if p.area > 0]
        if not pm:
            continue
        big = max(pm, key=lambda p: p.area)
        rect = list(big.minimum_rotated_rectangle.exterior.coords)
        if len(rect) < 4:
            continue
        e1 = (rect[1][0] - rect[0][0], rect[1][1] - rect[0][1])
        e2 = (rect[2][0] - rect[1][0], rect[2][1] - rect[1][1])
        l1, l2 = math.hypot(*e1), math.hypot(*e2)
        if min(l1, l2) <= 0:
            continue
        if max(l1, l2) < 1.15 * min(l1, l2):            # about square: the side nearer the horizontal
            e = min((e1, e2), key=lambda v: abs(v[1]) / math.hypot(*v))
        else:
            e = e1 if l1 >= l2 else e2
        ang = (math.degrees(math.atan2(e[1], e[0])) + 90.0) % 180.0 - 90.0      # never upside down
        ang = 90.0 if ang <= -89.99 else ang            # an upright name reads from the bottom up
        along = math.hypot(*e)
        across = (l1 * l2) / along
        try:
            c = polylabel(big, tolerance=max(min(along, across) / 100.0, 0.01))
        except Exception:                                # noqa: BLE001 - an odd ring: its representative point
            c = big.representative_point()
        inner = big.exterior.distance(c) if big.contains(c) else across / 2.0
        size = min(PLOT_NAME_FILL * along / (PLOT_NAME_EM * max(len(name), 1)), PLOT_NAME_HIGH * across,
                   1.4 * inner)
        if not size >= 0.05:
            continue
        labels.append({"name": name, "pos": [lon0 + float(c.x) / kx, lat0 + float(c.y) / M_DEG], "size": float(size),
                       "angle": float(ang)})
    # one content box for every name of the layer, in its own height (a square that holds the longest name turned
    # any way): the cut-off is that box's height on screen when a name is PLOT_NAME_MIN_PX high
    k = max([math.hypot(PLOT_NAME_EM * 1.25 * len(x["name"]) / 2.0, 0.65) for x in labels] or [1.0]) + 0.5
    for x in labels:
        b = k * x["size"]
        x["box"] = [-b, -b, 2 * b, 2 * b]
    return {"rings": rings, "labels": labels, "cutoff": float(2 * k * PLOT_NAME_MIN_PX)}


def plot_name_layers(marks: dict | None, ring_id: str | None = None, label_id: str | None = None,
                     rings: bool = True) -> list:
    """The deck.gl layers of plot_marks: the plot rings (0.4.6: a white line, PLOT_LINE_RGB, not the cyan of the
    field boundary), pickable (the mouse on a plot's line names it: 'plot' in its
    rows, with 'hd' and 'pd', explorer's tooltip switches; rings False: the caller draws them) and the names (a
    TextLayer, not pickable)."""
    if pdk is None or not marks:
        return []
    out = []
    if rings and marks.get("rings"):
        out.append(pdk.Layer("PathLayer", **({"id": ring_id} if ring_id else {}), data=pd.DataFrame(
            {"path": [r["path"] for r in marks["rings"]], "plot": [r["plot"] for r in marks["rings"]],
             "hd": "none", "pd": "inline"}), get_path="path", get_color=PLOT_LINE_RGB, get_width=1,
            width_min_pixels=2, width_max_pixels=4, pickable=True))
    if marks.get("labels"):
        L = marks["labels"]
        out.append(pdk.Layer(
            "TextLayer", **({"id": label_id} if label_id else {}),
            data=pd.DataFrame({"name": [x["name"] for x in L], "pos": [x["pos"] for x in L],
                               "size": [x["size"] for x in L], "angle": [x["angle"] for x in L],
                               "box": [x["box"] for x in L]}),
            get_text="name", get_position="pos", get_size="size", get_angle="angle", get_content_box="box",
            size_units=pdk.types.String("meters"), size_max_pixels=PLOT_NAME_MAX_PX,
            content_cutoff_pixels=[0, marks["cutoff"]], billboard=False,
            get_text_anchor=pdk.types.String("middle"), get_alignment_baseline=pdk.types.String("center"),
            get_color=[255, 255, 255, 255], outline_width=3, outline_color=[8, 22, 48, 235],
            font_settings={"sdf": True}, font_family=pdk.types.String("Arial, Helvetica, sans-serif"),
            font_weight=700, character_set=pdk.types.String("auto"), pickable=False))
    return out


# the hover box of every map of the readings (0.4.4): the light card of the harvest replay's card of a reading
# (engine/replay_player.html .glass / .rp-card: white, the navy text, a light navy edge, rounded corners, a soft
# shadow), at the size it had (12 px); before 0.4.4 a navy box with white text
MAP_TIP_STYLE = {"backgroundColor": "#FFFFFF", "color": "#00358E", "fontSize": "12px", "lineHeight": "1.4",
                 "border": "1px solid rgba(0,53,142,0.14)", "borderRadius": "10px", "padding": "8px 11px",
                 "boxShadow": "0 1px 2px rgba(16,24,40,0.06), 0 10px 30px rgba(0,38,107,0.16)"}


def map_tooltip(label: str, plots: bool = False, more: str = "", cls: str | None = None) -> dict:
    """The hover of the maps of the readings (explorer's, the general map, and the small area's): the reading's
    value as '<b>label</b>: v' (v: fmt_value, two decimals and the unit) in the light card of MAP_TIP_STYLE (0.4.4;
    the navy box before). plots: a map with plot lines, whose line says 'Plot <name>' instead: one template serves
    every layer and the chart leaves a field an
    object lacks as it is written, so each part is shown by an inline display the rows switch ('hd' none on a plot's
    line, 'pd' inline): a placeholder left as written is not a display value and the browser drops it. more: html
    added after it, in the same pattern (the small area's lines, SA_TIP_MORE); cls: a class around the whole (the
    small area's, whose box SA_TIP_FIT_JS keeps inside the map)."""
    h = (f'<span style="display:{{hd}}"><b>{html.escape(label)}</b>: {{v}}</span>'
         '<span style="display:none;display:{pd}"><b>Plot</b> {plot}</span>' if plots else
         f"<b>{html.escape(label)}</b>: {{v}}") + more
    return {"html": f'<div class="{cls}">{h}</div>' if cls else h, "style": dict(MAP_TIP_STYLE)}


def plot_tooltip(label: str) -> dict:
    """explorer's tooltip on a map with plot names (map_tooltip with plots): the reading's value as before
    ('<b>label</b>: v'), or on a plot's line 'Plot <name>'."""
    return map_tooltip(label, plots=True)


def strips_layer(df: pd.DataFrame, layer_id: str | None = None, line: bool = False, **kw):
    """The readings as the strips they swept, the layer of every map of the readings (explorer's, the small area's):
    df's 'polygon' (a ring of [lon, lat]) filled with its 'rgb' (rgba_of), no outline, pickable; its 'v' (the value
    as fmt_value writes it) is the hover's (map_tooltip). line: each strip outlined in its own 'line' colour (the
    small area: a reading removed by the cleaning, by hand or left out by the import); kw: more options of the
    layer (an auto_highlight)."""
    return pdk.Layer("PolygonLayer", **({"id": layer_id} if layer_id else {}), data=df, get_polygon="polygon",
                     get_fill_color="rgb", filled=True, stroked=bool(line),
                     **({"get_line_color": "line", "line_width_min_pixels": 1} if line else {}), pickable=True, **kw)


# px: the map column the explorer's first view is fitted for. 430, not the 560 of a wide page's step card (1.8 of 2.8):
# at 1,280 px with the sidebar open (Streamlit's default on a desktop) the column is about 450 px, and a field fitted
# for 560 px was cut left and right on first open; on a wide screen the field is a little smaller. A phone (a column
# of about 260 px) still needs one pinch to see a long field whole (0.4.0)
EXPLORER_MAP_W = 430


def deck(layers, lon, lat, height, tooltip=None, width=900, max_zoom: float = 17, on_select=None, key=None):
    """The map of the layers, fitted to the positions given. on_select (a callback) with key: a click on an object
    selects it (one at a time; every layer needs an id) and the callback reads st.session_state[key].selection."""
    lon, lat = np.asarray(lon, float), np.asarray(lat, float)
    ok = np.isfinite(lon) & np.isfinite(lat)
    if not ok.any():                                 # nothing with a position: no map (never a crash)
        st.caption("No reading with a position to map.")
        return
    lon, lat = lon[ok], lat[ok]
    lo0, lo1 = float(np.nanmin(lon)), float(np.nanmax(lon))
    la0, la1 = float(np.nanmin(lat)), float(np.nanmax(lat))
    coslat = np.cos(np.radians((la0 + la1) / 2))
    z_w = np.log2(0.9 * width * 360.0 / (512.0 * max(lo1 - lo0, 1e-6)))
    z_h = np.log2(0.9 * height * 360.0 * coslat / (512.0 * max(la1 - la0, 1e-6)))
    view = pdk.ViewState(latitude=(la0 + la1) / 2, longitude=(lo0 + lo1) / 2,
                         zoom=float(np.clip(min(z_w, z_h), 9, max_zoom)))
    chart = _CompactDeck(layers=layers, initial_view_state=view, map_style=SATELLITE_STYLE_URL, tooltip=tooltip)
    if on_select is not None:
        return st.pydeck_chart(chart, height=height, on_select=on_select, selection_mode="single-object", key=key)
    st.pydeck_chart(chart, height=height)


def legend(kind, cmap, lo, hi, unit, t0=None, cats=None, counts=None, note: str = ""):
    """Under the map: the colour bar from lo to hi (note: what the scale is, e.g. SMS's default's), or one chip per
    category with its points."""
    if kind == "cat":
        items = []
        for i, c in enumerate(cats[:MAX_CATEGORIES]):
            col = PALETTE_CAT[i % len(PALETTE_CAT)]
            n = int(counts.get(i, 0)) if counts is not None else None
            items.append(f'<span style="display:inline-flex;align-items:center;gap:6px;margin:2px 14px 2px 0;'
                         f'font-size:0.86rem"><span style="width:12px;height:12px;border-radius:50%;background:{col};'
                         f'border:1px solid #1F2937"></span><b>{html.escape(str(c))}</b>'
                         + (f" {n:,} points" if n is not None else "") + "</span>")
        st.html('<div style="display:flex;flex-wrap:wrap">' + "".join(items) + "</div>")
        return
    import matplotlib
    cm = matplotlib.colormaps["viridis" if cmap == "time" else cmap]
    stops = ", ".join(matplotlib.colors.to_hex(cm(x)) for x in np.linspace(0, 1, 11))
    st.html(f'<div class="oced-legend"><span>{html.escape(fmt_value(lo, unit, kind, t0))}</span>'
            f'<div class="oced-bar" style="background:linear-gradient(90deg,{stops})"></div>'
            f'<span>{html.escape(fmt_value(hi, unit, kind, t0))}</span>'
            + (f'<span>· {html.escape(note)}</span>' if note else "") + '</div>')


def mark_chip(fill, line, text: str) -> str:
    """One chip under a map's legend (HTML): a strip's colour (fill, outlined in line, rgba lists) and what it is."""
    f = "rgba({},{},{},{:.2f})".format(*list(fill)[:3], list(fill)[3] / 255)
    e = "rgba({},{},{},{:.2f})".format(*list(line)[:3], list(line)[3] / 255)
    return (f'<div style="display:flex;flex-wrap:wrap"><span style="display:inline-flex;align-items:center;gap:6px;'
            f'margin:2px 14px 2px 0;font-size:0.84rem"><span style="width:14px;height:12px;border-radius:3px;'
            f'background:{f};border:2px solid {e}"></span>{html.escape(text)}</span></div>')


def _lower_first(text) -> str:
    """A label inside a sentence: its first letter in lower case, the rest as written ('Left out by ... of Map 2' ->
    'left out by ... of Map 2')."""
    t = str(text or "")
    return t[:1].lower() + t[1:]


SD_LABEL = "SD (population, as SMS)"                    # the map panel's SD: ddof 0, as SMS's Edit Legend


def stats_of(v: np.ndarray) -> dict:
    f = v[np.isfinite(v)]
    if not len(f):
        return {"n": int(len(v)), "valid": 0}
    m, sd = float(f.mean()), float(f.std(ddof=0))     # the population SD, as SMS's Edit Legend and final_map.sd
    return {"n": int(len(v)), "valid": int(len(f)), "min": float(f.min()), "p2": float(np.percentile(f, 2)),
            "mean": m, "median": float(np.median(f)), "p98": float(np.percentile(f, 98)), "max": float(f.max()),
            "sd": sd, "cv": (100 * sd / m if m else None)}


@st.cache_data(max_entries=12, show_spinner=False)
def attribute_table_of(path: str, mt: float) -> pd.DataFrame:
    """attribute_table of a point file, computed once per file and modification time (not on every click)."""
    return attribute_table(read_points(path, mt))


@st.cache_data(max_entries=12, show_spinner=False)
def operation_of(path: str, mt: float) -> dict:
    """What a point file is (engine.clean.applied3s.detect_operation over every record), once per file and
    modification time."""
    df = read_points(path, mt)
    return a3.detect_operation([c for c in df.columns if c not in ("lon", "lat")], df)


def attribute_table(df: pd.DataFrame) -> pd.DataFrame:
    """Every column of the file: what it is, its unit, how many points have a value, and its range or values."""
    rows = []
    det = yc.detect_columns([c for c in df.columns if c not in ("lon", "lat")])
    by_det = {v: k for k, v in det.items() if v}
    for c in df.columns:
        if c in ("lon", "lat"):
            continue
        meaning = (STD_INFO[c][3] if c in STD_INFO else
                   f"{DET_INFO[by_det[c]][0]} (recognised by the cleaning)" if c in by_det and by_det[c] in DET_INFO
                   else ATTR_INFO[c][0] if c in ATTR_INFO else "")
        unit = STD_INFO[c][2] if c in STD_INFO else (ATTR_INFO.get(c) or DET_INFO.get(by_det.get(c), ("", "")))[1]
        s = df[c]
        num = pd.to_numeric(s, errors="coerce") if not pd.api.types.is_numeric_dtype(s) else s
        if pd.api.types.is_numeric_dtype(s) or num.notna().mean() > 0.9:
            f = num[np.isfinite(num.astype(float))]
            ints = bool(len(f)) and bool((f.astype(float) % 1 == 0).all())   # ids, counts: no decimals
            n2 = (lambda x: f"{x:,.0f}") if ints else (lambda x: f"{x:,.2f}" if abs(x) >= 0.1 or x == 0 else f"{x:.3g}")
            rng = (f"{n2(f.min())} … {n2(f.max())}" if len(f) else "—")
            mean = f"{f.mean():,.2f}" if len(f) else "—"
            valid = int(len(f))
        else:
            vals = s.astype(str)
            vals = vals[~vals.isin(["", "nan", "None"])]
            u = vals.unique()
            rng = ", ".join(map(str, u[:4])) + (f" … ({len(u):,} values)" if len(u) > 4 else "")
            mean, valid = "", int(len(vals))
        rows.append({"attribute": c, "meaning": meaning, "unit": unit, "points with a value": valid,
                     "range / values": rng, "mean": mean})
    return pd.DataFrame(rows)


def corrected_column(C: dict, cols, ycol) -> tuple[str, str] | None:
    """The column of the clean file that carries the correction factors, and how it was made: Yld_Level (or the
    symmetric Yld_Lvl_Sy) = the clean dry yield x the combine factor x L when the yields were adjusted to the grower's
    weight; Yld_Harm = the clean dry yield x the combine factor when only that was applied. None without a factor."""
    R = C["R"]
    L = R.get("level") or {}
    MF = {str(k): float(v) for k, v in ((R.get("machines") or {}).get("factor_applied") or {}).items()}
    harm_on = "Yld_Harm" in cols and any(abs(v - 1) > 1e-9 for v in MF.values())
    fac = ", ".join((f"{m} x {v:.4f}" if abs(v - 1) > 1e-9 else f"{m} x 1 (reference)") for m, v in MF.items())
    fcol = R.get("yield_column_for_difm")
    Lf = L.get("factor_final", L.get("factor"))
    if C.get("adjusted") and fcol in cols and fcol not in (ycol, "Yld_Harm") and Lf is not None:
        base = "the clean symmetric dry yield (Yld_Dry_Sy)" if fcol == "Yld_Lvl_Sy" else "the clean dry yield"
        given = er.ticket_label({"value": L.get("ticket_value"), "unit": L.get("ticket_unit")}) if L.get("ticket_value") else ""
        return fcol, (f"{fcol} = {base}" + (f" x the combine factor ({fac})" if harm_on else "")
                      + f" x L {float(Lf):.4f} (the grower's {given}" + (f" over {float(L['ticket_area_ac']):,.2f} ac"
                                                                        if L.get("ticket_area_ac") else "")
                      + "). Its own colour scale; the column at the right of the statistics is the change against the "
                        "clean map.")
    if harm_on:
        return "Yld_Harm", (f"Yld_Harm = the clean dry yield x the combine factor ({fac}). Its own colour scale; the "
                            "column at the right of the statistics is the change against the clean map.")
    return None


TOP_N = 6                        # the attributes on the pills of a map; the others are under 'More'
_STD_COL = {"yield": "Yld_Vol_Dr", "moisture": "Moisture__", "speed_mph": "Speed_mph_", "width_ft": "Swth_Wdth_",
            "yield_wet": "Yld_Vol_We", "machine": "Machine", "dataset": "Dataset"}
DRAW_HELP = ("Strips: the ground the header swept by each reading. Points: one dot per reading (used when the strips "
             "cannot be built).")


def top_attrs(names: list, op: dict | None = None, first=(), n: int = TOP_N) -> list:
    """The attributes on the pills of a map (the others are under 'More'): for a yield file the first n present of
    the dry yield, the columns in `first` (a corrected yield), Yld_Level, Yld_Harm, the moisture, speed, width, wet
    yield and machine / dataset; for a planter or sprayer file its rates, speed, width and machine; then the other
    attributes in their order until there are n."""
    det = yc.detect_columns(list(names))

    def c(k):
        return det.get(k) or _STD_COL.get(k)
    rates = [r for r in (op or {}).get("rates") or []]
    if c("yield") in names or not rates:
        pref = [c("yield"), *first, "Yld_Level", "Yld_Harm", c("moisture"), c("speed_mph"), c("width_ft"),
                c("yield_wet"), c("machine"), c("dataset")]
    else:
        pref = [*first, *rates, (op or {}).get("speed") or c("speed_mph"), c("width_ft"),
                (op or {}).get("machine") or c("machine")]
    top = [x for x in dict.fromkeys(pref) if x and x in names][:n]
    return top + [x for x in names if x not in top][:max(n - len(top), 0)]


def _more_pick(key: str):
    """The 'More' select of a map: its choice goes onto the pills (as the attribute shown), the select empties."""
    v = ss.get(f"attr_more_{key}")
    if v:
        ss[f"attr_{key}"] = v
    ss[f"attr_more_{key}"] = None


def explorer(shp: str, key: str, height: int = 520, default: str | None = None, outline=None, extras: bool = True,
             scale_of: str | None = None, base_for: dict | None = None, labels: dict | None = None,
             col_help: dict | None = None, data: str | None = None, col_from: dict | None = None,
             plots: dict | None = None, mark: dict | None = None):
    """The map of a point file coloured by the attribute chosen on the pills (six of them, the others under 'More',
    the way the readings are drawn at the right), with its legend under it and its statistics and histogram beside
    it. outline: the field boundary (rings of [lon, lat]) drawn over the strips; extras False: no attribute table and
    first records (the caller draws explorer_extras where it wants them); scale_of: another point file whose values
    of the same column give the colour scale (the map of your settings on the default's scale: the same colour is the same value);
    base_for: {column: base column}: while that column is shown, every statistic is also given as the change against
    the base column (the column "change vs the clean map"); labels: {column: pill label} (a corrected yield is
    'Final yield (Yld_Level)'); col_help: {column: the "?" of the side heading while it is shown}; data: which data
    the map shows, after the column in the side heading ('SMS default (step 2)', 'your settings', 'clean (step 3)':
    data_word); col_from: {column: what its values are computed from} (yield_sources), said after the column's
    name in the side heading; plots: the plot boundary (plot_marks: its rings, a line whose hover names its plot,
    and each plot's name inside it), drawn over the outline; mark: {rows: a boolean per reading of the file, fill,
    line (rgba), label, hover}: those readings drawn in that colour (outlined, over the others) whatever the attribute,
    with a chip under the legend (step 2's Map 1: the readings the import settings of Map 2 leave out, 0.4.4)."""
    if not shp or not os.path.exists(shp):
        st.error("The file is no longer on disk.", icon=":material/error:")
        return
    df = read_points(shp, mtime(shp))
    attrs = attributes(df)
    if not attrs:
        st.warning("This file holds no attribute to map.", icon=":material/warning:")
        return
    labels, col_help = dict(labels or {}), dict(col_help or {})
    names = [a[0] for a in attrs]
    info = {a[0]: a for a in attrs}
    akey = f"attr_{key}"
    if ss.get(akey) not in names:
        ss[akey] = default if default in names else names[0]
    top = top_attrs(names, operation_of(shp, mtime(shp)), first=[c for c in labels if c in names])
    shown = top + ([ss[akey]] if ss[akey] not in top else [])          # a pick from 'More' joins the pills
    rest = [c for c in names if c not in shown]

    def pill_text(c):
        return labels.get(c) or (info[c][1] + (f" ({info[c][2]})" if info[c][2] else ""))
    with st.container(key=f"attr_box_{key}"):
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            pick = st.pills("Attribute on the map", shown, selection_mode="single", required=True, key=akey,
                            format_func=pill_text, label_visibility="collapsed")
            if rest:
                st.selectbox("More attributes", rest, index=None, placeholder=f"More ({len(rest)})",
                             key=f"attr_more_{key}", format_func=pill_text, label_visibility="collapsed",
                             on_change=_more_pick, args=(key,), width=190)
            st.space("stretch")
            draw = st.segmented_control("Draw the readings as", ["strips", "points"], default="strips", required=True,
                                        key=f"draw_{key}", format_func={"strips": "Strips",
                                                                        "points": "Points"}.get,
                                        label_visibility="collapsed", help=DRAW_HELP)
    col = pick if pick in names else ss.get(akey) if ss.get(akey) in names else names[0]
    _, label, unit, cmap = info[col]
    label = labels.get(col) or label
    base_col = (base_for or {}).get(col)
    kind = "cat" if cmap == "cat" else "time" if cmap == "time" else "num"
    v, cats, t0 = values_of(df, col, kind)
    S = stats_of(v) if kind != "cat" else None
    lo, hi = ((S["p2"], S["p98"]) if (S and S.get("valid")) else (0.0, max(len(cats or []) - 1, 1)))
    if kind == "num" and S and S.get("valid") and hi <= lo:
        lo, hi = S["min"], S["max"]
    scale_note = ""
    if scale_of and kind == "num" and os.path.exists(scale_of):
        df_s = read_points(scale_of, mtime(scale_of))
        if col in df_s:
            S_s = stats_of(values_of(df_s, col, "num")[0])
            if S_s.get("valid"):
                lo, hi = (S_s["p2"], S_s["p98"]) if S_s["p98"] > S_s["p2"] else (S_s["min"], S_s["max"])
                scale_note = "scale of SMS's default"
    c_map, c_side = st.columns([1.8, 1], gap="medium")      # the side wide enough for its table's labels
    with c_map:
        pv = strips_of(shp, mtime(shp)) if draw == "strips" else pd.DataFrame()
        if draw == "strips" and ("polygon" not in pv or "row" not in pv):
            st.caption("The strips cannot be built for this file (no heading, width or distance): points instead.")
            pv = pd.DataFrame()
        if pv.empty:
            rows = np.flatnonzero(np.isfinite(df["lon"].to_numpy()) & np.isfinite(df["lat"].to_numpy()))
            if len(rows) > MAP_N:
                # every marked reading stays drawn (the chip counts them all); the sample fills the rest
                mk0 = np.asarray((mark or {}).get("rows") if (mark or {}).get("rows") is not None else [], bool)
                mk0 = mk0[rows] if len(mk0) == len(df) else np.zeros(len(rows), bool)
                keep, rest = rows[mk0], rows[~mk0]
                if len(keep) > MAP_N:                     # (a very large count: a sample of them too)
                    keep = np.random.default_rng(1).choice(keep, MAP_N, replace=False)
                n_rest = max(MAP_N - len(keep), 0)
                if len(rest) > n_rest:
                    rest = np.random.default_rng(0).choice(rest, n_rest, replace=False)
                rows = np.sort(np.concatenate([keep, rest]))
            pv = pd.DataFrame({"lon": df["lon"].to_numpy()[rows], "lat": df["lat"].to_numpy()[rows], "row": rows})
        rows = pv["row"].to_numpy(int)
        vr = v[rows]
        rgba = rgba_of(vr, kind, cmap, lo, hi, cats)
        txt = [fmt_value(x, unit, kind, t0, cats) for x in vr]
        m_all = np.asarray((mark or {}).get("rows") if (mark or {}).get("rows") is not None else [], bool)
        m_all = m_all if len(m_all) == len(df) else np.zeros(len(df), bool)
        mk = m_all[rows]                                 # the marked readings among those drawn
        if mk.any():
            rgba[mk] = mark.get("fill") or ALL_LEFT_FILL
            txt = [t + f" · {mark.get('hover') or mark.get('label')}" if m else t for t, m in zip(txt, mk)]
        if pdk is None:
            st.map(pd.DataFrame({"lat": pv["lat"], "lon": pv["lon"]}), height=height)
        else:
            layers = []
            has = pv["polygon"].notna().to_numpy() if "polygon" in pv else np.zeros(len(pv), bool)
            if (has & ~mk).any():
                h_ = has & ~mk
                layers.append(strips_layer(pd.DataFrame(
                    {"polygon": pv["polygon"][h_].tolist(), "rgb": rgba[h_].tolist(),
                     "v": [t for t, h in zip(txt, h_) if h]})))
            if (~has & ~mk).any():
                p_ = ~has & ~mk
                layers.append(pdk.Layer("ScatterplotLayer", data=pd.DataFrame(
                    {"lon": pv["lon"].to_numpy()[p_], "lat": pv["lat"].to_numpy()[p_],
                     "rgb": rgba[p_].tolist(), "v": [t for t, h in zip(txt, p_) if h]}),
                    get_position=["lon", "lat"], get_fill_color="rgb", get_radius=2, radius_min_pixels=1.5,
                    radius_max_pixels=6, pickable=True))
            if (has & mk).any():                         # the marked strips over every unmarked reading, outlined
                h_ = has & mk
                layers.append(strips_layer(pd.DataFrame(
                    {"polygon": pv["polygon"][h_].tolist(), "rgb": rgba[h_].tolist(),
                     "line": [list(mark.get("line") or ALL_LEFT_LINE)] * int(h_.sum()),
                     "v": [t for t, h in zip(txt, h_) if h]}), line=True))
            if (~has & mk).any():                        # the marked points (no strip) over the others, outlined
                p_ = ~has & mk
                layers.append(pdk.Layer("ScatterplotLayer", data=pd.DataFrame(
                    {"lon": pv["lon"].to_numpy()[p_], "lat": pv["lat"].to_numpy()[p_],
                     "rgb": rgba[p_].tolist(), "v": [t for t, h in zip(txt, p_) if h]}),
                    get_position=["lon", "lat"], get_fill_color="rgb", get_radius=2, radius_min_pixels=1.5,
                    radius_max_pixels=6, stroked=True, get_line_color=list(mark.get("line") or ALL_LEFT_LINE),
                    line_width_min_pixels=1, pickable=True))
            ol = outline_layer(outline)
            if ol is not None:
                layers.append(ol)
            layers += plot_name_layers(plots)
            # the fit: the readings, the boundary and every plot in view on first open, for the map column's width
            # (about 560 px of a wide page, not deck()'s 900: a field wider than tall opened cut left and right)
            fx, fy = [pv["lon"].to_numpy(float)], [pv["lat"].to_numpy(float)]
            for ring in list(outline or []) + [r.get("path") or [] for r in (plots or {}).get("rings") or []]:
                try:
                    xy = np.asarray(ring, float)
                except (TypeError, ValueError):
                    continue
                if xy.ndim == 2 and xy.shape[1] >= 2:
                    fx.append(xy[:, 0])
                    fy.append(xy[:, 1])
            deck(layers, np.concatenate(fx), np.concatenate(fy), height, width=EXPLORER_MAP_W,
                 tooltip=map_tooltip(label, plots=bool((plots or {}).get("rings"))))
        counts = pd.Series(v[np.isfinite(v)].astype(int)).value_counts().to_dict() if kind == "cat" else None
        legend(kind, cmap, lo, hi, unit, t0, cats, counts, note=scale_note)
        if m_all.any():
            st.html(mark_chip(mark.get("fill") or ALL_LEFT_FILL, mark.get("line") or ALL_LEFT_LINE,
                              f"{mark.get('label')} ({int(m_all.sum()):,})"
                              + (f" · {mark.get('name')}" if mark.get("name") else "")))
    # what the map shows, behind the "?" of the side heading (the column's own text first when the caller gives one)
    how = ((f"All {len(df):,} readings" if len(pv) >= len(df) else f"A random {len(pv):,} of the {len(df):,} readings")
           + (" as the strips their header swept" if "polygon" in pv else " as points")
           + (", coloured from the 2nd to the 98th percentile" + (" of SMS's default import" if scale_note else "")
              if kind != "cat" else "")
           + ". Point at a strip to read its value; nothing is interpolated."
           + (f" The readings in {mark.get('name') or 'their own colour'}, outlined: "
              f"{_lower_first(mark.get('label'))}." if m_all.any() else "")
           + ((" The cyan line is the field boundary, the white lines the plots" if outline
               else " The white lines are the plots")
              + ", each plot's name inside it (a small plot's name appears as the map is zoomed in); point at a "
                "plot's line for its name." if (plots or {}).get("rings") else
              " The cyan line is the field boundary." if outline else "")
           + (" Values beyond the scale are counted in the end bars of the histogram." if kind == "num" else ""))
    with c_side:
        st.markdown(f"**{label}**" + (f" · {unit}" if unit else "") + f"  \n`{col}`"
                    + (f" {html.escape((col_from or {})[col])}" if (col_from or {}).get(col) else "")
                    + (f" · {html.escape(data)}" if data else ""),
                    help=(col_help[col] + (" Values beyond the scale are counted in the end bars of the histogram."
                                           if kind == "num" else "")) if col_help.get(col) else how)
        if kind == "cat":
            vc = pd.Series(df[col].astype(str).replace({"": "(empty)", "nan": "(empty)"})).value_counts()
            st.dataframe(pd.DataFrame({"value": vc.index, "points": vc.values,
                                       "share (%)": 100 * vc.values / max(len(df), 1)}), hide_index=True,
                         height=min(36 * (len(vc) + 1) + 3, 420),
                         column_config={"share (%)": st.column_config.NumberColumn(format="%.2f")})
        elif S and S.get("valid"):
            rows_ = [("points with a value", f"{S['valid']:,} of {S['n']:,}"),
                     ("minimum", fmt_value(S["min"], unit, kind, t0)), ("2nd percentile", fmt_value(S["p2"], unit, kind, t0)),
                     ("mean", fmt_value(S["mean"], unit, kind, t0)), ("median", fmt_value(S["median"], unit, kind, t0)),
                     ("98th percentile", fmt_value(S["p98"], unit, kind, t0)), ("maximum", fmt_value(S["max"], unit, kind, t0))]
            if kind == "num":
                rows_ += [(SD_LABEL, fmt_value(S["sd"], unit)), ("CV", f"{S['cv']:.2f} %" if S.get("cv") else "—")]
                av = avg_of(df, col) if per_area(unit) else None
                if av is not None:
                    rows_.insert(4, ("average (SMS, area-weighted)", fmt_value(av, unit)))
            if base_col and kind == "num" and base_col in df:
                vb, _, _ = values_of(df, base_col, "num")
                Sb = stats_of(vb)
                ref = {"minimum": Sb.get("min"), "2nd percentile": Sb.get("p2"), "mean": Sb.get("mean"),
                       "median": Sb.get("median"), "98th percentile": Sb.get("p98"), "maximum": Sb.get("max"),
                       SD_LABEL: Sb.get("sd"), "average (SMS, area-weighted)": avg_of(df, base_col)}
                cur = {"minimum": S.get("min"), "2nd percentile": S.get("p2"), "mean": S.get("mean"),
                       "median": S.get("median"), "98th percentile": S.get("p98"), "maximum": S.get("max"),
                       SD_LABEL: S.get("sd"), "average (SMS, area-weighted)": avg_of(df, col)}

                def chg(k):
                    if k == "CV" and S.get("cv") and Sb.get("cv"):
                        return f"{S['cv'] - Sb['cv']:+.2f} points"
                    a, b = cur.get(k), ref.get(k)
                    if a is None or b is None or not np.isfinite(a) or not np.isfinite(b):
                        return ""
                    return f"{a - b:+,.2f} {unit}".strip() + (f" ({100 * (a - b) / b:+,.2f} %)" if b else "")
                tbl = pd.DataFrame([(k, v_, chg(k)) for k, v_ in rows_],
                                   columns=["statistic", "value", "change vs the clean map"])
            else:
                tbl = pd.DataFrame(rows_, columns=["statistic", "value"])
            # the statistic's name in full and the value beside it within the side column; 0.4.6: with the change
            # beside them (three columns) the statistic is pinned and narrower, and the others scroll sideways in a
            # narrow window (1,024 px) instead of being cut
            three = "change vs the clean map" in tbl.columns
            st.dataframe(tbl, hide_index=True, height=36 * (len(rows_) + 1) + 3,
                         column_config={"statistic": st.column_config.TextColumn(width=150 if three else 200,
                                                                                 pinned=True if three else None),
                                        "value": st.column_config.TextColumn(width=104),
                                        **({"change vs the clean map": st.column_config.TextColumn(
                                            "change", width=150, help="The change against the clean map.")}
                                           if three else {})})
            f = v[np.isfinite(v)]
            if len(f) > 1 and kind == "num" and S["p98"] > S["p2"]:
                import altair as alt
                pad = 0.25 * (S["p98"] - S["p2"])
                h, e = np.histogram(np.clip(f, S["p2"] - pad, S["p98"] + pad), bins=30)
                hist = pd.DataFrame({"from": e[:-1], "to": e[1:], "points": h})
                ch = (alt.Chart(hist, height=210).mark_bar(color=brand.NAVY)
                      .encode(x=alt.X("from:Q", bin="binned", title=label + (f" ({unit})" if unit else ""),
                                      axis=alt.Axis(format=",.4~r", tickCount=6)),
                              x2="to:Q", y=alt.Y("points:Q", title="points"),
                              tooltip=[alt.Tooltip("from:Q", format=".3~g"), alt.Tooltip("to:Q", format=".3~g"),
                                       "points:Q"]))
                st.altair_chart(ch, width="stretch")
        else:
            st.caption("No point has a value.")
    if not extras:
        return
    explorer_extras(shp)


def map_folded(tag: str) -> bool:
    """The maps of step 2 open folded: only in the test mode (OCED_ALL_STEPS, every step drawn in one run), once the
    file has a cleaning with its clean shapefile on disk, as the long page of 0.3.x folded them so that a rerun drew
    one map per step. The app draws the open tab only, so its maps of step 2 open unfolded, cleaned or not."""
    if not ALL_STEPS:
        return False
    C = ss.cleaned.get(tag)
    return bool(C) and os.path.exists(str(C.get("shp") or ""))


def map_box(key: str, folded: bool):
    """The expander of a map of step 2 (or of steps 4 and 5): open, or folded when `folded` (map_folded; a click opens
    it). It runs its content only while open: the caller draws the map when .open is True."""
    return st.expander("Map", expanded=not folded, key=f"map_box_{key}", icon=":material/map:", on_change="rerun")


def explorer_extras(shp: str):
    """Under a map: the table of the file's attributes and its first 1,000 records (compact expanders)."""
    if not shp or not os.path.exists(shp):
        return
    df = read_points(shp, mtime(shp))
    with st.expander(f"Attributes ({len(df.columns) - 2})", type="compact"):
        st.dataframe(attribute_table_of(shp, mtime(shp)), hide_index=True,
                     column_config={"points with a value": st.column_config.NumberColumn(format="%d")})
    with st.expander("First 1,000 records", type="compact"):
        st.dataframe(df.drop(columns=["lon", "lat"]).head(1000), hide_index=True)


def zip_shapefile(shp: str, zpath: str, stem: str | None = None) -> str:
    """The .shp / .shx / .dbf / .prj / .cpg of shp in one zip, renamed to `stem` when given."""
    base = os.path.splitext(shp)[0]
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for e in er.SHP_EXTS:
            if os.path.exists(base + e):
                z.write(base + e, (stem or os.path.basename(base)) + e)
    return zpath


def download(label, path, mime, key, primary=False, icon=":material/download:", help: str | None = None):
    if path and os.path.exists(path):
        with open(path, "rb") as fh:
            st.download_button(label, fh.read(), file_name=os.path.basename(path), mime=mime, key=key,
                               type="primary" if primary else "secondary", icon=icon, help=help)


# ------------------------------------------------------------------------------------------------ field boundary
def _outline_of(geom) -> list:
    """The rings of a (Multi)Polygon in WGS 84 as [[[lon, lat], ...], ...] (exteriors and holes)."""
    polys = list(getattr(geom, "geoms", [geom]))
    out = []
    for p in polys:
        if getattr(p, "geom_type", "") != "Polygon":
            continue
        for ring in [p.exterior, *p.interiors]:
            out.append([[round(float(x), 7), round(float(y), 7)] for x, y in ring.coords])
    return out


def load_boundary(tag: str, source, feature=None, folder: str | None = None) -> dict:
    """A boundary file for the extracted file `tag`: source ('upload', [UploadedFile]) or ('path', str), or the
    path of a boundary already loaded (a new choice of field). The uploads go to boundary/<tag>/ in the work folder
    (folder: another folder, the field files' field_files/boundary/). Returns {path, name, n_polygons, area_ac,
    needs_choice, fields, feature, is_plan, warnings, outline}; raises ValueError when the file is not a polygon file
    OCED can read."""
    kind, val = source
    if kind == "upload":
        low = [os.path.basename(f.name).lower() for f in val]
        dup = sorted({n for n in low if low.count(n) > 1})
        if dup:
            raise ValueError(f"two boundary files are named {dup[0]}: give one boundary (one shapefile set, or a zip)")
        d = folder or os.path.join(ss.workdir, "boundary", tag)
        if os.path.isdir(d):
            shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d, exist_ok=True)
        for f in val:
            with open(os.path.join(d, os.path.basename(f.name)), "wb") as fh:
                fh.write(f.getbuffer())
        names = [os.path.basename(f.name) for f in val]
        main = ([n for n in names if n.lower().endswith(".shp")] or
                [n for n in names if os.path.splitext(n)[1].lower() in er.AOI_EXTS])
        if not main:
            raise ValueError("no polygon file among the files given: a boundary is a .zip, a .shp (with its .shx, "
                             ".dbf and .prj), a .geojson, a .gpkg, a .kml or a .kmz")
        path = os.path.join(d, main[0])
    else:
        path = str(val).strip().strip('"')
        if not path or not os.path.exists(path):
            raise ValueError(f"not found on this computer: {path or '(empty)'}")
    P = er.read_plan(path, feature=er.feature_setting(feature))
    out = {"path": os.path.abspath(path), "name": os.path.basename(path), "n_polygons": int(P["n_polygons"]),
           "area_ac": float(P["area_ac"]), "needs_choice": bool(P.get("needs_choice")),
           "fields": list(P.get("fields") or []), "feature": er.feature_list(feature),
           "is_plan": bool(P.get("is_plan")), "warnings": list(P.get("warnings") or []), "outline": [],
           "fingerprint": boundary_fingerprint(path)}
    if not out["needs_choice"]:
        out["outline"] = _outline_of(er.plan_union_wgs84(P))
    return out


def boundary_fingerprint(path: str) -> str:
    """What a boundary file holds, as a short hash of its bytes (a shapefile: its .shp, .shx and .dbf): another file
    with the same name, or the same file edited on disk, is another boundary for the 'settings changed' check; the
    same file uploaded again is the same."""
    h = hashlib.sha1()
    base, ext = os.path.splitext(path)
    parts = [base + e for e in (".shp", ".shx", ".dbf")] if ext.lower() == ".shp" else [path]
    for p in parts:
        try:
            with open(p, "rb") as fh:
                h.update(fh.read())
        except OSError:
            h.update(b"-")
    return h.hexdigest()[:16]


def chosen_fields(B: dict) -> str:
    """'field Synthetic 1' / 'fields 1 and 2' of a boundary file of several fields, for the messages."""
    names = {int(f["index"]): (f.get("name") or f"polygon {f['index']}") for f in B.get("fields") or []}
    ch = [names.get(int(v), str(v)) for v in B.get("feature") or []]
    return ("field " if len(ch) == 1 else "fields ") + " + ".join(ch)


def boundary_of(tag: str) -> dict | None:
    """The boundary of a file of the work, when one is given and usable (a file of several fields needs its choice):
    1 none when the file is set to 'No boundary for this file' (field files' use 'none'); 2 the file's own (step 3,
    ss.boundary); 3 the field boundary of the work (step 1's field files) when it covers the file (at least
    er.AOI_PRESELECT_SHARE of its located readings inside it + er.AOI_BUFFER_M; of a file of several fields, the
    polygon holding most of them, or the polygons chosen for the file in step 3); else none. The dict carries source
    'own' or 'field'. Every caller (the clip and field of interest, the outlines, the replays, the action tree) goes
    through it; the cleaning's config [path, features, fingerprint] is the same whichever level it came from."""
    use = (ff().get("use") or {}).get(tag)
    if use == "none":
        return None
    B = ss.boundary.get(tag)
    if B:
        if B.get("needs_choice") or not os.path.exists(B["path"]):
            return None
        B.setdefault("source", "own")
        return B
    return field_boundary_status(tag)["B"]


# ---- the field files of the work (0.3.7): one field boundary and one management zone map, given in step 1 for every
# harvest file of the work (each file can still have its own boundary: step 3's boundary box; from 0.4.3 the zone map
# is given here only, and a file's own zone map kept by an earlier version's replay is still shown there)
FF_DIR = "field_files"


def ff() -> dict:
    """The field files of the work in the session: {boundary: load_boundary's dict of the whole file (uploads kept in
    <work>/field_files/boundary/) | None, zones: the zone record (replay_view: path, name, column, fingerprint,
    stamp; uploads in <work>/field_files/zones/) | None, found: [polygon files found in the input], use: {tag: 'own' |
    'none'} (absent: the field boundary), feature: {tag: [polygon indices]}}."""
    F = ss.get("field_files")
    if not isinstance(F, dict):
        F = {}
        ss["field_files"] = F
    F.setdefault("boundary", None)
    F.setdefault("zones", None)
    for k in ("found",):
        if not isinstance(F.get(k), list):
            F[k] = []
    for k in ("use", "feature"):
        if not isinstance(F.get(k), dict):
            F[k] = {}
    return F


def field_boundary() -> dict | None:
    """The work's field boundary (the whole file), when it is given and its file is there."""
    B = ff().get("boundary")
    return B if (isinstance(B, dict) and B.get("path") and os.path.exists(B["path"])) else None


def field_zone_map() -> dict | None:
    """The work's management zone map (step 1), the record replay_view takes as field_zone, or None."""
    Z = ff().get("zones")
    return Z if isinstance(Z, dict) and Z.get("path") else None


def set_field_zone_column(col: str):
    """A new class column for the work's zone map (chosen in a replay or in step 1)."""
    Z = field_zone_map()
    if Z:
        ff()["zones"] = dict(Z, column=col)
        save_current(quiet=True)


@st.cache_data(max_entries=32, show_spinner=False)
def boundary_shares(shp: str, mt: float, bpath: str, fingerprint: str) -> dict:
    """The share of the located readings of a point file that lie inside a boundary file + er.AOI_BUFFER_M: {'union':
    share inside the union of its polygons, 'fields': {polygon index (1-based): share}} (fields only for a file of
    several field boundaries), 'n': the located readings. Cached per file, its time, the boundary and its
    fingerprint."""
    import shapely
    df = read_points(shp, mt)
    lon = pd.to_numeric(df["lon"], errors="coerce").to_numpy(float)
    lat = pd.to_numeric(df["lat"], errors="coerce").to_numpy(float)
    ok = np.isfinite(lon) & np.isfinite(lat)
    lon, lat = lon[ok], lat[ok]
    out = {"union": 0.0, "fields": {}, "n": int(ok.sum())}
    if not len(lon):
        return out
    P = er.read_plan(bpath)
    if P.get("needs_choice"):
        G = P["gdf"].geometry
        if G.crs is None:
            G = G.set_crs("EPSG:4326")
        elif not G.crs.equals("EPSG:4326"):
            G = G.to_crs("EPSG:4326")
        for i, g in enumerate(G, start=1):
            poly = er.buffer_wgs84(g, er.AOI_BUFFER_M)
            shapely.prepare(poly)
            out["fields"][i] = float(shapely.contains_xy(poly, lon, lat).mean())
        out["union"] = max(out["fields"].values()) if out["fields"] else 0.0
    else:
        poly = er.buffer_wgs84(er.plan_union_wgs84(P), er.AOI_BUFFER_M)
        shapely.prepare(poly)
        out["union"] = float(shapely.contains_xy(poly, lon, lat).mean())
    return out


def _field_variant(FB: dict, feature: list) -> dict | None:
    """The field boundary file with the polygons `feature` chosen (load_boundary, kept per work in the session)."""
    cache = ss.setdefault("_ff_variants", {})
    k = (FB["path"], FB.get("fingerprint"), tuple(sorted(int(x) for x in feature)))
    if k not in cache:
        try:
            v = load_boundary("", ("path", FB["path"]), feature=list(k[2]))
            v["fields"] = v.get("fields") or FB.get("fields")
            cache[k] = v
        except ValueError:
            cache[k] = None
    return cache[k]


def field_boundary_status(tag: str) -> dict:
    """How the work's field boundary applies to a file: {FB (the field boundary or None), B (what the file uses:
    the field boundary, or the polygons of it chosen for the file, with source 'field'; None), share (of the file's
    located readings inside it + 50 m; of the best polygon), feature (the polygons used), why ('' used; 'none' the file
    is set to no boundary; 'cover' it does not cover the file; 'choice' polygons chosen: none; 'no_points')}."""
    FB = field_boundary()
    out = {"FB": FB, "B": None, "share": None, "feature": None, "why": ""}
    if not FB:
        return out
    if (ff().get("use") or {}).get(tag) == "none":
        out["why"] = "none"
        return out
    D = ss.datasets.get(tag) or {}
    shp = D.get("shp")
    if not shp or not os.path.exists(shp):
        out["why"] = "no_points"
        return out
    try:
        sh = boundary_shares(shp, mtime(shp), FB["path"], FB.get("fingerprint") or "")
    except Exception:                                    # noqa: BLE001 - a boundary that cannot be read: not used
        out["why"] = "cover"
        return out
    F = ff()
    if FB.get("needs_choice"):
        feats = F["feature"].get(tag)
        if feats is None:                                # chosen once: the polygon holding most of the readings
            best = max(sh["fields"].items(), key=lambda kv: kv[1]) if sh["fields"] else (None, 0.0)
            if best[0] is not None and best[1] >= er.AOI_PRESELECT_SHARE:
                feats = [int(best[0])]
                F["feature"][tag] = feats
        if not feats:
            out["share"] = max(sh["fields"].values()) if sh["fields"] else 0.0
            out["why"] = "choice" if feats == [] else "cover"
            return out
        out["share"] = max(sh["fields"].get(int(x), 0.0) for x in feats)
        V = _field_variant(FB, feats)
        if V is None:
            out["why"] = "cover"
            return out
        out["B"], out["feature"] = dict(V, source="field"), list(feats)
        return out
    out["share"] = sh["union"]
    if sh["union"] < er.AOI_PRESELECT_SHARE:
        out["why"] = "cover"
        return out
    out["B"] = dict(FB, source="field")
    return out


FF_SLOT_NAMES = {"boundary": "the field boundary", "zones": "the zone map"}   # the field files' slots, in messages


def field_files_held_and_path() -> list:
    """The slots of the field files panel holding a file waiting and a path typed (held_and_path): Open opens
    nothing while there is one (pending_field_files would have to guess). [] for none."""
    n = int(ss.get("ff_nonce") or 0)
    return [w for w, k in (("boundary", "b"), ("zones", "z"))
            if held_and_path(f"ff_up_{k}_{n}", ss.get(f"ff_path_{k}"))]


def pending_field_files() -> dict:
    """The files put in the field files panel before Open (its uploaders and paths, read before do_open forgets the
    work): {boundary: source | None, zones: source | None}."""
    n = int(ss.get("ff_nonce") or 0)
    out = {}
    for k, up_k, path_k in (("boundary", f"ff_up_b_{n}", "ff_path_b"), ("zones", f"ff_up_z_{n}", "ff_path_z")):
        up, pth = ss.get(up_k) or held_files(up_k), str(ss.get(path_k) or "").strip()
        out[k] = ("upload", list(up)) if up else (("path", pth) if pth else None)
    return out


def use_field_boundary(source) -> str | None:
    """The work's field boundary from a source ('upload' kept in <work>/field_files/boundary/, or 'path' read in
    place). Returns an error text or None; the polygons chosen per file are chosen again."""
    try:
        B = load_boundary("", source, folder=os.path.join(ss.workdir, FF_DIR, "boundary") if source[0] == "upload"
                          else None)
    except ValueError as e:
        return f"field boundary: {e}"
    F = ff()
    F["boundary"] = B
    F["feature"] = {}
    ss.pop("_ff_variants", None)
    return None


def use_field_zones(source) -> str | None:
    """The work's management zone map from a source (uploads kept in <work>/field_files/zones/). Error text or None."""
    Z, err = replay_view.zone_from_file(source, os.path.join(ss.workdir, FF_DIR, "zones"))
    if err:
        return f"management zone map: {err}"
    ff()["zones"] = Z
    return None


def take_field_files(pending: dict) -> list:
    """After a successful Open: the field files put in the panel before it applied to the new work, and the polygon
    files found in the input listed (never applied). Returns the messages (errors) to show."""
    msgs = []
    if pending.get("boundary"):
        e = use_field_boundary(pending["boundary"])
        if e:
            msgs.append(e)
    if pending.get("zones"):
        e = use_field_zones(pending["zones"])
        if e:
            msgs.append(e)
    try:
        ff()["found"] = er.polygon_layers(getattr(ss.cands, "roots", None) or [])
    except Exception:                                    # noqa: BLE001 - nothing found is said by nothing listed
        ff()["found"] = []
    ss.ff_nonce = int(ss.get("ff_nonce") or 0) + 1
    for k in ("ff_path_b", "ff_path_z"):
        ss.pop(k, None)
    drop_held("ff_up_")                                  # the uploads of the panel, used (or refused) with this Open
    return msgs


def _ff_remove(what: str):
    F = ff()
    F[what] = None
    if what == "boundary":
        F["feature"] = {}
        # the per-file choices about the field boundary go with it: 'No boundary for this file' and 'own' (a file's
        # own boundary stays in ss.boundary and keeps winning; without a field boundary there is nothing to opt out of)
        F["use"] = {}
        ss.pop("_ff_variants", None)
    ss[f"ff_change_{what[0]}"] = False
    save_current(quiet=True)


def _ff_change(what: str):
    ss[f"ff_change_{what[0]}"] = True


def _ff_keep(what: str):
    """'Keep the one given' of a slot of the field files panel: the file given stays, and what was chosen or typed
    in the slot after Change is given up (its held upload and its path), so that no later Open takes it."""
    w = what[0]
    ss[f"ff_change_{w}"] = False
    drop_held(f"ff_up_{w}_")
    ss.pop(f"ff_path_{w}", None)


def _ff_slot_input(what: str, label: str, types, has_work: bool):
    """The upload and the path of one slot of the field files panel; with a work, 'Use'."""
    n = int(ss.get("ff_nonce") or 0)
    w = what[0]
    up = held_uploader(label, f"ff_up_{w}_{n}", type=types,
                       help="A .zip (a shapefile), the .shp + .shx + .dbf + .prj of a shapefile, a .geojson, .gpkg, "
                            ".kml or .kmz. Chosen before the data is opened, it waits for Open, also while another "
                            "step is open.")
    with st.container(horizontal=True, vertical_alignment="bottom"):
        st.text_input("or a file on this computer", key=f"ff_path_{w}",
                      placeholder=r"C:\...\field boundary.zip" if what == "boundary" else r"C:\...\zones.shp")
        go = st.button("Use", type="primary", icon=":material/crop_free:" if what == "boundary" else ":material/layers:",
                       key=f"ff_use_{w}", disabled=not has_work,
                       help=None if has_work else "Given before the data is opened, it is used when the data opens.")
    if go:
        pth = str(ss.get(f"ff_path_{w}") or "").strip()
        if not up and not pth:
            st.toast("Upload a file or type its path first", icon=":material/info:")
            return
        if held_and_path(f"ff_up_{w}_{n}", pth):       # a file waiting and a path typed: neither is guessed
            st.toast(held_path_msg(FF_SLOT_NAMES[what], "Use"), icon=":material/warning:")
            return
        src = ("upload", list(up)) if up else ("path", pth)
        e = use_field_boundary(src) if what == "boundary" else use_field_zones(src)
        if e:
            st.error(e, icon=":material/error:")
            return
        ss.ff_nonce = n + 1
        ss.pop(f"ff_path_{w}", None)
        drop_held(f"ff_up_{w}_")
        ss[f"ff_change_{w}"] = False
        save_current(quiet=True)
        st.rerun()


def _ff_use_found(f: dict, what: str):
    e = (use_field_boundary(("path", f["path"])) if what == "boundary" else use_field_zones(("path", f["path"])))
    if e:
        ss["ff_msg"] = [e]
    else:
        save_current(quiet=True)


def field_files_panel():
    """Step 1, under the open row and always visible: the inputs 2 to 4 of the sequence (1 Yield data is the open row):
    2 the field boundary and 3 the management zone map of the work, for every harvest file of it (step 3's clip and
    field of interest, every replay); a file can have its own boundary in step 3. Before the data is opened, the files
    given here are used when it opens. 4 the plot boundary of the file on screen (plot_input_slot, 0.4.3: moved up
    from the foot of step 1 to sit with the other inputs)."""
    F = ff()
    has_work = bool(ss.get("workdir")) and (bool(ss.datasets) or ss.get("cands") is not None)
    with st.container(key="ff_box"):
        for m in ss.pop("ff_msg", None) or []:
            st.error(m, icon=":material/error:")
        c_b, c_z = st.columns(2, gap="medium")
        with c_b:
            with st.container(key="ff_slot_b"):
                seq_title(2, "Field boundary", "optional",
                          help="Every file of this work is clipped to it in step 3 (S1) and uses it as its field of "
                               "interest, when at least 20 % of its readings lie inside it (+ 50 m); of a file of "
                               "several field boundaries, each file takes the polygon holding most of its readings. "
                               "Nothing is clipped or cleaned here: the cleaning (step 3) applies it. A file can have "
                               "its own boundary (step 3).")
                FB = field_boundary()
                if F.get("boundary") and not FB:
                    st.warning(f"The field boundary {F['boundary'].get('name')} is no longer at "
                               f"{F['boundary'].get('path')}.", icon=":material/warning:")
                if FB and not ss.get("ff_change_b"):
                    st.success(f"{FB['name']} · " + (f"{len(FB.get('fields') or [])} fields in one file"
                                                     if FB.get("needs_choice") else f"{FB['n_polygons']} polygon(s)")
                               + f" · {FB['area_ac']:,.2f} ac", icon=":material/crop_free:")
                    if FB.get("is_plan"):
                        st.caption(":orange[Looks like a trial plan: S1 clips to the plots, not to the field.]")
                    with st.container(horizontal=True):
                        st.button("Change", key="ff_chg_b", icon=":material/edit:", on_click=_ff_change,
                                  args=("boundary",))
                        st.button("Remove", key="ff_rm_b", icon=":material/delete:", on_click=_ff_remove,
                                  args=("boundary",), help="Every file without its own boundary is then not clipped.")
                else:
                    _ff_slot_input("boundary", "Boundary file", BOUNDARY_TYPES, has_work)
                    if FB and st.button("Keep the one given", key="ff_keep_b", icon=":material/undo:"):
                        _ff_keep("boundary")
                        st.rerun()
        with c_z:
            with st.container(key="ff_slot_z"):
                seq_title(3, "Management zone map", "optional",
                          help="A zone map made elsewhere (polygons with a column that names the zones): every replay "
                               "of every file of this work (steps 2, 4 and 5) shows it, with the yield inside each "
                               "zone. It is given here only.")
                Z = replay_view.zone_record(field_zone_map())
                if Z and Z.get("missing"):
                    st.warning(f"The zone map {Z.get('name')} is no longer at {Z.get('path')}.",
                               icon=":material/warning:")
                if Z and not Z.get("missing") and not ss.get("ff_change_z"):
                    info = replay_view.zone_info(Z["path"], Z["fingerprint"], Z.get("column"))
                    if info.get("error"):
                        st.error(info["error"], icon=":material/error:")
                    else:
                        st.success(f"{Z['name']} · {len(info['labels'])} zone{'s' if len(info['labels']) != 1 else ''}"
                                   f": {', '.join(info['labels'][:8])}" + (", ..." if len(info["labels"]) > 8 else ""),
                                   icon=":material/layers:")
                        cols = [c["column"] for c in info["columns"]]
                        cur = info["column"]
                        lab = {c["column"]: f"{c['column']} · {c['n_classes']} zones" for c in info["columns"]}
                        pick = st.selectbox("Column that names the zones", cols,
                                            index=cols.index(cur) if cur in cols else 0, key=f"ff_zcol_{cur}",
                                            format_func=lambda c: lab.get(c, c))
                        if pick != cur:
                            set_field_zone_column(pick)
                            st.rerun()
                    with st.container(horizontal=True):
                        st.button("Change", key="ff_chg_z", icon=":material/edit:", on_click=_ff_change,
                                  args=("zones",))
                        st.button("Remove", key="ff_rm_z", icon=":material/delete:", on_click=_ff_remove,
                                  args=("zones",), help="The replays of every file without its own zone map then show "
                                                        "none.")
                else:
                    _ff_slot_input("zones", "Zone map file", replay_view.ZONE_TYPES, has_work)
                    if Z and st.button("Keep the one given", key="ff_keep_z", icon=":material/undo:"):
                        _ff_keep("zones")
                        st.rerun()
        found = [f for f in (F.get("found") or []) if os.path.exists(f.get("path") or "")]
        for i, f in enumerate(found):
            FB = field_boundary()
            ZB = field_zone_map()
            same_b = bool(FB) and os.path.normcase(FB["path"]) == os.path.normcase(f["path"])
            same_z = bool(ZB) and os.path.normcase(ZB["path"]) == os.path.normcase(f["path"])
            with st.container(horizontal=True, vertical_alignment="center"):
                st.caption(f":material/search: Found in the input: **{html.escape(f['name'])}** ("
                           + (f"{int(f.get('n_polygons') or 0):,} polygon(s)")
                           + (f", {float(f['area_ac']):,.2f} ac" if f.get("area_ac") else "")
                           + (", looks like a trial plan" if f.get("is_plan") else "")
                           + (", several fields" if f.get("needs_choice") else "") + ")",
                           help="A polygon file carried with the data. It is never used by itself: a polygon layer in "
                                "an input can be a trial plan, a prescription or a guidance area.")
                if "boundary" in (f.get("kinds") or []) and not same_b:
                    st.button("Use as the boundary", key=f"ff_found_b_{i}", icon=":material/crop_free:",
                              on_click=_ff_use_found, args=(f, "boundary"))
                if "zones" in (f.get("kinds") or []) and not same_z:
                    st.button("Use as the zone map", key=f"ff_found_z_{i}", icon=":material/layers:",
                              on_click=_ff_use_found, args=(f, "zones"))
        st.caption("Every file of this work uses them (step 3's clip and field of interest, every replay); a "
                   "file can have its own boundary in step 3."
                   + ("" if has_work else " Given before the data is opened, they are used when it opens."))
        plot_input_slot()


def plot_input_slot():
    """Step 1, input 4 of the sequence, right under the field boundary and the zone map: the plot boundary of the
    file on screen (plot_boundary_panel, unchanged: its keys, its messages, its file per harvest file). Before any data
    is opened, or for a file that has none (a planter or sprayer file, a file whose points are not at hand), one line
    says why."""
    DS = ss.datasets or {}
    with st.container(key="ff_slot_p"):
        seq_title(4, "Plot boundary", "small plots, optional",
                  help="The polygons of the plots or strips to measure inside the field, per harvest file. They do not "
                       "change the cleaning: step 5 (Plots) measures them after it.")
        if not DS:
            st.caption("Given per harvest file once its data is opened (1, Yield data).")
            return
        tag = ss.active if ss.active in DS else next(iter(DS))
        D = DS[tag]
        if not D.get("shp") or not os.path.exists(D["shp"]):
            st.caption(f"The points of {_md_text(tag)} are not at hand (said below): no plot boundary for it now.")
            return
        if not D.get("yield", True):
            st.caption(f"{_md_text(tag)} is not a yield file: the plot boundary is for harvest files.")
            return
        if len(DS) > 1:
            st.caption(f"For **{_md_text(tag)}**, the file on screen (the File picker above the steps changes it).")
        plot_boundary_panel(tag, D)


# ------------------------------------------------------------------------------------------------ grower's data
# the grower's weight is taken at the standard moisture (dry) until the user says it was weighed as delivered (wet);
# a work saved with a basis keeps its own
GROWER_BASIS_DEFAULT = "dry"


def grower_weight_format(unit: str | None) -> str:
    """The format of the grower's weight field: two decimals in every unit (lb, kg, bu, bu/ac), four in t (the
    engine writes a tonne weight with up to four decimals, er.ticket_value_text: '200.1234 t' shows and is kept as
    such)."""
    return "%.4f" if unit == "t" else "%.2f"


def grower_weight_step(unit: str | None) -> float:
    """The step of the grower's weight field: one unit of its last decimal (0.01; 0.0001 t), so that a weight with
    decimals is a valid value of the field. Its +/- buttons are hidden (app/brand.py, st-key-gw_w_): a step of a
    hundredth is of no use on a field's total, and the box gets their room for the number."""
    return 0.0001 if unit == "t" else 0.01


def grower_ticket(G: dict | None) -> dict | None:
    """The grower's total weight of a file as the engine's scale_ticket {value, unit, basis, moisture_pct, note,
    area_ac, use, test_weight_lb_bu, bushel_from}. use: 'validate' (the weight is compared and changes nothing in the
    clean file, not even a combine factor) or 'adjust'. test_weight_lb_bu: the grower's bushel weight. A weight in lb,
    kg or t is always compared as a mass, in the file's bushels, so the bushel weight changes no number there (it is
    reported); grower's bushels (bu, bu/ac) are converted through it only when the user says they are bushels of that
    weight (G['bushels'] == 'grower'), else they are compared as given (trade bushels). bushel_from: the bushel of the
    monitor's total, 'file' (its own wet mass / wet volume, the default) or 'declared'."""
    if not G or not G.get("weight"):
        return None
    wet = G.get("basis") == "wet"                       # no basis: dry, the default (GROWER_BASIS_DEFAULT)
    unit = G.get("unit") or "lb"
    tw = float(G["test_weight"]) if G.get("test_weight") else None
    if unit in ("bu", "bu/ac") and G.get("bushels") != "grower":
        tw = None                                        # trade bushels: compared as given
    return {"value": float(G["weight"]), "unit": unit, "basis": "wet" if wet else "dry",
            "moisture_pct": (float(G["moisture"]) if (wet and G.get("moisture") is not None) else None), "note": None,
            "area_ac": (float(G["area_ac"]) if (unit == "bu/ac" and G.get("area_ac")) else None),
            "use": "adjust" if G.get("use") == "adjust" else "validate", "test_weight_lb_bu": tw,
            "bushel_from": "declared" if G.get("bushel_from") == "declared" else "file"}


def import_record_of(tag: str) -> dict | None:
    """The record of the file's import as SMS (resolved settings, readings left out ...), or None."""
    IM = (ss.datasets.get(tag) or {}).get("sms_import")
    return IM if isinstance(IM, dict) and IM else None


def import_readings_of(tag: str) -> str | None:
    """Where the file of every reading of the file's import is (its record keeps the full path; a moved or copied work
    finds it under its own folder), for the cleaning to count the grain of the readings the import left out (the
    settings carry its file name only). None without an import record."""
    p = (import_record_of(tag) or {}).get("all_readings")
    return ew.resolve_moved(str(p), ss.workdir) if p else None


def import_min_yield(tag: str):
    """(minimum, True) when the file was imported as SMS: the S0 minimum of its cleaning is the import's own (None =
    no minimum); (None, False) without an import record (S0 then takes the minimum of step 3)."""
    RS = (import_record_of(tag) or {}).get("resolved")
    if isinstance(RS, dict) and "min_yield" in RS and RS["min_yield"] != si.AUTO:
        v = RS["min_yield"]
        return (None if v is None or float(v) <= 0 else float(v)), True
    return None, False


def file_config(tag: str, sset: dict) -> dict:
    """Everything one cleaning of `tag` depends on: the SMS 3-sigma settings (with the S0 minimum the cleaning really
    uses: the import's for a file imported as SMS), the boundary (path, chosen fields and what the file holds), the
    grower's data and the combine factor. Lists and plain values only, so that a config saved with the work compares
    equal after it is read back."""
    B = boundary_of(tag)
    G = ss.grower.get(tag) or {}
    S3 = dict(sset)
    is_y = ss.datasets.get(tag, {}).get("yield", True)
    mn, has_imp = import_min_yield(tag)
    if is_y and has_imp:
        S3["min_yield"] = mn
    if grower_ticket(G) or G.get("test_weight"):
        gr = {k: G.get(k) for k in ("weight", "unit", "basis", "moisture", "test_weight", "crop", "std_moisture", "use",
                                    "area_ac", "bushels", "bushel_from")}
    else:
        gr = {"crop": G.get("crop")} if G.get("crop") else None     # the crop alone reaches the engine too
    cfg = {"sms3sigma": S3,
           "boundary": [B["path"], [int(x) for x in (B.get("feature") or ())], B.get("fingerprint")] if B else None,
           "grower": gr, "combines": combine_settings(tag) if is_y else None}
    E = edits_of(tag) if is_y else None
    if E:                                 # readings removed / kept by hand: only a work that has them carries the key
        cfg["manual_edits"] = E.get("sha256") or E.get("error")
    return cfg


NOT_CONFIRMED = "not confirmed by the cleaning record"


def config_of_cleaning(t: str, C: dict, R: dict) -> dict:
    """The config a restored cleaning ran with, for the 'settings changed: clean again' check: the one saved with the
    work when it has one; else (works saved before it was kept) the config of the restored state, part by part, where
    the cleaning record (its JSON) confirms it, and a value that never equals the current state where it does not."""
    def with_passes(s3):
        """Harvest settings kept before the passes of Optimize Swath Widths had a control: the passes the cleaning's
        own record says it ran with (1 when it says none), so that such a work is not told to clean again."""
        if C.get("kind") == "a3" or not isinstance(s3, dict) or not s3 or "swath_passes" in s3:
            return s3
        return {**s3, "swath_passes": swath_passes_of(((R or {}).get("settings") or {}).get("sms3sigma"))}

    cfg = C.get("config")
    if isinstance(cfg, dict) and "sms3sigma" in cfg:
        b = cfg.get("boundary")
        if isinstance(b, (list, tuple)) and b:
            b = [b[0], [int(x) for x in (b[1] if len(b) > 1 and b[1] else [])], b[2] if len(b) > 2 else None]
        return {**cfg, "boundary": b, "sms3sigma": with_passes(cfg.get("sms3sigma"))}
    cur = file_config(t, with_passes(C.get("settings")) or sset_for(t))
    S = (R or {}).get("settings") or {}
    out = dict(cur)
    if C.get("kind") == "a3":
        rb = (R or {}).get("boundary") or {}
        b_file, b_feat = rb.get("file"), rb.get("feature")
        clip_on = bool((C.get("settings") or {}).get("clip", True))
    else:
        A = S.get("aoi") or {}
        b_file, b_feat = A.get("file"), A.get("feature")
        clip_on = bool((C.get("settings") or {}).get("clip", True))
    if clip_on:
        cb = cur.get("boundary")
        feats = sorted(int(x) for x in (b_feat if isinstance(b_feat, (list, tuple)) else
                                        ([b_feat] if b_feat not in (None, "") else [])))
        if bool(cb) != bool(b_file) or (cb and (os.path.basename(str(b_file)).lower() != os.path.basename(cb[0]).lower()
                                                or feats != sorted(cb[1]))):
            out["boundary"] = NOT_CONFIRMED
    if C.get("kind") != "a3":
        mn, has_imp = import_min_yield(t)
        imp = S.get("sms_import")
        used = ((imp.get("resolved") or {}).get("min_yield") if isinstance(imp, dict)
                else (S.get("sms3sigma") or {}).get("min_yield"))

        def nz(v):
            return 0.0 if v in (None, si.AUTO) else float(v)
        if has_imp and S and abs(nz(used) - nz(mn)) > 1e-9:
            out["sms3sigma"] = NOT_CONFIRMED            # an older cleaning: S0 ran with step 3's minimum, not the import's
        G = ss.grower.get(t) or {}
        T, Ts = grower_ticket(G), S.get("scale_ticket") or {}
        ok = (T is None) == (not Ts.get("value"))
        if ok and T is not None:
            ok = (all(abs(float(T[k] or 0) - float(Ts.get(k) or 0)) < 1e-6 for k in ("value", "moisture_pct", "area_ac"))
                  and str(T["unit"]) == str(Ts.get("unit") or "lb") and str(T["basis"]) == str(Ts.get("basis") or "wet")
                  and (G.get("use") == "adjust") == bool(C.get("adjusted")))
        if ok and T is not None:
            # this version passes the use and the grower's bushel weight in the ticket; an older record carried the
            # bushel weight as the settings' test weight and decided validate / adjust in the app: never the same
            ok = (str(Ts.get("use") or "") == T["use"]
                  and abs(float(T.get("test_weight_lb_bu") or 0) - float(Ts.get("test_weight_lb_bu") or 0)) < 1e-6
                  and str(Ts.get("bushel_from") or "file") == T["bushel_from"])
        if ok and G.get("crop"):
            ok = str(G["crop"]) == str(S.get("crop") or "")
        if not ok:
            out["grower"] = NOT_CONFIRMED
        M, CF = S.get("machines") or {}, combine_settings(t)
        okm = bool(M.get("harmonise")) == bool(CF["on"])
        if okm and CF["on"]:
            okm = (str(M.get("method") or "auto") == CF["method"] and str(M.get("reference") or "auto") == CF["reference"]
                   and abs(100 * float(M.get("max_factor") or 0.1) - CF["max_pct"]) < 1e-6
                   and bool(M.get("ticket_confirms", True)) == CF["ticket_confirms"])
        if not okm:
            out["combines"] = NOT_CONFIRMED
    return out


def settings_of(tag: str, sset: dict) -> dict:
    """The engine settings of one cleaning: the SMS 3-sigma sequence (sset); the field boundary as
    the field of interest (records more than the S1 edge tolerance outside it set aside before the cleaning, the clean
    file clipped to it, so the monitor total that the grower's weight is compared with is the field's); the grower's
    total weight with its use (validate / adjust) and the grower's bushel weight (grower_ticket), the crop and the
    standard moisture; the combine factor only when it is switched on."""
    clip = bool(sset.get("clip", True))
    S3 = {k: v for k, v in sset.items()}
    CF = combine_settings(tag)
    # the combine factor switched off: nothing else of its panel reaches the engine (a stale max factor cannot stop
    # the cleaning)
    S = {"method": "sms3sigma", "tag": tag, "sms3sigma": S3,
         "machines": ({"harmonise": True, "method": CF["method"], "reference": CF["reference"],
                       "max_factor": CF["max_pct"] / 100.0, "ticket_confirms": CF["ticket_confirms"]}
                      if CF["on"] else {"harmonise": False})}
    B = boundary_of(tag)
    if B is not None and clip:
        tol = S3.get("clip_tolerance_m")                   # the pre-step cuts at S1's tolerance (None: the default)
        S["aoi"] = {"file": B["path"],
                    "buffer_m": float(sms.DEFAULTS["clip_tolerance_m"] if tol is None else tol), "clip_output": True,
                    "feature": er.feature_setting(B.get("feature"))}
    G = ss.grower.get(tag) or {}
    T = grower_ticket(G)
    if T is not None:
        S["scale_ticket"] = T
    IM = import_record_of(tag)
    RS = (IM or {}).get("resolved") or {}
    mn, has_imp = import_min_yield(tag)
    if has_imp:
        # S0 takes the file's own import minimum (None = no minimum: the import kept every reading above 0), and the
        # cleaning record carries the import (the readings in the data, those left out and why, the settings)
        S3["min_yield"] = 0.0 if mn is None else mn
        S["sms_import"] = {k: v for k, v in IM.items() if k != "all_readings"}
        S["sms_import"]["all_readings"] = os.path.basename(str(IM.get("all_readings") or ""))
        S["sms_import"].setdefault("text", IM.get("settings"))       # the settings line the report prints
        # the report names the import as steps 3 and 6 do: the user's settings (also those a work of an earlier
        # version kept), an older OCED rule's import kept as saved
        D_ = ss.datasets.get(tag) or {}
        if import_mode(D_) == "custom":
            S["sms_import"]["mode"] = "custom"
        elif import_mode(D_) == "default" and default_of(D_).get("older"):
            S["sms_import"]["mode"] = "older"
            S["sms_import"]["older"] = list(default_of(D_)["older"])
            if default_of(D_).get("older_decode"):     # an older version's decode, not an older rule
                S["sms_import"]["older_decode"] = str(default_of(D_)["older_decode"])
                if yields_converted(IM):
                    # the import converted those readings' yields with its own product: the report names that
                    # product, its weight and moisture (the import's own line)
                    S["sms_import"]["older_decode_converted"] = True
                else:
                    # the weight and moisture its yields carry (the report names them, not 'product unknown')
                    S["sms_import"]["older_decode_values"] = older_decode_values(default_view(D_).get("report"))
    wm = yields_converted(IM)
    if wm and RS.get("test_weight_lb_bu"):
        S["test_weight_lb_bu"] = float(RS["test_weight_lb_bu"])     # the import's weight to volume
    if wm and RS.get("dry_moisture_pct") is not None:
        # the import's dry moisture and its shrink: the dry yield of the file was computed with them
        S["moisture"] = {"standard_pct": float(RS["dry_moisture_pct"]),
                         "shrink": "symmetric" if RS.get("expand_dry_moisture") else "one_sided"}
    # the grower's bushel weight travels in the ticket (grower_ticket): test_weight_lb_bu stays the import's weight
    # to volume, the bushel of the monitor's total
    if G.get("crop"):
        S["crop"] = G["crop"]
    if G.get("std_moisture") is not None and T is not None:
        S["moisture"] = {**(S.get("moisture") or {}), "standard_pct": float(G["std_moisture"])}
    # the engine's defaults for an SMS cleaning of an imported file, where nothing above set them (setdefault only)
    # (the import's weight and moisture only when the import computed the file's dry yield with them)
    S = er.sms_clean_defaults(S, S.get("sms_import") if wm else None) if hasattr(er, "sms_clean_defaults") else S
    EP = edits_path(tag)                  # readings removed / kept by hand in the replay: every cleaning applies them
    if EP and os.path.isfile(EP):
        S["manual_edits"] = EP
    return S


# ---- readings removed or kept by hand (engine/clean/manual_edits.py), marked in the replay of a cleaning (step 4)
EDITS_DIR = "edits"


def edits_path(tag: str) -> str | None:
    """The edits file of a file of the work: <work>/edits/<tag>/<tag>_manual_edits.json. While it is there, every
    cleaning of the file applies it (settings_of) and step 3 says so."""
    wd = ss.get("workdir")
    return os.path.join(wd, EDITS_DIR, tag, f"{tag}_manual_edits.json") if wd else None


def edits_of(tag: str) -> dict | None:
    """The edits file of tag, read and checked (me.read_edits); None without one; {'error', 'path'} when it cannot be
    used (the cleaning then stops with the engine's reason)."""
    p = edits_path(tag)
    if not p or not os.path.isfile(p):
        return None
    try:
        return me.read_edits(p)
    except (OSError, ValueError) as e:
        return {"error": str(e), "path": p}


def remove_edits(tag: str) -> bool:
    """'Remove all edits': the edits file is moved aside (<tag>_manual_edits_removed.json, the last one only), so the
    next cleaning of the file is the automatic one. True when there was one."""
    p = edits_path(tag)
    if not p or not os.path.isfile(p):
        return False
    os.replace(p, p[:-len(".json")] + "_removed.json")
    return True


def edits_bytes(tag: str) -> bytes | None:
    """The edits file of tag as it is on disk (its bytes), None without one: kept before the replay's marks are
    written, so that a cleaning that stops with them can put it back (restore_edits)."""
    p = edits_path(tag)
    if not p or not os.path.isfile(p):
        return None
    with open(p, "rb") as fh:
        return fh.read()


def files_stamp(paths) -> list:
    """[size, modification time (ns)] of the .shp and .dbf of each shapefile in paths (None: missing): whether the files
    of the cleaning shown are still the ones the replay's marks were made on."""
    out = []
    for p in paths:
        for e in (".shp", ".dbf"):
            f = os.path.splitext(p)[0] + e if p else None
            try:
                s_ = os.stat(f)
                out.append([s_.st_size, s_.st_mtime_ns])
            except (OSError, TypeError):
                out.append(None)
    return out


def restore_edits(tag: str, before: bytes | None) -> None:
    """The edits file of tag put back as it was before the replay's marks (edits_bytes: the same bytes, so its hash
    and the cleaning shown agree again; None: no edits file, the automatic cleaning)."""
    p = edits_path(tag)
    if not p:
        return
    if before is None:
        if os.path.isfile(p):
            os.remove(p)
        return
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as fh:
        fh.write(before)


def apply_marks(tag: str, K: dict, stage: str = "clean") -> dict:
    """The reading keys of the replay's marks (engine.replay.edit_keys) merged into the edits file of tag (one file
    for both replays: me.merge_marks keeps the edits of the readings that replay does not show, e.g. a removal made in
    step 2 outside the boundary) and written (me.write_edits; the engine's own writer), or, with no edit left, the
    edits removed (the automatic cleaning). stage: 'clean' (step 4) or 'import' (step 2). No cleaning here: the caller
    asks for one. Returns {path, n_remove, n_keep, refused, removed}."""
    p = edits_path(tag)
    if not p:
        raise ValueError("no work folder: the edits cannot be kept")
    E0 = edits_of(tag)
    E0 = None if (E0 or {}).get("error") else E0
    M = me.merge_marks(E0, K, K.get("seen") or (), stage)
    if not M["remove"] and not M["keep"]:
        return {"path": None, "n_remove": 0, "n_keep": 0, "refused": list(K.get("refused") or []),
                "removed": remove_edits(tag)}
    os.makedirs(os.path.dirname(p), exist_ok=True)
    where = ("the harvest replay of the imported readings (step 2)" if stage == "import" else
             "the harvest replay of the cleaning (step 4)")
    E = me.write_edits(p, remove=M["remove"], keep=M["keep"],
                       note=f"marked in {where}, {dt.datetime.now():%Y-%m-%d %H:%M}")
    return {"path": p, "n_remove": len(E.get("remove") or []), "n_keep": len(E.get("keep") or []),
            "refused": list(K.get("refused") or []), "removed": False, "sha256": E.get("sha256")}


@st.cache_data(max_entries=8, show_spinner=False)
def import_keys_of(shp: str, mt: float) -> list:
    """The reading keys of every reading of an import file (me.file_keys: the keys its cleaning gives them), cached
    by the file and its modification time."""
    return [str(k) for k in me.file_keys(shp)[0]]


def import_edits_of(tag: str) -> dict | None:
    """The edits file of a harvest file for the replay of its imported readings (step 2): the file read and checked,
    {} when there is none yet (the replay can still be edited), None when it cannot be used (no edit mode: step 4 says
    why)."""
    E = edits_of(tag)
    if E is None:
        return {}
    return None if E.get("error") else E


def import_edits_counts(tag: str, D: dict) -> dict:
    """{n_keys, removed (readings of the import in use removed by hand), not_found (keys of the remove list that name
    no reading of this import), kept_keys} of the edits file of tag."""
    E = edits_of(tag)
    if not E or E.get("error") or not D.get("shp") or not os.path.exists(D["shp"]):
        return {"n_keys": 0, "removed": 0, "not_found": 0, "kept_keys": 0}
    keys = import_keys_of(D["shp"], mtime(D["shp"]))
    rm = set(E.get("remove") or [])
    hit = sum(1 for k in keys if k in rm)
    return {"n_keys": len(rm), "removed": hit, "not_found": len(rm - set(keys)), "kept_keys": len(E.get("keep") or [])}


WITHOUT_DIR = "without_cleaning"


def edited_copy(tag: str, make: bool = True):
    """The import in use of tag without the readings removed by hand: <work>/edits/<tag>/<tag>_edited.shp, its records
    byte for byte the import's (yield_clean.write_points with the import's bytes; the GDAL route when they cannot be
    copied), with a sidecar <tag>_edited.json {made_from, edits, n, n_removed, n_not_found, way}; made again when the
    import or the edits change. None without removals (the import in use is the data). The import itself never
    changes: every cleaning reads it with the edits file (step SM). make=False: nothing is written; False when the
    copy would have to be made (none yet, or one of other data or other edits)."""
    D = ss.datasets.get(tag) or {}
    E = edits_of(tag)
    shp = D.get("shp")
    if not E or E.get("error") or not E.get("remove") or not shp or not os.path.exists(shp):
        return None
    base = os.path.join(ss.workdir, EDITS_DIR, tag, f"{tag}_edited")
    side = base + ".json"
    S = None
    if os.path.exists(side):
        try:
            with open(side, encoding="utf-8") as fh:
                S = json.load(fh)
        except (OSError, ValueError):
            S = None
    made_from = content_sig_of(shp) if (isinstance(S, dict) or make) else None
    if (isinstance(S, dict) and S.get("made_from") == made_from and S.get("edits") == E.get("sha256")
            and os.path.exists(base + ".shp") and os.path.exists(base + ".dbf")):
        return dict(S, shp=base + ".shp")
    if not make:
        return False
    import geopandas as gpd
    keys = import_keys_of(shp, mtime(shp))
    rm = set(E["remove"])
    drop = np.fromiter((k in rm for k in keys), bool, len(keys))
    g0 = gpd.read_file(shp)
    rows = np.flatnonzero(~drop)
    bc, why = yc.byte_copy_source(shp, g0)
    os.makedirs(os.path.dirname(base), exist_ok=True)
    way = yc.write_points(base + ".shp", shp, g0, rows, [], byte_copy=bc)
    S = {"made_from": made_from, "edits": E.get("sha256"), "n": int(len(rows)), "n_removed": int(drop.sum()),
         "n_not_found": int(len(rm - set(keys))), "way": way if bc is not None else f"geopandas ({why})",
         "source": os.path.basename(shp)}
    with open(side, "w", encoding="utf-8") as fh:
        json.dump(S, fh, indent=1)
    return dict(S, shp=base + ".shp")


# the DIFM writer's wording is a cleaning's: for the data used without cleaning it says 'the data in use'
_WITHOUT_WORDS = (("3-sigma only (the monitor's yield)", "Without cleaning (the monitor's yield)"),
                  ("the cleaning adjusted no yield", "no yield adjusted"),
                  ("the clean file", "the data in use"),
                  ("the monitor's dry yield as cleaned", "the monitor's dry yield of the data in use"),
                  ("as cleaned", "as in the data in use"))


def without_cleaning_words(text):
    """A line of the DIFM writer (a note, a warning, its line) said of the data in use, not of a cleaning."""
    if not isinstance(text, str):
        return text
    for a, b in _WITHOUT_WORDS:
        text = text.replace(a, b)
    return text


def without_cleaning_files(tag: str, make: bool = True) -> dict | None:
    """The files of a harvest file used without cleaning (step 2's 'Without cleaning'), in <work>/without_cleaning/:
    <tag>_edited.zip (the edited copy) or <tag>_in_use.zip (the import in use, no edits), and the same readings in the
    SMS export layout DIFM reads (engine/difm.py write_zip, <stem>_DIFM.zip; the fields the file does not hold filled
    from its import record only). Made again when the data or the edits change (a sidecar per file). Returns {data
    (path of the shapefile used), zip, difm (write_zip's result, or {error}), edited (edited_copy or None)}.
    make=False: nothing is written, no folder made; None when the files are not there for the data and the edits of
    now (step 2 then offers 'Prepare the files')."""
    D = ss.datasets.get(tag) or {}
    EC = edited_copy(tag, make=make)
    if EC is False:
        return None
    data = EC["shp"] if EC else D.get("shp")
    stem = f"{tag}_edited" if EC else f"{tag}_in_use"
    out = os.path.join(ss.workdir, WITHOUT_DIR)
    side = os.path.join(out, stem + ".json")
    S = None
    if os.path.exists(side):
        try:
            with open(side, encoding="utf-8") as fh:
                S = json.load(fh)
        except (OSError, ValueError):
            S = None
    zp, dz = os.path.join(out, stem + ".zip"), os.path.join(out, stem + "_DIFM.zip")
    sig = None
    if isinstance(S, dict) or make:
        sig = [content_sig_of(data), (edits_of(tag) or {}).get("sha256")]
        if isinstance(S, dict) and S.get("sig") == sig and os.path.exists(zp) and (
                os.path.exists(dz) or (S.get("difm") or {}).get("error")):
            return {"data": data, "zip": zp,
                    "difm": dict(S.get("difm") or {}, zip=dz if os.path.exists(dz) else None), "edited": EC}
    if not make:
        return None
    os.makedirs(out, exist_ok=True)
    other = f"{tag}_in_use" if EC else f"{tag}_edited"           # the other variant's files: no longer the data
    for f in (zp, dz) + tuple(os.path.join(out, other + e) for e in (".zip", "_DIFM.zip", ".json")):
        if os.path.exists(f):
            os.remove(f)
    zip_shapefile(data, zp, stem=stem)
    IM = import_record_of(tag)
    allr = import_readings_of(tag)
    try:
        W = ed.write_zip(data, dz, source=D.get("source"), columns=None, map_column=None, adjustment=None,
                         adjusted=False, basis=ed.import_basis({"settings": {"sms_import": IM}} if IM else None,
                                                               imported=allr))
        W = {k: W.get(k) for k in ("zip", "n", "warnings", "notes", "line", "yield")}
        W["notes"] = [without_cleaning_words(x) for x in (W.get("notes") or [])]
        W["warnings"] = [without_cleaning_words(x) for x in (W.get("warnings") or [])]
        W["line"] = without_cleaning_words(W.get("line"))
        W["error"] = None
    except Exception as e:                               # noqa: BLE001 - said in the block; the shapefile stands
        W = {"zip": None, "error": str(e) if isinstance(e, (ValueError, OSError)) else f"{type(e).__name__}: {e}",
             "warnings": [], "notes": []}
    with open(side, "w", encoding="utf-8") as fh:
        json.dump({"sig": sig, "difm": {k: v for k, v in W.items() if k != "zip"}}, fh, indent=1, default=str)
    return {"data": data, "zip": zp, "difm": W, "edited": EC}


def _on_import_edits(K: dict, tag: str):
    """The marks of the replay of the imported readings (step 2): merged into the edits file of the file (stage
    'import': removed or put back, never kept), nothing cleaned (a cleaning of the file then says 'clean again')."""
    W = apply_marks(tag, K, stage="import")
    ref = W["refused"]
    tail = ((f"; {len(ref):,} mark(s) not applied ({ref[0]['reason']})" if ref else "")
            + (". The cleaning of this file is not made again by this: clean it again in step 3."
               if has_cleaning(tag) else ""))
    ss["imp_edits_msg"] = ((f"Edits by hand: {W['n_remove']:,} reading(s) removed"
                            + (f" (and {W['n_keep']:,} kept by hand in step 4)" if W["n_keep"] else "")
                            if W["path"] else "No reading removed by hand: the readings as imported")
                           + (tail or "."))
    ss["imp_edits_tail"] = tail                      # said once, on the edits line, when the file keeps edits
    ss.setdefault("asis_make", {})[tag] = True       # edits made here: their files without cleaning follow them
    st.rerun()


def remove_import_edits(tag: str):
    """'Remove all edits' of step 2: the edits file set aside (both steps' edits: it is one file), nothing cleaned."""
    remove_edits(tag)
    ss.pop("imp_edits_tail", None)
    ss["imp_edits_msg"] = ("Every edit by hand of this file removed (steps 2 and 4)"
                           + (": clean it again in step 3 for the automatic cleaning." if has_cleaning(tag) else "."))


def without_cleaning_block(tag: str, D: dict, V1: dict, outline=None, maps=None):
    """Step 2, under the replay of the imported readings: the data used as it is (an export already clean, say),
    with the edits by hand of Play the harvest: the edits line, 'Remove all edits', the strip and the map of the edited
    data against SMS's default, and the downloads: the shapefile, the shapefile for DIFM and the edits file."""
    msg, tail = ss.pop("imp_edits_msg", None), ss.pop("imp_edits_tail", None)
    E = edits_of(tag)
    has_edits = bool(E and not E.get("error") and (E.get("remove") or E.get("keep")))
    if msg and not (has_edits and tail is not None):
        st.success(msg, icon=":material/edit:")      # (after Apply with edits kept: said on the edits line below)
    with st.container(key="use_as_is"):
        st.markdown("**Without cleaning** · the data in use, with your edits by hand",
                    help="For data that needs no cleaning (an export of a map already cleaned, say): remove readings by "
                         "hand in Play the harvest (Edit points) and download the data as it is. Every cleaning of this "
                         "file also removes them (step SM), with the same keys as the edits of step 4: one list of "
                         "edits by hand per file. The keys use the record id and the time of each reading: another "
                         "export of the same field can number its records again, so edits do not carry to another "
                         "export.")
        if E and E.get("error"):
            st.error(f"The edits by hand of this file cannot be used: {E['error']}", icon=":material/error:")
            return
        if has_edits:
            N = import_edits_counts(tag, D)
            line = (f"Edits by hand: {N['removed']:,} reading(s) removed (marked in Play the harvest)"
                    + (f"; {N['not_found']:,} removal(s) name no reading of this import (kept in the file)"
                       if N["not_found"] else "")
                    + (f"; {N['kept_keys']:,} reading(s) kept by hand in step 4" if N["kept_keys"] else "")
                    + (tail or "") + (" " if (tail or "").endswith(".") else ". ")
                    + "Every cleaning of this file removes them too (step SM).")
            with st.container(horizontal=True, vertical_alignment="center"):
                (st.success if msg and tail is not None else st.info)(line, icon=":material/edit:")
                st.button("Remove all edits", key="imp_edits_remove", icon=":material/undo:",
                          on_click=remove_import_edits, args=(tag,),
                          help="Every edit by hand of this file, steps 2 and 4 (one edits file): it is set aside. "
                               "Nothing is cleaned here; a cleaning of the file then says to clean it again.")
        make = bool((ss.get("asis_make") or {}).get(tag))
        try:
            WF = without_cleaning_files(tag, make=make)
        except Exception as e:                           # noqa: BLE001 - shown, never a crash of the page
            st.error(f"The files without cleaning could not be written: {type(e).__name__}: {e}",
                     icon=":material/error:")
            return
        if WF is None:
            # nothing written until asked: opening a work (an older one too) adds no file to it and costs no time
            st.button("Prepare the files without cleaning", key=f"asis_make_{file_key(tag)}",
                      icon=":material/folder_zip:", on_click=lambda: ss.setdefault("asis_make", {}).__setitem__(
                          tag, True),
                      help="Writes the data in use" + (" without the readings removed by hand" if has_edits else "")
                           + " as a shapefile, and the same readings in the layout DIFM reads, into the work folder "
                             "(without_cleaning/), for the downloads. Made again by itself after an edit by hand "
                             "here.")
            return
        EC = WF["edited"]
        if EC:
            if maps is not None:
                maps.title("Without cleaning · your edits by hand")
            badge_line("edits", f"{int(EC['n']):,} readings ({int(EC['n_removed']):,} removed by hand)",
                       "The import in use without the readings removed by hand ("
                       + ("byte for byte the import's records" if str(EC.get("way")).startswith("byte") else
                          str(EC.get("way"))) + ").")
            VE = dict(active_view(D), shp=EC["shp"])
            mk = f"edit_{key_of(EC['shp'])}"
            slot = st.container()
            mb = map_box(mk, False)
            with mb:
                if mb.open:
                    explorer(EC["shp"], key=mk, default="Yld_Vol_Dr" if "Yld_Vol_Dr" in read_points(
                        EC["shp"], mtime(EC["shp"])).columns else None, outline=outline, height=480, extras=False,
                        scale_of=V1.get("shp"), data="your edits (step 2)")
            with slot:
                data_strip(VE, "strip_ed", compare=V1, map_key=mk if mb.open else None)
        Wd = WF["difm"] or {}
        with st.container(horizontal=True):
            download("Shapefile without cleaning (.zip)", WF["zip"], "application/zip", key=f"dl_asis_{file_key(tag)}", primary=True,
                     icon=":material/cloud_download:",
                     help=("The import in use without the readings removed by hand." if EC else
                           "The import in use, as it is (no edit by hand)."))
            if Wd.get("zip"):
                download("For DIFM, without cleaning (.zip)", Wd["zip"], "application/zip", key=f"dl_asis_difm_{file_key(tag)}",
                         icon=":material/upload_file:",
                         help="The same readings in the layout of an SMS shapefile export, the layout DIFM reads "
                              "(Yld_Vol_Dr as the yield; swath and moisture mapped). Nothing cleaned.")
            ep = edits_path(tag)
            if E and ep and os.path.isfile(ep):
                download("Edits by hand (JSON)", ep, "application/json", key=f"dl_asis_ed_{file_key(tag)}",
                         icon=":material/data_object:",
                         help="The edits file of this file (oced-manual-edits, version 1): the command line takes it "
                              "with --manual-edits.")
        if Wd.get("error"):
            st.warning(f"For DIFM, without cleaning: not written ({Wd['error']}). The shapefile is not affected.",
                       icon=":material/warning:")
        for w in Wd.get("warnings") or []:
            st.warning(f"For DIFM, without cleaning: {w}.", icon=":material/warning:")


def edits_line(R: dict | None) -> str:
    """One line for a result made with edits by hand (the record's summary, engine/clean/manual_edits.py), '' without."""
    return me.summary_text(R) if isinstance(R, dict) and R.get("manual_edits") else ""


def dbf_drop_fields(dbf: str, names) -> list:
    """Remove the fields `names` from a dBase file in place, every other byte kept (the header, the other fields'
    descriptors and values, the deletion flags). Returns the names removed."""
    with open(dbf, "rb") as fh:
        b = fh.read()
    n_rec = int.from_bytes(b[4:8], "little")
    h_len = int.from_bytes(b[8:10], "little")
    r_len = int.from_bytes(b[10:12], "little")
    fields, off, pos = [], 1, 32
    while pos < h_len and b[pos] != 0x0D:
        d = b[pos:pos + 32]
        name = d[:11].split(b"\x00")[0].decode("latin-1")
        fields.append((name, d, off, d[16]))
        off += d[16]
        pos += 32
    drop = {str(n).upper() for n in names}
    keep = [f for f in fields if f[0].upper() not in drop]
    gone = [f[0] for f in fields if f[0].upper() in drop]
    if not gone:
        return []
    tail = b[pos:h_len]                                  # the 0x0D terminator and whatever followed it in the header
    new_h = 32 + 32 * len(keep) + len(tail)
    new_r = 1 + sum(f[3] for f in keep)
    head = bytearray(b[:32])
    head[8:10] = new_h.to_bytes(2, "little")
    head[10:12] = new_r.to_bytes(2, "little")
    out = bytearray(head) + b"".join(f[1] for f in keep) + tail
    for i in range(n_rec):
        r = b[h_len + i * r_len: h_len + (i + 1) * r_len]
        out += r[:1] + b"".join(r[f[2]:f[2] + f[3]] for f in keep)
    out += b[h_len + n_rec * r_len:]                     # the end-of-file marker, when present
    with open(dbf, "wb") as fh:
        fh.write(bytes(out))
    return gone


def data_crops(shp: str, strict: bool = False) -> tuple[str | None, str | None]:
    """(crop, note) of a point file: the crop its Crop column names, else its Product column (which may hold a
    variety, e.g. 'Variety X'), read over EVERY record. One known crop (sms_import.crop_key): its most frequent name.
    Several known crops: None and a note (one crop's weight, moisture and limits would convert the other's readings
    too). No known crop: the most frequent name, else None. strict: a file that cannot be read raises (OSError),
    never (None, None), which would say the file names no crop."""
    try:
        import pyogrio
        fields = list(pyogrio.read_info(shp)["fields"])
        cols = sorted([c for c in fields if c.lower() in ("crop", "product")], key=lambda c: c.lower() != "crop")
        first = None
        for c in cols:
            v = pyogrio.read_dataframe(shp, columns=[c], read_geometry=False)[c]
            v = v.astype(str).str.strip().replace({"": np.nan, "nan": np.nan, "None": np.nan}).dropna()
            if not len(v):
                continue
            vc = v.value_counts()
            first = first or str(vc.index[0])
            by = {}
            for name, n in vc.items():
                k = si.crop_key(name)
                if k:
                    by.setdefault(k, [0, str(name)])[0] += int(n)
            if len(by) == 1:
                return next(iter(by.values()))[1], None
            if len(by) > 1:
                parts = ", ".join(f"{k} ({n:,} readings)" for k, (n, _) in sorted(by.items(), key=lambda kv: -kv[1][0]))
                return None, (f"the {c} column of the file names more than one crop: {parts}. Nothing was converted "
                              "with one crop's weight to volume, dry moisture and limits: choose the product in the "
                              "import settings of the file (step 1), or open each crop as its own file")
        return first, None
    except Exception as e:
        if strict:
            raise OSError(f"{os.path.basename(str(shp))} could not be read ({_error_reason(e)})") from e
        return None, None


def data_crop(shp: str) -> str | None:
    """The crop a point file names (data_crops without the note)."""
    return data_crops(shp)[0]


def iso_crops() -> dict:
    """{crop: (lb/bu, dry moisture %)}: what SMS gives the crop of ISOXML task data (engine/formats/isoxml.py)."""
    try:
        from engine.formats import isoxml
        return dict(isoxml.ISO_SMS_CROPS)
    except Exception:                                    # the reader not loadable: the caption names no crop
        return {}


def import_fmt(source: dict | None = None, cand: dict | None = None) -> str | None:
    """The source format sms_import.resolve takes (engine.run.import_format): a decoded raw dataset's decoder
    (cnh_cn1, jd_jdl, jd_gs3_rcd, isoxml); 'jd_ops_center' for an Operations Center export (the Deere metadata's crop
    or monitor product, or collapsed from section elements); 'point_export' for any other point export (both are
    imported as SMS's generic import of a point file); None when neither says what the source is."""
    return er.import_format(source, cand)


def export_import_basis_of(path: str, cand: dict | None = None, strict: bool = False) -> dict:
    """What any import of a point export starts from (the 'basis' of its default import): {all_readings: the export
    (sections/<stem>_per_second.shp for one collapsed from section elements), crop, monitor (the crop definition an
    Operations Center export carries), fmt}. From the candidate when it is given (an export being opened), else read
    again from the export (its Deere metadata); the crop the file's Crop / Product column names when neither gives
    one, as import_as_sms does. strict: an export that cannot be read raises OSError (its crop not read is not a crop
    not known: export_basis_now)."""
    if cand is not None:
        crop, mon, fmt = cand.get("crop"), cand.get("monitor_product"), import_fmt(None, cand)
    else:
        crop, mon, fmt = _export_meta(path or "")
    if crop is None and mon is None and path and os.path.exists(path):
        try:
            crop = data_crops(path, strict=strict)[0]
        except Exception:                                # the crop stays unknown
            if strict:
                raise
            crop = None
    return {"all_readings": path, "crop": crop, "monitor": mon, "fmt": fmt}


def _export_meta(src: str) -> tuple:
    """(crop, monitor product, format) of the point export at src: an Operations Center export's crop from the
    '-Deere-Metadata.json' beside it (for a file collapsed from section elements, beside the export in the work's
    input/ folder) and format 'jd_ops_center'; (None, None, 'point_export') for any other export."""
    stem = os.path.splitext(os.path.basename(src))[0]
    sections = os.path.basename(os.path.dirname(src)).lower() == "sections" and stem.endswith("_per_second")
    orig = src
    if sections:                                         # engine.run.use_candidate: sections/<stem>_per_second.shp
        want = stem[:-len("_per_second")].lower() + ".shp"
        orig = next((os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(ss.workdir, "input")) for f in fs
                     if f.lower() == want), "")
    meta = (detect._deere_metadata(orig) if orig and os.path.isfile(orig) else None) or {}
    mon = (common.jd_monitor_product(meta.get("crop"), "CropName / CropId of the export's Deere-Metadata.json "
                                     "(Operations Center)", crop_id=meta.get("crop_id"))
           if (meta.get("crop") or meta.get("crop_id") is not None) else None)
    fmt = import_fmt(None, {"kind": "export", "monitor_product": mon, "crop": meta.get("crop"), "sections": sections})
    return meta.get("crop"), mon, fmt


IMPORT_KEYS_SHOWN = ("product", "test_weight_lb_bu", "dry_moisture_pct", "min_yield", "max_yield")
UNKNOWN_POINT_PRODUCT = ("The crop of this point export is not recognised: its yields are taken as the file gives them "
                         "(no dry yield computed again from the wet mass). SMS's generic import of a point file needs "
                         "a product, so this import cannot be SMS's: choose the product in step 1's import settings (switch off SMS's "
                         "default) and Apply.")


OWN_YIELDS_TEXT = ("The product of this point export is not known (its crop or product column names none, e.g. a "
                   "variety), so the file's own dry yields are used as it gives them. Choosing the product in the "
                   "import settings of this file converts them with its weight to volume and dry moisture (the dry "
                   "yield computed again from the wet mass).")


def unknown_point_product(IM) -> bool:
    """True for the import record of a point export whose crop OCED could not map to a product (no weight to volume
    or no dry moisture) and which does not carry its own dry yield and dry mass (own_point_yields): its yields stay
    as the file gives them, which SMS's generic import (it needs a product) never does: step 2 warns."""
    if not isinstance(IM, dict) or IM.get("family") != "point" or IM.get("own_yields"):
        return False
    RS = IM.get("resolved") or {}
    return RS.get("test_weight_lb_bu") is None or RS.get("dry_moisture_pct") is None


def own_point_yields(IM) -> bool:
    """True for the import record of a point export whose product is not known and which carries its own dry yield
    (bu/ac) and dry mass (SMS's exports do; one of John Deere data names the variety as its product): the file's own
    yields are used, said plainly in the import note and in step 1's import settings (OWN_YIELDS_TEXT), not warned in step 2."""
    if not isinstance(IM, dict) or IM.get("family") != "point" or not IM.get("own_yields"):
        return False
    RS = IM.get("resolved") or {}
    return RS.get("test_weight_lb_bu") is None or RS.get("dry_moisture_pct") is None


def older_import_rules(IM) -> bool:
    """True for an import record made by a version of OCED whose import rules were not this version's: recorded
    without 'sources' (the first published version) or with a revision below sms_import.IMPORT_REVISION (a point
    export cut at the product's yield volume limits, before point exports followed SMS's generic import)."""
    if not isinstance(IM, dict):
        return False
    try:
        rev = int(IM.get("revision") or 0)
    except (TypeError, ValueError):
        rev = 0
    return "sources" not in IM or rev < si.IMPORT_REVISION


def fresh_export_import(D: dict) -> dict | None:
    """For a point export whose import as SMS was recorded by an older version of OCED (older_import_rules), what
    opening it again gives: {"crop", "monitor", "fmt", "R": engine/sms_import.resolve, "own": the record keeps
    settings of the user's (a product chosen, a value labelled 'you', a flag, a delay or flow shift)}. The basis is
    always read from the export itself (export_basis_unrecorded: its Deere metadata, then its Crop / Product column;
    never the crop the record names: amendment A1.3), with a monitor product the record keeps. A record without
    'sources': today's default settings on that basis. A record with them: its settings under this version's rules
    (format 'point_export' for an export recorded with none), keeping what the user set (the values labelled 'you', a
    product chosen that is not the data's crop). None for any other file, or while the export cannot be read (its
    basis pending)."""
    IM = D.get("sms_import") if isinstance(D, dict) else None
    if not isinstance(IM, dict) or D.get("kind") != "export" or not older_import_rules(IM):
        return None
    try:
        # the data's crop read from the export (never the crop the record names: amendment A1.3); not known yet
        # while the export cannot be read: nothing to compare with
        B_ = export_basis_unrecorded(D, IM)
        if B_.get("pending"):
            return None
        crop, mon, fmt = B_["crop"], B_["monitor"], B_["fmt"] or si.POINT_EXPORT
        if "sources" not in IM:                          # a record of the first version: today's default settings
            return {"crop": crop, "monitor": mon, "fmt": fmt, "R": si.resolve(si.settings({}), crop, mon, fmt),
                    "own": False}
        RS, SRC = dict(IM.get("resolved") or {}), IM.get("sources") or {}
        S = {k: RS[k] for k in si.DEFAULTS if k in RS and k not in si.RESOLVED_KEYS and k != "product"}
        S.update({k: RS.get(k) for k in si.RESOLVED_KEYS if SRC.get(k) == si.SRC_YOU})
        S["on"] = True
        if S.get("manual_moisture_pct") is not None and not S.get("use_manual_moisture"):
            S["manual_moisture_pct"] = None              # the dry moisture, as the import resolves it again
        data_prod = si.crop_key(crop) or si.crop_key((mon or {}).get("crop") if isinstance(mon, dict) else None)
        if RS.get("product") and RS["product"] != data_prod:
            S["product"] = RS["product"]
        own = bool(S.get("product")) or any(SRC.get(k) == si.SRC_YOU for k in si.RESOLVED_KEYS) or any(
            RS.get(k) for k in FLAG_KEYS) or any(abs(float(RS.get(k) or 0.0)) > 1e-9 for k in DELAY_KEYS)
        return {"crop": crop, "monitor": mon, "fmt": fmt, "R": si.resolve(si.settings(S), crop, mon, fmt),
                "own": own}
    except Exception:                                    # nothing to compare with
        return None


def export_basis_now(D: dict, IM: dict | None) -> dict:
    """The basis of a point export saved without one (a work of an earlier version), read from the export itself as a
    fresh open reads it (its Deere metadata, then its Crop / Product column), never from the crop its record names:
    0.3.0 recorded no crop when step 1 had a product, and the product chosen as the crop when its file panel imported
    again a file whose record had none (amendment A1.3). Where 0.3.0 recorded the data's crop this gives the same
    value. A monitor product the record keeps is the data's (0.3.0 took it only from the export's Deere metadata):
    it stays when the metadata is no longer beside the export, with the recorded crop only when it is that crop. When
    the export cannot be read now (its folder away, or its files there but not readable), nothing is taken for the
    data's crop: the basis is marked 'pending' and read again once the readings are back (settle_basis).
    {all_readings (as recorded), crop, monitor, fmt[, pending]}."""
    IM = IM if isinstance(IM, dict) else {}
    allr = IM.get("all_readings") or D.get("shp")
    path = ew.resolve_moved(allr, ss.workdir) if allr else None
    mon_r = IM.get("monitor") if isinstance(IM.get("monitor"), dict) and IM.get("monitor") else None
    crop_r = (IM.get("crop") if (mon_r and IM.get("crop") and _crop(IM["crop"]) == _crop(mon_r.get("crop")))
              else None)                                 # the metadata's crop name, beside its crop definition
    def not_read(why=None):
        if mon_r:
            return {"all_readings": allr, "crop": crop_r, "monitor": mon_r, "fmt": IM.get("fmt") or si.POINT_EXPORT}
        # why: the reason a file that is there could not be read (none: its folder away)
        return {"all_readings": allr, "crop": None, "monitor": None, "fmt": IM.get("fmt") or si.POINT_EXPORT,
                "pending": True, **({"why": why} if why else {})}
    if not path or not os.path.exists(path):
        return not_read()
    part = path
    try:
        # a file there that cannot be read (held open by another program, a cloud folder offline, a network read
        # that fails) is not read: its crop is not taken as 'none' (amendment A1.3 R2)
        # (GDAL opens a shapefile whose .dbf it cannot open as one with no columns: each part is opened first)
        stem_ = os.path.splitext(path)[0]
        for part in (path, stem_ + ".dbf", stem_ + ".shx", stem_ + "-Deere-Metadata.json"):
            if os.path.isfile(part):
                with open(part, "rb") as fh_:
                    fh_.read(1)
        # a .dbf there whose header is not valid (shorter than its 33 bytes, or a header length beyond the file):
        # not read, never a file with no crop column (amendment A1.3 R2)
        dbf_ = stem_ + ".dbf"
        if os.path.isfile(dbf_):
            size_ = os.path.getsize(dbf_)
            with open(dbf_, "rb") as fh_:
                head_ = fh_.read(32)
            if size_ < 33 or int.from_bytes(head_[8:10], "little") > size_:
                return not_read(f"{os.path.basename(dbf_)} could not be read: its header is not valid (the file is "
                                "cut or damaged)")
        part = path
        B = export_import_basis_of(path, strict=True)
    except OSError as e:
        # (a reader that names the file in its error: the reason under it)
        return not_read(f"{os.path.basename(part)} could not be read: "
                        f"{_first_sentence(_error_reason(e.__cause__ or e))}")
    if B.get("monitor") is None and mon_r:               # the Deere metadata no longer beside the export
        B.update({"crop": crop_r, "monitor": mon_r, "fmt": IM.get("fmt") or B.get("fmt")})
    return {"all_readings": allr, "crop": B.get("crop"), "monitor": B.get("monitor"),
            "fmt": B.get("fmt") or si.POINT_EXPORT}


def _first_sentence(text: str) -> str:
    """The first sentence of a reader's message, with no full stop at its end ('DataSourceError: Unable to open x.shx
    or x.SHX. Set SHAPE_RESTORE_SHX ...': up to 'x.SHX'); a full stop inside a file name does not end it."""
    m = re.search(r"\.[;:]?\s+\S", str(text))
    return (str(text)[:m.start()] if m else str(text)).rstrip(" .")


def export_basis_unrecorded(D: dict, IM: dict) -> dict:
    """The basis of a point export whose import was recorded by an earlier version: the file's basis once it has one
    that was read, else read from the export now (export_basis_now; 'pending' when it cannot be read)."""
    B = import_basis(D)
    if B is None or B.get("pending"):
        return export_basis_now(D, IM)
    return {"all_readings": IM.get("all_readings") or D.get("shp"), "crop": B.get("crop"),
            "monitor": B.get("monitor"), "fmt": B.get("fmt")}


def import_values_line(R: dict) -> str:
    """'product unknown, - lb/bu, - %, 5-300 bu/ac' ('from 0 bu/ac, no maximum' ...): the values of a resolved import
    the old-import line compares."""
    def f(v, d):
        return "-" if v in (None, si.AUTO) else f"{float(v):,.{d}f}"
    mn, mx = R.get("min_yield"), R.get("max_yield")
    mn = None if mn == si.AUTO else mn
    lim = (f"{f(mn, 0)}-{f(mx, 0)} bu/ac" if mn is not None and mx is not None else
           f"from {f(mn, 0)} bu/ac, no maximum" if mn is not None else
           f"no minimum, up to {f(mx, 0)} bu/ac" if mx is not None else "no yield volume limits")
    return (f"product {R.get('product') or 'unknown'}, {f(R.get('test_weight_lb_bu'), 2)} lb/bu, "
            f"{f(R.get('dry_moisture_pct'), 1)} %, {lim}")


def import_differences(R: dict, F: dict, S_f: dict | None = None) -> list:
    """The product, weight to volume, dry moisture and yield volume limits in which the import R differs from F
    (what opening the export again gives), leaving out what the user set (S_f): a value labelled 'you', and the
    values another product chosen brings."""
    if (R.get("product") or None) != (F.get("product") or None) and (S_f or {}).get("product"):
        return []
    src = (R.get("sources") or {}) if S_f is not None else {}       # an old record's labels are not compared
    return [k for k in IMPORT_KEYS_SHOWN
            if not ((R.get(k) or None) == (F.get(k) or None) if k == "product" else
                    (_same_value(R.get(k), F.get(k)) or src.get(k) == si.SRC_YOU))]


def old_export_import(D: dict, FR: dict | None = None) -> str:
    """For a point export whose import as SMS was recorded by an older version of OCED (older_import_rules): '' when
    opening it again gives the same product, weight to volume, dry moisture and yield volume limits; else what the
    old import used and what this version uses ('product unknown, -, 5-300 bu/ac' ...) and how to import it again.
    FR: fresh_export_import(D) when known."""
    IM = D.get("sms_import") if isinstance(D, dict) else None
    if (not isinstance(IM, dict) or D.get("kind") != "export" or not D.get("yield", True)
            or not older_import_rules(IM) or not isinstance(IM.get("resolved"), dict)):
        return ""
    FR = FR or fresh_export_import(D)
    if FR is None or not import_differences(IM["resolved"], FR["R"]):
        return ""
    why = (" (this version imports a point export as SMS's generic import of a point file does: every reading kept, "
           "the product's weight to volume and dry moisture)" if "sources" in IM else "")
    # with settings of the user's (a product chosen, values typed) the line says what importing it again with them
    # gives, not what a fresh open does (a fresh open imports the data's crop: step 1 has no product)
    how = ("imported again with your settings under today's rule it is imported as SMS with" if FR.get("own") else
           "opened again it is imported as SMS with")
    return (f"imported by an older version of OCED ({import_values_line(IM['resolved'])}); {how} "
            f"{import_values_line(FR['R'])}{why}: import it again in step 1's import settings (switch off "
            "SMS's default and Apply; its cleaning is set aside) or open the export again (step 1) for the current "
            "import (a new cleaning keeps the old one)")


def _import_record(R: dict, rep: dict, src: str, monitor=None, fmt=None, crop=None) -> dict:
    """The record of one import as SMS the app keeps per file (and the cleaning receives): the resolved settings and
    where each value came from, the readings in the data and those left out (per reason and per combine), what was
    recomputed, the notes, whether a point export of an unknown product keeps its own dry yields (own_yields); plus
    what is needed to import it again (the file of all readings, the monitor's crop definition, the format, the crop)
    and the revision of the import rules (sms_import.IMPORT_REVISION)."""
    return {"resolved": {k: R.get(k) for k in si.DEFAULTS}, "settings": si.describe(R, rep),
            "sources": dict(R.get("sources") or {}), "defaults": dict(R.get("defaults") or {}),
            "sms_product": R.get("sms_product"), "family": R.get("family"), "sources_text": si.describe_sources(R),
            "monitor": dict(monitor) if isinstance(monitor, dict) else None, "fmt": fmt,
            "crop": None if crop is None else str(crop),
            "left_out": dict(rep["left_out"]),
            "left_out_by_group": {k: dict(v) for k, v in (rep.get("left_out_by_group") or {}).items()},
            "applied": dict(rep.get("applied") or {}), "n_all": int(rep["n_in"]), "n_in": int(rep["n_out"]),
            "all_readings": src, "changed": list(rep["changed"]), "notes": list(rep["notes"]),
            "warnings": list(rep.get("warnings") or []),
            "own_yields": bool(rep.get("own_yields")), "revision": si.IMPORT_REVISION}


def sources_line(IM: dict) -> str:
    """'weight to volume <x> lb/bu (from the file); dry moisture <y> % (from the file); min. yield volume 5.000
    bu/ac (SMS for John Deere files); ...': the values of an import and where each came from."""
    S, RS = IM.get("sources") or {}, IM.get("resolved") or {}
    out = []
    for k, lab, unit, d in (("test_weight_lb_bu", "weight to volume", "lb/bu", 2), ("dry_moisture_pct", "dry moisture",
                                                                                 "%", 2),
                            ("min_yield", "min. yield volume", "bu/ac", 3), ("max_yield", "max. yield volume", "bu/ac", 2)):
        v = RS.get(k)
        val = "none" if v in (None, si.AUTO) else f"{float(v):,.{d}f} {unit}"
        out.append(f"{lab} {val}" + (f" ({SOURCE_LABEL.get(S[k], S[k])})" if S.get(k) else ""))
    prod = IM.get("sms_product") if si.SRC_TABLE in S.values() else None
    return ("SMS product " + prod + ": " if prod else "") + "; ".join(out)


PRE_STEP_LABEL = {"header_up": "header up", "no_position": "no position", "stationary": "standing still",
                  "no_distance": "no distance moved (SMS points)", "position_outlier": "position outlier",
                  "no_moisture": "no moisture", "no_flow": "no grain flow", "no_grain": "no grain"}


def sms_summary_view(rep: dict | None, IM: dict | None):
    """(total, datasets table or None, how) of a card's SMS Summary (report['sms_summary']: the display's own area,
    wet weight and moisture per dataset). The dry volume and yield follow the file's import settings: wet weight /
    weight to volume x the shrink at the dataset's moisture (one-sided unless expand dry moisture), as the decoder
    computes them, so another weight or dry moisture applied in step 1 changes them too. Without an import
    (or without its weight and moisture) the volume is the decoder's and `how` says so."""
    SM = (rep or {}).get("sms_summary") or {}
    T0, rows = dict(SM.get("total") or {}), [dict(r) for r in (SM.get("datasets") or [])]
    RS = (IM or {}).get("resolved") or {}
    tw, dm = RS.get("test_weight_lb_bu"), RS.get("dry_moisture_pct")
    if IM and tw and dm is not None:
        mode = "symmetric" if RS.get("expand_dry_moisture") else "one_sided"

        def vol(r):
            if r.get("wet_lb") is None:
                return r.get("dry_bu")
            m = r.get("moisture_pct")
            return float(r["wet_lb"]) / float(tw) * float(common.shrink_factor(dm if m is None else m, dm, mode))
        how = (f"dry at {float(tw):.2f} lb/bu and {float(dm):.2f} % ({mode.replace('_', '-')} shrink), the import "
               "settings of this file")
        for r in rows:
            r["dry_bu"] = vol(r)
            r["bu_ac"] = r["dry_bu"] / r["area_ac"] if (r.get("dry_bu") is not None and r.get("area_ac")) else None
        if rows and all(r.get("dry_bu") is not None for r in rows):
            T0["dry_bu"] = float(sum(r["dry_bu"] for r in rows))
        elif T0.get("wet_lb") is not None:
            T0["dry_bu"] = vol(T0)
        T0["bu_ac"] = T0["dry_bu"] / T0["area_ac"] if (T0.get("dry_bu") is not None and T0.get("area_ac")) else None
    elif IM is None:
        how = "not imported as SMS: area, wet weight and moisture only"
        T0.pop("dry_bu", None)
        T0.pop("bu_ac", None)
        for r in rows:
            r.pop("dry_bu", None)
            r.pop("bu_ac", None)
    else:
        how = "dry with the decoder's weight to volume and dry moisture (the import kept the file's yields)"
    df = pd.DataFrame(rows).drop(columns=["unit"], errors="ignore") if rows else None
    return T0, df, how


def _fi_product_changed(TKi: str, monitor=None, fmt=None, crop=None):
    """A new product in the import settings of a file: the weight to volume and dry moisture SMS gives that product
    from this source (the file's crop definition for a John Deere file of that crop), and each yield volume limit
    only where the product changes it on this file's basis (crop: its data's crop; the product the field showed
    before against the new one, as Apply to all decides it for every file it reaches: amendment A1.3); a limit the
    product does not change keeps the value shown, typed or not. Every value written is the one the new product gives
    on this file's basis, the value the comparison uses: for 'unknown' (the product taken back) the values of the
    data's own product, so that Apply puts the file back on its SMS default, as it does every file Apply to all takes
    the product back from."""
    p = ss.get(f"fi_prod_{TKi}")
    was = ss.get(f"fi_prodwas_{TKi}")
    try:
        R = si.resolve(si.settings({"product": p}), None, monitor, fmt)
    except ValueError:
        return
    Bp = {"crop": crop, "monitor": monitor, "fmt": fmt}

    def value(k):
        v = _product_value(Bp, p, k)
        if v is not None and v != si.AUTO and not isinstance(v, (int, float)):
            v = R.get(k)                                 # (not resolved on this basis: the product's own value)
        return None if v in (None, si.AUTO) else float(v)
    ss[f"fi_tw_{TKi}"] = value("test_weight_lb_bu")
    ss[f"fi_dm_{TKi}"] = value("dry_moisture_pct")
    ss[f"fi_mm_{TKi}"] = ss[f"fi_dm_{TKi}"]
    for k, key in (("min_yield", f"fi_min_{TKi}"), ("max_yield", f"fi_max_{TKi}")):
        if key in ss and _same_value(_product_value(Bp, was, k), _product_value(Bp, p, k)):
            continue                                     # not changed by this product here: the value shown stays
        ss[key] = value(k)
    ss[f"fi_prodwas_{TKi}"] = p


def superseded_dir(tag: str) -> str:
    """superseded/<time>/: the files of a cleaning made obsolete, side by side (the names carry the tag), so that
    their paths are no longer than in clean/<tag>/ (the Windows path limit)."""
    return os.path.join(ss.workdir, "superseded", dt.datetime.now().strftime("%Y%m%d-%H%M%S"))


def _move_free(p: str, folder: str):
    """Moves p into folder, under a free name (name_2 ...) when one is there already."""
    os.makedirs(folder, exist_ok=True)
    shutil.move(p, detect._free_name(os.path.join(folder, os.path.basename(p))))


def drop_cleaning(tag: str) -> list:
    """A cleaning of `tag` that no longer applies (the file was imported or extracted again): out of the session, and
    its files out of the folders step 6 hands out: the files of clean/<tag>/ move to superseded/<time>/ and the clean
    shapefile set handed out (exactly its own names: <tag>_sms3s_clean.* / <tag>_3s_clean.* and the zip, the shapefiles
    for DIFM <tag>_sms3s_clean_DIFM.zip, <tag>_sms3s_clean_adjusted_DIFM.zip / <tag>_3s_clean_DIFM.zip, never another
    file whose tag starts with this one)
    to superseded/<time>/p/. Also when the session holds no cleaning (a folder left in that state). A file another
    program holds open stays, with a warning. Returns the warnings."""
    c = ss.cleaned.pop(tag, None)
    if not ss.get("workdir"):
        return []
    warn, moves = [], []
    cdir = os.path.join(ss.workdir, "clean_shapefiles")
    stems = {os.path.splitext(c["shp"])[0]} if (c and c.get("shp")) else set()
    stems |= {os.path.join(cdir, f"{tag}_sms3s_clean"), os.path.join(cdir, f"{tag}_3s_clean")}
    for st_ in stems:
        for e in tuple(er.SHP_EXTS) + (".zip", ed.ZIP_SUFFIX, ed.ADJUSTED_ZIP_SUFFIX):
            if os.path.exists(st_ + e):
                moves.append(st_ + e)
    if c and c.get("zip") and os.path.exists(c["zip"]) and c["zip"] not in moves:
        moves.append(c["zip"])
    cl = os.path.join(ss.workdir, "clean", tag)
    nat = os.path.join(ss.workdir, NATIVE_DIR, tag)
    if not moves and not os.path.isdir(cl) and not os.path.isdir(nat):
        return []
    dest = superseded_dir(tag)
    if os.path.isdir(nat):
        try:
            _move_free(nat, os.path.join(dest, NATIVE_DIR))
        except OSError as e:
            warn.append(f"{NATIVE_DIR}/{tag} could not be moved ({_error_reason(e)}): it holds the monitor-format "
                        "files of the previous import")
    for p in moves:
        try:
            _move_free(p, os.path.join(dest, "p"))
        except OSError as e:
            warn.append(f"{os.path.basename(p)} could not be moved out of clean_shapefiles ({_error_reason(e)}): "
                        "close it in the other program; it is the clean file of the previous import")
    if os.path.isdir(cl):
        for n in sorted(os.listdir(cl)):
            if n == LOCK_NAME:
                continue
            try:
                _move_free(os.path.join(cl, n), dest)
            except OSError as e:
                warn.append(f"clean/{tag}/{n} could not be moved ({_error_reason(e)}): it is of the previous import")
        try:
            if not os.listdir(cl):
                os.rmdir(cl)
        except OSError:
            pass
    if not ss.cleaned:
        all_clean_zip()                                   # no cleaning left: the zip of all of them goes too
    return warn


# ------------------------------------------------------------------------------------------------ the two imports
# Each harvest file keeps two imports (and step 2 reads a third for its Map 1, all_view: every reading, a view only):
# the DEFAULT import (what SMS's import gives the source with its
# Processing Settings untouched, written when the file is opened or extracted and never overwritten by step 1's import settings) and
# the ACTIVE import (D["shp"], D["n"], D["sms_import"], D["source"]: what the cleaning and every output read; the
# default until the user applies own settings in step 1). D["import_default"] = {shp, n, mtime, sms_import, source
# (raw files), basis {all_readings, crop, monitor, fmt}: what any import of the file starts from, error: SMS's
# default import failed (shp = the readings as they are), older: a saved import made under an older OCED rule (what
# differs)}; D["import_mode"] = "default" | "custom" (the user's settings) | "as_is" (no import as SMS: an export as
# written, a raw file as the monitor logged it, the readings as they are when SMS's import failed).
IMPORT_MODES = ("default", "custom", "as_is")
AS_LOGGED_DIR = "as_logged"      # <work>/as_logged/decoded/<tag>_decoded.*: a raw file decoded again as logged
DEFAULT_DECODE_DIR = "sms_default"   # <work>/sms_default/decoded/<tag>_decoded.*: a raw file an earlier version
#                                      decoded with a product, decoded again for SMS's default (decode_default)
CUSTOM_SUFFIX = "_imported_custom"               # the user's import of a file (step 1's import settings)
NEXT_SUFFIX = "_imported_next"                   # an import being written: swapped in once it is complete
DEFAULT_SUFFIX = "_imported_default"             # SMS's default import built again (a work of an earlier version)
NO_PRODUCT_TAIL = "; choose the product in step 1's import settings"
NO_PRODUCT_DECODE = ("crop not known on the card: decoded with SMS's values for data without a product ({:g} lb/bu, "
                     "{:g} %)" + NO_PRODUCT_TAIL)
DEFAULT_GONE_NOTE = "step 2 shows the import in use: its readings are no longer on disk"
FLAG_KEYS = ("expand_dry_moisture", "use_manual_swath", "use_manual_moisture")
DELAY_KEYS = ("start_delay_s", "stop_delay_s", "flow_shift_s")
CROP_SETTING_KEYS = ("product", "test_weight_lb_bu", "dry_moisture_pct")    # they belong to a crop


def import_mode(D: dict) -> str:
    """The mode of a file's active import: 'default', 'custom' or 'as_is' ('default' when not recorded)."""
    m = D.get("import_mode") if isinstance(D, dict) else None
    return m if m in IMPORT_MODES else "default"


def default_of(D: dict) -> dict:
    """The default-import block of a file ({} when it has none)."""
    DF = D.get("import_default") if isinstance(D, dict) else None
    return DF if isinstance(DF, dict) else {}


def import_basis(D: dict) -> dict | None:
    """What any import of a harvest file starts from ({all_readings, crop, monitor, fmt}), or None (a planter or
    sprayer file, a folder of an older version rebuilt from its files, an import that kept no record)."""
    B = default_of(D).get("basis")
    return B if isinstance(B, dict) and B.get("all_readings") else None


def default_view(D: dict) -> dict:
    """What step 2 shows of a file as SMS's default import (its Map 2 while the file is on it; the settings of the user
    are compared with it): its default import ({shp, n, sms_import, report, op, yield, area_ac, zip, source,
    error, older, is_default}); a file without a default block (or one not built yet) shows its active import
    (is_default False)."""
    DF = default_of(D)
    has = bool(DF.get("shp"))
    out = {k: D.get(k) for k in ("report", "op", "yield", "area_ac", "zip", "kind", "label", "import_min")}
    out.update({"shp": DF["shp"] if has else D.get("shp"),
                "n": DF.get("n") if has else D.get("n"),
                "sms_import": DF.get("sms_import") if has else D.get("sms_import"),
                "source": DF["source"] if (has and "source" in DF) else D.get("source"),
                "error": DF.get("error"), "older": DF.get("older"), "older_decode": DF.get("older_decode"),
                "raw_gone": DF.get("raw_gone"), "is_default": has})
    if has and isinstance(DF.get("report"), dict):      # decoded again for SMS's default (decode_default)
        out["report"] = DF["report"]
        out["area_ac"] = (DF["report"].get("totals") or {}).get("area_ac")
        out["zip"] = DF.get("zip") or out.get("zip")
    return out


def has_cleaning(tag: str) -> bool:
    """The file has a cleaning in this work."""
    return tag in ss.cleaned


def failed_in_use(D: dict) -> bool:
    """The file is on the readings its failed SMS import left (as they are), not on an import chosen in step 1 ('None:
    as the monitor logged it' gives a raw file another file; own settings are mode custom)."""
    DF = default_of(D)
    if not DF.get("error") or import_mode(D) != "as_is" or D.get("as_is_chosen"):
        return False
    a, b = D.get("shp"), DF.get("shp")
    return not a or not b or os.path.normcase(os.path.abspath(str(a))) == os.path.normcase(os.path.abspath(str(b)))


def default_resolved(B: dict) -> dict:
    """The settings of SMS's default import of a file (engine/sms_import.resolve with the settings untouched; a file
    whose tasks were read as one crop (extract one_crop) with that product, as the command line's --product)."""
    S = si.settings({"product": B["product"]} if (B or {}).get("product") else {})
    return si.resolve(S, (B or {}).get("crop"), (B or {}).get("monitor"), (B or {}).get("fmt"))


# ------------------------------------------------------------------------------------------------ every reading
# Step 2's Map 1 (0.4.4): every reading of a harvest file, for viewing only. The file is read as SMS's default import
# reads it (the same readings, weight to volume, dry moisture, labels) but with the min. yield volume at 0 and the
# max. yield volume at 10,000 bu/ac, so that no yield limit of the import leaves a reading out (a reading with no
# yield still has nothing to draw). Map 2 is the import in use, what the cleaning starts from: the cleaning never
# starts from this read. It is written under <work>/all_readings/<tag>_all_readings.* (the readings file itself when
# the read changes nothing), with <tag>_all_readings.json beside it saying what it was read from, so that a work
# opened again reads it once; nothing of it goes into the work's record (oced_work.json), the final files or DIFM,
# and a missing or stale one is made again from the readings.
ALL_MIN_YIELD = 0.0                  # bu/ac: no minimum of the import leaves a reading out
ALL_MAX_YIELD = 10000.0              # bu/ac: SMS's max. yield volume of John Deere files
ALL_DIR = "all_readings"
ALL_SUFFIX = "_all_readings"
ALL_REV = 1                          # the rule of this read: a change of it makes every Map 1 again
ALL_SOURCE = "every reading, step 2's Map 1"
ALL_LIMITS_TEXT = f"min. {ALL_MIN_YIELD:,.2f} bu/ac, max. {ALL_MAX_YIELD:,.2f} bu/ac"
# the readings of Map 1 that the import settings of Map 2 leave out: light blue (#009CDE, the small area's 'left out
# by the import'), outlined in navy (#00358E), over the colours of the attribute
ALL_LEFT_HEX = "#009CDE"
ALL_LEFT_FILL = [0, 156, 222, 235]
ALL_LEFT_LINE = [0, 53, 142, 255]
ALL_LEFT_NAME = "light blue"
ALL_LEFT_LABEL = "Left out by the import settings of Map 2"
ALL_SPINNER = "Reading every reading of the file for Map 1 ..."
ALL_LEFT_SPINNER = "Matching every reading of Map 1 with the import settings of Map 2 ..."
ALL_HELP = ("Every reading of the file, for viewing only: SMS's default import of it with the min. yield volume at "
            f"{ALL_MIN_YIELD:,.2f} bu/ac and the max. yield volume at {ALL_MAX_YIELD:,.2f} bu/ac, every other "
            "Processing Setting untouched (the same weight to volume and dry moisture). The cleaning starts from Map "
            "2, never from this map.")


def all_resolved(B: dict) -> dict:
    """The settings of Map 1's read of a file (SMS's default import, default_resolved, with the min. and max. yield
    volume at ALL_MIN_YIELD and ALL_MAX_YIELD), their source named ALL_SOURCE (not 'you')."""
    S = {"min_yield": ALL_MIN_YIELD, "max_yield": ALL_MAX_YIELD}
    if (B or {}).get("product"):
        S["product"] = B["product"]
    R = si.resolve(si.settings(S), (B or {}).get("crop"), (B or {}).get("monitor"), (B or {}).get("fmt"))
    R["sources"] = {**(R.get("sources") or {}), "min_yield": ALL_SOURCE, "max_yield": ALL_SOURCE}
    return R


def _file_ver(shp: str | None) -> list | None:
    """[mtime, size] of a shapefile's .shp and .dbf (None when one is missing): a file changed on disk is another
    file for Map 1's read."""
    out = []
    for e in (".shp", ".dbf"):
        p = os.path.splitext(str(shp or ""))[0] + e
        try:
            s_ = os.stat(p)
        except OSError:
            return None
        out += [round(float(s_.st_mtime), 3), int(s_.st_size)]
    return out


def _json_plain(o):
    """json.dump's default for an import record: numpy numbers as Python numbers, anything else as text."""
    return o.item() if hasattr(o, "item") else str(o)


def all_view(tag: str, D: dict) -> dict | None:
    """Step 2's Map 1 of a harvest file: every reading, in the form of default_view ({shp, n, sms_import, report, ...,
    is_all True}; older_decode and older of the default when its readings are an older version's decode, which this
    read shares). {"why": reason} when it cannot be made (no record of the import, its crop not read yet, SMS's import
    of the file failed, the readings gone, the read failed); None for a planter or sprayer file (nothing is imported).
    Read once per readings file and settings (the file and its .json under <work>/all_readings/; ss.all_views)."""
    if not D.get("yield", True):
        return None
    B = import_basis(D)
    if B is None:
        return {"why": "this file keeps no record of its import"}
    if B.get("pending"):
        return {"why": basis_pending_note(B)}
    if default_of(D).get("error"):
        return {"why": "SMS's import of this file failed"}
    src = ew.resolve_moved(B["all_readings"], ss.workdir)
    if not src or not os.path.exists(src):
        return {"why": "the readings it is read from are no longer on disk"}
    try:
        R = all_resolved(B)
    except Exception as e:                               # noqa: BLE001 - said, never a crash of the page
        return {"why": f"its settings could not be made ({_error_reason(e)})"}
    # what the read depends on, known without reading the file (this session's cache: no read on a rerun)
    rep_o = default_of(D).get("report") if isinstance(default_of(D).get("report"), dict) else D.get("report")
    opt = (rep_o or {}).get("options") if isinstance((rep_o or {}).get("options"), dict) else {}
    pre = json.dumps([ALL_REV, _norm_p(src), _file_ver(src), {k: R.get(k) for k in si.DEFAULTS}, R.get("family"),
                      D.get("kind"), B.get("crop"), B.get("monitor"), opt.get("crop")], sort_keys=True,
                     default=_json_plain)
    folder = os.path.join(ss.workdir, ALL_DIR)
    target = os.path.join(folder, f"{tag}{ALL_SUFFIX}.shp")
    side = os.path.splitext(target)[0] + ".json"
    cache = ss.setdefault("all_views", {})
    got = cache.get(tag)
    if isinstance(got, dict) and got.get("pre") == pre and got.get("why"):
        return {"why": got["why"]}                    # failed in this session for these readings: not tried again
    if not (isinstance(got, dict) and got.get("pre") == pre and got.get("ver") == _file_ver(got.get("shp"))):
        got = None
    if got is None:
        try:
            labels = crop_labels(D, B, R, src=src)       # (a point export's own labels: read from the file)
            keep = label_keep(D, R)
        except Exception as e:                           # noqa: BLE001 - said, never a crash of the page
            return {"why": f"its labels could not be read ({_error_reason(e)})"}
        key = json.dumps([pre, labels, keep], sort_keys=True, default=_json_plain)
        try:
            with open(side, encoding="utf-8") as fh:
                J = json.load(fh)
            if isinstance(J, dict) and J.get("key") == key and J.get("ver") and J.get("ver") == _file_ver(J.get("shp")):
                got = J
        except (OSError, ValueError):
            pass
    if got is None:
        try:
            os.makedirs(folder, exist_ok=True)
            nxt = os.path.join(folder, f"{tag}{ALL_SUFFIX}_next.shp")
            _remove_files(_parts(os.path.splitext(nxt)[0]))
            try:
                with st.spinner(ALL_SPINNER):            # once per file (then its record): a large file takes a while
                    rep = si.apply(src, nxt, R, labels=labels, keep_crop=keep)
            except Exception:
                _remove_files(_parts(os.path.splitext(nxt)[0]))
                raise
            if _norm_p(rep["path"]) == _norm_p(src):
                shp = src                                # nothing changed, nothing left out: the readings file
                _remove_files(_parts(os.path.splitext(target)[0]))
            else:
                shp, _w = _swap_in(nxt, target)          # (held open: the complete _next file is used)
            rec = _import_record(R, rep, src, B.get("monitor"), B.get("fmt"), B.get("crop"))
            got = {"key": key, "pre": pre, "shp": shp, "n": int(rep["n_out"]), "sms_import": rec,
                   "ver": _file_ver(shp)}
            try:
                with open(side, "w", encoding="utf-8") as fh:
                    json.dump(got, fh, default=_json_plain)
            except OSError:                              # (read again in the next session)
                pass
        except Exception as e:                           # noqa: BLE001 - said under step 2's map, never a crash
            cache[tag] = {"pre": pre, "why": f"the readings could not be read with these limits ({_error_reason(e)})"}
            return {"why": cache[tag]["why"]}
    cache[tag] = got
    V0 = default_view(D)
    V = {k: V0.get(k) for k in ("report", "op", "yield", "area_ac", "zip", "source", "kind", "label")}
    V.update({"shp": got["shp"], "n": int(got["n"]), "sms_import": copy.deepcopy(got["sms_import"]),
              "import_min": None, "error": None, "is_default": False, "is_all": True,
              "older_decode": V0.get("older_decode"), "older": V0.get("older") if V0.get("older_decode") else None,
              "raw_gone": V0.get("raw_gone")})
    return V


def all_badge(VA: dict, D: dict) -> tuple:
    """(kind, text, help) of Map 1's import line: SMS's default badge (or the Older rule of readings an older version
    decoded, with the default's help) and the default's values, then 'every reading' with Map 1's limits (two
    decimals)."""
    RS = (VA.get("sms_import") or {}).get("resolved") or {}
    tail = f" · every reading ({ALL_LIMITS_TEXT})"
    if VA.get("older_decode"):
        return "older", older_decode_text(VA, RS).rsplit(" · ", 1)[0] + tail, older_decode_help(D, VA)
    txt, hlp = import_values_text(RS).rsplit(" · ", 1)[0] + tail, ALL_HELP
    dec = decoding_not_sms(VA.get("source"), VA.get("report"))
    if dec:
        txt += " · decoded with: " + ", ".join(dec)
        hlp += " This decoding option is not SMS's: Decoding options, step 1."
    return "default", txt, hlp


@st.cache_data(max_entries=8, show_spinner=ALL_LEFT_SPINNER)
def _all_left_cached(src: str, ver, r_all: str, r_use: str) -> dict:
    """The readings of Map 1 that the import R_use leaves out (sms_import.all_import_values with Map 1's settings and
    with R_use on the same readings file, read only): {mask (over Map 1's readings, in its order), by {left-out step:
    n}, extra (readings R_use keeps that Map 1 has not), n1, n2}."""
    a = si.all_import_values(src, json.loads(r_all))["step"].to_numpy(dtype=object)
    b = si.all_import_values(src, json.loads(r_use))["step"].to_numpy(dtype=object)
    in1, in2 = a == "", b == ""
    left = in1 & ~in2
    by = pd.Series(b[left]).value_counts().to_dict() if left.any() else {}
    return {"mask": left[in1], "by": {str(k): int(v) for k, v in by.items()}, "extra": int((~in1 & in2).sum()),
            "n1": int(in1.sum()), "n2": int(in2.sum())}


def all_left(VA: dict, D: dict) -> dict:
    """What the import settings of Map 2 (the import in use, D) leave out of Map 1 (VA): {known, n, by {left-out step:
    n}, extra, mask (over Map 1's readings) or None, why}. Known when the import in use is made from the same readings
    as Map 1 and matches them reading for reading (its count), or when it is that readings file itself."""
    IMa, IM2 = VA.get("sms_import") or {}, D.get("sms_import") or {}
    src = IMa.get("all_readings")
    n2 = D.get("n") if D.get("n") is not None else _point_count(D.get("shp"))
    out = {"known": False, "n": 0, "by": {}, "extra": 0, "mask": None, "why": ""}
    RS2 = IM2.get("resolved")
    if not isinstance(RS2, dict) or not RS2:
        if _norm_p(D.get("shp")) == _norm_p(src):        # the readings file as it is: Map 1 is all in it
            out.update(known=True, extra=max(int(n2 or 0) - int(VA.get("n") or 0), 0))
            return out
        out["why"] = "Map 2 is not imported as SMS from these readings, so they are not matched one for one"
        return out
    src2 = ew.resolve_moved(IM2["all_readings"], ss.workdir) if IM2.get("all_readings") else None
    if _norm_p(src2) != _norm_p(src):
        out["why"] = "Map 2 is imported from other readings of this file, so they are not matched one for one"
        return out
    R_all = dict(IMa.get("resolved") or {}, family=IMa.get("family"), sources=IMa.get("sources") or {})
    R_use = dict(RS2, family=IM2.get("family"), sources=IM2.get("sources") or {})
    try:
        L = _all_left_cached(str(src), _file_ver(src), json.dumps(R_all, sort_keys=True, default=_json_plain),
                             json.dumps(R_use, sort_keys=True, default=_json_plain))
    except Exception as e:                               # noqa: BLE001 - said under the map
        out["why"] = f"the readings could not be read again ({_error_reason(e)})"
        return out
    n1 = VA.get("n")
    if (n1 is None or L["n1"] != int(n1)) or (n2 is not None and L["n2"] != int(n2)):
        out["why"] = "Map 2 does not match these readings one for one (the readings or the import changed since)"
        return out
    out.update(known=True, n=int(L["mask"].sum()), by=dict(L["by"]), extra=int(L["extra"]), mask=L["mask"])
    return out


def _min_num(v) -> str:
    """A min. yield volume's number: two decimals, more (up to six) when two would hide its value; 'none' for none."""
    if v is None or v == si.AUTO:
        return "none"
    x, d = float(v), 2
    while d < 6 and abs(x - round(x, d)) > 1e-9:
        d += 1
    return f"{x:,.{d}f}"


def _min_text(v) -> str:
    """A min. yield volume with its unit: two decimals, more (up to six) when two would hide its value."""
    n = _min_num(v)
    return n if n == "none" else f"{n} bu/ac"


def left_reason_text(step: str, RS: dict) -> str:
    """A left-out step of the import (sms_import's names) with the value of the import that took it: 'below the min.
    yield volume of 5.00 bu/ac', 'in the start delay of 2.00 s' ..."""
    RS = RS or {}
    if step == "below the min. yield volume":
        return f"below the min. yield volume of {_min_text(RS.get('min_yield'))}"
    if step == "above the max. yield volume":
        return f"above the max. yield volume of {_fmt_setting(RS.get('max_yield'), 2, 'bu/ac')}"
    if step in ("start delay", "stop delay"):
        return f"in the {step} of {_fmt_setting(RS.get(step.split()[0] + '_delay_s'), 2, 's')}"
    if step == "no yield":
        return "with no yield"
    return str(step)


def all_left_caption(L: dict, RS2: dict) -> str:
    """The line under Map 1: how many of its readings the import settings of Map 2 leave out and why (their colour on
    the map), the readings of Map 2 that Map 1 has not (beyond its limits), or why they cannot be told."""
    if not L.get("known"):
        return f"The readings the import settings of Map 2 leave out cannot be shown on this map: {L.get('why')}."
    if L["n"]:
        parts = [f"{int(v):,} {left_reason_text(k, RS2)}" for k, v in sorted(L["by"].items(), key=lambda kv: -kv[1])]
        txt = (f"{int(L['n']):,} {'reading' if int(L['n']) == 1 else 'readings'} left out by the import settings of "
               f"Map 2 ({'; '.join(parts)}), drawn in {ALL_LEFT_NAME} ({ALL_LEFT_HEX}) on this map.")
    else:
        txt = "0 readings left out by the import settings of Map 2: every reading of this map is in Map 2."
    if L.get("extra"):
        x = int(L["extra"])
        txt += (f" {x:,} {'reading' if x == 1 else 'readings'} of Map 2 {'lies' if x == 1 else 'lie'} outside "
                f"{ALL_MIN_YIELD:,.2f}-{ALL_MAX_YIELD:,.2f} bu/ac (or {'has' if x == 1 else 'have'} no yield) and "
                f"{'is' if x == 1 else 'are'} not on this map.")
    return txt


def settings_in_use_text(RS: dict) -> str:
    """'Import settings in use: product wheat · weight to volume 60.00 lb/bu · ...': every import setting of a
    resolved import, two decimals and its unit (the min. yield volume with more when two would hide it)."""
    parts = [f"product {RS.get('product') or 'not known'}",
             f"weight to volume {_fmt_setting(RS.get('test_weight_lb_bu'), 2, 'lb/bu')}",
             f"dry moisture {_fmt_setting(RS.get('dry_moisture_pct'), 2, '%')}",
             f"expand dry moisture {'on' if RS.get('expand_dry_moisture') else 'off'}",
             "manual swath " + (f"on ({_fmt_setting(RS.get('manual_swath_ft'), 2, 'ft')})" if RS.get("use_manual_swath")
                                else "off"),
             "manual moisture " + (f"on ({_fmt_setting(RS.get('manual_moisture_pct'), 2, '%')})"
                                   if RS.get("use_manual_moisture") else "off"),
             f"min. yield volume {_min_text(RS.get('min_yield'))}",
             f"max. yield volume {_fmt_setting(RS.get('max_yield'), 2, 'bu/ac')}",
             f"start delay {_fmt_setting(RS.get('start_delay_s') or 0.0, 2, 's')}",
             f"stop delay {_fmt_setting(RS.get('stop_delay_s') or 0.0, 2, 's')}",
             f"flow shift {_fmt_setting(RS.get('flow_shift_s') or 0.0, 2, 's')}"]
    return "Import settings in use: " + " · ".join(parts)


def _fmt_setting(v, d, unit: str | None = None) -> str:
    if d == "flag":
        return "on" if v else "off"
    if d == "product":
        return str(v) if v else "unknown"
    if v is None or v == si.AUTO:
        return "none"
    return f"{float(v):,.{d}f}" + (f" {unit}" if unit else "")


# the unit of each import setting, for import_changes(..., units=True) (step 2's list under the map of your settings)
SETTING_UNITS = {"test_weight_lb_bu": "lb/bu", "dry_moisture_pct": "%", "min_yield": "bu/ac", "max_yield": "bu/ac",
                 "start_delay_s": "s", "stop_delay_s": "s", "flow_shift_s": "s"}


def import_changes(R_from: dict | None, R_to: dict | None, keys=None, units: bool = False) -> list:
    """['Max. yield volume 300.00 → 150.00', 'Manual swath off → on (30.00 ft)', ...]: the import settings in which
    R_to differs from R_from, in the order of the import settings' fields ('none' for no value, flags 'on' / 'off'). keys: only
    these settings (e.g. IMPORT_KEYS_SHOWN). units: each value with its unit ('300.00 bu/ac → 150.00 bu/ac'; 0.4.3,
    the list under step 2's map of your settings)."""
    a, b = R_from or {}, R_to or {}
    out = []

    def want(k):
        return keys is None or k in keys

    def u(k):
        return SETTING_UNITS.get(k) if units else None
    for k, lab, d in (("product", "Product", "product"), ("test_weight_lb_bu", "Weight to volume", 2),
                      ("dry_moisture_pct", "Dry moisture", 2), ("expand_dry_moisture", "Expand dry moisture", "flag")):
        if want(k) and not (((a.get(k) or None) == (b.get(k) or None)) if d == "product" else
                            (bool(a.get(k)) == bool(b.get(k))) if d == "flag" else _same_value(a.get(k), b.get(k))):
            out.append(f"{lab} {_fmt_setting(a.get(k), d, u(k))} → {_fmt_setting(b.get(k), d, u(k))}")
    for flag, k, lab, unit in (("use_manual_swath", "manual_swath_ft", "Manual swath", "ft"),
                               ("use_manual_moisture", "manual_moisture_pct", "Manual moisture", "%")):
        if not want(flag):
            continue
        fa, fb = bool(a.get(flag)), bool(b.get(flag))
        if fa != fb:
            out.append(f"{lab} {'on' if fa else 'off'} → {'on' if fb else 'off'}"
                       + (f" ({_fmt_setting(b.get(k), 2)} {unit})" if fb and b.get(k) is not None else ""))
        elif fa and not _same_value(a.get(k), b.get(k)):
            out.append(f"{lab} {_fmt_setting(a.get(k), 2, unit)} → {_fmt_setting(b.get(k), 2, unit)}" if units else
                       f"{lab} {_fmt_setting(a.get(k), 2)} → {_fmt_setting(b.get(k), 2)} {unit}")
    # the min. yield volume: three decimals as SMS's import shows it, two in step 2's list with units (0.4.3); a change
    # that two decimals would hide (0.000 → 0.004 reads 0.00 → 0.00) gets more on that line, up to six
    for k, lab, d in (("min_yield", "Min. yield volume", 2 if units else 3), ("max_yield", "Max. yield volume", 2),
                      ("start_delay_s", "Start delay", 2), ("stop_delay_s", "Stop delay", 2),
                      ("flow_shift_s", "Flow shift", 2)):
        if want(k) and not _same_value(a.get(k), b.get(k)):
            sa, sb = _fmt_setting(a.get(k), d, u(k)), _fmt_setting(b.get(k), d, u(k))
            for dd in range(d + 1, 7):
                if sa != sb:
                    break
                sa, sb = _fmt_setting(a.get(k), dd, u(k)), _fmt_setting(b.get(k), dd, u(k))
            out.append(f"{lab} {sa} → {sb}")
    return out


def same_import(A: dict, B: dict) -> bool:
    """Two resolved imports are the same on every setting of sms_import.DEFAULTS (a manual swath or moisture value
    counts only while its box is ticked)."""
    for k in si.DEFAULTS:
        if k == "manual_swath_ft" and not (A.get("use_manual_swath") or B.get("use_manual_swath")):
            continue
        if k == "manual_moisture_pct" and not (A.get("use_manual_moisture") or B.get("use_manual_moisture")):
            continue
        if k == "product":
            if (A.get(k) or None) != (B.get(k) or None):
                return False
        elif not _same_value(A.get(k), B.get(k)):
            return False
    return True


def changed_settings(R: dict, R0: dict, S_typed: dict | None = None) -> dict:
    """The settings in which the import R differs from the file's default R0, as sms_import settings: a product
    chosen, the values the user typed (labelled 'you'; for a record without labels, every value that differs), the
    flags with their values, the delays and the flow shift. S_typed: the values as typed (an empty manual moisture
    stays empty: the dry moisture of each file)."""
    out = {}
    if (R.get("product") or None) != (R0.get("product") or None) and R.get("product"):
        out["product"] = R["product"]
    SRC = R.get("sources")
    for k in si.RESOLVED_KEYS:
        you = (SRC.get(k) == si.SRC_YOU) if isinstance(SRC, dict) else not _same_value(R.get(k), R0.get(k))
        if you:
            out[k] = R.get(k)
    for k in FLAG_KEYS + DELAY_KEYS:
        if not _same_value(R.get(k), R0.get(k)):
            out[k] = R.get(k)
    if R.get("use_manual_swath"):
        out["use_manual_swath"], out["manual_swath_ft"] = True, R.get("manual_swath_ft")
    if R.get("use_manual_moisture"):
        out["use_manual_moisture"] = True
        out["manual_moisture_pct"] = (S_typed or {}).get("manual_moisture_pct") if S_typed is not None else \
            R.get("manual_moisture_pct")
    return out


def _decoded_totals(shp: str | None, tw: float, dm: float, shrink: str) -> dict | None:
    """The totals of every decoded reading (engine/formats/common.summarize: the wet mass over the readings' areas)
    with another weight to volume, dry moisture and shrink: {wet_lb, area_ac, bu_wet, bu_dry}; None when the file or
    a column is missing."""
    try:
        import pyogrio
        df = pyogrio.read_dataframe(shp, read_geometry=False,
                                    columns=["Distance_f", "Swth_Wdth_", "Yld_Mass_W", "Moisture__"])
        num = {c: pd.to_numeric(df[c], errors="coerce").to_numpy(float) for c in df.columns}
        area = num["Distance_f"] * num["Swth_Wdth_"] / common.SQFT_PER_AC
        wet = num["Yld_Mass_W"] * area
        dry = wet * common.shrink_factor(num["Moisture__"], dm, shrink)
    except Exception:
        return None
    return {"wet_lb": float(np.nansum(wet)), "area_ac": float(np.nansum(area)),
            "bu_wet": float(np.nansum(wet)) / float(tw), "bu_dry": float(np.nansum(dry)) / float(tw)}


def source_with_import(source: dict | None, R: dict, applied: dict | None, src_shp: str | None = None,
                       report: dict | None = None) -> dict | None:
    """The decode source of a raw file (engine.run.decode_source) for the import R: the shrink, weight to volume and
    dry moisture its dry yield now has, when the import computed it with them (the report's source paragraph and the
    cleaning read them; a writer of the monitor's format decodes the card again with these options, so that its
    totals are on the clean file's basis), the dry totals of every decoded reading (src_shp) and of the card's SMS
    Summary (report) on that basis, and the crop of a product chosen that is not the data's (the re-decode uses it as
    a product of the decode did; the decoder's 'choose the product in step 1' then names the product chosen). A copy;
    the source unchanged when it has no options."""
    if not isinstance(source, dict) or not isinstance(source.get("options"), dict):
        return copy.deepcopy(source)
    s = copy.deepcopy(source)
    o = s["options"]
    tw, dm = R.get("test_weight_lb_bu"), R.get("dry_moisture_pct")
    if (applied or {}).get("weight_and_moisture"):
        sh = "symmetric" if R.get("expand_dry_moisture") else "one_sided"
        if tw and dm is not None:
            T = _decoded_totals(src_shp, tw, dm, sh) if src_shp else None
            if T and isinstance(s.get("totals"), dict):
                s["totals"] = {**s["totals"], "bu_wet": T["bu_wet"], "bu_dry": T["bu_dry"]}
            if report and isinstance(s.get("sms_summary"), dict):
                SS_T = sms_summary_view(report, {"resolved": {"test_weight_lb_bu": tw, "dry_moisture_pct": dm,
                                                              "expand_dry_moisture": R.get("expand_dry_moisture")}})[0]
                s["sms_summary"] = {**s["sms_summary"], **{k: SS_T[k] for k in ("dry_bu", "bu_ac") if k in SS_T}}
        o_new = {"shrink": sh}
        if R.get("test_weight_lb_bu"):
            o_new["test_weight_lb_bu"] = float(R["test_weight_lb_bu"])
        if R.get("dry_moisture_pct") is not None:
            o_new["std_moisture_pct"] = float(R["dry_moisture_pct"])
        o.update(o_new)
        cs = str(s.get("calibration_summary") or "")
        cs = re.sub(r"shrink [a-z-]+", f"shrink {sh.replace('_', '-')}", cs)
        # the test weight with 2 decimals, as the Import as SMS row and the report give it (one rule)
        for k, pat, txt in (("test_weight_lb_bu", r"test weight [^;]*? lb/bu", "test weight {:.2f} lb/bu"),
                            ("std_moisture_pct", r"standard moisture [^;]*? %", "standard moisture {:g} %")):
            if k in o_new:
                m = re.search(pat, cs)
                was = re.search(r"-?\d[\d,]*(?:\.\d+)?", m.group(0)) if m else None
                if was and _same_value(float(was.group(0).replace(",", "")), o_new[k]):
                    continue                             # the decoder's own words for the same value stay
                new = txt.format(round(o_new[k], 4))
                cs = re.sub(pat, new, cs) if m else (cs + "; " if cs else "") + new
        s["calibration_summary"] = cs
    pk = si.crop_key(R.get("product")) if R.get("product") else None
    ck = si.crop_key(source.get("crop_name")) if source.get("crop_name") else None
    if pk and o.get("crop") != pk and (pk != ck or o.get("crop")):
        o["crop"] = pk
    if pk and isinstance(s.get("warnings"), list):
        chosen = (f"; product {R['product']} chosen in step 1"
                  + (f" ({float(tw):g} lb/bu, {float(dm):g} %)" if tw and dm is not None else ""))
        s["warnings"] = [str(w).replace(NO_PRODUCT_TAIL, chosen) for w in s["warnings"]]
    return s


def crop_labels(D: dict, B: dict | None, R: dict, rep: dict | None = None, src: str | None = None) -> dict | None:
    """The Product and Crop a file's import writes in its readings when its yields are converted with another crop
    than the one its readings are labelled with (a product chosen in step 1; for a raw file also what 0.3.0's decoder
    wrote for a product chosen before extracting, and SMS's default of a file an earlier version decoded with another
    product): {"Product": the SMS product name of the crop used (common.product_name; the data's own name of that crop
    when it names it so), "Crop": crop key} ({"Crop": crop key} only when the data names no crop OCED knows). A point
    export: its own Product / Crop columns (sms_import.export_labels on src, else the readings of B; the data's crop
    is its columns', else its metadata's), written with
    keep_crop (label_keep): a reading that already names the crop used keeps its text. None when the labels already
    name that crop (the file keeps its text byte for byte). rep: the decode report of the readings of B (default: the
    default import's own decode, else the file's)."""
    P = si.crop_key(R.get("product")) if R.get("product") else None
    if not P:
        return None
    if D.get("kind") != "raw":
        path = src or (ew.resolve_moved(B["all_readings"], ss.workdir) if (B or {}).get("all_readings") else None)
        if not D.get("yield", True) or not path or not os.path.exists(path):
            return None
        mon = (B or {}).get("monitor") if isinstance((B or {}).get("monitor"), dict) else {}
        # the data's crop: its columns', else its metadata's (an Operations Center export of varieties)
        return si.export_labels(path, R, (B or {}).get("crop") or mon.get("crop"))
    if not isinstance(rep, dict):
        rep = default_of(D).get("report")
        rep = rep if isinstance(rep, dict) else (D.get("report") if isinstance(D.get("report"), dict) else {})
    o_crop = (rep.get("options") or {}).get("crop") if isinstance(rep.get("options"), dict) else None
    data_crop = (B or {}).get("crop")
    labelled = si.crop_key(o_crop) if o_crop else (si.crop_key(data_crop) if data_crop else None)
    if P == labelled:
        return None
    if labelled is None:                                 # a crop the card does not name: its Product stays (0.3.0)
        return {"Crop": P}
    name = (str(data_crop) if (data_crop and "," not in str(data_crop) and si.crop_key(data_crop) == P)
            else common.product_name(P))
    return {"Product": name, "Crop": P}


def label_keep(D: dict, R: dict) -> str | None:
    """The keep_crop of a file's import (engine/sms_import.py apply): a point export's readings that already name the
    crop the import used keep their own text; None for a raw file (its readings are labelled alike)."""
    return si.crop_key(R.get("product")) if (D.get("kind") != "raw" and R.get("product")) else None


def _summary_crop(source: dict | None, labels: dict | None) -> dict | None:
    """The source of a raw file with the crop of its summary ('crop <name>; test weight ...') set to the label the
    import wrote (the report's source paragraph reads it)."""
    if not labels or not isinstance(source, dict) or not source.get("calibration_summary"):
        return source
    s = dict(source)
    name = labels.get("Product") or labels.get("Crop")
    s["calibration_summary"] = re.sub(r"(^|; )crop [^;]*", lambda m: f"{m.group(1)}crop {name}",
                                      str(s["calibration_summary"]), count=1)
    return s


def _parts(stem: str) -> list:
    """The files of one shapefile stem (<stem>.shp, .shx, .dbf ... and <stem>.<anything>), never another stem's."""
    folder, base = os.path.split(stem)
    try:
        names = os.listdir(folder)
    except OSError:
        return []
    return [os.path.join(folder, n) for n in names if n.lower().startswith(base.lower() + ".")]


def _norm_p(p) -> str:
    return os.path.normcase(os.path.abspath(str(p))) if p else ""


def _where(p) -> str:
    """'x_decoded.shp in the folder decoded': a file named by its name and its folder's (never its full path)."""
    q = os.path.normpath(str(p)) if p else ""
    name, folder = os.path.basename(q), os.path.basename(os.path.dirname(q))
    return f"{name} in the folder {folder}" if (name and folder) else (name or "its folder")


def _folder_name(root) -> str:
    """'the folder <name>' of a folder (its name, not its full path), 'its folder' when not recorded."""
    name = os.path.basename(os.path.normpath(str(root))) if root else ""
    return f"the folder {name}" if name else "its folder"


def _own_import(tag: str, shp: str) -> bool:
    """The shapefile is one of the imports the app writes for this file (<tag>_imported*), never its readings or
    another file's."""
    return os.path.basename(os.path.splitext(str(shp))[0]).lower().startswith((tag + "_imported").lower())


def _in_folder(p, folder) -> bool:
    """The path lies inside the folder (compared as Windows compares them)."""
    if not p or not folder:
        return False
    a, b = os.path.normcase(os.path.abspath(str(p))), os.path.normcase(os.path.abspath(str(folder)))
    try:
        return os.path.commonpath([a, b]) == b
    except ValueError:                                   # (another drive)
        return False


def derived_import(tag: str, shp) -> bool:
    """The file in use is one the app derived for this file inside its work folder: its import with the user's
    settings (<tag>_imported*) or its readings decoded again as the monitor logged them (as_logged/). When such a file
    is gone, the file goes back to its default import. Any other file in use (the input read in place: 'None' on an
    export, an import that left nothing out; the readings a raw file decoded) holds the file's points: when it is
    missing, its points are away, not its import gone (amendment A1.3)."""
    if not shp or not ss.get("workdir") or not _in_folder(shp, ss.workdir):
        return False
    return _own_import(tag, shp) or _in_folder(shp, os.path.join(ss.workdir, AS_LOGGED_DIR))


def away_line(t: str, D: dict, cleaned: bool) -> str:
    """The line of the work message for a file set aside when its work is opened (its points not at hand): where
    they were and the way back, in the words of where they were (inside the work folder they cannot come back by
    themselves: its data opened again, or the file removed from the work in step 1)."""
    shp = str(D.get("shp") or "")
    with_ = " with its cleaning" if cleaned else ""
    if ss.get("workdir") and _in_folder(shp, ss.workdir):
        return (f"{t}: its points are no longer in the work folder ({_folder_name(os.path.dirname(shp))}): it stays "
                f"in this work, set aside{with_}; open its data again (step 1) to import it again, or remove it "
                "from this work (step 1)")
    return (f"{t}: its points are no longer in {_folder_name(os.path.dirname(shp))}: it stays in this work, set "
            f"aside{with_}, until they are back (reconnect the drive and open the work again), or remove it from "
            "this work (step 1)")


def _remove_files(paths) -> list:
    """Deletes the files; one warning per shapefile (stem) another program holds open, naming its parts held (the
    reason without the full path)."""
    held = {}
    for p in paths:
        try:
            os.remove(p)
        except FileNotFoundError:
            pass
        except OSError as e:
            st_, ext = os.path.splitext(os.path.basename(p))
            held.setdefault(st_, {"ext": [], "why": e.strerror or type(e).__name__})["ext"].append(ext)
    return [f"{st_}{'/'.join(h['ext'])} could not be deleted ({h['why']}): close it in the other program; it is no "
            "longer used" for st_, h in held.items()]


def delete_custom_import(tag: str, keep=(), as_logged: bool = True, keep_next: bool = False) -> list:
    """Deletes the user's import of a file: <tag>_imported_custom.* and <tag>_imported_next.* in decoded/, imported/
    and the default's folder, and (as_logged) <work>/as_logged/decoded/<tag>_decoded.* and <tag>_decode_report.json;
    never a file of another stem, never one of the stems of `keep` (shapefiles in use). Custom imports are derived
    data (the record and the file of all readings build them again): they are not kept. Returns the warnings (a
    file held open)."""
    if not ss.get("workdir"):
        return []
    DF = default_of(ss.datasets.get(tag) or {})
    folders = {os.path.join(ss.workdir, "decoded"), os.path.join(ss.workdir, "imported")}
    if DF.get("shp"):
        folders.add(os.path.dirname(os.path.abspath(DF["shp"])))
    kept = {os.path.normcase(os.path.splitext(os.path.abspath(p))[0]) for p in keep if p}
    stems = [os.path.join(f, tag + CUSTOM_SUFFIX) for f in folders]
    if not keep_next:
        stems += [os.path.join(f, s) for f in folders for s in _next_stems(f, tag)]
    if as_logged:
        al = os.path.join(ss.workdir, AS_LOGGED_DIR, "decoded")
        stems += [os.path.join(al, f"{tag}_decoded"), os.path.join(al, f"{tag}_decode_report")]
    files = [p for st_ in stems if os.path.normcase(os.path.abspath(st_)) not in kept for p in _parts(st_)]
    return _remove_files(files)


def _referenced_paths(*recs, exts=None) -> set:
    """The paths (normalised) of every file with one of these extensions (default: a shapefile's) a record names
    (nested dicts and lists; a relative path is of the work folder)."""
    exts = tuple(exts or er.SHP_EXTS)
    out = set()

    def walk(v):
        if isinstance(v, dict):
            for w in v.values():
                walk(w)
        elif isinstance(v, (list, tuple)):
            for w in v:
                walk(w)
        elif isinstance(v, str) and os.path.splitext(v)[1].lower() in exts:
            out.add(_norm_p(v if os.path.isabs(v) else os.path.join(str(ss.get("workdir") or ""), v)))
    for r in recs:
        walk(r)
    return out


def _referenced_stems(*recs) -> set:
    """The stems (normalised, no extension) of every shapefile path a record names (nested dicts and lists; a
    relative path is of the work folder)."""
    return {os.path.splitext(p)[0] for p in _referenced_paths(*recs)}


def drop_unreferenced(tag: str, cands=(), dec_too: bool = False) -> list:
    """After an import of a file was replaced: the shapefiles of the import it had (one of the file's own
    <tag>_imported stems, as 0.3.0's <tag>_imported, or one a swap blocked earlier left under a temporary name) and
    of the readings an older version decoded it into (decoded/<tag>_decoded, with the zip of its extracted points and
    its decode report) that nothing of the file references any more go (never another stem, never a file outside the
    work folder; the user's own import is delete_custom_import's). dec_too: decoded/<tag>_decoded is looked at too,
    named or not in cands (an action of the user's replaced the import). Returns the warnings (a file held open)."""
    wd = ss.get("workdir")
    if not wd:
        return []
    recs = (ss.datasets.get(tag) or {}, ss.cleaned.get(tag) or {})
    refs = _referenced_stems(*recs)
    dec = _norm_p(os.path.join(wd, "decoded", f"{tag}_decoded"))
    files = []
    mine = re.compile(re.escape((tag + CUSTOM_SUFFIX).lower()) + r"$")        # delete_custom_import's: said there
    for stem in sorted({_norm_p(os.path.splitext(str(c))[0]) for c in list(cands) + ([dec + ".shp"] if dec_too else [])
                        if c}):
        if (stem in refs or not stem.startswith(_norm_p(wd) + os.sep) or mine.match(os.path.basename(stem))
                or not (_own_import(tag, stem) or stem == dec)):
            continue
        files += [q for q in _parts(stem) if os.path.splitext(q)[1].lower() in er.SHP_EXTS]
        if stem == dec:                                  # its zip and decode report, when nothing names them either
            named = _referenced_paths(*recs, exts=(".zip", ".json"))
            files += [q for q in (os.path.join(wd, "decoded", f"{tag}_decoded.zip"),
                                  os.path.join(wd, "decoded", f"{tag}_decode_report.json"))
                      if os.path.exists(q) and _norm_p(q) not in named]
    return _remove_files(files)


def _next_stems(folder: str, tag: str) -> list:
    """The names (no extension) of the imports being written for a file in a folder: <tag>_imported_next,
    <tag>_imported_next2 ..."""
    pat = re.compile(r"(" + re.escape(tag + NEXT_SUFFIX) + r"\d*)\.", re.IGNORECASE)
    try:
        names = os.listdir(folder)
    except OSError:
        return []
    return sorted({m.group(1) for m in (pat.match(n) for n in names) if m})


def _next_path(folder: str, tag: str, in_use=()) -> str:
    """<folder>/<tag>_imported_next.shp, or _imported_next2, 3 ... when that name is an import in use (a swap that a
    file held open blocked keeps the complete import under its temporary name): a new import is never written over
    the one the file uses."""
    used = {os.path.normcase(os.path.splitext(os.path.abspath(str(p)))[0]) for p in in_use if p}
    k = 1
    while True:
        p = os.path.join(folder, f"{tag}{NEXT_SUFFIX}{'' if k == 1 else k}.shp")
        if os.path.normcase(os.path.splitext(os.path.abspath(p))[0]) not in used:
            return p
        k += 1


def _swap_in(nxt_shp: str, target_shp: str) -> tuple:
    """The parts of a complete import written under <tag>_imported_next renamed to the target stem (its old parts
    removed first). (path in use, warnings): a part that cannot be removed or renamed (held open) leaves the complete
    _next file in use, with a warning."""
    t_stem, n_stem = os.path.splitext(target_shp)[0], os.path.splitext(nxt_shp)[0]
    held = _remove_files(_parts(t_stem))
    if held:
        return nxt_shp, [f"The previous import {os.path.basename(target_shp)} could not be removed (it is open in "
                         f"another program): the new one is {os.path.basename(nxt_shp)}"]
    done = []
    for p in sorted(_parts(n_stem)):
        q = t_stem + p[len(n_stem):]
        try:
            os.replace(p, q)
            done.append((p, q))
        except OSError as e:
            for a, b in reversed(done):
                try:
                    os.replace(b, a)
                except OSError:
                    pass
            return nxt_shp, [f"{os.path.basename(p)} could not be renamed ({_error_reason(e)}): the new import is "
                             f"{os.path.basename(nxt_shp)}"]
    return target_shp, []


def _forget_old_import_line(tag: str):
    """The 'imported by an older version of OCED' line of the work message goes (the file is imported by this
    version now)."""
    msg = ss.get("work_msg")
    if msg and msg[0] in ("warning", "ok"):
        lines = str(msg[1]).split("\n")
        keep = [x for x in lines[1:] if not x.startswith(f"- {tag}: imported by an older version of OCED")]
        if len(keep) != len(lines) - 1:
            ss.work_msg = ("warning" if keep else "ok", "\n".join(lines[:1] + keep))


def _set_aside(had: bool, warn: list) -> str:
    """' Its cleaning was set aside ...' and the warnings, each a sentence of its own (a warning starts with a
    capital or with a file name)."""
    return ((" Its cleaning was set aside: clean it again in step 3." if had else "")
            + "".join(f" {w}." for w in warn if w))


def _done_line(line: str, had: bool, warn: list, warns: list | None) -> str:
    """The line of what was done, with ' Its cleaning was set aside ...'; the warnings (a file held open ...) joined
    to it, or, with the list warns, passed there once each (step 1 shows them as warnings, apart from that line)."""
    warn = list(dict.fromkeys(w for w in warn if w))     # a file held open is said once
    if warns is None:
        return line + _set_aside(had, warn)
    warns.extend(w for w in warn if w and w not in warns)
    return line + _set_aside(had, [])


def apply_custom(tag: str, S_f: dict, warns: list | None = None, product_from: dict | None = None) -> str:
    """Step 1's Apply with 'As SMS': the file imported again from all its readings (its default's basis) with the
    settings S_f. Values equal to SMS's default go back to the default import (or, when the default failed or was
    made under an older rule, the new import becomes the default). The import is written under a temporary stem and
    swapped in once complete: when it fails, the file, its import and the files on disk are unchanged (ValueError).
    The cleaning of the file no longer applies and is set aside (superseded/), unless the new import is the one in use
    reading for reading (the same settings, the same file content): then it stays. Returns a line for the user; warns:
    receives the warnings (a file held open) instead of that line. product_from: where a product chosen came from
    (Apply to all), kept in the record while the file has that product of its own (product_group); without it the
    record keeps what it had for the same product."""
    D = ss.datasets[tag]
    if import_basis(D) is None:
        raise ValueError(f"{tag} keeps no record of its import: open the data again (step 1) to change it")
    tried = default_needs_build(tag, retry=True)
    if tried:
        ensure_default(tag, retry=True)
    DF = default_of(D)
    B = DF["basis"]
    src = ew.resolve_moved(B["all_readings"], ss.workdir)
    if not src or not os.path.exists(src):
        raise ValueError(f"the readings this file was imported from ({_where(src or B['all_readings'])}) are no longer "
                         "on disk: reconnect the drive, or open the data again (step 1) to import it with other "
                         "settings")
    S_f = si.settings(S_f)
    R = si.resolve(S_f, S_f.get("product") or B.get("crop"), B.get("monitor"), B.get("fmt"))
    R0 = default_resolved(B)
    becomes_default = same_import(R, R0)
    if becomes_default and DF.get("older_decode"):
        # the default is made from the readings an older version decoded with a product (its raw data not at hand):
        # importing them again gives the same import, so nothing is imported again; SMS's default needs the raw data
        way = older_decode_way(D)
        if import_mode(D) == "default":
            return (f"{tag} is on the import of the older version's readings (Older rule): these values change "
                    f"nothing in it. To get SMS's default (today's rule), {way}.")
        return back_to_default(tag, warns=warns, tried=tried)
    if becomes_default and not (DF.get("error") or DF.get("older")):
        return back_to_default(tag, msg=f"{tag}: these are SMS's default settings: back to the default import.",
                               warns=warns, tried=tried)
    n_older = DF.get("n") if (becomes_default and DF.get("older")) else None
    def_shp = DF.get("shp")
    folder = (os.path.dirname(os.path.abspath(def_shp)) if def_shp and os.path.normcase(os.path.abspath(def_shp))
              != os.path.normcase(os.path.abspath(src)) else os.path.join(ss.workdir, "imported"))
    os.makedirs(folder, exist_ok=True)
    # a temporary name no import in use has (a swap blocked earlier leaves the import in use under a _next name)
    nxt = _next_path(folder, tag, in_use=(D.get("shp"), def_shp))
    _remove_files(_parts(os.path.splitext(nxt)[0]))          # one an earlier failure left
    labels = crop_labels(D, B, R, src=src)
    try:
        rep = si.apply(src, nxt, R, labels=labels, keep_crop=label_keep(D, R))
    except Exception as e:
        _remove_files(_parts(os.path.splitext(nxt)[0]))
        raise ValueError(f"{tag} could not be imported with these settings ({_error_reason(e)}): the file and its "
                         "import are unchanged") from e
    # the import in use made again reading for reading (the same settings, the same content: own settings made from
    # the readings an older version decoded, imported again from the default's): its cleaning stays
    RS_use = (D.get("sms_import") or {}).get("resolved")
    same_data = (has_cleaning(tag) and import_mode(D) != "as_is" and isinstance(RS_use, dict)
                 and same_import(R, RS_use) and content_sig(rep["path"]) is not None
                 and content_sig(rep["path"]) == content_sig(D.get("shp")))
    had = has_cleaning(tag) and not same_data
    warn = [] if same_data else drop_cleaning(tag)
    prev = (D.get("shp"), (D.get("sms_import") or {}).get("all_readings"))     # the import replaced, its readings
    held = ""                                            # the stem a blocked swap already named
    if os.path.normcase(os.path.abspath(rep["path"])) == os.path.normcase(os.path.abspath(src)):
        path = src                                       # nothing left out, nothing recomputed: the readings file
    else:
        target = os.path.join(folder, f"{tag}{DEFAULT_SUFFIX if becomes_default else CUSTOM_SUFFIX}.shp")
        path, w = _swap_in(nxt, target)
        warn += w
        held = os.path.splitext(os.path.basename(target))[0] if w else ""
    rec = _import_record(R, rep, src, B.get("monitor"), B.get("fmt"), B.get("crop"))
    note = (DF.get("sms_import") or {}).get("crops_note")
    if note and not S_f.get("product"):
        rec["notes"].append(note)
        rec["crops_note"] = note
    if not becomes_default:
        rec["mode"] = "custom"
        pf = product_from
        IMo = D.get("sms_import") or {}
        if pf is None and _crop((IMo.get("resolved") or {}).get("product")) == _crop(R.get("product")):
            pf = IMo.get("product_from")                 # the same product: where it came from stays
        if isinstance(pf, dict) and R.get("product") and _crop(R.get("product")) != _crop(R0.get("product")):
            rec["product_from"] = dict(pf)
    D["shp"], D["n"], D["sms_import"] = path, int(rep["n_out"]), rec
    D.pop("as_is_chosen", None)
    _follow_default_decode(D, DF)                        # the decode the import is made from
    if D.get("kind") == "raw" and isinstance(DF.get("source"), dict):
        D["source"] = _summary_crop(source_with_import(DF["source"], R, rep.get("applied"), src_shp=src,
                                                       report=D.get("report")),
                                    labels if rep.get("relabelled") else None)
    if becomes_default:
        D["import_default"] = {**DF, "shp": path, "n": int(rep["n_out"]), **stamp(path),
                               "sms_import": copy.deepcopy(rec), "error": None, "older": None}
        if D.get("kind") == "raw" and "source" in D:
            D["import_default"]["source"] = copy.deepcopy(D["source"])
        D["import_mode"] = "default"
    else:
        D["import_mode"] = "custom"
    # the parts of the stem the blocked swap named are said once
    warn += [w for w in delete_custom_import(tag, keep=(path, default_of(D).get("shp")))
             if not (held and w.startswith(held + "."))]
    old = DF.get("shp")
    if (becomes_default and DF.get("older") and old and _own_import(tag, old)
            and _norm_p(old) not in (_norm_p(path), _norm_p(src))):
        # the older rule's import is no longer referenced: its files go (only a stem of this file's own imports)
        warn += _remove_files(_parts(os.path.splitext(os.path.abspath(old))[0]))
    # (0.3.0's import of the file, the readings it decoded with their zip and report, once nothing names them)
    warn += drop_unreferenced(tag, prev, dec_too=True)
    _forget_old_import_line(tag)
    save_current(quiet=True)
    n_all, n_out = int(rep["n_in"]), int(rep["n_out"])
    head = (f"{tag} imported again with SMS's default settings (today's rule)" if becomes_default
            else f"{tag} imported again with your settings")
    line = f"{head}: {n_out:,} of {n_all:,} readings ({n_all - n_out:,} left out)."
    if n_older is not None:
        line += f" Step 2 now shows it; the older rule's import had {int(n_older):,} readings."
    if same_data:
        line += " Its cleaning stays: the import is the one it was made from, reading for reading."
    return _done_line(line, had, warn, warns)


def _raw_root(D: dict, S0: dict | None = None) -> str | None:
    """The input folder a raw file was decoded from (found again under a moved work folder), None when not recorded."""
    S0 = S0 if isinstance(S0, dict) else (default_of(D).get("source") if isinstance(default_of(D).get("source"), dict)
                                          else D.get("source"))
    return ew.input_root({"source": S0 or {}, "report": D.get("report")}, ss.workdir)


def _motion_source(D: dict) -> tuple | None:
    """(raw format, input folder, unit ids) of a decoded file, for the machines' motion of its replays
    (replay_view.motion_source reads John Deere .jdl logs, Case IH / New Holland .cn1 cards and GreenStar 3 cards);
    None for a point export."""
    S0 = default_of(D).get("source") if isinstance(default_of(D).get("source"), dict) else D.get("source")
    if not isinstance(S0, dict) or S0.get("kind") != "decoded":
        return None
    return S0.get("format"), _raw_root(D, S0), list(S0.get("unit_ids") or [])


def _tree_sig(root: str):
    """A cheap signature of everything under a folder: (number of files, their total size, the newest modification
    time), from one walk; a file deleted, added or changed anywhere below it changes it."""
    n = size = newest = 0
    for d, _, fs in os.walk(root):
        for f in fs:
            try:
                st_ = os.stat(os.path.join(d, f))
            except OSError:
                continue
            n, size, newest = n + 1, size + st_.st_size, max(newest, st_.st_mtime_ns)
    return n, size, newest


def raw_at_hand(tag: str, D: dict, root: str | None) -> bool:
    """The input folder of a raw file is there and still holds the raw data of its units, as decoding it again needs
    (_raw_candidate: a raw candidate of its format whose units include the ones the file was decoded from). Checked
    once per file, folder and content in the session (the file: its tag, format and the recorded unit ids of its
    import's source, so that two files of one folder each get their own answer; the folder's path and a signature of
    every file below it: a file deleted in a sub-folder changes it)."""
    if not root or not os.path.isdir(root):
        return False
    S0 = default_of(D).get("source") if isinstance(default_of(D).get("source"), dict) else D.get("source")
    S0 = S0 if isinstance(S0, dict) else {}
    try:
        key = (str(tag), str(S0.get("format") or ""), tuple(sorted(str(u) for u in (S0.get("unit_ids") or []))),
               os.path.normcase(os.path.abspath(root)), _tree_sig(root))
    except OSError:
        return False
    memo = ss.setdefault("raw_at_hand", {})
    if key not in memo:
        try:
            _raw_candidate(tag, D)
            memo[key] = True
        except Exception:                                # not at hand, or a folder that cannot be read
            memo[key] = False
    return memo[key]


def _raw_candidate(tag: str, D: dict) -> tuple:
    """(how the file was decoded: its source, the raw candidate of its input folder to decode it again). ValueError
    when that is not recorded or the raw data is gone."""
    S0 = default_of(D).get("source") if isinstance(default_of(D).get("source"), dict) else D.get("source")
    if not isinstance(S0, dict) or S0.get("kind") != "decoded" or not S0.get("unit_ids"):
        raise ValueError(f"{tag}: how this file was decoded is not recorded: open the raw data again (step 1)")
    fid = S0.get("format")
    root = _raw_root(D, S0)
    if not root or not os.path.isdir(root):
        raise ValueError(f"The raw data is no longer in {_folder_name(root)}: reconnect the drive or open it again "
                         "(step 1).")
    cands = detect.detect([root])
    raw = [c for c in cands if c.get("kind") == "raw" and c.get("decoder") == fid]
    cand = next((c for c in raw if os.path.normcase(os.path.abspath(c["probe"].root))
                 == os.path.normcase(os.path.abspath(root))), raw[0] if raw else None)
    try:
        ids = {u.id for u in er.list_units(cand)} if cand is not None else set()
    except Exception:                                    # the folder's remains cannot be listed
        ids = set()
    if cand is None or not set(S0["unit_ids"]) <= ids:
        # the folder there, but not the raw data of this file's units (files deleted below its folders)
        raise ValueError(f"The raw data of {tag} is not at hand ({_folder_name(root)}): reconnect the drive or open it "
                         "again (step 1).")
    cand["inputs_left_out"] = list(S0.get("inputs_left_out") or [])
    return S0, cand


def decoded_with_choice(D: dict) -> str | None:
    """What an earlier version gave the decoder of a raw file beyond SMS's default (0.3.0's step 1: a product chosen,
    or a weight to volume or dry moisture typed, before extracting): 'product barley', 'its own weight to volume and
    dry moisture'; None for readings decoded as a fresh extraction decodes them (every file this version extracts).
    The decode report read is the one of the readings the file's imports start from."""
    if not isinstance(D, dict) or D.get("kind") != "raw":
        return None
    rep = default_of(D).get("report")
    rep = rep if isinstance(rep, dict) else D.get("report")
    o = (rep or {}).get("options") if isinstance(rep, dict) else None
    if not isinstance(o, dict):
        return None
    B = import_basis(D) or {}
    pk = si.crop_key(o["crop"]) if o.get("crop") else None
    # against the data's crop: the label's (it always names the data's), else the basis's (never the report's crop,
    # which 0.3.0's ISOXML reader set to the product it was given)
    data_k = _crop(_label_crop(D.get("label"))) or _crop(B.get("crop"))
    if pk and pk != data_k:
        return f"product {o['crop']}"
    fid = rep.get("format") or (D.get("source") or {}).get("format")
    try:
        d0 = detect.default_options(fid)
        if si.format_family(fid) in si.FILE_CROP_FAMILIES:
            tw0, dm0 = d0.test_weight_lb_bu, d0.std_moisture_pct
        else:
            R_pre = si.resolve(si.settings({}), _label_crop(D.get("label")), None, fid)
            tw0, dm0 = ((R_pre["test_weight_lb_bu"], R_pre["dry_moisture_pct"]) if R_pre["product"]
                        else (d0.test_weight_lb_bu, d0.std_moisture_pct))
    except Exception:                                    # a decoder or crop not known here: nothing to compare
        return None
    tw, dm = o.get("test_weight_lb_bu"), o.get("std_moisture_pct")
    # values given to the decoder (None: the monitor's own, as logged; an import converts them from the wet mass)
    if (tw is None or _same_value(tw, tw0)) and (dm is None or _same_value(dm, dm0)):
        return None
    if tw0 is None and dm0 is None and _same_value(tw, no_product_values()[0]) \
            and _same_value(dm, no_product_values()[1]):
        return None                                      # SMS's values for data without a product (extract's retry)
    return "its own weight to volume and dry moisture"


OLDER_DECODE_WORD = "made from an older decode"


def older_decode_word(D: dict) -> str | None:
    """What an older OCED decoded the readings of a raw file's import in use with, when they are not SMS's default
    decode ('product wheat', 'its own weight to volume and dry moisture'): its default still labelled as an older
    decode (its raw data not at hand), its readings or its own decode report decoded with a product of 0.3.0's step 1
    (decoded_with_choice); None for any other file. A file on its own settings with no value of the user's is then
    named by its readings ('made from an older decode'), never 'your values' with nothing named."""
    if not isinstance(D, dict) or D.get("kind") != "raw":
        return None
    DF = default_of(D)
    if DF.get("older_decode"):
        return str(DF["older_decode"])
    w = decoded_with_choice(D)
    if w:
        return w
    o = (D.get("report") or {}).get("options") if isinstance(D.get("report"), dict) else None
    pk = _crop(o.get("crop")) if isinstance(o, dict) and o.get("crop") else None
    if pk and pk != (_crop(_label_crop(D.get("label"))) or _crop((import_basis(D) or {}).get("crop"))):
        return f"product {o['crop']}"
    return None


def older_decode_way(D: dict) -> str:
    """What gives SMS's default import of a raw file whose default is still made from the readings an older version
    decoded with a product (import_default older_decode): its raw data back in its folder (named, not its full path)
    and the work opened again, or the raw data extracted again."""
    DF = default_of(D)
    if DF.get("raw_gone"):
        return (f"put its raw data back in {_folder_name(_raw_root(D))} (reconnect the drive) and open the work again "
                "for SMS's default")
    return "extract its raw data again (step 1) for SMS's default"


def older_decode_values(rep: dict | None) -> str:
    """'48.00 lb/bu, 14.50 %': the weight to volume and dry moisture an older version decoded a raw file's readings
    with (their yields are on that basis), from the decode report of those readings; '' when it does not say."""
    o = rep.get("options") if isinstance(rep, dict) else None
    o = o if isinstance(o, dict) else {}
    return _tw_dm_text(o.get("test_weight_lb_bu"), o.get("std_moisture_pct"))


def _tw_dm_text(tw, dm) -> str:
    """'48.00 lb/bu, 14.50 %' ('' for what is not known)."""
    return ", ".join(([f"{float(tw):,.2f} lb/bu"] if tw else []) + ([f"{float(dm):.2f} %"] if dm is not None else []))


def yields_converted(IM: dict | None) -> bool:
    """The import recomputed the dry yields with its weight to volume and dry moisture (sms_import.apply's
    applied.weight_and_moisture; a record that does not say: both values known)."""
    IM = IM if isinstance(IM, dict) else {}
    a, RS = IM.get("applied"), IM.get("resolved") or {}
    if isinstance(a, dict):
        return bool(a.get("weight_and_moisture"))
    return bool(RS.get("test_weight_lb_bu")) and RS.get("dry_moisture_pct") is not None


OPS_SECTIONS_NOTICE = ("This is an Operations Center export. Operations Center has already reprocessed these data "
                       "(grain moved between seconds at the starts and ends of passes, the wet mass raised on the "
                       "first record after a section switches on), so this raw map will not equal SMS's read of the "
                       "raw monitor files. For a raw map equal to SMS, upload the raw .jdl / GreenStar files of the "
                       "display.")


def is_sections_file(path) -> bool:
    """True for the per-second file OCED collapsed from an Operations Center section-element export
    (engine.run.use_candidate: .../sections/<stem>_per_second.shp; engine/formats/ops_sections.py)."""
    if not path:
        return False
    p = os.path.normpath(str(path))
    stem = os.path.splitext(os.path.basename(p))[0]
    return os.path.basename(os.path.dirname(p)).lower() == "sections" and stem.endswith("_per_second")


def from_section_export(D: dict | None) -> bool:
    """The file D of the work was read from an Operations Center section-element export (collapsed to one reading per
    combine and second): its import basis, its import record or its own file is the collapsed per-second file."""
    D = D if isinstance(D, dict) else {}
    if D.get("kind") != "export":
        return False
    DF = default_of(D)
    DF = DF if isinstance(DF, dict) else {}
    paths = [(import_basis(D) or {}).get("all_readings"), (D.get("sms_import") or {}).get("all_readings"),
             (DF.get("sms_import") or {}).get("all_readings"), D.get("shp")]
    return any(is_sections_file(x) for x in paths if x)


def yield_sources(V: dict, columns) -> dict:
    """{column: what its values are computed from} for the yield columns of a point export that its import computed
    again from the wet mass (sms_import.apply: weight to volume and dry moisture), so that a column with a vendor's
    name is not read as the vendor's value (an Operations Center VRYIELDVOL is then WetMass / lb/bu, dried). {} for
    any other file (a raw decode, an import that kept the file's own yields). Display only."""
    IM = V.get("sms_import") if isinstance(V, dict) else None
    if not isinstance(IM, dict) or IM.get("family") != "point" or not yields_converted(IM):
        return {}
    cols = [c for c in columns if c not in ("lon", "lat", "geometry")]
    Y = si.yield_columns(cols)
    RS = IM.get("resolved") or {}
    tw, dm = RS.get("test_weight_lb_bu"), RS.get("dry_moisture_pct")
    if not tw or dm in (None, si.AUTO):
        return {}
    det = yc.detect_columns(cols)
    dried = bool(det.get("moisture")) or bool((IM.get("applied") or {}).get("manual_moisture"))
    dry_how = (f"dried to {float(dm):.2f} %" + (" (symmetric)" if RS.get("expand_dry_moisture") else "")
               if dried else "the file's own dry / wet ratio")
    wet = Y.get("wet_mass")
    wet_txt = wet or (f"{Y['wet_vol']} x {float(tw):.2f} lb/bu" if Y.get("wet_vol") else None)
    if not wet_txt:
        return {}
    out = {}
    if Y.get("dry_vol"):
        out[Y["dry_vol"]] = f"computed from {wet_txt} / {float(tw):.2f} lb/bu, {dry_how}"
    if Y.get("wet_vol") and wet:
        out[Y["wet_vol"]] = f"computed from {wet} / {float(tw):.2f} lb/bu"
    if Y.get("dry_mass"):
        out[Y["dry_mass"]] = f"computed from {wet_txt}, {dry_how}"
    return out


def older_decode_text(V: dict, RS: dict) -> str:
    """The import line of a default made from the readings an older version decoded with a product, with the
    import's yield volume limits: 'decoded by an older OCED with product barley (48.00 lb/bu, 14.50 %) · 5.00-300.00
    bu/ac' when the import keeps the yields those readings carry (no product to convert them with), 'decoded by an
    older OCED with product barley, the yields converted with wheat (60.00 lb/bu, 13.50 %) · ...' when it converts
    them with its own product's weight to volume and dry moisture (the card names its crop)."""
    lims = import_values_text(RS).split(" · ")[-1]
    if yields_converted(V.get("sms_import")):
        vals = _tw_dm_text(RS.get("test_weight_lb_bu"), RS.get("dry_moisture_pct"))
        return (f"decoded by an older OCED with {V['older_decode']}, the yields converted with "
                f"{RS.get('product') or 'the product not known'}" + (f" ({vals})" if vals else "") + f" · {lims}")
    vals = older_decode_values(V.get("report"))
    return f"decoded by an older OCED with {V['older_decode']}" + (f" ({vals})" if vals else "") + f" · {lims}"


def older_decode_help(D: dict, V: dict | None = None) -> str:
    """The help of a default made from the readings an older version decoded with a product (import_default
    older_decode; V: the file's default view). When the import converts their yields with its own product's weight
    to volume and dry moisture (the card names its crop), it converts them as SMS's default does (the mass is the
    decoder's either way): only decoding options that are not SMS's leave SMS's default to confirm from the raw data.
    Else the yields are those the decode gave them: not SMS's default import, with the way to it."""
    V = V if isinstance(V, dict) else default_view(D)
    od = V.get("older_decode")
    why = "; ".join(str(x) for x in (V.get("older") or []))
    way = older_decode_way(D)
    IM = V.get("sms_import") or {}
    if yields_converted(IM):
        prod = (IM.get("resolved") or {}).get("product")
        txt = (f"Decoded by an older OCED with {od}" + (f" ({why})" if why else "") + "; the import converts its "
               f"yields with {prod or 'its weight to volume and dry moisture'} as SMS's default does")
        if decoding_not_sms(V.get("source"), V.get("report")):
            txt += f"; its decoding options are not SMS's: to confirm SMS's default, {way}"
        return txt + "."
    return (f"Decoded by an older OCED with {od}, not as SMS's default decodes it, so this is not SMS's default "
            "import" + (f" ({why})" if why else "") + f". To get SMS's default, {way}.")


def decode_default(tag: str, D: dict) -> dict:
    """A raw file an earlier version decoded with values of its own (decoded_with_choice) decoded again from its raw
    data as a fresh extraction decodes it for SMS's default import (decode_for_default), into
    <work>/sms_default/decoded/; the decoder's choices of the file (calibration, points ...) kept. ValueError when the
    raw data is gone or the decoder refuses it."""
    S0, cand = _raw_candidate(tag, D)
    # the field and season the warnings name, as an extraction names them (the label '<field> · <season> · <crop>')
    lab = str(D.get("label") or "").split(" · ")
    where = (f"{lab[0]} {'' if lab[1] == 'no season' else lab[1]}" if len(lab) >= 3 else tag)
    d, no_product, err = decode_for_default(
        cand, list(S0["unit_ids"]), detect.default_options(S0.get("format")), _label_crop(D.get("label")),
        dict(S0.get("decoder_kwargs") or {}), os.path.join(ss.workdir, DEFAULT_DECODE_DIR), tag, lambda m: None,
        where, one_crop=(D.get("one_crop") or {}).get("product"))
    if d is None:
        raise ValueError(f"{tag}: the raw data could not be decoded again ({err})")
    d.pop("df", None)
    if no_product:
        d["report"].setdefault("warnings", []).append(no_product)
        if isinstance(d.get("source"), dict):
            d["source"]["warnings"] = list(d["source"].get("warnings") or []) + [no_product]
    return d


def _follow_default_decode(D: dict, DF: dict):
    """A file whose import is now made from its default's readings, when those were decoded again for SMS's default
    (decode_default): the file's decode report, extracted points and area are that decode's."""
    if isinstance(DF.get("report"), dict):
        D["report"] = copy.deepcopy(DF["report"])
        D["area_ac"] = (DF["report"].get("totals") or {}).get("area_ac", D.get("area_ac"))
        if DF.get("zip"):
            D["zip"] = DF["zip"]


def decode_as_logged(tag: str, D: dict) -> dict:
    """A raw file decoded again as the monitor logged it (the monitor's own weight and moisture, its dry-yield
    convention: 0.3.0's extraction with the import off) into <work>/as_logged/decoded/. ValueError when the raw data
    is gone or the decoder refuses it."""
    S0, cand = _raw_candidate(tag, D)
    fid = S0.get("format")
    names = {f.name for f in dataclasses.fields(common.DecodeOptions)}
    o = {**(S0.get("options") or {}), "crop": None, "test_weight_lb_bu": None, "std_moisture_pct": None,
         "shrink": detect.default_options(fid).shrink}
    opts = common.DecodeOptions(**{k: v for k, v in o.items() if k in names})
    d = er.decode(cand, list(S0["unit_ids"]), opts, os.path.join(ss.workdir, AS_LOGGED_DIR), log=lambda m: None,
                  tag=tag, allow_mixed=bool(D.get("one_crop")), **dict(S0.get("decoder_kwargs") or {}))
    d.pop("df", None)
    return d


def apply_as_is(tag: str, warns: list | None = None) -> str:
    """Step 1's Apply with 'None': no import as SMS. A point export: the export as written (nothing left out or
    recomputed). A raw file: decoded again as the monitor logged it. The cleaning of the file is set aside. Returns a
    line for the user (warns: as apply_custom); ValueError when the readings or the raw data are gone (the file
    unchanged)."""
    D = ss.datasets[tag]
    B = import_basis(D)
    if B is None:
        raise ValueError(f"{tag} keeps no record of its import: open the data again (step 1) to change it")
    DF = default_of(D)
    had = has_cleaning(tag)
    if D.get("kind") == "raw":
        d = decode_as_logged(tag, D)
        warn = drop_cleaning(tag)
        D["shp"], D["n"], D["source"], D["sms_import"] = d["shp"], int(d["n"]), d["source"], None
        D["import_mode"] = "as_is"
        warn += delete_custom_import(tag, keep=(d["shp"], DF.get("shp")), as_logged=False)
        line = f"{tag} decoded again as the monitor logged it: {int(d['n']):,} readings, no import as SMS."
    else:
        src = ew.resolve_moved(B["all_readings"], ss.workdir)
        if not src or not os.path.exists(src):
            raise ValueError(f"the readings of this file ({_where(src or B['all_readings'])}) are no longer on disk: "
                             "reconnect the drive, or open the data again (step 1)")
        n_shp, n_dbf = shapefile_counts(src)
        # the file in use already the export as written (its SMS import failed): the same data, its cleaning stays
        same = import_mode(D) == "as_is" and not D.get("sms_import") and _norm_p(D.get("shp")) == _norm_p(src)
        warn = [] if same else drop_cleaning(tag)
        had = had and not same
        D["shp"], D["n"], D["sms_import"] = src, (n_shp if n_shp >= 0 else max(n_dbf, 0)), None
        D["import_mode"] = "as_is"
        D["as_is_chosen"] = True                         # 'None' chosen: not the failed import's readings
        warn += delete_custom_import(tag, keep=(src, DF.get("shp")))
        line = f"{tag} used as it is: {int(D['n']):,} readings, no import as SMS."
    _forget_old_import_line(tag)
    save_current(quiet=True)
    return _done_line(line, had, warn, warns)


def back_to_default(tag: str, msg: str | None = None, warns: list | None = None, tried: bool = False) -> str:
    """The file back to its default import (SMS's default, step 2's Map 2): a pointer swap, the user's import deleted,
    the cleaning set aside. Safe in a callback. Returns a line for the user (warns: as apply_custom); ValueError when
    the default cannot be made (the reason when its write failed: a file held open, a full disk). tried: the caller
    has just tried to build the default (apply_custom): it is not imported a second time."""
    D = ss.datasets[tag]
    if not tried and default_needs_build(tag, retry=True):
        ensure_default(tag, retry=True)
    DF = default_of(D)
    if not DF.get("shp") or not os.path.exists(DF["shp"]):
        why = default_failed_reason(tag)
        if why:
            raise ValueError(f"{tag}: SMS's default import of this file could not be made ({why}): the file and its "
                             f"import are unchanged; {retry_advice(why)}")
        raise ValueError(f"{tag}: SMS's default import of this file cannot be made (its readings are no longer on "
                         "disk): open the data again (step 1)")
    had = has_cleaning(tag)
    prev = (D.get("shp"), (D.get("sms_import") or {}).get("all_readings"))     # the import replaced, its readings
    D["shp"], D["n"] = DF["shp"], DF.get("n")
    D["sms_import"] = copy.deepcopy(DF.get("sms_import"))
    if D.get("kind") == "raw" and "source" in DF:
        D["source"] = copy.deepcopy(DF["source"])
    _follow_default_decode(D, DF)
    D["import_mode"] = "as_is" if DF.get("error") else "default"
    D.pop("as_is_chosen", None)
    warn = delete_custom_import(tag, keep=(DF["shp"],))
    warn += drop_cleaning(tag)
    # (0.3.0's import of the file, the readings it decoded with their zip and report, once nothing names them)
    warn += drop_unreferenced(tag, prev, dec_too=True)
    if not DF.get("older"):
        _forget_old_import_line(tag)
    save_current(quiet=True)
    if not msg and DF.get("older_decode"):              # not SMS's default: the older version's readings
        msg = (f"{tag}: back to the import of the older version's readings (Older rule), not SMS's default. To get "
               f"SMS's default (today's rule), {older_decode_way(D)}.")
    return _done_line(msg or f"{tag}: back to SMS's default import.", had, warn, warns)


def _in_use_product(Dt: dict, Bt: dict) -> str | None:
    """The product of a file's import in use (a product the user chose in step 1 counts), else its default's."""
    RSt = (Dt.get("sms_import") or {}).get("resolved")
    if import_mode(Dt) != "as_is" and isinstance(RSt, dict):
        return RSt.get("product") or None
    return default_resolved(Bt).get("product") or None


def step2_start(D: dict) -> dict:
    """What the import settings' fields of a harvest file start from: {"R0": its SMS default, "RS": the values of its import in use
    (with no import as SMS, the default's; SMS's default when it failed), "RP": the values the fields show (an import
    of an older rule or a failed one: today's product, weight to volume, dry moisture and yield volume limits, so that
    one Apply updates it), "SRCP": where those came from, "monitor" and "fmt": what a product chosen is resolved with,
    "IMv": the record the values are read from, "crop": the data's crop a product chosen is compared on, "old_imp": a
    point export imported under an older version's rules (old_export_import)}."""
    B = import_basis(D) or {}
    DF, mode = default_of(D), import_mode(D)
    try:
        R0 = default_resolved(B)
    except ValueError:
        R0 = si.resolve(si.settings({}))
    IM = D.get("sms_import") or {}
    IMv = IM if (IM and IM.get("resolved")) else (DF.get("sms_import") or {})
    RS = dict(IMv.get("resolved") or {k: R0.get(k) for k in si.DEFAULTS})
    SRC = IMv.get("sources") or R0.get("sources") or {}
    FR = fresh_export_import(D)
    old_imp = old_export_import(D, FR) if FR is not None else ""
    mon, fmt, RP, SRCP, crop = B.get("monitor"), B.get("fmt"), RS, SRC, B.get("crop")
    if old_imp:
        mon, fmt, crop = FR["monitor"], FR["fmt"], FR["crop"]
        RP = {**RS, **{k: FR["R"].get(k) for k in IMPORT_KEYS_SHOWN}}
        SRCP = FR["R"].get("sources") or {}
    elif DF.get("error") or (DF.get("older") and mode == "default"):
        RP = {**RS, **{k: R0.get(k) for k in IMPORT_KEYS_SHOWN}}
        SRCP = R0.get("sources") or {}
    return {"R0": R0, "RS": RS, "RP": RP, "SRCP": SRCP, "monitor": mon, "fmt": fmt, "crop": crop, "IMv": IMv,
            "old_imp": old_imp}


def typed_fields(S_f: dict, RP: dict, RS: dict) -> list:
    """The fields of the import settings whose value in S_f differs from the one they started from (RP): what the user typed,
    including a field set back to SMS's default (a manual swath or moisture value counts only while its box is ticked,
    now or in the import in use)."""
    return [k for k, v in S_f.items() if k in RP and not _same_value(RP.get(k), v)
            and not (k == "manual_swath_ft" and not (S_f.get("use_manual_swath") or RS.get("use_manual_swath")))
            and not (k == "manual_moisture_pct" and not (S_f.get("use_manual_moisture")
                                                           or RS.get("use_manual_moisture")))]


# the fields 'Apply to all' carries, in the order of the import settings (a box and its value go together)
CHANGE_GROUPS = (("test_weight_lb_bu",), ("dry_moisture_pct",), ("expand_dry_moisture",),
                 ("use_manual_swath", "manual_swath_ft"), ("use_manual_moisture", "manual_moisture_pct"),
                 ("min_yield",), ("max_yield",), ("start_delay_s",), ("stop_delay_s",), ("flow_shift_s",))


def _crop(p) -> str | None:
    """The crop key of a product (None: not known)."""
    return si.crop_key(p) if p else None


# where a product a file chose came from, kept in its import record ('product_from'): 0.3.0's step 1 gave one product
# to the files opened together; Apply to all gives the group of the file it was chosen on (amendment A1.2)
PRODUCT_FROM_030 = {"by": "0.3.0", "group": "0.3.0"}


def product_group(D: dict, B: dict | None) -> str:
    """Who gave a file the product it chose, as Apply to all compares it: the group its record keeps (given by Apply
    to all, or by 0.3.0's step 1), else the file itself ('data:<the product of its data>': chosen on that file)."""
    pf = (D.get("sms_import") or {}).get("product_from") if isinstance(D, dict) else None
    if isinstance(pf, dict) and pf.get("group"):
        return str(pf["group"])
    try:
        return f"data:{_crop(default_resolved(B or {}).get('product'))}"
    except ValueError:
        return "data:None"


def field_changes(changed, S: dict, R: dict) -> tuple:
    """What 'Apply to all' carries of the fields typed on a file (changed: their keys; S: the file's settings, R: their
    import): ([(keys, values)] in the order of the import settings, values None for a field taken back (set to SMS's default: each
    file gets its own default for it again), the keys a product chosen filled in). A product chosen comes first:
    (("product",), {"product": its crop key}) for the product named (the product of the file's data included: each
    file it reaches gets that product), None for 'unknown' (taken back: each file it reaches goes back to its data's
    product); the weight to volume, dry moisture or limits it filled in are part of it, not values of their own (each
    file the product reaches gets that product's own, on its own basis)."""
    ch = set(changed or ())
    prod = "product" in ch
    src, dfl = R.get("sources") or {}, R.get("defaults") or {}
    out, borne = [], set()
    if prod:
        pk = _crop(S.get("product"))
        out.append((("product",), {"product": pk} if pk else None))
    for keys in CHANGE_GROUPS:
        if not ch.intersection(keys):
            continue
        k = keys[0]
        if k in si.RESOLVED_KEYS:
            back = src.get(k) != si.SRC_YOU or _same_value(R.get(k), dfl.get(k))
            if back and prod:
                borne.add(k)
                continue
            out.append((keys, None if back else {k: S.get(k)}))
        elif len(keys) == 2:                             # a manual swath or moisture: the box with its value
            out.append((keys, {k: True, keys[1]: S.get(keys[1])} if S.get(k) else None))
        elif k in FLAG_KEYS:
            out.append((keys, {k: True} if S.get(k) else None))
        else:                                            # a delay or the flow shift: 0 is SMS's default
            out.append((keys, None if _same_value(S.get(k), 0.0) else {k: float(S.get(k) or 0.0)}))
    return out, borne


def own_settings(Dt: dict, R0t: dict) -> dict:
    """A file's own import settings (mode custom: the product chosen, the values the user typed, the flags, delays and
    flow shift, changed_settings); {} for a file on its default import."""
    IM = Dt.get("sms_import") or {}
    if import_mode(Dt) != "custom" or not isinstance(IM.get("resolved"), dict):
        return {}
    return changed_settings({**IM["resolved"], "sources": IM.get("sources")}, R0t)


def _same_settings(a: dict, b: dict) -> bool:
    """Two sets of import settings are the same, key by key (sms_import.settings fills in the others)."""
    A, B_ = si.settings(a), si.settings(b)
    return all(((A[k] or None) == (B_[k] or None)) if k == "product" else _same_value(A[k], B_[k]) for k in A)


def _product_value(B: dict, p, k: str):
    """The value SMS's import gives the setting k of a file (its basis B) with the product p (None: its data's)."""
    try:
        R = si.resolve(si.settings({"product": p} if p else {}), p or (B or {}).get("crop"), (B or {}).get("monitor"),
                       (B or {}).get("fmt"))
    except ValueError:
        return object()                                  # (never the same as a value)
    return R.get(k)


def _left(out: dict, left: str, t: str, other, pt) -> None:
    """A file Apply to all leaves as it is, in the list of its kind: a file of another product or another choice of
    it (other: why the product, weight to volume or dry moisture typed do not go to it, as apply_to_all_plan's
    other_why_of says it; False: they do) in its own words."""
    if left == "same" and other:
        out["other_product"].append(t)
        out["other_of"][t] = pt
        out["other_why_of"][t] = other if isinstance(other, str) else out["other_why"]
    else:
        out[left].append(t)


def apply_to_all_plan(tag: str, S_f: dict, changed=None) -> dict:
    """What 'Apply to all N harvest files' does with the settings S_f of `tag` (amendment A1 of the redesign: a merge
    field by field). The change is the fields typed on `tag` (changed: their keys; default: typed_fields against what
    its fields started from), a field set back to SMS's default included ('taken back'). Every other harvest file
    starts from its own settings (its custom settings, none on its default) and gets only the fields changed: a field
    taken back is removed from its own settings; the weight to volume and dry moisture only when the product of its
    import in use is the product of `tag`'s import (after the change; 'not known' counts as one product). A product
    named (or taken back: 'unknown') on `tag` goes to the files that were what `tag` was before the change: the same
    product in their import in use and the same own choice of it (none: each on its data's product; or the same
    product chosen by the same hands, product_group: on a file of the same data, or given with `tag`'s by Apply to all
    or by 0.3.0's step 1; never a file of another product, nor one whose own product `tag` did not give it); it
    travels with its own weight to volume and dry moisture, and with the limits it filled in on `tag` where it changes
    them on the file's own basis, each file getting that product's values on its own basis (its other own settings
    stay). A file whose settings this leaves as they were, or whose import they give again, is left exactly as it is
    (import, own settings, cleaning).
    {"targets": {t: its settings}, "changes": {t: ['Max. yield volume none → 150.00', ...]}, "how": {t: 'custom' |
    'default' (back to its SMS default) | 'older_readings' (back to an older version's readings) | 'today' (an older
    rule's import replaced by today's rule plus the change)}, "same": left as they are (the change brings them
    nothing), "older": the same, on an older rule's import kept as their default (D7), "older_decode": the same, on the
    readings an older version decoded, "other_product": the same, of another product or another choice of it (the
    product, weight to volume or dry moisture typed do not go to them; "other_of": {t: the product of its import in
    use}, "other_why": 'product' | 'crop', "other_why_of": {t: why it is left: 'product' (another product), 'crop'
    (a weight to volume or dry moisture of another product), 'hand' (the same product chosen on it for its own data),
    'given' (given with another choice; "other_group": {t: that group}), 'data' (its data's own where `tag` had
    chosen it)}), "as_is": files not imported as SMS ('None'), left as they are, "pending": files whose data's crop
    could not be read yet (their readings away, or there but not readable: "why" in their basis), "away": files
    the change would reach whose readings are not at hand ("away_at": {t: where they were}; "away_in_work": those
    whose readings were inside the work folder; Apply on each once they are back), "failed": files on the readings
    their failed SMS import left (no import as SMS to change: Apply on each tries it again),
    "skipped": files of an older version that kept no record of their import, "unresolved": files whose settings
    could not be resolved ("unresolved_why": {t: the reason}); "product_to": the files the product goes to,
    "product_from": what their record keeps of where it came from (None: no product chosen)}. Planters are not
    listed. ValueError when `tag` keeps no record of its import."""
    D = ss.datasets[tag]
    B = import_basis(D)
    if B is None:
        raise ValueError(f"{tag} keeps no record of its import: open the data again (step 1) to change it")
    if B.get("pending"):
        raise ValueError(f"{tag}: {basis_pending_note(B)}")
    S_f = si.settings(S_f)
    R = si.resolve(S_f, S_f.get("product") or B.get("crop"), B.get("monitor"), B.get("fmt"))
    R0 = default_resolved(B)
    if changed is None:
        V = step2_start(D)
        changed = typed_fields(S_f, V["RP"], V["RS"])
    entries, borne = field_changes(changed, S_f, R)
    prod = _crop(R.get("product"))
    # what the file was before the change (the files a product chosen on it reaches): its product in use, its own
    # choice of it
    p_was, own_was = _crop(_in_use_product(D, B)), _crop(own_settings(D, R0).get("product"))
    g_was = product_group(D, B) if own_was else f"data:{_crop(R0.get('product'))}"
    p_new = next((v for k, v in entries if k == ("product",)), False)    # False: no product typed
    out = {"targets": {}, "changes": {}, "how": {}, "same": [], "older": [], "older_decode": [], "other_product": [],
           "other_of": {}, "other_why": "product" if p_new is not False else "crop", "other_why_of": {},
           "other_group": {}, "as_is": [], "failed": [], "skipped": [], "pending": [], "unresolved": [],
           "unresolved_why": {}, "away": [], "away_at": {}, "away_in_work": [], "product_to": [],
           "product_from": {"by": "all", "group": g_was} if p_new else None, "was": p_was, "now": prod}
    for t, Dt in ss.datasets.items():
        if t == tag:
            continue
        settle_basis(t)                                  # a basis not read yet, its readings back: read now
        Bt, DFt = import_basis(Dt), default_of(Dt)
        if not Dt.get("yield", True):
            continue                                     # a planter or sprayer file: not a harvest file
        if Bt is None:
            out["skipped"].append(t)                     # (a file of an older version that kept no record)
            continue
        if Bt.get("pending"):
            out["pending"].append(t)                     # (its data's crop not read yet: nothing to merge on)
            continue
        mode_t = import_mode(Dt)
        if mode_t == "as_is":
            # 'None' is its own choice: not SMS's import to change; on the readings a failed import left: none either
            out["failed" if failed_in_use(Dt) else "as_is"].append(t)
            continue
        if DFt.get("error") and mode_t != "custom":     # (own settings on a failed default: a file as any other)
            out["failed"].append(t)
            continue
        older_t = mode_t == "default" and bool(DFt.get("older")) and not DFt.get("older_decode")
        left = "older" if older_t else ("older_decode" if mode_t == "default" and DFt.get("older_decode") else "same")
        try:
            R0t = default_resolved(Bt)
            pt = _crop(_in_use_product(Dt, Bt))
            own = own_settings(Dt, R0t)
            merged = dict(own)
            own_p = _crop(own.get("product"))
            g_t = product_group(Dt, Bt) if own_p else None
            gets = (p_new is not False and pt == p_was and own_p == own_was and (own_p is None or g_t == g_was))
            # a product typed that does not go to this file, and why (amendment A1.3): another product; its product
            # chosen on it for its own data; given with another choice (Apply to all from another file, 0.3.0's
            # step 1); its data's own where this file had chosen it
            other = False
            if p_new is not False and not gets:
                pf_t = (Dt.get("sms_import") or {}).get("product_from")
                given = isinstance(pf_t, dict) and bool(pf_t.get("group"))
                other = ("product" if pt != p_was else ("given" if given else "hand") if own_p else "data")
                if other == "given":
                    out["other_group"][t] = g_t
            if gets:
                # the product with its own weight to volume, dry moisture and the limits it filled in (this file's
                # values of them for another product go; a limit of its own that the product does not change on this
                # file's basis stays)
                new_p = (p_new or {}).get("product")
                keep = {k: own[k] for k in borne if k in own and k not in ("test_weight_lb_bu", "dry_moisture_pct")
                        and _same_value(_product_value(Bt, own.get("product"), k), _product_value(Bt, new_p, k))}
                for k in ("product", "test_weight_lb_bu", "dry_moisture_pct", *borne):
                    merged.pop(k, None)
                merged.update(p_new or {})
                merged.update(keep)
            p_after = (_crop(merged.get("product")) or _crop(R0t.get("product"))) if gets else pt
            for keys, vals in entries:
                if keys == ("product",):
                    continue
                if keys[0] in CROP_SETTING_KEYS and p_after != prod:
                    other = other or "crop"
                    continue                             # another product's weight to volume or dry moisture
                if vals is None:
                    for k in keys:
                        merged.pop(k, None)
                else:
                    merged.update(vals)
            if _same_settings(merged, own):
                _left(out, left, t, other, pt)
                continue
            S_t = si.settings(merged)
            Rt = si.resolve(S_t, S_t.get("product") or Bt.get("crop"), Bt.get("monitor"), Bt.get("fmt"))
        except ValueError as e:
            out["unresolved"].append(t)
            out["unresolved_why"][t] = str(e)
            continue
        RSt = (Dt.get("sms_import") or {}).get("resolved")
        if isinstance(RSt, dict) and same_import(Rt, RSt):
            _left(out, left, t, other, pt)               # the import it already has
            continue
        src_t = ew.resolve_moved(Bt.get("all_readings"), ss.workdir) if Bt.get("all_readings") else None
        if not src_t or not os.path.exists(src_t):
            # the readings it would be imported from are not at hand (a drive not plugged in): named as left, with
            # the way to finish it, never as a file this changes
            out["away"].append(t)
            out["away_at"][t] = _where(src_t or Bt.get("all_readings"))
            if _in_folder(src_t or Bt.get("all_readings"), ss.workdir):
                out["away_in_work"].append(t)            # (inside the work folder: they cannot come back by themselves)
            continue
        out["targets"][t] = merged
        if gets:
            out["product_to"].append(t)
        out["changes"][t] = import_changes(RSt if isinstance(RSt, dict) else R0t, Rt)
        out["how"][t] = ("today" if older_t else
                         ("older_readings" if DFt.get("older_decode") else "default") if same_import(Rt, R0t) else
                         "custom")
    return out


def _them(names: list) -> tuple:
    """('it is', 'it') for one file, ('they are', 'them') for more."""
    return ("it is", "it") if len(names) == 1 else ("they are", "them")


def older_kept_line(names: list, after: bool = False) -> str:
    """The files Apply to all leaves on an older rule's import kept as their default (D7), in their own words."""
    one = len(names) == 1
    imp = "import" if one else "imports"
    return ((f"Kept on the older rule's {imp} (Apply on {'it' if one else 'each'} to update it): " if after else
             f"Apply to all keeps the older rule's {imp} of ") + ", ".join(names)
            + ("." if after else f" (Apply on {'it' if one else 'each'} to update it)."))


HOW_TAIL = {"default": "back on its SMS default", "older_readings": "back to the older version's readings, not SMS's "
            "default", "today": "its older rule's import replaced by today's rule plus this change"}


def plan_changes_text(P: dict, t: str) -> str:
    """'Max. yield volume none → 150.00; back on its SMS default': what Apply to all changes in a file it reaches."""
    return "; ".join(list(P["changes"].get(t) or []) + ([HOW_TAIL[P["how"][t]]] if P["how"].get(t) in HOW_TAIL
                                                         else []))


def plan_left_lines(P: dict, after: bool = False) -> list:
    """The files Apply to all leaves as they are, each kind in its own words, before the click (after: once done)."""
    out = []
    if P.get("same"):
        s = P["same"]
        out.append(f"Left as {_them(s)[0]} (this change brings {_them(s)[1]} nothing): {', '.join(s)}." if after else
                   f"Apply to all leaves {', '.join(s)} as {_them(s)[0]}: this change brings {_them(s)[1]} nothing.")
    whys, groups = P.get("other_why_of") or {}, P.get("other_group") or {}
    kinds = []
    for kind in ("product", "crop", "hand", "given", "data"):
        s = [t for t in P.get("other_product") or [] if whys.get(t, P.get("other_why")) == kind]
        if kind == "given":
            # given with another choice: by 0.3.0's step 1 and by Apply to all are each told in their own words
            kinds += [(kind, x) for x in ([t for t in s if groups.get(t) == PRODUCT_FROM_030["group"]],
                                          [t for t in s if groups.get(t) != PRODUCT_FROM_030["group"]]) if x]
        elif s:
            kinds.append((kind, s))
    for kind, s in kinds:
        # each reason in its own words (amendment A1.3): another product; a weight to volume or dry moisture of
        # another product; the same product chosen on the file for its own data, given with another choice, or its
        # data's own where this file had chosen it
        one = len(s) == 1
        names = ", ".join(f"{t} (Product {P['other_of'].get(t) or 'unknown'})" for t in s)
        p_ = P["other_of"].get(s[0]) or "unknown"
        same_choice = "a product chosen here goes only to files whose product came from the same choice as this file's"
        if kind == "product":
            why = (f"{'it keeps its' if one else 'each keeps its'} own product; a product chosen here goes only to "
                   f"files that had this file's product ({P.get('was') or 'unknown'}) and the same own choice of it")
        elif kind == "crop":
            why = ("a weight to volume or dry moisture goes only to files of this file's product "
                   f"({P.get('now') or 'unknown'})")
        elif kind == "hand":
            data_ = ", ".join(sorted({str(_crop(default_resolved(import_basis(ss.datasets[t]) or {}).get("product"))
                                          or "not known") for t in s}))
            why = ((f"its {p_} was chosen on it for its own data ({data_})" if one else
                    f"the product of each was chosen on it for its own data ({data_})")
                   + f", not with this file's choice: {same_choice}")
        elif kind == "given":
            by_030 = groups.get(s[0]) == PRODUCT_FROM_030["group"]
            why = ((f"its {p_} was" if one else "the product of each was")
                   + (" given by 0.3.0's step 1 to the files opened together" if by_030 else
                      " given by Apply to all with another file's choice")
                   + f", not with this file's: {same_choice}")
        else:
            why = ((f"its {p_} is its data's own" if one else "the product of each is its data's own")
                   + f", where this file's was chosen: {same_choice}")
        out.append(f"Left as {_them(s)[0]}: {names}; {why}." if after else
                   f"Apply to all leaves {names} as {_them(s)[0]}: {why}.")
    if P.get("older"):
        out.append(older_kept_line(P["older"], after=after))
    for t in P.get("older_decode") or []:
        way = older_decode_way(ss.datasets.get(t) or {})
        out.append(f"{t} stays on the older version's readings (Older rule): this change brings it nothing; to get "
                   f"SMS's default, {way}." if after else
                   f"Apply to all leaves {t} on the older version's readings (Older rule): to get SMS's default, "
                   f"{way}.")
    if P.get("as_is"):
        s = P["as_is"]
        out.append(f"Left as {_them(s)[0]} (no import as SMS, 'None' in step 1): {', '.join(s)}." if after else
                   f"Apply to all leaves {', '.join(s)} as {_them(s)[0]}: no import as SMS ('None' in step 1).")
    if P.get("failed"):
        s = P["failed"]
        one = len(s) == 1
        why = (f"{'its' if one else 'their'} SMS import failed: Apply on {'it' if one else 'each'} tries it again")
        out.append(f"Left as {_them(s)[0]} ({why}): {', '.join(s)}." if after else
                   f"Apply to all leaves {', '.join(s)} as {_them(s)[0]}: {why}.")
    if P.get("skipped"):
        s = P["skipped"]
        one = len(s) == 1
        why = (f"{'it keeps' if one else 'they keep'} no record of {'its' if one else 'their'} import: open "
               f"{'its' if one else 'their'} data again (step 1)")
        out.append(f"Not imported again ({why}): {', '.join(s)}." if after else
                   f"Apply to all leaves {', '.join(s)} as {_them(s)[0]}: {why}.")

    def why_unread(t):
        return (import_basis(ss.datasets.get(t) or {}) or {}).get("why")
    if [t for t in P.get("pending") or [] if not why_unread(t)]:
        s = [t for t in P["pending"] if not why_unread(t)]
        one = len(s) == 1
        why = (f"the crop of {'its' if one else 'their'} data could not be read yet ({'its' if one else 'their'} "
               f"readings are not at hand): reconnect the drive and open the work again, then Apply on "
               f"{'it' if one else 'each'}")
        out.append(f"Not imported again ({why}): {', '.join(s)}." if after else
                   f"Apply to all leaves {', '.join(s)} as {_them(s)[0]}: {why}.")
    for t in [t for t in P.get("pending") or [] if why_unread(t)]:
        # there but not readable (held open by another program): its own reason, and the way on
        why = (f"the crop of its data could not be read yet ({why_unread(t)}): {unread_advice(why_unread(t))}, then "
               "Apply on it")
        out.append(f"Not imported again ({why}): {t}." if after else f"Apply to all leaves {t} as it is: {why}.")
    inw = set(P.get("away_in_work") or ())
    for s, gone in (([t for t in P.get("away") or [] if t not in inw], False),
                    ([t for t in P.get("away") or [] if t in inw], True)):
        if not s:
            continue
        one = len(s) == 1
        at_ = "; ".join(f"{t}: {(P.get('away_at') or {}).get(t)}" for t in s)
        why = ((f"{'its' if one else 'their'} readings are no longer in the work folder ({at_}): open "
                f"{'its' if one else 'their'} data again (step 1) to import {'it' if one else 'them'} with this "
                "change") if gone else
               (f"{'its' if one else 'their'} readings are not at hand ({at_}): reconnect the drive, then choose "
                f"{'it' if one else 'each'} in step 1 and Apply the same change on it"))
        out.append(f"Not imported again ({why}): {', '.join(s)}." if after else
                   f"Apply to all leaves {', '.join(s)} as {_them(s)[0]}: {why}.")
    for t in P.get("unresolved") or []:
        why = f"its settings could not be resolved ({(P.get('unresolved_why') or {}).get(t)}): Apply on it says why"
        out.append(f"Not imported again: {t} ({why})." if after else f"Apply to all leaves {t} as it is: {why}.")
    return out


def apply_to_all(tag: str, S_f: dict, progress=None, failed: list | None = None, warns: list | None = None,
                 changed=None) -> str:
    """'Apply to all N harvest files': the settings S_f on `tag`, and the fields changed on it (changed: their keys,
    as apply_to_all_plan) merged into the own settings of every other harvest file they reach, each line naming what
    changed in that file (its other own settings stay; a product chosen reaches only the files of the product `tag`
    had, with that product's own values; for another product, the weight to volume and dry moisture stay; its cleaning
    is set aside). A file the change brings nothing is left exactly as it is (its import, own settings and cleaning)
    and named; so are files not imported as SMS, on an older rule's import it does not reach, on the readings a failed
    SMS import left and files of an older version. progress(tag, i, n): before each file. failed: receives a line per
    other file that could not be imported (that file unchanged, with the way to finish it; without the list those
    lines join the others). warns: as apply_custom. A product chosen is recorded in each file it goes to as given by
    Apply to all (product_from). Returns the lines for the user."""
    P = apply_to_all_plan(tag, S_f, changed)
    targets = P["targets"]
    if progress:
        progress(tag, 1, len(targets) + 1)
    lines = [apply_custom(tag, S_f, warns=warns, product_from=P.get("product_from"))]
    for i, (t, S_t) in enumerate(targets.items()):
        if progress:
            progress(t, i + 2, len(targets) + 1)
        try:
            line = apply_custom(t, S_t, warns=warns,
                                product_from=P.get("product_from") if t in P["product_to"] else None)
            ch = plan_changes_text(P, t)
            lines.append(line + (f" Changed in {t}: {ch}." if ch else ""))
        except ValueError as e:
            msg = str(e) if str(e).startswith(t) else f"{t}: {e}"
            why = _error_reason(e.__cause__) if isinstance(e.__cause__, Exception) else default_failed_reason(t)
            if why:
                # its write failed (its own import, or its SMS default it goes back to): what to do and the way to
                # finish it, in place of 'try again' (Apply to all no longer reaches it once the others changed)
                tail = f"; {retry_advice(why)}"
                msg = (msg[:-len(tail)] if msg.endswith(tail) else msg) + f"; {finish_advice(why)}"
            (failed if failed is not None else lines).append(msg)
    lines += plan_left_lines(P, after=True)
    return " ".join(lines)


def _same_active(D: dict, DF: dict) -> bool:
    """The active import of a file is its default block's (same file, count and record)."""
    def norm(p):
        return os.path.normcase(os.path.abspath(str(p))) if p else ""

    def rec(x):
        return json.dumps(x, sort_keys=True, default=str)
    return (norm(D.get("shp")) == norm(DF.get("shp")) and int(D.get("n") or 0) == int(DF.get("n") or 0)
            and rec(D.get("sms_import")) == rec(DF.get("sms_import")))


def _label_crop(label) -> str | None:
    """The crop part of an extracted file's label ('<field> · <season> · <crop>'), None for 'crop?'."""
    parts = str(label or "").split(" · ")
    c = parts[-1].strip() if len(parts) >= 3 else ""
    return c if c and c != "crop?" else None


def basis_of_record(D: dict, legacy: bool = False) -> dict | None:
    """The basis of a file saved without one (a work of an earlier version): the file of all readings, the crop, the
    monitor's crop definition and the format (amendment A1.3). Raw data: the decode report's (raw_data_crop), never a
    product typed before extracting nor the crop the record names. A point export: always read from the export itself
    as a fresh open reads it (export_basis_now: its Deere metadata, then its Crop / Product column, a monitor product
    the record keeps), never the crop its record names; marked 'pending' while the export cannot be read. None for a
    planter or sprayer file, a folder rebuilt from its files (legacy), a file with the first import (the minimum
    only)."""
    IM = D.get("sms_import") if isinstance(D.get("sms_import"), dict) and D.get("sms_import") else None
    if legacy or not D.get("yield", True) or (D.get("import_min") and IM is None):
        return None
    if D.get("kind") == "raw":
        src = D.get("source") if isinstance(D.get("source"), dict) else {}
        allr = (IM or {}).get("all_readings") or src.get("decoded_shp") or (D.get("shp") if IM is None else None)
        if not allr:
            return None
        crop, mon = raw_data_crop(D)
        fmt = (IM or {}).get("fmt") or import_fmt(src or None)
        return {"all_readings": allr, "crop": crop, "monitor": mon, "fmt": fmt}
    if D.get("kind") != "export":
        return None
    # read from the export itself, never from the crop the record names (pending while it cannot be read)
    return export_basis_now(D, IM)


def raw_data_crop(D: dict) -> tuple:
    """(crop, monitor product) of the data of a raw file saved without a basis, from its decode report, as the data
    gives them (amendment A1.3). The report is the data's unless the decoder wrote the product it was given (0.3.0's
    step 1) as the task's crop (0.3.0's ISOXML reader: the report's crop is the product, its options name it, the
    label still names the task's crop): then the crop is the label's (None for 'crop?') and the report's monitor
    product, the product's, is not taken. A crop the record names is never taken: 0.3.0 recorded the product chosen
    there (its step 1, or its file panel on data that names no crop)."""
    IM = D.get("sms_import") if isinstance(D.get("sms_import"), dict) and D.get("sms_import") else {}
    rep = D.get("report") if isinstance(D.get("report"), dict) else {}
    src = D.get("source") if isinstance(D.get("source"), dict) else {}
    o = rep.get("options") if isinstance(rep.get("options"), dict) else {}
    lab = _label_crop(D.get("label"))
    named = rep.get("crop_name") or src.get("crop_name")
    oc = _crop(o.get("crop"))
    if oc and oc != _crop(lab) and _crop(named) == oc:
        return lab, None                                 # the decoder's crop is the product it was given
    mon = IM.get("monitor") if IM.get("monitor") is not None else rep.get("monitor_product")
    return named or lab, mon


def product_origin_030(D: dict) -> str | None:
    """Who gave the product of a file's import as 0.3.0 saved it (a record without a default block), as far as the
    record can tell (amendment A1.3): 'step1' (0.3.0's step 1 gave it: a raw file whose decode report names that
    product as the decoder's option; a point export whose record names no crop, as 0.3.0's open records it with
    step 1's product), 'maybe' (the record cannot tell: a point export whose record names the product as its crop,
    which 0.3.0's file panel writes both for step 1's product imported again and for a product chosen on data that
    names no crop; a record of an export with Deere metadata, identical either way), 'hand' (chosen in 0.3.0's file
    panel: the record keeps the data's crop, or the raw file was decoded with another product or none), or None (no
    product chosen)."""
    IM = D.get("sms_import") if isinstance(D.get("sms_import"), dict) else None
    p = _crop(((IM or {}).get("resolved") or {}).get("product"))
    if not p:
        return None
    if D.get("kind") == "raw":
        o = (D.get("report") or {}).get("options") if isinstance(D.get("report"), dict) else None
        return "step1" if isinstance(o, dict) and _crop(o.get("crop")) == p else "hand"
    if IM.get("crop") is None:
        return "step1"
    mon = IM.get("monitor") if isinstance(IM.get("monitor"), dict) else None
    if _crop(IM["crop"]) == p or (mon and _crop(IM["crop"]) == _crop(mon.get("crop"))):
        return "maybe"
    return "hand"


def step1_products_030(datasets: dict) -> list:
    """The products a saved work of 0.3.0 shows its step 1 gave (product_origin_030 'step1' of any of its files saved
    without a default block, or with one whose basis is still to be read, and what such a block kept of them): a
    product whose origin a record cannot tell counts as step 1's only when one of these is it (amendment A1.3)."""
    out = set()
    for D in (datasets or {}).values():
        if not isinstance(D, dict):
            continue
        DF = D.get("import_default") if isinstance(D.get("import_default"), dict) else {}
        pending = bool((DF.get("basis") or {}).get("pending"))
        if pending:
            out.update(DF.get("step1") or ())
        if (not DF or pending) and product_origin_030(D) == "step1":
            out.add(_crop(D["sms_import"]["resolved"]["product"]))
    return sorted(x for x in out if x)


def basis_pending(D: dict) -> bool:
    """The basis of a file of an earlier version could not be read yet (its export not at hand when the work was
    opened): nothing is known of its SMS default until its readings are back (settle_basis)."""
    return bool((default_of(D).get("basis") or {}).get("pending"))


BASIS_PENDING_NOTE = ("the crop of its data could not be read yet (its readings are not at hand): SMS's default "
                      "import of this file is told once they are back (reconnect the drive and open the work again); "
                      "the import in use stays as it is")


def basis_pending_note(B: dict | None) -> str:
    """Why the basis of a file could not be read yet, in the words of its cause: its readings away (BASIS_PENDING_NOTE),
    or there but not readable ('why': held open by another program, a read error), read again at the next action."""
    why = (B or {}).get("why") if isinstance(B, dict) else None
    if not why:
        return BASIS_PENDING_NOTE
    return (f"the crop of its data could not be read yet ({why}): {unread_advice(why)}; it is read again at the next "
            "action on this page, and the import in use stays as it is until then")


UNREAD_ADVICE = "check that the export is complete (its .shp, .shx and .dbf), or open its data again (step 1)"


def unread_advice(why: str | None) -> str:
    """What to do about an export that is there but could not be read for this reason, as retry_advice words a failed
    write: close the program that holds it (a file held open, access denied), else UNREAD_ADVICE (a part missing or
    damaged, a read that failed)."""
    return "close the program that holds it" if held_reason(why) else UNREAD_ADVICE


def basis_pending_note_of(D: dict) -> str:
    return basis_pending_note(default_of(D).get("basis"))


def classify_import(D: dict, legacy: bool = False, step1=None) -> dict:
    """The import mode of a file of a saved work, and (a work of an earlier version) a default block: record only,
    no file written (it runs when a work is opened). A planter or sprayer file, a rebuilt folder, a file with the
    first import: mode default, no basis. An export or raw file saved with the import off: mode as_is, its default
    built later (ensure_default). An import with no value of the user's, the flags off, no delay or flow shift and the
    data's own product (a raw file decoded as a fresh extraction decodes it): mode default, the default = the saved
    import (labelled 'older' when today's rule gives other values: kept as saved, D7). Any other: mode custom, its
    default built later; a product of 0.3.0's step 1 (product_origin_030; step1: the products the work shows its
    step 1 gave) gets the group '0.3.0', one chosen by hand none. A basis that cannot be read now (the export not at
    hand) is not taken as known: the block keeps it as pending, with no mode or group decided from it, and the file
    is classified once its readings are back. A work of this version keeps its mode, unless an earlier version
    imported the file again (its record no longer the default's)."""
    IM = D.get("sms_import") if isinstance(D.get("sms_import"), dict) and D.get("sms_import") else None
    DF = D.get("import_default")
    if isinstance(DF, dict) and DF and (DF.get("basis") or {}).get("pending"):
        step1 = sorted(set(DF.get("step1") or ()) | set(step1 or ()))
        D.pop("import_default", None)                    # read again: classified now when it can be read
        D.pop("import_mode", None)
        DF = None
    if isinstance(DF, dict) and DF:
        m = import_mode(D)
        if m == "default" and DF.get("shp") and not _same_active(D, DF):
            m = "custom" if IM else "as_is"
        D["import_mode"] = m
        return D
    B = None
    try:
        B = basis_of_record(D, legacy)
    except Exception:                                    # nothing to import it from: no switch in step 1
        B = None
    if B is None:
        D["import_default"] = {"shp": D.get("shp"), "n": D.get("n"), **stamp(D.get("shp")),
                               "sms_import": copy.deepcopy(IM)}
        D["import_mode"] = "default"
        return D
    if B.get("pending"):
        # not read yet: the import in use as saved, nothing decided from a crop not known
        D["import_default"] = {"basis": B, "step1": sorted(step1 or [])}
        if IM is None:
            D["import_mode"] = "as_is"
        return D
    if IM is None:
        D["import_default"] = {"basis": B}
        D["import_mode"] = "as_is"
        return D
    RS = IM.get("resolved") or {}
    try:
        R0 = default_resolved(B)
    except ValueError:
        R0 = {}
    plain = (not any(RS.get(k) for k in FLAG_KEYS)
             and all(abs(float(RS.get(k) or 0.0)) < 1e-9 for k in DELAY_KEYS))
    SRC = IM.get("sources")
    if isinstance(SRC, dict) and "sources" in IM:
        default = plain and si.SRC_YOU not in SRC.values() and (RS.get("product") or None) == (R0.get("product") or None)
        ref = R0
    else:                                                # a record without sources: compared as a fresh open
        default = plain
        FR = fresh_export_import(D) if D.get("kind") == "export" else None
        ref = FR["R"] if FR else R0
    if default and D.get("kind") == "raw" and decoded_with_choice(D):
        # readings decoded with a product or values of 0.3.0's step 1: not a fresh extraction's file, so no pointer
        # default; the default is decoded again from the raw data and the import in use stays (ensure_default)
        default = False
    if not default:
        p = _crop(RS.get("product"))
        if p and p != _crop(R0.get("product")):
            origin = product_origin_030(D)
            if origin == "step1" or (origin == "maybe" and p in set(step1 or ())):
                # 0.3.0's step 1 gave it (one product for the files opened together): Apply to all reaches them as
                # one; a product chosen by hand stays that file's own (group data:<its data's product>)
                IM["product_from"] = dict(PRODUCT_FROM_030)
        D["import_default"] = {"basis": B}
        D["import_mode"] = "custom"
        return D
    D["import_default"] = {"shp": D.get("shp"), "n": D.get("n"), **stamp(D.get("shp")),
                           "sms_import": copy.deepcopy(IM), "basis": B,
                           "older": import_changes(RS, ref, IMPORT_KEYS_SHOWN) or None}
    if D.get("kind") == "raw":
        D["import_default"]["source"] = copy.deepcopy(D.get("source"))
    D["import_mode"] = "default"
    return D


def settle_basis(tag: str) -> bool:
    """A file whose basis could not be read when its work was opened (basis_pending), once its readings are back:
    classified as at the open (classify_import), then the work saved. True when that was done now."""
    D = ss.datasets.get(tag)
    if not isinstance(D, dict) or not basis_pending(D):
        return False
    B = import_basis(D) or {}
    src = ew.resolve_moved(B.get("all_readings"), ss.workdir) if B.get("all_readings") else None
    if not src or not os.path.exists(src):
        # its readings away now: the reason it could not be read no longer holds (the words of readings not at hand)
        B.pop("why", None)
        return False
    classify_import(D)
    if basis_pending(D):
        return False
    save_current(quiet=True)
    return True


def _point_count(shp: str) -> int | None:
    try:
        import pyogrio
        return int(pyogrio.read_info(shp)["features"])
    except Exception:
        return None


def _build_key(tag: str) -> tuple:
    """What a failed build of a file's default import depends on: the work, its readings and the default's file,
    each with its time on disk."""
    D = ss.datasets.get(tag) or {}
    B, DF = import_basis(D) or {}, default_of(D)
    src = ew.resolve_moved(B.get("all_readings"), ss.workdir) if B.get("all_readings") else None
    return (str(ss.get("workdir")), str(src), mtime(src), str(DF.get("shp")), mtime(DF.get("shp")))


# a full Windows path in an error message (C:\... or C:/..., \\server\... or //server/...): its folders (spaces and
# dots allowed; none of them a space before another path), then a file name up to its extension when a space, a
# quote, ',', ';', ')' or ': ' (or the end) follows it; a path with no such file name: up to a quote, ': ', another
# path or the end
_PATH_START = r"(?:(?<![A-Za-z])[A-Za-z]:[\\/]|\\\\|(?<![:\w])//)"
_PATH_CHAR = r"(?:(?!\s" + _PATH_START + r")[^'\"\n\\/:])"
_PATH_IN_TEXT = re.compile(_PATH_START + r"(?:(?:" + _PATH_CHAR + r"*[\\/])*" + _PATH_CHAR
                           + r"*?\.[A-Za-z0-9]{1,5}(?=[\s'\",;)]|:\s|:$|$)"
                           + r"|[^'\"\n]*?(?=['\"]|: |:$|\n|$|\s" + _PATH_START + r"))")


def _error_reason(e: BaseException) -> str:
    """'PermissionError: Access is denied': an error in a few words (no Windows error number, no full path: a path in
    the message, as GDAL's 'Failed to create file C:/.../x.shp: ...', is named by its file name only)."""
    if isinstance(e, OSError) and e.strerror:
        return f"{type(e).__name__}: {e.strerror}"
    msg = re.sub(r"\[(?:WinError|Errno) \d+\]\s*", "", str(e))
    msg = _PATH_IN_TEXT.sub(lambda m: ntpath.basename(m.group(0).rstrip("\\/ ")) or "a folder", msg)
    return f"{type(e).__name__}: {msg}".strip()


def finish_advice(why: str | None) -> str:
    """The way to finish a file Apply to all could not import (its write failed for this reason): what retry_advice
    says to do, then Apply on that file (Apply to all no longer reaches it once the others changed)."""
    a = retry_advice(why)
    lead = a[:-len(" and try again")] + ", then " if a.endswith(" and try again") else ""
    return f"{lead}choose it in step 1 and Apply the same change on it"


def held_reason(why: str | None) -> bool:
    """The reason (_error_reason) is a file held open by another program or an access denied (the words retry_advice
    tests for a failed write)."""
    w = str(why or "").lower()
    return any(x in w for x in ("permissionerror", "permission denied", "access is denied",
                                "being used by another process", "sharing violation"))


def retry_advice(why: str | None) -> str:
    """What to do about a write that failed for this reason (_error_reason): close the program that holds its files
    (a file held open, access denied), free disk space (a full disk), else try again (step 1 keeps the reason)."""
    w = str(why or "").lower()
    if any(x in w for x in ("permissionerror", "permission denied", "access is denied", "being used by another process",
                            "sharing violation")):
        return "close the program that holds its files and try again"
    if any(x in w for x in ("no space left", "not enough space", "disk full", "disk is full")):
        return "free disk space and try again"
    return "try again (step 1 keeps the reason)"


def default_failed_reason(tag: str) -> str | None:
    """Why SMS's default import of a file could not be made in this session (the error in a few words), while its
    files are as they were then; None otherwise."""
    f = (ss.get("default_failed") or {}).get(tag)
    if isinstance(f, (tuple, list)) and len(f) == 2 and tuple(f[0]) == _build_key(tag):
        return str(f[1])
    return None


def default_needs_build(tag: str, retry: bool = False) -> bool:
    """The default import of a harvest file with a basis is missing, or its file no longer matches it (its count, or
    its content when its time on disk changed: an earlier version imported the file again under the default's name),
    and its readings are there to build it from; or it was built from readings an older version decoded with a
    product while the raw data was not at hand, and the raw data is back. A file whose time alone changed (a work
    copied or unzipped without its files' times) is the same import: its new time is kept, nothing is built again. A
    block without a content signature (an earlier build of 0.3.1) whose import is an older rule's, in use: kept as
    saved (D7). A build that failed is not tried again in this session while its files are as they were (retry: an
    action of the user's tries it again; opening the work again does too). A basis not read yet is read first, once
    its readings are back (settle_basis); until then nothing is built."""
    settle_basis(tag)
    D = ss.datasets.get(tag) or {}
    B = import_basis(D)
    if not D.get("yield", True) or B is None or B.get("pending"):
        return False
    DF = default_of(D)
    if DF.get("error"):
        return False
    if not retry and default_failed_reason(tag) is not None:
        return False
    src = ew.resolve_moved(B["all_readings"], ss.workdir)
    if not src or not os.path.exists(src):
        return False
    shp = DF.get("shp")
    if not shp:
        return True                                      # never built (a work of an earlier version)
    if DF.get("older_decode") and DF.get("raw_gone"):
        root = _raw_root(D)
        if root and os.path.isdir(root):
            return True                                  # the raw data is back: decoded again for SMS's default
    if not os.path.exists(shp):
        # gone from disk: built again while another import is on screen; the file on screen itself gone has no
        # default to fall back to (step 1 says so and offers to remove the file)
        return os.path.normcase(os.path.abspath(str(D.get("shp") or ""))) != os.path.normcase(os.path.abspath(shp))
    if DF.get("mtime") is not None and abs(mtime(shp) - float(DF["mtime"])) > 2.0:
        if DF.get("sig"):
            if content_sig(shp) != DF["sig"]:
                return True
        elif not (DF.get("older") and import_mode(D) == "default" and _same_active(D, DF)):
            return True
        DF.update(stamp(shp))                            # the same file, another time on disk
    n = _point_count(shp)
    return DF.get("n") is not None and n is not None and n != int(DF["n"])


def _rebase_own_import(tag: str, D: dict, B: dict, src: str, rep_dec: dict | None, folder: str) -> bool:
    """Own settings (mode custom) made from the readings an older version decoded with a product, once the raw data
    was decoded again for SMS's default (decode_default): the import in use made again from the new readings with the
    values step 1 shows (what Apply with nothing typed imports), under a temporary name. When that is the import in
    use reading for reading (the same settings, the same content), the record follows the new readings: the file in
    use and its cleaning stay, and step 1 no longer says it was made from an older decode (it is decided by content,
    not by the readings' path). The temporary file goes either way. True when the record follows them."""
    IM = D.get("sms_import") or {}
    RS = IM.get("resolved")
    if not isinstance(RS, dict) or not D.get("shp") or not os.path.exists(D["shp"]):
        return False
    S = {k: RS.get(k) for k in si.DEFAULTS}
    if not S.get("use_manual_moisture"):
        S["manual_moisture_pct"] = None                  # empty: the dry moisture, as the field gives it
    nxt = _next_path(folder, tag, in_use=(D.get("shp"), default_of(D).get("shp")))
    try:
        S = si.settings(S)
        R = si.resolve(S, S.get("product") or B.get("crop"), B.get("monitor"), B.get("fmt"))
        if not same_import(R, RS):
            return False
        labels = crop_labels(D, B, R, rep=rep_dec, src=src)
        _remove_files(_parts(os.path.splitext(nxt)[0]))
        rep = si.apply(src, nxt, R, labels=labels, keep_crop=label_keep(D, R))
        sig = content_sig(rep["path"])
        if sig is None or sig != content_sig(D["shp"]):
            return False
    except Exception:                                    # not made: the import in use stays as it is
        return False
    finally:
        _remove_files(_parts(os.path.splitext(nxt)[0]))
    DF = default_of(D)
    rec = _import_record(R, rep, src, B.get("monitor"), B.get("fmt"), B.get("crop"))
    rec["mode"] = "custom"
    if isinstance(IM.get("product_from"), dict):
        rec["product_from"] = dict(IM["product_from"])  # the same product: where it came from stays
    D["sms_import"] = rec
    _follow_default_decode(D, DF)                        # the decode the import is now made from
    if D.get("kind") == "raw" and isinstance(DF.get("source"), dict):
        D["source"] = _summary_crop(source_with_import(DF["source"], R, rep.get("applied"), src_shp=src,
                                                       report=D.get("report")),
                                    labels if rep.get("relabelled") else None)
    return True


def ensure_default(tag: str, retry: bool = False) -> str | None:
    """Builds the default import of a file when it is missing or no longer matches its file (default_needs_build):
    SMS's default settings on its readings, <decoded or imported>/<tag>_imported_default.shp; a raw file's source
    with that import's options. A raw file an earlier version decoded with a product (or its own weight and moisture)
    is first decoded again from its raw data as a fresh extraction decodes it (decode_default): its default is then
    what a fresh open of the same data gives, never the readings of that product; when the raw data is not at hand,
    the default is built from those readings and labelled as the older version's ('Older rule'), not as SMS's
    default. A file in mode default then reads it too: when that changes the data in use (the raw data back, or the
    default's file changed on disk), the cleaning made on the earlier data is set aside (as an Apply does), said in
    step 2's note and in the work message. Saves the work. Returns a note for step 2 when the default cannot be built
    (its readings gone, the import failed: said once, the build is not tried again on every run of the page) or when
    it was decoded again or set a cleaning aside, else None."""
    settle_basis(tag)
    D = ss.datasets.get(tag)
    B = import_basis(D or {})
    if not D or B is None or not D.get("yield", True):
        return None
    if B.get("pending"):
        return basis_pending_note(B)                      # nothing is built from a crop not read yet
    DF = default_of(D)
    src = ew.resolve_moved(B["all_readings"], ss.workdir)
    if not src or not os.path.exists(src):
        return DEFAULT_GONE_NOTE if not (DF.get("shp") and os.path.exists(DF["shp"])) else None
    if not default_needs_build(tag, retry=retry):
        return None
    failed = ss.setdefault("default_failed", {})
    # the data in use when it is the default (mode default): what its cleaning was made from (the file is replaced):
    # the default's content as recorded, or its file as it is now
    was_older = bool(DF.get("older_decode"))
    had = import_mode(D) == "default" and has_cleaning(tag)
    old_sigs = ({DF.get("sig"), content_sig(D.get("shp"))} - {None}) if had else set()
    # the files the default and the import in use were, with their readings (removed below once nothing names them)
    prev = (D.get("shp"), (D.get("sms_import") or {}).get("all_readings"), DF.get("shp"),
            (DF.get("basis") or {}).get("all_readings"))
    dec, older_decode, why_old, raw_gone = None, None, None, False
    choice = decoded_with_choice(D)
    if choice:
        try:
            dec = decode_default(tag, D)
        except Exception as e:                           # the raw data gone or refused: the readings as they are
            root = _raw_root(D)
            raw_gone = not (root and os.path.isdir(root))
            # a reason in a few words (no folder path); once the raw data is back it is decoded again
            older_decode = choice
            why_old = ("its raw data is not at hand" if raw_gone
                       else f"its raw data could not be decoded again ({type(e).__name__})")
    rep_dec = None
    if dec is not None:
        rep_dec = dec["report"]
        crop_d = rep_dec.get("crop_name") or _label_crop(D.get("label")) or None
        B = {"all_readings": dec["shp"], "crop": None if crop_d is None else str(crop_d),
             "monitor": copy.deepcopy(rep_dec.get("monitor_product")), "fmt": rep_dec.get("format") or B.get("fmt")}
        src = dec["shp"]
    R0 = default_resolved(B)
    folder = os.path.join(ss.workdir, "decoded" if D.get("kind") == "raw" else "imported")
    os.makedirs(folder, exist_ok=True)
    labels = crop_labels(D, B, R0, rep=rep_dec, src=src)  # a file an earlier version decoded with another product
    # written under a temporary name and swapped in once complete: the default may be the import in use
    nxt = _next_path(folder, tag, in_use=(D.get("shp"), DF.get("shp")))
    _remove_files(_parts(os.path.splitext(nxt)[0]))
    try:
        rep = si.apply(src, nxt, R0, labels=labels, keep_crop=label_keep(D, R0))
    except Exception as e:
        _remove_files(_parts(os.path.splitext(nxt)[0]))
        # said once; not tried again until its files change (the reason stays for step 2's import line)
        failed[tag] = (_build_key(tag), _error_reason(e))
        return (f"SMS's default import of this file could not be made ({_error_reason(e)}): step 2 shows the "
                "import in use")
    note_swap = None
    if os.path.normcase(os.path.abspath(rep["path"])) != os.path.normcase(os.path.abspath(src)):
        path, w = _swap_in(nxt, os.path.join(folder, f"{tag}{DEFAULT_SUFFIX}.shp"))
        rep = {**rep, "path": path}
        note_swap = "; ".join(w) or None
    rec = _import_record(R0, rep, src, B.get("monitor"), B.get("fmt"), B.get("crop"))
    if D.get("kind") == "export" and B.get("crop") is None and B.get("monitor") is None:
        # read again from its readings, as a fresh open notes it (0.3.0 never read the column with step 1's product)
        try:
            note = data_crops(src)[1]
        except Exception:                                # (no note)
            note = None
    else:
        note = (DF.get("sms_import") or D.get("sms_import") or {}).get("crops_note")
    if note:
        rec["notes"].append(note)
        rec["crops_note"] = note
    new = {"shp": rep["path"], "n": int(rep["n_out"]), **stamp(rep["path"]), "sms_import": rec,
           "basis": dict(B), "error": None, "older": None}
    if older_decode:
        new.update({"older": [why_old], "older_decode": older_decode, "raw_gone": raw_gone})
    if D.get("kind") == "raw":
        if dec is not None:
            base, rep_src = dec["source"], rep_dec
            new.update({"report": rep_dec, "zip": dec.get("zip")})
        else:
            base = DF.get("source") if isinstance(DF.get("source"), dict) else D.get("source")
            rep_src = DF.get("report") if isinstance(DF.get("report"), dict) else D.get("report")
            if isinstance(DF.get("report"), dict):
                new.update({"report": DF["report"], "zip": DF.get("zip")})
        new["source"] = _summary_crop(source_with_import(base, R0, rep.get("applied"), src_shp=src, report=rep_src),
                                      labels if rep.get("relabelled") else None)
    D["import_default"] = new
    notes = [note_swap] if note_swap else []
    if not note_swap:
        # swapped in: an import a swap blocked earlier left under a temporary name, referenced by nothing, goes
        prev += tuple(os.path.join(folder, s_ + ".shp") for s_ in _next_stems(folder, tag))
    back = was_older and not older_decode                # the raw data is back: decoded again for SMS's default
    IMu = D.get("sms_import") or {}
    other_readings = (dec is not None and import_mode(D) == "custom" and bool(IMu.get("all_readings"))
                      and _norm_p(ew.resolve_moved(IMu["all_readings"], ss.workdir)) != _norm_p(src))
    if other_readings and _rebase_own_import(tag, D, B, src, rep_dec, folder):
        # own settings made from the older readings give the same import from the new ones: it stays, made from them
        # (the older readings stay on disk until an action of the user's replaces that import)
        old_r = _norm_p(ew.resolve_moved(IMu["all_readings"], ss.workdir))
        prev = tuple(x for x in prev if not (x and _norm_p(ew.resolve_moved(x, ss.workdir)) == old_r))
        if back:
            notes.append("its raw data is back: SMS's default import (step 2) was decoded again from it; the import "
                         "in use is the same, reading for reading, from those readings, so it and its "
                         "cleaning stay")
        back = False
    if import_mode(D) == "default":
        D["shp"], D["n"], D["sms_import"] = new["shp"], new["n"], copy.deepcopy(rec)
        if "source" in new:
            D["source"] = copy.deepcopy(new["source"])
        _follow_default_decode(D, new)
        if had and new.get("sig") not in old_sigs:
            # the cleaning was made on other data than the default made now: set aside, as an Apply does
            why = ("its raw data is back: SMS's default import was decoded again from it, and the cleaning made on "
                   "the older version's readings was set aside: clean it again in step 3" if back else
                   "SMS's default import of this file was made again (its file had changed on disk), and the "
                   "cleaning made on the earlier file was set aside: clean it again in step 3")
            warn = drop_cleaning(tag)
            work_msg_line(tag, why)
            notes.append(why + "".join(f"; {w}" for w in warn))
        elif back:
            notes.append("its raw data is back: SMS's default import was decoded again from it")
    elif back:
        notes.append("its raw data is back: SMS's default import (step 2) was decoded again from it; the import in "
                     "use stays")
    notes += drop_unreferenced(tag, prev)                # (the older version's readings and import, now unused)
    failed.pop(tag, None)
    save_current(quiet=True)
    return "; ".join(notes) or None


def reapply_after_extract(made: dict, warn=None) -> list:
    """A file extracted again from the same input: its custom import (step 1) applied again on the new default, or a
    line that a file once as the monitor logged it is now SMS's default. Returns the status lines; warn(line): each
    warning of the import again (a file held open), else they join its line."""
    lines = []
    for t in list(made):
        what = (ss.datasets.get(t) or {}).pop("_reapply", None)
        if not what:
            continue
        if what[0] == "custom":
            try:
                w = []
                apply_custom(t, what[1], warns=w, product_from=what[2] if len(what) > 2 else None)
                lines.append(f"{t}: your import settings were applied again" + ("" if warn else _set_aside(False, w)))
                for w_ in w if warn else []:
                    warn(f"{t}: {w_}")
            except ValueError as e:
                D_t = ss.datasets.get(t) or {}                 # the earlier own import, referenced no more, goes
                w = delete_custom_import(t, keep=(D_t.get("shp"), default_of(D_t).get("shp")))
                lines.append(f"{t}: your import settings could not be applied again ({e})"
                             + ("" if warn else _set_aside(False, w)))
                for w_ in w if warn else []:
                    warn(f"{t}: {w_}")
        else:
            lines.append(f"{t}: extracted again with SMS's default (it was as the monitor logged it)")
    return lines


def width_audit(df: pd.DataFrame) -> list:
    """The header width each combine logged: [{combine, logged width (ft) = its full header by the rule of the swath
    step (engine/clean/sms_swath.py header_width: the widest width that at least HEADER_MIN_SHARE, 1 %, of its readings
    reach, within 0.5 ft below it), readings at it (%), wider (%), within 1 ft below (%) = the width trimmed by the
    overlap, narrower (%) = more than 1 ft narrower: partial passes and sections off, narrowest (ft), widest (ft)}]
    (the shares add up to 100); [] without a width column."""
    det = yc.detect_columns([c for c in df.columns if c not in ("lon", "lat")])
    wcol = det.get("width_ft")
    if not wcol or wcol not in df:
        return []
    w = pd.to_numeric(df[wcol], errors="coerce").round(1)
    key = None
    if det.get("machine"):
        key = df[det["machine"]].astype(str).to_numpy()
    elif det.get("dataset"):
        dm = sms.dataset_machines(df[det["dataset"]])
        key = np.asarray(dm[0]).astype(str) if dm is not None else None
    if key is None:
        key = np.full(len(df), "all readings")
    rows = []
    for m, g in pd.DataFrame({"m": key, "w": w.to_numpy(float)}).groupby("m"):
        v = g["w"].dropna()
        v = v[v > 0]
        if not len(v):
            continue
        # the header as the swath step takes it (a monitor that trims the width by the overlap logs most readings a
        # little narrower than the header; a few wrong wide readings are not the header)
        full = float(sswath.header_width(v.to_numpy(float)))
        rows.append({"combine": str(m), "logged width (ft)": full, "readings at it (%)": 100 * float((v == full).mean()),
                     "wider (%)": 100 * float((v > full + 0.05).mean()),
                     "within 1 ft below (%)": 100 * float(((v < full - 0.05) & (v >= full - 1.0 - 1e-9)).mean()),
                     "narrower (%)": 100 * float((v < full - 1.0 - 1e-9).mean()), "narrowest (ft)": float(v.min()),
                     "widest (ft)": float(v.max())})
    return rows


def width_audit_box(df: pd.DataFrame):
    """Step 2: the header width as logged, per combine, to check against the real header."""
    WA = width_audit(df)
    if not WA:
        return
    ws_ = sorted({float(r["logged width (ft)"]) for r in WA})
    with st.expander("Header width: " + (f"{ws_[0]:g} ft" if len(ws_) == 1 else f"{ws_[0]:g}-{ws_[-1]:g} ft")
                     + (f" ({len(WA)} combines)" if len(WA) > 1 else ""), type="compact"):
        st.dataframe(pd.DataFrame(WA), hide_index=True,
                     column_config={c: st.column_config.NumberColumn(format="%.1f")
                                    for c in ("logged width (ft)", "readings at it (%)", "wider (%)",
                                              "within 1 ft below (%)", "narrower (%)", "narrowest (ft)", "widest (ft)")})
        widths = sorted({r["logged width (ft)"] for r in WA})
        st.caption("The width the monitor logged on each reading: SMS and OCED use it (the manual swath of the import "
                   "settings is used only when 'Manual swath' is ticked). The logged width taken as the header's is "
                   f"the widest one that at least {100 * sswath.HEADER_MIN_SHARE:g} % of the combine's readings reach "
                   "(within 0.5 ft below it), the rule Optimize Swath Widths uses for the full header: a monitor that "
                   "trims the width by the overlap logs many readings up to 1 ft narrower "
                   "(within 1 ft below); more than 1 ft narrower are partial passes or sections off. "
                   + (f"The combines logged different widths ({', '.join(f'{x:g}' for x in widths)} ft): check each "
                      "header. " if len(widths) > 1 else "")
                   + "The bu/ac of a manual swath are scaled by logged / manual; the grain mass is kept. If it is not "
                     "your header's width, switch off SMS's default in step 1 (Import settings), tick Manual swath, set the real width "
                     "and Apply.")


def limits_frame(steps, R=None, applied=False):
    """Step 3's 'Limits per step' table: (DataFrame, True when its mean, SD and SD after are SMS's shown values).
    A harvest cleaning whose limits came from the mean and SD as SMS's Edit Legend shows them (limit_basis shown, the
    record's mean_shown / sd_shown / sd_after_shown on every step with limits) shows those values as text with the
    decimals SMS shows (3 below 10, 2 from 10 up): every limit can be recomputed from its row, and the SD drop is the
    drop of the SDs shown. Otherwise (an as-applied cleaning, a record without them) the exact values, as numbers.
    A dry-yield pass whose mean - k SD was negative shows the import minimum as its low limit, with the reason."""
    steps = list(steps or [])
    cols = [c for c in ["group", "step", "attribute", "n_before", "mean", "sd", "lo", "hi", "unit", "removed",
                        "n_after", "sd_after", "sd_drop_pct", "no_value"] if c in pd.DataFrame(steps)]
    df = pd.DataFrame(steps)[cols]
    with_lim = [s for s in steps if s.get("lo") is not None]
    shown = (not applied and bool(with_lim) and all(lshow.num_or_none(s.get("mean_shown")) is not None
                                                    and lshow.num_or_none(s.get("sd_shown")) is not None
                                                    for s in with_lim))
    if shown:
        for c, k in (("mean", "mean_shown"), ("sd", "sd_shown"), ("sd_after", "sd_after_shown")):
            if c in df:
                df[c] = ["" if s.get(c) is None else lshow.shown_text(s.get(k), s.get(c)) for s in steps]
        if "sd_drop_pct" in df:                        # half up in decimals, as the engine rounds (4.625 -> 4.63)
            df["sd_drop_pct"] = ["" if s.get("sd_drop_pct") is None else lshow.half_up_text(s["sd_drop_pct"])
                                 for s in steps]
    elif "sd_after" in df:
        df = df.drop(columns="sd_after")
    # a dry-yield pass whose mean - k SD was negative: the lower limit in force is the import minimum
    # (display only: the filter typed 0 and cut nothing below; the record keeps 0.0)
    neg_low = [None] * len(steps) if applied else [lshow.low_shown(s, R) for s in steps]
    if any(neg_low) and "lo" in df:
        df["lo"] = [L["text"] if L else ("" if s.get("lo") is None else f"{float(s['lo']):.2f}")
                    for s, L in zip(steps, neg_low)]
    return df, shown


def _same_value(a, b) -> bool:
    """Two settings values are the same: None only equals None, numbers within 1e-6, else equal."""
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, bool) or isinstance(b, bool):
        return bool(a) == bool(b)
    try:
        return abs(float(a) - float(b)) <= 1e-6
    except (TypeError, ValueError):
        return str(a) == str(b)


def import_as_sms(shp: str, tag: str, folder: str, crop=None, monitor=None, fmt=None, R=None, S=None):
    """The data as SMS imports it (its Processing Settings S, SMS's defaults when None: every file opens with them;
    the empty values filled in as SMS does for this source, engine/sms_import.resolve with the crop, the monitor's
    crop definition and the format): engine/sms_import.apply writes <folder>/<tag>_imported.shp (the kept records
    byte for byte, the recomputed cells patched). Returns (path, n imported or None, the record of the import or
    None); the file itself when the import is off or changes nothing. A point file naming more than one crop is
    imported with no product (nothing converted) and its record says so."""
    S = si.settings(S or {})
    if not S["on"]:
        return shp, None, None
    note = None
    if crop is None and monitor is None and not S.get("product"):
        crop, note = data_crops(shp)
    if not (isinstance(R, dict) and "sources" in R):
        R = si.resolve(S, crop, monitor, fmt)
    os.makedirs(folder, exist_ok=True)
    rep = si.apply(shp, os.path.join(folder, f"{tag}_imported.shp"), R)
    rec = _import_record(R, rep, shp, monitor, fmt, crop)
    if note:
        rec["notes"].append(note)
        rec["crops_note"] = note
    return rep["path"], int(rep["n_out"]), rec


def crop_mix(units) -> list:
    """The harvests (field, season) of a selection of units whose units carry more than one crop label: [{field, year,
    crops {crop label: records}, units}] ([] = every harvest has one crop: nothing in the app changes)."""
    by = {}
    for u in units:
        by.setdefault((u.field or "", u.year), []).append(u)
    out = []
    for (f, y), us in sorted(by.items(), key=lambda kv: (kv[0][0], kv[0][1] or 0)):
        crops = {}
        for u in us:
            c = str(u.crop or "").strip().lower()
            crops[c] = crops.get(c, 0) + int(u.n_records or 0)
        if len(crops) > 1:
            out.append({"field": f, "year": y, "crops": crops, "units": us})
    return out


def one_crop_default(mix: list) -> str:
    """The SMS product preselected to read mixed tasks as one crop: the crop of most of the harvest records."""
    tot = {}
    for m in mix:
        for c, n in m["crops"].items():
            tot[c] = tot.get(c, 0) + n
    for c in sorted(tot, key=lambda c: (-tot[c], c)):
        p = si.CROP_PRODUCT.get(si.crop_key(c) or "")
        if p in si.SMS_PRODUCTS:
            return p
    return next(iter(si.SMS_PRODUCTS))


def one_crop_lines(product: str, units, rep: dict | None) -> list:
    """What says that tasks were read under another crop than the one they were logged with: a line naming them, then
    the decoder's own lines (each task's crop replaced, the harvests decoded together)."""
    k = si.crop_key(product)
    other = [u for u in units if si.crop_key(u.crop) != k]
    out = [f"read as one crop, {product}: {len(other)} of {len(units)} selected task(s) logged with another crop "
           "label (" + "; ".join(f"{u.label}: {u.crop or 'no crop'}" for u in other) + ")"]
    for w in (rep or {}).get("warnings") or []:
        if "replaced by" in str(w) or "more than one harvest decoded together" in str(w):
            out.append(str(w))
    return out


def extract(cand, chosen_units, opts, kw, log, warn=None, one_crop: str | None = None):
    """The chosen units as one shapefile per field, season and crop (engine.run.decode on each group), each imported
    as SMS imports it with its Processing Settings untouched (the default import of the file, kept beside the active
    one: import_default). The decoder gets the one-sided shrink of SMS's import; a John Deere file or ISOXML task
    data keeps the crop of the file and its values (as SMS); any other source gets the product's. The import then
    resolves its settings with the decode report's crop definition (monitor_product) or, for a Case IH / New Holland
    card, its SMS product (crop_name). A group whose crop has no weight on the card is decoded again with SMS's
    values for data without a product (a warning says so: the product can be chosen in step 1); a group the decoder
    still refuses (ValueError) is passed to warn and the others go on; a group whose import fails is the decoded
    readings as they are (mode as_is, its default marked 'error'). A tag another raw input of this work already has
    gets a suffix instead of replacing that file; the same input extracted again replaces its file (and its cleaning
    moves to superseded/); a custom import of the replaced file is applied again after the extraction
    (reapply_after_extract, made[tag]['_reapply']).
    one_crop (an SMS product, e.g. 'Wheat - Spring'): the units of a field and season that carry more than one crop
    label (crop_mix) become ONE file, decoded and imported with that product as the command line's --allow-mixed
    --product does (engine.run.decoder_options_for_import, decode(allow_mixed=True), the import's product); the file
    keeps the choice (made[tag]['one_crop']) and the lines that say so go to its import record."""
    groups = {}
    mixed = {(m["field"], m["year"]) for m in crop_mix(chosen_units)} if one_crop else set()
    k1 = si.crop_key(one_crop) if one_crop else None
    for u in chosen_units:
        fy = (u.field or "", u.year)
        groups.setdefault((*fy, k1 if fy in mixed else str(u.crop or "").strip().lower()), []).append(u)
    made, failed = {}, []
    S_i = si.settings({})
    fmt = cand.get("decoder")
    root = os.path.normcase(os.path.abspath(cand["probe"].root))
    for (field, year, crop), us in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][1] or 0, kv[0][2])):
        base = er.candidate_tag(cand, us)
        tag = fit_tag(base)
        if tag.casefold() in {m.casefold() for m in made}:         # the same field and season in two crops
            tag = fit_tag(f"{fit_tag(base, max(6, tag_budget() - 12))}_{crop or 'crop'}")
        prev = next((t for t in ss.datasets if t.casefold() == tag.casefold()), None)
        if prev is None and tag.casefold() in {str(t).casefold() for t in (ss.get("away") or {})}:
            tag = free_tag(tag, cand["probe"].root, also=made)   # a file set aside (its points away) keeps its tag
        reapply = None
        if prev is not None:
            D_p = ss.datasets[prev]
            r_prev = (ew.input_root(D_p, ss.workdir) if hasattr(ew, "input_root")
                      else (D_p.get("report") or {}).get("input_root"))
            if D_p.get("kind") != "raw" or (r_prev and os.path.normcase(os.path.abspath(r_prev)) != root):
                tag = free_tag(tag, cand["probe"].root, also=made)   # another input's file: both are kept
            else:
                tag = prev                                         # the same input again: it replaces its file
                # its own import settings (step 1) are applied again on the new default; as logged: said
                if import_mode(D_p) == "custom" and import_basis(D_p) and D_p.get("sms_import"):
                    IMp = D_p["sms_import"]
                    try:
                        R0p = default_resolved(import_basis(D_p))
                        reapply = ("custom", si.settings(changed_settings(
                            {**(IMp.get("resolved") or {}), "sources": IMp.get("sources")}, R0p)),
                            IMp.get("product_from"))      # where its own product came from stays (A1.3)
                    except ValueError:
                        reapply = None
                elif import_mode(D_p) == "as_is" and not failed_in_use(D_p):
                    reapply = ("as_logged", None)
        # the user's import of a file whose settings are applied again: replaced by that import (its swap says once
        # when a program holds it open), not deleted here first
        old_own = ss.datasets[prev].get("shp") if (reapply and reapply[0] == "custom") else None
        log(f"extracting {field or '(no field)'} {year or ''} ({len(us)} unit(s)) ...")
        kw_g = dict(kw)
        if isinstance(kw.get("totals_only"), (list, tuple)):
            # the tasks with totals only of THIS field and season (each file's Summary holds its own field's)
            want = {str(x) for x in kw["totals_only"]}
            kw_g["totals_only"] = [r["id"] for r in totals_only_of(cand, us) if str(r["id"]) in want] or None
        where = f"{field or '(no field)'} {year or ''}"
        forced = one_crop if (field, year) in mixed else None
        d, no_product, err0 = decode_for_default(cand, [u.id for u in us], opts, crop, kw_g, ss.workdir, tag, log,
                                                 where, one_crop=forced)
        if d is None:
            if warn is None:
                raise err0
            failed.append(f"{where}: {err0}")
            warn(failed[-1])
            continue
        d.pop("df", None)
        drop_cleaning(d["tag"])                          # extracted again: its old cleaning no longer applies
        rep = d["report"]
        if no_product:
            rep.setdefault("warnings", []).append(no_product)
            if isinstance(d.get("source"), dict):
                d["source"]["warnings"] = list(d["source"].get("warnings") or []) + [no_product]
            log(no_product)
            if warn is not None:
                warn(no_product)
        t = rep.get("totals") or {}
        mon = rep.get("monitor_product")
        fmt_d = rep.get("format") or fmt
        crop_i = rep.get("crop_name") or crop or None
        err_i = None
        S_g = {"product": forced} if forced else {}       # read as one crop: the import's product, as --product
        try:
            R_i = si.resolve(si.settings(S_g) if forced else S_i, crop_i, mon, fmt_d)
            shp_i, n_i, rec = import_as_sms(d["shp"], d["tag"], os.path.join(ss.workdir, "decoded"), crop=crop_i,
                                            monitor=mon, fmt=fmt_d, R=R_i, S=S_g)
        except Exception as e:                            # the decoded readings as they are; step 1 tries again
            shp_i, n_i, rec, err_i = d["shp"], None, None, f"{type(e).__name__}: {e}"
            w = (f"{d['tag']}: SMS's import failed ({err_i}): the decoded readings are used as they are; step 1 can "
                 "try the import again")
            log(w)
            if warn is not None:
                warn(w)
        if rec:
            log(f"import as SMS: {rec['n_all'] - rec['n_in']:,} of {rec['n_all']:,} readings left out"
                + (" (" + ", ".join(f"{k} {v:,}" for k, v in rec["left_out"].items()) + ")" if rec["left_out"] else "")
                + f"; {rec['settings']}; where the values came from: {sources_line(rec)}")
        al = rep.get("alignment")
        if isinstance(al, dict) and al:
            log("grain and moisture of the readings: " + ", ".join(f"{k} {v:,}" if isinstance(v, (int, float))
                                                                    else f"{k} {v}" for k, v in al.items()))
        if prev is not None and tag == prev:
            dd = os.path.join(ss.workdir, DEFAULT_DECODE_DIR, "decoded")          # an earlier default's decode
            for w_ in (_remove_files(p for s_ in ("_decoded", "_decode_report")
                                     for p in _parts(os.path.join(dd, d["tag"] + s_)))
                       + delete_custom_import(d["tag"], keep=(shp_i, d["shp"], old_own))):   # the user's import
                log(f"{d['tag']}: {w_}")
                if warn is not None:
                    warn(f"{d['tag']}: {w_}")
        n_d = n_i if n_i is not None else d["n"]
        oc = None
        if forced:
            lines = one_crop_lines(forced, us, rep)
            log(lines[0])
            if warn is not None:
                warn(lines[0])
            if rec:
                rec.setdefault("notes", [])
                rec["notes"] += [w for w in lines if w not in rec["notes"]]
            if isinstance(d.get("source"), dict):        # the cleaning record and report (the decoder's lines are
                d["source"]["warnings"] = [lines[0]] + list(d["source"].get("warnings") or [])   # there already)
            oc = {"product": forced, "crop": k1, "lines": lines,
                  "units": [{"id": u.id, "label": u.label, "crop": u.crop, "start": u.start, "end": u.end,
                             "n_records": int(u.n_records or 0)} for u in us]}
        made[d["tag"]] = {"tag": d["tag"], "shp": shp_i, "zip": d["zip"], "n": n_d,
                          "kind": "raw", "op": "harvest", "yield": True,
                          "label": f"{field or '(no field)'} · {year or 'no season'} · {crop or 'crop?'}",
                          "source": d["source"], "report": rep, "area_ac": t.get("area_ac"),
                          "units": [u.label for u in us], "sms_import": rec,
                          "inputs_left_out": list(rep.get("inputs_left_out") or []),
                          "import_default": {"shp": shp_i, "n": n_d, **stamp(shp_i),
                                             "sms_import": copy.deepcopy(rec), "source": copy.deepcopy(d["source"]),
                                             "basis": {"all_readings": d["shp"],
                                                       "crop": rec.get("crop") if rec else crop_i,
                                                       "monitor": copy.deepcopy(mon), "fmt": fmt_d,
                                                       **({"product": k1} if forced else {})},
                                             "error": err_i},
                          "import_mode": "as_is" if err_i else "default"}
        if oc:
            made[d["tag"]]["one_crop"] = oc
        if reapply:
            made[d["tag"]]["_reapply"] = reapply
    if not made and failed:
        raise ValueError("; ".join(failed))
    return made


def decode_for_default(cand, unit_ids, opts, crop, kw: dict, out: str, tag: str, log, where: str,
                       one_crop: str | None = None) -> tuple:
    """The units decoded for SMS's default import (extract; decode_default): the decoder gets the one-sided shrink of
    SMS's import; a John Deere file and ISOXML task data keep the file's crop and values, any other source the
    product's lb/bu and moisture (crop: the units' crop as the input names it). A crop the card gives no weight (a
    partial card copy, a crop number it does not list) is decoded again with SMS's values for data without a product;
    the product can be chosen in step 1. Writes <out>/decoded/<tag>_decoded.*. (the decode or None, the line saying
    it was decoded with the no-product values or None, the decoder's error or None)."""
    S_i = si.settings({})
    fmt = cand.get("decoder")
    sh = "symmetric" if S_i["expand_dry_moisture"] else "one_sided"
    if one_crop:
        # units of more than one crop read as one: the command line's own code (--allow-mixed --product)
        opts_g, _r = er.decoder_options_for_import(
            dataclasses.replace(opts, test_weight_lb_bu=None, std_moisture_pct=None), {"product": one_crop},
            one_crop, fmt=fmt)
        kw = {**kw, "allow_mixed": True}
    elif si.format_family(fmt) in si.FILE_CROP_FAMILIES:
        opts_g = dataclasses.replace(opts, shrink=sh)
    else:
        R_pre = si.resolve(S_i, crop, None, fmt)
        opts_g = dataclasses.replace(
            opts, shrink=sh,
            test_weight_lb_bu=R_pre["test_weight_lb_bu"] if R_pre["product"] else opts.test_weight_lb_bu,
            std_moisture_pct=R_pre["dry_moisture_pct"] if R_pre["product"] else opts.std_moisture_pct)
    d, err0, no_product = None, None, None
    try:
        d = er.decode(cand, list(unit_ids), opts_g, out, log=log, tag=tag, **kw)
    except ValueError as e:
        err0 = e
    if d is None and "test_weight_lb_bu" in str(err0):
        tw_n, sm_n = no_product_values()
        try:
            d = er.decode(cand, list(unit_ids), dataclasses.replace(
                opts_g, test_weight_lb_bu=tw_n, std_moisture_pct=sm_n), out, log=log, tag=tag, **kw)
            no_product = f"{where}: " + NO_PRODUCT_DECODE.format(tw_n, sm_n)
        except ValueError:
            d = None
    return d, no_product, err0


def no_product_values() -> tuple:
    """(lb/bu, dry moisture %) SMS gives data without a product (engine/formats/isoxml.py ISO_SMS_NO_PRODUCT)."""
    try:
        from engine.formats import isoxml
        return tuple(float(x) for x in isoxml.ISO_SMS_NO_PRODUCT)
    except Exception:                                    # the reader not loadable: SMS's values
        return 56.0, 13.0


def inputs_left_out_of(D: dict) -> list:
    """The inputs left out when the data of a file of the work was opened (a damaged zip among the zips given): the
    file's own list, else the work's (a file extracted before it was kept per file)."""
    if isinstance(D, dict) and isinstance(D.get("inputs_left_out"), list):
        return [str(w) for w in D["inputs_left_out"]]
    return [str(w) for w in (ss.get("left_out") or [])]


def clean_one(tag: str, sset: dict, log=lambda m: None) -> dict:
    """The SMS 3-sigma sequence on one extracted file (yield_clean through engine.run.clean, method sms3sigma; the
    file's boundary, grower's data and combine factor from settings_of), then <tag>_sms3s_clean.shp / .zip in
    clean_shapefiles/, and next to it the same readings as a shapefile for DIFM (write_difm): with the adjusted yield,
    <tag>_sms3s_clean_adjusted_DIFM.zip, when the cleaning adjusted it (the default of step 6's question), else
    <tag>_sms3s_clean_DIFM.zip; the other one, of an earlier cleaning, is removed (difm_new_cleaning).
    'Validate only' (scale_ticket.use 'validate'): the engine writes no adjusted yields (Yld_Level,
    Yld_Lvl_Sy) and applies no combine factor because of the weight; dbf_drop_fields / record_without_level only act
    on what an older engine would still write."""
    D = ss.datasets[tag]
    if not D.get("yield", True):
        return clean_applied(tag, sset, log=log)
    refresh_boundary(tag)
    keep_small_area_file(tag)                 # (a small area of 0.3.6: its file out of the folder this cleaning empties)
    out = os.path.join(ss.workdir, "clean", tag)
    cdir = os.path.join(ss.workdir, "clean_shapefiles")
    os.makedirs(cdir, exist_ok=True)
    with cleaning_guard(tag, out, [os.path.join(cdir, f"{tag}_sms3s_clean")],
                        files=[os.path.join(cdir, f"{tag}_sms3s_clean" + e)
                               for e in (ed.ZIP_SUFFIX, ed.ADJUSTED_ZIP_SUFFIX)]) as lg_state:
        lg = guarded_log(log, lg_state)
        settings = settings_of(tag, sset)
        R = er.clean(D["shp"], out, settings, log=lg, source=D.get("source"),
                     inputs_left_out=inputs_left_out_of(D),
                     import_readings=import_readings_of(tag) if settings.get("sms_import") else None)
        F = R["files"]
        src = os.path.splitext(F["difm_ready_shp"])[0]
        stem = os.path.join(cdir, os.path.basename(src))     # <tag>_sms3s_clean, the name the report gives
        G = ss.grower.get(tag) or {}
        adjusted = bool(settings.get("scale_ticket")) and G.get("use", "validate") == "adjust"
        box = {}

        def finish():
            box["dropped"] = [] if adjusted else dbf_drop_fields(stem + ".dbf", LEVEL_COLUMNS)
            box["zip"] = zip_shapefile(stem + ".shp", stem + ".zip")
        publish_set(src, stem, er.SHP_EXTS, then=finish)
        dropped = box["dropped"]
        if dropped:
            R = record_without_level(R, dropped)
        res = {"R": R, "shp": stem + ".shp", "zip": box["zip"], "flagged_shp": F.get("flagged_shp"),
               "flagged_zip": F.get("flagged_zip"), "report_pdf": F.get("report_pdf"), "json": F.get("json"),
               "settings": dict(sset), "config": file_config(tag, sset), "adjusted": adjusted, "dropped": dropped,
               "boundary": boundary_of(tag) if settings.get("aoi") else None, "kind": "sms",
               "at": dt.datetime.now().strftime("%H:%M:%S")}
        difm_new_cleaning(tag, res)
    res = finish_cleaning(tag, res, lg_state)
    small_area_again(tag, res, ss.cleaned.get(tag), log=log)    # the small area kept with the file, measured again
    return res


def difm_map_column(R: dict | None) -> str | None:
    """The column a harvest cleaning names the one to map (engine/run.py recommended_yield_column), for the warning
    of its shapefile for DIFM when that file does not carry it; None when the record cannot say."""
    if not R:
        return None
    try:
        return er.recommended_yield_column(R)[0]
    except Exception:                                    # noqa: BLE001 - only names the column in a warning
        return None


DIFM_RECORD = "shapefile_for_difm"       # the cleaning record's entry: which shapefile for DIFM was generated


def difm_adjustment(clean_shp: str | None, R: dict | None, kind: str | None = None) -> dict | None:
    """What a harvest cleaning adjusted the yield by, with the column of its clean shapefile that carries it
    (engine/difm.py adjustment_of: Yld_Harm = the clean dry yield x the combine factor; Yld_Level = the clean dry yield
    x the combine factor x L when the grower's weight was used to adjust). None when the cleaning adjusted nothing (no
    combine factor applied, no grower's weight or one used to validate only), for a planter / sprayer file, and when
    the clean shapefile does not hold the column. With it step 6 asks which yield the shapefile for DIFM carries."""
    if kind == "a3" or not clean_shp or not R:
        return None
    try:
        return ed.adjustment_of(R, ed.field_names(clean_shp))
    except Exception:                                    # noqa: BLE001 - a file or record that cannot say: no question
        return None


def difm_yield_of(C: dict, adj: dict | None) -> str:
    """The yield the shapefile for DIFM of a cleaning carries, 'monitor' (3-sigma only) or 'adjusted': 'monitor' when
    the cleaning adjusted nothing (adj None); else the choice of step 6 (C['difm_yield']); else the one its cleaning
    record says was generated (a work opened again keeps the choice); else 'adjusted', the default."""
    if adj is None:
        return "monitor"
    pick = C.get("difm_yield")
    if pick not in ed.YIELDS:
        rec = (C.get("R") or {}).get(DIFM_RECORD)
        pick = rec.get("yield") if isinstance(rec, dict) else None
    return pick if pick in ed.YIELDS else "adjusted"


def difm_note_record(C: dict, W: dict | None, adj: dict | None):
    """The cleaning record (JSON) of a cleaning that adjusted the yield says which shapefile for DIFM was generated
    (the one of the choice of step 6) and what the adjustment was: R['shapefile_for_difm'] = {file, yield, label,
    line, column (of the clean file, in Yld_Vol_Dr), adjustment {column, combine factors, level ...}, other_file}.
    Only that entry of the JSON changes (written through a temporary file). Nothing is recorded for a cleaning that
    adjusted nothing (one file, the monitor's yield), for a write that failed, or when the record cannot be written
    (the session keeps the choice)."""
    R = C.get("R")
    if adj is None or not isinstance(R, dict) or not W or not W.get("zip") or W.get("error"):
        return
    which = "adjusted" if W.get("yield") == "adjusted" else "monitor"
    rec = {"file": os.path.basename(W["zip"]), "yield": which, "label": ed.yield_label(which, adj),
           "line": ed.yield_line(which, adj),
           "column": adj["column"] if which == "adjusted" else adj.get("monitor_column"),
           "adjustment": {k: adj.get(k) for k in ("column", "parts", "combine", "level", "per_machine_level", "what")},
           "other_file": os.path.basename(ed.zip_path_for(C["shp"], which != "adjusted"))}
    if R.get(DIFM_RECORD) == rec:
        return
    R[DIFM_RECORD] = rec
    p = C.get("json")
    if not p or not os.path.isfile(p):
        return
    tmp = os.path.join(os.path.dirname(p), "~difm_record.tmp")
    try:
        with open(p, encoding="utf-8") as fh:
            J = json.load(fh)
        if J.get(DIFM_RECORD) == rec:
            return
        J[DIFM_RECORD] = rec
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(J, fh, indent=1, default=yc._json_default)
        os.replace(tmp, p)
    except (OSError, ValueError):                        # the record is held open or unreadable: the session has it
        pass
    finally:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass


def difm_basis(tag: str, R: dict | None) -> dict:
    """What the import of the file `tag` knows, for the fields of the shapefile for DIFM that its clean file does not
    hold (engine/difm.py import_basis): the weight to volume of the import the cleaning ran with (its record R), when
    that import computed the file's yields with it; the crop it read; and, for an Operations Center export, the field
    and the combines its metadata names (the '-Deere-Metadata.json' beside the file the import read, found again
    under a moved work folder)."""
    D = ss.datasets.get(tag) if tag else None
    IM = D.get("sms_import") if isinstance(D, dict) else None
    p = IM.get("all_readings") if isinstance(IM, dict) else None
    try:
        p = ew.resolve_moved(p, ss.workdir) if p else None
    except Exception:                                    # noqa: BLE001 - no path to look beside: no metadata
        p = None
    return ed.import_basis(R, imported=p)


def write_difm(tag: str, clean_shp: str, R: dict | None, kind: str | None = None, which: str | None = None) -> dict:
    """The clean file of `tag` as a shapefile for DIFM (engine/difm.py), next to its clean shapefile in
    clean_shapefiles/; a harvest in the layout of an SMS shapefile export (write_zip): `which` 'adjusted' (the
    default when the cleaning adjusted the yield, difm_adjustment) writes <clean shapefile>_adjusted_DIFM.zip with the
    adjusted yield, 'monitor' <clean shapefile>_DIFM.zip with the monitor's (3-sigma only; the only one for a cleaning
    that adjusted nothing); a planter / sprayer file (kind 'a3') <clean shapefile>_DIFM.zip with its own columns and
    its dates as dBASE dates (write_applied_zip). A field of the layout that a harvest's clean file does not hold is
    filled from what the file's import knows (difm_basis), else left empty. The clean shapefile itself is never
    touched. Returns the writer's
    result, with error None; when it cannot be written, {zip: None, error, yield} (the cleaning stands and its clean
    shapefile is handed out; a DIFM zip of that name of an earlier cleaning of the file is removed, so that none of
    another cleaning is offered)."""
    R = R or {}
    adj = difm_adjustment(clean_shp, R, kind)
    which = "monitor" if adj is None else (which if which in ed.YIELDS else "adjusted")
    zp = ed.zip_path_for(clean_shp, which == "adjusted")
    src = (ss.datasets.get(tag) or {}).get("source")
    try:
        if kind == "a3":
            W = ed.write_applied_zip(clean_shp, zp, source=src)
        else:
            W = ed.write_zip(clean_shp, zp, source=src, columns=R.get("columns"), map_column=difm_map_column(R),
                             adjustment=adj, adjusted=which == "adjusted", basis=difm_basis(tag, R))
        oc = (ss.datasets.get(tag) or {}).get("one_crop")
        if isinstance(oc, dict) and oc.get("lines"):      # tasks read under another crop than they were logged with
            W["notes"] = list(oc["lines"]) + [n for n in (W.get("notes") or []) if n not in oc["lines"]]
        W["error"] = None
        return W
    except Exception as e:                               # noqa: BLE001 - the cleaning stands without this file
        try:
            if os.path.isfile(zp):
                os.remove(zp)
        except OSError:
            pass
        msg = str(e) if isinstance(e, (ValueError, OSError)) else f"{type(e).__name__}: {e}"
        return {"zip": None, "error": msg, "yield": which, "notes": [], "warnings": []}


def difm_new_cleaning(tag: str, res: dict):
    """A cleaning just made (res, its result): its shapefile for DIFM is written with the default yield (the adjusted
    one when the cleaning adjusted the yield: each new cleaning starts from the default, as its question in step 6),
    the cleaning record says which, and the DIFM zip of the other name, which an earlier cleaning of the file left, is
    removed so that clean_shapefiles/ holds none of another cleaning (it is written again when step 6's choice asks
    for it)."""
    kind = res.get("kind")
    adj = difm_adjustment(res["shp"], res.get("R"), kind)
    which = difm_yield_of(res, adj)
    res["difm"] = write_difm(tag, res["shp"], res.get("R"), kind, which)
    if kind != "a3":
        other = ed.zip_path_for(res["shp"], which != "adjusted")
        try:
            if os.path.isfile(other):
                os.remove(other)
        except OSError:                                  # held open: step 6 writes it again before offering it
            pass
        difm_note_record(res, res["difm"], adj)


def difm_of(tag: str, C: dict) -> dict | None:
    """The shapefile for DIFM of a cleaning (write_difm): for a harvest whose cleaning adjusted the yield the one of
    the choice of step 6 (difm_yield_of: the adjusted yield by default; the other file, when it was written, stays
    where it is). None without a clean shapefile. A cleaning to clean again (C['clean_again']: an older version's, or
    files replaced) gets none: {zip: None, blocked: the reason}. Else its zip when it is there and not older than the
    clean shapefile: the writer's result of this session, or (a work opened again, a choice changed back) the zip read
    back with its warnings (engine/difm.py read_zip, nothing written); else written now (a work cleaned by an earlier
    version of OCED, a clean shapefile changed since, a zip not in this layout or written by an earlier version with
    15 decimals, a choice not written yet). The
    cleaning record is told which one was generated (difm_note_record). A write that failed is not tried again for
    the same clean shapefile and choice until the user asks (step 6's 'Write it again', retry_difm)."""
    if not C.get("shp") or not os.path.exists(C["shp"]):
        return None
    if C.get("clean_again"):
        return {"zip": None, "error": None, "blocked": C["clean_again"], "notes": [], "warnings": []}
    a3_ = C.get("kind") == "a3"
    R = C.get("R") or {}
    adj = difm_adjustment(C["shp"], R, C.get("kind"))
    which = difm_yield_of(C, adj)
    zp = ed.zip_path_for(C["shp"], which == "adjusted")
    base = os.path.splitext(C["shp"])[0]
    newest = max(mtime(base + e) for e in (".shp", ".shx", ".dbf"))
    W = C.get("difm")
    if W and W.get("error") and W.get("for") == newest and W.get("yield", which) == which:
        return W                                             # failed on this clean shapefile already
    if os.path.isfile(zp) and mtime(zp) >= newest:
        if W and W.get("zip") == zp and W.get("error") is None:
            difm_note_record(C, W, adj)
            return W
        try:
            W = ed.read_zip(zp, applied=a3_, map_column=None if a3_ else difm_map_column(R),
                            columns=R.get("columns"), adjustment=adj, adjusted=which == "adjusted")
            W["error"] = None
            C["difm"] = W
            difm_note_record(C, W, adj)
            return W
        except ValueError:                               # not this layout (another version's zip): written again
            pass
    W = write_difm(tag, C["shp"], C.get("R"), C.get("kind"), which)
    W["for"] = newest
    C["difm"] = W
    difm_note_record(C, W, adj)
    return W


def difm_question(tag: str, C: dict) -> dict | None:
    """Step 6, where the shapefile for DIFM of a harvest file is generated: when its cleaning adjusted the yield (a
    combine factor applied and / or the grower's weight used to adjust), the choice of the yield the file carries,
    3-sigma only (the monitor's) or the adjusted one (the default); the answer is kept in C['difm_yield'] (difm_of
    then writes or shows that file). No question, and None, for a cleaning that adjusted nothing, a planter / sprayer
    file and a cleaning to clean again. The question is keyed by the cleaning (the clean file's time), so each new
    cleaning starts from the default; a work opened again starts from the choice its cleaning record holds. Returns
    the adjustment (difm_adjustment)."""
    if C.get("clean_again") or not C.get("shp") or not os.path.exists(C["shp"]):
        return None
    adj = difm_adjustment(C["shp"], C.get("R"), C.get("kind"))
    if adj is None:
        C.pop("difm_yield", None)
        return None
    opts = ["monitor", "adjusted"]
    C["difm_yield"] = st.radio(
        "Shapefile for DIFM: which yield does it carry?", opts, index=opts.index(difm_yield_of(C, adj)),
        format_func=lambda k: ed.yield_label(k, adj), horizontal=True,
        key=f"difm_y_{file_key(tag)}_{key_of(str(mtime(C['shp'])))}",
        help="The cleaning adjusted the yield: " + adj["what"] + ". Adjusted: the file DIFM reads carries that yield. "
             "3-sigma only: the monitor's yield as cleaned. Each choice has its own file name (About the file for "
             "DIFM).")
    return adj


def retry_difm(tag: str):
    """'Write it again' (a callback): the failed write of the shapefile for DIFM of `tag` is forgotten, so that step 6
    writes it on this run."""
    C = (ss.get("cleaned") or {}).get(tag)
    if C:
        C.pop("difm", None)


def raised_by_oced(e: BaseException) -> bool:
    """Whether an exception was raised by a 'raise' statement of OCED's own code (app/ or engine/: a plain message for
    the user) rather than inside a library (numpy, pandas ...) or by an operation OCED's code made (int(NaN), arrays
    of two lengths, max([]), an unpacking ...): a ValueError of that kind is a defect, shown with its traceback. A
    builtin or a numpy operation raises from C, without a frame of its own, so its last frame is the OCED line that
    called it: what tells them apart is the instruction that raised (RAISE_VARARGS), not the file."""
    import dis
    import linecache
    tb, last = e.__traceback__, None
    while tb is not None:
        last, tb = tb, tb.tb_next
    if last is None:
        return True
    code = last.tb_frame.f_code
    f = os.path.normcase(os.path.abspath(code.co_filename))
    if not any(f.startswith(os.path.normcase(os.path.join(ROOT, d)) + os.sep) for d in ("app", "engine")):
        return False
    try:
        op = next((i.opname for i in dis.get_instructions(code) if i.offset == last.tb_lasti), None)
    except Exception:                                        # noqa: BLE001 - then the source line tells
        op = None
    if op is not None:
        return op == "RAISE_VARARGS"
    return linecache.getline(code.co_filename, last.tb_lineno).lstrip().startswith("raise")


class FileInUse(ValueError):
    """A file the cleaning must replace is held open by another program, or another tab is cleaning the same file."""


LOCK_NAME, LOCK_STALE_S = ".oced_cleaning.lock", 3 * 3600.0


def pid_alive(pid: int) -> bool:
    """Whether a process with this id runs on this computer (Windows: OpenProcess + GetExitCodeProcess; elsewhere
    signal 0). True when it cannot be told, so that a lock is only dropped when its process is surely gone."""
    if pid <= 0:
        return False
    if os.name == "nt":
        try:
            import ctypes
            k32 = ctypes.windll.kernel32
            h = k32.OpenProcess(0x1000, False, int(pid))         # PROCESS_QUERY_LIMITED_INFORMATION
            if not h:
                return ctypes.GetLastError() == 5                # access denied: it exists
            try:
                code = ctypes.c_ulong()
                ok = k32.GetExitCodeProcess(h, ctypes.byref(code))
                return not ok or code.value == 259               # STILL_ACTIVE
            finally:
                k32.CloseHandle(h)
        except Exception:                                    # pragma: no cover
            return True
    try:
        os.kill(int(pid), 0)
    except ProcessLookupError:
        return False
    except OSError:                                          # pragma: no cover - exists, not ours
        return True
    return True


def lock_is_stale(p: str) -> bool:
    """A cleaning lock left by a run that can no longer be running: older than LOCK_STALE_S, written by another start
    of this app's server (its window was closed during a cleaning), or by a process that is gone (a crash, a power
    loss). A lock of this server is a cleaning in another tab of it: not stale."""
    try:
        if dt.datetime.now().timestamp() - os.path.getmtime(p) > LOCK_STALE_S:
            return True
        with open(p, encoding="utf-8") as fh:
            txt = fh.read().strip()
    except OSError:
        return False
    parts = txt.split(" ", 1)
    try:
        pid = int(parts[0])
    except ValueError:
        return False                                         # being written this moment (or not ours): wait
    if pid == os.getpid():
        return len(parts) > 1 and parts[1].strip() != server_token().split(" ", 1)[1]
    return not pid_alive(pid)


WIN_PATH_MAX = 259               # the longest path Windows opens without long-path support. A constant, also on a
                                 # computer where long paths are turned on: OCED's outputs must open in Explorer, SMS
                                 # and QGIS on any computer, and PATH_LIMIT (250, the budget of every path this app
                                 # writes) rests on the same limit
REOPEN_ADVICE = "Open the raw data again (step 1): a new work gets a short folder and file name."


class PathTooLong(ValueError):
    """A file the cleaning writes or replaces would sit on a path longer than Windows opens."""


def _too_long(e: OSError, *paths) -> bool:
    """Whether `e` comes from a path past what Windows opens (not from a file held open by another program)."""
    if isinstance(e, PermissionError) or getattr(e, "winerror", None) in (5, 32, 33):
        return False
    return (getattr(e, "winerror", None) == 206 or "too long" in str(e).lower()
            or any(len(os.path.abspath(q)) > WIN_PATH_MAX for q in paths))


def _long_path_msg(p: str, what: str, advice: str | None = None) -> str:
    """'<what> would be N characters long, over the 259 Windows opens (<path>).' and what to do: `advice`, else
    REOPEN_ADVICE."""
    q = os.path.abspath(p)
    return (f"{what} would be {len(q)} characters long, over the {WIN_PATH_MAX} Windows opens ({q}). "
            + (REOPEN_ADVICE if advice is None else advice))


def _new_work_len(workdir: str) -> int:
    """How long the folder of a new work of the same input would be (Open in step 1): WORKSPACE, the time stamp
    (YYYYmmdd-HHMMSS_) and as much of the input's name as the name of `workdir` holds, WORK_FOLDER_CHARS at most."""
    name = len(os.path.basename(os.path.abspath(workdir))) - 16
    return len(os.path.join(os.path.abspath(WORKSPACE), "")) + 16 + min(max(name, 1), WORK_FOLDER_CHARS)


def clean_depth(wd_len: int, n: int, harvest: bool = True) -> int:
    """The longest path a cleaning of a file whose tag has n characters writes or moves in a work folder of wd_len
    characters, a cleaning again included (cleaning_guard.deepest): its report, clean/<tag>/<tag> + LONGEST_OUTPUT (a
    harvest file) or + engine/clean/applied3s.py REPORT_SUFFIX (an as-applied file), the name publish_set moves the
    clean set handed out to, clean_shapefiles/<tag>_sms3s_clean (_3s_clean) + its longest extension + .bak, and its
    shapefile for DIFM (engine/difm.py, written under a shorter temporary name): for a harvest file the longer of its
    two names, clean_shapefiles/<tag>_sms3s_clean_adjusted_DIFM.zip (the adjusted yield; whether a cleaning adjusts
    it is only known once it ran), for an as-applied file <tag>_3s_clean_DIFM.zip."""
    report = len(os.sep + "clean" + os.sep + os.sep) + 2 * n + len(LONGEST_OUTPUT if harvest else a3.REPORT_SUFFIX)
    bak = (len(os.sep + "clean_shapefiles" + os.sep) + n + len("_sms3s_clean" if harvest else "_3s_clean")
           + max(len(e) for e in tuple(er.SHP_EXTS) + (".zip",)) + len(".bak"))
    difm = len(os.sep + "clean_shapefiles" + os.sep) + n + len("_sms3s_clean_adjusted_DIFM.zip" if harvest else
                                                                "_3s_clean_DIFM.zip")
    return wd_len + max(report, bak, difm)


def clean_tag_room(wd_len: int, harvest: bool = True) -> int:
    """The most characters a file's tag may have for the file to be cleaned, and cleaned again, in a work folder of
    wd_len characters (clean_depth within WIN_PATH_MAX); 0 when no tag fits."""
    return max((n for n in range(1, 61) if clean_depth(wd_len, n, harvest) <= WIN_PATH_MAX), default=0)


def workspace_room() -> int:
    """The longest workspace folder in which any new work can clean, and clean again, a harvest file whose tag has
    TAG_FLOOR characters (the most tag_budget gives in a folder that deep): clean_depth within WIN_PATH_MAX for a work
    folder name of the full 16 + WORK_FOLDER_CHARS characters."""
    return WIN_PATH_MAX - (1 + 16 + WORK_FOLDER_CHARS) - clean_depth(0, TAG_FLOOR)


def workspace_advice(room: int | None = None, what: str = "a cleaning", as_deep: bool = True) -> str:
    """What to do when the workspace folder itself is too deep (a new work in it would be as deep): a shorter
    workspace (of at most `room` characters, default workspace_room) through the environment variable OCED_WORKSPACE,
    which OCED reads when it starts (WORKSPACE), or, when the workspace is the 'workspace' folder inside OCED's own
    folder, OCED installed closer to the drive's root. setx changes the programs started after it, not the Command
    Prompt it is typed in, so OCED is started again from Explorer or a new window. The saved works (list_works) and
    cn1_card_names.json (write_native's registry) are read from WORKSPACE: they stay in the old folder unless moved.
    as_deep False leaves out that a new work would be as deep (when the caller has just said to open the data
    again)."""
    ws = os.path.abspath(WORKSPACE)
    env = bool(os.environ.get("OCED_WORKSPACE"))
    how = ("set OCED_WORKSPACE to a short folder (in a Command Prompt: setx OCED_WORKSPACE C:\\OCED_work; setx reaches "
           "the programs started after it, not that Command Prompt), close OCED's black window, start OCED again with "
           "a double click on run_oced.bat (or from a new Command Prompt) and open the raw data again (step 1)")
    keep = (f" The saved works and cn1_card_names.json (the Case IH card names already given, so that none is given "
            f"twice) stay in {ws}: to keep them, move them into the new folder while OCED is closed.")
    return (f"The workspace folder {ws} is {len(ws)} characters long ("
            + ("set by the environment variable OCED_WORKSPACE" if env else
               "the folder 'workspace' inside OCED's folder")
            + ("): a new work in it would be as deep, and " if as_deep else "): ")
            + f"{what} needs a workspace folder of at most "
              f"{workspace_room() if room is None else room} characters. "
            + ("To move it, " + how + "." if env else
               "To give OCED a shorter one, " + how + "; or install OCED in a folder closer to the drive's root "
               "(INSTALAR.txt).") + keep)


def deep_work_msg(workdir: str | None, files: dict | None = None) -> str:
    """Step 1, before anything is cleaned: '' when every file of the work, `files` ({tag: True for a harvest file,
    False for an as-applied one}), can be cleaned and cleaned again in the work folder `workdir` (clean_depth within
    WIN_PATH_MAX); before any file is extracted, when a harvest file whose tag has TAG_FLOOR characters can (the most
    tag_budget gives in a folder that deep; where it gives more, every file fits). Else the warning: the longest names
    of each kind that can be (clean_tag_room), the files of the work that are longer, and what to do: open the raw
    data again when a new work fits them (its tags at most TAG_FLOOR characters, as in cleaning_guard.advice), else a
    shorter workspace."""
    if not workdir:
        return ""
    wd = os.path.abspath(workdir)
    n = len(wd)
    bad = {t: h for t, h in (dict(files or {}) or {"x" * TAG_FLOOR: True}).items()
           if clean_depth(n, len(t), h) > WIN_PATH_MAX}
    if not bad:
        return ""
    k_h, k_a = clean_tag_room(n, True), clean_tag_room(n, False)       # k_a >= k_h: an as-applied set is shorter
    room = ("No file can be cleaned and cleaned again in it." if not k_a else
            "In it no harvest file can be cleaned and cleaned again, and an as-applied file only when its name has at "
            f"most {k_a} characters." if not k_h else
            f"In it a file can be cleaned and cleaned again only when its name has at most {k_h} characters (an "
            f"as-applied file: {k_a}).")
    names = sorted(bad, key=str.casefold)
    which = (f" {'The file' if len(names) == 1 else 'The files'} {', '.join(names)} of this work "
             f"{'is' if len(names) == 1 else 'are'} longer." if files else "")
    fits = all(clean_depth(_new_work_len(wd), min(len(t), TAG_FLOOR), h) <= WIN_PATH_MAX for t, h in bad.items())
    return (f"This work's folder is {n} characters long, and Windows opens a path of at most {WIN_PATH_MAX} "
            f"characters. {room}{which} " + (REOPEN_ADVICE if fits else workspace_advice()))


def _held_open(paths, advice: str | None = None) -> str | None:
    """The first of `paths` that another program holds open (Windows refuses to rename it), else None. The trial
    rename never lengthens a path past what Windows opens (a short name in the same folder then); a path that is too
    long raises PathTooLong (with the length of the path that is: the file's own, or the short name's when the folder
    is too deep even for it; `advice` = what to do, else REOPEN_ADVICE) instead of being reported as held open. A
    file that cannot be renamed back raises FileInUse with both its names (it is left under the check's name)."""
    for p in paths:
        if not os.path.isfile(p):
            continue
        tmp = p + ".oced_chk"
        if len(os.path.abspath(tmp)) > WIN_PATH_MAX:
            tmp = os.path.join(os.path.dirname(p),
                               "~" + hashlib.md5(os.path.basename(p).encode("utf-8")).hexdigest()[:8] + ".chk")
        try:
            os.replace(p, tmp)
        except OSError as e:
            if _too_long(e, p, tmp):
                if len(os.path.abspath(p)) > WIN_PATH_MAX:
                    raise PathTooLong("Nothing was changed: "
                                      + _long_path_msg(p, os.path.basename(p), advice)) from None
                raise PathTooLong(f"Nothing was changed: {os.path.basename(p)} cannot be checked for another program "
                                  f"holding it open: the check renames it for a moment, to {os.path.basename(tmp)} in "
                                  "its folder, and that path" + _long_path_msg(tmp, "", advice)) from None
            return p
        try:
            os.replace(tmp, p)
        except OSError:
            try:
                os.replace(tmp, p)                       # once more: a program that opened it may have let go
            except OSError:
                raise FileInUse(f"{os.path.basename(p)} was renamed for a moment, to {os.path.basename(tmp)}, to check "
                                "that no other program holds it open, and could not be renamed back (a program "
                                "opened it in that moment?). The cleaning did not run. Close that program, rename "
                                f"{os.path.abspath(tmp)} back to {os.path.basename(p)}, then clean again.") from None
    return None


class cleaning_guard:
    """Around one cleaning of `tag`: a lock file in its clean folder (a second tab cleaning the same file of the same
    work is refused instead of mixing two runs' outputs) and, before the engine runs, a check that none of the
    previous run's outputs (clean/<tag>/ and the published sets of `stems`) is held open by another program, so that
    nothing is half-replaced. Before anything, every path the cleaning will write or move must be within what Windows
    opens (deepest): `longest` is the longest name this kind of cleaning writes in clean/<tag>/ after the tag
    (LONGEST_OUTPUT for a harvest, engine/clean/applied3s.py REPORT_SUFFIX for an as-applied file); `files` are
    single files the cleaning writes or replaces besides the sets of `stems` (the shapefile for DIFM). Yields
    the state of guarded_log."""

    def __init__(self, tag: str, out: str, stems, longest: str = LONGEST_OUTPUT, files=()):
        self.tag, self.out, self.stems, self.longest, self.lock = tag, out, list(stems), longest, None
        self.files = list(files)

    def deepest(self) -> list:
        """The paths of this cleaning nearest to WIN_PATH_MAX, as (path, what it is, how often the tag is in it below
        the work folder): the report (the longest name of clean/<tag>/), the clean shapefile handed out and, for each
        file of the set handed out now, the name publish_set moves it aside to while the new set replaces it, and the
        single files (`files`)."""
        k = 2 if os.path.basename(os.path.normpath(self.out)) == self.tag else 1
        out = [(os.path.join(self.out, self.tag + self.longest), "its report", k)]
        for s in self.stems:
            k = 1 if os.path.basename(s).startswith(self.tag) else 0
            out.append((s + ".shp", "its clean shapefile", k))
            out += [(s + e + ".bak", f"the clean shapefile handed out now is moved aside while the new one replaces "
                                     f"it, to {os.path.basename(s + e)}.bak, which", k)
                    for e in tuple(er.SHP_EXTS) + (".zip",) if os.path.exists(s + e)]
        out += [(f, f"its {os.path.basename(f)}", 1 if os.path.basename(f).startswith(self.tag) else 0)
                for f in self.files]
        return out

    def advice(self) -> str:
        """What to do about a path that is too long: open the raw data again when a new work (its folder in
        WORKSPACE, the tag at most TAG_FLOOR characters) brings every path of deepest() within WIN_PATH_MAX; else a
        shorter workspace (workspace_advice)."""
        wd = os.path.dirname(os.path.dirname(os.path.abspath(self.out)))          # out = <work>/clean/<tag>
        cut = max(0, len(self.tag) - TAG_FLOOR)
        new = [_new_work_len(wd) + len(os.path.abspath(p)) - len(wd) - k * cut for p, _, k in self.deepest()]
        return REOPEN_ADVICE if max(new) <= WIN_PATH_MAX else workspace_advice()

    def __enter__(self):
        for p, what, _ in self.deepest():
            if len(os.path.abspath(p)) > WIN_PATH_MAX:      # e.g. a work saved by 0.2.0 with a long file name
                raise PathTooLong("not cleaned, nothing was changed: " + _long_path_msg(p, what, self.advice()))
        os.makedirs(self.out, exist_ok=True)
        p = os.path.join(self.out, LOCK_NAME)
        try:
            if os.path.exists(p) and lock_is_stale(p):
                os.remove(p)                             # left by a run that never finished
            fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            raise FileInUse(f"{self.tag} is being cleaned in another tab or window of this work: wait for it to "
                            "finish, then open the work again (Saved works)") from None
        os.write(fd, server_token().encode())
        os.close(fd)
        self.lock = p
        olds = [os.path.join(self.out, n) for n in os.listdir(self.out) if n != LOCK_NAME]
        olds += [s + e for s in self.stems for e in tuple(er.SHP_EXTS) + (".zip",)] + self.files
        try:
            held = _held_open(olds, self.advice())
        except BaseException:                            # too long, or a file the check could not rename back
            self._unlock()
            raise
        if held:
            self._unlock()
            raise FileInUse(f"{os.path.basename(held)} is open in another program (QGIS, a spreadsheet, SMS, a PDF "
                            "viewer ...): close it and clean again. Nothing was changed: the previous cleaning's "
                            "files are as they were.")
        return {"exc": None}

    def _unlock(self):
        if self.lock:
            try:
                os.remove(self.lock)
            except OSError:
                pass
            self.lock = None

    def __exit__(self, *exc):
        self._unlock()
        return False


def guarded_log(log, state: dict):
    """The engine's log through `log` (the status box), which a click on the page cannot interrupt: Streamlit stops a
    run at its next call when another widget changed (a rerun request), and that call is inside the engine while it
    writes its outputs. The first such stop is kept in state['exc'] and raised again by finish_cleaning, once every
    output is written and published."""
    def f(m):
        if state.get("exc") is None:
            try:
                log(m)
            except (KeyboardInterrupt, SystemExit):
                raise
            except BaseException as e:                   # Streamlit's rerun / stop request
                state["exc"] = e
    return f


def finish_cleaning(tag: str, res: dict, state: dict) -> dict:
    """The result of a finished cleaning; when the page asked for a new run while it was running, the result is
    kept and saved first, then the run is let go."""
    if state.get("exc") is not None:
        ss.cleaned[tag] = res
        save_current(quiet=True)
        raise state["exc"]
    return res


def publish_set(src_stem: str, dst_stem: str, exts, then=None):
    """Publishes the files src_stem + ext as dst_stem + ext (the clean shapefile set in clean_shapefiles/, its zip
    included), all or none: the files there now are first moved aside (.bak); when one of them is held open by
    another program, those already moved come back and FileInUse says which file to close. `then` (writing the zip,
    trimming the .dbf) runs on the new set; any failure puts the previous set back."""
    exts = tuple(dict.fromkeys(exts))                   # each extension once (a caller may name the .zip itself)
    every = tuple(dict.fromkeys(exts + (".zip",)))
    olds = [dst_stem + e for e in every if os.path.exists(dst_stem + e)]
    moved = []
    for p in olds:
        try:
            os.replace(p, p + ".bak")
            moved.append(p)
        except OSError as e:
            for q in reversed(moved):
                os.replace(q + ".bak", q)
            if _too_long(e, p, p + ".bak"):
                raise PathTooLong("the cleaning ran (its report and records are in clean/), but the clean shapefile "
                                  "handed out is still the previous one: "
                                  + _long_path_msg(p + ".bak", os.path.basename(p) + ".bak")) from None
            raise FileInUse(f"{os.path.basename(p)} is open in another program: close it and clean again. The "
                            "cleaning ran (its report and records are in clean/), but the clean shapefile handed out "
                            "is still the previous one.") from None
    try:
        for e in exts:
            if os.path.exists(src_stem + e):
                shutil.copyfile(src_stem + e, dst_stem + e)
        if then is not None:
            then()
    except BaseException:
        for e in every:                                  # the new set, part written: out, the previous one back
            if os.path.exists(dst_stem + e):
                try:
                    os.remove(dst_stem + e)
                except OSError:
                    pass
        for q in moved:
            try:
                os.replace(q + ".bak", q)
            except OSError:
                pass
        raise
    for q in moved:
        try:
            os.remove(q + ".bak")
        except OSError:
            pass


def refresh_boundary(tag: str):
    """The boundary of `tag` read again just before a cleaning, so that the box, the outline on the clean maps and the
    'settings changed' check describe the file the engine clips to (it may have been edited on disk since Use)."""
    B = ss.boundary.get(tag)
    FB = field_boundary()
    if not B and FB and boundary_fingerprint(FB["path"]) != FB.get("fingerprint"):
        # the work's field boundary (step 1) edited on disk since Use: read again (its polygons chosen again)
        try:
            use_field_boundary(("path", FB["path"]))
        except Exception:                                # noqa: BLE001 - the box says it cannot be read
            pass
    if not B or B.get("needs_choice") or not os.path.exists(B.get("path") or ""):
        return
    nb = load_boundary(tag, ("path", B["path"]), B.get("feature") or None)
    if not nb.get("fields"):
        nb["fields"] = B.get("fields") or []
    ss.boundary[tag] = nb


# ------------------------------------------------------------------------------------------------ as-applied 3-sigma
A3_KEYS = ("attributes", "repeat", "min_value", "k_sd", "max_passes", "group_by", "clip")


def a3_defaults(op: dict) -> dict:
    """The 3-sigma settings a planter / sprayer file starts with: the applied rate (the first one found) and the
    speed, the rate as the main attribute, readings with no product (rate <= 0) removed at import."""
    attrs = op["rates"][:1] + ([op["speed"]] if op.get("speed") else [])
    return {"attributes": attrs, "repeat": op["rates"][0] if op["rates"] else (attrs[0] if attrs else None),
            "min_value": 0.0, "k_sd": float(a3.DEFAULTS["k_sd"]), "max_passes": int(a3.DEFAULTS["max_passes"]),
            "group_by": "auto", "clip": True}


def swath_passes_of(S) -> int:
    """The passes of Optimize Swath Widths a dict of SMS 3-sigma settings holds (1 to sms.SWATH_PASSES_MAX); the
    default, 1, when it holds none or no such number (settings kept before the passes had a control on the screen:
    every cleaning the app made then ran one pass)."""
    try:
        v = int((S or {}).get("swath_passes"))
    except (TypeError, ValueError, AttributeError):
        return int(sms.DEFAULTS["swath_passes"])
    return v if 1 <= v <= sms.SWATH_PASSES_MAX else int(sms.DEFAULTS["swath_passes"])


def sset_for(tag: str) -> dict:
    """The cleaning settings of one file: the SMS sequence of the harvest panel for a yield file, the file's own
    3-sigma settings for any other (its panel's, else the defaults of its columns)."""
    D = ss.datasets[tag]
    if D.get("yield", True):
        S = dict(ss.get("smsset") or {k: sms.DEFAULTS[k] for k in SMS_SET_KEYS})
        S["swath_passes"] = swath_passes_of(S)           # settings kept before the passes had a control: 1
        return S
    if tag in ss.a3set:
        return dict(ss.a3set[tag])
    df = read_points(D["shp"], mtime(D["shp"]))
    return a3_defaults(a3.detect_operation([c for c in df.columns if c not in ("lon", "lat")], df))


def a3_panel(tag: str, op: dict, df: pd.DataFrame) -> dict:
    """The 3-sigma settings of a planter / sprayer / other point file (each file keeps its own)."""
    TKa = file_key(tag)
    P = ss.a3set.get(tag) or a3_defaults(op)
    nums = [c for c in df.columns if c not in ("lon", "lat") and c not in HIDDEN
            and pd.api.types.is_numeric_dtype(df[c]) and df[c].nunique(dropna=True) > 1]
    unit = lambda c: op["units"].get(c) or (ATTR_INFO.get(c) or ("", "", ""))[1]          # noqa: E731
    lab = lambda c: c + (f" ({unit(c)})" if unit(c) else "")                                # noqa: E731
    with st.container(key="method_panel"):
        attrs = st.multiselect("Attributes to clean with 3-sigma", nums, default=[a for a in P["attributes"] if a in nums],
                               key=f"a3_attrs_{TKa}", format_func=lab, placeholder="choose the attributes ...",
                               help="The applied rate and the speed are the usual pair (SMS filters the speed and the "
                                    "rate). Each one is a 3-sigma step, the speed first.")
        with st.container(horizontal=True, vertical_alignment="bottom"):
            opts = attrs or nums
            cur = P.get("repeat") if P.get("repeat") in opts else (opts[0] if opts else None)
            main = st.selectbox("Main attribute", opts, index=opts.index(cur) if cur in opts else 0,
                                key=f"a3_main_{TKa}", format_func=lab,
                                help="Its 3-sigma runs again while the SD falls by more than 25 % (as SMS does with the "
                                     "yield), and the import minimum applies to it.") if opts else None
            k_sd = st.number_input("k (SD)", 1.0, 6.0, float(P["k_sd"]), 0.5, key=f"a3_k_{TKa}")
            mp = st.number_input("Passes (max)", 1, 10, int(P["max_passes"]), 1, key=f"a3_mp_{TKa}")
            gm = list(a3.GROUP_MODES)
            gb = st.selectbox("Mean and SD per", gm, index=gm.index(P.get("group_by", "auto")), key=f"a3_gb_{TKa}",
                              format_func={"auto": "auto", "product": "product", "dataset": "dataset",
                                           "machine": "machine", "none": "the field"}.get,
                              help="auto: per product when the file names several products (seed and fertilizer "
                                   "in one rate column are cleaned apart), and per machine within each when there "
                                   "are several machines; else per machine when the file holds several machines, "
                                   "else the field.")
        with st.container(horizontal=True, vertical_alignment="bottom"):
            use_min = st.toggle("S0 import minimum", value=P.get("min_value") is not None, key=f"a3_um_{TKa}",
                                help="Remove the readings whose main attribute is at or below the minimum (0 = no "
                                     "product or no seed applied: sections off, the planter raised).")
            mv = st.number_input("Minimum of the main attribute", value=float(P.get("min_value") or 0.0), step=1.0,
                                 key=f"a3_mv_{TKa}", disabled=not use_min)
            clip = st.toggle("S1 Clip To Field Boundary", value=bool(P.get("clip", True)), key=f"a3_clip_{TKa}",
                             help="Needs the boundary of the file (below); a file without one is not clipped.")
    if main and main not in attrs:
        attrs = list(attrs) + [main]
    out = {"attributes": list(attrs), "repeat": main, "min_value": float(mv) if use_min else None,
           "k_sd": float(k_sd), "max_passes": int(mp), "group_by": gb, "clip": bool(clip)}
    ss.a3set[tag] = out
    return out


def clean_applied(tag: str, aset: dict, log=lambda m: None) -> dict:
    """The 3-sigma cleaning of a planter / sprayer / other point file (engine/clean/applied3s.py), then its clean
    shapefile in clean_shapefiles/ and next to it the same readings as a shapefile for DIFM, <tag>_3s_clean_DIFM.zip
    (write_difm: its own columns, its dates as dBASE dates)."""
    D = ss.datasets[tag]
    if not aset.get("attributes"):
        raise ValueError("choose the attributes to clean (step 3)")
    refresh_boundary(tag)
    keep_small_area_file(tag)                 # (a small area of 0.3.6: its file out of the folder this cleaning empties)
    out = os.path.join(ss.workdir, "clean", tag)
    cdir = os.path.join(ss.workdir, "clean_shapefiles")
    with cleaning_guard(tag, out, [os.path.join(cdir, f"{tag}_3s_clean")], longest=a3.REPORT_SUFFIX,
                        files=[os.path.join(cdir, f"{tag}_3s_clean" + ed.ZIP_SUFFIX)]) as lg_state:
        log = guarded_log(log, lg_state)
        res = _clean_applied_run(tag, aset, out, cdir, log)
    return finish_cleaning(tag, res, lg_state)


def _clean_applied_run(tag: str, aset: dict, out: str, cdir: str, log) -> dict:
    D = ss.datasets[tag]
    B = boundary_of(tag)
    use_b = B is not None and aset.get("clip", True)
    R = a3.run(D["shp"], out, {k: aset[k] for k in A3_KEYS}, boundary=B["path"] if use_b else None,
               feature=er.feature_setting(B.get("feature")) if use_b else None, tag=tag, log=log,
               inputs_left_out=inputs_left_out_of(D))
    F = R["files"]
    os.makedirs(cdir, exist_ok=True)
    src = os.path.splitext(F["clean_shp"])[0]
    stem = os.path.join(cdir, os.path.basename(src))
    publish_set(src, stem, tuple(er.SHP_EXTS) + (".zip",))
    return {"R": R, "shp": stem + ".shp", "zip": stem + ".zip", "flagged_shp": F.get("flagged_shp"),
            "flagged_zip": F.get("flagged_zip"), "report_pdf": F.get("report_pdf"), "json": F.get("json"),
            "settings": dict(aset), "config": file_config(tag, aset), "adjusted": False, "dropped": [],
            "boundary": B if use_b else None, "kind": "a3", "at": dt.datetime.now().strftime("%H:%M:%S"),
            "difm": write_difm(tag, stem + ".shp", R, "a3")}


def clipped_of(C: dict) -> int:
    """The readings S1 clipped in a cleaning result (SMS: the pre-step + S1; 3-sigma: the S1 row)."""
    R = C["R"]
    if C.get("kind") == "a3":
        return int(next((r["removed"] for r in R["cascade"] if r["filter"] == "S1"), 0))
    return int(((R.get("sms3sigma") or {}).get("clip") or {}).get("sms_clip_equivalent") or 0)


def record_without_level(R: dict, dropped: list) -> dict:
    """'Validate only': the report (PDF) and the cleaning record (JSON) written again for the clean file without the
    leveled yields. The validation (the Level to scale ticket section) stays; the column to map is the monitor's dry
    yield and the final map (a figure of the leveled yield) is left out. Returns the result as written."""
    import copy
    from engine.report.clean_report import make_report
    R2 = copy.deepcopy(R)
    R2["difm_ready_added_columns"] = [c for c in R2.get("difm_ready_added_columns") or [] if c not in dropped]
    MF = ((R2.get("machines") or {}).get("factor_applied") or {}).values()
    R2["yield_column_for_difm"] = ("Yld_Harm" if ("Yld_Harm" in R2["difm_ready_added_columns"]
                                                and any(abs(float(v) - 1) > 1e-9 for v in MF))
                                   else (R2.get("columns") or {}).get("yield") or "Yld_Vol_Dr")
    for k in ("level_column_for_difm", "level_symmetric_column_for_difm", "final_map"):
        R2.pop(k, None)
    figs = (R2.get("files") or {}).get("figures") or {}
    figs.pop("final", None)
    R2.setdefault("notes", []).append(
        "OCED, validate only: the grower's weight validates the monitor's total; the clean shapefile keeps the "
        "monitor's yields and leaves out the leveled columns (" + ", ".join(dropped) + ")")
    R2["oced"] = {"grower_use": "validate", "columns_left_out": list(dropped)}
    F = R2.get("files") or {}
    if F.get("report_pdf"):
        make_report(R2, F["report_pdf"])
    if F.get("json"):
        with open(F["json"], "w", encoding="utf-8") as fh:
            json.dump(R2, fh, indent=1, default=yc._json_default)
    return R2


# ------------------------------------------------------------------------------------------------ saved works
# (SMS_WIDGET_KEYS, the widgets of step 3's SMS 3-sigma settings, is defined with WORK_PER_FILE_KEYS: _forget_work)
# the SMS 3-sigma settings of the harvest panel (sset): what one cleaning of a yield file runs with
SMS_SET_KEYS = ("k_sd", "group_by", "max_yield_passes", "min_yield", "clip", "swath", "speed", "moisture", "yield",
                "filter_order", "swath_scope", "swath_bias", "swath_passes")


def default_work_name() -> str:
    """The name a work gets until the user types one: its file on screen (the tag, e.g. the field and season of a
    card), with '+N' for its other files; else the name of its folder."""
    tags = list(ss.get("datasets") or {})
    if tags:
        a = ss.get("active") if ss.get("active") in tags else tags[0]
        return a + (f" +{len(tags) - 1}" if len(tags) > 1 else "")
    return ew.folder_name(ss.workdir) if ss.get("workdir") else "work"


def request_save():
    """Save (a callback, which runs before the page): the save itself waits until the page has read every setting
    of the file on screen in this run (save_requested), so that a value typed just before the click is saved too."""
    ss.save_request = True


def save_requested():
    """Runs the save asked for by the Save button, once the settings of this run are complete."""
    if ss.pop("save_request", False):
        save_current()


def work_record(name: str | None = None) -> dict:
    """The current work as a saved-work record (engine/works.py); the creation time of an earlier save is kept. A file
    set aside when the work was opened (its points away: ss.away) is written back as it was saved, with its cleaning,
    grower's data, boundary and settings, in its place among the files."""
    prev = ew.load_work(ss.workdir) if os.path.exists(ew.work_path(ss.workdir)) else None
    away = {t: A for t, A in (ss.get("away") or {}).items() if t not in ss.datasets}
    ds = {t: (ss.datasets[t] if t in ss.datasets else away[t]["dataset"]) for t in (ss.get("away_order") or [])
          if t in ss.datasets or t in away}
    ds.update({t: D for t, D in ss.datasets.items() if t not in ds})
    ds.update({t: A["dataset"] for t, A in away.items() if t not in ds})

    def merged(cur, k):
        return {**(cur or {}), **{t: A[k] for t, A in away.items() if k in A}}
    rec = ew.make_record(ss.workdir, name or ss.get("work_name") or default_work_name(),
                          input_label=ss.get("input_label"), active=ss.active, datasets=ds,
                          boundary=merged(ss.boundary, "boundary"), grower=merged(ss.grower, "grower"),
                          smsset=ss.get("smsset"), a3set=merged(ss.a3set, "a3set"),
                          cleaned=merged(ss.cleaned, "cleaned"), app_version=VERSION,
                          created=(prev or {}).get("created"), combines=merged(ss.get("cfset") or {}, "combines"),
                          inputs_left_out=ss.get("left_out") or [], field_files=ff(),
                          small_area=merged(ss.get("small_area") or {}, "small_area"))
    PA = plot_area_record(away)
    if PA:                               # 0.4.0: written only when a file has one (an older work's record unchanged)
        rec["plot_area"] = PA
    return rec


def save_current(quiet: bool = False, even_empty: bool = False):
    """Saves the current work into its work folder (oced_work.json). quiet: the automatic save after an extraction
    or a cleaning (a failure is only a toast). A work whose files are all set aside (ss.away) is saved too; even_empty:
    also one left with no file (its last file set aside removed from it)."""
    if not ss.get("workdir") or not (ss.datasets or ss.get("away") or even_empty):
        return
    try:
        ew.save_work(ss.workdir, work_record())
        ss.work_saved = ss.workdir
        ss.work_saved_at = dt.datetime.now().strftime("%H:%M")
        if not quiet:
            st.toast(f"Saved: {ss.get('work_name') or default_work_name()}", icon=":material/save:")
    except OSError as e:
        st.toast(f"The work could not be saved ({_error_reason(e)})", icon=":material/error:")


class _Held:
    """An uploaded file kept as bytes in the session (step 1's plot boundary): the uploader empties when its tab
    closes, step 5's Measure writes it into the work as the upload itself would be (small_area_files). (Defined
    before the sidebar, whose Open of a saved work reads one back: restore_plot_area.)"""

    def __init__(self, name: str, data: bytes):
        self.name, self._b = name, bytes(data)

    def getbuffer(self):
        return memoryview(self._b)


HELD_UP = "_held_up"   # session: {uploader key: [_Held]}: the small files chosen in an uploader and not yet used


def _hold_upload(key: str):
    """on_change of a held uploader: the files chosen in it kept as bytes under its key (none: forgotten). The
    callback runs only for the user's own change, never for the uploader drawn again empty after a change of tab."""
    v = ss.get(key)
    H = ss.setdefault(HELD_UP, {})
    files = [f for f in (v if isinstance(v, list) else [v]) if f is not None] if v else []
    if files:
        H[key] = [_Held(os.path.basename(f.name), f.getbuffer()) for f in files]
    else:
        H.pop(key, None)


def held_uploader(label: str, key: str, **kw) -> list:
    """A file uploader for small files (a field boundary, a zone map) whose files wait for Use or Open over a change of
    step: Streamlit empties an uploader whose tab is closed, so its files are held as bytes in the session (HELD_UP,
    as step 1's plot boundary in ss.plot_area) and given back while it shows none, with a line saying so and a Clear.
    A new key (the panel's nonce after Use, Open or Start over) starts without any. Returns the files in use (the
    uploader's, else the held ones; [] for none). Never for the raw data, which can be gigabytes."""
    up = st.file_uploader(label, accept_multiple_files=True, key=key, on_change=_hold_upload, args=(key,), **kw)
    H = ss.setdefault(HELD_UP, {})
    for k in [k for k in H if k != key and k.rsplit("_", 1)[0] == key.rsplit("_", 1)[0]]:
        H.pop(k, None)                                   # of an earlier nonce of this uploader: given up
    if up:
        if [f.name for f in H.get(key) or []] != [os.path.basename(f.name) for f in up]:
            _hold_upload(key)                            # an upload the callback did not see
        return list(up)
    held = H.get(key) or []
    if held:
        with st.container(horizontal=True, vertical_alignment="center"):
            st.caption(":material/attach_file: Chosen before and waiting: **"
                       + html.escape(", ".join(f.name for f in held)) + "**",
                       help="The files chosen here earlier, held while another step was open. Use (or, before the "
                            "data is opened, Open) takes them while the path box beside is empty; with a path typed "
                            "too, it takes neither and asks you to Clear these or empty the path. Choosing other "
                            "files replaces them.")
            if st.button("Clear", key=f"{key}_clear", type="tertiary", icon=":material/close:"):
                H.pop(key, None)
                st.rerun()
    return list(held)


def seed_key(key: str, value):
    """A widget's value set from plain state once, before the widget is drawn with value=None: an optional number
    box the user can empty (Streamlit's number_input drawn with a value puts that value back when it is emptied), and
    seeded again from that state when it comes back after a change of step (its widget state dropped)."""
    if key not in ss:
        ss[key] = value


def held_files(key: str) -> list:
    """The files held for the uploader `key` (held_uploader), [] for none."""
    return list((ss.get(HELD_UP) or {}).get(key) or [])


def drop_held(prefix: str):
    """The files held for the uploaders whose key starts with `prefix` forgotten (used, or the work started over)."""
    H = ss.get(HELD_UP) or {}
    for k in [k for k in H if str(k).startswith(prefix)]:
        H.pop(k, None)


def held_and_path(key: str, path) -> bool:
    """True when the uploader `key` shows no file, files chosen in it earlier are held (the 'Chosen before and
    waiting' line) and a path is typed beside it: Use / Open then take neither (held_path_msg), as Open does for the
    raw data given both ways. A file in the uploader itself with a path typed is taken as before (the upload)."""
    return not ss.get(key) and bool(held_files(key)) and bool(str(path or "").strip())


def held_path_msg(what: str, then: str) -> str:
    """The one line of held_and_path: what = the slot ('the field boundary'), then = the button ('Use', 'Open')."""
    return (f"Both a file waiting and a path are given for {what}: Clear the waiting file or empty the path, "
            f"then {then}")


PA_DIR = "plot_boundary_given"   # <work>/plot_boundary_given/<tag>/: step 1's upload not yet measured, for the save


def plot_area_defaults(A: dict) -> dict:
    """The small area's choices a file takes when step 1 changes none: those of the small area kept with it (A)."""
    return {"method": sarea.method_key(A.get("method") or sarea.DEFAULT_METHOD),
            "cv": float(sarea.cv_value(A.get("cv")) or 0.0), "interior": float(A.get("interior") or 0.0),
            "rule": A.get("rule") if A.get("rule") in sarea.EDGE_RULES else sarea.DEFAULT_RULE}


def plot_area_record(away: dict | None = None) -> dict:
    """Step 1's plot boundary of each file as the work's record keeps it (0.4.0, key 'plot_area'): the polygon file
    given and not yet measured (a path as typed; an upload written into <work>/plot_boundary_given/<tag>/, kept
    relative to the work folder) and the small area's choices (figure, calibration CV, interior cut, edge rule) that
    differ from those the file takes anyway (plot_area_defaults). A file with neither has no entry, so a work with no
    plot boundary given writes the record 0.3.8 wrote. Once measured, the polygon file is the small area kept with
    the file (record 'small_area') and its upload folder here is removed. away: the files set aside (ss.away),
    written back as they were saved."""
    out = {}
    wd = ss.get("workdir")
    for t, P in (ss.get("plot_area") or {}).items():
        if t not in ss.datasets or not isinstance(P, dict):
            continue
        dflt = plot_area_defaults((ss.get("small_area") or {}).get(t) or {})
        e = {k: P[k] for k in ("method", "cv", "interior", "rule") if k in P and P[k] != dflt[k]}
        src = P.get("source")
        if src and src[0] == "path" and str(src[1] or "").strip():
            e.update(source="path", path=str(src[1]), name=P.get("name") or os.path.basename(str(src[1]).strip()))
        elif src and src[0] == "upload" and src[1] and wd:
            d = os.path.join(wd, PA_DIR, t)
            try:
                shutil.rmtree(d, ignore_errors=True)
                os.makedirs(d, exist_ok=True)
                names = []
                for f in src[1]:
                    n = os.path.basename(f.name)
                    with open(os.path.join(d, n), "wb") as fh:
                        fh.write(f.getbuffer())
                    names.append(n)
                e.update(source="upload", path=ew.relpath(d, wd), files=names,
                         name=P.get("name") or plot_main_name(names) or names[0])
            except OSError:                              # not written: the upload stays in this session only
                pass
        if e:
            out[t] = e
    for t, A in (away or {}).items():                    # a file set aside: its entry as it was saved
        if isinstance(A.get("plot_area"), dict) and t not in out:
            out[t] = A["plot_area"]
    G = os.path.join(wd, PA_DIR) if wd else None
    if G and os.path.isdir(G):                           # uploads measured, cleared or of files removed: gone
        for n in os.listdir(G):
            if (out.get(n) or {}).get("source") != "upload":
                shutil.rmtree(os.path.join(G, n), ignore_errors=True)
        try:
            os.rmdir(G)                                  # only when empty
        except OSError:
            pass
    return out


def restore_plot_area(rec: dict, wd: str) -> list:
    """A saved work opened (restore_work, after its small areas): step 1's plot boundary of each file as the record
    keeps it (plot_area_record): a path typed again into step 1, an upload read back from the work folder, the
    choices that are valid; a file whose small area is kept opens step 1's polygon file to change. Returns the lines
    for the 'Opened' message (an upload no longer in the work folder)."""
    probs = []
    ss.plot_area = {}
    for t, P in (rec.get("plot_area") or {}).items():
        if not isinstance(P, dict):
            continue
        if t in (ss.get("away") or {}):
            ss.away[t]["plot_area"] = P
            continue
        if t not in ss.datasets:
            continue
        new = {}
        if P.get("method") in sarea.METHODS:
            new["method"] = P["method"]
        if P.get("rule") in sarea.EDGE_RULES:
            new["rule"] = P["rule"]
        for k, hi in (("cv", 50.0), ("interior", 200.0)):    # the ranges of step 1's inputs
            try:
                if k in P and 0.0 <= float(P[k]) <= hi:
                    new[k] = float(P[k])
            except (TypeError, ValueError):
                pass
        TK = file_key(t)
        if P.get("source") == "path" and str(P.get("path") or "").strip():
            new["source"] = ("path", str(P["path"]))
            new["name"] = P.get("name") or os.path.basename(str(P["path"]).strip())
            ss[f"sa_path_{TK}"] = str(P["path"])
        elif P.get("source") == "upload":
            d = ew.abspath(P.get("path"), wd) if P.get("path") else None
            files = [os.path.basename(str(n)) for n in (P.get("files") or [])]
            held = []
            for n in files:
                q = os.path.join(d, n) if d else None
                if q and os.path.isfile(q):
                    with open(q, "rb") as fh:
                        held.append(_Held(n, fh.read()))
            if held and len(held) == len(files):
                new["source"], new["name"] = ("upload", held), P.get("name") or plot_upload_name(held)
            else:
                probs.append(f"{t}: the plot boundary uploaded in step 1 ({P.get('name') or 'its polygon file'}) is "
                             "no longer in the work folder: give it again in step 1")
        if new.get("source") and t in (ss.get("small_area") or {}):
            ss[f"sa_change_{TK}"] = True                 # step 1 shows the polygon file given, to measure or clear
        if new:
            ss.plot_area[t] = new
    return probs


def restore_work(wd: str):
    """Opens a saved work: the files, their boundaries, the grower's data, the settings and the cleanings come back
    as they were (the cleaning results are read from their JSON; nothing runs again)."""
    rec = ew.load_work(wd)
    if rec is None or rec.get("error"):
        ss.work_msg = ("error", f"This work cannot be opened: {(rec or {}).get('error') or 'nothing in it'}")
        return
    if ss.get("workdir") and ss.datasets and os.path.normcase(str(ss.workdir)) != os.path.normcase(str(wd)):
        save_current(quiet=True)                         # the outgoing work, as it is on screen
    start_over()
    for k in SMS_WIDGET_KEYS + ("active_pick",):
        ss.pop(k, None)
    ss.workdir = wd
    ss.input_label = rec.get("input_label")
    ss.left_out = ew.inputs_left_out(rec)              # said again in step 1, and in the 'Opened ...' message
    probs, resolved_by_clean = [], []                  # the lines a new cleaning of that file answers
    ss.datasets = {}
    back_default = set()                               # files whose own import is gone: back to SMS's default
    for t, D in (rec.get("datasets") or {}).items():
        DF = default_of(D)
        if D.get("shp") and os.path.exists(D["shp"]):
            ss.datasets[t] = D
        elif DF.get("shp") and os.path.exists(DF["shp"]) and import_mode(D) != "default" \
                and derived_import(t, D.get("shp")):
            # the file of its own import is gone, its default import is there: back to it (record only, no file
            # written: this runs in the Open callback). Not for a file in use read in place (the export as it is,
            # an import that changed nothing): its folder is away, set aside below
            D["shp"], D["n"] = DF["shp"], DF.get("n")
            D["sms_import"] = copy.deepcopy(DF.get("sms_import"))
            if D.get("kind") == "raw" and "source" in DF:
                D["source"] = copy.deepcopy(DF["source"])
            _follow_default_decode(D, DF)
            D["import_mode"] = "as_is" if DF.get("error") else "default"
            ss.datasets[t] = D
            back_default.add(t)
            probs.append(f"{t}: its import with your settings is no longer on disk: it is back to "
                         + ("the import of the older version's readings (Older rule)" if DF.get("older_decode")
                            else "SMS's default import") + " (step 1 can apply your settings again)")
        else:
            # its points away (a drive not plugged in): set aside with its cleaning, grower's data and boundary, and
            # written back unchanged by every save of the work (work_record), never dropped from it
            ss.away[t] = {"dataset": D}
            probs.append(away_line(t, D, t in (rec.get("cleaned") or {})))
    ss.away_order = list(rec.get("datasets") or {})
    # the products the work shows 0.3.0's step 1 gave (a product a record cannot tell the origin of: amendment A1.3)
    step1 = step1_products_030(rec.get("datasets") or {})
    for t, D in ss.datasets.items():                   # the import mode and default of every file (record only)
        classify_import(D, legacy=bool(rec.get("legacy")), step1=step1)
    for t, A_ in ss.away.items():                      # what the work keeps of a file set aside, as saved
        for k in ("grower", "a3set", "combines", "boundary", "cleaned"):
            if t in (rec.get(k) or {}):
                A_[k] = rec[k][t]
    ss.grower = {t: G for t, G in (rec.get("grower") or {}).items() if t in ss.datasets}
    ss.a3set = {t: A for t, A in (rec.get("a3set") or {}).items() if t in ss.datasets}
    ss.smsset = rec.get("smsset")
    ss.cfset = {t: c for t, c in (rec.get("combines") or {}).items() if t in ss.datasets}
    for t, B in (rec.get("boundary") or {}).items():
        if t not in ss.datasets:
            continue
        try:
            ss.boundary[t] = load_boundary(t, ("path", B["path"]), B.get("feature") or None)
        except Exception as e:
            probs.append(f"{t}: the boundary {B.get('path')} could not be read ({e})")
    FR = rec.get("field_files") or {}                  # 0.3.7: the work's field boundary and zone map
    F = ff()
    F["use"] = {t: u for t, u in (FR.get("use") or {}).items()}
    F["feature"] = {t: [int(x) for x in v] for t, v in (FR.get("feature") or {}).items()}
    F["found"] = [f for f in (FR.get("found") or []) if isinstance(f, dict)]
    if FR.get("boundary"):
        try:
            F["boundary"] = load_boundary("", ("path", FR["boundary"]["path"]))
        except Exception as e:
            F["boundary"] = None
            probs.append(f"step 1's field boundary {FR['boundary'].get('path')} could not be read ({e})")
    if FR.get("zones"):
        Zr = FR["zones"]
        if Zr.get("path") and os.path.exists(Zr["path"]):
            F["zones"] = {k: Zr.get(k) for k in ("path", "name", "column", "fingerprint", "stamp")}
        else:
            probs.append(f"step 1's zone map {Zr.get('path')} could not be read (it is no longer there)")
    for t, A_ in ss.away.items():                      # the small area of a file set aside, as saved
        if t in (rec.get("small_area") or {}):
            A_["small_area"] = rec["small_area"][t]
    ss.small_area = {t: dict(A) for t, A in (rec.get("small_area") or {}).items() if t in ss.datasets}
    for t, A in ss.small_area.items():
        if not os.path.exists(str(A.get("path") or "")):
            probs.append(f"{t}: the polygon file of its small area {A.get('path')} could not be read (it is no "
                         "longer there)")
    for t, C in (rec.get("cleaned") or {}).items():
        if t not in ss.datasets:
            continue
        try:
            with open(C["json"], encoding="utf-8") as fh:
                R = json.load(fh)
        except (OSError, ValueError, TypeError) as e:
            probs.append(f"{t}: its cleaning record could not be read ({e})")
            resolved_by_clean.append(probs[-1])
            continue
        if not C.get("shp") or not os.path.exists(C["shp"]):
            probs.append(f"{t}: its clean shapefile is no longer at {C.get('shp')}")
            resolved_by_clean.append(probs[-1])
            continue
        # a moved or copied work: its cleaning record keeps the paths of the folder it was written in; they are put
        # under this work's cleaning folder (Measure, Remove the small area and the 0.3.6 adoption then use its own)
        ew.rebase_cleaning_files(R, os.path.dirname(os.path.abspath(C["json"])), wd)
        ss.cleaned[t] = {**C, "R": R, "config": C.get("config"),
                         "boundary": boundary_of(t) if (R.get("aoi") or R.get("boundary")) else None}
        why = C.get("clean_again") or (ew.clean_again_reason(R, C.get("flagged_shp"))
                                       if (C.get("kind") != "a3" and hasattr(ew, "clean_again_reason")) else None)
        if not why and t in back_default:
            why = "it was cleaned from your import settings, whose file is gone (the file is back to SMS's default): " \
                  "clean it again"
        n_shp, n_dbf = shapefile_counts(C["shp"])
        if not why and R.get("n_kept") is not None and (n_shp != n_dbf or n_shp != int(R["n_kept"])):
            why = (f"its clean shapefile holds {n_shp:,} points and {n_dbf:,} attribute rows, its cleaning record "
                   f"{int(R['n_kept']):,} kept readings (a cleaning that did not finish, or files replaced by hand): "
                   "clean it again")
        if why:
            ss.cleaned[t]["clean_again"] = why
            probs.append(f"{t}: {why}")
            resolved_by_clean.append(probs[-1])
        gone = [os.path.basename(str(C[k])) for k in ("flagged_shp", "flagged_zip")
                if C.get(k) and not os.path.exists(str(C[k]))]
        if gone:                                         # step 6 then has no 'Flagged points' to give: said once here
            probs.append(f"{t}: its flagged points are no longer in the work folder ({', '.join(gone)}): step 6 "
                         "cannot give them; clean it again to write them")
            resolved_by_clean.append(probs[-1])
    for t, C in ss.cleaned.items():
        # a small area measured by 0.3.6 (its record only; the polygon file in the cleaning's small_area_input/):
        # kept with the file from now on (copied into small_area/<tag>/ before its next cleaning: keep_small_area_file)
        SA0 = (C.get("R") or {}).get("small_area")
        if t in ss.small_area or not isinstance(SA0, dict) or not SA0.get("file"):
            continue
        p0 = os.path.join((C["R"].get("files") or {}).get("dir") or os.path.dirname(C["shp"]), "small_area_input",
                          str(SA0["file"]))
        if not os.path.isfile(p0):
            # given by its path in 0.3.6 (read where it was, not copied, and the record keeps its name only; the
            # cleaning's small_area_input/ may still hold an earlier upload of another name): found again by its
            # name next to the work's input or in the work, and taken only when it holds the same polygons (names
            # and areas) as the record and gives its kept figures; an upload whose file is gone everywhere stays gone
            p0 = find_036_small_area(t, SA0, wd, (C["R"].get("files") or {}).get("flagged_zip"))
        if p0 and os.path.isfile(p0):
            ss.small_area[t] = {"path": p0, "name": str(SA0["file"]),
                                "rule": sarea.rule_key(SA0.get("rule") or sarea.DEFAULT_RULE)}
    probs.extend(restore_plot_area(rec, wd))          # 0.4.0: step 1's plot boundary given and not yet measured
    # decoded or imported by an older version: a new cleaning does not change that (one line for the old decodes)
    olds = [t for t, D in ss.datasets.items() if old_decode(D)]
    if len(olds) == 1:
        probs.append(f"{olds[0]}: {OLD_DECODE_LINE}")
    elif olds:
        probs.append(f"{len(olds)} files ({', '.join(olds)}): {OLD_DECODE_LINES}")
    for t, D in ss.datasets.items():
        why_imp = old_export_import(D)
        if why_imp:
            probs.append(f"{t}: {why_imp}")
    for t, C in ss.cleaned.items():          # what each cleaning ran with: saved, or confirmed by its record
        ss.cleaned[t]["config"] = config_of_cleaning(t, C, C["R"])
    if ss.left_out:
        probs.append(f"when its data was opened, {len(ss.left_out)} damaged zip(s) of the input were left out: what "
                     "was in them is not in this work (step 1 names them)")
    act = rec.get("active")
    ss.active = act if act in ss.datasets else next(iter(ss.datasets), None)
    ss.work_name, ss.work_name_for = rec.get("name") or default_work_name(), wd
    ss.work_saved = None if rec.get("legacy") else wd
    ss.work_saved_at = None
    ss.work_msg = (("warning" if probs else "ok"),
                   f"Opened {ss.work_name}: {len(ss.datasets)} file(s), {len(ss.cleaned)} cleaned"
                   + (" (an older work: Save keeps it in the list with its name)" if rec.get("legacy") else "")
                   + ("".join(f"\n- {x}" for x in probs)))
    ss.work_msg_resolved = [f"- {x}" for x in resolved_by_clean]


OLD_DECODE_LINE = ("extracted by an older version of OCED: its readings and their import are not the current ones "
                   "(a new cleaning keeps them); open the raw data again (step 1) for the current decode and import "
                   "as SMS")
OLD_DECODE_LINES = OLD_DECODE_LINE.replace("its readings and their import are", "their readings and imports are")


def old_decode(D: dict) -> str:
    """Why a raw file was extracted by an older version of OCED (engine/formats/native_write.py decode_outdated: its
    decode report lacks what every decode of its format now carries), else ''."""
    if not isinstance(D, dict) or D.get("kind") != "raw" or not isinstance(D.get("source"), dict):
        return ""
    rep = D.get("report")
    return nw.decode_outdated({**D["source"], "report": rep} if isinstance(rep, dict) else writer_source(D))


def forget_work_msg(tag: str):
    """A file cleaned again: the lines of the 'Opened ...' message about it that a new cleaning answers ('<tag>: ...
    clean it again', its clean file or record gone) go; a boundary that could not be read or a file extracted by an
    older version stays said. Once no line is left the message is a plain 'opened'."""
    msg = ss.get("work_msg")
    if not msg or msg[0] not in ("warning", "ok"):
        return
    done = set(ss.get("work_msg_resolved") or [])
    lines = str(msg[1]).split("\n")
    keep = [x for x in lines[1:] if not (x.startswith(f"- {tag}: ") and x in done)]
    if len(keep) != len(lines) - 1:
        ss.work_msg = (None if (not keep and lines[0] == WORK_MSG_HEAD) else
                       ("warning" if keep else "ok", "\n".join(lines[:1] + keep)))


WORK_MSG_HEAD = "In this work:"      # the head of a work message started by a line about a file (work_msg_line)


def drop_work_msg_file(tag: str):
    """A file removed from its work: every line of the work message about it ('- <tag>: ...') goes, whatever it says
    (a file set aside that 'stays in this work' no longer does); the one line of several files extracted by an older
    version names the others only (one left: that file's own line). Once no line is left the message is a plain
    'opened' (or none, under a head of its own)."""
    msg = ss.get("work_msg")
    if msg and msg[0] in ("warning", "ok"):
        lines = str(msg[1]).split("\n")
        keep, many = [], re.compile(r"- \d+ files \((.*)\): " + re.escape(OLD_DECODE_LINES) + "$")
        for x in lines[1:]:
            m = many.match(x)
            if m and tag in m.group(1).split(", "):
                # the one line of several files extracted by an older version: the file leaves its list
                rest = [t for t in m.group(1).split(", ") if t != tag]
                if len(rest) == 1:
                    keep.append(f"- {rest[0]}: {OLD_DECODE_LINE}")
                elif rest:
                    keep.append(f"- {len(rest)} files ({', '.join(rest)}): {OLD_DECODE_LINES}")
            elif not x.startswith(f"- {tag}: "):
                keep.append(x)
        if keep != lines[1:]:
            ss.work_msg = (None if (not keep and lines[0] == WORK_MSG_HEAD) else
                           ("warning" if keep else "ok", "\n".join(lines[:1] + keep)))
    ss.work_msg_resolved = [x for x in (ss.get("work_msg_resolved") or []) if not x.startswith(f"- {tag}: ")]


def work_msg_line(tag: str, line: str):
    """A line '<tag>: <line>' added to the work message of the sidebar (under the 'Opened ...' head, or a head of its
    own when there is none), once; a new cleaning of the file answers it (forget_work_msg)."""
    x = f"- {tag}: {line}"
    msg = ss.get("work_msg")
    if msg and msg[0] in ("ok", "warning"):
        lines = str(msg[1]).split("\n")
        if x not in lines:
            ss.work_msg = ("warning", "\n".join(lines + [x]))
    else:
        ss.work_msg = ("warning", f"{WORK_MSG_HEAD}\n{x}")
    ss.work_msg_resolved = list(ss.get("work_msg_resolved") or []) + [x]


def shapefile_counts(shp: str) -> tuple[int, int]:
    """(points in the .shp as GDAL reads it, records in the .dbf) of a shapefile; -1 where unreadable. The .dbf's count
    is the one of its header, or fewer when the file is cut short (a copy that did not finish): the whole records its
    size holds after the header."""
    try:
        import pyogrio
        n_shp = int(pyogrio.read_info(shp)["features"])
    except Exception:
        n_shp = -1
    try:
        p = os.path.splitext(shp)[0] + ".dbf"
        with open(p, "rb") as fh:
            head = fh.read(12)
        n_dbf = int.from_bytes(head[4:8], "little")
        h_len, r_len = int.from_bytes(head[8:10], "little"), int.from_bytes(head[10:12], "little")
        if len(head) < 12:
            n_dbf = -1
        elif r_len > 0 and h_len > 0:
            n_dbf = min(n_dbf, max(0, (os.path.getsize(p) - h_len) // r_len))
    except OSError:
        n_dbf = -1
    return n_shp, n_dbf


def open_picked():
    restore_work(ss.get("work_pick"))


# the name engine.run.new_workdir gives the folder of an Open: <YYYYmmdd-HHMMSS>_<tag>[_N] (the tag sanitised), and the
# sub-folders it makes in it at once (an upload adds uploads/)
WORK_DIR_NAME = re.compile(r"^\d{8}-\d{6}_[A-Za-z0-9_-]+$")
WORK_DIR_SUBS = ("input", "decoded", "output", "uploads")
UNUSED_NAMES_SHOWN = 30          # the names listed before the clean-up of the workspace (the others counted)


def looks_like_work_folder(wd: str) -> bool:
    """True for a folder OCED made for an Open (engine.run.new_workdir): its name is <YYYYmmdd-HHMMSS>_<tag> and it
    holds at least one of the sub-folders made with it. The clean-up of the workspace removes only such folders: a
    folder of the user's own under the workspace (OCED_WORKSPACE may point at a shared folder) is never removed."""
    try:
        if not WORK_DIR_NAME.match(os.path.basename(os.path.normpath(wd))) or not os.path.isdir(wd):
            return False
        return any(os.path.isdir(os.path.join(wd, s)) for s in WORK_DIR_SUBS)
    except (OSError, TypeError, ValueError):
        return False


def nothing_to_open(wd: str) -> bool:
    """True when a folder of the workspace holds no work OCED can open (no saved work, nothing extracted, imported or
    cleaned: ew.load_work is None); False as well when that cannot be told (an error reading it)."""
    try:
        return ew.load_work(wd) is None
    except Exception:
        return False


def workspace_usage() -> dict:
    """The disk the workspace takes: {total, n, unused: [(work folder, bytes)], other: [folder]} where unused are the
    work folders OCED made (looks_like_work_folder) that no saved work, extraction or cleaning lists (inputs opened
    and left, failed opens of older versions) and that are not the work on screen; other are the folders of the
    workspace OCED did not make, never removed by the clean-up (named so that the user knows they are there)."""
    out = {"total": 0, "n": 0, "unused": [], "other": []}
    try:
        entries = sorted(e.path for e in os.scandir(WORKSPACE) if e.is_dir())
    except OSError:
        return out
    cur = os.path.normcase(os.path.abspath(ss.workdir)) if ss.get("workdir") else None
    for wd in entries:
        size = 0
        for dp, _dn, fn in os.walk(wd):
            for f in fn:
                try:
                    size += os.path.getsize(os.path.join(dp, f))
                except OSError:
                    pass
        out["total"] += size
        out["n"] += 1
        unused = nothing_to_open(wd)
        if unused and not looks_like_work_folder(wd):
            out["other"].append(wd)
        elif unused and os.path.normcase(os.path.abspath(wd)) != cur:
            out["unused"].append((wd, size))
    return out


def names_line(paths: list, limit: int = UNUSED_NAMES_SHOWN) -> str:
    """The folder names of `paths` in one line, the first `limit` of them and how many more."""
    names = [os.path.basename(os.path.normpath(p)) for p in paths]
    more = len(names) - limit
    return ", ".join(names[:limit]) + (f" ... and {more:,} more" if more > 0 else "")


def remove_work_folder(wd: str) -> bool:
    """Deletes one work folder for good: only a folder directly inside the workspace, never the work on screen."""
    p = os.path.normcase(os.path.abspath(wd))
    if os.path.normcase(os.path.dirname(p)) != os.path.normcase(os.path.abspath(WORKSPACE)):
        return False
    if ss.get("workdir") and p == os.path.normcase(os.path.abspath(ss.workdir)):
        return False
    shutil.rmtree(wd, ignore_errors=True)
    return not os.path.exists(wd)


def workspace_block(works: list):
    """Sidebar: what the work folders take on disk, the folders nothing lists (removable), and deleting a saved
    work. Measured on request (walking a large workspace takes a moment)."""
    with st.expander("Workspace: disk use and clean-up", icon=":material/hard_drive:"):
        st.caption(f"Work folders in {WORKSPACE}. Every Open makes one (with its copy of the input).")
        if st.button("Measure the disk use", key="ws_measure", icon=":material/data_usage:"):
            ss.ws_usage = workspace_usage()
            ss.pop("ws_rm_ok", None)         # a new list is asked about again: its box comes back unticked
        U = ss.get("ws_usage")
        if U:
            un_b = sum(b for _, b in U["unused"])
            other = list(U.get("other") or [])
            st.caption(f"{U['n']} folder(s), {U['total'] / 2 ** 30:,.2f} GB; {len(U['unused'])} without a saved work, "
                       f"extraction or cleaning ({un_b / 2 ** 30:,.2f} GB): work folders of inputs opened and left.")
            if other:
                st.caption(f":material/folder_off: {len(other)} folder(s) not made by OCED, never removed here: "
                           + names_line(other))
            if U["unused"]:
                st.caption("Would be removed: " + names_line([wd for wd, _ in U["unused"]]))
                ok = st.checkbox(f"Remove these {len(U['unused'])} folder(s) for good (the copies of the inputs in "
                                 "them; the original files stay where they are)", key="ws_rm_ok")
                if st.button(f"Remove {len(U['unused'])} unused folder(s)", key="ws_rm", disabled=not ok,
                             icon=":material/delete_sweep:"):
                    # checked again now: still a work folder OCED made, still with nothing in it to open, and not one
                    # another tab is opening (made or changed in the last 10 minutes)
                    n = sum(remove_work_folder(wd) for wd, _ in U["unused"]
                            if looks_like_work_folder(wd) and nothing_to_open(wd)
                            and dt.datetime.now().timestamp() - mtime(wd) > 600)
                    ss.ws_usage = None
                    ss.pop("ws_rm_ok", None)
                    st.toast(f"{n} unused folder(s) removed", icon=":material/delete_sweep:")
                    st.rerun()
        if works:
            w = ss.get("work_pick")
            by = {x["workdir"]: x for x in works}
            if w in by:
                is_cur = bool(ss.get("workdir")) and os.path.normcase(os.path.abspath(w)) == os.path.normcase(
                    os.path.abspath(ss.workdir))
                ok2 = st.checkbox(f"Delete the work '{by[w]['name']}' and its folder for good (it cannot be undone)",
                                  key=f"ws_del_ok_{key_of(w)}", disabled=is_cur)   # one box per work chosen
                if st.button("Delete the selected work", key="ws_del", disabled=not ok2 or is_cur,
                             icon=":material/delete_forever:",
                             help="The work on screen cannot be deleted: open another one or Start over first."):
                    done = remove_work_folder(w)
                    ss.pop(f"ws_del_ok_{key_of(w)}", None)
                    ss.pop("work_pick", None)
                    ss.ws_usage = None
                    st.toast("Deleted" if done else "It could not be deleted (a file in it is open?)",
                             icon=":material/delete_forever:")
                    st.rerun()


def select_file(tag: str):
    """A file of the action tree: shown in steps 1 to 6."""
    ss.active = tag
    ss["active_pick"] = tag


def works_signature() -> tuple:
    """What the list of saved works depends on: each work folder and the time of its oced_work.json."""
    out = []
    try:
        for e in os.scandir(WORKSPACE):
            if e.is_dir():
                wp = os.path.join(e.path, ew.WORK_FILE)
                out.append((e.name, e.stat().st_mtime, os.path.getmtime(wp) if os.path.exists(wp) else 0.0))
    except OSError:
        pass
    return (os.path.normcase(WORKSPACE),) + tuple(sorted(out))     # another workspace is another list


@st.cache_data(show_spinner=False, max_entries=4)
def list_works_cached(sig: tuple) -> list:
    """ew.list_works, read again only when a work folder or a saved work changed."""
    return ew.list_works(WORKSPACE)


def saved_works_block():
    """The top of the sidebar: the name of this work with Save, and the saved works with Open."""
    st.subheader("Saved works", anchor=False)
    if ss.workdir and ss.datasets:
        if ss.get("work_name_for") != ss.workdir:
            rec0 = ew.load_work(ss.workdir) if os.path.exists(ew.work_path(ss.workdir)) else None
            ss.work_name = (rec0 or {}).get("name") or default_work_name()
            ss.work_name_for = ss.workdir
            ss.work_saved = ss.workdir if rec0 else None
        with st.container(horizontal=True, vertical_alignment="bottom", gap="small"):
            st.text_input("This work", key="work_name", help="The name it is listed with. Saving keeps the files, the "
                          "boundaries, the grower's data, the settings and the cleanings of this work, to open it "
                          "again later.")
            st.button("Save", icon=":material/save:", key="work_save", type="primary", on_click=request_save)
        global SAVE_PH
        SAVE_PH = st.empty()                   # filled at the end of the page, after an automatic save of this run
        SAVE_PH.caption(save_status_text())
    try:
        works = list_works_cached(works_signature())
    except Exception as e:                               # a broken folder must not take the sidebar down
        st.caption(f"The saved works could not be listed: {e}")
        works = []
    if works:
        by = {w["workdir"]: w for w in works}
        if ss.get("work_pick") not in by:
            ss.work_pick = next(iter(by))
        st.selectbox("Open a saved work", list(by), key="work_pick", format_func=lambda w: ew.work_label(by[w]))
        st.button("Open", icon=":material/folder_open:", key="work_open", on_click=open_picked,
                  help="Brings the work back as it was saved: the files, the maps, the settings and the cleanings "
                       "(nothing runs again).")
    else:
        st.caption("No saved work yet.")
    global WORK_MSG_PH
    WORK_MSG_PH = st.empty()                   # drawn again at the end of the page: a cleaning of this run changes it
    draw_work_msg()
    workspace_block(works)


SAVE_PH = WORK_MSG_PH = None


def draw_work_msg():
    """The 'Opened ...' message of the sidebar, in its placeholder (empty when there is none)."""
    if WORK_MSG_PH is None:
        return
    msg = ss.get("work_msg")
    if not msg:
        WORK_MSG_PH.empty()
        return
    if msg[0] in ("ok", "warning"):
        # the counts as they are now (an Apply sets a cleaning aside, a file is removed ...), not as opened
        msg = (msg[0], re.sub(r"^(Opened .*): \d+ file\(s\), \d+ cleaned",
                              lambda m: f"{m.group(1)}: {len(ss.datasets)} file(s), {len(ss.cleaned)} cleaned",
                              str(msg[1]), count=1))
    (WORK_MSG_PH.success if msg[0] == "ok" else WORK_MSG_PH.warning if msg[0] == "warning" else WORK_MSG_PH.error)(
        msg[1], icon=":material/folder_open:")


def save_status_text() -> str:
    return (("Saved" + (f" at {ss.work_saved_at}" if ss.get("work_saved_at") else "")
             if ss.get("work_saved") == ss.workdir else "Not saved yet")
            + " · saved automatically after each extraction and cleaning")


def _tick(ok: bool) -> str:
    return ":material/check_circle:" if ok else ":material/radio_button_unchecked:"


def action_tree():
    """The action tree of the sidebar: what was done in each of the six steps, file by file; a file name shows that
    file. 5 · Plots says per harvest file whether its plot boundary is measured, given and not measured yet, or not
    needed (no plot boundary), as the badge of step 5 and the count in the title bar do for the file on screen."""
    st.subheader("Action tree", anchor=False)
    DSx = ss.datasets
    with st.expander("1 · Files", icon=":material/folder_open:", expanded=True):
        st.caption(f"{_tick(bool(DSx))} " + (html.escape(str(ss.get("input_label"))) if ss.get("input_label")
                                              else ("opened from a saved work" if DSx else "nothing opened")))
        FBx, FZx = field_boundary(), field_zone_map()
        if FBx or FZx:
            st.caption(f"{_tick(True)} step 1: " + " · ".join(x for x in (
                (f"boundary {html.escape(FBx['name'])}" if FBx else ""),
                (f"zones {html.escape(str(FZx.get('name')))}" if FZx else "")) if x))
        for t, D in DSx.items():
            st.button(t, key=f"tree_f_{key_of(t)}", type="tertiary", on_click=select_file, args=(t,),
                      icon=":material/arrow_right:" if t == ss.active else ":material/description:",
                      help="Show this file in steps 1 to 6")
            n1 = default_of(D).get("n") if default_of(D).get("shp") else D.get("n")
            st.caption(f"{int(n1 or 0):,} readings · {html.escape(str(D.get('label') or ''))}")
    with st.expander("2 · Raw map", icon=":material/map:", expanded=bool(DSx)):
        if not DSx:
            st.caption("nothing yet")
        for t, D in DSx.items():
            w = import_word(t, D)
            st.caption(f"**{html.escape(t)}**: {html.escape(w)}"
                       + (f" · {int(D.get('n') or 0):,} readings" if import_mode(D) != "default" else ""))
    with st.expander("3 · Cleaning", icon=":material/cleaning_services:", expanded=bool(DSx)):
        if not DSx:
            st.caption("nothing yet")
        for t, D in DSx.items():
            B, G, C = boundary_of(t), ss.grower.get(t) or {}, ss.cleaned.get(t)
            lines = [f"**{html.escape(t)}**",
                     f"{_tick(bool(B))} boundary: " + (f"{html.escape(B['name'])} · {B['area_ac']:,.2f} ac"
                                                       + (" · from step 1" if B.get("source") == "field"
                                                          else " · own" if field_boundary() else "") if B
                                                       else ("none for this file" if ff()["use"].get(t) == "none"
                                                             else "none"))]
            if D.get("yield", True):
                T_ = grower_ticket(G)
                lines.append(f"{_tick(bool(T_))} grower's data: " + (
                    er.ticket_label(T_) + (" · adjust" if G.get("use") == "adjust" else " · validate") if T_
                    else "not given"))
            if C:
                R = C["R"]
                stale = C.get("config") != file_config(t, sset_for(t)) or bool(C.get("clean_again"))
                lines.append(f"{_tick(True)} cleaned {html.escape(str(C.get('at') or ''))}: {int(R['n_kept']):,} of "
                             f"{int(R['n_in']):,} kept ({float(R['removed_pct']):.2f} % removed)"
                             + (" · :orange[settings changed: clean again]" if stale else ""))
                L = R.get("level") or {}
                if L.get("factor") is not None:
                    # the L the band is computed on (after the combine factor), not the one before it
                    lines.append(f"{_tick(True)} L = {html.escape(er.level_factor_text(L))} · "
                                 + html.escape(str((L.get("closure") or {}).get("band") or ""))
                                 + (" · adjusted" if C.get("adjusted") else " · validated"))
            else:
                lines.append(f"{_tick(False)} not cleaned yet")
            st.caption("  \n".join(lines))
    harv = {t: C for t, C in ss.cleaned.items() if C.get("kind") != "a3"}
    with st.expander("4 · Clean map", icon=":material/edit_location_alt:", expanded=bool(ss.cleaned)):
        if not harv:
            st.caption("not needed: no harvest file" if DSx and all(is_applied_file(t) for t in DSx) else
                       "nothing cleaned yet" if not ss.cleaned else "no harvest file cleaned")
        for t, C in harv.items():
            st.caption(f"**{html.escape(t)}**  \n"
                       + (f"{_tick(True)} edits by hand: {html.escape(edits_line(C.get('R')))}" if edits_line(C.get("R"))
                          else f"{_tick(False)} no edit by hand"))
    with st.expander(f"{PLOTS_STEP} · {STEPS[PLOTS_STEP - 1][2]}", icon=STEPS[PLOTS_STEP - 1][4],
                     expanded=bool(DSx)):
        hv = [t for t, D in DSx.items() if D.get("yield", True) and (ss.cleaned.get(t) or {}).get("kind") != "a3"]
        if not hv:
            st.caption("nothing yet" if not DSx else "not needed: no harvest file")
        for t in hv:
            C = ss.cleaned.get(t) or {}
            A_, SA_ = (ss.get("small_area") or {}).get(t), (C.get("R") or {}).get("small_area")
            P_ = (ss.get("plot_area") or {}).get(t) or {}
            st.caption(f"**{html.escape(t)}**  \n"
                       + (f"{_tick(False)} plot boundary given in step 1, not measured yet" if P_.get("source") else
                          f"{_tick(True)} small area measured: "
                          + html.escape(str((A_ or {}).get("name") or (SA_ or {}).get("file") or "")) if SA_ else
                          f"{_tick(False)} plot boundary kept with the file, not measured on this cleaning" if A_ else
                          ":material/remove: not needed: no plot boundary"))
    with st.expander(f"{FINAL_STEP} · Final files", icon=":material/download:", expanded=bool(ss.cleaned)):
        if not ss.cleaned:
            st.caption("nothing cleaned yet")
        for t, C in ss.cleaned.items():
            nat = "".join(f"  \n{_tick(not NR.get('stale'))} {html.escape(str(NR.get('label') or fid), quote=False)}"
                          + (" · from an earlier cleaning" if NR.get("stale") else "")
                          for fid, NR in native_results(t, C).items())
            st.caption(f"{_tick(os.path.exists(C['shp']))} {html.escape(os.path.basename(C['shp']))}"
                       + (" · includes edits by hand" if edits_line(C.get("R")) else "") + "  \n"
                       f"{_tick(bool(C.get('report_pdf')) and os.path.exists(C.get('report_pdf') or ''))} report (PDF)"
                       + nat)
        if ss.workdir:
            st.caption("Work folder")
            st.code(ss.workdir, language=None, wrap_lines=True)


def _mean_of(df: pd.DataFrame, col) -> float | None:
    """The plain mean of a column's finite values (as the map statistics and SMS Edit Legend give it)."""
    if not col or col not in df:
        return None
    v = pd.to_numeric(df[col], errors="coerce").to_numpy(float)
    v = v[np.isfinite(v)]
    return float(v.mean()) if len(v) else None


def area_of(df: pd.DataFrame):
    """The area (ac) each reading swept: distance x width (ft); None without both columns."""
    cc = yc.detect_columns([c for c in df.columns if c not in ("lon", "lat")])
    if not (cc.get("distance_ft") and cc.get("width_ft")):
        return None
    return (pd.to_numeric(df[cc["distance_ft"]], errors="coerce").to_numpy(float)
            * pd.to_numeric(df[cc["width_ft"]], errors="coerce").to_numpy(float) / 43560.0)


def avg_of(df: pd.DataFrame, col) -> float | None:
    """The Average of the SMS summary: the area-weighted mean, sum(value x area) / sum(area) = the total divided by
    the area. None without the distance and width columns."""
    if not col or col not in df:
        return None
    a = area_of(df)
    if a is None:
        return None
    v = pd.to_numeric(df[col], errors="coerce").to_numpy(float)
    ok = np.isfinite(v) & np.isfinite(a) & (a > 0)
    return float((v[ok] * a[ok]).sum() / a[ok].sum()) if ok.any() else None


def per_area(unit: str) -> bool:
    """A per-area unit (bu/ac, lb/ac, gal/ac, kg/ha ...): its SMS Average is the area-weighted one."""
    u = str(unit or "").lower().replace(" ", "")
    return u.endswith("/ac") or u.endswith("/ha")


def combines_of(df: pd.DataFrame) -> tuple[list, str]:
    """The combines a harvest point file names, as the engine finds them: ([{combine, readings, mean dry yield}],
    where they come from). The machine column; else the sources SMS writes at the end of the dataset names, or
    dataset names that are VINs; else one combine."""
    det = yc.detect_columns([c for c in df.columns if c not in ("lon", "lat")])
    key, basis = None, "one combine (no machine column, no combine in the dataset names)"
    if det.get("machine"):
        key, basis = df[det["machine"]].astype(str).to_numpy(), f"the machine column {det['machine']}"
    elif det.get("dataset"):
        dm = sms.dataset_machines(df[det["dataset"]])
        if dm is not None:
            key, basis = np.asarray(dm[0]).astype(str), "the dataset names"
    if key is None:
        return [], basis
    y = pd.to_numeric(df[det["yield"]], errors="coerce") if det.get("yield") else pd.Series(np.nan, index=df.index)
    g = pd.DataFrame({"combine": key, "y": y.to_numpy(float)}).groupby("combine")
    rows = [{"combine": str(m), "readings": int(len(v)), "mean dry yield (bu/ac)": float(v["y"].mean())}
            for m, v in g]
    return (rows if len(rows) >= 2 else []), basis


def combine_settings(tag: str) -> dict:
    """The combine-factor settings of a file (off by default: the user decides, also with several combines)."""
    c = dict(ss.cfset.get(tag) or {})
    return {"on": bool(c.get("on", False)), "method": c.get("method") or "auto", "reference": c.get("reference") or "auto",
            "max_pct": float(c.get("max_pct") or 10.0), "ticket_confirms": bool(c.get("ticket_confirms", True))}


# why a factor was not applied, for a cleaning record without the engine's own sentence (R['machines']['advice'],
# which also reads the grower's weight test: an older engine): the gate alone
GATE_TEXT = {
    "above_max_factor": "above the max factor ({mx:g} %), proven by the passes side by side",
    "above_max_factor_unconfirmed": "above the max factor ({mx:g} %) and not proven by the passes side by side",
    "ci_includes_1": "not proven: its 95 % interval includes 1",
    "sizes_disagree": "the 30 m and the 50 m cells disagree",
    "below_min_factor": "below 1 %: nothing to correct",
    "spatially_inconsistent": "one factor does not fit both halves of the field",
    "no_link": "it never harvested side by side with the reference",
    "too_few_pairs": "too few passes side by side with the reference",
    "layout": "the method does not hold for how the combines shared the field (blocks)",
}


def factor_outcome(R: dict) -> dict | None:
    """What the combine factor of a cleaning did: None when it was switched off (or one combine); else {applied
    {combine: factor}, blocked [{combine, factor, ci_lo, ci_hi, cells, pass_pairs, why}], proposed seams, text}."""
    M = R.get("machines") or {}
    S = (R.get("settings") or {}).get("machines") or {}
    if not M or not S.get("harmonise"):
        return None
    mx = 100 * float(S.get("max_factor") or 0.1)
    fa = {str(k): float(v) for k, v in (M.get("factor_applied") or {}).items()}
    applied = {m: f for m, f in fa.items() if abs(f - 1) > 1e-9}
    advice = {str(k): str(v) for k, v in (M.get("advice") or {}).items() if v}
    blocked = []
    for t in M.get("tests") or []:
        m = str(t.get("machine"))
        if t.get("primary") and m not in applied and t.get("factor") is not None:
            why = advice.get(m)                          # the engine's sentence: the gate and the weight's test
            if not why:
                why = GATE_TEXT.get(str(t.get("gate")), str(t.get("gate") or "not applied")).format(mx=mx)
                if str(t.get("gate")) == "above_max_factor" and not M.get("ticket_test"):
                    why += ": raise the max factor to apply it, or give the grower's weight, which can confirm it"
            blocked.append({"combine": m, "factor": float(t["factor"]), "ci_lo": t.get("ci_lo"), "ci_hi": t.get("ci_hi"),
                            "cells": t.get("n_cells"), "pass_pairs": t.get("n_pass_pairs"), "why": why})
    return {"applied": applied, "blocked": blocked, "reference": M.get("reference"),
            "proposed": (M.get("proposed") or {}).get("seams"), "seams": M.get("seams") or {}}


def factor_outcome_box(R: dict):
    """The factor of the last cleaning in a box: applied (to whom) or not applied (why, and what it would do)."""
    FO = factor_outcome(R)
    if FO is None:
        return
    if FO["applied"]:
        txt = ("The combine factor of the last cleaning was applied: "
               + ", ".join(f"{m} x {f:.4f}" for m, f in FO["applied"].items())
               + f" (the reference {FO['reference']} x 1). The corrected yield is one pill away on the clean map.")
        tone = ("#F3F7FC", "#00358E")
    else:
        tone = ("#FFF5E5", "#9A5B00")
        txt = "The combine factor was switched on but NOT applied in the last cleaning"
        if FO["blocked"]:
            parts = []
            for b in FO["blocked"]:
                ci = (f", 95 % interval {float(b['ci_lo']):.4f}-{float(b['ci_hi']):.4f}"
                      if b.get("ci_lo") is not None and b.get("ci_hi") is not None else "")
                ev = (f", {int(b['cells'])} cells / {int(b['pass_pairs'])} pass pairs" if b.get("cells") else "")
                parts.append(f"{b['combine']} would need x {b['factor']:.4f} ({100 * (b['factor'] - 1):+.2f} %{ci}{ev}): "
                             f"{b['why']}")
            txt += ": " + "; ".join(parts) + "."
        else:
            txt += ": no factor could be estimated (the combines did not harvest enough passes side by side)."
        P_ = FO.get("proposed") or {}
        if P_ and (P_.get("different_combines") or {}).get("after", {}).get("median_pct") is not None:
            db = FO["seams"].get("different_combines", {}).get("before", {}).get("median_pct")
            da = P_["different_combines"]["after"]["median_pct"]
            sc = (FO["seams"].get("same_combine") or {}).get("median_pct")
            if db is not None:
                txt += (f" If it were applied, the passes side by side of different combines would go from {db:.2f} % to "
                        f"{da:.2f} %" + (f" (the same combine's own passes: {sc:.2f} %)" if sc is not None else "") + ": "
                        + ("it would bring them closer." if da < db else "it would make the seams WORSE, so the "
                           "difference is not a calibration difference between the combines."))
    st.html(f'<div class="oced-verdict" style="background:{tone[0]};border-color:{tone[1]};color:#1F2937">'
            f'{html.escape(txt)}</div>')


def seams_panel(C: dict | None):
    """Beside the combine factor: the differences between neighbouring passes of different combines and of the same
    combine, from the last cleaning of the file (R['machines']['seams'], a diagnostic that never changes the data)."""
    st.markdown("**Passes side by side** · the last cleaning of this file",
                help="Neighbouring passes of different combines and of the same combine, on the kept readings of the "
                     "last cleaning: a diagnostic that never changes the data. Per pair: the median difference of the "
                     "stretches side by side, and how much the first combine reads above (+) or below (-) the second.")
    SM = ((((C or {}).get("R") or {}).get("machines") or {}).get("seams")) or None
    if C and C.get("R"):
        factor_outcome_box(C["R"])
    if not SM:
        st.caption("After a cleaning.", help="Clean the file once: the differences between neighbouring passes of "
                                             "different combines and of the same combine appear here. Then decide on "
                                             "the factor and clean again.")
        return
    sc, db, da = SM["same_combine"], SM["different_combines"]["before"], SM["different_combines"]["after"]
    moved = bool(SM["different_combines"].get("factor_moved_them"))
    L_ = f"{float(SM.get('stretch_m') or 50):g} m"

    def pct(x):
        return "-" if x is None else f"{float(x):.2f} %"
    cards = [{"label": "Different combines, side by side", "value": pct(db.get("median_pct")),
              "delta": f"{db['pass_pairs']} pass pairs · {db['stretches']:,} stretches of {L_}",
              "help": "The median difference between neighbouring passes of two different combines: in stretches of "
                      f"{L_} along each pair of passes, how much the higher side reads above the lower one."
                      + (" Before the combine factor." if moved else "")},
             {"label": "Same combine, its own passes side by side", "value": pct(sc.get("median_pct")),
              "delta": f"{sc['pass_pairs']} pass pairs · {sc['stretches']:,} stretches of {L_}",
              "help": "The same measure between neighbouring passes of one combine: the field's own pass-to-pass "
                      "difference (the ground, the direction of travel, the overlap, the flow delay)."}]
    if moved:
        cards.append({"label": "Different combines, after the factor", "value": pct(da.get("median_pct")),
                      "delta": (f"{float(da['median_pct']) - float(db['median_pct']):+.2f} points by the factor"
                                if da.get("median_pct") is not None and db.get("median_pct") is not None else None),
                      "help": "The same measure after the combine factor of the last cleaning."})
    card_row(cards, key="res_cards_seam")
    final = da.get("median_pct") if moved else db.get("median_pct")
    if not db["stretches"]:
        tone, txt = ("#F3F7FC", "#00358E"), "The combines never harvested neighbouring passes: there is no seam between them."
    elif not sc["stretches"] or final is None or sc.get("median_pct") is None:
        tone, txt = ("#F3F7FC", "#00358E"), "No two passes of the same combine are neighbours: nothing to compare with."
    elif float(final) <= float(sc["median_pct"]):
        tone = ("#F3F7FC", "#00358E")
        txt = (f"Between the combines {float(final):.2f} % ≤ the same combine's own {float(sc['median_pct']):.2f} %: the "
               "difference between the combines is no larger than the field's own pass-to-pass difference, so it is not "
               "a difference between the machines and a factor would not remove it.")
    else:
        tone = ("#FFF5E5", "#9A5B00")
        txt = (f"Between the combines {float(final):.2f} % > the same combine's own {float(sc['median_pct']):.2f} % by "
               f"{float(final) - float(sc['median_pct']):.2f} points: part of it may be a calibration difference between "
               "the combines. The factor tests it on the passes side by side and applies it only where it is proven.")
    if db["stretches"] and int(db.get("pass_pairs") or 0) < 5:
        txt += f" Only {db['pass_pairs']} pass pair(s) of different combines are neighbours: too few to tell."
    st.html(f'<div class="oced-verdict" style="background:{tone[0]};border-color:{tone[1]};color:#1F2937">'
            f'{html.escape(txt)}</div>')
    if SM.get("pairs"):
        rows = []
        for p_ in SM["pairs"]:
            r_ = {"combines": f"{p_['a']} vs {p_['b']}", "pass pairs": p_["pass_pairs"],
                  "difference (%)": p_["median_pct_before"], "first above second (%)": p_["a_over_b_pct_before"]}
            if moved:
                r_["difference after (%)"] = p_["median_pct_after"]
                r_["first above second after (%)"] = p_["a_over_b_pct_after"]
            rows.append(r_)
        st.dataframe(pd.DataFrame(rows), hide_index=True,
                     column_config={c: st.column_config.NumberColumn(format="%+.2f" if "above" in c else "%.2f")
                                    for c in ("difference (%)", "first above second (%)", "difference after (%)",
                                              "first above second after (%)")})


def card_row(cards: list, key: str):
    """Cards side by side in one row, all the same width and height (st.columns + height='stretch'), the delta text
    under the value wrapping inside its card."""
    cards = [c for c in cards if c]
    if not cards:
        return
    with st.container(key=key):
        for col, c in zip(st.columns(len(cards), gap="small"), cards):
            with col:
                st.metric(c["label"], c["value"], delta=c.get("delta"), delta_color="off", delta_arrow="off",
                          help=c.get("help"), border=True, height="stretch",
                          delta_description=c.get("delta_description"))


STEP_SHORT = {"S0": "import check", "S1": "clip", "S2": "swath", "S5": "yield"}
ATTR_SHORT = {"moisture": "moisture", "speed": "speed", "dry yield": "yield"}


def step_order(R: dict | None) -> str:
    """The filter order a cleaning ran with (its record's; an SMS cleaning record without one ran speed, then
    moisture: engine/clean/sms3sigma.py filter_order_of)."""
    M = (R or {}).get("sms3sigma")
    return sms.filter_order_of(M) if isinstance(M, dict) and M else sms.DEFAULTS["filter_order"]


def step_attr(fid: str, row: dict | None = None, R: dict | None = None) -> str | None:
    """The attribute a step filtered ('moisture', 'speed', 'dry yield' or None): the cascade row's own, else the
    record's filter order (never S3 = speed / S4 = moisture by the step id)."""
    if isinstance(row, dict) and row.get("attribute"):
        return str(row["attribute"])
    info = sms.step_info(step_order(R)).get(str(fid)[:2]) or {}
    return info.get("attribute")


def step_short(fid: str, row: dict | None = None, R: dict | None = None) -> str:
    """'moisture' / 'speed' / 'swath' ... for a step id of a cleaning, from what the step filtered."""
    a = step_attr(fid, row, R)
    return ATTR_SHORT.get(a, a) if a else STEP_SHORT.get(str(fid)[:2], (row or {}).get("name") or "")


def step_color(fid: str, row: dict | None = None, R: dict | None = None) -> str:
    """The colour of a step on the map of the removed points: by what it filtered (moisture magenta, speed amber), so
    that a cleaning made speed first keeps the colours of its filters."""
    a = step_attr(fid, row, R)
    return ATTR_COLORS.get(a) or STEP_COLORS.get(str(fid)[:2], "#FF8F00")


def step_effects(tag: str, C: dict) -> list | None:
    """How each step of an SMS 3-sigma cleaning moved the mean (plain) and the Average (SMS, total / area) of the dry
    yield, from the flagged file (every reading with Keep, Rem_By = the step that removed it, Swath_Scl = the per-area
    scale of S2, Dist_Opt x Wdth_Opt = its area after S2). Rows: the import it started from (start_word), then every
    step that removed or changed something: {step, label, removed, mean, avg, d_mean, d_avg}; the last row is the
    clean file.
    None for a planter / sprayer file or without the flagged file."""
    R = C["R"]
    fl = C.get("flagged_shp")
    if C.get("kind") == "a3" or not fl or not os.path.exists(fl):
        return None
    f = read_points(fl, mtime(fl))
    cc = yc.detect_columns([c for c in f.columns if c not in ("lon", "lat")])
    ycol = (R.get("columns") or {}).get("yield") or cc.get("yield")
    if not ycol or ycol not in f or "Rem_By" not in f:
        return None
    y = pd.to_numeric(f[ycol], errors="coerce").to_numpy(float)
    sc = (pd.to_numeric(f["Swath_Scl"], errors="coerce").to_numpy(float) if "Swath_Scl" in f else np.ones(len(f)))
    sc = np.where(np.isfinite(sc) & (sc > 0), sc, 1.0)
    a0 = area_of(f)
    a1 = a0
    if a0 is not None and "Dist_Opt" in f and "Wdth_Opt" in f:
        a1 = (pd.to_numeric(f["Dist_Opt"], errors="coerce").to_numpy(float)
              * pd.to_numeric(f["Wdth_Opt"], errors="coerce").to_numpy(float) / 43560.0)
    rem = f["Rem_By"].astype(object).where(f["Rem_By"].notna(), "").astype(str).to_numpy()

    def stats(v, a, m):
        v_, ok = v[m], np.isfinite(v[m])
        mean = float(v_[ok].mean()) if ok.any() else None
        avg = None
        if a is not None:
            aa = a[m]
            g = ok & np.isfinite(aa) & (aa > 0)
            avg = float((v_[g] * aa[g]).sum() / aa[g].sum()) if g.any() else None
        return mean, avg
    D = ss.datasets[tag]
    rawdf = read_points(D["shp"], mtime(D["shp"]))
    rcol = yc.detect_columns([c for c in rawdf.columns if c not in ("lon", "lat")]).get("yield")
    other = cleaning_on_other_import(tag)                # its import is no longer on disk: no numbers of it
    rows = [{"step": "raw", "label": cleaning_start_word(tag), "removed": None,
             "mean": None if other else _mean_of(rawdf, rcol), "avg": None if other else avg_of(rawdf, rcol)}]
    alive = np.ones(len(f), bool)
    n_out = (int(R.get("n_read") or len(f)) if other else len(rawdf)) - len(f)
    if n_out > 0:                                     # the clip before S0: those readings are not in the flagged file
        m_, a_ = stats(y, a0, alive)
        rows.append({"step": "S1", "label": "S1 clip", "removed": int(n_out), "mean": m_, "avg": a_})
    cur_y, cur_a = y, a0
    for r in R.get("cascade") or []:
        fid = str(r.get("filter") or "")
        kill = (rem == fid) & alive
        alive = alive & ~kill
        swath = fid.startswith("S2")
        if swath:
            cur_y, cur_a = y * sc, a1
        if not kill.any() and not swath:
            continue
        m_, a_ = stats(cur_y, cur_a, alive)
        lab = f"{fid} {step_short(fid, r, R)}".strip()
        rows.append({"step": fid, "label": lab, "removed": int(kill.sum()), "mean": m_, "avg": a_})
    for i, r in enumerate(rows):
        prev = rows[i - 1] if i else None
        r["d_mean"] = (r["mean"] - prev["mean"]) if (prev and r["mean"] is not None and prev["mean"] is not None) else None
        r["d_avg"] = (r["avg"] - prev["avg"]) if (prev and r["avg"] is not None and prev["avg"] is not None) else None
    return rows


def start_step(D: dict) -> int:
    """The step that shows the data the cleaning of a file starts from: 2, the raw map (0.4.0: SMS's default import,
    a file with no import or one whose SMS import failed and is used as it is, and beside it the import of your
    settings, the file as it is or as logged, applied in step 1). The kind word (import_kind) tells which."""
    return 2


def kind_word(kind: str) -> str:
    """An import kind (import_kind) in words inside a line: 'SMS default', 'your settings', 'as it is', 'as logged',
    'older rule', 'import failed'. The one table of these words is brand.BADGE_WORDS (the badges say the same)."""
    w = brand.BADGE_WORDS.get(kind) or brand.BADGE_WORDS["as_is"]
    return w if kind == "default" else w[0].lower() + w[1:]


def data_word(kind: str, step: int = 2) -> str:
    """An import kind in the words of a map's side heading and of step 3's yield path and Steps tab: the step whose map
    shows it ('SMS default (step 2)', 'as it is (step 2)' ...), but 'your settings' with no number: they are set in
    step 1 (Files, Import settings) and their map is drawn in step 2, so 'your settings (step N)' would name one of the
    two only."""
    return kind_word(kind) if kind == "custom" else f"{kind_word(kind)} (step {step})"


def start_word(tag: str, D: dict) -> str:
    """The import a cleaning starts from, in the words of step 3's yield path and Steps tab: 'SMS default (step 2)',
    'your settings' ... (never 'raw data': step 2 shows both on its map, the import settings of step 1 change it)."""
    return data_word(import_kind(tag, D), start_step(D))


def cleaning_on_other_import(tag: str) -> bool:
    """The kept cleaning of a file was made from the user's settings while the file is no longer on them (a work
    reopened after its own import's file was deleted: the file is back on SMS's default, the cleaning is to be cleaned
    again)."""
    D = ss.datasets.get(tag) or {}
    IMc = ((ss.cleaned.get(tag) or {}).get("R") or {}).get("sms_import")
    return (isinstance(IMc, dict) and IMc.get("mode") == "custom" and bool(D.get("yield", True))
            and import_kind(tag, D) != "custom")


def cleaning_start_word(tag: str) -> str:
    """The import a kept cleaning started from, by its step (start_word; 'your settings' for a cleaning made from
    own settings the file is no longer on)."""
    if cleaning_on_other_import(tag):
        return data_word("custom")
    return start_word(tag, ss.datasets[tag])


def _keep_min_yield():
    """Step 3's S0 minimum (files not imported as SMS): its value kept for the runs that do not draw it."""
    ss["min_yield_v"] = ss.get("min_yield")


def import_kind(tag: str, D: dict) -> str:
    """The badge of the import a file's cleaning starts from (brand.BADGE_WORDS): 'default', 'custom', 'as_is',
    'as_logged', 'older' or 'failed' (a planter or sprayer file: 'as_is')."""
    mode, DF = import_mode(D), default_of(D)
    IM = import_record_of(tag) or {}
    if not D.get("yield", True):
        return "as_is"
    if basis_pending(D):
        return "older"                                   # an earlier version's import, its basis not read yet
    if failed_in_use(D):
        return "failed"
    if mode == "custom":
        return "custom"
    if mode == "as_is":
        return "as_logged" if D.get("kind") == "raw" else "as_is"
    if not isinstance(IM.get("resolved"), dict) or DF.get("older"):
        return "older"
    return "default"


_CHANGE_LABELS = ("Product", "Weight to volume", "Dry moisture", "Expand dry moisture", "Manual swath",
                  "Manual moisture", "Min. yield volume", "Max. yield volume", "Start delay", "Stop delay",
                  "Flow shift")


def own_changes(R0: dict, IM: dict | None) -> list:
    """What the user's own values of an import record (step 1) change against SMS's default R0, as import_changes
    gives it: the values the record says are the user's, the product chosen, the flags, delays and flow shift; a
    value an older OCED rule gave (an import of 0.3.0 kept its minimum of 5 bu/ac) is not named."""
    RS = (IM or {}).get("resolved") or {}
    own = changed_settings({**RS, "sources": (IM or {}).get("sources")}, R0)
    out = import_changes(R0, {**{k: R0.get(k) for k in si.DEFAULTS}, **own})
    if R0.get("product") and not RS.get("product") and isinstance(RS, dict) and RS:
        # no product kept where SMS's default has one (an import of 0.3.0 'unknown' on data of a known crop)
        out.insert(0, f"Product {R0['product']} → unknown")
    if not out and older_import_rules(IM):
        # own values today's rule gives too (a minimum of 0): the values of the older rule that differ, so that the
        # line names what the import in use is, never 'your values' with nothing named
        out = [f"{x} (older rule)" for x in import_changes(R0, RS, IMPORT_KEYS_SHOWN)]
    return out


def custom_changes(tag: str, D: dict, IM: dict | None = None) -> list:
    """What a file's own import settings (step 1; IM: another record of them, a cleaning's) change against its SMS
    default (own_changes)."""
    try:
        R0 = default_resolved(import_basis(D))
    except ValueError:
        R0 = si.resolve(si.settings({}))
    return own_changes(R0, IM if IM is not None else import_record_of(tag))


def _your_settings_word(ch: list) -> str:
    return "your settings" + (f": {change_short(ch[0])}" + (f" and {len(ch) - 1} more" if len(ch) > 1 else "")
                              if ch else "")


def change_short(ch: str) -> str:
    """'Max. yield volume none → 150.00' -> 'max. yield volume 150.00': a change named by its new value."""
    left, arrow, right = str(ch).partition(" → ")
    if not arrow:
        return str(ch)
    lab = next((x for x in _CHANGE_LABELS if left.startswith(x)), left)
    return f"{lab[0].lower()}{lab[1:]} {right}"


def import_word(tag: str, D: dict | None = None) -> str:
    """The import of a file in words (step 6's table, the action tree): 'SMS default', 'your settings: max. yield
    volume 150.00', 'as it is', 'as logged', 'older rule', 'import failed', 'nothing to import' (a planter or
    sprayer file)."""
    D = D if D is not None else (ss.datasets.get(tag) or {})
    if not D.get("yield", True):
        return "nothing to import"
    kind = import_kind(tag, D)
    if kind == "custom":
        ch = custom_changes(tag, D)
        if not ch and older_decode_word(D):
            return OLDER_DECODE_WORD                     # (no value of the user's: its readings differ, as step 1 says)
        return _your_settings_word(ch)
    return kind_word(kind)


def cleaning_import_word(tag: str) -> str:
    """Step 6's import of a cleaning: the file's import (import_word), or the user's settings the cleaning was made
    with when the file is no longer on them (a work reopened after its own import's file was deleted keeps that
    cleaning, to be cleaned again)."""
    D = ss.datasets.get(tag) or {}
    if cleaning_on_other_import(tag):
        return _your_settings_word(custom_changes(tag, D, ss.cleaned[tag]["R"]["sms_import"]))
    return import_word(tag, D)


def starts_from_line(tag: str, D: dict, min3: float | None = None, pending: bool = False):
    """Step 3's first line: the import the cleaning starts from, with its badge, its readings and S0's minimum (the
    import's, or min3, step 3's own, for a file with no import); an orange line when step 1 has values not
    applied."""
    DF = default_of(D)
    n = int(D.get("n") or 0)
    if not n and D.get("shp") and os.path.exists(D["shp"]):
        n = len(read_points(D["shp"], mtime(D["shp"])))
    harvest = bool(D.get("yield", True))
    IM = import_record_of(tag) or {}
    kind = import_kind(tag, D)
    step = start_step(D)
    text = f"step {step}: {n:,} readings"
    hlp = []
    if kind == "custom":
        ch = custom_changes(tag, D)
        dec_w = older_decode_word(D) if not ch else None
        hlp.append("Your settings (step 1, Import settings): " + ("; ".join(ch) if ch else
                                                 f"{OLDER_DECODE_WORD} (decoded by an older OCED with {dec_w}; nothing "
                                                 "of yours differs from SMS's default)" if dec_w else "your values")
                   + ".")
    elif kind == "older" and basis_pending(D):
        # (step 1 offers no change until its readings are back)
        hlp.append("Imported by an earlier version of OCED, kept as it is: " + basis_pending_note_of(D)
                   + ". Its import settings can be changed once " + ("it can be read." if
                                                                     (default_of(D).get("basis") or {}).get("why")
                                                                     else "its readings are back."))
    elif kind == "older":
        hlp.append("Imported by an older OCED rule" + (f": {'; '.join(DF['older'])}" if DF.get("older") else "")
                   + ". Step 1 imports it with today's rule.")
    elif kind == "failed":
        hlp.append(f"SMS's import of this file failed ({DF['error']}): the readings as the file gives them.")
    if harvest:
        mn, has_imp = import_min_yield(tag)
        if has_imp:
            # the import's own value with two decimals and its unit (0.4.6; 0 is '0.00 bu/ac', no value 'none')
            mn_imp = (IM.get("resolved") or {}).get("min_yield")
            text += " · S0 minimum " + (f"{float(mn_imp):,.2f} bu/ac" if mn_imp not in (None, si.AUTO) else "none")
            src_min = (IM.get("sources") or {}).get("min_yield")
            hlp.append("S0 takes the minimum of this file's import (the import left out the readings below it)."
                       if mn is not None else
                       "S0 minimum: none above 0, as SMS's generic import of a point file has none: S0 leaves "
                       "out only a reading with no plausible position or no dry yield, or a negative one; readings at "
                       "0 stay, as in SMS." if src_min == si.SRC_POINT else
                       "S0 minimum: none, as the import settings of this file have none above 0"
                       + (f" ({SOURCE_LABEL.get(src_min, src_min)})" if src_min else "")
                       + ": S0 leaves out only a reading with no plausible position or no dry yield, or a negative "
                         "one.")
        else:
            m3 = float(min3 or 0)
            text += " · S0 minimum " + ("none" if m3 <= 0 else f"{m3:,.2f} bu/ac")
            hlp.append("Not imported as SMS: S0 takes the minimum of step 3 (S0 minimum, in the settings).")
    elif kind == "as_is":
        hlp.append("A planter or sprayer file is used as written.")
    E_ = edits_of(tag) if harvest else None
    if E_ and not E_.get("error") and (E_.get("remove") or E_.get("keep")):
        text += (f" · edits by hand: {len(E_.get('remove') or []):,} removed"
                 + (f", {len(E_.get('keep') or []):,} kept" if E_.get("keep") else ""))
        hlp.append("Edits by hand (Play the harvest of steps 2 and 4, one edits file): the cleaning removes the readings "
                   "removed by hand in its step SM, after Optimize Swath Widths.")
    st.markdown(f"Starts from {brand.import_badge(kind)} {html.escape(text)}", unsafe_allow_html=True,
                help=" ".join(hlp) or None)
    if pending:
        st.caption(":orange[Step 1 has values not applied: the cleaning uses the import above.]")


SEQ_HELP = ("The sequence of Ag Leader SMS Advanced: S0 the import check, S1 the clip to the field boundary, S2 "
            "Optimize Swath Widths, then the mean ± k SD of the moisture, the speed and the dry yield (another yield "
            "pass while the SD falls by more than 25 %). The full text: What OCED reads, in the sidebar.")
A3_SEQ_HELP = ("S0: no position, or the main attribute missing or at or below the minimum (no product applied). S1: "
               "the clip to the field boundary. Then one 3-sigma step per attribute, the speed first: the mean ± k SD "
               "of the points still alive; the main attribute again while its SD falls by more than 25 %.")
SMS3S_TEXT = ("S0 import check (no position, no yield, dry yield below the SMS import minimum) · S1 Clip To Field "
              "Boundary (the readings outside the boundary of the file by any distance, or on its edge) · S2 Optimize "
              "Swath Widths (overlapping strips removed or narrowed, per-area values scaled) · S3 and S4, the moisture "
              "and the speed in the order of the filters (More settings), and S5 dry yield: keep the mean ± k SD of "
              "the points still alive (a reading without a moisture or a speed is not removed by that filter), "
              "another yield pass while the SD falls by more than 25 %. With several combines, the combine factor "
              "runs after these steps when you switch it on.")
GROUP_SHORT = {"auto": "auto", "task": "per task", "machine": "per combine", "field": "one for the field"}


def settings_summary(tag: str, IS_Y: bool, P0: dict, n_combines: int = 0) -> str:
    """The line of step 3's folded settings: 'k 3.0 · auto · 3 passes · S1-S5 on · boundary ✓ · grower 110,000 lb,
    validate · combine factor off', from the values on screen (the widgets' state, else the saved settings)."""
    TKs = file_key(tag)
    B = ss.boundary.get(tag)
    BR = boundary_of(tag)                                # the boundary used: own, or the field files' (0.3.7)
    bnd = ("boundary ✓ (step 1)" if (BR and BR.get("source") == "field") else
           "boundary ✓" if (B and not B.get("needs_choice")) else "boundary: choose the field" if B else "no boundary")
    if not IS_Y:
        A = ss.a3set.get(tag) or {}
        k = ss.get(f"a3_k_{TKs}", A.get("k_sd", a3.DEFAULTS["k_sd"]))
        attrs = ss.get(f"a3_attrs_{TKs}", A.get("attributes") or [])
        mp = ss.get(f"a3_mp_{TKs}", A.get("max_passes", a3.DEFAULTS["max_passes"]))
        return " · ".join([f"k {float(k):.1f}", f"{len(attrs)} attribute{'s' if len(attrs) != 1 else ''}",
                           f"{int(mp)} passes", bnd])
    D0 = sms.DEFAULTS
    k = ss.get("k_sd", P0.get("k_sd", D0["k_sd"]))
    gb = ss.get("group_by", P0.get("group_by", "auto"))
    mp = ss.get("max_passes", P0.get("max_yield_passes", D0["max_yield_passes"]))
    fo = ss.get("filter_order") if ss.get("filter_order") in sms.FILTER_ORDERS else P0.get("filter_order")
    SI_ = sms.step_info(fo if fo in sms.FILTER_ORDERS else D0["filter_order"])
    on = {"S1": ss.get("t_clip", P0.get("clip", D0["clip"])), "S2": ss.get("t_swath", P0.get("swath", D0["swath"]))}
    for fid in ("S3", "S4"):
        a = SI_[fid]["attribute"]
        on[fid] = ss.get("t_moist" if a == "moisture" else "t_speed", P0.get(a, D0[a]))
    on["S5"] = ss.get("t_yield", P0.get("yield", D0["yield"]))
    off = [f for f, v in on.items() if not v]
    parts = [f"k {float(k):.1f}", GROUP_SHORT.get(gb, str(gb)), f"{int(mp)} passes",
             "S1-S5 on" if not off else ", ".join(off) + " off", bnd]
    G = ss.grower.get(tag) or {}
    w = ss.get(f"gw_w_{TKs}", G.get("weight"))
    if w:
        u = ss.get(f"gw_u_{TKs}", G.get("unit") or "lb")
        use = ss.get(f"gw_use_{TKs}", G.get("use") or "validate")
        parts.append(f"grower {er.ticket_label({'value': float(w), 'unit': u})}, {use}")
    else:
        parts.append("no grower's weight")
    if n_combines >= 2:
        parts.append("combine factor " + ("on" if ss.get(f"cf_on_{TKs}", combine_settings(tag)["on"]) else "off"))
    return " · ".join(parts)


def total_bu_of(df: pd.DataFrame, col) -> float | None:
    """The total bushels of a yield column (bu/ac): sum of (yield x area) over the readings with both, the area being
    distance x width (as the SMS Summary's total). None without the distance and width columns."""
    if df is None or not col or col not in df:
        return None
    a = area_of(df)
    if a is None:
        return None
    v = pd.to_numeric(df[col], errors="coerce").to_numpy(float)
    ok = np.isfinite(v) & np.isfinite(a) & (a > 0)
    return float((v[ok] * a[ok]).sum()) if ok.any() else None


def attr_meta(df: pd.DataFrame, col) -> tuple[str, str, str]:
    """(label, unit, kind) of a column as the map's pills name it: ATTR_INFO, else the detected key's DET_INFO, else
    the column itself (numeric)."""
    if col in ATTR_INFO:
        return ATTR_INFO[col]
    det = yc.detect_columns([c for c in df.columns if c not in ("lon", "lat")])
    k = {v: k for k, v in det.items() if v}.get(col)
    return DET_INFO[k] if k in DET_INFO else (str(col), "", "viridis")


def is_yield_attr(df: pd.DataFrame, col) -> bool:
    """A yield attribute (a per-acre volume, bu/ac): the boxes then also show its total in bushels."""
    return bool(col) and attr_meta(df, col)[1] == "bu/ac"


def total_label(df: pd.DataFrame, col) -> str:
    """'Total wet bu' for a wet yield, else 'Total dry bu'."""
    return "Total wet bu" if attr_meta(df, col)[0].lower().startswith("wet") else "Total dry bu"


def chosen_attr(map_key: str | None, df: pd.DataFrame) -> str | None:
    """The attribute chosen on the pills of the map under the boxes (explorer key map_key), when it is a numeric column
    of df; None otherwise (the boxes then show their default attribute)."""
    if not map_key or df is None:
        return None
    c = ss.get(f"attr_{map_key}")
    if not c or c not in df.columns or c in ("lon", "lat"):
        return None
    if attr_meta(df, c)[2] in ("cat", "time"):
        return None
    return c if pd.to_numeric(df[c], errors="coerce").notna().any() else None


def _lower_label(lab: str) -> str:
    """'Moisture' -> 'moisture' in 'Mean moisture'; a label with capitals inside (an acronym, a column name) stays."""
    return lab[:1].lower() + lab[1:] if lab[:1].isupper() and (len(lab) < 2 or lab[1:2].islower()) else lab


def attr_cards(df: pd.DataFrame, col: str, base: pd.DataFrame | None = None, base_word: str | None = None,
               suffix: str = "", help_word: str = "the readings") -> list:
    """The boxes of one attribute (the one chosen on the map): its plain mean, its area-weighted average (the SMS
    Average) and, for a yield attribute, its total in bushels, with its unit; each with its difference to the same
    column of base (when base has it), followed by base_word ('vs SMS default')."""
    lab, unit, _ = attr_meta(df, col)
    u = f" {unit}" if unit else ""
    bb = base if (base is not None and col in base) else None
    name = _lower_label(lab)

    def d(a, b, unit_=u):
        if a is None or b is None:
            return None
        x = a - b
        return ("0" if abs(x) < 0.005 else f"{x:+,.2f}") + unit_ + (f" {base_word}" if base_word else "")
    m, av = _mean_of(df, col), avg_of(df, col)
    cards = []
    if m is not None:
        cards.append({"label": f"Mean {name}{suffix}", "value": f"{m:,.2f}{u}",
                      "delta": d(m, _mean_of(bb, col) if bb is not None else None),
                      "help": f"The plain mean of {col} over {help_word} (as SMS Edit Legend)."})
    if av is not None:
        cards.append({"label": f"Average {name}{suffix}" + (" (SMS)" if per_area(unit) else ", area-weighted"),
                      "value": f"{av:,.2f}{u}", "delta": d(av, avg_of(bb, col) if bb is not None else None),
                      "help": f"{col} weighted by the area of each reading (distance x width): sum of (value x area) / "
                              "sum of area" + (", the SMS summary's Average." if per_area(unit) else ".")})
    if is_yield_attr(df, col):
        t = total_bu_of(df, col)
        if t is not None:
            cards.append({"label": total_label(df, col) + suffix, "value": f"{t:,.2f} bu",
                          "delta": d(t, total_bu_of(bb, col) if bb is not None else None, " bu"),
                          "help": f"The total of {col}: sum of (yield x distance x width) over {help_word} (the "
                                  "average x the area)."})
    return cards


SA_DIR = "small_area"
SA_MAP_MARGIN_M = 10.0           # the map draws the readings whose strip comes within this of a polygon
SA_MAP_MAX = 6000                # at most this many readings drawn (the counted ones first); the map says so
# the strips of the map (0.4.0: the general map's strips, strips_layer, on its colour scale of the dry yield): a kept
# reading's whole strip in its yield's colour, faint (SA_STRIP_ALPHA), the part inside the line strong (rgba_of's,
# without an outline, as the general map); a reading the cleaning removed in orange, one removed by hand (Edit points)
# in purple, one the import left out in blue, outlined so, as before. 0.4.2: a reading the cleaning removed whose strip
# reaches into a polygon (inside the plot's line) in the grey the harvest replay paints a removed reading with
# (engine/replay_player.html const GREY, engine.replay.player_grey; a test keeps them equal), its whole strip and the
# part inside the line, as Play the harvest shows it; one removed outside every polygon stays outlined in orange
SA_YIELD = "Yld_Vol_Dr"          # the column whose label, unit and colour map (ATTR_INFO) the map takes: the dry yield
SA_STRIP_ALPHA = 90
SA_GREY = "#5E6B79"              # the replay's grey of a removed reading (replay_player.html GREY)
SA_GREY_RGB = [int(SA_GREY[1:3], 16), int(SA_GREY[3:5], 16), int(SA_GREY[5:7], 16)]
# 0.4.4: a reading removed from a plot or put back in it by hand here (step 5) in the replay's colours of the edits by
# hand (engine/replay_player.html const COL_RM, removed by hand, #C2185B = 194, 24, 91, and COL_KP, kept by hand,
# #0B63CE = 11, 99, 206; a test keeps them equal), written out so each table stands on its own
SA_HAND_RM = "#C2185B"
SA_HAND_KP = "#0B63CE"
# 0.4.6: a reading the field boundary's clip left out before the cleaning ('clipped'), apart from one the import left
# out, in the Olds College navy
SA_FILL = {"removed": [245, 166, 35, 120], "hand": [171, 71, 188, 130], "left_out": [0, 156, 222, 110],
           "removed_in": SA_GREY_RGB + [150], "plot_removed": [194, 24, 91, 120], "plot_back": [11, 99, 206, 110],
           "clipped": [0, 53, 142, 90]}
SA_LINE = {"removed": [245, 166, 35, 230], "hand": [171, 71, 188, 235], "left_out": [0, 156, 222, 230],
           "removed_in": SA_GREY_RGB + [235], "plot_removed": [194, 24, 91, 255], "plot_back": [11, 99, 206, 255],
           "clipped": [0, 53, 142, 230], "": [0, 0, 0, 0]}
SA_PART_GREY = SA_GREY_RGB + [220]   # the part inside the line of a reading the cleaning removed (rgba_of's alpha)


def small_area_files(tag: str, source) -> str:
    """The polygon file of the small area of a harvest file, kept in the work (<work>/small_area/<tag>/, outside
    clean/<tag>/, so a new cleaning never deletes it): source ('upload', [UploadedFile]) saved there, or ('path', str)
    copied there (a shapefile with its .shx, .dbf, .prj, .cpg). Returns its path; raises ValueError."""
    kind, val = source
    d = os.path.join(ss.workdir, SA_DIR, tag)
    if kind == "path":
        src = str(val or "").strip().strip('"')
        if not src or not os.path.isfile(src):
            raise ValueError(f"not found on this computer: {src or '(empty)'}")
        if os.path.splitext(src)[1].lower() not in er.AOI_EXTS:
            raise ValueError("not a polygon file: a .zip, a .shp (with its .shx, .dbf and .prj), a .geojson, a "
                             ".gpkg, a .kml or a .kmz")
        if os.path.normcase(os.path.dirname(os.path.abspath(src))) == os.path.normcase(os.path.abspath(d)):
            return os.path.abspath(src)                  # already the one kept in the work
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d, exist_ok=True)
        base, ext = os.path.splitext(src)
        parts = ([base + e for e in (".shp", ".shx", ".dbf", ".prj", ".cpg", ".qpj") if os.path.exists(base + e)]
                 if ext.lower() == ".shp" else [src])
        for q in parts:
            shutil.copy2(q, os.path.join(d, os.path.basename(q)))
        return os.path.join(d, os.path.basename(src))
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d, exist_ok=True)
    names = []
    for f in val:
        n = os.path.basename(f.name)
        with open(os.path.join(d, n), "wb") as fh:
            fh.write(f.getbuffer())
        names.append(n)
    main = plot_main_name(names)
    if not main:
        shutil.rmtree(d, ignore_errors=True)
        raise ValueError("no polygon file among the files given: a .zip, a .shp (with its .shx, .dbf and .prj), a "
                         ".geojson, a .gpkg, a .kml or a .kmz")
    return os.path.join(d, main)


def plot_main_name(names) -> str | None:
    """The main file of a polygon file given as several files (a shapefile as its .shp, .shx, .dbf, .prj, .cpg): the
    .shp, else the first file of a polygon file's extension; the file small_area_files and plot_upload_info read.
    None when there is none."""
    names = [os.path.basename(str(n)) for n in names]
    main = ([n for n in names if n.lower().endswith(".shp")] or
            [n for n in names if os.path.splitext(n)[1].lower() in er.AOI_EXTS])
    return main[0] if main else None


def plot_upload_name(files) -> str:
    """The name of a plot boundary uploaded (its files: UploadedFile or _Held): its main file (plot_main_name), else
    the first file given."""
    names = [os.path.basename(f.name) for f in files or []]
    return plot_main_name(names) or (names[0] if names else "")


def find_036_small_area(tag: str, SA0: dict, wd: str, flagged_zip: str | None = None) -> str | None:
    """The polygon file of a small area measured by 0.3.6 that was given by its path (0.3.6 read it in place and its
    record names the file only): looked for by its name in the work folder and in the folders of the work's input (the
    file's input, its folder and the folder above), and taken only when it holds the polygons of the record (the same
    names, the same areas to 1e-6) and, measured on the cleaning's flagged file, gives the record's kept figures (the
    same readings and acres): the same polygons in the same place. None when not found."""
    name = os.path.basename(str(SA0.get("file") or ""))
    if not name:
        return None
    dirs = []
    for r, ds, fs in os.walk(wd):
        if os.path.relpath(r, wd).count(os.sep) > 3:
            ds[:] = []
            continue
        if name in fs:
            dirs.append(r)
    D = (ss.datasets.get(tag) or {}) if isinstance(ss.get("datasets"), dict) else {}
    IM = D.get("sms_import") if isinstance(D.get("sms_import"), dict) else {}
    for root in (ew.input_root(D, wd), D.get("shp"), IM.get("all_readings"), ss.get("input_label")):
        if not root or not os.path.isabs(str(root)):
            continue
        d0 = str(root) if os.path.isdir(str(root)) else os.path.dirname(str(root))
        dirs += [d0, os.path.dirname(d0)]
    want = [(str(p["name"]), float(p.get("area_ac") or 0)) for p in SA0.get("polygons") or []]
    seen = set()
    for d in dirs:
        p = os.path.join(d, name)
        if os.path.normcase(p) in seen or not os.path.isfile(p):
            continue
        seen.add(os.path.normcase(p))
        try:
            polys, _ = sarea.read_polygons(p)
            crs = SA0.get("crs") or polys.estimate_utm_crs()
            got = list(zip(polys["name"].astype(str), (polys.to_crs(crs).area / sarea.M2_PER_AC).tolist()))
        except Exception:                                # noqa: BLE001 - not the file: looked for elsewhere
            continue
        if not (len(got) == len(want) and all(a == c and abs(b - d_) <= 1e-6 * max(1.0, d_)
                                              for (a, b), (c, d_) in zip(got, want))):
            continue
        if flagged_zip and os.path.exists(flagged_zip):
            try:
                M = sarea.detail_of(flagged_zip, p, sarea.rule_key(SA0.get("rule") or sarea.DEFAULT_RULE),
                                    margin_m=0.0)
            except Exception:                            # noqa: BLE001 - cannot be checked: not taken
                continue
            same = all(int(q["kept"]["readings"]) == int(r["kept"]["readings"])
                       and abs(float(q["kept"]["area_ac"] or 0) - float(r["kept"]["area_ac"] or 0))
                       <= 1e-6 * max(1.0, float(r["kept"]["area_ac"] or 0))
                       for q, r in zip(M["polygons"], SA0.get("polygons") or []))
            if not same:
                continue
        return p
    return None


def keep_small_area_file(tag: str):
    """Before a cleaning of tag: the polygon file of its small area kept where no cleaning deletes it. A small area of
    0.3.6 has its file in the cleaning's folder (clean/<tag>/small_area_input/), which a new cleaning empties: it is
    copied into <work>/small_area/<tag>/ first (small_area_files), and the small area points to the copy."""
    A = (ss.get("small_area") or {}).get(tag)
    if not A or not os.path.isfile(str(A.get("path") or "")):
        return
    d = os.path.abspath(os.path.join(ss.workdir, SA_DIR, tag))
    if os.path.normcase(os.path.dirname(os.path.abspath(A["path"]))) == os.path.normcase(d):
        return
    A["path"] = small_area_files(tag, ("path", A["path"]))


def small_area_extra(tag: str, res: dict, C_prev: dict | None) -> dict:
    """What the record of a small area measured again after a cleaning adds (engine.run.small_area_after_clean's
    extra): measured_after (the time of the cleaning), the edits' hash of this cleaning, and before: the figures of the
    cleaning shown until now (its time, its edits' hash, per polygon the kept figures and grain / ground's), when it was
    measured with the same polygon file and rule."""
    A = (ss.get("small_area") or {}).get(tag) or {}
    prev = ((C_prev or {}).get("R") or {}).get("small_area") if C_prev else None
    before = None
    if prev and prev.get("file") == os.path.basename(str(A.get("path"))) and prev.get("rule") == A.get("rule"):
        before = {"at": (C_prev or {}).get("at"),
                  "edits": ((C_prev.get("R") or {}).get("manual_edits") or {}).get("sha256"),
                  "polygons": [{"name": p["name"], "kept": dict(p["kept"]),
                                **({"ground": {f: p["ground"].get(f) for f in SA_BEFORE_FIGS}}
                                   if p.get("ground") else {})}
                               for p in prev.get("polygons") or []]}
    return {"measured_after": res.get("at"), "auto": True, "before": before,
            "edits": ((res.get("R") or {}).get("manual_edits") or {}).get("sha256")}


def small_area_again(tag: str, res: dict, C_prev: dict | None, log=lambda m: None):
    """After every cleaning of a harvest file whose small area is kept in the work: the small area measured again on
    the new cleaning (the reprocess after Edit points included). A polygon file gone or a failure is said in the log
    and under the table (the cleaning stands)."""
    A = (ss.get("small_area") or {}).get(tag)
    if not A or res.get("kind") != "sms":
        return
    if not os.path.exists(str(A.get("path") or "")):
        ss[f"sa_msg_{file_key(tag)}"] = (f"The small area was not measured again: its polygon file {A.get('path')} is "
                                         "no longer there.")
        return
    try:
        er.small_area_after_clean(res["R"], A["path"], A.get("rule") or sarea.DEFAULT_RULE, log=log,
                                  extra=small_area_extra(tag, res, C_prev), **small_area_opts(tag, A))
    except Exception as e:                               # noqa: BLE001 - the cleaning stands without it
        ss[f"sa_msg_{file_key(tag)}"] = f"The small area was not measured again: {type(e).__name__}: {e}"


def small_area_opts(tag: str, A: dict | None) -> dict:
    """The small area's options kept with the file (method, calibration CV, interior cut; 0.4.4 the hand edits of the
    plots) and the decoded file of the harvest file (the readings the import left out), as
    engine.run.small_area_after_clean takes them."""
    A = A or {}
    return {"method": sarea.method_key(A.get("method") or sarea.DEFAULT_METHOD), "cv_pct": sarea.cv_value(A.get("cv")),
            "interior_m": float(A.get("interior") or 0.0), "decoded": import_readings_of(tag),
            "plot_edits": A.get("plot_edits") or None}


def _sa_remove(tag: str):
    """'Remove the small area': it is no longer kept for the file, and the cleaning's record and report lose it."""
    (ss.get("small_area") or {}).pop(tag, None)
    (ss.get("plot_area") or {}).pop(tag, None)           # step 1's plot boundary goes with it
    ss.pop(f"sa_change_{file_key(tag)}", None)
    C = ss.cleaned.get(tag)
    if C:
        er.small_area_remove(C["R"], log=lambda m: None)
    ss[f"sa_msg_{file_key(tag)}"] = "The small area was removed (its polygon file stays in the work folder)."
    save_current(quiet=True)


SA_FT2_PER_AC = 43560.0
SA_NO_SPEED = {"left_out": "(not in the decoded reading)",
               "flagged": "(not available: the replay's card of the reading could not be made)"}


def sa_replay_cards(flagged_zip: str, rows) -> dict:
    """The replay's card of each of these rows of the flagged file (engine.replay.reading_cards, with the cleaning
    record beside the file for the 3-sigma limits and the step names) and the head of a card for a reading that is not
    in it (engine.replay.card_heads: the player's number, colour and name of each combine, whether it writes a clock):
    {"cards": {row: card}, "heads": ..., "error": None}. When they cannot be made, {"cards": {}, "heads": None,
    "error": the reason}: the small area's card then has its own lines, the map says why under it and the app's
    console logs it."""
    out = {"cards": {}, "heads": None, "error": None}
    try:
        # 0.4.6: the flagged file read once per version in this process (a hand edit does not read it again)
        g = sarea.cached_read("replay", flagged_zip, lambda: replay_view.rp._read(flagged_zip))
        out["heads"] = replay_view.rp.card_heads(g)
        if rows:
            out["cards"] = replay_view.rp.reading_cards(g, rows, record=sarea.cleaning_record(flagged_zip))
    except Exception as e:                               # noqa: BLE001 - the small area's lines stand without it
        out.update(cards={}, heads=None, error=f"{type(e).__name__}: {e}")
        print(f"OCED small area map: the replay's card of the readings could not be made ({out['error']})",
              file=sys.stderr)
    return out


def _sa_n(v, unit: str = "") -> str:
    """A number of the small area's card: two decimals, thousands separated, its unit; '—' for none."""
    try:
        x = float(v)
    except (TypeError, ValueError):
        return "—"
    return (f"{x:,.2f}" + (f" {unit}" if unit else "")) if np.isfinite(x) else "—"


def _sa_cap(s) -> str:
    """A sentence with its first letter in capitals and the rest as written (a step code such as S5a stays S5a)."""
    s = str(s)
    return s[:1].upper() + s[1:]


def sa_reading_card(D: dict, j: int, p: dict, full: list, tip: dict, rc: dict | None, most: tuple | None = None,
                    heads: dict | None = None, cleaned: dict | None = None) -> dict:
    """The card of one reading of the small area's map (a click on it), 0.4.2. head and rows: the replay's card of the
    reading (rc, engine.replay.reading_cards' entry of its flagged row); a reading the import left out, or any reading
    when the replay's card could not be made, has its own values in the same lines and words, and its combine's number
    and colour from heads (engine.replay.card_heads) when its machine is a combine of the flagged file. The replay's
    small area line comes before the state: most = (the polygon where the reading counts most, its share inside in
    0.1 %), small_area.counts_most, the polygon and figure Play the harvest names; no line when the strip has no part
    inside a polygon, as the player. sa_rows: the small area's lines of the polygon p clicked, exact (the hover's
    share inside and bushels, the area inside, its part of the polygon's grain and ground). title / lines: the whole
    calculation (small_area.ground_card_text). Two decimals and a unit on every number. Display only. cleaned (0.4.4):
    the polygon's {flagged row: (ac, bu)} of the cleaned map average, for the line of a reading put back by hand (the
    figures it counts in, sa_put_back_text)."""
    from engine import replay as rp_
    E = html.escape
    name = str(p["name"])
    touch, full_ac, sh = bool(D["touch"][j]), float(D["full_ac"][j]), float(D["share"][j])
    src = str(D["src"][j])
    if rc:
        head = {k: rc.get(k) for k in ("num", "color", "name", "clock")}
        rows = [dict(r) for r in rc.get("rows") or []]
    else:
        mo = D.get("moisture")
        stt = str(D["status"][j])
        st_ = (_sa_cap(sarea.CLIPPED_TEXT) if sarea.clipped_by_boundary(D, j)      # 0.4.6: the boundary's clip
               else f"Left out by the import ({D['step'][j] or '?'})" if stt == "left_out"
               else _sa_cap(sarea.HOVER_STATUS.get(stt, stt).format(by=str(D["removed_by"][j] or "?"))))
        why = SA_NO_SPEED["left_out" if (stt == "left_out" or src != "flagged") else "flagged"]
        rows = [{"label": "Dry yield", "html": f"<b>{_sa_n(D['yield'][j])}</b> bu/ac",
                 "text": f"{_sa_n(D['yield'][j])} bu/ac"},
                {"label": "Moisture", "html": f"<b>{_sa_n(mo[j] if mo is not None else None)}</b> %",
                 "text": f"{_sa_n(mo[j] if mo is not None else None)} %"},
                {"label": "Speed", "html": f"<b>—</b> mph <i>{E(why)}</i>", "text": f"— mph {why}"},
                {"label": "Swath width",
                 "html": f"<b>{_sa_n(D['wid_ft'][j])}</b> ft · distance <b>{_sa_n(D['len_ft'][j])}</b> ft",
                 "text": f"{_sa_n(D['wid_ft'][j])} ft · distance {_sa_n(D['len_ft'][j])} ft"},
                {"label": "State", "html": E(st_), "text": st_}]
        m = str(D["machine"][j])
        cb = ((heads or {}).get("combines") or {}).get(m) or {}
        head = {"num": cb.get("num"), "color": cb.get("color"), "name": cb.get("name") or m or "Combine",
                "clock": rp_.clock_of_text(D["time"][j], (heads or {}).get("has_clock", True),
                                           (heads or {}).get("src_fmt"))}
    # the replay's small area line (replay_player.html cardHtml): the polygon where the reading counts most, its share
    # rounded to 0.1 % as the replay sends it (written with two decimals), and that polygon's grain / ground
    if most:
        pm, q = most
        gm = _sa_n((pm.get("ground") or {}).get("dry_yield_bu_ac"))
        rows.insert(next((i for i, r in enumerate(rows) if r["label"] == "State"), len(rows)),
                    {"label": "Small area",
                     "html": f"<b>{E(str(pm['name']))}</b> · {_sa_n(q / 10)} % of its strip inside · grain / ground "
                             f"<b>{gm}</b> bu/ac",
                     "text": f"{pm['name']} · {_sa_n(q / 10)} % of its strip inside · grain / ground {gm} bu/ac"})
    # the small area's lines of the polygon clicked: the hover's (with two decimals), the area inside, its part of it
    G = p.get("ground") or {}
    hd = sarea.hand_of(D, j)                            # 0.4.4: removed from this plot or put back in it by hand
    if hd == "removed":
        sa_rows = [{"label": "By hand", "text": f"removed from {name}: not counted in this plot"},
                   {"label": "Area inside",
                    "text": f"{_sa_n(float(D['clip_ac'][j]) * SA_FT2_PER_AC)} ft² of "
                            f"{_sa_n(full_ac * SA_FT2_PER_AC)} ft² ({_sa_n(100 * sh)} %), not counted"}]
    elif touch and full_ac > 0:
        sa_rows = [{"label": tip["shl"],
                    "text": f"{_sa_n(100 * sh)} % of its strip · {_sa_n(D['grain'][j], 'bu')}"},
                   {"label": "Area inside",
                    "text": f"{_sa_n(float(D['clip_ac'][j]) * SA_FT2_PER_AC)} ft² of "
                            f"{_sa_n(full_ac * SA_FT2_PER_AC)} ft² ({_sa_n(100 * sh)} %)"}]
        gb, ga = G.get("grain_bu"), G.get("ground_ac")
        part = []
        if gb:
            part.append(f"{_sa_n(100 * float(D['grain'][j]) / float(gb))} % of its grain ({_sa_n(gb, 'bu')})")
        if ga:
            part.append(f"{_sa_n(100 * float(D['ground_ac'][j]) / float(ga))} % of its ground ({_sa_n(ga, 'ac')})")
        if part:
            sa_rows.append({"label": f"Part of {name}", "text": " · ".join(part)})
    else:
        sa_rows = [{"label": tip["shl"], "text": tip["sh"]}]           # outside it, or no area: no number
    if hd == "put_back":
        sa_rows.insert(0, {"label": "By hand", "text": sa_put_back_text(D, j, name, cleaned)})
    # the 'Reading:' line (machine · time as in the file · record): a decoder that writes UTC (a John Deere file) has
    # its time said to be UTC there, as the head above writes this computer's clock time (engine.replay.reading_times)
    title = str(full[0])
    tt = str(D["time"][j] or "")
    if tt and (heads or {}).get("src_fmt") in rp_.UTC_FORMATS and tt in title:
        title = title.replace(tt, tt + " UTC (as in the file)", 1)
    return {"title": title, "lines": full[1:], "head": head, "rows": rows, "sa_rows": sa_rows, "polygon": name}


def sa_card_html(card: dict) -> str:
    """The html of a card of the small area's map (class oced-sa-card, app/brand.py): a reading's, the replay's card
    (its head: the combine's number and name, date and time; its rows) then the small area's lines of the polygon
    clicked and the whole calculation; a polygon line's, its title and lines."""
    E = html.escape
    if not card.get("rows"):
        return (f'<div class="oced-sa-card"><div class="ch"><b>{E(card["title"])}</b></div><ul>'
                + "".join(f"<li>{E(x)}</li>" for x in card["lines"]) + "</ul></div>")
    H = card.get("head") or {}
    chip = (f'<span class="num" style="background:{E(str(H["color"]))}">{int(H["num"])}</span>'
            if H.get("num") and H.get("color") else "")
    out = [f'<div class="oced-sa-card"><div class="ch">{chip}<b>{E(str(H.get("name") or ""))}</b>'
           f'<span class="ct">{E(str(H.get("clock") or ""))}</span></div>',
           f'<div class="rec">Reading: {E(card["title"])}</div>']
    out += [f'<div class="cr"><span>{E(r["label"])}</span><span>{r["html"]}</span></div>' for r in card["rows"]]
    pg = card.get("polygon")
    out.append(f'<div class="sec">In the small area{": " + E(str(pg)) if pg else ""}</div>')
    out += [f'<div class="cr"><span>{E(r["label"])}</span><span>{E(r["text"])}</span></div>'
            for r in card.get("sa_rows") or []]
    out.append('<div class="sec">The whole calculation</div><ul>'
               + "".join(f"<li>{E(x)}</li>" for x in card["lines"]) + "</ul></div>")
    return "".join(out)


SA_BACK_GROUND = ("Put back changes nothing for grain / ground: it already counts every reading, those the cleaning "
                  "removed included.")


def sa_put_back_text(D: dict, j: int, name: str, cleaned: dict | None) -> str:
    """The card's line of a reading put back in plot `name` by hand (0.4.4): the figures it counts in, as its strip in
    the clean file counts under each figure's rule (the cleaned map average: cleaned, the polygon's {flagged row: (ac,
    bu)}; SMS's query: the grain / ground row's sms_in, its whole strip inside). 0.4.6: a reading put back with some
    of its values (the rows' 'partial') says which it was put back without and what that did
    (small_area.partial_text: the dry yield at the substitute moisture, the area not counted)."""
    in_cl = cleaned is not None and int(D["row"][j]) in cleaned
    in_sms = bool(D["sms_in"][j])
    pi = (D.get("partial") or {}).get(int(D["row"][j])) if hasattr(D, "get") else None
    tail = f"; {sarea.partial_text(pi)}" if pi else ""
    if in_cl and in_sms:
        return f"put back in {name}: counted in its cleaned map average and SMS's query" + tail
    if in_cl:
        return (f"put back in {name}: counted in its cleaned map average; not in SMS's query (its strip in the clean "
                "file is not whole inside)" + tail)
    if in_sms:
        return (f"put back in {name}: counted in SMS's query; not in its cleaned map average (its edge rule does not "
                "count its strip in the clean file)" + tail)
    return (f"put back in {name}: counted in neither its cleaned map average nor SMS's query (its strip in the clean "
            "file does not count under their rules)" + tail)


def sa_edit_of(D: dict, j: int, name: str, method: str, cleaned: dict, det: dict, rule: str = "clip",
               subst=None) -> dict:
    """What the card of an entry of the small area's map offers by hand (0.4.4), in the plot of the entry (name):
    {poly, id (the reading's id, small_area.reading_ids; None: no button), hand ('removed' / 'put_back' / '': Undo
    for an edited one), remove (counted in this plot under the figure chosen: grain / ground every reading with a part
    inside, the cleaned map average its counted readings, SMS's query its readings whose whole strip is inside),
    back (the figure is the cleaned map average or SMS's query and the reading is one the cleaning removed whose clean
    strip, det {flagged row: (area ac, yield, share, back_in, back_whole)} of small_area.measure's rows, has an area
    and would count in that figure: the cleaned map average under its edge rule `rule` (back_in), SMS's query with the
    whole strip inside (back_whole)), back_in (the figures a put back counts in, for the button's help), note (why
    there is no button, or SA_BACK_GROUND)}. 0.4.6, with back: subst, what a put back without its moisture would do
    before it is made (the moisture tick says it): {pct: the plot's substitute moisture `subst`
    (small_area.measure_all's M['subst']), own_pct: its own moisture (det's 6th item), yield_bu_ac: its dry yield, and small_area.at_substitute's
    yield at the substitute and why (None, or why it cannot be taken)}."""
    hd = sarea.hand_of(D, j)
    rid = str(D["id"][j]) if D.get("id") is not None else None
    stt, src, row = str(D["status"][j]), str(D["src"][j]), int(D["row"][j])
    inside = bool(D["touch"][j]) and float(D["share"][j]) > 0 and float(D["full_ac"][j]) > 0
    if method == "ground":
        counted = inside
    elif method == "sms":
        counted = src == "flagged" and stt == "kept" and bool(D["sms_in"][j])
    else:
        counted = src == "flagged" and stt == "kept" and row in cleaned
    d = det.get(row) if src == "flagged" else None
    strip = bool(method != "ground" and src == "flagged" and stt in ("removed", "hand") and d is not None
                 and d[0] > 0 and np.isfinite(d[1]) and d[2] > 0)
    b_in, b_whole = (bool(d[3]), bool(d[4])) if strip and len(d) > 4 else (strip, strip)
    back = strip and (b_whole if method == "sms" else b_in)
    figs = [f for f, ok in (("cleaned map average", b_in), ("SMS's query", b_whole)) if ok and strip]
    note = None
    if not hd:
        if method == "ground" and src == "flagged" and stt in ("removed", "hand"):
            note = SA_BACK_GROUND
        elif method != "ground" and sarea.clipped_by_boundary(D, j):           # 0.4.6
            note = ("Outside the field boundary (clipped before the cleaning): not in the clean file, so it cannot be "
                    "put back.")
        elif method != "ground" and stt == "left_out":
            note = "Left out by the import: not in the clean file, so it cannot be put back."
        elif method != "ground" and stt in ("removed", "hand") and not strip:
            note = f"Its strip in the clean file has no part inside {name}: nothing to put back."
        elif method == "sms" and stt in ("removed", "hand") and not back:
            note = (f"Its strip in the clean file is not whole inside {name}: SMS's query would not count it, so "
                    "putting it back would change nothing.")
        elif method != "ground" and stt in ("removed", "hand") and not back:
            r_ = sarea.rule_key(rule)
            note = ((f"Its point in the clean file is outside {name}: the cleaned map average (edge rule: the "
                     "reading's point inside) would not count it" if r_ == "point" else
                     f"Its strip in the clean file is not whole inside {name}: the cleaned map average (edge rule: "
                     "the whole strip inside) would not count it" if r_ == "full" else
                     f"Its strip in the clean file does not count in {name}'s cleaned map average")
                    + ", so putting it back would change nothing.")
        elif not counted and not back:
            note = f"Not counted in {name}'s {sarea.METHODS.get(method, method)}: nothing to remove."
    out = {"poly": str(name), "id": rid, "hand": hd, "remove": bool(counted and not hd and rid),
           "back": bool(back and not hd and rid), "back_in": figs, "note": note}
    if out["back"]:                                     # 0.4.6: the substitute before the put back
        own = float(d[5]) if len(d) > 5 and d[5] is not None and np.isfinite(d[5]) else None
        S_ = sarea.at_substitute(d[1], own, subst)
        out["subst"] = {"pct": subst, "own_pct": own, "yield_bu_ac": float(d[1]),
                        "yield_at_bu_ac": S_["yield_bu_ac"], "why": S_["why"]}
    return out


@st.cache_data(max_entries=6, show_spinner="Drawing the small area ...")
def small_area_map_data(flagged_zip: str, mt: float, poly: str, poly_mt: float, rule: str, method: str = "ground",
                        decoded: str | None = None, interior: float = 0.0, edits: str | None = None,
                        plots: str | None = None) -> dict:
    """The map of a small area (small_area.detail_of: the per-reading rows of measure(), within SA_MAP_MARGIN_M of the
    polygons), as pydeck data in WGS 84, drawn as the general map draws the readings (0.4.0: strips_layer's rows,
    'polygon', 'rgb', 'v', on rgba_of's colour scale of the dry yield, lo to hi the 2nd to 98th percentile of the
    readings counted): strips (every reading drawn: the whole strip in its yield's colour, faint; a reading the
    cleaning removed in orange, by hand in purple, left out by the import in blue, outlined so), parts (the part
    counted, in its yield's colour), the polygon lines and their sums; each reading's hover fields (map_tooltip with
    SA_TIP_MORE: 'v' the yield as fmt_value writes it, small_area.ground_hover_fields' st / shl / sh / ck; a line's
    'plot', small_area.ground_sum_fields') and the index 'c' of its card in cards (the whole calculation,
    small_area.ground_text, that a click shows under the map; the polygon lines' cards after the readings'). At most
    SA_MAP_MAX entries (the counted ones first). 0.4.2: a reading the cleaning removed whose strip reaches into ANY
    polygon is grey (SA_GREY, the replay's) wherever it is drawn, its strip and the parts inside (decided per reading,
    not per polygon: a reading inside one plot and near the next is grey for both); one removed outside every polygon
    stays orange. A reading near two polygons is in the rows of both: its whole strip is drawn once (from the polygon
    where it counts most, small_area.counts_most, else the first), its part inside each polygon with that polygon's
    card. Each reading's card (sa_reading_card) leads with the replay's card of the reading
    (engine.replay.reading_cards: dry yield, moisture and speed with the 3-sigma limits, swath width and distance, the
    small area line of the polygon where it counts most, the state), then the small area's lines of the polygon
    clicked and the whole calculation (small_area.ground_card_text: two decimals and units). n_drawn, n_all, n_hand,
    n_auto, n_grey, n_out and n_left count readings, each once; card_note: why the replay's card could not be made
    (None when it could). Display only: the figures (detail_of) are the ones the table, the report and the record
    have. 0.4.4: edits (the work's hand edits of the plots as JSON, sa_edits_json; None: none) measured as the table
    measures them: an entry removed from its plot by hand is drawn in the replay's colour of a reading removed by
    hand (SA_HAND_RM), its part not drawn (not counted); one put back in the replay's colour of a reading kept by
    hand (SA_HAND_KP), its part in its yield's colour; the reading's whole strip is drawn from its edited entry; each
    reading's card has 'edit' (sa_edit_of: the buttons of the card); n_plot_removed / n_plot_back count readings.
    0.4.5: the map follows the figure shown (method), display only. grain / ground as before. The cleaned map average
    and SMS's query draw each reading of the flagged file at its strip in the clean file (measure's rows: Optimize
    Swath Widths narrows and moves some; a reading whose clean strip has no area, or none near a polygon, and one the
    import left out, as logged), strong only the readings the figure counts (SMS's query: kept, the whole clean strip
    inside, drawn whole; the cleaned map average: its counted readings under the edge rule, the clipped part under
    'clip', the whole strip under 'full' and 'point'), every other one faint; each reading's hover (shl / sh) and a
    line of its card (after 'By hand') say whether it counts in the figure shown and why not (removed by the
    cleaning and its step, by hand, from the plot by hand, left out by the import, its clean strip not whole inside,
    crossing the line, its point outside). method, fig_words, plot_counts [(polygon, counted drawn, the figure's
    readings)], n_strong (readings counted in a polygon), n_faint (kept readings drawn that count in none) and
    strong_rgb (the chip's colour) say it under the map (sa_state_legend, small_area_map_caption); the colour scale
    is the 2nd to 98th percentile of the readings the figure counts. Under those two figures a reading of the flagged
    file is coloured and labelled with its dry yield in the clean file (yield x Swath_Scl, yield_of: the yield they
    count), its card's figure line giving both when Swath_Scl changed it; the card's grain / ground lines are marked
    'Grain / ground · '; a plot line's hover (fd / fl / fg, SA_TIP_MORE) and card lead with the figure shown, its bu/ac
    and readings. The figures are not changed. 0.4.6: plots (a JSON list of plot names, sa_plots_json; None: every
    plot) are the plots whose readings are drawn (the plot picker above the map): the readings near them, at most
    SA_MAP_MAX, plus every reading removed from a plot or put back in it by hand, wherever it is and never cut by
    SA_MAP_MAX (its card holds Undo); every plot's line is drawn, the view fits the plots chosen; plot_counts, n_all and
    n_drawn count the plots chosen. Each card has its 'key' (a reading's: (its plot, 'flagged' / 'decoded', its row in
    that file); a plot line's: (its plot,)), by which a pick finds it again after an edit moves it in the list of the
    cards (the cleaned map average and SMS's query draw the counted readings first; _sa_pick, small_area_card).
    plots = SA_PLOTS_DEFAULT (no plot chosen above the map): the default plots (sa_default_plots), sized on the entries
    this map draws for each plot (every reading within SA_MAP_MARGIN_M of it, once per plot near it), so that the
    default view is drawn whole (under SA_MAP_MAX whenever its first plot fits); plots_drawn names them."""
    import geopandas as gpd
    # 0.3.7: every card says the grain, the clipped area, the part of the ground, SMS's query and the cleaned map
    # average of the reading; 0.4.5: the strips drawn strong are those of the figure shown (fig_of)
    M = sarea.detail_of(flagged_zip, poly, rule, margin_m=SA_MAP_MARGIN_M, method=method, decoded=decoded,
                        interior_m=interior, plot_edits=json.loads(edits) if edits else None)
    meth = sarea.method_key(method)
    rule_k = sarea.rule_key(M.get("rule") or rule)
    fig_words = {"ground": "grain / ground", "cleaned": "cleaned map average", "sms": "SMS's query"}[meth]
    RI, clean_fp, clean_y = {}, {}, {}                 # per polygon {flagged row: its index in measure's rows}
    if meth != "ground":
        for p in M["polygons"]:
            R_ = M["readings"].get(p["name"]) or {}
            ix = np.asarray(R_.get("idx", []), int).tolist()
            RI[p["name"]] = {r_: i_ for i_, r_ in enumerate(ix)}
            for i_, r_ in enumerate(ix):               # one strip per reading in the clean file, whichever polygon
                if r_ not in clean_fp and float(R_["full_ac"][i_]) > 0 and not R_["fp"][i_].is_empty:
                    clean_fp[r_] = R_["fp"][i_]
                # its dry yield in the clean file (Yld_Vol_Dr x Swath_Scl), the yield the two figures count
                clean_y.setdefault(r_, float(R_["yield"][i_]))

    def yield_of(k, j):
        """0.4.5: the dry yield entry j of polygon k is coloured and labelled with: under the cleaned map average and
        SMS's query a reading of the flagged file has its yield in the clean file (x Swath_Scl), as its strip there;
        grain / ground and a reading the import left out, the yield as logged."""
        D_ = M["ground_rows"][M["polygons"][k]["name"]]
        r_ = int(D_["row"][j])
        if meth != "ground" and str(D_["src"][j]) == "flagged" and r_ in clean_y:
            return clean_y[r_]
        return float(D_["yield"][j])

    def fig_of(k, j):
        """0.4.5: entry j of polygon k under the figure shown: (counted, the part drawn strong or None, the hover's
        label and line, the card's line; the last three None for grain / ground, whose own lines say it)."""
        name = M["polygons"][k]["name"]
        D = M["ground_rows"][name]
        hd = sarea.hand_of(D, j)
        if meth == "ground":
            return bool(D["touch"][j]) and hd != "removed", D["part"][j], None, None, None
        lab = f"{fig_words[:1].upper()}{fig_words[1:]} of {name}"
        src, stt, row = str(D["src"][j]), str(D["status"][j]), int(D["row"][j])
        if src != "flagged" and sarea.clipped_by_boundary(D, j):        # 0.4.6: the boundary's clip, not the import
            why = "outside the field boundary: clipped before the cleaning, not in the clean file"
            return False, None, lab, "not counted: outside the field boundary", f"not counted: {why}"
        if src != "flagged":
            why = "left out by the import: not in the clean file"
            return False, None, lab, "not counted: left out by the import", f"not counted: {why}"
        if hd == "removed":
            why = f"removed from {name} by hand"
            return False, None, lab, f"not counted: {why}", f"not counted: {why}"
        R_ = M["readings"].get(name) or {}
        i_ = RI.get(name, {}).get(row)
        cl = M["cleaned_rows"].get(name) or {}
        counted = bool(D["sms_in"][j]) if meth == "sms" else row in cl
        pre = "put back by hand, " if hd == "put_back" else ""
        pre_h = "put back, " if hd == "put_back" else ""
        yl, yc = float(D["yield"][j]), clean_y.get(row)
        # the yield the strip is coloured with, when Swath_Scl changed it: the card says both
        ynote = (f" · its dry yield in the clean file {_sa_n(yc, 'bu/ac')} ({_sa_n(yl, 'bu/ac')} as logged x "
                 "Swath_Scl)" if yc is not None and np.isfinite(yc) and np.isfinite(yl) and abs(yc - yl) >= 0.005
                 else "")
        if counted and i_ is not None:
            if meth == "sms":
                # 0.4.6: a reading put back with some of its values: no bushels without its area or its yield
                pi_ = (R_.get("partial") or {}).get(row)
                bu = (0.0 if pi_ and (not pi_["area"] or pi_["yield_used_bu_ac"] is None) else
                      float(R_["yield"][i_]) * float(R_["full_ac"][i_]))
                how = f"its whole strip in the clean file inside {name}"
                part = R_["fp"][i_]
            else:
                bu = float(cl[row][1])
                sh_ = float(R_["share"][i_])
                how = (f"{_sa_n(100 * sh_)} % of its strip in the clean file inside {name}" if rule_k == "clip" else
                       f"its whole strip in the clean file inside {name}" if rule_k == "full" else
                       f"its point in the clean file inside {name}, its whole strip")
                part = R_["part"][i_]
            return (True, part, lab, f"{pre_h}counted · {_sa_n(bu, 'bu')}",
                    f"{pre}counted: {how} · {_sa_n(bu, 'bu')}{ynote}")
        if counted:                                    # counted, its clean strip not near: nothing strong to draw
            return True, None, lab, f"{pre_h}counted", f"{pre}counted{ynote}"
        if stt == "removed" and hd != "put_back":
            why = f"removed by the cleaning ({D['removed_by'][j] or '?'})"
            return False, None, lab, f"not counted: {why}", f"not counted: {why}{ynote}"
        if stt == "hand" and hd != "put_back":
            why = "removed by hand (Edit points)"
            return False, None, lab, f"not counted: {why}", f"not counted: {why}{ynote}"
        sh_ = float(R_["share"][i_]) if i_ is not None else 0.0
        w_ = str(R_["why"][i_]) if i_ is not None else "outside"
        if sh_ <= 0 or w_ == "outside":
            why, short = f"its strip in the clean file is outside {name}", "its clean strip is outside"
        elif meth == "sms" or w_ == "full_cross":
            why = (f"its strip in the clean file is not whole inside {name} ({_sa_n(100 * sh_)} % inside)"
                   + (" (edge rule: the whole strip inside)" if meth == "cleaned" else ""))
            short = "its clean strip is not whole inside"
        elif w_ == "point_out":
            why = f"its point in the clean file is outside {name} (edge rule: the reading's point inside)"
            short = "its clean point is outside"
        else:
            why, short = f"its strip in the clean file does not count in {name}", "its clean strip does not count"
        return False, None, lab, f"{pre_h}not counted: {short}", f"{pre}not counted: {why}{ynote}"
    if plots and not str(plots).lstrip().startswith("["):  # SA_PLOTS_DEFAULT: sized on the entries drawn
        sizes = {str(p["name"]): len((M["ground_rows"].get(p["name"]) or {}).get("idx", [])) for p in M["polygons"]}
        chosen = set(sa_default_plots({"polygons": M["polygons"], "plot_edits": json.loads(edits) if edits else None},
                                      sizes))
    else:
        chosen = set(json.loads(plots)) if plots else None  # 0.4.6: the plots whose readings are drawn (None: all)

    def key_of(k, j):
        """One reading, whichever polygon's rows hold it (a reading near two polygons is in the rows of both)."""
        D_ = M["ground_rows"][M["polygons"][k]["name"]]
        return str(D_["src"][j]), int(D_["row"][j])
    rows, inside, hand_e = [], set(), set()
    for k, p in enumerate(M["polygons"]):
        D = M["ground_rows"].get(p["name"])
        if not D:
            continue
        on = chosen is None or str(p["name"]) in chosen
        for j in range(len(D["idx"])):
            if D["touch"][j]:
                inside.add(key_of(k, j))
            hd_ = bool(sarea.hand_of(D, j))
            if on or hd_:                              # 0.4.6: an edited reading is drawn whatever plots are chosen
                rows.append((0 if D["touch"][j] else 1, k, j))
                if hd_:
                    hand_e.add((k, j))
    rows.sort()
    FG = {(k, j): fig_of(k, j) for c, k, j in rows}
    # the readings edited by hand first (never cut by SA_MAP_MAX: their cards hold Undo), then, under the cleaned map
    # average and SMS's query, the readings the figure counts
    rows.sort(key=lambda t: (0 if (t[1], t[2]) in hand_e else 1,
                             0 if (meth == "ground" or FG[(t[1], t[2])][0]) else 1, t))
    # 0.4.2: grey is a reading's state, not an entry's: a reading the cleaning removed whose strip touches ANY polygon
    # is grey wherever it is drawn (orange only outside every polygon; 0.4.6: any polygon, drawn or not); counts_most
    # is the polygon where it counts most (the replay's small area line names it, and the map draws the reading's
    # whole strip once, as that entry)
    most = sarea.counts_most(M)
    n_all = len({key_of(k, j) for c, k, j in rows})
    rows = rows[:max(SA_MAP_MAX, len(hand_e))]
    lead, edited = {}, {}
    for c, k, j in rows:
        key = key_of(k, j)
        if sarea.hand_of(M["ground_rows"][M["polygons"][k]["name"]], j) and key not in edited:
            edited[key] = (k, j)                       # 0.4.4: the whole strip drawn from its edited entry
        if key not in lead or (key in most and most[key][0] == k + 1):
            lead[key] = (k, j)
    lead.update(edited)
    det = {}                                           # per polygon {flagged row: its clean strip} (sa_edit_of)
    yv = [yield_of(k, j) for c, k, j in rows if (c == 0 if meth == "ground" else FG[(k, j)][0])]
    yv = np.asarray([v for v in yv if np.isfinite(v)], float)
    lo, hi = (float(np.nanpercentile(yv, 2)), float(np.nanpercentile(yv, 98))) if len(yv) else (0.0, 1.0)
    _lab, unit, cmap = ATTR_INFO[SA_YIELD]
    # 0.4.2: the replay's card of each flagged reading drawn (its file row), as Play the harvest writes it
    want = sorted({r for (s_, r) in lead if s_ == "flagged"})
    RC = sa_replay_cards(flagged_zip, want)
    fps, parts, meta, cards = [], [], [], []
    states = {}
    n_fig = {p["name"]: 0 for p in M["polygons"]}       # 0.4.5: the entries drawn that the figure counts, per plot
    counted_any = {}                                    # per reading: counted in the figure in a polygon
    for c, k, j in rows:
        name = M["polygons"][k]["name"]
        D = M["ground_rows"][name]
        key = key_of(k, j)
        whole = lead[key] == (k, j)                    # the entry that draws the reading's whole strip
        F_ = FG[(k, j)]
        # 0.4.5: the cleaned map average and SMS's query draw a flagged reading at its strip in the clean file
        g_ = clean_fp.get(key[1], D["fp"][j]) if (meth != "ground" and key[0] == "flagged") else D["fp"][j]
        fps.append(g_ if whole else None)
        parts.append(F_[1] if F_[0] else None)
        n_fig[name] += int(F_[0])
        counted_any[key] = counted_any.get(key, False) or F_[0]
        # 0.3.8: the hover is short (it fits beside the cursor); the whole calculation is the card under the map
        # that a click on the reading shows (cards[i], i in the drawn data as 'c')
        # raw text: the chart escapes every value it puts into the html tooltip itself (a polygon's name or a
        # reading's Rem_By may hold '<' or '&'; escaping here too would show '&lt;')
        tip = sarea.ground_hover_fields(D, j, name)
        full = sarea.ground_card_text(D, j, name, M["cleaned_rows"].get(name))
        rc = RC["cards"].get(key[1]) if key[0] == "flagged" else None
        mo = (M["polygons"][most[key][0] - 1], int(np.round(1000 * most[key][1]))) if key in most else None
        cards.append(sa_reading_card(D, j, M["polygons"][k], full, tip, rc, most=mo, heads=RC["heads"],
                                     cleaned=M["cleaned_rows"].get(name)))
        cards[-1]["key"] = (str(name), key[0], key[1])  # 0.4.6: the pick follows the reading, not its place
        if name not in det:
            R_ = M["readings"].get(name) or {}
            n_ = len(R_.get("idx", []))
            det[name] = dict(zip(np.asarray(R_.get("idx", []), int).tolist(),
                                 zip(np.asarray(R_.get("full_ac", []), float).tolist(),
                                     np.asarray(R_.get("yield", []), float).tolist(),
                                     np.asarray(R_.get("share", []), float).tolist(),
                                     np.asarray(R_.get("back_in", np.zeros(n_, bool)), bool).tolist(),
                                     np.asarray(R_.get("back_whole", np.zeros(n_, bool)), bool).tolist(),
                                     np.asarray(R_.get("moisture", np.full(n_, np.nan)), float).tolist())))
        cards[-1]["edit"] = sa_edit_of(D, j, name, method, M["cleaned_rows"].get(name) or {}, det[name],
                                       rule=M.get("rule") or rule, subst=(M.get("subst") or {}).get(name))
        if F_[2]:                                      # 0.4.5: the hover and the card say the figure shown
            tip = dict(tip, shl=F_[2], sh=F_[3])
            sr = cards[-1]["sa_rows"]
            for r_ in sr:                              # grain / ground's own lines, marked as its (not the figure's)
                if r_["label"] != "By hand":
                    r_["label"] = f"Grain / ground · {r_['label'][:1].lower()}{r_['label'][1:]}"
            sr.insert(1 if sr and sr[0]["label"] == "By hand" else 0, {"label": F_[2], "text": F_[4]})
        why = {"hand": "hand", "removed": "removed", "left_out": "left_out"}.get(str(D["status"][j]), "")
        if why == "left_out" and sarea.clipped_by_boundary(D, j):
            why = "clipped"                                # 0.4.6: the field boundary's clip, not the import
        if why == "removed" and key in inside:
            why = "removed_in"                             # removed by the cleaning, inside a polygon: the grey
        hd = sarea.hand_of(D, j)
        if hd:                                             # 0.4.4: removed from / put back in this plot by hand
            why = "plot_removed" if hd == "removed" else "plot_back"
        if hd or not str(states.get(key, "")).startswith("plot_"):
            states[key] = why
        meta.append((why, yield_of(k, j), tip, bool(D["touch"][j]), len(cards) - 1))
    G1 = gpd.GeoSeries(fps, crs=M["crs"]).to_crs(4326) if fps else []
    keep_parts = [q for q in parts if q is not None]
    G2 = iter(gpd.GeoSeries(keep_parts, crs=M["crs"]).to_crs(4326)) if keep_parts else iter([])
    # each reading's colour on the general map's scale (rgba_of) and its value as the general map's hover writes it
    rgb = rgba_of(np.asarray([m[1] for m in meta], float), "num", cmap, lo, hi, None)
    vtxt = [fmt_value(m[1], unit) for m in meta]

    def rings(g):
        out = []
        for q in getattr(g, "geoms", [g]):
            if getattr(q, "geom_type", "") == "Polygon" and not q.is_empty:
                out.append([[round(float(a), 8), round(float(b), 8)] for a, b in q.exterior.coords])
        return out

    strips, counted, pts = [], [], []
    for i, (g, q, (why, y, tip, cnt, ci)) in enumerate(zip(G1, parts, meta)):
        col = [int(x) for x in rgb[i]]
        fill = SA_FILL[why] if why else col[:3] + [min(col[3], SA_STRIP_ALPHA)]
        if g is not None and fps[i] is not None:       # the reading's whole strip, once (its lead entry)
            for r in rings(g):
                pts += r                                 # the view fits the strips drawn, not only the polygons
                strips.append({"polygon": r, "rgb": fill, "line": SA_LINE.get(why, SA_LINE[""]), "v": vtxt[i],
                               **tip, "c": ci})
        if q is not None:                                # its part inside this entry's polygon, with its card
            gq = next(G2)
            for r in rings(gq):
                counted.append({"polygon": r, "rgb": SA_PART_GREY if why == "removed_in" else col, "v": vtxt[i],
                                **tip, "c": ci})
    PG = gpd.GeoSeries(M["geoms"], crs=M["crs"]).to_crs(4326)
    lines = []
    for p, g in zip(M["polygons"], PG):
        tip = dict(sarea.ground_sum_fields(p), nrl="Readings")
        L_ = [sarea.ground_sum_card_text(p),
              sarea.polygon_sum_card_text(p).replace(p["name"] + ":", "cleaned map average:", 1)]
        if meth != "ground":                           # 0.4.5: the figure shown first, in the hover and the card
            Q_ = (p.get("sms") or {}) if meth == "sms" else (p.get("kept") or {})
            fw_ = f"{fig_words[:1].upper()}{fig_words[1:]}"
            tip = dict(tip, fd="inline", fl=fw_, nrl="Grain / ground readings",
                       fg=f"{_sa_n(Q_.get('dry_yield_bu_ac'), 'bu/ac')} · {int(Q_.get('readings') or 0):,} readings")
            if meth == "sms":
                a_ = Q_.get("area_ac")
                L_.insert(0, f"SMS's query: {int(Q_.get('readings') or 0):,} readings, "
                             f"{_sa_n(Q_.get('total_dry_bu'), 'bu')} / {_sa_n(a_, 'ac')} "
                             f"({_sa_n(None if a_ is None else float(a_) * SA_FT2_PER_AC, 'ft²')}) = "
                             f"{_sa_n(Q_.get('dry_yield_bu_ac'), 'bu/ac')}")
            else:
                L_ = L_[::-1]
        cards.append({"title": f"Polygon {p['name']}", "lines": L_, "key": (str(p["name"]),)})
        for r in rings(g):
            lines.append({"path": r, "plot": str(p["name"]), "hd": "none", "pd": "inline", **tip,
                          "c": len(cards) - 1})
            if chosen is None or str(p["name"]) in chosen:   # 0.4.6: the view fits the plots chosen
                pts += r
    # the chips and the caption count readings (each once, whichever polygons' rows hold it)
    n_of = {w: sum(1 for v in states.values() if v == w)
            for w in ("hand", "removed", "removed_in", "left_out", "clipped", "plot_removed", "plot_back")}
    # 0.4.5: what the strong readings are, per plot: drawn, and the figure's own count (the table's)
    own = {"ground": lambda p: (p.get("ground") or {}).get("readings"), "cleaned": lambda p: p["kept"].get("readings"),
           "sms": lambda p: (p.get("sms") or {}).get("readings")}[meth]
    plot_counts = [(str(p["name"]), int(n_fig[p["name"]]), int(own(p) or 0)) for p in M["polygons"]
                   if chosen is None or str(p["name"]) in chosen]
    n_faint = sum(1 for key, v in states.items() if v == "" and not counted_any.get(key))
    mid = rgba_of(np.asarray([(lo + hi) / 2.0], float), "num", cmap, lo, hi, None)
    strong_text = ("counted in grain / ground, the part of each strip inside the line (grey: removed by the cleaning)"
                   if meth == "ground" else
                   "counted in SMS's query, the readings the cleaning kept whose whole strip in the clean file is "
                   "inside" if meth == "sms" else
                   "counted in the cleaned map average, the part inside the line of the readings the cleaning kept "
                   "(edge rule: clipped by the line)" if rule_k == "clip" else
                   "counted in the cleaned map average, the readings the cleaning kept whose whole strip in the clean "
                   "file is inside (edge rule)" if rule_k == "full" else
                   "counted in the cleaned map average, the readings the cleaning kept whose point in the clean file "
                   "is inside, drawn whole (edge rule)")
    return {"method": meth, "fig_words": fig_words, "rule": rule_k, "plot_counts": plot_counts,
            "plots_drawn": [str(p["name"]) for p in M["polygons"] if chosen is None or str(p["name"]) in chosen],
            "n_plots": len(M["polygons"]), "n_hand_drawn": len({key_of(k, j) for (k, j) in hand_e}),
            "strong_text": strong_text, "max_drawn": SA_MAP_MAX,
            "n_strong": sum(1 for v in counted_any.values() if v), "n_faint": n_faint,
            "strong_rgb": [int(x) for x in mid[0][:3]] + [255],
            "strips": strips, "parts": counted, "lines": lines, "cards": cards, "n_drawn": len(states), "n_all": n_all,
            "n_hand": n_of["hand"], "n_auto": n_of["removed"] + n_of["removed_in"], "n_grey": n_of["removed_in"],
            "n_out": n_of["removed"], "n_left": n_of["left_out"], "n_clipped": n_of["clipped"],
            "card_note": RC["error"],
            "n_plot_removed": n_of["plot_removed"], "n_plot_back": n_of["plot_back"],
            "lon": [a for a, b in pts], "lat": [b for a, b in pts], "lo": lo, "hi": hi,
            "sums": [sarea.polygon_sum_text(p) for p in M["polygons"]], "rule_text": M["rule_text"]}


SA_LAYERS = ("sa-parts", "sa-strips", "sa-lines")  # the small area map's layer ids (a click: the first one picked)
SA_TIP_CLASS = "oced-sa-tip"
# the small area's lines of the hover, after the general map's 'Dry yield: v' / 'Plot <name>' (map_tooltip), in its
# pattern: a reading's (st, shl, sh: small_area.ground_hover_fields) shown where 'hd' is not 'none', a plot line's
# (gg, nr: small_area.ground_sum_fields; nrl its label, 'Grain / ground readings' under another figure) where 'pd' is
# 'inline', then the click (ck)
SA_TIP_MORE = ('<span style="display:{hd}"><br><b>Reading</b>: {st}<br><b>{shl}</b>: {sh}</span>'
               # 0.4.5: a plot line under the cleaned map average or SMS's query: that figure first (fd inline)
               '<span style="display:none;display:{fd}"><br><b>{fl}</b>: {fg}</span>'
               '<span style="display:none;display:{pd}"><br><b>Grain / ground</b>: {gg}<br><b>{nrl}</b>: {nr}'
               '</span><br><span style="color:#4B5563;font-size:11px">{ck}</span>')   # the replay card's grey
# the small area's hover kept inside the map: deck.gl puts its tooltip at the cursor (top left corner there) and never
# turns it, so near the map's right or bottom edge a tooltip runs out of the map and is cut. This observer moves the
# small area's tooltip (marked by SA_TIP_CLASS) to the left of / above the cursor when it would run out, with the CSS
# 'translate' property (deck.gl writes 'transform' at every move; 'translate' adds to it and is left alone).
SA_TIP_FIT_JS = """<script>
(function () {
  if (window.__ocedSaTipFit) return;
  window.__ocedSaTipFit = true;
  var G = 14;
  function fit(el) {
    if (!el.querySelector('.%s')) { if (el.style.translate) el.style.translate = ''; return; }
    var m = /translate\\((-?[\\d.]+)px,\\s*(-?[\\d.]+)px\\)/.exec(el.style.transform || '');
    var box = el.parentElement;
    if (!m || !box || el.style.display === 'none') return;
    var x = +m[1], y = +m[2], W = box.clientWidth, H = box.clientHeight, w = el.offsetWidth, h = el.offsetHeight;
    var dx = (x + G + w > W) ? -(w + G) : G, dy = (y + G + h > H) ? -(h + G) : G;
    if (x + dx < 0) dx = -x;
    if (y + dy < 0) dy = -y;
    var v = dx + 'px ' + dy + 'px';
    if (el.style.translate !== v) el.style.translate = v;
  }
  new MutationObserver(function (ms) {
    for (var i = 0; i < ms.length; i++) {
      var t = ms[i].target;
      if (t && t.classList && t.classList.contains('deck-tooltip')) fit(t);
    }
  }).observe(document.body, {attributes: true, attributeFilter: ['style'], subtree: true});
})();
</script>""" % SA_TIP_CLASS


def _sa_pick(k: str, sig: str):
    """The small area map's click (on_select): the card of the reading or polygon line picked (its index in the map
    data's cards, 'c', and 0.4.6 its card's 'key', from the keys of the cards drawn, sa_ckeys_<k>), kept in
    sa_pick_<k> with the map it belongs to; a click on nothing clears it."""
    ev = ss.get(f"sa_map_{k}") or {}
    sel = (ev.get("selection") if hasattr(ev, "get") else None) or {}
    objs = sel.get("objects") or {}
    pick = None
    for lid in SA_LAYERS:
        for o in objs.get(lid) or []:
            if isinstance(o, dict) and o.get("c") is not None:
                pick = int(o["c"])
                break
        if pick is not None:
            break
    keys = ss.get(f"sa_ckeys_{k}") or []
    out = {"sig": sig, "c": pick} if pick is not None else None
    if out is not None and 0 <= pick < len(keys):
        out["key"] = keys[pick]
    ss[f"sa_pick_{k}"] = out


def _md_text(s) -> str:
    """Plain text for st.markdown: the characters markdown (and its LaTeX) would read as markup escaped."""
    out = str(s)
    for ch in "\\`*_{}[]<>#|$~":
        out = out.replace(ch, "\\" + ch)
    return out


def small_area_card(MD: dict, k: str, sig: str, tag: str | None = None):
    """Under the small area's map: the whole card of the reading (or polygon line) clicked: the replay's card of the
    reading, the small area's lines and everything the hover showed before 0.3.8 (small_area.ground_card_text: what
    the cleaning or the import did with it, its yield and strip, the clip by the line, the grain counted, its part of
    the ground, SMS's query, the cleaned map average; on a polygon's line grain / ground's sum and the cleaned map
    average's, ground_sum_card_text and polygon_sum_card_text), with two decimals and units. 0.4.4, with tag: a
    reading's card has the buttons of its hand edit in the plot clicked (sa_edit_buttons)."""
    P = ss.get(f"sa_pick_{k}") or {}
    c = P.get("c") if P.get("sig") == sig else None
    cards = MD.get("cards") or []
    if c is not None and P.get("key"):                  # 0.4.6: the card of the reading picked, wherever it is now
        c = next((i for i, cd in enumerate(cards) if cd.get("key") == P["key"]), None)
    if c is None or not 0 <= int(c) < len(cards):
        return
    card = cards[int(c)]
    # 0.4.2: a reading's card is the replay's card of the reading (Play the harvest), then the small area's lines and
    # the whole calculation (sa_card_html); a polygon line's, its sums
    with st.container(key=f"sa_card_{k}"):
        st.html(sa_card_html(card))
        if tag and (card.get("edit") or {}).get("id"):
            if card["edit"].get("back") and not card["edit"].get("hand"):
                sa_back_values(card, tag)               # 0.4.6: the values to put back, ticked one by one
            sa_edit_buttons(card["edit"], tag, k)


# 0.4.6: a reading put back with some of its values (small_area.PART_RULE): a tick per value under the card of a
# reading that can be put back, all ticked (the whole reading, as before); 'Put back in this plot' (sa_hand_edit)
# reads them by these keys and keeps the values left out with the work's edits ('leave_out')
SA_BACK_KEY = "sa_bk|{tag}|{poly}|{rid}|{v}"
SA_BACK_HELP = {
    "yield": "Its dry yield counts in the plot's yield figures (the bushels, the area-weighted dry yield, the mean, "
             "min, max and SD). Left out, its area is not counted either (whatever its speed and swath width), so the "
             "plot's bushels over its acres stay its dry yield; its moisture still counts if ticked.",
    "moisture": "Its moisture counts in the plot's moisture mean. Left out, its dry yield (dried by the monitor at its "
                "own moisture) is taken at a substitute moisture, the mean moisture of the plot's readings the "
                "cleaning kept (the line of this tick says the number and the dry yield it gives).",
    "speed": "Its speed makes the strip's distance (the speed over the reading's time), and with the swath width its "
             "area. Left out, its area is not counted: no bushels and no weight in the area-weighted dry yield; its "
             "yield still counts in the mean, min, max and SD.",
    "width": "Its swath width makes, with the distance, the strip's area. Left out, its area is not counted: no "
             "bushels and no weight in the area-weighted dry yield; its yield still counts in the mean, min, max and "
             "SD. The cleaning has no 3-sigma limits for the swath width (Optimize Swath Widths, S2, narrows or cuts "
             "it)."}
SA_NO_WIDTH_LIMITS = "no 3-sigma step limits for the swath width"


def sa_value_state(r: dict) -> str:
    """The state of one value of a reading's card against the limits shown on its line (0.4.6, the ticks of Put
    back): from the line's 'check' (engine.replay.reading_cards: every limit shown, each said reached or not), per
    step 'below / above / inside the limits of S4', with ', a step it did not reach (removed before it)' for a step
    the reading never got to, so that no limit is said tested when it was not ('; ' between steps). A line without
    'check' (a card the replay could not make): 'outside its limits' when it carries the replay's arrow, else '' (it
    cannot say). The swath width: SA_NO_WIDTH_LIMITS."""
    if str(r.get("label")) == sarea.PUT_BACK_LABELS["width"]:
        return SA_NO_WIDTH_LIMITS
    ck = r.get("check")
    if not ck:
        t = str(r.get("text") or "")
        return "outside its limits" if ("▼" in t or "▲" in t) else ""
    if ck.get("value") is None:
        return "no value to compare with the limits" if ck.get("limits") else ""
    out = []
    for L in ck.get("limits") or []:
        w = f"{L.get('out') or 'inside'} the limits of {L['step']}"
        out.append(w if L.get("reached") else w + ", a step it did not reach (removed before it)")
    return "; ".join(out)


def sa_subst_text(E_: dict) -> str:
    """The words beside the moisture tick of a reading that can be put back (0.4.6): what unticking it does, with the
    numbers before the put back (sa_edit_of's 'subst'): 'unticked: its dry yield taken at the substitute moisture
    14.00 % (the mean of the plot's readings the cleaning kept): 98.29 bu/ac instead of 80.00 bu/ac', or why its dry
    yield would be left out too. '' without it."""
    S_ = E_.get("subst")
    if not S_:
        return ""
    if S_.get("why") is None and S_.get("yield_at_bu_ac") is not None:
        return (f"unticked: its dry yield taken at the substitute moisture {_sa_n(S_['pct'])} % (the mean of the "
                f"plot's readings the cleaning kept): {_sa_n(S_['yield_at_bu_ac'])} bu/ac instead of "
                f"{_sa_n(S_['yield_bu_ac'])} bu/ac")
    return f"unticked: {sarea.SUBST_WHY.get(S_.get('why'), 'no substitute')}: its dry yield would be left out too"


def sa_back_value_rows(card: dict) -> list:
    """The values of a reading's card that can be put back one by one (0.4.6): [{v (small_area.PUT_BACK_VALUES),
    label, text (the card's line: the value, its unit and the 3-sigma limits shown, ▼ / ▲ when it is outside the
    limits of a step it reached), state (sa_value_state: the value against every limit shown on its line, a step it
    did not reach said so; '' when the card has no limits for it; the swath width: SA_NO_WIDTH_LIMITS), more (the
    moisture: what unticking it does, sa_subst_text; else '')}], in the card's order (dry yield, moisture, speed,
    swath width)."""
    rows = {str(r.get("label")): r for r in card.get("rows") or []}
    out = []
    for v in sarea.PUT_BACK_VALUES:
        lab = sarea.PUT_BACK_LABELS[v]
        r = rows.get(lab) or {"label": lab}
        out.append({"v": v, "label": lab, "text": str(r.get("text") or "—"), "state": sa_value_state(r),
                    "more": sa_subst_text(card.get("edit") or {}) if v == "moisture" else ""})
    return out


def sa_back_values(card: dict, tag: str):
    """Under the card of a reading the cleaning removed that can be put back in the plot clicked (0.4.6): 'Put back
    these values', a tick per value (sa_back_value_rows: its value and the limits shown on its line, each said below,
    above or inside and whether the reading reached that step; the moisture with the substitute it would be taken
    at), all ticked; 'Put back in this plot' then puts back only the values ticked (sa_hand_edit). Nothing for a
    reading that cannot be put back, or one already edited here (its card says what returned; Undo takes it away)."""
    E_ = card.get("edit") or {}
    if not E_.get("back") or E_.get("hand") or not E_.get("id"):
        return
    st.markdown("**Put back these values**",
                help="Untick a value to leave it out of the plot's figures: only the values ticked return to "
                     f"{E_['poly']}'s figures (the cleaned map average and SMS's query). "
                     + _sa_cap(sarea.PART_RULE) + ".")
    for r in sa_back_value_rows(card):
        st.checkbox(_md_text(f"{r['label']}: {r['text']}" + (f" ({r['state']})" if r["state"] else "")
                             + (f" · {r['more']}" if r.get("more") else "")),
                    value=True, help=SA_BACK_HELP[r["v"]],
                    key=SA_BACK_KEY.format(tag=tag, poly=E_["poly"], rid=E_["id"], v=r["v"]))


def sa_edit_buttons(E_: dict, tag: str, k: str):
    """The buttons of a reading's card on the small area's map (0.4.4; sa_edit_of): 'Remove from this plot' for a
    reading counted in the plot clicked, 'Put back in this plot' for one the cleaning removed whose strip in the clean
    file would count in the figure chosen (the cleaned map average under its edge rule, SMS's query with the whole
    strip inside), 'Undo' for one edited here by hand; a short note when there is none (SA_BACK_GROUND for grain /
    ground). Each one measures that plot again (sa_hand_edit); the cleaning and its files are not touched."""
    name = E_["poly"]
    only = (f"Only {name} is measured again: the cleaning, the clean map, its files and the other plots stay as they "
            "are.")
    if E_.get("hand") or E_.get("remove") or E_.get("back"):
        with st.container(horizontal=True, vertical_alignment="center"):
            if E_.get("hand"):
                st.button("Undo", key=f"sa_undo_{k}", icon=":material/undo:", on_click=sa_hand_edit,
                          args=(tag, name, E_["id"], "undo"),
                          help=("This reading was " + ("removed from" if E_["hand"] == "removed" else "put back in")
                                + f" {name} by hand: Undo takes the edit away. " + only))
            if E_.get("remove"):
                st.button("Remove from this plot", key=f"sa_rmv_{k}", icon=":material/remove_circle:",
                          on_click=sa_hand_edit, args=(tag, name, E_["id"], "remove"),
                          help=f"The reading leaves every figure of {name}: grain / ground (its grain and the ground "
                               "its strip alone covered), the cleaned map average and SMS's query. " + only)
            if E_.get("back"):
                st.button("Put back in this plot", key=f"sa_back_{k}", icon=":material/add_circle:",
                          on_click=sa_hand_edit, args=(tag, name, E_["id"], "put_back"),
                          help=f"A reading the cleaning removed counted again in {name}'s "
                               + " and ".join(E_.get("back_in") or ["cleaned map average"])
                               + ", with its strip as the clean file has it (where that strip counts under each "
                               "figure's rule). " + SA_BACK_GROUND + " " + only)
    if E_.get("note"):
        st.caption(E_["note"])


def sa_measure_edits(tag: str, E_new) -> bool:
    """The hand edits of the plots of a harvest file set to E_new (small_area.plot_edits_of) and the plots measured
    again on the cleaning shown (engine.run.small_area_after_clean with them: the small area's CSV, shapefiles,
    figures, record and report section; the cleaning, its clean, flagged and DIFM files are not touched), the record's
    keys of the measure kept (measured after, before the edits by hand); the work saved. A failure keeps the edits of
    before and says why above the small area. True when measured."""
    A = (ss.get("small_area") or {}).get(tag)
    C = (ss.get("cleaned") or {}).get(tag)
    TK = file_key(tag)
    if not A or not C or not os.path.exists(str(A.get("path") or "")):
        ss[f"sa_msg_{TK}"] = "The plots were not measured again: the small area or its polygon file is not there."
        return False
    old = A.get("plot_edits")
    try:
        E_new = sarea.plot_edits_of(E_new)
    except ValueError as e:
        ss[f"sa_msg_{TK}"] = f"The hand edit was not kept: {e}"
        return False
    if E_new:
        A["plot_edits"] = E_new
    else:
        A.pop("plot_edits", None)
    SA = C["R"].get("small_area") or {}
    extra = {k_: SA[k_] for k_ in ("measured_after", "auto", "before", "edits") if k_ in SA}
    try:
        er.small_area_after_clean(C["R"], A["path"], A.get("rule") or sarea.DEFAULT_RULE, log=lambda m: None,
                                  extra=extra, **small_area_opts(tag, A))
    except Exception as e:                               # noqa: BLE001 - said above the small area, edits as before
        if old:
            A["plot_edits"] = old
        else:
            A.pop("plot_edits", None)
        ss[f"sa_msg_{TK}"] = f"The plots were not measured again ({type(e).__name__}: {e}): the hand edit was not kept."
        return False
    save_current(quiet=True)
    return True


def sa_hand_edit(tag: str, poly: str, rid: str, action: str):
    """A button of a reading's card (sa_edit_buttons): 'remove' (from the plot poly), 'put_back' (in it) or 'undo'
    (its hand edit in that plot taken away); then that plot measured again (sa_measure_edits). 0.4.6: a put back
    takes only the values ticked under the card (sa_back_values, keys SA_BACK_KEY: a value unticked is kept in the
    plot's 'leave_out'; no tick drawn, every value, as before); every value unticked puts nothing back and says so;
    Undo and Remove take the values left out of that reading away with its edit; the other readings' stay."""
    A = (ss.get("small_area") or {}).get(tag) or {}
    E = {n: {"remove": list(e.get("remove") or []), "put_back": list(e.get("put_back") or []),
             "leave_out": dict(e.get("leave_out") or {})}
         for n, e in (A.get("plot_edits") or {}).items()}
    e = E.setdefault(str(poly), {"remove": [], "put_back": [], "leave_out": {}})
    for k_ in ("remove", "put_back"):
        if rid in e[k_]:
            e[k_].remove(rid)
    e["leave_out"].pop(rid, None)
    if action in ("remove", "put_back"):
        e[action].append(rid)
    if action == "put_back":
        # the ticks under the card (sa_back_values; the key written as SA_BACK_KEY writes it)
        out = [v for v in sarea.PUT_BACK_VALUES if ss.get(f"sa_bk|{tag}|{poly}|{rid}|{v}") is False]
        if len(out) == len(sarea.PUT_BACK_VALUES):
            ss[f"sa_msg_{file_key(tag)}"] = ("Nothing was put back: every value of the reading was unticked. Tick at "
                                             "least one value to put back.")
            return
        if out:
            e["leave_out"][rid] = out
    sa_measure_edits(tag, E)


def sa_hand_clear(tag: str, k: str):
    """'Clear the hand edits of this plot' (sa_hand_panel): every hand edit of the plot chosen taken away, that plot
    measured again."""
    A = (ss.get("small_area") or {}).get(tag) or {}
    poly = ss.get(f"sa_hand_pick_{k}")
    E = {n: e for n, e in (A.get("plot_edits") or {}).items() if n != poly}
    sa_measure_edits(tag, E)


def sa_hand_panel(SA: dict, tag: str, k: str):
    """Under the small area's table (0.4.4): the readings removed from each plot or put back in it by hand, per plot
    (removed, put back, not applied, their ids: the record's 'hand' of each polygon) and 'Clear the hand edits of this
    plot'. Nothing without hand edits."""
    E = SA.get("plot_edits") or {}
    if not E:
        return
    names = [str(p_["name"]) for p_ in SA.get("polygons") or []]
    rows = []
    for p_ in SA.get("polygons") or []:
        H = p_.get("hand")
        if H:
            rows.append({"plot": str(p_["name"]), "removed by hand": len(H.get("removed") or []),
                         "put back by hand": len(H.get("put_back") or []),
                         "not applied": len(H.get("not_applied") or []),
                         "readings": sarea.hand_ids_text(H) or "-"})
    for n_, e_ in E.items():
        if n_ not in names:
            rows.append({"plot": n_, "removed by hand": 0, "put back by hand": 0,
                         "not applied": len(e_.get("remove") or []) + len(e_.get("put_back") or []),
                         "readings": sarea.HAND_WHY["no_plot"]})
    st.markdown("**Readings removed or put back by hand in the plots**",
                help=_sa_cap(sarea.HAND_RULE) + ". Each reading by its id: combine | dataset | record | time, as "
                     "Edit points names it."
                     # 0.4.6: a reading put back with some of its values ('without its moisture' after its id)
                     + (" " + _sa_cap(SA["part_rule"]) + "." if SA.get("part_rule") else ""))
    st.dataframe(pd.DataFrame(rows), hide_index=True, key=f"sa_hand_{k}",
                 column_config=sa_column_config(list(SA_HAND_COLS), SA_HAND_COLS, {}))
    st.caption("Only these plots were measured again with the readings above: the cleaning, the clean map, the clean "
               "and flagged files, the DIFM files and the other plots are as the cleaning wrote them. Click a reading "
               "on the map below for its card: Undo there takes one edit away.")
    if ss.get(f"sa_hand_pick_{k}") not in E:             # a plot cleared since: the choice starts again
        ss.pop(f"sa_hand_pick_{k}", None)
    with st.container(horizontal=True, vertical_alignment="bottom"):
        st.selectbox("Plot", list(E), key=f"sa_hand_pick_{k}")
        st.button("Clear the hand edits of this plot", key=f"sa_hand_clear_{k}", icon=":material/restart_alt:",
                  on_click=sa_hand_clear, args=(tag, k),
                  help="Every reading removed from this plot or put back in it by hand counts again as the cleaning "
                       "left it; the plot is measured again.")


def sa_state_legend(MD: dict) -> str:
    """The chips under the small area's map: what the colours of the strips that are not the yield's say (the replay's
    grey of a reading the cleaning removed inside a polygon, orange outside, purple by hand, blue left out by the
    import) and the polygon line, each with the readings drawn so (each reading counted once, n_grey / n_out of
    small_area_map_data); only the states the map has."""
    def chip(fill, line, text):
        f = "rgba({},{},{},{:.2f})".format(*fill[:3], fill[3] / 255)
        e = "rgba({},{},{},{:.2f})".format(*line[:3], line[3] / 255)
        return (f'<span style="display:inline-flex;align-items:center;gap:6px;margin:2px 14px 2px 0;'
                f'font-size:0.84rem"><span style="width:14px;height:12px;border-radius:3px;background:{f};'
                f'border:2px solid {e}"></span>{html.escape(text)}</span>')
    n_out = int(MD.get("n_out", int(MD.get("n_auto", 0)) - int(MD.get("n_grey", 0))))
    items = []
    if MD.get("strong_rgb"):                            # 0.4.5: what the strong readings are for the figure shown
        sc = MD["strong_rgb"]
        items.append(chip(sc, sc, f"Strong: {MD['strong_text']} ({int(MD.get('n_strong', 0)):,})"))
        if MD.get("method") != "ground" and MD.get("n_faint"):
            items.append(chip(sc[:3] + [SA_STRIP_ALPHA], [0, 0, 0, 0],
                              f"Faint: kept by the cleaning, not counted in {MD['fig_words']} "
                              f"({int(MD['n_faint']):,})"))
    if MD.get("n_grey"):
        items.append(chip(SA_PART_GREY, SA_LINE["removed_in"],
                          f"Removed by the cleaning, inside a polygon ({MD['n_grey']:,})"))
    if n_out > 0:
        items.append(chip(SA_FILL["removed"], SA_LINE["removed"],
                          f"Removed by the cleaning, outside every polygon ({n_out:,})"))
    if MD.get("n_hand"):
        items.append(chip(SA_FILL["hand"], SA_LINE["hand"], f"Removed by hand ({MD['n_hand']:,})"))
    if MD.get("n_left"):
        items.append(chip(SA_FILL["left_out"], SA_LINE["left_out"], f"Left out by the import ({MD['n_left']:,})"))
    if MD.get("n_clipped"):                              # 0.4.6: the field boundary's clip, apart from the import
        items.append(chip(SA_FILL["clipped"], SA_LINE["clipped"],
                          f"Outside the field boundary, clipped before the cleaning ({MD['n_clipped']:,})"))
    if MD.get("n_plot_removed"):                         # 0.4.4: the replay's colours of the edits by hand
        items.append(chip(SA_FILL["plot_removed"], SA_LINE["plot_removed"],
                          f"Removed from a plot by hand here ({MD['n_plot_removed']:,})"))
    if MD.get("n_plot_back"):
        items.append(chip(SA_FILL["plot_back"], SA_LINE["plot_back"],
                          f"Put back in a plot by hand here ({MD['n_plot_back']:,})"))
    items.append(chip([255, 214, 0, 0], [255, 214, 0, 255], "Polygon line"))
    return '<div style="display:flex;flex-wrap:wrap">' + "".join(items) + "</div>"


def small_area_map(C: dict, SA: dict, path: str, tag: str | None = None, maps=None):
    """Under the small-area table, the readings as the general map draws them (strips_layer on rgba_of's colour scale
    of the dry yield, legend's bar under the map, map_tooltip's hover): every reading near the polygons as its strip
    (faint; a reading the cleaning removed in the replay's grey when its strip reaches into a polygon, else in orange,
    by hand in purple, left out by the import in blue), the part counted strong, the polygon lines (yellow) with their
    names, the chips of those colours under the map (sa_state_legend); the mouse on a reading (a tap on a phone) shows
    the general map's hover with the small area's lines (what happened to it, the share inside and its bushels), a
    click the replay's card of the reading with the small area's lines and the whole calculation under the map
    (sa_card_html); on a polygon line its sums. 0.4.5: the map follows the figure the plots were measured with (the
    record's method; small_area_map_data), its title names it when it is not grain / ground; step 5 says above the
    table when step 1's choice differs (sa_figure_notice). 0.4.6: the plots whose readings are drawn are chosen
    above the map (sa_plot_picker; the readings edited by hand are always drawn), and a pick is kept by the card's
    key (the card stays on the reading picked after Remove, Put back or Undo)."""
    if pdk is None:
        return
    fz = (C["R"].get("files") or {}).get("flagged_zip")
    if not fz or not os.path.exists(fz) or not os.path.exists(path):
        return
    k = key_of(C["shp"])
    head = st.container()                                # the map's title, drawn above the picker once there is a map
    pick_box = st.container()                            # 0.4.6: the plot picker, filled once the map says its plots
    own = sa_plots_own(SA, k)                            # the plots chosen by hand, None: the default plots
    try:
        dec = import_readings_of(tag) if tag else None
        args = (fz, mtime(fz), path, mtime(path), SA.get("rule") or sarea.DEFAULT_RULE,
                sarea.method_key(SA.get("method") or sarea.DEFAULT_METHOD), dec, float(SA.get("interior_m") or 0.0))
        # 0.4.4: the hand edits of the plots as the record measured them (not in sig: a card stays open after an edit;
        # 0.4.6: nor the plots chosen, a card of a plot still drawn stays open)
        MD = small_area_map_data(*args, edits=sa_edits_json(SA),
                                 plots=SA_PLOTS_DEFAULT if own is None else sa_plots_json(SA, own))
    except Exception as e:                               # noqa: BLE001 - the table stands without the map
        with pick_box:                                   # the picker stays at hand (the default plots on the record)
            sa_plot_picker(SA, k)
        st.caption(f"The map of the small area cannot be drawn: {type(e).__name__}: {e}")
        return
    with pick_box:                                       # 0.4.6: the plots drawn (the default: the map's own)
        sa_plot_picker(SA, k, MD.get("plots_drawn"))
    if not MD["lon"]:
        return
    if maps is not None:
        with head:
            maps.title("Small area · the readings counted in each plot"     # 0.4.5: the figure the map follows
                       + (f" · {MD['fig_words']}" if MD.get("method", "ground") != "ground" else ""))
    sig = hashlib.md5(repr(args).encode("utf-8")).hexdigest()[:12]
    ss[f"sa_sig_{k}"] = sig                              # the map shown: a pick of another map is not shown
    ss[f"sa_ckeys_{k}"] = [cd.get("key") for cd in MD.get("cards") or []]   # 0.4.6: what a click picks (_sa_pick)
    label, unit, cmap = ATTR_INFO[SA_YIELD]
    lay = [strips_layer(pd.DataFrame(MD["strips"]), "sa-strips", line=True, auto_highlight=True),
           strips_layer(pd.DataFrame(MD["parts"]), "sa-parts", auto_highlight=True),
           pdk.Layer("PathLayer", id="sa-lines", data=pd.DataFrame(MD["lines"]), get_path="path",
                     get_color=[255, 214, 0], get_width=1, width_min_pixels=3, width_max_pixels=5, pickable=True)]
    # each polygon's name inside it, as the table names it (the hover of its line names it too)
    PI = plot_path_info(path, mtime(path))
    lay += plot_name_layers(PI.get("marks") if not PI.get("error") else None, label_id="sa-names", rings=False)
    st.html(SA_TIP_FIT_JS, unsafe_allow_javascript=True)
    deck(lay, MD["lon"], MD["lat"], 460, max_zoom=20,
         tooltip=map_tooltip(label, plots=True, more=SA_TIP_MORE, cls=SA_TIP_CLASS),
         on_select=functools.partial(_sa_pick, k, sig), key=f"sa_map_{k}")
    legend("num", cmap, MD["lo"], MD["hi"], unit, note="2nd to 98th percentile of the readings counted")
    st.html(sa_state_legend(MD))
    small_area_card(MD, k, sig, tag=tag if SA.get("method") else None)
    st.caption(small_area_map_caption(MD, legacy=not SA.get("method"), list_max=SA_LIST_MAX))
    pc = MD.get("plot_counts") or []
    if len(pc) > SA_LIST_MAX and SA.get("method"):      # 0.4.6: many plots: their counts folded, not in the caption
        with st.expander(f"Readings counted per plot on the map ({len(pc):,} plots)", type="compact"):
            st.dataframe(pd.DataFrame([{"plot": n_, "counted, drawn": a_, "counted by the figure": b_}
                                       for n_, a_, b_ in pc]), hide_index=True, key=f"sa_pc_{k}",
                         column_config={"plot": st.column_config.Column("Plot", help=SA_POLYGON_HELP),
                                        "counted, drawn": st.column_config.NumberColumn(
                                            "Readings counted, drawn", format="localized",
                                            help="The readings of the plot the figure counts that the map draws."),
                                        "counted by the figure": st.column_config.NumberColumn(
                                            f"Readings counted, {MD.get('fig_words') or 'grain / ground'}",
                                            format="localized", help="The readings the figure counts in the plot (the "
                                                              "table's).")})


# 0.4.6: the plots whose readings the small area's map draws (the plot picker above it)
SA_LIST_MAX = 10                 # more plots than this: a caption names their number and range, the list is folded
SA_PLOTS_DEFAULT = "default"     # small_area_map_data's plots when none is chosen: the default plots, sized there


def sa_plot_names(SA: dict) -> list:
    """The plots of a small-area record, in the table's order."""
    return [str(p_["name"]) for p_ in (SA or {}).get("polygons") or []]


def sa_default_plots(SA: dict, sizes: dict | None = None) -> list:
    """The plots the small area's map draws before any is chosen (0.4.6): the plots with hand edits, then the first
    plots in the table's order while what the map draws of them stays within SA_MAP_MAX; at least the first plot. A
    few plots: all of them. sizes: per plot the entries the map draws (small_area_map_data: every reading within
    SA_MAP_MARGIN_M of the plot, a reading near two plots once in each), the size the cap counts; without them, the
    plot's readings in the record (grain / ground's, else the cleaned map average's), which leaves out the margin."""
    names = sa_plot_names(SA)
    edited = set((SA or {}).get("plot_edits") or {})

    def size(p_):
        if sizes is not None:
            return int(sizes.get(str(p_["name"])) or 0)
        return int(((p_.get("ground") or p_.get("kept") or {}).get("readings")) or 0)
    out, n = [], 0
    for p_ in (SA or {}).get("polygons") or []:
        if str(p_["name"]) in edited:
            out.append(str(p_["name"]))
            n += size(p_)
    for p_ in (SA or {}).get("polygons") or []:
        name = str(p_["name"])
        if name in out:
            continue
        r = size(p_)
        if out and n + r > SA_MAP_MAX:
            break
        out.append(name)
        n += r
    return [x for x in names if x in out]


def _sa_plots_chosen(k: str):
    """The plot picker changed (0.4.6): its plots are the ones chosen by hand from now on; emptied, the default again
    (sa_plots_own)."""
    ss[f"sa_plots_own_{k}"] = bool(ss.get(f"sa_plots_{k}"))


def sa_plots_own(SA: dict, k: str) -> list | None:
    """The plots chosen by hand in the plot picker (0.4.6), in the table's order, or None: none chosen (or none of
    them in the record any more), the map draws the default plots (SA_PLOTS_DEFAULT)."""
    if not ss.get(f"sa_plots_own_{k}"):
        return None
    names = sa_plot_names(SA)
    got = set(ss.get(f"sa_plots_{k}") or [])
    cur = [x for x in names if x in got]
    return cur or None


def sa_plot_picker(SA: dict, k: str, drawn: list | None = None) -> list:
    """Above the small area's map (0.4.6): 'Plots on the map', the plots whose readings it draws: those chosen by hand
    (sa_plots_own; a plot no longer in the record dropped), else `drawn`, the default plots the map drew
    (small_area_map_data's plots_drawn under SA_PLOTS_DEFAULT; none given: sa_default_plots on the record); emptied,
    the default again. Every plot's line is drawn and the readings edited by hand are drawn whatever is chosen.
    Returns the plots shown, in the table's order. One plot: no picker."""
    names = sa_plot_names(SA)
    if len(names) <= 1:
        return names
    pk = f"sa_plots_{k}"
    cur = sa_plots_own(SA, k)
    if cur is None:
        ss[f"sa_plots_own_{k}"] = False
        cur = [x for x in names if x in set(drawn if drawn is not None else sa_default_plots(SA))]
    ss[pk] = cur
    with st.container(horizontal=True, vertical_alignment="bottom"):
        got = st.multiselect("Plots on the map", names, key=pk, placeholder="Choose plots",
                             on_change=_sa_plots_chosen, args=(k,),
                             help=f"The plots whose readings the map below draws (at most {SA_MAP_MAX:,} readings, "
                                  "the plots chosen first in the table's order). Every plot's line is drawn, and "
                                  "every reading removed from a plot or put back in it by hand is drawn wherever it "
                                  "is, so that its card (Undo) is at hand. The table above has every plot.")
        st.caption(f"{len(got or cur):,} of {len(names):,} plots drawn")
    return [x for x in names if x in set(got or cur)]


def sa_plots_json(SA: dict, chosen: list) -> str | None:
    """The plots chosen as the cached map's argument: None when every plot of the record is chosen (as before 0.4.6)."""
    names = sa_plot_names(SA)
    return None if not names or set(chosen) >= set(names) else json.dumps(list(chosen), ensure_ascii=False)


def sa_edits_json(SA: dict | None) -> str | None:
    """The hand edits of the plots a small-area record was measured with, as one JSON text (the cached map's and the
    replay's argument), or None without any."""
    E = (SA or {}).get("plot_edits")
    return json.dumps(E, sort_keys=True, ensure_ascii=False) if E else None


def sa_figure_notice(P1: dict | None, SA: dict | None) -> str | None:
    """0.4.5: step 5's notice when step 1's figure, edge rule, interior cut or calibration CV (two decimals; P1,
    plot_area_of) is not the one the plots were measured with (SA, the record): the table and the map show the
    record's until Measure is pressed (the automatic measure after a cleaning keeps the record's choices too). None
    when they agree or for a record of 0.3.6 (no figure: its own notice)."""
    if not SA or not SA.get("method") or not P1:
        return None
    now, was = [], []
    m1, m0 = sarea.method_key(P1.get("method")), sarea.method_key(SA["method"])
    if m1 != m0:                                       # 0.4.6: each choice named as step 1 names it, in quotes
        now.append(f"the figure '{sarea.METHODS[m1]}'")
        was.append(f"the figure '{sarea.METHODS[m0]}'")
    r1, r0 = sarea.rule_key(P1.get("rule")), sarea.rule_key(SA.get("rule"))
    if r1 != r0:
        now.append(f"the edge rule '{sarea.EDGE_RULES[r1]}'")
        was.append(f"the edge rule '{sarea.EDGE_RULES[r0]}'")
    i1, i0 = float(P1.get("interior") or 0.0), float(SA.get("interior_m") or 0.0)
    if abs(i1 - i0) > 1e-9:
        now.append(f"an interior cut of {i1:,.2f} m" if i1 else "no interior cut")
        was.append(f"an interior cut of {i0:,.2f} m" if i0 else "no interior cut")
    c1, c0 = (round(float(sarea.cv_value(v) or 0.0), 2) for v in (P1.get("cv"), SA.get("cv_pct")))
    if c1 != c0:                                       # the calibration CV (two decimals): its calibration range
        now.append(f"a calibration CV of {c1:,.2f} %" if c1 else "no calibration CV")
        was.append(f"a calibration CV of {c0:,.2f} %" if c0 else "no calibration CV")
    if not now:
        return None

    def said(xs):
        return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
    return (f"The table and the map below are the plots as they were measured, with {said(was)}. Step 1 now has "
            f"{said(now)}: press Measure to measure the plots with {'it' if len(now) == 1 else 'them'}.")


def small_area_map_caption(MD: dict, legacy: bool = False, list_max: int = 10) -> str:
    """The caption under the small area's map. A record of 0.3.6 (legacy: its table is the cleaned map average) says
    that the strips are drawn as grain / ground counts them and that Measure gives that figure beside the table.
    0.4.5: the caption names the figure the map follows (MD's method) and what its strong readings are, and counts
    them per plot (plot_counts); the cleaned map average and SMS's query say that their strips are the clean file's."""
    meth = MD.get("method") or "ground"
    fw = MD.get("fig_words") or "grain / ground"
    how = ("Grain / ground counts every one of them." if not legacy else
           f"The strips are drawn as grain / ground (0.3.7) counts them; the table above is the "
           f"{sarea.LEGACY_METHOD_TEXT}: Measure gives grain / ground beside it.")
    if meth != "ground" and not legacy:
        how = (f"{fw[:1].upper()}{fw[1:]} counts only the strong ones; the faint ones near the plots it does not "
               "count, and the hover and the card of each say why.")
    pc = MD.get("plot_counts") or []
    if pc and not legacy:
        how += (f" The map follows the figure shown ({fw}): strong, {MD.get('strong_text') or fw}"
                + ("; put back in a plot by hand here, where its strip counts under the figure's rule"
                   if MD.get("n_plot_back") and meth != "ground" else "")
                + (". Readings counted per plot: "
                   + ", ".join(f"{n_} {a_:,}" + (f" (of the {b_:,} its figure counts)" if a_ != b_ else "")
                               for n_, a_, b_ in pc) + "."
                   if len(pc) <= list_max else             # 0.4.6: many plots (SA_LIST_MAX): the list folded
                   f". Readings counted in the {len(pc):,} plots drawn ({pc[0][0]} to {pc[-1][0]}): "
                   f"{sum(a_ for _n, a_, _b in pc):,} of the {sum(b_ for _n, _a, b_ in pc):,} the figure counts "
                   "in them (each plot's under the map).")
                + (" Where the map has fewer than the figure counts, the others are not drawn: a reading logged twice "
                   f"is drawn once, and the map shows at most {int(MD.get('max_drawn') or 0):,} readings."
                   if any(a_ != b_ for _n, a_, b_ in pc) else ""))
    n_out = int(MD.get("n_out", int(MD.get("n_auto", 0)) - int(MD.get("n_grey", 0))))
    lead = ("Each reading's strip as logged (distance x width, ending at its logged point), coloured by its dry "
            f"yield on the scale under the map ({MD['lo']:,.2f} red to {MD['hi']:,.2f} green bu/ac, as the general "
            "map): faint, the part inside the line strong" if meth == "ground" or legacy else
            "Each reading's strip as the clean file has it (its distance x width there, ending at its point there: "
            "Optimize Swath Widths narrows some strips and moves them; a reading the import left out, or one whose "
            "clean strip has no area, as logged), coloured by its dry yield in the clean file (as logged x "
            "Swath_Scl, the yield the figure counts; as logged for a reading the import left out) on the scale under "
            "the map "
            f"({MD['lo']:,.2f} red to {MD['hi']:,.2f} green bu/ac, the readings {fw} counts): strong where "
            f"{fw} counts it, faint where it does not")
    return (lead + "; a reading the cleaning removed in the grey of Play the "
              "harvest where its strip reaches into a polygon"
            + (f" ({MD['n_grey']:,} here)" if MD.get("n_grey") else "")
            + ", in orange outside every polygon"
            + (f" ({n_out:,} here)" if n_out else "")
            + (f", a reading removed by hand (Edit points) in purple ({MD['n_hand']:,} here)" if MD.get("n_hand")
               else "")
            + (f", a reading the import left out (from the decoded file) in blue ({MD['n_left']:,} here)"
               if MD.get("n_left") else "")
            + (f", a reading outside the field boundary (clipped before the cleaning, from the decoded file) in navy "
               f"({MD['n_clipped']:,} here)" if MD.get("n_clipped") else "")
            + (f", a reading removed from a plot by hand here in the replay's colour of a reading removed by hand "
               f"({MD['n_plot_removed']:,} here; its part inside that plot is no longer drawn)"
               if MD.get("n_plot_removed") else "")
            + (f", a reading put back in a plot by hand here in the replay's colour of a reading kept by hand "
               f"({MD['n_plot_back']:,} here)" if MD.get("n_plot_back") else "")
            + f", the polygons in yellow. {how} Point at a reading for its dry yield, what happened to it, "
            + ("the share of its strip inside and its bushels" if meth == "ground" or legacy else
               f"whether {fw} counts it (and why not) and its bushels there")
            + "; click it (tap on a phone) for its card under the map: "
              "the card of Play the harvest (dry yield, moisture and speed with the 3-sigma limits, swath width and "
              "distance, the small area, the state; its small area line names the polygon where the reading counts "
              "most, with the share Play the harvest shows, rounded to 0.1 %), then the lines of the polygon clicked "
              "("
            + (f"whether {fw} counts it and why; for grain / ground, " if meth != "ground" and not legacy else "")
            + "the share of its strip inside, exact, its bushels, the area inside, its part of the polygon's grain "
              "and ground) and the whole calculation: the grain counted, its clipped area, its part of the ground and "
              "what SMS's query and the cleaned map average did with it. Point at or click a polygon's line for its "
              "sums."
            + (f" The readings of {len(MD['plots_drawn']):,} of the {int(MD['n_plots']):,} plots are drawn (Plots "
               "on the map, above it)" + (f", and the {int(MD['n_hand_drawn']):,} reading(s) edited by hand in the "
                                          "plots wherever they are" if MD.get("n_hand_drawn") else "") + "."
               if MD.get("plots_drawn") is not None and len(MD["plots_drawn"]) < int(MD.get("n_plots") or 0) else "")
            + (f" Shown: {MD['n_drawn']:,} of the {MD['n_all']:,} readings near the plots drawn (the readings edited "
               "by hand first, then the counted ones)." if MD["n_drawn"] < MD["n_all"] else "")
            + (f" The card of a reading has the small area's lines only: the card of Play the harvest could not be "
               f"made ({MD['card_note']})." if MD.get("card_note") else ""))


# the headers of the small area's tables (0.4.0): what each column is and its unit, with a one-sentence help on how
# it is computed; the tables' own column names (and the engine's CSV) stay as they were
SA_POLYGON_HELP = ("The polygon's name in the plot boundary: its name column, else its number; a second polygon of one "
                   "name is 'name (2)'.")
SA_FIG_COLS = {
    "polygon": ("Polygon", SA_POLYGON_HELP),
    "grain / ground": ("Yield, grain / ground (bu/ac)",
                       "Grain / ground, the figure that agreed with the weigh wagon: " + sarea.METHOD_HELP["ground"]
                       + "."),
    "grain (bu)": ("Grain (bu)", "The dry bushels counted inside the polygon: each reading's dry yield x its logged "
                                 "area x the share of its strip inside."),
    "ground (ac)": ("Ground (ac)", "The area inside the polygon that the clipped strips cover, overlaps counted once."),
    "ground %": ("Ground counted (%)", "The ground as a share of the polygon's area: how much of the polygon the "
                                      "strips cover."),
    "cleaned map": ("Yield, cleaned map average (bu/ac)", "The cleaned map average: " + sarea.METHOD_HELP["cleaned"]
                    + "."),
    "SMS query": ("Yield, as SMS's query (bu/ac)", "As SMS's query of a polygon: " + sarea.METHOD_HELP["sms"] + "."),
    "spread ± %": ("Spread inside the polygon (± %)",
                   "Half the 95 % range of grain / ground, in % of it, when the readings are drawn again along each "
                   f"pass (moving-block bootstrap, blocks of about {sarea.BLOCK_M:g} m, {sarea.N_BOOT:,} draws, a "
                   "fixed seed): the 95 % bootstrap range of the polygon's figure under the yield's variation along "
                   "the passes; it leaves out the monitor's calibration error (the calibration range has it)."),
    "calibration": ("Calibration range, 95 % (bu/ac)",
                    "The figure the small area leads with ± 1.96 x the calibration CV given in step 1: how far the "
                    "combine's calibration scatter alone could move it; '-' without a CV."),
}
SA_DETAIL_COLS = {
    "polygon": ("Polygon", SA_POLYGON_HELP),
    "readings": ("Readings", "Cleaned: the readings the whole-field cleaning kept; as imported: every reading of the "
                             "field, no cleaning."),
    "count": ("Readings counted", "The readings that count in the polygon under the edge rule."),
    "area (ac)": ("Area (ac)", "The area of the readings counted, under the edge rule (a strip clipped by the line "
                               "counts with its part inside only)."),
    "total dry bu": ("Grain, dry (bu)", "The dry bushels of the readings counted: the sum of dry yield x area."),
    "dry yield (bu/ac)": ("Yield, dry, area-weighted (bu/ac)", "Grain, dry / area (area-weighted, as the SMS "
                                                                 "summary)."),
    "mean (bu/ac)": ("Yield, plain mean (bu/ac)", "The plain mean of the dry yield of the readings counted."),
    "min": ("Yield, minimum (bu/ac)", "The lowest dry yield of the readings counted."),
    "max": ("Yield, maximum (bu/ac)", "The highest dry yield of the readings counted."),
    "SD": ("Yield, SD (bu/ac)", "The standard deviation of the dry yield of the readings counted (population, as "
                                "SMS)."),
    "moisture (%)": ("Moisture, mean (%)", "The plain mean of the grain moisture of the readings counted."),
    "removed (by step)": ("Removed by the cleaning (readings by step)",
                          "On the row as imported: how many of these readings each step of the cleaning removed "
                          "('by hand': Edit points)."),
}
SA_PAIR_COLS = {
    "polygon": ("Polygon", "The first polygon of the pair."),
    "minus": ("Minus polygon", "The second polygon of the pair."),
    "difference (bu/ac)": ("Difference (bu/ac)", "The first polygon's figure minus the second's, in the figure the "
                                                  "small area leads with."),
    "± (95 %)": ("Calibration range of the difference, 95 % (± bu/ac)",
                 "± 1.96 x sqrt((CV x y1)² + (CV x y2)²), with the calibration CV given in step 1."),
    "beyond the range": ("Beyond the range", "Yes: the difference is larger than the combine's calibration scatter "
                                             "explains."),
}
# 0.4.4: the table of the readings removed from a plot or put back in it by hand (sa_hand_panel)
SA_HAND_COLS = {
    "plot": ("Plot", SA_POLYGON_HELP),
    "removed by hand": ("Removed by hand (readings)", "The readings removed from this plot by hand: they leave its "
                                                      "grain / ground, its cleaned map average and its SMS query."),
    "put back by hand": ("Put back by hand (readings)", "The readings the cleaning removed that were put back in this "
                                                        "plot by hand: each counts where its strip in the clean file "
                                                        "counts under the figure's rule (its cleaned map average under "
                                                        "the edge rule, its SMS query only with the whole strip "
                                                        "inside; grain / ground already counted them)."),
    "not applied": ("Not applied (readings)", "Hand edits of this plot that change nothing (the reading is no longer "
                                              "in it, the cleaning keeps it, or its strip in the clean file would "
                                              "count in no figure of the plot): the notes above say why."),
    "readings": ("Readings (ids)", "Each reading by its id (combine | dataset | record | time, as Edit points names "
                                   "it)."),
}


def sa_column_config(cols, labels: dict, fmt: dict | None = None) -> dict:
    """st.dataframe's column_config of a small area table: each column (cols) with its header and help (labels:
    {column: (header, help)}), a number column with its format (fmt: {column: format}) or a text column."""
    out = {}
    for c in cols:
        lab, hlp = labels.get(c, (c, None))
        if fmt and c in fmt:
            out[c] = st.column_config.NumberColumn(lab, help=hlp, format=fmt[c])
        else:
            out[c] = st.column_config.Column(lab, help=hlp)
    return out


def before_after_labels(cols, ground: bool) -> dict:
    """{column: (header, help)} of 'Before and after the edits by hand' (before_after_rows' columns)."""
    fig = "grain / ground" if ground else "cleaned map average"
    base = {"polygon": ("Polygon", SA_POLYGON_HELP, ""),
            "readings": ("Readings", "The readings that count in the polygon" + (
                " (grain / ground: every reading inside, as logged)." if ground else " under the edge rule."), ""),
            "ground ac": ("Ground", "The area inside the polygon that the clipped strips cover, overlaps counted once.",
                          " (ac)"),
            "grain bu": ("Grain", "The dry bushels counted inside the polygon.", " (bu)"),
            "ac": ("Area", "The area of the readings counted, under the edge rule.", " (ac)"),
            "bu": ("Grain, dry", "The dry bushels of the readings counted.", " (bu)"),
            "bu/ac": (f"Yield, {fig}", "Grain / ground." if ground else "Grain, dry / area (area-weighted).",
                      " (bu/ac)"),
            "kept": ("Kept by the cleaning", "The readings of grain / ground that the cleaning kept.", " (readings)"),
            "removed by hand": ("Removed by hand", "The readings of grain / ground removed by Edit points.",
                                " (readings)"),
            "cleaned map average bu/ac": ("Yield, cleaned map average", "The cleaned map average: "
                                          + sarea.METHOD_HELP["cleaned"] + ".", " (bu/ac)")}
    out = {}
    for c in cols:
        stem, when = c.rsplit(" ", 1) if c.endswith((" before", " after")) else (c, "")
        if stem in base:
            lab, hlp, unit = base[stem]
            out[c] = (lab + (f", {when}" if when else "") + unit,
                      hlp + (" Before: on the cleaning shown before the reprocess with the edits; after: on this one."
                             if when else ""))
    return out


# grain / ground kept for 'before': its figures and the status of its readings (kept by the cleaning, removed by hand),
# the part of it the edits by hand change
SA_BEFORE_FIGS = ("readings", "grain_bu", "ground_ac", "dry_yield_bu_ac", "kept", "removed_by_hand")


def before_after_rows(SA: dict, BF: dict) -> tuple:
    """The rows of 'Before and after the edits by hand': (rows, {column: number format}, grain / ground or not).
    0.3.8: a small area measured with a method (0.3.7 on) and a 'before' that has grain / ground's figures shows
    grain / ground (the figure the small area leads with: readings, grain bu, ground ac, bu/ac; and the status of its
    readings, kept by the cleaning and removed by hand, which the edits change) with the cleaned map average's bu/ac
    beside it, labelled; else (a small area of 0.3.6, or a 'before' saved without them) the cleaned
    map average, as before."""
    ground = bool(SA.get("method")) and all(p.get("ground") for p in BF.get("polygons") or [])
    prev = {p["name"]: p for p in BF.get("polygons") or []}
    rows = []
    for p_ in SA["polygons"]:
        b = prev.get(p_["name"]) or {}
        bk, ak = b.get("kept") or {}, p_["kept"]
        if ground:
            bg, ag = b.get("ground") or {}, p_.get("ground") or {}
            rows.append({"polygon": str(p_["name"]),
                         "readings before": bg.get("readings"), "readings after": ag.get("readings"),
                         "ground ac before": bg.get("ground_ac"), "ground ac after": ag.get("ground_ac"),
                         "grain bu before": bg.get("grain_bu"), "grain bu after": ag.get("grain_bu"),
                         "bu/ac before": bg.get("dry_yield_bu_ac"), "bu/ac after": ag.get("dry_yield_bu_ac"),
                         "kept before": bg.get("kept"), "kept after": ag.get("kept"),
                         "removed by hand before": bg.get("removed_by_hand"),
                         "removed by hand after": ag.get("removed_by_hand"),
                         "cleaned map average bu/ac before": bk.get("dry_yield_bu_ac"),
                         "cleaned map average bu/ac after": ak.get("dry_yield_bu_ac")})
        else:
            rows.append({"polygon": str(p_["name"]),
                         "readings before": bk.get("readings"), "readings after": ak.get("readings"),
                         "ac before": bk.get("area_ac"), "ac after": ak.get("area_ac"),
                         "bu before": bk.get("total_dry_bu"), "bu after": ak.get("total_dry_bu"),
                         "bu/ac before": bk.get("dry_yield_bu_ac"), "bu/ac after": ak.get("dry_yield_bu_ac")})
    counts = {"polygon", "readings before", "readings after", "kept before", "kept after", "removed by hand before",
              "removed by hand after"}
    num = {c: "%.2f" for c in (rows[0] if rows else {}) if c not in counts}      # 0.4.6: two decimals, acres too
    return rows, num, ground


def small_area_figures(SA: dict, k: str, R: dict | None = None):
    """The small-area table that leads (0.3.7): per polygon grain / ground (bu/ac, grain bu, ground ac, ground % of
    the polygon), the cleaned map average and SMS's query beside it, the spread inside the polygon and the calibration
    range; the differences between polygons when a CV is given; the notes (decoded file, transients, duplicates). A
    record of 0.3.6 has none of these: nothing is drawn (its table is the cleaned map average). R: the cleaning's
    record (0.4.6: the readings not in the flagged file are said to be the boundary's clip too only when the cleaning
    set readings aside at a field boundary, small_area.boundary_set_aside)."""
    if not SA.get("method"):
        return
    rows = []
    for p_ in SA["polygons"]:
        G, Q = p_.get("ground") or {}, p_.get("sms") or {}
        sp, ca = G.get("spread") or {}, p_.get("calibration") or {}
        rows.append({"polygon": str(p_["name"]), "grain / ground": G.get("dry_yield_bu_ac"),
                     "grain (bu)": G.get("grain_bu"), "ground (ac)": G.get("ground_ac"),
                     "ground %": G.get("ground_pct"),
                     "cleaned map": p_["kept"].get("dry_yield_bu_ac"),
                     "SMS query": Q.get("dry_yield_bu_ac"),
                     "spread ± %": sp.get("pct"),
                     "calibration": (f"{ca['lo']:,.2f} – {ca['hi']:,.2f}" if ca.get("half") is not None
                                                   else "-")})
    fmt = {"grain / ground": "%.2f", "grain (bu)": "%.2f", "ground (ac)": "%.2f", "ground %": "%.2f",
           "cleaned map": "%.2f", "SMS query": "%.2f", "spread ± %": "%.2f"}
    st.dataframe(pd.DataFrame(rows), hide_index=True, key=f"sa_fig_{k}",
                 column_config=sa_column_config(list(SA_FIG_COLS), SA_FIG_COLS, fmt))
    D = SA.get("decoded") or {}
    nr_ = [(str(p_["name"]), int((p_.get("ground") or {}).get("readings") or 0)) for p_ in SA["polygons"]]
    nread = (", ".join(f"{n_} {r_:,} readings" for n_, r_ in nr_) if len(nr_) <= SA_LIST_MAX else
             f"{len(nr_):,} plots, {nr_[0][0]} to {nr_[-1][0]}, {sum(r_ for _n, r_ in nr_):,} readings in all; each "
             "plot's in the list under this line")         # 0.4.6: many plots: the list folded
    st.caption(f"Dry yield in bu/ac. Grain / ground ({nread}): " + str(SA.get("ground_rule") or "") + ". Cleaned "
               "map: the cleaned map average (0.3.6's figure); SMS query: as SMS's query of a polygon (whole strips "
               "inside). Spread inside the polygon: half the 95 % bootstrap range of the polygon's figure under "
               "the yield's variation along the passes (moving-block bootstrap, blocks of "
               f"{sarea.BLOCK_M:g} m, {sarea.N_BOOT:,} draws, fixed seed); it leaves out the monitor's calibration "
               "error. "
               + (f"Calibration range (95 %): ± 1.96 x CV {float(SA['cv_pct']):,.2f} % x the "
                  f"{sarea.METHODS.get(SA['method'])}; it covers comparisons between polygons of the same combine "
                  "and day; the absolute level also needs a scale level (grower's weight)."
                  if SA.get("cv_pct") else "Give the calibration CV to see the calibration range."))
    if len(nr_) > SA_LIST_MAX:
        with st.expander(f"Grain / ground readings per plot ({len(nr_):,} plots)", type="compact"):
            st.dataframe(pd.DataFrame([{"plot": n_, "readings": r_} for n_, r_ in nr_]), hide_index=True,
                         key=f"sa_nr_{k}",
                         column_config={"plot": st.column_config.Column("Plot", help=SA_POLYGON_HELP),
                                        "readings": st.column_config.NumberColumn(
                                            "Readings, grain / ground", format="localized",
                                            help="The readings grain / ground counts in the plot (every reading "
                                                 "inside, as logged).")})
    if D.get("note"):
        st.warning(D["note"] + ".", icon=":material/info:")
    elif D.get("added"):
        # 0.4.6: named as what they are: the readings of the decoded file not in the flagged file, those the import
        # left out and those the field boundary's clip left out before the cleaning (the map and the cards tell them
        # apart); the record and its files stay as before
        st.caption(f"{int(D['added']):,} readings not in the flagged file read from {D.get('file')} (the import left "
                   + ("them out, or the field boundary's clip did before the cleaning)." if sarea.boundary_set_aside(R)
                      else "them out)."))
    for p_ in SA["polygons"]:
        G = p_.get("ground") or {}
        if G.get("transient_warning"):
            st.warning(f"{p_['name']}: {G['transient_ground_pct']:.0f} % of the ground is the first or last "
                       f"{sarea.TRANSIENT_M:g} m of a pass (the elevator filling or emptying reads low): consider the "
                       "interior cut.", icon=":material/warning:")
        if G.get("removed_warning"):
            st.warning(sarea.removed_warning_text(p_) + ".", icon=":material/warning:")
        if G.get("above_max_left_out"):
            st.caption(sarea.above_max_text(p_) + ".")
    for n_ in SA.get("notes") or []:
        st.caption(n_)
    if SA.get("pairs"):
        st.markdown("**Differences between the polygons**",
                    help="First minus second (bu/ac) with ± 1.96 x sqrt((CV y1)² + (CV y2)²): beyond the range, the "
                         "difference is larger than the combine's calibration scatter explains.")
        st.dataframe(pd.DataFrame([{"polygon": q["a"], "minus": q["b"], "difference (bu/ac)": q["diff"],
                                    "± (95 %)": q["half"], "beyond the range": "yes" if q["beyond"] else "no"}
                                   for q in SA["pairs"]]), hide_index=True, key=f"sa_pairs_{k}",
                     column_config=sa_column_config(list(SA_PAIR_COLS), SA_PAIR_COLS,
                                                    {"difference (bu/ac)": "%.2f", "± (95 %)": "%.2f"}))


def small_area_box(C: dict, tag: str | None = None, maps=None):
    """Step 5 (Plots), under the clean map with the plot boundary: the small area cut AFTER the whole-field cleaning
    (engine/clean/small_area.py, the same as the command line's --small-area / --edge-rule). A polygon file (one or several polygons) and an edge
    rule; per polygon the kept readings that count (readings, acres, total dry bu, area-weighted and plain mean, min,
    max, SD, moisture) and the same without the cleaning, a CSV, a point shapefile and a polygon shapefile of the
    counted parts, a line in the record; the map of the cut with each reading's calculation. The polygon file and the
    rule are given in step 1 (plot_boundary_panel; 0.3.8 had them here) and Measure, here, writes the file into the
    work and measures it; then they are kept with the file in the work and measured again after every cleaning of it
    (the reprocess after Edit points included), with the figures before the edits beside the new ones."""
    tag = tag or ss.active
    R = C["R"]
    fz = (R.get("files") or {}).get("flagged_zip")
    if not fz or not os.path.exists(fz):
        return
    k = key_of(C["shp"])
    SA = R.get("small_area")
    A = (ss.get("small_area") or {}).get(tag)
    with st.expander("Small area (cut after the cleaning)", icon=":material/crop_square:",
                     expanded=bool(SA or A or plot_area_of(tag).get("source")), key=f"sa_box_{k}"):
        st.caption("The 3-sigma limits stay those of the whole field: the readings the cleaning kept are counted in "
                   "each polygon of the plot boundary given in step 1. (The field boundary, given in step 1 or "
                   "this file's own in step 3, cuts before the cleaning, so a small area there would get its limits "
                   "from its own few readings.)"
                   # 0.4.6: said once there is something kept (before the first Measure nothing is measured again)
                   + (" Kept with this file: it is measured again after every cleaning of it, also after Edit points."
                      if (SA or A) else " Once measured, it is kept with this file and measured again after every "
                                        "cleaning of it."))
        msg = ss.pop(f"sa_msg_{file_key(tag)}", None)
        if msg:
            st.warning(msg, icon=":material/info:")
        if SA and not A:
            st.info(f"This small area was measured by an earlier version of OCED ({SA.get('file')}; its figures are "
                    "the cleaned map average of 0.3.6) and its polygon file was not found again (a file given by its "
                    "path was read where it was, not copied into the work): give the polygon file again in step 1 "
                    "and Measure to keep it with this file. Without it, the next cleaning of this file has no small area.",
                    icon=":material/history:")
        TK = file_key(tag)
        P1 = plot_area_of(tag)                           # step 1's plot boundary: the file given and the rule
        src = P1.get("source")
        if src:
            st.caption(f"Plot boundary given in step 1: {P1.get('name')} · not measured yet: Measure counts the readings "
                       "this cleaning kept in each of its polygons.")
        elif not (SA or A):
            st.info("No plot boundary for this file yet: give its polygon file in step 1 (Files, Plot boundary), then "
                    "Measure here.", icon=":material/crop_square:")
        go = False
        with st.container(horizontal=True, vertical_alignment="bottom"):
            st.caption(f"{sarea.METHODS.get(sarea.method_key(P1['method']))} · edge rule "
                       f"{str(sarea.EDGE_RULES.get(P1['rule'], P1['rule'])).lower()}"
                       + (f" · CV {float(P1['cv']):,.2f} %" if sarea.cv_value(P1.get("cv")) else "")
                       + (f" · interior cut {float(P1['interior']):,.2f} m" if float(P1.get("interior") or 0) > 0
                          else "")
                       + " (step 1)")
            go = st.button("Measure", type="primary", icon=":material/calculate:", key=f"sa_go_{k}")
            st.button("Change in step 1", key=f"sa_chg_{k}", icon=":material/edit:",
                      on_click=lambda: (ss.__setitem__(f"sa_change_{TK}", True), go_step(1)),
                      help="The polygon file, the figure, the calibration CV, the interior cut and the edge rule are "
                           "given in step 1 (Files, Plot boundary).")
            if SA or A:
                st.button("Remove the small area", key=f"sa_rm_{k}", icon=":material/delete:", on_click=_sa_remove,
                          args=(tag,), help="It is no longer measured after the cleanings of this file; the record and "
                                            "the report of this cleaning lose it.")
        if go:
            try:
                if src:
                    path = small_area_files(tag, src)
                    name = P1.get("name") or os.path.basename(path)
                elif A and os.path.exists(str(A.get("path"))):
                    path, name = A["path"], A.get("name") or os.path.basename(A["path"])
                else:
                    path = None
                    st.toast("Give the polygon file in step 1 (Files, Plot boundary) first", icon=":material/info:")
                if path:
                    meth, cv_in, int_in, rule = P1["method"], P1["cv"], P1["interior"], P1["rule"]
                    A_new = {"path": path, "name": name, "rule": rule}
                    if meth != sarea.DEFAULT_METHOD:
                        A_new["method"] = meth
                    if sarea.cv_value(cv_in):
                        A_new["cv"] = float(cv_in)
                    if float(int_in or 0) > 0:
                        A_new["interior"] = float(int_in)
                    if (A or {}).get("plot_edits") and not src:      # 0.4.4: the same file keeps its hand edits
                        A_new["plot_edits"] = A["plot_edits"]
                    elif (A or {}).get("plot_edits"):
                        ss[f"sa_msg_{TK}"] = ("The hand edits of the plots were cleared: a new plot boundary was "
                                              "measured.")
                    ss.setdefault("small_area", {})[tag] = A_new
                    er.small_area_after_clean(R, path, rule, log=lambda m: None,
                                              extra={"measured_after": None, "auto": False, "before": None,
                                                     "edits": (R.get("manual_edits") or {}).get("sha256")},
                                              **small_area_opts(tag, A_new))
                    SA = R.get("small_area")
                    ss[f"sa_change_{TK}"] = False
                    PA = (ss.get("plot_area") or {}).get(tag)
                    if PA:                                   # step 1's file is now the one kept with the file
                        PA.pop("source", None)
                        PA.pop("name", None)
                    ss.pop(f"sa_path_{TK}", None)
                    ss[f"sa_nonce_{TK}"] = int(ss.get(f"sa_nonce_{TK}") or 0) + 1
                    save_current(quiet=True)
                    st.rerun()
            except ValueError as e:
                st.error(str(e), icon=":material/error:")
            except Exception as e:                       # shown, never swallowed
                st.exception(e)
        if not SA:
            return
        st.markdown(f"**{html.escape(str((A or {}).get('name') or SA['file']))}** · "
                    f"{html.escape(sarea.method_text(SA))}"
                    + (f" · interior cut: {float(SA['interior_m']):,.2f} m off each end" if SA.get("interior_m")
                       else "")
                    + (f" · measured again after the cleaning of {html.escape(str(SA['measured_after']))}"
                       if SA.get("auto") and SA.get("measured_after") else ""))
        note_ = sa_figure_notice(P1, SA)                 # 0.4.5: step 1's choice is not the one measured
        if note_:
            st.warning(note_, icon=":material/swap_horiz:")
        small_area_figures(SA, k, R)
        sa_hand_panel(SA, tag, k)                        # 0.4.4: the readings edited by hand in the plots
        rows = []
        for p_ in SA["polygons"]:
            for s_, lab in (("kept", "cleaned"), ("raw", "as imported")):
                f_ = p_[s_]
                rows.append({"polygon": str(p_["name"]), "readings": lab, "count": f_["readings"],
                             "area (ac)": f_["area_ac"], "total dry bu": f_["total_dry_bu"],
                             "dry yield (bu/ac)": f_["dry_yield_bu_ac"], "mean (bu/ac)": f_["mean_bu_ac"],
                             "min": f_["min_bu_ac"], "max": f_["max_bu_ac"], "SD": f_["sd_bu_ac"],
                             "moisture (%)": f_["moisture_mean_pct"],
                             "removed (by step)": (", ".join(
                                 (f"by hand {b}" if a == me.STEP else f"{a} {b}")
                                 for a, b in (f_.get("removed_by_step") or {}).items()) or "0")
                             if s_ == "raw" else ""})
        num = sa_column_config(list(SA_DETAIL_COLS), SA_DETAIL_COLS,
                               {c: "%.2f" for c in ("area (ac)", "total dry bu", "dry yield (bu/ac)", "mean (bu/ac)",
                                                    "min", "max", "SD", "moisture (%)")})
        st.markdown("**The cleaned map average in detail**" if SA.get("method") else
                    f"**{sarea.LEGACY_METHOD_TEXT}**")
        st.dataframe(pd.DataFrame(rows), hide_index=True, column_config=num, key=f"sa_table_{k}")
        st.caption(f"Edge rule {SA['rule_text']}. Dry yield = total dry bu / area (area-weighted, as the SMS summary); "
                   "mean = the plain mean of the readings. Cleaned: the readings the whole-field cleaning kept "
                   f"({sarea.kept_text(SA.get('columns'))}, as the clean file); as imported: every reading "
                   "of the field, no cleaning"
                   # the columns named only for a file cleaned under its own names (its record's 'columns'): a file
                   # with OCED's names keeps the caption of 0.3.8 word for word
                   + (f" ({sarea.raw_text(SA.get('columns'))})" if SA.get("columns") else "") + ".")
        BF = SA.get("before") or {}
        if BF.get("polygons") and BF.get("edits") != SA.get("edits"):
            rows_b, num_b, ground_b = before_after_rows(SA, BF)
            st.markdown("**Before and after the edits by hand**" + (" · grain / ground" if ground_b else
                                                                    " · cleaned map average"),
                        help="The same polygons and rule on the cleaning shown before the reprocess with the edits "
                             f"(of {BF.get('at') or '-'}) and on this one: the effect of the marks on each plot. The "
                             "edits stay whole-field edits (one edits file, step SM, the field's limits).")
            st.dataframe(pd.DataFrame(rows_b), hide_index=True, key=f"sa_before_{k}",
                         column_config=sa_column_config(list(rows_b[0]) if rows_b else [],
                                                        before_after_labels(rows_b[0] if rows_b else [], ground_b),
                                                        num_b))
            if ground_b:
                st.caption("Grain / ground, the figure of the table that leads: it counts every reading inside as "
                           "logged, whatever the cleaning or the edits did with it, so the edits by hand change the "
                           "status of its readings (kept: by the cleaning; removed by hand: by Edit points), not its "
                           "grain or its ground. The cleaned map average beside it (the readings the cleaning kept, "
                           "under the edge rule) is where the edits take readings out or put them back.")
        # 0.4.6: two decimals and units (bu, ac), as the map's cards write them
        sums_ = [sarea.polygon_sum_card_text(p_) for p_ in SA["polygons"]]
        if len(sums_) <= SA_LIST_MAX:
            for line in sums_:
                st.caption("Cleaned map average · " + line)
        else:                                            # 0.4.6: many plots: one line each, folded
            with st.expander(f"Cleaned map average of each plot ({len(sums_):,} plots)", type="compact"):
                for line in sums_:
                    st.caption("Cleaned map average · " + line)
        path_ = (A or {}).get("path")
        if path_ and os.path.exists(path_):
            small_area_map(C, SA, path_, tag, maps=maps)
        Fs = SA.get("files") or {}
        with st.container(horizontal=True):
            for i_, (f_, lab, mime) in enumerate(((Fs.get("csv"), "Small area table (.csv)", "text/csv"),
                                                  (Fs.get("zip"), "Small area points (.zip shapefile)",
                                                   "application/zip"),
                                                  (Fs.get("parts_zip"), "Counted parts (.zip shapefile)",
                                                   "application/zip"),
                                                  (Fs.get("ground_zip"), "Grain / ground strips (.zip shapefile)",
                                                   "application/zip"))):
                if f_ and os.path.exists(f_):
                    with open(f_, "rb") as fh:
                        st.download_button(lab, fh.read(), file_name=os.path.basename(f_), mime=mime,
                                           icon=":material/download:", key=f"sa_dl_{k}_{i_}")


def result_numbers(tag: str, C: dict) -> dict | None:
    """The numbers of a cleaning that step 3 shows (the strip and the yield path): the clean file against the import
    it started from, the combine factor and the grower's data. None when the clean file has no value to show."""
    R = C["R"]
    L = R.get("level") or {}
    A3 = C.get("kind") == "a3"
    D = ss.datasets[tag]
    cdf = read_points(C["shp"], mtime(C["shp"]))
    raw = read_points(D["shp"], mtime(D["shp"]))
    a_ = area_of(cdf)
    other = (not A3) and cleaning_on_other_import(tag)    # made from an import no longer on disk: not compared
    X = {"A3": A3, "L": L, "CL": L.get("closure") or {}, "step": 2 if other else start_step(D),
         "start": cleaning_start_word(tag), "other": other, "FM": R.get("final_map") or {},
         "area": (float(a_[np.isfinite(a_)].sum()) or None) if a_ is not None else None}
    X["cdf"], X["raw"] = cdf, raw
    if A3:
        col = R.get("main")
        unit = (R.get("units") or {}).get(col) if isinstance(R.get("units"), dict) else None
        unit = unit or (ATTR_INFO.get(col) or ("", "", ""))[1] or ""
        X.update(col=col, unit=unit, raw_m=_mean_of(raw, col), cl_m=_mean_of(cdf, col))
        X["raw_a"], X["cl_a"] = (avg_of(raw, col), avg_of(cdf, col)) if per_area(unit) else (None, None)
        return X if X["cl_m"] is not None else None
    cc = yc.detect_columns([c for c in cdf.columns if c not in ("lon", "lat")])
    ycol = (R.get("columns") or {}).get("yield") or cc.get("yield")
    rcol = yc.detect_columns([c for c in raw.columns if c not in ("lon", "lat")]).get("yield")
    X.update(ycol=ycol, raw_m=None if other else _mean_of(raw, rcol), cl_m=_mean_of(cdf, ycol),
             raw_a=None if other else avg_of(raw, rcol), cl_a=avg_of(cdf, ycol),
             raw_t=None if other else total_bu_of(raw, rcol), cl_t=total_bu_of(cdf, ycol))
    X["cdf"], X["raw"] = cdf, (None if other else raw)
    if X["cl_m"] is None:
        return None
    # the combine factor (several combines, when switched on and proven): Yld_Harm = the cleaned yield x the factor
    MF = {str(k): float(v) for k, v in ((R.get("machines") or {}).get("factor_applied") or {}).items()}
    harm_on = "Yld_Harm" in cdf.columns and any(abs(v - 1) > 1e-9 for v in MF.values())
    X["harm_on"] = harm_on
    X["h_m"], X["h_a"] = ((_mean_of(cdf, "Yld_Harm"), avg_of(cdf, "Yld_Harm")) if harm_on else (X["cl_m"], X["cl_a"]))
    X["fac_txt"] = ", ".join(f"{m} x {v:.4f}" for m, v in MF.items() if abs(v - 1) > 1e-9)
    fcol = R.get("yield_column_for_difm")
    fcol = fcol if (fcol and fcol in cdf.columns) else ycol
    Lf = L.get("factor_final") if L.get("factor_final") is not None else L.get("factor")   # the L in the file
    adjusted = bool(C.get("adjusted")) and bool(L) and fcol not in (ycol, "Yld_Harm") and _mean_of(cdf, fcol) is not None
    TT = (R.get("machines") or {}).get("ticket_test") or {}
    X["would"] = [str(m) for m in (TT.get("would_apply") or [])] if not adjusted else []
    if adjusted:
        X["fin_m"], X["fin_a"] = _mean_of(cdf, fcol), avg_of(cdf, fcol)
    else:
        X["fin_m"], X["fin_a"] = X["h_m"], X["h_a"]
        fcol = "Yld_Harm" if harm_on else ycol
    X.update(fcol=fcol, Lf=Lf, adjusted=adjusted, gro_ac=None, mon_ac=None, area_y=None)
    if L:
        # one stated area for both per-acre figures: the grower's acres (a yield per acre), else the area harvested,
        # every strip once (after Optimize Swath Widths: the area the SMS averages are over), else the swept area
        area_s = float(L.get("monitor_area_ac") or L.get("export_area_ac") or 0)
        area_y = float(L.get("ticket_area_ac") or 0) if L.get("ticket_unit") == "bu/ac" else area_s
        if area_y > 0:
            X["area_y"] = area_y
            X["gro_ac"] = float(L["scale_ticket_bu"]) / area_y
            X["mon_ac"] = float(L.get("monitor_total_final_bu", L["export_total_bu"])) / area_y
    X["d_fin"] = float(X["CL"].get("diff_final_pct", X["CL"].get("diff_pct", 0)) or 0)   # the monitor vs the grower
    X["area_src"] = (L.get("ticket_area_source") if L.get("ticket_unit") == "bu/ac" and L.get("ticket_area_ac")
                     else L.get("monitor_area_source")) or "the area the readings swept"
    return X


def start_map_word(step: int, tag: str | None = None) -> str:
    """The map a cleaning's figures are compared with, as step 2 names it (0.4.6): 'Map 2' (step 2's 'Ready for the
    cleaning', the data the cleaning starts from, once step 2 draws every reading as Map 1: a file with a record of
    its import, its readings at hand and SMS's default import made, all_view's own conditions); else 'step <n>' (step
    2 then has the one map, not numbered)."""
    if int(step) != 2 or not tag:
        return f"step {int(step)}"
    try:
        D = ss.datasets.get(tag) or {}
        B = import_basis(D) if D.get("yield", True) else None
        src = (ew.resolve_moved(B["all_readings"], ss.workdir)
               if (B and not B.get("pending") and not default_of(D).get("error") and B.get("all_readings")) else None)
        map1 = bool(src) and os.path.exists(src) and not (((ss.get("all_views") or {}).get(tag) or {}).get("why"))
    except Exception:                                    # noqa: BLE001 - the plain step then
        map1 = False
    return "Map 2" if map1 else f"step {int(step)}"


def result_strip(tag: str, C: dict, map_key: str | None = None):
    """Step 3's strip after a cleaning (key res_cards): the readings kept, the area of the kept readings, the mean
    and the average dry yield of the clean file against the import it started from; the final yield when a
    correction was applied (the grower's weight with 'adjust', the combine factor) and the monitor against the
    grower's weight when it was only compared; the total dry bushels. With another attribute chosen on the clean map
    (map_key; default the step 3 map of C), the mean, average (and total, for a yield) of that attribute instead."""
    X = result_numbers(tag, C)
    if X is None:
        return
    R = C["R"]
    s = X["step"]
    sw = ((R.get("sms3sigma") or {}).get("swath") or {}) if not X["A3"] else {}
    bias = {str(k): float(v) for k, v in (sw.get("lateral_bias_ft") or {}).items() if v is not None}
    sw_ = start_map_word(s, tag)                         # 0.4.6: 'Map 2' (step 2's map the cleaning starts from)
    swf = sw_ if sw_.startswith("step") else f"{sw_} of step {s}"
    hk = (f"Of the {int(R.get('n_read') or R['n_in']):,} readings the cleaning started from ({swf})"
          + (f"; {int(R['n_in']):,} inside the boundary (S1 clipped {clipped_of(C):,})" if C.get("boundary") else "")
          + (f"; S2 narrowed {int(sw.get('n_narrowed') or 0):,}" + (f" over {sw['scope']}" if sw.get("scope") else "")
             if not X["A3"] else "")
          + (" (lateral offset of the logged points: " + ", ".join(f"{k} {v:+.2f} ft" for k, v in bias.items()) + ")"
             if bias else "") + ". Each step's count is in the Steps tab.")
    # the readings the cleaning started from, less those outside the boundary (S1 runs first): said, so that the
    # count of step 2 and this one tell the same story
    n_cl = clipped_of(C) if C.get("boundary") else 0
    cards = [{"label": "Readings kept", "value": f"{R['n_kept']:,}",
              "delta": f"of {int(R['n_in']):,}" + (" inside the boundary" if n_cl else "")
                       + f" · {float(R['removed_pct']):.2f} % removed", "help": hk}]
    FM = X["FM"]
    if X["area"]:
        cards.append({"label": "Area of the kept readings", "value": f"{X['area']:,.2f} ac",
                      "help": "Distance x width of the kept readings"
                              + ("" if X["A3"] else ", after S2 narrowed the overlapping strips") + "."
                              + (f" The cleaning record gives {float(FM['area_ac']):,.2f} ac (what the SMS Summary of "
                                 "the clean file shows)." if FM.get("area_ac") else "")})

    def vs(a, b, unit):                                  # 0.4.6: thousands separated, named as step 2 names its map
        return None if (a is None or b is None) else f"{a - b:+,.2f} {unit} vs {sw_}".replace("  ", " ")
    # the boxes follow the attribute chosen on the clean map under them (its mean, average and, for a yield, total)
    pick = chosen_attr(map_key or f"clean_{key_of(C['shp'])}", X["cdf"])
    if pick and pick != (X["col"] if X["A3"] else X["ycol"]):
        cards += attr_cards(X["cdf"], pick, base=X.get("raw"), base_word=f"vs {sw_}", suffix=", cleaned",
                            help_word="the kept readings")
        card_row(cards, key="res_cards")
        return
    if X["A3"]:
        col, unit = X["col"], X["unit"]
        cards.append({"label": f"Mean {col}, cleaned", "value": f"{X['cl_m']:,.2f} {unit}".strip(),
                      "delta": vs(X["cl_m"], X["raw_m"], unit),
                      "help": "The plain mean of the kept readings (as SMS Edit Legend), against every reading of "
                              "the file."})
        if X["cl_a"] is not None:
            cards.append({"label": f"Average {col}, cleaned (SMS)", "value": f"{X['cl_a']:,.2f} {unit}".strip(),
                          "delta": vs(X["cl_a"], X["raw_a"], unit),
                          "help": "As the SMS summary: the area-weighted average, the total divided by the area."})
        if is_yield_attr(X["cdf"], col):
            cards += [c for c in attr_cards(X["cdf"], col, base=X.get("raw"), base_word=f"vs {sw_}",
                                            suffix=", cleaned", help_word="the kept readings")
                      if c["label"].startswith("Total")]
        cards.append({"label": "Passes of " + str(R.get("main")), "value": f"{R.get('passes', 1)}",
                      "help": "The 3-sigma passes of the main attribute (another while its SD falls by more than "
                              "25 %)."})
        card_row(cards, key="res_cards")
        return
    ycol, L, CL = X["ycol"], X["L"], X["CL"]
    cards.append({"label": "Mean dry yield, cleaned", "value": f"{X['cl_m']:,.2f} bu/ac",
                  "delta": vs(X["cl_m"], X["raw_m"], "bu/ac"),
                  "help": f"The plain mean of {ycol} over the kept readings (as SMS Edit Legend): the monitor's yield "
                          f"after the clip and the 3-sigma steps, against the import the cleaning started from ({swf}, "
                          "every reading)."})
    if X["cl_a"] is not None:
        cards.append({"label": "Average dry yield, cleaned (SMS)", "value": f"{X['cl_a']:,.2f} bu/ac",
                      "delta": vs(X["cl_a"], X["raw_a"], "bu/ac"),
                      "help": f"As the SMS summary: the Average of {ycol}, area-weighted (the total divided by the "
                              "area)." + (f" The cleaning record gives {float(FM['average_area_weighted']):,.2f} bu/ac."
                                          if FM.get("average_area_weighted") is not None and FM.get("column") == ycol
                                          else "")})
    if X["cl_t"] is not None:
        cards.append({"label": total_label(X["cdf"], ycol) + ", cleaned", "value": f"{X['cl_t']:,.2f} bu",
                      "delta": vs(X["cl_t"], X["raw_t"], "bu"),
                      "help": f"The total of {ycol} over the kept readings: sum of (yield x distance x width), the "
                              "average x the area (as the SMS Summary's total), against the import the cleaning "
                              f"started from ({swf})."})
    if X["adjusted"] or X["harm_on"]:
        fcol = X["fcol"]
        cards.append({"label": f"Final yield ({fcol})", "value": f"{X['fin_m']:,.2f} bu/ac",
                      "delta": " · ".join(x for x in (
                          f"average (SMS) {X['fin_a']:,.2f}" if X["fin_a"] is not None else "",
                          f"monitor vs grower {X['d_fin']:+.2f} %" if (X["adjusted"] and CL) else "") if x) or None,
                      "help": "The column to map (the file for DIFM carries it): the cleaned yield"
                              + (f" x the combine factor ({X['fac_txt']})" if X["harm_on"] else "")
                              + (f" x L {float(X['Lf']):.4f} (grower / monitor)" if X["adjusted"] and X["Lf"] is not None
                                 else "") + f". The monitor's {ycol} stays as logged. The mean of the kept readings; "
                                            "the Yield path tab shows each change."})
    if CL and not X["adjusted"]:
        Lf = X["Lf"]
        cards.append({"label": "Monitor vs grower", "value": f"{X['d_fin']:+.2f} %",
                      "delta": (f"grower {X['gro_ac']:,.2f} · monitor {X['mon_ac']:,.2f} bu/ac over "
                                f"{X['area_y']:,.2f} ac" if X["gro_ac"] is not None else None),
                      "help": "The monitor's total against the grower's weight on the same basis"
                              + (", after the combine factor" if L.get("combine_factor_changed_total") else "")
                              + ": + = the monitor read more (L = grower / monitor = "
                              + (f"{float(Lf):.4f}" if Lf is not None else "per combine") + "). Validate only: "
                              "compared, not applied"
                              + (f"; it would confirm the combine factor of {', '.join(X['would'])}" if X["would"]
                                 else "") + ". The Grower's data tab has the details."})
    card_row(cards, key="res_cards")


def yield_path_box(tag: str, C: dict):
    """'What made the final yield' (the Yield path tab): the import the cleaning started from (named by its step),
    what the cleaning changed (each step's share: the table under it), the combine factor and the grower's data
    (applied with 'adjust', only compared with 'validate'), as the plain mean (SMS Edit Legend) and as the Average of
    the SMS summary (total / area)."""
    X = result_numbers(tag, C)
    if X is None or X["A3"]:
        return
    R = C["R"]
    L, harm_on, adjusted, Lf = X["L"], X["harm_on"], X["adjusted"], X["Lf"]

    def path(r, c, h, f):
        # only what moved the yield: the cleaning, a combine factor, the grower's data (the cards' "?" say what the
        # mean and the average are; the Combines and Grower's data tabs the rest)
        s_ = [f"{r:,.2f} &rarr; cleaning {c - r:+.2f} &rarr; <b>{c:,.2f}</b>" if r is not None
              else f"cleaned <b>{c:,.2f}</b>"]
        if harm_on and h is not None:
            s_.append(f"combine factor {h - c:+.2f} &rarr; <b>{h:,.2f}</b>")
        elif factor_outcome(R) is not None:
            s_.append("combine factor not applied (Combines tab)")
        if adjusted and f is not None and h is not None:
            s_.append(f"grower &times; L {Lf:.4f} {f - h:+.2f} &rarr; <b>{f:,.2f}</b>")
        elif L:
            s_.append("grower: compared only" + (f" (adjusted {h * float(Lf):,.2f})" if (Lf and h is not None) else ""))
        return " &rarr; ".join(s_)
    fcol, ycol = X["fcol"], X["ycol"]
    lines = ["<b>What made the final yield</b> &middot; from " + html.escape(X["start"])
             + (f" &middot; map {html.escape(fcol)}" if fcol != ycol else ""),
             "Mean: " + path(X["raw_m"], X["cl_m"], X["h_m"], X["fin_m"])]
    if X["cl_a"] is not None:
        lines.append("Average (SMS): " + path(X["raw_a"], X["cl_a"], X["h_a"], X["fin_a"]))
    note = ("<br><span class=\"oced-note\">Combine factor: " + html.escape(X["fac_txt"]) + "</span>") if harm_on else ""
    st.html('<div class="oced-path">' + "<br>".join(lines) + note + "</div>")
    if adjusted and X["gro_ac"] is not None:
        gap = L.get("yld_level_vs_ticket_pct")
        st.caption(f"Grower: {X['gro_ac']:,.2f} bu/ac over every reading processed",
                   help="L = grower / monitor is set on the totals of every reading processed"
                        + (" and of the readings Import as SMS left out below its minimum"
                           if (L.get("import_left_out") or {}).get("included_in_L") else "")
                        + " (the scale weighed all "
                        f"the grain): the grower's bu/ac is that total over {X['area_y']:,.2f} ac ({X['area_src']}). "
                        "The final mean and average are over the kept readings only, so they differ from it"
                        + (f"; the adjusted column of every processed reading sums to {yc.vs_weight(gap)}"
                           if gap is not None and abs(float(gap)) > 0.05 else "") + ".")


def all_clean_zip() -> str | None:
    """clean_shapefiles/OCED_clean_shapefiles.zip, the clean shapefiles of every cleaned file of the work, when there
    are at least two (None otherwise; a zip left from more cleanings is removed). Written again only when a clean file
    changed since (a large field takes seconds to zip), under a temporary name swapped in at the end; a clean
    shapefile whose .shp and .dbf do not hold the same number of records is left out."""
    if not ss.get("workdir"):
        return None
    zp = os.path.join(ss.workdir, "clean_shapefiles", "OCED_clean_shapefiles.zip")
    C = {t: c for t, c in ss.cleaned.items() if c.get("shp") and os.path.exists(c["shp"])}
    if len(C) < 2:
        if os.path.exists(zp):
            try:
                os.remove(zp)
            except OSError:
                pass
        return None
    parts = []
    for t, c in C.items():
        base = os.path.splitext(c["shp"])[0]
        parts.append((t, base, tuple(mtime(base + e) for e in er.SHP_EXTS)))
    sig = (zp, tuple(parts))
    if os.path.exists(zp) and ss.get("_all_zip_sig") == sig:
        return zp
    tmp = zp + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for t, base, _ in parts:
            n_shp, n_dbf = shapefile_counts(base + ".shp")
            if n_shp != n_dbf:
                continue
            for e in er.SHP_EXTS:
                if os.path.exists(base + e):
                    z.write(base + e, f"{t}/{os.path.basename(base)}{e}")
    try:
        os.replace(tmp, zp)
    except OSError:                                      # the zip is open elsewhere: the previous one stays
        try:
            os.remove(tmp)
        except OSError:
            pass
        return zp if os.path.exists(zp) else None
    ss["_all_zip_sig"] = sig
    return zp


# ------------------------------------------------------------------------------------------------ the monitor's format
NATIVE_DIR = "native"            # <work folder>/native/<tag>/: the clean harvest written in the monitor's format
NATIVE_CAVEAT = ("Not yet tested in SMS: read it into a scratch SMS project, not into the project that holds the "
                 "original data, and do not run Clip / Optimize Swath Widths / 3-sigma on it again.")
NATIVE_HOW = {
    "cnh_cn1": "Unzip it and read it in SMS with Read File(s) > Case IH > AFS Pro 700 (*.vy1), searching the unzipped "
               "folder. Every write gets a new card folder name (SMS refuses a card name it has archived); the task "
               "ids are the original card's.",
    "jd_gs3_rcd": "Unzip it to a folder or a USB stick and read it in SMS as a GreenStar 3 card (start / stop delay "
                  "0). New file ids are written, so SMS does not take it for the card it archived.",
    "jd_jdl": "Unzip it and read it into SMS as raw .jdl logs. If SMS says a file is already archived, rename the .jdl "
              "files with a suffix and import again.",
    "isoxml": "Read it with SMS's ISOXML / TASKDATA import and map the grower, farm, field and product at import.",
}
NATIVE_SETTINGS = ("Use the Processing Settings of the raw read (the clean run's weight to volume, dry moisture and "
                   "min / max yield; expand dry moisture off, start / stop delay 0, flow shift 0, manual swath off) and "
                   "compare SMS's Summary and points with the totals shown here.")
NATIVE_SETTINGS_NAMED = ("Use the SMS settings named in the line beside the writer (where a line names them; for any "
                         "other writer the Processing Settings of the raw read) and compare SMS's Summary and points "
                         "with the totals shown here.")
# a line beside the writer says only that the grain timing differs (no settings to name): the raw read's settings, and
# why its totals will not match
NATIVE_SETTINGS_TIMING = NATIVE_SETTINGS[:-1] + " (the line beside the writer says why the totals differ)."
NATIVE_FILE_LABEL = {"cnh_cn1": "CNH_clean_card", "jd_gs3_rcd": "GS3_clean_card", "jd_jdl": "JDL_clean_logs",
                     "isoxml": "ISOXML_TASKDATA"}
NATIVE_LOOSE = ("notes", "warnings")
# the folder each writer writes into under native/<tag>/ (short: the tag is in the path once already), and the most
# characters a writer adds after that folder besides the input card's own tree (ISOXML: _<14-digit stamp> and
# TASKDATA/LINKLIST.XML; Case IH: <8>.cn1/; Gen4: _<15-character stamp> when the folder is there already)
NATIVE_OUT_NAME = {"cnh_cn1": "cn1", "jd_gs3_rcd": "gs3", "jd_jdl": "jdl", "isoxml": "isoxml"}
NATIVE_OUT_KEY = {"jd_gs3_rcd": "folder_name"}            # the writer's own name for the option (else out_name)
NATIVE_EXTRA = {"cnh_cn1": len("/12345678.cn1"), "jd_jdl": len("_20261111-120000"),
                "isoxml": len("_20261111120000/TASKDATA/LINKLIST.XML")}


def native_dir(tag: str) -> str:
    return os.path.join(ss.workdir, NATIVE_DIR, tag)


def _input_tree_depth(root: str | None, fid: str) -> int:
    """The longest path a writer copies from the input card (relative to where it starts the card in its folder):
    every file under the input folder (a Case IH card: below its .cn1 folder; a GreenStar 3 card: from the folder
    above its cards, as the writer keeps their own folder names; Gen4 logs: below the folder that holds JD-Data, under
    a number when there are several, as the writer writes them: jd_jdl_write.out_relpath). 0 without an input
    folder."""
    if not root or not os.path.isdir(root):
        return 0
    base = root
    if fid == "jd_jdl":
        from engine.formats import jd_jdl_write as jw
        roots = jw.record_roots(root)
        return max((len(jw.out_relpath(os.path.join(d, f), roots)) for d, _, fs in os.walk(root) for f in fs),
                   default=0)
    if fid == "jd_gs3_rcd":
        from engine.formats import jd_gs3_rcd_write as gw
        cards = sorted({gw._card_root(os.path.join(d, f), root) for d, _, fs in os.walk(root) for f in fs
                        if f.lower().endswith(".fdl")})
        if cards:
            base = os.path.commonpath(cards) if len(cards) > 1 else os.path.dirname(cards[0])
    best = 0
    for d, _, fs in os.walk(root):
        for f in fs:
            rel = os.path.relpath(os.path.join(d, f), base)
            if fid == "cnh_cn1":
                parts = re.split(r"[\\/]", rel)
                cut = max((i for i, x in enumerate(parts) if x.lower().endswith(".cn1")), default=-1)
                rel = os.sep.join(parts[cut + 1:])
            best = max(best, len(rel))
    return best


def native_depth(t: str, fid: str, src: dict | None) -> int:
    """The longest path the writer of fid will create for the file `t` (native/<tag>/<NATIVE_OUT_NAME>/...): the work
    folder, the tag, the writer's folder, what the writer adds and the input card's own tree."""
    root = (src or {}).get("input_root") if fid != nw.ISOXML else None
    return (len(os.path.abspath(native_dir(t))) + 1 + len(NATIVE_OUT_NAME.get(fid, fid)) + NATIVE_EXTRA.get(fid, 0)
            + (1 + _input_tree_depth(root, fid) if root else 0))


def writer_source(D: dict) -> dict | None:
    """The decode source a writer reads (engine.run.decode_source of a raw dataset), its paths found again under the
    work folder when the work was moved or reopened elsewhere (the input folder, the decode report, the decoded
    file: engine/works.py resolve_moved) and the decode report the work keeps (the same report old_decode reads, so
    that the step-4 buttons and the 'older version' message agree when its JSON is gone). A point export has no raw
    source (ISOXML only): its import's weight to volume and dry moisture as {kind 'export', options}, else None."""
    src = D.get("source")
    if not isinstance(src, dict) or src.get("kind") != "decoded":
        # a point export: no raw source, only what its import as SMS used (the weight to volume and the dry moisture
        # the ISOXML writer needs when the file's columns do not give them)
        RS = (D.get("sms_import") or {}).get("resolved") or {}
        if not (RS.get("test_weight_lb_bu") or RS.get("dry_moisture_pct") is not None):
            return None
        return {"kind": "export", "format": None, "label": D.get("label"),
                "options": {"test_weight_lb_bu": RS.get("test_weight_lb_bu"),
                            "std_moisture_pct": RS.get("dry_moisture_pct"),
                            "crop": si.crop_key(RS.get("product")) if RS.get("product") else None}}
    s = dict(src)
    wd = ss.workdir
    root = ew.input_root(D, wd) if hasattr(ew, "input_root") else s.get("input_root")
    if root:
        s["input_root"] = root
    for k in ("decode_report", "decoded_shp"):
        if s.get(k):
            s[k] = ew.resolve_moved(ew.abspath(s[k], wd), wd)
    if isinstance(D.get("report"), dict) and not isinstance(s.get("report"), dict):
        s["report"] = D["report"]
    return s


def clean_machines(shp: str) -> list:
    """The machines of a clean file as a writer keys them (its machine column, else its dataset column)."""
    try:
        import pyogrio
        cols = list(pyogrio.read_info(shp)["fields"])
        det = yc.detect_columns(cols)
        col = det.get("machine") or det.get("dataset")
        if not col:
            return []
        v = pyogrio.read_dataframe(shp, columns=[col], read_geometry=False)[col].astype(str)
        return sorted(set(v.replace({"": np.nan, "nan": np.nan, "None": np.nan}).dropna()))
    except Exception:                                    # no list: the writers apply nothing then
        return []


def native_factors(C: dict) -> tuple[dict | None, str]:
    """What the clean yields of a cleaning contain besides the monitor's grain: ({machine: factor} for the written
    grain, the text), None when nothing was applied in step 3. The combine factor applied (factor_outcome) times,
    when the yields were adjusted to the grower's weight, the L in the file (factor_final: after the combine factor),
    for every machine of the clean file. The writers rebuild the grain from the raw records (CNH, GreenStar 3, Gen4)
    or from the clean file's Yld_Mass_W (ISOXML), which hold neither, so the same factors apply to every format."""
    R = C.get("R") or {}
    FO = factor_outcome(R)
    applied = dict((FO or {}).get("applied") or {})
    L = R.get("level") or {}
    Lf = None
    if C.get("adjusted") and L:
        Lf = L.get("factor_final") if L.get("factor_final") is not None else L.get("factor")
    if not applied and Lf is None:
        return None, ""
    machines = sorted(set(clean_machines(C["shp"])) | set(applied)
                      | {str(k) for k in ((R.get("machines") or {}).get("factor_applied") or {})})
    if not machines:
        return None, "the clean file names no machine: no factor can be written"
    f = {m: float(applied.get(m, 1.0)) * (float(Lf) if Lf is not None else 1.0) for m in machines}
    parts = []
    if applied:
        parts.append("the combine factor (" + ", ".join(f"{m} x {v:.4f}" for m, v in applied.items()) + ")")
    if Lf is not None:
        parts.append(f"the grower's level L {float(Lf):.4f}")
    return f, " and ".join(parts)


def _native_summary(res: dict, factors: bool = False) -> dict:
    """The writer's own check in one line: {ok (True / False / None), line, problems}. factors: the written grain
    carries the factors of step 3 (the GreenStar 3 writer then compares it with the clean file x the factor)."""
    fid = res.get("format_id")
    chk = res.get("check") or {}
    if fid == "cnh_cn1" and chk:
        line = (f"decoded back: {int(chk.get('readings_written') or 0):,} readings on the written card, "
                f"{int(chk.get('readings_kept') or 0):,} kept, {int(chk.get('readings_clean') or 0):,} clean rows")
        return {"ok": bool(chk.get("ok")), "line": line, "problems": list(chk.get("problems") or [])}
    if fid == "jd_gs3_rcd" and chk:
        if chk.get("error"):
            return {"ok": False, "line": f"the written card could not be checked: {chk['error']}", "problems": []}
        miss, extra = int(chk.get("missing") or 0), int(chk.get("extra") or 0)
        ngd = int(chk.get("n_grain_differs") or 0)
        mx = (chk.get("max_abs") or {}).get("wet_kg")
        kb = int(chk.get("kept_below_min") or 0)        # kept readings a reader with the minimum yield leaves out
        line = (f"decoded back: {int(chk.get('decoded') or 0):,} readings, {int(chk.get('matched') or 0):,} matched, "
                f"{miss:,} missing, {extra:,} extra"
                + (f" ({kb:,} of the kept readings read below the minimum yield and are not given back)" if kb else "")
                + f"; the grain of {ngd:,} reading(s) differs from the clean file"
                + (" x the factor of its combine" if factors else "") + " by more than 0.5 g"
                + (f" (at most {float(mx) * 2.20462262185:,.2f} lb)" if (ngd and mx is not None) else ""))
        # the writer reports a reading's grain that moved to a neighbouring record as a note, not as a failure: the
        # written grain total is in the counts line (grain kept x factor / written)
        return {"ok": miss == 0 and extra == 0, "line": line, "problems": []}
    if fid == "jd_jdl" and chk:
        line = (f"decoded back: {int(chk.get('n_matched') or 0):,} of {int(res.get('n_kept') or 0):,} kept readings, "
                f"{int(chk.get('n_missing') or 0):,} missing, {int(chk.get('n_extra') or 0):,} extra")
        return {"ok": bool(chk.get("ok")), "line": line, "problems": []}
    V = res.get("verify") or {}
    if fid == nw.ISOXML and V:
        # a reading with no grain is written but is not a point when the set is read (SMS: no flow, no point)
        ng = int(V.get("n_no_grain") or 0)
        line = (f"{int(res.get('n_kept') or 0):,} readings written, read back as {int(V.get('n_points') or 0):,} "
                "points" + (f" ({ng:,} readings with no grain are not points)" if ng else "")
                + f", {int(V.get('n_matched') or 0):,} matched; area "
                f"of a reading within {100 * float(V.get('p99_area_rel') or 0):.2f} % (99th percentile), the largest "
                f"{100 * float(V.get('max_area_rel') or 0):.2f} %")
        ok = int(V.get("n_points") or -1) == int(V.get("n_matched") or -2) == int(res.get("n_kept") or -3) - ng
        return {"ok": ok, "line": line, "problems": []}
    return {"ok": None, "line": "no check of the written file", "problems": []}


def _totals_rows(res: dict) -> list:
    """The totals table of a write: [{'': what, n, area_ac, wet_lb, dry_bu, bu_ac, moisture_pct}]."""
    def row(what, T):
        if not isinstance(T, dict) or not T:
            return None
        n = T.get("n", T.get("gps_count", T.get("n_points")))
        return {"": what, "readings": None if n is None else int(n), "area (ac)": T.get("area_ac"),
                "wet (lb)": T.get("wet_lb"), "dry (bu)": T.get("dry_bu"),
                "dry yield (bu/ac)": T.get("bu_ac", (T["dry_bu"] / T["area_ac"]) if (T.get("dry_bu") is not None
                                                                                     and T.get("area_ac")) else None),
                "moisture (%)": T.get("moisture_pct")}
    fid = res.get("format_id")
    out = []
    if fid == "cnh_cn1":
        out = [row("the clean file", res.get("clean_totals")), row("the card's points", res.get("points_totals")),
               row("what the SMS Summary should show", res.get("expected_summary"))]
    elif fid == "jd_gs3_rcd":
        out = [row("what SMS should show if it reads the card as OCED does", res.get("expected_summary"))]
    elif fid == "jd_jdl":
        ES = res.get("expected_summary") or {}
        out = [row("the logs as read", ES.get("all") if isinstance(ES, dict) else None),
               row("the clean file", res.get("clean_summary"))]
    elif fid == nw.ISOXML:
        V = res.get("verify") or {}
        out = [row("written", res.get("totals")), row("read back", V.get("totals_read"))]
    return [r for r in out if r]


def native_record(t: str, C: dict, res: dict, opts: dict) -> dict:
    """The small record of one write kept next to it (native/<tag>/<format>.json): what the page shows of it, the zip
    relative to the work folder, the clean file it was written from (its modification time: a later cleaning makes
    the write stale) and the options."""
    keep = {}
    for k in ("format_id", "label", "native", "sms_tested", "n_kept", "n_removed", "n_not_offered", "logs_written",
              "logs_in_units", "mode", "totals_mode"):
        if res.get(k) is not None:
            keep[k] = res[k]
    if res.get("format_id") == "cnh_cn1":
        keep["card_names"] = sorted(str(v) for v in (res.get("card_names") or {}).values())
    if res.get("format_id") == "jd_gs3_rcd":
        G_ = ((res.get("grain") or {}).get("kg") or {})
        keep["grain_lb"] = {k: float(G_[k]) * 2.20462262185 for k in ("kept_x_factor", "written") if G_.get(k) is not None}
    ES = res.get("expected_summary") if isinstance(res.get("expected_summary"), dict) else {}
    if int(ES.get("n_below_min") or 0) > 0:              # written, but below the reader's minimum yield
        keep["below_min"] = {"n": int(ES["n_below_min"]), "min_yield": ES.get("min_yield")}
    elif "n_below_min" not in ES and (opts.get("factors") or not opts.get("widths", True)
                                      or written_min_yield(t)[1]):
        # a writer that does not count them (its totals then hold them): the readings written whose dry yield x the
        # factor of their combine (with the logged widths: their logged yield) falls below the minimum of the reader
        # (the import's; for a point export written as ISOXML task data, SMS's minimum for task data)
        BM = below_min_written(t, C, opts.get("factors") or {}, widths=bool(opts.get("widths", True)))
        if BM:
            keep["below_min"] = {**BM, "in_totals": True}
    if res.get("format_id") == nw.ISOXML:
        keep["machines"] = [{k: m.get(k) for k in ("machine", "n_readings", "sections", "section_mm", "header_mm")}
                            for m in (res.get("machines") or [])]
        keep["index_csv"] = ew.relpath(res.get("index_csv"), ss.workdir) if res.get("index_csv") else None
    wd = ss.workdir
    tot = _totals_rows(res)
    if opts.get("factors"):                              # the written grain carries them, the clean file not
        for r in tot:
            if r[""] == "the clean file":
                r[""] = "the clean file (without the factors of step 3)"
    return {**keep, "zip": ew.relpath(res.get("zip"), wd), "path": ew.relpath(res.get("path"), wd),
            "files_changed": len(res.get("files_changed") or []), "notes": [str(x) for x in res.get("notes") or []],
            "warnings": [str(x) for x in res.get("warnings") or []],
            "check": _native_summary(res, factors=bool(opts.get("factors"))),
            "totals": tot, "written_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "clean_shp": os.path.basename(C["shp"]), "clean_mtime": mtime(C["shp"]), "options": opts,
            "app_version": VERSION}


def written_min_yield(t: str) -> tuple:
    """(minimum, raised): the minimum yield SMS applies when it reads the clean harvest of `t` written in a monitor's
    format. Raw monitor data is written in its own format and read with the minimum of the file's import (raised
    False). A point export, imported as SMS's generic import (no minimum above 0), is written as ISOXML task data,
    which SMS reads as raw data: the minimum SMS gives ISOXML task data (raised True when it lies above the import's),
    unless the user typed the import's minimum."""
    IM = (ss.datasets.get(t) or {}).get("sms_import") or {}
    RS = IM.get("resolved") or {}
    lo = RS.get("min_yield")
    if IM.get("family") != "point" or (IM.get("sources") or {}).get("min_yield") == si.SRC_YOU:
        return lo, False
    try:
        iso = si.resolve(si.settings({"product": RS.get("product")} if RS.get("product") else {}), None, None,
                         "isoxml")["min_yield"]
    except ValueError:
        iso = si.SMS_JD_MIN_YIELD
    own = 0.0 if lo in (None, si.AUTO) else float(lo)
    return (iso, True) if iso is not None and float(iso) > own else (lo, False)


def below_min_written(t: str, C: dict, factors: dict | None, widths: bool = True) -> dict | None:
    """{n, min_yield} of the readings of `t` written whose dry yield x the factor of their combine falls below the
    minimum yield of the file's import as SMS: written, but a reader with that minimum (SMS) leaves them out. The dry
    yield is the clean file's yield column as the cleaning finds it (yc.detect_columns: Yld_Vol_Dr, an Operations
    Center VRYIELDVOL ...); widths False: the writers keep the logged width of a narrowed reading, which then reads
    its logged yield, the clean one / Swath_Scl. The minimum is the reader's (written_min_yield): for a point export,
    whose clean file keeps the readings below SMS's minimum for raw data, they count also without factors. None when
    there are none, no minimum or no dry yield column."""
    lo, raised = written_min_yield(t)
    factors = factors or {}
    if (not factors and widths and not raised) or lo is None or lo == si.AUTO:
        return None
    try:
        import pyogrio
        cols = list(pyogrio.read_info(C["shp"])["fields"])
        det = yc.detect_columns(cols)
        mcol = det.get("machine") or det.get("dataset")
        ycol = det.get("yield")
        if not ycol:
            return None
        scol = "Swath_Scl" if (not widths and "Swath_Scl" in cols) else None
        df = pyogrio.read_dataframe(C["shp"], columns=[ycol] + [c for c in (mcol, scol) if c], read_geometry=False)
    except Exception:                                    # the count is a note: no count, no note
        return None
    f = (df[mcol].astype(str).map(lambda m: float(factors.get(m, 1.0))).to_numpy(float) if mcol
         else np.ones(len(df)))
    y = pd.to_numeric(df[ycol], errors="coerce").to_numpy(float)
    if scol:
        s = pd.to_numeric(df[scol], errors="coerce").to_numpy(float)
        y = np.where(np.isfinite(s) & (s > 0), y / np.where(s > 0, s, 1.0), y)
    n = int((y * f < float(lo)).sum())
    return {"n": n, "min_yield": float(lo)} if n else None


def native_results(t: str, C: dict | None) -> dict:
    """{format id: record} of the clean harvest of `t` written in a monitor's format (native/<tag>/<format>.json),
    each with 'zip_abs' (the zip, found again under a moved work folder) and 'stale' (written from another cleaning
    than the one on screen, or its zip is gone)."""
    out = {}
    if not ss.get("workdir") or not C or not C.get("shp"):
        return out
    d = native_dir(t)
    if not os.path.isdir(d):
        return out
    for n in sorted(os.listdir(d)):
        if not n.lower().endswith(".json"):
            continue
        try:
            with open(os.path.join(d, n), encoding="utf-8") as fh:
                rec = json.load(fh)
        except (OSError, ValueError):
            continue
        if not isinstance(rec, dict) or not rec.get("format_id"):
            continue
        z = ew.resolve_moved(ew.abspath(rec.get("zip"), ss.workdir), ss.workdir) if rec.get("zip") else None
        rec["zip_abs"] = z if (z and os.path.exists(z)) else None
        same = (rec.get("clean_shp") == os.path.basename(C["shp"])
                and abs(float(rec.get("clean_mtime") or 0) - mtime(C["shp"])) < 1e-3)
        rec["stale"] = (not same) or rec["zip_abs"] is None
        out[str(rec["format_id"])] = rec
    return out


NATIVE_ASIDE = "~"               # an earlier Case IH / GreenStar 3 card set waits under <name>~ while a new one is
                                 # written (native_set_aside)
NATIVE_REPLACED = ("cnh_cn1", "jd_gs3_rcd")     # writers that write their card folder again under the same name


def _remove_path(p: str):
    shutil.rmtree(p) if os.path.isdir(p) and not os.path.islink(p) else os.remove(p)


def native_put_back(moved) -> list:
    """After a write that was refused or failed: what the writer left in place of the earlier set is removed and the
    earlier set (native_set_aside) moved back. Returns the asides that could not be put back."""
    left = []
    for p, a in reversed(moved):
        try:
            if os.path.lexists(p):
                _remove_path(p)
            os.replace(a, p)
        except OSError:
            left.append(a)
    return left


def native_drop_aside(moved) -> list:
    """After a write that succeeded: the earlier set moved aside is removed. Returns the names that could not be."""
    left = []
    for _, a in moved:
        try:
            _remove_path(a)
        except OSError:
            left.append(os.path.basename(a))
    return left


def native_written_only(folder: str, fmt_id: str) -> bool:
    """Whether the card folder `folder` holds only what the writer of fmt_id writes there, the test the writer itself
    makes before it replaces such a folder: Case IH (engine/formats/cnh_cn1_write.py), only .cn1 card folders;
    GreenStar 3 (engine/formats/jd_gs3_rcd_write.py _check_output), only card files (_OUT_EXTS) at any depth."""
    if not os.path.isdir(folder) or os.path.islink(folder):
        return False
    if fmt_id == "cnh_cn1":
        return all(x.lower().endswith(".cn1") and os.path.isdir(os.path.join(folder, x)) for x in os.listdir(folder))
    from engine.formats import jd_gs3_rcd_write as gw
    return all(f.lower().endswith(gw._OUT_EXTS) for _, _, fs in os.walk(folder) for f in fs)


def native_set_aside(out: str, fmt_id: str) -> list:
    """Case IH and GreenStar 3 (NATIVE_REPLACED): the card set written before under `out` (its folder
    native/<tag>/<cn1|gs3> and its zip) moved aside to the same name + NATIVE_ASIDE, so that a write that is refused
    or fails leaves it as it was (native_put_back) and one that succeeds replaces it (native_drop_aside), as the other
    formats' sets are replaced once the new one is written (drop_earlier_sets). One character longer: native_depth
    keeps a write within PATH_LIMIT (250), the aside within the 259 Windows opens. An aside left behind is dealt with
    first: the writers write the zip last, so a set with its zip is whole (a write that finished, whose aside could
    not be removed: the aside goes), and a set without it was left half-written by a write that stopped (the app
    closed): it goes and the aside is put back. A card folder that holds
    anything the writer does not write (native_written_only) is not moved: the writer refuses it, as it refuses any
    such folder, and nothing changes. Returns the (path, aside) pairs moved; ValueError, nothing changed, when a file
    of the earlier set is held open."""
    base = NATIVE_OUT_NAME.get(fmt_id)
    if fmt_id not in NATIVE_REPLACED or not base:
        return []
    pairs = [(os.path.join(out, base), os.path.join(out, base + NATIVE_ASIDE)),
             (os.path.join(out, base + ".zip"), os.path.join(out, base + NATIVE_ASIDE + ".zip"))]
    whole = os.path.lexists(pairs[1][0])                 # the zip is written last: the set in place is complete
    for p, a in pairs:
        if os.path.lexists(a):
            try:
                if whole and os.path.lexists(p):
                    _remove_path(a)                      # a write that finished: its aside is stale
                else:
                    if os.path.lexists(p):
                        _remove_path(p)                  # half-written by a write that stopped
                    os.replace(a, p)
            except OSError:
                pass                                     # then moving the set aside below says what to close
    if os.path.lexists(pairs[0][0]) and not native_written_only(pairs[0][0], fmt_id):
        return []
    moved = []
    for p, a in pairs:
        if not os.path.lexists(p):
            continue
        try:
            os.replace(p, a)
        except OSError:
            native_put_back(moved)
            raise ValueError(f"not written, nothing was changed: the earlier write {p} could not be moved aside while "
                             "the new one is written (a file of it is open in another program?): close it and write "
                             "again.") from None
        moved.append((p, a))
    return moved


def native_room(rest: int) -> int:
    """The longest workspace folder in which a new work can write a file in the monitor's format whose deepest path
    adds `rest` characters to the work folder and the tag (native_depth: native/, the writer's folder, what it adds
    and the input card's own tree), whatever the file's name: a work folder name of the full 16 + WORK_FOLDER_CHARS
    characters and the longest tag tag_budget gives there. As x + tag_budget_for(x) never falls as x grows, the first
    length from the top that fits is the longest. 0: none."""
    for n in range(PATH_LIMIT, 0, -1):
        x = n + 1 + 16 + WORK_FOLDER_CHARS
        if x + tag_budget_for(x) + rest <= PATH_LIMIT:
            return n
    return 0


def native_too_deep_msg(t: str, deep: int) -> str:
    """Step 6's refusal of a write whose deepest path (native_depth) would be `deep` characters, over PATH_LIMIT, and
    what to do. A new work of the same input (Open in step 1) has a folder of _new_work_len characters, and its tag
    for the file is the file's name cut to tag_budget_for that folder (fit_tag): not shorter than the tag the file has
    now when that fits the budget, and longer when this tag was cut shorter. Open the data again when the write fits
    there whatever tag the new work gives; when it fits only with the tag the file has now, the same and what to do
    should the write be refused there too; else a shorter workspace (workspace_advice, of at most what native_room
    gives), or, when no workspace is short enough, that the input's own folder tree is too deep."""
    wd = os.path.abspath(ss.workdir)
    rest = deep - len(wd) - len(t)                       # the tag is in native/<tag>/ once
    new = _new_work_len(wd)
    b = tag_budget_for(new)
    room = native_room(rest)
    deep_tree = "the input's own folder tree is too deep to be written below any work folder."
    ws = workspace_advice(room, "this write") if room >= len("C:\\OCED") else deep_tree
    again = "open the data again (step 1), then clean and write it in the new work."
    if new + b + rest <= PATH_LIMIT:
        what = again
    elif new + min(len(t), b) + rest <= PATH_LIMIT:
        then = workspace_advice(room, "this write", as_deep=False) if room >= len("C:\\OCED") else deep_tree
        what = (again + f" A new work may give the file a longer name than {t} (up to {b} characters), and the write "
                "would be refused there too: then " + then[:1].lower() + then[1:])
    else:
        what = ws
    return (f"not written: the deepest file would be {deep} characters long, {deep - PATH_LIMIT} over the {PATH_LIMIT} "
            f"this app keeps to (Windows opens a path up to 259). The work folder {ss.workdir} is {len(wd)} "
            "characters: " + what[:1].lower() + what[1:])


def _cleaning_import(t: str, C: dict | None) -> dict:
    """The import record the cleaning on screen was made from (its settings['sms_import']), else the file's."""
    IM = (((C or {}).get("R") or {}).get("settings") or {}).get("sms_import")
    return IM if isinstance(IM, dict) else ((ss.datasets.get(t) or {}).get("sms_import") or {})


TIMING_KEYS = (("flow_shift_s", "flow shift"), ("start_delay_s", "start delay"), ("stop_delay_s", "stop delay"))


def _monitor_crop_text(keeps) -> str:
    """The monitor's crop in the step-4 line: its name when it is an SMS product name, else the card's own text
    quoted, with the SMS product it stands for (a GreenStar 3 card's name cut at its field's width: "'Wheat (Hard Red
    Spri' (as the monitor stores it; SMS: Wheat - Spring)")."""
    s = str(keeps or "").strip()
    if not s:
        return "of the card"
    if si.sms_product(s) == s:
        return s
    k = si.crop_key(s)
    sms = si.sms_product(s) or (common.product_name(k) if k else None)
    return f"'{s}' (as the monitor stores it" + (f"; SMS: {sms})" if sms and sms != s else ")")


def native_read_settings(t: str, C: dict | None, fid: str) -> dict | None:
    """What SMS must be told to read the clean harvest of `t` written in the format fid with the clean file's yields,
    when its own read of that file would not give them: {keeps, product, tw, dm, manual, expand, timing, text}; None
    when SMS's read with its Processing Settings untouched gives them (or the import kept no record). A monitor's own
    format (Case IH card, GreenStar 3 card, Gen4 logs) keeps the crop, calibration, moisture and grain timing the
    monitor logged: SMS reads it as it reads the original data (the file's default import, step 2), so another
    product, weight to volume, dry moisture, Expand Dry Moisture or Use Manual Moisture of the cleaning's import must be
    set in SMS; a flow shift or start / stop delay of the cleaning's import ('timing': [(name, seconds)]) moved the
    grain between readings, which the file does not carry, so no read of it gives the clean file's yields exactly (the
    line says so). ISOXML task data written from the clean readings names the crop of the clean file and carries its
    moisture: SMS gives such a task its own weight and dry moisture for that crop (isoxml.ISO_SMS_CROPS, else the
    product table)."""
    D = ss.datasets.get(t) or {}
    IM = _cleaning_import(t, C)
    RS = IM.get("resolved") if isinstance(IM.get("resolved"), dict) else None
    if not RS or not RS.get("test_weight_lb_bu") or RS.get("dry_moisture_pct") is None:
        return None
    P = si.crop_key(RS.get("product")) if RS.get("product") else None
    timing = []
    if fid == nw.ISOXML:
        sv = iso_crops().get(P) if P else None
        mon = ({"crop": P, "test_weight_lb_bu": sv[0], "dry_moisture_pct": sv[1], "basis": "sms_crop"} if sv else
               ({"crop": P} if P else None))
        try:
            R0 = si.resolve(si.settings({}), P, mon, "isoxml")
        except ValueError:
            return None
        keeps, manual = None, False                       # the written task data carries the clean moisture
    else:
        IM0 = default_of(D).get("sms_import") or {}
        R0 = IM0.get("resolved") if isinstance(IM0.get("resolved"), dict) else None
        if R0 is None:
            B = import_basis(D)
            if B is None:
                return None
            R0 = default_resolved(B)
        keeps = IM0.get("crop") or (import_basis(D) or {}).get("crop") or R0.get("product") or None
        manual = bool(RS.get("use_manual_moisture"))
        for k, what in TIMING_KEYS:                       # the grain moved between readings by the import
            x = RS.get(k)
            if x is not None and float(x) != 0.0 and not _same_value(float(x), float(R0.get(k) or 0.0)):
                timing.append((what, float(x)))
    same = (si.crop_key(R0.get("product")) == P and _same_value(R0.get("test_weight_lb_bu"), RS["test_weight_lb_bu"])
            and _same_value(R0.get("dry_moisture_pct"), RS["dry_moisture_pct"])
            and bool(R0.get("expand_dry_moisture")) == bool(RS.get("expand_dry_moisture")) and not manual)
    if same and not timing:
        return None
    name = IM.get("sms_product") or (common.product_name(P) if P else None) or "the product"
    out = {"keeps": keeps, "product": name, "tw": float(RS["test_weight_lb_bu"]), "dm": float(RS["dry_moisture_pct"]),
           "manual": (float(RS["manual_moisture_pct"]) if (manual and RS.get("manual_moisture_pct") is not None)
                      else None), "expand": bool(RS.get("expand_dry_moisture")), "timing": timing}

    def v(x):                                            # 2 decimals, more when the value has them (a card's own)
        return f"{x:.2f}" if abs(x - round(x, 2)) < 1e-9 else f"{round(x, 4):g}"
    how = (f"product {name}, weight to volume {v(out['tw'])} lb/bu, dry moisture {v(out['dm'])} %"
           + (", Expand Dry Moisture on" if out["expand"] else "")
           + (f", Use Manual Moisture {v(out['manual'])} %" if out["manual"] is not None else ""))
    if fid == nw.ISOXML:
        out["text"] = ("This file names the crop of the clean file and carries its moisture, but SMS gives such task "
                       "data its own weight to volume and dry moisture for that crop: to get the clean file's yields, "
                       f"read it into SMS with {how}.")
        return out
    crop_t = _monitor_crop_text(keeps)
    late = ""
    if timing:
        tm = ", ".join(f"{w} {x:g} s" for w, x in timing)
        late = (f"the cleaning's import moved the grain between readings ({tm}) and this file keeps the grain timing "
                "the monitor logged, so no read of it gives the clean file's yields exactly: neither SMS's default "
                "read nor the same " + ("values" if len(timing) > 1 else "value") + " set in SMS reproduces them")
    if same:
        out["text"] = f"This file keeps the monitor's crop {crop_t} and its logged moisture, but {late}."
    elif timing:
        out["text"] = (f"This file keeps the monitor's crop {crop_t} and its logged moisture: read it into SMS with "
                       f"{how} for the clean file's crop and moisture; but {late}.")
    else:
        out["text"] = (f"This file keeps the monitor's crop {crop_t} and its logged moisture: to get the clean file's "
                       f"yields, read it into SMS with {how}.")
    return out


def native_caveat_text(note: str, RD: dict | None) -> str:
    """A writer's 'not yet tested in SMS' note when step 6 names how SMS reads the written file (RD, first in the
    notes): it points at the settings of that first note, not at the Processing Settings of the raw read (with those
    SMS gives other yields than the clean file's)."""
    s = str(note)
    if not RD or "Processing Settings of the raw read" not in s:
        return note
    if "read it into SMS with" not in str(RD.get("text")):       # only the grain timing differs: the raw read's
        return s.replace("the Processing Settings of the raw read", "the Processing Settings of the raw read (the "
                                                                    "first note says why its yields still differ)")
    return s.replace("the Processing Settings of the raw read", "the settings named in the first note")


def write_native(t: str, C: dict, fmt_id: str, opts: dict, log=print) -> dict:
    """Writes the clean harvest of `t` in the format fmt_id (engine/formats/native_write.py write) into
    native/<tag>/ and keeps its record there (native/<tag>/<format>.json). opts: widths, apply (the factors of step
    3), new_ids, advanced (the writer's own options). Raises ValueError (the writers' plain messages; for a Gen4 card
    jd_jdl_write.JdlReferenceError with .logs)."""
    D = ss.datasets[t]
    src = writer_source(D)
    fac, _ = native_factors(C) if opts.get("apply") else (None, "")
    out = native_dir(t)
    deep = native_depth(t, fmt_id, src)
    if deep > PATH_LIMIT:                                # Windows opens a path up to 259 characters
        raise ValueError(native_too_deep_msg(t, deep))
    os.makedirs(out, exist_ok=True)
    adv = dict(opts.get("advanced") or {})
    adv.setdefault(NATIVE_OUT_KEY.get(fmt_id, "out_name"), NATIVE_OUT_NAME.get(fmt_id, fmt_id))
    if fmt_id == "cnh_cn1":
        adv.setdefault("registry", os.path.join(WORKSPACE, "cn1_card_names.json"))   # one name never given twice
    RS_c = _cleaning_import(t, C).get("resolved") or {}
    if RS_c.get("use_manual_moisture") and RS_c.get("manual_moisture_pct") is not None:
        adv["manual_moisture_pct"] = float(RS_c["manual_moisture_pct"])   # the file keeps the logged moisture
    moved = native_set_aside(out, fmt_id)               # a Case IH / GreenStar 3 card written before
    try:
        res = nw.write(fmt_id, src, C["shp"], out, widths=bool(opts.get("widths", True)), factors=fac,
                       new_ids=bool(opts.get("new_ids", True)), log=log, isoxml_fallback=src is not None, **adv)
    except BaseException as e:                           # refused or failed: the earlier set comes back as it was
        back = native_put_back(moved)
        kept = (" The earlier write could not be put back: it is in " + ", ".join(back) + ".") if back else ""
        if isinstance(e, OSError) and (getattr(e, "winerror", None) == 206 or "too long" in str(e).lower()):
            raise ValueError(f"not written: a path of the output is too long for Windows ({e.filename or e}). Open the "
                             "data again in a shorter workspace folder (closer to the drive's root)." + kept) from None
        if kept and isinstance(e, Exception):
            raise ValueError(f"not written ({type(e).__name__}: {e}).{kept}") from e
        raise
    adv.pop("registry", None)
    for k in ("out_name", "folder_name", "manual_moisture_pct"):
        adv.pop(k, None)
    RD = native_read_settings(t, C, fmt_id)
    if RD:                                               # how SMS reads it with the clean file's yields
        res = {**res, "notes": [RD["text"]] + [native_caveat_text(n, RD) for n in (res.get("notes") or [])
                                               if n != RD["text"]]}
    left = drop_earlier_sets(out, fmt_id, res) + native_drop_aside(moved)
    if left:
        res = {**res, "warnings": list(res.get("warnings") or []) + [
            "an earlier write of this format could not be removed (a file of it is open?): "
            + ", ".join(os.path.join(out, n) for n in left)]}
    rec = native_record(t, C, res, {"widths": bool(opts.get("widths", True)), "factors": fac,
                                    "new_ids": bool(opts.get("new_ids", True)), "advanced": adv})
    p = os.path.join(out, f"{fmt_id}.json")
    with open(p + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(rec, fh, indent=1, default=yc._json_default)
    os.replace(p + ".tmp", p)
    return rec


def drop_earlier_sets(out: str, fmt_id: str, res: dict) -> list:
    """One written set per format under native/<tag>/: the Gen4 and ISOXML writers do not overwrite an earlier set
    (the Gen4 one adds a time stamp when its folder is there, ISOXML stamps every set), so once a new write succeeded
    the earlier sets of the same format (folder, zip, ISOXML index) are removed, as the Case IH and GreenStar 3
    writers replace theirs. Returns the names that could not be removed."""
    base = NATIVE_OUT_NAME.get(fmt_id)
    if fmt_id not in ("jd_jdl", nw.ISOXML) or not base or not os.path.isdir(out):
        return []
    keep = {os.path.normcase(os.path.basename(str(res.get(k)))) for k in ("path", "zip", "index_csv") if res.get(k)}
    pat = re.compile(rf"^{re.escape(base)}(_\d{{8}}-?\d{{6}})?(\.zip|_index\.csv)?$", re.I)
    left = []
    for n in sorted(os.listdir(out)):
        if not pat.match(n) or os.path.normcase(n) in keep:
            continue
        p = os.path.join(out, n)
        try:
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
        except OSError:
            left.append(n)
    return left


def _native_result_view(t: str, fid: str, NR: dict, key: str):
    """The last write of one format: its download, counts, the writer's check, the totals, warnings and notes."""
    stale = NR.get("stale")
    head = (f"**{NR.get('label') or fid}** · written {NR.get('written_at') or ''}"
            + (" · experimental" if fid == nw.ISOXML else ""))
    st.markdown(head)
    if stale:
        st.warning("Written from an earlier cleaning of this file (or its zip is gone): write it again to match the "
                   "clean file on screen.", icon=":material/sync_problem:")
    if NR.get("zip_abs"):
        zp = NR["zip_abs"]
        st.download_button(f"Download the {NR.get('label') or fid} (.zip)", data=lambda p=zp: open(p, "rb").read(),
                           file_name=f"{t}_{NATIVE_FILE_LABEL.get(fid, fid)}.zip", mime="application/zip",
                           key=f"nw_dl_{fid}_{key}", on_click="ignore", icon=":material/folder_zip:",
                           type="secondary" if stale else "primary")
    nk, nr = NR.get("n_kept"), NR.get("n_removed")
    parts = []
    if nk is not None:
        parts.append(f"{int(nk):,} readings kept")
    if nr is not None:
        parts.append(f"{int(nr):,} removed (" + ("set to not harvesting, none deleted" if fid != nw.ISOXML else
                                                 "not written") + ")")
    if NR.get("n_not_offered"):
        parts.append(f"{int(NR['n_not_offered']):,} harvest records the decoder never offered as readings (also set "
                     "to not harvesting)")
    if NR.get("logs_written") is not None:
        parts.append(f"{NR['logs_written']} of {NR.get('logs_in_units')} logs written")
    parts.append(f"{int(NR.get('files_changed') or 0):,} files changed")
    if NR.get("card_names"):
        parts.append("card folder " + ", ".join(NR["card_names"]))
    GL = NR.get("grain_lb") or {}
    if GL.get("kept_x_factor") is not None and GL.get("written") is not None:
        parts.append(f"grain kept x factor {GL['kept_x_factor']:,.2f} lb, written {GL['written']:,.2f} lb")
    st.caption("; ".join(parts) + ".")
    CK = NR.get("check") or {}
    if CK.get("ok") is False:
        st.error("The writer's own check: " + str(CK.get("line") or "") + (": " + "; ".join(CK["problems"][:5])
                                                                         if CK.get("problems") else ""),
                 icon=":material/error:")
    elif CK.get("line"):
        st.caption("The writer's own check (" + ("read back with the writer's own reader" if fid == nw.ISOXML else
                                                 "decoded back with OCED's decoder") + "): " + str(CK["line"]) + ".")
    BM = NR.get("below_min") or {}
    if BM.get("n"):
        st.caption(f"{int(BM['n']):,} of the readings written fall below the minimum yield"
                   + (f" ({float(BM['min_yield']):g} bu/ac dry)" if BM.get("min_yield") is not None else "")
                   + (" once the factors of step 3 are applied" if (NR.get("options") or {}).get("factors") else "")
                   + (" (written with the logged widths: a narrowed reading reads its logged, lower yield)"
                      if (NR.get("options") or {}).get("widths") is False else "")
                   + (": SMS leaves them out, so its points should count that many fewer than the readings in the "
                      "totals below (which count them)." if BM.get("in_totals") else
                      ": SMS leaves them out, so 'what SMS should show' counts that many readings fewer than were "
                      "written."))
    if NR.get("totals"):
        st.dataframe(pd.DataFrame(NR["totals"]), hide_index=True,
                     column_config={c: st.column_config.NumberColumn(format=f)
                                    for c, f in (("area (ac)", "%.2f"), ("wet (lb)", "%.0f"), ("dry (bu)", "%.1f"),
                                                 ("dry yield (bu/ac)", "%.2f"), ("moisture (%)", "%.2f"),
                                                 ("readings", "%d"))})
    if NR.get("index_csv"):
        st.caption("Index of the readings written (one row per reading, its record in the set): "
                   + (NR["index_csv"] if os.path.isabs(NR["index_csv"]) else os.path.join(ss.workdir, NR["index_csv"])))
    if NR.get("machines"):
        st.caption("Sections per combine: " + "; ".join(
            f"{m.get('machine')}: {m.get('sections')} x {float(m.get('section_mm') or 0) / 1000:.3f} m"
            for m in NR["machines"]))
    for w in NR.get("warnings") or []:
        st.warning(w, icon=":material/warning:")
    if NR.get("notes"):
        with st.expander(f"What the writer did ({len(NR['notes'])} notes)", icon=":material/notes:", type="compact"):
            for n in NR["notes"]:
                st.caption(str(n))


def native_block(t: str, C: dict):
    """Step 6, one clean harvest file: the clean data in the same raw format as imported (the monitor's own writer
    of its source), ISOXML TASKDATA as the fallback (the only option besides the shapefile for a point export), each
    option from engine/formats/native_write.py options(); an option that cannot be written is shown disabled with
    the reason. Writes run with the log, into native/<tag>/, and their result stays on the page."""
    D = ss.datasets.get(t)
    if not D or C.get("kind") == "a3" or not C.get("shp") or not os.path.exists(C["shp"]):
        return
    src = writer_source(D)
    try:
        opts = nw.options(src, isoxml_fallback=src is not None)
    except Exception as e:                               # a writer that cannot even list itself: said, never fatal
        st.warning(f"The formats of the monitor cannot be listed ({type(e).__name__}: {e}).", icon=":material/warning:")
        return
    key = file_key(t)
    native = [o for o in opts if o.get("native")]
    title = ("Same raw format as imported: " + native[0]["label"] if native else
             "Monitor format: ISOXML TASKDATA (this file is a point export, not raw monitor data)")
    NRs = native_results(t, C)
    how = [NATIVE_HOW[o["id"]] for o in opts if o.get("available") and NATIVE_HOW.get(o["id"])]
    with st.container(border=True, key=f"nw_box_{key}"):
        st.markdown(f"**Save the clean file as** · {html.escape(title)}",
                    help=(how[0] if how else "The clean readings in the raw format they were imported from, to read "
                                             "into SMS as monitor data.") + " More: How to read it into SMS, below.")
        st.caption(":orange[Not yet tested in SMS]", help=NATIVE_CAVEAT)
        fac, fac_txt = native_factors(C)
        with st.container(horizontal=True, vertical_alignment="bottom"):
            widths = st.checkbox("Write the clean swath widths (after Optimize Swath Widths)", value=True,
                                 key=f"nw_w_{key}",
                                 help="On: each kept reading carries the width (and distance) the cleaning left it, so "
                                      "its yield is the clean one. Off: the widths before Optimize Swath Widths, "
                                      "as the raw data logged them (an ISOXML file takes Wdth_Raw, the width the "
                                      "file was imported with: the manual swath when the import used one); the "
                                      "narrowed readings then read their lower yield.")
            # keyed by the cleaning it belongs to (the clean file's time and the factors): each new cleaning starts
            # from the default (on whenever step 3 applied something) instead of a state kept from an earlier one
            fkey = key_of(f"{mtime(C['shp'])}|{json.dumps(fac, sort_keys=True, default=str)}")
            apply = st.checkbox("Apply the factors of step 3 to the written grain", value=fac is not None,
                                key=f"nw_f_{key}_{fkey}", disabled=fac is None,
                                help=("The clean yields of this file contain " + fac_txt + ": on, the grain of each "
                                      "combine is multiplied so that the written file reads as the column to map. Off: "
                                      "the monitor's grain as logged.") if fac is not None else
                                     "Nothing was applied in step 3 (no combine factor, the grower's data not used to "
                                     "adjust): the monitor's grain is written.")
            new_ids = st.checkbox("New file ids", value=True, key=f"nw_id_{key}",
                                  help="New card folder names / file ids, so that SMS does not take the written data for "
                                       "the original it has archived. Off only to compare with the original byte for "
                                       "byte.")
        adv = {}
        fmts = {o["id"] for o in opts if o.get("available")}
        if fmts & {"cnh_cn1", nw.ISOXML, "jd_jdl"} and st.toggle("Advanced options of the writers",
                                                                  key=f"nw_adv_{key}"):
            with st.container(border=True):
                if "cnh_cn1" in fmts:
                    adv["cnh_cn1"] = {
                        "mode": st.radio("Case IH card: the removed readings", ["header_up", "drop"], horizontal=True,
                                         key=f"nw_cm_{key}", format_func={
                                             "header_up": "header up (their logging bit cleared, nothing deleted)",
                                             "drop": "taken out (record counter gaps: not proven in SMS)"}.get),
                        "totals": st.radio("Case IH card: the totals of the SMS Summary", ["points", "scaled", "original"],
                                           horizontal=True, key=f"nw_ct_{key}", format_func={
                                               "points": "the kept readings (the Summary = the clean points)",
                                               "scaled": "the display's totals in proportion",
                                               "original": "the display's totals as they are"}.get)}
                if nw.ISOXML in fmts:
                    layout = st.radio("ISOXML: time logs", ["one", "gaps", "always"], horizontal=True,
                                      key=f"nw_li_{key}", format_func={
                                          "one": "one per combine (each reading's width carries its area)",
                                          "gaps": "several per combine, lead-in records where a reading's step is "
                                                  "not its distance (0.4.5)",
                                          "always": "several per combine, a lead-in record before every reading"}.get,
                                      help="One time log per combine: every reading at its own time, one after the "
                                           "other as a monitor logs them; SMS measures a reading's distance from the "
                                           "previous position, so its width is set to give the clean area (the "
                                           "widths SMS shows differ from the clean file's, the areas and yields do "
                                           "not). Several time logs keep every width and distance, but SMS puts the "
                                           "logs of a combine in one dataset whose map links points two readings "
                                           "apart (its map statistics then show far more area than the clean file). "
                                           "Readings closer than 0.9 s to the previous one (sub-second logging) are "
                                           "written 0.9 s after it, a few tenths of a second late; a combine whose "
                                           "readings one log would write more than 1.8 s late is written in several "
                                           "time logs even with 'one' (where that is less late), and a warning says "
                                           "so.")
                    adv[nw.ISOXML] = {
                        "time_logs": "one" if layout == "one" else "several",
                        "lead_in": "gaps" if layout == "one" else layout,
                        "max_sections": int(st.radio(
                            "ISOXML: sections per header (most)", [224, 160, 112, 64], horizontal=True,
                            key=f"nw_ms_{key}", format_func={
                                224: "224 (the default)",
                                160: "160",
                                112: "112 (every section's offsets logged as in the sets SMS read)",
                                64: "64 (as many as the sets SMS has read)"}.get,
                            help="One time log per combine takes the fewest sections (64, 112, 160 or 224, up to "
                                 "this) whose width is 1.50 % or less of the width 99 % of the readings need; SMS "
                                 "has read sets of up to 64 sections. Fewer sections cost per-reading area on 1-Hz "
                                 "data: one section is then a larger part of every reading's area, so more readings "
                                 "are more than 1 % off their clean area and the combine's area is brought back on "
                                 "fewer readings (the totals stay the clean file's). The notes of a write with more "
                                 "than 64 give the cost of 112 and 64 for every combine: choose fewer only if SMS "
                                 "reads the widths of the set wrong. Several time logs use at most 64."))}
                if "jd_jdl" in fmts:
                    adv["jd_jdl"] = {"drop_logs": st.checkbox(
                        "Gen4: leave out the logs with no kept reading", value=False, key=f"nw_dl_{key}",
                        help="OCED re-reads the card with another local projection origin: distances and per-area "
                             "values then differ very slightly from the full card (the notes of the write say how "
                             "much).")}
        ref = ss.get(f"nw_ref_{key}")
        with st.container(horizontal=True):
            clicks = {}
            for o in opts:
                lab = ("Write the " + o["label"] if o.get("native") else
                       f"Write {o['label']} (experimental)")
                clicks[o["id"]] = st.button(lab, key=f"nw_go_{o['id']}_{key}", disabled=not o.get("available"),
                                            type="primary" if (o.get("native") and o.get("available")) else "secondary",
                                            icon=":material/save:")
        native_ok = any(o.get("native") and o.get("available") for o in opts)
        avail = [o for o in opts if o.get("available")]
        named = False                                    # a line names the SMS settings of a writer
        timing_only = False                              # a line says only that the grain timing differs
        for o in avail:                                  # how SMS reads it with the clean file's yields
            RD = native_read_settings(t, C, o["id"])
            if RD:
                st.caption((f"{o['label']}: " if len(avail) > 1 else "") + RD["text"])
                named = named or "read it into SMS with" in RD["text"]
                timing_only = timing_only or (bool(RD.get("timing")) and "read it into SMS with" not in RD["text"])
        for o in opts:
            if not o.get("available") and o.get("reason"):
                # why it cannot be written, in sight (its button above is disabled)
                st.caption(f"{o['label']}: not available - {o['reason']}.")
        go = next((fid for fid, c in clicks.items() if c), None)
        shift = False
        if ref and ref.get("fid") and not go:
            st.warning(ref["msg"], icon=":material/warning:")
            if st.button(f"Write anyway: {ref['n']:,} kept readings of {ref['k']} log(s) are placed {ref['x']:.3f} m "
                         "sideways (the strip they cover, their width, area, grain and moisture are unchanged)",
                         key=f"nw_shift_{key}", icon=":material/warning:"):
                go, shift = ref["fid"], True
        if go:
            ss.pop(f"nw_ref_{key}", None)
            o = next(x for x in opts if x["id"] == go)
            run_opts = {"widths": bool(widths), "apply": bool(apply), "new_ids": bool(new_ids),
                        "advanced": {**adv.get(go, {}), **({"allow_reference_shift": True} if shift else {})}}
            with st.status(f"Writing the {o['label']} and checking it (seconds; a few minutes for a large set of Gen4 "
                           "logs) ...", expanded=True) as status:
                state = {"exc": None}
                lg = guarded_log(status.text, state)
                try:
                    rec = write_native(t, C, go, run_opts, log=lg)
                    status.update(label=f"{o['label']}: {int(rec.get('n_kept') or 0):,} readings written"
                                        + ("" if (rec.get("check") or {}).get("ok") is not False else
                                           " - the check found differences"),
                                  state="complete" if (rec.get("check") or {}).get("ok") is not False else "error",
                                  expanded=False)
                except ValueError as e:
                    logs = getattr(e, "logs", None)
                    if logs and type(e).__name__ == "JdlReferenceError":
                        # the writer names its option; on this page it is the 'Write anyway' button below
                        msg = re.sub(r"Write it anyway with allow_reference_shift=True",
                                     "Use the 'Write anyway' button below to write them", str(e))
                        ss[f"nw_ref_{key}"] = {"fid": go, "msg": msg,
                                               "n": int(sum(int(x.get("kept_readings") or 0) for x in logs)),
                                               "k": len(logs), "x": float(max(abs(float(x.get("move_m") or 0))
                                                                              for x in logs))}
                        status.update(label=f"{o['label']}: not written (see below)", state="error", expanded=False)
                    else:
                        status.update(label=f"{o['label']}: not written", state="error", expanded=False)
                        st.error(str(e), icon=":material/error:")
                except Exception as e:                   # shown, never swallowed
                    status.update(label=f"{o['label']}: the write failed", state="error", expanded=False)
                    st.exception(e)
            if state.get("exc") is not None:             # the page asked for a new run while writing: now
                raise state["exc"]
            if ss.get(f"nw_ref_{key}"):
                st.rerun()
            NRs = native_results(t, C)
        with st.expander("How to read it into SMS", type="compact"):
            for o in opts:                                   # what each format that can be written holds
                if o.get("available") and o.get("reason"):
                    st.caption(f"{o['label']}: {o['reason']}.")
            st.caption(" ".join(how + [NATIVE_SETTINGS_NAMED if named else
                                       NATIVE_SETTINGS_TIMING if timing_only else NATIVE_SETTINGS]))
        for fid in [o["id"] for o in opts] + [f for f in NRs if f not in {o["id"] for o in opts}]:
            if fid in NRs:
                st.divider()
                _native_result_view(t, fid, NRs[fid], key)


# ------------------------------------------------------------------------------------------------ steps 1 and 2: views
# Step 2 shows every reading of a file (all_view, Map 1) and the import in use (Map 2): its default import
# (default_view: what SMS's import gives it, its Processing Settings untouched) or, once own values are applied in step
# 1's import settings, that import (active_view), with the settings changed from the default.
_DEFAULTS_FAMILY = {"jd_gs3_rcd": "gs3", "jd_jdl": "jdl", "isoxml": "isoxml", "cnh_cn1": "cnh",
                    si.POINT_EXPORT: "point", si.OPS_CENTER: "point", "adapt_adm": "point"}
_DEFAULTS_TAIL = "no expand, manual swath or moisture, no delays."


def sms_defaults_text(family: str | None = None) -> str:
    """What SMS's import gives a source with its Processing Settings untouched (each file's default import, step 2).
    family: one source ('gs3', 'jdl', 'isoxml', 'cnh', 'point', or a format id such as jd_gs3_rcd or point_export):
    one sentence; None: every source, with SMS's product tables (the sidebar)."""
    f = _DEFAULTS_FAMILY.get(str(family), family)
    one = {"gs3": "GreenStar 3 card: the card crop's weight and dry moisture, 5.000-10,000.00 bu/ac, " + _DEFAULTS_TAIL,
           "jdl": "Gen4 logs: SMS's weight and dry moisture for the file's crop, 5.000-10,000.00 bu/ac, "
                  + _DEFAULTS_TAIL,
           "isoxml": "ISOXML task data: SMS's weight and dry moisture for the task's crop, 5.000-10,000.00 bu/ac, "
                     + _DEFAULTS_TAIL,
           "cnh": "Case IH / New Holland card: SMS's product table by the crop name (weight, dry moisture, limits), "
                  + _DEFAULTS_TAIL,
           "point": "Point export: SMS's generic import, every reading kept (min 0, no max), the product table's "
                    "weight and dry moisture, " + _DEFAULTS_TAIL}
    if f is not None:
        return one.get(f, "")
    prod_txt = "; ".join(f"{p} {v[0]:g} lb/bu, {v[1]:g} %, {v[2]:g}-{v[3]:,.0f}" for p, v in si.SMS_PRODUCTS.items()
                         if p != "Barley - Spring")
    jd_txt = "; ".join(f"{k} {v[1]:g} lb/bu, {v[2]:g} %" for k, v in common.JD_SMS_CROPS.items())
    iso_txt = "; ".join(f"{k} {v[0]:g} lb/bu, {v[1]:g} %" for k, v in iso_crops().items())
    return "\n\n".join([
        "**GreenStar 3 cards:** the weight to volume and dry moisture of the card's own crop definition; min 5.000 "
        "and max 10,000.00 bu/ac.",
        f"**Gen4 .jdl logs:** what SMS gives the file's crop ({jd_txt}; another crop: SMS's product table), not the "
        "values the file states; min 5.000 and max 10,000.00 bu/ac (set the max in step 1 if SMS holds another for "
        "the product).",
        f"**ISOXML task data:** what SMS gives the task's crop ({iso_txt}; another crop OCED knows: SMS's product "
        "table), not the density and reference moisture of the log; a crop code OCED does not know: the log's own "
        "density and reference moisture ('from the file', with a warning to check the product); no crop and no "
        "density: 56 lb/bu, 13 %, SMS's values for a dataset without a product. Min 5.000 and max 10,000.00 bu/ac.",
        f"**Case IH / New Holland cards:** SMS's product table by the crop name ({prod_txt} bu/ac; another crop: the "
        "crop table, 5-300); a unit whose crop has no weight on the card: 56 lb/bu, 13 %, with a warning (choose the "
        "product in step 1).",
        "**Point exports** (a shapefile, a KML / KMZ, an Operations Center or SMS export): as SMS's generic import of "
        "a point file holds them, every reading kept (min 0, no max), with the weight to volume and dry moisture of "
        "SMS's product table by the crop name; a crop OCED cannot name keeps the file's own yields. Readings logged "
        "with a swath width of 0 stay in the import and are removed by S2 of the cleaning.",
        "**ADAPT exports** (a data manager's adm/ folder): the readings of each session as the export gives them, "
        "imported as SMS's generic import of a point file (min 0, no max, the product table's weight to volume and "
        "dry moisture by the crop of the export's product); how SMS itself reads such an export was not compared.",
        "**Everywhere:** expand dry moisture off, no manual swath or moisture, delays and flow shift 0. Step 1 "
        "changes any of them per file and says where every value came from."])


SWITCH_HELP = "On: as SMS imports it (Map 2 of step 2). Off: your own values, then Apply. "
# decoding options of step 1 (Extract) that are not SMS's ((decoder keyword, value, how the badge line names it))
NON_SMS_DECODING = (("calibration", "latest", "crop's latest calibration"), ("time_basis", "period",
                                                                              "one logging period"),
                    ("alignment", "shift", "fixed time shift"), ("points", "ops_center", "one point per flow sample"),
                    ("time_logs", "joined", "joined time logs"))


def decoding_not_sms(source: dict | None, report: dict | None = None) -> list:
    """The decoding options of a raw file that are not SMS's (Decoding options, step 1): ['crop's latest
    calibration', ...]; [] for SMS's choices or a point export."""
    kw = None
    for x in (source, report):
        if isinstance(x, dict) and isinstance(x.get("decoder_kwargs"), dict):
            kw = x["decoder_kwargs"]
            break
    return [txt for k, v, txt in NON_SMS_DECODING if kw and str(kw.get(k)) == v]


def import_values_text(RS: dict) -> str:
    """'wheat · 60.00 lb/bu · 13.50 % · 5.00-300.00 bu/ac': the product, weight to volume, dry moisture and yield
    volume limits of a resolved import, two decimals (the min. yield volume with more when two would hide it,
    _min_num; 0.4.4, as the settings in use under it)."""
    parts = [str(RS.get("product") or "product not known")]
    if RS.get("test_weight_lb_bu"):
        parts.append(f"{float(RS['test_weight_lb_bu']):,.2f} lb/bu")
    if RS.get("dry_moisture_pct") is not None:
        parts.append(f"{float(RS['dry_moisture_pct']):.2f} %")
    mn, mx = RS.get("min_yield"), RS.get("max_yield")
    mn = None if mn in (None, si.AUTO) else float(mn)
    mx = None if mx is None else float(mx)
    parts.append(f"{_min_num(mn)}-{mx:,.2f} bu/ac" if mn is not None and mx is not None else
                 f"min {_min_num(mn)} bu/ac, no maximum" if mn is not None else
                 f"no minimum, max {mx:,.2f} bu/ac" if mx is not None else "no minimum or maximum")
    return " · ".join(parts)


class MapTitles:
    """The titles of the maps of one tab (0.4.3): title(text) is called right before a map that is drawn (never for a
    map that is not), in a placeholder of its own; the numbers follow the titles really drawn: the title alone while
    the tab has one map, 'Map 1', 'Map 2' ... in their order once it has more than one (the titles drawn before are
    drawn again with their number)."""

    def __init__(self):
        self.items = []

    @property
    def n(self) -> int:
        return len(self.items)

    def title(self, text: str, help: str | None = None):
        self.items.append((st.empty(), text, help))
        numbered = len(self.items) > 1
        for i, (ph, t, h) in enumerate(self.items):
            if numbered or i == len(self.items) - 1:
                with ph:
                    map_title(i + 1 if numbered else None, t, help=h)


def map_title(num: int | None, title: str, help: str | None = None):
    """The title of a map (brand.map_title_html): 'Map <num>' in navy and what the map is, in a tab with more than one
    map; num None: the title alone (a tab with one map). help: its (?) text."""
    st.markdown(brand.map_title_html(num, title), unsafe_allow_html=True, help=help)


def seq_title(num: int, title: str, note: str = "", help: str | None = None):
    """A numbered input of step 1 (brand.seq_title_html): 1 Yield data, 2 Field boundary, 3 Management zone map,
    4 Plot boundary."""
    st.markdown(brand.seq_title_html(num, title, note), unsafe_allow_html=True, help=help or None)


def badge_line(kind: str, text: str, help: str | None = None):
    """One line with the badge of an import before it (brand.import_badge) and its "?"."""
    st.markdown(f"{brand.import_badge(kind)} {html.escape(str(text))}", unsafe_allow_html=True, help=help or None)


def active_view(D: dict) -> dict:
    """The import in use of a file (step 1's import settings; steps 2, 3 and 6 read it), in the form of default_view."""
    out = {k: D.get(k) for k in ("shp", "n", "sms_import", "report", "op", "yield", "area_ac", "zip", "source", "kind",
                                 "label", "import_min")}
    out.update({"error": None, "older": None, "is_default": False})
    return out


def step1_badge(V: dict, D: dict, tag: str | None = None) -> tuple:
    """(kind, text, help) of step 2's import line for the view V of the file D (tag: its name, for the reason a build
    of its default import failed in this session)."""
    IM = V.get("sms_import") or {}
    if not V.get("yield", True):
        return ("as_is", "not a yield file", "SMS imports harvest data with Processing Settings; a planter or "
                "sprayer file is used as written.")
    if V.get("error"):
        return "failed", "the readings as the file gives them", f"{V['error']}. Step 1 can try the import again."
    if basis_pending(D):
        # a file of an earlier version whose data's crop could not be read yet: its import as saved, nothing told
        txt = (import_values_text(IM["resolved"]) if isinstance(IM.get("resolved"), dict) else
               "the export as written")
        return ("older", txt, "Imported by an earlier version of OCED, kept as it is: "
                + basis_pending_note_of(D) + ".")
    # the import in use stands in for SMS's default: why (the build failed in this session, or its readings are gone)
    why_f = default_failed_reason(tag) if tag else None
    gone = ("The import in use: SMS's default import of this file could not be made "
            f"({why_f}); an action in step 1's import settings or opening the work again tries it again." if why_f else
            "The import in use: SMS's default import of this file cannot be made again, its readings are no "
            "longer on disk.")
    if not isinstance(IM.get("resolved"), dict):
        if V.get("is_default") or import_basis(D) is None:
            return "older", "no record of the import", "Open the data again for SMS's default import."
        if D.get("kind") == "raw":
            return "as_logged", "the monitor's own weight and moisture", gone
        return "as_is", "the export as written", gone
    txt = import_values_text(IM["resolved"])
    if not V.get("is_default") and import_mode(D) == "custom":
        return "custom", txt, gone
    if V.get("older_decode"):
        # named by the decode its yields come from (the product the readings carry), not 'product not known'
        return "older", older_decode_text(V, IM["resolved"]), older_decode_help(D, V)
    if V.get("older"):
        return ("older", txt, f"Imported by an older OCED rule: {'; '.join(V['older'])}. Step 1 imports it with "
                "today's rule.")
    hlp = ("Imported as Ag Leader SMS imports this kind of file, its Processing Settings untouched. Step 1 can change "
           "them. The record is under Import details.")
    dec = decoding_not_sms(V.get("source"), V.get("report"))
    if dec:
        txt += " · decoded with: " + ", ".join(dec)
        hlp += " This decoding option is not SMS's: Decoding options, step 1."
    return "default", txt, hlp


def located_in(df: pd.DataFrame) -> int:
    """The readings of a point table with a plausible position (finite lon and lat)."""
    if not len(df):
        return 0
    return int((np.isfinite(pd.to_numeric(df["lon"], errors="coerce"))
                & np.isfinite(pd.to_numeric(df["lat"], errors="coerce"))).sum())


def view_numbers(V: dict) -> dict:
    """The numbers of the strip of a view: {df, det, op, n, located, area, mean, avg, ycol}."""
    shp = V.get("shp")
    df = read_points(shp, mtime(shp))
    det = yc.detect_columns([c for c in df.columns if c not in ("lon", "lat")])
    out = {"df": df, "det": det, "n": len(df), "op": operation_of(shp, mtime(shp)), "ycol": det.get("yield"),
           "mean": None, "avg": None}
    out["located"] = located_in(df)
    a0 = area_of(df)
    out["area"] = float(a0[np.isfinite(a0) & (a0 > 0)].sum()) if a0 is not None else 0.0
    if V.get("yield", True) and det.get("yield"):
        yv = pd.to_numeric(df[det["yield"]], errors="coerce")
        if yv.notna().any():
            out["mean"] = float(yv.mean())
            out["avg"] = avg_of(df, det["yield"])
    return out


def _import_record_view(V: dict) -> dict:
    """The import record of a view ({} without one; a work saved with the first import: its minimum only)."""
    IM = V.get("sms_import") or {}
    if not IM and V.get("import_min"):
        o = V["import_min"]
        IM = {"left_out": ({"below the min. yield volume": int(o.get("left_out") or 0)} if o.get("left_out") else {}),
              "n_all": o.get("n_all"), "settings": f"min. yield volume {float(o.get('min_yield') or 0):g} bu/ac"}
    return IM


def readings_help(V: dict, n: int) -> str:
    """The "?" of the Readings card (the rest of the record is under Import details)."""
    IM = _import_record_view(V)
    if not IM:
        return ("SMS's import of this file failed: the readings as the file gives them." if V.get("error") else
                "Not imported as SMS: the readings as the file gives them.")
    lo = IM.get("left_out") or {}
    h = (f"{n:,} of {int(IM.get('n_all') or n):,} readings; "
         + ("left out: " + ", ".join(f"{k} {int(v):,}" for k, v in lo.items()) if lo else "none left out")
         + (f"; recomputed: {', '.join(IM['changed'])}" if IM.get("changed") else "") + ".")
    notes = " ".join(str(x) for x in (IM.get("notes") or []))
    if notes and len(h) + len(notes) < 300:
        return h + " " + notes
    return h + " The rest is under Import details."


def data_strip(V: dict, key: str, compare: dict | None = None, map_key: str | None = None,
               compare_word: str = "vs SMS default") -> dict:
    """The strip of cards of a view (SMS's default: every card; the import in use, compare = the default's view:
    readings, area, mean and average, each with its difference to the default; the total bushels of a harvest). map_key: the explorer of the map
    under the strip; with another attribute chosen there, the mean, average (and total, for a yield) of that
    attribute instead of the yield's. compare_word: the words of each difference (step 2's Map 2: 'vs Map 1').
    Returns view_numbers(V)."""
    N = view_numbers(V)
    df, det, OPX = N["df"], N["det"], N["op"]
    pick = chosen_attr(map_key, df)
    if pick and pick == (det.get("yield") if V.get("yield", True) else (OPX["rates"][0] if OPX["rates"] else None)):
        pick = None                                      # the default attribute: the cards below
    IM = _import_record_view(V)
    harvest = bool(V.get("yield", True))
    card_sum = bool((V.get("report") or {}).get("sms_summary"))
    avg_label = "Average dry yield of the readings" if card_sum else "Average dry yield (SMS)"
    avg_help = ("The area-weighted average of the readings (each reading's yield x its area, added up, divided by "
                "the area). SMS's Summary of a Case IH card is the display's own totals: the SMS Summary line."
                if card_sum else "As the SMS summary: the area-weighted average, the total divided by the area.")
    if compare is not None:
        C = view_numbers(compare)
        cw = compare_word

        def d(a, b, fmt, unit=""):
            if a is None or b is None:
                return None
            x = a - b
            return ("0" if abs(x) < 0.005 else f"{x:+,{fmt}}") + (f" {unit}" if unit else "")
        cards = [{"label": "Readings", "value": f"{N['n']:,}", "delta": d(N["n"], C["n"], "d"),
                  "delta_description": cw, "help": readings_help(V, N["n"])},
                 {"label": "Area harvested", "value": f"{N['area']:,.2f} ac", "delta": d(N["area"], C["area"], ".2f",
                                                                                         "ac"),
                  "delta_description": cw, "help": "The strips the readings swept (distance x width), "
                                                            "added up."} if N["area"] > 0 else None]
        if pick:
            cards = [c for c in cards if c] + attr_cards(df, pick, base=C["df"], base_word=cw)
            card_row(cards, key)
            return N
        if N["mean"] is not None:
            cards.append({"label": "Mean dry yield", "value": f"{N['mean']:,.2f} bu/ac",
                          "delta": d(N["mean"], C["mean"], ".2f", "bu/ac"), "delta_description": cw,
                          "help": "The plain mean of the readings (as SMS Edit Legend)."})
        if N["avg"] is not None:
            cards.append({"label": avg_label, "value": f"{N['avg']:,.2f} bu/ac",
                          "delta": d(N["avg"], C["avg"], ".2f", "bu/ac"), "delta_description": cw,
                          "help": avg_help})
        if harvest and det.get("yield"):
            t, t1 = total_bu_of(df, det["yield"]), total_bu_of(C["df"], (C["det"] or {}).get("yield"))
            if t is not None:
                cards.append({"label": total_label(df, det["yield"]), "value": f"{t:,.2f} bu",
                              "delta": d(t, t1, ".2f", "bu"), "delta_description": cw,
                              "help": f"The total of {det['yield']}"
                                      + (f" ({yield_sources(V, df.columns)[det['yield']]})"
                                         if det["yield"] in yield_sources(V, df.columns) else "")
                                      + ": sum of (yield x distance x width) over the readings (the average x the "
                                        "area)."})
        card_row(cards, key)
        return N
    op_lab = a3.OPERATION_LABEL.get(V.get("op") or "harvest", "Point data")
    n_left = sum(int(v) for v in (IM.get("left_out") or {}).values())
    cards = [{"label": "Operation", "value": op_lab.split(" (")[0], "help": op_lab},
             {"label": "Readings", "value": f"{N['n']:,}", "delta": f"{n_left:,} left out at import" if n_left else None,
              "help": readings_help(V, N["n"])}]
    if N["area"] > 0:
        cards.append({"label": "Area harvested" if harvest else "Area covered", "value": f"{N['area']:,.2f} ac",
                      "help": "The strips the readings swept (distance x width), added up."
                              + (f" Every decoded reading, before the import as SMS: {float(V['area_ac']):,.2f} ac."
                                 if V.get("area_ac") and abs(float(V["area_ac"]) - N["area"]) > 0.005 else "")})
    if pick:
        cards += attr_cards(df, pick)
    elif harvest:
        if N["mean"] is not None:
            cards.append({"label": "Mean dry yield", "value": f"{N['mean']:,.2f} bu/ac",
                          "help": "The plain mean of the readings (as SMS Edit Legend)."})
        if N["avg"] is not None:
            cards.append({"label": avg_label, "value": f"{N['avg']:,.2f} bu/ac", "help": avg_help})
        t = total_bu_of(df, det.get("yield"))
        if t is not None:
            cards.append({"label": total_label(df, det["yield"]), "value": f"{t:,.2f} bu",
                          "help": f"The total of {det['yield']}"
                                  + (f" ({yield_sources(V, df.columns)[det['yield']]})"
                                     if det["yield"] in yield_sources(V, df.columns) else "")
                                  + ": sum of (yield x distance x width) over the readings (the average x the area)."})
    elif OPX["rates"]:
        r0 = OPX["rates"][0]
        rv = pd.to_numeric(df[r0], errors="coerce")
        u0 = OPX["units"].get(r0, "")
        if rv.notna().any():
            cards.append({"label": "Mean applied rate", "value": f"{rv.mean():,.2f} {u0}".strip(),
                          "help": f"{r0}, every reading: the plain mean (as SMS Edit Legend)."})
            ra = avg_of(df, r0) if per_area(u0) else None
            if ra is not None:
                cards.append({"label": "Average applied rate (SMS)", "value": f"{ra:,.2f} {u0}".strip(),
                              "help": "As the SMS summary: area-weighted, the total divided by the area."})
    tcol = det.get("time")
    tt = pd.to_datetime(df[tcol], errors="coerce") if tcol else None
    if tt is not None and tt.notna().any():
        cards.append({"label": "Date", "value": f"{tt.min():%d %b %Y}" + (
            f" – {tt.max():%d %b}" if tt.max().date() != tt.min().date() else ""),
            "help": "The first and the last reading."})
    mcol = det.get("machine")
    if mcol:
        cards.append({"label": "Machines", "value": f"{df[mcol].astype(str).replace('', np.nan).nunique():,}",
                      "help": f"The machines the readings name ({mcol})."})
    card_row(cards, key)
    return N


def sms_summary_line(rep: dict | None, IM: dict | None):
    """A Case IH card: the display's own totals (its SMS Summary) in one line, the rest in its "?"."""
    SS_T, _, SS_how = sms_summary_view(rep, IM)
    if not SS_T.get("area_ac"):
        return
    parts = [f"{SS_T['area_ac']:,.2f} ac"]
    if SS_T.get("bu_ac") is not None:
        parts += [f"{SS_T['dry_bu']:,.2f} bu dry", f"{SS_T['bu_ac']:,.2f} bu/ac"]
    elif SS_T.get("wet_lb") is not None:
        parts.append(f"{SS_T['wet_lb']:,.2f} lb wet")
    more = [x for x in (f"{SS_T['wet_lb']:,.2f} lb wet" if SS_T.get("wet_lb") is not None and
                        SS_T.get("bu_ac") is not None else "",
                        f"moisture {SS_T['moisture_pct']:.2f} %" if SS_T.get("moisture_pct") is not None else "") if x]
    st.caption("SMS Summary (the display's totals): " + " · ".join(parts),
               help="The display's own totals on the card, not the sum of the readings"
                    + (f" ({', '.join(more)})" if more else "") + f"; {SS_how}. Each dataset under What the decoder "
                    "reported.")


def import_details_box(V: dict):
    """Step 2's 'Import details': the record of the import (readings in and left out, what was recomputed, the
    settings and where each value came from, the notes) and how a point export is imported."""
    IM = _import_record_view(V)
    with st.expander("Import details", type="compact"):
        if V.get("error"):
            st.caption(f"SMS's import of this file failed ({V['error']}): its readings are shown as the file gives "
                       "them. Step 1 can try the import again.")
        if IM:
            lo = IM.get("left_out") or {}
            st.markdown(f"**{int(IM.get('n_in') or V.get('n') or 0):,} of {int(IM.get('n_all') or 0):,} readings "
                        "imported**" + ("; left out: " + ", ".join(f"{k} {int(v):,}" for k, v in lo.items()) if lo
                                        else "; none left out"))
            st.caption((f"Recomputed: {', '.join(IM['changed'])} (the dry yield computed again from the wet mass)."
                        if IM.get("changed") else
                        "Imported with no column recomputed: its product is not known, so the file's own yields are "
                        "used (choosing the product in step 1 converts them)." if own_point_yields(IM) else
                        "No column recomputed.")
                       + (f" Settings: {IM['settings']}." if IM.get("settings") else ""))
            if IM.get("sources"):
                st.caption("Where the values came from: " + sources_line(IM) + ".")
            for w_ in IM.get("warnings") or []:          # the file's units (sms_import.unit_checks)
                st.warning(str(w_), icon=":material/warning:")
            for n_ in IM.get("notes") or []:
                st.caption(str(n_))
            if V.get("is_all"):
                st.caption("Read for Map 1 only, to view every reading: the cleaning starts from the import of Map 2.")
            elif V.get("kind") == "export":
                st.caption(("Imported as SMS's generic import of a point file holds it: every reading kept, unless a "
                            "yield volume limit is set in step 1." if IM.get("family") == "point" else
                            "Imported as SMS imports it.") + " Its attributes are the vendor's columns.")
        elif not V.get("error"):
            st.caption("A point export is used as it is: its attributes are the vendor's columns."
                       + ("" if V.get("yield", True) else " Not a yield file: it is cleaned with the 3-sigma of the "
                          "attributes you choose (the applied rate, the speed ...).") if V.get("kind") == "export" else
                       "Not imported as SMS: the data as it is.")


def decoder_report_box(V: dict, D: dict):
    """Step 2's 'What the decoder reported' (raw data): units, points, machines, the SMS Summary of each dataset,
    what was not exported as readings, the alignment, the section layouts and the decoder's warnings."""
    rep = V.get("report")
    if not rep:
        return
    _, SS_D, SS_how = sms_summary_view(rep, V.get("sms_import"))
    oc = D.get("one_crop")
    if isinstance(oc, dict) and oc.get("lines"):           # tasks read under another crop than they were logged with
        st.caption(":orange[" + str(oc["lines"][0]).replace("[", "(").replace("]", ")") + "]",
                   help="Chosen in step 1 ('Read the selected tasks as one crop'). " + " ".join(oc["lines"][1:]))
    with st.expander("What the decoder reported", type="compact"):
        st.caption("Units: " + "; ".join(D.get("units") or []))
        if rep.get("points"):
            st.caption("Points: " + {"sms": "as SMS Advanced reads the .jdl",
                                     "ops_center": "one per flow sample, as Operations Center"}.get(
                str(rep["points"]), str(rep["points"])) + ".")
        if rep.get("machines"):
            st.dataframe(pd.DataFrame(rep["machines"]), hide_index=True)
        if SS_D is not None:
            st.caption("SMS Summary of each dataset: " + str(rep["sms_summary"].get("what") or "")
                       + f" Dry volume and yield {SS_how}.")
            st.dataframe(SS_D, hide_index=True,
                         column_config={c: st.column_config.NumberColumn(
                             "readings decoded (before the import's min / max)", format="%d")
                             for c in ("decoded_readings", "readings")})
            st.caption("The SMS GPS count is the readings left after the import (the Readings card).")
        if rep.get("pre_step"):
            st.dataframe(pd.DataFrame([{"not exported as readings": PRE_STEP_LABEL.get(str(k), str(k)),
                                        "records": v} for k, v in rep["pre_step"].items()]), hide_index=True)
        if rep.get("sessions_left_out"):
            st.caption(f"{int(rep['sessions_left_out']):,} GreenStar 3 session(s) found twice in the input were read "
                       "once (the copies left out).")
        al = rep.get("alignment")
        if isinstance(al, dict) and al:
            st.caption("Grain and moisture of the readings (" + str(al.get("method") or "") + "): "
                       + ", ".join(f"{k.replace('_', ' ')} {v:,.0f}" if isinstance(v, (int, float)) else
                                   f"{k.replace('_', ' ')} {v}" for k, v in al.items() if k != "method") + ".")
        for i, dd in enumerate(rep.get("details") or []):
            lays = (dd or {}).get("layouts") if isinstance(dd, dict) else None
            if isinstance(lays, list) and len(lays) > 1:
                st.caption(f"{dd.get('unit') or dd.get('machine') or f'Unit {i + 1}'}: {len(lays)} section layouts "
                           "in its logs (each reading takes the layout of its own log file)")
                st.dataframe(pd.DataFrame(lays), hide_index=True)
        for w in rep.get("warnings") or []:
            st.warning(w, icon=":material/warning:")


def extracted_units(root: str) -> dict:
    """{unit id: tag} of the raw files of this work extracted from the input at root (step 1 marks them)."""
    r = os.path.normcase(os.path.abspath(str(root)))
    out = {}
    for t, D in (ss.datasets or {}).items():
        if D.get("kind") != "raw":
            continue
        ir = ew.input_root(D, ss.workdir)
        if not ir or os.path.normcase(os.path.abspath(ir)) != r:
            continue
        for u in (D.get("source") or {}).get("unit_ids") or []:
            out[str(u)] = t
    return out


def _pick_file():
    """The File picker above the steps: that file in steps 1 to 6."""
    ss.active = ss.get("active_pick")


def _keep_settings(TKi: str, TKm: str | None = None):
    """'Keep my settings' (or the dialog closed): the switch of step 1 off, the file unchanged, the dialog closed."""
    ss[f"fi_def_{TKi}"] = False
    if TKm:
        ss.pop(f"fi_ask_{TKm}", None)


def _switch_changed(tag: str, TKm: str, TKi: str):
    """The switch of step 1 turned on over a file with own settings and a cleaning: the switch stays off (the data on
    screen is still the file's own import) and the dialog asks first."""
    D = ss.datasets.get(tag) or {}
    if ss.get(f"fi_def_{TKi}") and import_mode(D) != "default" and has_cleaning(tag):
        ss[f"fi_def_{TKi}"] = False
        ss[f"fi_ask_{TKm}"] = True


def _back_go(tag: str, TKm: str):
    """'Back to SMS's default' in the dialog of step 1 (a callback: a pointer swap and deletes)."""
    ss.pop(f"fi_ask_{TKm}", None)
    w = []
    try:
        ss[f"fi_msg_{TKm}"] = back_to_default(tag, warns=w)
    except ValueError as e:
        ss[f"fi_err_{TKm}"] = str(e)
    if w:
        ss[f"fi_warn_{TKm}"] = w


def _ask_back_to_default(tag: str, TKm: str, TKi: str):
    """The switch turned back on over a file with a cleaning: ask first (the cleaning is set aside)."""
    @st.dialog("Back to SMS's default?", on_dismiss=functools.partial(_keep_settings, TKi, TKm))
    def ask():
        st.markdown(f"The cleaning of {html.escape(tag)} is set aside (moved to superseded/) and the file goes back to "
                    "SMS's default.")
        with st.container(horizontal=True):
            if st.button("Back to SMS's default", key=f"fi_backgo_{TKm}", type="primary", icon=":material/undo:",
                         on_click=_back_go, args=(tag, TKm)):
                st.rerun()
            if st.button("Keep my settings", key=f"fi_backno_{TKm}", on_click=_keep_settings, args=(TKi, TKm)):
                st.rerun()
    ask()


def _start(key: str, v) -> dict:
    """A field of step 1's import settings that may be empty: its starting value goes into the session state on its first draw (the
    product callback sets the weight, moisture and limits there too), and the widget's own default is always None,
    so that a field the user empties stays empty (the browser commits the widget's default for an emptied field; a
    default of None also keeps Streamlit from warning about a value set both ways)."""
    if key not in ss:
        ss[key] = v
    return {"value": None}


HOW_LABEL = {"sms": "As SMS", "none": "None: the file as it is", "none_raw": "None: as the monitor logged it"}
IMPORT_FIELDS = ("prod", "tw", "dm", "exp", "ums", "msw", "umm", "mm", "min", "max", "sd", "ed", "fs")   # fi_<x>_


def step3_min() -> float:
    """Step 3's own S0 minimum (bu/ac; the files not imported as SMS take it): the value on screen, else the one kept
    for the runs that do not draw it, else the saved settings' or SMS's."""
    P0 = ss.get("smsset") or {}
    m0 = P0.get("min_yield", sms.DEFAULTS["min_yield"])
    m = ss.get("min_yield", ss.get("min_yield_v", 0.0 if m0 is None else m0))
    return 0.0 if m is None else float(m)


def none_text(is_raw: bool) -> str:
    """The line of step 1's 'None' (the S0 minimum of an export as step 3 holds it now)."""
    if is_raw:
        return "The monitor's own weight and moisture and its dry-yield convention: the file is decoded again."
    m = step3_min()
    return ("The export as written: nothing left out or recomputed. Step 3's S0 minimum then applies (now "
            + ("none" if m <= 0 else f"{m:,.2f} bu/ac") + "; set in step 3).")


def _located_count(shp: str | None) -> int:
    """The readings of a file with a plausible position (0 when it is not there)."""
    if not shp or not os.path.exists(str(shp)):
        return 0
    return located_in(read_points(shp, mtime(shp)))


def import_panel(tag: str, D: dict, V1: dict) -> bool:
    """The import settings of a file (step 1, folded under 'Import settings'): the switch 'Use SMS's default
    settings' (on: the data is SMS's default import; off: the import settings, editable, with Apply; back on: back to
    the default, asked first when the file has a cleaning) and the 'Your settings' line. No map: step 2 draws the maps
    (Map 1 every reading, Map 2 the import in use, ready_map_view). V1: SMS's default import of the file (the width its
    monitor logged, said beside Manual swath). Planter / sprayer files and files with no record of their import get one line and no
    switch. Returns True when values are typed and not applied (step 3 says so)."""
    if not D.get("yield", True):
        st.caption("Nothing to import: a planter or sprayer file is used as it is.",
                   help="SMS imports harvest data with its Processing Settings; a planter or sprayer file is used as "
                        "written, and step 3 cleans it with the 3-sigma of the attributes you choose.")
        return False
    B = import_basis(D)
    if B is None:
        st.caption("This file keeps no record of its import: open the data again (step 1) to change it.",
                   help="A folder of an earlier version rebuilt from its files, or a file imported with the first "
                        "import (the minimum only): opening its data again imports it with SMS's default.")
        return False
    if B.get("pending"):
        note_ = basis_pending_note(B)
        st.caption(":orange[The crop of this file's data could not be read yet: its import stays as it is]",
                   help=note_[0].upper() + note_[1:] + ". Its import settings can be changed once "
                        + ("it can be read." if B.get("why") else "its readings are back."))
        return False
    DF, mode = default_of(D), import_mode(D)
    err = DF.get("error")
    is_raw = D.get("kind") == "raw"
    IM = D.get("sms_import") or {}
    # the values shown: the active import's; with no import as SMS, the default's (SMS's default when it failed); an
    # import made under an older rule: the fields offer today's values, so that one Apply updates it
    V2s = step2_start(D)
    R0, IMv, RS, RP, SRCP = V2s["R0"], V2s["IMv"], V2s["RS"], V2s["RP"], V2s["SRCP"]
    mon_p, fmt_p, old_imp = V2s["monitor"], V2s["fmt"], V2s["old_imp"]
    TKm = file_key(tag)
    # the widgets are keyed by the import they show: every applied import (and another mode) gets new widgets that
    # start from the file's real state; while the user only edits, the keys stay
    TKi = key_of(f"{TKm}|{ss.workdir}|{mode}|{IM.get('settings')}|{D.get('n')}|{mtime(D['shp'])}")
    def_ready = bool(DF.get("shp")) and os.path.exists(str(DF.get("shp")))
    on = st.toggle("Use SMS's default settings", key=f"fi_def_{TKi}", value=(mode == "default"),
                   disabled=bool(err) or (mode != "default" and not def_ready),
                   on_change=_switch_changed, args=(tag, TKm, TKi),
                   help=SWITCH_HELP + sms_defaults_text(B.get("fmt")))
    if ss.get(f"fi_err_{TKm}"):
        st.error(ss.pop(f"fi_err_{TKm}"), icon=":material/error:")
    if ss.get(f"fi_msg_{TKm}"):
        st.success(ss.pop(f"fi_msg_{TKm}"), icon=":material/check_circle:")
    for w_ in ss.pop(f"fi_warn_{TKm}", None) or []:
        st.warning(w_, icon=":material/warning:")
    if ss.get(f"fi_ask_{TKm}"):
        if mode != "default" and has_cleaning(tag):
            _ask_back_to_default(tag, TKm, TKi)          # the switch stays off behind it: the import in use, as it is
        else:
            ss.pop(f"fi_ask_{TKm}", None)
    if on and mode != "default":
        if has_cleaning(tag):                            # (the switch set without its callback): asked first too
            if not ss.get(f"fi_ask_{TKm}"):
                _ask_back_to_default(tag, TKm, TKi)
            on = False
        else:
            try:
                with st.spinner("Back to SMS's default import ..."):
                    w_back = []
                    ss[f"fi_msg_{TKm}"] = back_to_default(tag, warns=w_back)
                    if w_back:
                        ss[f"fi_warn_{TKm}"] = w_back
            except ValueError as e:
                st.error(str(e), icon=":material/error:")
                on = False
            else:
                st.rerun()
    unknown = RS.get("test_weight_lb_bu") is None or RS.get("dry_moisture_pct") is None

    # a default made from the readings an older version decoded with a product (its raw data not at hand or not
    # decoded again): no Apply makes SMS's default of it; its raw data does
    dec_old = older_decode_help(D) if DF.get("older_decode") else ""

    def notices():
        older_txt = ("; ".join(DF["older"]) + "." if (DF.get("older") and mode == "default") else
                     old_imp[0].upper() + old_imp[1:] + "." if old_imp else "")
        if dec_old and not on and mode == "default":
            st.caption(":orange[Decoded by an older OCED]", help=dec_old)
        elif older_txt and not on:
            st.caption(":orange[Imported by an older OCED rule]",
                       help=older_txt + " Apply imports it with today's rule (the fields show today's values).")
        if unknown and own_point_yields(IMv):
            st.caption("Product not known: the file's own yields are used", help=OWN_YIELDS_TEXT)
        elif unknown:
            st.caption(":orange[Product not recognised]",
                       help="The yields are as the file gives them. Choose the product under Edit the settings to "
                            "convert them with its weight to volume and dry moisture.")
        if old_decode(D):
            st.caption(":orange[Extracted by an older OCED]",
                       help="This file was extracted by an older version of OCED: importing it again re-imports the "
                            "readings that version decoded. Open the raw data again (step 1) for the current decode.")
    if on:
        if _located_count(D["shp"]):
            st.caption("The data is SMS's default import (Map 2 of step 2, what the cleaning starts from).")
        else:                                            # the page stops here: the way on is to change the import
            st.caption(":orange[The data is SMS's default import, with no reading to clean: switch this off to change the "
                       "import (the min. yield volume or another value), then Apply.]")
        if dec_old:
            st.caption(":orange[Decoded by an older OCED]", help=dec_old)
        elif DF.get("older"):
            st.caption(":orange[Imported by an older OCED rule]",
                       help="; ".join(DF["older"]) + ". Switch off and Apply to import it with today's rule (the "
                                                     "fields show today's values).")
        notices()
        return False
    # a failed import in use is not a choice of 'None': the import to apply is 'As SMS' (Apply tries it again, nothing
    # is pending); an import of an older rule: Apply imports it with today's values (the fields show them)
    retry = failed_in_use(D)
    # (an older version's decode is not refreshed by an Apply: the same readings give the same import)
    older_rule = bool(DF.get("older")) and mode == "default" and not DF.get("older_decode")
    # own settings made from readings other than the default's (an older version decoded them with a product; its raw data
    # was decoded again since for SMS's default) that give another import from the default's readings (one that gives the
    # same import, reading for reading, already follows them: ensure_default, _rebase_own_import): Apply imports them
    # again from the default's readings
    other_dec = (mode == "custom" and bool(IM.get("all_readings")) and isinstance(DF.get("report"), dict)
                 and _norm_p(ew.resolve_moved(IM["all_readings"], ss.workdir))
                 != _norm_p(ew.resolve_moved(B["all_readings"], ss.workdir)))
    refresh = bool(old_imp) or older_rule or other_dec
    # step 2 shows an older rule's import (D7): what Apply changes in it (own settings that keep an older rule's
    # value name only the user's values; the orange caption says the rest)
    older_ch = import_changes(RS, RP, IMPORT_KEYS_SHOWN) if older_rule else []
    if mode == "default" and DF.get("older_decode"):
        st.caption("Still the older version's readings (Older rule): change a value and Apply.")
    elif mode == "default" and not refresh:
        st.caption("Still SMS's default: change a value and Apply.")
    elif mode == "default":
        pass                                             # the older rule: its caption (notices) and the line under Edit
    elif mode == "custom":
        ch = own_changes(R0, IM)                         # the user's values only (not an older rule's)
        dec_w = older_decode_word(D) if not ch else None
        if not ch and (other_dec or dec_w):
            # (no value of the user's: the readings are what differs, its raw data at hand or not)
            badge_line("custom", OLDER_DECODE_WORD,
                       help="Nothing of yours differs from SMS's default: these readings were decoded by an older "
                            f"OCED with {dec_w or 'a product'}. The settings and where each value came from: Import "
                            "details, under the map.")
        else:
            badge_line("custom", (", ".join(ch[:3]) + (f" and {len(ch) - 3} more" if len(ch) > 3 else "")) if ch
                       else "your values",
                       help="Changed against SMS's default: " + ("; ".join(ch) if ch else "nothing") + ". The settings "
                            "and where each value came from: Import details, under the map.")
    elif retry:
        badge_line("failed", "the readings as the file gives them",
                   help=f"SMS's import of this file failed ({err}). Apply with 'As SMS' tries it again.")
    elif is_raw:
        badge_line("as_logged", "the monitor's own weight and moisture, its dry-yield convention",
                   help="Decoded again as the monitor logged it: no import as SMS, nothing left out or recomputed.")
    else:
        badge_line("as_is", "the export as written: nothing left out or recomputed",
                   help="No import as SMS: every reading of the export as it is. Step 3's S0 minimum then applies.")
    notices()
    if other_dec:
        st.caption(":orange[Made from an older decode]",
                   help="This import was made from the readings an older OCED decoded with a product, not from those "
                        "step 2 shows (SMS's default decode of the raw data). Apply imports it again with these values "
                        "from those readings (its cleaning is then set aside).")
    cur_how = "none" if (mode == "as_is" and not retry) else "sms"
    pending = False
    # own settings that leave no reading with a position: the fields to change them open (steps 3 to 6 wait)
    no_reading = mode != "default" and not retry and not _located_count(D["shp"])
    # (no icon: AppTest takes an expander with an icon for a status block; the opener's look comes from brand.py)
    with st.expander("Edit the settings", type="compact", key=f"fi_edit_{TKi}",
                     expanded=(mode == "default" or retry or no_reading)):
        with st.container(key=f"imp_panel_{TKm}"):
            how = st.segmented_control(
                "Import", ["sms", "none"], default=cur_how, required=True,
                key=f"fi_how_{TKi}",
                format_func=lambda h: HOW_LABEL["none_raw" if (h == "none" and is_raw) else h],
                help="As SMS: imported with the values below. None: the export as written (raw: decoded again with "
                     "the monitor's own values), nothing left out or recomputed; step 3's S0 minimum then applies.")
            how = how or "sms"
            S_f, changed_vals = None, []
            if how == "none":
                st.caption(none_text(is_raw))
                # the fields are not drawn with 'None': the values typed in them are kept (set again, so that
                # Streamlit does not drop them) for 'As SMS' again in this file
                for k_ in [f"fi_{n_}_{TKi}" for n_ in IMPORT_FIELDS]:
                    if k_ in ss:
                        ss[k_] = ss[k_]
                        KEPT_HIDDEN.add(k_)          # not dropped at the end of the run (drop_undrawn_values)
            else:
                def came(k, text=""):
                    s = SRCP.get(k)
                    lab = str(SOURCE_LABEL.get(s, s) or "")
                    lab = lab[5:] if lab.startswith("from ") else lab
                    return ((f"From: {lab}. " if s else "") + text).strip() or None
                prods = sorted(common.CROPS)
                p0 = RP.get("product") if RP.get("product") in prods else None
                # the data's product as SMS's default resolves it for the file's basis: its crop name, else the
                # monitor's crop definition (an export whose Deere metadata gives a crop id only)
                p_data = _crop(R0.get("product"))
                brand.group_label("Operation")
                with st.container(horizontal=True, vertical_alignment="bottom"):
                    f_prod = st.selectbox(
                        "Product", [None] + prods, index=([None] + prods).index(p0), key=f"fi_prod_{TKi}",
                        format_func=lambda c: "unknown" if c is None else c, on_change=_fi_product_changed,
                        args=(TKi, mon_p, fmt_p, V2s.get("crop")),
                        help=("From: you. " if (p0 and p0 != p_data) else "From: the data's crop. " if p0 else "")
                        + "Another product fills in its weight to volume, dry moisture and yield volume limits for "
                          "this kind of file.")
                    ss[f"fi_prodwas_{TKi}"] = f_prod      # what the field shows (a product chosen next: from it)
                    f_tw = st.number_input("Weight to volume (lb/bu)", min_value=1.0, max_value=200.0, step=0.5,
                                           **_start(f"fi_tw_{TKi}", None if RP.get("test_weight_lb_bu") is None else
                                                    float(RP["test_weight_lb_bu"])), format="%.2f",
                                           key=f"fi_tw_{TKi}",
                                           placeholder="as the file gives it",
                                           help=came("test_weight_lb_bu", "Turns the wet mass into bushels."))
                    f_dm = st.number_input("Dry moisture (%)", min_value=0.0, max_value=60.0, step=0.1,
                                           **_start(f"fi_dm_{TKi}", None if RP.get("dry_moisture_pct") is None else
                                                    float(RP["dry_moisture_pct"])), format="%.2f",
                                           key=f"fi_dm_{TKi}",
                                           placeholder="as the file gives it",
                                           help=came("dry_moisture_pct", "The moisture the dry yield is given at."))
                    f_exp = st.checkbox("Expand dry moisture", value=bool(RS.get("expand_dry_moisture")),
                                        key=f"fi_exp_{TKi}",
                                        help="Off (SMS's default): grain drier than the dry moisture is not raised to "
                                             "it. On: dry yield = wet x (100 - M) / (100 - dry moisture) both ways.")
                brand.group_label("Swath and moisture")
                shp_w = V1["shp"] if os.path.exists(str(V1.get("shp") or "")) else D["shp"]
                WA_ = width_audit(read_points(shp_w, mtime(shp_w)))         # the width the monitor logged
                w_log = max((r["logged width (ft)"] for r in WA_), default=None)
                with st.container(horizontal=True, vertical_alignment="bottom"):
                    f_ums = st.checkbox("Manual swath", value=bool(RS.get("use_manual_swath")), key=f"fi_ums_{TKi}",
                                        help="Replaces the width the monitor logged"
                                             + (f" (as logged: {w_log:g} ft)" if w_log else "")
                                             + ". Per-area values are scaled by logged / manual; the grain mass is "
                                               "kept.")
                    w0 = (float(RS.get("manual_swath_ft") or 15.0) if (RS.get("use_manual_swath") or not w_log)
                          else float(w_log))
                    f_msw = st.number_input("Width (ft)", 0.1, 300.0, w0, 0.5, format="%.2f", key=f"fi_msw_{TKi}",
                                            disabled=not f_ums, help="The real width of the header.")
                    f_umm = st.checkbox("Manual moisture", value=bool(RS.get("use_manual_moisture")),
                                        key=f"fi_umm_{TKi}", help="Replaces the moisture of every reading.")
                    mm0 = next((float(RP[k]) for k in ("manual_moisture_pct", "dry_moisture_pct")
                                if RP.get(k) is not None), None)
                    f_mm = st.number_input("Moisture (%)", min_value=0.0, max_value=80.0, step=0.1,
                                           **_start(f"fi_mm_{TKi}", mm0), format="%.2f", key=f"fi_mm_{TKi}",
                                           disabled=not f_umm, placeholder="= the dry moisture",
                                           help="Empty = the dry moisture.")
                brand.group_label("Filter")
                with st.container(horizontal=True, vertical_alignment="bottom"):
                    f_min = st.number_input("Min. yield volume (bu/ac)", min_value=0.0, max_value=1e4, step=1.0,
                                            **_start(f"fi_min_{TKi}", None if RP.get("min_yield") in (None, si.AUTO)
                                                     else float(RP["min_yield"])),
                                            format="%.3f", key=f"fi_min_{TKi}", placeholder="no minimum",
                                            help=came("min_yield", "A reading with no dry yield or one below this is "
                                                                   "left out. Empty = no minimum."))
                    f_max = st.number_input("Max. yield volume (bu/ac)", min_value=0.0, max_value=1e5, step=10.0,
                                            **_start(f"fi_max_{TKi}", None if RP.get("max_yield") is None else
                                                     float(RP["max_yield"])),
                                            format="%.2f", key=f"fi_max_{TKi}", placeholder="no maximum",
                                            help=came("max_yield", "A reading above this is left out. Empty = no "
                                                                   "maximum."
                                                      + (" When SMS holds another maximum for the product, type it "
                                                         "here." if SRCP.get("max_yield") == si.SRC_JD else "")))
                brand.group_label("Equipment")
                with st.container(horizontal=True, vertical_alignment="bottom"):
                    f_sd = st.number_input("Start delay (s)", 0.0, 600.0, float(RS.get("start_delay_s") or 0.0), 0.5,
                                           format="%.2f", key=f"fi_sd_{TKi}",
                                           help="The first seconds of every pass left out.")
                    f_ed = st.number_input("Stop delay (s)", 0.0, 600.0, float(RS.get("stop_delay_s") or 0.0), 0.5,
                                           format="%.2f", key=f"fi_ed_{TKi}",
                                           help="The last seconds of every pass left out.")
                    f_fs = st.number_input("Flow shift (s)", -600.0, 600.0, float(RS.get("flow_shift_s") or 0.0), 0.5,
                                           format="%.2f", key=f"fi_fs_{TKi}",
                                           help="The grain mass of a reading moved to the position logged that many "
                                                "seconds earlier (+) or later (-).")
                # a value that does not act (the manual swath / moisture while its box is unticked) keeps the
                # recorded one
                S_f = {"on": True, "product": f_prod, "test_weight_lb_bu": f_tw, "dry_moisture_pct": f_dm,
                       "expand_dry_moisture": bool(f_exp), "use_manual_swath": bool(f_ums),
                       "manual_swath_ft": f_msw if f_ums else RS.get("manual_swath_ft", 15.0),
                       "use_manual_moisture": bool(f_umm),
                       # unticked: empty, so that the manual moisture follows the dry moisture of the product;
                       # ticked: with the 2 decimals the box shows (a third one typed is not visible there)
                       "manual_moisture_pct": si.round_manual_moisture(f_mm) if f_umm else None, "min_yield": f_min,
                       "max_yield": f_max, "start_delay_s": f_sd, "stop_delay_s": f_ed, "flow_shift_s": f_fs}
                if f_prod is None and p_data and _crop(RP.get("product")) == p_data and not (
                        IM.get("product_from") or own_settings(D, R0).get("product")):
                    # 'unknown' on a file whose product in use is its data's own (no product of its own to take
                    # back): the same product, nothing typed
                    S_f["product"] = RP.get("product")
                # against the values the fields started from (an older rule's import: today's values)
                changed_vals = typed_fields(S_f, RP, RS)
            pending = how != cur_how or bool(changed_vals)
            changed = pending or ((retry or refresh) and how == "sms")
            if pending or (how == "sms" and older_ch):
                # an older rule's import: what Apply changes in the import in use (today's values with nothing typed)
                word = {"sms": "as SMS", "none": "as logged" if is_raw else "as it is"}
                nap = ([f"Import {word[cur_how]} → {word[how]}"] if how != cur_how else []) + (
                    import_changes(RS if older_ch else RP, S_f) if S_f is not None else [])
                # the first three changes, and every yield volume limit that changes (never hidden behind 'more')
                shown = nap[:3] + [x for x in nap[3:] if x.startswith(("Min. yield volume", "Max. yield volume"))]
                st.caption(":orange[Not applied: " + (", ".join(shown) + (f" and {len(nap) - len(shown)} more"
                                                                          if len(nap) > len(shown) else "")
                                                       if nap else "the values above") + "]",
                           help=("The import in use is an older OCED rule's (step 2 shows it). Apply imports the file "
                                 "with these values: step 2 then shows that import." if older_ch else None))
            # the other harvest files (each named by the plan: reached or left, one with no record of its import too)
            others = [t for t, D_ in ss.datasets.items() if t != tag and D_.get("yield", True)]
            # what Apply to all would do (amendment A1: the fields typed, merged into each file's own settings): the
            # files they reach, each with what changes in it (its cleaning set aside), and the files left as they are.
            # Nothing typed (an older rule's import refreshed, a failed import tried again): this file only
            typed = how == "sms" and S_f is not None and bool(changed_vals)
            # the readings this file is imported from (a raw file on 'None' is decoded again from its raw data): not
            # at hand, no Apply can change its import, nor Apply to all from it (amendment A1: never a promise the
            # click does not keep)
            src_me = ew.resolve_moved(B["all_readings"], ss.workdir)
            me_away = (how == "sms" or not is_raw) and not (src_me and os.path.exists(src_me))
            # a raw file on 'None' is decoded again from its raw data: that folder not at hand, no Apply either
            raw_root = _raw_root(D) if (is_raw and how == "none" and changed) else None
            raw_away = is_raw and how == "none" and changed and not raw_at_hand(tag, D, raw_root)
            plan = {}
            if raw_away:
                st.caption(f":orange[The raw data of {tag} is not at hand ({_folder_name(raw_root)}): reconnect the "
                           "drive or open it again (step 1) to decode it as the monitor logged it.]")
            elif me_away:
                at_ = _where(src_me or B["all_readings"])
                st.caption(":orange[" + (
                    f"The readings {tag} is imported from are no longer in the work folder ({at_}): open its data "
                    "again (step 1) to change its import" if _in_folder(src_me or B["all_readings"], ss.workdir) else
                    f"The readings {tag} is imported from are not at hand ({at_}): reconnect the drive to change its "
                    "import") + ("; to change the other files, choose one of them in the File list and type the "
                                 "change on it" if others else "") + ".]")
            elif others and typed:
                try:
                    plan = apply_to_all_plan(tag, S_f, changed_vals)
                except ValueError:
                    plan = {}
            reach = list(plan.get("targets") or [])
            aside = [t for t in reach if has_cleaning(t)]
            left = plan_left_lines(plan) if plan else []
            if not me_away and not raw_away and (has_cleaning(tag) or reach or left):
                st.caption(":orange[" + " ".join(x for x in (
                    f"Applying sets aside the cleaning of {tag}: clean it again in step 3." if has_cleaning(tag)
                    else "",
                    ("Apply to all also changes " + ", ".join(f"{t} ({plan_changes_text(plan, t)})" for t in reach)
                     + ".") if reach else "",
                    f"Apply to all also sets aside the cleaning of {', '.join(aside)}." if aside else "",
                    *left) if x) + "]")
            with st.container(horizontal=True, vertical_alignment="center", key="run_go_imp"):
                go = st.button(f"Apply to {tag}", key=f"fi_go_{TKi}", type="primary" if changed else "secondary",
                               disabled=not changed or me_away or raw_away, icon=":material/check:",
                               help="Imports this file again from all its readings with these values; step 2 then "
                                    "shows the changed data and step 3 cleans it.")
                go_all = (st.button(f"Apply to all {len(others) + 1} harvest files", key=f"fi_goall_{TKi}",
                                    disabled=not typed or me_away,
                                    help="The fields you changed here, each set in the own settings of every other "
                                         "harvest file (" + ", ".join(others) + "): its other settings stay, the "
                                         "weight to volume and dry moisture go only to files of the same product, and "
                                         "a field set back to SMS's default is taken back from each. A product chosen "
                                         "goes to the files that had this file's product (the same choice of it, or "
                                         "each its data's), with that product's own weight to volume, dry moisture "
                                         "and limits for each file; a file of another product, or one whose product "
                                         "was chosen on it for other data, keeps its own; 'unknown' takes the product "
                                         "back. A file they bring nothing keeps its import and its cleaning. With "
                                         "nothing typed, Apply changes this file only.")
                          if others else False)
            if go or go_all:
                prog = st.empty()
                fails, held_w = [], []                    # files not imported; files held open (warnings)
                with st.spinner(f"Decoding {tag} again as the monitor logged it (seconds to a minute) ..."
                                if (how == "none" and is_raw) else "Importing the file again ..."):
                    try:
                        ss[f"fi_msg_{TKm}"] = (
                            apply_to_all(tag, S_f, progress=lambda t, i, n: prog.caption(
                                f"Importing {t} again ({i} of {n}) ..."), failed=fails, warns=held_w,
                                changed=changed_vals) if go_all else
                            apply_as_is(tag, warns=held_w) if how == "none" else
                            apply_custom(tag, S_f, warns=held_w))
                        if fails or held_w:
                            ss[f"fi_warn_{TKm}"] = fails + held_w
                    except ValueError as e:
                        st.error(str(e), icon=":material/error:")
                        return pending
                    except Exception as e:                   # shown, never swallowed
                        st.exception(e)
                        return pending
                st.rerun()
    return pending


# the words after 'Raw data · ' of step 2's first map without every reading (0.4.3's first map, step1_badge's kind),
# and after 'Ready for the cleaning · ' of its map of the import in use (0.4.4)
RAW_MAP_WORDS = {"default": "SMS default import", "custom": "your import settings", "as_is": "the file as it is",
                 "as_logged": "as the monitor logged it", "older": "an earlier OCED import",
                 "failed": "the readings as the file gives them (import failed)"}
ALL_MAP_TITLE = "Raw data · all readings"
READY_MAP_TITLE = "Ready for the cleaning"
READY_CAPTION = "This is the data the cleaning starts from (step 3)."
# the plain heading in place of that title when the import in use leaves no located reading (no map, so no number)
IMPORT_NO_MAP_HEADINGS = {"custom": "Your import settings · no map"}


def import_view_shown(D: dict) -> bool:
    """Without step 2's map of every reading (all_view), its map of the import in use is drawn under SMS's default
    import (0.4.3) for a harvest file whose import in use is not the default (your settings, the file as it is or as
    logged) and did not fail."""
    if not D.get("yield", True):
        return False
    B = import_basis(D)
    return not (B is None or B.get("pending") or import_mode(D) == "default" or failed_in_use(D))


def import_map_changes(V1: dict, D: dict, kind: str):
    """Under the title of step 2's map of the import in use: the import settings that differ from SMS's default import
    (import_changes from the default's resolved settings to the import in use, before → after, with units). V1 not
    SMS's default import (not at hand): nothing to compare with."""
    if not V1.get("is_default"):
        st.caption("SMS's default import of this file is not at hand: nothing to compare with.")
        return
    RS_1 = (V1.get("sms_import") or {}).get("resolved") or {}
    RS_a = (D.get("sms_import") or {}).get("resolved") or {}
    if kind != "custom":
        st.caption("Not imported as SMS: the readings as the file gives them, so no import setting applies.")
        return
    if not (RS_1 and RS_a):                              # a record without its settings: nothing to compare
        return
    ch = import_changes(RS_1, RS_a, units=True)
    if ch:
        st.markdown("**Changed from SMS's default import** (before → after)\n\n"
                    + "\n".join(f"- {_md_text(x)}" for x in ch))
    else:
        st.caption("Your settings give every import value of SMS's default import (the change is in a setting that "
                   "leaves them as they are).")


def ready_settings(D: dict, V2: dict, V0: dict, kind2: str, in_use0: bool):
    """Under the import line of step 2's map of the import in use: every import setting in use (settings_in_use_text);
    'SMS's default' in one line, or the settings changed from it (before → after, import_map_changes), or why there is
    nothing to compare; then that this is the data the cleaning starts from."""
    RS2 = (V2.get("sms_import") or {}).get("resolved")
    if isinstance(RS2, dict) and RS2 and kind2 in ("default", "custom", "older"):
        st.caption(settings_in_use_text(RS2))
    if kind2 == "default":
        st.caption("These are SMS's default import settings for this file.")
    elif not in_use0 or kind2 == "custom":
        import_map_changes(V0, D, kind2)
    elif kind2 == "older":
        st.caption("These are the settings of an earlier OCED import of this file (Older rule), not SMS's default "
                   "import of today.")
    else:
        st.caption("Not imported as SMS: the readings as the file gives them, so no import setting applies.")
    st.caption(READY_CAPTION)


def no_map_warning(V: dict, kind: str):
    """The warning of a map of step 2 that cannot be drawn: no reading with a position."""
    if kind == "custom":
        st.warning("Your settings leave no reading with a position: change them and Apply again, or switch back to "
                   "SMS's default (step 1, Import settings).", icon=":material/warning:")
    elif V.get("is_all"):
        st.warning("No reading of this file has both a yield and a position: nothing to map.",
                   icon=":material/warning:")
    else:
        st.warning(("The import left no reading with a position" if (V.get("sms_import") or {}).get("n_all") else
                    "This file holds no reading with a position") + ": nothing to map. Change the min. yield volume "
                   "(or another value) in step 1 (Files, Import settings), or open another file.",
                   icon=":material/warning:")


def ready_map_view(tag: str, D: dict, V0: dict, VA: dict | None = None, outline=None, plots: dict | None = None,
                   maps=None, default_attr: str | None = None, notes=None, height: int = 440,
                   after_map: str = "", key_prefix: str = "imp"):
    """Step 2's map of the import in use, what the cleaning starts from (0.4.4): 'Ready for the cleaning · SMS default
    import' (your import settings, the file as it is ...) as a numbered map title (a plain heading when no reading has a
    position), the import line, every import setting in use and SMS's default or the settings changed from it
    (ready_settings), notes (a callable: the notes of the file, when this is the tab's only map), the strip against
    Map 1 (VA, every reading) or SMS's default (V0, when it is not the data in use), the map (on SMS's default's colour
    scale only when compared with it; its widgets keyed <key_prefix>_<file>: 'raw' when it is the tab's only map, as
    0.4.3's first map), after_map (a caption under it), its import details. V0: step 2's view of SMS's
    default import (default_view, or the import in use when the default is not at hand). The import line (its badge)
    is drawn when the data in use is V0 (SMS's default import, or an older rule, a failed import, a file of no
    record: step1_badge, the line of 0.4.3's first map); the import beside SMS's default (your settings, the file as
    it is or as logged) is named by the title and its settings, its badge is step 1's line (as in 0.4.3)."""
    in_use0 = _norm_p(V0.get("shp")) == _norm_p(D.get("shp"))
    V2 = V0 if in_use0 else active_view(D)
    kind2, txt2, help2 = step1_badge(V2, D, tag)
    if not in_use0:
        kind2 = import_kind(tag, D)
    N2 = view_numbers(V2)
    name2 = f"{READY_MAP_TITLE} · " + RAW_MAP_WORDS.get(kind2, kind_word(kind2))
    if N2["located"]:
        (maps or MapTitles()).title(name2)
    else:
        # no map follows, so no (numbered) map title: a plain heading keeps its lines from hanging under Map 1's details
        st.markdown(f"**{_md_text(IMPORT_NO_MAP_HEADINGS.get(kind2) or name2 + ' · no map')}**")
    if in_use0:
        badge_line(kind2, txt2, help2)
    ready_settings(D, V2, V0, kind2, in_use0)
    if notes is not None:
        notes()
    base = VA if VA else (None if in_use0 else V0)
    cw = "vs Map 1" if VA else "vs SMS default"
    slot2 = st.container()                   # the strip, drawn once it is known whether the map under it is open
    RS_a = (V2.get("sms_import") or {}).get("resolved") or {}
    RS_b = ((base or {}).get("sms_import") or {}).get("resolved") or {}
    if (V2.get("report") or {}).get("sms_summary") and (base is None or any(
            not _same_value(RS_a.get(k), RS_b.get(k)) for k in ("test_weight_lb_bu", "dry_moisture_pct",
                                                                 "expand_dry_moisture"))):
        sms_summary_line(V2.get("report"), V2.get("sms_import"))
    key2 = f"{key_prefix}_{key_of(V2['shp'] if key_prefix == 'raw' else D['shp'])}"   # (0.4.3's keys)
    if not N2["located"]:
        with slot2:
            data_strip(V2, "strip_2", compare=base, compare_word=cw)
        no_map_warning(V2, kind2)
        import_details_box(V2)
        return
    if default_attr is None:
        default_attr = (("Yld_Vol_Dr" if "Yld_Vol_Dr" in N2["df"] else N2["det"].get("yield"))
                        if V2.get("yield", True) else (N2["op"]["rates"][0] if N2["op"]["rates"] else None))
    mb2 = map_box(key2, map_folded(tag))
    with mb2:
        if mb2.open:
            explorer(V2["shp"], key=key2, default=default_attr, scale_of=V0["shp"] if base is V0 else None,
                     outline=outline, plots=plots, height=height, extras=False, data=data_word(kind2),
                     col_from=yield_sources(V2, N2["df"].columns))
    if after_map:
        st.caption(after_map)
    with slot2:                                 # the boxes follow the attribute of the map while it is drawn
        data_strip(V2, "strip_2", compare=base, compare_word=cw, map_key=key2 if mb2.open else None)
    import_details_box(V2)
    explorer_extras(V2["shp"])


# ------------------------------------------------------------------------------------------------ header
with st.container(key="app_header"):
    h1, h2, h3 = st.columns([1.4, 3.8, 1.5], vertical_alignment="center")
    with h1:
        logo = brand.LOGO_H_REV if os.path.exists(brand.LOGO_H_REV) else brand.LOGO_H
        if os.path.exists(logo):
            st.image(logo, width=200)
    with h2:
        brand.brand_block(NAME, VERSION, TAGLINE)
    with h3:
        PROGRESS_PH = st.empty()             # 'n of 6 steps done', drawn at the end of the run (end_of_page)
        if st.button("Start over", icon=":material/restart_alt:", key="start_over",
                     help="Clears the screen; step 3's cleaning settings go back to SMS's defaults (a saved work "
                          "opened keeps its own). The files already written stay in the work folder."):
            start_over()
            st.rerun()

with st.sidebar:
    st.markdown(f"**{NAME} {VERSION}** · Olds College Extract Data")
    with st.expander("What OCED reads", icon=":material/info:"):
        st.caption("The data of combines, planters and sprayers in six steps, the tabs at the top: 1 the files (the "
                   "yield data, the field boundary, the zone map, the plot boundary and, folded, the import settings), "
                   "2 the raw map: every reading of the file (Map 1) and the data the cleaning starts from, SMS's "
                   "default import or your import settings (Map 2), with their statistics and the harvest replay, "
                   "3 the 3-sigma "
                   "cleaning with the clip to the field boundary and the grower's data to validate or adjust the "
                   "yields, 4 the clean map with the harvest replay and the edits by hand, 5 the plots: the plot "
                   "boundary measured after the cleaning (the small area), with its map, files and replay, 6 the "
                   "final files and reports.")
        st.caption("Combines, raw: Case IH / New Holland .cn1 cards, John Deere Gen4 / G5 logs (JD-Data .jdl), John "
                   "Deere GreenStar 3 cards (.fdd / .fdl), ISOXML harvest task data (TASKDATA.XML with its TLG time "
                   "logs, any number of sets), ADAPT exports (adm/Catalog.adm with its OperationData files, e.g. "
                   "from John Deere Data Manager). Point exports of combines, planters and sprayers: SMS and "
                   "Operations Center shapefiles (yield also as .kml / .kmz), or any point shapefile of a machine.")
        with st.expander("SMS's default import, by source", type="compact"):
            st.caption(sms_defaults_text(None))
        with st.expander("The SMS 3-sigma cleaning", type="compact"):
            st.caption(SMS3S_TEXT)
    saved_works_block()

def _away_where(A: dict) -> str:
    """Where the points of a file set aside were: '(the folder X)', '(in the work folder: the folder decoded)'."""
    shp = str((A.get("dataset") or {}).get("shp") or "")
    inside = bool(ss.get("workdir")) and _in_folder(shp, ss.workdir)
    return f"({'in the work folder: ' if inside else ''}{_folder_name(os.path.dirname(shp))})"


def _ask_remove_away(t: str):
    ss[f"rm_away_ask_{file_key(t)}"] = True


def _keep_away(t: str):
    ss.pop(f"rm_away_ask_{file_key(t)}", None)


def _remove_away(t: str):
    """A file set aside taken out of its work (asked first): its cleaning, boundary, grower's data and settings go
    with it; the files in the work folder stay. The work is saved without it."""
    ss.pop(f"rm_away_ask_{file_key(t)}", None)
    (ss.get("away") or {}).pop(t, None)
    ff()["use"].pop(t, None)                             # its choices of the field files go with it
    ff()["feature"].pop(t, None)
    ss.away_order = [x for x in (ss.get("away_order") or []) if x != t]
    drop_work_msg_file(t)                                # its 'it stays in this work' line no longer holds
    save_current(quiet=True, even_empty=True)
    ss["rm_away_msg"] = f"{t} was removed from this work (the files in the work folder stay)."


def away_files_block():
    """Step 1: the files of the work set aside when it was opened (their points not at hand), with where their points
    were, the way back, and a button per file to take it out of the work (asked first, since its cleaning goes with
    it): a file whose points are gone for good never stays in the work against the user's will."""
    if ss.get("rm_away_msg"):
        st.success(ss.pop("rm_away_msg"), icon=":material/check_circle:")
    away_ = {t: A for t, A in (ss.get("away") or {}).items() if t not in ss.datasets}
    if not away_:
        return
    clean_ = [t for t, A in away_.items() if A.get("cleaned")]
    inside = [t for t, A in away_.items() if _away_where(A).startswith("(in the work folder")]
    ways = (["reconnect the drive and open the work again"] if len(inside) < len(away_) else []) + (
        ["points that were in the work folder come back only by opening the data again (step 1)"] if inside else [])
    st.caption(":orange[Set aside, their points away: " + ", ".join(f"{t} {_away_where(A)}" for t, A in away_.items())
               + ". They stay in this work" + (f" (with the cleaning of {', '.join(clean_)})" if clean_ else "")
               + ": " + "; ".join(ways) + ". A file you no longer need can be removed from this work.]")
    with st.container(horizontal=True):
        for t in away_:
            k_ = file_key(t)
            if ss.get(f"rm_away_ask_{k_}"):
                continue
            st.button(f"Remove {t} from this work", key=f"rm_away_{k_}", icon=":material/delete:",
                      on_click=_ask_remove_away, args=(t,),
                      help="Asked first. Its cleaning, boundary, grower's data and settings go with it; the files in "
                           "the work folder stay.")
    for t, A in away_.items():
        k_ = file_key(t)
        if not ss.get(f"rm_away_ask_{k_}"):
            continue
        st.warning(f"Remove {t} from this work? " + ("Its cleaning, boundary" if A.get("cleaned") else "Its boundary")
                   + ", grower's data and settings go with it; the files in the work folder stay.",
                   icon=":material/warning:")
        with st.container(horizontal=True):
            st.button("Remove", key=f"rm_away_yes_{k_}", type="primary", on_click=_remove_away, args=(t,))
            st.button("Keep it", key=f"rm_away_no_{k_}", on_click=_keep_away, args=(t,))


def end_of_page():
    """What every run draws last: the action tree in the sidebar, the Save the page asked for, the save status, the
    steps done in the title bar."""
    with st.sidebar:
        action_tree()
    save_requested()                     # a Save the page did not reach in step 3 (it is saved here at the latest)
    if SAVE_PH is not None:
        SAVE_PH.caption(save_status_text())
    draw_work_msg()                      # the 'Opened ...' message as a cleaning of this run left it
    draw_progress()


# ------------------------------------------------------------------------------------------------ the six steps
# 0.4.0 (as OCVR): the steps as tabs across the top, one step card per tab, Back / Next step at the foot of each card
# and the steps done in the title bar. Each entry: (key, number, name, subtitle, tab icon); the tab labels, the step
# cards (step_card), the count in the title bar and Back / Next step are all drawn from this list. Only the open tab is
# drawn in a run (st.tabs with on_change="rerun" and the tab's .open). The plots (the small area cut with the plot
# boundary of step 1) have a step of their own, 5, between the clean map and the final files.
STEPS = (("files", 1, "Files", "The yield data, the field boundary, the zone map and the plot boundary",
          ":material/folder_open:"),
         ("raw", 2, "Raw map", "The imported readings on the map, their statistics and the harvest replay",
          ":material/map:"),
         ("clean", 3, "Cleaning", "SMS 3-sigma with the field boundary and the grower's data",
          ":material/cleaning_services:"),
         ("cleanmap", 4, "Clean map", "The clean map, the harvest replay and the edits by hand",
          ":material/edit_location_alt:"),
         ("plots", 5, "Plots", "The plot boundary of step 1 measured after the cleaning: figures, map, files, replay",
          ":material/crop_square:"),
         ("final", 6, "Final files", "The clean shapefile, the file for DIFM, the reports and the raw formats",
          ":material/download:"))
PLOTS_STEP, FINAL_STEP = 5, 6
NO_PLOTS_LINE = "No plot boundary given: give the polygon file in step 1, Plot boundary, to measure plots here."
STEP_LABELS = [f"{icon} {num} · {name}" for _, num, name, _, icon in STEPS]
# test mode: OCED_ALL_STEPS=1 draws every step in one run, one tab after the other (Streamlit's tabs without
# on_change: every tab's content runs, as the long page of 0.3.x); the AppTests of the blocks use it
# (tests/conftest.py). The app itself never sets it.
ALL_STEPS = os.environ.get("OCED_ALL_STEPS") == "1"
# the values typed or chosen in a step that must still be there when the user comes back to it, or when another step
# reads them, by step: re-seated in the session every run (keep_step_values). The widgets whose value
# mirrors plain state are drawn again from that state and are not listed (the cleaning settings: ss.smsset; the
# grower's data: ss.grower; the combine factor: ss.cfset; a planter's or sprayer's settings: ss.a3set; the fields of
# a boundary; the zone map's column), nor buttons, uploaders and table selections (Streamlit does not let them be set;
# an uploaded plot boundary is held as bytes in ss.plot_area)
KEEP_KEYS = {1: ("path_in", "cand_idx", "cal_", "tb_", "al_", "fd_", "md_", "pts_", "isl_", "onecrop_", "cnh_tot_",
                 "fi_", "ff_path_", "sa_path_", "sa_meth_", "sa_cv_", "sa_int_", "sa_rule_"),
             2: ("attr_raw_", "attr_imp_", "draw_raw_", "draw_imp_"),
             3: ("attr_clean_", "bnd_path_", "draw_clean_"),
             4: ("attr_plot_", "draw_plot_"),
             5: ("attr_plots_", "draw_plots_"),
             6: ("nw_",)}
# keys under those prefixes that are not re-seated: buttons and download buttons (Streamlit refuses a value set for
# them: StreamlitValueAssignmentNotAllowedError when the button is drawn), and containers, expanders and toggles of
# the page's own layout. The download of a raw format written in step 6 is nw_dl_<format>_<file>; the Gen4 checkbox
# nw_dl_<file> is kept. tests/test_app_tabs.py checks every button of the app against this list.
KEEP_SKIP = ("fi_go_", "fi_goall_", "fi_backgo_", "fi_backno_", "fi_edit_", "nw_go_", "nw_box_", "nw_adv_",
             "nw_shift_") + tuple(f"nw_dl_{f}_" for f in nw.RAW_FORMATS)
DONE = {}                       # number -> the step is done for the file on screen (steps_done, once per run)
KEPT_HIDDEN = set()             # widget keys a step keeps on purpose while hidden, this run (drop_undrawn_values)


def go_step(num: int):
    """Back / Next step (on_click): the tab of step num opens (the tabs' value set before they are drawn)."""
    if not ALL_STEPS:
        ss["step_tab"] = STEP_LABELS[int(num) - 1]


def keep_step_values():
    """Every run, before the tabs: the values of KEEP_KEYS re-seated in the session (st.session_state[k] =
    st.session_state[k], Streamlit's own way to keep a widget's value while it is not drawn): Streamlit drops the
    state of a widget that is not drawn in a run, so without this the path typed in step 1, its import values not yet
    applied, the attribute chosen on a map or the plot boundary's rule would be gone when the user comes back to that
    step. A widget drawn in this run takes the same value back. The steps drawn in the run then drop the values of
    their widgets they did not draw (drop_undrawn_values), as Streamlit does on the long page of 0.3.x: a widget
    keyed by the import it shows (step 1's import settings), one of another file, or one hidden in its own step
    starts again from its default. It runs in the test mode too (every tab drawn), so that the AppTests of the blocks
    go through it as the app does."""
    pre = tuple(p for ps in KEEP_KEYS.values() for p in ps)
    for k in [k for k in list(ss.keys()) if str(k).startswith(pre) and not str(k).startswith(KEEP_SKIP)]:
        try:
            ss[k] = ss[k]
        except Exception:                                # noqa: BLE001 - a value Streamlit does not let be set
            pass


def drop_undrawn_values(steps: tuple):
    """At the end of a run that drew the steps `steps` to their end: the values under their KEEP_KEYS of widgets that
    were drawn in an earlier run and not in this one are dropped (a value only re-seated by keep_step_values is plain
    session state, which Streamlit never drops by itself). Without this, the import settings typed under an import
    since replaced (their widgets are keyed by the import: TKi) would come back when the file returns to that import.
    Plain session values under those prefixes (a message, the dialog's question) are never widgets and are left, and
    so are the keys a step keeps on purpose while it hides their widgets (KEPT_HIDDEN: step 1's import fields under
    'None'). The keys seen as widgets are kept in ss._keep_widgets."""
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        ctx = get_script_run_ctx()
        drawn = ctx.shared.widget_user_keys_this_run
    except Exception:                                    # noqa: BLE001 - no run context (a plain import): nothing
        return
    pre = tuple(p for n in steps for p in KEEP_KEYS.get(n, ()))
    allpre = tuple(p for ps in KEEP_KEYS.values() for p in ps)
    seen = set(ss.get("_keep_widgets") or ())
    for k in [k for k in list(ss.keys()) if str(k).startswith(allpre) and not str(k).startswith(KEEP_SKIP)]:
        if k in drawn:
            seen.add(k)
        elif k in seen and str(k).startswith(pre) and k not in KEPT_HIDDEN:
            ss.pop(k, None)
            seen.discard(k)
    ss["_keep_widgets"] = seen


def file_ok(tag: str | None) -> bool:
    """The file of the work is there and its points are on disk."""
    D = (ss.get("datasets") or {}).get(tag) if tag else None
    return bool(D) and bool(D.get("shp")) and os.path.exists(str(D.get("shp")))


def clean_ok(tag: str | None) -> bool:
    """The file has a cleaning whose clean shapefile is on disk."""
    C = (ss.get("cleaned") or {}).get(tag) if tag else None
    return bool(C) and os.path.exists(str(C.get("shp") or ""))


def plots_given(tag: str | None) -> bool:
    """The harvest file has a plot boundary for step 5 (Plots): one given in step 1 (not yet measured), the small area
    kept with the file, or a small area in its cleaning's record (a work of 0.3.6 whose polygon file was not found
    again: step 5 says so)."""
    if not tag:
        return False
    C = (ss.get("cleaned") or {}).get(tag) or {}
    return (bool(plot_area_of(tag).get("source")) or bool((ss.get("small_area") or {}).get(tag))
            or bool(((C.get("R") or {}) if C.get("kind") != "a3" else {}).get("small_area")))


APPLIED_STEP_LINE = ("A planter or sprayer file: its clean map is in step 3 (Cleaning); the edits by hand (here) and "
                     "the plots (step 5) are for harvest files.")


def is_applied_file(tag: str | None) -> bool:
    """The file is a planter or sprayer file (no yield; or cleaned as one, kind 'a3'): steps 4 (Clean map) and 5
    (Plots) are for harvest files and are not needed for it."""
    D = (ss.get("datasets") or {}).get(tag) if tag else None
    C = (ss.get("cleaned") or {}).get(tag) if tag else None
    return bool(D) and (not D.get("yield", True) or bool(C and C.get("kind") == "a3"))


def plots_needed(tag: str | None) -> bool:
    """Step 5 (Plots) is needed for the file on screen: a harvest file with a plot boundary (plots_given). A planter
    or sprayer file, or a harvest file without a plot boundary, does not need it: the step is shown as not needed,
    neither done nor missing, and the title bar counts the other five (four for a planter or sprayer file, whose
    step 4 is not needed either)."""
    D = (ss.get("datasets") or {}).get(tag) if tag else None
    if not D or is_applied_file(tag):
        return False
    return plots_given(tag)


def steps_done() -> dict:
    """Which steps are done for the file on screen: 1 its data opened (its points on disk), 2 the import in use holds
    readings with a position, 3 it is cleaned (its clean shapefile on disk), 4 its clean map is there (it is cleaned:
    the edits by hand are optional), 5 the plot boundary is measured on that cleaning (the one given in step 1 measured,
    none waiting to be), 6 its clean shapefile zip is written. Step 5 is None when it is not needed (plots_needed: no
    plot boundary, a planter or sprayer file), and step 4 too for a planter or sprayer file (its clean map is in step
    3; the edits by hand are for harvest files). The badges of the step cards, the count in the title bar (a step that
    is not needed is left out of it) and the action tree."""
    t = ss.get("active")
    ok1 = file_ok(t)
    ok2 = ok1 and _located_count(ss.datasets[t]["shp"]) > 0
    ok3 = ok2 and clean_ok(t)
    C = ss.cleaned.get(t) if ok3 else None
    ok4 = None if ok1 and is_applied_file(t) else bool(ok3)
    ok5 = False                                          # no file yet: the six steps are counted
    if ok1 and not plots_needed(t):
        ok5 = None
    elif ok1:
        ok5 = bool(ok3 and not plot_area_of(t).get("source") and (ss.get("small_area") or {}).get(t)
                   and (C["R"] or {}).get("small_area"))
    ok6 = ok3 and bool(C.get("zip")) and os.path.exists(str(C.get("zip")))
    return {1: ok1, 2: ok2, 3: ok3, 4: ok4, PLOTS_STEP: ok5, FINAL_STEP: ok6}


def progress_count(d: dict) -> tuple:
    """(steps done, steps counted, the hover) of the title bar: a step that is not needed (None) is not counted, and
    the hover says why."""
    need = {k: v for k, v in d.items() if v is not None}
    note = None
    if d.get(4) is None and d.get(PLOTS_STEP) is None:
        note = (f"Steps 4 ({STEPS[3][2]}) and {PLOTS_STEP} ({STEPS[PLOTS_STEP - 1][2]}) are not needed for this "
                "file: a planter or sprayer file.")
    elif d.get(PLOTS_STEP) is None:
        t = ss.get("active")
        why = "a planter or sprayer file" if is_applied_file(t) else "no plot boundary given in step 1"
        note = f"Step {PLOTS_STEP} ({STEPS[PLOTS_STEP - 1][2]}) is not needed for this file: {why}."
    return sum(bool(v) for v in need.values()), len(need), note


def draw_progress():
    """The steps done, at the right of the title bar (drawn at the end of every run): 'n of 6 steps done', 'n of 5'
    while step 5 (Plots) is not needed for the file on screen, 'n of 4' for a planter or sprayer file (steps 4 and 5
    not needed; the hover says why)."""
    if PROGRESS_PH is not None:
        n, of, note = progress_count(steps_done())
        PROGRESS_PH.html(brand.progress_html(n, of, note))


def step_card(num: int, title: str | None = None, sub: str | None = None):
    """The heading of step card num: its badge (a light-blue check once done; outlined, 'not needed', for step 5
    without a plot boundary), its title and subtitle."""
    _, _, name, sub0, _ = STEPS[num - 1]
    brand.step_header(num, title or name, sub or sub0, done=bool(DONE.get(num)),
                      not_needed=num in DONE and DONE.get(num) is None)


def file_sub(default: str | None = None) -> str | None:
    """'<file> · 2 of 3' under a step's title when the work has several files."""
    tags = list(ss.datasets or {})
    if len(tags) > 1 and ss.get("active") in tags:
        return f"{ss.active} · {tags.index(ss.active) + 1} of {len(tags)}"
    return default


def step_nav(num: int):
    """Back / Next step at the foot of step card num: they open the tab of the step before / after."""
    with st.container(horizontal=True, key=f"step_nav_{num}", vertical_alignment="center"):
        if num > 1:
            st.button(f"Back: {num - 1} · {STEPS[num - 2][2]}", key=f"step_back_{num}", icon=":material/arrow_back:",
                      on_click=go_step, args=(num - 1,))
        st.space("stretch")
        if num < len(STEPS):
            st.button(f"Next step: {num + 1} · {STEPS[num][2]}", key=f"step_next_{num}", type="primary",
                      icon=":material/arrow_forward:", on_click=go_step, args=(num + 1,))


def not_ready(num: int) -> str | None:
    """The one line a step shows when it cannot be used yet: what is missing and which step gives it (None: the step
    can be used)."""
    if num == 1:
        return None
    if not ss.datasets:
        return "No data yet: open the raw data of a field in step 1 (Files)."
    t = ss.active
    if not file_ok(t):
        return (f"The points of {t} are not at hand: step 1 (Files) says where they were, and how to get them back "
                "or remove the file from this work.")
    if num == 3 and not _located_count(ss.datasets[t]["shp"]):
        return ("Nothing to clean: the import in use leaves no reading with a position. Change the import in step 1 "
                "(Files, Import settings) or open another file.")
    if num == 4 and is_applied_file(t) and not clean_ok(t):
        return APPLIED_STEP_LINE                  # before the cleaning too (after it, step 4 shows the same line)
    if num == 4 and not clean_ok(t):
        return f"Nothing cleaned yet: clean {t} in step 3 (Cleaning); its clean map and edits by hand follow here."
    if num == PLOTS_STEP:
        D = ss.datasets[t]
        C = ss.cleaned.get(t) or {}
        if not D.get("yield", True) or C.get("kind") == "a3":
            return ("A planter or sprayer file: the plots are measured on harvest files; its clean map is in step 3 "
                    "(Cleaning).")
        if not plots_given(t):
            return NO_PLOTS_LINE
        if not clean_ok(t):
            return (f"Nothing cleaned yet: clean {t} in step 3 (Cleaning); the plots are measured here after the "
                    "cleaning (Measure).")
    return None


def not_ready_card(num: int, msg: str, note: str | None = None):
    """A step that cannot be used yet: its heading, the one line and Back / Next step (never a blank tab). note: a
    message of the run before shown under the line (step 5: 'The small area was removed ...')."""
    step_card(num, sub=file_sub())
    st.info(msg, icon=":material/info:")
    if note:
        st.caption(note)
    step_nav(num)


def pend_sig(D: dict) -> str:
    """What a file's 'values not applied' of step 1 hold for: its import in use (path, time and mode)."""
    return f"{D.get('shp')}|{mtime(D['shp']) if D.get('shp') and os.path.exists(D['shp']) else 0}|{import_mode(D)}"


def import_pending(tag: str) -> bool:
    """True when step 1's import settings of the file hold values typed and not applied (kept from the last run that
    drew them, for step 3's 'Starts from' line)."""
    rec = (ss.get("imp_pending") or {}).get(tag) or {}
    D = (ss.get("datasets") or {}).get(tag)
    return bool(D) and bool(rec.get("pending")) and rec.get("sig") == pend_sig(D)


def import_settings_box(tag: str, D: dict):
    """Step 1, folded: the import settings of the file on screen (0.3.8's step 2). A user who never opens it keeps
    SMS's default import; it opens by itself while the file has its own settings or a message of an Apply."""
    TKm = file_key(tag)
    V1 = default_view(D)
    if not V1.get("shp") or not os.path.exists(V1["shp"]):
        V1 = active_view(D)
    open_ = import_mode(D) != "default" or any(ss.get(f"fi_{x}_{TKm}") for x in ("msg", "err", "warn", "ask"))
    with st.expander("Import settings · advanced" + (f" · {tag}" if len(ss.datasets) > 1 else ""),
                     expanded=open_, icon=":material/tune:"):
        pend = import_panel(tag, D, V1)
    D = ss.datasets.get(tag) or D
    ss.setdefault("imp_pending", {})[tag] = {"sig": pend_sig(D), "pending": bool(pend)}


def plot_area_of(tag: str | None) -> dict:
    """Step 1's plot boundary of a harvest file: the polygon file given and not yet measured (source: ('path', str)
    or ('upload', [_Held]); name) and the choices of the small area (figure, calibration CV, interior cut, edge rule),
    which default to the small area kept with the file."""
    A = (ss.get("small_area") or {}).get(tag) or {}
    P = dict((ss.get("plot_area") or {}).get(tag) or {})
    P.setdefault("method", sarea.method_key(A.get("method") or sarea.DEFAULT_METHOD))
    P.setdefault("cv", float(sarea.cv_value(A.get("cv")) or 0.0))
    P.setdefault("interior", float(A.get("interior") or 0.0))
    P.setdefault("rule", A.get("rule") if A.get("rule") in sarea.EDGE_RULES else sarea.DEFAULT_RULE)
    return P


def _sa_clear(tag: str):
    """'Clear' of step 1's plot boundary: the polygon file given and not measured is forgotten."""
    P = (ss.get("plot_area") or {}).get(tag)
    if P:
        P.pop("source", None)
        P.pop("name", None)
    ss.pop(f"sa_path_{file_key(tag)}", None)
    ss[f"sa_nonce_{file_key(tag)}"] = int(ss.get(f"sa_nonce_{file_key(tag)}") or 0) + 1
    _sa_touch(file_key(tag))                             # the section stays open after the rerun (a reopened work)


def _sa_change(TK: str):
    """'Change the polygon file' of step 1's plot boundary: its uploader and path shown, the section kept open."""
    ss[f"sa_change_{TK}"] = True
    _sa_touch(TK)


def _sa_touch(TK: str):
    """on_change of the widgets of step 1's plot boundary: the section stays open from now on (plot_boundary_panel)."""
    ss[f"sa_touched_{TK}"] = True


def plot_boundary_panel(tag: str, D: dict):
    """Step 1: the plot boundary of a harvest file (0.3.8's small area polygon file of step 3): the polygon file (one
    or several polygons), the figure the small area leads with, the calibration CV, the interior cut and the edge rule.
    It is kept with the file; step 5 (Plots) measures it after the whole-field cleaning (Measure), with the same engine
    call as 0.3.8, and every later cleaning of the file measures it again."""
    if not D.get("yield", True):
        return
    TK = file_key(tag)
    A = (ss.get("small_area") or {}).get(tag)
    P = plot_area_of(tag)
    change = bool(ss.get(f"sa_change_{TK}")) or not A
    up_k = f"sa_up_{TK}_{int(ss.get(f'sa_nonce_{TK}') or 0)}"
    if change and f"sa_path_{TK}" not in ss and P.get("source") and P["source"][0] == "path":
        ss[f"sa_path_{TK}"] = str(P["source"][1])    # the path given, typed again (a work opened, a file picked
        #                                             again: its widget's value was dropped meanwhile)
    # the section stays open once the user changed something in it (sa_touched_, set by its widgets' on_change before
    # this run) or while a polygon file is given or kept, and its folded label says which: drawn with expanded=False
    # after a run with True, the browser folded it (0.4.0's check: the path typed, then emptied, then a value changed)
    up_now = ss.get(up_k) if change else None
    path_now = str(ss.get(f"sa_path_{TK}") or "").strip().strip('"') if change else ""
    given = (plot_upload_name(up_now) if up_now else os.path.basename(path_now) if path_now
             else P.get("name") if change and P.get("source") and P["source"][0] == "upload" else None)
    kept = (A.get("name") or os.path.basename(str(A.get("path")))) if A else None
    cand = (("upload", up_now) if up_now else ("path", path_now) if path_now
            else P["source"] if given and P.get("source") else None)
    unread = bool(cand) and bool(plot_source_info(cand).get("error"))   # read at once (cached): said below
    label = (f"{_md_text(given)} not read" if unread else f"{_md_text(given)} given" if given
             else f"{_md_text(kept)} measured" if kept else "optional")
    with st.expander("Plot boundary · " + label, icon=":material/crop_square:",
                     expanded=bool(A or given or ss.get(f"sa_touched_{TK}"))):
        st.caption("The polygons of the plots or strips to measure inside the field (a trial's plots, a strip "
                   "weighed by a weigh wagon). They do not change the cleaning: the 3-sigma limits stay those of the "
                   "whole field, and step 5 (Plots) counts the readings the cleaning kept in each polygon (Measure). "
                   "The field "
                   "boundary above cuts before the cleaning, so a small area there would get its limits from its own "
                   "few readings.")
        if A and not change:
            st.success(f"Kept with this file: {A.get('name') or os.path.basename(str(A.get('path')))} · measured again "
                       "after every cleaning of it (step 5)", icon=":material/crop_square:")
            st.button("Change the polygon file", key=f"sa_chg_{TK}", icon=":material/edit:", on_click=_sa_change,
                      args=(TK,))
        up, spath = None, ""
        if change:
            up = st.file_uploader("Polygon file", accept_multiple_files=True, type=BOUNDARY_TYPES, key=up_k,
                                  on_change=_sa_touch, args=(TK,),
                                  help="One or several polygons, each named by its name column (else numbered): a "
                                       ".zip, the .shp + .shx + .dbf + .prj of a shapefile, a .geojson, .gpkg, .kml "
                                       "or .kmz. It is copied into the work folder when step 5 measures it.")
            spath = st.text_input("or a file on this computer", key=f"sa_path_{TK}", on_change=_sa_touch, args=(TK,),
                                  placeholder=r"C:\...\small area.zip")
        with st.container(horizontal=True, vertical_alignment="bottom"):
            meths = list(sarea.METHODS)
            meth = st.selectbox("Figure", meths, format_func=sarea.METHODS.get, index=meths.index(P["method"]),
                                key=f"sa_meth_{TK}", width=230, on_change=_sa_touch, args=(TK,),
                                help="The figure the small area leads with; the three are always measured and shown. "
                                     "Grain / ground (the default): " + sarea.METHOD_HELP["ground"] + ". It is the "
                                     "one that agreed with the weigh wagon (2026 checks). Cleaned map average: "
                                     + sarea.METHOD_HELP["cleaned"] + ". As SMS's query: " + sarea.METHOD_HELP["sms"]
                                     + ".")
            cv_in = st.number_input("Calibration CV (%)", 0.0, 50.0, float(P["cv"]), 0.1, format="%.1f",
                                    key=f"sa_cv_{TK}", width=170, help=sarea.CV_HELP,
                                    on_change=_sa_touch, args=(TK,))
            int_in = st.number_input("Interior cut (m off each end)", 0.0, 200.0, float(P["interior"]), 1.0,
                                     format="%.2f",
                                     key=f"sa_int_{TK}", width=190, on_change=_sa_touch, args=(TK,),
                                     help="Metres taken off each end of every polygon along its long axis before it "
                                          "is measured. The ends of a pass read low (the elevator filling and "
                                          "emptying), so the interior reads higher than the whole pass. 0: the whole "
                                          "polygon.")
            rules = list(sarea.EDGE_RULES)
            rule = st.selectbox("Edge rule (cleaned map average)", rules, format_func=sarea.EDGE_RULES.get,
                                index=rules.index(P["rule"]), key=f"sa_rule_{TK}", width=330,
                                on_change=_sa_touch, args=(TK,),
                                help="For the cleaned map average only (grain / ground always clips each strip by "
                                     "the line; SMS's query always takes the whole strips inside). "
                                     "Footprint clipped by the polygon's line (the default): every reading whose "
                                     "strip (its width x its distance, ending at the logged point) overlaps the "
                                     "polygon, with the area of the overlap only. Whole footprint inside: a reading "
                                     "counts when its strip lies entirely in the polygon, as SMS's query. The "
                                     "reading's point inside: when its point is in the polygon. After the cleaning a "
                                     "reading is where the clean file has it (Optimize Swath Widths moves the strips "
                                     "it narrows); without it, as logged.")
        new = {"method": meth, "cv": cv_in, "interior": int_in, "rule": rule}
        if up:
            new["source"] = ("upload", [_Held(os.path.basename(f.name), f.getbuffer()) for f in up])
            new["name"] = plot_upload_name(up)
        elif (spath or "").strip():
            new["source"] = ("path", spath)
            new["name"] = os.path.basename(str(spath).strip().strip('"'))
        elif change and P.get("source") and P["source"][0] == "upload":
            new["source"], new["name"] = P["source"], P.get("name")     # an upload of an earlier run of this step
        info = plot_source_info(new["source"]) if new.get("source") else {}
        if info.get("error"):                            # not kept as given: Measure would stop on it
            st.error(f"{new['name']} cannot be read as polygons"
                     + (f": {info['error']}" if info.get("not_polygons") else f" ({info['error']})")
                     + ". Give another file.", icon=":material/error:")
            new.pop("source")
            new.pop("name")
        ss.setdefault("plot_area", {})[tag] = new
        if new.get("source"):
            st.success(f"{new['name']} · {info['n_polygons']:,} polygon(s) · {info['area_ac']:,.2f} ac",
                       icon=":material/crop_square:")
            with st.container(horizontal=True, vertical_alignment="center"):
                st.caption(("Uploaded" if new["source"][0] == "upload" else "Read from this computer")
                           + ". Drawn on the raw map (step 2) and on the clean map of step 5 (Plots), which "
                             "measures it after the cleaning (Measure).")
                if new["source"][0] == "upload" and not up:
                    st.button("Clear", key=f"sa_clear_{TK}", icon=":material/close:", on_click=_sa_clear,
                              args=(tag,))


PLOT_NOT_POLYGONS = ("it is not a polygon file OCED can read (a .zip of a shapefile, .shp + .shx + .dbf + .prj, "
                     ".geojson, .gpkg, .kml, .kmz)")


def _plot_info(path: str) -> dict:
    """A plot boundary read (sarea.read_polygons, as Measure reads it): {'n_polygons', 'area_ac' (the sum of its
    polygons), 'rings' ([lon, lat] rings, drawn on the maps of steps 2 and 5), 'marks' (plot_marks: the rings with
    their polygon's name and the names on the maps)}, or {'error'} when it cannot be read
    as polygons: the small area's own plain reason (a file that holds no polygon), else PLOT_NOT_POLYGONS with
    'not_polygons' (the reader's own words name a temporary copy and the reader's drivers)."""
    try:
        polys, _ = sarea.read_polygons(path)
        area = float(polys.to_crs(polys.estimate_utm_crs()).area.sum() / sarea.M2_PER_AC)
    except Exception as e:                               # noqa: BLE001 - not a polygon file: said in step 1
        m = str(e)
        if isinstance(e, ValueError) and m.startswith("small area: "):
            return {"error": m[len("small area: "):]}
        return {"error": PLOT_NOT_POLYGONS, "not_polygons": True}
    out = []

    def add(g):
        if g is None or g.is_empty:
            return
        if g.geom_type == "Polygon":
            out.append([[float(x), float(y)] for x, y in g.exterior.coords])
        elif hasattr(g, "geoms"):
            for g_ in g.geoms:
                add(g_)
    for g in polys.to_crs(4326).geometry:
        add(g)
    try:
        marks = plot_marks(polys)
    except Exception:                                    # noqa: BLE001 - the names are a help: the lines alone
        marks = None
    return {"n_polygons": int(len(polys)), "area_ac": area, "rings": out, "marks": marks}


@st.cache_data(show_spinner=False, max_entries=16)
def plot_path_info(path: str, stamp: float) -> dict:
    """_plot_info of a plot boundary given by its path, read in place (cached per file and its time)."""
    return _plot_info(path)


@st.cache_data(show_spinner=False, max_entries=16)
def plot_upload_info(digest: str, _files: list) -> dict:
    """_plot_info of a plot boundary uploaded (cached per the digest of its files' names and bytes): its files written
    into a temporary folder outside the work, read there and deleted (Measure writes them into the work:
    small_area_files)."""
    with tempfile.TemporaryDirectory(prefix="oced_plot_", ignore_cleanup_errors=True) as d:
        names = []
        for f in _files:
            n = os.path.basename(f.name)
            with open(os.path.join(d, n), "wb") as fh:
                fh.write(f.getbuffer())
            names.append(n)
        main = plot_main_name(names)
        if not main:
            return {"error": PLOT_NOT_POLYGONS, "not_polygons": True}
        return _plot_info(os.path.join(d, main))


def plot_source_info(source) -> dict:
    """Step 1's plot boundary as given (('path', str) or ('upload', [files])) read at once: plot_path_info or
    plot_upload_info; {'error'} for a path not found or not a polygon file. Nothing is written into the work."""
    kind, val = source
    if kind == "path":
        p = str(val or "").strip().strip('"')
        if not p or not os.path.isfile(p):
            return {"error": f"not found on this computer: {p or '(empty)'}"}
        if os.path.splitext(p)[1].lower() not in er.AOI_EXTS:
            return {"error": PLOT_NOT_POLYGONS, "not_polygons": True}
        return plot_path_info(p, mtime(p))
    h = hashlib.sha1()
    for f in val or []:
        b = bytes(f.getbuffer())
        h.update(repr((os.path.basename(f.name), len(b))).encode("utf-8"))
        h.update(b)
    return plot_upload_info(h.hexdigest(), list(val or []))


def plot_shown(tag: str) -> tuple:
    """(rings, the file they come from, its number of polygons, marks) of the plot boundary drawn on the maps of a
    file: the one step 1 gives (a path or an upload, read when given: plot_source_info), which wins over the polygon
    file of the small area kept with the file, else that one; ([], None, 0, None) when there is none or it cannot be
    read. A polygon of several parts draws a ring per part and counts as one polygon (as step 1 and Measure count it).
    marks: plot_marks, the rings with their polygon's name and the names on the maps."""
    P = plot_area_of(tag)
    src = P.get("source")
    if src:
        info = plot_source_info(src)
        if not info.get("error"):
            return (info["rings"], P.get("name") or (os.path.basename(str(src[1]).strip().strip('"'))
                                                     if src[0] == "path" else None), int(info["n_polygons"]),
                    info.get("marks"))
    A = (ss.get("small_area") or {}).get(tag) or {}
    path = A.get("path")
    if not path or not os.path.isfile(str(path)):
        return [], None, 0, None
    info = plot_path_info(str(path), mtime(str(path)))
    if info.get("error"):                                # not a polygon file: drawn without it
        return [], None, 0, None
    return info["rings"], os.path.basename(str(path)), int(info["n_polygons"]), info.get("marks")


def run_cleanings(todo: list, sset: dict):
    """The cleaning of the files of todo (step 3's Clean, Clean all; the reprocess after the replay's marks or
    'Remove all edits' of step 4, in the step that asked): each file with its own import, boundary and grower's data;
    then the statuses, the edits' messages (drawn where this is called)."""
    before = ss.pop("edits_before", None)                            # the edits file before the replay's marks
    if before and before.get("tag") not in todo:
        before = None
    # every file's SMS default brought up to date first, as step 1 does for the file on screen (a raw file of an
    # earlier version decoded again from its raw data, a default whose file changed made again; the same rules set a
    # cleaning aside), so that no file is cleaned on an older import and that cleaning then set aside
    pre_notes = {}
    for t in todo:
        if default_needs_build(t):
            with st.spinner(f"Preparing SMS's default import of {t} ..."):
                pre_notes[t] = ensure_default(t)
    done, failed, locked = [], {}, {}
    for t in todo:
        with st.status(f"SMS 3-sigma on {t}" + (" with the edits by hand" if edits_of(t) else "") + " ...",
                       expanded=True) as status:
            lines_ = []

            def log_(m, _s=status, _l=lines_):
                _l.append(str(m))
                _s.text(m)
            if pre_notes.get(t):
                log_(f"{t}: {pre_notes[t]}")
            try:
                ss.cleaned[t] = clean_one(t, sset if t == ss.active else sset_for(t), log=log_)
                forget_work_msg(t)                                   # its 'clean it again' of the opened work
                R = ss.cleaned[t]["R"]
                n_rd = int(R.get("n_read") or R["n_in"])
                inside = n_rd > R["n_in"] and bool(ss.cleaned[t].get("boundary"))
                lab_ = (f"{t}: {n_rd:,} readings" + (f", {R['n_in']:,} inside the boundary" if inside else "")
                        + f" → {R['n_kept']:,} kept ({R['removed_pct']:.2f} % removed)")
                status.update(label=lab_, state="complete", expanded=False)
                done.append({"label": lab_, "log": lines_[-400:]})
            except FileInUse as e:                                   # a file to close, or another tab: one line
                status.update(label=f"{t}: not cleaned", state="error", expanded=True)
                st.error(str(e), icon=":material/lock:")
                locked[t] = str(e)
            except ValueError as e:                                  # a plain reason (settings, a field too large)
                status.update(label=f"{t}: not cleaned", state="error", expanded=True)
                failed[t] = str(e)
                if raised_by_oced(e):
                    st.error(f"{t}: {e}", icon=":material/error:")
                else:                                                # numpy / pandas ...: a defect, with its trace
                    st.exception(e)
            except Exception as e:                                   # shown, never swallowed
                status.update(label=f"{t}: the cleaning failed", state="error", expanded=True)
                st.exception(e)
                failed[t] = f"{type(e).__name__}: {e}"
    if todo and any(t in ss.cleaned for t in todo):
        save_current(quiet=True)
    for t in todo:
        if t not in failed and t not in locked:      # cleaned
            continue
        if before and before["tag"] == t:
            ss.pop("edits_msg", None)                # nothing was cleaned with the marks: no 'Edits by hand' success
            if files_stamp(before["files"]) == before["stamp"]:
                # the files of the cleaning shown did not change: the edits file as it was before the marks, so the
                # two agree again and the next cleaning is not stopped by the same marks; the page again, so the
                # edits box above says what is there now and the player is loaded again
                restore_edits(t, before["bytes"])
                was = ("none: the automatic cleaning" if before["bytes"] is None
                       else "the edits of the cleaning shown")
                if t in locked:
                    ss["edits_back"] = (f"{t}: the marks of the replay were not applied, since nothing could be "
                                        f"cleaned: {locked[t].rstrip('. ')}. The edits by hand are as they were before "
                                        f"them ({was}); mark the readings again once the file is closed.")
                else:
                    ka, mk = before.get("kept_after"), before.get("min_kept")
                    low = isinstance(ka, int) and isinstance(mk, int) and ka < mk
                    ss["edits_back"] = (f"{t}: the cleaning with the marks of the replay stopped: "
                                        f"{failed[t].rstrip('. ')}."
                                        + (f" The marks left about {ka:,} reading(s) kept and a clean file needs at "
                                           f"least {mk:,}." if low and "needs at least" not in failed[t] else "")
                                        + f" The marks were not kept: the edits by hand are back as they were before "
                                          f"them ({was}), and the cleaning shown did not change.")
                st.rerun()
            st.warning(f"{t}: the cleaning with the marks of the replay stopped after it had written files, so the "
                       "edits by hand of the marks are kept: clean the file again, or 'Remove all edits' (above) for "
                       "the automatic cleaning.", icon=":material/warning:")
        elif t in failed and edits_of(t) and not edits_of(t).get("error"):
            st.info(f"{t} has edits by hand: if they are why the cleaning stopped, 'Remove all edits' (above) gives "
                    "the automatic cleaning.", icon=":material/edit:")
    if todo and len(done) == len(todo):
        # every file cleaned: the page again, its settings folded into one line, the status of each file under Clean
        ss["clean_status"] = done
        st.rerun()
    for s_ in ss.pop("clean_status", None) or []:
        with st.status(s_["label"], state="complete", expanded=False):
            st.text("\n".join(s_["log"]) or " ")
    if ss.get("edits_msg"):
        st.success(ss.pop("edits_msg"), icon=":material/edit:")
    if ss.get("edits_back"):                         # the replay's marks stopped the cleaning (restore_edits)
        st.warning(ss.pop("edits_back"), icon=":material/undo:")


# ------------------------------------------------------------------------------------------------ what every step uses
# before the tabs: the values of the steps not drawn kept, the file on screen and its SMS default brought up to date
# (every step reads them), the File picker of a work of several files, the steps done
keep_step_values()
DEFAULT_NOTE = None
if ss.datasets:
    TAGS0 = list(ss.datasets)
    if ss.active not in TAGS0:
        ss.active = TAGS0[0]
    D0 = ss.datasets[ss.active]
    # SMS's default import of the file picked (a work of an earlier version), before the picker names its readings
    if default_needs_build(ss.active):
        with st.spinner("Preparing SMS's default import of this file ..."):
            DEFAULT_NOTE = ensure_default(ss.active)
    else:
        DEFAULT_NOTE = ensure_default(ss.active)         # only says when its readings are gone
    if len(TAGS0) > 1:
        ss["active_pick"] = ss.active
        DS0 = ss.datasets
        st.selectbox("File", TAGS0, key="active_pick", on_change=_pick_file,
                     format_func=lambda t: f"{t} · {int(default_view(DS0[t]).get('n') or DS0[t].get('n') or 0):,} "
                                           "readings",
                     help="The file every step shows: its raw map, its cleaning, its clean map and its files.")
    if (not D0.get("shp") or not os.path.exists(D0["shp"])) and import_mode(D0) != "default" \
            and default_of(D0).get("shp") and os.path.exists(default_of(D0)["shp"]) \
            and derived_import(ss.active, D0.get("shp")):
        # the file of its own import is gone, its default import is there: back to it (a default still made from the
        # readings an older version decoded is named as such, with the way to SMS's default). A file in use read in
        # place (the export as it is, an import that changed nothing) is not: its folder is away (step 1's error),
        # and its record and cleaning stay as they are
        gone_ = f"{ss.active}: its import with your settings is no longer on disk: back to "
        try:
            st.warning(back_to_default(ss.active, msg=(
                gone_ + "the import of the older version's readings (Older rule), not SMS's default. To get SMS's "
                f"default (today's rule), {older_decode_way(D0)}." if default_of(D0).get("older_decode") else
                gone_ + "SMS's default import.")), icon=":material/warning:")
        except ValueError:
            pass
DONE.update(steps_done())


# ------------------------------------------------------------------------------------------------ 1 files
# Step 1: every file the later steps use. The open row (upload or a path), the field files (the field boundary and the
# zone map), the input and its units (Extract), then for the file on screen its plot boundary and, folded, its import
# settings (SMS's default unless changed and applied there).
def open_files_line():
    """Step 1's line of the data already open, at the head of 1 Yield data (0.4.5): the input (or the work), the files
    and their readings, as the work on screen knows them; nothing before any data is opened."""
    if not ss.datasets:
        return
    name = ss.get("input_label") or ss.get("work_name") or default_work_name()
    n_f = len(ss.datasets)
    counts = [int(D.get("n") or 0) or _point_count(D.get("shp") or "") for D in ss.datasets.values()]
    n_r = None if any(c is None for c in counts) else sum(counts)   # (a work of an older version: read the file)
    with st.container(border=True, key="open_files"):
        st.markdown(f":material/check: **{_md_text(cand_line(str(name)))}** · open · {n_f:,} file"
                    + ("s" if n_f != 1 else "") + (f" · {n_r:,} readings" if n_r is not None else ""),
                    help="Upload files or give a path below and Open to start a new work.")
        for t, D in ss.datasets.items():                # said at once, not first when Clean refuses it (step 3)
            if D.get("shp") and os.path.exists(D["shp"]) and has_crs(D["shp"], mtime(D["shp"])) is False:
                st.warning(f"{t}: {NO_PRJ_LINE}", icon=":material/warning:")


def step1_files():
    with st.container(border=True, key="oced_step_1"):
        step_card(1, sub=file_sub(STEPS[0][3]))
        # 0.4.5: 1 Yield data is never folded: the panel with the navy edge of 2 to 4 (brand: open_box) and the tint of
        # their slots (open_slot), the files open in it, the upload box and the path (the same keys and messages as the
        # folded 'Open other data' of before)
        with st.container(key="open_box"):
            with st.container(key="open_slot"):         # the tint of the slots of 2 to 4
                seq_title(1, "Yield data", "the raw data of the machine or a point export")
                open_files_line()
                c_up, c_path = st.columns([1.35, 1], vertical_alignment="bottom")
                with c_up:
                    ups = st.file_uploader("Upload files", accept_multiple_files=True,
                                           key=f"uploads_{int(ss.get('up_nonce') or 0)}",
                                           help="Combines: a zipped card or JD-Data folder, the files of a GreenStar "
                                                "card, zipped ISOXML task data (TASKDATA sets, also a zip of zips), a "
                                                "yield point export or its .kml / .kmz. Planters and sprayers: the "
                                                "as-applied point export (.shp + .shx + .dbf + .prj, or a zip). Any "
                                                "other point shapefile of a machine too.")
                with c_path:
                    with st.container(horizontal=True, vertical_alignment="bottom"):
                        st.text_input("or a file or folder on this computer", key="path_in",
                                      placeholder=r"C:\...\JD-Data   or   C:\...\card.cn1",
                                      help="A folder is read where it is; a .zip is unpacked into the work folder.")
                        if st.button("Open", type="primary", icon=":material/folder_open:", key="open_btn"):
                            p_in = (ss.get("path_in") or "").strip()
                            # a path is the user's latest choice unless it is the one opened last (still typed in
                            # the box)
                            fresh_path = bool(p_in) and p_in != str(ss.get("last_open_path") or "")
                            if ups and fresh_path:
                                st.toast("Both files to upload and a path are given: remove the uploaded files or "
                                         "empty the path, then Open", icon=":material/warning:")
                            elif (ups or p_in) and field_files_held_and_path():
                                held = " and ".join(FF_SLOT_NAMES[w] for w in field_files_held_and_path())
                                st.toast(held_path_msg(held, "Open"), icon=":material/warning:")
                            elif ups:
                                request_open(("upload", ups))
                            elif p_in:
                                request_open(("path", p_in))
                            else:                            # said under the panel, as an input that cannot open
                                ss.open_error, ss.open_exc, ss.open_fail_log = NOTHING_TO_OPEN, None, []
                if ups:
                    st.caption("These files wait for Open: opening another step first empties this field (a path typed "
                               "is kept). The field boundary, zone map and plot boundary below are kept.")
        field_files_panel()                    # 2-4: the field boundary, zone map and plot boundary: always visible
        if ss.open_request:
            req, ss.open_request = ss.open_request, None
            pend = pending_field_files()                     # given in the panel before Open: kept for the new work
            with st.spinner("Unpacking and recognising the input ..."):
                opened = do_open(req)
            if opened:
                if req[0] == "upload":                       # the upload field empties: a path typed next is opened
                    ss.up_nonce = int(ss.get("up_nonce") or 0) + 1
                ss["ff_msg"] = take_field_files(pend)
                st.rerun()
        if ss.open_error:
            st.error(ss.open_error, icon=":material/error:")
            if ss.open_exc is not None:
                st.exception(ss.open_exc)
            if ss.get("open_fail_log"):
                with st.expander("Details of the input that could not be opened", type="compact"):
                    st.text("\n".join(ss.open_fail_log))
            if ss.datasets:
                st.caption("The work on screen is unchanged.")
        deep = deep_work_msg(ss.get("workdir"), {t: bool(D.get("yield", True)) for t, D in (ss.datasets or {}).items()})
        if deep:                                             # said before anything is extracted or cleaned in it
            st.warning(deep, icon=":material/warning:")
        cands, cand, cand_lab = ss.cands, None, None
        if cands is None and ss.datasets:
            # (its input, files and readings are in 1 Yield data's white box above: the work's name only)
            st.caption(f":material/folder_open: Saved work **{_md_text(ss.get('work_name') or default_work_name())}**",
                       help="Upload files or give a path in 1 Yield data above and Open to start a new work.")
            for w in (ss.get("left_out") or []):                 # left out when this work's data was opened
                st.warning(w, icon=":material/warning:")
        if cands is not None:
            if not cands:
                st.error(cands.message or "Nothing that OCED can read was found.", icon=":material/help:")
            else:
                labels = cand_labels(cands)
                idx = (st.selectbox("Several datasets were found: which one?", range(len(cands)),
                                    format_func=lambda i: labels[i], key="cand_idx", index=None,
                                    placeholder="choose a dataset ...") if len(cands) > 1 else 0)
                cand = cands[idx] if idx is not None else None
                cand_lab = labels[idx] if idx is not None else None
                same_harvest_warning(cands)
            for w in (getattr(cands, "left_out", None) or []):   # a damaged zip among those of the input, passed over
                st.warning(w, icon=":material/warning:")
            lab_full = (cand_lab or cand["label"]) if cand is not None else ""
            with st.expander("Unpacking log", type="compact"):
                # the whole line of the dataset when the line above is cut short (its field, crop and farm ...)
                st.text("\n".join(([lab_full] if cand_line(lab_full) != lab_full else []) + list(ss.open_log))
                        or "nothing")                          # open_input logged every note once
        if cand is not None:
            icon = ":material/memory:" if cand["kind"] == "raw" else ":material/scatter_plot:"
            st.success(cand_line(cand_lab or cand["label"]), icon=icon)
            for w in (getattr(cand.get("probe"), "warnings", None) or []):
                st.warning(w, icon=":material/warning:")
            CK = key_of(cand.get("path") or cand["probe"].root)
            if cand["kind"] == "raw":
                root = cand["probe"].root
                if root not in ss.units:
                    with st.spinner("Listing the tasks / machines / loads ..."):
                        ss.units[root] = er.list_units(cand)
                units = ss.units[root]
                if not units:
                    st.error("No harvest data with grain flow was found in this dataset. Planter and sprayer data are "
                             "read from their point exports for now (a shapefile from SMS, Operations Center or the "
                             "display's export): the raw planter and sprayer formats of the cards are not decoded yet.",
                             icon=":material/error:")
                else:
                    done_tags = extracted_units(root)            # the units of this input already in the work
                    k_ex = len(set(done_tags.values()))
                    n_ex = int(ss.get(f"extract_n_{CK}") or 0)   # extractions of this input in this session
                    if ss.pop(f"src_collapse_{CK}", False):      # an extraction of the run before: the box folds
                        ss[f"src_box_{CK}"] = False
                    box_kw = {} if f"src_box_{CK}" in ss else {"expanded": True}
                    with st.expander("Extract more of this input" if k_ex else "Extract", key=f"src_box_{CK}",
                                     on_change="rerun", icon=":material/file_export:", **box_kw):
                        U = pd.DataFrame([dataclasses.asdict(u) for u in units])
                        U["field"] = U["field"].replace("", "(no field)")
                        U = U.sort_values(["field", "year", "start"], na_position="last").reset_index(drop=True)
                        U.insert(0, "file", [done_tags.get(str(i), "") for i in U["id"]])
                        n_fields = U["field"].nunique()
                        st.markdown(f"Tick the units to extract · **{len(U):,} unit{'s' if len(U) != 1 else ''} in "
                                    f"{n_fields:,} field{'s' if n_fields != 1 else ''}**",
                                    help="Each field, season and crop becomes its own shapefile. The most recent season "
                                         "is pre-selected; the column 'file' names a file of this work already extracted "
                                         "from the unit.")
                        # a new table after every extraction: the most recent season the first time, nothing selected
                        # once files of this input are in the work
                        ev = st.dataframe(U[["file", "field", "year", "crop", "machine", "n_records", "start", "end",
                                             "label"]],
                                          hide_index=True, on_select="rerun", selection_mode="multi-row",
                                          key=f"units_{CK}_{n_ex}",
                                          selection_default={"selection": {"rows": [] if k_ex else
                                                                           [int(i) for i in U.index[U["default"]]]}},
                                          column_config={"n_records": st.column_config.NumberColumn("records",
                                                                                                    format="%d"),
                                                         "label": st.column_config.TextColumn("unit", width="large")})
                        chosen_ids = U.iloc[list(ev.selection.rows)]["id"].tolist()
                        chosen = [u for u in units if u.id in set(chosen_ids)]
                        groups = sorted({(u.field or "(no field)", u.year) for u in chosen},
                                        key=lambda g: (g[0], g[1] or 0))
                        again = sorted({done_tags[str(i)] for i in chosen_ids if str(i) in done_tags})
                        if again:
                            cl = [t for t in again if has_cleaning(t)]
                            st.caption(":orange[Extracting " + ", ".join(again) + " again replaces "
                                       + ("it" if len(again) == 1 else "them")
                                       + (" and sets aside " + ("its" if len(again) == 1 else "their") + " cleaning"
                                          if cl else "")
                                       + (" (your import settings are applied again)"
                                          if any(import_mode(ss.datasets[t]) == "custom" for t in again) else "") + "]")
                        fid = cand["decoder"]
                        dflt = detect.default_options(fid)
                        with st.expander("Decoding options", type="compact", key=f"dec_box_{CK}", icon=":material/tune:"):
                            kw = {}
                            if fid == "cnh_cn1":
                                kw["calibration"] = st.segmented_control(
                                    "Calibration curve", ["task", "latest"], default="task", required=True,
                                    key=f"cal_{CK}", format_func={"task": "Each task's own (as SMS)",
                                                                  "latest": "Crop's latest"}.get)
                                kw["time_basis"] = st.segmented_control(
                                    "Time and distance of a reading", ["sms", "period"], default="sms", required=True,
                                    key=f"tb_{CK}", format_func={"sms": "Its record's own (as SMS)",
                                                                 "period": "One logging period (the display's clock)"}.get)
                                TO = totals_only_of(cand, chosen)
                                if TO:
                                    if st.checkbox(f"Add the totals of the {len(TO)} task(s) whose log is not on the card "
                                                   "to the SMS Summary", value=False, key=f"cnh_tot_{CK}",
                                                   help="SMS lists such a task as a dataset with an area and a weight and "
                                                        "no point (the display kept its totals, not its log): "
                                                        + "; ".join(f"{r.get('label') or r.get('task')} "
                                                                    f"({float(r.get('area_ac') or 0):,.2f} ac)"
                                                                    for r in TO[:6])
                                                        + (" ..." if len(TO) > 6 else "")
                                                        + ". They add to the Summary only, never to the readings."):
                                        kw["totals_only"] = [r["id"] for r in TO]
                            elif fid == "jd_gs3_rcd":
                                from engine.formats import jd_gs3_rcd as gs3
                                kw["alignment"] = st.segmented_control(
                                    "Grain and moisture of a reading", ["sms", "shift"], default="sms", required=True,
                                    key=f"al_{CK}", format_func={"sms": "As SMS (no grain lost)",
                                                                 "shift": "Fixed time shift (earlier versions)"}.get,
                                    help="As SMS: the grain and the moisture of each reading as SMS holds them after "
                                         "reading the card. Fixed time shift: the delays below move them by fixed times.")
                                with st.container(horizontal=True):
                                    kw["flow_delay_s"] = st.number_input("Grain flow delay (s)", 0.0, 60.0,
                                                                         gs3.FLOW_DELAY_S, 1.0, key=f"fd_{CK}")
                                    kw["moisture_delay_s"] = st.number_input("Moisture delay (s)", 0.0, 60.0,
                                                                             gs3.MOISTURE_DELAY_S, 1.0, key=f"md_{CK}")
                            elif fid == "jd_jdl":
                                kw["points"] = st.segmented_control(
                                    "Points", ["sms", "ops_center"], default="sms", required=True, key=f"pts_{CK}",
                                    format_func={"sms": "As SMS Advanced reads the .jdl",
                                                 "ops_center": "One per flow sample, as Operations Center"}.get,
                                    help="As SMS Advanced: the points SMS makes of the logs (the file then holds what "
                                         "SMS holds after its import). As Operations Center: one reading per flow sample.")
                            elif fid == "isoxml":
                                kw["time_logs"] = st.segmented_control(
                                    "Time logs", ["sms", "joined"], default="sms", required=True, key=f"isl_{CK}",
                                    format_func={"sms": "Each on its own (as SMS)",
                                                 "joined": "Joined where one follows the other"}.get,
                                    help="As SMS: every time log file is read on its own, so the grain of its first "
                                         "seconds goes to no reading and its last seconds are no readings. Joined: the "
                                         "logs that follow each other without a gap are read as one, which keeps those "
                                         "readings (more readings and grain than SMS holds).")
                        one_crop = None
                        mix = crop_mix(chosen)
                        if mix:
                            # the tasks of one field and season logged with more than one crop label: said plainly, and
                            # the choice to read them as one crop (off: one file per crop, as before)
                            prev_oc = next((ss.datasets[t]["one_crop"] for t in sorted({done_tags[str(i)] for i in
                                                                                        chosen_ids if str(i) in done_tags})
                                            if isinstance((ss.datasets.get(t) or {}).get("one_crop"), dict)), None)
                            st.markdown(":orange[The selected tasks of "
                                        + ", ".join(f"{m['field'] or '(no field)'} {m['year'] or ''}".strip() for m in mix)
                                        + " carry more than one crop label]",
                                        help="Off, each crop becomes its own file. On, they become one file read as the "
                                             "crop chosen, and every file, record and report of it says which tasks were "
                                             "logged with another crop.")
                            st.dataframe(pd.DataFrame([{"crop label": u.crop or "(none)", "task": u.label,
                                                        "start": u.start, "end": u.end, "records": int(u.n_records or 0)}
                                                       for m in mix for u in m["units"]]),
                                         hide_index=True, key=f"mix_{CK}_{n_ex}",
                                         column_config={"task": st.column_config.TextColumn("task", width="large")})
                            prods = list(si.SMS_PRODUCTS)
                            p0 = (prev_oc or {}).get("product")
                            p0 = p0 if p0 in prods else one_crop_default(mix)
                            with st.container(horizontal=True):
                                on = st.checkbox("Read the selected tasks as one crop", value=bool(prev_oc),
                                                 key=f"onecrop_{CK}",
                                                 help="As the command line's --allow-mixed --product: the tasks are "
                                                      "decoded and imported together with this crop's values.")
                                prod = st.selectbox("Crop / product", prods, index=prods.index(p0), key=f"onecrop_p_{CK}",
                                                    disabled=not on, label_visibility="collapsed")
                            if on:
                                one_crop = prod
                        with st.container(key="run_go"):
                            go = st.button(f"Extract {len(groups)} file" + ("s" if len(groups) != 1 else "") if groups
                                           else "Extract", type="primary", icon=":material/file_export:",
                                           disabled=not chosen, key=f"extract_{CK}",
                                           help="Each field, season and crop becomes a file.")
                        if go:
                            opts = dataclasses.replace(dflt)
                            done = {"log": [], "warnings": []}
                            with st.status("Extracting ...", expanded=True) as status:
                                try:
                                    made = extract(cand, chosen, opts, kw,
                                                   lambda m: (done["log"].append(str(m)), status.text(m)),
                                                   warn=lambda m: (done["warnings"].append(str(m)),
                                                                   st.warning(m, icon=":material/warning:")),
                                                   one_crop=one_crop)
                                    ss.datasets.update(made)
                                    again_l = reapply_after_extract(              # a custom import of a replaced file
                                        made, warn=lambda m: (done["warnings"].append(str(m)),
                                                              st.warning(m, icon=":material/warning:")))
                                    for m in again_l:
                                        done["log"].append(m)
                                        status.text(m)
                                    ss.active = next(iter(made), ss.active)
                                    # (the File picker above the steps follows ss.active on the run after this)
                                    save_current(quiet=True)
                                    done["label"] = (f"Extracted {len(made)} file(s): "
                                                     + ", ".join(f"{m['tag']} ({int(ss.datasets[m['tag']]['n']):,} "
                                                                 "readings)" for m in made.values())
                                                     + "".join(f"; {m}" for m in again_l))
                                    status.update(label=done["label"], state="complete", expanded=False)
                                    # the sidebar (this work, Save, the saved works) was drawn before the extraction:
                                    # the page is drawn again, with this extraction's account under the box (folded)
                                    ss[f"extract_done_{CK}"] = done
                                    ss[f"src_collapse_{CK}"] = True
                                    ss[f"extract_n_{CK}"] = n_ex + 1         # a new table, from its default
                                except ValueError as e:
                                    status.update(label="Extraction stopped", state="error")
                                    st.error(str(e), icon=":material/error:")
                                except Exception as e:                   # shown, never swallowed
                                    status.update(label="Extraction failed", state="error")
                                    st.exception(e)
                            if ss.get(f"extract_done_{CK}") is done:
                                st.rerun()
                    done = ss.pop(f"extract_done_{CK}", None)       # the extraction of the run before: under the box
                    if done:
                        with st.status(done["label"], state="complete", expanded=False):
                            for m in done["log"]:
                                st.text(m)
                        for m in done["warnings"]:
                            st.warning(m, icon=":material/warning:")
            else:
                # a point export is known by the file it comes from, not by its name: two exports with the same file name
                # (one per combine folder) are two files of the work, each with its own tag
                src = src_of(cand)
                existing = next((t for t, d in ss.datasets.items() if d.get("kind") == "export" and (
                    d.get("src") or os.path.normcase(os.path.abspath(str((d.get("sms_import") or {}).get("all_readings")
                                                                         or d.get("shp"))))) in
                    (src, os.path.normcase(os.path.abspath(cand["path"])))), None)
                if existing is None:
                    if cand.get("sections") and not cand.get("source_path"):
                        twins = [c for c in cands if c is not cand and c.get("kind") == "export" and
                                 os.path.basename(c.get("source_path") or c["path"]).lower()
                                 == os.path.basename(cand["path"]).lower()]
                        wd_sec = os.path.join(ss.workdir, "sections", key_of(src)) if twins else ss.workdir
                        with st.spinner("One point per header section: collapsing to one reading per combine and "
                                        "second ..."):
                            er.use_candidate(cand, wd_sec, log=ss.open_log.append)
                    tag = free_tag(er.candidate_tag(cand), src)
                    n0 = int(cand.get("n") or 0)
                    err_i = None
                    if cand.get("yield", True):
                        # SMS's default import, the file's default (step 2's Map 2); a failure opens the file as it is
                        try:
                            shp_i, n_i, rec = import_as_sms(cand["path"], tag, os.path.join(ss.workdir, "imported"),
                                                            crop=cand.get("crop"), monitor=cand.get("monitor_product"),
                                                            fmt=import_fmt(None, cand))
                        except Exception as e:
                            shp_i, n_i, rec, err_i = cand["path"], None, None, f"{type(e).__name__}: {e}"
                    else:
                        shp_i, n_i, rec = cand["path"], None, None
                    n_d = n_i if n_i is not None else n0
                    if not cand.get("yield", True):
                        imp_d = {"shp": shp_i, "n": n_d, **stamp(shp_i), "sms_import": None}
                    elif rec is None:
                        imp_d = {"shp": shp_i, "n": n_d, **stamp(shp_i), "sms_import": None, "error": err_i,
                                 "basis": export_import_basis_of(cand["path"], cand)}
                    else:
                        imp_d = {"shp": shp_i, "n": n_d, **stamp(shp_i), "sms_import": copy.deepcopy(rec),
                                 "basis": {"all_readings": cand["path"], "crop": rec.get("crop"),
                                           "monitor": copy.deepcopy(rec.get("monitor")), "fmt": rec.get("fmt")}}
                    base_name = os.path.basename(cand.get("source_path") or cand["path"])
                    same = [c for c in cands if c.get("kind") == "export" and c is not cand and
                            os.path.basename(c.get("source_path") or c["path"]).lower() == base_name.lower()]
                    ss.datasets[tag] = {"tag": tag, "shp": shp_i, "zip": None, "n": n_d,
                                        "kind": "export", "src": src,
                                        "label": (os.path.join(os.path.basename(os.path.dirname(src)), base_name) if same
                                                  else base_name),
                                        "op": cand.get("operation") or "harvest", "yield": bool(cand.get("yield", True)),
                                        "source": None, "report": None, "area_ac": None, "units": [],
                                        "sms_import": rec,
                                        "inputs_left_out": [str(w) for w in (cand.get("inputs_left_out") or [])],
                                        "import_default": imp_d, "import_mode": "as_is" if err_i else "default"}
                    save_current(quiet=True)             # listed in Saved works with its import from now on
                    existing = tag
                if ss.get("last_cand") != src:           # a new choice in the list: that file on screen
                    ss.last_cand = src
                    ss.active = existing
                    # (the File picker above the steps, drawn before this step, follows on the next run)
                    st.rerun()                           # the sidebar (this work, Save) is drawn again with the file
        DS = ss.datasets
        if not DS:
            # the next action: open the data, choose one of its datasets, or tick its units and Extract
            st.info("Choose the dataset to work on in the list above." if (cands and cand is None) else
                    "Tick the units to extract and click Extract: each field, season and crop becomes a file." if (
                        cand is not None and cand.get("kind") == "raw" and ss.units.get(cand["probe"].root)) else
                    "Open the data of a field: the raw map, the cleaning and the clean files follow in the next steps.",
                    icon=":material/arrow_upward:")
            away_files_block()                               # a work whose every file is set aside: the way out
            step_nav(1)
            return
        if ss.active not in DS:
            ss.active = next(iter(DS))
        D = DS[ss.active]
        away_files_block()
        if not D.get("shp") or not os.path.exists(D["shp"]):
            st.error(f"The points of this file are no longer at {D.get('shp')}: reconnect the drive or the folder they "
                     "were read from, or remove the file from this work.", icon=":material/error:")
            if st.button("Remove this file from the work", key=f"rm_file_{file_key(ss.active)}", icon=":material/delete:",
                         help="Its cleaning, boundary and grower's data go with it; the files in the work folder stay."):
                if D.get("src") and D.get("src") == ss.get("last_cand"):
                    ss.cands, ss.last_cand = None, None     # the list of step 1 would import the export again
                for d_ in (ss.datasets, ss.cleaned, ss.boundary, ss.grower, ss.a3set, ss.cfset, ss.small_area,
                           ss.plot_area, ss.imp_pending, ff()["use"], ff()["feature"]):
                    d_.pop(ss.active, None)
                drop_work_msg_file(ss.active)
                ss.active = next(iter(ss.datasets), None)
                save_current(quiet=True, even_empty=True)    # (its only file removed: saved with none)
                st.rerun()
            step_nav(1)
            return
        brand.rule()
        if len(DS) > 1:
            st.markdown(f"**{_md_text(ss.active)}** · the file on screen (the File picker above the steps changes it)")
        import_settings_box(ss.active, D)        # the plot boundary (input 4) sits with the field files above (0.4.3)
        step_nav(1)


# ------------------------------------------------------------------------------------------------ 2 raw map
# Step 2 (0.4.4): Map 1, every reading of the file for viewing (all_view: SMS's default import with the yield volume
# limits at 0 and 10,000 bu/ac), the readings the import settings of Map 2 leave out in their own colour; Map 2, the
# import in use, what the cleaning starts from (SMS's default import, or your import settings with what changed);
# each with the boxes that follow the attribute chosen and its import details; then the harvest replay of the readings
# in use (Play, zones, Edit points) and the data used as it is. Without every reading (no record of the import, the
# readings gone, a failed import) the first map is 0.4.3's (SMS's default import), or the one map of the data in use.
def step2_notes(D: dict, V0: dict, default_note):
    """The notes of a file under step 2's first map: the default's note, a point export of no known product, an
    Operations Center section export, the crops of the data (SMS's default import's record)."""
    if default_note:
        st.caption(f":orange[{default_note[0].upper() + default_note[1:]}.]")
    IM0 = V0.get("sms_import") or {}
    if IM0 and V0.get("yield", True) and unknown_point_product(IM0):
        st.warning(UNKNOWN_POINT_PRODUCT, icon=":material/warning:")
    if V0.get("yield", True) and from_section_export(D):
        st.info(OPS_SECTIONS_NOTICE, icon=":material/info:")
    if IM0.get("crops_note"):
        st.warning(IM0["crops_note"][0].upper() + IM0["crops_note"][1:] + ".", icon=":material/warning:")


def step2_details(V: dict, V0: dict, D: dict, df):
    """The details under step 2's first map, one compact line each: the header width as logged, the import record, the
    decoder's report, the attributes, the first records, the extracted points."""
    if V.get("yield", True):
        width_audit_box(df)
    import_details_box(V)
    decoder_report_box(V0, D)
    explorer_extras(V["shp"])
    if V0.get("zip"):
        download("Extracted points (.zip)", V0["zip"], "application/zip", key=f"dl_ext_{ss.active}",
                 help="Every decoded reading, before the import as SMS.")


def step2_raw():
    with st.container(border=True, key="oced_step_2"):
        msg = not_ready(2)
        if msg:
            not_ready_card(2, msg)
            return
        step_card(2, sub=file_sub())
        D = ss.datasets[ss.active]
        B_ = boundary_of(ss.active)
        default_note = DEFAULT_NOTE
        V0 = default_view(D)                                 # SMS's default import of the file
        if not V0.get("shp") or not os.path.exists(V0["shp"]):
            V0 = active_view(D)
        in_use0 = _norm_p(V0.get("shp")) == _norm_p(D.get("shp"))
        VA = all_view(ss.active, D)                          # every reading (None: a planter or sprayer file)
        has_all = bool(VA and VA.get("shp") and os.path.exists(VA["shp"]))
        why_all = (VA or {}).get("why") if not has_all else None
        # the lines over the maps of the imports: the field boundary and step 1's plot boundary (seen before cleaning)
        rings2, rings2_from, n_plots2, marks2 = plot_shown(ss.active) if V0.get("yield", True) else ([], None, 0, None)
        out2 = (list(B_["outline"]) if B_ else []) + ([] if marks2 else list(rings2))     # the plots: marks2
        rings_txt = (("The lines: the field boundary and" if B_ else "The lines:")
                     + f" the {n_plots2:,} polygon(s) of the plot boundary ({rings2_from}, step 1).") if rings2 else ""
        why_txt = (f"The map of every reading ({ALL_LIMITS_TEXT}) cannot be made: {why_all}." if why_all else "")
        # the maps of this tab, each with its navy title right before it (0.4.3): every reading, the data the cleaning
        # starts from, the harvest replay and the map of your edits by hand; numbered Map 1, Map 2 ... once more than
        # one is drawn, no title where no map follows (MapTitles)
        MT = MapTitles()
        if has_all or not (in_use0 and V0.get("yield", True)):
            V1 = VA if has_all else V0
            kind1, text1, help1 = all_badge(VA, D) if has_all else step1_badge(V0, D, ss.active)
            N1 = view_numbers(V1)
            if N1["located"]:
                MT.title(ALL_MAP_TITLE if has_all else "Raw data · " + RAW_MAP_WORDS.get(kind1, kind_word(kind1)))
            badge_line(kind1, text1, help1)
            if has_all:
                st.caption("Every reading of the file, for viewing only: SMS's default import with the min. yield "
                           f"volume at {ALL_MIN_YIELD:,.2f} bu/ac and the max. yield volume at {ALL_MAX_YIELD:,.2f} "
                           "bu/ac. The cleaning starts from Map 2.", help=ALL_HELP)
            elif why_txt:
                st.caption(why_txt)
            step2_notes(D, V0, default_note)
            slot1 = st.container()               # the strip, drawn once it is known whether the map under it is open
            sms_summary_line(V1.get("report"), V1.get("sms_import"))
            L = all_left(VA, D) if has_all else None
            mark = ({"rows": L["mask"], "fill": ALL_LEFT_FILL, "line": ALL_LEFT_LINE, "label": ALL_LEFT_LABEL,
                     "hover": "left out by the import settings of Map 2", "name": f"{ALL_LEFT_NAME} ({ALL_LEFT_HEX})"}
                    if (L and L["known"] and L["mask"] is not None and L["n"]) else None)
            key1 = f"raw_{key_of(V1['shp'])}"
            mb1 = None
            if not N1["located"]:
                # no reading to map (every yield below the min. yield volume, an export without points): step 1's import
                # settings can change the import
                no_map_warning(V1, kind1)
            else:
                dflt_attr = (("Yld_Vol_Dr" if "Yld_Vol_Dr" in N1["df"] else N1["det"].get("yield"))
                             if V1.get("yield", True) else (N1["op"]["rates"][0] if N1["op"]["rates"] else None))
                mb1 = map_box(key1, map_folded(ss.active))
                with mb1:
                    if mb1.open:
                        explorer(V1["shp"], key=key1, default=dflt_attr, outline=out2 or None, plots=marks2,
                                 height=520, extras=False, mark=mark,
                                 data="all readings (step 2)" if has_all else data_word(kind1),
                                 col_from=yield_sources(V1, N1["df"].columns))
            if L is not None:
                st.caption(all_left_caption(L, (D.get("sms_import") or {}).get("resolved") or {}))
            if rings_txt and N1["located"]:
                st.caption(rings_txt)
            with slot1:                                 # the boxes follow the attribute of the map while it is drawn
                data_strip(V1, "strip_1", map_key=key1 if (mb1 is not None and mb1.open) else None)
            step2_details(V1, V0, D, N1["df"])
            if V0.get("yield", True) and (has_all or import_view_shown(D)):
                ready_map_view(ss.active, D, V0, VA if has_all else None, outline=out2 or None, plots=marks2, maps=MT,
                               default_attr=ss.get(f"attr_{key1}"))
        else:
            # one map: the data in use (SMS's default import, or the import in use when the default is not at hand),
            # every reading not at hand (why_txt says why)
            def notes():
                if why_txt:
                    st.caption(why_txt)
                step2_notes(D, V0, default_note)
            ready_map_view(ss.active, D, V0, None, outline=out2 or None, plots=marks2, maps=MT, notes=notes, height=520,
                           after_map=rings_txt, key_prefix="raw")
            N0 = view_numbers(V0)
            if V0.get("yield", True):
                width_audit_box(N0["df"])
            decoder_report_box(V0, D)
            if V0.get("zip"):
                download("Extracted points (.zip)", V0["zip"], "application/zip", key=f"dl_ext_{ss.active}",
                         help="Every decoded reading, before the import as SMS.")
        D = ss.datasets[ss.active]
        df0 = read_points(D["shp"], mtime(D["shp"]))            # the import in use: what step 3 cleans
        n_located = located_in(df0)
        if n_located and D.get("yield", True):               # the harvest replay of the readings in use (replay_view.py)
            IE = import_edits_of(ss.active)
            if IE is None and (edits_of(ss.active) or {}).get("error"):
                st.error(f"The edits by hand of this file cannot be used: {edits_of(ss.active)['error']}",
                         icon=":material/error:")
            MT.title("Harvest replay · the data in use")
            replay_view.section(D["shp"], f"imp_{key_of(D['shp'])}", outline=B_["outline"] if B_ else None,
                                raw_root=lambda: _raw_root(D), title=ss.active, field=ss.active,
                                motion_from=lambda: _motion_source(D),
                                label="Play the harvest · zone map · edit points", edits=IE,
                                on_edits=(lambda K, _t=ss.active: _on_import_edits(K, _t)) if IE is not None else None,
                                field_zone=field_zone_map(), on_field_column=set_field_zone_column)
            without_cleaning_block(ss.active, D, V0, outline=B_["outline"] if B_ else None, maps=MT)
        step_nav(2)


# ------------------------------------------------------------------------------------------------ 3 cleaning
# Step 3: the import it starts from (with S0's minimum), the sequence, the settings (folded into one line once the
# file is cleaned), the field boundary (S1) and the grower's data of the file, the combine factor, Clean; then the strip
# of the result, the clean map under it (its statistics at its side) and the details in tabs.
def step3_cleaning():
    with st.container(border=True, key="oced_step_3"):
        msg = not_ready(3)
        if msg:
            not_ready_card(3, msg)
            return
        DS = ss.datasets
        tags = list(DS)
        D = DS[ss.active]
        df0 = read_points(D["shp"], mtime(D["shp"]))            # the import in use: what step 3 cleans
        OPX = operation_of(D["shp"], mtime(D["shp"]))
        IMPORT_PENDING = import_pending(ss.active)
        IS_Y = bool(D.get("yield", True))
        TK = file_key(ss.active)
        seam_box = None
        D0 = sms.DEFAULTS
        sub_n = f"{ss.active} · {tags.index(ss.active) + 1} of {len(tags)}" if len(tags) > 1 else ""
        C_prev = ss.cleaned.get(ss.active)
        folded = bool(C_prev) and os.path.exists(str(C_prev.get("shp") or ""))   # settings in one line after a cleaning
        MCH, mbasis = combines_of(df0) if IS_Y else ([], "")
        P0 = ss.get("smsset") or {}
        if IS_Y:
            step_card(3, "Cleaning: SMS 3-sigma", sub_n or "With the field boundary and the grower's data")
            f_order0 = P0.get("filter_order") if P0.get("filter_order") in sms.FILTER_ORDERS else D0["filter_order"]
            f_order = ss.get("filter_order") if ss.get("filter_order") in sms.FILTER_ORDERS else f_order0
            SI = sms.step_info(f_order)
            has_imp = import_min_yield(ss.active)[1]
            # None: the S0 of a cleaning that ran with no minimum (a work rebuilt from its cleaning record)
            min0 = P0.get("min_yield", D0["min_yield"])
            min0 = 0.0 if min0 is None else float(min0)
            min_kept = float(ss.get("min_yield_v", min0))   # step 3's own minimum (files not imported as SMS)
            starts_from_line(ss.active, D, None if has_imp else float(ss.get("min_yield", min_kept)), IMPORT_PENDING)
            st.caption(f"S0 import check → S1 clip → S2 swath → S3 {SI['S3']['attribute']} → S4 {SI['S4']['attribute']} "
                       "→ S5 dry yield", help=SEQ_HELP)
        else:
            step_card(3, "Cleaning: 3-sigma", sub_n or "With the field boundary")
            starts_from_line(ss.active, D)
            st.caption("S0 import check → S1 clip → 3-sigma per attribute", help=A3_SEQ_HELP)
        set_key = f"set_box_{TK}_{key_of(str(C_prev.get('at')) + '|' + str(mtime(C_prev['shp'])))}" if folded else None
        set_box = (st.expander("Settings · " + settings_summary(ss.active, IS_Y, P0, len(MCH)), key=set_key,
                               icon=":material/tune:") if folded else st.container())
        with set_box:
            if IS_Y:
                with st.container(key="method_panel"):
                    with st.container(horizontal=True, vertical_alignment="bottom"):
                        k_sd = st.number_input("k (SD)", 1.0, 6.0, float(P0.get("k_sd", D0["k_sd"])), 0.5, key="k_sd",
                                               help="Keep mean ± k standard deviations (3 = the 3-sigma of SMS).")
                        gm = list(sms.GROUP_MODES)
                        group_by = st.selectbox("Mean and SD per", gm, index=gm.index(P0.get("group_by", "auto")),
                                                key="group_by", format_func=GROUP_LABEL.get,
                                                help="auto: one mean and SD per combine over all its tasks and days (one "
                                                     "for the field when one combine cut it). task: each dataset (one "
                                                     "combine on one day). combine: one per combine. field: one for every "
                                                     "reading of the file.")
                        max_passes = st.number_input("Yield passes (max)", 1, 10,
                                                     int(P0.get("max_yield_passes", D0["max_yield_passes"])), 1,
                                                     key="max_passes",
                                                     help="Another yield pass runs while the SD falls by more than 25 %, "
                                                          "up to this many.")
                        if has_imp:
                            # S0 takes the import's minimum (the Starts-from line gives it): step 3's own minimum, which
                            # the files not imported as SMS take, stays as it was
                            min_yield = min_kept
                        else:
                            min_yield = st.number_input("S0 minimum (bu/ac)", 0.0, 50.0, min_kept, 1.0, key="min_yield",
                                                        on_change=_keep_min_yield,
                                                        help="S0 drops the readings below this (files not imported as "
                                                             "SMS).")
                    with st.container(horizontal=True):
                        clip = st.toggle("S1 Clip To Field Boundary", value=bool(P0.get("clip", D0["clip"])),
                                         key="t_clip", help="Needs the boundary of the file (below); a file without one "
                                                            "is not clipped.")
                        swath = st.toggle("S2 Optimize Swath Widths", value=bool(P0.get("swath", D0["swath"])),
                                          key="t_swath")
                        flt = {}
                        for fid in ("S3", "S4"):             # the two filters in the order chosen (keys unchanged)
                            a = SI[fid]["attribute"]
                            flt[a] = st.toggle(f"{fid} {a}", value=bool(P0.get(a, D0[a])),
                                               key="t_moist" if a == "moisture" else "t_speed")
                        yld = st.toggle("S5 dry yield", value=bool(P0.get("yield", D0["yield"])), key="t_yield")
                    with st.expander("More settings", type="compact", key="more_sms", icon=":material/tune:"):
                        with st.container(horizontal=True, vertical_alignment="bottom"):
                            fo_opts = list(sms.FILTER_ORDER_LABELS)
                            f_order = st.selectbox("Order of the filters", fo_opts, index=fo_opts.index(f_order0),
                                                   key="filter_order", format_func=sms.FILTER_ORDER_LABELS.get,
                                                   help="S3 and S4: moisture, then speed is the method. Speed, then "
                                                        "moisture repeats an SMS cleaning made in that earlier order.")
                            sc_opts = list(sms.SWATH_SCOPES)
                            sw_scope = st.selectbox("Optimize Swath Widths over", sc_opts,
                                                    index=sc_opts.index(P0.get("swath_scope") if P0.get("swath_scope")
                                                                        in sc_opts else D0["swath_scope"]),
                                                    key="swath_scope", format_func=SWATH_SCOPE_LABEL.get,
                                                    help="All combines: one SMS instance holds every combine, so a strip "
                                                         "one combine cut is overlap for the others (the default). Each "
                                                         "combine alone: one instance per combine. Not yet established "
                                                         "against SMS: keep the default unless you repeat such a "
                                                         "cleaning.")
                            bi_opts = list(sms.SWATH_BIASES)
                            sw_bias = st.selectbox("Lateral offset check", bi_opts,
                                                   index=bi_opts.index(P0.get("swath_bias") if P0.get("swath_bias")
                                                                       in bi_opts else D0["swath_bias"]),
                                                   key="swath_bias", format_func=SWATH_BIAS_LABEL.get,
                                                   help="A combine whose logged points sit beside the centre of the strip "
                                                        "it cut. Warn (the default): the warnings say so. Auto: the points "
                                                        "are moved back before S2 (not yet established against SMS). Off: "
                                                        "not measured.")
                            sw_passes = st.number_input("Optimize Swath Widths passes", 1, int(sms.SWATH_PASSES_MAX),
                                                        swath_passes_of(P0), 1, key="swath_passes",
                                                        help="1 (the default): Clip To Field Boundary and Optimize Swath "
                                                             "Widths run once. 2 or 3 repeat an SMS cleaning whose chain "
                                                             "had them that many times. Keep 1 unless you repeat such a "
                                                             "cleaning.")
                sset = {"k_sd": float(k_sd), "group_by": group_by, "max_yield_passes": int(max_passes),
                        "min_yield": float(min_yield), "clip": bool(clip), "swath": bool(swath),
                        "speed": bool(flt["speed"]), "moisture": bool(flt["moisture"]), "yield": bool(yld),
                        "filter_order": f_order, "swath_scope": sw_scope, "swath_bias": sw_bias,
                        "swath_passes": int(sw_passes)}
                ss.smsset = dict(sset)
            else:
                sset = a3_panel(ss.active, OPX, df0)
        clip = bool(sset.get("clip", True))     # (0.3.7: the boxes below stay open after a cleaning; only the method folds)
        # ---- the field boundary and the grower's data of the file on screen (each file keeps its own)
        c_b, c_g = st.columns(2, gap="medium")
        with c_b:
            with st.container(key=f"field_box_b_{TK}"):
                st.markdown("**Field boundary (S1)**")
                B = ss.boundary.get(ss.active)
                FBS = field_boundary_status(ss.active)        # the work's field boundary (step 1) for this file
                use_ = ff()["use"].get(ss.active)
                other_k = f"bnd_other_{TK}"
                own_input = False                             # the uploader / path / Use of this file's own boundary
                if use_ == "none" and not B:
                    st.info("No boundary for this file (the field boundary of step 1 is not used): every reading goes "
                            "into the cleaning. Give this file's own boundary below to clip it.",
                            icon=":material/crop_free:")
                    if FBS["FB"] and st.button("Use the field boundary of step 1", key=f"bnd_ff_back_{TK}",
                                               icon=":material/undo:"):
                        ff()["use"].pop(ss.active, None)
                        save_current(quiet=True)
                        st.rerun()
                    own_input = True
                elif not B and FBS["B"] and not ss.get(other_k):
                    RB = FBS["B"]
                    st.success(f"From step 1 (field boundary): {RB['name']} · "
                               + (f"{chosen_fields(RB)} · " if RB.get("feature") else f"{RB['n_polygons']} polygon(s) · ")
                               + f"{RB['area_ac']:,.2f} ac" + ("" if clip else " · S1 is off: not clipped"),
                               icon=":material/crop_free:")
                    st.caption(f"{100 * float(FBS['share'] or 0):.0f} % of this file's readings lie inside it (+ "
                               f"{er.AOI_BUFFER_M:g} m); every file of the work without its own boundary uses it.")
                    FBf = FBS["FB"]
                    if FBf.get("needs_choice") and FBf.get("fields"):
                        opts = [int(f["index"]) for f in FBf["fields"]]
                        lab = {int(f["index"]): f"{f['index']} · {f.get('name') or 'polygon ' + str(f['index'])} "
                                                f"({float(f.get('area_ac') or 0):,.2f} ac)" for f in FBf["fields"]}
                        sel = st.multiselect("The field boundary of step 1 holds several fields: "
                                             "which one is this field?",
                                             opts,
                                             default=[v for v in (FBS["feature"] or []) if v in opts],
                                             key=f"ff_feat_{TK}", format_func=lab.get, placeholder="choose the field ...",
                                             help="Chosen for this file: the polygon holding most of its readings. "
                                                  "Several polygons together = one field drawn in parts (their union).")
                        if sorted(sel) != sorted(FBS["feature"] or []):
                            ff()["feature"][ss.active] = [int(x) for x in sel]
                            save_current(quiet=True)
                            st.rerun()
                    if RB.get("is_plan"):
                        st.caption(":orange[Looks like a trial plan]",
                                   help="This file looks like a trial plan (plots): S1 clips to the plots, not to a "
                                        "field boundary. Give the field boundary to keep the alleys and the border.")
                    with st.container(horizontal=True):
                        if st.button("Use another for this file", key=f"bnd_ff_other_{TK}", icon=":material/edit:",
                                     help="This file gets its own boundary (it wins over the field boundary of "
                                          "step 1)."):
                            ss[other_k] = True
                            st.rerun()
                        if st.button("No boundary for this file", key=f"bnd_ff_none_{TK}", icon=":material/block:",
                                     help="This file is cleaned without the clip; the other files keep the field "
                                          "files' boundary."):
                            ff()["use"][ss.active] = "none"
                            save_current(quiet=True)
                            st.rerun()
                elif B:
                    if B["needs_choice"]:
                        st.info(f"{B['name']} · {len(B.get('fields') or [])} fields in one file",
                                icon=":material/crop_free:")
                    else:
                        st.success(f"{B['name']} · " + (f"{chosen_fields(B)} · " if B.get("feature")
                                                         else f"{B['n_polygons']} polygon(s) · ")
                                   + f"{B['area_ac']:,.2f} ac" + ("" if clip else " · S1 is off: not clipped"),
                                   icon=":material/crop_free:")
                    if B.get("fields") and (B["needs_choice"] or B.get("feature")):
                        opts = [int(f["index"]) for f in B["fields"]]
                        lab = {int(f["index"]): f"{f['index']} · {f.get('name') or 'polygon ' + str(f['index'])} "
                                                f"({float(f.get('area_ac') or 0):,.2f} ac)" for f in B["fields"]}
                        sel = st.multiselect("This file holds several fields: which one is this field?", opts,
                                             default=[v for v in (B.get("feature") or []) if v in opts],
                                             key=f"bnd_feat_{TK}", format_func=lab.get,
                                             placeholder="choose the field ...",
                                             help="Several polygons together = one field drawn in parts (their union).")
                        if sorted(sel) != sorted(B.get("feature") or []):
                            try:
                                if sel:
                                    nb = load_boundary(ss.active, ("path", B["path"]), feature=sel)
                                    nb["fields"] = nb["fields"] or B["fields"]
                                else:
                                    nb = dict(B, feature=None, needs_choice=True, outline=[])
                                ss.boundary[ss.active] = nb
                                st.rerun()
                            except ValueError as e:
                                st.error(str(e), icon=":material/error:")
                        if B["needs_choice"]:
                            st.warning("Choose the field: until then the file is cleaned without the clip.",
                                       icon=":material/warning:")
                    if B.get("is_plan"):
                        st.caption(":orange[Looks like a trial plan]",
                                   help="This file looks like a trial plan (plots): S1 clips to the plots, not to a "
                                        "field boundary. Give the field boundary to keep the alleys and the border.")
                    for w in B.get("warnings") or []:
                        st.caption(w)
                    if FBS["FB"]:
                        st.caption("This file's own boundary (the field boundary of step 1 is not used for it).")
                    with st.container(horizontal=True):
                        if FBS["FB"] and st.button("Back to the field boundary of step 1", key=f"bnd_ff_back2_{TK}",
                                                   icon=":material/undo:"):
                            ss.boundary.pop(ss.active, None)
                            ff()["use"].pop(ss.active, None)
                            save_current(quiet=True)
                            st.rerun()
                        if st.button("Remove the boundary", icon=":material/delete:", key=f"bnd_rm_{TK}",
                                     help="Then the field boundary of step 1 applies again, when there is one."):
                            ss.boundary.pop(ss.active, None)
                            if ff()["use"].get(ss.active) == "own":
                                ff()["use"].pop(ss.active, None)
                            st.rerun()
                else:
                    if FBS["FB"] and FBS["why"] in ("cover", "choice") and not ss.get(other_k):
                        st.info((f"The field boundary of step 1 holds {100 * float(FBS['share'] or 0):.2f} % of this "
                                 "file's readings: not used for it (another field?). Give this file's own boundary."
                                 if FBS["why"] == "cover" else
                                 "The field boundary of step 1 holds several fields and none is chosen for this file: "
                                 "choose it, or give this file's own boundary."), icon=":material/crop_free:")
                        if FBS["why"] == "choice":
                            FBf = FBS["FB"]
                            opts = [int(f["index"]) for f in FBf.get("fields") or []]
                            lab = {int(f["index"]): f"{f['index']} · {f.get('name') or 'polygon ' + str(f['index'])}"
                                   for f in FBf.get("fields") or []}
                            sel = st.multiselect("Which one is this field?", opts, default=[], key=f"ff_feat0_{TK}",
                                                 format_func=lab.get, placeholder="choose the field ...")
                            if sel:
                                ff()["feature"][ss.active] = [int(x) for x in sel]
                                save_current(quiet=True)
                                st.rerun()
                    elif ss.get(other_k) and FBS["FB"]:
                        st.caption("This file's own boundary: give it below.")
                        if st.button("Back to the field boundary of step 1", key=f"bnd_ff_back3_{TK}",
                                     icon=":material/undo:"):
                            ss.pop(other_k, None)
                            st.rerun()
                    own_input = True
                if own_input:
                    bup_k = f"bnd_up_{TK}_{int(ss.get('up_nonce') or 0)}"
                    bup = held_uploader("Boundary file", bup_k, type=BOUNDARY_TYPES,
                                        help="A .zip (a shapefile or an SMS 'Boundaries' export), the .shp + .shx "
                                             "+ .dbf + .prj of a shapefile, a .geojson, .gpkg, .kml or .kmz. "
                                             "Without a boundary S1 is skipped and every reading of the file goes "
                                             "into the cleaning.")
                    with st.container(horizontal=True, vertical_alignment="bottom"):
                        bpath = st.text_input("or a file on this computer", key=f"bnd_path_{TK}",
                                              placeholder=r"C:\...\field boundary.zip")
                        use_b = st.button("Use", type="primary", icon=":material/crop_free:", key=f"bnd_use_{TK}")
                    if use_b:
                        if not bup and not (bpath or "").strip():
                            st.toast("Upload a boundary file or type its path first", icon=":material/info:")
                        elif held_and_path(bup_k, bpath):     # a file waiting and a path typed: neither is guessed
                            st.toast(held_path_msg("this file's own boundary", "Use"), icon=":material/warning:")
                        else:
                            try:
                                ss.boundary[ss.active] = load_boundary(ss.active, ("upload", bup) if bup
                                                                       else ("path", bpath))
                                if FBS["FB"]:
                                    ff()["use"][ss.active] = "own"
                                else:                        # (a 'none' left from before: the own boundary applies)
                                    ff()["use"].pop(ss.active, None)
                                ss.pop(other_k, None)
                                drop_held(bup_k)             # used: not offered again
                                save_current(quiet=True)
                                st.rerun()
                            except ValueError as e:
                                st.error(str(e), icon=":material/error:")
                            except Exception as e:                       # shown, never swallowed
                                st.exception(e)
        with c_g:
            if not IS_Y:
                with st.container(key=f"field_box_g_{TK}"):
                    st.markdown("**What the file is**", help="Recognised from the column names. The grower's data "
                                                             "(total weight, moisture, bushel weight) apply to harvest "
                                                             "files.")
                    rows_i = [("Operation", OPX["label"]),
                              ("Applied rate", ", ".join(OPX["rates"]) or "none found (choose the attributes at the left)"),
                              ("Target rate", ", ".join(OPX["targets"]) or "-"), ("Speed", OPX["speed"] or "-"),
                              ("Machine", OPX["machine"] or "-"), ("Dataset", OPX["dataset"] or "-")]
                    if OPX["product"]:
                        pv = df0[OPX["product"]].astype(str).replace({"": np.nan, "nan": np.nan}).dropna().unique()
                        rows_i.append(("Product", ", ".join(map(str, pv[:5])) + (f" … ({len(pv)})" if len(pv) > 5
                                                                                 else "")))
                    st.dataframe(pd.DataFrame(rows_i, columns=["", "in this file"]), hide_index=True)
            else:
                G0 = ss.grower.get(ss.active) or {}
                # the optional numbers are drawn from their key with value=None, seeded once from ss.grower (seed_key;
                # again after a change of step): drawn with value=G0[...], an emptied box took the value back (0.3.8)
                with st.expander("Grower's weight · optional", key=f"gw_box_{TK}", expanded=bool(G0.get("weight")),
                                 icon=":material/scale:"):
                    # the weight box on its own row, the Unit under it: beside the Unit (about 300 px) the box was
                    # squeezed to a few digits in a two-column layout (0.4.0); the box's +/- buttons are hidden by CSS
                    g_unit_prev = ss.get(f"gw_u_{TK}", G0.get("unit") or "lb")
                    per_ac = g_unit_prev == "bu/ac"
                    seed_key(f"gw_w_{TK}", G0.get("weight"))
                    # two decimals in every unit (four in t), and a step of that size: the weight is shown as typed
                    # (4,451.50, not 4452) and decimals can be typed (0.4.0)
                    g_w = st.number_input("Yield of the field" if per_ac else "Total weight of the field", 0.0,
                                          1e12, value=None, step=grower_weight_step(g_unit_prev),
                                          key=f"gw_w_{TK}", format=grower_weight_format(g_unit_prev),
                                          placeholder="optional",
                                          help="What the grower got for this field (scale tickets or the grain "
                                               "cart), as written, in the unit below; bu/ac when the grower gives "
                                               "the yield per acre (it is made a total with the acres).")
                    g_unit = st.segmented_control("Unit", list(er.TICKET_UNITS), default=G0.get("unit") or "lb",
                                                  required=True, key=f"gw_u_{TK}",
                                                  format_func=TICKET_UNIT_LABEL.get)
                    B_g = boundary_of(ss.active)
                    # the boundary's acres only when S1 clips to it: with the clip off the monitor total is the whole
                    # file's, and the engine then takes the area harvested
                    B_c = B_g if (B_g and clip) else None
                    g_area = None
                    if g_unit == "bu/ac":
                        ph = (f"empty = the boundary, {B_c['area_ac']:,.2f} ac" if B_c else
                              "empty = the area harvested (every strip once)"
                              + (" - S1 is off: type the grower's acres" if B_g else ""))
                        seed_key(f"gw_a_{TK}", G0.get("area_ac"))
                        g_area = st.number_input("Acres the yield is over", 0.0, 1e7, value=None,
                                                 step=1.0, key=f"gw_a_{TK}", format="%.2f", placeholder=ph,
                                                 help="The grower's acres for this yield. Empty: the field "
                                                      "boundary's area; without a boundary or with the clip off, the "
                                                      "area harvested, every strip once. bu/ac x acres = the "
                                                      "grower's total in bushels.")
                    with st.container(horizontal=True, vertical_alignment="bottom"):
                        g_basis = st.segmented_control("Weighed", ["wet", "dry"],
                                                       default=G0.get("basis") or GROWER_BASIS_DEFAULT,
                                                       required=True, key=f"gw_b_{TK}",
                                                       format_func={"wet": "As delivered (wet)",
                                                                    "dry": "At the standard moisture"}.get,
                                                       help="As delivered: compared with the monitor's wet total (or, "
                                                            "with the grain moisture, brought to the standard "
                                                            "moisture, one-sided: grain drier than the standard stays "
                                                            "as weighed). At the standard moisture: compared with the "
                                                            "file's dry total.")
                        seed_key(f"gw_m_{TK}", G0.get("moisture"))
                        g_m = st.number_input("Grain moisture (%)", 0.0, 60.0, value=None, step=0.1,
                                              key=f"gw_m_{TK}", placeholder="optional", disabled=g_basis != "wet",
                                              help="The moisture of the grain the grower weighed: the weight is "
                                                   "brought to the standard moisture and compared with the "
                                                   "monitor's dry total.")
                        seed_key(f"gw_tw_{TK}", G0.get("test_weight"))
                        g_tw = st.number_input("Bushel weight (lb/bu)", 1.0, 100.0, value=None,
                                               step=0.1, key=f"gw_tw_{TK}", placeholder="optional",
                                               help="The weight of the grower's bushel. A weight in lb, kg or t is "
                                                    "compared as a mass, in the file's bushels: this value is then "
                                                    "only reported. Bushels (bu, bu/ac) use it only when you say "
                                                    "below that they are bushels of this weight.")
                    g_bush = G0.get("bushels") or "given"
                    if g_unit in ("bu", "bu/ac") and g_tw:
                        g_bush = st.segmented_control("The grower's bushels are", list(GROWER_BUSHELS),
                                                      default=G0.get("bushels") or "given", required=True,
                                                      key=f"gw_bu_{TK}", format_func=GROWER_BUSHELS.get,
                                                      help="As given: trade bushels (an elevator's weight / its "
                                                           "standard bushel), compared as they are. Bushels of the "
                                                           "bushel weight above: measured by volume, so converted "
                                                           "through its mass (bu x that weight / the file's bushel "
                                                           "weight).") or "given"
                    g_use = st.segmented_control("Use it to", list(GROWER_USE),
                                                 default=G0.get("use") or "validate", required=True,
                                                 key=f"gw_use_{TK}", format_func=GROWER_USE.get, disabled=not g_w,
                                                 help="Validate: the monitor's total against the grower's, L = "
                                                      "grower / monitor and a verdict; the clean file does not "
                                                      "change. Adjust: also Yld_Level = the dry yield x the combine "
                                                      "factor x L in the clean file, and the weight may confirm a "
                                                      "combine factor above the max; the monitor's columns stay as "
                                                      "logged.")
                    with st.expander("More", type="compact", key=f"gw_more_{TK}"):
                        with st.container(horizontal=True, vertical_alignment="bottom"):
                            crops = [None] + sorted(common.CROPS)
                            g_crop = st.selectbox("Crop", crops, index=crops.index(G0.get("crop"))
                                                  if G0.get("crop") in crops else 0, key=f"gw_c_{TK}",
                                                  format_func=lambda c: "from the file" if c is None else c,
                                                  help="For the standard moisture and the crop's bushel weight when "
                                                       "the file does not give them.")
                            seed_key(f"gw_sm_{TK}", G0.get("std_moisture"))
                            g_sm = st.number_input("Standard moisture (%)", 0.0, 40.0, value=None,
                                                   step=0.5, key=f"gw_sm_{TK}", placeholder="decoder / crop table")
                            bf_opts = list(BUSHEL_FROM_LABEL)
                            g_bf = st.selectbox("Bushel of the monitor's total", bf_opts,
                                                index=bf_opts.index(G0.get("bushel_from") if G0.get("bushel_from")
                                                                    in bf_opts else "file"),
                                                key=f"gw_bf_{TK}", format_func=BUSHEL_FROM_LABEL.get,
                                                help="The file's (the default): its own wet mass / wet volume, the "
                                                     "bushel the monitor's volume columns are in. The declared one: "
                                                     "the import's weight to volume, else the crop table, for a file "
                                                     "whose mass column is not in lb/ac (the cleaning warns when the "
                                                     "two differ by more than 0.5 %).")
                    ss.grower[ss.active] = {"weight": float(g_w) if g_w else None, "unit": g_unit or "lb",
                                            "basis": g_basis or GROWER_BASIS_DEFAULT,
                                            "moisture": g_m if g_basis == "wet" else None,
                                            "test_weight": g_tw, "crop": g_crop, "std_moisture": g_sm,
                                            "use": g_use or "validate", "area_ac": g_area or None,
                                            "bushels": g_bush if (g_unit in ("bu", "bu/ac") and g_tw) else None,
                                            "bushel_from": g_bf if g_bf != "file" else None}
                    T_ = grower_ticket(ss.grower[ss.active])
                    if T_ is not None:
                        try:
                            conv = er.ticket_conversion(T_, test_weight=settings_of(ss.active, sset).get(
                                "test_weight_lb_bu"), shp=D["shp"], crop=g_crop,
                                area_ac=(B_c["area_ac"] if B_c else None), area_source="the field boundary")
                        except ValueError as e:
                            conv = {"error": str(e), "text": str(e)}
                        if conv.get("error"):
                            st.warning(f"{er.ticket_label(T_)}: {conv['error']}", icon=":material/warning:")
                        else:
                            # the totals in one line (a yield per acre: over its acres first), the rest behind "?"
                            per_ac_ = (f"x {float(conv['area_ac']):,.2f} ac "
                                       if T_.get("unit") == "bu/ac" and conv.get("area_ac") else "")
                            short = (f"{per_ac_}= {conv['lb']:,.2f} lb · {conv['bu']:,.2f} bu at "
                                     f"{float(conv['test_weight']):.2f} lb/bu"
                                     if (conv.get("lb") is not None and conv.get("bu") is not None
                                         and conv.get("test_weight")) else conv["text"])
                            st.caption(short, help=f"{er.ticket_label(T_)} {conv['text']}"
                                       + (f"; {T_['moisture_pct']:g} % grain moisture"
                                          if T_["moisture_pct"] is not None else "")
                                       + ("; weighed as delivered." if T_["basis"] == "wet" else
                                          "; at the standard moisture.")
                                       + (f" The grower's bushel weight {float(g_tw):.2f} lb/bu is reported, not "
                                          "used: the weight is compared as a mass."
                                          if (g_tw and g_unit in ("lb", "kg", "t")) else ""))
        # ---- several combines: the combine factor, switched on by the user, beside the passes side by side
        if IS_Y:
            CF0 = combine_settings(ss.active)
            if len(MCH) < 2:
                st.caption("One combine: no combine factor.",
                           help=(f"Read from {mbasis}." if mbasis.startswith("the ") else
                                 mbasis[:1].upper() + mbasis[1:] + ".") + " A combine factor needs two combines or "
                                                                          "more.")
                cf_on, cf_m, cf_ref, cf_max, cf_tc = (False, CF0["method"], CF0["reference"], CF0["max_pct"],
                                                      CF0["ticket_confirms"])
            else:
                with st.container(key=f"field_box_m_{TK}"):
                    st.markdown(f"**Combine factor** · {len(MCH)} combines",
                                help=f"The combines from {mbasis}, with their readings and mean dry yield in the table. "
                                     "Off by default: you decide, from the passes side by side at the right.")
                    c_l, c_r = st.columns([1, 1.15], gap="medium")
                    with c_l:
                        cf_on = st.toggle("Apply the combine factor", value=CF0["on"], key=f"cf_on_{TK}",
                                          help="It runs after the 3-sigma steps on the kept readings and applies a "
                                               "factor to a combine only where the passes side by side prove it "
                                               "(Yld_Harm = the cleaned yield x the factor).")
                        cf_m_now = ss.get(f"cf_m_{TK}") if ss.get(f"cf_m_{TK}") in CF_HELP else CF0["method"]
                        cf_m = st.segmented_control("How to compute the factor", CF_METHODS, default=CF0["method"],
                                                    required=True, key=f"cf_m_{TK}", format_func=CF_LABEL.get,
                                                    disabled=not cf_on, help=CF_HELP[cf_m_now]) or "auto"
                        names_m = [r["combine"] for r in MCH]
                        with st.container(horizontal=True, vertical_alignment="bottom"):
                            refs = ["auto"] + names_m
                            cf_ref = st.selectbox("Reference combine", refs,
                                                  index=refs.index(CF0["reference"]) if CF0["reference"] in refs else 0,
                                                  key=f"cf_ref_{TK}", disabled=not cf_on,
                                                  format_func=lambda m: "auto (the most kept readings)" if m == "auto"
                                                  else m)
                            cf_max = st.number_input("Max factor (%)", 1.0, 50.0, CF0["max_pct"], 1.0,
                                                     key=f"cf_max_{TK}", disabled=not cf_on,
                                                     help="A proven difference larger than this is reported but not "
                                                          "applied, unless the grower's weight confirms it (with "
                                                          "'Validate and adjust the yields' only).")
                        # 'Validate only' changes nothing in the clean file: the weight then confirms no factor (the
                        # engine reports the factor it would confirm)
                        g_use_now = ss.get(f"gw_use_{TK}") or (ss.grower.get(ss.active) or {}).get("use") or "validate"
                        cf_tc = st.toggle("The grower's weight may confirm a factor above the max",
                                          value=CF0["ticket_confirms"], key=f"cf_tc_{TK}", disabled=not cf_on,
                                          help="With 'Validate and adjust the yields': applied when the monitor total "
                                               "with the factor closes with the grower's weight (within 1 %) and "
                                               "without it does not (more than 3 %). With 'Validate only' the weight "
                                               "confirms nothing; the Combines tab says which factor it would "
                                               "confirm.")
                        if cf_on and cf_tc and g_use_now != "adjust":
                            st.caption("Validate only: the grower's weight confirms no factor (it is compared, never "
                                       "applied).")
                        st.dataframe(pd.DataFrame(MCH), hide_index=True,
                                     column_config={"readings": st.column_config.NumberColumn(format="%d"),
                                                    "mean dry yield (bu/ac)": st.column_config.NumberColumn(
                                                        format="%.2f")})
                    with c_r:
                        seam_box = st.container()        # filled after the cleaning of this run (below)
            ss.cfset[ss.active] = {"on": bool(cf_on) and len(MCH) >= 2, "method": cf_m, "reference": cf_ref,
                                   "max_pct": float(cf_max), "ticket_confirms": bool(cf_tc)}
        save_requested()                     # Save: every setting of the file on screen is read in this run by now
        EDS = edits_of(ss.active) if D.get("yield", True) else None
        if EDS and not EDS.get("error"):
            st.caption(f":material/edit: Edits by hand for this file: {len(EDS.get('remove') or []):,} reading(s) removed "
                       f"and {len(EDS.get('keep') or []):,} kept by hand (step 4, Clean map): every cleaning of this "
                       "file applies them.")
        if has_crs(D["shp"], mtime(D["shp"])) is False:  # said before Clean, which would refuse it
            st.warning(NO_PRJ_LINE, icon=":material/warning:")
        many = False
        with st.container(horizontal=True, key="run_go_box"):
            with st.container(key="run_go_2"):
                one = st.button(f"Clean {ss.active}", type="primary", icon=":material/cleaning_services:", key="clean_one")
            if len(DS) > 1:
                many = st.button(f"Clean all {len(DS)} files", icon=":material/done_all:", key="clean_all",
                                 help="Each file with its own import, boundary and grower's data.")
        todo = [ss.active] if one else (list(DS) if many else [])
        if not todo and ss.get("reprocess") == ss.active:              # the replay's marks, or 'Remove all edits'
            ss.pop("reprocess", None)
            todo = [ss.active]
        run_cleanings(todo, sset)
        if seam_box is not None:
            with seam_box:
                seams_panel(ss.cleaned.get(ss.active))
        C = ss.cleaned.get(ss.active)
        if C and not os.path.exists(C["shp"]):
            st.warning(f"The clean shapefile of this file is no longer at {C['shp']}: clean it again.",
                       icon=":material/sync_problem:")
        if C and os.path.exists(C["shp"]):
            R = C["R"]
            A3 = C.get("kind") == "a3"
            if C.get("clean_again"):
                st.warning(f"This cleaning was {C['clean_again']}" if C["clean_again"].startswith("made by") else
                           f"This cleaning: {C['clean_again']}", icon=":material/sync_problem:")
            if C.get("config") != file_config(ss.active, sset):
                st.warning("The settings, the boundary or the grower's data changed since this file was cleaned: clean it "
                           "again to apply them.", icon=":material/sync_problem:")
            M3 = R.get("sms3sigma") or {}
            L = R.get("level") or {}
            CL = L.get("closure") or {}
            # ---- the strip of the result, the clean map right under it (its statistics at its side)
            result_strip(ss.active, C)
            if edits_line(R):
                st.warning(edits_line(R), icon=":material/edit:")
            cols_clean = read_points(C["shp"], mtime(C["shp"])).columns
            ycol0 = (R.get("columns") or {}).get("yield") or "Yld_Vol_Dr"
            ycol0 = ycol0 if ycol0 in cols_clean else ("Yld_Vol_Dr" if "Yld_Vol_Dr" in cols_clean else None)
            corr = None if A3 else corrected_column(C, cols_clean, ycol0)
            # the maps of this tab, each with its navy title (0.4.3): the clean map, and the removed points in the tab
            # of that name; Map 1, Map 2 when both are drawn (MapTitles)
            MT = MapTitles()
            MT.title("Clean map · after the 3-sigma cleaning")
            explorer(C["shp"], key=f"clean_{key_of(C['shp'])}", height=520, default=(R["main"] if A3 else ycol0),
                     base_for={corr[0]: ycol0} if (corr and ycol0) else None,
                     labels={corr[0]: f"Final yield ({corr[0]})"} if corr else None,
                     col_help={corr[0]: corr[1]} if corr else None,
                     outline=C["boundary"]["outline"] if C.get("boundary") else None, extras=False,
                     data="clean (step 3)")
            if edits_line(R):
                st.caption(f"The clean map includes the edits by hand ({me.title_label(R).lower()}).")
            # ---- the details, in tabs
            RM = R.get("machines") if not A3 else None
            tab_names = ((["Yield path"] if not A3 else []) + ["Steps", "Limits", "Removed points"]
                         + (["Grower's data"] if L else []) + (["Combines"] if RM else []))
            tabs_ = dict(zip(tab_names, st.tabs(tab_names, key="res_tab")))
            if not A3:
                with tabs_["Yield path"]:
                    yield_path_box(ss.active, C)
                    eff_ = step_effects(ss.active, C)
                    if eff_:
                        st.markdown("**How each step moved the dry yield** (bu/ac)",
                                    help="How much the mean (SMS Edit Legend) or the average (SMS summary, total / area) "
                                         "moved when each step removed its readings; together they make the cleaning's "
                                         "change. S2 also narrows the overlapping strips: their bu/ac rise, their area "
                                         "falls.")
                        st.dataframe(pd.DataFrame([{"step": e["label"], "readings removed": e["removed"],
                                                    "mean after": e["mean"], "change of the mean": e["d_mean"],
                                                    "average after (SMS)": e["avg"], "change of the average": e["d_avg"]}
                                                   for e in eff_]), hide_index=True,
                                     column_config={"readings removed": st.column_config.NumberColumn(format="%d"),
                                                    "mean after": st.column_config.NumberColumn(format="%.2f"),
                                                    "change of the mean": st.column_config.NumberColumn(format="%+.2f"),
                                                    "average after (SMS)": st.column_config.NumberColumn(format="%.2f"),
                                                    "change of the average": st.column_config.NumberColumn(
                                                        format="%+.2f")})
            with tabs_["Steps"]:
                st.markdown("**The steps of this cleaning**",
                            help=("S1 runs first here: the readings outside the boundary are set aside before S0, so the "
                                  "monitor total that the grower's weight is compared with is the field's. SMS clips "
                                  "after its import check; the points kept are the same.")
                            if (C.get("boundary") and not A3) else None)
                steps_df = pd.DataFrame(R["cascade"])[["filter", "name", "on", "criterion", "removed", "remaining"]]
                if not A3:                               # a negative 3-sigma lower limit: the import minimum in force
                    steps_df["criterion"] = [lshow.criterion_shown(R, r) for r in R["cascade"]]
                pre = R.get("pre_steps") or []
                if pre:
                    # the clip runs first (the readings outside the boundary are set aside before S0); the engine's own
                    # S1 then finds nothing left outside, so its empty row goes
                    steps_df = steps_df[~((steps_df["filter"] == "S1") & (steps_df["removed"] == 0))]
                    tol_m = ((R.get("sms3sigma") or {}).get("clip") or {}).get("edge_tolerance_m")
                    if tol_m is None:                    # a cleaning saved before the record named its tolerance
                        tol_m = (R.get("aoi") or {}).get("buffer_m")
                    tol_txt = "" if tol_m is None else f" ({sms.edge_rule_text(tol_m)})"
                    steps_df = pd.concat([pd.DataFrame([{"filter": "S1", "name": "Clip To Field Boundary", "on": True,
                                                         "criterion": "outside the field boundary" + tol_txt,
                                                         "removed": p["removed"], "remaining": p["remaining"]}
                                                        for p in pre]), steps_df], ignore_index=True)
                # the numbers before the long criterion, which wraps in its own width (rows taller than 4rem wrap)
                st.dataframe(steps_df[["filter", "name", "on", "removed", "remaining", "criterion"]], hide_index=True,
                             row_height=66, column_config={"filter": st.column_config.TextColumn(width=50),
                                                           "name": st.column_config.TextColumn(width=190),
                                                           "on": st.column_config.CheckboxColumn(width=40),
                                                           "removed": st.column_config.NumberColumn(width=80),
                                                           "remaining": st.column_config.NumberColumn(width=90),
                                                           "criterion": st.column_config.TextColumn(width=440)})
                if not A3:
                    sw = M3.get("swath") or {}
                    bias = {str(k): float(v) for k, v in (sw.get("lateral_bias_ft") or {}).items() if v is not None}
                    moved = {str(k): float(v) for k, v in (sw.get("lateral_bias_moved_ft") or {}).items() if v}
                    n_sp = int(sw.get("swath_passes") or 1)
                    st.caption(" · ".join(x for x in (
                        f"S1 clipped {clipped_of(C):,}" if C.get("boundary") else "",
                        f"S2 narrowed {int(sw.get('n_narrowed') or 0):,}" + (f" over {sw['scope']}" if sw.get("scope")
                                                                              else ""),
                        f"{n_sp} passes of Clip + Optimize Swath Widths" if n_sp > 1 else "") if x),
                        help="S2 narrows the readings whose strip overlapped ground already cut to the new strip and "
                             "scales their per-area values (mass kept)."
                             + (f" Order of the readings: {sw['order']}." if sw.get("order") else "")
                             + (" Lateral offset of the logged points from the centre of the strip cut: "
                                + ", ".join(f"{k} {v:+.2f} ft" for k, v in bias.items()) + "." if bias else "")
                             + (" Moved back before S2: " + ", ".join(f"{k} {v:+.2f} ft" for k, v in moved.items())
                                + "." if moved else ""))
                # the other warnings of the cleaning (S2's lateral offset, readings without a value, a file too spread
                # out ...); the grower's weight and the limits tabs show theirs
                W_ = [w for w in R.get("warnings") or [] if str(w).startswith("input: ") or not (
                    "ticket" in w.lower() or "level" in w.lower() or "group" in w.lower() or "S5a" in w)]
                # the decoder's own warnings are shown once, under 'What the decoder reported' of step 2
                W_dec = [w for w in W_ if str(w).startswith("decoder: ")] if D.get("report") else []
                for w in W_:
                    if w not in W_dec:
                        st.warning(w, icon=":material/warning:")
                if W_dec:
                    st.caption(f"The decoder's {len(W_dec)} warning(s) are under 'What the decoder reported' (step 2).")
            with tabs_["Limits"]:
                steps = R.get("steps") if A3 else ((R.get("sms3sigma") or {}).get("steps") or [])
                if steps:
                    lim_df, lim_shown = limits_frame(steps, R, applied=A3)
                    st.markdown("**Limits per step**",
                                help="Mean and SD of the points still alive before each step, and the limits typed into "
                                     "Filter Data (mean ± k SD, rounded to 2 decimals); a reading without a value of the "
                                     "attribute is not removed by that step. When mean - k SD of the dry yield is "
                                     "negative, nothing is cut below: the low limit shown is the import minimum, the "
                                     "lowest dry yield the import let in."
                                     + (" The mean, SD and SD after are shown as SMS's Edit Legend shows them (3 "
                                        "decimals below 10, 2 from 10 up), and the limits were computed from these "
                                        "values, as you would type them from the screen: every limit can be computed "
                                        "again from its row, and the SD drop is the drop of the SDs shown."
                                        if lim_shown else ""))
                    grp = str(((R if A3 else (R.get("sms3sigma") or {})).get("grouping") or {}).get("rule", ""))
                    st.caption(("Grouping: " + grp if grp else "")
                               + (("; " if grp else "") + "order of the filters: "
                                  + str(sms.FILTER_ORDER_LABELS.get(step_order(R), step_order(R))) if not A3 else "")
                               + (("; " if (grp or not A3) else "") + "mean and SD as SMS shows them; the limits "
                                  "are computed from them" if lim_shown else ""))
                    lo_cfg = (st.column_config.TextColumn("low") if lim_df.get("lo") is not None
                              and lim_df["lo"].dtype == object else st.column_config.NumberColumn("low", format="%.2f"))
                    num_cfg = (st.column_config.TextColumn if lim_shown
                               else lambda *a, **kw: st.column_config.NumberColumn(*a, format="%.3f", **kw))
                    st.dataframe(lim_df, hide_index=True,
                                 column_config={"mean": num_cfg("mean"),
                                                "sd": num_cfg("SD"),
                                                "sd_after": num_cfg("SD after"),
                                                "lo": lo_cfg,
                                                "hi": st.column_config.NumberColumn("high", format="%.2f"),
                                                "sd_drop_pct": (st.column_config.TextColumn("SD drop %") if lim_shown
                                                                else st.column_config.NumberColumn("SD drop %",
                                                                                                   format="%.2f")),
                                                "no_value": st.column_config.NumberColumn(
                                                    "without a value (kept by this step)", format="%d")})
                    IMX = None if A3 else (R.get("sms3sigma") or {}).get("import_max")
                    if IMX and IMX.get("groups"):
                        mx_txt = ("no maximum" if IMX.get("max_yield") is None else
                                  f"{float(IMX['max_yield']):,.2f} bu/ac")
                        src_txt = SOURCE_LABEL.get(str(IMX.get("max_yield_source")), IMX.get("max_yield_source")) or ""
                        st.markdown(f"**Import maximum {mx_txt}**" + (f" ({src_txt})" if src_txt else "")
                                    + f"; left out at import: {int(IMX.get('left_out') or 0):,}",
                                    help="Next to each group's S5a: the readings the import's maximum left out before the "
                                         "cleaning. A maximum below the S5a high limit cut readings the 3-sigma step would "
                                         "have kept; with the readings left out and one yield pass, the SD of S5a would be "
                                         "larger. A warning is given only for a maximum you typed.")
                        st.dataframe(pd.DataFrame([{
                            "group": g["group"], "S5a high (bu/ac)": g.get("s5a_hi"),
                            "left out by the import maximum": g.get("left_out"), "yield passes": g.get("passes"),
                            "maximum below the S5a high": bool(g.get("max_below_s5a_hi")),
                            "one pass after readings left out": bool(g.get("one_pass_after_left_out"))}
                            for g in IMX["groups"]]), hide_index=True,
                            column_config={"S5a high (bu/ac)": st.column_config.NumberColumn(format="%.2f")})
                    for w in [w for w in R.get("warnings") or [] if ("group" in w.lower() or "S5a" in w)
                              and "ticket" not in w.lower() and not str(w).startswith("input: ")]:
                        st.warning(w, icon=":material/warning:")
            with tabs_["Removed points"]:
                fl = C.get("flagged_shp")
                if fl and os.path.exists(fl):
                    rp_help = ("Every reading of the file: kept in light blue (faint), the removed ones in the colour "
                               "of the step that removed them."
                               + (" The readings outside the boundary (S1) are not drawn; the cyan line is the "
                                  "boundary." if C.get("boundary") else ""))
                    if pdk is not None:                  # its navy title right before the map (0.4.3); 0.4.6: in
                        # its own tab, not numbered with the clean map above the tabs (a 'Map 2' hidden in a tab)
                        MapTitles().title("Removed points · the readings each step removed", help=rp_help)
                    else:
                        st.markdown("**Removed points**", help=rp_help)
                    F_ = read_points(fl, mtime(fl))
                    rb = F_["Rem_By"].astype(str).str[:2]
                    grp = np.where(pd.to_numeric(F_["Keep"], errors="coerce").to_numpy(float) == 1, "kept", rb)
                    rows = np.flatnonzero(np.isfinite(F_["lon"].to_numpy()) & np.isfinite(F_["lat"].to_numpy()))
                    if len(rows) > MAP_N:
                        rows = np.sort(np.random.default_rng(0).choice(rows, MAP_N, replace=False))
                    g = grp[rows]
                    rowby = {str(r["filter"])[:2]: r for r in R.get("cascade") or []}
                    colour = {k: (STEP_COLORS["kept"] if k == "kept" else
                                  (STEP_COLORS.get(k, "#FF8F00") if A3 else step_color(k, rowby.get(k), R)))
                              for k in set(grp)}
                    cols_ = [colour.get(x, "#FF8F00") for x in g]
                    rgb = [[int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), 90 if x == "kept" else 230]
                           for h, x in zip(cols_, g)]
                    pts = pd.DataFrame({"lon": F_["lon"].to_numpy()[rows], "lat": F_["lat"].to_numpy()[rows], "rgb": rgb,
                                        "v": g})
                    if pdk is not None:
                        lay = [pdk.Layer("ScatterplotLayer", data=pts, get_position=["lon", "lat"], get_fill_color="rgb",
                                         get_radius=2, radius_min_pixels=1.5, radius_max_pixels=6, pickable=True)]
                        ol = outline_layer(C["boundary"]["outline"] if C.get("boundary") else None)
                        if ol is not None:
                            lay.append(ol)
                        deck(lay, pts["lon"].to_numpy(), pts["lat"].to_numpy(), 460,
                             tooltip={"text": "{v}", "style": dict(MAP_TIP_STYLE)})   # 0.4.4: the maps' one hover
                    vc = pd.Series(grp).value_counts()
                    # the record's own row names (a cleaning made speed first keeps its names)
                    names = {str(r["filter"])[:2]: str(r.get("name") or "").split(", pass")[0] for r in R["cascade"]}
                    st.html('<div style="display:flex;flex-wrap:wrap">' + "".join(
                        f'<span style="display:inline-flex;align-items:center;gap:6px;margin:2px 14px 2px 0;'
                        f'font-size:0.86rem"><span style="width:12px;height:12px;border-radius:50%;'
                        f'background:{colour.get(k, "#FF8F00")};border:1px solid #1F2937"></span><b>'
                        f'{html.escape("kept" if k == "kept" else k + " " + names.get(k, ""))}</b> {int(n):,} points</span>'
                        for k, n in vc.items()) + "</div>")
            if L:
                with tabs_["Grower's data"]:
                    # one stated area for the per-acre rows: the area harvested (every strip once), else the swept one
                    area = float(L.get("monitor_area_ac") or L.get("export_area_ac") or 0)
                    area_src = L.get("monitor_area_source") or "the area the readings swept"
                    harm = bool(L.get("combine_factor_changed_total"))
                    mon = float(L.get("monitor_total_final_bu", L["export_total_bu"]))   # after the combine factor
                    gro = float(L["scale_ticket_bu"])
                    # a grower's yield per acre: both means over the grower's acres, so the grower's column shows the
                    # figure given and the monitor's is its total over the same acres
                    area_y = float(L.get("ticket_area_ac") or 0) if L.get("ticket_unit") == "bu/ac" else area
                    pct = (lambda m, g: f"{100 * (m / g - 1):+.2f} %" if g else "—")
                    basis_txt = ("at the standard moisture" if L.get("ticket_bu_at_standard") is not None or
                                 str(L.get("comparison_basis") or "").startswith("dry") else "as delivered")
                    icol = L.get("integral_column")
                    rows_v = [{"": f"Total (bu, {basis_txt}" + (f"; {icol}" if icol else "")
                                   + ("; after the combine factor" if harm else "") + ")",
                               "monitor": f"{mon:,.2f}", "grower": f"{gro:,.2f}", "monitor vs grower": pct(mon, gro)}]
                    if harm:
                        rows_v.append({"": "Total as logged, before the combine factor (bu)",
                                       "monitor": f"{float(L['export_total_bu']):,.2f}", "grower": f"{gro:,.2f}",
                                       "monitor vs grower": pct(float(L["export_total_bu"]), gro)})
                    if area_y > 0:
                        lab = f"Mean yield (bu/ac, {basis_txt}" + (f", over {area_y:,.2f} ac)" if area_y != area else ")")
                        rows_v.append({"": lab, "monitor": f"{mon / area_y:,.2f}", "grower": f"{gro / area_y:,.2f}",
                                       "monitor vs grower": pct(mon, gro)})
                    lb_mon = L.get("export_total_harmonised_lb") if harm else None
                    lb_mon = float(lb_mon if lb_mon is not None else (L.get("export_total_lb") or 0))
                    if L.get("ticket_lb") and lb_mon and L.get("ticket_basis") == "wet":
                        rows_v.append({"": "Total weight as delivered (lb)", "monitor": f"{lb_mon:,.2f}",
                                       "grower": f"{L['ticket_lb']:,.2f}", "monitor vs grower": pct(lb_mon, L["ticket_lb"])})
                    st.dataframe(pd.DataFrame(rows_v), hide_index=True)
                    band = CL.get("band", "")
                    tone = ("#F3F7FC", "#00358E") if band in ("<= 1 %", "1-3 %") else (
                        ("#FFF5E5", "#9A5B00") if band == "3-10 %" else ("#FDECEC", "#B42318"))
                    st.html(f'<div class="oced-verdict" style="background:{tone[0]};border-color:{tone[1]};color:#1F2937">'
                            f'<b style="color:{tone[1]}">L = {html.escape(er.level_factor_text(L))} · band '
                            f'{html.escape(band)}</b><br>{html.escape(CL.get("verdict", ""))}</div>')
                    facts = [f"Compared on the {L.get('comparison_basis') or L.get('basis')} basis, over the "
                             f"{area:,.2f} ac of {area_src}"
                             + (" inside the boundary" if C.get("boundary") else "") + "."]
                    if any(r[""].startswith("Total weight") for r in rows_v) and L.get("ticket_bu_at_standard") is not None:
                        facts.append("The weights as delivered also differ by the moisture of the grain: the verdict "
                                     "compares both at the standard moisture.")
                    if L.get("ticket_caption"):
                        facts.append("Grower's weight: " + str(L["ticket_caption"]) + ".")
                    if L.get("ticket_bu_at_standard") is not None:
                        facts.append(f"At {L['ticket_moisture_pct']:g} % grain moisture: {L['ticket_bu']:,.2f} bu as "
                                     f"delivered = {L['ticket_bu_at_standard']:,.2f} bu at the standard moisture.")
                    if L.get("test_weight_used") and not L.get("ticket_caption"):
                        facts.append(f"Bushel weight {L['test_weight_used']:.2f} lb/bu ({L.get('test_weight_source')}).")
                    if L.get("test_weight_grower") and not L.get("grower_bushels_applied"):
                        facts.append(f"The grower's bushel weight {float(L['test_weight_grower']):.2f} lb/bu is reported: "
                                     "the comparison is in the file's bushels"
                                     + (f" ({float(L['test_weight_used']):.2f} lb/bu)" if L.get("test_weight_used") else "")
                                     + (f"; in the grower's bushels the weight is {float(L['ticket_bu_grower']):,.2f} bu"
                                        if L.get("ticket_bu_grower") else "") + ".")
                    facts.append("Adjusted: Yld_Level = the dry yield x the combine factor x L is in the clean file (map "
                                 "it to use the grower's level); the monitor's columns stay as logged." if C.get("adjusted")
                                 else "Validation only: the clean file keeps the monitor's yields (no Yld_Level) and the "
                                      "weight confirmed no combine factor. Choose 'Validate and adjust the yields' and "
                                      "clean again to add the adjusted column.")
                    lcol = "Yld_Lvl_Sy" if R.get("yield_column_for_difm") == "Yld_Lvl_Sy" else "Yld_Level"
                    gap = L.get("yld_lvl_sy_vs_ticket_pct" if lcol == "Yld_Lvl_Sy" else "yld_level_vs_ticket_pct")
                    lo_in_L = bool((L.get("import_left_out") or {}).get("included_in_L"))
                    pp = L.get("leveled_processed_vs_ticket_pct") if lo_in_L else None
                    # the part of the gap that is not the grain of the readings the import left out (in the monitor total
                    # L is built on): the shrink of a wet weight without its moisture
                    rest = (100 * ((1 + float(gap) / 100) / (1 + float(pp) / 100) - 1)
                            if gap is not None and pp is not None else gap)
                    if C.get("adjusted") and gap is not None and abs(float(gap)) > 0.05:
                        why_ = []
                        if pp is not None:
                            why_.append(f"the readings Import as SMS left out below its minimum, in the monitor total L "
                                        f"is built on, carry {-float(pp):.2f} % of it")
                        if rest is not None and abs(float(rest)) > 0.05:
                            why_.append("a wet weight without its moisture is compared with the wet yield, while the dry "
                                        "yield is leveled")
                        facts.append(f"{lcol} of every processed reading sums to {yc.vs_weight(gap)}"
                                     + (f" ({'; '.join(why_)})" if why_ else "") + ".")
                    if (C.get("adjusted") and L.get("clean_file_level_vs_ticket_pct") is not None
                            and L.get("clean_file_level_column") == lcol):
                        facts.append(f"The clean file's {lcol} sums to {float(L['clean_file_level_sum_bu']):,.2f} bu, "
                                     f"{yc.vs_weight(L['clean_file_level_vs_ticket_pct'])} (read "
                                     "back from the file): the readings the cleaning removed carry "
                                     f"{float(L.get('removed_share_of_leveled_pct') or 0):.2f} % of the leveled grain.")
                    LOg = L.get("import_left_out")
                    if isinstance(LOg, dict) and float(LOg.get("below_min_bu") or 0) > 0:
                        n_lo = int(((LOg.get("steps") or {}).get("below the min. yield volume") or {}).get("n") or 0)
                        facts.append(f"Import as SMS left out {n_lo:,} readings below its minimum yield inside the field: "
                                     f"{float(LOg['below_min_bu']):,.2f} bu, "
                                     f"{float(LOg.get('share_of_monitor_pct') or 0):.2f} % of the monitor total, grain "
                                     "the scale weighed"
                                     + ((f": they are in the monitor total L is built on (without them L would be "
                                         f"{float(LOg['factor_processed_only']):.4f})."
                                         if LOg.get("factor_processed_only") is not None else
                                         ": they are in the monitor total L is built on.") if LOg.get("included_in_L") else
                                        (f"; with them L would be {float(LOg['factor_with_below_min']):.4f}."
                                         if LOg.get("factor_with_below_min") is not None else ".")))
                    CSg = L.get("card_summary")
                    if isinstance(CSg, dict) and CSg.get("readings_wet_lb") and CSg.get("summary_wet_lb"):
                        facts.append(f"Case IH / New Holland card: the readings hold {float(CSg['readings_wet_lb']):,.2f} "
                                     f"lb wet against the card's own Summary {float(CSg['summary_wet_lb']):,.2f} lb (what "
                                     "SMS shows for it): L against the Summary about "
                                     f"{float(CSg.get('factor_against_summary') or 0):.4f} (an estimate: L x the card's "
                                     "readings / its Summary, the gap taken as even over the card, whose Summary also "
                                     "holds the readings outside the boundary). L above is against the readings: "
                                     "over every processed reading the leveled comparison column sums to the grower's "
                                     "weight (the clean file, without the readings the cleaning removed, sums less).")
                    st.caption(facts[0])
                    if len(facts) > 1:
                        with st.expander("How this works", type="compact"):
                            for f_ in facts[1:]:
                                st.caption(f_)
                    if C.get("adjusted") and rest is not None and abs(float(rest)) > 0.1:
                        st.warning(f"{lcol} does not sum to the grower's weight: {float(gap):+.2f} % (give the grain "
                                   "moisture of a wet weight, or the weight at the standard moisture, to level the dry "
                                   "yield to it).", icon=":material/warning:")
                    for w in [w for w in R.get("warnings") or [] if ("ticket" in w.lower() or "level" in w.lower())
                              and not str(w).startswith("input: ")]:
                        st.warning(w, icon=":material/warning:")
            if RM:
                with tabs_["Combines"]:
                    fa = RM.get("factor_applied") or {}
                    means = RM.get("means") or {}
                    light = RM.get("light") or {}
                    used = RM.get("method_used") or {}
                    lay = RM.get("layout_class") or {}
                    rows_c = []
                    for m in sorted(set(fa) | set(means)):
                        mm = means.get(m) or {}
                        lc = lay.get(m) or {}
                        rows_c.append({"combine": m, "readings": mm.get("n"), "kept": mm.get("n_kept"),
                                       "mean cleaned (bu/ac)": mm.get("cleaned_map_mean"), "factor": fa.get(m),
                                       "method": used.get(m) or ("reference" if m == RM.get("reference") else ""),
                                       "layout": (lc.get("local") or "") if isinstance(lc, dict) else str(lc),
                                       "light": {"green": "🟢", "yellow": "🟡", "red": "🔴"}.get(light.get(m), ""),
                                       "decision": (RM.get("decision") or {}).get(m, "")})
                    on_ = bool(((R.get("settings") or {}).get("machines") or {}).get("harmonise"))
                    st.markdown("**The combine factor of this cleaning**: " + ("switched on" if on_ else
                                                                               "switched off (every factor 1)"),
                                help=f"Combines from {RM.get('basis') or 'the data'}; reference "
                                     f"{RM.get('reference') or '-'}. Layout = how the combine shared the field with the "
                                     "reference (interleaved, mixed, blocks); light = how far the method can be trusted "
                                     "on that layout.")
                    st.dataframe(pd.DataFrame(rows_c), hide_index=True,
                                 column_config={"readings": st.column_config.NumberColumn(format="%d"),
                                                "kept": st.column_config.NumberColumn(format="%d"),
                                                "mean cleaned (bu/ac)": st.column_config.NumberColumn(format="%.2f"),
                                                "factor": st.column_config.NumberColumn(format="%.4f"),
                                                "decision": st.column_config.TextColumn(width="large")})
                    FO_ = factor_outcome(R)
                    if FO_ is not None and not FO_["applied"]:
                        factor_outcome_box(R)
                    SMx = RM.get("seams") or {}
                    if SMx.get("text"):
                        st.caption(SMx["text"])
            explorer_extras(C["shp"])
        step_nav(3)


# ------------------------------------------------------------------------------------------------ 4 clean map
# Step 4: the clean map with the field boundary and the harvest replay of the cleaning (Edit points: readings removed
# or kept by hand, then Reprocess, which measures the plots of step 5 again). The plots are in step 5.
def step4_cleanmap():
    with st.container(border=True, key="oced_step_4"):
        msg = not_ready(4)
        if msg:
            not_ready_card(4, msg)
            return
        step_card(4, sub=file_sub())
        D = ss.datasets[ss.active]
        save_requested()
        todo = []
        if ss.get("reprocess") == ss.active:                 # the replay's marks, or 'Remove all edits' (below)
            ss.pop("reprocess", None)
            todo = [ss.active]
        run_cleanings(todo, sset_for(ss.active))
        C = ss.cleaned.get(ss.active)
        if not clean_ok(ss.active):
            st.warning(f"{ss.active} has no clean file on disk now: clean it again in step 3 (Cleaning).",
                       icon=":material/sync_problem:")
            step_nav(4)
            return
        R = C["R"]
        if C.get("kind") == "a3":
            st.info(APPLIED_STEP_LINE, icon=":material/info:")
            step_nav(4)
            return
        if C.get("config") != file_config(ss.active, sset_for(ss.active)):
            st.warning("The settings, the boundary or the grower's data changed since this file was cleaned: clean it "
                       "again in step 3 to apply them.", icon=":material/sync_problem:")
        EDS = edits_of(ss.active)
        if EDS:                              # readings removed / kept by hand in the replay of the cleaning
            with st.container(horizontal=True, vertical_alignment="center", key="edits_box"):
                if EDS.get("error"):
                    st.error(f"The edits by hand of this file cannot be used: {EDS['error']}", icon=":material/error:")
                else:
                    st.info(f"Edits by hand for this file: {len(EDS.get('remove') or []):,} reading(s) removed and "
                            f"{len(EDS.get('keep') or []):,} kept by hand (marked in Play the harvest of steps 2 and 4: "
                            "one list per file). Every cleaning of this file applies them.", icon=":material/edit:")
                if st.button("Remove all edits", key="edits_remove", icon=":material/undo:",
                             help="Every edit by hand of this file, steps 2 and 4 (one edits file): it is set aside and "
                                  "the file cleaned again without it: the automatic cleaning, the same files as before "
                                  "any edit."):
                    remove_edits(ss.active)
                    ss["reprocess"] = ss.active
                    ss["edits_msg"] = "Every edit by hand removed: the automatic cleaning."
                    st.rerun()
        # ---- the clean map with the field boundary (the plots are drawn and measured in step 5); its title and the
        # replay's, numbered when both are drawn (0.4.3, MapTitles)
        fl4 = C.get("flagged_shp")
        MT = MapTitles()
        clean_map_box(C, R, f"plot_{key_of(C['shp'])}", plots=False, maps=MT)
        st.caption(("The line: the field boundary." if C.get("boundary") else "No field boundary for this file.")
                   + (f" The plots of the plot boundary are in step {PLOTS_STEP} ({STEPS[PLOTS_STEP - 1][2]}): their "
                      "map, Measure, figures, files and replay." if plots_given(ss.active) else ""))
        if edits_line(R):
            st.caption(f"The clean map includes the edits by hand ({me.title_label(R).lower()}).")
        def _on_edits(K, _t=ss.active):
            """The player's marks as reading keys: the edits file written, the file cleaned again (the edits file
            as it was is kept: a cleaning that stops with the new marks puts it back)."""
            C_ = ss.cleaned.get(_t) or {}
            shown = [C_.get("flagged_shp"), C_.get("shp")]
            ss["edits_before"] = {"tag": _t, "bytes": edits_bytes(_t), "kept_after": K.get("kept_after"),
                                  "min_kept": K.get("min_kept"), "files": shown, "stamp": files_stamp(shown)}
            W_ = apply_marks(_t, K)
            ref = W_["refused"]
            ss["edits_msg"] = (("Edits by hand: " + f"{W_['n_remove']:,} removed and {W_['n_keep']:,} kept by hand"
                                if W_["path"] else "No mark left: the automatic cleaning")
                               + (f"; {len(ref):,} mark(s) not applied ({ref[0]['reason']})" if ref else "") + ".")
            ss["reprocess"] = _t
            st.rerun()
        # the replay of the cleaning with Edit points (the measured plots drawn in it, as before): its Reprocess cleans
        # the file again, and the cleaning measures the plots of step 5 again (small_area_again)
        if fl4 and os.path.exists(fl4):
            MT.title("Harvest replay · the cleaning, with edit points")
        replay_view.section(C.get("flagged_shp"), f"clean_{key_of(C['shp'])}", kind="clean",
                            outline=C["boundary"]["outline"] if C.get("boundary") else None,
                            raw_root=lambda: _raw_root(D), steps=replay_view.rp.step_names_of(R), title=ss.active,
                            field=ss.active, record=C.get("json"), motion_from=lambda: _motion_source(D),
                            on_edits=_on_edits if C.get("kind") == "sms" else None,
                            label="Play the harvest · zone map · edit points", field_zone=field_zone_map(),
                            on_field_column=set_field_zone_column, small_area=replay_small_area(C, ss.active))
        step_nav(4)


def clean_map_box(C: dict, R: dict, key: str, plots: bool, maps=None):
    """The clean map of steps 4 and 5 (key: plot_<file> in step 4, plots_<file> in step 5), the corrected yield one
    pill away: with the field boundary, and in step 5 (plots) the plot boundary with each plot's name. Open, folded in
    the test mode (where step 3's clean map is drawn in the same run: one clean map per run, as the long page of 0.3.x
    drew it). Returns plot_shown's (rings, the file they come from, number of polygons, marks) when plots."""
    cols_clean = read_points(C["shp"], mtime(C["shp"])).columns
    ycol0 = (R.get("columns") or {}).get("yield") or "Yld_Vol_Dr"
    ycol0 = ycol0 if ycol0 in cols_clean else ("Yld_Vol_Dr" if "Yld_Vol_Dr" in cols_clean else None)
    corr = corrected_column(C, cols_clean, ycol0)
    if maps is not None:                         # its navy title (0.4.3), and the correction factors one pill away
        maps.title("Clean map · after the 3-sigma cleaning" + (" · with the plot boundary" if plots else ""))
        if corr:
            st.caption(f"After the correction factors: the pill Final yield ({corr[0]}) of this map, the clean yield x "
                       + factors_word(C, corr[0], cols_clean) + ".", help=corr[1])
    rings, rings_from, n_plots, marks = plot_shown(ss.active) if plots else ([], None, 0, None)
    outline = list(C["boundary"]["outline"] if C.get("boundary") else []) + ([] if marks else list(rings))
    mb = map_box(key, ALL_STEPS)
    with mb:
        if mb.open:
            explorer(C["shp"], key=key, height=520,
                     default=ss.get(f"attr_clean_{key_of(C['shp'])}") or ycol0,
                     base_for={corr[0]: ycol0} if (corr and ycol0) else None,
                     labels={corr[0]: f"Final yield ({corr[0]})"} if corr else None,
                     col_help={corr[0]: corr[1]} if corr else None,
                     outline=outline or None, plots=marks, extras=False,
                     data=(f"clean, with the plot boundary (step {PLOTS_STEP})" if plots else "clean (step 4)"))
    return rings, rings_from, n_plots, marks


def factors_word(C: dict, col: str, cols) -> str:
    """The correction factors applied in a corrected yield column (corrected_column, of the clean file's columns
    `cols`): 'the combine factor', 'the grower's weight (L)' or both, in words; the combine factor on the same
    condition as corrected_column's (a factor not 1 and Yld_Harm in the file), so the caption and the pill's help
    name the same factors."""
    R = C["R"]
    MF = [float(v) for v in ((R.get("machines") or {}).get("factor_applied") or {}).values()]
    harm = "Yld_Harm" in cols and any(abs(v - 1) > 1e-9 for v in MF)
    lev = col != "Yld_Harm"
    return " and ".join((["the combine factor"] if harm else []) + (["the grower's weight (L)"] if lev else [])) or \
        "the correction factors"


def replay_small_area(C: dict, tag: str):
    """The small area of the cleaning shown, as the replay draws it (replay_view.section's small_area): (flagged zip,
    polygon file, its time, rule, method, decoded file, interior m[, the hand edits of the plots as JSON, 0.4.4]), or
    None before it is measured. 0.3.8: the
    replay's polygons and shares as the table that leads (grain / ground, with the work's decoded file and the
    interior cut); a small area of 0.3.6 (no method): its cleaned map average."""
    R = C["R"]
    A_ = (ss.get("small_area") or {}).get(tag)
    fz_ = (R.get("files") or {}).get("flagged_zip")
    SR_ = R.get("small_area") or {}
    ej = sa_edits_json(SR_) if SR_.get("method") else None    # 0.4.4: its hand edits, only when it has some
    return ((fz_, A_["path"], mtime(A_["path"]), A_.get("rule") or sarea.DEFAULT_RULE,
             sarea.method_key(SR_["method"]) if SR_.get("method") else None,
             import_readings_of(tag) if SR_.get("method") else None,
             float(SR_.get("interior_m") or 0.0)) + ((ej,) if ej else ())
            if (A_ and SR_ and fz_ and os.path.exists(fz_) and os.path.exists(str(A_.get("path")))) else None)


# ------------------------------------------------------------------------------------------------ 5 plots
# Step 5: everything of the plots of a harvest file, after the whole-field cleaning: the clean map with the plot
# boundary of step 1 and each plot's name, the small area cut (Measure: its figures, tables, map and files; Change in
# step 1) and a replay of the cleaning that shows the plots (each reading's share, the polygon's grain / ground). The
# replay here is a player of its own (key plots_<file>), without Edit points: the edits by hand are made in step 4's
# replay, whose Reprocess measures the plots again. Without a plot boundary (or for a planter or sprayer file) one
# line says so.
def step5_plots():
    with st.container(border=True, key=f"oced_step_{PLOTS_STEP}"):
        msg = not_ready(PLOTS_STEP)
        if msg:
            # the small area's message of the run before (its removal) is said under the line
            not_ready_card(PLOTS_STEP, msg, ss.pop(f"sa_msg_{file_key(ss.active)}", None) if ss.datasets else None)
            return
        step_card(PLOTS_STEP, sub=file_sub())
        tag = ss.active
        D = ss.datasets[tag]
        C = ss.cleaned[tag]
        R = C["R"]
        if C.get("config") != file_config(tag, sset_for(tag)):
            st.warning("The settings, the boundary or the grower's data changed since this file was cleaned: clean it "
                       "again in step 3 to apply them; the plots are measured again with it.",
                       icon=":material/sync_problem:")
        k = key_of(C["shp"])
        # the maps of this tab, each with its navy title (0.4.3): the clean map with the plots, the small area's map
        # and the replay with the plots (both once the plots are measured)
        MT = MapTitles()
        rings, rings_from, n_plots, _ = clean_map_box(C, R, f"plots_{k}", plots=True, maps=MT)
        P1 = plot_area_of(tag)
        if rings:
            st.caption(("The lines: the field boundary and the" if C.get("boundary") else "The lines: the")
                       + f" {n_plots:,} polygon(s) of the plot boundary ({rings_from}).")
        else:
            st.caption(("The line: the field boundary. " if C.get("boundary") else "")
                       + ("The plot boundary given in step 1 cannot be read as polygons: give another file there."
                          if P1.get("source") else "The polygon file of the plot boundary is not at hand."))
        if edits_line(R):
            st.caption(f"The clean map includes the edits by hand ({me.title_label(R).lower()}): they are made in "
                       "step 4's replay (Edit points).")
        small_area_box(C, tag, maps=MT)                  # the small area cut after the cleaning (Measure)
        sa = replay_small_area(C, tag)
        if sa:
            if C.get("flagged_shp") and os.path.exists(C["flagged_shp"]):
                MT.title("Harvest replay · the cleaning with the plots")
            replay_view.section(C.get("flagged_shp"), f"plots_{k}", kind="clean",
                                outline=C["boundary"]["outline"] if C.get("boundary") else None,
                                raw_root=lambda: _raw_root(D), steps=replay_view.rp.step_names_of(R), title=tag,
                                field=tag, record=C.get("json"), motion_from=lambda: _motion_source(D),
                                label="Play the harvest · the plots",
                                field_zone=field_zone_map(), on_field_column=set_field_zone_column, small_area=sa)
            st.caption("The replay of the cleaning with the plots in yellow: each reading's share inside a plot and the "
                       "plot's grain / ground. To remove or keep readings by hand, use Edit points in step 4's replay: "
                       "its Reprocess cleans the file again and measures the plots again. For one plot alone, without "
                       "cleaning again, use the card of a reading on the small area's map above (Remove from this "
                       "plot, Put back in this plot, Undo): only that plot is measured again.")
        else:
            st.caption("Measure first: the replay of the cleaning with the plots follows here.")
        step_nav(PLOTS_STEP)


# ------------------------------------------------------------------------------------------------ 6 final files
# Step 6: the clean files and reports of every cleaned file (0.3.8's step 4, unchanged in content).
def step6_final():
    with st.container(border=True, key=f"oced_step_{FINAL_STEP}"):
        step_card(FINAL_STEP, "Final files", "The clean shapefile, the file for DIFM and the report of each cleaned file")
        if not ss.cleaned:
            st.info("Clean a file in step 3: its clean shapefile appears here. Without a cleaning, the data in use and its "
                    "file for DIFM are downloaded in step 2 (Without cleaning).", icon=":material/info:")
        else:
            kinds = {"a3" if c.get("kind") == "a3" else "harvest" for c in ss.cleaned.values()}
            flagged = "; ".join(
                (["for a harvest file every reading inside the boundary (the readings S1 clipped are not in it: their "
                  "number is in step 3)"] if "harvest" in kinds else [])
                + (["for a planter or sprayer file every reading, the clipped ones with Rem_By S1"] if "a3" in kinds
                   else []))
            with st.expander("What each file is", type="compact", icon=":material/help:"):
                st.caption("Clean shapefile = the kept readings with every attribute of the file, inside the field boundary "
                           "when one was given. A harvest file is written as SMS exports it after Optimize Swath Widths (the "
                           "narrowed readings carry their new width and scaled per-area values; Wdth_Raw and Swath_Scl "
                           "added; with the yields adjusted, also Yld_Level, the dry yield leveled to the grower's weight). "
                           "Removed % = of the readings inside the boundary. Flagged = the readings with Keep and the step "
                           f"that removed each (Rem_By): {flagged}. "
                           "Report = the steps, the limits, the statistics and the maps (PDF). Save the clean file "
                           "as = the same clean readings in the raw format they were imported from (or ISOXML), to read "
                           "into SMS as monitor data: not yet tested in SMS. The files are also in the work folder: "
                           + os.path.join(ss.workdir or "", "clean_shapefiles") + " and "
                           + os.path.join(ss.workdir or "", NATIVE_DIR) + ". A Case IH card written also adds its folder "
                           "name to " + os.path.join(WORKSPACE, "cn1_card_names.json") + ", the list of the card names "
                           "written in this workspace (outside the work folder, so that no name is given twice).")
            rows = []
            for t, c in ss.cleaned.items():
                R = c["R"]
                Lc = R.get("level") or {}
                rows.append({"file": t, "import": cleaning_import_word(t), "readings in": R.get("n_read") or R["n_in"],
                             "clipped (S1)": clipped_of(c) if c.get("boundary") else None,
                             "kept": R["n_kept"], "removed (%)": R["removed_pct"],
                             "cleaned on": (", ".join(R["attributes"]) if c.get("kind") == "a3" else "SMS S0-S5"),
                             "monitor vs grower (%)": (Lc.get("closure") or {}).get(
                                 "diff_final_pct", (Lc.get("closure") or {}).get("diff_pct")),
                             "yields": ("—" if c.get("kind") == "a3" else "adjusted (Yld_Level)" if c.get("adjusted") else
                                        "validated" if Lc else "as logged"),
                             "cleaned at": c["at"], "clean shapefile": os.path.basename(c["zip"])})
            T4 = pd.DataFrame(rows)
            if not any(c.get("kind") != "a3" for c in ss.cleaned.values()):
                T4 = T4.drop(columns=["monitor vs grower (%)", "yields"])
            elif T4["monitor vs grower (%)"].isna().all():
                T4 = T4.drop(columns=["monitor vs grower (%)"])
            if T4["clipped (S1)"].isna().all():
                T4 = T4.drop(columns=["clipped (S1)"])
            st.dataframe(T4, hide_index=True,
                         column_config={"removed (%)": st.column_config.NumberColumn(format="%.2f"),
                                        "monitor vs grower (%)": st.column_config.NumberColumn(format="%+.2f"),
                                        "clipped (S1)": st.column_config.NumberColumn(format="%d"),
                                        "import": st.column_config.TextColumn(
                                            help="The import the cleaning started from (step 2): SMS's default, your "
                                                 "settings, the file as it is or as the monitor logged it.")})
            zp = all_clean_zip()
            if zp and len(ss.cleaned) > 1:
                download(f"All {len(ss.cleaned)} clean shapefiles (.zip)", zp, "application/zip", key="dl_all",
                         primary=True, icon=":material/folder_zip:")
            for t, c in ss.cleaned.items():
                st.markdown(f"**{t}**")
                # as steps 3 to 5 say it for the file on screen; step 6 lists every cleaned file, so it names its file
                if t in ss.datasets and c.get("config") != file_config(t, sset_for(t)):
                    st.warning(f"{t}: the settings, the boundary or the grower's data changed since it was cleaned: "
                               "these files are of the cleaning before the change; clean it again in step 3 to apply "
                               "them.", icon=":material/sync_problem:")
                if edits_line(c.get("R")):
                    st.caption(":material/edit: These files include edits by hand: " + edits_line(c.get("R")))
                row4 = st.container(horizontal=True)             # the downloads, filled once the yield is chosen
                adj4 = difm_question(t, c)                       # asked only when the cleaning adjusted the yield
                Wd = difm_of(t, c)
                with row4:
                    download("Clean shapefile (.zip)", c["zip"], "application/zip", key=f"dl_clean_{t}", primary=True,
                             icon=":material/cloud_download:")
                    if Wd and Wd.get("zip"):
                        download("Shapefile for DIFM (.zip)", Wd["zip"], "application/zip", key=f"dl_difm_{t}",
                                 icon=":material/upload_file:")
                    download("Flagged points (.zip)", c.get("flagged_zip"), "application/zip", key=f"dl_flag_{t}")
                    download("Report (PDF)", c.get("report_pdf"), "application/pdf", key=f"dl_pdf_{t}",
                             icon=":material/picture_as_pdf:")
                    download("Cleaning record (JSON)", c.get("json"), "application/json", key=f"dl_json_{t}",
                             icon=":material/data_object:")
                if Wd and Wd.get("zip"):
                    if c.get("kind") == "a3":
                        st.caption("For DIFM: its own columns and dates; the rate's unit is chosen in DIFM",
                                   help="The same clean readings with their own columns and their dates as dBASE dates, "
                                        "as SMS's as-applied exports carry them, in WGS 84; the rate's unit is chosen in "
                                        "DIFM's Define Features. Not yet tried on DIFM.")
                        with st.expander("About the file for DIFM", type="compact"):
                            st.caption(f"Shapefile for DIFM ({os.path.basename(Wd['zip'])}): the same clean readings with "
                                       "its own columns and its dates as dBASE dates, as SMS's as-applied exports carry "
                                       "them, in WGS 84 (the rate's unit is chosen in DIFM's Define Features); not yet "
                                       "tried on DIFM. The clean shapefile keeps its columns as they are.")
                    else:
                        oth4 = ed.zip_path_for(c["shp"], Wd.get("yield") != "adjusted")
                        st.caption("For DIFM: Yld_Vol_Dr as the yield; swath and moisture mapped · "
                                   + ed.yield_label(Wd.get("yield") or "monitor", adj4),
                                   help="In DIFM's Define Features map Yld_Vol_Dr (or Yld_Mass_D, the same yield by mass) "
                                        "as the yield, Swth_Wdth_ as the swath width and Moisture__ as the moisture. What "
                                        "the file holds: About the file for DIFM.")
                        with st.expander("About the file for DIFM", type="compact"):
                            st.caption(f"Shapefile for DIFM ({os.path.basename(Wd['zip'])}): "
                                       + (Wd.get("line") or ed.yield_line(Wd.get("yield") or "monitor", adj4)) + ". The "
                                       "same clean readings in the layout of an SMS shapefile export, the layout DIFM "
                                       "reads (Yld_Mass_D, Yld_Vol_Dr, Track_deg_, Distance_f, Elevation_, Moisture__, "
                                       "Y_Offset_f, Speed_mph_, Time = the date of each reading, Swth_Wdth_), its numbers "
                                       "with 6 decimals; a field the clean file does not hold is filled only with what "
                                       "follows exactly from it and from the file's import (mass = volume x the import's "
                                       "lb/bu), else left empty; the clean shapefile keeps every column."
                                       + (f" The file of the other choice, {os.path.basename(oth4)}, was written too and "
                                          "stays in the folder." if (adj4 and os.path.isfile(oth4)
                                                                     and mtime(oth4) >= mtime(c["shp"])) else ""))
                    for w in Wd.get("warnings") or []:
                        st.warning(f"Shapefile for DIFM: {w}.", icon=":material/warning:")
                elif Wd and Wd.get("blocked"):
                    st.info(f"Shapefile for DIFM: not offered until the file is cleaned again (this cleaning: "
                            f"{Wd['blocked']}).", icon=":material/sync_problem:")
                elif Wd is not None:
                    err = str(Wd.get("error") or "")
                    held = "WinError 5" in err or "WinError 32" in err or "Permission denied" in err
                    zp4 = None if c.get("kind") == "a3" else ed.zip_path_for(c["shp"], c.get("difm_yield") == "adjusted")
                    if zp4 and not held and len(os.path.abspath(zp4)) > WIN_PATH_MAX:
                        st.warning(_long_path_msg(zp4, "The shapefile for DIFM")       # a work folder too deep for the name
                                   + " The clean shapefile is not affected.", icon=":material/warning:")
                    else:
                        st.warning("The shapefile for DIFM could not be written"
                                   + (": its zip is open in another program (close it, then write it again)"
                                      if held else "")
                                   + f": {err}. The clean shapefile is not affected.", icon=":material/warning:")
                    st.button("Write it again", key=f"difm_retry_{t}", on_click=retry_difm, args=(t,),
                              icon=":material/refresh:", help="Once the file is no longer held open by another program.")
                native_block(t, c)
        step_nav(FINAL_STEP)


TABS = st.tabs(STEP_LABELS, key="step_tab", on_change="ignore" if ALL_STEPS else "rerun")
DRAWN = []                      # the steps this run drew to their end (drop_undrawn_values)
for i_, (tab_, draw_) in enumerate(zip(TABS, (step1_files, step2_raw, step3_cleaning, step4_cleanmap, step5_plots,
                                              step6_final))):
    with tab_:
        if ALL_STEPS or tab_.open is None or tab_.open:  # only the open tab is drawn (every tab in the test mode)
            draw_()
            DRAWN.append(i_ + 1)

# ------------------------------------------------------------------------------------------------ action tree
end_of_page()
drop_undrawn_values(tuple(DRAWN))
