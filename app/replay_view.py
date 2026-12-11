# -*- coding: utf-8 -*-
"""OCED: the harvest replay in the app ('Play the harvest'), beside the maps of step 2 (the readings as imported) and
of step 4 (the cleaning result, kept and removed), and in step 5 (Plots: the cleaning with the plots). The player is engine/replay.py's HTML, embedded with st.iframe
(Streamlit 1.61: an HTML string becomes a same-origin srcdoc frame that runs its script, with the frame policy that
allows full screen; st.components.v1.html is deprecated, st.html runs no script in a frame of its own), and the same
replay is offered as a file to open in a browser tab.

    import replay_view
    replay_view.section(shp, key, kind="import", outline=rings, raw_root=folder, field=tag)       # step 2
    replay_view.section(flagged_shp, key, kind="clean", outline=rings, steps=names, field=tag)    # step 4
    replay_view.section(flagged_shp, key, kind="clean", small_area=sa, field=tag)                 # step 5

It reads the files only: nothing of the import or of the cleaning changes. The payload is built when the section is
opened (never on a rerun with it closed) and kept in Streamlit's cache (file, its modification time, the boundary,
the steps, the makes and the management zone map).

Management zone map (optional, engine/zones.py): a polygon file the user made elsewhere (OCED never builds zones).
0.4.3: it is given in step 1 only (Files, Management zone map: the work's, field_zone) and every replay shows it; the
replay has no upload of its own. A file of a work saved by an earlier version that has a zone map of its own (an
upload kept in the work folder, zones/<tag>/, and the choice, file and class column, in zones/<tag>/zone_map.json)
still shows it, with its column and Remove. With it, the player shows the zones and the yield inside each one, and
zone_yield.csv can be downloaded.

Edits by hand (step 4, the replay of a cleaning, when the caller gives on_edits): the player is mounted through a
two-way component (st.components.v2, inline JavaScript, no build step: it holds the same self-contained player in an
iframe of its own and passes on the marks the player posts with 'Reprocess with these edits'). The marks (combine
number, reading index of the payload) become the engine's reading keys here (engine.replay.edit_keys, which refuses a
reading cut by the import range, the clip or the swath step and marks made on another version of the cleaning), and
on_edits(keys) writes the edits file and cleans again (app/oced.py). The replay file to download stays read-only:
it shows the readings removed and kept by hand.

The replay of the imported readings (step 2, 0.3.7) has an edit mode too when the caller gives edits (the file's
edits file, {} for none yet) and on_edits: a click removes any reading or puts back one removed by hand, 'Apply these
edits' sends them (engine.replay.edit_keys stage 'import'), and on_edits merges them into the same edits file as step
4's (one list of edits by hand per file); nothing is cleaned there.

The work's own zone map (0.3.7, the field files of step 1): field_zone, used by every file without one of its own
('From step 1 (zone map)'); a file's own of an earlier version wins until it is removed. A small area (the
plots, small_area: engine.clean.small_area.replay_part) is drawn on the replay of the cleaning: in step 4's and
in the replay of step 5 (Plots), a player of its own without Edit points.

The machines' motion (0.4.2, engine/replay_motion.py): when the raw data of the work's file is John Deere Gen4 / G5
display logs (.jdl, a folder or a zip, one zip per machine included), the player also draws every logged position of
the machines, the header up or down, the tractor with its grain cart and the unloadings, in the app and in the replay
file. motion_from gives (format, raw folder, unit ids) of the file; motion_source picks the .jdl logs only and the
field and season of the units decoded. The logs are read once per folder and content (cache_resource, keyed by a
signature of the .jdl files), the payload with its motion is cached as before. The readings played stay those of the
file shown (the imported readings, or the cleaning's): the motion is a layer of the view, and nothing of the import or
the cleaning reads it. Any other format, or logs that cannot be read: the replay of 0.4.1, without a message.
0.4.6: a Case IH / New Holland card (.cn1) and a John Deere GreenStar 3 card give the combines' motion too (every
record, the header up included, read aside by the format's reader: engine/replay_motion.load_units_for); a file
with no position between its readings (any other format, a point export) has its turns between two passes drawn
as estimated (dashed, the combine faint; engine/replay.estimated_turns), and the caption says so."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile

import streamlit as st

from engine import replay as rp
from engine import zones as zn

HEIGHT = 660                       # the player's height on the page (px); its taller / shorter switch resizes it
MAKE_CHOICES = [k for k in rp.MAKES]
ZONE_TYPES = ["zip", "geojson", "json", "kml", "kmz", "gpkg", "shp", "shx", "dbf", "prj", "cpg"]
ZONE_EXTS = (".shp", ".zip", ".geojson", ".json", ".gpkg", ".kml", ".kmz")
ZONE_STATE = "replay_zone_maps"    # session state: {work folder|tag: {path, name, column, fingerprint, stamp}}


def _mtime(p: str) -> float:
    try:
        return os.path.getmtime(p)
    except OSError:
        return 0.0


@st.cache_data(max_entries=8, show_spinner=False)
def _hints(root: str, stamp: float) -> dict:
    """The make of each combine as the raw data tells it (engine.replay.make_hints), once per input folder."""
    try:
        return rp.make_hints(root)
    except Exception:                                    # noqa: BLE001 - a raw folder that cannot be read: no hint
        return {}


def _record(record) -> dict | None:
    """The cleaning record (its JSON) of a flagged file: record = (path, stamp) or None."""
    if not record or not record[0] or not os.path.isfile(record[0]):
        return None
    try:
        with open(record[0], encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


# ------------------------------------------------------------------------------------------------ the machines' motion
JDL_FORMAT = "jd_jdl"              # engine/formats/jd_jdl.FORMAT_ID (0.4.2)
CN1_FORMAT = "cnh_cn1"             # engine/formats/cnh_cn1.FORMAT_ID (0.4.6)
GS3_FORMAT = "jd_gs3_rcd"          # engine/formats/jd_gs3_rcd.FORMAT_ID (0.4.6)
MOTION_FORMATS = (JDL_FORMAT, CN1_FORMAT, GS3_FORMAT)   # the raw formats whose machines' motion is read
LOG_EXTS = {CN1_FORMAT: (".tlo", ".tlh", ".tso", ".tsh"), GS3_FORMAT: (".fdl", ".fdd")}   # the files a motion reads


def logs_signature(root: str, fmt: str = JDL_FORMAT) -> tuple:
    """(number, total size, newest modification time) of the log files of a raw format under root (the .jdl files;
    a .cn1 card's task logs; a GreenStar 3 card's .fdl / .fdd): the cache key of the logs read (a file added, removed
    or changed reads them again)."""
    if fmt == JDL_FORMAT:
        from engine.formats import jd_jdl
        paths = list(jd_jdl._jdl_files(root))
    else:
        ext = LOG_EXTS.get(fmt, ())
        paths = [os.path.join(d, f) for d, _, fs in os.walk(root) for f in fs if f.lower().endswith(ext)] if ext else []
    n = size = newest = 0
    for p in paths:
        try:
            s_ = os.stat(p)
        except OSError:
            continue
        n, size, newest = n + 1, size + s_.st_size, max(newest, s_.st_mtime_ns)
    return n, size, newest


def motion_source(fmt, root, unit_ids=None) -> tuple | None:
    """The machines' motion of a file whose raw data is at hand, else None (a point export or any other format, no
    folder, no log in it): the replay then has no motion (its turns are estimated, engine/replay.estimated_turns).
    John Deere Gen4 / G5 display logs (.jdl): (raw folder, its logs' signature, field, season, scopes), field /
    season: those of the most units the file was decoded from (engine.replay_motion.scope_of_units); scopes: every
    (field, season) pair of them (scopes_of_units), the ones read. 0.4.6, a Case IH / New Holland card (.cn1) or a
    John Deere GreenStar 3 card: (raw folder, signature, None, None, (), format, unit ids): the combines of the units
    the file was decoded from (engine.replay_motion.load_units_for)."""
    fmt = str(fmt or "")
    if fmt not in MOTION_FORMATS or not root:
        return None
    try:
        if not os.path.isdir(root):
            return None
        sig = logs_signature(root, fmt)
    except OSError:
        return None
    if not sig[0]:
        return None
    from engine import replay_motion as rmo
    if fmt != JDL_FORMAT:
        return os.path.abspath(root), sig, None, None, (), fmt, tuple(str(u) for u in (unit_ids or []))
    field, season = rmo.scope_of_units(unit_ids)
    return os.path.abspath(root), sig, field, season, rmo.scopes_of_units(unit_ids)


@st.cache_resource(max_entries=2, show_spinner="Reading the machines' logs ...")
def motion_units(root: str, sig: tuple, field, season, scopes=(), fmt: str = JDL_FORMAT, unit_ids=()) -> list:
    """The machines of the field in a folder of .jdl logs (engine.replay_motion.load_units), read once per folder and
    content and shared by every replay of the work (read only). scopes: every (field, season) pair of the units the
    file was decoded from, each name read exactly (a field 'North' never takes in the machines of 'North East'; a
    combine whose display used another name for the same field, when that name is one of the units', is read too);
    none: the field and season of the most units. fmt / unit_ids (0.4.6): a .cn1 or a GreenStar 3 card, the combines
    of those units (engine.replay_motion.load_units_for)."""
    from engine import replay_motion as rmo
    if fmt != JDL_FORMAT:
        return rmo.load_units_for(fmt, root, unit_ids, log=lambda s_: None)
    return rmo.load_units(root, field=field, season=season, log=lambda s_: None, exact=True, scopes=scopes or None)


def motion_files(P: dict) -> str:
    """What the motion of a payload is read from, in the caption's words ('raw .jdl logs', 'raw Case IH / New Holland
    card (.cn1)', 'raw GreenStar 3 card (.fdl / .fdd)')."""
    return str(((P.get("motion") or {}).get("source") or {}).get("files") or "raw .jdl logs")


def with_motion(P: dict, motion) -> dict:
    """P with the machines' motion of motion (motion_source's tuple) when it can be read, else P with
    'motion_note' (0.4.8): why the raw logs give no motion (none of the field's machines in them, no combine of this
    file, or the error that stopped the reading), said under the player and in it; the replay of the readings plays
    as before (no empty panel)."""
    if not motion:
        return P
    said = []
    try:
        units = motion_units(*motion)
        if not units:
            return dict(P, motion_note=motion_note("the raw logs of this work hold no machine of this field"))
        Q = dict(P)
        rp.add_motion(Q, motion[0], field=motion[2], season=motion[3], units=units, log=said.append)
        if Q.get("motion"):
            return Q
        why = next((s_[len("motion: "):] for s_ in reversed(said) if str(s_).startswith("motion: ")),
                   "no combine of this file in the raw logs")
        return dict(P, motion_note=motion_note(why))
    except Exception as e:                               # noqa: BLE001 - the replay plays without the motion, said
        return dict(P, motion_note=motion_note(
            f"reading the raw logs stopped ({type(e).__name__}{': ' + str(e).strip() if str(e).strip() else ''})"))


def motion_note(why: str) -> str:
    """The sentence of a replay whose raw logs give no machines' motion (with_motion)."""
    return (f"The machines' motion is not drawn: {why.rstrip('.')}. The readings play as logged, without the "
            "machines' own motion.")


@st.cache_data(max_entries=6, show_spinner="Preparing the replay ...")
def payload_of(path: str, stamp: float, kind: str, outline, steps, makes, hints, title, zone=None, record=None,
               edit: bool = False, edits=None, small_area=None, motion=None) -> dict:
    """The player's data (engine.replay.replay_payload, NaN made JSON-safe), cached by its inputs. zone: (zone map
    path, its fingerprint, class column) or None; record: (the cleaning record's path, its stamp) for the limits of
    the card and the edits by hand; edit: the replay of a cleaning that can be edited (every reading up to
    EDIT_MAX_BYTES, the file rows of each combine kept for edit_keys; they never reach the page). edits: the edits
    file of the imported readings (step 2; {} none yet); small_area: (flagged zip, polygon file, its fingerprint, rule
    [, method, decoded file, interior m[, hand edits of the plots as JSON]]) of the cleaning shown, whose polygons and
    shares the replay draws. With a
    method (0.3.8: the small area's record has one) they are grain / ground's, the figures of the table that leads
    (measure_all with the same decoded file and interior cut); without (a small area of 0.3.6), the cleaned map
    average's. motion: motion_source's tuple (the raw .jdl logs of the file) or None: the machines' motion."""
    SA = None
    if small_area and kind == "clean":
        try:
            from engine.clean import small_area as sarea
            meth = small_area[4] if len(small_area) > 4 else None
            if meth:
                M = sarea.detail_of(small_area[0], small_area[1], small_area[3], margin_m=0.0, method=meth,
                                    decoded=small_area[5] if len(small_area) > 5 else None,
                                    interior_m=float(small_area[6]) if len(small_area) > 6 else 0.0,
                                    # 0.4.4: the hand edits of the plots (JSON), as the small area's table
                                    plot_edits=(json.loads(small_area[7]) if len(small_area) > 7 and small_area[7]
                                                else None))
            else:
                M = sarea.detail_of(small_area[0], small_area[1], small_area[3], margin_m=0.0)
            SA = sarea.replay_part(M, M["n"])
        except Exception:                                # noqa: BLE001 - the replay plays without the small area
            SA = None
    P = rp.replay_payload(path, kind=kind, outline=outline, title=title, makes=makes, hints=hints, steps=steps,
                          zones=zone[0] if zone else None, zone_column=zone[2] if zone else None,
                          record=_record(record), edit=edit, max_bytes=rp.EDIT_MAX_BYTES if edit else rp.MAX_BYTES,
                          edits=edits if kind == "import" else None, small_area=SA)
    return rp._clean_floats(with_motion(P, motion))


@st.cache_data(max_entries=6, show_spinner=False)
def html_of(path: str, stamp: float, kind: str, outline, steps, makes, hints, title, embedded: bool,
            zone=None, record=None, edit: bool = False, two_way: bool = False, edits=None, small_area=None,
            motion=None) -> str:
    """The player as one HTML document; two_way: the app's player with 'Edit points' (edit payloads only); motion:
    the machines' motion (motion_source). embedded=False is the 'Replay as a file (.html)' download."""
    P = payload_of(path, stamp, kind, outline, steps, makes, hints, title, zone, record, edit, edits, small_area,
                   motion)
    return rp.replay_html(P, height=HEIGHT if embedded else None, embedded=embedded, edit=bool(edit and two_way))


# ------------------------------------------------------------------------------------------------ the two-way player
PLAYER_JS = """
export default function (component) {
  const { data, parentElement, setTriggerValue } = component;
  let fr = parentElement.querySelector("iframe");
  if (!fr) {
    fr = document.createElement("iframe");
    fr.setAttribute("allow", "fullscreen"); fr.setAttribute("allowfullscreen", ""); fr.title = "Harvest replay";
    fr.style.cssText = "width:100%;border:0;display:block;border-radius:12px;";
    parentElement.appendChild(fr);
  }
  if (fr.dataset.v !== data.v) { fr.dataset.v = data.v; fr.style.height = data.h + "px"; fr.height = String(data.h); fr.srcdoc = data.html; }
  const onMsg = (ev) => {
    if (ev.source !== fr.contentWindow) return;
    const m = ev.data;
    if (!m || m.type !== "oced-replay-marks") return;
    setTriggerValue("marks", { token: m.token, remove: m.remove, keep: m.keep, changed: m.changed });
  };
  window.addEventListener("message", onMsg);
  return () => window.removeEventListener("message", onMsg);
}
"""
_PLAYER = {}


def _player():
    """The two-way player component: registered once per Streamlit runtime (again when a new runtime no longer knows
    it, as a test's new AppTest)."""
    from streamlit.components.v2.get_bidi_component_manager import get_bidi_component_manager
    if "c" not in _PLAYER or get_bidi_component_manager().get("oced_replay_player") is None:
        _PLAYER["c"] = st.components.v2.component("oced_replay_player", js=PLAYER_JS)
    return _PLAYER["c"]


def marks_key(key: str) -> str:
    """Session state: marks the player sent, for this run (the component's trigger value is copied here, and a test
    can put a value here as the component would send it)."""
    return f"replay_marks_{key}"


def _sent_marks(res, key: str):
    """The marks the player sent in this run, or None."""
    v = None
    try:
        v = res.get("marks") if res is not None and hasattr(res, "get") else None
    except Exception:                                    # noqa: BLE001 - no trigger value
        v = None
    held = st.session_state.pop(marks_key(key), None)
    return v if v else held


def tries_key(key: str) -> str:
    """Session state: how many times the player of key sent its marks. It is part of the player's version, so the
    frame is loaded again after every reprocess, also one that stopped and left the same files (the player would
    otherwise stay on 'Reprocessing in the app ...')."""
    return f"replay_tries_{key}"


def msg_key(key: str) -> str:
    """Session state: why the last marks of the player of key were not applied, shown above the replay in the next
    run (the run that refused them is cut short to load the player again)."""
    return f"replay_marks_msg_{key}"


def mount_two_way(html: str, key: str):
    """The player in the two-way component; returns the marks it sent in this run (or None)."""
    import hashlib as _h
    v = _h.sha1(html.encode()).hexdigest() + f":{int(st.session_state.get(tries_key(key)) or 0)}"
    res = _player()(key=f"replay_cc_{key}", data={"html": html, "h": HEIGHT, "v": v}, on_marks_change=lambda: None)
    return _sent_marks(res, key)


# ------------------------------------------------------------------------------------------------ the zone map
def _parts(path: str) -> list:
    base, ext = os.path.splitext(path)
    return [base + e for e in (".shp", ".shx", ".dbf")] if ext.lower() == ".shp" else [path]


def zone_fingerprint(path: str) -> str:
    """A short hash of what a zone map file holds (a shapefile: its .shp, .shx and .dbf), as the boundary's."""
    h = hashlib.sha1()
    for p in _parts(path):
        try:
            with open(p, "rb") as fh:
                h.update(fh.read())
        except OSError:
            h.update(b"-")
    return h.hexdigest()[:16]


def _stamp(path: str) -> list:
    """[modification time, size] of each part of a zone map file: when it changes, the file is read again."""
    out = []
    for p in _parts(path):
        try:
            s_ = os.stat(p)
            out += [round(s_.st_mtime, 3), s_.st_size]
        except OSError:
            out += [0, -1]
    return out


@st.cache_data(max_entries=8, show_spinner="Reading the zone map ...")
def zone_info(path: str, fingerprint: str, column: str | None) -> dict:
    """{column, labels, columns (the ranked candidates), notes, n_features} of a zone map, or {error}: never raises
    (a file that cannot be read or used is said in the control, and its Remove button stays there)."""
    try:
        zm = zn.prepare(path, column)
    except Exception as e:                               # noqa: BLE001 - zones.prepare says why in its own words
        return {"error": str(e).strip() or f"the management zone map {os.path.basename(path)} cannot be read "
                                           f"({type(e).__name__})"}
    return {"column": zm.column, "labels": list(zm.labels), "columns": list(zm.columns), "notes": list(zm.notes),
            "n_features": zm.n_features}


def _workdir() -> str:
    return st.session_state.get("workdir") or os.path.join(tempfile.gettempdir(), "oced_replay")


def _zone_dir(field: str) -> str:
    return os.path.join(_workdir(), "zones", str(field))


def _zkey(field: str) -> str:
    """The session's key of a file's management zone map: the work folder and the file's tag (two works can hold
    files of the same tag; each keeps its own zone map)."""
    return os.path.normcase(os.path.abspath(_workdir())) + "|" + str(field)


def _resolve(Z: dict, field: str) -> dict:
    """The record with its path made absolute: an upload is kept relative to the work's zones/<tag>/ folder (the
    work folder can be moved or copied), a file read in place by its absolute path."""
    p = Z.get("path") or ""
    if p and not os.path.isabs(p):
        p = os.path.join(_zone_dir(field), p)
    return dict(Z, path=os.path.normpath(p) if p else p)


def zone_record(Z: dict | None) -> dict | None:
    """A zone record {path, name, column, fingerprint, stamp} brought up to date: missing=True when its file is gone, a
    new fingerprint when the file changed on disk."""
    if not Z or not Z.get("path"):
        return None
    if not os.path.exists(Z["path"]):
        return dict(Z, missing=True)
    stamp = _stamp(Z["path"])
    if stamp != Z.get("stamp"):
        Z = dict(Z, fingerprint=zone_fingerprint(Z["path"]), stamp=stamp)
    return Z


def zone_from_file(source, folder: str) -> tuple:
    """(zone record, None) of a zone map given as source ('upload', [UploadedFile]) kept in folder, or ('path', str)
    read in place; (None, error text) when it cannot be used (a refused upload is not kept)."""
    kind, val = source
    d = folder
    if kind == "upload":
        low = [os.path.basename(f.name).lower() for f in val]
        dup = sorted({n for n in low if low.count(n) > 1})
        if dup:
            return None, f"two files are named {dup[0]}: give one zone map (one shapefile set, or a zip)"
        names = [os.path.basename(f.name) for f in val]
        main = ([n for n in names if n.lower().endswith(".shp")] or
                [n for n in names if os.path.splitext(n)[1].lower() in ZONE_EXTS])
        if not main:
            return None, ("no zone map among the files given: a management zone map is a .zip (a shapefile), the .shp "
                          "+ .shx + .dbf + .prj of a shapefile, a .geojson, a .gpkg, a .kml or a .kmz")
        if os.path.isdir(d):
            shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d, exist_ok=True)
        for f in val:
            with open(os.path.join(d, os.path.basename(f.name)), "wb") as fh:
                fh.write(f.getbuffer())
        path = os.path.join(d, main[0])
    else:
        path = str(val).strip().strip('"')
        if not path or not os.path.exists(path):
            return None, f"not found on this computer: {path or '(empty)'}"
    path = os.path.abspath(path)
    fp = zone_fingerprint(path)
    info = zone_info(path, fp, None)
    if info.get("error"):
        if kind == "upload":
            shutil.rmtree(d, ignore_errors=True)
        return None, info["error"]
    return {"path": path, "name": os.path.basename(path), "column": info["column"], "fingerprint": fp,
            "stamp": _stamp(path)}, None


def zone_map_of(field: str | None, field_zone: dict | None = None) -> dict | None:
    """The management zone map chosen for a file of the work: from the session, else from the work folder; a file
    without one of its own takes the work's zone map (field_zone, the field files of step 1: the record carries
    source 'field'). A file changed since it was chosen is fingerprinted again (so the replay reads it again)."""
    own = _own_zone_map_of(field)
    if own:
        return dict(own, source="own")
    FZ = zone_record(field_zone)
    return dict(FZ, source="field") if FZ else None


def _own_zone_map_of(field: str | None) -> dict | None:
    """The file's own management zone map (zones/<tag>/zone_map.json), or None."""
    if not field:
        return None
    maps = st.session_state.setdefault(ZONE_STATE, {})
    zk = _zkey(field)
    Z = maps.get(zk)
    if Z is None:
        rec = os.path.join(_zone_dir(field), "zone_map.json")
        if os.path.exists(rec):
            try:
                with open(rec, encoding="utf-8") as fh:
                    Z = json.load(fh)
            except (OSError, ValueError):
                Z = None
        maps[zk] = Z if isinstance(Z, dict) else {}
    Z = maps.get(zk) or None
    if not Z:
        return None
    Z = _resolve(Z, field)
    if not os.path.exists(Z.get("path") or ""):
        return dict(Z, missing=True)
    stamp = _stamp(Z["path"])
    if stamp != Z.get("stamp"):                          # changed on disk (or recorded before the stamp existed)
        Z = dict(Z, fingerprint=zone_fingerprint(Z["path"]), stamp=stamp)
        _set_zone_map(field, Z)
    return Z


def _set_zone_map(field: str, Z: dict | None):
    """Records (or, None, forgets) a file's management zone map in the session and in zones/<tag>/zone_map.json.
    Forgetting also deletes the upload kept in zones/<tag>/file/."""
    maps = st.session_state.setdefault(ZONE_STATE, {})
    d = os.path.abspath(_zone_dir(field))
    rec = os.path.join(d, "zone_map.json")
    if Z:
        Z = {k: Z.get(k) for k in ("path", "name", "column", "fingerprint", "stamp")}
        p = os.path.normpath(os.path.abspath(Z["path"]))
        kept = os.path.normcase(p).startswith(os.path.normcase(os.path.join(d, "file")) + os.sep)
        Z["path"] = os.path.relpath(p, d) if kept else p
        if Z.get("stamp") is None:
            Z["stamp"] = _stamp(p)
        maps[_zkey(field)] = Z
        os.makedirs(d, exist_ok=True)
        with open(rec, "w", encoding="utf-8") as fh:
            json.dump(Z, fh, indent=1)
    else:
        maps[_zkey(field)] = {}
        if os.path.exists(rec):
            os.remove(rec)
        shutil.rmtree(os.path.join(d, "file"), ignore_errors=True)


def _use_zone_file(field: str, source) -> str | None:
    """Keeps an uploaded zone map in the work folder (or takes a file on this computer in place), checks it and makes
    it a file's own zone map (zones/<field>/). Returns an error text, or None (a refused upload is not kept).
    From 0.4.3 the app no longer calls it: the zone map is given in step 1 only, and the replays show it; kept for the
    tests of the per-file zone state (tests/test_replay_zone_state.py), whose folder layout the replays still read for
    a file's own zone map saved by an earlier version."""
    kind, val = source
    d = os.path.join(_zone_dir(field), "file")
    if kind == "upload":
        low = [os.path.basename(f.name).lower() for f in val]
        dup = sorted({n for n in low if low.count(n) > 1})
        if dup:
            return f"two files are named {dup[0]}: give one zone map (one shapefile set, or a zip)"
        names = [os.path.basename(f.name) for f in val]
        main = ([n for n in names if n.lower().endswith(".shp")] or
                [n for n in names if os.path.splitext(n)[1].lower() in ZONE_EXTS])
        if not main:
            return ("no zone map among the files given: a management zone map is a .zip (a shapefile), the .shp + .shx "
                    "+ .dbf + .prj of a shapefile, a .geojson, a .gpkg, a .kml or a .kmz")
        if os.path.isdir(d):
            shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d, exist_ok=True)
        for f in val:
            with open(os.path.join(d, os.path.basename(f.name)), "wb") as fh:
                fh.write(f.getbuffer())
        path = os.path.join(d, main[0])
    else:
        path = str(val).strip().strip('"')
        if not path or not os.path.exists(path):
            return f"not found on this computer: {path or '(empty)'}"
    path = os.path.abspath(path)
    fp = zone_fingerprint(path)
    info = zone_info(path, fp, None)
    if info.get("error"):
        if kind == "upload":                              # a refused upload is not kept in the work folder
            shutil.rmtree(d, ignore_errors=True)
        return info["error"]
    _set_zone_map(field, {"path": path, "name": os.path.basename(path), "column": info["column"], "fingerprint": fp})
    return None


