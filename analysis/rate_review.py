"""analysis/rate_review.py — score the two rated arms.

Reads a finished workbook, reports inter-rater agreement, and for Arm 1
applies the gate that was fixed in docs/audit_preregistration.md before any
rating occurred.

    .venv/bin/python analysis/rate_review.py --arm1
    .venv/bin/python analysis/rate_review.py --arm2b
    .venv/bin/python analysis/rate_review.py --arm1 --arm2b

Handling notes that matter:

* `unclear` is a real answer, so it is never silently dropped. It is counted,
  reported, and excluded from the kappa base with the exclusion stated.
* DISAGREE in the FINAL column means the two raters differ on a row that
  matters; the script lists every one rather than only counting them.
* The Arm 1 gate is applied to the count of reconciled "yes" answers. Rows the
  raters disagreed on are reported separately and never resolved in the
  analyser's favour by default.
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "peer_review_kit"

# Column headers carry rater names (see analysis/build_review_workbooks.py).
# Falls back to the abstract A/B names so a pre-rename workbook still scores.
RATER_A = "Zain Ahmed Khan"
RATER_B = "Yahya Ahmed"

ARMS = {
    "arm1": {
        "file": KIT / "AUDIT_80.xlsx",
        "sheet": "audit",
        "options": ("yes", "no", "unclear"),
        "positive": "yes",
        "n": 80,
        # Arm 1 also carries Q2: the narrower "does it use FastAPI's OWN DI"
        # question in columns H/I. It is scored separately and is deliberately
        # NOT folded into the gate estimator above, because the two questions
        # have different denominators and different meanings: Q1 measures the
        # scanner's false-negative rate on the zero-DI cohort, while Q2 feeds
        # RQ2's strategy split. A Q1=yes / Q2=no row is a real finding (DI
        # present, but not native), not a contradiction to be resolved.
        "native_cols": ("H", "I"),
    },
    "arm2b": {
        "file": KIT / "S3S4_200.xlsx",
        "sheet": "prevalence",
        "options": ("S2", "S3", "S4", "unclear"),
        "positive": None,
        "n": 200,
    },
}

BANDS = [
    (0.81, "almost perfect"),
    (0.61, "substantial"),
    (0.41, "moderate"),
    (0.21, "fair"),
    (0.00, "slight"),
]
GATE = {0: 0.046, 1: 0.067, 2: 0.087, 3: 0.105, 4: 0.122}


def wilson_ci(x: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Two-sided Wilson score interval. Returns (lower, upper) as fractions."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = x / n
    d = 1 + z * z / n
    centre = p + z * z / (2 * n)
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (centre - margin) / d), (centre + margin) / d)


def wilson_upper(x: int, n: int, z: float = 1.96) -> float:
    return wilson_ci(x, n, z)[1]


def normal_cdf(z: float) -> float:
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def cohens_kappa(pairs: list[tuple[str, str]], options: tuple[str, ...]) -> dict:
    """Cohen's kappa over the observed label set (options minus 'unclear')."""
    n = len(pairs)
    labels = [o for o in options if o != "unclear"]
    idx = {l: i for i, l in enumerate(labels)}
    k = len(labels)
    obs = [[0] * k for _ in range(k)]
    for a, b in pairs:
        obs[idx[a]][idx[b]] += 1
    row = [sum(r) for r in obs]
    col = [sum(obs[i][j] for i in range(k)) for j in range(k)]
    agree = sum(obs[i][i] for i in range(k)) / n
    exp = sum(row[i] * col[i] for i in range(k)) / (n * n)
    kappa = (agree - exp) / (1 - exp) if exp < 1 else float("nan")
    se = math.sqrt(max(agree * (1 - agree), 1e-12) / n) if kappa == kappa else float("nan")
    z = kappa / se if se else float("nan")
    p = 2 * (1 - normal_cdf(abs(z))) if z == z else float("nan")
    band = next((label for lo, label in BANDS if kappa >= lo), "poor") if kappa == kappa else "?"
    return {
        "n": n, "agree": agree, "expected": exp, "kappa": kappa,
        "z": z, "p": p, "band": band, "labels": labels,
        "matrix": obs, "row": row, "col": col,
    }


