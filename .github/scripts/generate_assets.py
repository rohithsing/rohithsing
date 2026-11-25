"""Builds the animated SVGs used in the profile README.

The look is lifted from the portfolio (rohithsing.github.io/Portfolio):
paper & ink, indigo "screens", an orange signal colour, Instrument Serif +
Inter Tight + JetBrains Mono, and an ML metaphor for every section.

Every asset is written twice, assets/readme/<name>-light.svg and -dark.svg,
and the README picks one with <picture> so it follows the GitHub theme.

Run from the repo root:   python .github/scripts/generate_assets.py
Needs:  pip install fonttools brotli   and the six woff2 files in ./fnt
        (the build-assets workflow downloads them; locally see README notes).
"""
import base64
import io
import math
import os
import random
import re

from fontTools import subset
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.pointInsidePen import PointInsidePen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = os.getcwd()
OUT = os.path.join(ROOT, "assets", "readme")
FNT = os.path.join(ROOT, "fnt")
os.makedirs(OUT, exist_ok=True)

# ------------------------------------------------------------------ themes
LIGHT = dict(
    mode="light", bg="#f3efe6", paper="#fbf9f4", ink="#16140f", ink2="#5d584d", ink3="#948d7e",
    line="#ddd6c7", acc="#ff4d1c", acc2="#ff7a45", accsoft="#ffe1d6", indigo="#4338ca",
    indigosoft="#e4e2ff", scr="#221d5a", scr2="#2d2770", scrink="#ecebff", scrink2="#a9a5e6",
    scrline="rgba(236,235,255,.16)", pu="#bdb8ff", grid="#e6e0d3",
)
DARK = dict(
    mode="dark", bg="#121110", paper="#1b1a18", ink="#f1ede4", ink2="#b3ad9f", ink3="#7c7667",
    line="#2e2c28", acc="#ff6a3d", acc2="#ff8c5e", accsoft="#3a1d12", indigo="#8b85ff",
    indigosoft="#24214d", scr="#1a1646", scr2="#241f5c", scrink="#ecebff", scrink2="#a9a5e6",
    scrline="rgba(236,235,255,.16)", pu="#bdb8ff", grid="#1e1c1a",
)

# ------------------------------------------------------------------ fonts
FONTS = {  # key: (family, style, weight, file)
    "serif": ("IS", "normal", 400, "instrument-serif-latin-400-normal.woff2"),
    "serifi": ("IS", "italic", 400, "instrument-serif-latin-400-italic.woff2"),
    "sans": ("IT", "normal", 400, "inter-tight-latin-400-normal.woff2"),
    "sansb": ("IT", "normal", 600, "inter-tight-latin-600-normal.woff2"),
    "mono": ("JB", "normal", 400, "jetbrains-mono-latin-400-normal.woff2"),
    "monob": ("JB", "normal", 500, "jetbrains-mono-latin-500-normal.woff2"),
}
_tt = {}


def tt(key):
    if key not in _tt:
        _tt[key] = TTFont(os.path.join(FNT, FONTS[key][3]))
    return _tt[key]


def measure(text, key, size):
    f = tt(key)
    cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    w = 0
    for ch in text:
        g = cmap.get(ord(ch))
        w += hmtx[g][0] if g else upm * 0.55
    return w * size / upm


def wrap(text, key, size, maxw):
    lines, cur = [], ""
    for word in text.split():
        t = (cur + " " + word).strip()
        if cur and measure(t, key, size) > maxw:
            lines.append(cur)
            cur = word
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def font_css(chars):
    out = []
    for key, (fam, style, weight, fn) in FONTS.items():
        opts = subset.Options()
        opts.flavor = "woff2"
        opts.layout_features = ["kern", "liga"]
        f = TTFont(os.path.join(FNT, fn))
        s = subset.Subsetter(opts)
        s.populate(text=chars)
        s.subset(f)
        buf = io.BytesIO()
        f.flavor = "woff2"
        f.save(buf)
        b64 = base64.b64encode(buf.getvalue()).decode()
        out.append(f"@font-face{{font-family:'{fam}';font-style:{style};font-weight:{weight};"
                   f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}")
    return "".join(out)


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


BASE_CSS = """
.serif{font-family:'IS',Georgia,serif}.it{font-style:italic}
.sans{font-family:'IT',system-ui,sans-serif}.b{font-weight:600}
.mono{font-family:'JB',ui-monospace,monospace}.mb{font-weight:500}
.fb{transform-box:fill-box}
.blink{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}
.pulse{animation:pulse 1.8s ease-out infinite;transform-box:fill-box;transform-origin:center}
@keyframes pulse{0%{transform:scale(1);opacity:.7}100%{transform:scale(3);opacity:0}}
"""


def write(name, T, svg):
    """Embed subset fonts for exactly the glyphs this file uses, then save."""
    body = re.sub(r"<style>.*?</style>", "", svg, flags=re.S)
    txt = "".join(re.findall(r">([^<]+)<", body))
    txt = txt.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    chars = "".join(sorted(set(txt) | set("0123456789 .")))
    svg = svg.replace("/*FONTS*/", font_css(chars))
    with open(os.path.join(OUT, f"{name}-{T['mode']}.svg"), "w", encoding="utf-8") as fh:
        fh.write(svg)


def svg_open(W, H, css, defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f"<style>/*FONTS*/{BASE_CSS}{css}</style><defs>{defs}</defs>")


def windows(name, n, i, on, off, fade=3.0, total=100.0):
    """Keyframes that show something only during phase i of n."""
    L = total / n
    a, b = i * L, (i + 1) * L
    fr = [(0, off)]
    fr += [(a, off), (a + fade, on), (b - fade, on), (b, off)] if i else [(0, on), (b - fade, on), (b, off)]
    fr.append((100, off))
    seen, parts = set(), []
    for p, v in fr:
        p = round(min(max(p, 0), 100), 2)
        if (p, v) in seen:
            continue
        seen.add((p, v))
        parts.append(f"{p}%{{{v}}}")
    return f"@keyframes {name}{{{''.join(parts)}}}"


def chip(x, y, text, T, key="mono", size=11, fill=None, stroke=None, color=None, padx=10, h=22):
    w = measure(text, key, size) + 2 * padx
    cls = "mono" if key.startswith("mono") else "sans"
    o = (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" rx="{h/2}" fill="{fill or "none"}" '
         f'stroke="{stroke or T["line"]}"/>'
         f'<text class="{cls}" x="{x + w/2:.1f}" y="{y + h/2 + size*0.36:.1f}" text-anchor="middle" '
         f'font-size="{size}" fill="{color or T["ink2"]}">{esc(text)}</text>')
    return o, w


# ================================================================== BANNER
def name_geometry(text, size, x0, baseline):
    """Path for the name + points sampled inside the glyphs (for the particles)."""
    f = tt("serifi")
    gs, cmap, upm = f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm
    s = size / upm
    x, glyphs, paths = x0, [], []
    for ch in text:
        gname = cmap[ord(ch)]
        pen = SVGPathPen(gs)
        gs[gname].draw(TransformPen(pen, (s, 0, 0, -s, x, baseline)))
        bp = BoundsPen(gs)
        gs[gname].draw(bp)
        if bp.bounds:
            xmin, ymin, xmax, ymax = bp.bounds
            glyphs.append((ch, gname, x, (x + xmin * s, baseline - ymax * s, x + xmax * s, baseline - ymin * s)))
        paths.append((ch, pen.getCommands()))
        x += f["hmtx"][gname][0] * s
    pts = []
    step = 4.2
    for ch, gname, gx, (bx0, by0, bx1, by1) in glyphs:
        yy = by0
        row = 0
        while yy < by1:
            xx = bx0 + (step / 2 if row % 2 else 0)
            while xx < bx1:
                p = PointInsidePen(gs, ((xx - gx) / s, (baseline - yy) / s))
                gs[gname].draw(p)
                if p.getResult():
                    pts.append((xx, yy, ch))
                xx += step
            yy += step
            row += 1
    return paths, pts, x


