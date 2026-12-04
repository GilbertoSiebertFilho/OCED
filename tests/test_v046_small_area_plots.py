# -*- coding: utf-8 -*-
"""0.4.6, step 5 (Plots) on many plots, on synthetic data only (the hand-made field of test_small_area_ground, cut
into plots): a hand edit measures again only the plot it changed, taking the other plots from the measure before, and
the result is the one a measure of every plot gives, number for number and file for file; the small area's map draws
the plots chosen above it (the readings edited by hand always, never cut by its cap); a pick of a reading's card is
kept by the reading, not by its place in the list, so the card stays on it after Remove, Put back or Undo; many plots
are summarised in the captions; a reading the field boundary's clip left out before the cleaning is not called 'left
out by the import'.

    python -m pytest -q tests/test_v046_small_area_plots.py
"""
from __future__ import annotations

import hashlib
import html as H
import json
import os
import sys
import zipfile

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
from shapely.geometry import Point, box

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "app"))

from engine import run as er  # noqa: E402
from engine.clean import small_area as sa  # noqa: E402
from tests import test_small_area_ground as T  # noqa: E402
from tests.test_v044_plot_edits import MAP_DEFS, _app_defs  # noqa: E402

APP = os.path.join(ROOT, "app", "oced.py")
SA_LIST_MAX_APP = 10                                                # the app's SA_LIST_MAX
NAMES = ["A", "B", "C", "D"]


def _plots():
    """Four plots over the hand-made field: A and B side by side over the two passes, C north of them (the straddling
    reading), D away from every reading."""
    return gpd.GeoDataFrame({"name": NAMES}, geometry=[box(T.X0, T.Y0, T.X0 + 52, T.Y0 + 60),
                                                       box(T.X0 + 52, T.Y0, T.X0 + 100, T.Y0 + 100),
                                                       box(T.X0, T.Y0 + 60, T.X0 + 52, T.Y0 + 110),
                                                       box(T.X0 + 300, T.Y0, T.X0 + 320, T.Y0 + 20)], crs=T.CRS)


@pytest.fixture(scope="module")
def files(tmp_path_factory):
    d = tmp_path_factory.mktemp("v046sa")
    fl = T._flagged()
    fs = str(d / "syn_flagged.shp")
    fl.to_file(fs, engine="pyogrio")
    fz = str(d / "syn_flagged.zip")
    with zipfile.ZipFile(fz, "w") as z:
        for e in (".shp", ".shx", ".dbf", ".prj", ".cpg"):
            if os.path.exists(fs[:-4] + e):
                z.write(fs[:-4] + e, os.path.basename(fs[:-4] + e))
    poly = str(d / "plots.geojson")
    _plots().to_file(poly, driver="GeoJSON")
    dec = T._decoded(str(d / "x_decoded.shp"))
    return {"dir": str(d), "fs": fs, "fz": fz, "poly": poly, "dec": dec, "ids": sa.flagged_ids(fl)}


def _zip_members(z):
    if not z:
        return None
    with zipfile.ZipFile(z) as f:
        return {n: hashlib.sha256(f.read(n)).hexdigest() for n in sorted(f.namelist())}


def _outputs(rec):
    """What a measure writes, comparable between two folders: the CSV's bytes, each zip's members, each figure's
    bytes, the record without its file paths."""
    F = rec["files"]
    return {"csv": open(F["csv"], "rb").read(),
            "zips": {k: _zip_members(F.get(k)) for k in ("zip", "parts_zip", "ground_zip")},
            "figs": {k: hashlib.sha256(open(v, "rb").read()).hexdigest() for k, v in F.items()
                     if k.startswith("fig_")},
            "rec": json.dumps({k: v for k, v in rec.items() if k != "files"}, sort_keys=True, default=str)}


def _run(files, out, E=None, **kw):
    return sa.run(files["fz"], files["poly"], os.path.join(files["dir"], out), "syn", "clip", log=lambda m: None,
                  plot_edits=E, decoded=files["dec"], import_rec=T.IMPORT_REC, **kw)


@pytest.fixture
def spy(monkeypatch):
    """The plots measure_ground measures (grain / ground of one plot), in order."""
    seen = []
    real = sa.measure_ground

    def f(A, g, name, *a, **k):
        seen.append(str(name))
        return real(A, g, name, *a, **k)
    monkeypatch.setattr(sa, "measure_ground", f)
    return seen


