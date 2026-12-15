# Checks 4: two reconciliations on v2.1 primary

Source: `frozen_run/records_v21_primary.jsonl.gz` (extractor `v2_1_extract.py`, tag `extractor-v2.1-frozen`). No extractor change and no new extractor run. Counts are mechanical; the generator is `frozen_run/checks4_recon.py` and `frozen_run/make_checks4.py`.

## 1. The 2,241 bare edges with no same-name v2.1 edge

The L0 AST rule admits only a bare `Depends(...)` or `Security(...)` written as a parameter default whose first argument is a plain `Name`. Table 1a records the argument form of the 2,241 matches. The other forms listed in the request cannot appear in this set because the rule rejects them before the comparison; they are not v2.1 misses.

| Argument form of the matched default | Count |
|---|---:|
| plain name (`Depends(x)`, `Security(x)`) | 2,241 |
| no argument (`Depends()`) | 0 |
| lambda | 0 |
| call expression | 0 |
| attribute chain | 0 |
| subscript | 0 |
| other | 0 |

Table 1b follows the matched name through imports and assignments to its definition. This is what separates the 2,241 from the recorded edges.

| Resolved definition form | Edges |
|---|---:|
| call expression (factory or instance alias) | 1,770 |
| function definition | 241 |
| external imported name | 114 |
| unresolved name (factory parameter or unknown) | 116 |
| **total** | **2,241** |

Table 1c cross-tabulates the resolved form with what v2.1 recorded for the same handler. "Recorded without a provider name" means the handler has an unnamed provider edge (`""`), which the corpus count table also counts once per handler.

| Resolved form | Recorded under resolved name | Recorded without a name | No provider |
|---|---:|---:|---:|
| call expression (factory or instance alias) | 357 | 1,413 | 0 |
| function definition | 241 | 0 | 0 |
| external imported name | 114 | 0 | 0 |
| unresolved name (factory parameter or unknown) | 0 | 0 | 116 |
| **total** | **712** | **1,413** | **116** |

Reading of the three statuses, mechanised in `checks4_recon.py`:

- **Recorded under resolved name**: v2.1 follows the alias and records the target under its own qualified name. Example: `current_principal` is assigned `make_principal_dependency(...)`; v2.1 records `holon_common.make_principal_dependency`. The L0 name and the record name differ, so the record does not contain the bare name.
- **Recorded without a provider name**: v2.1 records an unnamed provider for the handler, typically because the name is a module-level `require_permission(...)` / `rate_limit(...)` alias or a factory parameter that the extractor cannot resolve.
- **No provider recorded**: the handler has no provider edge at all. These are route functions built inside factories whose dependency names are factory parameters, or endpoints reached through `add_api_route` where v2.1 records no provider.

So of the 2,241: 2,125 are present in v2.1 under another identity or without a name, and 116 are genuinely absent from the record.

### 10 random examples: call expression (factory or instance alias) (1,770 edges)

| Repo | File:line | Default name | Resolved target | v2.1 status |
|---|---|---|---|---|
| 0SansNom__holon | services/connectivity/app/routers/sources.py:432 | `current_principal` | `holon_common.make_principal_dependency` | recorded under the resolved name |
| 1semptify-arch__Semptify | app/modules/admin_console/router.py:472 | `require_admin` | `require_role` | recorded without a provider name |
| BHAR-226__talentIA_backend_exemple | app/api/routes/users.py:170 | `_require_admin_rh` | `require_roles` | recorded without a provider name |
| Kickoman__rain-analysis | backend/app/routers/data.py:70 | `require_admin` | `require_api_key` | recorded without a provider name |
| LogCoreTech__LogCoreOS | app/backend/module_packages/automations/backend/router.py:505 | `_read_limit` | `rate_limit` | recorded without a provider name |
| LogCoreTech__LogCoreOS | app/backend/module_packages/finance/backend/router.py:369 | `_write_limit` | `rate_limit` | recorded without a provider name |
| LogCoreTech__LogCoreOS | app/backend/module_packages/finance/backend/router_transfers.py:149 | `_write_limit` | `rate_limit` | recorded without a provider name |
| Upties__Geoatlas-x-NOS | commercial_portal/backend/app/main.py:342 | `require_admin` | `build_require_admin` | recorded without a provider name |
| caiomelo22__champz | backend/app/routers/v2/player.py:249 | `current_active_user` | `fastapi_users.current_user` | recorded without a provider name |
| nkswalih__skyrict | services/core/src/core/api/v1/routers/payroll_automation.py:294 | `_require_payroll_ai_notify` | `require_permission` | recorded without a provider name |

