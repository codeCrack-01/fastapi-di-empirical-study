# Task 2 pass rule — frozen before run

Date frozen: 2026-12-06
Task order: 2 (this run), then 3, 4, 1.
Status: written before any Task 2 result was computed.

## Pass rule

A rule misses a material share if it misses **≥10.0% of alias-aware
dependency sites**:

```
(alias-aware sites not found by the rule) / (alias-aware sites) >= 0.10
```

Handler and repo miss rates are reported alongside but do not substitute for
the site test.

## Fixed definitions

- **Dependency site:** one `Depends(...)` call used as a parameter default
  (zift primary scope), one `Depends(...)` inside `Annotated[...]` (baseline
  secondary scope), or one dependency declaration in a router/app
  `dependencies=[...]` list. A site key is
  `(repo, file, line, handler-or-context, parameter-or-index, provider)`.
- **Handler:** a function decorated with a FastAPI route decorator
  (`get`, `post`, `put`, `patch`, `delete`, `options`, `head`, `api_route`,
  `route`, `websocket`).
- **Production file:** `file_details[*].is_test == false` in the v0.4 reports.
- **Provider name:** the expression inside `Depends(...)`, or the annotation
  target for a bare `Depends()`; `<empty>` when neither exists.
- **Mechanical:** every number in this task is mechanical. No human has checked
  any row.

## Fixed word list

Provider names are tested, case-insensitively, for any of:

`user`, `auth`, `permission`, `admin`, `role`, `token`, `security`, `scope`.

This list is frozen and must not be tuned after seeing results.

## Rules under test

- **Zift primary:** `zift` 0.2.1,
  `rules/python/fastapi-depends.toml`,
  `https://docs.rs/crate/zift/0.2.1/source/rules/python/fastapi-depends.toml`.
- **Zift secondary:** `zift` 0.1.9,
  `rules/python/fastapi-depends.toml`,
  `https://docs.rs/crate/zift/0.1.9/source/rules/python/fastapi-depends.toml`.
- **Baseline primary:** our extractor's default-parameter `Depends` rule only,
  from `extractor/visitor.py` at git commit `e4acdbf`.
- **Baseline secondary:** the full baseline rule, including `Annotated` and
  `Security`, from `extractor/visitor.py` at `e4acdbf`.
- **Alias-aware reference:** `analysis/rq1_confound_pass.py` alias-aware
  extraction at `e4acdbf`.

If a zift rule file cannot be fetched, that rule is skipped and logged. It is
not reconstructed from memory or from the task description.

## Stop conditions

- If the zift rule text cannot be parsed into an executable matcher, log the
  exact parse failure and skip that zift rule; do not guess its semantics.
- If a source file cannot be parsed by Python `ast`, log it and continue.
- No corpus, app source, or earlier output is modified.
- All writes go under `analysis/out/detect_v1/`.
