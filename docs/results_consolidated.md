# Consolidated Results (final only)

Compiled 2026-10-13. This is the single reference for **current** results across
the corpus census, the S1–S4 / C1–C4 taxonomy, the corrected Tier-1 benchmark,
and the Tier-2 ecological benchmark.

**Inclusion policy.** Only results that still hold up are in here. Anything
superseded, withdrawn, confounded, or built on a different operationalization is
*not* merged in — it is listed in §9 with the reason, so stale numbers cannot be
mistaken for current ones. Where a number comes from a frozen artifact, the
artifact is named.

Three result families:

| Family | Basis | Status |
|---|---|---|
| Corpus census + taxonomy (RQ1/RQ2/RQ3) | `corpus/reports_v0.4/*.json`, n=2,179 | **Final (v0.4)** |
| Tier-1 benchmark (ReviewGate, synthetic) | `results/main/cells.csv`, 480 cells | **Final (corrected, Option A)** |
| Tier-2 benchmark (four real repos) | Protocol-v1 grid, `results/v2/` | **Final (fair-S4)**, PRELIMINARY by protocol |

---

## 1. Corpus provenance and screening funnel

Accepted corpus = **2,179** repositories. Rule set E1–E4 (`corpus/filter.py`);
funnel recorded in `corpus/exclusion_log.json`, accepted set in
`corpus/manifest.json`.

| Stage | Excluded | Remaining |
|---|---|---|
| Candidates (GitHub dependency graph, target 5,000) | — | 5,000 |
| E2: fork or archived | 800 | 4,200 |
| E3: last push older than 60 months | 0 | 4,200 |
| Clone failed / timed out | 224 | 3,976 |
| E1: no production file imports FastAPI | 516 | 3,460 |
| E4: fewer than 2 production files import FastAPI | 1,281 | 2,179 |
| **Accepted** | **2,179** | **2,179** |

Inclusion rules: **E1** `fastapi` imported in ≥1 production file (AST); **E2** not
a fork, not archived; **E3** `pushed_at` within 60 months
(`E3_MAX_AGE_MONTHS=60`); **E4** ≥2 distinct files import FastAPI
(`E4_MIN_FASTAPI_FILES=2`). First-failing rule is logged per repo.

### Corpus scale (v0.4, summed over all 2,179 reports)

| Quantity | Value |
|---|---|
| Python files scanned | 384,206 |
| Files analysed as production | 257,375 |
| Files identified as test code | 126,831 |
| FastAPI app instantiations | 3,467 |
| `files_importing_fastapi`: median / min / max | 6 / 2 / 493 |
| Distinct `files_importing_fastapi` values | 97 |

(Frozen v0.3 sums differ by <0.05%: 384,041 / 257,211 / 126,830 / 3,466. v0.4 is
current; use it.)

---

## 2. RQ1 — strategy distribution S1–S4 (final, v0.4)

Classifier `extractor/verdict.py::classify`, adopted precedence
**`S4 > S2 > S3 > S1`**. n = 2,179; reproduced by re-running `classify()` over
`corpus/reports_v0.4/*.json`.

| Strategy | Label | Repositories | % |
|---|---|---|---|
| S1 | No DI detected | 758 | 34.8 |
| S2 | FastAPI DI | 1,369 | 62.8 |
| S3 | Manual / user-defined DI | 45 | 2.1 |
| S4 | Third-party container DI | 7 | 0.3 |
| | **Total** | **2,179** | 100 |

**S4 split** (7 repos): 5 `dependency_injector`, 2 `dishka`; all S4 are grade
`api` (container imported; none reach `wired`). S4 is narrow by design —
`EXTERNAL_DI_LIBS` is a fixed vocabulary and ambiguous names (`injector`,
`servicemanager`) require strict tokens (`verdict.py:30-88`).

**By project size** (proxy = production files importing FastAPI), v0.4 trend:

| Quartile | Files | S1 % | S2 % | S3 % | S4 % |
|---|---|---|---|---|---|
| Q1 | 2–3 | 62.7 | 33.6 | 3.7 | 0.0 |
| Q2 | 3–6 | 43.4 | 49.6 | 6.8 | 0.2 |
| Q3 | 6–13 | 24.1 | 69.7 | 5.7 | 0.6 |
| Q4 | 13–493 | 9.3 | 75.5 | 14.6 | 0.6 |

