# Protocol: runtime answer keys for unseen apps

Date written: 2026-12-07. Written before any install attempt.
No extractor v2.1 or any extractor is run on these apps. Selection uses only
corpus metadata and plain text searches (grep-style reads of `.py` text).

## Pool

- Corpus repos: 2,179.
- Excluded as three development apps and every app attempted earlier: 30
  (vstorm-co__pydantic-ai-backend, Azure-Samples__chat-with-your-data-solution-accelerator,
  schniggie__openapi-anything, plus the 27 other venvs under
  `/home/zain_khan/Documents/fastapi/task1_v2_work/venvs`; the exact list is
  in `analysis/out/unseen/scan.json`, key `attempted_before`).
- Pool after exclusion: 2,149.

## Eligibility

A repo is eligible when both hold:
1. A root-level `requirements.txt`, `pyproject.toml` or `setup.py` exists.
2. At least one `.py` file in the repo contains the literal text `Depends(`.

Eligible in the pool: **703**. Ineligible: 1,446.

## Stars

- Source: stored `stars_gh` in `corpus/manifest.json` (manifest generated
  2026-09-18T15:35:32Z). No live fetch was made.
- Eligible repos with star data: **703 / 703** (100%).
- Distribution of eligible stars: min 0, median 0, max 84,888;
  811 of 1,226 broader eligible repos have 0 stars, but in the 703 pool the
  quartile cutpoints are as below.

## Star strata

Eligible repos are sorted by `(stars ascending, repo name ascending)` and split
into four equal-rank quarters (ties at 0 and 1 stars are broken by repo name).
Star cutpoints at the ends of Q1, Q2, Q3: **0, 0, 1** (repeated because 0 is
the majority value). The rank ranges are authoritative.

| Stratum | Rank range | Size | Stars min | Stars max |
|---|---|---:|---:|---:|
| S1 | 1-175 | 175 | 0 | 0 |
| S2 | 176-351 | 176 | 0 | 0 |
| S3 | 352-527 | 176 | 0 | 1 |
| S4 | 528-703 | 176 | 1 | 84,888 |

## Text-search groups

All rules are repo-wide over `.py` files, evaluated on text only.
- g1: contains both `include_router(` and `dependencies=`.
- g2: a line contains `Annotated[` and the same line or the next three lines
  contain `Depends`.
- g3: a line matches `def\s+(create_app|get_application|create_application)\s*\(`.
- g4: none of g1, g2, g3.

Group sizes (eligible pool, overlaps allowed): g1 **93**, g2 **253**,
g3 **280**, g4 **279**.

## Batch D2 (second development set)

- 12 successes, 3 from each text-search group, any star level.
- Order within each group: Python `random.Random(11)` shuffle of the
  lexicographically sorted group members (stored in
  `analysis/out/unseen/d2_candidates.json`).
- A repo already picked for D2 in an earlier group is skipped.
- Attempts stop at 3 successes or 100 attempts per group.

## Batch T (locked test set)

- 6 successes per star stratum, 24 total.
- Order within each stratum: Python `random.Random(7)` shuffle of the
  lexicographically sorted stratum members (stored in
  `analysis/out/unseen/strata.json`, key `t_order`).
- Every repo picked for D2 is excluded from T. T order is frozen before the
  first T attempt; its hash is written to `batch_T.order.sha256`.
- Attempts stop at 6 successes or 100 attempts per stratum.

## Attempt definition

Each attempt is one app in one isolated venv:
- Interpreter: `/usr/bin/python3.11` (Python 3.11.18), fixed for every app.
- Working copy: `/home/zain_khan/Documents/fastapi/unseen/apps/<repo>/repo`
  (copy excluding `.git`, `.venv`, `venv`, `node_modules`).
- Venv: `<app>/venv`.
- Install budget: **30 minutes**. Import budget: **2 minutes**.
- Install command: `pip install -r requirements.txt` when a root
  `requirements.txt` exists; otherwise `pip install .` for `pyproject.toml`;
  otherwise `pip install .` for `setup.py`. Shared pip cache:
  `/home/zain_khan/Documents/fastapi/task1_v2_work/pip-cache`.
- If `fastapi` is not importable after the declared install, install
  `fastapi` with no version constraint inside the same attempt.
- Attempt 1: plain environment (only `PIP_CACHE_DIR`, `PIP_DISABLE_PIP_VERSION_CHECK`,
  `PYTHONDONTWRITEBYTECODE`).
