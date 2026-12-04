# -*- coding: utf-8 -*-
"""ADAPT exports (engine/formats/adapt_adm.py): what the reader makes of the catalog and the spatial records, the
units, the times protobuf-net stores in minutes or hours, the records kept aside, the same session in two exports,
the Meter file standing in for values that do not name themselves, an export without a harvest, and the route from
a zip of zipped exports through detect, decode and SMS's import to the clean file. Synthetic exports only
(tests/synthetic_adapt.py); the app itself: tests/test_app_adapt.py.

    python -m pytest -q tests/test_adapt_adm.py
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd
import pyogrio
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.formats import adapt_adm as A  # noqa: E402
from engine.formats import common as C  # noqa: E402
from engine.formats import detect  # noqa: E402
from tests import synthetic_adapt as SA  # noqa: E402


def _quiet(_m):
    pass


def _export(tmp_path, name="exp", sessions=None, **kw):
    sessions = sessions if sessions is not None else [SA.harvest(n_pass=2, n=40)]
    return SA.write_export(str(tmp_path / name), sessions, **kw)


# ------------------------------------------------------------------------------------------------ units
def test_unit_codes_are_read_as_their_dimension():
    assert A.convert([1.0], "[m2]", "m2")[0] == pytest.approx(1.0)
    assert A.convert([1.0], "ac", "m2")[0] == pytest.approx(4046.8564224)
    assert A.convert([1.0], "mi1hr-1", "mph")[0] == pytest.approx(1.0)
    assert A.convert([3.6], "km1hr-1", "mph")[0] == pytest.approx(1.0 / 0.44704)
    assert A.convert([1.0], "kg", "lb")[0] == pytest.approx(C.LB_PER_KG)
    assert A.convert([1.0], "ft", "m")[0] == pytest.approx(0.3048)
    assert A.convert([60.0], "lb1bu-1", "lb/bu")[0] == pytest.approx(60.0)
    assert A.convert([1.0], "lb1ac-1", "lb/m2")[0] == pytest.approx(1.0 / 4046.8564224)
    assert A.convert([2.0], "kg1sec-1", "lb/s")[0] == pytest.approx(2.0 * C.LB_PER_KG)
    assert A.convert([15.25], "prcnt", "pct")[0] == pytest.approx(15.25)
    assert A.convert([90.0], "arcdeg", "deg")[0] == pytest.approx(90.0)
    for code, target in (("lb", "m"), ("prcnt", "deg"), ("furlong", "m"), ("m", "pct")):
        with pytest.raises(A.AdaptError):
            A.convert([1.0], code, target)


# ------------------------------------------------------------------------------------------------ the reader
def test_one_unit_per_session_with_the_catalog_names(tmp_path):
    E = _export(tmp_path, sessions=[SA.harvest(n_pass=2, n=40), SA.harvest(n_pass=2, n=30,
                                                                             start="2026-09-11 10:00:05")])
    pr = A.probe(str(tmp_path))
    assert pr is not None and pr.format_id == "adapt_adm" and pr.n_files == 2
    assert pr.machines == [SA.MACHINE] and SA.FIELD in pr.summary and "Wheat" in pr.summary
    units = A.list_units(str(tmp_path))
    assert len(units) == 2 and all(u.default for u in units)
    u = units[0]
    assert u.field == SA.FIELD and u.crop == "Wheat" and u.machine == SA.MACHINE and u.year == 2026
    assert u.n_records == 84 and f"operator {SA.OPERATOR}" in u.label
    assert u.start == "2026-09-10T13:59:30" and u.id.endswith(str(E["logged_ids"][0]))


def test_decode_gives_the_standard_columns_from_the_named_values(tmp_path):
    R = SA.harvest(n_pass=2, n=40, turn=4)
    _export(tmp_path, sessions=[R])
    df, rep = A.decode(str(tmp_path), None, log=_quiet)
    assert C.check_standard(df) == []
    on = [r for r in R if r["on"]]
    assert len(df) == len(on) == 80 and rep["n_records_read"] == len(R)
    assert rep["pre_step"] == {"recording_off": 4, "no_time": 0, "no_position": 0, "no_area": 0}
    assert np.allclose(df.Distance_f, SA.SPEED_MS / 0.3048, rtol=1e-9)
    assert np.allclose(df.Swth_Wdth_, 30.0, rtol=1e-9)
    assert np.allclose(df.Speed_mph_, SA.SPEED_MS / 0.44704, rtol=1e-9)
    assert np.allclose(df.Moisture__, SA.MOISTURE, rtol=1e-9)
    assert df.Elevation_.iloc[0] == pytest.approx(900.0 / 0.3048)
    # wet mass per record / (distance x width) = the yield per area of the records
    assert np.allclose(df.Yld_Mass_W, SA.WET_LB_M2 * 4046.8564224, rtol=1e-9)
    tw, sm = 60.0, 13.5
    assert np.allclose(df.Yld_Vol_We, df.Yld_Mass_W / tw, rtol=1e-9)
    assert np.allclose(df.Yld_Mass_D, df.Yld_Mass_W * (100 - SA.MOISTURE) / (100 - sm), rtol=1e-9)
    assert rep["totals"]["wet_lb"] == pytest.approx(sum(r["wet_lb"] for r in on), rel=1e-9)
    assert rep["totals"]["area_ac"] == pytest.approx(sum(r["area"] for r in on) / 4046.8564224, rel=1e-9)
    assert set(df.Field) == {SA.FIELD} and set(df.Product) == {"Wheat"} and set(df.Machine) == {SA.MACHINE}
    assert set(df.Operator) == {SA.OPERATOR} and set(df.Src_Fmt) == {"adapt_adm"}
    assert df.Obj__Id.tolist() == list(range(1, 81))
    assert df.Dataset.iloc[0].endswith("26/09/10-13:59:30")
    assert rep["time_basis"] == "unknown" and rep["crop_name"] == "Wheat"
    mp = rep["monitor_product"]
    assert mp["crop"] == "wheat" and mp["test_weight_lb_bu"] == 60.0 and mp["dry_moisture_pct"] == 13.5
    assert rep["calibration"]["logged_area_ac"] == pytest.approx(rep["totals"]["area_ac"], rel=1e-3)
    assert rep["details"][0]["logged_area_m2"] == pytest.approx(sum(r["area"] for r in on), rel=1e-9)
    assert rep["operators"] == [SA.OPERATOR]


def test_times_stored_in_minutes_or_hours_are_read(tmp_path):
    """protobuf-net stores a time on a whole hour in hours and one on a whole minute in minutes: those records keep
    their time (and their place), the step of every reading stays one second."""
    R = SA.harvest(n_pass=1, n=100, turn=0, start="2026-09-10 13:59:30")
    _export(tmp_path, sessions=[R])
    df, _ = A.decode(str(tmp_path), None, log=_quiet)
    assert len(df) == 100
    t = pd.to_datetime(df.Time)
    assert t.iloc[30] == pd.Timestamp("2026-09-10 14:00:00") and t.iloc[90] == pd.Timestamp("2026-09-10 14:01:00")
    assert (t.diff().dropna() == pd.Timedelta(seconds=1)).all()
    assert (df.Duration_s == 1.0).all()
    assert df.Time.iloc[0] == "2026-09-10 13:59:30.0"


def test_a_pause_takes_the_logging_interval(tmp_path):
    R = SA.harvest(n_pass=2, n=20, turn=0, gap_s=300)
    _export(tmp_path, sessions=[R])
    df, rep = A.decode(str(tmp_path), None, log=_quiet)
    assert (df.Duration_s == 1.0).all() and rep["details"][0]["interval_s"] == 1.0


def test_records_without_area_or_position_are_kept_aside_with_their_mass(tmp_path):
    R = SA.harvest(n_pass=1, n=30, turn=0)
    R[5] = dict(R[5], dist=0.0, area=0.0, wet_lb=3.0)       # grain logged on a record that moved nowhere
    R[6] = dict(R[6], lon=0.0, lat=0.0)
    _export(tmp_path, sessions=[R])
    df, rep = A.decode(str(tmp_path), None, log=_quiet)
    assert len(df) == 28 and rep["pre_step"]["no_area"] == 1 and rep["pre_step"]["no_position"] == 1
    assert rep["calibration"]["wet_lb_aside"] == pytest.approx(3.0)
    assert any("no distance or no width" in w and "3.00 lb" in w for w in rep["warnings"])
    assert any("no position" in w for w in rep["warnings"])


def test_other_units_and_values_named_only_in_the_meter_file(tmp_path):
    """kg, km/h and ft in the records, and records whose values carry only their working data id: the Meter file of
    the operation names them; the readings are the same as those of the plain export."""
    R = SA.harvest(n_pass=2, n=25)
    _export(tmp_path / "a", sessions=[R])
    _export(tmp_path / "b", sessions=[R], units={"wet": "kg", "speed": "km1hr-1", "swath": "ft"}, inline=False)
    a, _ = A.decode(str(tmp_path / "a"), None, log=_quiet)
    b, rep = A.decode(str(tmp_path / "b"), None, log=_quiet)
    for c in ("Distance_f", "Swth_Wdth_", "Speed_mph_", "Yld_Mass_W", "Yld_Vol_Dr", "Moisture__", "Track_deg_"):
        assert np.allclose(a[c].to_numpy(float), b[c].to_numpy(float), rtol=1e-9), c
    assert rep["details"][0]["units"]["vrYieldWetMass"] == "kg"


def test_a_wet_mass_with_no_unit_is_read_as_lb_and_said(tmp_path, monkeypatch):
    """A wet mass that names no unit, neither in the record nor in the Meter file, is read as lb per record (the
    readings equal those of the plain export) and the warnings say so once, as for the other values."""
    R = SA.harvest(n_pass=2, n=25)
    _export(tmp_path / "a", sessions=[R])
    _export(tmp_path / "b", sessions=[R], inline=False)
    a, rep_a = A.decode(str(tmp_path / "a"), None, log=_quiet)
    assert not any("carries no unit" in w for w in rep_a["warnings"])
    meter = A._meter

    def no_wet_unit(path):
        return {i: (code, None if code == A.WET_MASS else unit) for i, (code, unit) in meter(path).items()}
    monkeypatch.setattr(A, "_meter", no_wet_unit)
    b, rep = A.decode(str(tmp_path / "b"), None, log=_quiet)
    said = [w for w in rep["warnings"] if "carries no unit" in w]
    assert said == ["the wet mass (vrYieldWetMass) carries no unit: read as lb per record"]
    assert np.allclose(a["Yld_Mass_W"].to_numpy(float), b["Yld_Mass_W"].to_numpy(float), rtol=1e-12)


def test_the_scan_is_kept_until_a_file_changes_and_detect_walks_once(tmp_path, monkeypatch):
    """probe, explain, list_units and decode share one scan of a root (the operation files are read once) until a
    file of the export changes; detect() walks a root without ADAPT exports for the probe only (the note about
    exports without a harvest is looked for in the same walk as the ISOXML one)."""
    E = _export(tmp_path / "x", sessions=[SA.harvest(n_pass=1, n=20, turn=0)])
    root = str(tmp_path / "x")
    S1 = A.scan(root)
    assert A.scan(root) is S1 and A.probe(root) is not None and A.scan(root) is S1
    op = os.path.join(E["folder"], "adm", "documents", f"OperationData{E['op_ids'][0]}.adm")
    with open(op, "ab") as fh:
        fh.write(SA.record(SA.harvest(n_pass=1, n=1, turn=0, start="2026-09-10 15:00:00")[0]))
    S2 = A.scan(root)
    assert S2 is not S1 and S2["sessions"][0].n_records == S1["sessions"][0].n_records + 1
    # a root with no ADAPT export: find_exports is walked by the probe only
    other = tmp_path / "plain"
    other.mkdir()
    (other / "notes.txt").write_text("nothing to read", encoding="utf-8")
    calls = []
    real = A.find_exports
    monkeypatch.setattr(A, "find_exports", lambda r: calls.append(r) or real(r))
    cands = detect.detect([str(other)])
    assert not cands and "Nothing usable was recognised" in cands.message
    assert len(calls) == 1


def test_the_same_session_in_two_exports_is_read_once(tmp_path):
    """Two exports handed out together, the second holding the first's session again (other ids in its files) and a
    later one: one candidate, three units, the twin read once; the probe's folder holds both exports."""
    R1, R2 = SA.harvest(n_pass=2, n=20), SA.harvest(n_pass=2, n=20, start="2026-09-12 09:00:01")
    _export(tmp_path / "in", "x1", sessions=[R1], id_base=-100)
    _export(tmp_path / "in", "x2", sessions=[R1, R2], id_base=-9000)
    pr = A.probe(str(tmp_path / "in"))
    assert os.path.normcase(pr.root) == os.path.normcase(str(tmp_path / "in"))
    assert "1 other export(s) hold only the same sessions" in pr.summary
    assert any("more than one export" in w for w in pr.warnings)
    units = A.list_units(pr.root)
    assert len(units) == 2 and all(u.id.startswith("x2|") for u in units)
    df, _ = A.decode(pr.root, None, log=_quiet)
    assert len(df) == 2 * 40


