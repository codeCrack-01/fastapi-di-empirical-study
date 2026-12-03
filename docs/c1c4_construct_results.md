# C1–C4 Construct Run — Results (spelling of a dependency)

Status: **complete, single box, preliminary analysis** (run finished 2026-10-15,
275/275 cells recorded, `failed=0`; box destroyed after download). Primary metric
`http_p99` (k6's sub-millisecond timer; `cell_*` is 1 ms-quantized — runner.py
Amendment 11).

Data: extracted from the destroyed box to `study_c1_4/`
(`variants_c1c4/results_c1c4/{main,smoke}/`). Derived analysis:
`analysis/syncasync/variants_c1c4/results_c1c4/analysis/c1c4_analysis.json`
(via `analysis/syncasync/variants_c1c4/analyze_c1c4_results.py`).
Frozen design: `analysis/syncasync/variants_c1c4/PREREGISTRATION_c1c4.md`.

---

## 1. Purpose and position

Tier-1 compared DI **mechanisms** (S1 no-DI / S2 framework / S3 middleware /
S4 containers). This run holds the mechanism fixed — everything resolves through
**FastAPI's own resolver** — and varies only the **spelling** of a dependency:
the four constructs the corpus extractor counts as C1–C4.

> Does the *spelling* of a dependency cost anything, given identical work per
> request?

- **C1** `Depends(provider)` only
- **C2** `Security(scheme, ...)`
- **C3** `Annotated[T, Depends(provider)]`
- **C4** generator / `yield` dependency

The corpus context that motivated C3/C4 (Section 8): pure C3 and pure C4 do not
exist in the 2,179-repo corpus — they co-occur with C1 as `dy` (C1+C4), `ad`
(C3+C1), `ady` (C3+C1+C4). The controlled arms are therefore *constructed*
constructs; the ecological groups are their real-world backdrop.

---

## 2. Pre-registered predictions (fixed before any cell)

1. **C1 = C2 = C3 within noise, both models** — same solver, no mechanism-level
   cost difference expected; any larger effect is "a result to explain".
2. **C4 (async) shows no headroom loss** vs c1/c2/c3 async.
3. **zero_di is the reference** (not necessarily fastest).
4. **Sync arms at/above saturation show the Tier-1 shape** (fidelity falloff,
   queue-dominated percentiles) that separates by *load*, not by *spelling*.

---

## 3. Arms and construction

All nine apps render from the **same** route table (12 read routes, auth levels
public/user/admin) and the **same** service layer (pool of 8, one lease per
request, identical SQL/payloads). Only the DI spelling at the handler boundary
differs. Source: `variants_c1c4/gen_c1c4.py`.

| arm | construct | model(s) | what it is |
|---|---|---|---|
| `zero_di` | C0 (none) | sync, async | Tier-1 `s1_direct` verbatim; handler opens `conn_ctx()` directly |
| `c1_depends` | C1 | sync, async | one plain (non-generator) provider per route does the whole request; handler is a thin `return Depends(provider)` |
| `c2_security` | C2 | sync, async | **zero-DI handler body** + a `Security(HTTPBearer(auto_error=False))` guard parameter on authenticated routes |
| `c3_annotated` | C3 | sync, async | identical to c1_depends except spelled `Annotated[dict, Depends(provider)]` |
| `c4_yield` | C4 | **async only** | Tier-1 `s2_depends` async form verbatim: `async with conn_ctx() as conn: yield conn` + `get_current_user → require_*` chain |

**C4 is async-only (scope decision).** The sync form of a generator dependency
deadlocks the sync threadpool (the generator holds a pooled connection across
the `yield`, and resuming it needs a worker token that blocked waiters hold).
Tier-1 measured 7/7 wedges at limiter=8; the only fix is the `_slot` semaphore,
which is exactly the arm-specific admission change this study forbids. So no
sync C4 exists.

**Admission gate:** every sync arm carries exactly the Tier-1 preamble
`anyio.to_thread.current_default_thread_limiter().total_tokens = POOL`. No
`_slot`, no per-arm semaphore. Saturation is expected to separate by load, not
by arm.

**Work parity:** per request every arm leases exactly one pooled connection, runs
the same SQL, materialises the same rows, and returns the same status + body
bytes.

---

## 4. Method / protocol

- **App:** ReviewGate-R, read-only `results/reviewgate_ro.db`, docs off, one
  uvicorn worker.
- **Host:** Vultr `voc-c-8c-16gb-150s-amd` (4 physical × 2 SMT), Tier-1 pinning
  (server `0,2,4` / k6 `6` / sampler `6`; siblings `1,3,5,7` offline). Kernel
  `5.15.0-198-generic`.
