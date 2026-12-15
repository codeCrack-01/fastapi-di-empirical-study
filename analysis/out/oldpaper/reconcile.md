# Performance dataset reconciliation

Read from recorded outputs only. "not recorded" marks missing facts.

## 1. Datasets

| Dataset | Date | Hardware | App | Ladder | Cells | Reps | Archive path |
|---|---|---|---|---|---|---|---|
| 965-cell lab-PC run | 2026-11-23 | lab PC, Intel i7-14700, kernel 7.2.11 | ReviewGate-R | 200–1200 | 1,302 attempts; 965 successful (960 study + 5 drift); 337 failed | 6 flat / 12 graded / 8 saturated | `results_new/main/cells.csv`, `results_new/main/plan.json` |
| Corrected Tier-1 (box6) | 2026-10-04 | Vultr box6, 4 physical cores, kernel 5.15.0-198 | ReviewGate-R | 600–900 | 480 study + 5 drift; 0 failed | 12 | `analysis/syncasync/results/main/cells.csv` |
| 960-cell invalid run | 2026-10-02 | not recorded in cells (host columns absent) | ReviewGate-R | 200–1200 | 960 study + 5 drift = 965 rows; 0 failed | 6/12/8 | `analysis/syncasync/results_5arm_20261002_1653/cells.csv` |
| C1–C4 construct run | 2026-10-15 | Vultr box | ReviewGate-R | 700–1200 | 270 study + 5 drift = 275; 0 failed | K=5 | `analysis/syncasync/variants_c1c4/results_c1c4/analysis/c1c4_analysis.json` |
| Tier-2 Phase B | 2026-10-10 | Vultr voc-c-8c-16gb | ciiceronee, vstorm-co, johnsonhk88, azure-samples | each app's S2 knee × {0.75,1.0,1.25,1.5} | 454; 0 failed | K3/K5 | `analysis/tier2_transform/results/v2/REPORT_phaseB_vs_reviewgate.md` |
| 2×2 mechanism | 2026-11-21 | not recorded | ciiceronee `/simulations/active` | 2500, 3000, 3200 | 240 (8 arms × 3 rates × 10) | 10 | `experiment/results_2x2.tsv` (recorded in commit `2d1aa08`) |
| 2×2 real endpoint | 2026-11-21 | not recorded | ciiceronee | 3200 (nearest to 600/900; no 600/900) | 40 (4 arms × 10) | 10 | raw path not recorded; table in `writeups/Writeup_EASE27.md` Finding 8 |

## 2. Sync s2_depends vs s1_direct p99 (ms)

| Dataset | Rate | s1_direct | s2_depends | Reps |
|---|---:|---:|---:|---:|
| 965-cell lab-PC | 600 | 0.6054 | 0.9783 | 12 |
| 965-cell lab-PC | 900 | 1.4233 | 2.6951 | 12 |
| Corrected Tier-1 | 600 | 4.6132 | 7.8398 | 12 |
| Corrected Tier-1 | 900 | 9.3364 | 24.4005 | 12 |
| 960-cell invalid | 600 | 5.5849 | 10.4184 | 12 |
| 960-cell invalid | 900 | 11.8694 | 50.4715 | 12 |
| C1–C4 construct | 600/900 | not applicable (no s1/s2 arms) | — | — |
| Tier-2 (ciiceronee, nearest 3200/3840) | 3200/3840 | 4 / 9 | 27 / 239 | K3/K5 |
| 2×2 mechanism (nearest 2500/3000/3200) | 3200 | 5.0 | 4.0 | 10 |
| 2×2 real endpoint (nearest 3200; p99 not recorded; p95 shown) | 3200 | 1.4 (inline, p95) | 349.2 (Depends, p95) | 10 |

## 3. Which dataset each statement cites

