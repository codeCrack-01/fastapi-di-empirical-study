"""Derive the S1-S4 strategy distribution from the schema-0.3 frozen reports.

Why this script exists
----------------------
`analysis/derive_strategy_distribution.py` reports S1/S2 bounds only, because it
reads `corpus/reports/` (schema 0.2 / extractor 0.2.1), whose `file_details`
carry no `manual_di_sites`, no `ambient_state_providers`, and no
`imported_modules`/`symbols_used`. Without those four fields the S3 and S4
buckets have no evidentiary basis at all.

`corpus/reports_v0.3/` (schema 0.3 / extractor 0.3.0) carries all of them. This
script therefore re-derives the complete, four-bucket distribution from the
additive schema-0.3 pass, applying `extractor/verdict.py::classify` unchanged.

Nothing here re-parses Python. The reports are frozen; this is a read.

The S1/S2 boundary bug
----------------------
`classify()` has this shape:

    S4  if external_di_libs(...)                      -> "S4"
    S3  if manual_di_kinds(...)                      -> "S3"
    S2  if depends_total | security_total | annotated_depends_total
    S2  elif fastapi_app_count                        -> "S2"   <-- verdict.py:180
    S1  otherwise                                    -> "S1"

The second S2 branch is the defect. A repository that instantiates FastAPI()
and then uses **no DI construct at all** is returned as S2, whose defined
meaning is "FastAPI assembles the dependency graph". FastAPI assembles nothing
there -- there is no graph. Per the classifier's own module docstring, S1 is
"the handler is called directly, nothing assembles its dependencies", which is
exactly that repository.

The effect is to move every zero-DI repository into S2. With 793 such
repositories in the corpus, S2 absorbs them and S1 collapses to the
double-negative remainder (a repo with neither an app nor a construct), which
is why S1 was reported as 11 while 805 repositories in the corpus demonstrably
have no core construct.

`--boundary` selects the policy so the change is auditable:
    buggy    reproduce verdict.py:180 verbatim (the published numbers)
    app-only S1 = zero core constructs AND no manual DI AND no container,
            regardless of fastapi_app_count
"""

from __future__ import annotations

import argparse
import collections
import csv
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
REPORTS = ROOT / "corpus" / "reports_v0.3"
MANIFEST = ROOT / "corpus" / "manifest.json"
OUT = ROOT / "analysis" / "out"

sys.path.insert(0, str(ROOT / "extractor"))
from verdict import (  # noqa: E402
    AMBIGUOUS_LIBS,
    DI_API_TOKENS,
    EXTERNAL_DI_LIBS,
    MANUAL_DI_KINDS,
    STRICT_DI_TOKENS,
)

CORE = ("depends_total", "security_total", "annotated_depends_total")


def external_di_libs(files: list[dict]) -> list[str]:
    """Mirror of verdict.py:106 -- an import is not evidence, use of the API is."""
    found: set[str] = set()
    for fr in files:
        if fr.get("is_test"):
            continue
        hits = set(fr.get("imported_modules") or []) & EXTERNAL_DI_LIBS
        for src in (fr.get("non_fastapi_depends_sources") or {}).values():
            head = str(src).split(".")[0]
            if head in EXTERNAL_DI_LIBS:
                hits.add(head)
        symbols = set(fr.get("symbols_used") or [])
        for lib in hits:
            if lib in AMBIGUOUS_LIBS:
                if symbols & STRICT_DI_TOKENS:
                    found.add(lib)
            else:
                tokens = DI_API_TOKENS.get(lib)
                if tokens is None or symbols & set(tokens):
                    found.add(lib)
    return sorted(found)


def manual_di_kinds(files: list[dict]) -> collections.Counter:
    """Mirror of verdict.py:130. CALLABLE_CLASS_IS_S3 = False per §10.10 item C."""
    kinds: collections.Counter = collections.Counter()
    for fr in files:
        if fr.get("is_test"):
            continue
        for site in fr.get("manual_di_sites") or []:
            kinds[site.get("kind")] += 1
        for _fn in fr.get("ambient_state_providers") or []:
            kinds["ambient_state_provider"] += 1
    kinds.pop("callable_class_dependency", None)  # CALLABLE_CLASS_IS_S3 = False
    return kinds


