# WebSocket ground truth and recovery audit

Inputs: `probe_selected_ws.py` run in each installed app environment; frozen `analysis/out/extractor_v2/v2_1_extract.py` run once per app. No application source, extractor file, or frozen output was changed.

## Task 1 — WebSocket totals

HTTP endpoints: **1,951**; WebSocket endpoints: **10**; total: **1,961**. HTTP pairs: **1,411**; WebSocket pairs: **0**; total: **1,411**.

| Application | HTTP end. | WS end. | Total end. | HTTP pairs | WS pairs | Total pairs |
|---|---:|---:|---:|---:|---:|---:|
| AmitabhainArunachala__dharma_swarm | 146 | 3 | 149 | 10 | 0 | 10 |
| ChrysFu__hermes-feishu-a2a | 17 | 0 | 17 | 12 | 0 | 12 |
| Ciiceronee__Ciiceronee | 32 | 0 | 32 | 5 | 0 | 5 |
| Garrettc123__APEX-AI-ENGINE | 19 | 2 | 21 | 3 | 0 | 3 |
| Mmodarre__Lakehouse_Plumber | 64 | 0 | 64 | 68 | 0 | 68 |
| Secure-Sleuths__DHRUVA | 113 | 0 | 113 | 306 | 0 | 306 |
| SquidSec__SquidC5 | 146 | 2 | 148 | 134 | 0 | 134 |
| Tanishpd__linkedin-insights-microservice | 8 | 0 | 8 | 2 | 0 | 2 |
| Tanush-Jain__kelan | 34 | 2 | 36 | 20 | 0 | 20 |
| Thepizzapie__BuildersGate | 347 | 1 | 348 | 13 | 0 | 13 |
| amanjha7783__ai-crime-analytics-platform | 15 | 0 | 15 | 1 | 0 | 1 |
| breim__TAlib-altcoins-api | 5 | 0 | 5 | 1 | 0 | 1 |
| edp5__kompagnon-algo | 5 | 0 | 5 | 1 | 0 | 1 |
| ejupi-djenis30__careeros-local | 96 | 0 | 96 | 275 | 0 | 275 |
| gowrishacv__azure-ai-agent-poc | 6 | 0 | 6 | 2 | 0 | 2 |
| moy-boy__agenticdb-registry | 8 | 0 | 8 | 7 | 0 | 7 |
| mrwogu__factory-droid-openai | 11 | 0 | 11 | 16 | 0 | 16 |
| mypaios__mypaios | 540 | 0 | 540 | 145 | 0 | 145 |
| notarobot63__excerpta | 75 | 0 | 75 | 171 | 0 | 171 |
| oodaooda__watchTower | 130 | 0 | 130 | 120 | 0 | 120 |
| rmayen__halotrace | 9 | 0 | 9 | 12 | 0 | 12 |
| tbdavid2019__telegram-bot-summary | 2 | 0 | 2 | 2 | 0 | 2 |
| theSamPadilla__montaj | 65 | 0 | 65 | 29 | 0 | 29 |
| toineenzo__tprint | 58 | 0 | 58 | 56 | 0 | 56 |
| **Total** | **1951** | **10** | **1961** | **1411** | **0** | **1411** |

## Task 2 — Does the frozen analyzer recognise WebSocket decorators?

**Yes.** `analysis/out/extractor_v2/v2_1_extract.py:10` defines `ROUTES={'get','post','put','patch','delete','options','head','api_route','route','websocket'}`. The decorator loop at lines 264–278 accepts any call whose attribute name is in `ROUTES`; line 270 reads the attribute, line 271 rejects names not in `ROUTES`, and line 276 otherwise records `["WEBSOCKET"]`. Therefore `@app.websocket` and `@router.websocket` are both treated as route declarations. No WebSocket pair is an automatic miss by scope.

## Task 3 — Analyzer runs

All 24 runs returned 0. The frozen analyzer produced **1,959** routes and **1,177** provider pairs in total.

