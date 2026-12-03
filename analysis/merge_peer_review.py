#!/usr/bin/env python3
"""analysis/merge_peer_review.py — merge the two returned peer-review kits.

The two raters used workbooks with different answer vocabularies:

  * Zain  -- Arm 1 answers ``yes / no / unclear`` (the v2 wording); Arm 2b
             answers ``S2 / unclear``.
  * Yahya -- Arm 1 and Arm 2b answers are **strategy labels** (``S1/S2/S4``).
             Per the PI, a Yahya label is read as *agreement with the AST
             parser*: equal to ``AST_VERDICT`` = agrees (no DI beyond the
             machine label); any other label = disagrees (found DI).

Because the stock ``analysis/merge_ratings.py`` gate only accepts
``yes/no/unclear`` it would file Yahya's labels as ``unparsed`` and return
``HOLD``, silently masking a STOP. This script recodes Yahya's labels to the
gate's vocabulary ("DI found?" = yes when it disagrees with the machine label),
reconciles repositories that were renamed between kit builds (joined on the
pinned ``COMMIT``), and then evaluates the pre-registered Arm-1 gate.

Outputs (review_results/merged/):
    AUDIT_80_MERGED.xlsx, S3S4_200_MERGED.xlsx, S3S4_CANDIDATES_MERGED.xlsx
    provenance.json  (sources, rename map, conflicts, gate summary)

Read-only with respect to the kits and to the extractor.
"""
from __future__ import annotations

import json
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
ZAIN = ROOT / "review_results" / "peer_review_kit_zain"
YAHYA = ROOT / "review_results" / "peer_review_kit_yahya"
OUT = ROOT / "review_results" / "merged"

RATER1 = "Zain Ahmed Khan"
RATER2 = "Yahya Ahmed"

HDR_FILL = PatternFill("solid", fgColor="1F3864")
HDR_FONT = Font(color="FFFFFF", bold=True, size=10)
RECODE_FILL = PatternFill("solid", fgColor="E2EFDA")

STRATEGY_LABELS = {"s1", "s2", "s3", "s4"}


def header_map(ws) -> dict[str, int]:
    return {str(c.value).strip(): c.column for c in ws[1] if c.value}


def read_sheet(path: Path, sheet: str) -> tuple[dict[str, int], list[dict]]:
    wb = load_workbook(path, data_only=True)
    ws = wb[sheet]
    cols = header_map(ws)
    rows = []
    for r in range(2, ws.max_row + 1):
        repo = ws.cell(r, column=cols["REPO"]).value
        if not repo:
            continue
        row = {"REPO": str(repo).strip()}
        for name, col in cols.items():
            row[name] = ws.cell(r, column=col).value
        rows.append(row)
    return cols, rows


def machine_commits(path: Path, sheet: str = "machine") -> dict[str, str]:
    """REPO -> COMMIT from a v2 machine sheet (zain's kits)."""
    wb = load_workbook(path, data_only=True)
    if sheet not in wb.sheetnames:
        return {}
    ws = wb[sheet]
    mh = header_map(ws)
    if "REPO" not in mh or "COMMIT" not in mh:
        return {}
    out = {}
    for r in range(2, ws.max_row + 1):
        k = ws.cell(r, column=mh["REPO"]).value
        if k:
            out[str(k).strip()] = str(ws.cell(r, column=mh["COMMIT"]).value or "").strip()
    return out


def norm(v) -> str:
    return str(v if v is not None else "").strip().lower()


def recode_yahya_arm1(raw) -> tuple[str, str]:
    """Yahya Arm-1 label -> (gate_answer, agreement).

    gate_answer is in the gate's vocabulary {yes,no,unclear,''} where yes = a
    DI mechanism was found (i.e. Yahya disagreed with the machine's S1).
    """
    v = norm(raw)
    if v == "":
        return "", "no answer"
    if v == "unclear":
        return "unclear", "unclear"
    if v in STRATEGY_LABELS:
        label = v.upper()
        if label == "S1":
            return "no", "agrees"
        return "yes", "disagrees"
    # unexpected token: pass through so the gate can hold
    return v, "unparsed"


def recode_yahya_arm2b(raw) -> tuple[str, str]:
    v = norm(raw)
    if v == "" or v == "-":
        return "no answer", "no answer"
    if v == "unclear":
        return "unclear", "unclear"
    if v in STRATEGY_LABELS:
        label = v.upper()
        return label, ("agrees" if label == "S2" else "disagrees")
    return str(raw).strip(), "unparsed"


