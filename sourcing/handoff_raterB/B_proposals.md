# Rater B — proposals for Round 0

Mark **Y** if you accept A's call, **N** if you would change it, and write
the change. Add rows at the bottom for anything the table misses.

| # | thread | A's call | agree? | proposed change |
| --- | --- | --- | --- | --- |
| 1 | `ghd:12782` Foreign key validation | composition | Y |  |
| 2 | `so:79863756` Why is this cookie not being passed to Depends fu... | injection | Y |  |
| 3 | `ghd:10537` single examples not showing up in latest Swagger UI | 0 | Y |  |
| 4 | `so:69004503` FastAPI, Pytest TypeError: object dict can't ... | 0 | Y |  |
| 5 | `ghd:6616` FastAPI DB Context for service layer | composition · + scope | N | Drop `+ scope` (contradicts `composition` exclusion of `scope`-only questions; this is the `composition` exemplar), or add `[life]` if `scope` is kept |
| 6 | `so:64294294` FastAPI w/ TortoiseORM: Error: Unprocessable Entity | 0 | Y |  |
| 7 | `ghd:6289` How to get the link of images in json | 0 | Y |  |
| 8 | `so:74224972` How to use AWS Cognito with FastAPI authentication | security · + injection | Y |  |
| 9 | `ghd:6050` Fastapi download video with StreamingResponse cau... | 0 | N | Check if `yield` dependency / `StreamingResponse` lifetime cleanup is involved; if not, keep `0` |
| 10 | `so:73563804` What is the recommended way to instantiate and pa... | scope · + performance · [perf,life] | N | Keep as `scope · + performance · [perf,life]`, but update `why` to reflect client lifetime/singleton rather than only quoting the `performance` exemplar |
| 11 | `ghd:13539` Support nested models with Query | injection | N | Verify whether `Depends` is used; if purely `Query()` with nested Pydantic models, change to `0` |
| 12 | `so:73076517` How to send RedirectResponse from a POST to a GET... | 0 | Y |  |
| 13 | `ghd:12259` Dependency injection at user session level | scope · [life] | Y |  |
| 14 | `so:70316086` Fastapi pydantic validation: return items grouped... | 0 | Y |  |
| 15 | `ghd:11937` What's the lifetime of dependencies? | scope · [life] | Y |  |
| 16 | `so:68724076` ReactJS Signup Form Submission FastAPI 422 Unproc... | 0 | Y |  |
| 17 | `ghd:8705` Structure Multiple API's servers with single Auth... | security · + composition | Y |  |
| 18 | `so:78506915` Python + sqlalchemy + for loop + psql* in fastapi... | scope · + sync_async · [sync,life] | N | Re-evaluate whether `sync_async` applies (thread-local/session concurrency vs. blocking/event loop) and move/update the `sync_async` exemplar in the codebook |
| 19 | `ghd:10662` `Annotated` dependencies are interpreted incorrec... | injection | Y |  |
| 20 | `so:68236612` FastAPI: where to set exclude_unset=True? | 0 | Y |  |

## Codebook changes

```
scope — "Maps to `lifecycle_related`." -> update flag name to match CSV flag value `lifecycle` (and align `sync_async` and `performance` flag names with `sync` and `perf` / CSV values)
scope — "Include: "is a module-level client OK?", "when does the `yield` cleanup run?", "can a dependency remember the previous request?", shared `Session`/connection pools, lifespan binding." -> add tie-breaker rule: use `scope` as primary when asking about object lifetime/sharing, and `performance` as primary when measuring or complaining about per-request overhead/churn
sync_async — "Exemplar — `so:78506915` (secondary): one shared `Session` injected via `Depends`; the reply points to "a thread local aware session maker" and closing the session." -> replace with a true blocking/await/event-loop dependency example (or explicitly add thread-safety/session-sharing to `sync_async` if intended)

```

## Codes you think are missing

| proposed code | definition | example thread |
| --- | --- | --- |
|  |  |  |

## Anything else

* Flag names in the codebook (`lifecycle_related`, `sync_async_related`, `performance_related`) do not match the actual CSV/shorthand flag values (`lifecycle`, `sync_async` / `sync`, `performance` / `perf`), and `#5` (`ghd:6616`) has `secondary_themes = scope` without a `lifecycle` flag.
* None of the 20 threads here clearly warrant adding a new code yet; clarifying the boundaries between `scope`, `performance`, `sync_async`, and non-DI request validation (`ghd:13539`) is higher priority for Round 0.
