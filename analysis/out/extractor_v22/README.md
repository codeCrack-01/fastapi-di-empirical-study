# Extractor v2.2 and verification

Commit for the v2.2 extractor and its complete diff: **`2661aa7`**
(`analysis/out/extractor_v22/v2_2_extract.py`,
`analysis/out/extractor_v22/v2.1_to_v2.2.diff`).

## Task A — v2.2 change

`v2_2_extract.py` is a copy of frozen v2.1 with exactly one behaviour change:
route path propagation joins enclosing `APIRouter(prefix=...)` and
`include_router(..., prefix=...)` chains. Provider discovery/resolution,
import handling, factories, callable objects and all other extractor behaviour
are unchanged. The complete unified diff is in `v2.1_to_v2.2.diff`.

## Task B — reproduces the documented post-hoc result

v2.2 was run over all 24 applications (`analyzer/<app>.json`; 2,018 analyzer
routes). Recovery totals match `analysis/out/posthoc_prefix_join/` exactly:

- framework pairs: **1,411**
- exact matches: **938 (66.48%)**
- name-only matches: **1,022 (72.43%)**
- unresolved exact pairs: **473**

No recovery discrepancy in any of the 24 applications
(`task_b_v22_vs_posthoc_recovery.csv`, `task_b_verification.json`).

Route-level discrepancy note: the post-hoc correction only remapped the 456
pair-bearing unmatched endpoints. v2.2 also joins prefixes on zero-provider
routes. That changes 470 zero-provider route records (paths only) in 8
applications relative to the post-hoc analyzer copies. **Pair-bearing route
records, provider records and every recovery count are identical**; there are
0 pair-bearing path/provider differences (see `task_b_verification.json`).

## Task C — recovery from v2.2 alone

`task_c_recovery_per_app.csv`, `task_c_recovery_pooled.csv`.

Pooled: 1,411 framework pairs, 938 exact, 1,022 name-only, 473 unresolved
(389 still unresolved by name). The analyzer produces 297 extra pairs on
matched routes plus 2 pairs on analyzer-only routes = 299 pairs the framework
does not run.

Precision over matched routes: **exact 75.95%** (938/(938+297)), **name-only
82.75%** (1,022/(1,022+213)). Including analyzer-only route pairs: exact
75.83% (938/1,237), name-only 82.62% (1,022/1,237). Per-app figures are in the
CSV; `Thepizzapie__BuildersGate` has 0 matches and 0 extra analyzer pairs, so
its precision is undefined.

## Task D — fresh classification of all 473 unresolved pairs

All 473 unresolved pairs from v2.2 were reclassified in one pass with explicit
evidence per pair (`task_d_unresolved_pairs.csv`). **22 distinct provider
definitions** sit behind them (`task_d_definitions.csv`).

By cause (`task_d_by_cause.csv`):

| Cause | Pairs | Distinct defs |
|---|---:|---:|
| factory returns the provider | 298 | 8 |
| provider in an installed package | 72 | 4 |
| project-internal provider recorded as external | 60 | 4 |
| provider defined inside the application-building function | 20 | 2 |
| callable object | 15 | 2 |
| unknown | 8 | 2 |
| **Total** | **473** | **22** |

By what the provider supplies (`task_d_by_supply.csv`):

| Supply | Pairs | Distinct defs |
|---|---:|---:|
| authentication or authorization check | 423 | 14 |
| database session or connection | 9 | 2 |
| configuration or settings | 3 | 2 |
| external service client | 0 | 0 |
| request parsing or validation | 14 | 2 |
| other | 24 | 2 |
| unknown | 0 | 0 |
| **Total** | **473** | **22** |

Both dimensions sum to 473. The 338 pairs from the earlier pre-correction
classification reproduce the earlier cause and supply counts exactly; the 135
newly attempted unresolved pairs add Squid require_scope (127, factory/auth),
mypaios require_admin (7, unknown/auth) and ejupi OAuth2PasswordRequestForm
(1, installed package/request parsing).

Per application: `task_d_per_app.csv` (all 24 rows, including zero-unresolved
apps). Pooled totals twice (`task_d_pooled.csv`):

- **All 24**: 473 unresolved, 22 definitions; causes 298/72/60/20/15/8;
  supplies 423/9/3/0/14/24/0.
- **Excluding Secure-Sleuths__DHRUVA (23 apps)**: 264 unresolved, 16
  definitions; causes 151/10/60/20/15/8; supplies 214/9/3/0/14/24/0.

Cross-tab: `task_d_cause_supply_crosstab.csv`.

## Task E — factory arguments across the new factory-caused set

298 factory-caused pairs, 7 factory definitions and 8 distinct lost provider
definitions (`task_e_factory_pairs.csv`, `task_e_factory_summary.csv`).
225 distinct call sites, all quoted with file and line in
`task_e_factory_call_sites.csv`.

| Argument class | Pairs | Factory defs | Distinct call sites |
|---|---:|---:|---:|
| all_static | 293 | 5 | 222 |
| from_config_or_env | 0 | 0 | 0 |
| from_runtime_state | 0 | 0 | 0 |
| no_arguments | 5 | 2 | 3 |
| unknown | 0 | 0 | 0 |
| **Total** | **298** | **7** | **225** |

The new factory-caused set adds Squid `require_scope` (127 pairs at 127 call
sites; every call passes string-literal scopes, `all_static`). Breakdown:
`task_e_argument_breakdown.csv`.

## Task F — provider labelling sheet

`task_a_provider_labelling_sheet_split.csv` has **71 rows / 68 definitions**.
v2.2 matched pairs also cover 68 distinct definitions; all 68 are on the sheet
(`task_f_provider_definition_check.csv`, `task_f_summary.json`). **No provider
definitions appear that are not on the sheet; the list of missing definitions
is empty and no sheet change is required.**

Before the prefix correction, pairs reached 47 of the 68 definitions; 26
definitions appear on pairs newly reachable after the correction (21 only on
newly reachable pairs). Every one of those 26 is already on the 71-row sheet
(`task_f_newly_reachable_definitions.csv`). The three definitions behind the
135 newly attempted unresolved pairs are D021 (Squid dependency), D044
(mypaios require_admin) and D038 (ejupi OAuth2PasswordRequestForm).

## Reproduction

```
python3 analysis/out/extractor_v22/v2_2_extract.py --root <repo> --out <out.json>
python3 analysis/out/extractor_v22/build_analysis.py
```
