#!/usr/bin/env python3
"""Compare runtime route.dependant sets with baseline and alias-aware extractors."""
from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "analysis" / "out" / "detect_v1"
T1 = OUT / "task1"
V5 = ROOT / "corpus" / "reports_v0.5"

APPS = {
    "vstorm": "vstorm-co__pydantic-ai-backend",
    "johnson": "johnsonhk88__AI-Bank-Statement-Document-Automation-By-LLM-And-Personal-Finanical-Analysis-Prediction",
    "azure": "Azure-Samples__chat-with-your-data-solution-accelerator",
    "ciiceronee": "Ciiceronee__Ciiceronee",
}


def last(name: str) -> str:
    return (name or "").split(".")[-1]


def wilson(k: int, n: int):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    z = 1.96
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0, c - h), min(1, c + h))


def main():
    rows = []
    app_rows = []
    alias_rows = list(csv.DictReader((OUT / "task3_sites_full.csv").open()))
    alias = defaultdict(set)
    for r in alias_rows:
        alias[(r["repo"], r["file"], r["handler"])].add(last(r["provider"]))

    for app, repo in APPS.items():
        route_path = T1 / f"{app}_routes.json"
        if not route_path.exists():
            app_rows.append({"app": app, "status": "skipped: no route dump"})
            continue
        data = json.loads(route_path.read_text())
        v5_path = V5 / f"{repo}.json"
        baseline = {}
        if v5_path.exists():
            d = json.loads(v5_path.read_text())
            for fr in d.get("file_details", []):
                if fr.get("is_test"):
                    continue
                # normalize path relative to repo
                p = Path(fr.get("path", ""))
                try:
                    rel = p.resolve().relative_to((ROOT / "study_repos" / "corpus" / repo).resolve()).as_posix()
                except Exception:
                    continue
                for rh in fr.get("route_handlers", []):
                    baseline[(rel, rh.get("name", ""))] = {
                        last(x) for x in (rh.get("dependency_names") or [])
                    }
        app_tp = app_fp = app_fn = 0
        a_tp = a_fp = a_fn = 0
        compared = 0
        for route in data["routes"]:
            runtime = {last(d["name"]) for d in route["dependencies"] if d.get("name")}
            b = baseline.get((route["file"], route["endpoint"]), set())
            a = alias.get((repo, route["file"], route["endpoint"]), set())
            if not b and not a and not runtime:
                # still compare an empty route
                pass
            compared += 1
            tp = len(runtime & b); fp = len(b - runtime); fn = len(runtime - b)
            app_tp += tp; app_fp += fp; app_fn += fn
            atp = len(runtime & a); afp = len(a - runtime); afn = len(runtime - a)
            a_tp += atp; a_fp += afp; a_fn += afn
            if runtime != b or runtime != a:
                rows.append({
                    "app": app,
                    "route": route["path"],
                    "methods": ";".join(route["methods"]),
                    "endpoint": route["endpoint"],
                    "file": route["file"],
                    "line": route["line"],
                    "runtime": ";".join(sorted(runtime)),
                    "baseline": ";".join(sorted(b)),
                    "alias_aware": ";".join(sorted(a)),
                    "baseline_diff": ";".join(sorted((runtime - b) | (b - runtime))),
                    "alias_diff": ";".join(sorted((runtime - a) | (a - runtime))),
                    "reason": "",
                    "mechanical": "yes",
                })
        def pr(tp, fp, fn):
            precision = tp / (tp + fp) if tp + fp else 0.0
            recall = tp / (tp + fn) if tp + fn else 0.0
            return precision, recall
        bp, br = pr(app_tp, app_fp, app_fn)
        ap, ar = pr(a_tp, a_fp, a_fn)
        app_rows.append({
            "app": app, "repo": repo, "status": "compared", "routes_compared": compared,
            "runtime_dependency_pairs": app_tp + app_fn,
            "baseline_tp": app_tp, "baseline_fp": app_fp, "baseline_fn": app_fn,
            "baseline_precision": round(bp, 4), "baseline_recall": round(br, 4),
            "alias_tp": a_tp, "alias_fp": a_fp, "alias_fn": a_fn,
            "alias_precision": round(ap, 4), "alias_recall": round(ar, 4),
            "mechanical": "yes",
        })

    fields = ["app","route","methods","endpoint","file","line","runtime","baseline","alias_aware","baseline_diff","alias_diff","reason","mechanical"]
    with (OUT / "task1_mismatches.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader(); w.writerows(rows)
    app_fields = ["app","repo","status","routes_compared","runtime_dependency_pairs","baseline_tp","baseline_fp","baseline_fn","baseline_precision","baseline_recall","alias_tp","alias_fp","alias_fn","alias_precision","alias_recall","mechanical"]
    with (OUT / "task1_apps.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=app_fields, extrasaction="ignore")
        w.writeheader(); w.writerows(app_rows)
    print(json.dumps(app_rows, indent=2))


if __name__ == "__main__":
    main()
