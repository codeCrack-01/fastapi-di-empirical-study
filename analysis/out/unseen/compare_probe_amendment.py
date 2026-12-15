"""Compare original 13 and probe-amendment runtime sets against frozen analyzer v2.1."""
from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
U = ROOT / "analysis/out/unseen"
SRC = ROOT / "study_repos/corpus"
sys.path.insert(0, str(U))
import compare_t  # noqa: E402

BUILTIN = compare_t.BUILTIN
HELDOUT = {"edp5__kompagnon-algo", "ejupi-djenis30__careeros-local", "AmitabhainArunachala__dharma_swarm", "Tanishpd__linkedin-insights-microservice", "amanjha7783__ai-crime-analytics-platform", "notarobot63__excerpta", "Mmodarre__Lakehouse_Plumber", "SquidSec__SquidC5", "breim__TAlib-altcoins-api", "mypaios__mypaios", "theSamPadilla__montaj"}
EXISTING = {"ChrysFu__hermes-feishu-a2a", "Ciiceronee__Ciiceronee", "Garrettc123__APEX-AI-ENGINE", "Secure-Sleuths__DHRUVA", "Tanush-Jain__kelan", "Thepizzapie__BuildersGate", "gowrishacv__azure-ai-agent-poc", "moy-boy__agenticdb-registry", "mrwogu__factory-droid-openai", "oodaooda__watchTower", "rmayen__halotrace", "tbdavid2019__telegram-bot-summary", "toineenzo__tprint"}
S = ["S1", "S2", "S3", "S4"]


def runtime_pair(repo, p, work_root=None):
    final = compare_t.name_of(p.get("qualified", ""))
    f = p.get("file") or ""
    root = (SRC / repo).resolve()
    if work_root:
        try:
            rel = Path(f).resolve().relative_to(Path(work_root, "repo").resolve())
            return ("LOCAL", rel.as_posix(), p.get("line", 0), final)
        except Exception:
            pass
    try:
        rel = Path(f).resolve().relative_to(root).as_posix()
        return ("LOCAL", rel, p.get("line", 0), final)
    except Exception:
        return ("EXT", final)


def compare_json(cell, repo, data, work_root=None):
    an = json.loads((U / "analyzer_v21" / cell / f"{repo}.json").read_text())
    runtime = [r for r in data.get("routes", [])
               if r.get("path") not in BUILTIN and r.get("methods")]
    ana = [r for r in an.get("routes", [])
           if compare_t.route_key(r)[1] and compare_t.route_key(r)[1] != ("WEBSOCKET",)]
    rmap = defaultdict(list)
    for r in runtime:
        rmap[compare_t.route_key(r)].append(r)
    amap = defaultdict(list)
    for r in ana:
        amap[compare_t.route_key(r)].append(r)
    out = {"cell": cell, "repo": repo, "runtime_routes": len(runtime),
           "analyzer_routes": len(ana), "routes_matched": 0, "routes_missed": 0,
           "runtime_pairs_all": 0, "matched_runtime_pairs": 0,
           "tp": 0, "fn_matched": 0, "fn_unmatched": 0, "fp_matched": 0,
           "loose_tp": 0, "loose_fn_matched": 0, "loose_fn_unmatched": 0,
           "loose_fp_matched": 0}
    for key, rlist in rmap.items():
        alist = amap.get(key, [])
        n = min(len(rlist), len(alist))
        for i in range(n):
            r, a = rlist[i], alist[i]
            rs = {runtime_pair(repo, p, work_root) for p in r.get("providers", [])}
            as_ = {compare_t.analyzer_pair(p) for p in a.get("providers", [])}
            rn = {x[-1] for x in rs}
            an_ = {x[-1] for x in as_}
            out["tp"] += len(rs & as_)
            out["fn_matched"] += len(rs - as_)
            out["fp_matched"] += len(as_ - rs)
            out["loose_tp"] += len(rn & an_)
            out["loose_fn_matched"] += len(rn - an_)
            out["loose_fp_matched"] += len(an_ - rn)
            out["routes_matched"] += 1
        for r in rlist[n:]:
            out["routes_missed"] += 1
            rs = {runtime_pair(repo, p, work_root) for p in r.get("providers", [])}
            out["fn_unmatched"] += len(rs)
            out["loose_fn_unmatched"] += len({x[-1] for x in rs})
    out["runtime_pairs_all"] = out["tp"] + out["fn_matched"] + out["fn_unmatched"]
    out["matched_runtime_pairs"] = out["tp"] + out["fn_matched"]
    out["loose_pairs_all"] = out["loose_tp"] + out["loose_fn_matched"] + out["loose_fn_unmatched"]
    out["loose_matched_pairs"] = out["loose_tp"] + out["loose_fn_matched"]
    return out


