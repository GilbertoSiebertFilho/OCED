# -*- coding: utf-8 -*-
"""0.4.4, step 5 (Plots): readings removed from a plot or put back in it by hand, only the plots measured again, on
synthetic data only (the hand-made field of test_small_area_ground, split into two adjacent plots A and B). A
reading removed leaves every figure of its plot alone (grain / ground with the ground its strip alone covered, the
cleaned map average, SMS's query); a reading the cleaning removed and put back counts in the cleaned map average and
SMS's query, never changes grain / ground; Undo and clearing a plot give the measure of before byte for byte; without
a hand edit the CSV and the record are those of 0.4.3; the edits are written in the CSV (three columns at its end),
the record and the report, kept with the work and measured again with the file; the small area's map draws them in
the replay's colours of the edits by hand and its card has the buttons; the hover of the maps is the replay card's
light card.

    python -m pytest -q tests/test_v044_plot_edits.py
"""
from __future__ import annotations

import ast
import html as H
import json
import os
import re
import sys
import zipfile

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
from shapely.geometry import box

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "app"))

from engine import run as er  # noqa: E402
from engine import works as ew  # noqa: E402
from engine.clean import small_area as sa  # noqa: E402
from tests import test_small_area_ground as T  # noqa: E402

APP = os.path.join(ROOT, "app", "oced.py")
PLAYER = os.path.join(ROOT, "engine", "replay_player.html")
AC = 100.0 / 4046.8564224               # one 10 m x 10 m strip, in acres
MAP_DEFS = ("small_area_map_data", "SA_MAP_MARGIN_M", "SA_MAP_MAX", "SA_FILL", "SA_LINE", "SA_YIELD", "SA_STRIP_ALPHA",
            "ATTR_INFO", "rgba_of", "fmt_value", "SA_GREY", "SA_GREY_RGB", "SA_PART_GREY", "SA_FT2_PER_AC",
            "SA_NO_SPEED", "sa_replay_cards", "sa_reading_card", "_sa_n", "_sa_cap", "sa_card_html", "sa_state_legend",
            "small_area_map_caption", "sa_edit_of", "SA_BACK_GROUND", "sa_put_back_text")


def _app_defs(ns, *names):
    """Functions and module-level constants of app/oced.py by name, run into `ns`, without running the page."""
    tree = ast.parse(open(APP, encoding="utf-8").read())
    nodes = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name in names)
             or (isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
                 and n.targets[0].id in names)]
    exec(compile(ast.Module(nodes, []), APP, "exec"), ns)
    return ns


def _polys():
    """A (x 0..56 m) and B (x 56..100 m): pass 1 (x 45..55 m, two no-grain readings removed by S5a) lies in A; pass 2
    (x 50..60 m) is in both, 60 % in A."""
    return gpd.GeoDataFrame({"name": ["A", "B"]}, geometry=[box(T.X0, T.Y0, T.X0 + 56, T.Y0 + 100),
                                                            box(T.X0 + 56, T.Y0, T.X0 + 100, T.Y0 + 100)], crs=T.CRS)


@pytest.fixture(scope="module")
def fl():
    return T._flagged()


@pytest.fixture(scope="module")
def ids(fl):
    """The id of each row of the flagged file (what Edit points names a reading by) and the rows of the hand-made
    field: 1..10 pass 1 (4 and 5 removed by S5a, no grain), 11 straddling the north edge, 12, 13 pass 2 (13 logged
    twice)."""
    return sa.flagged_ids(fl)


def _m(fl, E=None, polys=None, **kw):
    return sa.measure_all(fl, _polys() if polys is None else polys, "clip", kw.pop("method", "ground"),
                          plot_edits=E, **kw)


def _by(M):
    return {p["name"]: p for p in M["polygons"]}


def _figs(p):
    return {"kept": p["kept"], "raw": p["raw"], "sms": p["sms"], "ground": {k: v for k, v in p["ground"].items()}}


# ------------------------------------------------------------------------------------------------ the engine
def test_the_ids_are_the_keys_edit_points_uses(fl, ids):
    from engine.clean import manual_edits as me
    keys, info = me.flagged_keys(fl)
    assert len(ids) == len(fl) == len(set(ids.tolist()))                # one per reading
    assert info["n_shared"] == 0 and ids.tolist() == list(keys)          # here every key is a reading's own
    assert ids[1] == "C1|d1|2|2026-09-01 10:00:01|"
    # a key several readings share (no column tells them apart) is made one per reading, in row order
    assert sa._unique_ids(["a", "b", "a", "c", "a"]).tolist() == ["a #1", "b", "a #2", "c", "a #3"]
    # a file that gives no key: the row
    assert sa.flagged_ids(pd.DataFrame({"v": [1, 2]})).tolist() == ["row 0", "row 1"]


def test_a_reading_removed_leaves_only_its_plot(fl, ids):
    """Row 2 (kept, 100 bu/ac, a whole 10 m x 10 m strip in A) removed from A: A loses one reading, its grain
    (100 x 0.0247 ac) and the ground its strip alone covered (all of it); B does not change at all."""
    M0, M1 = _by(_m(fl)), _by(_m(fl, {"A": {"remove": [ids[2]]}}))
    a0, a1 = M0["A"], M1["A"]
    assert a1["kept"]["readings"] == a0["kept"]["readings"] - 1
    assert a1["kept"]["total_dry_bu"] == pytest.approx(a0["kept"]["total_dry_bu"] - 100 * AC)
    assert a1["ground"]["readings"] == a0["ground"]["readings"] - 1
    assert a1["ground"]["grain_bu"] == pytest.approx(a0["ground"]["grain_bu"] - 100 * AC)
    assert a1["ground"]["ground_ac"] == pytest.approx(a0["ground"]["ground_ac"] - AC)
    assert a1["ground"]["dry_yield_bu_ac"] == pytest.approx(a1["ground"]["grain_bu"] / a1["ground"]["ground_ac"])
    assert a1["sms"]["readings"] == a0["sms"]["readings"] - 1
    assert a1["raw"] == a0["raw"]                                        # the readings as imported: not edited
    assert _figs(M1["B"]) == _figs(M0["B"])                              # the other plot: exactly as before
    assert "hand" not in M1["B"] and a1["hand"] == {"removed": [ids[2]], "put_back": [], "not_applied": []}
    assert a1["figure"] == a1["ground"]["dry_yield_bu_ac"]


def test_a_reading_removed_where_strips_overlap_keeps_the_ground_counted_once(fl, ids):
    """Pass 2's reading at y 80 (x 50..60, 50 bu/ac) overlaps pass 1 (x 45..55) by 5 m: removed from the one plot P
    (0..100 m) it takes away its grain and only the ground its strip alone covered (x 55..60, 50 m2)."""
    P = T._polys()
    r = int(np.flatnonzero((fl["Time"] == "2026-09-01 10:01:01").to_numpy())[0])
    g0 = _by(_m(fl, polys=P))["P"]["ground"]
    g1 = _by(_m(fl, {"P": {"remove": [ids[r]]}}, polys=P))["P"]["ground"]
    assert g1["grain_bu"] == pytest.approx(g0["grain_bu"] - 50 * AC)
    assert g1["ground_ac"] == pytest.approx(g0["ground_ac"] - AC / 2)