def read(path: Path, sheet: str) -> list[dict]:
    wb = load_workbook(path)
    if sheet not in wb.sheetnames:
        raise SystemExit(f"{path.name} has no sheet {sheet!r} (has {wb.sheetnames})")
    ws = wb[sheet]
    hdr = [c.value for c in ws[1]]
    try:
        i_repo = hdr.index("REPO")
        i_a = hdr.index(RATER_A) if RATER_A in hdr else hdr.index("VERDICT_A")
        i_b = hdr.index(RATER_B) if RATER_B in hdr else hdr.index("VERDICT_B")
        # Report whatever the file actually calls them, not the constants.
        name_a, name_b = hdr[i_a], hdr[i_b]
    except ValueError:
        raise SystemExit(
            f"{path.name}/{sheet}: expected REPO plus the rater columns "
            f"{RATER_A!r} and {RATER_B!r} (or VERDICT_A/VERDICT_B). "
            f"Header is: {hdr}"
        )
    rows = []
    for r in range(2, ws.max_row + 1):
        repo = ws.cell(row=r, column=i_repo + 1).value
        if not repo:
            continue
        a = ws.cell(row=r, column=i_a + 1).value
        b = ws.cell(row=r, column=i_b + 1).value
        rows.append({
            "row": r, "repo": repo,
            "a": (a or "").strip() or None,
            "b": (b or "").strip() or None,
        })
    for r in rows:
        r["name_a"], r["name_b"] = name_a, name_b
    return rows


def report_native(
    path: Path, sheet: str, q1_rows: list[dict], col_a: str, col_b: str
) -> None:
    """Score Arm 1's Q2 columns: does the repo use FastAPI's OWN DI?

    Separate from the Q1 gate on purpose. Q1 and Q2 have different
    denominators and different meanings, and conflating them would either
    weaken the gate or bias RQ2's strategy split.
    """
    from openpyxl import load_workbook
    from openpyxl.utils import column_index_from_string

    ws = load_workbook(path)[sheet]
    hdr = [c.value for c in ws[1]]
    by_row = {r["row"]: r for r in q1_rows}
    ia, ib = column_index_from_string(col_a), column_index_from_string(col_b)

    labelled = [
        (r["row"], (ws.cell(row=r["row"], column=ia).value or "").strip() or None,
         (ws.cell(row=r["row"], column=ib).value or "").strip() or None)
        for r in q1_rows
    ]
    filled = [(row, a, b) for row, a, b in labelled if a or b]
    print(f"\n  --- ARM 1 Q2: FastAPI-native DI (cols {col_a}/{col_b}) ---")
    if not filled:
        print("  no Q2 ratings yet (these are optional; the Q1 gate is unaffected)")
        return

    pairs = [(a, b) for _, a, b in filled if a and b]
    print(f"  rows with any Q2 rating : {len(filled)}/{len(labelled)}")
    print(f"  rows rated by both      : {len(pairs)}")
    if not pairs:
        print("  no Q2 rows rated by both raters yet")
        return

    opts = ("yes", "no", "unclear")
    dis = [(row, a, b) for row, a, b in filled
           if a and b and a != b]
    native = [(row, a, b) for row, a, b in filled if a == b == "yes"]
    non_native = [(row, a, b) for row, a, b in filled if a == b == "no"]
    unclear = [(row, a, b) for row, a, b in filled
               if (a and "unclear" in a) or (b and "unclear" in b)]
    # The strategy-relevant case: DI of some kind, but not FastAPI-native.
    any_di_not_native = [
        (row, a, b) for row, a, b in filled
        if a and b and a == b and row in by_row
        and by_row[row]["a"] == by_row[row]["b"] == "yes" and a == "no"
    ]
    bad = sorted({v for _, a, b in filled for v in (a, b) if v and v not in opts})
    if bad:
        print(f"  UNEXPECTED Q2 VALUES (not in {list(opts)}): {bad}")

    print(f"  agreed 'yes' (FastAPI-native) : {len(native)}")
    print(f"  agreed 'no'                    : {len(non_native)}")
    print(f"  Q2 disagreements               : {len(dis)}")
    for row, a, b in dis[:20]:
        print(f"    row {row:<4} {by_row[row]['repo']:<44} {a} / {b}")
    if len(dis) > 20:
        print(f"    ... and {len(dis) - 20} more")
    print(f"  'unclear' by either rater      : {len(unclear)} "
          f"(excluded from kappa)")

    kbase = [(a, b) for a, b in pairs if a in opts and b in opts
             and "unclear" not in (a, b)]
    if kbase:
        kp = cohens_kappa(kbase, opts)
        print(f"  Cohen's kappa (Q2) : {kp['kappa']:.3f}  ({kp['band']})")

    n_native = len(native)
    n_denom = len([1 for _, a, b in filled if a and b and a == b]) or 1
    print(f"  native share of resolved rows : {n_native}/{n_denom} "
          f"({100 * n_native / n_denom:.1f}%)")
    if any_di_not_native:
        print(f"\n  DI but NOT FastAPI-native (Q1=yes, Q2=no): {len(any_di_not_native)}")
        for row, _, _ in any_di_not_native:
            print(f"    row {row:<4} {by_row[row]['repo']}")
        print("  These are the S3/S4-shaped cases RQ2 needs. They are not errors:")
        print("  a container library or a hand-rolled equivalent is a real strategy.")