# --------------------------------------------------------------------------
# Arm 1 -- AUDIT_80
# --------------------------------------------------------------------------

def build_arm1() -> tuple[list[dict], dict]:
    _, zrows = read_sheet(ZAIN / "AUDIT_80.xlsx", "audit")
    _, yrows = read_sheet(YAHYA / "Finished AUDIT_80.xlsx", "audit")
    zcm = machine_commits(ZAIN / "AUDIT_80.xlsx")

    z = {}
    for row in zrows:
        repo = row["REPO"]
        z[repo] = {
            "commit": zcm.get(repo, norm(row.get("COMMIT"))),
            "zain": norm(row.get(RATER1)),
            "what_kind": row.get("WHAT KIND (if yes)") or "",
            "note": row.get("NOTE") or "",
            "ast": str(row.get("AST_VERDICT") or "").strip(),
        }
    y = {}
    for row in yrows:
        repo = row["REPO"]
        y[repo] = {
            "commit": norm(row.get("COMMIT")),
            "yraw": row.get(RATER2),
            "note": row.get("NOTE") or "",
            "ast": str(row.get("AST_VERDICT") or "").strip(),
        }

    # rename reconciliation by pinned commit
    z_by_commit = {v["commit"]: k for k, v in z.items() if v["commit"]}
    y_by_commit = {v["commit"]: k for k, v in y.items() if v["commit"]}
    rename_map = []
    ledger = {}
    for zrepo, zv in z.items():
        yrepo = zrepo
        if yrepo not in y:
            yrepo = y_by_commit.get(zv["commit"], None)
            if yrepo and yrepo != zrepo:
                rename_map.append({"canonical": zrepo, "alias": yrepo,
                                   "commit": zv["commit"]})
        yv = y.get(yrepo, {}) if yrepo else {}
        ya, agree = recode_yahya_arm1(yv.get("yraw"))
        ledger[zrepo] = {
            "REPO": zrepo,
            "COMMIT": zv["commit"],
            RATER1: zv["zain"],
            RATER2: yv.get("yraw"),
            "Yahya recoded (DI found?)": ya,
            "Yahya vs parser": agree,
            "FINAL": consensus(zv["zain"], ya),
            "WHAT KIND (if yes)": zv["what_kind"],
            "NOTE": " | ".join(p for p in [zv["note"], yv.get("note") or ""] if p),
            "ALIAS USED": yrepo if yrepo and yrepo != zrepo else "",
        }
    # any yahya row not matched by commit/name
    unmatched = [r for r in y if r not in ledger and not
                 any(rename_map and m["alias"] == r for m in rename_map)]
    provenance = {"rename_map": rename_map, "yahya_unmatched": unmatched}
    return list(ledger.values()), provenance


def consensus(a, b):
    a, b = norm(a), norm(b)
    if not a or not b:
        return None
    return a if a == b else "DISAGREE"


def gate_estimators(rows: list[dict]) -> dict:
    total = len(rows)
    e1 = e2 = e3 = 0
    disagree = 0
    unparsed = []
    for r in rows:
        a = norm(r.get(RATER1))
        b = norm(r.get("Yahya recoded (DI found?)"))
        for who, val in ((RATER1, a), (RATER2, b)):
            if val not in ("yes", "no", "unclear", ""):
                unparsed.append({"repo": r["REPO"], "rater": who, "value": val})
        if a == "yes" and b == "yes":
            e1 += 1
        if a == "yes" or b == "yes":
            e2 += 1
        if a in ("yes", "unclear") or b in ("yes", "unclear"):
            e3 += 1
        if a and b and a != b:
            disagree += 1
    r1 = sum(1 for r in rows if norm(r.get(RATER1)))
    r2 = sum(1 for r in rows if norm(r.get("Yahya recoded (DI found?)")))
    complete = r1 == total and r2 == total
    if e3 >= 4:
        decision = "STOP"
    elif unparsed:
        decision = "HOLD — unrecognised answers present"
    elif not complete:
        decision = "HOLD — sheet incomplete; E3 can only rise"
    else:
        decision = "proceed"
    return {
        "rows_total": total, "rater1_filled": r1, "rater2_filled": r2,
        "sheet_complete": complete, "E1_consensus_yes": e1, "E2_union_yes": e2,
        "E3_conservative": e3, "disagreements": disagree,
        "gate_rule": "STOP if E3 >= 4", "decision": decision,
        "unparsed_answers": unparsed,
    }


