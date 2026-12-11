# -*- coding: utf-8 -*-
"""Harvest replay: how the machines moved, from the raw logs (the 'motion' part of the replay's payload).

    from engine import replay, replay_motion
    P = replay.replay_payload(shp)                                  # the readings, as before
    P["motion"] = replay_motion.motion_part(raw_root, P)            # every logged position, header state, tractors
    python -m engine.replay <shp> --motion <raw folder> --out replay.html

It reads data only. Nothing here enters a reading, a cleaning or any file of the import: the readings of the replay
stay those of the point file; this part only says where each machine was between them (header up, turning,
stopped, unloading) and where the tractors with their grain carts went. The .jdl decoder is called with extra
channels (jd_jdl.decode_file(extra=...)), which adds them to the decoded samples and changes nothing else.

WHAT A JOHN DEERE GEN4 / G5 LOG HOLDS (measured on logs of X9 combines and a 9R tractor with a grain cart of one field
and day; every display writes its own logs):
- the GNSS receiver at 5 Hz all the time the display logs, the header up and stopped included (type-1 records);
- a combine: the two end points of the cutter bar at 5 Hz while it moves (type-2), placed by the display from the
  receiver and its heading; the bar is perpendicular to the machine's own heading, which the receiver's terrain
  compensation gives: it does not flip when the machine backs up. Measured: the point the file names as the machine's
  reference (behind the receiver by the receiver's x offset, which the file gives) moves with the least side slip of
  any point on the centre line: it is the front (fixed) axle, so the heading is the body's and a combine pivots about it;
- the section work states (type-4): every section off = the monitor counts no area (the header up or the recording
  stopped by hand); the readings exist only while some section is on;
- on an X9: an on/off channel, ISO DDI 2506, 1 Hz, that is on exactly while the grain tank empties (its name is not
  written in the file: it is taken as the unloading auger because every one of its on-times matches a drop of the
  tank's grain mass and a grain cart beside the combine), the tank's grain mass (DDI 3826, grams) and its fill
  (DDI 2012, %), all the display's own estimates;
- a tractor (no grain-flow channel): its receiver at 5 Hz and, while it moves, the two end points of its implement as
  the display places it; the implement's x offset in the file is the length the display is set up with for the grain
  cart (hitch to axle: read per tractor, TRACTOR['L'] when the file has none); no cart scale and no unloading signal.
All the displays log on the receivers' clock (GPS-synchronised UTC, ms): the machines are on one time base.

THE OTHER RAW FORMATS (0.4.6, load_units_for): the same motion from the combines' own records, read aside by the
format's reader (nothing of the decode or the cleaning reads them), one unit per combine of the file, no tractor and
no unloading channel in either (the unloadings are then not known, never 0):
- a Case IH / New Holland AFS Pro 700 card (.cn1, engine/formats/cnh_cn1.motion_records): a record a second with a
  position, the display's heading and the logging bit (.tlo[0] bit 0); the records with the bit off (dropped by the
  decode) are logged too, so the turns at the headlands have positions. The position is the middle of the header (the
  card's reading point): the front axle is drawn CNH_HEADER_M behind it (a drawing default, not in the card). Header
  up = the logging bit off (area counting off, not a height sensor). Time: the display clock (the readings' clock),
  with the receiver's own spacing.
- a John Deere GreenStar 3 card (.fdl / .fdd, engine/formats/jd_gs3_rcd.motion_records): a record a second with the
  header point (dtiComputedImplement, the reading's position), its heading, the header status and the sections'
  recording states. Header up = dtHeaderStatus Off or every section Off. Found on the cards checked: with the header
  up the display logs about 10 to 12 s more and then pauses its log until the header goes down, so most of a turn is
  a logging gap, drawn as an estimated path (F_EST) like any other gap that moved. The header is drawn at the logged
  point (where the readings and the SMS export of the same logs lie, as for .cn1), the front axle gs3_header_m() behind
  it: the .fdl's axle-to-connection offset when it places the connection 1 to 10 m ahead of the axle (GS3_A2C_M),
  else HEADER_DEFAULT_M (a drawing default; the offset was 0 on the cards checked). Time: UTC, as the readings.
For both the logged heading takes the place of the cutter bar a .jdl gives (heading within BAR_TOL_S of a sample),
and a logging gap is a stretch of more than GAP_1HZ_S with no record (the records come once a second).
Any other format has no position between its readings: the replay of its readings draws an estimated turn between
two passes instead (engine/replay.estimated_turns), never as logged.

HOW EACH THING IS DERIVED (the constants below, all in this module):
- position: every fix on a 0.2 s grid (DT_S), smoothed with a Gaussian of SMOOTH_S (never across a logging gap);
  fixes more than OUTLIER_KM from the machine's median position are dropped (lat / lon 0);
- a stop: the smoothed speed below STOP_V (and back above MOVE_V to move again) for at least MIN_STOP_S; while it
  lasts the machine is held at the middle of its fixes when they stay within STOP_HOLD_M (no GPS jitter is drawn);
- heading, combine: the display's own body heading (perpendicular to the logged cutter bar) where a bar sample is
  within BAR_TOL_S, else the direction of travel of the front axle; held while stopped; smoothed with SMOOTH_S;
  position drawn = the front axle (the file's reference point), the header = HEADER ahead of it as logged (median
  distance from the front axle to the logged bar centre while harvesting);
- reverse, combine: the front axle moving against the body heading faster than REV_V for at least MIN_REV_S;
- heading, tractor: the direction of travel of its receiver, smoothed, held while stopped; a move against the held
  heading (more than 120 degrees off) is a reverse, the heading is kept;
- tractor and cart: an articulated 4WD tractor: the joint TRACTOR['a'] behind the receiver, the rear frame trailing
  the joint (TRACTOR['b'] to the rear axle), the drawbar TRACTOR['c'] behind the rear axle (these three: defaults of a
  typical 9R with a grain cart, not read from the file), the cart axle trailing the drawbar at the cart length the
  display stores in the file (TRACTOR['L'], a typical grain cart's, when it stores none): every part follows the path
  behind it (a tractrix), so the cart cuts the corners; checked against the display's own placement of the cart (rms
  reported);
- a logging gap longer than GAP_S: held when the machine is within HOLD_M at both ends (stopped) and the gap lasts
  at most HOLD_MAX_S ('no log': drawn faint where it was last logged, counted as no record, never as stopped), else
  an estimated smooth path (cubic Hermite) marked estimated, up to EST_MAX_S; a longer gap (a night) hides the
  machine and leaves that time out of its time in the field (and out of the file: a hidden stretch longer than
  HIDE_CUT_S is not drawn sample by sample, the unit's 'cuts' say where the time jumps). Each gap is classed on its
  own (0.4.8): a lone record between two gaps keeps them apart wherever it falls against the grid;
- the time counted: from the first reading of the file on (the replay's time 0, where it starts playing); what the
  logs hold before it is neither played nor counted (0.4.8), and a note says how long it was;
- the grid's limit: MOTION_MAX_GRID samples for all the machines together (the combines of the readings first); a
  machine past it is left out with a note (0.4.8: never a silent failure);
- the field window: each machine is shown from its first fix to its last fix within FIELD_PAD_M of the readings'
  box (the drive to the next field is left out and said);
- unloading: the auger channel's on-times (at least UNLOAD_MIN_S, gaps up to UNLOAD_MERGE_S joined); the grain moved =
  the tank mass before minus after (no tank mass in the logs: not known, None, never 0); the cart beside it = the
  cart axle in the combine's frame within the box around the spout position (BESIDE_* around the median position of
  the carts while the augers ran) with the headings within BESIDE_DH; 'on the go' when the combine moved for at least
  half of the auger time, else 'stopped'; without an auger channel the unloadings are the times a cart is beside a
  combine for at least BESIDE_MIN_S (inferred); with neither an auger channel nor a tractor in the logs the
  unloadings are not known (field['known'] False), never 0;
- an auger on-time in which the tank's mass fell by one of its logged steps or less moved no grain: it is counted
  apart ('auger_no_grain'), not as an unloading, and is in no count, time or mass of the unloadings;
- the tractors: a machine with no grain-flow channel is taken as the tractor with the grain cart only when it was in
  the field while a combine was (a seeding or spraying log of the same field and year is left out, with a note);
- waiting for the cart: before a stopped unloading, the time the combine stood still before a cart came beside it
  (only when a tractor is in the logs; without one, only the time it stood before the auger came on is kept, with no
  word of a cart).
"""
from __future__ import annotations

import base64
import math
import os
import re

import numpy as np
import pandas as pd

from engine.formats import jd_jdl as J

FORMAT_VERSION = 1
DT_S = 0.2                 # the grid of the motion (the receivers' 5 Hz)
SMOOTH_S = 0.4             # Gaussian sigma of the position and heading smoothing
OUTLIER_KM = 50.0          # fixes farther than this from the machine's median position are garbage
STOP_V = 0.15              # m/s: below this the machine stops ...
MOVE_V = 0.30              # ... and above this it moves again
MIN_STOP_S = 1.0           # a stop shorter than this is not drawn as a stop
STOP_HOLD_M = 0.6          # a stop whose fixes stay within this of their middle is drawn still
BAR_TOL_S = 1.0            # a logged cutter bar this close in time gives the heading
REV_V = 0.20               # m/s backwards along the body heading: reversing ...
MIN_REV_S = 0.6            # ... for at least this long
GAP_S = 2.0                # no fix for longer than this: a logging gap
HOLD_M = 3.0               # a gap whose ends are this close: the machine stood still ...
HOLD_MAX_S = 3600.0        # ... held as 'no log' up to this long; longer (a night): not shown, not counted
EST_MAX_S = 600.0          # a longer gap that moved hides the machine instead of an estimated path
FIELD_PAD_M = 150.0        # the field window: the readings' box and this much around it
UNLOAD_MIN_S = 5.0         # an auger on-time shorter than this is not an unloading
UNLOAD_MERGE_S = 5.0       # auger on-times this close are one unloading
BESIDE_FWD_M = 7.0         # the cart axle within this fore-aft of the spout position ...
BESIDE_LAT_M = 4.0         # ... and within this sideways of it ...
BESIDE_DH = 35.0           # ... with the cart and the combine within this many degrees of heading
BESIDE_MIN_S = 20.0        # without an auger channel: a cart beside this long is an unloading (inferred)
TANK_FULL_PCT = 70.0       # 'stopped with the tank this full and no cart beside': a context number
DDI_AUGER, DDI_TANK_PCT, DDI_TANK_G, DDI_TW, DDI_FLOW = 2506, 2012, 3826, 8, 510
EXTRA = {(DDI_AUGER, "unitless"), (DDI_TANK_PCT, "prcnt"), (DDI_TANK_G, "g")}
LB_KG = 0.45359237
MOTION_MAX_BYTES = 3_000_000   # the encoded tracks above this are thinned (every 2nd, 4th ... sample of the grid)
MAX_STEP = 8               # ... at most every 8th (1.6 s)
MOTION_MAX_SAMPLES = 1_000_000   # ... and above this many drawn samples of all the machines (the player's memory)
HIDE_CUT_S = 60.0          # a hidden stretch (a night) longer than this is left out of the drawn samples (a 'cut')
MOTION_MAX_GRID = 8_000_000   # the DT_S grid samples of all the machines together (the memory of the motion: about
                              # 18.5 days in the field for one machine): a machine past it is left out, with a note
