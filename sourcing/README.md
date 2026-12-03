# RQ2 sourcing kit — protocol v1.0, sections 3–5

Status: frames built, seed-42 sample drawn and hashed, 100-thread pilot kit
prepared, acceptance checks passing. No theme has been assigned. The full
300-thread kit is deliberately not prepared until the pilot is coded.

Frozen: **2026-12-03T18:26:20Z** (the moment `sample.sha256` was written).
Seed: **42**. Raters: _to be filled_ (Rater A, Rater B).

## 1. Decisions recorded before the hash

Made before the sample list existed; none changes after the hash.

- **A1 — no General category.** `fastapi/fastapi` exposes only Questions,
  Show and tell, and Translations. `/discussions/categories/general` returns
  "There are no matching discussions" (checked 2026-12-03T18:07Z via GraphQL).
  The GitHub frame is therefore **Questions + Issues**, not Questions + General.
- **A2 — keyless Stack Exchange API, year-sliced.** `stackapps.com` (key
  registration) is unreachable from Pakistan and `data.stackexchange.com`
  returns 403 from this host. The public API itself is reachable, so the frame
  uses the keyless API (300 requests/day) with one slice per calendar year.
  This keeps every slice under the 2,500-row keyless pagination cap. Quota
  remaining after retrieval: 192/300. No key and no data dump were used.
- **A3 — GitHub discussions by category connection.** The protocol describes
  GraphQL search, but search caps at 1,000 results per query. The category
  connection enumerates all 5,896 Questions discussions directly, with no cap.
  Issues still use the REST search, sliced by month as written.
- **A4 — converted-issue duplicates.** 633 issues that still appear in
  `is:issue` search have a title+body identical to a discussion already in the
  frame (fastapi converted them). They are dropped as duplicates, which is
  equivalent to the final-URL rule.

## 2. What this step does and does not do

It builds the sampling frame, draws the sample, and formats the pilot threads
for two raters. It does **not** assign themes, rank threads, or read any
detector or benchmark output. The coding sheets are blank.

## 3. Frame construction

Match rule: case-insensitive `\bDepends\b|\bdependenc(y|ies)\b` on the title
or first post. Window: 2019-01-01 to 2026-11-30. Exclusions: bots, bodies under
50 characters, non-English posts, duplicates, deleted posts. Score, accepted
answers, and reputation are **not** filters.

| Step | GitHub | Stack Overflow |
|---|---:|---:|
| Fetched | 5,896 discussions + 3,563 issues | 7,298 questions |
| In window | 5,893 discussions + 3,563 issues | 7,298 |
| Matched the rule | 1,358 + 716 | 1,527 |
| Excluded: bot | 0 | 1 |
| Excluded: short body | 2 + 1 | 0 |
| Excluded: non-English | 0 | 1 |
| Excluded: duplicate | 633 (converted issues) | 0 |
| **Eligible frame** | **1,438** (1,356 discussions + 82 issues) | **1,525** |
| **Total** | | **2,963** |

The regex is intentionally loose; it produces a candidate pool, not a theme
count. Non-English detection is conservative (langdetect, top language at
p >= 0.90, text >= 80 characters) and every exclusion is logged. Raw API
responses and every request are in `raw.tar.zst` and `build.log`.

Counts by step: `filter_log_github.csv`, `filter_log_so.csv`.

## 4. Sample and hash

- One platform-level draw per source: GitHub (discussions + issues) and Stack
  Overflow. 150 each, `random.Random(42).sample`, population sorted by ID.
- `sample.csv` is interleaved by draw index, so the first 100 rows are exactly
  50 per platform.
- The pilot is the first **50 per platform** (`pilot=1`), 100 rows.
- The full 300 IDs are drawn and frozen now; only the pilot is fetched. This
  keeps the pilot a true prefix of the final sample without preparing the full
  kit.

```
canonical IDs (source<TAB>thread_id, per-source draw order):
80406588390dfa36fa1af926585836b08bfa6ea2c6cb8dfad99dd84cdbe2d439
sample.csv:
b3a81da276cdc753ded4f2ab47d3e8e3cd4ffcabf09e9b46755036e02a5279ba
```

Frames: GitHub 1,438, Stack Overflow 1,525. Python 3.12.13.
**Rule: the sample is never redrawn or silently replaced.** If a thread is
unavailable, it is recorded in `pilot_manifest.json` and not replaced.

## 5. Pilot kit

- `threads.jsonl` — 100 records: `thread_id`, `source`, `title`, `body`,
  `replies` (first five, usernames removed), `tags`, `date`,
  `fastapi_version`, `body_len`. Code blocks are kept.
- `coding_sheet_A.csv`, `coding_sheet_B.csv` — 100 rows each, rater columns
  present and empty: `primary_theme`, `secondary_themes`,
  `performance_related`, `sync_async_related`, `lifecycle_related`,
  `testing_related`, `ast_expressible`, `notes`.
- Composition: 50 GitHub / 50 Stack Overflow; 86 threads have at least one
  reply; 18 state a FastAPI version; median body 2,539 characters.

Blindness: no detector match, benchmark number, theme label, or per-thread
hint appears in `threads.jsonl` or either sheet. Author names are stripped
from the rater artifact; author IDs remain only in the internal frames, where
the three-author rule needs them.

## 6. Acceptance checks

`python sourcing/scripts/check_kit.py` — **PASS**, all checks:

- sample regenerates identically from seed 42;
- `ids.txt` matches canonical draw order; both SHA-256 values current;
- no duplicate thread IDs or URLs; every sampled ID is in a frame;
- pilot is 100 rows, split 50/50;
- `threads.jsonl` is complete, unique, in pilot order, and carries only blind
  fields; 100/100 have a body; `body_len` matches;
