# T3 — `extractor/manual_di.py`: when a line counts as a manual wiring site

Entry point is `scan_manual_di` (line 265), which runs `ManualDiVisitor.visit`.
`visit_FunctionDef` / `visit_AsyncFunctionDef` (70–76) call `_scan_function`
(80), which calls `_scan_di_positions` (92). Every `ast.Call` in the function
subtree is tested there. A line is recorded as a site only if **all** of the
following hold, in this code order:

1. **It is a call.** `isinstance(node, ast.Call)` — 94–96.
2. **The callee is a plain or dotted name.** `callee = self._dotted(node.func)`
   is not `None` — 97–99, where `_dotted` (253–262) accepts only `Name` or an
   `Attribute` chain rooted at a `Name`.
3. **The callee is a DI call** — `self._di_call_kind(callee)` returns a string,
   which needs both conditions inside `_di_call_kind` (121–130):
   - a. the last dotted component is in `FASTAPI_DI_NAMES` (`Depends`,
     `Security`) — 123–125; **and**
   - b. that component is a key of `self._di_aliases` — 126–127, populated only
     by `from <module> import Depends|Security [as alias]` in `visit_ImportFrom`
     (54–62). A bare `Depends` with no matching import returns `None`, and so
     does `fastapi.Depends` after a plain `import fastapi`, by design (comment
     at 128–130).
4. **There is a first positional argument.** `if not node.args: continue` —
   104–105. No argument, no site.
5. **The argument reduces to a name.** `target = self._resolve_dependency_target(node.args[0])`
   is not `None` — 106–108, where `_resolve_dependency_target` (132–136)
   returns `_dotted(arg.func)` if the argument is itself a call, else
   `_dotted(arg)`. So `Depends(get_db)`, `Depends(Container)` and
   `Depends(Container())` all qualify; a lambda or subscript does not.
6. **The target is a hand-written class or a local DI alias.**
   `_classify_dependency(target, di_name)` (138–165) must return a non-`None`
   kind, which happens only if either:
   - a. `self._local_defs[target]` is an `ast.ClassDef` — 147–148. Kind is
     `callable_class_dependency`, with detail suffix "with locally defined
     `__call__`" when `_defines_call` (167–171) finds one, otherwise "with
     locally defined class"; **or**
   - b. `target in self._di_aliases` and that alias's module satisfies
     `_is_local_module` (158–164, 199–209). Kind is `local_di_alias`.
   
   A locally defined **function** is deliberately rejected here — the docstring
   at 140–146 says `Depends(get_db)` over a repo-local provider is the
   framework's own idiom, so it is not hand wiring.
7. **Record.** If the kind is non-`None`, a `ManualDiSite` is appended (110–119)
   with `line = node.lineno` (the line of the `Depends`/`Security` call, not the
   definition), `col`, `kind`, `detail`, and `context_function =
   self._fn_stack[-1]`.

Three consequences follow from the code and matter for interpreting the count:

- **Module-level wiring is invisible.** There is no `visit_Call`; sites are only
  collected from inside a function body via `_scan_function`. A
  `dependencies=[Depends(X)]` list on `FastAPI(...)` or `include_router(...)` is
  never examined.
- **Classes in other files are invisible.** `_local_defs` is filled by
  `visit_ClassDef`/`visit_FunctionDef` (66–76), and `visit_FunctionDef` does not
  call `generic_visit`, so only top-level definitions in the same file are
  indexed. There is no import resolution. This is the dominant reason the rule
  fires so rarely.
- **The `local_di_alias` branch is effectively unreachable.** It tests the
  *argument* to `Depends` against `_di_aliases`, so it can only fire when a
  dependency target is itself a name imported as `Depends`/`Security`. No such
  site exists.

## Real examples

The rule fires **exactly four times** in `study_repos/corpus` (3,584
repositories, tests and ignored directories excluded): all four are
`callable_class_dependency`, none are `local_di_alias`. A fifth real example
does not exist, so four are given rather than five invented ones. Re-running the
same rule over the 180 runnable app copies finds the same two healthspan sites
and nothing else.

### 1. `NeuroticGamer99__healthspan`

File: `src/healthspan/api_security.py`, line **376**, inside `require`.

```python
375	    if scope == PUBLIC:
376	        return Depends(_PublicMarker())
377	    if scope not in tokens.SCOPES:
```

`_PublicMarker` is a same-file class at line 96; detail recorded:
`Depends(_PublicMarker) with locally defined __call__`.

### 2. `NeuroticGamer99__healthspan`

File: `src/healthspan/api_security.py`, line **382**, inside `require`.

```python
381	        )
382	    return Depends(_ScopedRequirement(scope))
383	
```

`_ScopedRequirement` is a same-file class at line 260; detail:
`Depends(_ScopedRequirement) with locally defined __call__`.

### 3. `PodZonePlatformEngineering__gitopsapi`

File: `src/gitopsgui/api/auth.py`, line **75**, inside `require_role`.

```python
73	        caller: CallerInfo = require_role("build_manager")
74	    """
75	    return Depends(_RoleChecker(*allowed_roles))
```

`_RoleChecker` is a same-file class at line 50 with `__call__` at line 60;
detail: `Depends(_RoleChecker) with locally defined __call__`.

### 4. `SanjeevaRDodlapati__OmicsOracle`

File: `archive/auth-duplicate-api-keys-oct15/auth/api_keys.py`, line **123**,
in the signature of `get_current_user`.

```python
122	
123	async def get_current_user(user_id: str = Depends(APIKeyAuth(required=True))) -> str:
124	    """
```

`APIKeyAuth` is a same-file class at line 20 with `__call__` at line 32;
detail: `Depends(APIKeyAuth) with locally defined __call__`. Note the path is an
archived duplicate inside the repository, which is still inside the repo copy.

## What the four examples show

Two of the four are a factory returning `Depends(Cls())` (healthspan,
gitopsapi); one is a default-parameter injection of a callable class (Omics);
one repo accounts for two sites. Every one is a class-based callable, which is
the only reachable kind. If this pass is meant to support S3 claims, the
cross-file gap above is the binding constraint, not the classifier.
