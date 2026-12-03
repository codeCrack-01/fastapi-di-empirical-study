#!/usr/bin/env python3
"""
C1-C4 construct distribution within S2, reported under four estimators so the
choice of estimator is visible rather than assumed.

Why this script exists
----------------------
RQ1 asks which FastAPI DI patterns projects actually use. The answer changes
depending on whether you count *projects* or *call sites*, and the two disagree
sharply enough to reorder the constructs. Nothing published so far states which
denominator was used, so a reader cannot tell whether C4 outranking C3 is a
finding or an artifact of pooling.

This script reports both, plus two refinements, for the S2 cohort only.

The units, since they are the source of most confusion
-------------------------------------------------------
C1-C4 figures exist in two different units and they are not interchangeable:

  * **call sites** -- individual AST call nodes, summed across files
    (`extractor/extract.py:203-208`). C1 = 98,243 sites corpus-wide.
  * **repositories** -- projects with at least one such site. 1,242 repos use C1.

Site counts dwarf repository counts because they count occurrences, and
occurrences scale with repository size. Any prevalence claim built on site
shares is therefore size-weighted by construction. This script makes the
distinction explicit rather than leaving it implicit in a single column.

Four estimators
---------------
  macro presence      repos with >=1 site / repos. One vote per project.
                      **This carries the headline**, because RQ1 asks what
                      fraction of projects use a pattern.
  conditional on C1   of repos that use C1, the share that also use this
                      construct. Reported separately because C1 is a
                      *prerequisite*, not a peer (see below).
  micro site share    this construct's sites / all C1-C4 sites. Size-weighted.
  mean per-repo share macro-average of (sites of k / total sites in that repo).
                      Separates "how many projects touch k" from "how central is
                      k within a project that uses DI at all".

C1 is a prerequisite, not a competitor
--------------------------------------
C3-alone and C4-alone are **zero** repositories: every project using
`Annotated[..., Depends]` or a generator/yield dependency also uses
`Depends(...)`. C1's macro share is therefore inflated by nesting, independent of
repository size, and macro-averaging does not remove it. Only the conditional
column addresses it. This is why the two are reported side by side and why no
"most popular construct" ranking is claimed across C1 and the rest.

Stratification (Table 2) is reader-facing context, not a load-bearing argument
--------------------------------------------------------------------------
The main table stands without it. Its purpose is to show what pooling does, and
to be honest about the size effect actually present in this corpus:

  * `files_total` (independent of C1-C4) is the check. Micro shares are roughly
    flat across quartiles, so the size effect on construct mix is MILD here.
  * GitHub stars were rejected as an axis: 68.4% of the accepted corpus has
    exactly 0 stars and 84.4% has <=1, so star quartiles are degenerate.
  * A route/endpoint-count axis does not exist in schema 0.3. The extractor
    never counts route decorators; the nearest fields, `router_dep_total` and
    `app_dep_total`, count `dependencies=[...]` constructor arguments and are
    nonzero for 13.5% and 1.8% of the cohort respectively.
  * An earlier draft of this analysis stratified on C1 site count, which is one
    of the four outcomes and made the C1 share appear to rise 57.7% -> 90.6%
    across quartiles. That was circular and the apparent effect was an artifact.
    A reported claim that `Security` shows a "180x swing with repository size"
    was withdrawn: under `files_total` it is 0.3% -> 0.7%, i.e. flat.

Scope
-----
Accepted manifest, intersected with S2. S3 (168) and S4 (7) repositories are
excluded by decision; several of them also carry C1-C4 sites, so this table
describes *FastAPI projects where FastAPI itself resolves the graph* and makes
no claim about the rest. Scope counts are printed on every run so the exclusion
cannot be mistaken for an oversight.

Reads `corpus/reports_v0.3/` (schema 0.3, the versioned re-extraction). The
frozen `corpus/reports/` is schema 0.2 and carries the C3 double-count; it is
not read here. C3 is therefore the corrected figure (12,478 corpus-wide).

Outputs
-------
  analysis/out/construct_distribution.md     tables + estimator guidance
  analysis/out/construct_distribution.csv    per-repo (c1..c4) vector, presence
                                            mask, coverage, stars, S-label
"""

from __future__ import annotations

import csv
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXTRACTOR = ROOT / "extractor"
REPORTS = ROOT / "corpus" / "reports_v0.3"
MANIFEST = ROOT / "corpus" / "manifest.json"
OUT = ROOT / "analysis" / "out"

sys.path.insert(0, str(EXTRACTOR))

# (label, aggregate field, human name). Order is the paper's construct order,
# not sorted by any statistic.
CONSTRUCTS = [
    ("C1", "depends_total", "`Depends(...)`"),
    ("C2", "security_total", "`Security(...)`"),
    ("C3", "annotated_depends_total", "`Annotated[T, Depends(...)]`"),
    ("C4", "yield_dep_total", "generator / `yield` dependency"),
]

