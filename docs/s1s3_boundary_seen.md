# What the parser "sees" at the S3/S1 branch

Answer to: *before the parser says S3 or S1, what does it actually see?*
Re-runnable: `analysis/inspect_s1s3_boundary.py` →
`analysis/out/s1s3_boundary_seen.csv` (803 rows). Frozen reports, no re-parse.

## The branch

`verdict.classify()` is a short-circuit. S1 is reached only after S4, S2 and S3
all fail, so by that point the **only** evidence it examines is
`manual_di_kinds(files)` (`verdict.py:148-157,186-199`), which draws from
production files only:

| kind | source | → | status |
|---|---|---|---|
| `ambient_state_provider` | a provider fn whose param is annotated `Request`/`WebSocket`/`HTTPConnection`, and which is **called somewhere** (liveness gate) | **S3** | the only live trigger |
| `local_di_alias` | a `Depends`/`Security` alias imported from a **local** module | **S3** | **never fires** |
| `callable_class_dependency` | a locally defined class passed to `Depends(...)` (esp. with `__call__`) | **dropped** (`CALLABLE_CLASS_IS_S3 = False`) → falls to **S1** | detected, discarded |

So the parser's whole "manual DI" vocabulary is those three shapes.

## What is actually in the corpus (v0.4, n = 2,179)

- `manual_di_sites` across all non-test files: **only `callable_class_dependency` — 4 sites in 3 repos**.
- `local_di_alias`: **0 occurrences anywhere** (dead branch).
- `ambient_state_provider`: **489 sites across 384 repos**.

Repositories reaching the S3/S1 branch: **803** → **758 S1**, **45 S3**.

- **All 45 S3 are `ambient_state_provider`-only** (`local_di_alias` 0, containers 0).
- **All 758 S1 have literally zero recognized evidence** at the branch: no
  `manual_di_sites`, no `ambient_state_providers`, no container libs.
- The 3 `callable_class_dependency` repos all carry core constructs
  (`core = 2, 2, 66`) → they are **S2**, so the discard ruling never flips a
  branch repo in this corpus either.

## Consequence

At this stage the parser does not evaluate "does this repo inject
dependencies?"; it evaluates **"does this repo match one specific shape — a
request-annotated provider function that is called?"** Everything else is S1 by
default. Therefore:

- **S1 is the parser's null result, not a measurement of "no DI".** A repo that
  hand-wires in any shape outside that one pattern (factory closures, a global
  registry, plain object params, reading `app.state` without a `Request`-typed
  parameter, `Depends` on a repo-local function — which is deliberately *not*
  flagged) is S1.
- **S1 cannot be bounded or validated by the code parser**, which is exactly the
  problem Arm 1 exists to detect: the humans found DI (and 12 unassessable repos)
  among rows the parser called S1.

This is the evidence behind the Arm-1 STOP, and it is independent of any
precedence-ordering question.
