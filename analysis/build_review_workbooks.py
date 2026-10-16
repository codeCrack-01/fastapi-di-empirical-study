"""analysis/build_review_workbooks.py — build the Arm 1 / 2a / 2b review workbooks.

Reproduces the draws fixed in `docs/audit_preregistration.md` (branch
`prereg/census-validation`, commit 670af3b) as amended by Amendment 2
(2026-09-29). The frame and draw SHA-256 values are asserted on every run: if a
draw no longer matches the registered value, this script fails rather than
emitting a workbook for a different sample.

Amendment 2 changed the DI vocabulary from two drifted lists to one canonical
set (`analysis/di_vocab.py`). Consequences, all verified rather than assumed:

    Arm 1  zero-DI frame  803  7184095c4739c117   (was 804 / fb466c1883a28fb7)
    Arm 2a signal frame   23  e1f34ea893fb2cde   UNCHANGED — repairs drift
    Arm 2b has-DI frame 1376  30224b8acfb944a8   (was 1375 / fc7c5c6295899972)

One repository, `dzhalaevd/Donatello`, moves from Arm 1 to Arm 2b. It uses
`dishka.integrations.fastapi` and contains no FastAPI `Depends`, so the construct
scanner scored it zero-DI; because `dishka` was missing from the vocabulary that
decided frame membership, it sat in the false-negative audit frame as a presumed
negative. Arm 2a's registered hash is reproduced exactly by the canonical set,
which is the evidence that the union — not either drifted list — is the
vocabulary the pre-registration was written against.

Every emitted row carries a stable content key (`arm|repo|commit`) so ratings can
be merged by identity rather than by row position. Ratings collected under an
earlier kit version remain mergeable; `analysis/merge_ratings.py` records which
version each row came from.

Usage:
    .venv/bin/python analysis/build_review_workbooks.py
"""
from __future__ import annotations

import hashlib
import json
import random
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

sys.path.insert(0, str(Path(__file__).resolve().parent))
from di_vocab import EXTERNAL_DI_LIBS, INTERESTING_LIBS, top_level  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CENSUS = ROOT / "analysis" / "out" / "census_input"
REPORTS = ROOT / "corpus" / "reports"
OUT = ROOT / "peer_review_kit"

# Bumped whenever rater-visible content changes. Ratings record the version they
# were collected under; see Amendment 2 in docs/audit_preregistration.md.
KIT_VERSION = "v2"

SEED = 20260928
CORE_KEYS = ("depends_total", "security_total", "annotated_depends_total", "yield_dep_total")

# Password for worksheet protection. This is a tripwire against accidental
# edits, not a secret: the point is that a rater cannot silently overwrite the
# machine verdict or a peer's column by dragging over it.
SHEET_PASSWORD = "fastapi-audit-v2"

# Both raters work in audit mode: each is shown the extractor's per-row label
# and asked to confirm or override it. The second rater audited the v1 layout
# inline, before this was decided, so the machine sheet is visible in v2 and
# carries v1's label text verbatim (see `v1_triage_hint`). The point is matched
# conditions: kappa between two raters only measures inter-rater agreement if
# both were shown the same thing. Recorded in Amendment 2 section 10.8.
RATER_MODE = "audit"

# Arm 2a's `MECHANISM` and Arm 1's `WHAT KIND` are the same instrument, so they
# must offer the same answers. They did not: Arm 2a listed `callable class` and
# `DI framework` and omitted `Starlette/other framework`, while Arm 1 listed
# `Starlette/other framework` and omitted the other two. Arm 1's answers are the
# ones that get tallied into the mechanism breakdown, so a rater who hits a
# callable-class DI mechanism there had no option that recorded it and would have
# had to type free text, which then sorts as a one-off. The union is used for
# both. Keep this in step with the taxonomy table in the reviewer guide.
MECHANISM_OPTIONS = (
    "external container,hand-rolled Depends,service locator,request-scoped context,"
    "callable class,DI framework,Starlette/other framework,not DI,unclear"
)

# Vocabulary for the Arm 1 Q2 columns, which ask specifically about
# **FastAPI-native** DI rather than DI of any kind. The four answers mirror the
# corpus construct taxonomy so a Q2 "yes" is directly checkable against a
# report:
#   depends_default -> C1  `def f(x = Depends(g))`
#   security        -> C2  `def f(x = Security(s))`
#   annotated       -> C3  `def f(x: Annotated[T, Depends(g)])`
#   yield_generator -> C4  `def f(...): yield dep` consumed as a dependency
# "re_export_shim" is a distinct answer rather than a variant of `yes`, because
# it is the one mechanism the scanner provably cannot see: a project that
# re-exports FastAPI through its own module (e.g. `from pkg.fastapi_stub import
# Depends`) defeats the `imports_fastapi` gate. Analysis of the disputed
# population found exactly one such repository
# (Zombinator85/SentientOS), so raters must be able to name it, and it must be
# counted separately from the constructs a scanner would have found.
NATIVE_DI_OPTIONS = (
    "depends_default,security,annotated,yield_generator,re_export_shim,"
    "none,none_but_starlette,unclear"
)

# Kit v1's hint vocabulary, restored for label reproduction. Differs from
# `INTERESTING_LIBS` in exactly one name: `contextvars`, which v1 included and
# v2 dropped. Both sets are 30 external + context signals; this one also carries
# `contextvars`, so it is 35.
V1_INTERESTING = INTERESTING_LIBS | {"contextvars"}

# The two raters, by name. Column headers carry these names so nobody has to
# remember which abstract letter is theirs. Order is load-bearing: the first
# name is the first verdict column, the second is the second.
RATERS = ("Zain Ahmed Khan", "Yahya Ahmed")

# Arm 2a is single-rater by design (rubric development, no reliability check).
# Flip this to the other name to reassign it.
RATER_2A = RATERS[0]

# Canonical DI vocabulary now lives in analysis/di_vocab.py. Frame membership
# and candidate discovery both read the same set, so a repository cannot be an
# S4 candidate in one arm and a presumed negative in another.

EXPECTED = {
    "arm1": {"frame": (803, "7184095c4739c117"), "n": 80, "draw": "3763e311dad256e2"},
    "arm2a": {"frame": (23, "e1f34ea893fb2cde")},
    "arm2b": {"frame": (1376, "30224b8acfb944a8"), "n": 200, "draw": "d497401503766ea6"},
}

