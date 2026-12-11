# -*- coding: utf-8 -*-
"""0.4.8: the replay of a cleaning counts what the cleaning counts (engine/replay.counted_values,
engine/replay_player.html), on synthetic data only (every name, time, position and value is made up).

The flagged file of an SMS 3-sigma cleaning keeps each reading's logged distance and yield; the clean file holds the
swath step's own values: the strip Wdth_Opt x Dist_Opt and the per-area yields x Swath_Scl. Before 0.4.8 the replay of
the flagged file counted the logged distance and yield, so its acres, bushels, bu/ac and zone yields were not the
cleaning's. Checked here: the payload's totals and zone statistics equal the clean file's convention and the replay of
the clean file itself; the player's running totals (run in node when it is there) end exactly on each combine's
totals, also on a thinned replay; a file that is not a cleaning counts as before.

    python -m pytest -q tests/test_replay_counted.py --basetemp <short folder>
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import replay as rp  # noqa: E402
from tests.synthetic import WIDTH_FT, _lonlat  # noqa: E402

NODE = shutil.which("node")
FT2_PER_AC = 43560.0


def _flagged(seed: int = 3) -> pd.DataFrame:
    """A made-up flagged file of an SMS 3-sigma cleaning: two combines, east-west passes, one reading a second; some
    readings removed (Keep 0, Rem_By), some narrowed (Wdth_Opt < width, Swath_Scl > 1) and some shortened at the back
    (Dist_Opt < Distance)."""
    rng = np.random.default_rng(seed)
    rows = []
    t0 = pd.Timestamp("2026-09-14 13:00:00")
    for ci, m in enumerate(("SYN-COMBINE-A", "SYN-COMBINE-B")):
        t = t0
        for p in range(6):
            for i in range(60):
                x = 2.0 * i if p % 2 == 0 else 118.0 - 2.0 * i
                rows.append({"Machine": m, "Dataset": "Synthetic task", "x": x, "y": 60.0 * ci + 9.0 * p,
                             "Time": t.strftime("%Y-%m-%d %H:%M:%S"), "Track_deg_": 90.0 if p % 2 == 0 else 270.0})
                t = t + pd.Timedelta(seconds=1)
            t = t + pd.Timedelta(seconds=30)
    df = pd.DataFrame(rows)
    n = len(df)
    df["Duration_s"] = 1.0
    df["Speed_mph_"] = 4.47
    df["Distance_f"] = 2.0 / 0.3048 + rng.normal(0, 0.05, n)
    df["Swth_Wdth_"] = WIDTH_FT
    df["Moisture__"] = 13.0
    df["Yld_Vol_Dr"] = 60.0 + 8.0 * np.sin(df["x"].to_numpy() / 13.0) + rng.normal(0, 2.0, n)
    df["Obj__Id"] = np.arange(1, n + 1)
    narrow = rng.random(n) < 0.15
    short = rng.random(n) < 0.10
    df["Wdth_Opt"] = np.where(narrow, WIDTH_FT * rng.uniform(0.4, 0.95, n), WIDTH_FT)
    df["Dist_Opt"] = np.where(short, df["Distance_f"] * rng.uniform(0.3, 0.9, n), df["Distance_f"])
    df["Swath_Scl"] = (df["Swth_Wdth_"] * df["Distance_f"]) / (df["Wdth_Opt"] * df["Dist_Opt"])
    removed = rng.random(n) < 0.08
    df["Keep"] = np.where(removed, 0, 1)
    df["Rem_By"] = np.where(removed, "S5a", "")
    return df


def _gdf(df: pd.DataFrame):
    import geopandas as gpd
    lon, lat = _lonlat(df["x"].to_numpy(), df["y"].to_numpy())
    cols = [c for c in df.columns if c not in ("x", "y")]
    return gpd.GeoDataFrame(df[cols].reset_index(drop=True), geometry=gpd.points_from_xy(lon, lat), crs="EPSG:4326")


def _clean_file(df: pd.DataFrame) -> pd.DataFrame:
    """The clean file of the same cleaning, as yield_clean.write_all writes it: the kept readings with the optimised
    width and distance and the yield x Swath_Scl (no Keep / Rem_By / swath columns)."""
    k = df[df["Keep"] == 1].copy()
    k["Swth_Wdth_"] = k["Wdth_Opt"]
    k["Distance_f"] = k["Dist_Opt"]
    k["Yld_Vol_Dr"] = k["Yld_Vol_Dr"] * k["Swath_Scl"]
    return k.drop(columns=["Keep", "Rem_By", "Wdth_Opt", "Dist_Opt", "Swath_Scl"])


def _expected(df: pd.DataFrame) -> tuple[float, float]:
    k = df["Keep"].to_numpy() == 1
    a = (df["Wdth_Opt"] * df["Dist_Opt"]).to_numpy()[k] / FT2_PER_AC
    b = (df["Yld_Vol_Dr"] * df["Swath_Scl"]).to_numpy()[k] * a
    return float(a.sum()), float(b.sum())


def test_the_replay_of_a_cleaning_counts_the_clean_files_values():
    df = _flagged()
    A, B = _expected(df)
    P = rp.replay_payload("syn_flagged.shp", kind="clean", g=_gdf(df))
    T = P["totals"]
    assert T["area_ac"] == pytest.approx(round(A, 3), abs=1e-9) and T["bu"] == pytest.approx(round(B, 2), abs=1e-9)
    assert T["bu_ac"] == pytest.approx(round(B / A, 2), abs=1e-9)
    # the same figures as the replay of the clean file itself
    Pc = rp.replay_payload("syn_clean.shp", kind="import", g=_gdf(_clean_file(df)))
    assert Pc["totals"]["area_ac"] == pytest.approx(T["area_ac"], abs=1e-3)
    assert Pc["totals"]["bu"] == pytest.approx(T["bu"], abs=0.02)
    for c, cc in zip(P["combines"], Pc["combines"]):
        assert c["id"] == cc["id"]
        assert c["area_ac"] == pytest.approx(cc["area_ac"], rel=1e-9) and c["bu"] == pytest.approx(cc["bu"], rel=1e-9)
    # what the player needs to count so: the distance counted and the yield counted, where they differ
    assert all("dc" in c["data"] and "yf" in c["data"] for c in P["combines"])
    # the logged distance alone (before 0.4.8) would not give the cleaning's acres
    k = df["Keep"].to_numpy() == 1
    a_old = float((df["Wdth_Opt"] * df["Distance_f"]).to_numpy()[k].sum() / FT2_PER_AC)
    assert abs(a_old - A) > 0.01


def test_a_file_that_is_not_a_cleaning_counts_as_before():
    """The imported readings (and a flagged file of a cleaning without the swath step) count their own columns: no
    counted columns are sent and the totals are the logged width x distance."""
    df = _flagged().drop(columns=["Wdth_Opt", "Dist_Opt", "Swath_Scl"])
    P = rp.replay_payload("syn_flagged_plain.shp", kind="clean", g=_gdf(df))
    k = df["Keep"].to_numpy() == 1
    a = (df["Swth_Wdth_"] * df["Distance_f"]).to_numpy()[k] / FT2_PER_AC
    assert P["totals"]["area_ac"] == pytest.approx(round(float(a.sum()), 3), abs=1e-9)
    assert P["totals"]["bu"] == pytest.approx(round(float((df["Yld_Vol_Dr"].to_numpy()[k] * a).sum()), 2), abs=1e-9)
    assert not any("dc" in c["data"] or "yc" in c["data"] or "yf" in c["data"] for c in P["combines"])
    y, d = np.array([1.0]), np.array([2.0])
    assert rp.counted_values(None, "import", {}, "Yld_Vol_Dr", y, d) == (y, d)


def test_the_zone_yields_of_a_cleaning_are_the_cleanings(tmp_path):
    """With a management zone map: the acres and bushels of every zone (all readings) add up to the cleaning's."""
    import geopandas as gpd
    from shapely.geometry import box
    df = _flagged()
    A, B = _expected(df)
    lo0, la0 = _lonlat(-20.0, -20.0)
    lo1, la1 = _lonlat(60.0, 200.0)
    lo2, _ = _lonlat(140.0, 0.0)
    zp = str(tmp_path / "zones.geojson")
    gpd.GeoDataFrame({"zone": [1, 2]}, geometry=[box(lo0, la0, lo1, la1), box(lo1, la0, lo2, la1)],
                     crs="EPSG:4326").to_file(zp, driver="GeoJSON")
    P = rp.replay_payload("syn_flagged.shp", kind="clean", g=_gdf(df), zones=zp, zone_column="zone")
    Z = P["zones"]["stats"]["all"]["zones"]
    assert sum(z["acres"] for z in Z) == pytest.approx(A, rel=1e-9)
    assert sum(z["bu"] for z in Z) == pytest.approx(B, rel=1e-9)


