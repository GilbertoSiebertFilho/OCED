# -*- coding: utf-8 -*-
"""Optimize Swath Widths (engine/clean/sms_swath.py) and the scaling of its caller (engine/clean/sms3sigma.py): the
rules changed in the round of measured swath fixes, on synthetic readings only (every number is made up).

    python -m pytest -q tests/test_swath_rules_b.py
"""
from __future__ import annotations

import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.clean import sms_swath  # noqa: E402

FT = sms_swath.FT


def _pass_north(n, step_ft, dist_ft, width_ft=30.0, x_ft=0.0):
    """One pass heading north: n readings step_ft apart, each dist_ft long."""
    y = np.arange(1, n + 1) * step_ft * FT
    return (np.full(n, x_ft * FT), y, np.zeros(n), np.full(n, float(dist_ft)), np.full(n, float(width_ft)))


# ------------------------------------------------------------------------------------- R4: the along-track step
def test_along_track_overlaps_under_the_step_are_kept_and_over_it_cut():
    """along_dead_ft 2.75 (R4): readings 6 ft apart, 8.6 ft long (2.6 ft over the predecessor) keep their length;
    8.9 ft long (2.9 ft over it) are shortened by the overlap to 6 ft, and their per-area values scaled 8.9 / 6."""
    x, y, h, d, w = _pass_north(30, 6.0, 8.6)
    r = sms_swath.optimize_swath(x, y, h, d, w, np.arange(x.size))
    assert np.allclose(r["dist_ft_new"], 8.6) and r["stats"]["n_dist_cut"] == 0
    x, y, h, d, w = _pass_north(30, 6.0, 8.9)
    r = sms_swath.optimize_swath(x, y, h, d, w, np.arange(x.size))
    assert r["dist_ft_new"][0] == 8.9 and np.allclose(r["dist_ft_new"][1:], 6.0)
    assert np.allclose(r["scale"][1:], 8.9 / 6.0)


def test_the_along_track_step_is_a_setting():
    """The same 2.6 ft overlap is cut with along_dead_ft 2.5 (the step of 0.4.8)."""
    x, y, h, d, w = _pass_north(30, 6.0, 8.6)
    r = sms_swath.optimize_swath(x, y, h, d, w, np.arange(x.size), params={"along_dead_ft": 2.5})
    assert np.allclose(r["dist_ft_new"][1:], 6.0)


# ------------------------------------------------------------------------------- R7: sections off
def test_a_reading_with_sections_off_is_narrowed_from_the_partial_band_up():
    """A 30 ft reading of a 40 ft header (sections off) beside an older full-width pass: a 3.5 ft overlap is kept
    (under the 3.75 ft partial band), a 4 ft overlap is cut by 4 ft; full-width readings are cut from 2.75 ft."""
    def case(width, overlap):
        a = _pass_north(30, 6.0, 6.0, width_ft=40.0, x_ft=0.0)
        b = _pass_north(30, 6.0, 6.0, width_ft=width, x_ft=40.0 / 2 + width / 2 - overlap)
        x, y, h, d, w = (np.concatenate(v) for v in zip(a, b))
        r = sms_swath.optimize_swath(x, y, h, d, w, np.arange(x.size))
        return r["width_ft_new"][32:60]
    assert np.allclose(case(30.0, 3.5), 30.0)
    assert np.allclose(case(30.0, 4.0), 26.0)
    assert np.allclose(case(40.0, 3.0), 37.0)


# ------------------------------------------------------------------------------- R7: a robust full header
def test_the_header_is_the_width_a_combine_logs_not_one_wrong_wide_reading():
    """header_width: one or a few wrong wide readings (under 1 % of the combine's readings) do not set the header;
    a width that 1 % reach does. Small sets (under 100 readings) keep the widest width."""
    w = np.r_[np.full(500, 40.0), np.full(300, 30.0), [80.0, 65.0]]
    assert sms_swath.header_width(w) == 40.0
    assert sms_swath.header_width(np.r_[w, np.full(10, 45.0)]) == 45.0        # 10 of 812: 1 % reach 45 ft
    assert sms_swath.header_width(np.r_[w, np.full(8, 45.0)]) == 40.0         # 8 of 810: under 1 %
    assert sms_swath.header_width(np.r_[np.full(50, 40.0), [80.0]]) == 80.0   # 51 readings: the widest
    assert sms_swath.header_width(np.r_[np.full(500, 39.8), np.full(500, 40.0), [80.0]]) == 40.0
    assert np.isnan(sms_swath.header_width(np.array([])))


