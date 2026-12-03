#!/usr/bin/env python3
"""analysis/inspect_s1s3_boundary.py — what the parser actually *sees* at the S3/S1 branch.

`verdict.classify()` decides S1 by falling through: it returns "no dependency
assembly mechanism detected" only after S4, S2 and S3 all fail. The S3 test is
`manual_di_kinds(files)` filtered to MANUAL_DI_KINDS -- and with
CALLABLE_CLASS_IS_S3 = False, the kind `callable_class_dependency` is detected
and then *discarded*. So the parser's whole view at this branch is a small,
fixed set of syntactic shapes.

This script dumps exactly that view, per repository, for every repo that
reaches the branch, and summarises it. It is a read of the frozen reports.
"""
from __future__ import annotations

import collections
import csv
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "analysis" / "out"
sys.path.insert(0, str(ROOT / "extractor"))

from models import RepoReport  # noqa: E402
from verdict import (  # noqa: E402
    CALLABLE_CLASS_IS_S3,
    MANUAL_DI_KINDS,
    classify,
    external_di_libs,
)

CORE = ("depends_total", "security_total", "annotated_depends_total")


def seen(report: RepoReport) -> dict:
    files = report.file_details
    site_kinds = collections.Counter()
    ambient = []
    for fr in files:
        if fr.is_test:
            continue
        for s in fr.manual_di_sites:
            site_kinds[s.kind] += 1
        ambient.extend(fr.ambient_state_providers)
    all_kinds = collections.Counter(site_kinds)
    if ambient:
        all_kinds["ambient_state_provider"] += len(ambient)
    active = {k: v for k, v in all_kinds.items()
              if k in MANUAL_DI_KINDS and (k != "callable_class_dependency" or CALLABLE_CLASS_IS_S3)}
    return {
        "site_kinds": site_kinds,
        "ambient": ambient,
        "all_kinds": all_kinds,
        "active_kinds": active,
        "discarded": {k: v for k, v in all_kinds.items() if k not in active},
        "libs": external_di_libs(report.aggregate, files),
    }


def scan(reports_dir: pathlib.Path, label: str):
    reach = []
    for path in sorted(reports_dir.glob("*.json")):
        rep = RepoReport.model_validate(json.loads(path.read_text()))
        agg = rep.aggregate
        verdict = classify(agg, rep.file_details)
        core = sum(int(getattr(agg, c) or 0) for c in CORE)
        # "reaches the branch" = S3 or S1 (no S4, no S2 core)
        if verdict.label not in ("S1", "S3"):
            continue
        v = seen(rep)
        reach.append({
            "repo": rep.repo.name,
            "commit": rep.repo.commit_sha[:8],
            "label": verdict.label,
            "fastapi_app_count": int(agg.fastapi_app_count or 0),
            "core_constructs": core,
            "callable_class_dependency": v["all_kinds"].get("callable_class_dependency", 0),
            "local_di_alias": v["all_kinds"].get("local_di_alias", 0),
            "ambient_state_provider": v["all_kinds"].get("ambient_state_provider", 0),
            "active_kinds": ",".join(sorted(v["active_kinds"])) or "-",
            "discarded_kinds": ",".join(sorted(v["discarded"])) or "-",
            "ambient_names": "; ".join(v["ambient"][:5]),
        })
    return reach


def main() -> int:
    for tag in ("reports_v0.4", "reports_v0.3"):
        d = ROOT / "corpus" / tag
        if not d.exists():
            continue
        reach = scan(d, tag)
        n = len(reach)
        by_label = collections.Counter(r["label"] for r in reach)
        by_core = collections.Counter((r["label"], r["core_constructs"] > 0) for r in reach)
        # evidence profile for the S1 rows
        s1 = [r for r in reach if r["label"] == "S1"]
        s3 = [r for r in reach if r["label"] == "S3"]
        s1_nothing = [r for r in s1
                      if r["callable_class_dependency"] == 0 and r["local_di_alias"] == 0
                      and r["ambient_state_provider"] == 0]
        s1_discarded_only = [r for r in s1
                             if r["callable_class_dependency"] > 0 and r["local_di_alias"] == 0
                             and r["ambient_state_provider"] == 0]
        s3_via = collections.Counter(r["active_kinds"] for r in s3)

        print("=" * 78)
        print(f"{tag}: repositories reaching the S3/S1 branch = {n}")
        print(f"  labels at the branch        : {dict(by_label)}")
        print(f"  (label, has_core_constructs): {dict(by_core)}")
        print(f"  S1 with ZERO recognized evidence at all : {len(s1_nothing)}")
        print(f"  S1 with ONLY discarded evidence (callable_class_dependency): {len(s1_discarded_only)}")
        print(f"  S1 total                                : {len(s1)}")
        print(f"  S3 trigger kinds            : {dict(s3_via)}")
        print()
        print("  what the parser can see at this stage (and what it drops):")
        print("    ambient_state_provider      -> S3   (needs Request/WebSocket/HTTPConnection annotation + live call)")
        print("    local_di_alias              -> S3   (Depends/Security alias imported from a local module)")
        print("    callable_class_dependency   -> DROPPED (CALLABLE_CLASS_IS_S3=False) => falls to S1")

        if tag == "reports_v0.4":
            OUT.mkdir(parents=True, exist_ok=True)
            fn = OUT / "s1s3_boundary_seen.csv"
            with fn.open("w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(reach[0]))
                w.writeheader()
                w.writerows(reach)
            print(f"\n  wrote {fn.relative_to(ROOT)}  ({n} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
