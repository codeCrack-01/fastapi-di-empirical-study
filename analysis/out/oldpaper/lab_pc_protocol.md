# Protocol: RQ3 recomputation on the lab-PC dataset

Rules fixed before computation. The whole analysis is **exploratory**: the data
were already seen.

## Data

`results_new/main/cells.csv` (2026-11-23), lab PC, ReviewGate-R. Keep rows with
`failed = 0`, `is_drift = 0`; arms `s1_direct`, `s2_depends`, `s3_middleware`,
`s4_container`, `s4_dishka`; models sync/async. Pair by `rep` index within
(arm, model, rate). The recorded reps are 6 at 200–500, 12 at 600–900, 8 at
1000–1200; the requested "12 reps" exists only at 600–900. All rates are
reported with their actual rep count.

## Paired difference and CI

For each arm/model/rate: d_i = p99(arm)_i − p99(s1_direct)_i on matched reps.
Report the median d. 95% CI by the exact order-statistic: sort d, drop
k = floor((n − 1.96·sqrt(n))/2) values from each tail, CI = [d_(k), d_(n−1−k)]
(0-based). For n=6, k=0; n=8, k=1; n=12, k=2.

## Verdicts

For each of three margins: 10% of the S1 baseline median p99, 1 ms, 5 ms.
- worse beyond margin: median d > margin and CI lower bound > margin.
- better beyond margin: median d < −margin and CI upper bound < −margin.
- inconclusive otherwise.

## H1–H3

Use the exact wording first written 2026-09-13. H1 is Mode A; this dataset is
Mode B (real SQLite), so H1 is not testable here unless a Mode-A subset exists
(it does not in this file). H2 is Mode B. H3 needs knees; this dataset has a
fixed ladder and no knee search, so H3 is not testable here.

## Tier-2

`analysis/tier2_transform/results/v2/bench/<app>/raw.tsv`: p99 median per arm at
0.75×knee (below) and 1.0×knee (at), with n probes. Knees: ciiceronee 2560,
vstorm 1280, johnsonhk88 160, azure 2560.

## Human arms

`analysis/out/agreement_recompute.json`, Arm 1 and Arm 2b blocks: raw agreement,
matrix, per-rater margins, κ, AC1.
