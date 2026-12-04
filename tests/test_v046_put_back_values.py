# -*- coding: utf-8 -*-
"""0.4.6, step 5 (Plots): a reading put back by hand with some of its values only (the card's ticks), on synthetic
data only: the hand-made field of test_small_area_ground split into plots A and B (test_v044_plot_edits), with one
reading of A removed by the cleaning for its moisture (80.00 bu/ac dry at 30.00 % moisture; every reading the
cleaning kept is at 14.00 %). Put back with every value it is the whole put back of 0.4.4 (byte for byte); without
its moisture its dry yield is taken at the plot's substitute moisture (the mean of the readings the cleaning kept,
14.00 %): 80 x (100 - 14) / (100 - 30) = 98.29 bu/ac, and the moisture mean does not see its 30 %; without its
swath width (or speed) its area is not counted; without its dry yield the yield figures do not see it. Only that
plot changes; grain / ground never does; Undo gives the files of before; the edits are kept with the work and
measured again the same after a save and a reopen; a work saved before 0.4.6 (no values left out) is measured as
before.

    python -m pytest -q tests/test_v046_put_back_values.py
"""
from __future__ import annotations

import json
import os
import sys
import zipfile

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "app"))

from engine import run as er  # noqa: E402
from engine import works as ew  # noqa: E402
from engine.clean import small_area as sa  # noqa: E402
from tests import test_small_area_ground as T  # noqa: E402
from tests.test_v044_plot_edits import _SS, _app_defs, _polys  # noqa: E402

AC = 100.0 / 4046.8564224               # one 10 m x 10 m strip, in acres
ROW = 4                                 # the reading of A the cleaning removed for its moisture
Y_OWN, M_OWN, M_KEPT = 80.0, 30.0, 14.0
Y_SUB = Y_OWN * (100.0 - M_KEPT) / (100.0 - M_OWN)


def _flagged():
    fl = T._flagged()
    fl.loc[ROW, "Yld_Vol_Dr"] = Y_OWN
    fl.loc[ROW, "Moisture__"] = M_OWN
    fl.loc[ROW, "Rem_By"] = "S3m"
    return fl


@pytest.fixture(scope="module")
def fl():
    return _flagged()


@pytest.fixture(scope="module")
def rid(fl):
    return str(sa.flagged_ids(fl)[ROW])


def _m(fl, E=None, method="cleaned", **kw):
    return sa.measure_all(fl, _polys(), "clip", method, plot_edits=E, **kw)


def _by(M):
    return {p["name"]: p for p in M["polygons"]}


def _back(rid, *out):
    return {"A": {"put_back": [rid], **({"leave_out": {rid: list(out)}} if out else {})}}


# ------------------------------------------------------------------------------------------------ the engine
def test_the_edits_are_checked(rid):
    # a whole put back stays as before 0.4.6 (no 'leave_out'); an empty list is a whole put back
    assert sa.plot_edits_of({"A": {"put_back": [rid], "leave_out": {rid: []}}}) == {"A": {"remove": [],
                                                                                         "put_back": [rid]}}
    # the values in the card's order; an id not put back is dropped
    E = sa.plot_edits_of({"A": {"put_back": [rid], "leave_out": {rid: ["width", "moisture"], "other": ["yield"]}}})
    assert E == {"A": {"remove": [], "put_back": [rid], "leave_out": {rid: ["moisture", "width"]}}}
    with pytest.raises(ValueError, match="values left out"):
        sa.plot_edits_of({"A": {"put_back": [rid], "leave_out": {rid: ["colour"]}}})
    with pytest.raises(ValueError, match="every value left out"):
        sa.plot_edits_of({"A": {"put_back": [rid], "leave_out": {rid: list(sa.PUT_BACK_VALUES)}}})
    with pytest.raises(ValueError):
        sa.plot_edits_of({"A": {"put_back": [rid], "leave_out": [rid]}})
    assert sa.part_words(["moisture"]) == "moisture"
    assert sa.part_words(["width", "yield", "moisture"]) == "dry yield, moisture and swath width"


def test_the_figures_with_every_value_are_those_of_before():
    """_figures_part with every value returning gives _figures' numbers, to the last bit."""
    rng = np.random.default_rng(7)
    y, a, m = rng.uniform(0, 90, 40), rng.uniform(0, 0.01, 40), rng.uniform(10, 20, 40)
    y[3], a[5], m[8] = np.nan, np.nan, np.nan
    t = np.ones(40, bool)
    assert sa._figures(y, a, m, None, None, part=(t, t, t)) == sa._figures(y, a, m, None, None)


def test_put_back_with_every_value_is_the_whole_put_back(fl, rid):
    M0, Mw = _by(_m(fl)), _by(_m(fl, _back(rid)))
    a0, aw = M0["A"], Mw["A"]
    assert aw["kept"]["readings"] == a0["kept"]["readings"] + 1
    assert aw["kept"]["total_dry_bu"] == pytest.approx(a0["kept"]["total_dry_bu"] + Y_OWN * AC)
    n = a0["kept"]["readings"]
    assert aw["kept"]["moisture_mean_pct"] == pytest.approx((n * M_KEPT + M_OWN) / (n + 1))
    assert "partial" not in aw["hand"] and aw["hand"]["put_back"] == [rid]


