# L0-L5 versus the runtime key, and the absent/extra provider types (T)

No analyzer change. Same 24 T apps. Rungs filter the analyzer provider set by its `attached` form: L0 = default parameter; L1 adds inline `Annotated`; L2 alias `Annotated`; L3 decorator/`add_api_route`; L4 router/include/app; L5 adds transitive. Analyzer `default_param` also includes module-qualified defaults, so this L0 is slightly wider than the study L0. Matched routes only. Route-level positive = the route has at least one dependency. Pair key = file + line + final name; external providers by final name. Post hoc: runtime instance names normalised.

## Route and pair metrics by rung

| Rung | Routes with deps (runtime) | Routes with deps (analyzer) | Route TP | Route FP | Route FN | Route recall | Route precision | Pair TP | Pair FN | Pair FP | Pair recall | Pair precision |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| L0 | 278 | 250 | 250 | 0 | 28 | 89.93% | 100.00% | 140 | 365 | 127 | 27.72% | 52.43% |
| L1 | 278 | 251 | 251 | 0 | 27 | 90.29% | 100.00% | 141 | 364 | 127 | 27.92% | 52.61% |
| L2 | 278 | 251 | 251 | 0 | 27 | 90.29% | 100.00% | 141 | 364 | 127 | 27.92% | 52.61% |
| L3 | 278 | 272 | 272 | 0 | 6 | 97.84% | 100.00% | 144 | 361 | 147 | 28.51% | 49.48% |
| L4 | 278 | 272 | 272 | 0 | 6 | 97.84% | 100.00% | 144 | 361 | 147 | 28.51% | 49.48% |
| L5 | 278 | 272 | 272 | 0 | 6 | 97.84% | 100.00% | 203 | 302 | 147 | 40.20% | 58.00% |

L5 minus L0: route recall +7.91 points, route precision +0.00, pair recall +12.48, pair precision +5.57.

L0 95% CI: pair recall 24.00-31.78, pair precision 46.45-58.35, route recall 85.83-92.94.
L5 95% CI: pair recall 36.01-44.53, pair precision 52.77-63.06, route recall 95.37-99.01.

## Post hoc: type of the 221 absent and 66 extra providers

Definitions, fixed after inspecting the pairs: framework security/OAuth2 by name or `fastapi.security` module; class-based when the name resolves to a `class` in the app source (or analyzer kind is class/instance); file not reached when the runtime file never appears in that app's analyzer output at all; another app object when the route instance comes from a different app; other otherwise.

| Type | 221 absent | 66 extra |
|---|---:|---:|
| framework security/OAuth2 | 68 | 0 |
| class-based Depends | 6 | 0 |
| file not reached | 0 | 0 |
| another app object | 0 | 0 |
| other | 147 | 66 |
| **total** | **221** | **66** |

Post hoc notes:

- 207 of the 221 absent providers are in `Secure-Sleuths__DHRUVA`: `HTTPBearer` 68 (framework security), `_check` 87, `verify_jwt` 60. The remaining 14 are `Page` 6 (class-based, `Thepizzapie__BuildersGate`) and `HTTPBearer` 8 (`mrwogu__factory-droid-openai`).
- `_check` is a closure returned by `require_role(...)`; the analyzer does not resolve nested factory closures. `verify_jwt` misses occur on routes where the analyzer emitted an unnamed (`""`) provider instead of the named function.
- All 66 extras are empty-name analyzer providers (`@ unres`), 66 of 66 classified other; they are unresolved placeholders on routes where the runtime key has named providers.
- If "file not reached" is read per route rather than per app, the 147 other absent providers move to that bucket (the analyzer route has no provider from `src/api/auth.py`); at app level the file is reached (49 providers), so the table reports 0.
- "Another app object" is 0 among these 221/66. The route-level version of that problem is the 60 pairs on unmatched routes outside this breakdown (59 routes in `oodaooda__watchTower`).

Answer to the question: yes. L5 beats L0 at both levels on the same apps: route recall +7.91 points (precision stays 100%), pair recall +12.48 points and pair precision +5.57 points. The absolute pair recall remains low (40.20%), but the relative ordering survives.
