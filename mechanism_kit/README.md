# Mechanism kit: thread hops and the worker-thread limit

Two experiments that test whether the thread hop explains the cost of a synchronous
dependency. Run on the lab PC (Intel i7-14700, FastAPI 0.141.1).

The whole kit is self-contained. Every path is relative to this folder, and nothing
refers to a machine or user directory.

## 1. Setup (once per shell)

```bash
cd mechanism_kit
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
export PYTHON="$PWD/venv/bin/python"
export K6_PATH=/usr/bin/k6            # optional if k6 is on PATH
```

Then check the environment and the two self-tests:

```bash
"$PYTHON" preflight.py
```

Preflight must print `PREFLIGHT PASSED` before you run anything else. It checks the
Python version, the pinned packages, k6, the files, and the hardware. It then runs
two live tests: the hop app must report the predicted hop count, and the thread
limit must reach the app.

## 2. Run

```bash
./run_all.sh                 # both experiments, about 1 h 30 min
HOP_REPS=3 ./run_all.sh      # shorter hop run, about 50 min total
```

Or run each experiment on its own:

```bash
"$PYTHON" hop_count/run_hop_count.py          # about 60 min at 10 reps
"$PYTHON" limiter_sweep/run_limiter_sweep.py  # about 25 to 35 min
```

## 3. What each experiment measures

### Hop count

Each cell boots a fresh server. Its dependency chain has a set depth and runs either
synchronous or asynchronous dependencies. Load is applied at 900 req/s. Afterwards the
kit sends 20 probe requests and reads what the app recorded.

- A **call** is any dependency invocation.
- A **hop** is a call that ran on a worker thread instead of the event loop.

Predicted values per request:

| Chain | Calls | Hops | Why |
|---|---|---|---|
| sync, depth D | D + 1 | D + 1 | D sync intermediates, plus the sync leaf `get_db` |
| async, depth D | D + 1 | 1 | async intermediates stay on the loop; the sync leaf hops |

The leaf `get_db` is synchronous in both models, as in the chain-depth experiment, so
every async chain still makes one hop. The depths match the chain-depth experiment:
sync at 1, 2, 5, and 7, and async at 2 and 7.

A cell passes when all 20 probes match the prediction. Rows that do not match are
marked `MISMATCH` and the run exits non-zero.

Output: `results/hop_count/hop_count.tsv`, one row per cell (p99, p95, fidelity,
dropped, hop and call ranges, check).

### Limiter sweep

Runs the same doubling-and-bisection knee search as the breaking-point experiment
(fidelity floor 0.98, precision 25 req/s) on the S1 app, with the worker-thread
limit set to 8, 16, and 40.

Limit 8 is the default in the app, and it is the setting the measured knees (S1 600,
S2 500 req/s) were taken at, so it should reproduce that knee.

Output: `results/limiter/knee_limit_8.json`, `knee_limit_16.json`,
`knee_limit_40.json`, and a summary table at the end of the run.

Reading the result:

- Knee rises with the limit: the worker-thread pool is the bottleneck.
- Knee stays flat: the cost is a per-call handoff, not pool size.

## 4. Send back

The whole `results/` folder. The essential files are:

- `results/hop_count/hop_count.tsv`
- `results/limiter/knee_limit_8.json`, `knee_limit_16.json`, `knee_limit_40.json`

## 5. Things that will go wrong

- **Preflight says version mismatch.** You are not on the paper's stack. Recreate the
  venv with `requirements.txt`. Use `ALLOW_VERSION_MISMATCH=1` only for debugging.
- **Preflight warns about the CPU.** The numbers will not match the paper. Run on the
  i7-14700 lab PC.
- **Hop check is MISMATCH.** Look at `results/hop_count/server_<model>_d<depth>.log`.
- **No knee for a limit.** Look at `results/limiter/cells_limit_<N>/`. Do not lower the
  fidelity floor to force a result.
- **Port 8799 is busy.** Set `HOP_PORT` or stop the other server.