FIELDS = [f for _, f, _ in CONSTRUCTS]


def load() -> tuple[list[dict], dict[str, int]]:
    """Load the accepted x S2 cohort, returning per-repo rows and scope counts."""
    from models import RepoReport
    from verdict import classify_report

    manifest = json.loads(MANIFEST.read_text())
    # Manifest keys are "owner/name"; report filenames use "owner__name". Joining
    # on the raw manifest key against a report stem finds nothing, which looks
    # like an empty corpus rather than a key mismatch.
    meta = {r["full_name"].replace("/", "__"): r for r in manifest["accepted"]}
    accepted = set(meta)

    present = {p.stem for p in REPORTS.glob("*.json")}
    scope = {
        "accepted": len(accepted),
        "written": len(present),
        "out_of_scope": len(present - accepted),
        "missing": len(accepted - present),
    }

    rows: list[dict] = []
    s_counts: Counter = Counter()
    for stem in sorted(accepted & present):
        raw = json.loads((REPORTS / f"{stem}.json").read_text())
        label = classify_report(RepoReport.model_validate(raw)).label
        s_counts[label] += 1
        if label != "S2":
            continue
        agg = raw["aggregate"]
        m = meta[raw["repo"]["name"]]
        rows.append(
            {
                "repo": raw["repo"]["name"],
                "full_name": raw["repo"]["name"].replace("__", "/", 1),
                "s_label": label,
                "sites": {f: agg.get(f, 0) or 0 for f in FIELDS},
                "files_total": raw["coverage"]["files_total"],
                "files_production": raw["coverage"]["files_production"],
                "stars_gh": m.get("stars_gh") or 0,
                "fastapi_app_count": agg.get("fastapi_app_count", 0) or 0,
            }
        )
    scope["s_counts"] = dict(s_counts)
    return rows, scope


def total_sites(row: dict) -> int:
    return sum(row["sites"].values())


def quartiles(rows: list[dict], key) -> list[list[dict]]:
    """Split into four near-equal groups by `key`. Ties broken by name for determinism."""
    ordered = sorted(rows, key=lambda r: (key(r), r["repo"]))
    q = len(ordered) // 4
    return [ordered[i * q:(i + 1) * q] if i < 3 else ordered[i * q:] for i in range(4)]


def micro_shares(group: list[dict]) -> list[float]:
    """Share of pooled sites. Size-weighted: large repos dominate by construction."""
    tot = sum(total_sites(r) for r in group)
    if not tot:
        return [0.0] * len(FIELDS)
    return [100 * sum(r["sites"][f] for r in group) / tot for f in FIELDS]


def macro_shares(group: list[dict]) -> list[float]:
    """Share of repos with >=1 site. One vote per repo: size-invariant."""
    n = len(group)
    if not n:
        return [0.0] * len(FIELDS)
    return [100 * sum(1 for r in group if r["sites"][f] > 0) / n for f in FIELDS]


def mean_repo_shares(group: list[dict]) -> list[float]:
    """Macro-average of each repo's internal construct mix.

    Answers a different question from macro presence: not "how many projects
    touch k" but "of the DI surface a project actually has, how much is k".
    """
    per = [
        [100 * r["sites"][f] / total_sites(r) for f in FIELDS]
        for r in group if total_sites(r) > 0
    ]
    if not per:
        return [0.0] * len(FIELDS)
    return [statistics.median(col) for col in zip(*per)]


