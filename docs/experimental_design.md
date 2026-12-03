# ReviewGate-R: experimental design and its flaws

Single reference for the runtime-cost experiment (RQ3). Written 2026-10-03.
Everything here is either verified against the code in `analysis/syncasync/` or
explicitly marked as not run yet.

**One-line summary:** one identical read-only FastAPI application implemented five
ways, measured under a load ladder, with an equivalence gate that proves the
implementations do identical work. The gate did not exist for the first run, that
run's result was invalid, and it has been withdrawn.

---

## 1. The question

RQ1 and RQ2 (what FastAPI projects do with dependency injection) are complete and
stand on the 2,179-repository corpus. RQ3 asks the performance question: **does
the resolution mechanism cost anything per request?**

The naive framing is "FastAPI's `Depends` vs a hand-rolled resolver vs a
container." That framing was wrong in a way that took a full experimental run to
discover, and most of this document is about why.

## 2. Four strategies, five arms

The corpus yields four dependency-resolution strategies (`S1`–`S4`). The
experiment instantiates **five** arms, because S4 is realised with two different
libraries and we did not want to pick a winner for the ecosystem:

| Arm | Strategy | Mechanism | Why it is in the design |
|---|---|---|---|
| `s1_direct` | S1 | Handler opens `conn_ctx()` itself. No DI mechanism at all. | **Reference.** It is the honest answer to "what does resolution cost": the difference between this and any other arm *is* the cost. 34.8% of the corpus is this shape, so it is the common case, not a strawman. |
| `s2_depends` | S2 | `Depends` providers, one `yield` dependency for teardown, nested sub-dependency chain. | **FastAPI's own mechanism**, and 57.1% of the corpus. Any FastAPI-vs-alternatives claim is a claim about this arm. |
| `s3_middleware` | S3 | `@app.middleware("http")` builds a per-request context object onto `request.state`; handler reads it back. | 7.7% of the corpus (168, audited; plausible range 168–176). The idiomatic "just use ambient request state" pattern, and the closest competitor to S1 on cost. |
| `s4_container` | S4 | `dependency_injector` `DeclarativeContainer` with `providers.Singleton`, reached from `app.state`. | 5 of the 7 corpus S4 repos. |
| `s4_dishka` | S4 | `dishka` `Provider` at `Scope.APP`, injected via a `FromDishka` handler parameter resolved by a REQUEST-scoped container. | 2 of the 7. Different library *and* different resolution style (parameter injection vs. explicit provider call). |

Each arm is generated twice, `sync` and `async`, from one source of truth
(`routes_read.py`), so no arm can drift from another on routes, auth level, or
response model. **10 apps total.**

A generated app is not hand-written scaffolding. `gen_apps.py` emits all ten from
the shared route table and shared service layer, and a test asserts byte-identical
regeneration.

## 3. The application

**ReviewGate-R**, a read-only review service: 12 GET endpoints, one shared
in-memory service layer, one shared read-only SQLite file.

| # | Path | Auth |
|---|---|---|
| 1 | `/health` | public |
| 2 | `/reviews` | public |
| 3 | `/reviews/search` | public |
| 4 | `/reviews/stats` | public |
| 5 | `/reviews/export` | admin |
| 6 | `/users/me` | user |
| 7 | `/users/admins` | user |
| 8 | `/admin/dashboard` | admin |
| 9 | `/admin/config` | admin |
| 10 | `/reviews/{rid}` | public |
| 11 | `/reviews/{rid}/comments` | public |
| 12 | `/users/{uid}/audit` | admin |

6 public, 6 authenticated (2 `user`, 4 `admin`).
The 9 write endpoints of the original app are absent by design — this measures
read cost, so writes would only add noise.

Auth is a real role check (`ROLES` in `core_read.py`), not a stub, because
authentication is the dominant real use of DI in the corpus.

## 4. What is held constant

Changing exactly one thing per arm is the whole point, so everything else is
pinned:

