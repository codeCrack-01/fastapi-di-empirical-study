#!/usr/bin/env python3
"""find_knee.py v2 -- low-start doubling + bisection knee search.

The v1 script started at 1000 req/s and stopped as soon as fidelity dropped,
which failed on the heavy ReviewGate-R app (fidelity 0.40--0.56 at 1000).

v2 starts at 100 req/s, doubles until fidelity drops below the floor, then
bisects the bracket [last_good, first_bad] to --precision req/s. The knee is
the highest rate with fidelity >= the floor.

Usage:
  PYTHON=/path/to/venv/bin/python python find_knee.py \
      --app s1_sync_app:app --start 100 --precision 25 \
      --out s1_knee.json
"""
import argparse
import json
import os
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
HARNESS = HERE / "k6" / "harness.js"
CELLS_DIR = Path(os.environ.get("BP_RESULTS_DIR", str(HERE / "results" / "cells")))
WARMUP = int(os.environ.get("WARMUP_MS", "10000"))
WINDOW = int(os.environ.get("WINDOW_MS", "30000"))
COOLDOWN = int(os.environ.get("COOLDOWN_MS", "10000"))
FIDELITY_FLOOR = float(os.environ.get("BP_FIDELITY_FLOOR", "0.98"))


def pin(env_name, fallback):
    raw = os.environ.get(env_name, fallback)
    try:
        available = sorted(os.sched_getaffinity(0))
    except (AttributeError, OSError):
        available = list(range(os.cpu_count() or 1))
    wanted = [int(x) for x in re.findall(r"\d+", raw)]
    cores = [c for c in wanted if c in available]
    return cores or ([available[0]] if available else [])


def prefixed(cmd, cores):
    if cores and shutil.which("taskset"):
        return ["taskset", "-c", ",".join(str(c) for c in cores)] + cmd
    return cmd


def start_server(app_module, port):
    CELLS_DIR.mkdir(parents=True, exist_ok=True)
    cmd = prefixed(
        [PY, "-m", "uvicorn", app_module, "--host", "127.0.0.1", "--port", str(port),
         "--workers", "1", "--log-level", "warning", "--no-access-log"],
        pin("BP_SERVER_CORES", "0,2,4"))
    log = CELLS_DIR / f"knee_{app_module.replace(':','_')}_{port}.log"
    fh = open(log, "w")
    proc = subprocess.Popen(cmd, cwd=str(HERE), stdout=fh, stderr=subprocess.STDOUT)
    deadline = time.time() + 30
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"server exited early (rc={proc.returncode}); see {log}")
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1) as r:
                if r.status == 200:
                    return proc
        except Exception:
            time.sleep(0.1)
    proc.kill()
    raise RuntimeError(f"server not ready within 30s; see {log}")


def stop_server(proc):
    if proc is None or proc.poll() is not None:
        return
    proc.send_signal(signal.SIGTERM)
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=10)


def run_k6(rate, port):
    CELLS_DIR.mkdir(parents=True, exist_ok=True)
    summary = CELLS_DIR / f"knee_summary_{int(time.time()*1000)}_{rate}.json"
    env = {**os.environ,
           "TARGET_URL": f"http://127.0.0.1:{port}",
           "RATE": str(rate),
           "WARMUP_MS": str(WARMUP),
           "WINDOW_MS": str(WINDOW),
           "COOLDOWN_MS": str(COOLDOWN),
           "SUMMARY_FILE": str(summary)}
    cmd = prefixed([K6, "run", "--quiet", str(HARNESS)], pin("BP_K6_CORES", "6"))
    proc = subprocess.Popen(cmd, cwd=str(HERE), env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    timed_out = False
    try:
        out, err = proc.communicate(timeout=(WARMUP + WINDOW + COOLDOWN) / 1000 + 90)
    except subprocess.TimeoutExpired:
        timed_out = True
        proc.kill()
        out, err = proc.communicate()
    data = {}
    if summary.exists():
        try:
            data = json.loads(summary.read_text())
        except json.JSONDecodeError:
            data = {}
        finally:
            summary.unlink(missing_ok=True)
    if not data:
        raise RuntimeError(f"no k6 summary at {rate} req/s "
                           f"(rc={proc.returncode}, timeout={timed_out}): "
                           f"{err.strip()[-600:]}")
    return data


def probe(rate, port, results, phase):
    data = run_k6(rate, port)
    fid = data.get("load_fidelity", 0) or 0
    p99 = (data.get("window") or {}).get("p99")
    achieved = data.get("achieved_rate", 0) or 0
    print(f"  [{phase}] {rate:5d} req/s: fid={fid:.4f} p99={p99} "
          f"achieved={achieved:.0f}", flush=True)
    results.append({"phase": phase, "rate": rate, "fidelity": fid,
                    "p99": p99, "achieved": achieved})
    return fid


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--app", required=True, help="module:app (e.g. s1_sync_app:app)")
    ap.add_argument("--port", type=int, default=8799)
    ap.add_argument("--start", type=int, default=100)
    ap.add_argument("--max", type=int, default=10000)
    ap.add_argument("--precision", type=int, default=25)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    print(f"Knee search: {args.app}, start={args.start}, floor={FIDELITY_FLOOR}, "
          f"precision={args.precision}")
    results = []
    knee = None
    proc = start_server(args.app, args.port)
    try:
        # Phase 1: doubling until fidelity fails.
        rate = args.start
        last_good = 0
        first_bad = None
        while rate <= args.max:
            fid = probe(rate, args.port, results, "doubling")
            if fid >= FIDELITY_FLOOR:
                last_good = rate
                knee = rate
                rate *= 2
            else:
                first_bad = rate
                break
        # Phase 2: bisect the bracket.
        if first_bad is not None and last_good > 0:
            lo, hi = last_good, first_bad
            while hi - lo > args.precision:
                mid = (lo + hi) // 2
                fid = probe(mid, args.port, results, "bisect")
                if fid >= FIDELITY_FLOOR:
                    lo = mid
                    knee = mid
                else:
                    hi = mid
    finally:
        stop_server(proc)
        if args.out:
            out_path = Path(args.out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(
                {"app": args.app, "knee": knee, "floor": FIDELITY_FLOOR,
                 "precision": args.precision, "results": results}, indent=2))

    print(f"\nKnee for {args.app}: {knee} req/s")
    if args.out:
        print(f"Results written to {args.out}")
    return 0 if knee is not None else 1


if __name__ == "__main__":
    sys.exit(main())
