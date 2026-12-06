# Extractor v2 report

All numbers mechanical. No corpus or unseen evaluation app was run. V1 and earlier outputs are untouched.

## Acceptance

- Every synthetic app must match FastAPI exactly.
- Development apps: report precision, recall, handler exact, and UNRESOLVED share; no pass/fail line.
- Both loose and strict keys are reported.

## Synthetic apps

| App | Status | Truth routes | V2 routes | Failure detail |
|---|---|---:|---:|---|
| 01_default_param | pass | 1 | 1 |  |
| 02_typed_default | pass | 1 | 1 |  |
| 03_security_default | pass | 1 | 1 |  |
| 04_inline_annotated | pass | 1 | 1 |  |
| 05_alias_same_file | pass | 1 | 1 |  |
| 06_alias_other_file | pass | 1 | 1 |  |
| 07_route_decorator | pass | 1 | 1 |  |
| 08_route_var | pass | 1 | 1 |  |
| 09_add_api_route | pass | 1 | 1 |  |
| 10_router_deps | pass | 1 | 1 |  |
| 11_include_deps | pass | 1 | 1 |  |
| 12_nested_include | pass | 1 | 1 |  |
| 13_app_deps | pass | 1 | 1 |  |
| 14_factory | pass | 1 | 1 |  |
| 15_module_depends | pass | 1 | 1 |  |
| 16_callable_class | pass | 1 | 1 |  |
| 17_subdependency | pass | 1 | 1 |  |
| 18_alias_router | pass | 1 | 1 |  |
| 19_decorator_and_param | pass | 1 | 1 |  |
| 20_app_router | pass | 1 | 1 |  |
| 21_var_add_api_route | pass | 1 | 1 |  |
| 22_oauth_instance | pass | 1 | 1 |  |
| 23_annotated_security | pass | 1 | 1 |  |
| 24_multi | pass | 1 | 1 |  |
| 25_alias_chain | pass | 1 | 1 |  |
| 26_import_prefix | pass | 1 | 1 |  |
| 27_factory_router | pass | 1 | 1 |  |
| 28_fastapi_security | pass | 1 | 1 |  |
| 29_callable_class_init | pass | 1 | 1 |  |
| 30_route_and_router | pass | 1 | 1 |  |
| 31_loop_routes | expected_unresolved | 2 | 1 | ['', ['GET']] truth=[] v2=[]; ['/a', ['GET']] truth=[] v2=[] |
| 32_getattr_route | expected_unresolved | 1 | 1 | ['', ['GET']] truth=[] v2=[]; ['/x', ['GET']] truth=[] v2=[] |
| 33_conditional_mount | pass | 1 | 1 |  |
| 34_alias_import_star | pass | 1 | 1 |  |
| 35_nested_router_two | pass | 1 | 1 |  |
| 36_add_api_route_multi | pass | 1 | 1 |  |
| 37_import_router_alias | pass | 1 | 1 |  |
| 38_import_module_attr | pass | 1 | 1 |  |
| 39_import_pkg_alias | pass | 1 | 1 |  |

Totals: **37 pass**, **2 expected-unresolved**, **0 fail**, **0 error**.

## Attachment-point totals (synthetic v2 output)

| Attachment | Providers |
|---|---:|
| add_api_route | 4 |
| alias_annotated | 5 |
| app | 2 |
| default_param | 15 |
| include_router | 8 |
| inline_annotated | 2 |
| route_decorator | 4 |
| router | 3 |
| transitive | 1 |

## Development apps

| App | Runtime routes | V2 routes | Matched routes | Truth pairs | V2 pairs | TP | FP | FN | Loose P | Loose R | Strict P | Strict R | Handler exact | UNRESOLVED |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| vstorm | 21 | 29 | 21 | 38 | 38 | 38 | 0 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 21/21 | 0 |
| azure | 22 | 26 | 22 | 59 | 59 | 59 | 0 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 22/22 | 0 |
| schniggie | 21 | 21 | 20 | 55 | 57 | 55 | 2 | 0 | 0.9649 | 1.0 | 0.6842 | 0.7091 | 18/20 | 0 |

Pooled loose: TP 152, FP 2, FN 0, P 0.987, R 1.0.
Pooled strict: TP 136, FP 18, FN 16, P 0.8831, R 0.8947.

Strict key uses provider definition file + line + final provider name. Runtime truth for the three development apps was re-imported to obtain provider file/line.

## UNRESOLVED

- Development apps: 0 explicit UNRESOLVED records.
- Synthetic dynamic apps: `31_loop_routes` and `32_getattr_route` are marked UNRESOLVED (`dynamic_route_construction`, `getattr_or_computed_attribute`) and do not match the runtime route set exactly.

## Remaining known limitations

1. Dynamic route construction in loops and `getattr` are emitted as UNRESOLVED.
2. V2 parses all repository routes; vstorm has 29 V2 routes vs 21 runtime, azure 26 vs 22, schniggie 21 vs 21. Route comparison uses matched keys only.
3. Schniggie has 2 extra loose providers (`HTTPBasic` on `/` and `/generate`) and 18 strict false positives / 16 strict false negatives from class-instance identity/line recording.
4. External providers use `<external>` file and line 0.
5. No full-corpus run in this step.

## Full-run estimate

V2 took **0.554 s** for the three development apps (0.185 s/app). Estimated 2,179-repo runtime: **403 s ≈ 6.7 min** on one process, excluding filesystem variance.

## Files

`spec.md`, `acceptance.md`, `v2_extract.py`, `runtime_truth.py`, `dev_runtime_truth.py`, `synthetic/apps/`, `synthetic/truth/`, `synthetic/v2/`, `synthetic/results.json`, `vstorm_v2.json`, `azure_v2.json`, `schniggie_v2.json`, `dev_per_app.csv`, `dev_pooled.csv`, `dev_mismatches.csv`.
