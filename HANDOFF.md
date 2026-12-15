# Handoff: current state and exact next steps

Last updated: 4 Dec 2026, after the RQ1 confound pass completed and passed its
baseline gate.
This file is the authoritative resume point. `scoped_plan/00_READ_ME.md` is the
locked design record, but its "what to run now" section is outdated.

## 1. Objective

Reframe the FastAPI DI study as a scoped three-pattern paper with hand-checked
prevalence and measured fix gains. The title stays **"Depends on What?"**.

- RQ1: What does a typical FastAPI dependency setup look like?
- RQ2: Which candidate patterns could hurt, and how common are they after hand
  checking?
- RQ3: What does each cost, and what does the fix gain?

Unifying sentence: **Dependencies hide where work runs and how often it runs.**
Each pattern is a mismatch between where work runs or how often it runs.

The three candidate patterns, and only these three:

1. A sync dependency on an async route.
2. A blocking call inside `async def`.
3. A heavy object built inside a per-request dependency.

## 2. What is finished

- Classifier repair: `extractor/verdict.py`, `extractor/models.py`, 19 boundary
  tests.
- Phase 0 freeze, transition matrix, 25-repo audit, reachability traversal,
  100-target sample and codebook.
- Static extraction over 2,179 repos, 125,833 production handlers: 58.9718%
  with zero collaborators, 3.1677% with any sync collaborator, 2.3787% async
  handlers with a sync collaborator. The archived edge baseline reproduces
  exactly: 55,582 / 90,863 sync edges = 61.1712%, 76,622 collaborator sites.
  The earlier 59.7 / 24.3 / 9.9 line was not reproducible from the v0.4/v0.5
  artifacts: 59.7378% is the test-inclusive zero share, and 24.3 / 9.9 match no
  archived denominator. Do not quote the old line.
- E1 ReviewGate-R rerun: 1,302 rows, 960 design cells, 5 drift references,
  337 retry rows.
- Chain depth result: 60/60 cells `ok`; sync depths 1,2,5,7 give 2,3,6,8 calls;
  async depths 2,7 give 1,3,8 calls. Randomized v2 has 65 cells, 10 reps per
  condition, fidelity 1.0, 5 drift references. Do not rerun on this laptop.
- Full detector sweep from `scoped_plan/tools/detect_p23.py`:
  - `analysis/out/p2_matches.csv`: 10,215 matches across 803 repos.
  - `analysis/out/p3_matches.csv`: 1,307 matches across 359 repos.
  - Pattern 2 families: file 5,269, db 3,523, subprocess 692, http 498,
    sleep 139, socket 63, lock 29, os 2.
  - Pattern 3 families: http 817, data 179, db 167, model 119, cloud 25.
- Pattern 1 enriched sample: 65 strong async-route candidates from the 100-row
  sample, and a 30-row blinded sheet at
  `scoped_plan/handcheck/pattern1_sheet_blinded.csv`.
- Benchmark folder at `scoped_plan/bench/` is standalone and smoke tested. All
  five versions boot and return the same JSON shape.
- **Pattern 2 lab run is complete and clean**: `scoped_results/p2.tsv`,
  90 rows, 0 errors, 0 dropped cells below 40 rps. See
  `scoped_results/README.md` for the table.
- **RQ2 sourcing pilot is complete**: 60 threads (20 Round 0, 40 Round 1),
  two raters. Round 1 primary-theme kappa is 0.955 [0.850, 1.000]; the gate
  kappa is 0.946; related-only kappa is 1.000. Frame precision is 25/60 =
  41.7% (Rater A). The full 300-thread sample is not coded. See
  `sourcing/round1/RQ2_SUMMARY.md`.

### RQ1 confound pass (validated 4 Dec 2026)

Run: `python3 analysis/rq1_confound_pass.py`, schema `rq1-confounds-1.0`,
seed 42. Outputs in `analysis/out/rq1_confounds/`. Report:
`analysis/out/rq1_confounds/README.md`.

- **Baseline gate passed.** `baseline_regression.json` and
  `baseline_regression_headline.json` both report `ok: true`. Lenient and strict
  resolution each resolve 100% of the 90,863 baseline edges. Reported baseline:
  125,833 handlers, 76,622 collaborator sites, 58.9718% zero collaborators,
  2.3787% async handlers with a sync collaborator, 61.1712% sync edges
  (55,582 / 90,863).