# ------------------------------------------------------------------------------------------------ the engine
def test_a_hand_edit_measures_only_its_plot_and_equals_a_full_measure(files, spy):
    """With many plots every hand edit measured every plot again. Now the plots whose edits are as before come from
    the measure before; the files and the record are those of a measure of every plot, byte for
    byte (the CSV, the members of the three zips, the report's figures, the record)."""
    ids = [str(x) for x in files["ids"]]
    sa.reuse_clear()
    _run(files, "w0")
    assert spy == NAMES                                             # the first measure: every plot
    E1 = {"A": {"remove": [ids[2]], "put_back": [ids[4]]}}
    del spy[:]
    warm = _run(files, "w1", E1)
    assert spy == ["A"]                                             # the hand edit: plot A alone
    sa.reuse_clear()
    del spy[:]
    cold = _run(files, "c1", E1)
    assert spy == NAMES
    assert _outputs(warm) == _outputs(cold)
    # a second plot edited, then Undo of the first: each time only the plot whose edits changed
    E2 = {**E1, "B": {"remove": [ids[12]]}}
    del spy[:]
    warm2 = _run(files, "w2", E2)
    assert spy == ["B"]
    E3 = {"B": {"remove": [ids[12]]}}
    del spy[:]
    warm3 = _run(files, "w3", E3)
    assert spy == ["A"]
    sa.reuse_clear()
    assert _outputs(warm2) == _outputs(_run(files, "c2", E2))
    assert _outputs(warm3) == _outputs(_run(files, "c3", E3))


def test_a_figure_kept_is_the_one_drawn_again(files, monkeypatch):
    """In the same folder (the app's), a hand edit draws again only the figures whose inputs changed (the clean map
    with the plots is kept); every file is the one a measure from nothing writes, byte for byte; a figure changed on
    disk since is drawn again."""
    import matplotlib.figure
    from engine.clean import small_area_figures as saf
    ids = [str(x) for x in files["ids"]]
    saved = []
    real = matplotlib.figure.Figure.savefig

    def spy_save(self, fname, *a, **k):
        saved.append(os.path.basename(str(fname)))
        return real(self, fname, *a, **k)
    monkeypatch.setattr(matplotlib.figure.Figure, "savefig", spy_save)
    sa.reuse_clear()
    saf.drawn_clear()
    first = _run(files, "same")
    drawn_all = sorted(saved)
    assert any(x.endswith("map.png") for x in drawn_all) and any("bars_" in x for x in drawn_all)
    E1 = {"A": {"remove": [ids[2]], "put_back": []}}
    del saved[:]
    warm = _run(files, "same", E1)
    assert not any(x.endswith("map.png") for x in saved)             # the clean map kept as it was
    assert any("bars_" in x for x in saved)                          # the bars of plot A drawn again
    assert set(warm["files"]) == set(first["files"])
    sa.reuse_clear()
    saf.drawn_clear()
    cold = _run(files, "cold_same", E1)
    assert _outputs(warm) == _outputs(cold)
    # a figure written over since: drawn again, and as a new drawing writes it
    with open(warm["files"]["fig_map"], "wb") as f:
        f.write(b"not the figure")
    E2 = {"A": {"remove": [ids[2]], "put_back": []}, "B": {"remove": [ids[12]], "put_back": []}}
    del saved[:]
    warm2 = _run(files, "same", E2)
    assert any(x.endswith("map.png") for x in saved)
    sa.reuse_clear()
    saf.drawn_clear()
    assert _outputs(warm2) == _outputs(_run(files, "cold_same2", E2))


def test_a_file_is_read_once_per_version(files, monkeypatch, tmp_path):
    """The flagged file and the decoded file are read once per version in the process (a hand edit reads neither
    again); a file written again is read again; each call gets its own copy."""
    import shutil
    fz = str(tmp_path / "r_flagged.zip")
    shutil.copyfile(files["fz"], fz)
    sa.read_clear()
    reads = []
    real = gpd.read_file

    def spy_read(*a, **k):
        reads.append(str(a[0]) if a else "")
        return real(*a, **k)
    monkeypatch.setattr(sa.gpd, "read_file", spy_read)
    g1 = sa._read_flagged(fz)
    g2 = sa._read_flagged(fz)
    assert len(reads) == 1 and g1 is not g2 and g1.equals(g2)
    g1.loc[0, "Yld_Vol_Dr"] = -1.0                                  # the caller's own copy
    assert sa._read_flagged(fz).equals(g2) and len(reads) == 1
    st_ = os.stat(fz)
    os.utime(fz, ns=(st_.st_atime_ns, st_.st_mtime_ns + 10_000_000))   # written again
    sa._read_flagged(fz)
    assert len(reads) == 2
    D1, n1 = sa.decoded_values(files["dec"], T.IMPORT_REC)
    D2, n2 = sa.decoded_values(files["dec"], T.IMPORT_REC)
    assert n1 is None and D1 is not D2 and D1.equals(D2)
    D3, _n = sa.decoded_values(files["dec"], None)                   # other settings: computed again
    assert D3 is not None
    sa.read_clear()


