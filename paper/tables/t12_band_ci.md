**RQ3: bootstrap uncertainty for graded-band p99 latency.**  
_tab:band_ci_

| Strategy (model) | Median p99 (ms) | 95% bootstrap CI | 50% central interval |
|---|---|---|---|
| No DI (direct) (sync) | 8.0 | [7.0, 9.5] | [8.0, 9.0] |
| No DI (direct) (async) | 12.0 | [10.0, 13.0] | [11.0, 12.5] |
| FastAPI Depends (sync) | 18.5 | [15.0, 20.5] | [16.0, 19.5] |
| FastAPI Depends (async) | 12.5 | [10.0, 15.0] | [11.0, 14.0] |
| Middleware / request.state (sync) | 17.5 | [16.0, 21.5] | [16.5, 20.5] |
| Middleware / request.state (async) | 24.5 | [18.0, 30.5] | [18.5, 29.5] |
| dependency-injector (sync) | 7.5 | [6.0, 8.5] | [7.0, 8.0] |
| dependency-injector (async) | 10.5 | [8.0, 12.0] | [9.0, 11.0] |
| Dishka (sync) | 25.0 | [23.0, 27.0] | [23.5, 26.0] |
| Dishka (async) | 33.5 | [27.0, 38.0] | [30.0, 35.0] |

> 20,000 resamples of the 48 measurement cells in the band, percentile method. Confidence intervals describe measurement repetition only and do not account for the shared host.