def test_put_back_without_moisture_takes_the_substitute(fl, rid):
    """Without its moisture: one reading more in A's cleaned map average and SMS's query, its area counted, its dry
    yield at the substitute moisture (14.00 %, the readings the cleaning kept in A), the moisture mean of the kept
    readings only; grain / ground and plot B as before; the record says the substitute and the yield used."""
    M0, Mw = _by(_m(fl)), _by(_m(fl, _back(rid)))
    M = _m(fl, _back(rid, "moisture"), detail_margin_m=10.0)
    a0, a = M0["A"], _by(M)["A"]
    assert a["kept"]["readings"] == a0["kept"]["readings"] + 1
    assert a["kept"]["area_ac"] == pytest.approx(a0["kept"]["area_ac"] + AC)
    assert a["kept"]["total_dry_bu"] == pytest.approx(a0["kept"]["total_dry_bu"] + Y_SUB * AC)
    assert a["kept"]["dry_yield_bu_ac"] == pytest.approx(a["kept"]["total_dry_bu"] / a["kept"]["area_ac"])
    assert a["kept"]["moisture_mean_pct"] == pytest.approx(M_KEPT)               # its 30 % left out
    assert a["kept"]["max_bu_ac"] == pytest.approx(100.0)
    assert a["sms"]["readings"] == a0["sms"]["readings"] + 1
    assert a["sms"]["total_dry_bu"] == pytest.approx(a0["sms"]["total_dry_bu"] + Y_SUB * AC)
    assert a["kept"]["dry_yield_bu_ac"] != Mw["A"]["kept"]["dry_yield_bu_ac"]
    assert a["ground"] == a0["ground"]                                             # grain / ground: nothing
    assert {k: _by(M)["B"][k] for k in ("kept", "raw", "sms", "ground")} == \
        {k: M0["B"][k] for k in ("kept", "raw", "sms", "ground")}
    assert a["raw"] == a0["raw"]
    H = a["hand"]
    assert H["put_back"] == [rid] and H["partial"] == [{
        "id": rid, "left_out": ["moisture"], "moisture_pct": M_OWN, "moisture_used_pct": pytest.approx(M_KEPT),
        "yield_bu_ac": Y_OWN, "yield_used_bu_ac": pytest.approx(Y_SUB), "area": True, "why": None}]
    assert sa.hand_ids_text(H) == f"put back: {rid} (without its moisture)"
    # the rows of both figures say it, and the card's lines name the substitute with two decimals
    D = M["readings"]["A"]
    j = int(np.flatnonzero(D["idx"] == ROW)[0])
    assert D["yield"][j] == pytest.approx(Y_SUB) and D["bu"][j] == pytest.approx(Y_SUB * AC)
    G = M["ground_rows"]["A"]
    g = int(np.flatnonzero(G["row"] == ROW)[0])
    L = sa.ground_card_text(G, g, "A", M["cleaned_rows"]["A"])
    assert ("Put back without its moisture; its dry yield taken at the substitute moisture 14.00 % (the mean "
            "moisture of the plot's readings the cleaning kept): 98.29 bu/ac instead of 80.00 bu/ac at its own "
            "30.00 %") in L
    assert any("Without its moisture" in x for x in sa.reading_text(D, j, "A", "clip"))
    # each figure: the cleaned map average and SMS's query move, grain / ground does not
    for meth in ("cleaned", "sms", "ground"):
        f0 = _by(_m(fl, method=meth))["A"]["figure"]
        f1 = _by(_m(fl, _back(rid, "moisture"), method=meth))["A"]["figure"]
        assert (f1 == f0) == (meth == "ground"), meth


def test_put_back_without_its_area_or_its_yield(fl, rid):
    """Without its swath width (or its speed) its area is not counted: no bushels, the dry yield as before, its yield
    in the plain mean; without its dry yield the yield figures do not see it, its area and moisture count."""
    a0 = _by(_m(fl))["A"]["kept"]
    n = a0["readings"]
    for v in ("width", "speed"):
        k = _by(_m(fl, _back(rid, v)))["A"]
        assert k["kept"]["readings"] == n + 1
        assert k["kept"]["area_ac"] == pytest.approx(a0["area_ac"])
        assert k["kept"]["total_dry_bu"] == pytest.approx(a0["total_dry_bu"])
        assert k["kept"]["dry_yield_bu_ac"] == pytest.approx(a0["dry_yield_bu_ac"])
        assert k["kept"]["mean_bu_ac"] == pytest.approx((a0["mean_bu_ac"] * n + Y_OWN) / (n + 1))
        assert k["kept"]["moisture_mean_pct"] == pytest.approx((n * M_KEPT + M_OWN) / (n + 1))
        assert k["hand"]["partial"][0]["area"] is False
        assert "its area is not counted" in sa.partial_text(k["hand"]["partial"][0])
    # without its dry yield: no area either (whatever its speed and swath width), so bu / ac stays the dry yield
    ky = _by(_m(fl, _back(rid, "yield")))["A"]
    k = ky["kept"]
    assert k["readings"] == n + 1
    assert k["area_ac"] == pytest.approx(a0["area_ac"])
    assert k["total_dry_bu"] == pytest.approx(a0["total_dry_bu"])
    assert k["dry_yield_bu_ac"] == pytest.approx(a0["dry_yield_bu_ac"])
    assert k["mean_bu_ac"] == pytest.approx(a0["mean_bu_ac"])
    assert k["moisture_mean_pct"] == pytest.approx((n * M_KEPT + M_OWN) / (n + 1))
    x = ky["hand"]["partial"][0]
    assert x["area"] is False and x["yield_used_bu_ac"] is None
    assert "its area is not counted either (no dry yield to go with it)" in sa.partial_text(x)


