#!/usr/bin/env python3
"""run_bp_grid.py — breaking-point grid at 0.75, 1.0, 1.25, 1.5x each version's knee.

Usage:
  python run_bp_grid.py --s1-knee 4000 --s2-knee 3000 --port 8799 --reps 3

Environment (all optional):
  PYTHON, K6_PATH        interpreter / k6 binary
  REVIEWGATE_DB          read-only benchmark database
  BP_RESULTS_DIR         directory for per-cell logs and k6 summaries
  BP_SERVER_CORES, BP_K6_CORES   taskset core lists (default 0,2,4 / 6)
  WARMUP_MS, WINDOW_MS, COOLDOWN_MS   k6 phase lengths
"""
import argparse, json, os, re, shutil, subprocess, sys, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = os.environ.get("PYTHON", "python3")
K6 = os.environ.get("K6_PATH", shutil.which("k6") or "k6")
HARNESS = HERE / "k6" / "harness.js"
CELLS_DIR = Path(os.environ.get("BP_RESULTS_DIR", str(HERE / "results" / "cells")))
WARMUP = int(os.environ.get("WARMUP_MS", "10000"))
WINDOW = int(os.environ.get("WINDOW_MS", "30000"))
COOLDOWN = int(os.environ.get("COOLDOWN_MS", "10000"))
MULTIPLIERS = [0.75, 1.0, 1.25, 1.5]
TSV_COLUMNS = "app\tknee\tmultiplier\trate\trep\tp99\tfidelity\tachieved\tdropped"


def pin(env_name, fallback):
    raw = os.environ.get(env_name, fallback)
    try:
        available = sorted(os.sched_getaffinity(0))
    except (AttributeError, OSError):
        available = list(range(os.cpu_count() or 1))
    wanted = [int(x) for x in re.findall(r"\d+", raw)]
    cores = [c for c in wanted if c in available]
    if not cores and available:
        cores = [available[0]]
    return cores


def prefixed(cmd, cores):
    if cores and shutil.which("taskset"):
        return ["taskset", "-c", ",".join(str(c) for c in cores)] + cmd
    return cmd


def start_server(app_module, port):
    CELLS_DIR.mkdir(parents=True, exist_ok=True)
    cmd = prefixed(
        [PY, "-m", "uvicorn", app_module, "--host", "127.0.0.1", "--port", str(port),
         "--workers", "1", "--log-level", "warning", "--no-access-log"],
        pin("BP_SERVER_CORES", "0,2,4"),
    )
    log = CELLS_DIR / f"bp_{app_module.replace(':','_')}_{port}.log"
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
    import signal
    if proc.poll() is not None:
        return
    proc.send_signal(signal.SIGTERM)
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=10)


def run_k6(rate, port):
    CELLS_DIR.mkdir(parents=True, exist_ok=True)
    summary = CELLS_DIR / f"bp_summary_{int(time.time()*1000)}_{rate}.json"
    env = {**os.environ,
           "TARGET_URL": f"http://127.0.0.1:{port}",
           "RATE": str(rate),
           "WARMUP_MS": str(WARMUP),
           "WINDOW_MS": str(WINDOW),
           "COOLDOWN_MS": str(COOLDOWN),
           "SUMMARY_FILE": str(summary),
    }
    cmd = prefixed([K6, "run", "--quiet", str(HARNESS)], pin("BP_K6_CORES", "6"))
    proc = subprocess.Popen(cmd, cwd=str(HERE), env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    timed_out = False
    try:
        out, err = proc.communicate(timeout=(WARMUP + WINDOW + COOLDOWN) / 1000 + 60)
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
        raise RuntimeError(
            f"k6 produced no usable summary at {rate} req/s "
            f"(rc={proc.returncode}, timeout={timed_out}): {err.strip()[-1000:]}"
        )
    if proc.returncode != 0:
        print(f"    WARNING: k6 exited {proc.returncode} at {rate} req/s", file=sys.stderr)
    return data, proc.returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--s1-knee", type=int, required=True)
    ap.add_argument("--s2-knee", type=int, required=True)
    ap.add_argument("--port", type=int, default=8799)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--out", default="bp_results.tsv")
    args = ap.parse_args()

    knees = {"s1_sync_app:app": args.s1_knee, "s2_sync_app:app": args.s2_knee}
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if not out_path.exists() or out_path.stat().st_size == 0:
        out_path.write_text(TSV_COLUMNS + "\n")
    results = []

    for app_module, knee in knees.items():
        print(f"\n{'='*60}")
        print(f"App: {app_module}, Knee: {knee} req/s")
        print(f"{'='*60}")

        for mult in MULTIPLIERS:
            rate = int(knee * mult)
            print(f"\n  Multiplier {mult}x -> {rate} req/s ({args.reps} reps)")

            proc = start_server(app_module, args.port)
            try:
                for rep in range(1, args.reps + 1):
                    print(f"    rep {rep}/{args.reps}...", flush=True, end=" ")
                    data, _rc = run_k6(rate, args.port)
                    p99 = (data.get("window") or {}).get("p99")
                    fid = data.get("load_fidelity")
                    achieved = data.get("achieved_rate") or 0
                    dropped = data.get("dropped_iterations", 0)
                    print(f"p99={p99} fid={fid} achieved={achieved:.0f} dropped={dropped}")
                    row = {
                        "app": app_module, "knee": knee, "multiplier": mult,
                        "rate": rate, "rep": rep, "p99": p99, "fidelity": fid,
                        "achieved": achieved, "dropped": dropped,
                    }
                    results.append(row)
                    with open(out_path, "a") as f:
                        f.write("\t".join(str(row[c]) for c in (
                            "app", "knee", "multiplier", "rate", "rep",
                            "p99", "fidelity", "achieved", "dropped")) + "\n")
            finally:
                stop_server(proc)

    print(f"\n{'='*60}")
    print(f"Grid complete. {len(results)} cells.")
    print(f"Results in {out_path}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
