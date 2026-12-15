# RQ1 / RQ2 data request

Sources: `corpus/reports_v0.5/*.json` (extractor **0.5.0**, schema **0.5**, n=2,179), `corpus/manifest.json` (stars), `analysis/out/corpus_labels_v0.5.csv` (S1–S4 labels), `analysis/out/ai_review_scan.csv`, `review_results/`, `analysis/out/unseen/`.

---

# RQ1

## 1. Hand-wiring counts by kind

Counted from `file_details[].manual_di_sites` and `file_details[].ambient_state_providers`, production files only.

| Kind | Repos (all) | Sites/functions (all) | Repos also using `Depends` | Sites/functions among `Depends` users |
|---|---:|---:|---:|---:|
| `constructor_injection` | 811 | 10,559 | 538 | 7,862 |
| `service_locator` (recorded, not S3) | 441 | 3,826 | 280 | 2,460 |
| `ambient_state_provider` (“wrapper” returning ambient state) | 169 | 489 | 124 | 345 |
| `setter_injection` | 82 | 253 | 56 | 180 |
| `interface_injection` | 22 | 44 | 19 | 38 |
| `callable_class_dependency` (object with `__call__`) | 3 | 4 | 3 | 4 |
| `attribute_injection` | 1 | 1 | 0 | 0 |
| `local_di_alias` | 0 | 0 | 0 | 0 |

There is **no separate `wrapper_function` kind**. The parser’s “wrapper” is `ambient_state_provider`: a function that returns `request.state.X`, `app.state.X`, or `request.app.state.X`, subject to a repo-level liveness gate.

The union of any manual site or ambient provider is **989 repos**. `manual_di_site_total > 0` alone is **956 repos** (43.9%), which is the number used in the popularity table.

## 2. What “manual wiring site” means

`manual_di.py` is deliberately **not** “any call to `Depends`.” It records:

- `callable_class_dependency` — a `Depends(...)`/`Security(...)` whose first argument resolves to a **locally defined class** (with or without `__call__`). A locally defined **function** passed to `Depends` is framework-native and is not flagged.
- `local_di_alias` — a `Depends`/`Security` imported under a different name from a local module.

`manual_di_forms.py` adds the Fowler forms, requiring both halves of a supply relationship:

- `constructor_injection` — a class stores a received collaborator on `self` and later uses/annotates it; a repo call site constructs the class with a constructed object.
- `setter_injection` — `set_*`/`inject_*`/`configure_*`/etc. stores a received collaborator; a call site passes a constructed object.
- `interface_injection` — an `ABC`/`Protocol` abstract injection method, a concrete implementation, and a call supplying a constructed object; always `heuristic`.
- `attribute_injection` — `obj.dep = Collaborator()` on a local in-file class receiver, where `obj.dep` is later invoked; `heuristic`.
- `service_locator` — `registry/container/locator/services` `.get/.resolve/subscript` lookup. **Recorded but excluded from S3** by `verdict.NON_S3_KINDS`.

`ambient_state_provider` is a function whose direct `Return` is `request.state.X`, `app.state.X`, or `request.app.state.X`; the repo-level pass keeps only functions whose names are actually called.

**Single-site repos:** **221** repos are flagged by exactly one site/function across manual + ambient; **190** by exactly one `ManualDiSite` excluding ambient.

Real flagged snippets:

```python
# constructor_injection: kjpatel/duly, assurance/duly_assurance/prove.py:321
universe.observe(pack)
universe.finalize()
enc = PackEncoding(pack, universe)
```

```python
# setter_injection: KineticSystems/harbor, .../run_agent.py:163
python_controller = PythonController(work_dir=work_dir)
action_controller = ActionController(python_controller)
agent.set_controller_and_task(action_controller, instructions)
```

```python
# ambient_state_provider: orbingol/soju-platform, src/soju/backend/services/deps.py
def get_services(request: Request) -> AppServices:
    """Return :class:`AppServices` from ``request.app.state``."""
    return request.app.state.services
```

```python
# callable_class_dependency: PodZonePlatformEngineering/gitopsapi, src/gitopsgui/api/auth.py:75
return Depends(_RoleChecker(*allowed_roles))
```

## 3. Popularity by project size

Quartiles by `coverage.files_total`; n=2,179.

| Quartile | Files | n | `Depends` | `Annotated` | `yield` | `Security` | Hand-wires | Container |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Q1 | 2–26 | 558 | 41.8% | 6.1% | 20.1% | 1.8% | 9.3% | 0.0% |
| Q2 | 27–60 | 542 | 63.5% | 14.8% | 36.0% | 3.1% | 31.9% | 0.2% |
| Q3 | 61–153 | 536 | 73.1% | 22.4% | 45.7% | 5.0% | 50.6% | 0.4% |
| Q4 | 154–4,749 | 543 | 74.0% | 27.6% | 38.1% | 9.2% | 84.7% | 0.7% |

