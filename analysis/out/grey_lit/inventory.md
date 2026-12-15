# Grey-literature pilot inventory

Generated: 2026-12-08. Read-only inventory of the grey-literature / RQ2
thread pilot stored in this repository. No network requests were made. No
file under `analysis/out` was changed except this one.

## 0. What was captured

The only grey-literature pilot in the repository is the **RQ2 thread pilot**
under `sourcing/`. It has two platforms:

- **GitHub** — `fastapi/fastapi` Questions discussions (and issues in the
  frame, though the pilot contains discussions only).
- **Stack Overflow** — questions tagged `fastapi`.

There is **no Reddit frame, no blog-post frame, no Reddit rows, and no
blog-post rows**. No file or directory named `GLR` or `grey_lit` existed
before this inventory. The term "GLR" is not used in the stored metadata;
the stored name is "RQ2 thread pilot".

## 1. Sampling frame and rule

The protocol is `sourcing/README.md` (protocol v1.0, frozen
2026-12-03T18:26:20Z, as amended on 2026-12-04 by
`sourcing/AMENDMENTS.md`). The sampling rule is in README §3–4.

| Platform | Frame | Eligible N | Retrieval | Match rule | Window | Draw | Pilot |
|---|---|---:|---|---|---|---|---|
| GitHub | `fastapi/fastapi` Questions discussions + issues | **1,114** (1,062 discussions + 52 issues) | GraphQL Questions-category connection; REST issue search by month. Raw responses 2026-12-03 18:17Z. | Title or first post contains `Depends` (case-sensitive), `Security(` (case-sensitive), `dependency_overrides` (case-sensitive), or the phrase "dependency injection" (case-insensitive). | 2019-01-01 to 2026-11-30 | `random.Random(42).sample`, 150 per platform, population sorted by ID | First 30 per platform (draw indices 0–29) |
| Stack Overflow | Questions tagged `fastapi` | **1,327** | Keyless Stack Exchange API, one slice per calendar year (2019–2026). Raw responses 2026-12-03 18:26Z. | Same strict token rule. | 2019-01-01 to 2026-11-30 | Same seed-42 draw, 150 per platform | First 30 per platform (draw indices 0–29) |

Exclusions in both frames: bots, bodies under 50 characters, non-English
posts, duplicates, deleted posts. Score, accepted answers, and reputation
are not filters. GitHub issues whose title and body duplicate a discussion
are dropped (517 in the current frame).

Draw facts:

- The full 300-ID sample (150 GitHub + 150 Stack Overflow) was drawn and
  frozen; only the 60-thread pilot was fetched.
- `sample.csv` is interleaved by draw index, so the first 60 rows are
  exactly 30 per platform.
- Round 0 is the first 10 per platform (20 rows); Round 1 is the next 20 per
  platform (40 rows).
- Sample IDs frozen 2026-12-03T20:08:35Z. `sample.csv` written 2026-12-03T20:16:03Z.
- Seed 42. ID-list SHA-256: `a38618f21ff02ca9cd595251b6c4274e95b54f4661192f4a7264fc43e724c6fb`.
  `sample.csv` SHA-256: `cd1ba72eccad8538a456671176c76146339db3097105c13225976996a088b330`.

### Entry codes used in the tables

- `GH dN · r0` — GitHub platform, draw index **N** (0-based) in the
  seed-42 150-per-platform draw, Round 0 (first 10 per platform).
- `SO dN · r1` — Stack Overflow, draw index **N**, Round 1 (next 20 per
  platform).
- The pilot uses draw indices 0–29 per platform. Indices 30–149 are in the
  frozen full sample but were not fetched or coded.
- Every row entered by the same per-platform rule above; there is no
  query-string ranking, score threshold, or hand-picked item.

### Label notation

- `unrelated` means the gate `related = 0`. No theme is assigned.
- `scope + performance [perf,life]` means primary theme `scope`, secondary
  `performance`, and flags `performance_related` and `lifecycle_related`.