# Repos that moved between frames under Amendment 2, and the disposition of each.
# dzhalaevd/Donatello uses dishka and was a false member of the Arm 1 zero-DI frame.
# It is in NEITHER registered draw, so both draws survive intact and no rating
# work is invalidated. See the draw resolution below and Amendment 2.
FRAME_MOVERS: dict[str, dict] = {
    "dzhalaevd/Donatello": {
        "from": "arm1", "to": "arm2b",
        "in_old_arm1_draw": False, "in_old_arm2b_draw": False,
    },
}

HDR_FILL = PatternFill("solid", fgColor="1F3864")
HDR_FONT = Font(color="FFFFFF", bold=True, size=10)
TRIAGE_FILL = PatternFill("solid", fgColor="FFF2CC")
LOCKED_FILL = PatternFill("solid", fgColor="EDEDED")
BORDER = Border(*(Side(style="thin", color="BFBFBF"),) * 4)


def digest(names: list[str]) -> str:
    return hashlib.sha256("\n".join(sorted(names)).encode()).hexdigest()[:16]


def load_corpus() -> dict[str, dict]:
    """Return full_name -> record for every labelled census pack."""
    out: dict[str, dict] = {}
    for f in sorted(CENSUS.glob("census_*.json")):
        d = json.loads(f.read_text())
        fn = d.get("full_name")
        if fn:
            out[fn] = d
    return out


def report_for(fn: str) -> dict | None:
    p = REPORTS / (fn.replace("/", "__") + ".json")
    return json.loads(p.read_text()) if p.exists() else None


def imports_of(d: dict) -> set[str]:
    """Top-level import names, derived from the census payload.

    Frame membership is derived here rather than read from the stored
    `di_lib_hits` field. That field was written by a different, narrower
    vocabulary, and trusting it is what allowed a `dishka` user to be filed as
    a detected-zero-DI negative. `check_stored_lib_hits` reports the drift.
    """
    return {top_level(m) for m in (d.get("census_payload") or {}).get("import_table") or {}}


def check_stored_lib_hits(corpus: dict[str, dict]) -> list[tuple[str, list[str], list[str]]]:
    """Return (repo, stored, derived) wherever the census field disagrees."""
    drift = []
    for fn, d in corpus.items():
        stored = sorted(map(str, d.get("di_lib_hits") or []))
        derived = sorted(imports_of(d) & EXTERNAL_DI_LIBS)
        if stored != derived:
            drift.append((fn, stored, derived))
    return drift


def build_frames(corpus: dict[str, dict]) -> tuple[list[str], list[str], list[str]]:
    arm1: list[str] = []
    arm2b: list[str] = []
    arm2a: list[str] = []
    for fn, d in corpus.items():
        agg = d.get("aggregate") or {}
        core = sum(agg.get(k) or 0 for k in CORE_KEYS)
        rep = report_for(fn)
        files = (rep or {}).get("file_details") or []
        non_fastapi = any(e.get("non_fastapi_depends_sources") for e in files)
        callable_dep = any(e.get("callable_class_deps") for e in files)
        lib_hit = bool(imports_of(d) & EXTERNAL_DI_LIBS)
        if non_fastapi or callable_dep or lib_hit:
            arm2a.append(fn)
        if core == 0 and not lib_hit:
            arm1.append(fn)
        else:
            arm2b.append(fn)
    return arm1, arm2a, arm2b


def assert_preregistered(name: str, names: list[str], key: str) -> None:
    exp = EXPECTED[name][key]
    exp_n, exp_h = exp if isinstance(exp, tuple) else (None, exp)
    got_h = digest(names)
    bad = (exp_n is not None and len(names) != exp_n) or got_h != exp_h
    if bad:
        raise SystemExit(
            f"PRE-REGISTRATION MISMATCH for {name}/{key}\n"
            f"  expected {exp_n if exp_n is not None else '?'} repos, "
            f"sha256[:16] = {exp_h}\n"
            f"  got      {len(names)} repos, sha256[:16] = {got_h}\n"
            f"Refusing to build a workbook for a sample that is not the one "
            f"registered in docs/audit_preregistration.md."
        )
    print(f"  {name}/{key}: {len(names)} repos, sha256[:16]={got_h}  OK")


def repo_relative(path: str, fn: str) -> str:
    """Render an extractor path relative to the repository root.

    The extractor stores absolute paths on the machine that ran it. Emitting
    those into a workbook puts a home directory, a username, and an unrelated
    folder layout in front of a rater, who cannot use the path anyway. The clone
    root is always `study_repos/corpus/<owner>__<repo>`, so the part after that
    segment is the path a rater can actually navigate.
    """
    p = str(path or "")
    if not p.startswith("/"):
        return p
    marker = fn.replace("/", "__") + "/"
    idx = p.rfind(marker)
    if idx != -1:
        return p[idx + len(marker):]
    parts = p.split("/study_repos/corpus/")
    if len(parts) == 2:
        rest = parts[1]
        return rest.split("/", 1)[1] if "/" in rest else rest
    return p


def triage_hint(fn: str, d: dict, rep: dict | None) -> str:
    """Machine-observed signals for a repo. A pointer, never a verdict.

    Two corrections from the original version, both found by re-reading the
    source rather than the output:

    `non_fastapi_depends_sources` maps construct name -> resolved module. The
    original hint iterated the dict's *keys*, so it printed
    "non-FastAPI Depends from: Security" — the construct — when the resolved
    module (`app.auth`, `flask_security`, `bindings`) was sitting in the values
    unused. It now prints construct, resolved module, and the file.

    `contextvars` was in the vocabulary, which put it in 37 of 200 Arm 2b hints
    and 10 of 80 Arm 1 hints. It is asyncio plumbing with no bearing on whether
    a repo injects dependencies, and its presence only invited raters to call
    S3 on repos with no injection. It is gone from `INTERESTING_LIBS`.
    """
    files = (rep or {}).get("file_details") or []
    parts: list[str] = []

    nfs: list[tuple[str, str, str]] = []
    for e in files:
        srcs = e.get("non_fastapi_depends_sources") or {}
        if isinstance(srcs, dict):
            for construct, module in srcs.items():
                nfs.append((str(construct), str(module),
                            repo_relative(e.get("path"), fn)))
    if nfs:
        resolved = ", ".join(
            f"{c}<-{m} (in {p})" for c, m, p in sorted(nfs)[:4]
        )
        parts.append(f"non-FastAPI DI constructs: {resolved}")

    cd = [e for e in files if e.get("callable_class_deps")]
    if cd:
        where = ", ".join(sorted(repo_relative(e.get("path"), fn) for e in cd)[:3])
        parts.append(f"callable-class deps in {len(cd)} file(s): {where}")

    hits = sorted(imports_of(d) & INTERESTING_LIBS)
    container = [h for h in hits if h in EXTERNAL_DI_LIBS]
    context = [h for h in hits if h not in EXTERNAL_DI_LIBS]
    if container:
        parts.append("container imports: " + ", ".join(container[:6]))
    if context:
        parts.append("unrelated imports: " + ", ".join(context[:6]))

    return " | ".join(parts) if parts else "no signal the machine can see"


