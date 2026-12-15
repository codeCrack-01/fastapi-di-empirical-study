# Ladder with resolved L0 names

Read-only over the v2.1 primary records. No extractor change. The L0 AST names are resolved through the same import and assignment chain as v2.1 (`provider_from_expr`), then the full six-rung ladder and the leave-one-out table are recomputed. Identity: one handler and one provider final name; unnamed providers count once per handler. Source: `frozen_run/ladder_resolved.json`; script `frozen_run/ladder_resolved.py`.

Split rule: each visible edge is assigned once, in the order direct > inherited > sub-dependency > other. Direct forms are bare default, module-qualified default, inline `Annotated`, alias `Annotated`, decorator/`add_api_route`; inherited is `APIRouter`/`include_router`/app; sub-dependency is the transitive form.

## Cumulative ladder

| Step | Form added | Handlers with >=1 dep | Dependencies seen | Async-on-sync | Share | Direct | Inherited | Sub-dependency | Other |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| L0 | bare `Depends(...)`/`Security(...)` parameter default | 48,847 | 69,898 | 10,400 | 13.1759% | 69,898 | 0 | 0 | 0 |
| L1 | inline `Annotated` + module-qualified defaults | 57,925 | 86,123 | 11,746 | 14.8812% | 86,123 | 0 | 0 | 0 |
| L2 | alias `Annotated` | 67,412 | 102,645 | 14,350 | 18.1802% | 102,645 | 0 | 0 | 0 |
| L3 | route decorator and `add_api_route` | 69,376 | 106,780 | 14,801 | 18.7516% | 106,780 | 0 | 0 | 0 |
| L4 | `APIRouter` / `include_router` / `FastAPI` | 71,304 | 113,390 | 15,218 | 19.2799% | 106,780 | 6,610 | 0 | 0 |
| L5 | sub-dependencies (transitive) = full v2.1 | 71,304 | 175,487 | 17,282 | 21.8948% | 106,780 | 6,610 | 62,097 | 0 |

## Leave-one-out from L5

| Removed form | Handlers with >=1 dep | Delta | Dependencies seen | Delta | Async-on-sync | Delta | Direct | Inherited | Sub-dependency | Other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| inline `Annotated` | 69,170 | -2134 | 166,296 | -9191 | 16,402 | -880 | 97,589 | 6,610 | 62,097 | 0 |
| alias `Annotated` | 68,491 | -2813 | 158,965 | -16522 | 15,776 | -1506 | 90,258 | 6,610 | 62,097 | 0 |
| decorator / `add_api_route` | 69,720 | -1584 | 171,352 | -4135 | 16,865 | -417 | 102,645 | 6,610 | 62,097 | 0 |
| router / `include_router` / app | 70,037 | -1267 | 168,877 | -6610 | 16,940 | -342 | 106,780 | 0 | 62,097 | 0 |
| sub-dependencies (transitive) | 71,304 | +0 | 113,390 | -62097 | 15,218 | -2064 | 106,780 | 6,610 | 0 | 0 |

## Reconciliation with the unresolved ladder

| Measure | Unresolved names | Resolved names | Change |
|---|---:|---:|---:|
| L0 dependencies | 70,123 | 69,898 | -225 |
| L0 handlers with >=1 dep | 48,847 | 48,847 | 0 |
| L0 async-on-sync | 10,375 | 10,400 | +25 |
| L5 dependencies | 177,612 | 175,487 | -2,125 |
| L5 handlers with >=1 dep | 71,304 | 71,304 | 0 |
| L5 async-on-sync | 17,291 | 17,282 | -9 |
| L5 direct | 108,890 | 106,780 | -2,110 |
| L5 inherited | 6,610 | 6,610 | 0 |
| L5 sub-dependency | 62,112 | 62,097 | -15 |

The L5 async-on-sync count now equals the corpus count table (17,282), and L5 dependencies equal 175,371 record edges plus the 116 absent L0 edges. The L5 loss of 2,125 is the identity repair described in `checks5.md`; the direct and sub-dependency split moves with it.