def test_put_back_counts_in_the_cleaned_map_and_sms_not_in_grain_ground(fl, ids):
    """Row 4 (no grain, removed by S5a, whole strip in A) put back in A: the cleaned map average and SMS's query count
    it (one reading more, its 0 bu/ac on its clean strip), grain / ground does not change at all."""
    M0, M1 = _by(_m(fl)), _by(_m(fl, {"A": {"put_back": [ids[4]]}}))
    a0, a1 = M0["A"], M1["A"]
    assert a1["kept"]["readings"] == a0["kept"]["readings"] + 1
    assert a1["kept"]["area_ac"] == pytest.approx(a0["kept"]["area_ac"] + AC)
    assert a1["kept"]["total_dry_bu"] == pytest.approx(a0["kept"]["total_dry_bu"])
    assert a1["sms"]["readings"] == a0["sms"]["readings"] + 1
    assert a1["ground"] == a0["ground"]                                   # grain / ground: nothing changes
    assert _figs(M1["B"]) == _figs(M0["B"])
    assert a1["hand"]["put_back"] == [ids[4]]
    # each figure as the method chosen: the cleaned map average and SMS's query move, grain / ground does not
    for meth in ("cleaned", "sms", "ground"):
        f0 = _by(_m(fl, method=meth))["A"]["figure"]
        f1 = _by(_m(fl, {"A": {"put_back": [ids[4]]}}, method=meth))["A"]["figure"]
        assert (f1 == f0) == (meth == "ground"), meth


def test_each_figure_loses_a_removed_reading(fl, ids):
    """Rows 2 (kept, 100 bu/ac) and 5 (no grain, removed by S5a) removed from A: grain / ground loses both, the
    cleaned map average and SMS's query lose row 2 (row 5 was not in them); SMS's query of A keeps 100 bu/ac, as
    every reading it counts there is 100 bu/ac."""
    p0, p1 = _by(_m(fl))["A"], _by(_m(fl, {"A": {"remove": [ids[2], ids[5]]}}))["A"]
    assert p1["ground"]["readings"] == p0["ground"]["readings"] - 2
    assert p1["ground"]["grain_bu"] == pytest.approx(p0["ground"]["grain_bu"] - 100 * AC)
    assert p1["ground"]["ground_ac"] == pytest.approx(p0["ground"]["ground_ac"] - 2 * AC)
    assert p1["kept"]["readings"] == p0["kept"]["readings"] - 1
    assert p1["sms"]["readings"] == p0["sms"]["readings"] - 1
    assert p1["sms"]["total_dry_bu"] == pytest.approx(p0["sms"]["total_dry_bu"] - 100 * AC)
    for meth in ("ground", "cleaned", "sms"):
        f0 = _by(_m(fl, method=meth))["A"]["figure"]
        f1 = _by(_m(fl, {"A": {"remove": [ids[2], ids[5]]}}, method=meth))["A"]["figure"]
        assert (f1 != f0) == (meth != "sms"), meth


def test_the_rows_say_the_hand_edit(fl, ids):
    M = _m(fl, {"A": {"remove": [ids[2]], "put_back": [ids[4]]}}, detail_margin_m=10.0)
    G = M["ground_rows"]["A"]
    j2 = int(np.flatnonzero(G["row"] == 2)[0])
    j4 = int(np.flatnonzero(G["row"] == 4)[0])
    assert sa.hand_of(G, j2) == "removed" and G["part"][j2] is None and G["grain"][j2] == 0 and G["ground_ac"][j2] == 0
    assert bool(G["touch"][j2]) and G["share"][j2] == pytest.approx(1.0)          # still where it is
    assert sa.hand_of(G, j4) == "put_back" and G["part"][j4] is not None
    assert sa.hand_of(M["ground_rows"]["B"], 0) == ""
    D = M["readings"]["A"]
    k2 = int(np.flatnonzero(D["idx"] == 2)[0])
    k4 = int(np.flatnonzero(D["idx"] == 4)[0])
    assert D["why"][k2] == "plot_removed" and not D["counted"][k2] and D["hand"][k2] == "removed"
    assert D["counted"][k4] and D["hand"][k4] == "put_back"
    # the texts of the map's hover and card
    hv = sa.ground_hover_fields(G, j2, "A")
    assert hv["shl"] == "Removed by hand from A" and hv["sh"] == "100.00 % of its strip inside · not counted"
    assert "put back in A by hand" in sa.ground_hover_fields(G, j4, "A")["st"]
    L = sa.ground_card_text(G, j2, "A", M["cleaned_rows"]["A"])
    assert any(x.startswith("Removed by hand from A (step 5)") for x in L)
    assert "Grain counted: none (removed by hand from this plot) · its part of the ground: none" in L
    assert "SMS's query and the cleaned map average: removed by hand from this plot: not counted" in L
    L4 = sa.ground_card_text(G, j4, "A", M["cleaned_rows"]["A"])
    assert any(x.startswith("Put back in A by hand (step 5)") for x in L4)
    assert "SMS's query: whole strip inside: counted" in L4 and any(x.startswith("Cleaned map average: ") and
                                                                      "not counted" not in x for x in L4)
    # the replay's small area line: a reading removed from its plot counts most nowhere there
    assert ("flagged", 2) not in sa.counts_most(M) and ("flagged", 4) in sa.counts_most(M)


def test_what_is_not_applied_is_said(fl, ids):
    E = {"A": {"remove": ["no such reading"], "put_back": [ids[3], ids[2]]}, "Z": {"remove": [ids[2]]}}
    M = _m(fl, E)
    Hh = _by(M)["A"]["hand"]
    why = {x["id"]: x["why"] for x in Hh["not_applied"]}
    assert Hh["removed"] == [] and Hh["put_back"] == []
    assert why == {"no such reading": sa.HAND_WHY["gone"], ids[3]: sa.HAND_WHY["kept"], ids[2]: sa.HAND_WHY["kept"]}
    assert _figs(_by(M)["A"]) == _figs(_by(_m(fl))["A"])                 # nothing applied: nothing changes
    notes = " ".join(M["ground_notes"])
    assert "Z: no plot of this name in the plot boundary: its 1 hand edit(s) not applied" in notes
    assert "A: 3 hand edit(s) not applied" in notes
    # a reading of plot A removed from plot B (its strip has no part in B): not applied there
    Hb = _by(_m(fl, {"B": {"remove": [ids[2]]}}))["B"]["hand"]
    assert Hb["not_applied"] == [{"id": ids[2], "edit": "remove", "why": sa.HAND_WHY["outside"]}]


