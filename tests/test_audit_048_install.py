# -*- coding: utf-8 -*-
"""The launcher, the installer and the updater of the 0.4.8 audit round (run_oced.bat, install_oced.bat,
atualizar_oced.bat, .streamlit/config.toml), run for real by cmd.exe in a temporary folder where Windows is there:

  * the Python: a tested one (3.12 to 3.14) before a newer one, so a computer with 3.15 beside 3.14 uses 3.14; with
    only 3.15 or newer the message says the packages are not yet published for it, not that the internet failed;
  * run_oced.bat without Python, or with a Python that lacks the packages, says why instead of a raw Windows error;
  * Streamlit's first-start question for an e-mail address is off (a new computer would wait at it);
  * the updater compares the package lists line by line: a copy with CRLF line ends and GitHub's LF zip are equal.

OCED_DRY_RUN=1 makes both scripts say which Python they would use and stop: no app is started, nothing installed.

    python -m pytest -q tests/test_audit_048_install.py
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tomllib

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIN = os.name == "nt"
needs_windows = pytest.mark.skipif(not WIN, reason="cmd.exe scripts: Windows only")


def _text(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as fh:
        return fh.read()


def _code(name):
    """The lines of a .bat that run (no rem lines)."""
    return [ln for ln in _text(name).splitlines() if ln.strip() and not ln.strip().lower().startswith("rem")]


def _sys32():
    root = os.environ.get("SystemRoot", r"C:\Windows")
    return root, os.path.join(root, "System32")


def _run(bat, tmp_path, path_dirs, dry=True, venv=None):
    """Run a copy of the script alone in tmp_path with PATH = path_dirs (+ System32); returns (exit code, text)."""
    work = tmp_path / "app"
    work.mkdir(exist_ok=True)
    shutil.copy(os.path.join(ROOT, bat), work / bat)
    if venv == "empty":
        (work / ".venv").mkdir()
    root, sys32 = _sys32()
    env = {"SystemRoot": root, "COMSPEC": os.environ.get("COMSPEC", os.path.join(sys32, "cmd.exe")),
           "PATHEXT": os.environ.get("PATHEXT", ".COM;.EXE;.BAT;.CMD"), "PATH": ";".join(list(path_dirs) + [sys32]),
           "TEMP": str(tmp_path), "TMP": str(tmp_path)}
    if dry:
        env["OCED_DRY_RUN"] = "1"
    r = subprocess.run([env["COMSPEC"], "/d", "/c", str(work / bat)], stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, env=env, timeout=300)
    return r.returncode, " ".join((r.stdout + r.stderr).split())


PYDIR = os.path.dirname(sys.executable)


def _launcher_dir():
    py = shutil.which("py")
    return os.path.dirname(py) if py else None


# ------------------------------------------------------------------------------------------------ IP-6
def test_streamlit_never_asks_for_an_e_mail_at_the_first_start():
    """IP-6: the config and the launcher both switch the first-start e-mail question off."""
    with open(os.path.join(ROOT, ".streamlit", "config.toml"), "rb") as fh:
        cfg = tomllib.load(fh)
    assert cfg["server"]["showEmailPrompt"] is False
    runs = [ln for ln in _code("run_oced.bat") if "streamlit run" in ln]
    assert runs and all("--server.showEmailPrompt false" in ln and "--server.address localhost" in ln for ln in runs)


# ------------------------------------------------------------------------------------------------ IP-2 (text)
def test_the_tested_pythons_come_before_a_newer_one():
    """IP-2: both scripts try py -3.14, -3.13, -3.12 before any 'py -3' (the newest, 3.15 on a computer with both)."""
    inst = "\n".join(_code("install_oced.bat"))
    tested = inst.index('"py -3.14" "py -3.13" "py -3.12" "python"')
    assert tested < inst.index('"py -3" "python"')
    assert "(3, 12) <= sys.version_info[:2] <= (3, 14)" in inst
    run = "\n".join(_code("run_oced.bat"))
    assert '"python" "py -3.14" "py -3.13" "py -3.12"' in run and '"py -3"' in run
    assert run.index('"python" "py -3.14" "py -3.13" "py -3.12"') < run.index('"python" "py -3"')


def test_a_python_too_new_is_named_and_the_internet_is_not_blamed():
    """IP-2: a failed package install on Python 3.15 or newer goes to its own message; a .venv made with one is made
    again when a tested Python is found."""
    inst = _text("install_oced.bat")
    fail = inst[inst.index(":pipfailed"):]
    first = fail.splitlines()[1]
    assert "sys.version_info >= (3, 15)" in first and fail.splitlines()[2].strip() == "if not errorlevel 1 goto toonew"
    toonew = inst[inst.index(":toonew"):]
    assert "not yet published" in toonew and "This is" in toonew and "not the internet" in toonew
    assert "winget install Python.Python.3.14" in toonew
    assert "made with a Python newer than 3.14" in inst and "goto remake" in inst
    run = _text("run_oced.bat")
    assert "not yet published for that" in run[run.index(":toonew"):]


# ------------------------------------------------------------------------------------------------ run for real
@needs_windows
def test_run_oced_without_python_says_so(tmp_path):
    """IP-5: no Python at all: a message with what to do, exit 1 (no raw 'python is not recognized')."""
    rc, out = _run("run_oced.bat", tmp_path, [])
    assert rc == 1 and "Python was not found on this computer" in out and "Python 3.14" in out
    assert "not recognized" not in out


@needs_windows
def test_run_oced_starts_with_the_python_of_the_path_that_holds_the_packages(tmp_path):
    rc, out = _run("run_oced.bat", tmp_path, [PYDIR])
    assert rc == 0 and out == "OCED would start with: python", out


@needs_windows
def test_run_oced_takes_the_launcher_when_there_is_no_python_on_the_path(tmp_path):
    lad = _launcher_dir()
    if not lad or os.path.normcase(lad) == os.path.normcase(PYDIR):
        pytest.skip("no separate py launcher on this computer")
    rc, out = _run("run_oced.bat", tmp_path, [lad])
    if rc == 0:                     # the launcher's tested Python with the packages, 3.14 first
        assert re.fullmatch(r"OCED would start with: py -3\.1[234]", out), out
    else:                           # none of its tested Pythons holds the packages: said, never a raw error
        assert "OCED cannot start" in out and "not recognized" not in out, out


@needs_windows
def test_run_oced_with_a_broken_venv_says_so(tmp_path):
    rc, out = _run("run_oced.bat", tmp_path, [PYDIR], venv="empty")
    assert rc == 1 and "its Python environment, .venv in this folder, no longer works" in out


@needs_windows
def test_run_oced_with_a_python_without_the_packages_says_to_install(tmp_path):
    """IP-5: a Python 3.12-3.14 without OCED's packages (a bare environment): run install_oced.bat."""
    if not (3, 12) <= sys.version_info[:2] <= (3, 14):
        pytest.skip("the test Python is not 3.12-3.14")
    bare = tmp_path / "bare"
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(bare)], check=True, timeout=300)
    rc, out = _run("run_oced.bat", tmp_path, [str(bare / "Scripts")])
    assert rc == 1 and "but OCED's packages are not installed" in out and "install_oced.bat" in out, out
    assert f"Python {sys.version.split()[0]} is here (python)" in out


