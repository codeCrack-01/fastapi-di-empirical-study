# Analyzer v2.1 against the runtime answer key

Frozen `v2_1_extract.py` (tag `extractor-v2.1-frozen`) run once on each successful app. Strict provider-pair key: definition file, definition line, provider final name; external providers keyed by final name. HEAD dropped; FastAPI built-in docs routes and non-HTTP routes excluded. Wilson 95% intervals.

Post hoc choices after the first comparison: runtime instance names recorded as `<Class object at 0x...>` normalised to the class name; analyzer-only routes treated as out of scope for precision (v2.1 extracts every app in a repository, the runtime key is one app); miss/extra causes are post hoc labels.

## Batch T: strict key

| Cell | Routes matched | Routes missed | TP | FN (all) | FP (matched) | Recall matched (95% CI) | Recall all runtime (95% CI) | Precision (95% CI) | Unresolved routes |
|---|---:|---:|---:|---:|---:|---|---|---|---:|
| 0 stars | 171 | 67 | 79 | 121 | 61 | 56.43% (48.15-64.36) | 39.50% (32.98-46.41) | 56.43% (48.15-64.36) | 4 |
| 1-9 stars | 169 | 1 | 119 | 219 | 78 | 35.21% (30.31-40.44) | 35.21% (30.31-40.44) | 60.41% (53.44-66.97) | 4 |
| 10+ stars | 96 | 4 | 5 | 22 | 8 | 18.52% (8.18-36.70) | 18.52% (8.18-36.70) | 38.46% (17.71-64.48) | 3 |
| **total** | 436 | 72 | 203 | 362 | 147 | 40.20% (36.01-44.53) | 35.93% (32.08-39.97) | 58.00% (52.77-63.06) | 11 |

## Batch T: loose final-name sensitivity (post hoc)

| Cell | TP | FN (matched) | FP (matched) | Recall matched | Recall all runtime (95% CI) | Precision (95% CI) |
|---|---:|---:|---:|---|---|---|
| 0 stars | 140 | 0 | 0 | 100.00% | 70.00% (63.32-75.93) | 100.00% (97.33-100.00) |
| 1-9 stars | 131 | 195 | 66 | 40.18% | 40.18% (35.01-45.59) | 66.50% (59.65-72.72) |
| 10+ stars | 13 | 14 | 0 | 48.15% | 48.15% (30.74-66.01) | 100.00% (77.19-100.00) |
| **total** | 284 | 209 | 66 | 57.61% | 51.36% (47.20-55.50) | 81.14% (76.71-84.89) |

## Batch D2: strict key

| Cell | Routes matched | Routes missed | TP | FN (all) | FP (matched) | Recall matched (95% CI) | Recall all runtime (95% CI) | Precision (95% CI) | Unresolved routes |
|---|---:|---:|---:|---:|---:|---|---|---|---:|
| g1 | 4 | 0 | 2 | 0 | 0 | 100.00% (34.24-100.00) | 100.00% (34.24-100.00) | 100.00% (34.24-100.00) | 0 |
| g2 | 5 | 2 | 2 | 0 | 0 | 100.00% (34.24-100.00) | 100.00% (34.24-100.00) | 100.00% (34.24-100.00) | 1 |
| g3 | 3 | 2 | 0 | 0 | 0 | n/a | n/a | n/a | 2 |
| g4 | 48 | 0 | 74 | 0 | 0 | 100.00% (95.06-100.00) | 100.00% (95.06-100.00) | 100.00% (95.06-100.00) | 3 |
| **total** | 60 | 4 | 78 | 0 | 0 | 100.00% (95.31-100.00) | 100.00% (95.31-100.00) | 100.00% (95.31-100.00) | 6 |

## Batch D2: loose final-name sensitivity (post hoc)

| Cell | TP | FN (matched) | FP (matched) | Recall matched | Recall all runtime (95% CI) | Precision (95% CI) |
|---|---:|---:|---:|---|---|---|
| g1 | 2 | 0 | 0 | 100.00% | 100.00% (34.24-100.00) | 100.00% (34.24-100.00) |
| g2 | 2 | 0 | 0 | 100.00% | 100.00% (34.24-100.00) | 100.00% (34.24-100.00) |
| g3 | 0 | 0 | 0 | n/a | n/a | n/a |
| g4 | 74 | 0 | 0 | 100.00% | 100.00% (95.06-100.00) | 100.00% (95.06-100.00) |
| **total** | 78 | 0 | 0 | 100.00% | 100.00% (95.31-100.00) | 100.00% (95.31-100.00) |

## Out-of-scope analyzer routes and failed comparisons

| Batch | Routes in analyzer only | Their provider pairs | Apps with 0 runtime HTTP routes | Apps with 0 matched routes |
|---|---:|---:|---:|---:|
| T | 1514 | 827 | 1 | 3 |
| D2 | 305 | 467 | 2 | 3 |