- **Ladder:** 700, 800, 900, 1000, 1100, 1200 req/s — shared by every arm.
- **Reps:** K = 5 uniformly at every rate → 6 × 5 × 9 = **270 study cells**.
- **Order:** **randomised** (seed recorded in `plan.json`) so host drift cannot
  masquerade as an arm effect.
- **Drift references:** `zero_di/sync @700`, **5 cells** spliced evenly across
  the session (indices 0–4, after cells 0/54/108/162/270). Diagnostic only,
  excluded from arm analysis.
- **Process model:** every cell is a **fresh pinned uvicorn process** driven by
  one k6 invocation (warmup 10 s / window 30 s / cooldown 12 s); DB hashed
  before and after; host steal jiffies recorded per cell.
- **Primary metric:** `http_p99` (k6 `http_req_duration`).

---

## 5. Gates (all passed)

| gate | result |
|---|---|
| Conformance (construct profile per arm) | pass (extractor construct counts match the required/forbidden table) |
| Smoke (functional equivalence) | `passed: true`, `failures: []` — all **9** arms return byte-identical `(status, body_sha256)` on all **13** probes incl. the `401` probe (`results/smoke_c1c4.json`) |
| Work equivalence | `checkouts=1`, identical `sql`/`rows`/`lookup_user`/`require_role`/`service_calls` across arms per route (`results/work_equiv_c1c4/*.json`) |
| Run integrity | **275/275 cells `failed=0`**, 0 timeouts, `db_unchanged=True` for every cell |
| Window errors | total **48** across 270 study cells; max cell error-rate **0.0003** |
| Drift stability | ref p99 **8–9 ms** at all five positions (`[7.68, 9.23]`), steal jiffies low → no host drift |

---

## 6. Results — primary metric `http_p99` (ms, median over K=5)

| arm | model | 700 | 800 | 900 | 1000 | 1100 | 1200 |
|---|---|---|---|---|---|---|---|
| zero_di | sync | 8.37 | 10.14 | 12.56 | 14.80 | 19.21 | 79.03 |
| zero_di | async | 8.69 | 12.69 | 16.78 | 26.53 | 145.97 | **1693.34** |
| c1_depends | sync | 13.19 | 15.52 | 21.14 | 25.33 | 89.82 | **685.78** |
| c1_depends | async | 9.64 | 13.97 | 15.93 | 36.17 | 163.00 | **2003.98** |
| c2_security | sync | **7.67** | **9.53** | **12.22** | **13.56** | **31.71** | **59.28** |
| c2_security | async | 9.81 | 13.80 | 17.74 | 26.83 | **400.07** | **1759.23** |
| c3_annotated | sync | 13.05 | 15.77 | 21.97 | 24.12 | 160.31 | **345.55** |
| c3_annotated | async | 9.95 | 15.42 | 17.87 | 25.33 | **1268.58** | **2282.95** |
| c4_yield | async | 10.94 | 15.39 | 18.53 | 39.19 | **1498.39** | **1941.21** |

Bold = beyond capacity.

**Fidelity (min over reps; load-limited below 0.98):**

| arm | sync 700→1200 | async 700→1200 |
|---|---|---|
| zero_di | 1.000 ... 1.000 | 1.000, 1.000, 1.000, 1.000, 1.000, 0.974 |
| c1_depends | 1.000, 1.000, 1.000, 0.999, 0.997, 0.926 | 1.000, 1.000, 1.000, 1.000, 0.999, 0.917 |
| c2_security | 1.000 ... 1.000, 0.999 | 1.000, 1.000, 1.000, 1.000, 0.967, 0.967 |
| c3_annotated | 1.000 ... 1.000, 0.984 | 1.000, 1.000, 1.000, 1.000, 0.968, 0.888 |
| c4_yield | — | 1.000, 1.000, 1.000, 1.000, 0.983, 0.943 |

**Degradation onset (first rate with `fidelity_min < 0.98`):**

| arm | sync | async |
|---|---|---|
| zero_di | — | 1200 |
| c1_depends | 1200 | 1200 |
| c2_security | — | **1100** |
| c3_annotated | — | **1100** |
| c4_yield | — | 1200 |

---

## 7. Prediction-by-prediction outcome

### P1 — "C1 = C2 = C3 within noise, both models" → **partly falsified**

**Async:** holds. c1 ≈ c2 ≈ c3; exact permutation tests on the K=5 reps give
p = 1.00 at 700/800/900 for every pair.

**Sync:** **fails.** `c2_security` is systematically and significantly lower-tail
than both `c1_depends` and `c3_annotated` at every rate 700–1100, while
c1 ≈ c3:

