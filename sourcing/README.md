# RQ2 sourcing kit — protocol v1.0 as amended on 2026-12-04

Status: frames rebuilt under the strict match rule, seed-42 sample redrawn
and hashed, 60-thread pilot kit prepared, 28 of 28 acceptance checks passing.
No person has coded a thread yet. The full 300-thread kit is deliberately
not prepared until the pilot is coded.

Protocol v1.0 frozen: **2026-12-03T18:26:20Z**. Amendments 1–5 dated
**2026-12-04**; the full text is in `AMENDMENTS.md`.
Redrawn sample (ID list) frozen: **2026-12-03T20:08:35Z**.
Seed: **42**. Raters: two people other than the author who prepared this kit
(Rater A, Rater B). Names: to be filled in.

Times are UTC unless a clock is named. Pakistan time is UTC+5.

## 1. What the amendments changed in this kit

| Amendment | Change made here |
|---|---|
| 1 — match rule | Frames rebuilt with the strict rule: 2,963 threads become 2,441. Sample redrawn with seed 42. First draw retired to `archive/first_draw_2026-12-03/`. A `related` column added to both coding sheets. |
| 2 — pilot size | Pilot is 60 threads, not 100. Round 0 is the first 20 (10 per source), Round 1 the next 40 (20 per source). The full sample stays at 300. |
| 3 — LLM pass | Described in section 7. Nothing from the pass is stored in this repository. |
| 4 — coverage, branches | Recorded in section 10, steps 1 and 2. Nothing is decided yet. |
| 5 — record dates | First-run dates in section 8. |

## 2. Decisions recorded before each hash

D1 to D4 were made before the v1.0 hash and applied again unchanged to the
rebuild. D5 was made before the redraw.

- **D1 — no General category.** `fastapi/fastapi` exposes only Questions,
  Show and tell, and Translations. `/discussions/categories/general` returns
  "There are no matching discussions" (checked 2026-12-03T18:07Z via GraphQL).
  The GitHub frame is therefore **Questions + Issues**, not Questions + General.
- **D2 — keyless Stack Exchange API, year-sliced.** `stackapps.com` (key
  registration) is unreachable from Pakistan and `data.stackexchange.com`
  returns 403 from this host. The public API itself is reachable, so the frame
  uses the keyless API (300 requests/day) with one slice per calendar year.
  This keeps every slice under the 2,500-row keyless pagination cap. Quota
  remaining after retrieval: 192/300. No key and no data dump were used.
- **D3 — GitHub discussions by category connection.** The protocol describes
  GraphQL search, but search caps at 1,000 results per query. The category
  connection enumerates all 5,896 Questions discussions directly, with no cap.
  Issues still use the REST search, sliced by month as written.
- **D4 — converted-issue duplicates.** Issues that still appear in `is:issue`
  search but have a title and body identical to a discussion already in the
  frame are dropped (fastapi converted them to discussions). Under the strict
  rule there are 517 such issues; under the v1.0 rule there were 633.
- **D5 — the rebuild reused the archived responses.** The frames were rebuilt
  from the raw API responses saved on 2026-12-03 (GitHub 18:17Z, Stack
  Overflow 18:26Z). Nothing was fetched again, so the rebuild used no API
  quota. The only network requests were the final-URL checks for the 52 issues
  left after the duplicate step. The frame therefore describes both sources as
  they stood on 2026-12-03, three days after the window closed. Edits and
  deletions after that date are not reflected. To refetch instead, delete
  `raw/github` and `raw/so` and rerun the two frame scripts; that would change
  the frame and the sample again.

## 3. Frame construction

Match rule (Amendment 1): the title or first post contains `Depends`
(case-sensitive), `Security(` (case-sensitive), `dependency_overrides`
(case-sensitive), or the phrase "dependency injection" (case-insensitive).
The words "dependency" and "dependencies" alone no longer qualify.

Window: 2019-01-01 to 2026-11-30. Exclusions: bots, bodies under 50
characters, non-English posts, duplicates, deleted posts. Score, accepted
answers, and reputation are **not** filters. These are unchanged from v1.0.

