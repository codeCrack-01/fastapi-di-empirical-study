# ReviewGate C1–C4 with precedence S4 > S2 > S1 > S3

## Precedence change
As requested: S4 > S2 > S1 > S3. Rationale: "no di is more defined than manual hand-rolled di" (S1 > S3). Framework DI (S2) still ranks above S1.

## Revised logic
1. S4 if container wired/api
2. else S2 if has core FastAPI DI (Depends/Security/Annotated) - framework beats manual
3. else if manual evidence exists (ambient_state_provider/callable_class_dependency/local_di_alias) -> S3
4. else S1 (no assembly)

## Results (v0.4, ecological arms)
| Group | S2 (%) | S3 (%) | S4 (%) | S1 (%) | total |
|---|---|---|---|---|---|
| c0_none | 0.0 | 5.6 | 0.1 | 94.3 | 804 |
| c1_pure (Depends only) | 99.8 | 0.0 | 0.2 | 0.0 | 422 |
| dy (Depends+yield) | 99.4 | 0.0 | 0.6 | 0.0 | 506 |
| ad (Annotated+Depends) | 99.3 | 0.0 | 0.7 | 0.0 | 136 |
| ady (Annotated+Depends+yield) | 100.0 | 0.0 | 0.0 | 0.0 | 207 |

## Impact
With S2 > S3, any repo that has core framework DI is classified as S2 regardless of manual evidence. Manual evidence alone (no core) produces S3; truly no assembly produces S1. This matches the requested precedence and collapses S3 in groups that also have C1–C4 (core). S3 remains only in c0_none cases where there is manual evidence but no core constructs.

Artifacts: reviewgate_results_s4_s2_s1_s3.json, reviewgate_s4s2s1s3.md