TANK_PCT_Q = 0.001         # the tank's fill in the file, in steps of this (the display logs it in 0.4 % steps)
# defaults of a typical articulated 4WD tractor (a 9R) with a grain cart (m): joint behind the receiver, joint to rear
# axle, rear axle to drawbar, drawbar to cart axle; 'front': joint to front axle. L is replaced by the cart length the
# display stores in the tractor's file (cart_geometry) when it is there and plausible (CART_L_M)
TRACTOR = {"a": 1.0, "b": 1.93, "c": 0.5, "L": 5.79, "front": 1.93}
CART_L_M = (1.0, 20.0)     # a cart length read from the file outside this range (m) is not used
HEADER_DEFAULT_M = 4.4     # the header ahead of the front axle when nothing measures it (the drawing's default)
CNH_HEADER_M = HEADER_DEFAULT_M   # a .cn1 card's position is the header's middle: the front axle this far behind
GS3_A2C_M = (1.0, 10.0)    # a GreenStar 3 axle-to-connection offset (forward, m) used as the header's distance ahead
GAP_1HZ_S = 2.5            # the logging gap of the formats logged once a second (.cn1, GreenStar 3): 2.5 intervals
FMT_JDL, FMT_CN1, FMT_GS3 = "jd_jdl", "cnh_cn1", "jd_gs3_rcd"
MOTION_FORMATS = (FMT_JDL, FMT_CN1, FMT_GS3)
# what each raw format's motion is (the player's help, its legend and the app's caption say it in these words)
SOURCES = {
    FMT_JDL: {"format": FMT_JDL, "label": "John Deere Gen4 / G5 display logs (.jdl)", "rate": "five times a second",
              "files": "raw .jdl logs",
              "header": "area counting off from the monitor (every section off), not a header-height sensor: the "
                        "header may be up or the operator may have stopped the recording",
              "legend": "area counting off (the monitor's sections), not a height sensor"},
    FMT_CN1: {"format": FMT_CN1, "label": "Case IH / New Holland AFS Pro 700 card (.cn1)", "rate": "once a second",
              "files": "raw Case IH / New Holland card (.cn1)",
              "header": "the record's logging bit off (area counting off), not a header-height sensor: the header "
                        "may be up or the operator may have stopped the recording",
              "legend": "the card's logging bit off (area counting off), not a height sensor",
              "position": "The card places each record at the middle of the header (the two header ends it logs): "
                          "the combine is drawn with its header there and turns about its front axle, drawn "
                          f"{CNH_HEADER_M:.2f} m behind it (a drawing default, not in the card). The heading is the "
                          "one the display logged with each record. The records with the logging bit off (the header "
                          "up, the turns) are logged too: the decode leaves them out, the replay draws them."},
    FMT_GS3: {"format": FMT_GS3, "label": "John Deere GreenStar 3 card (.fdl / .fdd)", "rate": "once a second",
              "files": "raw GreenStar 3 card (.fdl / .fdd)",
              "header": "the display's header status off or every section off (its own header switch and section "
                        "states)",
              "legend": "the display's header status off or every section off",
              "position": "The card places each record at the point the readings lie on (the display's computed "
                          "implement point): the combine is drawn with its header there and turns about its front "
                          "axle, drawn behind it by the card's axle-to-connection offset when it gives one, else "
                          f"{HEADER_DEFAULT_M:.2f} m (a drawing default, not in the card). The heading is the one the "
                          "display logged. With the header up the display logs about 10 to 12 s more and then "
                          "pauses its log until the header goes down: most of a turn has no position and is drawn as "
                          "an estimated path (dashed, the machine faint), never as logged."},
}
# flags of a motion sample
F_REC, F_AUGER, F_STOP, F_REV, F_EST, F_HIDE, F_NOLOG = 1, 2, 4, 8, 16, 32, 64


# ------------------------------------------------------------------------------------------------- reading the logs
def field_matches(name: str | None, field: str | None, exact: bool) -> bool:
    """A file's field name against the field asked for: the same name (exact: the field comes from the decoded units,
    so 'North' never takes in the files of 'North East'), or, not exact (the command line's --motion-field, typed by
    hand), also a name that contains it, ignoring case."""
    if name == field:
        return True
    return (not exact) and bool(field) and field.lower() in (name or "").lower()


class Units(list):
    """load_units's machines (a list), with left_out: one sentence per machine of the folder that logged on the same
    days under another field name on its display and was not read (the player lists them under 'Not shown')."""
    left_out: list = []


def load_units(root: str, field: str | None = None, season: int | None = None, log=print,
               exact: bool = False, scopes=None) -> list[dict]:
    """Every machine of one field and season in a folder of .jdl logs: combines (a grain-flow channel) and tractors
    (none). field: the display's field name (None: the field of the most files of the latest season); exact: only
    that name (the app: the field of the decoded units), else also the names that contain it (field_matches).
    scopes: (field, season) pairs (scopes_of_units: every pair of the units decoded), read exactly; they replace
    field and season. A machine's files under any of these names are one track. The machines of the folder that
    logged on the same days (UTC dates) under another name are not read: Units.left_out says so, one each."""
    metas, warns = J._scan(root)
    for w in warns:
        log("note: " + w)
    if not metas:
        return Units()
    every = metas
    if scopes:
        want = {(str(f), int(s)) for f, s in scopes}
        metas = [m for m in metas if (m.field, J._season(m)) in want]
        seasons = {s for _, s in want}
    else:
        if season is None:
            season = max(J._season(m) for m in metas)
        metas = [m for m in metas if J._season(m) == season]
        if field is None:
            cnt = pd.Series([m.field for m in metas]).value_counts()
            field = str(cnt.index[0]) if len(cnt) else ""
            exact = True                                  # a name of the files themselves: only that one
        metas = [m for m in metas if field_matches(m.field, field, exact)]
        seasons = {season}
    groups = {}
    for m in metas:
        groups.setdefault(m.vin, []).append(m)
    days = {_day(m.ref_ms) for m in metas}
    others = {}
    for m in every:
        if m.vin not in groups and J._season(m) in seasons and _day(m.ref_ms) in days:
            others.setdefault(m.vin, m)
    out = Units()
    out.left_out = [f"{model_name(m.model) or 'a machine'} {m.vin[-6:]}: logged on the same day under another field "
                    "name on its display, so its logs were not read (not shown)" for _, m in sorted(others.items())]
    for vin, ms in sorted(groups.items()):
        ms = sorted(ms, key=lambda x: x.ref_ms)
        fds = [J.decode_file(m.path, m, extra=EXTRA) for m in ms]
        samples, gn, en, cw = J._concat_files(fds)
        harvest = any(c[0] == DDI_FLOW for m in ms for c in m.channels.values())
        m0 = ms[0]
        hdr = [m.header_xyz_mm[0] / 1000.0 for m in ms if m.header_xyz_mm]
        out.append({"vin": vin, "model": model_name(m0.model), "kind": "combine" if harvest else "tractor", "files": len(ms),
                    "field": m0.field, "season": season, "gnss": gn, "ends": en, "cws": cw, "samples": samples,
                    "gnss_x": float(m0.gnss_xyz_m[0]) if m0.gnss_xyz_m else 0.0,
                    "header_x": float(np.median(hdr)) if hdr else float("nan"),
                    "implements": _implement_names(m0)})
        log(f"motion: {model_name(m0.model)} {vin}: {len(ms)} file(s), {0 if gn is None else len(gn):,} fixes, "
            f"{'combine' if harvest else 'no grain-flow channel: a tractor'}")
    return out


