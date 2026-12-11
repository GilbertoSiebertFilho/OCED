# -*- coding: utf-8 -*-
"""T9 of the 0.4.8 audit: the replay player tests that need node.js are never skipped silently. Without node the run
ends with a line saying how many did not run; with OCED_REQUIRE_NODE=1 they fail (an error in their setup). Checked
by running pytest on one of them with a PATH that holds no node.

    python -m pytest -q tests/test_audit_048_node_skip.py
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEST = "tests/test_replay_counted.py::test_the_players_totals_end_on_the_cleanings"


def _without_node_path():
    keep = [d for d in os.environ.get("PATH", "").split(os.pathsep)
            if d and not os.path.exists(os.path.join(d, "node.exe")) and not os.path.exists(os.path.join(d, "node"))]
    return os.pathsep.join(keep)


def _pytest(tmp_path, require):
    env = dict(os.environ, PATH=_without_node_path())
    env.pop("OCED_REQUIRE_NODE", None)
    if require:
        env["OCED_REQUIRE_NODE"] = "1"
    assert shutil.which("node", path=env["PATH"]) is None
    r = subprocess.run([sys.executable, "-I", "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
                        f"--basetemp={tmp_path / 'bt'}", TEST], cwd=ROOT, env=env, capture_output=True, text=True,
                       timeout=600)
    return r.returncode, r.stdout + r.stderr


def test_node_tests_without_node_are_counted_at_the_end(tmp_path):
    rc, out = _pytest(tmp_path, require=False)
    assert rc == 0 and "2 skipped" in out, out[-2000:]
    assert "OCED: 2 replay player test(s) did not run - node.js is not installed" in out
    assert "OCED_REQUIRE_NODE=1" in out


def test_node_tests_fail_without_node_when_required(tmp_path):
    rc, out = _pytest(tmp_path, require=True)
    assert rc == 1 and "2 errors" in out and "OCED_REQUIRE_NODE=1: install node.js" in out, out[-2000:]


def test_every_node_test_carries_the_marker():
    """No test file skips on a missing node by itself (it would be silent again)."""
    for name in sorted(os.listdir(os.path.join(ROOT, "tests"))):
        if name.endswith(".py") and name != os.path.basename(__file__):
            txt = open(os.path.join(ROOT, "tests", name), encoding="utf-8").read()
            assert 'skipif(not NODE' not in txt and 'reason="node is not installed"' not in txt, name
