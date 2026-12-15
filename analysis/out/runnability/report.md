# Why open-source FastAPI apps fail to run

Counts only. Rules fixed before reading logs: `analysis/out/runnability/protocol.md`, sha256 `9ae6e68449b4940c69f28fea4cf15101b519ba87f2ede21873603eddb6496459`.

Attempts: S1 structured records **187**; S2 earlier logs **30**. Missing logs: 0 of 217 (0%).

## Failure stage (first failure)

| Band | Clone | Dependency resolution | Install | Import | App object | Startup | Route listing | Usable |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 27 | 28 | 6 | 15 | 0 | 1 | 17 |
| 1-9 | 0 | 20 | 19 | 2 | 18 | 0 | 0 | 13 |
| 10+ | 0 | 9 | 20 | 0 | 13 | 0 | 0 | 9 |
| **total** | 0 | 56 | 67 | 8 | 46 | 0 | 1 | 39 |

## Second label for import failures

| Band | Missing module | Missing env/settings | DB/network | File/path | Syntax/version | Other |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 5 | 0 | 0 | 0 | 0 | 1 |
| 1-9 | 1 | 0 | 1 | 0 | 0 | 0 |
| 10+ | 0 | 0 | 0 | 0 | 0 | 0 |
| **total** | 6 | 0 | 1 | 0 | 0 | 1 |

Startup failures: 0 (the pipeline does not run lifespan).

## Usable rate by feature

| Feature | Present: usable/attempts | Present rate | Absent: usable/attempts | Absent rate |
|---|---:|---:|---:|---:|
| pinned | 28/141 | 19.86% | 11/76 | 14.47% |
| docker | 28/169 | 16.57% | 11/48 | 22.92% |
| env_example | 25/153 | 16.34% | 14/64 | 21.88% |
| db_package | 23/121 | 19.01% | 16/96 | 16.67% |
| python_version | 34/192 | 17.71% | 5/25 | 20.00% |

## Reading rule

Non-usable attempts: 178. Cause shares:

| Cause | Count | Share of non-usable |
|---|---:|---:|
| install | 67 | 37.64% |
| dependency resolution | 56 | 31.46% |
| app object | 46 | 25.84% |
| import:missing module | 6 | 3.37% |
| import:other | 1 | 0.56% |
| import:database or network connection refused | 1 | 0.56% |
| route listing | 1 | 0.56% |

Top two causes: **69.10%**; largest single cause: **37.64%**.

**Promising** under the fixed rule (top two at least half). Not spread thin (largest cause above 25%).

## Hand-check: attempts labelled other

Only 1 attempt carried the second label other; its last five log lines:

```
$ /home/zain_khan/Documents/fastapi/unseen/apps/AnudeepPasupuleti__Copadosupport/venv/bin/python /home/zain_khan/Documents/Fall'26/research_fastapi/analysis/out/unseen/probe.py /home/zain_khan/Documents/fastapi/unseen/apps/AnudeepPasupuleti__Copadosupport/probe_2.json
This server is deprecated.
Run:  uvicorn backend.main:app --reload --port 8080
Then open http://localhost:8080 and sign in as admin / admin
```