- Round 0 shows Rater A's final label and Rater B's **review** (B did not
  code Round 0 independently). Round 1 shows both raters' independent
  labels; `same` means the full displayed label is identical.
- `A + LLM*` marks a Round 0 thread that was also in the retired first-draw
  pilot and was coded by the sealed LLM pass. The LLM label is not stored in
  this repository, so it is **missing** here.

Titles are HTML-unescaped for display. URLs are exactly as stored in
`sourcing/sample.csv`. Several Stack Overflow slugs are stored truncated at
about 125 characters; the numeric question ID is intact. No URL was
invented.

## 2. Per-item inventory

### Round 0 — P01–P20 (A coded; B reviewed)

| # | ID | Platform | Date | Title | URL | Entry | A label | B review | Coded by | Both humans? |
|---:|---|---|---|---|---|---|---|---|---|---|
| P01 | `ghd:12782` | GitHub | 2024-11-06 | Foreign key validation | https://github.com/fastapi/fastapi/discussions/12782 | GH d0 · r0 | composition | agree | A | No — B reviewed |
| P02 | `so:79863756` | Stack Overflow | 2026-01-08 | Why is this cookie not being passed to Depends function in FastAPI websockets | https://stackoverflow.com/questions/79863756/why-is-this-cookie-not-being-passed-to-depends-function-in-fastapi-websockets | SO d0 · r0 | injection | agree | A | No — B reviewed |
| P03 | `ghd:10537` | GitHub | 2023-10-27 | single examples not showing up in latest Swagger UI | https://github.com/fastapi/fastapi/discussions/10537 | GH d1 · r0 | unrelated | agree | A + LLM* | No — B reviewed |
| P04 | `so:69004503` | Stack Overflow | 2021-08-31 | FastAPI, Pytest TypeError: object dict can't be used in 'await' expression | https://stackoverflow.com/questions/69004503/fastapi-pytest-typeerror-object-dict-cant-be-used-in-await-expression | SO d1 · r0 | unrelated | agree | A | No — B reviewed |
| P05 | `ghd:6616` | GitHub | 2021-10-12 | FastAPI DB Context for service layer | https://github.com/fastapi/fastapi/discussions/6616 | GH d2 · r0 | composition | change accepted (scope dropped) | A | No — B reviewed |
| P06 | `so:64294294` | Stack Overflow | 2020-10-10 | FastAPI w/ TortoiseORM: Error: Unprocessable Entity | https://stackoverflow.com/questions/64294294/fastapi-w-tortoiseorm-error-unprocessable-entity | SO d2 · r0 | unrelated | agree | A | No — B reviewed |
| P07 | `ghd:6289` | GitHub | 2022-08-23 | How to get the link of images in json | https://github.com/fastapi/fastapi/discussions/6289 | GH d3 · r0 | unrelated | agree | A | No — B reviewed |
| P08 | `so:74224972` | Stack Overflow | 2022-10-27 | How to use AWS Cognito with FastAPI authentication | https://stackoverflow.com/questions/74224972/how-to-use-aws-cognito-with-fastapi-authentication | SO d3 · r0 | security + injection | agree | A | No — B reviewed |
| P09 | `ghd:6050` | GitHub | 2022-12-20 | Fastapi download video with StreamingResponse cause high cpu usage | https://github.com/fastapi/fastapi/discussions/6050 | GH d4 · r0 | unrelated | change rejected (kept unrelated) | A | No — B reviewed |
| P10 | `so:73563804` | Stack Overflow | 2022-09-01 | What is the recommended way to instantiate and pass around a redis client with FastAPI | https://stackoverflow.com/questions/73563804/what-is-the-recommended-way-to-instantiate-and-pass-around-a-redis-client-with-f | SO d4 · r0 | scope + performance [perf,life] | change accepted (note) | A | No — B reviewed |
| P11 | `ghd:13539` | GitHub | 2025-03-25 | Support nested models with Query | https://github.com/fastapi/fastapi/discussions/13539 | GH d5 · r0 | injection | change rejected (kept injection) | A | No — B reviewed |
| P12 | `so:73076517` | Stack Overflow | 2022-07-22 | How to send RedirectResponse from a POST to a GET route in FastAPI? | https://stackoverflow.com/questions/73076517/how-to-send-redirectresponse-from-a-post-to-a-get-route-in-fastapi | SO d5 · r0 | unrelated | agree | A + LLM* | No — B reviewed |
| P13 | `ghd:12259` | GitHub | 2024-09-24 | Dependency injection at user session level | https://github.com/fastapi/fastapi/discussions/12259 | GH d6 · r0 | scope [life] | agree | A | No — B reviewed |
| P14 | `so:70316086` | Stack Overflow | 2021-12-11 | Fastapi pydantic validation: return items grouped by day | https://stackoverflow.com/questions/70316086/fastapi-pydantic-validation-return-items-grouped-by-day | SO d6 · r0 | unrelated | agree | A | No — B reviewed |
| P15 | `ghd:11937` | GitHub | 2024-08-02 | What's the lifetime of dependencies? | https://github.com/fastapi/fastapi/discussions/11937 | GH d7 · r0 | scope [life] | agree | A | No — B reviewed |
| P16 | `so:68724076` | Stack Overflow | 2021-08-10 | ReactJS Signup Form Submission FastAPI 422 Unprocessable Entity | https://stackoverflow.com/questions/68724076/reactjs-signup-form-submission-fastapi-422-unprocessable-entity | SO d7 · r0 | unrelated | agree | A | No — B reviewed |
| P17 | `ghd:8705` | GitHub | 2021-12-14 | Structure Multiple API's servers with single Authentication system | https://github.com/fastapi/fastapi/discussions/8705 | GH d8 · r0 | security + composition | agree | A | No — B reviewed |
| P18 | `so:78506915` | Stack Overflow | 2024-05-20 | Python + sqlalchemy + for loop + psql* in fastapi =? Detached session | https://stackoverflow.com/questions/78506915/python-sqlalchemy-for-loop-psql-in-fastapi-detached-session | SO d8 · r0 | scope [life] | change partial (sync_async dropped) | A | No — B reviewed |
| P19 | `ghd:10662` | GitHub | 2023-11-16 | `Annotated` dependencies are interpreted incorrectly when using `PEP 695`-style type alias. | https://github.com/fastapi/fastapi/discussions/10662 | GH d9 · r0 | injection | agree | A | No — B reviewed |
| P20 | `so:68236612` | Stack Overflow | 2021-07-03 | FastAPI: where to set exclude_unset=True? | https://stackoverflow.com/questions/68236612/fastapi-where-to-set-exclude-unset-true | SO d9 · r0 | unrelated | agree | A + LLM* | No — B reviewed |

