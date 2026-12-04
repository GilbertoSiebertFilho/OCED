# -*- coding: utf-8 -*-
"""0.4.6: the harvest replay's machines' motion for Case IH / New Holland (.cn1) and John Deere GreenStar 3 cards,
and the turns estimated between passes of a file without positions there (engine/replay_motion.load_units_for,
engine/formats/cnh_cn1.motion_records, engine/formats/jd_gs3_rcd.motion_records, engine/replay.estimated_turns,
app/replay_view.motion_source, engine/replay_player.html), on synthetic data only (tests/synthetic_motion_cards.py,
tests/synthetic_replay.py).

What is checked: a .cn1 card's records with the logging bit off are read aside for the animation (header up at the
turn, the turn logged, not estimated) while the decode still leaves them out; a GreenStar 3 card's records with the
header up are read aside, and the pause of the log that follows is an estimated path, never logged; the readings of
the replay and the decode are the same with the motion; a GreenStar 3 combine is drawn with its header at the logged
point and its front axle behind it (as a .cn1 card's); the app reads the motion of the three raw formats and of no
other; the motion says which format it was read from (the player's words); the estimated turns: a U-turn between two
passes leaves along the first pass and arrives along the second and is a turn, two readings of one pass give a
straight line that is a path only (not a turn), a gap too long, too short or where the combine stood gives none, a
file without a clock gives none and says so; the payload codes the estimated paths as the readings' columns and
counts them in its size budget; the player puts a combine without logged motion on the estimated path, faint, not
working, and only there, and calls it a turn or a path (node); the motion takes the estimated paths of
the combines it draws out of the payload, and the payload it was added to keeps them.

    python -m pytest -q tests/test_replay_motion_other.py --basetemp <short folder>
"""
from __future__ import annotations

import json
import math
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
from engine.formats import cnh_cn1 as N  # noqa: E402
from engine.formats import jd_gs3_rcd as G  # noqa: E402
from tests import synthetic_motion_cards as SM  # noqa: E402

NODE = shutil.which("node")
QUIET = dict(log=lambda s: None)


def _flags(U):
    return rm.decode_runs(U["data"]["f"], U["n"]).astype(int)


def _decoded(root, fmt, tmp):
    """The card decoded as the app decodes it (engine.run.decode): the point file and the source it records."""
    from engine import run as er
    from engine.formats import detect
    cand = next(c for c in detect.detect([root]) if c.get("kind") == "raw" and c.get("decoder") == fmt)
    dec = er.decode(cand, None, None, str(tmp), tag="syn", **QUIET)
    return dec, er.decode_source(dec)


# ------------------------------------------------------------------------------------------------ Case IH / New Holland
@pytest.fixture(scope="module")
def cn1(tmp_path_factory):
    C = SM.make_cn1_turn_card(str(tmp_path_factory.mktemp("cn1")))
    dec, src = _decoded(C["root"], "cnh_cn1", tmp_path_factory.mktemp("cn1work"))
    return {**C, "shp": dec["shp"], "src": src, "df": dec["df"]}


def _readings(P):
    """The combines of a payload without their estimated paths: what add_motion leaves of them (it takes out the
    estimated paths of the combines its motion draws, _drop_est_of_moving; the readings stay)."""
    return [{k: v for k, v in c.items() if k != "est"} for c in P["combines"]]


def test_cn1_records_with_the_logging_bit_off_are_kept_aside(cn1):
    """motion_records: every record of the task, the logging bit off included (the turn); the decode still holds
    only the records with the bit on (its readings do not change)."""
    R = N.motion_records(cn1["src"]["input_root"], cn1["src"]["unit_ids"], **QUIET)
    assert list(R) == [SM.S1.VEHICLE]
    f = R[SM.S1.VEHICLE]
    assert len(f) == cn1["n"] and int((~f.logging).sum()) == cn1["n_off"] == SM.TURN_S - 1
    assert np.all(np.diff(f.t_ms.to_numpy()) == 1000)                       # one record a second, display clock
    t0 = pd.Timestamp(cn1["start"]).value // 1_000_000
    assert int(f.t_ms.iloc[0]) == t0                                          # the readings' clock (the display's)
    assert len(cn1["df"]) == cn1["n_on"] == 2 * SM.PASS_S                     # the decode: logging bit on only
    # the turn's records carry the display's heading, turning from east to west
    turn = f[~f.logging]
    hu = np.degrees(np.unwrap(np.radians(turn.heading.to_numpy())))
    assert np.all(np.diff(hu) < 0) and 0.0 < hu[0] < 90.0 and -90.0 < hu[-1] < 0.0


