# Strict vs loose on T: four apps

Recorded outputs only. Strict and loose are exactly those implemented in `analysis/out/tbreakdown/tbreakdown.py` and `analysis/out/unseen/compare_t.py`.

## Exact definitions

- Runtime strict key: (`LOCAL`, repo-relative file, definition line, final name) when the runtime provider file is under the app repo copy; otherwise (`EXT`, final name). The final name comes from the recorded qualified name with `<Class object at 0x...>` normalised to the class name.
- Analyzer strict key: (`LOCAL`, file, line, final name) for a local file; (`EXT`, final) for `<external>`; (`UNRES`, final) for `<unresolved>`.
- Loose key: final name only.
- Strict-only mismatch: on a matched route, a runtime pair whose strict key is absent from the analyzer strict set, while its final name is present in the analyzer final-name set; it is paired with the analyzer key of that name. A different final name cannot be strict-only.

## ChrysFu__hermes-feishu-a2a (T_B1_9)

Strict-only mismatches: **12** — name 0, position 0, path 12, other 0.

| # | Route | Runtime strict key | Runtime provider | Analyzer strict key | Analyzer provider | Type |
|---:|---|---|---|---|---|---|
| 1 | /agents [GET] | `('LOCAL', 'src/hermes_a2a/api.py', 56, 'require_internal')` | hermes_a2a.api.create_app.<locals>.require_internal @ /home/zain_khan/Documents/fastapi/unseen/apps/ChrysFu__hermes-feishu-a2a/repo/src/hermes_a2a/api.py:56 | `('UNRES', 'require_internal')` | require_internal @ <unresolved>:0 | path |
| 2 | /agents [POST] | `('LOCAL', 'src/hermes_a2a/api.py', 56, 'require_internal')` | hermes_a2a.api.create_app.<locals>.require_internal @ /home/zain_khan/Documents/fastapi/unseen/apps/ChrysFu__hermes-feishu-a2a/repo/src/hermes_a2a/api.py:56 | `('UNRES', 'require_internal')` | require_internal @ <unresolved>:0 | path |
| 3 | /agents/resolve [POST] | `('LOCAL', 'src/hermes_a2a/api.py', 56, 'require_internal')` | hermes_a2a.api.create_app.<locals>.require_internal @ /home/zain_khan/Documents/fastapi/unseen/apps/ChrysFu__hermes-feishu-a2a/repo/src/hermes_a2a/api.py:56 | `('UNRES', 'require_internal')` | require_internal @ <unresolved>:0 | path |
| 4 | /agents/{agent_id} [GET] | `('LOCAL', 'src/hermes_a2a/api.py', 56, 'require_internal')` | hermes_a2a.api.create_app.<locals>.require_internal @ /home/zain_khan/Documents/fastapi/unseen/apps/ChrysFu__hermes-feishu-a2a/repo/src/hermes_a2a/api.py:56 | `('UNRES', 'require_internal')` | require_internal @ <unresolved>:0 | path |
| 5 | /agents/{agent_id} [PUT] | `('LOCAL', 'src/hermes_a2a/api.py', 56, 'require_internal')` | hermes_a2a.api.create_app.<locals>.require_internal @ /home/zain_khan/Documents/fastapi/unseen/apps/ChrysFu__hermes-feishu-a2a/repo/src/hermes_a2a/api.py:56 | `('UNRES', 'require_internal')` | require_internal @ <unresolved>:0 | path |

## rmayen__halotrace (T_B0)

Strict-only mismatches: **10** — name 0, position 0, path 10, other 0.

| # | Route | Runtime strict key | Runtime provider | Analyzer strict key | Analyzer provider | Type |
|---:|---|---|---|---|---|---|
| 1 | /api/ingest/text [POST] | `('EXT', 'get_settings')` | app.config.get_settings @ None:27 | `('LOCAL', 'app/config.py', 28, 'get_settings')` | app.config.get_settings @ app/config.py:28 | path |
| 2 | /api/ingest/text [POST] | `('LOCAL', 'app/database.py', 34, 'get_db')` | app.database.get_db @ /home/zain_khan/Documents/fastapi/unseen/apps/rmayen__halotrace/repo/app/database.py:34 | `('EXT', 'get_db')` | app.dependencies.get_db @ <external>:0 | path |
| 3 | /api/ingest/upload [POST] | `('EXT', 'get_settings')` | app.config.get_settings @ None:27 | `('LOCAL', 'app/config.py', 28, 'get_settings')` | app.config.get_settings @ app/config.py:28 | path |
| 4 | /api/ingest/upload [POST] | `('LOCAL', 'app/database.py', 34, 'get_db')` | app.database.get_db @ /home/zain_khan/Documents/fastapi/unseen/apps/rmayen__halotrace/repo/app/database.py:34 | `('EXT', 'get_db')` | app.dependencies.get_db @ <external>:0 | path |
| 5 | /api/alerts [GET] | `('LOCAL', 'app/database.py', 34, 'get_db')` | app.database.get_db @ /home/zain_khan/Documents/fastapi/unseen/apps/rmayen__halotrace/repo/app/database.py:34 | `('EXT', 'get_db')` | app.dependencies.get_db @ <external>:0 | path |

