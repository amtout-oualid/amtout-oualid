#!/usr/bin/env python3
"""
render_pixel_cards.py - hand-drawn pixel-art SVG cards for the profile README.

    python scripts/render_pixel_cards.py            # animated cards  -> cards/pixel, cards/arcade
    STATIC=1 OUT=preview python scripts/render_pixel_cards.py   # one frame, for previews

Everything is drawn with <rect>s on a 4px grid, fonts are embedded as base64 WOFF
(Silkscreen, Pixelify Sans, VT323, Press Start 2P, all SIL OFL), and animation is CSS
keyframes + SMIL, which GitHub plays inside <img>. No scripts, no external requests.
"""
import base64, collections, datetime as dt, hashlib, json, math, os
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / os.environ.get("OUT", "cards")
STATIC = os.environ.get("STATIC") == "1"
U = 4  # one art pixel = 4 screen pixels

# ------------------------------------------------------------------ fonts --
FONT_FILES = {
    "silk": ("Silkscreen", 400, "silk.woff"),
    "silkb": ("Silkscreen", 700, "silk-b.woff"),
    "pix": ("Pixelify Sans", 400, "pixelify.woff"),
    "pixb": ("Pixelify Sans", 700, "pixelify-b.woff"),
    "vt": ("VT323", 400, "vt323.woff"),
    "ps2p": ("Press Start 2P", 400, "pressstart.woff"),
}
FAMILY_CSS = {
    "silk": "font-family:'Silkscreen',monospace",
    "silkb": "font-family:'Silkscreen',monospace;font-weight:700",
    "pix": "font-family:'Pixelify Sans',monospace",
    "pixb": "font-family:'Pixelify Sans',monospace;font-weight:700",
    "vt": "font-family:'VT323',monospace",
    "ps2p": "font-family:'Press Start 2P',monospace",
}

def font_css(keys):
    out = []
    for k in keys:
        fam, w, f = FONT_FILES[k]
        b64 = base64.b64encode((ROOT / "fonts" / f).read_bytes()).decode()
        out.append(f"@font-face{{font-family:'{fam}';font-weight:{w};src:url(data:font/woff;base64,{b64}) format('woff')}}")
    return "".join(out) + "".join(f".{k}{{{v}}}" for k, v in FAMILY_CSS.items() if k in keys)

try:
    from fontTools.ttLib import TTFont
    _TT = {k: TTFont(ROOT / "fonts" / v[2]) for k, v in FONT_FILES.items()}
except Exception:  # pragma: no cover
    _TT = {}

def tw(s, key, size, ls=0.0):
    """text width in px (for layout)."""
    f = _TT.get(key)
    if not f:
        return len(s) * size * 0.6
    cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    return sum(hmtx[cmap.get(ord(c), cmap.get(32))][0] for c in s) * size / upm + ls * max(len(s) - 1, 0)