| Step | GitHub | Stack Overflow |
|---|---:|---:|
| Fetched | 5,896 discussions + 3,563 issues | 7,298 questions |
| In window | 5,893 discussions + 3,563 issues | 7,298 |
| Matched the rule | 1,062 + 569 | 1,327 |
| Excluded: bot, short body, or non-English | 0 | 0 |
| Excluded: duplicate of a discussion (D4) | 517 issues | 0 |
| **Eligible frame** | **1,114** (1,062 discussions + 52 issues) | **1,327** |
| **Total** | | **2,441** |

New N per source: **GitHub 1,114, Stack Overflow 1,327**. The v1.0 frame had
1,438 and 1,525 (2,963). The strict rule removes 522 threads, 17.6% of the
old frame.

Lower recall is accepted and must be said in the paper. A thread that
describes a dependency problem without one of the four tokens in its title or
first post is now outside the frame.

The frame is still a pool, not a theme count. How many frame threads are
actually about FastAPI dependencies is unknown until the pilot is coded; that
share is the frame precision (section 10). Non-English detection is
conservative (langdetect, top language at p >= 0.90, text >= 80 characters).
Raw API responses and every request are in `raw.tar.zst` and `build.log`.
Counts by step: `filter_log_github.csv`, `filter_log_so.csv`. A step with a
count of 0 does not appear in a filter log.

## 4. Sample and hash

- One draw per source: GitHub (discussions + issues) and Stack Overflow.
  150 each, `random.Random(42).sample`, population sorted by ID.
- `sample.csv` is interleaved by draw index, so the first 60 rows are exactly
  30 per source.
- The pilot is the first **30 per source** (`pilot=1`), 60 rows. `round` is 0
  for the first 10 per source (20 rows, the first 20 rows of the file) and 1
  for the next 20 per source (40 rows, rows 21 to 60).
- The full 300 IDs are drawn and frozen now; only the pilot is fetched. This
  keeps the pilot a true prefix of the final sample without preparing the full
  kit.

```
canonical IDs (source<TAB>thread_id, per-source draw order):
 a38618f21ff02ca9cd595251b6c4274e95b54f4661192f4a7264fc43e724c6fb
sample.csv:
 cd1ba72eccad8538a456671176c76146339db3097105c13225976996a088b330
```

The ID list was frozen at 2026-12-03T20:08:35Z. `sample.csv` was written
again at 20:16:03Z to add the `round` column. The ID list and its hash did
not change.

Frames: GitHub 1,114, Stack Overflow 1,327. Python 3.12.13.
**Rule: the sample is never redrawn or silently replaced.** If a thread is
unavailable, it is recorded in `pilot_manifest.json` and not replaced.

The redrawn sample shares 23 of its 300 threads with the retired first-draw
sample. Of the 100 first-draw threads that the LLM coded, 3 are in the new
pilot and 11 are in the new full sample (section 7).

## 5. Pilot kit

- `threads.jsonl` — 60 records: `thread_id`, `source`, `title`, `body`,
  `replies` (first five, usernames removed), `tags`, `date`,
  `fastapi_version`, `body_len`, `round`. Code blocks are kept.
- `coding_sheet_A.csv`, `coding_sheet_B.csv` — 60 rows each. `thread_id`,
  `round`, and `title` are filled. The rater columns are present and empty:
  `related`, `primary_theme`, `secondary_themes`, `performance_related`,
  `sync_async_related`, `lifecycle_related`, `testing_related`,
  `ast_expressible`, `notes`.
- Composition: 30 GitHub / 30 Stack Overflow. Round 0: 20 threads, 10 per
  source. Round 1: 40 threads, 20 per source. 52 threads have at least one
  reply; 4 state a FastAPI version; median body 2,289 characters.
- `related` follows Amendment 1: a thread is related if it is about how
  FastAPI supplies things to route handlers through dependencies. The rater
  enters 1 for related and 0 for unrelated. For an unrelated thread the other
  rater columns stay empty.

Blindness: no detector match, benchmark number, theme label, or per-thread
hint appears in `threads.jsonl` or either sheet. Author names are stripped
from the rater artifact; author IDs remain only in the internal frames, where
the three-author rule needs them.

**Hand-off.** Each rater receives `threads.jsonl` and their own
`coding_sheet_*.csv`.

## 6. Acceptance checks

`.venv/bin/python sourcing/scripts/check_kit.py` — **PASS**, 28 of 28 checks:

