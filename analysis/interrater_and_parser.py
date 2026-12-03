#!/usr/bin/env python3
"""analysis/interrater_and_parser.py — human agreement AND parser agreement, separately.

Counts first, statistics second. Every number is computed from the actual
per-repository labels read out of the returned workbooks (joined on the pinned
COMMIT so renamed repositories still line up), not from any rounded percentage.

Design notes
------------
* Raw labels are read verbatim. Yahya's Arm-1 answers are S1/S2, which are NOT
  the registered Arm-1 vocabulary (yes/no/unclear). We therefore report the
  literal cross-tabulation and, separately, an ALIGNED table under the one
  mapping that is defensible (S1 -> no, S2 -> yes). The alignment is labelled
  as an assumption everywhere.
* Cohen's kappa and Gwet's AC1 require a common category universe for both
  raters; a category one rater never uses is still legal (empty column). Tables
  that mix two different universes are reported as counts only.
* The AST parser label is the machine AST_VERDICT. It is constant within each
  arm by construction (Arm 1 = all S1, Arm 2b = all S2). There is no
  adjudicated human reference, so no accuracy is computed.
"""
from __future__ import annotations

import json
import random
from collections import Counter
from pathlib import Path

from openpyxl import load_workbook, Workbook

ROOT = Path(__file__).resolve().parents[1]
KIT_Z = ROOT / "review_results" / "peer_review_kit_zain"
KIT_Y = ROOT / "review_results" / "peer_review_kit_yahya"
MERGED = ROOT / "review_results" / "merged"
MERGED.mkdir(parents=True, exist_ok=True)

SEED = 20260928
BOOT = 4000
RNG = random.Random(SEED)


# --------------------------------------------------------------------------- IO
def sheet(path: Path, name: str):
    ws = load_workbook(path, data_only=True)[name]
    hdr = [str(ws.cell(1, c).value).strip() if ws.cell(1, c).value is not None else ""
           for c in range(1, ws.max_column + 1)]
    rows = []
    for r in range(2, ws.max_row + 1):
        rows.append({h: ws.cell(r, c).value for c, h in enumerate(hdr, start=1) if h})
    return rows


def get(rows, repo_col, val_col):
    out = {}
    for r in rows:
        repo = r.get(repo_col)
        if repo is None:
            continue
        out[str(repo).strip()] = r.get(val_col)
    return out


def norm(v):
    if v is None:
        return None
    s = str(v).strip()
    return s if s != "" else None


# ------------------------------------------------------------------ build frame
def build_arm(arm: str, zain_file, zain_audit_sheet, zain_col,
              yahya_file, yahya_audit_sheet, yahya_col,
              zain_machine_sheet, yahya_commit_sheet=None):
    """Return ordered list of per-repo records joined on COMMIT."""
    za = sheet(KIT_Z / zain_file, zain_audit_sheet)
    zm = sheet(KIT_Z / zain_file, zain_machine_sheet)
    ya = sheet(KIT_Y / yahya_file, yahya_audit_sheet)

    z_lab = get(za, "REPO", zain_col)
    y_lab = get(ya, "REPO", yahya_col)
    z_commit = get(zm, "REPO", "COMMIT")
    z_verdict = get(zm, "REPO", "AST_VERDICT")
    y_commit = get(ya, "REPO", "COMMIT") if any("COMMIT" in r for r in ya) else {}
    y_verdict = get(ya, "REPO", "AST_VERDICT") if any("AST_VERDICT" in r for r in ya) else {}

    recs = {}
    order = []
    for r in zm:  # iterate in the registered (Zain kit) order
        repo = str(r["REPO"]).strip()
        commit = str(r["COMMIT"]).strip()
        rec = {
            "arm": arm, "repo_canonical": repo, "commit": commit,
            "ast_verdict": norm(r.get("AST_VERDICT")),
            "zain_raw": norm(z_lab.get(repo)),
            "yahya_raw": None, "yahya_repo": None, "alias": None,
        }
        recs[commit] = rec
        order.append(commit)

    # attach Yahya by commit
    for r in ya:
        repo = str(r["REPO"]).strip()
        commit = norm(r.get("COMMIT"))
        if commit is None:
            continue
        rec = recs.get(commit)
        if rec is None:
            continue
        rec["yahya_raw"] = norm(y_lab.get(repo))
        rec["yahya_repo"] = repo
        if repo != rec["repo_canonical"]:
            rec["alias"] = repo
    return [recs[c] for c in order]


