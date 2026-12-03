# Hand-check pass rules

Write these rules before looking at the rows. Use the same rules for both
raters. The goal is to estimate how often a detector match is a real instance
of the pattern, not whether the code is good or bad.

## Decision labels

Each sampled match gets exactly one label:

- **MATCH** — every condition for that pattern holds.
- **NO MATCH** — at least one condition fails, or the code is dead, test-only,
  or not on a request path.
- **UNCLEAR** — the repository snapshot does not contain enough information to
  decide. Examples: a router is included dynamically from an unreadable module,
  a wrapper hides whether a call blocks, or the receiver type is unknowable.

Record one sentence and the file/line that decides the label. “Looks fine” is
not a reason.

## What “on a request path” means

A function is on a request path if:

- it is registered as an HTTP route on a FastAPI app or `APIRouter`;
- it is reached from such a route through `Depends(...)`, `Security(...)`, or
  `Annotated[..., Depends(...)]`, directly or through a chain;
- the registration is in production code, not a test, migration, CLI entry
  point, notebook, or startup/shutdown hook.

A function that only runs at import time, at startup, or in a background job
that is not triggered by a request is **not** on a request path.

## Pattern 1 — a sync dependency on an async route

This pattern is structural. A cheap sync dependency still costs a thread hop.
Do not reject it for being cheap or non-blocking.

**MATCH only if all hold:**

1. The route function is `async def` and is registered as an HTTP route.
2. The dependency function is `def`, not `async def`.
3. The route reaches the dependency through `Depends`, `Security`, or
   `Annotated[..., Depends/Security]`, directly or through a dependency chain.
4. The dependency is not overridden for that route or app on the production
   path.
5. The route is on the request path.

**NO MATCH if any hold:**

- the route is sync (`def`);
- the dependency is `async def`;
- the dependency is defined but never used by that route;
- the only use is in a test, migration, CLI, or startup code;
- the dependency is overridden on the production path.

**UNCLEAR if:**

- route registration or reachability cannot be determined from the snapshot;
- the dependency is selected dynamically and the selected function cannot be
  identified.

## Pattern 2 — a blocking call inside `async def`

**MATCH only if all hold:**

1. The function containing the call is `async def` and is on a request path.
2. The call is a blocking operation from the list below, or a one-level callee
   that performs one.
3. The call is not offloaded to a worker thread or process.
4. The call is not an async API that is awaited.
5. The call runs during the request, not after the response.

**Blocking operations to accept:**

- `time.sleep(...)` with a positive duration;
- `requests.*`, sync `httpx.Client.*`, `urllib.request.urlopen`,
  `http.client`, `aiohttp` used without `await` (mark unclear if unsure);
- sync database drivers: `sqlite3`, `psycopg2`, `pymysql`, `pymongo`, sync
  SQLAlchemy `Session.execute` / `Query.all`;
- file reads or writes through `open(...)`, `Path.read_text`, `Path.write_text`,
  `json.load`, `pickle.load`, `joblib.load`, `torch.load`, `pandas.read_csv`
  when the file is nontrivial;
- `subprocess.run`, `os.system`, `os.popen`, blocking `socket` calls;
- sync cloud clients such as `boto3.client(...).<operation>`;
- a lock or semaphore acquire that can wait (`threading.Lock.acquire`,
  `queue.Queue.get`) when it is not known to be uncontended.

**Not blocking for this pattern:**

- in-memory work: `dict.get`, `json.dumps`, small loops, Pydantic validation;
- an `await` on an async client or async driver;
- a call already inside `run_in_threadpool`, `asyncio.to_thread`,
  `anyio.to_thread.run_sync`, `loop.run_in_executor`, or
  `starlette.concurrency.run_in_threadpool`;
- a call in a sync `def` route or sync dependency (that is pattern 1 or 3
  territory, not event-loop blocking);
- a call in a startup/shutdown hook or a post-response background task.

**NO MATCH if any hold:**

- the function is sync;
- the call is non-blocking in-memory work;
- the call is awaited on an async API;
- the call is offloaded to a thread or process;
- the call is outside the request path.

**UNCLEAR if:**

- the receiver type is unknown (sync or async client);
- the call is behind an opaque wrapper;
- the call is CPU-heavy pure Python rather than blocking I/O. Record it as
  unclear and keep it out of the primary precision number.

## Pattern 3 — a heavy object built inside a per-request dependency

This pattern is about frequency, not location. A sync dependency that builds a
heavy object on every request is the clean case because the thread hop is held
constant.

**MATCH only if all hold:**

1. A dependency on a request path constructs or loads an object.
2. The object is heavy by at least one of these:
   - creates a database engine, pool, or session factory;
   - creates an HTTP client or session with a connection pool;
   - loads a model or model weights;
   - reads or parses a file larger than 1 MB;
   - creates a cache, broker, or cloud client;
   - performs network or disk I/O in the constructor;
   - allocates more than 10 MB.
3. The construction runs inside the dependency body or a one-level callee, not
   at import time or in the lifespan.
4. The object is not cached or reused: no `@lru_cache`, `@cache`,
   module-level singleton, `app.state` reuse, or shared pool returned by a
   `yield` dependency.
5. The dependency is used by a route on the request path.

**NO MATCH if any hold:**

- the object is cheap: dataclass, small settings object, dict, list, or a thin
  wrapper around an existing singleton;
- the object is cached, built once at startup, or stored on `app.state`;
- the dependency returns a session or connection from a shared pool that was
  built once;
- the dependency is unused or only used in tests/CLI/startup.

**UNCLEAR if:**

- the constructor is an opaque custom wrapper and its cost cannot be read from
  the code;
- the object is conditionally cached on a path that cannot be determined;
- the file size or model size is not visible in the snapshot.

## Precision and agreement

- Sample 30 matches per pattern, one match per repository where possible.
- Primary precision is **MATCH / 30**. An `UNCLEAR` counts against precision.
  This is deliberately conservative.
- Also report **MATCH / (MATCH + NO MATCH)** as decisive-only precision, and
  the share of `UNCLEAR`.
- Two raters label independently. Report Cohen’s kappa on the three labels
  before adjudication.
- A third person adjudicates disagreements. The adjudicated label is the final
  label; report both the pre-adjudication agreement and the final precision.
- If fewer than 30 eligible matches exist, report the frame size and do not
  pad the sample with non-matches.

## Go/no-go

- If final precision is below 0.60 for a pattern, that pattern moves to next
  steps and is not used as a main result.
- If the benchmark shows no effect outside noise, the pattern moves to next
  steps even if precision is high.
- A “rare and cheap” result is still a result; report it and keep the
  conditions story.
