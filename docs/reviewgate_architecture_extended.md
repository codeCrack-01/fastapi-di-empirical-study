# ReviewGate Architecture: Dual Aspects (S1–S4 and C1–C4)

## 1. Overview
ReviewGate is the validation/variant experiment framework that addresses two complementary aspects of DI classification in the study:
1. **Strategy-level (S1–S4)**: Mapping repositories to strategy classes based on evidence precedence (S4 > S2 > S3 > S1).
2. **Construct-level (C1–C4)**: Analyzing FastAPI DI construct co-occurrence and their ecological distribution to inform variant selection.

These aspects are linked but distinct: C1–C4 characterize *what constructs appear*, while S1–S4 characterize *which mechanism dominates* under a chosen precedence rule.

## 2. Dual Architecture

### 2.1 Aspect A: S1–S4 Strategy Classification
The strategy taxonomy classifies repositories by the dominant dependency-assembly mechanism:

| Label | Name | Definition |
|---|---|---|
| S1 | No DI detected | No core FastAPI DI (C1–C3), no manual evidence, no third-party container. Truly no assembly mechanism. |
| S2 | FastAPI DI | Framework resolves via core constructs: Depends (C1), Security (C2), Annotated+Depends (C3). Framework-centric mechanism. |
| S3 | Manual/user-defined DI | Manual application-side wiring (e.g. ambient_state_provider, callable_class_dependency, local_di_alias) with no core framework DI and no container. |
| S4 | Third-party container DI | Third-party IoC container (e.g. dependency_injector, dishka) with evidence of wiring into request path (wired/api grade). |

**Precedence (adopted):** `S4 > S2 > S3 > S1`
- S2 beats manual (framework DI takes precedence when both present)
- S1 outranks S3 ("no DI is more clearly defined than ad-hoc manual wiring")
- Rationale: preserves framework DI dominance while treating manual-only as residual

**Implementation:** `extractor/verdict.py::classify(aggregate, file_details)` applies this precedence against v0.4 reports.

### 2.2 Aspect B: C1–C4 Construct Analysis & Ecological Grouping
FastAPI DI constructs classified as:

| Code | Construct | Notes |
|---|---|---|
| C1 | `Depends(...)` | Core, most prevalent |
| C2 | `Security(...)` | Auth-related dependencies |
| C3 | `Annotated[T, Depends(...)]` | Annotated form |
| C4 | Generator/yield dependency | Yield-as-dependency (often paired with C1 in practice) |

**Key empirical finding (v0.4, n=2179):** C3 and C4 rarely appear in isolation. C3 co-occurs with C1 (ad, ady groups); C4 co-occurs with C1 (dy, ady). Pure C3/C4 are effectively absent.

## 3. Ecological Groups (Bridging S1–S4 and C1–C4)
To avoid forcing unrealistic pure splits, ReviewGate uses ecologically valid groupings derived from co-occurrence:

| Group | Composition | n | Purpose |
|---|---|---|---|
| c0_none | No C1–C4 | 804 | Control (no framework DI). Contains S1 (94.3%), S3 (5.6%), S4 (0.1%) under S4>S2>S3>S1 |
| c1_pure | Only C1 | 422 | Baseline for C1 effect |
| c2_pure | Only C2 | 3 | Exploratory (underpowered) |
| dy | C1+C4 (Depends+yield) | 506 | Realistic C4 representation |
| ad | C3+C1 (Annotated+Depends) | 136 | Realistic C3 representation |
| ady | C3+C1+C4 | 207 | Mixed C3+C4 case |
| other | Mixed incl. Security | 101 | Catch-all combinations |

Total 2179. Mapping to S1–S4 under S4>S2>S3>S1 shows: groups containing core C1–C3 classify almost entirely as S2 (~99%+); S3 appears only when no core exists (subset of c0_none).

## 4. Architecture Components

### 4.1 Data Layer
- **Corpus reports (v0.4):** `corpus/reports_v0.4/*.json` — per-repo aggregates and file-level evidence (includes `manual_di_sites`, `ambient_state_providers`, `container_wiring_sites`, `route_handlers`, provenance fields)
- **Manifest:** `corpus/manifest.json` (accepted set)
- **Verdict engine:** `extractor/verdict.py` — precedence rule, container grading, manual DI detection

### 4.2 Group Assignment Layer
- **Input:** Aggregate counts per repo (depends/security/annotated/yield)
- **Co-occurrence analysis:** Determines exact flag patterns {d,s,a,y}
- **Outputs:** `analysis/syncasync/variants_c1c4/*_repos.txt` (per-group repo IDs), assignment CSVs
- **Rationale:** Preserves ecological reality (no artificial C3/C4 purity)

