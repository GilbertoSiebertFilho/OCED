# -*- coding: utf-8 -*-
"""Optimize Swath Widths with several combines of different headers in one operation (synthetic, made-up numbers):
the full header of rule R7 is the reading's OWN combine's widest logged width, not the widest of the operation.

    python -m pytest -q tests/test_swath_full_header.py
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pyogrio
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.clean import sms_swath  # noqa: E402
from engine.clean import yield_clean as yc  # noqa: E402
from tests.synthetic_combines import make_two_combines  # noqa: E402

FT = sms_swath.FT


def _passes(widths, centres_ft, n=60, step=6.0):
    """One pass per (width, centre): parallel passes heading north, cut one after the other in time order.
    Returns x, y (m), heading, distance, width and the pass number of every reading."""
    xs, ys, ws, ps = [], [], [], []
    for k, (w, c) in enumerate(zip(widths, centres_ft)):
        xs.append(np.full(n, c * FT))
        ys.append(np.arange(1, n + 1) * step * FT)
        ws.append(np.full(n, float(w)))
        ps.append(np.full(n, k))
    x, y, w, p = (np.concatenate(v) for v in (xs, ys, ws, ps))
    return x, y, np.zeros(x.size), np.full(x.size, step), w, p


def _two_headers(overlap_ft=3.25):
    """COMBINE-A (40 ft header) cuts a pass; COMBINE-B (39 ft header) then cuts the pass beside it, overlapping
    A's strip by overlap_ft (more than the 2.75 ft dead band, less than the 3.75 ft one of readings with sections off)."""
    gap = 40.0 / 2 + 39.0 / 2 - overlap_ft
    x, y, h, d, w, p = _passes((40.0, 39.0), (0.0, gap))
    lab = np.where(p == 0, "COMBINE-A", "COMBINE-B").astype(object)
    return x, y, h, d, w, lab


def test_full_headers_are_per_combine():
    w = np.array([40.0, 35.0, 40.0, 39.0, 30.0, 39.0, 0.0, np.nan])
    lab = np.array(["A", "A", "A", "B", "B", "B", "B", "C"], dtype=object)
    act = np.ones(w.size, bool)
    hdr = sms_swath.full_headers(w, act, lab)
    assert np.allclose(hdr[:3], 40.0) and np.allclose(hdr[3:7], 39.0)
    assert np.isnan(hdr[7])                                    # no reading of C with a width
    assert np.allclose(sms_swath.full_headers(w, act)[:7], 40.0)   # no labels: one combine
    act2 = act.copy(); act2[0] = act2[2] = False               # inactive readings do not set the header
    assert np.allclose(sms_swath.full_headers(w, act2, lab)[:3], 35.0)
    with pytest.raises(ValueError, match="labels"):
        sms_swath.full_headers(w, act, lab[:3])


def test_a_full_width_reading_of_the_narrower_header_is_cut_as_full_width():
    """B's full-width readings (39 ft) overlapped by 3.25 ft are narrowed to 36 ft with the combines told apart; taken
    as one combine (header 40 ft) they would look like readings with a section off and keep their width (3.75 ft dead
    band)."""
    x, y, h, d, w, lab = _two_headers(3.25)
    order = np.arange(x.size)
    r = sms_swath.optimize_swath(x, y, h, d, w, order, labels=lab)
    b = slice(62, 120)                                         # B's readings with a full neighbour behind
    assert not r["removed"].any()
    assert np.allclose(r["width_ft_new"][:60], 40.0)           # A cut first: nothing older under it
    assert np.allclose(r["width_ft_new"][b], 36.0)
    assert np.allclose(r["scale"][b], 39.0 / 36.0)
    assert np.allclose((r["width_ft_new"] * r["dist_ft_new"] * r["scale"])[b], 39.0 * 6.0)   # the grain is kept
    one = sms_swath.optimize_swath(x, y, h, d, w, order)       # no labels: the operation's widest header (40 ft)
    assert np.allclose(one["width_ft_new"][60:], 39.0) and one["stats"]["n_narrowed"] == 0


def test_a_reading_with_a_section_off_keeps_the_partial_dead_band():
    """Within one combine, a reading narrower than its own header (a section off) still uses partial_dead_ft: the
    same 3.25 ft overlap leaves a 30 ft reading of a 40 ft header uncut, and a 6 ft overlap cuts it."""
    for overlap, expect in ((3.25, 30.0), (6.0, 24.0)):
        gap = 40.0 / 2 + 30.0 / 2 - overlap
        x, y, h, d, w, _p = _passes((40.0, 30.0), (0.0, gap))
        lab = np.array(["A"] * x.size, dtype=object)
        r = sms_swath.optimize_swath(x, y, h, d, w, np.arange(x.size), labels=lab)
        assert np.allclose(r["width_ft_new"][62:120], expect), overlap


def test_the_header_of_a_combine_holds_across_far_apart_blocks():
    """A block of readings far from the field (the yard) has its own raster, but a combine's full header is the one
    of all its readings: B's yard readings at 30 ft are still readings with sections off."""
    x, y, h, d, w, lab = _two_headers(3.25)
    xb, yb, hb, db, wb, _p = _passes((40.0, 30.0), (0.0, 40.0 / 2 + 30.0 / 2 - 3.25))
    X = np.r_[x, xb + 5600.0]; Y = np.r_[y, yb + 5700.0]
    L = np.r_[lab, np.array(["COMBINE-A"] * 60 + ["COMBINE-B"] * 60, dtype=object)]
    W = np.r_[w, np.where(wb == 30.0, 30.0, 40.0)]
    r = sms_swath.optimize_swath(X, Y, np.r_[h, hb], np.r_[d, db], W, np.arange(X.size), labels=L)
    assert r["stats"]["n_blocks"] == 2
    assert np.allclose(r["width_ft_new"][62:120], 36.0)        # field: B full width (39 ft) cut by 3 ft
    assert np.allclose(r["width_ft_new"][182:240], 30.0)       # yard: B at 30 ft of a 39 ft header, 3.25 ft not cut


def test_each_combine_alone_is_unchanged_by_the_labels():
    """swath_scope 'machine' (each combine alone) already had one header per combine: same result as before."""
    x, y, h, d, w, lab = _two_headers(3.25)
    each = sms_swath.optimize_swath_each(lab, x, y, h, d, w, np.arange(x.size))
    assert each["stats"]["n_narrowed"] == 0 and np.allclose(each["width_ft_new"], w)


def test_the_cleaning_hands_the_combines_to_the_swath_step(tmp_path, monkeypatch):
    """The SMS 3-sigma cleaning (swath scope: the whole operation) gives Optimize Swath Widths the combine of every
    reading."""
    two = make_two_combines(str(tmp_path / "two"))
    seen = {}
    real = sms_swath.optimize_swath

    def spy(*a, **k):
        seen["labels"] = k.get("labels")
        return real(*a, **k)

    monkeypatch.setattr(sms_swath, "optimize_swath", spy)
    S = yc.merge_settings({"method": "sms3sigma", "machines": {"harmonise": False}, "sms3sigma": {}})
    C, _ = yc.resolve_columns(list(pyogrio.read_info(two["shp"])["fields"]), S)
    yc.clean(two["shp"], S, C, log=lambda m: None, source=two["source"])
    lab = seen.get("labels")
    assert lab is not None and len(lab) > 0
    assert set(np.asarray(lab).tolist()) == {"COMBINE-A", "COMBINE-B"}
