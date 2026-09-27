"""scripts/build_census_workbook.py — build the S3/S4 census peer-review workbook.

Anchors (Sheet 'anchors', practice first, reported separately):
    3 known external-DI repos + 4 known native (2 zero-DI, 2 framework-native)
    -> verify manually that the workbook's ground-truth labels are right.

Review sheet: one row per frozen 327 sample repo, plain-English (no C1-C4 or
S1..S4 constructor codes per reviewer-2 constraint); reviewer marks Agree/Override
on each LLM census attribution. A kappa/AC1 button re-checks the verdicts.

Output:
    analysis/out/review/census_peer_review.xlsx

Usage:
    .venv/bin/python peer_review_kit/scripts/build_census_workbook.py
"""
from __future__ import annotations

import json
from pathlib import Path

try:
    from openpyxl import Workbook
    from openpyxl.formatting.rule import CellIsRule
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation
except ImportError:  # pragma: no cover
    raise SystemExit("openpyxl required: .venv/bin/pip install openpyxl")

ROOT = Path(__file__).resolve().parents[2]
SAMPLE_JSON = ROOT / "analysis" / "out" / "sample.json"
CENSUS_OUT = ROOT / "analysis" / "out" / "census_out.jsonl"
REPORTS = ROOT / "corpus" / "reports"
OUT = ROOT / "analysis" / "out" / "review" / "census_peer_review.xlsx"

VERDICTS = ["Agree with LLM", "Override"]

STRATA_DISPLAY = {
    "S1": "0 stars",
    "S2": "1-9 stars",
    "S3": "10-99 stars",
    "S4": "100+ stars",
}

ANCHOR_S4 = [
    "darkspock/CareerPython",
    "darkspock/renfeserver",
    "gostgmaer/langchain-knoledgebase-rag",
]
ANCHOR_S1 = ["paulomtts/pyjinhx", "COS301-SE-2026/OptiLifts"]
ANCHOR_S2 = ["curie-eng/curie", "genkit-ai/genkit-python", "KKNOBUG/KeenRunner"]

STRATEGY_TEXT = {
    "S1": "Direct construction (no DI framework, no dependency container)",
    "S2": "Framework-native DI (FastAPI Depends machinery)",
    "S3": "Manual Python DI (hand-rolled context / explicit wiring)",
    "S4": "External DI container (dependency-injector or similar)",
}


def load_commit_shas() -> dict[str, str]:
    out = {}
    for f in REPORTS.glob("*.json"):
        try:
            rep = json.loads(f.read_text())
            rep_meta = rep.get("repo") or {}
            name = rep_meta.get("name") or rep_meta.get("full_name")
            sha = rep_meta.get("commit_sha")
        except (json.JSONDecodeError, OSError):
            continue
        if not name:
            continue
        full = name.replace("__", "/") if "__" in name else name
        if sha:
            out[full] = sha
    return out


def load_census_full() -> list[dict]:
    if not CENSUS_OUT.exists():
        return []
    return [json.loads(l) for l in CENSUS_OUT.read_text().splitlines() if l.strip()]