def zone_control(field: str | None, key: str, field_zone: dict | None = None, on_field_column=None) -> dict | None:
    """The management zone map of the replay (0.4.3): always the work's, given in step 1 (Files, Management zone map;
    field_zone), with its class column (on_field_column(column) changes the work's choice); no upload here. Without
    one, a line says to give it in step 1. A file that kept a zone map of its own from an earlier version (a work saved
    with one: zones/<tag>/zone_map.json) still shows it, with its column and Remove (then the work's applies). Returns
    the zone map in use, or None."""
    if not field:
        return None
    own = _own_zone_map_of(field)
    with st.container(border=True, key=f"zm_box_{key}"):
        st.markdown("**Management zone map**",
                    help="A zone map made elsewhere (a prescription or management zone file of polygons, one column "
                         "that names the zones). OCED does not build zones: it plays the harvest over yours and shows "
                         "the yield inside each zone, and at the end whether the zones agree with the yield. The "
                         "work's zone map is given in step 1 (Files, Management zone map); every replay shows it.")
        if own:
            return _own_zone_box(field, key, own)
        Z = zone_record(field_zone)
        if not Z:
            st.caption(":material/layers: No management zone map: give it in step 1 (Files, Management zone map).")
            return None
        if Z.get("missing"):
            st.warning(f"The zone map of step 1 ({Z.get('name')}) is no longer at {Z.get('path')}: give it again in "
                       "step 1 (Files, Management zone map).", icon=":material/warning:")
            return None
        info = zone_info(Z["path"], Z["fingerprint"], Z.get("column"))
        if info.get("error"):
            st.error(info["error"], icon=":material/error:")
            return None
        cols = [c["column"] for c in info["columns"]]
        lab = {c["column"]: f"{c['column']} · {c['n_classes']} zone{'s' if c['n_classes'] != 1 else ''} "
                            f"({', '.join(c['values'][:5])}{', ...' if c['n_classes'] > 5 else ''})"
               for c in info["columns"]}
        c1, c2 = st.columns([3, 2], vertical_alignment="bottom")
        with c1:
            st.success(f"From step 1 (zone map): {Z['name']} · {len(info['labels'])} zone"
                       f"{'s' if len(info['labels']) != 1 else ''}", icon=":material/layers:")
        with c2:
            cur = info["column"]
            pick = st.selectbox("Column that names the zones", cols,
                                index=cols.index(cur) if cur in cols else 0,
                                format_func=lambda c: lab.get(c, c), key=f"zm_fcol_{key}_{cur}",
                                help="The work's choice: every file that uses the zone map of step 1.")
            if pick != cur and callable(on_field_column):
                on_field_column(pick)
                st.rerun()
        for n in info["notes"]:
            st.caption(n)
        return dict(Z, source="field", column=info.get("column") or Z.get("column"))


