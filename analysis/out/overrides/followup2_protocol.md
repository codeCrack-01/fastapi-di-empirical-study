# Follow-up 2 protocol: auto-revert forms, app scope, categories

Rules fixed before counting. Counts only; no decision rule and no
recommendation. Population, test-file rule, star bands, and override-site
definitions are those of `protocol.md` and `followup_protocol.md`.

## A. Auto-revert forms

In test files only, count a call site when `dependency_overrides` is the target:
- `*.setitem(...)`: the call's function attribute is `setitem` and its first
  argument is an `Attribute` with attribute name `dependency_overrides`.
- `*.setattr(...)`: attribute `setattr`, and either the first argument is that
  attribute, or any argument is a string literal whose value ends with
  `dependency_overrides`.
- `*.dict(...)` where the receiver chain ends in `patch` (`patch.dict`,
  `mock.patch.dict`, `unittest.mock.patch.dict`), and the first argument is
  that attribute or a string literal ending with `dependency_overrides`.

Report repos with at least one such site and total sites, per star band.

## B. App scope

For each repo with at least one override site in test files: does any test file
(including `conftest.py`) contain a call to `FastAPI`, `create_app`, or
`get_application` located inside a function body (nested inside a `def` or
`async def`)? Call name is the final attribute/name. Yes/no per repo, reported
per star band.

## C. Set, no reset

The 125 repos with at least one override site in test files and zero reset
sites in test files. Split by A (at least one auto-revert site, yes/no) and B
(app scope yes/no). Four cell counts.

## D. Provider category

Subscript keys of item assignments and `del` targets (test and non-test, as in
`followup_protocol.md`). Only plain names and attributes, using the final name
(identifier or attribute), case-insensitive patterns:

- auth: `current_user|current_active|active_user|authenticat|token|jwt|permission|role|scope|superuser|admin|verify|require_|api_key|oauth`
- db: `\bdb\b|session|database|engine|conn`
- other: no match.

Where both match, auth. Report site counts and distinct repo counts per
category, overall and per star band.

## E. Auth repos and test text

A repo is auth-category when it has at least one D auth site. In its test files,
yes when any string literal is exactly `Authorization`, or any string literal
starts with `/` and contains `login` or `token` (case-insensitive). Report
yes/no repo counts.