### 10 random examples: function definition (241 edges)

| Repo | File:line | Default name | Resolved target | v2.1 status |
|---|---|---|---|---|
| BrayanJay__hrms-ai-assistant | app/api/routes/documents.py:63 | `require_admin` | `app.api.dependencies.require_user` | recorded under the resolved name |
| Hitesh709__titan-x | src/titan_x/api/v1/data_validation.py:18 | `get_db` | `src.titan_x.api.dependencies.request_session` | recorded under the resolved name |
| Hitesh709__titan-x | src/titan_x/api/v1/data_validation.py:110 | `get_db` | `src.titan_x.api.dependencies.request_session` | recorded under the resolved name |
| Hitesh709__titan-x | src/titan_x/api/v1/data_validation.py:149 | `get_db` | `src.titan_x.api.dependencies.request_session` | recorded under the resolved name |
| Hitesh709__titan-x | src/titan_x/api/v1/global_market.py:111 | `get_db` | `src.titan_x.api.dependencies.request_session` | recorded under the resolved name |
| Hitesh709__titan-x | src/titan_x/api/v1/market_data_collector.py:226 | `get_db` | `src.titan_x.api.dependencies.request_session` | recorded under the resolved name |
| Hitesh709__titan-x | src/titan_x/api/v1/master_decision.py:39 | `get_db` | `src.titan_x.api.dependencies.request_session` | recorded under the resolved name |
| IntelliAttend__IntelliAttend-SmartBoard | backend/python/main.py:398 | `get_pg_session` | `backend.python.core.database.get_db` | recorded under the resolved name |
| IntelliAttend__IntelliAttend-SmartBoard | backend/python/main.py:1801 | `get_pg_session` | `backend.python.core.database.get_db` | recorded under the resolved name |
| ankit25bcs10610__OmniPotent | app/oncall/api_router.py:1599 | `get_async_session` | `app.database.engine.get_session` | recorded under the resolved name |

### 10 random examples: external imported name (114 edges)

| Repo | File:line | Default name | Resolved target | v2.1 status |
|---|---|---|---|---|
| siddharthpanda99__backend | app/modules/agents/routes/checkpoint_routes.py:94 | `get_db_session` | `common_lib.modules.data_storage.database.connection.get_session` | recorded under the resolved name |
| siddharthpanda99__backend | app/modules/agents/routes/daemon_routes.py:147 | `get_db_session` | `common_lib.modules.data_storage.database.connection.get_session` | recorded under the resolved name |
| siddharthpanda99__backend | app/modules/agents/routes/playbook_routes.py:78 | `get_db_session` | `common_lib.modules.data_storage.database.connection.get_session` | recorded under the resolved name |
| siddharthpanda99__backend | app/modules/agents/routes/playbook_routes.py:128 | `get_db_session` | `common_lib.modules.data_storage.database.connection.get_session` | recorded under the resolved name |
| siddharthpanda99__backend | app/modules/agents/routes/playbook_routes.py:259 | `get_db_session` | `common_lib.modules.data_storage.database.connection.get_session` | recorded under the resolved name |
| siddharthpanda99__backend | app/modules/agents/routes/session_routes.py:78 | `get_db_session` | `common_lib.modules.data_storage.database.connection.get_session` | recorded under the resolved name |
| siddharthpanda99__backend | app/modules/agents/routes/session_routes.py:149 | `get_db_session` | `common_lib.modules.data_storage.database.connection.get_session` | recorded under the resolved name |
| siddharthpanda99__backend | app/modules/agents/routes/session_routes.py:284 | `get_db_session` | `common_lib.modules.data_storage.database.connection.get_session` | recorded under the resolved name |
| siddharthpanda99__backend | app/modules/agents/routes/task_routes.py:209 | `get_db_session` | `common_lib.modules.data_storage.database.connection.get_session` | recorded under the resolved name |
| siddharthpanda99__backend | app/modules/site_builder/routes/project_routes.py:91 | `get_db_session` | `common_lib.modules.data_storage.database.connection.get_session` | recorded under the resolved name |

### 10 random examples: unresolved name (factory parameter or unknown) (116 edges)