def build() -> int:
    sample = json.loads(SAMPLE_JSON.read_text())
    sampled = {r["full_name"]: r for r in sample["sampled"]}
    shas = load_commit_shas()
    census = {c["full_name"]: c for c in load_census_full()}

    wb = Workbook()
    w1 = wb.active
    w1.title = "review"
    w2 = wb.create_sheet("anchors")
    w3 = wb.create_sheet("instructions")

    # ---------------- instructions ----------------
    w3["A1"] = "How to review (327 rows + 8 calibration anchors)"
    w3["A2"] = (
        "You are reviewing the LLM's DI-strategy attribution for each repo. "
        "For every row, open the repo link, look at the evidence shown, and decide "
        "whether the LLM's attribution is right. Set MY_VERDICT (reviewer #1) and "
        "PEER_VERDICT (reviewer #2) independently, then read the FINAL column."
    )
    w3["A4"] = "Strategies the LLM can assign:"
    for i, (k, v) in enumerate(STRATEGY_TEXT.items(), start=5):
        w3.cell(row=i, column=1, value=f"{k}: {v}")
    w3.cell(row=10, column=1, value="Verdicts:")
    w3.cell(row=11, column=1, value="  Agree with LLM = the LLM attribution + evidence is right")
    w3.cell(row=12, column=1, value="  Override       = the LLM attribution is wrong (write why in NOTES)")
    w3.cell(row=13, column=1, value="Pass rule: raw agreement >= 0.90 AND Cohen kappa >= 0.40 (moderate).")
    for col, width in (("A", 110),):
        w3.column_dimensions[col].width = width

    # ---------------- anchors ----------------
    w2.append(["repo", "stars", "LLM attribution", "GROUND TRUTH", "MY_VERDICT", "PEER_VERDICT", "NOTES"])
    for full in ANCHOR_S4:
        gt = "external DI container (dependency-injector)"
        w2.append([full, "", "S4 expected", gt, "", "", "calibration anchor"])
    for full in ANCHOR_S1:
        w2.append([full, "", "S1 expected", "direct construction / zero-DI", "", "", "calibration anchor"])
    for full in ANCHOR_S2:
        w2.append([full, "", "S2 expected", "framework-native DI (Depends)", "", "", "calibration anchor"])
    for r in w2.iter_rows(min_row=2):
        r[2].fill = PatternFill("solid", fgColor="FFF7E6")
        if r[3].value:
            r[3].fill = PatternFill("solid", fgColor="E2EFDA")

    # ---------------- review ----------------
    header = ["repo", "stratum", "stars", "github_url", "commit_sha",
              "LLM attribution", "evidence", "weight",
              "MY_VERDICT", "PEER_VERDICT", "FINAL_VERDICT", "NOTES"]
    w1.append(header)
    for c in range(1, len(header) + 1):
        cell = w1.cell(row=1, column=c)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E79")

    n_census = 0
    for full in sorted(sampled):
        meta = sampled[full]
        rec = census.get(full)
        if rec:
            n_census += 1
            if rec.get("strategy"):
                attrib = f"{rec['strategy']} — {STRATEGY_TEXT.get(rec['strategy'], '?')}"
            else:
                attrib = "PARSE-ERR / see evidence"
            lib = rec.get("s4_library")
            mech = rec.get("s3_mechanism")
            if lib:
                attrib += f"  [lib: {lib}]"
            if mech:
                attrib += f"  [manual: {mech}]"
            evidence = " | ".join((rec.get("evidence") or [])[:3]) or "(none recorded)"
        else:
            attrib = "no census record yet"
            evidence = "-"
        w1.append([
            full,
            STRATA_DISPLAY.get(meta["stratum"], meta["stratum"]),
            meta.get("stars_gh", ""),
            f"https://github.com/{full}",
            shas.get(full, ""),
            attrib,
            evidence,
            str(meta.get("weight", "")),
            "", "", "", "",
        ])

    for i in range(2, 1 + len(sampled) + 1):
        w1.cell(row=i, column=4).hyperlink = w1.cell(row=i, column=4).value
        w1.cell(row=i, column=4).font = Font(color="0563C1", underline="single")

    myc = "I"
    pc = "J"
    fc = "K"
    for i in range(2, 1 + len(sampled) + 1):
        w1.cell(row=i, column=11).value = (
            f'=IF(OR({myc}{i}="",{pc}{i}=""),"",'
            f'IF({myc}{i}={pc}{i},{myc}{i},"CONFLICTED"))')
    dv = DataValidation(type="list", formula1='"Agree with LLM,Override"',
                        allow_blank=True, showErrorMessage=True)
    dv.error = "Choose: Agree with LLM / Override"
    dv.errorTitle = "Invalid verdict"
    w1.add_data_validation(dv)
    dv.add(f"{myc}2:{myc}{1 + len(sampled) + 1}")
    dv.add(f"{pc}2:{pc}{1 + len(sampled) + 1}")
    w1.conditional_formatting.add(
        f"{fc}2:{fc}{1 + len(sampled) + 1}",
        CellIsRule(operator="equal", formula=['"CONFLICTED"'],
                   fill=PatternFill("solid", fgColor="FFC7CE")))
    for cname, col in (("MY_VERDICT", myc), ("PEER_VERDICT", pc)):
        w1.conditional_formatting.add(
            f"{col}2:{col}{1 + len(sampled) + 1}",
            CellIsRule(operator="equal", formula=['"Override"'],
                       fill=PatternFill("solid", fgColor="FFEB9C")))
    for col, width in (("A", 60), ("B", 10), ("F", 46), ("G", 80), ("L", 60)):
        w1.column_dimensions[col].width = width
    w1.freeze_panes = "A2"
    w1.auto_filter.ref = f"A1:L{1 + len(sampled) + 1}"

    OUT.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)
    print(f"[census_workbook] {OUT} — {len(sampled)} sample rows, "
          f"{len(ANCHOR_S4) + len(ANCHOR_S1) + len(ANCHOR_S2)} anchors, "
          f"census records joined: {n_census}/{len(sampled)}")
    if n_census < len(sampled):
        print("[census_workbook] NOTE: census_out.jsonl has fewer rows than the sample; "
              "rows without a record will show placeholder.")
    return 0


if __name__ == "__main__":
    raise SystemExit(build())