def test_the_kept_measure_is_taken_only_for_the_same_readings(files, spy, tmp_path):
    """Another flagged file (one yield changed), another rule or another margin: every plot is measured again. The
    figure shown and the calibration CV are not measured again (only their figures are made again), and they are
    right."""
    sa.reuse_clear()
    fl = T._flagged()
    polys = _plots()
    M0 = sa.measure_all(fl, polys, "clip", "ground")
    del spy[:]
    fl2 = fl.copy()
    fl2.loc[1, "Yld_Vol_Dr"] = 99.0
    sa.measure_all(fl2, polys, "clip", "ground", reuse=M0)
    assert spy == NAMES
    del spy[:]
    sa.measure_all(fl, polys, "full", "ground", reuse=M0)
    assert spy == NAMES
    del spy[:]
    sa.measure_all(fl, polys, "clip", "ground", reuse=M0, detail_margin_m=10.0)
    assert spy == NAMES
    del spy[:]
    M1 = sa.measure_all(fl, polys, "clip", "sms", cv_pct=4.0, reuse=M0)
    assert spy == [] and M1["measured"] == []
    M1c = sa.measure_all(fl, polys, "clip", "sms", cv_pct=4.0)
    assert json.dumps(sa._json_polys(M1["polygons"]), sort_keys=True) == \
        json.dumps(sa._json_polys(M1c["polygons"]), sort_keys=True)
    assert M1["pairs"] == M1c["pairs"]
    # a plot whose shape changed is measured again, the others not
    p2 = polys.copy()
    p2.loc[1, "geometry"] = box(T.X0 + 52, T.Y0, T.X0 + 90, T.Y0 + 100)
    del spy[:]
    sa.measure_all(fl, p2, "clip", "ground", reuse=M0)
    assert spy == ["B"]


def test_the_rows_of_the_map_are_those_of_a_full_measure(files, spy):
    """detail_of (the small area's map: a margin around the plots, the readings' ids, the decoded file): after a hand
    edit only that plot is measured again, and every row is the one a full measure gives."""
    ids = [str(x) for x in files["ids"]]
    sa.reuse_clear()
    kw = dict(margin_m=10.0, method="sms", decoded=files["dec"])
    sa.detail_of(files["fz"], files["poly"], "clip", **kw)
    E = {"B": {"remove": [ids[12]], "put_back": []}}
    del spy[:]
    W = sa.detail_of(files["fz"], files["poly"], "clip", plot_edits=E, **kw)
    assert spy == ["B"] and W["measured"] == ["B"]
    sa.reuse_clear()
    C = sa.detail_of(files["fz"], files["poly"], "clip", plot_edits=E, **kw)

    def same(a, b):
        assert set(a) == set(b)
        for k in a:
            x, y = a[k], b[k]
            if isinstance(x, np.ndarray) and x.dtype == object:
                assert [str(v) for v in x] == [str(v) for v in y], k
            elif isinstance(x, np.ndarray):
                np.testing.assert_array_equal(x, y, err_msg=k)
            elif isinstance(x, (list, tuple)):
                assert [str(v) for v in x] == [str(v) for v in y], k
            else:
                assert x == y, k
    for n in NAMES:
        same(W["ground_rows"][n], C["ground_rows"][n])
        same(W["readings"][n], C["readings"][n])
        assert W["cleaned_rows"][n] == C["cleaned_rows"][n]
    assert json.dumps(sa._json_polys(W["polygons"]), sort_keys=True) == \
        json.dumps(sa._json_polys(C["polygons"]), sort_keys=True)
    assert [g.wkb for g in W["geoms"]] == [g.wkb for g in C["geoms"]]
    assert sa.counts_most(W) == sa.counts_most(C)


def test_the_app_measures_one_plot_through_its_own_functions(files, spy, tmp_path):
    """The card's button (sa_hand_edit) measures again through engine.run.small_area_after_clean: only the plot
    edited."""
    ids = [str(x) for x in files["ids"]]

    class _SS(dict):
        __getattr__ = dict.get

        def __setattr__(self, k, v):
            self[k] = v
    ss = _SS(small_area={"syn": {"path": files["poly"], "name": "plots.geojson", "rule": "clip"}},
             cleaned={"syn": {"R": {"files": {"flagged_zip": files["fz"], "dir": str(tmp_path)}}}})
    ns = _app_defs({"ss": ss, "sarea": sa, "er": er, "os": os, "import_readings_of": lambda t: files["dec"],
                    "save_current": lambda quiet=False: None, "file_key": lambda t: "k" + t},
                   "small_area_opts", "sa_measure_edits", "sa_hand_edit", "sa_hand_clear")
    sa.reuse_clear()
    assert ns["sa_measure_edits"]("syn", {})
    del spy[:]
    ns["sa_hand_edit"]("syn", "C", ids[11], "remove")
    assert spy == ["C"]
    del spy[:]
    ns["sa_hand_edit"]("syn", "C", ids[11], "undo")
    assert spy == ["C"]


