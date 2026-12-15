# Task 4 — exposure, baseline vs alias-aware

Date: 2026-12-06
Status: **mechanical** — no human has checked any number or label here.
Pass rule: frozen in `task4_passrule.md` before the exposure table was assembled.

## Exposure

File: `task4_exposure.csv`. Denominators are the production route-handler
universe: **78,237 async handlers** and **125,833 all handlers**.

| Extractor | Reach | Async numerator / denominator | Async share | All numerator / denominator | All share |
|---|---|---:|---:|---:|---:|
| baseline | direct-only | 1,861 / 78,237 | 2.3787% | 3,986 / 125,833 | 3.1677% |
| baseline | transitive strict | 6,721 / 78,237 | 8.5906% | 16,017 / 125,833 | 12.7288% |
| alias-aware full (alias+router) | direct-only | 8,009 / 78,237 | 10.2368% | 16,456 / 125,833 | 13.0777% |
| alias-aware full (alias+router) | transitive strict | 13,663 / 78,237 | **17.4636%** | 29,049 / 125,833 | **23.0854%** |

Transitive strict is the primary figure; direct-only is the secondary figure.
“Alias-aware full” means the alias-aware + router/app extractor stage.

## Sample sheets

- `task4_sample_flagged_20.csv`: **20** async handlers flagged by transitive
  strict.
- `task4_sample_async_not_flagged_10.csv`: **10** async handlers not flagged.
- Seed **42**. All 30 rows have repo, file, line, handler, source snippet,
  direct dependencies, resolved chain, and chain nodes.
- `authorization_label` is present and **empty** in every row. The agent assigned
  no label.
- The unblinded source of truth is `analysis/out/rq1_confounds/transitive_blind_30_key.json`;
  the two Task 4 sheets are the blind split.

## Pass decision

- 20 + 10 rows: **PASS**.
- All rows async: **PASS**.
- Seed 42: **PASS**.
- Source snippet and non-empty chain in every row: **PASS**.
- Label column empty: **PASS**.

The sheets are ready for a human labeler. No human check has been performed.
