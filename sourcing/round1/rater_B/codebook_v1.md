# Codebook v1.0 — FastAPI dependency threads (RQ2 pilot)

**Version:** v1.1
**Frozen:** 2026-12-04 (v1.0) · revised 2026-12-04 after Rater B review
**Applies to:** Round 0 (20 threads) and Round 1 (40 threads)
**Unit:** one thread = one row

This is the instrument for the 60-thread pilot. Code with it; do not extend it
silently. If a thread does not fit, record that in `notes` and raise it — do
not invent a code mid-round.

---

## 1. `related` — the gate

> A thread is related if it is about **how FastAPI supplies things to route
> handlers through dependencies**.

Ask: *would a reader need to understand `Depends`, dependency functions,
sub-dependencies, `yield` dependencies, or dependency overrides to answer
this?*

- `1` — the question or its answer turns on the dependency mechanism itself.
- `0` — `Depends` appears, but only as plumbing. The question is about
  Pydantic, the ORM, routing, CORS, the front end, or OpenAPI rendering.

**If `related = 0`, leave every other column empty, `notes` included.**
The unrelated share is frame precision; it is reported separately.

## 2. Themes

One `primary_theme` per related thread. `secondary_themes` is a
comma-separated subset of the same six names, or empty.

Choose the primary by asking: *which theme would a correct answer have to
address first?*

### `composition` — dependency definition and reuse

How a dependency is written, parameterised, nested, or reused; where business
logic sits relative to the dependency; factories that return dependencies;
`Depends` used in the wrong place.

- Include: "dependency or validator?", service/repository layers,
  `Depends(get_repository(X))`, `Depends()` outside a route signature.
- Exclude: questions only about when a dependency is created (`scope`) or only
  about how a value reaches it (`injection`).
- Exemplar — `ghd:6616`: a service-layer function declares
  `table_repo: TableRepository = Depends(get_repository(TableRepository))`
  and fails with `AttributeError: 'Depends' object has no attribute
  'get_table_by_id'`. Reply: "you didnt put `Depends(...)` inside route
  function params".

### `scope` — lifetime and sharing of what a dependency provides

When a dependency-provided object is created and destroyed: per-request vs
application scope, `yield` cleanup, connection/session pooling, state that
should outlive one request, detached or threaded sessions. Maps to
`lifecycle_related` (CSV column).

- Include: "is a module-level client OK?", "when does the `yield` cleanup
  run?", "can a dependency remember the previous request?", shared
  `Session`/connection pools, lifespan binding.
- Exclude: throughput questions with no lifetime component (`performance`).
- Tie-breaker with `performance`: primary = `scope` when the question is about
  object lifetime or sharing; primary = `performance` when the complaint is
  measured or suspected per-request overhead or connection churn.
- Exemplar — `ghd:11937`: a `yield` dependency that sleeps after `yield`;
  the reporter finds "the response is only sent to the client after cleanup"
  and wanted "time consuming operations inside a dependency after yield".

### `sync_async` — blocking, awaiting, and the threadpool

Whether a dependency is sync or async and what that does to the event loop or
the request: sync dependency in an async route, blocking I/O, `await` on a
non-awaitable, threadpool offloading. Maps to `sync_async_related`.

- Include: "should my dependency be `async def`?", a sync DB/HTTP client
  injected into an async handler, blocking calls inside a dependency.
- Exclude: async bugs that are not about the dependency layer.
- Exemplar — `so:78506915` (secondary): one shared `Session` injected via
  `Depends`; the reply points to "a thread local aware session maker" and
  closing the session.

### `injection` — how a value reaches a dependency

Parameter and type wiring: `Cookie`/`Header`/`Query`/`Body`/`Request`/
`WebSocket` parameters inside a dependency, `Annotated` forms, type aliases,
sub-dependency resolution, a parameter silently arriving as `None` or as a
query parameter.

- Include: "why is my cookie `None` in the dependency?", `Annotated[Model,
  Depends()]`, PEP 695 `type` aliases, `Depends` on a Pydantic model.
- Exclude: authentication policy itself (`security`).
- Exemplar — `ghd:10662`: `type DependedValue = Annotated[int,
  Depends(some_value)]` is read as a query parameter and returns 422, while
  the `TypeAlias` form works.

### `security` — authentication and authorisation dependencies

Token and credential dependencies as the subject: OAuth2 schemes,
"current user" dependencies, verifying a JWT in a dependency, sharing auth
across apps, refresh tokens.

- Include: `Depends(oauth2_scheme)`, `get_current_user`, Cognito/JWT wiring,
  one auth layer in front of several services.
- Exclude: a cookie missing for a non-auth reason (`injection`).
- Exemplar — `ghd:8705`: "how to add dependencies to every request to FastAPI
  modules that verify the token", against a separate auth app.

### `performance` — runtime cost of using dependencies

Overhead or resource cost attributable to the dependency layer: a new
connection per request, blocking work, needless recomputation, streaming cost.
Maps to `performance_related` (CSV column).

