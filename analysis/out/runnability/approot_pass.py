"""App-root correction pass for the 59 restoration failures.

Separate from R1-R5. Discovers app files outside the repo root, installs the
nearest application requirements, probes from the app root, and repairs local
package paths / missing imports / import-time environment errors. One repo at
a time.
"""
from __future__ import annotations

import csv
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "study_repos/corpus"
WORK = Path("/home/zain_khan/Documents/fastapi/restoration")
LOGS = WORK / "approot_pass_logs"
PROBE = ROOT / "analysis/out/unseen/probe.py"
OUT = ROOT / "analysis/out/runnability/approot_pass.jsonl"
VPY = "/home/zain_khan/.local/bin/python3.12"
INSTALL_LIMIT = 1200
PROBE_LIMIT = 120
MAX_APP_FILES = 3
MAX_REPAIRS = 4

APP_NAMES = {"main.py", "app.py", "application.py", "server.py", "api.py", "asgi.py", "wsgi.py"}
EXCLUDE_DIRS = {
    "tests", "test", "examples", "example", "docs", "docs_src", "scripts",
    "migrations", "alembic", "node_modules", ".venv", "venv", "site-packages",
    "build", "dist", ".git", "__pycache__", ".tox", ".mypy_cache", ".pytest_cache",
}
ALIASES = {
    "email_validator": "email-validator",
    "jose": "python-jose",
    "psycopg2": "psycopg2-binary",
    "yaml": "PyYAML",
    "dotenv": "python-dotenv",
    "multipart": "python-multipart",
    "jwt": "PyJWT",
    "pydantic_settings": "pydantic-settings",
    "bs4": "beautifulsoup4",
    "cv2": "opencv-python",
    "PIL": "Pillow",
    "sklearn": "scikit-learn",
    "Crypto": "pycryptodome",
    "OpenSSL": "pyOpenSSL",
}
PINS = {
    "mcp": "mcp<2",
}
DUMMY_ENV = {
    "DATABASE_URL": "sqlite:///./probe.db",
    "SECRET_KEY": "probe",
    "ENVIRONMENT": "test",
    "DEBUG": "true",
}


def mem_ok() -> bool:
    try:
        vals = {}
        for line in open("/proc/meminfo"):
            if line.startswith(("MemAvailable", "MemTotal")):
                k, v = line.split(":")
                vals[k] = int(v.split()[0])
        return vals["MemAvailable"] > 2_000_000
    except Exception:
        return True


def run(cmd: list[str], cwd: Path, env: dict, log: Path, timeout: int):
    t = time.time()
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "w") as fh:
        p = subprocess.Popen(cmd, cwd=str(cwd), env=env, stdout=fh,
                             stderr=subprocess.STDOUT, start_new_session=True)
        try:
            rc = p.wait(timeout=timeout)
            return rc == 0, round(time.time() - t, 1), ""
        except subprocess.TimeoutExpired:
            import signal
            try:
                os.killpg(os.getpgid(p.pid), signal.SIGKILL)
            except Exception:
                pass
            fh.write(f"\nTIMEOUT after {timeout}s\n")
            return False, round(time.time() - t, 1), "timeout"


def app_files(repo_dir: Path) -> list[Path]:
    found = []
    for dirpath, dirnames, filenames in os.walk(repo_dir):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDE_DIRS and not d.startswith("."))
        for fn in filenames:
            if not fn.endswith(".py"):
                continue
            low = fn.lower()
            if fn not in APP_NAMES and not any(x in low for x in ("app", "api", "server")):
                continue
            p = Path(dirpath) / fn
            try:
                text = p.read_text(errors="ignore")
            except Exception:
                continue
            if "FastAPI(" in text:
                found.append(p)
    def key(p: Path):
        name_rank = {"main.py": 0, "app.py": 1, "application.py": 2,
                     "server.py": 3, "api.py": 4}.get(p.name, 5)
        rel = str(p.relative_to(repo_dir))
        path_rank = 0 if any(x in rel.lower() for x in ("backend", "api", "server", "app")) else 1
        return (name_rank, path_rank, len(rel), rel)
    return sorted(found, key=key)


