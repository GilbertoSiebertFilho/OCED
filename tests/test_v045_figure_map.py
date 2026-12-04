# -*- coding: utf-8 -*-
"""0.4.5, step 5 (Plots): the small area's map follows the figure shown, display only, on synthetic data only (the
hand-made field of test_small_area_ground split into plots A and B, as test_v044_plot_edits). As SMS's query: strong
only the readings the cleaning kept whose whole strip in the clean file is inside, drawn whole; the cleaned map
average: its counted readings under the edge rule (clipped under 'clip', whole under 'full' and 'point'); grain /
ground as in 0.4.4. Every other reading near the plots is faint and its hover and card say why it does not count; the
chips and the caption name the strong readings and count them per plot; the hand edits of 0.4.4 keep their colours
and buttons; the figures do not change.

    python -m pytest -q tests/test_v045_figure_map.py
"""
from __future__ import annotations

import html as H
import json
import os
import sys

import numpy as np
import pandas as pd
import pytest
from shapely.geometry import Polygon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "app"))

from engine.clean import small_area as sa  # noqa: E402
from tests.test_v044_plot_edits import MAP_DEFS, _app_defs, files, fl, ids  # noqa: E402,F401 - fixtures

APP = os.path.join(ROOT, "app", "oced.py")
FIGS = (("ground", "clip"), ("sms", "clip"), ("cleaned", "clip"), ("cleaned", "full"), ("cleaned", "point"))


@pytest.fixture(scope="module")
def maps(files, ids):
    import replay_view
    import streamlit as st
    ns = _app_defs({"st": st, "sarea": sa, "np": np, "pd": pd, "html": H, "replay_view": replay_view, "sys": sys,
                    "json": json}, *MAP_DEFS)
    fn = ns["small_area_map_data"]
    fn = getattr(fn, "__wrapped__", fn)
    out = {"ns": ns, "pos": {v: i for i, v in enumerate(ids.tolist())}}
    for meth, rule in FIGS:
        out[(meth, rule)] = fn(files["fs"], 0.0, files["poly"], 0.0, rule, meth)
    ej = json.dumps({"A": {"remove": [ids[2]], "put_back": [ids[4]]}}, sort_keys=True)
    for meth in ("sms", "cleaned"):
        out[(meth, "edits")] = fn(files["fs"], 0.0, files["poly"], 0.0, "clip", meth, None, 0.0, ej)
    return out


def _who(maps, MD, c):
    """(plot, flagged row) of the card c of the map."""
    e = MD["cards"][c]["edit"]
    return e["poly"], maps["pos"][e["id"]]


def _strong(maps, MD):
    return {_who(maps, MD, q["c"]) for q in MD["parts"]}


def _entry(maps, MD, poly, row):
    """The card index, the card and the hover object (strip or part) of the reading `row` in plot `poly`."""
    for i, c in enumerate(MD["cards"]):
        e = c.get("edit") or {}
        if e.get("poly") == poly and maps["pos"].get(e.get("id")) == row:
            tip = next((s for s in MD["parts"] + MD["strips"] if s["c"] == i), None)
            return i, c, tip
    raise AssertionError((poly, row))


def _engine_counted(files, meth, rule):
    """What the engine counts per plot under the figure, as (plot, flagged row) of the map's readings."""
    M = sa.detail_of(files["fs"], files["poly"], rule, margin_m=10.0, method=meth)
    out = set()
    for p in M["polygons"]:
        D = M["ground_rows"][p["name"]]
        cl = M["cleaned_rows"][p["name"]]
        for j in range(len(D["idx"])):
            if D["src"][j] != "flagged":
                continue
            r = int(D["row"][j])
            ok = (bool(D["touch"][j]) if meth == "ground" else bool(D["sms_in"][j]) if meth == "sms" else r in cl)
            if ok:
                out.add((p["name"], r))
    return out, M


