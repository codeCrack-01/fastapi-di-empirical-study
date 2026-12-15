# Reconciliation report

Date: 2026-12-06
Status: mechanical; no human check.
Read-only on the extractor, corpus, and earlier outputs. Writes only in
`analysis/out/detect_v1/recon_v1/`.

## 1. Pair counts

The old `Pairs` column counted **all dependency entries in each route's
`dependencies` list**, including duplicate provider names on the same route and
callable-class instances with an empty `__name__`. It is not the unique
`(route, provider)` denominator.

| App | Runtime list entries | Unique named pairs | Unique all-callable pairs | Stitched baseline reported / TP / FP / FN (named) | Alias reported / TP / FP / FN (named) |
|---|---:|---:|---:|---:|---:|
| azure | 62 | 59 | 59 | 0 / 0 / 0 / 59 | 58 / 58 / 0 / 1 |
| vstorm | 38 | 38 | 38 | 0 / 0 / 0 / 38 | 12 / 12 / 0 / 26 |
| schniggie__openapi-anything | 51 | 35 | 51 | 19 / 19 / 0 / 16 | 35 / 35 / 0 / 0 |
| mishmaa__VerityAI | 0 | 0 | 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| dhananjay8__fortinet-job-service | 0 | 0 | 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| **POOLED** | **151** | **132** | **148** | **19 / 19 / 0 / 113** | **105 / 105 / 0 / 27** |

- Named unique: stitched baseline recall **19/132 = 0.1439**; alias-aware
  **105/132 = 0.7955**. These match the earlier quoted figures.
- All callables: stitched baseline **19/148 = 0.1284**; alias-aware
  **105/148 = 0.7095**. The 16 added denominators are callable-class instances
  with empty `__name__` (schniggie's `HTTPBasic` entries).
- Azure's baseline line **0/59** uses 59 unique named pairs; the old `Pairs`
  column showed 62 because three duplicate list entries were counted.

## 2. Match key

Current key: **exact file path + final callable name**, per route. A stricter
line-level key is **not computable from stored data**:

- runtime dependency records have no provider line number;
- alias-aware rows carry the handler line, not the provider site line;
- baseline site rows have a call line, but there is no runtime line to join it
  to.

| Key | Status | Alias precision / recall | Stitched baseline precision / recall |
|---|---|---:|---:|
| file + final name (named pairs) | computed | 1.0000 / 0.7955 | 1.0000 / 0.1439 |
| file + final name (all callables) | computed | 1.0000 / 0.7095 | 1.0000 / 0.1284 |
| file + final name + provider line | **not computable** | — | — |

No stricter-key numbers were invented.

## 3. Zift gap

File: `zift_gap.json`.

- Zift line sites: 80,460.
- Zift handler-target sites: 80,330.
- Duplicate call sites collapsed: **130**.
- Inside the 105,794 alias-aware reference: **76,157**.
- Outside: **4,173**.

| Cause | Count |
|---|---:|
| non-handler context (zift matches a non-route function) | 3,663 |
| provider `<empty>` (bare `Depends()`; alias reference excludes it) | 399 |
| file not in alias reference | 109 |
| provider not in alias reference | 1 |
| handler not in alias reference | 1 |
| **Total** | **4,173** |

The 130 duplicates are separate from the 4,173: they are repeated
`(repo, file, context, provider)` call sites collapsed in the handler-target
count.

## 4. Import success

| Cohort | Attempted | Imported | Imported with ≥1 pair | Install timeout | Install error | Import failure | Import error classes |
|---|---:|---:|---:|---:|---:|---:|---|
| 30 sampled | 30 | 3 | 1 | 6 | 14 | 7 | ModuleNotFoundError 6; AttributeError 1 |
| 4 known | 4 | 2 | 2 | 2 | 0 | 0 | — |
| Nominal 34 | 34 | 5 | 3 | 8 | 14 | 7 | ModuleNotFoundError 6; AttributeError 1 |
| Distinct apps | 33 | 5 | 3 | 7 | 14 | 7 | ModuleNotFoundError 6; AttributeError 1 |

Import rates: **3/30 = 10.0%** for the nominal sample; **5/34 = 14.7%**
nominal; **5/33 = 15.2%** distinct. With ≥1 runtime pair: 1/30 = 3.3% sample;
3/34 = 8.8% nominal; 3/33 = 9.1% distinct.

Time budgets: sample install 600 s, import 120 s; ciiceronee/Azure install
1,800 s, Johnson 1,200 s; known-app import 1,800 s.

**Non-reconciliation:** the 30 sampled list includes Azure, which is also one of
the 4 known extras. The nominal 34 therefore contains Azure twice; there are
only 33 distinct apps. Azure is counted once in the “distinct apps” row.

## 5. Baseline label

Copies in `recon_v1/` rename the baseline columns to
`stitched_baseline_*` and carry the header:

`STITCHED BASELINE: v0.4 routes + v0.5 fields; not a clean baseline.`

Files: `per_app_stitched.csv`, `pooled_stitched.csv`,
`mismatches_stitched.csv`, `task1_apps_stitched.csv`,
`task1_mismatches_stitched.csv`. The original Task 1 files are unchanged. The
stitched baseline recall is not used as a headline.

## 6. Invisible share

File: `invisible_share.csv`.

- Alias-aware async exposed: **13,663** (matches Task 4).
- Stitched baseline async exposed: **6,721** (matches Task 4).
- Alias-aware but not baseline: **6,942**.
- Share of alias-aware exposed that is invisible to the stitched baseline:
  **6,942 / 13,663 = 50.81%**.
- Baseline not alias-aware: **0**. The baseline set is a strict subset of the
  alias-aware set.
- Overlap: **6,721**.

A first set scan used production files only and returned 13,656 alias-aware
(seven fewer). The final scan uses the same production + edge-referenced file
universe as Task 4 and matches 13,663. The 13,656 value is not used.

## 7. Sheet updates

- `task2_missed_auth_sample30_recon.csv`: copy of the 30-row auth sheet with a
  new empty `real_dependency_yes_no` column; existing cells unchanged.
- `alias_only_auth_cases.md`: 3 cases selected from 5,616 candidates with seed
  42 under the frozen rule; repo, file, line, provider, and snippet only.

## Did not reconcile

1. The old 132-pair denominator excludes 16 empty-name instance callables; the
   all-callable denominator is 148. Both are reported.
2. The old `Pairs` column is list entries, not unique pairs; Azure 62 vs 59.
3. The nominal 34-app import set contains Azure twice (sample + extra); distinct
   apps = 33.
4. A stricter line-level match key is not computable from stored data.
5. Azure's 0/59 baseline line uses named unique pairs; the old table's 62 is the
   list count.
