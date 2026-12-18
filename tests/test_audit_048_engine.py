# -*- coding: utf-8 -*-
"""Engine-level tests of the 0.4.8 audit round (CASC-4, CASC-7, SW-8, T1, T3 to T7), on synthetic data only (every
number is made up). They pin what the SMS 3-sigma engine does, so that a change of a default or a rule fails a test:

  * Optimize Swath Widths (engine/clean/sms_swath.py): each parameter of DEFAULTS decides a case of its own (the dead
    bands, the smallest cut, the whole-foot cut, the removal share, the narrowest width, the column cover, the seams,
    the edge strip, the gap fill, the predecessor rule, the along-track dead band, the sideways move), and the edges:
    readings without a width, a heading or a distance, one reading, an empty order, an unknown parameter;
  * the limits: half up on the exact value, a reading exactly on a limit is kept (moisture and yield);
  * the 25 % rule (sd_drop_pct), max_yield_passes, scale_per_area and swath_params, and the warning of a nearly tied
    25 % decision (CASC-4);
  * chain_blocks (the time order of GreenStar 4 file blocks) and the combine factor with three combines.

Expected values come from tests/independent.py or from the geometry of the case, never from the engine's helpers.

    python -m pytest -q tests/test_audit_048_engine.py
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pyogrio
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.clean import sms3sigma as sms  # noqa: E402
from engine.clean import sms_swath  # noqa: E402
from engine.clean import yield_clean as yc  # noqa: E402
from tests.independent import half_up, sigma_limits  # noqa: E402
from tests.synthetic import make_field  # noqa: E402

FT = sms_swath.FT


# ================================================================================================ swath (T1, SW-8)
def _passes(specs, n=40):
    """Parallel passes heading north, cut one after the other: specs = [(width ft, centre ft east, step ft between
    readings, logged distance ft)]. Returns x, y (m), heading, distance, width and the pass of every reading."""
    xs, ys, ws, ds, ps = [], [], [], [], []
    for k, (w, c, st, d) in enumerate(specs):
        xs.append(np.full(n, c * FT))
        ys.append(np.arange(1, n + 1) * st * FT)
        ws.append(np.full(n, float(w)))
        ds.append(np.full(n, float(d)))
        ps.append(np.full(n, k))
    x, y, w, d, p = (np.concatenate(v) for v in (xs, ys, ws, ds, ps))
    return x, y, np.zeros(x.size), d, w, p


def _swath(case, params=None):
    x, y, h, d, w, p = case
    r = sms_swath.optimize_swath(x, y, h, d, w, np.arange(x.size), params=params)
    return r, p == p.max()


def _widths(case, params=None):
    """The new widths of the last pass (NaN = removed)."""
    r, last = _swath(case, params)
    return r["width_ft_new"][last]


def _beside(overlap_ft, width=40.0):
    """Pass B beside pass A, over A's strip by overlap_ft."""
    return _passes([(width, 0.0, 6.0, 6.0), (width, width - overlap_ft, 6.0, 6.0)])


def test_swath_defaults_are_pinned():
    """The calibrated defaults, as documented in the module (any change of one must be deliberate)."""
    D = sms_swath.DEFAULTS
    assert (D["cell_ft"], D["col_ft"], D["col_cover"], D["dead_band_ft"], D["partial_dead_ft"], D["min_cut_ft"],
            D["round_ft"], D["gap_ft"], D["edge_gap_ft"], D["remove_cov"], D["min_w_ft"], D["along_dead_ft"],
            D["fill_gap"], D["fill_max"], D["fill_lat_ft"], D["fill_dh_deg"], D["exclude_pred"], D["pred_k"],
            D["pred_tol_ft"]) == (0.25, 0.25, 0.6, 2.75, 3.75, 3.0, 1.0, 2.75, 2.0, 0.95, 0.5, 2.75, True, 2.0, 2.0,
                                  20.0, True, 8, 6.0)


def test_an_overlap_inside_the_dead_band_is_not_cut():
    """dead_band_ft 2.75: 2 ft over the older strip keep the full width; with a 1 ft dead band the cut is the 3 ft
    smallest cut."""
    assert np.allclose(_widths(_beside(2.0)), 40.0)
    assert np.allclose(_widths(_beside(2.0), {"dead_band_ft": 1.0}), 37.0)


