# ReviewGate C1–C4 Results (v0.4, ecological arms) — corrected

Definitions: S3 = manual DI evidence (ambient_state_provider, callable_class_dependency, local_di_alias) outside FastAPI core; this is independent of C1–C4. S2 = FastAPI resolves via Depends/Security/Annotated. Precedence: S4 > S3 > S2 > S1.

## Groups (co-occurrence)
- c0_none (804): no C1–C4
- c1_pure (422): Depends only
- dy (506): Depends + yield (C1+C4)
- ad (136): Annotated + Depends (C3+C1)
- ady (207): Annotated + Depends + yield (C3+C1+C4)

## Strategy distribution
| Group | S2 (%) | S3 (%) | S4 (%) | total |
|---|---|---|---|---|
| c0_none | 0.0 | 5.6 | 0.1 | 804 |
| c1_pure | 89.6 | 10.2 | 0.2 | 422 |
| dy (C1+C4) | 96.4 | 3.0 | 0.6 | 506 |
| ad (C3+C1) | 80.9 | 18.4 | 0.7 | 136 |
| ady (C3+C1+C4) | 86.5 | 13.5 | 0.0 | 207 |

## Correct interpretation
- S3 is driven by manual DI sites (not C1–C4 presence). When such evidence exists, verdict is S3 even if C1–C4 also present (manual beats framework).
- C3 co-occurrence (ad/ady) correlates with higher S3 share (13–18%) vs c1_pure (10.2%) — likely repos mixing Annotated patterns with manual composition.
- C4 co-occurrence with C1 (dy) is very S2-heavy (96.4%); adding yield doesn’t introduce much manual DI evidence.
- S4 rare across all (<1%). No pure C3/C4 in corpus (all mixed) — ecological grouping is appropriate.

Artifacts: reviewgate_results.json, per-group repo lists, c1c4_ecological.md.
