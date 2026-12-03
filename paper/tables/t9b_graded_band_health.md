**RQ3: measurement health inside the graded band.**  
_tab:graded_health_

| Strategy | Sync cells at fidelity >= 0.95 | Async cells at fidelity >= 0.95 |
|---|---|---|
| No DI (direct) | 48/48 | 48/48 |
| FastAPI Depends | 48/48 | 48/48 |
| Middleware / request.state | 48/48 | 36/48 |
| dependency-injector | 48/48 | 48/48 |
| Dishka | 48/48 | 48/48 |

> Async middleware falls below the fidelity threshold at 900 req/s (0 of 12 cells) and is reported at its degraded value in Table tab:graded.
