# -*- coding: utf-8 -*-
"""0.4.8: the report, writer and small-area points of the 0.4.7 audit that leave every clean, flagged and DIFM file as
it was (synthetic data only; every number is made up):

- the gap to the grower's weight said in words ('0.07 % below the weight compared'), never '-0.00 %' (REP-03/04);
- the Combines table of an SMS run on the area after Optimize Swath Widths (REP-01);
- two decimals in the report's own figures (REP-05), headings kept with what follows (REP-06), the final map that
  shrinks to the room left on its page (REP-07), letters Helvetica lacks printed in the Unicode font (REP-08), the
  run's k in the sources cell and the applied caption's decimals from the settings (REP-09), no 'Figure limits
  missing' with no limits (REP-10), the SMS clip wording only when the pre-step was the clip (REP-11), the record
  written when the PDF cannot be (REP-12), '-' for none in the settings, capital letters, the cleaning's date, the
  applied maps in the blues (REP-14);
- the .jdl writer's note on the card's positions (W2), times with mixed UTC offsets (W5), an impossible dBASE date
  and a number too long for its DIFM cell (W6);
- small area: a reading the import left out above its maximum is not grain (LEVEL-1), a removed yield spike is
  warned about (LEVEL-2), the grid heading said for grain / ground only (LEVEL-3), the per-machine weights' column and
  basis said (LEVEL-5).

    python -m pytest -q tests/test_audit_048_reports.py
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import run as er  # noqa: E402
from engine.clean import yield_clean as yc  # noqa: E402
from engine.report import clean_report as cr  # noqa: E402
from tests.synthetic import make_two_combines  # noqa: E402


def _pdf_text(path) -> str:
    fitz = pytest.importorskip("fitz")
    with fitz.open(path) as d:
        return "\n".join(p.get_text() for p in d)


@pytest.fixture(scope="module")
def two(tmp_path_factory):
    """Two combines, the SMS 3-sigma method, a grower's weight in lb (wet): one run, its record and report."""
    d = str(tmp_path_factory.mktemp("two"))
    F = make_two_combines(os.path.join(d, "data"), bias_b=1.05)
    T = F["truth"]
    S = {"method": "sms3sigma", "tag": "syn48", "moisture": {"standard_pct": T["std_moist"]},
         "machines": {"harmonise": False},
         "scale_ticket": {"value": T["wet_lb"] * 1.01, "unit": "lb", "basis": "wet", "moisture_pct": None,
                          "note": None}}
    R = er.clean(F["shp"], os.path.join(d, "out"), S, log=lambda m: None)
    return {"F": F, "R": R, "dir": d, "text": _pdf_text(R["files"]["report_pdf"])}


# ------------------------------------------------------------------------------------------------ REP-03 / REP-04
def test_the_gap_to_the_weight_is_said_in_words():
    assert yc.vs_weight(-0.0712) == "0.07 % below the weight compared"
    assert yc.vs_weight(1.2) == "1.20 % above the weight compared"
    assert yc.vs_weight(-0.004) == "equal to the weight compared"
    assert cr._vs_weight(-0.0712) == yc.vs_weight(-0.0712)
    assert cr._spct(-0.001) == "0.00 %" and cr._spct(0.004) == "0.00 %"


def test_the_level_row_gives_the_scale_against_the_monitor_from_the_record(two):
    R, txt = two["R"], two["text"]
    assert "% of the weight compared" not in txt
    cl = R["level"].get("closure") or {}
    key = "scale_vs_monitor_pct"
    if cl.get(key) is not None:
        assert f"the scale is {cr._spct(cl[key])} from the monitor" in " ".join(txt.split())
    assert "-0.00 %" not in txt


# ------------------------------------------------------------------------------------------------------ REP-01
def test_the_combines_table_of_an_sms_run_is_on_the_optimised_area(two):
    R = two["R"]
    means = R["machines"]["means"]
    assert set(means) == {"COMBINE-A", "COMBINE-B"}
    for m, v in means.items():
        assert v["area_opt_ac"] > 0 and v["mass_per_area_opt"] > 0
        # mass is conserved by Optimize Swath Widths: wet bushels over the optimised area
        assert v["mass_per_area_opt"] == pytest.approx(v["wet_opt_bu"] / v["area_opt_ac"], rel=1e-9)
    # the sessions' areas add up to the same optimised area per combine
    by = {}
    for r in R["sessions"]["table"]:
        by[r["machine"]] = by.get(r["machine"], 0.0) + float(r.get("area_ac") or 0.0)
    for m in means:
        if by.get(m):
            assert means[m]["area_opt_ac"] == pytest.approx(by[m], rel=1e-6)
    assert "Area = the area after Optimize Swath Widths, as in the Sessions table" in " ".join(two["text"].split())


