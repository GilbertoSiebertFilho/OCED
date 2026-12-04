# -*- coding: utf-8 -*-
"""0.4.3: what each map is, and the inputs of step 1 in one sequence (app/oced.py, app/brand.py), through Streamlit's
AppTest, synthetic data only, the app as it runs (marker lazy_tabs: only the open tab is drawn).

Step 1: the four inputs together at the top, numbered in this order: 1 Yield data, 2 Field boundary, 3 Management
zone map, 4 Plot boundary (its expander, keys and messages as before), then the import settings folded below.
Step 2 (0.4.4): 'Map 1' Raw data · all readings (the file read with 0.00-10,000.00 bu/ac) and, always, 'Map 2' Ready
for the cleaning · SMS default import, or · your import settings with the settings changed (before → after, with
units) under the settings in use, and its cards on top of its map; the replay is the next map; settings that leave
no located reading draw no title (no map). Steps 3, 4 and 5: each map of the tab
with its numbered navy title, numbered from the maps really drawn. The badges are navy (#00358E). The caption of the
corrected yield names the same factors as the pill's help (corrected_column).

    python -m pytest -q tests/test_v043_map_titles.py
"""
from __future__ import annotations

import os
import re
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tests.app_steps import by_key  # noqa: E402
from tests.synthetic import make_field  # noqa: E402
from tests.test_app_tabs import Drive, _open, _poly  # noqa: E402

pytestmark = pytest.mark.lazy_tabs


@pytest.fixture(scope="module")
def field(tmp_path_factory):
    return make_field(str(tmp_path_factory.mktemp("field_v043")))


def _flat(at) -> list:
    """The elements of the main area in the order they are drawn: (type, text) with the text of a markdown, the label
    of an expander or a metric, the key of a widget."""
    out = []

    def walk(n):
        t = getattr(n, "type", None)
        if t == "markdown":
            out.append(("markdown", str(n.value)))
        elif t in ("expander", "status"):
            out.append(("expander", str(getattr(n, "label", ""))))
        elif t == "metric":
            out.append(("metric", str(n.label)))
        elif t == "caption":
            out.append(("caption", str(n.value)))
        ch = getattr(n, "children", None)
        if isinstance(ch, dict):
            for k in sorted(ch):
                walk(ch[k])
    walk(at.main)
    return out


def _at(flat, pred, start=0) -> int:
    return next(i for i in range(start, len(flat)) if pred(flat[i]))


def _seq_titles(flat) -> list:
    """The numbered inputs of step 1: [(number, name)] in their order on the page."""
    out = []
    for t, v in flat:
        m = re.search(r'oced-seq-num">(\d)</span><span class="oced-seq-name">([^<]+)<', v) if t == "markdown" else None
        if m:
            out.append((int(m.group(1)), m.group(2)))
    return out


def _map_titles(flat) -> list:
    """The map titles of the tab drawn: [(number or None, title)] in their order."""
    out = []
    for t, v in flat:
        if t == "markdown" and 'class="oced-map-title"' in v:
            num = re.search(r'oced-map-num">Map (\d+)<', v)
            name = re.search(r'oced-map-name">([^<]+)<', v).group(1).replace("&#x27;", "'").replace("&amp;", "&")
            out.append((int(num.group(1)) if num else None, name))
    return out


