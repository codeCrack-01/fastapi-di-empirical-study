# Benchmark designs — patterns 2 and 3

Pattern 1 already has the hop-count and chain-depth measurements. These two
apps are new. Both compare two versions that return byte-identical responses,
so the only difference is the pattern.

## Shared rules

- One endpoint per app, plus a `/health` probe.
- One uvicorn worker, fresh process per cell, pinned cores.
- `time.sleep` / load work inside the request, not at startup.
- Constant-arrival-rate load, 10 repetitions per cell, randomized order.
- Warmup 5 s, window 20 s, cooldown 5 s. Pilot may lengthen the window if p99
  is noisy.
- Repeat one fixed drift cell after every 10 measured cells.
- Record for every cell: git commit, host, core pinning, Python, FastAPI,
  AnyIO, Uvicorn, Starlette, thread limit, connection pool size, database hash,
  endpoint, response hash, config hash.
- Stop and fix if a cell that should be below capacity has fidelity < 0.98 or
  errors > 0.

## Pattern 2 — blocking call inside `async def`

### Versions

| Version | Route | Call | What it isolates |
|---|---|---|---|
| P2-block | `async def` | `time.sleep(D)` | event loop blocked |
| P2-thread | `def` | `time.sleep(D)` | work moved to a worker thread |
| P2-async | `async def` | `await asyncio.sleep(D)` | non-blocking wait |

All three return the same JSON: `{"ok": true, "version": "...", "delay_ms": D}`.
The version string is the only difference; hash the rest.

Use `D = 50 ms` for the first run. The analytic blocking-limited capacity of
P2-block is `1 / 0.050 = 20 req/s` on one event loop.

### Rates

Pilot on P2-block at 10, 20, 30, 40, 60 req/s, one repetition each, to confirm
the knee. Then run the full design at:

- below: 10 req/s
- at: 20 req/s
- above: 40 req/s

If the pilot knee differs by more than one step, use half / at / double the
observed knee and record why.

### Cells

3 versions x 3 rates x 10 reps = 90 cells, plus 9 drift references. At about
30 s per cell this is roughly 50 minutes.

### Expected shape

- P2-block: p99 rises sharply at and above 20 req/s; achieved rate may fall
  below the offered rate at 40 req/s.
- P2-thread: flat until the 40-thread pool saturates, so 40 req/s is far below
  its limit.
- P2-async: flat at all three rates.

The point is not that `def` is always better. The point is that the same
blocking call has a different cost depending on where it runs.

## Pattern 3 — heavy object built per request

### Versions

| Version | Dependency | Object lifetime |
|---|---|---|
| P3-per-request | sync `def get_model()` | loads the object on every request |
| P3-startup | sync `def get_model()` | returns a singleton loaded in the lifespan |

Both routes are `async def` and both dependencies are sync `def`, so both pay
the same thread hop. The only difference is how often the object is built. This
separates pattern 3 from pattern 1.

The object is a fixed-size numeric array loaded from a `.npy` file. It stands
in for an embedding table or a small model. Choose the file size in the pilot
so that one load takes about 20–30 ms on the benchmark host; record the file
size and SHA-256. Start with a 50 MB `float32` array and adjust once.

The route does one trivial lookup in the array and returns the same JSON in
both versions.

### Rates

Pilot P3-per-request at 200, 400, 600, 900, 1200 req/s, one repetition each, to
find the rate where p99 crosses 50 ms or fidelity drops below 0.98. Then run:

- below: half the observed knee
- at: the observed knee
- above: double the observed knee

### Cells

2 versions x 3 rates x 10 reps = 60 cells, plus 6 drift references. At about
30 s per cell this is roughly 35 minutes.

### Expected shape

- P3-per-request: throughput plateaus and p99 rises once the thread pool is
  busy rebuilding the object; CPU per request is much higher.
- P3-startup: higher throughput and lower p99 at the same offered rate.

If the object load is too cheap to show an effect at the chosen rates, report
that. A null result is a result.

## Analysis

For each cell report:

- median p99 with min–max across the 10 repetitions;
- median p95 with min–max;
- achieved throughput (requests / window) with min–max;
- load fidelity and dropped iterations;
- CPU seconds per completed request;
- peak RSS.

Do not trim outliers. Report the full range. If a cell has an error or a
fidelity below 0.98 when it should be below capacity, mark it failed and do not
average it in.

## Go/no-go

- Pattern 2: if the blocking version does not show a clear p99 or throughput
  effect at 20 or 40 req/s, the pattern is not a main result.
- Pattern 3: if the per-request version does not show a visible throughput or
  CPU cost at the chosen rates, increase the object size once. If it still does
  not, report “rare and cheap” and move the pattern to next steps.
- Do not run more than one benchmark at a time. Do not run either benchmark
  while the hand-check or another load test is running.