- **The database.** One 36,864-byte SQLite file, seeded from a vendored literal
  (`_seed_source.py`) so the box is self-contained and the file is byte-identical
  wherever it is built. Tables: `users` 9 rows, `reviews` 40, `comments` 60,
  `config` 3, `audit` 0.
- **It cannot be written.** Three independent guarantees: file mode `0444`,
  SQLite `mode=ro` URI on every connection, and a sha256 recorded before and
  after *every measured cell* and checked by the runner. `build_db.py --verify`
  attempts INSERT/UPDATE/DELETE and fails loudly if any succeeds.
- **The service layer.** Identical SQL in every arm. 22 statements over the
  12-route sweep, returning 93 rows, 13 service calls.
- **The response.** Byte-identical across all ten apps, asserted on every run.
- **Pinning.** Server on cores 0,2,4; load generator and sampler on core 6.
- **Fidelity floor.** A cell below `0.95` offered-rate fidelity is marked failed
  and never silently averaged in.

## 5. Load design

Rates `200, 300, … 1200` req/s (11 rungs). Reps are allocated per band because
the bands are not equally informative:

| Band | Rates | Reps | Why |
|---|---|---|---|
| Flat | 200–500 | 6 | Every archived knee is ≥690, so all arms are expected to behave identically here. Retained to make "identical below saturation" an *observation*. Few reps needed to show it. |
| Graded | 600–900 | 12 | Where saturation starts separating the patterns. **The primary comparison lives here.** |
| Saturated | 1000–1200 | 8 | Arms are expected to collapse and percentiles become queue-dominated. Answers collapsed-vs-intact, not ordering. |

The graded band was pinned at 12 reps by a power calculation (power 0.958 at
1.5 sd), not preference. `n=6` and `n=8` are the smallest counts in their bands
that admit a valid sign test; the flat band at the original `n=2` could not run
one at all (attainable size 0.50). Lowering the graded count below 12 requires a
dated amendment.

Interleaved: arms are measured in rotation, not one-then-another, so host drift
cannot masquerade as an arm effect. Five drift-reference cells
(`s1_direct/sync` at 200 req/s, comfortably linear for every arm) bracket the run
and are re-measured to attribute any shift to the host rather than the app.

960 study cells for five arms × two models × 11 rates × band reps, plus 5 drift
references.

## 6. The equivalence gate

This is the part that matters most, and it is what the first run lacked.

Before any measurement, `work_equiv.py` drives all ten apps through the 12-route
sweep with instrumentation patched into the pool, SQL, auth, and service
functions *before* app import. It separates two kinds of number:

**Work counters — must be identical across all ten arms, or the run is blocked:**
`checkouts`, `returns`, `sql`, `rows` (real rows fetched, not query count),
`lookup_user`, `require_role`, `service_calls`. Plus response byte-identity.

**Mechanism counters — expected to differ, reported only, never gated:**
`hold_ms`, `bearer_token`, `ctx_objects`, `current_user`. Plus a static census of
resolution sites per app.

That distinction is the design: mechanism counters *are* the independent variable,
so a gate that required them to match would be nonsense. The gate asks only
whether the arms did the same work.

Current state: **green**. All ten arms, 12 routes — 12 checkouts, 12 returns, 22
SQL statements, 93 rows, 13 service calls, 12/12 byte-identical responses.

It also fails if leases and returns disagree, which would mean a leaked pooled
connection, and it self-tests for nonzero counters so a broken instrumentation
patch cannot pass silently.

Two more gates guard the pipeline: `smoke.py` (13 probes per arm, identical
responses, read-only surface) and `conformance.py` (each arm's intent matched
against the corpus classifier).

## 7. Flaws

### 7.1 The one that invalidated the first run

**Three of five arms leased the pooled database connection twice per request;
two leased it once.** Identical SQL, byte-identical responses. Only the lease
count differed.

