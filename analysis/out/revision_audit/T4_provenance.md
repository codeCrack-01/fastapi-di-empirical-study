# T4 — Provenance of the reported numbers

Scope used here: every file that reports a repository-level number and is
either named `corpus_labels_v0.5.csv`, sits at the top of `analysis/out/` as a
report, or is one of the saved report directories `corpus/reports_v0.*`. If you
meant a different set of "saved reports", the table is additive — tell me which
files and I will extend it.

Commit column is the commit that introduced the number (`git log -S`), which for
these files is also the last commit that touched them.

## Numbers

| Number | Value | File | Commit |
|---|---:|---|---|
| Labelled repositories | 2179 | `analysis/out/corpus_labels_v0.5.csv` | `b18414d` |
| S1 label | 518 | `analysis/out/corpus_labels_v0.5.csv` | `b18414d` |
| S2 label | 1368 | `analysis/out/corpus_labels_v0.5.csv` | `b18414d` |
| S3 label | 286 | `analysis/out/corpus_labels_v0.5.csv` | `b18414d` |
| S4 label | 7 | `analysis/out/corpus_labels_v0.5.csv` | `b18414d` |
| S3 evidence rows | 2841 | `analysis/out/s3_evidence_v0.5.csv` | `1eb7223` |
| S3 evidence repositories | 286 | `analysis/out/s3_evidence_v0.5.csv` | `1eb7223` |
| S1 / S2 / S3 / S4 restated | 518 / 1368 / 286 / 7 | `DEVIATIONS.md` | `b18414d` |
| Census size | 2179 | `analysis/out/summary.md` | `4ccbaa6` |
| Reports loaded | 2179 | `analysis/out/summary.md` | `4ccbaa6` |
| Repos with ≥1 `Depends` | 1371 (62.9%) | `analysis/out/summary.md` | `4ccbaa6` |
| Repos with ≥1 `Security` | 104 (4.8%) | `analysis/out/summary.md` | `4ccbaa6` |
| Repos with ≥1 `Annotated` dependency | 384 (17.6%) | `analysis/out/summary.md` | `4ccbaa6` |
| Repos with ≥1 generator dependency | 759 (34.8%) | `analysis/out/summary.md` | `4ccbaa6` |
| Repos with non-FastAPI `Depends` source | 10 (0.5%) | `analysis/out/summary.md` | `4ccbaa6` |
| Zero-DI repos | 805 (36.9%) | `analysis/out/summary.md` | `4ccbaa6` |
| Graph-bearing repos (clean) | 1338 | `analysis/out/summary.md` | `4ccbaa6` |
| Junk nodes filtered | 2656 across 425 repos | `analysis/out/summary.md` | `4ccbaa6` |
| Accepted repositories | 2179 | `analysis/out/strategy_distribution.md` | `1eb7223` |
| S2 branch (a), ≥1 core construct | 1374 (63.1%) | `analysis/out/strategy_distribution.md` | `1eb7223` |
| S2 branch (b), app but no core construct | 793 (36.4%) | `analysis/out/strategy_distribution.md` | `1eb7223` |
| S2 ceiling | 2167 (99.4%) | `analysis/out/strategy_distribution.md` | `1eb7223` |
| S1 ceiling | 12 (0.6%) | `analysis/out/strategy_distribution.md` | `1eb7223` |
| Graph-bearing repositories | 1338 | `analysis/out/PHASE_2_REPORT.md` | `1eb7223` |
| Resolved edges | 90,863 | `analysis/out/PHASE_2_REPORT.md` | `1eb7223` |
| Unresolved arguments | 6,660 | `analysis/out/PHASE_2_REPORT.md` | `1eb7223` |
| Total edges | 97,523 | `analysis/out/PHASE_2_REPORT.md` | `1eb7223` |
| Resolution rate | 0.9317 | `analysis/out/PHASE_2_REPORT.md` | `1eb7223` |
| Repos with ≥1 synchronous target | 1,050 (78.5%) | `analysis/out/PHASE_2_REPORT.md` | `1eb7223` |
| Edge-weighted synchronous share | 0.6117 (55,582/90,863) | `analysis/out/PHASE_2_REPORT.md` | `1eb7223` |
| Blocking-flagged synchronous edges | 8,005 (14.4%) | `analysis/out/PHASE_2_REPORT.md` | `1eb7223` |
| S1–S4 restated | 518 / 1368 / 286 / 7, n=2179 | `analysis/out/methodology_confirm2.md` | **none — untracked** |
| S3 = 286, S4 = 7 restated | 286 / 7, n=2179 | `analysis/out/methodology_confirm.md` | **none — untracked** |