- Include: connection churn from `Depends`, per-request client construction,
  dependency overhead measured or suspected.
- Exclude: cost of code a dependency merely hands over, with no
  dependency-level cause.
- Tie-breaker with `scope`: see `scope`. If the fix is a pool/lifespan, the
  lifetime question is usually primary and the churn is secondary.
- Exemplar — `so:73563804` (secondary): "Depends will evaluate every time your
  function got a request, so your second example will create a new connection
  for each request"; the accepted fix is a module-level pool / app lifespan.

### `testing` is a flag, not a code

The sheet has `testing_related` but no `testing` theme, because Round 0
produced no *related* thread whose subject is testing. Set the flag when a
thread is about exercising a dependency under `TestClient` or replacing it
with `dependency_overrides`. If Round 1 yields two or more such threads, a
`testing` code is added between rounds and recorded in the change log.

## 3. Flags

`1` or empty, independent of the primary theme. They let the coverage rule in
Amendment 4 count a thread even when the theme is secondary. The CSV column
names are the names in the sheet; the shorthand in parentheses is for notes
only.

| CSV column | Shorthand | Set when |
|---|---|---|
| `performance_related` | `perf` | cost, throughput, or latency of the dependency layer is part of the problem |
| `sync_async_related` | `sync` | sync-vs-async execution of a dependency is part of the problem |
| `lifecycle_related` | `life` | creation, cleanup, or sharing of a dependency-provided object is part of the problem |
| `testing_related` | `test` | `TestClient`, mocks, or `dependency_overrides` are part of the problem |

A flag and its matching theme should agree. If they disagree, say why in
`notes`. If `secondary_themes` includes `scope`, `lifecycle_related` should be
`1` unless the note explains why not (and the same for `performance`/`perf`,
`sync_async`/`sync`).

## 4. `ast_expressible`

`1` if the thread contains a concrete code shape a static AST check could
match; `0` if the problem is behavioural or design-level only.

Matchable shapes seen in Round 0:

- `Depends(...)` default in a function that is not a route handler
  (`ghd:6616`);
- a dependency whose parameters include `Cookie(...)`, used from a
  `@app.websocket` route (`so:79863756`);
- a `yield` dependency with work after the `yield` (`ghd:11937`);
- a non-`yield` dependency returning a module-level session (`so:78506915`);
- `Annotated[Model, Depends()]` where the model has a nested `BaseModel` field
  (`ghd:13539`);
- a `type` alias containing `Annotated[..., Depends(...)]` (`ghd:10662`).

`0` means "not detectable without types or runtime behaviour", not "not a real
problem".

## 5. Procedure

1. Read the title and the first post. Read replies only to confirm intent.
2. Decide `related`. If `0`, stop; leave the rest empty.
3. Pick `primary_theme` — the theme a correct answer must address first.
4. Add `secondary_themes` only if a correct answer must also address them.
5. Set the four flags. Set `ast_expressible`.
6. One short `notes` line if the call is not obvious.

Code the **thread as asked**, not the accepted answer.

## 6. Settled rulings from Round 0

These were contested during Round 0 and are now fixed. Do not re-litigate
them per thread; raise them between rounds if needed.

1. **`so:69004503`** — `await` on a sync mongomock result → `related = 0`.
   Async/mock bug; `Depends` only supplies the client. Consequence: no related
   `testing` thread in Round 0, so `testing` stays a flag.
2. **`ghd:12782`** — foreign-key validation → `related = 1`, `composition`.
   Where validation belongs is a dependency-design question, and the code is
   built on `Depends(get_session)`.
3. **`ghd:12259`** — state across requests → `related = 1`, `scope`. It never
   names `Depends`, but it asks for session-scoped injection.
4. **`so:68724076`** — React posts JSON with a form content type →
   `related = 0`. The `Depends()`-on-a-model signature hack is in the code but
   is not the cause.
5. **`so:78506915`** — detached shared session → primary `scope`,
   `lifecycle_related=1`, no `sync_async`. The failure shows up under
   concurrency, but the fix is session lifetime/sharing (`sessionmaker` per
   request, close after use), not event-loop blocking.

## 7. Provenance

v1.0 was drafted with large-language-model assistance and then reviewed and
adjudicated row by row by Rater A, who could accept, change, or reject each
label. Rater B reviewed the same 20 threads and proposed changes
(`handoff_raterB/B_proposals.md`); Rater A resolved them, producing v1.1.
The final wording is the two raters' own. The model is not used to code
Round 1.

Any study that uses this codebook must say so. Suggested wording:

> Round 0 of the coding pilot was drafted with the assistance of a large
> language model, reviewed and adjudicated line by line by Rater A, and then
> reviewed by Rater B through written proposals on the same 20 threads. The
> model was not used for Round 1, which both raters coded independently
> without access to the drafted codebook. The final codebook is the raters'
> own.
