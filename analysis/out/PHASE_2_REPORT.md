# Phase 2 report — execution mode of corpus dependencies (local)

Commit tag: `eval-freeze-1`. Script: `analysis/phase2_sync.py`. Output: `analysis/out/phase2_repo_sync.csv` (1338 rows).

## 2.1 Resolution rate
- Resolved edges: 90,863; unresolved arguments: 6,660; total: 97,523.
- Resolution rate: **0.9317** (matches paper: 90,863 resolved, 6,660 unresolved).

## 2.2 Repository-level prevalence
- Graph-bearing repositories: 1,338.
- Repositories with at least one synchronous target: 1,050 (**78.5%**, 95% CI [76.3%, 80.6%], bootstrap 2,000 resamples of repositories).
- Per-repository median share of synchronous edges: **1.0000** (95% CI [0.953, 1.000]).
- Overall (edge-weighted) synchronous share: **0.6117** (55,582 / 90,863 edges).

## 2.3 Name-collision sensitivity
- Edges whose target name is defined exactly once in the repository: 90,662 / 90,863 (99.8%).
- Synchronous share among those: **0.6120** (55,486 / 90,662).
- The 61.2% figure moves by 0.0003 when name collisions are excluded; the result is not sensitive to the name-resolution rule.

## 2.4 Pure vs blocking (coarse heuristic)
- Synchronous edges inspected: 55,582.
- Flagged as blocking (keyword match on function body or one level of callees for requests/urllib/psycopg2/pymongo/time.sleep/open()/DB session/engine/create_engine): 8,005 (**14.4%**).
- Implied non-blocking synchronous edges: **85.6%** — candidates that could become `async def`.
- **Manual validation required**: heuristic is keyword-based. A sample of 100 random synchronous targets is in `analysis/out/phase2_sync_sample_100.csv` for hand review (precision/recall of the heuristic to be reported).

## 2.5 Hubs
- Top hubs (from paper): get_db 24,014 edges / 529 repos; get_current_user 11,432 / 426; get_session 5,014 / 149; require_admin 3,030 / 149; require_permission 1,764 / 31. (Counts from graph extraction; yield-provider share per hub not recomputed here.)

## Caveats
- Blocking heuristic is coarse (keyword, no call-graph depth beyond one level). Manual validation pending.
- Repo-level prevalence CI resamples repositories (correct, per work order); edge-weighted share is not a repo-level estimate.
- The per-repo median sync share of 1.0 means many repos are entirely synchronous in their dependency targets, even though the edge-weighted share is 61%.