| arms | leases per request |
|---|---|
| `s1_direct`, `s2_depends` | 1 |
| `s3_middleware`, `s4_container`, `s4_dishka` | 2 (one for auth, one for the service query) |

This inverted the result. With `POOL=8` on 8 cores, the pool is the contended
resource. Holding a connection for less time queues less work, so the arms that
released *earlier* measured **faster than doing no DI at all**:

- `dependency-injector` came out at **0.94× sync, 0.88× async**
- per-rate curve: exactly 1.00× at 200 and 300 req/s, then 0.83–0.92× above 400

That curve is the signature of a contention effect, not of cheaper resolution. The
sub-1.0× container result was a measurement of our scaffolding, not evidence about
dependency resolution.

**Fix (Option A):** every arm now holds exactly one lease from before the auth
check until after the service query. For the S4 arms that merges two handler-local
blocks. For `s3_middleware` the lease must span the middleware→handler boundary,
so the middleware acquires it and passes it on `request.state`. In the sync arm
acquisition runs in a worker thread because `q.get()` blocks; release runs directly
on the event loop because `sync_conn.__exit__` is `q.put()` on an unbounded queue
and never blocks. That placement is what makes it safe — unlike `s2_depends`,
whose generator teardown needs a threadpool token and deadlocked 7/7 at limiter 8,
a request parked waiting for a connection can always be relieved, so the cycle
cannot close.

**Withdrawn.** Every latency figure from `results_5arm_20261002_1653/` describes
the pre-correction arms. They are retained as the record of what was measured and
are marked superseded in `results_5arm_final.md`, the abstract, the intro, the
threats section, and the deck. They must not be merged with the re-run.

### 7.2 A second inequivalence the same gate found

`s2_depends` mapped the `user` auth level to bare `get_current_user`, which
performs **no role check**, while the other four arms enforced `ROLES["user"]` on
those two routes. Responses were identical either way because `ROLES["user"]`
covers every role in the seed — different work behind identical answers. Fixed by
adding a `require_user` provider.

Worth stating plainly: no probe could ever have caught this. It was found by
counting `require_role` calls, not by comparing responses.

### 7.3 Normalisation is itself a threat

Equalising the lease buys internal validity at the cost of ecological validity.
Real middleware and container code commonly opens separate scopes for auth and
business logic. A request-scoped connection spanning both is plausible but not
idiomatic. The corrected arms are therefore not the scaffolding a typical project
would write, and no corrected result should be read as the cost of a strategy as
deployed. Both directions are reported.

### 7.4 Pool-bound, not CPU-bound

A 36 KB page-cached SQLite file means the contended resource is the connection
pool, not CPU or disk. Conclusions about CPU-bound regimes do not follow. This is
the root cause of §7.1 and the strongest argument for a `POOL` sensitivity sweep.

### 7.5 Sync `Depends` mixes two things

`s2_depends/sync` admits requests through a semaphore sized to the pool, so its
cost conflates admission behaviour with resolution cost. Only the planned C1-only
and C4-safe attribution arms can separate them.

### 7.6 Version-specific interaction

Thread-pool sizing interacts with generator teardown in a way that deadlocked at
a specific limiter setting in an earlier configuration. Any re-run pins the
thread limiter explicitly.

### 7.7 Single host, within-run intervals

Bootstrap CIs are computed within one run on one machine, so they quantify
measurement noise, not between-host variance. The original host is unreachable, so
the re-run needs a fresh one, and CPU identity must be recorded.

### 7.8 Dependencies recorded, not pinned

`config_hash.py` hashes every study file and records installed versions, but
benchmark packages are absent from `uv.lock`. Observed: `fastapi 0.141.1`,
`anyio 4.15.1`, `starlette 1.6.0`, `uvicorn 0.52.4`, `aiosqlite 0.22.1`,
`dependency-injector 4.49.1`, `dishka 1.10.1`. A re-run may resolve different
versions. (Also: `.venv` lacks `numpy`, so `bench_stats.py` currently runs under
system `python3` — an environment inconsistency to fix before the run.)