### Round 1 — P21–P60 (A and B independently)

| # | ID | Platform | Date | Title | URL | Entry | A label | B label | Coded by | Both humans? |
|---:|---|---|---|---|---|---|---|---|---|---|
| P21 | `ghd:10652` | GitHub | 2023-11-15 | Persistent 422 Error with FastApi with an endpoint that accepts parameters and a file upload | https://github.com/fastapi/fastapi/discussions/10652 | GH d10 · r1 | unrelated | same | A + B | Yes |
| P22 | `so:79055404` | Stack Overflow | 2024-10-04 | API route raises `fastapi.HTTPException`, test is executed successfully, codecov says "no, it's not covered" | https://stackoverflow.com/questions/79055404/api-route-raises-fastapi-httpexception-test-is-executed-successfully-codecov | SO d10 · r1 | unrelated | same | A + B | Yes |
| P23 | `ghd:12090` | GitHub | 2024-08-29 | Show only allowed scopes under each Auth Flow in the generated Swagger UI | https://github.com/fastapi/fastapi/discussions/12090 | GH d11 · r1 | unrelated | security + composition | A + B | Yes |
| P24 | `so:76977929` | Stack Overflow | 2023-08-25 | Using Dependency Injection to get class instance in functions that are not routes | https://stackoverflow.com/questions/76977929/using-dependency-injection-to-get-class-instance-in-functions-that-are-not-route | SO d11 · r1 | composition | composition + scope [life] | A + B | Yes |
| P25 | `ghd:5999` | GitHub | 2023-02-14 | FastAPI async dependencies with structlog.contextvars | https://github.com/fastapi/fastapi/discussions/5999 | GH d12 · r1 | sync_async [sync] | same | A + B | Yes |
| P26 | `so:64844557` | Stack Overflow | 2020-11-15 | What’s the right way to use PonyOrm with FastApi? | https://stackoverflow.com/questions/64844557/what-s-the-right-way-to-use-ponyorm-with-fastapi | SO d12 · r1 | scope + sync_async [sync,life] | same | A + B | Yes |
| P27 | `ghd:6146` | GitHub | 2022-10-09 | Reading request body in dependency without Stream closed error | https://github.com/fastapi/fastapi/discussions/6146 | GH d13 · r1 | injection | injection + composition | A + B | Yes |
| P28 | `so:64703070` | Stack Overflow | 2020-11-05 | FastAPI endpoint not receiving post data | https://stackoverflow.com/questions/64703070/fastapi-endpoint-not-receiving-post-data | SO d13 · r1 | unrelated | same | A + B | Yes |
| P29 | `ghd:9654` | GitHub | 2023-06-11 | Annotated Dependencies fail when used as route dependency | https://github.com/fastapi/fastapi/discussions/9654 | GH d14 · r1 | injection + composition | same | A + B | Yes |
| P30 | `so:68386433` | Stack Overflow | 2021-07-15 | AttributeError: 'bytes' object has no attribute 'encode' Base64 | https://stackoverflow.com/questions/68386433/attributeerror-bytes-object-has-no-attribute-encode-base64 | SO d14 · r1 | unrelated | same | A + B | Yes |
| P31 | `ghd:10572` | GitHub | 2023-11-02 | What is the differance between FastApi Depends and pydantic BaseModel | https://github.com/fastapi/fastapi/discussions/10572 | GH d15 · r1 | composition | same | A + B | Yes |
| P32 | `so:72847872` | Stack Overflow | 2022-07-03 | pydantic initialize new object with an existing object (fastapi) | https://stackoverflow.com/questions/72847872/pydantic-initialize-new-object-with-an-existing-object-fastapi | SO d15 · r1 | unrelated | same | A + B | Yes |
| P33 | `ghd:4151` | GitHub | 2021-11-05 | How to avoid None value for optional parameters | https://github.com/fastapi/fastapi/discussions/4151 | GH d16 · r1 | unrelated | same | A + B | Yes |
| P34 | `so:73289668` | Stack Overflow | 2022-08-09 | FastAPI 422 Unprocessable Entity - how to update many rows at once? | https://stackoverflow.com/questions/73289668/fastapi-422-unprocessable-entity-how-to-update-many-rows-at-once | SO d16 · r1 | unrelated | same | A + B | Yes |
| P35 | `ghd:8685` | GitHub | 2021-11-22 | Dependency in Base class doesn't appear to materialize | https://github.com/fastapi/fastapi/discussions/8685 | GH d17 · r1 | composition | same | A + B | Yes |
| P36 | `so:77925984` | Stack Overflow | 2024-02-02 | Traceback show only exception type and nothing about Pydantic serializing errors | https://stackoverflow.com/questions/77925984/traceback-show-only-exception-type-and-nothing-about-pydantic-serializing-errors | SO d17 · r1 | unrelated | same | A + B | Yes |
| P37 | `ghd:6024` | GitHub | 2023-02-20 | How to avoid creating multiple sessions when using Dependencies with Security? | https://github.com/fastapi/fastapi/discussions/6024 | GH d18 · r1 | scope + security, performance [perf,life] | scope + security [life] | A + B | Yes |
| P38 | `so:79259104` | Stack Overflow | 2024-12-06 | FastAPI Azure Auth - Proof Key for Code Exchange is required for cross-origin authorization code redemption | https://stackoverflow.com/questions/79259104/fastapi-azure-auth-proof-key-for-code-exchange-is-required-for-cross-origin-au | SO d18 · r1 | unrelated | same | A + B | Yes |
| P39 | `ghd:8949` | GitHub | 2020-10-07 | Preferred way to commit/rollback | https://github.com/fastapi/fastapi/discussions/8949 | GH d19 · r1 | scope [life] | same | A + B | Yes |
| P40 | `so:64366416` | Stack Overflow | 2020-10-15 | How to use refresh token to get access token in fastapi | https://stackoverflow.com/questions/64366416/how-to-use-refresh-token-to-get-access-token-in-fastapi | SO d19 · r1 | unrelated | same | A + B | Yes |
| P41 | `ghd:6699` | GitHub | 2021-07-01 | Issues with converting a relational SQLAlchemy ORM to a Pydantic Model | https://github.com/fastapi/fastapi/discussions/6699 | GH d20 · r1 | unrelated | same | A + B | Yes |
| P42 | `so:78686504` | Stack Overflow | 2024-06-29 | 422 Unprocessable Entity error when sending Form data to FastAPI backend using ReactJs and Fetch API in the frontend | https://stackoverflow.com/questions/78686504/422-unprocessable-entity-error-when-sending-form-data-to-fastapi-backend-using-r | SO d20 · r1 | unrelated | same | A + B | Yes |
| P43 | `ghd:10117` | GitHub | 2023-08-20 | Allowing Authentication via API Key OR oauth2 token | https://github.com/fastapi/fastapi/discussions/10117 | GH d21 · r1 | security + composition | same | A + B | Yes |
| P44 | `so:72380977` | Stack Overflow | 2022-05-25 | FastAPI: How to test APIs by overriding functions in `Depends()` | https://stackoverflow.com/questions/72380977/fastapi-how-to-test-apis-by-overriding-functions-in-depends | SO d21 · r1 | composition [test] | same | A + B | Yes |
| P45 | `ghd:14241` | GitHub | 2025-10-28 | How to verify and hash user password and call them to a specific endpoint in FastAPI? | https://github.com/fastapi/fastapi/discussions/14241 | GH d22 · r1 | unrelated | same | A + B | Yes |
| P46 | `so:76937392` | Stack Overflow | 2023-08-19 | FastAPI and SQLModel to build a GraphQL API | https://stackoverflow.com/questions/76937392/fastapi-and-sqlmodel-to-build-a-graphql-api | SO d22 · r1 | unrelated | same | A + B | Yes |
| P47 | `ghd:8706` | GitHub | 2021-12-15 | Mixed Content https error when redirecting and using custom response.headers | https://github.com/fastapi/fastapi/discussions/8706 | GH d23 · r1 | unrelated | same | A + B | Yes |
| P48 | `so:72940198` | Stack Overflow | 2022-07-11 | FAST API + Strawberry GraphQL PyTest Testing Error | https://stackoverflow.com/questions/72940198/fast-api-strawberry-graphql-pytest-testing-error | SO d23 · r1 | unrelated | same | A + B | Yes |
| P49 | `ghd:7546` | GitHub | 2020-04-22 | Maybe it's worth calling classes directly during dependencies resolution? | https://github.com/fastapi/fastapi/discussions/7546 | GH d24 · r1 | performance + sync_async [perf,sync] | same | A + B | Yes |
| P50 | `so:77358828` | Stack Overflow | 2023-10-25 | Displaying a list of dictionaries with Jinja2 | https://stackoverflow.com/questions/77358828/displaying-a-list-of-dictionaries-with-jinja2 | SO d24 · r1 | unrelated | same | A + B | Yes |
| P51 | `ghd:14014` | GitHub | 2025-08-25 | Native WebSocket Rate Limiting | https://github.com/fastapi/fastapi/discussions/14014 | GH d25 · r1 | unrelated | same | A + B | Yes |
| P52 | `so:79034098` | Stack Overflow | 2024-09-28 | How to create a decorator for a FastAPI route that is able to capture the path param value? | https://stackoverflow.com/questions/79034098/how-to-create-a-decorator-for-a-fastapi-route-that-is-able-to-capture-the-path-p | SO d25 · r1 | unrelated | same | A + B | Yes |
| P53 | `ghd:5950` | GitHub | 2023-01-31 | How can I mock a postgresql+asyncpg that is connected by app.add_middleware in FatAPI | https://github.com/fastapi/fastapi/discussions/5950 | GH d26 · r1 | unrelated | same | A + B | Yes |
| P54 | `so:74341714` | Stack Overflow | 2022-11-07 | Make a Get / Post request from frontend without refreshing the browser using Python and FastAPI | https://stackoverflow.com/questions/74341714/make-a-get-post-request-from-frontend-without-refreshing-the-browser-using-pyt | SO d26 · r1 | unrelated | same | A + B | Yes |
| P55 | `ghd:7497` | GitHub | 2020-06-24 | Using `Depends` for injecting a dependency in SQLAlchemy ORM class method fails | https://github.com/fastapi/fastapi/discussions/7497 | GH d27 · r1 | composition | same | A + B | Yes |
| P56 | `so:61449391` | Stack Overflow | 2020-04-26 | 'Response' object has no attribute 'set_cookie' | https://stackoverflow.com/questions/61449391/response-object-has-no-attribute-set-cookie | SO d27 · r1 | unrelated | same | A + B | Yes |
| P57 | `ghd:12087` | GitHub | 2024-08-29 | Help Needed with FastAPI Dynamic Enum Integration Error | https://github.com/fastapi/fastapi/discussions/12087 | GH d28 · r1 | unrelated | same | A + B | Yes |
| P58 | `so:71012290` | Stack Overflow | 2022-02-07 | Switching To Routers in FastApi did not go well. response_model List[] pydantic field type error | https://stackoverflow.com/questions/71012290/switching-to-routers-in-fastapi-did-not-go-well-response-model-list-pydantic | SO d28 · r1 | unrelated | same | A + B | Yes |
| P59 | `ghd:8340` | GitHub | 2022-07-07 | Use FastAPI dependencies when rendering response models | https://github.com/fastapi/fastapi/discussions/8340 | GH d29 · r1 | composition + injection | composition | A + B | Yes |
| P60 | `so:76978086` | Stack Overflow | 2023-08-25 | How can I write a test that involves sending files? | https://stackoverflow.com/questions/76978086/how-can-i-write-a-test-that-involves-sending-files | SO d29 · r1 | unrelated | same | A + B | Yes |

