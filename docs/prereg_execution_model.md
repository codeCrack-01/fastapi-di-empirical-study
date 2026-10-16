# Execution model and DI pattern: pre-registration

**Study.** How do four FastAPI dependency-injection patterns compare under a sync
versus an async execution model, at each app's own capacity and at 1.5x that
capacity?

**Status.** Pre-registered before any measured cell. The functional-equivalence
smoke and the harness plumbing have been run and are reported in §9; no
performance measurement from the study grid has been produced.

**Amendment 1** (§4a) changes the core pinning after inspecting the provisioned
box's topology. **Amendment 2** (§4b) records the final host, corrects the
environment, and fixes two harness defects found during bring-up. **Amendment 3**
(§4c) bounds the async connection pool after a file-descriptor leak invalidated
all four async arms at 19 of 80 cells into a smoke run. **Amendment 4** (§4d) adds
host-drift reference cells, because a single-session design on one host needs its
host measured, not assumed. **Amendment 5** (§4e) makes rate derivation integral
and refuses an unrunnable rate instead of silently recording a null cell.
**Amendment 6** (§4f) records the thread-limiter emission defect, the
  `s2_depends/sync` threadpool-starvation deadlock it exposed, and the
  admission-control fix — including what that fix changes about what the sync
  arm measures. **Amendment 7** (§4g) replaces the per-arm-knee-normalised
  comparison with a single **shared offered-load ladder**, renames the arms
  `pN_` → `sN_`, and records the harness bounds and load-fidelity floor that
  follow from it. All seven are dated before any valid measured cell.

**Config hash.** `5550afe4c438387e45b0a91f8f827227a7479be619e7b53981c1f9b63b0b6adc`
for amendments 1–5; `63a541fdc641813468fd514182792f3bd6b38cf816c987308023dbe81b37e716`
after amendment 6.
(amendment 5, §4a + §4b + §4c + §4d + §4e; supersedes
`4e288aefff814721343e90649ae9d04cbae92a72b21fcd0f84cb939fe2278e38`)

Covering: `core_read.py` (service), `routes_read.py` (routes), `gen_apps.py`
(generator), `runner.py` (pool + cell loop + pinning + topology checks),
`prepare_box.py` (pinning), `run_matrix.py` (orchestrator), `knee.py`,
`smoke_knees.py`, `k6/harness.js`, `build_db.py`, `_seed_source.py`, `smoke.py`,
`analyze.py`, `drift_report.py`. Any edit to any of these invalidates this
pre-registration and requires an amendment with a new hash.

Amendment 2 adds `run_matrix.py`, `prepare_box.py` and `smoke_knees.py` to this
list. Amendment 1's list omitted `run_matrix.py`, which selects each arm's rate
and defines the grid, so that pre-registration was not in fact pinning everything
that determines a measurement. That gap is closed here.

Environment (measured on the study host, not the development machine): Python
3.12.14, FastAPI 0.141.1, Starlette 1.6.0, Pydantic 2.13.2, Uvicorn 0.52.4,
AnyIO 4.15.1 (asyncio backend), aiosqlite 0.22.1, dependency-injector 4.49.1,
k6 v2.2.0, one worker. Database sha256 `ec432e8211b9767a...`, verified read-only.

---

## 1. Design

2 execution models x 4 DI patterns x 2 loads = **16 conditions, 40 reps each,
640 measured cells**.

| | Execution models |
|---|---|
| **DI patterns** | sync, async |
| P1 `direct` — handler constructs its own dependencies | |
| P2 `depends` — framework-native `Depends` | |
| P3 `middleware` — context assembled in middleware, read from `request.state` | |
| P4 `container` — external container, `dependency-injector` | |

**8 apps**: 4 patterns x 2 execution models.

This is a **fresh design**. The archived R=40 study measured something else
(a 21-route app with writes, on a 4-vCPU box) and is background only. None of
its numbers are reused here.

## 2. The knee, and why each app has its own

The sync and async arms of a pattern have different capacities, so a single
shared rate would not be "capacity" for both. Each app therefore gets its own
knee, and **1.0x is each app's own knee, not a shared absolute rate.**

- **Reference:** 30 s steady window at 10 req/s, giving `p95_ref` for that app.
- **Knee:** the highest offered rate `r` at which the app still satisfies all
  three criteria, located by a doubling ladder (10 → 3200) then a binary search
  to 2% of the lower bound:
  - `p95 <= 3 x p95_ref`
  - error rate `<= 1%`
  - achieved / offered `>= 0.98`
- **Three probes per app; the reported knee is the median of the three.** Each
  app's knee is reported as a result in its own right, including when an arm
  turns out to have no qualifying rate.
- A knee is right-censored if every ladder rate qualifies; it is then reported
  as censored at 3200, not extrapolated.

24 knee probes total (8 apps x 3).

## 3. Loads

> **Superseded by Amendment 7 (§4g.2), 2026-09-29.** The per-arm knee loads
> below are retained for the record only and are **not** the study's loads. The
> study now offers every arm one shared ladder, **200–1200 req/s in steps of
> 100**, identical across all eight arms.

- ~~`1.0x` of the app's own knee — **"at capacity"**~~
- ~~`1.5x` of the app's own knee — **"overload"**~~

`1.0x` is not called "normal load" anywhere in this study.

## 4. Held constant

Identical route table, identical SQL, identical response models, identical auth
semantics, identical read-only database, identical connection-pool size, one
worker, and disjoint core pinning. Per cell: fresh server process, pinned cores,
randomized order across the whole grid, 10 s warmup, 30 s measured window, 12 s
cooldown. Database sha256 recorded before and after every cell; a change aborts
the run.

**Only the dependency-acquisition layer differs between patterns. Only the
execution model differs between sync and async.** Nothing else is varied.

### 4a. Amendment 1 — topology and pinning (dated before any measured cell)

**Reason for the change.** An initial inspection of a provisioned 8-vCPU box
showed the layout above to be mis-specified for the actual hardware. The
pre-registration assumed 8 independent cores; the host exposes **4 physical cores
with 2 SMT threads each** (`/sys/devices/system/cpu/*/topology/thread_siblings_list`
-> `0-1`, `2-3`, `4-5`, `6-7`). Under the original layout the server on `0-5`
would have spanned three physical cores plus one SMT sibling, and k6 on `6`
would have shared a physical core with sampler `7`. SMT co-tenancy between the
load generator and the process under measurement is an interference mechanism, and
it is the same class of defect as the k6-on-server-cores bug caught during
harness bring-up. The change is made **before any measured cell exists**, so no
result is affected by it.

**Topology.** 4 physical cores, 8 logical CPUs, 1 socket. Amendment 1 recorded
this against the box that was provisionally inspected at the time; the *final*
host is recorded in §4b, and its sibling groups are identical, so the pinning
layout below is unchanged.

**Pinning layout, final:**

| role | CPUs | physical cores |
|---|---|---|
| server (uvicorn, 1 worker) | `0,2,4` | 0, 1, 2 |
| k6 (load generator) | `6` | 3 |
| sampler (100 ms ticker) | `6`, low priority, co-located with k6 | 3 |
| offline (SMT siblings, not used) | `1,3,5,7` | — |

Siblings `1,3,5,7` are taken **offline** (`echo 0 > .../cpuN/online`) rather than
merely left unused, so no process can be scheduled onto them. The online/offline
state and the sibling lists are captured per cell and recorded in the cell
metadata, so the topology is verifiable per cell rather than asserted once.
`runner.py` refuses to start if the server and k6 core sets overlap.

### 4b. Amendment 2 — final host, environment, and two harness fixes (2026-09-28, before any measured cell)

No measured study cell has been produced at the time of this amendment. One
knee probe was run and stopped mid-probe; it is harness validation, not a
measurement, and is excluded.

**Host.** The provisioned host is Vultr **`voc-c-8c-16gb-150s-amd`** in `ord`,
instance `e992ab49-a130-44ef-95db-d01e38ebe372`, 8 vCPU / 16 GB / 150 GB NVMe,
AMD EPYC (Milan), 1 socket, 4 physical cores x 2 SMT threads, 8 logical CPUs,
32 MiB L3, Ubuntu 22.04.5, kernel `5.15.0-191-generic`, `MemTotal`
16365880 kB. Listed at $0.219/h, $160/month.

This is a **dedicated-CPU** plan. Vultr's own documentation for Optimized Cloud
Compute states: *"Vultr Optimized Cloud Compute instances are dedicated virtual
machines"*; *"Choose **Dedicated CPU** as the instance type"*; and, for the
`-c` (CPU Optimized) category, *"Support compute-bound applications that require
proportionally more CPU than RAM (memory) and storage."*
(<https://docs.vultr.com/products/compute/instances/optimized-cloud-compute/provisioning>,
updated 26 May 2026). The `voc-c-*` plan ID is an Optimized Cloud Compute plan
code, and the observed host has 4 physical cores backing 8 vCPU threads, which is
consistent with dedicated vCPUs rather than oversubscribed shared ones.

Amendment 1 was written against the box inspected at the time and recorded an
Intel part; the sibling groups are identical, so the pinning layout is unchanged,
but the vendor and RAM are corrected here. RAM is **16 GB, not the 32 GB** of the
earlier provisional host.

**The dedicated designation is not load-bearing for any claim.** Steal time is
still read from `/proc/stat` and recorded per cell (§4a), so if the host were in
fact oversubscribed, the recorded data would show it. The designation is
disclosed background, not a premise; the pre-registered analysis in §7 is
unchanged.

**Five harness defects, all found and fixed during bring-up.** All five would
have produced wrong metadata, a wrong knee, or a crashed run rather than a
visible error, and all are in files covered by the config hash:

1. `knee.py` tested `window["count"]` for sample sufficiency. The k6 summary
   stores the window request count as a top-level `window_requests`; the `window`
   object holds only percentiles and has no `count` key. Every probe therefore
   aborted with "reference run produced no samples" on runs that had produced
   hundreds of good requests. Corrected to test the actual request count.
2. The k6 `ramp` scenario ran a single 8 s stage, shorter than the 10 s warmup, so
   all traffic fell inside warmup and the measured `window` came back `null` with
   `window_requests` 0. Corrected to ramp and then hold at `RAMP_MAX` across the
   full warmup + window + cooldown, so the qualifying steady window exists at the
   rate under test.
3. `runner.py` wrote `"plan_type": "vc2-8c-32gb(shared)"` as the default for
   per-cell metadata while `REVIEWGATE_PLAN_TYPE` was unset on the box, so every
   cell would have been recorded against the wrong plan and the wrong plan tier.
   The default is now the real plan, `voc-c-8c-16gb-150s-amd`.
4. The smoke/main knee guard in `run_matrix.py` was incomplete. It compared each
   knee file's `mode` tag against its directory, but never checked the run's own
   mode against the directory, so `--main --knee-dir results/smoke_knees` was
   **allowed** and would have run the 640-cell grid on single-probe rates. Caught
   by a dry-run test before any grid cell ran. `load_rates()` now takes the run
   mode and refuses a main run from `smoke_knees`; verified on the box.
5. `run_matrix.py` built per-cell log paths from the condition name
   `s4_container/sync@capacity`, whose `/` made the log path a directory that
   does not exist. The grid died with `FileNotFoundError` on the first cell.
   Condition names are now sanitised where the tag is built, and `start_server`
   sanitises and creates the parent directory as a second layer, so no caller can
   lose a whole run to a log path.

All five were found before any grid cell was measured. Defects 1, 2, 4 and 5
would each have silently invalidated a full run; they are recorded here rather
than quietly patched because the pre-registration's own rule is that any edit to
these files requires an amendment.

A consequence of the first two: the very first knee probe reported
`knee median None`, which was a harness bug and **not** evidence about capacity.
No capacity conclusion was drawn from it.

**Per-cell host facts.** Every cell now also records, read from the machine at
run time rather than asserted: CPU model, logical CPUs present and online, online
CPU list, physical-core count, socket count, threads per core, `MemTotal`, kernel,
arch, and the full sibling map. The counts come from sysfs `cpu*` directories
rather than `os.cpu_count()`, which reports *online* processors and so returns 4
on this 8-CPU host once siblings `1,3,5,7` are offlined. This makes the §4a/§4b
topology claim checkable from the data after the fact, and would expose a
silently replaced host.

**Smoke knees are single-probe and are not study knees.** §3 defines a knee as
the median of three probes. The 5-rep smoke needs capacity rates before the grid
can run, so it uses **one** probe per arm, written to `results/smoke_knees/` and
labelled `mode: smoke`. `run_matrix.py` refuses to run `--main` from that
directory, and refuses `--smoke` from a directory containing `mode: study` files,
so a single-probe rate cannot be substituted for a 3-probe median. Every run
writes `rates.json` recording which knee directory and mode produced its rates.
Smoke data is discarded and never analysed (§9); the study knees remain the
3-probe medians.

**Config hash** for amendment 2: `082b3f24800028b82e7d6ac14467882a6eae891a99fe26a08abf45ec9f007cac`,
computed on the study host and covering the 13 files listed at the head of this
document, including `run_matrix.py`, `prepare_box.py` and `smoke_knees.py`, which
amendment 1 omitted.

The sampler is co-located with k6 deliberately: it is a 100 ms ticker whose cost
is negligible, and keeping it off the server's cores preserves all three server
cores for the process under measurement.

