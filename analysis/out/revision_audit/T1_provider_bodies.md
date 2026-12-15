# T1 — What the 302 missed route-provider pairs actually are

Scope: the 302 strict false negatives at rung L5 in
`analysis/out/tbreakdown/report.md`. Reproduced exactly (302 rows, zero
mismatch) from the recorded outputs:

- runtime: `analysis/out/unseen/results/T_B0|T_B1_9|T_B10/<repo>.json`
- analyzer: `analysis/out/unseen/analyzer_v21/T_B0|T_B1_9|T_B10/<repo>.json`
- comparison: strict key `(relative file, def line, final name)`; a pair is
  missed when its strict key is absent from the set of analyzer providers whose
  `attached` form is in the L5 union.

Row-level output: `t1_missed_pairs.csv` (302 data rows).
Reproducer: `t1_provider_bodies.py`.

## Coverage

| Quantity | Value |
|---|---:|
| T successes with recorded outputs | 24 |
| Of those, apps with runtime provider pairs | 13 |
| Apps contributing at least one missed pair | 6 |
| Missed pairs (total) | 302 |
| Distinct provider definitions behind those 302 pairs | 13 |

So "across all 13 applications" and "all 24" give the same total: the other
seven apps with runtime pairs have no missed pair.

Per app: Secure-Sleuths\_\_DHRUVA 207, toineenzo\_\_tprint 51,
mrwogu\_\_factory-droid-openai 16, ChrysFu\_\_hermes-feishu-a2a 12,
rmayen\_\_halotrace 10, Thepizzapie\_\_BuildersGate 6.

## The 13 definitions, read from their bodies

`HTTPBearer` is third-party: the two instances belong to the two app venvs
(`.../venv/lib/python3.11/site-packages/fastapi/security/http.py`). The venvs do
not ship the same FastAPI: Secure-Sleuths has 0.136.1 (class at 222, `__call__`
at 303) and factory-droid has 0.165.2 (class at 224, `__call__` at 305). All
other paths are relative to the app's `repo/` directory.

| n | Provider | Definition | Category | What the body does |
|---:|---|---|---|---|
| 68 | `HTTPBearer` | FastAPI 0.136.1, class :222, `__call__` :303 (60 pairs, Secure-Sleuths venv); FastAPI 0.165.2, class :224, `__call__` :305 (8 pairs, factory-droid venv); both under `site-packages/fastapi/security/http.py` | authentication or authorization check | Reads the `Authorization` header, splits scheme and credential, raises 403 when absent or not bearer, and returns a credentials object without verifying the token itself. |
| 60 | `verify_jwt` | src/api/auth.py:211 | authentication or authorization check | Returns an anonymous read-only dict when auth is disabled, otherwise calls `decode_token(credentials.credentials)` to decode and verify the JWT payload. |
| 58 | `_check` (in `require_role`) | src/api/auth.py:286 | authentication or authorization check | When auth is enabled, compares `user["role"]` with the roles captured by the enclosing factory and raises 403 unless it matches or is `mssp_admin`. |
| 45 | `require_api_auth` | app/auth.py:33 | authentication or authorization check | Allows the request when the session is authed, when the bearer token equals `config.PRINT_API_TOKEN`, or when auth is disabled and no token is set, and otherwise raises 401. |
| 26 | `_check` (in `require_license_feature`) | src/api/feature_gates.py:45 | other | Reads the cached licence via `get_license_info()` and raises 403 with an upgrade message when the licence lacks the requested feature. |
| 12 | `require_internal` | src/hermes_a2a/api.py:56 | authentication or authorization check | Compares the `X-Hermes-Token` header with the configured secret using `hmac.compare_digest` and raises 401 on mismatch. |
| 8 | `require_auth` | src/factory_droid_openai/app.py:1005 | authentication or authorization check | Compares a bearer credential with `resolved_settings.api_key` using `secrets.compare_digest` and raises a 401 `BridgeHTTPError` unless no key is configured. |
| 8 | `get_db` | app/database.py:34 | database session or connection | Opens a `SessionLocal()` session, yields it to the route, and closes it in a `finally` block. |
| 6 | `Page` | bgate_ui/api.py:227 | request parsing or validation | Its `__init__` declares `limit`/`offset` with `Query(ge=..., le=...)` bounds and clamps them, validating and normalising pagination parameters. |
| 6 | `require_session_auth` | app/auth.py:50 | authentication or authorization check | Allows the request only when `request.session["authed"]` is set or auth is disabled, deliberately does not accept the machine token, and otherwise raises 401. |
| 2 | `_check` (in `require_cross_tenant_authority`) | src/api/auth.py:379 | authentication or authorization check | Derives the allowed role set from `is_multi_tenant()` and raises 403 unless the caller is `mssp_admin`, or `admin` in single-tenant mode. |
| 2 | `get_settings` | app/config.py:27 | configuration or settings | An `lru_cache` wrapper returning a pydantic `Settings` built from `HALOTRACE_*` environment variables and `.env`. |
| 1 | `_check` (in `require_user_quota`) | src/api/feature_gates.py:210 | other | Counts existing users through `get_db()` and raises 403 when the licence's `max_users` limit is exceeded, a limit of `None` or 0 meaning unlimited. |

Two category calls are judgement calls and are stated as such:

- `require_license_feature._check` and `require_user_quota._check` gate on a
  commercial licence rather than on caller identity, so they are `other`. They
  are the only two `other` providers besides none. If you would rather treat
  entitlement gates as authorization, move 27 pairs and the totals become 286
  auth / 0 other.
- `HTTPBearer.__call__` parses credentials and does not check them; the check
  is `verify_jwt`. It is placed under authentication because it is the security
  scheme that raises the 401/403, but `request parsing or validation` is
  defensible.

## Totals

All 13 applications (and all 24 T successes — same set):

| Category | Pairs | Share |
|---|---:|---:|
| authentication or authorization check | 259 | 85.8% |
| other | 27 | 8.9% |
| database session or connection | 8 | 2.6% |
| request parsing or validation | 6 | 2.0% |
| configuration or settings | 2 | 0.7% |
| external service client | 0 | 0.0% |
| unknown | 0 | 0.0% |
| **Total** | **302** | **100%** |

Excluding Secure-Sleuths\_\_DHRUVA (207 pairs removed):

| Category | Pairs | Share |
|---|---:|---:|
| authentication or authorization check | 79 | 83.2% |
| database session or connection | 8 | 8.4% |
| request parsing or validation | 6 | 6.3% |
| configuration or settings | 2 | 2.1% |
| other | 0 | 0.0% |
| external service client | 0 | 0.0% |
| unknown | 0 | 0.0% |
| **Total** | **95** | **100%** |

Excluding Secure-Sleuths removes every `other` pair, so the whole `other`
column (27) is one app's licence gates. The auth share barely moves
(85.8% → 83.2%), which means the auth finding is not an artefact of the
dominant app.

## What this says about the misses

Thirteen definitions explain 302 misses. Eight of the thirteen check
authentication or authorization and two more gate on licence entitlement, so
every missed provider is an access decision except `get_db`, `get_settings`
and `Page`. The single recurring shape is a **factory that returns a closure**:
`require_role(...)`, `require_license_feature(...)`,
`require_cross_tenant_authority(...)`, `require_user_quota()`,
`create_app.<locals>.require_internal` and
`create_app.<locals>.require_auth` account for 107 pairs (35.4%). The analyzer
records an empty-name provider for each of these rather than the closure, which
is the same defect as T2. The `HTTPBearer` instances (68) are a separate,
mechanical miss: a class instance passed to `Depends` whose definition is
third-party.