def test_step_1_yield_data_is_a_panel_never_folded(field, tmp_path, monkeypatch):
    """0.4.5 (Gilberto, 2026-12-01): 1 Yield data has the tinted panel with the navy edge of 2 to 4 (open_box, the CSS
    of ff_box) and is never folded: the files open, the upload box and the path with Open, before and after data is
    opened; the keys are those of the folded 'Open other data' of before."""
    from app import brand
    css = brand._css()
    assert ".stApp .st-key-ff_box, .stApp .st-key-open_box {" in css and ".stApp .st-key-open_files {" in css
    # the content sits on the slots' tint, the files open in a white box (the mockup)
    slot = css[css.index('.stApp [class*="st-key-ff_slot_"], .stApp .st-key-open_slot {'):]
    assert slot[:slot.index("}")].count("background: light-dark(#EAF2FC") == 1
    files = css[css.index(".stApp .st-key-open_files {"):]
    assert "#EAF2FC" not in files[:files.index("}")] and "#FFFFFF" in files[:files.index("}")]
    src = open(os.path.join(ROOT, "app", "oced.py"), encoding="utf-8").read()
    i = src.index("def step1_files(")
    body = src[i:src.index("field_files_panel()", i)]
    assert 'st.expander("Open other data"' not in body
    assert body.index('st.container(key="open_box")') < body.index('st.container(key="open_slot")')
    a, b, c = (body.index('st.container(key="open_box")'), body.index('seq_title(1, "Yield data"'),
               body.index('key="path_in"'))
    assert a < b < body.index("open_files_line()") < body.index("st.file_uploader(") < c < body.index('key="open_btn"')
    d = Drive(tmp_path / "ws", monkeypatch)
    for opened in (False, True):
        if opened:
            _open(d, field["shp"])
        fl = _flat(d.at)
        assert not any(t == "expander" and v == "Open other data" for t, v in fl)
        assert by_key(d.at.text_input, "path_in") is not None and by_key(d.at.button, "open_btn") is not None
        line = [v for t, v in fl if t == "markdown" and v.startswith(":material/check: **") and " · open · " in v]
        if not opened:
            assert not line
        else:
            n = sum(int(D.get("n") or 0) for D in d.at.session_state["datasets"].values())
            assert len(line) == 1 and n > 0 and line[0].endswith(f" · open · 1 file · {n:,} readings")
            i_one = _at(fl, lambda e: e[0] == "markdown" and 'oced-seq-name">Yield data<' in e[1])
            assert i_one < fl.index(("markdown", line[0])) < _at(
                fl, lambda e: e[0] == "markdown" and 'oced-seq-name">Field boundary<' in e[1])


def test_step_1_inputs_in_one_sequence_with_the_plot_boundary_after_the_zone_map(field, tmp_path, monkeypatch):
    d = Drive(tmp_path / "ws", monkeypatch)
    fl = _flat(d.at)
    assert _seq_titles(fl) == [(1, "Yield data"), (2, "Field boundary"), (3, "Management zone map"),
                               (4, "Plot boundary")]
    assert any(t == "caption" and v.startswith("Given per harvest file once its data is opened") for t, v in fl)
    assert not any(t == "markdown" and v.startswith("**Field files**") for t, v in fl)
    _open(d, field["shp"])
    fl = _flat(d.at)
    assert [n for n, _ in _seq_titles(fl)] == [1, 2, 3, 4]
    i_zone = _at(fl, lambda e: e[0] == "markdown" and 'oced-seq-name">Management zone map<' in e[1])
    i_four = _at(fl, lambda e: e[0] == "markdown" and 'oced-seq-name">Plot boundary<' in e[1])
    i_plot = _at(fl, lambda e: e[0] == "expander" and e[1].startswith("Plot boundary · "))
    i_imp = _at(fl, lambda e: e[0] == "expander" and e[1].startswith("Import settings · advanced"))
    i_open = _at(fl, lambda e: e[0] == "markdown" and 'oced-seq-name">Yield data<' in e[1])
    assert i_open < i_zone < i_four < i_plot < i_imp
    # the plot boundary keeps its behaviour: its keys, its label, and a file given is read there
    assert by_key(d.at.text_input, "sa_path_") is not None and by_key(d.at.number_input, "sa_cv_") is not None
    poly = _poly(field["shp"], tmp_path / "plots.geojson")
    d.at.text_input(key=d.key("sa_path_", "text_input")).input(poly)
    d.run()
    fl = _flat(d.at)
    assert fl[_at(fl, lambda e: e[0] == "expander" and e[1].startswith("Plot boundary"))][1] == \
        "Plot boundary · plots.geojson given"
    assert any(s.value.startswith("plots.geojson · 2 polygon(s) · ") and s.value.endswith(" ac")
               for s in d.at.success)


