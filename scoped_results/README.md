# Lab results inventory

These files came from the lab PC, host `localhost-live`. Read this before using
any number here. The root `HANDOFF.md` has the next commands.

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

## `p3_pilot.tsv`: saturated, not a knee

20 rows, 4 reps each at 200, 400, 600, 900 and 1,200 r/s, all
`p3_per_request`.

| offered (r/s) | p99 median ms | achieved median | dropped median |
|---:|---:|---:|---:|
| 200 | about 10,000.6 | about 119 | about 1,620 |
| 400 | about 10,001.1 | 160 | 4,801 |
| 600 | about 10,001.1 | 240 | 7,201 |
| 900 | about 10,000.9 | 360 | 10,801 |
| 1,200 | 0 | 480 | 14,401 |

`p99` near 10,001 ms is the k6 request timeout from `harness.js`, not a
measurement of service latency. The 0 at 1,200 r/s means no request completed
inside the window. These rates are far past capacity, so this pilot cannot
locate the knee. Keep it as a record of the failed rate choice.

## `p3.tsv`: corrupt, discard

186 lines, but no valid measurements:

- 93 rows carry a k6 error, "the iteration rate must be more than 0", because
  the runbook's `KNEE` placeholder reached `--rate 0`.
- The other 93 lines are broken TSV. The error text contains a tab, so each
  error line split into a second line starting with `2,4	6	20000...`.

Do not parse, repair, or cite this file. Rerun into `p3_full.tsv` after a low
pilot finds the knee.

## `smoke.tsv`, `smoke.meta.json`

Local smoke test only. 5 r/s, 5-second window. All versions returned the same
JSON shape. These are not results and must not appear in the paper.
