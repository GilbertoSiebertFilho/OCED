# -*- coding: utf-8 -*-
"""0.4.2: the machines' motion in the harvest replay (engine/replay_motion.py, engine/replay.add_motion,
app/replay_view.py, engine/replay_player.html), on synthetic data only: a made-up John Deere Gen4 card
(tests/synthetic_jdl.py: one combine, two passes joined by a header-up turn) and made-up machines built in memory
(a combine and a tractor with a grain cart, logging gaps, an auger channel).

What is checked: the motion read from the .jdl logs (positions on the 0.2 s grid, the header up at the turn); the
readings of the replay unchanged by it; the decoder's extra channels adding data only; the app choosing the motion
for .jdl raw data only (any other format, or logs that cannot be read: the replay of 0.4.1); a logging gap shown as
no record, never as a stop, also where its path is an estimated curve (the panel then says 'no log', never 'header
up'); a night left out of the drawn samples (cuts) and the size guard counting the drawn samples only; the field matched
by its exact name; the cart length read from the tractor's file; the compact encoding of the motion read back in Python
and in the player; the panel's rule with the header up (dry yield and moisture a dash, the speed live) and durations
with two decimals, run in node when it is there; with no tractor in the logs no word of a cart (no 'Waited'); a
duration kept whole between its parts; an auger on with no grain named and drawn so; the model line wrapping.

    python -m pytest -q tests/test_replay_motion.py --basetemp <short folder>
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "app"))

from engine import replay as rp  # noqa: E402
from engine import replay_motion as rm  # noqa: E402
from engine.formats import jd_jdl as J  # noqa: E402
from tests import synthetic_jdl as SJ  # noqa: E402

NODE = shutil.which("node")
QUIET = dict(log=lambda s: None)


# ------------------------------------------------------------------------------------------------ the synthetic card
@pytest.fixture(scope="module")
def card(tmp_path_factory):
    """The synthetic card decoded as the app decodes it (engine.run.decode), read in place."""
    from engine import run as er
    from engine.formats import detect
    C = SJ.make_card(str(tmp_path_factory.mktemp("card")))
    cands = detect.detect([C["root"]])
    cand = next(c for c in cands if c.get("kind") == "raw" and c.get("decoder") == "jd_jdl")
    dec = er.decode(cand, None, None, str(tmp_path_factory.mktemp("work")), tag="syn", **QUIET)
    src = er.decode_source(dec)
    return {"root": C["root"], "files": C["files"], "shp": dec["shp"], "src": src}


def _flags(U):
    return rm.decode_runs(U["data"]["f"], U["n"]).astype(int)


def test_the_motion_is_read_from_the_jdl_logs(card):
    """Every logged position on the 0.2 s grid; the header up (no section on) during the turn, down on the passes;
    no tractor and no unloading channel in this card: the unloadings are not known (never 0 unloadings)."""
    P = rp.replay_payload(card["shp"], kind="import")
    rp.add_motion(P, card["root"], **QUIET)
    M = P["motion"]
    assert [u["kind"] for u in M["units"]] == ["combine"] and M["units"][0]["id"] == SJ.VIN
    U = M["units"][0]
    assert U["dt"] == pytest.approx(rm.DT_S) and 650 <= U["n"] <= 710          # 140 s at 5 Hz
    f = _flags(U)
    t = U["t0"] + np.arange(U["n"]) * U["dt"]
    t_card = float(rm._rel_s([SJ.REF_MS + 500], P)[0])                          # the card's track starts here
    turn = (t > t_card + 63) & (t < t_card + 77)
    pas = ((t > t_card + 5) & (t < t_card + 55)) | ((t > t_card + 85) & (t < t_card + 135))
    assert turn.any() and pas.any()
    assert not (f[turn] & rm.F_REC).any()                                        # header up: area counting off
    assert (f[pas] & rm.F_REC).all()                                             # header down
    B = M["budgets"][0]
    assert B["header_up_moving_s"] == pytest.approx(20.0, abs=2.0)
    assert B["harvesting_s"] == pytest.approx(120.0, abs=3.0)
    assert B["no_log_s"] == 0.0
    assert B["harvesting_s"] + B["header_up_moving_s"] + B["stopped_s"] + B["no_log_s"] == pytest.approx(B["day_s"])
    assert M["unloads"] == [] and M["auger_kind"] == "not known" and M["draw_step"] == 1
    assert M["field"]["known"] is False and B["unloads_known"] is False
    assert not M["geometry"]["spout"]["measured"]


def test_the_readings_are_the_same_with_the_motion(card):
    """The motion is a layer of the view: the readings of the payload (every combine's columns) are those without it.
    Only the estimated paths (0.4.6) of the combines it draws are taken out (the player draws their logged positions)."""
    P0 = rp.replay_payload(card["shp"], kind="import")
    P1 = rp.replay_payload(card["shp"], kind="import")
    rp.add_motion(P1, card["root"], **QUIET)
    assert "motion" in P1 and "motion" not in P0
    drawn = {u["num"] for u in P1["motion"]["units"] if u["kind"] == "combine"}
    assert drawn and not any(c.get("est") for c in P1["combines"] if c["num"] in drawn)
    no_est = [{k: v for k, v in c.items() if k != "est" or c["num"] not in drawn} for c in P0["combines"]]
    assert json.dumps(no_est, sort_keys=True) == json.dumps(P1["combines"], sort_keys=True)
    for k in ("n", "n_file", "thin", "t0", "center", "bbox", "basis", "units", "src_fmt", "kind"):
        assert json.dumps(P0.get(k), sort_keys=True) == json.dumps(P1.get(k), sort_keys=True), k
    assert P1["t_end"] >= P0["t_end"]


def test_the_decoder_extra_channels_only_add_data(card, monkeypatch):
    """jd_jdl.decode_file(extra=...) decodes more channels for the replay only: every other output of the file is the
    same, and a channel asked as extra is decoded exactly as when it is one of the readings' channels."""
    for p in card["files"]:
        a = J.decode_file(p)
        b = J.decode_file(p, extra=rm.EXTRA)
        for fld in ("gnss", "ends"):
            pd.testing.assert_frame_equal(getattr(a, fld), getattr(b, fld))
        assert a.samples.keys() <= b.samples.keys()
        for k, (tt, vv) in a.samples.items():
            assert np.array_equal(tt, b.samples[k][0]) and np.array_equal(vv, b.samples[k][1])
        assert a.cws.keys() == b.cws.keys() and a.carry == b.carry and a.warnings == b.warnings
        for k in a.cws:
            assert np.array_equal(a.cws[k][0], b.cws[k][0]) and np.array_equal(a.cws[k][1], b.cws[k][1])
    # the moisture channel asked as an extra one, not among the readings' channels: the same samples
    p = card["files"][0]
    full = J.decode_file(p)
    key = next(k for k in full.samples if k[0] == 6)
    monkeypatch.setattr(J, "WANT", set(J.WANT) - {key})
    part = J.decode_file(p, extra={key})
    assert np.array_equal(full.samples[key][0], part.samples[key][0])
    assert np.array_equal(full.samples[key][1], part.samples[key][1])


def test_scope_of_units():
    ids = ["1SYN::Field A::Wheat::2026", "2SYN::Field A::Wheat::2026", "3SYN::Field B::Wheat::2025"]
    assert rm.scope_of_units(ids) == ("Field A", 2026)
    assert rm.scope_of_units(["no structure"]) == (None, None) and rm.scope_of_units(None) == (None, None)
    assert rm.scopes_of_units(ids) == (("Field A", 2026), ("Field B", 2025))
    assert rm.scopes_of_units(["no structure"]) == () and rm.scopes_of_units(None) == ()


def _renamed_scan(monkeypatch, field2=None, vin2=None):
    """J._scan with the card's second log file under another field name (and another machine): a display that used
    another name for the same field, or another machine of the folder."""
    import copy
    real = J._scan

    def fake(root):
        ms, ww = real(root)
        ms = [copy.copy(m) for m in sorted(ms, key=lambda m: m.ref_ms)]
        if field2:
            ms[1].field = field2
        if vin2:
            ms[1].vin = vin2
        return ms, ww
    monkeypatch.setattr(J, "_scan", fake)


def test_every_field_name_of_the_units_is_read(card, monkeypatch):
    """The motion is read for every (field, season) pair of the units decoded: a combine whose display logged part of
    the field under another name has one track of all its files; a machine of the folder that logged on the same day
    under a name of no unit is not read and the player's 'Not shown' says so."""
    _renamed_scan(monkeypatch, field2="Test Field B")
    one = rm.load_units(card["root"], scopes=(("Test Field", 2026),), **QUIET)
    both = rm.load_units(card["root"], scopes=(("Test Field", 2026), ("Test Field B", 2026)), **QUIET)
    assert [u["files"] for u in one] == [1] and [u["files"] for u in both] == [2]
    assert len(both[0]["gnss"]) > len(one[0]["gnss"]) and one.left_out == [] and both.left_out == []
    _renamed_scan(monkeypatch, field2="Other Field", vin2="1SYNOTHER0000042")
    U = rm.load_units(card["root"], scopes=(("Test Field", 2026),), **QUIET)
    assert [u["vin"] for u in U] == [SJ.VIN] and len(U.left_out) == 1 and "000042" in U.left_out[0]
    assert "another field name" in U.left_out[0]
    P = rp.replay_payload(card["shp"], kind="import")
    rp.add_motion(P, card["root"], units=U, **QUIET)
    assert U.left_out[0] in P["motion"]["notes"]


# ------------------------------------------------------------------------------------------------ the app's choice
def test_the_app_reads_the_motion_for_jdl_raw_data_only(card, tmp_path):
    import replay_view as rv
    src = card["src"]
    assert src["format"] == "jd_jdl"
    mot = rv.motion_source(src["format"], src["input_root"], src["unit_ids"])
    assert mot is not None and mot[1][0] == len(card["files"]) and mot[2] == "Test Field" and mot[3] == 2026
    assert mot[4] == (("Test Field", 2026),)
    # any other format, no folder, a folder without .jdl: no motion
    for fmt in ("cnh_cn1", "jd_gs3_rcd", "isoxml", "point_export", None):
        assert rv.motion_source(fmt, src["input_root"], src["unit_ids"]) is None
    assert rv.motion_source("jd_jdl", None) is None
    assert rv.motion_source("jd_jdl", str(tmp_path / "gone")) is None
    os.makedirs(tmp_path / "empty")
    assert rv.motion_source("jd_jdl", str(tmp_path / "empty")) is None
    # the payload: with the motion, and without when the logs cannot be read (no error; 0.4.8: the reason is said)
    P = rp.replay_payload(card["shp"], kind="import")
    assert "motion" in rv.with_motion(dict(P), mot)
    assert "motion_note" not in rv.with_motion(dict(P), mot)
    bad = (str(tmp_path / "gone"), (2, 1, 1), None, None)
    Q = rv.with_motion(P, bad)
    assert "motion" not in Q and "motion" not in P and "motion_note" not in P
    assert Q["motion_note"].startswith("The machines' motion is not drawn: ")
    assert rv.with_motion(P, None) is P


def test_the_replay_file_to_download_carries_the_motion(card):
    """'Replay as a file (.html)' (replay_view.html_of, embedded=False): one self-contained page for a phone, with
    the motion, under the size limit; without the motion source it is the replay of 0.4.1."""
    import replay_view as rv
    src = card["src"]
    mot = rv.motion_source(src["format"], src["input_root"], src["unit_ids"])
    stamp = os.path.getmtime(card["shp"])
    h = rv.html_of(card["shp"], stamp, "import", None, {}, {}, {}, "Synthetic", False, None, None, False, False,
                   None, None, mot)
    h0 = rv.html_of(card["shp"], stamp, "import", None, {}, {}, {}, "Synthetic", False)
    P = json.loads(re.search(r'type="application/json">(.*?)</script>', h, re.S).group(1))
    P0 = json.loads(re.search(r'type="application/json">(.*?)</script>', h0, re.S).group(1))
    assert P.get("motion") and not P0.get("motion")
    assert h.lstrip().lower().startswith("<!doctype html") and 'name="viewport"' in h
    assert "<script src=" not in h                       # one file: the player is inline
    assert len(h.encode("utf-8")) < rp.MAX_BYTES


def test_the_app_section_plays_the_motion_of_a_jdl_card(card, tmp_path, monkeypatch):
    """Through the app (AppTest): the synthetic card opened and extracted, 'Play the harvest' opened: the player of
    the readings carries the motion read from the card's logs."""
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("OCED_WORKSPACE", str(tmp_path / "ws"))
    at = AppTest.from_file(os.path.join(ROOT, "app", "oced.py"), default_timeout=900)
    at.run()
    assert not at.exception, at.exception
    at.text_input(key="path_in").input(card["root"])
    at.button(key="open_btn").click().run()
    assert not at.exception, at.exception
    next(b for b in at.button if str(b.key or "").startswith("extract_")).click().run()
    assert not at.exception, at.exception
    keys = [k for k in at.session_state.filtered_state if str(k).startswith("replay_box_imp_")]
    assert keys
    at.session_state[keys[0]] = True
    at.run()
    assert not at.exception, at.exception
    frames = [e for e in at.get("iframe")] + [e for e in at.get("i_frame")]
    docs = [getattr(f.proto, "srcdoc", "") or "" for f in frames]
    for e in at.get("bidi_component"):
        if "oced_replay_player" in str(getattr(e.proto, "component_name", "")):
            docs.append(json.loads(e.proto.json)["html"])
    pays = [json.loads(re.search(r'type="application/json">(.*?)</script>', d, re.S).group(1)) for d in docs if d]
    assert pays and all(p_.get("motion") for p_ in pays)
    assert any("raw .jdl logs" in (c.value or "") for c in at.caption)


# ------------------------------------------------------------------------------------------------ made-up machines
LAT0, LON0 = 52.0, -113.0
MLAT, MLON = 111_250.0, 68_500.0
T0 = 1_780_000_000_000


def _gnss(t_s, north, east):
    return pd.DataFrame({"t_ms": (T0 + np.round(np.asarray(t_s) * 1000)).astype(np.int64),
                         "lat": LAT0 + np.asarray(north) / MLAT, "lon": LON0 + np.asarray(east) / MLON})


def _combine(gap=(120.0, 180.0), auger=None):
    """A combine: north at 2 m/s for 100 s, stopped 100 to 200 s (no fix from gap[0] to gap[1]), north again."""
    t = np.arange(0, 300, 0.2)
    north = np.where(t < 100, 2 * t, np.where(t < 200, 200.0, 200 + 2 * (t - 200)))
    keep = ~((t > gap[0]) & (t < gap[1])) if gap else np.ones(len(t), bool)
    samples = {}
    if auger is not None:                      # the auger channel on from auger[0] to auger[1] (1 Hz)
        ta = np.arange(0, 300, 1.0)
        samples[(rm.DDI_AUGER, "unitless")] = ((T0 + ta * 1000).astype(np.int64),
                                                ((ta >= auger[0]) & (ta < auger[1])).astype(float))
    return {"vin": "1SYNCOMBINE0001", "model": "X9 1000", "kind": "combine", "files": 1, "field": "F", "season": 2026,
            "gnss": _gnss(t[keep], north[keep], np.zeros(keep.sum())), "ends": None,
            "cws": {0: (np.array([T0, T0 + 100_000, T0 + 200_000], np.int64), np.array([[1], [0], [1]], np.uint8))},
            "samples": samples, "gnss_x": 2.4, "header_x": float("nan"), "implements": []}


def _tractor(gap=(50.0, 110.0), cart_l=float("nan")):
    """A tractor beside the combine's track, stopped from 40 to 120 s (no fix in gap), moving the rest. cart_l: the
    implement's x offset in its file (the cart length the display is set up with; NaN: none)."""
    t = np.arange(0, 300, 0.2)
    north = np.where(t < 40, 1.5 * t, np.where(t < 120, 60.0, 60 + 1.5 * (t - 120)))
    keep = ~((t > gap[0]) & (t < gap[1]))
    return {"vin": "1SYNTRACTOR0001", "model": "9R", "kind": "tractor", "files": 1, "field": "F", "season": 2026,
            "gnss": _gnss(t[keep], north[keep], np.full(keep.sum(), -10.0)), "ends": None, "cws": {},
            "samples": {}, "gnss_x": 0.0, "header_x": cart_l, "implements": ["cart"]}


def _P():
    return {"center": [LON0, LAT0], "bbox": [LON0 - 0.001, LAT0, LON0 + 0.001, LAT0 + 800 / MLAT],
            "combines": [{"id": "1SYNCOMBINE0001", "num": 1, "runs": []}], "t0": T0 / 1000.0, "src_fmt": "",
            "t_end": 300.0}


def test_a_logging_gap_is_no_record_never_a_stop():
    """A gap with no fix while the machine stood still: held where it was last logged and marked 'no log'; its time is
    counted as no log, never as stopped, moving, harvesting or unloading (combine and tractor alike)."""
    M = rm.motion_part("", _P(), units=[_combine(), _tractor()], **QUIET)
    C_, T_ = M["units"]
    fc, ft = _flags(C_), _flags(T_)
    tc = C_["t0"] + np.arange(C_["n"]) * C_["dt"]
    gap = (tc > 122) & (tc < 178)
    assert (fc[gap] & rm.F_NOLOG).all() and not (fc[gap] & (rm.F_REC | rm.F_AUGER | rm.F_HIDE)).any()
    B = M["budgets"][0]
    assert B["no_log_s"] == pytest.approx(60.0, abs=1.0)
    assert B["stopped_s"] == pytest.approx(40.0, abs=3.0)                       # 100-120 s and 180-200 s only
    assert B["harvesting_s"] + B["header_up_moving_s"] + B["stopped_s"] + B["no_log_s"] == pytest.approx(B["day_s"])
    TB = M["tractor_budgets"][0]
    tt = T_["t0"] + np.arange(T_["n"]) * T_["dt"]
    assert (ft[(tt > 52) & (tt < 108)] & rm.F_NOLOG).all()
    assert TB["no_log_s"] == pytest.approx(60.0, abs=1.0)
    assert TB["stopped_s"] == pytest.approx(20.0, abs=3.0)                      # 40-50 s and 110-120 s only
    assert TB["moving_s"] + TB["stopped_s"] + TB["no_log_s"] == pytest.approx(TB["day_s"])


def _night_combine(G):
    """A combine that harvests 150 s, stands G s with no fix (a night), harvests 150 s again."""
    t1 = np.arange(0, 150, 0.2)
    t2 = np.arange(0, 150, 0.2)
    north = np.r_[np.where(t1 < 100, 2 * t1, 200.0), np.where(t2 < 50, 200.0, 200 + 2 * (t2 - 50))]
    u = _combine(gap=None)
    u["gnss"] = _gnss(np.r_[t1, t2 + 150 + G], north, np.zeros(len(north)))
    P = _P()
    P["t_end"] = 300.0 + G
    return u, P


def test_a_night_without_log_is_not_shown():
    """A held gap longer than HOLD_MAX_S (a night): the machine is not shown then and the time is not in its day; the
    night is not drawn sample by sample: one cut, its two ends hidden, the time after it shifted by the night."""
    G = rm.HOLD_MAX_S + 600.0
    u, P = _night_combine(G)
    M = rm.motion_part("", P, units=[u], **QUIET)
    U = M["units"][0]
    f = _flags(U)
    assert M["budgets"][0]["day_s"] == pytest.approx(300.0, abs=2.0) and M["budgets"][0]["no_log_s"] == 0.0
    assert len(U["cuts"]) == 1 and U["n"] == pytest.approx(300.0 / rm.DT_S, abs=5)
    i, gone = U["cuts"][0]
    assert gone == pytest.approx(G, abs=2.0)
    assert ((f & rm.F_HIDE) != 0).sum() == 2 and f[i] & rm.F_HIDE and f[i + 1] & rm.F_HIDE
    t = rm.drawn_times(U)
    assert np.all(np.diff(t) > 0) and t[-1] - t[0] == pytest.approx(300.0 + G, abs=1.0)
    assert t[i + 1] - t[i] == pytest.approx(gone + U["dt"])


def test_the_size_guard_counts_the_drawn_samples_only(monkeypatch):
    """Nights are left out of the drawn samples, so a harvest of several days is not thinned for them: the limit of
    samples counts what is drawn. Still above the limits at MAX_STEP, a note says so."""
    G = 3 * 86400.0                                                    # three nights' worth of hidden time
    u, P = _night_combine(G)
    monkeypatch.setattr(rm, "MOTION_MAX_SAMPLES", 2000)                # 300 s drawn = 1500 samples: fits
    M = rm.motion_part("", P, units=[u], **QUIET)
    assert M["draw_step"] == 1 and M["draw_limits"]["fits"] and M["draw_limits"]["samples"] <= 2000
    assert not any("may be slow" in n for n in M["notes"])
    monkeypatch.setattr(rm, "MOTION_MAX_SAMPLES", 10)                  # never fits: MAX_STEP and the note
    M = rm.motion_part("", P, units=[u], **QUIET)
    assert M["draw_step"] == rm.MAX_STEP and not M["draw_limits"]["fits"]
    assert any("drawn every" in n for n in M["notes"]) and any("may be slow on a phone" in n for n in M["notes"])
    assert M["budgets"][0]["day_s"] == pytest.approx(300.0, abs=2.0)    # the numbers: the full grid's


def test_drawn_samples_keep_the_ends_of_a_night():
    F = np.zeros(2000, np.int64)
    F[500:1500] = rm.F_HIDE | rm.F_NOLOG                                # 200 s hidden
    F[1700:1710] = rm.F_HIDE                                            # 2 s hidden: drawn as it is
    for step in (1, 2, 4, 8):
        k, cuts = rm.drawn_samples(F, step)
        assert len(cuts) == 1
        i, nd = cuts[0]
        assert F[k[i]] & rm.F_HIDE and F[k[i + 1]] & rm.F_HIDE and (k[i + 1] - k[i]) == (nd + 1) * step
        assert not (F[k[:i]] & rm.F_HIDE).any() and set(range(0, 2000, step)) - set(k.tolist()) == \
            set(range(k[i] + step, k[i + 1], step))


def test_a_gap_where_the_machine_moved_is_no_log_with_an_estimated_path():
    """A gap of a few seconds while the combine moved more than HOLD_M: an estimated path (F_EST), never recording,
    unloading or stopped; its time is no log in the budget."""
    M = rm.motion_part("", _P(), units=[_combine(gap=(40.0, 60.0))], **QUIET)
    U = M["units"][0]
    f = _flags(U)
    t = rm.drawn_times(U)
    gap = (t > 41) & (t < 59)
    assert gap.any() and (f[gap] & rm.F_EST).all()
    assert not (f[gap] & (rm.F_REC | rm.F_AUGER | rm.F_NOLOG | rm.F_HIDE | rm.F_STOP)).any()
    B = M["budgets"][0]
    assert B["no_log_s"] == pytest.approx(20.0, abs=1.0)
    assert B["harvesting_s"] + B["header_up_moving_s"] + B["stopped_s"] + B["no_log_s"] == pytest.approx(B["day_s"])


def test_the_field_is_matched_by_its_exact_name_from_the_units():
    assert rm.field_matches("North", "North", True) and not rm.field_matches("North East", "North", True)
    assert rm.field_matches("North East", "North", False) and rm.field_matches("north east", "North", False)
    assert not rm.field_matches(None, "", True) and not rm.field_matches(None, "", False)
    with open(os.path.join(ROOT, "app", "replay_view.py"), encoding="utf-8") as fh:
        src = fh.read()
    assert "rmo.load_units(root, field=field, season=season, log=lambda s_: None, exact=True, scopes=scopes or None)"         in src


def test_the_cart_length_is_read_from_the_tractor_file():
    M = rm.motion_part("", _P(), units=[_combine(), _tractor(cart_l=7.25)], **QUIET)
    T_ = M["units"][1]
    assert T_["geom"]["L"] == pytest.approx(7.25) and T_["geom"]["L_source"] == "file"
    assert T_["geom"]["b"] == rm.TRACTOR["b"]
    for bad in (float("nan"), 0.2, 45.0):                                # none, or not a cart's length: the default
        G = rm.cart_geometry(_tractor(cart_l=bad))
        assert G["L"] == rm.TRACTOR["L"] and G["L_source"] == "default"


def test_an_unloading_from_the_auger_channel_is_said_measured():
    M = rm.motion_part("", _P(), units=[_combine(gap=None, auger=(120, 150)), _tractor()], **QUIET)
    assert len(M["unloads"]) == 1 and M["unloads"][0]["kind"] == "stopped"
    assert "DDI 2506" in M["auger_kind"] and "identified by its behaviour" in M["auger_kind"]
    assert "not by a name in the file" in M["auger_kind"]


def test_the_motion_is_thinned_above_its_size_limit():
    M = rm.motion_part("", _P(), units=[_combine(), _tractor()], max_bytes=50, **QUIET)
    assert M["draw_step"] > 1 and all(u["dt"] == pytest.approx(rm.DT_S * M["draw_step"]) for u in M["units"])
    assert any("drawn every" in n for n in M["notes"])
    assert M["budgets"][0]["no_log_s"] == pytest.approx(60.0, abs=1.0)          # the numbers: the full grid's


def test_the_motion_columns_read_back():
    rng = np.random.default_rng(2)
    for _ in range(100):
        n = int(rng.integers(1, 400))
        v = np.cumsum(rng.choice([0, 0, 0, 0, 1, -1, 7, -300, 123456], size=n)) + int(rng.integers(-9, 9))
        assert np.array_equal(rm.decode_runs(rm.encode_runs(v), n), v)
    v = np.r_[np.zeros(5000), np.arange(10)]                                      # a long still stretch: a few bytes
    assert len(rm.encode_runs(v)) < 40


# ------------------------------------------------------------------------------------------------ the player (node)
def _player():
    with open(rp.PLAYER, encoding="utf-8") as fh:
        return fh.read()


def _js_function(h, name):
    i = h.index(f"function {name}(")
    j = h.index("\n}", i)
    return h[i:j + 2]


def _node(js):
    if len(js) > 8000:                                   # too long for a command line on Windows: a script file
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "t.js")
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(js)
            r = subprocess.run([NODE, p], capture_output=True, text=True, timeout=60, encoding="utf-8")
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)
    r = subprocess.run([NODE, "-e", js], capture_output=True, text=True, timeout=60, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.mark.needs_node
def test_the_player_decodes_the_motion_columns_as_python_writes_them():
    h = _player()
    vals = [[0, 0, 0, 5, 5, 5, 5, -3, -3, 100000, 100000], list(range(20)), [7] * 9, [1, 2, 2, 2, 2, 2, 2, 1]]
    enc = [rm.encode_runs(np.array(v)) for v in vals]
    js = (_js_function(h, "decode").replace("\r\n", "\n")
          + f"\nconst E = {json.dumps(enc)}, N = {json.dumps([len(v) for v in vals])};"
          + "\nconsole.log(JSON.stringify(E.map((s, k) => Array.from(decode(s, N[k])))));")
    assert _node(js) == vals


@pytest.mark.needs_node
def test_the_panel_with_the_header_up_shows_a_dash_and_the_live_speed():
    """panelVals, the panel's rule (engine/replay_player.html): with the motion and the area counting off, dry yield
    and moisture are a dash (never the last reading) and the speed is the live one, two decimals; recording, the
    reading's values; a logging gap or a combine out of the field: no speed; without the motion: as in 0.4.1."""
    h = _player()
    fmt = re.search(r"^const fmt = .*$", h, re.M).group(0)
    js = (fmt + "\n" + _js_function(h, "panelVals").replace("\r\n", "\n") + """
const cases = [
  [false, { show: true, rec: false }, 51.234, 14.1, 3.2, 9],
  [true, { show: true, rec: true }, 51.234, 14.1, 3.2, 4.4],
  [true, { show: true, rec: false }, 51.234, 14.1, 3.2, 4.456],
  [true, { show: true, rec: false }, 51.234, 14.1, 3.2, -1.2],
  [true, { show: true, rec: false, nolog: true }, 51.234, 14.1, 3.2, NaN],
  [true, { show: true, rec: true, left: true }, 51.234, 14.1, 3.2, NaN],
  [true, { show: false }, 51.234, 14.1, 3.2, NaN]];
console.log(JSON.stringify(cases.map((c) => panelVals(...c))));""")
    r = _node(js)
    assert [r[0]["y"], r[0]["m"], r[0]["s"], r[0]["tag"]] == ["51.23", "14.10", "3.20", ""]     # no motion: 0.4.1
    assert [r[1]["y"], r[1]["m"], r[1]["s"], r[1]["tag"]] == ["51.23", "14.10", "3.20", ""]     # recording
    assert [r[2]["y"], r[2]["m"], r[2]["s"], r[2]["tag"]] == ["—", "—", "4.46", "header up"]
    assert [r[3]["y"], r[3]["m"], r[3]["s"], r[3]["tag"]] == ["—", "—", "-1.20", "header up · reverse"]
    assert [r[4]["y"], r[4]["m"], r[4]["s"], r[4]["tag"]] == ["—", "—", "—", "no log"]
    assert "no record" in r[4]["note"]
    assert [r[5]["y"], r[5]["m"], r[5]["s"]] == ["—", "—", "—"] and [r[6]["y"], r[6]["s"]] == ["—", "—"]


@pytest.mark.needs_node
def test_an_estimated_path_says_no_log_in_the_panel_and_the_chips():
    """A real F_EST sample (a combine and a tractor that moved through a logging gap, motion_part's flags as the player
    reads them): the combine's chip says 'No log (estimated path)', never 'Header up' or 'Stopped'; the panel: dry
    yield, moisture and speed a dash, the tag 'no log · estimated path'; the tractor's chip the same."""
    M = rm.motion_part("", _P(), units=[_combine(gap=(40.0, 60.0)), _tractor(gap=(10.0, 30.0))], **QUIET)
    fe = []
    for U in M["units"]:
        f = _flags(U)
        est = f[(f & rm.F_EST) != 0]
        assert len(est)
        fe.append(int(est[len(est) // 2]))
    h = _player()
    fmt = re.search(r"^const fmt = .*$", h, re.M).group(0)
    fl = re.search(r"^const F_REC = .*$", h, re.M).group(0)
    js = (fmt + "\n" + fl + "\n" + "\n".join(_js_function(h, n).replace("\r\n", "\n")
                                             for n in ("panelVals", "combineChip", "tractorChip")) + f"""
const fc = {fe[0]}, ft = {fe[1]};
// the state as machineState / tractorState build it from a sample's flags
const st = (f) => ({{ show: true, left: false, rec: !!(f & F_REC), still: !!(f & F_STOP), rev: !!(f & F_REV),
  est: !!(f & F_EST), nolog: !!(f & F_NOLOG), auger: !!(f & F_AUG) }});
const m = st(fc);
console.log(JSON.stringify({{ m, panel: panelVals(true, m, 51.234, 14.1, 3.2, 4.456), chip: combineChip(m),
  tchip: tractorChip(st(ft), null) }}));""")
    r = _node(js)
    assert r["m"]["est"] and not r["m"]["rec"] and not r["m"]["nolog"]
    assert r["chip"] == ["wait", "No log (estimated path)"]
    assert [r["panel"]["y"], r["panel"]["m"], r["panel"]["s"]] == ["—", "—", "—"]
    assert r["panel"]["tag"] == "no log · estimated path" and "header up" not in r["panel"]["tag"]
    assert "estimated" in r["panel"]["note"] and r["panel"]["cls"] == "nolog"
    assert r["tchip"] == ["wait", "No log (estimated path)"]


@pytest.mark.needs_node
def test_the_player_reads_the_time_of_the_drawn_samples_as_python_writes_it():
    """tOf / rOf (the player) against drawn_times (Python) on a unit with a night cut: every sample's time, and back."""
    u, P = _night_combine(rm.HOLD_MAX_S + 600.0)
    U = rm.motion_part("", P, units=[u], **QUIET)["units"][0]
    t = rm.drawn_times(U)
    h = _player()
    js = ("\n".join(_js_function(h, n).replace("\r\n", "\n") for n in ("tOf", "rOf"))
          + f"\nconst u = {json.dumps({k: U[k] for k in ('t0', 'n', 'dt', 'cuts')})};"
          + "\nconst T = Array.from({ length: u.n }, (_, i) => tOf(u, i));"
          + "\nconsole.log(JSON.stringify({ T, R: T.map((x) => rOf(u, x)), mid: rOf(u, (T[" + str(U["cuts"][0][0])
          + "] + T[" + str(U["cuts"][0][0] + 1) + "]) / 2) }));")
    r = _node(js)
    assert np.allclose(r["T"], t, atol=1e-6)
    assert np.allclose(r["R"], np.arange(U["n"]), atol=1e-6)
    i = U["cuts"][0][0]
    assert i < r["mid"] < i + 1                                          # inside the night: between its hidden ends


@pytest.mark.needs_node
def test_durations_show_seconds_with_two_decimals():
    h = _player()
    js = (re.search(r"^const secTxt = .*$", h, re.M).group(0) + "\n"
          + re.search(r"^const sec2 = .*$", h, re.M).group(0) + "\n"
          + re.search(r"^const hm = [\s\S]*?};$", h, re.M).group(0) + "\n"
          + re.search(r"^const msx = [\s\S]*?};$", h, re.M).group(0)
          + "\nconsole.log(JSON.stringify([hm(5025.6), hm(3600), msx(185.6), msx(12), msx(0.2), msx(240), hm(NaN),"
          + " msx(3845.8), msx(3599.8)]));")
    # made-up durations; after the minutes the seconds have two digits; from an hour on the hours are written
    assert _node(js) == ["1 h 23 min 45.60 s", "1 h 00 min 00.00 s", "3 min 05.60 s", "12.00 s", "0.20 s",
                         "4 min 00.00 s", "—", "1 h 04 min 05.80 s", "59 min 59.80 s"]


def test_the_player_uses_the_panel_rule_and_says_no_log():
    h = _player()
    assert h.count("const V = panelVals(") == 1
    assert "o.nologRuns = runsOf(" in h and "!(v & F_HIDE) && !(v & GAP)" in h and "const GAP = F_NOLOG | F_EST;" in h
    assert "It is no record: it is not counted as stopped" in h
    assert "never full" not in h


# ------------------------------------------------------------------------------------------------ 0.4.2 check repairs
def _panel_js(h, P_, extra=""):
    """The player's panel and Help functions in node with the globals they read (the payload's motion as MO; the
    combines and tractors as the player builds them, without their drawn samples)."""
    def one(pat):
        return re.search(pat, h, re.M).group(0)
    consts = "\n".join(one(p_) for p_ in (r"^const F_REC = .*$", r"^const fmt = .*$", r"^const secTxt = .*$",
                                          r"^const sec2 = .*$", r"^const hm = [\s\S]*?};$", r"^const msx = [\s\S]*?};$",
                                          r"^const msxNb = .*$", r"^const BUD_COL = .*$", r"^const pctOf = .*$",
                                          r"^function nbsp\(.*$"))
    fns = "\n".join(_js_function(h, n).replace("\r\n", "\n") for n in (
        "esc", "budgetBar", "cartGeom", "tankVsFlow", "twText", "positionCheckText", "unloadTableHtml",
        "combineMotionHtml", "tractorHtml", "helpHtml"))
    later = "\n".join(one(p_) for p_ in (r"^const UNL_KNOWN = .*$", r"^const CART = .*$", r"^const NOGRAIN = .*$",
                                          r"^const AUG_MEASURED = .*$"))
    return (f"const P = {json.dumps(P_)};\nconst MO = P.motion;\nconst HAS_CLOCK = true;\n" + consts + "\n" + fns + "\n"
            + "const JD = { body: '#367C2B', accent: '#FFDE00' };\n"
            + "const MU = MO.units.map((u) => Object.assign({}, u, { F: [] }));\n"
            + "const TRK = MU.filter((u) => u.kind === 'tractor');\n"
            + "const UNL = (MO.unloads || []).slice().sort((a, b) => a.t0 - b.t0); UNL.forEach((e, k) => { e.k = k + 1; });\n"
            + "const C = P.combines.map((c) => ({ num: c.num, name: 'C' + c.num, color: '#00358E', mo: { TT: null } }));\n"
            + "const shortClock = (t) => { const d = new Date((P.t0 + t) * 1000); return 'D' + d.getUTCDate() + ' · '"
            + " + String(d.getUTCHours()).padStart(2, '0') + ':' + String(d.getUTCMinutes()).padStart(2, '0'); };\n"
            + later + "\n" + extra)


@pytest.mark.needs_node
def test_a_combine_only_card_says_the_unloadings_are_not_known(card):
    """The synthetic card has one combine, no tractor and no unloading channel: the Help has no tractor section, no
    spout spot, no check sentence and no tank table; the panel says the unloadings are not known (never 0)."""
    P = rp.replay_payload(card["shp"], kind="import")
    rp.add_motion(P, card["root"], **QUIET)
    js = _panel_js(_player(), rp._clean_floats(P), "console.log(JSON.stringify({ help: helpHtml(), "
                   "panel: combineMotionHtml(C[0]), table: unloadTableHtml(false) }));")
    r = _node(js)
    hp, pn, tb = r["help"], r["panel"], r["table"]
    assert "The tractor" not in hp and "9R" not in hp and "serial" not in hp
    assert "Not known from these logs" in hp and "the same ones" not in hp and "9.50 m" not in hp
    assert "The tank's own estimate against the flow sensor" not in hp and "−100.00 %" not in hp
    assert "Unloadings: <b>not known</b> from these logs" in pn and "Unloadings <b>0</b>" not in pn
    assert "not known" in tb and "0 in the field" not in tb
    assert "Yields: two decimals" not in hp.split("<h3>Not shown</h3>")[1]


@pytest.mark.needs_node
def test_the_position_check_is_written_from_its_numbers():
    """'the same ones' only when every combine's unloadings found from the positions alone are the channel's; else
    found, missed and extra per combine (made-up counts)."""
    h = _player()
    base = {"motion": {"units": [], "budgets": [], "unloads": [], "field": {"known": True},
                       "auger_kind": "measured; the channel (ISO DDI 2506) is identified by its behaviour",
                       "constants": {"beside_min_s": 20.0}, "geometry": {"spout": {"measured": True}}},
            "combines": [{"num": 1}, {"num": 2}], "t0": 0}
    same = [{"combine": 1, "n_position": 5, "n_detected": 5, "found": 5, "missed": 0, "extra": 0},
            {"combine": 2, "n_position": 3, "n_detected": 3, "found": 3, "missed": 0, "extra": 0}]
    diff = [{"combine": 1, "n_position": 6, "n_detected": 7, "found": 5, "missed": 2, "extra": 1},
            {"combine": 2, "n_position": 3, "n_detected": 3, "found": 3, "missed": 0, "extra": 0}]
    out = []
    for q in (same, diff):
        base["motion"]["checks"] = {"position_only": q}
        out.append(_node(_panel_js(h, base, "console.log(JSON.stringify(positionCheckText()));")))
    assert "the same ones (5 on combine 1, 3 on combine 2)" in out[0]
    assert "the same ones" not in out[1]
    assert "combine 1: 5 of its 7 found, 2 missed, 1 extra; combine 2: 3 of its 3 found, 0 missed, 0 extra" in out[1]


def _tank_combine():
    """A combine (as _combine) with an auger channel on twice and the tank's mass: 120 to 150 s the tank empties
    (stopped), 250 to 262 s the auger runs while the mass stays the same (no grain moved)."""
    u = _combine(gap=None)
    ta = np.arange(0, 300, 1.0)
    tt = (T0 + ta * 1000).astype(np.int64)
    on = ((ta >= 120) & (ta < 150)) | ((ta >= 250) & (ta < 262))
    u["samples"][(rm.DDI_AUGER, "unitless")] = (tt, on.astype(float))
    g = np.where(ta < 120, 9_000_000.0 + 50_000.0 * ta, np.where(ta < 150, 15_000_000.0 - 500_000.0 * (ta - 120), 0.0))
    u["samples"][(rm.DDI_TANK_G, "g")] = (tt, g)
    return u


def test_an_auger_on_with_no_grain_is_not_an_unloading():
    M = rm.motion_part("", _P(), units=[_tank_combine(), _tractor(gap=(900.0, 901.0))], **QUIET)
    assert len(M["unloads"]) == 1 and len(M["auger_no_grain"]) == 1
    e, z = M["unloads"][0], M["auger_no_grain"][0]
    assert e["unloaded_kg"] > 1000 and z["unloaded_kg"] == 0.0 and z["t0"] > e["t1"]
    B = M["budgets"][0]
    assert B["unloads"] == 1 and B["auger_no_grain"] == 1 and M["field"]["auger_no_grain"] == 1
    assert B["unloading_s"] == pytest.approx(e["dur_s"]) and B["unloaded_kg"] == pytest.approx(e["unloaded_kg"])
    assert M["field"]["unloads"] == 1 and M["tractor_budgets"][0]["unloads_served"] <= 1
    assert B["tw_lb"] == 60.0 and B["tw_assumed"] is True                     # no test weight channel: assumed, said


def test_a_tractor_not_there_while_the_combines_were_is_left_out():
    """A tractor of the same field and season whose time in the field does not meet the combines' (a seeding or
    spraying log) is not drawn as a grain cart: a note says so."""
    t_ = _tractor(gap=(900.0, 901.0))
    g = t_["gnss"].copy()
    g["t_ms"] = g["t_ms"] + 1_000_000                                          # 1,000 s after the combine left
    t_["gnss"] = g
    M = rm.motion_part("", _P(), units=[_combine(), t_], **QUIET)
    assert [u["kind"] for u in M["units"]] == ["combine"] and M["tractor_budgets"] == []
    assert any("at another time than the combines" in n for n in M["notes"])
    assert M["field"]["known"] is False                                       # no tractor, no auger: not known


@pytest.mark.needs_node
def test_a_combine_with_a_reading_and_no_motion_is_drawn_from_its_readings():
    """machineState: at a time the combine has a reading but its motion has no shown sample (logs not read for it, a
    night), the combine is drawn from its readings (fb), not hidden and not 'left the field'."""
    h = _player()

    def one(pat):
        return re.search(pat, h, re.M).group(0)
    js = ("\n".join([one(r"^const F_REC = .*$"), one(r"^const angLerp = .*$"), "const DEG = Math.PI / 180, K_GROUND = 1;",
                     "const P = { idle_gap_s: 30 };"] + [_js_function(h, n).replace("\r\n", "\n")
                                                          for n in ("tOf", "rOf", "poseAt", "machineState")]) + """
const u = { n: 3, t0: 0, dt: 1, cuts: null, X: [0, 0, 0], Y: [0, 1, 2], H: [0, 0, 0], F: [1, 1, 1] };
u.t1 = 2;
const c = { idx: 0, n: 3, t: [0, 20, 40], X: [5, 5, 5], Y: [0, 20, 40], dir: [0, 0, 0], w: [9, 9, 9], mo: u };
const a = machineState(c, 1);          // the motion has a sample: drawn from it
c.idx = 1; const b = machineState(c, 25);   // a reading, no motion: from the readings
c.idx = 2; const d = machineState(c, 60);   // no reading near, after the motion: left the field
console.log(JSON.stringify([!!a.mo, !!a.fb, b.show, !!b.fb, !!b.mo, b.Y, d.left]));""")
    assert _node(js) == [True, False, True, True, False, 25, True]


def test_the_strips_width_and_distance_have_their_own_second_decimal_in_feet():
    """0.01 ft quantum (WD_Q): a 40 ft header is 40.00 ft on the card (0.01 m read 39.99), the player decodes the
    same quantum, and an older payload without it reads 0.01 m."""
    assert rp.WD_Q == pytest.approx(0.003048)
    assert rp._cfmt(rp._cq(40 * rp.FT, rp.WD_Q) / rp.FT) == "40.00"
    assert rp._cfmt(rp._cq(40 * rp.FT, 0.01) / rp.FT) == "39.99"
    assert rp._cfmt(rp._cq(3.83 * rp.FT, rp.WD_Q) / rp.FT) == "3.83"
    h = _player()
    assert "const WDQ = P.wd_q || 0.01;" in h and "w[i] *= WDQ; dist[i] *= WDQ;" in h and 'c.wl = dq("wl", WDQ);' in h


def test_the_cards_clock_of_a_utc_log_is_this_computers():
    """clock_of_text moves a decoder's UTC time (src_fmt in UTC_FORMATS) to this computer's clock time, as
    reading_times moves the flagged readings; any other format keeps the clock as written."""
    txt = "2026-07-15 21:14:05.2"
    secs = pd.Timestamp(txt).value / 1e9
    off = rp._clock_offset_h(np.floor(secs / 3600.0) * 3600.0)
    moved = str(pd.Timestamp(txt) + pd.Timedelta(hours=off))
    assert rp.clock_of_text(txt, True, "jd_jdl") == rp.clock_of_text(moved)
    assert rp.clock_of_text(txt, True, "jd_gs3_rcd") == rp.clock_of_text(moved)
    assert rp.clock_of_text(txt, True, "cnh_cn1") == rp.clock_of_text(txt) == "Wed 15 Jul 2026 · 21:14:05"


def test_the_players_small_leftovers():
    h = _player()
    assert "fmt(r.B, 2)} bu" in h and "fmt(r.B, 0)" not in h                   # the zone panel's bushels
    assert ".bleg > span { display: inline-block; max-width: 100%; white-space: normal; }" in h   # the legend wraps
    assert "Yields: two decimals, the value as computed" not in h
    assert "its serial is a John Deere one" not in h and "The 9R bends in the middle" not in h
    assert '"tractor (as the cart)"' in h and "bu (tank est., wet)" in h and 'bu<span class="thn">(tank est., wet)' in h
    assert '<td class="tm">${nk(b, msxNb(b.stopped_unloading_s))}</td>' in h        # the panel's table fits its width


# ------------------------------------------------------------------------------------------------ 0.4.2 re-check minors
def _waiting_combine():
    """A combine stopped from 100 to 200 s (no logging gap), its auger on from 170 to 195 s, the tank 30.00 % full
    (made-up): a stopped unloading 70 s after the combine stopped."""
    u = _combine(gap=None, auger=(170, 195))
    ta = np.arange(0, 300, 1.0)
    u["samples"][(rm.DDI_TANK_PCT, "prcnt")] = ((T0 + ta * 1000).astype(np.int64), np.full(len(ta), 30.0))
    return u


def test_the_duration_text_is_the_players():
    assert [rm.duration_text(v) for v in (437.4, 21.6, 70.0, 3725.0, float("nan"))] == \
        ["7 min 17.40 s", "21.60 s", "1 min 10.00 s", "1 h 02 min 05.00 s", "—"]


def test_with_no_tractor_nothing_is_said_of_a_cart():
    """An unloading channel and no tractor in the logs: no 'waited for the cart' (event, combine, field) and no doubt
    of a cart; the time it stood before the auger came on is kept. With a tractor, the wait and its doubt are there,
    the duration written as the player writes it."""
    M = rm.motion_part("", _P(), units=[_waiting_combine()], **QUIET)
    e = M["unloads"][0]
    assert e["kind"] == "stopped" and e["stood_before_s"] == pytest.approx(70.0, abs=1.0)
    assert "waited_for_cart_s" not in e and "waited_for_cart_s" not in M["budgets"][0]
    assert "waited_for_cart_s" not in M["field"] and M["field"]["known"] is True
    assert not any("cart" in d for d in e["doubts"])
    M2 = rm.motion_part("", _P(), units=[_waiting_combine(), _tractor(gap=(900.0, 901.0))], **QUIET)
    e2 = M2["unloads"][0]
    assert e2["waited_for_cart_s"] == pytest.approx(70.0, abs=1.0) and "waited_for_cart_s" in M2["field"]
    d = [x for x in e2["doubts"] if "before the cart came" in x]
    assert len(d) == 1 and re.search(r"stood still 1 min \d\d\.\d\d s before the cart came", d[0])
    assert "30.00 % full" in d[0]


@pytest.mark.needs_node
def test_the_unloading_table_and_help_speak_of_a_cart_only_with_a_tractor():
    """The panel's table and Help: with no tractor no Waited column, total or 'Waited for the cart', 'Stood before the
    auger came on' instead; with a tractor the Waited column is there. Durations keep number and unit together."""
    out = {}
    cases = (("none", [_waiting_combine()]), ("tractor", [_waiting_combine(), _tractor(gap=(900.0, 901.0))]))
    for name, units in cases:
        M = rm.motion_part("", _P(), units=units, **QUIET)
        base = rp._clean_floats({"motion": M, "combines": [{"num": 1}], "t0": T0 / 1000.0})
        out[name] = _node(_panel_js(_player(), base, "console.log(JSON.stringify({ help: helpHtml(), "
                                    "table: unloadTableHtml(false), nb: msxNb(437.4), "
                                    "tractor: TRK.length ? tractorHtml(TRK[0]) : '' }));"))
    no, tr = out["none"], out["tractor"]
    assert ">Waited<" not in no["table"] and "Waited for the cart" not in no["help"] and ">Waited<" not in no["help"]
    assert "cart beside the combine and the waiting" not in no["table"] and "No tractor is in these logs" in no["table"]
    assert "Stood before the auger came on" in no["help"] and "before the cart came" not in no["help"]
    assert ">Waited<" in tr["table"] and "Waited for the cart" in tr["help"]
    assert "9R · tractor (as the cart)</div>" in tr["tractor"] and no["tractor"] == ""
    assert no["nb"] == "7 min 17.40 s"
    assert re.search(r'<td class="tm">2\d\.\d\d s</td>', no["table"])        # stood 25 s while unloading
    assert not re.search(r'<td class="tm">[^<]*\d \D', no["table"])         # never a plain space after a number


@pytest.mark.needs_node
def test_a_combine_whose_unloadings_are_not_known_has_dashes():
    h = _player()
    base = {"motion": {"units": [], "unloads": [], "field": {"known": True, "unloads": 2, "on_the_go": 1, "stopped": 1,
                                                             "stopped_unloading_s": 30.0, "unloaded_bu": 10.0},
                       "budgets": [{"combine": 1, "unloads_known": True, "unloads": 2, "on_the_go": 1,
                                    "stopped_unloads": 1, "stopped_unloading_s": 30.0, "unloaded_bu": 10.0},
                                   {"combine": 2, "unloads_known": False, "unloads": 0, "on_the_go": 0,
                                    "stopped_unloads": 0, "stopped_unloading_s": 0.0, "unloaded_bu": 0.0}],
                       "auger_kind": "measured", "auger_source": "made up", "constants": {}},
            "combines": [{"num": 1}, {"num": 2}], "t0": 0}
    tb = _node(_panel_js(h, base, "console.log(JSON.stringify(unloadTableHtml(false)));"))
    row2 = tb.split("<tbody>")[1].split("</tr>")[1]
    assert row2.count("<td>—</td>") == 4 and '<td class="tm">—</td>' in row2 and "0.00" not in row2
    assert "not known for that combine" in tb
    # the readings' fallback (fb): the tank's fill a dash and an empty bar, never frozen
    assert 'else if (c.mo && m.fb && c.mo.TT) {' in h
    assert '$("tk" + c.num).style.width = "0%"; $("tkv" + c.num).textContent = "—";' in h


@pytest.mark.needs_node
def test_an_auger_on_with_no_grain_is_drawn_and_named_so():
    """machineState and the chip: the auger flag inside a counted unloading is 'Unloading' with grain; outside one (an
    auger run with no grain or shorter than the minimum) 'Auger on, no grain', drawn with no grain falling."""
    h = _player()

    def one(pat):
        return re.search(pat, h, re.M).group(0)
    js = ("\n".join([one(r"^const F_REC = .*$"), one(r"^const angLerp = .*$"),
                     "const DEG = Math.PI / 180, K_GROUND = 1;", "const P = { idle_gap_s: 30 };",
                     "const UNL = [{ combine: 1, t0: 2, t1: 4 }];",
                     one(r"^function unloadAt\(.*$")]
                    + [_js_function(h, n).replace("\r\n", "\n")
                       for n in ("tOf", "rOf", "poseAt", "machineState", "combineChip")]) + """
const n = 11, u = { n, t0: 0, dt: 1, cuts: null, X: Array(n).fill(0), Y: [...Array(n).keys()], H: Array(n).fill(0),
  F: [1, 1, 3, 3, 3, 1, 1, 3, 3, 1, 1] };
u.t1 = n - 1;
const c = { num: 1, idx: -1, n: 0, t: [], X: [], Y: [], dir: [], w: [], mo: u };
const a = machineState(c, 3), b = machineState(c, 7.2), d = machineState(c, 0.6);
console.log(JSON.stringify([a.grain, combineChip(a)[1], b.auger, b.grain, combineChip(b)[1], d.auger,
  combineChip(d)[1]]));""")
    assert _node(js) == [True, "Unloading", True, False, "Auger on, no grain", False, "Harvesting"]
    assert "for (let k = 0; k < (opt.grain === false ? 0 : 18); k++)" in h and "grain: !!m.grain" in h
    assert 'm.auger ? (m.grain ? "unloading" : "auger on, no grain")' in h


def test_the_model_line_wraps_and_the_tractor_chip_is_short():
    h = _player()
    rule = re.search(r"^\.cmake \{[^}]*\}", h, re.M).group(0)
    assert "ellipsis" not in rule and "nowrap" not in rule and "white-space: normal" in rule
    assert ' · ${nbsp("tractor (as the cart)")}</div>' in h and "tractor (taken as the grain cart)</div>" not in h
    assert '${makeChip(M)}${nbsp(mk)}${modelOf(c) ? " · " + nbsp(modelOf(c)) : ""}' in h     # breaks between parts


def _app_payloads(d) -> list:
    """The replay payloads the app draws now (its iframes and its two-way player)."""
    docs = [getattr(f.proto, "srcdoc", "") or "" for f in list(d.at.get("iframe")) + list(d.at.get("i_frame"))]
    for e in d.at.get("bidi_component"):
        if "oced_replay_player" in str(getattr(e.proto, "component_name", "")):
            docs.append(json.loads(e.proto.json)["html"])
    return [json.loads(re.search(r'type="application/json">(.*?)</script>', x, re.S).group(1)) for x in docs if x]


@pytest.mark.lazy_tabs
def test_the_motion_reaches_the_players_of_steps_4_and_5(card, tmp_path, monkeypatch):
    """Through the app (AppTest, the app as it runs): the synthetic .jdl card opened, extracted and cleaned, a plot
    boundary measured: the replay of the cleaning in step 5 (Plots, its own player) and in step 4 (with Edit points)
    carry the machines' motion read from the card's logs."""
    import geopandas as gpd
    from shapely.geometry import box
    from tests.test_app_tabs import Drive
    g = gpd.read_file(card["shp"])
    x0, x1, y0, y1 = g.geometry.x.min(), g.geometry.x.max(), g.geometry.y.min(), g.geometry.y.max()
    poly = str(tmp_path / "plots.geojson")
    gpd.GeoDataFrame({"name": ["A"]}, geometry=[box(x0 + (x1 - x0) * 0.2, y0 + (y1 - y0) * 0.2, x0 + (x1 - x0) * 0.8,
                                                    y0 + (y1 - y0) * 0.8)], crs=4326).to_file(poly, driver="GeoJSON")
    d = Drive(tmp_path / "ws", monkeypatch)
    d.open(1)
    d.at.text_input(key="path_in").input(card["root"])
    d.click("open_btn")
    d.click(next(str(b.key) for b in d.at.button if str(b.key or "").startswith("extract_")))
    d.at.text_input(key=d.key("sa_path_", "text_input")).input(poly)
    d.run()
    d.open(3)
    d.click("clean_one")
    d.open(5)
    d.click(d.key("sa_go_"))
    box_ = next(x for x in d.at.session_state.filtered_state if str(x).startswith("replay_box_plots_"))
    d.at.session_state[box_] = True
    d.run()
    P5 = [P_ for P_ in _app_payloads(d) if P_.get("kind") == "clean"]
    assert P5 and all(P_.get("motion") for P_ in P5)                          # step 5 (Plots): the motion
    assert all(P_.get("small_area") for P_ in P5)
    d.open(4)
    ck = next(x for x in d.at.session_state.filtered_state if str(x).startswith("replay_box_clean_"))
    d.at.session_state[ck] = True
    d.run()
    P4 = [P_ for P_ in _app_payloads(d) if P_.get("kind") == "clean"]
    assert P4 and all(P_.get("motion") for P_ in P4)                          # step 4 (Edit points): the motion
    assert any((P_.get("edit") or {}).get("ok") for P_ in P4)


# ------------------------------------------------------------------------------------------------ 0.4.8 audit repairs
def _lone_unit(lone_offset_ms):
    """A made-up 1 Hz card: 1,000 s of records moving north, 20 s later one lone record where the machine stood, ten
    hours later work again. lone_offset_ms puts the lone record between two samples of the 0.2 s grid."""
    t1 = np.arange(0, 1_000_000, 1000)
    t_lone = np.array([t1[-1] + 20_000 + lone_offset_ms])
    t2 = t_lone[-1] + 10 * 3_600_000 + np.arange(0, 1_000_000, 1000)
    t = np.r_[t1, t_lone, t2].astype(np.int64)
    north = np.r_[t1 / 1000 * 2.0, [t1[-1] / 1000 * 2.0], t1[-1] / 1000 * 2.0 + np.arange(len(t2)) * 2.0]
    u = _combine(gap=None)
    u["gnss"] = _gnss(t / 1000.0, north, np.zeros(len(t)))
    u["gap_s"] = rm.GAP_1HZ_S
    return u


@pytest.mark.parametrize("off_ms", [0, 100, 300])
def test_a_lone_record_between_two_gaps_keeps_them_apart(off_ms):
    """A short stop with no record, one lone record, then a night: two gaps, never one run. The short one is held
    ('no log'), the night is hidden and not counted, wherever the lone record falls against the 0.2 s grid (before
    0.4.8 a lone record between two grid samples merged them and the night was counted as time in the field)."""
    tr = rm._track(_lone_unit(off_ms), LAT0, LON0)
    f = tr["flags"]
    hidden = ((f & rm.F_HIDE) != 0).sum() * rm.DT_S
    shown = ((f & rm.F_HIDE) == 0).sum() * rm.DT_S
    nolog = (((f & rm.F_NOLOG) != 0) & ((f & rm.F_HIDE) == 0)).sum() * rm.DT_S
    assert hidden == pytest.approx(36_000.0, abs=2.0)
    assert shown == pytest.approx(2_020.0, abs=2.0)
    assert nolog == pytest.approx(20.0, abs=1.0)
    assert rm._gap_runs([-1, 3, 3, 4, 4, -1, -1, 9]) == [(1, 3), (3, 5), (7, 8)]
    assert rm._gap_runs([]) == [] and rm._gap_runs([-1, -1]) == []


def test_time_before_the_first_reading_is_not_counted():
    """The logs start 50 s before the first reading of the file (the replay's time 0): that time cannot be played, so
    it is not counted in the time budgets, and a note says so."""
    P = _P()
    P["t0"] = T0 / 1000.0 + 50.0
    M = rm.motion_part("", P, units=[_combine(gap=None), _tractor(gap=(250.0, 251.0))], **QUIET)
    B, TB = M["budgets"][0], M["tractor_budgets"][0]
    assert B["day_s"] == pytest.approx(250.0, abs=1.0) and B["from"] == 0.0
    assert B["harvesting_s"] + B["header_up_moving_s"] + B["stopped_s"] + B["no_log_s"] == pytest.approx(B["day_s"])
    assert TB["day_s"] == pytest.approx(250.0, abs=2.0)
    assert any("50.00 s before the first reading of the file" in n and "neither played nor counted" in n
               for n in M["notes"])
    M0 = rm.motion_part("", _P(), units=[_combine(gap=None)], **QUIET)       # logs starting with the readings
    assert M0["budgets"][0]["day_s"] == pytest.approx(300.0, abs=1.0)
    assert not any("before the first reading" in n for n in M0["notes"])


def test_an_unloading_without_tank_mass_has_no_bushels():
    """Unloadings found by the auger channel in logs without the tank's mass: their grain is not known, so the budget
    and the field carry None (never 0.00 bu); with the tank's mass the bushels are summed as before."""
    M = rm.motion_part("", _P(), units=[_combine(gap=None, auger=(120, 150)), _tractor()], **QUIET)
    B = M["budgets"][0]
    assert B["unloads"] == 1 and B["unloads_with_mass"] == 0
    assert B["unloaded_bu"] is None and B["unloaded_kg"] is None
    assert M["field"]["unloaded_bu"] is None and M["field"]["unloaded_kg"] is None
    W = rm.motion_part("", _P(), units=[_tank_combine(), _tractor(gap=(900.0, 901.0))], **QUIET)
    assert W["budgets"][0]["unloads_with_mass"] == 1 and W["budgets"][0]["unloaded_bu"] > 0
    assert W["field"]["unloaded_bu"] == pytest.approx(W["budgets"][0]["unloaded_bu"])


@pytest.mark.needs_node
def test_the_unloading_table_shows_a_dash_without_tank_mass():
    """The player's unloading table: a dash in bu for a combine and the field without the tank's mass (never '0.00'),
    and the sentence that says why."""
    M = rm.motion_part("", _P(), units=[_combine(gap=None, auger=(120, 150)), _tractor()], **QUIET)
    P_ = rp._clean_floats({"motion": M, "combines": [{"num": 1}], "t0": T0 / 1000.0})
    r = _node(_panel_js(_player(), P_, "console.log(JSON.stringify(unloadTableHtml(true)));"))
    body = r.split("<tbody>")[1].split("</table>")[0]
    assert ">0.00<" not in body and body.count("<td>—</td><td>—</td></tr>") == 2      # bu and kg: combine, field
    assert "no tank mass in its logs, so the grain unloaded is not known" in r


def test_a_machine_past_the_grid_limit_is_left_out_with_a_note(monkeypatch):
    """The motion's grid has a limit for all the machines together (MOTION_MAX_GRID): the combines of the readings
    first; a machine past it is left out with a note (no silent failure, no runaway memory); no combine left: no
    motion, said in the log."""
    monkeypatch.setattr(rm, "MOTION_MAX_GRID", 1_600)                 # the combine's 300 s = 1,500 samples fit
    said = []
    M = rm.motion_part("", _P(), units=[_tractor(), _combine()], log=said.append)
    assert [u["kind"] for u in M["units"]] == ["combine"]
    assert any(n.startswith("9R OR0001: its logs in the field span ") and "more than the motion can hold (1,600 "
               "positions" in n and n.endswith("left out") for n in M["notes"])
    monkeypatch.setattr(rm, "MOTION_MAX_GRID", 1_000)
    said = []
    assert rm.motion_part("", _P(), units=[_combine()], log=said.append) is None
    assert any("more than the motion can hold" in s_ for s_ in said)


def test_the_app_says_why_the_motion_is_not_drawn(card, monkeypatch):
    """with_motion: logs that stop the reading (here a memory error) or hold no combine of the file give the replay
    of the readings with a note saying why (P['motion_note'], shown by the app and in the player)."""
    import replay_view as rv
    src = card["src"]
    mot = rv.motion_source(src["format"], src["input_root"], src["unit_ids"])
    P = rp.replay_payload(card["shp"], kind="import")

    def boom(*a, **k):
        raise MemoryError("synthetic")
    monkeypatch.setattr(rv, "motion_units", boom)
    Q = rv.with_motion(dict(P), mot)
    assert "motion" not in Q and "MemoryError: synthetic" in Q["motion_note"]
    monkeypatch.setattr(rv, "motion_units", lambda *a, **k: [])
    assert "hold no machine of this field" in rv.with_motion(dict(P), mot)["motion_note"]
    other = dict(P, combines=[dict(c, id="NOT-THIS-ONE") for c in P["combines"]])
    monkeypatch.setattr(rv, "motion_units", lambda *a, **k: rm.load_units(card["root"], log=lambda s_: None))
    assert "no combine of this file in the logs" in rv.with_motion(other, mot)["motion_note"]


@pytest.mark.needs_node
def test_the_player_says_why_the_motion_is_not_drawn():
    h = _player()
    js = (re.search(r"^const fmt = .*$", h, re.M).group(0) + "\n"
          + "\n".join(_js_function(h, n).replace("\r\n", "\n") for n in ("esc", "estLegend", "motionLegend"))
          + "\nconst MO = null, SRC = null, N_EST = 0, N_EST_TURN = 0;"
          + "\nconst P = { est_turns: {}, motion_note: \"The machines' motion is not drawn: <synthetic>.\" };"
          + "\nconst a = motionLegend(); P.motion_note = undefined;"
          + "\nconsole.log(JSON.stringify([a, motionLegend()]));")
    a, b = _node(js)
    assert "The machines&#39; motion is not drawn: &lt;synthetic&gt;." in a and "motion is not drawn" not in b
