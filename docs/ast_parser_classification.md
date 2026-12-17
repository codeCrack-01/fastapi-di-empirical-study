# AST Parser and DI Classification — Full Technical Reference

How `extractor/` reads Python source with the `ast` module, what exact code
structures it checks, how it binds names to decide "is this FastAPI's
`Depends`", how the construct counters (C1–C4) and the strategy taxonomy
(S1–S4) are produced, which evidence is preferred over which, and the
inclusion/exclusion rules that decide whether a repository is in the study at
all.

Scope: schema `0.5` / extractor `0.5.0` (`extractor/config.py:4-5`). All line
references are `file:line`.

---

## 1. The pipeline

```
repo on disk
  │
  ├─ (A) file selection ............. extract.py: should_ignore / rglob("*.py")
  │        ignore dotdirs, IGNORED_DIRS, IGNORED_FILES; tag test files
  │
  ├─ (B) per-file AST parse ......... ast.parse(source)   (SyntaxError -> file dropped)
  │        │
  │        ├─ FastAPIVisitor ...... construct detection (C1–C4 + derived)   visitor.py
  │        ├─ scan_manual_di ...... S3 evidence (ambient/callable/alias)    manual_di.py
  │        └─ scan_imported_modules / scan_symbols_used  (S4 evidence)      manual_di.py
  │
  ├─ (C) cross-file resolver ........ resolve Depends args, build graph,      resolver.py
  │        yield-usage, callable-class resolution
  │
  ├─ (D) aggregate ................. per-file counters -> RepoAggregate       extract.py:_compute_aggregate
  │
  └─ (E) verdict ................... S1–S4 from evidence + precedence         verdict.py:classify
```

Two axes are deliberately separated:

- **Constructs (C1–C4)** = *which FastAPI DI spellings appear* (syntactic,
  additive counts).
- **Strategy (S1–S4)** = *which mechanism assembles the graph* (one label per
  repository, evidence-weighted with a precedence order).

The construct pass never mutates strategy state and vice versa; `manual_di.py`
runs as a **separate AST pass** so construct counters are never perturbed
(`manual_di.py:1-14`).

---

## 2. Stage A — file-level inclusion/exclusion

### 2.1 Which files are parsed

`analyze_repo` walks `repo_path.rglob("*.py")` (`extract.py:92-95`) and drops a
file when (`extract.py:104-114`):

- any path component starts with `.`, or
- any path component is in `IGNORED_DIRS` (`config.py:9-33`): `.git`, `.venv`,
  `venv`, `env`, `.env`, `__pycache__`, `.mypy_cache`, `.pytest_cache`,
  `.ruff_cache`, `node_modules`, `.tox`, `dist`, `build`, `.eggs`, `egg-info`,
  `.github`, `.vscode`, `.idea`, `.devcontainer`, `frontend`, `docs`, `docker`,
  `assets`, or
- the filename is in `IGNORED_FILES` (`config.py:35-39`): `setup.py`,
  `setup.cfg`, `pyproject.toml`.

If `read_text` fails or `ast.parse` raises `SyntaxError`, the file is **dropped
silently** (`extract.py:62-70`) — a non-parsing file contributes nothing, neither
constructs nor coverage.

### 2.2 Production vs test

`is_test_file` (`config.py:71-86`) matches `TEST_INDICATORS`
(`config.py:41-47`): directory segment `tests/` or `test/`, filename prefix
`test_`, suffix `_test.py`, or exact `conftest.py`.

Production = `not is_test`. **All construct counts, all manual-DI evidence, and
all external-library evidence are computed on production files only**
(`extract.py:115-125`; `verdict.py:114,138,151`). Test files are aggregated
separately into `test_aggregate` and used only for observations such as
"dependency_overrides found only in test code" (`extract.py:164-174`).

---

## 3. Stage B1 — import resolution: deciding what a name *is*

The visitor never trusts a bare identifier. It builds tables during import
visits, then only counts a call if the callee name resolves through those
tables.

### 3.1 Tables

- `_module_alias[asname] = module` — from `import X as Y` (`visitor.py:80-86`).
- `_imported_names[asname] = (module, original)` — from `from M import N as A`
  (`visitor.py:88-92`).
- `_di_name_map[name] = "module.original"` — only populated for names that come
  from a FastAPI module (`is_fastapi_module`, `config.py:52-53`) and are one of
  `FASTAPI_DI_NAMES = {Depends, Security}` (`config.py:55`), `FastAPI`, or
  `APIRouter` (`visitor.py:84-98`).