def agg(rows):
    keys = ["runtime_pairs_all", "matched_runtime_pairs", "tp", "fn_matched",
            "fn_unmatched", "fp_matched", "loose_tp", "loose_fn_matched",
            "loose_fn_unmatched", "loose_fp_matched", "loose_pairs_all",
            "loose_matched_pairs", "routes_matched", "routes_missed"]
    a = {k: sum(r[k] for r in rows) for k in keys}
    a["recall_all"] = 100 * a["tp"] / a["runtime_pairs_all"] if a["runtime_pairs_all"] else 0
    a["recall_matched"] = 100 * a["tp"] / a["matched_runtime_pairs"] if a["matched_runtime_pairs"] else 0
    a["precision"] = 100 * a["tp"] / (a["tp"] + a["fp_matched"]) if (a["tp"] + a["fp_matched"]) else 0
    a["loose_recall_all"] = 100 * a["loose_tp"] / a["loose_pairs_all"] if a["loose_pairs_all"] else 0
    a["loose_recall_matched"] = 100 * a["loose_tp"] / a["loose_matched_pairs"] if a["loose_matched_pairs"] else 0
    a["loose_precision"] = 100 * a["loose_tp"] / (a["loose_tp"] + a["loose_fp_matched"]) if (a["loose_tp"] + a["loose_fp_matched"]) else 0
    return a


def route_pair_sets(repo, data, work_root=None):
    routes = [r for r in data.get("routes", []) if r.get("path") not in BUILTIN and r.get("methods")]
    keys = set()
    pairs = set()
    for r in routes:
        keys.add(compare_t.route_key(r))
        for p in r.get("providers", []):
            pairs.add(compare_t.runtime_pair(repo, p) if work_root is None else runtime_pair(repo, p, work_root))
    return keys, pairs


