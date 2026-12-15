# Checks 5: unnamed providers, exposure bounds, absent edges, resolved ladder

Read-only over the v2.1 primary dump and records. No extractor change and no extractor run. Sources: `frozen_run/records_v21_primary.jsonl.gz`, `frozen_run/checks4_data.json`; scripts `frozen_run/checks5_unnamed.py` and `frozen_run/checks5_resolve.py`.

## 1. Edges whose provider v2.1 records only as unnamed

An unnamed provider is a record edge whose qualified name is empty. The primary dump has **9,567** such edges, one per handler. They arise when `provider_from_expr` returns an empty qualified name; the classification scans the source site that produced the edge and labels the first unnamed-producing call.

| Cause | Edges |
|---|---:|
| call expression, e.g. `Depends(require_role("x"))` | 7,442 |
| name assigned from a call at module level | 1,805 |
| lambda | 0 |
| class instance call | 0 |
| factory parameter name | 0 |
| other (no unnamed-producing call found at the attachment site) | 320 |
| **total** | **9,567** |

560 handlers have more than one unnamed-producing default; each such handler still contributes one unnamed edge, assigned to the first cause in parameter or decorator order.

Why three requested causes are zero here:

- **lambda**: `Depends(lambda: ...)` yields no provider at all in v2.1 (`provider_from_expr` returns `None`), so it cannot produce an unnamed edge.
- **class instance**: `Depends(SomeClass())` resolves to the class and is recorded under the class qualified name, not as unnamed.
- **factory parameter**: `Depends(factory_param)` resolves to a named (unresolved) provider whose qualified name is the parameter name, not an empty name. The 116 cases with no provider at all are in section 4.

The 320 "other" edges break down by recorded attachment as: transitive 197, route_decorator 73, include_router 31, router 19. These are unnamed providers reached through a transitive chain or through a non-literal dependency list that the site scan cannot open.

### 10 random examples: call expression (7,442 edges)

| Repo | File:line | Endpoint |
|---|---|---|
| oforiPrince__UG-UTAG-Portal | apps/api/src/utag_api/routers/admin.py:115 | update_carousel_slide |
| Secure-Sleuths__DHRUVA | src/api/routes/incidents.py:713 | add_evidence |
| smritisystems__smritiretail | backend/app/api/v1/legacy_menu_map.py:70 | get_legacy_stats |
| VaxXinE__project_Clara | clara-backend/app/api/routes_dashboard.py:822 | list_marketing_execution_items_endpoint |
| tbcsec__Flagpost | backend/routers/attachments.py:134 | get_attachment_url |
| rigauddev__permit_web_app | permit_system/src/api/permit_routes.py:64 | update_authorization_template |
| udr-w__platebridge-lk | backend/app/routes/rescues.py:42 | delivered |
| smritisystems__smritiretail | backend/app/api/v1/exchange.py:198 | save_partner |
| radicdavor__ASTRA-Clinic-Core | backend/app/api/routes/inventory.py:140 | batches |
| fderuiter__cadence-clinical | apps/designer/presentation/routers/designer_routes.py:4555 | update_epoch_endpoint |

### 10 random examples: variable assigned from a call (1,805 edges)

| Repo | File:line | Endpoint |
|---|---|---|
| nkswalih__skyrict | services/core/src/core/features/ai/router.py:584 | proxy_report_builder_save |
| Upties__Geoatlas-x-NOS | commercial_portal/backend/app/main.py:342 | admin_plans |
| quaresma870__perchtail | backend/app/api/customers.py:67 | update_customer |
| brianbaggs35__blink_downloader | backend/app/api/biometrics.py:166 | list_people_route |
| sumitrevolt__leadgenrationaivoiceagent | app/api/customer_marketing_studio.py:1199 | studio_bio_page |
| nkswalih__skyrict | services/core/src/core/features/finance/router.py:423 | get_profit_and_loss |
| tallcyberguy__eksir | backend/isoc_api/routes/customer_cases.py:514 | patch_case |
| quaresma870__perchtail | backend/app/api/audit.py:65 | list_audit_log |
| nkswalih__skyrict | services/core/src/core/features/crm/router.py:464 | deactivate_customer |
| hwaarkywt-lang__tTwyr-myny-mrkt | market-backend/routes/sales_returns.py:162 | create_pending_return |

