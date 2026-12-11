"""Small area cut AFTER the whole-field cleaning (OCED 0.3.6).

The field of interest (engine/clean/aoi.py) cuts BEFORE the cleaning, so a small polygon given there gets its 3-sigma
limits from its own few readings. This step instead takes the readings the whole-field cleaning kept and counts, for
each polygon of a polygon file, the readings that fall in it under an edge rule (default: clip, the polygon's line
cuts the footprints, as the user chose for small plots; the whole-field cleaning's own clip, S1, is not this):

  clip   the footprint clipped to the polygon: every reading whose footprint overlaps the polygon counts with the
         area of the overlap only (area-weighted).
  full   the whole footprint inside (as SMS's query of a polygon): a reading counts when the polygon covers its whole
         footprint (1 mm tolerance).
  point  the reading's point inside; the reading counts with its whole area.

The footprint is the rectangle of the reading's width and distance along its heading (Track_deg_) that ENDS at the
reading's point. For the kept readings that is the clean file's own reading: Wdth_Opt x Dist_Opt at the point of the
flagged / clean file, which Optimize Swath Widths (S2) moved sideways to the middle of the strip it kept when it
narrowed the reading; for every reading without the cleaning it is the reading as logged: Swth_Wdth_ x Distance_f at
the logged point (X_log / Y_log, WGS 84).

Figures per polygon, for the kept readings (Keep = 1, yield Yld_Vol_Dr x Swath_Scl, area Dist_Opt x Wdth_Opt, as
the clean file) and for every reading of the flagged file without the cleaning (the readings as imported, after the
field clip: yield Yld_Vol_Dr, area Distance_f x Swth_Wdth_): readings, area (ac), total dry bu (sum of yield x
area), area-weighted dry yield (bu/ac), plain mean, min, max, population SD (as SMS), moisture mean, and the readings
of the polygon the cleaning removed, per step (Rem_By).

It only reads the cleaning's flagged file; it writes <tag>_small_area.csv, <tag>_small_area.zip (a point shapefile:
the kept readings that count under the rule, with the polygon's name, the share of the strip counted, the area
counted, the yield used and the bushels) and <tag>_small_area_parts.zip (a polygon shapefile of the counted parts of
the strips: the clipped part under 'clip', the whole strip under 'full' and 'point', with SA_Share, SA_Area_ac, SA_Bu,
SA_Rule, SA_Why) and never touches the clean, flagged or DIFM files.

Per reading (0.3.7): measure() also gives, for every reading whose strip (at the clean file's position) touches a
polygon (or lies within a margin of it), what the rule did with it (M['readings']): counted or not and why, the share
of its strip inside, the area counted, the yield used, the bushels (yield x area), its strip and the counted part.
The app's map of the small area, its hover text (reading_text), the two shapefiles and the replay's small-area
columns (replay_part) all read these rows, so the figures of the table are the sums of the rows shown, and a change of
the estimator here changes all of them together.

The names above are OCED's (raw monitor data, an SMS export, a KML export). The flagged file keeps the columns of the
file that was cleaned under their own names, so (0.4.0) the small area reads the columns the cleaning read, from its
record (columns_of): an Operations Center export's dry yield is its VRYIELDVOL (as the import wrote it), its distance
DISTANCE, its width SWATHWIDTH, its heading Heading, its moisture Moisture; the texts name the columns read.
"""
from __future__ import annotations

import math
import os
import threading
import zipfile

import numpy as np
import pandas as pd
import geopandas as gpd
import shapely

from engine.clean import aoi as aoi_mod

EDGE_RULES = {"clip": "footprint clipped by the polygon's line (area-weighted)",
              "full": "whole footprint inside (as SMS's query)",
              "point": "the reading's point inside"}
DEFAULT_RULE = "clip"                     # the first of EDGE_RULES: the app's list starts with it
FT_M = 0.3048
FT2_PER_AC = 43560.0
M2_PER_AC = 4046.8564224
COVER_TOL_M = 0.001                       # 'full': the polygon grown by 1 mm covers the footprint (rounding only)
CSV_COLUMNS = ["polygon", "set", "rule", "readings", "area_ac", "total_dry_bu", "dry_yield_bu_ac", "mean_bu_ac",
               "min_bu_ac", "max_bu_ac", "sd_bu_ac", "moisture_mean_pct", "removed_by_cleaning", "removed_by_step",
               # 0.3.7 (section J): the figure of the method chosen, grain / ground, the SMS query, the ranges
               "method", "figure_bu_ac", "ground_dry_yield_bu_ac", "ground_grain_bu", "ground_ac", "ground_pct",
               "ground_readings", "ground_moisture_pct", "ground_removed_grain_bu", "ground_below_min_pct",
               "ground_transient_pct", "sms_readings", "sms_area_ac", "sms_total_dry_bu", "sms_dry_yield_bu_ac",
               "spread_lo_bu_ac", "spread_hi_bu_ac", "spread_pct", "calibration_cv_pct", "calibration_lo_bu_ac",
               "calibration_hi_bu_ac", "interior_m"]
OLD_COLUMNS = CSV_COLUMNS[:14]
# the small area's figure (0.3.7, decided 2026-11 after the weigh-wagon checks: grain / ground)
METHODS = {"ground": "grain / ground",
           "cleaned": "cleaned map average",
           "sms": "as SMS's query"}
METHOD_HELP = {
    "ground": "every reading inside the polygon, whatever the cleaning did with it, and those the import left out "
              "below its minimum (read from the decoded file; not those above its maximum, as the field's level); "
              "each logged strip clipped by the line; grain = dry yield x logged area "
              "x share inside; ground = the area the clipped strips cover (overlaps once); yield = grain / ground",
    "cleaned": "the readings the cleaning kept, at the clean file's strip (Wdth_Opt x Dist_Opt), under the edge "
               "rule, area-weighted (the 0.3.6 figure)",
    "sms": "the readings the cleaning kept whose whole strip is inside, their grain / their own area (as SMS's "
           "query of a polygon)"}
DEFAULT_METHOD = "ground"
LEGACY_METHOD_TEXT = "cleaned map average (0.3.6)"
N_BOOT = 4000                             # the spread inside the polygon: moving-block bootstrap draws
BLOCK_M = 30.0                            # its blocks: about 30 m of consecutive readings of one pass
SEED = 20261120                           # fixed: same file, same polygons, same options -> same numbers
TRANSIENT_M = 10.0                        # the first / last 10 m of a pass (the elevator filling, emptying)
TRANSIENT_WARN = 0.15                     # a warning when they are more than 15 % of the ground
REMOVED_WARN_PP = 5.0                     # a warning when the removed readings' share of the grain exceeds their
                                          # share of the ground by more than 5 points (a removed yield spike)
PASS_TURN_DEG = 60.0                      # a new pass: a heading change of more than 60 deg,
PASS_STEP = (1.5, 0.3)                    # or a step longer than 1.5 x the distance + 0.3 m (the replay's rule)
SAME_SPOT_DEG = 1e-7                      # one logged position: within 1e-7 deg (about 1 cm) in lon and in lat
CV_HELP = ("The load-to-load coefficient of variation of this combine's calibration (monitor / scale), in %. Measure it "
           "on this combine: monitor against the scale, load by load. Empty or 0: no range.")
SETS = {"kept": "after the cleaning (the readings it kept)", "raw": "without the cleaning (the readings as imported)"}
# 0.4.4: readings removed from a plot or put back in it by hand (step 5, the small area's map), per plot and reading.
# Only the plots are measured again: the cleaning, its clean, flagged and DIFM files stay as they are. The CSV has
# these columns at its end, and the record its 'plot_edits', only when there is a hand edit (else byte for byte 0.4.3)
HAND_COLUMNS = ["hand_removed", "hand_put_back", "hand_ids"]
HAND_LEFT_OUT = "left out: "              # the id of a reading the import left out (not in the flagged file)
# 0.4.6: a reading of the decoded file the import kept that is not in the flagged file: the field boundary's clip,
# which runs before the cleaning (S1), left it out; grain / ground reads it from the decoded file as the readings the
# import left out (status 'left_out'), its step says which (clipped_by_boundary); said so only when the cleaning
# set readings aside at a field boundary (boundary_set_aside: detail_of marks the rows, 'boundary_clip')
NOT_IN_FLAGGED = "not in the flagged file"
CLIPPED_TEXT = "outside the field boundary (clipped before the cleaning, not in the flagged file)"
HAND_RULE = ("readings removed from a plot or put back in it by hand (step 5), per plot: a reading removed leaves "
             "every figure of that plot (the cleaned map average, SMS's query, and grain / ground with the ground its "
             "strip alone covered; overlaps still counted once); a reading the cleaning removed and put back counts "
             "with its strip as the clean file has it (Wdth_Opt x Dist_Opt, yield x Swath_Scl) where that strip counts "
             "under each figure's rule: the cleaned map average under its edge rule, SMS's query when the whole strip "
             "is inside (a put back that neither counts is not applied); grain / ground already counts every reading, "
             "those the cleaning removed included, so putting one back changes nothing there. The other plots, the "
             "cleaning and its files are not changed")
HAND_WHY = {"gone": "no longer in this cleaning (no reading has this id)",
            "outside": "its strip has no part inside this plot",
            "not_counted": ("its strip in the clean file would count in neither the cleaned map average (its edge "
                            "rule) nor SMS's query (the whole strip inside): putting it back changes nothing"),
            "kept": "kept by the cleaning: already counted",
            "left_out": "left out by the import: not in the clean file, so it cannot be put back",
            "no_strip": "no strip in the clean file (cut before or by Optimize Swath Widths): nothing to put back",
            "no_plot": "no plot of this name in the plot boundary"}
# 0.4.6: a reading put back by hand with some of its values only (step 5, the card's ticks). The owner, 2026-12-01: a
# reading removed for its moisture whose other values are inside their limits goes back with those values and not
# with its moisture. The plot's edits then have 'leave_out' {id: [the values left out]} beside 'put_back' (only when
# a value is left out: a whole put back, and a work saved before 0.4.6, have none and are measured as before).
# The values, in the card's order: the dry yield, the moisture, the speed and the swath width (with the distance, the
# reading's area). What each one is in the plot's figures (PART_RULE):
#   yield     the yield figures: the bushels, the area-weighted dry yield, the plain mean, min, max and SD
#   moisture  the moisture mean; left out, the reading's dry yield is taken at a substitute moisture (below)
#   speed     the strip's distance is the speed over the reading's time (the logged distance is that product), so
#   width     the speed and the swath width make the reading's area: either one left out leaves its area out (the area
#             counted, and with it its bushels and its weight in the area-weighted dry yield; its yield still enters
#             the plain mean, min, max and SD)
# The area counted is the area of the readings whose dry yield counts too (checker, 2026-12-03): a reading put back
# without its dry yield (or whose dry yield is left out with its moisture, below) does not add its area either, even
# with its speed and swath width ticked, so that the plot's bushels over its acres is always its dry yield (in the
# sums, the CSV and the report). Its speed and swath width then change nothing; its moisture still counts.
# A dry yield put back without its moisture (decided 2026-12-02): the monitor dried it at the reading's own moisture,
# which is the value left out, so it is taken at a substitute moisture, the plain mean moisture of the plot's readings
# the cleaning kept that count in its cleaned map average (its edge rule): dry yield x (100 - substitute) / (100 - its
# own moisture), the shrink of a dry bushel from one moisture to another (the standard moisture cancels out). One
# substitute per plot: SMS's query takes the cleaned map average's, also for a reading put back that only SMS's query
# counts (its strip whole inside, but not counted under the edge rule, 'point' or 'clip' with no part inside).
# No substitute (no kept reading with a moisture in the plot), a substitute of 100 % or more, no own moisture, or an
# own moisture of 100 % or more (no dry matter to take a dry yield from): its dry yield is left out too, and the
# record says which ('why': no_substitute / substitute_100 / no_moisture / moisture_100). The alternative not taken:
# the dry yield as the monitor logged it, the moisture left out of the moisture mean only (simpler, but the yield then
# still carries the moisture the user said was wrong); another alternative, the field's mean moisture, would not
# follow the plot.
# Grain / ground counts every reading as logged whatever the cleaning did (HAND_RULE), so a put back with some values
# changes nothing there either.
PUT_BACK_VALUES = ("yield", "moisture", "speed", "width")
PUT_BACK_WORDS = {"yield": "dry yield", "moisture": "moisture", "speed": "speed", "width": "swath width"}
PUT_BACK_LABELS = {"yield": "Dry yield", "moisture": "Moisture", "speed": "Speed", "width": "Swath width"}
PART_RULE = ("a reading put back by hand with some of its values (0.4.6): only the values ticked return to the plot's "
             "figures: its dry yield to the yield figures (bushels, dry yield, mean, min, max, SD), its moisture to "
             "the moisture mean, its speed and its swath width to its area (the strip's distance is its speed over "
             "its time, its area that distance x the width: either one left out leaves its area out, and with it its "
             "bushels and its weight in the area-weighted dry yield; its yield still enters the plain mean, min, max "
             "and SD). The area counted is only that of readings whose dry yield counts, so a reading put back "
             "without its dry yield adds no area either and the bushels over the acres is always the dry yield. A dry "
             "yield put back without its moisture is taken at a substitute moisture, the mean moisture of the plot's "
             "readings the cleaning kept (counted in its cleaned map average; one per plot, SMS's query takes the "
             "same): dry yield x (100 - substitute) / (100 - its own moisture); with no substitute or no own moisture "
             "(or one of 100 % or more) its dry yield is left out too. Grain / ground counts every reading as logged, "
             "so this changes nothing there")


def rule_key(rule) -> str:
    r = str(rule or DEFAULT_RULE).strip().lower()
    alias = {"footprint": "full", "whole": "full", "sms": "full", "logged": "point", "points": "point",
             "area": "clip", "clipped": "clip", "weighted": "clip"}
    r = alias.get(r, r)
    if r not in EDGE_RULES:
        raise ValueError(f"edge rule {rule!r}: use one of {', '.join(EDGE_RULES)}")
    return r


def read_polygons(path: str) -> tuple[gpd.GeoDataFrame, list]:
    """(polygons with a 'name' column, notes): every polygon of the file (zip / shp / geojson / gpkg / kml / kmz),
    named by its name column (name, field, label ...; else Bnd_Name / Plot_Id / id) or by its number (1, 2, ...)."""
    if not path or not os.path.exists(path):
        raise ValueError(f"small area: polygon file not found: {path}")
    gdf, notes = aoi_mod._read_vector(path)
    if gdf.crs is None:
        notes.append(f"{os.path.basename(path)} has no coordinate system: taken as WGS 84")
        gdf = gdf.set_crs(4326)
    gdf = gdf[gdf.geometry.notna() & gdf.geometry.geom_type.isin(["Polygon", "MultiPolygon"])].copy()
    gdf = gdf[~gdf.geometry.is_empty]
    if not len(gdf):
        raise ValueError(f"small area: {os.path.basename(path)} holds no polygon")
    gdf["geometry"] = gdf.geometry.make_valid()
    col = aoi_mod._name_col(gdf.columns)
    if col is None:
        for c in ("Bnd_Name", "Plot_Id", "PLOT_ID", "plot", "Plot", "id", "ID", "Id"):
            if c in gdf.columns:
                col = c
                break
    names = []
    for i, v in enumerate(gdf[col].tolist() if col else [None] * len(gdf), start=1):
        s = "" if v is None or (isinstance(v, float) and math.isnan(v)) else str(v).strip()
        names.append(s or str(i))
    seen: dict = {}
    for i, n in enumerate(names):                   # two polygons of one name: 'A', 'A (2)'
        seen[n] = seen.get(n, 0) + 1
        if seen[n] > 1:
            names[i] = f"{n} ({seen[n]})"
    gdf = gdf.reset_index(drop=True)
    gdf["name"] = names
    return gdf[["name", "geometry"]], notes