| Application | Analyzer routes | Analyzer provider pairs | rc |
|---|---:|---:|---:|
| AmitabhainArunachala__dharma_swarm | 174 | 10 | 0 |
| ChrysFu__hermes-feishu-a2a | 19 | 12 | 0 |
| Ciiceronee__Ciiceronee | 32 | 5 | 0 |
| Garrettc123__APEX-AI-ENGINE | 20 | 3 | 0 |
| Mmodarre__Lakehouse_Plumber | 63 | 68 | 0 |
| Secure-Sleuths__DHRUVA | 114 | 163 | 0 |
| SquidSec__SquidC5 | 148 | 134 | 0 |
| Tanishpd__linkedin-insights-microservice | 8 | 2 | 0 |
| Tanush-Jain__kelan | 50 | 20 | 0 |
| Thepizzapie__BuildersGate | 348 | 0 | 0 |
| amanjha7783__ai-crime-analytics-platform | 15 | 1 | 0 |
| breim__TAlib-altcoins-api | 4 | 1 | 0 |
| edp5__kompagnon-algo | 3 | 1 | 0 |
| ejupi-djenis30__careeros-local | 95 | 274 | 0 |
| gowrishacv__azure-ai-agent-poc | 6 | 2 | 0 |
| moy-boy__agenticdb-registry | 10 | 7 | 0 |
| mrwogu__factory-droid-openai | 14 | 8 | 0 |
| mypaios__mypaios | 552 | 138 | 0 |
| notarobot63__excerpta | 75 | 167 | 0 |
| oodaooda__watchTower | 73 | 60 | 0 |
| rmayen__halotrace | 9 | 12 | 0 |
| tbdavid2019__telegram-bot-summary | 4 | 4 | 0 |
| theSamPadilla__montaj | 65 | 29 | 0 |
| toineenzo__tprint | 58 | 56 | 0 |

## Task 4 — Recovery

Exact = same provider final name, project-relative definition file and definition line; external providers are matched by name because they have no file/line. Name-only = same final name, and includes exact matches. A route is matched only when path and method set agree after dropping HEAD; WebSocket uses `WEBSOCKET`.

| Scope | Framework pairs | Pairs on matched routes | Exact TP | Name-only TP | Exact extra (matched) | Analyzer-only route pairs |
|---|---:|---:|---:|---:|---:|---:|
| HTTP only | 1411 | 734 | 396 | 480 | 170 | 611 |
| Including WebSocket | 1411 | 734 | 396 | 480 | 170 | 611 |

Exact recall over every framework pair: **28.07%** (396/1411). Exact recall over matched-route pairs: **53.95%** (396/734). Name-only recall over every pair: **34.02%**; over matched-route pairs: **65.40%**. Name-only adds **84** pairs beyond exact.

The analyzer produces **170** pairs the framework does not run on matched routes, plus **611** pairs on analyzer-only routes: **781** in total.