| Repo | File:line | Default name | Resolved target | v2.1 status |
|---|---|---|---|---|
| Enksodsoon__PathLab-Viewer | server/wsi_viewer/annotation_routes.py:135 | `admin_dependency` | `admin_dependency` | no provider recorded |
| Enksodsoon__PathLab-Viewer | server/wsi_viewer/annotation_routes.py:227 | `admin_dependency` | `admin_dependency` | no provider recorded |
| Enksodsoon__PathLab-Viewer | server/wsi_viewer/annotation_routes.py:293 | `csrf_dependency` | `csrf_dependency` | no provider recorded |
| Enksodsoon__PathLab-Viewer | server/wsi_viewer/annotation_routes.py:356 | `require_enabled` | `require_enabled` | no provider recorded |
| Enksodsoon__PathLab-Viewer | server/wsi_viewer/annotation_routes.py:447 | `require_enabled` | `require_enabled` | no provider recorded |
| Enksodsoon__PathLab-Viewer | server/wsi_viewer/annotation_routes.py:600 | `database_dependency` | `database_dependency` | no provider recorded |
| Enksodsoon__PathLab-Viewer | server/wsi_viewer/library_routes.py:469 | `database_dependency` | `database_dependency` | no provider recorded |
| Enksodsoon__PathLab-Viewer | server/wsi_viewer/library_routes.py:686 | `database_dependency` | `database_dependency` | no provider recorded |
| Enksodsoon__PathLab-Viewer | server/wsi_viewer/library_routes.py:864 | `csrf_dependency` | `csrf_dependency` | no provider recorded |
| Enksodsoon__PathLab-Viewer | server/wsi_viewer/library_routes.py:1440 | `database_dependency` | `database_dependency` | no provider recorded |

## 2. Direct edges and sub-dependencies under one identity

The earlier numbers and the ladder numbers use different edge identities and different form rules. The earlier counts are per `(handler, provider qualified name)` and use only the extractor attachment set. The ladder is per `(handler, provider final name)` and adds the L0 AST bare form to the attachment set.

### Earlier rules and counts

- Direct (count table, v2.1): edge has one of `default_param`, `inline_annotated`, `alias_annotated`, `route_decorator`, `add_api_route` in its qualified-name attachment set. Count 99,422. The checks3 value on the v2.0 handler list is 99,420.
- Sub-dependency (count table): edge has `transitive` in its qualified-name attachment set, even if another attachment is also present. Count 69,954.

### Ladder rules and counts

- Direct (L3): edge's form set intersects the five direct forms, where the form set is the union of recorded attachments and the L0 bare form when the edge name matches a bare default. Count 108,890; this equals all edges visible at L3, because L0-L3 add only direct forms.
- Added at L5: edge exists only through the transitive form, i.e. its form set is `{transitive}`. Count 62,112. Edges with a transitive form but also another form are already visible at L4 and are not added again.

### Difference decomposition

| Quantity | Count | Components |
|---|---:|---|
| Direct, qualified identity, v2.1 count table | 99,422 | — |
| Direct, same attachments, final-name identity | 99,407 | -15 edges collapsed by final name |
| + edges whose final name also appears in a bare default | 7,242 | bare form unions onto the same edge |
| + bare-only AST edges | 2,241 | L0 edges absent from the record |
| **Direct, ladder L3** | **108,890** | 99,407 + 7,242 + 2,241 |

| Quantity | Count | Components |
|---|---:|---|
| Sub-dependency, qualified identity, count table | 69,954 | — |
| Same transitive-attachment rule, final-name identity | 69,809 | -145 edges collapsed by final name |
| - edges that also carry another form | -7,697 | already visible before L5 |
| **Added at L5 (ladder L5-L4)** | **62,112** | 69,809 - 7,697 |

### Single agreed definition

Used for every number in this table:

1. An edge is one handler and one provider final name. An unnamed provider counts as one edge per handler. Two providers with the same final name on one handler are one edge.
2. An edge's form set is every attachment the record gives it, plus the bare default form when the handler AST matches the name in a bare `Depends`/`Security` default.
3. Direct means the form set intersects {bare default, module-qualified default, inline Annotated, alias Annotated, decorator/add_api_route}.
4. Sub-dependency means the form set contains transitive. "Added at L5" means the form set is exactly {transitive}.
5. A rung shows an edge when any of its forms is enabled; the rung counts in the table are cumulative.

| Quantity under the agreed definition | Count |
|---|---:|
| All edges at L5 | 177,612 |
| Direct edges (L3 and later) | 108,890 |
| Edges with a transitive form | 69,809 |
| Edges added by the transitive form at L5 | 62,112 |
| Edges added by the decorator/add_api_route form at L3 | 4,135 |

The direct total at L3 (108,890) and the earlier direct total (99,420) therefore describe different quantities: 99,420 counts recorded qualified edges with a direct attachment; 108,890 adds 7,242 edges whose bare name coincides with another edge and 2,241 bare-only AST edges, after collapsing 15 edges by final name. The sub-dependency total (62,112 versus 69,954) differs for the same identity reason plus the 7,697 transitive edges that were already visible through another form before L5.
