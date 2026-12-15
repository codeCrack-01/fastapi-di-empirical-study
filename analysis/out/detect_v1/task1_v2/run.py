#!/usr/bin/env python3
"""Task 1 v2: fresh venv, install, import, probe for the selected sample."""
from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "analysis" / "out" / "detect_v1" / "task1_v2"
SOURCE = ROOT / "study_repos" / "corpus"
PROBE = OUT / "probe_auto.py"
WORK = Path("/home/zain_khan/Documents/fastapi/task1_v2_work")
PY = "/usr/bin/python3.11"
ENV_KEYS = {
    "ENVIRONMENT": "test",
    "ENV": "test",
    "DATABASE_URL": "sqlite://",
    "SECRET_KEY": "dummy",
    "OPENAI_API_KEY": "dummy",
    "API_KEY": "dummy",
}


def run(cmd, cwd, env, log, timeout):
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
        rc, out = p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired as exc:
        rc = 124
        out = f"TIMEOUT {timeout}s\n" + str(exc.stdout or "") + str(exc.stderr or "")
    log.write_text(out, encoding="utf-8")
    return rc, round(time.time() - t0, 1), out


def one(row):
    stem = row["repo"]
    repo = SOURCE / stem
    req = repo / row["requirements"]
    venv = WORK / "venvs" / stem
    result = {"repo": stem, "commit": row["commit"], "requirements": row["requirements"],
              "env_keys": sorted(ENV_KEYS), "status": "", "minutes": 0.0, "detail": ""}
    env = os.environ.copy(); env.update(ENV_KEYS)
    env["PYTHONUNBUFFERED"] = "1"; env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    env["PIP_CACHE_DIR"] = str(WORK / "pip-cache"); env["TMPDIR"] = str(WORK / "tmp")
    (WORK / "tmp").mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    rc, secs, out = run([PY, "-m", "venv", str(venv)], OUT, env, WORK / "logs" / f"{stem}_venv.log", 300)
    if rc != 0:
        result.update(status="skipped: venv", minutes=round((time.time() - t0) / 60, 2), detail=out[-500:])
        return result
    py = venv / "bin" / "python"
    if req.name.startswith("requirements"):
        cmd = [str(py), "-m", "pip", "install", "-r", str(req)]
        cwd = req.parent
    else:
        cmd = [str(py), "-m", "pip", "install", "-e", str(req.parent)]
        cwd = req.parent
    rc, secs, out = run(cmd, cwd, env, WORK / "logs" / f"{stem}_install.log", 600)
    if rc != 0:
        result.update(status="skipped: install", minutes=round((time.time() - t0) / 60, 2), detail=out[-800:])
        return result
    out_json = OUT / "routes" / f"{stem}.json"
    rc, secs, out = run([str(venv / "bin" / "python"), str(PROBE), "--repo", str(repo), "--out", str(out_json)],
                        repo, env, WORK / "logs" / f"{stem}_import.log", 120)
    if rc != 0:
        result.update(status="skipped: import", minutes=round((time.time() - t0) / 60, 2), detail=out[-800:])
        return result
    result.update(status="imported", minutes=round((time.time() - t0) / 60, 2), routes=str(out_json))
    return result


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (WORK / "logs").mkdir(exist_ok=True)
    (OUT / "routes").mkdir(exist_ok=True)
    rows = list(csv.DictReader((OUT / "sample30.csv").open()))
    results = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(one, r) for r in rows]
        for f in as_completed(futures):
            try:
                results.append(f.result())
            except Exception as exc:  # noqa: BLE001
                results.append({"repo": "unknown", "status": "skipped: runner", "detail": repr(exc)})
    results.sort(key=lambda r: r["repo"])
    (OUT / "run_results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    fields = ["repo", "commit", "requirements", "status", "minutes", "detail", "env_keys", "routes"]
    with (OUT / "skipped_apps.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in results:
            if r["status"] != "imported":
                w.writerow(r)
    print(json.dumps({"imported": sum(1 for r in results if r["status"] == "imported"), "total": len(results)}, indent=2))
    print(json.dumps(results, indent=2)[:3000])


if __name__ == "__main__":
    main()
