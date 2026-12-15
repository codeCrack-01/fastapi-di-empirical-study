# Tier-1 margin results: facts

Read from recorded outputs only. No new runs. "not recorded" marks missing
facts.

Source for all paired values: `analysis/syncasync/results/final_r2.json`
(`pattern_vs_baseline`), cells from `analysis/syncasync/results/main/cells.csv`.
The corrected Tier-1 run is 2026-10-04, ReviewGate-R, 480 study cells + 5 drift
refs, 12 reps per graded cell.

## 1. Cells in the published margin table

`docs/results_consolidated.md` §6 labels this table "async", but the numbers
(s2 +3.53/−, s3 +4.68/−, dishka +15.67) match the **sync** entries in
`final_r2.json`. The table's label is therefore wrong. The six requested cells,
as they appear in that table (sync values):

| Arm | Rate | Baseline p99 (S1) | Arm p99 | Delta | 95% CI | Reps | 10% margin |
|---|---:|---:|---:|---:|---|---:|---:|
| s2_depends | 600 | 4.6132 | 7.8398 | +3.5269 | [2.2439, 3.8921] | 12 | 0.7840 |
| s2_depends | 900 | 9.3364 | 24.4005 | +15.4298 | [6.1394, 23.3373] | 12 | 2.4400 |
| s3_middleware | 600 | 4.6132 | 9.2060 | +4.6801 | [3.1697, 5.2086] | 12 | 0.9206 |
| s3_middleware | 900 | 9.3364 | 29.1265 | +19.6729 | [11.2056, 107.8890] | 12 | 2.9126 |
| s4_dishka | 600 | 4.6132 | 20.6104 | +15.6676 | [14.4048, 17.8107] | 12 | 2.0610 |
| s4_dishka | 900 | 9.3364 | 30.6160 | +21.6274 | [19.6778, 23.2233] | 12 | 3.0616 |

Recorded **async** cells with the same names differ:

| Arm | Rate | Baseline p99 | Arm p99 | Delta | 95% CI | Reps | Margin | Verdict |
|---|---:|---:|---:|---:|---|---:|---:|---|
| s2_depends | 600 | 5.2842 | 5.8909 | +0.5530 | [−0.5359, 1.1402] | 12 | 0.5891 | inconclusive |
| s2_depends | 900 | 11.8819 | 12.6637 | +1.2685 | [−1.2595, 4.6001] | 12 | 1.2664 | inconclusive |
| s3_middleware | 600 | 5.2842 | 8.5318 | +3.4664 | [2.3317, 3.9050] | 12 | 0.8532 | worse beyond margin |
| s3_middleware | 900 | 11.8819 | 29.1022 | +17.2202 | [9.8376, 59.3901] | 12 | 2.9102 | worse beyond margin |
| s4_dishka | 600 | 5.2842 | 20.2686 | +15.5163 | [14.4488, 17.7265] | 12 | 2.0269 | worse beyond margin |
| s4_dishka | 900 | 11.8819 | 40.7991 | +27.9066 | [25.2347, 31.6484] | 12 | 4.0799 | worse beyond margin |

Margin values are recorded as `0.1 × a_median` (the arm p99), not `0.1 ×
b_median` (the S1 baseline): for s2 sync@600 the margin is 0.7840 = 0.1 × 7.8398,
while the baseline is 4.6132. The `margin_basis` string says "0.1 x baseline
7.84", which mislabels the arm as baseline. The verdicts are unchanged by using
10% of the true baseline (all deltas exceed either value).

## 2. First written date and result availability

The 10% relative margin first appears in `analysis/syncasync/analyze.py` in
commit `830aa7e` ("docs: Result Draft 02 with corrected RQ framing and analysis
fixes"), 2026-10-04 16:32 +0500. The corrected run had already produced
`cells.csv` at 2026-10-04 03:45 and was archived in `ae8ece5` at 10:46 the same
day. **Results were already known when the margin rule was written**; it was not
pre-registered.

## 3. Arm knees and rate position

No per-arm knee is recorded for the Tier-1 grid. `docs/experimental_design.md`
states only that "Every archived knee is ≥690". Tier-1 itself uses a fixed
ladder 600–900 and no knee search (`results/main/plan.json`). Therefore:

- 600 rps is below every archived knee (≥690) by the design statement.
- For 700, 800 and 900 the position relative to each arm's knee is
  **not recorded**.
- The arm-specific knee for each Tier-1 arm is **not recorded**.

| Arm | Rate 600 | 700 | 800 | 900 |
|---|---|---|---|---|
| s1_direct | below (knee not recorded, ≥690) | not recorded | not recorded | not recorded |
| s2_depends | below (knee not recorded, ≥690) | not recorded | not recorded | not recorded |
| s3_middleware | below (knee not recorded, ≥690) | not recorded | not recorded | not recorded |
| s4_container | below (knee not recorded, ≥690) | not recorded | not recorded | not recorded |
| s4_dishka | below (knee not recorded, ≥690) | not recorded | not recorded | not recorded |

## 4. Sync cells, same rule

The sync data exist and are the six rows in §1. All six are "meaningful: a is
worse beyond margin" under the recorded rule. (This is why the published table's
"async" label is inconsistent: those are the sync rows.)

## 5. App, dataset, and relation to the E1 clean rerun

App: ReviewGate-R, the controlled 12-route generated app. Dataset: the corrected
Tier-1 run, `analysis/syncasync/results/main/cells.csv`, 480 cells + 5 drift
refs, 2026-10-04, box6 (Vultr, 4 physical cores, kernel 5.15.0-198-generic).

No separate "E1 clean rerun" dataset is recorded under that name. If it means the
corrected 480-cell run, these margin results **are** that run. If it means the
earlier 960-cell run (`results_5arm_20261002_1653/cells.csv`, 2026-10-02), the
differences are: same app and box, but the earlier ladder was 200–1200 with 960
cells; that run was invalid because arms did unequal work (2 vs 1 DB lease on 6
auth routes). Version/hardware differences beyond the ladder and work fix are
**not recorded**.

## 6. Rates below the knee where an arm exceeds the margin

At 600 rps (below every archived knee, ≥690): sync s2, s3, s4_dishka exceed;
async s3 and s4_dishka exceed, async s2 is inconclusive. At 700–900 the
rate-to-knee position is not recorded, so no below-knee claim can be made there.

## 7. Chain-depth results with the same 10% rule

`chain_results/results_chain_depth_v2.tsv` (65 rows, 10 reps per available
cell) has depth 1/2/7, rates 600/900, sync/async. No 95% CI is recorded.
Using depth 1 as baseline and 10% of its median p99:

| Model | Rate | Depth | p99 | Baseline p99 | Delta | Margin | Verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| sync | 600 | 1 | 0.4575 | 0.4575 | 0 | 0.0457 | reference |
| sync | 600 | 2 | 0.4748 | 0.4575 | +0.0173 | 0.0457 | within margin |
| sync | 900 | 1 | 0.5978 | 0.5978 | 0 | 0.0598 | reference |
| sync | 900 | 2 | 0.7743 | 0.5978 | +0.1764 | 0.0598 | worse beyond margin |
| async | 900 | 2 | 0.5336 | not recorded | — | — | no depth-1 baseline |
| async | 900 | 7 | 0.6168 | 0.5336 (depth 2) | +0.0832 | 0.0534 | worse than depth 2 by the rule, but depth 2 is not the reference |

Async depth 1 and sync depth 7 are not in the recorded file. The H3 hypothesis in
`experiment_proposal.md` is about the saturation knee, not chain depth; the
chain-depth file is a separate follow-up, and its H3 mapping is not recorded.
