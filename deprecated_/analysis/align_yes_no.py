#!/usr/bin/env python3
"""analysis/align_yes_no.py

Bring Zain and Yahya onto ONE yes / no / unclear table.

Zain's vocabulary on the returned workbooks is already yes/no/unclear on Arm 1
("any DI mechanism?") and S2/unclear on Arm 2b. We map:
    Zain:  no -> no ; yes -> yes ; S2 -> yes (DI present) ; unclear -> unclear

Yahya answered with strategy labels (S1/S2/S4, plus "-" and blanks). Convert to
the SAME vocab by the rule the requester fixed:

    * if Yahya's classification MEETS the AST parser -> "yes"
    * if it does NOT                                   -> "no"
    * special case: where the AST parser says S3 AND Zain said "yes",
      Yahya is "yes" as well.
    * a non-verdict from Yahya ("-", blank, unavailable) -> "unclear"

"the AST parser" = the CURRENT extractor (schema v0.5). Only it can emit S3, so
only it can exercise the special case; the pinned AST_VERDICT shipped in the
kits is constant (S1x80 / S2x200) and cannot.

Outputs:
    review_results/merged/yesno_aligned.csv
    review_results/merged/yesno_aligned.md
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "extractor"))
from models import RepoReport  # noqa: E402
from verdict import classify_report  # noqa: E402

MERGED = ROOT / "review_results" / "merged"
OUT_CSV = MERGED / "yesno_aligned.csv"
OUT_MD = MERGED / "yesno_aligned.md"

VERDICT_CATS = ("S1", "S2", "S3", "S4")
NON_VERDICT = ("-", "", None)


def zain_bin(raw):
    if raw == "no":
        return "no"
    if raw in ("yes", "S2"):
        return "yes"
    return "unclear"


def yahya_bin(raw, parser_label, zain):
    if raw in NON_VERDICT:
        return "unclear"
    if parser_label == "S3" and zain == "yes":
        return "yes"                      # special case
    return "yes" if raw == parser_label else "no"


def stem(fn):
    return fn.replace("/", "__")


def parser_label(directory, fn):
    p = ROOT / directory / f"{stem(fn)}.json"
    if not p.exists():
        return None
    return classify_report(RepoReport.model_validate(json.loads(p.read_text()))).label


def main() -> int:
    rows = json.load(open(MERGED / "per_repo_labels.json"))["rows"]
    out = []
    for r in rows:
        parser = parser_label("corpus/reports_v0.5", r["repo_canonical"])
        z = zain_bin(r["zain_raw"])
        y = yahya_bin(r["yahya_raw"], parser, z)
        rule = ("special: parser=S3 & Zain=yes" if parser == "S3" and z == "yes"
                else "parser match" if y == "yes"
                else "non-verdict" if y == "unclear"
                else "parser mismatch")
        out.append({
            "arm": r["arm"], "repo": r["repo_canonical"], "commit": r["commit"],
            "zain_raw": r["zain_raw"], "zain": z,
            "yahya_raw": r["yahya_raw"], "yahya": y,
            "parser_v0.5": parser, "rule": rule,
        })

    with open(OUT_CSV, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)

    cats = ["yes", "no", "unclear"]
    idx = {c: i for i, c in enumerate(cats)}
    m = [[0] * 3 for _ in range(3)]
    for d in out:
        m[idx[d["zain"]]][idx[d["yahya"]]] += 1

    lines = ["# Zain vs Yahya on one yes/no/unclear table", "",
             "Yahya converted by: `meets parser v0.5 -> yes`, `does not -> no`, "
             "`non-verdict -> unclear`, plus the special case "
             "`parser=S3 and Zain=yes -> yes`.", ""]
    lines += ["## Counts by rater", "",
              f"- Zain:  {dict(Counter(d['zain'] for d in out))}",
              f"- Yahya: {dict(Counter(d['yahya'] for d in out))}",
              f"- parser v0.5: {dict(Counter(d['parser_v0.5'] for d in out))}", ""]
    lines += ["## Rules that fired for Yahya", "",
              f"- {dict(Counter(d['rule'] for d in out))}", ""]
    lines += ["## Crosstab  (rows = Zain, cols = Yahya)", "",
              "| Zain \\ Yahya | yes | no | unclear | row total |",
              "|---|---|---|---|---|"]
    for i, c in enumerate(cats):
        lines.append(f"| {c} | {m[i][0]} | {m[i][1]} | {m[i][2]} | {sum(m[i])} |")
    lines.append(f"| col total | {sum(m[i][0] for i in range(3))} | "
                 f"{sum(m[i][1] for i in range(3))} | "
                 f"{sum(m[i][2] for i in range(3))} | {len(out)} |")
    lines.append("")
    lines += ["## Per-arm", ""]
    for arm in ("Arm 1", "Arm 2b"):
        sub = [d for d in out if d["arm"] == arm]
        lines.append(f"- {arm}: Zain {dict(Counter(d['zain'] for d in sub))} | "
                     f"Yahya {dict(Counter(d['yahya'] for d in sub))}")
    lines.append("")
    OUT_MD.write_text("\n".join(lines) + "\n")

    print("\n".join(lines))
    print(f"\nwrote {OUT_CSV.relative_to(ROOT)}")
    print(f"wrote {OUT_MD.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
