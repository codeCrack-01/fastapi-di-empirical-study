# Maintainability: secondary analysis (insert into the manuscript)

## Methods (insert after the graph analysis subsection)

We have added a small maintainability analysis as a secondary study on a stratified subset of 57 repositories: 30 with no core DI constructs and 27 with at least one, matched by size quartile. We have analysed each repository with radon 6.0.1 and have recorded average cyclomatic complexity per function, the Maintainability Index per file (averaged), a crude internal-import count as a coupling proxy, and repository size in Python files. We have compared the two groups with Mann-Whitney U tests and with ordinary least squares models that control for the logarithm of repository size. We treat these as structural proxies for maintainability, not as direct measures of maintenance activity.

## Results (insert as a new subsection)

Average cyclomatic complexity and Maintainability Index do not differ between the two groups in the unadjusted comparison (Mann-Whitney p = 0.393 and p = 0.215). After controlling for log(repository size), repositories with core DI constructs show lower average complexity (size-adjusted model p = 0.038) and higher Maintainability Index (size-adjusted model p = 0.013). The internal-import proxy does not differ (p = 0.345). The two significant outcomes are not independent evidence, because radon's Maintainability Index incorporates complexity-related source metrics.

## Discussion (insert as a short paragraph)

The size-adjusted association between DI usage and better structural properties is consistent with the trend reported by Razina and Janzen [3], but the sample is small (57 repositories), the grouping is a construct-based proxy rather than a validated strategy label, and the coupling measure is crude. We therefore treat this as a promising secondary finding rather than a primary contribution.

## Threats to Validity (insert as a short paragraph)

The maintainability analysis uses a small, non-random subset with construct-based grouping, a crude coupling proxy and no churn data. The Maintainability Index and cyclomatic complexity are not independent metrics. The size-adjusted p-values come from OLS models controlling for log(repository size); they are not corrected for multiple comparisons.