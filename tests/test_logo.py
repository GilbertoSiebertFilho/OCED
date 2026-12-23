# -*- coding: utf-8 -*-
"""0.4.10: OCED's logo, the turning farm globe. app/logo/make_logo.py writes assets that can be used (and the files
kept in the repository are the ones it writes), app/logo.py puts them in a page (the spinners on every run, the splash
once in a browser session, the hand-off from run_oced.bat's starting page), brand.page_icon gives the globe, the
launcher opens the starting page and the shortcut takes app/oced.ico. The maps of the logo are synthetic (fixed
seeds); its only green is the yield map's red-to-green ramp.

    python -m pytest -q tests/test_logo.py -p no:cacheprovider --basetemp=<a scratch folder>
"""
from __future__ import annotations

import ast
import base64
import colorsys
import http.server
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import types
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from PIL import Image

AppTest = pytest.importorskip("streamlit.testing.v1").AppTest
ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app"
LOGO, STATIC, ICO = APP / "logo", APP / "static", APP / "oced.ico"
SIZES = [16, 20, 24, 32, 40, 48, 64, 128, 256]
PAGES = ["splash.html", "spinner.css", "starting.html"]
IMAGES = ["globe_turn.webp", "globe_spin.webp", "globe_still.svg"]
PAGE = f"""
import sys
sys.path.insert(0, {str(APP)!r})
import streamlit as st
import logo
with st.empty():
    logo.inject(splash=True)
st.button("Again")
"""


