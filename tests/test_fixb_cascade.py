# -*- coding: utf-8 -*-
"""The 3-sigma limits typed from the mean and SD as SMS shows them (CASC-3, limit_basis), on synthetic data only
(every number is made up).

SMS's Edit Legend shows the mean and the SD of a layer with 3 decimals below 10 and 2 decimals from 10 up; the user
types mean +/- 3 SD of those numbers rounded to 2 decimals, and compares the SDs as shown for the 25 % rule.
limit_basis 'shown' (the default) does that; 'exact' keeps the full precision of 0.4.8.

Expected values come from tests/independent.py or are written out by hand, never from the engine's helpers.

    python -m pytest -q tests/test_fixb_cascade.py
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
from engine.clean import yield_clean as yc  # noqa: E402
from engine.report import limits_shown  # noqa: E402
from tests.independent import half_up, shown, shown_limits, sigma_limits  # noqa: E402
from tests.synthetic import make_field  # noqa: E402


# =============================================================================================== shown values
def test_shown_decimals_follow_the_edit_legend():
    """3 decimals below 10, 2 from 10 up (a value that rounds to 10.000 is shown as 10.00)."""
    cases = {0.83462: "0.835", 2.71249: "2.712", 7.6526: "7.653", 9.99949: "9.999", 9.99951: "10.00",
             12.3443: "12.34", 21.5349: "21.53", 512.715: "512.72", 0.00041: "0.000"}
    for v, txt in cases.items():
        assert str(sms.shown(v)) == txt == str(shown(v)), v
    assert sms.shown_float(float("nan")) != sms.shown_float(float("nan"))       # nan stays nan
    assert sms.shown_float(None) is None


def test_limits_from_shown_values_are_typed_half_up_in_decimals():
    """mean 12.34 and SD 0.835 as shown give 12.34 -/+ 2.505 = 9.835 / 14.845, typed 9.84 / 14.85 (a decimal tie
    goes up; binary floating point would give 14.84)."""
    v = np.array([12.34 - 0.835, 12.34 + 0.835])          # mean 12.34, SD (ddof 0) 0.835
    lim, why = sms.sigma_limits_why(v, 3.0, 0.0, 2, "shown")
    assert why is None and (lim[3], lim[4]) == (9.84, 14.85)


def test_shown_and_exact_limits_against_the_independent_rule():
    rng = np.random.default_rng(5)
    n_diff = 0
    for i in range(400):
        mu, sd = rng.uniform(1, 120), rng.uniform(0.2, 30)
        v = rng.normal(mu, sd, 50)
        v = v[v > 0]
        lim, why = sms.sigma_limits_why(v, 3.0, 0.0, 2, "shown")
        _m, _s, lo, hi = shown_limits(v, 3.0, 0.0, 2)
        assert why is None and (lim[3], lim[4]) == (lo, hi), i
        lx, _ = sms.sigma_limits_why(v, 3.0, 0.0, 2, "exact")
        _m, _s, elo, ehi = sigma_limits(v, 3.0, 0.0, 2)
        assert (lx[3], lx[4]) == (elo, ehi)
        assert lim[1] == lx[1] and lim[2] == lx[2]           # the record keeps the exact mean and SD
        assert abs(lim[3] - lx[3]) <= 0.02 + 1e-9 and abs(lim[4] - lx[4]) <= 0.02 + 1e-9
        n_diff += (lim[3], lim[4]) != (lx[3], lx[4])
    assert n_diff > 0                                         # the two bases do differ on some groups
    assert sms.sigma_limits_why(v, 3.0, 0.0, 2) == sms.sigma_limits_why(v, 3.0, 0.0, 2, "exact")   # default exact


def test_a_floor_and_full_precision_with_shown_values():
    v = np.array([1.0, 2.0, 3.0, 50.0])
    lim, _ = sms.sigma_limits_why(v, 3.0, 0.0, 2, "shown")
    assert lim[3] == 0.0                                      # mean - 3 SD < 0: typed as 0
    lim_n, _ = sms.sigma_limits_why(v, 3.0, 0.0, None, "shown")
    lim_x, _ = sms.sigma_limits_why(v, 3.0, 0.0, None, "exact")
    assert lim_n == lim_x                                     # round_decimals None: full precision, nothing shown


def test_drop_pct_on_shown_sds():
    assert sms.drop_pct(18.2, 14.05, "shown") == pytest.approx(100 * (1 - 14.05 / 18.2))
    assert sms.drop_pct(20.004, 15.006, "shown") == pytest.approx(24.95)          # 20.00 -> 15.01: 24.95 %
    assert sms.drop_pct(20.004, 15.006, "shown") != pytest.approx(sms.drop_pct(20.004, 15.006, "exact"))
    assert sms.drop_pct(0.0, 1.0) is None and sms.drop_pct(5.0, float("nan"), "shown") is None
    assert sms.drop_pct(0.0004, 0.0001, "shown") is None                           # SD shown as 0.000


def test_limit_basis_is_checked():
    S = yc.merge_settings({"method": "sms3sigma", "sms3sigma": {"limit_basis": "Exact "}})
    assert S["sms3sigma"]["limit_basis"] == "exact"
    assert yc.merge_settings({"method": "sms3sigma"})["sms3sigma"]["limit_basis"] == "shown"
    with pytest.raises(ValueError, match="limit_basis"):
        yc.merge_settings({"method": "sms3sigma", "sms3sigma": {"limit_basis": "typed"}})


# =============================================================================================== in the cascade
def _field(tmp_path, **cols):
    F = make_field(str(tmp_path / "base"))
    df = pyogrio.read_dataframe(F["shp"])
    for k, v in cols.items():
        df[k] = v
    out = str(tmp_path / "f.shp")
    df.to_file(out, engine="pyogrio")
    return out, df


def _clean(shp, sset):
    S = yc.merge_settings({"method": "sms3sigma", "machines": {"harmonise": False}, "sms3sigma": dict(sset)})
    C, _ = yc.resolve_columns(list(pyogrio.read_info(shp)["fields"]), S)
    _g0, g, _gx, _gy, R, _diag = yc.clean(shp, S, C, log=lambda m: None)
    return R, g


def test_the_cascade_types_the_limits_from_the_shown_values(tmp_path):
    """Moisture and yield of a made-up field: every step's limits are those of the mean and SD as shown, the step
    row keeps the exact mean and SD and adds the shown ones, and the reading counts follow the limits."""
    probe = make_field(str(tmp_path / "probe"))
    n = probe["n"]
    rng = np.random.default_rng(31)
    moi = np.round(14 + rng.normal(0, 0.9, n), 4)
    y = np.round(60 + rng.normal(0, 9, n), 4)
    y[:20] = 260.0
    shp, df = _field(tmp_path, Moisture__=moi, Yld_Vol_Dr=y)
    R, _g = _clean(shp, {"clip": False, "swath": False, "speed": False})
    st = R["sms3sigma"]["steps"]
    s3 = next(s for s in st if s["step"] == "S3")
    assert (s3["lo"], s3["hi"]) == shown_limits(moi, 3.0, 0.0, 2)[2:]
    assert s3["mean_shown"] == float(shown(moi.mean())) and s3["sd_shown"] == float(shown(moi.std()))
    assert s3["mean"] == pytest.approx(moi.mean(), abs=1e-12)
    kept = moi[(moi >= s3["lo"]) & (moi <= s3["hi"])]
    assert s3["n_after"] == len(kept)
    s5 = next(s for s in st if s["step"] == "S5a")
    yk = y[(moi >= s3["lo"]) & (moi <= s3["hi"])]
    assert (s5["lo"], s5["hi"]) == shown_limits(yk, 3.0, 0.0, 2)[2:]
    after = yk[(yk >= s5["lo"]) & (yk <= s5["hi"])]
    assert s5["sd_drop_pct"] == pytest.approx(float(100 * (1 - shown(after.std()) / shown(yk.std()))))
    assert s5["sd_after_shown"] == float(shown(after.std()))
    Rx, _ = _clean(shp, {"clip": False, "swath": False, "speed": False, "limit_basis": "exact"})
    s3x = next(s for s in Rx["sms3sigma"]["steps"] if s["step"] == "S3")
    assert (s3x["lo"], s3x["hi"]) == (half_up(moi.mean() - 3 * moi.std(), 2), half_up(moi.mean() + 3 * moi.std(), 2))
    assert "mean_shown" not in s3x and R["sms3sigma"]["settings"]["limit_basis"] == "shown"


def test_the_25_percent_rule_reads_the_shown_sds(tmp_path):
    """A threshold between the exact drop and the shown drop of the first yield pass: the shown SDs decide."""
    probe = make_field(str(tmp_path / "probe"))
    n = probe["n"]
    rng = np.random.default_rng(8)
    y = np.round(60 + rng.normal(0, 5, n), 4)
    y[:30] = 400.0
    y[30:70] = 130.0
    shp, _df = _field(tmp_path, Yld_Vol_Dr=y)
    base = {"clip": False, "swath": False, "speed": False, "moisture": False}
    R, _ = _clean(shp, base)
    s = next(x for x in R["sms3sigma"]["steps"] if x["step"] == "S5a")
    exact = 100 * (1 - s["sd_after"] / s["sd"])
    shown_d = s["sd_drop_pct"]
    assert shown_d == pytest.approx(float(100 * (1 - shown(s["sd_after"]) / shown(s["sd"]))))
    if abs(exact - shown_d) < 1e-9:
        pytest.skip("the made-up SDs show the same drop exactly")
    thr = (exact + shown_d) / 2
    Rt, _ = _clean(shp, base | {"sd_drop_pct": thr})
    st = [x for x in Rt["sms3sigma"]["steps"] if x["attribute"] == "dry yield" and x["lo"] is not None]
    assert st[0]["next_pass"] is (shown_d > thr)
    Rx, _ = _clean(shp, base | {"sd_drop_pct": thr, "limit_basis": "exact"})
    sx = [x for x in Rx["sms3sigma"]["steps"] if x["attribute"] == "dry yield" and x["lo"] is not None]
    assert sx[0]["next_pass"] is (exact > thr)


def test_the_lower_limit_shown_uses_the_shown_values():
    """The report's 'mean - k SD gave ...' of a negative yield limit is computed from the shown mean and SD when the
    step has them."""
    R = {"sms3sigma": {"settings": {"k_sd": 3.0, "round_decimals": 2}, "min_yield": None}}
    step = {"step": "S5a", "attribute": "dry yield", "lo": 0.0, "mean": 20.004, "sd": 9.0004,
            "mean_shown": 20.0, "sd_shown": 9.0}
    L = limits_shown.low_shown(step, R)
    assert L["raw"] == -7.0 and "-7.00" in L["text"]
    step.pop("mean_shown"), step.pop("sd_shown")
    assert limits_shown.low_shown(step, R)["raw"] == half_up(20.004 - 3 * 9.0004, 2)


# =============================================================================================== W7, the flagged file
def test_the_flagged_file_writes_0_for_the_offset_of_a_moved_reading(tmp_path):
    """W7: a reading past the swath step sits where SMS moved it (by its Y_Offset, then to the centre of its kept
    strip) in the flagged file as in the clean file, so its Y_Offset is written 0 in both; a reading cut before or by
    the swath step keeps its logged position and its offset. Width and per-area values stay the import's in the
    flagged file (the swath step's are Wdth_Opt, Dist_Opt, Swath_Scl)."""
    probe = make_field(str(tmp_path / "probe"))
    n = probe["n"]
    off = np.where(np.arange(n) % 3 == 0, 2.5, 0.0)          # every third reading logged 2.5 ft to the right
    y = pyogrio.read_dataframe(probe["shp"])["Yld_Vol_Dr"].to_numpy(float).copy()
    y[5:8] = 0.0                                               # S0 cuts these (below the import minimum)
    shp, _df = _field(tmp_path, Y_Offset_f=off, Yld_Vol_Dr=y)
    S = yc.merge_settings({"method": "sms3sigma", "machines": {"harmonise": False}, "tag": "w7",
                           "sms3sigma": {"clip": False}})
    R = yc.run(shp, str(tmp_path / "out"), S, log=lambda m: None)
    Fl = pyogrio.read_dataframe(R["files"]["flagged_shp"])
    Cl = pyogrio.read_dataframe(R["files"]["difm_ready_shp"], read_geometry=False)
    rb = Fl["Rem_By"].fillna("").astype(str)
    past = ~rb.isin(["S0", "S1", "S1b", "S2"]).to_numpy()
    assert (rb == "S0").sum() >= 3 and past.sum() > 0
    yo = Fl["Y_Offset_f"].to_numpy(float)
    assert (yo[past] == 0).all()
    assert (yo[~past] != 0).sum() == int((~past & (np.asarray(_orig_offsets(Fl, off)) != 0)).sum())
    assert (Cl["Y_Offset_f"].to_numpy(float) == 0).all()
    assert R["sms3sigma"]["flagged_y_offset_zeroed"] == int((past & (np.asarray(_orig_offsets(Fl, off)) != 0)).sum())
    # the moved readings are away from their logged position; the cut ones are at it
    dx = np.hypot(Fl.geometry.x - Fl["X_log"], Fl.geometry.y - Fl["Y_log"]).to_numpy()
    moved_off = past & (np.asarray(_orig_offsets(Fl, off)) != 0)
    assert (dx[moved_off] > 1e-9).all() and (dx[~past] < 1e-9).all()          # degrees (X_log: 12 decimals)
    # width and yield stay the import's in the flagged file
    imp = pyogrio.read_dataframe(shp, read_geometry=False)
    j = _orig_index(Fl)
    assert np.array_equal(Fl["Swth_Wdth_"].to_numpy(float), imp["Swth_Wdth_"].to_numpy(float)[j])
    assert np.array_equal(Fl["Yld_Vol_Dr"].to_numpy(float), imp["Yld_Vol_Dr"].to_numpy(float)[j])


def _orig_index(Fl):
    """The row of the import each flagged reading is (the flagged file keeps the file's order and its records)."""
    return np.arange(len(Fl))


def _orig_offsets(Fl, off):
    return off[_orig_index(Fl)]
