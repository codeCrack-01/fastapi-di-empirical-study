#!/usr/bin/env python3
"""Dump the S3 evidence for one corpus report set, repo by repo and site by site.

The point of the form upgrade is that S3 is no longer a single opaque count: each
S3 classification must be traceable to a specific evidence type at a specific
source location, marked direct or heuristic. This writes that ledger so the new
bucket can be audited by hand, and prints the repo-level / site-level roll-up.

Usage
-----
    uv run python analysis/s3_evidence_audit.py --reports corpus/reports_v0.5 \
        --out analysis/out/s3_evidence_v0.5.csv
"""

from __future__ import annotations

import argparse
import collections
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "extractor"))

from models import RepoReport  # noqa: E402
from verdict import classify_report, MANUAL_DI_KINDS  # noqa: E402

MANIFEST = ROOT / "corpus" / "manifest.json"
FORM_KINDS = {
    "constructor_injection", "setter_injection",
    "attribute_injection", "interface_injection",
}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--reports", default="corpus/reports_v0.5")
    ap.add_argument("--out", default="analysis/out/s3_evidence_v0.5.csv")
    args = ap.parse_args()

    reports_dir = ROOT / args.reports
    stems = [r["full_name"].replace("/", "__")
             for r in json.loads(MANIFEST.read_text())["accepted"]]

    s3_kinds = set(MANUAL_DI_KINDS)
    site_kinds: collections.Counter = collections.Counter()
    repo_kinds: collections.Counter = collections.Counter()
    conf_kinds: collections.Counter = collections.Counter()
    s3_repos = 0
    rows: list[dict] = []

    for stem in stems:
        report = json.loads((reports_dir / f"{stem}.json").read_text())
        label = classify_report(RepoReport.model_validate(report)).label
        if label != "S3":
            continue
        s3_repos += 1
        seen: set[str] = set()
        for fr in report.get("file_details", []):
            if fr.get("is_test"):
                continue
            path = fr["path"]
            for site in fr.get("manual_di_sites") or []:
                kind = site.get("kind", "?")
                if kind not in s3_kinds:
                    continue
                site_kinds[kind] += 1
                conf_kinds[(kind, site.get("confidence", ""))] += 1
                seen.add(kind)
                rows.append({
                    "repo": stem,
                    "evidence_type": kind,
                    "direct_or_heuristic": site.get("confidence", ""),
                    "file": path,
                    "line": site.get("line", ""),
                    "col": site.get("col", ""),
                    "context_function": site.get("context_function") or "",
                    "explanation": site.get("detail", ""),
                })
            # Ambient-state providers are carried on their own field, not as
            # sites, so they are the one S3 kind with no line/column.
            for fn in fr.get("ambient_state_providers") or []:
                kind = "ambient_state_provider"
                site_kinds[kind] += 1
                conf_kinds[(kind, "heuristic")] += 1
                seen.add(kind)
                rows.append({
                    "repo": stem, "evidence_type": kind,
                    "direct_or_heuristic": "heuristic", "file": path,
                    "line": "", "col": "", "context_function": fn,
                    "explanation": f"ambient/request-scoped provider {fn}",
                })
        for kind in seen:
            repo_kinds[kind] += 1

    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=[
            "repo", "evidence_type", "direct_or_heuristic", "file",
            "line", "col", "context_function", "explanation",
        ])
        writer.writeheader()
        writer.writerows(rows)

    print(f"S3 repositories: {s3_repos}")
    print(f"evidence rows   : {len(rows)}")
    print(f"\n{'kind':<24}{'repos':>7}{'sites':>8}{'direct':>8}{'heur':>7}")
    for kind in sorted(site_kinds, key=lambda k: -site_kinds[k]):
        d = conf_kinds[(kind, "direct")]
        h = conf_kinds[(kind, "heuristic")]
        print(f"{kind:<24}{repo_kinds[kind]:>7}{site_kinds[kind]:>8}{d:>8}{h:>7}")
    print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
