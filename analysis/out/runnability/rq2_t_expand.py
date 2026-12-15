"""Focused runtime recapture for the 11 zero-pair T apps.

Analyzer v2.1 is not run. Reuses the app-root harness in approot_pass.py.
"""
from __future__ import annotations

import importlib.util
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WORK = Path("/home/zain_khan/Documents/fastapi/restoration")
LOGS = WORK / "rq2_t_expand_logs"
OUT = ROOT / "analysis/out/unseen/results_rq2_expand"
REC = ROOT / "analysis/out/runnability/rq2_t_expand.jsonl"

TARGETS = [
    ("T_B0", "edp5__kompagnon-algo"),
    ("T_B0", "ejupi-djenis30__careeros-local"),
    ("T_B1_9", "AmitabhainArunachala__dharma_swarm"),
    ("T_B1_9", "Tanishpd__linkedin-insights-microservice"),
    ("T_B1_9", "amanjha7783__ai-crime-analytics-platform"),
    ("T_B1_9", "notarobot63__excerpta"),
    ("T_B10", "Mmodarre__Lakehouse_Plumber"),
    ("T_B10", "SquidSec__SquidC5"),
    ("T_B10", "breim__TAlib-altcoins-api"),
    ("T_B10", "mypaios__mypaios"),
    ("T_B10", "theSamPadilla__montaj"),
]


def load_module():
    spec = importlib.util.spec_from_file_location("ap", ROOT / "analysis/out/runnability/approot_pass.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def best_probe(work: Path, repo: str):
    best = None
    for p in sorted(work.glob("probe*.json")):
        try:
            d = json.loads(p.read_text())
        except Exception:
            continue
        routes = d.get("routes") or []
        pairs = sum(len(r.get("providers") or []) for r in routes)
        if not d.get("entry"):
            continue
        score = (pairs, len(routes))
        if best is None or score > best[0]:
            best = (score, p, d)
    return best


def main() -> int:
    ap = load_module()
    OUT.mkdir(parents=True, exist_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    done = set()
    if REC.is_file():
        for line in REC.read_text().splitlines():
            try:
                x = json.loads(line)
                done.add((x["cell"], x["repo"]))
            except Exception:
                pass
    for cell, repo in TARGETS:
        if (cell, repo) in done:
            continue
        while not ap.mem_ok():
            import time
            time.sleep(30)
        print(f"START {cell} {repo}", flush=True)
        rec = ap.attempt(repo, cell, "", "runtime_capture")
        work = Path(rec.get("work_dir", ""))
        out = {"cell": cell, "repo": repo, "attempt_success": rec.get("success"),
               "entry": rec.get("entry"), "route_count": rec.get("route_count"),
               "provider_pairs": 0, "runtime_saved": False,
               "best_probe": None, "repairs": rec.get("repairs", []),
               "installs": rec.get("installs", []), "category": rec.get("category")}
        if work.is_dir() and WORK in work.parents:
            best = best_probe(work, repo)
            if best:
                score, p, d = best
                out["best_probe"] = p.name
                out["provider_pairs"] = score[0]
                # remap file paths from the work copy to the source repo
                repo_root = ROOT / "study_repos/corpus" / repo
                work_root = (work / "repo").resolve()
                for r in d.get("routes") or []:
                    for prov in r.get("providers") or []:
                        f = prov.get("file")
                        if not f:
                            continue
                        try:
                            rel = Path(f).resolve().relative_to(work_root)
                            prov["file"] = str(repo_root / rel)
                        except Exception:
                            pass
                if d.get("entry") and (d.get("routes") or []):
                    dest = OUT / cell / f"{repo}.json"
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_text(json.dumps(d, indent=1))
                    out["runtime_saved"] = True
            logdir = LOGS / f"{cell}__{repo}"
            logdir.mkdir(parents=True, exist_ok=True)
            for p in list(work.glob("install*.log")) + list(work.glob("probe*.log")) + list(work.glob("probe*.json")):
                try:
                    shutil.copy2(p, logdir / p.name)
                except Exception:
                    pass
            shutil.rmtree(work, ignore_errors=True)
        with REC.open("a") as fh:
            fh.write(json.dumps(out) + "\n")
        print("DONE", json.dumps(out), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
