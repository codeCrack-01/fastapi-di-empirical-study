"""analysis/build_reviewer_guide.py — build the Windows-friendly reviewer guide.

Emits peer_review_kit/REVIEWER_GUIDE.docx. The reviewer has no Markdown
viewer, so everything they need lives in this one file.

Usage:
    .venv/bin/python analysis/build_reviewer_guide.py
"""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor, Inches

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "peer_review_kit" / "REVIEWER_GUIDE.docx"

NAVY = RGBColor(0x1F, 0x38, 0x64)
GREY = RGBColor(0x55, 0x55, 0x55)

# The two raters, in workbook column order. Keep in step with
# analysis/build_review_workbooks.py.
RATER_A = "Zain Ahmed Khan"
RATER_B = "Yahya Ahmed"


def setup(doc: Document) -> None:
    st = doc.styles["Normal"]
    st.font.name = "Calibri"
    st.font.size = Pt(11)
    st.paragraph_format.space_after = Pt(6)
    for name, size in (("Heading 1", 18), ("Heading 2", 14), ("Heading 3", 12)):
        h = doc.styles[name]
        h.font.name = "Calibri"
        h.font.size = Pt(size)
        h.font.color.rgb = NAVY
        h.font.bold = True


def para(doc, text="", *, italic=False, bold=False, size=None, color=None, space_after=None):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.italic, r.bold = italic, bold
    if size:
        r.font.size = Pt(size)
    if color:
        r.font.color.rgb = color
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    return p


def bullets(doc, items, style="List Bullet"):
    for it in items:
        p = doc.add_paragraph(style=style)
        p.paragraph_format.space_after = Pt(3)
        if isinstance(it, tuple):
            r = p.add_run(it[0])
            r.bold = True
            p.add_run(it[1])
        else:
            p.add_run(it)


