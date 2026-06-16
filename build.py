#!/usr/bin/env python3
"""
build.py  —  Generates the Decline & Fall HTML reading edition.
Run from:  C:\\Users\\executor\\Documents\\decline-and-fall\\
Outputs:   index.html, style.css, chapters/chapter-NN.html (×71)
"""

import re
import shutil
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).parent
SRC  = ROOT / "source"
OUT  = ROOT / "chapters"
OUT.mkdir(exist_ok=True)

# ── Roman numerals ────────────────────────────────────────────────────────────

_ROMAN = [
    'I','II','III','IV','V','VI','VII','VIII','IX','X',
    'XI','XII','XIII','XIV','XV','XVI','XVII','XVIII','XIX','XX',
    'XXI','XXII','XXIII','XXIV','XXV','XXVI','XXVII','XXVIII','XXIX','XXX',
    'XXXI','XXXII','XXXIII','XXXIV','XXXV','XXXVI','XXXVII','XXXVIII','XXXIX','XL',
    'XLI','XLII','XLIII','XLIV','XLV','XLVI','XLVII','XLVIII','XLIX','L',
    'LI','LII','LIII','LIV','LV','LVI','LVII','LVIII','LIX','LX',
    'LXI','LXII','LXIII','LXIV','LXV','LXVI','LXVII','LXVIII','LXIX','LXX','LXXI',
]

def roman(n):
    return _ROMAN[n - 1] if 1 <= n <= len(_ROMAN) else str(n)

# ── Parsing ───────────────────────────────────────────────────────────────────

def load(vol_n):
    return (SRC / f"vol-{vol_n}.htm").read_text(encoding="utf-8", errors="replace")

def iter_chapter_divs(html):
    """Yield (anchor_id, inner_html) for every <div class="chapter"> block."""
    pieces = re.split(r'<div\s+class=["\']chapter["\']>', html, flags=re.I)
    for piece in pieces[1:]:
        end = re.search(r'<!--\s*end chapter\s*-->', piece, re.I)
        content = piece[: end.start()].strip() if end else piece.strip()
        m = re.search(r'(?:name|id)="([^"]+)"', content)
        anchor = m.group(1) if m else ""
        yield anchor, content

def parse_anchor(anchor):
    """'chap17.3' → (17, 3);  front matter → (0, anchor_str)"""
    m = re.match(r"chap(\d+)\.(\d+)$", anchor)
    if m:
        return int(m.group(1)), int(m.group(2))
    return 0, anchor

def extract_title(content):
    m = re.search(r"<h2[^>]*>(.*?)</h2>", content, re.DOTALL | re.I)
    if not m:
        return ""
    raw = m.group(1)
    raw = re.sub(r"<a[^>]*/?>.*?</a>|<a[^>]*></a>|<a[^>]*>", "", raw, flags=re.DOTALL)
    raw = re.sub(r"<[^>]+>", "", raw)
    raw = (raw.replace("&mdash;", "—").replace("&ndash;", "–")
               .replace("&amp;", "&").replace("&nbsp;", " "))
    raw = re.sub(r"\s+", " ", raw).strip()
    # Strip trailing Part suffix (e.g. "—Part I." or ".—Part II.")
    raw = re.sub(r"[.——]+\s*Part\s+[IVXLC]+\.?\s*$", "", raw, flags=re.I).strip()
    return raw

def strip_title_h2(content):
    """Remove the opening <h2>…</h2> (we render our own header)."""
    return re.sub(r"<h2[^>]*>.*?</h2>\s*", "", content, count=1, flags=re.DOTALL | re.I).strip()

# ── Collect all chapters ──────────────────────────────────────────────────────

# chapters[n] = { title, vol, parts: [html …] }
chapters = defaultdict(lambda: {"title": "", "vol": 0, "parts": []})