def test_one_wrong_wide_reading_does_not_stop_the_cuts_of_its_combine():
    """Two full-width passes 3.25 ft over each other: the second is cut by 3 ft. One reading of the combine logged
    80 ft wide far away (1 of 121 readings) no longer makes the header 80 ft, which made every reading one with
    sections off (3.75 ft dead band: no cut)."""
    a = _pass_north(60, 6.0, 6.0, width_ft=40.0, x_ft=0.0)
    b = _pass_north(60, 6.0, 6.0, width_ft=40.0, x_ft=40.0 - 3.25)
    x, y, h, d, w = (np.concatenate(v) for v in zip(a, b))
    x, y = np.r_[x, 5000.0 * FT], np.r_[y, 5000.0 * FT]
    h, d, w = np.r_[h, 0.0], np.r_[d, 6.0], np.r_[w, 80.0]
    lab = np.array(["A"] * x.size, dtype=object)
    assert np.allclose(sms_swath.full_headers(w, np.ones(x.size, bool), lab), 40.0)
    r = sms_swath.optimize_swath(x, y, h, d, w, np.arange(x.size), labels=lab)
    assert np.allclose(r["width_ft_new"][62:120], 37.0)
    assert np.allclose(r["width_ft_new"][120], 80.0)                          # the wide reading itself is kept


# ------------------------------------------------------------------------------- scaling with no usable Distance
def test_a_narrowed_reading_with_no_distance_scales_by_its_width(tmp_path):
    """A narrowed reading whose Distance is 0 or missing has no area to scale by: its per-area values scale by the
    width alone (W / W'), as the swath module does; with a Distance they scale by the area, (W x D) / (W' x D')."""
    import pyogrio
    from engine.clean import yield_clean as yc
    from tests.synthetic import make_field
    F = make_field(str(tmp_path / "f"))
    df = pyogrio.read_dataframe(F["shp"])
    lat0 = 51.80
    df = df.set_geometry(df.geometry.map(lambda p: type(p)(p.x, lat0 + (p.y - lat0) * 7.5 / 9.0)))   # passes 7.5 m
    zero = np.arange(len(df)) % 40 == 7
    nan = np.arange(len(df)) % 40 == 23
    df.loc[zero, "Distance_f"] = 0.0
    df.loc[nan, "Distance_f"] = np.nan
    shp = str(tmp_path / "close.shp")
    df.to_file(shp, engine="pyogrio")
    S = yc.merge_settings({"method": "sms3sigma", "machines": {"harmonise": False},
                           "sms3sigma": {"clip": False, "speed": False, "moisture": False, "yield": False}})
    C, _ = yc.resolve_columns(list(pyogrio.read_info(shp)["fields"]), S)
    _g0, g, _gx, _gy, _R, _diag = yc.clean(shp, S, C, log=lambda m: None)
    row = {v: i for i, v in enumerate(df["Obj__Id"].to_numpy())}
    j = np.array([row[v] for v in g["Obj__Id"].to_numpy()])            # the file row of every reading of g
    w0, d0 = df["Swth_Wdth_"].to_numpy(float)[j], df["Distance_f"].to_numpy(float)[j]
    wn, dn = g["Wdth_Opt"].to_numpy(float), g["Dist_Opt"].to_numpy(float)
    scl = g["Swath_Scl"].to_numpy(float)
    nar = np.isfinite(wn) & (wn < w0 - 0.4)
    for m in (zero[j], nan[j]):
        k = nar & m
        assert k.sum() >= 5
        assert np.allclose(scl[k], w0[k] / wn[k])
    k = nar & ~zero[j] & ~nan[j]
    assert k.sum() >= 100 and np.allclose(scl[k], (w0 * d0)[k] / (wn * dn)[k])
