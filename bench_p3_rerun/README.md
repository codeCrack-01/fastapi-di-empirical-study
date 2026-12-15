# P3 rerun kit (self-contained, self-driving)

Standalone rerun kit for **Pattern 3 only** (P2 is already usable in
`scoped_results/p2.tsv`). Run it on the **quiet lab host**. Do not mix hosts or
model sizes in one comparison.

## Run it (one command)

Copy this whole folder (including `wheels/`) to the lab PC, then:

```bash
cd bench_p3_rerun
bash host_check.sh            # look at the sibling pairs, pick cores
bash run_all.sh 2,4 6         # SERVER_CORES K6_CORES [K6_PATH]
```

Pick server cores on different physical cores from the k6 core (no shared SMT
siblings); `run.py` refuses an overlapping or sibling split.
Optional but recommended before starting (needs sudo; the governor is recorded
in every `.meta.json` either way): `sudo cpupower frequency-set -g performance`.

`run_all.sh` detaches from the terminal, so you can close the terminal or the
SSH session. It blocks system sleep while it runs. It shows the log live;
Ctrl-C stops *watching*, not the run. Later:

```bash
cat results/STATUS            # RUNNING: <step> / DONE / FAILED at step: <step>
tail -f results/run_all.log
```

When it finishes, send back the one file `results/p3_rerun_<host>_<date>.tar.gz`.

## What it does, in order

1. **Setup**: builds `.venv` from the bundled `wheels/` without internet
   (FastAPI 0.141.1, Uvicorn 0.52.4, NumPy 2.3.5; built for CPython 3.15 on
   x86-64 Linux). If those wheels do not fit the lab's Python, it falls back
   to `pip install` over the internet. Note that NumPy 2.3.5 has no prebuilt
   wheel for 3.15 on PyPI, so that fallback needs a C compiler.
2. **Host check** -> `results/host_check.txt`.
3. **Model**: 100 MiB `float32` arange (`MODEL_MB` to change). `np.save` is
   deterministic: 100 MiB is always sha256 `64d8bf...aea5`. An existing
   `model.npy` of the wrong size or content is rebuilt, never used.
4. **Preflight**: cores online, disjoint, not siblings; k6 present; installed
   versions equal `requirements.txt`; port free; enough RAM for
   `p3_per_request` at saturation (40 worker threads x model, about 4.6 GiB
   for 100 MiB). Nothing is measured if any of this fails.
5. **Smoke**: both versions at 5 r/s.
6. **Pilot**: `p3_per_request` at 5, 10, 20, 40, 80, 120, 160, 240, 320, ...,
   1280 r/s, one rep each, stopping at the first saturated rate.
7. **Knee** (`knee.py`, rule fixed in advance): the lowest rate that is
   saturated, or whose p99 exceeds max(2 x baseline, baseline + 25 ms).
   Full rates = knee/2, knee, 2 x knee. If there is no knee it stops; it never
   guesses.
8. **Full run**: 2 versions x 3 rates x 10 reps = 60 cells in **one randomized
   order** (seed 20261203), a 5 s cooldown after each, and the fixed drift
   cell (`p3_per_request` at BELOW) after every 10 cells, so 6 drift cells,
   written to `p3_full.drift.tsv`.
9. **Bundle** of `results/` (without `old/`).

## When it stops (by design)

A row is written only if it can be trusted. These stop the run (`STATUS` =
FAILED); hangs and crashes are handled separately (see the next section):

- a cell that still hangs or crashes after its retries and restarts;
- any non-200 response, or a 200 from the wrong version;
- **manipulation check**: `p3_startup` loading the model more than once, or
  `p3_per_request` serving more requests than it loaded models (`/health`
  reports a load counter);
- a **BELOW** cell (or drift cell) that saturates: fidelity < 0.98, dropped
  iterations, or timeouts. The AT and ABOVE cells may saturate; those rows get
  `status=saturated`.

After a failure, fix the cause and run `bash run_all.sh ...` again. Earlier
outputs move to `results/old/` automatically; rows from two runs are never
mixed (`run.py` also refuses to append to a file made under different
conditions).

## Hangs and crashes: killed and continued automatically

Two kinds of trouble are treated differently on purpose.

**Hangs and crashes produce no data, so the run fixes them itself.**

| What happens | What the kit does |
|---|---|
| The server or k6 will not exit, but the results were already collected | It is killed (SIGTERM, then SIGKILL). The **row is kept** and its `error` column says what was killed. A process that survives even SIGKILL is left behind; the run continues. |
| The server will not start, freezes, dies, or stops answering; k6 hangs without a summary; a cell runs past its time limit; the machine suspended | The attempt is discarded (its logs are kept), and the same cell reruns on a fresh server, up to 2 more times. `attempts` in the row shows how many it took, and `meta.json` lists every retry with its reason. |
| The port stays blocked | The next port is used. |
| `run.py` itself freezes (no heartbeat for about 8 min) or is killed | A supervisor kills it and every server or k6 it started, then restarts it with resume: finished cells are kept, and the same randomized order continues. At most 3 restarts. |

**Measurement problems are never retried**, because rerunning a cell until it
looks good would bias the data. These stop the run: non-200 responses, a
failed manipulation check, or a below-capacity cell that saturates.

Limits: `BENCH_RETRIES` (2), `BENCH_MAX_RESTARTS` (3), `BENCH_STALL_S`
(computed from the window, about 485 s by default).

## Output columns (`p3_full.tsv`)

`rate_achieved` = all k6 requests / window (same definition as earlier runs).
`rate_ok` = completed 200 responses / window, which is the fidelity measure.
`timeouts` = k6 requests with no response (10 s timeout). `model_loads` = model
builds during the window. `cpu_ms_per_req` = server CPU time in the window /
completed requests. `peak_rss_kb` = server VmHWM. `order` = position in the
randomized schedule. `*.meta.json` holds host, governor, package and k6
versions, thread limit, model hash, kit file hashes, config hash, response
hashes, and the full cell order. Server logs per cell are in `results/logs/`.

## What this does NOT decide

The workload is the same as before: `np.load(..., mmap_mode=None)` plus
`model.shape[0]`, with no delay. This kit makes the run mechanically safe and
checks that the two versions really differ in how often they load. It does not
redesign P3. On the development laptop the two versions differed clearly
(p99 about 1.5 ms for startup vs about 45 ms for per-request at 40 r/s, knee
80 r/s). The earlier lab run, where both versions looked identical, would
have been stopped by the manipulation check if one version had not been doing
what its name says.

## Manual steps (normally not needed)

```bash
export SERVER_CORES=2,4 K6_CORES=6 PYTHON="$PWD/.venv/bin/python"
bash run_p3.sh smoke
bash run_p3.sh pilot
bash run_p3.sh knee
bash run_p3.sh full BELOW AT ABOVE
```

Environment knobs: `BENCH_WARMUP_MS` (5000), `BENCH_WINDOW_MS` (20000),
`BENCH_COOLDOWN_MS` (5000), `BENCH_PORT` (8801), `MODEL_MB` (100),
`P3_MODEL_PATH`. Overrides you should not need: `ALLOW_VERSION_MISMATCH=1`,
`ALLOW_LOW_MEMORY=1`.