@needs_windows
def test_install_oced_picks_a_tested_python_and_says_when_there_is_none(tmp_path):
    (tmp_path / "a").mkdir()
    rc, out = _run("install_oced.bat", tmp_path / "a", [PYDIR])
    if (3, 12) <= sys.version_info[:2] <= (3, 14):
        assert rc == 0 and out.endswith("OCED would install with: python"), out
    assert not (tmp_path / "a" / "app" / ".venv").exists()          # the dry run touches nothing
    lad = _launcher_dir()
    if lad and (3, 12) <= sys.version_info[:2] <= (3, 14):
        (tmp_path / "b").mkdir()
        rc, out = _run("install_oced.bat", tmp_path / "b", [PYDIR, lad])
        assert rc == 0 and re.search(r"OCED would install with: py -3\.1[234]$", out), out
    (tmp_path / "c").mkdir()
    rc, out = _run("install_oced.bat", tmp_path / "c", [])
    assert rc == 1 and "Python was not found" in out and "choose 3.14" in out


# ------------------------------------------------------------------------------------------------ IP-4
def _samelines_bat(tmp_path):
    """A .bat that calls the updater's own :samelines on its two arguments and exits with its result."""
    txt = _text("atualizar_oced.bat")
    sub = txt[txt.index(":samelines"):]
    bat = tmp_path / "cmp.bat"
    bat.write_text("@echo off\r\ncall :samelines %1 %2\r\nexit /b %errorlevel%\r\n\r\n"
                   + sub.replace("\r\n", "\n").replace("\n", "\r\n"), encoding="ascii")
    return bat


def test_the_updater_compares_the_package_lists_line_by_line():
    code = "\n".join(_code("atualizar_oced.bat"))
    assert "fc /b" not in code
    for name, flag in (("requirements.txt", "NEEDPIP"), ("constraints.txt", "NEEDPIP"),
                       ("atualizar_oced.bat", "NEWBAT")):
        assert f'call :samelines "{name}" "%SRC%\\{name}" || set "{flag}=1"' in code, name


@needs_windows
def test_samelines_takes_crlf_and_lf_alike_and_sees_a_changed_line(tmp_path):
    bat = _samelines_bat(tmp_path)
    a, b, c, d = (tmp_path / n for n in ("crlf.txt", "lf.txt", "changed.txt", "case.txt"))
    a.write_bytes(b"numpy==2.4.2\r\npandas==3.0.1\r\n")
    b.write_bytes(b"numpy==2.4.2\npandas==3.0.1\n")
    c.write_bytes(b"numpy==2.4.3\npandas==3.0.1\n")
    d.write_bytes(b"NumPy==2.4.2\npandas==3.0.1\n")

    def same(x, y):
        return subprocess.run([os.environ.get("COMSPEC", "cmd.exe"), "/d", "/c", str(bat), str(x), str(y)],
                              stdin=subprocess.DEVNULL, capture_output=True, timeout=120).returncode
    assert same(a, b) == 0 and same(b, a) == 0 and same(a, a) == 0
    assert same(a, c) == 1 and same(a, d) == 1 and same(a, tmp_path / "missing.txt") == 1
