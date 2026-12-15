# Task 1 v2 pass rule — frozen before any v2 run

Date frozen: 2026-12-06
Extractor commit: `e4acdbf` (+ working tree at run time)
Python for analysis: 3.15.2; app venvs: Python 3.11.
Seed: 42. All numbers are mechanical; no human has checked them.

## Ground truth

For each route defined in the repository's **own code**, the ground truth is the
set of dependency callables found by recursively walking `route.dependant` and
collecting every `.call`, including router-level and app-level dependencies.
Third-party routes are excluded by requiring the endpoint source file to be
under the repository root.

## Units and agreement

- **Pair:** `(route, provider)`.
- **Pair-level precision/recall** are computed over pairs.
- **Handler level:** a handler agrees only if its provider set matches the
  runtime provider set exactly.
- **Pooled over pairs:** micro precision/recall over all compared pairs.
- **Average over apps:** unweighted mean of the per-app precision/recall values.
- **Agreement:** pooled pair-level **alias-aware recall ≥ 0.90 AND precision ≥
  0.95**.
- **Partial:** recall 0.70 to <0.90.
- **Fail:** recall <0.70.
- **Validation claim:** requires **≥10 apps imported**. With fewer, the verdict
  is **“Sanity check only”**, regardless of the pooled numbers.

## Normalised key (fixed before rerun)

`(path relative to repo root, qualified name)`.

- Relative path is the source file containing the callable (or the class for an
  instance), relative to the repository root.
- Qualified name is `module.qualname` when available, else `qualname`, else
  `name`.
- For a callable class instance (for example an `OAuth2PasswordBearer`
  instance), use the **class name** and the line where the instance is created.
  If the creation line cannot be recovered mechanically, use the class source
  file and class definition line and mark `instance_line_unresolved=yes`.
- Do not fall back to bare function names when a qualified name exists, except
  for the explicitly reported sensitivity check.

## Heavy-package exclusion list (fixed now)

A repository is excluded from the 30-repo sample if any direct requirement
starts with one of:

`torch, tensorflow, jax, jaxlib, transformers, opencv-python,
opencv-contrib-python, opencv-python-headless, spacy, scikit-learn, sklearn,
pandas, numpy, scipy, matplotlib, seaborn, xgboost, lightgbm, catboost, onnx,
onnxruntime, keras, paddlepaddle, mxnet`.

This list is frozen and must not be tuned after seeing results.

## Sample selection

1. Screen the 2,179 repos for:
   - a requirements file or `pyproject.toml`;
   - a module-level `FastAPI()` instance or a documented factory
     (`create_app`/`make_app`/`build_app`);
   - no heavy package from the exclusion list.
2. Count direct requirement lines (non-comment, non-option).
3. Keep the lowest tercile by that count.
4. Sample **30** with seed 42.
5. Add vstorm, azure, ciiceronee, and johnson as **extras**, not counted in the
   30.

## Runtime budgets and rules

- Fresh venv per repo at the recorded commit.
- Install budget: 10 minutes per repo.
- Import budget: 2 minutes per repo.
- Up to 4 repos in parallel.
- Allowed network: pip and git only. No calls to external services.
- Dummy environment variables are allowed; every key and value is logged.
- Do not patch app source.
- On install/import failure: log reason and minutes, move on. At most one retry
  per repo.
- Azure gets the existing 30-minute install budget; include if it imports.

## Fixed miss categories

For every missed runtime pair, assign exactly one:
`join_key_mismatch, dynamic_factory, include_router_dependencies,
third_party_callable, instance_callable, class_callable, unresolved_name,
name_collision, other`.

`human_reason` is left empty. No agent interpretation of the category beyond
the mechanical assignment.

## Deviation rule

If the comparison script has a bug, fix only the comparison script. Keep the
original output and record the fix as a deviation in `report.md`.