def test_bushels_over_acres_is_the_dry_yield_in_every_leave_out(fl, rid, files):
    """Every set of values left out (each subset but the whole): in both figures that change (the cleaned map average
    and SMS's query) total_dry_bu / area_ac == dry_yield_bu_ac, the per-reading rows sum to them (the CSV, the parts
    and the point shapefile take them), and the sum line says an equation that holds."""
    from itertools import combinations
    for k_ in range(1, len(sa.PUT_BACK_VALUES)):
        for out in combinations(sa.PUT_BACK_VALUES, k_):
            M = _m(fl, _back(rid, *out))
            for p in M["polygons"]:
                for f in (p["kept"], p["sms"]):
                    if not f["area_ac"]:
                        assert f["dry_yield_bu_ac"] is None and not f["total_dry_bu"], out
                        continue
                    assert f["total_dry_bu"] / f["area_ac"] == pytest.approx(f["dry_yield_bu_ac"], rel=1e-12), out
                D = M["readings"][p["name"]]
                assert float(np.sum(D["area_ac"])) == pytest.approx(p["kept"]["area_ac"], rel=1e-12), out
                assert float(np.sum(D["bu"])) == pytest.approx(p["kept"]["total_dry_bu"], rel=1e-12), out
                _ii, area, _y = M["rows"][p["name"]]
                assert float(np.sum(area)) == pytest.approx(p["kept"]["area_ac"], rel=1e-12), out
                t = sa.polygon_sum_text(p)
                if not p["kept"]["area_ac"]:
                    continue
                bu, ac = (float(v.replace(",", "")) for v in (t.split(" bu / ")[0].split()[-1],
                                                               t.split(" bu / ")[1].split(" ac")[0]))
                assert round(bu / ac, 2) == pytest.approx(float(t.split("= ")[1].split(" bu/ac")[0]), abs=0.0051), t
    # the CSV of the case the checker found (dry yield left out, speed and swath width ticked)
    rec, _c = _run(files, "y", _back(rid, "yield"))
    df = pd.read_csv(rec["files"]["csv"])
    for _i, r in df[df["set"] == "kept"].iterrows():
        for pre in ("", "sms_"):
            if r[pre + "area_ac"] > 0:
                # six decimals in the CSV on areas of hundredths of an acre: 0.2 % (one strip more is 10 %)
                assert r[pre + "total_dry_bu"] / r[pre + "area_ac"] == pytest.approx(r[pre + "dry_yield_bu_ac"],
                                                                                    rel=2e-3)


def test_no_moisture_of_its_own_leaves_its_yield_out_too(rid):
    f2 = _flagged()
    f2.loc[ROW, "Moisture__"] = np.nan
    a0 = _by(_m(f2))["A"]["kept"]
    a = _by(_m(f2, _back(rid, "moisture")))["A"]
    assert a["kept"]["total_dry_bu"] == pytest.approx(a0["total_dry_bu"])
    assert a["kept"]["area_ac"] == pytest.approx(a0["area_ac"])          # no dry yield: no area either
    x = a["hand"]["partial"][0]
    assert x["why"] == "no_moisture" and x["yield_used_bu_ac"] is None and x["moisture_used_pct"] is None
    assert x["area"] is False
    assert "its dry yield is left out too" in sa.partial_text(x)
    assert sa.substitute_moisture(np.array([np.nan, 1.0]), np.array([True, False])) is None
    # a moisture of 100 % or more is said for what it is, not 'no moisture' / 'no substitute'
    f3 = _flagged()
    f3.loc[ROW, "Moisture__"] = 100.0
    x3 = _by(_m(f3, _back(rid, "moisture")))["A"]["hand"]["partial"][0]
    assert x3["why"] == "moisture_100" and x3["moisture_pct"] == 100.0 and x3["yield_used_bu_ac"] is None
    assert "its own moisture is 100 % or more" in sa.partial_text(x3)
    assert sa.at_substitute(80.0, 30.0, 100.0)["why"] == "substitute_100"
    assert sa.at_substitute(80.0, 30.0, None)["why"] == "no_substitute"
    assert sa.at_substitute(80.0, None, 14.0)["why"] == "no_moisture"
    S_ = sa.at_substitute(Y_OWN, M_OWN, M_KEPT)
    assert S_["why"] is None and S_["yield_bu_ac"] == pytest.approx(Y_SUB) and S_["moisture_used_pct"] == M_KEPT
    assert "100 % or more" in sa.partial_text({"left_out": ["moisture"], "why": "substitute_100", "area": False})