def banner(T):
    W, H = 1200, 540
    random.seed(11)
    NAME = "Rohith Singh."
    size, nx, base = 138, 60, 300
    paths, pts, name_end = name_geometry(NAME, size, nx, base)
    random.shuffle(pts)
    pts = pts[:900]
    DUR = 11
    # t = 1000 → 0 counter, synced with the particles converging (10% → 48%)
    tsteps = [1000, 870, 740, 610, 480, 360, 250, 150, 70, 20, 0]
    tcss = []
    for j, tv in enumerate(tsteps):
        a = 8 + j * 3.6
        b = a + 3.6 if j < len(tsteps) - 1 else 86
        tcss.append(f".t{j}{{animation:t{j} {DUR}s infinite;opacity:0}}"
                    f"@keyframes t{j}{{0%,{a - .01:.2f}%{{opacity:0}}{a:.2f}%,{b - .01:.2f}%{{opacity:1}}{b:.2f}%,100%{{opacity:0}}}}")
    # first frame (noise) also shows during the start and re-noise
    tcss.append(f".tA{{animation:tA {DUR}s infinite}}@keyframes tA{{0%,7.99%{{opacity:1}}8%,89.99%{{opacity:0}}90%,100%{{opacity:1}}}}")

    css = f"""
.p{{animation:dn {DUR}s cubic-bezier(.6,.05,.25,1) infinite}}
@keyframes dn{{0%,8%{{transform:translate(var(--x),var(--y));opacity:.55}}
48%{{transform:translate(0,0);opacity:1}}54%,86%{{transform:translate(0,0);opacity:0}}
90%{{transform:translate(0,0);opacity:1}}100%{{transform:translate(var(--x),var(--y));opacity:.55}}}}
.nm{{animation:nm {DUR}s ease infinite}}
@keyframes nm{{0%,44%{{opacity:0}}52%,86%{{opacity:1}}90%,100%{{opacity:0}}}}
.hint{{animation:nm {DUR}s ease infinite}}
{''.join(tcss)}
.knob{{animation:knob 12s cubic-bezier(.6,0,.3,1) infinite}}
@keyframes knob{{0%,30%{{transform:translateX(73px)}}36%,63%{{transform:translateX(0)}}69%,96%{{transform:translateX(209px)}}100%{{transform:translateX(73px)}}}}
.fill{{animation:fill 12s cubic-bezier(.6,0,.3,1) infinite;transform-box:fill-box;transform-origin:left}}
@keyframes fill{{0%,30%{{transform:scaleX(.35)}}36%,63%{{transform:scaleX(.001)}}69%,96%{{transform:scaleX(1)}}100%{{transform:scaleX(.35)}}}}
{windows('ph0', 3, 0, 'opacity:1', 'opacity:0', 2)}{windows('ph1', 3, 1, 'opacity:1', 'opacity:0', 2)}{windows('ph2', 3, 2, 'opacity:1', 'opacity:0', 2)}
.ph0{{animation:ph0 12s infinite}}.ph1{{animation:ph1 12s infinite;opacity:0}}.ph2{{animation:ph2 12s infinite;opacity:0}}
.cur{{animation:blink 1s steps(1) infinite}}
.type{{animation:type 12s steps(40) infinite}}
@keyframes type{{0%{{width:0}}20%,100%{{width:640px}}}}
.prog{{animation:prog 6s linear infinite;transform-box:fill-box;transform-origin:left}}
@keyframes prog{{0%{{transform:scaleX(0)}}100%{{transform:scaleX(1)}}}}
"""
    # particles: noisy ones in indigo, settled in ink, the full stop in orange
    parts = []
    for i, (x, y, ch) in enumerate(pts):
        dx = random.gauss(0, 1) * 260
        dy = random.gauss(0, 1) * 120
        if ch == ".":
            col = T["acc"]
        else:
            col = T["indigo"] if random.random() < .28 else (T["acc"] if random.random() < .05 else T["ink"])
        r = random.choice([1.3, 1.6, 1.9])
        d = random.uniform(-0.35, 0)
        parts.append(f'<circle class="p" style="--x:{dx:.0f}px;--y:{dy:.0f}px;animation-delay:{d:.2f}s" '
                     f'cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{col}"/>')
    name_svg = "".join(f'<path d="{d}" fill="{T["acc"] if ch == "." else T["ink"]}"/>' for ch, d in paths)

    # ---- left column copy
    kick = ('<text class="mono" x="60" y="140" font-size="15"><tspan fill="{a}">&gt;&gt;&gt;</tspan>'
            '<tspan fill="{i2}"> model = RohithSingh.from_pretrained(</tspan><tspan fill="{ind}">"kgrcet/btech-aiml-2027"</tspan>'
            '<tspan fill="{i2}">)</tspan></text>').format(a=T["acc"], i2=T["ink2"], ind=T["indigo"])
    tstep = "".join(f'<tspan class="t{j}" x="200">{tv}</tspan>' for j, tv in enumerate(tsteps))
    tline = (f'<text class="mono" x="60" y="166" font-size="13" fill="{T["ink3"]}">denoising · t =</text>'
             f'<text class="mono mb" x="0" y="166" font-size="13" fill="{T["acc"]}"><tspan class="tA" x="182">1000</tspan>'
             + "".join(f'<tspan class="t{j}" x="182">{tv}</tspan>' for j, tv in enumerate(tsteps)) + "</text>")
    del tstep
    hint = (f'<text class="mono hint" x="62" y="338" font-size="12.5" fill="{T["ink3"]}">'
            f'↑ my name, generated by reverse diffusion · t = 1000 → 0</text>')
    line = (f'<text class="serif" x="60" y="388" font-size="31" fill="{T["ink"]}">'
            f'AI/ML engineer in training. I build models on <tspan class="it" fill="{T["acc"]}">real, messy</tspan> data.</text>')
    sub = (f'<text class="sans" x="60" y="420" font-size="16.5" fill="{T["ink2"]}">'
           f'Final-year B.Tech CSE (AI &amp; ML) · Hyderabad · graduating 2027 · IEEE CCIC 2026 co-author</text>')
    b1t, b2t = "run inference →", "download weights"
    b1w = measure(b1t, "sansb", 15) + 40
    b2w = measure(b2t, "sansb", 15) + measure(" (.pdf)", "mono", 11) + 40
    btns = (f'<rect x="60" y="446" width="{b1w:.0f}" height="42" rx="21" fill="{T["acc"]}"/>'
            f'<text class="sans b" x="{60 + b1w/2:.0f}" y="472" text-anchor="middle" font-size="15" fill="#fff">{esc(b1t)}</text>'
            f'<rect x="{72 + b1w:.0f}" y="446.5" width="{b2w:.0f}" height="41" rx="20.5" fill="none" stroke="{T["ink"]}"/>'
            f'<text class="sans b" x="{92 + b1w:.0f}" y="472" font-size="15" fill="{T["ink"]}">{b2t}'
            f'<tspan class="mono" font-size="11" font-weight="400" fill="{T["ink3"]}"> (.pdf)</tspan></text>')

    # ---- right column: the temperature "screen"
    sx, sy, sw, sh = 822, 112, 330, 378
    tones = [("0.7", "balanced", T["indigo"], ["Rohith", "trains", "models", "on", "real,", "messy", "data."],
              [("trains", .62), ("builds", .30), ("naps", .08)]),
             ("0.0", "formal", T["ink"], ["Rohith", "builds", "reliable", "ML", "systems."],
              [("builds", .97), ("trains", .03), ("naps", .00)]),
             ("2.0", "playful", T["acc"], ["Rohith", "fine-tunes", "GANs", "powered", "by", "chai."],
              [("naps", .38), ("builds", .33), ("trains", .29)])]
    scr = [f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="22" fill="{T["scr"]}"/>',
           f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="22" fill="url(#sheen)"/>',
           f'<circle cx="{sx+26}" cy="{sy+30}" r="4" fill="{T["acc"]}"/><circle class="pulse" cx="{sx+26}" cy="{sy+30}" r="4" fill="{T["acc"]}"/>',
           f'<text class="mono" x="{sx+40}" y="{sy+34}" font-size="12" fill="{T["scrink2"]}">rohith-mini · next-token sampler</text>',
           f'<line x1="{sx+20}" y1="{sy+52}" x2="{sx+sw-20}" y2="{sy+52}" stroke="{T["scrline"]}"/>',
           f'<text class="mono" x="{sx+20}" y="{sy+82}" font-size="12" fill="{T["scrink2"]}">temperature</text>']
    for k, (tv, tone, col, words, cands) in enumerate(tones):
        g = [f'<g class="ph{k}">']
        g.append(f'<text class="mono mb" x="{sx+112}" y="{sy+82}" font-size="12.5" fill="{T["scrink"]}">{tv}</text>')
        tw = measure(tone, "mono", 11) + 20
        g.append(f'<rect x="{sx+sw-20-tw:.0f}" y="{sy+67}" width="{tw:.0f}" height="21" rx="10.5" fill="{col if tone != "formal" else T["scrink"]}"/>'
                 f'<text class="mono" x="{sx+sw-20-tw/2:.0f}" y="{sy+81.5}" text-anchor="middle" font-size="11" fill="{"#fff" if tone != "formal" else T["scr"]}">{tone}</text>')
        # sampled sentence, wrapped
        lines = wrap(" ".join(words), "serif", 27, sw - 44)
        for li, ln in enumerate(lines):
            first = ln.split(" ", 1)
            if li == 0 and len(first) > 1:
                g.append(f'<text class="serif" x="{sx+22}" y="{sy+176 + li*32}" font-size="27" fill="{T["scrink"]}">{esc(first[0])} '
                         f'<tspan class="it" fill="{T["acc2"]}">{esc(first[1])}</tspan></text>')
            else:
                g.append(f'<text class="serif it" x="{sx+22}" y="{sy+176 + li*32}" font-size="27" fill="{T["acc2"]}">{esc(ln)}</text>')
        # next-token distribution after "Rohith"
        for ci, (tok, pr) in enumerate(cands):
            yy = sy + 268 + ci * 30
            g.append(f'<text class="mono" x="{sx+22}" y="{yy+12}" font-size="12" fill="{T["scrink"]}">{tok}</text>'
                     f'<rect x="{sx+92}" y="{yy+2}" width="{(sw-170)}" height="12" rx="6" fill="{T["scrline"]}"/>'
                     f'<rect x="{sx+92}" y="{yy+2}" width="{max((sw-170)*pr, 3):.1f}" height="12" rx="6" fill="{T["acc"] if ci == 0 else T["scrink2"]}"/>'
                     f'<text class="mono" x="{sx+sw-22}" y="{yy+12}" text-anchor="end" font-size="11.5" fill="{T["scrink2"]}">{pr:.2f}</text>')
        g.append("</g>")
        scr.append("".join(g))
    # slider
    tx0, tx1 = sx + 20, sx + sw - 20
    scr.append(f'<rect x="{tx0}" y="{sy+104}" width="{tx1-tx0}" height="4" rx="2" fill="{T["scrline"]}"/>'
               f'<rect class="fill" x="{tx0}" y="{sy+104}" width="{tx1-tx0}" height="4" rx="2" fill="{T["acc"]}"/>'
               f'<g class="knob"><circle cx="{tx0+1}" cy="{sy+106}" r="8" fill="{T["acc"]}" stroke="#fff" stroke-width="2.5"/></g>'
               f'<text class="mono" x="{tx0}" y="{sy+128}" font-size="10" fill="{T["scrink2"]}">0 formal</text>'
               f'<text class="mono" x="{tx1}" y="{sy+128}" text-anchor="end" font-size="10" fill="{T["scrink2"]}">playful 2</text>')
    scr.append(f'<text class="mono" x="{sx+22}" y="{sy+256}" font-size="10.5" fill="{T["scrink2"]}">p(next | "Rohith")</text>')

    # ---- top bar, like the site's header
    nav = ["about", "work", "skills", "path", "certs", "talk"]
    navx, navs = 640, []
    for n_ in nav:
        navs.append(f'<text class="mono" x="{navx}" y="45" font-size="13" fill="{T["ink2"]}">{n_}</text>')
        navx += measure(n_, "mono", 13) + 24
    top = (f'<text class="serif it" x="60" y="50" font-size="30" fill="{T["ink"]}">rohith<tspan fill="{T["acc"]}">.</tspan></text>'
           + "".join(navs) +
           f'<circle cx="{640 + measure("about", "mono", 13)/2:.1f}" cy="58" r="2.6" fill="{T["acc"]}"/>'
           f'<rect x="{W-128}" y="24" width="68" height="30" rx="15" fill="{T["paper"]}" stroke="{T["line"]}"/>'
           f'<text class="mono" x="{W-94}" y="44" text-anchor="middle" font-size="12" fill="{T["ink2"]}">T 0.7</text>'
           f'<line x1="0" y1="78" x2="{W}" y2="78" stroke="{T["line"]}"/>'
           f'<rect class="prog" x="0" y="77" width="{W}" height="2" fill="{T["acc"]}"/>')

    defs = (f'<clipPath id="frame"><rect width="{W}" height="{H}" rx="26"/></clipPath>'
            f'<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="{T["grid"]}"/></pattern>'
            f'<linearGradient id="sheen" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".07"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            f'<clipPath id="typeclip"><rect class="type" x="56" y="120" width="0" height="30"/></clipPath>')
    svg = svg_open(W, H, css, defs) + f"""
<g clip-path="url(#frame)">
<rect width="{W}" height="{H}" fill="{T['bg']}"/>
<rect width="{W}" height="{H}" fill="url(#dots)"/>
{top}
<g clip-path="url(#typeclip)">{kick}</g>
{tline}
<g class="nm">{name_svg}</g>
{''.join(parts)}
{hint}{line}{sub}{btns}
{''.join(scr)}
<text class="mono" x="{W-48}" y="{H-24}" text-anchor="end" font-size="11" fill="{T['ink3']}">rohithsing.github.io/Portfolio ↗</text>
</g>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="26" fill="none" stroke="{T['line']}"/>
</svg>"""
    write("banner", T, svg)


# ================================================================== SECTION HEADERS
HEADERS = [
    ("h-about", "01", "model_card · sampled one token at a time", "Let the model ", "describe me."),
    ("h-work", "02", "embed(projects) · each one runs live", "Things I've ", "trained."),
    ("h-network", "03", "loss.backward() · experience & skills", "The network ", "behind it."),
    ("h-path", "04", "torch.load(ckpt) · training history", "How the ", "weights", " got here."),
    ("h-certs", "05", "checkpoints/ · click to open", "Checkpoints ", "saved."),
    ("h-stats", "06", "telemetry · commits over time", "Commit ", "telemetry."),
    ("h-talk", "07", "model.fit(message) · prompt me", "Open to ", "AI/ML & data", " roles."),
]


def header(T, fname, idx, label, a, em, tail=""):
    W, H = 900, 104
    css = """
.rv{animation:rv 9s cubic-bezier(.7,0,.2,1) infinite}
@keyframes rv{0%{transform:translateY(46px)}12%,94%{transform:translateY(0)}100%{transform:translateY(0)}}
.bar{animation:bar 9s cubic-bezier(.7,0,.2,1) infinite;transform-box:fill-box;transform-origin:left}
@keyframes bar{0%,6%{transform:scaleX(0)}40%,100%{transform:scaleX(1)}}
.dot{animation:dot 9s cubic-bezier(.7,0,.2,1) infinite}
@keyframes dot{0%,6%{transform:translateX(0)}40%,100%{transform:translateX(900px)}}
"""
    defs = f'<clipPath id="c"><rect x="0" y="36" width="{W}" height="54"/></clipPath>'
    svg = svg_open(W, H, css, defs) + f"""
<text class="mono" x="2" y="22" font-size="13" fill="{T['ink3']}"><tspan fill="{T['acc']}" font-weight="500">{idx}</tspan>   {esc(label)}</text>
<g clip-path="url(#c)"><g class="rv">
<text class="serif" x="0" y="80" font-size="48" fill="{T['ink']}">{esc(a)}<tspan class="it" fill="{T['acc']}">{esc(em)}</tspan>{esc(tail)}</text>
</g></g>
<rect x="0" y="98" width="{W}" height="1" fill="{T['line']}"/>
<rect class="bar" x="0" y="97.5" width="{W}" height="2" fill="{T['acc']}"/>
</svg>"""
    write(fname, T, svg)


# ================================================================== ABOUT / MODEL CARD
def about(T):
    W, H = 900, 330
    rows = [("model_id", "rohith-singh / btech-aiml-2027", "ink"),
            ("base_model", "B.Tech CSE (AI & ML) · KGRCET, Hyderabad", "ink"),
            ("checkpoint", "final year · graduating May 2027", "ink"),
            ("fine_tuned_on", "deep RL · computer vision · NLP · LLMs", "ink"),
            ("published", "IEEE CCIC 2026 · on IEEE Xplore", "acc"),
            ("prior_work", "AI Intern @ IBM SkillsBuild (CSRBOX)", "ink"),
            ("intended_use", "AI/ML · GenAI · data science roles", "indigo"),
            ("status", "training by day, reading papers by night", "ink2")]
    N = len(rows)
    css = "".join(
        f".r{i}{{animation:r{i} 14s infinite}}@keyframes r{i}{{0%,{2+i*3:.0f}%{{opacity:0;transform:translateX(-8px)}}"
        f"{5+i*3:.0f}%,95%{{opacity:1;transform:none}}100%{{opacity:0}}}}" for i in range(N))
    # count-up frames for the fact tiles
    F = 14
    for j in range(F):
        a = 4 + j * 1.6
        b = a + 1.6 if j < F - 1 else 95
        css += (f".f{j}{{animation:f{j} 14s infinite;opacity:0}}@keyframes f{j}{{0%,{a-.01:.2f}%{{opacity:0}}"
                f"{a:.2f}%,{b-.01:.2f}%{{opacity:1}}{b:.2f}%,100%{{opacity:0}}}}")
    css += ".cur{animation:blink 1s steps(1) infinite}"
    o = [f'<rect x=".5" y=".5" width="540" height="{H-1}" rx="22" fill="{T["paper"]}" stroke="{T["line"]}"/>',
         f'<text class="mono" x="26" y="38" font-size="12" fill="{T["ink3"]}">README.md · model card</text>',
         f'<text class="mono" x="514" y="38" text-anchor="end" font-size="12" fill="{T["acc"]}">v2027</text>',
         f'<line x1="26" y1="54" x2="514" y2="54" stroke="{T["line"]}"/>']
    for i, (k, v, c) in enumerate(rows):
        y = 86 + i * 30
        o.append(f'<g class="r{i}"><text class="mono" x="26" y="{y}" font-size="13" fill="{T["ink3"]}">{k}:</text>'
                 f'<text class="mono" x="160" y="{y}" font-size="13" fill="{T[c]}">{esc(v)}</text></g>')
    o.append(f'<rect class="cur" x="160" y="{86 + N*30 - 13}" width="8" height="15" fill="{T["acc"]}"/>')
    facts = [(89.54, 2, "%", "accuracy in my IEEE paper"), (0.0, 1, "%", "collisions, deep RL agent"),
             (34.77, 2, " dB", "PSNR, X-ray super-res"), (7.83, 2, "", "CGPA · B.Tech AI & ML")]
    for i, (v, dp, suf, lab) in enumerate(facts):
        cx, cy = 560 + (i % 2) * 172, (i // 2) * 168
        o.append(f'<rect x="{cx+.5}" y="{cy+.5}" width="159" height="{159 if i < 2 else H-cy-1}" rx="20" fill="{T["paper"]}" stroke="{T["line"]}"/>')
        for j in range(F):
            val = v * (1 - (1 - j / (F - 1)) ** 3)
            o.append(f'<text class="serif f{j}" x="{cx+18}" y="{cy+74}" font-size="46" fill="{T["ink"]}">{val:.{dp}f}'
                     f'<tspan font-size="24" fill="{T["acc"]}">{esc(suf)}</tspan></text>')
        for li, ln in enumerate(wrap(lab, "sans", 13.5, 128)):
            o.append(f'<text class="sans" x="{cx+18}" y="{cy+104+li*18}" font-size="13.5" fill="{T["ink2"]}">{esc(ln)}</text>')
    svg = svg_open(W, H, css) + "".join(o) + "</svg>"
    write("about", T, svg)


# ================================================================== PROJECT TOYS
SX, SY, SW, SH = 16, 16, 408, 196  # toy screen inside a 440-wide card


def toy_radar(T):
    cx, cy, R = SX + 108, SY + 102, 66
    ang = [-90 + k * 72 for k in range(5)]

    def P(vals):
        return " ".join(f"{cx + R*v*math.cos(math.radians(a)):.1f},{cy + R*v*math.sin(math.radians(a)):.1f}" for v, a in zip(vals, ang))
    shapes = [[.86, .78, .35, .55, .3], [.55, .48, .82, .9, .42], [.95, .35, .7, .45, .62]]
    names = ["The Architect", "The Diplomat", "The Explorer"]
    kt = "0;.27;.33;.6;.66;.93;1"
    vals = ";".join(P(s) for s in [shapes[0], shapes[0], shapes[1], shapes[1], shapes[2], shapes[2], shapes[0]])
    o = []
    for ring in (1, .66, .33):
        o.append(f'<polygon points="{P([ring]*5)}" fill="none" stroke="{T["scrline"]}"/>')
    for a, lab in zip(ang, "OCEAN"):
        o.append(f'<line x1="{cx}" y1="{cy}" x2="{cx + R*math.cos(math.radians(a)):.1f}" y2="{cy + R*math.sin(math.radians(a)):.1f}" stroke="{T["scrline"]}"/>'
                 f'<text class="mono" x="{cx + (R+13)*math.cos(math.radians(a)):.1f}" y="{cy + (R+13)*math.sin(math.radians(a)) + 4:.1f}" text-anchor="middle" font-size="11" fill="{T["scrink2"]}">{lab}</text>')
    o.append(f'<polygon points="{P(shapes[0])}" fill="{T["acc"]}" fill-opacity=".32" stroke="{T["acc"]}" stroke-width="2" stroke-linejoin="round">'
             f'<animate attributeName="points" dur="9s" repeatCount="indefinite" keyTimes="{kt}" values="{vals}" calcMode="spline" '
             f'keySplines="{";".join([".6 0 .3 1"]*6)}"/></polygon>')
    traits = ["openness", "conscientious.", "extraversion", "agreeableness", "neuroticism"]
    bx, bw = SX + 222, 120
    for k, tr in enumerate(traits):
        y = SY + 34 + k * 26
        seq = [shapes[0][k], shapes[0][k], shapes[1][k], shapes[1][k], shapes[2][k], shapes[2][k], shapes[0][k]]
        o.append(f'<text class="mono" x="{bx}" y="{y}" font-size="10.5" fill="{T["scrink2"]}">{tr}</text>'
                 f'<rect x="{bx}" y="{y+5}" width="{bw+50}" height="5" rx="2.5" fill="{T["scrline"]}"/>'
                 f'<rect x="{bx}" y="{y+5}" width="{(bw+50)*seq[0]:.0f}" height="5" rx="2.5" fill="{T["scrink"]}">'
                 f'<animate attributeName="width" dur="9s" repeatCount="indefinite" keyTimes="{kt}" values="{";".join(f"{(bw+50)*s:.0f}" for s in seq)}" '
                 f'calcMode="spline" keySplines="{";".join([".6 0 .3 1"]*6)}"/></rect>')
    for k, nm in enumerate(names):
        o.append(f'<text class="mono rp{k}" x="{bx}" y="{SY+176}" font-size="12" fill="{T["scrink"]}">→ <tspan fill="{T["acc2"]}">{nm}</tspan> · p=0.{89 - k*7}</text>')
    css = "".join(windows(f"rp{k}", 3, k, "opacity:1", "opacity:0", 3) + f".rp{k}{{animation:rp{k} 9s infinite;opacity:0}}" for k in range(3))
    return "".join(o), css


def toy_spectrum(T):
    C, S = 10, 8
    random.seed(4)
    x0, y0, cw, ch = SX + 20, SY + 30, 36.8, 92
    pu_sets = [{1, 4, 7}, {1, 2, 7}, {2, 5, 8}, {0, 5, 8, 9}, {0, 3, 6}, {3, 6, 9}, {4, 6, 9}, {1, 4, 8}]
    fixed = [(k * 3) % C for k in range(S)]  # round-robin-ish fixed scheduler
    o, css = [], ""
    for c in range(C):
        o.append(f'<rect x="{x0 + c*cw + 2:.1f}" y="{y0}" width="{cw-4:.1f}" height="{ch}" rx="5" fill="{T["scrline"]}" fill-opacity=".45"/>'
                 f'<text class="mono" x="{x0 + c*cw + cw/2:.1f}" y="{y0+ch+14}" text-anchor="middle" font-size="9.5" fill="{T["scrink2"]}">ch{c}</text>')
    coll = 0
    for k in range(S):
        css += windows(f"sp{k}", S, k, "opacity:1", "opacity:0", 1.2) + f".sp{k}{{animation:sp{k} 11s infinite;opacity:0}}"
        g = [f'<g class="sp{k}">']
        for c in pu_sets[k]:
            g.append(f'<rect x="{x0 + c*cw + 2:.1f}" y="{y0}" width="{cw-4:.1f}" height="{ch}" rx="5" fill="{T["pu"]}" fill-opacity=".8"/>'
                     f'<text class="mono" x="{x0 + c*cw + cw/2:.1f}" y="{y0+16}" text-anchor="middle" font-size="9" fill="{T["scr"]}">PU</text>')
        free = [c for c in range(C) if c not in pu_sets[k]]
        rl = free[(k * 7) % len(free)]
        g.append(f'<rect x="{x0 + rl*cw + 6:.1f}" y="{y0+ch-34}" width="{cw-12:.1f}" height="26" rx="5" fill="{T["acc"]}"/>'
                 f'<text class="mono" x="{x0 + rl*cw + cw/2:.1f}" y="{y0+ch-17}" text-anchor="middle" font-size="9" fill="#fff">RL</text>')
        fc = fixed[k]
        hit = fc in pu_sets[k]
        coll += hit
        g.append(f'<rect x="{x0 + fc*cw + 6:.1f}" y="{y0+30}" width="{cw-12:.1f}" height="24" rx="5" fill="none" stroke="#fff" stroke-width="1.6" stroke-dasharray="{"0" if hit else "3 2"}"/>'
                 + (f'<text class="mono mb" x="{x0 + fc*cw + cw/2:.1f}" y="{y0+47}" text-anchor="middle" font-size="12" fill="{T["acc2"]}">✕</text>' if hit else
                    f'<text class="mono" x="{x0 + fc*cw + cw/2:.1f}" y="{y0+46}" text-anchor="middle" font-size="9" fill="#fff">FX</text>'))
        g.append(f'<text class="mono" x="{SX+20}" y="{SY+178}" font-size="11.5" fill="{T["scrink"]}">collisions: RL <tspan fill="{T["acc2"]}">0</tspan> · fixed <tspan fill="{T["acc2"]}">{coll}</tspan>'
                 f'<tspan fill="{T["scrink2"]}">   step {k+1}/{S}</tspan></text>')
        g.append("</g>")
        o.append("".join(g))
    o.append(f'<rect x="{SX+268}" y="{SY+10}" width="9" height="9" rx="2" fill="{T["acc"]}"/><text class="mono" x="{SX+281}" y="{SY+18}" font-size="9.5" fill="{T["scrink2"]}">RL</text>'
             f'<rect x="{SX+302}" y="{SY+10}" width="9" height="9" rx="2" fill="none" stroke="#fff"/><text class="mono" x="{SX+315}" y="{SY+18}" font-size="9.5" fill="{T["scrink2"]}">fixed</text>'
             f'<rect x="{SX+348}" y="{SY+10}" width="9" height="9" rx="2" fill="{T["pu"]}"/><text class="mono" x="{SX+361}" y="{SY+18}" font-size="9.5" fill="{T["scrink2"]}">PU</text>'
             f'<text class="mono" x="{SX+20}" y="{SY+18}" font-size="9.5" fill="{T["scrink2"]}">5G/6G band · live</text>')
    return "".join(o), css


def chest(T, cx, top):
    o = [f'<ellipse cx="{cx-40}" cy="{top+78}" rx="40" ry="66" fill="#0b0828" opacity=".75"/>',
         f'<ellipse cx="{cx+40}" cy="{top+78}" rx="40" ry="66" fill="#0b0828" opacity=".75"/>',
         f'<ellipse cx="{cx+16}" cy="{top+104}" rx="30" ry="26" fill="{T["scrink"]}" opacity=".28"/>']
    for side in (-1, 1):
        for k in range(8):
            y = top + 22 + k * 16
            spread = 66 + k * 2.5
            o.append(f'<path d="M{cx + side*7},{y} Q{cx + side*spread},{y-14} {cx + side*(spread+6)},{y+20}" fill="none" '
                     f'stroke="{T["scrink"]}" stroke-width="{4.2 - k*.2:.1f}" stroke-linecap="round" opacity="{.85 - k*.04:.2f}"/>')
        o.append(f'<path d="M{cx + side*8},{top+12} Q{cx + side*40},{top+2} {cx + side*78},{top+10}" fill="none" stroke="{T["scrink"]}" stroke-width="4.5" stroke-linecap="round"/>')
    for k in range(10):
        o.append(f'<rect x="{cx-5}" y="{top + 4 + k*15}" width="10" height="12" rx="3" fill="{T["scrink"]}" opacity=".9"/>')
    return "".join(o)


def toy_xray(T):
    cx, top = SX + SW / 2, SY + 18
    base = chest(T, cx, top)
    o = [f'<g filter="url(#lowres)" opacity=".75">{base}</g>',
         f'<rect x="{SX}" y="{SY}" width="{SW}" height="{SH}" fill="url(#pix)"/>',
         f'<g clip-path="url(#sharp)"><rect x="{SX}" y="{SY}" width="{SW}" height="{SH}" fill="{T["scr"]}"/>{base}</g>',
         f'<g><rect x="{cx-1}" y="{SY}" width="2" height="{SH}" fill="{T["acc"]}"/>'
         f'<circle cx="{cx}" cy="{SY+SH/2}" r="13" fill="{T["acc"]}"/>'
         f'<text class="mono" x="{cx}" y="{SY+SH/2+4}" text-anchor="middle" font-size="11" fill="#fff">⇔</text>'
         f'<animateTransform attributeName="transform" type="translate" dur="7s" repeatCount="indefinite" '
         f'values="-110 0;120 0;-110 0" keyTimes="0;.5;1" calcMode="spline" keySplines=".6 0 .3 1;.6 0 .3 1"/></g>',
         f'<text class="mono" x="{SX+14}" y="{SY+SH-12}" font-size="10.5" fill="{T["scrink2"]}">← low-res input</text>',
         f'<text class="mono" x="{SX+SW-14}" y="{SY+SH-12}" text-anchor="end" font-size="10.5" fill="{T["scrink2"]}">GAN output →</text>',
         f'<text class="mono" x="{SX+SW-14}" y="{SY+20}" text-anchor="end" font-size="10.5" fill="{T["scrink"]}">2× · PSNR 34.77 dB</text>']
    defs = (f'<filter id="lowres" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="2.6"/></filter>'
            f'<pattern id="pix" width="6" height="6" patternUnits="userSpaceOnUse"><rect width="6" height="6" fill="none" stroke="{T["scr"]}" stroke-opacity=".55" stroke-width="1"/></pattern>'
            f'<clipPath id="sharp"><rect x="{cx}" y="{SY}" width="{SW}" height="{SH}">'
            f'<animate attributeName="x" dur="7s" repeatCount="indefinite" values="{cx-110};{cx+120};{cx-110}" keyTimes="0;.5;1" '
            f'calcMode="spline" keySplines=".6 0 .3 1;.6 0 .3 1"/></rect></clipPath>')
    return "".join(o), "", defs


def bubble(T, x, y, text, who, maxw=250):
    lines = wrap(text, "sans", 12.5, maxw)
    w = max(measure(l, "sans", 12.5) for l in lines) + 24
    h = 14 + len(lines) * 17
    me = who == "you"
    bx = x - w if me else x
    fill = T["acc"] if me else T["scr2"]
    o = [f'<rect x="{bx:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="12" fill="{fill}"/>']
    for i, l in enumerate(lines):
        o.append(f'<text class="sans" x="{bx+12:.1f}" y="{y + 20 + i*17}" font-size="12.5" fill="#fff">{esc(l)}</text>')
    return "".join(o), h


def toy_chat(T):
    o = [f'<text class="mono" x="{SX+18}" y="{SY+22}" font-size="10.5" fill="{T["scrink2"]}">chiron · groq llm · no data stored</text>',
         f'<circle cx="{SX+SW-22}" cy="{SY+18}" r="4" fill="#5cd68a"/>']
    seq = [("you", "Headache and a mild fever since yesterday. What should I do?"),
           ("bot", "Severity: low. Rest, fluids, paracetamol if you have no allergy. See a doctor if it lasts past 3 days."),
           ("bot", "3 pharmacies within 1 km · nearest open now ↗")]
    y = SY + 34
    css = ""
    starts = [6, 34, 50]
    for k, (who, txt) in enumerate(seq):
        b, h = bubble(T, SX + SW - 16 if who == "you" else SX + 16, y, txt, who, 270 if who == "bot" else 230)
        s = starts[k]
        css += (f".cb{k}{{animation:cb{k} 11s infinite;opacity:0}}@keyframes cb{k}{{0%,{s}%{{opacity:0;transform:translateY(8px)}}"
                f"{s+4}%,90%{{opacity:1;transform:none}}96%,100%{{opacity:0}}}}")
        o.append(f'<g class="cb{k}">{b}</g>')
        y += h + 8
    # typing dots between question and answer
    css += (".ty{animation:ty 11s infinite;opacity:0}@keyframes ty{0%,13%{opacity:0}15%,32%{opacity:1}34%,100%{opacity:0}}"
            ".td{animation:td 1s ease-in-out infinite}@keyframes td{0%,100%{opacity:.3}50%{opacity:1}}")
    o.append(f'<g class="ty"><rect x="{SX+16}" y="{SY+92}" width="52" height="26" rx="13" fill="{T["scr2"]}"/>'
             + "".join(f'<circle class="td" style="animation-delay:{i*.2}s" cx="{SX+31+i*11}" cy="{SY+105}" r="3" fill="#fff"/>' for i in range(3)) + "</g>")
    return "".join(o), css


def project_card(T, slug, meta, title, desc, num, stack, toy):
    W, H = 440, 452
    res = toy(T)
    body, tcss = res[0], res[1]
    tdefs = res[2] if len(res) > 2 else ""
    css = tcss
    defs = (f'<clipPath id="screen"><rect x="{SX}" y="{SY}" width="{SW}" height="{SH}" rx="14"/></clipPath>' + tdefs)
    o = [f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="22" fill="{T["paper"]}" stroke="{T["line"]}"/>',
         f'<g clip-path="url(#screen)"><rect x="{SX}" y="{SY}" width="{SW}" height="{SH}" fill="{T["scr"]}"/>{body}</g>',
         f'<text class="mono" x="24" y="{SY+SH+34}" font-size="12" fill="{T["ink3"]}">{esc(meta)}</text>']
    tl = wrap(title, "serif", 31, W - 48)
    y = SY + SH + 70
    for ln in tl:
        o.append(f'<text class="serif" x="22" y="{y}" font-size="31" fill="{T["ink"]}">{esc(ln)}</text>')
        y += 32
    y -= 6
    for ln in wrap(desc, "sans", 14.5, W - 48):
        y += 21
        o.append(f'<text class="sans" x="24" y="{y}" font-size="14.5" fill="{T["ink2"]}">{esc(ln)}</text>')
    y += 30
    nb, rest = num
    o.append(f'<text class="mono" x="24" y="{y}" font-size="13" fill="{T["ink2"]}"><tspan fill="{T["acc"]}" font-weight="500">{esc(nb)}</tspan>{esc(rest)}</text>')
    x, y = 24, H - 40
    for s in stack:
        c, w = chip(x, y, s, T, size=11, padx=9)
        o.append(c)
        x += w + 6
    svg = svg_open(W, H, css, defs) + "".join(o) + "</svg>"
    write(f"project-{slug}", T, svg)


def cognify(T):
    W, H = 900, 262
    sx, sy, sw, sh = 470, 16, 414, 230
    topics = ["ML basics", "NLP", "Computer vision"]
    steps = ["intro", "core maths", "first model", "project", "quiz"]
    css, o = "", []
    o.append(f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="22" fill="{T["paper"]}" stroke="{T["line"]}"/>')
    o.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="14" fill="{T["scr"]}"/>')
    o.append(f'<text class="mono" x="{sx+20}" y="{sy+28}" font-size="10.5" fill="{T["scrink2"]}">pick a topic</text>')
    x = sx + 20
    for k, tp in enumerate(topics):
        w = measure(tp, "mono", 11.5) + 22
        css += windows(f"tp{k}", 3, k, "opacity:1", "opacity:0", 2) + f".tp{k}{{animation:tp{k} 15s infinite;opacity:0}}"
        o.append(f'<rect x="{x:.0f}" y="{sy+38}" width="{w:.0f}" height="24" rx="12" fill="none" stroke="{T["scrline"]}"/>'
                 f'<g class="tp{k}"><rect x="{x:.0f}" y="{sy+38}" width="{w:.0f}" height="24" rx="12" fill="{T["acc"]}"/></g>'
                 f'<text class="mono" x="{x + w/2:.0f}" y="{sy+54}" text-anchor="middle" font-size="11.5" fill="#fff">{tp}</text>')
        x += w + 8
    o.append(f'<text class="mono" x="{sx+20}" y="{sy+90}" font-size="10.5" fill="{T["scrink2"]}">your track · generated</text>')
    nx0, nx1, ny = sx + 36, sx + sw - 36, sy + 134
    o.append(f'<line x1="{nx0}" y1="{ny}" x2="{nx1}" y2="{ny}" stroke="{T["scrline"]}" stroke-width="2"/>')
    o.append(f'<line class="trk" x1="{nx0}" y1="{ny}" x2="{nx1}" y2="{ny}" stroke="{T["acc"]}" stroke-width="2"/>')
    css += (".trk{animation:trk 5s ease-in-out infinite;transform-box:fill-box;transform-origin:left}"
            "@keyframes trk{0%{transform:scaleX(0)}80%,100%{transform:scaleX(1)}}")
    for k, st in enumerate(steps):
        x = nx0 + (nx1 - nx0) * k / (len(steps) - 1)
        d = k * 16
        css += (f".nd{k}{{animation:nd{k} 5s ease-in-out infinite}}@keyframes nd{k}{{0%,{d}%{{fill:{T['scr']}}}{d+4}%,100%{{fill:{T['acc']}}}}}")
        o.append(f'<circle class="nd{k}" cx="{x:.0f}" cy="{ny}" r="9" fill="{T["scr"]}" stroke="{T["acc"]}" stroke-width="2"/>'
                 f'<text class="mono" x="{x:.0f}" y="{ny+30}" text-anchor="middle" font-size="10.5" fill="{T["scrink"]}">{st}</text>')
    o.append(f'<rect x="{sx+20}" y="{sy+186}" width="{sw-40}" height="28" rx="10" fill="{T["scr2"]}"/>'
             f'<text class="sans" x="{sx+32}" y="{sy+204}" font-size="12.5" fill="{T["scrink"]}">mentor: "Start with linear regression, then we build up."</text>')
    o.append(f'<text class="mono" x="26" y="48" font-size="12" fill="{T["ink3"]}">LLMs · NLP · diffusion models</text>')
    o.append(f'<text class="serif" x="24" y="92" font-size="34" fill="{T["ink"]}">Cognify, a tutor <tspan class="it" fill="{T["acc"]}">that adapts</tspan></text>')
    y = 104
    for ln in wrap("An adaptive learning platform. An NLP chatbot mentor answers questions in real time, and diffusion models with adaptive ML generate a learning track tailored to each learner.", "sans", 14.5, 410):
        y += 21
        o.append(f'<text class="sans" x="26" y="{y}" font-size="14.5" fill="{T["ink2"]}">{esc(ln)}</text>')
    x = 26
    for s in ["LLMs", "Diffusion", "Django", "React"]:
        c, w = chip(x, H - 50, s, T, size=11, padx=9)
        o.append(c)
        x += w + 6
    svg = svg_open(W, H, css) + "".join(o) + "</svg>"
    write("project-cognify", T, svg)


PROJECTS = [
    ("personality", "classical ML · IEEE CCIC 2026", "Personality, predicted",
     "An XGBoost + SMOTE classifier that reads 25 answers and predicts a Big Five type. It became a co-authored paper on IEEE Xplore and a full-stack app.",
     ("89.54%", " accuracy · leakage-free pipeline"), ["XGBoost", "SMOTE", "Flask", "React"], toy_radar),
    ("spectrum", "deep reinforcement learning", "5G/6G spectrum, shared by deep RL",
     "A Dueling Double DQN agent senses which licensed users are on air and hops to a free channel, while a fixed scheduler keeps colliding.",
     ("0.0%", " collisions · up to +40% throughput"), ["PyTorch", "Gymnasium", "Streamlit", "Docker"], toy_spectrum),
    ("xray", "computer vision · GANs", "Sharper chest X-rays",
     "A modified ESRGAN that upscales chest X-rays 2×. A clinical loss (L1 + MS-SSIM + edges) stops it from inventing anatomy that isn't there.",
     ("34.77 dB", " PSNR · 0.926 SSIM"), ["PyTorch", "OpenCV", "Optuna", "FastAPI"], toy_xray),
    ("chiron", "LLMs · healthcare", "Chiron, a pocket health assistant",
     "An LLM symptom checker with severity levels, a drug-interaction checker and a nearby hospital and pharmacy map. Stores no medical data.",
     ("Groq", " LLM · OpenStreetMap · Flask"), ["Python", "Groq", "Flask", "OSM"], toy_chat),
]


# ================================================================== NETWORK
HIDDEN = [
    ("IEEE CCIC 2026 paper", "Feb 2026 · paper + app",
     "xgboost:1 smote:.95 feateng:.85 sklearn:.7 datacleaning:.7 viz:.65 pandas:.6 python:.6 react:.55 flask:.55 rest:.5 jupyter:.4"),
    ("5G/6G spectrum · deep RL", "2026 · project",
     "drl:1 pytorch:.85 gym:.8 stats:.75 streamlit:.75 pandas:.7 numpy:.7 viz:.7 datacleaning:.55 xgboost:.5 sklearn:.5 docker:.5 python:.6"),
    ("X-ray super-resolution", "2025 · project",
     "pytorch:1 gans:1 opencv:.8 wandb:.7 hpo:.6 numpy:.6 jupyter:.6 fastapi:.45 python:.6"),
    ("Cognify · adaptive learning", "2025 · project", "llm:1 nlp:.9 diffusion:.8 python:.6 django:.5 react:.5"),
    ("Chiron AI · health assistant", "2025 · project", "llm:1 nlp:.75 python:.7 flask:.6 rest:.45"),
    ("AI Intern · IBM SkillsBuild", "Jul – Aug 2024", "nlp:1 intent:1 python:.7 git:.6 sklearn:.5 rest:.4"),
    ("B.Tech coursework & certs", "2023 → 2027",
     "java:1 sac:1 sql:.85 mysql:.8 sklearn:.5 pytorch:.4 opencv:.4 git:.4"),
]
LEFT_SK = [("python", "Python"), ("sql", "SQL"), ("java", "Java"), ("sklearn", "Scikit-learn"), ("xgboost", "XGBoost"),
           ("smote", "SMOTE"), ("feateng", "Feature eng."), ("hpo", "Optuna / HPO"), ("stats", "Stat. testing"),
           ("pandas", "Pandas"), ("numpy", "NumPy"), ("viz", "Matplotlib"), ("datacleaning", "Data cleaning"),
           ("mysql", "MySQL"), ("sac", "SAP Analytics"), ("jupyter", "Jupyter"), ("git", "Git")]
RIGHT_SK = [("pytorch", "PyTorch"), ("gans", "GANs / ESRGAN"), ("drl", "Deep RL (DQN)"), ("gym", "Gymnasium"),
            ("diffusion", "Diffusion"), ("opencv", "OpenCV"), ("llm", "LLMs"), ("nlp", "NLP"), ("intent", "Intent clf."),
            ("docker", "Docker"), ("wandb", "W&B"), ("streamlit", "Streamlit"), ("rest", "REST APIs"),
            ("fastapi", "FastAPI"), ("flask", "Flask"), ("django", "Django"), ("react", "React")]


def network(T):
    W, H = 1000, 640
    n = len(HIDDEN)
    DUR = n * 2.6
    hx0, hx1 = 330, 670
    top, row = 70, 30
    hh, hgap = 62, 14
    hy0 = top + (len(LEFT_SK) * row - (n * hh + (n - 1) * hgap)) / 2
    pos = {}
    o, css = [], ""
    o.append(f'<text class="mono" x="20" y="34" font-size="12" fill="{T["ink3"]}">output layer · ŷ</text>'
             f'<text class="mono" x="{W/2}" y="34" text-anchor="middle" font-size="12" fill="{T["ink3"]}">hidden layer · h(l)</text>'
             f'<text class="mono" x="{W-20}" y="34" text-anchor="end" font-size="12" fill="{T["ink3"]}">output layer · ŷ</text>')
    # skills
    sk_els = []
    for side, lst in ((0, LEFT_SK), (1, RIGHT_SK)):
        for i, (k, lab) in enumerate(lst):
            y = top + i * row
            w = measure(lab, "mono", 12) + 24
            x = 20 if side == 0 else W - 20 - w
            pos[k] = (x + w if side == 0 else x, y + 11)
            sk_els.append((k, x, y, w, lab))
    # edges (drawn under everything)
    uses = [dict((u.split(":")[0], float(u.split(":")[1])) for u in h[2].split()) for h in HIDDEN]
    for i, u in enumerate(uses):
        cy = hy0 + i * (hh + hgap) + hh / 2
        a, b = i * 100 / n, (i + 1) * 100 / n
        css += (f"@keyframes e{i}{{0%,{a:.2f}%{{stroke-opacity:0;stroke:{T['indigo']}}}"
                f"{a+2:.2f}%,{b-6:.2f}%{{stroke-opacity:var(--w);stroke:{T['indigo']}}}"
                f"{b-3.5:.2f}%{{stroke-opacity:var(--w);stroke:{T['acc']}}}{b:.2f}%,100%{{stroke-opacity:0;stroke:{T['acc']}}}}}"
                f".e{i}{{animation:e{i} {DUR}s infinite,flow 1s linear infinite;stroke-opacity:0}}")
        for k, w in u.items():
            if k not in pos:
                continue
            sx_, sy_ = pos[k]
            ex = hx0 if sx_ < W / 2 else hx1
            mx = (sx_ + ex) / 2
            d = f"M{ex},{cy:.1f} C{mx:.1f},{cy:.1f} {mx:.1f},{sy_:.1f} {sx_:.1f},{sy_:.1f}"
            o.append(f'<path d="{d}" fill="none" stroke="{T["line"]}" stroke-width="1"/>')
            o.append(f'<path class="e{i}" style="--w:{.25 + .75*w:.2f}" d="{d}" fill="none" stroke-width="{1 + 2.2*w:.1f}" stroke-dasharray="6 5"/>')
    css += "@keyframes flow{to{stroke-dashoffset:-22}}"
    # hidden cards
    for i, (title, when, _) in enumerate(HIDDEN):
        y = hy0 + i * (hh + hgap)
        css += windows(f"h{i}", n, i, f"fill:{T['indigosoft']};stroke:{T['indigo']}", f"fill:{T['paper']};stroke:{T['line']}", 2)
        css += f".h{i}{{animation:h{i} {DUR}s infinite}}"
        o.append(f'<rect class="h{i}" x="{hx0}" y="{y:.1f}" width="{hx1-hx0}" height="{hh}" rx="14" fill="{T["paper"]}" stroke="{T["line"]}"/>'
                 f'<text class="mono" x="{hx0+18}" y="{y+23:.1f}" font-size="11" fill="{T["ink3"]}">{esc(when)}</text>'
                 f'<text class="serif" x="{hx0+18}" y="{y+48:.1f}" font-size="21" fill="{T["ink"]}">{esc(title)}</text>')
    # skill pills: each lights up in the phases whose hidden node uses it
    for k, x, y, w, lab in sk_els:
        frames = ["0%{fill:" + T["paper"] + "}"]
        for i, u in enumerate(uses):
            if k in u:
                a, b = i * 100 / n, (i + 1) * 100 / n
                frames.append(f"{a:.2f}%{{fill:{T['paper']}}}{a+2:.2f}%{{fill:{T['indigosoft']}}}"
                              f"{b-5:.2f}%{{fill:{T['indigosoft']}}}{b-2.5:.2f}%{{fill:{T['accsoft']}}}{b:.2f}%{{fill:{T['paper']}}}")
        frames.append("100%{fill:" + T["paper"] + "}")
        css += f"@keyframes s_{k}{{{''.join(frames)}}}.s_{k}{{animation:s_{k} {DUR}s infinite}}"
        o.append(f'<rect class="s_{k}" x="{x:.1f}" y="{y}" width="{w:.1f}" height="22" rx="11" fill="{T["paper"]}" stroke="{T["line"]}"/>'
                 f'<text class="mono" x="{x + w/2:.1f}" y="{y+15}" text-anchor="middle" font-size="12" fill="{T["ink"]}">{esc(lab)}</text>')
    o.append(f'<text class="mono" x="{W/2}" y="{H-14}" text-anchor="middle" font-size="12" fill="{T["ink3"]}">'
             f'<tspan fill="{T["indigo"]}">━ forward()</tspan>  role → skills     <tspan fill="{T["acc"]}">━ backward()</tspan>  skills → role</text>')
    svg = svg_open(W, H, css) + "".join(o) + "</svg>"
    write("network", T, svg)


# ================================================================== PATH / TIMELINE
PATH = [
    (2026.1, "Feb 2026", "Co-author, IEEE CCIC 2026",
     "Presented “Automated Personality Assessment Using XGBoost” at Mohan Babu University. Published on IEEE Xplore."),
    (2025.85, "Oct – Dec 2025", "Agentathon 2025 · Buildverse.AI",
     "Built at GDG Hyderabad’s record-breaking agentic-AI hackathon; coordinated ops for 200+ devs at Buildverse.AI."),
    (2025.5, "2025 – 26", "SAP Code Unnati × Edunet",
     "Advanced program in AI/ML, deep learning, edge computing and SAP Analytics Cloud."),
    (2024.55, "Jul – Aug 2024", "AI Intern, IBM SkillsBuild",
     "NLP preprocessing and intent classification for a production chatbot. Benchmarked models, wrote tests, Agile team."),
    (2023.6, "2023 – 2027", "B.Tech CSE (AI & ML), KGRCET",
     "CGPA 7.83. ML, deep learning, NLP, DSA, DBMS. Graduating May 2027."),
    (2022.2, "2021 – 2023", "Intermediate (MPC), Sree Tapasya",
     "92.6% aggregate. Where the linear algebra started."),
]


def path(T):
    W = 900
    cx0, cx1, cy0, cy1 = 60, 870, 40, 190
    t0, t1 = 2021.5, 2026.9
    random.seed(3)

    def X(t):
        return cx0 + (cx1 - cx0) * (t - t0) / (t1 - t0)

    def L(t):
        return .08 + .9 * math.exp(-1.05 * (t - t0))

    def Y(v):
        return cy1 - (cy1 - cy0) * v

    pts = []
    N = 120
    for i in range(N + 1):
        t = t0 + (t1 - t0) * i / N
        v = L(t) + random.uniform(-.025, .025) * (1 - i / N + .2)
        pts.append((X(t), Y(min(max(v, 0), 1))))
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    plen = sum(math.dist(pts[i], pts[i + 1]) for i in range(N))
    row, top = 84, 250
    H = top + row * len(PATH) + 10
    css = (f".lc{{stroke-dasharray:{plen:.0f};animation:lc 10s cubic-bezier(.5,0,.3,1) infinite}}"
           f"@keyframes lc{{0%{{stroke-dashoffset:{plen:.0f}}}55%,94%{{stroke-dashoffset:0}}100%{{stroke-dashoffset:0;opacity:0}}}}")
    o = [f'<rect x=".5" y=".5" width="{W-1}" height="226" rx="22" fill="{T["paper"]}" stroke="{T["line"]}"/>',
         f'<text class="mono" x="24" y="30" font-size="11.5" fill="{T["ink3"]}">training loss</text>',
         f'<text class="mono" x="{W-24}" y="30" text-anchor="end" font-size="11.5" fill="{T["ink3"]}">epoch →</text>']
    for gy in (0, .25, .5, .75, 1):
        o.append(f'<line x1="{cx0}" y1="{Y(gy):.1f}" x2="{cx1}" y2="{Y(gy):.1f}" stroke="{T["line"]}" stroke-dasharray="2 4"/>')
    for yr in range(2022, 2027):
        o.append(f'<text class="mono" x="{X(yr):.1f}" y="{cy1+24}" text-anchor="middle" font-size="11" fill="{T["ink3"]}">{yr}</text>')
    o.append(f'<path class="lc" d="{d}" fill="none" stroke="{T["acc"]}" stroke-width="2.2" stroke-linejoin="round"/>')
    for j, (t, *_rest) in enumerate(sorted(PATH)):
        frac = (X(t) - cx0) / (cx1 - cx0)
        a = frac * 55
        css += (f".ck{j}{{animation:ck{j} 10s infinite;opacity:0}}@keyframes ck{j}{{0%,{a:.1f}%{{opacity:0}}{a+2:.1f}%,94%{{opacity:1}}100%{{opacity:0}}}}")
        o.append(f'<g class="ck{j}"><circle cx="{X(t):.1f}" cy="{Y(L(t)):.1f}" r="6" fill="{T["paper"]}" stroke="{T["indigo"]}" stroke-width="2.4"/>'
                 f'<text class="mono" x="{X(t):.1f}" y="{Y(L(t)) - 13:.1f}" text-anchor="middle" font-size="10.5" fill="{T["indigo"]}">ckpt {j+1}</text></g>')
    ex, ey = pts[-1]
    o.append(f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="5" fill="{T["acc"]}"/><circle class="pulse" cx="{ex:.1f}" cy="{ey:.1f}" r="5" fill="{T["acc"]}"/>'
             f'<text class="mono" x="{ex-10:.1f}" y="{ey-14:.1f}" text-anchor="end" font-size="11" fill="{T["acc"]}">now · still training</text>')
    # rows
    o.append(f'<line x1="170" y1="{top}" x2="170" y2="{H-30}" stroke="{T["line"]}" stroke-width="2"/>')
    for i, (t, when, title, desc) in enumerate(PATH):
        y = top + i * row
        ck = len(PATH) - i
        o.append(f'<text class="mono" x="0" y="{y+22}" font-size="12.5" fill="{T["acc"]}">{esc(when)}</text>'
                 f'<text class="mono" x="0" y="{y+40}" font-size="11" fill="{T["ink3"]}">ckpt {ck}</text>'
                 f'<circle cx="170" cy="{y+17}" r="6" fill="{T["bg"]}" stroke="{T["acc"] if i == 0 else T["ink3"]}" stroke-width="2"/>'
                 f'<text class="serif" x="196" y="{y+25}" font-size="24" fill="{T["ink"]}">{esc(title)}</text>')
        for li, ln in enumerate(wrap(desc, "sans", 14.5, W - 200)[:2]):
            o.append(f'<text class="sans" x="196" y="{y+48 + li*19}" font-size="14.5" fill="{T["ink2"]}">{esc(ln)}</text>')
    svg = svg_open(W, H, css) + "".join(o) + "</svg>"
    write("path", T, svg)


# ================================================================== CONTACT ENDPOINTS
ENDPOINTS = [
    ("email", "POST", "/email", "rohitsingh767194@gmail.com"),
    ("linkedin", "GET", "/linkedin", "in/rohithsing"),
    ("portfolio", "GET", "/portfolio", "rohithsing.github.io"),
    ("resume", "GET", "/resume.pdf", "1 page"),
    ("github", "GET", "/github", "rohithsing"),
    ("instagram", "GET", "/instagram", "@r0h1th_s1n9h"),
]


def endpoint(T, i, slug, method, route, val):
    W, H = 430, 60
    col = T["acc"] if method == "POST" else T["indigo"]
    d = i * 0.7
    css = (f".ok{{animation:ok 6s {d:.1f}s infinite;opacity:0}}@keyframes ok{{0%,40%{{opacity:0}}45%,85%{{opacity:1}}90%,100%{{opacity:0}}}}"
           f".vl{{animation:vl 6s {d:.1f}s infinite}}@keyframes vl{{0%,40%{{opacity:1}}45%,85%{{opacity:0}}90%,100%{{opacity:1}}}}")
    mw = measure(method, "monob", 11.5) + 18
    o = [f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="16" fill="{T["paper"]}" stroke="{T["line"]}"/>',
         f'<rect x="16" y="18" width="{mw:.0f}" height="24" rx="12" fill="{col}"/>',
         f'<text class="mono mb" x="{16 + mw/2:.0f}" y="34" text-anchor="middle" font-size="11.5" fill="#fff">{method}</text>',
         f'<text class="mono mb" x="{28 + mw:.0f}" y="35" font-size="15" fill="{T["ink"]}">{esc(route)}</text>',
         f'<text class="mono vl" x="{W-18}" y="35" text-anchor="end" font-size="12" fill="{T["ink3"]}">{esc(val)}</text>',
         f'<text class="mono ok" x="{W-18}" y="35" text-anchor="end" font-size="12" fill="{T["acc"]}">200 OK ↗</text>']
    svg = svg_open(W, H, css) + "".join(o) + "</svg>"
    write(f"ep-{slug}", T, svg)


# ================================================================== FOOTER
def footer(T):
    W, H = 900, 150
    random.seed(9)
    pts = []
    for i in range(81):
        x = 40 + i * 10
        v = math.exp(-i / 14) + random.uniform(-.04, .04) * math.exp(-i / 30)
        pts.append((x, 100 - 70 * max(v, 0)))
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    plen = sum(math.dist(pts[i], pts[i + 1]) for i in range(80))
    css = (f".lc{{stroke-dasharray:{plen:.0f};animation:lc 7s ease-out infinite}}"
           f"@keyframes lc{{0%{{stroke-dashoffset:{plen:.0f}}}60%,95%{{stroke-dashoffset:0}}100%{{stroke-dashoffset:0;opacity:0}}}}"
           ".msg{animation:msg 7s infinite}@keyframes msg{0%,55%{opacity:0}62%,95%{opacity:1}100%{opacity:0}}")
    o = [f'<line x1="40" y1="100" x2="{W-40}" y2="100" stroke="{T["line"]}"/>',
         f'<path class="lc" d="{d}" fill="none" stroke="{T["acc"]}" stroke-width="2"/>',
         f'<text class="mono msg" x="{W-40}" y="88" text-anchor="end" font-size="13" fill="{T["ink2"]}">loss converged. thanks for scrolling <tspan fill="{T["acc"]}">♥</tspan></text>',
         f'<text class="mono" x="{W/2}" y="134" text-anchor="middle" font-size="11.5" fill="{T["ink3"]}">© 2026 Rohith Singh · Hyderabad · hand-made SVG, generated with Python</text>']
    svg = svg_open(W, H, css) + "".join(o) + "</svg>"
    write("footer", T, svg)


# ================================================================== MAIN
if __name__ == "__main__":
    for T in (LIGHT, DARK):
        banner(T)
        for h in HEADERS:
            header(T, h[0], h[1], h[2], h[3], h[4], h[5] if len(h) > 5 else "")
        about(T)
        for p in PROJECTS:
            project_card(T, *p)
        cognify(T)
        network(T)
        path(T)
        for i, e in enumerate(ENDPOINTS):
            endpoint(T, i, *e)
        footer(T)
    sizes = sorted((os.path.getsize(os.path.join(OUT, f)), f) for f in os.listdir(OUT))
    print(f"{len(sizes)} files · largest: " + ", ".join(f"{f} {s//1024}KB" for s, f in sizes[-3:]))