def make_logo():
    spec = importlib.util.spec_from_file_location("oced_make_logo", LOGO / "make_logo.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    """Every asset made again now, into one folder (about a minute: every frame is drawn)."""
    out = tmp_path_factory.mktemp("logo")
    make_logo().main(out, out / "oced.ico")
    return out


@pytest.fixture
def logo(monkeypatch):
    monkeypatch.syspath_prepend(str(APP))
    import logo as L
    caches = (L._read, L._data_uri, L._served)
    for c in caches:
        c.cache_clear()
    yield L
    monkeypatch.undo()                                   # a function a test replaced is back before its cache is cleared
    for c in caches:
        c.cache_clear()


def html(at, block="main"):
    """The bodies of the st.html elements of a block of the page; the style-only ones go to the block "event"."""
    b = next(b for b in at._tree.children.values() if b.type == block)
    return [e.proto.body for e in b if e.type == "html"]


def _text(path: Path) -> str:
    """A text asset with its line ends made one (a checkout may have Windows or Unix line ends)."""
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n")


def uris(text):
    """[(type, bytes)] of the data URIs of a text (CSS or HTML)."""
    return [(t, base64.b64decode(u)) for t, u in re.findall(r"data:image/([a-z+]+);base64,([A-Za-z0-9+/=]+)", text)]


def images(*names):
    return [("webp" if n.endswith(".webp") else "svg+xml", (STATIC / n).read_bytes()) for n in names]


def _greenish(hexcode: str) -> bool:
    """The same test as tests/test_audit_048_app.py (UI-9)."""
    h = hexcode.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hue, light, sat = colorsys.rgb_to_hls(r, g, b)
    return 80 <= hue * 360 <= 170 and sat > 0.25 and 0.1 < light < 0.9


def _hexes(text):
    return {"#" + h.upper() for h in re.findall(r"#([0-9A-Fa-f]{6})\b", text)}


# ------------------------------------------------------------------------------------------------ the assets
def test_the_files_kept_are_the_ones_the_script_writes(made):
    """app/logo, app/static and app/oced.ico hold exactly what make_logo.py writes (byte for byte; text files up to
    their line ends), so the committed assets always match the script."""
    for f in PAGES:
        assert _text(LOGO / f) == _text(made / f), f
    for f in IMAGES:
        a, b = (STATIC / f).read_bytes(), (made / f).read_bytes()
        if f.endswith(".svg"):
            a, b = a.replace(b"\r\n", b"\n"), b.replace(b"\r\n", b"\n")
        assert a == b, f
    for s in SIZES:
        assert (LOGO / "icon" / f"oced_{s}.png").read_bytes() == (made / "icon" / f"oced_{s}.png").read_bytes(), s
    assert ICO.read_bytes() == (made / "oced.ico").read_bytes()
    # nothing else: the older vector globe is written for the review page only (--preview)
    assert not (made / "globe_turn.svg").exists() and not (LOGO / "globe_turn.svg").exists()
    assert sorted(p.name for p in STATIC.iterdir()) == sorted(IMAGES)


def test_the_svg_parses_and_the_pages_name_the_images_and_do_not_carry_them():
    """Each image is in the repository once, in app/static: the pages and the CSS hold a mark where it goes."""
    f = STATIC / "globe_still.svg"
    assert ET.parse(f).getroot().tag.endswith("svg") and f.stat().st_size < 80_000
    assert "@keyframes" not in f.read_text(encoding="utf-8")                 # the still pose: no animation at all
    ml = make_logo()
    assert sorted(ml.MARKS.values()) == sorted(IMAGES)
    for page in PAGES:
        text = _text(LOGO / page)
        assert "data:" not in text and "base64" not in text and len(text) < 6_000, page
        marks = [m for m in re.findall(r"__[A-Z]+__", text) if m not in ("__VERSION__", "__PORT__")]
        assert marks == ["__SPIN__" if page == "spinner.css" else "__TURN__", "__STILL__"], page
    splash, starting = _text(LOGO / "splash.html"), _text(LOGO / "starting.html")
    assert "<script" not in splash and "__VERSION__" in splash and "__PORT__" not in splash
    assert "__PORT__" in starting and "?oced=start" in starting and "_stcore/health" in starting


@pytest.mark.parametrize("name, px, budget", [("globe_turn.webp", 384, 2_500_000), ("globe_spin.webp", 80, 400_000)])
def test_the_webps_turn_for_ever_and_stay_in_their_budget(name, px, budget):
    f = STATIC / name
    assert f.stat().st_size < budget
    with Image.open(f) as im:
        assert im.format == "WEBP" and im.size == (px, px) and getattr(im, "is_animated", False)
        # 237 frames at 10 fps (the encoder joins equal frames of the small one into longer ones), loops for ever
        assert 200 <= im.n_frames <= 237 and im.info.get("loop", 0) == 0
        total, first = 0, None
        for k in range(im.n_frames):
            im.seek(k)
            im.load()
            total += im.info["duration"]
            if k == 0:
                first = im.convert("RGBA").copy()
            if k == 60:
                assert im.convert("RGBA").tobytes() != first.tobytes()          # it moves
        assert total == 23_700                                                    # one loop: 23.7 s
        assert first.getchannel("A").getextrema()[0] == 0                       # transparent round the globe


def test_the_icon_holds_every_size():
    with Image.open(ICO) as im:
        assert sorted(im.info["sizes"]) == [(s, s) for s in SIZES]
        for s in SIZES:
            im.size = (s, s)
            im.load()
            assert im.size == (s, s) and im.getbbox()       # each size drawn, not empty
    for s in SIZES:
        with Image.open(LOGO / "icon" / f"oced_{s}.png") as png:
            assert png.size == (s, s) and png.mode == "RGBA"


def test_the_glow_behind_the_webps_is_the_scripts():
    sys.path.insert(0, str(APP))
    try:
        import logo as L
    finally:
        sys.path.remove(str(APP))
    assert L.GLOW_CSS == make_logo().GLOW_CSS
    assert L.GLOW_CSS in _text(LOGO / "spinner.css") and L.GLOW_CSS in _text(LOGO / "splash.html")


# ------------------------------------------------------------------------------------------------ no green
def test_no_green_anywhere_but_the_yield_map_of_the_logo():
    """The Olds College blues and neutrals: the only green is the yield map's red-to-green ramp (the owner's
    choice for the logo). The code, the CSS and the pages hold no green colour; the still pose's greens are steps of the
    yield ramp only."""
    ml = make_logo()
    ramp = {c.upper() for c in ml.YQ}                       # the 15 steps the yield cells use
    assert len(ml.YQ) == ml.YIELD_Q == 15
    ramp |= {c.upper() for c in ml.YIELD_RAMP}
    src = (LOGO / "make_logo.py").read_text(encoding="utf-8").splitlines()
    bad = [(i, c) for i, ln in enumerate(src, 1) if not ln.startswith("YIELD_RAMP = ")
           for c in _hexes(ln) if _greenish(c)]
    assert not bad, bad
    for f in (APP / "logo.py", APP / "brand.py", ROOT / ".streamlit" / "config.toml", ROOT / "run_oced.bat",
              APP / "make_shortcut.ps1", *(LOGO / p for p in PAGES)):
        assert not [c for c in _hexes(f.read_text(encoding="utf-8")) if _greenish(c)], f
        for r, g, b in re.findall(r"rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})", f.read_text(encoding="utf-8")):
            assert not _greenish(f"#{int(r):02X}{int(g):02X}{int(b):02X}"), (f, r, g, b)
    greens = {c for c in _hexes(_text(STATIC / "globe_still.svg")) if _greenish(c)}
    assert greens and greens <= ramp, greens - ramp
    # the planter's plots are blues
    assert all(not _greenish(c) for c in ml.RATES)


# ------------------------------------------------------------------------------------------------ the page
def test_the_page_gets_the_waiting_globe_on_every_run_and_the_splash_once():
    at = AppTest.from_string(PAGE, default_timeout=60).run()
    assert not at.exception
    page, event = html(at), html(at, "event")
    assert len(page) == 1 and 'class="oced-splash"' in page[0] and "oced_splash=1" in page[0]
    # it goes when the page is drawn (the script done), after at least 4 s
    assert "oced-go" in page[0] and "data-test-script-state" in page[0] and ">=4000" in page[0]
    assert "__VERSION__" not in page[0] and "OCED</b>" in page[0]
    assert len(event) == 1 and "stSpinnerIcon" in event[0] and "stCacheSpinner" in event[0]
    at.button[0].click().run()
    assert not at.exception
    assert not html(at) and len(html(at, "event")) == 1                   # no splash again; the globe stays


def test_the_scripts_of_the_splash_get_through_st_html(logo):
    """Streamlit cleans the page of st.html in the browser (DOMPurify), and a script that holds '<' followed by a
    letter, a digit, '/' or '!' is taken out whole: the splash would then stay until its limit."""
    scripts = re.findall(r"<script>(.*?)</script>", logo.GO.format(ms=1) + logo.SET_COOKIE, re.S)
    assert len(scripts) == 2 and not [s for s in scripts if re.search(r"<[/\w!]", s)]


def test_the_classes_of_the_splash_are_not_those_of_the_page(logo):
    """The page's own CSS (brand.py: oced-done is its pill of the steps done) must not reach what the splash marks:
    one of its classes goes on the whole page."""
    ours = set(re.findall(r"\boced-[\w-]+", _text(LOGO / "splash.html") + logo.GO))
    page = "".join((APP / f).read_text(encoding="utf-8") for f in ("brand.py", "oced.py", "replay_view.py"))
    assert {"oced-splash", "oced-splash-over"} <= ours and not ours & set(re.findall(r"\boced-[\w-]+", page))


def test_the_splash_carries_the_version(logo, monkeypatch):
    import brand
    calls = []
    fake = types.SimpleNamespace(session_state={}, query_params={}, context=types.SimpleNamespace(cookies={}),
                                 html=lambda body, **k: calls.append(body),
                                 get_option=lambda k: False)
    monkeypatch.setattr(logo, "st", fake)
    logo.inject(splash=True)
    assert len(calls) == 2 and f"<em>v{brand.VERSION}</em>" in calls[1]


def test_after_the_starting_page_the_splash_carries_on_and_the_address_is_cleaned():
    at = AppTest.from_string(PAGE, default_timeout=60)
    at.query_params["oced"] = "start"
    at.run()
    assert not at.exception
    page = html(at)
    assert len(page) == 1 and 'class="oced-splash oced-hand"' in page[0] and "oced_splash=1" in page[0]
    assert "oced-go" in page[0] and ">=300" in page[0]
    assert "oced" not in at.query_params


@pytest.mark.parametrize("cookie, query, want", [(None, None, "full"), ("1", None, None), (None, "start", "hand"),
                                                 ("1", "start", None)])
def test_the_splash_comes_once_in_a_browser_session(logo, monkeypatch, cookie, query, want):
    """The cookie of a browser that saw the splash: no splash on a reload, in a second tab or when OCED is started
    again; the address is cleaned of ?oced=start with the cookie too."""
    params = dict({"oced": query} if query else {})
    fake = types.SimpleNamespace(session_state={}, query_params=params,
                                 context=types.SimpleNamespace(cookies={"oced_splash": cookie} if cookie else {}))
    monkeypatch.setattr(logo, "st", fake)
    assert logo._splash_now() == want and params == {}
    assert logo._splash_now() is None                   # once in a session of the app


def test_the_globe_waits_in_st_status_too_and_only_while_it_runs():
    """The longest waits of the app are st.status boxes. The names are the ones the installed Streamlit gives the
    icons, read from its own page code; the icons of a status that is done or failed are not touched."""
    import streamlit
    css = _text(LOGO / "spinner.css")
    names = set(re.findall(r'data-testid="(\w+)"', css))
    assert names == {"stSpinner", "stSpinnerIcon", "stExpanderIconSpinner"}
    code = "".join(p.read_text(encoding="utf-8", errors="replace")
                   for p in (Path(streamlit.__file__).parent / "static" / "static" / "js").glob("*.js"))
    for name in names:
        assert name in code, name
    row = next(ln for ln in css.splitlines() if ln.startswith('[data-testid="stExpanderIconSpinner"]'))
    assert "width: 28px" in row and "height: 28px" in row
    src = (APP / "oced.py").read_text(encoding="utf-8")
    assert len(re.findall(r"with st\.status\(", src)) >= 3


def test_the_splash_css_holds_until_told_and_never_blocks_the_app():
    splash = _text(LOGO / "splash.html")
    assert "animation:oced-out 10.5s" in splash                   # its limit with no script; the same with reduced motion
    assert ".oced-splash.oced-splash-on{animation-duration:30.5s}" in splash and splash.count("animation-duration") == 1
    assert splash.index(".oced-splash-on{") < splash.index(".oced-go{")     # the fade keeps its own time
    assert ".oced-splash.oced-go{animation:oced-bg 0.5s linear .35s both}" in splash
    # it takes the clicks while it shows, and is hidden (so it takes none) before its animation, after it and without it
    assert "pointer-events" not in splash and "opacity:0;visibility:hidden;animation:oced-out" in splash
    assert "to{opacity:0;visibility:hidden}" in splash and ".oced-splash-over .oced-splash{display:none}" in splash
    assert ".oced-splash.oced-hand .oced-sp-globe,.oced-splash.oced-hand .oced-sp-word{animation:none" in splash
    reduced = splash[splash.index("prefers-reduced-motion:reduce"):]
    assert ".oced-splash .oced-sp-globe,.oced-splash .oced-sp-word{animation:none!important;opacity:1" in reduced


def test_without_its_files_the_page_goes_on(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(APP))
    import logo
    monkeypatch.setattr(logo, "HERE", tmp_path)               # an empty folder: no asset can be read
    monkeypatch.setattr(logo, "STATIC", tmp_path / "static")
    logo._read.cache_clear()
    logo._data_uri.cache_clear()
    try:
        at = AppTest.from_string(PAGE, default_timeout=60).run()
        assert not at.exception and at.button[0].label == "Again"
        assert not html(at, "event") and "oced-splash" not in "".join(html(at))
        assert logo.wait_html(48) is None                       # the app then shows its own wait
        assert not logo.static_on()
    finally:
        logo._read.cache_clear()
        logo._data_uri.cache_clear()


def test_with_static_serving_the_pages_refer_to_app_static(logo, monkeypatch):
    """server.enableStaticServing on (.streamlit/config.toml): the spinner CSS and the splash name the images of
    app/static (relative to the page, with the version against an old copy in the browser) and carry no data URI;
    off: data URIs made from the same files."""
    import brand
    v = brand.VERSION
    assert logo.MARKS == make_logo().MARKS
    monkeypatch.setattr(logo, "_served", lambda: True)
    monkeypatch.setattr(logo.st, "get_option", lambda k: k == "server.enableStaticServing")
    assert logo.static_on()
    css, splash = logo._read("spinner.css", True), logo._read("splash.html", True)
    assert "data:image" not in css and "data:image" not in splash
    assert f'url("app/static/globe_spin.webp?v={v}")' in css and f'url("app/static/globe_still.svg?v={v}")' in css
    assert f'src="app/static/globe_turn.webp?v={v}"' in splash and f'src="app/static/globe_still.svg?v={v}"' in splash
    assert len(css) < 3_000 and len(splash) < 10_000
    w = logo.wait_html(96)
    assert f'src="app/static/globe_turn.webp?v={v}"' in w and 'width="96"' in w and logo.GLOW_CSS in w
    monkeypatch.setattr(logo.st, "get_option", lambda k: False)
    assert not logo.static_on()
    css, splash = logo._read("spinner.css", False), logo._read("splash.html", False)
    assert uris(css) == images("globe_spin.webp", "globe_still.svg")
    assert uris(splash) == images("globe_turn.webp", "globe_still.svg")
    for text in (css, splash):
        assert "app/static" not in text and not re.search(r"__(TURN|SPIN|STILL)__", text)
    w = logo.wait_html(96)
    turn = w.split('class="oced-wait-turn" src="', 1)[1].split('"', 1)[0]
    assert turn.startswith("data:image/webp;base64,")
    assert base64.b64decode(turn.split(",", 1)[1]) == (STATIC / "globe_turn.webp").read_bytes()
    still = w.split('class="oced-wait-still" src="', 1)[1].split('"', 1)[0]
    assert base64.b64decode(still.split(",", 1)[1]) == (STATIC / "globe_still.svg").read_bytes()
    assert "prefers-reduced-motion:reduce" in w


@pytest.mark.parametrize("base", ["", "farm"])
@pytest.mark.parametrize("answers, want", [("images", True), ("the page", False), ("no server", False)])
def test_static_serving_is_what_the_server_does_not_what_the_option_says(logo, monkeypatch, base, answers, want):
    """The files of 0.4.10 put under an app that was already running: Streamlit reads the option again and it says on,
    but the address app/static was not made when the server started, and it answers with its page (200, text/html).
    The data URIs are used then, not images that never come."""
    asked = []

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_HEAD(self):
            asked.append(self.path)
            kind = "image/svg+xml" if self.path.endswith(".svg") else "image/webp"
            self.send_response(200)
            self.send_header("Content-Type", kind if answers == "images" else "text/html; charset=utf-8")
            self.end_headers()

        def log_message(self, *a):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_port
    if answers != "no server":
        threading.Thread(target=server.serve_forever, daemon=True).start()
    else:
        server.server_close()
    options = {"server.enableStaticServing": True, "server.address": "localhost", "server.port": port,
               "server.baseUrlPath": base}
    monkeypatch.setattr(logo.st, "get_option", options.get)
    try:
        assert logo.static_on() is want and logo.static_on() is want
        assert ("app/static/globe_spin.webp" in logo._read("spinner.css", logo.static_on())) is want
    finally:
        if answers != "no server":
            server.shutdown()
            server.server_close()
    root = f"/{base}/app/static/" if base else "/app/static/"
    assert asked == {"images": [root + "globe_spin.webp", root + "globe_still.svg"],
                     "the page": [root + "globe_spin.webp"], "no server": []}[answers]     # once, not on every run


def test_the_documents_know_the_logo():
    """BRAND.md names the tab's icon and the one green that is allowed; the README's table lists the logo's files."""
    brand_md = (ROOT / "assets" / "brand" / "BRAND.md").read_text(encoding="utf-8")
    assert "app/logo/icon/oced_32.png" in brand_md and "favicon" not in next(
        ln for ln in brand_md.splitlines() if "oc_logo_shield.png" in ln)
    ml = make_logo()
    assert all(c in brand_md for c in (ml.YIELD_RAMP[0], ml.YIELD_RAMP[-1], ml.NAVY, ml.BLUE))
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    table = readme[readme.index("\n## Files\n"):readme.index("**Command line.**")]
    for f in ("app/logo.py", "app/logo/", "app/static/", "app/oced.ico", "app/make_shortcut.ps1"):
        assert f"`{f}`" in table, f