# --------------------------------------------------------------------------
# Arm 2b -- S3S4_200
# --------------------------------------------------------------------------

def build_arm2b() -> tuple[list[dict], dict]:
    _, zrows = read_sheet(ZAIN / "S3S4_200.xlsx", "prevalence")
    _, yrows = read_sheet(YAHYA / "Completed S3S4_200.xlsx", "prevalence")
    zcm = machine_commits(ZAIN / "S3S4_200.xlsx")

    z = {row["REPO"]: {
        "commit": zcm.get(row["REPO"], norm(row.get("COMMIT"))),
        "zain": norm(row.get(RATER1)),
        "note": row.get("NOTE") or "",
    } for row in zrows}
    y = {row["REPO"]: {
        "commit": norm(row.get("COMMIT")),
        "yraw": row.get(RATER2),
        "note": row.get("NOTE") or "",
    } for row in yrows}

    y_by_commit = {v["commit"]: k for k, v in y.items() if v["commit"]}
    rename_map = []
    ledger = {}
    for zrepo, zv in z.items():
        yrepo = zrepo
        if yrepo not in y:
            yrepo = y_by_commit.get(zv["commit"], None)
            if yrepo and yrepo != zrepo:
                rename_map.append({"canonical": zrepo, "alias": yrepo,
                                   "commit": zv["commit"]})
        yv = y.get(yrepo, {}) if yrepo else {}
        ylab, agree = recode_yahya_arm2b(yv.get("yraw"))
        ledger[zrepo] = {
            "REPO": zrepo, "COMMIT": zv["commit"],
            RATER1: zv["zain"], RATER2: yv.get("yraw"),
            "Yahya recoded": ylab, "Yahya vs parser": agree,
            "FINAL": consensus(zv["zain"], ylab if ylab in ("S2", "S3", "S4") else ""),
            "NOTE": " | ".join(p for p in [zv["note"], yv.get("note") or ""] if p),
            "ALIAS USED": yrepo if yrepo and yrepo != zrepo else "",
        }
    return list(ledger.values()), {"rename_map": rename_map}


def arm2b_summary(rows: list[dict]) -> dict:
    import collections
    zcnt = collections.Counter(norm(r[RATER1]) for r in rows)
    ycnt = collections.Counter(r["Yahya recoded"] for r in rows)
    both = [(norm(r[RATER1]), r["Yahya recoded"]) for r in rows
            if norm(r[RATER1]) in ("s2", "s3", "s4", "unclear")
            and r["Yahya recoded"] in ("S2", "S3", "S4", "unclear")]
    exact = sum(1 for a, b in both if a.upper() == b)
    diffs = [{"repo": r["REPO"], "zain": norm(r[RATER1]),
              "yahya": r["Yahya recoded"]} for r in rows
             if norm(r[RATER1]) in ("s2", "s3", "s4", "unclear")
             and r["Yahya recoded"] in ("S2", "S3", "S4", "unclear")
             and norm(r[RATER1]).upper() != r["Yahya recoded"]]
    return {
        "rows": len(rows),
        "zain": dict(zcnt), "yahya": dict(ycnt),
        "both_answered": len(both), "exact_agreement": exact,
        "agreement_pct": round(100 * exact / len(both), 1) if both else None,
        "substantive_differences": diffs,
        "yahya_s4_claims": [r["REPO"] for r in rows if r["Yahya recoded"] == "S4"],
        "yahya_no_answer": sum(1 for r in rows if r["Yahya recoded"] == "no answer"),
        "zain_unclear": sum(1 for r in rows if norm(r[RATER1]) == "unclear"),
    }


# --------------------------------------------------------------------------
# Arm 2a -- S3S4_CANDIDATES (single rater, carried through to preserve rubric)
# --------------------------------------------------------------------------

def build_arm2a() -> list[dict]:
    _, rows = read_sheet(ZAIN / "S3S4_CANDIDATES.xlsx", "candidates")
    zcm = machine_commits(ZAIN / "S3S4_CANDIDATES.xlsx")
    out = []
    for row in rows:
        out.append({
            "REPO": row["REPO"],
            "COMMIT": zcm.get(row["REPO"], ""),
            "WHY FLAGGED": row.get("WHY FLAGGED") or "",
            "MECHANISM": row.get("MECHANISM") or "",
            "IS THIS DI?": row.get("IS THIS DI?") or "",
            "LIBRARY / MECHANISM NAME": row.get("LIBRARY / MECHANISM NAME") or "",
            "EVIDENCE (file:line)": row.get("EVIDENCE (file:line)") or "",
            "NOTE": row.get("NOTE") or "",
        })
    return out