def test_an_overlap_beyond_the_dead_band_is_cut_in_whole_feet():
    """3.25 ft over: cut 3 ft (whole feet from the edge: round_ft 1); continuous (round_ft 0) 3.25 ft; a 4 ft dead
    band would not cut it. 3.5 ft over: 4 ft."""
    case = _beside(3.25)
    assert np.allclose(_widths(case), 37.0)
    assert np.allclose(_widths(case, {"round_ft": 0.0}), 36.75)
    assert np.allclose(_widths(case, {"dead_band_ft": 4.0}), 40.0)
    assert np.allclose(_widths(_beside(3.5)), 36.0)


def test_the_smallest_cut_is_three_feet():
    """min_cut_ft 3: with a 1 ft dead band a 2 ft overlap is cut by 3 ft, not 2."""
    assert np.allclose(_widths(_beside(2.0), {"dead_band_ft": 1.0}), 37.0)
    assert np.allclose(_widths(_beside(2.0), {"dead_band_ft": 1.0, "min_cut_ft": 1.0}), 38.0)


def test_a_reading_covered_below_the_removal_share_is_narrowed_not_removed():
    """remove_cov 0.95: a reading 85 % over older ground is narrowed to its 6 ft of new ground; at 0.80 it would be
    removed."""
    case = _beside(34.0)
    r, last = _swath(case)
    assert not r["removed"][last].any() and np.allclose(r["width_ft_new"][last], 6.0)
    assert np.allclose(r["covered_frac"][last], 0.85, atol=0.01)
    assert _swath(case, {"remove_cov": 0.80})[0]["removed"][last].all()


def test_a_narrow_kept_strip_is_kept_down_to_half_a_foot():
    """min_w_ft 0.5: 6.5 ft readings 4 ft over the older ones keep a 2.5 ft strip (scaled 6.5 / 2.5); with a 3 ft
    minimum they would be removed."""
    case = _passes([(6.5, 0.0, 6.0, 6.0), (6.5, 2.5, 6.0, 6.0)])
    r, last = _swath(case)
    assert not r["removed"][last].any() and np.allclose(r["width_ft_new"][last], 2.5)
    assert np.allclose(r["scale"][last], 6.5 / 2.5)
    assert _swath(case, {"min_w_ft": 3.0})[0]["removed"][last].all()


def test_a_column_is_covered_above_sixty_percent_of_its_length():
    """col_cover 0.6: older readings 6 ft long every 11 ft (the gap fill off) cover 6 / 11 of the length of an 11 ft
    reading beside them: no cut; a 0.4 share would cut it."""
    case = _passes([(40.0, 0.0, 11.0, 6.0), (40.0, 34.0, 11.0, 11.0)])
    assert np.allclose(_widths(case, {"fill_gap": False}), 40.0)
    assert np.allclose(_widths(case, {"fill_gap": False, "col_cover": 0.4}), 34.0)


def test_the_gap_fill_burns_the_ground_between_readings():
    """fill_gap: readings 6 ft long every 11 ft also burn the 5 ft back to their predecessor, so the pass beside is
    cut by the 6 ft overlap; without the fill 6 / 11 of each column is covered and nothing is cut."""
    case = _passes([(40.0, 0.0, 11.0, 6.0), (40.0, 34.0, 11.0, 11.0)])
    w = _widths(case)
    assert w[0] == 40.0 and np.allclose(w[1:], 34.0)          # the first reading beside A's first has no fill under it
    assert np.allclose(_widths(case, {"fill_gap": False}), 40.0)


def test_a_seam_between_two_older_strips_is_closed():
    """gap_ft 2.75: older strips over the reading's first 2 ft and over 4 to 7 ft from its edge, a 2 ft seam between:
    the run is 7 ft and the reading is cut by 7 ft; with no seam closing only the first 2 ft count (no cut)."""
    case = _passes([(40.0, -38.0, 6.0, 6.0), (3.0, -14.5, 6.0, 6.0), (40.0, 0.0, 6.0, 6.0)])
    assert np.allclose(_widths(case), 33.0)
    assert np.allclose(_widths(case, {"gap_ft": 0.0}), 40.0)


def test_an_edge_strip_up_to_two_feet_is_closed():
    """edge_gap_ft 2: an older strip from 1.5 ft to 10 ft inside the reading's edge: the 1.5 ft edge strip counts
    as covered and the reading is cut by 10 ft; without it nothing is cut."""
    case = _passes([(8.5, -14.25, 6.0, 6.0), (40.0, 0.0, 6.0, 6.0)])
    assert np.allclose(_widths(case), 30.0)
    assert np.allclose(_widths(case, {"edge_gap_ft": 0.0}), 40.0)