def test_a_reading_the_boundary_clipped_is_not_left_out_by_the_import(tmp_path):
    """A reading of the decoded file the import kept that is not in the flagged file (the field boundary's clip ran
    before the cleaning): its card and hover say so, not 'left out by the import'; the record and its files stay as
    before."""
    fl = T._flagged(dup=False)
    p = T._decoded(str(tmp_path / "d.shp"))
    D0 = gpd.read_file(p)
    extra = D0.iloc[[0]].copy()
    extra["Time"] = "2026-09-01 10:03:00"
    extra["Obj__Id"] = 120
    extra["Yld_Mass_W"] = 100.0 * 60.0
    extra["Yld_Vol_Dr"] = 100.0
    extra["geometry"] = gpd.GeoSeries([Point(T.X0 + 30.0, T.Y0 + 40.0)], crs=T.CRS).to_crs(D0.crs).values
    pd.concat([D0, extra], ignore_index=True).to_file(p)
    D, note = sa.decoded_values(p, T.IMPORT_REC)
    assert note is None
    M = sa.measure_all(fl, T._polys(), "clip", "ground", decoded=D)
    G = M["ground_rows"]["P"]
    j = next(i for i in range(len(G["idx"])) if str(G["time"][i]) == "2026-09-01 10:03:00")
    k = next(i for i in range(len(G["idx"])) if str(G["time"][i]) == "2026-09-01 10:02:00")
    # measure_all's rows do not say whether the cleaning had a boundary: the words of before 0.4.6
    assert not sa.clipped_by_boundary(G, j)
    assert sa.ground_hover_fields(G, j, "P")["st"] == "left out by the import"
    assert sa.ground_card_text(G, j, "P")[1].startswith("Left out by the import (")
    # rows of a cleaning that set readings aside at a field boundary (detail_of marks them)
    G = dict(G, boundary_clip=True)
    assert sa.clipped_by_boundary(G, j) and not sa.clipped_by_boundary(G, k)
    assert sa.ground_hover_fields(G, j, "P")["st"] == sa.CLIPPED_TEXT
    assert sa.ground_hover_fields(G, k, "P")["st"] == "left out by the import"
    assert sa.ground_card_text(G, j, "P")[1].startswith("Outside the field boundary (clipped before the cleaning")
    assert sa.ground_card_text(G, k, "P")[1].startswith("Left out by the import (below the min. yield volume")
    assert M["decoded_added"] == 2
    # the record, its files and the report are as before (display only); the step 5 caption names both
    fs = str(tmp_path / "f.shp")
    fl.to_file(fs, engine="pyogrio")
    poly = str(tmp_path / "p.geojson")
    T._polys().to_file(poly, driver="GeoJSON")
    rec = sa.run(fs, poly, str(tmp_path / "o"), "t", "clip", log=lambda m: None, decoded=p, import_rec=T.IMPORT_REC)
    assert rec["decoded"]["added"] == 2 and "clipped" not in rec["decoded"]
    src = open(APP, encoding="utf-8").read()
    assert "readings not in the flagged file read from {D.get('file')} (the import left " in src


def test_the_boundary_words_only_when_the_cleaning_had_a_boundary(files, tmp_path):
    """A reading not in the flagged file is called the boundary's clip only when the cleaning record says readings
    were set aside at a field boundary; with no boundary (or none set aside) it stays 'left out by the import'."""
    bsa = sa.boundary_set_aside
    assert not bsa(None) and not bsa({}) and not bsa({"aoi": None}) and not bsa({"aoi": {"file": None}})
    assert not bsa({"aoi": {"file": "b.shp", "n_outside_buffer": 0}})
    assert bsa({"aoi": {"file": "b.shp", "n_outside_buffer": 3}})
    assert bsa({"aoi": {"file": "b.shp"}})                         # a record without the count: the file alone
    kw = dict(margin_m=10.0, method="sms", decoded=files["dec"])
    M0 = sa.detail_of(files["fz"], files["poly"], "clip", **kw)     # no cleaning record next to it
    assert M0["ground_rows"] and all(G["boundary_clip"] is False for G in M0["ground_rows"].values())
    for n_, rec in (("with", {"aoi": {"file": "b.shp", "n_outside_buffer": 3}}),
                    ("none", {"aoi": {"file": "b.shp", "n_outside_buffer": 0}})):
        fz = str(tmp_path / f"{n_}_flagged.zip")
        with open(files["fz"], "rb") as a, open(fz, "wb") as b:
            b.write(a.read())
        with open(str(tmp_path / f"{n_}_cleaning.json"), "w", encoding="utf-8") as f:
            json.dump(rec, f)
        M = sa.detail_of(fz, files["poly"], "clip", **kw)
        want = n_ == "with"
        assert all(G["boundary_clip"] is want for G in M["ground_rows"].values())
        # the figures are the same whatever the words
        assert json.dumps(sa._json_polys(M["polygons"]), sort_keys=True) == \
            json.dumps(sa._json_polys(M0["polygons"]), sort_keys=True)