# --------------------------------------------------------------------------
# Writer
# --------------------------------------------------------------------------

def write_sheet(name: str, fields: list[str], rows: list[dict]) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "merged"
    ws.append(fields)
    for c in range(1, len(fields) + 1):
        cell = ws.cell(row=1, column=c)
        cell.fill, cell.font = HDR_FILL, HDR_FONT
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    for row in rows:
        ws.append([row.get(f) for f in fields])
    for i, f in enumerate(fields, start=1):
        ws.column_dimensions[get_column_letter(i)].width = min(45, max(12, len(f) + 4))
    # highlight the recoded columns
    if "Yahya recoded (DI found?)" in fields:
        j = fields.index("Yahya recoded (DI found?)") + 1
        for r in range(2, ws.max_row + 1):
            ws.cell(row=r, column=j).fill = RECODE_FILL
    ws.freeze_panes = "A2"
    path = OUT / name
    wb.save(path)
    return path


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)

    arm1, p1 = build_arm1()
    gate = gate_estimators(arm1)
    f1 = ["REPO", "COMMIT", RATER1, RATER2, "Yahya recoded (DI found?)",
          "Yahya vs parser", "FINAL", "WHAT KIND (if yes)", "NOTE", "ALIAS USED"]
    write_sheet("AUDIT_80_MERGED.xlsx", f1, arm1)

    arm2b, p2 = build_arm2b()
    s2b = arm2b_summary(arm2b)
    f2 = ["REPO", "COMMIT", RATER1, "Yahya recoded", RATER2,
          "Yahya vs parser", "FINAL", "NOTE", "ALIAS USED"]
    write_sheet("S3S4_200_MERGED.xlsx", f2, arm2b)

    arm2a = build_arm2a()
    f2a = ["REPO", "COMMIT", "WHY FLAGGED", "MECHANISM", "IS THIS DI?",
           "LIBRARY / MECHANISM NAME", "EVIDENCE (file:line)", "NOTE"]
    write_sheet("S3S4_CANDIDATES_MERGED.xlsx", f2a, arm2a)

    provenance = {
        "note": "Yahya's strategy labels recoded as agreement with the AST "
                "parser: equal to AST_VERDICT = agrees (gate 'no'); any other "
                "label = disagrees (gate 'yes', DI found).",
        "sources": {
            "zain_arm1": "review_results/peer_review_kit_zain/AUDIT_80.xlsx",
            "zain_arm2b": "review_results/peer_review_kit_zain/S3S4_200.xlsx",
            "zain_arm2a": "review_results/peer_review_kit_zain/S3S4_CANDIDATES.xlsx",
            "yahya_arm1": "review_results/peer_review_kit_yahya/Finished AUDIT_80.xlsx",
            "yahya_arm2b": "review_results/peer_review_kit_yahya/Completed S3S4_200.xlsx",
        },
        "arm1_rename_map": p1["rename_map"],
        "arm1_yahya_unmatched": p1["yahya_unmatched"],
        "arm2b_rename_map": p2["rename_map"],
        "arm1_gate": gate,
        "arm2b_summary": s2b,
    }
    (OUT / "provenance.json").write_text(json.dumps(provenance, indent=2, default=str))

    print("wrote 3 merged ledgers + provenance.json in", OUT.relative_to(ROOT))
    print("\nARM 1 GATE (pre-registered; E3 conservative decides)")
    for k in ("rows_total", "rater1_filled", "rater2_filled", "E1_consensus_yes",
              "E2_union_yes", "E3_conservative", "disagreements", "decision"):
        print(f"  {k:20s} {gate[k]}")
    print("\nARM 1 rename reconciliation:")
    for m in p1["rename_map"]:
        print(f"  {m['canonical']}  <=  {m['alias']}  ({m['commit']})")
    print("\nARM 2b summary:")
    print(f"  both answered {s2b['both_answered']}  exact agreement "
          f"{s2b['exact_agreement']} ({s2b['agreement_pct']}%)")
    print(f"  Yahya S4 claims: {s2b['yahya_s4_claims']}")
    print(f"  substantive differences: {s2b['substantive_differences']}")


if __name__ == "__main__":
    main()
