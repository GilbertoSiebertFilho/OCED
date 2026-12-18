# -*- coding: utf-8 -*-
"""0.4.9: the limits table of the cleaning report and of step 3 prints the mean and SD AS SMS SHOWS THEM (the record's
mean_shown, sd_shown, sd_after_shown: 3 decimals below 10, 2 from 10 up), the values the limits are computed from
since limit_basis 'shown'. So every printed limit is recomputable from its printed row (mean -/+ k SD in decimal
arithmetic, rounded half up to 2 decimals, a lower limit below 0 typed as 0), and the SD drop printed for the 25 %
rule is the drop of the printed SDs. Synthetic data only: every number is made up.

    python -m pytest -q tests/test_limits_table_shown.py
"""
from __future__ import annotations

import ast
import os
import re
import sys
from decimal import ROUND_HALF_DOWN, ROUND_HALF_UP, Decimal

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.clean import sms3sigma as sms  # noqa: E402
from engine.report import clean_report as cr  # noqa: E402
from engine.report import limits_shown as ls  # noqa: E402
from tests.independent import shown  # noqa: E402  (expected values not from the engine: audit T7)

APP = os.path.join(ROOT, "app", "oced.py")
K = 3.0


def _q(d: Decimal) -> Decimal:
    """Half up to 2 decimals, a tie toward +infinity (as the limits are typed), written here from the rule."""
    q = Decimal("0.01")
    return d.quantize(q, rounding=ROUND_HALF_UP) if d >= 0 else -((-d).quantize(q, rounding=ROUND_HALF_DOWN))


def _recompute(mean_txt: str, sd_txt: str) -> tuple:
    """(low, high) from the printed mean and SD: mean -/+ 3 SD, rounded half up to 2 decimals, below 0 typed as 0."""
    m, s = Decimal(mean_txt), Decimal(sd_txt)
    lo, hi = _q(m - 3 * s), _q(m + 3 * s)
    return max(lo, Decimal("0.00")), hi, _q(m - 3 * s)


def _step(fid, attribute, unit, values, keep=None):
    """A step row of the cascade (engine/clean/sms3sigma.py run_cascade) on synthetic values, limit_basis shown."""
    v = np.asarray(values, float)
    lim, why = sms.sigma_limits_why(v, K, 0.0, 2, "shown")
    assert why is None
    n, mu, sd, lo, hi = lim
    out = ~((v >= lo) & (v <= hi))
    sda = float(v[~out].std(ddof=0))
    return dict(group="COMBINE-A", step=fid, attribute=attribute, unit=unit, n_before=int(n), mean=mu, sd=sd, lo=lo,
                hi=hi, removed=int(out.sum()), n_after=int((~out).sum()), sd_after=sda,
                sd_drop_pct=sms.drop_pct(sd, sda, "shown"), next_pass=False, no_value=0, note=None,
                mean_shown=sms.shown_float(mu), sd_shown=sms.shown_float(sd), sd_after_shown=sms.shown_float(sda))


def _record():
    """Speed below 10 (3 decimals shown), moisture and yield from 10 up (2 decimals), a yield pass whose mean - 3 SD
    is negative (low limit 0, shown as the import minimum) and a second, narrower yield pass."""
    rng = np.random.default_rng(49)
    spd = np.r_[rng.normal(5.3127, 0.6419, 3000), [0.2, 9.5, 9.9]]
    moi = np.r_[rng.normal(16.4483, 1.0921, 3000), [3.0, 25.0]]
    y1 = np.r_[np.abs(rng.normal(44.6158, 23.4407, 3000)), [180.0, 240.0, 260.0]]
    y2 = np.r_[rng.normal(72.3391, 8.7316, 3000), [5.0, 120.0]]
    steps = [_step("S3", "moisture", "%", moi), _step("S4", "speed", "mph", spd),
             _step("S5a", "dry yield", "bu/ac", y1), _step("S5b", "dry yield", "bu/ac", y2),
             dict(group="COMBINE-B", step="S5a", attribute="dry yield", unit="bu/ac", n_before=1, mean=None, sd=None,
                  lo=None, hi=None, removed=0, n_after=1, sd_after=None, sd_drop_pct=None, note="no limit")]
    return {"sms3sigma": {"settings": {"k_sd": K, "round_decimals": 2, "yield_floor": 0.0, "limit_basis": "shown"},
                          "min_yield": {"value": 5.0, "source": "test"}, "steps": steps}}


def _plain(t: str) -> str:
    return re.sub(r"<[^>]+>", "", str(t)).replace("&rarr;", "->").replace("&plusmn;", "+/-")