- `results_consolidated.md` §5 cites `results/work_equiv/*.json` (current gate).
- §6 cites the corrected Tier-1 `results/main/cells.csv` and `results/final_r2.json`.
- §7 cites Tier-2 `results/v2/REPORT_phaseB_vs_reviewgate.md`.
- §9 lists the 960-cell run as withdrawn.
- The latest draft (`writeups/Writeup_EASE27.md`) cites: 480-cell corrected Tier-1 (Finding 6), C1–C4 270-cell construct run (Finding 7), the ciiceronee 2×2 (Finding 8), and the 454-cell Tier-2 (Finding 9). The 27 ms row in the abstract/Finding 9 is the Phase-A replacement grid, not the fair Tier-2.

**Corrected §6 labels.** The median table in §6 is labelled sync/async correctly, but the paired-test table headed "pattern_vs_baseline (async…)" actually lists the **sync** comparisons. Corrected:

| Comparison (sync) | Δ median (ms) | 95% CI | Verdict |
|---|---:|---|---|
| s2_depends vs s1 @600 | +3.5269 | [2.2439, 3.8921] | worse beyond margin |
| s2_depends vs s1 @900 | +15.4298 | [6.1394, 23.3373] | worse beyond margin |
| s3_middleware vs s1 @600 | +4.6801 | [3.1697, 5.2086] | worse beyond margin |
| s3_middleware vs s1 @900 | +19.6729 | [11.2056, 107.889] | worse beyond margin |
| s4_container vs s1 @600 | +0.10 | [−1.10, 0.35] | inconclusive |
| s4_container vs s1 @900 | −0.77 | [−2.57, 0.24] | inconclusive |
| s4_dishka vs s1 @600 | +15.6676 | [14.4048, 17.8107] | worse beyond margin |

Recorded async: s2 +0.553 [−0.536,1.140] @600 and +1.269 [−1.260,4.600] @900 (both inconclusive); s3 +3.466/+17.220; dishka +15.516/+27.907 (worse beyond margin). The recorded margin is 10% of the arm p99, not the S1 baseline.

## 4. H1–H3, exact wording and recomputed verdicts

Exact wording from `docs/experiment_proposal.md` §2.2, first committed 2026-09-13 (`8715f12`):

- **H1:** "under a DI-dominated workload (Mode A), mean per-request latency and CPU time differ across strategies, at the microsecond scale, with S1 fastest."
- **H2:** "under a realistic workload (Mode B), the strategy difference is smaller than the run-level measurement error — i.e. the resolver overhead is practically negligible relative to handler work."
- **H3:** "the throughput-saturation knee does not differ across strategies beyond run-to-run variability."

Recomputed from the correctly labelled corrected Tier-1 data (Mode B, real SQLite):

- **H1:** the corrected run is Mode B, not Mode A; no Mode-A dataset is recorded under this label. **Not tested / not recorded** by this dataset.
- **H2:** **not supported.** Sync s2, s3 and dishka exceed the 10% margin at 600 and 900; async s2 is inconclusive but async s3/dishka exceed. The differences are not smaller than the run-level error.
- **H3:** **not supported by the available knees.** Tier-1 has no per-arm knee. Tier-2 single-probe knees differ by arm in 3/4 apps (e.g. ciiceronee S1 5,120 vs S2 2,560 vs S4 1,280; vstorm 2,560 vs 1,280). Tier-1 H3 itself is not recorded.

## 5. Human review arms

- **Arm 1** (80 zero-DI repos): fed the false-negative audit / S1–S2 boundary; both raters, κ on 68 both-human rows.
- **Arm 2a** (23 candidate repos, exhaustive): fed the manual-DI rubric and a lower bound, not prevalence; single rater, no κ.
- **Arm 2b** (200 has-DI repos): fed S3/S4 prevalence; both raters, κ on 164 both-human rows.

The 327-row gold set is Arm 1 (80) + Arm 2b (200) = 280 returned kit rows, plus 47 added class-stratified rows. **Yes, it depends on Arm 1 and Arm 2b**; Arm 2a supplies the rubric used for Arm 2b coding but contributes no gold rows. The gold rule (agreement kept, disagreement adjudicated by the reviewer scan) is applied to those returned rows.
