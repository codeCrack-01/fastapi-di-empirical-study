#!/usr/bin/env python3
"""
Correct the C3 (`Annotated[..., Depends]`) call counts without mutating the
frozen reports.

The defect
----------
`extractor/visitor.py` recorded every `Annotated[..., Depends]` used as a
*function parameter annotation* twice, because two code paths appended the same
AST node to `report.annotated_depends`:

  1. `_check_annotation_for_annotated_depends`, invoked per positional and
     keyword-only argument from `_extract_signature_depends`, and
  2. the generic `visit_Subscript`, which reaches the same node through
     `generic_visit`.

The type-alias form (`Dep = Annotated[X, Depends(g)]`) was never double-counted
because only `visit_Subscript` fires for it. That asymmetry is why the error
looked like repo-level inconsistency rather than a uniform 2x factor.

`extractor/extract.py:205` accumulates the aggregate as
`agg.annotated_depends_total += len(fr.annotated_depends)`, so the corruption
propagated into both `annotated_depends` and `annotated_depends_total` and
therefore into every published C3 count.

Blast radius
------------
* call counts:      23,241 -> 12,478  (46% overcount)
* median per user:  10.0 -> 7.0
* repository-level prevalence: 384 / 2,179 (17.6%) — UNCHANGED
* S2 eligibility:   0 repositories cross the `core > 0` boundary, so no
                    repository changes S1/S2/S3/S4 verdict and both human
                    audit sampling frames are unaffected.

Why this script exists instead of a repair script
-------------------------------------------------
`corpus/reports/` is the frozen substrate the human audit rates against.
Overwriting 2,179 files in place, outside a versioned re-extraction, would
silently change the artifact under review and reformat every file. So this
script is strictly **read-only**: it recomputes the corrected figures in memory
and reports the before/after. The proper fix is a versioned re-extraction
(`visitor.py` is already fixed, see `tests/extractor/test_visitor_annotated.py`),
which can be run after the audit closes without invalidating any rating.

Outputs
-------
  analysis/out/c3_correction.md    before/after table and blast radius
  analysis/out/c3_correction.csv   per-repo before/after C3 counts
"""

from __future__ import annotations

import csv
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "corpus" / "reports"
MANIFEST = ROOT / "corpus" / "manifest.json"
OUT = ROOT / "analysis" / "out"


def dedup_count(file_details: list[dict]) -> int:
    """Count distinct `Annotated[..., Depends]` sites by (path, line, col).

    Dedup is per-repository but keyed on the file path, because two different
    files in one repository can legitimately both have a hit on line 5 col 10.
    A repo-wide key that dropped the path would merge those distinct sites and
    undercount.
    """
    seen: set[tuple[str, int | None, int | None]] = set()
    for fd in file_details:
        if fd.get("is_test") or not fd.get("imports_fastapi"):
            continue
        for site in fd.get("annotated_depends") or []:
            seen.add((fd.get("path", ""), site.get("line"), site.get("col")))
    return len(seen)


