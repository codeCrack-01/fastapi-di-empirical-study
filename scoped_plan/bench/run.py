#!/usr/bin/env python3
"""Drive one benchmark cell.

Builds a fixed client-side load, runs it against an app version, and appends one
row with the timing plus the provenance needed to reproduce the cell.

Usage (works when only this folder was copied):
  python run.py --version p2_block --rate 20 --reps 10 \
      --out results/p2.tsv

The runner starts one uvicorn worker per cell on pinned cores, waits for
/health, runs the k6 window, then stops the server. Nothing else should be on
the pinned cores while it runs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TMP_DIR = Path(os.environ.get("BENCH_TMP", tempfile.gettempdir())) / "bench_k6"
DEFAULT_MODEL = HERE / "model.npy"

VERSIONS = {
    "p2": ["p2_block", "p2_thread", "p2_async"],
    "p3": ["p3_per_request", "p3_startup"],
}

WARMUP_MS = int(os.environ.get("BENCH_WARMUP_MS", "5000"))
WINDOW_MS = int(os.environ.get("BENCH_WINDOW_MS", "20000"))
COOLDOWN_MS = int(os.environ.get("BENCH_COOLDOWN_MS", "5000"))
PORT = int(os.environ.get("BENCH_PORT", "8801"))
SERVER_CORES = os.environ.get("SERVER_CORES", "0,2,4")
K6_CORES = os.environ.get("K6_CORES", "6")
K6 = os.environ.get("K6_PATH", "/usr/bin/k6")
PYTHON = os.environ.get("PYTHON", sys.executable)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def wait_health(deadline_s: float = 30.0) -> None:
    end = time.time() + deadline_s
    while time.time() < end:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=1) as r:
                if r.status == 200:
                    return
        except Exception:
            time.sleep(0.2)
    raise RuntimeError("server did not become healthy")


def port_free() -> bool:
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", PORT))
            return True
        except OSError:
            return False


def start(version: str) -> subprocess.Popen:
    env = {**os.environ, "PORT": str(PORT)}
    # Works both as `python -m scoped_plan.bench.run` and as `python run.py`
    # when the bench folder was copied standalone.
    serve_mod = __package__ + ".serve" if __package__ else "serve"
    cwd = str(ROOT) if __package__ else str(HERE)
    cmd = [
        "taskset", "-c", SERVER_CORES, PYTHON, "-m", serve_mod,
        "--version", version, "--port", str(PORT),
    ]
    proc = subprocess.Popen(cmd, cwd=cwd, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, start_new_session=True)
    try:
        wait_health()
    except RuntimeError:
        stop(proc)
        out = proc.stdout.read() if proc.stdout else ""
        raise RuntimeError(f"server failed to start:\n{out[-600:]}")
    return proc


def stop(proc: subprocess.Popen) -> None:
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        proc.wait(timeout=15)
    except Exception:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except Exception:
            pass


def metric_values(metrics: dict, name: str) -> dict:
    """k6 v2 exports metric values flat; older k6 nests them under 'values'."""
    m = metrics.get(name, {})
    if not isinstance(m, dict):
        return {}
    inner = m.get("values")
    return inner if isinstance(inner, dict) else m


def run_k6(rate: int, duration_ms: int, out_json: Path, path: str = "/work") -> dict:
    env = {
        **os.environ,
        "TARGET_URL": f"http://127.0.0.1:{PORT}",
        "RATE": str(rate),
        "DURATION_MS": str(duration_ms),
        "TARGET_PATH": path,
    }
    cmd = ["taskset", "-c", K6_CORES, K6, "run",
           "--quiet", "--summary-export", str(out_json), str(HERE / "harness.js")]
    res = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=300)
    if res.returncode != 0:
        return {"error": (res.stderr or res.stdout)[-400:]}
    data = json.loads(out_json.read_text())
    metrics = data.get("metrics", {})
    dur = metric_values(metrics, "http_req_duration")
    reqs = metric_values(metrics, "http_reqs")
    count = reqs.get("count")
    achieved = (count / (duration_ms / 1000)) if count else reqs.get("rate")
    dropped = metric_values(metrics, "dropped_iterations").get("count", "")
    return {
        "p99": dur.get("p(99)"),
        "p95": dur.get("p(95)"),
        "avg": dur.get("avg"),
        "reqs": count,
        "rate_achieved": achieved,
        "dropped": dropped,
        "error": "",
    }


def provenance(version: str) -> dict:
    model = Path(os.environ.get("P3_MODEL_PATH", str(DEFAULT_MODEL)))
    return {
        "host": socket.gethostname(),
        "server_cores": SERVER_CORES,
        "k6_cores": K6_CORES,
        "python": sys.version.split()[0],
        "delay_ms": os.environ.get("P2_DELAY_MS", "50"),
        "window_ms": WINDOW_MS,
        "warmup_ms": WARMUP_MS,
        "cooldown_ms": COOLDOWN_MS,
        "endpoint": "/work",
        "model_path": str(model),
        "model_bytes": model.stat().st_size if model.exists() else "",
        "model_sha256": sha256(model) if model.exists() else "",
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True)
    ap.add_argument("--rate", type=int, required=True)
    ap.add_argument("--reps", type=int, default=10)
    ap.add_argument("--out", required=True)
    ap.add_argument("--drift-every", type=int, default=10,
                    help="insert a drift cell after every N measured cells")
    args = ap.parse_args()

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    new = not out_path.exists()
    meta = provenance(args.version)

    cells = [{"version": args.version, "rate": args.rate, "rep": r,
              "is_drift": 0} for r in range(1, args.reps + 1)]
    random.Random(20261203).shuffle(cells)

    with out_path.open("a") as fh:
        if new:
            cols = ["cell_id", "version", "rate", "rep", "is_drift", "p99", "p95",
                    "avg", "reqs", "rate_achieved", "dropped", "error",
                    "server_cores", "k6_cores", "window_ms", "delay_ms",
                    "model_bytes", "model_sha256"]
            fh.write("\t".join(cols) + "\n")

        measured = 0
        for cell in cells:
            proc = start(cell["version"])
            try:
                # discarded warmup at the same rate, then the measured window
                run_k6(cell["rate"], WARMUP_MS, TMP_DIR / "warmup.json")
                summary = run_k6(cell["rate"], WINDOW_MS,
                                 TMP_DIR / f"k6_{cell['version']}_{cell['rate']}_{cell['rep']}.json")
            finally:
                stop(proc)
            measured += 1
            row = {**cell, **summary, **{k: meta[k] for k in
                   ("server_cores", "k6_cores", "window_ms", "delay_ms",
                    "model_bytes", "model_sha256")}}
            row["cell_id"] = f"{cell['version']}_{cell['rate']}"
            fh.write("\t".join(str(row.get(c, "")) for c in
                               ["cell_id", "version", "rate", "rep", "is_drift",
                                "p99", "p95", "avg", "reqs", "rate_achieved",
                                "dropped", "error", "server_cores", "k6_cores",
                                "window_ms", "delay_ms", "model_bytes",
                                "model_sha256"]) + "\n")
            fh.flush()
            print(f"[{measured}] {cell['version']} {cell['rate']} rep{cell['rep']} "
                  f"p99={summary.get('p99')} ach={summary.get('rate_achieved')} "
                  f"drop={summary.get('dropped')} {summary.get('error', '')[:80]}", flush=True)

            if args.drift_every and measured % args.drift_every == 0:
                proc = start(cell["version"])
                try:
                    run_k6(cell["rate"], WARMUP_MS, TMP_DIR / "warmup.json")
                    drift = run_k6(cell["rate"], WINDOW_MS, TMP_DIR / "k6_drift.json")
                finally:
                    stop(proc)
                print(f"    drift p99={drift.get('p99')}", flush=True)

    meta_path = out_path.with_suffix(".meta.json")
    meta_path.write_text(json.dumps(meta, indent=2) + "\n")
    print(f"wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