def v1_triage_hint(d: dict, rep: dict | None) -> str:
    """Reproduce kit v1's triage hint *verbatim*, including its two defects.

    The second rater audited the v1 layout, so his audit target was this text.
    For the two raters to have reviewed the same instrument, the label shown to
    the first rater has to be the same one — not a corrected version of it. A
    rater who confirmed `non-FastAPI Depends from: Security` was auditing a
    weaker claim than one shown `Security<-flask_security (in app.py)`, and the
    difference decides how many overrides a careful reviewer makes.

    Two v1 defects are preserved on purpose, and both are recorded as such:

      * it printed the *construct* name where it meant the resolved module, by
        iterating `non_fastapi_depends_sources` keys instead of values;
      * `contextvars` was in the vocabulary, so 37 of 200 Arm 2b hints and 10 of
        80 Arm 1 hints read "imports: contextvars, ...".

    Neither is corrected here. Correcting them mid-audit would change the label
    under one rater and not the other, which is the asymmetry the audit-mode
    design exists to remove. The corrected form is what v2 shows on the
    `MACHINE SIGNALS` column, kept alongside this one for the record.
    """
    files = (rep or {}).get("file_details") or []
    parts: list[str] = []

    nfs = [e for e in files if e.get("non_fastapi_depends_sources")]
    if nfs:
        # Keys, not values: this is the v1 bug, reproduced deliberately.
        mods = sorted({str(m).split(".")[0]
                       for e in nfs for m in e["non_fastapi_depends_sources"]})
        parts.append("non-FastAPI Depends from: " + ", ".join(mods[:5]))
    cd = [e for e in files if e.get("callable_class_deps")]
    if cd:
        parts.append(f"callable-class deps in {len(cd)} file(s)")
    mods = {top_level(m) for m in (d.get("census_payload") or {}).get("import_table") or {}}
    hits = sorted(mods & V1_INTERESTING)
    if hits:
        parts.append("imports: " + ", ".join(hits[:6]))
    if d.get("di_lib_hits"):
        parts.append("di_lib_hits: " + ", ".join(sorted(map(str, d["di_lib_hits"]))[:5]))
    return "; ".join(parts) if parts else "no DI signal detected"


def how_to_layout(ws, width_a: int, width_b: int, section_labels: tuple[str, ...]) -> None:
    """Format an `how_to` sheet, bolding section headers by content.

    The bold rows used to be hardcoded cell references (`inst["A16"]`). Adding
    four lines of audit-mode text to a sheet then shifted every section header
    down, and the bolding landed mid-paragraph while the real headers stayed
    plain -- a rater scanning for "ANSWERS" saw nothing marked. Matching on the
    label text makes the formatting survive edits to the prose above it.
    """
    ws.column_dimensions["A"].width = width_a
    ws.column_dimensions["B"].width = width_b
    ws["A1"].font = Font(bold=True, size=12)
    wanted = {s.strip() for s in section_labels}
    for r in range(1, ws.max_row + 1):
        cell = ws.cell(row=r, column=1)
        if cell.value and str(cell.value).strip() in wanted:
            cell.font = Font(bold=True)


def style_header(ws, ncols: int) -> None:
    for c in range(1, ncols + 1):
        cell = ws.cell(row=1, column=c)
        cell.fill, cell.font = HDR_FILL, HDR_FONT
        cell.alignment = Alignment(vertical="center", horizontal="center", wrap_text=True)
    ws.row_dimensions[1].height = 30
    ws.freeze_panes = "A2"


def add_dropdown(ws, col_letter: str, options: str, first: int, last: int) -> None:
    dv = DataValidation(
        type="list",
        formula1=f'"{options}"',
        allow_blank=True,
        showDropDown=False,
        error="Choose one of the listed values.",
        errorTitle="Invalid verdict",
    )
    ws.add_data_validation(dv)
    dv.add(f"{col_letter}{first}:{col_letter}{last}")


def row_key(arm: str, fn: str, sha: str) -> str:
    """Stable identity for a rating row, independent of row position.

    Amendment 2 re-draws Arm 1 and Arm 2b, so row numbers move. Merging by
    position would silently attach a rating to the wrong repository; every row
    therefore carries this key and the merge is keyed on it.
    """
    return f"{arm}|{fn}|{sha}"