**Effect on the design, stated honestly.** The server is **one uvicorn worker**,
so it is GIL-bound in both arms and was never going to scale across six physical
cores. Sync handlers are plain `def` and run on the default anyio threadpool;
async handlers are `async def` on a single event loop. Read-only SQLite queries
release the GIL only briefly. Going from 6 server CPUs to 3 therefore costs
little, and the change is made for interference control, not throughput. The
pre-registration makes no claim that knees are unchanged by it; the knees are
measured on the final layout and reported as-is.

**Held fixed and not tuned:** the sync arm's anyio threadpool size is left at the
framework default and is **recorded as fixed configuration**. It is not raised,
lowered, or tuned in response to any result.

**Plan type and host noise.** The provisioned plan is `voc-c-8c-16gb-150s-amd`
(dedicated-CPU Optimized Cloud Compute; see §4b for the provider citation). The
earlier provisional host used the **shared** `vc2-8c-32gb` tier, and was replaced
before any measured cell. Steal time is read from `/proc/stat` and recorded **per
cell**; high-steal cells are reported as a threat to validity rather than
silently dropped. Because steal is recorded regardless, the analysis does not
depend on the dedicated designation being correct. Any further plan change and
its cost delta would be reported to the sponsor before the main run, and
switching plans requires explicit approval.

**Not comparable to archived numbers.** Absolute knees and latencies from this
study are **not comparable** to the archived R=40 study, which used a different
box, a different plan tier, and a different pinning layout. That is acceptable
because the archived study is not used as a result in this work; it is
background only. The eight knees measured here are the only knees this study
refers to.

### 4c. Amendment 3 — async connection-pool bound (2026-09-28, before any valid measured cell)

**Reason for the change.** Amendment 2's statement that no measured study cell
had been produced was true when it was written. Nineteen cells into a smoke grid
run, **before any valid cell was produced**, every async arm began failing with
`OSError: [Errno 24] Too many open files`. The run was stopped at 19 of 80 cells.
The defect is described here because it is a property of the code under
measurement, found by the harness before any study data existed, and fixed
before it could bias a result.

**Root cause.** `core_read.py` bounded the sync pool at `POOL = 8` using a
`queue.Queue` of pre-opened connections, but the async pool was an unbounded
free list:

```python
conn = _async_free.pop() if _async_free else await make_async_conn(path)
```

When the free list was empty the async path opened a **new** connection, with no
upper bound. Because `aiosqlite` runs one non-daemon OS thread per `Connection`
*and* holds a real file descriptor, the free list grew 1:1 with request
concurrency. Measured directly on the study host under `ulimit -n 1024`:

| concurrent requests | connections | open fds |
|---|---|---|
| 1 | 1 | 8 |
| 16 | 16 | 23 |
| 64 | 64 | 71 |
| 200 | 200 | 207 |

At the measured knee the server reached roughly 880 concurrent requests, so
exhaustion was arithmetically certain rather than incidental. All four async
knees and the async smoke cells are **invalid** and are discarded. The sync
arms never took this path and their behavior is unaffected by the bug.

**Is this our bug or a library limitation?** It is our bug, with a library
property that makes it a known footgun rather than a surprising one. `aiosqlite`
0.22.1 contains **no pooling mechanism at all** (zero references to pool,
maxsize, or semaphore in `core.py`), and it presents itself as a drop-in
asynchronous replacement for `sqlite3.connect()`, for which the idiomatic pattern
is to open a connection per request. That pattern is cheap against a networked
database, where a connection costs a TCP handshake, and expensive against
SQLite, where it costs a file descriptor and a thread. The bound is ours to
enforce, and it is now enforced where the sync bound already was. We record the
mechanism because any researcher using `aiosqlite` in this way will hit it.

**Fix.** The async pool is now a fixed `asyncio.Queue` of exactly `POOL = 8`
slots, created lazily and acquired by **waiting** for a free slot, so the async
arm blocks under contention exactly as the sync arm does. The pre-registration's
"identical connection-pool size, held constant across both execution models" is
therefore satisfied by construction rather than by convention. Verified after
the fix under the same `ulimit -n 1024`: 1, 4, 16, 64, 200, and 500 concurrent
requests all settle at **8 connections and 15 open fds**, and
`close_async_pool()` returns the process to its 7-fd baseline.

**The sync path was not modified.** `make_sync_conn`, `_get_sync_pool`,
`sync_conn`, and `close_sync_pool` are byte-identical to their state at
amendment 2, verified by symbol-level diff against the committed revision. The
only changed symbols are `async_conn`, `close_async_pool`, and the newly added
`_get_async_pool`.

**Consequence for the study: all eight knees are re-measured.** A pool bound was
added to the async path, so the async arms are no longer the same code as the
arms whose sync knees were measured. Re-measuring only the async arms would
leave a set of knees split across two code revisions, which a reader could not
distinguish from a genuine sync/async difference. All eight arms are therefore
re-measured under the single post-fix revision, in one run, so the eight knees
that §2 refers to come from one codebase. The cost is roughly 35 minutes of
knee probing plus the smoke re-run; it is accepted deliberately.

**Validity of the discarded run.** The 19 partial cells and the eight first-pass
one-probe knees are retained as provenance but are **not analyzed** and are not
reported as results. They are not spliced with the re-measured set, and the
re-measured knees are not adjusted or compared against them. This run is the
first time the harness has surfaced a defect that would have produced an unfair
sync-versus-async result silently, and it is reported as such rather than
discarded quietly.

**Config hash for amendment 3:**
`9c2c0e243a560fdf8b5d90740a4377d52dd485db501bdb739f9ebc4c8626ddd0`, recorded after
the fix above is applied on the study host and **before any re-measured knee is
run**.

### 4d. Amendment 4 — host-drift reference cells (2026-09-28, before any measured cell)

**The limitation being addressed.** This is a single-session design on a single
host. Conditions are measured at different times within that session, so any
change in the host's own behaviour over the session is confounded with
condition. That is a real threat to validity, and the honest options are to
measure it or to acknowledge it. The pre-registration previously did neither: it
recorded per-cell steal and the plan type (§4b) but had no direct check on
whether the host drifted.

**What was added.** The grid repeats **one fixed reference cell** at fixed
positions: `s1_direct/sync` at **25% of its own capacity knee**. Same app, same
load, same pinning, every time; only its position in the run changes. It is
chosen to be the simplest arm and comfortably inside the linear region, so a
change in its latency is far more likely to be the host than the application.

**Positions.** `DRIFT_REF_COUNT = 5` reference cells: after study cell 0, then at
evenly spaced intervals, and **one after the final study cell**, so the session
is bracketed at both ends. For the 80-cell smoke that is after cells 0, 16, 32,
48, 80; for the 640-cell main run, 0, 128, 256, 384, 640.

**These cells are diagnostics and cannot become results.** They are written with
`is_drift=1`, and `analyze.py` **drops every such row** before any aggregation,
in addition to the condition-name filter that would already exclude them. They
are never used to set a rate, never used to compute a knee, and never reported
as a measurement of the application. `drift_report.py` summarises them.

**Cost.** Five extra cells of ~52 s each, about **4 minutes** added to a ~1.2 h
smoke and a ~9 h main run. No measurement plan changes.

**What is reported, and how.** `drift_report.py` prints the reference cell's
p50, p95, mean, achieved rate and steal jiffies at each of the five positions,
and reduces them to a number: the p95 spread as a percentage of the median, and
the first-half to second-half p95 change. The tolerance is **10%**. The outcome
is decided in advance:

- **Spread ≤ 10%:** report that no material host drift was detected over this
  session. This is evidence that the single-session design was adequate *here*.
  It is not a claim that the host is stable in general, and it does not license
  comparison across sessions.
- **Spread > 10%:** report the drift as a **limitation, with these numbers
  attached**, name the affected cells by `after_cell`, and state that condition
  effects are confounded with time to that extent. Drift is **not** corrected
  for, and no cell is dropped for it.

**Effect on the design.** None on the randomised study order. Reference cells
are spliced in *after* the shuffle, so the study cells keep exactly the order
fixed by `SEED = 20260928`; verified by asserting the study-cell sequence is
unchanged by the interleave. The study's conclusions rest on the study cells;
the reference cells only calibrate the host they were measured on.

**Config hash for amendment 4:**
`4e288aefff814721343e90649ae9d04cbae92a72b21fcd0f84cb939fe2278e38`, recorded after
this change is applied on the study host and **before any measured cell is
run**. `drift_report.py` is added to the covered file list for the same reason
`run_matrix.py` was added in amendment 2: it participates in interpreting a
measurement, so a change to it has to invalidate the hash.

### 4e. Amendment 5 — integer rate derivation, and a loud failure instead of a silent one (2026-09-28, before any measured cell)

**What was found.** The first host-drift reference cell of §4d was scheduled at
25% of `s1_direct/sync`'s capacity knee. With a knee of 950 rps that is
**237.5 rps**, and k6 rejected it:

```
cannot unmarshal number 237.5 into Go struct field
Options.scenarios.stages.target of type int64
```

k6 exits during option parsing. The cell then records **zero requests, a null
window, and `achieved=0.0`** — and because that is a null result rather than a
non-zero exit status, the grid does not stop. The run was halted after the first
cell. No measured cell was produced.

**Why this matters beyond the reference cell.** `k6`'s arrival-rate stages take
an `int64` target, so **every** rate the study derives must be a whole number
of requests per second. The pre-registration defines the overload rate as
`1.5 x knee`, and a study knee is the **median of three probes**, so an odd knee
is entirely possible. An odd knee makes `1.5 x knee` fractional, and that cell
would have failed in exactly the same silent way during the main run. All eight
re-measured knees happened to be even, so no study rate was at risk *this* time,
but nothing in the design prevented it.

**The fix, in two parts.**

1. **Rates are integers by construction.** `build_plan()` rounds every rate to
   the nearest whole rps. The exact pre-rounding value is kept in a new
   `rate_exact` column and written to `cells.csv`, so the rounding is visible
   and auditable rather than silent. The largest rounding any rate in this study
   can incur is 0.5 rps, which is under 0.05% of the smallest rate used
   (1035 rps).
2. **A fractional rate is refused, not attempted.** `check_rate_is_usable()`
   raises before a cell is spent if a rate is not a positive integer, naming the
   condition, the rep, and the exact value. A cell that cannot produce a
   measurement now stops the run instead of quietly producing a null.

**The earlier `s2_depends/sync` empty-window cells are not explained by this.**
Those cells carried an integer rate (1155 rps), so the cause is different and is
**still unresolved**. It is recorded as an open harness question. The reference
cell is valuable partly because it made a *different* silent failure cheap to
reproduce and isolate: the same symptom, a different cause.

**Effect on the design.** None. Rates are integers, as they must have been all
along. §3's load definitions are unchanged; only the representation is now
explicit and checked.

**Config hash for amendment 5:**
`5550afe4c438387e45b0a91f8f827227a7479be619e7b53981c1f9b63b0b6adc`, recorded after
this change is applied on the study host and **before any measured cell is
run**.

### 4f. Amendment 6 — thread limiter emission, and the s2_depends/sync deadlock (2026-09-29, before any valid measured cell)

**Two defects, one consequence.** Recorded together because the second is only
visible once the first is fixed.

**Defect 1 — the limiter was never in force.** `gen_apps.py` emitted

```python
anyio.to_thread.current_default_thread_limiter().total_tokens = POOL
```

*after* the lifespan `yield`, which placed the assignment on the shutdown path.
During serving, the limiter therefore sat at anyio's default of 40 and the
intended bound of 8 was never applied. This was confirmed at runtime rather
than by reading source: a frozen server had 40 threads simultaneously inside
`get_db`, which cannot happen if a limit of 8 is being enforced. The line now
sits before the `yield`, and the `/__diag` endpoint reads `total_tokens: 8`
during load.

**Defect 2 — threadpool starvation in `s2_depends/sync`.** With the bound
genuinely enforced, this arm deadlocked 7 out of 7 consecutive runs
(`reqs=0 fails=600`, 62 s timeout each). The mechanism:

1. `s2_depends/sync` is the only arm whose routes take a generator
   dependency, `conn=Depends(get_db)`, 13 times. `get_db` holds a pooled
   connection across the `yield` for the whole request.
2. FastAPI suspends the generator at the yield and releases the worker thread.
   Returning the connection requires *resuming* that generator, which requires
   a thread.
3. Meanwhile, other requests call `sync_conn`, which blocks in an unbounded
   `queue.Queue.get()` — **while holding** a threadpool token.
4. Once all 8 tokens are held by such waiters, no cleanup can ever be
   scheduled. No connection is returned. Every later request blocks forever.

At the frozen moment: `pool_free=0`, `in_body_now=8`, `unreturned=8`, and 40
threads parked in `core_read.py:148`. No connection was orphaned, which is why
this is starvation and not a leak; a sequential control ran 960 checkouts and
960 returns with zero unreturned.

**Why only this arm.** `s1_direct`, `s3_middleware` and `s4_container` open
the connection with a plain `with conn_ctx()` *inside* the handler, so no
generator is suspended across the yield and no cleanup needs a reacquired
thread. Each ran 3/3 clean at the enforced limit. The async arms use an
`asyncio.Queue`, so waiting holds no thread token at all. The defect is a
property of generator dependencies in a threadpool-bound sync app, not of the
sync execution model in general.

**The fix — admission bounded to `POOL` before the sync dependency runs.**
Scoped to `s2_depends/sync` only:

```python
async def _slot():
    async with _slots:          # _slots = asyncio.Semaphore(POOL)
        yield

def get_db(_slot_dep=Depends(_slot)):
    with conn_ctx() as conn:
        yield conn
```

