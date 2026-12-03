#!/usr/bin/env python3
"""analysis/interrater_agreement.py — Cohen's kappa and Gwet's AC1.

Reads the merged ledgers (review_results/merged/) produced by
analysis/merge_peer_review.py and reports inter-rater agreement under the
codings each arm's protocol actually defines. Yahya's strategy labels have
already been recoded to agreement with the AST parser (see the merge tool).

For each coding we report n (listwise), observed agreement po, Cohen's kappa
and Gwet's AC1, with 95% bootstrap CIs (fixed seed).
"""
from __future__ import annotations

import json
import random
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
MERGED = ROOT / "review_results" / "merged"
SEED = 20260928
BOOT = 4000


def read(path: Path, sheet="merged") -> list[dict]:
    ws = load_workbook(path, data_only=True)[sheet]
    hdr = [str(c.value).strip() for c in ws[1]]
    rows = []
    for r in range(2, ws.max_row + 1):
        row = {}
        for j, h in enumerate(hdr, start=1):
            row[h] = ws.cell(r, column=j).value
        if row.get("REPO"):
            rows.append(row)
    return rows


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


def bootstrap_ci(a, b, q, stat, rng, reps=BOOT):
    n = len(a)
    vals = []
    for _ in range(reps):
        idx = [rng.randrange(n) for _ in range(n)]
        aa = [a[i] for i in idx]
        bb = [b[i] for i in idx]
        try:
            vals.append(stat(aa, bb, q))
        except ZeroDivisionError:
            continue
    vals.sort()
    lo = vals[int(0.025 * len(vals))]
    hi = vals[int(0.975 * len(vals)) - 1]
    return lo, hi


def report(name, pairs, labels) -> dict:
    """pairs: list of (catA, catB) already mapped to label strings."""
    q = len(labels)
    idx = {lab: i for i, lab in enumerate(labels)}
    a = [idx[x] for x, _ in pairs]
    b = [idx[y] for _, y in pairs]
    rng = random.Random(SEED)
    po = _po(a, b)
    k = cohen_kappa(a, b, q)
    a1 = gwet_ac1(a, b, q)
    klo, khi = bootstrap_ci(a, b, q, cohen_kappa, rng)
    alo, ahi = bootstrap_ci(a, b, q, gwet_ac1, rng)
    out = {
        "coding": name, "categories": labels, "n_ratings": len(pairs),
        "observed_agreement": round(po, 4),
        "cohen_kappa": round(k, 4), "cohen_kappa_95CI": [round(klo, 4), round(khi, 4)],
        "gwet_ac1": round(a1, 4), "gwet_ac1_95CI": [round(alo, 4), round(ahi, 4)],
    }
    print(f"\n{name}")
    print(f"  categories       {labels}")
    print(f"  n (listwise)     {out['n_ratings']}")
    print(f"  observed agree   {out['observed_agreement']:.3f}")
    print(f"  Cohen's kappa    {out['cohen_kappa']:.3f}  95% CI {out['cohen_kappa_95CI']}")
    print(f"  Gwet's AC1       {out['gwet_ac1']:.3f}  95% CI {out['gwet_ac1_95CI']}")
    return out


def main() -> None:
    results = []

    # ---------------- Arm 1 ----------------
    arm1 = read(MERGED / "AUDIT_80_MERGED.xlsx")
    z = lambda r: str(r.get("Zain Ahmed Khan") or "").strip().lower()
    y = lambda r: str(r.get("Yahya recoded (DI found?)") or "").strip().lower()

    # (1) 3-category {no, unclear, yes}, listwise (drop Yahya's 1 blank)
    pairs = [(z(r), y(r)) for r in arm1 if y(r) in ("yes", "no", "unclear")]
    pairs3 = [(x, yy) for x, yy in pairs if x in ("yes", "no", "unclear") and yy in ("yes", "no", "unclear")]
    results.append(report("Arm 1 — 3-category {no, unclear, yes}, listwise",
                          pairs3, ["no", "unclear", "yes"]))

    # (2) binary DI vs none, 'unclear' dropped from both
    binpairs = [(x, yy) for x, yy in pairs if x in ("yes", "no") and yy in ("yes", "no")]
    results.append(report("Arm 1 — binary {none, DI}, 'unclear' excluded",
                          binpairs, ["no", "yes"]))

    # (3) binary, Zain's 'unclear' charged as DI (pre-registered conservative rule)
    def zbin(v):
        return "yes" if v in ("yes", "unclear") else ("no" if v == "no" else None)
    cons = [(zbin(z(r)), y(r)) for r in arm1 if y(r) in ("yes", "no", "unclear")]
    cons = [(x, yy) for x, yy in cons if x in ("yes", "no") and yy in ("yes", "no")]
    results.append(report("Arm 1 — binary {none, DI}, Zain 'unclear' charged as DI",
                          cons, ["no", "yes"]))

    # ---------------- Arm 2b -----------------
    arm2b = read(MERGED / "S3S4_200_MERGED.xlsx")
    z2 = lambda r: str(r.get("Zain Ahmed Khan") or "").strip().lower()
    y2 = lambda r: str(r.get("Yahya recoded") or "").strip()

    # (4) 3-category {S2, S3/S4, unclear}, listwise
    def cat_y(v):
        v = v.strip()
        if v in ("S2", "S3", "S4"):
            return "S2" if v == "S2" else "S3/S4"
        if v == "unclear":
            return "unclear"
        return None
    def cat_z(v):
        if v in ("s2", "s3", "s4"):
            return "S2" if v == "s2" else "S3/S4"
        if v == "unclear":
            return "unclear"
        return None
    p = [(cat_z(z2(r)), cat_y(y2(r))) for r in arm2b]
    p = [(x, yy) for x, yy in p if x and yy]
    results.append(report("Arm 2b — 3-category {S2, S3/S4, unclear}, listwise",
                          p, ["S2", "S3/S4", "unclear"]))

    # (5) binary {framework-native S2, non-framework S3/S4}, 'unclear' excluded
    p2 = [(x, yy) for x, yy in p if "unclear" not in (x, yy)]
    results.append(report("Arm 2b — binary {S2, S3/S4}, 'unclear' excluded",
                          p2, ["S2", "S3/S4"]))

    # (6) 4-category {S2, S3, S4, unclear}, listwise
    def c4(v, up):
        v = v.strip()
        if up:
            v = v.upper()
        if v in ("S2", "S3", "S4", "UNCLEAR"):
            return v if v != "UNCLEAR" else "unclear"
        return None
    p4 = [(c4(z2(r), True), c4(y2(r), False)) for r in arm2b]
    p4 = [(x, yy) for x, yy in p4 if x and yy]
    results.append(report("Arm 2b — 4-category {S2, S3, S4, unclear}, listwise",
                          p4, ["S2", "S3", "S4", "unclear"]))

    out = {
        "method": "Cohen's kappa and Gwet's AC1 on listwise-complete pairs; "
                  "Yahya's strategy labels recoded to parser agreement per "
                  "analysis/merge_peer_review.py.",
        "bootstrap_reps": BOOT, "seed": SEED,
        "results": results,
    }
    (MERGED / "interrater_agreement.json").write_text(
        json.dumps(out, indent=2))
    print("\nwrote", (MERGED / "interrater_agreement.json").relative_to(ROOT))


if __name__ == "__main__":
    main()
