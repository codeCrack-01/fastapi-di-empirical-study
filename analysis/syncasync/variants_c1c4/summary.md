# ReviewGate C1–C4 Variants – Baseline Assignment

## Arm counts (v0.4, production scope)
- c0_none: 804 (36.9%)
- c1_depends (Depends only): 422 (19.4%)
- c2_security (Security only or dominant): 36 (1.7%)
- c3_annotated (Annotated dominant): 384 (17.6%)
- c4_yield (yield-based): 533 (24.5%)
Total: 2179

## Notes
- Assignment is by presence/dominance of core constructs in v0.4 reports.
- Mixed cases: annotated presence takes precedence for c3 in this simple rule (conservative). 
- c0_none aligns with zero-core cohort (805 in earlier check; small diff due to re-extraction).

## Artifacts
- c1c4_assignments.csv (repo, arm, counts, app counts)