- both sheets have one blank row per pilot thread, in pilot order;
- filter logs carry the per-step counts.

## 7. Provenance dates (first run)

The paper must state that the repository study and the first benchmarks were
exploratory and predate the freeze. These are the defensible dates.

| Stage | Date | Evidence |
|---|---|---|
| Repository filtering / reconstitution | 2026-09-13 | `corpus/logs/reconstitution_run_20260913_124816.log` |
| Extraction v0.5 (2,179 reports) | 2026-10-15 | `analysis_date` on all reports; report mtimes 02:15–02:20 +0500 |
| P1 enrichment | 2026-12-02 18:03 | `pattern1_sheet_blinded.csv` mtime |
| P1/P2/P3 detectors | 2026-12-02 22:47 | `detect_p23.py` mtime; match tables 22:52 |
| Chain-depth benchmark | 2026-11-23/24 UTC runs; aggregate 2026-11-25 | `chain_results/bench_run_*/manifest.json`, `results_chain_depth_v2.tsv` |
| P2 benchmark | **2026-12-03** (author-confirmed) | 90 rows, 10 reps/cell, 0 errors. Filesystem mtime is 2026-12-04 01:05 +0500 — the host clock was ahead. No manifest was written. |
| Sourcing frame | 2026-12-03 18:17Z GitHub / 18:26Z SO | `build.log`, `filter_log_*.csv` |
| Sample + hash (freeze) | 2026-12-03 18:26:20Z | `sample.sha256` |

**P2 rerun: no.** The 90 rows are internally consistent (tight ranges, zero
drops below 40 rps, clean knee at the analytic 20 rps limit) and the date is
author-confirmed. A rerun needs the quiet lab host, and the host was not quiet
tonight because the frame build used the network. If a manifest-backed number
is needed for camera-ready, rerun then with a timestamped manifest; do not mix
hosts.

## 8. Known limitation to fix before reporting prevalence

The requested primary denominator — affected handlers divided by async
handlers — is not yet computable from the current outputs:

- `p2_matches.csv`: 10,215 matches, but 6,903 (67.6%) have
  `reachable_from = unknown`; only 2,219 distinct repo–handler pairs are
  attributable. `p3_matches.csv` has 0 unknown (911 pairs).
- `phase2_route_reachability.csv` counts 115,546 handlers across 2,174
  repositories but discards handler async-ness, so no async-handler
  denominator exists.

After the thread pilot, the 30-match P2 check needs a small extension: record
handler async-ness and attribute helper matches through the dependency graph.
Until then, report affected attributable handlers / async handlers, the
attribution rate, and a sensitivity bound for unattributed matches.

Not used as prevalence: "repositories with at least one match" (803 of 2,179,
unvalidated). Repositories are secondary; edges only for hubs.

## 9. Next steps, in rater order

1. **Thread pilot.** Round 0: Rater A codes the first 40 and writes
   definitions; Rater B reads the same 40 and proposes changes; agree on a
   codebook with one example per code. Round 1: both code the next 60
   independently; Cohen's kappa on `primary_theme`, target >= 0.6.
2. **Apply the section 8 rule.** Pilot threshold is provisional (5 of 100;
   full 15 of 300), plus three authors, AST-expressible, and testable within
   two days. No pitfall is selected yet.
3. **30 P2 matches**, hand-checked, after the thread pilot.
4. **Role sample**: 300 definitions, capped at 3 per repository, two raters,
   seed codebook with additions allowed, kappa reported. State that the capped
   sample is the estimand; weighted shares (repository definition count /
   sampled count) are a sensitivity check.
5. **P3 only if sourced.** Untouched until then.
6. **Full 300-thread kit** after the pilot is coded; the IDs are already
   frozen.

## 10. Validity and ethics

Questions undercount silent problems, and developers now ask assistants
instead of forums; report this. FastAPI changes over time, so record the
version when stated. Report prevalence by source as well as combined. Posts
are public; usernames are removed from the rater artifact and the paper will
paraphrase rather than quote. Stack Overflow content is CC BY-SA, so any quote
needs attribution. The agent's role is retrieval, cleaning, and formatting;
it assigns no themes.

## 11. Files and commands

| File | SHA-256 |
|---|---|
| `frame_github.csv` | `f36db6fef9c40f0b41213d3006c41846367237212ed7f915a93fdfdab7a546f3` |
| `frame_so.csv` | `f1e062429293961b53eaa5577abc4d78d2e1dba03dd77db44c50fc48eb813e6e` |
| `threads.jsonl` | `c78141a655ccdc9ec88262212ba64d49183ffcacddb9126175920685d847ae05` |
| `coding_sheet_A.csv` = `coding_sheet_B.csv` | `52f7d10cacf929147639664b8033cdc8ae310b02bc609e3062651fedd08400fe` |
| `raw.tar.zst` | `a2ee25465a9e28ac60475989aecb865a1aa606af5d067217bbd8cd3c95e5a3b7` |

Rebuild:

```bash
set -a; . ./.env; set +a
.venv/bin/python sourcing/scripts/build_frame_github.py
.venv/bin/python sourcing/scripts/build_frame_so.py
.venv/bin/python sourcing/scripts/draw_sample.py
.venv/bin/python sourcing/scripts/fetch_pilot.py
.venv/bin/python sourcing/scripts/make_sheets.py
.venv/bin/python sourcing/scripts/check_kit.py
```

All network responses are cached under `raw/`; delete it to refetch. The
archive is restored with `tar -C sourcing -xf raw.tar.zst`.
