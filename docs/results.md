# Results: all raw numbers and tables

Compiled 2026-10-03. Single reference for every number this project reports.

**Read this first.** Two result families are in here and they are not equally
trustworthy:

- **RQ1/RQ2 (corpus, n = 2,179)** — recomputed from `corpus/reports_v0.3/*.json`
  in this session. Every count, percentage, and table below was independently
  reproduced. **Standing.**
- **RQ3 (benchmark, 960 cells)** — **WITHDRAWN.** These numbers are accurate
  descriptions of the run that produced them, but the arms did not do equal work,
  so they do not measure dependency-resolution cost. Preserved for the record.

There is also §8, which records two statistic and metric audits: one that cleared
a published claim I had wrongly suspected, and one genuine pre-registration
deviation whose numerical impact I bounded.

Every figure below is traceable to a file. Where I recomputed something, the
reproduction is stated.

---

## 1. Corpus provenance

| Quantity | Value |
|---|---|
| Repositories accepted | 2,179 |
| Python files scanned (all) | 384,041 |
| Files analysed as production | 257,211 |
| Files identified as test code | 126,830 |
| Production files per repository, median | 46 |
| Production files per repository, IQR | 21–107 |
| Repositories with zero production files | 0 |
| Total FastAPI app instantiations | 3,466 |
| Files importing FastAPI | 25,797 |
| Distinct `files_importing_fastapi` values | 97 (range 2–493, median 6) |

Reproduced exactly from the sum of `coverage` across all 2,179 reports.

### Screening funnel

| Stage | Excluded | Remaining |
|---|---|---|
| Candidates from GitHub dependency graph | — | 5,000 |
| E2: fork or archived | 800 | 4,200 |
| E3: last push older than 60 months | 0 | 4,200 |
| Clone failed or timed out | 224 | 3,976 |
| E1: no production file imports FastAPI | 516 | 3,460 |
| E4: fewer than 2 production files import FastAPI | 1,281 | 2,179 |
| **Accepted** | **2,179** | **2,179** |

---

## 2. Strategy distribution (RQ1)

| Strategy | Label | Repositories | % of corpus | 95% CI | With core construct | % of stratum |
|---|---|---|---|---|---|---|
| No DI detected | S1 | 759 | 34.8 | [32.9, 36.9] | 0 | 0.0 |
| FastAPI DI | S2 | 1,245 | 57.1 | [55.0, 59.2] | 1,245 | 100.0 |
| User-Defined DI | S3 | 168 | 7.7 | [6.7, 8.9] | 123 | 73.2 |
| Third-party DI | S4 | 7 | 0.3 | [0.2, 0.7] | 6 | 85.7 |

Reproduced exactly: `Counter({'S2': 1245, 'S1': 759, 'S3': 168, 'S4': 7})`, sum
2,179. The S2 "1,245 / 100%" figure is consistent with the classifier: S2 *is*
"has a core construct and nothing else".

**S4 library split** (7 repos, text search in each report): 5 `dependency_injector`,
2 `dishka`. The `s4_library` field is not populated in the reports, so this split
comes from library-name presence, not a recorded field.

### By project size

Size proxy = production files importing FastAPI.

| Quartile | Files | n | S1 % | S2 % | S3 % | S4 % | Core construct % |
|---|---|---|---|---|---|---|---|
| Q1 | 2–3 | 544 | 62.68 | 33.64 | 3.68 | 0.00 | 34.74 |
| Q2 | 3–6 | 544 | 43.38 | 49.63 | 6.80 | 0.18 | 53.86 |
| Q3 | 6–13 | 544 | 24.08 | 69.67 | 5.70 | 0.55 | 74.63 |
| Q4 | 13–493 | 547 | 9.32 | 75.50 | 14.63 | 0.55 | 88.85 |

**Reproduced with one caveat.** Sorting all 2,179 repos by
`files_importing_fastapi` and cutting at quartiles gives
`544 / 545 / 545 / 545` with core-construct rates `34.74 / 53.76 / 74.68 / 88.99`.
The published file is `544 / 544 / 544 / 547`. Q1 matches exactly; Q2–Q4 differ by
one repository each, consistent with a slightly different tie-break at the
quartile boundary (the size proxy has only 97 distinct values, so ties straddle
the cut). **The trend and magnitudes reproduce; the exact `n` per quartile is
tie-break sensitive.** Use the published `n` and treat mine as the check.