- Attempt 2: only if attempt 1 fails. Same command under the fixed stub
  environment below. If attempt 1 installed successfully and only the import
  failed, attempt 2 reuses the venv and repeats the import under the stub
  environment; otherwise it repeats the install too.
- Record the attempt number that succeeded.

Fixed stub environment (identical for every app):
```
APP_ENV=test
ENVIRONMENT=test
ENV=test
DEBUG=false
SECRET_KEY=stub-secret-key
JWT_SECRET=stub-secret-key
JWT_SECRET_KEY=stub-secret-key
DATABASE_URL=sqlite:///./stub.db
DATABASE_URI=sqlite:///./stub.db
REDIS_URL=redis://localhost:6379/0
OPENAI_API_KEY=stub-openai-key
ANTHROPIC_API_KEY=stub-anthropic-key
GOOGLE_API_KEY=stub-google-key
API_KEY=stub-api-key
AWS_ACCESS_KEY_ID=stub
AWS_SECRET_ACCESS_KEY=stub
AWS_DEFAULT_REGION=us-east-1
AZURE_OPENAI_API_KEY=stub
AZURE_OPENAI_ENDPOINT=http://localhost:1
SMTP_HOST=localhost
SMTP_PORT=1025
```

## Success

Success means the app object imports and exposes at least one route.
Entry point discovery, in this fixed order:
1. Try modules `main`, `app`, `app.main`, `api.main`, `src.main`, `server`,
   `server.main`, `backend.main`, `application`, `app.app`, `api`,
   `web.main`, `service.main`.
2. Walk every top-level package directory (and every package under `src/`)
   for files named `main.py`, `app.py`, `service.py`, `api.py`, `server.py`,
   `application.py`, `asgi.py` or `wsgi.py`, and try the resulting module
   paths. Package discovery uses file names only. `src/` is treated as a
   module root of its own when it is not a package.
3. In each imported module scan attributes whose value is a
   `fastapi.FastAPI` instance. Also call zero-argument functions named
   `create_app`, `get_application`, `create_application`, `make_app` or
   `build_app`; if the call returns a `FastAPI` instance, treat it as an app
   with entry `module:function()`.
4. Choose the instance with the most routes; ties go to the earlier
   candidate.
Import errors for individual candidate modules are recorded and do not stop
the scan.

## Failure categories

Assigned from the combined install and import log, first matching rule wins:
1. missing environment variable or secret: `environment variable`, `env var`,
   `KeyError: '` with `KEY`/`SECRET`/`TOKEN` in the message, `field required`
   on a settings object, `ImproperlyConfigured`.
2. needs a database or external service: `OperationalError`, `could not
   connect`, `Connection refused`, `Name or service not known`, `psycopg`,
   `asyncpg`, `redis`, `kafka`, `mongo`, `elasticsearch`, `timeout`.
3. missing system package: `fatal error: .*\.h: No such file`,
   `pg_config executable not found`, `lib.*\.so.*not found`,
   `command '.*gcc.*' failed`.
4. private or unavailable dependency: `Could not find a version`,
   `No matching distribution`, `404`, `403`, `401`, `Repository not found`,
   `could not read Username`, `does not appear to be a Python project`.
5. Python version problem: `requires-python`, `Requires-Python`, `SyntaxError`,
   `only supported on Python`, `No module named 'distutils'`.
6. other: anything else.

## Runtime truth per success

For every route (`path`, sorted `methods`):
- Provider set: walk `route.dependant.dependencies` recursively; every
  dependency call is a provider. The endpoint callable is not a provider.
  This expands include_router sub-dependencies.
- Per provider: `f'{call.__module__}.{call.__qualname__}'`,
  `inspect.getsourcefile(call)`, and the first source line from
  `inspect.getsourcelines(call)` when available.
- Record the installed FastAPI version
  (`importlib.metadata.version('fastapi')`) and the entry point
  (`module:attribute`).

## Reporting

`analysis/out/unseen/truth_report.md` reports counts only: attempts and
successes by attempt number, failures by category, per cell; install success
rate by star stratum; median file count and median stars for attempted versus
succeeded; routes and provider pairs per batch; FastAPI versions seen.
Batch T results are not opened beyond these counts.

## Amendment 2026-12-07: fixed star bands for batch T

Written before any T attempt. This section supersedes the "Star strata" and
"Batch T" sections above; all other rules stay unchanged.

- The quartile strata are replaced by three fixed star bands over the same 703
  eligible repos: **0 stars (451)**, **1-9 stars (198)**, **10+ stars (54)**.