def _remove_own(field: str, key: str):
    if st.button("Remove the zone map", key=f"zm_rm_{key}", icon=":material/delete:",
                 help="This file's own zone map of an earlier version goes; the replays then show the zone map of "
                      "step 1."):
        _set_zone_map(field, None)
        st.session_state.pop(f"zm_other_{_zkey(field)}", None)
        st.rerun()


def _own_zone_box(field: str, key: str, Z: dict) -> dict | None:
    """The zone map a file kept of its own (a work of an earlier version, given in its replay): shown as before, with
    its class column and Remove; nothing new is given here."""
    if Z.get("missing"):
        st.warning(f"The zone map {Z.get('name')} of this file is no longer at {Z.get('path')}.",
                   icon=":material/warning:")
        _remove_own(field, key)
        return None
    info = zone_info(Z["path"], Z["fingerprint"], Z.get("column"))
    if info.get("error"):
        st.error(info["error"], icon=":material/error:")
        _remove_own(field, key)
        return None
    cols = [c["column"] for c in info["columns"]]
    lab = {c["column"]: f"{c['column']} · {c['n_classes']} zone{'s' if c['n_classes'] != 1 else ''} "
                        f"({', '.join(c['values'][:5])}{', ...' if c['n_classes'] > 5 else ''})"
           for c in info["columns"]}
    c1, c2 = st.columns([3, 2], vertical_alignment="bottom")
    with c1:
        st.success(f"This file's own (kept from an earlier version): {Z['name']} · {len(info['labels'])} management "
                   f"zone{'s' if len(info['labels']) != 1 else ''}: {', '.join(info['labels'][:8])}"
                   + (", ..." if len(info["labels"]) > 8 else ""), icon=":material/layers:")
    with c2:
        cur = info["column"]
        pick = st.selectbox("Column that names the zones", cols, index=cols.index(cur) if cur in cols else 0,
                            format_func=lambda c: lab.get(c, c), key=f"zm_col_{key}_{cur}",
                            help="The columns with 1 to 12 different values; the likely one first.")
        if pick != cur:
            _set_zone_map(field, dict(Z, column=pick))
            st.rerun()
    for n in info["notes"]:
        st.caption(n)
    _remove_own(field, key)
    return dict(Z, source="own", column=info["column"])