def _check_rows(rows, R, foot_text=""):
    """Every printed row with limits: the limits recompute from the printed mean and SD, and the SD drop from the
    printed SDs. Returns the number of rows checked."""
    hdr = rows[0]
    i = {h: hdr.index(h) for h in hdr}
    n = 0
    for row in rows[1:]:
        lo_txt, hi_txt = str(row[i["Low"]]), str(row[i["High"]])
        if hi_txt == "-":
            continue
        n += 1
        mean_txt, sd_txt = str(row[i["Mean"]]), str(row[i["SD"]])
        lo, hi, raw = _recompute(mean_txt, sd_txt)
        assert Decimal(hi_txt) == hi, row
        if lo_txt.endswith("*"):                      # shown as the import minimum: 3-sigma gave a negative value
            assert raw < 0 and lo == 0
            assert f"3-sigma gave {raw}" in foot_text, (raw, foot_text)
        else:
            assert Decimal(lo_txt) == lo, row
        sda_txt, drop_txt = str(row[i["SD after"]]), _plain(row[i["SD drop"]])
        drop = Decimal(100) * (1 - Decimal(sda_txt) / Decimal(sd_txt))
        assert Decimal(drop_txt.split(" %")[0]) == drop.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), row
    return n


def test_the_shown_values_have_the_decimals_sms_shows():
    R = _record()
    for s in R["sms3sigma"]["steps"]:
        if s["lo"] is None:
            continue
        for k, e in (("mean_shown", "mean"), ("sd_shown", "sd"), ("sd_after_shown", "sd_after")):
            assert ls.shown_text(s[k], s[e]) == str(shown(s[e]))       # tests/independent.py, not the engine


def test_every_printed_report_row_recomputes():
    R = _record()
    rows, neg, is_shown = cr._sms_limits_rows(R)
    assert is_shown and len(neg) == 1
    story = []
    cr._section_sms_limits(story, R, 3)
    texts = []
    for f in story:
        if hasattr(f, "_cellvalues"):
            printed = [[_plain(getattr(c, "text", c)) for c in r] for r in f._cellvalues]
        else:
            texts.append(_plain(getattr(f, "text", "")))
    foot = " ".join(t for t in texts if t.startswith("* The low limit"))
    assert _check_rows(printed, R, foot) == 4
    # the printed table is the one checked: shown values, not the exact ones with 3 decimals
    s3 = R["sms3sigma"]["steps"][0]
    assert printed[1][3] == str(shown(s3["mean"])) and printed[1][3] != f"{s3['mean']:.3f}"
    # the sentence that says so
    intro = next(t for t in texts if t.startswith("The mean and SD of each attribute"))
    assert "printed as SMS's Edit Legend shows them" in intro and "recomputed from its row" in intro


def test_a_record_without_the_shown_values_keeps_the_exact_ones():
    R = _record()
    for s in R["sms3sigma"]["steps"]:
        for k in ("mean_shown", "sd_shown", "sd_after_shown"):
            s.pop(k, None)
    rows, _neg, is_shown = cr._sms_limits_rows(R)
    assert not is_shown
    s3 = R["sms3sigma"]["steps"][0]
    assert rows[1][3] == f"{s3['mean']:.3f}" and rows[1][4] == f"{s3['sd']:.3f}"


def test_limit_basis_has_a_label_in_the_settings_table():
    assert cr._sms_setting("limit_basis", "shown") == (
        "Limits computed from", "the mean and SD as SMS's Edit Legend shows them (3 decimals below 10, 2 from 10 up)")
    assert cr._sms_setting("limit_basis", "exact")[1].startswith("the mean and SD at full precision")


def _app_function(name, **ns):
    tree = ast.parse(open(APP, encoding="utf-8").read())
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    exec(compile(ast.Module([fn], []), APP, "exec"), ns)
    return ns[name]


def test_the_app_limits_table_shows_the_values_the_limits_come_from():
    lf = _app_function("limits_frame", pd=pd, lshow=ls)
    R = _record()
    steps = R["sms3sigma"]["steps"]
    df, is_shown = lf(steps, R)
    assert is_shown and list(df.columns[:8]) == ["group", "step", "attribute", "n_before", "mean", "sd", "lo", "hi"]
    assert "sd_after" in df.columns
    n = 0
    for (_, r), s in zip(df.iterrows(), steps):
        if s["lo"] is None:
            continue
        n += 1
        lo, hi, _raw = _recompute(r["mean"], r["sd"])
        assert Decimal(f"{r['hi']:.2f}") == hi
        lo_txt = str(r["lo"])
        if "import minimum" in lo_txt:
            assert lo == 0 and lo_txt.startswith("5.00 bu/ac")
        else:
            assert Decimal(lo_txt) == lo
        drop = Decimal(100) * (1 - Decimal(r["sd_after"]) / Decimal(r["sd"]))
        assert round(float(r["sd_drop_pct"]), 2) == float(drop.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    assert n == 4
    # an as-applied cleaning keeps its exact values, as numbers
    dfa, shown_a = lf(steps, R, applied=True)
    assert not shown_a and dfa["mean"].iloc[0] == steps[0]["mean"] and "sd_after" not in dfa.columns