def _q(x0, x1, name="Q"):
    """One plot holding part of rows 4 and 5 (pass 1, removed by S5a, their strips x 45..55 m, y 30..40 and 40..50):
    x x0..x1, y 30..50 m."""
    return gpd.GeoDataFrame({"name": [name]}, geometry=[box(T.X0 + x0, T.Y0 + 30, T.X0 + x1, T.Y0 + 50)], crs=T.CRS)


def test_put_back_counts_only_where_its_clean_strip_counts(fl, ids):
    """Row 4 put back in Q (x 49..56: 70 % of its strip inside, its point (50, 40) inside): the cleaned map average
    counts it under 'clip' and 'point'; SMS's query does not (its strip is not whole inside), so SMS's figure stays as
    it was; under 'full' it counts in neither figure: not applied, and its rows say what the cleaning did. In R (x
    40..49.5: its point outside) under 'point': not applied either."""
    E = {"Q": {"put_back": [ids[4]]}}
    for rule, in_cl in (("clip", True), ("point", True), ("full", False)):
        M0 = sa.measure_all(fl, _q(49, 56), rule, "sms")
        M1 = sa.measure_all(fl, _q(49, 56), rule, "sms", plot_edits=E, detail_margin_m=10.0)
        q0, q1 = M0["polygons"][0], M1["polygons"][0]
        assert q1["sms"]["readings"] == q0["sms"]["readings"] == 0, rule      # SMS's query: not whole inside
        assert q1["figure"] == q0["figure"] and q1["ground"] == q0["ground"], rule
        D = M1["readings"]["Q"]
        k = int(np.flatnonzero(D["idx"] == 4)[0])
        assert not D["back_whole"][k] and bool(D["back_in"][k]) == in_cl, rule
        G = M1["ground_rows"]["Q"]
        j = int(np.flatnonzero(G["row"] == 4)[0])
        if in_cl:
            assert q1["kept"]["readings"] == q0["kept"]["readings"] + 1, rule
            assert q1["hand"] == {"removed": [], "put_back": [ids[4]], "not_applied": []}
            assert D["hand"][k] == "put_back" and sa.hand_of(G, j) == "put_back"
        else:
            assert q1["kept"]["readings"] == q0["kept"]["readings"]
            assert q1["hand"] == {"removed": [], "put_back": [], "not_applied": [
                {"id": ids[4], "edit": "put back", "why": sa.HAND_WHY["not_counted"]}]}
            assert D["hand"][k] == "" and D["why"][k] == "removed" and not D["counted"][k]
            assert sa.hand_of(G, j) == ""
            assert "Q: 1 hand edit(s) not applied: put back " in " ".join(M1["ground_notes"])
    R1 = sa.measure_all(fl, _q(40, 49.5, "R"), "point", "cleaned", plot_edits={"R": {"put_back": [ids[4]]}})
    assert R1["polygons"][0]["hand"]["not_applied"][0]["why"] == sa.HAND_WHY["not_counted"]
    # a reading whose clean strip is whole inside counts in both (row 4 in A, x 0..56)
    D = _m(fl, {"A": {"put_back": [ids[4]]}}, detail_margin_m=10.0)["readings"]["A"]
    k = int(np.flatnonzero(D["idx"] == 4)[0])
    assert D["back_in"][k] and D["back_whole"][k]
    # only the readings the cleaning removed can be put back: a kept one has neither
    k2 = int(np.flatnonzero(D["idx"] == 2)[0])
    assert not D["back_in"][k2] and not D["back_whole"][k2]


def test_the_ids_are_made_only_where_they_are_used(fl, ids, monkeypatch):
    """The readings' ids are keyed only for the hand edits and the map's cards (a margin): a measure of the plots
    without either does not key the flagged file at all, and its figures are the same."""
    calls = []
    real = sa.flagged_ids
    monkeypatch.setattr(sa, "flagged_ids", lambda f: calls.append(1) or real(f))
    M0 = _m(fl)
    assert calls == [] and "id" not in M0["ground_rows"]["A"]
    M1 = _m(fl, detail_margin_m=10.0)
    assert calls == [1] and M1["ground_rows"]["A"]["id"].tolist()[:1]
    _m(fl, {"A": {"remove": [ids[2]]}})
    assert calls == [1, 1]
    assert _figs(_by(M0)["A"]) == _figs(_by(_m(fl, {}))["A"])


def test_a_reading_the_import_left_out(fl, tmp_path):
    """With the decoded file: the reading the import left out (3 bu/ac at x 20 m, y 30 m) can be removed from the plot
    (grain / ground loses it), not put back (it is not in the clean file). Its id as the map's card has it (a margin)."""
    D, note = sa.decoded_values(T._decoded(str(tmp_path / "x_decoded.shp")), T.IMPORT_REC)
    M0 = sa.measure_all(fl, T._polys(), "clip", "ground", decoded=D, detail_margin_m=10.0)
    G = M0["ground_rows"]["P"]
    j = int(np.flatnonzero(G["src"] == "decoded")[0])
    lid = str(G["id"][j])
    assert lid == sa.HAND_LEFT_OUT + "C1|d1|99|2026-09-01 10:02:00"
    M1 = sa.measure_all(fl, T._polys(), "clip", "ground", decoded=D, plot_edits={"P": {"remove": [lid]}})
    g0, g1 = M0["polygons"][0]["ground"], M1["polygons"][0]["ground"]
    assert g1["import_left_out"] == g0["import_left_out"] - 1
    assert g1["grain_bu"] == pytest.approx(g0["grain_bu"] - T.W_LO / 60.0 * AC)
    M2 = sa.measure_all(fl, T._polys(), "clip", "ground", decoded=D, plot_edits={"P": {"put_back": [lid]}})
    assert M2["polygons"][0]["hand"]["not_applied"] == [{"id": lid, "edit": "put back",
                                                         "why": sa.HAND_WHY["left_out"]}]


def test_the_edits_are_checked():
    assert sa.plot_edits_of(None) == {} and sa.plot_edits_of({}) == {}
    assert sa.plot_edits_of({"A": {"remove": [], "put_back": []}}) == {}
    assert sa.plot_edits_of({"B": {"remove": ["y", "x", "x"]}, "A": {"put_back": ["z"]}}) == {
        "A": {"remove": [], "put_back": ["z"]}, "B": {"remove": ["x", "y"], "put_back": []}}
    with pytest.raises(ValueError, match="both removed and put back"):
        sa.plot_edits_of({"A": {"remove": ["x"], "put_back": ["x"]}})
    with pytest.raises(ValueError):
        sa.plot_edits_of({"A": {"remove": "x"}})
    with pytest.raises(ValueError):
        sa.plot_edits_of(["A"])


