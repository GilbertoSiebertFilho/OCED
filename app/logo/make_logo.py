"""OCED logo: a small farm planet turning slowly west to east. A tractor with a planter drives round it, one pass
after another from the top down, laying trial plots; a combine follows on the same pass, harvests them and leaves the
yield map. Plots and yield lie on the ground and turn with it. Writes every asset of the logo.

python -X utf8 -I -B app/logo/make_logo.py [OUT_FOLDER [--preview]] [--version X.Y.Z]
    with no folder: the assets go where OCED reads them (about 2 minutes: every frame is drawn): the pages and the CSS
    next to this script (app/logo), the images of the globe to app/static (served by Streamlit at app/static/...,
    .streamlit/config.toml enableStaticServing) and the Windows icon to app/oced.ico. With a folder: everything in that
    folder (with --preview also the review page and the phone previews, next to it). The output is the same, byte for
    byte, run after run.

Writes:
  in app/static (with a folder: in it):
  globe_turn.webp          the turning globe at work, animated WebP, ANIM_PX px with transparency: the splash, the
                           starting page and the waiting views (an <img>)
  globe_spin.webp          the same at SPIN_PX2 px (shown at 40 / 32 px): the spinners (a CSS background-image)
  globe_still.svg          the still pose (prefers-reduced-motion; no animation at all): a frame of the turning globe
  globe_turn.svg           with --preview only: the older vector file, the globe standing still and the machines
                           lapping (CSS transform and opacity only); not used by the app
  in app/logo (with a folder: in it):
  splash.html              the splash, given to st.html by app/logo.py (CSS only; logo.py fills in __VERSION__ from
                           brand.VERSION)
  spinner.css              the CSS that puts the turning globe in place of Streamlit's spinner icon
  starting.html            the page run_oced.bat shows while the server starts (it fills in __PORT__)
                           The two pages and the CSS name the images by the marks __TURN__, __SPIN__ and __STILL__, so each
                           image is in the repository once: app/logo.py puts the address in app/static there (or a data
                           URI, when the server does not serve app/static), run_oced.bat data URIs
  icon/oced_<n>.png        the icon (the still pose) at 16, 20, 24, 32, 40, 48, 64, 128 and 256 px (oced_32.png: the tab)
  oced.ico                 all the sizes in one Windows icon (the desktop shortcut's)
  with --preview: preview.html (next to the out folder: every asset on light and navy, at several sizes) and, in
  motion/: globe_turning.gif (GIF_PX px on navy, the phone preview), globe_turning.webp (the same as WebP) and
  check_turn.png (the check frames)

How it moves: the machines drive on the screen exactly as on the standing globe (they cross the side in view at
SPEED, fade at the outline, go round the back in BACK seconds and come out on the next pass, below); the ground turns
under them at OMEGA (ROT_LOOP degrees a loop), so their speed over the ground is SPEED - OMEGA. The passes are BANDS
of latitude cut into columns of COL degrees on the ground; a column the planter's tool line crosses in view gets its
plots then, its yield cells when the combine's does (TAU later); every other column is worked out of sight, behind the
globe (see paint_times), so the whole ring is done and nothing appears in view away from a tool line. After the last
pass the full map stays HOLD seconds, fades, and the loop starts again on bare soil. A true turn changes the projected
shape of every field and cell, which no CSS animation of transform or opacity can do (and Safari does not animate
`d`), so the turning globe is drawn frame by frame here with Pillow (render_frame) and packed as animated WebP. The
loop joins with no jump: the map is gone at the end and the fields repeat every ROT_LOOP degrees.

All maps are synthetic: smooth random fields from a fixed seed. No real data, no grower, no field. Needs only numpy and
Pillow (with WebP, as the standard wheels have). The Olds College blues (navy #00358E, light blue #009CDE), except the
yield map, which goes red to green as yield maps do (the owner's choice).
"""
from __future__ import annotations

import functools
import html
import io
import math
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# ------------------------------------------------------------------ the scene (change it here)
R = 100.0                     # radius of the globe, SVG units (the view box is VB around it)
VB = 116.0                    # half side of the view box: the globe and its glow
TILT = 24.0                   # the eye is this many degrees above the globe's equator
BANDS = [(50.0, 32.0), (32.0, 14.0), (14.0, -4.0), (-4.0, -22.0), (-22.0, -40.0)]   # the 5 passes (north edge, south edge), worked top down
SPEED = 55.0                  # degrees a second the machines drive on the side in view
BACK = 0.4                    # seconds they take round the back of the globe, out of sight, to the next pass
GAP = 60.0                    # degrees of longitude the combine keeps behind the planter
COL = 4.0                     # degrees of longitude of a column: what the machines lay down at once
PLOT_LEN, PLOT_ROWS = 20.0, 2 # a plot: 20 degrees of the pass long, half the pass wide
CELL_ROWS = 4                 # yield cells across the pass (a cell: COL long, a quarter of the pass wide)
PLOT_OFF = [0.0, 12.0, 4.0, 16.0, 8.0]   # where the plots of each pass start, degrees (multiples of COL)
HOLD, FADE, BLANK = 0.8, 0.7, 1.0  # after the last pass: the map stays, fades, the bare globe waits (BLANK >= the lag)
POP = 0.12                    # seconds a column takes to come in
M_STEP = 6.0                  # degrees between two keyframes of the machines
M_EDGE, M_FADE = 3.0, 7.0     # the machines leave the view this far (degrees) from the globe's outline, fading over M_FADE
STILL_AT = 35.0               # the still pose: the planter this far east of the eye on the last pass
ROT_LOOP = 120.0              # degrees the globe turns, west to east, in one loop (3 loops = one turn, about 71 s);
                              # the fields round the passes repeat every ROT_LOOP degrees, so the loop joins with no jump
FPS = 10                      # frames a second of the raster animations (one loop = LOOP * FPS frames)
ANIM_PX, SPIN_PX2, GIF_PX = 384, 80, 300   # splash / starting page, spinner (40 px shown, 2x), the phone preview GIF
FRAME_SS = 4                  # the frames are drawn this many times larger, then scaled down (antialiasing)
# the fields around the passes, never worked: (south edge, north edge, width of a field, where the first one starts)
RINGS = [(50.0, 62.0, 30.0, 15.0), (-55.0, -40.0, 30.0, 7.5), (-70.0, -55.0, 30.0, 22.5)]
CAP = 62.0                    # above this latitude: the cap, rows only

# colours: the Olds College blues; the land in warm neutral tans; the machines white and grey with blue accents
NAVY, BLUE = "#00358E", "#009CDE"
YIELD_RAMP = ["#D7301F", "#FC8D59", "#FEE08B", "#91CF60", "#1A9850"]   # low to high yield: red to green, as yield maps are drawn (the owner's choice)
YIELD_Q = 15                                                          # the yield cells use 15 steps of that ramp
RATES = ["#E3F2FB", "#8FD0F0", "#009CDE", "#1F5FA8"]                 # seed rates, low to high (pale to deep blue)
PLOT_EDGE = "#46566E"
FIELDS = ["#E9DDBE", "#D9C7A2", "#E2D2B0", "#CDB894", "#EFE6CF", "#D3C0A0"]   # standing wheat, stubble, soil ...
CAP_FILL = "#E4D6B6"
SOIL, SOIL_ROW = "#A98B69", "#8A6D4F"                               # the passes before the planter: the seedbed
ROW = "#6E5536"
BODY, BODY2, DARK, GLASS, GRAIN, RIM = "#F7F9FC", "#B6C2D4", "#1B2638", "#0B2A5E", "#E8D7A4", "#0A1A3A"
INK = "#FFFFFF"
SPLASH_BG = f"radial-gradient(900px 620px at 50% 42%, #0A4FB8 0%, {NAVY} 38%, #00266B 72%, #001A4D 100%)"

NAME, LONG = "OCED", "Olds College Extract Data"
# what the pages and the CSS hold in place of the images; app/logo.py and run_oced.bat put the images there
MARKS = {"__TURN__": "globe_turn.webp", "__SPIN__": "globe_spin.webp", "__STILL__": "globe_still.svg"}
VERSION_FALLBACK = "0.4.10"


# ------------------------------------------------------------------ small helpers
def n(x, d=1):
    """A number for SVG, short (d decimals)."""
    s = f"{x:.{d}f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "", "-") else s


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgbhex(c):
    return "#" + "".join(f"{int(round(v)):02x}" for v in c)


def ramp(stops, t):
    """The colour along the stops at t in [0, 1], as hex."""
    t = min(max(float(t), 0.0), 1.0) * (len(stops) - 1)
    i = min(int(t), len(stops) - 2)
    f = t - i
    a, b = np.array(hexrgb(stops[i]), float), np.array(hexrgb(stops[i + 1]), float)
    return rgbhex(a * (1 - f) + b * f)


def wrap(a):
    """An angle in [-180, 180)."""
    return (a + 180.0) % 360.0 - 180.0


# ------------------------------------------------------------------ the sphere seen from above
def proj(lam, phi):
    """(x, y) on the screen (y down) of the point at longitude lam from the eye and latitude phi (degrees)."""
    l, p, t = math.radians(lam), math.radians(phi), math.radians(TILT)
    x, y, z = math.cos(p) * math.sin(l), math.sin(p), math.cos(p) * math.cos(l)
    return R * x, -R * (y * math.cos(t) - z * math.sin(t))


def horizon(phi):
    """How far from the eye's meridian (degrees of longitude) the latitude phi stays in view: 180 all round, 0 not
    at all."""
    v = -math.tan(math.radians(phi)) * math.tan(math.radians(TILT))
    if v <= -1:
        return 180.0
    if v >= 1:
        return 0.0
    return math.degrees(math.acos(v))


def meridian_horizon(lam):
    """The latitude where the meridian lam goes out of view: the meridian is in view north of it."""
    return math.degrees(math.atan2(-math.cos(math.radians(lam)), math.tan(math.radians(TILT))))


def on_screen(lam, phi, window, south, north):
    """The point (lam, phi) of a panel (latitudes south to north), brought inside the window (screen longitudes),
    then, when it is out of view, onto the globe's outline: north along its meridian while that stays in the panel,
    else along the panel's north edge to the horizon. A panel partly in view is so cut along the outline."""
    lam = min(max(lam, window[0]), window[1])
    pm = meridian_horizon(lam)
    if phi >= pm:
        return proj(lam, phi)
    if pm <= north:
        return proj(lam, pm)
    h = horizon(north)
    if h <= 0:
        return proj(0.0, TILT - 90.0)
    return proj(min(max(math.copysign(h, lam), window[0]), window[1]), north)