def test_damaged_and_empty_files_are_named_and_the_rest_is_read(tmp_path):
    R = SA.harvest(n_pass=2, n=20)
    _export(tmp_path, sessions=[R], empty_op=True, truncate=30, errors=["SYN0001.tlo"])
    pr = A.probe(str(tmp_path))
    assert pr is not None and pr.n_files == 1
    assert any("1 operation file(s) hold no record" in w for w in pr.warnings)
    assert any("errors.log: SYN0001.tlo" in w for w in pr.warnings)
    assert any("ends inside a record" in w for w in pr.warnings)
    df, rep = A.decode(str(tmp_path), None, log=_quiet)
    assert len(df) == 39 and rep["n_records_read"] == 43       # the last record is cut short


def test_crop_option_replaces_the_catalog_crop(tmp_path):
    _export(tmp_path, sessions=[SA.harvest(n_pass=1, n=20, turn=0)], crop="Barley", tw_lb_bu=48.0,
            moisture_std=14.8)
    df, rep = A.decode(str(tmp_path), None, log=_quiet)
    assert rep["monitor_product"]["crop"] == "barley"
    assert np.allclose(df.Yld_Vol_We, df.Yld_Mass_W / 48.0, rtol=1e-9)
    df2, rep2 = A.decode(str(tmp_path), None, C.DecodeOptions(crop="wheat", shrink="one_sided"), log=_quiet)
    assert np.allclose(df2.Yld_Vol_We, df2.Yld_Mass_W / 60.0, rtol=1e-9)
    assert set(df2.Product) == {C.product_name("wheat")}
    assert any("replaced by 'wheat'" in w for w in rep2["warnings"])


