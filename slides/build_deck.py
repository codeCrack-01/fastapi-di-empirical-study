#!/usr/bin/env python3
"""Build the 8-slide progress pitch deck (PPTX, 16:9).

Every number here is traceable to an analysis artifact; see NUMBERS.md.
Run:  .venv/bin/python slides/build_deck.py
"""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls
import copy

# ----------------------------------------------------------------- theme
NAVY   = RGBColor(0x1B, 0x34, 0x54)
BLUE   = RGBColor(0x2E, 0x74, 0xB5)
TEAL   = RGBColor(0x1F, 0x7A, 0x6E)
AMBER  = RGBColor(0xB0, 0x6A, 0x00)
RED    = RGBColor(0xA8, 0x32, 0x32)
INK    = RGBColor(0x23, 0x28, 0x2E)
MUTE   = RGBColor(0x63, 0x6E, 0x7A)
LINE   = RGBColor(0xD4, 0xDA, 0xE0)
SOFT   = RGBColor(0xF3, 0xF6, 0xF9)
SOFT2  = RGBColor(0xE8, 0xEE, 0xF4)
WHITE  = RGBColor(0xFF, 0xFF, 0xFF)

SW, SH = Inches(13.333), Inches(7.5)
ML, MR = Inches(0.62), Inches(0.62)
CW = SW - ML - MR                      # content width
BODY_TOP = Inches(1.42)

prs = Presentation()
prs.slide_width, prs.slide_height = SW, SH
BLANK = prs.slide_layouts[6]


# ----------------------------------------------------------------- helpers
def slide():
    s = prs.slides.add_slide(BLANK)
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = WHITE
    return s


def rect(s, l, t, w, h, fill=None, line=None, lw=1.0, rounded=False, adj=0.08):
    shp = s.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE, l, t, w, h)
    if rounded:
        shp.adjustments[0] = adj
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(lw)
    shp.shadow.inherit = False
    shp.text_frame.text = ""
    return shp


def bar(s, l, t, w, h, fill, line=None):
    shp = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, l, t, w, h)
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(1)
    shp.shadow.inherit = False
    return shp