def test_the_predecessor_never_narrows_a_reading():
    """exclude_pred (R3): readings 8 ft wide, each 5 ft beside the previous one at the same place: only the
    predecessor covers 3 ft of each, so nothing is cut; counted, every reading after the first loses 3 ft."""
    n = 10
    x, y = np.arange(n) * 5.0 * FT, np.full(n, 6.0 * FT)
    args = (x, y, np.zeros(n), np.full(n, 6.0), np.full(n, 8.0), np.arange(n))
    r = sms_swath.optimize_swath(*args)
    assert np.allclose(r["width_ft_new"], 8.0) and r["stats"]["n_with_predecessor"] == n - 1
    r2 = sms_swath.optimize_swath(*args, params={"exclude_pred": False})
    assert r2["width_ft_new"][0] == 8.0 and np.allclose(r2["width_ft_new"][1:], 5.0)


def test_the_along_track_overlap_with_the_predecessor_has_its_own_dead_band():
    """along_dead_ft 2.75: readings 8 ft long every 6 ft overlap their predecessor by 2 ft: kept as logged; 9 ft long
    (3 ft) are shortened to 6 ft, the yield scaled 9 / 6, the point not moved."""
    case8 = _passes([(30.0, 0.0, 6.0, 8.0)])
    r8, _ = _swath(case8)
    assert np.allclose(r8["dist_ft_new"], 8.0) and r8["stats"]["n_dist_cut"] == 0
    case9 = _passes([(30.0, 0.0, 6.0, 9.0)])
    r9, _ = _swath(case9)
    assert r9["dist_ft_new"][0] == 9.0 and np.allclose(r9["dist_ft_new"][1:], 6.0)
    assert np.allclose(r9["scale"][1:], 9.0 / 6.0) and np.allclose(r9["dx_m"], 0) and np.allclose(r9["dy_m"], 0)
    r0, _ = _swath(case8, {"along_dead_ft": 0.0})
    assert np.allclose(r0["dist_ft_new"][1:], 6.0)


def test_a_narrowed_reading_moves_to_the_centre_of_its_kept_strip():
    """R9: cut 4 ft on its left (west, heading north), the point moves 2 ft to the right (east): +2 ft shift."""
    r, last = _swath(_beside(3.5))
    assert np.allclose(r["shift_ft"][last], 2.0) and np.allclose(r["dx_m"][last], 2.0 * FT)
    assert np.allclose(r["dy_m"][last], 0.0)


def test_swath_edge_cases():
    """SW-8: readings without a width (0 or missing), a heading or a position are not processed (inactive: NaN new
    width, not removed, scale 1); a zero-distance reading is still a rectangle of one cell; one reading or an empty
    order changes nothing; an unknown parameter is refused."""
    x = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0]) * FT
    y = np.array([6.0, 12.0, 18.0, 24.0, 30.0, 36.0]) * FT
    h = np.array([0.0, 0.0, np.nan, 0.0, 0.0, 0.0])
    d = np.array([6.0, 6.0, 6.0, 6.0, 0.0, 6.0])
    w = np.array([30.0, 0.0, 30.0, np.nan, 30.0, 30.0])
    x[5] = np.nan
    r = sms_swath.optimize_swath(x, y, h, d, w, np.arange(6))
    assert r["stats"]["n_active"] == 2 and not r["removed"].any()
    assert np.isnan(r["width_ft_new"][[1, 2, 3, 5]]).all() and np.allclose(r["scale"], 1.0)
    assert r["width_ft_new"][0] == 30.0 and r["width_ft_new"][4] == 30.0 and r["covered_frac"][4] == 0.0
    one = sms_swath.optimize_swath(x[:1], y[:1], h[:1], d[:1], w[:1], np.arange(1))
    assert one["width_ft_new"][0] == 30.0 and one["stats"]["n_removed"] == 0 and one["stats"]["n_narrowed"] == 0
    none = sms_swath.optimize_swath(x, y, h, d, w, np.zeros(0, np.int64))
    assert none["stats"]["n_active"] == 0 and not none["removed"].any()
    with pytest.raises(KeyError, match="unknown parameter"):
        sms_swath.optimize_swath(x, y, h, d, w, np.arange(6), params={"dead_band": 2.0})


