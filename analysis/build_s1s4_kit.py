"""analysis/build_s1s4_kit.py — build a single S1-S4 review kit covering all 280
reviewed repositories (Arm 1 + Arm 2b).

The original kit shipped two workbooks with different answer vocabularies:
`AUDIT_80.xlsx` offered yes/no/unclear and `S3S4_200.xlsx` offered S2/S3/S4/unclear.
This kit re-issues the same 280 rows under one vocabulary (S1/S2/S3/S4/unclear)
so a rater can classify every repository on the same four-way axis.

Row identity and the machine signal columns are recovered from the existing
kit workbooks (keyed by `arm|repo|commit`), so the signals shown are exactly the
ones the raters audited. The rubric itself lives in `docs/s1s4_reviewer_rubric.md`.

Usage:
    .venv/bin/python analysis/build_s1s4_kit.py
"""
from __future__ import annotations

import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
MERGED = ROOT / "review_results" / "merged" / "per_repo_labels.json"
KIT_ZAIN = ROOT / "review_results" / "peer_review_kit_zain"
OUT = KIT_ZAIN / "S1S4_280.xlsx"

ARM_KEY = {"Arm 1": "arm1", "Arm 2b": "arm2b"}
LABELS = "S1,S2,S3,S4,unclear"

HDR_FILL = PatternFill("solid", fgColor="D9E1F2")
HDR_FONT = Font(bold=True)
WRAP = Alignment(wrap_text=True, vertical="top")


def link_for(repo: str, commit: str) -> str:
    return f"https://github.com/{repo}/tree/{commit}"


def load_signals() -> dict[str, tuple[str, str, str]]:
    """key -> (triage_v1, signal2, signal3) from the existing kit machine sheets."""
    import openpyxl

    sig: dict[str, tuple[str, str, str]] = {}
    sources = [
        (KIT_ZAIN / "AUDIT_80.xlsx", "machine"),
        (KIT_ZAIN / "S3S4_200.xlsx", "machine"),
    ]
    for path, sheet in sources:
        wb = openpyxl.load_workbook(path, read_only=True)
        ws = wb[sheet]
        hdr = [c.value for c in next(ws.iter_rows(min_row=1, max_row=1))]
        key_col = hdr.index("KEY")
        cols = [i for i, h in enumerate(hdr) if h and "not a verdict" in h]
        for row in ws.iter_rows(min_row=2, values_only=True):
            key = row[key_col]
            if not key:
                continue
            vals = [row[i] or "" for i in cols]
            while len(vals) < 3:
                vals.append("")
            sig[key] = (vals[0], vals[1], vals[2])
        wb.close()
    return sig


def style_header(ws, ncols: int) -> None:
    for c in range(1, ncols + 1):
        cell = ws.cell(1, c)
        cell.fill = HDR_FILL
        cell.font = HDR_FONT


