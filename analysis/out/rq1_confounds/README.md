# RQ1 confound pass

One final run: schema `rq1-confounds-1.0`, date `2026-12-04`, commit `aed63b6`.

## Baseline regression gate

The run aborts before writing headline tables if baseline invariants fail.
See `baseline_regression.json` for all checks and causes.

| File | Task |
|---|---|
| `baseline_regression.json` | Regression gate: lenient/strict >=99% baseline resolution and archived baseline checks |
| `task1_aliases.csv` | 1. aliases and no-argument Depends (separate alias-defined Annotated vs aliased imports) |
| `task1_alias_summary.csv` | 1. share of handlers with alias-declared dependencies |
| `task1_top_alias_names.csv` | 1. top alias names by handler uses |
| `task1_blind_20_handlers.csv` | 1. blind 20-handler source line + extracted collaborators |
| `task2_router_app.csv` | 2. router/app level dependencies (`calls_scanned`, `dependency_sites`) |
| `task3_weighting.csv` | 3. pooled, repo-level, bootstrap, top-10 removed |
| `task4_804_vs_1368.csv` | 4. no-native vs native group comparison (commit year from git log) |
| `task4_blind_40.csv` | 4. blind 40-repo source-line sheet |
| `task5_strata.csv` | 5. shares by size quartile |
| `task5_duplicates.csv` | 5. near-duplicate clusters |
| `task6_resolution.csv` | 6. edge origin × resolution mode × outcome |
| `task6_baseline_disagreements.csv` | 6. every baseline edge where lenient and strict disagree on sync/async |
| `task6_edge_check_100.csv` | 6. blind 100-edge sheet: all 28 genuine baseline disagreements + 72 agreements, seed 42 |
| `task6_edge_check_key.json` | 6. unblinded key for the 100-edge sheet (do not give to raters) |
| `task7_reconcile.csv` | 7. count definitions |
| `headline_before_after.csv` | before/after for every headline |
| `run_manifest.json` | provenance |

Baseline lenient and strict disagree on sync/async for 28 of 90,863 edges. The
requested 50/50 split cannot be built without padding, so the sheet contains all
28 disagreements plus 72 agreements; no rows were fabricated.

No hand labels are produced. Blind sheets are for human raters; keys are kept separate.
