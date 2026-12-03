# Maintainability analysis plan (frozen)

**Date:** 2026-10-28
**Status:** Frozen before any full-corpus run. The 57-repository pilot is exploratory.

## 1. Estimand

Repositories with at least one core DI construct (S2, S3 or S4) versus repositories with none (S1), compared on structural proxies for maintainability. This is a repository-level association, not a causal effect.

## 2. Cohort

All 2,179 accepted repositories from corpus/manifest.json. Primary analysis: all accepted repositories. Sensitivity: exclude S3 and S4 repositories in a clearly labelled sensitivity analysis, not in the primary group.

## 3. Production-file exclusions

- Exclude files under tests/, test/, __pycache__, .venv, venv, node_modules.
- Exclude files identified as test code by corpus/filter.py test indicators.
- Exclude vendored or generated files (paths containing vendor/, generated/, migrations/).
- Exclude files that radon cannot parse; report the count and proportion.

## 4. Outcomes (primary)

1. Average cyclomatic complexity per function (radon cc).
2. Repository-level coupling proxy: count of internal relative imports divided by number of production files.

## 5. Outcomes (exploratory)

- Maintainability Index per file, averaged (radon mi). Reported as exploratory because it incorporates complexity-related source metrics and is not independent of outcome 1.
- Change frequency / code churn (secondary, requires git history; deferred).

## 6. Covariates

- log(repository size in production Python files).
- Repository age in months.
- Star count (log-transformed).
- GitHub owner (random intercept if enough distinct owners and clusters).

## 7. Statistical models

- Primary: OLS with outcomes as dependent variables, group as predictor, covariates as controls.
- Sensitivity: mixed-effects model with owner-level random intercept if feasible.
- Missing data: complete-case analysis; report counts and proportions of missing values.

## 8. Multiplicity

Primary family: cyclomatic complexity and coupling proxy (2 tests). Holm correction applied within this family. Maintainability Index is exploratory and reported separately without correction. Repository file count is a covariate, not an outcome.

## 9. Sensitivity analyses

- Exclude S3 and S4 repositories.
- Exclude repositories with fewer than 5 production files.
- Use SLOC-weighted complexity instead of simple mean.
- Report upper-tail complexity (90th percentile function complexity) in addition to the mean.

## 10. What would change the conclusion

If the size-adjusted association disappears under cross-file resolution, repo-level prevalence weighting, or the sensitivity analyses, the maintainability analysis remains feasibility work only.