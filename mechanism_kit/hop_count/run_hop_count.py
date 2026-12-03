#!/usr/bin/env python3
"""Hop-count experiment.

Cells: sync chains at depths 1, 2, 5, 7 and async chains at depths 2, 7 (the same
async control as the chain-depth experiment), at one offered rate, in randomized
order. Each cell boots a fresh uvicorn, applies k6 load for the measured window,
then sends probe requests and reads the hop count the app recorded for each one.

A cell passes when every probe reports the predicted hops and calls.
  sync   hops = calls = depth + 1
  async  hops = 1, calls = depth + 1

Output: TSV with one row per cell, plus p99 and fidelity from k6.
"""
import argparse
import json
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
GEN = Path(__file__).resolve().parent / "gen_app.py"
HARNESS = KIT / "shared" / "harness_cd.js"
RESULTS = KIT / "results" / "hop_count"
PORT = int(os.environ.get("HOP_PORT", "8799"))
COLUMNS = ["model", "depth", "rate", "rep", "p99", "p95", "fidelity", "dropped",
           "hops_expected", "hops_min", "hops_max", "calls_min", "calls_max",
           "check", "error"]
SYNC_DEPTHS = [1, 2, 5, 7]
ASYNC_DEPTHS = [2, 7]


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


def expected(model, depth):
    return (depth + 1, depth + 1) if model == "sync" else (1, depth + 1)


def stop(proc):
    if proc is None or proc.poll() is not None:
        return
    proc.send_signal(signal.SIGTERM)
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=10)


def get_json(url, timeout=5):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read())


def boot(model, depth, app_dir, log):
    env = {**os.environ, "CHAIN_DEPTH": str(depth), "CHAIN_MODEL": model, "CHAIN_APP_DIR": str(app_dir)}
    subprocess.run([sys.executable, str(GEN)], env=env, check=True, capture_output=True, text=True)
    cmd = prefixed([sys.executable, "-m", "uvicorn", "app:app", "--host", "127.0.0.1",
                    "--port", str(PORT), "--workers", "1", "--log-level", "warning",
                    "--no-access-log"], pin("SERVER_CORES", "0,2,4"))
    fh = open(log, "a")
    proc = subprocess.Popen(cmd, cwd=str(app_dir), env=env, stdout=fh, stderr=subprocess.STDOUT)
    deadline = time.time() + 30
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"server exited early rc={proc.returncode}; see {log}")
        try:
            get_json(f"http://127.0.0.1:{PORT}/data", timeout=2)
            return proc
        except Exception:
            time.sleep(0.3)
    stop(proc)
    raise RuntimeError(f"server not ready within 30 s; see {log}")


def run_k6(rate, warmup, window, cooldown, summary):
    env = {**os.environ, "TARGET_URL": f"http://127.0.0.1:{PORT}", "TARGET_PATH": "/data",
           "RATE": str(rate), "WARMUP_MS": str(warmup), "WINDOW_MS": str(window),
           "COOLDOWN_MS": str(cooldown), "SUMMARY_FILE": str(summary)}
    k6 = os.environ.get("K6_PATH") or shutil.which("k6") or "k6"
    cmd = prefixed([k6, "run", "--quiet", str(HARNESS)], pin("K6_CORES", "6"))
    proc = subprocess.run(cmd, cwd=str(KIT), env=env, capture_output=True, text=True,
                          timeout=(warmup + window + cooldown) / 1000 + 120)
    data = {}
    if summary.exists():
        try:
            data = json.loads(summary.read_text())
        finally:
            summary.unlink(missing_ok=True)
    if not data:
        raise RuntimeError(f"k6 gave no summary (rc={proc.returncode}): {proc.stderr.strip()[-300:]}")
    return data


