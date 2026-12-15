# Task 1 v2 — runtime dependency-tree validation

Date: 2026-12-06
Status: mechanical; no human check.
Pass rule: `passrule.md`, written before the v2 run.

## Deviations (comparison/runner only)

1. The first v2 comparison read baseline handler fields from v0.5. v0.5 has no
   persisted route handlers, so baseline TP was 0 everywhere. Fixed to v0.4;
   the original output is kept as `per_app_join_key_v1.csv`.
2. Qualified names were reduced to the final callable name for matching because
   the extractors store unqualified provider names. The file path is still
   matched exactly. This is a deviation from the pass-rule key.
3. `_service_of` was first categorised `unresolved_name`; diagnosis showed it is
   reached transitively through `ServiceAuth = Depends(_require_service_token)`.
   Both providers are categorised `include_router_dependencies`.
4. v0.4 stores `Annotated` sites in `annotated_depends`, not in
   `route_handlers.dependency_names`; the comparison adds them where present.
   For vstorm and Azure, v0.4 has no handler-level entries for the imported app
   routes, so baseline TP remains 0. This is real absence, not a key mismatch.
5. The first sample run used `venv/bin/pip`; the workspace path contains an
   apostrophe (`Fall'26`), which broke the pip launcher. The runner uses
   `venv/bin/python -m pip`, and venvs/logs/cache were moved to
   `/home/zain_khan/Documents/fastapi/task1_v2_work` as directed. Analysis
   outputs remain in `analysis/out/detect_v1/task1_v2/`.

No extractor code, corpus file, or earlier output was modified.

## Step 1 — vstorm diagnosis

`vstorm_key_diagnosis.csv` lists 10 runtime pairs with runtime identity and the
extractor set; `vstorm_misses.csv` lists all 26 missed pairs.

- Runtime: 21 routes, 38 pairs.
- Baseline: 0 route handlers in `src/pydantic_ai_backends/remote/server.py`;
  the 34 baseline handlers in the repo are under `examples/`, not the imported
  package app. TP 0 is **real absence**, not a join-key mismatch.
- Alias-aware: 12 matched pairs, all `_authorized_session`.
- 26 missed pairs: `_service_of` 19 and `_require_service_token` 7.
- Mechanical category: `include_router_dependencies` 26. The seven direct pairs
  are `_require_service_token`; the nineteen `_service_of` pairs are reached
  transitively through `ServiceAuth`. The extractor does not follow
  route-decorator dependency chains.

Key rule used: `(path relative to repo root, final callable name)`; exact
qualified names are unavailable on the extractor side.

## Step 2 — sample screening

- Screened: **1,489** repos with a requirements file/pyproject, a module-level
  `FastAPI()` or documented factory, and no heavy package.
- Lowest tercile by direct requirement count: **496** repos.
- Sample 30, seed 42: `sample30.csv`.
- Extras: vstorm, Azure, Ciiceronee, Johnson.
- Heavy exclusion list is frozen in `passrule.md`.

## Step 3 — comparison

| App | Routes | Pairs | Baseline TP/FP/FN | Baseline P/R | Alias TP/FP/FN | Alias P/R | Alias handler exact |
|---|---:|---:|---:|---:|---:|---:|---:|
| vstorm | 21 | 38 | 0/0/38 | 0.0000 / 0.0000 | 12/0/26 | 1.0000 / 0.3158 | 2/21 |
| azure | 22 | 62 | 0/0/59 | 0.0000 / 0.0000 | 58/0/1 | 1.0000 / 0.9831 | 21/22 |
| schniggie__openapi-anything | 19 | 51 | 19/0/16 | 1.0000 / 0.5429 | 35/0/0 | 1.0000 / 1.0000 | 19/19 |
| mishmaa__VerityAI | 2 | 0 | 0/0/0 | 0.0000 / 0.0000 | 0/0/0 | 0.0000 / 0.0000 | 2/2 |
| dhananjay8__fortinet-job-service | 0 | 0 | 0/0/0 | 0.0000 / 0.0000 | 0/0/0 | 0.0000 / 0.0000 | 0/0 |

Pooled over pairs (5 imported apps): baseline **TP 19, FP 0, FN 113,
precision 1.0000, recall 0.1439**; alias-aware **TP 105, FP 0, FN 27,
precision 1.0000, recall 0.7955**.

Average over apps: baseline precision 0.2000, recall 0.1086; alias-aware
precision 0.6000, recall 0.4598. Apps with zero dependency pairs contribute 0
by convention; this average is dragged down by the two zero-pair apps. The
pair-level pooled figure is the pre-registered one.

Miss categories (available apps): vstorm `include_router_dependencies=26`;
Azure `join_key_mismatch=1`; sample apps have no missed pairs.

## Selection bias

Apps were selected for light installs; results may not represent the corpus.
The four known apps are extras, not part of the 30.

## Failures and skips

- 20 of 30 sampled repos: install failure or 10-minute install timeout.
- 7 of 30 sampled repos: import failure (missing FastAPI in a zero-dependency
  pyproject, missing packages, or factory/config errors).
- Ciiceronee: install exceeded 30 minutes.
- Johnson: install exceeded 20 minutes.
- Azure: imported successfully through the Task 1 venv; the v2 sample install
  itself timed out, so the existing import is reused and recorded as a
  deviation.
- vstorm: imported; baseline stored no route handlers for the factory-defined
  package routes.
- Full reasons and minutes: `skipped_apps.csv`; raw results:
  `run_results.json`.

## Extractor flaws detected (not fixed)

1. Baseline v0.4/v0.5 does not represent route handlers defined inside a
   factory such as `create_app`; vstorm baseline TP is 0/38.
2. Baseline v0.4 does not resolve `Annotated` type aliases used on handler
   parameters; Azure baseline TP is 0/59.
3. The alias-aware extractor does not follow route-decorator dependency chains
   such as `dependencies=[ServiceAuth]`; vstorm misses 26/38 pairs.
4. The alias-aware extractor does not follow all `include_router`/decorator
   transitive dependencies; the vstorm misses are one instance.
5. Provider names are stored unqualified, so exact qualified-name comparison is
   unavailable; the v2 comparison reduces to the final component and keeps the
   path exact.
6. The mixed v0.4/v0.5 extraction split causes apparent baseline misses: v0.5
   has no persisted route handlers, v0.4 lacks alias resolution.

## Verdict

Sanity check only.