# ------------------------------------------------------------------------------------------------ the app's map
@pytest.fixture(scope="module")
def mapped(files):
    import replay_view
    import streamlit as st
    ns = _app_defs({"st": st, "sarea": sa, "np": np, "pd": pd, "html": H, "replay_view": replay_view, "sys": sys,
                    "json": json}, *MAP_DEFS, "sa_default_plots", "sa_plot_names", "sa_plots_json", "SA_LIST_MAX",
                   "SA_PLOTS_DEFAULT")
    fn = ns["small_area_map_data"]
    return {"ns": ns, "fn": getattr(fn, "__wrapped__", fn)}


def _drawn_plots(MD):
    return sorted({c["edit"]["poly"] for c in MD["cards"] if c.get("edit")})


def test_the_map_draws_the_plots_chosen_and_every_hand_edit(files, mapped):
    ids = [str(x) for x in files["ids"]]
    fn = mapped["fn"]
    a = (files["fs"], 0.0, files["poly"], 0.0, "clip", "sms", None, 0.0)
    MD_all = fn(*a)
    assert MD_all["plots_drawn"] == NAMES and MD_all["n_plots"] == 4
    MD_c = fn(*a, None, json.dumps(["C"]))
    assert MD_c["plots_drawn"] == ["C"] and _drawn_plots(MD_c) == ["C"]
    assert [n for n, _a, _b in MD_c["plot_counts"]] == ["C"]
    # every plot's line is drawn (and its card), the view fits the plot chosen
    assert sorted({x["plot"] for x in MD_c["lines"]}) == NAMES
    assert max(MD_c["lon"]) < max(MD_all["lon"])
    # a reading removed from A by hand is drawn although only C is chosen, with its card (Undo)
    E = json.dumps({"A": {"remove": [ids[2]], "put_back": []}}, sort_keys=True)
    MD_e = fn(*a, E, json.dumps(["C"]))
    assert _drawn_plots(MD_e) == ["A", "C"] and MD_e["n_hand_drawn"] == 1
    ed = [c for c in MD_e["cards"] if (c.get("edit") or {}).get("poly") == "A"]
    assert len(ed) == 1 and ed[0]["edit"]["hand"] == "removed" and ed[0]["edit"]["id"] == ids[2]


def test_the_cap_never_drops_a_hand_edit(files, mapped):
    """SMS's query draws its counted readings first and stops at SA_MAP_MAX: a reading removed by hand (no longer
    counted) was cut, and its Undo with it. Now the readings edited by hand come first and are never cut."""
    ids = [str(x) for x in files["ids"]]
    ns = mapped["ns"]
    fn = mapped["fn"]
    old = ns["SA_MAP_MAX"]
    ns["SA_MAP_MAX"] = 2
    try:
        E = json.dumps({"A": {"remove": [ids[2], ids[3]], "put_back": []}}, sort_keys=True)
        MD = fn(files["fs"], 0.0, files["poly"], 0.0, "clip", "sms", None, 0.0, E)
    finally:
        ns["SA_MAP_MAX"] = old
    hands = {c["edit"]["id"] for c in MD["cards"] if (c.get("edit") or {}).get("hand")}
    assert hands == {ids[2], ids[3]}
    assert MD["n_drawn"] < MD["n_all"]


def test_the_default_plots_fit_the_cap_and_lead_with_the_edited(mapped):
    ns = mapped["ns"]
    d = ns["sa_default_plots"]
    SA = {"polygons": [{"name": f"P{i}", "ground": {"readings": 2500}} for i in range(1, 121)]}
    assert d(SA) == ["P1", "P2"]                                    # 5,000 readings within 6,000
    assert d(dict(SA, plot_edits={"P50": {}, "P7": {}})) == ["P7", "P50"]
    assert d(dict(SA, plot_edits={"P50": {}})) == ["P1", "P50"]
    assert d({"polygons": [{"name": "X", "ground": {"readings": 9000}}, {"name": "Y", "ground": {"readings": 1}}]}) \
        == ["X"]                                                    # at least one plot
    assert ns["sa_plots_json"]({"polygons": [{"name": "X"}, {"name": "Y"}]}, ["X", "Y"]) is None
    # sized on what the map draws of each plot (sizes) when given, not on the record's readings
    assert d(SA, {f"P{i}": 3500 for i in range(1, 121)}) == ["P1"]
    assert d(SA, {f"P{i}": 100 for i in range(1, 121)}) == [f"P{i}" for i in range(1, 61)]


