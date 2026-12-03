# Ecological C1–C4 Groups (v0.4)

Pragmatic arms for ReviewGate:
- c0_none (control): 804
- c1_pure (Depends only): 422
- dy (Depends + yield): 506 (realistic C4)
- ad (Annotated + Depends): 136 (realistic C3 subset)
- ady (Annotated + Depends + yield): 207
- c2_pure: 3 (exploratory)
- other (mixed with Security): 101

Recommendation: use c1_pure vs dy for C4 effect; use c1_pure vs ad/ady for C3 effect; keep c0_none as baseline. Apply slot discipline (_slot) consistent with sync arms.