**Correlation — see §8. The size/core correlation and its definition are
recorded there, along with a trap in how it must be computed.**

---

## 3. Construct prevalence (RQ2)

Corpus-wide totals, summed from `aggregate` in all 2,179 reports:

| Construct | Sites | Repositories | % of corpus | % of core sites |
|---|---|---|---|---|
| `depends` (C1) | 98,243 | 1,371 | 62.9 | 87.45 |
| `security` (C2) | 620 | 104 | 4.8 | 0.55 |
| `annotated depends` (C3) | 12,478 | 384 | 17.6 | 11.11 |
| `yield dep` (C4) | 1,003 | 759 | 34.8 | 0.89 |
| `router dep` | 927 | 199 | 9.1 | — |
| `app dep` | 26 | 24 | 1.1 | — |
| `override` | 151 | 26 | 1.2 | — |
| `callable class dep` | 7 | 4 | 0.2 | — |
| `manual di site` | 4 | 3 | 0.1 | — |
| `ambient state provider` | 489 | 169 | 7.8 | — |

**Core total = 112,344 sites.** Reproduced exactly.

The estimator contrast, stated precisely:

| Comparison | By call site | By repository |
|---|---|---|
| C3 relative to C4 | **12.44×** more sites | 0.51× as many repos |
| C4 relative to C3 | 0.08× as many sites | **1.98×** more repos |

C1 is a prerequisite, not a peer: **454** repositories use C1 with neither C3 nor
C4, and no repository uses C3 or C4 without C1.

`Security()` median = 1.0 site per adopting repository.

### `Depends()` argument shapes

| Shape | Call sites | % of sites | Repositories |
|---|---|---|---|
| bare function | 94,889 | 96.59 | 1,354 |
| module alias (`mod.x`) | 2,433 | 2.48 | 54 |
| placeholder | 720 | 0.73 | 120 |
| title-case class | 178 | 0.18 | 28 |
| classmethod (`Cls.meth`) | 23 | 0.02 | 4 |

Sums to 98,243 — matches the C1 site total exactly. 96.59% → 96.6%.

---

## 4. Dependency graphs (RQ2)

| Property | Value |
|---|---|
| Repositories with a non-empty graph | 1,338 (61.4%) |
| Repositories with unresolved edges | 521 of 1,338 (38.9%) |
| Total unresolved edges | 6,414 |
| Function nodes | 62,200 |
| Class nodes | 2,682 |
| All nodes | 64,882 |
| Nodes retained after pruning | 62,226 |
| Directed edges (as extracted) | 90,863 |
| Directed edges retained | 88,198 |
| Max dependency depth, median | 2 |
| Max dependency depth, max | 7 |
| Fan-in hubs (≥10 repositories) | 708 |

**Every row reproduced exactly** from a fresh pass over all 2,179 reports
(64,882 = 62,200 + 2,682; 90,863 edges; depth median 2, max 7; 521 of 1,338 with
`unresolved_depends > 0`).

### Top hubs

| Helper | Repositories referencing |
|---|---|
| `get_db` | 24,014 |
| `get_current_user` | 11,432 |
| `get_session` | 5,014 |
| `require_admin` | 3,030 |
| `require_permission` | 1,764 |
| `get_db_session` | 1,390 |
| `require_role` | 1,349 |
| `require_user` | 960 |

Reproduced exactly, including the 708 total hub count.

---

## 5. Benchmark measurement validity

From `results_5arm_20261002_1653/cells.csv`, 965 rows.

| Property | Value |
|---|---|
| Measurement cells | 965 |
| Study cells | 960 (= 96 per app × 10 apps) |
| Interleaved drift references | 5 |
| Cells at fidelity ≥ 0.95 | 847 / 960 study (88.2%) |
| Load fidelity, median | 0.9999 |
| Load fidelity, minimum | 0.6614 |
| Failed cells / retries / duplicates | 0 / 0 / 0 |
| DB sha256 changed | 0 (all `ec432e82…`) |
| Wall clock | 14.12 h |
| CPU-seconds per request | 0.0012 – 0.0034 |
| Peak RSS | 100 – 240 MB |

All reproduced. Note `failed = 0` in every row and `is_drift` is `1` for exactly
5 rows, so 965 = 960 + 5.