def test_the_default_view_is_drawn_whole(files, mapped):
    """No plot chosen (SA_PLOTS_DEFAULT): the map picks the default plots on the entries it draws (every reading
    within the margin, once per plot near it), so the default view is not cut by the cap; sized on the record's
    readings (inside each plot only) the same cap took every plot and the view was cut."""
    ns, fn = mapped["ns"], mapped["fn"]
    a = (files["fs"], 0.0, files["poly"], 0.0, "clip", "sms", None, 0.0)
    M = sa.detail_of(files["fs"], files["poly"], "clip", margin_m=ns["SA_MAP_MARGIN_M"], method="sms")
    sizes = {n: len(G["idx"]) for n, G in M["ground_rows"].items()}
    cap = sum(int(p["ground"]["readings"]) for p in M["polygons"])  # the record's readings of every plot
    assert cap < sum(sizes.values())                                # the margin draws more than that
    old = ns["SA_MAP_MAX"]
    ns["SA_MAP_MAX"] = cap
    try:
        assert ns["sa_default_plots"]({"polygons": M["polygons"]}) == NAMES     # on the record: every plot ...
        cut = fn(*a)
        assert cut["n_drawn"] < cut["n_all"]                                    # ... and the view cut
        MD = fn(*a, None, ns["SA_PLOTS_DEFAULT"])
    finally:
        ns["SA_MAP_MAX"] = old
    drawn = MD["plots_drawn"]
    assert drawn and drawn != NAMES and drawn == NAMES[:len(drawn)]
    assert sum(sizes[n] for n in drawn) <= cap
    assert MD["n_drawn"] == MD["n_all"]                             # the default view whole, nothing cut
    # with every plot fitting, the default is every plot, drawn as the map of every plot
    MD_all = fn(*a)
    MD2 = fn(*a, None, ns["SA_PLOTS_DEFAULT"])
    assert MD2["plots_drawn"] == NAMES and MD2["n_drawn"] == MD_all["n_drawn"] == MD_all["n_all"]

def test_a_pick_follows_the_reading_not_its_place(files, mapped):
    """The 0.4.5 sort (the figure's counted readings first) moved a reading removed by hand down the list of the
    cards: the pick, an index, then showed its neighbour. Now the pick holds the card's key."""
    ids = [str(x) for x in files["ids"]]
    fn = mapped["fn"]
    a = (files["fs"], 0.0, files["poly"], 0.0, "clip", "cleaned", None, 0.0)    # its counted readings first
    MD0 = fn(*a)
    i0, c0 = [(i, c) for i, c in enumerate(MD0["cards"])
              if (c.get("edit") or {}).get("remove") and c["edit"]["poly"] == "A"][-1]
    assert i0 > 0
    E = json.dumps({"A": {"remove": [c0["edit"]["id"]], "put_back": []}}, sort_keys=True)
    MD1 = fn(*a, E)
    assert MD1["cards"][i0].get("key") != c0["key"]                 # its place now holds another reading
    ss = {"sa_map_k": {"selection": {"objects": {"sa-parts": [{"c": i0}]}}},
          "sa_ckeys_k": [c.get("key") for c in MD0["cards"]]}
    ns = _app_defs({"ss": ss}, "SA_LAYERS", "_sa_pick")
    ns["_sa_pick"]("k", "sig")
    assert ss["sa_pick_k"] == {"sig": "sig", "c": i0, "key": c0["key"]}
    shown = []

    class _St:
        @staticmethod
        def container(**k):
            import contextlib
            return contextlib.nullcontext()

        @staticmethod
        def html(x):
            shown.append(x)
    ns2 = _app_defs({"ss": ss, "st": _St, "html": H, "sa_edit_buttons": lambda E_, t, k: shown.append(E_)},
                    "small_area_card", "sa_card_html")
    ns2["small_area_card"](MD1, "k", "sig", tag="t")
    E_ = shown[-1]
    assert E_["id"] == c0["edit"]["id"] and E_["hand"] == "removed"    # Undo of the same reading
    # a pick of before 0.4.6 (no key) is still its index
    ss["sa_pick_k"] = {"sig": "sig", "c": i0}
    del shown[:]
    ns2["small_area_card"](MD1, "k", "sig", tag="t")
    assert shown[-1]["id"] == MD1["cards"][i0]["edit"]["id"]


def test_many_plots_are_summarised_in_the_captions(mapped):
    ns = _app_defs({"sarea": sa, "html": H}, "small_area_map_caption", "SA_LIST_MAX")
    cap = ns["small_area_map_caption"]
    assert cap.__defaults__[-1] == ns["SA_LIST_MAX"] == 10        # the caption's own default is the app's
    base = {"method": "sms", "fig_words": "SMS's query", "strong_text": "x", "lo": 1.0, "hi": 2.0, "n_drawn": 5,
            "n_all": 5}
    many = [(f"P{i}", 10, 10) for i in range(1, 121)]
    t = cap(dict(base, plot_counts=many, plots_drawn=[n for n, _a, _b in many], n_plots=120))
    assert "P1 10, P2 10" not in t
    assert "Readings counted in the 120 plots drawn (P1 to P120): 1,200 of the 1,200 the figure counts" in t
    few = [("P1", 3, 3), ("P2", 4, 5)]
    t2 = cap(dict(base, plot_counts=few, plots_drawn=["P1", "P2"], n_plots=120))
    assert "Readings counted per plot: P1 3, P2 4 (of the 5 its figure counts)." in t2
    assert "The readings of 2 of the 120 plots are drawn (Plots on the map, above it)." in t2