def test_the_map_follows_the_figure_shown(maps, files):
    """The strong readings are exactly those the engine counts in the figure shown; SMS's query differs from grain /
    ground (the 0.4.4 map drew grain / ground for every figure)."""
    for meth, rule in FIGS:
        MD = maps[(meth, rule)]
        want, _M = _engine_counted(files, meth, rule)
        assert _strong(maps, MD) == want, (meth, rule)
        assert MD["method"] == meth and MD["rule"] == rule
    # the readings of the field: 1..10 pass 1 in A (4, 5 removed by S5a), 11 crossing A's north edge, 12, 13 pass 2
    # across A and B (60 % / 40 %); SMS's query counts only the kept whole strips
    assert _strong(maps, maps[("sms", "clip")]) == {("A", r) for r in (1, 2, 3, 6, 7, 8, 9, 10)}
    assert _strong(maps, maps[("cleaned", "full")]) == _strong(maps, maps[("sms", "clip")])
    assert _strong(maps, maps[("cleaned", "clip")]) == ({("A", r) for r in (1, 2, 3, 6, 7, 8, 9, 10, 11, 12, 13)}
                                                         | {("B", 12), ("B", 13)})
    assert ({("A", r) for r in range(1, 14)} | {("B", 12), ("B", 13)}) == _strong(maps, maps[("ground", "clip")])
    assert maps[("ground", "clip")]["parts"] != maps[("sms", "clip")]["parts"]


def test_the_strong_part_is_the_figures(maps):
    """SMS's query (and the whole-strip and point rules) draw the whole strip strong; the clip rule its part inside
    the line; the faint strips of kept readings stay in their yield's colour, faint."""
    ns = maps["ns"]
    for key in (("sms", "clip"), ("cleaned", "full"), ("cleaned", "point")):
        MD = maps[key]
        for q in MD["parts"]:
            w = [s for s in MD["strips"] if s["c"] == q["c"]]
            assert w and abs(Polygon(w[0]["polygon"]).area - Polygon(q["polygon"]).area) < 1e-14, key
    MD = maps[("cleaned", "clip")]
    i, _c, _t = _entry(maps, MD, "A", 12)
    part = [q for q in MD["parts"] if q["c"] == i][0]
    whole = [s for s in MD["strips"] if s["c"] == i][0]
    assert Polygon(part["polygon"]).area == pytest.approx(0.6 * Polygon(whole["polygon"]).area, rel=1e-3)
    MS = maps[("sms", "clip")]
    i, _c, _t = _entry(maps, MS, "A", 12)
    assert not [q for q in MS["parts"] if q["c"] == i]
    s12 = [s for s in MS["strips"] if s["c"] == i][0]
    assert s12["rgb"][3] <= ns["SA_STRIP_ALPHA"] and s12["line"] == ns["SA_LINE"][""]


def test_each_faint_reading_says_why(maps):
    """The hover (shl / sh) and a line of the card under the figure: counted or why not."""
    MS = maps[("sms", "clip")]
    _i, c1, t1 = _entry(maps, MS, "A", 1)
    assert t1["shl"] == "SMS's query of A" and t1["sh"] == "counted · 2.47 bu"
    assert c1["sa_rows"][0] == {"label": "SMS's query of A",
                                "text": "counted: its whole strip in the clean file inside A · 2.47 bu"}
    # grain / ground's lines follow, marked as its own (0.4.4's words after 'Grain / ground · ')
    assert [r["label"] for r in c1["sa_rows"][1:]] == ["Grain / ground · inside A", "Grain / ground · area inside",
                                                       "Grain / ground · part of A"]
    _i, c4, t4 = _entry(maps, MS, "A", 4)
    assert t4["sh"] == "not counted: removed by the cleaning (S5a)"
    assert c4["sa_rows"][0]["text"] == "not counted: removed by the cleaning (S5a)"
    _i, c12, t12 = _entry(maps, MS, "A", 12)
    assert t12["sh"] == "not counted: its clean strip is not whole inside"
    assert c12["sa_rows"][0]["text"] == ("not counted: its strip in the clean file is not whole inside A (60.00 % "
                                         "inside)")
    _i, c0, t0 = _entry(maps, MS, "A", 0)
    assert c0["sa_rows"][0]["text"] == "not counted: its strip in the clean file is outside A"
    _i, cf, _t = _entry(maps, maps[("cleaned", "full")], "A", 11)
    assert cf["sa_rows"][0]["text"] == ("not counted: its strip in the clean file is not whole inside A (50.00 % "
                                        "inside) (edge rule: the whole strip inside)")
    _i, cc, tc = _entry(maps, maps[("cleaned", "clip")], "A", 12)
    assert tc["shl"] == "Cleaned map average of A" and tc["sh"] == "counted · 0.74 bu"
    assert cc["sa_rows"][0]["text"] == "counted: 60.00 % of its strip in the clean file inside A · 0.74 bu"
    # grain / ground: the hover and the card of 0.4.4
    _i, cg, tg = _entry(maps, maps[("ground", "clip")], "A", 12)
    assert tg["shl"] == "Inside A" and cg["sa_rows"][0]["label"] == "Inside A"
    assert not any(r["label"].startswith(("SMS's", "Cleaned", "Grain / ground")) for r in cg["sa_rows"])
    # a reading that does not count in SMS's query: its grain / ground lines cannot read as the figure's
    assert [r["label"] for r in c12["sa_rows"]] == ["SMS's query of A", "Grain / ground · inside A",
                                                    "Grain / ground · area inside", "Grain / ground · part of A"]