def footprints(x, y, heading_deg, length_m, width_m) -> np.ndarray:
    """Rectangles (shapely polygons, projected metres) of width width_m and length length_m along the heading
    (degrees clockwise from north) that END at (x, y); a reading of no length or no width is its point."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    th = np.radians(np.nan_to_num(np.asarray(heading_deg, float)))
    L, W = np.nan_to_num(np.asarray(length_m, float)), np.nan_to_num(np.asarray(width_m, float))
    ux, uy = np.sin(th), np.cos(th)                  # along the travel
    vx, vy = np.cos(th), -np.sin(th)                 # across (to the right)
    h = W / 2.0
    bx, by = x - L * ux, y - L * uy                  # where the reading started
    ring = np.stack([np.stack([x - h * vx, y - h * vy], -1), np.stack([x + h * vx, y + h * vy], -1),
                     np.stack([bx + h * vx, by + h * vy], -1), np.stack([bx - h * vx, by - h * vy], -1),
                     np.stack([x - h * vx, y - h * vy], -1)], axis=1)
    geoms = shapely.polygons(ring)
    flat = ~((L > 0) & (W > 0))
    if flat.any():
        geoms[flat] = shapely.points(x[flat], y[flat])
    return geoms


def _col(df, *names):
    for n in names:
        if n in df.columns:
            return n
    return None


def _num(df, c, default=np.nan):
    if c is None:
        return np.full(len(df), default, float)
    return pd.to_numeric(df[c], errors="coerce").to_numpy(float)


# The columns of the flagged file the small area reads are the cleaning's own (0.4.0): the flagged file keeps the
# columns of the file that was cleaned under their own names (an Operations Center export: VRYIELDVOL, DISTANCE,
# SWATHWIDTH, Heading, Moisture ...; raw monitor data, an SMS export or a KML: OCED's / SMS's Yld_Vol_Dr, Distance_f,
# Swth_Wdth_, Track_deg_, Moisture__), and the cleaning resolved which column holds what (its record's 'columns':
# yield_clean.resolve_columns, detected or given in the settings' 'cols'). Units as the cleaning takes them: the dry
# yield in bu/ac, distance and width in ft, heading in degrees, moisture in %, speed in mph, duration in s; no
# distance column: speed x duration (as the cleaning); no width column: the settings' harvester width.
SA_KEYS = ("yield", "distance_ft", "width_ft", "heading", "moisture", "speed_mph", "duration_s", "dataset", "order",
           "time", "machine")
OCED_COLUMNS = {"yield": "Yld_Vol_Dr", "distance_ft": "Distance_f", "width_ft": "Swth_Wdth_",
                "heading": "Track_deg_", "moisture": "Moisture__"}
COLUMN_WORDS = {"yield": "dry yield (bu/ac)", "distance_ft": "distance (ft)", "width_ft": "swath width (ft)",
                "heading": "heading (deg)", "moisture": "moisture (%)"}


def cleaning_record(flagged_path) -> dict | None:
    """The cleaning record (<tag>_cleaning.json) next to a flagged file (<tag>_flagged.zip / .shp), or None."""
    if not flagged_path:
        return None
    base = os.path.abspath(str(flagged_path))
    for suf in ("_flagged.zip", "_flagged.shp"):
        if base.endswith(suf):
            js = base[:-len(suf)] + "_cleaning.json"
            if os.path.exists(js):
                try:
                    import json
                    with open(js, encoding="utf-8") as f:
                        R = json.load(f)
                    return R if isinstance(R, dict) else None
                except (OSError, ValueError):
                    return None
            return None
    return None


def columns_of(flagged: gpd.GeoDataFrame, R: dict | None = None) -> dict:
    """{key: column of the flagged file or None} for SA_KEYS, plus 'harvester_width_ft' (the settings' constant width
    of a file without a width column, else None) and 'source': the columns the cleaning resolved (R['columns'], the
    cleaning record) when R gives them, each one checked against the flagged file; else the cleaning's own detection
    (yield_clean.detect_columns) over the flagged file's columns, which finds the same names (the columns the cleaning
    adds to the flagged file are none of the names it looks for)."""
    from engine.clean.yield_clean import detect_columns
    names = [c for c in flagged.columns if c != "geometry"]
    det = detect_columns(names)
    rc = R.get("columns") if isinstance(R, dict) and isinstance(R.get("columns"), dict) else None
    out = {}
    for k in SA_KEYS:
        if rc is not None and k in rc and (rc[k] is None or rc[k] in names):
            out[k] = rc[k]
        else:
            out[k] = det.get(k)
    hw = ((R.get("settings") or {}).get("harvester_width_ft") if isinstance(R, dict) else None)
    try:
        hw = float(hw) if hw is not None and float(hw) > 0 else None
    except (TypeError, ValueError):
        hw = None
    out["harvester_width_ft"] = hw
    out["source"] = "the cleaning record" if rc is not None else "found in the flagged file"
    return out


def legacy_columns(cols: dict | None) -> bool:
    """True when the columns read are OCED's own names (raw monitor data, an SMS export, a KML): the small area's
    record then stays as it was before 0.4.0 (no 'columns' key). The settings' harvester width counts only for a file
    without a width column (the one it is used for): with Swth_Wdth_ there, the width read is that column."""
    if not cols:
        return True
    return (all(cols.get(k) == v for k, v in OCED_COLUMNS.items() if k != "moisture")
            and cols.get("moisture") in (None, "Moisture__", "Moisture")
            and not (cols.get("harvester_width_ft") and not cols.get("width_ft")))


def _dist_text(cols: dict) -> str:
    if cols.get("distance_ft") or not (cols.get("speed_mph") and cols.get("duration_s")):
        return cols.get("distance_ft") or OCED_COLUMNS["distance_ft"]
    return f"({cols['speed_mph']} x {cols['duration_s']}, speed x duration)"


def _width_text(cols: dict) -> str:
    if cols.get("width_ft") or not cols.get("harvester_width_ft"):
        return cols.get("width_ft") or OCED_COLUMNS["width_ft"]
    return f"the harvester width {float(cols['harvester_width_ft']):g} ft"


def kept_text(cols: dict | None) -> str:
    """'Yld_Vol_Dr x Swath_Scl over Dist_Opt x Wdth_Opt': the yield and area of the kept readings, by the columns
    read (cols: columns_of, or a small-area record's 'columns'; None: OCED's names)."""
    y = (cols or {}).get("yield") or OCED_COLUMNS["yield"]
    return f"{y} x Swath_Scl over Dist_Opt x Wdth_Opt"


def raw_text(cols: dict | None) -> str:
    """'Yld_Vol_Dr over Distance_f x Swth_Wdth_': the yield and area of a reading as imported, by the columns read."""
    if not cols:
        return f"{OCED_COLUMNS['yield']} over {OCED_COLUMNS['distance_ft']} x {OCED_COLUMNS['width_ft']}"
    return f"{cols.get('yield') or OCED_COLUMNS['yield']} over {_dist_text(cols)} x {_width_text(cols)}"


def _missing(key: str, cols: dict, flagged) -> str:
    """The plain message of a column the small area needs and the flagged file does not have."""
    from engine.clean.yield_clean import COLUMN_ALIASES
    names = ", ".join(COLUMN_ALIASES.get(key, [])[:4])
    rc = cols.get("source") == "the cleaning record"
    return (f"small area: the cleaned file has no {COLUMN_WORDS[key]} column, so the plots cannot be measured "
            + ("(the cleaning's record names none that is still in the flagged file)" if rc else
               f"(none of {names} or the like is in the flagged file)")
            + ". Clean this file again in step 3 and press Measure again; if the cleaning cannot find it either, the "
              "file itself has no such column: export it again with its " + COLUMN_WORDS[key].split(" (")[0]
            + " (columns in the flagged file: " + ", ".join(c for c in flagged.columns if c != "geometry")[:400]
            + ")")


def prepare(flagged: gpd.GeoDataFrame, cols: dict | None = None) -> dict:
    """The arrays of both sets from the flagged file: the position of each set with its CRS (kept: the file's point,
    which S2 moved to the middle of the strip it kept when it narrowed the reading; raw: the logged point X_log /
    Y_log, which OCED writes in WGS 84 whatever the file's CRS, taken in the file's CRS only when its values cannot
    be longitudes / latitudes), heading, yield, length / width (ft), moisture, Keep, Rem_By. cols: the columns read
    (columns_of; None: found in the flagged file as the cleaning finds them)."""
    cols = cols if cols is not None else columns_of(flagged)
    fcrs = flagged.crs or "EPSG:4326"
    xk, yk = flagged.geometry.x.to_numpy(float), flagged.geometry.y.to_numpy(float)
    xl, yl = _col(flagged, "X_log"), _col(flagged, "Y_log")
    if xl and yl:
        x, y = _num(flagged, xl), _num(flagged, yl)
        ok = np.isfinite(x) & np.isfinite(y)
        lonlat = bool(ok.any()) and bool((np.abs(x[ok]) <= 180).all() and (np.abs(y[ok]) <= 90).all())
        rcrs = "EPSG:4326" if lonlat else fcrs
        if (~ok).any():                              # no logged position: the file's point, in the logged CRS
            gx = gpd.GeoSeries(shapely.points(xk[~ok], yk[~ok]), crs=fcrs).to_crs(rcrs)
            x[~ok], y[~ok] = gx.x.to_numpy(float), gx.y.to_numpy(float)
        pos = ("kept: the clean file's point (moved by Optimize Swath Widths when it narrowed the reading); "
               "raw: X_log / Y_log")
    else:
        x, y, rcrs = xk.copy(), yk.copy(), fcrs
        pos = "the point geometry (no X_log / Y_log)"
    keep = _num(flagged, _col(flagged, "Keep"), 1.0)
    have = set(flagged.columns)
    ycol = cols.get("yield") if cols.get("yield") in have else None
    if ycol is None:
        raise ValueError(_missing("yield", cols, flagged))
    yraw = _num(flagged, ycol)
    scl = _num(flagged, _col(flagged, "Swath_Scl"), 1.0)
    scl = np.where(np.isfinite(scl), scl, 1.0)
    dcol = cols.get("distance_ft") if cols.get("distance_ft") in have else None
    if dcol:
        d_raw = _num(flagged, dcol)
    elif cols.get("speed_mph") in have and cols.get("duration_s") in have:
        # as the cleaning: distance = speed x duration (mph -> m/s, then ft)
        d_raw = _num(flagged, cols["speed_mph"]) * 0.44704 * _num(flagged, cols["duration_s"]) / FT_M
    else:
        raise ValueError(_missing("distance_ft", cols, flagged))
    wcol = cols.get("width_ft") if cols.get("width_ft") in have else None
    if wcol:
        w_raw = _num(flagged, wcol)
    elif cols.get("harvester_width_ft"):
        w_raw = np.full(len(flagged), float(cols["harvester_width_ft"]))       # as the cleaning: the constant width
    else:
        raise ValueError(_missing("width_ft", cols, flagged))
    d_opt = _num(flagged, _col(flagged, "Dist_Opt")) if _col(flagged, "Dist_Opt") else d_raw.copy()
    w_opt = _num(flagged, _col(flagged, "Wdth_Opt")) if _col(flagged, "Wdth_Opt") else w_raw.copy()
    rem = (flagged["Rem_By"].astype(object).where(flagged["Rem_By"].notna(), "").astype(str).str.strip().to_numpy()
           if "Rem_By" in flagged.columns else np.full(len(flagged), "", object))
    hcol = cols.get("heading") if cols.get("heading") in have else None
    mcol = cols.get("moisture") if cols.get("moisture") in have else None
    used = {k: cols.get(k) for k in SA_KEYS}           # the columns read, as read (the texts and the record name them)
    used.update({"yield": ycol, "distance_ft": dcol, "width_ft": wcol, "heading": hcol, "moisture": mcol,
                 "harvester_width_ft": (None if wcol else cols.get("harvester_width_ft")),
                 "source": cols.get("source")})
    return {"x": x, "y": y, "heading": _num(flagged, hcol, 0.0),
            "keep": np.where(np.isfinite(keep), keep, 0) == 1, "rem": rem,
            "moist": _num(flagged, mcol),
            "kept": {"yield": yraw * scl, "len_ft": d_opt, "wid_ft": w_opt, "x": xk, "y": yk, "crs": fcrs},
            "raw": {"yield": yraw, "len_ft": d_raw, "wid_ft": w_raw, "x": x, "y": y, "crs": rcrs},
            "position": pos, "yield_column": ycol, "columns": used}


def _figures(yv, area_ac, moist, rem, removed_mask, part=None) -> dict:
    """The figures of the readings counted in a polygon (yv: the yield used, area_ac: the area counted, moist: the
    moisture). part (0.4.6, a reading put back with some of its values, PART_RULE): (y_ok, a_ok, m_ok), per reading
    whether its yield, its area and its moisture return to the figures; None (every value of every reading) is the
    computation of before, line for line."""
    if part is not None:
        return _figures_part(yv, area_ac, moist, part)
    ok = np.isfinite(yv) & np.isfinite(area_ac)
    yv, area_ac, moist = yv[ok], area_ac[ok], moist[ok]
    a = float(area_ac.sum())
    bu = float((yv * area_ac).sum())
    mm = moist[np.isfinite(moist)]
    out = {"readings": int(len(yv)), "area_ac": a, "total_dry_bu": bu,
           "dry_yield_bu_ac": (bu / a if a > 0 else None),
           "mean_bu_ac": (float(yv.mean()) if len(yv) else None),
           "min_bu_ac": (float(yv.min()) if len(yv) else None),
           "max_bu_ac": (float(yv.max()) if len(yv) else None),
           "sd_bu_ac": (float(yv.std(ddof=0)) if len(yv) else None),
           "moisture_mean_pct": (float(mm.mean()) if len(mm) else None)}
    if removed_mask is not None:
        r = rem[removed_mask]
        steps = {}
        for s in r:
            steps[s or "?"] = steps.get(s or "?", 0) + 1
        out["removed_by_cleaning"] = int(removed_mask.sum())
        out["removed_by_step"] = dict(sorted(steps.items()))
    return out


def _figures_part(yv, area_ac, moist, part) -> dict:
    """_figures of the kept set of a plot with a reading put back with some of its values (PART_RULE): the readings
    are those of _figures (a yield and an area, as the clean file has them); the area counted, the bushels and the
    area-weighted dry yield are those of the readings whose yield and area both return (the area of a reading whose
    yield is left out is not counted, so total_dry_bu / area_ac is dry_yield_bu_ac in every case), the plain mean,
    min, max and SD the yields that return (y_ok), the moisture mean the moistures that return (m_ok). With every
    value returning it gives _figures' numbers (a test compares them)."""
    y_ok, a_ok, m_ok = (np.asarray(v, bool) for v in part)
    ok = np.isfinite(yv) & np.isfinite(area_ac)
    yv, area_ac, moist, y_ok, a_ok, m_ok = yv[ok], area_ac[ok], moist[ok], y_ok[ok], a_ok[ok], m_ok[ok]
    w = y_ok & a_ok
    a = float(area_ac[w].sum())
    bu = float((yv[w] * area_ac[w]).sum())
    yy = yv[y_ok]
    mm = moist[m_ok & np.isfinite(moist)]
    return {"readings": int(len(yv)), "area_ac": a, "total_dry_bu": bu,
            "dry_yield_bu_ac": (bu / a if a > 0 else None),
            "mean_bu_ac": (float(yy.mean()) if len(yy) else None),
            "min_bu_ac": (float(yy.min()) if len(yy) else None),
            "max_bu_ac": (float(yy.max()) if len(yy) else None),
            "sd_bu_ac": (float(yy.std(ddof=0)) if len(yy) else None),
            "moisture_mean_pct": (float(mm.mean()) if len(mm) else None)}


def _labels(flagged, cols: dict | None = None) -> dict:
    """The combine, the time and the record id of every reading of the flagged file (text), for the hover text; the
    columns the cleaning used (cols: columns_of; None: found in the flagged file as the cleaning finds them)."""
    d = cols if cols is not None else columns_of(flagged)
    out = {}
    for k in ("machine", "time", "order"):
        c = d.get(k)
        if c and c in flagged.columns:
            v = flagged[c]
            out[k] = np.array(["" if (x is None or (isinstance(x, float) and math.isnan(x))) else
                               (str(int(x)) if isinstance(x, (int, np.integer)) or (isinstance(x, float) and
                                                                                    float(x).is_integer()) else str(x))
                               for x in v.tolist()], dtype=object)
        else:
            out[k] = np.full(len(flagged), "", object)
    return out


WHY = {"clip": "footprint clipped by the line: the part inside counted",
       "full_in": "whole footprint inside: counted whole",
       "full_cross": "crosses the line: not counted (whole footprint inside only)",
       "point_in": "point inside: counted whole",
       "point_out": "point outside: not counted",
       "no_area": "no width or no distance: no area to count",
       "outside": "outside the polygon: not counted",
       "removed": "removed by the cleaning: not counted",
       "plot_removed": "removed by hand from this plot: not counted"}


def measure(flagged: gpd.GeoDataFrame, polygons: gpd.GeoDataFrame, rule: str = DEFAULT_RULE,
            detail_margin_m: float = 0.0, cols: dict | None = None, keep_by: dict | None = None,
            part_by: dict | None = None, subst_by: dict | None = None) -> dict:
    """{'rule', 'crs', 'polygons': [{name, area_ac, kept: figures, raw: figures}], 'rows': {name: (index of the
    kept readings that count, area counted ac, yield used)}, 'readings': {name: per-reading rows}}. The per-reading
    rows (every reading of the flagged file whose strip at the clean file's position touches the polygon grown by
    detail_margin_m): idx (row of the flagged file), counted, why (a WHY key), share (of the strip inside the
    polygon), full_ac (the strip's area, distance x width), area_ac (counted), yield (used, bu/ac), bu (yield x area
    counted; 0 not counted), removed_by (Rem_By of a reading the cleaning removed), machine, time, record, fp (the
    strip) and part (the part counted: the strip clipped to the polygon under 'clip', the whole strip otherwise; None
    not counted), both shapely geometries in M['crs']. The counted rows are exactly those of the figures 'kept'.
    cols: the columns the cleaning used (columns_of(flagged, R)); None: found in the flagged file as the cleaning
    finds them. M['columns'] says which were read. keep_by (0.4.4): {polygon name: the Keep of every row for that
    polygon} with the hand edits of the plots (plot_keep): the kept set of that polygon only (its rows then have
    'hand': 'removed' / 'put_back' / ''); the set without the cleaning ('raw') is never changed. part_by (0.4.6):
    {polygon name: {flagged row: [the values left out]}}, the readings put back in that polygon with some of their
    values (plot_parts): the kept set's figures count only the values that return (PART_RULE, _part_values), the rows
    say what each one counts with ('partial'); subst_by: {polygon name: the substitute moisture} to use (SMS's query
    takes the cleaned map average's, one per plot), else the polygon's own (substitute_moisture over the readings the
    cleaning kept that count in it under this rule). M['subst'] has the substitute of every polygon (the one used, or
    the one a put back without its moisture would use: the card shows it before the put back). Neither changes
    anything without such a reading."""
    rule = rule_key(rule)
    if flagged.crs is None:
        flagged = flagged.set_crs(4326)
    P = prepare(flagged, cols)
    crs = flagged.crs if (flagged.crs is not None and not flagged.crs.is_geographic) else None
    XY = {}
    for s in ("kept", "raw"):
        pts = gpd.GeoSeries(shapely.points(P[s]["x"], P[s]["y"]), crs=P[s]["crs"])
        if crs is None:
            crs = pts.estimate_utm_crs()
        pm = pts.to_crs(crs)
        XY[s] = (pm.x.to_numpy(float), pm.y.to_numpy(float))
    polys = polygons.to_crs(crs)
    keep = P["keep"]
    geoms = list(polys.geometry)
    fps = {s: footprints(XY[s][0], XY[s][1], P["heading"], P[s]["len_ft"] * FT_M, P[s]["wid_ft"] * FT_M)
           for s in ("kept", "raw")}
    res, rows, detail, subst = [], {}, {}, {}
    lab = _labels(flagged, P["columns"])
    for name, g in zip(polys["name"], polys.geometry):
        shapely.prepare(g)
        rec = {"name": name, "area_ac": float(g.area / M2_PER_AC)}
        kk = keep_by.get(name) if keep_by else None       # this plot's Keep with its hand edits (0.4.4)
        for s in ("kept", "raw"):
            base = (keep if kk is None else kk) if s == "kept" else np.ones(len(keep), bool)
            L, W = P[s]["len_ft"], P[s]["wid_ft"]
            full_ac = np.nan_to_num(L) * np.nan_to_num(W) / FT2_PER_AC
            if rule == "point":
                hit = base & shapely.contains_xy(g, XY[s][0], XY[s][1])
                area = full_ac
            elif rule == "full":
                gb = g.buffer(COVER_TOL_M)
                shapely.prepare(gb)
                cand = base & shapely.intersects(g, fps[s])
                hit = np.zeros(len(keep), bool)
                idx = np.flatnonzero(cand)
                hit[idx] = shapely.covers(gb, fps[s][idx])
                area = full_ac
            else:                                    # clip: the overlap of the footprint with the polygon
                cand = base & shapely.intersects(g, fps[s])
                idx = np.flatnonzero(cand)
                area = np.zeros(len(keep), float)
                inter = shapely.area(shapely.intersection(fps[s][idx], g)) / M2_PER_AC
                # the share of the footprint inside, applied to the area the file holds (distance x width)
                fa = shapely.area(fps[s][idx]) / M2_PER_AC
                share = np.where(fa > 0, inter / np.where(fa > 0, fa, 1.0), 1.0)
                area[idx] = share * full_ac[idx]
                hit = np.zeros(len(keep), bool)
                hit[idx] = (inter > 0) | (fa <= 0)    # a reading of no area counts when its point touches it
            removed = (hit & ~keep) if s == "raw" else None
            # 0.4.6: the readings of this plot put back with some of their values (part_by), counted in it
            pr = {r: v for r, v in ((part_by or {}).get(name) or {}).items() if s == "kept" and hit[int(r)]}
            if s == "kept":                          # the plot's substitute moisture (PART_RULE), one per plot
                if subst_by is not None and name in subst_by:
                    subst[name] = subst_by[name]
                else:
                    subst[name] = substitute_moisture(P["moist"], hit & keep)
            if pr:
                pt = _part_values(P, pr, subst[name])
                rec[s] = _figures(pt["yield"][hit], area[hit], P["moist"][hit], P["rem"], None,
                                  part=(pt["y_ok"][hit], pt["a_ok"][hit], pt["m_ok"][hit]))
            else:
                pt = None
                rec[s] = _figures(P[s]["yield"][hit], area[hit], P["moist"][hit], P["rem"], removed)
            if s == "kept":
                ii = np.flatnonzero(hit)
                if pt is None:
                    rows[name] = (ii, area[ii], P["kept"]["yield"][ii])
                else:                                    # the area and the yield each counts with (NaN: left out)
                    rows[name] = (ii, np.where(pt["a_ok"][ii], area[ii], 0.0),
                                  np.where(pt["y_ok"][ii], pt["yield"][ii], np.nan))
                detail[name] = _detail(g, fps["kept"], XY["kept"], hit, area, full_ac, P, rule, lab, detail_margin_m,
                                       kk, pt)
        res.append(rec)
    out = {"rule": rule, "rule_text": EDGE_RULES[rule], "crs": crs.to_string(), "position": P["position"],
           "yield_column": P["yield_column"], "columns": P["columns"], "polygons": res, "rows": rows,
           "readings": detail, "geoms": geoms, "n": int(len(flagged)), "subst": subst}
    return out


def substitute_moisture(moist, kept_in) -> float | None:
    """The substitute moisture of a plot (0.4.6, PART_RULE): the plain mean moisture (%) of its readings the cleaning
    kept that count in its cleaned map average (kept_in: per row of the flagged file), those with a moisture; None
    when none has one."""
    m = np.asarray(moist, float)[np.asarray(kept_in, bool)]
    m = m[np.isfinite(m)]
    return float(m.mean()) if len(m) else None


def at_substitute(y0, own_m, sub_m) -> dict:
    """A dry yield y0 (bu/ac, dried by the monitor at its own moisture own_m, %) taken at the plot's substitute
    moisture sub_m (0.4.6, PART_RULE): {yield_bu_ac: y0 x (100 - sub_m) / (100 - own_m), or None when it cannot be
    taken; moisture_used_pct: sub_m, or None; why: None, or 'no_substitute' (no substitute), 'substitute_100' (a
    substitute of 100 % or more), 'no_moisture' (no own moisture), 'moisture_100' (an own moisture of 100 % or more:
    no dry matter to take its dry yield from)}. The card shows it before a put back, _part_values uses it."""
    s_ = float(sub_m) if sub_m is not None else float("nan")
    o_ = float(own_m) if own_m is not None else float("nan")
    why = ("no_substitute" if not np.isfinite(s_) else "substitute_100" if s_ >= 100 else
           "no_moisture" if not np.isfinite(o_) else "moisture_100" if o_ >= 100 else None)
    if why:
        return {"yield_bu_ac": None, "moisture_used_pct": None, "why": why}
    return {"yield_bu_ac": float(y0) * (100.0 - s_) / (100.0 - o_), "moisture_used_pct": s_, "why": None}


SUBST_WHY = {"no_substitute": "no reading the cleaning kept in the plot has a moisture, so there is no substitute",
             "substitute_100": ("the substitute moisture (the mean of the plot's readings the cleaning kept) is "
                                "100 % or more, so there is no dry matter to take a dry yield at"),
             "no_moisture": "it has no moisture of its own to take its dry yield from",
             "moisture_100": ("its own moisture is 100 % or more, so its dry yield cannot be taken from it to the "
                              "substitute")}