def candidate_roots(app_file: Path, repo_dir: Path) -> list[Path]:
    p = app_file.parent
    roots = [p]
    if p.name in ("app", "api", "server") or (p / "__init__.py").exists():
        roots.append(p.parent)
    roots.append(repo_dir)
    out = []
    for r in roots:
        try:
            r.relative_to(repo_dir)
        except ValueError:
            continue
        if r not in out:
            out.append(r)
    return out


def path_for(root: Path, repo_dir: Path, extra: list[Path]) -> str:
    parts = [root, repo_dir] + list(extra)
    p = root
    while True:
        if p not in parts:
            parts.append(p)
        if p == repo_dir or p.parent == p:
            break
        p = p.parent
    seen = []
    for x in parts:
        s = str(x)
        if s not in seen:
            seen.append(s)
    return os.pathsep.join(seen)


def nearest(start: Path, repo_dir: Path, name: str) -> Path | None:
    p = start
    while True:
        q = p / name
        if q.is_file():
            return q
        if p == repo_dir or p.parent == p:
            break
        p = p.parent
    return None


def install(vpy: str, req: Path, repo_dir: Path, env: dict, work: Path,
            tag: str, steps: list[dict]) -> bool:
    if req.name == "pyproject.toml":
        target = req.parent
        cmd = [vpy, "-m", "pip", "install", "--retries", "10", "--timeout", "120", "."]
    elif req.is_dir():
        target = req
        cmd = [vpy, "-m", "pip", "install", "--retries", "10", "--timeout", "120", "."]
    else:
        target = req.parent
        cmd = [vpy, "-m", "pip", "install", "--retries", "10", "--timeout", "120", "-r", str(req)]
    log = work / f"install_{tag}.log"
    ok, secs, why = run(cmd, target, env, log, INSTALL_LIMIT)
    if not ok and why == "timeout":
        ok, secs2, why2 = run(cmd, target, env, work / f"install_{tag}_retry.log", 3600)
        steps.append({"what": str(req), "ok": ok, "seconds": secs + secs2, "why": why2 or "retry after timeout"})
    else:
        if not ok:
            text = log.read_text(errors="ignore") if log.is_file() else ""
            if "Read timed out" in text or "Connection" in text or "Temporary failure" in text:
                ok, secs2, why2 = run(cmd, target, env, work / f"install_{tag}_netretry.log", 600)
                secs += secs2
                why = why2 or "network retry"
        steps.append({"what": str(req), "ok": ok, "seconds": secs, "why": why})
    return ok


def probe(vpy: str, root: Path, repo_dir: Path, extra: list[Path], env0: dict,
          work: Path, tag: str) -> dict:
    env = dict(env0)
    env["PYTHONPATH"] = path_for(root, repo_dir, extra)
    out = work / f"probe_{tag}.json"
    log = work / f"probe_{tag}.log"
    ok, secs, why = run([vpy, str(PROBE), str(out)], root, env, log, PROBE_LIMIT)
    data = {}
    if out.is_file():
        try:
            data = json.loads(out.read_text())
        except Exception:
            data = {}
    return {"root": str(root.relative_to(repo_dir)), "ok": ok, "seconds": secs,
            "why": why, "data": data, "json": str(out), "log": str(log)}


def missing_modules(probes: list[dict]) -> list[str]:
    names = []
    for pr in probes:
        texts = [e.get("error", "") for e in (pr["data"].get("errors") or [])]
        log = Path(pr.get("log", ""))
        if log.is_file():
            texts.append(log.read_text(errors="ignore"))
        for text in texts:
            for m in re.finditer(r"No module named '([^']+)'", text):
                name = m.group(1).split(".")[0]
                if name not in names:
                    names.append(name)
            if "email-validator is not installed" in text and "email_validator" not in names:
                names.append("email_validator")
    return names


def env_errors(probes: list[dict]) -> bool:
    for pr in probes:
        for e in pr["data"].get("errors") or []:
            text = e.get("error", "")
            if ("environment variable is not set" in text or "DATABASE_URL" in text
                    or "SECRET_KEY" in text or "API_KEY" in text):
                return True
    return False


def local_package(repo_dir: Path, name: str) -> Path | None:
    for p in repo_dir.rglob(name):
        if p.is_dir() and (p / "__init__.py").is_file():
            rel = p.relative_to(repo_dir)
            if any(x in rel.parts for x in EXCLUDE_DIRS):
                continue
            return p.parent
    return None