# ------------------------------------------------------------------------------------------------ files and record
@pytest.fixture(scope="module")
def files(tmp_path_factory, fl):
    d = tmp_path_factory.mktemp("v044")
    fs = str(d / "syn_flagged.shp")
    fl.to_file(fs, engine="pyogrio")
    fz = str(d / "syn_flagged.zip")
    with zipfile.ZipFile(fz, "w") as z:
        for e in (".shp", ".shx", ".dbf", ".prj", ".cpg"):
            if os.path.exists(fs[:-4] + e):
                z.write(fs[:-4] + e, os.path.basename(fs[:-4] + e))
    poly = str(d / "plots.geojson")
    _polys().to_file(poly, driver="GeoJSON")
    return {"dir": str(d), "fs": fs, "fz": fz, "poly": poly}


def _run(files, out, E=None, **kw):
    rec = sa.run(files["fz"], files["poly"], os.path.join(files["dir"], out), "syn", "clip", log=lambda m: None,
                 plot_edits=E, **kw)
    with open(rec["files"]["csv"], "rb") as fh:
        return rec, fh.read()


def test_no_edits_the_csv_and_record_are_those_of_before(files, ids):
    """Without a hand edit (none, {}, or empty lists): the CSV has the 0.4.3 columns only, byte for byte the same, and
    the record has no hand edit key (the same as 0.4.3 writes it: checked against 0.4.3 itself when this was built)."""
    r0, c0 = _run(files, "o0")
    r1, c1 = _run(files, "o1", {})
    r2, c2 = _run(files, "o2", {"A": {"remove": [], "put_back": []}})
    assert c0 == c1 == c2
    assert pd.read_csv(os.path.join(files["dir"], "o0", "syn_small_area.csv")).columns.tolist() == sa.CSV_COLUMNS
    for r in (r0, r1, r2):
        assert "plot_edits" not in r and "hand_rule" not in r and not any("hand" in p for p in r["polygons"])
    strip = (lambda r: json.dumps({k: v for k, v in r.items() if k != "files"}, sort_keys=True, default=str))
    assert strip(r0) == strip(r1) == strip(r2)


def test_the_csv_and_the_record_say_the_hand_edits(files, ids):
    E = {"A": {"remove": [ids[2]], "put_back": [ids[4]]}}
    rec, c = _run(files, "o3", E)
    df = pd.read_csv(rec["files"]["csv"], keep_default_na=False)
    assert df.columns.tolist() == sa.CSV_COLUMNS + sa.HAND_COLUMNS       # at the end
    a = df[(df["polygon"] == "A") & (df["set"] == "kept")].iloc[0]
    b = df[(df["polygon"] == "B") & (df["set"] == "kept")].iloc[0]
    assert str(a["hand_removed"]) == "1" and str(a["hand_put_back"]) == "1"
    assert a["hand_ids"] == f"removed: {ids[2]}; put back: {ids[4]}"
    assert str(b["hand_removed"]) == "0" and b["hand_ids"] == ""
    assert (df[df["set"] == "raw"]["hand_removed"] == "").all()          # whole numbers, empty on the raw rows
    assert rec["plot_edits"] == sa.plot_edits_of(E) and rec["hand_rule"] == sa.HAND_RULE
    P = {p["name"]: p for p in rec["polygons"]}
    assert P["A"]["hand"]["removed"] == [ids[2]] and "hand" not in P["B"]
    assert json.loads(json.dumps(rec, default=str))["plot_edits"] == E
    # the point shapefile marks the reading put back; the counted parts say it
    pts = gpd.read_file("zip://" + rec["files"]["zip"].replace("\\", "/"))
    assert sorted(pts.loc[pts["SA_Hand"] == "put back", "SA_Poly"]) == ["A"]
    parts = gpd.read_file("zip://" + rec["files"]["parts_zip"].replace("\\", "/"))
    assert parts["SA_Why"].str.startswith("put back by hand in this plot; ").sum() == 1
    # the B rows of the CSV are those without edits
    r0, c0 = _run(files, "o4")
    d0 = pd.read_csv(r0["files"]["csv"], keep_default_na=False)
    assert d0[d0["polygon"] == "B"].astype(str).values.tolist() == \
        df[df["polygon"] == "B"][sa.CSV_COLUMNS].astype(str).values.tolist()


def test_undo_and_clear_give_the_measure_of_before(files, ids):
    """The app's Undo (the id taken out of the edits) and Clear (the plot taken out) measure again: the CSV is then
    the one never edited, byte for byte."""
    _r0, c0 = _run(files, "u0")
    _run(files, "u1", {"A": {"remove": [ids[2]]}})
    _r, c_undo = _run(files, "u1", {"A": {"remove": []}})
    a_only = {"A": {"remove": [ids[2]], "put_back": [ids[4]]}}
    _r, c_a = _run(files, "u3", a_only)
    _run(files, "u2", {**a_only, "B": {"remove": [ids[12]]}})
    _r, c_clear_b = _run(files, "u2", a_only)                         # plot B cleared: as if only A was edited
    _r, c_clear = _run(files, "u2", {})                               # plot A cleared too: as never edited
    assert c_undo == c0 and c_clear_b == c_a and c_clear == c0


def test_the_report_has_the_hand_edits(files, ids):
    from reportlab.platypus import Paragraph
    rec, _c = _run(files, "o5", {"A": {"remove": [ids[2]], "put_back": [ids[4]]}, "Z": {"remove": ["x"]}})
    story = []
    sa.report_section(story, {"small_area": rec}, 9)
    txt = " ".join(p.getPlainText() for p in story if isinstance(p, Paragraph))
    assert "Readings removed or put back by hand in the plots" in txt and "Put back changes" not in txt
    assert f"A: removed: {ids[2]}; put back: {ids[4]}." in txt
    assert "grain / ground already counts every reading" in txt
    rec0, _c = _run(files, "o6")
    story0 = []
    sa.report_section(story0, {"small_area": rec0}, 9)
    assert "by hand in the plots" not in " ".join(p.getPlainText() for p in story0 if isinstance(p, Paragraph))
    assert "Z: no plot of this name" in " ".join(rec["notes"])


def test_engine_run_measures_the_plots_only(files, ids, tmp_path):
    """engine.run.small_area_after_clean with the edits: the record and the CSV have them; the flagged file it reads
    is not touched."""
    import hashlib
    before = hashlib.sha256(open(files["fz"], "rb").read()).hexdigest()
    R = {"files": {"flagged_zip": files["fz"], "dir": str(tmp_path)}}
    rec = er.small_area_after_clean(R, files["poly"], "clip", log=lambda m: None,
                                    plot_edits={"A": {"remove": [ids[2]]}})
    assert R["small_area"] is rec and rec["plot_edits"] == {"A": {"remove": [ids[2]], "put_back": []}}
    assert pd.read_csv(rec["files"]["csv"]).columns.tolist()[-3:] == sa.HAND_COLUMNS
    assert hashlib.sha256(open(files["fz"], "rb").read()).hexdigest() == before


