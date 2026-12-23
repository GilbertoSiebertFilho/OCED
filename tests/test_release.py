# -*- coding: utf-8 -*-
"""What a release must agree on with itself: one version (the app's title bar and sidebar, the engine, the ISOXML
sets OCED writes, README.md and INSTALAR.txt) and documents that describe what the writers do. Synthetic data only.

    python -m pytest -q tests/test_release.py
"""
from __future__ import annotations

import os
import re
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import run as er  # noqa: E402

Q = lambda m: None  # noqa: E731


def _text(*parts) -> str:
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def _app_version() -> str:
    m = re.search(r'^VERSION = "(\d+\.\d+\.\d+)"', _text("app", "brand.py"), re.M)
    assert m, "app/brand.py names no VERSION"
    return m.group(1)


def test_one_version_in_the_app_the_engine_and_the_documents():
    v = _app_version()
    assert er.__version__ == v                                   # no second version beside the app's
    assert f"**Version {v}**" in _text("README.md")
    assert f"Versão {v}" in _text("INSTALAR.txt")
    # the app takes its version from brand.py and shows it (title bar, sidebar) and keeps it with a saved work
    app = _text("app", "oced.py")
    assert "NAME, VERSION, TAGLINE = brand.NAME, brand.VERSION, brand.TAGLINE" in app and "app_version=VERSION" in app
    assert not re.search(r'^(?:__version__|VERSION)\s*=\s*"', app, re.M)


def test_this_release_is_0_4_10_and_says_that_the_cleaning_results_do_not_change():
    """0.4.10 is OCED's logo only: the clean, flagged and DIFM files are the same as 0.4.9's. The version is 0.4.10
    everywhere, and README, INSTALAR and DEVELOPING say so; the 0.4.9 notes stay as history."""
    assert _app_version() == "0.4.10" and er.__version__ == "0.4.10"
    readme = " ".join(_text("README.md").split())
    assert "*Changes in 0.4.10:* **OCED's own logo; the cleaning results do not change from 0.4.9.**" in readme
    assert "byte for byte the same as 0.4.9's" in readme
    assert "*Changes in 0.4.9:*" in readme and "**Version 0.4.9**" not in readme
    inst = " ".join(_text("INSTALAR.txt").split())
    assert "Novidades da 0.4.10" in inst and "Os resultados da limpeza NÃO mudam em relação à 0.4.9" in inst
    assert "Novidades da 0.4.9" in inst and "Versão 0.4.9" not in inst
    assert inst.index("Novidades da 0.4.10") < inst.index("Novidades da 0.4.9")
    dev = _text("docs", "DEVELOPING.md")
    assert re.search(r"^\| 0\.4\.10 \| OCED's own logo .*; clean, flagged and DIFM files unchanged\. \|$", dev, re.M)
    assert re.search(r"^\| 0\.4\.9 \| Closer to SMS, so the clean, flagged and DIFM files change", dev, re.M)
    assert "'OCED 0.4.10 · Olds College Smart Farm (OFPE)'" in _text("app", "brand.py")


def test_an_isoxml_set_written_by_oced_carries_that_version(tmp_path):
    from engine.formats import isoxml_write as iw
    from tests.test_isoxml_write import _clean_file
    v = _app_version()
    W = iw.write_clean(None, _clean_file(str(tmp_path)), str(tmp_path / "out"), new_ids=False, log=Q)
    root = ET.parse(os.path.join(W["path"], "TASKDATA", "TASKDATA.XML")).getroot()
    assert root.get("ManagementSoftwareManufacturer") == "OCED" and root.get("ManagementSoftwareVersion") == v
    assert root.get("TaskControllerVersion") == v
    assert {d.get("C") for d in root.iter("DVC")} == {f"OCED {v}"}


def test_the_documents_say_how_many_time_logs_an_isoxml_set_takes():
    """The ISOXML writer puts the readings of a combine in one time log (time_logs="one", the default since 0.4.6);
    0.4.5's further time logs are the writer's option: the documents say so and do not promise further logs."""
    from engine.formats import isoxml_write as iw
    import inspect
    readme = " ".join(_text("README.md").split())
    assert "second time log" not in readme and "second dataset" not in readme
    assert "one time log per combine" in readme and "up to four per combine" not in readme
    assert "several per combine" in readme and "draw the strips twice" in readme
    assert inspect.signature(iw.write_clean).parameters["time_logs"].default is None and iw.TIME_LOGS[0] == "one"
    doc = " ".join((iw.__doc__ or "").split())
    assert "One time log per combine (time_logs=\"one\", the default)" in doc
    assert "in turn in two of them" not in doc and "in turn in two logs" not in doc