def make_venv(work: Path) -> tuple[str, dict]:
    venv = work / "venv"
    subprocess.run([VPY, "-m", "venv", str(venv)], capture_output=True)
    vpy = str(venv / "bin/python")
    env = {k: v for k, v in os.environ.items() if not k.startswith("VIRTUAL_ENV")}
    env.update({
        "PIP_CACHE_DIR": "/home/zain_khan/Documents/fastapi/task1_v2_work/pip-cache",
        "PIP_DISABLE_PIP_VERSION_CHECK": "1",
        "PIP_NO_INPUT": "1",
        "PYTHONUNBUFFERED": "1",
    })
    return vpy, env


def attempt(repo: str, cell: str, band: str, original: str) -> dict:
    t0 = time.time()
    work = WORK / f"approot_pass_{repo}__{cell}"
    if work.exists():
        shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    subprocess.run(["rsync", "-a", "--exclude", ".git", "--exclude", ".venv",
                    "--exclude", "venv", "--exclude", "node_modules",
                    str(SRC / repo) + "/", str(work / "repo") + "/"],
                   capture_output=True, text=True)
    repo_dir = work / "repo"
    files = app_files(repo_dir)
    rec = {"repo": repo, "cell": cell, "band": band, "original_failure": original,
           "app_files": [str(p.relative_to(repo_dir)) for p in files[:MAX_APP_FILES]],
           "success": False, "entry": None, "route_count": 0,
           "category": "unrecovered", "installs": [], "repairs": [],
           "local_paths": [], "env_fix": False, "missing_packages": [],
           "probes": [], "work_dir": str(work)}
    if not files:
        rec["note"] = "no app file found"
        return rec

    vpy, env = make_venv(work)
    extra: list[Path] = []
    seen_reqs: set[str] = set()
    best = None

    for ai, app_file in enumerate(files[:MAX_APP_FILES]):
        req = nearest(app_file.parent, repo_dir, "requirements.txt")
        if req is None:
            py = nearest(app_file.parent, repo_dir, "pyproject.toml")
            req = py
        if req is None:
            root_req = repo_dir / "requirements.txt"
            req = root_req if root_req.is_file() else repo_dir
        if str(req) not in seen_reqs:
            seen_reqs.add(str(req))
            ok = install(vpy, req, repo_dir, env, work, f"a{ai}_req", rec["installs"])
        else:
            ok = True
        if not ok:
            log = work / f"install_minimal_a{ai}.log"
            ok2, secs, why = run(
                [vpy, "-m", "pip", "install", "--retries", "5", "--timeout", "60",
                 "fastapi", "uvicorn", "pydantic"],
                app_file.parent, env, log, 300)
            rec["repairs"].append("minimal fastapi/uvicorn/pydantic fallback: " + ("ok" if ok2 else "failed"))
        # root requirements as a fallback/add-on for nested apps
        root_req = repo_dir / "requirements.txt"
        if root_req.is_file() and req != root_req and str(root_req) not in seen_reqs:
            seen_reqs.add(str(root_req))
            install(vpy, root_req, repo_dir, env, work, f"a{ai}_rootreq", rec["installs"])

        roots = candidate_roots(app_file, repo_dir)
        probes = []
        for ri, root in enumerate(roots):
            pr = probe(vpy, root, repo_dir, extra, env, work, f"a{ai}_r{ri}")
            probes.append(pr)
            if not pr["data"].get("entry") and pr["data"].get("errors"):
                pass
        rec["probes"].extend([{"root": p["root"], "ok": p["ok"], "seconds": p["seconds"],
                               "entry": p["data"].get("entry"),
                               "route_count": len(p["data"].get("routes") or []),
                               "error": p["data"].get("error")} for p in probes])

        # repair loop
        for repair_i in range(MAX_REPAIRS + 1):
            cand = [p for p in probes if p["data"].get("entry") and (p["data"].get("routes") or [])]
            if cand:
                best = max(cand, key=lambda p: len(p["data"].get("routes") or []))
                break
            miss = missing_modules(probes)
            changed = False
            for name in miss[:4]:
                if name in ("app", "main", "api", "src", "backend", "application", "server"):
                    continue
                local = local_package(repo_dir, name)
                if local is not None and local not in extra:
                    extra.append(local)
                    rec["repairs"].append(f"local path for {name}: {local.relative_to(repo_dir)}")
                    rec["local_paths"].append(str(local.relative_to(repo_dir)))
                    changed = True
                    continue
                pkg = PINS.get(name, ALIASES.get(name, name))
                rec["missing_packages"].append(pkg)
                log = work / f"install_missing_{name}.log"
                ok, secs, why = run([vpy, "-m", "pip", "install", "--retries", "5",
                                     "--timeout", "60", pkg], repo_dir, env, log, 300)
                rec["repairs"].append(f"pip install {pkg}: {'ok' if ok else 'failed'}")
                changed = True
            if env_errors(probes) and not rec["env_fix"]:
                env.update(DUMMY_ENV)
                rec["env_fix"] = True
                rec["repairs"].append("dummy environment for import-time config")
                changed = True
            if not changed:
                break
            probes = []
            for ri, root in enumerate(roots):
                pr = probe(vpy, root, repo_dir, extra, env, work, f"a{ai}_r{ri}_p{repair_i+1}")
                probes.append(pr)
            rec["probes"].extend([{"root": p["root"], "ok": p["ok"], "seconds": p["seconds"],
                                   "entry": p["data"].get("entry"),
                                   "route_count": len(p["data"].get("routes") or []),
                                   "error": p["data"].get("error")} for p in probes])
        if best:
            break

    if best:
        rec["success"] = True
        rec["entry"] = best["data"].get("entry")
        rec["route_count"] = len(best["data"].get("routes") or [])
        if rec["env_fix"]:
            rec["category"] = "env_fix"
        elif rec["missing_packages"]:
            rec["category"] = "missing_dep"
        elif rec["local_paths"]:
            rec["category"] = "local_path"
        else:
            rec["category"] = "path_only"
    rec["seconds"] = round(time.time() - t0, 1)
    return rec


