# T2 — `verify_jwt`: definition, how routes reach it, where the analyzer stops

## Definition

- File: `src/api/auth.py` (app repo root of `Secure-Sleuths__DHRUVA`)
- Line: **211**, `async def verify_jwt(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict`
- Guard: `if not _auth_enabled: return {"sub": "anonymous", "role": "read_only"}` at 217
- Body: `return decode_token(credentials.credentials)` at 221
- `security = HTTPBearer()` is module-level at line 22

Absolute form:
`/home/zain_khan/Documents/fastapi/unseen/apps/Secure-Sleuths__DHRUVA/repo/src/api/auth.py:211`

## How each route reaches it

Two distinct chains exist in this app.

**Chain A — visible to the analyzer (47 routes).** Two sub-cases:

- 45 routes declare the default themselves, `user: dict = Depends(verify_jwt)`,
  for example `src/api/routes/admin.py:273`, `:363`, `:465`, `:778`. The
  analyzer records it as `attached=default_param`, and also picks up
  `HTTPBearer` transitively through `verify_jwt`'s signature.
- 2 routes go through `require_admin` (`src/api/auth.py:225`), a top-level
  function whose signature is `user: dict = Depends(verify_jwt)`; `addprov`
  walks it and records `verify_jwt` as `attached=transitive`.

**Chain B — through a factory-returned closure (60 missed pairs, 60 routes).**
The endpoint declares a factory call, for example
`src/api/routes/admin.py:94`:

```python
user: dict = Depends(require_role("admin")),
```

The call graph is:

1. route endpoint → `Depends(require_role("admin"))`
2. `require_role` (`src/api/auth.py:264`) returns the nested
   `async def _check(user: dict = Depends(verify_jwt)) -> dict` at **line 286**
3. `verify_jwt` (`:211`) → `Depends(security)` → `HTTPBearer()` (`:22`)

Split of the 60: 58 routes go through `require_role._check` (`:286`) and 2
through `require_cross_tenant_authority._check` (`:379`). Eleven of the 58 also
carry `require_license_feature._check` and one carries
`require_user_quota._check` on the same route. All 60 routes are in
Secure-Sleuths; no other app reaches `verify_jwt`.

## Which analyzer step stops short

`analysis/out/extractor_v2/v2_1_extract.py`, function `provider_from_expr`
(line 109), the `ast.Call` branch (lines 123–130).

The failing sequence for `Depends(require_role("admin"))`:

1. `is_di_call` accepts `Depends`, and `signature_providers` (line 163) calls
   `provider_from_expr(d.args[0], ...)`, so the expression handed over is the
   inner call `require_role("admin")`.
2. `provider_from_expr` sees `ast.Call`, so it runs
   `res.resolve_name(call_name(expr.func), mod)`. `resolve_name` (line 92)
   finds `require_role` in `mod.funcs` and returns `kind='function'`
   (line 95).
3. The branch handles only `r['kind']=='class'` (line 126) and
   `r['kind']=='external'` (line 128). A local **function** matches neither.
4. Control falls to line 130:
   `return {'qualified': dotted(expr), 'file': '<unresolved>', ...}`.
   `dotted` (line 72) does not handle `ast.Call`, so it returns `''`.

Result: the route gets one provider with `qualified=''`, `file='<unresolved>'`,
`line=0`. That is exactly what the recorded analyzer output shows for all 60
routes — a single `default_param` provider with an empty name, the extra class
"a declared not used" in `tbreakdown/report.md`. `addprov` (line 362) and
`transit` (line 349) then call `signature_providers` on a node that is `None`,
so nothing inside the closure is ever visited. `Depends(verify_jwt)` at line
286 is never read.

Observed directly, on `src/api/routes/admin.py:94`:

```
FILE src/api/routes/admin.py LINE 94
  expr = Depends( require_role ...)
  provider_from_expr -> {'qualified': '', 'file': '<unresolved>', 'line': 0,
                         'kind': 'unresolved', 'mod': None, 'name': ''}
  resolve_name kind = function  node line = 264
```

A second, independent gap sits behind the first. `parse` (line 26) stores
nested definitions only under `m.all_funcs` (lines 59–63), while `resolve_name`
looks only at `m.funcs` (line 95 onward). Even if the call branch were taught to
descend into the factory, `_check` is not resolvable by name from a module.
So the fix is two-part: handle `kind=='function'` calls by resolving the
returned inner function, and let `resolve_name` see `all_funcs`.

Contrast that fixes the diagnosis: `require_admin` is a **top-level** function
whose signature is `user: dict = Depends(verify_jwt)`, so `addprov` walks it
transitively and the analyzer does record `verify_jwt` on the two routes that
use it. The defect is specific to factories whose dependency lives in a
returned closure.

## Determinability

Determined from code, not inferred: the empty-name provider appears in the
recorded analyzer JSON, the branch that produces it is unambiguous, and a
direct call reproduces the empty result. Nothing here is `unknown`.
