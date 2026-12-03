#!/usr/bin/env python3
"""Generate docs/ast_parser_classification.docx from the Markdown source.

Markdown -> DOCX converter covering: ATX headings, paragraphs, fenced code
blocks, block quotes, dash/numbered lists (incl. nesting), GitHub pipe tables,
horizontal rules, and inline **bold** / `code` / _italic_ spans.
"""
import os
import re
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

SRC = "docs/ast_parser_classification.md"
OUT = "docs/ast_parser_classification.docx"

doc = Document()

st = doc.styles["Normal"]
st.font.name = "Calibri"
st.font.size = Pt(10.5)
st.paragraph_format.space_after = Pt(6)
st.paragraph_format.line_spacing = 1.12

for nm, sz, col in (("Heading 1", 16, 0x1F3864), ("Heading 2", 13, 0x2E5496),
                    ("Heading 3", 11.5, 0x2E5496), ("Heading 4", 10.5, 0x44546A)):
    s = doc.styles[nm]
    s.font.name = "Calibri"
    s.font.size = Pt(sz)
    s.font.bold = True
    s.font.color.rgb = RGBColor((col >> 16) & 255, (col >> 8) & 255, col & 255)


def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hexcolor)
    tcPr.append(shd)


def shade_par(par, hexcolor):
    pPr = par._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hexcolor)
    pPr.append(shd)


INLINE = re.compile(r"(\*\*.+?\*\*|`[^`]+`|_[^_]+_)")


def add_inline(par, text):
    for tok in INLINE.split(text):
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**"):
            r = par.add_run(tok[2:-2]); r.bold = True
        elif tok.startswith("`") and tok.endswith("`"):
            r = par.add_run(tok[1:-1]); r.font.name = "Consolas"; r.font.size = Pt(9.5)
        elif tok.startswith("_") and tok.endswith("_"):
            r = par.add_run(tok[1:-1]); r.italic = True
        else:
            par.add_run(tok)


def is_table_row(line):
    return line.strip().startswith("|") and line.strip().endswith("|")


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def add_table(rows):
    header = rows[0]
    body = rows[1:]
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Light Grid Accent 1"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, txt in enumerate(header):
        cell = t.rows[0].cells[j]
        cell.text = ""
        add_inline(cell.paragraphs[0], txt)
        for r in cell.paragraphs[0].runs:
            r.bold = True
        shade(cell, "D9E2F3")
    for row in body:
        cells = t.add_row().cells
        for j in range(len(header)):
            txt = row[j] if j < len(row) else ""
            cells[j].text = ""
            add_inline(cells[j].paragraphs[0], txt)
    doc.add_paragraph()


def add_code(lines):
    for k, ln in enumerate(lines):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.left_indent = Inches(0.15)
        shade_par(p, "F2F2F2")
        r = p.add_run(ln if ln else " ")
        r.font.name = "Consolas"
        r.font.size = Pt(9)
    doc.add_paragraph()


lines = open(SRC, encoding="utf-8").read().splitlines()

i = 0
while i < len(lines):
    line = lines[i]
    s = line.strip()

    if not s:
        i += 1
        continue

    if s in ("---", "***", "___"):
        i += 1
        continue

    # fenced code block
    if s.startswith("```"):
        i += 1
        buf = []
        while i < len(lines) and not lines[i].strip().startswith("```"):
            buf.append(lines[i])
            i += 1
        if i < len(lines):
            i += 1  # closing fence
        add_code(buf)
        continue

    m = re.match(r"^(#{1,4})\s+(.*)$", s)
    if m:
        lvl = len(m.group(1))
        doc.add_heading("", level=lvl).add_run(re.sub(r"[`*]", "", m.group(2)))
        i += 1
        continue

    if is_table_row(line):
        rows = []
        while i < len(lines) and is_table_row(lines[i]):
            rows.append(split_row(lines[i]))
            i += 1
        rows = [r for r in rows if not all(re.fullmatch(r":?-{2,}:?", c or "-") for c in r)]
        if rows:
            add_table(rows)
        continue

    if s.startswith(">"):
        buf = []
        while i < len(lines) and lines[i].strip().startswith(">"):
            buf.append(lines[i].strip().lstrip(">").strip())
            i += 1
        p = doc.add_paragraph(style="Intense Quote")
        add_inline(p, " ".join(buf))
        continue

    mb = re.match(r"^(\s*)[-*]\s+(.*)$", line)
    mn = re.match(r"^(\s*)\d+\.\s+(.*)$", line)
    mchk = re.match(r"^(\s*)[-*]\s+\[[ xX]\]\s+(.*)$", line)
    if mchk:
        p = doc.add_paragraph(style="List Bullet")
        add_inline(p, "\u2610 " + mchk.group(2))
        i += 1
        continue
    if mb:
        style = "List Bullet 2" if len(mb.group(1)) >= 2 else "List Bullet"
        p = doc.add_paragraph(style=style)
        add_inline(p, mb.group(2))
        i += 1
        continue
    if mn:
        style = "List Number 2" if len(mn.group(1)) >= 2 else "List Number"
        p = doc.add_paragraph(style=style)
        add_inline(p, mn.group(2))
        i += 1
        continue

    buf = [s]
    i += 1
    while i < len(lines):
        nxt = lines[i].strip()
        if (not nxt or nxt in ("---", "***", "___") or is_table_row(lines[i])
                or nxt.startswith("```")
                or re.match(r"^#{1,4}\s", nxt) or nxt.startswith(">")
                or re.match(r"^\s*[-*]\s", lines[i]) or re.match(r"^\s*\d+\.\s", lines[i])):
            break
        buf.append(nxt)
        i += 1
    p = doc.add_paragraph()
    add_inline(p, " ".join(buf))

os.makedirs(os.path.dirname(OUT), exist_ok=True)
doc.save(OUT)
print("wrote", OUT)

# quick verification
d = Document(OUT)
print("paragraphs:", len(d.paragraphs), "tables:", len(d.tables))