def test_the_config_serves_app_static_and_the_files_are_there():
    import tomllib
    with open(ROOT / ".streamlit" / "config.toml", "rb") as fh:
        server = tomllib.load(fh)["server"]
    assert server["enableStaticServing"] is True and server["address"] == "localhost"
    for f in IMAGES:
        assert (STATIC / f).is_file()
    import mimetypes
    assert mimetypes.guess_type("globe_turn.webp")[0] == "image/webp"
    assert mimetypes.guess_type("globe_still.svg")[0] == "image/svg+xml"


# ------------------------------------------------------------------------------------------------ in a browser
BROWSERS = [Path(os.environ.get(v, "")) / p for v in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")
            for p in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe")
            if os.environ.get(v)]
FRAME = """<!DOCTYPE html><html><body style="margin:0"><div data-testid="stApp" data-test-script-state="running">
<button id="under" style="position:fixed;inset:0">the page under it</button>%s</div><script>
const t0 = performance.now(), seen = [], s = document.querySelector(".oced-splash"),
      still = () => getComputedStyle(document.querySelector(".oced-sp-still")).display != "none";
setTimeout(() => document.querySelector("[data-testid=stApp]").setAttribute("data-test-script-state", "notRunning"), %d);
const timer = setInterval(() => {
  const c = getComputedStyle(s), shown = c.display != "none" && c.visibility == "visible" && +c.opacity > 0;
  const at = document.elementFromPoint(innerWidth / 2, innerHeight / 2);
  seen.push([shown, !!at && at.id == "under", s.classList.contains("oced-go")]);
  if (performance.now() - t0 > 4000) { clearInterval(timer); parent.postMessage({name: "%s", seen, still: still()}, "*"); }
}, 40);
</script></body></html>"""