def main() -> int:
    failures = []
    with (ROOT / "analysis/out/runnability/attempts.csv").open(newline="") as fh:
        bands = {(r["repo"], r["cell"]): r["band"] for r in csv.DictReader(fh)}
    for line in (ROOT / "analysis/out/runnability/restoration_results.jsonl").read_text().splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if not r.get("recovery"):
            failures.append(r)

    done = set()
    if OUT.is_file():
        for line in OUT.read_text().splitlines():
            try:
                x = json.loads(line)
                done.add((x["repo"], x["cell"]))
            except Exception:
                pass
    todo = [r for r in failures if (r["repo"], r["cell"]) not in done]
    only = os.environ.get("APPROOT_ONLY", "").strip()
    if only:
        keep = set(only.split(","))
        todo = [r for r in todo if r["repo"] in keep]
    limit = int(os.environ.get("APPROOT_LIMIT", "0") or 0)
    if limit:
        todo = todo[:limit]

    print(f"TODO {len(todo)} of {len(failures)} failures", flush=True)
    for i, r in enumerate(todo, 1):
        while not mem_ok():
            print("waiting for RAM", flush=True)
            time.sleep(30)
        repo, cell = r["repo"], r["cell"]
        original = "install" if not r.get("install_ok") else "probe"
        print(f"START {i}/{len(todo)} {repo} {cell} {original}", flush=True)
        try:
            rec = attempt(repo, cell, bands.get((repo, cell), ""), original)
        except Exception as e:
            rec = {"repo": repo, "cell": cell, "original_failure": original,
                   "success": False, "category": "error", "error": repr(e)}
        with OUT.open("a") as fh:
            fh.write(json.dumps(rec) + "\n")
        # keep logs, drop the heavy work tree
        logdir = LOGS / f"{repo}__{cell}"
        logdir.mkdir(parents=True, exist_ok=True)
        work = Path(rec.get("work_dir", ""))
        if work.is_dir() and WORK in work.parents:
            for p in list(work.glob("install*.log")) + list(work.glob("probe*.log")) + list(work.glob("probe*.json")):
                try:
                    shutil.copy2(p, logdir / p.name)
                except Exception:
                    pass
            shutil.rmtree(work, ignore_errors=True)
        (logdir / "summary.json").write_text(json.dumps(rec, indent=1))
        print(f"DONE {i}/{len(todo)} {repo} success={rec.get('success')} "
              f"entry={rec.get('entry')} routes={rec.get('route_count')} "
              f"category={rec.get('category')}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