Failed comparisons:

| Batch | Cell | App | Runtime HTTP routes | Routes matched | Reason |
|---|---|---|---:|---:|---|
| T | T_B0 | edp5__kompagnon-algo | 2 | 0 | no route key matched |
| T | T_B1_9 | amanjha7783__ai-crime-analytics-platform | 0 | 0 | runtime app has no application routes (only built-in docs routes) |
| T | T_B10 | breim__TAlib-altcoins-api | 1 | 0 | no route key matched |
| D2 | D2_g1 | CuevazaArt__Pecunator-AccuMonetas | 0 | 0 | runtime app has no application routes (only built-in docs routes) |
| D2 | D2_g2 | microsoft__fsi-agentic-wealth-transfer | 2 | 0 | no route key matched |
| D2 | D2_g3 | matt-taylor-tech__subreddit-sounds | 0 | 0 | runtime app has no application routes (only built-in docs routes) |

## Analyzer unresolved cases

| Batch | Unresolved routes | Unresolved providers | Reasons |
|---|---:|---:|---|
| T | 11 | 233 | dynamic_route_construction 7, getattr_or_computed_attribute 4 |
| D2 | 6 | 0 | dynamic_route_construction 6 |

## Apps

| Batch | App | Runtime HTTP routes | Analyzer routes | Matched | Missed routes | TP | FN matched | FP matched | Unresolved |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| T | ejupi-djenis30__careeros-local | 6 | 95 | 1 | 5 | 0 | 0 | 0 | 4 |
| T | rmayen__halotrace | 9 | 9 | 9 | 0 | 2 | 10 | 10 | 0 |
| T | toineenzo__tprint | 58 | 58 | 58 | 0 | 5 | 51 | 51 | 0 |
| T | Garrettc123__APEX-AI-ENGINE | 19 | 18 | 18 | 1 | 3 | 0 | 0 | 0 |
| T | oodaooda__watchTower | 130 | 73 | 71 | 59 | 60 | 0 | 0 | 0 |
| T | edp5__kompagnon-algo | 2 | 3 | 0 | 2 | 0 | 0 | 0 | 0 |
| T | moy-boy__agenticdb-registry | 8 | 10 | 8 | 0 | 7 | 0 | 0 | 0 |
| T | gowrishacv__azure-ai-agent-poc | 6 | 6 | 6 | 0 | 2 | 0 | 0 | 0 |
| T | ChrysFu__hermes-feishu-a2a | 17 | 19 | 17 | 0 | 0 | 12 | 12 | 0 |
| T | AmitabhainArunachala__dharma_swarm | 1 | 171 | 1 | 0 | 0 | 0 | 0 | 4 |
| T | notarobot63__excerpta | 2 | 75 | 2 | 0 | 0 | 0 | 0 | 0 |
| T | Tanush-Jain__kelan | 34 | 46 | 33 | 1 | 20 | 0 | 0 | 0 |
| T | tbdavid2019__telegram-bot-summary | 2 | 4 | 2 | 0 | 2 | 0 | 0 | 0 |
| T | Tanishpd__linkedin-insights-microservice | 1 | 8 | 1 | 0 | 0 | 0 | 0 | 0 |
| T | Secure-Sleuths__DHRUVA | 113 | 114 | 113 | 0 | 97 | 207 | 66 | 0 |
| T | amanjha7783__ai-crime-analytics-platform | 0 | 15 | 0 | 0 | 0 | 0 | 0 | 0 |
| T | SquidSec__SquidC5 | 7 | 149 | 7 | 0 | 0 | 0 | 0 | 0 |
| T | breim__TAlib-altcoins-api | 1 | 4 | 0 | 1 | 0 | 0 | 0 | 0 |
| T | mypaios__mypaios | 19 | 552 | 19 | 0 | 0 | 0 | 0 | 0 |
| T | Mmodarre__Lakehouse_Plumber | 4 | 63 | 1 | 3 | 0 | 0 | 0 | 0 |
| T | mrwogu__factory-droid-openai | 11 | 14 | 11 | 0 | 0 | 16 | 8 | 3 |
| T | Thepizzapie__BuildersGate | 49 | 347 | 49 | 0 | 0 | 6 | 0 | 0 |
| T | Ciiceronee__Ciiceronee | 8 | 32 | 8 | 0 | 5 | 0 | 0 | 0 |
| T | theSamPadilla__montaj | 1 | 65 | 1 | 0 | 0 | 0 | 0 | 0 |
| D2 | sulbaranjc__clientes_api | 1 | 10 | 1 | 0 | 0 | 0 | 0 | 0 |
| D2 | heasarc__fviewer | 3 | 6 | 3 | 0 | 2 | 0 | 0 | 0 |
| D2 | CuevazaArt__Pecunator-AccuMonetas | 0 | 78 | 0 | 0 | 0 | 0 | 0 | 0 |
| D2 | hamzaj4444__DevOps_Chess_App_1 | 4 | 10 | 4 | 0 | 2 | 0 | 0 | 0 |
| D2 | sth007__bmw-i5-agent | 1 | 38 | 1 | 0 | 0 | 0 | 0 | 0 |
| D2 | microsoft__fsi-agentic-wealth-transfer | 2 | 26 | 0 | 2 | 0 | 0 | 0 | 1 |
| D2 | monkeydjl__web3-airdrop-alpha-agent | 3 | 37 | 1 | 2 | 0 | 0 | 0 | 2 |
| D2 | fyfsxkh__TokBrain | 2 | 52 | 2 | 0 | 0 | 0 | 0 | 0 |
| D2 | matt-taylor-tech__subreddit-sounds | 0 | 26 | 0 | 0 | 0 | 0 | 0 | 0 |
| D2 | manuelbomi__Consulting-AI-Studio | 7 | 7 | 7 | 0 | 7 | 0 | 0 | 0 |
| D2 | kristovatlas__somnus | 1 | 35 | 1 | 0 | 0 | 0 | 0 | 3 |
| D2 | Vimal-Seshadri-Raguraman__simple-multi-agent-chat | 40 | 40 | 40 | 0 | 67 | 0 | 0 | 0 |