def test_step_2_map_1_and_map_2_with_the_settings_changed(field, tmp_path, monkeypatch):
    from tests.app_steps import _apply_import
    d = Drive(tmp_path / "ws", monkeypatch)
    _open(d, field["shp"])
    d.open(2)
    fl = _flat(d.at)
    # SMS's default import: every reading, the data the cleaning starts from (always drawn) and the replay, numbered
    assert _map_titles(fl) == [(1, "Raw data · all readings"), (2, "Ready for the cleaning · SMS default import"),
                               (3, "Harvest replay · the data in use")]
    assert not any(t == "markdown" and v.startswith("**Changed from SMS's default import**") for t, v in fl)
    # each map's cards on top of it; Map 2 says in one line that its settings are SMS's default
    i1 = _at(fl, lambda e: e[0] == "markdown" and "Raw data · all readings" in e[1])
    i_m1 = _at(fl, lambda e: e[0] == "metric", i1)
    assert i_m1 < _at(fl, lambda e: e[0] == "expander" and e[1] == "Map", i1)
    i2 = _at(fl, lambda e: e[0] == "markdown" and "Ready for the cleaning · SMS default import" in e[1])
    i_def = _at(fl, lambda e: e[0] == "caption" and e[1] == "These are SMS's default import settings for this file.",
                i2)
    assert i2 < i_def < _at(fl, lambda e: e[0] == "metric", i2) < _at(fl, lambda e: e[0] == "expander" and
                                                                      e[1] == "Map", i2)
    d.open(1)
    _apply_import(d.at, max=150.0)                        # your import settings: a lower max. yield volume
    d.tab = d.at.session_state["step_tab"] if "step_tab" in d.at.session_state else d.tab
    d.open(2)
    fl = _flat(d.at)
    assert _map_titles(fl) == [(1, "Raw data · all readings"), (2, "Ready for the cleaning · your import settings"),
                               (3, "Harvest replay · the data in use")]
    i2 = _at(fl, lambda e: e[0] == "markdown" and "Ready for the cleaning · your import settings" in e[1])
    i_use = _at(fl, lambda e: e[0] == "caption" and e[1].startswith("Import settings in use: "), i2)
    i_ch = _at(fl, lambda e: e[0] == "markdown" and e[1].startswith("**Changed from SMS's default import**"), i2)
    i_card = _at(fl, lambda e: e[0] == "metric", i2)
    i_map = _at(fl, lambda e: e[0] == "expander" and e[1] == "Map", i2)
    # title, the settings in use, the changes, the cards, the map
    assert i2 + 1 == i_use and i_use + 1 == i_ch < i_card < i_map
    assert "max. yield volume 150.00 bu/ac" in fl[i_use][1]
    lines = [ln[2:] for ln in fl[i_ch][1].splitlines() if ln.startswith("- ")]
    assert len(lines) == 1, lines
    assert re.fullmatch(r"Max\. yield volume (none|\d[\d,]*\.\d\d bu/ac) → 150\.00 bu/ac", lines[0]), lines
    # every badge navy: the class of the brand, never the light blue or a green
    from app import brand
    css = brand._css()
    rule = re.search(r"\.oced-map-num \{([^}]*)\}", css).group(1)
    assert "background: #00358E" in rule and "#009CDE" not in rule and "#00B373" not in rule


def test_step_2_settings_with_no_located_reading_draw_no_map_title(field, tmp_path, monkeypatch):
    """Your settings leave no reading with a position: no map of them and so no title for it (nor a replay); the map of
    every reading is then the only map of the tab, its title without a number, every reading of it left out by Map 2's
    settings; the settings in use and those changed are still listed, under a plain heading 'Your import settings · no
    map' (not a map title, so the numbering stays right)."""
    from tests.app_steps import _apply_import
    d = Drive(tmp_path / "ws", monkeypatch)
    _open(d, field["shp"])
    _apply_import(d.at, min=9999.0)
    d.tab = d.at.session_state["step_tab"] if "step_tab" in d.at.session_state else d.tab
    d.open(2)
    fl = _flat(d.at)
    assert any("leave no reading with a position" in w.value for w in d.at.warning)
    assert _map_titles(fl) == [(None, "Raw data · all readings")]
    n = d.at.session_state["datasets"][d.at.session_state["active"]]["import_default"]["n"]
    assert any(t == "caption" and v.startswith(f"{n:,} readings left out by the import settings of Map 2 ({n:,} below "
                                               "the min. yield volume of 9,999.00 bu/ac)") for t, v in fl), fl
    # the list of the settings changed under a plain heading of its own (no number: no map follows it)
    i_h = _at(fl, lambda e: e[0] == "markdown" and e[1] == "**Your import settings · no map**")
    i_ch = _at(fl, lambda e: e[0] == "markdown" and e[1].startswith("**Changed from SMS's default import**"))
    assert i_h + 2 == i_ch and 'oced-map-num' not in fl[i_h][1]
    assert fl[i_h + 1][0] == "caption" and fl[i_h + 1][1].startswith("Import settings in use: ")
    ch = fl[i_ch][1]
    lines = [ln[2:] for ln in ch.splitlines() if ln.startswith("- ")]
    assert lines and re.fullmatch(r"Min\. yield volume (none|\d[\d,]*\.\d\d bu/ac) → 9,999\.00 bu/ac", lines[0]), lines


