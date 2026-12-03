**Corpus construction funnel, in execution order.**  
_tab:funnel_

| Filter stage | Excluded | Remaining |
|---|---|---|
| Candidate repositories from the dependency graph | -- | 5,000 |
| E2 excluded: fork or archived | 800 | 4,200 |
| E3 excluded: last push older than 60 months | 0 | 4,200 |
| Excluded: clone failed or timed out | 224 | 3,976 |
| E1 excluded: no production file imports FastAPI | 516 | 3,460 |
| E4 excluded: fewer than 2 production files import FastAPI | 1,281 | 2,179 |
| Accepted (all four rules passed) | 2,179 | 2,179 |

> E2/E3 apply metadata available before cloning; E1/E4 require the cloned tree.