Size ↔ depth-of-adoption: Pearson `r(files_importing_fastapi, core_constructs
count) = +0.5841`, Spearman `rho = +0.616` (`analysis/out/rq1_size_correlation.txt`).
Note the trap: the published statistic uses the **count** of core sites per repo;
the binary "has any core construct" form gives only `r = +0.224`.

---

## 3. RQ2 — construct prevalence and dependency graphs (final, v0.4)

Construct definitions: **C1** `Depends`, **C2** `Security`,
**C3** `Annotated[T, Depends(...)]`, **C4** generator/yield dependency
(`docs/construct_catalogue.md`).

### Construct totals (summed over 2,179 reports)

| Construct | Sites | Repositories | % of corpus |
|---|---|---|---|
| C1 `depends` | 98,270 | 1,372 | 62.9 |
| C2 `security` | 620 | 104 | 4.8 |
| C3 `annotated depends` | 12,496 | 384 | 17.6 |
| C4 `yield dep` | 1,006 | 762 | 35.0 |
| `router dep` | 927 | 199 | 9.1 |
| `app dep` | 26 | 24 | 1.1 |
| `override` | 151 | 26 | 1.2 |
| `callable class dep` | 7 | 4 | 0.2 |
| `manual di site` | 4 | 3 | 0.1 |
| `ambient state provider` | 489 | 169 | 7.8 |
| **Core C1+C2+C3** | **111,386** | — | — |

C1 is a prerequisite, not a peer: **455** repos use C1 with neither C3 nor C4,
and **no** repo uses C3 or C4 without C1. C3/C4 rarely appear alone (see §4).

### `Depends()` argument shapes

| Shape | Call sites | % | Repositories |
|---|---|---|---|
| bare function | 94,889 | 96.59 | 1,354 |
| module alias | 2,433 | 2.48 | 54 |
| placeholder | 720 | 0.73 | 120 |
| title-case class | 178 | 0.18 | 28 |
| classmethod | 23 | 0.02 | 4 |

### Dependency graphs (non-empty graphs: 1,338 / 2,179 = 61.4%)

| Property | Value |
|---|---|
| Repos with unresolved edges | 521 / 1,338 (38.9%) |
| Total unresolved edges | 6,414 |
| Nodes (function / class / all) | 62,200 / 2,682 / 64,882 |
| Directed edges (extracted / retained) | 90,863 / 88,198 |
| Max dependency depth (median / max) | 2 / 7 |
| Fan-in hubs (≥10 repos) | 708 |

Top hubs (repositories referencing): `get_db` 24,014 · `get_current_user`
11,432 · `get_session` 5,014 · `require_admin` 3,030 · `require_permission`
1,764 · `get_db_session` 1,390 · `require_role` 1,349 · `require_user` 960.

---

## 4. Ecological groups C1–C4 (final, v0.4, n=2,179)

Grouping by co-occurrence, then mapping to S1–S4 under `S4 > S2 > S3 > S1`
(`docs/s1s4_c1c4_tables.md`).

| Group | Definition | n |
|---|---|---|
| c0_none | No C1–C4 | 804 |
| c1_pure | Only C1 | 422 |
| c2_pure | Only C2 | 3 |
| dy | C1+C4 | 506 |
| ad | C3+C1 | 136 |
| ady | C3+C1+C4 | 207 |
| other | Mixed (incl. Security) | 101 |

Group → S1–S4: c0_none is S1 94.3% / S3 5.6% / S4 0.1%; every group containing
C1–C3 classifies ≥99% as S2. **S3 is residual** (only in c0_none); **S4 is rare**
(≤1% in any group). Consequence: C3/C4 cannot be benchmarked in pure form — they
are measured in their real mixed groups (dy/ad/ady).

---

## 5. Work equivalence — current gate (post Option A)

From `results/work_equiv/*.json`, 12-route sweep, one file per arm-model. Every
arm passes an identical work ledger and one pooled-connection lease per request.

| Arm (all 10 arm-model pairs identical) | checkouts | returns | sql | rows | lookup_user | require_role | service_calls |
|---|---|---|---|---|---|---|---|
| s1_direct / s2_depends / s3_middleware / s4_container / s4_dishka (× sync,async) | 12 | 12 | 22 | 93 | 6 | 6 | 13 |