def build_gate_sheet(wb: Workbook, arm: str, frame: tuple[int, str], n: int) -> None:
    """Arm 1's STOP decision, with the combination rule stated in advance.

    The previous kit declared a threshold but never said how two raters'
    verdicts combine into it, so a row answered no/unclear, or any DISAGREE,
    had no defined treatment and the reviewer had to invent one. Amendment 2
    fixes the estimator here, before the ratings exist, and
    `analysis/merge_ratings.py` computes it mechanically from these definitions.
    """
    gate = wb.create_sheet("gate")
    gate.append([f"ARM 1 GATE — estimator and threshold fixed before rating ({KIT_VERSION})"])
    gate["A1"].font = Font(bold=True, size=12)
    for row in [
        ("", ""),
        ("Frame", f"{frame[0]} detected-zero-DI repos (sha256[:16] {frame[1]})"),
        ("Draw", f"{n} rows, seed {SEED}"),
        ("Raters", "2, working independently"),
        ("Machine label", "every row in this arm is machine-labelled S1 (scanner found no DI)"),
        ("", ""),
        ("DEFINITION", "A MISS is a row where the machine called the repo S1 but a human "
                       "found a dependency-injection mechanism the scan did not see."),
        ("", ""),
        ("ESTIMATORS", "Three counts are computed from the same finished sheet, so the "
                       "choice of rule cannot be made after seeing the numbers."),
        ("", ""),
        ("E1 consensus_yes", "rows where BOTH raters answered 'yes'. The most permissive "
                             "count; reported for context, never used to clear the gate."),
        ("E2 union_yes", "rows where AT LEAST ONE rater answered 'yes'. Reported alongside "
                         "E1 and E3 for context; never used to clear the gate either."),
        ("E3 conservative", "rows where either rater answered 'yes' OR 'unclear'. The "
                            "worst case: 'unclear' is a permitted answer, but it also "
                            "fails to confirm the machine's S1, so it is charged as a "
                            "potential miss. THIS is the only count the gate is judged on."),
        ("", ""),
        ("GATE RULE", "STOP if E3 >= 4. Proceed otherwise. E1 and E2 are reported alongside "
                      "E3 and may not be substituted for it, in either direction."),
        ("", ""),
        ("misses k", "95% upper bound", "decision"),
        (0, 0.046, "proceed; bound reportable as-is"),
        (1, 0.067, "proceed; bound reportable as-is"),
        (2, 0.087, "proceed; report the zero-DI share as a RANGE"),
        (3, 0.105, "proceed; report the zero-DI share as a RANGE"),
        (4, 0.122, "STOP — do not write any headline number"),
        (">=4", ">=0.122", "STOP — extend the detector first"),
        ("", ""),
        ("Rationale", "The exposure is the zero-DI/non-zero-DI boundary, which is most of "
                      "the corpus, not the rare S3/S4 buckets. At a 12.2% false-negative "
                      "rate the zero-DI share moves by roughly 7 points."),
        ("", ""),
        ("Why E3", "'unclear' is a real answer and raters are told so, but charging it as a "
                   "pass would make the gate depend on how many raters felt uncertain "
                   "rather than on how often the detector was wrong. If a STOP turns out "
                   "to be driven almost entirely by 'unclear' rows, the remedy is to "
                   "resolve those rows, not to re-cut the estimator after the fact."),
    ]:
        gate.append(row)
    gate.column_dimensions["A"].width = 20
    gate.column_dimensions["B"].width = 74
    gate.column_dimensions["C"].width = 46
    # Bold the estimator rows and the STOP rows, located by content rather than by a
    # hardcoded index — the row numbers shift whenever a line of gate copy is edited,
    # and a hardcoded range silently bolds the wrong thing.
    bold_labels = ("E1 consensus_yes", "E2 union_yes", "E3 conservative", "GATE RULE")
    for r in range(1, gate.max_row + 1):
        a = gate.cell(row=r, column=1).value
        c = gate.cell(row=r, column=3).value
        if a in bold_labels:
            gate.cell(row=r, column=2).font = Font(bold=True)
        if a == "misses k":
            for col in (1, 2, 3):
                gate.cell(row=r, column=col).font = Font(bold=True)
        if c and str(c).startswith("STOP"):
            gate.cell(row=r, column=3).font = Font(bold=True)
    gate.protection.sheet = True
    gate.protection.password = SHEET_PASSWORD


def protect(ws, unlocked_cols: list[int], last_row: int) -> None:
    """Lock the sheet, leaving only the rater-editable columns writable.

    The previous kit set fills and a `LOCKED_FILL` colour but no actual
    protection, so every cell stayed editable — the lock was decorative. This
    sets real protection and unlocks exactly the columns a rater owns.
    """
    ws.protection.sheet = True
    ws.protection.password = SHEET_PASSWORD
    ws.protection.formatCells = False
    ws.protection.selectLockedCells = False
    ws.protection.selectUnlockedCells = True
    for r in range(1, last_row + 1):
        for c in unlocked_cols:
            cell = ws.cell(row=r, column=c)
            cell.protection = cell.protection.copy(locked=False)