### Drift references

Five `s1_direct/sync @ 200 req/s` cells bracketing the run:

| Index | After cell | p50 | p99 | Fidelity |
|---|---|---|---|---|
| 0 | 0 | 1 | 2 | 1.000 |
| 1 | 192 | 1 | 2 | 1.000 |
| 2 | 384 | 1 | 2 | 1.000 |
| 3 | 576 | 1 | 2 | 1.000 |
| 4 | 960 | 1 | 2 | 1.000 |

Flat: 0.0% drift in both median and p99. Reproduced.

### Errors

441 total errors across 72 cells. **All 72 are `async`** — no sync cell produced
any error.

| Rate | Error cells |
|---|---|
| 900 | 9 |
| 1000 | 8 |
| 1100 | 16 |
| 1200 | 39 |

| Arm | Error cells |
|---|---|
| `s3_middleware` | 32 |
| `s2_depends` | 16 |
| `s1_direct` | 8 |
| `s4_container` | 8 |
| `s4_dishka` | 8 |

---

## 6. Benchmark latency — **WITHDRAWN**

Reproduces the published tables exactly (median `cell_p99` over all 48 graded-band
cells per arm-model, clean cells included, as `paper_tables.py:band_median` does).

### Graded band (600–900 req/s), median p99 ms

| Strategy | Sync | Async |
|---|---|---|
| No DI (direct) | 8.0 | 12.0 |
| FastAPI `Depends` | 18.5 | 12.5 |
| Middleware / `request.state` | 17.5 | 24.5 |
| dependency-injector | 7.5 | 10.5 |
| Dishka | 25.0 | 33.5 |

All ten values reproduced exactly.

### Bootstrap intervals

| Strategy (model) | Median p99 | 95% CI | 50% central | Verdict |
|---|---|---|---|---|
| No DI (sync) | 8.0 | [7.0, 9.5] | [8.0, 9.0] | — |
| No DI (async) | 12.0 | [10.0, 13.0] | [11.0, 12.5] | — |
| `Depends` (sync) | 18.5 | [15.0, 20.5] | [16.0, 19.5] | slower than no DI |
| `Depends` (async) | 12.5 | [10.0, 15.0] | [11.0, 14.0] | not separated |
| middleware (sync) | 17.5 | [16.0, 21.5] | [16.5, 20.5] | slower than no DI |
| middleware (async) | 24.5 | [18.0, 30.5] | [18.5, 29.5] | slower than no DI |
| dep-injector (sync) | 7.5 | [6.0, 8.5] | [7.0, 8.0] | not separated |
| dep-injector (async) | 10.5 | [8.0, 12.0] | [9.0, 11.0] | not separated |
| Dishka (sync) | 25.0 | [23.0, 27.0] | [23.5, 26.0] | slower than no DI |
| Dishka (async) | 33.5 | [27.0, 38.0] | [30.0, 35.0] | slower than no DI |

Medians and 50% intervals reproduced exactly. Three 95% bounds differ by one
bootstrap step in my re-run (e.g. `Depends` sync [14.5, 20.0] vs published
[15.0, 20.5]) — percentile-index detail at 20,000 resamples, not a discrepancy in
the underlying data. All eight **verdicts** reproduce.

### Ratios to no DI

| Strategy (model) | Ratio | 95% CI | Verdict |
|---|---|---|---|
| `Depends` (sync) | 2.31× | [1.67, 2.60] | slower |
| `Depends` (async) | 1.04× | [0.83, 1.40] | not separated |
| middleware (sync) | 2.19× | [1.78, 2.75] | slower |
| middleware (async) | 2.04× | [1.38, 2.86] | slower |
| dep-injector (sync) | 0.94× | [0.74, 1.07] | not separated |
| dep-injector (async) | 0.88× | [0.67, 1.10] | not separated |
| Dishka (sync) | 3.12× | [2.56, 3.47] | slower |
| Dishka (async) | 2.79× | [2.23, 3.45] | slower |

All eight point estimates reproduced exactly.

### Band health

| Strategy | Sync clean | Async clean |
|---|---|---|
| No DI (direct) | 48/48 | 48/48 |
| FastAPI `Depends` | 48/48 | 48/48 |
| Middleware / `request.state` | 48/48 | **36/48** |
| dependency-injector | 48/48 | 48/48 |
| Dishka | 48/48 | 48/48 |