# ------------------------------------------------------------------------------------------------ the player (node)
def _player_end(P: dict) -> list:
    """The player's per-combine running totals (engine/replay_player.html, the block that builds C) run in node:
    [area at the end, bushels at the end, area half way, readings shown, the kept readings' own sums of area and
    bushels before the end is matched] of every combine."""
    with open(rp.PLAYER, encoding="utf-8") as fh:
        h = fh.read().replace("\r\n", "\n")
    i = h.index("function decode(s, n) {")
    dec = h[i:h.index("\n}", i) + 2]
    blk = h[h.index("const LAT0 = P.center[1]"):h.index("const MAKES = P.makes;")]
    js = ("const R_EARTH = 6378137;\n" + dec + "\nconst P = " + json.dumps(rp._clean_floats(P)) + ";\n" + blk
          + "\nconst raw = (c) => { let a = 0, b = 0; for (let i = 0; i < c.n; i++) if (!(c.f[i] & 2)) {"
          + " a += c.A[i]; if (c.Yc[i] === c.Yc[i]) b += c.Yc[i] * c.A[i]; } return [a, b]; };"
          + "\nconsole.log(JSON.stringify(C.map((c) => [c.cumA[c.n], c.cumB[c.n], c.cumA[c.n >> 1], c.n, ...raw(c)])));")
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "t.js")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(js)
        r = subprocess.run([NODE, p], capture_output=True, text=True, timeout=60, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.mark.needs_node
@pytest.mark.parametrize("max_bytes", [None, 6_000])
def test_the_players_totals_end_on_the_cleanings(max_bytes):
    """The player counts the distance and yield counted (dc, yf) and its running totals end exactly on each combine's
    area_ac and bu: the full replay, and a thinned one (every k-th reading, the skipped distance added)."""
    df = _flagged()
    kw = {} if max_bytes is None else {"max_bytes": max_bytes}
    P = rp.replay_payload("syn_flagged.shp", kind="clean", g=_gdf(df), **kw)
    if max_bytes is not None:
        assert P["thin"] > 1
    R = _player_end(P)
    for c, (a, b, a_mid, n, a_raw, b_raw) in zip(P["combines"], R):
        assert n == c["n_shown"]
        assert a == pytest.approx(c["area_ac"], rel=1e-12) and b == pytest.approx(c["bu"], rel=1e-12)
        assert 0 < a_mid < a
        if max_bytes is None:                   # every reading: its own strip and yield counted are the cleaning's
            assert a_raw == pytest.approx(c["area_ac"], rel=1e-4) and b_raw == pytest.approx(c["bu"], rel=1e-4)
    A, B = _expected(df)
    assert sum(r[0] for r in R) == pytest.approx(A, rel=1e-9) and sum(r[1] for r in R) == pytest.approx(B, rel=1e-9)
