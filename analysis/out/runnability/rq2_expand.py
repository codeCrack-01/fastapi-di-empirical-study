"""Expanded RQ2 comparison: add recaptured T apps to the frozen 13-app set."""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
U = ROOT / "analysis/out/unseen"
EXP = U / "results_rq2_expand"
SRC = ROOT / "study_repos/corpus"
sys.path.insert(0, str(U))
import compare_t  # noqa: E402

BUILTIN = compare_t.BUILTIN
CELLS = ["T_B0", "T_B1_9", "T_B10"]


def rt_pair(repo, p):
    final = compare_t.name_of(p.get("qualified", ""))
    f = p.get("file") or ""
    try:
        rel = Path(f).resolve().relative_to((SRC / repo).resolve()).as_posix()
    except Exception:
        rel = None
    return ("EXT", final) if rel is None else ("LOCAL", rel, p.get("line", 0), final)


def compare_new(cell, repo):
    rt = json.loads((EXP / cell / f"{repo}.json").read_text())
    ap = json.loads((U / "analyzer_v21" / cell / f"{repo}.json").read_text())
    runtime = [r for r in rt.get("routes", [])
               if r.get("path") not in BUILTIN and compare_t.route_key(r)[1]]
    ana = [r for r in ap.get("routes", [])
           if compare_t.route_key(r)[1] and compare_t.route_key(r)[1] != ("WEBSOCKET",)]
    rmap = defaultdict(list)
    for r in runtime:
        rmap[compare_t.route_key(r)].append(r)
    amap = defaultdict(list)
    for r in ana:
        amap[compare_t.route_key(r)].append(r)
    out = {"cell": cell, "repo": repo, "runtime_http_routes": len(runtime),
           "analyzer_http_routes": len(ana), "routes_matched": 0,
           "routes_missed": 0, "routes_extra": 0, "runtime_pairs": 0,
           "matched_runtime_pairs": 0, "tp": 0, "fn_matched": 0,
           "fn_unmatched": 0, "fp_matched": 0, "loose_tp": 0,
           "loose_fn_matched": 0, "loose_fn_unmatched": 0,
           "loose_fp_matched": 0}
    for key, rlist in rmap.items():
        alist = amap.get(key, [])
        n = min(len(rlist), len(alist))
        for i in range(n):
            r, a = rlist[i], alist[i]
            rs = {rt_pair(repo, p) for p in r.get("providers", [])}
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
            rs = {rt_pair(repo, p) for p in r.get("providers", [])}
            out["fn_unmatched"] += len(rs)
            out["loose_fn_unmatched"] += len({x[-1] for x in rs})
    out["routes_extra"] = len(ana) - out["routes_matched"]
    out["runtime_pairs"] = out["tp"] + out["fn_matched"] + out["fn_unmatched"]
    out["matched_runtime_pairs"] = out["tp"] + out["fn_matched"]
    return out


def agg(rows):
    keys = ["runtime_pairs", "matched_runtime_pairs", "tp", "fn_matched",
            "fn_unmatched", "fp_matched", "loose_tp", "loose_fn_matched",
            "loose_fn_unmatched", "loose_fp_matched", "routes_matched",
            "routes_missed"]
    a = {k: sum(r[k] for r in rows) for k in keys}
    a["recall"] = 100 * a["tp"] / a["runtime_pairs"] if a["runtime_pairs"] else 0
    a["precision"] = 100 * a["tp"] / (a["tp"] + a["fp_matched"]) if (a["tp"] + a["fp_matched"]) else 0
    lp = a["loose_tp"] + a["loose_fn_matched"] + a["loose_fn_unmatched"]
    a["loose_recall"] = 100 * a["loose_tp"] / lp if lp else 0
    a["loose_precision"] = 100 * a["loose_tp"] / (a["loose_tp"] + a["loose_fp_matched"]) if (a["loose_tp"] + a["loose_fp_matched"]) else 0
    return a


def main() -> int:
    original = []
    for cell in CELLS:
        prog = json.loads((U / "results" / cell / "progress.json").read_text())
        for repo in prog["successes"]:
            r = compare_t.compare(cell, repo)
            if r["runtime_pairs"] > 0:
                original.append(r)
    new = []
    for cell in CELLS:
        d = EXP / cell
        if not d.is_dir():
            continue
        for p in sorted(d.glob("*.json")):
            r = compare_new(cell, p.stem)
            if r["runtime_pairs"] > 0:
                new.append(r)
    allrows = original + new
    a = agg(allrows)
    lines = ["# Expanded RQ2: frozen analyzer vs runtime graph\n",
             f"Original apps with runtime pairs: **{len(original)}**. "
             f"Recaptured apps with runtime pairs: **{len(new)}**. "
             f"Expanded apps: **{len(allrows)}**.\n"]
    lines.append("| Set | Apps | Runtime pairs | Strict TP | Strict FN | Strict FP | Strict recall | Strict precision | Loose TP | Loose FN | Loose FP | Loose recall | Loose precision |")
    lines.append("|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---|---|")
    for label, rows in (("Original", original), ("Expanded", allrows)):
        x = agg(rows)
        lines.append(f"| {label} | {len(rows)} | {x['runtime_pairs']} | {x['tp']} | {x['fn_matched']+x['fn_unmatched']} | {x['fp_matched']} | {x['recall']:.2f}% | {x['precision']:.2f}% | {x['loose_tp']} | {x['loose_fn_matched']+x['loose_fn_unmatched']} | {x['loose_fp_matched']} | {x['loose_recall']:.2f}% | {x['loose_precision']:.2f}% |")
    lines.append("\n## Added apps\n")
    lines.append("| App | Cell | Runtime pairs | Strict TP | Strict FN | Strict FP | Strict recall | Strict precision | Loose TP | Loose FN | Loose FP | Loose recall | Loose precision |")
    lines.append("|---|---|---:|---:|---:|---:|---|---:|---:|---:|---|---|")
    for r in sorted(new, key=lambda x: x["repo"]):
        x = r
        fn = x["fn_matched"] + x["fn_unmatched"]
        lfn = x["loose_fn_matched"] + x["loose_fn_unmatched"]
        rec = 100 * x["tp"] / x["runtime_pairs"] if x["runtime_pairs"] else 0
        prec = 100 * x["tp"] / (x["tp"] + x["fp_matched"]) if (x["tp"] + x["fp_matched"]) else 0
        lrec = 100 * x["loose_tp"] / (x["loose_tp"] + lfn) if (x["loose_tp"] + lfn) else 0
        lprec = 100 * x["loose_tp"] / (x["loose_tp"] + x["loose_fp_matched"]) if (x["loose_tp"] + x["loose_fp_matched"]) else 0
        lines.append(f"| `{x['repo']}` | {x['cell']} | {x['runtime_pairs']} | {x['tp']} | {fn} | {x['fp_matched']} | {rec:.2f}% | {prec:.2f}% | {x['loose_tp']} | {lfn} | {x['loose_fp_matched']} | {lrec:.2f}% | {lprec:.2f}% |")
    text = "\n".join(lines) + "\n"
    (ROOT / "analysis/out/runnability/rq2_expand_result.md").write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