def _day(ms) -> int:
    """The UTC day of a time in ms (days since 1970)."""
    return int(ms // 86_400_000) if ms else -1


def _sections_of(t_ms, on) -> dict:
    """A unit's 'cws' (the section work states load_units gives a .jdl combine) from one on / off state per record:
    one section, on where the record records (the .cn1 logging bit; GreenStar 3: header on and some section on)."""
    t = np.asarray(t_ms, np.int64)
    return {0: (t, np.asarray(on, bool).astype(np.uint8).reshape(-1, 1))}


def _gnss_of(f: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({"t_ms": f["t_ms"].to_numpy(np.int64), "lat": f["lat"].to_numpy(float),
                         "lon": f["lon"].to_numpy(float)})


def load_units_cnh(root: str, unit_ids, log=print) -> list[dict]:
    """The combines of a Case IH / New Holland card (.cn1) for the motion, one per vehicle of the tasks unit_ids (none:
    every task of the card; engine/formats/cnh_cn1.motion_records: every record, the logging bit off included). Each unit as load_units's,
    with 'heading' (the display's, in place of a cutter bar), 'gap_s' GAP_1HZ_S and 'source' FMT_CN1; the position is
    the header's middle, so the front axle is CNH_HEADER_M behind it (gnss_x = header_x = CNH_HEADER_M)."""
    from engine.formats import cnh_cn1 as N
    out = Units()
    out.left_out = []
    ids = list(unit_ids or []) or [u.id for u in N.list_units(root)]      # none given (the command line): every task
    for veh, f in sorted(N.motion_records(root, ids, log=log).items()):
        if not len(f):
            continue
        t = f["t_ms"].to_numpy(np.int64)
        out.append({"vin": str(veh), "model": "", "kind": "combine", "files": int(f["task"].nunique()),
                    "field": None, "season": None, "gnss": _gnss_of(f), "ends": None,
                    "cws": _sections_of(t, f["logging"].to_numpy(bool)), "samples": {},
                    "heading": (t, f["heading"].to_numpy(float)), "gap_s": GAP_1HZ_S, "source": FMT_CN1, "make": None,
                    "gnss_x": CNH_HEADER_M, "header_x": CNH_HEADER_M, "implements": []})
        log(f"motion: {veh}: {len(f):,} records ({int((~f['logging'].to_numpy(bool)).sum()):,} with the logging bit "
            "off)")
    return out


def gs3_header_m(axle_to_connection_m) -> float:
    """How far a GreenStar 3 combine's header (the logged point) is drawn ahead of its front axle (m): the .fdl's
    vrNonSteeringAxleToConnectionOffset when it places the connection GS3_A2C_M ahead of the axle, else
    HEADER_DEFAULT_M (0 or no offset on the display: a drawing default, not in the card). The offset is read as the
    decode's fallback reads it (engine/formats/jd_gs3_rcd: the header point = the receiver moved forward by
    GPS-to-axle minus axle-to-connection), so a connection ahead of the axle is a negative offset; one of the other
    sign or out of GS3_A2C_M is not used."""
    try:
        a = -float(axle_to_connection_m)
    except (TypeError, ValueError):
        return HEADER_DEFAULT_M
    return a if np.isfinite(a) and GS3_A2C_M[0] <= a <= GS3_A2C_M[1] else HEADER_DEFAULT_M


def load_units_gs3(root: str, unit_ids, log=print) -> list[dict]:
    """The combines of a John Deere GreenStar 3 card for the motion, one per machine of the units unit_ids (none: every
    harvest unit; engine/formats/jd_gs3_rcd.motion_records: every record, the header up included). Each unit as load_units's, with
    'heading', 'gap_s' GAP_1HZ_S and 'source' FMT_GS3; the position is the point the display logs for the readings
    (dtiComputedImplement), so the header is drawn there and the front axle gs3_header_m behind it (gnss_x = header_x,
    as a .cn1 card's)."""
    from engine.formats import jd_gs3_rcd as G
    out = Units()
    out.left_out = []
    for mach, f in sorted(G.motion_records(root, list(unit_ids) if unit_ids else None, log=log).items()):
        if not len(f):
            continue
        t = f["t_ms"].to_numpy(np.int64)
        hx = gs3_header_m(f.attrs.get("axle_to_connection_m"))
        out.append({"vin": str(mach), "model": str(f.attrs.get("model") or ""), "kind": "combine", "files": 1,
                    "field": None, "season": None, "gnss": _gnss_of(f), "ends": None,
                    "cws": _sections_of(t, f["recording"].to_numpy(bool)), "samples": {},
                    "heading": (t, f["heading"].to_numpy(float)), "gap_s": GAP_1HZ_S, "source": FMT_GS3,
                    "make": "john_deere", "gnss_x": hx, "header_x": hx, "implements": []})
        log(f"motion: {mach}: {len(f):,} records ({int((~f['recording'].to_numpy(bool)).sum()):,} with the header "
            "up or every section off)")
    return out


def load_units_for(fmt: str, root: str, unit_ids=(), field: str | None = None, season: int | None = None,
                   scopes=None, log=print, exact: bool = True) -> list[dict]:
    """The machines' motion units of a raw format (MOTION_FORMATS): the .jdl logs of the field (load_units: field,
    season, scopes), the combines of the tasks of a .cn1 card or of the units of a GreenStar 3 card (unit_ids: those
    the file was decoded from). Any other format: [] (it has no record between its readings)."""
    if fmt == FMT_JDL:
        return load_units(root, field=field, season=season, log=log, exact=exact, scopes=scopes or None)
    if fmt == FMT_CN1:
        return load_units_cnh(root, unit_ids, log=log)
    if fmt == FMT_GS3:
        return load_units_gs3(root, unit_ids, log=log)
    return Units()


def _who(u: dict) -> str:
    """A machine in a note: its model (or 'a combine' / 'a machine') and the end of its id."""
    return f"{u.get('model') or ('a combine' if u.get('kind') == 'combine' else 'a machine')} {str(u['vin'])[-6:]}"


def model_name(model: str) -> str:
    """The model as the maker writes it: the display logs an X9 as 'X91000' (series and size run together)."""
    m = re.fullmatch(r"(X9)(\d{3,4})", (model or "").strip())
    return f"{m.group(1)} {m.group(2)}" if m else (model or "").strip()


def scope_of_units(unit_ids) -> tuple[str | None, int | None]:
    """(field, season) of the units a .jdl file was decoded from (jd_jdl unit ids 'machine::field::crop::season'):
    the motion is read for that field and season only (its tractors included, which are no unit of the file). The
    pair of the most units; (None, None) when the ids say nothing (load_units then takes the field of the most
    files of the latest season)."""
    pairs = []
    for uid in unit_ids or []:
        parts = str(uid).split("::")
        if len(parts) >= 4:
            try:
                pairs.append((parts[1], int(parts[-1])))
            except ValueError:
                continue
    if not pairs:
        return None, None
    cnt = {}
    for p_ in pairs:
        cnt[p_] = cnt.get(p_, 0) + 1
    field, season = max(cnt, key=lambda k: (cnt[k], k[1]))
    return field, season


def scopes_of_units(unit_ids) -> tuple:
    """Every (field, season) pair of the units a .jdl file was decoded from (jd_jdl unit ids
    'machine::field::crop::season'), sorted: the motion is read for all of them (a second combine, or the same one,
    whose display used another name for the field is then in the replay too). () when the ids say nothing."""
    pairs = set()
    for uid in unit_ids or []:
        parts = str(uid).split("::")
        if len(parts) >= 4:
            try:
                pairs.add((parts[1], int(parts[-1])))
            except ValueError:
                continue
    return tuple(sorted(pairs))


def _implement_names(m) -> list:
    """The device names of a file's definitions besides the machine (a grain cart's name typed on the display)."""
    try:
        frames, _ = J._read_frames(m.path, max_bytes=3_000_000)
        pay = next(p for p in frames[:3] if J._first(J._fields(p), 5) is not None)
        eq = J._fields(J._first(J._fields(J._first(J._fields(pay), 5)), 10))
        names = []
        for dev in J._all(eq, 2):
            f = J._fields(dev)
            if not J._str(J._first(f, 4, b"")).strip():
                nm = J._str(J._first(f, 5, b"")).strip()
                if nm:
                    names.append(nm)
        return names
    except Exception:                                     # noqa: BLE001 - only a label
        return []


# ------------------------------------------------------------------------------------------------- small helpers
def duration_text(s: float) -> str:
    """A duration as the player writes it (its msx): '32.80 s', '7 min 17.40 s', '1 h 02 min 05.00 s'."""
    if s is None or s != s:
        return "—"
    d = int(round(float(s) * 100))
    m = d // 6000
    if m >= 60:
        h = d // 360000
        m = (d - h * 360000) // 6000
        r = d - h * 360000 - m * 6000
        return f"{h} h {m:02d} min {r / 100:05.2f} s"
    r = d - m * 6000
    return f"{m} min {r / 100:05.2f} s" if m else f"{r / 100:.2f} s"


def _runs(mask) -> list:
    m = np.r_[False, np.asarray(mask, bool), False].astype(np.int8)
    d = np.diff(m)
    return list(zip(np.flatnonzero(d == 1).tolist(), np.flatnonzero(d == -1).tolist()))


def _gap_runs(gid) -> list:
    """The runs [a, b) of grid samples inside one logging gap each: gid is the index of the fix that ends the gap of a
    sample (-1 outside a gap); a change of gid starts a new run, so two gaps next to each other stay two."""
    gid = np.asarray(gid, np.int64)
    if not len(gid):
        return []
    cut = np.flatnonzero(np.diff(gid) != 0) + 1
    b = np.r_[0, cut, len(gid)]
    return [(int(a), int(e)) for a, e in zip(b[:-1], b[1:]) if gid[a] >= 0]


def _gauss(v, sigma_n, seg):
    """Gaussian smoothing (sigma in samples) inside each segment id of seg (never across a gap); NaN kept."""
    out = np.array(v, float)
    if sigma_n <= 0:
        return out
    k = np.arange(-int(3 * sigma_n), int(3 * sigma_n) + 1)
    w = np.exp(-0.5 * (k / sigma_n) ** 2)
    w /= w.sum()
    for a, b in _seg_bounds(seg):
        x = out[a:b]
        if b - a < 3 or not np.isfinite(x).all():
            continue
        p = len(k) // 2
        out[a:b] = np.convolve(np.pad(x, p, mode="edge"), w, mode="valid")
    return out


def _seg_bounds(seg):
    seg = np.asarray(seg)
    if not len(seg):
        return []
    cut = np.flatnonzero(np.diff(seg) != 0) + 1
    b = np.r_[0, cut, len(seg)]
    return list(zip(b[:-1].tolist(), b[1:].tolist()))


def _compass(ux, uy):
    return (np.degrees(np.arctan2(ux, uy)) + 360.0) % 360.0


def _step(t_src, v_src, t, hold_ms=None):
    """Last sample at or before t (NaN before the first; with hold_ms, NaN when older than that)."""
    out = np.full(len(t), np.nan)
    if t_src is None or not len(t_src):
        return out
    i = np.searchsorted(t_src, t, side="right") - 1
    ok = i >= 0
    out[ok] = v_src[i[ok]]
    if hold_ms is not None:
        old = ok & (t - t_src[np.maximum(i, 0)] > hold_ms)
        out[old] = np.nan
    return out


def _any_section_on(cw, t) -> np.ndarray:
    on = np.zeros(len(t), bool)
    for _, (tt, ss) in (cw or {}).items():
        if not len(tt):
            continue
        st = (ss == 1).any(axis=1)
        i = np.searchsorted(tt, t, side="right") - 1
        on |= np.where(i >= 0, st[np.maximum(i, 0)], False)
    return on


# ------------------------------------------------------------------------------------------------- one machine's track
def _track(u: dict, lat0: float, lon0: float, box=None, max_n: int | None = None) -> dict | None:
    """The smoothed track of one machine on the DT_S grid (local metres east / north of lat0, lon0). max_n: the grid
    samples it may take (the grid spans its first to its last position in the field, nights included); more:
    {"too_long": samples, "span_s": seconds} and no track."""
    gn = u["gnss"]
    if gn is None or not len(gn):
        return None
    t = gn.t_ms.to_numpy(np.int64)
    lat, lon = gn.lat.to_numpy(float), gn.lon.to_numpy(float)
    x, y = J._local_xy(lat, lon, lat0, lon0)
    x, y = np.asarray(x, float), np.asarray(y, float)
    med = np.hypot(x - np.median(x), y - np.median(y))
    ok = np.isfinite(x) & np.isfinite(y) & (med < OUTLIER_KM * 1000)
    t, x, y = t[ok], x[ok], y[ok]
    if len(t) < 10:
        return None
    t0, t1 = int(t[0]), int(t[-1])
    note = None
    if box is not None:                                   # the field window
        x0, y0, x1, y1 = box
        inside = (x >= x0 - FIELD_PAD_M) & (x <= x1 + FIELD_PAD_M) & (y >= y0 - FIELD_PAD_M) & (y <= y1 + FIELD_PAD_M)
        if not inside.any():
            return None
        ii = np.flatnonzero(inside)
        t0, t1 = int(t[ii[0]]), int(t[ii[-1]])
        if ii[-1] < len(t) - 1:
            far = float(np.max(np.hypot(x[ii[-1]:] - (x0 + x1) / 2, y[ii[-1]:] - (y0 + y1) / 2)))
            note = (t1, far)
    n_grid = (t1 - t0) // int(DT_S * 1000) + 1
    if max_n is not None and n_grid > max_n:
        return {"too_long": int(n_grid), "span_s": (t1 - t0) / 1000.0}
    tg = np.arange(t0, t1 + 1, int(DT_S * 1000), dtype=np.int64)
    n = len(tg)
    xi, yi = np.interp(tg, t, x), np.interp(tg, t, y)
    j = np.clip(np.searchsorted(t, tg, side="right"), 1, len(t) - 1)
    gap = (t[j] - t[j - 1]) / 1000.0
    in_gap = (gap > float(u.get("gap_s") or GAP_S)) & (tg > t[j - 1]) & (tg < t[j])   # 1 Hz formats: GAP_1HZ_S
    flags = np.zeros(n, np.int64)
    # each logging gap on its own (0.4.8): the grid samples of one gap share the fix after it (j); two gaps with a lone
    # fix between them that falls between two grid samples are never one run (a short stop held, then a night hidden)
    gid = np.where(in_gap, j, -1)
    seg = np.cumsum(np.r_[0, np.diff(gid) != 0])                      # segments between gaps (gaps are own segments)
    # gaps: held, estimated or hidden
    for a, b in _gap_runs(gid):
        k0, k1 = j[a] - 1, j[a]                                       # the fixes at the ends of the gap
        d = math.hypot(x[k1] - x[k0], y[k1] - y[k0])
        g = (t[k1] - t[k0]) / 1000.0
        if d <= HOLD_M and g <= HOLD_MAX_S:
            xi[a:b], yi[a:b] = x[k0], y[k0]
            flags[a:b] |= F_NOLOG | F_STOP
        elif d > HOLD_M and g <= EST_MAX_S:
            flags[a:b] |= F_EST
        else:
            xi[a:b], yi[a:b] = x[k0], y[k0]
            flags[a:b] |= F_HIDE | F_NOLOG
    sig = SMOOTH_S / DT_S
    xs, ys = _gauss(xi, sig, seg), _gauss(yi, sig, seg)
    # estimated gaps: a cubic Hermite between the ends, with the speeds there (each gap on its own)
    for a, b in _gap_runs(np.where((flags & F_EST) != 0, gid, -1)):
        pa, pb = max(a - 1, 0), min(b, n - 1)
        va = (np.array([xs[pa] - xs[max(pa - 5, 0)], ys[pa] - ys[max(pa - 5, 0)]]) / (5 * DT_S))
        vb = (np.array([xs[min(pb + 5, n - 1)] - xs[pb], ys[min(pb + 5, n - 1)] - ys[pb]]) / (5 * DT_S))
        T = (pb - pa) * DT_S
        s = (np.arange(a, b) - pa) / max(pb - pa, 1)
        h00, h10, h01, h11 = 2 * s ** 3 - 3 * s ** 2 + 1, s ** 3 - 2 * s ** 2 + s, -2 * s ** 3 + 3 * s ** 2, s ** 3 - s ** 2
        xs[a:b] = h00 * xs[pa] + h10 * T * va[0] + h01 * xs[pb] + h11 * T * vb[0]
        ys[a:b] = h00 * ys[pa] + h10 * T * va[1] + h01 * ys[pb] + h11 * T * vb[1]
    vx, vy = np.gradient(xs, DT_S), np.gradient(ys, DT_S)
    sp = _gauss(np.hypot(vx, vy), sig, seg)
    # stops, with hysteresis; short stops dropped; still where the fixes stay close
    stop = np.zeros(n, bool)
    st = sp[0] < STOP_V
    for i in range(n):
        if st and sp[i] > MOVE_V:
            st = False
        elif not st and sp[i] < STOP_V:
            st = True
        stop[i] = st
    stop |= (flags & F_STOP) != 0
    for a, b in _runs(stop):
        if (b - a) * DT_S < MIN_STOP_S and not (flags[a:b] & F_NOLOG).any():
            stop[a:b] = False
    still = np.zeros(n, bool)
    for a, b in _runs(stop):
        mx, my = float(np.median(xi[a:b])), float(np.median(yi[a:b]))
        if np.max(np.hypot(xi[a:b] - mx, yi[a:b] - my)) <= STOP_HOLD_M or (flags[a:b] & F_NOLOG).all():
            xs[a:b], ys[a:b] = mx, my
            still[a:b] = True
    flags[stop] |= F_STOP
    return {"t": tg, "x": xs, "y": ys, "sp": sp, "flags": flags, "still": still, "seg": seg, "note": note,
            "raw": (t, x, y)}


def _hold_fill(h, ok):
    """Angles (unwrapped radians) with NaN / not ok filled by the last good value (then the first, backwards)."""
    h = np.array(h, float)
    good = ok & np.isfinite(h)
    if not good.any():
        return np.zeros(len(h))
    idx = np.where(good, np.arange(len(h)), -1)
    idx = np.maximum.accumulate(idx)
    first = np.flatnonzero(good)[0]
    idx[idx < 0] = first
    return h[idx]


def _combine_motion(u: dict, tr: dict, lat0: float, lon0: float) -> dict:
    t, xs, ys, flags, sp = tr["t"], tr["x"], tr["y"], tr["flags"], tr["sp"]
    n = len(t)
    stop = (flags & F_STOP) != 0
    # the display's body heading from the logged cutter bar
    hb = np.full(n, np.nan)
    en = u["ends"]
    bar_c = None
    if en is not None and len(en):
        te = en.t_ms.to_numpy(np.int64)
        x1, y1 = J._local_xy(en.lat1.to_numpy(float), en.lon1.to_numpy(float), lat0, lon0)
        x2, y2 = J._local_xy(en.lat2.to_numpy(float), en.lon2.to_numpy(float), lat0, lon0)
        x1, y1, x2, y2 = (np.asarray(v, float) for v in (x1, y1, x2, y2))
        okb = np.isfinite(x1 + x2 + y1 + y2) & (np.hypot(x2 - x1, y2 - y1) > 1.0) & \
            (np.hypot((x1 + x2) / 2 - np.median(x1), (y1 + y2) / 2 - np.median(y1)) < OUTLIER_KM * 1000)
        te, x1, y1, x2, y2 = te[okb], x1[okb], y1[okb], x2[okb], y2[okb]
        if len(te) > 10:
            bx, by = x2 - x1, y2 - y1
            L = np.hypot(bx, by)
            ux, uy = -by / L, bx / L                       # the bar turned +90 deg: the direction the machine faces
            ang = np.unwrap(np.arctan2(ux, uy))              # compass radians
            hb = np.interp(t, te, ang)
            k = np.clip(np.searchsorted(te, t), 1, len(te) - 1)
            near = np.minimum(np.abs(te[k] - t), np.abs(te[k - 1] - t)) <= BAR_TOL_S * 1000
            hb[~near] = np.nan
            bar_c = (te, (x1 + x2) / 2, (y1 + y2) / 2)
    hd = u.get("heading")
    if bar_c is None and hd is not None and len(hd[0]) > 1:
        # the display's own logged heading (a .cn1 card, a GreenStar 3 card: no cutter bar is logged) where a record
        # is within BAR_TOL_S
        th, vh = np.asarray(hd[0], np.int64), np.asarray(hd[1], float)
        okh = np.isfinite(vh)
        th, vh = th[okh], vh[okh]
        if len(th) > 1:
            ang = np.unwrap(np.radians(vh))
            hb = np.interp(t, th, ang)
            k = np.clip(np.searchsorted(th, t), 1, len(th) - 1)
            near = np.minimum(np.abs(th[k] - t), np.abs(th[k - 1] - t)) <= BAR_TOL_S * 1000
            hb[~near] = np.nan
    gx = u["gnss_x"]
    # the body heading from the bar; where no bar sample is near, the travel direction of the antenna (forward
    # assumed); held while stopped; then unwrapped and smoothed
    vx, vy = np.gradient(xs, DT_S), np.gradient(ys, DT_S)
    htrav = np.arctan2(vx, vy)
    h = (hb + np.pi) % (2 * np.pi) - np.pi                 # NaN stays NaN
    moving_nobar = ~np.isfinite(h) & ~stop & (sp > MOVE_V)
    h[moving_nobar] = htrav[moving_nobar]
    n_trav = int(moving_nobar.sum())
    h = np.unwrap(_hold_fill(h, ~stop & np.isfinite(h)))
    h = _gauss(h, SMOOTH_S / DT_S, tr["seg"])
    for a, b in _runs(stop):                               # still: the heading of the stop's first sample
        h[a:b] = h[a]
    ux, uy = np.sin(h), np.cos(h)
    fx, fy = xs - gx * ux, ys - gx * uy                    # the front axle (the file's reference point)
    fvx, fvy = np.gradient(fx, DT_S), np.gradient(fy, DT_S)
    along = fvx * ux + fvy * uy
    rev = (along < -REV_V) & ~stop
    for a, b in _runs(rev):
        if (b - a) * DT_S < MIN_REV_S:
            rev[a:b] = False
    flags = flags.copy()
    flags[rev] |= F_REV
    rec = _any_section_on(u["cws"], t) & ((flags & (F_NOLOG | F_EST | F_HIDE)) == 0)   # nothing is known in a gap
    flags[rec] |= F_REC
    S = u["samples"]
    aug = None
    if (DDI_AUGER, "unitless") in S:
        ta, va = S[(DDI_AUGER, "unitless")]
        aug = (_step(ta, va, t, hold_ms=3000) == 1) & ((flags & (F_NOLOG | F_EST | F_HIDE)) == 0)
        flags[aug] |= F_AUGER
    # the header: its distance ahead of the front axle as logged (while harvesting)
    hdr = u["header_x"]
    if bar_c is not None:
        te, cx, cy = bar_c
        k = np.clip(np.searchsorted(t, te), 0, n - 1)
        use = rec[k] & ~stop[k]
        if use.sum() > 50:
            d = (cx - fx[k]) * ux[k] + (cy - fy[k]) * uy[k]
            hdr = float(np.median(d[use]))
    if not np.isfinite(hdr):
        hdr = HEADER_DEFAULT_M
    # 'stop' for the numbers: a logging gap is held still in the drawing but it is no record, not a stop
    return {"h": h, "fx": fx, "fy": fy, "ux": ux, "uy": uy, "flags": flags, "rec": rec, "auger": aug,
            "stop": stop & ((flags & F_NOLOG) == 0), "sp": np.hypot(fvx, fvy), "header_m": hdr,
            "heading_from_travel_s": n_trav * DT_S}


def cart_geometry(u: dict) -> dict:
    """The tractor-and-cart geometry of one tractor (m, as TRACTOR): the defaults, with the cart length (hitch to axle)
    the display stores in the tractor's file (the implement's x offset, load_units's header_x) when it is in CART_L_M;
    'L_source' says which."""
    G = dict(TRACTOR)
    L = u.get("header_x")
    if L is not None and np.isfinite(L) and CART_L_M[0] <= float(L) <= CART_L_M[1]:
        G["L"], G["L_source"] = float(L), "file"
    else:
        G["L_source"] = "default"
    return G


def _tractor_motion(u: dict, tr: dict, lat0: float, lon0: float) -> dict:
    t, xs, ys, flags, sp = tr["t"], tr["x"], tr["y"], tr["flags"], tr["sp"]
    n = len(t)
    stop = (flags & F_STOP) != 0
    vx, vy = np.gradient(xs, DT_S), np.gradient(ys, DT_S)
    mdir = np.arctan2(vx, vy)
    h = np.zeros(n)
    rev = np.zeros(n, bool)
    cur = None
    first_move = np.flatnonzero(~stop & (sp > MOVE_V))
    cur = mdir[first_move[0]] if len(first_move) else 0.0
    for i in range(n):
        if not stop[i] and sp[i] > MOVE_V * 0.8:
            d = (mdir[i] - cur + math.pi) % (2 * math.pi) - math.pi
            if abs(d) <= math.radians(120):
                cur = mdir[i]
            else:
                rev[i] = True
                cur = mdir[i] + math.pi
                cur = (cur + math.pi) % (2 * math.pi) - math.pi
        h[i] = cur
    for a, b in _runs(rev):
        if (b - a) * DT_S < MIN_REV_S:
            rev[a:b] = False
    h = _gauss(np.unwrap(h), SMOOTH_S / DT_S, tr["seg"])
    for a, b in _runs(stop):
        h[a:b] = h[a]
    flags = flags.copy()
    flags[rev] |= F_REV
    G = cart_geometry(u)
    ux, uy = np.sin(h), np.cos(h)
    jx, jy = xs - G["a"] * ux, ys - G["a"] * uy             # the articulation joint
    rx, ry = np.empty(n), np.empty(n)
    rx[0], ry[0] = jx[0] - G["b"] * ux[0], jy[0] - G["b"] * uy[0]
    for i in range(1, n):                                  # the rear frame trails the joint
        dx, dy = jx[i] - rx[i - 1], jy[i] - ry[i - 1]
        d = math.hypot(dx, dy) or 1.0
        rx[i], ry[i] = jx[i] - G["b"] * dx / d, jy[i] - G["b"] * dy / d
    qx, qy = jx - rx, jy - ry
    q = np.hypot(qx, qy)
    q[q == 0] = 1.0
    rux, ruy = qx / q, qy / q
    hx, hy = rx - G["c"] * rux, ry - G["c"] * ruy           # the drawbar
    cx, cy = np.empty(n), np.empty(n)
    cx[0], cy[0] = hx[0] - G["L"] * rux[0], hy[0] - G["L"] * ruy[0]
    for i in range(1, n):                                  # the cart trails the drawbar
        dx, dy = hx[i] - cx[i - 1], hy[i] - cy[i - 1]
        d = math.hypot(dx, dy) or 1.0
        cx[i], cy[i] = hx[i] - G["L"] * dx / d, hy[i] - G["L"] * dy / d
    hr = np.unwrap(np.arctan2(rux, ruy))
    hc = np.unwrap(np.arctan2(hx - cx, hy - cy))
    # the display's own cart placement (its implement bar centre) against this model
    rms = None
    en = u["ends"]
    if en is not None and len(en) > 50:
        te = en.t_ms.to_numpy(np.int64)
        ex, ey = J._local_xy(((en.lat1 + en.lat2) / 2).to_numpy(float), ((en.lon1 + en.lon2) / 2).to_numpy(float),
                             lat0, lon0)
        ex, ey = np.asarray(ex, float), np.asarray(ey, float)
        k = (te >= t[0]) & (te <= t[-1]) & np.isfinite(ex) & (np.hypot(ex - np.median(ex), ey - np.median(ey)) < 5e4)
        if k.sum() > 50:
            e = np.hypot(np.interp(te[k], t, cx) - ex[k], np.interp(te[k], t, cy) - ey[k])
            rms = {"rms_m": float(np.sqrt(np.mean(e ** 2))), "p95_m": float(np.percentile(e, 95)),
                   "n": int(k.sum())}
    return {"h": h, "hr": hr, "hc": hc, "jx": jx, "jy": jy, "cx": cx, "cy": cy, "flags": flags,
            "stop": stop & ((flags & F_NOLOG) == 0), "sp": sp, "cart_vs_display": rms, "geom": G}


# ------------------------------------------------------------------------------------------------- unloading
def _in_frame(cm: dict, ci, ox, oy, oh):
    """Positions ox, oy (heading oh, compass rad) in the frame of combine cm at grid indices ci: forward, left (m),
    heading difference (deg)."""
    dx, dy = ox - cm["fx"][ci], oy - cm["fy"][ci]
    ux, uy = cm["ux"][ci], cm["uy"][ci]
    fwd = dx * ux + dy * uy
    left = -dx * uy + dy * ux
    dh = np.degrees(np.abs((oh - cm["h"][ci] + np.pi) % (2 * np.pi) - np.pi))
    return fwd, left, dh


def _unloads(cmbs: list, trs: list, tw_lb: dict) -> tuple[list, dict]:
    """The unloadings of every combine (see the module text) and the checks of the detection."""
    def at(tr_, tq):                                       # a tractor's cart at grid times of another machine
        k = np.searchsorted(tr_["t"], tq)
        ok = (k > 0) & (k < len(tr_["t"])) & (tq >= tr_["t"][0]) & (tq <= tr_["t"][-1])
        k = np.clip(k, 0, len(tr_["t"]) - 1)
        return k, ok & ((tr_["m"]["flags"][k] & F_HIDE) == 0)
    # the spout position: the carts beside the combines while their augers ran (a loose box first)
    fw_all, lf_all = [], []
    for c in cmbs:
        if c["m"]["auger"] is None:
            continue
        idx = np.flatnonzero(c["m"]["auger"])
        for tr_ in trs:
            k, ok = at(tr_, c["t"][idx])
            if not ok.any():
                continue
            f, l, dh = _in_frame(c["m"], idx[ok], tr_["m"]["cx"][k[ok]], tr_["m"]["cy"][k[ok]], tr_["m"]["hc"][k[ok]])
            sel = (np.abs(l) > 3) & (np.abs(l) < 20) & (np.abs(f) < 20) & (dh < 60)
            fw_all.append(f[sel])
            lf_all.append(l[sel])
    fw_all = np.concatenate(fw_all) if fw_all else np.zeros(0)
    lf_all = np.concatenate(lf_all) if lf_all else np.zeros(0)
    if len(lf_all) >= 20:
        spout = {"fwd_m": float(np.median(fw_all)), "left_m": float(np.median(lf_all)), "measured": True,
                 "n_samples": int(len(lf_all)), "fwd_iqr": [float(np.percentile(fw_all, 25)),
                                                            float(np.percentile(fw_all, 75))],
                 "left_iqr": [float(np.percentile(lf_all, 25)), float(np.percentile(lf_all, 75))]}
    else:                                                  # no auger channel or no cart: a combine unloads to its left
        spout = {"fwd_m": 0.5, "left_m": 9.5, "measured": False, "n_samples": int(len(lf_all))}
    out, checks = [], {"spout": spout, "position_only": []}
    pos_of = {}
    for c in cmbs:
        m = c["m"]
        t = c["t"]
        n = len(t)
        beside = np.zeros(n, bool)
        who = np.full(n, -1)
        for ti, tr_ in enumerate(trs):
            k, ok = at(tr_, t)
            f, l, dh = _in_frame(m, np.arange(n), tr_["m"]["cx"][k], tr_["m"]["cy"][k], tr_["m"]["hc"][k])
            b = ok & (np.abs(f - spout["fwd_m"]) <= BESIDE_FWD_M) & (np.abs(l - spout["left_m"]) <= BESIDE_LAT_M) & \
                (dh <= BESIDE_DH) & ((m["flags"] & F_HIDE) == 0)
            who[b & ~beside] = ti
            beside |= b
            c.setdefault("rel", {})[ti] = (f, l, dh, ok)
        c["beside"], c["who"] = beside, who
        stop = m["stop"]
        if m["auger"] is not None:
            src = "auger"
            on = m["auger"].copy()
            r = _runs(on)
            for (a0, b0), (a1, b1) in zip(r[:-1], r[1:]):   # join short breaks
                if (a1 - b0) * DT_S <= UNLOAD_MERGE_S:
                    on[b0:a1] = True
            runs = [(a, b) for a, b in _runs(on) if (b - a) * DT_S >= UNLOAD_MIN_S]
        else:
            src = "position"
            bs = beside.copy()
            r = _runs(bs)
            for (a0, b0), (a1, b1) in zip(r[:-1], r[1:]):
                if (a1 - b0) * DT_S <= UNLOAD_MERGE_S:
                    bs[b0:a1] = True
            runs = [(a, b) for a, b in _runs(bs) if (b - a) * DT_S >= BESIDE_MIN_S]
        # the position-only detection, for the check of the auger channel
        bs = beside.copy()
        r = _runs(bs)
        for (a0, b0), (a1, b1) in zip(r[:-1], r[1:]):
            if (a1 - b0) * DT_S <= UNLOAD_MERGE_S:
                bs[b0:a1] = True
        pos_of[c["num"]] = (src, [(a, b) for a, b in _runs(bs) if (b - a) * DT_S >= BESIDE_MIN_S])
        S = c["u"]["samples"]
        tm = S.get((DDI_TANK_G, "g"))
        tp = S.get((DDI_TANK_PCT, "prcnt"))
        twl = tw_lb.get(c["u"]["vin"]) or 60.0
        step_kg = None                                     # the smallest change of the tank's mass the display logs
        if tm is not None and len(tm[0]) > 1:
            k_ = (tm[0] >= t[0]) & (tm[0] <= t[-1])
            d_ = np.abs(np.diff(tm[1][k_])) / 1000.0
            d_ = d_[d_ > 0]
            step_kg = float(d_.min()) if len(d_) else None
        for a, b in runs:
            seg = slice(a, b)
            mv = float(np.mean(~stop[seg]))
            harvesting = float(np.mean(m["rec"][seg]))
            bfrac = float(np.mean(beside[seg]))
            tr_i = int(np.bincount(who[seg][who[seg] >= 0]).argmax()) if (who[seg] >= 0).any() else None
            kind = "go" if mv >= 0.5 else "stopped"
            ev = {"combine": c["num"], "tractor": tr_i, "a": int(a), "b": int(b), "t0_ms": int(t[a]),
                  "t1_ms": int(t[b - 1]), "dur_s": (b - a) * DT_S, "kind": kind, "src": src,
                  "moving_frac": mv, "harvesting_frac": harvesting, "beside_frac": bfrac,
                  "doubts": []}
            if tm is not None and len(tm[0]):
                i0 = np.searchsorted(tm[0], t[a]) - 1
                i1 = np.searchsorted(tm[0], t[b - 1] + 10_000)
                if i0 >= 0 and i1 < len(tm[0]):
                    kg = (tm[1][i0] - tm[1][i1]) / 1000.0
                    ev["tank_kg_before"] = float(tm[1][i0]) / 1000.0
                    ev["tank_kg_after"] = float(tm[1][i1]) / 1000.0
                    ev["unloaded_kg"] = float(kg)
                    ev["unloaded_bu"] = float(kg / (twl * LB_KG))
            if tp is not None and len(tp[0]):
                i0 = np.searchsorted(tp[0], t[a]) - 1
                i1 = np.searchsorted(tp[0], t[b - 1] + 10_000)
                if i0 >= 0 and i1 < len(tp[0]):
                    ev["tank_pct_before"] = float(tp[1][i0])
                    ev["tank_pct_after"] = float(tp[1][i1])
            # waiting: stood still before the cart came beside (stopped unloadings); with no tractor in the logs the
            # cart is not known: only the time it stood before the auger came on
            if stop[a]:
                s0 = a
                while s0 > 0 and stop[s0 - 1]:
                    s0 -= 1
                ev["stood_before_s"] = (a - s0) * DT_S
                if trs:
                    bb = np.flatnonzero(beside[s0:b])
                    came = s0 + int(bb[0]) if len(bb) else a
                    ev["waited_for_cart_s"] = max(0, min(came, a) - s0) * DT_S
            if ev.get("waited_for_cart_s", 0) > 60 and ev.get("tank_pct_before", 100) < 50:
                ev["doubts"].append(f"stood still {duration_text(ev['waited_for_cart_s'])} before the cart came, with "
                                    f"the tank only {ev['tank_pct_before']:.2f} % full: it may have stopped for "
                                    "another reason")
            # the auger ran but the tank's mass did not fall by more than one of its logged steps: no grain moved
            # (the auger run empty, or turned on and off): counted apart, not an unloading
            if src == "auger" and "unloaded_kg" in ev and ev["unloaded_kg"] <= (step_kg or 0.0):
                ev["no_grain"] = True
            if src == "auger" and bfrac < 0.5 and trs:     # no tractor in the logs at all: nothing to say of a cart
                ev["doubts"].append("no logged cart beside it for most of the auger time (a truck, or a cart not in "
                                    "these logs?)")
            if 0.2 < mv < 0.8:
                ev["doubts"].append(f"moving for {100 * mv:.2f} % of the auger time: partly stopped, partly on the go")
            if "unloaded_kg" in ev and ev["unloaded_kg"] < 500:
                ev["doubts"].append(f"the tank's mass fell by only {ev['unloaded_kg']:.2f} kg")
            if src == "position":
                ev["doubts"].append("inferred from position only")
            out.append(ev)
    # the check of the auger channel: the unloadings the positions alone find (a cart beside for BESIDE_MIN_S or
    # more), against those of the channel: found (an unloading of the channel a position run overlaps), missed, and
    # extra (a position run that overlaps no unloading of the channel)
    for c in cmbs:
        src, pos_runs = pos_of[c["num"]]
        if src != "auger":
            continue
        real = [(e["a"], e["b"]) for e in out if e["combine"] == c["num"] and not e.get("no_grain")]
        found = sum(1 for x, y in real if any(a < y and b > x for a, b in pos_runs))
        extra = sum(1 for a, b in pos_runs if not any(a < y and b > x for x, y in real))
        checks["position_only"].append({"combine": c["num"], "n_position": len(pos_runs), "n_detected": len(real),
                                        "found": found, "missed": len(real) - found, "extra": extra,
                                        "matched": found})
    return out, checks


# ------------------------------------------------------------------------------------------------- the payload part
def _rel_s(t_ms, P: dict) -> np.ndarray:
    """UTC ms -> the payload's seconds (the readings' clock, engine/replay.reading_times: UTC shown in this
    computer's clock time, hour by hour), from P['t0']."""
    from engine import replay as R
    secs = np.asarray(t_ms, float) / 1000.0
    if str(P.get("src_fmt") or "") in R.UTC_FORMATS:
        uh, inv = np.unique(np.floor(secs / 3600.0), return_inverse=True)
        off = np.array([R._clock_offset_h(h * 3600.0) for h in uh], float)
        secs = secs + off[inv.reshape(-1)] * 3600.0
    return secs - float(P["t0"])


def _leb128(u) -> bytes:
    """Unsigned LEB128 of a uint64 array."""
    z = np.asarray(u, np.uint64)
    if not len(z):
        return b""
    nb = np.ones(len(z), np.int64)
    for k in range(1, 10):
        nb += (z >= np.uint64(1) << np.uint64(7 * k)).astype(np.int64)
    out = np.zeros(int(nb.sum()), np.uint8)
    pos = np.r_[0, np.cumsum(nb)[:-1]]
    for k in range(int(nb.max())):
        m = nb > k
        byte = ((z[m] >> np.uint64(7 * k)) & np.uint64(0x7F)).astype(np.uint8)
        byte |= np.where(nb[m] > k + 1, 0x80, 0).astype(np.uint8)
        out[pos[m] + k] = byte
    return out.tobytes()


def encode_runs(values) -> str:
    """A motion column for the player: '=v' when constant, else '~' + base64 of the zig-zag LEB128 varints of the
    deltas in which a run of equal values is written once (a delta 0 is followed by the length of its run, unsigned):
    a machine held still, a stop, a logging gap or a night costs a few bytes instead of one a sample (the player's
    decode() reads both; the readings' columns keep engine/replay._varint)."""
    v = np.asarray(values, np.int64)
    if not len(v):
        return ""
    if (v == v[0]).all():
        return f"={int(v[0])}"
    d = np.diff(v, prepend=np.int64(0))
    z = ((d << 1) ^ (d >> 63)).astype(np.uint64)
    zero = d == 0
    starts = np.flatnonzero(zero & ~np.r_[False, zero[:-1]])        # the first zero of each run
    ends = np.flatnonzero(zero & ~np.r_[zero[1:], False]) + 1      # one past its last
    keep = ~zero
    keep[starts] = True                                             # the run's 0 token stays, its length follows it
    toks = z[keep]
    lens = np.zeros(len(toks), np.uint64)
    idx = np.cumsum(keep) - 1                                       # the token index of every kept sample
    lens[idx[starts]] = (ends - starts).astype(np.uint64)
    order = np.zeros(len(toks) + len(starts), np.uint64)
    ins = idx[starts] + np.arange(1, len(starts) + 1)               # where each length goes, after its 0 token
    mask = np.ones(len(order), bool)
    mask[ins] = False
    order[mask] = toks
    order[ins] = lens[idx[starts]]
    return "~" + base64.b64encode(_leb128(order)).decode("ascii")


def decode_runs(s: str, n: int) -> np.ndarray:
    """The values of a motion column (encode_runs; also a plain engine/replay._varint column)."""
    from engine import replay as R
    if not s:
        return np.zeros(n)
    if s[0] == "=":
        return np.full(n, float(s[1:]))
    if s[0] != "~":
        return R.decode_varint(s, n).astype(float)
    b = base64.b64decode(s[1:])
    out, acc, cur, mul, want_len = [], 0, 0, 1, False
    for byte in b:
        cur += (byte & 127) * mul
        if byte & 128:
            mul *= 128
            continue
        if want_len:
            out.extend([acc] * cur)
            want_len = False
        elif cur == 0:
            want_len = True
        else:
            acc += -(cur + 1) // 2 if cur % 2 else cur // 2
            out.append(acc)
        cur, mul = 0, 1
    return np.asarray(out[:n], float)


def _enc(v, scale, P_center=None):
    from engine import replay as R
    return encode_runs(R._q(v, scale, missing=0))


def drawn_samples(flags, step: int = 1) -> tuple[np.ndarray, list]:
    """The grid samples a unit's track is drawn with: every step-th sample of the DT_S grid, without the inside of a
    hidden stretch (F_HIDE, a night) longer than HIDE_CUT_S: its first and last samples stay (hidden), the samples
    between are left out. Returns (the grid indices drawn, the cuts [(position in the drawn samples after which the
    time jumps, number of drawn steps left out)])."""
    flags = np.asarray(flags)
    k = np.arange(0, len(flags), max(1, int(step)))
    hid = (flags[k] & F_HIDE) != 0
    keep = np.ones(len(k), bool)
    cuts = []
    for a, b in _runs(hid):
        if b - a >= 3 and (b - a - 1) * step * DT_S > HIDE_CUT_S:
            keep[a + 1:b - 1] = False
            cuts.append((a, b - a - 2))
    pos = np.cumsum(keep) - 1                                       # the position of every kept sample
    return k[keep], [(int(pos[a]), int(nd)) for a, nd in cuts]


def drawn_times(rec: dict) -> np.ndarray:
    """The time (payload seconds) of every drawn sample of an encoded unit (rec: one of motion_part's 'units'): t0 +
    i x dt, plus the time left out at each of its cuts (the player's tOf)."""
    t = rec["t0"] + np.arange(rec["n"]) * rec["dt"]
    for i, s in rec.get("cuts") or []:
        t[i + 1:] += s
    return t


def _encode_units(cmbs: list, trs: list, P: dict, lat0: float, lon0: float, step: int = 1) -> list:
    """The machines' tracks as the player reads them: every step-th sample of the DT_S grid without the inside of the
    long hidden stretches (drawn_samples; 'cuts': [position, seconds left out after it]), positions 1e-7 deg, headings
    0.1 deg, the flags; the tank's fill of a combine, the frames and the cart geometry of a tractor."""
    out_units = []
    for x in cmbs + trs:
        u, m = x["u"], x["m"]
        k_, cuts = drawn_samples(m["flags"], step)
        rel = _rel_s(x["t"][k_], P)
        if u["kind"] == "combine":
            px, py = m["fx"][k_], m["fy"][k_]
        else:
            px, py = m["jx"][k_], m["jy"][k_]
        la, lo = J._local_ll(px, py, lat0, lon0)
        rec = {"kind": u["kind"], "id": u["vin"], "name": u["vin"][-6:], "model": u["model"],
               "make": u.get("make", "john_deere"),
               "num": x["num"], "t0": float(rel[0]), "n": int(len(rel)), "dt": DT_S * step,
               "cuts": [[i, round(float(rel[i + 1] - rel[i]) - DT_S * step, 6)] for i, _ in cuts],
               "data": {"lon": _enc(np.asarray(lo) - lon0, 1e-7), "lat": _enc(np.asarray(la) - lat0, 1e-7),
                        "h": _enc(np.degrees(m["h"][k_]) % 360.0, 0.1), "f": _enc(m["flags"][k_], 1)}}
        if u["kind"] == "combine":
            rec["header_m"] = float(m["header_m"])
            rec["gnss_m"] = float(u["gnss_x"])
            S = u["samples"]
            tp = S.get((DDI_TANK_PCT, "prcnt"))
            if tp is not None and len(tp[0]):
                k = (tp[0] >= x["t"][0]) & (tp[0] <= x["t"][-1])
                rec["tank"] = {"n": int(k.sum()), "t": _enc(_rel_s(tp[0][k], P) - rec["t0"], 0.1),
                               "v": _enc(tp[1][k], TANK_PCT_Q), "q": TANK_PCT_Q}
        else:
            rec["data"]["hr"] = _enc(np.degrees(m["hr"][k_]) % 360.0, 0.1)
            rec["data"]["hc"] = _enc(np.degrees(m["hc"][k_]) % 360.0, 0.1)
            rec["implement"] = "grain cart" if u["implements"] else ""     # the name typed on the display is left out
            rec["cart_vs_display"] = m["cart_vs_display"]
            rec["geom"] = {k: (float(v) if k != "L_source" else v) for k, v in m["geom"].items()}
        out_units.append(rec)
    return out_units


def _encoded_bytes(out_units: list) -> int:
    """The characters of the encoded tracks (what they add to the replay file)."""
    n = 0
    for r in out_units:
        n += sum(len(v) for v in r["data"].values())
        if r.get("tank"):
            n += len(r["tank"]["t"]) + len(r["tank"]["v"])
    return n


def motion_part(root: str, P: dict, field: str | None = None, log=print, season: int | None = None,
                units: list | None = None, max_bytes: int | None = None) -> dict | None:
    """The motion of every machine of the payload's field from the raw .jdl logs under root (None when there are
    none). P: the payload of the readings (engine/replay.replay_payload), for its centre, clock and combines. field /
    season: the display's field name and the harvest year (scope_of_units gives them from the units decoded; None:
    the field of the most files of the latest season). units: load_units's result, already read (the app keeps it in
    its cache), or load_units_for's of another raw format (a .cn1 or GreenStar 3 card: 'source' says which, and the
    result's 'source' carries that format's words for the player). max_bytes: the encoded tracks above this (MOTION_MAX_BYTES), or more than MOTION_MAX_SAMPLES
    drawn samples of all the machines (the nights left out: drawn_samples), are drawn every 2nd, 4th ... sample
    (MAX_STEP at most; still above, a note says so); the numbers stay those of the full grid."""
    max_bytes = MOTION_MAX_BYTES if max_bytes is None else int(max_bytes)
    units = load_units(root, field=field, season=season, log=log) if units is None else units
    if not units:
        return None
    lon0, lat0 = P["center"]
    bb = P.get("bbox")
    box = None
    if bb:
        bx0, by0 = J._local_xy(np.array([bb[1]]), np.array([bb[0]]), lat0, lon0)
        bx1, by1 = J._local_xy(np.array([bb[3]]), np.array([bb[2]]), lat0, lon0)
        box = (float(bx0[0]), float(by0[0]), float(bx1[0]), float(by1[0]))
    by_id = {str(c["id"]): c for c in P.get("combines") or []}
    cmbs, trs, notes = [], [], list(getattr(units, "left_out", None) or [])
    grid_left = MOTION_MAX_GRID
    # the combines of the readings first: a long log of another machine never takes their place in the grid's limit
    for u in sorted(units, key=lambda u_: (u_["kind"] != "combine" or by_id.get(u_["vin"]) is None)):
        tr = _track(u, lat0, lon0, box, max_n=grid_left)
        if tr is None:
            notes.append(f"{_who(u)}: no position in the field")
            continue
        if "too_long" in tr:
            notes.append(f"{_who(u)}: its logs in the field span {duration_text(tr['span_s'])} from its first to its "
                         f"last position, more than the motion can hold ({MOTION_MAX_GRID:,} positions on the "
                         f"{DT_S:.2f} s grid for all the machines, about {MOTION_MAX_GRID * DT_S / 86400:.2f} days): "
                         "left out")
            log(f"motion: {notes[-1]}")
            continue
        grid_left -= len(tr["t"])
        if tr["note"]:
            t_left, far = tr["note"]
            hh = (float(_rel_s([t_left], P)[0]) + float(P["t0"])) % 86400.0
            notes.append(f"{_who(u)} left the field at {int(hh // 3600):02d}:{int(hh % 3600 // 60):02d} "
                         f"and drove on ({far / 1000:.2f} km away at most): not shown")
        if u["kind"] == "combine":
            pc = by_id.get(u["vin"])
            if pc is None:
                notes.append(f"{_who(u)}: a combine with no readings in this file, left out")
                continue
            cmbs.append({"u": u, "t": tr["t"], "tr": tr, "m": _combine_motion(u, tr, lat0, lon0), "num": pc["num"]})
        else:
            trs.append({"u": u, "tr": tr})
    # a tractor is taken as the grain cart only when it was in the field while a combine was (a seeding or spraying
    # log of the same field and year is left out)
    kept = []
    for x in trs:
        t_ = x["tr"]["t"]
        if any(t_[0] <= c["t"][-1] and t_[-1] >= c["t"][0] for c in cmbs):
            u, tr = x["u"], x["tr"]
            kept.append({"u": u, "t": tr["t"], "tr": tr, "m": _tractor_motion(u, tr, lat0, lon0), "num": len(kept) + 1})
        else:
            u = x["u"]
            notes.append(f"{u['model'] or 'tractor'} {u['vin'][-6:]}: a tractor in this field at another time than the "
                         "combines (not taken as a grain cart), left out")
    trs = kept
    if not cmbs:                                          # no combine of the readings in these logs: no motion
        log("motion: no combine of this file in the logs (" + "; ".join(notes) + ")" if notes else
            "motion: no combine of this file in the logs")
        return None
    tw = {}
    for c in cmbs:
        s = c["u"]["samples"].get((DDI_TW, "lb1bu-1"))
        tw[c["u"]["vin"]] = float(np.median(s[1])) if s is not None and len(s[1]) else None
    unloads_all, checks = _unloads(cmbs, trs, tw)
    # the replay starts at the first reading of the file (the payload's time 0): what the logs hold before it cannot
    # be played, so it is not counted either (0.4.8): the time budgets count from there, and an unloading that ended
    # before it is left out
    for x in cmbs + trs:
        x["play"] = _rel_s(x["t"], P) >= 0.0
    unloads_all = [e for e in unloads_all if float(_rel_s([e["t1_ms"]], P)[0]) >= 0.0]
    unloads = [e for e in unloads_all if not e.get("no_grain")]          # the auger on with no grain moved: apart
    empty = [e for e in unloads_all if e.get("no_grain")]
    # ---- the encoded tracks: on the DT_S grid, or every k-th sample of it when they would pass max_bytes (a long day,
    # many machines: the player then interpolates over k x DT_S; the numbers below are always of the full grid)
    t_min = min([float(_rel_s([x["t"][0]], P)[0]) for x in cmbs + trs] + [0.0])
    if t_min < -1.0:
        notes.append(f"the logs start {duration_text(-t_min)} before the first reading of the file: the replay starts "
                     "at the first reading, so that time is neither played nor counted")
    step = 1
    while True:
        out_units = _encode_units(cmbs, trs, P, lat0, lon0, step)
        size = _encoded_bytes(out_units)
        n_drawn = sum(int(r["n"]) for r in out_units)
        fits = size <= max_bytes and n_drawn <= MOTION_MAX_SAMPLES
        if fits or step >= MAX_STEP:
            break
        step *= 2
    if step > 1:
        notes.append(f"the motion is drawn every {step * DT_S:.2f} s (the logs have a position every {DT_S:.2f} s): "
                     f"the replay file stays light enough for a phone")
    if not fits:
        notes.append(f"even drawn every {step * DT_S:.2f} s the motion is {size / 1e6:.2f} MB in {n_drawn:,} samples "
                     f"(the limits: {max_bytes / 1e6:.2f} MB, {MOTION_MAX_SAMPLES:,} samples): the replay file may be "
                     "slow on a phone")
        log(f"motion: {notes[-1]}")
    # ---- time budgets
    budgets = []
    for c in cmbs:
        f = c["m"]["flags"]
        shown = ((f & F_HIDE) == 0) & c["play"]            # the four parts of its time in the field add up to it
        gapd = shown & ((f & (F_NOLOG | F_EST)) != 0)
        logd = shown & ~gapd
        tot = float(shown.sum() * DT_S)
        harvest = float((logd & ((f & F_REC) != 0)).sum() * DT_S)
        up_move = float((logd & ((f & F_REC) == 0) & ((f & F_STOP) == 0)).sum() * DT_S)
        stopped = float((logd & ((f & F_REC) == 0) & ((f & F_STOP) != 0)).sum() * DT_S)
        nolog = float(gapd.sum() * DT_S)
        rev = float((((f & F_REV) != 0) & c["play"]).sum() * DT_S)
        ev = [e for e in unloads if e["combine"] == c["num"]]
        # the grain of the unloadings with the tank's mass before and after only: none (no such channel), None,
        # never 0 (0.4.8: the player then shows a dash, not '0.00 bu')
        wd = [e for e in ev if "unloaded_kg" in e]
        # unloadings known: from the combine's auger channel, or (inferred) from a cart of these logs beside it
        known = c["m"]["auger"] is not None or bool(trs)
        budgets.append({"combine": c["num"], "id": c["u"]["vin"], "day_s": tot, "harvesting_s": harvest,
                        "unloads_known": known,
                        "auger_no_grain": sum(1 for e in empty if e["combine"] == c["num"]),
                        "tw_lb": tw.get(c["u"]["vin"]) or 60.0, "tw_assumed": not tw.get(c["u"]["vin"]),
                        "header_up_moving_s": up_move, "stopped_s": stopped,
                        "no_log_s": nolog, "reversing_s": rev,
                        "from": max(0.0, float(_rel_s([c["t"][0]], P)[0])), "to": float(_rel_s([c["t"][-1]], P)[0]),
                        "unloads": len(ev), "on_the_go": sum(e["kind"] == "go" for e in ev),
                        "stopped_unloads": sum(e["kind"] == "stopped" for e in ev),
                        "unloading_s": float(sum(e["dur_s"] for e in ev)),
                        "stopped_unloading_s": float(sum(
                            (c["m"]["stop"][e["a"]:e["b"]]).sum() * DT_S for e in ev)),
                        **({"waited_for_cart_s": float(sum(e.get("waited_for_cart_s", 0) for e in ev))} if trs else {}),
                        "unloads_with_mass": len(wd),
                        "unloaded_kg": float(sum(e["unloaded_kg"] for e in wd)) if wd else None,
                        "unloaded_bu": float(sum(e["unloaded_bu"] for e in wd)) if wd else None,
                        "stopped_full_no_cart_s": _full_no_cart(c)})
    # ---- the grain each combine harvested (its flow channel) against what it unloaded: the plausibility check
    for bgt, c in zip(budgets, cmbs):
        fl = c["u"]["samples"].get((DDI_FLOW, "mg1sec-1"))
        if fl is not None and len(fl[0]):
            tt, vv = fl
            k = (tt >= c["t"][0]) & (tt <= c["t"][-1])
            dt = np.diff(tt[k], append=tt[k][-1] + 1000) / 1000.0 if k.any() else np.zeros(0)
            dt = np.where(dt > 3, 1.0, dt)
            kg = float(np.sum(vv[k] * 1e-6 * dt))
            twl = tw.get(c["u"]["vin"]) or 60.0
            bgt["flow_kg"] = kg
            bgt["flow_bu_wet"] = kg / (twl * LB_KG)
        tm = c["u"]["samples"].get((DDI_TANK_G, "g"))
        if tm is not None and len(tm[0]):
            k = (tm[0] >= c["t"][0]) & (tm[0] <= c["t"][-1])
            if k.any():
                bgt["tank_kg_start"] = float(tm[1][k][0]) / 1000.0
                bgt["tank_kg_end"] = float(tm[1][k][-1]) / 1000.0
                bgt["tank_kg_max"] = float(tm[1][k].max()) / 1000.0
                steps = np.abs(np.diff(tm[1][k])) / 1000.0
                steps = steps[steps > 0]
                if len(steps):                             # the smallest change of the tank's mass the display logs
                    bgt["tank_kg_step"] = float(steps.min())
        tp = c["u"]["samples"].get((DDI_TANK_PCT, "prcnt"))
        if tp is not None and len(tp[0]) and tm is not None and len(tm[0]):
            pi = np.interp(tm[0], tp[0], tp[1])
            okk = pi > 5
            if okk.sum() > 20:
                bgt["tank_kg_per_pct"] = float(np.median(tm[1][okk] / 1000.0 / pi[okk]))
    tr_budgets = []
    for x in trs:
        f = x["m"]["flags"]
        shown = ((f & F_HIDE) == 0) & x["play"]
        beside_any = np.zeros(len(x["t"]), bool)
        for c in cmbs:
            k = np.clip(np.searchsorted(c["t"], x["t"]), 0, len(c["t"]) - 1)
            okc = (x["t"] >= c["t"][0]) & (x["t"] <= c["t"][-1])
            beside_any |= okc & c["beside"][k] & (c["who"][k] == x["num"] - 1)
        gapd = shown & ((f & (F_NOLOG | F_EST)) != 0)     # no record: neither moving nor stopped (as the combines)
        logd = shown & ~gapd
        tr_budgets.append({"tractor": x["num"], "id": x["u"]["vin"], "day_s": float(shown.sum() * DT_S),
                           "moving_s": float((logd & ((f & F_STOP) == 0)).sum() * DT_S),
                           "stopped_s": float((logd & ((f & F_STOP) != 0)).sum() * DT_S),
                           "no_log_s": float(gapd.sum() * DT_S),
                           "beside_combine_s": float((beside_any & x["play"]).sum() * DT_S),
                           "unloads_served": sum(1 for e in unloads if e["tractor"] == x["num"] - 1)})
    no_grain_out = [{"combine": e["combine"], "t0": float(_rel_s([e["t0_ms"]], P)[0]),
                     "t1": float(_rel_s([e["t1_ms"]], P)[0]), "dur_s": e["dur_s"], "kind": e["kind"],
                     **{k: e[k] for k in ("tank_kg_before", "tank_kg_after", "unloaded_kg", "tank_pct_before",
                                          "tank_pct_after") if k in e}} for e in empty]
    ev_out = []
    for e in unloads:
        c = next(cc for cc in cmbs if cc["num"] == e["combine"])
        d = {k: v for k, v in e.items() if k not in ("a", "b")}
        d["t0"] = float(_rel_s([e["t0_ms"]], P)[0])
        d["t1"] = float(_rel_s([e["t1_ms"]], P)[0])
        d["tractor"] = None if e["tractor"] is None else trs[e["tractor"]]["num"]
        if e["tractor"] is not None:
            f, l, dh, ok = c["rel"][e["tractor"]]
            seg = slice(e["a"], e["b"])
            sel = c["beside"][seg]
            if sel.any():
                d["cart_fwd_m"] = float(np.median(f[seg][sel]))
                d["cart_left_m"] = float(np.median(l[seg][sel]))
        ev_out.append(d)
    field = {"unloads": len(ev_out), "on_the_go": sum(e["kind"] == "go" for e in ev_out),
             "stopped": sum(e["kind"] == "stopped" for e in ev_out),
             "stopped_unloading_s": float(sum(b["stopped_unloading_s"] for b in budgets)),
             **({"waited_for_cart_s": float(sum(b["waited_for_cart_s"] for b in budgets))} if trs else {}),
             "unloads_with_mass": int(sum(b["unloads_with_mass"] for b in budgets)),
             "unloaded_kg": (float(sum(b["unloaded_kg"] for b in budgets if b["unloaded_kg"] is not None))
                             if any(b["unloaded_kg"] is not None for b in budgets) else None),
             "unloaded_bu": (float(sum(b["unloaded_bu"] for b in budgets if b["unloaded_bu"] is not None))
                             if any(b["unloaded_bu"] is not None for b in budgets) else None),
             "doubtful": sum(1 for e in ev_out if e["doubts"]), "auger_no_grain": len(no_grain_out),
             "known": any(b["unloads_known"] for b in budgets)}
    has_aug = any(c["m"]["auger"] is not None for c in cmbs)
    t_end = max([float(_rel_s([x["t"][-1]], P)[0]) for x in cmbs + trs] + [float(P.get("t_end") or 0)])
    # when some machine moves or unloads (seconds of the payload): the replay skips only the times when none does
    active = []
    for x in cmbs + trs:
        f = x["m"]["flags"]
        busy = (((f & F_STOP) == 0) | ((f & F_AUGER) != 0) | ((f & F_REC) != 0)) & ((f & F_HIDE) == 0)
        rel = _rel_s(x["t"], P)
        for a, b in _runs(busy):
            active.append([float(rel[a]), float(rel[b - 1]) + DT_S])
    srcs = sorted({str(x["u"].get("source") or FMT_JDL) for x in cmbs + trs})
    src = dict(SOURCES.get(srcs[0], SOURCES[FMT_JDL])) if len(srcs) == 1 else dict(SOURCES[FMT_JDL])
    gap_s = max(float(x["u"].get("gap_s") or GAP_S) for x in cmbs + trs)
    return {
        "active": sorted(active), "source": src,
        "v": FORMAT_VERSION, "dt": DT_S, "draw_step": step, "units": out_units, "unloads": ev_out, "budgets": budgets,
        "auger_no_grain": no_grain_out,
        "tractor_budgets": tr_budgets, "field": field, "checks": checks, "notes": notes, "t_start": t_min,
        "t_end": t_end,
        "geometry": {"tractor": dict(TRACTOR), "spout": checks["spout"]},     # each tractor's own: its unit's 'geom'
        "draw_limits": {"max_bytes": max_bytes, "max_samples": MOTION_MAX_SAMPLES, "max_step": MAX_STEP,
                        "hide_cut_s": HIDE_CUT_S, "bytes": size, "samples": n_drawn, "fits": bool(fits)},
        "auger_source": ("the channel ISO DDI 2506 of the combines' own logs, on or off once a second. The channel's "
                         "name is not in the file: it was identified by its behaviour (it is on exactly while the "
                         "tank's mass drops and a grain cart is beside the combine)"
                         if has_aug else "the times a grain cart was beside a combine for "
                                         f"{BESIDE_MIN_S:.2f} s or more (inferred from position: no unloading channel "
                                         "in these logs)" if trs else
                         "not known: these logs have no unloading channel and no tractor with a grain cart"),
        "auger_kind": ("measured; the channel (ISO DDI 2506) is identified by its behaviour, not by a name in the "
                       "file" if has_aug else "inferred from position" if trs else "not known"),
        "constants": {"dt_s": DT_S, "smooth_s": SMOOTH_S, "stop_v": STOP_V, "move_v": MOVE_V, "min_stop_s": MIN_STOP_S,
                      "stop_hold_m": STOP_HOLD_M, "rev_v": REV_V, "min_rev_s": MIN_REV_S, "gap_s": gap_s,
                      "hold_m": HOLD_M, "hold_max_s": HOLD_MAX_S, "est_max_s": EST_MAX_S, "field_pad_m": FIELD_PAD_M,
                      "unload_min_s": UNLOAD_MIN_S, "unload_merge_s": UNLOAD_MERGE_S, "beside_fwd_m": BESIDE_FWD_M,
                      "beside_lat_m": BESIDE_LAT_M, "beside_dh": BESIDE_DH, "beside_min_s": BESIDE_MIN_S,
                      "tank_full_pct": TANK_FULL_PCT},
    }


def _full_no_cart(c: dict) -> float:
    """Seconds the combine stood still, header up, not unloading, with its tank at least TANK_FULL_PCT full and no
    cart beside (a context number: it may wait for the cart, or stop for another reason)."""
    tp = c["u"]["samples"].get((DDI_TANK_PCT, "prcnt"))
    if tp is None or not len(tp[0]):
        return 0.0
    pct = _step(tp[0], tp[1], c["t"])
    f = c["m"]["flags"]
    m = ((f & F_STOP) != 0) & ((f & F_REC) == 0) & ((f & F_AUGER) == 0) & ((f & (F_HIDE | F_NOLOG)) == 0) & \
        ~c["beside"] & (pct >= TANK_FULL_PCT) & c.get("play", True)
    return float(m.sum() * DT_S)