def build_arm1(corpus: dict[str, dict], draw: list[str]) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "audit"
    cols = [
        ("#", 5), ("REPO", 30), ("LINK", 34),
        (RATERS[0], 17), (RATERS[1], 17), ("FINAL", 11),
        ("WHAT KIND (if yes)", 30),
        # Q2 columns. Kept SEPARATE from Q1 above and deliberately not
        # consolidated into FINAL, because the two questions have different
        # denominators, different meanings, and different failure modes.
        # Q1 is "any DI mechanism" and drives the pre-registered E3 gate.
        # Q2 is "FastAPI-NATIVE DI" and is a strict subset. A row can be Q1=yes /
        # Q2=no (a dishka container, say), which is a real and interesting case
        # for RQ2's strategy split, not a contradiction. Collapsing them would
        # destroy that distinction, and would also make the Q1 gate depend on how
        # a rater chose to answer a narrower question.
        (f"{RATERS[0]} native", 15), (f"{RATERS[1]} native", 15),
        ("FINAL native", 13),
        ("NATIVE CONSTRUCT(S) — put file:line in NOTE", 40),
        ("NOTE (include file:line for any native 'yes')", 34),
    ]
    ws.append([c[0] for c in cols])
    for i, (name, width) in enumerate(cols, start=1):
        ws.column_dimensions[get_column_letter(i)].width = width
    style_header(ws, len(cols))

    machine = wb.create_sheet("machine")
    machine.append(["#", "REPO", "COMMIT", "LINK", "AST_VERDICT", "KEY", "KIT VERSION",
                    "RATER MODE", "TRIAGE HINT (v1 text, not a verdict)",
                    "MACHINE SIGNALS (v2 text, not a verdict)"])

    for i, fn in enumerate(draw, start=1):
        d = corpus[fn]
        sha = (d.get("commit_sha") or "")[:8]
        link = f"https://github.com/{fn}/tree/{sha}" if sha else f"https://github.com/{fn}"
        key = row_key("arm1", fn, sha)
        rep = report_for(fn)
        machine.append([i, fn, sha, link, "S1", key, KIT_VERSION, RATER_MODE,
                        v1_triage_hint(d, rep), triage_hint(fn, d, rep)])
        ws.append([i, fn, link, "", "", "", "",
                   "", "", "", "", ""])
        r = ws.max_row
        ws.cell(row=r, column=1).alignment = Alignment(horizontal="center", vertical="center")
        ws.cell(row=r, column=3).hyperlink = link
        ws.cell(row=r, column=3).font = Font(color="0563C1", underline="single")
        for c in (7, 11, 12):
            ws.cell(row=r, column=c).alignment = Alignment(vertical="top", wrap_text=True)
        for c in range(1, len(cols) + 1):
            ws.cell(row=r, column=c).border = BORDER

    last = ws.max_row
    for r in range(2, last + 1):
        a, b = f"D{r}", f"E{r}"
        ws.cell(row=r, column=6).value = f'=IF(OR({a}="",{b}=""),"",IF({a}={b},{a},"DISAGREE"))'
        # Q2 native-DI consensus, computed independently of the Q1 columns.
        c, d = f"H{r}", f"I{r}"
        ws.cell(row=r, column=10).value = (
            f'=IF(OR({c}="",{d}=""),"",IF({c}={d},{c},"DISAGREE"))'
        )
    ws.cell(row=1, column=6).value = "FINAL (any DI)"

    add_dropdown(ws, "D", "yes,no,unclear", 2, last)
    add_dropdown(ws, "E", "yes,no,unclear", 2, last)
    add_dropdown(ws, "G", MECHANISM_OPTIONS, 2, last)
    add_dropdown(ws, "H", "yes,no,unclear", 2, last)
    add_dropdown(ws, "I", "yes,no,unclear", 2, last)
    add_dropdown(ws, "K", NATIVE_DI_OPTIONS, 2, last)

    build_gate_sheet(wb, arm="arm1", frame=(803, "7184095c4739c117"), n=len(draw))

    inst = wb.create_sheet("how_to")
    for line in [
        ["ARM 1 — HOW TO FILL THIS IN"],
        [""],
        [f"Kit version {KIT_VERSION}. Row identity column is on the 'machine' sheet."],
        [""],
        ["1", f"Fill ONLY your own column. {RATERS[0]} fills the '{RATERS[0]}' column; "
         f"{RATERS[1]} fills the '{RATERS[1]}' column. Do not touch the other."],
        ["2", "Do not look at the other rater's column until both of you have finished all 80 rows."],
        ["3", "AUDIT THE LABEL, THEN DECIDE. The 'machine' sheet is open to you, and it should"],
        ["", "be. It carries the extractor's per-row verdict (AST_VERDICT) and the signals it"],
        ["", "saw. For each row: read the label, check it against the code, and either confirm"],
        ["", "it or override it with your own reasoning. Overriding is the expected outcome"],
        ["", "when the label is wrong, and this arm exists because it often is."],
        ["", ""],
        ["Two hint columns are on that sheet, deliberately. The v1 column is the exact text the"],
        ["", "second rater audited. The v2 column fixes a bug in it — v1 printed the construct"],
        ["", "name where it meant the resolved module, and listed contextvars as a DI signal. Use"],
        ["", "the v1 column, so both raters audit the same label. The v2 column is there only so"],
        ["", "you can see what the corrected version would have said."],
        ["", ""],
        ["This arm is an audit of the extractor, not a blind test of it. Your verdicts are your"],
        ["", "own; the paper will not report agreement with the extractor as blind validation."],
        ["", ""],
        ["QUESTION 1 (columns D, E) — decides the pre-registered gate", ""],
        ["", "Does this repository contain any dependency-injection mechanism of any kind?", ""],
        ["", "This may be a FastAPI Depends, a container from another library, a hand-rolled", ""],
        ["", "Depends equivalent, a service-locator, or a request-scoped context object that", ""],
        ["", "assembles and passes dependencies itself. If you are unsure, answer 'unclear'.", ""],
        ["", ""],
        ["ANSWERS (Q1)", ""],
        ["yes", "Some DI mechanism is present. Also fill in WHAT KIND — a bare 'yes' is not"],
        ["", "actionable, because the arm exists to find DI the machine's scan missed."],
        ["no", "No DI mechanism is present."],
        ["unclear", "You cannot tell. This is a real answer, not a failure."],
        ["", ""],
        ["QUESTION 2 (columns H, I) — a separate, narrower question", ""],
        ["Does the repository use FastAPI's OWN dependency-injection feature?", ""],
        ["", "Answer this independently of Q1. It is NOT a stricter version of Q1 and it does", ""],
        ["", "not overwrite it. Q1 asks whether any DI exists; Q2 asks whether FastAPI's", ""],
        ["", "built-in DI is the mechanism. The two answer differently on purpose:", ""],
        ["", "", ""],
        ["", "Q1=yes, Q2=no", "DI is present but not FastAPI-native — a dishka or", ""],
        ["", "", "dependency_injector container, a hand-rolled equivalent, a", ""],
        ["", "", "Starlette-only app. This is a real, reportable result, not a", ""],
        ["", "", "mistake: it tells RQ2 the project does DI, just not natively.", ""],
        ["", "", ""],
        ["", "Q1=yes, Q2=yes", "FastAPI-native DI. This is the case the scanner claims.", ""],
        ["", "", "Cite file:line in NOTE whenever you answer yes here.", ""],
        ["", "", ""],
        ["", "Q2 options", "'yes' / 'no' / 'unclear', same as Q1. Then name the", ""],
        ["", "", "construct in the NATIVE CONSTRUCT column:", ""],
        ["", "", "depends_default  = def f(x = Depends(g))"],
        ["", "", "security         = def f(x = Security(s))"],
        ["", "", "annotated        = def f(x: Annotated[T, Depends(g)])"],
        ["", "", "yield_generator  = def f(...): yield dep, used as a dependency"],
        ["", "", "re_export_shim   = FastAPI used, but re-exported through the"],
        ["", "", "                     project's own module, e.g."],
        ["", "", "                     from pkg.fastapi_stub import Depends"],
        ["", "", "", ""],
        ["", "", "re_export_shim matters: it is the one mechanism the", ""],
        ["", "", "scanner cannot detect, because the scanner requires a", ""],
        ["", "", "literal `from fastapi import ...`. Name it explicitly", ""],
        ["", "", "rather than filing it under annotated.", ""],
        ["", "", ""],
        ["", "", "none               = no FastAPI-native DI"],
        ["", "", "none_but_starlette = Starlette/ASGI only, no FastAPI DI"],
        ["", "", "unclear            = cannot tell"],
        ["", ""],
        ["WHY TWO QUESTIONS", ""],
        ["Q1 guards the headline number: it measures the scanner's false-negative rate on", ""],
        ["the zero-DI cohort, which is what the pre-registered gate is judged on. Q2 feeds", ""],
        ["RQ2's strategy split, where 'uses DI, but not FastAPI's' is a category of its", ""],
        ["own and not a failure. Answering Q1 by inferring Q2 from it would quietly", ""],
        ["collapse that category and bias the strategy distribution.", ""],
        ["", ""],
        ["NOTE", "Use this if a decision needs explaining, or if the repo is archived/moved/unavailable."],
    ]:
        inst.append(line)
    # Matched by stripped label text, so these must be the exact row labels.
    how_to_layout(inst, 14, 88, (
        "QUESTION 1 (columns D, E) — decides the pre-registered gate",
        "QUESTION 2 (columns H, I) — a separate, narrower question",
        "ANSWERS (Q1)", "WHY TWO QUESTIONS", "NOTE",
    ))
    # "Q2 options" sits in column B on this sheet, not column A, so
    # how_to_layout's column-A matcher cannot reach it. Bold it directly.
    for r in range(1, inst.max_row + 1):
        if str(inst.cell(row=r, column=2).value or "").strip() == "Q2 options":
            inst.cell(row=r, column=2).font = Font(bold=True)

    protect(ws, unlocked_cols=[4, 5, 7, 8, 9, 10, 11, 12], last_row=last)
    # Visible, not hidden: audit mode. Protected so the label cannot be edited
    # while a rating is in progress, but readable, because the whole point is
    # that the rater sees it.
    machine.protection.sheet = True
    machine.protection.password = SHEET_PASSWORD

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "AUDIT_80.xlsx"
    wb.save(path)
    return path