def test_full_overlap_is_removed_and_the_grain_of_the_kept_readings_is_kept():
    """A second pass right on the first is removed (every column covered); a narrowed pass keeps W x D x scale."""
    r, last = _swath(_passes([(30.0, 0.0, 6.0, 6.0), (30.0, 0.0, 6.0, 6.0)]))
    assert r["removed"][last].all() and r["stats"]["n_removed"] == 40
    r2, last2 = _swath(_beside(10.0, 30.0))
    k = last2 & ~r2["removed"]
    assert np.allclose(r2["width_ft_new"][k] * r2["dist_ft_new"][k] * r2["scale"][k], 30.0 * 6.0)


# ================================================================================================ limits (T3, T7)
def test_half_up_is_on_the_exact_value():
    """Limits are rounded half up as typed in SMS: 0.125 -> 0.13 and 2.5 -> 3 (not to the even digit)."""
    assert sms.round_half_up(0.125, 2) == 0.13 == half_up(0.125, 2)
    assert sms.round_half_up(2.5, 0) == 3.0 == half_up(2.5, 0)
    assert sms.round_half_up(-0.125, 2) == -0.12 == half_up(-0.125, 2)      # a tie goes up (not checked against SMS)
    rng = np.random.default_rng(1)
    for v in rng.normal(50, 30, 2_000):
        assert sms.round_half_up(float(v), 2) == half_up(float(v), 2), v
    assert sms.round_half_up(1.23456, None) == 1.23456


def test_limits_are_mean_plus_minus_k_population_sds_on_small_groups():
    """T7: mean +/- k SD with the population SD (ddof 0), against tests/independent.py, on groups small enough that
    the sample SD (ddof 1) would give other limits."""
    rng = np.random.default_rng(7)
    for n in (5, 8, 12, 30):
        for k in (3.0, 2.0):
            v = np.round(rng.normal(50, 10, n), 2)
            lim, why = sms.sigma_limits_why(v, k, 0.0, 2)
            mu, sd, lo, hi = sigma_limits(v, k, 0.0, 2)
            assert why is None and lim[0] == n
            assert lim[1] == pytest.approx(mu, abs=1e-12) and lim[2] == pytest.approx(sd, abs=1e-12)
            assert (lim[3], lim[4]) == (lo, hi), (n, k)
            assert hi != half_up(mu + k * float(np.std(v, ddof=1)), 2)      # the sample SD would differ


def _field_with(tmp_path, name, **cols):
    """make_field's export with some columns replaced (every value made up)."""
    F = make_field(str(tmp_path / "base"))
    df = pyogrio.read_dataframe(F["shp"])
    for k, v in cols.items():
        df[k] = v
    out = str(tmp_path / f"{name}.shp")
    df.to_file(out, engine="pyogrio")
    return out, df


def _clean(shp, sset):
    S = yc.merge_settings({"method": "sms3sigma", "machines": {"harmonise": False}, "sms3sigma": dict(sset)})
    C, _ = yc.resolve_columns(list(pyogrio.read_info(shp)["fields"]), S)
    _g0, g, _gx, _gy, R, _diag = yc.clean(shp, S, C, log=lambda m: None)
    return R, g


def _on_limit(base, centre, k=3.0):
    """Two readings centre -/+ t added to base (2-decimal values) with t chosen so that the upper limit, mean + k SD
    rounded half up, is exactly centre + t (tests/independent.py, not the engine)."""
    for i in range(1, 20_000):
        t = i / 100
        v = np.r_[base, round(centre - t, 2), round(centre + t, 2)]
        mu, sd, lo, hi = sigma_limits(v, k, 0.0, 2)
        if hi == round(centre + t, 2):
            return v, hi, lo
    raise AssertionError("no t found")


def test_a_yield_reading_exactly_on_the_upper_limit_is_kept(tmp_path):
    """T3 / CASC-5: limits are inclusive. The yield pass keeps the reading whose dry yield equals the typed upper
    limit and removes the spikes above it."""
    F = make_field(str(tmp_path / "f"))
    n = F["n"]
    rng = np.random.default_rng(12)
    base = np.round(60 + rng.normal(0, 5, n - 2), 2)
    base[:15] = 150.0                                          # spikes the pass removes
    v, hi, lo = _on_limit(base, 60.0)
    shp, _df = _field_with(tmp_path, "ylim", Yld_Vol_Dr=v)
    R, _g = _clean(shp, {"clip": False, "swath": False, "speed": False, "moisture": False, "max_yield_passes": 1})
    s5 = next(s for s in R["sms3sigma"]["steps"] if s["step"] == "S5a")
    assert s5["n_before"] == n and s5["hi"] == hi and s5["lo"] == lo
    on = v == hi
    assert on.sum() >= 1 and ((v > hi).sum() == 15)            # the spikes are above, the planted one on the limit
    out = int(((v < lo) | (v > hi)).sum())
    assert s5["removed"] == out and s5["n_after"] == n - out    # the reading on the limit stays


