#!/usr/bin/env python3
"""find_knee.py — find the breaking point (knee) for a ReviewGate-R app.

Runs k6 at increasing rates until load fidelity drops below 0.98.
The knee is the highest rate with fidelity >= 0.98.

Usage:
  python find_knee.py --app s1_sync_app:app --port 8799 --start 1000 --step 500 --max 10000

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
FIDELITY_FLOOR = 0.80


def pin(env_name, fallback):
    """Return a core list that actually exists on this machine.

    The original scripts hard-coded 0,2,4 / 6. On a different physical box
    those CPUs may be off-line (or affinity may restrict us), and `taskset`
    then fails before uvicorn/k6 ever starts.
    """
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
    summary = CELLS_DIR / f"knee_summary_{int(time.time()*1000)}_{rate}.json"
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
    ap.add_argument("--app", required=True, help="module:app (e.g. s1_sync_app:app)")
    ap.add_argument("--port", type=int, default=8799)
    ap.add_argument("--start", type=int, default=1000)
    ap.add_argument("--step", type=int, default=500)
    ap.add_argument("--max", type=int, default=10000)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    print(f"Finding knee for {args.app} on port {args.port}")
    print(f"Start={args.start}, step={args.step}, max={args.max}")
    print(f"Fidelity floor: {FIDELITY_FLOOR}")

    proc = start_server(args.app, args.port)
    print(f"Server started (pid={proc.pid})")

    knee = None
    rate = args.start
    results = []
    try:
        while rate <= args.max:
            print(f"  Testing {rate} req/s...", flush=True, end=" ")
            data, _rc = run_k6(rate, args.port)
            fid = data.get("load_fidelity", 0) or 0
            p99 = (data.get("window") or {}).get("p99")
            achieved = data.get("achieved_rate", 0) or 0
            print(f"fid={fid:.4f} p99={p99} achieved={achieved:.0f} req/s", flush=True)
            results.append({"rate": rate, "fidelity": fid, "p99": p99, "achieved": achieved})
            if fid >= FIDELITY_FLOOR:
                knee = rate
                rate += args.step
            else:
                print(f"  -> Fidelity dropped below {FIDELITY_FLOOR} at {rate} req/s")
                break
    finally:
        stop_server(proc)
        if args.out:
            out_path = Path(args.out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(
                {"app": args.app, "knee": knee, "results": results}, indent=2))

    print(f"\nKnee for {args.app}: {knee} req/s")
    if args.out:
        print(f"Results written to {args.out}")
    return knee if knee is not None else 0


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
