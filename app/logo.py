# -*- coding: utf-8 -*-
"""OCED's logo in the app: a small farm planet turning slowly, a tractor with a planter laying blue trial plots round
it and a combine behind leaving the yield map (red to green, as yield maps are drawn).

    import logo                       # from app/oced.py (Streamlit puts app/ on sys.path)

    with st.empty():                  # one place on every run: the splash in it on the first run of a session only
        logo.inject(splash=True)      # every run, right after brand.inject()
    st.html(logo.wait_html(120) or "")   # the turning globe for a long wait (None when its file is missing)

inject() puts the turning globe in place of the icon of Streamlit's spinners (st.spinner 40 px, the cache spinners 32
px, a running st.status 28 px: done and failed keep Streamlit's icons) on every run and, with splash=True, shows the
splash once in a browser session: the globe, the word OCED and the version over the page until the page under it is
drawn (the script is done) and at least SHOW_MS; at most about 30 s, or 10 s when its script does not run (the CSS of
splash.html, which needs none). Once gone it stays away (the class oced-splash-over on the page). While it shows it
takes the clicks: the page under it cannot be seen. After run_oced.bat's starting page (?oced=start) the splash starts
with everything shown, so the globe carries on from it.

The assets are made by app/logo/make_logo.py (synthetic maps from fixed seeds): the pages and the CSS in app/logo
(splash.html, spinner.css, starting.html), the images in app/static (globe_turn.webp, globe_spin.webp,
globe_still.svg). The pages and the CSS hold marks (MARKS) where the images go, so each image is kept once. When
Streamlit serves app/static (.streamlit/config.toml server.enableStaticServing, read when the app starts from the
project folder, as run_oced.bat starts it), the marks become its addresses (app/static/..., kept by the browser): the
CSS written on every run is then about 1 KB and the splash about 6 KB. When it does not (the option off, or the files
put under an app that was already running: static_on asks the server), they become data URIs made from the files (about
0.4 MB and 3 MB). starting.html opens before the server runs: run_oced.bat puts its data URIs in.

Every step is in try/except: a missing or unreadable asset never stops the app (Streamlit's own spinner, no splash).
The colours are the Olds College blues and neutrals; the only green is in the yield map of the logo itself.
"""
from __future__ import annotations

import base64
import functools
import html as _html
import http.client
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parent
HERE = APP_DIR / "logo"                     # splash.html, spinner.css, starting.html, icon/, make_logo.py
STATIC = APP_DIR / "static"                 # globe_turn.webp, globe_spin.webp, globe_still.svg (served at app/static/)
ICON = HERE / "icon" / "oced_32.png"        # the browser tab draws its icon at 16 to 32 px
ICO = APP_DIR / "oced.ico"                  # every size in one Windows icon: the desktop shortcut's
TURN, SPIN, STILL = "globe_turn.webp", "globe_spin.webp", "globe_still.svg"
COOKIE = "oced_splash"                      # set when the splash was shown: a cookie of the browser session (no end date)
START = "oced"                              # ?oced=start: run_oced.bat's starting page showed the globe while the app started
SHOWN = "_oced_splash_done"                 # in st.session_state: this session of the app is past its splash
SHOW_MS = {"full": 4000, "hand": 300}       # the splash shows at least this long (the full one: it comes in, then holds)
# the glow round the globe, put behind each WebP (the WebPs carry none): make_logo.GLOW_CSS
GLOW_CSS = "radial-gradient(closest-side,rgba(0,156,222,.55) 86.21%,rgba(0,156,222,0) 100%)"
# the splash goes when the page under it is drawn (the script is done) and it has shown at least {ms}: the class
# oced-go, which fades it. When its time limit (the length of its own animation, longer with oced-splash-on) has come
# first, it is fading or gone already: oced-go would show it again, so it is only put away. Either way the class
# oced-splash-over then keeps it off this page.
# No '<' followed by a letter, a digit, '/' or '!' in a script here: st.html then drops the whole script in the browser
GO = ("<script>(function(){{var t0=Date.now();"
      "function end(ms){{setTimeout(function(){{document.documentElement.classList.add('oced-splash-over')}},ms)}}"
      "function go(){{var s=document.querySelector('.oced-splash');if(!s)return;"
      "var c=getComputedStyle(s),t=Date.now()-t0;"
      "if(c.visibility==='hidden'||1>+c.opacity)return end(600);"
      "s.classList.add('oced-splash-on');if(t>=parseFloat(c.animationDuration)*1000)return end(0);"
      "var a=document.querySelector('[data-testid=stApp]'),done=a&&a.getAttribute('data-test-script-state')"
      "==='notRunning';if(done&&t>={ms}){{s.classList.add('oced-go');return end(1000)}}setTimeout(go,120)}}"
      "setTimeout(go,120)}})();</script>")
# the cookie is set by a script; the element that carries it takes no room on the page
SET_COOKIE = ('<div class="oced-cookie"></div><style>[data-testid="stElementContainer"]:has(.oced-cookie)'
              '{position:absolute;width:0;height:0;margin:0}</style>'
              f'<script>document.cookie = "{COOKIE}=1; path=/; SameSite=Lax";</script>')