## toineenzo__tprint (T_B0)

Strict-only mismatches: **51** — name 0, position 0, path 51, other 0.

| # | Route | Runtime strict key | Runtime provider | Analyzer strict key | Analyzer provider | Type |
|---:|---|---|---|---|---|---|
| 1 | /print/text [POST] | `('LOCAL', 'app/auth.py', 33, 'require_api_auth')` | app.auth.require_api_auth @ /home/zain_khan/Documents/fastapi/unseen/apps/toineenzo__tprint/repo/app/auth.py:33 | `('EXT', 'require_api_auth')` | auth.require_api_auth @ <external>:0 | path |
| 2 | /print/code [POST] | `('LOCAL', 'app/auth.py', 33, 'require_api_auth')` | app.auth.require_api_auth @ /home/zain_khan/Documents/fastapi/unseen/apps/toineenzo__tprint/repo/app/auth.py:33 | `('EXT', 'require_api_auth')` | auth.require_api_auth @ <external>:0 | path |
| 3 | /print/richtext [POST] | `('LOCAL', 'app/auth.py', 33, 'require_api_auth')` | app.auth.require_api_auth @ /home/zain_khan/Documents/fastapi/unseen/apps/toineenzo__tprint/repo/app/auth.py:33 | `('EXT', 'require_api_auth')` | auth.require_api_auth @ <external>:0 | path |
| 4 | /print/image [POST] | `('LOCAL', 'app/auth.py', 33, 'require_api_auth')` | app.auth.require_api_auth @ /home/zain_khan/Documents/fastapi/unseen/apps/toineenzo__tprint/repo/app/auth.py:33 | `('EXT', 'require_api_auth')` | auth.require_api_auth @ <external>:0 | path |
| 5 | /print/pdf [POST] | `('LOCAL', 'app/auth.py', 33, 'require_api_auth')` | app.auth.require_api_auth @ /home/zain_khan/Documents/fastapi/unseen/apps/toineenzo__tprint/repo/app/auth.py:33 | `('EXT', 'require_api_auth')` | auth.require_api_auth @ <external>:0 | path |

## mrwogu__factory-droid-openai (T_B10)

Strict-only mismatches: **8** — name 0, position 0, path 8, other 0.

| # | Route | Runtime strict key | Runtime provider | Analyzer strict key | Analyzer provider | Type |
|---:|---|---|---|---|---|---|
| 1 | /v1/models [GET] | `('LOCAL', 'src/factory_droid_openai/app.py', 1005, 'require_auth')` | factory_droid_openai.app.create_app.<locals>.require_auth @ /home/zain_khan/Documents/fastapi/unseen/apps/mrwogu__factory-droid-openai/repo/src/factory_droid_openai/app.py:1005 | `('UNRES', 'require_auth')` | require_auth @ <unresolved>:0 | path |
| 2 | /v1/models/{model_id} [GET] | `('LOCAL', 'src/factory_droid_openai/app.py', 1005, 'require_auth')` | factory_droid_openai.app.create_app.<locals>.require_auth @ /home/zain_khan/Documents/fastapi/unseen/apps/mrwogu__factory-droid-openai/repo/src/factory_droid_openai/app.py:1005 | `('UNRES', 'require_auth')` | require_auth @ <unresolved>:0 | path |
| 3 | /v1/factory/sessions/{session_id}/context [GET] | `('LOCAL', 'src/factory_droid_openai/app.py', 1005, 'require_auth')` | factory_droid_openai.app.create_app.<locals>.require_auth @ /home/zain_khan/Documents/fastapi/unseen/apps/mrwogu__factory-droid-openai/repo/src/factory_droid_openai/app.py:1005 | `('UNRES', 'require_auth')` | require_auth @ <unresolved>:0 | path |
| 4 | /v1/factory/sessions/{session_id}/compact [POST] | `('LOCAL', 'src/factory_droid_openai/app.py', 1005, 'require_auth')` | factory_droid_openai.app.create_app.<locals>.require_auth @ /home/zain_khan/Documents/fastapi/unseen/apps/mrwogu__factory-droid-openai/repo/src/factory_droid_openai/app.py:1005 | `('UNRES', 'require_auth')` | require_auth @ <unresolved>:0 | path |
| 5 | /v1/factory/sessions/{session_id}/fork [POST] | `('LOCAL', 'src/factory_droid_openai/app.py', 1005, 'require_auth')` | factory_droid_openai.app.create_app.<locals>.require_auth @ /home/zain_khan/Documents/fastapi/unseen/apps/mrwogu__factory-droid-openai/repo/src/factory_droid_openai/app.py:1005 | `('UNRES', 'require_auth')` | require_auth @ <unresolved>:0 | path |