The size gradient is strongest for hand-wiring (9.3% → 84.7%) and `Annotated` (6.1% → 27.6%); `Depends` plateaus after Q2, and `yield` peaks in Q3.

## 4. v0.5 vs human-only gold

“Human-only” primary matrix: **232 rows both humans actually labelled** (no synthetic padding). Rows = gold; columns = v0.5 parser.

| Gold \ parser | S1 | S2 | S3 | S4 |
|---|---:|---:|---:|---:|
| S1 | 42 | 0 | 23 | 0 |
| S2 | 0 | 164 | 0 | 0 |
| S3 | 0 | 0 | 3 | 0 |
| S4 | 0 | 0 | 0 | 0 |

n=232; agreement **209/232 = 90.1%**. Parser S3 precision is 3/26 = 11.5%; S3 recall is 3/3 = 100%. S1 precision 42/42 = 100%; S1 recall 42/65 = 64.6%.

Sensitivity, 280 kit rows (adds scan-filled unclear/blank cells):

| Gold \ parser | S1 | S2 | S3 | S4 |
|---|---:|---:|---:|---:|
| S1 | 47 | 0 | 23 | 0 |
| S2 | 0 | 200 | 0 | 0 |
| S3 | 1 | 0 | 9 | 0 |
| S4 | 0 | 0 | 0 | 0 |

n=280; agreement 256/280 = 91.4%; parser S3 precision 9/32 = 28.1%, recall 9/10 = 90%.

All-327 gold (adds 47 extrapolated rows): agreement 298/327 = 91.13%; S3 precision 14/38 = 36.8%, recall 14/19 = 73.7%.

**Rule changes after gold rows:** no documented change after the 327 gold rows. The v0.5 S3 vocabulary was broadened from v0.4 **before** this evaluation (241 S1→S3); the 327 set was then used to evaluate it. `s3_forms_upgrade.md` explicitly says the new S3 set is not corroborated by the available human labels and needs a dedicated S3 validation. Treat the matrix as a post-hoc check, not a tuning record.

## 5. Container detection

The detector vocabulary is `extractor/verdict.py::EXTERNAL_DI_LIBS`, **30 names**:

`aioinject`, `antidote`, `asgi_container`, `asyncdi`, `cervantes`, `decopatch`, `dependency_injector`, `di`, `dishka`, `fastapi_injector`, `flask_injector`, `fluid`, `inject`, `injector`, `ioccontainer`, `ioclib`, `kani`, `kink`, `lagom`, `morango`, `punq`, `pyioc`, `python_dependency_injector`, `servicemanager`, `solitary`, `svc`, `svcs`, `thiriy`, `wired`, `wireup`.

In v0.5, only two libraries actually produce S4:

| Library | S4 repos |
|---|---:|
| `dependency_injector` | 5 |
| `dishka` | 2 |
| all other 28 names | 0 |

**Why 7 vs 10:** `strategy_distribution_v04_app-only.csv` has 10 S4 because it also counts `injector` and `servicemanager`. v0.5 has `AMBIGUOUS_LIBS = {injector, servicemanager}` and requires a strict token (`multiprovider`, `singleton`, `__deco:inject`, `__deco:singleton`, `get_injector`, `ConstructorBinder`, `MethodCaller`, `AutoBind`). The three extra v0.4 rows fail that gate:

| Repo | v0.4 lib | v0.5 label |
|---|---|---|
| `Syrinoxsis/IronDeploy` | servicemanager | S2 |
| `morpheuslord/PICOTTY` | injector | S3 |
| `pkanderi-abio/tradewiser-bot` | servicemanager | S2 |

## 6. Exclusive combinations

Bit order: `D`epends, `A`nnotated, `y`ield, `S`ecurity, `H`and-wiring, `C`ontainer. All 24 non-zero combinations:

| D A Y S H C | Repos | Reading |
|---|---:|---|
| 000000 | 480 | none |
| 101000 | 349 | Depends + yield |
| 000010 | 324 | hand-wiring only |
| 100010 | 218 | Depends + hand-wiring |
| 100000 | 202 | Depends only |
| 101010 | 154 | Depends + yield + hand-wiring |
| 111010 | 106 | Depends + Annotated + yield + hand-wiring |
| 111000 | 98 | Depends + Annotated + yield |
| 110010 | 84 | Depends + Annotated + hand-wiring |
| 110000 | 54 | Depends + Annotated |
| 101110 | 19 | Depends + yield + Security + hand-wiring |
| 100110 | 18 | Depends + Security + hand-wiring |
| 100100 | 15 | Depends + Security |
| 111110 | 15 | Depends + Annotated + yield + Security + hand-wiring |
| 110110 | 10 | Depends + Annotated + Security + hand-wiring |
| 110100 | 8 | Depends + Annotated + Security |
| 101100 | 8 | Depends + yield + Security |
| 111100 | 7 | Depends + Annotated + yield + Security |
| 000110 | 3 | Security + hand-wiring |
| 101011 | 3 | Depends + yield + hand-wiring + container |
| 000001 | 1 | container only |
| 110111 | 1 | Depends + Annotated + Security + hand-wiring + container |
| 110001 | 1 | Depends + Annotated + container |
| 100011 | 1 | Depends + yield + container |

