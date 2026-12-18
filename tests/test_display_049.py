# -*- coding: utf-8 -*-
"""0.4.9: small display and text points that change no clean, flagged or DIFM file (synthetic data only; every number
is made up):

- the warning of readings kept by hand that move a step's limits counts the readings whose fate changes on each side
  on its own, not a net count that two sides can cancel (CASC-6);
- the low limit the report and the app give for a dry-yield pass whose mean - k SD was negative is computed from the
  shown mean and SD in decimal arithmetic and rounded half up in decimals, as the engine types the limits; the SD drop
  is printed rounded half up in decimals too (4.625 -> 4.63);
- the GreenStar 3 writer's notes say that the distance and speed of a narrowed reading read back differ from the clean
  file's so that its area and yield are right (W1).

    python -m pytest -q tests/test_display_049.py
"""
from __future__ import annotations

import os
import sys
from decimal import ROUND_HALF_DOWN, ROUND_HALF_UP, Decimal

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.clean import sms3sigma as sms  # noqa: E402
from engine.report import clean_report as cr  # noqa: E402
from engine.report import limits_shown as ls  # noqa: E402


# ------------------------------------------------------------------------------------------------ CASC-6, each side
def test_kept_by_hand_counts_each_side_on_its_own():
    v = np.r_[np.arange(0.5, 100.0, 1.0), [np.nan]]           # 100 readings, one per unit, and one without a value
    # the limits with the readings kept by hand are 10-90; without them 15-95: 5 readings on the low side are kept by
    # these limits and would be cut without them, 5 on the high side the other way round (net 0)
    cut_w, kept_w = sms.kept_by_hand_shift(v, 10.0, 90.0, 15.0, 95.0)
    assert (cut_w, kept_w) == (5, 5)
    t = sms.kept_by_hand_shift_text(cut_w, kept_w)
    assert t == (" (5 other reading(s) these limits keep would be cut without them; 5 other reading(s) these limits "
                 "cut would be kept without them)")
    # one side only
    assert sms.kept_by_hand_shift(v, 10.0, 90.0, 10.0, 95.0) == (0, 5)
    assert sms.kept_by_hand_shift_text(0, 5) == " (5 other reading(s) these limits cut would be kept without them)"
    assert sms.kept_by_hand_shift_text(0, 0) == ""


def test_the_warning_of_the_cascade_uses_both_sides():
    """The cascade's warning is built from kept_by_hand_shift (read in the source: the cascade is run with readings
    kept by hand in tests/test_manual_edits.py)."""
    import inspect
    src = inspect.getsource(sms)
    assert "kept_by_hand_shift_text(*kept_by_hand_shift(" in src
    assert "moved = int(" not in src


# ------------------------------------------------------------------------------------------------ rounding in decimals
def _R(min_yield=5.0):
    return {"sms3sigma": {"settings": {"k_sd": 3.0, "round_decimals": 2, "yield_floor": 0.0, "limit_basis": "shown"},
                          "min_yield": {"value": min_yield, "source": "test"}}}


def _half_up_dec(d: Decimal) -> Decimal:
    q = Decimal("0.01")
    return d.quantize(q, rounding=ROUND_HALF_UP) if d >= 0 else -((-d).quantize(q, rounding=ROUND_HALF_DOWN))


def test_the_negative_low_limit_is_rounded_in_decimals_like_the_engine():
    # mean 20.00 and SD 6.815 as shown: 20.00 - 3 x 6.815 = -0.445 exactly, which the engine types as -0.44 (a tie
    # goes toward +infinity); in binary floating point it is a little below the tie and would print -0.45
    ms, ss = 20.0, 6.815
    assert sms.round_half_up(ms - 3 * ss, 2) == -0.45                       # the float rounding the helper used
    want = _half_up_dec(Decimal("20.00") - 3 * Decimal("6.815"))
    assert str(want) == "-0.44"
    step = {"group": "field", "step": "S5a", "attribute": "dry yield", "unit": "bu/ac", "mean": 20.0004,
            "sd": 6.8149, "lo": 0.0, "hi": 40.45, "n_before": 100, "removed": 1, "n_after": 99, "sd_after": 6.0,
            "sd_drop_pct": 10.0, "mean_shown": ms, "sd_shown": ss, "sd_after_shown": 6.0}
    L = ls.low_shown(step, _R())
    assert L["raw"] == -0.44
    assert L["text"] == "5.00 bu/ac (import minimum; 3-sigma gave -0.44, so no cut below)"
    # the engine's own limit from the same shown values
    lo_d = Decimal(repr(ms)) - Decimal("3.0") * Decimal(repr(ss))
    assert float(sms._dec_half_up(lo_d, 2)) == -0.44
    # a shown mean - k SD of exactly 0 is not negative: no import-minimum text
    step0 = dict(step, mean_shown=30.0, sd_shown=10.0)
    assert ls.low_shown(step0, _R()) is None


def test_the_sd_drop_is_printed_half_up():
    assert ls.half_up_text(4.625) == "4.63" and f"{4.625:.2f}" == "4.62"
    assert ls.half_up_text(24.995) == "25.00" and ls.half_up_text(None) == "-"
    R = _R()
    R["sms3sigma"]["steps"] = [{
        "group": "field", "step": "S4", "attribute": "speed", "unit": "mph", "mean": 4.0, "sd": 0.8, "lo": 1.6,
        "hi": 6.4, "n_before": 100, "removed": 2, "n_after": 98, "sd_after": 0.763, "sd_drop_pct": 4.625,
        "mean_shown": 4.0, "sd_shown": 0.8, "sd_after_shown": 0.763}]
    rows, _neg, shown = cr._sms_limits_rows(R)
    assert shown and rows[1][-1] == "4.63 %" and rows[1][-2] == "0.763" and rows[1][4] == "0.800"
    # 100 x (1 - 0.763 / 0.800) = 4.625 exactly: the printed drop is that of the printed SDs, rounded half up
    assert _half_up_dec(Decimal(100) * (1 - Decimal("0.763") / Decimal("0.800"))) == Decimal("4.63")


# ------------------------------------------------------------------------------------------------ W1 note
def test_the_greenstar_3_writer_says_distance_and_speed_trade_for_area():
    from engine.formats import jd_gs3_rcd_write as W
    doc = W.__doc__
    assert "trades distance for area on purpose" in doc
    assert "distance and speed read back from the written card differ" in doc
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as fh:
        readme = fh.read()
    assert "its distance and speed read back differ from the clean file's" in readme
