# Previous paper: fact summary

Read from existing files, git history and recorded outputs only. No experiment
was run. "not recorded" marks facts absent from the files.

**Latest draft:** `writeups/Writeup_EASE27.md` (mtime 2026-10-28), branch
`extractor-v2` (also present on `new_direction`; committed in `1eb7223`,
2026-12-03). `writeups/Writeup_MSR_Formatted.md` is the older MSR-formatted
draft audited by `docs/EASE27_gap_audit.md` (2026-10-27).

## 1. Status table

| Item | Status | Evidence |
|---|---|---|
| RQ1 S1–S4 prevalence | **partial** — deterministic census done; strategy prevalence provisional; v0.5 reclassification not in the draft | `docs/results_consolidated.md` §2; `docs/audit_preregistration.md`; `analysis/out/phase1_1/PHASE_1_1_REPORT.md` |
| RQ2 C1–C4 and graph depth | **done** — corpus counts, graph table, construct benchmark | `docs/results_consolidated.md` §3; `docs/c1c4_construct_results.md` |
| RQ3 performance H1–H3 | **done** — corrected Tier-1 run and four-app Tier-2 run; H1–H3 outcomes mixed | `docs/results_consolidated.md` §6–§8; `docs/tier2_real_world_benchmark.md` |
| Real-app tier (Tier 2 / Phase 1b) | **done, preliminary by protocol** — 4 repos, 454 cells | `docs/tier2_real_world_replacement_benchmark.md`; `analysis/tier2_transform/results/v2/REPORT_phaseB_vs_reviewgate.md` |
| Maintainability pilot | **partial** — 57-repo pilot; full-corpus plan frozen, not run | `docs/maintainability_feasibility.md`; `docs/maintainability_analysis_plan.md` (2026-10-28) |
| Grey-literature thread coding | **partial** — 60-thread pilot; 300-thread frame not coded | `sourcing/round1/RQ2_SUMMARY.md`; commits `de3f242` (2026-12-03), `e1d277b`, `0bce5c2` (2026-12-04) |

## 2. RQ1

**Deterministic AST census, v0.4, n=2,179** (`results_consolidated.md` §2;
`extractor/verdict.py::classify`): S1 758 (34.8%), S2 1,369 (62.8%), S3 45
(2.1%), S4 7 (0.3%). S4 split: 5 `dependency_injector`, 2 `dishka`, all grade
`api`.

**Deterministic census, v0.5 re-run** (`phase1_1/PHASE_1_1_REPORT.md`):
S1 518, S2 1,368, S3 286, S4 7. The change is 241 former S1 repositories moving
to S3 after Fowler-style manual-DI detection. The draft still uses v0.4.

**Human gold, 327-row validation sample** (`peer_review_results.md` §B):
S1 77, S2 230, S3 19, S4 1. This is a validation set, not a full-corpus
prevalence estimate.

**LLM (qwen3:14b) census, withdrawn** (`audit_preregistration.md` §1; commit
`18f35b5`, 2026-09-28): S1 1,188 / S2 712 / S3 268 / S4 11. Agreement with the
deterministic extractor 56.4% (1,230/2,179); retired from the evidence chain.

**Arm sizes** (`audit_preregistration.md`; `peer_review_results.md`):
- Arm 1 (false-negative audit): frame 804, drew 80; 68 both-human rows.
- Arm 2a (candidate characterisation): frame 23, exhaustive, single rater.
- Arm 2b (S3/S4 prevalence): frame 1,375, drew 200; 164 both-human rows.
- All three have data. The 327 table = 280 returned kits (Arm 1 + Arm 2b) + 47
  added class-stratified rows. Arm 2a has no κ by design.

**Agreement / κ figures**
(`peer_review_results.md` §A–C; `agreement_recompute.json`):
- Both-human 232, 4 categories: 97.84% agreement, Cohen's κ 0.9475
  [0.8967, 0.9892], AC1 0.9750.
- Both-human 232, binary: 98.28%, κ 0.9576, AC1 0.9709.
- All 327, 4 categories: 93.58%, κ 0.8514, AC1 0.9250.
- All 327, binary: 93.88%, κ 0.8427, AC1 0.9001.
- Arm 1, n=68: 94.12%, κ −0.0303, AC1 0.9400.
- Arm 2b, n=164: 99.39%, κ 0.0000, AC1 0.9939.
- Provenance blocks: one imputed n=41, κ 0.6106, AC1 0.8012; both imputed n=7,
  κ 1.0000; added n=47, κ 0.6524, AC1 0.7670.