- sample regenerates identically from seed 42;
- `ids.txt` matches canonical draw order; both SHA-256 values current;
- no duplicate thread IDs or URLs; every sampled ID is in a frame;
- pilot is 60 rows, split 30/30; Round 0 is 10 + 10 and Round 1 is 20 + 20;
- `threads.jsonl` is complete, unique, in pilot order, and carries only blind
  fields; 60/60 have a body; `body_len` matches;
- both sheets have one blank row per pilot thread, in pilot order;
- filter logs carry the per-step counts; pilot manifest matches.

## 7. LLM pass on the first draw (Amendment 3)

Before any human coding, an LLM coded the retired first-draw pilot and
proposed a codebook. The author who ran it used it as a private reference. It
has not been given to either rater.

- Nothing from the pass is stored in this repository. The output, its hash
  list, and the record Amendment 3 asks for (model, run ID, date, output
  file) are kept together in a private folder outside the repository.
- The raters build their codebook from the Round 0 threads. The LLM codebook
  is compared with theirs only after Round 1.
- It is not human data. It is never reported as coding and produces no
  reported precision.
- The paper states that this pass happened before human coding and that the
  raters never saw it.

Amendment 3 says the record belongs in this README. It was moved out with the
files on 2026-12-04 so that this folder can be shared with the raters.

Late agreement check (Amendment 1). The first draw is kept for this purpose.
Only 3 of its 100 threads are in the new pilot and 11 are in the new full
sample, so a direct LLM-versus-human comparison on the same threads is small.

## 8. Provenance dates (first run)

The paper must state that the repository study and the first benchmarks were
exploratory and predate the freeze. These are the defensible dates. Each was
read from the files named.

| Stage | First run | Evidence |
|---|---|---|
| Extraction, earliest output (v0.2.0, 3 reports) | 2026-08-06 | `analysis_date` in `corpus/reports/` |
| Extraction, first full run (v0.2.1) | 2026-09-13 | `analysis_date` on 3,584 reports; all but 3 are dated 13 September or later |
| Repository filtering / reconstitution | 2026-09-13 | `corpus/logs/reconstitution_run_20260913_124816.log` |
| Extraction v0.3 (2,179 reports) | 2026-10-01 | `analysis_date`; first version with sync/async fields |
| Extraction v0.5 (2,179 reports, the version in use) | 2026-10-15 | `analysis_date` on all reports; file times 02:14 to 02:36 Pakistan time |
| P1 signal: sync/async classification in the extraction | 2026-10-01 | `is_async` and `is_sync` fields in v0.3 reports; absent from v0.2 reports |
| P1 enrichment: a sync dependency tied to an async route | 2026-12-02 18:03 Pakistan time | `scoped_plan/tools/enrich_pattern1.py` 18:02; `scoped_plan/handcheck/pattern1_sheet_blinded.csv` 13:03 UTC |
| P2 and P3 detectors (`detect_p23.py`) | 2026-12-02 22:52 Pakistan time | script 22:47; `p2_matches.csv` and `p3_matches.csv` 22:52 |
| Chain-depth benchmark | 2026-11-23 UTC | `chain_results/bench_run_20261123T164642Z-6736/`; runs continued on 24 November; `results_chain_depth_v2.tsv` written 2026-11-24 UTC |
| P2 benchmark | **2026-12-03** (author-confirmed) | 90 rows, 10 reps per cell, 0 errors. File time is 2026-12-04 01:05 Pakistan time. The host clock was ahead. No manifest was written. |
| First-draw sample | 2026-12-03 18:26:20 UTC | `archive/first_draw_2026-12-03/sample.sha256` |
| Redrawn sample | 2026-12-03 20:08:35 UTC | `sample.sha256` |

The sync/async fields were checked in a sample of about 200 reports per
version, not in every report.

Amendment 4: the P1 and P2 detectors and benchmarks ran before this plan was
frozen. The paper says so. The detector dates above support this. The P2
benchmark's file time is later than the v1.0 sample hash; its date rests on
the author's confirmation.

**P2 rerun: no.** The 90 rows are internally consistent (tight ranges, zero
drops below 40 rps, clean knee at the analytic 20 rps limit) and the date is
author-confirmed. A rerun needs the quiet lab host, and the host was not quiet
that night because the frame build used the network. If a manifest-backed
number is needed for camera-ready, rerun then with a timestamped manifest; do
not mix hosts.

## 9. Known limitation to fix before reporting prevalence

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

## 10. Next steps, in rater order