for vol_n in range(1, 7):
    print(f"  parsing vol-{vol_n} …", end=" ", flush=True)
    html = load(vol_n)
    count = 0
    for anchor, content in iter_chapter_divs(html):
        chap_n, _ = parse_anchor(anchor)
        if chap_n == 0:
            continue  # skip front matter (Intro, Prefaces)
        if not chapters[chap_n]["title"]:
            chapters[chap_n]["title"] = extract_title(content)
            chapters[chap_n]["vol"] = vol_n
        chapters[chap_n]["parts"].append(strip_title_h2(content))
        count += 1
    print(f"{count} parts")

chap_nums = sorted(chapters.keys())
print(f"\nFound {len(chap_nums)} chapters ({chap_nums[0]}–{chap_nums[-1]})\n")

# ── Shared CSS ────────────────────────────────────────────────────────────────

STYLE_CSS = """\
/* Decline & Fall — reading stylesheet */
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

:root {
  --parchment: #f5f0e5;
  --ink:       #2a1e10;
  --faded:     #6b5c44;
  --rule:      #c8b898;
  --link:      #6b3a1a;
  --hover:     #9e4e20;
}

html { font-size: 18px; }

body {
  background: var(--parchment);
  color: var(--ink);
  font-family: Georgia, "Times New Roman", serif;
  line-height: 1.75;
  max-width: 720px;
  margin: 0 auto;
  padding: 2rem 1.5rem 4rem;
}

/* ── Chapter header ── */
.chap-header {
  text-align: center;
  margin-bottom: 2.5rem;
  padding-bottom: 1.5rem;
  border-bottom: 1px solid var(--rule);
}
.chap-vol {
  font-size: .8rem;
  letter-spacing: .15em;
  text-transform: uppercase;
  color: var(--faded);
  margin-bottom: .5rem;
}
.chap-num {
  font-size: 1rem;
  letter-spacing: .1em;
  text-transform: uppercase;
  color: var(--faded);
  margin-bottom: .75rem;
}
.chap-title {
  font-size: 1.25rem;
  font-weight: normal;
  font-style: italic;
  color: var(--ink);
  line-height: 1.4;
}

/* ── Navigation ── */
.chap-nav {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: .8rem;
  letter-spacing: .05em;
  color: var(--faded);
  margin: 2rem 0;
  padding: .75rem 0;
  border-top: 1px solid var(--rule);
  border-bottom: 1px solid var(--rule);
}
.chap-nav a { color: var(--link); text-decoration: none; }
.chap-nav a:hover { color: var(--hover); text-decoration: underline; }
.chap-nav .home { text-align: center; }

/* ── Body text ── */
p {
  text-indent: 1.5em;
  margin: 0;
}
p + p { margin-top: .1em; }

/* Block poetry / letters from source */
p.poem, p.letter {
  text-indent: 0;
  margin-left: 2rem;
  margin-right: 2rem;
  margin-top: .75em;
  margin-bottom: .75em;
  font-size: .95rem;
}

/* ── Footnotes ── */
p.foot {
  text-indent: 0;
  margin: .5em 0 .5em 2rem;
  font-size: .82rem;
  color: var(--faded);
  padding-left: 1rem;
  border-left: 2px solid var(--rule);
  line-height: 1.5;
}

/* Inline footnote reference number */
a[href^="#linknote"] {
  font-size: .7rem;
  vertical-align: super;
  color: var(--faded);
  text-decoration: none;
}
a[href^="#linknoteref"] { color: var(--faded); }

/* ── Misc ── */
hr { border: none; border-top: 1px solid var(--rule); margin: 2rem auto; width: 40%; }
h3, h4 { font-weight: normal; font-style: italic; text-align: center;
         color: var(--faded); margin: 1.5rem 0 .5rem; font-size: 1rem; }
"""

(ROOT / "style.css").write_text(STYLE_CSS, encoding="utf-8")
print("  wrote style.css")

# ── Chapter page template ─────────────────────────────────────────────────────