def test_a_moisture_reading_exactly_on_the_upper_limit_is_kept(tmp_path):
    F = make_field(str(tmp_path / "f"))
    n = F["n"]
    rng = np.random.default_rng(13)
    base = np.round(14 + rng.normal(0, 0.4, n - 2), 2)
    base[:12] = 27.0
    v, hi, lo = _on_limit(base, 14.0)
    y = np.round(60 + rng.normal(0, 5, n), 2)                 # no reading below the import minimum: S0 keeps all
    shp, _df = _field_with(tmp_path, "mlim", Moisture__=v, Yld_Vol_Dr=y)
    R, _g = _clean(shp, {"clip": False, "swath": False, "speed": False, "yield": False})
    s3 = next(s for s in R["sms3sigma"]["steps"] if s["step"] == "S3")
    assert s3["attribute"] == "moisture" and s3["n_before"] == n and s3["hi"] == hi and s3["lo"] == lo
    out = int(((v < lo) | (v > hi)).sum())
    assert (v == hi).sum() >= 1 and (v > hi).sum() == 12 and s3["removed"] == out and s3["n_after"] == len(v) - out


# ======================================================================================== the 25 % rule (T4, CASC-4)
def _tails(tmp_path, seed=21):
    """A field whose dry yield has gross spikes over a normal body: the first yield pass cuts the SD a lot."""
    F = make_field(str(tmp_path / "f"))
    n = F["n"]
    rng = np.random.default_rng(seed)
    y = np.round(60 + rng.normal(0, 5, n), 2)
    y[:30] = 400.0                                             # pass 1 removes these (SD drop about 70 %)
    y[30:70] = 130.0                                           # pass 2 these (about 35 %), pass 3 drops 1 to 2 %
    return _field_with(tmp_path, "tails", Yld_Vol_Dr=y)[0]


def _yield_steps(R):
    return [s for s in R["sms3sigma"]["steps"] if s["attribute"] == "dry yield" and s["lo"] is not None]


def test_the_25_percent_rule_decides_another_yield_pass(tmp_path):
    """sd_drop_pct 25: another yield pass runs only when the previous one cut the SD by more than it, on the exact
    SDs; the threshold moved just below or above a pass's own drop moves the decision."""
    assert sms.DEFAULTS["sd_drop_pct"] == 25.0 and sms.DEFAULTS["max_yield_passes"] == 5 and sms.DEFAULTS["k_sd"] == 3.0
    shp = _tails(tmp_path)
    base = {"clip": False, "swath": False, "speed": False, "moisture": False}
    R, _ = _clean(shp, base)
    st = _yield_steps(R)
    assert len(st) >= 2 and st[0]["sd_drop_pct"] > 25.0 and st[0]["next_pass"] is True
    for a, b in zip(st, st[1:]):
        assert a["sd_drop_pct"] > 25.0 and a["next_pass"] and b["n_before"] == a["n_after"]
    assert st[-1]["next_pass"] is False and (st[-1]["sd_drop_pct"] <= 25.0 or st[-1]["removed"] == 0)
    assert R["sms3sigma"]["yield_passes"]["field"] == len(st)
    d1 = st[0]["sd_drop_pct"]
    above, _ = _clean(shp, base | {"sd_drop_pct": d1 + 0.5})
    assert len(_yield_steps(above)) == 1
    below, _ = _clean(shp, base | {"sd_drop_pct": d1 - 0.5})
    assert len(_yield_steps(below)) >= 2
    on, _ = _clean(shp, base | {"sd_drop_pct": d1})              # a drop equal to the threshold is not "more than"
    assert len(_yield_steps(on)) == 1 and _yield_steps(on)[0]["next_pass"] is False


