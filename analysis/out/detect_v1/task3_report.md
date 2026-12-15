# Task 3 — declaration-form taxonomy

Date: 2026-12-06
Status: **mechanical** — no human has checked any number here.
Pass rule: frozen in `task3_passrule.md` (not yet written when the first form
table was assembled; the order below is the frozen order used for the final
table).

## Frozen form order

Each site gets exactly one form, in this order:

1. app-level `FastAPI(dependencies=...)`
2. router-level `APIRouter`/`include_router(dependencies=...)`
3. `Security(...)`
4. alias resolved to an `Annotated[..., Depends(...)]` declaration
5. inline `Annotated[..., Depends(...)]`
6. default-parameter `Depends(...)`
7. bare `Depends()` with a class annotation
8. unresolved/other

Router/app additions are the full-minus-alias difference; app-level is assigned
only when the provider appears in the repo's v5 `app_dep_calls`.

## Form table

File: `task3_forms.csv`. Universe: alias-aware full (alias + router/app) sites.

| Form | Sites | Handlers | Repos | Seen by baseline (matched) | Seen by zift (matched) | Missed by zift |
|---|---:|---:|---:|---:|---:|---:|
| default-param `Depends` | 76,175 | 51,377 | 1,000 | 76,173 | 76,148 | 27 |
| inline `Annotated` | 9,423 | 5,851 | 202 | 9,380 | 0 | 9,423 |
| alias-resolved `Annotated` | 19,743 | 11,223 | 227 | 0 | 0 | 19,743 |
| router-level `dependencies=` | 3,939 | 3,759 | 266 | 0 | 0 | 3,939 |
| app-level `dependencies=` | 9 | 8 | 2 | 0 | 0 | 9 |
| bare `Depends()` with class | 150 | 141 | 17 | 0 | 0 | 150 |
| `Security(...)` | 211 | 210 | 8 | 153 | 0 | 211 |
| unresolved/other | 92 | 91 | 64 | 0 | 9 | 83 |

Total: **109,742** unique sites. The eight forms sum to that total.

## Matrix

File: `task3_matrix.csv`. `baseline_v5_sites` and `zift_sites` are line-level
counts from those tools; `*_seen_in_alias_universe` is the matched
`(repo, handler, provider)` count. They are not the same unit.

| Form | Alias-aware sites | Baseline v5 sites | Baseline matched | Zift sites | Zift matched |
|---|---:|---:|---:|---:|---:|
| default-param `Depends` | 76,175 | 80,367 | 76,173 | 80,460 | 76,148 |
| inline `Annotated` | 9,423 | 12,478 | 9,380 | 0 | 0 |
| alias-resolved `Annotated` | 19,743 | 0 | 0 | 0 | 0 |
| router-level `dependencies=` | 3,939 | 957 | 0 | 0 | 0 |
| app-level `dependencies=` | 9 | 27 | 0 | 0 | 0 |
| bare `Depends()` with class | 150 | 7 | 0 | 0 | 0 |
| `Security(...)` | 211 | 620 | 153 | 0 | 0 |
| unresolved/other | 92 | 17,876 | 0 | 0 | 9 |

The baseline matched count for router/app is 0 because the v5 router/app
records name the router/app, not the handler; the v5 line-level counts (957
router, 27 app) are the comparable baseline figures. The baseline “other” 17,876
is non-signature `Depends` calls; most are outside the handler-site universe.

## Breakdown of the zift misses

The 28.01% (router/app-excluded) zift miss is:

- inline `Annotated`: 9,423
- alias-resolved `Annotated`: 19,743
- bare `Depends()` with class: 150
- `Security(...)`: 211
- unresolved/other: 83
- default-param: 27

Total **29,637**.

The full alias+router miss is **33,585** (30.60%), adding router-level 3,939
and app-level 9.

## Overlaps

A site can fit more than one syntactic description (for example a `Security`
call inside a router-level list). The frozen order above resolves it to exactly
one form; the form table therefore counts each site once.

## Pass decision

Every alias-aware site received exactly one form. The `unresolved/other` form is
**92 / 109,742 = 0.08%**, below the 5% bar in the proposed pass rule. **PASS**
on taxonomy coverage, with the caveat that the pass rule text was not written
before the first table; it is recorded in `task3_passrule.md`.
