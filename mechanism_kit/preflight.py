#!/usr/bin/env python3
"""Preflight for the mechanism kit. Run this before any experiment.

Checks, in order, and stops at the first failure:
  1. Python 3.10 or newer
  2. Packages import, and match the paper's pinned stack
     (FastAPI 0.141.1, Starlette 1.6.0, uvicorn 0.52.4)
  3. k6 is installed
  4. The kit files exist, and the limiter app reads THREAD_LIMIT
  5. Self-test: the hop-count app reports the predicted hops on a live server
  6. Self-test: THREAD_LIMIT reaches the app's worker-thread limiter

Set ALLOW_VERSION_MISMATCH=1 to continue when a package version differs.
Results from a different stack are not comparable with the paper.
"""
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

KIT = Path(__file__).resolve().parent
PINS = {"fastapi": "0.141.1", "starlette": "1.6.0", "uvicorn": "0.52.4"}
PAPER_CPU = "i7-14700"
REQUIRED = [
    "shared/harness_cd.js",
    "hop_count/gen_app.py",
    "hop_count/run_hop_count.py",
    "limiter_sweep/run_limiter_sweep.py",
    "limiter_sweep/bp_experiment/find_knee.py",
    "limiter_sweep/bp_experiment/make_benchmark_db.py",
    "limiter_sweep/bp_experiment/core_read.py",
    "limiter_sweep/bp_experiment/s1_sync_app.py",
    "limiter_sweep/bp_experiment/k6/harness.js",
]


def fail(msg):
    print(f"FAIL: {msg}", file=sys.stderr)
    sys.exit(1)


def ok(msg):
    print(f"ok   {msg}", flush=True)


def check_python():
    if sys.version_info < (3, 10):
        fail(f"Python 3.10+ needed, found {sys.version.split()[0]}")
    ok(f"python {sys.version.split()[0]} ({sys.executable})")


def check_packages():
    import importlib.metadata as md
    mismatch = []
    for name, want in PINS.items():
        try:
            have = md.version(name)
        except md.PackageNotFoundError:
            fail(f"{name} is not installed; run: pip install -r {KIT / 'requirements.txt'}")
        if have != want:
            mismatch.append(f"{name} {have} (paper: {want})")
        else:
            ok(f"{name} {have}")
    for name in ("anyio", "aiosqlite", "pydantic"):
        try:
            ok(f"{name} {md.version(name)}")
        except md.PackageNotFoundError:
            fail(f"{name} is not installed; run: pip install -r {KIT / 'requirements.txt'}")
    if mismatch:
        msg = "version mismatch: " + "; ".join(mismatch)
        if os.environ.get("ALLOW_VERSION_MISMATCH") == "1":
            print(f"WARN {msg}", flush=True)
        else:
            fail(msg + " (set ALLOW_VERSION_MISMATCH=1 to continue anyway)")


def check_k6():
    k6 = os.environ.get("K6_PATH") or shutil.which("k6")
    if not k6:
        fail("k6 not found; install it or set K6_PATH")
    out = subprocess.run([k6, "version"], capture_output=True, text=True).stdout.splitlines()
    ok(f"k6 at {k6}: {out[0] if out else 'unknown version'}")


def check_host():
    model = "unknown"
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                model = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    if PAPER_CPU in model:
        ok(f"cpu: {model}")
    else:
        print(f"WARN cpu is '{model}', not the paper's {PAPER_CPU}; latency numbers will not be comparable", flush=True)


def check_files():
    missing = [f for f in REQUIRED if not (KIT / f).exists()]
    if missing:
        fail("missing kit files: " + ", ".join(missing))
    src = (KIT / "limiter_sweep/bp_experiment/s1_sync_app.py").read_text()
    if "THREAD_LIMIT" not in src:
        fail("s1_sync_app.py does not read THREAD_LIMIT")
    ok(f"{len(REQUIRED)} kit files present")


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def selftest_hop():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        gen = KIT / "hop_count/gen_app.py"
        port = free_port()
        for model, depth, want_hops, want_calls in [("sync", 2, 3, 3), ("async", 2, 1, 3)]:
            env = {**os.environ, "CHAIN_DEPTH": str(depth), "CHAIN_MODEL": model, "CHAIN_APP_DIR": str(tmp)}
            subprocess.run([sys.executable, str(gen)], env=env, check=True, capture_output=True)
            proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "app:app", "--host", "127.0.0.1",
                                     "--port", str(port), "--log-level", "warning"],
                                    cwd=tmp, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            try:
                data = None
                deadline = time.time() + 20
                while time.time() < deadline and data is None:
                    try:
                        with urllib.request.urlopen(f"http://127.0.0.1:{port}/data", timeout=2) as r:
                            data = json.loads(r.read())
                    except Exception:
                        time.sleep(0.2)
                if data is None:
                    fail(f"hop app ({model}, depth {depth}) did not answer: {proc.stderr.read().decode()[-300:]}")
                if (data["hops"], data["calls"]) != (want_hops, want_calls):
                    fail(f"hop app ({model}, depth {depth}) gave hops={data['hops']} calls={data['calls']}, "
                         f"expected hops={want_hops} calls={want_calls}")
                ok(f"hop self-test {model} depth {depth}: hops={data['hops']} calls={data['calls']}")
            finally:
                proc.kill()
                proc.wait()


def selftest_limiter():
    exp = KIT / "limiter_sweep/bp_experiment"
    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "reviewgate_ro.db"
        subprocess.run([sys.executable, str(exp / "make_benchmark_db.py"), "--out", str(db)],
                       check=True, capture_output=True)
        code = (
            "import asyncio, anyio.to_thread, s1_sync_app as m\n"
            "async def go():\n"
            "    async with m.lifespan(m.app):\n"
            "        print(anyio.to_thread.current_default_thread_limiter().total_tokens)\n"
            "asyncio.run(go())\n"
        )
        for limit in (16, 8):
            env = {**os.environ, "THREAD_LIMIT": str(limit), "REVIEWGATE_DB": str(db)}
            r = subprocess.run([sys.executable, "-c", code], cwd=str(exp), env=env,
                               capture_output=True, text=True)
            if r.returncode != 0:
                fail(f"limiter app failed to start: {r.stderr.strip()[-300:]}")
            got = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""
            if got != str(limit):
                fail(f"THREAD_LIMIT={limit} gave worker-thread limit {got!r}")
            ok(f"limiter self-test THREAD_LIMIT={limit}: worker-thread limit={got}")


def main():
    check_python()
    check_packages()
    check_k6()
    check_host()
    check_files()
    selftest_hop()
    selftest_limiter()
    print("\nPREFLIGHT PASSED")


if __name__ == "__main__":
    main()
