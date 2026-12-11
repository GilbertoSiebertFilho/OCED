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
