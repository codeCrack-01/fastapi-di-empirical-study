# Lab runbook — pattern 2 and pattern 3 benchmarks

Everything below runs from inside the `bench` folder on the lab machine. The
folder is self-contained; it does not need the rest of the repository.

## 0. One-time setup

```bash
cd bench
python3 -m venv .venv
. .venv/bin/activate
pip install "fastapi==0.141.1" "uvicorn==0.52.4" "numpy==2.3.5"

bash host_check.sh
```

`host_check.sh` prints the CPU layout, sibling pairs, governor, load, and whether
`k6` and `taskset` are present. Read it before choosing cores.

Pick two physical cores for the server and one different physical core for k6.
Do not put the server and k6 on siblings of the same physical core. Export them
once per shell:

```bash
export SERVER_CORES=2,4
export K6_CORES=6
export K6_PATH=/usr/bin/k6
export PYTHON="$PWD/.venv/bin/python"
```

Set the governor to performance if you are allowed, and close everything else:

```bash
sudo cpupower frequency-set -g performance
```

## 1. Build the pattern-3 object

```bash
"$PYTHON" prepare.py --mb 100
```

Use 100 MB to match the completed runs: 104,857,728 bytes, sha256
`64d8bf6e68b576273294d96463bd0d7b9fdeee520524ed0bcf7d2931a683aea5`.
Record the printed size, hash, and median load time. The number you use is what
the paper reports, so it has to be the one in the results.

## 2. Smoke test (about 2 minutes)

Checks that all five versions boot, answer, and return the same JSON.

```bash
export BENCH_WARMUP_MS=2000 BENCH_WINDOW_MS=5000
for v in p2_block p2_thread p2_async p3_per_request p3_startup; do
  "$PYTHON" run.py --version "$v" --rate 5 --reps 1 --drift-every 0 \
    --out results/smoke.tsv
done
```

Every row must show a p99 and no error. If a server fails to start, the runner
now prints the last lines of the server log instead of hanging.

## 3. Pattern 2, full design (about 50 minutes)

Three versions, three rates, ten repetitions, in randomized order per cell set.

```bash
export BENCH_WARMUP_MS=5000 BENCH_WINDOW_MS=20000 BENCH_COOLDOWN_MS=5000
for v in p2_block p2_thread p2_async; do
  for r in 10 20 40; do
    "$PYTHON" run.py --version "$v" --rate "$r" --reps 10 \
      --drift-every 10 --out results/p2.tsv
  done
done
```

## 4. Pattern 3, pilot first (about 5 minutes)

The 200 to 1200 rps pilot was far above capacity and only produced k6 timeouts.
Start low. The driver uses literal rates, so no variable can be empty:

```bash
bash run_p3.sh pilot
bash run_p3.sh knee
```

The knee is the lowest rate where the achieved rate falls below 98% of the
offered rate, or where p99 rises well above its below-capacity baseline. Do not
compare p99 to 50 ms directly: the 50 ms delay is part of every baseline
measurement. Send the pilot file back before the full run.

## 5. Pattern 3, full design (about 40 minutes)

Pass three literal integers from the pilot:

```bash
bash run_p3.sh full BELOW AT ABOVE
```

Replace `BELOW`, `AT`, and `ABOVE` with the three rates. If you forget, the
driver stops with `must be a positive integer` before it starts any cell. It
also enforces `BELOW < AT < ABOVE`. Do not use the old `KNEE` arithmetic block.

## Rules while running

- One runner process at a time. Nothing else on the pinned cores.
- Do not run the pattern 2 and pattern 3 sets simultaneously.
- A cell that should be below capacity but reports an achieved rate more than 2%
  under the offered rate, or any error, is a failed cell. Rerun it, and note it.
- Do not edit the apps between cells. If you must change one, rerun the whole set.
- Keep the whole `results/` folder, including `p3_pilot_low.tsv`,
  `p3_full.tsv`, and the `.meta.json` files. They carry the host, core pinning,
  versions, model hash, and delay.

## What to send back

`results/p2.tsv`, `results/p3_pilot_low.tsv`, `results/p3_full.tsv`, the
`.meta.json` files, and the output of `host_check.sh`. Do not send the old
`p3.tsv`; it is corrupt.