def table(doc, headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.LEFT
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(h)
        r.bold = True
        r.font.size = Pt(10)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run(str(v))
            r.font.size = Pt(10)
    if widths:
        for i, w in enumerate(widths):
            for row in t.rows:
                row.cells[i].width = Inches(w)
    return t


def build() -> Path:
    doc = Document()
    setup(doc)

    # ---------------------------------------------------------------- cover
    h = doc.add_heading("DI Review Guide", level=0)
    h.alignment = WD_ALIGN_PARAGRAPH.LEFT
    para(doc, "Reviewing a FastAPI dependency-injection corpus", italic=True, color=GREY, size=12)
    para(doc, "Three workbooks · 303 repositories · about 16 hours", color=GREY, size=10)

    doc.add_heading("What you are doing", level=1)
    para(
        doc,
        "A program analysed 2,179 FastAPI GitHub repositories with a static analyser "
        "and sorted each one into a category: does it use dependency injection (DI), "
        "and if so, what kind?",
    )
    para(
        doc,
        "That sorting decides what the research can claim. An earlier version of it was "
        "done by an AI model, and it turned out to be unreliable. We threw that out. The "
        "categories in your workbooks now come from the static analyser, and your job is "
        "to check it — by reading the actual code and deciding for yourself.",
    )
    para(
        doc,
        "You are not being asked to be fast, and you are not being asked to find DI. "
        "You are being asked to say what you see. An honest \"unclear\" is worth more "
        "than a confident guess, because a wrong answer here quietly corrupts a number "
        "in the final paper.",
    )

    doc.add_heading("Ground rules", level=2)
    bullets(doc, [
        ("Decide before you compare. ", "Read the repository and form your own answer "
         "before you look at what the analyser said. If you look first, you will tend to "
         "agree with it — and agreement we can already measure without you."),
        ("Fill in only your own column. ", "The workbooks have a column for you and a "
         "column for the other person. Fill yours. Do not look at theirs until both of "
         "you have finished every row."),
        ("\"unclear\" is a real answer. ", "Use it whenever you cannot tell. Do not guess "
         "to fill the cell, and do not default to \"no\" because you did not find anything."),
        ("Record the evidence. ", "If you mark a repository as having manual or external "
         "DI, write down the file and roughly where in it you saw the mechanism."),
        ("The machine's label is on an open sheet. ", "Each workbook has a sheet called "
         "\"machine\" holding the analyser's own per-row verdict and the signals it saw. "
         "It is visible, and you are meant to read it. The task is to audit that label: "
         "check it against the code, then confirm it or override it. Overriding is the "
         "expected outcome when the label is wrong, and these arms exist because it often "
         "is. Do not rubber-stamp a label you have not checked."),
        ("You cannot edit anything but your own columns. ", "The sheets are protected. If "
         "Excel will not let you type somewhere, that is working correctly. To add a note, "
         "put it in the NOTE column."),
    ])

    doc.add_page_break()

    # ------------------------------------------------------------ categories
    doc.add_heading("The four categories", level=1)
    para(
        doc,
        "Every repository gets one label. These are the definitions the whole project "
        "uses — there are no others.",
    )
    table(
        doc,
        ["Label", "Name", "What it means"],
        [
            ["S1", "Direct construction",
             "The code does not use DI at all. The handler opens the database connection "
             "itself, calls get_current_user() itself, and so on. No framework, no container."],
            ["S2", "Framework-native DI",
             "Uses FastAPI's own resolver: Depends(...), Security(...), or "
             "Annotated[..., Depends(...)]. This is the common case."],
            ["S3", "Manual Python DI",
             "Somebody rolled their own. A hand-written Depends equivalent, a service "
             "locator, or a context object assembled in app.state / request.state and "
             "passed to the handler explicitly."],
            ["S4", "External container",
             "Uses a third-party DI container such as dependency_injector, dishka, "
             "injector, or punq. The library must actually wire up dependencies on a "
             "request path. An import that is never used, or that only appears in "
             "tests or in unrelated code, is not S4 — say so in your note, because that "
             "is exactly the case a machine import-scan gets wrong."],
        ],
        widths=[0.6, 1.7, 4.2],
    )
    para(doc, "")
    para(
        doc,
        "S1 and S2 are mutually exclusive. S3 and S4 are not: a repository can use "
        "FastAPI's Depends and a container at the same time. When that happens, label it "
        "S4 and mention the S3 mechanism in the NOTE column.",
        italic=True,
    )
    para(
        doc,
        "The analyser can detect S1, S2, and S4 (that last one only by import name). "
        "It cannot detect S3 at all — there is no field for it, because hand-rolled DI "
        "has no fixed shape. That gap is exactly what Parts 1 and 2 below exist to measure.",
        italic=True,
    )

    doc.add_page_break()

    # ---------------------------------------------------------------- arm 1
    doc.add_heading("Part 1 — AUDIT_80.xlsx (80 repositories)", level=1)
    para(doc, "Two people, both doing all 80 rows. This is the most important workbook.", bold=True)
    para(
        doc,
        "These 80 were drawn at random from the 803 repositories the analyser called S1 — "
        "the ones it found no DI constructs in. Your job is to find out whether that was right.",
    )
    doc.add_heading("The question", level=3)
    p = doc.add_paragraph()
    r = p.add_run("Does this repository contain any dependency-injection mechanism of any kind?")
    r.bold = True
    r.font.size = Pt(12)
    para(
        doc,
        "Notice how broad that is. It is not \"does it use FastAPI Depends\" — a "
        "repository can score zero on that and still contain a DI container, a "
        "hand-rolled resolver, or a service locator. Those are the cases we are hunting "
        "for. If you find a real DI mechanism the analyser missed, that is exactly the "
        "kind of row that matters most.",
    )
    doc.add_heading("How to fill it in", level=3)
    bullets(doc, [
        (RATER_A, f" — Zain: fill this column. Yahya: leave it alone."),
        (RATER_B, f" — Yahya: fill this column. Zain: leave it alone."),
        ("yes ", "— some DI mechanism is present, even if the analyser found nothing."),
        ("no ", "— no DI mechanism is present."),
        ("unclear ", "— you cannot tell."),
        ("WHAT KIND ", "— a new column. If you answered yes, say what you found. A bare "
         "\"yes\" is useful but not actionable, and this arm exists to characterise what "
         "the analyser missed. Leave it blank where you answered no or unclear. The full "
         "list of options is below."),
        ("NOTE ", "— use it to record the file and line where you found a mechanism, or to "
         "explain an unclear."),
        ("The machine sheet ", "— open it. It carries the analyser's per-row label and the "
         "signals behind it, and both of you were shown the same one. Audit it; see the "
         "rules at the front."),
    ])
    doc.add_heading("The mechanism options", level=3)
    para(
        doc,
        "Part 1's WHAT KIND and Part 3's MECHANISM are the same instrument and offer "
        "the same list, because Part 1's answers are what get tallied. Pick the one "
        "that fits; if two apply, choose the more specific.",
    )
    table(
        doc,
        ["Option", "Means"],
        [
            ("external container",
             "A DI library: dependency_injector, dishka, injector, punq, lagom, svcs "
             "or similar. The import must be wired on a request path to count."),
            ("hand-rolled Depends",
             "A hand-written function that assembles and passes dependencies the way "
             "Depends does."),
            ("service locator",
             "A registry or container object that callers look dependencies up in."),
            ("request-scoped context",
             "Dependencies assembled per request in app.state or request.state and "
             "passed to the handler explicitly."),
            ("callable class",
             "A class that takes its dependencies in __init__ and is built per request."),
            ("DI framework",
             "A framework or library that provides injection but is not a container "
             "from the list above. Name it in the LIBRARY column."),
            ("Starlette/other framework",
             "Injection is real but comes from Starlette, or from a framework other "
             "than FastAPI. Say which."),
            ("not DI", "The signal was a false lead. This is a useful answer."),
            ("unclear", "You cannot tell from the code. A real answer, not a failure."),
        ],
    )
    doc.add_heading("The FINAL column fills itself in", level=3)
    para(
        doc,
        "Once both columns are filled, FINAL shows either the agreed answer or the word "
        "DISAGREE. You do not need to type in it, and you should not.",
    )
    doc.add_heading("Why this stops the project if it goes badly", level=3)
    para(
        doc,
        "Before any of this work began, we fixed in advance how many misses would force "
        "us to change course. The zero-DI group is the largest group in the corpus, so an "
        "error rate that looks small can move the headline number a long way.",
    )
    table(
        doc,
        ["Repositories with DI missed, out of 80", "Worst-case true rate", "What happens"],
        [
            ["0–1", "up to 6.7%", "Proceed. The bound is reportable as it stands."],
            ["2–3", "up to 10.5%", "Proceed, but the zero-DI share gets reported as a range."],
            ["4 or more", "12.2% or worse",
             "Stop. No headline number gets written until we extend the analyser."],
        ],
        widths=[2.2, 1.6, 2.8],
    )
    para(doc, "")
    para(
        doc,
        "These thresholds are printed in the workbook's own gate sheet and were committed "
        "to the repository before a single row was rated. They are not going to move once "
        "we see the answers.",
        italic=True,
    )
    doc.add_heading("How your two columns become one number", level=3)
    para(
        doc,
        "Somehow we have to turn two columns of yes / no / unclear into a single count, and "
        "the rule has to be written down before we see the answers rather than chosen "
        "afterwards to suit them. Three counts are computed from the finished sheet:",
    )
    table(
        doc,
        ["Count", "Definition", "Role"],
        [
            ["E1", "Both raters said yes.", "Reported. Never used to clear the gate."],
            ["E2", "At least one rater said yes.", "Reported. Never used to clear the gate."],
            ["E3", "Either rater said yes, or said unclear.",
             "This is the one the gate is judged on."],
        ],
        widths=[0.7, 3.0, 3.3],
    )
    para(doc, "")
    para(
        doc,
        "So: if E3 reaches 4 or more, the project stops. An \"unclear\" counts against us, "
        "and that is on purpose — it is a perfectly good answer from you, but it does not "
        "confirm the analyser's S1 either, and the arm only works if uncertainty is charged "
        "rather than quietly dropped. If it turns out the stop is driven by a pile of "
        "unclear rows, the answer is to go back and settle those rows, not to change the "
        "rule afterwards.",
        italic=True,
    )
    para(doc, "")
    para(
        doc,
        "One consequence worth knowing, so a partially filled sheet does not mislead you. "
        "E3 can only go up as rows are rated, so the script will not report a pass on an "
        "incomplete sheet — it says HOLD until every row carries an answer from both of "
        "you. A sheet that has already reached 4 still stops, because that count cannot "
        "fall. And please use the dropdown values exactly: \"y\", \"maybe\" or a note typed "
        "into the cell does not match any verdict, and the script holds the sheet rather "
        "than scoring it, because an unread cell is not evidence of a clean row.",
    )

    doc.add_page_break()

    # --------------------------------------------------------------- arm 2b
    doc.add_heading("Part 2 — S3S4_200.xlsx (200 repositories)", level=1)
    para(doc, "Two people, both doing all 200 rows.", bold=True)
    para(doc, f"Same split as Part 1: {RATER_A} and {RATER_B} each fill their own column.", italic=True)
    para(
        doc,
        "These 200 were drawn at random from the 1,376 repositories the analyser found "
        "FastAPI DI in. All of them already use Depends. The question is whether any of "
        "them do something else as well — a container, or hand-rolled wiring.",
    )
    bullets(doc, [
        ("S2 ", "— FastAPI DI and nothing else. Expect this to be the large majority."),
        ("S3 ", "— also has manual DI: a hand-rolled Depends equivalent, a service "
         "locator, or a request-scoped context object passed to handlers explicitly."),
        ("S4 ", "— also uses an external container library. The library has to actually "
         "wire dependencies on a request path; an import that sits unused, or that only "
         "turns up in tests, is not S4. Write that down in NOTE when you see it, because "
         "a plain import-scan cannot tell the difference and counts it wrong."),
        ("unclear ", "— you cannot tell from the code."),
    ])
    para(
        doc,
        "Same column rules as Part 1: fill only your own column, decide before comparing, "
        "and use the NOTE column to point at the code that settled it.",
    )
    para(
        doc,
        "Why 200 rows: for manual DI (S3) this is the part that produces an actual "
        "percentage with a confidence range attached, rather than a bare list of "
        "examples. If manual DI is genuinely 5% of these repositories, 200 rows pins it "
        "down to somewhere between 2.7% and 9.0%. That is the difference between a claim "
        "and a guess.",
        italic=True,
    )
    para(
        doc,
        "One honest caveat: for external containers (S4) this arm is not able to give a "
        "percentage at all. Only nine repositories in the entire 2,179-repository corpus "
        "import a DI container library, so we would expect well under one of them in a "
        "random 200. If you find a few, that is a real result, but it is a small "
        "absolute number in a known frame rather than a prevalence rate. Do not worry "
        "about finding S4 — an honest \"no\" on a repository you checked properly is the "
        "valuable answer here.",
        italic=True,
    )

    doc.add_page_break()

    # --------------------------------------------------------------- arm 2a
    doc.add_heading("Part 3 — S3S4_CANDIDATES.xlsx (23 repositories)", level=1)
    para(doc, "One person only. No second opinion needed here.", bold=True)
    para(doc, "Assigned to Zain Ahmed Khan.", italic=True)
    para(
        doc,
        "These 23 repositories raised some signal — an unusual import, a non-FastAPI "
        "Depends, a class used as a dependency. Work through them and describe what you "
        "actually find.",
    )
    para(
        doc,
        "Expect most of them to turn out to be nothing. These signals are cheap to fire "
        "and easy to trigger by accident — a library called \"injector\" that has nothing "
        "to do with dependency injection, a settings module, a test helper. Marking those "
        "\"not DI\" is a useful result, not a wasted row. Please do not stretch to find "
        "DI that is not there.",
    )
    para(
        doc,
        "This part has no agreement check on purpose: its job is to build the vocabulary "
        "and the worked examples that Parts 1 and 2 then apply consistently. It cannot "
        "tell you how common anything is — it has no denominator, and it is not a random "
        "sample. Part 2 is what gives a number.",
        italic=True,
    )

    doc.add_page_break()

    # -------------------------------------------------------------- closing
    doc.add_heading("What happens after", level=1)
    bullets(doc, [
        "We compare the two columns in each workbook and report how often the raters "
        "agreed with each other.",
        "We count the Arm 1 misses using E3, read the answer off the fixed gate table. "
        "Four or more means we stop and fix the analyser before writing anything.",
        "Part 2 bounds the manual DI rate, and gives an honest lower bound for external "
        "DI — for S4 specifically, a bound rather than a percentage, for the reason given "
        "in Part 2.",
        "Part 3 gives a worked definition of what manual DI actually looks like, plus a "
        "floor on how much of it exists.",
    ])
    para(
        doc,
        "The earlier AI-based analysis is not being used anywhere. Its numbers were "
        "withdrawn. This work replaces them.",
        italic=True,
    )

    doc.add_heading("One last thing", level=1)
    para(
        doc,
        "The analyser has a known blind spot, and it is a specific one: it only "
        "recognises DI that FastAPI itself provides. Manual DI has no fixed syntax, so "
        "the analyser cannot see it. That means the machine's answer is reliable about "
        "S1 and S2 and largely guessing about S3 and S4 — which is why Parts 2 and 3 "
        "exist, and why your judgement matters more here than a spot check would.",
    )
    para(
        doc,
        "If a row is ambiguous, or a repository has been deleted, or you cannot get the "
        "code to load — write that down and move on. A recorded \"unclear\" is a data "
        "point. A quiet blank is not.",
    )

    doc.add_page_break()

    # ------------------------------------------------------- v2 changelog
    doc.add_heading("If you started on kit v1 — what changed", level=1)
    para(
        doc,
        "These workbooks are kit v2, dated 2026-09-29. An independent review of v1 found "
        "a real defect, and the workbooks were rebuilt. The short version: your rows did "
        "not change. The same 80, 200 and 23 repositories are in there, because both "
        "registered random draws were reproduced exactly. Only the columns moved.",
        bold=True,
    )
    para(
        doc,
        "The defect was that the analyser recognised DI container libraries using two "
        "different lists of library names that had drifted apart, and one of them was "
        "missing dishka. A repository called Donatello, which wires up its dependencies "
        "with dishka and contains no FastAPI Depends calls at all, was therefore treated "
        "as a confirmed non-DI project and placed in Part 1 — the part whose entire job is "
        "to catch exactly that mistake. It happened not to be drawn, so no row in your "
        "workbook was wrong. But it is the same bug that would have produced a wrong "
        "answer, and it has been fixed.",
    )
    para(doc, "What is different on the page:", bold=True)
    bullets(doc, [
        "The machine sheet is now open rather than hidden, and both raters are shown the "
        "same label. Part of the v1 work was already collected that way, so the first rater "
        "is now shown the same thing. Otherwise agreement between the two of you would be "
        "measuring agreement about two different questions.",
        "The machine sheet keeps the v1 label text exactly as it was, in a column headed "
        "\"TRIAGE HINT (v1 text)\", and adds the corrected text beside it. Use the v1 "
        "column. The corrected columns are there so you can see what the fixed version "
        "would have said, and so the paper can report both.",
        "The S2 column is back in Part 2, reading S2 on all 200 rows as it did in v1. That "
        "is a false claim — the analyser cannot detect manual DI at all — and it is exactly "
        "what makes the arm worth doing. The corrected statement of what it did see sits "
        "in the column beside it.",
        "Part 1 has a new column, WHAT KIND, for when you answer yes. A bare yes does not "
        "tell us what we found.",
        "The sheets are genuinely protected now, so you can only type in your own columns, "
        "WHAT KIND, and NOTE. If Excel refuses somewhere, that is correct behaviour.",
        "The gate now says exactly how the two of you become one number, instead of only "
        "stating the threshold.",
    ])
    para(
        doc,
        "If you have already filled in a v1 file, keep it and hand it over as it is. The "
        "merge matches rows by repository name, so your answers come across intact, and "
        "each row is tagged with which version of the kit it was rated on so the record is "
        "honest about it. You do not need to start again.",
        bold=True,
    )
    para(
        doc,
        "Because the merge checks that both files really were shown the same label, the "
        "v1 hint text has been reproduced byte for byte rather than tidied up. If you "
        "notice the wording is wrong — in one of them the analyser prints the name of the "
        "construct where it meant to print which module that construct came from, and it "
        "counts contextvars as a DI signal — you are not being asked to work around it. "
        "The merge will refuse if the two labels ever drift apart.",
        bold=True,
    )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    return OUT


if __name__ == "__main__":
    p = build()
    print(f"Wrote {p.relative_to(ROOT)}  ({p.stat().st_size:,} bytes)")