Reproduced. The 12 missing are async middleware at 900 req/s (0/12).

### Saturation at 1200 req/s

| Strategy | Sync clean | Async clean |
|---|---|---|
| No DI (direct) | 8/8 | 3/8 |
| FastAPI `Depends` | 0/8 | 0/8 |
| Middleware / `request.state` | 0/8 | 0/8 |
| dependency-injector | 8/8 | 0/8 |
| Dishka | 8/8 | 0/8 |

Reproduced.

### Full ladder — median p99 ms by rate

This is the table that shows the collapse, and it is where the withdrawal becomes
obvious.

| Arm | Model | 200 | 300 | 400 | 500 | 600 | 700 | 800 | 900 | 1000 | 1100 | 1200 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 direct | sync | 2.0 | 2.0 | 3.0 | 4.5 | 6.0 | 7.5 | 9.0 | 12.0 | 15.5 | 20.0 | 28.0 |
| S1 direct | async | 2.0 | 2.0 | 3.0 | 5.0 | 7.0 | 10.0 | 13.0 | 17.0 | 27.5 | 104.5 | 2563.8 |
| S2 depends | sync | 2.0 | 2.0 | 4.5 | 7.0 | 10.0 | 15.0 | 20.0 | 50.5 | 736.5 | 736.5 | 738.4 |
| S2 depends | async | 2.0 | 2.0 | 3.0 | 5.0 | 8.0 | 10.5 | 15.0 | 21.0 | 39.5 | 2663.5 | 2720.0 |
| S3 middleware | sync | 2.0 | 2.0 | 5.0 | 8.0 | 11.0 | 16.0 | 21.0 | 33.5 | 789.5 | 789.5 | 788.5 |
| S3 middleware | async | 2.0 | 2.5 | 4.5 | 8.0 | 12.0 | 18.0 | 30.0 | 2586.9 | 2635.0 | 2586.8 | 2595.0 |
| S4 container | sync | 2.0 | 2.0 | 2.5 | 4.0 | 6.0 | 6.5 | 8.0 | 11.0 | 13.0 | 17.5 | 23.0 |
| S4 container | async | 2.0 | 2.0 | 3.0 | 4.0 | 7.0 | 8.5 | 12.0 | 16.0 | 23.5 | 38.5 | 2597.5 |
| S4 dishka | sync | 2.0 | 3.5 | 7.0 | 14.0 | 20.0 | 23.0 | 27.0 | 30.0 | 34.5 | 38.5 | 44.5 |
| S4 dishka | async | 2.0 | 3.0 | 7.5 | 12.5 | 20.0 | 27.5 | 37.5 | 44.5 | 62.0 | 138.0 | 2822.5 |

Two things this table shows that the band summary hides:

1. **`s4_container` is the only arm that stays linear** — 6.0 → 11.0 across the
   entire graded band and 23.0 at 1200, while everything else saturates. That is
   what produced the sub-1.0× ratio, and it is an artifact of the double lease,
   not of container speed.
2. **The saturated plateaus are real, not a reporting artifact.** `s2_depends/sync`
   sits at ~737 ms for 1000, 1100 and 1200 req/s; `s3_middleware/sync` at ~789 ms.
   I initially suspected integer quantisation in `cell_p99`, but the plateau
   reproduces on the sub-millisecond `http_p99` metric (736.86 / 736.35 /
   738.35), so it is genuine saturation behaviour. See §8.2 for the full metric
   audit.

---

## 7. Work equivalence — the current gate

From `analysis/syncasync/results/work_equiv/*.json`, post-correction (Option A).
12-route sweep, one JSON per arm-model.

### Gated work counters — totals over the sweep

