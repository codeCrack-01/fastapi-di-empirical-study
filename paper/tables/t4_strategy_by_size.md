**RQ1: strategy prevalence by project size quartile.**  
_tab:by_size_

| Quartile | Files importing FastAPI | n | S1 % | S2 % | S3 % | S4 % | Core construct % |
|---|---|---|---|---|---|---|---|
| Q1 | 2–3 | 544 | 62.68 | 33.64 | 3.68 | 0.00 | 34.74 |
| Q2 | 3–6 | 544 | 43.38 | 49.63 | 6.80 | 0.18 | 53.86 |
| Q3 | 6–13 | 544 | 24.08 | 69.67 | 5.70 | 0.55 | 74.63 |
| Q4 | 13–493 | 547 | 9.32 | 75.50 | 14.63 | 0.55 | 88.85 |

> Size proxy is the number of production files importing FastAPI. Pearson correlation between size and core-construct count: r = +0.584 (Spearman rho = +0.616); both computed from the frozen corpus, n = 2,179. 68.4% of repositories have zero GitHub stars.
