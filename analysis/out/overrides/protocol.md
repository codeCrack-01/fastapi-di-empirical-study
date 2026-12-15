# Protocol: prevalence of `dependency_overrides` in tests

Written before counting. Counts only; no code is read or summarised beyond
matching the patterns below.

## Population

- The 2,179 corpus repos in `corpus/manifest.json` (accepted), clones under
  `study_repos/corpus/<owner>__<name>`.
- Files scanned: `.py` only.
- Skipped directories anywhere in the path: `venv`, `.venv`, `node_modules`,
  `site-packages`, `build`, `dist`.

## Definitions

- **Test file**: a `.py` file whose path has a directory named `test` or
  `tests`, or whose file name starts with `test_`, or ends with `_test.py`, or
  is `conftest.py`.
- **Dependency-overrides attribute**: an AST `Attribute` node whose attribute
  name is exactly `dependency_overrides`, on any receiver (for example
  `app.dependency_overrides`, `fastapi_app.dependency_overrides`). A bare
  `Name` with that identifier is not an attribute and is not matched.
- **Override site** (counted once per syntactic occurrence):
  1. item assignment: a target `x.dependency_overrides[k] = v` (including
     `+=` and annotated targets);
  2. whole assignment: a target `x.dependency_overrides = ...`;
  3. a call `x.dependency_overrides.update(...)`;
  4. a call `x.dependency_overrides.pop(...)`;
  5. a call `x.dependency_overrides.clear()`;
  6. a call `x.dependency_overrides.setdefault(...)`;
  7. `del x.dependency_overrides` or `del x.dependency_overrides[k]`.
- **Reset site** (subset of override sites): `.clear()`, whole assignment to
  an empty dict literal `{}` or to `dict()`, `.pop(...)`, and `del`.
- **Distinct provider keys** in test files: plain `Name` expressions used as
  the key in an item assignment, as the first argument of `.pop(...)`, or as
  the first argument of `.setdefault(...)`; distinct identifiers per repo.

Counting is per syntactic site. A statement containing two sites counts two.
Files that fail to parse are skipped and counted in the run log only.

## Star bands

From `stars_gh` in the manifest: **0**, **1-9**, **10+**.

## Per-repo CSV

`analysis/out/overrides/per_repo.csv` with columns:
`repo, stars_gh, has_test_files, n_test_files, override_sites_test,
override_sites_outside, reset_sites_test, distinct_key_names_test`.

## Summary

`analysis/out/overrides/prevalence.md`, overall and per star band:
repos with test files; repos with at least one override site in test files;
repos with at least three override sites in test files; total override sites in
test files and outside; repos with at least one override site in test files but
no reset site anywhere in test files.

## Decision rule (fixed before looking)

- **Go**: at least 200 repos with an override site in test files, with some
  repos in every star band.
- **Stop**: fewer than 80 such repos.
- **Discuss**: 80 to 199 such repos.

No recommendation beyond reporting the numbers against this rule.
