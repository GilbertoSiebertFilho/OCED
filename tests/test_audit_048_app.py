# -*- coding: utf-8 -*-
"""The app fixes of the 0.4.8 audit round (app/oced.py, app/brand.py, engine/works.py, the launcher), on synthetic
data only: the app listens on this computer only; Start over and a new Open put step 3's settings back to SMS's
defaults (a saved work keeps its own); the clean-up of the workspace names the folders first and never removes a
folder OCED did not make; a work file holding [] or null, a clean .dbf cut short and flagged files gone are said
when the work is opened (no crash); a point file without a .prj is said before Clean; an empty Open and a polygon
file given as the data get their own reason; step 6 repeats the 'settings changed' warning; the theme and the maps
use the Olds College blues, never green. None of these changes a cleaning result.

    python -m pytest -q tests/test_audit_048_app.py
"""
from __future__ import annotations

import colorsys
import glob
import json
import os
import re
import shutil
import sys
import tomllib

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "app"))

from tests.synthetic import make_field  # noqa: E402

APP = os.path.join(ROOT, "app", "oced.py")
STALE6 = "these files are of the cleaning before the change"


def _app(ws, monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("OCED_WORKSPACE", str(ws))
    at = AppTest.from_file(APP, default_timeout=900)
    at.run()
    assert not at.exception, at.exception
    return at


def _ok(at):
    assert not at.exception, [str(e.value)[:500] for e in at.exception]


def _open(at, path):
    at.text_input(key="path_in").input(str(path))
    at.button(key="open_btn").click().run()
    _ok(at)


def _clean(at):
    at.button(key="clean_one").click().run()
    _ok(at)
    assert not at.error, [e.value for e in at.error]
    return at.session_state["cleaned"][at.session_state["active"]]


def _copy_shp(shp, dst_dir, stem):
    os.makedirs(dst_dir, exist_ok=True)
    for p in glob.glob(os.path.splitext(shp)[0] + ".*"):
        shutil.copy(p, os.path.join(dst_dir, stem + os.path.splitext(p)[1]))
    return os.path.join(dst_dir, stem + ".shp")


@pytest.fixture(scope="module")
def field(tmp_path_factory):
    return make_field(str(tmp_path_factory.mktemp("field")))


# ------------------------------------------------------------------------------------------------ CR-1
def test_the_app_listens_on_this_computer_only():
    """CR-1: the Streamlit settings and the launcher bind the app to localhost (no login: no other computer of the
    network may open it)."""
    with open(os.path.join(ROOT, ".streamlit", "config.toml"), "rb") as fh:
        cfg = tomllib.load(fh)
    assert cfg["server"]["address"] == "localhost"
    assert cfg["server"]["port"] == 8502
    bat = open(os.path.join(ROOT, "run_oced.bat"), encoding="utf-8").read()
    runs = [ln for ln in bat.splitlines() if "streamlit run" in ln and not ln.lower().startswith("rem")]
    assert runs and all("--server.address localhost" in ln for ln in runs), runs
    for name in ("install_oced.bat", "atualizar_oced.bat"):     # no installer opens it to the network
        txt = open(os.path.join(ROOT, name), encoding="utf-8").read()
        assert "0.0.0.0" not in re.sub(r"(?im)^rem .*$|findstr.*$", "", txt), name


# ------------------------------------------------------------------------------------------------ UI-1
def test_start_over_and_a_new_open_reset_step_3_settings(field, tmp_path, monkeypatch):
    """UI-1: k and a switch changed for one field do not carry to the next field after Start over or a new Open
    (both start from SMS's defaults); a saved work opened again comes back with its own settings."""
    a = _copy_shp(field["shp"], str(tmp_path / "A"), "First")
    b = _copy_shp(field["shp"], str(tmp_path / "B"), "Second")
    at = _app(tmp_path / "ws", monkeypatch)
    _open(at, a)
    at.number_input(key="k_sd").set_value(2.0).run()
    at.toggle(key="t_moist").set_value(False).run()
    _ok(at)
    assert at.session_state["smsset"]["k_sd"] == 2.0 and at.session_state["smsset"]["moisture"] is False
    wd_a = at.session_state["workdir"]
    at.button(key="work_save").click().run()
    _ok(at)
    at.button(key="start_over").click().run()
    _ok(at)
    assert at.session_state["smsset"] is None
    _open(at, b)
    assert at.number_input(key="k_sd").value == 3.0 and at.toggle(key="t_moist").value is True
    assert at.session_state["smsset"]["k_sd"] == 3.0 and at.session_state["smsset"]["moisture"] is True
    # a new Open without Start over: the same
    at.number_input(key="k_sd").set_value(2.5).run()
    _ok(at)
    _open(at, a)
    assert at.number_input(key="k_sd").value == 3.0 and at.session_state["smsset"]["k_sd"] == 3.0
    # the saved work of the first field keeps its own settings
    at.selectbox(key="work_pick").set_value(wd_a).run()
    at.button(key="work_open").click().run()
    _ok(at)
    assert at.number_input(key="k_sd").value == 2.0 and at.toggle(key="t_moist").value is False
    assert at.session_state["smsset"]["k_sd"] == 2.0


# ------------------------------------------------------------------------------------------------ UI-2
def test_workspace_clean_up_names_the_folders_and_never_removes_a_user_folder(field, tmp_path, monkeypatch):
    """UI-2: only folders OCED made for an Open (named <date-time>_<tag>, with its sub-folders) are removed, after
    their names are listed and the box is ticked; folders of the user's own in the workspace are named and stay."""
    ws = tmp_path / "ws"
    left = ws / "20260101-000000_left"
    os.makedirs(left / "input")
    (left / "input" / "some.bin").write_bytes(b"x" * 1000)
    mine = ws / "My documents"
    os.makedirs(mine / "sub")
    (mine / "sub" / "notes.txt").write_text("keep me")
    photos = ws / "photos"
    os.makedirs(photos)
    (photos / "a.jpg").write_bytes(b"y" * 10)
    named_like = ws / "20260101-000000_named_like_a_work"      # the name only, none of a work's sub-folders
    os.makedirs(named_like / "letters")
    old = 1_700_000_000
    for p in (left, mine, photos, named_like):
        os.utime(p, (old, old))
    at = _app(ws, monkeypatch)
    _open(at, field["shp"])
    at.button(key="ws_measure").click().run()
    _ok(at)
    caps = [c.value for c in at.caption]
    assert any("1 without a saved work" in c for c in caps), caps
    shown = next(c for c in caps if c.startswith("Would be removed: "))
    assert "20260101-000000_left" in shown and "My documents" not in shown and "photos" not in shown
    other = next(c for c in caps if "not made by OCED, never removed here" in c)
    assert "My documents" in other and "photos" in other and "20260101-000000_named_like_a_work" in other
    assert at.button(key="ws_rm").disabled                       # asked first: the box must be ticked
    at.checkbox(key="ws_rm_ok").check().run()
    at.button(key="ws_rm").click().run()
    _ok(at)
    assert not os.path.exists(left)
    assert (mine / "sub" / "notes.txt").read_text() == "keep me" and (photos / "a.jpg").exists()
    assert named_like.exists() and os.path.exists(at.session_state["workdir"])


def test_measuring_again_asks_again_before_a_removal(tmp_path, monkeypatch):
    """UI-2: a box ticked for one list does not carry over to the next: measuring the disk use again brings the box
    back unticked and the Remove button disabled until it is ticked for the new list."""
    ws = tmp_path / "ws"
    left = ws / "20260101-000000_left"
    os.makedirs(left / "input")
    (left / "input" / "some.bin").write_bytes(b"x" * 1000)
    old = 1_700_000_000
    os.utime(left, (old, old))
    at = _app(ws, monkeypatch)
    at.button(key="ws_measure").click().run()
    _ok(at)
    assert at.button(key="ws_rm").disabled
    at.checkbox(key="ws_rm_ok").check().run()
    _ok(at)
    assert not at.button(key="ws_rm").disabled
    at.button(key="ws_measure").click().run()                     # measured again, nothing removed
    _ok(at)
    assert at.checkbox(key="ws_rm_ok").value is False and at.button(key="ws_rm").disabled
    assert left.exists()


# ------------------------------------------------------------------------------------------------ UI-3
@pytest.mark.parametrize("content", ["[]", "null", '{"version": 1, "name": "x", "datasets": []}', '"text"'])
def test_a_work_file_that_is_not_a_record_is_said_not_a_crash(content, tmp_path, monkeypatch):
    """UI-3: a work file holding valid JSON that is not a work record reads as unreadable (engine) and its Open
    says so (app), instead of stopping the app."""
    from engine import works as ew
    ws = tmp_path / "ws"
    wd = ws / "20260101-000000_bad"
    os.makedirs(wd / "input")
    (wd / ew.WORK_FILE).write_text(content, encoding="utf-8")
    rec = ew.load_work(str(wd))
    assert rec["error"] and "not" in rec["error"] and rec["datasets"] == {}
    rows = ew.list_works(str(ws))
    assert len(rows) == 1 and rows[0]["error"]
    at = _app(ws, monkeypatch)
    at.selectbox(key="work_pick").set_value(str(wd)).run()
    at.button(key="work_open").click().run()
    _ok(at)
    msg = at.session_state["work_msg"]
    assert msg[0] == "error" and "cannot be opened" in msg[1] and ew.WORK_FILE in msg[1]
    assert not at.session_state["datasets"]


def test_a_valid_work_record_still_opens(tmp_path):
    """UI-3, the other side: a work record with its tables, or with smsset null, is a record."""
    from engine import works as ew
    assert ew.record_shape_error({"datasets": {}, "cleaned": {}, "smsset": None}) is None
    assert ew.record_shape_error({"name": "x"}) is None
    assert "array" in ew.record_shape_error([])
    assert "null" in ew.record_shape_error(None)
    assert "'cleaned'" in ew.record_shape_error({"datasets": {}, "cleaned": [1]})


# ------------------------------------------------------------------------------------------------ UI-4, UI-8
def _saved_clean_work(field, tmp_path, monkeypatch):
    at = _app(tmp_path / "ws", monkeypatch)
    _open(at, field["shp"])
    C = _clean(at)
    wd = at.session_state["workdir"]
    at.button(key="work_save").click().run()
    at.button(key="start_over").click().run()
    _ok(at)
    return at, wd, C


def _open_saved(at, wd):
    at.selectbox(key="work_pick").set_value(wd).run()
    at.button(key="work_open").click().run()
    _ok(at)
    return at.session_state["work_msg"]


def test_a_clean_dbf_cut_short_is_said_when_the_work_opens(field, tmp_path, monkeypatch):
    """UI-4: a work whose clean .dbf was cut short (a copy that did not finish) opens with the line to clean it
    again, and every step draws (no crash reading the cut file)."""
    at, wd, C = _saved_clean_work(field, tmp_path, monkeypatch)
    dbf = os.path.splitext(C["shp"])[0] + ".dbf"
    b = open(dbf, "rb").read()
    open(dbf, "wb").write(b[: len(b) // 2])
    msg = _open_saved(at, wd)
    assert msg[0] == "warning" and "attribute rows" in msg[1] and "clean it again" in msg[1], msg
    assert at.session_state["cleaned"][at.session_state["active"]].get("clean_again")


def test_flagged_files_gone_are_said_when_the_work_opens(field, tmp_path, monkeypatch):
    """UI-8: a work whose flagged points were deleted opens with a line that says so; a new cleaning writes them
    again and the line goes."""
    at, wd, C = _saved_clean_work(field, tmp_path, monkeypatch)
    for k in ("flagged_shp", "flagged_zip"):
        for p in glob.glob(os.path.splitext(C[k])[0] + ".*"):
            os.remove(p)
    msg = _open_saved(at, wd)
    assert msg[0] == "warning" and "flagged points are no longer in the work folder" in msg[1], msg
    _clean(at)
    msg = at.session_state["work_msg"]
    assert not msg or "flagged points" not in str(msg[1])


def test_shapefile_counts_sees_a_dbf_cut_short(field, tmp_path):
    """UI-4: the count of the .dbf is the records its size holds, not only its header's."""
    import ast
    tree = ast.parse(open(APP, encoding="utf-8").read())
    fn = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "shapefile_counts"]
    ns = {"os": os}
    exec(compile(ast.Module(fn, []), APP, "exec"), ns)
    shp = _copy_shp(field["shp"], str(tmp_path / "c"), "Cut")
    n = field["n"]
    assert ns["shapefile_counts"](shp) == (n, n)
    dbf = os.path.splitext(shp)[0] + ".dbf"
    b = open(dbf, "rb").read()
    open(dbf, "wb").write(b[: len(b) // 2])
    n_shp, n_dbf = ns["shapefile_counts"](shp)
    assert 0 < n_dbf < n


# ------------------------------------------------------------------------------------------------ UI-5
def test_a_point_file_without_prj_is_said_before_clean(field, tmp_path, monkeypatch):
    """UI-5: a point export with no .prj is said in step 1 and in step 3 at once, before Clean refuses it."""
    shp = _copy_shp(field["shp"], str(tmp_path / "noprj"), "Noprj")
    os.remove(os.path.splitext(shp)[0] + ".prj")
    at = _app(tmp_path / "ws", monkeypatch)
    _open(at, shp)
    warns = [w.value for w in at.warning if "no coordinate system" in w.value]
    assert len(warns) >= 2, [w.value for w in at.warning]               # step 1 (with the file's name) and step 3
    assert any(w.startswith(at.session_state["active"] + ": ") for w in warns)


def test_a_file_with_prj_has_no_such_warning(field, tmp_path, monkeypatch):
    at = _app(tmp_path / "ws", monkeypatch)
    _open(at, field["shp"])
    assert not any("no coordinate system" in w.value for w in at.warning)


# ------------------------------------------------------------------------------------------------ UI-6
def test_an_empty_open_and_a_polygon_file_as_data_get_their_reason(field, tmp_path, monkeypatch):
    """UI-6: Open with nothing given says so on the page; a boundary .geojson given as the data is named a polygon
    file for step 1's field boundary, not 'an empty zip or folder'."""
    at = _app(tmp_path / "ws", monkeypatch)
    at.button(key="open_btn").click().run()
    _ok(at)
    assert any("Nothing to open" in e.value for e in at.error), [e.value for e in at.error]
    _open(at, field["boundary"])
    err = str(at.session_state["open_error"])
    assert "a polygon file" in err and "field boundary" in err and "empty zip or folder" not in err, err
    assert err.count("a polygon file") == 1, err                 # named once (not again for its copy in the work)
    assert not at.session_state["datasets"]


# ------------------------------------------------------------------------------------------------ UI-7
def test_step_6_repeats_the_settings_changed_warning(field, tmp_path, monkeypatch):
    """UI-7: a setting changed after the cleaning is said in step 6 too, over the files of that cleaning."""
    at = _app(tmp_path / "ws", monkeypatch)
    _open(at, field["shp"])
    _clean(at)
    assert not any(STALE6 in w.value for w in at.warning)
    at.number_input(key="k_sd").set_value(2.5).run()
    _ok(at)
    six = [w.value for w in at.warning if STALE6 in w.value]
    assert len(six) == 1 and six[0].startswith(at.session_state["active"] + ": "), six


# ------------------------------------------------------------------------------------------------ UI-9
def _greenish(hexcode: str) -> bool:
    h = hexcode.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hue, light, sat = colorsys.rgb_to_hls(r, g, b)
    return 80 <= hue * 360 <= 170 and sat > 0.25 and 0.1 < light < 0.9


def test_the_theme_and_the_maps_use_the_blues_never_green():
    """UI-9: no green in the Streamlit theme, the page's CSS, the kept colour of the maps and of the replay."""
    import brand
    cfg_txt = open(os.path.join(ROOT, ".streamlit", "config.toml"), encoding="utf-8").read()
    with open(os.path.join(ROOT, ".streamlit", "config.toml"), "rb") as fh:
        theme = tomllib.load(fh)["theme"]
    assert theme["greenColor"].upper() in ("#00358E", "#009CDE")
    for txt in (cfg_txt, open(os.path.join(ROOT, "app", "brand.py"), encoding="utf-8").read()):
        bad = [c for c in re.findall(r"#[0-9A-Fa-f]{6}\b", txt) if _greenish(c)]
        assert not bad, bad
    assert brand.KEPT == brand.LIGHT_BLUE and brand.map_colors["kept"] == [0, 156, 222]
    src = open(APP, encoding="utf-8").read()
    steps = re.search(r"STEP_COLORS = \{.*?\}", src, re.S).group(0) + re.search(r"ATTR_COLORS = \{.*?\}", src).group(0)
    assert '"kept": brand.KEPT' in steps
    assert not [c for c in re.findall(r"#[0-9A-Fa-f]{6}\b", steps) if _greenish(c)]
    # the kept readings stand apart from every removed step's colour on the map
    cols = re.findall(r"#[0-9A-Fa-f]{6}\b", steps)
    assert brand.KEPT.upper() not in {c.upper() for c in cols}
    html = open(os.path.join(ROOT, "engine", "replay_player.html"), encoding="utf-8").read()
    assert re.search(r'KEPT = "#009CDE"', html) and "#00B373;" not in html.split("<script")[0]
    # no removed step is a second blue next to the faint light-blue kept readings (moisture was a dark blue)
    kept_hue = colorsys.rgb_to_hls(*(int(brand.KEPT[i:i + 2], 16) / 255 for i in (1, 3, 5)))[0] * 360
    for c in cols:
        hue, light, sat = colorsys.rgb_to_hls(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))
        assert sat < 0.25 or abs(hue * 360 - kept_hue) > 40, c       # a grey, or a hue far from the light blue


# the colours that are not the app's own tones: the categorical palettes (one colour per combine / dataset) and the
# drawing of a John Deere combine in the replay; the yield ramps are named (RdYlGn), not written as hex
_GREEN_EXEMPT = (re.compile(r"^PALETTE_CAT = \["), re.compile(r'^\s*"#90A4AE", "#1DE9B6"'),
                 re.compile(r"^const PALETTE = \["), re.compile(r"^const JD = \{"))


def _greenish_rgb(r: int, g: int, b: int) -> bool:
    return _greenish(f"#{r:02X}{g:02X}{b:02X}")


@pytest.mark.parametrize("rel", [os.path.join("app", "oced.py"), os.path.join("app", "brand.py"),
                                 os.path.join("engine", "replay_player.html")])
def test_no_green_success_tone_anywhere_in_the_app_or_the_replay(rel):
    """UI-9: every colour written in the app and in the replay (hex #RRGGBB / #RGB, rgb() / rgba(), [r, g, b]) is
    not green, the success boxes and states included; only the categorical palettes and the drawing of a John Deere
    combine are left as they are."""
    bad = []
    for i, line in enumerate(open(os.path.join(ROOT, rel), encoding="utf-8").read().splitlines(), 1):
        if any(p.search(line) for p in _GREEN_EXEMPT):
            continue
        for h in re.findall(r"#([0-9A-Fa-f]{6})\b", line):
            if _greenish("#" + h):
                bad.append((i, h))
        for h in re.findall(r"#([0-9A-Fa-f]{3})\b", line):
            if _greenish("#" + "".join(ch * 2 for ch in h)):
                bad.append((i, h))
        for r, g, b in re.findall(r"(?:rgba?\(|\[)\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\b", line):
            if max(int(r), int(g), int(b)) <= 255 and _greenish_rgb(int(r), int(g), int(b)):
                bad.append((i, f"{r},{g},{b}"))
    assert not bad, (rel, bad)


def test_the_success_boxes_use_the_navy_tone():
    """UI-9: the factor applied, the seam no larger than the field's own and the level within 3 % are told in the
    navy tone (the light background and navy edge of the other neutral boxes), never the green pair used before."""
    src = open(APP, encoding="utf-8").read()
    assert "#E8F7F0" not in src.upper() and "#00784D" not in src.upper()
    fo = src[src.index("def factor_outcome_box("):]
    assert '("#F3F7FC", "#00358E")' in fo[:fo.index("else:")]
    seam = src[src.index("elif float(final) <= float(sc[\"median_pct\"]):"):]
    assert seam.split("\n")[1].strip() == 'tone = ("#F3F7FC", "#00358E")'
    lvl = src[src.index('band = CL.get("band", "")'):]
    assert 'tone = ("#F3F7FC", "#00358E") if band in ("<= 1 %", "1-3 %")' in lvl[:300]
    html = open(os.path.join(ROOT, "engine", "replay_player.html"), encoding="utf-8").read()
    assert ".state.work { color: #FFFFFF; background: #00358E; }" in html
    assert ".zcard .yes { color: #00358E;" in html