def test_the_chips_and_the_caption_name_the_strong_readings(maps):
    ns = maps["ns"]
    MS = maps[("sms", "clip")]
    assert MS["plot_counts"] == [("A", 8, 8), ("B", 0, 0)] and MS["n_strong"] == 8 and MS["n_faint"] == 4
    leg = H.unescape(ns["sa_state_legend"](MS))
    assert ("Strong: counted in SMS's query, the readings the cleaning kept whose whole strip in the clean file is "
            "inside (8)") in leg
    assert "Faint: kept by the cleaning, not counted in SMS's query (4)" in leg
    cap = ns["small_area_map_caption"](MS)
    assert cap.startswith("Each reading's strip as the clean file has it")
    assert "The map follows the figure shown (SMS's query)" in cap and "Readings counted per plot: A 8, B 0." in cap
    assert "whether SMS's query counts it (and why not)" in cap and "logged twice" not in cap
    # the cleaned map average counts the reading logged twice twice; the map draws it once and says so
    MC = maps[("cleaned", "clip")]
    assert MC["plot_counts"] == [("A", 11, 12), ("B", 2, 3)]
    cap = ns["small_area_map_caption"](MC)
    assert "A 11 (of the 12 its figure counts), B 2 (of the 3 its figure counts)." in cap
    assert "a reading logged twice is drawn once, and the map shows at most 6,000 readings" in cap
    assert "(edge rule: clipped by the line)" in ns["sa_state_legend"](MC)
    assert "drawn whole (edge rule)" in ns["sa_state_legend"](maps[("cleaned", "point")])
    MG = maps[("ground", "clip")]
    assert MG["plot_counts"] == [("A", 13, 13), ("B", 2, 2)]
    leg = ns["sa_state_legend"](MG)
    assert "Strong: counted in grain / ground" in leg and "Faint:" not in leg
    cap = ns["small_area_map_caption"](MG)
    assert cap.startswith("Each reading's strip as logged") and "Grain / ground counts every one of them." in cap
    assert "Readings counted per plot: A 13, B 2." in cap
    # a 0.3.6 record: the caption of before, no figure line
    assert "The map follows" not in ns["small_area_map_caption"](MG, legacy=True)
    # the colour scale: the readings the figure counts
    assert (MS["lo"], MS["hi"]) == (100.0, 100.0) and MG["lo"] == 0.0


def test_the_hand_edits_are_drawn_under_every_figure(maps):
    """0.4.4's edits keep their colours and buttons: removed from A by hand (row 2) is faint, no part, Undo; put back
    in A (row 4, its clean strip whole inside A) is strong under SMS's query and the cleaned map average."""
    ns = maps["ns"]
    for meth in ("sms", "cleaned"):
        MD = maps[(meth, "edits")]
        i2, c2, t2 = _entry(maps, MD, "A", 2)
        assert not [q for q in MD["parts"] if q["c"] == i2]
        assert all(s["line"] == ns["SA_LINE"]["plot_removed"] for s in MD["strips"] if s["c"] == i2)
        assert t2["sh"] == "not counted: removed from A by hand"
        assert c2["sa_rows"][0]["label"] == "By hand"
        assert c2["sa_rows"][1]["text"] == "not counted: removed from A by hand"
        assert c2["edit"]["hand"] == "removed" and not c2["edit"]["remove"]
        i4, c4, t4 = _entry(maps, MD, "A", 4)
        assert [q for q in MD["parts"] if q["c"] == i4][0]["rgb"] != ns["SA_PART_GREY"]
        assert all(s["line"] == ns["SA_LINE"]["plot_back"] for s in MD["strips"] if s["c"] == i4)
        assert t4["sh"] == "put back, counted · 0.00 bu"
        assert c4["sa_rows"][0]["label"] == "By hand"
        assert c4["sa_rows"][1]["text"].startswith("put back by hand, counted: ")
        assert c4["edit"]["hand"] == "put_back"
        assert MD["n_plot_removed"] == 1 and MD["n_plot_back"] == 1
        assert "put back in a plot by hand here, where its strip counts" in ns["small_area_map_caption"](MD)
    assert maps[("sms", "edits")]["plot_counts"][0] == ("A", 8, 8)


