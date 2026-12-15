# Labelling inputs

Distinct provider definitions (Task A workload): **68**.
Provider pairs represented: **1411** across **24** applications. Endpoint rows (Task B): **1961** (HTTP 1,951; WebSocket 10).

## Files

- `task_a_provider_labelling_sheet.csv` — one row per distinct provider definition; `is_authorization` is empty.
- `task_b_endpoint_handlers.csv` — one row per endpoint with the handler taken from `route.endpoint`.
- `task_c_handler_providers.csv` — long join: one row per handler–provider definition pair.
- `task_c_handler_summary.csv` — one row per handler with distinct provider definitions listed.
- `probe_results.jsonl` and `probe/*.json` — raw route-object probe output.

## Line columns

`definition_line` and `handler_line` are the actual AST `def`/`class` lines. `inspection_start_line` is the source start line returned by `inspect.getsourcelines` for a provider (which includes decorator lines where present). `handler_inspection_start_line` is the code object's `co_firstlineno` for the actual callable FastAPI will call; for wrapped handlers the original function is recorded separately in `handler_wrapped_line`.

## Task B resolution

Endpoints whose handler could not be resolved to a file and line: **0**.
Handlers resolved inside the application repository: **1849**. Handlers resolved in installed packages: **112**.
Distinct handler functions: **1891**; handler functions used by more than one endpoint: **69**.
Endpoints whose `route.endpoint` exposes a `__wrapped__` function: **103**; endpoints whose code-object name differs from `__name__`: **103**. For these, `handler_name`/`handler_module` are the attributes FastAPI stores, while `handler_file`/`handler_line` locate the actual callable code; the `handler_wrapped_*` columns give the underlying function where present.
Handler rows use the `route.endpoint` attribute directly; no handler was inferred from source names.

## Task C

Handler–provider definition rows: **2439**. Handlers with zero providers: **1091**. Handlers with at least one provider: **800**.

Every endpoint handler resolved to a source file and definition line.

## Provider instance split (class and callable-object providers)

`task_a_provider_labelling_sheet_split.csv` is the labelling sheet to use where class/callable-object rows are split by instance before labelling (71 rows: 57 function definitions + 2 lru_cache_wrapper definitions + 12 class/callable instances). The focused sheets are `task_a_provider_instances.csv` and `task_a_lru_cache_wrappers.csv`; details are in `instances/README.md`.

One definition differs in rejection behaviour across instances: Garrettc123__APEX-AI-ENGINE `HTTPBearer` (D006) has two instances, one with `auto_error=False` and one with `auto_error=True`. Its installed `HTTPBearer.__call__` raises HTTP 403 for `auto_error=True` and returns `None` for `auto_error=False` at `venv/lib/python3.12/site-packages/fastapi/security/http.py:307-320`.
