# -*- coding: utf-8 -*-
"""The import fixes of the 0.4.8 audit round, on synthetic data only (tests/synthetic*.py): the command line never
converts several crops with one crop it chose itself (a point export naming two crops, raw units of two crops read
together), the decoder's crop, test weight and standard moisture given on the command line are the import's too, the
settings line of an import that converted nothing says so, a boundary file read as a trial plan from its sizes alone
says how to choose one field instead, the positions cache of the field of interest knows its input, a point file with
no .prj is read as WGS 84 when its positions are degrees (as a boundary is), and the small cases of the import are
said (a reading with no moisture, a reading with no width under a manual swath, mass / volume columns that are no
bushel weight). Nothing here changes what a run of a readable file with a .prj and one crop gives.

    python -m pytest -q tests/test_audit_048_import.py
"""
from __future__ import annotations

import glob
import json
import os
import shutil
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import run as er  # noqa: E402
from engine import sms_import as si  # noqa: E402
from engine.clean import aoi  # noqa: E402
from engine.clean import yield_clean as yc  # noqa: E402
from engine.formats import detect  # noqa: E402
from tests import synthetic as syn  # noqa: E402
from tests import synthetic_cn1 as SC  # noqa: E402
from tests import synthetic_jdl as SJ  # noqa: E402

q = lambda *a, **k: None  # noqa: E731
SHP_EXTS = (".shp", ".shx", ".dbf", ".prj", ".cpg")


@pytest.fixture(scope="module")
def field(tmp_path_factory):
    return syn.make_field(str(tmp_path_factory.mktemp("imp_field")))


def _rewrite(src_shp: str, folder: str, fn, keep_prj: bool = True) -> str:
    """A copy of the point file src_shp in folder, its GeoDataFrame changed by fn (fn returns it)."""
    import geopandas as gpd
    os.makedirs(folder, exist_ok=True)
    g = fn(gpd.read_file(src_shp))
    out = os.path.join(folder, os.path.basename(src_shp))
    g.to_file(out, engine="pyogrio")
    if not keep_prj:
        os.remove(os.path.splitext(out)[0] + ".prj")
    return out


def _two_crops(g):
    g = g.copy()
    n = len(g)
    g["Product"] = np.where(np.arange(n) < int(0.6 * n), "Wheat", "Canola")
    return g


def _cli(argv, capsys):
    rc = er.main(argv)
    cap = capsys.readouterr()
    return rc, cap.out, cap.err


def _record(work):
    hits = glob.glob(os.path.join(work, "output*", "*_cleaning.json"))
    assert len(hits) == 1, hits
    with open(hits[0], encoding="utf-8") as f:
        return json.load(f)


def _imported(work):
    """The file the cleaning read: the import's file, or the decoded file itself when the import changed nothing."""
    hits = glob.glob(os.path.join(work, "decoded", "*_imported.shp")) or glob.glob(os.path.join(work, "decoded",
                                                                                                "*_decoded.shp"))
    assert len(hits) == 1, hits
    return hits[0]


def _median_bushel(shp):
    import pyogrio
    d = pyogrio.read_dataframe(shp, read_geometry=False)
    k = (d["Yld_Mass_W"] > 0) & (d["Yld_Vol_We"] > 0)
    return float(np.median(d.loc[k, "Yld_Mass_W"] / d.loc[k, "Yld_Vol_We"]))


# ===================================================================================== IMP-1: a point export, two crops
def test_export_crops_counts_every_record(field, tmp_path):
    shp = _rewrite(field["shp"], str(tmp_path / "two"), _two_crops)
    col, by = er.export_crops(shp)
    n = field["n"] + 0
    assert col == "Product" and by == {"wheat": int(0.6 * n), "canola": n - int(0.6 * n)}
    assert er.export_crops(field["shp"]) == ("Product", {"wheat": n})