def chapter_html(n, ch, prev_n, next_n):
    title  = ch["title"] or f"Chapter {roman(n)}"
    vol_n  = ch["vol"]
    body   = "\n\n".join(ch["parts"])

    prev_link = (f'<a href="chapter-{prev_n:02d}.html">← Chapter {roman(prev_n)}</a>'
                 if prev_n else '<span></span>')
    next_link = (f'<a href="chapter-{next_n:02d}.html">Chapter {roman(next_n)} →</a>'
                 if next_n else '<span></span>')

    nav = f"""<nav class="chap-nav">
  {prev_link}
  <span class="home"><a href="../index.html">Contents</a></span>
  {next_link}
</nav>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Chapter {roman(n)} — Decline &amp; Fall</title>
<link rel="stylesheet" href="../style.css">
</head>
<body>

{nav}

<header class="chap-header">
  <div class="chap-vol">Volume {vol_n}</div>
  <div class="chap-num">Chapter {roman(n)}</div>
  <h1 class="chap-title">{title}</h1>
</header>

{body}

{nav}

</body>
</html>
"""

# Write chapter files
for i, n in enumerate(chap_nums):
    ch     = chapters[n]
    prev_n = chap_nums[i - 1] if i > 0 else None
    next_n = chap_nums[i + 1] if i < len(chap_nums) - 1 else None
    path   = OUT / f"chapter-{n:02d}.html"
    path.write_text(chapter_html(n, ch, prev_n, next_n), encoding="utf-8")

print(f"  wrote {len(chap_nums)} chapter files")

# ── Index page ────────────────────────────────────────────────────────────────

# Which chapters belong to each volume
vol_chapters = defaultdict(list)
for n in chap_nums:
    vol_chapters[chapters[n]["vol"]].append(n)

VOL_LABELS = {1:"I", 2:"II", 3:"III", 4:"IV", 5:"V", 6:"VI"}

