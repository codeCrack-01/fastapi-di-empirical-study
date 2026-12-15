# Detect v1 — final report

Date: 2026-12-06
Status: mechanical; no human check.
Extractor commit: `e4acdbf` (+ working tree at run time). No extractor code was
modified. All numbers are mechanical.

## Task 2 — scanner replication

| Rule | Sites | Handlers ≥1 | Repos ≥1 | Missed alias-aware sites | Missed share |
|---|---:|---:|---:|---:|---:|
| zift 0.2.1 `py-fastapi-depends` | 80,460 | 51,644 | 1,038 | 29,637 / 105,794 | **28.01%** |
| zift 0.1.9 (text identical) | 80,460 | 51,644 | 1,038 | 29,637 / 105,794 | **28.01%** |
| baseline primary (default-param) | 80,367 | 51,581 | 1,036 | 29,621 / 105,794 | **28.00%** |
| baseline secondary (full incl. Annotated) | 94,449 | 57,506 | 1,323 | 20,088 / 105,794 | **18.99%** |

Pass rule: material miss ≥10% of alias-aware sites. **PASS** (28.01%).

Term denominator shares (alias-aware full): `auth` 46.04%, `permission` 36.18%,
`token` 36.51%, `scope` 39.14%, `security` 35.29%, `admin` 27.12%, `user`
27.16%, `role` 23.76%; union of all auth terms **29.49%** (11,231 / 38,086).

Router/app cut: full alias+router **30.60%** (33,585 / 109,742); excluding
router/app-level **28.01%** (29,637 / 105,794).

## Task 3 — declaration forms

| Form | Sites | Handlers | Repos | Missed by zift |
|---|---:|---:|---:|---:|
| default-param `Depends` | 76,175 | 51,377 | 1,000 | 27 |
| inline `Annotated` | 9,423 | 5,851 | 202 | 9,423 |
| alias-resolved `Annotated` | 19,743 | 11,223 | 227 | 19,743 |
| router-level | 3,939 | 3,759 | 266 | 3,939 |
| app-level | 9 | 8 | 2 | 9 |
| bare class | 150 | 141 | 17 | 150 |
| `Security` | 211 | 210 | 8 | 211 |
| unresolved/other | 92 | 91 | 64 | 83 |

`unresolved/other` is 0.08%, below the 5% bar. **Protocol deviation:** the
Task 3 pass rule was written after the first form table, not before the run.

## Task 4 — exposure

| Extractor | Reach | Async numerator / 78,237 | Async share | All numerator / 125,833 | All share |
|---|---|---:|---:|---:|---:|
| baseline | direct | 1,861 | 2.3787% | 3,986 | 3.1677% |
| baseline | transitive strict | 6,721 | 8.5906% | 16,017 | 12.7288% |
| alias-aware full | direct | 8,009 | 10.2368% | 16,456 | 13.0777% |
| alias-aware full | transitive strict | 13,663 | **17.4636%** | 29,049 | **23.0854%** |

Sample sheets: 20 flagged + 10 not flagged, seed 42, labels empty, source and
chain present. **PASS** on sheet construction.

## Task 1 v2 — runtime dependency tree

| App | Routes | Pairs | Baseline P/R | Alias P/R | Alias handler exact |
|---|---:|---:|---:|---:|---:|
| vstorm | 21 | 38 | 0.0000 / 0.0000 | 1.0000 / 0.3158 | 2/21 |
| azure | 22 | 62 | 0.0000 / 0.0000 | 1.0000 / 0.9831 | 21/22 |
| schniggie__openapi-anything | 19 | 51 | 1.0000 / 0.5429 | 1.0000 / 1.0000 | 19/19 |
| mishmaa__VerityAI | 2 | 0 | 0 / 0 | 0 / 0 | 2/2 |
| dhananjay8__fortinet-job-service | 0 | 0 | 0 / 0 | 0 / 0 | 0/0 |

Pooled over pairs: baseline P 1.0000 / R 0.1439; alias-aware **P 1.0000 / R
0.7955**. Average over apps: baseline P 0.2000 / R 0.1086; alias P 0.6000 / R
0.4598. Only **5 apps imported**, so the frozen rule requires the verdict
**Sanity check only**.

## Failures and skips

- Task 2: 164 v4 production files lack v5 baseline entries (9 zift sites);
  baseline counts are a lower bound by that amount.
- Task 3: pass rule written after the first table (protocol deviation).
- Task 1 v2: 20/30 sample installs failed or hit the 10-minute budget; 7/30
  imports failed; Ciiceronee and Johnson installs exceeded their budgets.
- Task 1 v2: fewer than 10 apps imported, so no validation claim.
- No extractor, corpus, or earlier output was modified.

## Files

All outputs are under `analysis/out/detect_v1/`. The full list is
`files_written.md`; Task 1 v2 hashes are in `task1_v2/manifest.json`.