def test_max_yield_passes_stops_the_passes(tmp_path):
    shp = _tails(tmp_path)
    base = {"clip": False, "swath": False, "speed": False, "moisture": False}
    full = len(_yield_steps(_clean(shp, base)[0]))
    assert full >= 2
    for m in (1, 2):
        R, _ = _clean(shp, base | {"max_yield_passes": m})
        st = _yield_steps(R)
        assert len(st) == min(m, full) and st[-1]["next_pass"] is False
        assert [s["step"] for s in st] == ["S5a", "S5b"][:len(st)]
    with pytest.raises(ValueError, match="max_yield_passes"):
        _clean(shp, base | {"max_yield_passes": 0})


def test_a_nearly_tied_25_percent_decision_is_warned_about(tmp_path):
    """CASC-4: a pass whose SD drop is within 1 point of the threshold is warned about (the decision stays the rule's,
    on the SDs as shown, limit_basis shown); a clear decision is not; the last allowed pass is not (no decision is
    left)."""
    shp = _tails(tmp_path)
    base = {"clip": False, "swath": False, "speed": False, "moisture": False}
    R, _ = _clean(shp, base)
    assert not any("nearly a tie" in w for w in R["warnings"])
    d1 = _yield_steps(R)[0]["sd_drop_pct"]
    for thr, side in ((d1 - 0.3, "another yield pass runs"), (d1 + 0.3, "no other yield pass runs")):
        Rt, _ = _clean(shp, base | {"sd_drop_pct": thr})
        w = [x for x in Rt["warnings"] if "nearly a tie" in x]
        assert len(w) == 1 and "S5a (dry yield), group field" in w[0] and side in w[0], w
        assert f"{d1:.2f} %" in w[0] and ", as shown)" in w[0] and "on the exact SDs the drop is" in w[0]
        assert "check the number of yield passes" in w[0]
    Rm, _ = _clean(shp, base | {"sd_drop_pct": d1 - 0.3, "max_yield_passes": 1})
    assert not any("nearly a tie" in w for w in Rm["warnings"])


def test_near_tie_warning_text():
    assert sms.NEAR_TIE_PCT == 1.0
    assert sms.near_tie_warning("S5a", "A", 20.0, 15.2, 24.0, 25.0, False) is None       # 1.00 away: no tie
    w = sms.near_tie_warning("S5a", "A", 20.0, 15.0, 25.0, 25.0, False)                  # exactly on: not above
    assert w and "no other yield pass runs" in w and "25.00 %" in w
    w2 = sms.near_tie_warning("S5b", "B", 20.004, 14.996, 100 * (1 - 14.996 / 20.004), 25.0, True)
    assert "another yield pass runs" in w2 and "which decides the other way" in w2       # shown: 20.00 -> 15.00
    assert "on the SDs as shown the drop is 25.00 %" in w2
    w3 = sms.near_tie_warning("S5b", "B", 10.004, 7.496, sms.drop_pct(10.004, 7.496, "shown"), 25.0, True,
                              basis="shown")                                             # 10.00 -> 7.496: 25.04 %
    assert "10.00 -> 7.496, as shown" in w3 and "on the exact SDs the drop is 25.07 %)" in w3
    assert sms.near_tie_warning("S5a", "A", 20.0, float("nan"), None, 25.0, False) is None


def test_scale_per_area_scales_the_narrowed_readings(tmp_path):
    """scale_per_area: the dry yield of a narrowed reading is scaled by its old / new area before the yield passes;
    off, the yield passes see the logged values (the same readings narrowed)."""
    F = make_field(str(tmp_path / "f"))
    df = pyogrio.read_dataframe(F["shp"])
    lat0 = 51.80
    df = df.set_geometry(df.geometry.map(lambda p: type(p)(p.x, lat0 + (p.y - lat0) * 7.5 / 9.0)))   # passes 7.5 m
    shp = str(tmp_path / "close.shp")
    df.to_file(shp, engine="pyogrio")
    base = {"clip": False, "speed": False, "moisture": False, "max_yield_passes": 1}
    on, _ = _clean(shp, base)
    off, _ = _clean(shp, base | {"scale_per_area": False})
    sw_on, sw_off = on["sms3sigma"]["swath"], off["sms3sigma"]["swath"]
    assert sw_on["n_narrowed"] > 1000 and sw_on["n_narrowed"] == sw_off["n_narrowed"]
    m_on = next(s for s in on["sms3sigma"]["steps"] if s["step"] == "S5a")["mean"]
    m_off = next(s for s in off["sms3sigma"]["steps"] if s["step"] == "S5a")["mean"]
    y = df["Yld_Vol_Dr"].to_numpy(float)
    assert m_on > m_off * 1.05 and m_off == pytest.approx(float(y[y >= 5].mean()), rel=1e-9)


