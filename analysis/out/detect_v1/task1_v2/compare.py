#!/usr/bin/env python3
"""Task 1 v2 comparison at pair and handler level."""
from __future__ import annotations

import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "analysis" / "out" / "detect_v1" / "task1_v2"
T1 = ROOT / "analysis" / "out" / "detect_v1" / "task1"
V4 = ROOT / "corpus" / "reports_v0.4"
SOURCE = ROOT / "study_repos" / "corpus"

KNOWN = {
    "vstorm": "vstorm-co__pydantic-ai-backend",
    "azure": "Azure-Samples__chat-with-your-data-solution-accelerator",
    "ciiceronee": "Ciiceronee__Ciiceronee",
    "johnson": "johnsonhk88__AI-Bank-Statement-Document-Automation-By-LLM-And-Personal-Finanical-Analysis-Prediction",
}


def apps_map():
    out = {}
    for p in sorted((OUT / "routes").glob("*.json")):
        stem = p.stem
        out[stem] = KNOWN.get(stem, stem)
    return out


def last(name: str) -> str:
    return (name or "").split(".")[-1]


def load_alias():
    d = defaultdict(set)
    for r in csv.DictReader((ROOT / "analysis/out/detect_v1/task3_sites_full.csv").open()):
        d[(r["repo"], r["file"], r["handler"])].add(last(r["provider"]))
    return d


def load_baseline(repo: str):
    d = {}
    p = V4 / f"{repo}.json"
    if not p.exists():
        return d
    data = json.loads(p.read_text())
    for fr in data.get("file_details", []):
        if fr.get("is_test"):
            continue
        path = Path(fr.get("path", ""))
        try:
            rel = path.resolve().relative_to((SOURCE / repo).resolve()).as_posix()
        except Exception:
            continue
        ann = defaultdict(set)
        sec = defaultdict(set)
        for ad in fr.get("annotated_depends", []):
            ann[ad.get("context_function") or ""].add(last(ad.get("depends_argument") or ""))
        for sc in fr.get("security_calls", []):
            arg = (sc.get("argument") or "").split(",")[0].strip()
            sec[sc.get("context_function") or ""].add(last(arg))
        for rh in fr.get("route_handlers", []):
            name = rh.get("name", "")
            vals = {last(x) for x in (rh.get("dependency_names") or [])}
            vals |= ann.get(name, set())
            vals |= sec.get(name, set())
            d[(rel, name)] = vals
    return d


def route_files():
    out = {}
    for app in apps_map():
        p = OUT / "routes" / f"{app}.json"
        if p.exists():
            out[app] = p
    return out


def category(app, route, dep, runtime_set, alias_set, alias_any):
    name = dep["name"]
    cls = dep.get("class", "")
    if cls and cls not in {"function", "builtin_function_or_method", "method", "method_descriptor"}:
        return "instance_callable" if cls[0].islower() else "class_callable"
    if name in alias_any and name not in alias_set:
        return "join_key_mismatch"
    if name in {"_require_service_token", "_service_of"}:
        return "include_router_dependencies"
    if not dep.get("module"):
        return "unresolved_name"
    return "other"