Commit subjects: `b18414d` "Add route-reachability analysis, 2x2 experiment
harness, classifier repair, 100-target sample, codebook" (2026-11-18);
`4ccbaa6` "Census refresh to 2,179-repo E1-E4 gate + peer-review kit release +
RQ3 deep-tail" (2026-09-25); `1eb7223` "Commit study work before sourcing pilot"
(2026-12-03).

## Files with no commit at all

These carry numbers that appear in the table above or feed it, and none of them
is in git (`git ls-files` returns nothing):

| Path | Contents | Status |
|---|---|---|
| `corpus/reports_v0.5/` | 2,179 per-repo report JSONs, the sole input to `corpus_labels_v0.5.csv` | untracked |
| `corpus/reports_v0.4/` | 2,179 per-repo report JSONs | untracked |
| `corpus/reports_v0.3/` | 2,179 per-repo report JSONs | untracked |
| `corpus/reports/` | 3,587 per-repo report JSONs | untracked (and `.gitignore`d) |
| `study_repos/corpus/` | 3,584 cloned repositories | untracked (and `.gitignore`d) |
| `analysis/out/methodology_confirm.md`, `methodology_confirm2.md`, `methodology_facts.md` | the restatements above | untracked |
| `analysis/out/rq1_rq2_data_request.md` | cites the v0.5 labels and reports | untracked |

Practical consequence: the committed label file can be read, but it cannot be
regenerated from the repository as committed. The 2,179 input reports exist only
in the working tree. `analysis/gen_labels.py` reads `corpus/reports_v0.5` and
writes `analysis/out/corpus_labels_v0.5.csv`, so the pipeline is reproducible
only on a machine that still has those directories.

## Version-label disagreements

Checked by reading `schema_version` and `extractor_version` inside every report
JSON, then comparing with the directory name.

| Location | Directory says | Internal label | Verdict |
|---|---|---|---|
| `corpus/reports_v0.5/` (2,179 files) | v0.5 | schema 0.5, extractor 0.5.0 (all 2,179) | agrees |
| `corpus/reports_v0.3/` (2,179 files) | v0.3 | schema 0.3, extractor 0.3.0 (all 2,179) | agrees |
| `corpus/reports_v0.4/` (2,179 files) | v0.4 | **schema 0.2, extractor 0.2.1** (all 2,179) | **disagrees** |
| `extractor/config.py` | n/a | `SCHEMA_VERSION = "0.2"`, `EXTRACTOR_VERSION = "0.2.1"` | **disagrees with every v0.5 output** |

The `reports_v0.4/` directory is not a v0.4 run. Its 2,179 files carry the
0.2.1 labels, and they are not byte-identical to `corpus/reports/` (which is
2,179 of 0.2.1 plus 3 of 0.2.0 plus the wider 3,584 set), so it is a distinct
0.2.1 pass that was filed under a v0.4 name.

The second row is the one that matters for the paper. The checked-in extractor
declares itself 0.2.1 while the active labels, S3 evidence and strategy table
are all v0.5. Whatever produced v0.5 is not the code in `extractor/`, so no
v0.5 number in `analysis/out/` can be regenerated from the current tree even if
the reports were committed.

## Numbers that do not agree with each other

Surfacing these because they are all cited as the S2 figure and differ:

| Statement | Value | Source |
|---|---:|---|
| Repos with ≥1 core construct (`Depends`) | 1371 (62.9%) | `summary.md` |
| S2 branch (a), ≥1 core construct (C1–C3) | 1374 (63.1%) | `strategy_distribution.md` |
| S2 label after precedence | 1368 | `corpus_labels_v0.5.csv` |

1371, 1374 and 1368 are three different quantities being described almost the
same way. The label count (1368) is the only one of the three that is the
classifier output; the other two are ceilings computed from construct counts.
They should not be used interchangeably in prose.
