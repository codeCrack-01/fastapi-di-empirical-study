# Extractor v2 diagnostics 2

Date: 2026-12-06
Mechanical. No extractor change in this step.

## 1. Why `require_auth` is missing on `/` and `/generate`

Both routes are on `hub_router`, which is the imported alias
`from .hub_ui import router as hub_router` in
`src/openapi_anything/gateway/main.py`. The dependency is attached by:

```python
app.include_router(
    hub_router, prefix="", tags=["hub"], dependencies=[Depends(require_auth)]
)
```

So the attachment form is **`include_router(..., dependencies=[...])` on an
imported router alias**.

V2 has an `include_router` dependency-propagation rule, but it resolves the
child only when the child name matches a local router node or a module
attribute. It does not map the import alias `hub_router` back to
`hub_ui.router`. The rule therefore fires for the router but attaches no
dependencies.

Short reason code: **`include_router_child_alias`**.

## 2. Strict re-score with external providers normalised

Scoring change only: external providers are matched by their fully qualified
class/function name; v2 external security classes use a shortened module path,
so the final class/function name is used for the external component. Local
providers keep file + line + final name.

| App | Loose TP/FP/FN | Loose P | Loose R | Strict TP/FP/FN | Strict P | Strict R |
|---|---:|---:|---:|---:|---:|---:|
| vstorm | 38/0/0 | 1.0 | 1.0 | 38/0/0 | 1.0 | 1.0 |
| azure | 59/0/0 | 1.0 | 1.0 | 59/0/0 | 1.0 | 1.0 |
| schniggie | 53/0/2 | 1.0 | 0.9636 | 53/0/2 | 1.0 | 0.9636 |
| **Pooled** | **150/0/2** | **1.0** | **0.9868** | **150/0/2** | **1.0** | **0.9868** |

Pairs that still differ: **2**, both `require_auth` on schniggie `/` and
`/generate`. The 16 `HTTPBasic` strict mismatches from the previous key are
gone under external class-name normalisation; they were the same class.

## 3. Non-production path counts

Universe: the 384,206 Python files in the v0.4 `file_details` across 2,179
repos. `production_files` means `is_test = false`.

| Path contains | All files | Production files | Test files | Repos |
|---|---:|---:|---:|---:|
| `examples/` | 2,584 | 2,362 | 222 | 158 |
| `example/` | 91 | 82 | 9 | 16 |
| `tests/` | 121,639 | 64 | 121,575 | 1,690 |
| `test/` | 3,399 | 541 | 2,858 | 95 |
| `docs/` | 79 | 78 | 1 | 7 |
| `demo/` | 488 | 390 | 98 | 65 |
| `scripts/` | 19,509 | 17,899 | 1,610 | 1,083 |

Totals: 384,206 files; 257,375 production; 126,831 test.

- **Task 4 production universe excludes:** files classified `is_test = true`.
  That removes almost all `tests/` and `test/` files, but not all: 64
  `tests/` files and 541 `test/` files are marked production and remain in the
  universe.
- **Headline counts currently include:** `examples/`, `example/`, `docs/`,
  `demo/`, and `scripts/` files marked production, plus the non-test
  `tests/`/`test/` leakage above. Handler counts and baseline/alias-aware
  exposure use the same `is_test = false` handler universe; graph edges are
  read from v0.5 without a path-folder filter.
