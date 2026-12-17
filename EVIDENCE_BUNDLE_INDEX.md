# Evidence bundle index — FastAPI DI empirical study

## 1. Corpus and taxonomy

| Item | Path | Notes |
|---|---|---|
| Classifier source | `extractor/verdict.py`, `extractor/manual_di.py`, `extractor/manual_di_forms.py`, `extractor/models.py`, `extractor/config.py`, `extractor/di_vocab.py` | S1-S4 precedence: S4 > S2 > S3 > S1. 29 external DI libs. |
| External lib vocabulary | `extractor/verdict.py` (EXTERNAL_DI_LIBS) | Fixed list; ambiguous names require strict tokens. |
| v0.4 reports | `corpus/reports_v0.4/*.json` (2,179 files) | Historical directory label v0.4; internally schema 0.2 / extractor 0.2.1. |
| v0.5 reports | `corpus/reports_v0.5/*.json` (2,179 files) | Current outputs, schema 0.5 / extractor 0.5.0; tag `corpus-extractor-v0.5`. |
| Manifest | `corpus/manifest.json` | Accepted set, config, counts. |
| Exclusion log | `corpus/exclusion_log.json` | First-failing rule per repo. |
| Filter code | `corpus/filter.py`, `corpus/finder.py`, `corpus/settings.py` | E1-E4 rules. |
| Candidates | `corpus/candidates.json` | 5,000 candidates. |
| Summary (authoritative) | `docs/results_consolidated.md` | Compiled 2026-10-13. |
| Summary (older) | `docs/results.md` | RQ3 withdrawn. |
| Ecological groups | `docs/s1s4_c1c4_tables.md`, `analysis/out/s1s4_reviewgate_crosswalk.json` | 7 groups, v0.4->v0.5 transition. |
| Construct catalogue | `docs/construct_catalogue.md` | C1-C4 definitions. |
| Validation report | `docs/peer_review_results.md` | 327 rows, 232 both-human, per-class precision/recall. |
| Validation outputs | `analysis/out/s1s4_interrater_matrix.json`, `analysis/out/s1s4_kit_eval.json` | Aggregate stats only. |
| Per-repo labels | `review_results/merged/per_repo_labels.json` | 327 rows with Zain/Yahya/AST verdicts. |
| Validation scripts | `analysis/interrater_agreement.py`, `analysis/interrater_and_parser.py`, `analysis/evaluate_s1s4_reviewers.py` | Reproduces stats. |

## 2. Dependency graph

| Item | Path | Notes |
|---|---|---|
| Graph fields | `corpus/reports_v0.4/*.json` → `dependency_graph` | nodes, edges, max_depth, unresolved_depends. |
| Graph stats | `docs/results_consolidated.md` §3, `docs/results.md` §4 | 1,338 graphs, 62,200 function nodes, 88,198 edges. |
| Hub definition | Node with >=10 dependents across repos. Counts are dependent edges (call sites), not distinct repositories. |
| Sync/async prevalence | `docs/maintainability_feasibility.md` (lower bound) | Same-file resolution only: 7,630 sync, 3,005 async, 78,643 unresolved. |

## 3. Tier 1 controlled benchmarks

| Item | Path | Notes |
|---|---|---|
| Strategy cells | `analysis/syncasync/results/main/cells.csv` | 485 rows (480 study + 5 drift). |
| Strategy plan | `analysis/syncasync/results/main/plan.json` | Run plan. |
| Strategy analysis | `results/final_r2.json`, `analysis/syncasync/analyze.py` | Paired tests, CIs. |
| Strategy log | `results/run_main_r2.log` | Run log. |
| Work equivalence | `analysis/syncasync/results/work_equiv/*.json` | 10 arm-model pairs, checkouts=1. |
| Config hash (box) | `analysis/syncasync/box6_snapshot/results/config_hash.json` | SHA `04b60fe9...`. |
| Config hash (local) | `analysis/syncasync/results/config_hash_box_r2.json` | Same SHA `04b60fe9...`. |
| Config hash (measurement) | `analysis/syncasync/results/config_hash_MEASUREMENT_PHASE_r2.json` | Same SHA. |
| Local recompute | `3f916cd9ddca3491...` (from docs/results_consolidated.md §10) | Differs from box. |
| Environment | `analysis/syncasync/box6_snapshot/results/env_report.txt`, `analysis/syncasync/results/main/cells.csv` (host fields) | Python 3.12.15, FastAPI 0.141.1, Starlette 1.6.0, anyio 4.15.1, k6 v2.2.0. |
| C1-C4 cells | `study_c1_4/variants_c1c4/results_c1c4/main/cells.csv` | 275 rows (270 study + 5 drift). |
| C1-C4 analysis | `study_c1_4/variants_c1c4/results_c1c4/analysis/c1c4_analysis.json`, `docs/c1c4_construct_results.md` | |
| C1-C4 generator | `analysis/syncasync/variants_c1c4/gen_c1c4.py` | |
| 2x2 pinned results | **LOST** (raw file not preserved after instance destruction) | Summary: S2 sync median p95 349.2 ms (range 328.8-368.9), S1 sync 1.4 ms (1.0-2.2), S2 async 1.4 ms (1.1-2.8), S1 async 1.4 ms (1.0-2.0). 10 reps per arm, zero overlap between sync and async. |
| 2x2 unpinned results | **LOST** (raw file not preserved) | Summary: S2 sync median p95 352.1 ms (340.1-366.2), S1 sync 1.4 ms (1.0-2.0), S2 async 1.7 ms (1.1-2.4), S1 async 1.8 ms (1.0-3.1). 10 reps per arm. |