def test_one_substitute_per_plot_also_for_a_reading_only_sms_counts(rid):
    """A reading put back that only SMS's query counts (edge rule 'point', its point on the plot's line, its strip
    whole inside): SMS's query takes the cleaned map average's substitute (the mean moisture of the readings the
    point rule keeps, one of them at 20.00 %: 16.00 %), not one of its own (14.00 %), and the record says it."""
    from shapely.geometry import box
    f = _flagged()
    f.loc[1, "Moisture__"] = 20.0          # its point inside C (point rule), its strip not whole inside (SMS's query)
    C = gpd.GeoDataFrame({"name": ["C"]}, geometry=[box(T.X0, T.Y0 + 5, T.X0 + 56, T.Y0 + 40)], crs=T.CRS)
    M0 = sa.measure_all(f, C, "point", "sms")
    M = sa.measure_all(f, C, "point", "sms", plot_edits={"C": {"put_back": [rid], "leave_out": {rid: ["moisture"]}}})
    p0, p = M0["polygons"][0], M["polygons"][0]
    sub = (20.0 + 14.0 + 14.0) / 3.0
    assert M["subst"]["C"] == pytest.approx(sub) and M0["subst"]["C"] == pytest.approx(sub)
    assert p["kept"] == p0["kept"]                                       # the point rule does not count it
    y_at = Y_OWN * (100.0 - sub) / (100.0 - M_OWN)
    assert p["sms"]["readings"] == p0["sms"]["readings"] + 1
    assert p["sms"]["total_dry_bu"] == pytest.approx(p0["sms"]["total_dry_bu"] + y_at * AC)
    assert p["figure"] == pytest.approx(p["sms"]["dry_yield_bu_ac"])
    H = p["hand"]
    assert H["put_back"] == [rid] and len(H["partial"]) == 1
    assert H["partial"][0]["moisture_used_pct"] == pytest.approx(sub)
    assert H["partial"][0]["yield_used_bu_ac"] == pytest.approx(y_at)


def test_a_change_of_the_values_measures_only_that_plot(fl, rid):
    """The kept measure of the whole put back is reused for plot B; A is measured again with its values."""
    M1 = _m(fl, _back(rid))
    M2 = _m(fl, _back(rid, "moisture"), reuse=M1)
    assert M2["measured"] == ["A"]
    full = _m(fl, _back(rid, "moisture"))
    assert [p["kept"] for p in M2["polygons"]] == [p["kept"] for p in full["polygons"]]
    assert [p["sms"] for p in M2["polygons"]] == [p["sms"] for p in full["polygons"]]


# ------------------------------------------------------------------------------------------------ files and record
@pytest.fixture(scope="module")
def files(tmp_path_factory, fl):
    d = tmp_path_factory.mktemp("v046pb")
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


def _run(files, out, E=None):
    sa.reuse_clear()
    rec = sa.run(files["fz"], files["poly"], os.path.join(files["dir"], out), "syn", "clip", log=lambda m: None,
                 method="cleaned", plot_edits=E)
    with open(rec["files"]["csv"], "rb") as fh:
        return rec, fh.read()


def test_the_csv_record_shapefiles_and_report_say_it(files, rid):
    from reportlab.platypus import Paragraph
    rw, cw = _run(files, "w", _back(rid))
    assert "part_rule" not in rw and "leave_out" not in rw["plot_edits"]["A"]
    rec, c = _run(files, "p", _back(rid, "moisture"))
    assert c != cw
    df = pd.read_csv(rec["files"]["csv"], keep_default_na=False)
    a = df[(df["polygon"] == "A") & (df["set"] == "kept")].iloc[0]
    assert a["hand_ids"] == f"put back: {rid} (without its moisture)" and str(a["hand_put_back"]) == "1"
    assert float(a["moisture_mean_pct"]) == pytest.approx(M_KEPT)
    assert rec["plot_edits"]["A"]["leave_out"] == {rid: ["moisture"]} and rec["part_rule"] == sa.PART_RULE
    assert json.loads(json.dumps(rec, default=str))["polygons"][0]["hand"]["partial"][0]["moisture_used_pct"] == \
        pytest.approx(M_KEPT)
    pts = gpd.read_file("zip://" + rec["files"]["zip"].replace("\\", "/"))
    hb = pts["SA_Hand"].fillna("") != ""
    assert pts.loc[hb, "SA_Hand"].tolist() == ["put back without its moisture"]
    assert pts.loc[hb, "SA_Yld_Dr"].iloc[0] == pytest.approx(Y_SUB)
    parts = gpd.read_file("zip://" + rec["files"]["parts_zip"].replace("\\", "/"))
    assert parts["SA_Why"].str.startswith("put back by hand in this plot without its moisture; ").sum() == 1
    assert parts[parts["SA_Poly"] == "A"]["SA_Bu"].sum() == pytest.approx(
        _by(_m(_flagged(), _back(rid, "moisture")))["A"]["kept"]["total_dry_bu"])
    story = []
    sa.report_section(story, {"small_area": rec}, 9)
    txt = " ".join(p.getPlainText() for p in story if isinstance(p, Paragraph))
    assert "A reading put back by hand with some of its values (0.4.6)" in txt
    assert f"A: {rid} put back without its moisture; its dry yield taken at the substitute moisture 14.00 %" in txt
    story = []
    sa.report_section(story, {"small_area": rw}, 9)
    assert "with some of its values" not in " ".join(p.getPlainText() for p in story if isinstance(p, Paragraph))


