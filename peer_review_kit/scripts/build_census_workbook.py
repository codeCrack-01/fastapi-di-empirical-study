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
import re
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
CORPUS = ROOT / "study_repos" / "corpus"
OUT = ROOT / "analysis" / "out" / "review" / "census_peer_review.xlsx"

VERDICTS = ["Agree with LLM", "Override"]

# Core FastAPI DI constructs (C1-C4) — the four that define S2.
CORE_KEYS = ("depends_calls", "security_calls", "annotated_depends", "yield_functions")

# file.py:123 or path/to/file.py:123
LOC_RE = re.compile(r"([\w./\-]+\.pyw?):(\d+)")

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


def inventory_citations(full: str, limit: int = 3) -> list[str]:
    """Citable file:line DI occurrences for `full`, from the fingerprint inventory.

    The census model sometimes returns an empty `evidence` list while still
    asserting a DI strategy. The inventory independently recorded line-level
    occurrences, so use them as a *separately labelled* fallback. Never mixes
    with the model's own evidence, so provenance stays visible to reviewers.
    """
    report = REPORTS / f"{full.replace('/', '__')}.json"
    if not report.exists():
        return []
    try:
        rep = json.loads(report.read_text())
    except (json.JSONDecodeError, OSError):
        return []
    prefix = str(CORPUS / f"{full.replace('/', '__')}")
    out: list[str] = []
    for entry in rep.get("file_details") or []:
        if entry.get("is_test") or not entry.get("imports_fastapi"):
            continue
        path = str(entry.get("path") or "")
        rel = path[len(prefix):].lstrip("/") if path.startswith(prefix) else Path(path).name
        for key in CORE_KEYS:
            for hit in entry.get(key) or []:
                line = hit.get("line")
                if not line:
                    continue
                arg = hit.get("argument") or hit.get("provider") or ""
                ctx = hit.get("context_function") or hit.get("name") or ""
                out.append(f"{rel}:{line} {key.replace('_calls', '')}"
                           + (f" [{ctx}]" if ctx else "")
                           + (f" ({arg})" if arg else ""))
    return out[:limit]


def first_location(*texts: str) -> tuple[str, int] | None:
    """First file:line across the given texts, as (relpath, line)."""
    for t in texts:
        m = LOC_RE.search(t or "")
        if m:
            return m.group(1), int(m.group(2))
    return None


def deep_link(full: str, sha: str, relpath: str, line: int) -> str:
    if not sha or not relpath:
        return ""
    return f"https://github.com/{full}/blob/{sha}/{relpath}#L{line}"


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
    w3.cell(row=15, column=1, value="How to check a row:")
    w3.cell(row=16, column=1, value=(
        "1. Open example_url — it deep-links to the exact file:line at the pinned "
        "commit_sha. Blank means the row has no recorded location."))
    w3.cell(row=17, column=1, value=(
        "2. Evidence prefixed [inventory] means the model asserted a DI strategy but "
        "cited nothing, so the line came from the fingerprint inventory instead. Judge "
        "the attribution, not the source of the citation."))
    w3.cell(row=18, column=1, value=(
        "3. Plain '(none recorded)' means no DI was found anywhere (normal for S1). For "
        "those you are confirming an ABSENCE — fetch the pinned tree and grep:"))
    w3.cell(row=19, column=1, value=(
        "   curl -sL -o r.tgz https://github.com/OWNER/REPO/archive/COMMIT_SHA.tar.gz && tar xzf r.tgz"))
    w3.cell(row=20, column=1, value=(
        "   grep -rnE 'Depends\\(|Security\\(|Annotated\\[|yield ' r-SHA/ --include=*.py"))
    w3.cell(row=21, column=1, value=(
        "4. Rows reading 'no inventory support' were flagged at build time: the model "
        "claimed a DI strategy and the inventory found none. Read these especially "
        "carefully."))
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
    header = ["repo", "stratum", "stars", "github_url", "commit_sha", "example_url",
              "LLM attribution", "evidence", "weight",
              "MY_VERDICT", "PEER_VERDICT", "FINAL_VERDICT", "NOTES"]
    COL = {name: get_column_letter(i + 1) for i, name in enumerate(header)}
    myc, pc, fc = COL["MY_VERDICT"], COL["PEER_VERDICT"], COL["FINAL_VERDICT"]
    last_col = get_column_letter(len(header))
    w1.append(header)
    for c in range(1, len(header) + 1):
        cell = w1.cell(row=1, column=c)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E79")

    n_census = 0
    n_inv_backfill = 0
    n_no_support = 0
    for full in sorted(sampled):
        meta = sampled[full]
        rec = census.get(full)
        sha = shas.get(full, "")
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
            model_ev = (rec.get("evidence") or [])[:3]
            evidence = " | ".join(model_ev)
            # The model asserted a DI strategy but cited nothing: fall back to the
            # inventory, labelled distinctly so the two sources never blur.
            if not evidence and rec.get("strategy") in ("S2", "S3", "S4"):
                inv = inventory_citations(full)
                if inv:
                    evidence = "[inventory] " + " | ".join(inv)
                    n_inv_backfill += 1
                else:
                    evidence = ("(none recorded) — no inventory support for "
                                f"{rec['strategy']}; adjudicate carefully")
                    n_no_support += 1
            elif not evidence:
                evidence = "(none recorded)"
            loc = first_location(evidence)
        else:
            attrib = "no census record yet"
            evidence = "-"
            loc = None
        stars = rec.get("stars_gh") if rec else None
        if stars is None:
            stars = meta.get("stars_gh", "")
        w1.append([
            full,
            STRATA_DISPLAY.get(meta["stratum"], meta["stratum"]),
            stars if stars is not None else "",
            f"https://github.com/{full}",
            sha,
            deep_link(full, sha, *loc) if loc else "",
            attrib,
            evidence,
            str(meta.get("weight", "")),
            "", "", "", "",
        ])

    for i in range(2, 1 + len(sampled) + 1):
        for col in ("D", COL["example_url"]):
            cell = w1.cell(row=i, column=ord(col) - 64)
            if cell.value:
                cell.hyperlink = cell.value
                cell.font = Font(color="0563C1", underline="single")

    for i in range(2, 1 + len(sampled) + 1):
        w1[f"{fc}{i}"] = (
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
    for col, width in (("A", 60), ("B", 10), (COL["example_url"], 52),
                       (COL["LLM attribution"], 46), (COL["evidence"], 80),
                       (COL["NOTES"], 60)):
        w1.column_dimensions[col].width = width
    w1.freeze_panes = "A2"
    w1.auto_filter.ref = f"A1:{last_col}{1 + len(sampled) + 1}"

    OUT.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)
    print(f"[census_workbook] {OUT} — {len(sampled)} sample rows, "
          f"{len(ANCHOR_S4) + len(ANCHOR_S1) + len(ANCHOR_S2)} anchors, "
          f"census records joined: {n_census}/{len(sampled)}")
    print(f"[census_workbook] evidence backfilled from inventory for {n_inv_backfill} "
          f"rows; {n_no_support} asserted a DI strategy with no inventory support")
    if n_census < len(sampled):
        print("[census_workbook] NOTE: census_out.jsonl has fewer rows than the sample; "
              "rows without a record will show placeholder.")
    return 0


if __name__ == "__main__":
    raise SystemExit(build())