- `_fastapi_imported` — set true if any FastAPI module is imported
  (`visitor.py:85,108`). This is a **file-level gate**: `visit_Call` bails out
  entirely if the file does not import FastAPI (`visitor.py:244-247`).
- `_annotated_imported` — true iff `Annotated` was imported from `typing` or
  `typing_extensions` (`visitor.py:101-104`).
- `_non_fastapi_depends_sources[asname] = module` — a `Depends`/`Security` that
  is imported from a **non-FastAPI** module (`visitor.py:99-100`). Recorded as an
  observation only; **never counted** as a construct.

### 3.2 The core predicate

```
_is_fastapi_di_call(call):
    name = _resolve_callable(call.func)          # Name -> id; Attribute -> a.b; Call -> its .func
    resolved = _di_name_map.get(name)            # must be registered from a fastapi import
    return resolved is not None and name.split(".")[-1] in {"Depends","Security"}
```

(`visitor.py:39-55`).

Consequences:

- `from fastapi import Depends` → `Depends(...)` is recognised.
- `import fastapi` then `fastapi.Depends(...)`: `visit_Attribute`
  (`visitor.py:407-411`) registers `fastapi.Depends` in `_di_name_map` when it
  sees `fastapi.Depends`, so it is recognised.
- `import fastapi as f` then `f.Depends(...)`: `visit_Attribute` registers
  `f.Depends` via the `_module_alias` lookup.
- A bare `Depends(...)` with **no** matching FastAPI import → not resolved →
  not counted (precision-first).
- `from mylib import Depends` → goes to `_non_fastapi_depends_sources`; the name
  is **not** in `_di_name_map`, so `Depends(...)` is not counted as C1.

`_resolve_callable` (`visitor.py:39-46`) only unwraps `Name`, `Name.attr`, and a
call whose own func is one of those; anything else returns `None` (so
`Depends(factory()(), ...)`-style indirection is not chased).

---

## 4. Stage B2 — construct detection (C1–C4 + derived placements)

### 4.1 C1 `Depends` and C2 `Security`

A DI call is recognised in **two positions**, and each call site is processed
exactly once:

1. **Signature defaults** — `_extract_signature_depends`
   (`visitor.py:159-177`). For `positional-only + positional` args, a default is
   paired to its parameter via `offset = len(all_positional) - len(defaults)`.
   Keyword-only args use `kw_defaults` directly. The default node must be an
   `ast.Call` that passes `_is_fastapi_di_call`; its location is recorded in
   `_processed_call_locations`.
2. **Body / any other call** — `visit_Call` (`visitor.py:244-311`), which skips
   locations already processed `(visitor.py:252-254)`.

Dispatch by final segment (`visitor.py:208-229, 255-287`):

- `Depends` → extract argument, append a `DependsCall`. If the argument is a
  **locally defined class**, also append a `CallableClassDep` (`visitor.py:260-268`).
- `Security` → append a `SecurityCall`; the argument list is serialised
  (`_serialize_args`, `visitor.py:231-242`) and scopes are captured as `[...]`
  placeholders. `Security` returns `None` from `_process_default_as_depends`
  (never also counted as `Depends`).

**Argument extraction** `_extract_depends_arg` (`visitor.py:317-321`): from
`node.args[0]`, `_resolve_callable` yields:
`get_db` → `"get_db"`; `mod.get_db` → `"mod.get_db"`; `Cls.method` →
`"Cls.method"`; a class/other call → its func name; anything unresolvable or a
call with no args → `"..."`; no args at all → `"<empty>"`.

```
@app.get("/me")
def read_me(user: User = Depends(get_current_user)): ...
```
→ one `DependsCall(argument="get_current_user", in_signature=True, provenance="fastapi")`.

```
@router.get("/x")
async def x(db = Depends(get_db), tok = Security(oauth2, scopes=["read"])): ...
```
→ one `DependsCall("get_db")` + one `SecurityCall(argument="oauth2, [...]")`.

### 4.2 C3 `Annotated[...]`

`visit_Subscript` → `_check_annotated_subscript` (`visitor.py:339-381`).
Requirements, all mandatory:

1. `_annotated_imported` is true (`typing`/`typing_extensions` `Annotated`), **and**
   `_fastapi_imported` is true (`visitor.py:377`).
2. The subscripted value resolves to `Annotated` / `typing.Annotated` /
   `typing_extensions.Annotated` (`visitor.py:342-344`).