def column_svg(vol_n):
    """
    Generate a detailed illustrated Doric column SVG for each volume.
    ViewBox: 0 0 100 340
    Column anatomy (top→bottom):
      Abacus   y=5–18   (top slab, full width 4–96)
      Echinus  y=18–43  (trapezoidal taper to shaft width)
      Annulets y=43–49  (three thin rings)
      Shaft    y=49–284 (x=17–83 at top tapering to x=14–86 at bottom)
      Torus    y=284–306 (widens back out)
      Plinth   y=306–328 (base slab, full width)
    Progressive damage via clipPath; rubble for vols 5–6.
    """
    g   = f"g{vol_n}"    # main gradient (light centre)
    gd  = f"gd{vol_n}"  # dark gradient (for taper/base zones)

    # Gold palette — richer toward early volumes, more muted toward late
    palettes = {
        1: ("#3a2808", "#b89030", "#e8cc60", "#2a1c04"),
        2: ("#3a2808", "#b08828", "#dcc058", "#2a1c04"),
        3: ("#382608", "#9a7820", "#caa840", "#241804"),
        4: ("#302008", "#886818", "#b89030", "#201404"),
        5: ("#281a04", "#705810", "#9a7820", "#180e00"),
        6: ("#201404", "#584410", "#7a6018", "#100800"),
    }
    lo, mid, hi, sk = palettes[vol_n]

    defs_extra = ""   # clipPath injected per-volume below

    # ── Shaft fluting: 8 groove lines ──────────────────────────────────────
    # Shaft x: 17–83 at y=49, 14–86 at y=284
    _top_xs = [24.3, 31.6, 38.9, 46.2, 53.5, 60.8, 68.1, 75.4]
    _bot_xs = [22.0, 30.0, 38.0, 46.0, 54.0, 62.0, 70.0, 78.0]

    def fluting(y0=49, y1=284):
        fh = 284 - 49
        lines = []
        for xt, xb in zip(_top_xs, _bot_xs):
            t0 = max(0, (y0 - 49) / fh)
            t1 = min(1, (y1 - 49) / fh)
            x0 = xt + (xb - xt) * t0
            x1 = xt + (xb - xt) * t1
            lines.append(f'<line x1="{x0:.1f}" y1="{y0}" x2="{x1:.1f}" y2="{y1}"/>')
        return (f'<g stroke="{sk}" stroke-width="1.1" opacity="0.7">'
                + "".join(lines) + "</g>")

    # ── Fixed column anatomy blocks ─────────────────────────────────────────
    def abacus():
        return (f'<rect x="4" y="5" width="92" height="13" fill="url(#{g})"/>'
                f'<line x1="4" y1="5" x2="96" y2="5" stroke="{sk}" stroke-width="0.9"/>'
                f'<line x1="4" y1="18" x2="96" y2="18" stroke="{sk}" stroke-width="0.9"/>')

    def echinus():
        return (f'<path d="M 4 18 L 17 43 L 83 43 L 96 18 Z" fill="url(#{gd})"/>'
                f'<path d="M 4 18 L 17 43 L 83 43 L 96 18 Z"'
                f' fill="none" stroke="{sk}" stroke-width="0.9"/>')

    def annulets():
        return (f'<line x1="17" y1="43" x2="83" y2="43" stroke="{sk}" stroke-width="1.5"/>'
                f'<line x1="17" y1="46" x2="83" y2="46" stroke="{sk}" stroke-width="1.0"/>'
                f'<line x1="17" y1="49" x2="83" y2="49" stroke="{sk}" stroke-width="0.7"/>')

    def shaft(y0=49, y1=284):
        fh = 284 - 49
        t0, t1 = (y0 - 49) / fh, (y1 - 49) / fh
        xl0, xr0 = 17 - 3*t0, 83 + 3*t0
        xl1, xr1 = 17 - 3*t1, 83 + 3*t1
        return (f'<path d="M {xl0:.1f} {y0} L {xl1:.1f} {y1} L {xr1:.1f} {y1} L {xr0:.1f} {y0} Z"'
                f' fill="url(#{g})"/>'
                f'<line x1="{xl0:.1f}" y1="{y0}" x2="{xl1:.1f}" y2="{y1}"'
                f' stroke="{hi}" stroke-width="0.6" opacity="0.35"/>')

    def torus():
        return (f'<path d="M 14 284 L 4 306 L 96 306 L 86 284 Z" fill="url(#{gd})"/>'
                f'<line x1="14" y1="284" x2="86" y2="284" stroke="{sk}" stroke-width="1.2"/>'
                f'<line x1="4"  y1="306" x2="96" y2="306" stroke="{sk}" stroke-width="1.2"/>'
                f'<path d="M 14 284 L 4 306 L 96 306 L 86 284 Z"'
                f' fill="none" stroke="{sk}" stroke-width="0.9"/>')

    def plinth():
        return (f'<rect x="4" y="306" width="92" height="22" fill="url(#{g})"/>'
                f'<line x1="4" y1="306" x2="96" y2="306" stroke="{sk}" stroke-width="0.8"/>'
                f'<line x1="4" y1="328" x2="96" y2="328" stroke="{sk}" stroke-width="0.8"/>'
                f'<rect x="4" y="306" width="92" height="22" fill="none" stroke="{sk}" stroke-width="0.9"/>')

    def full_outline():
        return (f'<path d="M 4 5 L 96 5 L 96 18 L 83 43 L 83 49 L 86 284 L 96 306 L 96 328'
                f' L 4 328 L 4 306 L 14 284 L 17 49 L 17 43 L 4 18 Z"'
                f' fill="none" stroke="{sk}" stroke-width="1.4"/>')

    def rubble_small():
        c = f"url(#{gd})"
        return (f'<g opacity="0.8">'
                f'<rect x="4"  y="330" width="14" height="5" rx="1" fill="{c}" transform="rotate(-10,11,332)"/>'
                f'<rect x="20" y="333" width="10" height="4" rx="1" fill="{c}" transform="rotate(6,25,335)"/>'
                f'<rect x="73" y="331" width="15" height="5" rx="1" fill="{c}" transform="rotate(-4,80,333)"/>'
                f'<rect x="86" y="334" width="7"  height="3" rx="1" fill="{c}" transform="rotate(10,89,335)"/>'
                f'<rect x="44" y="335" width="8"  height="3" rx="1" fill="{c}" transform="rotate(-2,48,336)"/>'
                f'</g>')

    def rubble_large():
        c = f"url(#{gd})"
        return (f'<g opacity="0.85">'
                f'<rect x="0"  y="325" width="18" height="7" rx="1" fill="{c}" transform="rotate(-14,9,328)"/>'
                f'<rect x="20" y="330" width="13" height="5" rx="1" fill="{c}" transform="rotate(7,26,332)"/>'
                f'<rect x="36" y="333" width="9"  height="4" rx="1" fill="{c}" transform="rotate(-4,40,335)"/>'
                f'<rect x="56" y="326" width="20" height="6" rx="1" fill="{c}" transform="rotate(9,66,329)"/>'
                f'<rect x="79" y="332" width="12" height="4" rx="1" fill="{c}" transform="rotate(-7,85,334)"/>'
                f'<rect x="8"  y="335" width="6"  height="3" rx="1" fill="{c}"/>'
                f'<rect x="66" y="336" width="5"  height="3" rx="1" fill="{c}" transform="rotate(14,68,337)"/>'
                f'<rect x="44" y="337" width="7"  height="3" rx="1" fill="{c}" transform="rotate(-6,47,338)"/>'
                f'</g>')

    # ── Per-volume assembly ─────────────────────────────────────────────────
    if vol_n == 1:
        # Perfect, intact column
        body = (abacus() + echinus() + annulets() +
                shaft() + fluting() + torus() + plinth() + full_outline())
        extra = ""

    elif vol_n == 2:
        # Small chip from top-right corner of abacus/echinus
        defs_extra = f'<clipPath id="c2"><polygon points="4,5 70,5 80,14 90,20 96,26 96,328 4,328"/></clipPath>'
        body = (f'<g clip-path="url(#c2)">'
                + abacus() + echinus() + annulets()
                + shaft() + fluting() + torus() + plinth() + full_outline()
                + '</g>')
        extra = ""

    elif vol_n == 3:
        # Upper-right of capital damaged (chunk out of echinus), crack on shaft
        defs_extra = (f'<clipPath id="c3">'
                      f'<polygon points="4,5 54,5 60,12 67,18 70,26 74,34 78,40 83,43 83,49 '
                      f'86,284 96,306 96,328 4,328 4,306 14,284 17,49 17,43 4,18"/>'
                      f'</clipPath>')
        body = (f'<g clip-path="url(#c3)">'
                + abacus() + echinus() + annulets()
                + shaft() + fluting() + torus() + plinth() + full_outline()
                + '</g>')
        extra = (f'<path d="M 63 54 L 67 98 L 62 152 L 65 202 L 63 248"'
                 f' stroke="{sk}" stroke-width="1.5" fill="none" opacity="0.75"/>')

    elif vol_n == 4:
        # Capital completely gone; shaft broken at ~y=58 with jagged top
        defs_extra = (f'<clipPath id="c4">'
                      f'<polygon points="0,340 0,60 20,52 30,62 42,50 53,60 63,48 73,58 80,51 96,57 96,340"/>'
                      f'</clipPath>')
        body = (f'<g clip-path="url(#c4)">'
                + shaft() + fluting() + torus() + plinth()
                + '</g>')
        # Shaft side outlines (visible portion only)
        extra = (f'<path d="M 17 58 L 14 284 L 86 284 L 83 58"'
                 f' fill="none" stroke="{sk}" stroke-width="1.2" clip-path="url(#c4)"/>'
                 f'<path d="M 33 68 L 36 118 L 31 172"'
                 f' stroke="{sk}" stroke-width="1.3" fill="none" opacity="0.65"/>'
                 f'<path d="M 63 58 L 66 110 L 62 162 L 65 210"'
                 f' stroke="{sk}" stroke-width="1.0" fill="none" opacity="0.55"/>')

    elif vol_n == 5:
        # Only lower ~55% of shaft survives; jagged break at ~y=152
        defs_extra = (f'<clipPath id="c5">'
                      f'<polygon points="0,340 0,158 18,148 28,158 40,144 54,156 66,142 78,153 86,145 96,152 96,340"/>'
                      f'</clipPath>')
        body = (f'<g clip-path="url(#c5)">'
                + shaft() + fluting() + torus() + plinth()
                + '</g>')
        extra = (f'<path d="M 15.5 155 L 14 284 M 84.5 155 L 86 284"'
                 f' fill="none" stroke="{sk}" stroke-width="1.2" clip-path="url(#c5)"/>'
                 + rubble_small())

    elif vol_n == 6:
        # Only base + a tiny shaft stub; column essentially rubble
        defs_extra = (f'<clipPath id="c6">'
                      f'<polygon points="0,340 0,268 18,258 28,267 40,254 53,264 66,250 76,261 84,253 96,260 96,340"/>'
                      f'</clipPath>')
        body = (f'<g clip-path="url(#c6)">'
                + shaft(y0=250, y1=284) + fluting(y0=250, y1=284) + torus() + plinth()
                + '</g>')
        extra = (f'<path d="M 15.5 264 L 14 284 M 84.5 264 L 86 284"'
                 f' fill="none" stroke="{sk}" stroke-width="1.2" clip-path="url(#c6)"/>'
                 + rubble_large())

    return f"""<svg class="spine-svg" viewBox="0 0 100 340" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
  <defs>
    <linearGradient id="{g}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%"   stop-color="{lo}"/>
      <stop offset="18%"  stop-color="{mid}"/>
      <stop offset="50%"  stop-color="{hi}"/>
      <stop offset="82%"  stop-color="{mid}"/>
      <stop offset="100%" stop-color="{lo}"/>
    </linearGradient>
    <linearGradient id="{gd}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%"   stop-color="{lo}"/>
      <stop offset="35%"  stop-color="{mid}"/>
      <stop offset="65%"  stop-color="{mid}"/>
      <stop offset="100%" stop-color="{lo}"/>
    </linearGradient>
    {defs_extra}
  </defs>
  {body}
  {extra}
</svg>"""