def test_swath_params_reach_the_swath_step_and_are_checked(tmp_path):
    F = make_field(str(tmp_path / "f"))
    df = pyogrio.read_dataframe(F["shp"])
    lat0 = 51.80
    df = df.set_geometry(df.geometry.map(lambda p: type(p)(p.x, lat0 + (p.y - lat0) * 7.5 / 9.0)))
    shp = str(tmp_path / "close.shp")
    df.to_file(shp, engine="pyogrio")
    base = {"clip": False, "speed": False, "moisture": False, "yield": False}
    R0, _ = _clean(shp, base)
    R1, _ = _clean(shp, base | {"swath_params": {"dead_band_ft": 30.0}})
    assert R0["sms3sigma"]["swath"]["n_narrowed"] > 1000 and R1["sms3sigma"]["swath"]["n_narrowed"] == 0
    with pytest.raises(ValueError, match="unknown parameter"):
        _clean(shp, base | {"swath_params": {"dead_band": 3.0}})
    with pytest.raises(ValueError, match="swath_params"):
        _clean(shp, base | {"swath_params": [1, 2]})


# ================================================================================================ chain_blocks (T5)
def test_chain_blocks_rebuilds_the_time_order_of_file_blocks():
    """T5: six file blocks along one harvest path, given out of order (as SMS lists GreenStar 4 files by name): each
    starts 1.5 m from where the one before ended; chain_blocks gives back the path order."""
    rng = np.random.default_rng(4)
    true = []
    x = 0.0
    for k in range(6):                                          # back and forth passes, a block per 100 m
        a = np.array([x, 30.0 * (k % 2)])
        b = np.array([x + 100.0, 30.0 * (k % 2) + 5.0])
        true.append((a, b))
        x += 101.5
    perm = rng.permutation(6)
    first = np.array([true[i][0] for i in perm])
    last = np.array([true[i][1] for i in perm])
    got = sms.chain_blocks(first, last)
    assert [int(perm[i]) for i in got] == list(range(6))
    assert sms.chain_blocks(first[:1], last[:1]) == [0] and sms.chain_blocks(first[:0], last[:0]) == []


def test_chain_blocks_splices_a_closed_loop_into_the_path():
    """Three blocks whose ends close a loop (the cheapest assignment is a sub-tour) and two others: every block is
    in the result exactly once."""
    first = np.array([[0, 0], [10, 0], [10, 10], [100, 100], [200, 200]], float)
    last = np.array([[10, 0.5], [10, 9.5], [0.5, 0], [200, 199], [300, 300]], float)
    got = sms.chain_blocks(first, last)
    assert sorted(got) == [0, 1, 2, 3, 4]
    assert got.index(3) + 1 == got.index(4)                     # 3 ends where 4 starts


def test_chain_order_moves_only_the_blocks_of_the_chained_segments():
    seg = np.array(["d1"] * 6 + ["d2"] * 3)
    pn = np.array([1, 2, 1, 2, 1, 2, 1, 2, 3], float)          # d1: three blocks (the pass number restarts)
    x = np.array([200, 210, 0, 10, 100, 110, 0, 1, 2], float)  # block 2 then 3 then 1 in space
    y = np.zeros(9)
    order, nb, nm = sms.chain_order(seg, pn, x, y)
    assert nb == 4 and nm == 3
    assert order.tolist() == [2, 3, 4, 5, 0, 1, 6, 7, 8]
    order2, nb2, _ = sms.chain_order(seg, pn, x, y, chain_mask=np.r_[np.zeros(6, bool), np.ones(3, bool)])
    assert order2.tolist() == list(range(9)) and nb2 == 1