def report(arm: str) -> None:
    cfg = ARMS[arm]
    if not cfg["file"].exists():
        raise SystemExit(f"missing {cfg['file']}")
    rows = read(cfg["file"], cfg["sheet"])
    opts = cfg["options"]
    print(f"\n{'=' * 68}\n{arm.upper()}   {cfg['file'].name}   {len(rows)} rows\n{'=' * 68}")

    blank_a = [r for r in rows if r["a"] is None]
    blank_b = [r for r in rows if r["b"] is None]
    if blank_a or blank_b:
        print(f"  INCOMPLETE: {len(blank_a)} rows missing {rows[0]['name_a']}, "
              f"{len(blank_b)} missing {rows[0]['name_b']}")
        print(f"  first missing rows: "
              f"{[r['row'] for r in (blank_a or blank_b)[:8]]}")
        print("  scoring what is filled in; rerun when both columns are complete.")

    bad = sorted({v for r in rows for v in (r["a"], r["b"])
                  if v is not None and v not in opts})
    if bad:
        print(f"  UNEXPECTED VALUES (not in {list(opts)}): {bad} — these rows are "
              f"excluded from the kappa base")

    only_a = [r for r in rows if r["a"] is not None and r["b"] is None]
    only_b = [r for r in rows if r["b"] is not None and r["a"] is None]
    for r in only_a:
        print(f"  row {r['row']}: A={r['a']} B=<blank>")
    for r in only_b:
        print(f"  row {r['row']}: A=<blank> B={r['b']}")

    pairs = [(r["a"], r["b"]) for r in rows if r["a"] and r["b"]]
    if not pairs:
        print("  no rows rated by both raters yet")
        # Still surface Q2 if a rater has started on it, so partial progress on
        # the narrower question is not invisible.
        na, nb = cfg.get("native_cols", (None, None))
        if na and nb:
            report_native(cfg["file"], cfg["sheet"], rows, na, nb)
        return
    disagree = [r for r in rows if r["a"] and r["b"] and r["a"] != r["b"]]
    unclear = [r for r in rows if r["a"] and r["b"] and "unclear" in (r["a"], r["b"])]

    print(f"\n  rows rated by both : {len(pairs)}")
    print(f"  exact agreement   : {len(pairs) - len(disagree)}/{len(pairs)} "
          f"({100 * (len(pairs) - len(disagree)) / len(pairs):.1f}%)")
    print(f"  disagreements     : {len(disagree)}")
    print(f"  'unclear' by either rater: {len(unclear)} "
          f"(excluded from kappa, reported here)")

    # The kappa base excludes 'unclear' and any value outside the declared
    # vocabulary. Both exclusions are counted and printed above.
    kappa_base = [(a, b) for a, b in pairs if a in opts and b in opts
                  and "unclear" not in (a, b)]
    kp = cohens_kappa(kappa_base, opts)
    print(f"\n  Cohen's kappa     : {kp['kappa']:.3f}  ({kp['band']})")
    print(f"  observed agreement: {kp['agree']:.3f}   chance: {kp['expected']:.3f}")
    print(f"  n={kp['n']}   z={kp['z']:.2f}   p={kp['p']:.2g}")

    print(f"\n  agreement matrix (rows = {rows[0]['name_a']}, cols = {rows[0]['name_b']})")
    labels = kp["labels"]
    print("      " + "".join(f"{l:>10}" for l in labels) + f"{'total':>10}")
    for i, l in enumerate(labels):
        print(f"  {l:<6}" + "".join(f"{kp['matrix'][i][j]:>10}" for j in range(len(labels)))
              + f"{kp['row'][i]:>10}")
    print(f"  {'total':<6}" + "".join(f"{c:>10}" for c in kp["col"]))

    if disagree:
        print(f"\n  disagreements ({len(disagree)}):")
        for r in disagree[:40]:
            print(f"    row {r['row']:<4} {r['repo']:<44} {r['name_a']}={r['a']:<8} {r['name_b']}={r['b']}")
        if len(disagree) > 40:
            print(f"    ... and {len(disagree) - 40} more")

    if cfg["positive"]:
        pos = cfg["positive"]
        agreed = [r for r in rows if r["a"] == r["b"] == pos]
        one = [r for r in rows if r["a"] != r["b"] and pos in (r["a"], r["b"])]
        unres = len(one)
        print(f"\n  --- ARM 1 GATE ---")
        print(f"  agreed '{pos}' (misses)   : {len(agreed)}")
        print(f"  disagreements involving '{pos}': {unres} "
              f"(unresolved — the gate is not applied to them automatically)")
        for r in one:
            print(f"    row {r['row']:<4} {r['repo']:<44} {r['name_a']}={r['a']:<8} {r['name_b']}={r['b']}")
        k = len(agreed)
        ub = wilson_upper(k, len(rows))
        print(f"\n  k = {k} of {len(rows)}   95% Wilson upper bound = {100 * ub:.1f}%")
        if unres:
            print("  GATE: cannot be applied until the above are adjudicated.")
        elif k >= 4:
            print("  GATE: >= 4 misses  ->  STOP. No headline number. Extend the extractor.")
        elif k >= 2:
            print("  GATE: 2-3 misses  ->  proceed, but report the zero-DI share as a RANGE.")
        else:
            print("  GATE: 0-1 misses  ->  proceed; the upper bound is reportable as it stands.")
        print(f"  reference bounds: " + "  ".join(
            f"{i}:{100 * v:.1f}%" for i, v in GATE.items()))

        # ---- Q2: FastAPI-native DI (Arm 1 only) -------------------------
        # Reported for RQ2's strategy split. It does NOT feed the gate above,
        # and it is not a subset count of Q1: a repo can be Q1=yes / Q2=no,
        # which is the interesting "uses DI, but not FastAPI's" case.
        na, nb = cfg.get("native_cols", (None, None))
        if na and nb:
            report_native(cfg["file"], cfg["sheet"], rows, na, nb)
    else:
        s3 = [r for r in rows if r["a"] == r["b"] == "S3"]
        s4 = [r for r in rows if r["a"] == r["b"] == "S4"]
        non = [r for r in rows if r["a"] == r["b"] and r["a"] in ("S3", "S4")]
        n = len([r for r in rows if r["a"] and r["b"] and "unclear" not in (r["a"], r["b"])])
        if n:
            k = len(non)
            lo, hi = wilson_ci(k, n)
            print(f"\n  --- ARM 2b PREVALENCE ---")
            print(f"  denominator (rows rated by both, no 'unclear') : {n}")
            print(f"  agreed S3 : {len(s3)}   agreed S4 : {len(s4)}")
            print(f"  S3 or S4  : {k}/{n} = {100 * k / n:.1f}%  "
                  f"95% Wilson CI [{100 * lo:.1f}%, {100 * hi:.1f}%]")
            if k:
                lo0, hi0 = wilson_ci(0, n)
                print(f"  zero-count bound: if the true count were 0, the 95% upper "
                      f"bound is {100 * hi0:.1f}%")


