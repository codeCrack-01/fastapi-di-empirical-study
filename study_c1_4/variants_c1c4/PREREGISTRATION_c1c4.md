# Pre-registration: ReviewGate-R C1–C4 construct arms

**Date: 2026-10-12**

This document is written and committed BEFORE any measurement cell runs. Its
predictions, arm definitions, admission rule, and acceptance gates are fixed in
advance because the c1–c4 run is a construct experiment on the same generated
ReviewGate-R app as Tier-1, and its conclusions must not be formed by looking
at the data first.

## 1. Research question

The Tier-1 5-arm study compared *resolution mechanisms* (no-DI, framework DI,
middleware, external containers). This run compares *FastAPI DI spellings* —
the four constructs the corpus extractor counts as C1–C4 — while holding the
mechanism fixed: everything goes through FastAPI's own resolver.

Does the *spelling* of a dependency cost anything, given identical work per
request?

- C1 `Depends(provider)` only
- C2 `Security(scheme, ...)`
- C3 `Annotated[T, Depends(provider)]`
- C4 generator / `yield` dependency

## 2. Arms (as built on the generated ReviewGate-R app)

| arm        | construct required | construct forbidden                                | models |
|------------|--------------------|----------------------------------------------------|--------|
| zero_di    | none (C0)          | Depends, Security, Annotated, yield                | sync, async |
| c1_depends | Depends > 0        | Security, Annotated, yield                         | sync, async |
| c2_security| Security > 0       | Depends, Annotated, yield                          | sync, async |
| c3_annotated| Annotated > 0     | Security, yield                                    | sync, async |
| c4_yield   | yield > 0          | Security, Annotated                                | **async only** |

**Scope decision (2026-10-12): C4 is async-only.** The sync form of a
generator dependency deadlocks the sync threadpool under the shared admission
gate: the generator holds a pooled connection across the `yield`, returning it
requires the generator to resume in a worker thread, and once all threadpool
tokens are held by requests blocked in `sync_conn`'s unbounded `q.get()`, no
cleanup can ever be scheduled. Tier-1 measured this directly: 7/7 wedges for
`s2_depends/sync` at limiter=8 (gen_apps.py). The only fix is the `_slot`
semaphore — which is precisely an arm-specific admission fix, forbidden by this
scope. Rather than ship a sync C4 that either deadlocks or carries a
special-cased admission gate, the C4 arm runs async only. This is a deliberate
power trade: the `yield` teardown is exercised and measured on the event-loop
path, where it is safe, and the verboten sync adaptation is not run at all.

## 3. Construction — what each arm actually is

All nine apps render from the SAME route table (routes_read.ROUTES_READ: 12
read routes, auth levels public/user/admin) and the SAME service layer
(core_read.py: pool of POOL=8, one lease per request, identical SQL and payloads).
Only the DI spelling at the handler boundary differs.

- **zero_di** = Tier-1 `s1_direct` verbatim. Handlers open `conn_ctx()` directly;
  FastAPI resolves `Request` and query params but no DI construct.
- **c1_depends** = one plain (non-generator) `def`/`async def` provider per
  route. The provider leases the single connection, runs the auth checks and the
  service call inside it, and returns the payload; the handler is a thin
  `return Depends(provider)`. No yield anywhere, so the pool checkout happens
  inside a worker exactly as zero_di does it — no teardown problem.
- **c2_security** = same handler body as zero_di, plus a guard parameter
  `_creds: HTTPAuthorizationCredentials | None = Security(HTTPBearer(auto_error=False))`
  on each authenticated route. Within guard semantics: HTTPBearer is declared
  via `Security(...)`, but the authentication *decision* still comes from
  `current_user(conn, request)` / `require_role(user, ROLES[...])`, so responses
  and work are byte-identical to the other arms. No Depends, no Annotated, no yield.
- **c3_annotated** = identical to c1_depends except the handler parameter is
  spelled `data: Annotated[dict, Depends(provider)]` instead of
  `data: dict = Depends(provider)`.
- **c4_yield** = Tier-1 `s2_depends` async form verbatim: `get_db` is an async
  generator (`async with conn_ctx() as conn: yield conn`), plus
  `get_current_user` / `require_user/editor/admin` chained through `Depends`.
  The event-loop-driven teardown is safe in async; no `_slot` needed.

### 3.1 Admission gate (every SYNC arm gets the same, and only this one)

All sync arms carry exactly the Tier-1 preamble bound
`anyio.to_thread.current_default_thread_limiter().total_tokens = POOL` and
nothing else. No `_slot`, no per-arm semaphore, no concurrency parameter that
differs between arms. Symbolically: **admission = one shared gate = the
threadpool limiter at POOL**. (C4 has no sync arm, so it never needs a sync
gate.) No arm-specific fixes are permitted; if a sync arm misbehaves, that
misbehaviour IS the datum, not a reason to tune it.

### 3.2 Work parity (must hold, verified by gates in §6 before any cell)