def test_cn1_motion_header_up_on_the_logged_turn(cn1):
    """The motion of the card: header down on the passes, header up through the turn, which is logged (no estimated
    path, no gap); the readings of the replay are the same with the motion; the source says .cn1."""
    import replay_view as rv
    src = cn1["src"]
    mot = rv.motion_source(src["format"], src["input_root"], src["unit_ids"])
    assert mot is not None and mot[5] == "cnh_cn1" and mot[6] == tuple(src["unit_ids"])
    P0 = rp.replay_payload(cn1["shp"], kind="import")
    P = rv.with_motion(dict(P0), mot)
    M = P["motion"]
    assert M["source"]["format"] == "cnh_cn1" and "logging bit" in M["source"]["legend"]
    assert P["combines"] == _readings(P0)                                       # the readings unchanged
    (U,) = M["units"]
    assert U["id"] == SM.S1.VEHICLE and U["kind"] == "combine"
    f = _flags(U)
    t = rm.drawn_times(U) - float(rm._rel_s([pd.Timestamp(cn1["start"]).value // 1_000_000], P)[0])
    turn = (t > SM.PASS_S + 1) & (t < SM.PASS_S + SM.TURN_S - 3)
    pas = ((t > 3) & (t < SM.PASS_S - 3)) | ((t > SM.PASS_S + SM.TURN_S + 2) & (t < 2 * SM.PASS_S + SM.TURN_S - 4))
    assert turn.any() and pas.any()
    assert not (f[turn] & (rm.F_REC | rm.F_EST | rm.F_NOLOG | rm.F_HIDE)).any()      # header up, logged
    assert (f[pas] & rm.F_REC).all()
    B = M["budgets"][0]
    assert B["header_up_moving_s"] == pytest.approx(SM.TURN_S, abs=2.5) and B["no_log_s"] == 0.0
    assert B["unloads_known"] is False and M["field"]["known"] is False      # no auger channel, no tractor
    # the drawn front axle: CNH_HEADER_M behind the logged header middle, heading east on the first pass
    h = rm.decode_runs(U["data"]["h"], U["n"]) * 0.1
    assert np.allclose(h[(t > 5) & (t < 50)], 90.0, atol=0.5)
    assert U["header_m"] == pytest.approx(rm.CNH_HEADER_M)
    lon = rm.decode_runs(U["data"]["lon"], U["n"]) * 1e-7 + P["center"][0]
    x = (lon - SM.LON0) * SM.M_LAT * math.cos(math.radians(SM.LAT0))
    k = np.flatnonzero((t > 10) & (t < 40))
    assert np.allclose(x[k], SM.SPEED * t[k] - rm.CNH_HEADER_M, atol=0.3)


def test_cn1_tasks_not_chosen_are_not_read(cn1):
    assert N.motion_records(cn1["src"]["input_root"], [], **QUIET) == {}
    assert N.motion_records(cn1["src"]["input_root"], ["no such task"], **QUIET) == {}


# ------------------------------------------------------------------------------------------------ GreenStar 3
@pytest.fixture(scope="module")
def gs3(tmp_path_factory):
    C = SM.make_gs3_turn_card(str(tmp_path_factory.mktemp("gs3")))
    dec, src = _decoded(C["root"], "jd_gs3_rcd", tmp_path_factory.mktemp("gs3work"))
    return {**C, "shp": dec["shp"], "src": src, "df": dec["df"]}


def test_gs3_records_with_the_header_up_are_kept_aside(gs3):
    R = G.motion_records(gs3["src"]["input_root"], gs3["src"]["unit_ids"], **QUIET)
    assert list(R) == [gs3["serial"]]
    f = R[gs3["serial"]]
    assert len(f) == gs3["n_logged"] and int((~f.recording).sum()) == gs3["n_up"] == SM.GS3_UP_S
    assert not f.header_on[~f.recording].any() and (f.sections_on[~f.recording] == 0).all()
    dt = np.diff(f.t_ms.to_numpy()) / 1000.0
    assert dt.max() == pytest.approx(gs3["pause_s"]) and np.sum(dt > 1.5) == 1  # the pause of the log
    assert f.attrs["axle_to_connection_m"] == 0.0 and f.attrs["model"] == "S000"
    assert len(gs3["df"]) == gs3["n_on"]                                      # the decode: header down only


def test_gs3_motion_header_up_then_an_estimated_path(gs3):
    """Header up for the records logged after the header went up (no reading, logged), then the pause of the log:
    an estimated path (no record, never header up or down), then header down on the second pass."""
    import replay_view as rv
    src = gs3["src"]
    mot = rv.motion_source(src["format"], src["input_root"], src["unit_ids"])
    assert mot is not None and mot[5] == "jd_gs3_rcd"
    P0 = rp.replay_payload(gs3["shp"], kind="import")
    P = rv.with_motion(dict(P0), mot)
    M = P["motion"]
    assert M["source"]["format"] == "jd_gs3_rcd" and "header status" in M["source"]["legend"]
    assert M["constants"]["gap_s"] == rm.GAP_1HZ_S
    assert P["combines"] == _readings(P0)                   # the readings unchanged, the estimated paths out
    (U,) = M["units"]
    f = _flags(U)
    t0 = float(rm._rel_s([gs3["start_utc"].value // 1_000_000], P)[0])
    t = rm.drawn_times(U) - t0
    up = (t > SM.PASS_S + 0.5) & (t < SM.PASS_S - 1 + SM.GS3_UP_S - 0.5)
    est = (t > SM.PASS_S - 1 + SM.GS3_UP_S + 0.5) & (t < SM.PASS_S - 1 + SM.TURN_S - 0.5)
    pas = (t > SM.PASS_S + SM.TURN_S + 2) & (t < 2 * SM.PASS_S + SM.TURN_S - 4)
    assert up.any() and est.any() and pas.any()
    assert not (f[up] & (rm.F_REC | rm.F_EST | rm.F_NOLOG)).any()
    assert (f[est] & rm.F_EST).all() and not (f[est] & (rm.F_REC | rm.F_STOP | rm.F_NOLOG)).any()
    assert (f[pas] & rm.F_REC).all()
    B = M["budgets"][0]
    assert B["no_log_s"] == pytest.approx(gs3["pause_s"], abs=1.0)
    assert B["harvesting_s"] + B["header_up_moving_s"] + B["stopped_s"] + B["no_log_s"] == pytest.approx(B["day_s"])
    # the header drawn at the logged point (the readings' point), the front axle HEADER_DEFAULT_M behind it (the card's
    # axle-to-connection offset is 0), heading east on the first pass
    assert U["header_m"] == pytest.approx(rm.HEADER_DEFAULT_M) and U["gnss_m"] == pytest.approx(rm.HEADER_DEFAULT_M)
    h = rm.decode_runs(U["data"]["h"], U["n"]) * 0.1
    assert np.allclose(h[(t > 5) & (t < 50)], 90.0, atol=0.5)
    lon = rm.decode_runs(U["data"]["lon"], U["n"]) * 1e-7 + P["center"][0]
    x = (lon - SM.LON0) * SM.M_LAT * math.cos(math.radians(SM.LAT0))
    k = np.flatnonzero((t > 10) & (t < 40))
    assert np.allclose(x[k], SM.SPEED * t[k] - rm.HEADER_DEFAULT_M, atol=0.3)
    assert "header there" in M["source"]["position"] and "header point" not in M["source"]["position"]


def test_gs3_header_distance_from_the_card_offset():
    """The header ahead of the front axle: the .fdl's axle-to-connection offset when it places the connection 1 to
    10 m ahead (negative), else the drawing default."""
    assert rm.gs3_header_m(-3.5) == pytest.approx(3.5)
    for v in (0.0, None, float("nan"), 2.0, -0.4, -25.0, "x"):
        assert rm.gs3_header_m(v) == rm.HEADER_DEFAULT_M


def test_the_app_reads_the_motion_of_the_three_raw_formats_only(cn1, gs3, tmp_path):
    import replay_view as rv
    for card, fmt in ((cn1, "cnh_cn1"), (gs3, "jd_gs3_rcd")):
        src = card["src"]
        assert src["format"] == fmt
        for other in ("jd_jdl", "isoxml", "point_export", None):
            assert rv.motion_source(other, src["input_root"], src["unit_ids"]) is None   # no such logs there
        assert rv.motion_source(fmt, None) is None
        assert rv.motion_source(fmt, str(tmp_path / "gone")) is None
    os.makedirs(tmp_path / "empty")
    assert rv.motion_source("cnh_cn1", str(tmp_path / "empty")) is None
    assert rv.motion_source("jd_gs3_rcd", str(tmp_path / "empty")) is None
    assert set(rv.MOTION_FORMATS) == set(rm.MOTION_FORMATS)
    # the caption's words
    assert rv.motion_files({"motion": {"source": rm.SOURCES["cnh_cn1"]}}) == "raw Case IH / New Holland card (.cn1)"
    assert rv.motion_files({"motion": {}}) == "raw .jdl logs"
    # the cache key: the card's task logs; the logs of another format are not counted
    assert rv.logs_signature(cn1["src"]["input_root"], "cnh_cn1")[0] == 4    # .tlo, .tlh, .tso, .tsh
    assert rv.logs_signature(cn1["src"]["input_root"], "jd_gs3_rcd")[0] == 0
    assert rv.logs_signature(gs3["src"]["input_root"], "jd_gs3_rcd")[0] == 2


def test_the_app_section_plays_the_motion_of_a_cn1_card(cn1, tmp_path, monkeypatch):
    """Through the app (AppTest): the synthetic .cn1 card opened and extracted, 'Play the harvest' opened: the player
    of the readings carries the motion read from the card, and the caption says what it was read from."""
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("OCED_WORKSPACE", str(tmp_path / "ws"))
    at = AppTest.from_file(os.path.join(ROOT, "app", "oced.py"), default_timeout=900)
    at.run()
    assert not at.exception, at.exception
    at.text_input(key="path_in").input(cn1["root"])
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
    assert pays and all((p_.get("motion") or {}).get("source", {}).get("format") == "cnh_cn1" for p_ in pays)
    assert any("raw Case IH / New Holland card (.cn1)" in (c.value or "") for c in at.caption)


# ------------------------------------------------------------------------------------------------ estimated turns
def _passes(n_pass=3, gap_s=25.0, sep=9.0, L=200.0):
    t, x, y, a = [], [], [], []
    T = 0.0
    for p in range(n_pass):
        xs = np.arange(0, L, 2.0) if p % 2 == 0 else np.arange(L - 2, -2, -2.0)
        for xx in xs:
            t.append(T)
            x.append(xx)
            y.append(p * sep)
            a.append(90.0 if p % 2 == 0 else 270.0)
            T += 1.0
        T += gap_s
    n = len(t)
    return np.array(t), np.array(x), np.array(y), np.array(a), np.full(n, 2.0), np.ones(n)


def test_a_u_turn_between_two_passes_is_estimated_along_both_passes():
    t, x, y, a, d, dur = _passes()
    E = rp.estimated_turns(t, x, y, a, d, dur)
    assert len(E) == 2 and all(q[5] is True for q in E)            # east then west: turns
    i, ta, tb, xs, ys, _ = E[0]
    assert (ta, tb) == (t[i], t[i + 1]) and ta == 99.0 and tb == 125.0
    assert (xs[0], ys[0]) == (x[i], y[i]) and (xs[-1], ys[-1]) == pytest.approx((x[i + 1], y[i + 1]))
    assert len(xs) == min(rp.EST_PTS[1], int(tb - ta) + 1)
    assert xs[1] > xs[0] and xs[-2] > xs[-1]                       # leaves east, arrives heading west
    assert 0.0 < xs.max() - 198.0 <= max(2 * 9.0, 15.0) / 4 + 0.01  # beyond the end, at most a quarter of the tangent
    assert np.all((ys >= -0.01) & (ys <= 9.01))
    steps = np.hypot(np.diff(xs), np.diff(ys))
    assert steps.max() / steps.min() < 1.05                         # spread evenly along the path


def test_a_gap_inside_a_pass_is_a_straight_line():
    t = np.r_[np.arange(0, 20.0), np.arange(30.0, 50.0)]
    x = 2.0 * t
    y = np.zeros(len(t))
    E = rp.estimated_turns(t, x, y, np.full(len(t), 90.0), np.full(len(t), 2.0), np.ones(len(t)))
    assert len(E) == 1
    _, ta, tb, xs, ys, turn = E[0]
    assert (ta, tb) == (19.0, 30.0) and np.allclose(ys, 0.0, atol=1e-9) and np.all(np.diff(xs) > 0)
    assert turn is False                                            # a gap inside a pass: a path, not a turn


def test_only_a_change_of_direction_of_at_least_turn_deg_is_a_turn():
    """Two passes driven the same way (east, then east again 9 m north): a path with no position, not a turn; a
    change just under EST_TURN_DEG is a path, at it a turn."""
    t = np.r_[np.arange(0, 20.0), np.arange(40.0, 60.0)]
    x = np.r_[2.0 * np.arange(20.0), 2.0 * np.arange(20.0) + 40.0]
    y = np.r_[np.zeros(20), np.full(20, 9.0)]
    E = rp.estimated_turns(t, x, y, np.full(40, 90.0), np.full(40, 2.0), np.ones(40))
    assert len(E) == 1 and E[0][5] is False
    for dd, want in ((rp.EST_TURN_DEG - 1.0, False), (rp.EST_TURN_DEG, True)):
        a = np.r_[np.full(20, 90.0), np.full(20, 90.0 + dd)]
        E = rp.estimated_turns(t, x, y, a, np.full(40, 2.0), np.ones(40))
        assert len(E) == 1 and E[0][5] is want


def test_no_turn_is_estimated_where_the_rule_says_none():
    t, x, y, a, d, dur = _passes(gap_s=rp.EST_TURN_MAX_S + 10)
    assert rp.estimated_turns(t, x, y, a, d, dur) == []               # too long (unloading, lunch)
    t, x, y, a, d, dur = _passes(gap_s=1.0)
    assert rp.estimated_turns(t, x, y, a, d, dur) == []               # no gap
    t = np.array([0.0, 1.0, 60.0, 61.0])
    x = np.array([0.0, 2.0, 2.5, 4.5])
    assert rp.estimated_turns(t, x, np.zeros(4), np.full(4, 90.0), np.full(4, 2.0), np.ones(4)) == []   # stood still
    x = np.array([0.0, 2.0, 2000.0, 2002.0])
    assert rp.estimated_turns(t, x, np.zeros(4), np.full(4, 90.0), np.full(4, 2.0), np.ones(4)) == []   # too far


def test_the_payload_carries_the_estimated_turns_of_a_point_file(tmp_path):
    """A point file with a clock and no position in the turns (tests/synthetic_replay: 25 s turns, a lunch and a
    pause of one combine too long for a turn): each combine carries its estimated turns, between its passes only;
    the readings are those of the file. Without a clock: no turn, and the payload says why."""
    from tests.synthetic_replay import make_two_at_once
    F = make_two_at_once(str(tmp_path / "clock"))
    P = rp.replay_payload(F["shp"], kind="import")
    assert P["basis"]["kind"] == "clock" and not P["est_turns"]["note"]
    by = {c["id"]: c for c in P["combines"]}
    n = {k: (c.get("est") or {}).get("n", 0) for k, c in by.items()}
    assert n == {"COMBINE-A": 5, "COMBINE-B": 6} and P["est_turns"]["n"] == 11   # 7 turns, less the lunch / pause
    E = by["COMBINE-A"]["est"]
    k = rp.decode_varint(E["k"], E["n"])
    tt = rp.decode_varint(E["t"], 2 * E["n"]).reshape(-1, 2) * 0.1
    assert np.all((tt[:, 1] - tt[:, 0] > rp.EST_GAP_S) & (tt[:, 1] - tt[:, 0] <= rp.EST_TURN_MAX_S))
    assert rp.decode_varint(E["u"], E["n"]).tolist() == [1] * E["n"] and E["n_turn"] == E["n"]   # U-turns
    assert P["est_turns"]["n_turn"] == 11 and P["est_turns"]["n_path"] == 0
    # the points, coded as the readings' columns: they run from the end of one pass to the start of the next
    lon = rp.decode_varint(E["lon"], int(k.sum())) * 1e-7 + P["center"][0]
    lat = rp.decode_varint(E["lat"], int(k.sum())) * 1e-7 + P["center"][1]
    assert np.all(np.isfinite(lon) & np.isfinite(lat)) and int(k.min()) >= rp.EST_PTS[0]
    assert P["bytes"] == sum(len(v) for c in P["combines"] for v in c["data"].values()) + P["est_turns"]["bytes"]
    assert P["est_turns"]["bytes"] == sum(rp._est_bytes(c["est"]) for c in P["combines"] if c.get("est"))
    for k in ("n", "n_shown", "data", "runs", "area_ac", "bu"):
        assert k in by["COMBINE-A"]
    F2 = make_two_at_once(str(tmp_path / "none"), time="none")
    P2 = rp.replay_payload(F2["shp"], kind="import")
    assert P2["est_turns"]["n"] == 0 and not any(c.get("est") for c in P2["combines"])
    assert "No clock" in P2["est_turns"]["note"] and "time of each reading" in P2["est_turns"]["note"]


def test_the_motion_takes_out_the_estimated_paths_of_the_combines_it_draws(tmp_path, monkeypatch):
    """add_motion with a motion that draws one of the two combines (replay_motion.motion_part replaced by a stub):
    that combine's estimated paths leave the payload (the player never draws them, estTurnAt), the other's stay,
    P['est_turns'] and P['bytes'] are counted again; the payload the app copied from (a shallow copy, with_motion)
    keeps its paths, as the fallback; without motion nothing changes."""
    from engine import replay_motion
    from tests.synthetic_replay import make_two_at_once
    F = make_two_at_once(str(tmp_path / "clock"))
    P = rp.replay_payload(F["shp"], kind="import")
    by = {c["id"]: c for c in P["combines"]}
    a, b = by["COMBINE-A"], by["COMBINE-B"]
    ea, eb = a["est"], b["est"]
    before = json.dumps(P, sort_keys=True, default=str)
    M = {"units": [{"kind": "combine", "num": a["num"]}, {"kind": "tractor", "num": b["num"]}],
         "t_end": 0.0, "active": []}
    monkeypatch.setattr(replay_motion, "motion_part", lambda *a_, **k_: M)
    Q = rp.add_motion(dict(P), "nowhere", units=[{}], log=lambda s_: None)
    qb = {c["id"]: c for c in Q["combines"]}
    assert "est" not in qb["COMBINE-A"] and qb["COMBINE-B"]["est"] is eb
    assert Q["est_turns"]["n"] == eb["n"] and Q["est_turns"]["n_turn"] == eb["n_turn"]
    assert Q["est_turns"]["n_path"] == eb["n"] - eb["n_turn"]
    assert Q["est_turns"]["bytes"] == rp._est_bytes(eb) == P["est_turns"]["bytes"] - rp._est_bytes(ea)
    assert Q["bytes"] == P["bytes"] - rp._est_bytes(ea)
    assert Q["bytes"] == Q["est_turns"]["bytes"] + sum(len(v) for c in Q["combines"] for v in c["data"].values())
    for k in ("n", "n_shown", "data", "runs", "area_ac", "bu", "num"):
        assert qb["COMBINE-A"][k] == a[k]                              # the readings are as they were
    assert json.dumps(P, sort_keys=True, default=str) == before and P["combines"][0].get("est")   # the fallback
    monkeypatch.setattr(replay_motion, "motion_part", lambda *a_, **k_: None)
    R = rp.add_motion(dict(P), "nowhere", units=[{}], log=lambda s_: None)
    assert "motion" not in R and R["est_turns"] == P["est_turns"] and R["combines"] is P["combines"]


def test_the_estimated_paths_count_in_the_size_budget(tmp_path):
    """A small max_bytes: the estimated paths are drawn every 2nd, 4th ... second until they fit EST_MAX_SHARE of
    it, and the readings get what they leave (thinned within it); the turns found stay the same."""
    from tests.synthetic_replay import make_two_at_once
    F = make_two_at_once(str(tmp_path / "clock"))
    P = rp.replay_payload(F["shp"], kind="import")
    cap = 6_000
    Q = rp.replay_payload(F["shp"], kind="import", max_bytes=cap)
    eb = Q["est_turns"]["bytes"]
    assert Q["est_turns"]["n"] == P["est_turns"]["n"] and Q["est_turns"]["step_s"] > P["est_turns"]["step_s"]
    assert eb < P["est_turns"]["bytes"] and (eb <= rp.EST_MAX_SHARE * cap or Q["est_turns"]["step_s"] >= 64)
    assert Q["thin"] > 1 and Q["bytes"] == eb + sum(len(v) for c in Q["combines"] for v in c["data"].values())
    assert Q["bytes"] - eb <= cap - eb or Q["thin"] >= 64


# ------------------------------------------------------------------------------------------------ the player (node)
def _player():
    with open(rp.PLAYER, encoding="utf-8") as fh:
        return fh.read()


def _js_function(h, name):
    i = h.index(f"function {name}(")
    j = h.index("\n}", i)
    return h[i:j + 2]


def _node(js):
    r = subprocess.run([NODE, "-e", js], capture_output=True, text=True, timeout=60, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.mark.skipif(not NODE, reason="node is not installed")
def test_the_player_puts_a_combine_without_motion_on_its_estimated_turn():
    """machineState: inside an estimated turn the combine is on the path, faint (est), not working, 'turn' set;
    outside it, the readings as before; a combine with logged motion never uses an estimated turn."""
    h = _player().replace("\r\n", "\n")

    def one(pat):
        return re.search(pat, h, re.M).group(0)
    js = ("\n".join([one(r"^const F_REC = .*$"), one(r"^const angLerp = .*$"), "const DEG = Math.PI / 180, K_GROUND = 1;",
                     "const P = { idle_gap_s: 45 };"] + [_js_function(h, n) for n in
                                                         ("tOf", "rOf", "poseAt", "estTurnAt", "estPose",
                                                          "machineState", "estLabel")]) + """
const E = { n: 1, ET: [10], EB: [30], EO: [0, 3], EX: [0, 10, 0], EY: [0, 10, 20], U: [1] };
const c = { idx: 0, n: 2, t: [10, 30], X: [0, 0], Y: [0, 20], dir: [90, 270], w: [9, 9], EST: E, mo: null };
const a = machineState(c, 15);            // a quarter into the turn: half way along its first segment, heading NE
const b = machineState(c, 9);             // before it: the reading
const m = Object.assign({}, c, { mo: { n: 0 } });
const d = estTurnAt(m, 20);               // with logged motion: no estimated turn
const p = machineState(Object.assign({}, c, { EST: Object.assign({}, E, { U: [0] }) }), 15);   // a path only
console.log(JSON.stringify([a.show, a.est, a.turn, a.working, a.X, a.Y, Math.round(a.a), !!b.turn, d, a.etu,
  p.etu, estLabel(a), estLabel(p)]));""")
    assert _node(js) == [True, True, 1, False, 5, 5, 45, False, -1, True, False, "estimated turn",
                         "estimated path (no position)"]


def test_the_player_says_the_turns_are_estimated_and_the_format_of_the_motion():
    h = _player()
    assert "Estimated turn" in h and "never used by the cleaning" in h and '"Turning (estimated)"' in h
    assert '"No position (estimated path)"' in h and "Estimated path, no position" in h
    assert "estimated turn" in h and "function drawEstTurn(" in h and "setLineDash([7, 6])" in h
    assert 'MO.source.format !== "jd_jdl"' in h and "esc(SRC.legend)" in h and "const posLi = SRC ?" in h


@pytest.mark.skipif(not NODE, reason="node is not installed")
def test_the_help_speaks_of_the_card_the_motion_was_read_from(cn1):
    """Help (the ? button) of a .cn1 card's motion: a record once a second read from the card, header up = the
    logging bit off; never the words of the .jdl logs (five times a second, area counting of the sections)."""
    import replay_view as rv
    from tests.test_replay_motion import _node as node_file, _panel_js      # a script file: too long for -e
    src = cn1["src"]
    P = rv.with_motion(rp.replay_payload(cn1["shp"], kind="import"),
                       rv.motion_source(src["format"], src["input_root"], src["unit_ids"]))
    hp = node_file(_panel_js(_player(), rp._clean_floats(P), "console.log(JSON.stringify(helpHtml()));"))
    assert "once a second" in hp and "Case IH / New Holland AFS Pro 700 card (.cn1)" in hp
    assert "logging bit off" in hp and "five times a second" not in hp and "5 Hz" not in hp
    assert "Not known from these logs" in hp