def test_step_2_with_the_default_import_not_at_hand_draws_the_data_once(field, tmp_path, monkeypatch):
    """SMS's default import of the file is not at hand (its shapefile and the readings it is built from gone from the
    work folder, so it cannot be built again, nor the map of every reading): step 2 draws one map of the data, the
    import in use (Ready for the cleaning · your import settings), a caption saying why every reading cannot be shown,
    and no list of changes made up: one caption says there is nothing to compare with."""
    from tests.app_steps import _apply_import
    d = Drive(tmp_path / "ws", monkeypatch)
    _open(d, field["shp"])
    _apply_import(d.at, max=150.0)
    d.tab = d.at.session_state["step_tab"] if "step_tab" in d.at.session_state else d.tab
    D = d.at.session_state["datasets"][d.at.session_state["active"]]
    shp, src = D["import_default"]["shp"], D["import_default"]["basis"]["all_readings"]
    assert os.path.normcase(shp) != os.path.normcase(D["shp"]) != os.path.normcase(src)
    assert os.path.normcase(os.path.abspath(str(tmp_path / "ws"))) in os.path.normcase(os.path.abspath(src))
    for f in (shp, src):                                  # copies in this test's work folder only
        assert os.path.exists(f)
        stem = os.path.splitext(f)[0]
        for ext in (".shp", ".shx", ".dbf", ".prj", ".cpg"):
            if os.path.exists(stem + ext):
                os.remove(stem + ext)
    d.open(2)
    fl = _flat(d.at)
    assert _map_titles(fl) == [(1, "Ready for the cleaning · your import settings"),
                               (2, "Harvest replay · the data in use")]
    assert any(t == "caption" and v == "SMS's default import of this file is not at hand: nothing to compare with."
               for t, v in fl)
    assert any(t == "caption" and v == "The map of every reading (min. 0.00 bu/ac, max. 10,000.00 bu/ac) cannot be "
               "made: the readings it is read from are no longer on disk." for t, v in fl), fl
    assert not any(t == "markdown" and v.startswith("**Changed from SMS's default import**") for t, v in fl)
    assert not any(t == "caption" and v.startswith("Your settings give every import value") for t, v in fl)
    assert sum(1 for t, v in fl if t == "expander" and v == "Map") == 1


def test_steps_3_4_and_5_name_each_map(field, tmp_path, monkeypatch):
    d = Drive(tmp_path / "ws", monkeypatch)
    _open(d, field["shp"])
    poly = _poly(field["shp"], tmp_path / "plots.geojson")
    d.at.text_input(key=d.key("sa_path_", "text_input")).input(poly)
    d.run()
    d.open(3)
    d.click("clean_one")
    # step 3: the clean map and the map of the removed points (pydeck draws the second); 0.4.6: the second is in its
    # own tab, so neither is numbered (a 'Map 2' hidden in a tab)
    try:
        import pydeck  # noqa: F401
        pdk_ok = True
    except ImportError:
        pdk_ok = False
    fl = _flat(d.at)
    assert _map_titles(fl) == ([(None, "Clean map · after the 3-sigma cleaning"),
                                (None, "Removed points · the readings each step removed")] if pdk_ok else
                               [(None, "Clean map · after the 3-sigma cleaning")])
    assert not any(t == "markdown" and v == "**Removed points**" for t, v in fl) or not pdk_ok
    d.open(4)
    assert _map_titles(_flat(d.at)) == [(1, "Clean map · after the 3-sigma cleaning"),
                                        (2, "Harvest replay · the cleaning, with edit points")]
    d.open(5)
    # before Measure: the clean map with the plot boundary only, one title, no number
    assert _map_titles(_flat(d.at)) == [(None, "Clean map · after the 3-sigma cleaning · with the plot boundary")]
    d.click(d.key("sa_go_"))
    d.open(5)
    titles = _map_titles(_flat(d.at))
    assert titles[0] == (1, "Clean map · after the 3-sigma cleaning · with the plot boundary")
    assert titles[-1][1] == "Harvest replay · the cleaning with the plots"
    assert [n for n, _ in titles] == list(range(1, len(titles) + 1)) and len(titles) in (2, 3)
    if len(titles) == 3:                                  # the small area's map (drawn when pydeck is there)
        assert titles[1] == (2, "Small area · the readings counted in each plot")


