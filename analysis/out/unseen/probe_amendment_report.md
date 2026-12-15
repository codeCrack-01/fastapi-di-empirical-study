# Probe amendment: extended runtime comparison

Original apps: **13**. Extended apps: **22**. New apps with pairs: **9**.

## Pooled

| Set | Apps | Runtime pairs (all) | Matched pairs | Strict recall all | Strict recall matched | Strict precision | Loose recall all | Loose recall matched | Loose precision |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| original13 | 13 | 565 | 505 | 35.93% | 40.20% | 58.00% | 51.36% | 57.61% | 81.14% |
| extended | 22 | 1333 | 724 | 29.78% | 54.83% | 70.27% | 36.26% | 67.28% | 84.78% |

## Per app

| Set | App | Cell | Pairs all | Matched | Strict R all | Strict R matched | Strict P | Loose R all | Loose R matched | Loose P | Entry |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| original13 | `rmayen__halotrace` | T_B0 | 12 | 12 | 16.67% | 16.67% | 16.67% | 100.00% | 100.00% | 100.00% | `` |
| original13 | `toineenzo__tprint` | T_B0 | 56 | 56 | 8.93% | 8.93% | 8.93% | 100.00% | 100.00% | 100.00% | `` |
| original13 | `Garrettc123__APEX-AI-ENGINE` | T_B0 | 3 | 3 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | `` |
| original13 | `oodaooda__watchTower` | T_B0 | 120 | 60 | 50.00% | 100.00% | 100.00% | 50.00% | 100.00% | 100.00% | `` |
| original13 | `moy-boy__agenticdb-registry` | T_B0 | 7 | 7 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | `` |
| original13 | `gowrishacv__azure-ai-agent-poc` | T_B0 | 2 | 2 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | `` |
| original13 | `ChrysFu__hermes-feishu-a2a` | T_B1_9 | 12 | 12 | 0.00% | 0.00% | 0.00% | 100.00% | 100.00% | 100.00% | `` |
| original13 | `Tanush-Jain__kelan` | T_B1_9 | 20 | 20 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | `` |
| original13 | `tbdavid2019__telegram-bot-summary` | T_B1_9 | 2 | 2 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | `` |
| original13 | `Secure-Sleuths__DHRUVA` | T_B1_9 | 304 | 304 | 31.91% | 31.91% | 59.51% | 33.22% | 33.22% | 59.51% | `` |
| original13 | `mrwogu__factory-droid-openai` | T_B10 | 16 | 16 | 0.00% | 0.00% | 0.00% | 50.00% | 50.00% | 100.00% | `` |
| original13 | `Thepizzapie__BuildersGate` | T_B10 | 6 | 6 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | `` |
| original13 | `Ciiceronee__Ciiceronee` | T_B10 | 5 | 5 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | `` |
| extended | `edp5__kompagnon-algo` | T_B0 | 1 | 1 | 0.00% | 0.00% | 0.00% | 100.00% | 100.00% | 100.00% | `src.api.main:app` |
| extended | `ejupi-djenis30__careeros-local` | T_B0 | 275 | 0 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | `backend.main:app` |
| extended | `SquidSec__SquidC5` | T_B10 | 134 | 0 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | `squidc5.main:create_app` |
| extended | `mypaios__mypaios` | T_B10 | 145 | 6 | 4.14% | 100.00% | 100.00% | 4.14% | 100.00% | 100.00% | `app:app` |
| extended | `theSamPadilla__montaj` | T_B10 | 29 | 29 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | `build.lib.serve.server:app` |
| extended | `AmitabhainArunachala__dharma_swarm` | T_B1_9 | 10 | 10 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | `api.main:app` |
| extended | `Tanishpd__linkedin-insights-microservice` | T_B1_9 | 2 | 2 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | `app.main:app` |
| extended | `amanjha7783__ai-crime-analytics-platform` | T_B1_9 | 1 | 0 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | `backend.app.main:app` |
| extended | `notarobot63__excerpta` | T_B1_9 | 171 | 171 | 85.96% | 85.96% | 88.02% | 85.96% | 85.96% | 88.02% | `app.main:app` |

## Selection

| App | Entry | Selection | Source |
|---|---|---|---|
| `Garrettc123__APEX-AI-ENGINE` | `apex.main:app` | project target | docker-compose.yml:28 |
| `edp5__kompagnon-algo` | `src.api.main:app` | project target | start.sh:18 |
| `ejupi-djenis30__careeros-local` | `backend.main:app` | project target | README.md:196 |
| `gowrishacv__azure-ai-agent-poc` | `app.main:app` | project target | Makefile:14 |
| `moy-boy__agenticdb-registry` | `app.server:create_app()` | fallback:all FastAPI app objects | fallback:all FastAPI app objects |
| `oodaooda__watchTower` | `app.api.main:app` | project target | readMe.md:3 |
| `rmayen__halotrace` | `app.main:app` | project target | README.md:59 |
| `toineenzo__tprint` | `app.main:app` | project target | README.md:200 |
| `Ciiceronee__Ciiceronee` | `ciicerone.api.main:app` | fallback:all FastAPI app objects | fallback:all FastAPI app objects |
| `SquidSec__SquidC5` | `squidc5.main:create_app` | project target | AGENTS.md:374 |
| `Thepizzapie__BuildersGate` | `bgate_ui.app:app` | fallback:all FastAPI app objects | fallback:all FastAPI app objects |
| `mrwogu__factory-droid-openai` | `factory_droid_openai.app:app` | fallback:all FastAPI app objects | fallback:all FastAPI app objects |
| `mypaios__mypaios` | `app:app` | project target | start-macos.sh:215 |
| `theSamPadilla__montaj` | `build.lib.serve.server:app` | fallback:all FastAPI app objects | fallback:all FastAPI app objects |
| `AmitabhainArunachala__dharma_swarm` | `api.main:app` | project target | run_operator.sh:101 |
| `ChrysFu__hermes-feishu-a2a` | `hermes_a2a.api:create_app()` | fallback:all FastAPI app objects | fallback:all FastAPI app objects |
| `Secure-Sleuths__DHRUVA` | `api.app:app` | fallback:all FastAPI app objects | fallback:all FastAPI app objects |
| `Tanishpd__linkedin-insights-microservice` | `app.main:app` | project target | run.sh:49 |
| `Tanush-Jain__kelan` | `kelan.api.server:app` | fallback:all FastAPI app objects | fallback:all FastAPI app objects |
| `amanjha7783__ai-crime-analytics-platform` | `backend.app.main:app` | project target | README.md:39 |
| `notarobot63__excerpta` | `app.main:app` | project target | docs/contributing.md:25 |
