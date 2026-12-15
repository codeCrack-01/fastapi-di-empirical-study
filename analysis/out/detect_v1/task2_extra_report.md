# Task 2 extras — auth-term shares, router/app cut, 30-site sheet

Date: 2026-12-06
Status: **mechanical** — no human has checked any number here.
All files are under `analysis/out/detect_v1/`.

## 1. Auth-term denominator shares

`total_sites_with_term` is the number of alias-aware full sites whose provider
name contains the term. `missed_by_zift` is the subset the zift 0.2.1 rule does
not find. A site can contain more than one term.

File: `task2_term_shares.csv`.

| Term | Total sites | Missed by zift | Missed share |
|---|---:|---:|---:|
| user | 21,622 | 5,872 | 27.16% |
| auth | 3,834 | 1,765 | **46.04%** |
| permission | 2,200 | 796 | **36.18%** |
| admin | 6,892 | 1,869 | 27.12% |
| role | 2,487 | 591 | 23.76% |
| token | 1,060 | 387 | **36.51%** |
| security | 68 | 24 | 35.29% |
| scope | 1,216 | 476 | **39.14%** |
| **Union of all auth terms** | **38,086** | **11,231** | **29.49%** |

This union is the security-hook number: **29.49% of sites whose provider name
matches any auth term are missed by zift**.

## 2. Task 2 repeated excluding router/app-level

File: `task2_repeat_no_router_app.csv`.

| Universe | Alias-aware sites | Missed by zift | Missed share |
|---|---:|---:|---:|
| Alias-aware full (alias+router), all forms | 109,742 | 33,585 | **30.60%** |
| Same, excluding router-level and app-level | 105,794 | 29,637 | **28.01%** |

The earlier Task 2 comparison used the alias-only stage; it already excluded
router/app-level sites and gave 28.01%. Adding router/app-level sites raises the
missed share to 30.60%; removing them returns it to 28.01%.

## 3. Task 3 form breakdown of the missed sites

File: `task3_forms.csv`.

| Form | Sites | Handlers | Repos | Missed by zift | Share of zift misses |
|---|---:|---:|---:|---:|---:|
| default-param `Depends` | 76,175 | 51,377 | 1,000 | 27 | 0.08% |
| inline `Annotated` | 9,423 | 5,851 | 202 | 9,423 | 28.06% |
| alias-resolved `Annotated` | 19,743 | 11,223 | 227 | 19,743 | 58.79% |
| router-level `dependencies=` | 3,939 | 3,759 | 266 | 3,939 | 11.73% |
| app-level `dependencies=` | 9 | 8 | 2 | 9 | 0.03% |
| bare `Depends()` with class | 150 | 141 | 17 | 150 | 0.45% |
| `Security(...)` | 211 | 210 | 8 | 211 | 0.63% |
| unresolved/other | 92 | 91 | 64 | 83 | 0.25% |

The 28.01% (router/app-excluded) breakdown is: inline 9,423 + alias 19,743 +
bare 150 + security 211 + other 83 + default 27 = **29,637 missed sites**.
The full 30.60% adds router 3,939 + app 9.

## 4. 30 missed auth-term sites

File: `task2_missed_auth_sample30.csv`.
- 30 rows, seed 42, all missed by zift and all match at least one auth term.
- Forms in the sample: alias-resolved 13, inline Annotated 13, router-level 4.
- Columns include repo, file, line, handler, provider, form, source line, and
  `authorization_label`, which is **empty** for every row.
- The agent assigned no authorization label.

## 5. Why the two 28% figures differ

The 28% in the first Task 2 run is the alias-only comparison. The full
alias+router extractor adds 3,948 sites (3,939 router + 9 app), which are all
missed by zift, so the full-universe share becomes 30.60%. Excluding those
router/app-level sites returns the comparison to 28.01%. Both are correct for
their stated universe; do not mix them.