def panel(u, width, south, north, m, window):
    """The outline of a panel of the surface whose west edge is at screen longitude u: m points along its north
    edge, m back along its south edge, the part outside the window or out of view folded onto its edge."""
    ls = [u + width * i / (m - 1) for i in range(m)]
    return ([on_screen(l, north, window, south, north) for l in ls]
            + [on_screen(l, south, window, south, north) for l in reversed(ls)])


def path_d(pts, d=1):
    return "M" + "L".join(f"{n(x, d)},{n(y, d)}" for x, y in pts) + "Z"


def path_rel(pts, close=True, d=1):
    """Path data with relative steps (smaller): M x,y l dx,dy ... [z]."""
    f = 10 ** d
    q = [(round(x * f), round(y * f)) for x, y in pts]
    num = lambda v: n(v / f, d).replace("0.", ".", 1) if abs(v) < f and v != 0 else n(v / f, d)
    out, prev = f"M{num(q[0][0])},{num(q[0][1])}", ""
    steps = []
    px, py = q[0]
    for x, y in q[1:]:
        if (x, y) == (px, py):
            continue
        steps += [x - px, y - py]
        px, py = x, y
    if steps:
        out += "l"
        for v in steps:
            s = num(v)
            if prev and not s.startswith("-") and not (s.startswith(".") and "." in prev):
                out += ","
            out += s
            prev = s
    return out + ("z" if close else "")


def area(pts):
    return 0.5 * abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1])))


# ------------------------------------------------------------------ timing: one loop of the passes
# Each lap: the machines cross the side in view at SPEED, then go round behind the globe in BACK seconds and come out
# on the next pass, below. The combine runs the planter's path TAU seconds late (GAP degrees behind it in view).
TAU = GAP / SPEED                         # seconds the combine is behind the planter


def mid(b):
    return (BANDS[b][0] + BANDS[b][1]) / 2


def width(b):
    return BANDS[b][0] - BANDS[b][1]


WIN = [horizon(nn) + 2.0 for nn, _ in BANDS]    # half the part of each pass worked in view (a little past its outline)
START = [0.0]                                   # when the planter enters each pass's part in view
for _b in range(1, len(BANDS)):
    START.append(START[-1] + 2 * WIN[_b - 1] / SPEED + BACK)
LAPS = [2 * WIN[b] / SPEED + BACK for b in range(len(BANDS))]   # seconds of each lap
LAM0 = -WIN[0]                                  # the planter starts just out of sight, west of the first pass


def t_at(lam, b):
    """Seconds after the start of the loop when the planter's tool line is at longitude lam on pass b (lam in the
    part of the pass in view, -WIN[b] .. WIN[b])."""
    assert -WIN[b] - 1e-6 <= lam <= WIN[b] + 1e-6, (lam, b)
    return START[b] + (lam + WIN[b]) / SPEED


def planter_at(t):
    """(pass, longitude) of the planter's tool line at t seconds of the loop; None behind the globe."""
    t %= LOOP
    for b in range(len(BANDS)):
        if START[b] <= t <= START[b] + 2 * WIN[b] / SPEED:
            return b, -WIN[b] + SPEED * (t - START[b])
    return None


T_DONE = t_at(WIN[-1], len(BANDS) - 1) + TAU    # the combine has left the last pass
T_FADE = T_DONE + HOLD                          # the finished map starts to fade
T_GONE = T_FADE + FADE                          # and is gone
LOOP = math.ceil((T_GONE + max(BLANK, TAU + .05)) * 10) / 10    # seconds of the whole loop
T_STILL = t_at(STILL_AT, len(BANDS) - 1)        # the still pose: the passes above done, the last half way
assert abs(LOOP * FPS - round(LOOP * FPS)) < 1e-9, "the loop must hold a whole number of frames"
OMEGA = ROT_LOOP / LOOP                         # degrees a second the globe turns (west to east)
TURN = 360.0 / OMEGA                            # seconds of one full turn


def rot_at(t):
    """How far the ground has turned east at t seconds: a point of the ground at longitude g is at screen longitude
    g + rot_at(t). At the still pose (T_STILL) the ground stands where the still globe shows it."""
    return OMEGA * (t - T_STILL)


def paint_times(lc, b):
    """When the column whose middle is at ground longitude lc on pass b gets its plots (tp) and its yield (ty), on
    the turning globe. The machines drive on the screen as on the still globe (the ground turns under them: their
    ground speed is SPEED - OMEGA). A column they cross in view is laid when the tool line (the planter's, the
    combine's TAU later) passes it. Every other column of the pass is laid out of sight, as the machine goes round
    the back: at the first moment, from when the machine comes onto the pass, that the column is behind the globe.
    So the ground coming round from the west is already worked, the ground the planter could not reach before it
    turned away east is worked once it is out of sight, the whole ring is done, and nothing ever appears in view
    away from a tool line."""
    w, vis = WIN[b], 2 * WIN[b] / SPEED
    g = lc - OMEGA * T_STILL                     # the column's screen longitude at t: g + OMEGA * t

    def cross(lag):
        s = START[b] + lag
        for k in (-2, -1, 0, 1, 2):
            t = (g + 360.0 * k + w + SPEED * s) / (SPEED - OMEGA)
            if s - 1e-9 <= t <= s + vis + 1e-9:
                return t
        return None

    def hidden_from(t0):
        s0 = wrap(lc + rot_at(t0))
        return t0 if abs(s0) > w else t0 + (w + .5 - s0) / OMEGA     # half a degree past the window, to be safe

    tp = cross(0.0)
    if tp is None:
        tp = hidden_from(max(0.0, START[b] - BACK))
    ty = cross(TAU)
    if ty is None:
        ty = hidden_from(max(0.0, START[b] + TAU - BACK))
    return tp, max(ty, tp)


def pct(t, d=3):
    return n(100.0 * t / LOOP, d)


def col_op(t_on, t):
    """How much a column laid at t_on shows at t (the yield: t minus the combine's lag)."""
    t %= LOOP
    if t < t_on:
        return 0.0
    if t < t_on + POP:
        return (t - t_on) / POP
    if t <= T_FADE:
        return 1.0
    if t < T_GONE:
        return 1.0 - (t - T_FADE) / FADE
    return 0.0


# ------------------------------------------------------------------ what is on the surface (synthetic)
def yield_field(seed=5):
    """A smooth yield surface over the passes (periodic in longitude)."""
    rng = np.random.default_rng(seed)
    lo, hi = BANDS[-1][1], BANDS[0][0]
    blobs = [(rng.uniform(0, 360), rng.uniform(lo - 4, hi + 4), rng.uniform(-1, 1), rng.uniform(5, 13),
              rng.uniform(3, 8)) for _ in range(110)]
    noise = rng.normal(0, 0.06, 4096)

    def f(lam, phi):
        z = noise[int((lam * 7.3 + phi * 131.0) * 10) % 4096]
        for cl, cp, a, sl, sp in blobs:
            dl = wrap(lam - cl)
            z += a * math.exp(-(dl * dl) / (2 * sl * sl) - ((phi - cp) ** 2) / (2 * sp * sp))
        return z
    return f