def vol_toc_block(vol_n):
    nums = vol_chapters[vol_n]
    items = []
    for n in nums:
        t = chapters[n]["title"] or f"Chapter {roman(n)}"
        items.append(
            f'<li><a href="chapters/chapter-{n:02d}.html">'
            f'<span class="toc-num">Chapter {roman(n)}</span>'
            f'<span class="toc-title">{t}</span>'
            f'</a></li>'
        )
    return "\n".join(items)


# Build the 6 shelf spines HTML
shelf_items = []
for vol_n in range(1, 7):
    nums    = vol_chapters[vol_n]
    ch_range = f"Ch. {roman(nums[0])}–{roman(nums[-1])}" if len(nums) > 1 else f"Ch. {roman(nums[0])}"
    svg     = column_svg(vol_n)
    shelf_items.append(f"""<a class="spine" href="#vol{vol_n}" aria-label="Volume {vol_n}">
  {svg}
  <span class="spine-vol">Vol. {VOL_LABELS[vol_n]}</span>
  <span class="spine-range">{ch_range}</span>
</a>""")

shelf_html = "\n".join(shelf_items)

# Build the full TOC
toc_sections = []
for vol_n in range(1, 7):
    toc_sections.append(f"""<section class="vol-section" id="vol{vol_n}">
  <h2 class="vol-heading">Volume {roman(vol_n)}</h2>
  <ol class="toc-list">
{vol_toc_block(vol_n)}
  </ol>
</section>""")

