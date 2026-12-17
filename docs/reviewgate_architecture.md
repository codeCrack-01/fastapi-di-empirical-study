# ReviewGate Architecture (C1–C4 Variants)

## Overview
ReviewGate is a separate validation/variant experiment framework designed to test how FastAPI DI construct classes (C1–C4) behave under controlled conditions, without interfering with the Tier-1 benchmark. It enforces the same admission control discipline (`_slot`) while using ecologically valid groupings based on construct co-occurrence observed in the corpus.

## Purpose
- Quantify differences across FastAPI DI variants (C1–C4) under identical offered-load conditions.
- Avoid forcing unrealistic pure splits (e.g. C3/C4 rarely appear alone in practice).
- Provide a structured way to evaluate strategy classification sensitivity under different precedence rules.
- Separate variant experimentation from the main Tier-1 measurement run.

## Core Principles
1. **Separation**: ReviewGate runs independently from Tier-1; artifacts live under `analysis/syncasync/variants_c1c4/`.
2. **Ecological validity**: Group repos by observed co-occurrence patterns in the corpus, not artificial purity constraints.
3. **Admission control**: Follow the same slot discipline (`_slot`) as sync arms to ensure fair comparison across conditions.
4. **Reproducibility**: All group assignments derive deterministically from v0.4 corpus reports (`corpus/reports_v0.4/`).
5. **Transparency**: Track precedence rules explicitly (e.g., S4 > S2 > S3 > S1 vs S4 > S2 > S3 > S1) and their effects.

## Data Sources
- **Corpus**: `corpus/reports_v0.4/*.json` (2179 accepted repos; directory label v0.4, internal labels schema 0.2 / extractor 0.2.1)
- **Strategy classifier**: `extractor/verdict.py::classify` with configurable precedence
- **Work equivalence**: Uses same gated counters as Tier-1 (checkouts, returns, SQL/rows, lookup_user, require_role, service_calls)

## Group Definitions (Ecological)
Based on co-occurrence of C1(depends), C2(security), C3(annotated), C4(yield) in v0.4:

| Group | Definition | n (v0.4) | Rationale |
|---|---|---|---|
| `c0_none` | No C1–C4 | 804 | Control (no framework DI) |
| `c1_pure` | Depends only (C1) | 422 | Baseline for framework DI |
| `c2_pure` | Security only (C2) | 3 | Exploratory (underpowered) |
| `dy` | Depends + yield (C1+C4) | 506 | Realistic C4 (almost never appears alone) |
| `ad` | Annotated + Depends (C3+C1) | 136 | Realistic C3 subset |
| `ady` | Annotated + Depends + yield (C3+C1+C4) | 207 | Mixed C3+C4 case |
| `other` | Mixed including Security | 101 | Other combinations |

Total: 2179. Pure C3 (a_only) and pure C4 (y_only) do not occur in the corpus.

## Architecture Components

### 1. Group Assignment
- Input: `corpus/reports_v0.4/*.json`
- Logic: Inspect aggregate counts (`depends_total`, `security_total`, `annotated_depends_total`, `yield_dep_total`)
- Output: Per-group repo lists (`analysis/syncasync/variants_c1c4/*_repos.txt`) and assignment CSVs

### 2. Verdict Mapping
- Classifier applies precedence order to map (aggregate + file evidence) → S1–S4
- Example precedence: `S4 > S2 > S3 > S1` (framework DI beats manual; no-DI outranks manual)
- Results: `reviewgate_results_*.json` with per-group S1–S4 distributions

### 3. Experimental Harness Integration
- Uses same `run_matrix.py`/`runner.py` discipline where applicable (slot-based admission control, rate ladder)
- Arms defined per ecological grouping rather than forcing pure construct arms
- Separate output paths to avoid contaminating Tier-1 results

### 4. Analysis & Reporting
- Consolidated tables: group → S1–S4 shares
- Artifacts: JSON results, markdown summaries, per-group repo lists
- Rationale documented (ecological validity vs purity)

## Workflow
1. Extract corpus to v0.4 (schema complete)
2. Generate ecological groups from co-occurrence
3. Apply verdict with chosen precedence to each group
4. Define ReviewGate arms/config (separate from Tier-1)
5. Run variants with admission control (_slot)
6. Collect metrics and report effect sizes

## Key Design Choices
- **Ecological grouping over purity**: Reflects real-world usage patterns (C3/C4 co-occur with C1)
- **Explicit precedence**: Documents and tests impact of ordering choices on classification
- **Separation of concerns**: Classification analysis separate from full benchmark measurement
- **Admission control parity**: Same constraints as Tier-1 to enable fair comparisons

## Artifacts (Location)
- Plan: `analysis/syncasync/variants_c1c4/reviewgate_plan.md`
- Group lists: `analysis/syncasync/variants_c1c4/*_repos.txt`
- Results: `analysis/syncasync/variants_c1c4/reviewgate_s4_s2_s1_s3_full.json`
- Summaries: `analysis/syncasync/variants_c1c4/reviewgate_s4s2s1s3.md`, `reviewgate_summary*.md`
