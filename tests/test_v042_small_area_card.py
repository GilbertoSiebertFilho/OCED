# -*- coding: utf-8 -*-
"""0.4.2, the small area's map like the harvest replay, on synthetic data only: a reading the cleaning removed whose
strip reaches into any polygon is drawn in the replay's grey wherever it is drawn (decided per reading: a reading
inside one plot and near the next is grey for both, its whole strip drawn once), one removed outside every polygon
stays orange, by hand purple, left out by the import blue, and the chips count readings once; a click on a reading
shows the replay's card of it (engine.replay.reading_cards: the same lines, words and values as Play the harvest's
card, its small area line the player's, small_area.counts_most), then the small area's lines of the polygon clicked
and the whole calculation (small_area.ground_card_text), two decimals and units on every number; without the replay's
card the map says why. Display only: the small area's figures do not change.

    python -m pytest -q tests/test_v042_small_area_card.py
"""
from __future__ import annotations

import ast
import html as H
import os
import re
import sys

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
from shapely.geometry import box

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "app"))

from engine import replay as rp  # noqa: E402
from engine.clean import small_area as sa  # noqa: E402
from engine.clean import yield_clean as yc  # noqa: E402
from tests import test_small_area_ground as T  # noqa: E402
from tests.synthetic import make_field  # noqa: E402

APP = os.path.join(ROOT, "app", "oced.py")
PLAYER = os.path.join(ROOT, "engine", "replay_player.html")
SA_DEFS = ("small_area_map_data", "SA_MAP_MARGIN_M", "SA_MAP_MAX", "SA_FILL", "SA_LINE", "SA_YIELD", "SA_STRIP_ALPHA",
           "ATTR_INFO", "rgba_of", "fmt_value", "SA_GREY", "SA_GREY_RGB", "SA_PART_GREY", "SA_FT2_PER_AC",
           "SA_NO_SPEED", "sa_replay_cards", "sa_reading_card", "_sa_n", "_sa_cap", "sa_card_html", "sa_state_legend",
           "small_area_map_caption", "sa_edit_of", "SA_BACK_GROUND")    # 0.4.4: the card's hand edits


def _app_defs(ns, *names):
    """Functions and module-level constants of app/oced.py by name, run into `ns`, without running the page."""
    tree = ast.parse(open(APP, encoding="utf-8").read())
    nodes = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name in names)
             or (isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
                 and n.targets[0].id in names)]
    exec(compile(ast.Module(nodes, []), APP, "exec"), ns)
    return ns


def _ns():
    import replay_view
    import streamlit as st
    return _app_defs({"st": st, "sarea": sa, "np": np, "pd": pd, "html": H, "replay_view": replay_view, "sys": sys},
                     *SA_DEFS)


def _entries(M, margin_max):
    """The map's entries as small_area_map_data sorts and caps them: (touch first, polygon, row) and each one's
    reading (src, row)."""
    rows = sorted((0 if D["touch"][j] else 1, k, j) for k, p in enumerate(M["polygons"])
                  for D in [M["ground_rows"][p["name"]]] for j in range(len(D["idx"])))[:margin_max]
    keys = [(str(M["ground_rows"][M["polygons"][k]["name"]]["src"][j]),
             int(M["ground_rows"][M["polygons"][k]["name"]]["row"][j])) for _c, k, j in rows]
    return rows, keys


@pytest.fixture(scope="module")
def clean(tmp_path_factory):
    d = str(tmp_path_factory.mktemp("sa42"))
    F = make_field(d)
    g = gpd.read_file(F["shp"]).iloc[:3000].copy()
    shp = os.path.join(d, "Synthetic_small.shp")
    g.to_file(shp, engine="pyogrio")
    S = {"method": "sms3sigma", "machines": {"harmonise": False}, "tag": "syn",
         "aoi": {"file": F["boundary"], "buffer_m": 0.01, "clip_output": True}}
    R = yc.run(shp, os.path.join(d, "out"), S, log=lambda m: None)
    G = gpd.read_file(R["files"]["flagged_shp"])
    x0, x1, y0, y1 = G.geometry.x.min(), G.geometry.x.max(), G.geometry.y.min(), G.geometry.y.max()
    poly = os.path.join(d, "plots.geojson")
    gpd.GeoDataFrame({"name": ["P1", "P2"]},
                     geometry=[box(x0 + (x1 - x0) * 0.3, y0 + (y1 - y0) * 0.31, x0 + (x1 - x0) * 0.6,
                                   y0 + (y1 - y0) * 0.62),
                               box(x0 + 0.0001, y0, x0 + (x1 - x0) * 0.2, y0 + (y1 - y0) * 0.22)],
                     crs=4326).to_file(poly, driver="GeoJSON")
    return {"R": R, "poly": poly, "dir": d}


