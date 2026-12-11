# -*- coding: utf-8 -*-
"""0.4.4: step 2's two maps (app/oced.py all_view, all_left, ready_map_view, step2_raw), through Streamlit's AppTest and
the app's own functions, synthetic data only (tests/synthetic.py), the app as it runs (marker lazy_tabs).

Map 1 'Raw data · all readings': the file read as SMS's default import reads it but with the min. yield volume at
0.00 bu/ac and the max. yield volume at 10,000.00 bu/ac, every reading for viewing only, written under
<work>/all_readings/ (not in the work's record); the readings the import settings of Map 2 leave out are counted under
it, with their reason, and drawn in light blue (#009CDE). Map 2 'Ready for the cleaning · SMS default import' (or
· your import settings, · the file as it is) is always drawn: the settings in use, SMS's default in one line or the
settings changed (before → after), and that the cleaning starts from it. The cleaning and the import in use are the
same whether step 2 was opened or not.

    python -m pytest -q tests/test_v044_all_readings.py
"""
from __future__ import annotations

import json
import os
import re
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tests.app_steps import _apply_import, by_key  # noqa: E402
from tests.synthetic import make_field  # noqa: E402
from tests.test_app_tabs import Drive, _open  # noqa: E402
from tests.test_v043_map_titles import _at, _flat, _map_titles  # noqa: E402

pytestmark = pytest.mark.lazy_tabs


@pytest.fixture(scope="module")
def field(tmp_path_factory):
    return make_field(str(tmp_path_factory.mktemp("field_v044_all")))


def _D(d):
    return d.at.session_state["datasets"][d.at.session_state["active"]]


def _caption(fl, start: str) -> str:
    return next(v for t, v in fl if t == "caption" and v.startswith(start))


def _ns():
    """The text functions of Map 1 and Map 2 with the globals they need (no page run)."""
    from engine import sms_import as si
    from tests.test_app_fixes import _app_defs
    return _app_defs({"si": si}, "ALL_MIN_YIELD", "ALL_MAX_YIELD", "ALL_LEFT_HEX", "ALL_LEFT_NAME", "_fmt_setting",
                     "_min_num", "_min_text", "left_reason_text", "all_left_caption", "settings_in_use_text",
                     "ALL_LEFT_FILL", "ALL_LEFT_LINE", "ALL_LEFT_LABEL", "_lower_first", "import_values_text")


class _NoCache:
    """st with cache_data as a plain decorator (all_left's read without Streamlit's cache)."""

    @staticmethod
    def cache_data(*a, **k):
        return lambda f: f


def _left_ns(workdir, cached=None):
    """all_left with its globals (the engine's import, its own read of both imports, or `cached` in place of it)."""
    import ntpath

    import pandas as pd
    from engine import sms_import as si
    from engine import works as ew
    from tests.test_app_fixes import _app_defs

    class SS:
        pass
    ss = SS()
    ss.workdir = str(workdir)
    ns = _app_defs({"si": si, "ew": ew, "ss": ss, "st": _NoCache, "json": json, "os": os, "np": np, "pd": pd,
                    "re": re, "ntpath": ntpath},
                   "ALL_LEFT_SPINNER", "_norm_p", "_point_count", "_file_ver", "_json_plain", "_PATH_START",
                   "_PATH_CHAR", "_PATH_IN_TEXT", "_error_reason", "_all_left_cached", "all_left")
    if cached is not None:
        ns["_all_left_cached"] = cached
    return ns


def _imp(src, R):
    """A record of an import as all_left reads it (the app's sms_import of a dataset or of Map 1)."""
    return {"resolved": R, "all_readings": str(src), "family": R.get("family"), "sources": R.get("sources") or {}}