- **Archived v0.4 reconciliation.** The 59.7% zero share is
  76,910 / 128,746 = 59.7378% when test handlers are included; production-only
  is 58.9718% (74,206 / 125,833). The 16.0% async figure is direct lenient name
  resolution: 12,654 / 78,237 = 16.1739%, where a dependency counts as sync if
  any repo definition with that name is a sync function. The 9.9% figure is the
  same async numerator over all handlers, 12,654 / 125,833 = 10.0562%, close
  but not exact. The old 24.3% is the all-handler lenient share,
  31,190 / 125,833 = 24.7868%. The archived figure is **direct, not
  transitive**: direct strict exposure is 2.3787%, transitive chain exposure is
  8.5906% of async handlers at baseline and 17.4636% after router/app expansion.
- **Task 1 alias audit.** Type alias `X = Annotated[T, Depends(f)]`: 1,715
  definitions, 21,314 uses, 11,226 handlers. Aliased imports: `Depends` 2
  definitions / 2 uses / 2 handlers, `Security` 0 / 0 / 0, `Annotated` 3 / 0 /
  0. The old 6,012-affected / 0-detected mismatch was direct `Annotated[...]`
  uses already present in the baseline, not aliased imports. Alias-added
  dependency sites: 29,620 of 105,846 (27.98%); true alias-declared handlers:
  11,432 (9.09%). The 11,226 vs 11,635 difference is reconciled in
  `task1_alias_reconciliation.md`: 11,226 type-alias + 206 other-alias-only +
  203 direct `Annotated`/`Security`-only = 11,635 old summary. The corrected
  alias-declared union is 11,432. Top alias names: `CurrentUser` 3,087,
  `DbSession` 1,704, `SessionDep` 1,642, `DB` 1,007, `DbDep` 638. Blind sheet:
  `task1_blind_20_handlers.csv`, 20 handlers.
- **Task 2.** `calls_scanned` and `dependency_sites` are now separate:
  `APIRouter` 17,100 / 885, `include_router` 16,075 / 187, `FastAPI` 3,501 / 27,
  route decorators 3,826 / 4,009. `calls_scanned` is not a count of calls that
  carry dependencies.
- **Task 4.** `last_commit_year_median` uses `git log -1 --format=%cs` in
  `study_repos/corpus/<stem>`, not `manifest.pushed_at`. Both groups have median
  commit year 2026 and 0 missing commits.

| group | repos | handlers median [IQR] | prod files median [IQR] | tests | inline session/client | module singleton | app.state |
|---|---:|---:|---:|---:|---:|---:|---:|
| S1+S3 no native DI | 804 | 11 [24] | 30 [55] | 73.01% | 13.81% | 24.88% | 14.68% |
| S2 native DI | 1,368 | 32 [60] | 57 [101] | 86.40% | 25.15% | 49.56% | 20.18% |

  Stars median is 0 [1] in both groups. The 40-repo blind sheet has 81 evidence
  rows: 10 repos per production-file quartile, seed 42, signals
  `module_singleton` 48, `fallback_keyword` 25, `inline_constructor` 8. Full
  report: `task4_report.md`.
- **Task 6.** Baseline lenient and strict disagree on sync/async for only 28 of
  90,863 edges. The requested 50/50 hand sheet cannot be built without padding;
  `task6_edge_check_100.csv` contains all 28 disagreements plus 72 agreements
  (seed 42, blind), and the key is separate. `task6_baseline_disagreements.csv`
  lists all 28. Do not describe the sheet as 50 disagreements.
- **Final headline table.** `headline_before_after.csv` has one row per number
  with baseline, after aliases, after router/app, and after duplicate removal.
  Key baseline to after-router values: zero collaborators 58.9718% to 45.3323%;
  async direct sync 2.3787% to 10.2368%; sync dependency edges 61.1712% to
  59.0087%; async lenient name sync 16.1739% to 23.7369%; async transitive
  chain 8.5906% to 17.4636%; graph edges 90,863 to 110,665; collaborator sites
  76,622 to 110,175.
- **Expanded exposure (after alias and router/app).**