# ------------------------------------------------------------------------------------------------ the app
def _app_ns(files, tmp_path, saved):
    ss = _SS(small_area={"syn": {"path": files["poly"], "name": "plots.geojson", "rule": "clip",
                                 "method": "cleaned"}},
             cleaned={"syn": {"R": {"files": {"flagged_zip": files["fz"], "dir": str(tmp_path)}}}})
    ns = _app_defs({"ss": ss, "sarea": sa, "er": er, "os": os, "import_readings_of": lambda t: None,
                    "save_current": lambda quiet=False: saved.append(quiet), "file_key": lambda t: "k" + t},
                   "small_area_opts", "sa_measure_edits", "sa_hand_edit", "sa_hand_clear", "SA_BACK_KEY")
    return ss, ns


def test_the_ticks_put_back_some_values_and_undo(files, rid, tmp_path):
    """Through the app's own functions: the ticks under the card (their keys, SA_BACK_KEY) read by 'Put back in this
    plot' (sa_hand_edit): moisture unticked keeps 'leave_out' with the work's edits and in the record; Undo takes it
    away and gives back the CSV of before, byte for byte; every value unticked puts nothing back and says so."""
    saved = []
    ss, ns = _app_ns(files, tmp_path, saved)
    R = ss["cleaned"]["syn"]["R"]
    sa.reuse_clear()
    assert ns["sa_measure_edits"]("syn", {})
    csv0 = open(R["small_area"]["files"]["csv"], "rb").read()
    key = ns["SA_BACK_KEY"].format(tag="syn", poly="A", rid=rid, v="moisture")
    ss[key] = False
    for v in ("yield", "speed", "width"):
        ss[ns["SA_BACK_KEY"].format(tag="syn", poly="A", rid=rid, v=v)] = True
    ns["sa_hand_edit"]("syn", "A", rid, "put_back")
    E = ss["small_area"]["syn"]["plot_edits"]
    assert E == {"A": {"remove": [], "put_back": [rid], "leave_out": {rid: ["moisture"]}}}
    assert R["small_area"]["plot_edits"] == E
    P = {p["name"]: p for p in R["small_area"]["polygons"]}
    assert P["A"]["hand"]["partial"][0]["moisture_used_pct"] == pytest.approx(M_KEPT)
    assert P["A"]["kept"]["moisture_mean_pct"] == pytest.approx(M_KEPT)
    ns["sa_hand_edit"]("syn", "A", rid, "undo")
    assert "plot_edits" not in ss["small_area"]["syn"] and "plot_edits" not in R["small_area"]
    assert open(R["small_area"]["files"]["csv"], "rb").read() == csv0
    # every value unticked: nothing put back, said above the small area
    for v in sa.PUT_BACK_VALUES:
        ss[ns["SA_BACK_KEY"].format(tag="syn", poly="A", rid=rid, v=v)] = False
    n = len(saved)
    ns["sa_hand_edit"]("syn", "A", rid, "put_back")
    assert "plot_edits" not in ss["small_area"]["syn"] and len(saved) == n
    assert "Nothing was put back" in ss["sa_msg_ksyn"]
    # no tick drawn (a card without them): the whole reading, as before 0.4.6
    for v in sa.PUT_BACK_VALUES:
        ss.pop(ns["SA_BACK_KEY"].format(tag="syn", poly="A", rid=rid, v=v))
    ns["sa_hand_edit"]("syn", "A", rid, "put_back")
    assert ss["small_area"]["syn"]["plot_edits"] == {"A": {"remove": [], "put_back": [rid]}}
    # a removal of another reading keeps this one's values left out
    ss[key] = False
    ns["sa_hand_edit"]("syn", "A", rid, "put_back")
    other = str(sa.flagged_ids(_flagged())[2])
    ns["sa_hand_edit"]("syn", "A", other, "remove")
    assert ss["small_area"]["syn"]["plot_edits"]["A"]["leave_out"] == {rid: ["moisture"]}