def machine_label(d: dict) -> str:
    """What the scanner actually observed — not a verdict it cannot support.

    The old kit hardcoded AST_VERDICT='S2' on all 200 rows. That was wrong
    twice over: the scanner has no S3 detector at all, so asserting S2 asserts
    an absence it never tested; and a row like OmicsOracle, which does import
    dependency_injector, was labelled S2 while carrying that import in its own
    hint column, which both contradicts itself and pre-decides the row for the
    rater. The machine now states the narrow thing it can see.
    """
    hits = sorted(imports_of(d) & EXTERNAL_DI_LIBS)
    if hits:
        return "container import: " + ", ".join(hits[:4])
    return "no container import seen"


def build_arm2b(corpus: dict[str, dict], draw: list[str]) -> Path:
    """200 repos from the detected-has-DI frame, classified S2/S3/S4."""
    wb = Workbook()
    ws = wb.active
    ws.title = "prevalence"
    cols = [
        ("#", 5), ("REPO", 30), ("LINK", 34),
        (RATERS[0], 17), (RATERS[1], 17), ("FINAL", 11), ("NOTE", 44),
    ]
    ws.append([c[0] for c in cols])
    for i, (_, width) in enumerate(cols, start=1):
        ws.column_dimensions[get_column_letter(i)].width = width
    style_header(ws, len(cols))

    machine = wb.create_sheet("machine")
    machine.append(["#", "REPO", "COMMIT", "LINK", "AST_VERDICT", "KEY", "KIT VERSION",
                    "RATER MODE", "TRIAGE HINT (v1 text, not a verdict)",
                    "MACHINE SEES (v2 text, not a verdict)",
                    "OTHER SIGNALS (v2 text, not a verdict)"])

    for i, fn in enumerate(draw, start=1):
        d = corpus[fn]
        sha = (d.get("commit_sha") or "")[:8]
        link = f"https://github.com/{fn}/tree/{sha}" if sha else f"https://github.com/{fn}"
        rep = report_for(fn)
        # AST_VERDICT is hardcoded 'S2' for all 200 rows, reproducing v1 exactly.
        # It is a false claim -- the scanner has no S3 detector -- and that is
        # precisely what makes this arm an audit. The second rater was shown it
        # and told to confirm or override; showing the first rater anything else
        # would break the match. The corrected claim sits beside it.
        machine.append([i, fn, sha, link, "S2",
                        row_key("arm2b", fn, sha), KIT_VERSION, RATER_MODE,
                        v1_triage_hint(d, rep), machine_label(d),
                        triage_hint(fn, d, rep)])
        ws.append([i, fn, link, "", "", "", ""])
        r = ws.max_row
        ws.cell(row=r, column=1).alignment = Alignment(horizontal="center", vertical="center")
        ws.cell(row=r, column=3).hyperlink = link
        ws.cell(row=r, column=3).font = Font(color="0563C1", underline="single")
        ws.cell(row=r, column=7).alignment = Alignment(vertical="top", wrap_text=True)
        for c in range(1, len(cols) + 1):
            ws.cell(row=r, column=c).border = BORDER
        ws.cell(row=r, column=6).value = f'=IF(OR(D{r}="",E{r}=""),"",IF(D{r}=E{r},D{r},"DISAGREE"))'

    last = ws.max_row
    add_dropdown(ws, "D", "S2,S3,S4,unclear", 2, last)
    add_dropdown(ws, "E", "S2,S3,S4,unclear", 2, last)

    inst = wb.create_sheet("how_to")
    for line in [
        ["ARM 2b — HOW TO FILL THIS IN"],
        [""],
        [f"Kit version {KIT_VERSION}. Row identity column is on the 'machine' sheet."],
        [""],
        ["1", f"Fill ONLY your own column. {RATERS[0]} fills the '{RATERS[0]}' column; "
         f"{RATERS[1]} fills the '{RATERS[1]}' column. Do not touch the other."],
        ["2", "Do not look at the other rater's column until both of you have finished all 200 rows."],
        ["3", "AUDIT THE LABEL, THEN DECIDE. The 'machine' sheet is open to you, and it should"],
        ["", "be. It carries the extractor's per-row verdict (AST_VERDICT, which reads S2 on"],
        ["", "every row) and the signals it saw. For each row: read the label, check it against"],
        ["", "the code, and either confirm it or override it with your own reasoning."],
        ["", ""],
        ["The S2 label is wrong often, and that is what this arm is for. The extractor has no"],
        ["", "S3 detector at all, and its container check is a lexical import match: a repo can"],
        ["", "carry a dependency_injector import it never wires, and the label will not know."],
        ["", "Overriding is the point of the exercise, not a failure of it."],
        ["", ""],
        ["Two hint columns are on that sheet, deliberately. The v1 column is the exact text the"],
        ["", "second rater audited. The v2 columns fix bugs in it -- v1 printed the construct name"],
        ["", "where it meant the resolved module, and listed contextvars as a DI signal. Use the"],
        ["", "v1 column, so both raters audit the same label. The v2 columns are there only so"],
        ["", "you can see what the corrected version would have said."],
        ["", ""],
        ["This arm is an audit of the extractor, not a blind test of it. Your verdicts are your"],
        ["", "own; the paper will not report agreement with the extractor as blind validation."],
        ["", ""],
        ["WHAT TO CHOOSE", ""],
        ["S2", "Framework-native only. Depends / Security / Annotated, and nothing else."],
        ["S3", "Also has manual Python DI. A hand-rolled Depends equivalent, a service"],
        ["", "locator, or a request-scoped context object assembled in app.state or"],
        ["", "request.state and passed to handlers. The handler receives it explicitly."],
        ["S4", "Also uses an external container library — dependency_injector, dishka,"],
        ["", "injector, punq and similar. The import must actually wire dependencies on a"],
        ["", "request path; an unused import or a test-only import is not S4."],
        ["unclear", "You cannot tell from the code. A real answer, not a failure."],
        ["", ""],
        ["NOTE", "Record the file and construct that decided it. If a repo does both S3 and"],
        ["", "S4, choose S4 and say so in NOTE. A container library that is imported but"],
        ["", "never wired is worth saying explicitly — that is the case the old kit"],
        ["", "silently scored as S4."],
    ]:
        inst.append(line)
    how_to_layout(inst, 14, 88, ("WHAT TO CHOOSE", "NOTE"))

    protect(ws, unlocked_cols=[4, 5, 7], last_row=last)
    # Visible, not hidden: audit mode. See the note in build_arm1.
    machine.protection.sheet = True
    machine.protection.password = SHEET_PASSWORD

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "S3S4_200.xlsx"
    wb.save(path)
    return path



