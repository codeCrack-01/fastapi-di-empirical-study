#!/usr/bin/env python3
"""run_chain_depth.py v2 -- randomized, interleaved chain-depth rerun.

Differences from v1 (the run that produced chain_results/results_chain_depth.tsv):

  * adds depth 1 as a true baseline and reruns depth 2;
  * adds an async-chain control (dep_2 .. dep_7 declared async);
  * randomizes the FULL cell list with a fixed seed, so the ten repetitions of
    one cell are interleaved rather than run as a consecutive block;
  * inserts drift-reference observations (sync depth 1 @ 600) across the run;
  * writes every observation, including outliers, with no trimming or cleanup.

Defaults reproduce the v1 window lengths. Set TIER2_FAST=1 for short windows.

Usage:
  PYTHON=/path/to/venv/bin/python python run_chain_depth.py \
      --out results_chain_depth_v2.tsv --seed 20261124
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import random
import re
import shutil
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = os.environ.get("PYTHON", "python3")
K6 = os.environ.get("K6_PATH", shutil.which("k6") or "k6")
HARNESS = Path(os.environ.get("HARNESS", str(HERE / "harness_cd.js")))
PORT = int(os.environ.get("CHAIN_PORT", "8799"))
ROUTE = "/data"
FAST = os.environ.get("TIER2_FAST", "0") == "1"
WARMUP = int(os.environ.get("WARMUP_MS", "5000" if FAST else "10000"))
WINDOW = int(os.environ.get("WINDOW_MS", "5000" if FAST else "30000"))
COOLDOWN = int(os.environ.get("COOLDOWN_MS", "2000" if FAST else "10000"))
REPS = int(os.environ.get("CHAIN_REPS", "10"))
N_REF = int(os.environ.get("CHAIN_N_REF", "5"))
RESULTS_DIR = Path(os.environ.get("CHAIN_RESULTS_DIR", str(HERE / "results")))
APP_DIR = Path(os.environ.get("CHAIN_APP_DIR", str(HERE)))
TSV_COLUMNS = "cell_id\tmodel\tdepth\trate\trep\tis_drift\tp99\tp95\tfidelity\tdropped\terror"

# The conditions the paper needs: sync baseline + rerun, and the async control.
SYNC_DEPTHS = (1, 2)
SYNC_RATES = (600, 900)
ASYNC_DEPTHS = (2, 7)
ASYNC_RATES = (900,)
REF_CONDITION = ("sync", 1, 600)


def pin(env_name: str, fallback: str) -> list[int]:
    raw = os.environ.get(env_name, fallback)
    try:
        available = sorted(os.sched_getaffinity(0))
    except (AttributeError, OSError):
        available = list(range(os.cpu_count() or 1))
    wanted = [int(x) for x in re.findall(r"\d+", raw)]
    cores = [c for c in wanted if c in available]
    return cores or ([available[0]] if available else [])


SERVER_CORES = pin("SERVER_CORES", "0,2,4")
K6_CORES = pin("K6_CORES", "6")


def prefixed(cmd: list[str], cores: list[int]) -> list[str]:
    if cores and shutil.which("taskset"):
        return ["taskset", "-c", ",".join(str(c) for c in cores)] + cmd
    return cmd


def stop_server(proc) -> None:
    if proc is None or proc.poll() is not None:
        return
    proc.send_signal(signal.SIGTERM)
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=10)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def package_version(name: str) -> str:
    try:
        return importlib.metadata.version(name)
    except Exception:
        return ""


def cpu_model() -> str:
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except Exception:
        pass
    return platform.processor()


def git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=str(HERE), text=True
        ).strip()
    except Exception:
        return ""


def write_provenance(out_path: Path, args: argparse.Namespace) -> None:
    db_path = APP_DIR / "data_cd.db"
    meta = {
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "argv": sys.argv,
        "git_commit": git_commit(),
        "host": {
            "platform": platform.platform(),
            "cpu_model": cpu_model(),
            "logical_cpus": os.cpu_count(),
            "affinity": sorted(os.sched_getaffinity(0)),
        },
        "pinning": {
            "server_cores": SERVER_CORES,
            "k6_cores": K6_CORES,
        },
        "versions": {
            "python": platform.python_version(),
            "fastapi": package_version("fastapi"),
            "anyio": package_version("anyio"),
            "uvicorn": package_version("uvicorn"),
            "starlette": package_version("starlette"),
        },
        "config": {
            "seed": args.seed,
            "reps": REPS,
            "n_ref": N_REF,
            "warmup_ms": WARMUP,
            "window_ms": WINDOW,
            "cooldown_ms": COOLDOWN,
            "fast": FAST,
            "sync_depths": parse_ints(args.sync_depths),
            "sync_rates": parse_ints(args.sync_rates),
            "async_depths": parse_ints(args.async_depths),
            "async_rates": parse_ints(args.async_rates),
            "ref_condition": REF_CONDITION,
            "route": ROUTE,
            "port": PORT,
        },
        "db": {
            "path": str(db_path),
            "exists": db_path.exists(),
            "bytes": db_path.stat().st_size if db_path.exists() else None,
            "sha256": sha256_file(db_path) if db_path.exists() else None,
        },
    }
    meta_path = out_path.parent / f"{out_path.stem}.meta.json"
    meta_path.write_text(json.dumps(meta, indent=2) + "\n")
    print(f"Provenance: {meta_path}", flush=True)


def boot(model: str, depth: int) -> subprocess.Popen:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    APP_DIR.mkdir(parents=True, exist_ok=True)
    env = {**os.environ,
           "CHAIN_DEPTH": str(depth),
           "CHAIN_MODEL": model,
           "CHAIN_APP_DIR": str(APP_DIR)}
    subprocess.run([PY, str(HERE / "gen_chain_depth.py")],
                   cwd=str(HERE), env=env, check=True, capture_output=True)
    cmd = prefixed(
        [PY, "-m", "uvicorn", "app:app", "--host", "127.0.0.1",
         "--port", str(PORT), "--workers", "1", "--log-level", "warning",
         "--no-access-log"], SERVER_CORES)
    log = RESULTS_DIR / f"server_{model}_d{depth}.log"
    fh = open(log, "a")
    proc = subprocess.Popen(cmd, cwd=str(APP_DIR), env=env,
                            stdout=fh, stderr=subprocess.STDOUT)
    deadline = time.time() + 30
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"server exited early rc={proc.returncode}; see {log}")
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{PORT}{ROUTE}", timeout=2) as r:
                if r.status == 200:
                    return proc
        except Exception:
            time.sleep(0.3)
    stop_server(proc)
    raise RuntimeError(f"server not ready within 30s; see {log}")


def run_k6(model: str, depth: int, rate: int) -> dict:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    summary = RESULTS_DIR / f"cd_summary_{model}_d{depth}_r{rate}_{int(time.time()*1000)}.json"
    env = {**os.environ,
           "TARGET_URL": f"http://127.0.0.1:{PORT}",
           "TARGET_PATH": ROUTE,
           "RATE": str(rate),
           "WARMUP_MS": str(WARMUP),
           "WINDOW_MS": str(WINDOW),
           "COOLDOWN_MS": str(COOLDOWN),
           "SUMMARY_FILE": str(summary)}
    cmd = prefixed([K6, "run", "--quiet", str(HARNESS)], K6_CORES)
    proc = subprocess.run(cmd, cwd=str(HERE), env=env, capture_output=True,
                          text=True, timeout=(WARMUP + WINDOW + COOLDOWN) / 1000 + 90)
    data = {}
    if summary.exists():
        try:
            data = json.loads(summary.read_text())
        except json.JSONDecodeError:
            data = {}
        finally:
            summary.unlink(missing_ok=True)
    if not data:
        raise RuntimeError(f"no k6 summary (rc={proc.returncode}): "
                           f"{(proc.stderr or '').strip()[-500:]}")
    return data


def parse_ints(raw: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", raw))


def build_cells(
    seed: int,
    sync_depths: tuple[int, ...] = SYNC_DEPTHS,
    sync_rates: tuple[int, ...] = SYNC_RATES,
    async_depths: tuple[int, ...] = ASYNC_DEPTHS,
    async_rates: tuple[int, ...] = ASYNC_RATES,
) -> list[dict]:
    cells = []
    for model, depths, rates in (("sync", sync_depths, sync_rates),
                                 ("async", async_depths, async_rates)):
        for depth in depths:
            for rate in rates:
                for rep in range(1, REPS + 1):
                    cells.append({"cell_id": f"{model}_d{depth}_{rate}",
                                  "model": model, "depth": depth,
                                  "rate": rate, "rep": rep, "is_drift": 0})
    for i in range(N_REF):
        model, depth, rate = REF_CONDITION
        cells.append({"cell_id": f"REF_{model}_d{depth}_{rate}",
                      "model": model, "depth": depth, "rate": rate,
                      "rep": i + 1, "is_drift": 1})
    random.Random(seed).shuffle(cells)
    return cells


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results_chain_depth_v2.tsv")
    ap.add_argument("--seed", type=int, default=20261124)
    ap.add_argument("--only", choices=("all", "sync", "async", "ref"), default="all")
    ap.add_argument("--sync-depths", default=",".join(str(x) for x in SYNC_DEPTHS))
    ap.add_argument("--sync-rates", default=",".join(str(x) for x in SYNC_RATES))
    ap.add_argument("--async-depths", default=",".join(str(x) for x in ASYNC_DEPTHS))
    ap.add_argument("--async-rates", default=",".join(str(x) for x in ASYNC_RATES))
    args = ap.parse_args()

    cells = build_cells(
        args.seed,
        parse_ints(args.sync_depths),
        parse_ints(args.sync_rates),
        parse_ints(args.async_depths),
        parse_ints(args.async_rates),
    )
    if args.only != "all":
        if args.only == "ref":
            cells = [c for c in cells if c["is_drift"]]
        else:
            cells = [c for c in cells if c["model"] == args.only and not c["is_drift"]]

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if not out_path.exists() or out_path.stat().st_size == 0:
        out_path.write_text(TSV_COLUMNS + "\n")

    print(f"Cells: {len(cells)} (seed={args.seed}, {REPS} reps/condition, "
          f"{N_REF} drift refs)")
    print(f"Windows: warmup={WARMUP}ms window={WINDOW}ms cooldown={COOLDOWN}ms")
    print(f"Output: {out_path}")
    write_provenance(out_path, args)
    proc = None
    try:
        for idx, cell in enumerate(cells, 1):
            print(f"[{idx}/{len(cells)}] {cell['cell_id']} rep "
                  f"{cell['rep']} (drift={cell['is_drift']})", flush=True)
            row = dict(cell)
            row.update(p99="", p95="", fidelity="", dropped="", error="")
            try:
                proc = boot(cell["model"], cell["depth"])
                time.sleep(2)
                data = run_k6(cell["model"], cell["depth"], cell["rate"])
                window = data.get("window") or {}
                row["p99"] = window.get("p99", "")
                row["p95"] = window.get("p95", "")
                row["fidelity"] = data.get("load_fidelity", "")
                row["dropped"] = data.get("dropped_iterations", 0)
            except Exception as exc:
                row["error"] = str(exc).replace("\t", " ").replace("\n", " ")[:300]
                print(f"  ERROR: {row['error']}", file=sys.stderr)
            finally:
                stop_server(proc)
                proc = None
                time.sleep(3)
            with open(out_path, "a") as fh:
                fh.write("\t".join(str(row[k]) for k in TSV_COLUMNS.split("\t")) + "\n")
            print(f"  p99={row['p99']} fidelity={row['fidelity']} "
                  f"dropped={row['dropped']}", flush=True)
    except KeyboardInterrupt:
        print("\nInterrupted; partial TSV retained.", file=sys.stderr)
        return 130
    write_provenance(out_path, args)
    print(f"\nDone. {len(cells)} rows appended to {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
