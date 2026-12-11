# -*- coding: utf-8 -*-
"""T2 of the 0.4.8 audit: the app's pinned numbers with the clip and Optimize Swath Widths (S2) at work. The
synthetic field of tests/synthetic.py with its passes 7.5 m apart (a 30 ft header: about 5 ft of every pass over the
one before, so S2 narrows) and its boundary (the last 20 m of the passes outside: the clip takes them, in the app's
field-of-interest pre-step), opened, given the boundary, cleaned with nothing else touched. The numbers are pinned
from the cleaning as it stands (no change in cleaning results since 0.3.5); a change of the clip or the swath step
moves them. Every number is made up.

    python -m pytest -q tests/test_audit_048_app_pins.py
"""
from __future__ import annotations

import os
import sys

import pyogrio
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tests.synthetic import LAT0, make_field  # noqa: E402

APP = os.path.join(ROOT, "app", "oced.py")

# readings cleaned (inside the field), kept, removed %, (filter, removed) per step, SMS clip count (the readings
# outside the boundary: the field-of-interest pre-step + S1), readings narrowed by S2, mean and sum of the clean dry
# yield (bu/ac)
PINNED = (5736, 5533, 3.539052, [("S0", 0), ("S1", 0), ("S2", 0), ("S3", 54), ("S4", 54), ("S5a", 87), ("S5b", 8)],
          216, 5474, 81.024104, 448306.368)


def _close_passes(tmp_path):
    F = make_field(str(tmp_path / "f"))
    df = pyogrio.read_dataframe(F["shp"])
    df = df.set_geometry(df.geometry.map(lambda p: type(p)(p.x, LAT0 + (p.y - LAT0) * 7.5 / 9.0)))
    folder = tmp_path / "close"
    folder.mkdir()
    shp = str(folder / "Close_passes.shp")
    df.to_file(shp, engine="pyogrio")
    return shp, F["boundary"]


def _by_key(widgets, prefix):
    return next(w for w in widgets if str(getattr(w, "key", "") or "").startswith(prefix))


def test_the_app_pins_the_clip_and_the_swath_step(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest
    shp, bnd = _close_passes(tmp_path)
    monkeypatch.setenv("OCED_WORKSPACE", str(tmp_path / "ws"))
    at = AppTest.from_file(APP, default_timeout=900)
    at.run()
    assert not at.exception, at.exception
    at.text_input(key="path_in").input(shp)
    at.button(key="open_btn").click().run()
    assert not at.exception, at.exception
    _by_key(at.text_input, "bnd_path_").input(bnd)
    _by_key(at.button, "bnd_use_").click().run()
    assert not at.exception, at.exception
    at.button(key="clean_one").click().run()
    assert not at.exception, at.exception
    assert not at.error, [e.value for e in at.error]
    C = at.session_state["cleaned"][at.session_state["active"]]
    R = C["R"]
    y = pyogrio.read_dataframe(C["shp"], read_geometry=False)["Yld_Vol_Dr"].astype(float)
    clip = R["sms3sigma"]["clip"]
    got = (R["n_in"], R["n_kept"], round(R["removed_pct"], 6), [(c["filter"], c["removed"]) for c in R["cascade"]],
           clip["sms_clip_equivalent"], R["sms3sigma"]["swath"]["n_narrowed"], round(float(y.mean()), 6),
           round(float(y.sum()), 3))
    assert clip["sms_clip_equivalent"] == clip["pre_step_removed"] + clip["s1_removed"] > 0   # the clip at work
    assert got[5] > 1000                                       # and the swath step: most readings narrowed
    assert got[:2] == PINNED[:2] and got[2] == pytest.approx(PINNED[2], abs=1e-6) and got[3] == PINNED[3]
    assert got[4:6] == PINNED[4:6]
    assert got[6] == pytest.approx(PINNED[6], abs=1e-6) and got[7] == pytest.approx(PINNED[7], abs=1e-3)