def main() -> int:
    original = []
    for cell in ("T_B0", "T_B1_9", "T_B10"):
        prog = json.loads((U / "results" / cell / "progress.json").read_text())
        for repo in prog["successes"]:
            r = compare_t.compare(cell, repo)
            if r["runtime_pairs"] > 0:
                # use compare_t counts but normalise names for this report
                original.append({
                    "cell": cell, "repo": repo,
                    "runtime_pairs_all": r["runtime_pairs"],
                    "matched_runtime_pairs": r["matched_runtime_pairs"],
                    "tp": r["tp"], "fn_matched": r["fn_matched"],
                    "fn_unmatched": r["fn_unmatched"], "fp_matched": r["fp_matched"],
                    "loose_tp": r["loose_tp"], "loose_fn_matched": r["loose_fn_matched"],
                    "loose_fn_unmatched": r["loose_fn_unmatched"],
                    "loose_fp_matched": r["loose_fp_matched"],
                    "loose_pairs_all": r["loose_tp"] + r["loose_fn_matched"] + r["loose_fn_unmatched"],
                    "loose_matched_pairs": r["loose_tp"] + r["loose_fn_matched"],
                    "routes_matched": r["routes_matched"], "routes_missed": r["routes_missed"],
                })
    # de-duplicate original only if the same repo appears twice (it does not)
    new = []
    recs = {}
    if (U / "probe_amendment_results.jsonl").is_file():
        for line in (U / "probe_amendment_results.jsonl").read_text().splitlines():
            try:
                x = json.loads(line); recs[x["repo"]] = x
            except Exception:
                pass
    cell_by_repo = {}
    for p in (U / "results").rglob("*.json"):
        if p.name != "progress.json":
            cell_by_repo[p.stem] = p.parent.name
    seen = set()
    for p in sorted((U / "results_probe_amendment").rglob("*.json")):
        repo = p.stem
        cell = cell_by_repo.get(repo, p.parent.name)
        if (cell, repo) in seen:
            continue
        seen.add((cell, repo))
        rec = recs.get(repo, {})
        data = json.loads(p.read_text())
        r = compare_json(cell, repo, data, rec.get("work_dir"))
        r["entry"] = data.get("entry")
        r["selection"] = data.get("selection")
        r["selection_source"] = data.get("selection_source")
        new.append(r)
    new_held = [r for r in new if r["repo"] in HELDOUT]
    new_exist = [r for r in new if r["repo"] in EXISTING]
    extended = original + [r for r in new_held if r["runtime_pairs_all"] > 0]
    changes = []
    for r in new_exist:
        cell, repo = r["cell"], r["repo"]
        old = json.loads((U / "results" / cell / f"{repo}.json").read_text())
        rec = recs.get(repo, {})
        work_root = rec.get("work_dir")
        old_keys, old_pairs = route_pair_sets(repo, old)
        new_keys, new_pairs = route_pair_sets(repo, json.loads((U / "results_probe_amendment" / cell / f"{repo}.json").read_text()), work_root)
        changes.append({"repo": repo, "cell": cell, "old_entry": old.get("entry"), "new_entry": r.get("entry"),
                        "old_routes": len(old_keys), "new_routes": len(new_keys),
                        "old_pairs": len(old_pairs), "new_pairs": len(new_pairs),
                        "routes_equal": old_keys == new_keys, "pairs_equal": old_pairs == new_pairs,
                        "selection": r.get("selection"), "selection_source": r.get("selection_source")})
    with (U / "probe_amendment_existing_changes.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(changes[0]) if changes else ["repo"]); w.writeheader(); w.writerows(changes)
    out_rows = []
    for label, rows in (("original13", original), ("extended", extended)):
        a = agg(rows)
        out_rows.append({"set": label, "apps": len([r for r in rows if r["runtime_pairs_all"] > 0]), **a})
    # per app
    per = []
    for r in original:
        per.append({"set": "original13", **r})
    for r in new_held:
        per.append({"set": "extended", **r})
    with (U / "probe_amendment_pooled.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0])); w.writeheader(); w.writerows(out_rows)
    cols = ["set", "repo", "cell", "runtime_pairs_all", "matched_runtime_pairs", "tp", "fn_matched",
            "fn_unmatched", "fp_matched", "loose_tp", "loose_fn_matched", "loose_fn_unmatched",
            "loose_fp_matched", "loose_pairs_all", "loose_matched_pairs"]
    with (U / "probe_amendment_per_app.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols + ["entry", "selection", "selection_source"], extrasaction="ignore")
        w.writeheader(); w.writerows(per)
    # markdown
    lines = ["# Probe amendment: extended runtime comparison\n",
             f"Original apps: **{len(original)}**. Extended apps: **{len([r for r in extended if r['runtime_pairs_all']>0])}**. "
             f"New apps with pairs: **{len([r for r in new_held if r['runtime_pairs_all']>0])}**.\n",
             "## Pooled\n",
             "| Set | Apps | Runtime pairs (all) | Matched pairs | Strict recall all | Strict recall matched | Strict precision | Loose recall all | Loose recall matched | Loose precision |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in out_rows:
        lines.append(f"| {row['set']} | {row['apps']} | {row['runtime_pairs_all']} | {row['matched_runtime_pairs']} | {row['recall_all']:.2f}% | {row['recall_matched']:.2f}% | {row['precision']:.2f}% | {row['loose_recall_all']:.2f}% | {row['loose_recall_matched']:.2f}% | {row['loose_precision']:.2f}% |")
    lines.append("\n## Per app\n")
    lines.append("| Set | App | Cell | Pairs all | Matched | Strict R all | Strict R matched | Strict P | Loose R all | Loose R matched | Loose P | Entry |")
    lines.append("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    for r in per:
        a = agg([r])
        lines.append(f"| {r['set']} | `{r['repo']}` | {r['cell']} | {r['runtime_pairs_all']} | {r['matched_runtime_pairs']} | {a['recall_all']:.2f}% | {a['recall_matched']:.2f}% | {a['precision']:.2f}% | {a['loose_recall_all']:.2f}% | {a['loose_recall_matched']:.2f}% | {a['loose_precision']:.2f}% | `{r.get('entry','')}` |")
    lines.append("\n## Selection\n")
    lines.append("| App | Entry | Selection | Source |")
    lines.append("|---|---|---|---|")
    for r in new:
        lines.append(f"| `{r['repo']}` | `{r.get('entry','')}` | {r.get('selection','')} | {r.get('selection_source','')} |")
    (U / "probe_amendment_report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
