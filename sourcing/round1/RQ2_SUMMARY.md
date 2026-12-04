# RQ2 thread pilot — summary

Status: **pilot complete**. Round 0 (20 threads) was coded by Rater A and
reviewed by Rater B. Round 1 (40 threads) was coded independently by both
raters. The full 300-thread sample is not coded; these numbers are pilot
estimates, not final prevalence.

## 1. Reliability (Round 1, n=40)

Source: `kappa_round1_results.txt` (`kappa_round1.py`, seed 42, 2,000
bootstrap resamples).

| Quantity | Value | 95% bootstrap CI |
|---|---:|---:|
| `primary_theme`, 7 categories (unrelated included) | **κ = 0.955** | [0.850, 1.000] |
| Gate `related` 0/1 | **κ = 0.946** | [0.827, 1.000] |
| `primary_theme`, both-related only (n=14) | **κ = 1.000** | [1.000, 1.000] |
| `performance_related` flag | κ = 0.655 | — |
| `sync_async_related` flag | κ = 1.000 | — |
| `lifecycle_related` flag | κ = 0.844 | — |
| `testing_related` flag | κ = 1.000 | — |
| `ast_expressible` | κ = 0.867 | — |

Observed agreement on the 7-category primary theme is **39/40 = 97.5%**.
The single disagreement is `ghd:12090`: Rater A = `unrelated`, Rater B =
`security`.

## 2. Frame precision (pilot, n=60)

Frame precision is the share of sampled threads that are actually about how
FastAPI supplies things to route handlers through dependencies.

| Rater basis | Related | Frame precision | Wilson 95% CI |
|---|---:|---:|---:|
| Rater A, Round 0 + Round 1 | 25/60 | **41.7%** | [30.1, 54.3] |
| Rater A Round 0 + Rater B Round 1 (sensitivity) | 26/60 | **43.3%** | [31.6, 55.9] |
| Rater A, Round 1 only | 14/40 | 35.0% | [22.1, 50.5] |
| Rater B, Round 1 only | 15/40 | 37.5% | [24.2, 53.0] |

The strict match rule raised the related share from the exploratory first-draw
figure, but **most sampled threads are still unrelated**. The paper must report
this separately; theme shares below use related threads only.

## 3. Theme coverage over related threads (pilot, Rater A, n=25)

Coverage follows Amendment 4: a theme covers a related thread if it is the
primary theme, a secondary theme, or its flag is set.

| Theme | Covered / related | Share | Wilson 95% CI |
|---|---:|---:|---:|
| Composition | 11/25 | **44.0%** | [26.7, 62.9] |
| Scope / lifecycle | 7/25 | **28.0%** | [14.3, 47.6] |
| Injection | 7/25 | **28.0%** | [14.3, 47.6] |
| Security | 4/25 | **16.0%** | [6.4, 34.7] |
| Sync / async | 3/25 | **12.0%** | [4.2, 30.0] |
| Performance | 3/25 | **12.0%** | [4.2, 30.0] |
| Testing | 1/25 | **4.0%** | [0.7, 19.5] |

Rater B Round 1 sensitivity (related n=15): composition 10/15, scope 4/15,
sync/async 3/15, injection 2/15, security 3/15, performance 1/15, lifecycle
4/15, testing 1/15.

## 4. What this means for the 5% rule

The pilot is **provisional** and cannot decide the 5% rule. With 25 related
threads, 5% is about 1.25 threads, so the interval is wide. In this pilot,
performance and sync/async each cover 12% of related threads, above 5%; the
branch that moves P1/P2 to an exploratory appendix is therefore **not
triggered by the pilot**. The full 300-thread sample decides it.

## 5. Caveats

- The full 300-thread sample is drawn and frozen but not fetched or coded.
- Round 0 is a codebook-formation round, not an independent double-coded
  reliability round.
- The codebook was drafted with LLM assistance and reviewed row by row by
  Rater A; Rater B's written review is in `../handoff_raterB/`. The LLM pass is
  sealed and is not human coding.
- Posts are public; the paper paraphrases rather than quotes, and Stack
  Overflow quotes need CC BY-SA attribution.