def test_the_work_keeps_the_hand_edits(tmp_path):
    """Saved with the work (engine.works: only when there is one, else the record of before) and given back on load."""
    wd = str(tmp_path / "work")
    os.makedirs(os.path.join(wd, "small_area", "T"))
    p = os.path.join(wd, "small_area", "T", "plots.geojson")
    _polys().to_file(p, driver="GeoJSON")
    E = {"A": {"remove": ["C1|d1|2|2026-09-01 10:00:01|"], "put_back": []}}
    rec = ew.make_record(wd, "w", small_area={"T": {"path": p, "name": "plots.geojson", "rule": "clip",
                                                    "plot_edits": E}})
    assert rec["small_area"]["T"]["plot_edits"] == E
    rec0 = ew.make_record(wd, "w", small_area={"T": {"path": p, "name": "plots.geojson", "rule": "clip"}})
    assert "plot_edits" not in rec0["small_area"]["T"]
    ew.save_work(wd, rec)
    back = ew.load_work(wd)["small_area"]["T"]
    assert back["plot_edits"] == E and os.path.normcase(back["path"]) == os.path.normcase(p)
    # the app measures the file again with them (small_area_opts, the options of every measure of the file)
    ns = _app_defs({"sarea": sa, "import_readings_of": lambda t: None}, "small_area_opts")
    assert ns["small_area_opts"]("T", back)["plot_edits"] == E
    assert ns["small_area_opts"]("T", {"path": p})["plot_edits"] is None


# ------------------------------------------------------------------------------------------------ the app
class _SS(dict):
    """st.session_state for the app's functions run here: a dict read by key and by attribute."""
    __getattr__ = dict.get

    def __setattr__(self, k, v):
        self[k] = v


def test_the_cards_buttons_edit_one_plot_and_undo(files, ids, tmp_path):
    """sa_hand_edit (the card's buttons) and sa_hand_clear (the panel's button) through the app's own functions:
    each one changes the work's edits of that plot, measures the plots again (engine.run.small_area_after_clean) and
    saves the work; Undo and Clear give back the CSV of before, byte for byte."""
    saved = []
    ss = _SS(small_area={"syn": {"path": files["poly"], "name": "plots.geojson", "rule": "clip"}},
             cleaned={"syn": {"R": {"files": {"flagged_zip": files["fz"], "dir": str(tmp_path)}}}})
    ns = _app_defs({"ss": ss, "sarea": sa, "er": er, "os": os, "import_readings_of": lambda t: None,
                    "save_current": lambda quiet=False: saved.append(quiet), "file_key": lambda t: "k" + t},
                   "small_area_opts", "sa_measure_edits", "sa_hand_edit", "sa_hand_clear")
    R = ss["cleaned"]["syn"]["R"]
    assert ns["sa_measure_edits"]("syn", {})
    csv0 = open(R["small_area"]["files"]["csv"], "rb").read()
    ns["sa_hand_edit"]("syn", "A", ids[2], "remove")
    assert ss["small_area"]["syn"]["plot_edits"] == {"A": {"remove": [ids[2]], "put_back": []}}
    assert R["small_area"]["plot_edits"] == ss["small_area"]["syn"]["plot_edits"]
    P = {p["name"]: p for p in R["small_area"]["polygons"]}
    assert P["A"]["hand"]["removed"] == [ids[2]] and "hand" not in P["B"]
    ns["sa_hand_edit"]("syn", "A", ids[4], "put_back")
    ns["sa_hand_edit"]("syn", "B", ids[12], "remove")
    assert sorted(ss["small_area"]["syn"]["plot_edits"]) == ["A", "B"]
    ss["sa_hand_pick_k"] = "B"
    ns["sa_hand_clear"]("syn", "k")                                   # Clear the hand edits of plot B
    assert sorted(ss["small_area"]["syn"]["plot_edits"]) == ["A"]
    ns["sa_hand_edit"]("syn", "A", ids[4], "undo")
    ns["sa_hand_edit"]("syn", "A", ids[2], "undo")
    assert "plot_edits" not in ss["small_area"]["syn"] and "plot_edits" not in R["small_area"]
    assert open(R["small_area"]["files"]["csv"], "rb").read() == csv0
    assert len(saved) == 7 and all(saved)
    # a measure that fails keeps the edits of before and says why
    ss["small_area"]["syn"]["path"] = str(tmp_path / "gone.geojson")
    assert not ns["sa_measure_edits"]("syn", {"A": {"remove": [ids[2]]}})
    assert "plot_edits" not in ss["small_area"]["syn"] and "not measured again" in ss["sa_msg_ksyn"]


@pytest.fixture(scope="module")
def mapped(files, ids):
    import replay_view
    import streamlit as st
    ns = _app_defs({"st": st, "sarea": sa, "np": np, "pd": pd, "html": H, "replay_view": replay_view, "sys": sys,
                    "json": json}, *MAP_DEFS)
    fn = ns["small_area_map_data"]
    fn = getattr(fn, "__wrapped__", fn)
    E = {"A": {"remove": [ids[2]], "put_back": [ids[4]]}}
    ej = json.dumps(E, sort_keys=True)
    out = {"ns": ns, "ids": ids,
           "MD0": fn(files["fs"], 0.0, files["poly"], 0.0, "clip", "ground"),
           "MD": fn(files["fs"], 0.0, files["poly"], 0.0, "clip", "ground", None, 0.0, ej),
           "MDc": fn(files["fs"], 0.0, files["poly"], 0.0, "clip", "cleaned", None, 0.0, ej),
           "MDc0": fn(files["fs"], 0.0, files["poly"], 0.0, "clip", "cleaned")}
    return out


def _entry(MD, poly, rid):
    for i, c in enumerate(MD["cards"]):
        e = c.get("edit") or {}
        if e.get("poly") == poly and e.get("id") == rid:
            return i, c
    raise AssertionError((poly, rid))


