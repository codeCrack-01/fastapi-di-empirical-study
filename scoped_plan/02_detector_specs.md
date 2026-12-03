# Detector specs — patterns 2 and 3

Two separate passes. Do not change the classifier. Each pass reads the frozen
repository set and writes one match table with evidence.

## Shared input and output

Input: the checked-out repositories under `study_repos/corpus/` and the frozen
per-repository reports under `corpus/reports_v0.5/`.

Skip: `.git`, `.venv`, `venv`, `site-packages`, `node_modules`, `__pycache__`,
`tests`, `test`, `migrations`, `alembic`, notebooks, and generated files.

Output columns:

```text
repo, file, line, function, function_async, kind, callee, call_depth,
route_or_dependency, reachable_from, evidence, exclusion_reason,
detector_version
```

- `kind`: `route`, `dependency`, or `helper`.
- `call_depth`: 0 for a direct call, 1 for a one-level callee.
- `reachable_from`: the route name or `unknown`.
- `evidence`: the source line, trimmed.
- `exclusion_reason`: filled when a candidate was considered and dropped.

Deduplicate by `(repo, file, line, callee)`. Keep one row per call site, not one
row per repository.

## Pass A — pattern 2, blocking call inside `async def`

### Step 1: collect the async request-path set

For each repository:

1. Parse every non-skipped `.py` file with `ast`.
2. Collect every `AsyncFunctionDef` and `FunctionDef`.
3. Mark a function as route-like if a decorator is a call whose attribute is
   one of `get`, `post`, `put`, `delete`, `patch`, `head`, `options`,
   `api_route`, `websocket`, or `websocket_route`.
4. Collect dependency names from every `Depends(...)`, `Security(...)`, and
   `Annotated[..., Depends(...)]` call. Use the first positional argument; accept
   `Name`, `Attribute`, `Constant` string, or a called factory.
5. Mark an async function as on the request path if it is route-like, or if its
   name is used as a dependency.
6. Keep a route name for each dependency when it can be resolved from the same
   file or from the frozen dependency graph.

If a function cannot be classified, keep it in a separate `unresolved` list;
do not silently drop it.

### Step 2: find blocking calls

Walk the body of each async function without descending into nested
`FunctionDef` or `AsyncFunctionDef` nodes. For each `ast.Call`:

1. Resolve the callee name (`Name`, `Attribute`, or `Call`).
2. Test it against the blocking list. Match on the final attribute for methods
   and on the full dotted name for modules.
3. Record `line`, `callee`, and the source segment.
4. If the call is inside a wrapper, record it and exclude it:
   - `run_in_threadpool(...)`
   - `asyncio.to_thread(...)`
   - `anyio.to_thread.run_sync(...)`
   - `loop.run_in_executor(...)`
   - `starlette.concurrency.run_in_threadpool(...)`
5. If the call is the direct child of an `Await`, record `awaited = yes`.
6. If the callee is a local function, follow one level into its body and
   repeat. Keep `call_depth = 1`.

### Step 3: resolve sync vs async receivers

For calls such as `client.get(...)` or `session.execute(...)`, check the
assignment or annotation that produced `client` / `session` in the same
function:

- `httpx.AsyncClient`, `aiohttp.ClientSession`, `AsyncSession`,
  `asyncpg.Connection`, `aiosqlite.Connection` => async; do not flag unless the
  call is not awaited.
- `httpx.Client`, `requests.Session`, `Session`, `sqlite3.Connection`,
  `psycopg2` connection => sync; flag.
- If the type is not visible, mark `receiver_unknown` and send the row to
  hand-check as `UNCLEAR` rather than dropping it.

### Step 4: exclusions

Drop a row when:

- the containing function is not async;
- the function is not on the request path;
- the call is in a startup/shutdown hook or a post-response task;
- the call is in-memory work;
- the call is offloaded;
- the call is an awaited async API.

### Step 5: sampling

Write all matches. For hand-check, draw 30 with a fixed seed, one per
repository where possible, stratified by callee family (sleep, HTTP, DB, file,
subprocess, cloud). Record the seed and the frame size.

## Pass B — pattern 3, heavy object built per request

### Step 1: collect dependency functions

For each repository:

1. Collect every dependency target name from `Depends`, `Security`, and
   `Annotated[..., Depends/Security]`.
2. Resolve each target to a function definition. Prefer the same file, then the
   frozen dependency graph.
3. Mark the dependency as on the request path if at least one route reaches it.
4. Keep sync and async dependencies; record the declaration.

### Step 2: find heavy construction

Walk the dependency body and one level of local callees. Flag a call when it
matches a heavy constructor or loader:

- database: `create_engine`, `create_async_engine`, `sessionmaker`,
  `async_sessionmaker`, `MongoClient`, `Redis`, `ConnectionPool`;
- HTTP: `httpx.Client`, `httpx.AsyncClient`, `requests.Session`,
  `aiohttp.ClientSession`, `boto3.client`, `boto3.resource`;
- model: `SentenceTransformer`, `AutoModel`, `AutoTokenizer`, `pipeline`,
  `torch.load`, `joblib.load`, `pickle.load`, `onnxruntime.InferenceSession`,
  `load_model`;
- data: `pandas.read_csv`, `pandas.read_parquet`, `numpy.load`,
  `yaml.safe_load`, `json.load` on a file larger than 1 MB;
- generic: `open(...)` followed by `.read()` on a file larger than 1 MB;
- any constructor whose source is not visible but whose name matches a known
  heavy family; mark `opaque_constructor`.

Record the callee, line, and source segment.

### Step 3: detect caching and reuse

Mark `cached = yes` and exclude when:

- the function has `@lru_cache`, `@cache`, or `functools.cache`;
- the function returns a module-level name assigned once outside the function;
- the function returns `request.app.state.<name>` or `app.state.<name>`;
- the function is a `yield` dependency that yields from a shared pool created
  at startup;
- the constructed object is guarded by a module-level `if _client is None`
  singleton pattern.

Mark `cached = unknown` when the guard is dynamic and cannot be resolved.

### Step 4: size and cost evidence

For file and model loads, record the file path and size when visible. If the
path is a constant and the file exists in the checkout, use its size. If the
path is dynamic, mark `size_unknown`.

Do not infer “heavy” from a name alone when the code shows a small in-memory
object. The hand-check decides.

### Step 5: sampling

Write all matches. Draw 30 with a fixed seed, one per repository where
possible, stratified by object family (DB, HTTP, model, data, other). Record the
seed and the frame size.

## Pattern 1 export (already done)

`scoped_plan/tools/enrich_pattern1.py` enriched the existing 100-row sample with
the route file, route line, route name, and async flag. It found 65 strong
candidates where a sync dependency is used by an async, route-like function.
`scoped_plan/handcheck/pattern1_sheet_blinded.csv` is the 30-row sheet.

This pass does not change the frozen extraction; it only adds route context to
the existing sample.

## Status

- Pattern 1: sheet ready.
- Pattern 2: spec ready; implementation waits for the professor’s confirmation
  of the blocking list and the receiver rule.
- Pattern 3: spec ready; implementation waits for the professor’s confirmation
  of the heavy-object list and the caching rule.