record_arms = {
    "Arm 1": build_arm(
        "Arm 1", "AUDIT_80.xlsx", "audit", "Zain Ahmed Khan",
        "Finished AUDIT_80.xlsx", "audit", "Yahya Ahmed",
        "machine"),
    "Arm 2b": build_arm(
        "Arm 2b", "S3S4_200.xlsx", "prevalence", "Zain Ahmed Khan",
        "Completed S3S4_200.xlsx", "prevalence", "Yahya Ahmed",
        "machine"),
}


# ------------------------------------------------------------------- statistics
def po_from_conf(conf):
    n = sum(sum(r) for r in conf)
    diag = sum(conf[i][i] for i in range(len(conf)))
    return diag, diag / n, n


def cohen_kappa(conf):
    n = sum(sum(r) for r in conf)
    q = len(conf)
    po = sum(conf[i][i] for i in range(q)) / n
    row = [sum(conf[i]) / n for i in range(q)]
    col = [sum(conf[i][j] for i in range(q)) / n for j in range(q)]
    pe = sum(row[i] * col[i] for i in range(q))
    return (po - pe) / (1 - pe), pe


def gwet_ac1(conf):
    n = sum(sum(r) for r in conf)
    q = len(conf)
    po = sum(conf[i][i] for i in range(q)) / n
    pk = [(sum(conf[i][k] for i in range(q)) + sum(conf[k][j] for j in range(q))) / (2 * n)
          for k in range(q)]
    pe = (1 / (q - 1)) * sum(p * (1 - p) for p in pk)
    return (po - pe) / (1 - pe), pe


def conf_matrix(pairs, cats):
    """pairs are ALREADY mapped onto the common universe `cats`."""
    idx = {c: i for i, c in enumerate(cats)}
    conf = [[0] * len(cats) for _ in cats]
    for a, b in pairs:
        conf[idx[a]][idx[b]] += 1
    return conf


def pairs_listwise(recs, zmap, ymap):
    """(Zain cat, Yahya cat) where BOTH map to the common universe."""
    out = []
    for r in recs:
        a, b = zmap(r["zain_raw"]), ymap(r["yahya_raw"])
        if a is not None and b is not None:
            out.append((a, b))
    return out


def bootstrap(pairs, cats, reps=BOOT):
    n = len(pairs)
    ks, a1s, skipped = [], [], 0
    for _ in range(reps):
        samp = [pairs[RNG.randrange(n)] for _ in range(n)]
        conf = conf_matrix(samp, cats)
        try:
            k, _ = cohen_kappa(conf)
            a1, _ = gwet_ac1(conf)
        except ZeroDivisionError:
            skipped += 1
            continue
        ks.append(k); a1s.append(a1)
    ks.sort(); a1s.sort()
    pct = lambda v, p: v[min(len(v) - 1, max(0, int(p * len(v))))]
    return {
        "kappa_95CI": [round(pct(ks, 0.025), 4), round(pct(ks, 0.975), 4)],
        "ac1_95CI": [round(pct(a1s, 0.025), 4), round(pct(a1s, 0.975), 4)],
        "degenerate_resamples_skipped": skipped,
    }