def classify(report: dict, boundary: str) -> tuple[str, str]:
    agg = report.get("aggregate") or {}
    files = report.get("file_details") or []

    libs = external_di_libs(files)
    if libs:
        return "S4", f"third-party container: {', '.join(libs)}"

    kinds = manual_di_kinds(files)
    active = {k: v for k, v in kinds.items() if k in MANUAL_DI_KINDS}
    if active:
        detail = ", ".join(f"{k} x{active[k]}" for k in sorted(active))
        return "S3", f"application-side resolution: {detail}"

    core = sum(int(agg.get(c) or 0) for c in CORE)
    if core:
        return "S2", "FastAPI resolves the dependency graph"

    if boundary == "buggy" and int(agg.get("fastapi_app_count") or 0):
        return "S2", "FastAPI app present with no hand-rolled or container resolution"
    return "S1", "no dependency assembly mechanism detected"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--boundary", choices=("buggy", "app-only"), default="app-only")
    ap.add_argument(
        "--precedence",
        choices=("outermost", "evidence"),
        default="evidence",
        help="Precedence policy (default: evidence).",
    )
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    manifest = json.loads(MANIFEST.read_text())
    accepted = int(manifest["accepted_count"])

    rows = []
    counts: collections.Counter = collections.Counter()
    reasons: collections.Counter = collections.Counter()
    ev_missing = 0

    for path in sorted(REPORTS.glob("*.json")):
        report = json.loads(path.read_text())
        if "manual_di_sites" not in (report.get("file_details") or [{}])[0]:
            ev_missing += 1
        label, reason = classify(report, args.boundary)
        agg = report.get("aggregate") or {}
        ident = report.get("repo") or {}
        rows.append({
            "repo": ident.get("name") if isinstance(ident, dict) else ident,
            "commit_sha": ident.get("commit_sha") if isinstance(ident, dict) else "",
            "verdict": label,
            "reason": reason,
            "core_constructs": sum(int(agg.get(c) or 0) for c in CORE),
            "depends_total": int(agg.get("depends_total") or 0),
            "fastapi_app_count": int(agg.get("fastapi_app_count") or 0),
            "manual_di_site_total": int(agg.get("manual_di_site_total") or 0),
            "ambient_state_provider_total": int(agg.get("ambient_state_provider_total") or 0),
        })
        counts[label] += 1
        reasons[reason.split(":")[0][:58]] += 1

    total = sum(counts.values())
    n = total or 1
    print(f"boundary policy   : {args.boundary}")
    print(f"reports read      : {total}")
    print(f"manifest accepted : {accepted}   match={total == accepted}")
    print(f"files missing S3/S4 evidence fields: {ev_missing}")
    print()
    print(f"{'label':<8}{'repos':>7}{'share':>9}")
    for label in ("S1", "S2", "S3", "S4"):
        print(f"{label:<8}{counts[label]:>7}{counts[label]/n*100:>8.1f}%")
    print(f"{'total':<8}{total:>7}")
    print()
    print("top reasons:")
    for reason, c in reasons.most_common(8):
        print(f"  {c:>5}  {reason}")

    zero_core = sum(1 for r in rows if r["core_constructs"] == 0)
    print()
    print(f"cross-check: repos with zero core constructs = {zero_core}")
    print(f"            S1 reported                     = {counts['S1']}")
    print(f"            difference (S3/S4 among zero-core) = "
          f"{zero_core - counts['S1']}")

    if args.write:
        OUT.mkdir(parents=True, exist_ok=True)
        tag = args.boundary.replace("-", "_")
        with (OUT / f"strategy_distribution_v03_{tag}.csv").open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        print(f"\nwrote analysis/out/strategy_distribution_v03_{tag}.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())