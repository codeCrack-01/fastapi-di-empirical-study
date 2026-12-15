# Protocol: app-root correction pass for the 59 restoration failures

Written before running. This is a separate correction pass, not a rerun of
R1–R5 and not a change to the published restoration result.

## Population

The 59 attempts in `analysis/out/runnability/restoration_results.jsonl` with
`recovery = 0`:

- 33 install failures.
- 26 installs that succeeded but the root probe found no app/routes.

T apps are excluded. No analyzer is run. No repository code is edited.

## Why

The R1 probe runs from the repository root and scans only the root and
`src/`. Many apps live under `backend/`, `apps/`, `services/`, or a monorepo
subproject. The root requirements file also often differs from the
application's own requirements file. A root-only probe therefore measures the
harness, not whether the app can run.

## App discovery

- Walk the repository, excluding `tests`, `test`, `examples`, `example`,
  `docs`, `docs_src`, `scripts`, `migrations`, `alembic`, `node_modules`,
  `.venv`, `venv`, `site-packages`, `build`, `dist`, `.git`, and
  `__pycache__`.
- Consider `.py` files containing `FastAPI(` whose name is `main.py`,
  `app.py`, `application.py`, `server.py`, `api.py`, `asgi.py`, `wsgi.py`, or
  contains `app`, `api`, or `server`.
- Candidate roots are the file's directory, its parent when the directory is
  an `app`/`api`/`server` package, and the repository root.
- Run the existing probe from each candidate root with the repository root
  and the candidate's ancestors on `PYTHONPATH`. Choose the app with the most
  routes.

## Install rule

- Find the nearest `requirements.txt` walking up from the app file to the
  repository root. Install it.
- If the app is nested and the repository-root `requirements.txt` is a
  different file, install that too, best effort.
- If no requirements file exists, use the nearest `pyproject.toml` with
  `pip install .`; if none, use the repository root.
- Use `--retries 10 --timeout 120`. Install limit 20 minutes; on timeout,
  retry once at 60 minutes.
- One repository at a time; fresh venv; pause below 2 GB available RAM.

## Repair loop

After each probe, inspect the probe errors. Up to three repairs:

1. `ModuleNotFoundError: No module named 'X'`: if a directory named `X`
   containing `__init__.py` exists in the repository, add its parent to
   `PYTHONPATH` and re-probe.
2. Otherwise install `X`, using a small alias map for common import/package
   differences (`email_validator` → `email-validator`, `jose` →
   `python-jose`, `psycopg2` → `psycopg2-binary`, `yaml` → `PyYAML`,
   `dotenv` → `python-dotenv`, `multipart` → `python-multipart`,
   `jwt` → `PyJWT`). Limit 300 seconds per install.
3. If an error names `DATABASE_URL` or a missing environment variable, set
   `DATABASE_URL=sqlite:///./probe.db`, `SECRET_KEY=probe`,
   `ENVIRONMENT=test`, and `DEBUG=true`, then re-probe.

## Success and reporting

A repository succeeds if the probe finds an app entry and at least one route.
Record each success as one of:

- `path_only` — app-root/probe change only.
- `local_path` — needed a local package directory on `PYTHONPATH`.
- `missing_dep` — needed an extra package install.
- `env_fix` — needed the dummy environment.

The new total is the original 29/88 plus the new successes, reported
separately by band and by original failure type. Original result files are
not modified. Results go to
`analysis/out/runnability/approot_pass.jsonl`; logs go to
`/home/zain_khan/Documents/fastapi/restoration/approot_pass_logs/`.
