#!/usr/bin/env python3
"""analysis/recompute_agreement.py

Clean, counts-first recomputation of (a) human-human and (b) human-parser
agreement. Supersedes the earlier "aligned 3-cat" table, which mixed two
different label universes (Zain yes/no/unclear with Yahya S1/S2).

Rules applied here
------------------
* Raw answers are read verbatim from the returned workbooks and harmonised onto
  ONE strategy universe {S1,S2,S3,S4}. Non-verdicts ("unclear", "-", blank,
  repository unavailable) are DROPPED as missing, never charged as a category.
* Zain Arm 1 answered the registered question (any DI mechanism?): "no" -> S1,
  "yes" -> S2 (his "WHAT KIND" = "DI framework" and the note records Depends the
  scanner missed). "unclear" -> missing.
* Yahya answered with strategy labels directly: S1/S2 (Arm 1), S2/S4 (Arm 2b).
* "except S3, override with my verdict": neither human ever emitted S3, so for
  human-human the rule is a no-op. For the parser comparison we build a
  corrected parser label: wherever the parser says S3, substitute ZAIN's
  verdict (his call is authoritative for S3). Both the raw and the corrected
  parser comparison are reported.

Statistics
----------
* po  = raw (exact) agreement.
* kappa = Cohen's unweighted kappa. Reported as None when pe == 1 (a constant
  rater makes chance agreement 1, so kappa is undefined -- the prevalence
  paradox, not a bug).
* AC1 = Gwet's first-order agreement coefficient, pe built from the average
  marginals with q = size of the declared universe.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "extractor"))
from models import RepoReport  # noqa: E402
from verdict import classify_report  # noqa: E402

MERGED = ROOT / "review_results" / "merged"
OUT = ROOT / "analysis" / "out" / "agreement_recompute.json"


# ------------------------------------------------------------------ harmonise
def zain_cat(arm, raw):
    if arm == "Arm 1":
        return {"no": "S1", "yes": "S2"}.get(raw)      # unclear -> missing
    return raw if raw in ("S1", "S2", "S3", "S4") else None


def yahya_cat(raw):
    return raw if raw in ("S1", "S2", "S3", "S4") else None


def binary(cat):
    if cat is None:
        return None
    return "none" if cat == "S1" else "DI"


# ------------------------------------------------------------------ statistics
def conf_matrix(pairs, cats):
    idx = {c: i for i, c in enumerate(cats)}
    m = [[0] * len(cats) for _ in cats]
    for a, b in pairs:
        m[idx[a]][idx[b]] += 1
    return m


def cohen_kappa(m):
    n = sum(sum(r) for r in m)
    q = len(m)
    po = sum(m[i][i] for i in range(q)) / n
    row = [sum(m[i]) / n for i in range(q)]
    col = [sum(m[i][j] for i in range(q)) / n for j in range(q)]
    pe = sum(row[i] * col[i] for i in range(q))
    kappa = None if abs(1 - pe) < 1e-12 else (po - pe) / (1 - pe)
    return po, kappa, pe


def gwet_ac1(m):
    n = sum(sum(r) for r in m)
    q = len(m)
    po = sum(m[i][i] for i in range(q)) / n
    pk = [(sum(m[i][k] for i in range(q)) + sum(m[k][j] for j in range(q))) / (2 * n)
          for k in range(q)]
    pe = (1 / (q - 1)) * sum(p * (1 - p) for p in pk)
    ac1 = None if abs(1 - pe) < 1e-12 else (po - pe) / (1 - pe)
    return po, ac1, pe


def table(name, pairs, cats, note=""):
    n = len(pairs)
    m = conf_matrix(pairs, cats)
    po, kappa, kpe = cohen_kappa(m)
    _, ac1, ape = gwet_ac1(m)
    diag = sum(m[i][i] for i in range(len(cats)))
    print(f"\n{name}")
    print(f"  pairs={n}  exact={diag}  po={po:.4f}")
    print(f"  Cohen kappa = {('undef(pe=1)' if kappa is None else f'{kappa:.4f}')}  (pe={kpe:.4f})")
    print(f"  Gwet  AC1   = {('undef(pe=1)' if ac1 is None else f'{ac1:.4f}')}  (pe={ape:.4f})  q={len(cats)}")
    print(f"  matrix(rows=rater A, cols=rater B) cats={cats}: {m}")
    if note:
        print(f"  note: {note}")
    return {"name": name, "categories": cats, "n": n, "exact": diag,
            "po": round(po, 4),
            "kappa": None if kappa is None else round(kappa, 4), "kappa_pe": round(kpe, 4),
            "ac1": None if ac1 is None else round(ac1, 4), "ac1_pe": round(ape, 4),
            "matrix": m, "note": note}


# ------------------------------------------------------------------ load data
rows = json.load(open(MERGED / "per_repo_labels.json"))["rows"]


def stem(fn):
    return fn.replace("/", "__")


def parser_label(directory, fn):
    p = ROOT / directory / f"{stem(fn)}.json"
    if not p.exists():
        return None
    return classify_report(RepoReport.model_validate(json.loads(p.read_text()))).label


data = []
for r in rows:
    z = zain_cat(r["arm"], r["zain_raw"])
    y = yahya_cat(r["yahya_raw"])
    data.append({
        "arm": r["arm"], "repo": r["repo_canonical"], "commit": r["commit"],
        "zain": z, "yahya": y,
        "pinned": r["ast_verdict"],
        "p_old": parser_label("corpus/reports_v0.4", r["repo_canonical"]),
        "p_new": parser_label("corpus/reports_v0.5", r["repo_canonical"]),
    })

print(f"rows={len(data)}  "
      f"Zain verdicts={sum(1 for d in data if d['zain'])}  "
      f"Yahya verdicts={sum(1 for d in data if d['yahya'])}")
print("raw Zain :", dict(Counter((d["arm"], d["zain"]) for d in data)))
print("raw Yahya:", dict(Counter((d["arm"], d["yahya"]) for d in data)))
print("parser v0.5:", dict(Counter((d["arm"], d["p_new"]) for d in data)))

results = {"human_human": {}, "human_parser": {}}

# ============================== 1. HUMAN vs HUMAN =============================
UNIV = ["S1", "S2", "S3", "S4"]
print("\n" + "=" * 78)
print("1. HUMAN-HUMAN  (Zain vs Yahya)")
print("=" * 78)

for arm in ("Arm 1", "Arm 2b"):
    recs = [d for d in data if d["arm"] == arm]
    results["human_human"][f"{arm} strategy"] = table(
        f"1a. {arm}: full strategy universe {UNIV}",
        [(d["zain"], d["yahya"]) for d in recs if d["zain"] and d["yahya"]],
        UNIV, note="non-verdicts dropped; S3 unused by both humans")
    results["human_human"][f"{arm} binary"] = table(
        f"1b. {arm}: binary {{none, DI}}",
        [(binary(d["zain"]), binary(d["yahya"])) for d in recs if d["zain"] and d["yahya"]],
        ["none", "DI"])

# pooled
results["human_human"]["pooled strategy"] = table(
    "1c. Pooled (Arm 1 + Arm 2b): full strategy universe",
    [(d["zain"], d["yahya"]) for d in data if d["zain"] and d["yahya"]],
    UNIV, note="S3 unused by both humans; 'override S3 with Zain' is a no-op here")
results["human_human"]["pooled binary"] = table(
    "1d. Pooled: binary {none, DI}",
    [(binary(d["zain"]), binary(d["yahya"])) for d in data if d["zain"] and d["yahya"]],
    ["none", "DI"])

# ============================== 2. HUMAN vs PARSER ============================
print("\n" + "=" * 78)
print("2. HUMAN vs AST PARSER")
print("=" * 78)

def parser_table(tag, key, cats, note):
    for whose in ("zain", "yahya"):
        pairs = [(d[whose], d[key]) for d in data
                 if d[whose] and d[key]]
        results["human_parser"][f"{tag}::{whose}"] = table(
            f"2. {tag}: {whose} vs parser ({cats})", pairs, cats, note=note)

# (i) pinned workbook label (as shown to the raters; constant within an arm)
parser_table("pinned AST_VERDICT vs Zain/Yahya", "pinned", UNIV,
             "pinned label is constant within each arm (S1x80, S2x200); pooled here")

# (ii) old extractor re-derived (v0.4)
parser_table("v0.4 parser", "p_old", UNIV, "old extractor, minimal S3")

# (iii) new extractor (v0.5), raw parser S3
parser_table("v0.5 parser (raw S3)", "p_new", UNIV,
             "new extractor; S3 = contested category")

# (iv) new extractor with the S3 override: parser S3 -> Zain's verdict
for d in data:
    d["p_new_ovr"] = d["zain"] if d["p_new"] == "S3" else d["p_new"]
parser_table("v0.5 parser (S3 -> Zain's verdict)", "p_new_ovr", UNIV,
             "S3 rows deferred to Zain by the requested rule")

# report the S3 rows explicitly
s3rows = [d for d in data if d["p_new"] == "S3"]
print(f"\nv0.5 parser emits S3 on {len(s3rows)} reviewed rows. Their human verdicts:")
print("  Zain :", dict(Counter(d["zain"] for d in s3rows)))
print("  Yahya:", dict(Counter(d["yahya"] for d in s3rows)))

# ============================== 3. PARSER vs HUMAN CONSENSUS ==================
# "agree-else-Zain": the human reference is the agreed label, and Zain's verdict
# on any disagreement (the requested S3 override is subsumed: S3 is only ever a
# parser output, and any human disagreement already resolves to Zain).
print("\n" + "=" * 78)
print("3. PARSER vs HUMAN CONSENSUS REFERENCE (agree-else-Zain)")
print("=" * 78)


def consensus(z, y):
    if z is not None and y is not None:
        return z if z == y else z          # agree, else Zain
    return z if z is not None else y       # single rater -> that rater


for d in data:
    d["consensus"] = consensus(d["zain"], d["yahya"])

results["parser_vs_consensus"] = {}
print("consensus label counts:",
      dict(Counter(d["consensus"] for d in data)), " (None = no human verdict)")
print("Zain contributed:",
      sum(1 for d in data if d["consensus"] is not None and d["zain"] == d["consensus"]),
      " Yahya contributed:",
      sum(1 for d in data if d["consensus"] is not None and d["zain"] != d["consensus"]
          or (d["consensus"] is not None and d["zain"] is None)))

for tag, key, note in (
    ("pinned AST_VERDICT", "pinned", "constant within arm"),
    ("v0.4 parser", "p_old", "old extractor"),
    ("v0.5 parser (raw S3)", "p_new", "new extractor; S3 is the contested call"),
    ("v0.5 parser (S3 -> Zain)", "p_new_ovr", "parser S3 deferred to Zain"),
):
    pairs = [(d["consensus"], d[key]) for d in data
             if d["consensus"] and d[key]]
    results["parser_vs_consensus"][tag] = table(
        f"3. consensus vs {tag}", pairs, UNIV, note=note)

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(results, indent=2))
print(f"\nwrote {OUT.relative_to(ROOT)}")

# ------------------------------------------------------------- markdown record
def fmt(x):
    return "undefined" if x is None else f"{x:.4f}"


lines = ["# Agreement recomputation (clean)", "",
         "Human verdicts are raw and blind; non-verdicts (`unclear`, `-`, blank, "
         "unavailable) are dropped as missing, never a category. Universe "
         "`{S1,S2,S3,S4}`. `po` = raw agreement; kappa = Cohen; AC1 = Gwet.", ""]
for scope, title in (("human_human", "Human-human (Zain vs Yahya)"),
                     ("human_parser", "Human vs AST parser")):
    lines += [f"## {title}", "",
              "| table | n | po | Cohen kappa | Gwet AC1 |", "|---|---|---|---|---|"]
    for r in results[scope].values():
        lines.append(f"| {r['name']} | {r['n']} | {fmt(r['po'])} | "
                     f"{fmt(r['kappa'])} | {fmt(r['ac1'])} |")
    lines.append("")
md = ROOT / "docs" / "agreement_recompute.md"
md.write_text("\n".join(lines) + "\n")
print(f"wrote {md.relative_to(ROOT)}")