def test_display_only(maps, files):
    """The figures under the map are those of the measure, whatever the figure drawn; the app passes the figure the
    plots were measured with and names it in the map's title."""
    sums = {tuple(maps[k]["sums"]) for k in (("ground", "clip"), ("sms", "clip"), ("cleaned", "clip"))}
    assert len(sums) == 1
    _w, M = _engine_counted(files, "sms", "clip")
    assert [p["sms"]["readings"] for p in M["polygons"]] == [b for _n, _a, b in maps[("sms", "clip")]["plot_counts"]]
    src = open(APP, encoding="utf-8").read()
    i = src.index("def small_area_map(")
    body = src[i:src.index("\ndef ", i + 10)]
    assert "sarea.method_key(SA.get(\"method\") or sarea.DEFAULT_METHOD)" in body
    assert "MD['fig_words']" in body


def test_step_5_says_when_step_1_has_another_figure(maps):
    """Gilberto's case: Figure changed to SMS's query in step 1, step 5 opened without Measure. The table and the map
    show what was measured, and step 5 says so above them; no notice when step 1 agrees, or for a 0.3.6 record."""
    ns = _app_defs({"sarea": sa}, "sa_figure_notice")
    note = ns["sa_figure_notice"]
    SA = {"method": "ground", "rule": "clip", "interior_m": 0.0}
    P1 = {"method": "sms", "rule": "clip", "interior": 0.0, "cv": 0.0}
    # 0.4.6: what was measured first, then what step 1 has now, each choice in quotes
    assert note(P1, SA) == ("The table and the map below are the plots as they were measured, with the figure 'grain "
                            "/ ground'. Step 1 now has the figure 'as SMS's query': press Measure to measure the plots "
                            "with it.")
    assert note(dict(P1, method="ground"), SA) is None
    assert note(dict(P1, method="grain"), SA) is None                        # an alias of the same figure
    t = note(dict(P1, method="ground", rule="full", interior=10.0), SA)
    assert t == (f"The table and the map below are the plots as they were measured, with the edge rule "
                 f"'{sa.EDGE_RULES['clip']}' and no interior cut. Step 1 now has the edge rule "
                 f"'{sa.EDGE_RULES['full']}' and an interior cut of 10.00 m: press Measure to measure the plots with "
                 "them.")
    assert note(P1, {"rule": "clip"}) is None and note(P1, None) is None      # 0.3.6 (no figure) / none measured
    # the calibration CV, to two decimals, beside the figure, the edge rule and the interior cut
    P0 = dict(P1, method="ground")
    assert note(dict(P0, cv=3.5), dict(SA, cv_pct=3.5)) is None
    assert note(dict(P0, cv=3.501), dict(SA, cv_pct=3.5)) is None                       # the same to two decimals
    assert note(dict(P0, cv=4.25), dict(SA, cv_pct=3.5)) == (
        "The table and the map below are the plots as they were measured, with a calibration CV of 3.50 %. Step 1 now "
        "has a calibration CV of 4.25 %: press Measure to measure the plots with it.")
    assert note(dict(P0, cv=2.0), SA).startswith("The table and the map below are the plots as they were measured, "
                                                 "with no calibration CV. Step 1 now has a calibration CV of 2.00 %:")
    assert note(dict(P1, cv=0.0), dict(SA, cv_pct=1.0)).startswith(
        "The table and the map below are the plots as they were measured, with the figure 'grain / ground' and a "
        "calibration CV of 1.00 %. Step 1 now has the figure 'as SMS's query' and no calibration CV:")
    src = open(APP, encoding="utf-8").read()
    i = src.index("def small_area_box(")
    body = src[i:src.index("\ndef ", i + 10)]
    a, b, c = (body.index("sa_figure_notice(P1, SA)"), body.index("small_area_figures(SA, k, R)"),
               body.index("small_area_map(C, SA"))
    assert a < b < c and "st.warning(note_" in body


