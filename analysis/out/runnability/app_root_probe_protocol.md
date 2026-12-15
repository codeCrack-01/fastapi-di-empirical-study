# Protocol: app-root probe for three nested apps

Written before running. This is a diagnostic, not a replacement for R1–R5.

## Why

The R1 probe runs with its working directory at the repository root and scans
only the root and `src/`. Three repositories have their FastAPI entry under a
nested application directory, so the root probe could not see them:

| Repo | App entry | Nearest requirements |
|---|---|---|
| `hneal055__MMB_Integration` | `backend/app/main.py` | `backend/requirements.txt` |
| `KFJG-Team1__gops` | `systems/api-server/pods/api-server/gops-backend/app/main.py` | `gops-backend/requirements.txt` + root `requirements.txt` |
| `adilsonsg__sigarp` | `backend/app/main.py` | `backend/requirements.txt` |

A nested app is not evidence of non-runnability. This pass tests the same
probe from the app's own directory.

## Rule

- Python 3.12.13, fresh venv, fresh copy per repo.
- Install the nearest application requirements, not only the root
  `requirements.txt`. For `KFJG-Team1__gops`, install both the app-level and
  root requirement files.
- Run `analysis/out/unseen/probe.py` unchanged, with cwd set to the directory
  that contains the `app/` package (or `main.py`), and with that directory on
  `PYTHONPATH`.
- For `KFJG-Team1__gops`, also put
  `systems/agent-orchestration/shared` on `PYTHONPATH`, because the app
  imports the local `gops_agents` package from there.
- One attempt at a time; 30-minute install limit; 2-minute probe limit.
- Keep the work directory and `probe.json` / `install.log` instead of deleting
  them, so the failure point is visible.
- Record to `analysis/out/runnability/app_root_probe.jsonl`. The original
  `restoration_results.jsonl` and `restoration_results_py312.jsonl` are not
  modified.

## Outcome rule

`probe_ok = 1` only if the probe finds an app entry and at least one route.
A successful probe means the repo was runnable under its own app directory and
the earlier root probe undercounted it. It does not by itself change the
published restoration total; that requires a separate decision about the
root-aware rule.