| Resolution | Async numerator / denominator | Share | All numerator / denominator | Share |
|---|---:|---:|---:|---:|
| Direct lenient name | 18,571 / 78,237 | 23.74% | 42,775 / 125,833 | 33.99% |
| Direct strict | 8,009 / 78,237 | 10.24% | 16,456 / 125,833 | 13.08% |
| Transitive strict | 13,663 / 78,237 | 17.46% | 29,049 / 125,833 | 23.09% |

  Direct strict is the handler-record or expansion flag. Direct lenient turns a
  dependency into sync if any repo definition with that name is sync. Transitive
  strict follows the dependency graph by target file, depth at most 12, and
  includes the direct step.
- **Why strict and lenient differ.** Of 42,588 async handlers with
  dependencies, 30,221 have at least one unresolved direct target; there are
  43,566 unresolved target sites versus 24,739 resolved. The strict-to-lenient
  gap is 10,629 handlers, and 10,617 (99.89%) of them have an unresolved target.
  Repo-wide name resolution, not a different definition of sync, explains the
  gap.
- **Blind chain sheet.** `transitive_blind_30.csv` has 20 async handlers
  flagged by transitive strict and 10 not flagged, seed 42, with handler source
  and extracted chain nodes; the key is `transitive_blind_30_key.json`. The
  final headline table has a one-sentence `definition` column per row.
- Human hand checking is still outstanding. The outputs are run-complete and
  result-validated, but reported precision still requires two independent raters
  and a third adjudicator.

### RQ2 thread pilot (sourcing, validated 4 Dec 2026)

The sourcing kit labels the practitioner-thread study RQ2. The three candidate
patterns remain the mechanism study feeding RQ3. Full report:
`sourcing/round1/RQ2_SUMMARY.md`.

- **Reliability (Round 1, n=40).** Primary theme, 7 categories with
  `unrelated`: **κ = 0.955**, 95% bootstrap CI [0.850, 1.000], observed
  agreement 39/40. Gate `related` 0/1: **κ = 0.946** [0.827, 1.000]. Both-related
  sensitivity (n=14): **κ = 1.000**. The only disagreement is `ghd:12090`
  (A `unrelated`, B `security`). Flag kappas: performance 0.655, sync/async
  1.000, lifecycle 0.844, testing 1.000, AST 0.867.
- **Frame precision.** 25 of 60 pilot threads are related (41.7%, Wilson
  [30.1, 54.3]); the Rater B sensitivity is 26/60 (43.3%). Most sampled threads
  are not about FastAPI dependency supply. Report this separately; theme shares
  use related threads only.
- **Theme coverage over 25 related threads (Rater A).** Composition 11/25
  (44.0%), scope/lifecycle 7/25 (28.0%), injection 7/25 (28.0%), security 4/25
  (16.0%), sync/async 3/25 (12.0%), performance 3/25 (12.0%), testing 1/25
  (4.0%).
- **5% rule.** The pilot is provisional and cannot decide the rule. Performance
  and sync/async are each 12% here, above 5%, so the branch that moves P1/P2 to
  an exploratory appendix is not triggered by the pilot. The full 300-thread
  sample decides it.
- **Outstanding.** The full 300-thread sample is drawn and frozen but not
  fetched or coded. Round 0 was codebook formation, not an independent
  reliability round.

## 3. Measured results

### Pattern 2: clean and usable

`scoped_results/p2.tsv`: 90 rows, 0 errors, host `localhost-live`, cores `2,4`
/ `6`, 20 s window, 50 ms delay, 100 MiB model (see metadata). `p2_block`
degrades at 20 r/s and saturates at 40 r/s. `p2_thread` and `p2_async` stay
flat near the 50 ms delay. Full table in `scoped_results/README.md`.

`p3_results/p2.tsv` is a separate run with a 50 MiB model and the same P2
shape. Do not mix it with `scoped_results/p2.tsv`.

### Pattern 3: inconclusive, parked

Files in `p3_results/`: `p3_pilot_low.tsv` (7 rows) and `p3_full.tsv` (60 rows,
0 errors). Same host/cores/window/delay as above, but a different model:
52,428,928 bytes, sha256
`1d16a6e85bc8ab01fe373def49ad86249bf2aab35713d7edce5fac4e2217c9a7`. Do not mix
`p3_results/` with `scoped_results/`.