def build_arm2a(corpus: dict[str, dict], frame: list[str]) -> Path:
    """The signal-bearing repos, exhaustively. One rater, open taxonomy."""
    wb = Workbook()
    ws = wb.active
    ws.title = "candidates"
    cols = [
        ("#", 5), ("REPO", 30), ("LINK", 34), ("WHY FLAGGED", 46),
        ("MECHANISM", 22), ("IS THIS DI?", 13), ("LIBRARY / MECHANISM NAME", 24),
        ("EVIDENCE (file:line)", 26), ("NOTE", 40),
    ]
    ws.append([c[0] for c in cols])
    for i, (_, width) in enumerate(cols, start=1):
        ws.column_dimensions[get_column_letter(i)].width = width
    style_header(ws, len(cols))

    machine = wb.create_sheet("machine")
    machine.append(["#", "REPO", "COMMIT", "LINK", "KEY", "KIT VERSION", "RATER MODE",
                    "MACHINE SIGNALS (not a verdict)"])

    for i, fn in enumerate(sorted(frame), start=1):
        d = corpus[fn]
        sha = (d.get("commit_sha") or "")[:8]
        link = f"https://github.com/{fn}/tree/{sha}" if sha else f"https://github.com/{fn}"
        hint = triage_hint(fn, d, report_for(fn))
        machine.append([i, fn, sha, link, row_key("arm2a", fn, sha), KIT_VERSION,
                        RATER_MODE, hint])
        ws.append([i, fn, link, hint, "", "", "", "", ""])
        r = ws.max_row
        for c in (1, 6):
            ws.cell(row=r, column=c).alignment = Alignment(horizontal="center", vertical="center")
        ws.cell(row=r, column=4).fill = TRIAGE_FILL
        ws.cell(row=r, column=3).hyperlink = link
        ws.cell(row=r, column=3).font = Font(color="0563C1", underline="single")
        for c in (5, 7, 8, 9):
            ws.cell(row=r, column=c).alignment = Alignment(vertical="top", wrap_text=True)
        for c in range(1, len(cols) + 1):
            ws.cell(row=r, column=c).border = BORDER

    last = ws.max_row
    add_dropdown(ws, "E", MECHANISM_OPTIONS, 2, last)
    add_dropdown(ws, "F", "yes,no,unclear", 2, last)

    inst = wb.create_sheet("how_to")
    for line in [
        ["ARM 2a — CANDIDATE CHARACTERISATION (one rater, no second opinion)"],
        [""],
        [f"Kit version {KIT_VERSION}. Assigned to: {RATER_2A}"],
        [""],
        ["This arm has a different job from the others. You are not confirming a count;"],
        ["you are building the vocabulary the other arms will use. Work through the rows"],
        ["and, for each one, say what the mechanism actually IS."],
        [""],
        ["The row is in this sheet because the extractor or the import table raised a"],
        ["signal. Signals are cheap and imprecise: most of these will be 'not DI'."],
        ["That is a useful result. Do not stretch to find DI."],
        [""],
        ["FILL IN", ""],
        ["MECHANISM", "The single best description of what you found."],
        ["IS THIS DI?", "yes if it genuinely injects dependencies; no if the signal was a false lead."],
        ["LIBRARY / NAME", "The container package, or the hand-rolled class/function name."],
        ["EVIDENCE", "file path and line, so the claim can be checked later."],
        ["NOTE", "Anything surprising, or why a signal did not pan out."],
        ["", ""],
        ["There is no kappa here and no second rater. This arm produces a rubric and a"],
        ["lower bound on prevalence — not a prevalence estimate. The 200-repo random"],
        ["draw (Arm 2b) is what gives a number with a confidence interval."],
        ["", ""],
        ["A signal is not a verdict. A container import that is never wired into a request"],
        ["path is 'not DI', and a security library named Security is usually not DI at all —"],
        ["say so in NOTE when that is what you find."],
        ["", ""],
        ["The 'machine' sheet holds the commit hash and row identity for this file and"],
        ["is hidden. You do not need it; the merge step reads identity from there."],
    ]:
        inst.append(line)
    how_to_layout(inst, 22, 86, ("FILL IN",))

    protect(ws, unlocked_cols=[5, 6, 7, 8, 9], last_row=last)

    # Hidden in Arm 1 and 2b, so it is hidden here too. In those arms the machine
    # data was anchoring; here the flagging hint is the *task* — the rater is
    # asked to confirm or refute exactly this signal. Withholding it would not
    # blind them, it would make the arm unanswerable. The hidden sheet carries
    # row identity and kit version, which is why the rater sheet keeps no COMMIT
    # and merge_ratings.py reads identity from here.
    machine.sheet_state = "hidden"
    machine.protection.sheet = True
    machine.protection.password = SHEET_PASSWORD

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "S3S4_CANDIDATES.xlsx"
    wb.save(path)
    return path