| Application | Framework pairs | Matched-route pairs | Exact | Name-only | Exact extra | Analyzer-only pairs |
|---|---:|---:|---:|---:|---:|---:|
| AmitabhainArunachala__dharma_swarm | 10 | 10 | 10 | 10 | 0 | 0 |
| ChrysFu__hermes-feishu-a2a | 12 | 12 | 0 | 12 | 12 | 0 |
| Ciiceronee__Ciiceronee | 5 | 5 | 5 | 5 | 0 | 0 |
| Garrettc123__APEX-AI-ENGINE | 3 | 3 | 3 | 3 | 0 | 0 |
| Mmodarre__Lakehouse_Plumber | 68 | 0 | 0 | 0 | 0 | 68 |
| Secure-Sleuths__DHRUVA | 306 | 306 | 97 | 97 | 66 | 0 |
| SquidSec__SquidC5 | 134 | 0 | 0 | 0 | 0 | 134 |
| Tanishpd__linkedin-insights-microservice | 2 | 2 | 2 | 2 | 0 | 0 |
| Tanush-Jain__kelan | 20 | 20 | 20 | 20 | 0 | 0 |
| Thepizzapie__BuildersGate | 13 | 13 | 0 | 0 | 0 | 0 |
| amanjha7783__ai-crime-analytics-platform | 1 | 0 | 0 | 0 | 0 | 1 |
| breim__TAlib-altcoins-api | 1 | 1 | 0 | 1 | 1 | 0 |
| edp5__kompagnon-algo | 1 | 1 | 0 | 1 | 1 | 0 |
| ejupi-djenis30__careeros-local | 275 | 0 | 0 | 0 | 0 | 274 |
| gowrishacv__azure-ai-agent-poc | 2 | 2 | 2 | 2 | 0 | 0 |
| moy-boy__agenticdb-registry | 7 | 7 | 7 | 7 | 0 | 0 |
| mrwogu__factory-droid-openai | 16 | 16 | 0 | 8 | 8 | 0 |
| mypaios__mypaios | 145 | 6 | 6 | 6 | 0 | 132 |
| notarobot63__excerpta | 171 | 171 | 147 | 147 | 20 | 0 |
| oodaooda__watchTower | 120 | 60 | 60 | 60 | 0 | 0 |
| rmayen__halotrace | 12 | 12 | 2 | 12 | 10 | 0 |
| tbdavid2019__telegram-bot-summary | 2 | 2 | 1 | 2 | 1 | 2 |
| theSamPadilla__montaj | 29 | 29 | 29 | 29 | 0 | 0 |
| toineenzo__tprint | 56 | 56 | 5 | 56 | 51 | 0 |
| **Total** | **1411** | **734** | **396** | **480** | **170** | **611** |

HTTP-only and including-WebSocket pair figures are identical because the ten WebSocket endpoints resolve zero providers. HTTP-only route counts are ten lower (1,951 vs 1,961 endpoints; 1,021 vs 1,030 matched routes). The CSV records both scopes.

## Task 5 — Every missed pair

Missed pairs classified here are the **338** strict misses on routes the analyzer matched. The other **677** framework pairs lie on routes the analyzer did not match at all; they are route-level misses and have no provider-level cause in this scheme.

### By cause

| Cause | Pairs | Share |
|---|---:|---:|
| provider returned by a factory | 171 | 50.59% |
| provider defined in an installed package | 71 | 21.01% |
| project-internal provider recorded as external | 60 | 17.75% |
| provider defined inside the application-building function | 20 | 5.92% |
| callable object | 15 | 4.44% |
| unknown | 1 | 0.30% |
| **Total** | **338** | **100%** |

### By what the missing provider supplies

| Supply | Pairs | Share |
|---|---:|---:|
| authentication or authorization check | 289 | 85.50% |
| database session or connection | 9 | 2.66% |
| configuration or settings | 3 | 0.89% |
| external service client | 0 | 0.00% |
| request parsing or validation | 13 | 3.85% |
| other | 24 | 7.10% |
| unknown | 0 | 0.00% |
| **Total** | **338** | **100%** |

Licence and quota gates are counted as authorization, matching Table 3 of the paper. `other` is the two rate-limit providers in notarobot63__excerpta.

**19 distinct provider definitions** (application, file, line, name) lie behind the 338 missed pairs.