### 7.9 A methodological defect in the extractor

`visitor.py` never populates `Security(scopes=...)`, so a measured count of zero
for scoped `Security()` sites would be an artifact of our own extractor, not
evidence of absence. We report **no** prevalence estimate for it and treat the
question as open. This claim was previously asserted in the abstract, the intro,
the results, and twice in the deck; all have been corrected.

### 7.10 Rare strata

S4 is 7 repositories (5 `dependency-injector`, 2 `dishka`). Splitting further
leaves single-repository cells, so S4 is reported as a stratum and never as
per-library performance claims. S3 remains 168 with an audited ceiling of 176.

### 7.11 Not yet run

The corrected arms have passed every local gate but have **never been measured**.
No corrected latency number exists. RQ3 is currently an open question, and the
pending items are the `POOL` sweep, the attribution arms, and a fresh host.

## 8. What would have to be true for a result to be trustworthy

1. `work_equiv.py` gate green — all work counters identical across all ten arms.
2. `smoke.py` green — responses identical, read-only surface intact.
3. `conformance.py` green — no unrecorded divergences.
4. Offered-rate fidelity ≥ 0.95 in every retained cell.
5. DB sha256 unchanged across every cell; zero writes.
6. Drift references flat against the bracket.
7. Primary claim drawn from the graded band (600–900), not the saturated band.
8. Effect size reported with its interval, not a point estimate alone.
9. `config_hash.json` recorded and matching local before the first cell.

Steps 1–3 are currently green. Steps 4–9 apply to a run that has not happened.

### What the gate records per arm

`work_equiv.py` writes one JSON per arm-model to
`analysis/syncasync/results/work_equiv/`, keyed by probe path. A single entry:

```json
"/admin/config": {
  "bearer_token": 1, "checkouts": 1, "returns": 1,
  "sql": 2, "rows": 4, "service_calls": 1,
  "lookup_user": 1, "require_role": 1, "current_user": 1,
  "ctx_objects": 0, "hold_ms": 0.123,
  "status": 200, "body": "{\"audit_enabled\": \"true\", ...}"
}
```

Body hashes are compared across arms for identity; the gated subset is
`checkouts`, `returns`, `sql`, `rows`, `lookup_user`, `require_role`,
`service_calls`. Note `current_user` = 1 but `ctx_objects` = 0 for this arm,
and the reverse in `s3_middleware` — that is the mechanism difference the
experiment is measuring, and it is deliberately not gated.

## 9. Where things live

| Path | Contents |
|---|---|
| `analysis/syncasync/gen_apps.py` | Generates all 10 apps from one route table; `ARM_INTENT`, `KNOWN_DIVERGENCE`, `DEP_FOR` |
| `analysis/syncasync/routes_read.py` | The 12-route table, single source of truth |
| `analysis/syncasync/core_read.py` | Service layer, `POOL=8`, roles, instrumentation targets |
| `analysis/syncasync/build_db.py` | Builds and read-only-verifies the 36 KB database |
| `analysis/syncasync/work_equiv.py` | **The equivalence gate** |
| `analysis/syncasync/conformance.py` | Arm intent vs. corpus classifier |
| `analysis/syncasync/smoke.py` | Functional gate |
| `analysis/syncasync/run_matrix.py` | Load ladder, bands, reps, cell arithmetic |
| `analysis/syncasync/runner.py` | Cell execution, pinning, fidelity and drift checks |
| `analysis/syncasync/config_hash.py` | Study-file hash and version record |
| `analysis/syncasync/results_5arm_20261002_1653/` | **Withdrawn** pre-correction run |
| `analysis/syncasync/results_5arm_final.md` | Old report, banner-marked superseded |
| `docs/prereg_execution_model.md` §4q | Amendment 15: the full Option A record |

Current config hash: `169cdafabbd2ec2ac3d2ae5d127367140e05a1c642647dda6981a7eaafaa8014`.