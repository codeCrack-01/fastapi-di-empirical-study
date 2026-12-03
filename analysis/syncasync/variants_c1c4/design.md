# ReviewGate C1–C4 Variants Experiment (Scaffold)

## Arms
- c0_none: baseline (no FastAPI DI constructs)
- c1_depends: Depends(...) only
- c2_security: Security(...) cases (within guard semantics)
- c3_annotated: Annotated[T, Depends(...)]
- c4_yield: generator/yield dependency patterns

## Admission
- Follow sync arms slot discipline (_slot) if mirroring Tier-1.
- Use production code scope; separate from Tier-1 benchmark.
- Exclude S3/S4 per boundary rules.

## Metrics
- Task verdict/throughput, latency distributions as applicable
- Compare against canonical cells.csv where relevant

## Status
Scaffolded. Not run.