def test_the_settings_in_use_every_value_with_two_decimals_and_its_unit():
    ns = _ns()
    RS = {"product": "wheat", "test_weight_lb_bu": 60.0, "dry_moisture_pct": 13.5, "expand_dry_moisture": False,
          "use_manual_swath": True, "manual_swath_ft": 30.0, "use_manual_moisture": False, "manual_moisture_pct": None,
          "min_yield": 5.0, "max_yield": None, "start_delay_s": 2.0, "stop_delay_s": 0.0, "flow_shift_s": 0.0}
    assert ns["settings_in_use_text"](RS) == (
        "Import settings in use: product wheat · weight to volume 60.00 lb/bu · dry moisture 13.50 % · expand dry "
        "moisture off · manual swath on (30.00 ft) · manual moisture off · min. yield volume 5.00 bu/ac · max. yield "
        "volume none · start delay 2.00 s · stop delay 0.00 s · flow shift 0.00 s")
    # a min. yield volume two decimals would hide keeps its own (as the list of the settings changed)
    assert ns["_min_text"](0.004) == "0.004 bu/ac" and ns["_min_text"](10000.0) == "10,000.00 bu/ac"
    assert ns["_min_text"](None) == "none"
    # a product not known, no weight: said, never a made-up number
    t = ns["settings_in_use_text"](dict(RS, product=None, test_weight_lb_bu=None))
    assert "product not known" in t and "weight to volume none" in t


def test_the_caption_of_map_1_counts_the_readings_left_out_with_their_reasons():
    ns = _ns()
    RS = {"min_yield": 5.0, "max_yield": 300.0, "start_delay_s": 2.0, "stop_delay_s": 1.5}
    L = {"known": True, "n": 40, "by": {"below the min. yield volume": 25, "above the max. yield volume": 10,
                                        "start delay": 4, "stop delay": 1}, "extra": 0}
    assert ns["all_left_caption"](L, RS) == (
        "40 readings left out by the import settings of Map 2 (25 below the min. yield volume of 5.00 bu/ac; 10 above "
        "the max. yield volume of 300.00 bu/ac; 4 in the start delay of 2.00 s; 1 in the stop delay of 1.50 s), "
        "drawn in light blue (#009CDE) on this map.")
    assert ns["all_left_caption"]({"known": True, "n": 0, "by": {}, "extra": 0}, RS) == (
        "0 readings left out by the import settings of Map 2: every reading of this map is in Map 2.")
    # readings Map 2 keeps beyond Map 1's limits (a max. above 10,000 bu/ac, no minimum): said
    t = ns["all_left_caption"]({"known": True, "n": 0, "by": {}, "extra": 3}, RS)
    assert t.endswith(" 3 readings of Map 2 lie outside 0.00-10,000.00 bu/ac (or have no yield) and are not on this "
                      "map.")
    t = ns["all_left_caption"]({"known": False, "why": "Map 2 is imported from other readings"}, RS)
    assert t == ("The readings the import settings of Map 2 leave out cannot be shown on this map: Map 2 is imported "
                 "from other readings.")
    # the colour: Olds College's light blue, outlined in navy, named in the legend
    assert ns["ALL_LEFT_HEX"] == "#009CDE" and ns["ALL_LEFT_FILL"][:3] == [0, 156, 222]
    assert ns["ALL_LEFT_LINE"][:3] == [0, 53, 142] and ns["ALL_LEFT_NAME"] == "light blue"


def _without_base(text: str, base) -> str:
    """`text` with every spelling of the pytest base folder `base` taken out: the work record stores paths, and the
    base folder's own name may hold any word (a --basetemp named after this test file holds '_all_readings')."""
    base = os.path.abspath(str(base))
    forms = {base, base.replace("\\", "/")}
    for f in list(forms):
        forms.add(json.dumps(f)[1:-1])                      # as written inside a JSON string (backslashes doubled)
    for f in sorted(forms, key=len, reverse=True):
        text = re.sub(re.escape(f), "<base>", text, flags=re.IGNORECASE)
    return text


