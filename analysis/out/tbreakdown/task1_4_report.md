# Tasks 1–4: RQ2 misses, verify_jwt, manual-DI rule, provenance

Date: 2026-12-14. Read-only over frozen outputs; no analyzer run.

## Task 1 — the 302 missed route-provider pairs

One row per pair: `analysis/out/tbreakdown/missed_302_categories.csv`.

Columns: `repo, route, methods, provider, definition_file, definition_line, category, evidence, cause`.

There are **13 unique provider definitions** behind the 302 pairs. Categories and totals:

| Category | All 13 apps | Excluding Secure-Sleuths |
|---|---:|---:|
| authentication or authorization check | 286 | 79 |
| database session or connection | 8 | 8 |
| configuration or settings | 2 | 2 |
| request parsing or validation | 6 | 6 |
| external service client | 0 | 0 |
| other | 0 | 0 |
| unknown | 0 | 0 |
| **Total** | **302** | **95** |

Provider-level counts (all 13):

| Provider | Definition | Pairs | Category |
|---|---|---:|---|
| `HTTPBearer` | `fastapi/security/http.py:222` (external) | 68 | authentication or authorization check |
| `verify_jwt` | `src/api/auth.py:211` | 60 | authentication or authorization check |
| `_check` (`require_role`) | `src/api/auth.py:286` | 58 | authentication or authorization check |
| `require_api_auth` | `app/auth.py:33` | 45 | authentication or authorization check |
| `_check` (`require_license_feature`) | `src/api/feature_gates.py:45` | 26 | authentication or authorization check |
| `require_internal` | `src/hermes_a2a/api.py:56` | 12 | authentication or authorization check |
| `get_db` | `app/database.py:34` | 8 | database session or connection |
| `require_auth` | `src/factory_droid_openai/app.py:1005` | 8 | authentication or authorization check |
| `require_session_auth` | `app/auth.py:50` | 6 | authentication or authorization check |
| `Page` | `bgate_ui/api.py:227` | 6 | request parsing or validation |
| `get_settings` | `app/config.py:28` | 2 | configuration or settings |
| `_check` (`require_cross_tenant_authority`) | `src/api/auth.py:379` | 2 | authentication or authorization check |
| `_check` (`require_user_quota`) | `src/api/feature_gates.py:210` | 1 | authentication or authorization check |

Secure-Sleuths contributes **207** of the 302: 60 `HTTPBearer`, 60 `verify_jwt`, 87 `_check`, all authentication/authorization. Excluding it leaves **95** pairs: 79 auth, 8 DB, 2 config, 6 request parsing.

Evidence sentences used for each category are in the CSV; examples:

- `verify_jwt`: “Decodes and validates the JWT, or returns an anonymous read-only user when auth is disabled.”
- `_check` (`require_role`): “Rejects users whose role is not in the allowed roles with 403; mssp_admin bypasses the check.”
- `get_db`: “Creates a SessionLocal, yields it to the request, and closes it in finally.”
- `get_settings`: “Returns a cached Settings object.”
- `Page`: “Validates limit/offset query parameters and clamps them for pagination.”

## Task 2 — `verify_jwt`

Definition: **`src/api/auth.py:211`** in `Secure-Sleuths__DHRUVA`:

```python
async def verify_jwt(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    ...
```

It is reached by **60 routes** that the strict comparison misses. One row per route:
`analysis/out/tbreakdown/verify_jwt_missed_routes.csv`.

Route mechanisms (not mutually exclusive; 70 mechanism mentions across 60 routes):

| Route mechanism | Routes |
|---|---:|
| `require_role(...)` | 58 |
| `require_license_feature(...)` | 8 |
| `require_cross_tenant_authority()` | 2 |
| `require_user_quota()` | 1 |
| `require_multi_tenant` | 1 |

The common path is `Depends(require_role(...))` → the returned nested `_check` → `Depends(verify_jwt)` inside `_check`. A few routes combine the role gate with a license/quota gate.

**Where v2.1 stops:** `v2_1_extract.py` resolves the `Depends(require_role(...))` call to the **factory** `require_role` (`provider_from_expr`, lines 124–130). `addprov`/`transit` (lines 349–373) then inspect only that factory’s **signature**; they do not inspect the nested `_check` returned by the factory. `verify_jwt` is in the body of `_check`, so the analyzer never reaches it. The route is matched; the provider chain stops at the factory.

## Task 3 — exact `manual_di.py` rule

Conditions, in code order:

1. Visit every function (`visit_FunctionDef` / `visit_AsyncFunctionDef`); inside it, walk every `ast.Call` (`_scan_di_positions`, lines 92–95).
2. The callee must be dotted-resolvable (`_dotted`, lines 97–99).
3. The callee’s final name must be in `FASTAPI_DI_NAMES` (`Depends`/`Security`) **and** the name must have been imported as a DI alias (`_di_call_kind`, lines 121–130). A bare `Depends(...)` without the import is not accepted.
4. The call must have at least one positional argument (lines 104–105).
5. The first argument must resolve to a dotted target; if it is a call, use the call’s function (`_resolve_dependency_target`, lines 132–136).
6. If the target is a locally defined `ClassDef`, record `callable_class_dependency`; add “with locally defined `__call__`” when `__call__` exists (`_classify_dependency`, lines 147–157).
7. Else, if the target is a DI alias whose module is local, record `local_di_alias` (lines 158–164).
8. Otherwise no site is recorded (line 165).