def _part_values(P: dict, pr: dict, sub_m) -> dict:
    """Per row of the flagged file, what returns to a plot's kept set (0.4.6, PART_RULE): y_ok, a_ok, m_ok (its
    yield, its area, its moisture; True for every reading not put back with some values; the area of a reading whose
    yield does not return does not return either, so the bushels over the acres stay the dry yield), yield (the yield
    used: the clean file's, x Swath_Scl; a reading put back without its moisture at the substitute moisture sub_m,
    at_substitute) and info {row: what was done with each reading of pr ({row: the values left out})}: left_out,
    moisture_pct (its own), moisture_used_pct (the substitute, when its dry yield was taken at it), yield_bu_ac (the
    clean file's), yield_used_bu_ac (None: left out), area (whether its area counts) and why (a reading put back
    without its moisture whose dry yield could not be taken at the substitute: at_substitute's why; else None)."""
    n = len(P["keep"])
    y = np.asarray(P["kept"]["yield"], float).copy()
    y_ok, a_ok, m_ok = np.ones(n, bool), np.ones(n, bool), np.ones(n, bool)
    info = {}
    for r, vals in sorted(pr.items()):
        r = int(r)
        vals = [v for v in PUT_BACK_VALUES if v in set(vals)]
        own_m = float(P["moist"][r])
        y0 = float(y[r])
        why, m_used = None, None
        yo = "yield" not in vals
        if "moisture" in vals:
            m_ok[r] = False
            if yo:
                S_ = at_substitute(y0, own_m, sub_m)
                why, m_used = S_["why"], S_["moisture_used_pct"]
                if why is None:
                    y[r] = S_["yield_bu_ac"]
                yo = why is None
        y_ok[r] = yo
        a_ok[r] = yo and not ("speed" in vals or "width" in vals)
        info[r] = {"left_out": vals, "moisture_pct": (own_m if np.isfinite(own_m) else None),
                   "moisture_used_pct": m_used, "yield_bu_ac": y0,
                   "yield_used_bu_ac": (float(y[r]) if yo else None), "area": bool(a_ok[r]), "why": why}
    return {"yield": y, "y_ok": y_ok, "a_ok": a_ok, "m_ok": m_ok, "info": info}


def _detail(g, fps, xy, hit, area, full_ac, P, rule, lab, margin_m, kk=None, pt=None) -> dict:
    """The per-reading rows of one polygon (measure): the counted readings of the kept set with their share, area and
    bushels as the figures count them, and the other readings whose strip touches the polygon (or its margin), with
    why they are not counted. kk: this polygon's Keep with its hand edits (0.4.4), else the cleaning's: the rows then
    say 'hand' ('removed': kept by the cleaning, removed from this plot by hand, why 'plot_removed'; 'put_back': removed
    by the cleaning, put back in this plot by hand; ''). pt (0.4.6, _part_values): the readings put back with some of
    their values: their rows carry the yield and the area they count with (a yield left out: NaN and no bushels; an
    area left out: 0 ac counted) and 'partial' {flagged row: what returned} says it."""
    gm = g.buffer(float(margin_m)) if margin_m and margin_m > 0 else g
    near = shapely.intersects(gm, fps) | hit
    idx = np.flatnonzero(near)
    fp = fps[idx]
    inter_g = shapely.intersection(fp, g)
    fa = shapely.area(fp) / M2_PER_AC
    inter = shapely.area(inter_g) / M2_PER_AC
    pin = shapely.contains_xy(g, xy[0][idx], xy[1][idx])
    share = np.where(fa > 0, inter / np.where(fa > 0, fa, 1.0), np.where(pin, 1.0, 0.0))
    counted = hit[idx]
    keep0 = P["keep"][idx]
    keep = keep0 if kk is None else kk[idx]
    if pt is None:
        yv = P["kept"]["yield"][idx]
        a_c = np.where(counted, area[idx], 0.0)
    else:                                   # 0.4.6: the yield and the area each reading counts with (PART_RULE)
        yv = np.where(pt["y_ok"][idx], pt["yield"][idx], np.nan)
        a_c = np.where(counted & pt["a_ok"][idx], area[idx], 0.0)
    ok = counted & np.isfinite(yv) & np.isfinite(a_c)
    bu = np.where(ok, np.nan_to_num(yv) * a_c, 0.0)
    why = []
    for j in range(len(idx)):
        if not keep[j]:
            why.append("plot_removed" if keep0[j] else "removed")
        elif counted[j]:
            why.append("no_area" if fa[j] <= 0 else ("clip" if rule == "clip" else
                                                     "full_in" if rule == "full" else "point_in"))
        elif rule == "full" and share[j] > 0:
            why.append("full_cross")
        elif rule == "point" and share[j] > 0:
            why.append("point_out")
        else:
            why.append("outside")
    part = np.array([None] * len(idx), dtype=object)
    for j in np.flatnonzero(counted):
        part[j] = inter_g[j] if rule == "clip" else fp[j]
    out = {"idx": idx, "counted": counted, "why": why, "share": share, "full_ac": full_ac[idx], "area_ac": a_c,
           "yield": yv, "bu": bu, "removed_by": P["rem"][idx], "machine": lab["machine"][idx],
           "time": lab["time"][idx], "record": lab["order"][idx], "fp": fp, "part": part,
           "yield_column": P["yield_column"], "moisture": P["moist"][idx]}
    if kk is not None:
        out["hand"] = np.where(keep0 & ~keep, "removed", np.where(~keep0 & keep, "put_back", "")).astype(object)
    if pt is not None and pt["info"]:
        out["partial"] = {int(r): dict(v) for r, v in pt["info"].items()}
    # 0.4.4: a reading the cleaning removed with a part inside (one that can be put back in this plot by hand): whether
    # its clean strip would count if put back, as measure() counts it: under this rule (back_in) and under SMS's query,
    # the whole strip inside (back_whole); False for every other reading. Display and the record only
    can = ~keep0 & (share > 0)
    whole = np.zeros(len(idx), bool)
    if can.any():
        gb = g.buffer(COVER_TOL_M)
        shapely.prepare(gb)
        whole[can] = shapely.covers(gb, fp[can])
    if rule == "point":
        b_in = can & pin
    elif rule == "full":
        b_in = whole.copy()
    else:
        b_in = can & ((inter > 0) | (fa <= 0))
    out["back_in"], out["back_whole"] = b_in, whole
    return out


def _n(v, d):
    return "-" if v is None or not np.isfinite(v) else f"{float(v):,.{d}f}"


def removed_by_hand(D: dict, j: int) -> bool:
    """A reading of a per-reading row (measure()['readings'][polygon], row j) removed by hand: its Rem_By is the step
    of the edits by hand (manual_edits.STEP, 'SM', Edit points), not an automatic step of the cleaning."""
    from engine.clean.manual_edits import STEP
    return D["why"][j] == "removed" and str(D["removed_by"][j] or "") == STEP


def reading_text(D: dict, j: int, polygon: str, rule: str) -> list:
    """The hover text of one per-reading row (measure()['readings'][polygon], row j) as plain lines: the reading
    (combine, time, record id), the yield used or why it is not used, its strip, what the rule did with it, the
    calculation and the polygon it counts in."""
    rule = rule_key(rule)
    head = " · ".join(x for x in (str(D["machine"][j]), str(D["time"][j]),
                                  (f"record {D['record'][j]}" if str(D["record"][j]) else "")) if x)
    out = [head or "reading"]
    full, sh, a, y, b = (float(D["full_ac"][j]), float(D["share"][j]), float(D["area_ac"][j]), float(D["yield"][j]),
                         float(D["bu"][j]))
    w = D["why"][j]
    if w == "removed":
        out.append("Removed by hand (Edit points): its yield is not used" if removed_by_hand(D, j) else
                   f"Removed by the cleaning ({D['removed_by'][j] or '?'}): its yield is not used")
    elif w == "plot_removed":
        out.append(f"Removed by hand from {polygon} (step 5): its yield is not used in this plot")
    else:
        out.append(f"Yield used {_n(y, 2)} bu/ac (the clean file's: {D.get('yield_column') or OCED_COLUMNS['yield']}"
                   " x Swath_Scl)")
    out.append(f"Strip {full:.5f} ac (its distance x its width)")
    if w == "clip":
        out.append(f"Clip: {100 * sh:.0f} % inside: {a:.5f} of {full:.5f} ac counted"
                   + (f"; {100 * (1 - sh):.0f} % cut off: {max(full - a, 0.0):.5f} ac" if sh < 0.9995 else ""))
    elif w in ("full_in", "point_in"):
        out.append(("Whole footprint inside" if w == "full_in" else "Point inside") + f": counted whole, {a:.5f} ac")
    elif w == "full_cross":
        out.append(f"Crosses the line ({100 * sh:.0f} % inside): not counted (whole footprint inside only)")
    elif w == "point_out":
        out.append(f"Point outside ({100 * sh:.0f} % of the strip inside): not counted")
    elif w == "no_area":
        out.append("No width or no distance: counted with no area")
    elif w in ("removed", "plot_removed"):
        out.append(f"{100 * sh:.0f} % of its strip inside: not counted")
    else:
        out.append("Outside the polygon: not counted")
    if D.get("hand") is not None and D["hand"][j] == "put_back":
        out.append(f"Removed by the cleaning ({D['removed_by'][j] or '?'}), put back in {polygon} by hand (step 5)")
        pi = partial_of(D, int(D["idx"][j]))
        if pi:                                         # 0.4.6: with some of its values only
            out.append(_first_cap(partial_text(pi)))
    if D["counted"][j]:
        out.append(f"{_n(y, 2)} bu/ac x {a:.5f} ac = {b:.4f} bu, counted in {polygon}")
    return out


def partial_of(D: dict, row: int) -> dict | None:
    """What returned of a reading put back with some of its values (0.4.6, _part_values' info), by its row of the
    flagged file, from a polygon's rows (measure's or measure_grounds': their 'partial'); None for a reading put back
    whole or not put back."""
    P_ = D.get("partial") if hasattr(D, "get") else None
    return (P_ or {}).get(int(row))


def part_words(vals) -> str:
    """'moisture', 'dry yield and moisture', 'speed, swath width and moisture': the values named in words, in
    PUT_BACK_VALUES order."""
    w = [PUT_BACK_WORDS[v] for v in PUT_BACK_VALUES if v in set(vals or [])]
    return w[0] if len(w) == 1 else ", ".join(w[:-1]) + " and " + w[-1] if w else ""


def partial_text(info: dict) -> str:
    """The words of a reading put back with some of its values (0.4.6): the values left out and what that does (the
    dry yield at the substitute moisture, with the numbers; the yield left out too, and why, SUBST_WHY; the area not
    counted, and why). Two decimals and units."""
    lo = list(info.get("left_out") or [])
    out = [f"without its {part_words(lo)}"]
    mu, own = info.get("moisture_used_pct"), info.get("moisture_pct")
    if mu is not None:
        out.append(f"its dry yield taken at the substitute moisture {_n(mu, 2)} % (the mean moisture of the plot's "
                   f"readings the cleaning kept): {_n(info.get('yield_used_bu_ac'), 2)} bu/ac instead of "
                   f"{_n(info.get('yield_bu_ac'), 2)} bu/ac at its own {_n(own, 2)} %")
    elif info.get("why") in SUBST_WHY:
        out.append(SUBST_WHY[info["why"]] + ": its dry yield is left out too")
    if not info.get("area", True):
        if "speed" in lo or "width" in lo:
            out.append("its area is not counted (its speed or its swath width left out): no bushels and no weight in "
                       "the area-weighted dry yield")
        else:
            out.append("its area is not counted either (no dry yield to go with it): the plot's bushels over its "
                       "acres stay its dry yield")
    return "; ".join(out)


def polygon_sum_text(p: dict) -> str:
    """The sum of one polygon: total bu / acres counted = dry yield (the kept readings, the table's figures)."""
    k = p["kept"]
    return (f"{p['name']}: {k['readings']:,} readings, {_f(k['total_dry_bu'], 4)} bu / {_f(k['area_ac'], 5)} ac "
            f"= {_f(k['dry_yield_bu_ac'])} bu/ac")


def counts_most(M: dict) -> dict:
    """Grain / ground's readings (M['ground_rows'], measure_all) whose strip as logged has a part inside a polygon
    (touch and a share > 0), each once, keyed (src, row) (src 'flagged': a row of the flagged file; 'decoded': a
    reading the import left out): (k, share), the polygon where it counts most (1-based, in M['polygons'] order; the
    first one on a tie) and the share of its strip inside it. The replay's small area line names this polygon and this
    share (replay_part's by_row: the flagged rows, the share in 0.1 %), and so does the card of the small area's map."""
    out = {}
    for k, p in enumerate(M["polygons"], start=1):
        D = (M.get("ground_rows") or {}).get(p["name"])
        if not D:
            continue
        sh_all = np.asarray(D["share"], float)
        on = np.asarray(D["touch"], bool) & (sh_all > 0)
        if D.get("hand") is not None:                  # 0.4.4: a reading removed from this plot by hand counts not
            on &= np.asarray(D["hand"], object) != "removed"
        for j in np.flatnonzero(on):
            key = (str(D["src"][j]), int(D["row"][j]))
            if sh_all[j] > out.get(key, (0, 0.0))[1]:
                out[key] = (k, float(sh_all[j]))
    return out


def replay_part(M: dict, n_rows: int) -> dict:
    """The small area on the replay of the cleaning (engine/replay.py replay_payload(small_area=...)): the polygons
    (rings and a label point in WGS 84, the table's figures), the box to zoom to, and by_row: per row of the flagged
    file the polygon (1-based; 0 none) and the share of its strip counted (0.1 %), of the polygon where it counts most.
    From measure_all (0.3.8: M has ground_rows) the figures and shares are grain / ground's, the figure the small area
    leads with: every reading of the flagged file whose strip as logged has a part inside (kept, removed by the
    cleaning or by hand) with its share inside, and per polygon readings, grain_bu, ground_ac, ground_pct and
    dry_yield_bu_ac (grain / ground), the cleaned map average beside it as cleaned_bu_ac. From measure() (a small area
    of 0.3.6) the cleaned map average's counted readings and figures, as before."""
    from shapely.ops import polylabel
    crs = M["crs"]
    names = [p["name"] for p in M["polygons"]]
    poly_of = np.zeros(int(n_rows), np.int64)
    share_of = np.zeros(int(n_rows), np.int64)
    best = np.zeros(int(n_rows), float)
    ground = M.get("ground_rows") is not None
    if ground:
        # grain / ground: counts_most, the polygon and share the small area map's card names too (one computation)
        for (s_, r_), (k, sh) in counts_most(M).items():
            if s_ == "flagged":
                poly_of[r_], share_of[r_] = k, int(np.round(1000 * sh))
    for k, name in enumerate(names if not ground else [], start=1):
        D = (M.get("readings") or {}).get(name)
        if not D:
            continue
        c = np.asarray(D["counted"], bool)
        ii, sh = np.asarray(D["idx"])[c], np.asarray(D["share"], float)[c]
        better = sh > best[ii]
        poly_of[ii[better]], share_of[ii[better]] = k, np.round(1000 * sh[better]).astype(np.int64)
        best[ii[better]] = sh[better]
    out_p, x0, y0, x1, y1 = [], [], [], [], []
    G = gpd.GeoSeries(M["geoms"], crs=crs).to_crs(4326) if M.get("geoms") is not None else None
    for k, p in enumerate(M["polygons"]):
        rings, lab = [], None
        if G is not None:
            g = G.iloc[k]
            for part in getattr(g, "geoms", [g]):
                if part.geom_type != "Polygon":
                    continue
                for ring in [part.exterior, *part.interiors]:
                    rings.append([[round(float(a), 7), round(float(b), 7)] for a, b in ring.coords])
            try:
                big = max(getattr(g, "geoms", [g]), key=lambda q: q.area)
                pt = polylabel(big, tolerance=1e-7)
            except Exception:                         # noqa: BLE001 - a degenerate polygon: its surface point
                pt = g.representative_point()
            lab = [round(float(pt.x), 7), round(float(pt.y), 7)]
            b = g.bounds
            x0.append(b[0]), y0.append(b[1]), x1.append(b[2]), y1.append(b[3])
        if ground:
            Gp = p.get("ground") or {}
            figs = {f: Gp.get(f) for f in ("readings", "grain_bu", "ground_ac", "ground_pct", "dry_yield_bu_ac")}
            figs["cleaned_bu_ac"] = p["kept"].get("dry_yield_bu_ac")
        else:
            figs = {f: p["kept"].get(f) for f in ("readings", "area_ac", "total_dry_bu", "dry_yield_bu_ac")}
        out_p.append({"name": str(p["name"]), "rings": rings, "label": lab, **figs})
    bbox = [min(x0), min(y0), max(x1), max(y1)] if x0 else None
    return {"polygons": out_p, "bbox": bbox, "rule": M["rule"], "rule_text": M["rule_text"],
            "method": "ground" if ground else None, "by_row": {"poly": poly_of, "share": share_of}}


def table(M: dict) -> pd.DataFrame:
    """One row per polygon and set (kept: the cleaned map average under the edge rule; raw: the readings as
    imported), the CSV columns: the 0.3.6 columns, then (0.3.7) the method and its figure, grain / ground (ground_),
    SMS's query (sms_), the spread inside the polygon and the calibration range, on the 'kept' row of each polygon."""
    out = []
    hand = bool(M.get("plot_edits"))                    # 0.4.4: the hand edits' columns, at the end, only with edits
    for p in M["polygons"]:
        for s in ("kept", "raw"):
            f = p[s]
            row = {"polygon": p["name"], "set": s, "rule": M["rule"], **{k: f.get(k) for k in CSV_COLUMNS[3:12]},
                   "removed_by_cleaning": (p["raw"].get("removed_by_cleaning") if s == "raw" else None),
                   "removed_by_step": ("; ".join(f"{k} {v}" for k, v in
                                                 (p["raw"].get("removed_by_step") or {}).items())
                                       if s == "raw" else None)}
            G, Q = p.get("ground") or {}, p.get("sms") or {}
            if s == "kept" and G:
                sp, ca = G.get("spread") or {}, p.get("calibration") or {}
                row.update({"method": M.get("method"), "figure_bu_ac": p.get("figure"),
                            "ground_dry_yield_bu_ac": G.get("dry_yield_bu_ac"), "ground_grain_bu": G.get("grain_bu"),
                            "ground_ac": G.get("ground_ac"), "ground_pct": G.get("ground_pct"),
                            "ground_readings": G.get("readings"), "ground_moisture_pct": G.get("moisture_pct"),
                            "ground_removed_grain_bu": G.get("removed_grain_bu"),
                            "ground_below_min_pct": G.get("below_min_ground_pct"),
                            "ground_transient_pct": G.get("transient_ground_pct"),
                            "sms_readings": Q.get("readings"), "sms_area_ac": Q.get("area_ac"),
                            "sms_total_dry_bu": Q.get("total_dry_bu"), "sms_dry_yield_bu_ac": Q.get("dry_yield_bu_ac"),
                            "spread_lo_bu_ac": sp.get("lo"), "spread_hi_bu_ac": sp.get("hi"),
                            "spread_pct": sp.get("pct"), "calibration_cv_pct": ca.get("cv_pct"),
                            "calibration_lo_bu_ac": ca.get("lo"), "calibration_hi_bu_ac": ca.get("hi"),
                            "interior_m": M.get("interior_m")})
            if hand and s == "kept":
                H = p.get("hand") or {}
                row.update({"hand_removed": len(H.get("removed") or []),
                            "hand_put_back": len(H.get("put_back") or []), "hand_ids": hand_ids_text(H)})
            out.append(row)
    T = pd.DataFrame(out, columns=CSV_COLUMNS + (HAND_COLUMNS if hand else []))
    if hand:                                            # whole numbers in the CSV (empty on the 'raw' rows)
        for c in HAND_COLUMNS[:2]:
            T[c] = T[c].astype("Int64")
    return T


def _read_flagged(flagged_path: str) -> gpd.GeoDataFrame:
    """The flagged file (a .zip or a .shp) as a GeoDataFrame; 0.4.6: read once per version of the file in this
    process (cached_read; a copy each time)."""
    def read():
        src = flagged_path
        if src.lower().endswith(".zip"):
            src = "zip://" + os.path.abspath(src).replace("\\", "/")
        return gpd.read_file(src)
    return cached_read("flagged", flagged_path, read)


def _decoded_for(flagged_path, decoded, import_rec, R=None):
    """(decoded GeoDataFrame or None, the decoded file's path or None, the import record, a note or None): the
    decoded file given, else the one of the cleaning (find_decoded)."""
    path, IM = (decoded, import_rec) if decoded else (None, import_rec)
    if not path:
        p2, IM2 = find_decoded(flagged_path, R)
        path, IM = p2, (IM if IM is not None else IM2)
    elif IM is None:
        IM = find_decoded(flagged_path, R)[1]
    if not path:
        left = sum((IM or {}).get("left_out", {}).values()) if isinstance((IM or {}).get("left_out"), dict) else 0
        return None, None, IM, ("no decoded file of this harvest file was found: grain / ground is computed from the "
                                "flagged file only" + (f" (the {left:,} readings the import left out are not counted)"
                                                       if left else ""))
    D, err = decoded_values(path, IM)
    if D is None:
        return None, path, IM, (err or "the decoded file could not be read") + \
            ": grain / ground is computed from the flagged file only"
    return D, path, IM, None