def test_the_base_folder_is_taken_out_before_the_record_is_read():
    """The check below holds whatever the pytest base folder is called (a path with '_all_readings' in it)."""
    base = os.path.join(os.path.abspath(os.sep), "t", "test_v044_all_readings")
    rec = json.dumps({"input": os.path.join(base, "ws", "20260101-000000_x", "input", "a.shp"),
                      "posix": os.path.join(base, "f", "b.shp").replace("\\", "/")})
    out = _without_base(rec, base)
    assert "_all_readings" not in out and out.count("<base>") == 2
    assert "_all_readings" in _without_base(json.dumps({"side": "x_all_readings.json"}), base)


def test_map_1_every_reading_and_map_2_always_with_sms_default(field, tmp_path, tmp_path_factory, monkeypatch):
    d = Drive(tmp_path / "ws", monkeypatch)
    _open(d, field["shp"])
    D0 = json.dumps(_D(d), sort_keys=True, default=str)
    d.open(2)
    fl = _flat(d.at)
    assert _map_titles(fl) == [(1, "Raw data · all readings"), (2, "Ready for the cleaning · SMS default import"),
                               (3, "Harvest replay · the data in use")]
    # Map 1: SMS's default with the limits 0.00-10,000.00 bu/ac, said under its title; nothing of Map 2 left out
    b = [re.sub(r"<[^>]+>", "", v) for t, v in fl if t == "markdown" and "oced-badge" in v]
    assert b[0] == "SMS default wheat · 60.00 lb/bu · 13.50 % · every reading (min. 0.00 bu/ac, max. 10,000.00 bu/ac)"
    assert _caption(fl, "Every reading of the file, for viewing only: SMS's default import with the min. yield volume "
                        "at 0.00 bu/ac and the max. yield volume at 10,000.00 bu/ac.")
    assert _caption(fl, "0 readings left out by the import settings of Map 2")
    # Map 2: the settings in use, SMS's default in one line, the cleaning starts from it
    i2 = _at(fl, lambda e: e[0] == "markdown" and "Ready for the cleaning · SMS default import" in e[1])
    assert b[1].startswith("SMS default wheat · 60.00 lb/bu · 13.50 %")
    use = _caption(fl, "Import settings in use: ")
    assert "min. yield volume 0.00 bu/ac" in use and "max. yield volume none" in use
    assert _at(fl, lambda e: e[0] == "caption" and e[1] == "These are SMS's default import settings for this file.",
               i2) < _at(fl, lambda e: e[0] == "caption" and e[1] == "This is the data the cleaning starts from "
                                                                     "(step 3).", i2)
    # Map 2's cards against Map 1
    D = _D(d)
    readings = [m for m in d.at.metric if m.label == "Readings"]
    assert readings[0].value == readings[1].value == f"{int(D['n']):,}"
    # the file of Map 1 under <work>/all_readings/, its record beside it; nothing of it in the work's record and the
    # import in use the same as before step 2 was opened
    wd = d.at.session_state["workdir"]
    side = os.path.join(wd, "all_readings", f"{d.at.session_state['active']}_all_readings.json")
    J = json.load(open(side, encoding="utf-8"))
    assert J["n"] == int(D["n"]) and J["sms_import"]["resolved"]["min_yield"] == 0.0
    assert J["sms_import"]["resolved"]["max_yield"] == 10000.0
    assert json.dumps(_D(d), sort_keys=True, default=str) == D0
    work = open(os.path.join(wd, "oced_work.json"), encoding="utf-8").read()
    assert "_all_readings" not in _without_base(work, tmp_path_factory.getbasetemp())
    # read once: another run of the tab reads it from its record (the file is not written again)
    m0 = os.path.getmtime(J["shp"])
    d.open(1)
    d.open(2)
    assert os.path.getmtime(J["shp"]) == m0
    # gone from disk: made again from the readings
    for f in os.listdir(os.path.dirname(side)):
        os.remove(os.path.join(os.path.dirname(side), f))
    d.at.session_state["all_views"] = {}
    d.open(1)
    d.open(2)
    assert os.path.exists(side) and _map_titles(_flat(d.at))[0] == (1, "Raw data · all readings")