def main() -> None:
    data = json.loads(MERGED.read_text())
    rows = data["rows"] if isinstance(data, dict) else data
    signals = load_signals()

    wb = Workbook()

    # ---- rate sheet -------------------------------------------------------
    ws = wb.active
    ws.title = "rate"
    ws.append(["#", "ARM", "REPO", "LINK", "Zain Ahmed Khan", "NOTE"])
    for i, r in enumerate(rows, start=1):
        arm = r["arm"]
        repo = r["repo_canonical"]
        commit = r["commit"]
        ws.append([i, arm, repo, link_for(repo, commit), None, None])
    ws.freeze_panes = "A2"
    widths = {"A": 5, "B": 8, "C": 42, "D": 62, "E": 20, "F": 60}
    for col, w in widths.items():
        ws.column_dimensions[col].width = w
    style_header(ws, 6)
    dv = DataValidation(type="list", formula1=f'"{LABELS}"', allow_blank=True,
                        showDropDown=False)
    dv.error = "Choose one of S1, S2, S3, S4, unclear."
    dv.errorTitle = "Invalid label"
    ws.add_data_validation(dv)
    dv.add(f"E2:E{len(rows) + 1}")

    # ---- machine sheet (audit-visible) -----------------------------------
    ws2 = wb.create_sheet("machine")
    ws2.append(["#", "ARM", "REPO", "COMMIT", "LINK", "AST_VERDICT",
                "TRIAGE HINT (v1 text, not a verdict)",
                "MACHINE SIGNALS (v2 text, not a verdict)", "OTHER SIGNALS (v2 text, not a verdict)"])
    for i, r in enumerate(rows, start=1):
        arm = r["arm"]
        repo = r["repo_canonical"]
        commit = r["commit"]
        key = f"{ARM_KEY.get(arm, arm)}|{repo}|{commit}"
        t, s2, s3 = signals.get(key, ("", "", ""))
        ws2.append([i, arm, repo, commit, link_for(repo, commit),
                    r.get("ast_verdict"), t, s2, s3])
    ws2.freeze_panes = "A2"
    for col, w in {"A": 5, "B": 8, "C": 40, "D": 12, "E": 60, "F": 12,
                   "G": 55, "H": 45, "I": 45}.items():
        ws2.column_dimensions[col].width = w
    style_header(ws2, 9)

    # ---- yahya reference sheet -------------------------------------------
    ws3 = wb.create_sheet("yahya_reference")
    ws3.append(["#", "ARM", "REPO", "Yahya Ahmed (reference)"])
    for i, r in enumerate(rows, start=1):
        ws3.append([i, r["arm"], r["repo_canonical"], r.get("yahya_raw")])
    ws3.freeze_panes = "A2"
    for col, w in {"A": 5, "B": 8, "C": 42, "D": 24}.items():
        ws3.column_dimensions[col].width = w
    style_header(ws3, 4)

    # ---- rubric sheet (condensed) ----------------------------------------
    ws4 = wb.create_sheet("rubric")
    rubric = [
        ["S1-S4 DI reviewer rubric — full text: docs/s1s4_reviewer_rubric.md", ""],
        ["Evidence order (take the highest that matches)", "S4 > S2 > S3 > S1"],
        ["Production code only", "Test-only evidence does not count"],
        ["", ""],
        ["S4", "A known third-party IoC container, actually used. Import alone is not enough: its API symbols must appear. Ambiguous `injector`/`servicemanager` need a strict token (@inject, multiprovider, singleton, ConstructorBinder, get_injector). Not S4: fastmcp, fast_depends, typer_injector."],
        ["S2", "Framework-native FastAPI DI: C1 Depends(...), C2 Security(...), C3 Annotated[..., Depends(...)]. C4 (yield) alone is NOT S2. A local class/function passed to Depends is S2, not S3."],
        ["S3", "Manual/application-side wiring: request-scoped/ambient context object (request.state/app.state) that is called; local Depends/Security alias; Fowler constructor/setter/interface injection; attribute injection; and a pure service locator (registry lookup) -- see the service-locator note below."],
        ["S1", "Residual: none of the above found. A bare FastAPI() app is S1 — instantiating an app is not DI. Not a claim that 'no DI exists'."],
        ["unclear", "You cannot tell from the code. A real answer, preferred over guessing."],
        ["", ""],
        ["Boundary 1", "C4/yield alone != S2; it needs a C1/C2/C3."],
        ["Boundary 2", "FastAPI() instantiation != DI -> S1."],
        ["Boundary 3", "Evidence must be production-only."],
        ["Boundary 4", "Callable class -> S2 (framework DI), not S3."],
        ["Boundary 5", "Both S3 and S4 present -> S4; say so in NOTE."],
        ["", ""],
        ["Service locator (fixed)", "Counts as S3 for this kit (matches the v2 rater instruction). The v0.5 machine detector excludes it, so those rows may disagree with the machine -- that is expected. Flag it in NOTE."],
        ["NOTE column", "Record the file and the construct that decided it. Flag a container imported but never wired."],
    ]
    for row in rubric:
        ws4.append(row)
    ws4.column_dimensions["A"].width = 42
    ws4.column_dimensions["B"].width = 110
    for r in ws4.iter_rows(min_row=1, max_row=ws4.max_row):
        r[1].alignment = WRAP
    ws4.cell(1, 1).font = HDR_FONT

    # ---- how_to sheet -----------------------------------------------------
    ws5 = wb.create_sheet("how_to")
    howto = [
        ["S1-S4 REVIEW KIT — HOW TO FILL THIS IN", ""],
        ["Rows", "280 repositories: 80 from Arm 1 (zero-DI frame) + 200 from Arm 2b (has-DI frame). The ARM column tells you which."],
        ["1", "Fill ONLY the 'Zain Ahmed Khan' column on the 'rate' sheet, one of S1 / S2 / S3 / S4 / unclear. Do not fill the NOTE column until you have a reason."],
        ["2", "The 'machine' sheet is open to you and should be. It carries the extractor's verdict (AST_VERDICT) and the signals it saw. For each row: read the label, check it against the code, and confirm or override it with your own reasoning."],
        ["3", "The 'rubric' sheet is the condensed S1-S4 rule. The full reference is docs/s1s4_reviewer_rubric.md. Use it — especially for the S2/S3 boundary."],
        ["4", "The 'yahya_reference' sheet holds the other rater's answers. Do NOT look at it until you have finished all 280 rows, or your labels stop being independent."],
        ["5", "This is an audit, not a blind test. Overriding the machine label is the point."],
        ["6", "unsure? Use 'unclear'. It is a real answer, not a failure."],
        ["Fixed rule", "Service locator counts as S3 for this kit (the v2 rater text). The v0.5 detector excludes it, so disagreeing rows are expected -- not rating errors."],
    ]
    for row in howto:
        ws5.append(row)
    ws5.column_dimensions["A"].width = 48
    ws5.column_dimensions["B"].width = 110
    for r in ws5.iter_rows(min_row=1, max_row=ws5.max_row):
        r[1].alignment = WRAP
    ws5.cell(1, 1).font = HDR_FONT

    OUT.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)
    print(f"wrote {OUT.relative_to(ROOT)}  ({len(rows)} rows)")
    print(f"  signals recovered: {len(signals)} keys")


if __name__ == "__main__":
    main()