def test_the_work_keeps_the_values_and_measures_them_again(files, rid, tmp_path):
    """Saved with the work and given back on load; measured again with the loaded edits: the same CSV, byte for byte.
    A work saved before 0.4.6 (no 'leave_out') is a whole put back, as it was."""
    E = sa.plot_edits_of(_back(rid, "moisture"))
    _r, c1 = _run(files, "s1", E)
    wd = str(tmp_path / "work")
    os.makedirs(os.path.join(wd, "small_area", "T"))
    p = os.path.join(wd, "small_area", "T", "plots.geojson")
    _polys().to_file(p, driver="GeoJSON")
    rec = ew.make_record(wd, "w", small_area={"T": {"path": p, "name": "plots.geojson", "rule": "clip",
                                                    "plot_edits": E}})
    ew.save_work(wd, rec)
    back = ew.load_work(wd)["small_area"]["T"]["plot_edits"]
    assert back == E
    _r, c2 = _run(files, "s2", back)
    assert c2 == c1
    old = {"A": {"remove": [], "put_back": [rid]}}                       # a work of 0.4.5
    assert sa.plot_edits_of(old) == old
    _r, c_old = _run(files, "s3", old)
    _r, c_whole = _run(files, "s4", _back(rid, *[]))
    assert c_old == c_whole and c_old != c1


def test_the_card_ticks_and_says_what_returned(files, rid):
    """The map's card of the reading: 'Put back in this plot' offered with a tick per value (its line of the card,
    the limits said inside or outside); once put back without its moisture, its 'By hand' line says the substitute."""
    import html as H
    import replay_view
    import streamlit as st
    from tests.test_v044_plot_edits import MAP_DEFS
    ns = _app_defs({"st": st, "sarea": sa, "np": np, "pd": pd, "html": H, "replay_view": replay_view, "sys": sys,
                    "json": json}, *MAP_DEFS, "sa_back_value_rows", "sa_value_state", "sa_subst_text",
                   "SA_NO_WIDTH_LIMITS")
    fn = ns["small_area_map_data"]
    fn = getattr(fn, "__wrapped__", fn)
    MD0 = fn(files["fs"], 0.0, files["poly"], 0.0, "clip", "cleaned")
    c0 = next(c for c in MD0["cards"] if (c.get("edit") or {}).get("id") == rid and c["edit"]["poly"] == "A")
    assert c0["edit"]["back"]
    rows = ns["sa_back_value_rows"](c0)
    assert [r["v"] for r in rows] == list(sa.PUT_BACK_VALUES)
    assert [r["label"] for r in rows] == ["Dry yield", "Moisture", "Speed", "Swath width"]
    assert rows[1]["text"].startswith("30.00 %") and rows[0]["text"].startswith("80.00 bu/ac")
    # before the put back, the moisture tick says the substitute and the dry yield it would give
    assert c0["edit"]["subst"]["pct"] == pytest.approx(M_KEPT)
    assert c0["edit"]["subst"]["yield_at_bu_ac"] == pytest.approx(Y_SUB)
    assert rows[1]["more"] == ("unticked: its dry yield taken at the substitute moisture 14.00 % (the mean of the "
                               "plot's readings the cleaning kept): 98.29 bu/ac instead of 80.00 bu/ac")
    assert [r["more"] for r in rows if r["v"] != "moisture"] == ["", "", ""]
    assert rows[3]["state"] == "no 3-sigma step limits for the swath width"
    # a card line without the replay's check (a card it could not make): outside only with the arrow, else nothing
    st_ = ns["sa_back_value_rows"]({"rows": [{"label": "Moisture", "text": "30.00 % ▲ above S3m · 3-sigma limits of "
                                                                          "this combine: 10.00 – 20.00 (S3m)"},
                                             {"label": "Dry yield", "text": "80.00 bu/ac · 3-sigma limits of this "
                                                                           "combine: 0.00 – 200.00 (S5a)"}]})
    assert [r["state"] for r in st_] == ["", "outside its limits", "", "no 3-sigma step limits for the swath width"]
    sub_none = ns["sa_subst_text"]({"subst": {"pct": None, "yield_bu_ac": 80.0, "yield_at_bu_ac": None,
                                              "why": "no_substitute"}})
    assert sub_none.startswith("unticked: no reading the cleaning kept in the plot has a moisture")
    assert sub_none.endswith("its dry yield would be left out too")
    ej = json.dumps(sa.plot_edits_of(_back(rid, "moisture")), sort_keys=True)
    MD = fn(files["fs"], 0.0, files["poly"], 0.0, "clip", "cleaned", None, 0.0, ej)
    c = next(c for c in MD["cards"] if (c.get("edit") or {}).get("id") == rid and c["edit"]["poly"] == "A")
    assert c["edit"]["hand"] == "put_back" and not c["edit"]["back"]
    by_hand = c["sa_rows"][0]
    assert by_hand["label"] == "By hand" and "without its moisture" in by_hand["text"]
    assert "substitute moisture 14.00 %" in by_hand["text"] and "98.29 bu/ac" in by_hand["text"]


