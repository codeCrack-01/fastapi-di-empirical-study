# S1–S4 dependency-injection reviewer rubric

Reference for the S1–S4 peer-review kit. One label per repository. Read the
sections in **evidence order** and stop at the first that matches.

> **Evidence order: `S4 > S2 > S3 > S1`.**
> The label is the *highest* (outermost) mechanism present, not every mechanism.
> If a repo shows two, take the higher one and say so in NOTE.

Only look at **production code** — the mechanism must exist in files that ship,
not in `tests/`. An import, a class, or a call that appears only under `tests/`
does not count.

The four labels describe **how the repository assembles its dependency graph**:

| label | one-line meaning | who resolves the graph |
|---|---|---|
| **S4** | a known third-party IoC container, actually used | the external container |
| **S2** | framework-native FastAPI DI spellings | FastAPI |
| **S3** | manual / hand-rolled wiring outside the framework path | the application's own code |
| **S1** | none of the above found (residual) | nobody — no mechanism seen |

`S1` is a **residual**, not a positive claim that "there is no DI". It means the
reviewer can point to none of the recognised mechanisms. `unclear` is a real
answer and is preferred over guessing.

---

## S4 — external container (check first)

The repo imports a **known IoC-container library** *and actually uses it*. The
vocabulary (30 names) is: `aioinject, antidote, asgi_container, asyncdi,
cervantes, decopatch, dependency_injector, di, dishka, fastapi_injector,
flask_injector, fluid, inject, injector, ioccontainer, ioclib, kani, kink, lagom,
morango, punq, pyioc, python_dependency_injector, servicemanager, solitary, svc,
svcs, thiriy, wired, wireup`.

- **Import alone is not S4.** The container's API must actually appear — e.g.
  `dependency_injector`: `containers / DeclarativeContainer / Provider / wire /
  Singleton / Factory`; `dishka`: `make_async_container / FromDishka`; `injector`:
  `Injector / @inject`.
- **Ambiguous names need a strict token.** `injector` and `servicemanager` are
  common words (keystroke injectors, PyInstaller services). Require a marker only
  real DI produces: `@inject` (`__deco:inject`), `multiprovider`, `singleton`,
  `ConstructorBinder`, `get_injector`. A firmware repo that has its own
  `Injector` class is **not** S4.
- **Not in the vocabulary** (do not call S4): `fastmcp`, `fast_depends`,
  `typer_injector`.
- If the container is imported but never wired to anything on a request path, and
  there is no other evidence → not S4; note the unused import.

## S2 — framework-native FastAPI DI

Any of the three core constructs in production code:

- **C1** `Depends(...)` as a parameter default (or in `APIRouter(dependencies=[...])`
  / `app = FastAPI(dependencies=[...])`).
- **C2** `Security(...)`.
- **C3** `Annotated[X, Depends(...)]` (or `Security`).

Additional rules:

- **C4 alone is not S2.** A generator/`yield` dependency is *not* S2 on its own.
  `def get_db(): yield db` that is never fed into `Depends` → no construct → not
  S2. When the same function is used as `Depends(get_db)`, the **C1** is what makes
  it S2, not the yield.
- **A local class passed to `Depends` is S2, not S3.** `Depends(Auth)` where
  `Auth` is your own class with `__call__` → FastAPI resolves the instance exactly
  as it resolves a provider function. That is framework DI.
- A locally defined **function** passed to `Depends` is likewise S2 (framework-
  native), not hand-wiring.

## S3 — manual / application-side wiring

Hand-rolled dependency supply that happens **outside** FastAPI's resolution path.
Counts if any of these is present in production code:

- **Request-scoped / ambient context object.** A helper that returns framework
  ambient state and is actually called, e.g.
  `def get_settings(request): return request.app.state.settings`.
  Reads of `request.state.X`, `app.state.X`, `websocket.state.X`, or
  `request.app.state.X`. `self.state` (a domain field) does **not** count, and a
  helper nobody calls is dead code, not a mechanism.
- **Local DI alias.** `Depends`/`Security` imported from a local module
  (relative or intra-repo import) and used.