def main():
    alias = load_alias()
    apps = apps_map()
    baseline_by_repo = {repo: load_baseline(repo) for repo in apps.values()}
    per_app = []
    mismatches = []
    for app, p in route_files().items():
        repo = apps.get(app, app)
        data = json.loads(p.read_text())
        bmap = baseline_by_repo[repo]
        app_tp = app_fp = app_fn = 0
        a_tp = a_fp = a_fn = 0
        handler_b = handler_a = handler_n = 0
        routes = 0
        alias_any = {x for (r, f, h), s in alias.items() if r == repo for x in s}
        cat_counter = Counter()
        for rt in data["routes"]:
            routes += 1
            runtime = {last(d["name"]) for d in rt["dependencies"] if d.get("name")}
            b = bmap.get((rt["file"], rt["endpoint"]), set())
            a = alias.get((repo, rt["file"], rt["endpoint"]), set())
            app_tp += len(runtime & b); app_fp += len(b - runtime); app_fn += len(runtime - b)
            a_tp += len(runtime & a); a_fp += len(a - runtime); a_fn += len(runtime - a)
            if b == runtime:
                handler_b += 1
            if a == runtime:
                handler_a += 1
            handler_n += 1
            if a != runtime:
                for d in rt["dependencies"]:
                    if last(d["name"]) not in a:
                        cat = category(app, rt, d, runtime, a, alias_any)
                        cat_counter[cat] += 1
                        mismatches.append({
                            "app": app, "route": rt["path"], "methods": ";".join(rt["methods"]),
                            "handler": rt["endpoint"], "file": rt["file"], "line": rt["line"],
                            "provider": d["name"], "runtime_qualified": d.get("qualified", ""),
                            "runtime_class": d.get("class", ""),
                            "runtime_set": ";".join(sorted(runtime)),
                            "baseline_set": ";".join(sorted(b)),
                            "alias_set": ";".join(sorted(a)),
                            "difference": ";".join(sorted(runtime - a)),
                            "mechanical_category": cat,
                            "human_reason": "",
                            "mechanical": "yes",
                        })
        def pr(tp, fp, fn):
            precision = tp / (tp + fp) if tp + fp else 0.0
            recall = tp / (tp + fn) if tp + fn else 0.0
            return precision, recall
        bp, br = pr(app_tp, app_fp, app_fn)
        ap, ar = pr(a_tp, a_fp, a_fn)
        per_app.append({
            "app": app, "repo": repo, "routes_compared": routes,
            "pairs": sum(len(rt["dependencies"]) for rt in data["routes"]),
            "baseline_tp": app_tp, "baseline_fp": app_fp, "baseline_fn": app_fn,
            "baseline_precision": round(bp, 4), "baseline_recall": round(br, 4),
            "baseline_handler_exact": handler_b,
            "alias_tp": a_tp, "alias_fp": a_fp, "alias_fn": a_fn,
            "alias_precision": round(ap, 4), "alias_recall": round(ar, 4),
            "alias_handler_exact": handler_a, "handlers": handler_n,
            "miss_categories": ";".join(f"{k}={v}" for k, v in sorted(cat_counter.items())),
            "mechanical": "yes",
        })
    fields = ["app","route","methods","handler","file","line","provider","runtime_qualified","runtime_class","runtime_set","baseline_set","alias_set","difference","mechanical_category","human_reason","mechanical"]
    with (OUT / "mismatches.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields); w.writeheader(); w.writerows(mismatches)
    app_fields = ["app","repo","routes_compared","pairs","baseline_tp","baseline_fp","baseline_fn","baseline_precision","baseline_recall","baseline_handler_exact","alias_tp","alias_fp","alias_fn","alias_precision","alias_recall","alias_handler_exact","handlers","miss_categories","mechanical"]
    with (OUT / "per_app.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=app_fields, extrasaction="ignore"); w.writeheader(); w.writerows(per_app)

    def agg(key):
        return sum(r[key] for r in per_app)
    bt, bf, bn = agg("baseline_tp"), agg("baseline_fp"), agg("baseline_fn")
    at, af, an = agg("alias_tp"), agg("alias_fp"), agg("alias_fn")
    def pr(tp, fp, fn):
        return (tp/(tp+fp) if tp+fp else 0.0, tp/(tp+fn) if tp+fn else 0.0)
    bp, br = pr(bt, bf, bn); ap, ar = pr(at, af, an)
    pooled = [
        {"pooling":"over pairs","extractor":"baseline","tp":bt,"fp":bf,"fn":bn,"precision":round(bp,4),"recall":round(br,4)},
        {"pooling":"over pairs","extractor":"alias-aware","tp":at,"fp":af,"fn":an,"precision":round(ap,4),"recall":round(ar,4)},
        {"pooling":"average over apps","extractor":"baseline","tp":"","fp":"","fn":"","precision":round(sum(r["baseline_precision"] for r in per_app)/len(per_app),4),"recall":round(sum(r["baseline_recall"] for r in per_app)/len(per_app),4)},
        {"pooling":"average over apps","extractor":"alias-aware","tp":"","fp":"","fn":"","precision":round(sum(r["alias_precision"] for r in per_app)/len(per_app),4),"recall":round(sum(r["alias_recall"] for r in per_app)/len(per_app),4)},
    ]
    with (OUT / "pooled.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(pooled[0].keys())); w.writeheader(); w.writerows(pooled)
    print(json.dumps({"per_app": per_app, "pooled": pooled}, indent=2))


if __name__ == "__main__":
    main()