def test_an_export_without_a_harvest_is_named_not_passed_over(tmp_path):
    _export(tmp_path, sessions=[SA.harvest(n_pass=1, n=10, turn=0)], op_type=2)
    assert A.probe(str(tmp_path)) is None
    why = A.explain(str(tmp_path))
    assert "none of its operations is a harvest" in why and "sowing and planting" in why
    cands = detect.detect([str(tmp_path)])
    assert not cands and "An ADAPT export was found" in cands.message and "sowing and planting" in cands.message


# ------------------------------------------------------------------------------------------------ detect and run
def test_detect_lists_a_zip_of_zipped_exports_as_one_raw_dataset(tmp_path):
    R1, R2 = SA.harvest(n_pass=2, n=20), SA.harvest(n_pass=2, n=20, start="2026-09-12 09:00:01")
    a = _export(tmp_path / "src", "first", sessions=[R1], id_base=-100)["folder"]
    b = _export(tmp_path / "src", "second", sessions=[R1, R2], id_base=-9000)["folder"]
    za, zb = SA.zip_folder(a, str(tmp_path / "first.zip")), SA.zip_folder(b, str(tmp_path / "second.zip"))
    z = SA.zip_zips([za, zb], str(tmp_path / "Synthetic exports.zip"))
    roots = detect.unpack([z], str(tmp_path / "work"), log=_quiet)
    cands = detect.detect(roots)
    raw = [c for c in cands if c["kind"] == "raw"]
    assert [c["decoder"] for c in raw] == ["adapt_adm"] and "2 harvest session(s)" in raw[0]["label"]
    assert "ADAPT harvest exports" in detect.SUPPORTED_TEXT
    assert detect.default_options("adapt_adm").shrink == "one_sided"
    assert ".adm" in detect.RAW_EXTS