| version | rate | p99 median [min, max] ms | achieved median | max dropped |
|---|---:|---:|---:|---:|
| `p3_per_request` | 80 | 9.1 [9.0, 9.3] | 80.05 | 0 |
| `p3_per_request` | 160 | 38.5 [16.8, 72.4] | 160.05 | 0 |
| `p3_per_request` | 320 | 10,001.0 [10,001.0, 10,001.1] (timeout) | 190.72 | 2,594 |
| `p3_startup` | 80 | 9.0 [8.8, 9.1] | 80.05 | 0 |
| `p3_startup` | 160 | 52.6 [13.4, 92.5] | 160.05 | 0 |
| `p3_startup` | 320 | 10,001.0 [10,001.0, 10,001.1] (timeout) | 190.68 | 2,606 |

Decision: **park P3**. Do not report the 160 r/s medians as a difference; the
ranges overlap heavily. Do not report 320 r/s as latency; it is k6 timeout
saturation. The two versions look like the same app at low load (9.1 vs 9.0 ms)
and at saturation (190.72 vs 190.68 r/s), so the manipulation may not have
worked. The handler also does no computation and no delay: it loads
`np.load(..., mmap_mode=None)` and returns `model.shape[0]`. `P2_DELAY_MS` is
not used in pattern 3. The 9 ms low-load p99 and 160 r/s saturation point do
not fit a 50 ms-delay story.

This is inconclusive, not negative. No redesign, no cache-disable run, no CPU
probe unless the user asks. P3 moves to next steps. Suggested paper sentence:

> A pilot benchmark of per-request object construction showed no measurable
> difference from startup construction in our setup (one host, one object
> size). We did not isolate the construction cost, so we do not draw a
> conclusion.

Discard `p3_results/p3.tsv` and `p3_results/p3_pilot.tsv` (old broken runs).
Keep `p3_pilot_low.tsv`, `p3_full.tsv`, and their `.meta.json` files.

## 4. Immediate next steps

P3 is parked. Do not run more P3 cells unless the user explicitly asks for a
redesign. The active path is:

0. **RQ2 full-sample coding.** The pilot is complete. Fetch and code the
   remaining 240 threads (300 total), then decide the 5% rule. Do not treat the
   pilot as final prevalence.
1. **RQ1 confound hand checks.** Use
   `analysis/out/rq1_confounds/task1_blind_20_handlers.csv` and
   `analysis/out/rq1_confounds/task6_edge_check_100.csv`. The task 6 sheet has
   all 28 genuine disagreements plus 72 agreements, not the requested 50
   disagreements; do not pad it.
2. **Professor sign-off.** Get answers to the four questions in
   `scoped_plan/04_professor_message.md`. Send the one-line P3 status: parked as
   inconclusive, not negative.
3. **Generate P2 and P3 hand-check sheets** from `analysis/out/p2_matches.csv`
   and `analysis/out/p3_matches.csv` (30 blinded rows each, with READMEs).
   Pattern 1 sheet already exists.
4. **Run human hand checks.** Two independent raters, written rules first, third
   adjudicates disagreements only. `UNCLEAR` counts against precision.
5. **Decide Overleaf target.** New project has no Git on a free account; old
   clone stays archive.
6. **Collect six practitioner sources** with real URL, date, status, and exact
   sentence. Keep in motivation, not methodology.

If a future agent is asked to revisit P3, first read `scoped_plan/bench/apps.py`.
The handler does only `np.load` and returns `size`; there is no sleep, no
computation, and `P2_DELAY_MS` is unused. That explains the 9 ms baseline and
the identical saturation ceiling.

## 6. Human work still outstanding