def test_the_app_wires_the_picker_and_the_keys():
    src = open(APP, encoding="utf-8").read()
    i = src.index("def small_area_map(")
    body = src[i:src.index("\ndef ", i + 10)]
    assert "own = sa_plots_own(SA, k)" in body
    assert "plots=SA_PLOTS_DEFAULT if own is None else sa_plots_json(SA, own)" in body
    assert 'ss[f"sa_ckeys_{k}"] = [cd.get("key") for cd in MD.get("cards") or []]' in body
    # the picker is drawn above the map (its container comes first), filled once the map says the plots it drew
    assert body.index("pick_box = st.container()") < body.index("small_area_map_data(") < \
        body.index('sa_plot_picker(SA, k, MD.get("plots_drawn"))')
    # when the map's data cannot be made, the picker is still drawn (the default plots on the record), above the
    # caption that says why
    exc = body[body.index("except Exception as e:"):body.index("with pick_box:                                       # 0.4.6")]
    assert "with pick_box:" in exc and "sa_plot_picker(SA, k)" in exc
    assert exc.index("sa_plot_picker(SA, k)") < exc.index("cannot be drawn") < exc.index("return")


# ------------------------------------------------------------------------------------------------ the app, end to end
def test_app_sms_query_remove_keeps_the_card_on_the_reading(tmp_path, monkeypatch):
    """Through the app (AppTest), with the figure 'as SMS's query' (the 0.4.5 sort puts the counted readings first):
    a click on a counted reading of P1, Remove from this plot: the card under the map is still that reading's, now
    with Undo; Undo gives the card back with Remove. The plot picker is above the map."""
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
    at.selectbox(key=f"sa_meth_{ka}").set_value("sms")
    V._run(at)
    ks = next(str(b.key) for b in at.button if str(b.key or "").startswith("sa_go_"))[len("sa_go_"):]
    at.button(key=f"sa_go_{ks}").click()
    V._run(at)
    assert at.session_state["cleaned"][tag]["R"]["small_area"]["method"] == "sms"
    assert at.multiselect(key=f"sa_plots_{ks}").value == ["P1", "P2"]
    _e, spec = V._sa_chart(at)
    s = next(x for x in V._layer(spec, "sa-parts") if "P1" in x["shl"] and x["sh"].startswith("counted"))
    keys = at.session_state[f"sa_ckeys_{ks}"]
    pick_key = keys[s["c"]]
    at.session_state[f"sa_pick_{ks}"] = {"sig": at.session_state[f"sa_sig_{ks}"], "c": s["c"], "key": pick_key}
    V._run(at)
    card0 = V._card(at)
    at.button(key=f"sa_rmv_{ks}").click()
    V._run(at)
    E = at.session_state["small_area"][tag]["plot_edits"]
    assert list(E) == ["P1"] and len(E["P1"]["remove"]) == 1
    # the card is still that reading's (its record line), now with Undo, not its neighbour's
    card1 = V._card(at)
    rec_line = card0.split("Reading: ")[1].split("<")[0]
    assert rec_line and rec_line in card1
    assert at.button(key=f"sa_undo_{ks}").label == "Undo"
    at.button(key=f"sa_undo_{ks}").click()
    V._run(at)
    assert "plot_edits" not in at.session_state["small_area"][tag]
    assert rec_line in V._card(at) and at.button(key=f"sa_rmv_{ks}").label == "Remove from this plot"