@pytest.fixture(scope="module")
def extra(maps, files, fl, tmp_path_factory):
    """Two more synthetic cases: row 7 narrowed by Optimize Swath Widths (Swath_Scl 0.5: 50 bu/ac in the clean file,
    100 as logged), and the single plot P with the decoded file's reading the import left out (3 bu/ac at x 20 m,
    y 30 m), measured through a stand-in of small_area.detail_of that passes the decoded readings."""
    from tests import test_small_area_ground as T
    d = tmp_path_factory.mktemp("v045x")
    f2 = fl.copy()
    f2.loc[7, "Swath_Scl"] = 0.5
    fs2 = str(d / "syn_scl.shp")
    f2.to_file(fs2, engine="pyogrio")
    fn = maps["ns"]["small_area_map_data"]
    fn = getattr(fn, "__wrapped__", fn)
    out = {"scl": {m: fn(fs2, 0.0, files["poly"], 0.0, "clip", m) for m in ("ground", "sms", "cleaned")}}
    DV, note = sa.decoded_values(T._decoded(str(d / "x_decoded.shp")), T.IMPORT_REC)
    assert note is None

    class _SA:
        def __getattr__(self, n):
            return getattr(sa, n)

        @staticmethod
        def detail_of(flagged_path, polygons_path, rule="clip", margin_m=10.0, method=None, decoded=None,
                      interior_m=0.0, cv_pct=None, plot_edits=None):
            return sa.measure_all(T._flagged(), T._polys(), rule, method, decoded=DV, interior_m=interior_m,
                                  detail_margin_m=margin_m, plot_edits=plot_edits)
    import replay_view
    import streamlit as st
    ns2 = _app_defs({"st": st, "sarea": _SA(), "np": np, "pd": pd, "html": H, "replay_view": replay_view, "sys": sys,
                     "json": json}, *MAP_DEFS)
    fn2 = ns2["small_area_map_data"]
    fn2 = getattr(fn2, "__wrapped__", fn2)
    out["dec"] = {m: fn2(files["fs"], 0.0, files["poly"], 0.0, "clip", m) for m in ("ground", "sms", "cleaned")}
    out["interior"] = fn(files["fs"], 0.0, files["poly"], 0.0, "clip", "sms", None, 15.0)
    return out


def test_the_colour_is_the_yield_the_figure_counts(maps, extra):
    """Under SMS's query and the cleaned map average a narrowed reading is coloured and labelled with its yield in the
    clean file (x Swath_Scl), the colour scale counts it so, and its card gives both; grain / ground as logged."""
    ns = maps["ns"]
    unit = ns["ATTR_INFO"][ns["SA_YIELD"]][1]
    for m in ("sms", "cleaned"):
        MD = extra["scl"][m]
        _i, c7, t7 = _entry(maps, MD, "A", 7)
        assert t7["v"] == ns["fmt_value"](50.0, unit), m
        _i, _c6, t6 = _entry(maps, MD, "A", 6)
        assert t6["v"] == ns["fmt_value"](100.0, unit)
        assert c7["sa_rows"][0]["text"].endswith(" · its dry yield in the clean file 50.00 bu/ac (100.00 bu/ac as "
                                                 "logged x Swath_Scl)"), m
        assert "Swath_Scl" not in _c6["sa_rows"][0]["text"]
        assert MD["lo"] < 100.0 and MD["hi"] == 100.0
    i7 = _entry(maps, extra["scl"]["sms"], "A", 7)[0]
    i6 = _entry(maps, extra["scl"]["sms"], "A", 6)[0]
    col = {i: [q["rgb"] for q in extra["scl"]["sms"]["parts"] if q["c"] == i][0] for i in (i6, i7)}
    assert col[i6] != col[i7]
    _i, _c, tg = _entry(maps, extra["scl"]["ground"], "A", 7)
    assert tg["v"] == ns["fmt_value"](100.0, unit)
    assert "x Swath_Scl" in ns["small_area_map_caption"](extra["scl"]["sms"])


