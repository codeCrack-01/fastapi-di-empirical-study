# Extractor v2 diagnostics — development apps only

Date: 2026-12-06
Mechanical. No extractor change in this step. These are per-case reasons only.

## 1. vstorm: 8 v2 routes the imported app does not have

The imported app is `pydantic_ai_backends.remote.server.create_app(SandboxdConfig(...))`. V2 reports 29 routes; runtime has 21. The 8 extra routes:

| Route | Method | V2 file:line | Why the runtime app lacks it |
|---|---|---|---|
| `/ui` | GET | `src/pydantic_ai_backends/remote/server.py:2102` | Registered only when `service.config.ui_enabled` is true. `SandboxdConfig.ui_enabled` defaults to `False` (`server.py:508`); the runtime config does not enable it. |
| `/health` | GET | `examples/web_production/server.py:268` | Belongs to the separate `examples/web_production/server.py` app, which the imported package app never includes. |
| `/sessions/{session_id}/chat` | POST | `examples/web_production/server.py:246` | Same separate example app; never mounted in the imported package app. |
| `/sessions/{session_id}/execute` | POST | `examples/web_production/server.py:228` | Same separate example app; never mounted. |
| `/sessions/{session_id}/files` | GET | `examples/web_production/server.py:180` | Same separate example app; never mounted. |
| `/sessions/{session_id}/files` | POST | `examples/web_production/server.py:210` | Same separate example app; never mounted. |
| `/sessions/{session_id}/files/{path:path}` | GET | `examples/web_production/server.py:195` | Same separate example app; never mounted. |
| `/ws` | WEBSOCKET | `examples/predictive_analytics/server.py:92` | Belongs to the separate predictive-analytics example app; never mounted in the imported package app. |

`/ui` is the only extra route in the package app; it would never exist at runtime with the default `ui_enabled=False`. The other seven are routes of separate example apps that the imported app never includes.

## 2. schniggie: 16 strict-key mismatches and 2 missed pairs

Strict key = provider definition file + line + final provider name.

### 16 strict-key mismatches (v2-only strict keys)

All 16 are `HTTPBasic` on these routes:

`/api/generate`, `/jobs`, `/jobs/{job_id}`, `/jobs/{job_id}/cancel`,
`/jobs/{job_id}/cancel/form`, `/mcp`, `/metrics`, `/registry`,
`/services/{wrapper_id}` (GET and DELETE), `/services/{wrapper_id}/`,
`/services/{wrapper_id}/_logs`, `/services/{wrapper_id}/_regenerate`,
`/services/{wrapper_id}/_regenerate/form`, `/services/{wrapper_id}/_source`,
`/services/{wrapper_id}/delete`.

For every one:

- Truth: `fastapi.security.http.HTTPBasic` at
  `.../site-packages/fastapi/security/http.py:107`.
- V2: `HTTPBasic` at `<external>:0`.
- **Same class**, measurement artifact: v2 records external class instances as
  `<external>` with line 0; the runtime records the class definition file/line.

The 16 paired strict false negatives are the mirror of these same `HTTPBasic`
keys and are the same artifact, not additional real errors.

### 2 missed pairs

| Route | Provider | Truth definition | V2 | Classification |
|---|---|---|---|---|
| `/` | `require_auth` | `src/openapi_anything/gateway/auth.py:25` | absent | **Different function**: real miss. |
| `/generate` | `require_auth` | `src/openapi_anything/gateway/auth.py:25` | absent | **Different function**: real miss. |

These are the two loose-key missed pairs. They are not class-instance artifacts.

## 3. Route-level precision

Exact route match = same path + methods and same provider-name set.

| App | V2 routes | Exact runtime matches | Route-level precision | Unmatched |
|---|---:|---:|---:|---:|
| vstorm | 29 | 21 | 72.41% | 8 |
| azure | 26 | 22 | 84.62% | 4 |
| schniggie | 21 | 18 | 85.71% | 3 |
| **Total** | **76** | **61** | **80.26%** | **15** |

### Unmatched routes

**vstorm (8):** the eight routes in section 1. Seven belong to separate example
apps; `/ui` is disabled by `ui_enabled=False`.

**azure (4):**

| Route | Method | V2 file:line | Why the imported backend app lacks it |
|---|---|---|---|
| `/` | ROUTE | `src/functions/search_skill/blueprint.py:88` | Azure Functions `Blueprint`, not part of the imported FastAPI backend app. |
| `/.auth/me` | GET | `src/frontend/frontend_app.py:57` | Separate frontend FastAPI app; not mounted in the backend app. |
| `/config` | GET | `src/frontend/frontend_app.py:51` | Separate frontend FastAPI app; not mounted. |
| `/{full_path:path}` | GET | `src/frontend/frontend_app.py:96` | Separate frontend FastAPI app; not mounted. |

**schniggie (3):**

| Route | Method | Reason |
|---|---|---|
| `/services/{wrapper_id}/{path:path}` | `API_ROUTE` (v2) vs all verbs (runtime) | V2 records the decorator name `api_route` as the method instead of the `methods=[...]` list; route key mismatch. |
| `/` | GET | Route matched, but `require_auth` is missing from the v2 provider set (real miss). |
| `/generate` | POST | Route matched, but `require_auth` is missing from the v2 provider set (real miss). |