def _in_a_browser(tmp_path, frames: dict, *flags) -> dict:
    """The frames in a headless browser with a profile of its own: {name: what each one saw}. The page posts it back
    to a small server on this computer; the browser is then closed."""
    exe = next((b for b in BROWSERS if b.is_file()), None)
    if exe is None:
        pytest.skip("no Edge or Chrome on this computer")
    got, ready = {}, threading.Event()
    page = ("<!DOCTYPE html><html><body><script>const all = {}; onmessage = e => { all[e.data.name] = e.data; "
            f"if (Object.keys(all).length == {len(frames)}) fetch('/seen', {{method: 'POST', body: JSON.stringify(all)}}) }};"
            "</script>" + "".join(f'<iframe src="/{n}" width="400" height="300"></iframe>' for n in frames))

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = page if self.path == "/" else frames.get(self.path[1:], "")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(body.encode("utf-8"))

        def do_POST(self):
            got.update(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(204)
            self.end_headers()
            ready.set()

        def log_message(self, *a):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    browser = subprocess.Popen([str(exe), "--headless=new", "--disable-gpu", "--no-first-run", "--disable-extensions",
                                f"--user-data-dir={tmp_path / 'profile'}", *flags,
                                f"http://127.0.0.1:{server.server_port}/"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        assert ready.wait(90), "the browser did not answer"
    finally:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(browser.pid), "/T", "/F"], capture_output=True)
        browser.kill()
        browser.wait(30)
        server.shutdown()
        server.server_close()
    return got


@pytest.mark.parametrize("reduced", [False, True])
def test_the_splash_in_a_browser(logo, tmp_path, reduced):
    """In a real page: it leaves when the page is drawn; past its time limit it never comes back, however late the
    page is; a slow page is waited for; with no script it leaves at the limit; while it shows the click is its own, and the page's after that."""
    splash = logo._read("splash.html", False)
    assert "oced-out 10.5s" in splash and "animation-duration:30.5s" in splash
    limit = lambda s, on: splash.replace("oced-out 10.5s", f"oced-out {s}s").replace("duration:30.5s", f"duration:{on}s")
    go = logo.GO.format(ms=300)
    frames = {"drawn": FRAME % (limit(60, 60) + go, 600, "drawn"), "late": FRAME % (limit(1, 1) + go, 2000, "late"),
              "slow": FRAME % (limit(1, 60) + go, 2000, "slow"), "noscript": FRAME % (limit(1, 60), 600, "noscript")}
    seen = _in_a_browser(tmp_path, frames, *(["--force-prefers-reduced-motion"] if reduced else []))
    for name in frames:
        shown, under, went = zip(*seen[name]["seen"])
        assert seen[name]["still"] is reduced, name
        assert shown[0] and not shown[-1], name
        gone = shown.index(False)
        assert not any(shown[gone:]), (name, "it came back")
        assert not any(under[:gone]) and all(under[gone + 1:]), (name, "clicks")
        assert any(went) is (name in ("drawn", "slow")), name


# ------------------------------------------------------------------------------------------------ the app around it
def test_the_app_draws_the_splash_before_the_imports_that_take_seconds():
    """The first start reads numpy, pandas and the engine: the splash is on the page before them, right after the
    page's CSS, and st.set_page_config is still the first st command."""
    body = ast.parse((APP / "oced.py").read_text(encoding="utf-8")).body[1:]              # without the docstring
    code = [ast.unparse(node) for node in body]
    at = lambda text: next(k for k, c in enumerate(code) if text in c)
    page, css, splash = at("st.set_page_config("), at("brand.inject()"), at("logo.inject(splash=True)")
    assert at("import logo") < page < css and splash == css + 1 and code[splash].startswith("with st.empty():")
    early = "\n".join(code[:splash])
    assert not re.search(r"\b(numpy|pandas|engine|replay_view|pydeck|geopandas|matplotlib)\b", early), early
    assert min(at("import numpy"), at("import pandas"), at("import replay_view"), at("from engine import run")) > splash
    assert not re.search(r"\bst\.", "\n".join(code[:page]))


def test_the_page_icon_is_the_globe_and_the_shield_without_it(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(APP))
    import brand
    brand.page_icon.cache_clear()
    try:
        assert brand.page_icon() == brand.GLOBE_ICON and os.path.isfile(brand.GLOBE_ICON)
        assert Path(brand.GLOBE_ICON) == LOGO / "icon" / "oced_32.png"
        monkeypatch.setattr(brand, "GLOBE_ICON", str(tmp_path / "none.png"))
        brand.page_icon.cache_clear()
        icon = brand.page_icon()
        assert isinstance(icon, Image.Image) and icon.width == icon.height       # the shield mark, as before 0.4.10
    finally:
        brand.page_icon.cache_clear()


def _bat_code(name):
    text = (ROOT / name).read_text(encoding="utf-8")
    return [ln for ln in text.splitlines() if ln.strip() and not ln.strip().lower().startswith("rem")]


def test_the_launcher_opens_the_starting_page_then_the_app_headless():
    code = _bat_code("run_oced.bat")
    runs = [ln for ln in code if "streamlit run" in ln]
    assert len(runs) == 2
    assert all("--server.address localhost" in ln and "--server.showEmailPrompt false" in ln for ln in runs)
    head, plain = runs
    assert "--server.headless true" in head and "--server.headless" not in plain   # without the page: as before
    text = "\n".join(code)
    assert r'set "OCED_APP=%~dp0app"' in text and r'if exist "%OCED_APP%\logo\starting.html"' in text
    assert r'set "OCED_START=%TEMP%\oced_starting.html"' in text
    assert "Replace('__PORT__', '8502')" in text and 'start "" "%OCED_START%"' in text
    assert 'if not "%OCED_PAGE%"=="ok" goto plain' in text
    # cmd takes '/?' anywhere on a rem line as a request for help, and the script then stops with a parse error
    assert "/?" not in (ROOT / "run_oced.bat").read_text(encoding="utf-8")
    # the dry run of the tests stops before any of it
    assert text.index('if not "%OCED_DRY_RUN%"=="1" goto start') < text.index("OCED_APP")


# Windows PowerShell, cmd and the shortcuts of Windows; every folder here is a scratch one, never the user's desktop
windows = pytest.mark.skipif(os.name != "nt", reason="Windows only")


@windows
@pytest.mark.parametrize("missing", [None, "globe_turn.webp"])
def test_the_launcher_writes_the_starting_page_with_its_images(tmp_path, missing):
    """The start block of run_oced.bat in a scratch folder, its browser and Streamlit lines only written out: the page
    has the port and both images inside; without an image the app starts as before."""
    text = (ROOT / "run_oced.bat").read_text(encoding="utf-8")
    block = text[text.index("\n:start\n") + 1:text.index("\n:nopackages\n")].replace("pause\n", "")
    block = block.replace('start "" ', "echo OPENS ").replace("%PY% -m", "echo RUNS")
    home, temp = tmp_path / "OCED (here) [1]", tmp_path / "a temp"
    for d in (home / "app" / "logo", home / "app" / "static", temp):
        d.mkdir(parents=True)
    shutil.copy(LOGO / "starting.html", home / "app" / "logo")
    for f in IMAGES:
        if f != missing:
            shutil.copy(STATIC / f, home / "app" / "static")
    (home / "start.bat").write_text("@echo off\nsetlocal\n" + block, encoding="ascii", newline="\r\n")
    r = subprocess.run(["cmd", "/d", "/c", ".\\start.bat"], cwd=home, capture_output=True, text=True, timeout=120,
                       env=dict(os.environ, TEMP=str(temp), TMP=str(temp)))
    out, page = r.stdout.splitlines(), temp / "oced_starting.html"
    assert r.returncode == 0 and not r.stderr, r.stderr
    if missing:
        assert not page.exists() and len(out) == 1 and "RUNS" in out[0] and "headless" not in out[0]
        return
    assert len(out) == 2 and out[0] == f'OPENS "{page}"' and out[1].endswith("--server.headless true")
    html_ = page.read_text(encoding="utf-8")
    assert uris(html_) == images("globe_turn.webp", "globe_still.svg")
    assert not re.search(r"__[A-Z]+__", html_) and '"http://localhost:8502/"' in html_
    bare = re.sub(r'src="data:[^"]+"', "", html_).replace("8502", "__PORT__").replace("\r\n", "\n")
    assert bare == re.sub(r'src="__[A-Z]+__"', "", _text(LOGO / "starting.html"))


def test_the_updater_brings_the_shortcut_script():
    """atualizar_oced.bat, the one already installed in older copies too, copies these folders and root files only
    (its lists did not change since 0.4.9): the script has to be in one of them, and the documents name it there."""
    bat = (ROOT / "atualizar_oced.bat").read_text(encoding="utf-8")
    assert 'set "DIRS=app engine docs assets .streamlit tests"' in bat
    assert (APP / "make_shortcut.ps1").is_file() and not (ROOT / "make_shortcut.ps1").exists()
    if (ROOT / ".git").exists():                          # a clone; the updater does not bring .gitignore
        assert "!app/make_shortcut.ps1" in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    for f in ("README.md", "INSTALAR.txt", "docs/DEVELOPING.md", "app/make_shortcut.ps1"):
        text = (ROOT / f).read_text(encoding="utf-8")
        assert "make_shortcut.ps1" in text, f
        assert not re.findall(r"(?<!app/)(?<!app\\)make_shortcut\.ps1", text), f
        if f in ("README.md", "INSTALAR.txt", "app/make_shortcut.ps1"):
            assert r"-ExecutionPolicy Bypass -File app\make_shortcut.ps1" in text, f


def _ps(command: str, **env) -> str:
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", command],
                       capture_output=True, text=True, timeout=120, env=dict(os.environ, **env))
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def _links(desk: Path) -> dict:
    """{name: [target, icon, description]} of the shortcuts of a folder."""
    out = _ps("$w = New-Object -ComObject WScript.Shell; Get-ChildItem -LiteralPath $env:DESK -Filter *.lnk | "
              "ForEach-Object { $s = $w.CreateShortcut($_.FullName); "
              "$_.BaseName + '|' + $s.TargetPath + '|' + $s.IconLocation + '|' + $s.Description }", DESK=str(desk))
    return {ln.split("|")[0]: ln.split("|")[1:] for ln in out.splitlines()}


