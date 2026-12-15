# Step 3: dependency-form ladder on v2.1 records

Source: `records_v21_primary.jsonl.gz` and `records_v21_sensitivity.jsonl.gz`, produced by `frozen_run/dump_records.py` from extractor `v2_1_extract.py` (tag `extractor-v2.1-frozen`, hashes in `frozen_v21.json`). No extractor change in this step. No stitched v0.4/v0.5 data.

Primary: 127,318 handlers. Sensitivity: 127,887 handlers.

## Run counts

| Run | Repos with >=1 handler | Handlers | Async | Sync | Edges | Zero-dependency | Async-sync | Async-sync share |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v2.1 primary | 2,157 | 127,318 | 78,932 | 48,386 | 175,993 | 44.0417% | 17,282 | 21.8948% |
| v2.1 sensitivity | 2,173 | 127,887 | 79,261 | 48,626 | 176,318 | 44.1820% | 17,335 | 21.8708% |
| frozen v2 primary | 2,157 | 127,322 | 78,910 | 48,412 | 175,991 | 44.0442% | 17,281 | 21.8996% |
| frozen v2 sensitivity | 2,173 | 127,891 | 79,239 | 48,652 | 176,316 | 44.1845% | 17,334 | 21.8756% |

v2.1 against the frozen v2 run, same filters:

| Measure | Primary | Sensitivity |
|---|---:|---:|
| Handlers | 127,318 vs 127,322 (-4) | 127,887 vs 127,891 (-4) |
| Async handlers | 78,932 vs 78,910 (+22) | 79,261 vs 79,239 (+22) |
| Dependency edges | 175,993 vs 175,991 (+2) | 176,318 vs 176,316 (+2) |
| Async-sync handlers | 17,282 vs 17,281 (+1) | 17,335 vs 17,334 (+1) |
| `no_route_object` records | 0 vs 102 | 0 vs 104 |

Records dumped: primary 127,318 records, sensitivity 127,887 records. Dump times 533.87 s and 536.24 s.

## Cumulative ladder: primary

| Rung | Form added | Handlers with >=1 dep | Zero-dependency share | Edges seen | Direct edges | Async exposed | Async exposed share |
|---|---|---:|---:|---:|---:|---:|---:|
| L0 | bare `Depends(...)`/`Security(...)` parameter default | 48,847 | 61.6339% | 70,123 | 70,123 | 10,375 | 13.1442% |
| L1 | inline `Annotated[..., Depends(...)]` + module-qualified defaults | 57,925 | 54.5037% | 88,233 | 88,233 | 11,755 | 14.8926% |
| L2 | alias `Annotated` | 67,412 | 47.0523% | 104,755 | 104,755 | 14,359 | 18.1916% |
| L3 | route decorator and `add_api_route` dependencies | 69,376 | 45.5097% | 108,890 | 108,890 | 14,810 | 18.7630% |
| L4 | `APIRouter` / `include_router` / `FastAPI` dependencies | 71,304 | 43.9954% | 115,500 | 108,890 | 15,227 | 19.2913% |
| L5 | sub-dependencies (transitive) = full v2.1 | 71,304 | 43.9954% | 177,612 | 108,890 | 17,291 | 21.9062% |

## Cumulative ladder: sensitivity

| Rung | Form added | Handlers with >=1 dep | Zero-dependency share | Edges seen | Direct edges | Async exposed | Async exposed share |
|---|---|---:|---:|---:|---:|---:|---:|
| L0 | bare `Depends(...)`/`Security(...)` parameter default | 48,903 | 61.7608% | 70,175 | 70,175 | 10,378 | 13.0935% |
| L1 | inline `Annotated[..., Depends(...)]` + module-qualified defaults | 57,989 | 54.6561% | 88,271 | 88,271 | 11,767 | 14.8459% |
| L2 | alias `Annotated` | 67,546 | 47.1831% | 104,938 | 104,938 | 14,408 | 18.1779% |
| L3 | route decorator and `add_api_route` dependencies | 69,511 | 45.6465% | 109,074 | 109,074 | 14,859 | 18.7469% |
| L4 | `APIRouter` / `include_router` / `FastAPI` dependencies | 71,444 | 44.1351% | 115,686 | 109,074 | 15,276 | 19.2730% |
| L5 | sub-dependencies (transitive) = full v2.1 | 71,444 | 44.1351% | 177,939 | 109,074 | 17,344 | 21.8821% |

## L5 against the corpus count table

| Mode | Count-table edges | Record edges | Bare AST edges | Bare not in records | L5 edges seen |
|---|---:|---:|---:|---:|---:|
| primary | 175,993 | 175,371 | 70,123 | 2,241 | 177,612 |
| sensitivity | 176,318 | 175,696 | 70,175 | 2,243 | 177,939 |

| Mode | Handlers | Handlers with a record edge | Handlers with only an L0 AST edge | L5 handlers with >=1 dep |
|---|---:|---:|---:|---:|
| primary | 127,318 | 71,245 | 59 | 71,304 |
| sensitivity | 127,887 | 71,384 | 60 | 71,444 |

The ladder identifies an edge by the provider final name so the L0 AST rule and the record attachments share one identity. The count table uses the qualified name; the small difference is providers with the same final name attached to one handler. Unnamed providers are kept as one edge per handler, as in the count table. Bare AST edges the extractor did not record are visible at every rung once L0 contains them.