3. The slice is a tuple of ≥2 elements (`visitor.py:345-357`).
4. Among elements `[1:]`, at least one is an `ast.Call` whose callee resolves
   through `_di_name_map` and whose final segment is `Depends`
   (`visitor.py:360-373`).

`annotated_type` = resolved element `[0]`; `depends_argument` = extracted arg.

```
CurrentUser = Annotated[User, Depends(get_current_user)]
```
→ `AnnotatedDepends(annotated_type="User", depends_argument="get_current_user")`.

Note: only `Depends` inside `Annotated` is captured (not `Security`), and the
`Annotated` import must be explicit.

### 4.3 C4 yield/generator dependencies

`visit_FunctionDef` / `visit_AsyncFunctionDef` call `_has_yield`
(`visitor.py:111-151, 153-157`), which walks the **entire** function subtree; any
`ast.Yield` or `ast.YieldFrom` anywhere (including nested functions) marks the
function. Each marked function becomes a `YieldFunction`.

But C4 is **liveness-gated** to "used as a dependency": `CrossFileResolver.
compute_yield_usage` (`resolver.py:172-183`) marks a yield function
`used_as_dependency` iff its **name** appears as a `Depends` argument anywhere in
production code. `extract.py:146-154` propagates that flag back into the file
records, and `_compute_aggregate` counts a yield function only if
`used_as_dependency or name in used_yield_names` (`extract.py:206-208`). A
generator that nobody injects is not C4.

```
def get_db():
    db = Session()
    try:
        yield db
    finally:
        db.close()
```
→ C4 **only if** some `Depends(get_db)` exists in the repo; otherwise it is an
ordinary generator.

### 4.4 Derived placements (recorded, not separate constructs)

These are **compositions of C1/C2** and are not reported as their own construct
rows (`docs/construct_catalogue.md:31-38`), but they are counted as fields:

| Field | Detected at | Structure |
|---|---|---|
| `fastapi_app_count` | `visitor.py:299-300` | `FastAPI(...)` call |
| `router_dep_calls` | `visitor.py:288-298` | `APIRouter(dependencies=[...])` |
| `app_dep_calls` | `visitor.py:301-310` | `FastAPI(dependencies=[...])` |
| `override_calls` | `visitor.py:383-398` | `app.dependency_overrides[orig] = new` |
| `callable_class_deps` | `visitor.py:260-268, 183-199` | `Depends(LocalClass)` |

`_extract_dependencies_kwargs` (`visitor.py:323-334`) only counts entries of a
`dependencies=[...]` list that are themselves recognised DI calls; other list
elements are stored as `"..."`.

`callable_class_deps` is additionally reconciled in `post_process`
(`visitor.py:183-199`): any `DependsCall` whose argument names a locally defined
class is promoted to a callable-class dep (cross-file resolution in
`resolver.py:185-194`).

---

## 5. Stage B3 — manual DI evidence (the S3 axis)

`ManualDiVisitor` (`manual_di.py:33-262`) is a **separate, precision-first** pass.
Its docstring is explicit: hand-rolled DI has no closed syntactic class, so
recall is *not* a goal; kinds are kept separate so each can be measured
(`manual_di.py:10-14`). Kinds recorded:

### 5.1 `ambient_state_provider`

A function that returns a value read off framework ambient state.
`_returns_ambient_state` (`manual_di.py:213-219`) inspects only the function's
**direct `Return` statements**, and `_is_ambient_read` (`manual_di.py:221-246`)
matches a return value containing an `Attribute` whose `.attr == "state"`:

- `request.state.X`, `app.state.X`, `websocket.state.X` (receiver is the `Name`), or
- `request.app.state.X` (inner `.app` on `request`/`self`).

Deliberately **excluded**: `self.state` (a domain-model field, not framework
state) and receiver-position reads like `app.state.pool.acquire()` (lifecycle
plumbing, not resolution) — see `manual_di.py:224-246`.

**Liveness gate** (`extract.py:117-125`): an ambient helper counts only if its
name is actually *called* somewhere in production code. `record_called_names`
(`manual_di.py:188-197`) records the final segment of every call; helpers nobody
invokes are dead code, not a mechanism.

```
def get_settings(request: Request):
    return request.app.state.settings      # ambient_state_provider
```
→ S3 evidence **iff** `get_settings` is called in production code.

### 5.2 `callable_class_dependency`