1. **Thread pilot: 60 threads.**
   - Round 0 (20 threads, 10 per source). Rater A codes them and writes
     definitions. Rater B reads the same 20 and proposes changes. They agree on
     a codebook with one example per code. Neither rater sees the LLM pass.
   - Round 1 (40 threads, 20 per source). Both raters code them
     independently. Report Cohen's kappa on `primary_theme` with its interval.
     The v1.0 target is >= 0.6. With 40 double-coded threads the interval is
     wide.
   - After Round 1, compare the raters' codebook with the LLM codebook.
   - Theme shares are computed over **related** threads only. The share of
     unrelated threads is reported separately as frame precision.
2. **Apply the section 8 rule, as amended.** A theme covers a related thread
   if it is the primary theme, a secondary theme, or the corresponding flag is
   set. Report the Wilson interval for every share. The pilot cannot decide
   the 5% rule: with 60 threads a theme at 5% rests on about 3 posts. Pilot
   results are reported as a pilot. The rule is decided on the full sample of
   300.
   - If performance and sync/async each cover under 5% of related threads,
     the P1 and P2 detectors and benchmarks move to an appendix labelled
     exploratory, and RQ3 shrinks to a short section.
   - If lifecycle covers at least 5%, can be written as an AST pattern, and
     has a feasible test, it becomes a candidate pitfall. If the test is not
     built in time, it is reported as reported-not-tested for this
     submission.
   - No branch is chosen yet.
3. **30 P2 matches**, hand-checked, after the thread pilot.
4. **Role sample**: 300 definitions, capped at 3 per repository, two raters,
   seed codebook with additions allowed, kappa reported. State that the capped
   sample is the estimand; weighted shares (repository definition count /
   sampled count) are a sensitivity check.
5. **P3 only if sourced.** Untouched until then.
6. **Full 300-thread kit** after the pilot is coded; the IDs are already
   frozen.

## 11. Validity and ethics

Questions undercount silent problems, and developers now ask assistants
instead of forums; report this. FastAPI changes over time, so record the
version when stated. Report prevalence by source as well as combined. Posts
are public; usernames are removed from the rater artifact and the paper will
paraphrase rather than quote. Stack Overflow content is CC BY-SA, so any quote
needs attribution. The agent's role is retrieval, cleaning, and formatting;
it assigns no themes. The one exception is the LLM pass described in section
7, which is withheld from the raters and is not reported as coding data.

## 12. Files and commands

| File | SHA-256 |
|---|---|
| `frame_github.csv` | `36f168f48463db89b8855e7e92c02089e375e8eb04ee0ead62a78c613787d8d2` |
| `frame_so.csv` | `c8e746abd500f5562ffe1232098f759c5c7d1e8affb1fe657c31143a9ae8a846` |
| `ids.txt` | `a38618f21ff02ca9cd595251b6c4274e95b54f4661192f4a7264fc43e724c6fb` |
| `sample.csv` | `cd1ba72eccad8538a456671176c76146339db3097105c13225976996a088b330` |
| `threads.jsonl` | `bfebad2ef55b23837ebcd00ff86d4b1a2f5480df061e1e2bfb75bf69d8d1a79a` |
| `coding_sheet_A.csv` = `coding_sheet_B.csv` | `c180659f71625e15f4db8342422b6e0232e1fe65e244d74ef5e0511841e6abc2` |
| `raw.tar.zst` | `8cbfb505373102324a813da07fce06a58c5c1e8a2e41243bc8a76742e7185459` |
| `archive/first_draw_2026-12-03/MANIFEST.sha256` | `5eddc06f94353d8ed2640d0da8f45c328fc92c5e394c270a9087ebfbe72d90d9` |

Rebuild, in this order:

```bash
set -a; . ./.env; set +a
.venv/bin/python sourcing/scripts/build_frame_github.py
.venv/bin/python sourcing/scripts/build_frame_so.py
.venv/bin/python sourcing/scripts/draw_sample.py
.venv/bin/python sourcing/scripts/fetch_pilot.py
.venv/bin/python sourcing/scripts/make_sheets.py
.venv/bin/python sourcing/scripts/check_kit.py
```

Rerunning the frame scripts reproduces the frame only while `raw/` holds the
2026-12-03 responses (D5). Network responses are cached under `raw/`, which
is not committed. Restore the archive with
`tar -C sourcing -xf raw.tar.zst`.