# ================================================================================================ three combines (T6)
def test_the_combine_network_solves_three_combines():
    """T6: the weighted least squares of three combines: B reads 5 % high and C 4 % low against the reference A; the
    pairs A-B, B-C and A-C all observed (consistent), then C linked through B only."""
    from engine.clean import machines as mc
    rng = np.random.default_rng(3)
    lb, lc = np.log(1 / 1.05), np.log(1 / 0.96)                # u_m = log(y_ref / y_m)
    d = {("A", "B"): np.log(1.0 / 1.05), ("B", "C"): np.log(1.05 / 0.96), ("A", "C"): np.log(1.0 / 0.96)}
    draws = {p: v + rng.normal(0, 0.002, 400) for p, v in d.items()}
    u, U, share = mc.network_solve(["A", "B", "C"], "A", d, draws)
    assert u["B"] == pytest.approx(lb, abs=1e-12) and u["C"] == pytest.approx(lc, abs=1e-12)
    assert set(U) == {"B", "C"} and len(U["B"]) == 400
    assert all(abs(sum(s.values()) - 1.0) < 1e-9 for s in share.values())
    chain = {("A", "B"): d[("A", "B")], ("B", "C"): d[("B", "C")]}
    u2, _U2, share2 = mc.network_solve(["A", "B", "C"], "A", chain, {p: draws[p] for p in chain})
    assert u2["C"] == pytest.approx(lc, abs=1e-12) and set(share2["C"]) == {"A|B", "B|C"}
    # a combine linked to nothing is left out
    u3, _, _ = mc.network_solve(["A", "B", "C", "D"], "A", chain, {p: draws[p] for p in chain})
    assert set(u3) == {"B", "C"}


def test_the_combine_factor_with_three_combines_in_one_field(tmp_path):
    """T6 end to end: make_two_combines with every second pass of COMBINE-B given to a third combine that reads 4 %
    low: the factors applied are 1 for the reference, 1 / 1.05 for B and 1 / 0.96 for C (within 1 %)."""
    import geopandas as gpd
    from engine import run as er
    from tests.synthetic import make_two_combines
    F = make_two_combines(str(tmp_path / "two"), bias_b=1.05)
    g = gpd.read_file(F["shp"])
    df = F["df"]
    to_c = (df["Pass"] % 4 == 3).to_numpy()
    g.loc[to_c, "Machine"] = "COMBINE-C"
    g.loc[to_c, "Dataset"] = "26/09/14-13:09:00"
    for c in ("Yld_Vol_We", "Yld_Vol_Dr", "Yld_Mass_W", "Yld_Mass_D"):
        g.loc[to_c, c] = g.loc[to_c, c].astype(float) * (0.96 / 1.05)
    shp = str(tmp_path / "three.shp")
    g.to_file(shp, engine="pyogrio")
    S = {"method": "sms3sigma", "tag": "three", "moisture": {"standard_pct": F["truth"]["std_moist"]},
         "machines": {"harmonise": True, "method": "auto"}}
    R = er.clean(shp, str(tmp_path / "out"), S, log=lambda m: None)
    fa = R["machines"]["factor_applied"]
    assert set(fa) == {"COMBINE-A", "COMBINE-B", "COMBINE-C"} and fa["COMBINE-A"] == 1.0
    assert fa["COMBINE-B"] == pytest.approx(1 / 1.05, rel=0.01) and fa["COMBINE-C"] == pytest.approx(1 / 0.96, rel=0.01)


# ================================================================================================ long .jdl path (T8)
@pytest.mark.skipif(os.name != "nt", reason="Windows' path limit")
def test_a_jdl_beyond_the_windows_path_limit_is_said(tmp_path):
    """T8: a .jdl whose path is longer than the 259 characters Windows opens stops with the length and what to do,
    not a bare 'No such file'; a file really missing keeps the plain error. Where long paths are switched on, the
    file simply opens (a log of junk bytes has no definition frame: None)."""
    from engine.formats import jd_jdl as J
    from engine.formats.detect import _long
    deep = os.path.join(str(tmp_path), *(["a_folder_name_of_forty_characters_long_x"] * 6))
    os.makedirs(_long(deep), exist_ok=True)
    path = os.path.join(deep, "00000000-0000-0000-0000-000000000001.jdl")
    assert len(os.path.abspath(path)) > 259
    with open(_long(path), "wb") as fh:
        fh.write(b"not a log")
    for read in (J.read_meta, J._read_frames):                # the definitions, then the whole log
        try:
            got = read(path)                                   # long paths on: read
            assert got is None if read is J.read_meta else got[0] == []
        except FileNotFoundError as e:
            msg = str(e)
            assert f"its path is {len(os.path.abspath(path))} characters long, more than the 259 Windows opens" in msg
            assert "Move the card" in msg and "shorter path" in msg
    with pytest.raises(FileNotFoundError) as ei:
        J.read_meta(os.path.join(deep, "missing.jdl"))
    assert "characters long" not in str(ei.value)