@pytest.fixture
def folder(tmp_path):
    """A small OCED folder (with a space in its name) and a scratch desktop."""
    home, desk = tmp_path / "OCED here", tmp_path / "desk top"
    (home / "app").mkdir(parents=True)
    desk.mkdir()
    for f in ("make_shortcut.ps1", "oced.ico"):
        shutil.copy(APP / f, home / "app" / f)
    (home / "run_oced.bat").write_text("@echo off\n", encoding="ascii")
    return home, desk


def _make_shortcut(home: Path, desk: Path) -> str:
    return _ps("& $env:PS1 -Desktop $env:DESK", PS1=str(home / "app" / "make_shortcut.ps1"), DESK=str(desk))


@windows
def test_the_shortcut_is_made_once_with_the_globe_icon(folder):
    home, desk = folder
    for _ in range(2):                                          # a second run finds the first one's
        assert "Desktop icon" in _make_shortcut(home, desk)
        links = _links(desk)
        assert list(links) == ["OCED - Olds College Extract Data"]
        target, icon, about = links["OCED - Olds College Extract Data"]
        assert Path(target) == home / "run_oced.bat" and icon == f"{home / 'app' / 'oced.ico'},0" and "OCED" in about


@windows
def test_a_shortcut_to_this_folder_keeps_its_name_and_gets_the_icon(folder):
    """An OCED shortcut made earlier under another name: no second icon beside it; one that starts something else is
    not touched."""
    home, desk = folder
    _ps("$w = New-Object -ComObject WScript.Shell; "
        "$s = $w.CreateShortcut($env:DESK + '\\My machines.lnk'); $s.TargetPath = $env:BAT.ToUpper(); "
        "$s.IconLocation = 'C:\\Windows\\explorer.exe,0'; $s.Description = 'mine'; $s.Save(); "
        "$s = $w.CreateShortcut($env:DESK + '\\Other.lnk'); $s.TargetPath = 'C:\\Windows\\notepad.exe'; $s.Save()",
        DESK=str(desk), BAT=str(home / "run_oced.bat"))
    other = _links(desk)["Other"]
    assert "already there" in _make_shortcut(home, desk)
    links = _links(desk)
    assert sorted(links) == ["My machines", "Other"] and links["Other"] == other
    target, icon, about = links["My machines"]
    assert target.lower() == str(home / "run_oced.bat").lower() and about == "mine"
    assert icon == f"{home / 'app' / 'oced.ico'},0"