def test_the_map_draws_the_hand_edits_in_the_replays_colours(mapped):
    ns, MD, ids = mapped["ns"], mapped["MD"], mapped["ids"]
    src = open(PLAYER, encoding="utf-8").read()
    m = re.search(r'const COL_RM = "(#[0-9A-Fa-f]{6})", COL_KP = "(#[0-9A-Fa-f]{6})"', src)
    hx = _app_defs({}, "SA_HAND_RM", "SA_HAND_KP")
    assert m and (hx["SA_HAND_RM"], hx["SA_HAND_KP"]) == (m.group(1), m.group(2))
    rgb = lambda h: [int(h[i:i + 2], 16) for i in (1, 3, 5)]       # noqa: E731
    assert ns["SA_FILL"]["plot_removed"][:3] == ns["SA_LINE"]["plot_removed"][:3] == rgb(m.group(1))
    assert ns["SA_FILL"]["plot_back"][:3] == ns["SA_LINE"]["plot_back"][:3] == rgb(m.group(2))
    i2, c2 = _entry(MD, "A", ids[2])
    i4, c4 = _entry(MD, "A", ids[4])
    st2 = [s for s in MD["strips"] if s["c"] == i2]
    st4 = [s for s in MD["strips"] if s["c"] == i4]
    assert st2 and all(s["line"] == ns["SA_LINE"]["plot_removed"] for s in st2)
    assert st4 and all(s["line"] == ns["SA_LINE"]["plot_back"] for s in st4)
    assert not [q for q in MD["parts"] if q["c"] == i2]                # removed: its part is not counted, not drawn
    assert [q for q in MD["parts"] if q["c"] == i4][0]["rgb"] != ns["SA_PART_GREY"]   # put back: its yield's colour
    assert MD["n_plot_removed"] == 1 and MD["n_plot_back"] == 1 and MD["n_drawn"] == mapped["MD0"]["n_drawn"]
    leg = ns["sa_state_legend"](MD)
    assert "Removed from a plot by hand here (1)" in leg and "Put back in a plot by hand here (1)" in leg
    assert "rgba(194,24,91," in leg and "rgba(11,99,206," in leg
    assert "by hand here" not in ns["sa_state_legend"](mapped["MD0"])
    cap = ns["small_area_map_caption"](MD)
    assert "removed from a plot by hand here in the replay's colour of a reading removed by hand (1 here" in cap
    assert "by hand here" not in ns["small_area_map_caption"](mapped["MD0"])
    # the sums under the map are the edited measure's; B's line is as before
    assert MD["sums"][1] == mapped["MD0"]["sums"][1] and MD["sums"][0] != mapped["MD0"]["sums"][0]
    # the cards: the hand edit said in the small area's lines
    assert c2["sa_rows"][0] == {"label": "By hand", "text": "removed from A: not counted in this plot"}
    assert c4["sa_rows"][0]["label"] == "By hand" and c4["sa_rows"][0]["text"].startswith("put back in A")
    assert "By hand" in ns["sa_card_html"](c2)


def test_the_cards_offer_what_the_figure_allows(mapped):
    """grain / ground: Remove for every reading with a part inside, never Put back (the card says why); the cleaned
    map average: Remove for its counted readings, Put back for one the cleaning removed whose clean strip is inside;
    Undo (hand) on an edited one."""
    ns, ids = mapped["ns"], mapped["ids"]
    _i, c2 = _entry(mapped["MD"], "A", ids[2])
    assert c2["edit"]["hand"] == "removed" and not c2["edit"]["remove"] and not c2["edit"]["back"]
    _i, c4 = _entry(mapped["MD"], "A", ids[4])
    assert c4["edit"]["hand"] == "put_back"
    g = {k: _entry(mapped["MD0"], "A", ids[k])[1]["edit"] for k in (2, 5)}
    assert g[2]["remove"] and not g[2]["back"] and g[2]["note"] is None
    assert g[5]["remove"] and not g[5]["back"] and g[5]["note"] == ns["SA_BACK_GROUND"]   # removed by S5a
    c = {k: _entry(mapped["MDc0"], "A", ids[k])[1]["edit"] for k in (2, 5)}
    assert c[2]["remove"] and not c[2]["back"]
    assert c[5]["back"] and not c[5]["remove"] and c[5]["note"] is None
    # a reading of pass 1 in B's rows (near B, not inside): nothing to do there, and the card says so
    nb = [cd["edit"] for cd in mapped["MD0"]["cards"] if (cd.get("edit") or {}).get("poly") == "B"
          and (cd["edit"]["id"] == ids[2])]
    assert nb and not nb[0]["remove"] and "nothing to remove" in nb[0]["note"]


def test_the_card_has_the_buttons(mapped, monkeypatch):
    """sa_edit_buttons draws Undo / Remove from this plot / Put back in this plot with the card's edit, each calling
    sa_hand_edit with its plot, id and action; the note as a caption."""
    calls = []

    class _St:
        def container(self, **kw):
            import contextlib
            return contextlib.nullcontext()

        def button(self, label, key=None, icon=None, on_click=None, args=(), help=None):
            calls.append((label, args, help))
            return False

        def caption(self, t):
            calls.append(("caption", t, None))
    ns = _app_defs({"st": _St(), "sa_hand_edit": "EDIT", "SA_BACK_GROUND": mapped["ns"]["SA_BACK_GROUND"]},
                   "sa_edit_buttons")
    ids = mapped["ids"]
    ns["sa_edit_buttons"](_entry(mapped["MDc0"], "A", ids[5])[1]["edit"], "syn", "k")
    assert [c[0] for c in calls] == ["Put back in this plot"] and calls[0][1] == ("syn", "A", ids[5], "put_back")
    assert "Only A is measured again" in calls[0][2]
    calls.clear()
    ns["sa_edit_buttons"](_entry(mapped["MD0"], "A", ids[5])[1]["edit"], "syn", "k")
    assert [c[0] for c in calls] == ["Remove from this plot", "caption"]
    assert calls[1][1] == mapped["ns"]["SA_BACK_GROUND"]
    calls.clear()
    ns["sa_edit_buttons"](_entry(mapped["MD"], "A", ids[2])[1]["edit"], "syn", "k")
    assert [c[0] for c in calls] == ["Undo"] and calls[0][1] == ("syn", "A", ids[2], "undo")


@pytest.fixture(scope="module")
def half(files, ids, mapped):
    """The map of plot Q (x 49..56 m, y 30..50 m: part of rows 4 and 5, removed by S5a) and of R (x 40..49.5 m: their
    points outside), under the figures and rules that differ."""
    q = os.path.join(files["dir"], "half_q.geojson")
    _q(49, 56).to_file(q, driver="GeoJSON")
    r = os.path.join(files["dir"], "half_r.geojson")
    _q(40, 49.5, "R").to_file(r, driver="GeoJSON")
    fn = mapped["ns"]["small_area_map_data"]
    fn = getattr(fn, "__wrapped__", fn)
    ej = json.dumps({"Q": {"put_back": [ids[4]]}}, sort_keys=True)
    return {"sms": fn(files["fs"], 0.0, q, 0.0, "clip", "sms"),
            "cleaned": fn(files["fs"], 0.0, q, 0.0, "clip", "cleaned"),
            "full": fn(files["fs"], 0.0, q, 0.0, "full", "cleaned"),
            "point_r": fn(files["fs"], 0.0, r, 0.0, "point", "cleaned"),
            "back": fn(files["fs"], 0.0, q, 0.0, "clip", "cleaned", None, 0.0, ej)}