def wrap(text, key, size, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if tw(t, key, size) > width and cur:
            lines.append(cur); cur = w
        else:
            cur = t
    return lines + ([cur] if cur else [])

def T(x, y, s, key, size, fill, anchor="start", extra="", ls=None, raw=False, kids=""):
    l = f' letter-spacing="{ls}"' if ls else ""
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    body = s if raw else escape(s)
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{key}" font-size="{size}" fill="{fill}"{a}{l}{extra}>{body}{kids}</text>'

# ---------------------------------------------------------------- palette --
PAGE = "#0d1117"
PANEL, PANEL2, BORDER = "#151b23", "#1b222c", "#262c36"
TEXT, SUB, MUTED, DIM = "#e6edf3", "#c9d1d9", "#8b949e", "#6e7681"
GREEN, GREEN_L, GREEN_D = "#3fb950", "#7ee787", "#238636"
BLUE, BLUE_L = "#388bfd", "#79c0ff"
CORAL, PINK, YELLOW, PURPLE, ORANGE = "#ff7b72", "#db61a2", "#f2cc60", "#a371f7", "#f0883e"
HEAT = ["#1c2330", "#0e4429", "#006d32", "#26a641", "#39d353"]

BASE_CSS = """
svg{shape-rendering:crispEdges}
.px{shape-rendering:crispEdges}
.smooth{shape-rendering:geometricPrecision}
@keyframes fadein{from{opacity:0}to{opacity:1}}
@keyframes rise{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
@keyframes popin{0%{opacity:0;transform:scale(.3)}70%{opacity:1;transform:scale(1.12)}100%{opacity:1;transform:none}}
@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}
@keyframes blinkB{0%,49%{opacity:0}50%,100%{opacity:1}}
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-5px)}}
@keyframes bobs{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}
@keyframes zfloat{0%{opacity:0;transform:translate(0,0)}15%{opacity:.9}100%{opacity:0;transform:translate(14px,-46px)}}
@keyframes steam{0%{opacity:0;transform:translateY(0)}20%{opacity:.75}100%{opacity:0;transform:translateY(-22px)}}
@keyframes drift{from{transform:translateX(-70px)}to{transform:translateX(250px)}}
@keyframes drift2{from{transform:translateX(-50px)}to{transform:translateX(250px)}}
@keyframes flick{0%,100%{opacity:.08}20%{opacity:.11}22%{opacity:.06}40%{opacity:.10}70%{opacity:.09}72%{opacity:.12}}
@keyframes breathe{0%,100%{transform:scaleY(1)}50%{transform:scaleY(1.07)}}
@keyframes sway{0%,100%{transform:rotate(0)}50%{transform:rotate(2.5deg)}}
@keyframes tail{0%,80%,100%{transform:rotate(0)}88%{transform:rotate(-12deg)}94%{transform:rotate(4deg)}}
@keyframes glow{0%,100%{opacity:.35}50%{opacity:.8}}
@keyframes dash{to{stroke-dashoffset:0}}
@keyframes march{to{stroke-dashoffset:-16}}
@keyframes shimmer{0%,100%{opacity:0}50%{opacity:.5}}
@keyframes scrglow{0%,100%{opacity:0}50%{opacity:.07}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""

def A(name, dur, delay=0.0, timing="linear", count="infinite", origin=None, fill="both"):
    """inline CSS animation (empty in STATIC mode)."""
    if STATIC:
        return ""
    o = f"transform-box:fill-box;transform-origin:{origin};" if origin else ""
    return f' style="animation:{name} {dur}s {timing} {delay:.2f}s {count} {fill};{o}"'

def svg(w, h, body, fonts=(), title="", css=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
            f'aria-label="{escape(title)}"><title>{escape(title)}</title><style>{font_css(fonts)}{BASE_CSS}{css}</style>{body}</svg>')

def save(rel, content):
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    print(f"  {rel:<34} {len(content)/1024:6.1f} KB")

def R(x, y, w, h, fill, extra=""):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{fill}"{extra}/>'

def UR(x, y, w, h, fill, extra=""):
    """rect in art-pixel units."""
    return R(x * U, y * U, w * U, h * U, fill, extra)

def sprite(rows, pal, x, y, s=U, extra=""):
    """rows of palette letters ('.' = transparent) -> merged horizontal runs."""
    out = []
    for j, row in enumerate(rows):
        i = 0
        while i < len(row):
            ch = row[i]
            if ch in ". ":
                i += 1; continue
            k = i
            while k < len(row) and row[k] == ch:
                k += 1
            out.append(f'<rect x="{x + i*s:g}" y="{y + j*s:g}" width="{(k-i)*s:g}" height="{s:g}" fill="{pal[ch]}"/>')
            i = k
    return f'<g{extra}>' + "".join(out) + "</g>"

def pixel_circle(cx, cy, r, fill, s=U):
    """filled circle snapped to an s-pixel grid."""
    out = []
    n = int(math.ceil(r / s))
    for j in range(-n, n):
        y = (j + 0.5) * s
        half = math.sqrt(max(r * r - y * y, 0))
        k = int(round(half / s))
        if k > 0:
            out.append(R(cx - k * s, cy + j * s, 2 * k * s, s, fill))
    return "".join(out)

def panel(x, y, w, h, fill=PANEL, stroke=BORDER, r=10, sw=1.5):
    return (f'<rect x="{x + sw/2:g}" y="{y + sw/2:g}" width="{w - sw:g}" height="{h - sw:g}" rx="{r}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}" class="smooth"/>')

def counter(x, y, value, key, size, fill, begin=0.4, frames=14, dur=1.0, anchor="start", suffix="", ls=None):
    """count-up number: one <text> per frame toggled with SMIL <set> (CSS can't change text)."""
    if STATIC:
        return T(x, y, f"{value}{suffix}", key, size, fill, anchor, ls=ls)
    out, step = [], dur / frames
    vals = [round(value * (1 - (1 - i / (frames - 1)) ** 3)) for i in range(frames)]
    for i, v in enumerate(vals):
        b = begin + i * step
        last = i == frames - 1
        end = "" if last else f' end="{b + step:.3f}s"'
        out.append(T(x, y, f"{v}{suffix}", key, size, fill, anchor, ls=ls, extra=' opacity="0"',
                     kids=f'<set attributeName="opacity" to="1" begin="{b:.3f}s"{end} fill="{"freeze" if last else "remove"}"/>'))
    return "".join(out)

# =============================================================== DATA ==
def contributions():
    return json.loads((ROOT / "data" / "contributions.json").read_text())

def stats():
    data = contributions()
    total = sum(d["count"] for d in data)
    active = sum(1 for d in data if d["count"])
    best = cur = 0
    for d in data:
        cur = cur + 1 if d["count"] else 0
        best = max(best, cur)
    current = 0
    for d in reversed(data):
        if d["count"]:
            current += 1
        elif current or d is data[-1]:
            if current:
                break
            continue
        else:
            break
    extra = {}
    p = ROOT / "data" / "profile.json"
    if p.exists():
        extra = json.loads(p.read_text())
    return {"total": total, "active": active, "best": best, "current": current,
            "repos": extra.get("public_repos", 9), "busiest": max(d["count"] for d in data)}

# ================================================================ ROOM ==
WALL, WALL_S = "#1d2133", "#222740"
FLOOR, FLOOR_TOP, FLOOR_LN, FLOOR_HL = "#3a2a1f", "#5b3f2b", "#2b1f17", "#45322a"
WOOD, WOOD_D, WOOD_L = "#7a5136", "#5a3a26", "#93643f"
FRAME, SKY, SKY_L = "#0f1117", "#7cc0ff", "#93ceff"
CREAM, INK = "#f2e9d6", "#1b1712"
MON, MON_D, SCREEN = "#3b4256", "#2a3040", "#0a1931"
CHAIR, CHAIR_D = "#3a404d", "#2c313b"
LEAF, LEAF_L, POT, POT_D = "#2ea043", "#56d364", "#a4552f", "#86421f"
CAT, CAT_D, CAT_L = "#f0a35e", "#d27f3c", "#f9c991"

CLOUD = ["....wwww....", "..wwwwwwww..", ".wwwwwwwwwww", "wwwwwwwwwwww", ".ssssssssss."]
SUN = ["..yyyy..", ".yyyyyy.", "yyyyyyyy", "yyyyyyyy", "yyyyyyyy", "yyyyyyyy", ".yyyyyy.", "..yyyy.."]
CAT_SPR = [
    "....................d..d",
    "...................ddddd",
    "...................ccccc",
    "....ccccccccccccccccckck",
    "...cccccccccccccccccclll",
    "..cddddddddccccccccccccc",
    "..ccccccccccccccccccccc.",
    "..ll.........ll.........",
]
ROBOT_FIG = [
    "...a....",
    "...a....",
    ".gggggg.",
    ".gwggwg.",
    ".gggggg.",
    "..gddg..",
    ".gggggg.",
    ".g.gg.g.",
]

MONITOR_LINES = [
    ("$ whoami", TEXT),
    ("oualid amtout - swe student", GREEN_L),
    ("into: AI, RAG pipelines, agents", GREEN_L),
    ('$ rag ask "penalty for theft?"', TEXT),
    ("> rewrite -> 2 sub-queries", GREEN_L),
    ("> retrieve top-7, rerank top-3", GREEN_L),
    ("> grounded answer + citations", GREEN_L),
    ("$ agent run --new-application", TEXT),
    ("> fetch -> parse -> github", GREEN_L),
    ("> anonymize -> judge -> score", GREEN_L),
    ("> saved to ERP, human decides", GREEN_L),
    ("$ snapjob --feed", TEXT),
    ("> offers, profiles, reviews", GREEN_L),
    ("$ git log --oneline -3", TEXT),
    ("rag: query decomposition", GREEN_L),
    ("agent: rubric scoring engine", GREEN_L),
]

def room_base(clip_id="room", right_side="shelves", sign="OUALID AMTOUT", screen_lines=MONITOR_LINES, W=880, H=448):
    b = [f'<defs><clipPath id="{clip_id}"><rect width="{W}" height="{H}" rx="12"/></clipPath>'
         f'<clipPath id="glass"><rect x="{10*U}" y="{14*U}" width="{48*U}" height="{38*U}"/></clipPath>'
         f'<clipPath id="scr"><rect x="{83*U}" y="{29*U}" width="{56*U}" height="{31*U}"/></clipPath></defs>',
         f'<g clip-path="url(#{clip_id})">']
    # wall + stripes
    b.append(R(0, 0, W, 88 * U, WALL))
    b.append("".join(R(x * U, 0, U, 88 * U, WALL_S) for x in range(4, 220, 9)))
    # floor
    b.append(R(0, 88 * U, W, H - 88 * U, FLOOR))
    b.append(R(0, 88 * U, W, U, FLOOR_TOP))
    for i, yy in enumerate((95, 101, 107)):
        b.append(R(0, yy * U, W, 2, FLOOR_LN))
        b.append(R(0, (yy - 6) * U + 6, W, 2, FLOOR_HL))
    for row, yy in enumerate((89, 95, 101, 107)):
        for x in range((row * 17) % 46, 220, 46):
            b.append(R(x * U, yy * U, 2, 6 * U, FLOOR_LN))
    # window
    b.append(UR(8, 12, 52, 42, FRAME))
    for (x, y) in ((10, 14), (35, 14), (10, 34), (35, 34)):
        b.append(UR(x, y, 23, 18, SKY))
        b.append(UR(x, y, 23, 1, SKY_L))
    b.append(sprite(SUN, {"y": "#ffd84d"}, 47 * U, 18 * U))
    clouds = [sprite(CLOUD, {"w": "#ffffff", "s": "#dcecff"}, 10 * U, 16 * U, extra=A("drift", 26, -6)),
              sprite(CLOUD[1:], {"w": "#ffffff", "s": "#dcecff"}, 10 * U, 38 * U, s=3, extra=A("drift2", 34, -20))]
    if STATIC:
        clouds = [sprite(CLOUD, {"w": "#ffffff", "s": "#dcecff"}, 13 * U, 16 * U),
                  sprite(CLOUD[1:], {"w": "#ffffff", "s": "#dcecff"}, 40 * U, 38 * U, s=3)]
    b.append(f'<g clip-path="url(#glass)">{"".join(clouds)}</g>')
    b.append(UR(33, 14, 2, 38, FRAME) + UR(10, 32, 48, 2, FRAME))  # cross bars over the clouds
    b.append(UR(6, 54, 56, 3, WOOD) + UR(6, 54, 56, 0.5, WOOD_L) + UR(6, 56.5, 56, 0.5, WOOD_D))
    # sign
    b.append(UR(66, 10, 82, 13, INK) + UR(67, 11, 80, 11, CREAM))
    b.append(UR(68, 12, 1, 1, "#c9bea6") + UR(145, 12, 1, 1, "#c9bea6") + UR(68, 20, 1, 1, "#c9bea6") + UR(145, 20, 1, 1, "#c9bea6"))
    size = 34
    while tw(sign, "silk", size, 2) > 74 * U and size > 18:
        size -= 1
    b.append(T(107 * U, 16.5 * U + size * 0.36, sign, "silk", size, INK, "middle", ls=2))
    # lamp + light cone
    cone_anim = ' opacity=".09"' if STATIC else A("flick", 5, 0)
    b.append(f'<polygon points="{70*U},{37*U} {80*U},{37*U} {94*U},{65*U} {58*U},{65*U}" fill="#fff6d0" class="smooth"{cone_anim}/>')
    b.append(UR(71, 33, 8, 1, "#f7d774") + UR(70, 34, 10, 3, "#f2c94c") + UR(69, 36, 12, 1, "#d9a92e"))
    b.append(UR(74, 37, 1.5, 28, "#6e7681") + UR(71, 64, 8, 1, "#565d68"))
    # monitor
    b.append(UR(81, 27, 60, 35, MON) + UR(82, 28, 58, 33, MON_D) + UR(83, 29, 56, 31, SCREEN))
    lines = screen_lines
    lh, x0, y0 = 15, 83 * U + 8, 29 * U + 15
    txt = "".join(T(x0, y0 + i * lh, s, "vt", 15, c) for i, (s, c) in enumerate(lines + lines))
    period = len(lines) * 1.55
    scroll = "" if STATIC else (f' style="animation:scr {period:.1f}s linear infinite"')
    css_scroll = f"@keyframes scr{{from{{transform:translateY(0)}}to{{transform:translateY(-{len(lines)*lh}px)}}}}"
    b.append(f'<g clip-path="url(#scr)"><g{scroll}>{txt}</g>'
             + "".join(R(83 * U, 29 * U + k, 56 * U, 1, "#000000", ' opacity=".18"') for k in range(0, 31 * U, 3))
             + (f'<rect x="{83*U}" y="{29*U}" width="{56*U}" height="{31*U}" fill="#79c0ff" opacity="0"{A("scrglow", 7, 1, "ease-in-out")}/>' if not STATIC else "")
             + '</g>')
    b.append(UR(109, 62, 4, 3, MON_D) + UR(101, 64, 20, 1, MON))
    # mug + steam
    b.append(UR(136, 58, 6, 7, "#e9e4d8") + UR(136, 58, 6, 1, "#6b4a33") + UR(142, 59.5, 1.5, 1, "#e9e4d8")
             + UR(143, 59.5, 0.75, 3, "#e9e4d8") + UR(142, 62, 1.5, 1, "#e9e4d8") + UR(136, 64, 6, 1, "#cfc8b8"))
    for i, xx in enumerate((137.5, 139.5, 138.5)):
        b.append(f'<rect x="{xx*U:g}" y="{54*U:g}" width="{U/2*1.5:g}" height="{U:g}" fill="#c9d1d9" opacity="{0 if not STATIC else .5}"{A("steam", 2.4, i*0.8, "ease-out")}/>')
    # desk
    b.append(UR(65, 65, 91, 6, WOOD) + UR(65, 65, 91, 1, WOOD_L) + UR(65, 70, 91, 1, WOOD_D))
    b.append(UR(69, 71, 3, 17, WOOD_D) + UR(149, 71, 3, 17, WOOD_D))
    # chair
    b.append(UR(121.5, 60.5, 7, 2.5, CHAIR) + UR(123.75, 63, 2.5, 10, CHAIR_D) + UR(110, 73, 18, 3, CHAIR) + UR(110, 75.5, 18, 0.5, CHAIR_D)
             + UR(117, 76, 3, 11, CHAIR_D) + UR(111, 87, 15, 1, CHAIR))
    # plant
    leaves = (UR(41, 61, 1.5, 16, LEAF) + UR(35, 64, 6, 2, LEAF) + UR(35, 64, 6, 0.75, LEAF_L) + UR(42.5, 62.5, 6, 2, LEAF)
              + UR(42.5, 62.5, 6, 0.75, LEAF_L) + UR(34, 69, 7, 2, LEAF) + UR(34, 69, 7, 0.75, LEAF_L) + UR(42.5, 68, 7, 2, LEAF)
              + UR(42.5, 68, 7, 0.75, LEAF_L) + UR(38, 73.5, 3, 2, LEAF) + UR(39.5, 59.5, 4, 1.5, LEAF_L))
    b.append(f'<g{A("sway", 6, 0, "ease-in-out", origin="50% 100%")}>{leaves}</g>')
    b.append(UR(34, 77, 15, 2, POT_D) + UR(35, 79, 13, 9, POT) + UR(35, 79, 2, 9, "#b8653a"))
    # right side
    if right_side == "shelves":
        b.append(shelves())
        b.append(clock(190 * U, 16 * U))
        b.append(cat(170 * U, 79 * U))
    else:
        b.append(clock(158 * U, 16 * U))
        b.append(arcade_cabinet(165, 30))
        b.append(cat(172 * U, 21 * U))
    b.append(T(W - 12, H - 10, "amtout-oualid", "vt", 14, "#6e7681", "end"))
    b.append("</g>")
    return "".join(b), css_scroll

def shelves():
    b = []
    for yy in (43, 61):
        b.append(UR(168, yy, 44, 3, WOOD) + UR(168, yy, 44, 0.75, WOOD_L) + UR(168, yy + 2.25, 44, 0.75, WOOD_D))
    books = [(169, 31, 6, "#e5533d", "#b83d2b"), (175.5, 33, 4, "#f2cc60", "#c9a640"), (180, 32, 4, "#3d7cc9", "#2b5d9c"),
             (184.5, 31, 4, "#2f8f4e", "#22693a"), (189, 34, 3.5, "#8957e5", "#6a3fc0"), (193, 33, 3.5, "#b07219", "#86560f")]
    for (x, y, w, c, d) in books:
        b.append(UR(x, y, w, 43 - y, c) + UR(x, y + 2, w, 1, d) + UR(x, 43 - 3, w, 1, d))
    # little robot figurine (AI) with a blinking antenna
    b.append(sprite(ROBOT_FIG, {"a": "#8b949e", "g": "#8b949e", "w": "#79c0ff", "d": "#30363d"}, 200 * U, 35 * U, s=U))
    b.append(f'<rect x="{203*U}" y="{34*U}" width="{U*1.5:g}" height="{U:g}" fill="#ff7b72"{A("blink", 1.4, 0, "steps(1)")}/>')
    # lower shelf: server box with LEDs + small cactus
    b.append(UR(171, 54, 12, 7, "#2d333b") + UR(171, 54, 12, 1, "#3d444d") + UR(172, 56, 10, 1, "#22272e") + UR(172, 58.5, 10, 1, "#22272e"))
    for i, c in enumerate(("#3fb950", "#f2cc60", "#3fb950")):
        b.append(f'<rect x="{(173 + i*2.5)*U:g}" y="{56.5*U:g}" width="{U:g}" height="{U:g}" fill="{c}"{A("blink", 0.9 + i*0.35, i*0.2, "steps(1)")}/>')
    b.append(UR(200, 56, 5, 5, "#a4552f") + UR(201, 51, 3, 5, "#2ea043") + UR(199.5, 52.5, 1.5, 2, "#2ea043") + UR(204, 53, 1.5, 2, "#2ea043"))
    return "".join(b)

def clock(cx, cy):
    b = [pixel_circle(cx, cy, 30, INK), pixel_circle(cx, cy, 25, CREAM)]
    for a in range(0, 360, 90):
        x = cx + math.sin(math.radians(a)) * 20; y = cy - math.cos(math.radians(a)) * 20
        b.append(R(round(x / 2) * 2 - 2, round(y / 2) * 2 - 2, 4, 4, "#8b8371"))
    hour = f'<rect x="{cx-2}" y="{cy-14}" width="4" height="15" fill="{INK}" transform="rotate(-60 {cx} {cy})"/>'
    minute = (f'<rect x="{cx-2}" y="{cy-20}" width="4" height="21" fill="{INK}">'
              + ("" if STATIC else f'<animateTransform attributeName="transform" type="rotate" from="60 {cx} {cy}" to="420 {cx} {cy}" dur="30s" repeatCount="indefinite"/>')
              + '</rect>')
    if STATIC:
        minute = minute.replace('fill="#1b1712">', f'fill="#1b1712" transform="rotate(60 {cx} {cy})">')
    b.append(f'<g class="smooth">{hour}{minute}</g>' + R(cx - 3, cy - 3, 6, 6, "#c0392b"))
    return "".join(b)

def cat(x, y, zcolor="#8b949e"):
    """sleeping cat (loaf), head on the right; x,y = top-left in px, floor at y+9u."""
    u = U
    body = [R(x + 3*u, y + 3*u, 16*u, u, CAT), R(x + 1*u, y + 4*u, 19*u, 5*u, CAT),
            R(x + 1*u, y + 8*u, 19*u, u, CAT_D),
            R(x + 5*u, y + 3*u, u, 2*u, CAT_D), R(x + 9*u, y + 3*u, u, 2*u, CAT_D), R(x + 13*u, y + 3*u, u, 2*u, CAT_D),
            R(x + 2*u, y + 5*u, 3*u, u, CAT_L)]
    head = [R(x + 18*u, y + 1*u, 7*u, 6*u, CAT), R(x + 18*u, y, 2*u, u, CAT), R(x + 23*u, y, 2*u, u, CAT),
            R(x + 18*u, y - 1*u, u, u, CAT_D), R(x + 24*u, y - 1*u, u, u, CAT_D),
            R(x + 19*u, y + 3*u, 2*u, 2, INK), R(x + 22*u, y + 3*u, 2*u, 2, INK),
            R(x + 21*u, y + 4.5*u, u, u, "#e8836b"), R(x + 24*u, y + 5*u, u, u, CAT_L),
            R(x + 19*u, y + 7*u, 4*u, 2*u, CAT_L), R(x + 19*u, y + 8.5*u, 4*u, 0.5*u, CAT_D)]
    tail = (f'<g{A("tail", 5, 0, "ease-in-out", origin="100% 50%")}>'
            + R(x - 5*u, y + 8*u, 7*u, u, CAT_D) + R(x - 6*u, y + 7*u, 2*u, u, CAT) + "</g>")
    b = [tail, f'<g{A("breathe", 3.2, 0, "ease-in-out", origin="50% 100%")}>{"".join(body)}</g>', "".join(head)]
    for i, (sz, dx) in enumerate(((14, 0), (18, 7), (22, 14))):
        if STATIC:
            if i == 1:
                b.append(T(x + 27 * u, y - 4 * u, "Z", "silk", 20, DIM))
            continue
        b.append(f'<g style="animation:zfloat 3.6s ease-out {i*1.2:.1f}s infinite both">' + T(x + 26 * u + dx, y, "Z", "silk", sz, zcolor) + "</g>")
    return "".join(b)

def card_room(theme="pixel"):
    body, css = room_base()
    save(f"{theme}/room.svg", svg(880, 448, body, ("silk", "vt"),
                                   "Oualid Amtout's pixel studio: the monitor replays what my AI projects do", css))

# ============================================================== AVATAR ==
def avatar_cells():
    rows = (ROOT / "data" / "avatar_grid.txt").read_text().strip().split("|")
    return [[rows[j][i*3:i*3+3] for i in range(len(rows))] for j in range(len(rows))]

def avatar(x, y, size, frame="#f0f6fc", fw=4):
    g = avatar_cells(); n = len(g); c = size / n
    out = [R(x - fw, y - fw, size + 2*fw, size + 2*fw, frame)]
    for j in range(n):
        i = 0
        while i < n:
            col = g[j][i]; k = i
            while k < n and g[j][k] == col:
                k += 1
            out.append(f'<rect x="{x + i*c:.2f}" y="{y + j*c:.2f}" width="{(k-i)*c + .3:.2f}" height="{c + .3:.2f}" fill="#{col[0]*2}{col[1]*2}{col[2]*2}"/>')
            i = k
    return "".join(out)

# ======================================================== STUDIO CARDS ==
def caret(x, y, h, color=GREEN):
    return f'<rect x="{x:g}" y="{y:g}" width="{h*0.55:g}" height="{h:g}" fill="{color}"{A("blink", 1.1, 0, "steps(1)")}/>'

def card_about(theme="pixel", label="> ABOUT", title_color=GREEN, bg=PANEL, stroke=BORDER, corner=None):
    W, H = 880, 232
    st = stats()
    b = [panel(0, 0, W, H, bg, stroke)]
    b.append(T(36, 52, label, "silk", 17, title_color, ls=1))
    b.append(caret(36 + tw(label, "silk", 17, 1) + 8, 39, 15, title_color))
    if corner:
        b.append(corner)
    b.append(T(36, 98, "Oualid Amtout", "pixb", 34, TEXT))
    b.append(T(36, 134, "Software engineering student at INPT, Rabat.", "pix", 18, SUB))
    b.append(T(36, 158, "I build AI systems: advanced RAG pipelines and agents.", "pix", 18, SUB))
    meta = f"{st['repos']} repositories \u00b7 {st['total']} contributions this year \u00b7 ex-ERP intern"
    b.append(T(36, 200, meta, "vt", 19, MUTED))
    b.append(avatar(W - 36 - 128, 50, 128))
    if not STATIC:  # CRT sweep over the portrait
        b.append(f'<rect x="{W-36-128}" y="50" width="128" height="10" fill="#ffffff" opacity=".10" '
                 f'style="animation:sweep 4s linear 1s infinite"/>')
    css = "@keyframes sweep{from{transform:translateY(0)}to{transform:translateY(118px)}}"
    save(f"{theme}/about.svg", svg(W, H, "".join(b), ("silk", "pix", "pixb", "vt"),
                                   "About Oualid Amtout: software engineering student at INPT building AI systems", css))

def card_hud(theme="pixel", label_color=MUTED, num_color=TEXT, bg=PANEL, stroke=BORDER):
    W, H = 880, 92
    st = stats()
    items = [(st["total"], "", "CONTRIBUTIONS"), (st["repos"], "", "REPOSITORIES"), (2, "", "AI SYSTEMS"), (st["best"], "D", "BEST STREAK")]
    b = [panel(0, 0, W, H, bg, stroke)]
    for i, (v, suf, lab) in enumerate(items):
        x = 28 + i * 214
        b.append(counter(x, 50, v, "silk", 34, num_color, begin=0.3 + i * 0.15, suffix=suf))
        b.append(T(x, 76, lab, "silk", 14, label_color, ls=1))
    save(f"{theme}/hud.svg", svg(W, H, "".join(b), ("silk",), f"{st['total']} contributions, {st['repos']} repositories, 2 AI systems, best streak {st['best']} days"))

def card_header(name, label, theme="pixel", color=GREEN, line="#30363d"):
    W, H = 880, 58
    b = [T(4, 40, ">", "silk", 30, color)]
    b.append(f'<g{A("blink", 1.4, 0, "steps(1)") if False else ""}>' + T(40, 40, label, "silk", 30, color, ls=1) + "</g>")
    x0 = 40 + tw(label, "silk", 30, 1) + 22
    march = "" if STATIC else ' style="animation:march 1.2s linear infinite"'
    b.append(f'<line x1="{x0:.0f}" y1="29" x2="{W}" y2="29" stroke="{line}" stroke-width="2" stroke-dasharray="8 8"{march}/>')
    save(f"{theme}/header-{name}.svg", svg(W, H, "".join(b), ("silk",), label.title()))

def invader(seed, light, mid):
    """11x9 symmetric space-invader identicon with a 2-frame walk, coloured per project."""
    h = hashlib.sha256(seed.encode()).digest()
    bits = iter(b for byte in h for b in ((byte >> k) & 1 for k in range(8)))
    rows_a, rows_b = [], []
    for j in range(9):
        half = []
        for i in range(6):
            p = next(bits)
            q = next(bits)
            on = p or (2 <= j <= 6 and i >= 3 and q)
            if j in (0,) and i < 3:
                on = False
            half.append("l" if on and (q or j < 3) else ("m" if on else "."))
        row = half + half[-2::-1]
        rows_a.append("".join(row))
    rows_b = [r for r in rows_a[:6]]
    for j in range(6, 9):
        r = list(rows_a[j])
        r = r[1:] + ["."] if j % 2 else ["."] + r[:-1]
        rows_b.append("".join(r))
    # make the walk symmetric again
    rows_b = [r[:6] + r[:5][::-1] for r in rows_b]
    return rows_a, rows_b, {"l": light, "m": mid}

PROJECTS = [
    dict(key="rag", title="LegalTech RAG", repo="chatBotJuridiques-RAG-PFA", tag="AI / RAG", lang="Python", lang_c="#3572A5",
         accent=BLUE, light="#79c0ff", mid="#388bfd", tile="#13294a",
         desc="AI legal assistant for Moroccan law: vision OCR, query rewriting, reranking and cited answers."),
    dict(key="agent", title="Talently", repo="SAP_HCM_Project", tag="AI AGENT", lang="Python", lang_c="#3572A5",
         accent=CORAL, light="#ffa198", mid="#f85149", tile="#3d1616",
         desc="Recruiting system that plugs into an ERP: an AI agent reads, checks and scores resumes."),
    dict(key="snapjob", title="SnapJob", repo="backend-SnapJob", tag="WEB / SOCIAL", lang="EJS", lang_c="#a91e50",
         accent=PINK, light="#f778ba", mid="#bf4b8a", tile="#3a1230",
         desc="LinkedIn-style job platform: recruiters post offers, candidates apply with built-in profiles."),
]
THIRD = 880 / 3

def third_pad(i):
    return [(0, 8), (4, 4), (8, 0)][i]

def card_project(i, p, theme="pixel", bg=PANEL, stroke=BORDER, H=212):
    l, r = third_pad(i); w = THIRD - l - r
    b = [panel(l, 0, w, H, bg, stroke)]
    b.append(f'<rect x="{l+16}" y="16" width="64" height="64" rx="6" fill="{p["tile"]}" class="smooth"/>')
    ra, rb, pal = invader(p["repo"], p["light"], p["mid"])
    fa = sprite(ra, pal, l + 16 + 4.5, 16 + 9.5, s=5, extra="" if STATIC else ' style="animation:blink 1.2s steps(1) infinite"')
    fb = "" if STATIC else sprite(rb, pal, l + 16 + 4.5, 16 + 9.5, s=5, extra=' style="animation:blinkB 1.2s steps(1) infinite"')
    b.append(fa + fb)
    b.append(T(l + 92, 38, p["title"], "pixb", 19, TEXT))
    repo = p["repo"]
    while tw(repo, "vt", 17) > w - 104 and len(repo) > 4:
        repo = repo[:-2] + "\u2026" if not repo.endswith("\u2026") else repo[:-2] + "\u2026"
    b.append(T(l + 92, 58, repo, "vt", 17, MUTED))
    tg = tw(p["tag"], "silk", 10, 1) + 14
    b.append(f'<rect x="{l+92}" y="66" width="{tg:.0f}" height="18" fill="none" stroke="{p["accent"]}" stroke-width="2"/>')
    b.append(T(l + 99, 79, p["tag"], "silk", 10, p["accent"], ls=1))
    for k, ln in enumerate(wrap(p["desc"], "pix", 14.5, w - 34)[:4]):
        b.append(T(l + 16, 112 + k * 20, ln, "pix", 14.5, SUB))
    b.append(T(l + 16, H - 16, "VIEW REPO >", "silk", 11, GREEN, ls=1))
    lx = l + w - 16 - tw(p["lang"], "vt", 17)
    b.append(R(lx - 16, H - 27, 10, 10, p["lang_c"]) + T(lx, H - 17, p["lang"], "vt", 17, MUTED))
    save(f"{theme}/project-{p['key']}.svg", svg(THIRD, H, "".join(b), ("silk", "pix", "pixb", "vt"), f"{p['title']}: {p['desc']}"))

TOOLBOX = [
    ("AI", BLUE, ["Python", "FastAPI", "ChromaDB", "OCR", "Pydantic", "Ollama", "Gemini API", "OpenAI API", "BGE"], []),
    ("SOFTWARE ENG", TEXT, ["React", "Vite", "Tailwind", "Node.js", "Express", "Spring Boot", "Java", "JavaFX"], ["ABAP RAP", "SAP BTP"]),
    ("DEVOPS", GREEN, ["Docker", "Kubernetes"], []),
]

def cartridge(x, y, label, color, size=12, dim=False):
    w = tw(label.upper(), "silk", size, 1) + 24
    h = 30
    c = DIM if dim else color
    fill = "#11161d" if dim else PANEL2
    g = (R(x + 4, y, w - 8, 4, c) + R(x, y + 4, w, h - 8, c) + R(x + 4, y + h - 4, w - 8, 4, c)
         + R(x + 4, y + 4, w - 8, h - 8, fill) + R(x + 2, y + 6, 2, h - 12, fill) + R(x + w - 4, y + 6, 2, h - 12, fill)
         + R(x + 8, y + 4, 6, 2, c) + T(x + 12, y + h / 2 + size * 0.38, label.upper(), "silk", size, MUTED if dim else TEXT, ls=1))
    return g, w

def card_toolbox(theme="pixel", bg=PANEL, stroke=BORDER, arcade=False):
    W = 880
    b, y, k = [], 34, 0
    for (lab, col, items, dim_items) in TOOLBOX:
        b.append(R(36, y + 9, 10, 10, col if col != TEXT else "#c9d1d9") + T(54, y + 19, lab, "silk", 13, TEXT, ls=1))
        x, ly = 220, y
        for it, dim in [(it, False) for it in items] + [(it, True) for it in dim_items]:
            g, w = cartridge(0, 0, it, col if col != TEXT else "#8b949e", dim=dim)
            if x + w > W - 36:
                x = 220; ly += 42
            if dim and it == dim_items[0]:
                lbl = "ERP:"
                if x + tw(lbl, "silk", 11) + 10 + w > W - 36:
                    x = 220; ly += 42
                b.append(T(x, ly + 20, lbl, "silk", 11, DIM)); x += tw(lbl, "silk", 11) + 10
            bob = A("bobs", 2.6, (k % 7) * 0.25, "ease-in-out")
            b.append(f'<g transform="translate({x:.0f} {ly})"><g{bob}>{g}</g></g>')
            x += w + 10; k += 1
        y = ly + 58
    H = y + 6
    frame = arcade_panel(W, H) if arcade else panel(0, 0, W, H, bg, stroke)
    save(f"{theme}/toolbox.svg", svg(W, H, frame + "".join(b), ("silk",),
                                     "Toolbox: Python, FastAPI, ChromaDB, OCR, Pydantic, Ollama, Gemini, OpenAI, BGE, React, Node.js, Spring Boot, Docker, Kubernetes"))

def card_activity(theme="pixel", label="> ACTIVITY", label_color=GREEN, bg=PANEL, stroke=BORDER, heat=HEAT, coins=False, arcade=False):
    W, H = 880, 262
    data = contributions(); st = stats()
    end = dt.date.fromisoformat(data[-1]["date"])
    start = end - dt.timedelta(days=end.weekday() + 1 + 25 * 7)
    days = {d["date"]: d for d in data}
    b = [arcade_panel(W, H) if arcade else panel(0, 0, W, H, bg, stroke), T(36, 52, label, "silk", 17, label_color, ls=1)]
    cell, gap, gx, gy = 15, 3, 36, 84
    week_tot = []
    for wk in range(26):
        tot = 0
        for d in range(7):
            day = start + dt.timedelta(days=wk * 7 + d)
            if day > end:
                continue
            rec = days.get(day.isoformat(), {"level": 0, "count": 0}); tot += rec["count"]
            b.append(f'<rect x="{gx + wk*(cell+gap)}" y="{gy + d*(cell+gap)}" width="{cell}" height="{cell}" fill="{heat[rec["level"]]}"'
                     f'{A("popin", .35, .2 + wk*.04 + d*.01, "ease-out", 1, "center")}><title>{rec["count"]} on {day}</title></rect>')
        week_tot.append(tot)
    if coins:
        top = sorted(range(26), key=lambda k: -week_tot[k])[:3]
        for k in top:
            if week_tot[k]:
                cx = gx + k * (cell + gap) + 3
                b.append(f'<g{A("bobs", 1.6, k*.1, "ease-in-out")}>' + R(cx + 2, gy - 22, 6, 12, "#f2cc60") + R(cx, gy - 20, 10, 8, "#f2cc60") + R(cx + 4, gy - 19, 2, 6, "#c9a640") + "</g>")
    sx = 560
    items = [("CURRENT STREAK", f"{st['current']} days"), ("BEST STREAK", f"{st['best']} days"), ("THIS YEAR", f"{st['total']}")]
    if label.startswith("LEVEL"):
        items = [("COMBO", f"{st['current']} days"), ("BEST COMBO", f"{st['best']} days"), ("SCORE THIS YEAR", f"{st['total']}")]
    for i, (lab, val) in enumerate(items):
        y = 96 + i * 52
        b.append(T(sx, y, lab, "silk", 11, MUTED, ls=1))
        b.append(T(sx, y + 26, val, "pixb", 24, TEXT))
    save(f"{theme}/activity.svg", svg(W, H, "".join(b), ("silk", "pixb"), f"Last 26 weeks of contributions, best streak {st['best']} days, {st['total']} this year"))

# ============================================================ DIAGRAMS ==
NODE_BG, SHADOW, WIRE = "#161b22", "#07090d", "#3b4452"

ICONS = {
    "doc": (["wwwwww..", "wppppfw.", "wppppffw", "wppppppw", "wrrrrrrw", "wrrrrrrw", "wppppppw", "wpkkkkpw", "wppppppw", "wwwwwwww"],
            {"w": "#e6edf3", "p": "#c9d1d9", "f": "#8b949e", "r": "#f85149", "k": "#8b949e"}),
    "lines": (["wwwwwwww", "wppppppw", "wkkkkkpw", "wppppppw", "wkkkkppw", "wppppppw", "wkkkkkpw", "wppppppw", "wkkkppppw"[:8], "wwwwwwww"],
              {"w": "#e6edf3", "p": "#c9d1d9", "k": "#6e7681"}),
    "eye": (["...wwww...", ".ww....ww.", "w..bbbb..w", "w.bbkkbb.w", "w.bbkkbb.w", "w..bbbb..w", ".ww....ww.", "...wwww..."],
            {"w": "#e6edf3", "b": "#79c0ff", "k": "#0d1117"}),
    "diamond": (["....yy....", "...yyyy...", "..yyyyyy..", ".yyyyyyyy.", "yyyyyyyyyy", "yyyyyyyyyy", ".yyyyyyyy.", "..yyyyyy..", "...yyyy...", "....yy...."],
                {"y": "#f2cc60"}),
    "xml": (["..g......g..", ".g...g....g.", "g...g......g", ".g.g......g.", "..g......g.."], {"g": "#7ee787"}),
    "vec": (["b.c.b.c.", "........", "c.b.c.b.", "........", "b.c.b.c.", "........", "c.b.c.b."], {"b": "#79c0ff", "c": "#d2a8ff"}),
    "db": ([".GGGGGGGG.", "GggggggggG", ".GGGGGGGG.", "GggggggggG", "GggggggggG", ".GGGGGGGG.", "GggggggggG", "GggggggggG", ".GGGGGGGG."],
           {"G": "#2ea043", "g": "#56d364"}),
    "bubble": (["wwwwwwwwww", "wbbbbbbbbw", "wbbbbbbbbw", "wbbbbbbbbw", "wbbbbbbbbw", "wwwwbbwwww", "....bw....", "....w....."],
               {"w": "#e6edf3", "b": "#30363d"}),
    "pencil": ([".......yy.", "......yyyk", ".....yyyk.", "....yyyk..", "...yyyk...", "..pyyk....", ".ppk......", "kk........"],
               {"y": "#f2cc60", "k": "#d29922", "p": "#f0b6a0"}),
    "lens": ([".wwww.....", "w....w....", "w.bb.w....", "w.bb.w....", "w....w....", ".wwww.....", ".....hh...", "......hh..", ".......hh."],
             {"w": "#e6edf3", "b": "#79c0ff", "h": "#d29922"}),
    "podium": (["...ggg....", "...ggg....", "bbbggg....", "bbbgggooo.", "bbbgggooo.", "bbbgggooo."], {"g": "#f2cc60", "b": "#c9d1d9", "o": "#d29922"}),
    "funnel": (["wwwwwwwwww", ".wwwwwwww.", "..wwwwww..", "...wwww...", "....ww....", "....ww....", "....ww...."], {"w": "#79c0ff"}),
    "chip": ([".p.p.p.p.", "ppppppppp", ".cccccccp", "pcwwwwwc.", ".cwkkkwcp", "pcwwwwwc.", ".cccccccp", "ppppppppp", ".p.p.p.p."],
             {"p": "#8b949e", "c": "#a371f7", "w": "#d2a8ff", "k": "#0d1117"}),
    "check": (["wwwwwwwwww", "wbbbbbbbgw", "wbbbbbbggw", "wgbbbbggbw", "wggbbggbbw", "wbgggbbbbw", "wwwwbbwwww", "....bw....", "....w....."],
              {"w": "#e6edf3", "b": "#30363d", "g": "#3fb950"}),
    "bell": (["....yy....", "...yyyy...", "..yyyyyy..", "..yyyyyy..", ".yyyyyyyy.", "yyyyyyyyyy", "....kk...."], {"y": "#f2cc60", "k": "#d29922"}),
    "download": (["...bb...", "...bb...", "...bb...", ".bbbbbb.", "..bbbb..", "...bb...", "w......w", "wwwwwwww"], {"b": "#79c0ff", "w": "#e6edf3"}),
    "braces": (["..ww...ww..", ".w.......w.", ".w.......w.", "w..g.g.g..w", ".w.......w.", ".w.......w.", "..ww...ww.."], {"w": "#e6edf3", "g": "#7ee787"}),
    "branch": ([".g.....g.", "ggg...ggg", ".g.....g.", ".g....g..", ".g...g...", ".g..g....", ".gg......", ".g.......", "ggg......", ".g......."], {"g": "#7ee787"}),
    "mask": (["wwwwwwwwwwww", "wbbbbwkkkkkw", "wbbbbwwwwwww", "wbbbbwkkkkkw", "wbbbbwwwwwww", "wwwwwwkkkkww", "wwwwwwwwwwww"],
             {"w": "#c9d1d9", "b": "#6e7681", "k": "#0d1117"}),
    "clip": (["..kkkk..", "wwkwwkww", "wppppppw", "wpgpkkpw", "wppppppw", "wpgpkkpw", "wppppppw", "wpgpkkpw", "wppppppw", "wwwwwwww"],
             {"k": "#8b949e", "w": "#e6edf3", "p": "#30363d", "g": "#3fb950"}),
    "calc": (["wwwwwwww", "wggggggw", "wggggggw", "wwwwwwww", "wkwkwkww", "wwwwwwww", "wkwkwkww", "wwwwwwww", "wkwkwrrw", "wwwwwwww"],
             {"w": "#c9d1d9", "g": "#3fb950", "k": "#30363d", "r": "#f85149"}),
    "erp": (["..wwwwww..", ".wkkkkkkw.", "wwwwwwwwww", "wkwkwkwkww", "wwwwwwwwww", "wkwkwkwkww", "wwwwwwwwww", "wkwkwyywww", "wwwwwyywww"],
            {"w": "#8b949e", "k": "#30363d", "y": "#f2cc60"}),
    "person": (["...ss...", "..ssss..", "..ssss..", "...ss...", ".bbbbbb.", "bbbbbbbb", "bbbbbbbb", "bb.bb.bb", ".b....b."], {"s": "#f9c991", "b": "#3fb950"}),
    "feed": (["wwwwwwwwww", "wpkkkkkkkw", "wpkkkkkw.w", "wwwwwwwwww", "wpkkkkkkkw", "wpkkkkw..w", "wwwwwwwwww"], {"w": "#8b949e", "p": "#db61a2", "k": "#6e7681"}),
    "lock": (["..wwww..", ".w....w.", ".w....w.", "yyyyyyyy", "yyykkyyy", "yyykkyyy", "yyyyyyyy"], {"w": "#c9d1d9", "y": "#f2cc60", "k": "#6b4a00"}),
}

def icon(name, cx, cy, s=3):
    rows, pal = ICONS[name]
    w = max(len(r) for r in rows) * s; h = len(rows) * s
    return sprite(rows, pal, round(cx - w / 2), round(cy - h / 2), s=s)

def dotgrid(W, H, step=16, color="#1a212b", y0=0, pid="dots"):
    return (f'<defs><pattern id="{pid}" width="{step}" height="{step}" patternUnits="userSpaceOnUse">'
            f'<rect x="7" y="7" width="2" height="2" fill="{color}"/></pattern></defs>'
            f'<rect x="4" y="{y0+4}" width="{W-8}" height="{H-y0-8}" fill="url(#{pid})"/>')

def nbox(x, y, w, h, accent, ic, label, sub="", delay=0.0, label_size=11, filled=False):
    """pixel block: 3px accent border, hard drop shadow, icon on top, label under it."""
    fill = accent if filled else NODE_BG
    b = [R(x + 5, y + 5, w, h, SHADOW), R(x, y, w, h, accent), R(x + 3, y + 3, w - 6, h - 6, fill),
         R(x + w - 9, y + 6, 3, 3, accent if not filled else "#ffffff", A("blink", 1.6, delay % 1.6, "steps(1)") if not STATIC else "")]
    if ic:
        b.append(icon(ic, x + w / 2, y + (h - 16) / 2 + 2))
    tc = "#0d1117" if filled else TEXT
    b.append(T(x + w / 2, y + h - 10, label, "silk", label_size, tc, "middle", ls=0.5))
    out = f'<g{A("popin", .45, delay, "ease-out", 1, "center")}>' + "".join(b) + "</g>"
    if sub:
        out += T(x + w / 2, y + h + 21, sub, "vt", 16, MUTED, "middle")
    return out

def ortho(points, color=WIRE, t=2, arrow=True, dashed=False):
    """orthogonal pixel wire through points [(x,y),...], drawn with rects so it stays crisp."""
    out = []
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        if y1 == y2:
            xa, xb = sorted((x1, x2))
            if dashed:
                out += [R(xx, y1 - t / 2, min(6, xb - xx), t, color) for xx in range(int(xa), int(xb), 10)]
            else:
                out.append(R(xa, y1 - t / 2, xb - xa + t / 2, t, color))
        else:
            ya, yb = sorted((y1, y2))
            if dashed:
                out += [R(x1 - t / 2, yy, t, min(6, yb - yy), color) for yy in range(int(ya), int(yb), 10)]
            else:
                out.append(R(x1 - t / 2, ya, t, yb - ya + t / 2, color))
    if arrow:
        (x1, y1), (x2, y2) = points[-2], points[-1]
        if y1 == y2:
            d = 1 if x2 > x1 else -1
            out += [R(x2 - d * 4 - (0 if d > 0 else 2), y2 - 6, 2, 12, color), R(x2 - d * 2 - (0 if d > 0 else 2), y2 - 4, 2, 8, color)]
        else:
            d = 1 if y2 > y1 else -1
            out += [R(x2 - 6, y2 - d * 4 - (0 if d > 0 else 2), 12, 2, color), R(x2 - 4, y2 - d * 2 - (0 if d > 0 else 2), 8, 2, color)]
    return "".join(out)

def path_d(points):
    return "M" + " L".join(f"{x:g} {y:g}" for x, y in points)

def packet(points, color, dur, begin=0.0, size=6):
    if STATIC:
        return ""
    return (f'<rect x="{-size/2}" y="{-size/2}" width="{size}" height="{size}" fill="{color}" opacity="0">'
            f'<set attributeName="opacity" to="1" begin="{begin}s"/>'
            f'<animateMotion path="{path_d(points)}" dur="{dur}s" begin="{begin}s" repeatCount="indefinite"/></rect>')

def tag(x, y, text, color, size=11):
    w = tw(text, "silk", size, 1) + 16
    return R(x, y, w, 20, PAGE) + R(x, y, w, 2, color) + R(x, y + 18, w, 2, color) + R(x, y, 2, 20, color) + R(x + w - 2, y, 2, 20, color) + T(x + 8, y + 14, text, "silk", size, color, ls=1)

def stat_strip(y, items, accent, W=880):
    out = []
    colw = (W - 72) / len(items)
    for i, (big, small) in enumerate(items):
        x = 36 + i * colw
        out.append(R(x, y, colw - 14, 56, NODE_BG) + R(x, y, 4, 56, accent))
        out.append(T(x + 16, y + 26, big, "silk", 17, TEXT, ls=1))
        out.append(T(x + 16, y + 46, small, "vt", 16, MUTED))
    return "".join(out)

def rag_body(W=880, y0=0, accent=BLUE):
    """advanced RAG as a pixel circuit: offline ingestion lane + per-question fan-out lane."""
    b, pk = [], []
    nw, gap = 110, 30
    cx = [35 + k * (nw + gap) for k in range(6)]
    # ---- phase 1: ingestion ---------------------------------------------------
    y1 = y0 + 40
    b.append(tag(36, y1 - 6, "PHASE 1 - INGEST (OFFLINE)", accent))
    ry = y1 + 54; nh = 72; mid1 = ry + nh / 2
    b.append(nbox(cx[0], ry, nw, nh, accent, "doc", "LEGAL PDFS", "official texts", .2))
    b.append(nbox(cx[1], ry, nw, nh, YELLOW, "diamond", "SCANNED?", "route per file", .3))
    b.append(T(cx[1] + nw / 2, ry + 33, "?", "silkb", 16, "#0d1117", "middle"))
    sh = 50
    b.append(nbox(cx[2], ry - 26, nw, sh, accent, None, "TEXT LAYER", "", .4))
    b.append(T(cx[2] + nw / 2, ry - 26 + 18, "PyMuPDF", "vt", 15, MUTED, "middle"))
    b.append(nbox(cx[2], ry + 48, nw, sh, accent, None, "VISION OCR", "", .45))
    b.append(T(cx[2] + nw / 2, ry + 48 + 18, "GPT-4o", "vt", 15, MUTED, "middle"))
    b.append(T(cx[2] + nw / 2, ry + 48 + sh + 22, "OCR cached by SHA-256", "vt", 15, DIM, "middle"))
    b.append(nbox(cx[3], ry, nw, nh, accent, "xml", "XML CHUNKS", "Arabic normalized", .55))
    b.append(nbox(cx[4], ry, nw, nh, accent, "vec", "EMBED", "bge-m3", .65))
    b.append(nbox(cx[5], ry, nw, nh, GREEN, "db", "VECTOR DB", "ChromaDB + metadata", .75))
    w1 = [(cx[0] + nw, mid1), (cx[1], mid1)]
    up = [(cx[1] + nw, mid1), (cx[1] + nw + 14, mid1), (cx[1] + nw + 14, ry - 1), (cx[2], ry - 1)]
    dn = [(cx[1] + nw, mid1), (cx[1] + nw + 14, mid1), (cx[1] + nw + 14, ry + 73), (cx[2], ry + 73)]
    m_up = [(cx[2] + nw, ry - 1), (cx[3] - 14, ry - 1), (cx[3] - 14, mid1), (cx[3], mid1)]
    m_dn = [(cx[2] + nw, ry + 73), (cx[3] - 14, ry + 73), (cx[3] - 14, mid1), (cx[3], mid1)]
    w4 = [(cx[3] + nw, mid1), (cx[4], mid1)]
    w5 = [(cx[4] + nw, mid1), (cx[5], mid1)]
    for pts in (w1, up, dn, m_up, m_dn, w4, w5):
        b.insert(0, ortho(pts))
    pk.append(packet(w1[:-1] + [(cx[1] + nw / 2, mid1)] + dn[1:-1] + [(cx[2] + nw / 2, ry + 73)] + m_dn[1:] + [(cx[5] + nw / 2, mid1)], YELLOW, 6.0, .8))
    pk.append(packet([(cx[0] + nw / 2, mid1), (cx[1] + nw + 14, mid1), (cx[1] + nw + 14, ry - 1), (cx[3] - 14, ry - 1), (cx[3] - 14, mid1), (cx[5] + nw / 2, mid1)], BLUE_L, 6.0, 3.8))
    # ---- phase 2: per question --------------------------------------------------
    y2 = ry + nh + 92
    b.append(tag(36, y2 - 6, "PHASE 2 - ASK (EVERY QUESTION)", accent))
    lane_h, lane_gap = 54, 18
    lanes = [y2 + 44 + k * (lane_h + lane_gap) for k in range(3)]
    mid2 = lanes[1] + lane_h / 2
    b.append(nbox(cx[0], mid2 - 50, nw, 100, accent, None, "QUESTION", "", 1.0))
    b.append(icon("bubble", cx[0] + nw / 2, mid2 - 22))
    b.append(T(cx[0] + nw / 2, mid2 + 12, "+ chat history", "vt", 15, MUTED, "middle"))
    b.append(nbox(cx[1], mid2 - 70, nw, 140, YELLOW, None, "", "", 1.1))
    b.append(icon("pencil", cx[1] + nw / 2, mid2 - 48))
    for k, t in enumerate(("REWRITE", "1 fix refs", "2 formal AR", "3 split")):
        b.append(T(cx[1] + nw / 2, mid2 - 14 + k * 22, t, "silk" if k == 0 else "vt", 11 if k == 0 else 17, TEXT if k == 0 else SUB, "middle"))
    cols = [BLUE_L, CORAL, "#d2a8ff"]
    for k, ly in enumerate(lanes):
        cy = ly + lane_h / 2
        b.append(nbox(cx[2], ly, nw, lane_h, accent, None, "RETRIEVE", "", 1.2 + k * .08, 10))
        b.append(T(cx[2] + nw / 2, ly + 21, "top-7 cosine", "vt", 15, MUTED, "middle"))
        b.append(nbox(cx[3], ly, nw, lane_h, accent, None, "RERANK", "", 1.3 + k * .08, 10))
        b.append(T(cx[3] + nw / 2, ly + 21, "keep top-3", "vt", 15, MUTED, "middle"))
        a = [(cx[1] + nw, mid2), (cx[1] + nw + 12, mid2), (cx[1] + nw + 12, cy), (cx[2], cy)]
        c = [(cx[2] + nw, cy), (cx[3], cy)]
        d = [(cx[3] + nw, cy), (cx[4] - 14, cy), (cx[4] - 14, mid2), (cx[4], mid2)]
        for pts in (a, c, d):
            b.insert(0, ortho(pts, arrow=pts is not a))
        b.append(T(cx[2] - 8, cy - 7, f"q{k+1}", "silk", 10, cols[k], "end"))
        pk.append(packet([(cx[1] + nw / 2, mid2), (cx[1] + nw + 12, mid2), (cx[1] + nw + 12, cy), (cx[3] + nw, cy), (cx[4] - 14, cy), (cx[4] - 14, mid2), (cx[5] + nw / 2, mid2)], cols[k], 3.6, 1.6 + k * .5))
    b.append(nbox(cx[4], mid2 - 40, nw, 80, accent, "funnel", "MERGE", "dedupe by id", 1.6))
    b.append(nbox(cx[5], mid2 - 40, nw, 80, "#a371f7", "chip", "LLM", "Gemini or GPT", 1.7))
    b.insert(0, ortho([(cx[4] + nw, mid2), (cx[5], mid2)]))
    # vector db feeds the retrievers (dashed bus)
    bus_y = y2 + 22
    b.insert(0, ortho([(cx[5] + nw / 2, ry + nh + 34), (cx[5] + nw / 2, bus_y), (cx[2] + nw / 2, bus_y), (cx[2] + nw / 2, lanes[0])], GREEN, dashed=True))
    pk.append(packet([(cx[5] + nw / 2, ry + nh), (cx[5] + nw / 2, bus_y), (cx[2] + nw / 2, bus_y), (cx[2] + nw / 2, lanes[0])], GREEN_L, 2.6, 2.2, 5))
    # answer + bypass
    ay = lanes[2] + lane_h + 44
    b.append(nbox(cx[5], ay, nw, 72, GREEN, "check", "ANSWER", "", 1.9))
    b.insert(0, ortho([(cx[5] + nw / 2, mid2 + 40), (cx[5] + nw / 2, ay)]))
    b.append(T(cx[5] - 16, ay + 30, "cites document + page", "vt", 17, SUB, "end"))
    b.append(T(cx[5] - 16, ay + 50, "no context found -> says so", "vt", 17, DIM, "end"))
    by = ay + 92
    bp = [(cx[0] + nw / 2, mid2 + 50), (cx[0] + nw / 2, by), (cx[5] + 22, by), (cx[5] + 22, ay + 72)]
    b.insert(0, ortho(bp, CORAL, dashed=True))
    b.append(T(cx[0] + nw / 2 + 12, by - 8, "attached file -> live multimodal bypass, skips retrieval", "vt", 16, CORAL))
    pk.append(packet(bp, CORAL, 4.5, 3.0, 5))
    end = by + 26
    return "".join(pk) + "".join(b), end

def card_rag(theme="pixel"):
    W = 880
    body, end = rag_body(W, 0)
    H = end + 86
    strip = stat_strip(end + 8, [("7 > 3", "chunks per sub-query"), ("<=512", "chars per chunk"), ("1 OCR", "pass per document"), ("2 LLMS", "Gemini or GPT")], BLUE)
    out = panel(0, 0, W, H, "#10151c", BORDER) + dotgrid(W, H) + body + strip
    save(f"{theme}/diagram-rag.svg", svg(W, H, out, ("silk", "silkb", "vt"),
                                         "Advanced RAG pipeline: vision OCR ingestion into ChromaDB, then query rewriting, sub-query retrieval, cross-encoder reranking, merge and grounded generation"))

# ------------------------------------------------------------ agent loop --
ROBOT_A = [".....yy.....", ".....aa.....", "..hhhhhhhh..", ".hhhhhhhhhh.", ".hheehheehh.", ".hheehheehh.", ".hhhhhhhhhh.",
           ".hhhmmmmhhh.", "..hhhhhhhh..", ".bbbbbbbbbb.", "bbbbccccbbbb", "bbbbccccbbbb", ".bbbbbbbbbb.", ".ll......ll."]
ROBOT_B = ROBOT_A[:-1] + ["..ll....ll.."]
ROBOT_PAL = {"y": "#f2cc60", "a": "#8b949e", "h": "#c9d1d9", "e": "#ff7b72", "m": "#6e7681", "b": "#8b949e", "c": "#ff7b72", "l": "#6e7681"}

STATIONS = [
    ("bell", "NEW APPLICATION", "event from the ERP", "$ on application.created"),
    ("download", "FETCH RESUME", "pdf, docx, txt > md", "> fetch_resume(url)  ok"),
    ("braces", "PARSE", "6 extractors > JSON", "> parse_resume()  6 sections"),
    ("branch", "CHECK GITHUB", "repos + READMEs", "> github.enrich(user)"),
    ("mask", "ANONYMIZE", "hide name, school...", "> strip_pii()  identity gone"),
    ("clip", "JUDGE", "rubric + evidence", "> judge(rubric, offer)"),
    ("calc", "SCORE", "plain Python math", "> compute_score()"),
    ("erp", "SAVE TO ERP", "on the application", "> erp.save_evaluation()  done"),
]

def kiosk(x, G, ic, label, sub, accent, hl_anim):
    b = [R(x - 34 + 5, G - 72 + 5, 68, 72, SHADOW), R(x - 34, G - 72, 68, 72, "#2d333b"), R(x - 34, G - 72, 68, 3, "#444c56"),
         R(x - 28, G - 66, 56, 38, "#0b0f14"), icon(ic, x, G - 47),
         f'<rect x="{x-28}" y="{G-66}" width="56" height="38" fill="{accent}" opacity="{.28 if hl_anim == "static-on" else 0}">{"" if hl_anim in ("static-on", "static-off") else hl_anim}</rect>',
         R(x - 24, G - 22, 10, 4, "#3fb950"), R(x - 10, G - 22, 10, 4, "#f2cc60"), R(x + 4, G - 22, 20, 4, "#444c56"),
         T(x, G - 112, label, "silk", 11, TEXT, "middle", ls=0.5), T(x, G - 94, sub, "vt", 16, MUTED, "middle")]
    return "".join(b)

def platform(x1, x2, G):
    b = [R(x1, G, x2 - x1, 16, "#2d333b"), R(x1, G, x2 - x1, 3, "#57606a"), R(x1, G + 9, x2 - x1, 2, "#1f242c")]
    for k, x in enumerate(range(int(x1), int(x2), 24)):
        b.append(R(x + (12 if k % 2 else 0), G + 3, 2, 6, "#1f242c"))
        b.append(R(x + (0 if k % 2 else 12), G + 11, 2, 5, "#1f242c"))
    return "".join(b)

def agent_body(W=880, y0=0, accent=CORAL, log_title="agent.log  (example run)"):
    b, top = [], []
    b.append(tag(36, y0 + 26, "AGENT LOOP - ONE APPLICATION", accent))
    yA, yB = y0 + 214, y0 + 402
    xa = [86, 286, 486, 686]; xb = [706, 520, 334, 162]; ladder = 826
    b.append(platform(24, W - 24, yA) + platform(24, W - 24, yB))
    for k in range(0, yB - yA, 14):  # ladder
        b.append(R(ladder - 14, yA + 16 + k, 28, 3, "#8b949e"))
    b.append(R(ladder - 16, yA + 16, 3, yB - yA - 16, "#6e7681") + R(ladder + 13, yA + 16, 3, yB - yA - 16, "#6e7681"))
    # ---- timeline -------------------------------------------------------------
    speed, pause = 230.0, 1.05
    pts = [(xa[0], yA), (xa[3], yA), (ladder, yA), (ladder, yB), (xb[3], yB)]
    seg = [abs(pts[i+1][0] - pts[i][0]) + abs(pts[i+1][1] - pts[i][1]) for i in range(len(pts) - 1)]
    total_len = sum(seg)
    def dist_of(x, y):
        d = 0
        for i in range(len(pts) - 1):
            (x1, y1), (x2, y2) = pts[i], pts[i + 1]
            if (y1 == y2 == y and min(x1, x2) <= x <= max(x1, x2)) or (x1 == x2 == x and min(y1, y2) <= y <= max(y1, y2)):
                return d + abs(x - x1) + abs(y - y1)
            d += seg[i]
        return d
    stops = [(x, yA) for x in xa] + [(x, yB) for x in xb]
    times, kp, kt, arrive = 0.0, [], [], []
    prev = 0.0
    t = 0.4
    kp.append(0.0); kt.append(0.0)
    for k, (x, y) in enumerate(stops):
        d = dist_of(x, y)
        t += (d - prev) / speed
        arrive.append(t)
        kp += [d / total_len, d / total_len]; kt += [t, t + pause * (1.5 if k == len(stops) - 1 else 1)]
        t += pause * (1.5 if k == len(stops) - 1 else 1)
        prev = d
    human_t = t
    T_ = t + 2.2
    kp.append(kp[-1]); kt.append(T_)
    kt_s = ";".join(f"{v / T_:.4f}" for v in kt); kp_s = ";".join(f"{v:.4f}" for v in kp)
    # ---- stations ---------------------------------------------------------------
    for k, (ic, label, sub, _) in enumerate(STATIONS):
        x, G = stops[k]
        a, l = arrive[k] / T_, min((arrive[k] + pause) / T_, 0.999)
        hl = "static-on" if (STATIC and k == 5) else ("static-off" if STATIC else
             f'<animate attributeName="opacity" values="0;.32;0" keyTimes="0;{a:.4f};{l:.4f}" calcMode="discrete" dur="{T_:.2f}s" repeatCount="indefinite"/>')
        b.append(f'<g{A("popin", .45, .2 + k * .08, "ease-out", 1, "center")}>' + kiosk(x, G, ic, label, sub, accent, hl) + "</g>")
    # recruiter (human in the loop)
    hx = 50
    b.append(icon("person", hx, yB - 22, 4))
    b.append(T(hx + 2, yB - 112, "HR", "silk", 11, GREEN, "middle") + T(hx + 2, yB - 94, "decides", "vt", 16, MUTED, "middle"))
    # ---- robot ------------------------------------------------------------------
    s3 = 3
    rw, rh = 12 * s3, 14 * s3
    legsA = sprite(ROBOT_A, ROBOT_PAL, -rw / 2, -rh, s=s3, extra="" if STATIC else ' style="animation:blink .36s steps(1) infinite"')
    legsB = "" if STATIC else sprite(ROBOT_B, ROBOT_PAL, -rw / 2, -rh, s=s3, extra=' style="animation:blinkB .36s steps(1) infinite"')
    if STATIC:
        x, G = stops[5]
        top.append(f'<g transform="translate({x + 44} {G})">{legsA}</g>')
    else:
        top.append(f'<g>{legsA}{legsB}'
                   f'<animateMotion path="{path_d(pts)}" keyPoints="{kp_s}" keyTimes="{kt_s}" calcMode="linear" dur="{T_:.2f}s" repeatCount="indefinite"/>'
                   f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.02;.96;1" dur="{T_:.2f}s" repeatCount="indefinite"/></g>')
    # ---- log ---------------------------------------------------------------------
    ly = yB + 40
    lh = 25
    rows = [st[3] for st in STATIONS] + ["$ recruiter decides  (human)"]
    col_rows = 5
    log_h = 46 + col_rows * lh
    b.append(R(24 + 5, ly + 5, W - 48, log_h, SHADOW) + R(24, ly, W - 48, log_h, "#0b0f14") + R(24, ly, W - 48, 26, "#1f242c")
             + R(36, ly + 9, 8, 8, "#ff5f57") + R(50, ly + 9, 8, 8, "#febc2e") + R(64, ly + 9, 8, 8, "#28c840")
             + T(W - 40, ly + 18, log_title, "vt", 16, MUTED, "end"))
    for k, line in enumerate(rows):
        cx_ = 40 + (k // col_rows) * 410
        cy_ = ly + 50 + (k % col_rows) * lh
        col = GREEN_L if k < len(STATIONS) else TEXT
        if k == 0 or k == len(rows) - 1:
            col = TEXT
        t_on = (arrive[k] if k < len(STATIONS) else human_t) / T_
        txt = T(cx_, cy_, line, "vt", 19, col)
        if STATIC:
            b.append(txt)
        else:
            b.append(f'<g opacity="0"><animate attributeName="opacity" values="0;1" keyTimes="0;{t_on:.4f}" calcMode="discrete" dur="{T_:.2f}s" repeatCount="indefinite"/>{txt}</g>')
    end = ly + log_h + 18
    return "".join(b) + "".join(top), end

def card_agent(theme="pixel"):
    W = 880
    body, end = agent_body(W, 0)
    H = end + 74
    strip = stat_strip(end, [("6 STEPS", "for every application"), ("4 CRITERIA", "+ bonus, with evidence"), ("70 RUNS", "same ranking every run"), ("0 PII", "sent to the scorer")], CORAL)
    out = panel(0, 0, W, H, "#10151c", BORDER) + dotgrid(W, H, pid="dots2") + body + strip
    save(f"{theme}/diagram-agent.svg", svg(W, H, out, ("silk", "vt"),
                                           "Agentic recruiter: an AI agent walks through fetch, parse, GitHub check, anonymize, judge and score, then saves the result to the ERP for HR to decide"))

# ------------------------------------------------------------- snapjob --
FEED_POSTS = [
    ("#db61a2", "Recruiter - AI intern", "OFFER", "Python, RAG, 6 months"),
    ("#388bfd", "Candidate profile", "PROFILE", "skills, education, projects"),
    ("#3fb950", "Recruiter - web dev", "OFFER", "Node.js, MongoDB"),
    ("#f2cc60", "Candidate profile", "PROFILE", "experience, certifications"),
]

def feed_window(x, y, w, h, accent):
    b = [R(x + 5, y + 5, w, h, SHADOW), R(x, y, w, h, "#2d333b"), R(x + 3, y + 26, w - 6, h - 29, "#0b0f14"),
         R(x + 10, y + 9, 8, 8, "#ff5f57") + R(x + 24, y + 9, 8, 8, "#febc2e") + R(x + 38, y + 9, 8, 8, "#28c840"),
         T(x + w - 12, y + 18, "snapjob / feed", "vt", 16, MUTED, "end"),
         f'<clipPath id="feedclip"><rect x="{x+3}" y="{y+26}" width="{w-6}" height="{h-29}"/></clipPath>']
    ph = 62
    posts = []
    for k, (c, who, kind, line) in enumerate(FEED_POSTS * 2):
        py = y + 34 + k * ph
        posts.append(R(x + 12, py, w - 24, ph - 8, "#161b22") + R(x + 12, py, 3, ph - 8, c)
                     + icon("person", x + 34, py + 22, 2) + T(x + 52, py + 18, who, "pix", 13, TEXT)
                     + T(x + 52, py + 38, line, "vt", 15, MUTED)
                     + R(x + w - 78, py + 8, 54, 16, "none", f' stroke="{c}" stroke-width="2"') + T(x + w - 51, py + 20, kind, "silk", 8, c, "middle"))
    period = len(FEED_POSTS) * 2.2
    sc = "" if STATIC else f' style="animation:feed {period:.1f}s steps({len(FEED_POSTS)*8}) infinite"'
    b.append(f'<g clip-path="url(#feedclip)"><g{sc}>' + "".join(posts) + "</g></g>")
    css = f"@keyframes feed{{from{{transform:translateY(0)}}to{{transform:translateY(-{len(FEED_POSTS)*ph}px)}}}}"
    return "".join(b), css

def snapjob_body(W=880, y0=0, accent=PINK):
    b, pk = [], []
    b.append(tag(36, y0 + 26, "RECRUITERS + CANDIDATES", accent))
    fw, css = feed_window(36, y0 + 66, 300, 250, accent)
    b.append(fw)
    nw, nh = 110, 72
    xr, xf, xc = 384, 560, 736
    r1, r2 = y0 + 76, y0 + 222
    b.append(nbox(xr, r1, nw, nh, accent, "person", "RECRUITER", "posts offers", .2))
    b.append(nbox(xf, r1, nw, nh, accent, "feed", "FEED", "", .3))
    b.append(T(xf + nw / 2 - 10, r1 + nh + 22, "offers + posts", "vt", 16, MUTED, "end"))
    b.append(nbox(xc, r1, nw, nh, BLUE, "person", "CANDIDATE", "auto-built profile", .4))
    b.append(nbox(xf, r2, nw, nh, accent, "clip", "REVIEW", "", .5))
    m1, m2 = r1 + nh / 2, r2 + nh / 2
    wires = [[(xr + nw, m1), (xf, m1)], [(xc, m1), (xf + nw, m1)], [(xf + nw / 2, r1 + nh), (xf + nw / 2, r2)],
             [(xr + nw / 2, r1 + nh + 30), (xr + nw / 2, m2), (xf, m2)], [(xf + nw, m2), (xc, m2)]]
    for w_ in wires:
        b.insert(0, ortho(w_))
    b.append(T((xr + nw + xf) / 2, m1 - 8, "post", "vt", 16, SUB, "middle"))
    b.append(T((xc + xf + nw) / 2, m1 - 8, "apply", "vt", 16, SUB, "middle"))
    b.append(T(xf + nw / 2 + 8, r1 + nh + 40, "applications", "vt", 16, SUB))
    b.append(T(xr + nw / 2 + 8, m2 - 8, "checks", "vt", 16, SUB))
    # decision stamp that alternates
    sx, sy, sw, shh = xc, r2 + 8, 110, 56
    acc = (R(sx, sy, sw, shh, "#3fb950") + R(sx + 3, sy + 3, sw - 6, shh - 6, "#0b0f14") + T(sx + sw / 2, sy + 35, "ACCEPTED", "silk", 12, "#3fb950", "middle"))
    ref = (R(sx, sy, sw, shh, "#f85149") + R(sx + 3, sy + 3, sw - 6, shh - 6, "#0b0f14") + T(sx + sw / 2, sy + 35, "REFUSED", "silk", 12, "#f85149", "middle"))
    if STATIC:
        b.append(acc)
    else:
        b.append(f'<g style="animation:blink 3s steps(1) infinite">{acc}</g><g style="animation:blinkB 3s steps(1) infinite">{ref}</g>')
    pk.append(packet([(xr + nw / 2, m1), (xf + nw / 2, m1)], accent, 2.4, .8))
    pk.append(packet([(xc + nw / 2, m1), (xf + nw / 2, m1), (xf + nw / 2, m2), (xc + nw / 2, m2)], BLUE_L, 3.6, 1.4))
    # stack chips
    x = 384
    for k, it in enumerate(("Node.js", "Express", "MongoDB", "EJS")):
        g, w = cartridge(0, 0, it, accent)
        b.append(f'<g transform="translate({x} {y0 + 330})"><g{A("bobs", 2.6, k*.3, "ease-in-out")}>{g}</g></g>')
        x += w + 10
    return "".join(pk) + "".join(b), y0 + 380, css

def card_snapjob(theme="pixel"):
    W = 880
    body, end, css = snapjob_body(W, 0)
    H = end + 10
    out = panel(0, 0, W, H, "#10151c", BORDER) + dotgrid(W, H, pid="dots3") + body
    save(f"{theme}/diagram-snapjob.svg", svg(W, H, out, ("silk", "pix", "vt"),
                                             "SnapJob: recruiters post offers to a feed, candidates apply with auto-built profiles, recruiters review and accept or refuse", css))

# ============================================================== ARCADE ==
NAVY, NAVY2, CAB, CAB_D, MAG = "#0b0f24", "#111735", "#2b2f45", "#20233a", "#e5533d"

def week_totals(n=26):
    data = contributions()
    end = dt.date.fromisoformat(data[-1]["date"])
    start = end - dt.timedelta(days=end.weekday() + 1 + (n - 1) * 7)
    days = {d["date"]: d["count"] for d in data}
    return [sum(days.get((start + dt.timedelta(days=w * 7 + k)).isoformat(), 0) for k in range(7)) for w in range(n)]

def mini_game(x, y, w, h, scale=1.0, hud=True, pid="stars"):
    """contribution weeks as towers, coins over the busiest weeks, a tiny runner hopping across."""
    wk = week_totals()
    mx = max(wk) or 1
    b = [R(x, y, w, h, "#0a0e2a")]
    # stars
    for k in range(int(28 * scale)):
        sx = x + (k * 37 % int(w - 4)) + 2; sy = y + (k * 23 % int(h * 0.55)) + 2
        b.append(f'<rect x="{sx}" y="{sy}" width="{1.5*scale:g}" height="{1.5*scale:g}" fill="#c9d1d9" opacity=".7"{A("blink", 1.2 + (k % 5) * .4, (k % 7) * .3, "steps(1)")}/>')
    bw = w / len(wk)
    tops = []
    for i, v in enumerate(wk):
        bh = 0 if v == 0 else max(4 * scale, v / mx * h * 0.6)
        bx = x + i * bw
        if bh:
            b.append(R(bx + bw * 0.12, y + h - bh, bw * 0.76, bh, MAG) + R(bx + bw * 0.12, y + h - bh, bw * 0.76, 2 * scale, "#ff9b8a"))
        tops.append((bx + bw / 2, y + h - bh))
    for i in sorted(range(len(wk)), key=lambda k: -wk[k])[:3]:
        if wk[i]:
            cx, cy = tops[i]
            b.append(f'<g{A("bobs", 1.4, i*.1, "ease-in-out")}>' + R(cx - 2*scale, cy - 14*scale, 4*scale, 6*scale, "#f2cc60") + "</g>")
    # runner path: hops along tower tops
    pts = []
    for (cx, cy) in tops:
        pts.append((cx, cy - 2 * scale))
    d = "M" + " L".join(f"{px:.1f} {py:.1f}" for px, py in pts)
    run = R(-3 * scale, -8 * scale, 6 * scale, 7 * scale, "#ffffff") + R(-1 * scale, -6 * scale, 2 * scale, 2 * scale, "#0a0e2a")
    if STATIC:
        b.append(f'<g transform="translate({pts[18][0]:.1f} {pts[18][1]:.1f})">{run}</g>')
    else:
        b.append(f'<g>{run}<animateMotion path="{d}" dur="7s" repeatCount="indefinite" calcMode="linear"/></g>')
    if hud:
        b.append(T(x + 4 * scale, y + 10 * scale, f"SCORE {stats()['total']}", "ps2p", 5 * scale, "#ffffff"))
        b.append(T(x + w - 4 * scale, y + 10 * scale, "1UP", "ps2p", 5 * scale, "#ff7b72", "end"))
    return "".join(b)

def arcade_cabinet(ux, uy):
    x, y = ux * U, uy * U
    w = 40 * U
    b = [R(x, y, w, 58 * U, CAB), R(x, y, 2 * U, 58 * U, CAB_D), R(x + w - 2 * U, y, 2 * U, 58 * U, CAB_D),
         R(x + 2 * U, y - U, w - 4 * U, 7 * U, MAG), R(x + 2 * U, y - U, w - 4 * U, U, "#ff8a73"),
         T(x + w / 2, y + 4.2 * U, "AI ARCADE", "ps2p", 9, "#ffffff", "middle"),
         R(x + 3 * U, y + 8 * U, 34 * U, 23 * U, "#05060f")]
    b.append(mini_game(x + 5 * U, y + 10 * U, 30 * U, 19 * U, scale=1.0, hud=True))
    # control panel
    b.append(R(x - U, y + 31 * U, w + 2 * U, 7 * U, "#363b57") + R(x - U, y + 31 * U, w + 2 * U, U, "#454b6b"))
    b.append(R(x + 5 * U, y + 33 * U, 2 * U, 3 * U, "#111") + pixel_circle(x + 6 * U, y + 32.5 * U, 7, "#f85149", s=2))
    for k, c in enumerate(("#f2cc60", "#3fb950", "#58a6ff")):
        b.append(pixel_circle(x + (20 + k * 5.5) * U, y + 34.5 * U, 7, c, s=2))
    b.append(R(x + 15 * U, y + 44 * U, 10 * U, 2 * U, "#111") + R(x + 19 * U, y + 44.5 * U, 2 * U, U, "#f2cc60"))
    b.append(f'<g{A("blink", 1.3, 0, "steps(1)")}>' + T(x + w / 2, y + 52 * U, "INSERT COIN", "ps2p", 7, "#f2cc60", "middle") + "</g>")
    return "".join(b)

def card_room_arcade(theme="arcade"):
    body, css = room_base(clip_id="room2", right_side="arcade")
    save(f"{theme}/room.svg", svg(880, 448, body, ("silk", "vt", "ps2p"),
                                   "Oualid Amtout's pixel studio with an arcade cabinet that plays his contribution graph", css))

def arcade_panel(W, H, title=None, title_color="#f2cc60", corner=None):
    b = [f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="12" fill="{CAB}" class="smooth"/>',
         f'<rect x="10" y="10" width="{W-20}" height="{H-20}" rx="8" fill="{NAVY}" class="smooth"/>']
    if title:
        b.append(T(34, 46, title, "silk", 16, title_color, ls=1))
    if corner:
        b.append(corner)
    return "".join(b)

def card_player(theme="arcade"):
    W, H = 880, 232
    st = stats()
    b = [arcade_panel(W, H, "PLAYER 1")]
    b.append(f'<g{A("blink", 1.2, 0, "steps(1)")}>' + T(W - 36, 46, "INSERT COIN", "silk", 15, "#f85149", "end", ls=1) + "</g>")
    b.append(T(34, 96, "Oualid Amtout", "pixb", 34, TEXT))
    b.append(T(34, 132, "Software engineering student at INPT, Rabat.", "pix", 18, SUB))
    b.append(T(34, 156, "I build AI systems: advanced RAG pipelines and agents.", "pix", 18, SUB))
    b.append(T(34, 198, f"{st['repos']} repositories \u00b7 {st['total']} contributions this year \u00b7 ex-ERP intern", "vt", 19, MUTED))
    b.append(avatar(W - 36 - 120, 62, 120))
    save(f"{theme}/player.svg", svg(W, H, "".join(b), ("silk", "pix", "pixb", "vt"), "Player 1: Oualid Amtout, software engineering student at INPT building AI systems"))

def card_arcade_hud(theme="arcade"):
    W, H = 880, 104
    st = stats()
    items = [(st["total"], "", "SCORE"), (st["best"], "", "BEST COMBO"), (st["repos"], "", "REPOS"), (2, "", "AI SYSTEMS")]
    b = [arcade_panel(W, H)]
    for i, (v, suf, lab) in enumerate(items):
        x = 36 + i * 212
        b.append(T(x, 44, lab, "silk", 13, "#f2cc60", ls=1))
        b.append(counter(x, 80, v, "ps2p", 24, TEXT, begin=0.3 + i * .15, suffix=suf))
    save(f"{theme}/hud.svg", svg(W, H, "".join(b), ("silk", "ps2p"), f"Score {st['total']} contributions, best combo {st['best']} days, {st['repos']} repos, 2 AI systems"))

def card_arcade_header(name, label, theme="arcade", color="#3fb950"):
    W, H = 880, 64
    tw_ = tw(label, "ps2p", 20, 2)
    x0 = (W - tw_) / 2
    b = [T(W / 2, 42, label, "ps2p", 20, color, "middle", ls=2)]
    b.append(f'<g{A("blink", 1, 0, "steps(1)")}>' + sprite(["k...", "kk..", "kkk.", "kk..", "k..."], {"k": "#f2cc60"}, x0 - 34, 22, s=4) + "</g>")
    for k in range(0, int(x0 - 50), 12):
        b.append(R(k + 4, 31, 6, 4, "#2b2f45"))
    for k in range(int(x0 + tw_ + 24), W - 4, 12):
        b.append(R(k, 31, 6, 4, "#2b2f45"))
    save(f"{theme}/header-{name}.svg", svg(W, H, "".join(b), ("ps2p",), label.title()))

def card_stage(i, p, theme="arcade", H=236):
    l, r = third_pad(i); w = THIRD - l - r
    b = [f'<rect x="{l+1}" y="1" width="{w-2}" height="{H-2}" rx="10" fill="{CAB}" class="smooth"/>',
         f'<rect x="{l+8}" y="8" width="{w-16}" height="{H-16}" rx="6" fill="{NAVY}" class="smooth"/>']
    b.append(T(l + 22, 34, f"STAGE {i+1}", "ps2p", 10, "#f2cc60"))
    b.append(f'<rect x="{l + w - 86}" y="20" width="64" height="64" rx="6" fill="{p["tile"]}" class="smooth"/>')
    ra, rb, pal = invader(p["repo"], p["light"], p["mid"])
    b.append(sprite(ra, pal, l + w - 86 + 4.5, 29.5, s=5, extra="" if STATIC else ' style="animation:blink 1.2s steps(1) infinite"'))
    if not STATIC:
        b.append(sprite(rb, pal, l + w - 86 + 4.5, 29.5, s=5, extra=' style="animation:blinkB 1.2s steps(1) infinite"'))
    b.append(T(l + 22, 62, p["title"], "pixb", 20, TEXT))
    b.append(T(l + 22, 82, p["tag"], "silk", 10, p["accent"], ls=1))
    for k, ln in enumerate(wrap(p["desc"], "pix", 14.5, w - 46)[:4]):
        b.append(T(l + 22, 116 + k * 20, ln, "pix", 14.5, SUB))
    b.append(f'<g{A("blink", 1.1, i*.2, "steps(1)")}>' + T(l + 22, H - 26, "PRESS START >", "ps2p", 9, "#3fb950") + "</g>")
    b.append(T(l + w - 22, H - 26, p["lang"], "vt", 17, MUTED, "end"))
    save(f"{theme}/stage-{p['key']}.svg", svg(THIRD, H, "".join(b), ("ps2p", "silk", "pix", "pixb", "vt"), f"Stage {i+1}: {p['title']}. {p['desc']}"))

def crt_wrap(W, body, body_h, title, right, accent, pid):
    """arcade screen: cabinet bezel, a HUD line on top, scanlines over everything."""
    top = 48
    H = body_h + top + 14
    b = [f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="14" fill="{CAB}" class="smooth"/>',
         f'<rect x="10" y="10" width="{W-20}" height="{H-20}" rx="10" fill="{NAVY}" class="smooth"/>',
         T(30, 38, title, "ps2p", 11, "#f2cc60"), T(W - 30, 38, right, "ps2p", 11, accent, "end"),
         f'<g transform="translate(0 {top - 6})">{body}</g>',
         f'<defs><pattern id="{pid}" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#000" opacity=".22"/></pattern></defs>',
         f'<rect x="10" y="10" width="{W-20}" height="{H-20}" rx="10" fill="url(#{pid})" pointer-events="none"/>']
    return "".join(b), H

def card_level(kind, theme="arcade"):
    W = 880
    if kind == "rag":
        body, end = rag_body(W, 0)
        strip = stat_strip(end + 8, [("7 > 3", "chunks per sub-query"), ("<=512", "chars per chunk"), ("1 OCR", "pass per document"), ("2 LLMS", "Gemini or GPT")], BLUE)
        out, H = crt_wrap(W, body + strip, end + 72, "STAGE 1  ADVANCED RAG", "HI 7>3", BLUE_L, "scan1")
        save(f"{theme}/level-rag.svg", svg(W, H, out, ("ps2p", "silk", "silkb", "vt"), "Stage 1, advanced RAG pipeline drawn as an arcade level"))
    elif kind == "agent":
        body, end = agent_body(W, 0)
        strip = stat_strip(end, [("6 STEPS", "for every application"), ("4 CRITERIA", "+ bonus, with evidence"), ("70 RUNS", "same ranking every run"), ("0 PII", "sent to the scorer")], CORAL)
        out, H = crt_wrap(W, body + strip, end + 64, "STAGE 2  AI RECRUITER AGENT", "1UP", CORAL, "scan2")
        save(f"{theme}/level-agent.svg", svg(W, H, out, ("ps2p", "silk", "vt"), "Stage 2, the recruiter agent walks through its tools like an arcade level"))
    else:
        body, end, css = snapjob_body(W, 0)
        out, H = crt_wrap(W, body, end, "STAGE 3  SNAPJOB", "CO-OP", "#f778ba", "scan3")
        save(f"{theme}/level-snapjob.svg", svg(W, H, out, ("ps2p", "silk", "pix", "vt"), "Stage 3, SnapJob recruiters and candidates", css))

def card_gameover(theme="arcade"):
    W, H = 880, 90
    b = [T(W / 2, 40, "THANKS FOR PLAYING", "ps2p", 18, "#3fb950", "middle", ls=2),
         f'<g{A("blink", 1.2, 0, "steps(1)")}>' + T(W / 2, 72, "INSERT COIN TO CONTINUE", "ps2p", 11, "#f2cc60", "middle", ls=1) + "</g>"]
    save(f"{theme}/footer.svg", svg(W, H, "".join(b), ("ps2p",), "Thanks for playing"))

# =============================================================== MAIN ==
if __name__ == "__main__":
    print("rendering", "(static)" if STATIC else "(animated)")
    card_room()
    card_about(); card_hud()
    for n, lab in (("projects", "PROJECTS"), ("rag", "HOW MY RAG WORKS"), ("agent", "HOW MY AI AGENT WORKS"),
                   ("snapjob", "SNAPJOB FLOW"), ("toolbox", "TOOLBOX")):
        card_header(n, lab)
    for i, p in enumerate(PROJECTS):
        card_project(i, p)
    card_toolbox(); card_activity()
    card_rag(); card_agent(); card_snapjob()
    # ---- version 3: studio x arcade ----
    card_room_arcade(); card_player(); card_arcade_hud()
    for n, lab in (("stages", "SELECT STAGE"), ("powerups", "POWER-UPS")):
        card_arcade_header(n, lab)
    for i, p in enumerate(PROJECTS):
        card_stage(i, p)
    card_level("rag"); card_level("agent"); card_level("snapjob")
    card_toolbox("arcade", arcade=True)
    card_activity("arcade", label="LEVEL MAP - 26 WEEKS", label_color="#f2cc60", coins=True, arcade=True,
                  heat=["#161c36", "#0e4429", "#006d32", "#26a641", "#39d353"])
    card_gameover()