## 3. Requested counts

### (1) Count per platform

| Platform | Pilot n | Related (Rater A) | Unrelated (Rater A) | Both humans |
|---|---:|---:|---:|---:|
| GitHub | 30 | 18 | 12 | 20 |
| Stack Overflow | 30 | 7 | 23 | 20 |
| **Total** | **60** | **25** | **35** | **40** |
| Reddit | **0** | — | — | — |
| Blog posts | **0** | — | — | — |

All 30 GitHub rows are `ghd:` discussions; there are **0 `ghi:` issues** in
the pilot. The GitHub frame did contain 52 eligible issues, but none was
drawn into the first 30.

Date ranges: GitHub 2020-04-22 to 2025-10-28; Stack Overflow 2020-04-26 to
2026-01-08.

For Reddit and blog posts: **frame missing, items missing, URLs missing**.
No item from either platform was captured, so there is nothing to code and
no URL to report.

### (2) Coded by both human raters

**40 of 60.** All 40 Round 1 threads (P21–P60) were coded independently by
Rater A and Rater B. None of the 20 Round 0 threads was independently coded
by both: Rater A coded them; Rater B reviewed A's 20 calls and proposed
changes (15 agree, 5 proposals: 2 accepted, 2 rejected, 1 partial).

Round 1 agreement: primary theme κ = 0.955 (95% bootstrap CI 0.850–1.000),
gate κ = 0.946 (0.827–1.000). The single primary-theme disagreement is
`ghd:12090` (P23): A = `unrelated`, B = `security`.

