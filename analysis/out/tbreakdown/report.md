# Error breakdown on recorded T outputs

Protocol hash: `320f287518377da22a7a15b55127aa03561012e7df9f9d337b240cf7fa09d3de`. Counts only; no analyzer run and no T app re-run.

## Q1. Absent providers (221)

| Class | Count | Share |
|---|---:|---:|
| a third-party | 68 | 30.77% |
| b alias/re-export | 0 | 0.00% |
| c factory/closure | 87 | 39.37% |
| d conditionally selected | 0 | 0.00% |
| e class/callable object | 6 | 2.71% |
| f file not parsed | 0 | 0.00% |
| g other | 60 | 27.15% |

Per app:

| App | a | b | c | d | e | f | g |
|---|---:|---:|---:|---:|---:|---:|---:|
| Secure-Sleuths__DHRUVA | 60 | 0 | 87 | 0 | 0 | 0 | 60 |
| Thepizzapie__BuildersGate | 0 | 0 | 0 | 0 | 6 | 0 | 0 |
| mrwogu__factory-droid-openai | 8 | 0 | 0 | 0 | 0 | 0 | 0 |

## Q2. Extras (66)

| Class | Count | Share |
|---|---:|---:|
| a declared not used | 66 | 100.00% |
| b duplicate position | 0 | 0.00% |
| c overridden | 0 | 0.00% |
| d other | 0 | 0.00% |

Per app:

| App | a | b | c | d |
|---|---:|---:|---:|---:|
| Secure-Sleuths__DHRUVA | 66 | 0 | 0 | 0 |

## Q3. L0-L5 strict and loose

| Rung | Strict TP | Strict FN | Strict FP | Strict recall | Strict precision | Loose TP | Loose FN | Loose FP | Loose recall | Loose precision | Apps >50% strict | Apps >50% loose |
|---|---:|---:|---:|---|---|---:|---:|---:|---|---|---:|---:|
| L0 | 140 | 365 | 127 | 27.72% | 52.43% | 201 | 292 | 66 | 40.77% | 75.28% | 4/13 | 6/13 |
| L1 | 141 | 364 | 127 | 27.92% | 52.61% | 202 | 291 | 66 | 40.97% | 75.37% | 4/13 | 6/13 |
| L2 | 141 | 364 | 127 | 27.92% | 52.61% | 202 | 291 | 66 | 40.97% | 75.37% | 4/13 | 6/13 |
| L3 | 144 | 361 | 147 | 28.51% | 49.48% | 225 | 268 | 66 | 45.64% | 77.32% | 5/13 | 8/13 |
| L4 | 144 | 361 | 147 | 28.51% | 49.48% | 225 | 268 | 66 | 45.64% | 77.32% | 5/13 | 8/13 |
| L5 | 203 | 302 | 147 | 40.20% | 58.00% | 284 | 209 | 66 | 57.61% | 81.14% | 7/13 | 10/13 |

Apps with runtime provider pairs: 13 of 24; recall for the other 11 is undefined and excluded from the >50% counts.

Per-app L5:

| App | Strict recall | Strict precision | Loose recall | Loose precision |
|---|---:|---:|---:|---:|
| AmitabhainArunachala__dharma_swarm | n/a | n/a | n/a | n/a |
| ChrysFu__hermes-feishu-a2a | 0.00% | 0.00% | 100.00% | 100.00% |
| Ciiceronee__Ciiceronee | 100.00% | 100.00% | 100.00% | 100.00% |
| Garrettc123__APEX-AI-ENGINE | 100.00% | 100.00% | 100.00% | 100.00% |
| Mmodarre__Lakehouse_Plumber | n/a | n/a | n/a | n/a |
| Secure-Sleuths__DHRUVA | 31.91% | 59.51% | 33.22% | 59.51% |
| SquidSec__SquidC5 | n/a | n/a | n/a | n/a |
| Tanishpd__linkedin-insights-microservice | n/a | n/a | n/a | n/a |
| Tanush-Jain__kelan | 100.00% | 100.00% | 100.00% | 100.00% |
| Thepizzapie__BuildersGate | 0.00% | n/a | 0.00% | n/a |
| amanjha7783__ai-crime-analytics-platform | n/a | n/a | n/a | n/a |
| breim__TAlib-altcoins-api | n/a | n/a | n/a | n/a |
| edp5__kompagnon-algo | n/a | n/a | n/a | n/a |
| ejupi-djenis30__careeros-local | n/a | n/a | n/a | n/a |
| gowrishacv__azure-ai-agent-poc | 100.00% | 100.00% | 100.00% | 100.00% |
| moy-boy__agenticdb-registry | 100.00% | 100.00% | 100.00% | 100.00% |
| mrwogu__factory-droid-openai | 0.00% | 0.00% | 50.00% | 100.00% |
| mypaios__mypaios | n/a | n/a | n/a | n/a |
| notarobot63__excerpta | n/a | n/a | n/a | n/a |
| oodaooda__watchTower | 100.00% | 100.00% | 100.00% | 100.00% |
| rmayen__halotrace | 16.67% | 16.67% | 100.00% | 100.00% |
| tbdavid2019__telegram-bot-summary | 100.00% | 100.00% | 100.00% | 100.00% |
| theSamPadilla__montaj | n/a | n/a | n/a | n/a |
| toineenzo__tprint | 8.93% | 8.93% | 100.00% | 100.00% |

Full per-rung per-app metrics: `per_app_rungs.csv`.

## Q4. Zero recovered and top miss apps

Apps with zero strict true positives at L5: **14** of 24 (of these, 3 have runtime provider pairs).

| App | Absent providers | Share of 221 |
|---|---:|---:|
| Secure-Sleuths__DHRUVA | 207 | 93.67% |
| mrwogu__factory-droid-openai | 8 | 3.62% |
| Thepizzapie__BuildersGate | 6 | 2.71% |

## Q5. Sample

`sample.csv` contains the seed-7 draw with at most three items per app per group. Because 207 of 221 absent and all 66 extras are in one app, the cap yields 9 absent + 3 extra items (12 total), not 30.
