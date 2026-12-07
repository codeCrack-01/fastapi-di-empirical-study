# Checks 3 — extractor v2

Date: 2026-12-06
Mechanical. No extractor change in this step. Frozen tag `extractor-v2-frozen`.

## 1. schniggie precision keys and the 2 extra pairs

The figures in the frozen-v2 report came from **`analysis/out/extractor_v2/compare_dev.py`**:

- loose key: route + final provider name;
- strict key: route + provider definition file + line + final provider name.

External-class normalisation was **not** applied in that script. It was the separate `diagnostics2_score.py` re-score.

The two pairs v2 reports that the runtime truth does not:

| Route | Provider | Attachment code |
|---|---|---|
| `/` | `HTTPBasic` | `gateway/main.py:76-78` includes `hub_router` with `dependencies=[Depends(require_auth)]`; `auth.py:22` creates `_basic = HTTPBasic(auto_error=False)` and `auth.py:27` has `credentials: ... = Depends(_basic)`. |
| `/generate` | `HTTPBasic` | Same include-router attachment and same `_basic` subdependency. |

Routes are defined at `gateway/hub_ui.py:62` (`/`) and `gateway/hub_ui.py:70` (`/generate`).

Classification: **not a real extractor error.** V2 includes the subdependency of the include-router dependency (`require_auth` → `_basic`). The runtime truth recorded the include dependency `require_auth` but did not expand its subdependencies for lazy `_IncludedRouter` contexts. The difference is in what the runtime truth recorded, not in what the app imports.

## 2. Primary-run dependency split

Primary universe: production routes excluding paths containing `examples/`, `example/`, `docs/`, `demo/`, `tests/`, `test/`.

| Category | Unique `(route, provider)` pairs |
|---|---:|
| Direct: default param, inline Annotated, alias Annotated, route decorator, `add_api_route` | 99,420 |
| Inherited: router, `include_router`, app level | 6,617 |
| Transitive: sub-dependencies | 69,954 |
| Other | 0 |
| **Total** | **175,991** |

Distinct `(route, provider)` pairs after removing duplicates: **175,991**. The attachment categories already use one pair once, with precedence direct → inherited → transitive.

## 3. Clean bare-default baseline

Rule: only bare `Depends(...)` or `Security(...)` with a `Name` argument, written as a parameter default. No import aliases, no `Annotated`, no router/app level.

| Rule | Handlers | Async | Sync | Edges | Zero-dependency | Zero share | Async → sync provider | Share |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Clean bare-default baseline | 127,322 | 78,910 | 48,412 | 70,007 | 78,534 | 61.6814% | 2,290 | 2.9020% |
| Frozen v2 | 127,322 | 78,910 | 48,412 | 175,991 | 56,078 | 44.0442% | 17,281 | 21.8996% |

Share of v2-exposed async handlers not seen by the clean baseline:
**15,188 / 17,281 = 87.8884%**.

## 4. `no_route_object` (102 records)

Code form: the route decorator uses a **keyword** path/route argument instead of a positional one, for example:

```python
@router.post(path="/oidc_login/{provider_id}")
```

V2 reads the route path from `dec.args[0]`; when the path is only in `path=`/`route=`, it records no route object.

- Records: **102**
- Repos: **14**

10 random examples, seed 42:

| # | Repo | File | Line | Method | Endpoint |
|---:|---|---|---:|---|---|
| 1 | aoxendine3__sovra-core-lighthouse | `AutoGPT/autogpt_platform/backend/backend/api/features/v1.py` | 455 | POST | `execute_graph_block` |
| 2 | ral-facilities__ldap-jwt-auth | `ldap_jwt_auth/routers/login.py` | 58 | POST | `oidc_login` |
| 3 | ral-facilities__ldap-jwt-auth | `ldap_jwt_auth/routers/refresh.py` | 25 | POST | `refresh_access_token` |
| 4 | GIScience__cachet-alertmanager-webhook-adapter | `src/cachet_adapter/route/component_mapping.py` | 45 | PUT | `alter_component_mapping` |
| 5 | aoxendine3__sovra-core-lighthouse | `AutoGPT/autogpt_platform/backend/backend/api/features/v1.py` | 1607 | GET | `get_graph_execution` |
| 6 | aoxendine3__sovra-core-lighthouse | `AutoGPT/autogpt_platform/backend/backend/api/features/v1.py` | 643 | POST | `configure_user_auto_top_up` |
| 7 | AbdulWaheedaecon__Copilot-Studio-and-Azure | `accelerators/sharepoint-connector/function_app.py` | 301 | ROUTE | `sp_search` |
| 8 | aoxendine3__sovra-core-lighthouse | `AutoGPT/autogpt_platform/backend/backend/api/features/v1.py` | 1921 | DELETE | `delete_graph_execution_schedule` |
| 9 | Mooncore-inc__demon-cry | `core/api/investigate.py` | 24 | POST | `investigate` |
| 10 | ral-facilities__ldap-jwt-auth | `ldap_jwt_auth/routers/maintenance.py` | 22 | GET | `get_maintenance_state` |