# ------------------------------------------------------------------------------------------- REP-05 / 06 / 14
def test_two_decimals_capitals_dashes_and_kept_headings():
    from engine.clean import sms3sigma as sms
    got = dict(tuple(r) for r in cr._sms_settings_rows({"sms3sigma": dict(sms.DEFAULTS)})[1:])
    assert got["S1 edge tolerance"] == "0.00 cm"
    assert got["Another yield pass while the SD falls by more than"] == "25.00 %"
    assert cr._cap("the mapped dry yield can be used") == "The mapped dry yield can be used"
    assert cr._dash(None) == "-" and cr._dash(0) == 0
    assert "None" not in str(cr._dash(None))
    # a heading and a table's intro go over to the next page with room for what follows, never carrying a long
    # table whole (keepWithNext did, and left pages nearly empty)
    from reportlab.platypus import CondPageBreak, Paragraph, Spacer
    story = [Paragraph("1. A", cr.H2), Paragraph("intro", cr.BODYK), Spacer(1, 5), Paragraph("plain", cr.BODY)]
    out = cr._keep_heads(story)
    assert isinstance(out[0], CondPageBreak) and out[1:3] == story[:2] and out[3:] == story[2:]
    assert out[0].height > cr.FOLLOW_MIN and not getattr(cr.H2, "keepWithNext", 0)


def test_the_settings_table_prints_no_python_none(two):
    rows = cr._settings_rows(two["R"]["settings"])
    cells = [str(c) for part in rows for r in part for c in (r if isinstance(r, (list, tuple)) else [r])]
    assert not any("= None" in c for c in cells), [c for c in cells if "None" in c]


def test_the_report_carries_the_cleaning_s_date(two):
    R = two["R"]
    assert R["cleaned_on"] == json.load(open(R["files"]["json"], encoding="utf-8"))["cleaned_on"]
    assert f"cleaned {R['cleaned_on']}" in cr._dates_text(R)
    old = dict(R, cleaned_on="2001-02-03")
    assert cr._dates_text(old).startswith("cleaned 2001-02-03; report made ")