def test_cli_refuses_a_point_export_of_two_crops_without_a_product(field, tmp_path, capsys):
    shp = _rewrite(field["shp"], str(tmp_path / "two"), _two_crops)
    rc, out, err = _cli([shp, "--out", str(tmp_path / "w1")], capsys)
    assert rc == 2, (out, err)
    assert "the Product column names more than one crop: wheat" in err and "canola" in err and "--product" in err
    assert not glob.glob(str(tmp_path / "w1" / "output*" / "*_clean.shp"))       # nothing cleaned with one crop


def test_cli_cleans_a_point_export_of_two_crops_with_the_product_named(field, tmp_path, capsys):
    shp = _rewrite(field["shp"], str(tmp_path / "two"), _two_crops)
    rc, out, err = _cli([shp, "--out", str(tmp_path / "w2"), "--product", "wheat"], capsys)
    assert rc == 0, err
    assert _record(str(tmp_path / "w2"))["sms_import"]["resolved"]["product"] == "wheat"
    # without the import nothing is converted: the file is cleaned as it is
    rc, out, err = _cli([shp, "--out", str(tmp_path / "w3"), "--no-sms-import"], capsys)
    assert rc == 0, err


def test_cli_one_crop_export_unchanged(field, tmp_path, capsys):
    rc, out, err = _cli([field["shp"], "--out", str(tmp_path / "w"), "--tag", "one"], capsys)
    assert rc == 0, err
    assert "more than one crop" not in out + err


# =========================================================================== IMP-3: raw units of two crops read as one
def test_cli_mixed_crops_need_the_product(tmp_path, capsys):
    card = SC.make_card(str(tmp_path / "cnh"), second_crop=18)["card"]
    base = [card, "--field", "Field 1", "--year", "2026", "--allow-mixed"]
    rc, out, err = _cli(base + ["--out", str(tmp_path / "w1")], capsys)
    assert rc == 2, (out, err)
    assert "more than one crop (barley, wheat)" in err and "--product" in err
    assert not glob.glob(str(tmp_path / "w1" / "decoded" / "*_decoded.shp"))      # refused before the decode
    rc, out, err = _cli(base + ["--out", str(tmp_path / "w2"), "--product", "Wheat - Spring"], capsys)
    assert rc == 0, err
    assert _record(str(tmp_path / "w2"))["sms_import"]["resolved"]["product"] == "wheat"


# ================================================ IMP-2: the decoder's crop, test weight and moisture reach the import
def test_cli_crop_is_the_import_product_too(tmp_path, capsys):
    card = SJ.make_card(str(tmp_path / "jdl"))["root"]
    w = str(tmp_path / "w")
    rc, out, err = _cli([card, "--out", w, "--crop", "barley"], capsys)
    assert rc == 0, err
    assert "--crop barley is also the product of the import as SMS (as --product barley)" in out
    R = _record(w)
    assert R["sms_import"]["resolved"]["product"] == "barley"
    imp = _imported(w)
    assert _median_bushel(imp) == pytest.approx(si.resolve(si.settings({"product": "barley"}), None, None,
                                                           "jd_jdl")["test_weight_lb_bu"], rel=1e-6)
    assert "the file's own bushel" not in out                         # decoded and imported at the same bushel


def test_cli_test_weight_and_std_moisture_are_the_imports_too(tmp_path, capsys):
    card = SJ.make_card(str(tmp_path / "jdl"))["root"]
    w = str(tmp_path / "w")
    rc, out, err = _cli([card, "--out", w, "--test-weight", "62", "--std-moisture", "14.25"], capsys)
    assert rc == 0, err
    RS = _record(w)["sms_import"]["resolved"]
    assert RS["test_weight_lb_bu"] == 62.0 and RS["dry_moisture_pct"] == 14.25
    imp = _imported(w)
    assert _median_bushel(imp) == pytest.approx(62.0, rel=1e-6)
    assert "the file's own bushel" not in out
    # the import's own flags still win
    w2 = str(tmp_path / "w2")
    rc, out, err = _cli([card, "--out", w2, "--test-weight", "62", "--weight-to-volume", "61"], capsys)
    assert rc == 0, err
    assert _record(w2)["sms_import"]["resolved"]["test_weight_lb_bu"] == 61.0
    assert "--test-weight 62 is also" not in out


