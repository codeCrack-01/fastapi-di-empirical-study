# Codebook — AI draft for Round 0 adjudication

**Status: AI-drafted first pass, NOT human coding.**
Prepared 2026-12-04 for Zain Ahmed (Rater A) to accept/reject line by line.
Nothing here has been through a human rater yet. It is a proposal, not data.

Read this first, because it decides whether you can use the file at all:

- README §11 says the agent "assigns no themes". This draft breaks that rule
  on purpose, and only you and your co-author can decide to keep it.
- Round 0 is the codebook-building round, not the independence check. Using a
  draft here is defensible **if** (a) you actually adjudicate every row,
  (b) Rater B is told where the draft came from, and (c) Round 1 is coded by
  both raters **without this file in view**.
- If you keep any of it, the paper needs the disclosure paragraph at the end
  of this file. Do not submit this as independent human coding.

Files in this folder:

| File | What it is |
|---|---|
| `CODEBOOK_draft.md` | This file. The definitions. |
| `coding_draft.csv` | The 20 Round 0 rows, pre-marked, with an `evidence` quote and a `confidence` column. |
| `REVIEW.md` | One-screen yes/no checklist. Start here when marking. |

`coding_sheet_A.csv` was **not** touched. Copy from `coding_draft.csv` only
after you have adjudicated.

---

## 1. Unit of analysis

One thread (a GitHub discussion/issue or a Stack Overflow question) = one row.
Code the **thread as asked**, not the accepted answer. If the ask is vague and
only the replies make it a dependency question, code the ask and note it.

## 2. `related` — the gate

> A thread is related if it is about **how FastAPI supplies things to route
> handlers through dependencies**.

This is Amendment 1's rule, unchanged. Test: *would a reader need to
understand `Depends`, dependency functions, sub-dependencies, `yield`
dependencies, or dependency overrides to answer this?*

- `related = 1` — the question or its answer turns on the dependency
  mechanism itself.
- `related = 0` — `Depends` appears, but only as plumbing. The question is
  about Pydantic, the ORM, routing, CORS, the front end, OpenAPI rendering,
  etc.

**If `related = 0`, every other column stays empty.** That includes the flags.
This is what makes the unrelated share usable as frame precision.

Round 0 boundary cases are listed in §6. They are the point of the round.

## 3. Theme codes

Exactly one `primary_theme` per related thread. `secondary_themes` is a
comma-separated subset of the same six names, or empty. Choose the primary by
asking: *which theme would a correct answer have to address first?*

### `composition` — dependency definition and reuse

How a dependency is written, parameterised, nested, or reused; where business
logic sits relative to the dependency; factories that return dependencies;
`Depends` used in the wrong place.

- Include: "should this be a dependency or a validator?", service/repository
  layers, `Depends(get_repository(X))`, `Depends()` outside a route signature.
- Exclude: questions only about when a dependency is created (`scope`), or
  only about how a value reaches it (`injection`).
- Exemplar — `ghd:6616`: a service-layer function declares
  `table_repo: TableRepository = Depends(get_repository(TableRepository))`
  and fails with `AttributeError: 'Depends' object has no attribute
  'get_table_by_id'`. The reply: "you didnt put `Depends(...)` inside route
  function params".

### `scope` — lifetime and sharing of what a dependency provides

When a dependency-provided object is created and destroyed: per-request vs
application scope, `yield` cleanup, connection/session pooling, state that
should outlive one request, detached/threaded sessions. Maps to the
`lifecycle_related` flag.

- Include: "is a module-level client OK?", "when does the `yield` cleanup
  run?", "can a dependency remember the previous request?", shared
  `Session`/connection pools, lifespan binding.
- Exclude: pure throughput questions with no lifetime component
  (`performance`).
- Exemplar — `ghd:11937`: a `yield` dependency that sleeps after `yield`;
  the reporter finds "the response is only sent to the client after cleanup"
  and wanted "time consuming operations inside a dependency after yield".

### `sync_async` — blocking, awaiting, and the threadpool

Whether a dependency is sync or async and what that does to the event loop or
the request: sync dependency in an async route, blocking I/O, `await` on a
non-awaitable, threadpool offloading. Maps to the `sync_async_related` flag.

- Include: "should my dependency be `async def`?", a sync DB/HTTP client
  injected into an async handler, blocking calls inside a dependency.
- Exclude: async bugs that are not about the dependency (see §6, row 4).
- Exemplar — `so:78506915` (secondary): a single shared `Session` injected via
  `Depends`; the reply points to "a thread local aware session maker" and
  closing the session.

### `injection` — how a value reaches a dependency

Parameter and type wiring: `Cookie`/`Header`/`Query`/`Body`/`Request`/
`WebSocket` parameters inside a dependency, `Annotated` forms, type aliases,
sub-dependency resolution, a parameter silently arriving as `None` or as a
query param.

- Include: "why is my cookie `None` in the dependency?", `Annotated[Model,
  Depends()]`, PEP 695 `type` aliases, `Depends` on a Pydantic model.
