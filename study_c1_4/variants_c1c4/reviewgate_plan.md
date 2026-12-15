# ReviewGate C1–C4 Experiment Plan

## Goal
Quantify how FastAPI DI variants (C1–C4) differ under same admission control as sync arms (_slot), separate from Tier-1 benchmark.

## Population (v0.4)
From corpus reports_v0.4 (2179 accepted):
- c0_none: 804
- Pure arms: c1_depends_pure 422, c2_security_pure 3 (too small), c3_annotated_pure 0, c4_yield_pure 0
- Realistic arms: mixed_dy 506 (C4 co-occurs with C1), mixed_ad 136, mixed_ady 207, others mixed

## Approach
- Do not force unrealistic pure splits for C3/C4; instead use ecologically valid groupings:
  1. dy_group (Depends + yield, n=506) – represents yield-based DI in practice
  2. ad_group (Annotated + Depends, n=136) vs ady_group (n=207)
  3. c1_pure (n=422) as baseline for C1
  4. c0_none (n=804) control
- Keep c2_pure (n=3) exploratory only (insufficient power)
- Apply same slot discipline as sync arms (_slot) if running Tier-1-style cells; define cells per group.

## Next steps
1. Define concrete ReviewGate arms (pragmatic groupings) in experiment config
2. Generate candidate repo lists per arm
3. Run ReviewGate variants (separate from Tier-1) with admission control
4. Report effect sizes by arm (not forcing pure C3/C4)