def probe(n):
    hops, calls = [], []
    for _ in range(n):
        d = get_json(f"http://127.0.0.1:{PORT}/data")
        hops.append(d["hops"])
        calls.append(d["calls"])
    return hops, calls


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(RESULTS / "hop_count.tsv"))
    ap.add_argument("--rate", type=int, default=int(os.environ.get("HOP_RATE", "900")))
    ap.add_argument("--reps", type=int, default=int(os.environ.get("HOP_REPS", "10")))
    ap.add_argument("--probes", type=int, default=20)
    ap.add_argument("--seed", type=int, default=20261129)
    ap.add_argument("--smoke", action="store_true",
                    help="one sync and one async cell with short windows; checks the pipeline, not the numbers")
    args = ap.parse_args()

    warmup = int(os.environ.get("WARMUP_MS", "10000"))
    window = int(os.environ.get("WINDOW_MS", "30000"))
    cooldown = int(os.environ.get("COOLDOWN_MS", "10000"))
    rate = args.rate
    if args.smoke:
        cells = [{"model": "sync", "depth": 2, "rep": 1}, {"model": "async", "depth": 2, "rep": 1}]
        rate, warmup, window, cooldown = 200, 1000, 3000, 1000
        out_path = RESULTS / "smoke.tsv"
    else:
        cells = [{"model": "sync", "depth": d, "rep": r} for d in SYNC_DEPTHS for r in range(1, args.reps + 1)]
        cells += [{"model": "async", "depth": d, "rep": r} for d in ASYNC_DEPTHS for r in range(1, args.reps + 1)]
        out_path = Path(args.out)
    random.Random(args.seed).shuffle(cells)

    RESULTS.mkdir(parents=True, exist_ok=True)
    app_dir = RESULTS / "app"
    app_dir.mkdir(parents=True, exist_ok=True)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if not out_path.exists() or out_path.stat().st_size == 0:
        out_path.write_text("\t".join(COLUMNS) + "\n")
    print(f"{len(cells)} cells, rate={rate} req/s, windows={warmup}/{window}/{cooldown} ms -> {out_path}", flush=True)

    failed = 0
    proc = None
    try:
        for idx, cell in enumerate(cells, 1):
            model, depth = cell["model"], cell["depth"]
            hops_exp, calls_exp = expected(model, depth)
            print(f"[{idx}/{len(cells)}] {model} depth={depth} rep={cell['rep']}", flush=True)
            row = {c: "" for c in COLUMNS}
            row.update(model=model, depth=depth, rate=rate, rep=cell["rep"], hops_expected=hops_exp)
            try:
                proc = boot(model, depth, app_dir, RESULTS / f"server_{model}_d{depth}.log")
                time.sleep(2)
                summary = RESULTS / f"k6_summary_{int(time.time() * 1000)}.json"
                data = run_k6(rate, warmup, window, cooldown, summary)
                win = data.get("window") or {}
                row.update(p99=win.get("p99", ""), p95=win.get("p95", ""),
                           fidelity=data.get("load_fidelity", ""), dropped=data.get("dropped_iterations", 0))
                hops, calls = probe(args.probes)
                row.update(hops_min=min(hops), hops_max=max(hops), calls_min=min(calls), calls_max=max(calls))
                ok = all(h == hops_exp for h in hops) and all(c == calls_exp for c in calls)
                row["check"] = "ok" if ok else "MISMATCH"
                if not ok:
                    failed += 1
            except Exception as exc:
                row["check"] = "ERROR"
                row["error"] = str(exc).replace("\t", " ").replace("\n", " ")[:300]
                failed += 1
                print(f"  ERROR: {row['error']}", file=sys.stderr, flush=True)
            finally:
                stop(proc)
                proc = None
                time.sleep(3)
            with open(out_path, "a") as fh:
                fh.write("\t".join(str(row[c]) for c in COLUMNS) + "\n")
            print(f"  p99={row['p99']} hops={row['hops_min']}-{row['hops_max']} "
                  f"(expected {hops_exp}) calls={row['calls_min']}-{row['calls_max']} "
                  f"(expected {calls_exp}) check={row['check']}", flush=True)
    except KeyboardInterrupt:
        print("interrupted; partial TSV kept", file=sys.stderr)
        return 130
    finally:
        stop(proc)

    print(f"done: {len(cells) - failed}/{len(cells)} cells passed the hop check -> {out_path}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