## 4. Tier 2 real-application benchmarks

| Item | Path | Notes |
|---|---|---|
| Report | `analysis/tier2_transform/results/v2/bench/<app>/report.md` | ciiceronee, vstorm-co, johnsonhk88, azure-samples. |
| Raw cells | `analysis/tier2_transform/results/v2/bench/<app>/raw.tsv` | Per-cell p50/p95/p99, fidelity, achieved rate. |
| Consolidated | `analysis/tier2_transform/results/v2/ALL_ARMS.md` | |
| Phase B vs ReviewGate | `analysis/tier2_transform/results/v2/REPORT_phaseB_vs_reviewgate.md` | |
| Decision brief | `docs/decision_brief.md` | |
| Replacement benchmark doc | `docs/tier2_real_world_replacement_benchmark.md` | |
| Patch scripts | `analysis/tier2_transform/variants/<app>/patch.py` | S1/S3/S4 patches. |
| Runner plan | `analysis/tier2_transform/runner/plan.json` | Endpoints, rates, env. |
| Parity checks | `analysis/tier2_transform/runner/parity.py` | Response-body equality. |
| K6 harness | `analysis/tier2_transform/runner/k6/harness_t2.js` | Open-loop, warmup/window/cooldown. |

## 5. Maintainability pilot

| Item | Path | Notes |
|---|---|---|
| Feasibility report | `docs/maintainability_feasibility.md` | 57-repo subset, radon 6.0.1. |
| Subsection draft | `docs/maintainability_subsection.md` | Methods/Results/Discussion/Threats. |
| Analysis plan (frozen) | `docs/maintainability_analysis_plan.md` | Preregistered plan. |
| Raw metrics | `/tmp/opencode/feasibility_results.json` (archived in `ciic_2x2_archive.tar.gz`) | 57 repos, cc, MI, internal imports, file counts. |
| Sample | `/tmp/opencode/sample.json` (archived) | 30 no-core, 27 has-core. |

## 6. Reproducibility and paper inventory

| Item | Path | Notes |
|---|---|---|
| Manuscript (markdown) | `Writeup_EASE27.md` | Updated with review fixes. |
| Manuscript (PDF, polished) | `Writeup.pdf` | 280K, Oct 28. Contains 20 TODOs. |
| Manuscript (PDF, corrected) | `Writeup_Final2.pdf` | Plain-text layout. |
| Audit (MSR vs actual) | `docs/EASE27_gap_audit.md` | 10 discrepancies, 8 omissions. |
| Gap audit | `docs/EASE27_gap_audit.md` | |
| Peer review results | `docs/peer_review_results.md` | 327 rows, per-class precision/recall. |
| Tier-2 report | `docs/tier2_real_world_replacement_benchmark.md` | |
| C1-C4 results | `docs/c1c4_construct_results.md` | |
| Strategy distribution | `analysis/out/strategy_distribution.md` | |
| Construct distribution | `analysis/out/construct_distribution.md` | |
| Tables | `paper/tables/*.tex`, `paper/tables/ALL_TABLES.md` | |
| Figures | `paper/figures/` | |
| References | `paper/references.bib` | Some entries marked unverified. |

## Unresolved items

1. **27 ms vs 349-352 ms discrepancy**: The original Tier-2 report says S2 p99 27 ms at 3,200 with fidelity 1.0. The 2x2 shows p95 349 ms. These cannot both be from the same conditions. The original number is likely from a different or faster instance. Not resolved.
2. **Tier-1 commit SHA**: Working-tree modifications, no commit. Config-hash discrepancy (box `04b60fe9...` vs local `3f916cd9...`).
3. **S3 prevalence**: 45 repos, but precision 0.368. Likely inflated. Not re-estimated.
4. **S4 prevalence**: 7 repos by classifier, but only 1 in gold set. Unvalidated.
5. **Sync/async prevalence**: Same-file resolution only (~12% coverage). Cross-file resolution not done.
6. **Tier-2 preliminary**: K3/K5 reps, min-max only, single box.
7. **Equivalence tests**: TOST not applied.
8. **References**: Several entries marked for verification.
9. **TODOs in polished PDF**: 20 remaining.
10. **Below-capacity replacement rows**: 0.75x and 1.0x rows not reported in manuscript.

## Archived files

`/tmp/opencode/ciic_2x2_archive.tar.gz` (5 KB) contains the pinned 2x2 results, runner scripts, pip lockfile, and summary. The instance has been destroyed.