# ======================================================================= IMP-4: a dry yield only, nothing converted
def test_settings_line_says_the_weight_and_moisture_converted_nothing(field, tmp_path):
    shp = _rewrite(field["shp"], str(tmp_path / "dry"),
                   lambda g: g.drop(columns=["Yld_Mass_W", "Yld_Vol_We", "Yld_Mass_D"]))
    R = si.resolve(si.settings(), "wheat", None, si.POINT_EXPORT)
    rep = si.apply(shp, str(tmp_path / "dry_out" / "x.shp"), R)
    assert not rep["applied"]["weight_and_moisture"]
    line = si.describe(R, rep)
    assert "weight to volume 60.00 lb/bu; dry moisture" in line
    assert "(not applied: the file has no wet mass or wet volume column" in line
    # a file the import converts reads as before
    rep2 = si.apply(field["shp"], str(tmp_path / "full_out" / "x.shp"), R)
    assert rep2["applied"]["weight_and_moisture"] and "not applied" not in si.describe(R, rep2)


# ================================================================ IMP-5: field boundaries of similar size, no plot column
def _plan_file(tmp_path, name, **cols):
    import geopandas as gpd
    half = syn.PASS_GAP_M / 2
    geoms = [syn._rect(0.0 + 600 * i, 480.0 + 600 * i, -half, 200.0) for i in range(4)]
    p = str(tmp_path / f"{name}.geojson")
    gpd.GeoDataFrame(cols, geometry=geoms, crs="EPSG:4326").to_file(p, driver="GeoJSON")
    return p


def test_four_named_fields_read_as_a_plan_say_how_to_choose_one(tmp_path):
    p = _plan_file(tmp_path, "fields", Name=["North", "South", "East", "West"])
    P = aoi.read_plan(p)
    assert P.is_plan                                            # the reading itself does not change
    w = [x for x in P.warnings if "read as a trial plan only because" in x]
    assert len(w) == 1 and "'North'" in w[0] and "--aoi-feature" in w[0], P.warnings
    # chosen: one field, as before
    assert not aoi.read_plan(p, feature=2).is_plan


def test_a_plan_with_a_rate_column_has_no_such_warning(tmp_path):
    p = _plan_file(tmp_path, "plan", Rate=[100.0, 120.0, 140.0, 160.0])
    P = aoi.read_plan(p)
    assert P.is_plan and not any("read as a trial plan only because" in x for x in P.warnings)


# ======================================================================== IMP-6: the positions cache knows its input
def test_positions_cache_is_keyed_by_the_input(tmp_path):
    a = SJ.make_card(str(tmp_path / "a"), seed=3)
    b = SJ.make_card(str(tmp_path / "b"), seed=11, split_s=40.0)
    work = str(tmp_path / "work")
    got = {}
    for name, card in (("a", a), ("b", b)):
        c = er.open_input([card["root"]], work, log=q)[0]
        u = er.list_units(c)[0]
        opts = detect.default_options(c["decoder"])
        lon, lat, _ = er._unit_readings(c, u.id, opts, work)
        df, _ = detect.decoder(c["decoder"]).decode(c["probe"].root, [u.id], opts, log=q)
        ok = np.isfinite(df["lon"].to_numpy(float)) & np.isfinite(df["lat"].to_numpy(float))
        assert np.array_equal(lon, df["lon"].to_numpy(float)[ok]), name       # its own positions, never another's
        assert np.array_equal(lat, df["lat"].to_numpy(float)[ok]), name
        got[name] = (u.id, lat)
    assert got["a"][0] == got["b"][0]                           # the same unit id: only the input tells them apart
    assert not np.array_equal(got["a"][1], got["b"][1])         # (the two cards differ in their latitudes)
    assert len(glob.glob(os.path.join(work, "decoded", "aoi_cache", "*.npz"))) == 2


