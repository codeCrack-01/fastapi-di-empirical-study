**RQ3: relative p99 latency cost against the no-DI baseline in the graded band.**  
_tab:relative_

| Strategy | Sync x no-DI | Async x no-DI |
|---|---|---|
| FastAPI Depends | 2.31x | 1.04x |
| Middleware / request.state | 2.19x | 2.04x |
| dependency-injector | 0.94x | 0.88x |
| Dishka | 3.12x | 2.79x |

> Ratio of the two band medians; 1.00x means equal to the direct baseline in this experiment, not proof of statistical equivalence.
