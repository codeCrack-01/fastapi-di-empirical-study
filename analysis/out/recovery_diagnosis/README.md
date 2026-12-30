# Recovery diagnosis, 16 December 2026

Inputs are the corrected benchmark outputs already recorded under `analysis/out/labelling/` and `analysis/out/unseen/websocket_audit/`. No application source, extractor, or frozen artefact was modified.

## Task A — Unmatched endpoints

- **456 endpoints, 677 pairs.**
- Every endpoint's analyzer record for the same handler function was present.
- Cause: **`prefix_not_propagated` for all 456 endpoints / 677 pairs.** The analyzer recorded a path missing one or more router/include prefixes.
- `prefix_join_would_produce_runtime_path = yes` for all 456 endpoints / **677 pairs recoverable** by joining the prefix chain.
- 38 endpoints / 118 pairs in `ejupi-djenis30__careeros-local` also have the runtime `route.endpoint` as a decorated wrapper (`slowapi`) while the analyzer records the wrapped developer function. This is recorded in `wrapper_difference`; the path mismatch itself is still the missing `/api/v1` prefix.

Prefix-chain source evidence:

| Application | Source evidence |
|---|---|
| Mmodarre__Lakehouse_Plumber | `src/lhp/webapp/static_app.py:31` sets `_API_PREFIX = "/api"`; `src/lhp/webapp/app.py:147` includes each router with that prefix; router modules declare their own `APIRouter(prefix=...)` (e.g. `src/lhp/webapp/routers/project.py:44`) |
| SquidSec__SquidC5 | `src/squidc5/api/routes.py:454` declares `APIRouter(prefix="/api/v1")`; `src/squidc5/mcp/server.py:114` declares `APIRouter(prefix="/mcp")`; `src/squidc5/main.py:383,385` includes both |
| amanjha7783__ai-crime-analytics-platform | `backend/app/core/config.py:13` defaults `api_prefix` to `"/api"`; `backend/app/main.py:42` includes routers with `prefix=settings.api_prefix` |
| ejupi-djenis30__careeros-local | `backend/api/api.py:21-42` includes router prefixes; `backend/main.py:468` includes `api_router` with `prefix=settings.API_V1_STR`; `backend/core/config.py:139` sets `API_V1_STR = "/api/v1"` |
| mypaios__mypaios | Router modules declare `APIRouter(prefix="/api/...")` and are included from `app.py` (e.g. `routes/personal_routes.py:61`, `routes/email_routes.py:461`); analyzer paths omit those router prefixes |
| oodaooda__watchTower | `app/api/main.py:111` declares `v1 = APIRouter(prefix="/api/v1")`; `app/api/main.py:132` includes `v1` |

Full per-endpoint diagnosis: `task_a_unmatched_endpoints.csv`. Per-app summary: `task_a_unmatched_summary.csv`.

## Task B — Factory arguments

- **171 pairs across 6 distinct factory definitions** (7 distinct lost provider definitions behind them, because `verify_jwt` is reached through `require_role` / `require_cross_tenant_authority`).
- `all_static`: **166 pairs / 4 definitions** (`require_role`, `require_license_feature`, `rate_limit`, `demo_rate_limit`).
- `no_arguments`: **5 pairs / 2 definitions** (`require_cross_tenant_authority`, `require_user_quota`).
- `from_config_or_env`: **0 pairs / 0 definitions**.
- `from_runtime_state`: **0 pairs / 0 definitions**.
- `unknown`: **0 pairs / 0 definitions**.

Every distinct call site quote is in `task_b_factory_call_sites.csv` (98 call sites). Per-pair mapping is in `task_b_factory_pairs.csv`. Summary: `task_b_factory_summary.csv`.

## Task C — Concentration per application

- All 24 applications: **1,411 framework pairs**, **338 resolution failures**, **289 authorization failures**, **171 factory failures**.
- Authorization share: **85.50%** (289/338); factory share: **50.59%** (171/338).
- Excluding Secure-Sleuths__DHRUVA: **1,105 framework pairs**, **129 resolution failures**, **80 authorization failures**, **24 factory failures**; authorization share **62.02%** (80/129), factory share **18.60%** (24/129).

Per-application counts: `task_c_per_app.csv`. Pooled rows: `task_c_pooled.csv`.
