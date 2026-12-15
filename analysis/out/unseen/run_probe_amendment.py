"""Apply probe_amendment.md to the 11 held-out apps (and optionally the 13)."""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "study_repos/corpus"
WORK = Path("/home/zain_khan/Documents/fastapi/restoration")
PROBE = ROOT / "analysis/out/unseen/probe_selected.py"
OUT = ROOT / "analysis/out/unseen/results_probe_amendment"
REC = ROOT / "analysis/out/unseen/probe_amendment_results.jsonl"
TARGET_RE = re.compile(r"(?:uvicorn|gunicorn|hypercorn)\s+([A-Za-z_][\w.]*):([A-Za-z_]\w*)")
CFG_RE = re.compile(r"([A-Za-z_][\w.]*):([A-Za-z_]\w*)")

HELDOUT = [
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
EXISTING = [
    ("T_B1_9", "ChrysFu__hermes-feishu-a2a"),
    ("T_B10", "Ciiceronee__Ciiceronee"),
    ("T_B0", "Garrettc123__APEX-AI-ENGINE"),
    ("T_B1_9", "Secure-Sleuths__DHRUVA"),
    ("T_B1_9", "Tanush-Jain__kelan"),
    ("T_B10", "Thepizzapie__BuildersGate"),
    ("T_B0", "gowrishacv__azure-ai-agent-poc"),
    ("T_B0", "moy-boy__agenticdb-registry"),
    ("T_B10", "mrwogu__factory-droid-openai"),
    ("T_B0", "oodaooda__watchTower"),
    ("T_B0", "rmayen__halotrace"),
    ("T_B1_9", "tbdavid2019__telegram-bot-summary"),
    ("T_B10", "toineenzo__tprint"),
]


def load_ap():
    spec = importlib.util.spec_from_file_location("ap", ROOT / "analysis/out/runnability/approot_pass.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def discover(repo: Path):
    tiers = [
        [p for p in repo.glob("Dockerfile*")],
        [p for p in repo.glob("*.sh")] + [p for p in repo.glob("docker-compose*.yml")]
        + [p for p in repo.glob("docker-compose*.yaml")] + [p for p in repo.glob("Procfile")]
        + [p for p in repo.glob("Makefile")],
        [repo / "README.md", repo / "readMe.md", repo / "QUICKSTART.md"],
        [p for p in repo.rglob("*.md") if len(p.relative_to(repo).parts) <= 3],
        [repo / "pyproject.toml", repo / "railway.json", repo / "fly.toml", repo / "render.yaml"],
    ]
    for tier in tiers:
        hits = []
        for p in tier:
            if not p.is_file() or p.stat().st_size > 300000:
                continue
            try:
                lines = p.read_text(errors="ignore").splitlines()
            except Exception:
                continue
            for i, line in enumerate(lines, 1):
                for m in TARGET_RE.finditer(line):
                    hits.append({"target": f"{m.group(1)}:{m.group(2)}",
                                 "source": f"{p.relative_to(repo).as_posix()}:{i}"})
        if hits:
            # unique, keep order
            out = []
            for h in hits:
                if h not in out:
                    out.append(h)
            return out
    return []


def setup(ap, repo: str):
    work = WORK / f"probe_amend_{repo}"
    repo_dir = work / "repo"
    vpy = work / "venv/bin/python"
    if vpy.is_file() and repo_dir.is_dir():
        env = {k: v for k, v in os.environ.items() if not k.startswith("VIRTUAL_ENV")}
        env.update({"PIP_CACHE_DIR": "/home/zain_khan/Documents/fastapi/task1_v2_work/pip-cache",
                    "PIP_DISABLE_PIP_VERSION_CHECK": "1", "PIP_NO_INPUT": "1",
                    "PYTHONUNBUFFERED": "1"})
        return work, repo_dir, str(vpy), env, []
    if work.exists():
        shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    subprocess.run(["rsync", "-a", "--exclude", ".git", "--exclude", ".venv",
                    "--exclude", "venv", "--exclude", "node_modules",
                    str(SRC / repo) + "/", str(work / "repo") + "/"], check=True)
    repo_dir = work / "repo"
    vpy, env = ap.make_venv(work)
    files = ap.app_files(repo_dir)
    if not files:
        return work, repo_dir, vpy, env, "no app file"
    req = ap.nearest(files[0].parent, repo_dir, "requirements.txt")
    if req is None:
        req = ap.nearest(files[0].parent, repo_dir, "pyproject.toml")
    if req is None:
        root_req = repo_dir / "requirements.txt"
        req = root_req if root_req.is_file() else repo_dir
    steps = []
    ap.install(vpy, req, repo_dir, env, work, "main", steps)
    root_req = repo_dir / "requirements.txt"
    if root_req.is_file() and req != root_req:
        ap.install(vpy, root_req, repo_dir, env, work, "root", steps)
    return work, repo_dir, vpy, env, steps


def run_one(ap, cell, repo, targets):
    work, repo_dir, vpy, env, installs = setup(ap, repo)
    env = dict(env)
    env["PYTHONUNBUFFERED"] = "1"
    env.update({"DATABASE_URL": "sqlite:///./probe.db", "SECRET_KEY": "probe",
                "ENVIRONMENT": "test", "DEBUG": "true"})
    out = work / "probe.json"
    log = work / "probe.log"
    ok, secs, why = ap.run([vpy, str(PROBE), json.dumps(targets), str(out)], repo_dir, env, log, 180)
    data = {}
    if out.is_file():
        try:
            data = json.loads(out.read_text())
        except Exception:
            pass
    # probe_selected writes to stdout; capture stdout from log
    if not data:
        try:
            data = json.loads(log.read_text())
        except Exception:
            data = {}
    rec = {
        "cell": cell, "repo": repo,
        "targets": targets,
        "probe_ok": ok, "seconds": secs, "why": why,
        "entry": data.get("entry"),
        "selection": data.get("selection"),
        "selection_source": data.get("selection_source"),
        "route_count": len(data.get("routes") or []),
        "provider_pairs": sum(len(r.get("providers") or []) for r in data.get("routes") or []),
        "installs": installs,
        "work_dir": str(work),
    }
    if data.get("routes"):
        dest = OUT / cell / f"{repo}.json"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(data, indent=1))
        rec["saved"] = True
    else:
        rec["saved"] = False
    return rec


def main() -> int:
    ap = load_ap()
    mode = sys.argv[1] if len(sys.argv) > 1 else "heldout"
    targets = HELDOUT if mode == "heldout" else EXISTING
    OUT.mkdir(parents=True, exist_ok=True)
    done = set()
    if REC.is_file():
        for line in REC.read_text().splitlines():
            try:
                x = json.loads(line); done.add((x["cell"], x["repo"]))
            except Exception:
                pass
    force = os.environ.get("FORCE") == "1"
    for cell, repo in targets:
        if (cell, repo) in done and not force:
            continue
        while not ap.mem_ok():
            time.sleep(30)
        t = discover(SRC / repo)
        print(f"START {repo} targets={t}", flush=True)
        rec = run_one(ap, cell, repo, t)
        with REC.open("a") as fh:
            fh.write(json.dumps(rec) + "\n")
        print("DONE", json.dumps({k: rec[k] for k in ("repo", "entry", "selection", "route_count", "provider_pairs", "saved")}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