def test_positions_cache_key_follows_the_files(tmp_path):
    card = SJ.make_card(str(tmp_path / "a"))
    c = detect.detect([card["root"]])[0]
    u = er.list_units(c)[0]
    opts = detect.default_options(c["decoder"])
    k1 = er.aoi_cache_key(c, u.id, opts)
    assert k1 == er.aoi_cache_key(c, u.id, opts)                # the same input: the same key (the cache is used)
    assert k1 == er.aoi_cache_key(c, u.id, opts, input_fp=er.input_fingerprint(c))
    f = card["files"][0]
    st = os.stat(f)
    os.utime(f, ns=(st.st_atime_ns, st.st_mtime_ns + 10**9))   # a file of the card replaced
    assert er.aoi_cache_key(c, u.id, opts) != k1
    moved = str(tmp_path / "moved")
    shutil.copytree(card["root"], moved)
    c2 = detect.detect([moved])[0]
    assert er.aoi_cache_key(c2, u.id, opts) != er.aoi_cache_key(c, u.id, opts)     # another folder
    assert er.input_fingerprint({"decoder": "jd_jdl"}) is None


# =================================================================== IMP-7 / RO-08: same name, count and size, other data
def test_two_exports_with_other_data_are_both_listed(field, tmp_path):
    a = _rewrite(field["shp"], str(tmp_path / "a"), lambda g: g)
    b = _rewrite(field["shp"], str(tmp_path / "b"),
                 lambda g: g.assign(Yld_Vol_Dr=g["Yld_Vol_Dr"] + 1.0))
    c = er.open_input([os.path.dirname(a), os.path.dirname(b)], str(tmp_path / "w"), log=q)
    assert len([x for x in c if x["kind"] == "export"]) == 2
    c2 = er.open_input([os.path.dirname(a), os.path.dirname(a)], str(tmp_path / "w2"), log=q)
    assert len([x for x in c2 if x["kind"] == "export"]) == 1                   # the same export twice: once


# ========================================================== IMP-8: a point file with no .prj, positions in degrees
def _clean_files(work):
    return {e: open(glob.glob(os.path.join(work, "output*", f"*_clean{e}"))[0], "rb").read() for e in SHP_EXTS
            if glob.glob(os.path.join(work, "output*", f"*_clean{e}"))}


def test_a_yield_file_without_prj_in_degrees_is_cleaned_as_wgs84(field, tmp_path, capsys):
    shp = _rewrite(field["shp"], str(tmp_path / "noprj"), lambda g: g, keep_prj=False)
    w0, w1 = str(tmp_path / "with"), str(tmp_path / "without")
    assert er.main([field["shp"], "--out", w0, "--tag", "t", "--aoi", field["boundary"]]) == 0
    rc, out, err = _cli([shp, "--out", w1, "--tag", "t", "--aoi", field["boundary"]], capsys)
    assert rc == 0, err
    A, B = _clean_files(w0), _clean_files(w1)
    for e in (".shp", ".shx", ".dbf"):
        assert A[e] == B[e], e                                  # the same readings, the same values
    assert b"WGS" in B[".prj"] and b"1984" in B[".prj"]
    R = _record(w1)
    assert any("has no coordinate system (no .prj): its positions are degrees" in x for x in R["warnings"])


def test_a_yield_file_without_prj_in_metres_is_refused(field, tmp_path, capsys):
    shp = _rewrite(field["shp"], str(tmp_path / "utm"), lambda g: g.to_crs(g.estimate_utm_crs()), keep_prj=False)
    rc, out, err = _cli([shp, "--out", str(tmp_path / "w")], capsys)
    assert rc == 2 and "has no coordinate system (.prj) and its coordinates" in err and "are not degrees" in err, err