def summarize(name, recs, cats, zmap, ymap, note=""):
    pairs = pairs_listwise(recs, zmap, ymap)
    conf = conf_matrix(pairs, cats)
    n = sum(sum(r) for r in conf)
    diag, po, _ = po_from_conf(conf)
    k, kpe = cohen_kappa(conf)
    a1, ape = gwet_ac1(conf)
    boot = bootstrap(pairs, cats)
    row_m = [sum(conf[i]) for i in range(len(cats))]
    col_m = [sum(conf[i][j] for i in range(len(cats))) for j in range(len(cats))]
    res = {
        "name": name, "note": note, "categories": cats,
        "conf": conf, "row_marginals": dict(zip(cats, row_m)),
        "col_marginals": dict(zip(cats, col_m)),
        "n": n, "exact_agreements": diag, "po": round(po, 4),
        "kappa": round(k, 4), "kappa_pe": round(kpe, 4),
        "ac1": round(a1, 4), "ac1_pe": round(ape, 4),
        **boot,
    }
    print(f"\n--- {name}  (n={n}, agreements={diag}) {note}")
    print("    conf (rows=Zain):", conf, "cats", cats)
    print(f"    po={po:.4f}  kappa={k:.4f} (pe={kpe:.4f})  AC1={a1:.4f} (pe={ape:.4f})")
    print(f"    kappa 95%CI {res['kappa_95CI']}  AC1 95%CI {res['ac1_95CI']}"
          f"  (skipped {res['degenerate_resamples_skipped']})")
    return res


# ------------------------------------------------------------- per-arm analyses
results = {"seed": SEED, "bootstrap_resamples": BOOT, "arms": {}}

# ============================ ARM 1 (registered Q: any DI? yes/no/unclear) =====
a1 = record_arms["Arm 1"]
print("=" * 78)
print("ARM 1 — raw label counts")
print("  Zain :", dict(Counter([r["zain_raw"] for r in a1])))
print("  Yahya:", dict(Counter([r["yahya_raw"] for r in a1])))
print("  parser AST_VERDICT:", dict(Counter([r["ast_verdict"] for r in a1])))
print("  renames:", [(r['repo_canonical'], r['alias']) for r in a1 if r["alias"]])

# literal cross-tab (Zain {yes,no,unclear} x Yahya {S2,S1,None})
lit = Counter((r["zain_raw"], r["yahya_raw"]) for r in a1)
print("  literal cross-tab (Zain, Yahya):", dict(lit))

z1 = lambda v: {"yes": "yes", "no": "no", "unclear": "unclear"}.get(v)
y1_align = lambda v: {"S1": "no", "S2": "yes"}.get(v)   # ASSUMPTION
y1_only_s1 = lambda v: {"S1": "no", "S2": "yes"}.get(v)

res_arm1 = {}
res_arm1["A1_ternary_aligned"] = summarize(
    "Arm 1 — 3-cat {no, unclear, yes} (Yahya S1->no, S2->yes)",
    a1, ["no", "unclear", "yes"], z1, y1_align,
    note="[alignment ASSUMED: Yahya did not use the registered vocabulary]")
res_arm1["A1_binary_drop_unclear"] = summarize(
    "Arm 1 — binary {none, DI}; 'unclear' dropped",
    a1, ["no", "yes"],
    lambda v: {"yes": "yes", "no": "no"}.get(v), y1_align,
    note="[unclear excluded]")
res_arm1["A1_binary_unclear_as_DI"] = summarize(
    "Arm 1 — binary {none, DI}; Zain 'unclear' charged as DI (gate rule)",
    a1, ["no", "yes"],
    lambda v: {"yes": "yes", "no": "no", "unclear": "yes"}.get(v), y1_align,
    note="[sensitivity: unclear -> DI]")

# ============================ ARM 2b (registered Q: S2/S3/S4/unclear) =========
ab = record_arms["Arm 2b"]
print("\n" + "=" * 78)
print("ARM 2b — raw label counts")
print("  Zain :", dict(Counter([r["zain_raw"] for r in ab])))
print("  Yahya:", dict(Counter([r["yahya_raw"] for r in ab])))
print("  parser AST_VERDICT:", dict(Counter([r["ast_verdict"] for r in ab])))
print("  renames:", [(r['repo_canonical'], r['alias']) for r in ab if r["alias"]])
print("  literal cross-tab (Zain, Yahya):",
      dict(Counter((r["zain_raw"], r["yahya_raw"]) for r in ab)))

zb = lambda v: v if v in ("S2", "S3", "S4", "unclear") else None
yb = lambda v: v if v in ("S2", "S3", "S4", "unclear") else None
res_arm2b = {}
res_arm2b["B_4cat"] = summarize(
    "Arm 2b — 4-cat {S2, S3, S4, unclear} (none used)", ab,
    ["S2", "S3", "S4", "unclear"], zb, yb)