- AST parser v0.5 vs 327 gold: 91.13%, κ 0.8064 [0.7466, 0.8643], AC1 0.8954;
  binary 91.44%, κ 0.7413, AC1 0.8723. Per-class S1 P 0.9153/R 0.7013, S2
  1.0000/0.9957, S3 0.3684/0.7368, S4 1.0000/1.0000.
- LLM vs extractor: 56.4% (1,230/2,179).

## 3. RQ2

**Construct counts, v0.4, n=2,179** (`results_consolidated.md` §3):

| Construct | Sites | Repos | % corpus |
|---|---:|---:|---:|
| C1 `Depends` | 98,270 | 1,372 | 62.9 |
| C2 `Security` | 620 | 104 | 4.8 |
| C3 `Annotated` | 12,496 | 384 | 17.6 |
| C4 yield | 1,006 | 762 | 35.0 |
| Core C1+C2+C3 | 111,386 | — | — |
| router dep | 927 | 199 | 9.1 |
| app dep | 26 | 24 | 1.1 |
| override | 151 | 26 | 1.2 |
| callable class | 7 | 4 | 0.2 |
| manual DI site | 4 | 3 | 0.1 |
| ambient state | 489 | 169 | 7.8 |

`Depends()` shapes: bare function 94,889 sites/1,354 repos; module alias 2,433/54;
placeholder 720/120; title-case class 178/28; classmethod 23/4.

**Dependency graphs** (non-empty 1,338/2,179 = 61.4%):
nodes 62,200 function / 2,682 class / 64,882 all; extracted edges 90,863,
retained 88,198; unresolved edges 6,414 in 521 repos (38.9% of graph-bearing);
max depth median 2, maximum 7; fan-in hubs 708 (≥10 repos). Top hubs: `get_db`
24,014; `get_current_user` 11,432; `get_session` 5,014; `require_admin` 3,030;
`require_permission` 1,764; `get_db_session` 1,390; `require_role` 1,349;
`require_user` 960.

**C1–C4 construct run** (`docs/c1c4_construct_results.md`): 2026-10-15,
275/275 cells, 270 study cells (9 arms, 6 rates 700–1,200, K=5) + 5 drift refs,
zero failures. C4 is async-only. C2 sync p99 12.22 ms vs C1 21.14 and C3 21.97
at 900; async C1/C2/C3 ≈ 15.9–17.9 ms at 900; all async collapse at 1.2 s.

## 4. RQ3

**Hypotheses as first written** (`docs/experiment_proposal.md` §2.2; added in
commit `8715f12`, 2026-09-13):
- **H1 (resolvable differences):** under a DI-dominated workload (Mode A), mean
  per-request latency and CPU time differ across strategies, at the microsecond
  scale, with S1 fastest.
- **H2 (diminishing returns):** under a realistic workload (Mode B), the
  strategy difference is smaller than the run-level measurement error.
- **H3 (saturation invariance):** the throughput-saturation knee does not differ
  across strategies beyond run-to-run variability.

**Final results.** E1 clean rerun is the corrected Tier-1 run of 2026-10-04:
`results/main/cells.csv`, 480 study cells + 5 drift refs, ladder 600–900, 12
reps per graded cell, 0 failed, fidelity 0.9847–1.0026, 7.09 h. It is the run
behind `results_consolidated.md` §6.

- **H1: direction supported, magnitude not.** S1 has the lowest p99 (sync 4.6
  ms @600, 9.3 @900); S2 7.8/24.4; S3 9.2/29.1; S4 container 4.4/8.7; Dishka
  20.6/30.6. Differences are milliseconds, not microseconds. Paired async
  differences: S2−S1 +3.53 ms [2.24, 3.89] @600, +15.43 [6.14, 23.34] @900;
  S3−S1 +4.68/+19.67; S4 container−S1 +0.10/−0.77 (inconclusive); Dishka +15.67
  @600.
- **H2: not supported by Tier-1.** The Mode-B (real SQLite) run shows S2 and S3
  worse than S1 beyond the 10% margin at 600 and 900. Tier-2 below capacity
  shows a null (S2 ≈ S1), so the two tiers disagree. The draft reports both.
- **H3: not supported by Tier-2 knees.** Single-probe knees differ by arm:
  vstorm S1 2,560 / S2 1,280 / S3 2,560 / S4 1,280; ciiceronee 5,120 / 2,560 /
  2,560 / 1,280; azure 5,120 / 2,560 / 1,280 / 2,560; johnsonhk88 all 160.
  Tier-1 has no per-arm knee search; its ladder is fixed 600–900.