## Missed pairs: T (362; causes {'location_mismatch': 81, 'unmatched_route': 60, 'provider_absent': 221})

| App | Route | Pair | Analyzer reason | Post hoc cause |
|---|---|---|---|---|
| rmayen__halotrace | /api/ingest/text [POST] | get_db @ app/database.py:34 | none | location_mismatch |
| rmayen__halotrace | /api/ingest/text [POST] | get_settings @ ext | none | location_mismatch |
| rmayen__halotrace | /api/ingest/upload [POST] | get_db @ app/database.py:34 | none | location_mismatch |
| rmayen__halotrace | /api/ingest/upload [POST] | get_settings @ ext | none | location_mismatch |
| rmayen__halotrace | /api/alerts [GET] | get_db @ app/database.py:34 | none | location_mismatch |
| rmayen__halotrace | /api/alerts/{alert_id} [GET] | get_db @ app/database.py:34 | none | location_mismatch |
| rmayen__halotrace | /api/incidents [GET] | get_db @ app/database.py:34 | none | location_mismatch |
| rmayen__halotrace | /api/incidents/{incident_id} [GET] | get_db @ app/database.py:34 | none | location_mismatch |
| rmayen__halotrace | /api/incidents/{incident_id}/status [PATCH] | get_db @ app/database.py:34 | none | location_mismatch |
| rmayen__halotrace | /api/incidents/{incident_id}/notes [POST] | get_db @ app/database.py:34 | none | location_mismatch |
| toineenzo__tprint | /print/text [POST] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /print/code [POST] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /print/richtext [POST] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /print/image [POST] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /print/pdf [POST] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /print/random [POST] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /print/surprise/peek [GET] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /print/checklist [POST] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /print/ics-events [POST] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /print/ics [POST] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /print/code-image [POST] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /print/composition [POST] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /print/pdf-page [POST] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /print/preview [POST] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /snippets [GET] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /snippets/files/{filename} [GET] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /snippets [POST] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /snippets/{snippet_id}/pdf [GET] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /snippets/{snippet_id} [GET] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /snippets/{snippet_id} [PUT] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /snippets/{snippet_id} [DELETE] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /snippets/{snippet_id}/print [POST] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /api/settings [GET] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /api/settings/help [GET] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /api/settings/about [GET] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /api/settings/logo [GET] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /api/settings/footer-logo [GET] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /api/settings/preview [GET] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /api/settings [POST] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /api/settings/connection [POST] | require_session_auth @ app/auth.py:50 | none | location_mismatch |
| toineenzo__tprint | /api/settings/printer-test [POST] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /api/settings/auth [POST] | require_session_auth @ app/auth.py:50 | none | location_mismatch |
| toineenzo__tprint | /api/settings/setup-done [POST] | require_session_auth @ app/auth.py:50 | none | location_mismatch |
| toineenzo__tprint | /api/settings/reset [POST] | require_session_auth @ app/auth.py:50 | none | location_mismatch |
| toineenzo__tprint | /history [GET] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /history [DELETE] | require_session_auth @ app/auth.py:50 | none | location_mismatch |
| toineenzo__tprint | /history/{entry_id}/snippet [POST] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /history/{entry_id}/image [GET] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /queue [GET] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /queue/run [POST] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /queue/{job_id}/run [POST] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /queue/{job_id}/preview [GET] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /queue/finished [DELETE] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /queue/{job_id} [DELETE] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /queue/current [GET] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /queue/cancel-current [POST] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /api/content [GET] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /api/content [POST] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /api/content/{item_id} [PUT] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| toineenzo__tprint | /api/content/restore-defaults [POST] | require_session_auth @ app/auth.py:50 | none | location_mismatch |
| toineenzo__tprint | /api/content/{item_id} [DELETE] | require_api_auth @ app/auth.py:33 | none | location_mismatch |
| oodaooda__watchTower | /api/v1/health [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/companies [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/companies/{identifier} [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/companies/{identifier}/profile [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/screen [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/financials/quarterly/{identifier} [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/financials/{identifier} [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/financials/{identifier}/refresh_if_stale [POST] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/metrics/{company_id} [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/definitions [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/definitions/{key} [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/valuation/dcf [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/valuation/summary [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/industries [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/prices/{identifier}/history [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/prices/{identifier}/news [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/pharma/companies [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/pharma/{identifier} [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/pharma/{identifier}/refresh [POST] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/pharma/chat [POST] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/universe/sec/preview [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/universe/sec/apply [POST] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/universe/sec/backfill [POST] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/favorites [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/favorites [POST] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/favorites/{ticker} [DELETE] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/portfolio [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/portfolio/snapshots [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/portfolio/snapshots/run [POST] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/portfolio/prices/backfill [POST] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/portfolio [POST] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/portfolio/{position_id} [PUT] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/portfolio/{position_id} [DELETE] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/portfolio/import [POST] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/modeling/{company_id} [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/modeling/{company_id}/assumptions [PUT] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/modeling/{company_id}/kpis [PUT] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/modeling/{company_id}/run [POST] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/modeling/{company_id}/chat [POST] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/qa [POST] | get_qa_db @ app/core/db.py:46 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/openclaw/qa [POST] | get_qa_db @ app/core/db.py:46 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/openclaw/qa [POST] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/settings/openclaw [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/settings/openclaw [POST] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/settings/openclaw/keys [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/settings/openclaw/keys [POST] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/settings/openclaw/keys/{key_id}/revoke [POST] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/usage/prices [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/usage/prices [PUT] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/usage/summary [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/transcripts/sync [POST] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/companies/{company_id}/transcripts [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/transcripts/{transcript_id} [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/signals/catalog [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/signals/latest [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/signals/history [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/signals/ingest/{module_id}/run [POST] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/signals/assistant/context [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/signals/assistant/brief [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| oodaooda__watchTower | /api/v1/signals/stream [GET] | get_db @ app/core/db.py:37 | unmatched_route | unmatched_route |
| ChrysFu__hermes-feishu-a2a | /agents [GET] | require_internal @ src/hermes_a2a/api.py:56 | none | location_mismatch |
| ChrysFu__hermes-feishu-a2a | /agents [POST] | require_internal @ src/hermes_a2a/api.py:56 | none | location_mismatch |
| ChrysFu__hermes-feishu-a2a | /agents/resolve [POST] | require_internal @ src/hermes_a2a/api.py:56 | none | location_mismatch |
| ChrysFu__hermes-feishu-a2a | /agents/{agent_id} [GET] | require_internal @ src/hermes_a2a/api.py:56 | none | location_mismatch |
| ChrysFu__hermes-feishu-a2a | /agents/{agent_id} [PUT] | require_internal @ src/hermes_a2a/api.py:56 | none | location_mismatch |
| ChrysFu__hermes-feishu-a2a | /agents/{agent_id} [DELETE] | require_internal @ src/hermes_a2a/api.py:56 | none | location_mismatch |
| ChrysFu__hermes-feishu-a2a | /agents/{agent_id}/events [GET] | require_internal @ src/hermes_a2a/api.py:56 | none | location_mismatch |
| ChrysFu__hermes-feishu-a2a | /agents/{agent_id}/heartbeat [POST] | require_internal @ src/hermes_a2a/api.py:56 | none | location_mismatch |
| ChrysFu__hermes-feishu-a2a | /workflows [POST] | require_internal @ src/hermes_a2a/api.py:56 | none | location_mismatch |
| ChrysFu__hermes-feishu-a2a | /workflows/{workflow_id}/run [POST] | require_internal @ src/hermes_a2a/api.py:56 | none | location_mismatch |
| ChrysFu__hermes-feishu-a2a | /runs/{run_id} [GET] | require_internal @ src/hermes_a2a/api.py:56 | none | location_mismatch |
| ChrysFu__hermes-feishu-a2a | /events/agent-result [POST] | require_internal @ src/hermes_a2a/api.py:56 | none | location_mismatch |
| Secure-Sleuths__DHRUVA | /api/triage/review [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/triage/review [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/triage/review [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/triage/decisions/{decision_id}/claim [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/triage/decisions/{decision_id}/claim [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/triage/decisions/{decision_id}/claim [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/triage/decisions/{decision_id}/unclaim [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/triage/decisions/{decision_id}/unclaim [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/triage/decisions/{decision_id}/unclaim [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/sla-at-risk [GET] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/assign [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/assign [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/assign [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/status [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/status [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/status [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/propagate-verdict [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/propagate-verdict [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/propagate-verdict [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/note [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/note [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/note [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/plain-summary [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/plain-summary [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/plain-summary [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/help-request [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/help-request [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/help-request [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/batch-plain-summary [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/batch-plain-summary [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/batch-plain-summary [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/merge [POST] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/merge [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/merge [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/merge [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/escalate [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/escalate [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/escalate [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/evidence [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/evidence [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/evidence [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/sla [GET] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/review [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/review [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/review [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/flag-interesting [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/flag-interesting [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/flag-interesting [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/users [GET] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/users [GET] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/users [GET] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/users [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/users [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/users [POST] | _check @ src/api/feature_gates.py:210 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/users [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/users/{user_id} [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/users/{user_id} [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/users/{user_id} [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/audit-log [GET] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/audit-log [GET] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/audit-log [GET] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/config [GET] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/config [GET] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/config [GET] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/anon-mappings [GET] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/anon-mappings [GET] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/anon-mappings [GET] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/anon-mappings/lookup [GET] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/anon-mappings/lookup [GET] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/anon-mappings/lookup [GET] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/tenants [GET] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/tenants [GET] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/tenants [GET] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/tenants/{tenant_id} [GET] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/tenants/{tenant_id} [GET] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/tenants/{tenant_id} [GET] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/tenants [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/tenants [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/tenants [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/tenants/{tenant_id} [PUT] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/tenants/{tenant_id} [PUT] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/tenants/{tenant_id} [PUT] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/tenants/{tenant_id}/agents [GET] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/tenants/{tenant_id}/agents [GET] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/tenants/{tenant_id}/agents [GET] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/tenants/{tenant_id}/agents [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/tenants/{tenant_id}/agents [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/tenants/{tenant_id}/agents [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/tenants/{tenant_id}/agents/{agent_id} [DELETE] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/tenants/{tenant_id}/agents/{agent_id} [DELETE] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/tenants/{tenant_id}/agents/{agent_id} [DELETE] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/governance/data-access [GET] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/governance/data-access [GET] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/governance/data-access [GET] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/assets [GET] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/assets [GET] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/assets [GET] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/assets/discover [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/assets/discover [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/assets/discover [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/assets [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/assets [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/assets [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/assets/{asset_id} [PUT] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/assets/{asset_id} [PUT] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/assets/{asset_id} [PUT] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/assets/{asset_id} [DELETE] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/assets/{asset_id} [DELETE] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/assets/{asset_id} [DELETE] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/decision-cache [GET] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/decision-cache [GET] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/decision-cache [GET] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/decision-cache/{cache_id} [PATCH] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/decision-cache/{cache_id} [PATCH] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/decision-cache/{cache_id} [PATCH] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/decision-cache/{cache_id} [DELETE] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/decision-cache/{cache_id} [DELETE] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/decision-cache/{cache_id} [DELETE] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/decision-cache/purge [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/decision-cache/purge [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/decision-cache/purge [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/identities [GET] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/identities [GET] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/identities [GET] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/identities [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/identities [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/identities [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/identities/{identity_id} [PUT] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/identities/{identity_id} [PUT] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/identities/{identity_id} [PUT] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/identities/{identity_id} [DELETE] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/identities/{identity_id} [DELETE] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/identities/{identity_id} [DELETE] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/local-iocs [GET] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/local-iocs [GET] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/local-iocs [GET] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/local-iocs [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/local-iocs [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/local-iocs [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/local-iocs/{ioc_id} [DELETE] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/local-iocs/{ioc_id} [DELETE] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/local-iocs/{ioc_id} [DELETE] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/reload-enrichers [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/reload-enrichers [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/settings/reload-enrichers [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/diagnostics/triage-failures [GET] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/diagnostics/triage-failures [GET] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/diagnostics/triage-failures [GET] | _check @ src/api/auth.py:379 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/diagnostics/triage-failures/clear [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/diagnostics/triage-failures/clear [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/admin/diagnostics/triage-failures/clear [POST] | _check @ src/api/auth.py:379 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/agents/{agent_id}/syscheck [GET] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/agents/{agent_id}/syscheck [GET] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/agents/{agent_id}/syscheck [GET] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/agents/{agent_id}/syscheck [GET] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/agents/{agent_id}/rootcheck [GET] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/agents/{agent_id}/rootcheck [GET] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/agents/{agent_id}/rootcheck [GET] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/agents/{agent_id}/rootcheck [GET] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/agents/{agent_id}/registry [GET] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/agents/{agent_id}/registry [GET] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/agents/{agent_id}/registry [GET] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/agents/{agent_id}/registry [GET] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/groups [GET] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/groups [GET] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/groups [GET] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/groups [GET] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/mitre/coverage [GET] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/mitre/gaps [GET] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/mitre/summary [GET] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/mitre/incident/{incident_id} [GET] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/mitre/technique/{technique_id} [GET] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/kb/search [GET] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/kb/documents [GET] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/kb/stats [GET] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/kb/documents/{doc_id} [GET] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/kb/documents [POST] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/kb/documents [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/kb/documents [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/kb/documents [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/kb/documents/{doc_id} [PUT] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/kb/documents/{doc_id} [PUT] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/kb/documents/{doc_id} [PUT] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/kb/documents/{doc_id} [PUT] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/kb/documents/{doc_id} [DELETE] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/kb/documents/{doc_id} [DELETE] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/kb/documents/{doc_id} [DELETE] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/kb/documents/{doc_id} [DELETE] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/health/pipeline [GET] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/health/pipeline [GET] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/health/pipeline [GET] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/health/pipeline [GET] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/health/llm [GET] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/health/llm [GET] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/health/llm [GET] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/health/log-sources [GET] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/health/log-sources [GET] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/health/log-sources [GET] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/health/log-sources [GET] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/threat-intel/stats [GET] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/threat-intel/feeds [GET] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/threat-intel/collect [POST] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/threat-intel/collect [POST] | HTTPBearer @ ext | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/threat-intel/collect [POST] | _check @ src/api/auth.py:286 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/threat-intel/collect [POST] | verify_jwt @ src/api/auth.py:211 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/threat-intel/ioc/{ioc_value:path} [GET] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| Secure-Sleuths__DHRUVA | /api/threat-intel/cve [GET] | _check @ src/api/feature_gates.py:45 | none | provider_absent |
| mrwogu__factory-droid-openai | /v1/models [GET] | HTTPBearer @ ext | none | provider_absent |
| mrwogu__factory-droid-openai | /v1/models [GET] | require_auth @ src/factory_droid_openai/app.py:1005 | none | location_mismatch |
| mrwogu__factory-droid-openai | /v1/models/{model_id} [GET] | HTTPBearer @ ext | none | provider_absent |
| mrwogu__factory-droid-openai | /v1/models/{model_id} [GET] | require_auth @ src/factory_droid_openai/app.py:1005 | none | location_mismatch |
| mrwogu__factory-droid-openai | /v1/factory/sessions/{session_id}/context [GET] | HTTPBearer @ ext | none | provider_absent |
| mrwogu__factory-droid-openai | /v1/factory/sessions/{session_id}/context [GET] | require_auth @ src/factory_droid_openai/app.py:1005 | none | location_mismatch |
| mrwogu__factory-droid-openai | /v1/factory/sessions/{session_id}/compact [POST] | HTTPBearer @ ext | none | provider_absent |
| mrwogu__factory-droid-openai | /v1/factory/sessions/{session_id}/compact [POST] | require_auth @ src/factory_droid_openai/app.py:1005 | none | location_mismatch |
| mrwogu__factory-droid-openai | /v1/factory/sessions/{session_id}/fork [POST] | HTTPBearer @ ext | none | provider_absent |
| mrwogu__factory-droid-openai | /v1/factory/sessions/{session_id}/fork [POST] | require_auth @ src/factory_droid_openai/app.py:1005 | none | location_mismatch |
| mrwogu__factory-droid-openai | /v1/factory/sessions/{session_id} [PATCH] | HTTPBearer @ ext | none | provider_absent |
| mrwogu__factory-droid-openai | /v1/factory/sessions/{session_id} [PATCH] | require_auth @ src/factory_droid_openai/app.py:1005 | none | location_mismatch |
| mrwogu__factory-droid-openai | /v1/factory/sessions/{session_id} [DELETE] | HTTPBearer @ ext | none | provider_absent |
| mrwogu__factory-droid-openai | /v1/factory/sessions/{session_id} [DELETE] | require_auth @ src/factory_droid_openai/app.py:1005 | none | location_mismatch |
| mrwogu__factory-droid-openai | /v1/chat/completions [POST] | HTTPBearer @ ext | none | provider_absent |
| mrwogu__factory-droid-openai | /v1/chat/completions [POST] | require_auth @ src/factory_droid_openai/app.py:1005 | none | location_mismatch |
| Thepizzapie__BuildersGate | /api/activity [GET] | Page @ bgate_ui/api.py:227 | none | provider_absent |
| Thepizzapie__BuildersGate | /api/queue [GET] | Page @ bgate_ui/api.py:227 | none | provider_absent |
| Thepizzapie__BuildersGate | /api/agents [GET] | Page @ bgate_ui/api.py:227 | none | provider_absent |
| Thepizzapie__BuildersGate | /api/artifacts [GET] | Page @ bgate_ui/api.py:227 | none | provider_absent |
| Thepizzapie__BuildersGate | /api/assets/workspace [GET] | Page @ bgate_ui/api.py:227 | none | provider_absent |
| Thepizzapie__BuildersGate | /api/playtest/{session_id} [GET] | Page @ bgate_ui/api.py:227 | none | provider_absent |

## Extra pairs on matched routes: T (147; causes {'location_mismatch': 81, 'extra_provider': 66})

| App | Route | Pair | Analyzer reason | Post hoc cause |
|---|---|---|---|---|
| rmayen__halotrace | /api/ingest/text [POST] | get_db @ ext | none | location_mismatch |
| rmayen__halotrace | /api/ingest/text [POST] | get_settings @ app/config.py:28 | none | location_mismatch |
| rmayen__halotrace | /api/ingest/upload [POST] | get_db @ ext | none | location_mismatch |
| rmayen__halotrace | /api/ingest/upload [POST] | get_settings @ app/config.py:28 | none | location_mismatch |
| rmayen__halotrace | /api/alerts [GET] | get_db @ ext | none | location_mismatch |
| rmayen__halotrace | /api/alerts/{alert_id} [GET] | get_db @ ext | none | location_mismatch |
| rmayen__halotrace | /api/incidents [GET] | get_db @ ext | none | location_mismatch |
| rmayen__halotrace | /api/incidents/{incident_id} [GET] | get_db @ ext | none | location_mismatch |
| rmayen__halotrace | /api/incidents/{incident_id}/status [PATCH] | get_db @ ext | none | location_mismatch |
| rmayen__halotrace | /api/incidents/{incident_id}/notes [POST] | get_db @ ext | none | location_mismatch |
| toineenzo__tprint | /print/text [POST] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /print/code [POST] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /print/richtext [POST] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /print/image [POST] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /print/pdf [POST] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /print/random [POST] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /print/surprise/peek [GET] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /print/checklist [POST] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /print/ics-events [POST] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /print/ics [POST] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /print/code-image [POST] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /print/composition [POST] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /print/pdf-page [POST] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /print/preview [POST] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /snippets [GET] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /snippets/files/{filename} [GET] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /snippets [POST] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /snippets/{snippet_id}/pdf [GET] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /snippets/{snippet_id} [GET] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /snippets/{snippet_id} [PUT] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /snippets/{snippet_id} [DELETE] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /snippets/{snippet_id}/print [POST] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /api/settings [GET] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /api/settings/help [GET] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /api/settings/about [GET] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /api/settings/logo [GET] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /api/settings/footer-logo [GET] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /api/settings/preview [GET] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /api/settings [POST] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /api/settings/connection [POST] | require_session_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /api/settings/printer-test [POST] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /api/settings/auth [POST] | require_session_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /api/settings/setup-done [POST] | require_session_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /api/settings/reset [POST] | require_session_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /history [GET] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /history [DELETE] | require_session_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /history/{entry_id}/snippet [POST] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /history/{entry_id}/image [GET] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /queue [GET] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /queue/run [POST] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /queue/{job_id}/run [POST] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /queue/{job_id}/preview [GET] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /queue/finished [DELETE] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /queue/{job_id} [DELETE] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /queue/current [GET] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /queue/cancel-current [POST] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /api/content [GET] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /api/content [POST] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /api/content/{item_id} [PUT] | require_api_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /api/content/restore-defaults [POST] | require_session_auth @ ext | none | location_mismatch |
| toineenzo__tprint | /api/content/{item_id} [DELETE] | require_api_auth @ ext | none | location_mismatch |
| ChrysFu__hermes-feishu-a2a | /agents [GET] | require_internal @ unres | none | location_mismatch |
| ChrysFu__hermes-feishu-a2a | /agents [POST] | require_internal @ unres | none | location_mismatch |
| ChrysFu__hermes-feishu-a2a | /agents/resolve [POST] | require_internal @ unres | none | location_mismatch |
| ChrysFu__hermes-feishu-a2a | /agents/{agent_id} [GET] | require_internal @ unres | none | location_mismatch |
| ChrysFu__hermes-feishu-a2a | /agents/{agent_id} [PUT] | require_internal @ unres | none | location_mismatch |
| ChrysFu__hermes-feishu-a2a | /agents/{agent_id} [DELETE] | require_internal @ unres | none | location_mismatch |
| ChrysFu__hermes-feishu-a2a | /agents/{agent_id}/events [GET] | require_internal @ unres | none | location_mismatch |
| ChrysFu__hermes-feishu-a2a | /agents/{agent_id}/heartbeat [POST] | require_internal @ unres | none | location_mismatch |
| ChrysFu__hermes-feishu-a2a | /workflows [POST] | require_internal @ unres | none | location_mismatch |
| ChrysFu__hermes-feishu-a2a | /workflows/{workflow_id}/run [POST] | require_internal @ unres | none | location_mismatch |
| ChrysFu__hermes-feishu-a2a | /runs/{run_id} [GET] | require_internal @ unres | none | location_mismatch |
| ChrysFu__hermes-feishu-a2a | /events/agent-result [POST] | require_internal @ unres | none | location_mismatch |
| Secure-Sleuths__DHRUVA | /api/triage/review [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/triage/decisions/{decision_id}/claim [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/triage/decisions/{decision_id}/unclaim [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/incidents/sla-at-risk [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/assign [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/status [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/propagate-verdict [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/note [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/plain-summary [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/help-request [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/incidents/batch-plain-summary [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/incidents/merge [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/escalate [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/evidence [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/sla [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/review [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/incidents/{incident_id}/flag-interesting [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/users [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/users [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/users/{user_id} [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/audit-log [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/config [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/anon-mappings [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/anon-mappings/lookup [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/tenants [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/tenants/{tenant_id} [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/tenants [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/tenants/{tenant_id} [PUT] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/tenants/{tenant_id}/agents [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/tenants/{tenant_id}/agents [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/tenants/{tenant_id}/agents/{agent_id} [DELETE] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/governance/data-access [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/settings/assets [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/settings/assets/discover [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/settings/assets [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/settings/assets/{asset_id} [PUT] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/settings/assets/{asset_id} [DELETE] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/decision-cache [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/decision-cache/{cache_id} [PATCH] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/decision-cache/{cache_id} [DELETE] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/decision-cache/purge [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/settings/identities [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/settings/identities [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/settings/identities/{identity_id} [PUT] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/settings/identities/{identity_id} [DELETE] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/settings/local-iocs [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/settings/local-iocs [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/settings/local-iocs/{ioc_id} [DELETE] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/settings/reload-enrichers [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/diagnostics/triage-failures [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/admin/diagnostics/triage-failures/clear [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/agents/{agent_id}/syscheck [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/agents/{agent_id}/rootcheck [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/agents/{agent_id}/registry [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/groups [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/kb/documents [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/kb/documents/{doc_id} [PUT] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/kb/documents/{doc_id} [DELETE] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/health/pipeline [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/health/llm [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/health/log-sources [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/threat-intel/stats [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/threat-intel/feeds [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/threat-intel/collect [POST] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/threat-intel/ioc/{ioc_value:path} [GET] |  @ unres | none | extra_provider |
| Secure-Sleuths__DHRUVA | /api/threat-intel/cve [GET] |  @ unres | none | extra_provider |
| mrwogu__factory-droid-openai | /v1/models [GET] | require_auth @ unres | none | location_mismatch |
| mrwogu__factory-droid-openai | /v1/models/{model_id} [GET] | require_auth @ unres | none | location_mismatch |
| mrwogu__factory-droid-openai | /v1/factory/sessions/{session_id}/context [GET] | require_auth @ unres | none | location_mismatch |
| mrwogu__factory-droid-openai | /v1/factory/sessions/{session_id}/compact [POST] | require_auth @ unres | none | location_mismatch |
| mrwogu__factory-droid-openai | /v1/factory/sessions/{session_id}/fork [POST] | require_auth @ unres | none | location_mismatch |
| mrwogu__factory-droid-openai | /v1/factory/sessions/{session_id} [PATCH] | require_auth @ unres | none | location_mismatch |
| mrwogu__factory-droid-openai | /v1/factory/sessions/{session_id} [DELETE] | require_auth @ unres | none | location_mismatch |
| mrwogu__factory-droid-openai | /v1/chat/completions [POST] | require_auth @ unres | none | location_mismatch |

## Missed pairs: D2 (0; causes {})

| App | Route | Pair | Analyzer reason | Post hoc cause |
|---|---|---|---|---|

## Extra pairs on matched routes: D2 (0; causes {})

| App | Route | Pair | Analyzer reason | Post hoc cause |
|---|---|---|---|---|

## Post hoc notes

These notes were written after seeing the comparison and are labeled post hoc.

- T: missed-pair causes {'location_mismatch': 81, 'unmatched_route': 60, 'provider_absent': 221}; extra-pair causes {'location_mismatch': 81, 'extra_provider': 66}.
- D2: missed-pair causes {}; extra-pair causes {}.
- In T, 59 of the 72 unmatched runtime routes and 60 of the 60 unmatched-route pairs are in `oodaooda__watchTower`, where the runtime paths carry an `/api/v1` prefix that the analyzer does not reproduce.
- The strict-versus-loose gap in T is 81 location mismatches: the runtime resolves a provider to a repository file while the analyzer records it as external or unresolved.

All 36 analyzer runs completed (`analyzer_manifest.json`), so no app is missing an analyzer output; the failed comparisons above are route-key or runtime-answer-key failures.