res_arm2b["B_3cat"] = summarize(
    "Arm 2b — 3-cat {S2, S3/S4, unclear}", ab, ["S2", "S3/S4", "unclear"],
    lambda v: ("S2" if v == "S2" else "S3/S4") if v in ("S2", "S3", "S4") else (v if v == "unclear" else None),
    lambda v: ("S2" if v == "S2" else "S3/S4") if v in ("S2", "S3", "S4") else (v if v == "unclear" else None))
res_arm2b["B_binary_drop_unclear"] = summarize(
    "Arm 2b — binary {S2, S3/S4}; 'unclear' and '-' dropped",
    ab, ["S2", "S3/S4"],
    lambda v: ("S2" if v == "S2" else "S3/S4") if v in ("S2", "S3", "S4") else None,
    lambda v: ("S2" if v == "S2" else "S3/S4") if v in ("S2", "S3", "S4") else None)

results["arms"]["Arm 1"] = res_arm1
results["arms"]["Arm 2b"] = res_arm2b

# --------------------------------------------------- parser "agreement" (no ref)
def parser_agreement(recs, zmap, ymap, parser_to_cat):
    out = {"zain_vs_parser": Counter(), "yahya_vs_parser": Counter()}
    for r in recs:
        p = parser_to_cat(r["ast_verdict"])
        z, y = zmap(r["zain_raw"]), ymap(r["yahya_raw"])
        if p is not None and z is not None:
            out["zain_vs_parser"]["agree" if z == p else "disagree"] += 1
        if p is not None and y is not None:
            out["yahya_vs_parser"]["agree" if y == p else "disagree"] += 1
    return {k: dict(v) for k, v in out.items()}

parse_a1 = parser_agreement(a1, z1, y1_align, lambda v: "no" if v == "S1" else None)
parse_ab = parser_agreement(
    ab, lambda v: v if v in ("S2", "S3", "S4", "unclear") else None, yb,
    lambda v: "S2" if v == "S2" else None)
results["parser_vs_rater"] = {"Arm 1": parse_a1, "Arm 2b": parse_ab}
print("\nParser vs rater (DESCRIPTIVE ONLY — no adjudicated reference):")
print("  Arm 1:", parse_a1)
print("  Arm 2b:", parse_ab)

# --------------------------------------------------------------- write artifacts
# per-repo table
allrecs = [("Arm 1", a1), ("Arm 2b", ab)]
wb = Workbook(); ws = wb.active; ws.title = "per_repo"
ws.append(["arm", "repo_canonical", "repo_as_rated_by_yahya", "commit",
           "AST_VERDICT", "Zain_raw", "Yahya_raw", "alias_used"])
for arm, recs in allrecs:
    for r in recs:
        ws.append([arm, r["repo_canonical"], r["yahya_repo"], r["commit"],
                   r["ast_verdict"], r["zain_raw"], r["yahya_raw"],
                   r["alias"] or ""])
wb.save(MERGED / "per_repo_labels.xlsx")
(MERGED / "per_repo_labels.json").write_text(json.dumps(
    {"rows": [r for _, recs in allrecs for r in recs]}, indent=2))
(MERGED / "interrater_and_parser.json").write_text(json.dumps(results, indent=2))
print("\nwrote review_results/merged/{per_repo_labels.xlsx,per_repo_labels.json,interrater_and_parser.json}")


# ----------------------------------------------------------------- gate recount
def gate_count(recs):
    E1 = sum(1 for r in recs if r["zain_raw"] == "yes" and r["yahya_raw"] == "S2")
    E2 = sum(1 for r in recs if r["zain_raw"] == "yes" or r["yahya_raw"] == "S2")
    E3 = sum(1 for r in recs if r["zain_raw"] in ("yes", "unclear") or r["yahya_raw"] == "S2")
    return {"E1_consensus_yes": E1, "E2_union_yes": E2, "E3_conservative": E3}
print("\nGate recount (Arm 1):", gate_count(a1))