### 4.3 Strategy Mapping Layer
- **S1–S4 derivation:** For each repo/group, apply `classify()` with chosen precedence
- **Sensitivity analysis:** Compare results under different precedence (e.g. old S4>S3>S2>S1 vs new S4>S2>S3>S1)
- **Outputs:** `reviewgate_s4_s2_s1_s3_full.json`, consolidated group→S1–S4 tables

### 4.4 Experiment Execution Layer (Benchmark Variants)
- **Admission control:** Same `_slot` discipline as Tier-1 sync arms (rate-major, rep-minor ordering)
- **Rate ladder:** Shared offered rates (consistent with Tier-1 design) to enable fair comparison
- **Work equivalence:** Reuses gated counters (checkouts/returns/SQL/rows/lookup_user/require_role/service_calls); response identity enforced
- **Metrics:** Primary `http_p99` (per protocol); drift references interleaved
- **Separation:** Variant runs isolated from Tier-1 artifacts/paths

### 4.5 Analysis/Reporting Layer
- **Crosswalks:** Explicit mapping between C1–C4 groups and resulting S1–S4 distributions
- **Effect sizes:** Compare arms (dy vs c1_pure for C4, ad/ady vs c1_pure for C3, c0_none baseline)
- **Artifacts:** JSON, Markdown summaries, tables for presentation

## 5. Workflow

1. **Corpus readiness**: Ensure v0.4 reports exist with required evidence fields.
2. **Group generation**: Compute co-occurrence patterns → produce ecological groups covering all 2179.
3. **Precedence selection**: Define strategy precedence (adopted S4>S2>S3>S1); document rationale.
4. **Crosswalk derivation**: Map each group to S1–S4 distribution (analytical ReviewGate).
5. **Arm definition**: Translate ecological groups to ReviewGate variant arms with admission control.
6. **Variant execution**: Run measurement harness under shared ladder with `_slot` discipline (separate from Tier-1).
7. **Validation**: Verify work equivalence, fidelity, drift; apply primary metric.
8. **Reporting**: Synthesize C1–C4 and S1–S4 results together with limitations.

## 6. Key Design Rationale

- **Ecological validity over purity:** Since C3/C4 don’t appear alone, forcing pure arms misrepresents practice. Mixed groups (dy/ad/ady) reflect reality.
- **Precedence clarity:** S4>S2>S3>S1 encodes “framework DI beats manual; no DI is more defined than manual”.
- **Dual perspective:** Jointly consider construct co-occurrence (C1–C4) and mechanism dominance (S1–S4) to avoid conflating presence with strategy.
- **Measurement parity:** Same controls as Tier-1 (admission control, drift tracking, work equivalence) for comparability.
- **Separation of concerns:** Analytical mapping (done) vs experimental measurement (separate execution path) keeps concerns clean.

## 7. Current State (v0.4)

**Strategy distribution (S4>S2>S3>S1, full corpus n=2179):**
| S1 | S2 | S3 | S4 | Total |
|---|---|---|---|---|
| 758 (34.8%) | 1369 (62.8%) | 45 (2.1%) | 7 (0.3%) | 2179 |

**Ecological groups → S1–S4 crosswalk (key groups):**
| Group | S1 | S2 | S3 | S4 | n |
|---|---|---|---|---|---|
| c0_none (no C1–C4) | 94.3% | 0.0% | 5.6% | 0.1% | 804 |
| c1_pure (C1 only) | 0.0% | 99.8% | 0.0% | 0.2% | 422 |
| dy (C1+C4) | 0.0% | 99.4% | 0.0% | 0.6% | 506 |
| ad (C3+C1) | 0.0% | 99.3% | 0.0% | 0.7% | 136 |
| ady (C3+C1+C4) | 0.0% | 100.0% | 0.0% | 0.0% | 207 |

**Status:** Analytical ReviewGate complete. Full benchmark variant execution (with measurement harness under _slot discipline) remains to be run as specified in `analysis/syncasync/variants_c1c4/reviewgate_plan.md`.

## 8. References/Artifacts
- Plan: `analysis/syncasync/variants_c1c4/reviewgate_plan.md`
- Group lists: `analysis/syncasync/variants_c1c4/*_repos.txt`
- Full crosswalk: `analysis/syncasync/variants_c1c4/reviewgate_s4_s2_s1_s3_full.json`
- Summaries: `analysis/syncasync/variants_c1c4/reviewgate_s4s2s1s3.md`
- Classifier: `extractor/verdict.py`
- Reports: `corpus/reports_v0.4/*.json`