**Earlier vs E1.** Earlier Tier-1: 960 cells, 2026-10-02, invalid because arms
did unequal work (2 vs 1 DB lease on 6 auth routes); archived at
`results_5arm_20261002_1653/cells.csv` (sha `d034d06f…`). Tier-2 Phase A
(per-request S4, single-boot) is superseded by Phase B fair S4 (2026-10-10).
Raw data still present: `analysis/syncasync/results/main/cells.csv`,
`analysis/syncasync/results/final_r2.json`,
`analysis/syncasync/results_5arm_20261002_1653/cells.csv`,
`analysis/syncasync/variants_c1c4/results_c1c4/analysis/c1c4_analysis.json`,
`analysis/tier2_transform/results/v2/`.

## 5. Real-app tier

Four repositories (`tier2_real_world_benchmark.md` §2.3): `ciiceronee`
(544 stars), `vstorm-co/pydantic-ai-backend` (117), `johnsonhk88/AI-Bank-
Statement` (616), `Azure-Samples/chat-with-your-data-solution-accelerator`
(1,172). Every repo's default was S2; each was mechanically patched to S1
(direct), S3 (middleware/in-process), and S4 (build-once container) where
applicable. Azure's health route does not cross the container seam, so S4 was
not measured there.

Run: Protocol v1, fresh process per cell, randomised order seed 20261009,
pinning server 0,2,4 / k6 6, grid = S2 knee × {0.75, 1.0, 1.25, 1.5}, K3/K5
reps; 454 cells, 0 failed, 0 window errors (`REPORT_phaseB_vs_reviewgate.md`).
Knees: ciiceronee 2,560; vstorm 1,280; jhk 160; azure 2,560. Outcome: S1 fastest
and flattest; S2 ties S1 below capacity in all four; fair S4 ties S1/S2 below
capacity; S3 is the only app-dependent arm (slow on DB-heavy ciiceronee/jhk,
flat on light vstorm/azure); all arms collapse past ~1.25× knee. The earlier S4
inversion and the ciiceronee S3@2,560 289 ms collapse did not reproduce.

## 6. Timeline of direction changes

| Date | Change | Stated trigger |
|---|---|---|
| 2026-08-29 | Application-class question folded into RQ1; RQs renumbered (`cbb5f43`) | professor feedback: "per supervisor direction" (`result_draft_01.md:48`) |
| 2026-08-31 | Remove "dynamic framework wrappers" construct (`abb044a`) | not recorded |
| 2026-09-02 | Move RQ1/RQ2 from n=100 sample to full census (`d88ea76`) | not recorded |
| 2026-09-05 | Renumber RQ2=usage, RQ3=graph, RQ4=evolution (`99daa51`) | not recorded |
| 2026-09-06 | Candidate pool 5,009; census 402; freeze pilot (`6c0a76d`) | not recorded |
| 2026-09-13 | Replace 50% Python-byte filter with E1–E4 (`8715f12`) | not recorded |
| 2026-09-21 | Single-model qwen3:14b annotate run (`70742fe`, `a088155`) | not recorded |
| 2026-09-25 | Census refresh to 2,179; peer-review kit; RQ3 deep tail (`4ccbaa6`) | not recorded |
| 2026-09-28 | Retire LLM strategy census and 327 kit (`18f35b5`, `53b69fb`) | measured result: 56.4% agreement and defective evidence packs |
| 2026-09-28 | Pre-register census audit (`0ef237a`) | measured result (retirement) |
| 2026-10-02/04 | Pre-correction 960-cell run, then corrected E1 480-cell rerun (`ae8ece5`) | measured result: unequal work in the first run |
| 2026-10-09/10 | Tier-2 Protocol v1; fair build-once S4 re-run (`488d935`…`2e3b5bd`) | measured result: boot-age confound and per-request S4 artifact |
| 2026-10-12/15 | Pre-register and run C1–C4 construct experiment | not recorded (prereg file dated 2026-10-12) |
| 2026-10-16 | Integrate corrected 5-arm and Tier-2 replacement into paper (`acef13f`, `d760f86`) | measured result |
| 2026-10-27/28 | MSR audit; EASE27 draft and maintainability plan | not recorded |
| 2026-11-18/21 | 2×2 mechanism experiment (sync/async × inline/Depends) (`b18414d`, `4e84bef`) | not recorded |
| 2026-11-24 | Chain-depth fix-rerun kit (`d32f088`) | not recorded |
| 2026-12-03/04 | Grey-literature sourcing kit, amendments, 60-thread pilot (`de3f242`, `e1d277b`, `0bce5c2`) | not recorded |
| 2026-12-07 | Extractor v2 and v2.1 frozen (`1cbae26`, `e81a6c5`) | not recorded |