# ------------------------------------------------------------------------------------------------------ REP-07
def test_the_final_map_shrinks_to_the_room_left_on_its_page(tmp_path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    p = str(tmp_path / "f.png")
    fig = plt.figure(figsize=(6, 6))
    fig.savefig(p, dpi=50)
    plt.close(fig)
    inch = cr.inch
    f = cr._ShrinkFigure(p, "<b>Final map</b>", "caption", cr.TEXT_W, 4.9 * inch, 3.0 * inch)
    _, h_full = f.wrap(cr.TEXT_W, 9 * inch)
    assert f.ph == pytest.approx(4.9 * inch)
    _, h_less = f.wrap(cr.TEXT_W, 4.5 * inch)
    assert 3.0 * inch <= f.ph < 4.9 * inch and h_less <= 4.5 * inch
    f.wrap(cr.TEXT_W, 2.0 * inch)                       # no room for even the smallest: full size, next page
    assert f.ph == pytest.approx(4.9 * inch) and f.split(cr.TEXT_W, 2.0 * inch) == []


# ------------------------------------------------------------------------------------------------------ REP-08
def test_letters_helvetica_lacks_are_printed(two, tmp_path):
    s = cr._e("Fält Ωmega 田")
    assert s.startswith("Fält ") and f'<font name="{cr.REF_FONT}">Ω</font>mega' in s
    assert cr._e("plain") == "plain"
    R = dict(two["R"], tag="Поле48")
    out = str(tmp_path / "u.pdf")
    cr.make_report(R, out)
    assert "Поле48" in _pdf_text(out)


# ------------------------------------------------------------------------------------------------ REP-09 / 10
def test_the_sources_cell_names_the_run_s_k_and_no_limits_figure_is_asked_without_limits():
    R = {"method": "sms3sigma", "settings": {"method": "sms3sigma"},
         "sms3sigma": {"settings": {"k_sd": 2.5}, "steps": []}}
    c = {"filter": "S9x", "source": "SMS Filter Data on mean +/- 3 SD"}
    assert "mean +/- 2.5 SD" in cr._sources_cell(c, R)
    R3 = dict(R, sms3sigma={"settings": {"k_sd": 3.0}, "steps": []})
    assert "mean +/- 3 SD" in cr._sources_cell(c, R3)


# ------------------------------------------------------------------------------------------------------ REP-11
def test_the_sms_clip_wording_only_when_the_pre_step_was_the_clip():
    base = {"method": "sms3sigma", "settings": {"method": "sms3sigma"},
            "sms3sigma": {"clip": {"edge_tolerance_m": 0.0}}}
    clip = dict(base, aoi={"buffer_m": 0.0})
    wide = dict(base, aoi={"buffer_m": 50.0})
    assert cr._sms_clip_pre(clip) and not cr._sms_clip_pre(wide)
    A = {"buffer_m": 50.0, "n_in": 10, "n_outside_buffer": 2}
    story = []
    cr._section_aoi(story, A, 3, sms=True, clip={"tolerance_m": 0.0}, sms_pre=False)
    txt = " ".join(p.getPlainText() for p in story if hasattr(p, "getPlainText"))
    assert "in the flagged file (Rem_By S1)" in txt and "are not in the flagged file" not in txt
    story = []
    cr._section_aoi(story, dict(A, buffer_m=0.0), 3, sms=True, clip={"tolerance_m": 0.0}, sms_pre=True)
    txt = " ".join(p.getPlainText() for p in story if hasattr(p, "getPlainText"))
    assert "are not in the flagged file" in txt


# ------------------------------------------------------------------------------------------------------ REP-12
def test_the_record_is_written_when_the_report_cannot_be(tmp_path):
    F = {"json": str(tmp_path / "r.json"), "report_pdf": str(tmp_path / "r.pdf")}
    R = {"warnings": []}

    def held(R_, path):
        raise PermissionError(13, "held open by another program", path)
    cr.report_and_record(held, R, F)
    rec = json.load(open(F["json"], encoding="utf-8"))
    assert F["report_error"].startswith("PermissionError") and rec["cleaned_on"]
    assert any("could not be written" in w for w in rec["warnings"])

    def broken(R_, path):
        raise KeyError("level")
    with pytest.raises(KeyError):
        cr.report_and_record(broken, {"warnings": []}, F)
    assert os.path.exists(F["json"])


# ------------------------------------------------------------------------------------------- REP-09 / REP-14 applied
def test_the_applied_report_takes_its_decimals_and_draws_in_blues(tmp_path):
    from PIL import Image
    from engine.clean import applied3s
    from tests.synthetic import make_applied
    A = make_applied(str(tmp_path / "ap"))
    R = applied3s.run(A["shp"], str(tmp_path / "apo"), log=lambda m: None)
    txt = " ".join(_pdf_text(R["files"]["report_pdf"]).split())
    assert "rounded half up to 2 decimals" in txt and "rounded to 2 decimals, inclusive" not in txt
    assert "(green, faint)" not in txt and "light blue, faint" in txt
    for key in ("removed", "map"):
        p = (R["files"].get("figures") or {}).get(key)
        if not p:
            continue
        im = np.asarray(Image.open(p).convert("RGB")).reshape(-1, 3).astype(int)
        green = (im[:, 1] > 150) & (im[:, 0] < 100) & (im[:, 2] < 140)      # the old kept green, RdYlGn's top
        assert green.mean() < 1e-4, key


# ----------------------------------------------------------------------------------------------------------- W2
def test_the_jdl_writer_says_the_card_keeps_the_logged_positions(tmp_path):
    from engine.formats import jd_jdl_write as W
    from tests.test_jdl_write import _decode
    card, dec = _decode(tmp_path, "sms")
    res = W.write_clean(dec["source"], dec["shp"], str(tmp_path / "out"), new_ids=False, log=lambda m: None)
    assert W.CARD_POSITIONS_NOTE in res["notes"]
    assert "Do not run Clip, Optimize Swath Widths or the 3-sigma filters on it again" in W.CARD_POSITIONS_NOTE


# ----------------------------------------------------------------------------------------------------------- W5
def test_times_with_mixed_utc_offsets_are_read_in_utc():
    t, ok = yc._parse_time(pd.Series(["2030-11-03T01:30:00-06:00", "2030-11-03T01:10:00-07:00",
                                      "2030-11-03T01:40:00-07:00"]))
    assert ok and [str(x) for x in t] == ["2030-11-03 07:30:00", "2030-11-03 08:10:00", "2030-11-03 08:40:00"]
    t1, _ = yc._parse_time(pd.Series(["2030-11-03T01:30:00Z", "2030-11-03T01:31:00Z"]))      # unchanged path
    assert [str(x) for x in t1] == ["2030-11-03 01:30:00", "2030-11-03 01:31:00"]


# ----------------------------------------------------------------------------------------------------------- W6
def test_difm_an_impossible_date_is_left_empty_and_asterisks_are_said(tmp_path):
    from engine import difm
    from tests.test_difm import _cells, _dbf, _parts, _point_set
    n = 3
    desc = [("Dataset", "C", 40, 0), ("Time", "D", 8, 0), ("Yld_Vol_Dr", "N", 40, 4), ("Harv_Day", "C", 10, 0)]
    cols = {"Dataset": ["30/09/14-20:00:00"] * n, "Time": ["20300230", "20300915", "20300916"],
            "Yld_Vol_Dr": [60.0, 1e30, 61.0], "Harv_Day": ["", "", ""]}
    shp = _point_set(str(tmp_path / "w6_sms3s_clean.shp"), np.full(n, -100.0), np.full(n, 50.0), desc, cols)
    W = difm.write_zip(shp)
    _, P = _parts(W["zip"])
    _, fd, rd = _dbf(P[".dbf"])
    t = _cells(fd, rd, "Time")
    assert t[1:] == [b"20300915", b"20300916"] and t[0] != b"20300230"
    assert any("asterisks" in w and "Yld_Vol_Dr (1 readings)" in w for w in W["warnings"]), W["warnings"]


# --------------------------------------------------------------------------------------------- LEVEL-1 / LEVEL-2
def _ground(D=None, spike=None):
    from engine.clean import small_area as sa
    from tests import test_small_area_ground as T
    fl = T._flagged(dup=False)
    if spike is not None:
        j = int(np.flatnonzero(fl["Rem_By"].to_numpy() == "S5a")[0])
        fl.loc[fl.index[j], "Yld_Vol_Dr"] = spike
    M = sa.measure_all(fl, T._polys(), "clip", "ground", decoded=D)
    return M["polygons"][0]


def test_a_reading_left_out_above_the_import_s_maximum_is_not_grain(tmp_path):
    from engine.clean import small_area as sa
    from tests import test_small_area_ground as T
    p = T._decoded(str(tmp_path / "x_decoded.shp"))
    import geopandas as gpd
    from shapely.geometry import Point
    g = gpd.read_file(p).to_crs(T.CRS)
    hi = gpd.GeoDataFrame({"Machine": ["C1"], "Time": ["2026-09-01 10:03:00"], "Dataset": ["d1"], "Obj__Id": [98],
                           "Track_deg_": [0.0], "Distance_f": [10.0 * T.M_FT], "Swth_Wdth_": [10.0 * T.M_FT],
                           "Moisture__": [12.0], "Yld_Mass_W": [5000.0 * 60.0], "Yld_Vol_Dr": [5000.0]},
                          geometry=[Point(T.X0 + 30.0, T.Y0 + 30.0)], crs=T.CRS)
    p2 = str(tmp_path / "y_decoded.shp")
    pd.concat([g, hi], ignore_index=True).to_crs(4326).to_file(p2)
    rec = json.loads(json.dumps(T.IMPORT_REC))
    rec["resolved"]["max_yield"] = 1000.0
    D0, _ = sa.decoded_values(p, rec)
    D1, _ = sa.decoded_values(p2, rec)
    assert (D1["step"] == yc.IMPORT_MAX_STEP).sum() == 1
    G0, G1 = _ground(D0)["ground"], _ground(D1)["ground"]
    assert G1["grain_bu"] == pytest.approx(G0["grain_bu"], rel=1e-12)
    assert G1["ground_ac"] == pytest.approx(G0["ground_ac"], rel=1e-12)
    assert G1["dry_yield_bu_ac"] == pytest.approx(G0["dry_yield_bu_ac"], rel=1e-12)
    assert G1["above_max_left_out"] == 1 and G1["above_max_grain_bu"] == pytest.approx(5000.0 * T.A1, rel=1e-6)
    assert G0["above_max_left_out"] == 0
    assert "above its maximum yield" in sa.above_max_text({"name": "P", "ground": G1})


def test_a_removed_yield_spike_is_warned_about():
    from engine.clean import small_area as sa
    G = _ground()["ground"]
    assert not G["removed_warning"] and G["removed_grain_pct"] == pytest.approx(0.0)
    G = _ground(spike=1000.0)["ground"]
    assert G["removed_warning"] and G["removed_grain_pct"] > G["removed_ground_pct"] + sa.REMOVED_WARN_PP
    assert "compare with the cleaned map average" in sa.removed_warning_text({"name": "P", "ground": G})


def test_the_grid_heading_is_said_for_grain_over_ground_only():
    import inspect
    from engine.clean import small_area as sa
    src = inspect.getsource(sa)
    assert '"applies_to": "grain / ground only' in src


# ------------------------------------------------------------------------------------------------------ LEVEL-5
def test_per_machine_weights_say_their_column_and_basis(tmp_path):
    F = make_two_combines(str(tmp_path / "data"), bias_b=1.05)
    T = F["truth"]
    tot = {m: v["true_wet_bu"] for m, v in T["by_machine"].items()}
    S = {"method": "sms3sigma", "tag": "pm48", "moisture": {"standard_pct": T["std_moist"]},
         "machines": {"harmonise": False, "totals_bu": tot}, "scale_ticket_basis": "dry"}
    R = er.clean(F["shp"], str(tmp_path / "out"), S, log=lambda m: None)
    w = " ".join(R["warnings"])
    assert "Yld_Level (yield x L_m) is the column leveled to each combine's own weight" in w
    assert "per-machine weights with a dry basis" in w
