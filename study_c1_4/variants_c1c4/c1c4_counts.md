# C1–C4 group counts vs the 2,179-repo corpus (regenerated 2026-10-12)

Regenerated `build_c1c4.py` (simple-rule assignment) and re-ran the S1–S4
crosswalk (`extractor/verdict.py::classify_report`, precedence S4>S2>S1>S3)
over all `corpus/reports_v0.4/*.json`. Results are byte-identical to the
committed artifacts (`c1c4_assignments.csv`, `reviewgate_s4_s2_s1_s3_full.json`)
— no drift, 0 classify errors.

## 1. Why the six headline groups sum to 2,176 (the "3 missing")

The seven `*_repos.txt` group lists partition the 2,179 corpus exactly
(disjoint, union = 2,179), and every group's S1–S4 sum equals its list length:

| group | n |
|---|---|
| c0_none (no C1–C4) | 804 |
| c1_pure (Depends only) | 422 |
| **c2_pure (Security only)** | **3 ← the "missing" 3** |
| dy (Depends + yield) | 506 |
| ad (Annotated + Depends) | 136 |
| ady (Annotated + Depends + yield) | 207 |
| other (any mix incl. Security) | 101 |
| **total** | **2,179** |

`c2_pure` (Security-only) is the group's own list (n=3). It is the smallest,
is **excluded from the six headline counts the design tables emphasise**
(804+422+506+136+207+101 = **2,176**) because the design treats it as
underpowered/exploratory (`c2_pure: 3 — exploratory, insufficient power`). The
three repos exist, are present in their list, and classify as S2. Nothing is
missing from the corpus — the "3" are the c2_pure arm deliberately left out of
the headline six.

## 2. The two assignment partitions (why they look different)

- **Simple presence/dominance rule** (`build_c1c4.py` → `c1c4_assignments.csv`):
  precedence annotated > yield > security > depends over aggregate counts →
  c0 804, c1 422, c2 36, c3 384, c4 533 (= 2,179). "Dominance" collapses the
  dy/ad/ady mixes into their dominant flag (`yield` wins → c4 533).
- **Ecological co-occurrence partition** (`*_repos.txt`, the one the design and
  this run use): preserves the *exact flag set* per repo → pure arms
  (c1_pure 422, c2_pure 3) and mixed arms (dy 506, ad 136, ady 207, other ~101),
  with pure C3 and pure C4 absent (a_only=0, y_only=0). The two partitions are
  NOT comparable one-to-one; the ecological one is the operative grouping.

## 3. Regenerated S1–S4 crosswalk (S4>S2>S1>S3), per group — identical to committed

| group | S1 | S2 | S3 | S4 | n |
|---|---|---|---|---|---|
| c0_none | 758 | 0 | 45 | 1 | 804 |
| c1_pure | 0 | 421 | 0 | 1 | 422 |
| c2_pure | 0 | 3 | 0 | 0 | 3 |
| dy | 0 | 503 | 0 | 3 | 506 |
| ad | 0 | 135 | 0 | 1 | 136 |
| ady | 0 | 207 | 0 | 0 | 207 |
| other | 0 | 100 | 0 | 1 | 101 |
| **corpus** | **758 (34.8%)** | **1369 (62.8%)** | **45 (2.1%)** | **7 (0.3%)** | **2179** |

Reading: groups containing any core C1–C3 flag classify essentially 100% S2;
S3/S1 survive only in c0_none (manual wiring / no assembly); S4 (container) is
thin everywhere (0.3–1% of each group).

## 4. Step-2 input (for go/no-go)

Benchmark arms per your scope: zero-DI, C1, C2, C3, C4 on the generated
ReviewGate app (async+sync), homogeneous admission gate, ladder 700–1200 step
100, K=5, fresh process/cell, randomised order, drift refs. Assignment evidence
that motivated C3/C4: pure C3/C4 do not exist in the corpus, so the controlled
arms are constructed constructs (as you specified), and the ecological context
for them is dy/ad/ady (C1+C4 / C3+C1 / C3+C1+C4).