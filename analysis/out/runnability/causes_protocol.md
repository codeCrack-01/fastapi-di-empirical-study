# Protocol: runnability causes follow-up

Rules fixed before reading any log. Counts only; no app is re-run.

## 1. Meaning of "usable"

The pipeline imports candidate modules, finds `fastapi.FastAPI` instances, and
reads `route.dependant` for route/provider truth. It never calls application
startup handlers or the lifespan context. "Usable" therefore means: the module
imported, a FastAPI object was found, and at least one route was read. It does
not mean the app would serve traffic.

## 2. Stage tables

From `analysis/out/runnability/attempts.csv`, separated by source S1 (187) and
S2 (30), using the stage already assigned by the fixed rules of the parent
protocol.

## 3. Install and dependency-resolution last error

For attempts whose stage is `install` or `dependency resolution`, the log is the
attempt's install logs (`install_1.log`, `install_2.log`, `fastapi_1.log`,
`fastapi_2.log` for S1; `<repo>_install.log` for S2). The "last error" is the
last non-empty line matching `error|failed|could not|no matching|requires|
timed out|timeout|conflict`; if none, the last non-empty line.

Patterns, first match wins:
1. **no dependency manifest found**: `neither .* nor .* found`,
   `does not appear to be a Python project`, `No such file or directory:
   'requirements.txt'`.
2. **Python version mismatch**: `requires a different Python`, `Requires-Python`,
   `requires-python`, `not in '>=`, `not in '<`, `Python version`.
3. **package build failure**: `Failed building wheel`, `error: subprocess-exited`,
   `fatal error:`, `error: command`, `CMake Error`, `maturin`, `cargo`,
   `pg_config`, `\.h: No such file`, `undefined reference`, `No module named
   'distutils'`.
4. **version conflict between requirements**: `ResolutionImpossible`,
   `conflict is caused by`, `The conflict is caused by`, `Cannot install`,
   `depends on`.
5. **package not found, yanked or private**: `No matching distribution`,
   `Could not find a version`, `yanked`, `not available`, `404`, `403`, `401`.
6. **VCS or local-path dependency**: `git+`, `ssh://`, `file://`, `-e .`,
   `@ file:`, `could not read Username`, `Repository not found`.
7. **timeout**: `TIMEOUT after`, `Read timed out`, `timed out`.
8. **other**: anything else.

## 4. App-object failures

For attempts whose stage is `app object`, scan the repo AST for calls whose
final name is `FastAPI`. Rules, first match wins:
1. **no FastAPI call in the repo**: zero calls.
2. **app created inside a factory function**: at least one call is inside a
   `def`/`async def` body.
3. **several FastAPI objects and none chosen**: more than one call.
4. **app in a path the importer could not reach**: the import log contains
   `ModuleNotFoundError`/`ImportError` for a candidate module and a module-level
   FastAPI call exists.
5. **other**.

## 5. Other cases

"Other" cases are attempts classified `other` in step 3 or step 4. Draw 20 with
`random.Random(7)`; if fewer than 20 exist, take all. Print the last five lines
of the relevant log (install log for step 3, import log for step 4), with no
commentary.
