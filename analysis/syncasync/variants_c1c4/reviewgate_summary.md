# ReviewGate C1–C4 Results (v0.4, ecological arms)

## Strategy distribution by arm (S2/S3/S4 shares)
- c0_none (804): S2 0.0%, S3 5.6%, S4 0.1% (94.3% S1) — control
- c1_pure (422, Depends only): S2 89.6%, S3 10.2%, S4 0.2%
- dy (506, Depends+yield): S2 96.4%, S3 3.0%, S4 0.6% — yield co-occurrence with C1 pulls toward S2-heavy
- ad (136, Annotated+Depends): S2 80.9%, S3 18.4%, S4 0.7% — higher S3 share vs c1_pure
- ady (207, Annotated+Depends+yield): S2 86.5%, S3 13.5%, S4 0.0%

## Interpretation
- C4 in practice (dy) co-occurs with C1 and classifies mostly S2 (framework-resolves). S3 fraction lower than c1_pure.
- C3 in practice (ad/ady) shows higher S3 fraction (manual DI sites) relative to c1_pure — consistent with manual evidence precedence.
- S4 small across arms (<1%).
- No pure C3/C4 in corpus (all mixed) — ecological grouping appropriate.

## Artifacts
- reviewgate_results.json (counts/shares)
- *_repos.txt (per-group repo lists)
