# Protocol: candidate DI anti-patterns in FastAPI code

Rules fixed before running anything. Counts only, plus an unlabelled precision
sample. No extractor or frozen file is touched.

## Scope

The 2,179 corpus repos. Read `.py` as `utf-8-sig`. Skip directories `venv`,
`.venv`, `node_modules`, `site-packages`, `build`, `dist` anywhere in the path.
Skip test files: any path with a directory `test` or `tests`, a file name
starting `test_` or ending `_test.py`, or `conftest.py`.

## Resolution

- Function definitions are all `def`/`async def` nodes in non-test files,
  including nested ones, keyed by final name.
- A `Depends(NAME)` or `Security(NAME)` with a plain `Name` first argument is
  resolved to a function only when exactly one function with that name exists
  in the repo. Zero or several -> unresolved; the use is not a detection.
- Other first arguments (attributes, calls, lambdas) are outside the resolution
  rule and are not counted as unresolved.
- A **provider** is a resolved function used as the first argument of `Depends`
  or `Security`.
- A **route handler** is a function with a decorator whose final attribute is
  `get`, `post`, `put`, `delete`, `patch` or `api_route`, or a function passed
  as the endpoint (second positional argument or `endpoint=` keyword, plain
  `Name`) to `*.add_api_route` in the same file.
- "Body" excludes nested `def`/`async def`/`class`/`lambda` bodies.

## P1 resource escape

In a route handler or provider, a parameter whose default is
`Depends`/`Security(NAME)` where the resolved provider contains a `yield`, and
the parameter name is passed as an argument (positional or keyword value) to a
call whose final attribute is `add_task`. One site per call argument occurrence.
Site line = the `add_task` call line.

## P2 global state provider

A provider with a `global` statement (one site per statement), or a provider
that returns/yields a `Name` that is assigned at module level in the same file
from a list, dict or set literal, or from `sqlite3.connect`,
`psycopg2.connect` or `pymysql.connect` (one site per return/yield). Site line
= the statement or return/yield line.

## P3 unreleased resource

(a) In a route handler or provider, a local `Name` assigned (plain or annotated
assignment, not a `with ... as`) from a call whose final name is `SessionLocal`,
`Session`, a module-level name assigned from `sessionmaker(...)`, a call to
`sessionmaker(...)` itself, or `sqlite3.connect`/`psycopg2.connect`/
`pymysql.connect`; it is not opened by `with`/`async with`, and no `.close()` on
that name occurs inside a `finally` block in the same function. Site line = the
assignment line.

(b) A provider with `yield` not inside a `try` that has a `finally` body, and
not inside `with`/`async with`, where at least one statement in the provider
body follows the yield line ("cleanup code follows"). One site per such yield.
Site line = the yield line.

## P4 Depends misuse

(a) `Depends(f(...))`/`Security(f(...))` where `f` resolves by final name to a
function whose body contains no nested `def`/`async def`/`lambda`. One site per
such call. Site line = the Depends call line.

(b) A function with at least one parameter defaulting to `Depends`/`Security`
that is not route-decorated, not a provider, and not an `add_api_route`
endpoint. `include_router` registers routers, not functions, so it adds no
exclusion beyond route decorators. One site per function. Site line = the
function definition line.

## P5 cached provider

A provider decorated with `lru_cache` or `cache` (bare or called) where at least
one parameter is annotated `Request` (any annotation containing a `Name` or
`Attribute` with final name `Request`) or defaults to `Depends`/`Security`, or
whose body calls `Session`, `SessionLocal`, a module-level sessionmaker
instance, `sessionmaker(...)`, or a connect call as in P3. One site per provider.
Site line = the function definition line.

## Reporting

For each pattern: sites, distinct repos, per star band (0, 1-9, 10+), and share
of repos that contain at least one `Depends`/`Security` use (any first
argument). Report resolved-provider count and unresolved `Depends(NAME)` count
(overall and repos). One detection per (repo, file, line, pattern).

## Precision sample

For each pattern, draw 15 detections with `random.Random(7)`, one per distinct
repo first and then filling from the remaining detections; if fewer than 15
exist, take all. `sample.csv` columns: `repo,file,line,pattern,context`, where
context is up to 12 lines centred on the site (six before, five after) from the
non-test source file. No commentary or labels.

## Rule

A pattern is present if it appears in at least 30 repos. If at least three
patterns are present, the next step is human labelling of the sample; if fewer
than three, stop. No recommendation.