| Person | Task | Why |
|---|---|---|
| Professor | Answer the four questions in `scoped_plan/04_professor_message.md`: blocking list, heavy-object rule, rates, E1 caveat | These are definitions, not results. Measure after sign-off. |
| Two raters | Label 30 matches per pattern independently with `MATCH`, `NO MATCH`, `UNCLEAR`, one sentence, and the deciding line | Reported precision must come from humans. |
| Two raters | Code the full 300-thread RQ2 sample after the pilot; report kappa and Wilson intervals | The 60-thread pilot is not final prevalence. |
| Two raters | Check the RQ1 alias and resolution sheets (`task1_blind_20_handlers.csv`, `task6_edge_check_100.csv`) | The RQ1 outputs are validated mechanically; the sheets still need human review. |
| Third person | Adjudicate only disagreements after both sheets finish | Keeps final labels consistent without contaminating first passes. |
| Premium account owner | Enable Git on Overleaf project `6b1050e63eea6020fc51757c`, or move it into a premium account | The wrapper pushes through Git, which a free account refuses. |
| Source collector | Six practitioner sources, each with real URL, access date, status, and one exact sentence | Motivation needs evidence; never invent a quote. |
| Lab PC operator | No P3 rerun unless user asks. Keep lab access for any professor-requested follow-up. | P3 is parked; P2 is done. |
| Maintainer-facing engineer | Pick 10 to 15 high-severity rows from `analysis/out/p2_matches.csv`, file issues with file, line, and suggested fix, track replies | This is the path to impact outside the project. |

Pattern 2 and 3 blinded 30-row sheets still need generating from the full match
tables. Pattern 1's sheet is ready. Give every rater
`scoped_plan/01_pass_rules.md` first.

Estimated human time: about 15 minutes for the professor, seven to eight hours
per rater across 90 rows, a few hours for sources, one to two hours of lab
setup, and about two hours of measured runs.

## 7. Decisions already locked

- Three patterns only. Call them candidate patterns.
- Two new detectors as separate passes. Existing classifier untouched.
- Reported precision comes from human raters. Agent passes are diagnostics.
- Go/no-go check on Friday: precision below roughly 0.60, or no benchmark
  effect, drops that pattern to next steps and falls back to the conditions
  story.
- Keep E1 only with the extra `asyncio.Semaphore(8)` gate disclosed and
  controlled, or replace it with sync versus async inside S2.
- Cut from the main paper: capacity searches, thread-limit sweep as evidence,
  construct experiment, Dishka and middleware variants, and the 14% capacity
  gap claim. They move to appendix, limits, or next steps.
- Record provenance for new runs: thread limit, pool size, DB hash, endpoint,
  version, git commit, anyio/FastAPI versions, core pinning, config hash.
- Chain depth excludes the sync leaf. Depth D means D + 1 calls. Do not trim
  outliers.
- Informal grey literature goes in the motivation part of the introduction,
  not methodology. It becomes a method only with a stated query, inclusion
  rules, and independent coding.
- Keep `Security()` and `Annotated` condensed. Dishka and middleware are
  supporting evidence only.
- Target 10 pages plus about 2 pages of references. Do not push Overleaf.

## 8. Known provenance traps

- E1 live sync limiter was 8, not the stale 40 in `runner.py`. S2 also had an
  extra `asyncio.Semaphore(8)`, so S1 versus S2 is not a clean capacity
  comparison.
- E1 database: 36,864 bytes, hash
  `c67606048fb3ecbce53d3deb3d0b26685f98829b993c9048ce24c3fe9e4143bd`.
  Ladder and sweep database: 278,528 bytes, hash
  `3b514fba49d2ba31f50370ad82c1d7319b9043a635db408669244e833f4ab52f`.
  Do not mix them in one comparison.
- Earlier lab host for E1 was an i7-14700. This laptop is an Intel Core Ultra 5
  125U with 14 logical CPUs, powersave governor, and mixed frequencies.
  Identical smoke cells varied from 4 ms to 207 ms here.
- The limiter sweep used S1 only, limits 8, 16, 40, knees all near 550 to 575,
  and left the pool at 8. It is not main-paper evidence.
- The bench runner prints drift checks to console but does not write drift rows
  to the TSV. Keep console logs if drift needs reporting.

## 9. Overleaf state

- New target URL: `https://www.overleaf.com/project/6b1050e63eea6020fc51757c`.
- Old remote project ID: `6aa159d732d4c02bf4ced8f8`.
- Token is valid and 40 characters long. New project returns
  `fatal: remote error: no git access` because the free account has no Git.
- Old clone at `/home/zain_khan/overleaf/fastapi-di-paper/main.tex` stays an
  untouched archive.
- The MCP wrapper reads and writes hardcoded `main.tex` under `REPO_DIR` in
  `/home/zain_khan/MyFiles/backend_mcp/overleaf_mcp/.env`, compiles with
  `pdflatex`, commits, and pushes to `origin main`.