| Arm | checkouts | returns | sql | rows | lookup_user | require_role | service_calls |
|---|---|---|---|---|---|---|---|
| s1_direct / sync | 12 | 12 | 22 | 93 | 6 | 6 | 13 |
| s1_direct / async | 12 | 12 | 22 | 93 | 6 | 6 | 13 |
| s2_depends / sync | 12 | 12 | 22 | 93 | 6 | 6 | 13 |
| s2_depends / async | 12 | 12 | 22 | 93 | 6 | 6 | 13 |
| s3_middleware / sync | 12 | 12 | 22 | 93 | 6 | 6 | 13 |
| s3_middleware / async | 12 | 12 | 22 | 93 | 6 | 6 | 13 |
| s4_container / sync | 12 | 12 | 22 | 93 | 6 | 6 | 13 |
| s4_container / async | 12 | 12 | 22 | 93 | 6 | 6 | 13 |
| s4_dishka / sync | 12 | 12 | 22 | 93 | 6 | 6 | 13 |
| s4_dishka / async | 12 | 12 | 22 | 93 | 6 | 6 | 13 |

`require_role` = 6, not 12, because 6 of the 12 routes are public. Identical
across all ten arms, including on `/users/me` and `/users/admins` — which is the
route pair where the missing `require_user` provider was caught.

### Mechanism counters — reported, not gated

| Arm | hold_ms mean | hold_ms total | bearer_token | ctx_objects | current_user |
|---|---|---|---|---|---|
| s1_direct / sync | 0.24 | 2.9 | 6 | 0 | 6 |
| s1_direct / async | 0.74 | 8.9 | 6 | 0 | 6 |
| s2_depends / sync | 0.70 | 8.4 | 6 | 0 | 6 |
| s2_depends / async | 0.88 | 10.5 | 6 | 0 | 6 |
| s3_middleware / sync | 1.04 | 12.4 | **12** | **12** | **0** |
| s3_middleware / async | 1.38 | 16.6 | **12** | **12** | **0** |
| s4_container / sync | 0.19 | 2.2 | 6 | 0 | 6 |
| s4_container / async | 0.69 | 8.2 | 6 | 0 | 6 |
| s4_dishka / sync | 0.23 | 2.8 | 6 | 0 | 6 |
| s4_dishka / async | 0.76 | 9.1 | 6 | 0 | 6 |

The bolded row is the mechanism difference, and it is exactly inverted from every
other arm: middleware parses the token and builds a context object on **all 12**
requests including the 6 public ones, and never calls `current_user`. That is the
independent variable. Note `hold_ms` here is single-request sequential probing,
**not** a saturation measure — it is not comparable to §6.

### Response identity

12/12 routes single-valued across all ten arms. All status 200. No divergent
body.

### Pre-correction, for contrast

| Arms | Leases per request |
|---|---|
| `s1_direct`, `s2_depends` | 1 |
| `s3_middleware`, `s4_container`, `s4_dishka` | **2** |

SQL and responses were identical; only the lease count differed. That is the
entire cause of the withdrawn result.

---

## 8. Metric and statistic audits

### 8.1 Size/core correlation — reproduces exactly, with a definition trap

`analysis/out/rq1_size_correlation.txt` states:

```
Pearson r(files_importing_fastapi, core_constructs) = +0.5841
```

**This reproduces exactly.** `pearson(files_importing_fastapi, core_constructs)`
over all 2,179 reports = **+0.5841**, to four decimals.

The trap is in what `core_constructs` means. It is the **count** of core sites per
repository (0–3880, median 3), **not** a binary "has any core construct" flag. The
two give very different answers, and only one of them is the published statistic:

| Target | Pearson | Spearman |
|---|---|---|
| `core_constructs` **count** | **+0.5841** ← published | +0.6161 |
| `core_constructs` **binary** | +0.2235 | +0.4393 |

I initially checked against the binary form, concluded the claim was
unreproducible, and nearly flagged it as a defect in the abstract. It was my
check that was wrong. The abstract's `r = +0.58` stands and needs no edit.

The binary form is the more natural thing to reach for — "does this repo use any
core construct" is how S1/S2 are defined — which is why it is worth pinning down.
The count form answers "how heavily does this repo use core DI", which is the
right question for a claim about *depth of adoption* rather than mere presence.

Because the size proxy is heavy-tailed (max 493, median 6, 97 distinct values,
top 1% of repos hold 13.1% of the total), a rank-based statistic is the safer
read; it is reported alongside as `rho = +0.616`. Both agree on sign, magnitude,
and conclusion.

`analysis/paper_tables.py` previously hardcoded the string `"r = +0.584"` into the
`t4` note with nothing tying it to the corpus. It now **computes** both
coefficients from `corpus/reports_v0.3/` at build time and emits them, so the note
cannot silently drift from the data again.