def main() -> None:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--arm1", action="store_true")
    g.add_argument("--arm2b", action="store_true")
    g.add_argument("--arm2a", action="store_true")
    a = ap.parse_args()
    if a.arm1:
        report("arm1")
    if a.arm2b:
        report("arm2b")
    if a.arm2a:
        p = KIT / "S3S4_CANDIDATES.xlsx"
        if not p.exists():
            raise SystemExit(f"missing {p}")
        ws = load_workbook(p)["candidates"]
        hdr = [c.value for c in ws[1]]
        i_is = hdr.index("IS THIS DI?") + 1
        i_m = hdr.index("MECHANISM") + 1
        rows = [r for r in range(2, ws.max_row + 1) if ws.cell(row=r, column=2).value]
        done = [r for r in rows if ws.cell(row=r, column=i_is).value]
        print(f"\nARM 2A   S3S4_CANDIDATES.xlsx   {len(done)}/{len(rows)} rows completed")
        if done:
            from collections import Counter
            mech = Counter(ws.cell(row=r, column=i_m).value or "(blank)" for r in done)
            isdi = Counter(ws.cell(row=r, column=i_is).value or "(blank)" for r in done)
            print("  MECHANISM:")
            for k, v in mech.most_common():
                print(f"    {v:>3}  {k}")
            print("  IS THIS DI?")
            for k, v in isdi.most_common():
                print(f"    {v:>3}  {k}")
            print("  (no kappa for this arm by design; it is rubric development)")


if __name__ == "__main__":
    main()