## 7. Hand-reading samples

Seed **20261209**, uniform without replacement. Files:

- `analysis/out/rq1_data_request/sample_no_mechanism.csv` — **50 of 518 S1 repos**.
- `analysis/out/rq1_data_request/sample_handwire_flagged.csv` — **50 of 989 flagged repos**, with up to 8 repo-relative `file:line:kind` locations.
- `analysis/out/rq1_data_request/sample_handwire_not_flagged.csv` — **50 of 1,190 unflagged repos**.
- `analysis/out/rq1_data_request/README.md` — seed and sampling rule.

---

# RQ2

## 8. `verify_jwt` in Secure-Sleuths

Definition: `src/api/auth.py:211`

```python
async def verify_jwt(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    ...
    if not _auth_enabled:
        return {"sub": "anonymous", "role": "read_only"}
    return decode_token(credentials.credentials)
```

It is a named provider, not an unnamed one: `src.api.auth.verify_jwt`, line **211**.

The v2.1 extractor records it on **47 routes**:

- **45** as `default_param`
- **2** as `transitive`
- file `src/api/auth.py`, line 211
- no unresolved record for this provider on those routes

Full route list: `analysis/out/runnability/verify_jwt_routes.csv`.

## 9. Why 11 T apps have zero pairs

All **11** original runtime records have `success = true`, `imported = true`, a valid app entry, and 3–24 HTTP routes. **None is an import failure.** All 11 also contain `Depends`/`Security` in source. The zero is in the runtime provider walk: the probe selected an app object/router that exposed no dependency graph.

| App | Imported | Routes | Pairs | Source files with `Depends`/`Security` |
|---|---:|---:|---:|---:|
| edp5/kompagnon-algo | yes | 4 | 0 | 1 |
| ejupi-djenis30/careeros-local | yes | 9 | 0 | 15 |
| AmitabhainArunachala/dharma_swarm | yes | 5 | 0 | 1 |
| Tanishpd/linkedin-insights-microservice | yes | 5 | 0 | 1 |
| amanjha7783/ai-crime-analytics-platform | yes | 4 | 0 | 1 |
| notarobot63/excerpta | yes | 3 | 0 | 17 |
| Mmodarre/Lakehouse_Plumber | yes | 5 | 0 | 19 |
| SquidSec/SquidC5 | yes | 11 | 0 | 2 |
| breim/TAlib-altcoins-api | yes | 5 | 0 | 1 |
| mypaios/mypaios | yes | 24 | 0 | 16 |
| theSamPadilla/montaj | yes | 5 | 0 | 3 |

The attempted app-root recapture returned 0 pairs for the 10 it could probe and failed to probe `mypaios`. So the limitation is **runtime app selection**, not “imported with no dependencies.”

## 10. watchTower’s 60 unmatched pairs

Runtime: 129 non-built-in routes; analyzer: 72. **59 runtime routes are unmatched, carrying 60 provider pairs.** Every one starts with `/api/v1`:

```
/api/v1/health
/api/v1/companies
/api/v1/financials/{identifier}
/api/v1/favorites
...
```

Source has two registrations:

```python
app.include_router(companies.router)
...
v1 = APIRouter(prefix="/api/v1")
v1.include_router(companies.router)
...
app.include_router(v1)
```

The analyzer emitted the unversioned routes but did **not** expand the nested `APIRouter(prefix="/api/v1")` + `app.include_router(v1)` pair. The 60 pairs are duplicate `/api/v1` aliases of already-matched routes (`get_db`, plus `get_qa_db` on `/api/v1/openclaw/qa`). Full list: `analysis/out/runnability/watchtower_unmatched_routes.csv`.

## 11. Who produced “median depth 2, maximum 7”?

The per-repo `max_depth` is computed by **`extractor/resolver.py`** (`CrossFileResolver._compute_max_depth`), part of the extractor’s dependency-graph resolver. The corpus median/max is then summarized by **`analysis/aggregate.py`** from `dependency_graph.max_depth` in the reports.

So: **extractor graph resolver, summarized by `analysis/aggregate.py`** — not the AST parser alone.

---

# Both

## 12. Parser versions

- Every RQ1 prevalence number above comes from **`corpus/reports_v0.5`**, extractor **0.5.0**, schema **0.5**.
- The parser-vs-gold κ **uses v0.5**: `peer_review_327.json` has 4-category κ **0.8064** and binary κ **0.7413**; `s1s4_interrater_matrix.json` names `corpus/reports_v0.5` as `parser_source`.
- The human IRR κ **0.9475** is human–human (Zain vs Yahya), not a parser κ.
- The S1–S4 labels are from `corpus_labels_v0.5.csv`; the 7-container count is the v0.5 S4 label, not the 10-row v0.4 app-only CSV.