toc_html = "\n".join(toc_sections)

INDEX_CSS = """
/* Index-specific styles */
body {
  max-width: 860px;
  background: #1a1208;
  color: #e8dcc8;
  font-family: Georgia, serif;
  margin: 0 auto;
  padding: 0;
}

/* ── Masthead ── */
.masthead {
  text-align: center;
  padding: 4rem 2rem 2rem;
  background: linear-gradient(to bottom, #0e0a04, #1a1208);
}
.masthead h1 {
  font-size: clamp(1.4rem, 4vw, 2.4rem);
  font-weight: normal;
  letter-spacing: .06em;
  color: #e8dcc8;
  line-height: 1.3;
  margin-bottom: .5rem;
}
.masthead .author {
  font-size: .95rem;
  letter-spacing: .2em;
  text-transform: uppercase;
  color: #a09070;
  margin-bottom: .25rem;
}
.masthead .dates {
  font-size: .8rem;
  color: #6a5a40;
  letter-spacing: .1em;
}

/* ── Shelf ── */
.shelf-wrap {
  padding: 2rem 1rem 0;
  background: linear-gradient(to bottom, #1a1208, #0e0c08);
}
.shelf {
  display: flex;
  align-items: flex-end;
  justify-content: center;
  gap: clamp(4px, 1.5vw, 16px);
  padding: 0 1rem;
}
.shelf::after {
  content: '';
  display: block;
  position: absolute;
  left: 0; right: 0;
  height: 18px;
  background: linear-gradient(to bottom, #3a2810, #251808);
  border-top: 2px solid #4a3018;
  box-shadow: 0 4px 16px rgba(0,0,0,.6);
  pointer-events: none;
}
.shelf-wrap { position: relative; padding-bottom: 18px; }

.spine {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-decoration: none;
  flex: 0 0 auto;
  width: clamp(60px, 10vw, 105px);
  transition: transform .2s ease, filter .2s ease;
}
.spine:hover { transform: translateY(-6px); filter: brightness(1.12); }

.spine-svg {
  width: 100%;
  height: auto;
  display: block;
  filter: drop-shadow(2px 4px 8px rgba(0,0,0,.5));
}
.spine-vol {
  font-size: clamp(.55rem, 1.2vw, .75rem);
  letter-spacing: .15em;
  text-transform: uppercase;
  color: #a09070;
  margin-top: .3rem;
  text-align: center;
}
.spine-range {
  font-size: clamp(.45rem, .9vw, .6rem);
  color: #6a5a40;
  margin-top: .1rem;
  text-align: center;
}

/* ── TOC ── */
.toc-wrap {
  padding: 3rem 2rem 4rem;
  background: #f5f0e5;
  color: #2a1e10;
}
.toc-intro {
  text-align: center;
  max-width: 520px;
  margin: 0 auto 2.5rem;
  font-style: italic;
  font-size: .9rem;
  color: #6b5c44;
  line-height: 1.7;
}
.vol-heading {
  font-size: .75rem;
  letter-spacing: .2em;
  text-transform: uppercase;
  color: #a09070;
  margin: 2rem 0 .75rem;
  padding-bottom: .4rem;
  border-bottom: 1px solid #c8b898;
}
.vol-section:first-child .vol-heading { margin-top: 0; }
.toc-list {
  list-style: none;
  margin: 0;
  padding: 0;
}
.toc-list li a {
  display: flex;
  gap: .75rem;
  align-items: baseline;
  padding: .35rem 0;
  text-decoration: none;
  color: #2a1e10;
  border-bottom: 1px solid #e8dcc8;
  font-size: .9rem;
  transition: color .15s;
}
.toc-list li a:hover { color: #6b3a1a; }
.toc-num {
  flex: 0 0 auto;
  font-size: .75rem;
  letter-spacing: .08em;
  color: #a09070;
  min-width: 6em;
}
.toc-title { color: inherit; }
"""

INDEX_HTML = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>The Decline and Fall of the Roman Empire — Edward Gibbon</title>
<style>
{INDEX_CSS}
</style>
</head>
<body>

<div class="masthead">
  <p class="author">Edward Gibbon</p>
  <h1>The History of the Decline<br>and Fall of the Roman Empire</h1>
  <p class="dates">1776 – 1789</p>
</div>

<div class="shelf-wrap">
  <div class="shelf">
{shelf_html}
  </div>
</div>

<div class="toc-wrap">
  <p class="toc-intro">
    Six volumes tracing the Roman Empire from its zenith under the Antonines
    to the fall of Constantinople in 1453.
  </p>
{toc_html}
</div>

</body>
</html>
"""

(ROOT / "index.html").write_text(INDEX_HTML, encoding="utf-8")
print("  wrote index.html")
print("\nDone.")
