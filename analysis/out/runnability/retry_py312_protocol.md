# Protocol: re-run three 3.12-declared attempts on Python 3.12

Written before running. Scope is deliberately narrow.

## Population

The three rows in `analysis/out/runnability/restoration_results.jsonl` that
declare exact Python `3.12` but were executed on `3.11`:

| Repo | Cell | Declared | Executed | Prior result |
|---|---|---|---|---|
| `hneal055__MMB_Integration` | `D2_g1` | 3.12 | 3.11 | install ok, probe found no app/routes |
| `KFJG-Team1__gops` | `D2_g2` | 3.12 | 3.11 | install ok, probe found no app/routes |
| `adilsonsg__sigarp` | `D2_g2` | 3.12 | 3.11 | install ok, probe found no app/routes |

These are the only three such rows. Other rows with `>=3.12` run on 3.12,
3.13, or 3.15 satisfy their constraint and are out of scope.

## Rule

- Call `restore_run.attempt()` unchanged, with the corrected
  `PY["3.12"] = /home/zain_khan/.local/bin/python3.12`.
- Fresh venv and work copy per attempt; both deleted by `attempt()`.
- Same 20-minute install limit and same probe as R1. No new build flags, no
  code edits, no alternate app-discovery rules.
- One attempt at a time; honour the 2 GB available-RAM gate.
- Append results to `analysis/out/runnability/restoration_results_py312.jsonl`.
  The original `restoration_results.jsonl` is not modified.
- Recovery is `1` only if the install succeeds and the probe finds an app
  entry with at least one route.

## What this tests

Whether the three prior failures were caused by running under 3.11 instead of
the declared 3.12. It does not test any other failure mode and says nothing
about the other 56 failures.