def test_map_1_counts_and_colours_what_your_settings_leave_out(field, tmp_path, monkeypatch):
    d = Drive(tmp_path / "ws", monkeypatch)
    _open(d, field["shp"])
    _apply_import(d.at, min=5.0, max=150.0)
    d.tab = d.at.session_state["step_tab"] if "step_tab" in d.at.session_state else d.tab
    d.open(2)
    fl = _flat(d.at)
    assert _map_titles(fl) == [(1, "Raw data · all readings"), (2, "Ready for the cleaning · your import settings"),
                               (3, "Harvest replay · the data in use")]
    D = _D(d)
    lo = D["sms_import"]["left_out"]
    n_min, n_max = lo["below the min. yield volume"], lo["above the max. yield volume"]
    assert n_min > 0 and n_max > 0
    cap = _caption(fl, f"{n_min + n_max:,} readings left out by the import settings of Map 2 (")
    assert f"{n_min:,} below the min. yield volume of 5.00 bu/ac" in cap
    assert f"{n_max:,} above the max. yield volume of 150.00 bu/ac" in cap
    assert cap.endswith("drawn in light blue (#009CDE) on this map.")
    # Map 2: the settings in use and those changed from SMS's default, no badge of its own (step 1's line names it)
    i2 = _at(fl, lambda e: e[0] == "markdown" and "Ready for the cleaning · your import settings" in e[1])
    assert fl[i2 + 1][1].startswith("Import settings in use: ") and "max. yield volume 150.00 bu/ac" in fl[i2 + 1][1]
    ch = fl[i2 + 2][1]
    assert ch.startswith("**Changed from SMS's default import**")
    assert "- Min. yield volume 0.00 bu/ac → 5.00 bu/ac" in ch and "- Max. yield volume none → 150.00 bu/ac" in ch
    # the cards of Map 2 against Map 1: the readings left out
    readings = [m for m in d.at.metric if m.label == "Readings"]
    n1 = int(str(readings[0].value).replace(",", ""))
    assert readings[1].value == f"{n1 - n_min - n_max:,}" and str(readings[1].delta).replace(",", "") == \
        f"-{n_min + n_max}"
    # the legend's chip of the light blue readings, under Map 1's map (pydeck draws it)
    try:
        import pydeck  # noqa: F401
    except ImportError:
        return
    chips = [h.proto.body for h in d.at.get("html") if "Left out by the import settings of Map 2" in h.proto.body]
    assert chips and f"Left out by the import settings of Map 2 ({n_min + n_max:,})" in chips[0]
    assert "rgba(0,156,222," in chips[0] and "rgba(0,53,142," in chips[0]


def test_map_1_with_the_file_as_it_is(field, tmp_path, monkeypatch):
    """'None: the file as it is' (an export used as written, not imported as SMS): Map 2 is that file, every reading
    of Map 1 in it; no import setting is listed."""
    d = Drive(tmp_path / "ws", monkeypatch)
    _open(d, field["shp"])
    _apply_import(d.at, how="none")
    d.tab = d.at.session_state["step_tab"] if "step_tab" in d.at.session_state else d.tab
    d.open(2)
    fl = _flat(d.at)
    assert _map_titles(fl)[:2] == [(1, "Raw data · all readings"),
                                   (2, "Ready for the cleaning · the file as it is")]
    assert _caption(fl, "0 readings left out by the import settings of Map 2")
    assert _caption(fl, "Not imported as SMS: the readings as the file gives them, so no import setting applies.")
    assert not any(t == "caption" and v.startswith("Import settings in use: ") for t, v in fl)