def test_put_back_is_offered_only_where_it_would_count(half, mapped, monkeypatch):
    """SMS's query counts whole strips only: a reading the cleaning removed half inside Q has no Put back there, and
    the card says why; the cleaned map average under 'clip' offers it (its help names the figure it enters), under
    'full' it does not, nor under 'point' in R where its point is outside. A reading put back says the figures it
    counts in."""
    ids = mapped["ids"]
    for k in (4, 5):
        e = _entry(half["sms"], "Q", ids[k])[1]["edit"]
        assert not e["back"] and not e["remove"] and e["back_in"] == ["cleaned map average"]
        assert e["note"] == ("Its strip in the clean file is not whole inside Q: SMS's query would not count it, so "
                             "putting it back would change nothing.")
    e = _entry(half["cleaned"], "Q", ids[4])[1]["edit"]
    assert e["back"] and e["note"] is None and e["back_in"] == ["cleaned map average"]
    e = _entry(half["full"], "Q", ids[4])[1]["edit"]
    assert not e["back"] and e["note"] == ("Its strip in the clean file is not whole inside Q: the cleaned map average "
                                           "(edge rule: the whole strip inside) would not count it, so putting it "
                                           "back would change nothing.")
    e = _entry(half["point_r"], "R", ids[4])[1]["edit"]
    assert not e["back"] and e["note"] == ("Its point in the clean file is outside R: the cleaned map average (edge "
                                           "rule: the reading's point inside) would not count it, so putting it back "
                                           "would change nothing.")
    # the buttons: none for SMS's query (the note), Put back naming the cleaned map average only for the clip
    calls = []

    class _St:
        def container(self, **kw):
            import contextlib
            return contextlib.nullcontext()

        def button(self, label, key=None, icon=None, on_click=None, args=(), help=None):
            calls.append((label, args, help))
            return False

        def caption(self, t):
            calls.append(("caption", t, None))
    ns = _app_defs({"st": _St(), "sa_hand_edit": "EDIT", "SA_BACK_GROUND": mapped["ns"]["SA_BACK_GROUND"]},
                   "sa_edit_buttons")
    ns["sa_edit_buttons"](_entry(half["sms"], "Q", ids[4])[1]["edit"], "syn", "k")
    assert [c[0] for c in calls] == ["caption"] and "not whole inside Q" in calls[0][1]
    calls.clear()
    ns["sa_edit_buttons"](_entry(half["cleaned"], "Q", ids[4])[1]["edit"], "syn", "k")
    assert [c[0] for c in calls] == ["Put back in this plot"]
    assert calls[0][2].startswith("A reading the cleaning removed counted again in Q's cleaned map average, with its "
                                  "strip as the clean file has it (where that strip counts under each figure's rule).")
    assert "SMS's query" not in calls[0][2].split(".")[0]
    # put back: the card says it counts in the cleaned map average, not in SMS's query
    c = _entry(half["back"], "Q", ids[4])[1]
    assert c["edit"]["hand"] == "put_back"
    assert c["sa_rows"][0] == {"label": "By hand", "text": "put back in Q: counted in its cleaned map average; not in "
                                                           "SMS's query (its strip in the clean file is not whole "
                                                           "inside)"}
    assert any("Put back in Q by hand (step 5): counted with its strip as the clean file has it where that strip "
               "counts under each figure's rule" in x for x in c["lines"])
    assert "SMS's query: its strip is not whole inside: not counted" in c["lines"]
    # the four words of the line, as the figures count the reading
    f = mapped["ns"]["sa_put_back_text"]
    D = {"row": [7], "sms_in": [True]}
    assert f(D, 0, "P", {7: (1.0, 1.0)}) == "put back in P: counted in its cleaned map average and SMS's query"
    assert f(D, 0, "P", {}).startswith("put back in P: counted in SMS's query; not in its cleaned map average")
    assert f({"row": [7], "sms_in": [False]}, 0, "P", None).startswith("put back in P: counted in neither")


def test_the_app_wires_the_edits_everywhere():
    """The map measures the record's edits (not in its sig: the card stays open after a click), the card gets the
    buttons only for a record with a figure (not 0.3.6's), the panel is under the table, Measure keeps the edits of
    the same polygon file and drops them with a new one, and the replay of the plots gets them."""
    src = open(APP, encoding="utf-8").read()
    tree = ast.parse(src)
    fn = {n.name: ast.get_source_segment(src, n) for n in tree.body if isinstance(n, ast.FunctionDef)}
    m = fn["small_area_map"]
    assert ("small_area_map_data(*args, edits=sa_edits_json(SA),\n"              # 0.4.6: the plots drawn
            "                                 plots=SA_PLOTS_DEFAULT if own is None else sa_plots_json(SA, own))") in m
    assert 'sig = hashlib.md5(repr(args).encode("utf-8")).hexdigest()[:12]' in m
    assert 'small_area_card(MD, k, sig, tag=tag if SA.get("method") else None)' in m
    box_ = fn["small_area_box"]
    assert box_.index("small_area_figures(SA, k, R)") < box_.index("sa_hand_panel(SA, tag, k)")
    assert 'A_new["plot_edits"] = A["plot_edits"]' in box_ and "a new plot boundary was" in box_
    assert "sa_edits_json(SR_)" in fn["replay_small_area"]
    assert '"plot_edits": A.get("plot_edits") or None' in fn["small_area_opts"]
    # the caption under the replay of the plots names both ways to edit by hand
    assert ("For one plot alone, without cleaning again, use the card of a reading on the small area's map above "
            "(Remove from this plot, Put back in this plot, Undo)") in "".join(
        re.findall(r'"([^"]*)"', src[src.index('label="Play the harvest · the plots"'):][:1500]))


def test_the_replay_of_the_plots_measures_the_edits(files, ids):
    import replay_view
    rv = open(os.path.join(ROOT, "app", "replay_view.py"), encoding="utf-8").read()
    assert "plot_edits=(json.loads(small_area[7]) if len(small_area) > 7 and small_area[7]" in rv
    M = sa.detail_of(files["fs"], files["poly"], "clip", margin_m=0.0, method="ground",
                     plot_edits={"A": {"remove": [ids[2]]}})
    P = sa.replay_part(M, M["n"])
    assert int(P["by_row"]["poly"][2]) == 0                            # removed from A: counts nowhere
    assert P["polygons"][0]["readings"] == _by(M)["A"]["ground"]["readings"]
    assert callable(replay_view.payload_of)


# ------------------------------------------------------------------------------------------------ the hover
def test_the_hover_of_every_map_is_the_light_card():
    ns = _app_defs({"html": H}, "MAP_TIP_STYLE", "map_tooltip", "SA_TIP_MORE", "SA_TIP_CLASS")
    S = ns["MAP_TIP_STYLE"]
    assert S["backgroundColor"] == "#FFFFFF" and S["color"] == "#00358E" and S["fontSize"] == "12px"
    assert S["borderRadius"] == "10px" and S["border"].startswith("1px solid rgba(0,53,142,")
    assert "boxShadow" in S and "#00358E" not in S["backgroundColor"]
    for t in (ns["map_tooltip"]("Dry yield"), ns["map_tooltip"]("Dry yield", plots=True),
              ns["map_tooltip"]("Dry yield", plots=True, more=ns["SA_TIP_MORE"], cls=ns["SA_TIP_CLASS"])):
        assert t["style"] == S
    assert '<span style="color:#4B5563;font-size:11px">{ck}</span>' in ns["SA_TIP_MORE"]
    # every map of the app: no hover without the style (the removed points map too)
    src = open(APP, encoding="utf-8").read()
    assert src.count("tooltip={") == src.count('tooltip={"text": "{v}", "style": dict(MAP_TIP_STYLE)}') == 1
    assert src.count("tooltip=map_tooltip(") == 2                        # the general map's and the small area's
    # the small area's tooltip still fits inside the map
    assert "SA_TIP_FIT_JS" in src and 'cls=SA_TIP_CLASS' in src