| Pairs | Application | Provider | Definition | Cause | Supply |
|---:|---|---|---|---|---|
| 62 | Secure-Sleuths__DHRUVA | `HTTPBearer` | `venv/lib/python3.12/site-packages/fastapi/security/http.py:222` | provider defined in an installed package | authentication or authorization check |
| 60 | Secure-Sleuths__DHRUVA | `verify_jwt` | `src/api/auth.py:211` | provider returned by a factory | authentication or authorization check |
| 58 | Secure-Sleuths__DHRUVA | `_check` | `src/api/auth.py:286` | provider returned by a factory | authentication or authorization check |
| 45 | toineenzo__tprint | `require_api_auth` | `app/auth.py:33` | project-internal provider recorded as external | authentication or authorization check |
| 26 | Secure-Sleuths__DHRUVA | `_check` | `src/api/feature_gates.py:45` | provider returned by a factory | authentication or authorization check |
| 23 | notarobot63__excerpta | `dependency` | `app/ratelimit.py:50` | provider returned by a factory | other |
| 13 | Thepizzapie__BuildersGate | `Page` | `bgate_ui/api.py:227` | callable object | request parsing or validation |
| 12 | ChrysFu__hermes-feishu-a2a | `require_internal` | `src/hermes_a2a/api.py:56` | provider defined inside the application-building function | authentication or authorization check |
| 8 | mrwogu__factory-droid-openai | `HTTPBearer` | `venv/lib/python3.12/site-packages/fastapi/security/http.py:224` | provider defined in an installed package | authentication or authorization check |
| 8 | mrwogu__factory-droid-openai | `require_auth` | `src/factory_droid_openai/app.py:1005` | provider defined inside the application-building function | authentication or authorization check |
| 8 | rmayen__halotrace | `get_db` | `app/database.py:34` | project-internal provider recorded as external | database session or connection |
| 6 | toineenzo__tprint | `require_session_auth` | `app/auth.py:50` | project-internal provider recorded as external | authentication or authorization check |
| 2 | Secure-Sleuths__DHRUVA | `_check` | `src/api/auth.py:379` | provider returned by a factory | authentication or authorization check |
| 2 | rmayen__halotrace | `get_settings` | `app/config.py:27` | callable object | configuration or settings |
| 1 | Secure-Sleuths__DHRUVA | `_check` | `src/api/feature_gates.py:210` | provider returned by a factory | authentication or authorization check |
| 1 | breim__TAlib-altcoins-api | `get_settings` | `venv/lib/python3.12/site-packages/talib_altcoins_api/core/config.py:66` | provider defined in an installed package | configuration or settings |
| 1 | edp5__kompagnon-algo | `get_db` | `src/db/session.py:21` | project-internal provider recorded as external | database session or connection |
| 1 | notarobot63__excerpta | `dependency` | `app/demo.py:466` | provider returned by a factory | other |
| 1 | tbdavid2019__telegram-bot-summary | `verify_token` | `app/api.py:45` | unknown | authentication or authorization check |

## Task 6 — Application-state providers

Yes. Under the paper’s ambient-state form (a provider whose return reads `request.app.state` or `request.state`), two applications declare such a provider. `moy-boy__agenticdb-registry:app/state.py:21 get_app_state` returns `request.app.state.app_state`; all 7 of its pairs are exact matches. `mypaios__mypaios:src/auth_helpers.py:8 get_current_user` returns `request.state.current_user`; 1 of its 14 pairs is an exact match, and the other 13 are on routes the analyzer did not match at all.

`SquidSec__SquidC5` has two helpers that return `request.app.state.app_state` (`src/squidc5/api/deps.py:13 get_state`, `src/squidc5/mcp/server.py:40 _get_state`), but neither is used through `Depends`; they are called directly inside route bodies or auth helpers, so they contribute no provider pairs.

Additional providers read application state without returning the state object:

| Application | Provider | Relation | Pairs | Matched-route pairs | Exact |
|---|---|---|---:|---:|---:|
| Mmodarre__Lakehouse_Plumber | `lhp.webapp.dependencies.get_inspection` | returns inspection facade cached on request.app.state.facades | 17 | 0 | 0 |
| Mmodarre__Lakehouse_Plumber | `lhp.webapp.dependencies.get_dependency` | returns dependency facade cached on request.app.state.facades | 11 | 0 | 0 |
| Mmodarre__Lakehouse_Plumber | `lhp.webapp.dependencies.get_sandbox` | returns sandbox facade cached on request.app.state.facades | 1 | 0 | 0 |
| SquidSec__SquidC5 | `squidc5.mcp.server._auth` | reads request.app.state.app_state; returns AuthContext | 4 | 0 | 0 |
| mypaios__mypaios | `core.middleware.require_admin` | reads request.app.state.auth_manager; returns None | 59 | 4 | 4 |
| mypaios__mypaios | `src.auth_helpers.require_user` | reads request.app.state.auth_manager; returns str | 27 | 1 | 1 |

The Mmodarre providers return facades cached on `request.app.state.facades`; they are indirect ambient returns. Their routes did not match the analyzer, so their zero recovery is route-level, not provider-level.