def test_the_cleaning_is_the_same_with_or_without_step_2_opened(field, tmp_path, monkeypatch):
    """Map 1 is a view: the import in use, the cleaning and its clean file are the same, byte for byte, whether step 2
    (and so the read of every reading) was drawn before the cleaning or not."""
    sigs = []
    for k, see in enumerate((False, True)):
        d = Drive(tmp_path / f"ws{k}", monkeypatch)
        _open(d, field["shp"])
        if see:
            d.open(2)
            assert os.path.isdir(os.path.join(d.at.session_state["workdir"], "all_readings"))
        d.open(3)
        d.click("clean_one")
        C = d.at.session_state["cleaned"][d.at.session_state["active"]]
        stem = os.path.splitext(C["shp"])[0]
        sigs.append((open(stem + ".shp", "rb").read(), open(stem + ".dbf", "rb").read()[32:],
                     int(C["R"]["sms_import"]["n_in"]) if isinstance(C["R"].get("sms_import"), dict) else None))
        assert not see or not os.path.isdir(os.path.join(d.at.session_state["workdir"], "clean", "all_readings"))
    assert sigs[0] == sigs[1]


def test_left_out_mask_follows_map_1_reading_for_reading(field, tmp_path):
    """The readings Map 2 leaves out, as all_left's mask: in Map 1's order, exactly those of Map 1 the import in use
    takes out (sms_import.all_import_values with each import's settings), with their steps."""
    from engine import sms_import as si
    R0 = si.resolve(si.settings({"min_yield": 0.0, "max_yield": 10000.0}), "wheat", None, si.POINT_EXPORT)
    R1 = si.resolve(si.settings({"min_yield": 5.0, "max_yield": 150.0}), "wheat", None, si.POINT_EXPORT)
    out = tmp_path / "all.shp"
    rep = si.apply(field["shp"], str(out), R0)
    a = si.all_import_values(field["shp"], R0)["step"].to_numpy(dtype=object)
    b = si.all_import_values(field["shp"], R1)["step"].to_numpy(dtype=object)
    assert int((a == "").sum()) == rep["n_out"]
    mask = (b != "")[a == ""]
    y = __import__("pyogrio").read_dataframe(rep["path"], read_geometry=False)["Yld_Vol_Dr"].to_numpy(float)
    assert len(mask) == len(y) and mask.sum() > 0
    assert np.all((y[mask] < 5.0) | (y[mask] > 150.0)) and np.all((y[~mask] >= 5.0) & (y[~mask] <= 150.0))


def test_the_label_in_a_sentence_and_the_badge_limits_with_two_decimals():
    """The help of Map 1's side heading names the readings with the label's first letter only in lower case ('Map 2'
    stays); the badge's yield volume limits have two decimals, as the settings in use under it (more only when two
    would hide the min.); one reading is said in the singular."""
    ns = _ns()
    assert ns["_lower_first"](ns["ALL_LEFT_LABEL"]) == "left out by the import settings of Map 2"
    assert ns["_lower_first"](None) == "" and ns["_lower_first"]("X") == "x"
    RS = {"product": "wheat", "test_weight_lb_bu": 60.0, "dry_moisture_pct": 13.5, "min_yield": 5.0,
          "max_yield": 10000.0}
    assert ns["import_values_text"](RS) == "wheat · 60.00 lb/bu · 13.50 % · 5.00-10,000.00 bu/ac"
    assert ns["import_values_text"](dict(RS, max_yield=None)).endswith(" · min 5.00 bu/ac, no maximum")
    assert ns["import_values_text"](dict(RS, min_yield=0.004)).endswith(" · 0.004-10,000.00 bu/ac")
    assert ns["import_values_text"](dict(RS, min_yield=None)).endswith(" · no minimum, max 10,000.00 bu/ac")
    assert ns["_min_num"](0.0) == "0.00" and ns["_min_num"](None) == "none"
    t = ns["all_left_caption"]({"known": True, "n": 1, "by": {"below the min. yield volume": 1}, "extra": 1},
                               {"min_yield": 5.0})
    assert t == ("1 reading left out by the import settings of Map 2 (1 below the min. yield volume of 5.00 bu/ac), "
                 "drawn in light blue (#009CDE) on this map. 1 reading of Map 2 lies outside 0.00-10,000.00 bu/ac (or "
                 "has no yield) and is not on this map.")


