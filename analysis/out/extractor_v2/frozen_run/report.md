# Frozen extractor v2 corpus run

Date: 2026-12-06
Frozen tag: `extractor-v2-frozen`
Frozen commit: `1cbae26`
Frozen hashes: `analysis/out/extractor_v2/frozen.json`
All numbers mechanical. No interpretation.

## Run definitions

- **Primary:** excludes route files whose path contains
  `examples/`, `example/`, `docs/`, `demo/`, `tests/`, or `test/`.
- **Sensitivity:** excludes only files marked `is_test = true` in the v0.4
  reports.

## Counts

| Metric | Primary | Sensitivity |
|---|---:|---:|
| Repos processed | 2,179 | 2,179 |
| Repos with ≥1 route | 2,157 | 2,173 |
| Handlers | 127,322 | 127,891 |
| Async handlers | 78,910 | 79,239 |
| Sync handlers | 48,412 | 48,652 |
| Dependency edges | 175,991 | 176,316 |
| Handlers with zero dependencies | 56,078 | 56,508 |
| Zero-dependency handler share | 44.0442% | 44.1845% |
| Async handlers reaching ≥1 sync provider | 17,281 | 17,334 |
| Async-handler sync-provider share | 21.8996% | 21.8756% |
| UNRESOLVED records | 663 | 666 |
| Run time | 581.15 s | 598.63 s |

## UNRESOLVED by reason code

| Reason code | Primary | Sensitivity |
|---|---:|---:|
| `dynamic_route_construction` | 468 | 469 |
| `getattr_or_computed_attribute` | 93 | 93 |
| `no_route_object` | 102 | 104 |

## Source files

- `counts_primary.json`
- `counts_sensitivity.json`
- `corpus_parallel.py`