The first argument of a DI call resolves to a **locally defined class**
(`_classify_dependency`, `manual_di.py:138-165`). A locally defined *function*
passed to `Depends` is intentionally **not** flagged — that is framework-native
DI, not hand-wiring.

### 5.3 `local_di_alias`

The injected target is a name that was imported as `Depends`/`Security` **from a
local module** (relative or intra-repo import) (`manual_di.py:158-164, 199-209`).

Every site is a *candidate*, not a verdict. These kinds feed the S3 decision in
stage E. In the current classifier `callable_class_dependency` is recorded but
does **not** create S3 (`CALLABLE_CLASS_IS_S3 = False`, `verdict.py:88,188-189`).

---

## 6. Stage B3b — external container evidence (the S4 axis)

### 6.1 Vocabulary

`EXTERNAL_DI_LIBS` (`verdict.py:30-37`) is a fixed set of ~29 known IoC
container library names. Adjacent libraries (`fastmcp`, `fast_depends`,
`typer_injector`) are deliberately **not** in it (`verdict.py:14-16`).

### 6.2 Import is not enough — the "used the API" gate

`external_di_libs` (`verdict.py:111-129`):

1. `hits = imported_modules ∩ EXTERNAL_DI_LIBS` (production files only), plus any
   non-FastAPI `Depends` source whose top module is in the vocabulary.
2. For each hit:
   - **Ambiguous libs** (`injector`, `servicemanager`; `verdict.py:41-48`) require
     a **strict token** from `STRICT_DI_TOKENS` (`verdict.py:50-53`), e.g.
     `__deco:inject`, `multiprovider`, `singleton`, `ConstructorBinder`.
   - **Libs with a recorded API surface** (`DI_API_TOKENS`, `verdict.py:61-77`)
     require at least one of their distinctive symbols to appear in
     `symbols_used`.
   - **Tokenless libs** (`DI_TOKENLESS`, `verdict.py:81`) are accepted on import.

`symbols_used` (`manual_di.py:308-335`) is every identifier read, plus decorator
markers serialised as `__deco:<name>` — because `@inject` (position) is
injection whereas a variable named `injector` is just a name.

### 6.3 Grade

`container_grade` (`verdict.py:132-145`): if no library → `none`. Otherwise, if
any `container_wiring_sites` exist on production files → `wired`; else `api`.

> Current-state note: no code path in the shipped extractor populates
> `container_wiring_sites` (`grep` finds only the model field and the reader).
> `CONTAINER_WIRING_TOKENS` (`verdict.py:57-60`) is defined but unused. Therefore
> every detected container in the v0.5 corpus grades `api`. The `wired` branch is
> a reserved detector that is not yet wired in; this is a documented gap, not a
> silent behaviour.

---

## 7. Stage D — aggregation

`_compute_aggregate` (`extract.py:192-216`) sums, over production reports:

`files_importing_fastapi` (files where `imports_fastapi` is true),
`fastapi_app_count`, `depends_total`, `security_total`,
`annotated_depends_total`, `yield_dep_total` (liveness-gated),
`router_dep_total`, `app_dep_total`, `override_total`,
`callable_class_dep_total`, `manual_di_site_total`,
`ambient_state_provider_total`.

The result is a `RepoAggregate` (`models.py:172-184`). The cross-file resolver
additionally produces a production-scope `DependencyGraph`: nodes from
`Depends` argument targets whose names resolve to a same-repo def, edges
source→target, `max_depth` via DFS from roots (`resolver.py:105-170`), and
`unresolved_depends` for arguments that never resolve.

---

## 8. Stage E — the S1–S4 verdict and its precedence

`classify(aggregate, files)` (`verdict.py:160-199`) is a **short-circuit** in a
fixed order. This is the precedence: earlier arms win outright.

```
classify:
  1. libs = external_di_libs(...)
     grade = container_grade(...)
     if grade in {"wired","api"}:      -> S4   (third-party container)
  2. if depends_total or security_total or annotated_depends_total:
                                      -> S2   (FastAPI resolves the graph)
  3. kinds = manual_di_kinds(...); active = ambient_state_provider | local_di_alias
     (callable_class_dependency removed when CALLABLE_CLASS_IS_S3 is False)
     if active:                       -> S3   (application-side resolution)
  4. otherwise:                       -> S1   (no assembly mechanism)
```

**Adopted precedence: `S4 > S2 > S3 > S1`** (`verdict.py`). Rationale:

- S4 outranks all only because a *known* container that is actually used is the
  strongest positive evidence.