### (3) Confusion about order, origin, or resolution

**Missing.** No stored field, code, or flag records "confusion" about the
order, origin, or resolution of dependencies. **0 threads carry such a
label.** The label was never decided because it is not in the codebook: the
instrument has a `related` gate, six primary themes (`composition`, `scope`,
`sync_async`, `injection`, `security`, `performance`), and four flags
(`performance_related`, `sync_async_related`, `lifecycle_related`,
`testing_related`). There is no `confusion`, `order`, `origin`, or
`resolution` code.

The two closest coded categories are:

- `injection` — "how a value reaches a dependency", explicitly including
  "sub-dependency resolution". Rater A: **5/60**.
- `composition` — "dependency definition and reuse", including nesting and
  `Depends` used in the wrong place. Rater A: **8/60**.

Together: **13/60** have primary `injection` or `composition` (8/60 in the
double-coded Round 1). This is a category proxy, **not** a count of
confusion, and it must not be reported as one. A keyword scan is also not a
substitute: `order` matches "in order to", `origin` matches "original", and
`override` occurs in unrelated senses.

If a confusion label is needed, it must be defined and coded on the threads;
it cannot be recovered from the current sheets. The only "resolution"
wording in the codebook is the `injection` definition.

### (4) Exact sampling protocol file

The sampling protocol is **`sourcing/README.md`**, protocol v1.0 as amended
on 2026-12-04. The frame and sample rules are §3–4. SHA-256 of the current
file: `69f09b0d6daff364c8e4a7fce1770f8ca8d6fff1d0baa03f7c30a82c0a45659e`.