def test_readings_left_out_by_a_john_deere_default_of_5_to_10000(field, tmp_path):
    """SMS's default of a John Deere file (min. 5.00, max. 10,000.00 bu/ac) leaves readings out of Map 1 (0.00-10,000.00
    bu/ac): all_left counts them with their reason, the mask marks exactly them in Map 1's order, and the caption says
    so; a reading above 10,000 bu/ac is on neither map."""
    import geopandas as gpd
    import pyogrio
    from engine import sms_import as si
    src = tmp_path / "jd_like.shp"
    g = gpd.read_file(field["shp"], engine="pyogrio")
    g.loc[0, ["Yld_Vol_Dr", "Yld_Vol_We"]] = 12000.0              # one reading beyond 10,000 bu/ac
    g.loc[0, ["Yld_Mass_W", "Yld_Mass_D"]] = 12000.0 * 60.0       # (the import reads the yield from the mass)
    g.to_file(src, engine="pyogrio")
    R_all = si.resolve(si.settings({"min_yield": 0.0, "max_yield": 10000.0}), "wheat", None, si.POINT_EXPORT)
    R_jd = si.resolve(si.settings({"min_yield": 5.0, "max_yield": 10000.0}), "wheat", None, si.POINT_EXPORT)
    r1 = si.apply(str(src), str(tmp_path / "map1.shp"), R_all)
    r2 = si.apply(str(src), str(tmp_path / "map2.shp"), R_jd)
    ns = _left_ns(tmp_path)
    VA = {"n": int(r1["n_out"]), "sms_import": _imp(src, R_all)}
    D = {"n": int(r2["n_out"]), "shp": r2["path"], "sms_import": _imp(src, R_jd)}
    L = ns["all_left"](VA, D)
    near_zero = int((field["df"]["Yld_Vol_Dr"].to_numpy()[1:] < 5.0).sum())
    assert L["known"] and near_zero > 0, L
    assert L["n"] == near_zero == r1["n_out"] - r2["n_out"]
    assert L["by"] == {"below the min. yield volume": near_zero} and L["extra"] == 0
    assert r1["n_out"] == field["n"] - 1                           # the reading above 10,000 bu/ac: not in Map 1
    y1 = pyogrio.read_dataframe(r1["path"], read_geometry=False)["Yld_Vol_Dr"].to_numpy(float)
    assert len(L["mask"]) == len(y1) and np.all(y1[L["mask"]] < 5.0) and np.all(y1[~L["mask"]] >= 5.0)
    assert y1.max() <= 10000.0
    cap = _ns()["all_left_caption"](L, R_jd)
    assert cap == (f"{near_zero:,} readings left out by the import settings of Map 2 ({near_zero:,} below the min. "
                   "yield volume of 5.00 bu/ac), drawn in light blue (#009CDE) on this map.")


def test_all_left_with_no_reading_in_map_1_is_known_not_a_mismatch(tmp_path):
    """Map 1 with 0 readings (no reading with a yield): 0 left out, never 'does not match these readings one for one' (an n
    of 0 was read as -1)."""
    src = tmp_path / "r.shp"
    for e in (".shp", ".dbf"):
        open(str(src)[:-4] + e, "wb").write(b"x")
    R = {"min_yield": 0.0, "max_yield": 10000.0}
    seen = []

    def cached(s, ver, r_all, r_use):
        seen.append(s)
        return {"mask": np.zeros(0, bool), "by": {}, "extra": 0, "n1": 0, "n2": 0}
    ns = _left_ns(tmp_path, cached)
    VA = {"n": 0, "sms_import": _imp(src, R)}
    D = {"n": 0, "shp": str(tmp_path / "use.shp"), "sms_import": _imp(src, dict(R, min_yield=5.0))}
    L = ns["all_left"](VA, D)
    assert seen and L["known"] and L["n"] == 0 and L["why"] == "", L
    # a count that really differs is still said
    L = ns["all_left"](dict(VA, n=3), D)
    assert not L["known"] and "does not match these readings one for one" in L["why"]


