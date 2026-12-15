#!/usr/bin/env python3
"""Create a fresh venv, install one app, run the route/dependency probe."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "analysis" / "out" / "detect_v1"
T1 = OUT / "task1"
SOURCE = ROOT / "study_repos" / "corpus"
PROBE = OUT / "task1_probe.py"

APPS = {
    "ciiceronee": {
        "repo": "Ciiceronee__Ciiceronee",
        "install": ["-r", "requirements.txt"],
        "cwd": "",
        "env": {
            "ENVIRONMENT": "test",
            "DATABASE_URL": "postgresql://user:pass@localhost:5432/dummy",
            "SECRET_KEY": "dummy",
            "OPENAI_API_KEY": "dummy",
            "API_KEY": "dummy",
        },
    },
    "vstorm": {
        "repo": "vstorm-co__pydantic-ai-backend",
        "install": ["-e", ".[server]"],
        "cwd": "",
        "env": {},
    },
    "johnson": {
        "repo": "johnsonhk88__AI-Bank-Statement-Document-Automation-By-LLM-And-Personal-Finanical-Analysis-Prediction",
        "install": ["-r", "requirements.txt"],
        "cwd": "api",
        "env": {
            "DATABASE_URL": "postgresql+asyncpg://user:pass@localhost:5432/dummy",
            "JWT_SECRET": "dummy",
            "ADMIN_EMAIL": "admin@example.com",
            "ADMIN_PASSWORD_HASH": "dummy",
            "QDRANT_URL": "http://localhost:6333",
            "QDRANT_API_KEY": "dummy",
        },
    },
    "azure": {
        "repo": "Azure-Samples__chat-with-your-data-solution-accelerator",
        "install": ["-e", "."],
        "cwd": "",
        "env": {
            "APP_ENV": "test",
            "AZURE_OPENAI_ENDPOINT": "http://localhost",
            "AZURE_OPENAI_API_KEY": "dummy",
            "AZURE_OPENAI_GPT_DEPLOYMENT": "gpt",
            "AZURE_OPENAI_EMBEDDING_DEPLOYMENT": "emb",
            "AZURE_POSTGRES_HOST": "localhost",
            "AZURE_POSTGRES_USER": "user",
            "AZURE_POSTGRES_PASSWORD": "pass",
            "AZURE_POSTGRES_DATABASE": "dummy",
            "AZURE_STORAGE_ACCOUNT_URL": "http://localhost",
            "AZURE_SEARCH_ENDPOINT": "http://localhost",
            "AZURE_SEARCH_KEY": "dummy",
            "AZURE_CLIENT_ID": "dummy",
            "AZURE_TENANT_ID": "dummy",
            "AZURE_CLIENT_SECRET": "dummy",
        },
    },
}


def run(cmd, cwd, env, log_path, timeout):
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
        rc = p.returncode
        out = (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired as exc:
        rc = 124
        def _s(x):
            if isinstance(x, bytes):
                return x.decode("utf-8", "replace")
            return x or ""
        out = f"TIMEOUT after {timeout}s\n" + _s(exc.stdout) + _s(exc.stderr)
    log_path.write_text(out, encoding="utf-8")
    return rc, round(time.time() - t0, 2), out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--app", required=True, choices=sorted(APPS))
    ap.add_argument("--install-timeout", type=int, default=1800)
    ap.add_argument("--import-timeout", type=int, default=1800)
    args = ap.parse_args()
    spec = APPS[args.app]
    T1.mkdir(parents=True, exist_ok=True)
    repo = SOURCE / spec["repo"]
    venv = T1 / "venvs" / args.app
    cwd = repo / spec["cwd"] if spec["cwd"] else repo

    env = os.environ.copy()
    env.update(spec["env"])
    env["PYTHONUNBUFFERED"] = "1"
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    env["PIP_CACHE_DIR"] = str(T1 / "pip-cache")
    env["TMPDIR"] = str(T1 / "tmp")
    (T1 / "tmp").mkdir(parents=True, exist_ok=True)

    result = {"app": args.app, "commit": subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip(),
        "repo": str(repo), "env_keys": sorted(spec["env"]), "install": {}, "import": {}}

    if not venv.exists():
        rc, secs, _ = run(["/usr/bin/python3.11", "-m", "venv", str(venv)], T1, env, T1 / f"{args.app}_venv.log", 600)
        result["venv"] = {"rc": rc, "seconds": secs}
        if rc != 0:
            (T1 / f"{args.app}_result.json").write_text(json.dumps(result, indent=2) + "\n")
            print(json.dumps(result, indent=2)); return 1

    pip = venv / "bin" / "pip"
    rc, secs, _ = run([str(pip), "install", "--upgrade", "pip"], cwd, env, T1 / f"{args.app}_pip_upgrade.log", 600)
    result["pip_upgrade"] = {"rc": rc, "seconds": secs}
    rc, secs, out = run([str(pip), "install", *spec["install"]], cwd, env, T1 / f"{args.app}_install.log", args.install_timeout)
    result["install"] = {"rc": rc, "seconds": secs, "tail": out[-1200:]}
    if rc != 0:
        (T1 / f"{args.app}_result.json").write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result, indent=2)); return 1

    out_json = T1 / f"{args.app}_routes.json"
    rc, secs, out = run([str(venv / "bin" / "python"), str(PROBE), "--app", args.app, "--repo", str(repo), "--out", str(out_json)], cwd, env, T1 / f"{args.app}_import.log", args.import_timeout)
    result["import"] = {"rc": rc, "seconds": secs, "tail": out[-1200:], "routes": str(out_json)}
    (T1 / f"{args.app}_result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    return 0 if rc == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
