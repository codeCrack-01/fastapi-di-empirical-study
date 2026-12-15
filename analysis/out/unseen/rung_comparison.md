# L0-L5 against the runtime key on the 24 T apps

No analyzer change. Each rung filters the analyzer provider set by its `attached` form: L0 default parameter, L1 adds inline `Annotated`, L2 alias `Annotated`, L3 decorator/`add_api_route`, L4 router/include/app, L5 adds transitive. Analyzer `default_param` also includes module-qualified defaults, so this L0 is slightly wider than the study L0. Matched routes only; route-level positive means at least one dependency; pair key is file + line + final name, external by final name. Post hoc: instance names normalised.

| Rung | Routes with deps (runtime) | Routes with deps (analyzer) | Route TP | Route FP | Route FN | Route recall | Route precision | Pair TP | Pair FN | Pair FP | Pair recall | Pair precision |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| L0 | 278 | 250 | 250 | 0 | 28 | 89.93% | 100.00% | 140 | 365 | 127 | 27.72% | 52.43% |
| L1 | 278 | 251 | 251 | 0 | 27 | 90.29% | 100.00% | 141 | 364 | 127 | 27.92% | 52.61% |
| L2 | 278 | 251 | 251 | 0 | 27 | 90.29% | 100.00% | 141 | 364 | 127 | 27.92% | 52.61% |
| L3 | 278 | 272 | 272 | 0 | 6 | 97.84% | 100.00% | 144 | 361 | 147 | 28.51% | 49.48% |
| L4 | 278 | 272 | 272 | 0 | 6 | 97.84% | 100.00% | 144 | 361 | 147 | 28.51% | 49.48% |
| L5 | 278 | 272 | 272 | 0 | 6 | 97.84% | 100.00% | 203 | 302 | 147 | 40.20% | 58.00% |

L5 minus L0: route recall +7.91 points, route precision +0.00, pair recall +12.48, pair precision +5.57.