- Batch T quota: **8 successes per band, 24 total**.
- Order within a band: `random.Random(7)` shuffle of the lexicographically
  sorted band members, excluding every repo picked for D2. The order is frozen
  before the first T attempt; its hash goes to `batch_T.order.sha256`.
- If the 10+ band exhausts its 54 candidates before 8 successes, stop and
  report the band as underfilled. Do not lower the bar, substitute candidates,
  or change the quota.
- Previous protocol hash before this amendment:
  `3b78a67dbecd4a6149c5f4663809d0f335f31b11de106379db8de94b233aa9f0`.

## Amendment 2026-12-07: install budget rule

If the install stage exceeds the 20-minute budget, the attempt is recorded as
failed (category `other`, detail "install budget exceeded") and the next
candidate is attempted. Attempt 2 is not run for that app, because a stub
environment cannot shorten a download or build. Attempt 2 remains for failures
that finish within the budget. This applies to attempts started after this
amendment. Previous protocol hash:
`79b2d9a7358e50632cd69039b8dbf32312966276d8e9dd4b4d10937ff279b0ec`.

## Amendment 2026-12-07: install budget raised to 30 minutes

The install budget is raised from 20 to 30 minutes for attempts started after
this amendment. The budget rule is unchanged: if the install stage exceeds 30
minutes, the attempt is recorded as failed (category `other`, detail "install
budget exceeded") and the next candidate is attempted; attempt 2 is not run for
that app. Previous protocol hash:
`84c8c93a863fb3f0ca29ac33adea8f2bd987f5b0bdf20e82bfc94f7ebc979c47`.

## Amendment 2026-12-07: D2 g3 by AST; g4 renamed

- g1 and g2 are unchanged.
- g3 is redefined by AST, not by function name: a project matches when it has at
  least one route decorator (`get`, `post`, `put`, `delete`, `patch`,
  `api_route`, `websocket`) or an `include_router` / `add_api_route` call
  located inside a function body.
- g4 is renamed **"other, unmatched"**: none of g1, g2 or the new g3.
- D2 remains 12 successes, 3 per group, random order `random.Random(11)` within
  group, excluding every pick already used.
- Match count in the 703 frame, computed before g3 runs: **702**.
  Route decorator: 702. Nested `include_router`/`add_api_route` call: 321.
  Both: 321. One repo matches neither (`huzjie__loopforge`).
- Consequence: under this g3, g4 has **1** candidate, so it cannot supply 3
  successes. Reported before g3 runs; g3 is paused pending a decision.
- Previous protocol hash:
  `de2d3b48a8d4ac518d30ec30c502c812a2797979d1cb3554e915b18974f5e91a`.

## Amendment 2026-12-07: D2 g3 = nested registration (option 2)

This supersedes the g3 AST definition above. g1 and g2 are unchanged. g4 stays
"other, unmatched".

- g3 matches a project when either:
  (a) an `include_router` or `add_api_route` call sits inside a function body,
      or
  (b) a route-decorated function (`get`, `post`, `put`, `delete`, `patch`,
      `api_route`, `websocket`) is itself defined inside another function.
  Both are found by AST.
- Matches in the 703 frame: **397**.
  Call inside a function body: 321. Nested route-decorated function: 297.
  Both: 221.
- Of the 397, **276** also matched the old name-based g3 (factory-name rule,
  which matched 280 in the frame).
- g4 ("other, unmatched") has **220** candidates under the new g3.
- D2 remains 12 successes, 3 per group, `random.Random(11)` order, used picks
  excluded. After excluding the 8 picks already made, g3 has 393 candidates;
  the launcher rebuilds the exclusion at start time.
- Two of the three completed g4 picks (`kristovatlas__somnus`,
  `Vimal-Seshadri-Raguraman__simple-multi-agent-chat`) match the new g3. They
  are kept as already-used picks (D2 is not restarted); this overlap is
  disclosed in the D2 report.
- Previous protocol hash:
  `e003c8d8982473c75ed82c7323bbc01e380334e0c58512a4d9f731ab27715536`.

## Amendment 2026-12-07: extended install budget for apowerb

g2 needs one more success. The candidate `apowerb__apowerb` has a large
dependency graph (189 packages, ~285 MB of wheels) and is granted a single
extended install budget of **120 minutes**. This applies to this candidate only
and was written before the attempt; every other attempt keeps the 30-minute
budget. Batch T is unchanged. Previous protocol hash:
`8d5505db0676b03bbe391b89dabf2e966e6c77b17e68eb4b6cde434cf05ea665`.
