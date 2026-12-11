# -*- coding: utf-8 -*-
"""The app's test mode for the AppTests (0.4.0): the steps are tabs and only the open one is drawn in a run, so the
AppTests of the blocks (written for the long page of 0.3.x, every step drawn in one run) run the app with
OCED_ALL_STEPS=1, which draws every tab in one run, in the order of the steps. A test marked lazy_tabs runs the app as
it is (only the open tab drawn): tests/test_app_tabs.py.

The replay player tests run its JavaScript with node.js (marker needs_node). Without node they are skipped, and the
end of the run says how many did not run (audit 0.4.8, T9: never silently); OCED_REQUIRE_NODE=1 makes them fail
instead (a computer that must run them all)."""
from __future__ import annotations

import os
import shutil

import pytest

NODE_SKIP = "node.js is not installed: the replay player's JavaScript was not run"
_node_skipped = []


def node_found() -> bool:
    return shutil.which("node") is not None


def pytest_configure(config):
    config.addinivalue_line("markers", "lazy_tabs: the app as it runs (only the open step's tab is drawn)")
    config.addinivalue_line("markers", "needs_node: runs the replay player's JavaScript with node.js")


def pytest_runtest_setup(item):
    if item.get_closest_marker("needs_node") and not node_found():
        if os.environ.get("OCED_REQUIRE_NODE") == "1":
            pytest.fail(NODE_SKIP + " (OCED_REQUIRE_NODE=1: install node.js and run again)", pytrace=False)
        _node_skipped.append(item.nodeid)
        pytest.skip(NODE_SKIP)


def pytest_terminal_summary(terminalreporter):
    if _node_skipped:
        terminalreporter.write_line(
            f"OCED: {len(_node_skipped)} replay player test(s) did not run - {NODE_SKIP}. Install node.js "
            "(https://nodejs.org) to run them, or set OCED_REQUIRE_NODE=1 to make them fail.", yellow=True, bold=True)


@pytest.fixture(autouse=True)
def _all_steps(request, monkeypatch):
    if request.node.get_closest_marker("lazy_tabs"):
        monkeypatch.delenv("OCED_ALL_STEPS", raising=False)
    else:
        monkeypatch.setenv("OCED_ALL_STEPS", "1")
