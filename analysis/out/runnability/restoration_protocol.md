# Protocol: restoration experiment (non-T attempts, memory-safe)

Rules fixed before running. Environments only: no repo code edits, no analyzer
run, no T app touched.

## Population

Non-usable attempts in `analysis/out/runnability/attempts.csv` whose cell is
**not** `T_B0`, `T_B1_9`, `T_B10`. T apps are skipped entirely: no install,
probe, or analyzer read. Expected population: 73 attempts (D2 44, HARNESS_TEST
1, S2 28). Baseline: 15 usable of the 88 non-T attempts (17.05%); 0 of the 73
by construction.

## Memory safety

One attempt at a time; no parallel installs. A fresh venv and work copy per
attempt, both deleted after its last step. No bulk venv retention. Before each
attempt, available RAM is logged; if available memory is below 2 GB, the run
pauses rather than continuing.

## Steps (cumulative, in order)

**R1 Python version.** Extract the requirement in order: `requires-python`,
`.python-version`, `runtime.txt`, Dockerfile `FROM python:X`, lowest CI matrix
`python-version`. Choose the **lowest installed interpreter that satisfies it**
(most conservative; avoids newer-than-expected interpreters); if none is
declared, keep 3.11. Fresh venv, install (`requirements.txt`, else `pip install
.`), probe. Install limit 20 min, probe 2 min.

**R2 build failure.** If the attempt still fails with a build/compiler error,
install `gcc`, `libpq-dev`, `libffi-dev`, `libssl-dev`, `libxml2-dev`,
`libxslt-dev` if root/package-manager access is available; without root, only
retry if the headers are already present. One retry, same limit.

**R3 timeout.** If the failure is a timeout, retry once with three times the
limit (60 min install, 6 min probe).

**R4 app factory.** If no app object was found, call a zero-argument
`create_app`, `get_application`, `make_app`, `build_app` or `app_factory` one
level deep in the modules already imported; if the result is a FastAPI
instance, read its routes.

**R5 several app objects.** If several FastAPI instances are found, choose the
one named `app`, else the one with the most routes.

"Usable" = import, find an app, read at least one route.

## Report

Cumulative usable rate after each step, per star band, total usable, and
remaining causes in the parent categories. Independent recoveries per step.
No recommendation.