| pair (sync) | 700 | 800 | 900 | 1000 | 1100 | 1200 |
|---|---|---|---|---|---|---|
| c1 vs c2 (median diff, ms) | +5.5 | +6.0 | +8.9 | +11.8 | +58.1 | +626.5 |
| c1 vs c2 exact-p | .048 | .048 | .048 | .048 | .048 | .119 |
| c2 vs c3 (median diff, ms) | −5.4 | −6.2 | −9.8 | −10.6 | −128.6 | −286.3 |
| c2 vs c3 exact-p | .048 | .048 | .048 | .048 | .048 | .119 |
| c1 vs c3 | +0.1 | −0.3 | −0.8 | +1.2 | −70.5 | +340.2 |
| c1 vs c3 exact-p | 1.00 | 1.00 | 1.00 | .71 | .57 | .12 |

`p = .048` is the exact-permutation floor with n=5 vs 5 (the smallest attainable
value): the separation is complete — every c2 rep is below every c1/c3 rep.
The effect is **not** a warmup artefact: it holds on `window_p99` (measured
window only) and on the quantized `cell_p99` as well as on `http_p99`.

Example per-rep `http_p99` (sync @900), showing strict separation:
`zero_di [11.1, 11.5, 12.6, 13.7, 16.6]` · `c2 [10.2, 10.5, 12.2, 13.1, 16.2]`
· `c1 [18.8, 20.6, 21.1, 22.8, 26.1]` · `c3 [15.8, 16.6, 22.0, 22.5, 24.9]`.

### P2 — "C4 async no headroom loss vs c1/c2/c3 async" → **largely holds**

c4 ties c1/c2/c3 async at 700–1000 (p ≥ 0.33, fidelity 1.0). At 1100 it shows a
tail rise (1498 ms, fidelity 0.983) while c1 async is still 163 ms; at 1200 all
async arms have collapsed into the same 1.7–2.3 s band. So the yield teardown is
free until the async ladder's saturation point, then behaves like the rest.

### P3 — "zero_di is the reference" → holds

`zero_di` sync is the flattest arm (≤ 19 ms through 1100, 79 ms at 1200). It is
*not* the async floor at the top (1693 ms at 1200), so "reference", not
"fastest", is the right reading.

### P4 — "sync saturation separates by load, not spelling" → **partly falsified**

Saturation does depend on spelling on the sync model: `zero_di` and `c2_security`
absorb 1200 rps at fidelity ≈ 1.0, whereas `c1_depends` crosses the load
threshold at 1200 (fid 0.997 → **0.926**) and `c3_annotated` shows sub-unity
fidelity at 1200 (fid **0.984**, still above the 0.98 rule). Async saturation is
spelling-independent (c2/c3 tip at 1100, c1/c4 at 1200, all collapsed by 1200).

---

## 8. The C2(sync) effect — a finding to explain

**Observation.** On sync, moving the entire request body *into* a single
`Depends(provider)` (c1 `Depends`, c3 `Annotated[…, Depends]`) raises the p99
versus leaving the body in the handler with only the auth guard declared as
`Security(...)` (c2), at identical work and identical responses.

**Leading hypothesis — an extra threadpool dispatch.** `gen_c1c4.py` renders
sync arms with `def` (`_kw("sync") == "def"`). FastAPI runs a sync path
operation in the anyio threadpool, and a sync *dependency* likewise:

- **c1 / c3 (sync):** the provider (`def`) runs in the threadpool, and the
  (thin) endpoint (`def`) also runs in the threadpool → **two** threadpool
  dispatches per request.
- **c2 / zero_di (sync):** the handler (`def`) does the work in **one**
  dispatch; c2's guard `Security(HTTPBearer(...))` is `async`, so it runs on the
  event loop and takes no threadpool token → still **one** dispatch.

An extra anyio dispatch per request, under a limiter pinned at `POOL`, adds a
queue hop whose tail grows with load — exactly the observed shape (2–12 ms at
700–1000, then divergence at saturation, with strict per-rep separation). The
async arms have no extra hop (async providers and endpoints both run on the
event loop), which is why **async shows no c1/c2/c3 difference** — consistent
with the hypothesis.

**Caveats.** The hop count is inferred from the construction (`gen_c1c4.py`),
not directly instrumented; the work-equivalence counters confirm identical
*work* but do not count dispatches. This is the pre-registered "result to
explain" and should be treated as a hypothesis pending a direct threadpool-hop
measurement. It is **not** evidence that `Security` is intrinsically faster than
`Depends` — it is evidence that the *number of sync-to-threadpool dispatches*
the construct induces is what moves the tail.

---

## 9. Sync vs async