def test_import_changes_with_units_two_decimals():
    """The list under step 2's second map: each value with its unit after it and two decimals (the min. yield volume
    too); flags and products as before; without units, the words of every other caller unchanged (the min. yield
    volume with the three decimals of SMS's import)."""
    from engine import sms_import as si
    from tests.test_app_fixes import _app_defs
    ns = _app_defs({"si": si}, "_same_value", "_fmt_setting", "SETTING_UNITS", "import_changes")
    a = {"product": "wheat", "test_weight_lb_bu": 60.0, "dry_moisture_pct": 13.5, "expand_dry_moisture": False,
         "min_yield": 5.0, "max_yield": 300.0, "start_delay_s": 0.0, "stop_delay_s": 0.0, "flow_shift_s": 0.0}
    b = dict(a, test_weight_lb_bu=58.0, max_yield=150.0, start_delay_s=2.0, expand_dry_moisture=True, min_yield=None)
    assert ns["import_changes"](a, b, units=True) == [
        "Weight to volume 60.00 lb/bu → 58.00 lb/bu", "Expand dry moisture off → on",
        "Min. yield volume 5.00 bu/ac → none", "Max. yield volume 300.00 bu/ac → 150.00 bu/ac",
        "Start delay 0.00 s → 2.00 s"]
    assert ns["import_changes"](a, b) == [
        "Weight to volume 60.00 → 58.00", "Expand dry moisture off → on", "Min. yield volume 5.000 → none",
        "Max. yield volume 300.00 → 150.00", "Start delay 0.00 → 2.00"]
    # the manual swath and moisture: the unit after both values with units, once at the end without (as before)
    m1 = dict(a, use_manual_swath=True, manual_swath_ft=30.0, use_manual_moisture=True, manual_moisture_pct=12.0)
    m2 = dict(m1, manual_swath_ft=40.0, manual_moisture_pct=14.0)
    assert ns["import_changes"](m1, m2, units=True) == ["Manual swath 30.00 ft → 40.00 ft",
                                                        "Manual moisture 12.00 % → 14.00 %"]
    assert ns["import_changes"](m1, m2) == ["Manual swath 30.00 → 40.00 ft", "Manual moisture 12.00 → 14.00 %"]
    assert ns["import_changes"](a, m1, units=True) == ["Manual swath off → on (30.00 ft)",
                                                       "Manual moisture off → on (12.00 %)"]


def test_import_changes_with_units_shows_a_change_two_decimals_would_hide():
    """The min. yield volume is typed with three decimals: a change that two decimals would show as the same value
    (0.000 → 0.004 reads 0.00 → 0.00) gets three on its line, more up to six when three still read the same; a
    change two decimals show keeps two."""
    from engine import sms_import as si
    from tests.test_app_fixes import _app_defs
    ns = _app_defs({"si": si}, "_same_value", "_fmt_setting", "SETTING_UNITS", "import_changes")
    a = {"min_yield": 0.0, "max_yield": 300.0}
    assert ns["import_changes"](a, dict(a, min_yield=0.004), units=True) == [
        "Min. yield volume 0.000 bu/ac → 0.004 bu/ac"]
    assert ns["import_changes"](a, dict(a, min_yield=0.5), units=True) == [
        "Min. yield volume 0.00 bu/ac → 0.50 bu/ac"]
    assert ns["import_changes"](a, dict(a, min_yield=0.004)) == ["Min. yield volume 0.000 → 0.004"]
    m = {"min_yield": 0.0, "max_yield": 300.0}
    assert ns["import_changes"](m, dict(m, max_yield=300.0002), units=True) == [
        "Max. yield volume 300.0000 bu/ac → 300.0002 bu/ac"]
    assert ns["import_changes"](a, dict(a, min_yield=0.0)) == []