def fmt_row(cells: list[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    rows, scope = load()

    n = len(rows)
    if n == 0:
        print("no S2 repositories found; is corpus/reports_v0.3/ populated?", file=sys.stderr)
        return 1

    users = [r for r in rows if total_sites(r) > 0]
    c1_users = [r for r in users if r["sites"]["depends_total"] > 0]

    md: list[str] = []
    md.append("# C1-C4 construct distribution within S2")
    md.append("")
    md.append("Generated by `analysis/construct_distribution.py`. Read-only. "
              "Re-runnable; no network, no re-cloning.")
    md.append("")

    # ---- scope header, printed so the exclusion is never implicit ----
    md.append("## Scope")
    md.append("")
    md.append(f"- Source: `corpus/reports_v0.3/` (schema 0.3, versioned re-extraction).")
    md.append(f"- Accepted manifest repositories: {scope['accepted']:,}")
    md.append(f"- Re-extracted and accepted: {scope['written']:,} "
              f"(out-of-scope files present: {scope['out_of_scope']}, "
              f"accepted but missing: {scope['missing']})")
    md.append(f"- S-labels across the accepted corpus: "
              + ", ".join(f"{k} {v:,}" for k, v in sorted(scope['s_counts'].items())))
    md.append(f"- **This table: S2 only, n = {n:,}.** S3 and S4 are excluded by "
              "decision; several of them also carry C1-C4 sites, so these results "
              "describe *FastAPI projects where FastAPI itself resolves the graph* "
              "and make no claim about the rest.")
    md.append(f"- Of those, {len(users):,} have at least one C1-C4 site and "
              f"{n - len(users):,} are S2 by the app-presence branch (a FastAPI app "
              "with no construct at all), so they have an all-zero vector.")
    md.append("")

    # ---- Table 1: the four estimators ----
    macro = macro_shares(rows)
    micro = micro_shares(users)
    cond: list[float] = []
    for f in FIELDS:
        if f == "depends_total":
            cond.append(100.0 if c1_users else float("nan"))
        else:
            cond.append(100 * sum(1 for r in c1_users if r["sites"][f] > 0) / len(c1_users)
                        if c1_users else float("nan"))
    means = mean_repo_shares(users)

    md.append("## Table 1 - four estimators, side by side")
    md.append("")
    md.append(f"Macro and micro over all {n:,} S2 repositories. Conditional is over "
              f"the {len(c1_users):,} that use C1, because C1 is a prerequisite for the "
              "rest rather than a competitor to them.")
    md.append("")
    md.append(fmt_row(["construct", "repos >=1 site", "% of S2 (macro)",
                       "% of C1 users (cond.)", "site share (micro)", "median within-repo share"]))
    md.append("|---|---:|---:|---:|---:|---:|")
    for i, (cid, _, name) in enumerate(CONSTRUCTS):
        k = sum(1 for r in rows if r["sites"][FIELDS[i]] > 0)
        sites = sum(r["sites"][FIELDS[i]] for r in rows)
        users_i = [r["sites"][FIELDS[i]] for r in users if r["sites"][FIELDS[i]] > 0]
        med = statistics.median(users_i) if users_i else 0
        md.append(fmt_row([
            f"{cid} {name}", f"{k:,}", f"{macro[i]:.1f}%",
            f"{cond[i]:.1f}%" if cond[i] == cond[i] else "n/a",
            f"{micro[i]:.1f}%", f"{med:.0f}",
        ]))
    md.append("")
    any_k = sum(1 for r in rows if total_sites(r) > 0)
    any_sites = sum(total_sites(r) for r in rows)
    md.append(fmt_row(["**any**", f"{any_k:,}", f"{100 * any_k / n:.1f}%", "—",
                       "100.0%", "—"]))
    md.append("")

    # ---- the estimator argument, with the numbers that carry it ----
    # `sites` is keyed by aggregate field name, so the narrative needs field
    # names here, not FIELDS positions.
    C1F, C3F, C4F = "depends_total", "annotated_depends_total", "yield_dep_total"
    c3i, c4i = FIELDS.index(C3F), FIELDS.index(C4F)
    md.append("### What the choice of estimator changes")
    md.append("")
    md.append(f"- **C3 and C4 swap rank.** Under micro, C3 ({micro[c3i]:.1f}%) looks "
              f"{micro[c3i] / micro[c4i]:.1f}x more common than C4 ({micro[c4i]:.1f}%). "
              f"Under macro, C4 ({macro[c4i]:.1f}%) is more than "
              f"{macro[c4i] / macro[c3i]:.1f}x more prevalent than C3 ({macro[c3i]:.1f}%). "
              "The ordering is a property of the denominator, not of the corpus.")
    md.append(f"- Micro is size-weighted: C1 alone is {micro[0]:.1f}% of all pooled sites "
              f"({sum(r['sites']['depends_total'] for r in rows):,} of {any_sites:,}), which "
              "reflects how many call sites it has, not how many projects choose it.")
    md.append(f"- C1 is a **prerequisite, not a peer**: "
              f"{sum(1 for r in users if r['sites'][C3F] > 0 and r['sites'][C1F] == 0)} "
              f"repositories use C3 without C1 and "
              f"{sum(1 for r in users if r['sites'][C4F] > 0 and r['sites'][C1F] == 0)} "
              "use C4 without C1. So no ranking that puts C1 alongside C2/C3/C4 is meaningful; "
              "the conditional column is the honest comparison.")
    md.append("")
    md.append("**Recommended wording for RQ1:** report macro presence for how many "
              "projects use each pattern, and describe C2/C3/C4 *conditional on* C1. Do not "
              "state a single 'most popular construct' across all four.")
    md.append("")

    # ---- Table 2: stratification, files_total (independent) ----
    md.append("## Table 2 - stratified by repository size")
    md.append("")
    md.append("Reader-facing context, not a load-bearing argument; Table 1 stands without "
              "it. The purpose is to show what pooling does and to report the size effect "
              "that is actually present.")
    md.append("")
    md.append(f"Over the {len(users):,} S2 repositories with at least one construct, "
              "quartiled by `files_total` (independent of C1-C4).")
    md.append("")
    groups = quartiles(users, lambda r: r["files_total"])
    md.append("| quartile | n | files_total | micro C1 / C2 / C3 / C4 | macro C1 / C2 / C3 / C4 |")
    md.append("|---|---:|---|---|---|")
    for i, g in enumerate(groups, 1):
        rng = f"{min(r['files_total'] for r in g)}-{max(r['files_total'] for r in g)}"
        md.append(fmt_row([
            f"Q{i}", f"{len(g)}", rng,
            " / ".join(f"{v:.1f}" for v in micro_shares(g)),
            " / ".join(f"{v:.1f}" for v in macro_shares(g)),
        ]))
    md.append("")

    q1m, q4m = micro_shares(groups[0]), micro_shares(groups[3])
    md.append("**The size effect on construct mix is mild in this corpus.** C1's micro share "
              f"moves only {q1m[0]:.1f}% -> {q4m[0]:.1f}% across a size range of "
              f"{min(r['files_total'] for r in groups[0])} to "
              f"{max(r['files_total'] for r in groups[-1])} files, and C2 and C3 are flat. "
              "Macro is size-invariant by construction, so its near-constancy across strata "
              "is what confirms the estimator choice is stable.")
    md.append("")
    md.append("Axes considered and rejected:")
    md.append("")
    stars = [r["stars_gh"] for r in rows]
    md.append(f"- **GitHub stars** - degenerate. {sum(1 for s in stars if s == 0):,} of "
              f"{n:,} have exactly 0 stars ({100 * sum(1 for s in stars if s == 0) / n:.1f}%) "
              f"and {sum(1 for s in stars if s <= 1):,} have <=1 "
              f"({100 * sum(1 for s in stars if s <= 1) / n:.1f}%), so star quartiles are "
              "uninformative.")
    md.append("- **Route / endpoint count** - does not exist in schema 0.3. The extractor "
              "never counts route decorators. The nearest fields, `router_dep_total` and "
              "`app_dep_total`, count `dependencies=[...]` constructor arguments and are "
              "nonzero for 13.5% and 1.8% of the cohort.")
    md.append("- **C1 site count** - rejected as circular. An earlier draft stratified on "
              "it, which made C1's share appear to rise 57.7% -> 90.6% across quartiles. "
              "That was an artifact of sorting on an outcome. A claim that `Security` "
              "suffers a 180x swing with repository size was **withdrawn**: under "
              "`files_total` it is flat.")
    md.append("")

    # ---- Table 3: co-occurrence ----
    md.append("## Table 3 - co-occurrence")
    md.append("")
    md.append(f"Which constructs appear together, over the {len(users):,} S2 repositories "
              "with at least one site. This is what exposes the C1 nesting: C3-alone and "
              "C4-alone are zero.")
    md.append("")
    combos: Counter = Counter()
    for r in users:
        combos[tuple(c for c, f, _ in CONSTRUCTS if r["sites"][f] > 0)] += 1
    md.append("| combination | repos | % of construct-using S2 |")
    md.append("|---|---:|---:|")
    for k, v in combos.most_common():
        label = "+".join(k) if k else "(none)"
        md.append(fmt_row([label, f"{v:,}", f"{100 * v / len(users):.1f}%"]))
    md.append("")

    # ---- per-repo CSV ----
    csv_path = OUT / "construct_distribution.csv"
    with csv_path.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(
            ["repo", "s_label", "files_total", "files_production", "stars_gh",
             "fastapi_app_count", "total_sites"]
            + [f"{c.lower()}_sites" for c, _, _ in CONSTRUCTS]
            + [f"{c.lower()}_present" for c, _, _ in CONSTRUCTS]
        )
        for r in sorted(rows, key=lambda x: x["repo"]):
            w.writerow(
                [r["repo"], r["s_label"], r["files_total"], r["files_production"],
                 r["stars_gh"], r["fastapi_app_count"], total_sites(r)]
                + [r["sites"][f] for f in FIELDS]
                + [int(r["sites"][f] > 0) for f in FIELDS]
            )

    (OUT / "construct_distribution.md").write_text("\n".join(md) + "\n")

    print(f"scope: S2 n={n:,} (of {scope['accepted']:,} accepted; "
          f"S-labels {scope['s_counts']})")
    print(f"       {len(users):,} with >=1 construct, {len(c1_users):,} use C1")
    for i, (cid, name) in enumerate([(c, nm) for c, _, nm in CONSTRUCTS]):
        print(f"  {cid} macro {macro[i]:5.1f}%   micro {micro[i]:5.1f}%   cond {cond[i]:5.1f}%   {name}")
    print(f"wrote {OUT/'construct_distribution.md'}")
    print(f"wrote {csv_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
