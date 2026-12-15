# Protocol: why open-source FastAPI apps fail to run

Rules fixed before reading any log. Counts only; no app is re-run and no frozen
file is modified.

## Population and sources

An attempt is one repo in one pipeline cell. Sources:

- **S1 (structured records)**: `analysis/out/unseen/results/<cell>/<repo>.json`
  excluding `progress.json`, for cells `D2_g1`, `D2_g2`, `D2_g3`, `D2_g4`,
  `T_B0`, `T_B1_9`, `T_B10`, `HARNESS_TEST`.
- **S2 (earlier logs)**: repos with `*_install.log` or `*_import.log` under
  `/home/zain_khan/Documents/fastapi/task1_v2_work/logs`, one attempt per repo.

Report N for S1 and S2 separately. An attempt has logs when at least one of its
install/import logs exists (S1: `unseen/apps/<repo>/install_*.log` or
`import_*.log`; S2: the `task1_v2_work/logs` pair). If logs are missing for more
than 20% of all attempts, report that and stop.

## Stage: first failure only

Order, first match wins:
1. **clone**: repo clone missing.
2. **dependency resolution**: no installable requirement set, or resolver
   failure (`Could not find a version`, `No matching distribution`,
   `ResolutionImpossible`, `ERROR: No matching distribution`).
3. **install**: install failed for a build or wheel reason
   (`Failed building wheel`, `error: subprocess-exited`, `Building wheel ...
   error`, compiler errors).
4. **import**: install succeeded and the app module could not be imported.
5. **app object**: modules imported but no FastAPI instance was found (or the
   probe reported ambiguity).
6. **startup**: a FastAPI object was created but startup/lifespan raised. The
   pipeline does not run lifespan, so this is expected to be 0.
7. **route listing**: a FastAPI object was found but its route tree could not
   be read.
8. **usable**: everything passed and at least one route exists.

## Second label for import and startup

From the import traceback/log, first match:
- **missing module**: `ModuleNotFoundError`, `No module named`.
- **missing environment variable or settings**: `environment variable`,
  `env var`, `KeyError` with `KEY`/`SECRET`/`TOKEN`, `ImproperlyConfigured`,
  `field required`.
- **database or network connection refused**: `OperationalError`,
  `could not connect`, `Connection refused`, `Name or service not known`,
  `psycopg`, `asyncpg`, `redis`, `kafka`, `mongo`, `elasticsearch`.
- **file or path missing**: `FileNotFoundError`, `No such file or directory`.
- **syntax or version error**: `SyntaxError`, `requires-python`,
  `Requires-Python`, `only supported on Python`, `No module named 'distutils'`.
- **other**: anything else.

## Features (files only)

- **Pinned dependency file**: a lockfile (`poetry.lock`, `Pipfile.lock`,
  `uv.lock`, `pdm.lock`) or a root `requirements*.txt` containing `==`.
- **Docker/compose**: `Dockerfile*`, `docker-compose*.yml/yaml`, or
  `compose.yml/yaml`.
- **Env example**: `.env.example`, `.env.sample`, `.env.template`, or
  `env.example`.
- **Database/ORM package**: any of `sqlalchemy`, `sqlmodel`, `psycopg`,
  `asyncpg`, `pymysql`, `mysqlclient`, `pymongo`, `motor`, `redis`,
  `databases`, `tortoise`, `peewee`, `alembic`, `prisma` in a root
  requirements/pyproject.
- **Python version declared**: `requires-python` in `pyproject.toml`,
  `python_requires` in `setup.py`, `.python-version`, `runtime.txt`, or a
  `FROM python:` line in a Dockerfile.

## Report

Counts per stage, overall and per star band (0, 1-9, 10+); counts per second
label for import/startup; usable rate split by each feature (yes/no).

Hand-check: 20 attempts with second label `other`, random `random.Random(7)`,
print the last 5 log lines of each with no commentary.

## Fixed reading rule

If one or two named causes account for at least half of the non-usable apps,
report as promising; if no single cause exceeds 25%, report as spread thin. No
recommendation beyond that.