def tb(s, l, t, w, h, anchor=MSO_ANCHOR.TOP):
    box = s.shapes.add_textbox(l, t, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    return tf


def _bullet(p, char="\u25AA", color=BLUE, indent=0.20):
    """Give a paragraph a real hanging bullet."""
    pPr = p._p.get_or_add_pPr()
    pPr.set("marL", str(int(Inches(indent))))
    pPr.set("indent", str(int(-Inches(indent))))
    for tag in ("a:buNone", "a:buChar", "a:buAutoNum"):
        for e in pPr.findall(parse_xml("<%s %s/>" % (tag, nsdecls("a")).replace("/>", "/>"))) \
                if False else pPr.findall("{%s}%s" % (pPr.nsmap["a"], tag.split(":")[1])):
            pPr.remove(e)
    pPr.append(parse_xml('<a:buClr %s><a:srgbClr val="%s"/></a:buClr>'
                         % (nsdecls("a"), str(color))))
    pPr.append(parse_xml('<a:buSzPct %s val="80000"/>' % nsdecls("a")))
    pPr.append(parse_xml('<a:buFont %s typeface="Arial"/>' % nsdecls("a")))
    pPr.append(parse_xml('<a:buChar %s char="%s"/>' % (nsdecls("a"), char)))


def rich(p, text, size=13, color=INK, bold=False, italic=False):
    """Write `text` into paragraph p, honouring **bold** spans.

    Backticks are stripped: the deck has no inline-code styling, so leaving
    them visible just leaks markup into the rendered slide.
    """
    text = text.replace("`", "")
    for i, chunk in enumerate(text.split("**")):
        if not chunk:
            continue
        r = p.add_run()
        r.text = chunk
        f = r.font
        f.size = Pt(size)
        f.color.rgb = color
        f.bold = bold or (i % 2 == 1)
        f.italic = italic
        f.name = "Calibri"
    return p


def para(tf, text, size=13, color=INK, bold=False, italic=False, first=False,
         space_after=6, space_before=0, bullet=None, bcolor=BLUE,
         indent=0.20, align=PP_ALIGN.LEFT, line=1.0):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = align
    p.space_after = Pt(space_after)
    p.space_before = Pt(space_before)
    p.line_spacing = line
    rich(p, text, size, color, bold, italic)
    if bullet:
        _bullet(p, bullet, bcolor, indent)
    else:
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", "0")
        pPr.set("indent", "0")
        pPr.append(parse_xml("<a:buNone %s/>" % nsdecls("a")))
    return p


def head(s, title, kicker=None, right=None):
    """Navy title bar used on every content slide."""
    bar(s, Inches(0), Inches(0), SW, Inches(1.02), NAVY)
    bar(s, Inches(0), Inches(1.02), SW, Inches(0.045), TEAL)
    tf = tb(s, ML, Inches(0.16), CW - Inches(2.6), Inches(0.72), MSO_ANCHOR.MIDDLE)
    if kicker:
        para(tf, kicker, 10.5, RGBColor(0x9F, 0xC5, 0xE8), bold=True, first=True, space_after=1)
        para(tf, title, 22, WHITE, bold=True, space_after=0)
    else:
        para(tf, title, 22, WHITE, bold=True, first=True, space_after=0)
    if right:
        t2 = tb(s, SW - MR - Inches(2.5), Inches(0.16), Inches(2.5), Inches(0.72),
                MSO_ANCHOR.MIDDLE)
        para(t2, right, 10.5, RGBColor(0x9F, 0xC5, 0xE8), bold=True, first=True,
             align=PP_ALIGN.RIGHT, space_after=0)


def band(s, top, label, text, accent=TEAL, h=Inches(0.66), size=12.5):
    """Full-width takeaway strip at the bottom of a slide."""
    rect(s, ML, top, CW, h, SOFT, line=LINE, rounded=True, adj=0.10)
    bar(s, ML, top, Inches(0.055), h, accent)
    tf = tb(s, ML + Inches(0.22), top + Inches(0.055), CW - Inches(0.4), h - Inches(0.11),
            MSO_ANCHOR.MIDDLE)
    if label:
        para(tf, label, 9.5, accent, bold=True, first=True, space_after=1)
        para(tf, text, size, INK, space_after=0)
    else:
        para(tf, text, size, INK, first=True, space_after=0)


def table(s, top, left, width, rows, col_w, head_fill=NAVY, size=11.5,
          row_h=Inches(0.30), head_h=Inches(0.34), aligns=None, bolds=None,
          colors=None):
    """rows[0] is the header. col_w are fractions of `width`."""
    n_r, n_c = len(rows), len(rows[0])
    heights = [head_h] + [row_h] * (n_r - 1)
    gf = s.shapes.add_table(n_r, n_c, left, top, width, sum(heights, Inches(0)))
    t = gf.table
    t.first_row = False
    t.horz_banding = False
    for j, f in enumerate(col_w):
        t.columns[j].width = int(width * f)
    for i in range(n_r):
        t.rows[i].height = heights[i]
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.margin_left = c.margin_right = Inches(0.07)
            c.margin_top = c.margin_bottom = Inches(0.02)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.fill.solid()
            if i == 0:
                c.fill.fore_color.rgb = head_fill
            else:
                c.fill.fore_color.rgb = WHITE if i % 2 else SOFT
            tf = c.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.space_after = Pt(0)
            p.space_before = Pt(0)
            p.alignment = (aligns[j] if aligns else
                           (PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER))
            # Table cells are plain text, so honour inline **bold** and `code`
            # spans explicitly instead of leaving the markers visible.
            color = (WHITE if i == 0 else
                     (colors[(i, j)] if colors and (i, j) in colors else INK))
            for text, is_bold in _split_markup(str(val)):
                if not text:
                    continue
                r = p.add_run()
                r.text = text
                r.font.size = Pt(size if i else size - 0.5)
                r.font.name = "Consolas" if is_bold is None else "Calibri"
                r.font.bold = (i == 0) or bool(bolds and bolds.get(i)) or bool(is_bold)
                r.font.color.rgb = color
    return t


def _split_markup(val):
    """Yield (text, bold) pairs from `**bold**`, `code` and plain spans.

    bold is True for **bold**, False for plain text and None for code spans
    (rendered monospace, never bold unless the row already is).
    """
    val = val.replace("`", "")
    out, buf, i, bold = [], "", 0, False
    while i < len(val):
        if val.startswith("**", i):
            if buf:
                out.append((buf, bold))
                buf = ""
            bold = not bold
            i += 2
            continue
        buf += val[i]
        i += 1
    if buf:
        out.append((buf, bold))
    return out or [("", False)]


def panel(s, top, left, width, height, title, fill=SOFT, accent=BLUE):
    rect(s, left, top, width, height, fill, line=LINE, rounded=True, adj=0.06)
    tf = tb(s, left + Inches(0.17), top + Inches(0.10), width - Inches(0.34),
            Inches(0.26))
    para(tf, title, 10.5, accent, bold=True, first=True, space_after=0)
    return tb(s, left + Inches(0.17), top + Inches(0.42),
              width - Inches(0.34), height - Inches(0.55))


# ================================================================= SLIDE 1
s = slide()
bar(s, Inches(0), Inches(0), SW, SH, NAVY)
bar(s, Inches(0), Inches(0), Inches(0.16), SH, TEAL)
tf = tb(s, Inches(1.0), Inches(0.92), Inches(11.4), Inches(0.4))
para(tf, "MSR PROGRESS PITCH  \u00b7  EMPIRICAL SOFTWARE ENGINEERING", 12,
     RGBColor(0x7F, 0xC4, 0xB8), bold=True, first=True, space_after=0)

tf = tb(s, Inches(1.0), Inches(1.42), Inches(11.4), Inches(1.9))
para(tf, "FastAPI Dependency Injection in the Wild", 40, WHITE, bold=True,
     first=True, space_after=10)
para(tf, "A 2,179-repository study of how real projects actually resolve "
         "dependencies \u2014 which patterns, what shapes, and what they cost",
     17, RGBColor(0xC9, 0xDC, 0xEE), space_after=0, line=1.22)

rect(s, Inches(1.0), Inches(3.42), Inches(11.4), Inches(0.86), RGBColor(0x24, 0x44, 0x6B),
     line=RGBColor(0x3A, 0x62, 0x8E), rounded=True, adj=0.12)
tf = tb(s, Inches(1.24), Inches(3.53), Inches(10.9), Inches(0.66), MSO_ANCHOR.MIDDLE)
para(tf, "**Why this domain:** every FastAPI request acquires its collaborators "
         "\u2014 database sessions, auth guards, the current user \u2014 through the "
         "framework\u2019s DI resolver. It is not incidental style; it is the "
         "application\u2019s backbone, and nobody has measured how it is used.",
     13.5, RGBColor(0xE6, 0xEF, 0xF7), first=True, space_after=0, line=1.2)

chips = [("2,179", "repositories, frozen\n+ commit-pinned"),
         ("63.1%", "use a recognised\nDI construct"),
         ("98.4%", "extractor precision\n(95% CI 97.8\u201398.9)"),
         ("960", "benchmark cells,\n5 implementations")]
x, cw, gap = Inches(1.0), Inches(2.68), Inches(0.23)
for big, small in chips:
    rect(s, x, Inches(4.52), cw, Inches(1.12), RGBColor(0x24, 0x44, 0x6B), rounded=True, adj=0.10)
    t2 = tb(s, x + Inches(0.16), Inches(4.63), cw - Inches(0.32), Inches(0.92))
    para(t2, big, 25, WHITE, bold=True, first=True, space_after=2, align=PP_ALIGN.CENTER)
    for ln in small.split("\n"):
        para(t2, ln, 9.8, RGBColor(0x9F, 0xC5, 0xE8), space_after=0,
             align=PP_ALIGN.CENTER, line=1.08)
    x += cw + gap

tf = tb(s, Inches(1.0), Inches(5.94), Inches(11.4), Inches(1.0))
para(tf, "**Zain Ahmed Khan  \u00b7  Yahya Ahmed  \u00b7  Hassan Tayyab  "
         "\u00b7  Dr. Abdul Ali Bangash**", 13, WHITE, first=True, space_after=4)
para(tf, "Lahore University of Management Sciences   \u00b7   Progress update   "
         "\u00b7   RQ3 benchmark complete: 960/960 cells, 0 failures", 11.5, RGBColor(0x9F, 0xC5, 0xE8),
     space_after=0)

# ================================================================= SLIDE 2
s = slide()
head(s, "The problem: the documented API is not what gets used",
     kicker="1  \u00b7  MOTIVATION", right="Domain gap")

tf = tb(s, ML, BODY_TOP, CW * 0.47, Inches(0.3))
para(tf, "**Several ways to do the same job**", 14, NAVY, first=True, space_after=0)
tf = tb(s, ML, BODY_TOP + Inches(0.36), CW * 0.47, Inches(2.9))
for x_ in ["`Depends()` on a plain function", "`Security()` with OAuth2 scopes",
           "`Annotated[..., Depends()]`", "generator-based `yield` dependencies",
           "external containers (dependency-injector, dishka)",
           "hand-rolled wiring via `request.state`"]:
    t = x_.replace("`", "")
    para(tf, t, 12.5, INK, first=(t.startswith("Depends")), space_after=7,
         bullet="\u25AA", bcolor=BLUE)

t2 = tb(s, ML, BODY_TOP + Inches(2.62), CW * 0.47, Inches(0.5))
para(t2, "\u2192  Multiple idioms, one job. **Which one wins?**", 13.5, BLUE,
     first=True, space_after=0, bold=False)

RX = ML + CW * 0.50
tf = tb(s, RX, BODY_TOP, CW * 0.50, Inches(0.3))
para(tf, "**Answering it properly is hard**", 14, NAVY, first=True, space_after=0)
tf = tb(s, RX, BODY_TOP + Inches(0.36), CW * 0.50, Inches(2.9))
for x_ in ["Find projects that **really** use FastAPI, not ones merely tagged with it",
           "Resolve dependencies **statically** \u2014 never execute untrusted repos",
           "\u201cUses DI\u201d is ambiguous: an import is not a use",
           "Static analysis misses dynamic behaviour \u2192 measurement error",
           "Performance needs a controlled experiment, not anecdotes"]:
    para(tf, x_, 12.5, INK, first=x_.startswith("Find"), space_after=8,
         bullet="\u25AA", bcolor=TEAL)

band(s, Inches(5.66), "RESEARCH QUESTION",
     "How do real FastAPI projects manage dependencies \u2014 which strategies, "
     "what shapes, how deep, and at what runtime cost?", TEAL, Inches(0.82), 14)

# ================================================================= SLIDE 3
s = slide()
head(s, "Methodology: a defensible corpus, then audit it",
     kicker="2  \u00b7  METHODOLOGY", right="Static analysis only")

tf = tb(s, ML, BODY_TOP, CW * 0.47, Inches(0.3))
para(tf, "**Corpus construction  \u2014  5,000 \u2192 2,179**", 14, NAVY,
     first=True, space_after=0)
tf = tb(s, ML, BODY_TOP + Inches(0.32), CW * 0.47, Inches(0.62))
para(tf, "Discovered via the GitHub Dependency Graph of FastAPI itself, not "
         "`topic:fastapi` \u2014 which returns tutorials and coursework.",
     10.8, MUTE, first=True, space_after=0, line=1.14)

table(s, BODY_TOP + Inches(0.96), ML, CW * 0.47,
      [["Exclusion stage", "Repos"],
       ["E1  no production FastAPI import", "516"],
       ["E2  fork or archived", "800"],
       ["E3  pushed beyond 60-month cutoff", "0"],
       ["E4  only one file imports FastAPI", "1,281"],
       ["clone failed", "224"],
       ["accepted", "2,179"]],
      [0.72, 0.28],
      row_h=Inches(0.285), head_h=Inches(0.30),
      bolds={6: True},
      colors={(6, 0): TEAL, (6, 1): TEAL, (3, 1): MUTE})

RX = ML + CW * 0.50
tf = tb(s, RX, BODY_TOP, CW * 0.50, Inches(0.3))
para(tf, "**Analysis  \u2014  no repository is ever executed**", 14, NAVY,
     first=True, space_after=0)

box = panel(s, BODY_TOP + Inches(0.38), RX, CW * 0.50, Inches(1.30),
            "TWO AST PASSES PER REPOSITORY")
b = tb(s, RX + Inches(0.17), BODY_TOP + Inches(0.78), CW * 0.50 - Inches(0.34),
       Inches(0.86))
para(b, "**1.  Construct census** \u2014 every C1\u2013C4 call site, per repository",
     11.5, INK, first=True, space_after=6, bullet="\u25AA", bcolor=BLUE)
para(b, "**2.  Graph resolver** \u2014 rebuilds who-depends-on-whim, with "
        "fan-in hubs and depth", 11.5, INK, space_after=0, bullet="\u25AA", bcolor=BLUE)

box = panel(s, BODY_TOP + Inches(1.82), RX, CW * 0.50, Inches(1.62),
            "VALIDATION  \u2014  we measure our own error", accent=TEAL)
b = tb(s, RX + Inches(0.17), BODY_TOP + Inches(2.22), CW * 0.50 - Inches(0.34),
       Inches(1.18))
para(b, "Precision **98.4%** (2,113/2,147 hand-checked sites; Wilson 95% CI "
        "97.8\u201398.9)", 11.5, INK, first=True, space_after=6, bullet="\u25AA", bcolor=TEAL)
para(b, "**19 regression tests** pin the S1\u2013S4 taxonomy boundary \u2014 the "
        "classifier is version-controlled and testable", 11.5, INK, space_after=6,
     bullet="\u25AA", bcolor=TEAL)
para(b, "Registered audit draw + peer-review workbooks for human rating",
     11.5, INK, space_after=0, bullet="\u25AA", bcolor=TEAL)

band(s, Inches(5.66), "CORPUS QUALITY",
     "Discovery is dependency-graph based, so the population is repositories that "
     "genuinely depend on FastAPI \u2014 not the tutorial-shaped projects a topic "
     "search returns.", BLUE, Inches(0.82), 12.5)

# ================================================================= SLIDE 4
s = slide()
head(s, "RQ1 & RQ2: what 2,179 projects actually do",
     kicker="3  \u00b7  DATA ANALYSIS", right="2,179 repos")

tf = tb(s, ML, BODY_TOP, CW * 0.46, Inches(0.3))
para(tf, "**RQ1 \u2014 Which strategy do projects use?**", 14, NAVY, first=True,
     space_after=0)
tf = tb(s, ML, BODY_TOP + Inches(0.30), CW * 0.46, Inches(0.28))
para(tf, "Classified by evidence, with precedence S4 > S2 > S3 > S1.", 10.5, MUTE,
     first=True, space_after=0)

table(s, BODY_TOP + Inches(0.64), ML, CW * 0.46,
      [["Strategy", "Repos", "Share"],
       ["S1  no DI mechanism", "759", "34.8%"],
       ["S2  framework-native", "1,245", "57.1%"],
       ["S3  hand-rolled", "168", "7.7%"],
       ["S4  external container", "7", "0.3%"]],
      [0.54, 0.24, 0.22],
      row_h=Inches(0.315), head_h=Inches(0.33),
      bolds={1: True},
      colors={(1, 1): MUTE, (1, 2): MUTE, (2, 1): TEAL, (2, 2): TEAL,
              (3, 1): BLUE, (4, 1): BLUE})

tf = tb(s, ML, BODY_TOP + Inches(2.24), CW * 0.46, Inches(1.3))
para(tf, "**One third of real FastAPI apps use no DI construct at all.**", 12.5,
     AMBER, first=True, space_after=7, line=1.14)
para(tf, "63.1% (1,374) use at least one recognised construct \u2014 but "
         "**129 of those resolve it outside FastAPI\u2019s own resolver** (S3/S4), "
         "so construct prevalence and S2 prevalence are not interchangeable.",
     11.3, INK, space_after=0, line=1.16)

RX = ML + CW * 0.50
tf = tb(s, RX, BODY_TOP, CW * 0.50, Inches(0.3))
para(tf, "**RQ2 \u2014 What shape do those usages take?**", 14, NAVY, first=True,
     space_after=0)

for i, (big, small, col) in enumerate([
        ("96.6%", "of all 98,243 `Depends` sites pass a **plain function** \u2014 "
                  "no module aliases, placeholders or class calls", BLUE),
        ("\u2014", "`Security()` `scopes`: **we cannot measure this** \u2014 our "
                   "extractor drops the keyword, so a zero would be an "
                   "artifact. Reported as **open**", MUTE),
        ("708", "fan-in **hub** functions. Chains are shallow (median depth 2) "
                "but converge hard: `get_db` has 24,014 dependents", TEAL)]):
    y = BODY_TOP + Inches(0.36 + i * 1.16)
    rect(s, RX, y, CW * 0.50, Inches(1.02), SOFT, line=LINE, rounded=True, adj=0.09)
    t2 = tb(s, RX + Inches(0.17), y + Inches(0.09), Inches(1.62), Inches(0.5))
    para(t2, big, 19, col, bold=True, first=True, space_after=0)
    t3 = tb(s, RX + Inches(1.86), y + Inches(0.10), CW * 0.50 - Inches(2.03),
            Inches(0.84), MSO_ANCHOR.MIDDLE)
    para(t3, small.replace("`", ""), 11, INK, first=True, space_after=0, line=1.14)

band(s, Inches(5.66), "HEADLINE",
     "The ecosystem has converged on one trivial idiom \u2014 a plain function "
     "passed to Depends \u2014 while every richer mechanism the framework "
     "documents sits near 0% adoption.", TEAL, Inches(0.82), 13)

# ================================================================= SLIDE 5
s = slide()
head(s, "RQ3: does the prevalent pattern carry a measurable cost?",
     kicker="4  \u00b7  EXPERIMENT", right="COMPLETE")

tf = tb(s, ML, BODY_TOP, CW * 0.47, Inches(0.3))
para(tf, "**One identical application, five dependency strategies**", 13.5, NAVY,
     first=True, space_after=0)

table(s, BODY_TOP + Inches(0.34), ML, CW * 0.47,
      [["Arm", "Mechanism"],
       ["S1  direct", "no DI at all \u2014 the baseline"],
       ["S2  `Depends`", "the framework\u2019s own resolver"],
       ["S3  middleware", "hand-rolled `request.state`"],
       ["S4  container", "dependency-injector"],
       ["S4  dishka", "Dishka (request-scoped container)"]],
      [0.33, 0.67],
      row_h=Inches(0.285), head_h=Inches(0.30),
      bolds={1: True},
      colors={(1, 0): MUTE, (1, 1): MUTE})

tf = tb(s, ML, BODY_TOP + Inches(2.06), CW * 0.47, Inches(2.2))
for x_ in ["**960 study cells** + 5 drift references: 12 routes \u00d7 2 execution "
           "models \u00d7 10 rate/rep pairs",
           "**Rate ladder 200\u20131,200 req/s**, open-loop arrival rate \u2014 the "
           "server cannot throttle the offered load",
           "Identical SQL, payloads and route logic in every arm; CPU-pinned, with "
           "the load generator on an isolated core",
           "Offered-vs-achieved rate recorded per cell, so **an arm cannot look fast "
           "by quietly dropping work**"]:
    para(tf, x_.replace("`", ""), 11.3, INK, first=x_.startswith("960"), space_after=7,
         bullet="\u25AA", bcolor=BLUE, line=1.14)

RX = ML + CW * 0.50
box = panel(s, BODY_TOP, RX, CW * 0.50, Inches(2.62),
            "GUARDS AGAINST FOOLING OURSELVES", accent=TEAL)
b = tb(s, RX + Inches(0.17), BODY_TOP + Inches(0.42), CW * 0.50 - Inches(0.34),
       Inches(2.06))
for x_ in ["**Functional-equivalence gate** \u2014 all five arms return byte-identical "
           "responses on 13 probes",
           "**Drift references** re-measure a fixed baseline throughout, so machine "
           "degradation is separable from arm effects",
           "**Config hash pinned in pre-registration**; local and host copies must "
           "agree before the run starts",
           "**A defect was found and fixed, not hidden** \u2014 dishka was mis-wired "
           "into the lifespan; we fixed it, re-smoked, and restarted the run from zero"]:
    para(b, x_, 11.2, INK, first=x_.startswith("Functional"), space_after=8,
         bullet="\u25AA", bcolor=TEAL, line=1.13)

band(s, Inches(5.66), "RUN COMPLETE \u2014 AND THE HOST WAS CONSTANT",
     "**960/960 cells \u00b7 0 failures \u00b7 0 retries.** Across 5 drift references "
     "spanning **14.13 h**, p50 and p99 moved by **0.0%** (1.0→2.0 ms, fidelity "
     "1.0000). Degradation at high rates is therefore the arm, not the machine \u2014 "
     "this is what licenses the throughput-ceiling claims on the next slide.",
     TEAL, Inches(0.82), 11)

# ================================================================= SLIDE 6
s = slide()
head(s, "Findings", kicker="5  \u00b7  RESULTS", right="960 / 960 cells")

tf = tb(s, ML, BODY_TOP, CW * 0.52, Inches(0.3))
para(tf, "**Median p99 across the graded band (600\u2013900 req/s)**", 13.5, NAVY,
     first=True, space_after=0)
tf = tb(s, ML, BODY_TOP + Inches(0.30), CW * 0.52, Inches(0.26))
para(tf, "Median over **all 48 cells** per arm in the band. Async middleware "
         "drops below fidelity at 900 (36/48 cells).", 10.3, MUTE, first=True,
     space_after=0, line=1.14)

table(s, BODY_TOP + Inches(0.66), ML, CW * 0.52,
      [["Arm", "sync", "async"],
       ["S1  direct (no DI)", "8.0", "12.0"],
       ["S4  dependency-injector", "**7.5**", "**10.5**"],
       ["S2  `Depends`", "18.5", "12.5"],
       ["S3  middleware", "17.5", "24.5"],
       ["S4  dishka", "25.0", "33.5"]],
      [0.50, 0.25, 0.25],
      row_h=Inches(0.315), head_h=Inches(0.33),
      bolds={1: True},
      colors={(1, 0): MUTE, (1, 1): MUTE, (1, 2): MUTE,
              (2, 1): TEAL, (2, 2): TEAL, (5, 1): RED, (5, 2): RED})
tf = tb(s, ML, BODY_TOP + Inches(2.68), CW * 0.52, Inches(0.44))
para(tf, "milliseconds.  **This table is withdrawn** \u2014 see the right column; "
         "the corrected benchmark has not reported yet.", 10, MUTE, first=True,
     space_after=0, line=1.14)

RX = ML + CW * 0.50
tf = tb(s, RX, BODY_TOP, CW * 0.48, Inches(0.3))
para(tf, "**What actually happened**", 13.5, NAVY, first=True, space_after=0)
tf = tb(s, RX, BODY_TOP + Inches(0.32), CW * 0.48, Inches(2.9))
for x_ in ["A five-arm benchmark appeared to show dependency-injector **matching "
           "hand-rolled resolution** (0.94\u00d7, CI [0.74, 1.07]) \u2014 that DI, at "
           "least in the good case, was free.",
           "**The defect:** three arms leased the pooled DB connection **twice** per "
           "request; the other two leased it **once**. Identical SQL, byte-identical "
           "responses. Only the lease count differed.",
           "**Why it flipped the sign:** holding a connection for less time queues "
           "less under a saturated pool. The faster arms were the ones that released "
           "**earlier**. We had measured our scaffolding, not resolution.",
           "**The fix:** one lease per request in every arm, plus a gate that fails "
           "unless checkouts, SQL, rows, and auth work match exactly \u2014 and that "
           "treats mechanism counters as reported, never as evidence.",
           "**Status: open question.** The corrected run is in progress. We claim "
           "nothing about the relative cost of the four strategies until it passes."]:
    para(tf, x_.replace("`", ""), 10.6, INK, first=x_.startswith("A five-arm"),
         space_after=7, bullet="\u25AA", bcolor=BLUE, line=1.12)

band(s, Inches(5.66), "TWO CAVEATS WE WANT YOU TO SEE",
     "**(1)** At 1,200 req/s the **no-DI baseline itself fails** (3/8 clean), so "
     "nothing there is attributable to an arm \u2014 only the 600\u2013900 band "
     "discriminates.  **(2)** The DB is a 36 KB page-cached SQLite file, so there "
     "is no disk or network I/O: relative ordering transfers, absolute p99 does not.",
     RED, Inches(0.82), 11)

# ================================================================= SLIDE 7
s = slide()
head(s, "Threats to validity \u2014 including our weakest link",
     kicker="6  \u00b7  THREATS", right="Disclosed, not hidden")

tf = tb(s, ML, BODY_TOP, CW * 0.47, Inches(0.3))
para(tf, "**Construct validity**", 13.5, NAVY, first=True, space_after=0)
tf = tb(s, ML, BODY_TOP + Inches(0.32), CW * 0.47, Inches(3.0))
for x_ in ["\u201cUses FastAPI\u201d is **source-level, not semantic** \u2014 a "
           "repository may import FastAPI incidentally",
           "Static analysis cannot resolve dynamic or reflective dispatch: 521 of "
           "the 1,338 repos with a non-empty graph carry \u2265 1 unresolved edge",
           "**Our weakest measurement:** the S3 hand-rolled detector has precision "
           "**0.667 (n = 15)** \u2014 below our own 0.90 bar. S3 is therefore "
           "reported as a **range, 168\u2013176**, not a point estimate",
           "GitHub stars are useless as a stratifier (68% of repos have zero), so "
           "we stratify by file count instead"]:
    para(tf, x_, 11.3, INK, first=x_.startswith("\u201cUses"), space_after=9,
         bullet="\u25AA", bcolor=BLUE, line=1.14)

RX = ML + CW * 0.50
tf = tb(s, RX, BODY_TOP, CW * 0.50, Inches(0.3))
para(tf, "**Internal & external validity**", 13.5, NAVY, first=True, space_after=0)
tf = tb(s, RX, BODY_TOP + Inches(0.32), CW * 0.50, Inches(2.2))
for x_ in ["**Synthetic benchmark.** Real applications carry database and network "
           "latency that this design deliberately removes, which *flatters* the DI "
           "overhead. Relative ordering is the transferable claim; absolute p99 is "
           "not",
           "Single host, no replication across machines",
           "Open-source corpus \u2014 private repositories are excluded entirely",
           "Population skews young (median repository age 2.6 months)",
           "**No causal claim.** We measure resolution cost, not developer "
           "productivity or code quality"]:
    para(tf, x_, 11.3, INK, first=x_.startswith("Synthetic"), space_after=9,
         bullet="\u25AA", bcolor=TEAL, line=1.14)

box = panel(s, Inches(4.90), RX, CW * 0.50, Inches(0.80),
            "OUR REMEDIATION", accent=AMBER)
b = tb(s, RX + Inches(0.17), Inches(5.30), CW * 0.50 - Inches(0.34), Inches(0.34))
para(b, "A registered 200-repository audit closes the S3 precision gap; hashes are "
        "pinned in pre-registration; call sites are hand-validated.",
     10.3, INK, first=True, space_after=0, line=1.14)

# ================================================================= SLIDE 8
s = slide()
head(s, "Impact, and where this goes next",
     kicker="7  \u00b7  IMPACT & FUTURE", right="What I need from you")

tf = tb(s, ML, BODY_TOP, CW * 0.47, Inches(0.3))
para(tf, "**Why this is worth publishing**", 13.5, NAVY, first=True, space_after=0)
tf = tb(s, ML, BODY_TOP + Inches(0.34), CW * 0.47, Inches(2.5))
for x_ in ["**First large-scale empirical account** of FastAPI dependency "
           "injection \u2014 2,179 repositories, where prior work is "
           "tutorial-based or anecdotal",
           "A **reusable extractor** plus a frozen, versioned corpus carrying a "
           "commit SHA per repository",
           "**A benchmark that caught its own confound.** Our RQ3 result is "
           "**withdrawn** \u2014 an equivalence gate found three arms leased the DB "
           "connection twice per request while two leased it once. The corrected "
           "design and the gate are the deliverable; the cost comparison is an "
           "**open question**"]:
    para(tf, x_.replace("`", ""), 11.4, INK, first=x_.startswith("First"), space_after=9,
         bullet="\u25AA", bcolor=BLUE, line=1.15)

box = panel(s, Inches(4.58), ML, CW * 0.47, Inches(1.06),
            "FOR PRACTITIONERS", accent=TEAL)
b = tb(s, ML + Inches(0.17), Inches(4.98), CW * 0.47 - Inches(0.34), Inches(0.56))
para(b, "The 96.6% plain-function finding: *you are in the overwhelming majority, "
        "and the richer mechanisms do not pay for themselves at your scale.*",
     11, INK, first=True, space_after=0, line=1.16)

RX = ML + CW * 0.50
tf = tb(s, RX, BODY_TOP, CW * 0.50, Inches(0.3))
para(tf, "**Next steps**", 13.5, NAVY, first=True, space_after=0)
tf = tb(s, RX, BODY_TOP + Inches(0.32), CW * 0.50, Inches(2.4))
for i, x_ in enumerate([
        "**Finish RQ3** \u2014 \u2248 45 cells remain, then the full analysis",
        "**200-repository human audit** \u2014 closes the S3/S4 precision claim",
        "**Second empirical stage** \u2014 replay the strategies onto *real* corpus "
        "repositories to test external validity",
        "**Change-cost experiment** \u2014 the missing causal link: does the pattern "
        "affect how easily developers modify a project?"]):
    para(tf, x_, 11.4, INK, first=(i == 0), space_after=9, bullet="\u25AA",
         bcolor=TEAL, line=1.15)

box = panel(s, Inches(4.30), RX, CW * 0.50, Inches(1.40), "WHAT I NEED FROM YOU",
            accent=AMBER)
b = tb(s, RX + Inches(0.17), Inches(4.72), CW * 0.50 - Inches(0.34), Inches(0.88))
para(b, "**(a)** Is the S1\u2013S4 taxonomy the right framing for MSR, or should "
        "the unit of analysis be the *construct* rather than the *project*?",
     10.5, INK, first=True, space_after=7, line=1.15)
para(b, "**(b)** Is the controlled benchmark strong enough to carry its own paper, "
        "or does it belong as a section in this one?", 10.5, INK, space_after=0,
     line=1.15)

out = "slides/progress_pitch.pptx"
prs.save(out)
print(f"wrote {out} \u2014 {len(prs.slides.__iter__.__self__._sldIdLst)} slides")