def test_a_reading_the_import_left_out(extra):
    """The decoded file's reading the import left out: under SMS's query and the cleaned map average it has no strong
    part, it is drawn as logged and its hover and card say 'left out by the import'; grain / ground counts it."""
    def left(MD):
        i = next(i for i, c in enumerate(MD["cards"]) if str((c.get("edit") or {}).get("id", "")).startswith(
            sa.HAND_LEFT_OUT))
        return i, MD["cards"][i], [s for s in MD["strips"] if s["c"] == i], [q for q in MD["parts"] if q["c"] == i]
    ig, _cg, sg, pg = left(extra["dec"]["ground"])
    assert pg and sg and sg[0]["v"].startswith("3.00")
    for m, w in (("sms", "SMS's query of P"), ("cleaned", "Cleaned map average of P")):
        i, c, s, q = left(extra["dec"][m])
        assert not q and s, m
        assert s[0]["shl"] == w and s[0]["sh"] == "not counted: left out by the import"
        assert c["sa_rows"][0] == {"label": w, "text": "not counted: left out by the import: not in the clean file"}
        assert s[0]["polygon"] == sg[0]["polygon"]                     # drawn as logged
        assert s[0]["v"].startswith("3.00")
    # SMS's query of P: the kept whole strips (pass 1's eight, pass 2's two and the one logged twice: drawn once), not
    # the reading the import left out
    assert extra["dec"]["sms"]["plot_counts"] == [("P", 10, 11)]


def test_the_plot_lines_say_the_figure_shown(maps):
    """A plot line's hover and card lead with the figure shown (its bu/ac and readings) under SMS's query and the
    cleaned map average; grain / ground's line is that of 0.4.4."""
    tip = _app_defs({}, "SA_TIP_MORE")["SA_TIP_MORE"]
    assert '<span style="display:none;display:{fd}"><br><b>{fl}</b>: {fg}</span>' in tip
    assert "<b>{nrl}</b>: {nr}" in tip and "<b>Readings</b>" not in tip    # grain / ground's count, labelled
    MS = maps[("sms", "clip")]
    LA = [x for x in MS["lines"] if x["plot"] == "A"]
    assert LA and all(x["fd"] == "inline" and x["fl"] == "SMS's query" and x["fg"] == "100.00 bu/ac · 8 readings"
                      and x["nr"] == "13" and x["nrl"] == "Grain / ground readings" for x in LA)
    card = MS["cards"][LA[0]["c"]]
    assert card["lines"][0].startswith("SMS's query: 8 readings, ") and card["lines"][0].endswith(" = 100.00 bu/ac")
    assert " ac (" in card["lines"][0] and "ft²" in card["lines"][0]
    MC = maps[("cleaned", "clip")]
    LC = [x for x in MC["lines"] if x["plot"] == "A"]
    assert LC[0]["fl"] == "Cleaned map average" and LC[0]["fg"].endswith(" · 12 readings")
    assert MC["cards"][LC[0]["c"]]["lines"][0].startswith("cleaned map average: 12 readings")
    MG = maps[("ground", "clip")]
    LG = [x for x in MG["lines"] if x["plot"] == "A"]
    assert LC[0]["nrl"] == "Grain / ground readings" and LG[0]["nrl"] == "Readings"
    assert "fd" not in LG[0] and MG["cards"][LG[0]["c"]]["lines"][0].startswith("A: grain ")
    assert MG["cards"][LG[0]["c"]]["lines"][1].startswith("cleaned map average: ")


def test_an_interior_cut(maps, extra):
    """interior 15 m: plot A loses 15 m off each end (y 15 to 85 m); SMS's query counts only the kept strips whole
    inside that (rows 3, 6, 7, 8); row 2 (y 10 to 20 m) crosses the cut line, row 1 (y 0 to 10 m) is outside it."""
    MD = extra["interior"]
    assert _strong(maps, MD) == {("A", r) for r in (3, 6, 7, 8)}
    assert MD["plot_counts"][0] == ("A", 4, 4)
    assert _entry(maps, MD, "A", 2)[1]["sa_rows"][0]["text"] == ("not counted: its strip in the clean file is not "
                                                                 "whole inside A (50.00 % inside)")
    assert _entry(maps, MD, "A", 1)[1]["sa_rows"][0]["text"] == "not counted: its strip in the clean file is outside A"
