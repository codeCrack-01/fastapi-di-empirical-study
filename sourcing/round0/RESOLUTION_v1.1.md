# Round 0 resolution log

**Date:** 2026-12-04
**Input:** `handoff_raterB/B_proposals.md` (Rater B, 5 disagreements / 15 agrees)
**Output:** `round0/codebook_v1.md` v1.1, patched `coding_sheet_A.csv` rows 5/10/18

## B proposals

| # | Thread | B | Decision | Rationale |
|---:|---|---|---|---|
| 5 | `ghd:6616` | drop `+ scope` (or add `[life]`) | **Accept: drop `+ scope`** | Misplaced `Depends()` in a service-layer function; no lifetime/sharing question is raised. Keeping `scope` contradicted the `composition` exclude rule. |
| 9 | `ghd:6050` | check yield/cleanup involvement | **Keep `related=0`** | `Depends` is imported but never used; route takes only `Request`. CPU loop is in the byte-range generator. `BackgroundTask(file_buffer.close)` is file-handle cleanup, not a FastAPI dependency lifecycle issue. |
| 10 | `so:73563804` | keep label, fix `why` | **Accept note change** | Labels/flags correct. Note now names both sides: module-level singleton vs per-request `Depends(get_redis)`, pool/lifespan as lifetime fix, per-request churn as performance cost. |
| 11 | `ghd:13539` | verify `Depends`; if pure `Query()`, set 0 | **Keep `related=1, injection`** | The code uses `filters: Annotated[QueryModel, Depends()]` with `Query()` inside nested model fields. FastAPI's scalar-field rejection is dependency parameter wiring, i.e. `injection`. |
| 18 | `so:78506915` | re-evaluate `sync_async`; move exemplar | **Partial accept** | Keep `related=1, primary scope, [life]`. Drop `+ sync_async` and `[sync]`: the failure surfaces under concurrency, but the fix is session lifetime/sharing (`sessionmaker` per request, close after use), not event-loop blocking. `sync_async` exemplar removed from codebook. |

## Codebook changes (v1.0 → v1.1)

- **`scope`**: added tie-breaker with `performance` (lifetime/sharing vs. per-request overhead/churn). CSV column name made explicit.
- **`sync_async`**: exemplar removed — Round 0 has no clean instance. Exclude clarified: thread-safety/cross-request sharing is `scope`. First clean Round 1 instance becomes the exemplar.
- **`performance`**: tie-breaker points back to `scope`; exemplar note names pool/lifespan fix.
- **Flags §3**: table now names the actual CSV columns (`*_related`) and shorthand (`perf/sync/life/test`). Added consistency rule: `scope` secondary ⇒ `lifecycle_related=1` unless noted (same for perf/sync).
- **Settled ruling #5 (`so:78506915`)**: updated to `scope + [life], no sync_async`.
- **Provenance §7**: records Rater B's written review; disclosure paragraph updated.

## Round 0 state after v1.1

- 20 threads, 11 related / 9 unrelated.
- Primary: `scope` 4, `injection` 3, `composition` 2, `security` 2.
- `performance`: secondary only (1 thread, `so:73563804`).
- `sync_async`: **no primary, no secondary, no flag set on any related thread in Round 0**. The code has no exemplar; Round 1 must supply the first clean instance or the code stays provisional.
- `testing`: flag only; no related Round 0 thread.

## Hashes

- `round0/codebook_v1.md`: `1e077d558f613977de087a2f682d83612ddf2c7577b16fbabc440344c70baf3a`
- `coding_sheet_A.csv`: `76004d3a882b1ccf263e428167c47fba3f03df7ca9a5a6944d1456e595cfebdf`
- `coding_sheet_B.csv`: unchanged `c180659f71625e15f4db8342422b6e0232e1fe65e244d74ef5e0511841e6abc2`
- B packet codebook copy synced to the same v1.1.

## Human decision still required before Round 1

Pick and write down the kappa denominator: **(a)** treat `unrelated` as a 7th
category and report gate agreement separately (recommended), or **(b)** compute
κ only on threads both raters call related. Do this before seeing any Round 1
labels.