def run(flagged_path: str, polygons_path: str, out_dir: str, tag: str, rule: str = DEFAULT_RULE, log=print,
        method: str = DEFAULT_METHOD, cv_pct=None, interior_m: float = 0.0, decoded: str | None = None,
        import_rec: dict | None = None, R: dict | None = None, plot_edits: dict | None = None) -> dict:
    """Measure the polygons of polygons_path on the cleaning's flagged file and write <tag>_small_area.csv,
    <tag>_small_area.zip (the kept readings counted in the cleaned map average), <tag>_small_area_parts.zip (their
    counted parts) and <tag>_small_area_ground.zip (every reading's strip clipped by the line, as grain / ground counts
    it) into out_dir. method: the figure the record leads with (grain / ground by default; all three are always
    measured); cv_pct: the calibration CV (%) for the calibration range and the pair table; interior_m: metres off
    each end of the polygons along their long axis; decoded / import_rec: the decoded file of the harvest file and the
    import record (else found from the cleaning: R, or the cleaning JSON next to the flagged file). plot_edits (0.4.4):
    the readings removed from a plot or put back in it by hand (plot_edits_of; measure_all); with none, everything
    written is what 0.4.3 wrote, byte for byte. Returns the record (JSON-safe) kept as R['small_area']."""
    rule = rule_key(rule)
    method = method_key(method)
    E = plot_edits_of(plot_edits)
    fl = _read_flagged(flagged_path)
    polys, notes = read_polygons(polygons_path)
    log(f"small area: {len(polys)} polygon(s) of {os.path.basename(polygons_path)}, figure {METHODS[method]}, edge "
        f"rule of the cleaned map average {EDGE_RULES[rule]}")
    D, dpath, IM, dnote = _decoded_for(flagged_path, decoded, import_rec, R)
    # the columns the cleaning read (its record: R, else the cleaning JSON next to the flagged file)
    cols = columns_of(fl, R if isinstance(R, dict) else cleaning_record(flagged_path))
    rk = reuse_key("run", flagged_path, polygons_path)
    M = measure_all(fl, polys, rule, method, decoded=D, cv_pct=cv_pct, interior_m=interior_m, cols=cols,
                    plot_edits=E, reuse=reuse_get(rk))
    reuse_put(rk, M)
    CU = M["columns"]
    os.makedirs(out_dir, exist_ok=True)
    csv = os.path.join(out_dir, f"{tag}_small_area.csv")
    table(M).to_csv(csv, index=False, float_format="%.6f")
    # the point shapefile: the kept readings that count, as the flagged file holds them, + the polygon and the counts
    parts = []
    for name, (ii, area, yv) in M["rows"].items():
        if len(ii):
            Dd = M["readings"][name]
            c = np.asarray(Dd["counted"], bool)
            by_idx = dict(zip(np.asarray(Dd["idx"])[c].tolist(), zip(np.asarray(Dd["share"], float)[c].tolist(),
                                                                     np.asarray(Dd["bu"], float)[c].tolist())))
            sub = fl.iloc[ii].copy()
            sub["SA_Poly"] = str(name)[:80]
            sub["SA_Area_ac"] = area
            sub["SA_Yld_Dr"] = yv
            sub["SA_Share"] = [by_idx[int(i)][0] for i in ii]
            sub["SA_Bu"] = [by_idx[int(i)][1] for i in ii]
            if E:                                        # 0.4.4: a reading put back in this plot by hand says so
                hb = dict(zip(np.asarray(Dd["idx"]).tolist(), (Dd.get("hand") if Dd.get("hand") is not None
                                                               else [""] * len(Dd["idx"]))))
                pw = Dd.get("partial") or {}                 # 0.4.6: with some of its values only
                sub["SA_Hand"] = [("put back" + (f" without its {part_words(pw[int(i)]['left_out'])}"
                                                 if int(i) in pw else ""))
                                  if hb.get(int(i)) == "put_back" else "" for i in ii]
            parts.append(sub)
    shp_zip = None
    if parts:
        G = gpd.GeoDataFrame(pd.concat(parts, ignore_index=True), crs=fl.crs)
        base = os.path.join(out_dir, f"{tag}_small_area")
        exts = (".shp", ".shx", ".dbf", ".prj", ".cpg")
        for e in exts:
            if os.path.exists(base + e):
                os.remove(base + e)
        G.to_file(base + ".shp", driver="ESRI Shapefile", encoding="utf-8")
        shp_zip = base + ".zip"
        with zipfile.ZipFile(shp_zip, "w", zipfile.ZIP_DEFLATED) as z:
            for e in exts:
                if os.path.exists(base + e):
                    z.write(base + e, os.path.basename(base + e))
                    os.remove(base + e)
    parts_zip = write_parts(M, out_dir, tag)
    ground_zip = write_ground(M, out_dir, tag)
    used = D is not None
    rec = {"file": os.path.basename(polygons_path), "rule": rule, "rule_text": EDGE_RULES[rule],
           "position": M["position"], "crs": M["crs"], "notes": notes + M["ground_notes"],
           "yield_rule": (f"kept: {kept_text(CU)} (as the clean file); without the "
                          f"cleaning: {raw_text(CU)} of every reading of the flagged file"),
           "method": method, "method_text": METHODS[method], "method_help": METHOD_HELP[method],
           "ground_rule": (f"grain = {CU['yield']} (as imported) x {_dist_text(CU)} x {_width_text(CU)} x the share "
                           "of the logged strip inside the line, over every reading touching the polygon (kept, "
                           "removed by the cleaning or by hand" + (", left out by the import below its minimum"
                                                                    if used else "")
                           + (", not those the import left out above its maximum, as the field's level" if used
                              else "")
                           + "); ground = the area of the union of the clipped strips; the strips as logged "
                           "(X_log / Y_log), their heading turned from true north to grid north"),
           "decoded": {"used": used, "file": (os.path.basename(dpath) if dpath else None),
                       "added": int(M["decoded_added"]) if used else 0,
                       "note": dnote or (None if used else "grain / ground from the flagged file only")},
           "grid_heading": {"on": True, "convergence_deg": float(M["convergence_deg"]),
                            "applies_to": "grain / ground only: the cleaned map average and SMS's query draw the "
                                          "strips with the heading as logged (true north) on the grid"},
           "duplicates": int(M["duplicates"]), "interior_m": float(M["interior_m"]), "cv_pct": M["cv_pct"],
           "pairs": M["pairs"], "polygons": _json_polys(M["polygons"]),
           "files": {"csv": csv, "zip": shp_zip, "parts_zip": parts_zip, "ground_zip": ground_zip}}
    if E:                                                # 0.4.4: only with hand edits (else the record of 0.4.3)
        rec["plot_edits"] = E
        rec["hand_rule"] = HAND_RULE
        if any_partial(M["polygons"]):                   # 0.4.6: a reading put back with some of its values
            rec["part_rule"] = PART_RULE
    if not legacy_columns(CU):
        # a file cleaned under its own column names (an Operations Center export ...): the columns read, said in the
        # record (a file with OCED's names keeps the record of before, byte for byte)
        rec["columns"] = {k: CU.get(k) for k in ("yield", "distance_ft", "width_ft", "heading", "moisture",
                                                 "speed_mph", "duration_s", "harvester_width_ft")}
    # 0.4.0: the report's figures of the plots (small_area_figures), drawn from M once everything above is written;
    # a figure that cannot be drawn never stops the measure (the report then has the tables only)
    from engine.clean import small_area_figures as saf
    try:
        figs, finfo = saf.write_figures(fl, M, out_dir, tag, cols)
    except Exception as e:                           # noqa: BLE001 - the record stands without its figures
        saf.remove_figures(out_dir, tag)
        figs, finfo = {}, {}
        log(f"  WARNING: the small area's figures could not be drawn: {type(e).__name__}: {e}")
    if figs:                                         # flat keys: every value of rec['files'] stays a path
        rec["files"].update({f"fig_{k}": v for k, v in figs.items()})
        rec["figures"] = finfo
    if dnote:
        log("  " + dnote)
    for p in rec["polygons"]:
        log("  " + polygon_text(p))
    return rec


def _json_polys(polys: list) -> list:
    """The polygons of measure_all as JSON-safe dicts (numpy numbers to floats)."""
    def fix(v):
        if isinstance(v, dict):
            return {k: fix(x) for k, x in v.items()}
        if isinstance(v, (list, tuple)):
            return [fix(x) for x in v]
        if isinstance(v, (np.bool_,)):
            return bool(v)
        if isinstance(v, (np.integer,)):
            return int(v)
        if isinstance(v, (np.floating,)):
            return float(v)
        return v
    return [fix(p) for p in polys]


def ground_frame(M: dict) -> gpd.GeoDataFrame | None:
    """Every reading touching a polygon as grain / ground counts it, one row per reading and polygon (WGS 84): the
    logged strip clipped by the line, with SA_Poly, SA_Src (flagged / decoded), SA_Row (its row in that file),
    SA_Status (kept / removed / hand / left_out), SA_Yld (dry bu/ac as imported), SA_Share, SA_ClipAc, SA_GrndAc (its
    part of the ground), SA_Grain (bu), SA_SMSin (1: counted by SMS's query). SA_Grain sums to the grain and SA_GrndAc
    to the ground of each polygon. None when no reading has an area inside."""
    out = []
    for name, D in (M.get("ground_rows") or {}).items():
        for j in range(len(D["idx"])):
            if not D["touch"][j] or D["part"][j] is None:
                continue
            out.append({"SA_Poly": str(name)[:80], "SA_Src": str(D["src"][j]), "SA_Row": int(D["row"][j]),
                        "SA_Status": str(D["status"][j]), "SA_Yld": float(D["yield"][j]),
                        "SA_Share": float(D["share"][j]), "SA_ClipAc": float(D["clip_ac"][j]),
                        "SA_GrndAc": float(D["ground_ac"][j]), "SA_Grain": float(D["grain"][j]),
                        "SA_SMSin": int(bool(D["sms_in"][j])), "geometry": D["part"][j]})
    if not out:
        return None
    return gpd.GeoDataFrame(out, geometry="geometry", crs=M["crs"]).to_crs(4326)


def write_ground(M: dict, out_dir: str, tag: str) -> str | None:
    """<tag>_small_area_ground.zip (ground_frame as a polygon shapefile), or None."""
    G = ground_frame(M)
    base = os.path.join(out_dir, f"{tag}_small_area_ground")
    exts = (".shp", ".shx", ".dbf", ".prj", ".cpg")
    for e in exts + (".zip",):
        if os.path.exists(base + e):
            os.remove(base + e)
    if G is None:
        return None
    G["geometry"] = G.geometry.apply(lambda q: q if q.geom_type in ("Polygon", "MultiPolygon") else q.buffer(0.0))
    G = G[~G.geometry.is_empty]
    if not len(G):
        return None
    G.to_file(base + ".shp", driver="ESRI Shapefile", encoding="utf-8")
    with zipfile.ZipFile(base + ".zip", "w", zipfile.ZIP_DEFLATED) as z:
        for e in exts:
            if os.path.exists(base + e):
                z.write(base + e, os.path.basename(base + e))
                os.remove(base + e)
    return base + ".zip"


def parts_frame(M: dict) -> gpd.GeoDataFrame | None:
    """The counted parts of the strips, one row per reading and polygon it counts in (WGS 84): SA_Poly, SA_Row (the
    row of the flagged file), SA_Share, SA_Area_ac, SA_Yld_Dr, SA_Bu, SA_Rule, SA_Why. SA_Bu sums to the table's total
    dry bu of each polygon. None when no reading counts."""
    out = []
    for name, D in (M.get("readings") or {}).items():
        c = np.flatnonzero(np.asarray(D["counted"], bool))
        for j in c:
            out.append({"SA_Poly": str(name)[:80], "SA_Row": int(D["idx"][j]), "SA_Share": float(D["share"][j]),
                        "SA_Area_ac": float(D["area_ac"][j]), "SA_Yld_Dr": float(D["yield"][j]),
                        "SA_Bu": float(D["bu"][j]), "SA_Rule": M["rule"],
                        "SA_Why": ((("put back by hand in this plot"
                                     # 0.4.6: with some of its values only
                                     + (f" without its {part_words(partial_of(D, D['idx'][j])['left_out'])}"
                                        if partial_of(D, D["idx"][j]) else "") + "; "
                                     if D.get("hand") is not None and D["hand"][j] == "put_back" else "")
                                    + WHY[D["why"][j]])[:250]),
                        "geometry": D["part"][j]})
    if not out:
        return None
    return gpd.GeoDataFrame(out, geometry="geometry", crs=M["crs"]).to_crs(4326)


def write_parts(M: dict, out_dir: str, tag: str) -> str | None:
    """<tag>_small_area_parts.zip (parts_frame as a polygon shapefile), or None when no reading counts."""
    G = parts_frame(M)
    base = os.path.join(out_dir, f"{tag}_small_area_parts")
    exts = (".shp", ".shx", ".dbf", ".prj", ".cpg")
    for e in exts + (".zip",):
        if os.path.exists(base + e):
            os.remove(base + e)
    if G is None:
        return None
    G = G[[c for c in G.columns if c != "geometry"] + ["geometry"]]
    G["geometry"] = G.geometry.apply(lambda q: q if q.geom_type in ("Polygon", "MultiPolygon") else q.buffer(0.0))
    G.to_file(base + ".shp", driver="ESRI Shapefile", encoding="utf-8")
    with zipfile.ZipFile(base + ".zip", "w", zipfile.ZIP_DEFLATED) as z:
        for e in exts:
            if os.path.exists(base + e):
                z.write(base + e, os.path.basename(base + e))
                os.remove(base + e)
    return base + ".zip"


def detail_of(flagged_path: str, polygons_path: str, rule: str = DEFAULT_RULE, margin_m: float = 10.0,
              method: str | None = None, decoded: str | None = None, interior_m: float = 0.0,
              cv_pct=None, plot_edits: dict | None = None) -> dict:
    """measure() of a cleaning's flagged file (a .zip or a .shp) and a polygon file, with the per-reading rows of the
    readings within margin_m of the polygons: what the app's map of the small area draws. With method (0.3.7):
    measure_all, so the rows of grain / ground (ground_rows) are there too, the decoded file given or found, and the
    hand edits of the plots (0.4.4) applied."""
    fl = _read_flagged(flagged_path)
    polys, _ = read_polygons(polygons_path)
    R = cleaning_record(flagged_path)               # the columns the cleaning read, from its record
    cols = columns_of(fl, R)
    if method is None:
        return measure(fl, polys, rule, detail_margin_m=margin_m, cols=cols)
    D, _p, _im, _note = _decoded_for(flagged_path, decoded, None, R)
    rk = reuse_key("detail", flagged_path, polygons_path, margin_m=margin_m)     # 0.4.6: the plots not changed kept
    M = measure_all(fl, polys, rule, method, decoded=D, cv_pct=cv_pct, interior_m=interior_m,
                    detail_margin_m=margin_m, cols=cols, plot_edits=plot_edits, reuse=reuse_get(rk))
    reuse_put(rk, M)
    # 0.4.6: the rows say whether the cleaning set readings aside at a field boundary (clipped_by_boundary); a copy
    # of each polygon's rows (their arrays shared), display only
    bc = boundary_set_aside(R)
    M["ground_rows"] = {n_: dict(G_, boundary_clip=bc) for n_, G_ in (M.get("ground_rows") or {}).items()}
    return M


def _f(v, d=2):
    return "-" if v is None else f"{float(v):,.{d}f}"


def polygon_text(p: dict) -> str:
    k, r = p["kept"], p["raw"]
    G, Q = p.get("ground"), p.get("sms")
    lead = ""
    if G:
        lead = (f"grain / ground {_f(G.get('grain_bu'))} bu / {_f(G.get('ground_ac'), 3)} ac = "
                f"{_f(G.get('dry_yield_bu_ac'))} bu/ac ({G.get('readings', 0):,} readings, ground "
                f"{_f(G.get('ground_pct'), 0)} % of the polygon)"
                + (f"; as SMS's query {Q.get('readings', 0):,} readings, {_f(Q.get('area_ac'), 3)} ac, "
                   f"{_f(Q.get('dry_yield_bu_ac'))} bu/ac" if Q else "") + "; cleaned map average: ")
    return (f"{p['name']} ({p['area_ac']:,.3f} ac): {lead}{k['readings']:,} readings, {_f(k['area_ac'], 3)} ac, "
            f"{_f(k['total_dry_bu'])} bu, {_f(k['dry_yield_bu_ac'])} bu/ac after the cleaning; without it "
            f"{r['readings']:,} readings, {_f(r['area_ac'], 3)} ac, {_f(r['total_dry_bu'])} bu, "
            f"{_f(r['dry_yield_bu_ac'])} bu/ac; the cleaning removed {r.get('removed_by_cleaning', 0):,}"
            + (" (" + ", ".join(f"{s} {n}" for s, n in (r.get("removed_by_step") or {}).items()) + ")"
               if r.get("removed_by_step") else "")
            + (f"; in this plot by hand: {hand_count_text(p['hand'])}" if p.get("hand") else ""))


def summary_text(rec: dict) -> str:
    """The line of the cleaning record / report."""
    return (f"small area cut after the cleaning: {len(rec['polygons'])} polygon(s) of {rec['file']}, figure "
            f"{method_text(rec)}, rule {rec['rule_text']}: " + "; ".join(polygon_text(p) for p in rec["polygons"]))


def plot_names_said(m, n) -> str:
    """The sentence of a plots figure's caption on the plot names it writes: m of the n plots' names fit inside their
    plot (None: not counted, as every name written)."""
    if m is None or m >= n:
        return "Each plot's name is written inside it."
    if m <= 0:
        return "No plot name fits its plot at this scale; the table and the bar chart name every plot."
    return (f"The names of {m:,} of the {n:,} plots are written inside them; the others are left out where they "
            "would overlap another name or not fit their plot at this scale (the table and the bar chart name "
            "every plot).")


def report_section(story, R, num) -> int:
    """The section 'Small area' of the cleaning report (engine/report/clean_report.make_report); returns num + 1."""
    from reportlab.platypus import Paragraph
    from engine.report import clean_report as cr
    X = R["small_area"]
    e_ = cr._e
    story.append(Paragraph(f"{num}. Small area (cut after the cleaning)", cr.H2))
    if X.get("method"):
        story.append(Paragraph(e_(
            f"Polygon file {X['file']}. The figure: {X.get('method_text')} ({X.get('method_help')}). Grain / ground: "
            f"{X.get('ground_rule')}. Beside it the cleaned map average (the 0.3.6 figure: the kept readings under the "
            f"edge rule {X['rule_text']}) and as SMS's query (the kept readings whose whole strip is inside, their "
            "grain / their own area)."
            + (f" The polygons lose {X['interior_m']:g} m off each end along their long axis (the ends of a pass read "
               "low, so the interior reads higher than the whole pass)." if X.get("interior_m") else "")
            + (f" {X['decoded']['note']}." if (X.get("decoded") or {}).get("note") else
               f" The readings the import left out read from {X['decoded'].get('file')}.")), cr.BODY))
        rows = [["Polygon", "Grain / ground", "Grain bu", "Ground ac", "Ground %", "Cleaned map", "SMS query",
                 "Spread", "Calibration"]]
        for p in X["polygons"]:
            G, Q = p.get("ground") or {}, p.get("sms") or {}
            sp, ca = G.get("spread") or {}, p.get("calibration") or {}
            rows.append([e_(str(p["name"])), _f(G.get("dry_yield_bu_ac")), _f(G.get("grain_bu")),
                         _f(G.get("ground_ac"), 3), _f(G.get("ground_pct")), _f(p["kept"].get("dry_yield_bu_ac")),
                         _f(Q.get("dry_yield_bu_ac")),
                         (f"+- {sp['pct']:.2f} %" if sp.get("pct") is not None else "-"),
                         (f"+- {ca['half']:.2f}" if ca.get("half") is not None else "-")])
        w = cr.TEXT_W / 9.0
        story.append(cr._table(rows, [w] * 9, small=True))
        story.append(Paragraph(e_(
            "bu/ac dry. Spread: half the 95 % bootstrap range of the polygon's figure under the yield's variation "
            f"along the passes, in % of the figure (moving-block bootstrap along each pass, blocks of {BLOCK_M:g} m, "
            f"{N_BOOT:,} draws, fixed seed); it leaves out the monitor's calibration error. "
            + (f"Calibration (95 %): +- 1.96 x CV {X['cv_pct']:g} % x the figure; it covers comparisons between "
               "polygons of the same combine and day; the absolute level also needs a scale level (grower's weight)."
               if X.get("cv_pct") else "No calibration CV given: no calibration range.")), cr.BODY))
        warn = [f"{p['name']}: {(p.get('ground') or {}).get('transient_ground_pct'):.0f} % of the ground is the "
                f"first or last {TRANSIENT_M:g} m of a pass (filling / emptying)"
                for p in X["polygons"] if (p.get("ground") or {}).get("transient_warning")]
        warn += [removed_warning_text(p) for p in X["polygons"] if (p.get("ground") or {}).get("removed_warning")]
        warn += [above_max_text(p) for p in X["polygons"] if (p.get("ground") or {}).get("above_max_left_out")]
        for line in warn + list(X.get("notes") or []):
            story.append(Paragraph(e_(line), cr.BODY))
        if X.get("pairs"):
            prow = [["Polygon", "minus", "Difference bu/ac", "+- (95 %)", "Beyond the range"]]
            for q in X["pairs"]:
                prow.append([e_(str(q["a"])), e_(str(q["b"])), _f(q["diff"]), _f(q["half"]),
                             "yes" if q["beyond"] else "no"])
            w5 = cr.TEXT_W / 5.0
            story.append(cr._table(prow, [w5] * 5, small=True))
        if X.get("plot_edits"):                     # 0.4.4: only with hand edits (else the section of 0.4.3)
            hand_report(story, X)
        report_figures(story, X)
        story.append(Paragraph(e_("The cleaned map average in detail (the readings the cleaning kept, and the "
                                  "readings as imported):"), cr.BODY))
    else:
        story.append(Paragraph(e_(f"Polygon file {X['file']}; edge rule: {X['rule_text']}. Measured by OCED 0.3.6: "
                                  f"its figure is the {LEGACY_METHOD_TEXT}. The readings the whole-field cleaning "
                                  f"kept, counted in each polygon ({X['yield_rule']}; positions from "
                                  f"{X['position']}).") , cr.BODY))
    rows = [["Polygon", "Set", "Readings", "Acres", "Dry bu", "bu/ac", "Mean", "SD", "Removed"]]
    for p in X["polygons"]:
        for s, lab in (("kept", "cleaned"), ("raw", "as imported")):
            f = p[s]
            rows.append([e_(str(p["name"])), lab, f"{f['readings']:,}", _f(f["area_ac"], 3), _f(f["total_dry_bu"]),
                         _f(f["dry_yield_bu_ac"]), _f(f["mean_bu_ac"]), _f(f["sd_bu_ac"]),
                         (e_(", ".join(f"{k} {v}" for k, v in (f.get("removed_by_step") or {}).items()) or "0")
                          if s == "raw" else "")])
    w = cr.TEXT_W / 9.0
    story.append(cr._table(rows, [w] * 9, small=True))
    return num + 1