@pytest.fixture(scope="module")
def mapdata(clean):
    ns = _ns()
    fz = clean["R"]["files"]["flagged_zip"]
    return ns, ns["small_area_map_data"](fz, 0.0, clean["poly"], 0.0, "clip", "ground")


# ------------------------------------------------------------------------------------------------ the grey
def test_the_grey_is_the_replays():
    """The app's grey of a reading the cleaning removed is the player's (replay_player.html const GREY), and the
    player still paints a removed reading with it."""
    ns = _app_defs({}, "SA_GREY", "SA_GREY_RGB", "SA_FILL", "SA_LINE", "SA_PART_GREY")
    src = open(PLAYER, encoding="utf-8").read()
    m = re.search(r'const GREY = "(#[0-9A-Fa-f]{6})"', src)
    assert m and rp.player_grey() == m.group(1).upper() == ns["SA_GREY"].upper()
    assert "if (b === 201) return GREY;" in src                  # bucket 201: a removed reading
    rgb = [int(m.group(1)[i:i + 2], 16) for i in (1, 3, 5)]
    assert ns["SA_GREY_RGB"] == rgb
    assert ns["SA_FILL"]["removed_in"][:3] == ns["SA_LINE"]["removed_in"][:3] == ns["SA_PART_GREY"][:3] == rgb
    # the other states keep their colours: orange outside a polygon, purple by hand, light blue left out
    assert ns["SA_FILL"]["removed"][:3] == [245, 166, 35] and ns["SA_FILL"]["hand"][:3] == [171, 71, 188]
    assert ns["SA_FILL"]["left_out"][:3] == [0, 156, 222]


def test_removed_inside_a_polygon_is_grey_outside_orange(clean, mapdata):
    """Grey is a reading's state: every strip and part of a reading the cleaning removed whose strip touches any
    polygon is the grey; orange only for one outside every polygon; the chips count readings, each once."""
    ns, MD = mapdata
    fz = clean["R"]["files"]["flagged_zip"]
    M = sa.detail_of(fz, clean["poly"], "clip", margin_m=ns["SA_MAP_MARGIN_M"], method="ground")
    rows, keys = _entries(M, ns["SA_MAP_MAX"])
    st_ = [str(M["ground_rows"][M["polygons"][k]["name"]]["status"][j]) for _c, k, j in rows]
    inside = {keys[i] for i, (c, _k, _j) in enumerate(rows) if c == 0}
    grey, orange = set(), set()
    for s in MD["strips"]:
        i = s["c"]
        if st_[i] == "removed" and keys[i] in inside:
            assert s["rgb"] == ns["SA_FILL"]["removed_in"] and s["line"] == ns["SA_LINE"]["removed_in"]
            grey.add(keys[i])
        elif st_[i] == "removed":
            assert s["rgb"] == ns["SA_FILL"]["removed"] and s["line"] == ns["SA_LINE"]["removed"]
            orange.add(keys[i])
        else:
            assert s["rgb"][:3] != ns["SA_GREY_RGB"]
    assert grey and orange                                     # both on this field
    for q in MD["parts"]:
        assert (q["rgb"] == ns["SA_PART_GREY"]) == (st_[q["c"]] == "removed")
    n_in = len({keys[i] for i, s in enumerate(st_) if s == "removed" and keys[i] in inside})
    n_out = len({keys[i] for i, s in enumerate(st_) if s == "removed" and keys[i] not in inside})
    assert MD["n_grey"] == n_in == len(grey) and MD["n_out"] == n_out == len(orange)
    assert MD["n_auto"] == n_in + n_out and MD["n_drawn"] == len(set(keys))
    leg = ns["sa_state_legend"](MD)
    assert f"Removed by the cleaning, inside a polygon ({n_in:,})" in leg
    assert f"Removed by the cleaning, outside every polygon ({n_out:,})" in leg
    assert "rgba(94,107,121," in leg and "Polygon line" in leg and "Removed by hand" not in leg
    cap = ns["small_area_map_caption"](MD)
    assert f"where its strip reaches into a polygon ({n_in:,} here), in orange outside every polygon ({n_out:,} here)" \
        in cap and "could not be made" not in cap

def test_the_map_changes_no_figure(clean, mapdata):
    """Display only: the sums under the map are measure's, and the small area's record is the same as the one the
    measure writes (the map reads the cleaning, writes nothing)."""
    ns, MD = mapdata
    fz = clean["R"]["files"]["flagged_zip"]
    M = sa.detail_of(fz, clean["poly"], "clip", margin_m=0.0, method="ground")
    assert MD["sums"] == [sa.polygon_sum_text(p) for p in M["polygons"]]
    for c in MD["cards"]:
        if c["title"].startswith("Polygon "):
            continue
        assert c["lines"] and c["rows"] and c["sa_rows"]


