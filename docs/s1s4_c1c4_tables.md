# S1–S4 vs C1–C4: Results and Tables (v0.4)

## 1. Core Definitions

### S1–S4 (Strategy Classification)
| Label | Name | Description |
|---|---|---|
| S1 | No DI detected | No core DI (C1–C3), no manual wiring evidence, no third-party container |
| S2 | FastAPI DI | Core FastAPI DI present (Depends/C1, Security/C2, Annotated+Depends/C3) — framework-resolved |
| S3 | Manual/user-defined DI | Only application-side/manual wiring (no core, no container) |
| S4 | Third-party container DI | Container-wired into request path (wiring grade ≥ `wired` or `api`) |

**Precedence:** `S4 > S2 > S3 > S1`

### C1–C4 (Construct Classes)
| Code | Construct | Notes |
|---|---|---|
| C1 | `Depends(...)` | Most common; often co-occurs with C3/C4 |
| C2 | `Security(...)` | Auth-related dependencies |
| C3 | `Annotated[T, Depends(...)]` | Annotated form |
| C4 | Yield/generator dependencies | Generator-as-dependency; rarely appears alone |

**Ecological observation:** C3 and C4 almost never appear in pure form in the corpus; they typically co-occur with C1.

## 2. Corpus Composition (v0.4, n=2179)

### Overall S1–S4 (all accepted repos)

| S1 | S2 | S3 | S4 | Total |
|---|---|---|---|---|
| 758 (34.8%) | 1369 (62.8%) | 45 (2.1%) | 7 (0.3%) | 2179 |

### 2.1 Ecological Groups (C1–C4 co-occurrence)

| Group | Definition | n |
|---|---|---|
| c0_none | No C1–C4 | 804 |
| c1_pure | Only C1 (Depends only) | 422 |
| c2_pure | Only C2 (Security only) | 3 |
| dy | C1+C4 (Depends + yield) | 506 |
| ad | C3+C1 (Annotated + Depends) | 136 |
| ady | C3+C1+C4 (Annotated + Depends + yield) | 207 |
| other | Mixed (incl. Security combinations) | 101 |

### 2.2 S1–S4 Distribution by Ecological Group (S4 > S2 > S3 > S1)

| Group | S1 | S2 | S3 | S4 | n |
|---|---|---|---|---|---|
| c0_none | 758 (94.3%) | 0 (0.0%) | 45 (5.6%) | 1 (0.1%) | 804 |
| c1_pure | 0 (0.0%) | 421 (99.8%) | 0 (0.0%) | 1 (0.2%) | 422 |
| c2_pure | 0 (0.0%) | 3 (100.0%) | 0 (0.0%) | 0 (0.0%) | 3 |
| dy | 0 (0.0%) | 503 (99.4%) | 0 (0.0%) | 3 (0.6%) | 506 |
| ad | 0 (0.0%) | 135 (99.3%) | 0 (0.0%) | 1 (0.7%) | 136 |
| ady | 0 (0.0%) | 207 (100.0%) | 0 (0.0%) | 0 (0.0%) | 207 |
| other | 0 (0.0%) | 100 (99.0%) | 0 (0.0%) | 1 (1.0%) | 101 |

## 3. Crosswalk Notes ("Mixing Thing")

- **C3/C4 rarely pure.** In v0.4 there are effectively no pure C3 or pure C4 groups; C3 co-occurs with C1 (`ad`, `ady`), C4 co-occurs with C1 (`dy`, `ady`).
- **Framework DI dominates when present.** Because of `S4 > S2 > S3 > S1`, any group containing core framework DI (C1–C3) classifies almost entirely as `S2`. 
- **S3 is residual.** Manual-only (S3) occurs almost exclusively in `c0_none` where there is manual evidence but no core DI and no container.
- **S4 is rare.** Container-wired cases are sparse (0.3% overall); they appear in a few groups when wiring evidence meets the grade requirement.
- **Implication for ReviewGate.** The "mixing" (co-occurrence) is the ecological reality; ReviewGate uses these mixed groups (`dy/ad/ady`) rather than forcing unrealistic pure splits for C3/C4.

## 4. ReviewGate C1–C4 Variant Arms

These are the pragmatic arms selected for variant measurement under shared admission control (`_slot`):

| ReviewGate Arm | Rationale | n |
|---|---|---|
| `c0_none` | Baseline control (no framework DI) | 804 |
| `c1_pure` | Clean C1 baseline | 422 |
| `dy` (C1+C4) | Tests C4 in realistic mixed form | 506 |
| `ad` (C3+C1) | Tests C3 in realistic mixed form | 136 |
| `ady` (C3+C1+C4) | Tests combined C3+C4 | 207 |

Notes: `c2_pure` (n=3) is exploratory only; `other` (n=101) mixed.

## 5. Related Artifacts

- Analytical crosswalk: `analysis/syncasync/variants_c1c4/reviewgate_s4_s2_s1_s3_full.json`
- Group repo lists: `analysis/syncasync/variants_c1c4/*_repos.txt`
- Plan: `analysis/syncasync/variants_c1c4/reviewgate_plan.md`
- Summaries: `analysis/syncasync/variants_c1c4/reviewgate_s4s2s1s3.md`, `analysis/syncasync/variants_c1c4/reviewgate_summary*.md`
- Architecture: `docs/reviewgate_architecture_extended.md`

## 6. Benchmark Context (for clarity)
- 5-arm benchmark ladder (sync/async p99_clean by RPS) is reported separately (see `analysis/syncasync/results_5arm_20261002_1653/`).
- Work equivalence enforced across all arms; primary metric `http_p99` per protocol.

## A. C1–C4 Presence Pattern (bitmask: C1 C2 C3 C4)

| Pattern (C1,C2,C3,C4) | Meaning | Count | % (n=2179) |
|---|---|---|---|
| 0000 | No C1–C4 | 804 | 36.9% |
| 1001 | C1 + C4 (Depends + yield) | 506 | 23.2% |
| 1000 | C1 only (Depends only) | 422 | 19.4% |
| 1011 | C1 + C3 + C4 | 207 | 9.5% |
| 1010 | C1 + C3 | 136 | 6.2% |
| 1100 | C1 + C2 | 33 | 1.5% |
| 1101 | C1 + C2 + C4 | 27 | 1.2% |
| 1111 | C1 + C2 + C3 + C4 | 22 | 1.0% |
| 1110 | C1 + C2 + C3 | 19 | 0.9% |
| 0100 | C2 only | 3 | 0.1% |

Notes: Pure C3 (0010) and pure C4 (0001) do not appear. C3/C4 almost always co-occur with C1.