def report_figures(story, X: dict):
    """0.4.0: the small area's figures in its report section (small_area_figures: X['files']['fig_map'], 'fig_inside',
    'fig_bars_1' ... with X['figures']): the clean map with the plots, the readings inside the plots and the yield of
    every plot with its spread, each with its bold title and caption, kept together on a page. Nothing when the record
    has none (a small area measured before 0.4.0, or a figure that could not be drawn)."""
    from reportlab.platypus import KeepTogether, Paragraph
    from engine.report import clean_report as cr
    F = {k[len("fig_"):]: v for k, v in (X.get("files") or {}).items() if str(k).startswith("fig_")}
    I = X.get("figures") or {}
    if not F:
        return
    e_ = cr._e
    n = int(I.get("n_plots") or len(X.get("polygons") or []))
    scale = (f"Colours: the dry yield (bu/ac) on the report's scale, red below the clean map's mean "
             f"({_f(I.get('mean'))} bu/ac, yellow) and green above it, from {_f(I.get('lo'))} to {_f(I.get('hi'))} "
             "bu/ac (the 2nd to the 98th percentile of the clean map; beyond it the end colours).")

    def names_said(k):
        return plot_names_said(I.get(k), n)

    def block(path, title, caption, max_h):
        if path and os.path.exists(path):
            story.append(KeepTogether([Paragraph(title, cr.BODY), cr._image(path, cr.TEXT_W, max_h),
                                       Paragraph(e_(caption), cr.CAP)]))
    block(F.get("map"), "<b>The plots on the clean map</b>",
          f"The {I.get('n_kept', 0):,} readings the cleaning kept, each drawn as the strip it swept (distance x "
          "width, as the clean file holds them), with the outlines of the "
          f"{n:,} plots of {X.get('file', '')} in navy. {names_said('names_map')} {scale}", 4.6 * cr.inch)
    rem = [f"{I[k]:,} reading(s) {w}" for k, w in (("n_removed", "removed by the cleaning (orange edge)"),
                                                   ("n_hand", "removed by hand (purple edge)"),
                                                   ("n_left_out", "left out by the import (blue edge)")) if I.get(k)]
    block(F.get("inside"), "<b>The readings inside the plots</b>",
          f"The part of each reading's strip inside its plot, as grain / ground counts it ({I.get('n_parts', 0):,} "
          "parts; the strips as logged, clipped by the plot's line), coloured by the reading's dry yield as "
          "imported, the plots' outlines in navy"
          + (f"; among them the parts of {', '.join(rem)}" if rem else "") + f". {names_said('names_inside')} "
          f"{scale} The same colours as the map above: the same colour is the same yield.", 4.6 * cr.inch)
    bars = [F[k] for k in sorted((k for k in F if str(k).startswith("bars_")), key=lambda k: int(k.split("_")[1]))]
    for i, p in enumerate(bars):
        more = (f" Part {i + 1} of {len(bars)}: up to {I.get('per_row', 20)} plots a row." if len(bars) > 1 else
                f" Up to {I.get('per_row', 20)} plots a row." if n > int(I.get("per_row") or 20) else "")
        block(p, "<b>Yield of the plots</b>" + (f" ({i + 1} of {len(bars)})" if len(bars) > 1 else ""),
              "Each plot's yield, grain / ground (bu/ac dry; the value written over its bar, two decimals), in the "
              "table's order. The light blue error bar is the spread inside the plot: the 95 % bootstrap range of "
              f"the plot's figure under the yield's variation along the passes (moving-block bootstrap along each "
              f"pass, blocks of {BLOCK_M:g} m, {N_BOOT:,} draws); it leaves out the monitor's calibration error."
              + (f" {I['n_no_figure']:,} plot(s) without a reading inside: no bar." if I.get("n_no_figure") else "")
              + more, 7.0 * cr.inch)


# ================================================================================================================
# 0.3.7, section J: the small area's yield is grain / ground
# ================================================================================================================

def method_key(method) -> str:
    m = str(method or DEFAULT_METHOD).strip().lower()
    alias = {"grain": "ground", "grain/ground": "ground", "grain_ground": "ground", "clean": "cleaned",
             "map": "cleaned", "average": "cleaned", "query": "sms", "full": "sms"}
    m = alias.get(m, m)
    if m not in METHODS:
        raise ValueError(f"small area method {method!r}: use one of {', '.join(METHODS)}")
    return m


def method_text(rec: dict) -> str:
    """The name of the figure a small-area record leads with; a record of 0.3.6 (no method) is its cleaned map
    average."""
    m = rec.get("method") if isinstance(rec, dict) else None
    return METHODS.get(m, LEGACY_METHOD_TEXT) if m else LEGACY_METHOD_TEXT


