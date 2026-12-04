# Task 4 - no-native vs FastAPI-native DI

Groups follow the v0.5 labels: `S1`+`S3` (no native DI) vs `S2` (native DI).

| group | repos | handlers median [IQR] | prod files median [IQR] | stars median [IQR] | last commit year | tests present | inline session/client | module singleton | app.state |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| no_fastapi_native_di_S1_S3 | 804 | 11.0 [24.0] | 30.0 [55.0] | 0.0 [1.0] | 2026 | 73.01% | 13.81% | 24.88% | 14.68% |
| fastapi_native_di_S2 | 1368 | 32.0 [60.0] | 57.0 [101.0] | 0.0 [1.0] | 2026 | 86.40% | 25.15% | 49.56% | 20.18% |

Commit year is the last commit date from `git log -1 --format=%cs` in the pinned clone, not `manifest.pushed_at`.

## 40-repo blind sheet

- Rows: 81 evidence lines across 40 repositories.
- Selection: 10 repositories from each production-file quartile of the no-native group (S1+S3), seed 42.
- Each row has one source line, its file/line, and a signal tag; no group label or expected answer is shown.
- Signals: `fallback_keyword` 25, `inline_constructor` 8, `module_singleton` 48.

The sheet is `task4_blind_40.csv`; it is for hand review of whether the S1/S3 split is visible in source.