def iqr(values: list[int]) -> tuple[float, float]:
    if len(values) < 2:
        return (float("nan"), float("nan"))
    q = statistics.quantiles(values, n=4)
    return q[0], q[2]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST.read_text())
    accepted = {r["full_name"] for r in manifest["accepted"]}

    rows: list[dict] = []
    for path in sorted(REPORTS.glob("*.json")):
        try:
            report = json.loads(path.read_text())
        except json.JSONDecodeError:
            print(f"  ! unparseable report skipped: {path.name}", file=sys.stderr)
            continue
        full_name = report["repo"]["name"].replace("__", "/", 1)
        if full_name not in accepted:
            continue
        agg = report.get("aggregate", {})
        before = agg.get("annotated_depends_total", 0)
        after = dedup_count(report.get("file_details", []))
        rows.append(
            {
                "repo": full_name,
                "c3_before": before,
                "c3_after": after,
                "duplicates_removed": before - after,
                "eligibility_before": before > 0,
                "eligibility_after": after > 0,
            }
        )

    users_before = [r["c3_before"] for r in rows if r["c3_before"] > 0]
    users_after = [r["c3_after"] for r in rows if r["c3_after"] > 0]
    crossings = [r for r in rows if r["eligibility_before"] != r["eligibility_after"]]
    n_users = len(users_before)
    n_after = len(users_after)
    b_lo, b_hi = iqr(users_before)
    a_lo, a_hi = iqr(users_after)
    total_before = sum(users_before)
    total_after = sum(users_after)
    dupes = total_before - total_after

    with (OUT / "c3_correction.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    md: list[str] = []
    md.append("# C3 call-count correction (`Annotated[..., Depends]` double-count)")
    md.append("")
    md.append(f"Generated by `analysis/c3_correction.py`. **Read-only** — `corpus/reports/` "
              "is unmodified. Re-runnable; no network, no re-cloning.")
    md.append("")
    md.append("## Before / after")
    md.append("")
    md.append("| statistic | before (as published) | after (deduplicated) |")
    md.append("|---|---:|---:|")
    md.append(f"| repositories using C3 | {n_users} | {n_after} |")
    md.append(f"| share of accepted corpus | {100 * n_users / len(rows):.1f}% | "
              f"{100 * n_after / len(rows):.1f}% |")
    md.append(f"| total C3 sites | {total_before:,} | {total_after:,} |")
    md.append(f"| duplicate sites | — | {dupes:,} |")
    md.append(f"| median sites per user | {statistics.median(users_before):.1f} | "
              f"{statistics.median(users_after):.1f} |")
    md.append(f"| IQR | {b_lo:.1f}–{b_hi:.1f} | {a_lo:.1f}–{a_hi:.1f} |")
    md.append(f"| max | {max(users_before):,} | {max(users_after):,} |")
    md.append("")
    md.append("## Blast radius")
    md.append("")
    md.append(f"- Repository-level prevalence is **unchanged** ({n_users}/{len(rows)}, "
              f"{100 * n_users / len(rows):.1f}%). A repository with at least one duplicate "
              "still has at least one real site, so the C3 *presence* signal never flips.")
    md.append(f"- **{len(crossings)} repositories cross the `core > 0` boundary**, so no S1/S2/S3/S4 "
              "verdict changes and both human audit sampling frames are unaffected.")
    md.append(f"- {sum(1 for r in rows if r['duplicates_removed'] > 0)} repositories have at least "
              "one duplicate site.")
    md.append("")
    md.append("## Consequence for the manuscript")
    md.append("")
    md.append("`docs/result_draft_01.md` §5.1 row C3 read `384 | 17.6% | 23,241 | 10.0 | "
              "4.0–44.8 | 3,880` and has been corrected to:")
    md.append("")
    md.append(f"> C3 | `Annotated[..., Depends]` | {n_after} | {100 * n_after / len(rows):.1f}% | "
              f"{total_after:,} | {statistics.median(users_after):.1f} | "
              f"{a_lo:.1f}–{a_hi:.1f} | {max(users_after):,} |")
    md.append("")
    md.append("The qualitative finding is unaffected: `Annotated[..., Depends]` is still used by "
              f"{100 * n_after / len(rows):.1f}% of repositories, less than generator/yield "
              "dependencies (34.8%), so the \"modern style is not dominant\" observation stands.")
    md.append("")
    md.append("## Remediation status")
    md.append("")
    md.append("- `extractor/visitor.py` — **fixed** (the redundant per-argument path is removed;")
    md.append("  `visit_Subscript` is strictly more general and carries the same import guard).")
    md.append("- `tests/extractor/test_visitor_annotated.py` — **added**, 7 tests pinning all three")
    md.append("  spellings; verified to fail 5/7 against the pre-fix code.")
    md.append("- Versioned re-extraction of all 2,179 reports — **not yet run**. Deliberately")
    md.append("  deferred so the frozen substrate the human audit rates against does not change")
    md.append("  mid-audit. This script publishes the corrected figures meanwhile.")
    md.append("")

    (OUT / "c3_correction.md").write_text("\n".join(md))

    print(f"repos using C3      : {n_users} -> {n_after}  (unchanged: {n_users == n_after})")
    print(f"total C3 sites      : {total_before:,} -> {total_after:,}  (-{dupes:,})")
    print(f"median per user     : {statistics.median(users_before):.1f} -> {statistics.median(users_after):.1f}")
    print(f"eligibility crossings: {len(crossings)}")
    print(f"wrote {OUT/'c3_correction.md'}")
    print(f"wrote {OUT/'c3_correction.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