MARKS = {"__TURN__": TURN, "__SPIN__": SPIN, "__STILL__": STILL}      # make_logo.MARKS: where the images go


def _version() -> str:
    try:
        import brand
        return str(brand.VERSION)
    except Exception:
        return ""


@functools.cache
def _served() -> bool:
    """True when this server answers with the images of app/static, asked once of the server itself. The option alone
    does not say it: Streamlit adds the address when it starts, but reads config.toml again while it runs, so an
    update under a running app turns the option on and the address still gives Streamlit's page."""
    try:
        opt = st.get_option
        host = opt("server.address") or "localhost"
        host = "127.0.0.1" if host in ("localhost", "0.0.0.0") else host      # localhost by name can cost seconds
        base = (opt("server.baseUrlPath") or "").strip("/")
        web = http.client.HTTPConnection(host, int(opt("server.port")), timeout=3)
        try:
            for name, mime in ((SPIN, "image/webp"), (STILL, "image/svg+xml")):
                web.request("HEAD", (f"/{base}" if base else "") + f"/app/static/{name}")
                answer = web.getresponse()
                answer.read()
                if answer.status != 200 or not (answer.getheader("Content-Type") or "").startswith(mime):
                    return False
            return True
        finally:
            web.close()
    except Exception:
        return False


def static_on() -> bool:
    """True when the three images are there and this server serves app/static."""
    try:
        if not st.get_option("server.enableStaticServing"):
            return False
    except Exception:
        return False
    return all((STATIC / f).is_file() for f in (TURN, SPIN, STILL)) and _served()


def static_url(name: str) -> str:
    """The address of an image of app/static, relative to the page (so a base URL path is kept), with the version
    as a query: the browser keeps the file, and takes the new one after an update."""
    v = _version()
    return f"app/static/{name}" + (f"?v={v}" if v else "")


@functools.cache
def _read(name: str, static: bool = False) -> str:
    """An asset of app/logo as text with its images put in: the addresses of app/static (static=True), or data URIs."""
    text = (HERE / name).read_text(encoding="utf-8")
    for mark, f in MARKS.items():
        if mark in text:
            text = text.replace(mark, static_url(f) if static else _data_uri(f))
    return text


@functools.cache
def _data_uri(name: str) -> str:
    mime = "image/webp" if name.endswith(".webp") else "image/svg+xml"
    return f"data:{mime};base64," + base64.b64encode((STATIC / name).read_bytes()).decode("ascii")


def _uri(name: str) -> str:
    return static_url(name) if static_on() else _data_uri(name)


def wait_html(size: int = 120) -> str | None:
    """The turning globe as an image of `size` px, for a long wait (st.html); the still pose with reduced motion.
    None when its files are missing: the app then shows its own wait."""
    try:
        turn, still = _uri(TURN), _uri(STILL)
    except Exception:
        return None
    s = int(size)
    return (f'<span class="oced-wait" style="display:inline-block;width:{s}px;height:{s}px;line-height:0">'
            f'<img class="oced-wait-turn" src="{turn}" width="{s}" height="{s}" alt="" style="background:{GLOW_CSS}">'
            f'<img class="oced-wait-still" src="{still}" width="{s}" height="{s}" alt="" style="display:none"></span>'
            '<style>@media (prefers-reduced-motion:reduce){.oced-wait .oced-wait-turn{display:none}'
            '.oced-wait .oced-wait-still{display:inline!important}}</style>')


def _splash_now() -> str | None:
    """"full": show the splash. "hand": show it with everything shown (run_oced.bat's starting page showed the
    turning globe while the server started: the splash carries it on until the page is drawn). None: nothing to do.
    The splash comes on the first page load of a browser session: not again in this session of the app, not on a
    reload, in a second tab or when OCED is started again with the browser still open (the cookie). The address loses
    its ?oced=start either way."""
    ss = st.session_state
    if ss.get(SHOWN):
        return None
    ss[SHOWN] = True
    now = "full"
    try:
        if st.query_params.get(START) == "start":
            now = "hand"
            del st.query_params[START]
    except Exception:
        pass
    try:
        if st.context.cookies.get(COOKIE) == "1":
            return None
    except Exception:
        pass
    return now


def inject(splash: bool = False) -> None:
    """The waiting globe, for this run: call it on every run, at the top of the page. With splash=True, also the
    splash when the app opens (once in a browser session). If an asset can not be read, nothing else changes."""
    static = static_on()
    try:
        st.html("<style>" + _read("spinner.css", static) + "</style>")
    except Exception:
        pass
    if not splash:
        return
    try:
        now = _splash_now()
        if now is not None:
            page = _read("splash.html", static).replace("__VERSION__", _html.escape(_version()))
            if now == "hand":
                page = page.replace('class="oced-splash"', 'class="oced-splash oced-hand"', 1)
            st.html(page + GO.format(ms=SHOW_MS[now]) + SET_COOKIE, unsafe_allow_javascript=True)
    except Exception:
        pass