def plot_design(seed=11):
    """Seed-rate class of each plot (row, column) of a pass: every block of four plots along a row holds the four
    rates once, and no plot has the rate of the plot beside it in the other row."""
    rng = np.random.default_rng(seed)
    cols = int(round(360 / PLOT_LEN))
    while True:
        rows = [np.concatenate([rng.permutation(4) for _ in range(cols // 4 + 1)])[:cols] for _ in range(PLOT_ROWS)]
        ok = all(rows[0][k] != rows[1][k] for k in range(cols))
        ok = ok and all(r[k] != r[(k + 1) % cols] for r in rows for k in range(cols))
        if ok:
            return rows


def field_colours(seed=3):
    """The colour of each field of each ring, never the same as the field beside it. The colours repeat every
    ROT_LOOP degrees (the globe turns ROT_LOOP in one loop: the last frame then joins the first)."""
    rng = np.random.default_rng(seed)
    out = []
    for (_, _, w, _) in RINGS:
        k = int(round(ROT_LOOP / w))
        assert abs(k * w - ROT_LOOP) < 1e-9 and 360 % ROT_LOOP == 0, "a ring's fields must tile ROT_LOOP"
        while True:
            c = [int(v) for v in rng.integers(0, len(FIELDS), k)]
            if len(set(c)) == k and all(c[i] != c[(i + 1) % k] for i in range(k)):
                out.append([FIELDS[v] for v in c] * int(round(360 / ROT_LOOP)))
                break
    return out


YQ = [ramp(YIELD_RAMP, i / (YIELD_Q - 1)) for i in range(YIELD_Q)]


@functools.lru_cache(maxsize=1)
def ring_columns():
    """Every column of every pass, all the way round, on the ground (longitude lo of its west edge): the seed rate
    of each plot row, the yield class of each cell row, whether a plot starts at it, and when its plots and its yield
    are laid on the turning globe (tp, ty; see paint_times)."""
    yf = yield_field()
    out, zs, zseen = [], [], []
    for b, (north, south) in enumerate(BANDS):
        design = plot_design(11 + b)
        ch = (north - south) / CELL_ROWS
        for j in range(int(round(360 / COL))):
            lo = -180.0 + j * COL
            lc = lo + COL / 2
            off = (lo - PLOT_OFF[b]) % 360
            k = int((off + 1e-6) // PLOT_LEN)
            first = min(off % PLOT_LEN, PLOT_LEN - off % PLOT_LEN) < 1e-6
            rates = [int(design[r][k % len(design[r])]) for r in range(PLOT_ROWS)]
            cz = []
            seen = area(panel(lo, COL, south, north, 2, (-180.0, 180.0))) >= .05
            for r in range(CELL_ROWS):
                nn = north - r * ch
                rate = rates[min(PLOT_ROWS - 1, r * PLOT_ROWS // CELL_ROWS)] / 3
                zs.append(yf(lc, nn - ch / 2) + .35 * rate - .12 * rate ** 2)
                cz.append(len(zs) - 1)
                if seen and area(panel(lo, COL, nn - ch, nn, 2, (-180.0, 180.0))) >= .01:
                    zseen.append(zs[-1])
            tp, ty = paint_times(lc, b)
            out.append(dict(band=b, j=j, lo=lo, first=first, rates=rates, cz=cz, tp=tp, ty=ty))
    z = np.array(zs)
    zl, zh = np.percentile(zseen, 3), np.percentile(zseen, 97)    # the colour scale of the side seen at the still pose
    for c in out:
        c["q"] = [int(round(min(max((z[i] - zl) / (zh - zl), 0.0), 1.0) * (YIELD_Q - 1))) for i in c.pop("cz")]
    return out


def column_polys(c, u):
    """The screen polygons of the ring column c when its west edge is at screen longitude u: its plots, the plot
    edges, its yield cells (parts out of view folded onto the outline; tiny ones dropped)."""
    W = (-180.0, 180.0)
    north, south = BANDS[c["band"]]
    hw, ch = (north - south) / PLOT_ROWS, (north - south) / CELL_ROWS
    plots, edges, cells = [], [], []
    for r in range(PLOT_ROWS):
        nn = north - r * hw
        pts = panel(u, COL, nn - hw, nn, 2, W)
        if area(pts) < .01:
            continue
        plots.append((pts, c["rates"][r]))
        if r == 0:
            edges.append([pts[0], pts[1]])
        edges.append([pts[3], pts[2]])
        if c["first"]:
            edges.append([pts[0], pts[3]])
    for r in range(CELL_ROWS):
        nn = north - r * ch
        pts = panel(u, COL, nn - ch, nn, 2, W)
        if area(pts) < .01:
            continue
        cells.append((pts, c["q"][r]))
    return plots, edges, cells


@functools.lru_cache(maxsize=1)
def columns():
    """Every column of every pass that can be seen on the still globe (the ground as at T_STILL), as screen
    polygons: its plots (the planter lays them), the plot edges, its yield cells (the combine lays them over the
    plots); t_on: when the planter's tool line passes it on the globe standing still (the vector globe_turn.svg),
    tp / ty: when its plots / its yield are laid on the turning globe (the still pose and the icons)."""
    out = []
    for c in ring_columns():
        north, south = BANDS[c["band"]]
        if area(panel(c["lo"], COL, south, north, 2, (-180.0, 180.0))) < .05:
            continue
        plots, edges, cells = column_polys(c, c["lo"])
        out.append(dict(band=c["band"], lo=c["lo"], t_on=t_at(c["lo"] + COL / 2, c["band"]), tp=c["tp"], ty=c["ty"],
                        plots=plots, edges=edges, cells=cells))
    return out


# ------------------------------------------------------------------ static parts (the globe stands still)
def lat_arc(phi):
    """The part of the latitude circle phi in view, as SVG path data (an elliptical arc, or the whole ellipse)."""
    h = horizon(phi)
    if h <= 0:
        return ""
    cy = -R * math.sin(math.radians(phi)) * math.cos(math.radians(TILT))
    rx = R * math.cos(math.radians(phi))
    ry = rx * math.sin(math.radians(TILT))
    if h >= 180:
        return (f"M{n(-rx, 2)},{n(cy, 2)}A{n(rx, 2)},{n(ry, 2)} 0 1 0 {n(rx, 2)},{n(cy, 2)}"
                f"A{n(rx, 2)},{n(ry, 2)} 0 1 0 {n(-rx, 2)},{n(cy, 2)}")
    x1, y1 = proj(-h, phi)
    x2, y2 = proj(h, phi)
    return f"M{n(x1, 2)},{n(y1, 2)}A{n(rx, 2)},{n(ry, 2)} 0 {1 if h > 90 else 0} 0 {n(x2, 2)},{n(y2, 2)}"


def lat_points(phi, step=3.0):
    """The latitude circle phi in view, as points (for the icon)."""
    h = horizon(phi)
    if h <= 0:
        return []
    k = max(2, int(math.ceil(2 * h / step)))
    return [proj(-h + 2 * h * i / k, phi) for i in range(k + 1)]


def band_outline(band):
    s0, s1 = band
    return lat_points(s1, 2.0) + lat_points(s0, 2.0)[::-1]


BELT = (BANDS[-1][1], BANDS[0][0])        # all the passes together: the seedbed


def row_lats():
    """Latitudes of the rows of the fields (every 2.5 degrees), of the seedbed (8 rows a pass) and of the edges
    between the passes."""
    fields = [p for p in np.arange(-65.0, CAP, 2.5) if not (BELT[0] - 0.1 <= p <= BELT[1] + 0.1)]
    fields += list(np.arange(CAP + 4.0, 89.0, 4.0))
    seed = [p for nn, s in BANDS for p in np.arange(s + (nn - s) / 8, nn - 0.1, (nn - s) / 8)]
    edges = [s for _, s in BANDS[:-1]]
    return fields, seed, edges


def static_fields(rot=0.0):
    """The fields round the passes, as (points, colour), the ground turned rot degrees east."""
    out = []
    for (s, nn, w, off), cols in zip(RINGS, field_colours()):
        m = max(2, int(round(w / 10)) + 1)
        for j in range(int(round(360 / w))):
            pts = panel(wrap(off + j * w + rot), w, s, nn, m, (-180.0, 180.0))
            if area(pts) > .05:
                out.append((pts, cols[j]))
    return out


# ------------------------------------------------------------------ the machines, seen from above, generic
# Local units: the pass is 1 wide (y from -0.5, its north edge, to 0.5, its south edge), the machine heads +x (east),
# the tool line (the planter's row units, the combine's cutter bar) is x = 0.
def Rr(x, y, w, h, fill):
    return ("poly", [(x, y), (x + w, y), (x + w, y + h), (x, y + h)], fill)


def Cc(cx, cy, r, fill, k=10):
    return ("poly", [(cx + r * math.cos(2 * math.pi * i / k), cy + r * math.sin(2 * math.pi * i / k)) for i in range(k)], fill)


def Pp(pts, fill):
    return ("poly", pts, fill)


def machine(kind, simple=False):
    if kind == "planter":
        units = []
        if not simple:
            for k in range(8):
                yc = -0.4375 + k * 0.125
                units += [Rr(-0.13, yc - 0.026, 0.13, 0.052, BODY2), Cc(-0.105, yc, 0.02, DARK, 8)]
        else:
            units = [Rr(-0.12, -0.47, 0.12, 0.94, BODY2)]
        return units + [
            Rr(0.0, -0.485, 0.05, 0.97, BODY),                              # toolbar
            Rr(0.055, -0.21, 0.13, 0.17, BLUE), Rr(0.055, 0.04, 0.13, 0.17, BLUE),   # seed tanks
            Rr(0.075, -0.19, 0.09, 0.05, "#7FD0F2"), Rr(0.075, 0.06, 0.09, 0.05, "#7FD0F2"),
            Pp([(0.05, -0.1), (0.05, 0.1), (0.34, 0.018), (0.34, -0.018)], BODY2),   # tongue
            Rr(0.33, -0.3, 0.21, 0.085, DARK), Rr(0.33, 0.215, 0.21, 0.085, DARK),   # rear tyres
            Rr(0.31, -0.215, 0.27, 0.43, BODY2),                                     # fenders
            Rr(0.335, -0.18, 0.22, 0.36, GLASS),                                     # cab
            Rr(0.35, -0.16, 0.19, 0.32, BODY),                                       # roof
            Rr(0.365, -0.035, 0.16, 0.07, NAVY),                                     # roof stripe
            Rr(0.66, -0.225, 0.13, 0.055, DARK), Rr(0.66, 0.17, 0.13, 0.055, DARK),  # front tyres
            Rr(0.56, -0.115, 0.32, 0.23, BODY),                                      # hood
            Rr(0.58, -0.022, 0.28, 0.044, BLUE),                                     # hood stripe
            Rr(0.88, -0.12, 0.05, 0.24, BODY2),                                      # front weights
        ]
    if kind == "combine":
        reel = [] if simple else [Rr(-0.115, -0.47, 0.022, 0.94, NAVY), Rr(-0.07, -0.47, 0.022, 0.94, NAVY)]
        return [
            Rr(-1.0, -0.13, 0.08, 0.26, BODY2),                                      # chaff spreader
            Rr(-0.9, -0.27, 0.12, 0.06, DARK), Rr(-0.9, 0.21, 0.12, 0.06, DARK),     # rear tyres
            Rr(-0.52, -0.33, 0.21, 0.1, DARK), Rr(-0.52, 0.23, 0.21, 0.1, DARK),     # drive tyres
            Rr(-0.94, -0.23, 0.68, 0.46, BODY),                                      # body
            Rr(-0.92, 0.175, 0.62, 0.035, BLUE), Rr(-0.92, -0.21, 0.62, 0.035, BLUE),  # stripes
            Rr(-0.76, -0.16, 0.34, 0.32, "#C9D4E6"),                                 # grain tank
            Rr(-0.73, -0.13, 0.28, 0.26, GRAIN),                                     # grain in it
            Pp([(-0.88, -0.265), (-0.34, -0.285), (-0.34, -0.245), (-0.88, -0.23)], BODY2),  # unloading auger
            Rr(-0.29, -0.095, 0.15, 0.19, BODY2),                                    # feeder house
            Rr(-0.44, -0.16, 0.16, 0.32, GLASS),                                     # cab
            Rr(-0.42, -0.13, 0.1, 0.26, BODY),                                       # roof
            Rr(-0.155, -0.5, 0.155, 1.0, BODY),                                      # header
            *reel,
            Rr(-0.03, -0.5, 0.03, 1.0, BODY2),                                       # cutter bar
            Pp([(0.05, -0.5), (-0.03, -0.47), (-0.03, -0.5)], BODY), Pp([(0.05, 0.5), (-0.03, 0.47), (-0.03, 0.5)], BODY),
        ]
    raise ValueError(kind)


def jac(lam, b):
    """Where a machine's tool line is when it stands at longitude lam on pass b, and the linear map from its local
    units (1 = the pass's width of arc; x east, y south) to the screen: (x0, y0), (a, b, c, d) with the columns
    (a, b) = east and (c, d) = south."""
    m, w = mid(b), width(b)
    kx, e = w / math.cos(math.radians(m)), 0.01
    x0, y0 = proj(lam, m)
    xa, ya = proj(lam + e * kx, m)
    xb, yb = proj(lam - e * kx, m)
    xc, yc = proj(lam, m - e * w)
    xd, yd = proj(lam, m + e * w)
    return (x0, y0), ((xa - xb) / (2 * e), (ya - yb) / (2 * e), (xc - xd) / (2 * e), (yc - yd) / (2 * e))


def pose(lam, b):
    """The machine's map as translate, rotate, skewX and scale (the same list in every keyframe, so a browser
    interpolates each number on its own): x, y, rotation, skew (degrees), sx, sy."""
    (x0, y0), (a, bb, c, d) = jac(lam, b)
    th = math.atan2(bb, a)
    sx = math.hypot(a, bb)
    co, si = math.cos(th), math.sin(th)
    u, sy = c * co + d * si, -c * si + d * co
    return x0, y0, math.degrees(th), math.degrees(math.atan2(u, sy)), sx, sy


def tf_css(p):
    x, y, th, k, sx, sy = p
    return f"translate({n(x, 2)}px,{n(y, 2)}px) rotate({n(th, 2)}deg) skewX({n(k, 2)}deg) scale({n(sx, 3)},{n(sy, 3)})"


def tf_svg(p):
    x, y, th, k, sx, sy = p
    return f"translate({n(x, 2)},{n(y, 2)}) rotate({n(th, 2)}) skewX({n(k, 2)}) scale({n(sx, 3)},{n(sy, 3)})"


def machine_at(t, lag=0.0):
    """(pass, longitude, opacity) of the machine `lag` seconds behind the planter, at t seconds; None out of sight."""
    st = planter_at(t - lag)
    if st is None:
        return None
    b, lam = st
    h = horizon(mid(b))
    lo, hi = -h + M_EDGE, h - M_EDGE
    if lam <= lo or lam >= hi:
        return None
    return b, lam, min(1.0, (lam - lo) / M_FADE, (hi - lam) / M_FADE)


def machine_keyframes():
    """One set of keyframes moves both machines (the combine runs it TAU seconds late): along the part of each pass
    in view, fading in at the west edge of the globe and out at the east edge; out of sight it jumps to the next
    pass, below."""
    keys = []
    for b in range(len(BANDS)):
        h = horizon(mid(b))
        lo, hi = -h + M_EDGE, h - M_EDGE
        k = max(2, math.ceil((hi - lo) / M_STEP))
        lams = sorted(set([lo + (hi - lo) * i / k for i in range(k)] + [hi, lo + M_FADE, hi - M_FADE]))
        for lam in lams:
            if abs(lam - lo) < 1e-9 or abs(lam - hi) < 1e-9:
                op = "0"
            elif lo + M_FADE - 1e-9 <= lam <= hi - M_FADE + 1e-9:
                op = "1"
            else:
                op = None
            keys.append((t_at(lam, b), tf_css(pose(lam, b)), op))
    body = f"0%,to{{transform:{keys[0][1]};opacity:0}}"
    body += "".join(f"{pct(t)}%{{transform:{tf}" + (f";opacity:{op}" if op else "") + "}" for t, tf, op in keys)
    return f"@keyframes mv{{{body}}}"


def machine_polys(t, simple=False):
    """The machines at t seconds as screen polygons (for the icon): [(points, colour)], combine first."""
    out = []
    for kind, lag in (("combine", TAU), ("planter", 0.0)):
        st = machine_at(t, lag)
        if st is None or st[2] < .5:
            continue
        (x0, y0), (a, b, c, d) = jac(st[1], st[0])
        for _, pts, fill in machine(kind, simple):
            out.append(([(x0 + a * x + c * y, y0 + b * x + d * y) for x, y in pts], fill))
    return out


# ------------------------------------------------------------------ the globe, as SVG
def defs_common():
    return (f'<clipPath id="dc"><circle r="{n(R)}"/></clipPath>'
            f'<radialGradient id="gw" cx="0" cy="0" r="{n(VB)}" gradientUnits="userSpaceOnUse"><stop offset="{n(R / VB, 3)}" '
            f'stop-color="{BLUE}" stop-opacity=".55"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="hl" cx="-38" cy="-52" r="95" gradientUnits="userSpaceOnUse"><stop offset="0" '
            f'stop-color="#fff" stop-opacity=".42"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="sh" cx="-28" cy="-38" r="150" gradientUnits="userSpaceOnUse"><stop offset=".5" '
            f'stop-color="#001A4D" stop-opacity="0"/><stop offset=".8" stop-color="#001A4D" stop-opacity=".38"/>'
            f'<stop offset="1" stop-color="#001A4D" stop-opacity=".62"/></radialGradient>')


S0 = R * math.radians(width(0))           # screen units of one machine unit, about, in the middle of the disc

STYLE_BASE = (".fl path{stroke:#7A6142;stroke-opacity:.35;stroke-width:.45}"
              ".cp path,.cy path{stroke-width:.4;stroke-linejoin:round}"
              f".cp .e{{fill:none;stroke:{PLOT_EDGE};stroke-width:.55;stroke-linecap:round}}"
              + "".join(f".r{i}{{fill:{c};stroke:{c}}}" for i, c in enumerate(RATES))
              + "".join(f".q{i}{{fill:{c};stroke:{c}}}" for i, c in enumerate(YQ))
              + ".mv{transform-box:view-box;transform-origin:0 0}")


def anim_css(freeze_t=None):
    """The animations: every column runs its own keyframes (the plots on time, the yield TAU late, as the combine),
    the machines one set (the combine TAU late). freeze_t: everything paused at that time (the render check)."""
    L = n(LOOP, 2)
    lag = LOOP - TAU
    dp, dc = (0.0, lag) if freeze_t is None else (freeze_t % LOOP, (lag + freeze_t) % LOOP)
    return (f".cp>g,.cy>g{{animation:{L}s linear infinite}}.mv{{animation:mv {L}s linear infinite}}"
            f".cp>g,.mv{{animation-delay:-{dp:.3f}s}}.cy>g,.mv.cb{{animation-delay:-{dc:.3f}s}}")


def _op_style(op):
    return "" if op >= .999 else f";opacity:{n(op, 2)}"


def _op_attr(op):
    return "" if op >= .999 else f' opacity="{n(op, 2)}"'


def machine_layer(animated, t, simple=False):
    """The machines: shadow, rim, body. Animated: classes run the keyframes, the inline style holds the still pose
    (shown with reduced motion). Still: an SVG transform at t."""
    sh, top = [], []
    for kind, lag, cls in (("combine", TAU, "mv cb"), ("planter", 0.0, "mv")):
        st = machine_at(t, lag)
        polys = machine(kind, simple)
        rim = "".join(f'<path d="{path_rel(p, d=3)}"/>' for _, p, _ in polys)
        body = "".join(f'<path d="{path_rel(p, d=3)}" fill="{c}"/>' for _, p, c in polys)
        if animated:
            base = f"transform:{tf_css(pose(st[1], st[0]))}{_op_style(st[2])}" if st else "opacity:0"
            attr = f' class="{cls}" style="{base}"'
        else:
            if st is None:
                continue
            attr = f' transform="{tf_svg(pose(st[1], st[0]))}"{_op_attr(st[2])}'
        sh.append(f'<g{attr}><g fill="#1A1208" stroke="#1A1208" stroke-width="{n(1.6 / S0, 4)}" '
                  f'stroke-linejoin="round">{rim}</g></g>')
        top.append(f'<g{attr}><g fill="{RIM}" stroke="{RIM}" stroke-width="{n(1.1 / S0, 4)}" stroke-linejoin="round">'
                   f'{rim}</g><g>{body}</g></g>')
    return f'<g transform="translate(1.6,2.4)" opacity=".3">{"".join(sh)}</g>{"".join(top)}'


def by_class(items):
    """Paths of one column, one <path> per class (its polygons as subpaths)."""
    groups = {}
    for pts, cls in items:
        groups.setdefault(cls, []).append(path_rel(pts))
    return "".join(f'<path class="{cls}" d="{"".join(ds)}"/>' for cls, ds in groups.items())


def globe_svg(animated=True, t=None, freeze=False):
    """The globe, standing still; the machines lap the passes, top pass first. animated: CSS keyframes of transform
    and opacity only (every browser runs them in an <img> or a background-image, Safari too); with reduced motion it
    holds the still pose (T_STILL). animated=False: the still pose at t seconds (default T_STILL), no animation.
    freeze: the animated file paused at t seconds (the render check)."""
    if t is None:
        t = 0.0 if animated else T_STILL
    base_t = T_STILL if animated else t
    cols = columns()
    style = STYLE_BASE
    if animated:
        style += anim_css(t if freeze else None)
        tail = f"{pct(T_FADE, 2)}%{{opacity:1}}{pct(T_GONE, 2)}%,to{{opacity:0}}}}"
        style += "".join(f"@keyframes c{i}{{0%,{pct(c['t_on'], 2)}%{{opacity:0}}{pct(c['t_on'] + POP, 2)}%,{tail}"
                         for i, c in enumerate(cols))
        style += machine_keyframes()
        style += "@media (prefers-reduced-motion:reduce){.cp>g,.cy>g,.mv{animation:none!important}}"
        if freeze:
            style += "*{animation-play-state:paused!important}"
    cp, cy = [], []
    for i, c in enumerate(cols):
        if animated:                              # the vector file: the globe standing still (old timing)
            op_p, op_y = col_op(c["t_on"], base_t), col_op(c["t_on"], base_t - TAU)
        else:                                     # the still pose: a frame of the turning globe (rot_at(T_STILL) = 0)
            op_p, op_y = col_op(c["tp"], base_t), col_op(c["ty"], base_t)
        plots = by_class([(p, f"r{r}") for p, r in c["plots"]])
        edges = f'<path d="{"".join(path_rel(e, close=False) for e in c["edges"])}" class="e"/>' if c["edges"] else ""
        cells = by_class([(p, f"q{q}") for p, q in c["cells"]])
        if animated:
            cp.append(f'<g style="animation-name:c{i}{_op_style(op_p)}">{plots}{edges}</g>')
            cy.append(f'<g style="animation-name:c{i}{_op_style(op_y)}">{cells}</g>')
        else:
            if op_p > 0 and op_y < .999:          # the plots under a finished yield map are not drawn
                cp.append(f'<g{_op_attr(op_p)}>{plots}{edges}</g>')
            if op_y > 0:
                cy.append(f'<g{_op_attr(op_y)}>{cells}</g>')
    fields_lat, seed_lat, edge_lat = row_lats()
    fields = "".join(f'<path d="{path_rel(p)}" fill="{c}"/>' for p, c in static_fields())
    body = (f'<circle r="{n(VB)}" fill="url(#gw)"/>'
            f'<g clip-path="url(#dc)"><circle r="{n(R)}" fill="{CAP_FILL}"/>'
            f'<g class="fl">{fields}</g>'
            f'<path d="{"".join(lat_arc(p) for p in fields_lat)}" fill="none" stroke="{ROW}" stroke-opacity=".2" stroke-width=".45"/>'
            f'<path d="{path_rel(band_outline(BELT))}" fill="{SOIL}"/>'
            f'<path d="{"".join(lat_arc(p) for p in seed_lat)}" fill="none" stroke="{SOIL_ROW}" stroke-opacity=".7" stroke-width=".5"/>'
            f'<path d="{"".join(lat_arc(p) for p in edge_lat)}" fill="none" stroke="{ROW}" stroke-opacity=".8" stroke-width=".7"/>'
            f'<g class="cp">{"".join(cp)}</g><g class="cy">{"".join(cy)}</g>'
            f'{machine_layer(animated, base_t)}'
            f'<circle r="{n(R)}" fill="url(#hl)"/><circle r="{n(R)}" fill="url(#sh)"/></g>'
            f'<circle r="{n(R - .4)}" fill="none" stroke="#BFE8FA" stroke-width=".9" stroke-opacity=".8"/>'
            f'<circle r="{n(R + .9)}" fill="none" stroke="{NAVY}" stroke-width="1.4" stroke-opacity=".9"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{n(-VB)} {n(-VB)} {n(2 * VB)} {n(2 * VB)}" '
            f'width="{n(2 * VB)}" height="{n(2 * VB)}"><style>{style}</style><defs>{defs_common()}</defs>{body}</svg>')


# ------------------------------------------------------------------ the icon, drawn with Pillow
ICON_T = T_STILL                          # the icons show the still pose


def render_icon(size):
    """The still globe as an RGBA image of size x size, simpler as it gets smaller: from 64 px the full scene, 32 to
    48 px without the rows and with simpler machines, 16 to 24 px the passes and their maps only, no machines."""
    level = "tiny" if size <= 24 else "mid" if size <= 48 else "full"
    ss = 8 if size <= 64 else 4
    S = size * ss
    vb = VB if level == "full" else R * 1.06                 # the small ones: less glow, a larger globe
    k = S / (2 * vb)

    def P(pts):
        return [(S / 2 + x * k, S / 2 + y * k) for x, y in pts]
    rgba = lambda c, a=255: hexrgb(c) + (int(a),)
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    yy, xx = np.mgrid[0:S, 0:S]
    rr = np.hypot(xx + .5 - S / 2, yy + .5 - S / 2) / k
    if level == "full":
        g = np.clip(1 - (rr - R) / (VB - R), 0, 1) * (rr >= R - 1) * 0.55
        glow = np.zeros((S, S, 4), np.uint8)
        glow[..., :3] = hexrgb(BLUE)
        glow[..., 3] = (g * 255).astype(np.uint8)
        canvas.alpha_composite(Image.fromarray(glow))
    globe = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(globe)
    d.ellipse([S / 2 - R * k, S / 2 - R * k, S / 2 + R * k, S / 2 + R * k], fill=rgba(CAP_FILL))
    for pts, c in static_fields():
        d.polygon(P(pts), fill=rgba(c))
    fields_lat, seed_lat, edge_lat = row_lats()
    if level == "full":
        lay = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        for p in fields_lat:
            pts = lat_points(p)
            if len(pts) > 1:
                ld.line(P(pts), fill=rgba(ROW, 255 * .22), width=max(1, round(.45 * k)))
        globe.alpha_composite(lay)
        d = ImageDraw.Draw(globe)
    d.polygon(P(band_outline(BELT)), fill=rgba(SOIL))
    if level == "full":
        for p in seed_lat:
            d.line(P(lat_points(p)), fill=rgba(SOIL_ROW), width=max(1, round(.5 * k)))
    if level != "tiny":
        for p in edge_lat:
            d.line(P(lat_points(p)), fill=rgba(ROW), width=max(1, round(.7 * k)))
    cols = columns()
    ew = max(1, round((.55 if level == "full" else 1.1) * k))
    for c in cols:
        if col_op(c["tp"], ICON_T) >= .5:
            for pts, r in c["plots"]:
                d.polygon(P(pts), fill=rgba(RATES[r]), outline=rgba(RATES[r]), width=max(1, round(.4 * k)))
            if level != "tiny":
                for e in c["edges"]:
                    d.line(P(e), fill=rgba(PLOT_EDGE), width=ew)
    for c in cols:
        if col_op(c["ty"], ICON_T) >= .5:
            for pts, q in c["cells"]:
                d.polygon(P(pts), fill=rgba(YQ[q]), outline=rgba(YQ[q]), width=max(1, round(.4 * k)))
    if level != "tiny":
        polys = machine_polys(ICON_T, simple=level == "mid")
        sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        for p, _ in polys:
            sd.polygon([(x + 1.6 * k, y + 2.4 * k) for x, y in P(p)], fill=(26, 18, 8, 255))
        sh = sh.filter(ImageFilter.GaussianBlur(.8 * k))
        sh.putalpha(sh.getchannel("A").point(lambda a: int(a * .3)))
        globe.alpha_composite(sh)
        d = ImageDraw.Draw(globe)
        rw = max(1, round((1.1 if level == "full" else 1.8) * k))
        for p, _ in polys:
            d.polygon(P(p), fill=rgba(RIM), outline=rgba(RIM), width=rw)
        for p, c in polys:
            d.polygon(P(p), fill=rgba(c))
    # light and shade, clipped to the disc
    X, Y = (xx + .5 - S / 2) / k, (yy + .5 - S / 2) / k
    inside = rr <= R
    hl = np.clip(1 - np.hypot(X + 38, Y + 52) / 95, 0, 1) * .42
    dsh = np.hypot(X + 28, Y + 38) / 150
    sh_a = np.interp(dsh, [.5, .8, 1.0], [0, .38, .62])
    arr = np.array(globe).astype(float)
    col = arr[..., :3]
    col = col * (1 - hl[..., None]) + 255 * hl[..., None]
    col = col * (1 - sh_a[..., None]) + np.array(hexrgb("#001A4D"), float) * sh_a[..., None]
    arr[..., :3] = col
    arr[..., 3] = np.where(inside, arr[..., 3], 0)
    globe = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
    canvas.alpha_composite(globe)
    # rims: a light inner one, a navy outer one (it holds on a light desktop)
    ed = ImageDraw.Draw(canvas)
    if level != "tiny":
        r1 = (R - .4) * k
        ed.ellipse([S / 2 - r1, S / 2 - r1, S / 2 + r1, S / 2 + r1], outline=(191, 232, 250, 200),
                   width=max(1, round(.9 * k)))
    r2 = (R + .9) * k
    ow = {"full": 1.4 * k, "mid": S / size * 1.0, "tiny": S / size * 1.0}[level]
    ed.ellipse([S / 2 - r2, S / 2 - r2, S / 2 + r2, S / 2 + r2], outline=rgba(NAVY), width=max(1, round(ow)))
    return canvas.resize((size, size), Image.LANCZOS)


# ------------------------------------------------------------------ the turning globe, frame by frame (Pillow)
# A true turn of the ground about the polar axis changes the projected shape of every field, plot and cell, which
# no CSS animation of transform or opacity can do (and Safari does not animate `d`). So the turning globe is a raster
# animation: every frame drawn here, the same scene as globe_svg, the ground turned rot_at(t) degrees east.
@functools.lru_cache(maxsize=2)
def _frame_base(S):
    """What does not change from frame to frame, drawn at S x S px: the glow, the rows, the seedbed and the pass
    edges (latitude circles: the same however the globe turns), light and shade, the disc, the rims."""
    k = S / (2 * VB)
    P = lambda pts: [(S / 2 + x * k, S / 2 + y * k) for x, y in pts]
    rgba = lambda c, a=1.0: hexrgb(c) + (int(round(255 * a)),)
    yy, xx = np.mgrid[0:S, 0:S]
    X, Y = (xx + .5 - S / 2) / k, (yy + .5 - S / 2) / k
    rr = np.hypot(X, Y)
    glow = np.zeros((S, S, 4), np.uint8)
    glow[..., :3] = hexrgb(BLUE)
    glow[..., 3] = (np.clip(1 - (rr - R) / (VB - R), 0, 1) * (rr >= R - 1) * .55 * 255).astype(np.uint8)
    fields_lat, seed_lat, edge_lat = row_lats()

    def lines(lats, colour, a, w):
        lay = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for p in lats:
            pts = lat_points(p, 1.5)
            if len(pts) > 1:
                d.line(P(pts), fill=rgba(colour, a), width=max(1, round(w * k)), joint="curve")
        return lay
    over = lines(fields_lat, ROW, .2, .45)
    belt = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(belt).polygon(P(band_outline(BELT)), fill=rgba(SOIL))
    over.alpha_composite(belt)
    over.alpha_composite(lines(seed_lat, SOIL_ROW, .7, .5))
    over.alpha_composite(lines(edge_lat, ROW, .8, .7))
    hl = np.clip(1 - np.hypot(X + 38, Y + 52) / 95, 0, 1) * .42
    sh = np.interp(np.hypot(X + 28, Y + 38) / 150, [.5, .8, 1.0], [0, .38, .62])
    A = ((1 - hl) * (1 - sh)).astype(np.float32)[..., None]
    B = (255 * hl * (1 - sh))[..., None] * np.ones(3) + sh[..., None] * np.array(hexrgb("#001A4D"), float)
    rims = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(rims)
    r1, r2 = (R - .4) * k, (R + .9) * k
    d.ellipse([S / 2 - r1 - .45 * k, S / 2 - r1 - .45 * k, S / 2 + r1 + .45 * k, S / 2 + r1 + .45 * k],
              outline=rgba("#BFE8FA", .8), width=max(1, round(.9 * k)))
    d.ellipse([S / 2 - r2 - .7 * k, S / 2 - r2 - .7 * k, S / 2 + r2 + .7 * k, S / 2 + r2 + .7 * k],
              outline=rgba(NAVY, .9), width=max(1, round(1.4 * k)))
    return dict(k=k, P=P, glow=Image.fromarray(glow), over=over, A=A, B=B.astype(np.float32),
                disc=(rr <= R).astype(np.float32), rims=rims)


def _poly(d, pts, fill, stroke_w=0.0, k=1.0):
    """A filled polygon, with a stroke of its own colour (it closes the hairlines between neighbours, as the SVG's)."""
    d.polygon(pts, fill=fill)
    if stroke_w > 0:
        d.line(pts + pts[:1], fill=fill, width=max(1, round(stroke_w * k)), joint="curve")


def render_frame(t, S, glow=True):
    """The turning globe at t seconds of the loop, as an RGBA image of S x S px (S = FRAME_SS x the size wanted;
    scale it down). glow=False: without the light-blue glow round the disc (the WebPs: the page draws it with
    GLOW_CSS; a soft glow in the WebP's alpha would cost a lot or band)."""
    base = _frame_base(S)
    k, P = base["k"], base["P"]
    rgba = lambda c, a=1.0: hexrgb(c) + (int(round(255 * a)),)
    rot = rot_at(t)
    globe = Image.new("RGBA", (S, S), rgba(CAP_FILL))
    d = ImageDraw.Draw(globe)
    fl = static_fields(rot)
    for pts, c in fl:
        d.polygon(P(pts), fill=rgba(c))
    lay = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    for pts, _ in fl:
        q = P(pts)
        ld.line(q + q[:1], fill=rgba("#7A6142", .35), width=max(1, round(.45 * k)), joint="curve")
    globe.alpha_composite(lay)
    globe.alpha_composite(base["over"])
    # the plots, then the yield over them, column by column; a column coming in or fading out on a layer of its own
    groups = {}                                   # (0 plots | 1 yield, opacity) -> what to draw
    for c in ring_columns():
        b = c["band"]
        u = wrap(c["lo"] + rot)
        if abs(wrap(u + COL / 2)) > WIN[b] + COL:
            continue
        op_p, op_y = col_op(c["tp"], t), col_op(c["ty"], t)
        if op_p <= 0:
            continue
        plots, edges, cells = column_polys(c, u)
        if op_y < .999:
            groups.setdefault((0, round(op_p, 2)), []).append((plots, edges))
        if op_y > 0:
            groups.setdefault((1, round(op_y, 2)), []).append(cells)
    for (kind, op) in sorted(groups):
        full = op >= .999
        lay = globe if full else Image.new("RGBA", (S, S), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        for item in groups[(kind, op)]:
            if kind == 0:
                plots, edges = item
                for pts, r in plots:
                    _poly(ld, P(pts), rgba(RATES[r]), .4, k)
                for e in edges:
                    ld.line(P(e), fill=rgba(PLOT_EDGE), width=max(1, round(.55 * k)))
            else:
                for pts, q in item:
                    _poly(ld, P(pts), rgba(YQ[q]), .4, k)
        if not full:
            lay.putalpha(lay.getchannel("A").point(lambda a, o=op: int(round(a * o))))
            globe.alpha_composite(lay)
    # the machines (screen frame, as on the still globe): shadow, rim, body
    for kind, lag in (("combine", TAU), ("planter", 0.0)):
        st = machine_at(t, lag)
        if st is None:
            continue
        b, lam, mop = st
        (x0, y0), (a, bb, c, dd) = jac(lam, b)
        sc = math.sqrt(abs(a * dd - bb * c)) / S0
        polys = [([(x0 + a * x + c * y, y0 + bb * x + dd * y) for x, y in pts], fill) for _, pts, fill in machine(kind)]
        shl = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        sd = ImageDraw.Draw(shl)
        for pts, _ in polys:
            _poly(sd, [(x + 1.6 * k, y + 2.4 * k) for x, y in P(pts)], rgba("#1A1208"), 1.6 * sc, k)
        shl.putalpha(shl.getchannel("A").point(lambda v, o=.3 * mop: int(round(v * o))))
        globe.alpha_composite(shl)
        top = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        td = ImageDraw.Draw(top)
        for pts, _ in polys:
            _poly(td, P(pts), rgba(RIM), 1.1 * sc, k)
        for pts, fill in polys:
            td.polygon(P(pts), fill=rgba(fill))
        if mop < .999:
            top.putalpha(top.getchannel("A").point(lambda v, o=mop: int(round(v * o))))
        globe.alpha_composite(top)
    # light and shade, the disc, the glow under it, the rims over it
    arr = np.asarray(globe).astype(np.float32)
    rgb = arr[..., :3] * base["A"] + base["B"]
    out = np.empty((S, S, 4), np.uint8)
    out[..., :3] = np.clip(rgb + .5, 0, 255).astype(np.uint8)
    out[..., 3] = (base["disc"] * 255).astype(np.uint8)
    canvas = base["glow"].copy() if glow else Image.new("RGBA", (S, S), (0, 0, 0, 0))
    canvas.alpha_composite(Image.fromarray(out))
    canvas.alpha_composite(base["rims"])
    return canvas


GLOW_CSS = (f"radial-gradient(closest-side,rgba(0,156,222,.55) {n(100 * R / VB, 2)}%,rgba(0,156,222,0) 100%)")


def glow_layer(size):
    """The glow round the disc alone, size x size px (the same as GLOW_CSS): for the frames shown on navy."""
    k = size / (2 * VB)
    yy, xx = np.mgrid[0:size, 0:size]
    rr = np.hypot(xx + .5 - size / 2, yy + .5 - size / 2) / k
    g = np.zeros((size, size, 4), np.uint8)
    g[..., :3] = hexrgb(BLUE)
    g[..., 3] = np.round(np.clip(1 - (rr - R) / (VB - R), 0, 1) * .55 * 255).astype(np.uint8)
    return Image.fromarray(g)


def frame_times():
    """The times of the frames of one loop (LOOP * FPS of them; the frame after the last is the first)."""
    return [i / FPS for i in range(int(round(LOOP * FPS)))]


def render_frames(sizes):
    """Every frame of one loop at each size in sizes (px), without the glow: {size: [RGBA images]}. Each frame is drawn once at
    FRAME_SS x the largest size and scaled down to the others."""
    S = FRAME_SS * max(sizes)
    out = {s: [] for s in sizes}
    for t in frame_times():
        im = render_frame(t, S, glow=False)
        for s in sizes:
            out[s].append(im.resize((s, s), Image.LANCZOS))
    return out


def save_webp(frames, path, quality, alpha_quality=60, method=6):
    """An animated WebP of the frames (it loops for ever; Safari 14+ / iOS 14+, Chrome, Edge show it in an <img>
    and in a CSS background-image)."""
    frames[0].save(path, format="WEBP", save_all=True, append_images=frames[1:], duration=int(round(1000 / FPS)),
                   loop=0, quality=quality, alpha_quality=alpha_quality, method=method, lossless=False,
                   minimize_size=True, allow_mixed=False, exact=False)
    return path.stat().st_size


GIF_KEEP = [RIM, DARK, GLASS, BODY, BODY2, NAVY, BLUE, GRAIN, PLOT_EDGE, *RATES, "#1A1208", "#C9D4E6", "#7FD0F2"]
GIF_TOL = 4                    # a pixel within this (0-255, each channel) of what is already shown is left as it is


def save_gif(frames, path, bg=NAVY):
    """A GIF of the frames on a plain background: a palette of its own for every frame (median cut of the pixels that
    change, plus the machines' few dark and bright colours, so a lone rim pixel always finds its colour), no
    dithering. Every frame after the first holds only the pixels that change (the rest transparent: the frame
    before stays), which keeps the file about a third of the size."""
    keep = [v for c in GIF_KEEP for v in hexrgb(c)]
    nk = len(GIF_KEEP)
    shown, out = None, []
    glow = glow_layer(frames[0].size[0])
    for im in frames:
        flat = Image.new("RGBA", im.size, hexrgb(bg) + (255,))
        flat.alpha_composite(glow)
        flat.alpha_composite(im)
        flat = flat.convert("RGB")
        a = np.asarray(flat).astype(np.int16)
        same = np.zeros(a.shape[:2], bool) if shown is None else np.abs(a - shown).max(axis=2) <= GIF_TOL
        ch = a[~same] if (~same).any() else a[:1, 0]
        side = int(math.ceil(math.sqrt(len(ch))))
        sq = Image.fromarray(np.resize(ch, (side * side, 3)).astype(np.uint8).reshape(side, side, 3))
        pal = sq.quantize(colors=255 - nk, method=Image.Quantize.MEDIANCUT, kmeans=2,
                          dither=Image.Dither.NONE).getpalette()
        pal = pal[:3 * (len(pal) // 3)][:3 * (255 - nk)]
        pal = pal + keep
        npal = len(pal) // 3
        pim = Image.new("P", (1, 1))
        pim.putpalette(pal + pal[:3] * (256 - npal))           # the unused entries: copies of the first colour
        idx = np.asarray(flat.quantize(palette=pim, dither=Image.Dither.NONE)).copy()
        idx[idx >= npal] = 0
        got = np.array(pal, np.int16).reshape(-1, 3)[idx]
        shown = got if shown is None else np.where(same[..., None], shown, got)
        idx[same] = 255                           # index 255: transparent (never a colour: at most 255 colours)
        p = Image.fromarray(idx.astype(np.uint8), "P")
        p.putpalette(pal + [0, 0, 0] * (256 - npal))
        p.info["transparency"] = 255
        out.append(p)
    out[0].save(path, save_all=True, append_images=out[1:], duration=int(round(1000 / FPS)), loop=0, optimize=False,
                disposal=1, transparency=255)
    return path.stat().st_size


# ------------------------------------------------------------------ splash (CSS only), spinner CSS, starting page
SPLASH_S = (1.1, 1.0, 4.0, .5)     # the globe comes in, the word comes in at, the splash shows at least, the fade
SPLASH_CAP = 10.0                  # the longest it stays when its script does not run
SPLASH_WAIT = 30.0                 # the longest it waits for the page with the script (a slow first start of the app)


def splash_html(size="clamp(220px, 36vh, 320px)"):
    """The splash: the globe comes in, its machines at work, the word OCED and 'Olds College Extract Data' and the
    version under it. It stays over the page until the page is drawn (the class oced-go, put by app/logo.py's script),
    at most SPLASH_WAIT s (the class oced-splash-on: the script runs), or SPLASH_CAP s with no script; then the globe
    and the word fade, and the navy behind them after. With the class oced-hand (the starting page of run_oced.bat
    showed the globe) it starts with everything shown. While it shows it takes the clicks (the page under it cannot be
    seen); hidden, it takes none, so it never blocks the app: past its time it goes by itself, with no script, and if
    its animation does not run it never shows. The class oced-splash-over on the page (put by the script when it has
    gone, for whatever reason) keeps it away. With reduced motion the still pose holds as long and only fades.
    app/logo.py fills in __VERSION__ (brand.VERSION) and the images (MARKS): the turning globe, and the still pose for
    reduced motion."""
    come, word, _, fade = SPLASH_S
    out = SPLASH_CAP
    return f"""<div class="oced-splash" aria-hidden="true">
<style>
[data-testid="stElementContainer"]:has(.oced-splash){{position:absolute;width:0;height:0;margin:0}}
.oced-splash{{position:fixed;inset:0;z-index:1000000;display:flex;flex-direction:column;align-items:center;
  justify-content:center;gap:clamp(22px,4vh,40px);background:{SPLASH_BG};
  opacity:0;visibility:hidden;animation:oced-out {n(out + fade)}s linear}}
@keyframes oced-out{{0%,{n(100 * out / (out + fade))}%{{opacity:1;visibility:visible}}100%{{opacity:0;visibility:visible}}}}
.oced-splash.oced-splash-on{{animation-duration:{n(SPLASH_WAIT + fade)}s}}
.oced-splash.oced-go{{animation:oced-bg {n(fade)}s linear .35s both}}
@keyframes oced-bg{{from{{opacity:1;visibility:visible}}to{{opacity:0;visibility:hidden}}}}
.oced-splash-over .oced-splash{{display:none}}
.oced-splash.oced-go .oced-sp-globe,.oced-splash.oced-go .oced-sp-word{{animation:oced-off .45s ease both}}
@keyframes oced-off{{from{{opacity:1;transform:none}}to{{opacity:0;transform:scale(.94)}}}}
.oced-splash.oced-hand .oced-sp-globe,.oced-splash.oced-hand .oced-sp-word{{animation:none;opacity:1;transform:none}}
.oced-splash.oced-hand.oced-go .oced-sp-globe,.oced-splash.oced-hand.oced-go .oced-sp-word{{animation:oced-off .45s ease both}}
.oced-splash .oced-sp-globe{{position:relative;width:{size};aspect-ratio:1;opacity:0;transform:scale(.86);
  animation:oced-in {n(come)}s cubic-bezier(.2,.7,.2,1) forwards;filter:drop-shadow(0 10px 30px rgba(0,10,40,.45))}}
@keyframes oced-in{{to{{opacity:1;transform:none}}}}
.oced-splash .oced-sp-globe img{{display:block;width:100%;height:100%}}
.oced-splash .oced-sp-globe .oced-sp-turn{{background:{GLOW_CSS}}}
.oced-splash .oced-sp-globe .oced-sp-still{{display:none}}
.oced-splash .oced-sp-word{{display:flex;flex-direction:column;align-items:center;gap:8px;opacity:0;transform:translateY(10px);
  animation:oced-word .8s ease {n(word)}s forwards}}
@keyframes oced-word{{to{{opacity:1;transform:none}}}}
.oced-splash .oced-sp-word b{{font:800 clamp(38px,6vh,60px)/1 "Segoe UI Variable Display","Segoe UI",system-ui,sans-serif;
  letter-spacing:.3em;margin-right:-.3em;color:{INK};text-shadow:0 2px 18px rgba(0,156,222,.45)}}
.oced-splash .oced-sp-word span{{font:600 14px/1.2 "Segoe UI Variable Text","Segoe UI",system-ui,sans-serif;color:#CFE6F7;
  letter-spacing:.24em;text-transform:uppercase;margin-right:-.24em}}
.oced-splash .oced-sp-word i{{display:block;width:200px;height:2px;margin:6px 0 2px;border-radius:2px;
  background:linear-gradient(90deg,transparent,{BLUE},transparent)}}
.oced-splash .oced-sp-word em{{font:700 12px/1 "Segoe UI Variable Text","Segoe UI",system-ui,sans-serif;font-style:normal;
  color:#fff;letter-spacing:.08em;padding:4px 10px;border-radius:999px;background:rgba(255,255,255,.12);
  border:1px solid rgba(255,255,255,.4)}}
@media (prefers-reduced-motion:reduce){{
  .oced-splash .oced-sp-globe .oced-sp-turn{{display:none}}
  .oced-splash .oced-sp-globe .oced-sp-still{{display:block}}
  .oced-splash .oced-sp-globe,.oced-splash .oced-sp-word{{animation:none!important;opacity:1;transform:none}}
}}
</style>
<div class="oced-sp-globe"><img class="oced-sp-turn" alt="" src="__TURN__"><img class="oced-sp-still" alt="" src="__STILL__"></div>
<div class="oced-sp-word"><b>{NAME}</b><span>{LONG}</span><i></i><em>v__VERSION__</em></div>
</div>"""


SPIN_PX = {"cache": 32, "inline": 40, "status": 28}     # the globe with its machines: cache spinners, st.spinner, st.status


def spinner_css():
    """The globe in place of the icon of Streamlit's spinners: st.spinner, the cache spinners, and the running icon of
    st.status (it lies in the row of its label and does not make it higher; the icons of a status that is done or
    failed are others, and stay)."""
    c, i, s = SPIN_PX["cache"], SPIN_PX["inline"], SPIN_PX["status"]
    return f"""/* OCED: the globe and its machines in place of the icon of Streamlit's spinners (make_logo.py writes this file) */
[data-testid="stSpinner"] > div {{ align-items: center; gap: .7rem; }}
[data-testid="stSpinner"] > div > span:has(> [data-testid="stSpinnerIcon"]) {{ width: auto !important; height: auto !important; flex: 0 0 auto; }}
[data-testid="stSpinnerIcon"], [data-testid="stExpanderIconSpinner"] {{ width: {i}px !important; height: {i}px !important; border: 0 !important; border-radius: 0 !important;
  animation: none !important; background: url("__SPIN__") center / contain no-repeat, {GLOW_CSS} !important; }}
.stCacheSpinner [data-testid="stSpinnerIcon"] {{ width: {c}px !important; height: {c}px !important; }}
[data-testid="stExpanderIconSpinner"] {{ width: {s}px !important; height: {s}px !important; }}
summary span:has(> [data-testid="stExpanderIconSpinner"]) {{ width: auto !important; height: auto !important; margin: -4px 0; flex: 0 0 auto; }}
summary > span:has(> span > [data-testid="stExpanderIconSpinner"]) {{ margin: -3px 0; padding: 3px 0; }}
@media (prefers-reduced-motion: reduce) {{
  [data-testid="stSpinnerIcon"], [data-testid="stExpanderIconSpinner"] {{ background-image: url("__STILL__") !important; }}
}}
"""


def starting_html():
    """The page run_oced.bat opens at once: the globe at work until the server answers, then the app (with
    ?oced=start: the app's splash then starts with everything shown and stays until the page is drawn). __PORT__ is
    filled in by the .bat, and so are the turning globe and the still pose (MARKS), as data URIs: the page is opened
    from the user's temporary folder, before any server runs."""
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>OCED is starting</title>
<style>
html,body{{height:100%;margin:0}}
body{{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:22px;color:{INK};
  background:{SPLASH_BG};font:14px/1.4 "Segoe UI Variable Text","Segoe UI",system-ui,sans-serif}}
img{{width:min(36vh,320px);filter:drop-shadow(0 10px 30px rgba(0,10,40,.45))}} #turn{{background:{GLOW_CSS}}}
b{{font:800 46px/1 "Segoe UI Variable Display","Segoe UI",system-ui,sans-serif;letter-spacing:.3em;margin-right:-.3em}}
span{{font-weight:600;color:#CFE6F7;letter-spacing:.24em;text-transform:uppercase;margin-right:-.24em}}
p{{margin:0;color:#CFE6F7}} a{{color:#9ED8F5}} #late{{display:none;max-width:520px;text-align:center}}
@media (prefers-reduced-motion:reduce){{#turn{{display:none}}}}
@media not (prefers-reduced-motion:reduce){{#still{{display:none}}}}
</style></head><body>
<img id="turn" alt="" src="__TURN__"><img id="still" alt="" src="__STILL__">
<b>{NAME}</b><span>{LONG}</span><p>Starting ...</p>
<p id="late">It takes longer than usual. The OCED window on the taskbar may say why. <a id="go" href="#">Open OCED</a></p>
<script>
// Ask the server until it answers, then open the app in this tab.
const url = "http://localhost:__PORT__/";
document.getElementById("go").href = url;
const t0 = Date.now();
async function poll() {{
  try {{
    await fetch(url + "_stcore/health", {{mode: "no-cors", cache: "no-store"}});
    location.replace(url + "?oced=start");
    return;
  }} catch (e) {{}}
  if (Date.now() - t0 > 40000) document.getElementById("late").style.display = "block";
  setTimeout(poll, 400);
}}
poll();
</script></body></html>"""


# ------------------------------------------------------------------ preview page (for review, not for the app)
SIZES = [16, 20, 24, 32, 40, 48, 64, 128, 256]
VIEW = [16, 24, 32, 48, 120, 300]
VIEW_TURN = [120, 200, 300, ANIM_PX]
VIEW_SPIN = [24, 32, 40, SPIN_PX2]


def preview_html(out, version, motion=None):
    rel = out.name
    mrel = motion.name if motion is not None else "motion"
    kb = lambda f: f"{(out / f).stat().st_size / 1024:.0f} KB" if (out / f).exists() else ""

    def asset(name):
        text = (out / name).read_text(encoding="utf-8").replace("__VERSION__", version)
        for mark, f in MARKS.items():
            text = text.replace(mark, f"{rel}/{f}")
        return text

    css, splash = asset("spinner.css"), asset("splash.html")

    def strip(bg_cls):
        cells = "".join(f'<figure><img class="glow" src="{rel}/globe_turn.webp" width="{s}" height="{s}"><figcaption>{s} px</figcaption></figure>'
                        for s in VIEW_TURN)
        spin = "".join(f'<figure><img class="glow" src="{rel}/globe_spin.webp" width="{s}" height="{s}"><figcaption>{s} px</figcaption></figure>'
                       for s in VIEW_SPIN)
        still = "".join(f'<figure><img src="{rel}/globe_still.svg" width="{s}" height="{s}"><figcaption>{s} px</figcaption></figure>'
                        for s in VIEW)
        icons = "".join(f'<figure><img src="{rel}/icon/oced_{s}.png" width="{s}" height="{s}"><figcaption>{s}</figcaption></figure>'
                        for s in SIZES)
        return (f'<div class="panel {bg_cls}"><h3>globe_turn.webp ({ANIM_PX} px, {kb("globe_turn.webp")}: splash, starting page, '
                f'waiting views)</h3><div class="row">{cells}</div>'
                f'<h3>globe_spin.webp ({SPIN_PX2} px, {kb("globe_spin.webp")}: the spinners)</h3><div class="row">{spin}</div>'
                f'<h3>globe_still.svg (reduced motion)</h3><div class="row">{still}</div>'
                f'<h3>Icon PNGs (oced.ico)</h3><div class="row">{icons}</div></div>')
    big = "".join(f'<figure><img class="px" src="{rel}/icon/oced_{s}.png" width="{s * z}" height="{s * z}"><figcaption>{s} px x{z}</figcaption></figure>'
                  for s, z in [(16, 8), (20, 6), (24, 5), (32, 4), (48, 3)])
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>OCED logo preview</title>
<style>
body{{margin:0;background:#F3F6FA;color:#1F2937;font:14px/1.4 "Segoe UI Variable Text","Segoe UI",system-ui,sans-serif}}
main{{max-width:1500px;margin:0 auto;padding:28px 40px 60px}}
h1{{font-size:22px;font-weight:800;margin:0 0 4px;color:{NAVY}}} h2{{font-size:15px;font-weight:700;margin:30px 0 12px;color:{NAVY};
  text-transform:uppercase;letter-spacing:.1em}} h3{{font-size:12px;font-weight:700;margin:14px 0 8px;opacity:.75;text-transform:uppercase;letter-spacing:.08em}}
.row{{display:flex;gap:26px;align-items:flex-end;flex-wrap:wrap}}
.panel{{border-radius:14px;padding:16px 22px 20px;margin-bottom:16px}}
.light{{background:#FFFFFF;border:1px solid #D7E3F2}} .navy{{background:{NAVY};color:#fff;border:1px solid {NAVY}}}
figure{{margin:0;display:flex;flex-direction:column;align-items:center;gap:6px}} figcaption{{font-size:12px;opacity:.75}}
.px{{image-rendering:pixelated}} .glow{{background:{GLOW_CSS}}}
.wait{{display:flex;align-items:center;gap:14px}}
button{{font:inherit;font-weight:600;color:#fff;background:{NAVY};border:0;border-radius:8px;padding:7px 16px;cursor:pointer}}
.tab{{display:inline-flex;align-items:center;gap:8px;background:#fff;border:1px solid #D7E3F2;border-radius:8px 8px 0 0;padding:7px 14px;font-size:13px}}
iframe{{border:0;border-radius:12px;width:640px;height:400px}}
{css}
</style></head><body>
<div id="splash">{splash}</div>
<main>
<h1>OCED logo: the farm planet turning slowly, machines lapping the passes (preview, not wired into OCED)</h1>
<p>The globe turns west to east, one turn in {n(TURN, 1)} s ({n(OMEGA, 2)} degrees a second); the loop is {n(LOOP, 1)} s
({int(round(LOOP * FPS))} frames at {FPS} fps), a third of a turn, and the fields repeat every {n(ROT_LOOP)} degrees, so it joins
with no jump. The machines drive as before (ground speed {n(SPEED - OMEGA, 0)} degrees a second).</p>
<div class="row"><button onclick="replay()">Replay the splash</button><span>The splash shows once when the app opens, stays until the page is drawn (at least about 4 s), then fades.</span></div>
<h2>On light</h2>{strip("light")}
<h2>On navy</h2>{strip("navy")}
<h2>Waiting views</h2>
<div class="row">
<div class="panel light"><div data-testid="stSpinner"><div><i data-testid="stSpinnerIcon"></i><div>Reading the points ... <span style="opacity:.6">(st.spinner with spinner.css, 40 px)</span></div></div></div></div>
<div class="panel light"><div class="stCacheSpinner"><div data-testid="stSpinner"><div><i data-testid="stSpinnerIcon"></i><div>Building the strips the header swept ... <span style="opacity:.6">(cache spinner, 32 px)</span></div></div></div></div></div>
<div class="panel light wait"><img class="glow" src="{rel}/globe_turn.webp" width="120" height="120"><span>Cleaning the yield data (waiting mark, 120 px) ...</span></div>
</div>
<h2>Browser tab and desktop</h2>
<div class="row"><div class="tab"><img src="{rel}/icon/oced_32.png" width="16" height="16">OCED</div>
<div class="panel light row" style="background:#E8ECF3">{"".join(f'<figure><img src="{rel}/icon/oced_{s}.png" width="{s}" height="{s}"><figcaption>{s}</figcaption></figure>' for s in (32, 48, 64))}<span style="opacity:.7">desktop (light wallpaper)</span></div>
<div class="panel row" style="background:#1B2638;color:#fff">{"".join(f'<figure><img src="{rel}/icon/oced_{s}.png" width="{s}" height="{s}"><figcaption>{s}</figcaption></figure>' for s in (32, 48, 64))}<span style="opacity:.7">desktop (dark wallpaper)</span></div></div>
<div class="row" style="margin-top:12px"><div class="panel light row">{big}</div></div>
<h2>Phone preview at real speed (300 px on navy)</h2>
<div class="row"><figure><img src="{mrel}/globe_turning.gif" width="300" height="300"><figcaption>globe_turning.gif</figcaption></figure>
<figure><img src="{mrel}/globe_turning.webp" width="300" height="300"><figcaption>globe_turning.webp</figcaption></figure>
<figure><img src="{mrel}/check_turn.png" style="max-width:900px;width:100%"><figcaption>check_turn.png (check frames)</figcaption></figure></div>
<h2>Starting page (run_oced.bat, before the server answers)</h2>
<iframe srcdoc="{html.escape(asset("starting.html"))}"></iframe>
</main>
<script>
const keep = document.getElementById("splash").innerHTML;
if (location.search.includes("nosplash")) document.getElementById("splash").innerHTML = "";
function replay() {{ const s = document.getElementById("splash"); s.innerHTML = ""; void s.offsetWidth; s.innerHTML = keep; }}
</script>
</body></html>"""


# ------------------------------------------------------------------ main
def read_version(here):
    """brand.VERSION when this script sits in OCED's app/logo (../brand.py), else the fallback."""
    for a in sys.argv:
        if a.startswith("--version="):
            return a.split("=", 1)[1]
    if "--version" in sys.argv:
        i = sys.argv.index("--version")
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    b = here.parent / "brand.py"
    if b.exists():
        m = re.search(r'^VERSION\s*=\s*"([^"]+)"', b.read_text(encoding="utf-8"), re.M)
        if m:
            return m.group(1)
    return VERSION_FALLBACK


def check_sheet(frames, path, px=GIF_PX):
    """The check frames side by side (on navy): the start, the middle of passes 1, 3 and 5, the full map held, and
    the last frame of the loop beside the first (they must follow on with no jump)."""
    from PIL import ImageFont
    try:
        font = ImageFont.truetype("segoeui.ttf", 15)
    except OSError:
        font = ImageFont.load_default()
    N = len(frames)
    near = lambda t: int(round(t * FPS)) % N
    picks = [("start, 0 s", 0), ("pass 1, middle", near(t_at(0.0, 0))), ("pass 3, middle", near(t_at(0.0, 2))),
             ("pass 5, middle", near(t_at(0.0, 4))), ("full map held", near((T_DONE + T_FADE) / 2)),
             (f"last frame, {n((N - 1) / FPS, 1)} s", N - 1), ("then the first, 0 s", 0)]
    W, H = px + 16, px + 34
    sheet = Image.new("RGB", (4 * W, 2 * H), hexrgb("#F3F6FA"))
    d = ImageDraw.Draw(sheet)
    slots = [(0, 0), (1, 0), (2, 0), (3, 0), (0, 1), (2, 1), (3, 1)]
    for (label, i), (cx, cy) in zip(picks, slots):
        tile = Image.new("RGBA", (px, px), hexrgb(NAVY) + (255,))
        tile.alpha_composite(glow_layer(px))
        tile.alpha_composite(frames[i])
        sheet.paste(tile.convert("RGB"), (cx * W + 8, cy * H + 26))
        d.text((cx * W + 10, cy * H + 4), f"{label}  (t {n(i / FPS, 1)} s, turned {n(rot_at(i / FPS) - rot_at(0), 1)} deg)",
               fill=hexrgb(NAVY), font=font)
    d.text((1 * W + 10, 1 * H + 40), "The loop:", fill=hexrgb(NAVY), font=font)
    for k, line in enumerate([f"{N} frames, {FPS} fps = {n(LOOP, 1)} s", f"the globe turns {n(ROT_LOOP)} deg a loop",
                              f"one turn = {n(TURN, 1)} s ({n(OMEGA, 2)} deg/s)",
                              f"fields repeat every {n(ROT_LOOP)} deg,", "the map is gone at the end:",
                              "the last frame runs on", "into the first (right)."]):
        d.text((1 * W + 10, 1 * H + 64 + 22 * k), line, fill=hexrgb("#1F2937"), font=font)
    d.line([(3 * W - 2, H + 26), (3 * W - 2, 2 * H - 8)], fill=hexrgb(BLUE), width=3)
    sheet.save(path)


def main(out, ico, preview_to=None, version=VERSION_FALLBACK, motion=None, static=None):
    """Write every asset: the pages, the CSS and the icons into out, the images of the globe into static (out when
    None), the Windows icon to ico; with preview_to also the review page and the phone previews."""
    static = static or out
    out.mkdir(parents=True, exist_ok=True)
    static.mkdir(parents=True, exist_ok=True)
    (out / "icon").mkdir(exist_ok=True)
    turn, still = globe_svg(True), globe_svg(False)
    if preview_to is not None:
        (out / "globe_turn.svg").write_text(turn, encoding="utf-8")   # the vector globe standing still (not used now)
    (static / "globe_still.svg").write_text(still, encoding="utf-8")
    sizes = [ANIM_PX, SPIN_PX2] + ([GIF_PX] if preview_to is not None else [])
    frames = render_frames(sizes)
    save_webp(frames[ANIM_PX], static / "globe_turn.webp", quality=60)
    save_webp(frames[SPIN_PX2], static / "globe_spin.webp", quality=75)
    (out / "splash.html").write_text(splash_html(), encoding="utf-8")
    (out / "starting.html").write_text(starting_html(), encoding="utf-8")
    (out / "spinner.css").write_text(spinner_css(), encoding="utf-8")
    ims = {}
    for s in SIZES:
        ims[s] = render_icon(s)
        ims[s].save(out / "icon" / f"oced_{s}.png")
    ims[256].save(ico, format="ICO", sizes=[(s, s) for s in SIZES], append_images=[ims[s] for s in SIZES if s != 256])
    made = []
    if preview_to is not None:
        motion = motion or preview_to.parent / "motion"
        motion.mkdir(exist_ok=True)
        save_gif(frames[GIF_PX], motion / "globe_turning.gif")
        on_navy, glow = [], glow_layer(GIF_PX)
        for im in frames[GIF_PX]:
            flat = Image.new("RGBA", im.size, hexrgb(NAVY) + (255,))
            flat.alpha_composite(glow)
            flat.alpha_composite(im)
            on_navy.append(flat.convert("RGB"))
        save_webp(on_navy, motion / "globe_turning.webp", quality=60)
        check_sheet(frames[GIF_PX], motion / "check_turn.png")
        made = [motion / "globe_turning.gif", motion / "globe_turning.webp", motion / "check_turn.png"]
        preview_to.write_text(preview_html(out, version, motion), encoding="utf-8")
        made.append(preview_to)
    for f in sorted(set(out.rglob("*")) | set(static.rglob("*"))) + [ico] + made:
        if f.is_file() and f.suffix in (".svg", ".ico", ".html", ".css", ".webp", ".gif", ".png") and "icon" not in f.parts[-2:-1]:
            print(f"{f.name}  {f.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--version" in sys.argv:
        i = sys.argv.index("--version")
        args = [a for a in args if a != (sys.argv[i + 1] if i + 1 < len(sys.argv) else None)]
    if args:                                  # one folder for everything (and the review page beside it)
        out = Path(args[0])
        main(out, out / "oced.ico", out.parent / "preview.html" if "--preview" in sys.argv else None,
             read_version(here))
    elif "--preview" in sys.argv:
        sys.exit("--preview needs a folder: make_logo.py <folder> --preview (the app's folders get the assets only)")
    else:                                     # where OCED reads them: app/logo, app/static, app/oced.ico
        main(here, here.parent / "oced.ico", None, read_version(here), static=here.parent / "static")