`_slot` is an async generator dependency, so the event loop resolves and tears
it down and it never consumes a threadpool token. Because `get_db` depends on
it, admission is bounded before the sync generator is entered, and the
semaphore is held across the entire lifetime of the `get_db` generator —
released only when `get_db` resumes and closes. The hold therefore spans the
whole window in which the connection is checked out.

The cap at `POOL` is load-bearing: a slot-holder must always be able to obtain
a connection, so the wait-for-connection edge can never be closed by someone
already holding a slot. This breaks the cycle rather than reordering it. A
larger cap would reintroduce the deadlock at a higher arrival rate; a smaller
one would idle the pool.

**What this changes about what is measured — disclosed, not footnoted.**
The arm is now back-pressured rather than unbounded. Time spent waiting for a
semaphore slot lands in `s2_depends/sync`'s measured latency, so the sync arm
carries an admission-control queueing cost that the other three sync arms do
not. This is a real change to the thing being measured, in the one arm whose
absolute latency is the least favourable of the eight, and it cannot be
hidden behind a constant. Concretely: at 2x the offered rate, p95 moves from
6 ms to 796 ms with throughput held near the knee — that difference is
semaphore queueing, not service time.

**Effect on the design.** The independent variable — the dependency-acquisition
layer — is unchanged for the other seven arms, which are byte-identical before
and after (verified by hash, not by inspection). `s2_depends/sync` is
therefore no longer a pure "framework-native DI, unbounded" cell. Any
comparison of its latency against another sync arm is a comparison of two
different admission-control regimes and is labelled as such in the results.

**Gate before any main-run data.** 20 consecutive runs of the real
`apps.s2_depends.sync.app:app` at rate 750 (the p2 capacity knee), limiter 8,
on a fresh `voc-c-8c-16gb-150s-amd` with the §4a pinning re-applied: **20/20
clean**, every cell `reqs≈22,530 fails=0 dur=52s`, against a pre-fix signature
of `reqs=0 fails=600 dur=62s`. A soak at 2x is recorded as a measurement with
no pass/fail verdict attached, since slower throughput under overload is the
expected behaviour of bounded admission and is not evidence of a deadlock.
Equivalence re-verified on that box: 8 arms x 13 probes, byte-identical.

**Open question, unchanged.** The `s4_container/sync` "1/3 partial failure"
(§4e) is **withdrawn**, not resolved. `cells.csv` shows 10/10 clean cells with
zero check failures, and the quoted figures appear in no archived log, so they
cannot be reproduced or refuted from the evidence and may be an artifact of the
pre-amendment-5 fractional-rate bug. There is no evidence linking
`s4_container` to the deadlock above, and none is claimed.

**Config hash for amendment 6:**
`63a541fdc641813468fd514182792f3bd6b38cf816c987308023dbe81b37e716`, recorded on the
study host after both changes are applied and **before any cell that will be
treated as main-run data**. The hash differs from amendment 5's because
`gen_apps.py` and `apps/s2_depends/sync/app.py` changed; the database is
untouched and still hashes to `ec432e8211b9767a…` as in §4b.

### 4g. Amendment 7 — shared offered-load design, and the arm rename (2026-09-29, before any valid measured cell)

Dated before any cell that will be treated as main-run data. Two changes: the
comparison basis changes from per-arm-knee-normalised to a **single shared
offered-load ladder**, and the pattern arms are renamed.

#### 4g.1 Arm rename

| was | now | published taxonomy |
|---|---|---|
| `p1_direct` | `s1_direct` | S1 direct / zero-DI |
| `p2_depends` | `s2_depends` | S2 framework-native |
| `p3_middleware` | `s3_middleware` | S3 manual Python DI |
| `p4_container` | `s4_container` | S4 external container |

Names are **suffixed** so they cannot be confused with the bare machine codes
`s0`–`s3` used by the earlier committed study in
`analysis/out/experiment/results_matrix_01.md`. The two schemes are **offset by
one** — that study's `s2` is this study's S3, not S2. That study's files are
unchanged and its codes are retired; any table from it must be read through
that offset. Renamed: all live source, all eight `apps/` directories, the
`results/evidence/` archive, and every reference in this document. Three raw
terminal captures (`repro5.log`, `semaphore_fix/stress20.log`,
`semaphore_fix/soak2x.log`) retain `pN_` strings in their bodies because they
are byte-for-byte records of what the shell printed; see
`results/evidence/README.md`.

#### 4g.2 Why the comparison basis changes

§8 previously stated this design could not rank patterns, on the grounds that
the eight knees differ. That constraint was correct about what the *knee-relative
design* measured, and it is superseded here.

A knee is a **derived** parameter — the product of a search process, carrying
search bias and per-arm noise. Offering all arms the **same fixed load** and
recording latency is a **direct observation under identical conditions**, which
is a strictly stronger basis. Saturation points differing is itself a
comparative result: it is exactly what the shared ladder is designed to expose.
Capacity is compared, but by direct measurement rather than by normalising each
arm against its own independently-found knee.