def test_map_1_a_reading_beyond_10000_is_in_map_2_only(field, tmp_path, monkeypatch):
    """A point export with one reading above 10,000 bu/ac: SMS's default (min. 0, no max.) keeps it in Map 2, Map 1
    (max. 10,000.00 bu/ac) has not; the caption under Map 1 says so in the singular and the cards differ by it."""
    import geopandas as gpd
    folder = tmp_path / "in"
    folder.mkdir()
    src = folder / "Synthetic_export.shp"
    g = gpd.read_file(field["shp"], engine="pyogrio")
    g.loc[5, ["Yld_Vol_Dr", "Yld_Vol_We"]] = 12000.0
    g.loc[5, ["Yld_Mass_W", "Yld_Mass_D"]] = 12000.0 * 60.0
    g.to_file(src, engine="pyogrio")
    d = Drive(tmp_path / "ws", monkeypatch)
    _open(d, str(src))
    d.open(2)
    fl = _flat(d.at)
    assert _map_titles(fl)[:2] == [(1, "Raw data · all readings"), (2, "Ready for the cleaning · SMS default import")]
    assert _caption(fl, "0 readings left out by the import settings of Map 2").endswith(
        " 1 reading of Map 2 lies outside 0.00-10,000.00 bu/ac (or has no yield) and is not on this map.")
    readings = [m for m in d.at.metric if m.label == "Readings"]
    n1, n2 = (int(str(m.value).replace(",", "")) for m in readings[:2])
    assert n2 == n1 + 1 == int(_D(d)["n"])


def test_map_1_names_the_colour_and_outlines_the_left_out_points(field, tmp_path, monkeypatch):
    """The chip under Map 1's legend names the colour; the side heading's help names the readings with 'Map 2' as
    written; drawn as points, the readings left out are a layer of their own over the others, outlined in navy."""
    pytest.importorskip("pydeck")
    d = Drive(tmp_path / "ws", monkeypatch)
    _open(d, field["shp"])
    _apply_import(d.at, min=5.0, max=150.0)
    d.tab = d.at.session_state["step_tab"] if "step_tab" in d.at.session_state else d.tab
    d.open(2)
    lo = _D(d)["sms_import"]["left_out"]
    n = lo["below the min. yield volume"] + lo["above the max. yield volume"]
    chips = [h.proto.body for h in d.at.get("html") if "Left out by the import settings of Map 2" in h.proto.body]
    assert f"Left out by the import settings of Map 2 ({n:,}) · light blue (#009CDE)" in chips[0]
    helps = [str(m.proto.help) for m in d.at.markdown if "import settings of Map 2" in str(m.proto.help)]
    assert any("The readings in light blue (#009CDE), outlined: left out by the import settings of Map 2." in h
               for h in helps), helps
    assert not any("of map 2" in h for h in helps)
    seg = next(b for b in d.at.button_group if str(b.key or "").startswith("draw_raw_"))
    seg.set_value("points")
    d.run()
    spec = None
    for e in d.at.get("deck_gl_json_chart"):
        s = json.loads(e.proto.json)
        if any(x.get("@@type") == "ScatterplotLayer" and x.get("stroked") for x in s.get("layers") or []):
            spec = s
            break
    assert spec is not None, "no outlined points"
    pts = [x for x in spec["layers"] if x.get("@@type") == "ScatterplotLayer"]
    assert len(pts) == 2 and not pts[0].get("stroked") and pts[1]["stroked"]
    assert pts[1]["getLineColor"] == [0, 53, 142, 255] and pts[1]["lineWidthMinPixels"] == 1
    assert len(pts[1]["data"]) == n and all(r["rgb"][:3] == [0, 156, 222] for r in pts[1]["data"])
    assert all("left out by the import settings of Map 2" in r["v"] for r in pts[1]["data"])
    assert not any("left out by the import settings" in r["v"] for r in pts[0]["data"])
    helps = [str(m.proto.help) for m in d.at.markdown if "import settings of Map 2" in str(m.proto.help)]
    assert any("as points" in h and "outlined: left out by the import settings of Map 2." in h for h in helps)
