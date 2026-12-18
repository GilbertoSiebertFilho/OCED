# -*- coding: utf-8 -*-
"""Expected values for the tests computed without the engine's own helpers (audit 0.4.8, T7): a test that takes its
expected limits from the function it checks cannot see that function go wrong."""
from __future__ import annotations

from decimal import ROUND_HALF_DOWN, ROUND_HALF_UP, Decimal

import numpy as np


def half_up(v: float, dec: int = 2) -> float:
    """v rounded half up to dec decimals (a tie goes up, toward +infinity: -0.125 -> -0.12), on the exact binary
    value of v (decimal arithmetic, not the engine's floor(v * 10^dec + 0.5) / 10^dec)."""
    q = Decimal(1).scaleb(-dec)
    if v >= 0:
        return float(Decimal(float(v)).quantize(q, rounding=ROUND_HALF_UP))
    return -float(Decimal(-float(v)).quantize(q, rounding=ROUND_HALF_DOWN))


def sigma_limits(values, k: float = 3.0, floor: float | None = 0.0, dec: int = 2) -> tuple:
    """(mean, SD with ddof 0, lower, upper) of the finite values: mean +/- k SD rounded half up, the lower one floored,
    summed with math.fsum (not numpy's pairwise sums)."""
    import math
    v = [float(x) for x in np.asarray(values, float) if np.isfinite(x)]
    n = len(v)
    mu = math.fsum(v) / n
    sd = math.sqrt(math.fsum((x - mu) ** 2 for x in v) / n)
    lo, hi = half_up(mu - k * sd, dec), half_up(mu + k * sd, dec)
    if floor is not None:
        lo = max(lo, float(floor))
    return mu, sd, lo, hi


def shown(v: float) -> Decimal:
    """A mean or an SD as SMS's Edit Legend shows it: 3 decimals below 10, 2 decimals from 10 up, rounded half up on
    the shortest decimal text of v (written here from the rule, not from the engine)."""
    text = repr(float(v))
    d3 = Decimal(text).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
    places = "0.001" if abs(d3) < 10 else "0.01"
    return Decimal(text).quantize(Decimal(places), rounding=ROUND_HALF_UP)


def shown_limits(values, k: float = 3.0, floor: float | None = 0.0, dec: int = 2) -> tuple:
    """(mean, SD, lower, upper): the limits typed from the mean and SD as SMS shows them (shown), mean -/+ k SD in
    decimal arithmetic, rounded half up to dec decimals, the lower one floored (values of a test are positive)."""
    mu, sd, _lo, _hi = sigma_limits(values, k, floor, dec)
    m, s, kk = shown(mu), shown(sd), Decimal(repr(float(k)))
    q = Decimal(1).scaleb(-dec)
    lo, hi = m - kk * s, m + kk * s
    if floor is not None and lo < Decimal(repr(float(floor))):
        lo = Decimal(repr(float(floor)))
    return mu, sd, float(lo.quantize(q, rounding=ROUND_HALF_UP)), float(hi.quantize(q, rounding=ROUND_HALF_UP))