# ------------------------------------------------------------------------------------------------ the replay's card
def test_the_cards_say_what_the_replay_payload_sends(clean):
    """reading_cards writes the values the player's card writes: the payload's quantised columns of the same
    reading (dry yield as filtered, moisture, speed after the swath step, width and distance in ft), the combine's
    number, colour and short name, and the 3-sigma limits of P['limits']."""
    fs = clean["R"]["files"]["flagged_shp"]
    rec = sa.cleaning_record(clean["R"]["files"]["flagged_zip"])
    assert rec
    P = rp.replay_payload(fs, kind="clean", record=rec, rows=True)
    g = rp._read(fs)
    checked = 0
    for C in P["combines"]:
        n = C["n_shown"]
        assert n == C["n"]                                   # not thinned on this field
        col = {k: rp.decode_varint(v, n) for k, v in C["data"].items()}
        rows = C["rows"][:: max(1, n // 40)]
        RC = rp.reading_cards(g, rows, record=rec)
        for r in rows:
            i = C["rows"].index(r)
            c = RC[r]
            assert c["num"] == C["num"] and c["color"] == C["color"] and c["name"] == C["name"]
            L = {x["label"]: x["text"] for x in c["rows"]}
            assert list(L) == ["Dry yield", "Moisture", "Speed", "Swath width", "State"]
            y = (col["yf"] if "yf" in col else col["y"])[i] * P["y_q"]
            assert L["Dry yield"].startswith(f"{y:,.2f} bu/ac")
            assert L["Moisture"].startswith(f"{col['m'][i] * 0.01:,.2f} %")
            s = (col["sf"] if "sf" in col else col["s"])[i] * 0.01
            assert L["Speed"].startswith(f"{s:,.2f} mph")
            w, d = col["w"][i] * P["wd_q"] / rp.FT, col["d"][i] * P["wd_q"] / rp.FT   # 0.01 ft (0.4.2)
            assert L["Swath width"].startswith(f"{w:,.2f} ft") and L["Swath width"].endswith(f"distance {d:,.2f} ft")
            lim = P["limits"][C["id"]]
            for k in (k for k in lim if "yield" in str(lim[k][2])):
                assert f"({k})" in L["Dry yield"]
            assert ("3-sigma limits of all the combines (one group)" if P.get("limits_of") == "all"
                    else "3-sigma limits of this combine") in L["Dry yield"]
            assert re.search(r"\d \d{2}:\d{2}:\d{2}$", c["clock"]) or re.search(r"· \d{2}:\d{2}:\d{2}$", c["clock"])
            checked += 1
    assert checked > 20


def test_the_state_line_is_the_players(clean):
    """The state of a reading in the player's words (stateText): kept, removed by a step's name with ▲ / ▼ on the
    limit it broke, removed or kept by hand with what the automatic cleaning did, asked but not applied, and a fate
    that moved with the limits."""
    fs = clean["R"]["files"]["flagged_shp"]
    rec = sa.cleaning_record(clean["R"]["files"]["flagged_zip"])
    g = rp._read(fs)
    names = rp.step_names_of(rec)
    keep = g["Keep"].astype(int).to_numpy()
    rb = g["Rem_By"].astype(str).to_numpy()
    kept = int(np.flatnonzero(keep == 1)[0])
    s5 = int(next(i for i in range(len(g)) if keep[i] == 0 and rb[i].startswith("S5")))
    RC = rp.reading_cards(g, [kept, s5], record=rec)
    st = {r: {x["label"]: x["text"] for x in RC[r]["rows"]}["State"] for r in RC}
    assert st[kept] == "Kept"
    assert st[s5] == "Removed by " + (names.get(rb[s5]) or names.get(rb[s5][:2]) or rb[s5])
    dy = {x["label"]: x for x in RC[s5]["rows"]}["Dry yield"]
    assert ("▲ above S5" in dy["text"] or "▼ below S5" in dy["text"]) and '<b class="out">' in dy["html"]
    # edits by hand: the columns a cleaning with an edits file writes
    g2 = g.copy()
    g2["Man_Edit"], g2["Rem_Auto"] = "", g2["Rem_By"].where(g2["Keep"].astype(int) == 0, "")
    k2 = int(np.flatnonzero(keep == 1)[1])
    g2.loc[g2.index[k2], ["Keep", "Rem_By", "Man_Edit", "Rem_Auto"]] = [0, "SM", "R", ""]
    g2.loc[g2.index[s5], ["Keep", "Rem_By", "Man_Edit"]] = [1, "", "K"]
    k3 = int(np.flatnonzero(keep == 1)[2])
    g2.loc[g2.index[k3], "Rem_Auto"] = "S5b"                  # kept now, removed by the automatic cleaning
    RC2 = rp.reading_cards(g2, [k2, s5, k3, kept], record=rec)
    st2 = {r: {x["label"]: x["text"] for x in RC2[r]["rows"]}["State"] for r in RC2}
    assert st2[k2] == "Removed by hand (the automatic cleaning: kept)"
    assert st2[s5].startswith("Kept by hand (the automatic cleaning: removed by ")
    assert st2[k3].startswith("Kept: came back when the limits moved (the automatic cleaning: removed by ")
    assert st2[kept] == "Kept"


NUM = re.compile(r"(?<![\w.])-?\d[\d,]*(?:\.\d+)?")


def _numbers_ok(t: str) -> int:
    """Every number of a card's line with two decimals and a unit (a step code, a polygon's name, a count of readings
    and the '3-sigma' of a name are not numbers to write so); the numbers seen."""
    t = re.sub(r"\((S\d[a-z]?)\)", "(step)", t)                # a step code is a name, not a number
    t = re.sub(r"\b(above|below) S\d[a-z]?", "", t)
    t = re.sub(r"\bP\d\b", "", t)                              # the polygons' names here
    t = t.replace("3-sigma", "three-sigma")                    # a name too
    t = re.sub(r"[\d,]+ readings", "n readings", t)            # a count
    seen = 0
    for m in NUM.finditer(t):
        v = m.group(0)
        assert re.fullmatch(r"-?[\d,]+\.\d{2}", v), (v, t)
        tail = t[m.end():m.end() + 7]
        assert (re.match(r" ?(bu/ac|%|mph|ft²/ac|ft²|ft|bu|ac|m )", tail) or tail.startswith(" –")
                or tail.startswith(" (step")), (v, t)
        seen += 1
    return seen


def test_two_decimals_and_units_on_every_number(mapdata):
    """Every number of a reading's card (the replay's lines, the small area's lines and the whole calculation) and of
    a polygon line's card: two decimals and a unit."""
    _ns_, MD = mapdata
    seen = 0
    for c in MD["cards"]:
        if not c.get("rows"):
            assert c["title"].startswith("Polygon ")
            texts = c["lines"]
        else:
            texts = ([x["text"] for x in c["rows"] if x["label"] != "State"] + [x["text"] for x in c["sa_rows"]]
                     + c["lines"][1:])                         # lines[0] (the title): the reading's machine and time
        for t in texts:
            seen += _numbers_ok(t)
    assert seen > 300
    # the hover (map_tooltip) keeps the general map's numbers: its 'sh' is ground_hover_fields', unchanged
    assert all("sh" in s for s in MD["strips"])


def test_the_card_texts_are_todays_words_with_two_decimals(clean, mapdata):
    """ground_card_text says what ground_text says, line by line in the same words, with its numbers in two decimals
    and its areas in ft² (ground_text, the engine's text, is unchanged); the polygon line's card the same of
    ground_sum_text and polygon_sum_text."""
    ns, _MD = mapdata
    fz = clean["R"]["files"]["flagged_zip"]
    M = sa.detail_of(fz, clean["poly"], "clip", margin_m=ns["SA_MAP_MARGIN_M"], method="ground")

    def words(t):
        """The words of a line without its numbers, their area units and the arithmetic signs."""
        t = re.sub(r"-?[\d,]+(?:\.\d+)?(?:\s*(?:ft²/ac|ft²|ac)(?![\w]))?|÷|\bx\b", " ", t)
        return re.sub(r"\s+", " ", t).strip()
    n = 0
    for p in M["polygons"]:
        D = M["ground_rows"][p["name"]]
        cl = M["cleaned_rows"].get(p["name"])
        for j in range(0, len(D["idx"]), 7):
            a, b = sa.ground_text(D, j, p["name"], cl), sa.ground_card_text(D, j, p["name"], cl)
            assert len(a) == len(b) and a[:2] == b[:2]
            for x, y in zip(a[2:], b[2:]):
                assert words(x) == words(y), (x, y)
                n += 1
            ft = float(D["full_ac"][j]) * sa.FT2_PER_AC
            assert f"= {ft:,.2f} ft²" in b[3]
        assert sa.ground_sum_card_text(p).startswith(f"{p['name']}: grain {p['ground']['grain_bu']:,.2f} bu / ground "
                                                     f"{p['ground']['ground_ac']:,.2f} ac (")
        assert sa.polygon_sum_card_text(p).endswith(f"= {p['kept']['dry_yield_bu_ac']:,.2f} bu/ac")
    assert n > 200

def test_the_card_html_is_the_replays_card_then_the_small_area(mapdata):
    ns, MD = mapdata
    c = next(c for c in MD["cards"] if c.get("rows") and c["head"].get("num")
             and any(r["label"] == "Small area" for r in c["rows"]) and c["sa_rows"][0]["label"].startswith("Inside"))
    h = ns["sa_card_html"](c)
    assert h.startswith('<div class="oced-sa-card"><div class="ch"><span class="num" style="background:')
    assert f'<span class="ct">{H.escape(c["head"]["clock"])}</span>' in h
    order = [h.index(x) for x in ('<span>Dry yield</span>', '<span>Moisture</span>', '<span>Speed</span>',
                                  '<span>Swath width</span>', '<span>Small area</span>', '<span>State</span>',
                                  f'In the small area: {H.escape(c["polygon"])}', '<span>Area inside</span>',
                                  'The whole calculation')]
    assert order == sorted(order)
    for line in c["lines"]:                                    # today's card: every line kept
        assert f"<li>{H.escape(line)}</li>" in h
    assert 'class="lim"' in h
    # the brand style has the card, with a phone layout
    import brand
    css = brand._css()
    assert ".oced-sa-card .cr" in css and "@media (max-width: 480px)" in css and "#00358E" in css
    # Streamlit's page sets 'p, ol, ul, dl { font-size: 1rem }': the card's list keeps the card's size
    assert re.search(r"\.oced-sa-card ul \{[^}]*font-size: inherit", css)


def test_a_reading_left_out_by_the_import_has_its_own_card(dec):
    """A reading the import left out is not in the flagged file (the replay has no card of it): its card is made of
    its own values, with the replay's lines and words, the replay's small area line (the polygon where it counts
    most) and the small area's lines; its head has the combine's number and colour when its machine is a combine of
    the flagged file, and the replay's date and clock."""
    ns = _app_defs({"np": np, "html": H, "sarea": sa}, "sa_reading_card", "_sa_n", "_sa_cap", "SA_FT2_PER_AC",
                   "SA_NO_SPEED", "sa_card_html")
    M = sa.measure_all(T._flagged(), T._polys(), "clip", "ground", decoded=dec, detail_margin_m=10)
    D, p = M["ground_rows"]["P"], M["polygons"][0]
    q = int(np.flatnonzero(np.asarray(D["status"]) == "left_out")[0])
    full = sa.ground_card_text(D, q, "P", M["cleaned_rows"]["P"])
    tip = sa.ground_hover_fields(D, q, "P")
    most = sa.counts_most(M)
    key = (str(D["src"][q]), int(D["row"][q]))
    assert key[0] == "decoded" and key in most
    mo = (M["polygons"][most[key][0] - 1], int(np.round(1000 * most[key][1])))
    heads = {"combines": {"C1": {"num": 1, "color": "#00B373", "name": "C1"}}, "has_clock": True}
    c = ns["sa_reading_card"](D, q, p, full, tip, None, most=mo, heads=heads)
    L = {x["label"]: x["text"] for x in c["rows"]}
    assert list(L) == ["Dry yield", "Moisture", "Speed", "Swath width", "Small area", "State"]
    assert L["Dry yield"] == f"{float(D['yield'][q]):,.2f} bu/ac" and L["Moisture"] == "12.00 %"
    assert L["Speed"] == "— mph (not in the decoded reading)"
    assert L["State"].startswith("Left out by the import (")
    assert L["Small area"] == (f"P · {mo[1] / 10:,.2f} % of its strip inside · grain / ground "
                               f"{p['ground']['dry_yield_bu_ac']:,.2f} bu/ac")
    assert c["head"] == {"num": 1, "color": "#00B373", "name": "C1", "clock": "Tue 1 Sep 2026 · 10:02:00"}
    assert '<span class="num" style="background:#00B373">1</span><b>C1</b>' in ns["sa_card_html"](c)
    S = {x["label"]: x["text"] for x in c["sa_rows"]}
    sh = float(D["share"][q])
    assert S["Inside P"] == f"{100 * sh:,.2f} % of its strip · {float(D['grain'][q]):,.2f} bu"
    assert S["Area inside"].endswith(f"({100 * sh:,.2f} %)")
    G = p["ground"]
    assert f"% of its grain ({G['grain_bu']:,.2f} bu)" in S["Part of P"]
    assert c["title"] == full[0] and c["lines"] == full[1:]
    # a machine that is no combine of the flagged file: its name, no number; no heads at all: the same
    c2 = ns["sa_reading_card"](D, q, p, full, tip, None, most=mo, heads={"combines": {}, "has_clock": True})
    assert c2["head"]["num"] is None and c2["head"]["name"] == "C1"
    # a decoder that writes UTC (a John Deere file): the head on this computer's clock, as the flagged readings'
    # cards (reading_times), and the 'Reading:' line says its time is the file's UTC
    cu = ns["sa_reading_card"](D, q, p, full, tip, None, most=mo, heads=dict(heads, src_fmt="jd_jdl"))
    assert cu["head"]["clock"] == rp.clock_of_text(D["time"][q], True, "jd_jdl")
    assert cu["title"] == full[0].replace(str(D["time"][q]), str(D["time"][q]) + " UTC (as in the file)", 1)
    assert "UTC" not in c["title"] and "Reading: " + H.escape(cu["title"]) in ns["sa_card_html"](cu)
    assert '<span class="num"' not in ns["sa_card_html"](c2)
    # a reading outside the polygon: no small area line (as the player), its own line says so
    o = int(np.flatnonzero(~np.asarray(D["touch"], bool))[0])
    co = ns["sa_reading_card"](D, o, p, sa.ground_card_text(D, o, "P"), sa.ground_hover_fields(D, o, "P"), None)
    assert "Small area" not in {x["label"] for x in co["rows"]}
    assert [(x["label"], x["text"]) for x in co["sa_rows"]] == [("Outside P", "not counted")]

@pytest.fixture(scope="module")
def dec(tmp_path_factory):
    p = T._decoded(str(tmp_path_factory.mktemp("dec42") / "x_decoded.shp"))
    D, note = sa.decoded_values(p, T.IMPORT_REC)
    assert note is None
    return D


# ------------------------------------------------------------------------------------------------ adjacent plots
@pytest.fixture(scope="module")
def adjacent(tmp_path_factory):
    """Two adjacent polygons on the hand-made field of test_small_area_ground: A (x 0..56 m) holds pass 1 (x 45..55 m,
    two readings removed by S5a), whose strips end 1 m from B (x 56..100 m), so they are in B's rows too (within the
    map's 10 m) without touching it; pass 2 (x 50..60 m) touches both, more in A (60 %) than in B (40 %)."""
    d = tmp_path_factory.mktemp("adj42")
    fs = str(d / "adj_flagged.shp")
    T._flagged().to_file(fs, engine="pyogrio")
    poly = str(d / "adj_plots.geojson")
    gpd.GeoDataFrame({"name": ["A", "B"]}, geometry=[box(T.X0, T.Y0, T.X0 + 56, T.Y0 + 100),
                                                     box(T.X0 + 56, T.Y0, T.X0 + 100, T.Y0 + 100)],
                     crs=T.CRS).to_file(poly, driver="GeoJSON")
    ns = _ns()
    fn = ns["small_area_map_data"]
    MD = getattr(fn, "__wrapped__", fn)(fs, 0.0, poly, 0.0, "clip", "ground")
    M = sa.detail_of(fs, poly, "clip", margin_m=ns["SA_MAP_MARGIN_M"], method="ground")
    return {"ns": ns, "MD": MD, "M": M, "fs": fs, "poly": poly}


def test_a_removed_reading_inside_one_plot_and_near_the_next_is_grey_once(adjacent):
    """The check's case: a reading the cleaning removed inside plot A and within 10 m of plot B is in the rows of both;
    it is grey wherever it is drawn (never orange on top of the grey), its whole strip is drawn once, and the chips and
    the caption count it once, as inside a polygon."""
    ns, MD, M = adjacent["ns"], adjacent["MD"], adjacent["M"]
    rows, keys = _entries(M, ns["SA_MAP_MAX"])
    st_ = [str(M["ground_rows"][M["polygons"][k]["name"]]["status"][j]) for _c, k, j in rows]
    removed = {keys[i] for i, s in enumerate(st_) if s == "removed"}
    assert len(removed) == 2
    for kk in removed:                                         # in the rows of A (touching) and of B (not)
        where = {(M["polygons"][k]["name"], c == 0) for (c, k, _j), x in zip(rows, keys) if x == kk}
        assert where == {("A", True), ("B", False)}
    seen = {}
    for s in MD["strips"]:
        seen[keys[s["c"]]] = seen.get(keys[s["c"]], 0) + 1
        if keys[s["c"]] in removed:
            assert s["rgb"] == ns["SA_FILL"]["removed_in"] and s["line"] == ns["SA_LINE"]["removed_in"]
            assert rows[s["c"]][1] == 0                        # drawn as its entry of A, where it counts
    assert set(seen) == set(keys) and set(seen.values()) == {1}   # every reading's whole strip once
    for q in MD["parts"]:
        if keys[q["c"]] in removed:
            assert q["rgb"] == ns["SA_PART_GREY"]
    assert not any(s["rgb"] == ns["SA_FILL"]["removed"] for s in MD["strips"])
    assert MD["n_grey"] == 2 and MD["n_out"] == 0 and MD["n_auto"] == 2 and MD["n_drawn"] == MD["n_all"] == len(
        set(keys))
    leg = ns["sa_state_legend"](MD)
    assert "Removed by the cleaning, inside a polygon (2)" in leg and "outside every polygon" not in leg
    cap = ns["small_area_map_caption"](MD)
    assert "where its strip reaches into a polygon (2 here), in orange outside every polygon, " in cap


def test_a_reading_in_two_plots_names_where_it_counts_most(adjacent):
    """Pass 2 has a part in A (60 %) and in B (40 %): its whole strip is drawn once, with the card of A (where it
    counts most); its part in each plot carries that plot's card. Every card's small area line names A with 60.00 %, as
    the player (replay_part's by_row, the payload's sp / ss); the lines under it are the plot clicked, exact."""
    ns, MD, M = adjacent["ns"], adjacent["MD"], adjacent["M"]
    rows, keys = _entries(M, ns["SA_MAP_MAX"])
    both = [kk for kk in set(keys) if sum(1 for (c, _k, _j), x in zip(rows, keys) if x == kk and c == 0) == 2]
    assert len(both) == 2                                      # the two readings of pass 2
    fl = sa._read_flagged(adjacent["fs"])
    BR = sa.replay_part(sa.measure_all(fl, sa.read_polygons(adjacent["poly"])[0], "clip", "ground"), len(fl))["by_row"]
    for kk in both:
        assert int(BR["poly"][kk[1]]) == 1 and int(BR["share"][kk[1]]) == 600
        strip = [s for s in MD["strips"] if keys[s["c"]] == kk]
        assert len(strip) == 1 and rows[strip[0]["c"]][1] == 0
        parts = {M["polygons"][rows[q["c"]][1]]["name"]: MD["cards"][q["c"]] for q in MD["parts"] if keys[q["c"]] == kk}
        assert set(parts) == {"A", "B"}
        gA = M["polygons"][0]["ground"]["dry_yield_bu_ac"]
        for name, c in parts.items():
            L = {x["label"]: x["text"] for x in c["rows"]}
            assert L["Small area"] == f"A · 60.00 % of its strip inside · grain / ground {gA:,.2f} bu/ac"
            assert c["polygon"] == name and c["sa_rows"][0]["label"] == f"Inside {name}"
            assert c["sa_rows"][0]["text"].startswith("60.00 % of its strip" if name == "A" else "40.00 % of its strip")
    # every flagged reading: the card's small area line is the player's (no line where the player has none)
    names = [p["name"] for p in M["polygons"]]
    for i, kk in enumerate(keys):
        L = {x["label"]: x["text"] for x in MD["cards"][i]["rows"]}
        k, q = int(BR["poly"][kk[1]]), int(BR["share"][kk[1]])
        if k == 0:
            assert "Small area" not in L
        else:
            assert L["Small area"].startswith(f"{names[k - 1]} · {q / 10:,.2f} % of its strip inside")


def test_counts_most_is_the_replays_small_area_column(clean):
    """small_area.counts_most is the one computation behind the replay's by_row (sp / ss) and the map card's line:
    replay_part's by_row is counts_most's flagged rows (the share in 0.1 %), as replay_part wrote it before."""
    fz = clean["R"]["files"]["flagged_zip"]
    fl = sa._read_flagged(fz)
    M = sa.measure_all(fl, sa.read_polygons(clean["poly"])[0], "clip", "ground",
                       cols=sa.columns_of(fl, sa.cleaning_record(fz)))
    BR = sa.replay_part(M, len(fl))["by_row"]
    CM = sa.counts_most(M)
    assert CM and int((BR["poly"] > 0).sum()) == sum(1 for (s_, _r) in CM if s_ == "flagged")
    for (s_, r_), (k, sh) in CM.items():
        if s_ == "flagged":
            assert BR["poly"][r_] == k and BR["share"][r_] == int(np.round(1000 * sh))
    # the loop replay_part had before 0.4.2, vectorised per polygon
    poly_of, share_of, best = (np.zeros(len(fl), np.int64), np.zeros(len(fl), np.int64), np.zeros(len(fl)))
    for k, p in enumerate(M["polygons"], start=1):
        D = M["ground_rows"][p["name"]]
        sh_all = np.asarray(D["share"], float)
        c = np.asarray(D["touch"], bool) & (sh_all > 0) & np.array([str(s) == "flagged" for s in D["src"]], bool)
        ii, sh = np.asarray(D["row"], np.int64)[c], sh_all[c]
        better = sh > best[ii]
        poly_of[ii[better]], share_of[ii[better]] = k, np.round(1000 * sh[better]).astype(np.int64)
        best[ii[better]] = sh[better]
    assert np.array_equal(poly_of, BR["poly"]) and np.array_equal(share_of, BR["share"])


# ------------------------------------------------------------------------------------------------ no replay card
def test_without_the_replays_card_the_map_says_so(adjacent, monkeypatch):
    """When the replay's card cannot be made: the map says why under it and the console logs it; a flagged reading's
    card is worded for it (speed not available, not 'not in the decoded reading'), and its state keeps the step code
    as written (only the first letter in capitals)."""
    ns = _ns()
    rpm = ns["replay_view"].rp

    def boom(*a, **k):
        raise RuntimeError("no file")
    monkeypatch.setattr(rpm, "_read", boom)
    ns["sarea"].read_clear()                        # 0.4.6: the file is not taken from an earlier read
    fn = ns["small_area_map_data"]
    MD = getattr(fn, "__wrapped__", fn)(adjacent["fs"], 0.0, adjacent["poly"], 0.0, "clip", "ground")
    assert MD["card_note"] == "RuntimeError: no file"
    assert "the card of Play the harvest could not be made (RuntimeError: no file)" in ns["small_area_map_caption"](MD)
    M = adjacent["M"]
    rows, keys = _entries(M, ns["SA_MAP_MAX"])
    i = next(i for i, (_c, k, j) in enumerate(rows) if str(M["ground_rows"][M["polygons"][k]["name"]]["status"][j])
             == "removed")
    L = {x["label"]: x["text"] for x in MD["cards"][i]["rows"]}
    assert L["Speed"] == "— mph (not available: the replay's card of the reading could not be made)"
    assert L["State"] == "Removed by the cleaning (S5a)"
    assert MD["cards"][i]["head"]["num"] is None and MD["cards"][i]["head"]["clock"].startswith("Tue 1 Sep 2026 · ")
    k_ = next(i for i, (_c, k, j) in enumerate(rows) if str(M["ground_rows"][M["polygons"][k]["name"]]["status"][j])
              == "kept")
    assert {x["label"]: x["text"] for x in MD["cards"][k_]["rows"]}["State"] == "Kept by the cleaning"
    assert ns["_sa_cap"]("removed by hand (Edit points)") == "Removed by hand (Edit points)"


def test_with_the_replays_card_a_flagged_reading_has_it(adjacent):
    """The map's own card of a flagged reading is the replay's (reading_cards): its combine's number and colour, the
    replay's clock (the same as the reading's time written by clock_of_text), the replay's state."""
    MD, M, ns = adjacent["MD"], adjacent["M"], adjacent["ns"]
    assert MD["card_note"] is None
    rows, keys = _entries(M, ns["SA_MAP_MAX"])
    g = rp._read(adjacent["fs"])
    RC = rp.reading_cards(g, sorted({r for _s, r in keys}))
    H_ = rp.card_heads(g)
    assert H_["combines"]["C1"]["num"] == 1 and H_["has_clock"] and "src_fmt" in H_
    for i, (_c, k, j) in enumerate(rows):
        c = MD["cards"][i]
        D = M["ground_rows"][M["polygons"][k]["name"]]
        rc = RC[keys[i][1]]
        assert c["head"] == {x: rc[x] for x in ("num", "color", "name", "clock")}
        assert rc["clock"] == rp.clock_of_text(D["time"][j])
        assert c["head"]["num"] == H_["combines"]["C1"]["num"] and c["head"]["color"] == H_["combines"]["C1"]["color"]
        assert [r for r in c["rows"] if r["label"] != "Small area"] == rc["rows"]


def test_clock_of_text():
    assert rp.clock_of_text("2026-09-19 19:00:51.0") == "Sat 19 Sep 2026 · 19:00:51"
    assert rp.clock_of_text("2026-09-19 19:00:51.96") == "Sat 19 Sep 2026 · 19:00:52"   # to 0.1 s, as the player
    assert rp.clock_of_text("not a time") == "not a time" and rp.clock_of_text("") == ""
    assert rp.clock_of_text("2026-09-19 19:00:51", has_clock=False) == "2026-09-19 19:00:51"
    # a UTC log's time on this computer's clock, hour by hour as reading_times; another format as written
    off = rp._clock_offset_h(np.floor(pd.Timestamp("2026-09-19 19:00:51").value / 1e9 / 3600.0) * 3600.0)
    moved = str(pd.Timestamp("2026-09-19 19:00:51") + pd.Timedelta(hours=off))
    assert rp.clock_of_text("2026-09-19 19:00:51.0", True, "jd_jdl") == rp.clock_of_text(moved)
    assert rp.clock_of_text("2026-09-19 19:00:51.0", True, "isoxml") == "Sat 19 Sep 2026 · 19:00:51"


def test_the_players_logged_notes_carry_their_unit():
    """The player's card and reading_cards write the logged yield and speed beside the filtered ones with their unit
    (the same words in both)."""
    src = open(PLAYER, encoding="utf-8").read()
    assert "(as filtered; logged ${fmt(c.y[i], 2)} bu/ac)" in src
    assert "(after the swath step; logged ${fmt(c.s[i], 2)} mph)" in src
    py = open(os.path.join(ROOT, "engine", "replay.py"), encoding="utf-8").read()
    assert 'f"(as filtered; logged {_cfmt(y_log)} bu/ac)"' in py
    assert 'f"(after the swath step; logged {_cfmt(s_log)} mph)"' in py