def _card_ns():
    return _app_defs({"sarea": sa, "np": np}, "sa_back_value_rows", "sa_value_state", "sa_subst_text",
                     "SA_NO_WIDTH_LIMITS", "_sa_n")


def _carded(row, rem, speed, record):
    """The replay's card of one reading of the hand-made field (WGS 84, as the replay reads a file) removed by `rem`
    with the speed `speed` (every other reading at 4.00 mph), 80.00 bu/ac at 30.00 %."""
    from engine import replay as rp
    g = _flagged().to_crs(4326)
    g["Speed_mph_"] = 4.0
    g.loc[row, ["Rem_By", "Keep", "Speed_mph_"]] = [rem, 0, speed]
    return rp.reading_cards(g, [row, 2], record=record)


def _step(step, attr, unit, lo, hi):
    return {"group": "field", "step": step, "attribute": attr, "unit": unit, "mean": (lo + hi) / 2.0,
            "sd": (hi - lo) / 6.0, "lo": lo, "hi": hi, "n_before": 20, "removed": 1, "n_after": 19}


REC = {"sms3sigma": {"steps": [_step("S3", "moisture", "%", 10.0, 20.0), _step("S4", "speed", "mph", 1.50, 6.00),
                               _step("S5a", "dry yield", "bu/ac", 5.0, 60.0)]}}


def test_the_ticks_compare_every_limit_shown_and_never_claim_an_untested_one():
    """A reading removed by its moisture (S3) at 0.40 mph and 80.00 bu/ac: its speed is below S4's limits and its dry
    yield above S5a's, steps it never reached. The replay's line keeps the player's arrow only for S3 (unchanged),
    the tick says every limit: above S3's, below S4's and above S5a's, the last two as steps it did not reach; never
    'inside' for them. A reading removed at S2 reached no 3-sigma step; one the cleaning kept reached them all."""
    ns = _card_ns()
    RC = _carded(ROW, "S3", 0.40, REC)
    L = {r["label"]: r for r in RC[ROW]["rows"]}
    assert "▲ above S3" in L["Moisture"]["text"]
    assert "▼" not in L["Speed"]["text"] and "1.50 – 6.00 (S4)" in L["Speed"]["text"]
    assert "▲" not in L["Dry yield"]["text"] and "(S5a)" in L["Dry yield"]["text"]
    assert L["Speed"]["check"] == {"value": 0.4, "limits": [{"step": "S4", "lo": 1.50, "hi": 6.00, "out": "below",
                                                              "reached": False}]}
    rows = {r["v"]: r for r in ns["sa_back_value_rows"]({"rows": RC[ROW]["rows"]})}
    assert rows["moisture"]["state"] == "above the limits of S3"
    assert rows["speed"]["state"] == "below the limits of S4, a step it did not reach (removed before it)"
    assert rows["yield"]["state"] == "above the limits of S5a, a step it did not reach (removed before it)"
    assert rows["width"]["state"] == "no 3-sigma step limits for the swath width"
    assert all("inside" not in r["state"] for r in rows.values())
    # a value inside the limits of a step it did not reach is said so, not as tested
    RC2 = _carded(ROW, "S3", 4.0, REC)
    s2 = {r["v"]: r for r in ns["sa_back_value_rows"]({"rows": RC2[ROW]["rows"]})}
    assert s2["speed"]["state"] == "inside the limits of S4, a step it did not reach (removed before it)"
    # removed at S2: no 3-sigma step reached it
    RC3 = _carded(ROW, "S2", 0.40, REC)
    s3 = {r["v"]: r for r in ns["sa_back_value_rows"]({"rows": RC3[ROW]["rows"]})}
    assert s3["moisture"]["state"] == "above the limits of S3, a step it did not reach (removed before it)"
    assert s3["speed"]["state"].startswith("below the limits of S4, a step it did not reach")
    # a reading the cleaning kept: every step reached it
    k = {r["v"]: r for r in ns["sa_back_value_rows"]({"rows": RC[2]["rows"]})}
    assert k["moisture"]["state"] == "inside the limits of S3" and k["speed"]["state"] == "inside the limits of S4"


def test_the_ticks_are_drawn_under_a_card_that_can_put_back(rid):
    """sa_back_values draws a tick per value, all ticked, with the keys sa_hand_edit reads; none under a card without
    Put back or an edited one."""
    calls = []

    class _St:
        def markdown(self, t, help=None):
            calls.append(("md", t))

        def checkbox(self, label, value=True, help=None, key=None):
            calls.append(("cb", label, value, key))
            return value
    ns = _app_defs({"st": _St(), "sarea": sa, "np": np}, "sa_back_values", "sa_back_value_rows", "SA_BACK_KEY",
                   "SA_BACK_HELP", "_md_text", "_sa_cap", "sa_value_state", "sa_subst_text", "SA_NO_WIDTH_LIMITS",
                   "_sa_n")
    card = {"rows": [{"label": "Dry yield", "text": "80.00 bu/ac"}, {"label": "Moisture", "text": "30.00 %"}],
            "edit": {"poly": "A", "id": rid, "back": True, "hand": ""}}
    ns["sa_back_values"](card, "syn")
    cb = [c for c in calls if c[0] == "cb"]
    assert [c[3] for c in cb] == [f"sa_bk|syn|A|{rid}|{v}" for v in sa.PUT_BACK_VALUES]
    assert all(c[2] is True for c in cb) and calls[0] == ("md", "**Put back these values**")
    assert cb[0][1].startswith("Dry yield: 80.00 bu/ac")
    calls.clear()
    ns["sa_back_values"]({**card, "edit": {**card["edit"], "hand": "put_back"}}, "syn")
    ns["sa_back_values"]({**card, "edit": {**card["edit"], "back": False}}, "syn")
    assert calls == []


