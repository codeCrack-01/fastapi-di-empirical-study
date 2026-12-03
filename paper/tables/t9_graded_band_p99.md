**RQ3: p99 latency across the graded band (600-900 req/s), median of all 48 measurement cells per arm.**  
_tab:graded_

| Strategy | Sync p99 (ms) | Async p99 (ms) |
|---|---|---|
| No DI (direct) | 8.0 | 12.0 |
| FastAPI Depends | 18.5 | 12.5 |
| Middleware / request.state | 17.5 | 24.5 |
| dependency-injector | 7.5 | 10.5 |
| Dishka | 25.0 | 33.5 |

> Median over every measurement cell in the band; no cell is excluded. Lower is better; the no-DI baseline is the reference.