### 8.2 `cell_p99` vs `http_p99` — a real pre-registration deviation, numerically minor

`analysis/syncasync/analyze.py` declares `PRIMARY = "http_p99"` (Amendment 11).
Amendment 11 retired `cell_p99` for a documented reason: k6 computes `cell_p99`
from `Date.now()` deltas and reports whole milliseconds, so it is quantised to a
1 ms grid. Six repeats of one cell at 200 req/s all returned exactly `2` — zero
resolving power — where `http_p99` (k6's Go-native timer) returned
`1.593 ± 0.041 ms`. The stated motivation was that between-pattern effects run
0.1–0.5 ms, which a 1 ms grid cannot express.

**`paper_tables.py` builds t9 through t13 from `cell_p99`** (`band_median`,
line 302), i.e. the published benchmark tables use the metric the protocol
retired. That is a genuine deviation and it should be disclosed.

Quantifying the impact, by recomputing every benchmark table on `http_p99`:

| Table value | `cell_p99` (published) | `http_p99` | Δ |
|---|---|---|---|
| no-DI sync | 8.00 | 8.04 | +0.04 |
| `Depends` sync | 18.50 | 18.54 | +0.04 |
| middleware sync | 17.50 | 17.25 | −0.25 |
| dep-injector sync | 7.50 | 7.43 | −0.07 |
| Dishka sync | 25.00 | 24.96 | −0.04 |
| no-DI async | 12.00 | 11.54 | −0.46 |
| `Depends` async | 12.50 | 12.14 | −0.36 |
| middleware async | 24.50 | 24.49 | −0.01 |
| dep-injector async | 10.50 | 9.87 | −0.63 |
| Dishka async | 33.50 | 33.66 | +0.16 |

Ratios move correspondingly: `Depends` 2.31× → 2.31× (sync) and 1.04× → 1.05×
(async); middleware 2.19× → 2.15× and 2.04× → 2.12×; dep-injector 0.94× → 0.92×
and 0.88× → 0.86×; Dishka 3.12× → 3.10× and 2.79× → 2.92×.

**The deviation does not change any conclusion**, because in the graded band
(600–900 req/s) p99 values are 7–34 ms, where 1 ms quantisation is proportionally
small, and every value used for a verdict is far larger than the grid. The
resolution argument in Amendment 11 bites at the *low* end — at 200 req/s
`cell_p99` gives one distinct value across six repeats while `http_p99` gives six
— which is exactly where the graded-band tables do not operate.

So: a process defect with a bounded numerical footprint. It does not rescue RQ3,
which is withdrawn for the unrelated and much larger reason in §5 (unequal DB
leases), but it is a compliance item to record rather than a result-changing
error.

**Also corrected here:** the saturated plateaus noted under §6 were initially
suspected to be a quantisation artifact. They are not — `s2_depends/sync` measures
736.86 / 736.35 / 738.35 ms on `http_p99` at 1000 / 1100 / 1200 req/s, so the
plateau is genuine saturation.

---

## 9. Not yet measured

No corrected benchmark latency exists. The arms in §7 have passed every local gate
and have never been loaded. RQ3 is an open question.

Pending: C1-only and C4-safe attribution arms; `POOL` sensitivity sweep
(4/8/16/32); a fresh host (the original `144.202.61.254` refuses connections).

---

## 10. Source files

| Table | Source |
|---|---|
| §1, §2, §3, §4 | `paper/tables/t1`–`t7`, recomputed from `corpus/reports_v0.3/*.json` |
| §5, §6 | `paper/tables/t8`–`t13`, from `results_5arm_20261002_1653/cells.csv` (**withdrawn**) |
| §7 | `analysis/syncasync/results/work_equiv/*.json` (current) |
| §8.1 | `analysis/out/rq1_size_correlation.txt`, reproduced from `corpus/reports_v0.3/` |
| §8.2 | `analysis/syncasync/analyze.py` (`PRIMARY`) vs `analysis/paper_tables.py:302`, recomputed from `cells.csv` |

Raw data: `analysis/syncasync/results_5arm_20261002_1653/cells.csv` (965 rows,
44 fields), `latency_by_arm_rate.csv` (110 rows),
`analysis/syncasync/results/work_equiv/*.json` (10 files),
`corpus/reports_v0.3/*.json` (2,179 files).