- S2 (framework DI spellings) beats S3 (hand-wiring) — the framework is in charge
  when a core construct exists, even if manual helpers also exist.
- S3 (any recognised manual/wiring evidence) beats S1: S1 is the *residual* —
  the parser found no assembly mechanism at all — so it must not outrank a
  positive observation. (The earlier string `S4 > S2 > S1 > S3` is superseded.)

### 8.1 Three boundary rules that are easy to get wrong

1. **C4/yield alone is not S2.** The S2 test reads only `depends_total`,
   `security_total`, `annotated_depends_total` (`verdict.py:169-173`). A repo
   with generator dependencies but no `Depends`/`Security`/`Annotated` is S3 (if
   manual evidence) or S1 — never S2 (`extractor/tests/test_verdict_boundary.py:75-79`).
2. **Instantiating an app is not DI.** `fastapi_app_count > 0` with zero
   constructs is **S1**, not S2 (`test_verdict_boundary.py:46-63`). The S1/S2
   boundary once shipped this wrong; it is now pinned by regression tests.
3. **Evidence is production-only.** Manual/container evidence in test files does
   not create S3/S4 (`verdict.py:114,138,151`; `test_verdict_boundary.py:107-111`).

---

## 9. "Given an unknown pattern" — the exact decision algorithm

For one repository, in order:

1. **Collect evidence** over all production files:
   - `depends_total`, `security_total`, `annotated_depends_total`,
     `yield_dep_total` (aggregate).
   - `imported_modules`, `symbols_used`, `non_fastapi_depends_sources`
     (per file).
   - `manual_di_sites`, `ambient_state_providers` (per file, post liveness gate).
   - `container_wiring_sites` (per file; currently empty).
2. **S4?** Any production file imports a known container AND (uses its API
   symbols OR the name is tokenless); ambiguous libs need a strict token.
   → **S4**.
3. **S2?** Any of the three core counts > 0. → **S2**.
4. **S3?** Any `ambient_state_provider` (live) or `local_di_alias` site (manual
   `callable_class_dependency` alone does not count). → **S3**.
5. Else → **S1**.

### 9.1 Worked examples

| Source structure (production) | Detected evidence | Label |
|---|---|---|
| `def h(u = Depends(get_user)): ...` | `depends_total=1` | **S2** |
| `def h(u = Security(oauth2)): ...` | `security_total=1` | **S2** |
| `x = Annotated[User, Depends(get_user)]` | `annotated_depends_total=1` | **S2** |
| `def get_db(): ... yield db` + `Depends(get_db)` elsewhere | `yield_dep_total=1` + `depends_total=1` | **S2** (the C1, not the C4, triggers it) |
| `def get_db(): ... yield db`, never injected | yield exists but unused → `yield_dep_total=0` | **S1** |
| `app = FastAPI()`; no constructs, no manual evidence | `fastapi_app_count=1` | **S1** |
| `from dishka import FromDishka, make_async_container` (both used) | lib used | **S4** |
| `import dishka` only, name unused | import, no API symbol | falls through → **S1/S2** by other evidence |
| `import injector` + `@inject` decorator used | `injecto` amb.: strict token `__deco:inject` | **S4** |
| `from injector import Injector` only (a firmware repo) | no strict token | ignored → **S1/S2** |
| `def get_user(request: Request): return request.state.user` (called) | ambient provider, live | **S3** |
| `class Auth: def __call__(...): ...; Depends(Auth)` | callable class + `depends_total` | **S2** (callable class is not S3) |
| `from docket import Depends as DocketDepends`; used | non-FastAPI source, not counted | no C1 → **S1** (unless other evidence) |
| `APIRouter(dependencies=[Depends(auth)])` | `router_dep_total=1`, and the inner call is also C1 | **S2** |
| `app.dependency_overrides[orig] = new` | `override_total=1` (no core by itself) | **S1/S2** by other evidence |
| ambient provider **only in tests** | production filter removes it | **S1** |

---

## 10. Inclusion/exclusion principle (repository level, E1–E4)

The census gate is `corpus/filter.py`; thresholds in `corpus/settings.py`.

| Rule | Meaning | Evaluate stage | Threshold |
|---|---|---|---|
| **E1** | `files_importing_fastapi >= 1` in production code | after clone (extractor) | 1 |
| **E2** | not a fork and not archived | metadata, before clone | binary |
| **E3** | `pushed_at` within last **60** months | metadata, before clone | `E3_MAX_AGE_MONTHS=60` |
| **E4** | `files_importing_fastapi >= 2` distinct files | after clone | `E4_MIN_FASTAPI_FILES=2` |

