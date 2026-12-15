# Protocol: T breakdown follow-up

Rules fixed before reading. No analyzer re-run; no frozen-file change. Counts
only.

## Q1 per-app L5

For the T apps with at least one runtime provider pair on a matched route
(route key = path + methods with HEAD dropped; built-ins and non-HTTP excluded):
runtime pairs = strict TP + strict FN on matched routes; misses = strict FN;
extras = strict FP. Strict key = file + line + final name (external by final
name); loose key = final name only. Recall and precision for both keys, per
app and pooled. "Pooled without Secure-Sleuths" is computed by removing that
app from the pooled totals and is labelled post hoc.

## Q2 no-pair apps

Apps with runtime pairs = 0. Reason, first match wins:
- **no Depends in the app**: no non-test source file contains `Depends(` or
  `Security(`.
- **app did not run**: the runtime record has no entry or no routes.
- **capture failed**: source contains `Depends(`/`Security(` but the runtime key
  has zero pairs.
- **other**: source files cannot be read or none exist.

## Q3 Secure-Sleuths class c and g

From the recorded absent-provider list (same keys as the parent breakdown).
For class c (87) and class g (60): distinct provider definitions
(file + line + recorded qualified name), distinct source files, and distinct
code idioms by this rule:
- **decorator-generated**: the provider definition carries a decorator.
- **closure returning a function**: the definition is nested inside a function
  and the parent returns that name.
- **class with `__call__`**: the definition is a class with a `__call__` method.
- **other**: none of the above.
Report distinct definitions per idiom and the number of idiom classes present.

## Q4 runtime key construction

Describe from the probe: import-time introspection, not exercised requests.