def interior_polygons(polys: gpd.GeoDataFrame, metres: float, crs) -> tuple:
    """The polygons with `metres` taken off each end along their long axis (the long side of the minimum rotated
    rectangle), in `crs` (projected). Returns (polygons, notes); a polygon shorter than 2 x metres is left whole with a
    note."""
    P = polys.to_crs(crs).copy()
    notes, out = [], []
    for name, g in zip(P["name"], P.geometry):
        c = np.asarray(g.minimum_rotated_rectangle.exterior.coords)[:4]
        e = np.diff(np.vstack([c, c[:1]]), axis=0)
        k = int(np.argmax(np.hypot(e[:, 0], e[:, 1])))
        u = e[k] / max(float(np.hypot(*e[k])), 1e-12)
        v = np.array([-u[1], u[0]])
        o = np.asarray(g.centroid.coords[0])
        pts = np.vstack([np.asarray(q.exterior.coords) for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon"])
        s_ = (pts - o) @ u
        t_ = (pts - o) @ v
        s0, s1 = float(s_.min()) + metres, float(s_.max()) - metres
        if s1 <= s0:
            notes.append(f"{name}: shorter than 2 x {metres:g} m along its long axis: measured whole")
            out.append(g)
            continue
        t0, t1 = float(t_.min()) - 1.0, float(t_.max()) + 1.0
        band = shapely.Polygon([o + u * s0 + v * t0, o + u * s1 + v * t0, o + u * s1 + v * t1, o + u * s0 + v * t1])
        out.append(shapely.intersection(g, band))
    P["geometry"] = out
    return P, notes


def grid_convergence_deg(lon, lat, crs) -> np.ndarray:
    """The grid azimuth (deg, clockwise from grid north) of true north at each point, in the projected crs: a
    heading measured from true north is heading + this on the grid (the meridian convergence; about 2 deg on a
    field 2 to 3 deg of longitude from its UTM zone's central meridian)."""
    from pyproj import Transformer
    lon, lat = np.asarray(lon, float), np.asarray(lat, float)
    out = np.zeros(len(lon))
    ok = np.isfinite(lon) & np.isfinite(lat)
    if not ok.any():
        return out
    T = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
    x0, y0 = T.transform(lon[ok], lat[ok])
    x1, y1 = T.transform(lon[ok], lat[ok] + 1e-4)
    out[ok] = np.degrees(np.arctan2(np.asarray(x1) - np.asarray(x0), np.asarray(y1) - np.asarray(y0)))
    return out


def _key_text(v) -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return ""
    if isinstance(v, (int, np.integer)) or (isinstance(v, float) and float(v).is_integer()):
        return str(int(v))
    return str(v).strip()


def find_decoded(flagged_path, R: dict | None = None):
    """(decoded file, import record) of a cleaning: the import's file of every reading (its record's all_readings,
    found again by its name in the work's decoded/ folder when the record names it by its name only or the work was
    moved) and the import record (R['sms_import'] or R['settings']['sms_import']); R None: the cleaning JSON next to
    the flagged file (<tag>_flagged.zip -> <tag>_cleaning.json). (None, record) when no decoded file is reachable."""
    if R is None and flagged_path:
        R = cleaning_record(flagged_path)
    if not isinstance(R, dict):
        return None, None
    IM = R.get("sms_import") if isinstance(R.get("sms_import"), dict) else None
    if IM is None and isinstance(R.get("settings"), dict) and isinstance(R["settings"].get("sms_import"), dict):
        IM = R["settings"]["sms_import"]
    if not isinstance(IM, dict) or not IM.get("all_readings"):
        return None, IM
    p = str(IM["all_readings"])
    if os.path.isabs(p) and os.path.exists(p):
        return p, IM
    name = os.path.basename(p)
    d = (R.get("files") or {}).get("dir") or (os.path.dirname(os.path.abspath(str(flagged_path)))
                                              if flagged_path else None)
    if d:
        for up in (os.path.dirname(d), os.path.dirname(os.path.dirname(d))):
            q = os.path.join(up, "decoded", name)
            if os.path.exists(q):
                return q, IM
    return None, IM


def _passes(machine, dataset, order, x, y, heading, length_m) -> tuple:
    """(pass id, distance from the pass start to the reading's start, distance from the reading's end to the pass
    end), in metres: the readings of one combine in time order; a new pass at a change of machine or dataset, a
    heading change of more than PASS_TURN_DEG or a step longer than PASS_STEP[0] x the distance + PASS_STEP[1] m."""
    n = len(x)
    pid = np.zeros(n, np.int64)
    if n == 0:
        return pid, np.zeros(0), np.zeros(0)
    o = np.lexsort((order, machine))
    m, ds, xs, ys = machine[o], dataset[o], x[o], y[o]
    hd, L = np.nan_to_num(heading[o]), np.nan_to_num(length_m[o])
    new = np.ones(n, bool)
    if n > 1:
        dh = np.abs((hd[1:] - hd[:-1] + 180.0) % 360.0 - 180.0)
        step = np.hypot(xs[1:] - xs[:-1], ys[1:] - ys[:-1])
        new[1:] = ((m[1:] != m[:-1]) | (ds[1:] != ds[:-1]) | (dh > PASS_TURN_DEG)
                   | ~np.isfinite(step) | (step > PASS_STEP[0] * L[1:] + PASS_STEP[1]))
    ps = np.cumsum(new) - 1
    pid[o] = ps
    cum = pd.Series(L).groupby(ps).cumsum().to_numpy()
    tot = pd.Series(L).groupby(ps).transform("sum").to_numpy()
    start = np.zeros(n)
    rest = np.zeros(n)
    start[o] = cum - L
    rest[o] = tot - cum
    return pid, start, rest


def _time_order(times, records) -> np.ndarray:
    """A number per reading that orders them in time (the Time text parsed; else the record id; else the file
    order)."""
    n = len(times)
    tt = pd.to_datetime(pd.Series(list(times), dtype=object).replace({"": None}), errors="coerce", format="mixed")
    if tt.notna().any():
        v = tt.to_numpy(dtype="datetime64[ns]").astype(np.int64).astype(float)
        v[~tt.notna().to_numpy()] = np.inf
        return v
    rec = pd.to_numeric(pd.Series(list(records), dtype=object), errors="coerce").to_numpy(float)
    return np.where(np.isfinite(rec), rec, np.arange(n, dtype=float))


def _same_spot(lon_a, lat_a, lon_b, lat_b) -> bool:
    """True when two logged positions (WGS 84) are one: within SAME_SPOT_DEG in longitude and in latitude; a position
    missing on either side does not tell two readings apart (True), as the machine + time alone did before 0.4.0."""
    if not (math.isfinite(lon_a) and math.isfinite(lat_a) and math.isfinite(lon_b) and math.isfinite(lat_b)):
        return True
    return abs(lon_a - lon_b) <= SAME_SPOT_DEG and abs(lat_a - lat_b) <= SAME_SPOT_DEG


class _Spots:
    """The positions of a set of readings, found again by position: a reading at the same spot (_same_spot) as one of
    them is among the cells next to its own (cells of SAME_SPOT_DEG), so a machine + time holding many readings (a
    time column that holds the date only) is still read in one pass."""

    def __init__(self, lon, lat):
        self.lon, self.lat = lon, lat
        self.cells: dict = {}
        self.missing: list = []                       # readings without a position: at the same spot as any
        self.order: list = []
        self.rank: dict = {}

    @staticmethod
    def _cell(x, y):
        return math.floor(x / SAME_SPOT_DEG), math.floor(y / SAME_SPOT_DEG)

    def add(self, i):
        self.rank[i] = len(self.order)
        self.order.append(i)
        x, y = self.lon[i], self.lat[i]
        if math.isfinite(x) and math.isfinite(y):
            self.cells.setdefault(self._cell(x, y), []).append(i)
        else:
            self.missing.append(i)

    def first_at(self, x, y):
        """The first reading added (in the order added) at the same spot as (x, y), or None."""
        if not self.order:
            return None
        if not (math.isfinite(x) and math.isfinite(y)):
            return self.order[0]
        found = list(self.missing[:1])
        cx, cy = self._cell(x, y)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for k in self.cells.get((cx + dx, cy + dy), ()):
                    if _same_spot(self.lon[k], self.lat[k], x, y):
                        found.append(k)
                        break
        return min(found, key=self.rank.get) if found else None


def _nearest_free(flon, flat, cand, dlon, dlat):
    """For each flagged reading (flon, flat; in order) the nearest decoded reading of cand not taken before (distances
    in degrees, the longitude scaled by the cosine of the latitude): a dict {flagged position in the list: decoded
    reading}; a flagged reading has none once every one is taken. Every distance for a few readings, else a k-d tree
    (a machine + time holding many readings)."""
    out = {}
    if not cand or not flon:
        return out
    c = math.cos(math.radians(next((v for v in flat if math.isfinite(v)), 0.0)))
    pts = np.array([[dlon[j] * c, dlat[j]] if math.isfinite(dlon[j]) and math.isfinite(dlat[j]) else [np.inf, np.inf]
                    for j in cand], float)
    free = np.ones(len(cand), bool)
    if len(cand) * len(flon) <= 250_000:                 # a few readings: every distance
        for q, (x, y) in enumerate(zip(flon, flat)):
            if not free.any():
                break
            if math.isfinite(x) and math.isfinite(y):
                d = np.hypot(pts[:, 0] - x * c, pts[:, 1] - y)
            else:
                d = np.full(len(cand), np.inf)
            d = np.where(free & np.isfinite(d), d, np.inf)
            k = int(np.argmin(d)) if np.isfinite(d).any() else int(np.flatnonzero(free)[0])
            free[k] = False
            out[q] = cand[k]
        return out
    from scipy.spatial import cKDTree
    ok = np.isfinite(pts).all(axis=1)
    tree = cKDTree(pts[ok]) if ok.any() else None
    back = np.flatnonzero(ok)
    for q, (x, y) in enumerate(zip(flon, flat)):
        if not free.any():
            break
        k = None
        if tree is not None and math.isfinite(x) and math.isfinite(y):
            n_ask = 8
            while k is None:
                n_ask = min(n_ask, len(back))
                _, ii = tree.query([x * c, y], k=n_ask)
                for t in np.atleast_1d(ii):
                    if t < len(back) and free[back[t]]:
                        k = int(back[t])
                        break
                if k is None and n_ask >= len(back):
                    break
                n_ask *= 4
        if k is None:
            k = int(np.flatnonzero(free)[0])
        free[k] = False
        out[q] = cand[k]
    return out


def _match_decoded(A: dict, decoded: gpd.GeoDataFrame, dm, dt) -> np.ndarray:
    """Per reading of the decoded file: True when it is not in the flagged file (A: its readings; dm / dt: the decoded
    readings' machine and time). A machine + time the flagged file does not hold: not in it. A machine + time held by
    one reading on each side: the same reading (as before 0.4.0). A machine + time held by several readings on either
    side (a point export whose times are whole seconds: two readings of one combine in one second): the readings told
    apart by their logged position (the flagged file's X_log / Y_log against the decoded file's point): a decoded
    reading at the position of a flagged one is in the flagged file; a flagged reading at no decoded position (its
    point moved, a flagged file without X_log / Y_log) takes the nearest decoded reading of its machine + time still
    unmatched; the decoded readings left are not in the flagged file."""
    have: dict = {}
    for i, k in enumerate(zip(A["machine"].tolist(), A["time"].tolist())):
        have.setdefault(k, []).append(i)
    keys = list(zip(dm.tolist(), dt.tolist()))
    new = np.array([k not in have for k in keys], bool)
    cnt: dict = {}
    for k in keys:
        cnt[k] = cnt.get(k, 0) + 1
    many = {k for k, c in cnt.items() if k in have and k[1] != "" and (c > 1 or len(have[k]) > 1)}
    if not many:
        return new
    dj = [j for j, k in enumerate(keys) if k in many]
    gl = gpd.GeoSeries(decoded.geometry.values[dj], crs=decoded.crs or "EPSG:4326").to_crs(4326)
    dlon = dict(zip(dj, gl.x.to_numpy(float).tolist()))
    dlat = dict(zip(dj, gl.y.to_numpy(float).tolist()))
    by: dict = {}
    for j in dj:
        by.setdefault(keys[j], []).append(j)
    lon, lat = A["lon"], A["lat"]
    for k, Dk in by.items():
        Fk = have[k]
        F = _Spots(lon, lat)
        for f in Fk:
            F.add(f)
        present, hit = set(), set()
        for j in Dk:
            f = F.first_at(dlon[j], dlat[j])
            if f is not None:
                present.add(j)
                hit.add(f)
        # a flagged reading at no decoded position (its point moved, no X_log / Y_log): the nearest one still free,
        # unless it is a copy of a flagged reading matched (the same spot)
        H = _Spots(lon, lat)
        for f in Fk:
            if f in hit:
                H.add(f)
        alone = []
        for f in Fk:
            if f not in hit and H.first_at(lon[f], lat[f]) is None:
                alone.append(f)
                H.add(f)
        if alone:
            rest = [j for j in Dk if j not in present]
            took = _nearest_free([lon[f] for f in alone], [lat[f] for f in alone], rest, dlon, dlat)
            present.update(took.values())
        for j in Dk:
            new[j] = j not in present
    return new


def _logged_twice(A: dict) -> tuple:
    """(dup, apart): dup True for a reading that repeats an earlier one of the same machine, time and logged position
    (_same_spot; the first kept); apart = the readings that share their machine and time with an earlier reading but
    not its position, each a reading of its own. Readings without a time are never one."""
    tm = pd.Series(list(A["time"])).astype(str)
    kk = pd.Series([f"{a}\x00{b}" for a, b in zip(A["machine"], A["time"])])
    cand = (kk.duplicated(keep="first") & (tm != "")).to_numpy()
    dup = cand.copy()
    if not cand.any():
        return dup, 0
    lon, lat = A["lon"], A["lat"]
    groups: dict = {}
    for i in np.flatnonzero((kk.duplicated(keep=False) & (tm != "")).to_numpy()).tolist():
        g = groups.get(kk.iat[i])
        if g is None:
            g = groups[kk.iat[i]] = _Spots(lon, lat)
        if g.first_at(lon[i], lat[i]) is None:
            dup[i] = False
            g.add(i)
        else:
            dup[i] = True
    return dup, int(cand.sum() - dup.sum())


def ground_readings(flagged: gpd.GeoDataFrame, crs, decoded: gpd.GeoDataFrame | None = None,
                    grid_heading: bool = True, cols: dict | None = None) -> dict:
    """Every reading of the harvest file for grain / ground, as logged: the flagged file's readings (kept, removed by
    the cleaning or by hand) and, with `decoded` (sms_import.all_import_values of the decoded file), the readings the
    import left out (not in the flagged file, matched by machine + time, and by the logged position too where one
    machine + time holds several readings: _match_decoded); one reading logged twice (the same machine, time and
    logged position: _logged_twice) counted once. Arrays
    in `crs`: x, y (the logged point), heading (deg on the grid: true north corrected by the meridian convergence when
    grid_heading), len_m, wid_m, full_ac (distance x width), yield (dry bu/ac as imported), moisture, src ('flagged' /
    'decoded'), row (in its file), keep, rem (Rem_By), step (the import's left-out step), machine, time, record,
    pass, from_start_m, to_end_m, fp (the strips); and notes, duplicates, decoded_added, convergence_deg (mean),
    yield_column (the flagged file's yield read). cols: the columns the cleaning used (columns_of; None: found in the
    flagged file as the cleaning finds them)."""
    P = prepare(flagged, cols)
    lab = _labels(flagged, P["columns"])
    n0 = len(flagged)
    pts = gpd.GeoSeries(shapely.points(P["raw"]["x"], P["raw"]["y"]), crs=P["raw"]["crs"])
    ll = pts.to_crs(4326)
    pm = pts.to_crs(crs)
    dc = P["columns"]
    dset = (np.array([_key_text(v) for v in flagged[dc["dataset"]].tolist()], dtype=object)
            if dc.get("dataset") in flagged.columns else np.full(n0, "", object))
    A = {"x": pm.x.to_numpy(float), "y": pm.y.to_numpy(float), "lon": ll.x.to_numpy(float),
         "lat": ll.y.to_numpy(float), "heading": np.asarray(P["heading"], float),
         "len_ft": np.asarray(P["raw"]["len_ft"], float), "wid_ft": np.asarray(P["raw"]["wid_ft"], float),
         "yield": np.asarray(P["raw"]["yield"], float), "moisture": np.asarray(P["moist"], float),
         "src": np.full(n0, "flagged", object), "row": np.arange(n0), "keep": np.asarray(P["keep"], bool),
         "rem": np.asarray(P["rem"], object), "step": np.full(n0, "", object),
         "machine": np.asarray(lab["machine"], object), "time": np.asarray(lab["time"], object),
         "record": np.asarray(lab["order"], object), "dataset": dset}
    notes = []
    added = 0
    if decoded is not None and len(decoded):
        if not any(str(t) for t in A["time"]):
            notes.append("the flagged file has no time column: the readings of the decoded file cannot be matched; "
                         "grain / ground from the flagged file only")
        else:
            dm, dt = decoded["machine"].astype(str).to_numpy(), decoded["time"].astype(str).to_numpy()
            new = _match_decoded(A, decoded, dm, dt)
            if new.any():
                D = decoded[new]
                gp = gpd.GeoSeries(D.geometry.values, crs=decoded.crs or "EPSG:4326")
                gx, gl = gp.to_crs(crs), gp.to_crs(4326)
                k = int(new.sum())
                ext = {"x": gx.x.to_numpy(float), "y": gx.y.to_numpy(float), "lon": gl.x.to_numpy(float),
                       "lat": gl.y.to_numpy(float), "heading": D["heading"].to_numpy(float),
                       "len_ft": D["distance_ft"].to_numpy(float), "wid_ft": D["width_ft"].to_numpy(float),
                       "yield": D["dry_bu_ac"].to_numpy(float), "moisture": D["moisture"].to_numpy(float),
                       "src": np.full(k, "decoded", object), "row": np.flatnonzero(new),
                       "keep": np.zeros(k, bool), "rem": np.full(k, "", object),
                       "step": np.array([s_ or NOT_IN_FLAGGED for s_ in D["step"].astype(str)], object),
                       "machine": dm[new].astype(object), "time": dt[new].astype(object),
                       "record": D["order"].astype(str).to_numpy().astype(object),
                       "dataset": D["dataset"].astype(str).to_numpy().astype(object)}
                for key in A:
                    A[key] = np.concatenate([A[key], ext[key]])
                added = k
    # one reading logged twice (or the same reading in two files): the same machine, time and logged position,
    # counted once; two readings of one machine and time at two positions (a point export whose times are whole
    # seconds) are two readings
    n = len(A["x"])
    dup, apart = np.zeros(n, bool), 0
    if any(str(t) for t in A["time"]):
        dup, apart = _logged_twice(A)
        if apart:
            notes.append(f"{apart:,} reading(s) share the machine and the time of another reading but not its logged "
                         "position (times in whole seconds): each counted as a reading of its own")
    if dup.any():
        # the words of before 0.4.0 where no two readings shared a machine and time at two positions (the record
        # of such a file stays byte for byte)
        notes.append(f"{int(dup.sum()):,} reading(s) logged twice (same machine"
                     + (", time and position" if apart else " and time") + "): counted once")
        for key in A:
            A[key] = A[key][~dup]
        n = len(A["x"])
    conv = grid_convergence_deg(A["lon"], A["lat"], crs) if grid_heading else np.zeros(n)
    A["heading_true"] = A["heading"].copy()
    A["heading"] = np.nan_to_num(A["heading"]) + conv
    A["len_m"], A["wid_m"] = A["len_ft"] * FT_M, A["wid_ft"] * FT_M
    A["full_ac"] = np.nan_to_num(A["len_ft"]) * np.nan_to_num(A["wid_ft"]) / FT2_PER_AC
    A["order"] = _time_order(A["time"], A["record"])
    A["pass"], A["from_start_m"], A["to_end_m"] = _passes(A["machine"].astype(str), A["dataset"].astype(str),
                                                          A["order"], A["x"], A["y"], A["heading"], A["len_m"])
    A["fp"] = footprints(A["x"], A["y"], A["heading"], A["len_m"], A["wid_m"])
    A.update(notes=notes, duplicates=int(dup.sum()), decoded_added=int(added),
             convergence_deg=(float(np.nanmean(conv)) if n else 0.0), n=n, yield_column=P["yield_column"])
    return A


def _ground_parts(clipped, order) -> np.ndarray:
    """The part of the ground each clipped strip adds (ac): in time order, the area of the strip not already covered
    by an earlier one (the parts sum to the area of their union: the overlaps counted once)."""
    n = len(clipped)
    parts = np.zeros(n)
    if not n:
        return parts
    o = np.argsort(order, kind="stable")
    rank = np.empty(n, np.int64)
    rank[o] = np.arange(n)
    tree = shapely.STRtree(clipped)
    for i in range(n):
        g = clipped[i]
        if g is None or g.is_empty or g.area <= 0:
            continue
        nb = [int(j) for j in tree.query(g, predicate="intersects") if rank[int(j)] < rank[i]]
        if nb:
            prev = shapely.union_all([clipped[j] for j in nb])
            parts[i] = shapely.area(shapely.difference(g, prev))
        else:
            parts[i] = g.area
    return parts / M2_PER_AC


def _spread(yv, a, pid, seg_m, ground, name):
    """'Spread inside the polygon': a moving-block bootstrap along each pass (blocks of about BLOCK_M m of
    consecutive readings, N_BOOT draws, a seed fixed by SEED and the polygon's name), statistic grain / ground in the
    ratio form: sum(y a) / sum(a) of the readings drawn x sum(a) / ground of the readings measured. Returns {lo, hi,
    pct (half the 95 % range, % of the figure), point, passes, draws, block_m, seed} or None (nothing with an area).
    It is the sampling range of the polygon's figure under the yield's variation along the passes; the monitor's
    calibration error is not in it (the calibration range is)."""
    import zlib
    yv, a, pid, seg_m = (np.asarray(v) for v in (yv, a, pid, seg_m))
    ok = (a > 0) & np.isfinite(yv)
    if not ok.any() or ground <= 0:
        return None
    yv, a, pid, seg_m = yv[ok].astype(float), a[ok].astype(float), pid[ok], seg_m[ok].astype(float)
    fac = float(a.sum()) / ground
    point = float((yv * a).sum() / a.sum()) * fac
    rng = np.random.default_rng(SEED ^ zlib.crc32(str(name).encode("utf-8")))
    num = np.zeros(N_BOOT)
    den = np.zeros(N_BOOT)
    ups = pd.unique(pid)
    for p_ in ups:
        ix = np.flatnonzero(pid == p_)
        nn = len(ix)
        med = float(np.median(seg_m[ix]))
        k = int(max(1, min(nn, round(BLOCK_M / max(med, 1e-6)))))
        nb = int(np.ceil(nn / k))
        st_ = rng.integers(0, nn - k + 1, (N_BOOT, nb))
        take = (st_[:, :, None] + np.arange(k)[None, None, :]).reshape(N_BOOT, -1)[:, :nn]
        num += (yv[ix] * a[ix])[take].sum(axis=1)
        den += a[ix][take].sum(axis=1)
    est = num / den * fac
    lo, hi = (float(v) for v in np.percentile(est, [2.5, 97.5]))
    return {"lo": lo, "hi": hi, "pct": (100.0 * (hi - lo) / 2.0 / point if point else None), "point": point,
            "passes": int(len(ups)), "draws": N_BOOT, "block_m": BLOCK_M, "seed": SEED}


def measure_ground(A: dict, g, name: str, sms_in=None, margin_m: float = 0.0, drop=None, back=None) -> tuple:
    """Grain / ground of one polygon g (in the readings' crs) from ground_readings A: (figures, per-reading rows).
    Figures: readings (touching the polygon), readings_area (with an area inside), grain_bu, ground_ac,
    dry_yield_bu_ac (grain / ground), ground_pct (of the polygon), moisture_pct (grain-weighted), kept /
    removed_by_cleaning / removed_by_hand / import_left_out (readings), removed_grain_bu, left_out_grain_bu,
    below_min_ground_pct (the ground logged below the import's minimum), transient (readings in the first or last
    TRANSIENT_M m of a pass) and transient_ground_pct, transient_warning, no_yield, spread (_spread). Rows (the
    readings touching, and with margin_m those near): idx (in A), touch, share, full_ac, clip_ac, ground_ac (its part
    of the ground), yield, grain, status (kept / removed / hand / left_out), removed_by, step, machine, time, record,
    sms_in (counted by SMS's query), src, row, fp, part (the clipped strip), transient, len_ft, wid_ft. drop / back
    (0.4.4, the hand edits of this plot): the indices in A of the readings removed from this polygon by hand (they
    leave its figures: no grain, no part of the ground, no part drawn; 'touch' stays geometric) and of those put back
    (nothing changes here: grain / ground already counts them); the rows then say 'hand' ('removed' / 'put_back' /
    '')."""
    from engine.clean.manual_edits import STEP as HAND
    from engine.clean.yield_clean import IMPORT_MAX_STEP, IMPORT_MIN_STEP
    fps = A["fp"]
    tree = shapely.STRtree(fps)
    gm = g.buffer(float(margin_m)) if margin_m and margin_m > 0 else g
    near = np.sort(np.asarray(tree.query(gm, predicate="intersects"), np.int64))
    m = len(near)
    edited = drop is not None or back is not None
    dr = np.isin(near, np.asarray(list(drop) if drop is not None else [], np.int64)) if m else np.zeros(0, bool)
    # 0.4.8: a reading the import left out ABOVE its maximum (a yield it judged implausible, which the field's level
    # L leaves out too) is not grain of the polygon: out of grain and ground as a hand drop, its own grain said apart
    over = ((A["src"][near] == "decoded") & np.array([str(s_) == IMPORT_MAX_STEP for s_ in A["step"][near]], bool)
            if m else np.zeros(0, bool))
    touch = shapely.intersects(g, fps[near]) if m else np.zeros(0, bool)
    clipped = shapely.intersection(fps[near], g) if m else np.array([], object)
    fa = shapely.area(fps[near]) if m else np.zeros(0)
    share = np.where(touch & (fa > 0), shapely.area(clipped) / np.where(fa > 0, fa, 1.0), 0.0) if m else np.zeros(0)
    full_ac = A["full_ac"][near]
    clip_ac = share * full_ac
    yv = A["yield"][near]
    over_grain = float((np.where(np.isfinite(yv), yv, 0.0) * clip_ac)[touch & over & ~dr].sum()) if m else 0.0
    grain = np.where(np.isfinite(yv) & ~dr & ~over, yv, 0.0) * clip_ac
    areal = touch & (fa > 0) & (share > 0) & ~dr & ~over
    cl = np.array([clipped[j] if areal[j] else None for j in range(m)], dtype=object)
    parts = np.zeros(m)
    ground = 0.0
    if areal.any():
        jj = np.flatnonzero(areal)
        parts[jj] = _ground_parts(np.asarray([cl[j] for j in jj], dtype=object), A["order"][near][jj])
        ground = float(shapely.area(shapely.union_all([cl[j] for j in jj])) / M2_PER_AC)
    T = touch & ~dr & ~over                             # the readings counted (all touching without hand edits)
    keep, rem, src, step = A["keep"][near], A["rem"][near], A["src"][near], A["step"][near]
    hand = (src == "flagged") & ~keep & np.array([str(r) == HAND for r in rem], bool)
    auto = (src == "flagged") & ~keep & ~hand
    left = src == "decoded"
    trans = (A["from_start_m"][near] < TRANSIENT_M) | (A["to_end_m"][near] < TRANSIENT_M)
    gsum = float(grain[T].sum())
    mo = A["moisture"][near]
    mw = T & np.isfinite(mo) & (grain > 0)
    below = left & np.array([str(s_) == IMPORT_MIN_STEP for s_ in step], bool)
    poly_ac = float(g.area / M2_PER_AC)
    fig = {"readings": int(T.sum()), "readings_area": int(areal.sum()), "grain_bu": gsum, "ground_ac": ground,
           "dry_yield_bu_ac": (gsum / ground if ground > 0 else None),
           "ground_pct": (100.0 * ground / poly_ac if poly_ac > 0 else None),
           "moisture_pct": (float((mo[mw] * grain[mw]).sum() / grain[mw].sum()) if mw.any() else None),
           "kept": int((T & keep).sum()), "removed_by_cleaning": int((T & auto).sum()),
           "removed_by_hand": int((T & hand).sum()), "import_left_out": int((T & left).sum()),
           "removed_grain_bu": float(grain[T & (auto | hand)].sum()),
           "left_out_grain_bu": float(grain[T & left].sum()),
           "below_min_ground_pct": (100.0 * float(parts[T & below].sum()) / ground if ground > 0 else None),
           "transient": int((T & trans).sum()),
           "transient_ground_pct": (100.0 * float(parts[T & trans].sum()) / ground if ground > 0 else None),
           "no_yield": int((T & ~np.isfinite(yv)).sum()),
           "above_max_left_out": int((touch & over & ~dr).sum()), "above_max_grain_bu": over_grain}
    fig["transient_warning"] = bool(fig["transient_ground_pct"] is not None
                                    and fig["transient_ground_pct"] > 100 * TRANSIENT_WARN)
    # 0.4.8: the readings the cleaning removed carry a larger share of the polygon's grain than of its ground (a
    # removed yield spike): the figure counts them (whatever the cleaning did), the cleaned map average does not
    rg = (T & (auto | hand))
    fig["removed_grain_pct"] = (100.0 * fig["removed_grain_bu"] / gsum if gsum > 0 else None)
    fig["removed_ground_pct"] = (100.0 * float(parts[rg].sum()) / ground if ground > 0 else None)
    fig["removed_warning"] = bool(fig["removed_grain_pct"] is not None and fig["removed_ground_pct"] is not None
                                  and fig["removed_grain_pct"] - fig["removed_ground_pct"] > REMOVED_WARN_PP)
    fig["spread"] = _spread(yv[T], clip_ac[T], A["pass"][near][T], A["len_m"][near][T], ground, name)
    status = np.where(left, "left_out", np.where(hand, "hand", np.where(auto, "removed", "kept"))).astype(object)
    sms_in = set(sms_in or ())
    sin = np.array([(src[j] == "flagged" and int(A["row"][near][j]) in sms_in) for j in range(m)], bool)
    rows = {"idx": near, "touch": touch, "share": share, "full_ac": full_ac, "clip_ac": clip_ac, "ground_ac": parts,
            "yield": yv, "grain": grain, "status": status, "removed_by": rem, "step": step,
            "machine": A["machine"][near], "time": A["time"][near], "record": A["record"][near], "sms_in": sin,
            "src": src, "row": A["row"][near], "fp": fps[near], "part": cl, "transient": trans,
            "len_ft": A["len_ft"][near], "wid_ft": A["wid_ft"][near], "moisture": mo,
            "yield_column": A.get("yield_column") or OCED_COLUMNS["yield"]}
    if edited:
        bk = np.isin(near, np.asarray(list(back) if back is not None else [], np.int64)) if m else np.zeros(0, bool)
        rows["hand"] = np.where(dr, "removed", np.where(bk, "put_back", "")).astype(object)
    if "id" in A:
        rows["id"] = A["id"][near]
    return fig, rows


ABOVE_MAX_TEXT = ("Left out by the import above its maximum yield (read from the decoded file): a yield the import "
                  "judged implausible, not counted in grain / ground (as the field's level leaves it out)")


STATUS_TEXT = {"kept": "Kept by the cleaning",
               "removed": "Removed by the cleaning ({by}): its yield is not used in the cleaned map average; it is "
                          "counted in grain / ground",
               "hand": "Removed by hand (Edit points): its yield is not used in the cleaned map average; it is "
                       "counted in grain / ground",
               "left_out": "Left out by the import ({by}; read from the decoded file): counted in grain / ground"}


def boundary_set_aside(R: dict | None) -> bool:
    """The cleaning (its record R) clipped the readings at a field boundary before it cleaned: a field of interest
    with a file that set readings aside (aoi 'n_outside_buffer' > 0; a record without that count: the file alone).
    Without it, a reading of the decoded file that is not in the flagged file cannot be one the boundary's clip left
    out (clipped_by_boundary)."""
    A = (R or {}).get("aoi")
    if not isinstance(A, dict) or not A.get("file"):
        return False
    n = A.get("n_outside_buffer")
    try:
        return n is None or int(n) > 0
    except (TypeError, ValueError):
        return True


def clipped_by_boundary(D: dict, j: int) -> bool:
    """Row j of grain / ground's rows is a reading the import kept that the field boundary's clip left out before the
    cleaning (a reading of the decoded file whose step is NOT_IN_FLAGGED), not one the import left out (0.4.6). Only
    on rows marked 'boundary_clip' (detail_of: the cleaning set readings aside at a boundary, boundary_set_aside);
    without a boundary such a reading is still called left out by the import, as before 0.4.6."""
    return (bool(D.get("boundary_clip")) and str(D["status"][j]) == "left_out"
            and str(D["step"][j]) == NOT_IN_FLAGGED)


def ground_text(D: dict, j: int, polygon: str, cleaned: dict | None = None) -> list:
    """The hover text of one reading of the grain / ground rows (measure_ground's rows, row j): the reading, what the
    cleaning or the import did with it, its yield and strip as logged, the clip by the line, the grain counted, its
    part of the ground (after the overlaps), whether SMS's query counts it (its whole cleaned strip inside) and, from
    `cleaned` ({flagged row: (area counted, bu)} of the cleaned map average), what the cleaned map counted."""
    head = " · ".join(x for x in (str(D["machine"][j]), str(D["time"][j]),
                                  (f"record {D['record'][j]}" if str(D["record"][j]) else "")) if x)
    out = [head or "reading"]
    stt = str(D["status"][j])
    by = str(D["removed_by"][j] or "?") if stt == "removed" else str(D["step"][j] or "?")
    out.append(_status_line(D, j, stt, by))
    hd = hand_of(D, j)
    if hd:
        out.append(HAND_CARD[hd].format(p=polygon))
        pi = partial_of(D, D["row"][j]) if hd == "put_back" and D["src"][j] == "flagged" else None
        if pi:                                          # 0.4.6: put back with some of its values only
            out.append("Put back " + partial_text(pi))
    y, full, sh, ca = float(D["yield"][j]), float(D["full_ac"][j]), float(D["share"][j]), float(D["clip_ac"][j])
    out.append(f"Yield {_n(y, 2)} bu/ac dry, as imported ({D.get('yield_column') or OCED_COLUMNS['yield']})")
    out.append(f"Strip as logged {_n(float(D['wid_ft'][j]), 1)} ft x {_n(float(D['len_ft'][j]), 1)} ft = "
               f"{full:.5f} ac")
    if not D["touch"][j]:
        out.append("Outside the polygon: not counted")
    elif full <= 0:
        out.append("No width or no distance: no area, no grain")
    elif sh >= 0.9995:
        out.append(f"Whole strip inside the line: {ca:.5f} ac")
    else:
        out.append(f"Clipped by the line: {100 * sh:.0f} % inside: {ca:.5f} of {full:.5f} ac")
    if D["touch"][j] and hd == "removed":
        out.append("Grain counted: none (removed by hand from this plot) · its part of the ground: none")
    elif D["touch"][j]:
        out.append(f"Grain counted {_n(y, 2)} bu/ac x {full:.5f} ac x {100 * sh:.1f} % = "
                   f"{float(D['grain'][j]):.4f} bu")
        ga = float(D["ground_ac"][j])
        out.append(f"Its part of the ground {ga:.5f} ac"
                   + (f" ({max(ca - ga, 0.0):.5f} ac already covered by earlier readings)" if ca - ga > 5e-7 else ""))
    inmap = D["src"][j] == "flagged" and ((stt == "kept" and hd != "removed") or hd == "put_back")
    if hd == "removed":
        out.append("SMS's query and the cleaned map average: removed by hand from this plot: not counted")
    elif inmap:
        out.append("SMS's query: whole strip inside: counted" if D["sms_in"][j] else
                   "SMS's query: its strip is not whole inside: not counted")
    else:
        out.append("SMS's query: not in the cleaned map: not counted")
    if cleaned is not None and inmap:
        c = cleaned.get(int(D["row"][j]))
        out.append(f"Cleaned map average: {c[0]:.5f} ac, {c[1]:.4f} bu" if c else "Cleaned map average: not counted")
    if D["transient"][j] and D["touch"][j]:
        out.append(f"In the first or last {TRANSIENT_M:g} m of its pass (the elevator filling or emptying)")
    if D["touch"][j]:
        out.append(f"Polygon {polygon}")
    return out


def _status_line(D: dict, j: int, stt: str, by: str) -> str:
    """The card's line of what the cleaning or the import did with row j (STATUS_TEXT); 0.4.6: a reading the field
    boundary's clip left out before the cleaning says so (CLIPPED_TEXT), not 'left out by the import'."""
    if clipped_by_boundary(D, j):
        return _first_cap(CLIPPED_TEXT) + " (read from the decoded file): counted in grain / ground"
    if stt == "left_out" and is_above_max(D, j):
        return ABOVE_MAX_TEXT
    return STATUS_TEXT[stt].format(by=by)


def removed_warning_text(p: dict) -> str:
    """The warning of a polygon whose removed readings carry more of its grain than of its ground (removed_warning)."""
    G = p.get("ground") or {}
    return (f"{p['name']}: the readings the cleaning removed carry {float(G['removed_grain_pct']):.2f} % of the grain "
            f"on {float(G['removed_ground_pct']):.2f} % of the ground; grain / ground counts them (a removed yield "
            "spike raises it): compare with the cleaned map average of this polygon")


def above_max_text(p: dict) -> str:
    """The line of a polygon with readings the import left out above its maximum (not counted, 0.4.8)."""
    G = p.get("ground") or {}
    return (f"{p['name']}: {int(G['above_max_left_out']):,} reading(s) the import left out above its maximum yield "
            f"({float(G.get('above_max_grain_bu') or 0):,.2f} bu at their logged yield) are not counted in grain / "
            "ground, as the field's level leaves them out")


def is_above_max(D: dict, j: int) -> bool:
    """Row j of grain / ground's rows is a reading the import left out above its maximum yield (0.4.8: not counted)."""
    from engine.clean.yield_clean import IMPORT_MAX_STEP
    return str(D["status"][j]) == "left_out" and str(D["step"][j]) == IMPORT_MAX_STEP


def _ft2(ac) -> str:
    """An area of the map's card: ft² with two decimals (a reading's strip is a few hundred ft², 0.00 ac)."""
    return f"{_n(float(ac) * FT2_PER_AC, 2)} ft²"


def ground_card_text(D: dict, j: int, polygon: str, cleaned: dict | None = None) -> list:
    """ground_text's lines, in the same words and order, as the card of the small area's map writes them (0.4.2):
    every number with two decimals and its unit, a reading's areas in ft² (to two decimals in ac they would read 0.00)
    and its bushels to two decimals. Display only: ground_text (the hover's whole calculation) stays as it is."""
    head = " · ".join(x for x in (str(D["machine"][j]), str(D["time"][j]),
                                  (f"record {D['record'][j]}" if str(D["record"][j]) else "")) if x)
    out = [head or "reading"]
    stt = str(D["status"][j])
    by = str(D["removed_by"][j] or "?") if stt == "removed" else str(D["step"][j] or "?")
    out.append(_status_line(D, j, stt, by))
    hd = hand_of(D, j)
    if hd:
        out.append(HAND_CARD[hd].format(p=polygon))
        pi = partial_of(D, D["row"][j]) if hd == "put_back" and D["src"][j] == "flagged" else None
        if pi:                                          # 0.4.6: put back with some of its values only
            out.append("Put back " + partial_text(pi))
    y, full, sh, ca = float(D["yield"][j]), float(D["full_ac"][j]), float(D["share"][j]), float(D["clip_ac"][j])
    out.append(f"Yield {_n(y, 2)} bu/ac dry, as imported ({D.get('yield_column') or OCED_COLUMNS['yield']})")
    out.append(f"Strip as logged {_n(float(D['wid_ft'][j]), 2)} ft x {_n(float(D['len_ft'][j]), 2)} ft = "
               f"{_ft2(full)}")
    if not D["touch"][j]:
        out.append("Outside the polygon: not counted")
    elif full <= 0:
        out.append("No width or no distance: no area, no grain")
    elif sh >= 0.9995:
        out.append(f"Whole strip inside the line: {_ft2(ca)}")
    else:
        out.append(f"Clipped by the line: {_n(100 * sh, 2)} % inside: {_ft2(ca)} of {_ft2(full)}")
    if D["touch"][j] and hd == "removed":
        out.append("Grain counted: none (removed by hand from this plot) · its part of the ground: none")
    elif D["touch"][j]:
        out.append(f"Grain counted {_n(y, 2)} bu/ac x {_ft2(full)} x {_n(100 * sh, 2)} % ÷ "
                   f"{_n(FT2_PER_AC, 2)} ft²/ac = {_n(float(D['grain'][j]), 2)} bu")
        ga = float(D["ground_ac"][j])
        out.append(f"Its part of the ground {_ft2(ga)}"
                   + (f" ({_ft2(max(ca - ga, 0.0))} already covered by earlier readings)" if ca - ga > 5e-7 else ""))
    inmap = D["src"][j] == "flagged" and ((stt == "kept" and hd != "removed") or hd == "put_back")
    if hd == "removed":
        out.append("SMS's query and the cleaned map average: removed by hand from this plot: not counted")
    elif inmap:
        out.append("SMS's query: whole strip inside: counted" if D["sms_in"][j] else
                   "SMS's query: its strip is not whole inside: not counted")
    else:
        out.append("SMS's query: not in the cleaned map: not counted")
    if cleaned is not None and inmap:
        c = cleaned.get(int(D["row"][j]))
        out.append(f"Cleaned map average: {_ft2(c[0])}, {_n(c[1], 2)} bu" if c else "Cleaned map average: not counted")
    if D["transient"][j] and D["touch"][j]:
        out.append(f"In the first or last {_n(TRANSIENT_M, 2)} m of its pass (the elevator filling or emptying)")
    if D["touch"][j]:
        out.append(f"Polygon {polygon}")
    return out


def ground_sum_text(p: dict) -> str:
    G = p.get("ground") or {}
    return (f"{p['name']}: grain {_f(G.get('grain_bu'), 3)} bu / ground {_f(G.get('ground_ac'), 4)} ac = "
            f"{_f(G.get('dry_yield_bu_ac'))} bu/ac ({G.get('readings', 0):,} readings)")


def _ac_card(ac) -> str:
    """A polygon's area on the map's card: ac with two decimals, and ft² beside it (a small plot is a few ac
    hundredths)."""
    return "-" if ac is None else f"{_n(float(ac), 2)} ac ({_ft2(ac)})"


def ground_sum_card_text(p: dict) -> str:
    """ground_sum_text in the words of the card of the small area's map: two decimals and units (display only)."""
    G = p.get("ground") or {}
    return (f"{p['name']}: grain {_f(G.get('grain_bu'))} bu / ground {_ac_card(G.get('ground_ac'))} = "
            f"{_f(G.get('dry_yield_bu_ac'))} bu/ac ({G.get('readings', 0):,} readings)")


def polygon_sum_card_text(p: dict) -> str:
    """polygon_sum_text in the words of the card of the small area's map: two decimals and units (display only)."""
    k = p["kept"]
    return (f"{p['name']}: {k['readings']:,} readings, {_f(k['total_dry_bu'])} bu / {_ac_card(k['area_ac'])} "
            f"= {_f(k['dry_yield_bu_ac'])} bu/ac")


HOVER_STATUS = {"kept": "kept by the cleaning", "removed": "removed by the cleaning ({by})",
                "hand": "removed by hand (Edit points)", "left_out": "left out by the import"}
HOVER_CLICK = "Click (tap) for the calculation"
HOVER_CLICK_SUMS = "Click (tap) for its sums"


def _hv(v) -> str:
    """A number of the hover as the maps' hover writes it (the app's fmt_value): two decimals, a value under 0.1
    with three significant digits (a reading's bushels), '-' for none."""
    if v is None or not np.isfinite(float(v)):
        return "-"
    a = abs(float(v))
    return f"{float(v):,.2f}" if a >= 0.1 or a == 0 else f"{float(v):.3g}"


def ground_hover_fields(D: dict, j: int, polygon: str) -> dict:
    """The SHORT hover of one reading of the grain / ground rows (measure_ground's rows, row j) as the fields of the
    maps' hover (0.4.0: the general map's box, '<b>label</b>: value', the yield above them as 'Dry yield: v'): st
    (what happened to the reading: 'Reading: st'), shl / sh (the share of its strip inside the polygon and the grain
    it adds: 'Inside P: 50.00 % of its strip · 0.0123 bu', or why it adds none), ck (the click). The whole
    calculation (ground_text) is the card a click on the reading shows."""
    stt = str(D["status"][j])
    full, sh = float(D["full_ac"][j]), float(D["share"][j])
    hd = hand_of(D, j)
    if hd == "removed":
        shl, shv = f"Removed by hand from {polygon}", f"{100 * sh:.2f} % of its strip inside · not counted"
    elif not D["touch"][j]:
        shl, shv = f"Outside {polygon}", "not counted"
    elif full <= 0:
        shl, shv = f"In {polygon}", "no width or no distance, no area"
    else:
        shl, shv = f"Inside {polygon}", f"{100 * sh:.2f} % of its strip · {_hv(float(D['grain'][j]))} bu"
    st_ = (CLIPPED_TEXT if clipped_by_boundary(D, j) else             # 0.4.6: the boundary's clip, said so
           HOVER_STATUS[stt].format(by=str(D["removed_by"][j] or "?")))
    if hd == "put_back":
        st_ += f" · put back in {polygon} by hand"
    return {"st": st_, "shl": shl, "sh": shv, "ck": HOVER_CLICK}


def ground_hover_text(D: dict, j: int, polygon: str) -> list:
    """ground_hover_fields as the lines of plain text the hover shows (the yield first, as the maps' hover)."""
    F = ground_hover_fields(D, j, polygon)
    return [f"Dry yield: {_hv(float(D['yield'][j]))} bu/ac", f"Reading: {F['st']}", f"{F['shl']}: {F['sh']}",
            F["ck"]]


def ground_sum_fields(p: dict) -> dict:
    """The SHORT hover of a polygon's line as the fields of the maps' hover (under 'Plot <name>'): gg (grain /
    ground, bu/ac), nr (the readings it counts), ck (the click)."""
    G = p.get("ground") or {}
    return {"gg": f"{_f(G.get('dry_yield_bu_ac'))} bu/ac", "nr": f"{G.get('readings', 0):,}", "ck": HOVER_CLICK_SUMS}


def ground_sum_hover(p: dict) -> str:
    """ground_sum_fields as the lines of plain text the hover of a polygon's line shows."""
    F = ground_sum_fields(p)
    return "\n".join([f"Plot {p['name']}", f"Grain / ground: {F['gg']}", f"Readings: {F['nr']}", F["ck"]])


def figure_of(p: dict, method: str):
    """The figure (bu/ac) of one polygon under the method: grain / ground, the cleaned map average or SMS's query."""
    if method == "ground":
        return (p.get("ground") or {}).get("dry_yield_bu_ac")
    if method == "sms":
        return (p.get("sms") or {}).get("dry_yield_bu_ac")
    return p["kept"].get("dry_yield_bu_ac")


def pair_table(polys: list, method: str, cv_pct) -> list:
    """The differences between every pair of polygons (first minus second, bu/ac) with +- 1.96 x sqrt((CV y1)^2 +
    (CV y2)^2) when a CV is given: [{a, b, diff, half, beyond}]. Empty without a CV or with one polygon."""
    if not cv_pct or len(polys) < 2:
        return []
    cv = float(cv_pct) / 100.0
    out = []
    for i in range(len(polys)):
        for k in range(i + 1, len(polys)):
            y1, y2 = figure_of(polys[i], method), figure_of(polys[k], method)
            if y1 is None or y2 is None:
                continue
            half = 1.96 * math.hypot(cv * y1, cv * y2)
            out.append({"a": polys[i]["name"], "b": polys[k]["name"], "diff": y1 - y2, "half": half,
                        "beyond": bool(abs(y1 - y2) > half)})
    return out


def cv_value(cv_pct):
    """The calibration CV (%) given, or None (empty, 0 or not a number)."""
    try:
        v = float(cv_pct)
    except (TypeError, ValueError):
        return None
    return v if np.isfinite(v) and v > 0 else None


# ================================================================================================================
# 0.4.4: readings removed from a plot or put back in it by hand (step 5), the plots measured again, nothing else
# ================================================================================================================

HAND_CARD = {"removed": "Removed by hand from {p} (step 5): it leaves this plot's figures (grain / ground, the cleaned "
                        "map average, SMS's query); the other plots and the cleaning are not changed",
             "put_back": "Put back in {p} by hand (step 5): counted with its strip as the clean file has it where that "
                         "strip counts under each figure's rule (the cleaned map average under its edge rule, SMS's "
                         "query when the whole strip is inside: see below); grain / ground already counted it"}


def hand_of(D: dict, j: int) -> str:
    """The hand edit of row j of a polygon's rows (measure's or measure_ground's): 'removed', 'put_back' or ''."""
    H = D.get("hand")
    return str(H[j]) if H is not None else ""


def plot_edits_of(E) -> dict:
    """The hand edits of the plots, validated: {plot name: {'remove': [ids], 'put_back': [ids]}}, each list sorted and
    unique, the plots in name order, a plot without an edit left out; {} for none (None, {} or empty lists).
    ValueError for something that is not such a dict, or for a reading both removed from and put back in one plot.
    0.4.6: 'leave_out' {id: [values]} (PUT_BACK_VALUES), the values of a reading put back that do not return to the
    plot's figures, kept only for the ids put back, the values in PUT_BACK_VALUES order, a reading with none left out
    dropped and the key only when one is left (a whole put back stays {'remove', 'put_back'}, as before 0.4.6).
    ValueError for a value that is not one of them, or for a reading put back with every value left out."""
    if not E:
        return {}
    if not isinstance(E, dict):
        raise ValueError(f"small area: the hand edits of the plots must be a dict, not {type(E).__name__}")
    out = {}
    for name, e in E.items():
        if not isinstance(e, dict):
            raise ValueError(f"small area: the hand edits of plot {name!r} must be a dict with 'remove' and "
                             "'put_back'")
        lists = {}
        for k in ("remove", "put_back"):
            v = e.get(k) or []
            if not isinstance(v, (list, tuple)) or any(not isinstance(x, str) or not x for x in v):
                raise ValueError(f"small area: the hand edits of plot {name!r}: '{k}' must be a list of reading ids")
            lists[k] = sorted(set(v))
        both = set(lists["remove"]) & set(lists["put_back"])
        if both:
            raise ValueError(f"small area: plot {name!r}: a reading both removed and put back by hand: "
                             f"{sorted(both)[0]}")
        lo = e.get("leave_out") or {}
        if not isinstance(lo, dict):
            raise ValueError(f"small area: the hand edits of plot {name!r}: 'leave_out' must be a dict of reading ids")
        part = {}
        for i, vals in lo.items():
            if not isinstance(vals, (list, tuple)) or any(v not in PUT_BACK_VALUES for v in vals):
                raise ValueError(f"small area: the hand edits of plot {name!r}: the values left out of {i!r} must be "
                                 f"a list of {', '.join(PUT_BACK_VALUES)}")
            vs = [v for v in PUT_BACK_VALUES if v in vals]
            if i in lists["put_back"] and vs:
                if len(vs) == len(PUT_BACK_VALUES):
                    raise ValueError(f"small area: plot {name!r}: {i} is put back with every value left out: tick "
                                     "at least one value, or do not put it back")
                part[str(i)] = vs
        if part:
            lists["leave_out"] = dict(sorted(part.items()))
        if lists["remove"] or lists["put_back"]:
            out[str(name)] = lists
    return dict(sorted(out.items()))


def _unique_ids(keys) -> np.ndarray:
    """The ids as given, a key shared by several readings made one per reading: ' #1', ' #2' ... in row order."""
    keys = np.asarray(keys, dtype=object)
    if not len(keys):
        return keys
    s = pd.Series(keys, dtype=object)
    dup = s.duplicated(keep=False).to_numpy()
    if not dup.any():
        return keys
    k = s.groupby(s, sort=False).cumcount().to_numpy() + 1
    out = keys.copy()
    out[dup] = [f"{a} #{b}" for a, b in zip(out[dup], k[dup])]
    return out


def flagged_ids(flagged) -> np.ndarray:
    """The id of every row of the flagged file for the hand edits of the plots: the reading's key as Edit points takes
    it (manual_edits.flagged_keys: machine | dataset | record id | time, the same every time the same data is cleaned),
    one per reading (_unique_ids); 'row <n>' when the file cannot give keys."""
    from engine.clean import manual_edits as me
    try:
        keys = np.asarray(me.flagged_keys(flagged)[0], dtype=object)
    except Exception:                                   # noqa: BLE001 - no key columns: the row
        keys = np.array([f"row {i}" for i in range(len(flagged))], dtype=object)
    return _unique_ids(keys)


def reading_ids(A: dict, fid) -> np.ndarray:
    """The id of every reading of ground_readings' A: a flagged file's row its flagged_ids id, a reading the import
    left out HAND_LEFT_OUT + machine | dataset | record | time (one per reading)."""
    src = np.asarray(A["src"], object)
    out = np.empty(len(src), dtype=object)
    f = src == "flagged"
    out[f] = np.asarray(fid, dtype=object)[np.asarray(A["row"])[f].astype(np.int64)]
    d = ~f
    if d.any():
        out[d] = _unique_ids([HAND_LEFT_OUT + "|".join(str(x) for x in t)
                              for t in zip(A["machine"][d], A["dataset"][d], A["record"][d], A["time"][d])])
    return out


def back_ok(P: dict) -> np.ndarray:
    """Per row of the flagged file: the clean file has a strip for it (distance and width with an area, a yield): a
    reading the cleaning removed that can be put back in a plot by hand."""
    K = P["kept"]
    L, W, Y = (np.asarray(K[k], float) for k in ("len_ft", "wid_ft", "yield"))
    return np.isfinite(L) & np.isfinite(W) & (L > 0) & (W > 0) & np.isfinite(Y)


def plot_keep(E: dict, P: dict, fid) -> dict:
    """{plot name: the Keep of every row of the flagged file for that plot}: the cleaning's Keep, the readings removed
    from the plot by hand False, those put back True when the clean file has a strip for them (back_ok; P: prepare's
    arrays). Only the plots with a hand edit."""
    keep = np.asarray(P["keep"], bool)
    pos = {k: i for i, k in enumerate(np.asarray(fid, dtype=object).tolist())}
    ok = back_ok(P)
    out = {}
    for name, e in E.items():
        kk = keep.copy()
        rm = [pos[i] for i in e["remove"] if i in pos]
        pb = [pos[i] for i in e["put_back"] if i in pos]
        kk[rm] = False
        pb = [r for r in pb if not keep[r] and ok[r]]
        kk[pb] = True
        out[name] = kk
    return out


def plot_parts(E: dict, P: dict, fid) -> dict:
    """{plot name: {flagged row: [the values left out]}} (0.4.6): the readings put back in a plot with some of their
    values (the edits' 'leave_out'), only those plot_keep puts back (removed by the cleaning, with a strip in the clean
    file); only the plots that have one ({} for none: everything measured as before)."""
    keep = np.asarray(P["keep"], bool)
    pos = {k: i for i, k in enumerate(np.asarray(fid, dtype=object).tolist())}
    ok = back_ok(P)
    out = {}
    for name, e in E.items():
        lo = e.get("leave_out") or {}
        d = {pos[i]: list(v) for i, v in lo.items() if i in pos and i in e["put_back"] and v
             and not keep[pos[i]] and ok[pos[i]]}
        if d:
            out[name] = d
    return out


def hand_record(e: dict, G: dict, D: dict | None, keep, ok, fid_pos: dict, all_ids: set, left_ids: set) -> dict:
    """What the hand edits of one plot did (the record's polygon 'hand'): removed / put_back (the ids applied, sorted)
    and not_applied [{id, edit, why}] (HAND_WHY's words). G: the plot's grain / ground rows (with 'id'), D: its rows
    of the cleaned map average (measure's: the readings whose clean strip touches it; 'back_in' / 'back_whole' say
    where a put back counts: a put back that counts in neither the cleaned map average nor SMS's query is not
    applied); keep: the cleaning's Keep, ok: back_ok, fid_pos: {id: flagged row}, all_ids: every id of the cleaning,
    left_ids: those the import left out."""
    touch = set()
    if G is not None and "id" in G:
        on = np.asarray(G["touch"], bool) & (np.asarray(G["share"], float) > 0)
        touch |= set(np.asarray(G["id"], dtype=object)[on].tolist())
    near_rows, counts = set(), None
    if D is not None:
        near_rows = set(np.asarray(D["idx"])[np.asarray(D["share"], float) > 0].tolist())
        if D.get("back_in") is not None:
            counts = set(np.asarray(D["idx"])[np.asarray(D["back_in"], bool)
                                              | np.asarray(D["back_whole"], bool)].tolist())
    rev = {v: k for k, v in fid_pos.items()}
    touch |= {rev[r] for r in near_rows if r in rev}
    out = {"removed": [], "put_back": [], "not_applied": []}
    for i in e.get("remove") or []:
        if i not in all_ids:
            out["not_applied"].append({"id": i, "edit": "remove", "why": HAND_WHY["gone"]})
        elif i not in touch:
            out["not_applied"].append({"id": i, "edit": "remove", "why": HAND_WHY["outside"]})
        else:
            out["removed"].append(i)
    for i in e.get("put_back") or []:
        r = fid_pos.get(i)
        why = (HAND_WHY["left_out"] if i in left_ids else HAND_WHY["gone"] if r is None else
               HAND_WHY["kept"] if keep[r] else HAND_WHY["no_strip"] if not ok[r] else
               HAND_WHY["outside"] if r not in near_rows else
               HAND_WHY["not_counted"] if counts is not None and r not in counts else None)
        if why:
            out["not_applied"].append({"id": i, "edit": "put back", "why": why})
        else:
            out["put_back"].append(i)
    # 0.4.6: the readings put back with some of their values, what returned of each (the rows' 'partial'), only when
    # there is one (else the record of before)
    part = (D or {}).get("partial") or {}
    pl = [{"id": i, **part[fid_pos[i]]} for i in out["put_back"] if fid_pos.get(i) in part]
    if pl:
        out["partial"] = pl
    return out


def hand_ids_text(H: dict) -> str:
    """The readings a plot's hand edits removed and put back, as the CSV's hand_ids writes them ('' for none); 0.4.6:
    a reading put back with some of its values says which it was put back without."""
    parts = []
    if H.get("removed"):
        parts.append("removed: " + ", ".join(H["removed"]))
    if H.get("put_back"):
        pw = {x["id"]: x.get("left_out") for x in H.get("partial") or []}
        parts.append("put back: " + ", ".join(i + (f" (without its {part_words(pw[i])})" if pw.get(i) else "")
                                              for i in H["put_back"]))
    return "; ".join(parts)


def hand_count_text(H: dict) -> str:
    """'2 removed, 1 put back' (and the edits not applied) of a plot's hand edits."""
    n_na = len(H.get("not_applied") or [])
    return (f"{len(H.get('removed') or []):,} removed, {len(H.get('put_back') or []):,} put back"
            + (f", {n_na:,} not applied" if n_na else ""))


def hand_notes(E: dict, polys: list) -> list:
    """The record's notes of the hand edits: per plot the edits not applied (the first ten), and the plots of the
    edits that are not in the plot boundary."""
    names = {str(p["name"]) for p in polys}
    out = [f"{n}: {HAND_WHY['no_plot']}: its {len(e['remove']) + len(e['put_back']):,} hand edit(s) not applied"
           for n, e in E.items() if n not in names]
    for p in polys:
        na = (p.get("hand") or {}).get("not_applied") or []
        if na:
            out.append(f"{p['name']}: {len(na):,} hand edit(s) not applied: "
                       + "; ".join(f"{x['edit']} {x['id']} ({x['why']})" for x in na[:10])
                       + (f"; and {len(na) - 10:,} more" if len(na) > 10 else ""))
    return out


def hand_report(story, X: dict):
    """The report's part of the hand edits of the plots (report_section; only when the record has them): the rule,
    a table of the readings removed, put back and not applied per plot, then each plot's ids."""
    from reportlab.platypus import Paragraph
    from engine.report import clean_report as cr
    e_ = cr._e
    story.append(Paragraph("<b>Readings removed or put back by hand in the plots</b>", cr.BODY))
    story.append(Paragraph(e_(_first_cap(X.get("hand_rule") or HAND_RULE) + "."), cr.BODY))
    rows = [["Plot", "Removed by hand", "Put back by hand", "Not applied"]]
    for p in X.get("polygons") or []:
        H = p.get("hand")
        if H:
            rows.append([e_(str(p["name"])), f"{len(H.get('removed') or []):,}", f"{len(H.get('put_back') or []):,}",
                         f"{len(H.get('not_applied') or []):,}"])
    w = cr.TEXT_W / 4.0
    story.append(cr._table(rows, [w] * 4, small=True))
    for p in X.get("polygons") or []:
        H = p.get("hand")
        if H and hand_ids_text(H):
            story.append(Paragraph(e_(f"{p['name']}: {hand_ids_text(H)}."), cr.CAP))
    # 0.4.6: the readings put back with some of their values: the rule, then what returned of each
    if X.get("part_rule"):
        story.append(Paragraph(e_(_first_cap(X["part_rule"]) + "."), cr.BODY))
        for p in X.get("polygons") or []:
            for x in (p.get("hand") or {}).get("partial") or []:
                story.append(Paragraph(e_(f"{p['name']}: {x['id']} put back {partial_text(x)}."), cr.CAP))


def any_partial(polys) -> bool:
    """A plot of these polygons (measure_all's, or a record's) has a reading put back with some of its values."""
    return any((p.get("hand") or {}).get("partial") for p in polys or [])


def _first_cap(s) -> str:
    s = str(s)
    return s[:1].upper() + s[1:]


def _back_not_counted(e: dict, D: dict, fid_pos: dict, keep) -> set:
    """The ids of a plot's put backs (e['put_back']) whose clean strip would count in neither the cleaned map average
    (its edge rule) nor SMS's query (the whole strip inside) although it has a part inside (D: measure's rows of the
    plot, with back_in / back_whole): not applied (hand_record, HAND_WHY['not_counted']). Their rows in D say what
    the cleaning did with them again (why 'removed', no 'hand'), and grain / ground does not mark them put back."""
    pos = {int(r): j for j, r in enumerate(np.asarray(D["idx"]).tolist())}
    share, b_in, b_wh = (np.asarray(D[k]) for k in ("share", "back_in", "back_whole"))
    out = set()
    for i in e.get("put_back") or []:
        r = fid_pos.get(i)
        j = pos.get(int(r)) if r is not None else None
        if j is None or keep[r] or not share[j] > 0 or b_in[j] or b_wh[j]:
            continue
        out.add(i)
        if D.get("hand") is not None:
            D["hand"][j] = ""
        D["why"][j] = "removed"
    return out


def measure_all(flagged: gpd.GeoDataFrame, polygons: gpd.GeoDataFrame, rule: str = DEFAULT_RULE,
                method: str = DEFAULT_METHOD, decoded: gpd.GeoDataFrame | None = None, cv_pct=None,
                interior_m: float = 0.0, grid_heading: bool = True, detail_margin_m: float = 0.0,
                cols: dict | None = None, plot_edits: dict | None = None, reuse: dict | None = None) -> dict:
    """The three figures of every polygon (section J): measure() under the edge rule (the cleaned map average, and the
    readings as imported), measure() under 'full' (SMS's query: the kept readings whose whole strip is inside) and
    grain / ground (measure_ground over ground_readings; with `decoded` also the readings the import left out). The
    polygons first lose interior_m off each end along their long axis when interior_m > 0. Adds to measure()'s dict:
    method, method_text, ground_rows {name: rows}, cleaned_rows {name: {flagged row: (ac, bu)}}, pairs, cv_pct,
    interior_m, ground_notes, duplicates, decoded_added, convergence_deg; per polygon 'ground', 'sms', 'figure' and
    'calibration'. cols: the columns the cleaning used (columns_of(flagged, R)); None: found in the flagged file as
    the cleaning finds them. plot_edits (0.4.4, plot_edits_of): per plot the readings removed from it or put back in
    it by hand, by id (flagged_ids / reading_ids; every grain / ground row has its 'id'): that plot alone is measured
    with them (HAND_RULE), its polygon gets 'hand' (hand_record), M 'plot_edits' and the notes say what was not
    applied. 0.4.6: a reading put back with some of its values (the edits' 'leave_out', plot_parts) counts in the
    cleaned map average and SMS's query with those values only (PART_RULE; one substitute moisture per plot, the
    cleaned map average's, M['subst'], also for a reading only SMS's query counts), its plot's 'hand' has 'partial'
    (the cleaned map average's, and SMS's for a reading only it counts) and its rows (both) 'partial'. Without edits
    everything is as in 0.4.3. reuse (0.4.6): an earlier result of measure_all (M_reuse): each
    polygon of the same name and shape whose hand edits are the same as there is taken from it as it was measured,
    only the others are measured (a hand edit measures again only the plot it changed); taken only when the readings
    (the flagged file and the decoded file, by their content), the edge rule, the margin, the columns and the grid
    heading are the ones it was measured with (_measure_sig), else every polygon is measured. The figure, the
    calibration range and the pairs are always made again (the figure shown and the CV are not in the signature).
    The result is the one a measure of every polygon gives, number for number and file for file (a test compares
    them)."""
    method = method_key(method)
    E = plot_edits_of(plot_edits)
    rule = rule_key(rule)
    if flagged.crs is None:
        flagged = flagged.set_crs(4326)
    cols = cols if cols is not None else columns_of(flagged)
    notes = []
    im = float(interior_m or 0.0)
    if im > 0:
        crs0 = (flagged.crs if not flagged.crs.is_geographic else
                gpd.GeoSeries(flagged.geometry.values, crs=flagged.crs).estimate_utm_crs())
        polygons, notes = interior_polygons(polygons, im, crs0)
    # the readings' ids only where something uses them: the hand edits, and the map's cards (a margin around the
    # polygons, detail_of); a flagged file of many rows takes a while to key
    need_ids = bool(E) or bool(detail_margin_m and detail_margin_m > 0)
    fid = flagged_ids(flagged) if need_ids else None
    KB, P0, PB = None, None, None
    if E:
        P0 = prepare(flagged, cols)
        KB = plot_keep(E, P0, fid)
        PB = plot_parts(E, P0, fid) or None             # 0.4.6: put back with some of their values
    # 0.4.6: the polygons an earlier measure of the same readings has with the same shape and the same hand edits are
    # taken from it (reuse); only the others (fresh) are measured
    sig = _measure_sig(flagged, decoded, rule, grid_heading, detail_margin_m, cols, polygons.crs)
    pkeys = [(str(n), shapely.to_wkb(g, hex=True)) for n, g in zip(polygons["name"], polygons.geometry)]
    RU = (reuse or {}).get("_reuse") if isinstance(reuse, dict) else None
    if not RU or sig is None or RU.get("sig") != sig:
        RU = None
    old = {key: j for j, key in enumerate(RU["keys"])} if RU else {}
    fresh = [k for k, key in enumerate(pkeys)
             if key not in old or RU["edits"][old[key]] != E.get(key[0])]
    M1 = MS = None
    if fresh or RU is None:
        sub = polygons.iloc[fresh] if RU is not None else polygons
        M1 = measure(flagged, sub, rule, detail_margin_m=detail_margin_m, cols=cols, keep_by=KB, part_by=PB)
        # SMS's query takes the substitute moisture of the cleaned map average (one per plot, PART_RULE), also for a
        # reading put back that only SMS's query counts
        MS = M1 if rule == "full" else measure(flagged, sub, "full", cols=cols, keep_by=KB, part_by=PB,
                                               subst_by=(M1.get("subst") or {}) if PB else None)
    base = M1 if M1 is not None else reuse
    if RU is not None and RU.get("A") is not None:
        A = _with_ids(RU["A"], fid if need_ids else None)
    else:
        A = ground_readings(flagged, base["crs"], decoded=decoded, grid_heading=grid_heading, cols=cols)
        if need_ids:
            A["id"] = reading_ids(A, fid)
    G_rows, C_rows = {}, {}
    cv = cv_value(cv_pct)
    if E:
        fid_pos = {v: i for i, v in enumerate(fid.tolist())}
        all_ids = set(A["id"].tolist()) | set(fid.tolist())
        left_ids = set(A["id"][A["src"] == "decoded"].tolist())
    at = {k: i for i, k in enumerate(fresh)} if RU is not None else {k: k for k in range(len(pkeys))}
    polys_out, geoms, rows_out, read_out, subst = [], [], {}, {}, {}
    for k, key in enumerate(pkeys):
        if k not in at:                                 # 0.4.6: as the earlier measure has it
            j = old[key]
            p = dict(reuse["polygons"][j])
            name = p["name"]
            subst[name] = (reuse.get("subst") or {}).get(name)
            geoms.append(reuse["geoms"][j])
            rows_out[name], read_out[name] = reuse["rows"][name], reuse["readings"][name]
            G_rows[name] = _rows_ids(reuse["ground_rows"][name], A)
            C_rows[name] = reuse["cleaned_rows"][name]
        else:
            i = at[k]
            p, g = M1["polygons"][i], M1["geoms"][i]
            name = p["name"]
            subst[name] = (M1.get("subst") or {}).get(name)
            geoms.append(g)
            rows_out[name], read_out[name] = M1["rows"][name], M1["readings"][name]
            ps = MS["polygons"][i]
            p["sms"] = {f: ps["kept"].get(f) for f in ("readings", "area_ac", "total_dry_bu", "dry_yield_bu_ac")}
            e = E.get(str(name))
            D = M1["readings"][name]
            nc = _back_not_counted(e, D, fid_pos, P0["keep"]) if e else set()
            drop = np.flatnonzero(np.isin(A["id"], e["remove"])) if e else None
            back = np.flatnonzero(np.isin(A["id"], [i_ for i_ in e["put_back"] if i_ not in nc])) if e else None
            fig, rows = measure_ground(A, g, name, sms_in=MS["rows"][name][0].tolist(),
                                       margin_m=detail_margin_m, drop=drop, back=back)
            p["ground"] = fig
            c = np.asarray(D["counted"], bool)
            C_rows[name] = dict(zip(np.asarray(D["idx"])[c].tolist(),
                                    zip(np.asarray(D["area_ac"], float)[c].tolist(),
                                        np.asarray(D["bu"], float)[c].tolist())))
            # 0.4.6: what returned of each reading put back with some of its values: the cleaned map average's, and
            # SMS's for a reading only SMS's query counts (the same substitute, so the same numbers where both have it)
            part = {**((MS["readings"].get(name) or {}).get("partial") or {} if MS is not M1 else {}),
                    **(D.get("partial") or {})}
            if part:                                     # the card of the map and the record say what returned
                rows["partial"] = part
            G_rows[name] = rows
            p.pop("hand", None)
            if e:
                p["hand"] = hand_record(e, rows, {**D, "partial": part} if part else D, P0["keep"], back_ok(P0),
                                        fid_pos, all_ids, left_ids)
        y = figure_of(p, method)
        p["figure"] = y
        p["calibration"] = ({"cv_pct": cv, "lo": y * (1 - 1.96 * cv / 100), "hi": y * (1 + 1.96 * cv / 100),
                             "half": 1.96 * cv / 100 * y} if (cv and y is not None) else None)
        polys_out.append(p)
    M = {k_: base[k_] for k_ in ("rule", "rule_text", "crs", "position", "yield_column", "columns", "n")}
    M.update(polygons=polys_out, rows=rows_out, readings=read_out, geoms=geoms)
    if E:
        notes = notes + hand_notes(E, M["polygons"])
        M["plot_edits"] = E
    M.update(method=method, method_text=METHODS[method], ground_rows=G_rows, cleaned_rows=C_rows,
             pairs=pair_table(M["polygons"], method, cv), cv_pct=cv, interior_m=im,
             ground_notes=notes + A["notes"], duplicates=A["duplicates"], decoded_added=A["decoded_added"],
             convergence_deg=A["convergence_deg"], grid_heading=bool(grid_heading))
    M["measured"] = [str(pkeys[k][0]) for k in sorted(at)]   # 0.4.6: the polygons measured by this call
    M["subst"] = subst                                  # 0.4.6: each plot's substitute moisture (PART_RULE)
    M["_reuse"] = {"sig": sig, "keys": pkeys, "edits": [E.get(key[0]) for key in pkeys], "A": A}
    return M


def _frame_sig(g) -> str | None:
    """A digest of a GeoDataFrame's content (every column, the geometry as WKB, the crs; None for none): two reads of
    one file give the same digest, any change of a value another. None when it cannot be made (nothing is reused)."""
    import hashlib
    if g is None:
        return "none"
    try:
        h = hashlib.sha256()
        h.update(repr((len(g), [str(c) for c in g.columns], str(g.crs))).encode("utf-8"))
        gc = g.geometry.name
        h.update(pd.util.hash_pandas_object(pd.DataFrame(g.drop(columns=[gc])), index=True).to_numpy().tobytes())
        for b in shapely.to_wkb(np.asarray(g.geometry.values)):
            h.update(b if b is not None else b"-")
        return h.hexdigest()
    except Exception:                                   # noqa: BLE001 - not digested: measured again in full
        return None


def _measure_sig(flagged, decoded, rule, grid_heading, margin_m, cols, poly_crs) -> str | None:
    """measure_all's signature of what every polygon's measure depends on besides its own shape and hand edits: the
    readings (the flagged and the decoded file's content), the edge rule, the grid heading, the margin of the rows,
    the columns read and the crs of the polygons. None: no reuse."""
    a, b = _frame_sig(flagged), _frame_sig(decoded)
    if a is None or b is None:
        return None
    return repr((a, b, rule_key(rule), bool(grid_heading), float(margin_m or 0.0),
                 sorted((str(k), str(v)) for k, v in (cols or {}).items()), str(poly_crs)))


def _with_ids(A: dict, fid) -> dict:
    """ground_readings' A of an earlier measure as this measure wants it: with the readings' ids when it needs them
    (fid given; made as measure_all makes them), without them else (a copy: the earlier one stays as it was)."""
    if fid is None:
        return {k: v for k, v in A.items() if k != "id"} if "id" in A else A
    if "id" in A:
        return A
    out = dict(A)
    out["id"] = reading_ids(out, fid)
    return out


def _rows_ids(rows: dict, A: dict) -> dict:
    """A polygon's grain / ground rows of an earlier measure with the ids as measure_ground gives them with this A
    (its 'id' at the rows' readings when A has ids, none else)."""
    if "id" in A and "id" not in rows:
        return dict(rows, id=A["id"][rows["idx"]])
    if "id" not in A and "id" in rows:
        return {k: v for k, v in rows.items() if k != "id"}
    return rows


# 0.4.6: the last measures kept in this process (run's and detail_of's), so that a hand edit measures again only the
# plot it changed; keyed by what was measured (the flagged file, the polygon file, the margin); measure_all checks
# that the readings are the same (by content) before it takes anything from them
REUSE_MAX = 3
_REUSE: dict = {}
_REUSE_LOCK = threading.Lock()                  # the app's sessions run in threads of one process


def reuse_get(key):
    """The measure kept under key (reuse_put), or None."""
    with _REUSE_LOCK:
        return _REUSE.get(key)


def reuse_put(key, M: dict):
    """Keeps measure_all's result M under key, the latest REUSE_MAX keys only."""
    with _REUSE_LOCK:
        _REUSE.pop(key, None)
        _REUSE[key] = M
        while len(_REUSE) > REUSE_MAX:
            _REUSE.pop(next(iter(_REUSE)))


def reuse_clear():
    """Forgets every measure kept (the next measure measures every polygon)."""
    with _REUSE_LOCK:
        _REUSE.clear()


# 0.4.6: the files read in this process (the flagged file, the decoded file with what the import computed, the
# replay's frame of the flagged file), so that a hand edit does not read them again; keyed by the file's path, size
# and modification time (a file written again is read again), the latest READ_MAX only
READ_MAX = 4
_READ: dict = {}


def _file_stamp(path) -> tuple:
    """(path, size, modification time in ns) of a file and of the .dbf beside a .shp (its values)."""
    p = os.path.normcase(os.path.abspath(str(path)))
    out = [p]
    for q in ([p] + ([p[:-4] + ".dbf"] if p.endswith(".shp") else [])):
        st_ = os.stat(q) if (q == p or os.path.exists(q)) else None
        out += [st_.st_size, st_.st_mtime_ns] if st_ is not None else [None, None]
    return tuple(out)


def _copy_read(v):
    """A copy of what cached_read keeps, so that the caller may change its own (a frame: copied; else as it is)."""
    return v.copy() if isinstance(v, (pd.DataFrame, pd.Series)) else v


def cached_read(kind: str, path, read, extra=None):
    """read() of the file at path, once per version of the file in this process (0.4.6): kept under (kind, the
    file's path, size and modification time, extra: what else the result depends on), the latest READ_MAX; each call
    gets a copy. A file that cannot be stated is read every time."""
    try:
        key = (kind, _file_stamp(path), extra)
    except OSError:
        return read()
    with _REUSE_LOCK:
        hit = _READ.get(key)
    if hit is None:
        hit = read()
        with _REUSE_LOCK:
            _READ.pop(key, None)
            _READ[key] = hit
            while len(_READ) > READ_MAX:
                _READ.pop(next(iter(_READ)))
    return _copy_read(hit)


def read_clear():
    """Forgets every file kept by cached_read."""
    with _REUSE_LOCK:
        _READ.clear()


def reuse_key(kind: str, *paths, margin_m: float = 0.0) -> tuple:
    """The key of a kept measure: its kind ('run', 'detail'), its files (absolute, case folded) and its margin."""
    return (kind, *(os.path.normcase(os.path.abspath(str(p))) for p in paths), float(margin_m or 0.0))


def decoded_values(path, import_rec):
    """The decoded file's readings with what the import computed for them (sms_import.all_import_values), with the
    import's own settings (import_rec: the cleaning's sms_import record; None: the yields as the file gives them).
    (GeoDataFrame or None, note)."""
    if not path or not os.path.exists(str(path)):
        return None, "no decoded file"
    from engine import sms_import as si
    RS = (dict(import_rec.get("resolved") or {}, family=import_rec.get("family"),
               sources=import_rec.get("sources") or {}) if isinstance(import_rec, dict) and
          import_rec.get("resolved") else None)
    try:
        # 0.4.6: read and computed once per version of the file and settings in this process (a copy each time)
        return cached_read("decoded", str(path), lambda: si.all_import_values(str(path), RS),
                           extra=repr(sorted((RS or {}).items(), key=lambda kv: str(kv[0])))), None
    except Exception as e:                               # noqa: BLE001 - grain / ground then from the flagged file
        return None, f"the decoded file {os.path.basename(str(path))} could not be read ({type(e).__name__}: {e})"