Async exposure, primary: count table 17,282, L5 17,291. The 9 async handler(s) whose exposure comes only through a bare AST edge the extractor did not record account for the difference.
Async exposure, sensitivity: count table 17,335, L5 17,344. The 9 async handler(s) whose exposure comes only through a bare AST edge the extractor did not record account for the difference.

Direct-edge column: an edge counts as direct when any of its forms is a direct form. The bare AST rule is a direct form, so an edge whose name appears both in a bare default and in a router dependency counts as direct as well as inherited.

## L0 against the checks3 baseline

The L0 rung applies the checks3 bare-default rule to the v2.1 handler list: a `Depends(...)` or `Security(...)` written as a parameter default, called through the bare name, with a plain name as its first argument. The edge set is the same under both asyncness resolutions below.

| Source | Handlers | Edges | Async exposed |
|---|---:|---:|---:|
| checks3 baseline (v2.0 handler list, name-map resolution) | 127,322 | 70,007 | 2,290 |
| L0 on v2.1 primary, name-map resolution | 127,318 | 70,123 | 2,290 |
| L0 on v2.1 primary, per-record resolution (ladder basis) | 127,318 | 70,123 | 10,375 |
| L0 on v2.1 sensitivity, name-map resolution | 127,887 | 70,175 | 2,291 |
| L0 on v2.1 sensitivity, per-record resolution (ladder basis) | 127,887 | 70,175 | 10,378 |

The checks3 name map only knows functions defined in files that contain handlers, so it cannot mark an imported bare provider as sync. The ladder resolves each provider record and is therefore higher at L0. Both are shown; the rung table uses the per-record resolution so every rung is measured the same way.

## Leave-one-out from L5: primary

Each row removes one form from the full L5 record set. An edge attached through more than one form stays visible while another of its forms remains.

| Removed from L5 | Handlers with >=1 dep | Delta | Zero-dependency share | Edges seen | Delta | Async exposed | Delta | Async exposed share |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| inline `Annotated` | 69,170 | -2134 | 45.6715% | 168,421 | -9191 | 16,411 | -880 | 20.7913% |
| alias `Annotated` | 68,491 | -2813 | 46.2048% | 161,090 | -16522 | 15,785 | -1506 | 19.9982% |
| decorator / `add_api_route` | 69,720 | -1584 | 45.2395% | 173,477 | -4135 | 16,874 | -417 | 21.3779% |
| router / `include_router` / app | 70,037 | -1267 | 44.9905% | 171,002 | -6610 | 16,949 | -342 | 21.4729% |
| sub-dependencies (transitive) | 71,304 | +0 | 43.9954% | 115,500 | -62112 | 15,227 | -2064 | 19.2913% |

## Leave-one-out from L5: sensitivity

Each row removes one form from the full L5 record set. An edge attached through more than one form stays visible while another of its forms remains.

| Removed from L5 | Handlers with >=1 dep | Delta | Zero-dependency share | Edges seen | Delta | Async exposed | Delta | Async exposed share |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| inline `Annotated` | 69,305 | -2139 | 45.8076% | 168,734 | -9205 | 16,459 | -885 | 20.7656% |
| alias `Annotated` | 68,620 | -2824 | 46.3433% | 161,272 | -16667 | 15,830 | -1514 | 19.9720% |
| decorator / `add_api_route` | 69,860 | -1584 | 45.3737% | 173,803 | -4136 | 16,927 | -417 | 21.3560% |
| router / `include_router` / app | 70,172 | -1272 | 45.1297% | 171,327 | -6612 | 17,002 | -342 | 21.4507% |
| sub-dependencies (transitive) | 71,444 | +0 | 44.1351% | 115,686 | -62253 | 15,276 | -2068 | 19.2730% |

## Edges by form: primary

| Form | Edges |
|---|---:|
| bare default parameter | 70,123 |
| module-qualified default parameter | 8,865 |
| inline `Annotated` | 9,245 |
| alias `Annotated` | 16,522 |
| decorator / `add_api_route` | 4,135 |
| router / `include_router` / app | 6,617 |
| transitive sub-dependency | 69,809 |
| other attachment | 0 |

## Edges by form: sensitivity

| Form | Edges |
|---|---:|
| bare default parameter | 70,175 |
| module-qualified default parameter | 8,837 |
| inline `Annotated` | 9,259 |
| alias `Annotated` | 16,667 |
| decorator / `add_api_route` | 4,136 |
| router / `include_router` / app | 6,619 |
| transitive sub-dependency | 69,950 |
| other attachment | 0 |

## Method notes

- Handlers are deduplicated by (path, methods, endpoint, file) within each run, the same key as `corpus_v21.py`.
- An edge is one handler and one provider final name. Two providers with the same final name on one handler count once. Multiple attachments of the same provider name to one handler are kept as one edge with a form set.
- An async handler is exposed at a rung when at least one provider visible at that rung is sync (`is_async` is false). Shared denominator: all async handlers in the run.
- Zero-dependency share uses all handlers in the run as the denominator.
- A bare AST edge the extractor did not record is added at L0 and stays visible at every rung.
- Repos with >=1 handler counts distinct repos in the dumped records after the filter.