def test_points_without_crs_unit():
    import geopandas as gpd
    from shapely.geometry import Point
    g = gpd.GeoDataFrame({"a": [1, 2, 3]}, geometry=[Point(-114.1, 51.8), None, Point(-114.0, 51.9)])
    out = yc.points_without_crs(g, (g.geometry.isna() | g.geometry.is_empty).to_numpy(), "x.shp")
    assert out.crs.to_epsg() == 4326
    g2 = gpd.GeoDataFrame({"a": [1]}, geometry=[Point(500000.0, 5700000.0)])
    with pytest.raises(ValueError, match="are not degrees"):
        yc.points_without_crs(g2, np.zeros(1, bool), "x.shp")


def test_an_applied_file_without_prj_in_degrees_is_cleaned(tmp_path):
    from engine.clean import applied3s
    F = syn.make_applied(str(tmp_path / "app"))
    os.remove(os.path.splitext(F["shp"])[0] + ".prj")
    R = applied3s.run(F["shp"], str(tmp_path / "out"), log=q)
    assert any("no coordinate system (no .prj)" in x for x in R["warnings"])
    clean = R["files"]["clean_shp"]
    assert os.path.exists(os.path.splitext(clean)[0] + ".prj")


# ====================================================================================== IMP-9: the small cases, said
def test_a_reading_with_no_moisture_is_said(field, tmp_path):
    def blank(g):
        g = g.copy()
        g.loc[g.index[:7], "Moisture__"] = np.nan
        return g
    shp = _rewrite(field["shp"], str(tmp_path / "nm"), blank)
    R = si.resolve(si.settings(), "wheat", None, si.POINT_EXPORT)
    rep = si.apply(shp, str(tmp_path / "o" / "x.shp"), R)
    w = [x for x in rep["warnings"] if "have no moisture value" in x]
    assert len(w) == 1 and w[0].startswith("7 reading(s)"), rep["warnings"]
    rep0 = si.apply(field["shp"], str(tmp_path / "o0" / "x.shp"), R)
    assert not any("have no moisture value" in x for x in rep0["warnings"])


def test_a_reading_with_no_width_under_a_manual_swath_is_said(field, tmp_path):
    def zero(g):
        g = g.copy()
        g.loc[g.index[:5], "Swth_Wdth_"] = 0.0
        return g
    shp = _rewrite(field["shp"], str(tmp_path / "w0"), zero)
    R = si.resolve(si.settings({"use_manual_swath": True, "manual_swath_ft": 15.0}), "wheat", None, si.POINT_EXPORT)
    rep = si.apply(shp, str(tmp_path / "o" / "x.shp"), R)
    assert rep["left_out"].get("no yield") == 5
    assert any(x.startswith("manual swath: 5 of the readings left out with no yield were logged with no width")
               for x in rep["notes"]), rep["notes"]
    assert si.not_applied(R, rep) == {}                         # the manual swath itself was applied


def test_mass_and_volume_columns_that_are_no_bushel_weight_are_said(field):
    import geopandas as gpd
    g = gpd.read_file(field["shp"])
    g["Yld_Mass_W"] = g["Yld_Mass_W"] / 1000.0                   # another unit than lb/ac
    C = yc.detect_columns([c for c in g.columns if c != "geometry"])
    Y = si.yield_columns(g.columns, C)
    w = si.unit_checks(g, C, Y, 60.0, converts=True)
    assert len(w) == 1 and "not a bushel weight in lb/bu" in w[0] and "own bushel is" not in w[0], w
    # a plausible bushel that differs keeps its own message
    g2 = gpd.read_file(field["shp"])
    g2["Yld_Mass_W"] = g2["Yld_Mass_W"] * 62.0 / 60.0
    w2 = si.unit_checks(g2, C, Y, 60.0, converts=True)
    assert len(w2) == 1 and "the file's own bushel is 62.00 lb/bu" in w2[0], w2
