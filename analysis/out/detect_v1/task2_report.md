# Task 2 — deployed scanner rules on the FastAPI corpus

Date: 2026-12-06
Extractor/reference commit: `e4acdbf` (+ working tree at run time)
Status: **mechanical** — no human has checked any number here.
Pass rule: frozen in `task2_passrule.md` before the run.

## Rules fetched

- **Zift 0.2.1** `py-fastapi-depends`:
  `https://docs.rs/crate/zift/0.2.1/source/rules/python/fastapi-depends.toml`
- **Zift 0.1.9** `py-fastapi-depends`:
  `https://docs.rs/crate/zift/0.1.9/source/rules/python/fastapi-depends.toml`
- Both extracted texts are **byte-identical**
  (`daf8ed5d8bf1db94b90b042f47b55b9a47a323ec7cd2e93e2dd2dec6eff16ff6`).
  The full text is in `task2_rule_text.md`; raw copies are
  `task2_zift_0.2.1.toml` and `task2_zift_0.1.9.toml`.
- Confirmed from the file: it matches a call named exactly `Depends` used as a
  typed or untyped parameter default. It matches only a bare identifier
  `Depends`, not `fastapi.Depends` or an import alias, and it does not require a
  FastAPI import.
- The shoulder.dev description was not used; per the direction, it is not a
  rule file.
- Baseline rule text is quoted in `task2_baseline_rule.md`.

### Execution note

The zift CLI was not installed. The exact tree-sitter query and predicate were
executed by a Python AST matcher that implements the same two alternatives:
typed/default parameter whose value is a call whose function is the bare
identifier `Depends`. The matcher passes all four embedded zift rule tests
(typed true, untyped true, string-default false, `Builder()` false). The baseline
sites come from the persisted v0.5 extractor reports; the alias-aware sites come
from the existing alias-aware pass.

## Coverage

- Production files scanned: **257,373 unique** v4 production files (257,375 hash rows; two duplicate path entries).
- Repositories: **2,179**.
- Parse failures: **0** (see `task2_failures.md`).
- Baseline v5 reports cover **257,209** of those files. **164** v4 production
  files have no v5 report entry (26 repos); they contain **9** zift sites. The
  baseline primary/secondary counts are therefore a lower bound by at most those
  files. The list is `task2_missing_v5_files.txt`. Zift and the alias-aware pass
  did scan all v4 production files.

## Results

| Rule | Sites | Handler-target sites | Handlers with ≥1 | Repos with ≥1 | Alias-aware sites | Missed sites | Missed share | Missed handlers | Missed handler share | Missed repos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| zift 0.2.1 `py-fastapi-depends` | 80,460 | 80,330 | 51,644 | 1,038 | 105,794 | 29,637 | **28.01%** | 15,311 | 22.92% | 244 |
| zift 0.1.9 (identical text) | 80,460 | 80,330 | 51,644 | 1,038 | 105,794 | 29,637 | **28.01%** | 15,311 | 22.92% | 244 |
| baseline primary (default-param only) | 80,367 | 80,237 | 51,581 | 1,036 | 105,794 | 29,621 | **28.00%** | 15,305 | 22.91% | 245 |
| baseline secondary (full, incl. Annotated) | 94,449 | 94,187 | 57,506 | 1,323 | 105,794 | 20,088 | **18.99%** | 9,560 | 14.31% | 1 |

The alias-aware side is 105,794 unique `(repo, handler, provider)` sites. The
join key is defined in `task2_comparison_definition.md`.

## Pass decision

The zift rule misses **28.01%** of alias-aware sites. The frozen threshold was
≥10.0%. **PASS: the deployed zift rule misses a material share.** The full
baseline rule also misses 18.99%, so the gap is not explained by the baseline's
own default-parameter scope alone.

## Missed sites by provider name

Fixed term list, frozen before the run:
`user, auth, permission, admin, role, token, security, scope`.

| Term | Zift missed sites mentioning term |
|---|---:|
| user | 5,727 |
| admin | 1,458 |
| auth | 1,305 |
| permission | 425 |
| role | 220 |
| scope | 167 |
| token | 107 |
| security | 24 |

A site can mention more than one term, so the column is not a partition.

## Router/app cut and auth-term denominators

See `task2_extra_report.md` for the full tables.

- Full alias+router universe: **33,585 / 109,742 = 30.60%** missed.
- Excluding router-level and app-level sites: **29,637 / 105,794 = 28.01%**
  missed. The original Task 2 comparison used the alias-only stage, so it was
  already the router/app-excluded figure.
- Union of auth terms (`user, auth, permission, admin, role, token, security,
  scope`): **11,231 / 38,086 = 29.49%** missed.
- `auth` alone: **1,765 / 3,834 = 46.04%** missed.
- 30 missed auth-term sites are in `task2_missed_auth_sample30.csv`; the
  authorization label is empty in every row.

## What this means

The zift rule is a default-parameter `Depends` matcher. It finds about 80k
sites, but the alias-aware extractor finds about 106k handler-target sites. The
roughly 30k missed sites are dominated by forms outside the rule's query:
`Annotated[..., Depends(...)]`, alias-resolved annotations, `Security(...)`,
router/app-level dependencies, and import-alias forms that the zift query does
not distinguish. This is a scope difference, not a parser failure.

The baseline primary rule lands within 93 sites of zift (80,367 vs 80,460), as
expected for the same default-parameter scope. The small difference is line-level
and nested-function coverage, not a different semantic target.

## Files

- `task2_passrule.md`
- `task2_rule_text.md`, `task2_zift_0.2.1.toml`, `task2_zift_0.1.9.toml`
- `task2_baseline_rule.md`
- `task2_comparison_definition.md`
- `task2_sites_zift_0.2.1.csv`, `task2_sites_zift_0.1.9.csv`
- `task2_sites_baseline_primary.csv`, `task2_sites_baseline_secondary.csv`
- `task2_summary.csv`, `task2_missed_terms.csv`
- `task2_metadata.json`, `task2_failures.md`, `task2_run.log`
- `task2_input_hashes.csv`, `task2_input_hash_summary.json` (written last)
- `task2_missing_v5_files.txt`

## Input hashes (written last)

- Mode: **every production file**.
- Files hashed: **257,375** (0 errors).
- Aggregate SHA-256: `e52721274aa373bb04b6e3bd15d46f6ed8be16ffce578ad388584b946feeaee9`.
- Elapsed: 2.04 s (filesystem cached; one spot-check matched `sha256sum`).
- Per-file hashes: `task2_input_hashes.csv`.
