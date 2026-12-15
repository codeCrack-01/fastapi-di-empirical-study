# C1–C4 Variant Arms (v0.4)

Pure-single-construct: 
- c1_depends_pure (d_only): 422
- c2_security_pure (s_only): 3
- c3_annotated_pure (a_only): 0
- c4_yield_pure (y_only): 0
- c0_none: 804

Mixed (co-occurring):
- mixed_dy (Depends + yield): 506
- mixed_ady: 207
- mixed_ad: 136
- mixed_ds/dsy/ads/adsy: ~101 total
Total mixed: 950

Implication: C3 (Annotated) never appears alone; C4 (yield) almost always co-occurs with Depends (dy dominant). ReviewGate experiment must account for realistic mixed distributions.
