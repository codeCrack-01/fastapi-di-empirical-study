# T breakdown follow-up

Protocol hash: `0ac2362de41c911a4500de236aeff21cb1a6ee4d25feab42a4dfae125af46dd`. Counts only; no analyzer run and no T app re-run.

## 1. Per-app L5 (13 apps with runtime pairs)

| App | Runtime pairs | TP | Misses | Extras | Strict recall | Strict precision | Loose recall | Loose precision |
|---|---:|---:|---:|---:|---|---|---|---|
| ChrysFu__hermes-feishu-a2a | 12 | 0 | 12 | 12 | 0.00% | 0.00% | 100.00% | 100.00% |
| Ciiceronee__Ciiceronee | 5 | 5 | 0 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| Garrettc123__APEX-AI-ENGINE | 3 | 3 | 0 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| Secure-Sleuths__DHRUVA | 304 | 97 | 207 | 66 | 31.91% | 59.51% | 33.22% | 59.51% |
| Tanush-Jain__kelan | 20 | 20 | 0 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| Thepizzapie__BuildersGate | 6 | 0 | 6 | 0 | 0.00% | n/a | 0.00% | n/a |
| gowrishacv__azure-ai-agent-poc | 2 | 2 | 0 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| moy-boy__agenticdb-registry | 7 | 7 | 0 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| mrwogu__factory-droid-openai | 16 | 0 | 16 | 8 | 0.00% | 0.00% | 50.00% | 100.00% |
| oodaooda__watchTower | 60 | 60 | 0 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| rmayen__halotrace | 12 | 2 | 10 | 10 | 16.67% | 16.67% | 100.00% | 100.00% |
| tbdavid2019__telegram-bot-summary | 2 | 2 | 0 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| toineenzo__tprint | 56 | 5 | 51 | 51 | 8.93% | 8.93% | 100.00% | 100.00% |
| **pooled** | 505 | 203 | 302 | 147 | 40.20% | 58.00% | 57.61% | 81.14% |
| **pooled without Secure-Sleuths (post hoc)** | 201 | 106 | 95 | 81 | 52.74% | 56.68% | 93.03% | 100.00% |

## 2. Apps with no runtime pairs (11)

| Reason | Apps |
|---|---:|
| no Depends in the app | 0 |
| app did not run | 0 |
| capture failed | 11 |
| other | 0 |

## 3. Secure-Sleuths absent classes c and g

| Class | Items | Distinct definitions | Distinct files | Idioms (distinct definitions) | Idiom classes |
|---|---:|---:|---:|---|---:|
| c factory/closure | 87 | 4 | 2 | closure returning a function 4 | 1 |
| g other | 60 | 1 | 1 | other 1 | 1 |

## 4. How the runtime key was constructed

The runtime key is import-time introspection, not exercised requests. The probe imports candidate modules, scans module attributes for `fastapi.FastAPI` instances (and calls zero-argument factories), then reads `app.routes` and walks `route.dependant.dependencies` recursively. No HTTP request is sent and no startup handler or lifespan context is entered. The comparison excludes the built-in docs routes and non-HTTP routes.
