# Pattern 1 hand-check packet

Read `../01_pass_rules.md` first. Do not read the unblinded sheet until both
raters have finished.

## Files

- `pattern1_sheet_blinded.csv` — 30 rows for both raters. Columns up to
  `snippet` are the evidence. The decision columns are blank.
- `pattern1_candidates.csv` — all 100 enriched rows. For our checks only.
- `pattern1_sheet.csv` — the same 30 rows with route async flags. For
  adjudication only; do not give it to the raters first.

## What each row gives you

- `repo`: the repository name under `study_repos/corpus/`.
- `target`: the dependency function name.
- `file`: the file that defines the dependency.
- `route_file`, `route_line`: where the dependency is used.
- `snippet`: the dependency body.

The route body is not pasted in. Open `route_file` at `route_line` in the
repository to see whether the route is `async def` and whether the dependency
is reached through `Depends`, `Security`, or `Annotated`.

## Workflow

1. Rater 1 fills `rater1_decision` and `rater1_reason` for all 30 rows.
2. Rater 2 fills `rater2_decision` and `rater2_reason` independently.
3. Compare. For disagreements, a third person fills `adjudication`.
4. Send back the completed CSV. Do not edit the code or the extractor.

Use only `MATCH`, `NO MATCH`, or `UNCLEAR`.

## Decision reminder

Pattern 1 is structural: an `async def` route reaches a `def` dependency
through `Depends`/`Security`. The dependency does not have to be blocking or
expensive. A cheap sync dependency still costs the hop.

`NO MATCH` if the route is sync, the dependency is async, the dependency is
unused, or the use is only in a test, migration, CLI, or startup code.

`UNCLEAR` if the route registration or the dependency selection cannot be
determined from the snapshot.

## Time

About 2.5 hours for 30 rows with two people. If a row takes more than 5
minutes, mark it `UNCLEAR` and write why.