# ------------------------------------------------------------------------------------------------ the section
def marks_kept_line(kind: str) -> str:
    """The line beside a player with Edit points: its marks live in the player until they are sent."""
    send = "'Apply these edits'" if kind == "import" else "'Reprocess with these edits'"
    return (f"Marks are kept until you change step or fold this section: press {send} first, or the marks not yet "
            "sent are lost.")


def makes_key(key: str, field: str | None = None) -> str:
    """The session key of the makes corrected by hand: one entry per file of the work (field), shared by every replay
    of that file (the import in step 2, the cleaning in step 4, the plots in step 5); a replay of no file of the work
    keeps its own (by its key)."""
    return f"replay_makes_field_{field}" if field else f"replay_makes_{key}"


def section(path: str | None, key: str, kind: str = "import", outline=None, raw_root=None,
            steps: dict | None = None, title: str | None = None, label: str = "Play the harvest",
            field: str | None = None, record: str | None = None, on_edits=None, edits: dict | None = None,
            field_zone: dict | None = None, on_field_column=None, small_area=None, motion_from=None):
    """The folded section 'Play the harvest': opened, the player of the file (an import, or the flagged file of a
    cleaning: kind 'clean'), a make per combine to correct, and the replay as an HTML file to download. raw_root:
    the raw data's input folder (or a function that gives it, called only when the section is open) for the make
    of each combine. field: the file of the work (its tag), whose management zone map the section offers.
    record: the cleaning record (JSON) of a flagged file (the card's limits, the edits by hand); on_edits: a cleaning
    whose readings can be marked by hand: on_edits(keys) gets engine.replay.edit_keys's result when the player sends
    its marks (it writes the edits file and cleans again). edits (the imported readings, step 2): the file's edits
    file ({} none yet) with on_edits: Edit points removes or puts back readings, nothing is cleaned. field_zone: the
    work's zone map (step 1), on_field_column: a new class column for it. small_area: (flagged zip, polygon file,
    fingerprint, rule[, method, decoded file, interior m]) of the cleaning shown (payload_of). motion_from: (format,
    raw folder, unit ids) of the file's raw data (or a function that gives them, called only when the section is
    open): John Deere .jdl logs, a .cn1 card and a GreenStar 3 card add the machines' motion (motion_source);
    anything else, none (its turns between passes are drawn estimated)."""
    if not path or not os.path.exists(path):
        return
    refused = st.session_state.pop(msg_key(key), None)
    if refused:                                          # outside the folded section: seen even when it is closed
        st.error(refused, icon=":material/error:")
    box = st.expander(label, expanded=False, key=f"replay_box_{key}", icon=":material/play_circle:",
                      on_change="rerun")
    with box:
        if not box.open:
            return
        stamp = _mtime(path)
        try:
            root = raw_root() if callable(raw_root) else raw_root
        except Exception:                                # noqa: BLE001 - no input folder recorded: no hint
            root = None
        hints = _hints(root, _mtime(root)) if root and os.path.exists(root) else {}
        mk_key = makes_key(key, field)
        makes = dict(st.session_state.get(mk_key) or {})
        Z = zone_control(field, key, field_zone, on_field_column)
        zone = (Z["path"], Z["fingerprint"], Z["column"]) if Z else None
        args = (path, stamp, kind, outline or None, dict(steps or {}), makes, hints, title)
        rec = (record, _mtime(record)) if (kind == "clean" and record) else None
        edit = bool(callable(on_edits) and (kind == "clean" or edits is not None))
        eds = edits if (kind == "import" and edits is not None) else None
        sa = tuple(small_area) if (kind == "clean" and small_area) else None
        mot, mot_err = None, None
        if motion_from is not None:
            try:
                src = motion_from() if callable(motion_from) else motion_from
                mot = motion_source(*src) if src else None
            except Exception as e:                       # noqa: BLE001 - no motion: the replay of the readings only
                mot = None
                mot_err = motion_note(f"the raw data of this work cannot be looked through ({type(e).__name__}"
                                      f"{': ' + str(e).strip() if str(e).strip() else ''})")
        try:
            P = payload_of(*args, zone, rec, edit, eds, sa, mot)
        except Exception as e:                           # shown, never a crash of the page
            st.error(f"The replay cannot be built from this file: {e}", icon=":material/error:")
            return
        if not P.get("combines"):
            st.caption("No reading with a position and a time: nothing to play.")
            return
        st.caption(
            ("The readings as they were logged, combine by combine" if kind == "import" else
             "The cleaning: the kept readings in colour, the removed ones in grey (colour by 'Kept / removed' for the "
             "step that removed each)")
            + f": {P['n']:,} readings of {len(P['combines'])} combine{'s' if len(P['combines']) != 1 else ''}. "
            # 0.4.6: a clock decided per dataset ("mixed") is said once, in full, in the box under the player
            + ("Not every dataset has a time of day: the order of some is reconstructed (which ones: under the "
               "player)." if P["basis"].get("kind") == "mixed" else P["basis"]["note"])
            + " Space plays and pauses; drag the map, scroll or pinch to zoom; the button at the "
            "top right goes full screen."
            + (" With the management zone map: switch 'Yield map | Zone map'; 'Do the zones agree?' shows the yield of "
               "each zone" + (" (raw readings, not cleaned)." if kind != "clean" else " (the readings the cleaning "
                                                                                       "kept).")
               if P.get("zones") else "")
            + (" Pause, or point at a reading, for its data." if not edit else
               " 'Edit points' (top right of the player): click a reading to remove it by hand, or a reading removed "
               "by hand (a cross) to put it back, then 'Apply these edits': nothing is cleaned, the edits go to the "
               "files without cleaning below and to every cleaning of this file (one list of edits by hand with step "
               "4's)." if kind == "import" else
               " 'Edit points' (top right of the player): click a kept reading to remove it, or one the moisture, "
               "speed or yield filter removed to keep it, then 'Reprocess with these edits'; the card of the "
               "reading under the cursor shows its data and its combine's limits.")
            + (" The small area is drawn in yellow: the square button at the right zooms to it (key A)."
               if P.get("small_area") else "")
            + (f" The machines' motion is read from the {motion_files(P)} of this work: every logged position, the "
               "header up or down and, when the logs have them, the tractor taken as the grain cart and the unloadings "
               "(the ? button of the player says how)."
               if P.get("motion") else
               (" The file has no position between two passes: the turns drawn dashed, with the combine faint, are "
                "estimated (never logged, never used by the cleaning), and the header up or down is not known; a gap "
                "inside a pass is drawn the same way and called an estimated path, not a turn."
                if (P.get("est_turns") or {}).get("n") else "")))
        if P.get("motion_note") or mot_err:              # 0.4.8: the motion that could not be drawn, said
            st.warning(P.get("motion_note") or mot_err, icon=":material/warning:")
        if (P.get("zones") or {}).get("coverage_note"):
            st.warning("Management zone map: " + P["zones"]["coverage_note"] + ".", icon=":material/warning:")
        if edit and not (P.get("edit") or {}).get("ok"):
            st.info("Edit points is off for this replay: " + str((P.get("edit") or {}).get("why")) + ".",
                    icon=":material/edit_off:")
        elif edit:
            # 0.4.0: the steps are tabs and only the open one is drawn, so the player is closed by a change of step
            # (as by folding this section): the marks not yet sent are not kept
            st.caption(f":orange[{marks_kept_line(kind)}]")
        if kind == "import" and (P.get("manual") or {}).get("removed_by_hand"):
            st.caption(f"{int(P['manual']['removed_by_hand']):,} reading(s) removed by hand: a cross marks them in the "
                       "player, and the totals of the player leave them out.")
        if (P.get("manual") or {}).get("summary"):
            st.caption("This cleaning includes edits by hand: in the player a cross marks a reading removed by hand, "
                       "a ring one kept by hand, a diamond one whose fate moved with the limits.")
        if edit:
            sent = mount_two_way(html_of(*args, True, zone, rec, edit, True, eds, sa, mot), key)
            if sent:
                # every reprocess loads the player again (its version counts the tries): after a cleaning that stopped
                # the files are the same, and the frame would keep showing 'Reprocessing in the app ...'
                st.session_state[tries_key(key)] = int(st.session_state.get(tries_key(key)) or 0) + 1
                try:
                    K = rp.edit_keys(P, sent, path, stage=(P.get("edit") or {}).get("stage"))
                except ValueError as e:
                    st.session_state[msg_key(key)] = f"The marks were not applied: {e}"
                    st.rerun()
                else:
                    on_edits(K)
        else:
            st.iframe(html_of(*args, True, zone, rec, False, False, eds, sa, mot), height=HEIGHT)
        # 0.4.6: which datasets play in a reconstructed order (no time of day), said under the player
        order_line = rp.order_text(P.get("basis") or {})
        if order_line and (P.get("basis") or {}).get("kind") == "mixed":
            st.info(order_line, icon=":material/schedule:")
        elif order_line:
            st.caption(order_line)
        c1, c2 = st.columns([1, 2], vertical_alignment="center")
        with c1:
            name = os.path.splitext(os.path.basename(path))[0] + "_replay.html"
            st.download_button("Replay as a file (.html)", data=lambda: html_of(*args, False, zone, rec, edit, False,
                                                                                eds, sa, mot),
                               file_name=name,
                               mime="text/html", key=f"replay_dl_{key}", icon=":material/download:",
                               help="The same player in one file: open it in a browser tab (full screen, a large "
                                    "monitor), keep it or send it. It needs no internet except for the satellite "
                                    "image." + (" The management zones are in it." if P.get("zones") else ""))
            if P.get("zones"):
                Zp = P["zones"]
                st.download_button("Zone table (zone_yield.csv)",
                                   data=lambda: zn.csv_text(Zp["stats"], raw=Zp["raw"]),
                                   file_name=os.path.splitext(os.path.basename(path))[0] + "_zone_yield.csv",
                                   mime="text/csv", key=f"replay_zcsv_{key}", icon=":material/table:",
                                   help="Per management zone, and per zone and combine: readings, acres, bushels, "
                                        "yield, mean and SD, the share of the zone harvested; with the border readings "
                                        "left out ('interior') and counted ('all')."
                                        + (" Raw readings, not cleaned." if Zp["raw"] else ""))
        with c2:
            with st.popover("Make of each combine", icon=":material/agriculture:", key=f"mk_pop_{key}"):
                st.caption("The colours of the machine follow its make. What the data told:")
                new = {}
                for C in P["combines"]:
                    own = rp.make_of(None, P.get("src_fmt"), C["id"], rp._hint_for(C["id"], hints))[0]
                    pick = st.selectbox(
                        f"{C['num']} · {C['name']}", MAKE_CHOICES, index=MAKE_CHOICES.index(C["make"]),
                        format_func=lambda k: rp.MAKES[k]["label"], key=f"replay_mk_{key}_{C['num']}",
                        help=f"{C['id']}: {C['make_why']}")
                    if pick != own:
                        new[C["id"]] = pick
                if new != makes and st.button("Apply", key=f"replay_mk_go_{key}", type="primary"):
                    st.session_state[mk_key] = new
                    st.rerun()
