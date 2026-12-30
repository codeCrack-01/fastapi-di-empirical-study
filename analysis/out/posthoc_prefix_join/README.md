# Post-hoc prefix join for the analyzer

This is a documented post-hoc correction. It reads the frozen analyzer route records and the per-endpoint prefix diagnosis, joins the missing `APIRouter`/`include_router` prefix chains onto the analyzer records for the 456 pair-bearing unmatched endpoints, re-matches runtime endpoints by path and methods, and recomputes recovery. No frozen analyzer output, extractor file, application source, or existing comparison output was modified.

## What was changed

- Reused the existing analyzer provider records unchanged.
- Mapped 456 previously unmatched pair-bearing endpoints to 456 existing analyzer route records; joined paths in `prefix_join_route_mapping.csv`.
- Kept an original analyzer path only where it was already a matched runtime path (needed for duplicate mounts such as watchTower's direct and `/api/v1` routes).
- Wrote corrected analyzer route copies under `analyzer/`.

## New recovery totals

- Runtime endpoints: 1,961; runtime pairs: **1,411**.
- Matched-route pairs after join: **1,411 / 1,411** (the 677 previously skipped pairs are now all on matched endpoints).
- Exact TP: **938 / 1,411 = 66.48%** (396 original + 542 from the 677 newly attempted pairs).
- Name-only TP: **1,022 / 1,411 = 72.43%** (480 original + 542 newly attempted; no additional name-only-only matches among the 677).
- Newly attempted 677 pairs: **542 exact (80.06%)**, **135 still unresolved**.
- Remaining exact resolution failures in the full benchmark: **473** (338 original matched-route failures + 135 new). Name-only failures: **389**.

Per-application results: `recovery_per_app.csv`. Pooled totals: `recovery_pooled.csv`. Machine summary: `summary.json`.

The headline recovery rate is therefore **66.48% exact** and **72.43% name-only**, not 28.07%; the 677 previously skipped pairs are no longer dropped, and not all of them resolve.