- Exclude: authentication policy itself (`security`).
- Exemplar — `ghd:10662`: `type DependedValue = Annotated[int,
  Depends(some_value)]` is read as a query parameter and returns 422, while
  the `TypeAlias` form works.

### `security` — authentication and authorisation dependencies

Token/credential dependencies as the subject: OAuth2 schemes, "current user"
dependencies, verifying a JWT in a dependency, sharing auth across apps,
refresh tokens.

- Include: `Depends(oauth2_scheme)`, `get_current_user`, Cognito/JWT wiring,
  one auth layer in front of several services.
- Exclude: a cookie that is missing for a non-auth reason (`injection`).
- Exemplar — `ghd:8705`: "how to add dependencies to every request to FastAPI
  modules that verify the token" against a separate auth app.

### `performance` — runtime cost of using dependencies

Overhead or resource cost attributable to the dependency layer: a new
connection per request, blocking work, unnecessary re-computation, streaming
cost. Maps to the `performance_related` flag.

- Include: connection churn from `Depends`, per-request client construction,
  dependency overhead measured or suspected.
- Exclude: performance of code that a dependency merely hands over, with no
  dependency-level cause (see §6, row 9).
- Exemplar — `so:73563804` (secondary): "Depends will evaluate every time your
  function got a request, so your second example will create a new connection
  for each request."

### Not a theme: `testing`

The sheet has a `testing_related` **flag** but no matching theme, because
Round 0 produced no *related* thread whose subject is testing. If Round 1
produces two or more, add a `testing` code then. Until then, set the flag when
the thread is about exercising a dependency under `TestClient` or replacing it
with `dependency_overrides`.

## 4. Flags

Booleans, `1`/empty, independent of `primary_theme`. They exist so Amendment
4's coverage rule can count a thread even when the theme is secondary.

| Flag | Set when |
|---|---|
| `performance_related` | the thread raises cost/throughput/latency of the dependency layer |
| `sync_async_related` | sync-vs-async execution of a dependency is part of the problem |
| `lifecycle_related` | creation/cleanup/sharing of a dependency-provided object is part of the problem |
| `testing_related` | `TestClient`, mocks, or `dependency_overrides` are part of the problem |

A thread can carry a flag without that theme being primary or secondary, but in
practice the flag and the matching theme should agree. If they disagree, write
why in `notes`.

## 5. `ast_expressible`

`1` if the thread contains a concrete code shape that a static AST check could
match; `0` if the problem is behavioural or design-level only.

Matchable shapes seen in Round 0: a `Depends(...)` default in a function that
is not a route handler (`ghd:6616`); a dependency whose parameters include
`Cookie(...)` used from a `@app.websocket` route (`so:79863756`); a `yield`
dependency with work after the `yield` (`ghd:11937`); a non-`yield` dependency
returning a module-level session (`so:78506915`); `Annotated[Model, Depends()]`
where the model has a nested `BaseModel` field (`ghd:13539`); a `type` alias
containing `Annotated[..., Depends(...)]` (`ghd:10662`).

`ast_expressible = 0` does **not** mean "not a real problem". It means "not
detectable without types or runtime behaviour".

## 6. Round 0 boundary calls (decide these first)

These five rows decide the codebook. My call is in brackets; flip any of them
and the definitions in §3 need a matching edit.

1. **`so:69004503`** — await on a sync mongomock result, inside a
   dependency-supplied Mongo client. [`related = 0`] If you call it related,
   it becomes the only `sync_async` primary and the only related `testing`
   thread, and `testing` must become a code.
2. **`ghd:12782`** — foreign-key validation; `Depends(get_session)` is used but
   the question is where validation belongs. [`related = 1`, `composition`] If
   you call it unrelated, `composition` keeps one exemplar.
3. **`ghd:12259`** — "dependency injection at user session level"; never names
   `Depends`, and the reply suggests cookies. [`related = 1`, `scope`] If
   unrelated, `scope` drops to three.
4. **`so:68724076`** — React sends a JSON body with a form content type; the
   `Depends()`-on-a-model signature hack is in the code but not the cause.
   [`related = 0`]
5. **`so:78506915`** — detached shared session. [`primary = scope`, secondary
   `sync_async`] If you prefer `sync_async` primary, the threading answer
   supports it.

## 7. What Round 0 did and did not produce

- 11 of 20 related (55%); 9 unrelated. Under the strict match rule this is the
  frame-precision figure for Round 0 only.
- `scope` 4, `injection` 3, `composition` 2, `security` 2 as primary.
- **No `performance` primary and no `sync_async` primary.** Both appear only as
  secondary. Round 0 therefore says nothing about the 5% rule for either; that
  is a Round 1 / full-sample question, as Amendment 4 already assumes.
- No related `testing` thread, hence the flag-only treatment.

## 8. Disclosure paragraph (use if any of this survives)

> Round 0 of the coding pilot was drafted with the assistance of a large
> language model and then reviewed and adjudicated line by line by the human
> raters, who could accept, change, or reject each label. The model was not
> used for Round 1, which both raters coded independently without access to
> the drafted codebook. The final codebook is the raters' own.
