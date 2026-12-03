**RQ3: relative cost of each strategy against the no-DI baseline.**  
_tab:ratio_ci_

| Strategy (model) | Ratio to no DI | 95% bootstrap CI | Verdict |
|---|---|---|---|
| FastAPI Depends (sync) | 2.31x | [1.67, 2.60] | slower than no DI |
| FastAPI Depends (async) | 1.04x | [0.83, 1.40] | not separated |
| Middleware / request.state (sync) | 2.19x | [1.78, 2.75] | slower than no DI |
| Middleware / request.state (async) | 2.04x | [1.38, 2.86] | slower than no DI |
| dependency-injector (sync) | 0.94x | [0.74, 1.07] | not separated |
| dependency-injector (async) | 0.88x | [0.67, 1.10] | not separated |
| Dishka (sync) | 3.12x | [2.56, 3.47] | slower than no DI |
| Dishka (async) | 2.79x | [2.23, 3.45] | slower than no DI |

> Verdict 'not separated' means the interval covers the baseline; it is not a claim of equivalence. Ratios within 10% of 1.00 are treated as overlapping.
