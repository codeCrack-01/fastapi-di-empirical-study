# App-root probe result

Date: 2026-12-09. Companion to `app_root_probe_protocol.md`
(sha256 `f558d2baa290aeaa081077c42d85b911ab4b077cbc2c723a1fe4367f6a522803`).

## Result

All three nested apps expose a FastAPI app and at least one route when the
probe is run from the application directory:

| Repo | App root | Entry | Routes | What was needed |
|---|---|---|---:|---|
| `adilsonsg__sigarp` | `backend/` | `app.main:app` | 7 | Install from `backend/requirements.txt`; the first install hit a network read timeout, an immediate retry succeeded. |
| `hneal055__MMB_Integration` | `backend/` | `app.main:app` | 8 | Install `backend/requirements.txt` without `pytest-asyncio==0.21.3` (no 3.12 distribution), add `email-validator`, and set a dummy `DATABASE_URL` for import-time config. |
| `KFJG-Team1__gops` | `systems/api-server/pods/api-server/gops-backend/` | `app.main:app` | 138 | Put the repo's local packages on `PYTHONPATH`: `alfaka`, `kis_trader`, and `gops_agents`. |

## What this changes

The root-probe result counted these three as unusable. That was a harness
limitation, not evidence that the apps were unrunnable.

- Current published total: **29/88 (33.0%)**.
- With the two clean app-root recoveries (`adilsonsg__sigarp`,
  `KFJG-Team1__gops`): **31/88 (35.2%)**.
- With all three, including `hneal055__MMB_Integration` under a dummy DB URL:
  **32/88 (36.4%)**.

The `hneal055__MMB_Integration` case is weaker: it needed a dependency outside
its own requirements file and an environment variable. It is reported
separately so the clean path-only correction is visible.

## Scope

This result covers only the three 3.12-declared attempts. The other 23
probe failures have not been re-probed from their app directories. The
published `restoration_results.jsonl` is unchanged; these are diagnostic
records in `app_root_probe.jsonl`.