The amendments are **`sourcing/AMENDMENTS.md`** (Amendment 1 changed the
match rule and redrew the sample; Amendment 2 set the 60-thread pilot and
Round 0/Round 1 split). SHA-256:
`9bdd0693fd6540668e8cbd8967c74efda76162141be829919894d0990d78e06d`.

There is **no separate `sourcing/protocol.md`**. The executable rules are
`sourcing/scripts/build_frame_github.py`, `build_frame_so.py`,
`draw_sample.py`, `fetch_pilot.py`, and `make_sheets.py`; the shared
constants (`MATCH_RE`, window, seed 42, 150 per platform, 30 pilot, 10 in
Round 0) are in `sourcing/scripts/common.py`.

## 4. Provenance and missing fields

- **LLM labels:** missing. The LLM pass coded the retired first-draw pilot
  (100 threads). Three of those threads are in this pilot: P03 `ghd:10537`,
  P12 `so:73076517`, P20 `so:68236612`. Their LLM labels, run ID, and output
  file are kept in a private folder outside this repository. They are not
  human coding and are not reported here. No pilot thread is **LLM only**.
- **Round 0 Rater B labels:** missing as independent codes. B's review
  exists in `sourcing/handoff_raterB/B_proposals.md`; it is a review, not a
  second coding.
- **Consolidated coding sheet:** `sourcing/coding_sheet_A.csv` has the 20
  Round 0 labels and blank Round 1 rows. The 40 Round 1 A labels are in
  `sourcing/round1/rater_A/coding_sheet_A_round1.csv`. `sourcing/coding_sheet_B.csv`
  is blank; the 40 Round 1 B labels are in
  `sourcing/round1/rater_B/coding_sheet_B_round1.csv`.
- **URLs:** stored in `sourcing/sample.csv`, not in `threads.jsonl`. All 60
  are present. Stack Overflow slugs are stored truncated at about 125
  characters; the numeric ID is intact.
- **Dates:** `created` dates from the frame/sample, not the date the pilot
  was fetched.
- **Reddit and blog posts:** no frame, no raw responses, no sample rows, no
  coding sheets. They were not part of this pilot.
- **"GLR":** no file or metadata uses that name. The stored study is the RQ2
  thread pilot.
