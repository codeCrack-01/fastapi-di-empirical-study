# Reconciliation pass rule — frozen before the reconciliation run

Date: 2026-12-06
Status: written before any reconciliation result table, zift-gap count, import
table, invisible-share set, or alias-only case was inspected in this task.
All numbers are mechanical; no human check.
Read-only on the extractor, corpus, and earlier outputs. Writes only under
`analysis/out/detect_v1/recon_v1/`.

## Item 5 — baseline label

The Task 1 baseline is a **stitched baseline (v0.4 routes + v0.5 fields)**. It
is not a clean baseline. In every reconciliation copy of a Task 1 output:

- rename `baseline_*` columns to `stitched_baseline_*`;
- add a header line: `STITCHED BASELINE: v0.4 routes + v0.5 fields; not a clean baseline.`
- keep the original files untouched;
- do not use its recall as a headline.

## Item 6 — invisible share

Definition fixed before computing the sets:

- **Alias-aware exposed set:** async production route handlers for which the
  alias-aware full (alias+router) extractor reaches at least one sync provider,
  transitive strict, depth ≤12.
- **Baseline exposed set:** the same definition, using the baseline handler
  records and graph.
- **Invisible set:** alias-aware exposed minus baseline exposed.
- Report the alias-aware count, baseline count, invisible count, invisible
  share of alias-aware, and the overlap. If baseline has any handler not in the
  alias-aware set, report that too.
- The expected totals are 13,663 alias-aware and 6,721 baseline; the check is
  whether the recomputed sets match those counts.

## Item 7a — auth sheet copy

Copy `task2_missed_auth_sample30.csv` to
`recon_v1/task2_missed_auth_sample30_recon.csv` and append one empty column
named `real_dependency_yes_no`. Do not alter any existing cell.

## Item 7b — alias-only authorization cases

Selection rule fixed before looking at candidates:

- Candidate route: a production route handler with at least one
  `alias_annotated` site whose provider name contains an auth term from the
  frozen list `user, auth, permission, admin, role, token, security, scope`.
- The zift matcher must not see that alias site (`seen_zift = no`).
- The handler's authorization-style providers must be **only** alias-resolved
  sites: no direct `Depends`, `Security`, router/app-level, or other form whose
  provider also contains an auth term.
- Sort candidates by `(repo, file, handler, provider)`.
- Seed 42; use `random.Random(42).shuffle` on the sorted list; take up to 3.
- For each selected case write repo, file, handler line, provider, and one
  source snippet line in `alias_only_auth_cases.md`.
- Do not interpret the cases.

## Item 2 — stricter key

The stricter key is attempted only from stored data. If provider line numbers or
per-provider site identities are absent on the extractor side, say so and do not
invent them.

## Item 1 — pair counts

`Pairs` in the old table is the sum of the lengths of each route's
`dependencies` list. The reconciliation reports both that list count and the
unique `(route, provider)` pair count, and recomputes pooled P/R from the table.

## Item 3 — zift gap

The zift gap is decomposed mechanically into: duplicate call sites collapsed by
handler-target deduplication, non-handler contexts, provider-name exclusions
(`<empty>`), handler/file key misses, and other. No interpretation.