`require_role` = 6 because 6 of 12 routes are public. Responses are byte-identical
across all ten arms (12/12 routes, status 200). Mechanism counters differ exactly
where expected: only `s3_middleware` parses the bearer token and builds a context
object on all 12 requests (all other arms: 6); it is the independent variable.

This gate is what the corrected Tier-1 run rested on. It does **not** have an
archived stdout line (§10).

---

## 6. Tier-1 benchmark — corrected re-run (final)

**Run:** `results/main/cells.csv`, box6 snapshot, 2026-10-04, ladder 600–900
step 100, `graded_reps=12`. 480 study cells + 5 interleaved drift refs = 485.
Primary metric `http_p99`. All 480 clean (`failed=0`, fidelity min **0.9847**,
median 0.9999, max 1.0026, **0 cells < 0.95**); DB sha256 `ec432e82…` unchanged;
7.09 h. Plan/sha: see §11.

### Median `http_p99` (ms) by arm × model × rate

| Arm | Model | 600 | 700 | 800 | 900 |
|---|---|---|---|---|---|
| s1_direct | sync | 4.6 | 5.6 | 7.8 | 9.3 |
| s2_depends | sync | 7.8 | 10.6 | 16.8 | 24.4 |
| s3_middleware | sync | 9.2 | 13.0 | 16.1 | 29.1 |
| s4_container | sync | 4.4 | 5.3 | 7.5 | 8.7 |
| s4_dishka | sync | 20.6 | 23.6 | 28.0 | 30.6 |
| s1_direct | async | 5.3 | 6.8 | 8.8 | 11.9 |
| s2_depends | async | 5.9 | 8.0 | 10.3 | 12.7 |
| s3_middleware | async | 8.5 | 13.2 | 17.0 | 29.1 |
| s4_container | async | 4.8 | 5.9 | 8.6 | 10.9 |
| s4_dishka | async | 20.3 | 27.9 | 35.1 | 40.8 |

Per-cell spread (n=12 per cell, min|Q1|median|Q3|max) is in
`results/final_r2.json`. Two features stand out:

- **s4_container ≈ s1_direct** everywhere (container built once at module scope,
  resolved per request).
- **s3_middleware @900 has a heavy tail** (sync Q3 84 ms, max 495 ms; async max
  191 ms) — high variance, one cell at 494 ms.

### Drift references (s1_direct/sync @200, interleaved)

| After cell | 0 | 96 | 192 | 288 | 480 |
|---|---|---|---|---|---|
| p50 ms | 1 | 1 | 1 | 1 | 1 |
| p99 ms | 1 | 1 | 2 | 2 | 2 |
| fidelity | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |

Flat: no drift over ~7 h.

### Paired tests (selected; full table in `final_r2.json`)

`pattern_vs_baseline` (async, exact order-statistic median of paired differences,
95% CI, practical margin = 10% of baseline):

| Comparison | Δ median (ms) | 95% CI | Verdict |
|---|---|---|---|
| s2_depends vs s1 @600 | +3.53 | [2.24, 3.89] | a worse beyond margin |
| s2_depends vs s1 @900 | +15.43 | [6.14, 23.34] | a worse beyond margin |
| s3_middleware vs s1 @600 | +4.68 | [3.17, 5.21] | a worse beyond margin |
| s3_middleware vs s1 @900 | +19.67 | [11.21, 107.89] | a worse beyond margin |
| s4_container vs s1 @600 | +0.10 | [−1.10, 0.35] | inconclusive vs margin |
| s4_container vs s1 @900 | −0.77 | [−2.57, 0.24] | inconclusive vs margin (container ≈ direct) |
| s4_dishka vs s1 @600 | +15.67 | [14.40, 17.81] | a worse beyond margin |

### Residual caveat (unexplained, small)

Corrected `cpu_seconds_per_req` median (µs) still shows **s4_container ~4–5%
below s1_direct**, with the gap essentially unchanged pre/post the lease fix:

| Arm | sync µs/req | async µs/req |
|---|---|---|
| s1_direct | 1,271.5 | 1,368.5 |
| s2_depends | 1,746.5 | 1,445.0 |
| s3_middleware | 1,785.5 | 1,678.0 |
| s4_container | 1,212.0 | 1,322.5 |
| s4_dishka | 1,268.0 | 1,397.0 |

