# Runtime answer keys for unseen apps: counts

Counts only. Batch T results are not opened beyond these counts.
Protocol: `analysis/out/unseen/protocol.md` (sha256 `58b0e03a6d4f3b562e12ee8349e2180b5ba1ee51b1b6871d3ad844b6345b84f7`).

## Attempts and successes by cell

| Cell | Attempts | Successes | Success at attempt 1 | Success at attempt 2 |
|---|---:|---:|---:|---:|
| D2_g1 | 14 | 3 | 3 | 0 |
| D2_g2 | 22 | 3 | 3 | 0 |
| D2_g3 | 10 | 3 | 3 | 0 |
| D2_g4 | 10 | 3 | 3 | 0 |
| T_B0 | 41 | 8 | 6 | 2 |
| T_B1_9 | 45 | 8 | 8 | 0 |
| T_B10 | 43 | 8 | 7 | 1 |
| all | 185 | 36 | 33 | 3 |

## Failures by category and cell

| Cell | missing env/secret | DB/external service | missing system package | private/unavailable dep | Python version | other |
|---|---:|---:|---:|---:|---:|---:|
| D2_g1 | 0 | 1 | 0 | 0 | 0 | 10 |
| D2_g2 | 1 | 1 | 0 | 0 | 0 | 17 |
| D2_g3 | 0 | 0 | 0 | 0 | 0 | 7 |
| D2_g4 | 0 | 2 | 0 | 1 | 0 | 4 |
| T_B0 | 0 | 8 | 0 | 0 | 0 | 25 |
| T_B1_9 | 0 | 6 | 0 | 1 | 0 | 30 |
| T_B10 | 0 | 4 | 0 | 0 | 0 | 31 |

## Install success rate by star band (batch T)

| Band | Attempts | Installed | Install success rate | Successes | Underfilled |
|---|---:|---:|---:|---:|---|
| B0 | 41 | 18 | 43.90% | 8 | no |
| B1_9 | 45 | 20 | 44.44% | 8 | no |
| B10 | 43 | 20 | 46.51% | 8 | no |

## Repo size and stars: attempted versus succeeded

| Group | Repos | Median .py files | Median stars |
|---|---:|---:|---:|
| attempted | 185 | 125 | 1 |
| succeeded | 36 | 89 | 1 |

## Routes and provider pairs per batch

| Batch | Successes | Routes | Provider pairs |
|---|---:|---:|---:|
| D2 | 12 | 116 | 78 |
| T | 24 | 597 | 567 |

## Installed FastAPI versions

| Version | Successes |
|---|---:|
| 0.108.0 | 1 |
| 0.111.0 | 1 |
| 0.115.0 | 2 |
| 0.115.6 | 1 |
| 0.116.1 | 1 |
| 0.136.1 | 1 |
| 0.137.0 | 1 |
| 0.139.2 | 3 |
| 0.140.0 | 1 |
| 0.140.7 | 2 |
| 0.141.1 | 3 |
| 0.165.2 | 19 |