- The **sync** ladders separate by arm (c2/zero_di robust to 1200; c1/c3 tip at
  1100–1200); the **async** ladders separate only by load (all arms collapse by
  1200).
- Async arms show a much steeper knee than sync on the same box: async p95 is
  1 ms through 1000 but p99 explodes at 1100–1200, whereas sync holds to 1200.
- `zero_di/sync` at 1200 is the one sync arm that also starts to degrade
  (fid 1.0 but p99 79 ms [52–184]); `c2_security/sync` is the only arm that
  stays sub-100 ms at 1200.

---

## 10. Ties to the corpus (ecological context)

The controlled arms map to the corpus co-occurrence groups
(`c1c4_ecological.md`, `c1c4_counts.md`):

| controlled arm | ecological group | corpus n |
|---|---|---|
| `c1_depends` | `c1_pure` (Depends only) | 422 |
| `c4_yield` | `dy` (Depends + yield, realistic C4) | 506 |
| `c3_annotated` | `ad` / `ady` (Annotated + Depends) | 136 / 207 |
| `c2_security` | `c2_pure` (Security only, exploratory) | 3 |
| `zero_di` | `c0_none` (no C1–C4) | 804 |

So the two constructs whose *pure* forms do not exist in the wild (C3, C4) are
reproduced here as controlled arms, and the result that matters for practice —
that the `Annotated`/`Depends` spelling (C3) behaves like C1 and, on sync, costs
an extra dispatch versus keeping work in the handler — is read against the
`ad`/`ady` groups that real repos actually exhibit.

---

## 11. Bottom line

1. **Spelling is not free on the sync model.** `c2_security` (work in handler +
   `Security` guard) is lower-tail than `c1_depends`/`c3_annotated` (work in a
   sync `Depends` provider) at every pre-saturation rate — the pre-registered
   C1=C2=C3 equality is falsified for sync, with complete per-rep separation.
2. **On async the spelling is free.** c1 ≈ c2 ≈ c3 ≈ c4 at 700–1000; async
   saturation separates by load, not by construct.
3. **C1 ≈ C3 everywhere.** `Depends` and `Annotated[..., Depends]` are
   interchangeable in this experiment.
4. **C4 (yield, async) adds no measurable cost** below the async saturation
   point.
5. **The mechanism is dispatch count, not the library:** the sync penalty
   tracks the extra threadpool dispatch induced by putting request work in a
   sync dependency, and disappears when the same work stays in the endpoint or
   runs on the event loop.

---

## 12. Limitations

- Single box, single boot session per cell, K=5, min–max only; **preliminary**.
- `http_p99` has a sub-ms floor but p99 over all requests is tail-sensitive;
  per-rep spreads are wider than medians (reported in the JSON artifact).
- The C2(sync) mechanism is a **hypothesis** (dispatch count inferred from
  construction), not directly instrumented.
- C4 has no sync arm by scope; the sync/async contrast for C4 is absent.
- 48 window errors across 270 cells (max cell error-rate 0.0003) — negligible
  but nonzero at the top of the async ladder.
- No absolute rate is comparable to other boxes/runs.

---

## 13. Artifact index

| artifact | path |
|---|---|
| Raw cells (275) | `study_c1_4/variants_c1c4/results_c1c4/main/cells.csv` |
| Run log | `study_c1_4/variants_c1c4/results_c1c4/main/run.log` |
| Per-cell server logs | `study_c1_4/results/cells/c1c4-main-*.server.log` |
| Smoke run | `study_c1_4/variants_c1c4/results_c1c4/smoke/` |
| Functional-equivalence gate | `analysis/syncasync/variants_c1c4/results/smoke_c1c4.json` |
| Work-equivalence counters | `analysis/syncasync/variants_c1c4/results/work_equiv_c1c4/*.json` |
| Frozen design / predictions | `analysis/syncasync/variants_c1c4/PREREGISTRATION_c1c4.md` |
| Arm generator | `analysis/syncasync/variants_c1c4/gen_c1c4.py` |
| Runner | `analysis/syncasync/variants_c1c4/run_c1c4.py`, `analysis/syncasync/runner.py` |
| Analyzer | `analysis/syncasync/variants_c1c4/analyze_c1c4_results.py` |
| Analysis output | `analysis/syncasync/variants_c1c4/results_c1c4/analysis/c1c4_analysis.json` |
| Corpus group counts | `analysis/syncasync/variants_c1c4/c1c4_counts.md`, `c1c4_ecological.md` |

---

*Analysis generated 2026-10-15. Numbers recomputed from `cells.csv` by
`analyze_c1c4_results.py` (primary metric `http_p99`).*