## 7. Draft results that depend on earlier, non-reproduced runs

- **27 ms vs 4 ms (ciiceronee S2 at 3,200 rps).** In the latest draft abstract
  and Finding 9 table. It comes from the Phase-A replacement grid;
  `Writeup_Final.md` §"Absolute numbers were not stable" says the replacement-
  grid figure "did not reproduce"; the later fair Tier-2 report gives S2 p95
  5 ms at the same rung. It is contradicted by the later run.
- **350 ms vs 1.4 ms (sync getter, Depends vs inline).** Finding 8, from the
  2×2 run with 10 reps per arm. The same draft's §3.9 says absolute numbers
  varied across sessions, a reconciliation run saturated both arms, and only
  within-session contrast is reported. It is an unstable absolute.
- **ReviewGate C2 gap (C2 sync p99 below C1/C3).** Finding 7, from the
  single C1–C4 run; p = 0.048 is the exact-permutation floor, no independent
  replication, and the threadpool-dispatch explanation is explicitly a
  hypothesis. It is exploratory, not established.

## 8. Latest draft sections

File `writeups/Writeup_EASE27.md`, branch `extractor-v2` (also
`new_direction`).

| Section | Status |
|---|---|
| Abstract | **contradicted** by the later non-reproduction of the 27 ms row |
| 1 Introduction | complete |
| 2 Background / related work | complete |
| 3.1–3.2 Pipeline and corpus | complete (E1–E4 funnel corrected) |
| 3.3 Classification | complete but uses v0.4; v0.5 re-run gives S1 518 / S3 286, so counts are contradicted |
| 3.4 Manual validation | complete (232/327); the 327 sample's provenance is contested by the audit pre-registration |
| 3.5–3.6 Benchmarks | complete; Tier-2 labelled preliminary |
| 3.7 Metrics | complete |
| 3.8 Maintainability | complete pilot only |
| 3.9 Validity | complete; discloses non-reproduction |
| 4.1 RQ1 | **contradicted** by v0.5 counts and by S3/S4 being provisional |
| 4.2 RQ2 | complete |
| 4.3 RQ3 | complete, but Findings 7–8 rest on the C2 single run and the unstable 2×2 absolute |
| 4.4 RQ4 | complete, but the 27 ms row is non-reproduced and the tier is preliminary |
| 4.5 / 5 Maintainability | complete pilot |
| 5 Discussion | partial (omits unresolved-graph and size-covariate detail per `EASE27_gap_audit.md`) |
| 6 Threats | partial (discloses some, not all, gaps) |
| 7 Conclusion | complete but leans on the contradicted 27 ms claim |

No explicit placeholder text was found.

## 9. Pre-registration status

**Thresholds/rules written before the data:**
- Census audit: `docs/audit_preregistration.md`, 2026-09-28. Frames, seeds,
  κ gate, Arm 1 stop threshold (≥4 misses), κ < 0.40 trigger. Explicit "no
  rating data existed".
- C1–C4 construct run: `analysis/syncasync/variants_c1c4/PREREGISTRATION_c1c4.md`,
  2026-10-12; predictions and gates before any cell.
- Maintainability: `docs/maintainability_analysis_plan.md`, 2026-10-28,
  "frozen before any full-corpus run".
- Execution-model study: `docs/prereg_execution_model.md` and six dated
  amendments, all recorded before valid measured cells (2026-09-29 amendments).
- Novelty protocol: `docs/novelty_detection_protocol.md`, adopted 2026-09-13,
  τ = 0.65, k stability rule.
- Grey-literature coding: `sourcing/AMENDMENTS.md` and frame hashes, 2026-12-04,
  before the 60-thread pilot coding.

**Not pre-registered, or pre-data status not recorded:**
- The retired LLM census: no pre-registration; retired on measured agreement.
- The 327-row peer-review gold rule ("agreement kept; disagreement → reviewer
  scan"): documented after the labels; no pre-registration date.
- The corrected Tier-1 10% practical margin and paired tests: defined in
  `analysis/syncasync/analyze.py` and `results/final_r2.json`; whether fixed
  before the run is not recorded.
- Tier-2 grid/qualifier: called "pre-registered" in
  `tier2_real_world_benchmark.md`, but no date or hash is recorded.
- The 2×2 follow-up: no pre-registration found.