All four are **binary existence checks, no magnitude thresholds**
(`settings.py:11-21`). Order and short-circuit: `evaluate` appends E2 and E3;
when a clone exists, E1 is inserted at the front and E4 appended, preserving
`E1..E4` order (`filter.py:144-199`). `first_failure` returns the first failed
rule (`filter.py:202-206`); the first-failing rule is what `exclusion_log.json`
records per candidate. Clone failures are a separate terminal reason
`clone_failed` (`filter.py:240-241`).

The funnel over 5,000 candidates: E2 800 · E3 0 · clone-failed 224 · E1 516 ·
E4 1,281 → **2,179 accepted**.

What is **not** an exclusion criterion: stars, FastAPI file ratio, topic tags —
these are covariates only.

---

## 11. Why some patterns are preferred (design principles)

1. **Precision over recall.** Every stage resolves names through import tables
   rather than matching bare identifiers, and manual DI is explicitly
   "candidates, not verdicts" (`manual_di.py:10-14`).
2. **Positive syntactic evidence first.** Constructs are counted from resolved
   call sites; strategy is assigned from the strongest available evidence.
3. **Used, not merely imported.** S4 requires the container's API to be
   referenced (`verdict.py:121-128`); C4 requires the generator to be injected;
   ambient providers require a live call.
4. **Production-only evidence.** Test code never licenses S2/S3/S4.
5. **No double counting.** `_processed_call_locations` guarantees each call site
   is counted once (`visitor.py:207,252-254`); `Security` does not also register
   as `Depends` (`visitor.py:209-218`); derived placements are not new construct
   rows.
6. **Explicit precedence.** Ambiguity is resolved by a documented order, not by
   ad-hoc scoring.

---

## 12. Known limitations and deliberate gaps

- **`wired` grade unreachable.** The wiring detector is not connected
  (§6.3); all corpus S4 are `api`. `CONTAINER_WIRING_TOKENS` is unused.
- **Precedence string (resolved).** The adopted order is `S4 > S2 > S3 > S1`. An
  earlier docstring and `TestPrecedence.test_manual_beats_framework` encoded
  `S4 > S2 > S1 > S3` (rationale: "no mechanism" outranks manual); this is
  superseded. The test was renamed to `test_framework_beats_manual` and now
  asserts S2, and `verdict.py`'s docstring/`PRECEDENCE_ORDER` carry the canonical
  string. All tests pass. See `docs/s3_forms_upgrade.md` for the S3 form work.
- **S3 form coverage.** S3 now includes the Fowler forms (constructor, setter,
  interface, attribute) in addition to the original three kinds; see
  `docs/s3_forms_upgrade.md`. Interface and attribute forms are heuristic and
  same-file, and under-count.

- **S4 is narrow by design** — a fixed vocabulary; ambiguous names need strict
  tokens; adjacent libraries are excluded.
- **C4 is not a core construct** for strategy; it never triggers S2 on its own.
- **C3/C4 rarely appear pure** in practice (they co-occur with C1), which is why
  the benchmark uses mixed ecological groups rather than pure C3/C4 arms.
- **Name-resolution limits.** Dynamic dispatch, `getattr`, re-exports, and
  factory-generated dependencies are not chased (`C10` deferred); unresolved
  `Depends` arguments are counted in `unresolved_depends` but do not create
  graph edges.
- **Silent file drops.** A file that fails to parse is skipped entirely, so its
  constructs are invisible (there is no parse-error counter in the report).

---

## 13. Source index

| Concern | File |
|---|---|
| File/test/ignore rules, versions | `extractor/config.py` |
| Construct detection (C1–C4, placements) | `extractor/visitor.py` |
| Manual-DI evidence (S3) and symbol scans | `extractor/manual_di.py` |
| Cross-file resolution, graph, yield usage | `extractor/resolver.py` |
| Data models | `extractor/models.py` |
| Aggregation, repo walk | `extractor/extract.py` |
| S1–S4 verdict + precedence | `extractor/verdict.py` |
| Boundary regression tests | `extractor/tests/test_verdict_boundary.py` |
| Repository eligibility E1–E4 | `corpus/filter.py`, `corpus/settings.py` |
| Construct/strategy definitions | `docs/construct_catalogue.md`, `docs/reviewgate_architecture_extended.md` |
| Final results | `docs/results_consolidated.md` |
