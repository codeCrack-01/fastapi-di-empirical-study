#!/usr/bin/env python3
"""analysis/evaluate_s1s4_ai.py — the AI reviewer's independent S1-S4 pass,
filled as a rater, and the inter-rater agreement it produces.

The AI reviewer is the *code-based* scan in analysis/ai_review_scan.py: it reads
production source only and never looks at Yahya's labels, Zain's labels, or the
parser verdict. That independence is the point — nothing here is derived from a
human answer, so there is no circular path from the comparison target back into
the labels.

Deliverable 1: `review_results/peer_review_kit_ai/S1S4_280.xlsx` — a copy of the
   blank kit with the AI labels written into the reviewer column.
Deliverable 2: observed agreement (po), Cohen's kappa and Gwet's AC1, pooled and
   per arm, for
       (a) AI  vs Yahya     <- the new inter-rater number
       (b) AI  vs Zain      <- how closely the AI tracks the other human
       (c) Zain vs Yahya    <- the existing human-human number, recomputed here
       (d) AI  vs machine   <- the parser (v0.4 {S1,S2}) for context
   on the listwise universe {S1,S2,S3,S4} (non-verdicts dropped), with 4000x
   bootstrap CIs — the same statistics as analysis/evaluate_s1s4_kit.py, so the
   numbers sit in the same table.

Usage:
    .venv/bin/python analysis/evaluate_s1s4_ai.py
"""
from __future__ import annotations

import csv
import json
import random
import shutil
from collections import Counter
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
BLANK_KIT = ROOT / "review_results" / "peer_review_kit_zain" / "S1S4_280.xlsx"
ZAIN_KIT = ROOT / "review_results" / "peer_review_kit_zain_new" / "S1S4_280.xlsx"
AI_KIT_DIR = ROOT / "review_results" / "peer_review_kit_ai"
AI_KIT = AI_KIT_DIR / "S1S4_280.xlsx"
SCAN = ROOT / "analysis" / "out" / "ai_review_scan.csv"
MERGED = ROOT / "review_results" / "merged" / "per_repo_labels.json"
OUTDIR = ROOT / "analysis" / "out"
SEED = 20260928
BOOT = 4000
S = ["S1", "S2", "S3", "S4"]
IDX = {s: i for i, s in enumerate(S)}


# ------------------------------------------------------------------- statistics
def _po(a, b) -> float:
    return sum(1 for x, y in zip(a, b) if x == y) / len(a)


def cohen_kappa(a, b, q) -> float:
    n = len(a)
    conf = [[0] * q for _ in range(q)]
    for x, y in zip(a, b):
        conf[x][y] += 1
    po = sum(conf[i][i] for i in range(q)) / n
    row = [sum(conf[i]) / n for i in range(q)]
    col = [sum(conf[i][j] for i in range(q)) / n for j in range(q)]
    pe = sum(row[i] * col[i] for i in range(q))
    if abs(1 - pe) < 1e-12:
        return None
    return (po - pe) / (1 - pe)


def gwet_ac1(a, b, q) -> float:
    n = len(a)
    po = _po(a, b)
    pk = [(sum(1 for x in a if x == k) + sum(1 for y in b if y == k)) / (2 * n)
          for k in range(q)]
    pe = (1 / (q - 1)) * sum(p * (1 - p) for p in pk)
    if abs(1 - pe) < 1e-12:
        return None
    return (po - pe) / (1 - pe)


def boot(a, b, q, stat, rng, reps=BOOT):
    vals = []
    n = len(a)
    for _ in range(reps):
        idx = [rng.randrange(n) for _ in range(n)]
        aa = [a[i] for i in idx]
        bb = [b[i] for i in idx]
        if len(set(aa) | set(bb)) < 2:
            continue
        try:
            v = stat(aa, bb, q)
        except ZeroDivisionError:
            v = None
        if v is not None:
            vals.append(v)
    vals.sort()
    if not vals:
        return None
    lo = vals[int(0.025 * len(vals))]
    hi = vals[int(0.975 * len(vals))]
    return round(lo, 4), round(hi, 4)


def norm(v):
    return None if v in (None, "", "-") else str(v).strip()


def report(name, pairs, q=4, uni=None):
    uni = uni or S
    idx = {s: i for i, s in enumerate(uni)}
    q = len(uni)
    a = [idx[x] for x, _ in pairs]
    b = [idx[y] for _, y in pairs]
    n = len(a)
    rng = random.Random(SEED)
    po = round(_po(a, b), 4)
    k = cohen_kappa(a, b, q)
    ac1 = gwet_ac1(a, b, q)
    kci = boot(a, b, q, cohen_kappa, rng)
    aci = boot(a, b, q, gwet_ac1, rng)
    km = "undef" if k is None else f"{k:.4f}"
    am = "undef" if ac1 is None else f"{ac1:.4f}"
    print(f"\n{name}  (n={n})")
    print(f"  observed agreement po = {po:.4f}")
    print(f"  Cohen's kappa         = {km}  95% CI {kci}")
    print(f"  Gwet's AC1            = {am}  95% CI {aci}")
    return {"name": name, "n": n, "po": po,
            "kappa": None if k is None else round(k, 4), "kappa_ci": kci,
            "ac1": None if ac1 is None else round(ac1, 4), "ac1_ci": aci}


