**RQ3: cells meeting the fidelity threshold at the top arrival rate (1200 req/s).**  
_tab:saturation_

| Strategy | Sync cells clean at 1200 | Async cells clean at 1200 |
|---|---|---|
| No DI (direct) | 8/8 | 3/8 |
| FastAPI Depends | 0/8 | 0/8 |
| Middleware / request.state | 0/8 | 0/8 |
| dependency-injector | 8/8 | 0/8 |
| Dishka | 8/8 | 0/8 |

> At 1200 req/s even the no-DI baseline fails in async (3/8 cells), so this band measures the shared machine ceiling, not the strategies.