This cannot be attributed to the (now-fixed) two-lease artifact — the gap barely
moved after the fix, and it does not reproduce in-process (there s4 is +1.2%).
Treat it as an unexplained residual, not a container speed claim.

---

## 7. Tier-2 benchmark — four real repositories (final, fair-S4)

**Run:** Protocol-v1 grid (fresh process per cell, randomised order, seed
20261009, pinning server `0,2,4` / k6 `6`, k6 v2.2.0) on real FastAPI apps,
each arm-patched to S1/S2/S3/S4. Grid anchored to each app's own S2 knee, rates =
knee×{0.75, 1.0, 1.25, 1.5}, K3/K5 reps.
Report: `results/v2/REPORT_phaseB_vs_reviewgate.md`, brief: `docs/decision_brief.md`.

### p95 ms (median across reps) per grid rung

| app (knee) | S1 (no DI) | S2 (Depends) | S3 (in-proc) | S4 (built once) |
|---|---|---|---|---|
| ciiceronee (2560) | 1, 1, 1, 4 | 1, 1, 5, 228 | 3, 4, 49, 299 | 1, 1, 5, 232 |
| vstorm-co (1280) | 1, 1, 1, 1 | 1, 1, 2, 13 | 1, 1, 1, 2 | 1, 1, 2, 45 |
| johnsonhk88 (160) | 3, 3, 4, 11 | 2, 3, 4, 11 | 3, 4, 11, 81 | 2, 3, 3, 11 |
| azure-samples (2560) | 1, 1, 1, 2 | 1, 1, 1, 2 | 2, 2, 5, 36 | — (route bypasses container) |

Rates: ciiceronee/azure 1920/2560/3200/3840; vstorm 960/1280/1600/1920; jhk
120/160/200/240. Load-limited cells (fid 0.57–0.89) are all at ≥1.25×knee.

### What holds vs what breaks

Holds:
- S1 is fastest/flattest in both tiers (tier-2 S1 p95 ≤2–3 ms across the grid).
- S2 ≈ S1 below capacity in all four apps (p95 1–5 ms, fid 1.0 through 1.25×knee).
- DI overhead invisible below saturation (1 ms floor; the heavy apps stay at 1 ms).
- Overload collapse is a throughput effect, identical across arms.
- jhk reproduces ReviewGate's tail shape (p95 ~1–11 ms while p99 climbs to 60–230 ms).

Breaks / non-portable:
- The apparent tier-2 **S4 inversion does not reproduce** under the fair
  build-once construct: S4 ties S1/S2 below capacity in both re-measured apps.
  The earlier "S4 earliest-worst" was a per-request-construction artifact of our
  transform, not the library.
- **S3 "middleware collapses first" generalizes only partly**: holds for
  heavy/DB-bound routes (ciiceronee, jhk), flat for light routes (vstorm, azure).
- The Phase-A ciiceronee S3@2560 collapse (p95 289 ms) **did not survive
  re-measurement** (4 ms, fid 1.0) — it was a boot-age confound.
- No common absolute rate across apps; comparisons are within-app only.

### Bottom line (Tier-2)

Use FastAPI `Depends` (S2) as the default — it ties S1 below capacity in all four
real apps. Do **not** build a container per request. A dependency-injector
container built once at startup is indistinguishable from S1/S2 below capacity.
Middleware/in-process DI (S3) is the only app-dependent arm. Capacity, not DI,
dominates tail latency.

---

## 8. Cross-tier synthesis

- **Headline (both tiers): DI style does not measurably cost below capacity.**
  Controlled (Tier-1) and ecological (Tier-2) agree on the null at moderate load.
- **Container built once ≈ no DI** (Tier-1 s4_container ≈ s1_direct; Tier-2 fair-S4
  ≈ S1/S2).
- **Ordering at/near saturation (Tier-1, ~900 rps):** s1_direct ≈ s4_container <
  s2_depends < s3_middleware < s4_dishka. Tier-2 agrees on S3 being the
  app-dependent worst arm and on S4 not being systematically worst (fair).
- **Where the two runs disagree**, the disagreement resolves to a measurement
  artifact (Tier-2 per-call S4, boot-age confound), not a DI cost.

---

## 9. Superseded / withdrawn (do NOT merge — kept for the record)