- **Fowler constructor injection.** A class receives a collaborator and stores it
  on `self`, **and** a call site elsewhere in the repo constructs that class
  handing a constructed object in.
- **Fowler setter injection.** A `set_*` / `inject_*` method stores a received
  collaborator, **and** a call site hands a constructed object to it.
- **Fowler interface injection.** An `ABC`/`Protocol` declares an abstract
  injection method, a concrete subclass implements it, and a call supplies a
  constructed object.
- **Attribute injection.** `obj.dep = Collaborator()` on a local receiver, where
  `obj.dep` is later invoked as a collaborator.

A bare constructor that only takes arguments is **not** injection; the parameter
must be stored and used. Service Locator is **included**: a registry lookup
(`container.get(...)`, `.resolve(...)`, subscript) with no other manual wiring
counts as S3 — see the note at the end.

## S1 — residual

None of S2/S3/S4. Notably:

- `app = FastAPI()` / `FastAPI(...)` with no `Depends`/`Security`/`Annotated` and
  no manual or container evidence is **S1**. *Instantiating an app is not DI.*
- `app.dependency_overrides[...] = ...` on its own is not S2/S3 either.
- A repo whose only ambiguous name is a container import that is never used is S1.

---

## Boundary rules that are easy to get wrong

1. **C4/yield alone ≠ S2.** Needs a C1/C2/C3 somewhere.
2. **`FastAPI()` instantiation ≠ DI.** A bare app is S1.
3. **Evidence is production-only.** Test-only manual/container evidence is not S3/S4.
4. **Callable class → S2.** `Depends(MyClass)` where `MyClass.__call__` exists is
   framework DI (S2), not hand-wiring (S3).
5. **C4 can be recorded but not counted.** Same as rule 1 from the other side.
6. **Both S3 and S4 present → S4** (higher wins); say so in NOTE.

## Worked examples

| Production structure | Evidence | Label |
|---|---|---|
| `def h(u = Depends(get_user)): ...` | `depends_total=1` | **S2** |
| `def h(u = Security(oauth2)): ...` | `security_total=1` | **S2** |
| `x = Annotated[User, Depends(get_user)]` | `annotated_depends_total=1` | **S2** |
| `def get_db(): yield db` + `Depends(get_db)` | C1 (not the C4) | **S2** |
| `def get_db(): yield db`, never injected | C4 only, unused | **S1** |
| `app = FastAPI()`; nothing else | app only | **S1** |
| `from dishka import FromDishka, make_async_container` both used | container wired | **S4** |
| `import dishka` only, name unused | import, no API | **S1** (or S2 by other evidence) |
| `import injector` + `@inject` used | strict token | **S4** |
| `from injector import Injector` only (firmware repo) | no strict token | **S1**/**S2** by other evidence |
| `def get_user(request): return request.state.user` (called) | ambient, live | **S3** |
| `class Auth: def __call__(...):` + `Depends(Auth)` | callable class | **S2** |
| `APIRouter(dependencies=[Depends(auth)])` | router C1 | **S2** |
| ambient provider **only in tests** | production filter | **S1** |

## What to write in NOTE

Record the file and the construct that decided the label. If a repo shows more
than one mechanism, name both and say why you chose the higher. Explicitly flag
**a container library that is imported but never wired** — that is the case an
old kit silently scored S4.

---

## Service locator = S3 (fixed for this kit)

Both raters worked under the **v2 kit instruction**, which allowed S3 to include
"a service locator". This kit locks that in: **a pure service locator counts as
S3.** A registry lookup — `container.get(...)`, `.resolve(...)`, or a subscript —
with no other manual wiring → **S3**.

Note for the analysis, not the rating: the **v0.5 machine detector** records
service locator separately and deliberately **excludes** it from S3
(`extractor/verdict.py`: `NON_S3_KINDS`; `docs/s3_forms_upgrade.md` §1). So these
rows are *expected* to disagree with the v0.5 machine S3 count. That is a known,
intended human-vs-machine gap, not a rating error. Record "service locator" in
NOTE whenever it is the deciding factor, so those rows can be re-cut later if the
study wants the human to mirror the detector.
