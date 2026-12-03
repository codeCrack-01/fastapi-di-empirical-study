# Maintainability feasibility study (n = 57)

## Sample

Stratified sample from the 2,179-repository corpus: 30 repositories with no core DI constructs (no_core) and 27 with at least one (has_core), matched by size quartile. Repositories were drawn from study_repos/corpus and analysed with radon 6.0.1.

## Metrics

- Average cyclomatic complexity per function (radon cc -a).
- Maintainability Index per file, averaged (radon mi -s).
- Internal import count (relative imports only, same-file heuristic).
- Repository size (number of Python files).

## Results

| Metric | no_core median (n=30) | has_core median (n=27) | MWU p | Adjusted (log size) p |
|---|---|---|---|---|
| Avg cyclomatic complexity | 3.39 | 3.22 | 0.393 | 0.038 |
| Maintainability Index | 66.14 | 71.61 | 0.215 | 0.013 |
| Internal imports | 0.00 | 0.00 | 0.345 | — |
| Python files | 25.50 | 63.00 | 0.013 | — |

After controlling for log(repository size), has_core repositories show lower average complexity (p = 0.038) and higher Maintainability Index (p = 0.013). The unadjusted comparisons are not significant because has_core repositories are larger.

## Limitations

- Sample size is small (57 repositories) and not randomly selected from the full corpus.
- Group assignment (no_core vs has_core) is a proxy for DI usage, not a validated strategy label.
- Internal import count is a crude coupling proxy and does not capture cross-module dependencies.
- Maintainability Index and cyclomatic complexity are structural proxies, not direct measures of maintainability.
- No change-history or churn analysis was performed.

## Recommendation

The result is promising but preliminary. Coupling and complexity differences after size adjustment suggest that a full study with cross-file resolution, repo-level prevalence, and churn data could yield a defensible maintainability RQ. Until then, the graph-depth analysis remains the more evidence-backed RQ2.