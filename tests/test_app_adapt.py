# -*- coding: utf-8 -*-
"""ADAPT exports in the app (app/oced.py) through Streamlit's AppTest: a zip of two zipped exports (the second holding
the first's session again) is opened as one raw dataset, its sessions listed as units, extracted, imported as SMS's
generic import of a point file, drawn in step 2 (Map 1, every reading, and Map 2, the import in use) and cleaned.
Synthetic exports only (tests/synthetic_adapt.py).

    python -m pytest -q tests/test_app_adapt.py
"""
from __future__ import annotations

import os
import sys

import pyogrio

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tests import synthetic_adapt as SA  # noqa: E402

APP = os.path.join(ROOT, "app", "oced.py")


def _app(ws, monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("OCED_WORKSPACE", str(ws))
    at = AppTest.from_file(APP, default_timeout=900)
    at.run()
    assert not at.exception, at.exception
    return at


def test_app_reads_an_adapt_export_draws_step_2_and_cleans(tmp_path, monkeypatch):
    R1 = SA.harvest(n_pass=6, n=50, turn=4)
    R2 = SA.harvest(n_pass=4, n=50, turn=4, start="2026-09-11 15:00:20")
    a = SA.write_export(str(tmp_path / "src" / "first"), [R1], id_base=-100)["folder"]
    b = SA.write_export(str(tmp_path / "src" / "second"), [R1, R2], id_base=-9000)["folder"]
    z = SA.zip_zips([SA.zip_folder(a, str(tmp_path / "first.zip")), SA.zip_folder(b, str(tmp_path / "second.zip"))],
                    str(tmp_path / "Synthetic exports.zip"))
    at = _app(tmp_path / "ws", monkeypatch)
    assert any("ADAPT exports" in c.value for c in at.caption)                     # what OCED reads
    at.text_input(key="path_in").input(z)
    at.button(key="open_btn").click().run()
    assert not at.exception, at.exception
    cands = at.session_state["cands"]
    assert [c.get("decoder") for c in cands] == ["adapt_adm"] and "2 harvest session(s)" in cands[0]["label"]
    units = at.session_state["units"][cands[0]["probe"].root]
    assert len(units) == 2 and all(u.default for u in units) and {u.field for u in units} == {SA.FIELD}
    next(x for x in at.button if str(x.key or "").startswith("extract_")).click().run()
    assert not at.exception, at.exception
    assert not at.error, [e.value for e in at.error]
    tag = at.session_state["active"]
    D = at.session_state["datasets"][tag]
    assert D["kind"] == "raw" and D["source"]["format"] == "adapt_adm"
    n_read = (6 + 4) * 50
    assert D["report"]["n_readings"] == n_read and D["report"]["pre_step"]["recording_off"] == 5 * 4 + 3 * 4
    rec = D["sms_import"]
    assert rec["family"] == "point" and rec["resolved"]["test_weight_lb_bu"] == 60.0
    assert rec["resolved"]["min_yield"] == 0.0 and rec["resolved"]["max_yield"] is None
    assert D["n"] == rec["n_in"] == n_read
    # step 2: Map 1 (every reading) and Map 2 (SMS's default import, the generic import of a point file)
    heads = [" · " + m.value.split("`Yld_Vol_Dr`")[1].split(" · ", 1)[1] for m in at.markdown
             if "`Yld_Vol_Dr`" in m.value]
    assert heads[:2] == [" · all readings (step 2)", " · SMS default (step 2)"], heads
    rd = [m for m in at.metric if m.label == "Readings"]
    assert rd and rd[0].value == f"{n_read:,}"
    at.button(key="clean_one").click().run()
    assert not at.exception, at.exception
    assert not at.error, [e.value for e in at.error]
    Cl = at.session_state["cleaned"][tag]
    n_clean = int(pyogrio.read_info(Cl["shp"])["features"])
    assert 0.5 * n_read < n_clean <= n_read
    # step 6: no writer of the ADAPT format; the clean harvest can be written as ISOXML instead
    bs = [x for x in at.button if str(x.key or "").startswith("nw_go_")]
    assert [(x.key.rsplit("_", 1)[0], x.disabled) for x in bs] == [("nw_go_adapt_adm", True), ("nw_go_isoxml", False)]
    assert any("has no writer for adapt_adm" in c.value for c in at.caption)
