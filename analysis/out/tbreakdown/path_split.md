# The 81 path mismatches, split by analyzer record

Recorded outputs only. The 81 are the strict-only path mismatches from
`strict_loose.md`.

## Split

| Analyzer record | Count | Apps |
|---|---:|---|
| EXT (`<external>`) | 61 | rmayen__halotrace 10, toineenzo__tprint 51 |
| UNRES (`<unresolved>`) | 20 | ChrysFu__hermes-feishu-a2a 12, mrwogu__factory-droid-openai 8 |
| Different LOCAL file | 0 | — |
| **total** | **81** | |

The different-LOCAL-file group is empty, so the re-export question is not
applicable: there is no analyzer-local file to inspect for a re-export of the
runtime provider.

## EXT group: import form in the source

Definition of the forms used here:
- **relative**: `from .x import ...` or `from ..x import ...` (level > 0).
- **absolute own-package**: level 0 and the first module component is a package
  or module of the repository (for example `app.auth`, `app.dependencies`).
- **src layout**: level 0 and the path starts with `src.` or the `src/`
  directory.
- **third-party-like name**: level 0 and the first component is not a repository
  package/module.
- **local definition / no import**: the provider is defined in the same module
  or closure and no import binds its name.

| Import form | EXT count | Sites |
|---|---:|---|
| relative | 0 | — |
| absolute own-package | 61 | halotrace `from app.dependencies import get_db` / `from app.config import get_settings`; tprint `from app import auth` then `Depends(auth.require_api_auth)` |
| src layout | 0 | — |
| third-party-like name | 0 | — |
| local definition / no import | 0 | — |

All 61 EXT records are absolute own-package imports whose names the analyzer
recorded as external. The tprint case is a module-attribute dependency
(`Depends(auth.require_api_auth)`), imported as `from app import auth`; the
analyzer recorded `auth.require_api_auth` external.

## UNRES group: import form in the source

| Import form | UNRES count | Sites |
|---|---:|---|
| relative | 0 | — |
| absolute own-package | 0 | — |
| src layout | 0 | — |
| third-party-like name | 0 | — |
| local definition / no import | 20 | hermes `require_internal` inside `create_app`; factory-droid `require_auth` inside `create_app` |

All 20 UNRES records are local definitions inside a factory closure; no import
binds the name, and the analyzer emitted `<unresolved>`.

## Per app

| App | EXT | UNRES | Different LOCAL | Dominant import form |
|---|---:|---:|---:|---|
| ChrysFu__hermes-feishu-a2a | 0 | 12 | 0 | local definition in factory |
| rmayen__halotrace | 10 | 0 | 0 | absolute own-package |
| toineenzo__tprint | 51 | 0 | 0 | absolute own-package (`from app import auth`) |
| mrwogu__factory-droid-openai | 0 | 8 | 0 | local definition in factory |