# ----------------------------------------------------------------------- fill
def load_rows():
    """Align kit (arm, repo) -> {zain, ai, yahya, ast}."""
    merged = json.loads(MERGED.read_text())["rows"]
    mk = {(r["arm"], r["repo_canonical"]): r for r in merged}
    scan = {(r["arm"], r["repo"]): r for r in
            csv.DictReader(SCAN.open())}

    zws = load_workbook(ZAIN_KIT, data_only=True)["rate"]
    zain = {}
    for r in range(2, zws.max_row + 1):
        zain[(zws.cell(r, 2).value, zws.cell(r, 3).value)] = norm(zws.cell(r, 5).value)

    bws = load_workbook(BLANK_KIT)["rate"]
    rows = []
    for r in range(2, bws.max_row + 1):
        arm, repo = bws.cell(r, 2).value, bws.cell(r, 3).value
        m = mk.get((arm, repo))
        sc = scan.get((arm, repo))
        rows.append({
            "row": r, "arm": arm, "repo": repo,
            "ai": norm(sc["ai_label"]) if sc else None,
            "zain": zain.get((arm, repo)),
            "yahya": norm(m["yahya_raw"]) if m else None,
            "ast": norm(m["ast_verdict"]) if m else None,
            "commit": m["commit"] if m else None,
        })
    return rows


def write_ai_kit(rows):
    AI_KIT_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(BLANK_KIT, AI_KIT)
    wb = load_workbook(AI_KIT)
    ws = wb["rate"]
    ws.cell(1, 5).value = "AI reviewer (code scan)"
    for r in rows:
        ws.cell(r["row"], 5).value = r["ai"]
        ws.cell(r["row"], 6).value = f"ai_review_scan; commit {r['commit']}"
    wb.save(AI_KIT)
    print(f"wrote {AI_KIT.relative_to(ROOT)}")


def main():
    rows = load_rows()
    write_ai_kit(rows)

    print("\nlabel distributions (280 kit rows):")
    print("  AI    :", dict(Counter(r["ai"] for r in rows)))
    print("  Zain  :", dict(Counter(r["zain"] for r in rows)))
    print("  Yahya :", dict(Counter(r["yahya"] for r in rows)))
    print("  parser:", dict(Counter(r["ast"] for r in rows)))

    def pairs(a, b, arm=None):
        return [(r[a], r[b]) for r in rows
                if (arm is None or r["arm"] == arm)
                and r[a] in IDX and r[b] in IDX]

    results = []
    for label, (a, b) in (("AI vs Yahya", ("ai", "yahya")),
                          ("AI vs Zain", ("ai", "zain")),
                          ("Zain vs Yahya", ("zain", "yahya")),
                          ("AI vs parser (v0.4)", ("ai", "ast"))):
        results.append(report(f"(a) {label} — pooled", pairs(a, b)))
        for arm in ("Arm 1", "Arm 2b"):
            results.append(report(f"(a) {label} — {arm}", pairs(a, b, arm)))

    # binary sensitivity: {none} = S1, {DI} = S2/S3/S4
    print("\n" + "=" * 72)
    print("binary sensitivity: {none}=S1 vs {DI}=S2/S3/S4")
    binp = {"S1": "none"}
    for k in ("S2", "S3", "S4"):
        binp[k] = "DI"

    def bpairs(a, b, arm=None):
        return [(binp[r[a]], binp[r[b]]) for r in rows
                if (arm is None or r["arm"] == arm) and r[a] in IDX and r[b] in IDX]

    BIN = ["none", "DI"]
    results.append(report("(b) AI vs Yahya — binary", bpairs("ai", "yahya"), uni=BIN))
    results.append(report("(b) AI vs Zain — binary", bpairs("ai", "zain"), uni=BIN))
    results.append(report("(b) Zain vs Yahya — binary", bpairs("zain", "yahya"), uni=BIN))

    # disagreement detail: AI vs Yahya
    print("\n" + "=" * 72)
    print("AI vs Yahya disagreements (listwise):")
    nd = 0
    for r in rows:
        if r["ai"] in IDX and r["yahya"] in IDX and r["ai"] != r["yahya"]:
            nd += 1
            if nd <= 60:
                print(f"  {r['arm']:6} {r['repo']:46} ai={r['ai']} yahya={r['yahya']} zain={r['zain']} ast={r['ast']}")
    print(f"  total: {nd}")

    OUTDIR.mkdir(parents=True, exist_ok=True)
    (OUTDIR / "s1s4_ai_interrater.json").write_text(json.dumps({
        "universe": S, "seed": SEED, "bootstrap": BOOT,
        "source": "analysis/ai_review_scan.py (code-only, independent)",
        "ai_distribution": dict(Counter(r["ai"] for r in rows)),
        "tables": results,
    }, indent=2))
    print(f"\nwrote analysis/out/s1s4_ai_interrater.json")


if __name__ == "__main__":
    main()
