#!/usr/bin/env python3
"""analysis/evaluate_s1s4_kit.py — evaluate the newly filled S1-S4 kit.

Compares the freshly filled `S1S4_280.xlsx` (Zain, column E) against:
  (a) Zain's *old* implied S-label (Arm 1 no->S1 / yes->S2, Arm 2b S2->S2),
  (b) Yahya's labels from review_results/merged/per_repo_labels.json,
  (c) the machine AST_VERDICT (v0.4 pinned, {S1,S2}).

Reports observed agreement, Cohen's kappa and Gwet's AC1 on the listwise
{ S1, S2, S3, S4 } universe, pooled and per arm, with bootstrap CIs.

Usage:
    .venv/bin/python analysis/evaluate_s1s4_kit.py
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "review_results" / "peer_review_kit_zain_new" / "S1S4_280.xlsx"
MERGED = ROOT / "review_results" / "merged" / "per_repo_labels.json"
OUTDIR = ROOT / "analysis" / "out"
SEED = 20260928
BOOT = 4000
S = ["S1", "S2", "S3", "S4"]
IDX = {s: i for i, s in enumerate(S)}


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
    return (po - pe) / (1 - pe)


def gwet_ac1(a, b, q) -> float:
    n = len(a)
    po = _po(a, b)
    pk = [(sum(1 for x in a if x == k) + sum(1 for y in b if y == k)) / (2 * n)
          for k in range(q)]
    pe = (1 / (q - 1)) * sum(p * (1 - p) for p in pk)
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
            vals.append(stat(aa, bb, q))
        except ZeroDivisionError:
            pass
    vals.sort()
    lo = vals[int(0.025 * len(vals))]
    hi = vals[int(0.975 * len(vals))]
    return round(lo, 4), round(hi, 4)


def load_kit():
    ws = load_workbook(KIT, data_only=True)["rate"]
    rows = []
    for r in range(2, ws.max_row + 1):
        rows.append({
            "arm": ws.cell(r, 2).value,
            "repo": ws.cell(r, 3).value,
            "zain": ws.cell(r, 5).value,
            "note": ws.cell(r, 6).value,
        })
    return rows


def old_implied(arm, zain_raw):
    if arm == "Arm 1":
        return {"no": "S1", "yes": "S2", "unclear": "unclear"}.get(zain_raw, "?")
    return {"S2": "S2", "unclear": "unclear"}.get(zain_raw, "?")


def norm(v):
    return None if v in (None, "", "-") else str(v).strip()


def report(name, pairs, q=4):
    a = [IDX[x] for x, _ in pairs]
    b = [IDX[y] for _, y in pairs]
    n = len(a)
    rng = random.Random(SEED)
    po = round(_po(a, b), 4)
    k = round(cohen_kappa(a, b, q), 4)
    ac1 = round(gwet_ac1(a, b, q), 4)
    kci = boot(a, b, q, cohen_kappa, rng)
    aci = boot(a, b, q, gwet_ac1, rng)
    print(f"\n{name}  (n={n})")
    print(f"  observed agreement po = {po:.4f}")
    print(f"  Cohen's kappa         = {k:.4f}  95% CI {kci}")
    print(f"  Gwet's AC1            = {ac1:.4f}  95% CI {aci}")
    return {"name": name, "n": n, "po": po, "kappa": k, "kappa_ci": kci,
            "ac1": ac1, "ac1_ci": aci}


def main() -> None:
    kit = load_kit()
    data = json.loads(MERGED.read_text())
    merged = data["rows"] if isinstance(data, dict) else data

    # align by (arm, repo, commit)
    mkey = {(r["arm"], r["repo_canonical"], r["commit"]): r for r in merged}
    rows = []
    for k in kit:
        m = mkey.get((k["arm"], k["repo"], None)) or next(
            (v for kk, v in mkey.items()
             if kk[0] == k["arm"] and kk[1] == k["repo"]), None)
        rows.append({**k, "merged": m})

    # (a) Zain-new vs Zain-old-implied
    same = sum(1 for r in rows if r["merged"]
               and norm(r["zain"]) == old_implied(r["arm"], r["merged"]["zain_raw"]))
    print("=" * 72)
    print("(a) Zain new S1-S4 vs Zain old implied S-label")
    print(f"    rows matching: {same}/{len(rows)}")

    # distributions
    from collections import Counter
    print(f"    Zain-new : {dict(Counter(norm(r['zain']) for r in rows))}")
    yall = Counter(norm(r['merged']['yahya_raw']) for r in rows if r['merged'])
    print(f"    Yahya    : {dict(yall)}")
    print(f"    machine  : {dict(Counter(r['merged']['ast_verdict'] for r in rows if r['merged']))}")

    # (b) Zain vs Yahya, listwise on {S1,S2,S3,S4}
    pairs_all = [(norm(r["zain"]), norm(r["merged"]["yahya_raw"]))
                 for r in rows if r["merged"]
                 and norm(r["zain"]) in IDX and norm(r["merged"]["yahya_raw"]) in IDX]
    results = [report("(b) Zain vs Yahya — pooled", pairs_all)]
    for arm in ("Arm 1", "Arm 2b"):
        p = [(norm(r["zain"]), norm(r["merged"]["yahya_raw"]))
             for r in rows if r["merged"] and r["arm"] == arm
             and norm(r["zain"]) in IDX and norm(r["merged"]["yahya_raw"]) in IDX]
        results.append(report(f"(b) Zain vs Yahya — {arm}", p))

    # (c) Zain vs machine (v0.4 {S1,S2})
    p = [(norm(r["zain"]), norm(r["merged"]["ast_verdict"]))
         for r in rows if r["merged"]
         and norm(r["zain"]) in IDX and norm(r["merged"]["ast_verdict"]) in IDX]
    results.append(report("(c) Zain vs machine AST_VERDICT (v0.4)", p))

    # disagreements detail
    print("\n" + "=" * 72)
    print("Zain vs Yahya disagreements (listwise):")
    nd = 0
    for r in rows:
        if not r["merged"]:
            continue
        z, y = norm(r["zain"]), norm(r["merged"]["yahya_raw"])
        if z in IDX and y in IDX and z != y:
            nd += 1
            if nd <= 40:
                print(f"    {r['arm']:6} {r['repo']:45} zain={z} yahya={y} ast={r['merged']['ast_verdict']}")
    print(f"    total disagreements: {nd}")

    OUTDIR.mkdir(parents=True, exist_ok=True)
    (OUTDIR / "s1s4_kit_eval.json").write_text(json.dumps(results, indent=2))
    print(f"\nwrote analysis/out/s1s4_kit_eval.json")


if __name__ == "__main__":
    main()