def test_run_decodes_imports_as_a_point_file_and_cleans(tmp_path):
    from engine import run as er
    from engine import sms_import as si
    R = SA.harvest(n_pass=6, n=60, turn=4)
    _export(tmp_path / "in", sessions=[R])
    cands = er.open_input([str(tmp_path / "in")], str(tmp_path / "work"), log=_quiet)
    cand = next(c for c in cands if c.get("decoder") == "adapt_adm")
    dec = er.decode(cand, None, None, str(tmp_path / "work"), log=_quiet)
    assert dec["n"] == 360 and dec["source"]["format"] == "adapt_adm"
    info = pyogrio.read_info(dec["shp"])
    assert "Operator" in list(info["fields"]) and int(info["features"]) == 360
    assert si.format_family("adapt_adm") == "point" and er.import_format(dec["source"]) == "adapt_adm"
    shp, n, rec = er.import_as_sms(dec["shp"], dec["tag"], str(tmp_path / "work" / "imported"),
                                   crop=dec["report"].get("crop_name"), monitor=dec["report"]["monitor_product"],
                                   fmt="adapt_adm", log=_quiet)
    assert n == 360 and rec["family"] == "point" and rec["resolved"]["min_yield"] == 0.0
    assert rec["resolved"]["max_yield"] is None and rec["resolved"]["test_weight_lb_bu"] == 60.0
    R2 = er.clean(shp, str(tmp_path / "work" / "out"), log=_quiet, source=dec["source"])
    assert os.path.isfile(R2["files"]["difm_ready_zip"]) and 0 < R2["n_kept"] <= 360
    c = pyogrio.read_dataframe(R2["files"]["difm_ready_shp"], read_geometry=False)
    assert len(c) == R2["n_kept"] and set(c.Src_Fmt) == {"adapt_adm"}