- If Git is enabled: change `REPO_DIR`, restart MCP, read before any write, and
  never push unless asked.

## 10. Open strategic question

The professor is dissatisfied with "complex calculations" that produce no
measurable impact, and the user said there is no audience for the paper. An
impact-first path was proposed but not adopted: ship the detector as a tool and
file real bug reports in other repositories, with the paper as the write-up.
Do not assume this is decided. Ask the user before spending time on it.

## 11. File map

- `HANDOFF.md`, `AGENTS.md`: resume points.
- `scoped_plan/00_READ_ME.md`: locked design packet.
- `scoped_plan/01_pass_rules.md`: write-first hand-check rules and go/no-go.
- `scoped_plan/02_detector_specs.md`: detector rules for patterns 2 and 3.
- `scoped_plan/03_benchmark_designs.md`: benchmark designs and analysis plan.
- `scoped_plan/04_professor_message.md`: forwardable email with four questions.
- `scoped_plan/handcheck/pattern1_sheet_blinded.csv`: 30-row rater sheet.
- `scoped_plan/tools/detect_p23.py`: two detector passes and sampling command.
- `analysis/out/p2_matches.csv`, `analysis/out/p3_matches.csv`: full match
  tables for the missing blinded sheets.
- `scoped_plan/bench/`: standalone apps, runner, model prep, host check,
  `LAB_RUNBOOK.md`, and `run_p3.sh` (safe driver; refuses empty/non-numeric
  rates). P3 is parked, so the driver is for future use only.
- `scoped_results/`: first lab run (P2 usable, old P3 bad), plus `README.md`.
- `p3_results/`: second lab run with 50 MiB model. `p3_full.tsv` and
  `p3_pilot_low.tsv` are clean but P3 is inconclusive and parked. Do not mix
  with `scoped_results/`.
- `glr/source_sheet.csv`, `glr/claim_sheet.csv`: still empty templates.
- `rerun_kit/chain_depth_kit/chain_depth/run_chain_depth.py`: patched runner.
- `chain_results/results_chain_depth_v2.tsv`: completed 65-cell run.

## 12. Revision audit outputs (14 Dec 2026)

Four provenance questions were answered without touching recorded outputs,
frozen files, or the classifier. Read this directory first if a claim about the
analyzer's misses or the v0.5 numbers comes up.

- `analysis/out/revision_audit/T1_provider_bodies.md`: the 302 L5 strict false
  negatives, one row per pair in `t1_missed_pairs.csv`, built from 13 distinct
  provider definitions read from their bodies. 259 of 302 (85.8%) are
  authentication or authorization checks; 95 remain and 79 of those are auth
  once Secure-Sleuths is removed. Reproducer: `t1_provider_bodies.py`.
- `analysis/out/revision_audit/T2_verify_jwt.md`: `verify_jwt` is
  `src/api/auth.py:211` in Secure-Sleuths. 60 routes reach it through a
  factory-returned closure. The analyzer stops at `provider_from_expr`, the
  `ast.Call` branch of `analysis/out/extractor_v2/v2_1_extract.py` (lines
  123-130): a local function callee is neither `class` nor `external`, so it
  falls to `dotted(expr)` and records an empty-name provider.
- `analysis/out/revision_audit/T3_manual_di_rule.md`: the seven conditions a
  line must meet to count as a manual wiring site, in code order, plus the only
  four sites that exist in `study_repos/corpus` (3 repos). A fifth does not
  exist. The `local_di_alias` kind is effectively unreachable, and cross-file
  classes are invisible because there is no import resolution.
- `analysis/out/revision_audit/T4_provenance.md`: which commit produced each
  v0.5 number. Two traps: `corpus/reports_v0.4/` is really a schema 0.2 /
  extractor 0.2.1 pass, and `extractor/config.py` still declares 0.2.1 while all
  v0.5 outputs declare 0.5.0. Also: the 2,179 input reports and the 3,584
  cloned repositories are untracked, so `corpus_labels_v0.5.csv` cannot be
  regenerated from a fresh clone.
- Numbers that are cited as the S2 figure but differ: 1371 (`summary.md`, repos
  with `Depends`), 1374 (`strategy_distribution.md`, branch a) and 1368 (the S2
  label). Only 1368 is the classifier output.