Per request, every arm must: lease exactly one pooled connection; run exactly
the same SQL; materialise exactly the same rows; call `current_user` /
`lookup_user` / `require_role` / the service once on the same routes; return the
same status + body bytes. `hold_ms`, `bearer_token` parses, and `ctx_objects`
are mechanism counters that may differ and are REPORTED, not gated (same policy
as Tier-1 work_equiv.py).

## 4. Design

- **App**: ReviewGate-R, read-only `results/reviewgate_ro.db`, docs off, one
  uvicorn worker.
- **Ladder**: 700, 800, 900, 1000, 1100, 1200 req/s (shared for every arm).
- **Reps**: K = 5 uniformly at every rate.
- **Cells**: 6 rates x 5 reps x 9 arms = 270 study cells.
- **Order**: RANDOMISED. A fixed seed (recorded in plan.json) shuffles the
  (rate, rep, arm) cells so a systematic host drift cannot masquerade as an arm
  effect, or a host warm-up trend align with one arm's ladder position. Tier-1's
  arm-innermost blocking was deliberately NOT reused: the c1–c4 contrast cares
  about randomisation (scope instruction), and a random seed makes the order
  reproducible without making it arm-ordered.
- **Drift references**: `zero_di/sync @ 700`, 5 cells spliced evenly and
  bracketing the session (count and positions recorded in plan.json). The ref
  arm is the no-DI baseline on the SAME app this run measures, on the lowest
  rung of THIS ladder. They are diagnostic only and excluded from arm analysis.
- **Process model**: every cell is a fresh pinned uvicorn process driven by one
  k6 invocation (warmup 10s / window 30s / cooldown 12s), database hashed
  before and after. Host-drift steal jiffies recorded per cell.
- **Host**: Vultr `voc-c-8c-16gb-150s-amd` (4 physical x 2 SMT), Tier-1 pinning
  (server 0,2,4 / k6 6 / sampler 6 / siblings 1,3,5,7 offline), one run at a
  time, box destroyed after download.

### 4.1 Predictions (fixed before any cell)

1. **C1 = C2 = C3 within noise, both models.** Security-to-Depends and
   Annotated-to-Depends are spelling changes routed through the same solver; no
   mechanism-level cost difference is expected at any ladder rung. Any pairwise
   effect larger than the within-arm noise (t-test on the K=5 reps) is a result
   to explain, not to smooth over.
2. **C4 (async) shows no headroom loss vs c1/c2/c3 async.** The yield teardown
   runs on the event loop with the same pool; no threadpool token is consumed by
   cleanup, so no wedge and no saturation loss is expected at 700–1200. If it
   loses headroom anyway, the yield-based teardown itself is the cause and will
   be isolated from the pool by the drift refs.
3. **zero_di is the reference.** No claim that it must be fastest: the resolver
   work being compared is expected to be submicrosecond against service SQL
   work. zero_di vs c1 distinguishes "no resolution machinery at all" from "any
   spelling of the machinery", which is itself a Tier-1-sized contrast the run
   will also report.
4. **Sync arms at and above the knee** will show the Tier-1 saturation shape
   (fidelity falloff, queue-dominated percentiles) uniformly across arms — the
   admission gate is shared, so saturation is expected to separate by load, not
   by spelling.

## 5. Run-time estimate

Measured from Tier-1 cells.csv: 965 cells, mean/median per-cell wall time
52.5–53.2 s (mean 52.7 s), 0 failures. This run: 270 study + 5 drift = 275 cells
x ~52.7 s ≈ **4.0 h measured cell time** (~14,500 s). Budget ≈ 4.5 h including
boot, topology capture, DB check, and drift overhead. Reported to the user with
this document before any box is provisioned; go/no-go is the user's call.

## 6. Gates (all must pass locally before any cell; none skipped)

1. **Conformance**: construct counts from the corpus extractor
   (extractor/analyze_repo + classify) match §2's required/forbidden table per
   arm and model; both models of an arm, where present, classify consistently.
2. **Smoke (functional equivalence)**: surface = exactly the 12 read routes,
   no write methods, 405 on POST/DELETE/PATCH/PUT, 404 on removed write-only
   routes, and byte-identical (status, body) across all NINE apps on all probes
   incl. the 401 probe.
3. **Work equivalence**: checkouts == returns everywhere (no pool leak), and
   checkouts/sql/rows/lookup_user/require_role/service_calls identical across
   arms per route. Mechanism counters (hold_ms, bearer_token, current_user,
   ctx_objects) reported, not gated.
4. **One-lease invariant**: exactly one pooled checkout per request on every
   arm, on every route — checked by the work-equivalence gate.

## 7. Changes after this date

Any amendment to §2–§4 (arms, construct table, ladder, K, order, admission
gate) or to §4.1's predictions is recorded as a dated amendment at the foot of
this file BEFORE the affected cells run. Un-dated edits are refused.

---

*No amendments yet.*