def registered_draws(arm1: list[str], arm2b: list[str]) -> tuple[list[str], list[str]]:
    """Reproduce both registered draws and reconcile them with the corrected frames.

    The registered draws are NOT regenerated. Amendment 2 changed frame
    membership by one repository, and re-running the sampler would shift every
    index and silently replace most of the sample — 32 of 80 Arm 1 rows and 89
    of 200 Arm 2b rows — discarding ratings already collected. So instead the
    registered draws are replayed under the *old* frame rule, checked against
    their registered hashes, and then reconciled.

    Both arms are drawn from ONE RNG stream in the registered order (Arm 1
    first, then Arm 2b), so they must be replayed together; drawing them
    independently does not reproduce the registered hashes.

      * a drawn repo that is no longer in the corrected frame is dropped and
        replaced by a fresh draw from the corrected frame, so n is preserved;
      * a drawn repo still in its frame is kept, and the draw hash is rewritten
        only if a replacement actually happened.

    In this corpus no drawn repo left its frame, so both registered draw hashes
    are reproduced exactly and no rating work is lost.
    """
    old_arm1 = sorted(set(arm1) | {f for f, i in FRAME_MOVERS.items() if i["from"] == "arm1"})
    old_arm2b = sorted(set(arm2b) - {f for f, i in FRAME_MOVERS.items() if i["to"] == "arm2b"})

    rnd = random.Random(SEED)
    old1 = sorted(rnd.sample(old_arm1, EXPECTED["arm1"]["n"]))
    old2 = sorted(rnd.sample(old_arm2b, EXPECTED["arm2b"]["n"]))

    for arm, got, want in (("arm1", old1, EXPECTED["arm1"]["draw"]),
                           ("arm2b", old2, EXPECTED["arm2b"]["draw"])):
        if digest(got) != want:
            raise SystemExit(
                f"cannot reproduce the registered {arm} draw under the old frame rule; "
                f"got {digest(got)}, expected {want}"
            )

    out: list[list[str]] = []
    for arm, old, frame in (("arm1", old1, arm1), ("arm2b", old2, arm2b)):
        dropped = sorted(set(old) - set(frame))
        if not dropped:
            out.append(old)
            continue
        pool = sorted(set(frame) - set(old))
        rnd2 = random.Random(f"{SEED}:{arm}:amendment2")
        replacement = sorted(rnd2.sample(pool, len(dropped)))
        print(f"  {arm}: {len(dropped)} drawn repo(s) left the frame -> replaced")
        out.append(sorted((set(old) - set(dropped)) | set(replacement)))
    return out[0], out[1]


def main() -> None:
    print(f"Building review workbooks, kit version {KIT_VERSION}\n")
    print("Loading census packs...")
    corpus = load_corpus()
    print(f"  {len(corpus)} labelled repositories")

    drift = check_stored_lib_hits(corpus)
    if drift:
        print(f"\n  NOTE: {len(drift)} census pack(s) carry a stale di_lib_hits field.")
        for fn, stored, derived in drift[:10]:
            print(f"    {fn}: stored={stored or '[]'} derived={derived or '[]'}")
        print("  Frame membership uses the derived value, so the rebuild below is correct.")
        print("  Re-run analysis/render_census_inputs.py to refresh the stored field.\n")
    else:
        print("  census di_lib_hits fields agree with the canonical vocabulary\n")

    arm1, arm2a, arm2b = build_frames(corpus)
    print("Verifying frames against the pre-registration (as amended):")
    assert_preregistered("arm1", arm1, "frame")
    assert_preregistered("arm2a", arm2a, "frame")
    assert_preregistered("arm2b", arm2b, "frame")

    print("\nResolving draws (registered draws preserved, not regenerated):")
    d1, d2 = registered_draws(arm1, arm2b)
    for arm, draw, frame in (("arm1", d1, arm1), ("arm2b", d2, arm2b)):
        if digest(draw) == EXPECTED[arm]["draw"]:
            print(f"  {arm}: registered draw reproduced unchanged "
                  f"({len(draw)} repos, {digest(draw)})")
        else:
            EXPECTED[arm]["draw"] = digest(draw)
            print(f"  {arm}: draw adjusted to the corrected frame -> {digest(draw)}")
            print("    Record the new draw hash in docs/audit_preregistration.md.")
        missing = sorted(set(draw) - set(frame))
        if missing:
            raise SystemExit(f"  {arm}: drawn repos absent from frame: {missing}")
    print()

    for label, path in [
        ("Arm 1  audit  (80)", build_arm1(corpus, d1)),
        ("Arm 2a candidates (23)", build_arm2a(corpus, arm2a)),
        ("Arm 2b prevalence (200)", build_arm2b(corpus, d2)),
    ]:
        print(f"  {label:<26} {path.relative_to(ROOT)}  ({path.stat().st_size:,} bytes)")

    (OUT / "DRAW_HASHES.txt").write_text(
        f"kit_version={KIT_VERSION}\nseed={SEED}\n"
        f"arm1_frame={EXPECTED['arm1']['frame'][0]}/{EXPECTED['arm1']['frame'][1]}\n"
        f"arm1_draw={EXPECTED['arm1']['draw']}\n"
        f"arm2a_frame={EXPECTED['arm2a']['frame'][0]}/{EXPECTED['arm2a']['frame'][1]}\n"
        f"arm2b_frame={EXPECTED['arm2b']['frame'][0]}/{EXPECTED['arm2b']['frame'][1]}\n"
        f"arm2b_draw={EXPECTED['arm2b']['draw']}\n"
    )


if __name__ == "__main__":
    main()