A locally defined **function** passed to `Depends` is deliberately not a manual site; it is framework-native DI (docstring, lines 141–145).

Ambient provider rule: a function whose **direct** `Return` contains `request.state.X`, `app.state.X`, `websocket.state.X`, `request.app.state.X`, or `self.app.state.X` is recorded as an ambient-state provider (`_returns_ambient_state` / `_is_ambient_read`, lines 213–246). The repo-level pass keeps only helpers whose names are actually called (`scan_manual_di`, lines 265–280).

Five real examples (3 surrounding lines):

```python
# PodZonePlatformEngineering/gitopsapi, src/gitopsgui/api/auth.py:75
    Returns a Depends() object so it can be used directly as a parameter default:
        caller: CallerInfo = require_role("build_manager")
    """
    return Depends(_RoleChecker(*allowed_roles))
```

```python
# SanjeevaRDodlapati/OmicsOracle, archive/auth-duplicate-api-keys-oct15/auth/api_keys.py:123
    return None


async def get_current_user(user_id: str = Depends(APIKeyAuth(required=True))) -> str:
    """
    Get current authenticated user.
```

```python
# NeuroticGamer99/healthspan, src/healthspan/api_security.py:382
            f"unknown scope {scope!r}; valid: {sorted(tokens.SCOPES)} "
            f"or the {PUBLIC!r} marker (ADR-0026)"
        )
    return Depends(_ScopedRequirement(scope))


def route_scope(route: APIRoute) -> str | None:
```

```python
# NeuroticGamer99/healthspan, src/healthspan/api_security.py:376
    otherwise deny every caller forever, so it fails at app assembly.
    """
    if scope == PUBLIC:
        return Depends(_PublicMarker())
    if scope not in tokens.SCOPES:
        raise ValueError(
```

```python
# orbingol/soju-platform, src/soju/backend/services/deps.py:14
def get_services(request: Request) -> AppServices:
    """Return :class:`AppServices` from ``request.app.state``."""
    return request.app.state.services
```

## Task 4 — provenance of the reported numbers

`corpus_labels_v0.5.csv` is tracked at commit **`b18414d`**. The `corpus/reports_v0.5/` files are **untracked**; they were generated by the extractor code at **`1eb7223`** (the commit that contains `manual_di_forms.py` / `reextract_corpus.py`). No commit contains the v0.5 report files themselves.

| Number | Value | File | Commit |
|---|---:|---|---|
| S1 repos | 518 | `analysis/out/corpus_labels_v0.5.csv` | `b18414d` |
| S2 repos | 1,368 | `analysis/out/corpus_labels_v0.5.csv` | `b18414d` |
| S3 repos | 286 | `analysis/out/corpus_labels_v0.5.csv` | `b18414d` |
| S4 repos | 7 | `analysis/out/corpus_labels_v0.5.csv` | `b18414d` |
| `depends` repos | 1,371 | `corpus/reports_v0.5/*.json` | `1eb7223` (untracked outputs) |
| `depends` sites | 98,243 | `corpus/reports_v0.5/*.json` | `1eb7223` |
| `annotated_depends` repos | 384 | `corpus/reports_v0.5/*.json` | `1eb7223` |
| `annotated_depends` sites | 12,478 | `corpus/reports_v0.5/*.json` | `1eb7223` |
| `yield_dep` repos | 759 | `corpus/reports_v0.5/*.json` | `1eb7223` |
| `yield_dep` sites | 1,003 | `corpus/reports_v0.5/*.json` | `1eb7223` |
| `security` repos | 104 | `corpus/reports_v0.5/*.json` | `1eb7223` |
| `security` sites | 620 | `corpus/reports_v0.5/*.json` | `1eb7223` |
| `manual_di_site` repos | 956 | `corpus/reports_v0.5/*.json` | `1eb7223` |
| `manual_di_site` sites | 14,687 | `corpus/reports_v0.5/*.json` | `1eb7223` |
| `ambient_state_provider` repos | 169 | `corpus/reports_v0.5/*.json` | `1eb7223` |
| `ambient_state_provider` sites | 489 | `corpus/reports_v0.5/*.json` | `1eb7223` |
| `router_dep` repos / sites | 199 / 927 | `corpus/reports_v0.5/*.json` | `1eb7223` |
| `app_dep` repos / sites | 24 / 26 | `corpus/reports_v0.5/*.json` | `1eb7223` |
| `override` repos / sites | 26 / 151 | `corpus/reports_v0.5/*.json` | `1eb7223` |
| `callable_class_dep` repos / sites | 4 / 7 | `corpus/reports_v0.5/*.json` | `1eb7223` |
| accepted reports | 2,179 | `corpus/reports_v0.5/*.json` | `1eb7223` |

**Version-label disagreement:** `corpus/reports_v0.4/` is labelled internally as extractor **0.2.1**, schema **0.2** — not 0.4. Flag it. `corpus/reports_v0.3/` is 0.3.0/0.3 and `corpus/reports_v0.5/` is 0.5.0/0.5; those agree. `corpus/reports/` contains a mix of 0.2.0 and 0.2.1, but the directory has no version suffix.