# ------------------------------------------------------------------------------------------------ the app, end to end
def test_app_remove_from_a_plot_then_undo(tmp_path, monkeypatch):
    """Through the app (AppTest): a synthetic field cleaned, its plots measured in step 5, a click on a kept reading
    inside P1 shows its card with 'Remove from this plot'; the click measures P1 again without it (P2 as before, the
    cleaning's files untouched), the panel under the table lists it, the map draws it in the replay's colour; Undo
    gives back the figures of before."""
    import hashlib
    from tests import test_v038_small_area as V
    from tests.synthetic import make_field
    d = str(tmp_path / "data")
    os.makedirs(d)
    F = make_field(d)
    g = gpd.read_file(F["shp"]).iloc[:3000].copy()
    shp = os.path.join(d, "Synthetic_small.shp")
    g.to_file(shp, engine="pyogrio")
    G = g.to_crs(4326)
    x0, x1, y0, y1 = G.geometry.x.min(), G.geometry.x.max(), G.geometry.y.min(), G.geometry.y.max()
    poly = os.path.join(d, "plots.geojson")
    gpd.GeoDataFrame({"name": ["P1", "P2"]},
                     geometry=[box(x0 + (x1 - x0) * 0.3, y0 + (y1 - y0) * 0.31, x0 + (x1 - x0) * 0.6,
                                   y0 + (y1 - y0) * 0.62),
                               box(x0 + 0.0001, y0, x0 + (x1 - x0) * 0.2, y0 + (y1 - y0) * 0.22)],
                     crs=4326).to_file(poly, driver="GeoJSON")
    at = V._app(tmp_path / "ws", monkeypatch)
    at.text_input(key="path_in").input(shp)
    at.button(key="open_btn").click()
    V._run(at)
    at.button(key="clean_one").click()
    V._run(at)
    tag = at.session_state["active"]
    ka = next(k for k in at.session_state.filtered_state if str(k).startswith("sa_rule_"))[len("sa_rule_"):]
    at.text_input(key=f"sa_path_{ka}").input(poly)
    V._run(at)
    ks = next(str(b.key) for b in at.button if str(b.key or "").startswith("sa_go_"))[len("sa_go_"):]
    at.button(key=f"sa_go_{ks}").click()
    V._run(at)
    C = at.session_state["cleaned"][tag]
    S0 = C["R"]["small_area"]
    fz = C["R"]["files"]["flagged_zip"]
    h0 = hashlib.sha256(open(fz, "rb").read()).hexdigest()
    clean_shp = C["shp"]
    c0 = hashlib.sha256(open(clean_shp, "rb").read()).hexdigest()
    assert not [b for b in at.button if str(b.key or "").startswith("sa_rmv_")]
    _e, spec = V._sa_chart(at)
    s = next(x for x in V._layer(spec, "sa-parts") if x["shl"] == "Inside P1" and x["st"] == "kept by the cleaning")
    at.session_state[f"sa_pick_{ks}"] = {"sig": at.session_state[f"sa_sig_{ks}"], "c": s["c"]}
    V._run(at)
    assert at.button(key=f"sa_rmv_{ks}").label == "Remove from this plot"
    at.button(key=f"sa_rmv_{ks}").click()
    V._run(at)
    S1 = at.session_state["cleaned"][tag]["R"]["small_area"]
    E = at.session_state["small_area"][tag]["plot_edits"]
    assert list(E) == ["P1"] and len(E["P1"]["remove"]) == 1 and S1["plot_edits"] == E
    p0, p1 = ({p["name"]: p for p in S["polygons"]} for S in (S0, S1))
    assert p1["P1"]["ground"]["readings"] == p0["P1"]["ground"]["readings"] - 1
    assert p1["P1"]["kept"]["readings"] == p0["P1"]["kept"]["readings"] - 1
    assert p1["P2"]["ground"] == p0["P2"]["ground"] and p1["P2"]["kept"] == p0["P2"]["kept"]
    assert hashlib.sha256(open(fz, "rb").read()).hexdigest() == h0          # the cleaning's files: untouched
    assert hashlib.sha256(open(clean_shp, "rb").read()).hexdigest() == c0
    assert pd.read_csv(S1["files"]["csv"]).columns.tolist()[-3:] == sa.HAND_COLUMNS
    tab = next(d_.value for d_ in at.dataframe if "removed by hand" in d_.value.columns)
    assert tab["plot"].tolist() == ["P1"] and tab["removed by hand"].tolist() == [1]
    assert E["P1"]["remove"][0] in tab["readings"].iloc[0]
    assert any("Removed from a plot by hand here (1)" in str(h.proto.body) for h in at.get("html"))
    # the card stays open on the same reading, now with Undo
    assert at.button(key=f"sa_undo_{ks}").label == "Undo"
    at.button(key=f"sa_undo_{ks}").click()
    V._run(at)
    S2 = at.session_state["cleaned"][tag]["R"]["small_area"]
    assert "plot_edits" not in S2 and "plot_edits" not in at.session_state["small_area"][tag]
    assert [p["ground"] for p in S2["polygons"]] == [p["ground"] for p in S0["polygons"]]
    assert [p["kept"] for p in S2["polygons"]] == [p["kept"] for p in S0["polygons"]]
    assert pd.read_csv(S2["files"]["csv"]).columns.tolist() == sa.CSV_COLUMNS
    assert not [d_ for d_ in at.dataframe if "removed by hand" in d_.value.columns]
    # removed again, then 'Clear the hand edits of this plot' under the table: as never edited
    at.button(key=f"sa_rmv_{ks}").click()
    V._run(at)
    assert list(at.session_state["small_area"][tag]["plot_edits"]) == ["P1"]
    assert at.selectbox(key=f"sa_hand_pick_{ks}").value == "P1"
    at.button(key=f"sa_hand_clear_{ks}").click()
    V._run(at)
    S3 = at.session_state["cleaned"][tag]["R"]["small_area"]
    assert "plot_edits" not in S3 and "plot_edits" not in at.session_state["small_area"][tag]
    assert [p["ground"] for p in S3["polygons"]] == [p["ground"] for p in S0["polygons"]]