# ------------------------------------------------------------------------------------------------ the app, end to end
def test_app_put_back_without_moisture_then_undo(tmp_path, monkeypatch):
    """Through the app (AppTest), the figure 'cleaned map average': a synthetic field cleaned, its plots measured, a
    click on a reading the cleaning removed inside P1 whose card offers 'Put back in this plot': the card has a tick
    per value (all ticked); moisture unticked, the click puts it back without its moisture (the work's edits keep
    'leave_out', the record says the substitute, the card's 'By hand' line says it); Undo gives the figures of
    before."""
    import hashlib
    from shapely.geometry import box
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
    at.selectbox(key=f"sa_meth_{ka}").set_value("cleaned")
    V._run(at)
    ks = next(str(b.key) for b in at.button if str(b.key or "").startswith("sa_go_"))[len("sa_go_"):]
    at.button(key=f"sa_go_{ks}").click()
    V._run(at)
    S0 = at.session_state["cleaned"][tag]["R"]["small_area"]
    assert S0["method"] == "cleaned"
    fz = at.session_state["cleaned"][tag]["R"]["files"]["flagged_zip"]
    h0 = hashlib.sha256(open(fz, "rb").read()).hexdigest()
    _e, spec = V._sa_chart(at)
    cand = [x for x in V._layer(spec, "sa-strips") if "P1" in x.get("shl", "")
            and "removed by the cleaning" in x.get("sh", "")]
    assert cand
    keys = at.session_state[f"sa_ckeys_{ks}"]
    for s in cand[:12]:
        at.session_state[f"sa_pick_{ks}"] = {"sig": at.session_state[f"sa_sig_{ks}"], "c": s["c"],
                                             "key": keys[s["c"]]}
        V._run(at)
        if [b for b in at.button if str(b.key or "") == f"sa_back_{ks}"]:
            break
    else:
        raise AssertionError("no reading of P1 with 'Put back in this plot'")
    ticks = [c for c in at.checkbox if str(c.key or "").startswith(f"sa_bk|{tag}|P1|")]
    assert [str(c.key).rsplit("|", 1)[1] for c in ticks] == list(sa.PUT_BACK_VALUES)
    assert all(c.value for c in ticks) and ticks[1].label.startswith("Moisture: ")
    rid = str(ticks[0].key)[len(f"sa_bk|{tag}|P1|"):].rsplit("|", 1)[0]
    at.checkbox(key=str(ticks[1].key)).uncheck()
    V._run(at)
    at.button(key=f"sa_back_{ks}").click()
    V._run(at)
    E = at.session_state["small_area"][tag]["plot_edits"]
    assert E == {"P1": {"remove": [], "put_back": [rid], "leave_out": {rid: ["moisture"]}}}
    S1 = at.session_state["cleaned"][tag]["R"]["small_area"]
    p0, p1 = ({p["name"]: p for p in S["polygons"]} for S in (S0, S1))
    assert p1["P1"]["kept"]["readings"] == p0["P1"]["kept"]["readings"] + 1
    assert p1["P1"]["kept"]["moisture_mean_pct"] == pytest.approx(p0["P1"]["kept"]["moisture_mean_pct"])
    x = p1["P1"]["hand"]["partial"][0]
    assert x["id"] == rid and x["left_out"] == ["moisture"] and x["moisture_used_pct"] is not None
    assert p1["P2"]["kept"] == p0["P2"]["kept"] and p1["P1"]["ground"] == p0["P1"]["ground"]
    assert S1["part_rule"] == sa.PART_RULE
    assert hashlib.sha256(open(fz, "rb").read()).hexdigest() == h0          # the cleaning's files: untouched
    assert "without its moisture" in V._card(at)
    tab = next(d_.value for d_ in at.dataframe if "put back by hand" in d_.value.columns)
    assert f"{rid} (without its moisture)" in tab["readings"].iloc[0]
    at.button(key=f"sa_undo_{ks}").click()
    V._run(at)
    S2 = at.session_state["cleaned"][tag]["R"]["small_area"]
    assert "plot_edits" not in S2 and "plot_edits" not in at.session_state["small_area"][tag]
    assert [p["kept"] for p in S2["polygons"]] == [p["kept"] for p in S0["polygons"]]