### 10 random examples: other (320 edges)

| Repo | File:line | Endpoint |
|---|---|---|
| transformerlab__nebula-tower | routers/nebula_process_router.py:17 | start_nebula_process |
| VeryShuu__portal | backend/app/api/matrix_bot.py:94 | put_matrix_bot_settings |
| VeryShuu__portal | backend/app/api/system_settings/_settings.py:276 | patch_system_settings |
| shlokDS16__CITADEL | backend/app/modules/fake_news/router.py:344 | meta_refit |
| Greg-Asquith__praxis-agents-os | apps/api/routes/artifacts/platform/update_artifact.py:18 | update_artifact |
| shlokDS16__CITADEL | backend/app/modules/expenses/router.py:166 | dashboard_anomalies |
| VeryShuu__portal | backend/app/api/mailing_recipients.py:78 | update_recipient |
| VeryShuu__portal | backend/app/api/analytics.py:355 | top_links |
| VeryShuu__portal | backend/app/api/erp_sync/runs.py:16 | list_runs |
| VeryShuu__portal | backend/app/api/directories.py:118 | update_directory |

## 2. How exposure treats unnamed providers

The exposure rule in `corpus_v21.py` keeps providers with `unresolved` false and counts an async handler when any provider has `is_async is False`. Every unnamed provider in the dump has `is_async = None`; the rule therefore **ignores** them: they are neither sync nor async. The same rule reproduces the reported 17,282 exactly from the records.

| Quantity | Handlers |
|---|---:|
| Async handlers | 78,932 |
| Exposed (reaching a sync provider) | 17,282 |
| Exposed handlers that include an unnamed provider | 2,062 |
| Other async handlers that include an unnamed provider | 4,319 |

## 3. Bounds if every unnamed provider had a fixed asyncness

| Scenario | Exposure count | Share of async handlers |
|---|---:|---:|
| As recorded (unnamed ignored) | 17,282 | 21.8948% |
| Every unnamed provider sync | 21,601 | 27.3666% |
| Every unnamed provider async | 17,282 | 21.8948% |

The all-async bound equals the recorded count because unnamed providers are currently ignored; making them all async changes nothing. The all-sync bound adds the 4,319 other async handlers that carry an unnamed provider.

## 4. The 116 absent edges and the resolved-name ladder

These are the 116 L0 bare edges whose handler has no provider edge at all (checks4 status "no provider recorded"). All occur in `add_api_route` endpoints defined inside factory functions, in two repos (`Enksodsoon__PathLab-Viewer` 108, `eNgine9r__nexolab-platform` 8).

| Reason | Edges |
|---|---:|
| factory parameter | 96 |
| nested function | 12 |
| factory-local variable assigned from a call | 8 |
| **total** | **116** |

The factory-held endpoint is not in the module-level function table that v2.1 uses for `add_api_route`, so no providers are attached to the route; the L0 AST rule still finds the defaults on the nested endpoint. The names are factory parameters (96), a nested helper function (12), or a factory-local variable assigned from a call (8).

Resolving the L0 names through the same import and assignment resolution as v2.1 changes the ladder as follows.

| Measure | Before | After resolution | Change |
|---|---:|---:|---:|
| L0 edges | 70,123 | 69,898 | -225 |
| L0 handlers with >=1 dep | 48,847 | 48,847 | 0 |
| L5 edges | 177,612 | 175,487 | -2,125 |
| L5 handlers with >=1 dep | 71,304 | 71,304 | 0 |

The L5 change is exactly the identity repair: of the 2,241 bare names with no same-name record edge, 712 resolve to a named record edge and 1,413 resolve to the unnamed edge, so those 2,125 merge and disappear from the union. The 116 absent edges remain, so L5 becomes 175,371 record edges + 116 = 175,487. L0 loses 225 edges because different written names inside one handler resolve to the same provider (or to the empty name), collapsing at L0 itself; the handler count is unchanged.
