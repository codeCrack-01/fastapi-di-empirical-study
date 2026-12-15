# Lab results inventory

These files in `scoped_results/` came from the lab PC, host `localhost-live`.
A second run lives in `p3_results/` with a different model size and hash; do not
mix the two folders. Read the root `HANDOFF.md` before using any number here.

## Shared provenance

Every `.meta.json` records the same setup:

- server cores `2,4`, k6 core `6`
- Python 3.15.0
- endpoint `/work`, delay 50 ms
- warmup 5,000 ms, measured window 20,000 ms, cooldown 5,000 ms
- model path `/home/liveuser/Downloads/bench/model.npy`
- model 104,857,728 bytes, sha256
  `64d8bf6e68b576273294d96463bd0d7b9fdeee520524ed0bcf7d2931a683aea5`

The model is 100 MiB. Do not describe it as the 50 MB discussed earlier.

The runner prints drift checks to console but does not write them into the TSV,
so every TSV row has `is_drift = 0`.

## `p2.tsv`: usable

90 rows, 0 errors. Three versions, three rates, 10 reps each.

| version | rate (r/s) | p99 median [min, max] ms | achieved median | max dropped |
|---|---:|---:|---:|---:|
| `p2_block` | 10 | 51.3 [51.2, 51.4] | 10.05 | 0 |
| `p2_block` | 20 | 311.6 [306.8, 324.8] | 20.05 | 0 |
| `p2_block` | 40 | 10,000.9 [10,000.8, 10,001.0] | 27.75 | 246 |
| `p2_thread` | 10 | 51.7 [51.6, 51.8] | 10.05 | 0 |
| `p2_thread` | 20 | 51.6 [51.4, 51.7] | 20.05 | 0 |
| `p2_thread` | 40 | 51.3 [51.0, 51.4] | 40.05 | 0 |
| `p2_async` | 10 | 52.7 [52.5, 52.8] | 10.05 | 0 |
| `p2_async` | 20 | 52.2 [51.9, 52.3] | 20.05 | 0 |
| `p2_async` | 40 | 51.9 [51.8, 52.2] | 40.05 | 0 |

`p2_block` is an async route with `time.sleep(50 ms)`. `p2_thread` is a sync
route with the same sleep, so the work runs in the AnyIO worker thread.
`p2_async` uses `await asyncio.sleep`. All three return the same JSON shape.

The 40 r/s blocking cells hit the k6 10-second timeout and dropped 246
iterations. Report them as overload, not as a normal latency. At 20 r/s the
blocking version is already about six times slower than either fix, with no
dropped work, so that is the cleanest cell for the paper.

## `p3_pilot.tsv` and `p3.tsv` in this folder: discard

Both are bad runs from the first attempt. `p3_pilot.tsv` is saturated far above
the knee. `p3.tsv` has rate-0 errors and malformed rows from an empty `KNEE`.
Do not cite either file.

## `p3_results/` (separate folder): inconclusive, parked

`p3_results/` contains a later clean run on the same host/cores/window, but with
a 50 MiB model (`52428928` bytes, sha256
`1d16a6e85bc8ab01fe373def49ad86249bf2aab35713d7edce5fac4e2217c9a7`). Do not mix
with the 100 MiB `scoped_results/` run.

| version | rate (r/s) | p99 median [min, max] ms | achieved median | max dropped |
|---|---:|---:|---:|---:|
| `p3_per_request` | 80 | 9.1 [9.0, 9.3] | 80.05 | 0 |
| `p3_per_request` | 160 | 38.5 [16.8, 72.4] | 160.05 | 0 |
| `p3_per_request` | 320 | 10,001.0 [10,001.0, 10,001.1] (timeout) | 190.72 | 2,594 |
| `p3_startup` | 80 | 9.0 [8.8, 9.1] | 80.05 | 0 |
| `p3_startup` | 160 | 52.6 [13.4, 92.5] | 160.05 | 0 |
| `p3_startup` | 320 | 10,001.0 [10,001.0, 10,001.1] (timeout) | 190.68 | 2,606 |

P3 is parked as inconclusive. The 160 r/s ranges overlap heavily; 320 r/s is
k6-timeout saturation, not latency. Low-load and saturation ceilings are nearly
identical, and the handler only does `np.load(..., mmap_mode=None)` plus
`model.shape[0]` with no delay or computation. Do not redesign or rerun unless
the user asks. Keep `p3_pilot_low.tsv`, `p3_full.tsv`, and their `.meta.json`.

## `smoke.tsv`, `smoke.meta.json`

Local smoke test only. 5 r/s, 5-second window. All versions returned the same
JSON shape. These are not results and must not appear in the paper.