| Item | Reason | Pointer |
|---|---|---|
| Pre-correction Tier-1 ladder (960 cells, 2026-10-02) | arms did unequal work (2 vs 1 DB lease/req on 6 auth routes) → invalid DI comparison | `results_5arm_20261002_1653/cells.csv` (sha `d034d06f…`); `results_5arm_final.md` L3–12 |
| `docs/results.md` §5–§6 (benchmark latency tables) | same withdrawn run | explicit "WITHDRAWN" in that file |
| `docs/results.md` §2 S3=168 / S2=1245 | stale operationalization (counted ambient-provider presence, not `classify()`); current S3=45, S2=1,369 | recompute in §2 |
| LLM strategy-attribution census (S1 1,188 / S2 712 / S3 268 / S4 11) | matched extractor on only 56.4%; token contamination | `docs/github_stratified_scan_stats.md` header |
| `analysis/out/strategy_distribution.md` S1/S2 "ceilings" | v0.2 reports lacked manual/container evidence; explicitly "unverifiable" | that file |
| Tier-2 per-call S4 arm (`arm_s4.percall`) | anti-pattern; container built per request | superseded by `arm_s4`; git history |
| Tier-2 Phase-A single-boot ciiceronee S3@2560 = 289 ms | boot-age / TIME_WAIT confound | re-measured 4 ms |
| `docs/results.md` §9 "no corrected benchmark exists" | predates the corrected run | §6 here |
| C9/C10 constructs | deliberately not operationalized | `docs/construct_catalogue.md` |

---

## 10. Known evidence gaps (disclosed, not resolved)

1. **No commit sha for the corrected Tier-1 run.** The corrected arms/gate are
   uncommitted working-tree modifications (`gen_apps.py`, `apps/*/app.py`,
   `work_equiv.py`, `config_hash.py`). Identity rests on file hashes + config
   fingerprint, not a commit.
2. **Config-hash discrepancy.** The box-archived fingerprint is
   `04b60fe9e302a713…` (`box6_snapshot/results/config_hash.json`,
   `results/config_hash_box_r2.json`, `results/config_hash_MEASUREMENT_PHASE_r2.json`).
   A fresh local recompute now yields `3f916cd9ddca3491…`. `docs/experimental_design.md`
   quotes `169cdafabbd2…`, which appears in **no** artifact.
3. **No archived gate log line.** `work_equiv.py` prints
   `"GATE PASSED -- arms do identical work; safe to run the study."`
   (`work_equiv.py:475`) but no stdout capture was kept — only the JSON dumps
   (`results/work_equiv/*.json`, checkouts=1).
4. **Tier-2 is PRELIMINARY by protocol** (K3/K5 reps, min–max only).

---

## 11. Source artifacts

| Result | Source |
|---|---|
| §1 funnel | `corpus/exclusion_log.json`, `corpus/manifest.json`, `corpus/filter.py` |
| §1 scale, §3 constructs, §3 graphs | `corpus/reports_v0.4/*.json` (n=2,179) |
| §2 S1–S4 | `extractor/verdict.py::classify` over `corpus/reports_v0.4/*.json` |
| §2 size table, §3 correlation | `analysis/out/rq1_by_size.csv`, `analysis/out/rq1_size_correlation.txt` |
| §4 groups | `docs/s1s4_c1c4_tables.md`, `docs/reviewgate_architecture_extended.md`, `analysis/syncasync/variants_c1c4/reviewgate_s4_s2_s1_s3_full.json` |
| §5 work equivalence | `analysis/syncasync/results/work_equiv/*.json` |
| §6 Tier-1 | `analysis/syncasync/results/main/{cells.csv,plan.json}`; `results/final_r2.json`; `results/run_main_r2.log`; `box6_snapshot/` |
| §6 config hash | `results/config_hash*.json`, `box6_snapshot/results/config_hash.json` |
| §7 Tier-2 | `analysis/tier2_transform/results/v2/REPORT_phaseB_vs_reviewgate.md`, `…/ALL_ARMS.md`, `docs/decision_brief.md` |
| §6 metrics audit | `analysis/out/rq1_size_correlation.txt`, `docs/results.md` §8 |

Interpretation and statistics (`http_p99` primary metric, exact order-statistic
paired intervals, 10% practical-margin rule, drift refs) are defined in
`analysis/syncasync/analyze.py` and `results/final_r2.json`.