**Superseded text.** The first bullet of §8 ("cross-pattern ranking into a
single ordering") is **withdrawn**. What §8 says about writes, execution-model
isolation, and generalisation to real repositories **stands unchanged** — this
amendment authorises comparing patterns *within* the mock tier at shared loads,
and nothing more.

#### 4g.3 Design

| element | value |
|---|---|
| Ladder | 200 → 1200 req/s, step 100 — **11 rates, identical for all arms** |
| Ladder justification | brackets all archived knees (690–1040) with margin; knees are **not** used to derive the rates |
| Arms | 8 (4 patterns × sync/async) |
| Repetitions | 5 |
| Cells | 11 × 8 × 5 = **440** |
| Ordering | **rate-major, rep-minor, arm-innermost** |
| Warm-up / window / cooldown | 10 s / 30 s / 12 s, unchanged |

Arm-innermost ordering means all eight arms run consecutively within one
(rate, rep) block, so each block is a tight paired comparison and any host drift
is shared across arms rather than accumulating within one. Lower rates
(200–500) are retained deliberately: every archived knee is ≥ 690, so those
cells are expected to be flat for all arms, and running them makes
"identical below saturation" an **observation** rather than an assumption.

**No separate knee probes.** The ladder runs past saturation on every arm, so
the knee is derived by interpolation from the curve. This removes the 24
ramp-search probes and the arm-dependent-rate problem entirely. Ramps are
retained only as an optional discovery mechanism and are never compared against
steady cells.

#### 4g.4 Analysis

**Primary — threshold-free.** Paired difference in **cell-level p99** at each
shared offered rate, comparing the four patterns **within** the sync family and
**within** the async family, reported separately and never pooled (the
execution-model confound in §8 stands). Bootstrap 95% CI over the 5
repetitions. **A difference is claimed only where the CI excludes 0**; elsewhere
the report says "indistinguishable". Above roughly 700 req/s the saturated arms'
CIs are expected to be wide and overlapping, and that region is reported as
collapsed-vs-intact rather than as a graded ordering.

**Secondary — maximum load kept up with.** The highest ladder rate at which an
arm achieved ≥ 95% of offered requests with an error rate < 1%. **No latency
threshold is used**, because any absolute figure would be arbitrary: this study
has no external service-level requirement to anchor one to. This metric is
equivalent to the knee derived from the curve and is reported as such.

**Saturation diagnostics, per cell.** `offered_rate`, `achieved_rate`,
`load_fidelity` (achieved ÷ offered), `dropped_iterations`, `error_rate`,
`check_failures`, CPU, RSS, and connection-pool utilisation.

**Load-fidelity floor.** A cell below the floor (primary 95%; sensitivity 90%
and 98%) is **saturation evidence, not a latency data point**: the arm did not
keep up with offered load, so its percentiles describe only the fast requests
that got through. Without this a collapsed arm can show an excellent p99 by
serving a small fast subset — the ratio is what makes that visible.

**No absolute latency threshold appears in any headline claim.** A
latency-envelope analysis at 25/50/100 ms was considered and **rejected as
unsupportable** rather than demoted to secondary, since no defensible basis for
choosing among those values exists here. Selection for the downstream real-repo
phase therefore rests on the primary analysis alone.

#### 4g.5 Measurement limitations, stated in advance

1. **Completion-time window bucketing.** The three phase trends bucket by
   `Date.now() - started` evaluated *after* the response returns, i.e. by
   completion. Under a severe stall a request sent in one window and completed
   much later is attributed to a later window, so phase-window percentiles can
   read healthier than the cell was. **Primary latency is therefore read from
   `lat_cell`**, a trend recording every request with no window logic, which no
   stall can distort. Phase trends are retained as secondary diagnostics only.
2. **Per-cell wall-clock cap.** One k6 cell is capped at **180 s** against a
   nominal 52 s (≈3.5× headroom), and the whole process group is killed on
   expiry. A timed-out cell is recorded as a **failed cell, never a slow one**.
   This bound exists because a cell is otherwise unbounded: k6 waits on
   in-flight requests, and one wedged request held a cell to 2,377 s while its
   window p50 read 2 ms and p95 3 ms.
3. **Per-request timeout.** 5 s (`REQ_TIMEOUT_MS`), ~70× the worst in-regime p99
   observed in any pass, so a timeout is a saturation signal rather than an
   artefact.
4. **Saturation percentiles are queue-dominated.** Above an arm's knee its p99
   reflects queue depth, not the wiring. Per-rate p99 differences are therefore
   interpretive only in-regime; the out-of-regime comparison is collapsed-vs-
   intact, and `load_fidelity` carries the evidence for it.
5. **Single host, single worker, mock tier.** Unchanged from §8. This amendment
   does not extend any claim to real repositories, other databases, other
   machines, or multi-worker deployments.

#### 4g.6 Disclosure

A local, unpublished directional sweep on a shared hybrid laptop (not the study
host; no SMT offlining; one repetition) was run during diagnosis and informed
the choice of ladder. **That sweep is excluded from analysis and played no
evidentiary role** in the design above, and none of its numbers are reported as
results. Its only role was to motivate moving to a shared ladder; every rate,
metric, floor, and ordering here is fixed on design grounds and archived-knee
bracketing. It surfaced two harness defects (unbounded cell time, dropped
iterations unrecorded) that are fixed in §4g.5, and one measurement artifact
that produced the 2,377 s cell described there.

#### 4g.7 Cost

440 cells against the 640-cell knee-relative design, because the ladder is
shared rather than derived per arm. Indicative **8–14 h** on the §4a host,
under the §10 ceiling.

### 4h. Amendment 8 — repetition allocation, exact intervals, and fault isolation (2026-09-30, before any valid measured cell)

Dated before any cell that will be treated as main-run data. §4g fixed the shared
ladder and left three things undecided: how many repetitions each band gets,
how the intervals are computed at the resulting small repetition counts, and what
happens when a cell fails mid-run. This amendment fixes all three. It also
records two stale passages in §3, §6, §7 and §10 that still described the
retired knee-relative design, and re-pins the config hash.

No measured cell exists under Amendment 7 or 8, so none of these choices were
informed by a result.

#### 4h.1 Repetitions are allocated by band, not globally

§4g specified a single flat repetition count for all 11 rates. The bands are not
equally informative, so a single count is either wasteful where nothing
distinguishes the arms or underpowered where it matters most.

| band | rates (req/s) | reps | cells | rationale |
|---|---|---|---|---|
| flat | 200–500 | 2 | 64 | every archived knee is ≥ 690, so all eight arms are expected to behave identically here. This band makes "identical below saturation" an observation rather than an assumption, and needs few repetitions to show it |
| graded | 600–900 | 12 | 384 | every archived knee falls in this band, so this is where saturation begins to separate the patterns and where the primary comparison lives |
| saturated | 1000–1200 | 5 | 120 | the arms are expected to be collapsed and the percentiles queue-dominated. This band answers collapsed-vs-intact, not a graded ordering, and does not need the precision of the graded band |
| | | | **568** | plus 5 host-drift reference cells (§4d, re-anchored — see §4h.4) |

The 12 in the graded band is a deliberate choice to leave headroom: because
ordering is rate-major, rep-minor, arm-innermost, a (rate, rep) block is 8
consecutive arms and a complete checkpoint. Adding repetitions later is therefore
not rework — `--graded-reps 20` introduces 8 further complete blocks at six rates,
and resume keys on `(condition, rep)` so existing repetitions are untouched.
Raising the value requires no amendment; **lowering** it below 12 does, because
that is a reduction in committed power.

An earlier option of 20 repetitions in the graded band (824 cells, ~21 h) was
considered and **not adopted**: it concentrated the entire run's duration in the
part of the ladder that could not yet be shown to need it, and the additional
precision was not justified against the risk of losing a long session.

#### 4h.2 Primary interval is exact and distribution-free; bootstrap is demoted

§7 specified a percentile bootstrap for all intervals. **That is not usable at
this design's repetition counts and is demoted to a labelled sensitivity
analysis.**

The reason is structural, not incidental. The median of a bootstrap resample of
n observations cannot leave the observed range, so at n=5 the interval *is*
`[min, max]` regardless of the underlying shape. Measured by simulation, the
probability of detecting a one-standard-deviation shift is **0.43 at n=5, 0.72 at
n=10, 0.96 at n=20 and 0.998 at n=40**. Printing a bootstrap interval at n=5 and
calling it a 95% CI would assert precision the method does not have.

The primary interval is the exact order-statistic interval for the median of the
paired differences,

    [ x_(k), x_(n-k+1) ],  k = max{ k : P( Bin(n, 1/2) ≤ k-1 ) ≤ α/2 }

which is exactly the set of population medians that the exact binomial sign test
fails to reject at level α = 0.05. It assumes nothing about the distribution of
the differences, which matters here because a saturating load generator produces
exactly the heavy tails and stalls that would distort an interval- or
mean-based estimator. Validated by Monte Carlo: empirical coverage 0.960 at n=12,
0.962 at n=20 and 0.960 at n=40 against claimed attained coverage 0.961, 0.959
and 0.962.

**Every interval reports the coverage it actually attains, never the nominal
level.** Binomial tails are discrete, so at small n the narrowest available
interval already falls short of 95%, and that shortfall is printed:

| n | trim per tail | attained coverage |
|---|---|---|
| 2 | 0 | 50.0% |
| 3 | 0 | 75.0% |
| 5 | 0 | 93.8% |
| 12 | 2 | 96.1% |
| 20 | 5 | 95.9% |
| 40 | 13 | 96.2% |

This is why the flat band's 2 repetitions are adequate for what that band is
asked to show — a null — and would be inadequate for anything else: its
intervals are reported as coverage-limited and flagged `*`, never as 95% CIs.

#### 4h.3 Practical significance: a 30 ms margin on p99

An interval that excludes zero resolves a difference but does not say whether the
difference matters. Every latency interval is therefore also judged against an
explicit practical margin, and four outcomes are distinguished:

| outcome | condition | reading |
|---|---|---|
| practically equivalent | CI ⊂ [−margin, +margin] | no difference worth acting on |
| resolved but negligible | CI excludes 0 but lies inside the margin | a real difference, too small to matter |
| practically meaningful | CI ⊂ [−∞,−margin] or [margin,+∞] | worth acting on |
| inconclusive | CI straddles 0 or the margin | not resolved |

The margin is **30 ms on `cell_p99`**, and is declared in advance, not chosen
after seeing the spread. It is applied to the primary metric only; secondary
metrics are reported with intervals and left to the reader. "Resolved but
negligible" is a real and reportable result and is never collapsed into "no
difference".

#### 4h.4 Primary metric is `lat_cell`, and drift references re-anchor

The primary latency metric is the **p99 over the whole cell** (`lat_cell` in the
k6 summary), not the windowed trend. A severe stall moves samples between
completion-time windows, so windowing can relocate a stall rather than retain it;
`lat_cell` buckets none of the cell's requests. `lat_fidelity`, `dropped_iterations`
and the `cell` percentiles were being computed by the harness and then discarded
before reaching `cells.csv`; the runner now surfaces them. §6 is corrected
accordingly.

The host-drift reference cells in §4d were anchored at 25% of each arm's own
capacity knee. **Amendment 7 deletes the per-arm knee**, so that anchor no longer
exists. The reference is re-anchored to a single fixed cell — `s1_direct/sync` at
**200 req/s** — the lowest rung of the shared ladder, where every arm is expected
to be comfortably linear and a latency change is therefore attributable to the
host rather than the application. Five reference cells are spliced at evenly
spaced positions bracketing the session. They remain diagnostic only and are
excluded from every analysis result.

#### 4h.5 Fault isolation, and the resume property

Per §4g the grid is a single session of hundreds of cells. §4 stated that a
database change aborts the run; this amendment extends containment to every other
failure mode, and fixes what is lost when it happens.

- **One cell cannot end the session.** Each cell executes inside a guard that
  catches every exception. A crash, a port clash, a missing binary or an
  out-of-memory kill is recorded as a *failed* cell with its reason, and the
  session continues to the next cell.
- **A mutated database still halts the run.** Unlike a per-cell fault, a changed
  database invalidates every later measurement, so it is not contained.
- **A cell that hits the wall-clock cap is FAILED, not slow** (§4g.5). It is
  excluded from analysis and is listed in `failed_cells`.
- **Nothing measured is lost.** Each row is written and flushed as soon as its
  cell finishes, so a crash costs at most the single cell in flight.
- **Restart is exact.** Resume skips `(condition, rep)` pairs that already have a
  successful row. Failed cells are retried up to 3 attempts; a cell that fails 3
  times is abandoned and reported as exhausted rather than retried forever.
  Where a cell has more than one successful row, only its final attempt is
  analysed.
- **A run in which nearly everything failed is not a successful run.** Because
  containment prevents a systemic fault from stopping the session, a coding error
  or a broken environment would otherwise fail every cell identically and exit
  zero. A run with zero successful cells, or with at least half of them failing,
  exits non-zero.

**Demonstrated, not asserted.** `test_resume.py` hard-kills a run mid-flight with
`SIGKILL` (no cleanup, no flush-on-exit), restarts it on the same command, and
verifies: the rows written before the kill are intact; the restart resumes at
exactly the first outstanding cell in plan order; no pre-kill cell is re-executed;
no `(condition, rep)` pair ends with more than one successful row; and no planned
cell is missing. It separately injects transient and permanent faults to confirm
isolation and the retry/exhaustion policy. **20/20 checks pass.** The restart
boundary is exact: 119 cells completed before the kill, and the first cell
recorded after the restart is cell 120 in plan order.

Progress and failure notifications are sent to an ntfy endpoint
(`--notify-url`, or `SYNCASYNC_NOTIFY_URL`), defaulting to every 10 cells and on
every host-drift reference cell. Notification failure is caught and ignored: it
must never disturb a measurement.

#### 4h.6 Corrections to superseded sections, and re-pin

§3 (§92), §6 (§744), §7 (§752) and §10 (§830) still described the retired
knee-relative design — per-arm `1.0x`/`1.5x` knee loads, 40 repetitions, a single
bootstrap CI, and 640 cells. Those passages are **struck and dated here** rather
than silently rewritten, so the document's history stays legible.

Config hash: the two knee-derived entries (`knee.py`, `smoke_knees.py`) are
**removed** from the pinned set, since the shared ladder derives saturation from
the curve and neither file contributes to any measurement. Both files are kept on
disk for provenance. `test_resume.py` is deliberately **not** pinned: it
validates the orchestrator but contributes nothing to what a measurement is.
The pinned value for Amendment 8 is recorded in
`analysis/syncasync/results/config_hash.json`.

### 4i. Amendment 9 — substrate choice, and two harness defects (2026-09-30, before any valid measured cell)

Dated before any cell that will be treated as main-run data. Two independent
matters: a design question that was open and is now closed, and two defects
found in the harness while answering it. No measured cell exists under Amendment
7, 8 or 9, so nothing here was informed by a result.

#### 4i.1 The stress-test substrate is S2, chosen on prevalence, not on speed

An open question was whether the stress-test substrate should be the pattern
FastAPI developers actually use, or whichever of the FastAPI-native forms
benchmarks fastest. **It is S2, selected on corpus prevalence, and no
micro-benchmark was run.** This is recorded as a decision rather than left
implicit, because "we never considered the alternative" and "we considered it and
rejected it" are different claims.

Prevalence, at two denominators that must not be conflated:

| quantity | value | denominator |
|---|---|---|
| S2 — FastAPI resolves the dependency graph | **91.50%** (1,971) — **not reproducible from committed artifacts, see §4m** | 2,154 classified repos |
| C1 `Depends` present | **62.9%** (1,371) | 2,179 accepted repos |
| zero-DI cohort | **36.9%** (805) | 2,179 accepted repos |

> **The S2 row is flagged, not struck out.** It is *within* the classifier's
> bounds: S2 has a second branch (`verdict.py:180`) covering apps with no core
> construct, which raises the ceiling from 1,374 to 2,167, and the table
> reconstructs to within one repository. It is also **unverifiable here**,
> because the schema-0.3 evidence behind its S3/S4 cells was never persisted.
> The two independently derived rows below do not depend on that artifact. See
> **§4m**.

The construct rates use the 2,179 accepted repositories; the S-distribution uses
the 2,154 that the classifier actually examined, 25 having been skipped above the
8,000-file cap. The two tables do not share a denominator.

**The alternative was rejected, not overlooked.** Selecting the substrate by
benchmarking the candidates and keeping the fastest conditions every subsequent
comparison on the outcome metric: it biases the study toward finding no
difference, and a preregistration that fixes its substrate on the dependent
variable is not a preregistration. Prevalence selection carries no such bias,
because it is decided by data gathered independently of any latency measurement.

This also settles a framing error. C1–C4 are **construct counters within S2**
(`Depends`, `Security`, `Annotated[..., Depends]`, generator/`yield`), not four
DI architectures, and C3 is a strict subset of C1 — every one of the 384 C3
repositories also carries C1, because `Annotated[X, Depends(g)]` *is* a
`Depends` call in different syntax. A benchmark "comparing the four FastAPI-only
patterns" would therefore have compared mostly two spellings of one mechanism.

**Stated limitation.** The `s2_depends` arm is a **composite**: it exercises C1
`Depends` *and* a C4 generator/`yield` dependency for teardown *and* nested
sub-dependencies (measured: sync C1=22, C4=2; async C1=21, C4=1; C2 and C3 zero).
Nothing in it is attributable to a single construct. It was **not** decomposed,
because that would require a further micro-harness and a design change; readers
must not read "S2" as meaning plain `Depends`.

#### 4i.2 `gen_apps.py` could destroy the study apps, and did not match the design

`gen_apps.py` listed five patterns — `s1_direct`, `s2_depends`, `s3_middleware`,
`s4_dependency_injector`, `s4_dishka` — but `BUILDERS` held only four keys,
`s4_container`. `main()` iterated `PATTERNS` and indexed `BUILDERS[pattern]`, so
it raised `KeyError` on the fourth pattern. **It called `shutil.rmtree(apps/)`
first.** Running it would have deleted all eight committed, smoke-verified
`app.py` files and then died, leaving the study with no substrate.

The five-name design was never built: no builder was ever written for either S4
member, although the rationale for the split is documented (dependency-injector
supplements FastAPI's DI via `app.state`; dishka replaces it). Amendment 7's
shared-ladder design uses four arms, which is what `run_matrix.PATTERNS` and
`analyze.PATTERNS` both expect and what the committed apps contain.

Fixes:

- `PATTERNS` is now the four arms the study runs. The two-member S4 split is
  retained as `PLANNED_NOT_BUILT` with its reason, not silently deleted — it is
  the obvious first extension if S4 contrast is wanted, and it would need two
  builders and its own amendment, because it changes the arm set.
- **`validate()` runs before anything destructive.** It refuses on a pattern with
  no builder, on an orphan builder that would never be generated, and on a
  pattern with no `ARM_INTENT` entry. Each refusal names the problem and states
  that nothing was written.
- **The build is atomic.** Apps render into `apps.staging/`; the live tree is
  swapped in only once all eight exist and every one compiles. A failure at any
  point leaves the committed apps untouched and removes the staging directory.

**Substrate unchanged, and verified so.** The regenerated apps are
**byte-identical** to the committed ones — all 8 `app.py` and 9 `__init__.py`
compared by SHA-256 before and after. Had they differed by one byte, that would
have been a substrate change requiring its own amendment and a fresh equivalence
gate rather than a fold-into-a-bugfix. They do not differ, so this is a tooling
repair only. `test_gen_apps.py` pins the three properties (refusal before
destruction, survival of a broken build, atomic swap): **11/11 checks pass.**

#### 4i.3 The arms are exemplars by construction, not classifier-validated

The classifier assigns S1–S4 to a *repository* by asking which resolution
mechanism its code uses. That is a coarser question than "which pattern was this
app built with," and on two arms the two come apart:

| arm | intent | classifier | why |
|---|---|---|---|
| `s1_direct` | S1 | S2 | zero DI constructs (C1–C4 all 0); the classifier routes "FastAPI app present with no hand-rolled or container resolution" to S2. That bucket is a superset — 737 of the 1,971 corpus S2 rows also have zero constructs |
| `s3_middleware` | S3 | S2 | the `ambient_state_provider` rule requires the ambient read inside a `return`; this arm reads by assignment (`ctx = request.state.ctx`). The receiver `request.state` **is** supported — only the access shape is invisible |

Both divergences are the classifier being coarser than the question, not defects
in the arms. The resolution is therefore **not** to change the classifier:
extending the ambient-read rule to assignment-shaped access would move the
published corpus distribution, force a re-run over 2,179 repositories, and
invalidate the S3 precision audit — all to tidy a labelling claim about eight
synthetic apps.

Instead, each arm declares its intent and the mechanism establishing it in
`gen_apps.ARM_INTENT`, the two acknowledged divergences in
`gen_apps.KNOWN_DIVERGENCE`, and `conformance.py` reports intent against
classifier for every arm, failing on any **unrecorded** divergence. Current
status: 2/4 arms match outright, 2 carry a recorded divergence, 0 unrecorded, and
all four are consistent across sync and async.

**The paper's claim is restated accordingly:** the arms instantiate these
patterns **by construction**, and the corpus classifier — which labels real
repositories and is measurably coarser than the harness's question — is not used
to validate synthetic apps. The two divergences above are stated as limitations
rather than left for a reader to discover.

#### 4i.4 Config hash re-pinned

`gen_apps.py` is a pinned file, so this amendment moves the hash. It was
re-pinned **once**, after every change. Only the generator's digest differs from
the Amendment 8 value; all eleven other pinned files are unchanged. `conformance.py`,
`test_resume.py` and `test_gen_apps.py` are deliberately **not** pinned: they are
verification tools that contribute nothing to what a measurement is, and pinning
them would force a new hash whenever a test is improved. The declarations they
verify (`ARM_INTENT`, `KNOWN_DIVERGENCE`, `PLANNED_NOT_BUILT`) live in
`gen_apps.py`, which is pinned.

Verified after the change: functional-equivalence smoke **passes** (8 arms × 13
probes, all identical, read-only surface intact); the §4h.5 restart proof still
**passes 20/20** with the same exact resume boundary (119 cells before the kill,
resuming at `s4_container/async@600 rep=6`); the ladder is still exactly **568
cells** with no duplicate keys; and 16/16 preregistration-to-code numeric claims
still agree. No box has been provisioned and no cell has been run.

### 4j. Amendment 10 — the primary metric was never computed, and the guard that caught it (2026-09-30, before any valid measured cell)

Dated before any cell that will be treated as main-run data. §4i closed the
design; Amendment 8 proved the bookkeeping against stubs. **Neither ever
executed the harness against real k6.** This amendment records the defect that
only a real cell could find, the guard added to make the class of defect
detectable, and the tooling gaps that made a freshly provisioned box unable to
run anything at all.

#### 4j.1 `p(99)` was never computed: the study's primary endpoint would have been silently empty

`k6/harness.js` never set `summaryTrendStats`. k6's default is
`[avg, min, med, max, p(90), p(95)]` — **`p(99)` is not in it**, so k6 never
computes the statistic and `t.values['p(99)']` is `undefined`. `JSON.stringify`
drops `undefined` values, so the key vanished from the summary entirely:
`handleSummary` returned a `cell` object with no `p99`, `runner.py` set
`cell = {...}`, `run_matrix.py` read `c.get("p99")` → `None`, and the cell was
written with an empty `cell_p99`.

Three properties made this the worst available failure:

- **It was silent.** k6 exited 0, the harness exited 0, `run_matrix` recorded
  `failed=0`, and the row flushed normally. Nothing errored at any layer.
- **It was invisible in aggregate.** `med` *is* a default, so `p50`, `p95` and
  `mean` all populated. Half the latency columns looked healthy while the half
  that decides the study did not.
- **It was fatal.** `analyze.py` skips pairs where either value is `None`, so
  all 568 cells would have completed "cleanly" over ~13 h and the run would
  have surfaced as `no data` at analysis time. `http_req_duration.p99` and the
  window percentiles were dead in exactly the same way.

Fixed by declaring the statistics explicitly in both scenario branches:
`['avg', 'min', 'med', 'max', 'p(50)', 'p(90)', 'p(95)', 'p(99)']`. The asset
was pinned by digest rather than by version alone.

**Recorded as a validity lesson, not a footnote.** Nothing in a local
`smoke.py` run, in 20/20 synthetic resume checks, or in a byte-identical
`config_hash` comparison could have detected this: the defect lives in the
interaction between a pinned JS file and the load generator's defaults. The
study's own restarts did not work, and the test suite was green throughout.
Only executing one cell against the real generator on the real box exposed it,
53 seconds in, having cost nothing.

#### 4j.2 The guard: a cell that served its load but produced no latency

`run_matrix.no_latency_contradiction()` now halts the run when a cell that was
not cut off by the wall-clock cap **and whose `load_fidelity` is at or above the
95 % floor** still has no primary sample. The fidelity condition is load-bearing
and is not a convenience:

A **saturated** cell legitimately has no `p99`. That is the definition of
saturation evidence in §3/§7 — the arm did not keep up, so its percentiles
describe only the requests that got through. Blanket-halting on a null `p99`
would have stopped the run at the first saturated cell in the 1000–1200 band,
which is exactly where saturation is *expected*. The guard therefore fires only
on the **contradiction**: fidelity says the offered load was served, yet there
is no latency.

It is a **hard stop, never a retry.** The cause is deterministic, so consuming
`MAX_ATTEMPTS=3` would burn three cells' worth of the timing budget to produce
the same empty trend. This mirrors the existing database-mutation halt. Nine
cases are pinned in `test_resume.py`, including the four that must *not* trip
it: fidelity below the floor, fidelity of zero, fidelity unknown, and a p99 of
`0.0` (a value, not a null).

#### 4j.3 A real sample count, because a p99 from three samples is not a p99

k6 v2 does not place a sample count in a Trend's summarised `values` either, so
`cell_count` would have been permanently empty. It is now counted by an explicit
`cell_samples` Counter incremented alongside every `lat_cell.add()`. This is
recorded because sample count is what distinguishes a p99 resting on 40
requests from one resting on 40,000; without it the two are indistinguishable
in the CSV. `cell_count` is not used by the primary analysis.

#### 4j.4 Nothing installed the load generator

`sync_to_box.sh` runs under `set -e` and immediately calls `uv venv` and
`k6 version`. **No file in the repository installed `uv` or `k6`.** The earlier
box must have had both installed by hand, by a step that is not in the repo; a
freshly provisioned box dies on the first sync. Confirmed on this box: both
`MISSING` before intervention. Two further undocumented manual steps surfaced
the same way — `sync_to_box.sh` extracted into `/root/study` without creating
it, and `prepare_box.py` must run as root against a live sysfs.

`bootstrap_box.sh` now installs and **verifies** the measurement environment:
`uv` via the official installer, and **k6 v2.2.0** — chosen to match the
archived study box's generator exactly (`k6 v2.2.0, commit/00a9a1b7f5,
go1.26.5`), so the harness is known-good against this binary rather than
against whatever "latest" happened to be. The k6 `.deb` is resolved from the
release API and its **sha256 is checked against the published digest**; a
version pin alone does not detect a replaced artefact. Because it decides what
the numbers mean, `bootstrap_box.sh` is **added to the pinned set** (13 files).

#### 4j.5 Two display defects that misreported the pinning

Both are corrected, and both are recorded because a reader auditing the host
would otherwise draw a false conclusion:

- `prepare_box.py` printed `online after offlining: [2, 4, 6]`, omitting
  cpu0. The kernel exposes no `online` file for the boot CPU because it cannot
  be offlined, and the old code filtered on that absent file. The report read
  as though the server were confined to **two** physical cores rather than the
  preregistered three. Now prints `[0, 2, 4, 6] (nproc=4)`.
- `runner.py`'s `physical()` returned whole **sibling groups** and printed them
  as `physical cores: server=[0,1,2,3,4,5]` — six physical cores on a
  four-core box. It now returns the physical core id. Overlap *detection* was
  never affected (two CPUs share a core iff their sibling sets intersect, iff
  their core ids are equal); only the label was false.

The underlying pinning is correct and was confirmed independently of both:
`/sys/devices/system/cpu/online` = `0,2,4,6`, `nproc=4`, server `[0,2,4]` on
physical cores `[0,2,4]`, k6 + sampler `[6]` on physical core `[6]`, siblings
`1,3,5,7` offline, `assert_disjoint()` passing.

#### 4j.6 Host actually used, and evidence

Vultr `voc-c-8c-16gb-150s-amd` (ord), 8 dedicated vCPU AMD EPYC, Ubuntu 22.04.5,
kernel `5.15.0-191-generic`, 15.6 GB — **the same kernel and distro as §4's
recorded host**, so the host record in §4 is reproduced rather than replaced.
Python 3.12.14, k6 v2.2.0, database hash `ec432e8211b9767a…` unchanged across
every cell. Debian 13 (trixie, `os_id=2625`) was available on this plan and
considered; it was not adopted because it changes nothing for the sync-vs-async
contrast, which runs both arms on the same box, and would require rewriting the
§4 host record for no scientific gain.

Evidence, all before any main-run cell:

| check | result |
|---|---|
| functional equivalence smoke, on box | 8 arms × 13 probes, all identical |
| real cell, metric round trip | `cell_p99=2`, `cell_count=10401`, fidelity 1.0, 0 dropped, DB unchanged |
| **live-stack `SIGKILL` mid-cell** | 1 row survived; restart reported `resume: 1 successful cells already recorded`; re-ran only the next cell; `rep=0` retained `p99=5` (**not** re-executed); no duplicate keys; 0 stray `uvicorn` |
| local suite | `test_gen_apps.py` all checks, `test_resume.py` 29/29, `smoke.py` pass, 14/14 prereg-to-code |

`REVIEWGATE_KEEP_SUMMARIES=1` was added to `runner.py` to retain the raw
`handleSummary` payload. Every metric depends on that one JSON file and k6 drops
keys it never computed rather than erroring, so a missing percentile is
undetectable unless the raw file survives. `sync_to_box.sh` now creates
`/root/study`; `destroy_instance.sh` exists because nothing in the repository
ever destroyed an instance and an orphaned dedicated-CPU box bills indefinitely.

**Config hash for amendment 10:**
`961ddd86df27f7ef64156a7c17d77777aa65069484ca8f62b942722fa54afc09`, pinned after
all changes above and verified byte-identical on the study box. Changed from the
Amendment 9 value: `pool+runner`, `pinning`, `orchestrator`, `harness`, and the
added `bootstrap`. Unchanged: service, routes, generator, database, seed, smoke,
analysis, drift.

### 4k. Amendment 11 — the primary metric has 1 ms resolution, and the margin
was 30x the signal (2026-10-01, before any valid measured cell)

Amendment 10 made the primary metric *exist*. It did not make it *usable*. Two
defects in the analysis survive that fix, both discovered by inspecting the 47
cells of the first Amendment 10 attempt rather than by reasoning about the code
in advance. The attempt was stopped at 47/568 with $0.40 of instance time spent;
those cells are retained at `results/evidence/amend10-first-attempt/cells.csv`
and are the evidence for everything below.

#### 4k.1 The defect: `cell_p99` is quantised to whole milliseconds

`k6/harness.js` records `lat_cell` from `Date.now()` deltas. k6's `Date.now()`
returns an integer millisecond count, so **every latency sample is a whole
millisecond** and `cell_p99` can only ever take integer values.

Measured, not inferred. Six consecutive repeats of one cell
(`s1_direct/sync@200`, the lightest arm at the lowest rate):

```
cell_p99 (all six repeats)          2, 2, 2, 2, 2, 2
http_req_duration p99               1.580  1.551  1.597  1.572  1.671  1.585
                                    mean 1.5927 ms   stdev 0.0414 ms   range 0.1202 ms
```

Across all 47 first-attempt cells the only `cell_p99` values that occurred were
`2` and `3`. The primary metric returned an identical value for six independent
repeats of a cell whose true p99 varied by 0.12 ms. An exact sign test on a
metric with no variance is a coin flip: it cannot resolve any effect, at any
confidence, at any sample size.

The effects in this workload are 0.1–0.5 ms, measured as
`cpu_seconds_per_req` spanning 1610–2348 µs across the four patterns. A 1 ms
grid cannot express them. **The study as specified could not have detected its
own primary effect.**

The fix is free. k6's own `http_req_duration` is measured by a Go-native timer
with sub-millisecond resolution, and it covers the **same request population**
as `lat_cell`: every request in the cell, no window bucketing, so the
Amendment 7 §4g.5.1 argument against completion-time windows applies identically
and remains satisfied. It carries a constant k6 client-side overhead that is
common to both arms of every pair and cancels from the difference. The
`summaryTrendStats` fix from Amendment 10 is what makes its `p99` available at
all, so the two changes compose rather than conflict.

`http_p99` becomes the primary. `cell_p99` is retained in `METRICS` as a coarse
diagnostic, and the Amendment 10 guard now fires if **either** is missing, so a
silently broken `lat_cell` trend is still caught.

#### 4k.2 The defect: a fixed ±30 ms margin cannot span a 19x range

The ladder's p99 runs from ~1.6 ms at 200 req/s to ~30 ms at 1200 req/s. A fixed
±30 ms margin is therefore **1883% of the signal at the bottom of the ladder and
99% of it at the top**. In the flat band it exceeded the entire observed spread
by 30x, which made "practically equivalent" the only reachable verdict there. The
null result was encoded in the threshold, not discovered from data.

Demonstrated on one synthetic 152-row dataset, same CIs, both rules:

```
                          old (fixed ±30 ms)     new (relative)
"practically equivalent"        12 / 12              4 / 12
```

The margin is now **relative**: `0.10 x` the pair's own baseline (arm a's median
at that rate), so it scales with the regime.

The fraction is calibrated on within-condition **repeatability**, never on
between-condition differences, so it cannot bias the effects it is used to judge.
Measured repeat stdev/mean was 2.6% at 200 req/s and 16% at 1200 req/s. A 10%
margin sits above the noise in the bands where the study has power and below it
in the saturated band — so the saturated band is reported as **under-powered**
rather than as evidence of equivalence. `analyze.py` prints the rule and the
per-pair basis, and records the rule in `analysis.json` so no reported number is
ambiguous about its derivation.

#### 4k.3 Three analyzer correctness fixes found alongside

Found by audit while in this file, not by a failing test:

1. `classify()` returned "resolved but negligible (inside margin)" for a CI that
   **straddled** the margin, e.g. `[10, 90]` against a margin of 30. The
   interval excludes zero but does not exclude the margin, so neither
   equivalence nor a meaningful difference is demonstrated. Now returns
   "inconclusive vs margin". 11-case table in the local suite.
2. `secondary_metrics` called `paired(sync, async, m)` while section A calls
   `paired(async, sync, ...)`, so every secondary metric carried the **opposite
   sign** from the headline it accompanies. Argument order corrected.
3. `completeness()` iterated *observed* keys, so a condition that produced no
   cells at all was absent from the report rather than counted as a shortfall of
   zero. It now walks the planned grid and reports an explicit `absent` list.

#### 4k.4 What this cost, and what it says about the design

Zero additional instance time: 47 cells and ~$0.40 under Amendment 10, then
stopped. The retained evidence is what exposed all of the above.

The honest summary of the last two attempts is that the ladder, the host
topology, the pinning, the resume logic and the fault isolation were all correct
and all verified before the run. What was wrong was the **analysis instrument**,
in ways no preflight on those components could have surfaced — the pipeline was
faithfully recording a number that could not answer the question. Amendment 10's
guard is what made the second failure loud instead of silent, which is the case
it was written for.

**Config hash for amendment 11** (measurement code as run; superseded for
repetition allocation by Amendment 12 below):
`5ba95a3509b5ab63db048e93e23fe11e87b86ded31093adff8e2e1ddc50a2a27`, pinned after
all changes above. Changed from Amendment 10: `pool+runner` (new `http` field on
`RampResult`), `orchestrator` (`http_*` CSV columns, guard checks both p99
sources), `analysis` (primary metric, relative margin, `margin_for`, three
correctness fixes). Unchanged: service, routes, generator, database, seed, smoke,
drift, bootstrap.

### 4l. Amendment 12 — repetition allocation, corrected against the power curve
(2026-10-01, mid-run, before any cell was collected under the new allocation)

Amendment 8 allocated repetitions per band as 2 / 12 / 5. That table was chosen
on a qualitative argument about which band is informative. It was never checked
against the **power of the test Amendment 8 itself chose**, and when that check
was finally run, the flat band's entry turned out to be indefensible.

#### 4l.1 The defect: at n=2 the sign test cannot reject at any level

The primary interval is the exact two-sided sign test on the median of paired
differences (§4h.2). Its rejection region at count n is `k` trim points from
each end, so its attainable null size is `2 * P(Bin(n, 0.5) <= k-1)`. Because
that quantity is **discrete**, small n cannot reach α=0.05 at all:

| n | attainable size | valid 5% test? | power @1.5 sd |
|---|---|---|---|
| 2 | **0.5000** | **no** | — |
| 3 | 0.2500 | no | — |
| 4 | 0.1250 | no | — |
| 5 | 0.0625 | no | — |
| 6 | 0.0312 | yes | 0.660 |
| 8 | 0.0078 | yes | 0.575 |
| 12 | 0.0005 | yes | **0.958** |

At n=2 the smallest available rejection region has null size **0.50**: it rejects
half the time when the true effect is exactly zero. The wide interval that
`analyze.py` reports at n=2 is the observed range, and the design already
flagged it (`*`, attained coverage 0.50, "not a real confidence interval"). The
flat band was allocated 2 repetitions partly to make "identical below
saturation" an *observation*. At n=2 it cannot: there is no test to reject with,
so the band can describe and cannot infer.

#### 4l.2 A trap worth recording: power is not monotone in n here

Between k=1 and k=2 the power curve **falls**. Minimum detectable effect at 80%
power, by n:

```
n:      2     3     4     5     6     8    10    12    16    20
min:  1.21  1.46  1.60  1.71  1.79  1.92  1.38  1.12  1.05  0.84   (units of within-condition sd)
```

`n=2` beats `n=5` and `n=8` for a 1-sd effect, which is an artefact of discreteness
rather than a virtue of small n. So "the saturated band has 5, more than the flat
band's 2, therefore better" is **false** as stated, and was the reasoning that
produced the original table. The only band that was well powered is the graded
band at 12 — which is where §4h.1 said the primary comparison lives, so the
conclusion survives; the justification for the other two numbers did not.

#### 4l.3 The change

| band | rates | reps (Amd 8) | reps (Amd 12) | cells (Amd 8) | cells (Amd 12) | reason |
|---|---|---|---|---|---|---|
| flat | 200–500 | 2 | **6** | 64 | 192 | smallest count admitting a valid test |
| graded | 600–900 | 12 | 12 | 384 | 384 | already 0.958 power at 1.5 sd; unchanged |
| saturated | 1000–1200 | 5 | **8** | 120 | 192 | 8 is the smallest count above the discreteness floor that also beats 5 |
| | | | | 568 | **768** | + 5 host-drift reference cells |

`graded` is deliberately **not** raised. Its power is already good, it is 384
cells of an 8-hour run, and Amendment 8 reserved the right to top it up to 20
later with no rework if the graded band turns out to be under-powered. That
option remains open and unused.

The saturated band at n=8 is still the weakest part of the design. At 1200 req/s
the measured repeat stdev was 4.9 ms against a 30 ms mean (16%), so an 8-rep
band cannot resolve a 10% effect there. It is raised because 5 is worse than 8,
not because 8 is sufficient. §7's "unresolved is the expected outcome for a real
difference below the threshold" applies to this band and is not evidence of
equivalence.

#### 4l.4 Timing and cost, stated

The ladder is rate-major, so raising reps in the flat and saturated bands adds
**complete (rate, rep) blocks of 8 cells** at the end of each band's block, and
resume keys on `(condition, rep)` — every rep already measured is retained and
never re-executed. 200 additional cells at ~53 s is ~2.9 h, taking the run from
~7.9 h to ~10.8 h, and the instance cost from ~$1.80 to ~$2.40 against the $50
ceiling in §10.

The run was **stopped** at 24/568 to make this change rather than edited under a
live measurement. Those 24 cells are kept and were collected under the
Amendment 11 measurement code, which is unchanged by this amendment; only the
repetition counts differ, and every cell already measured is a member of the new
plan.

**Config hash for amendment 12:**
`2a1f334135cdf9d608496243617c99642c1c42c4bc0a540d78155877a7c2c434`, pinned after
the two repetition-table changes. Changed from Amendment 11: `orchestrator`
(`REPS_BY_BAND`, cell count) and `analysis` (the matching `want` in
`completeness()`, which is duplicated rather than imported and is verified
against the orchestrator's table by a local check).

### 4m. Amendment 13 — the substrate-prevalence citation was arithmetically
impossible, and is withdrawn (2026-10-01, mid-run, no harness change)

Amendment 9 (§4i.1) justified choosing S2 as the stress-test substrate on
prevalence, and cited `docs/audit_preregistration.md` §10.10 for it:

| quantity | value | denominator |
|---|---|---|
| S2 — FastAPI resolves the dependency graph | **91.50%** (1,971) | 2,154 classified repos |
| C1 `Depends` present | **62.9%** (1,371) | 2,179 accepted repos |
| zero-DI cohort | **36.9%** (805) | 2,179 accepted repos |

**The 91.50% figure cannot currently be reproduced. It is not withdrawn as
false — it is unverifiable from anything committed.**

An earlier draft of this amendment asserted the figure was *arithmetically
impossible*, on the grounds that `extractor/verdict.py` assigns S2 only when
`depends_total + security_total + annotated_depends_total > 0`, which holds for
1,374 of 2,179 accepted repositories, so S2 ≤ 1,374 and the claimed 1,971 would
need 597 of 805 zero-core repositories to be misses. **That reasoning was
wrong, and is retracted.** `classify()` has a **second S2 branch** at
`extractor/verdict.py:180`: a repository with no core constructs but a nonzero
`fastapi_app_count` is classified S2, on the rationale "FastAPI app present with
no hand-rolled or container resolution". 793 of the 805 zero-core repositories
take that branch.

| cell | claimed | correct bound | status |
|---|---:|---:|---|
| S1 | 11 | ≤ 12 | reachable |
| S2 | 1,971 | ≤ 2,167 | reachable |
| S3 | 165 | — | no evidence persisted |
| S4 | 7 | — | no evidence persisted |
| total | 2,154 | 2,179 | 25 skipped above the 8,000-file cap |

Reconstruction: `2,167 − 25 skipped − 165 S3 − 7 S4 = 1,970` against a claimed
1,971 — a **one-repository** difference. The four cells sum to exactly 2,154.

**So the numbers are plausible and most likely were computed correctly by the
schema-0.3 pass. The defect is that the pass was never persisted**, so §10.10 is
a set of numbers with no artifact behind them. That is a reproducibility defect,
not an arithmetic one, and the distinction matters: the fix is to re-run and
write down the evidence, not to retract a result.

What survives from the original investigation is a genuine and independent
finding, which stands on its own: `analysis/recall_probe.py` re-scans all 805
zero-construct repositories from local source and resolves every
`Depends`/`Security` hit against the file's import bindings
(`analysis/out/recall_probe.md`).

| evidence | value |
|---|---|
| AST re-parse miss rate, all 805 repos | 0.75% (Wilson 95% CI 0.34%–1.62%) |
| miss rate after import-origin filtering | 0.12% (1 of 805) |

The single confirmed miss has a named mechanism: a project re-exports FastAPI
through a local module (`from pkg.fastapi_stub import Depends, FastAPI`), so the
extractor's `imports_fastapi` gate cannot see through the wrapper. Every other
name match in the disputed population resolves to a third-party library
(`typer_injector`), a local class, Flask-Security, or an attribute call such as
`env.Depends(...)` on an emscripten object — all correctly excluded. So the
zero-construct verdicts are sound, and the 36 rows the probe flags are a
sensible, small target for the human audit rather than a 74% failure.

Two further findings, recorded here so the census defects are not rediscovered
later:

1. **S3 and S4 cannot be recomputed from the frozen reports.** The reports
   are schema 0.2 / extractor 0.2.1; `file_details` has no `manual_di_sites` and
   no `ambient_state_providers`, and `aggregate` has no external-library
   fields. The schema-0.3 pass that would have supplied them was never
   persisted. `non_fastapi_depends_sources` is not a substitute: 13
   repositories, 4 distinct bare names, no module origin. So the S3 and S4 cells
   of §10.10 are **unverifiable here even though they are individually plausible**
   — the reconstruction above has to *assume* the claimed 165 and 7 rather than
   derive them. A four-cell distribution cannot be re-established from the
   committed artifacts until the schema-0.3 pass is re-run and saved.
2. **`annotated_depends_total` was inflated ~46% by a double-count.**
   `extractor/visitor.py` appended every `Annotated[..., Depends]` used as a
   *parameter annotation* twice — once via
   `_check_annotation_for_annotated_depends` and once via the generic
   `visit_Subscript` — and `extractor/extract.py:205` sums that list. C3 sites
   were 23,241 rather than 12,478; the median per repository was 10 rather than
   7. The type-alias form was never affected, which is why the error looked
   inconsistent. Fixed, with 7 regression tests in
   `tests/extractor/test_visitor_annotated.py` that fail 5/7 against the
   pre-fix code. **0 of 2,179 repositories cross the `core > 0` boundary**, so
   no S1–S4 verdict and no audit sampling frame changes. The frozen reports are
   left unmodified on purpose; the corrected row is regenerated read-only by
   `analysis/c3_correction.py`.
3. **Construct precision passes.** `analysis/precision_probe.py` verifies 2,113
   of 2,147 sampled call sites (98.42%, Wilson 95% CI 97.80–98.86%) against
   source, above the pre-registered 90% bar.

**Effect on this benchmark: none.** No harness, ladder, topology, repetition
table, pin or measured cell changes, so no cell already collected is
invalidated and the run continues under the Amendment 12 config hash
`2a1f3341...`. The design decision survives; only its stated justification
changes.

**The substrate choice is re-grounded on independently derivable numbers.**
S2 remains the substrate, and the basis that survives scrutiny is that `Depends`
is present in **62.9%** of accepted repositories (1,371/2,179) and some core
construct in **63.1%** (1,374/2,179) — both recomputable from the frozen
reports by `analysis/aggregate.py` and `analysis/derive_strategy_distribution.py`,
with no dependency on the unpersisted schema-0.3 pass.

Note the relationship between those two figures and the 91.50%: under the
second S2 branch, "S2" also covers the 793 apps (36.4%) that instantiate
`FastAPI()` yet use no DI construct at all. That is a *classification* fact, not
a *prevalence* fact — a repository with no `Depends` call anywhere does not
evidence that FastAPI DI is prevalent. So 91.50% overstates DI adoption even
though the number itself is reachable, and citing it as the prevalence basis
for the substrate would overstate what the corpus shows. The paper should
carry **62.9%** (`Depends` present) as the DI-prevalence figure, and use
91.50% only if it is explicitly labelled as the classifier's S2 share rather
than DI adoption — and only once the S3/S4 cells are reproducible.

## 5. Read paths only

The app exposes the **12 read routes** of the original 21-route app. The 9 write
endpoints are absent; the database is opened `mode=ro` and file mode `0444`, and
`build_db.py` verifies that INSERT/UPDATE/DELETE are refused. The smoke test
additionally confirms 405 on write methods of read paths and 404 on the removed
write paths.

**This study makes no claim about write performance.** Write-heavy workloads
are where sync-vs-async usually diverges most, so the omission is a real limit
and not a convenience.

## 6. Metrics

> **Corrected by Amendment 8 (§4h.4), 2026-09-30.** The primary latency
> percentile is p99 over the **whole cell** (`lat_cell`), not over the measured
> window. Windowing by completion time can relocate a severe stall between
> windows rather than retain it. `load_fidelity` and `dropped_iterations` are
> recorded per cell. The windowed trend is retained as a diagnostic only.
>
> **Superseded by Amendment 11 (§4k.1), 2026-10-01.** The primary latency
> percentile is now p99 of k6's `http_req_duration`, not of `lat_cell`. Both
> cover every request in the cell, but `lat_cell` is built from `Date.now()`
> deltas and is therefore quantised to **whole milliseconds** — six repeats of
> one cell returned `cell_p99 = 2` every time while the true p99 varied by
> 0.12 ms. A 1 ms grid cannot express this workload's 0.1–0.5 ms effects.
> `cell_p99` is retained as a coarse diagnostic.

p50, p95, p99, error rate, achieved throughput, load fidelity, dropped
iterations, CPU-seconds per completed request, peak RSS. CPU-seconds are divided
by completed requests, so an arm is not rewarded for serving fewer requests at
the same offered rate.

## 7. Analysis

> **Superseded by Amendment 8 (§4h.2, §4h.3), 2026-09-30.** The bootstrap CI below
> is **demoted to a labelled sensitivity analysis**, because at the repetition
> counts this design actually uses (§4h.1) a percentile bootstrap interval is
> degenerate — at n=5 it equals `[min, max]` regardless of the data's shape.
> Reps are **allocated per band** (2 / 12 / 5), not globally at 40. The primary
> interval is the **exact distribution-free order-statistic interval** for the
> median of the paired differences, reporting **attained coverage** per cell.
>
> **Superseded by Amendment 11 (§4k.2), 2026-10-01** on one point: the margin is
> now **relative** (0.10 x each pair's own baseline), not a fixed 30 ms. The
> ladder spans p99 from ~1.6 ms to ~30 ms, so a fixed ±30 ms margin was 1883% of
> the signal in the flat band and forced "practically equivalent" everywhere
> there — a null encoded in the threshold. The relative fraction is calibrated
> on within-condition repeatability, never on between-condition differences. The
> text below is retained for the record and is **not** the analysis that was run.

Fixed here; `analyze.py` implements exactly this and is covered by the config hash.

1. ~~**Per condition:** median of the 40 reps with a **bootstrap 95% CI**
   (10,000 resamples, percentile method, seed 20260928).~~
2. ~~**Per pattern per load:** the **paired** sync-minus-async difference of
   medians, with a paired bootstrap 95% CI that resamples *rep indices* and
   carries each index across both arms, so drift in box state at a given index
   is shared rather than attributed to the execution model. This is the primary
   comparison.~~
3. ~~**A CI spanning zero is reported as "unresolved at n=40."** It is never
   reported as "no difference" and never as "no effect."~~

**Not done, and not to be added post hoc:** p-values, interaction or 2x2 tests,
multiplicity correction, outlier removal, per-rep trimming, or any ranking of
the four patterns into a single league table. Per-rep distributions go to the
appendix. Nothing is discarded.

**Power, stated in advance:** at n=40 the overload arm resolves only differences
of roughly 30% or larger. At capacity, smaller. An "unresolved" result is the
expected outcome for a real difference below that threshold, and is not evidence
of equivalence.

## 8. What this study does and does not support

**Supports:** for a read-heavy FastAPI app on one machine with one worker and
SQLite, how the four DI patterns compare to each other under each execution
model, and how much the sync-to-async difference changes between capacity and
overload. Each app's knee is itself a result.

**Does not support, and must not be claimed:**

- anything about write performance (§5)
- that the comparison isolates "DI under async" — the async arm uses
  `aiosqlite` and `async def` handlers, so **sync-vs-async here is a difference
  between two implementations**, not a controlled manipulation of execution
  model alone
- generalisation to real repositories, other databases, other machines, or
  multi-worker deployments. This is one synthetic app, one box, one worker.
- ~~cross-pattern ranking into a single ordering. The 8 knees differ, so "P2 is
  faster than P3" is not a claim this design supports at a shared rate.~~
  **Withdrawn by Amendment 7** (§4g.2): the design now uses a single shared
  offered-load ladder, where a cross-pattern comparison is a direct
  observation under identical conditions rather than a comparison of two
  independently-derived knees. Comparing **within** the sync family and
  **within** the async family is supported; a single pooled ordering **across
  both families is still not**, because sync-vs-async is a two-implementation
  difference (see the third bullet above).

## 9. Smoke, run before any measurement

`smoke.py` verifies functional equivalence in-process, with no server, no port
and no load:

- all 8 apps expose **exactly** the 12 read routes, same paths, methods, auth
  levels, and **no write method anywhere**;
- all 8 return **byte-identical** status and body on all 12 routes plus the 401
  probe;
- write methods on read paths return 405; the 9 removed write paths return 404.

**Result: passed.** 8 arms, 13 probes each, all identical
(`results/smoke_equivalence.json`).

The smoke also measured one thing that must be disclosed rather than assumed.
The sync arm drives the shared `async def` service layer through `resolve()` so
that all 8 apps run *literally the same* service code and no arm can drift. The
cost is **under 0.5 us per request** (0.169-0.46 us observed across runs; the
figure is noisy at this scale and is stated as an upper bound, not a point
estimate), uniform across all four sync patterns. The 0.169 us figure is the
on-box Amendment 11 measurement, lower than the 0.18-0.46 us range recorded
under Amendment 10; the range is widened to include it rather than the
discrepancy being left unexplained, and it remains an order of magnitude below
the 0.1-0.5 ms effects under study. It therefore does not affect
pattern-to-pattern comparison within the sync arm, and at the per-request costs
observed it is well under 1%. It is reported because a non-zero, measurable
overhead in one arm is exactly the kind of thing that should be stated in
advance rather than discovered later.

**Smoke cell data is written for provenance and never analysed.** `analyze.py`
refuses to read a smoke directory.

## 10. Cost

640 cells at 52 s of in-k6 time each, plus ~0.3 s median recorded startup, plus
per-cell teardown/drain that is **not measured** — which is the main source of
uncertainty in the wall-clock estimate. 24 knee probes, each a reference window
plus a ladder of ramps, dominate the non-cell time.

Indicative total: **~12-21 h** for the grid plus knees, on the 8-vCPU box
described in §4a. The dollar figure is **not stated here**; it is read from the
rental record at provisioning time. A budget ceiling of $50 is authorised; CPU
count is fixed at 8 vCPU and will not be increased, so a plan that costs more per
hour than that ceiling allows over ~20 h must be met by shortening the run or
splitting it across sessions, never by resizing the box — resizing would change
the unit under study and void the pinned configuration in §4.

> **Amendment 7 supersedes both figures** (§4g.7). **Amendment 8 (§4h.1)
> supersedes the cell count again**: 568 cells plus 5 drift references, with
> repetitions allocated 2 / 12 / 5 by band rather than uniformly. Indicative
> total **~13-16 h**. The ceiling, CPU count, and the no-resizing constraint are
> unchanged.

**Amendment 7 supersedes both figures.** Under §4g the main run is **440 cells
and no knee probes** — the ladder is shared across arms and the knee is derived
from the curve (§4g.3), so the 24 probes that dominated the non-cell time above
are gone. Indicative total becomes **~8-14 h**. Cell count falls from 640
because a per-arm knee is no longer needed; the ceiling, CPU count, and the
no-resizing constraint are unchanged.

---

## 11. Order of operations

**Superseded by Amendments 7 and 8** (§4g.7, §4h). The knee-probe steps are
removed because the shared ladder needs no per-arm rates; the knee is derived
from the curve. The retained sequence is:

1. Provision the box. Take SMT siblings `1,3,5,7` offline, verify core count,
   topology, and disjoint pinning per §4a, and record the plan type.
2. **Smoke on the box** (8 arms × 13 conditions, one-rep). Harness only;
   discarded. Confirms every arm still imports, serves, and reports its
   diagnostics under the renamed paths and new summary fields.
3. Report the smoke outcome and the per-arm saturation point. **Stop.**
4. On explicit approval: repetition 1 of the main run (11 rates × 8 arms =
   88 cells), rate-major.
5. Report repetition 1 in full. **Stop.**
6. On explicit approval: repetitions 2-5 (352 cells).

Steps 1-3 are cheap. Step 4 is the expensive commitment and is gated on approval
after the smoke, because a saturated arm at a given ladder rate is only visible
by running it. Step 6 is gated again on repetition 1, so the mid-run cost
exposure is bounded at one repetition rather than all five.

**Amended under §4h.1:** repetitions are allocated 2 / 12 / 5 by band, so
"repetitions 2-5" above is superseded. The graded band is committed in its
blocks of 12 and can be extended to 20 without amendment; the flat and saturated
bands are single decisions.

*Original order, retained for the record:* provision → 8×1 one-probe knee
smoke → 5×16 smoke → 8×3 knee probes → report → 640-cell main run.

**Current state: Amendments 7-11 implemented and verified; two paid attempts
stopped; no complete run yet.**

Local preflight passes end to end, and has been re-verified after Amendment 11:

- functional equivalence: 8 arms x 13 probes, zero failures, byte-identical;
- resume/fault/guard suite: **30/30 checks**, including 12 guard cases covering
  both p99 sources, the fidelity floor, and p99 `0.0` as a value;
- generator safety: 11/11; a rebuild is byte-identical to the committed apps;
- arm intent vs corpus classifier: 0 unrecorded divergences;
- `analyze.py` runs end to end on a 152-row synthetic dataset in the new
  `http_*` schema and correctly separates verdict classes (4/12 equivalent
  under the relative margin vs 12/12 under the old fixed margin);
- pin for Amendment 11: `5ba95a35...`.

**Two paid attempts have been made and both were stopped, deliberately:**

1. **Amendment 10, 47/568 cells, ~$0.40.** Stopped after the 47 completed cells
   showed that the primary metric could not resolve the workload's effects: all
   47 had `cell_p99` of 2 or 3 ms because k6's `Date.now()` quantises
   `lat_cell` to whole milliseconds. Also found: the fixed ±30 ms margin exceeded
   the entire observed p99 spread in the flat band. Evidence retained at
   `results/evidence/amend10-first-attempt/cells.csv`. Fixed by Amendment 11
   (§4k); the ladder, topology, pinning, resume and fault isolation were all
   correct and needed no change.
2. **Amendment 11.** Not yet started on a new box.

Cost control that actually bound both attempts: every code change, every test
and every analysis decision since was made and verified **locally, at zero
instance cost**, before any box was requested. No further box is requested until
the local suite is green, which it now is.

**The next action is a fresh provision plus a short verification pass, not the
full ladder.** Specifically: provision, sync, verify the pin byte-identical,
bootstrap, and run **3 proof cells at 200 req/s** (`s1_direct/sync`,
`s2_depends/sync`, `s4_container/sync`) to confirm the new `http_*` columns are
populated and that the sub-ms spread is in the range measured during Amendment
10. That is roughly 3 minutes of instance time. The 568-cell ladder is **not**
launched in the same step, so that a plumbing failure in the new columns is
caught on 3 cells rather than after 47.

No cell from the earlier knee-relative passes, or from either stopped attempt,
transfers to a future run.

---

### 4n. Amendment 14 — a fifth arm: `s4_dishka` (2026-10-01, local build;
measurement pending)

**What changes.** The arm set goes from four to five. `s4_dishka` is added
alongside `s4_container`, and the study ladder goes from 768 study cells to 960
(965 with drift references). The shared ladder, the bands, the rep allocation,
the connection pool, the pinning, the warmup/window/cooldown, the workload mix
and the analysis are all **unchanged**.

**Why.** The pre-registration has always described S4 as a *two-member family*,
named for the library, on the grounds that the two libraries differ in more than
implementation (`gen_apps.py`, the S4 comment block). Only one member was ever
built. Reporting S4 as a single arm therefore measured one library and labelled
it as a category of two, and a reader could not tell whether "external container"
has a characteristic cost or whether the observation was specific to
dependency-injector. The corpus makes this concrete rather than hypothetical:
of the 7 accepted repositories classified S4, **5 use dependency-injector and 2
use dishka** (`extractor/verdict.py` `EXTERNAL_DI_LIBS`, `external_di_libs()`),
so the family is genuinely mixed and the omission was visible in the sample.

**The two arms are not variants of one mechanism.** This is the reason the family
is split, and it is why merging them would be a measurement error rather than a
simplification:

| | `s4_container` | `s4_dishka` |
|---|---|---|
| library | dependency-injector 4.49.1 (C-extension backed) | dishka 1.10.1 (pure Python) |
| position vs FastAPI | **supplements** it | **replaces** it |
| how the handler gets the service | `request.app.state.container` attribute read | `FromDishka[UserService]` parameter, resolved by dishka |
| who builds the dependant | FastAPI | `DishkaRoute`/`DishkaSyncRoute`, via `inject()`/`inject_sync()`, which strip the `FromDishka` markers before FastAPI sees them |
| per-request work added | none (one dict lookup) | middleware enters a REQUEST-scoped container, then exits it |

Everything else is held identical by construction: same `UserService` class
shape, same `ROUTES_READ` route table, same `core_read` service layer, same
`conn_ctx()` connection leasing, same `POOL`, same response payloads, same
read-only DB. The database connection is deliberately *not* provided through
dishka. Routing it through a REQUEST-scoped provider would be the more idiomatic
dishka application, but it would make the two S4 members differ in connection
acquisition as well as in resolution, and then a difference in the result could
not be attributed to the resolution mechanism. The pre-registration's
"connection policy held constant across arms" (§4c) outranks idiom.

`UserService` is provided at `Scope.APP`, so it is constructed once per process —
directly comparable to the dependency-injector `providers.Singleton` it is being
measured against. A `Scope.REQUEST` service would rebuild it per request and
measure allocation rather than resolution.

**Two implementation facts, both found the hard way and both worth recording.**
`app.router.route_class` must be assigned **before any route is registered**:
`DishkaRoute.__init__` rewrites the endpoint at construction time, and a route
registered first leaves `Annotated[UserService, _FromComponent]` in the signature
for FastAPI to interpret, which raises `FastAPIError: Invalid args for response
field`. And `setup_dishka()` must be called from the lifespan, not at import
time, because it calls `add_middleware` and middleware cannot be added after the
app has started. The dishka imports therefore have to precede the `FastAPI(...)`
construction in the generated module, not follow it. Both are asserted by
`smoke.py`, which is pinned in the config hash.

**Design status, and what is NOT being claimed.** Built and locally verified:
`gen_apps.py` renders 10 apps, all compile; `smoke.py` passes 10 arms × 13
probes with byte-identical (status, body) across every arm; `conformance.py`
reports `s4_dishka` as `MATCH` against the corpus classifier (intent S4,
observed S4) with zero recorded divergence; `test_gen_apps.py` is green and a
clean rebuild is byte-identical; `test_resume.py` is green on a 960-cell plan.

**No measurement of the new arm has been taken.** It has never been on a box.
Nothing in the four-arm run is affected by this amendment, and no cell from it
transfers to the five-arm study.

**Two boxes, and why results do not cross.** The four-arm run is executing on one
box and is not touched. The five-arm study runs on a second. The boxes are
operationally independent — separate CPUs, separate memory, separate files — so
the second can be built and smoke-tested with no effect on the first. But
absolute latency is a property of the host, so **the two studies are separate
experiments and their numbers may not be pooled, differenced, or plotted on
shared axes.** Only within-study, within-host comparisons are valid. The useful
consequence is that the four-arm run becomes a second measurement of s1/s2/s3 on
a different host, which is a direct check on host-to-host variance — the
assumption that the earlier transitive-composition argument violated. The
five-arm study is self-contained and needs no such cross-check to stand alone.

**Files changed by this amendment** (all in the config hash):
`generator` (`gen_apps.py`), `pool+runner` (`runner.py`: the `ARM()` allowlist),
`orchestrator` (`run_matrix.py`: `PATTERNS`), `analysis` (`analyze.py`:
`PATTERNS`), `smoke` (`smoke.py`: arms derived from `gen_apps` rather than
re-listed), plus `config_hash.py` itself, which now records the dishka version.
`sync_to_box.sh` gains the pinned install. `test_gen_apps.py` is deliberately
**not** in the hash and is not an amendment trigger.

**Two consequential edits to files outside the hash, recorded here because they
change what a reader would compute.**

1. `provision.sh`, `sync_to_box.sh`, `destroy_instance.sh` and `status_box.sh`
   gained a `BOX=` selector for their local handoff files. Previously all four
   shared one hard-coded `/tmp/opencode/study_box_ip`, so provisioning a second
   box overwrote the first box's recorded IP and id — leaving the running box
   un-destroyable by script, and billing at ~$0.219/h. `status_box.sh` also read
   a hard-coded `TOTAL=768`, which would have reported the 960-cell run as
   permanently 80% complete with a 20%-short ETA. It now reads the study cell
   count from the `plan.json` the run writes itself.
2. `test_gen_apps.py` case 2 injected `s4_dishka` as its orphan-builder probe.
   That name is a real arm as of this amendment, so the injection stopped
   creating an orphan, the test silently stopped testing anything, and its
   cleanup `pop()` then deleted the real builder — which is why cases 3 and 4
   began failing. The probe now uses a name in neither list, and the app-count
   assertion is derived from `PATTERNS × MODELS` rather than hard-coded to 8.

**New verification tool: `test_arm_sets.py`.** The arm list is duplicated in five
places on purpose (`run_matrix`, `analyze`, `gen_apps`, `runner.ARM`'s allowlist,
and the `ARMS` list in `smoke.py`), so that each file can run standalone against
a bare `cells.csv`. The cost of that choice is that a partial arm addition is
silent: a pattern in `run_matrix` but not `analyze.PATTERNS` is measured and never
reported, and a pattern missing from `runner.ARM` kills a cell on the box after
hours have been paid for. Amendment 14 had to touch all five, and this test is
what makes the next addition non-partial. It also pins the cell arithmetic
(960 = 96 rate-rep pairs × 10 arms, with the four-arm subset still 768) and the
`analyze.completeness()` rep table against the orchestrator's, which was
previously only asserted in a comment.

**`plan.json` gains `design_cells` alongside `study_cells`.** A staged
`--only` run writes `study_cells` as its own subset size, so `status_box.sh`
reading that as the denominator would report the run 100% complete while most of
the design was unmeasured. `status_box.sh` now reads `design_cells`, which is the
unfiltered ladder.

### 4o. Amendment 14 defect found on the box: `setup_dishka` cannot run in the lifespan (2026-10-01)

The first launch of the five-arm run on the second box failed all `s4_dishka`
cells with `RuntimeError: server exited early (rc=3)`. The server log gives the
cause:

```
File "/root/study/apps/s4_dishka/sync/app.py", line 27, in lifespan
    setup_dishka(container, app)
  File ".../dishka/integrations/fastapi.py", line 189, in setup_dishka
    app.add_middleware(SyncContainerMiddleware)
  File ".../starlette/applications.py", line 106, in add_middleware
    raise RuntimeError("Cannot add middleware after an application has started")
```

**The defect is in Amendment 14's own design rationale.** §4n justified calling
`setup_dishka()` inside the lifespan on the grounds that "add_middleware after
the app has started is a hard error," and treated the lifespan as the correct
place to keep per-request machinery out of import time. That reasoning was
backwards. `add_middleware` is permitted only *before* startup, and the lifespan
runs *after* startup, so the lifespan is precisely the one place it can never be
called. The comment added at `gen_apps.py:220` stated the constraint and then
drew the opposite conclusion from it.

**Fix.** The container is built and wired at module level, in this order:
`route_class` first (DishkaRoute/DishkaSyncRoute must be in place before any
route object is constructed), then `container = make_(async_)container(
AppProvider())`, then `setup_dishka(container, app)`. The lifespan retains only
`_check_db()`, the sync thread limiter, and `container.close()` on shutdown.

The wiring cannot be emitted from `_preamble()`, because it references
`AppProvider`, which `s4_dishka` defines after the preamble returns. It is
emitted by the `s4_dishka` builder between the `AppProvider` class definition and
the first route decorator — the only ordering that satisfies both constraints
(`AppProvider` bound before use; `route_class` set before route registration).

**Why the local smoke gate did not catch this.** It should have, and the reason
it did not is a verification error of mine, not a gap in the gate. On the box I
checked `results/smoke_equivalence.json` for a `failures: []` verdict and found
its md5 identical to the local baseline — but that file is part of the tree that
`sync_to_box.sh` copies to the box, so the md5 match proved only that rsync had
transferred it. It was the same bytes locally, not a fresh box run. The check
that would have caught the defect is the one the gate actually exists to perform:
launch each app on the box and confirm it serves. Re-run and verified: all 10
arms, 13 probes each, byte-identical, `SMOKE PASSED`. **Lesson recorded: never
treat a synced artifact as evidence about the remote host.**

Note also that the failed attempt wrote 38 rows to `results/main/cells.csv`,
6 of them failed cells for `s4_dishka` at rate 200. Those rows were **not**
resumed from; the run was stopped, the code fixed, and the output directory
cleared so the relaunch measures the fixed code from cell 1.

**New config hash** (this correction, pre-launch):
`44ae5daf9d79cb147222521a672354f75f262e8bf5e5a4182d2652b64905eabf`.
It is recomputed on the box after `sync_to_box.sh`, and the two must agree before
any cell runs.

### 4p. Config hash history for the five-arm design

| Hash | Amendment | State |
|---|---|---|
| `b42e3d8f…` | 14 (local build) | superseded; the `s4_dishka` lifespan defect |
| `44ae5daf…` | 14 + §4o fix | pre-launch, this run |

The four-arm run is pinned at
`2a1f334135cdf9d608496243617c99642c1c42c4bc0a540d78155877a7c2c434` (Amendment 12).
and is unaffected:
`gen_apps.py`, `run_matrix.py` and `analyze.py` were changed here, so the five-arm
study's hash necessarily differs, and that difference is exactly why the two
studies cannot be merged into one dataset.

### 4q. Amendment 15 — Option A: the arms did not do equal work (2026-10-03)

**The five-arm run recorded in `results_5arm_20261002_1653/` is invalid as a
comparison of dependency-resolution strategies, and is superseded.** This section
states why, what changed, and what the new numbers are not allowed to claim.

#### The defect

`work_equiv.py` measures, per route and per arm, how much work actually happens
behind an identical response. It found that on all six authenticated routes:

| arms | pooled connections leased | SQL statements | response bytes |
|---|---:|---:|---|
| `s1_direct`, `s2_depends` | 1 | 22 / 12 routes | identical |
| `s3_middleware`, `s4_container`, `s4_dishka` | **2** | 22 / 12 routes | identical |

Every arm issued the same 22 SQL statements and returned byte-identical bodies.
Three of them simply leased the pooled connection twice — once for the
authorisation check, once for the service query — where the other two leased it
once and held it across both.

That difference is not cosmetic. Releasing and re-acquiring shortens each
connection's hold time, and §4 pins the pool at `POOL=8` on 8 cores, so the pool
rather than the CPU is the contended resource. The two-lease arms therefore
queued *less* for the same amount of database work, and measured **faster than
doing no DI at all**: `dependency-injector` came out at 0.94x sync and 0.88x
async, with `Depends` as the reference. The per-rate curve is diagnostic — exactly
1.00x at 200 and 300 req/s, then 0.83–0.92x from 400 upward — which is the
signature of a resource-contention effect, not of cheaper resolution.

The sub-1.0x container result was a measurement of our scaffolding. It is not
evidence about dependency resolution and must not appear as a finding.

#### The correction

Every arm now holds exactly one pooled connection per request, from before the
authorisation check until after the service query (`gen_apps.py`, `ARM_INTENT`).
For `s4_container` and `s4_dishka` this merges two handler-local blocks. For
`s3_middleware` the lease has to span the middleware → handler boundary, so the
middleware acquires it and passes it down on `request.state`. In the sync arm the
acquisition runs in a worker thread because `q.get()` blocks, and the release runs
directly on the event loop because `sync_conn.__exit__` is `q.put()` on an
unbounded queue and never blocks. That placement is what keeps this safe: unlike
`s2_depends`, whose generator teardown requires a threadpool token and deadlocked
7/7 at limiter 8 (§4f), a request parked on the wait for a connection can always
be relieved, so the cycle cannot close.

A second, independent defect was found by the same gate and fixed here.
`s2_depends` mapped the `user` auth level to bare `get_current_user`, which
performs no role check, while the other four arms enforced `ROLES["user"]` on
those two routes. Responses were identical regardless, because `ROLES["user"]`
covers every role present in the seed — the arms were doing different work
behind identical answers. `s2_depends` now resolves a `require_user` provider on
that level.

#### What the gate now enforces

`work_equiv.py` separates two kinds of number, and the distinction is the point.

*Work* counters must be identical across all ten arms, or the run is blocked:
`checkouts`, `returns`, `sql`, `rows` (real rows, not query count), `lookup_user`,
`require_role`, `service_calls`. *Mechanism* counters are expected to differ —
they are the independent variable — and are reported only: `hold_ms`,
`bearer_token`, `ctx_objects`, `current_user`. Resolution sites are additionally
censused statically per app. The harness also fails if leases and returns
disagree, which would mean a pooled connection was leaked.

Post-change, over the 12-route sweep, all ten arms: **12 checkouts, 12 returns,
22 SQL statements, 93 rows, 13 service calls**, 12/12 responses byte-identical.
`require_role` and `lookup_user` are now equal per route as well.

#### What this costs, stated plainly

Normalising the lease buys internal validity at the expense of ecological
validity. Real middleware and container code commonly opens separate scopes for
authentication and for business logic; the arms as now built are not the idiomatic
form. Both directions of that trade are reported in the threats section.

The mechanism is unchanged in kind: `s2_depends` still resolves 23 dependency
sites and 2 generator dependencies, `s4_container` still performs 12 provider
calls, `s4_dishka` still injects 6 parameters, `s3_middleware` still builds one
per-request context object. Only the number of connection leases was equalised.

#### Consequence for the existing numbers

`t9`, `t9b`, `t12`, `t13` and every latency figure derived from
`results_5arm_20261002_1653/` describe the **pre-correction** arms. They remain
accurate descriptions of that run and are retained as the record of what was
measured, but they are not comparable to the corrected arms and must not be
merged with the new run. `results_5arm_final.md`, the results section, and the
slides are stale until the re-run replaces them.

The four-arm run is pinned at
`2a1f334135cdf9d608496243617c99642c1c42c4bc0a540d78155877a7c2c434` (Amendment 12)
and is likewise unaffected in kind — it never contained `s3_middleware` or an S4
arm, so it had no two-lease arm to be confounded.

**New config hash** (this amendment, pre-launch):
`169cdafabbd2ec2ac3d2ae5d127367140e05a1c642647dda6981a7eaafaa8014`.

A second change is recorded here because it silently corrupted published
artifacts. `emit()` in `analysis/paper_tables.py` and `analysis/bench_stats.py`
joined CSV cells with a bare comma, so any cell containing a comma shifted every
column after it — every confidence interval, every thousands-separated count. 11
of the 15 published tables were unreadable by `csv.DictReader`; in
`t13_band_ratio_ci.csv` the `Verdict` column was displaced, so a reader parsed
`2.60]` where the verdict should be. A wrong value, not a missing one. Both
`emit()` functions now use `csv.writer`. The `.tex` and `.md` renders were never
affected, which is why it went unnoticed, and no published number changed.