def _factor_defs():
    """corrected_column and factors_word of the app, with the globals they need (synthetic records only)."""
    from engine import run as er
    from tests.test_app_fixes import _app_defs
    return _app_defs({"er": er}, "corrected_column", "factors_word")


def _C(factors: dict, adjusted: bool):
    R = {"machines": {"factor_applied": factors}, "yield_column_for_difm": "Yld_Level" if adjusted else None,
         "level": ({"factor_final": 0.95, "ticket_value": 1000.0, "ticket_unit": "bu"} if adjusted else {})}
    return {"R": R, "adjusted": adjusted}


@pytest.mark.parametrize("factors, adjusted, cols, col, harm", [
    ({"COMBINE-A": 1.0, "COMBINE-B": 0.9}, True, ["Yld_Vol_Dr", "Yld_Harm", "Yld_Level"], "Yld_Level", True),
    ({"COMBINE-A": 1.0, "COMBINE-B": 0.9}, True, ["Yld_Vol_Dr", "Yld_Level"], "Yld_Level", False),
    ({"COMBINE-A": 1.0, "COMBINE-B": 0.9}, False, ["Yld_Vol_Dr", "Yld_Harm"], "Yld_Harm", True),
    ({"COMBINE-A": 1.0, "COMBINE-B": 1.0}, True, ["Yld_Vol_Dr", "Yld_Harm", "Yld_Level"], "Yld_Level", False),
])
def test_the_caption_of_the_corrected_yield_names_the_factors_of_the_pill(factors, adjusted, cols, col, harm):
    """The caption under step 4's and 5's clean map title (factors_word) names the combine factor exactly when the
    pill's help (corrected_column) does: a factor not 1 and Yld_Harm in the file; the grower's weight when the
    column is the adjusted one."""
    ns = _factor_defs()
    C = _C(factors, adjusted)
    corr = ns["corrected_column"](C, cols, "Yld_Vol_Dr")
    assert corr is not None and corr[0] == col
    word = ns["factors_word"](C, corr[0], cols)
    assert ("the combine factor" in word) == harm == ("combine factor" in corr[1])
    assert ("the grower's weight (L)" in word) == (col != "Yld_Harm") == (" x L " in corr[1])


def test_step_4_caption_of_the_correction_factors_with_a_weight_and_a_combine_factor(tmp_path, monkeypatch):
    """Two combines (one reads high), the grower's true weight, 'adjust' and the combine factor on: step 4's clean map
    title is followed by the caption of the corrected yield, the clean yield x the combine factor and the grower's
    weight, with the pill's help (corrected_column) as its help."""
    from tests.synthetic import make_two_combines
    from tests.app_steps import by_key
    two = make_two_combines(str(tmp_path / "two"), bias_b=1.15)
    d = Drive(tmp_path / "ws", monkeypatch)
    _open(d, two["shp"])
    d.open(3)
    by_key(d.at.toggle, "cf_on_").set_value(True)
    d.run()
    by_key(d.at.number_input, "cf_max_").set_value(20.0)
    d.run()
    by_key(d.at.number_input, "gw_w_").set_value(float(two["truth"]["wet_lb"]))
    d.run()
    by_key(d.at.button_group, "gw_b_").set_value("wet")
    d.run()
    by_key(d.at.button_group, "gw_use_").set_value("adjust")
    d.run()
    d.click("clean_one")
    C = d.at.session_state["cleaned"][d.at.session_state["active"]]
    R = C["R"]
    assert any(abs(float(v) - 1) > 0.05 for v in R["machines"]["factor_applied"].values())
    assert R.get("yield_column_for_difm") in ("Yld_Level", "Yld_Lvl_Sy")
    d.open(4)
    fl = _flat(d.at)
    assert _map_titles(fl)[0] == (1, "Clean map · after the 3-sigma cleaning")
    cap = next(c for c in d.at.caption if c.value.startswith("After the correction factors:"))
    col = R["yield_column_for_difm"]
    assert cap.value == (f"After the correction factors: the pill Final yield ({col}) of this map, the clean yield x "
                         "the combine factor and the grower's weight (L).")
    assert "combine factor" in cap.help and " x L " in cap.help
