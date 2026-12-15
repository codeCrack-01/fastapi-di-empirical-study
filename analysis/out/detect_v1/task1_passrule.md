# Task 1 pass rule — frozen before run

Date frozen: 2026-12-06
Status: written before any Task 1 runtime comparison was run.

## Pass rule

Agreement = **recall ≥ 0.90 and precision ≥ 0.90**, computed per app and pooled
(micro) against the runtime `route.dependant` dependency sets.

With four apps, report counts and Wilson intervals; make no claims of
statistical significance. A skipped app is logged and excluded from pooled
counts; coverage (apps imported / 4) is reported.

## Definitions

- **Runtime dependency set:** for each own-code route, recursively walk
  `route.dependant.dependencies` and collect every `.call` callable, including
  router-level and app-level dependencies.
- **Own-code route:** an `APIRoute` whose endpoint module file is under the app
  repository root. Third-party routes and mounts are excluded.
- **Extractor set:** dependency callables recorded for the same route by
  (i) the baseline extractor and (ii) the alias-aware extractor.
- **Match:** primary by callable `__name__`; module-qualified matching is a
  sensitivity check. Duplicate-name collisions are logged.
- **Precision:** TP / (TP + FP), where FP are extractor-only dependencies.
- **Recall:** TP / (TP + FN), where FN are runtime-only dependencies.

## Stop conditions

- If an app cannot import within 30 minutes, log the reason and skip it.
- If a route cannot be matched to an extractor handler, record it as a route
  mismatch; do not drop it silently.
- Do not patch app source.
- Every dummy environment variable is logged.
- No external network calls to services; pip installs from the standard package
  registry are allowed.
- All writes go under `analysis/out/detect_v1/`.

All numbers are mechanical; no human check.