def test_app_many_plots_summarised_and_the_picker_draws_the_plots_chosen(tmp_path, monkeypatch):
    """Through the app (AppTest), 24 plots: the captions of step 5 do not list every plot inline (their counts are
    in folded lists), the picker above the map holds the first plots whose readings on the map fit under the cap (the
    view drawn whole), choosing two plots draws the readings of those two only (every plot's line stays drawn) and
    they stay chosen, and emptying the picker gives the default plots again."""
    from tests import test_v038_small_area as V
    from tests.synthetic import make_field
    d = str(tmp_path / "data")
    os.makedirs(d)
    F = make_field(d)
    g = gpd.read_file(F["shp"]).iloc[:3000].copy()
    shp = os.path.join(d, "Synthetic_small.shp")
    g.to_file(shp, engine="pyogrio")
    Gu = g.to_crs(g.estimate_utm_crs())
    x0, y0, x1, y1 = Gu.total_bounds
    polys, names = [], []
    for i in range(6):
        for j in range(4):
            polys.append(box(x0 + (x1 - x0) * i / 6 + 1, y0 + (y1 - y0) * j / 4 + 1,
                             x0 + (x1 - x0) * (i + 1) / 6 - 1, y0 + (y1 - y0) * (j + 1) / 4 - 1))
            names.append(f"P{len(names) + 1}")
    poly = os.path.join(d, "plots24.geojson")
    gpd.GeoDataFrame({"name": names}, geometry=polys, crs=Gu.crs).to_crs(4326).to_file(poly, driver="GeoJSON")
    at = V._app(tmp_path / "ws", monkeypatch)
    at.text_input(key="path_in").input(shp)
    at.button(key="open_btn").click()
    V._run(at)
    at.button(key="clean_one").click()
    V._run(at)
    ka = next(k for k in at.session_state.filtered_state if str(k).startswith("sa_rule_"))[len("sa_rule_"):]
    at.text_input(key=f"sa_path_{ka}").input(poly)
    V._run(at)
    ks = next(str(b.key) for b in at.button if str(b.key or "").startswith("sa_go_"))[len("sa_go_"):]
    at.button(key=f"sa_go_{ks}").click()
    V._run(at)
    caps = [c.value for c in at.caption]
    assert not any("P1 " in c and "P2 " in c and "P24 " in c for c in caps)          # no inline list of 24 plots
    assert any("24 plots, P1 to P24" in c for c in caps)
    # the default plots: the first ones whose entries on the map (every reading within its margin, once per plot
    # near it) fit under the cap, drawn whole (no 'Shown: n of m' cut)
    ms = at.multiselect(key=f"sa_plots_{ks}")
    n = len(ms.value)
    assert SA_LIST_MAX_APP < n < 24 and ms.value == names[:n]
    assert any(f"Readings counted in the {n} plots drawn (P1 to P{n})" in c for c in caps)
    assert any(f"The readings of {n} of the 24 plots are drawn" in c for c in caps)
    assert not any(" Shown: " in c for c in caps)
    labels = [e.label for e in at.expander]
    assert any(lb.startswith("Grain / ground readings per plot (24 plots)") for lb in labels)
    assert any(lb.startswith("Cleaned map average of each plot (24 plots)") for lb in labels)
    # the cleaned map average of each plot with two decimals and units (bu, ac), not 4 and 5 decimals
    import re
    sums = [c.value for c in at.caption if c.value.startswith("Cleaned map average · ")]
    assert len(sums) == 24
    num = r"(?:-|[\d,]+\.\d{2})"
    pat = rf"readings, {num} bu / {num} ac \({num} ft²\) = {num} bu/ac$"
    assert all(re.search(pat, c) for c in sums), sums[:3]
    ms.set_value(["P5", "P6"])
    V._run(at)
    _e, spec = V._sa_chart(at)
    drawn = {x["shl"].split()[-1] for x in V._layer(spec, "sa-parts")}
    assert drawn and drawn <= {"P5", "P6"}
    assert {x["plot"] for x in V._layer(spec, "sa-lines")} == set(names)
    assert any("The readings of 2 of the 24 plots are drawn" in c.value for c in at.caption)
    assert at.multiselect(key=f"sa_plots_{ks}").value == ["P5", "P6"]      # the plots chosen stay chosen
    V._run(at)
    assert at.multiselect(key=f"sa_plots_{ks}").value == ["P5", "P6"]
    # emptied: the default plots again
    at.multiselect(key=f"sa_plots_{ks}").set_value([])
    V._run(at)
    assert at.multiselect(key=f"sa_plots_{ks}").value == names[:n]


def test_app_the_picker_stays_when_the_map_cannot_be_drawn(tmp_path, monkeypatch):
    """Through the app (AppTest): when the map's data cannot be made (here detail_of made to fail after the measure),
    step 5 says why under the table and the plot picker above the map is still drawn, holding the plots chosen."""
    from tests import test_v038_small_area as V
    from tests.synthetic import make_field
    from engine.clean import small_area as sarea_mod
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
    ka = next(k for k in at.session_state.filtered_state if str(k).startswith("sa_rule_"))[len("sa_rule_"):]
    at.text_input(key=f"sa_path_{ka}").input(poly)
    V._run(at)
    ks = next(str(b.key) for b in at.button if str(b.key or "").startswith("sa_go_"))[len("sa_go_"):]
    at.button(key=f"sa_go_{ks}").click()
    V._run(at)
    assert at.multiselect(key=f"sa_plots_{ks}").value == ["P1", "P2"]

    def broken(*a, **kw):
        raise RuntimeError("synthetic failure")
    monkeypatch.setattr(sarea_mod, "detail_of", broken)
    at.multiselect(key=f"sa_plots_{ks}").set_value(["P2"])     # another map: not in the cache, made again, fails
    V._run(at)
    caps = [c.value for c in at.caption]
    assert any("The map of the small area cannot be drawn: RuntimeError: synthetic failure" in c for c in caps)
    assert at.multiselect(key=f"sa_plots_{ks}").value == ["P2"]
    assert any(c == "1 of 2 plots drawn" for c in caps)
