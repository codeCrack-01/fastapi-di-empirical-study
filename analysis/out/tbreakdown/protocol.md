# Protocol: error breakdown on recorded T outputs

Rules fixed before reading the recorded outputs. No analyzer run, no T app
re-run, no frozen-file change, no deletion under `analysis/out`. Counts only;
no recommendation.

## Inputs

- Runtime key: `analysis/out/unseen/results/T_B0|T_B1_9|T_B10/<repo>.json`.
- Predictions: `analysis/out/unseen/analyzer_v21/T_B0|T_B1_9|T_B10/<repo>.json`.
- These are the already-recorded outputs of the 24 T successes.

## Comparison key

Same as the parent comparison: matched routes by `(path, methods with HEAD
dropped)`, excluding FastAPI built-in docs routes and non-HTTP routes; provider
pairs by definition file + line + final name, external providers by final name;
runtime instance names (`<Class object at 0x...>`) normalised to the class name.
An absent provider is a runtime pair whose strict key is not in the analyzer
pair set and whose final name is not in the analyzer final-name set for that
route. An extra is the reverse. Expected counts: 221 absent, 66 extra; if the
recorded data does not reproduce them, stop and report the mismatch.

## Q1 absent providers, first match wins

a) **third-party**: runtime provider file is not under the app's repo copy.
b) **alias or re-export**: file under the repo, and the provider's final name is
   imported under a different local name (`from X import name as alias`) or
   re-exported through an `__init__.py` anywhere in the repo.
c) **factory or closure**: the recorded qualified name contains `<locals>`, or
   the defining function is nested inside another function.
d) **conditionally selected**: the route handler contains an `if`/`if`
   expression whose test mentions `settings`, `os.environ` or `environ`, and the
   provider's final name appears in that branch.
e) **class instance or callable object**: the original recorded name contains
   `object at 0x`, or the resolved definition is a `class`.
f) **file the analyzer did not parse**: runtime file is under the repo but is
   not a `.py` file in a parsed location (under a skipped directory or test
   rule), or fails to parse.
g) **other**.

Report counts per class and per app.

## Q2 extras

a) **declared but not used at runtime on the exercised routes**: the analyzer
   provider is a declaration slot on a matched route and runtime has no
   corresponding provider (this is the class for empty-name unresolved
   declarations).
b) **duplicate of a correct edge at a different position**: same final name
   exists as a correct runtime edge on the route but at another strict position.
c) **overridden at runtime**: the repo applies `dependency_overrides` to that
   provider in the runtime path.
d) **other**.

First match wins in the order a, b, c, d.

## Q3 L0-L5

Rungs filter analyzer providers by `attached`:
L0 default_param; L1 + inline_annotated; L2 + alias_annotated; L3 +
route_decorator/add_api_route; L4 + router/include_router/app; L5 + transitive.
Strict key as above; loose key = final name only. Matched routes only.
Report recall and precision pooled and per app, strict and loose, and the number
of apps with recall above 50% at each level (strict and loose separately).

## Q4

Apps with zero recovered dependencies = apps with zero strict true positives at
L5. Top three apps by share of the 221 absent providers.

## Q5 sample

Draw 15 absent and 15 extra items with `random.Random(7)`, at most 3 items per
app per group. `sample.csv` columns: `item_id,repo,route,pair,class`. No code
context and no labels beyond the assigned class.
