# MANIFEST.md — experiment index (Phase 0)

Tagged commit: `eval-freeze-1` = `9b065d3` (overleaf repo); research repo state at freeze.

## Environment
- OS: Fedora 44, kernel 7.2.11-200.fc44.x86_64
- CPU: Intel Core Ultra 5 125U, 12 cores / 2 threads, 14 logical CPUs
- k6: v2.3.0 (linux/amd64)
- Python: 3.12 (venv via uv)
- Lock file: `lock_pip.txt` (36 packages)

## Uvicorn command line (from study_c1_4/runner.py)
```
taskset -c 0,2,4  python -m uvicorn <module> --host 127.0.0.1 --port <port> \
    --workers 1 --log-level warning --no-access-log
```
SERVER_CORES default 0,2,4; K6_CORES default 6; OFFLINE_CORES 1,3,5,7. Work order calls for server on cores 0,2,4 and k6 on core 6, core 7 for monitoring — matches defaults.

## Experiments

| ID | Name | Script | Output dir | Expected cells |
|---|---|---|---|---|
| G1 | Generator calibration | study_c1_4 (new) | results/G1/ | 4 rates x 3 reps x 2 routes = 24 |
| G2 | Host stability (canary) | study_c1_4 (new) | results/G2/ | 30 |
| E1 | ReviewGate strategy rerun | study_c1_4/runner.py | results/E1/ | 5 arms x 2 models x 4 rates x 12 reps = 480 |
| E2 | Provider-mode factorial | study_c1_4 (new) | results/E2/ | 3 constructs x 3 variants x 2 models? + baselines, 3 rates x 10 reps |
| E3 | ciiceronee mechanism | study_c1_4 (new) | results/E3/ | 2x2 + wrapper + limiter (3) arms, 3 rates |
| E4 | Replacement grid regen | study_c1_4 + patch scripts | results/E4/ | 4 apps x arms x 4 rate multiples x 5 reps |
| P2 | Corpus execution-mode analysis | analysis (local) | analysis/out/ | n/a (corpus-level) |
| P1 | Classifier & validation | analysis/* | analysis/out/ | n/a |

## CSV schema (all experiments)
cell_id, experiment, session, arm, model, rate, rep, seed, order, start_ts, p50, p95, p99, fidelity, dropped, error_rate, rss_mb, cpu_user, cpu_steal, k6_cpu, commit, box_id

## Raw data policy
Per Phase 0 rule 2: every per-run file under results/<EXPERIMENT>/<SESSION>/raw/, SHA-256 manifest, read-only, never delete/overwrite. No cloud instance destroyed until archive downloaded and checksums verified.