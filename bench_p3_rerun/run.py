#!/usr/bin/env python3
"""Drive benchmark cells and write one row per cell.

  python run.py --version p3_per_request,p3_startup --rate 40,80,160 --reps 10 \
      --strict-rate 40 --drift-every 10 --drift-version p3_per_request \
      --drift-rate 40 --out results/p3_full.tsv

Every (version, rate, rep) cell in one invocation goes into one schedule that
is shuffled with a fixed seed, so versions and rates are interleaved in time.
Each cell gets a fresh uvicorn process on pinned cores, a discarded warmup run,
the measured k6 window, a stop, and a cooldown.

Two kinds of problems are handled differently.

MEASUREMENT problems make a row untrustworthy. The run STOPS (exit 1), with
no retry, because retrying until a cell "looks right" would bias the data:
  - any non-200 response, or a 200 whose body is not from the expected version
  - the manipulation check fails: p3_startup loaded the model more than once,
    or p3_per_request served more requests than it loaded models
  - a cell at a --strict-rate (expected below capacity) has fidelity < 0.98,
    dropped iterations, or timeouts
Cells at other rates may saturate; they get status `saturated`, not an abort.

HANG / INFRASTRUCTURE problems mean no measurement was taken. The attempt is
killed, discarded, and the same cell is run again on a fresh server (up to
BENCH_RETRIES=2 extra attempts; the row records `attempts`):
  - the server does not start, dies, or stops answering
  - k6 hangs, crashes, or writes no summary
  - the cell exceeds its time budget (watchdog), or the machine suspended
A server or k6 that will not EXIT after its results are saved is killed and the
run moves on: the result is kept. A port that stays blocked is skipped (the
next port is used).

On top of that, a supervisor process watches a heartbeat. If the runner itself
freezes (no progress for BENCH_STALL_S seconds) or crashes, the supervisor
kills it and everything it started, and restarts it with --resume: cells
already written are skipped, the same randomized order continues. At most
BENCH_MAX_RESTARTS=3 restarts.

Exit codes: 0 done, 1 stopped (see the FATAL line and <out>.meta.json),
2 usage or preflight problem (nothing was measured).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import random
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_MODEL = HERE / "model.npy"
KIT_FILES = ["apps.py", "serve.py", "run.py", "harness.js", "knee.py",
             "prepare.py", "run_p3.sh", "run_all.sh", "requirements.txt"]

WARMUP_MS = int(os.environ.get("BENCH_WARMUP_MS", "5000"))
WINDOW_MS = int(os.environ.get("BENCH_WINDOW_MS", "20000"))
COOLDOWN_MS = int(os.environ.get("BENCH_COOLDOWN_MS", "5000"))
PORT = int(os.environ.get("BENCH_PORT", "8801"))
SERVER_CORES = os.environ.get("SERVER_CORES", "")
K6_CORES = os.environ.get("K6_CORES", "")
K6 = os.environ.get("K6_PATH", "") or shutil.which("k6") or "/usr/bin/k6"
PYTHON = os.environ.get("PYTHON", sys.executable)
MODEL = Path(os.environ.get("P3_MODEL_PATH", str(DEFAULT_MODEL)))
FIDELITY = 0.98
SEED = 20261203

# Time limits (seconds). Every blocking step has one, so nothing waits forever.
START_S = 90                      # server start to healthy
K6_GRACE_S = 15                   # harness.js gracefulStop
K6_SLACK_S = 60                   # k6 startup/teardown margin
STOP_TERM_S, STOP_KILL_S = 10, 10  # SIGTERM wait, then SIGKILL wait


def k6_budget(ms: int) -> float:
    return ms / 1000 + K6_GRACE_S + K6_SLACK_S


CELL_BUDGET_S = int(START_S + k6_budget(WARMUP_MS) + k6_budget(WINDOW_MS)
                    + 2 * (STOP_TERM_S + STOP_KILL_S) + 60)
STALL_S = int(os.environ.get("BENCH_STALL_S", CELL_BUDGET_S + 120))
RETRIES = int(os.environ.get("BENCH_RETRIES", "2"))
MAX_RESTARTS = int(os.environ.get("BENCH_MAX_RESTARTS", "3"))

COLS = ["cell_id", "version", "rate", "rep", "is_drift", "order", "attempts",
        "status", "p99", "p95", "avg", "reqs", "ok_reqs", "rate_achieved",
        "rate_ok", "dropped", "timeouts", "bad_status", "bad_body",
        "model_loads", "cpu_ms_per_req", "peak_rss_kb", "started_at", "error",
        "server_cores", "k6_cores", "window_ms", "delay_ms",
        "model_bytes", "model_sha256"]

# Values that must be identical for rows to share one output file.
COMPARABLE = ["host", "server_cores", "k6_cores", "window_ms", "warmup_ms",
              "cooldown_ms", "model_bytes", "model_sha256", "python",
              "packages", "k6_version", "config_hash"]

EXIT_OK, EXIT_FATAL, EXIT_USAGE, EXIT_INFRA, EXIT_CRASH = 0, 1, 2, 4, 5


class Fatal(Exception):
    """A measurement problem: the data would be untrustworthy. No retry."""


class Retryable(Exception):
    """A hang or infrastructure failure: no measurement was taken. Retry."""


class Usage(Exception):
    """Bad arguments or environment, found before anything was measured."""


def _on_signal(signum, _frame):
    raise Fatal(f"received signal {signal.Signals(signum).name}; run interrupted")


def _on_alarm(_signum, _frame):
    raise Retryable(f"cell watchdog: no result within {CELL_BUDGET_S}s")


def now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def log(msg: str) -> None:
    print(msg, flush=True)


# ------------------------------------------------------------------ preflight
def parse_cpus(spec: str, name: str) -> set[int]:
    if not spec.strip():
        raise Usage(f"{name} is not set (e.g. {name}=2,4); see host_check.sh")
    out: set[int] = set()
    try:
        for part in spec.split(","):
            part = part.strip()
            if "-" in part:
                a, b = part.split("-")
                out.update(range(int(a), int(b) + 1))
            else:
                out.add(int(part))
    except ValueError:
        raise Usage(f"{name}={spec!r} is not a CPU list like 2,4 or 2-3")
    return out


def read_cpu_list(path: str) -> set[int]:
    try:
        return parse_cpus(Path(path).read_text().strip(), path)
    except (OSError, Usage):
        return set()


def check_cores() -> dict:
    server = parse_cpus(SERVER_CORES, "SERVER_CORES")
    k6 = parse_cpus(K6_CORES, "K6_CORES")
    if server & k6:
        raise Usage(f"SERVER_CORES and K6_CORES overlap on CPU {sorted(server & k6)}")
    allowed = os.sched_getaffinity(0)
    online = read_cpu_list("/sys/devices/system/cpu/online") or allowed
    for cpu in sorted(server | k6):
        if cpu not in online:
            raise Usage(f"CPU {cpu} is not online (online: {sorted(online)})")
        if cpu not in allowed:
            raise Usage(f"CPU {cpu} is outside this shell's allowed CPU set {sorted(allowed)}")
    for cpu in server:
        sib = read_cpu_list(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
        if sib & k6:
            raise Usage(f"server CPU {cpu} shares a physical core with k6 CPU "
                        f"{sorted(sib & k6)}; pick CPUs on different cores")
    gov = {}
    for cpu in sorted(server | k6):
        f = Path(f"/sys/devices/system/cpu/cpu{cpu}/cpufreq/scaling_governor")
        gov[str(cpu)] = f.read_text().strip() if f.exists() else "n/a"
    return gov


def server_env_versions() -> dict:
    code = ("import json,sys,importlib.metadata as m;"
            "print(json.dumps({'python':sys.version.split()[0],"
            "'packages':{p:m.version(p) for p in "
            "['fastapi','starlette','uvicorn','anyio','numpy']}}))")
    try:
        res = subprocess.run([PYTHON, "-c", code], capture_output=True,
                             text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise Usage(f"cannot run server python {PYTHON}: {e}")
    if res.returncode != 0:
        raise Usage(f"server python {PYTHON} lacks a package:\n{res.stderr[-600:]}\n"
                    f"install with: {PYTHON} -m pip install -r requirements.txt")
    info = json.loads(res.stdout)
    pins = {}
    req = HERE / "requirements.txt"
    if req.exists():
        for line in req.read_text().splitlines():
            line = line.split("#")[0].strip()
            if "==" in line:
                k, v = line.split("==", 1)
                pins[k.strip().lower()] = v.strip()
    bad = {k: (info["packages"].get(k), v) for k, v in pins.items()
           if info["packages"].get(k) != v}
    if bad and os.environ.get("ALLOW_VERSION_MISMATCH") != "1":
        raise Usage("installed versions differ from requirements.txt "
                    + ", ".join(f"{k} {have} != {want}" for k, (have, want) in bad.items())
                    + f"\nfix: {PYTHON} -m pip install -r requirements.txt")
    return info


def k6_version() -> str:
    if not (Path(K6).is_file() or shutil.which(K6)):
        raise Usage(f"k6 not found at K6_PATH={K6}")
    try:
        res = subprocess.run([K6, "version"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise Usage(f"k6 does not run: {e}")
    if res.returncode != 0:
        raise Usage(f"k6 version failed: {res.stderr[-300:]}")
    return res.stdout.strip().splitlines()[0]


def model_info(need: bool) -> dict:
    if not MODEL.is_file():
        if need:
            raise Usage(f"model not found: {MODEL}\nrun: {PYTHON} prepare.py --mb 100")
        return {"model_path": str(MODEL), "model_bytes": "", "model_sha256": ""}
    size = MODEL.stat().st_size
    want = os.environ.get("EXPECT_MODEL_BYTES")
    if want and int(want) != size:
        raise Usage(f"model {MODEL} is {size} bytes, expected {want}. "
                    "Wrong model size; delete it and rerun prepare.py.")
    return {"model_path": str(MODEL), "model_bytes": size,
            "model_sha256": sha256(MODEL)}


def mem_available() -> int:
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) * 1024
    return 0


def check_memory(versions: list[str], model_bytes) -> dict:
    """p3_per_request can hold one array per busy worker thread (40 by
    default) at saturation. If that cannot fit, the server gets OOM-killed
    mid-run, so refuse before measuring anything."""
    avail = mem_available()
    need = 0
    if model_bytes and "p3_per_request" in versions:
        need = 42 * int(model_bytes) + (512 << 20)
    elif model_bytes:
        need = 2 * int(model_bytes) + (512 << 20)
    if need and avail < need and os.environ.get("ALLOW_LOW_MEMORY") != "1":
        raise Usage(f"only {avail >> 20} MiB RAM available; p3_per_request can need "
                    f"~{need >> 20} MiB at saturation (40 worker threads x model). "
                    "Close other programs, or set ALLOW_LOW_MEMORY=1 to accept "
                    "the risk of an out-of-memory kill.")
    return {"mem_available_mb": avail >> 20, "mem_needed_mb": need >> 20}


def pids_on_port(port: int) -> list[int]:
    """PIDs listening on 127.0.0.1:port, via /proc (no ss/lsof needed)."""
    inodes = set()
    for tbl in ("/proc/net/tcp", "/proc/net/tcp6"):
        try:
            lines = Path(tbl).read_text().splitlines()[1:]
        except OSError:
            continue
        for ln in lines:
            f = ln.split()
            if len(f) > 9 and f[3] == "0A" and int(f[1].rsplit(":", 1)[1], 16) == port:
                inodes.add(f[9])
    pids = []
    for p in Path("/proc").iterdir():
        if not p.name.isdigit():
            continue
        try:
            for fd in (p / "fd").iterdir():
                tgt = os.readlink(fd)
                if tgt.startswith("socket:[") and tgt[8:-1] in inodes:
                    pids.append(int(p.name))
                    break
        except OSError:
            continue
    return pids



# ------------------------------------------------------------------ processes
ABANDONED: list[int] = []   # pids that would not die even after SIGKILL
PORTS_USED: list[int] = [PORT]


def kill_group(proc: subprocess.Popen, term_s: float = STOP_TERM_S,
               kill_s: float = STOP_KILL_S) -> bool:
    """SIGTERM the process group, then SIGKILL. Bounded; never raises
    TimeoutExpired. True if the process is gone."""
    if proc.poll() is not None:  # already exited and reaped: its pid may be reused
        return True
    for sig, wait_s in ((signal.SIGTERM, term_s), (signal.SIGKILL, kill_s)):
        try:
            os.killpg(proc.pid, sig)
        except (ProcessLookupError, PermissionError):
            pass
        try:
            proc.wait(timeout=wait_s)
            return True
        except subprocess.TimeoutExpired:
            continue
    return False


def kill_quietly(proc: subprocess.Popen, what: str, term_s: float = STOP_TERM_S) -> None:
    """Stop a process; if it will not exit, kill it, and if even that does not
    work, leave it behind and keep going. Never raises."""
    try:
        gone = kill_group(proc, term_s)
    except BaseException as e:  # noqa: BLE001  (e.g. the watchdog fired mid-stop)
        log(f"    warning: stopping {what} was interrupted ({e}); sending SIGKILL")
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        gone = proc.poll() is not None
    if not gone:
        ABANDONED.append(proc.pid)
        log(f"    warning: {what} (pid {proc.pid}) did not exit even after SIGKILL; "
            "left behind, moving on")


def our_pids() -> list[int]:
    """Benchmark servers and k6 runs started from this folder."""
    marks = (str(HERE / "serve.py"), str(HERE / "harness.js"))
    out = []
    for p in Path("/proc").iterdir():
        if not p.name.isdigit() or int(p.name) == os.getpid():
            continue
        try:
            cmd = (p / "cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace")
        except OSError:
            continue
        if any(m in cmd for m in marks):
            out.append(int(p.name))
    return out


def reap_ours() -> None:
    for pid in our_pids():
        try:
            os.kill(pid, signal.SIGKILL)
            log(f"    killed leftover benchmark process {pid}")
        except (ProcessLookupError, PermissionError):
            pass


def port_listening(port: int | None = None) -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port or PORT)) == 0


def ensure_port_free() -> None:
    """A leftover server would answer /health for the new one. Kill ours; if
    the port still does not free up, move to the next port and carry on."""
    global PORT
    for _ in range(20):
        if not port_listening():
            return
        holders = pids_on_port(PORT)
        mine = set(our_pids())
        for pid in holders:
            if pid in mine:
                log(f"    killing leftover benchmark server pid {pid} on port {PORT}")
                try:
                    os.kill(pid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    pass
        for _ in range(25):
            if not port_listening():
                return
            time.sleep(0.2)
        log(f"    port {PORT} stays busy (pids {holders or 'unknown'}); using port {PORT + 1}")
        PORT += 1
        PORTS_USED.append(PORT)
    raise Retryable("no free port found in 20 tries")


# ------------------------------------------------------------------ server
def http_get(path: str, timeout: float = 10.0) -> tuple[int, bytes]:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}{path}", timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def tail(path: Path, n: int = 1500) -> str:
    try:
        return path.read_text(errors="replace")[-n:]
    except OSError:
        return ""


class Server:
    def __init__(self, version: str, logfile: Path):
        self.version = version
        self.logfile = logfile
        self.proc: subprocess.Popen | None = None
        self._fh = None
        self.stop_note = ""

    def __enter__(self) -> "Server":
        try:
            ensure_port_free()
            self.logfile.parent.mkdir(parents=True, exist_ok=True)
            self._fh = open(self.logfile, "w")
            env = {**os.environ, "PORT": str(PORT), "P3_MODEL_PATH": str(MODEL),
                   "PYTHONUNBUFFERED": "1"}
            cmd = ["taskset", "-c", SERVER_CORES, PYTHON, str(HERE / "serve.py"),
                   "--version", self.version, "--port", str(PORT)]
            self.proc = subprocess.Popen(cmd, cwd=str(HERE), env=env,
                                         stdin=subprocess.DEVNULL, stdout=self._fh,
                                         stderr=subprocess.STDOUT,
                                         start_new_session=True)
            self._wait_health()
        except BaseException:
            self.__exit__(None, None, None)
            raise
        return self

    def alive(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def _wait_health(self) -> None:
        end = time.monotonic() + START_S
        while time.monotonic() < end:
            if not self.alive():
                raise Retryable(f"server {self.version} exited with code "
                                f"{self.proc.returncode} during startup:\n{tail(self.logfile)}")
            try:
                st, _ = http_get("/health", timeout=1)
                if st == 200:
                    return
            except OSError:
                pass
            time.sleep(0.2)
        raise Retryable(f"server {self.version} not healthy after {START_S}s:\n"
                        f"{tail(self.logfile)}")

    def health(self) -> dict:
        last = ""
        for _ in range(3):
            if not self.alive():
                raise Retryable(f"server died:\n{tail(self.logfile)}")
            try:
                st, body = http_get("/health", timeout=20)
                if st == 200:
                    return json.loads(body)
                last = f"HTTP {st}"
            except (OSError, ValueError) as e:
                last = str(e)
            time.sleep(1)
        raise Retryable(f"server stopped answering /health ({last})")

    def _proc_file(self, name: str) -> str:
        try:
            return Path(f"/proc/{self.proc.pid}/{name}").read_text()
        except OSError:
            raise Retryable(f"server process vanished:\n{tail(self.logfile)}")

    def cpu_ticks(self) -> int:
        f = self._proc_file("stat").rsplit(")", 1)[1].split()
        return int(f[11]) + int(f[12])  # utime + stime, all threads

    def peak_rss_kb(self) -> int:
        for line in self._proc_file("status").splitlines():
            if line.startswith("VmHWM:"):
                return int(line.split()[1])
        return 0

    def __exit__(self, *_exc) -> bool:
        # Stopping must never cost a result that was already collected: this
        # never raises, and a server that will not die is left behind.
        if self.proc is not None:
            t0 = time.monotonic()
            n_abandoned = len(ABANDONED)
            kill_quietly(self.proc, f"server {self.version}")
            if len(ABANDONED) > n_abandoned:
                self.stop_note = "server would not exit; left behind"
            elif time.monotonic() - t0 > STOP_TERM_S - 0.5:
                self.stop_note = "server ignored SIGTERM; killed"
        if self._fh is not None:
            try:
                self._fh.close()
            except OSError:
                pass
        return False


def probe(srv: Server, expected_size: int | None) -> str:
    """One request before load: right server, right version, right JSON."""
    try:
        st, body = http_get("/work", timeout=60)
    except OSError as e:
        raise Retryable(f"/work probe got no answer: {e}")
    if st != 200:
        raise Fatal(f"/work probe returned HTTP {st}: {body[:300]!r}\n{tail(srv.logfile)}")
    try:
        data = json.loads(body)
    except ValueError:
        raise Fatal(f"/work probe returned non-JSON: {body[:300]!r}")
    if data.get("version") != srv.version or data.get("ok") is not True:
        raise Retryable(f"/work answered {data!r}, expected version {srv.version}; "
                        "another server holds the port")
    if expected_size is not None and srv.version.startswith("p3_") \
            and data.get("size") != expected_size:
        raise Fatal(f"/work size {data.get('size')} != model elements {expected_size}")
    return hashlib.sha256(body).hexdigest()


# ------------------------------------------------------------------ k6
def metric(metrics: dict, name: str) -> dict | None:
    """k6 v1+ exports metric values flat; older k6 nests them under 'values'."""
    m = metrics.get(name)
    if not isinstance(m, dict):
        return None
    inner = m.get("values")
    return inner if isinstance(inner, dict) else m


def read_summary(path: Path) -> dict | None:
    try:
        metrics = json.loads(path.read_text()).get("metrics", {})
    except (OSError, ValueError):
        return None
    return metrics if metric(metrics, "http_reqs") is not None else None


def run_k6(rate: int, duration_ms: int, out_json: Path, version: str) -> dict:
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.unlink(missing_ok=True)  # never read a previous cell's summary
    k6log = out_json.with_suffix(".log")
    env = {**os.environ, "TARGET_URL": f"http://127.0.0.1:{PORT}",
           "RATE": str(rate), "DURATION_MS": str(duration_ms),
           "TARGET_PATH": "/work", "EXPECT_VERSION": version,
           "K6_NO_USAGE_REPORT": "true"}
    cmd = ["taskset", "-c", K6_CORES, K6, "run", "--quiet", "--no-color",
           "--no-usage-report", "--summary-export", str(out_json),
           str(HERE / "harness.js")]
    budget = k6_budget(duration_ms)
    with open(k6log, "w") as fh:
        proc = subprocess.Popen(cmd, env=env, stdin=subprocess.DEVNULL, stdout=fh,
                                stderr=subprocess.STDOUT, start_new_session=True)
        try:
            rc = proc.wait(timeout=budget)
        except subprocess.TimeoutExpired:
            rc = None
        finally:
            if proc.poll() is None:  # timeout, watchdog or signal: never leave k6 running
                kill_quietly(proc, "k6", term_s=2)

    metrics = read_summary(out_json)
    note = ""
    if rc is None:
        if metrics is None:
            raise Retryable(f"k6 hung for {budget:.0f}s without a summary; killed it")
        log("    note: k6 wrote its summary but did not exit; killed it, keeping the summary")
        note = "k6 hung after its summary and was killed (cpu_ms_per_req includes the wait)"
    elif rc != 0:
        raise Retryable(f"k6 exited {rc}:\n{tail(k6log, 800)}")
    if metrics is None:
        raise Retryable(f"k6 wrote no usable summary:\n{tail(k6log, 400)}")

    reqs_m = metric(metrics, "http_reqs")
    dur = metric(metrics, "http_req_duration")
    if not reqs_m.get("count") or not dur:
        raise Retryable(f"k6 summary has no requests (rate {rate}); server unreachable?")
    reqs = int(reqs_m["count"])
    cnt = {}
    for name in ("resp_bad_status", "resp_no_response", "resp_bad_body"):
        m = metric(metrics, name)
        if m is None or "count" not in m:
            raise Fatal(f"k6 summary lacks {name}; is harness.js the kit version?")
        cnt[name] = int(m["count"])
    dropped_m = metric(metrics, "dropped_iterations")  # only present if > 0
    dropped = int(dropped_m.get("count", 0)) if dropped_m else 0
    for key in ("p(99)", "p(95)", "avg"):
        if dur.get(key) is None:
            raise Fatal(f"k6 summary lacks http_req_duration {key}")
    ok = reqs - cnt["resp_bad_status"] - cnt["resp_no_response"] - cnt["resp_bad_body"]
    secs = duration_ms / 1000
    return {"p99": dur["p(99)"], "p95": dur["p(95)"], "avg": dur["avg"],
            "reqs": reqs, "ok_reqs": ok,
            "rate_achieved": round(reqs / secs, 4), "rate_ok": round(ok / secs, 4),
            "dropped": dropped, "timeouts": cnt["resp_no_response"],
            "bad_status": cnt["resp_bad_status"], "bad_body": cnt["resp_bad_body"],
            "_note": note}


def check_responses(k: dict, what: str) -> None:
    if k["bad_status"]:
        raise Fatal(f"{what}: {k['bad_status']} non-200 responses (app error); "
                    "see the server log")
    if k["bad_body"]:
        raise Fatal(f"{what}: {k['bad_body']} responses from the wrong version")


# ------------------------------------------------------------------ cells
def suspend_clock() -> float:
    """Grows only while the machine is suspended."""
    return time.clock_gettime(time.CLOCK_BOOTTIME) - time.clock_gettime(time.CLOCK_MONOTONIC)


def cell_tag(cell: dict) -> str:
    return (f"{cell['version']}_{cell['rate']}_"
            f"{'drift' if cell['is_drift'] else 'rep'}{cell['rep']}")


def run_cell(cell: dict, tmp: Path, logs: Path, expected_size: int | None,
             strict: bool, attempt: int) -> dict:
    v, rate = cell["version"], cell["rate"]
    tag = cell_tag(cell)
    s0 = suspend_clock()
    started = now()
    with Server(v, logs / f"{tag}_try{attempt}.log") as srv:
        resp_hash = probe(srv, expected_size)
        warm = run_k6(rate, WARMUP_MS, tmp / "warmup.json", v)
        check_responses(warm, f"{tag} warmup")
        if not srv.alive():
            raise Retryable(f"server died during warmup:\n{tail(srv.logfile)}")
        loads0 = srv.health()["loads"]
        cpu0 = srv.cpu_ticks()
        k = run_k6(rate, WINDOW_MS, tmp / f"k6_{tag}.json", v)
        if not srv.alive():
            raise Retryable(f"server died during the window (out of memory? check "
                            f"`journalctl -k | tail`):\n{tail(srv.logfile)}")
        cpu1 = srv.cpu_ticks()
        health = srv.health()
        rss = srv.peak_rss_kb()
    # From here on the measurement is in hand; the server is already stopped
    # (or abandoned if it refused to die).
    if suspend_clock() - s0 > 2.0:
        raise Retryable("the machine was suspended during the cell")
    check_responses(k, tag)

    loads = health["loads"] - loads0
    if v == "p3_startup" and health["loads"] != 1:
        raise Fatal(f"{tag}: manipulation check failed: startup version loaded "
                    f"the model {health['loads']} times (expected 1)")
    if v == "p3_per_request" and loads < k["ok_reqs"]:
        raise Fatal(f"{tag}: manipulation check failed: {k['ok_reqs']} requests "
                    f"served but only {loads} model loads")

    saturated = (k["dropped"] > 0 or k["timeouts"] > 0
                 or k["rate_ok"] < FIDELITY * rate)
    if saturated and strict:
        raise Fatal(f"{tag}: below-capacity cell is saturated (rate_ok "
                    f"{k['rate_ok']} vs offered {rate}, dropped {k['dropped']}, "
                    f"timeouts {k['timeouts']}). The host is not quiet or the "
                    "rate is above capacity. Nothing was averaged; rerun the set.")
    hz = os.sysconf("SC_CLK_TCK")
    return {**cell, **k, "status": "saturated" if saturated else "ok",
            "attempts": attempt, "model_loads": loads, "peak_rss_kb": rss,
            "started_at": started,
            "cpu_ms_per_req": round((cpu1 - cpu0) / hz * 1000 / max(k["ok_reqs"], 1), 4),
            "error": "; ".join(x for x in (warm["_note"] and "warmup: " + warm["_note"],
                                           k.pop("_note"), srv.stop_note) if x),
            "_resp_hash": resp_hash,
            "_thread_limit": health.get("thread_limit")}


class InfraExhausted(Exception):
    pass


def attempt_cell(cell: dict, tmp: Path, logs: Path, expected_size: int | None,
                 strict: bool, beat, retries_log: list, save_meta) -> dict:
    tag = cell_tag(cell)
    for attempt in range(1, RETRIES + 2):
        beat(f"{tag} attempt {attempt}")
        signal.alarm(CELL_BUDGET_S)
        try:
            return run_cell(cell, tmp, logs, expected_size, strict, attempt)
        except Retryable as e:
            signal.alarm(0)
            msg = str(e).strip().splitlines()[0][:300]
            log(f"    RETRY {tag}: attempt {attempt} discarded ({msg})")
            retries_log.append({"cell": tag, "attempt": attempt, "at": now(),
                                "reason": str(e)[:1500]})
            save_meta()
            reap_ours()
            time.sleep(COOLDOWN_MS / 1000)
        finally:
            signal.alarm(0)
    raise InfraExhausted(f"{tag} hung or crashed on all {RETRIES + 1} attempts; "
                         "last reason in meta.json retries")


# ------------------------------------------------------------------ files
def keep_nonempty(path: Path) -> bool:
    return path.exists() and path.stat().st_size > 0


def open_table(path: Path):
    if keep_nonempty(path):
        data = path.read_bytes()
        if not data.endswith(b"\n"):  # a row cut off by a kill: drop it
            with open(path, "r+b") as fh:
                fh.truncate(data.rfind(b"\n") + 1)
            log(f"    dropped a half-written last line in {path.name}")
        lines = path.read_text().splitlines()
        if lines:
            if lines[0].split("\t") != COLS:
                raise Usage(f"{path} exists with a different column layout; "
                            "move it away (do not mix old and new rows)")
            return path.open("a")
    fh = path.open("w")
    fh.write("\t".join(COLS) + "\n")
    fh.flush()
    return fh


def done_keys(path: Path) -> set[tuple]:
    if not keep_nonempty(path):
        return set()
    with open(path, newline="") as fh:
        return {(r["version"], int(r["rate"]), int(r["rep"]))
                for r in csv.DictReader(fh, delimiter="\t")
                if r.get("rep") and r.get("p99")}


def write_row(fh, row: dict, meta: dict) -> None:
    row = {**row, **{k: meta[k] for k in ("server_cores", "k6_cores", "window_ms",
                                          "delay_ms", "model_bytes", "model_sha256")}}
    row["cell_id"] = f"{row['version']}_{row['rate']}"
    fh.write("\t".join(str(row.get(c, "")) for c in COLS) + "\n")
    fh.flush()
    os.fsync(fh.fileno())


def kit_hashes() -> dict:
    return {f: sha256(HERE / f)[:16] for f in KIT_FILES if (HERE / f).exists()}


def git_commit() -> str:
    try:
        r = subprocess.run(["git", "-C", str(HERE), "rev-parse", "HEAD"],
                           capture_output=True, text=True, timeout=10)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def build_meta(versions: list[str], args) -> dict:
    gov = check_cores()
    env = server_env_versions()
    k6v = k6_version()
    need_model = any(v.startswith("p3_") for v in versions)
    mi = model_info(need_model)
    mem = check_memory(versions, mi["model_bytes"])
    hashes = kit_hashes()
    cfg = hashlib.sha256(json.dumps(
        {"kit": hashes, "warmup": WARMUP_MS, "window": WINDOW_MS,
         "cooldown": COOLDOWN_MS, "delay": os.environ.get("P2_DELAY_MS", "50")},
        sort_keys=True).encode()).hexdigest()[:16]
    return {
        "host": socket.gethostname(),
        "kernel": os.uname().release,
        "server_cores": SERVER_CORES, "k6_cores": K6_CORES,
        "governor": gov,
        "loadavg_at_start": Path("/proc/loadavg").read_text().strip(),
        **mem,
        "python": env["python"], "packages": env["packages"],
        "python_path": PYTHON, "k6_version": k6v, "k6_path": K6,
        "delay_ms": os.environ.get("P2_DELAY_MS", "50"),
        "window_ms": WINDOW_MS, "warmup_ms": WARMUP_MS, "cooldown_ms": COOLDOWN_MS,
        "endpoint": "/work", "port": PORT, **mi,
        "kit_files": hashes, "config_hash": cfg, "git_commit": git_commit(),
        "seed": args.seed,
        "limits_s": {"cell_budget": CELL_BUDGET_S, "stall": STALL_S,
                     "retries": RETRIES, "max_restarts": MAX_RESTARTS},
    }


def check_meta_compatible(meta_path: Path, meta: dict, out_path: Path) -> list:
    """Appending is allowed only to a file made under identical conditions."""
    if not keep_nonempty(out_path):
        return []
    if not meta_path.exists():
        raise Usage(f"{out_path} exists without {meta_path.name}; cannot prove the "
                    "rows are comparable. Move it away.")
    old = json.loads(meta_path.read_text())
    diff = [k for k in COMPARABLE if old.get(k) != meta.get(k)]
    if diff:
        raise Usage(f"{out_path} was made under different conditions ({', '.join(diff)}). "
                    "Do not mix runs; move the old file away.")
    return old.get("invocations", [])


def paths_for(out: str) -> dict:
    out_path = Path(out).resolve()
    return {"out": out_path,
            "meta": out_path.with_suffix(".meta.json"),
            "drift": out_path.with_suffix(".drift.tsv"),
            "tmp": out_path.parent / ".k6",
            "logs": out_path.parent / "logs" / out_path.stem,
            "beat": out_path.parent / ".k6" / f"{out_path.stem}.heartbeat"}


# ------------------------------------------------------------------ supervisor
def supervise(argv: list[str], out: str) -> int:
    """Run the worker; restart it (resuming) if it freezes or crashes."""
    P = paths_for(out)
    P["beat"].parent.mkdir(parents=True, exist_ok=True)
    stop_now = []

    def on_sig(signum, _f):
        stop_now.append(signum)

    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        if signal.getsignal(sig) is not signal.SIG_IGN:
            signal.signal(sig, on_sig)

    restarts, resume, why = 0, False, ""
    while True:
        P["beat"].write_text(f"{time.time()} supervisor start\n")
        cmd = [sys.executable, str(HERE / "run.py"), *argv, "--worker"]
        if resume:
            cmd.append("--resume")
        child = subprocess.Popen(cmd, start_new_session=True, stdin=subprocess.DEVNULL)
        rc = None
        while True:
            if stop_now:
                log(f"SUPERVISOR: got {signal.Signals(stop_now[0]).name}; stopping the run")
                kill_quietly(child, "runner", term_s=20)
                reap_ours()
                return EXIT_FATAL
            rc = child.poll()
            if rc is not None:
                break
            try:
                age = time.time() - P["beat"].stat().st_mtime
            except OSError:
                age = 0.0
            if age > STALL_S:
                why = f"runner made no progress for {age:.0f}s (limit {STALL_S}s)"
                log(f"\nSUPERVISOR: {why}; killing it")
                kill_quietly(child, "runner", term_s=5)
                rc = None
                break
            time.sleep(2)

        if rc in (EXIT_OK, EXIT_FATAL, EXIT_USAGE):
            return rc
        if rc is not None:
            why = {EXIT_INFRA: "a cell kept hanging or crashing"}.get(
                rc, f"runner crashed (exit {rc})")
        reap_ours()
        mark_killed(P["meta"], why)
        restarts += 1
        if restarts > MAX_RESTARTS:
            print(f"\nFATAL: gave up after {MAX_RESTARTS} restarts ({why}). Rows written "
                  f"so far are in {P['out']}; fix the host and rerun the step.",
                  file=sys.stderr, flush=True)
            return EXIT_FATAL
        log(f"SUPERVISOR: restart {restarts}/{MAX_RESTARTS} ({why}); resuming the "
            "same schedule, finished cells are kept")
        resume = True
        time.sleep(COOLDOWN_MS / 1000)


def mark_killed(meta_path: Path, why: str) -> None:
    try:
        meta = json.loads(meta_path.read_text())
        inv = meta.get("invocations", [])
        if inv and inv[-1].get("status") == "running":
            inv[-1].update(status=f"killed by supervisor: {why}", finished_at=now())
            tmpm = meta_path.with_suffix(".tmp")
            tmpm.write_text(json.dumps(meta, indent=2) + "\n")
            tmpm.replace(meta_path)
    except (OSError, ValueError):
        pass


# ------------------------------------------------------------------ worker
def worker(args, versions, rates, strict) -> int:
    P = paths_for(args.out)
    P["tmp"].mkdir(parents=True, exist_ok=True)

    def beat(msg: str) -> None:
        try:
            P["beat"].write_text(f"{time.time()} {msg}\n")
        except OSError:
            pass

    beat("worker start")
    try:
        meta = build_meta(versions + ([args.drift_version] if args.drift_every else []), args)
        beat("preflight done")
        invocations = check_meta_compatible(P["meta"], meta, P["out"])
        done = done_keys(P["out"]) if args.resume else set()
        drift_done = ({rep for (_v, _r, rep) in done_keys(P["drift"])}
                      if args.resume and args.drift_every else set())
        fh = open_table(P["out"])
        dfh = open_table(P["drift"]) if args.drift_every else None
    except Usage as e:
        print(f"PREFLIGHT FAILED: {e}", file=sys.stderr, flush=True)
        return EXIT_USAGE

    expected_size = None
    if meta["model_bytes"]:
        r = subprocess.run(
            [PYTHON, "-c", "import numpy as np,sys;"
             "print(np.load(sys.argv[1], mmap_mode='r').shape[0])", str(MODEL)],
            capture_output=True, text=True, timeout=120)
        if r.returncode == 0:
            expected_size = int(r.stdout.strip())

    cells = [{"version": v, "rate": r, "rep": i, "is_drift": 0}
             for v in versions for r in rates for i in range(1, args.reps + 1)]
    random.Random(args.seed).shuffle(cells)
    inv = {"started_at": now(), "argv": sys.argv[1:], "cells": len(cells),
           "resumed": bool(args.resume), "skipped_done": len(done),
           "order": [f"{c['version']}@{c['rate']}#{c['rep']}" for c in cells],
           "status": "running", "retries": []}
    invocations.append(inv)
    meta["invocations"] = invocations

    def save_meta() -> None:
        inv["abandoned_pids"] = ABANDONED
        meta["ports_used"] = PORTS_USED
        tmpm = P["meta"].with_suffix(".tmp")
        tmpm.write_text(json.dumps(meta, indent=2) + "\n")
        tmpm.replace(P["meta"])

    save_meta()
    total = len(cells) + (len(cells) // args.drift_every if args.drift_every else 0)
    log(f"== {P['out'].name}: {len(cells)} cells"
        + (f" + {total - len(cells)} drift" if args.drift_every else "")
        + (f", resuming ({len(done)} already done)" if args.resume else "")
        + f", ~{total * (WARMUP_MS + WINDOW_MS + COOLDOWN_MS + 8000) / 60000:.0f} min ==")

    ran = 0
    code = EXIT_OK
    try:
        for n, cell in enumerate(cells, 1):
            cell["order"] = n
            if (cell["version"], cell["rate"], cell["rep"]) not in done:
                row = attempt_cell(cell, P["tmp"], P["logs"], expected_size,
                                   cell["rate"] in strict, beat, inv["retries"], save_meta)
                meta.setdefault("response_sha256", {})[cell["version"]] = row.pop("_resp_hash")
                meta["thread_limit"] = row.pop("_thread_limit")
                write_row(fh, row, meta)
                ran += 1
                save_meta()
                log(f"[{n}/{len(cells)}] {cell['version']} {cell['rate']} rep{cell['rep']} "
                    f"{row['status']:9s} p99={row['p99']:.1f}ms ok/s={row['rate_ok']} "
                    f"drop={row['dropped']} timeouts={row['timeouts']} "
                    f"loads={row['model_loads']} cpu/req={row['cpu_ms_per_req']}ms"
                    + (f" (attempt {row['attempts']})" if row["attempts"] > 1 else ""))
                beat(f"cooldown after {n}")
                time.sleep(COOLDOWN_MS / 1000)

            if args.drift_every and n % args.drift_every == 0:
                k = n // args.drift_every
                if k in drift_done:
                    continue
                dcell = {"version": args.drift_version, "rate": args.drift_rate,
                         "rep": k, "is_drift": 1, "order": n}
                drow = attempt_cell(dcell, P["tmp"], P["logs"], expected_size, True,
                                    beat, inv["retries"], save_meta)
                drow.pop("_resp_hash"), drow.pop("_thread_limit")
                write_row(dfh, drow, meta)
                log(f"    drift #{k} {args.drift_version} {args.drift_rate} "
                    f"p99={drow['p99']:.1f}ms ok/s={drow['rate_ok']}")
                beat(f"cooldown after drift {k}")
                time.sleep(COOLDOWN_MS / 1000)
    except Fatal as e:
        code, msg = EXIT_FATAL, f"FATAL: {e}"
    except InfraExhausted as e:
        code, msg = EXIT_INFRA, f"HUNG: {e}"
    except Exception as e:  # noqa: BLE001  a bug or an odd OS error: let the supervisor retry
        code, msg = EXIT_CRASH, f"CRASH ({type(e).__name__}): {e}"
    finally:
        fh.close()
        if dfh:
            dfh.close()

    if code != EXIT_OK:
        inv.update(status=f"stopped after {ran} new cells: {msg}"[:2000], finished_at=now())
        save_meta()
        print(f"\n{msg}\n{ran} new rows were written to {P['out']} this attempt.",
              file=sys.stderr, flush=True)
        return code

    inv.update(status="complete", finished_at=now())
    save_meta()
    if ABANDONED:
        log(f"note: {len(ABANDONED)} process(es) would not exit and were left behind: "
            f"{ABANDONED}")
    log(f"wrote {P['out']} ({len(done) + ran} rows)"
        + (f" and {P['drift'].name}" if dfh else ""))
    return EXIT_OK


# ------------------------------------------------------------------ main
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", required=True, help="one version or a comma list")
    ap.add_argument("--rate", required=True, help="one integer rate or a comma list")
    ap.add_argument("--reps", type=int, default=10)
    ap.add_argument("--out", required=True)
    ap.add_argument("--strict-rate", default="",
                    help="comma list of rates expected below capacity: any saturation is fatal")
    ap.add_argument("--drift-every", type=int, default=0,
                    help="run the fixed drift cell after every N measured cells")
    ap.add_argument("--drift-version", default="")
    ap.add_argument("--drift-rate", type=int, default=0)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--preflight", action="store_true",
                    help="only check the host, tools, cores, model and memory")
    ap.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--resume", action="store_true", help=argparse.SUPPRESS)
    args = ap.parse_args()

    try:
        versions = [v for v in args.version.split(",") if v]
        known = {"p2_block", "p2_thread", "p2_async", "p3_per_request", "p3_startup"}
        if not versions or set(versions) - known:
            raise Usage(f"unknown version in {args.version!r}; known: {sorted(known)}")
        try:
            rates = [int(r) for r in args.rate.split(",")]
            strict = {int(r) for r in args.strict_rate.split(",") if r}
        except ValueError:
            raise Usage(f"rates must be integers, got --rate {args.rate!r}")
        if any(r <= 0 for r in rates) or args.reps <= 0:
            raise Usage("rates and --reps must be positive")
        if args.drift_every and (args.drift_version not in known or args.drift_rate <= 0):
            raise Usage("--drift-every needs --drift-version and a positive --drift-rate")
        if min(WARMUP_MS, WINDOW_MS) <= 0 or COOLDOWN_MS < 0:
            raise Usage("BENCH_WARMUP_MS / BENCH_WINDOW_MS must be > 0")
    except Usage as e:
        print(f"PREFLIGHT FAILED: {e}", file=sys.stderr, flush=True)
        return EXIT_USAGE

    if args.preflight:
        try:
            meta = build_meta(versions, args)
            ensure_port_free()
        except (Usage, Retryable) as e:
            print(f"PREFLIGHT FAILED: {e}", file=sys.stderr, flush=True)
            return EXIT_USAGE
        log(json.dumps({k: meta[k] for k in ("host", "server_cores", "k6_cores",
                                             "governor", "python", "packages",
                                             "k6_version", "model_bytes",
                                             "mem_available_mb", "mem_needed_mb",
                                             "limits_s")}, indent=2))
        log("preflight ok")
        return EXIT_OK

    if not args.worker:
        return supervise(sys.argv[1:], args.out)

    signal.signal(signal.SIGALRM, _on_alarm)
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        if signal.getsignal(sig) is not signal.SIG_IGN:
            signal.signal(sig, _on_signal)
    try:
        return worker(args, versions, rates, strict)
    except Fatal as e:
        print(f"\nFATAL: {e}", file=sys.stderr, flush=True)
        return EXIT_FATAL
    except Exception:  # noqa: BLE001  unexpected: exit code 1 would mean "fatal"
        import traceback
        traceback.print_exc()
        return EXIT_CRASH


if __name__ == "__main__":
    raise SystemExit(main())
