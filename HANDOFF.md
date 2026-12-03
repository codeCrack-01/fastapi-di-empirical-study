# Handoff: current state and exact next steps

Last updated: 3 Dec 2026, after the lab results arrived in `scoped_results/`.
This file is the authoritative resume point. `scoped_plan/00_READ_ME.md` is the
locked design record, but its "what to run now" section is outdated: the
benchmark now exists and pattern 2 has been measured.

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
- Static extraction over 2,179 repos, 125,833 handlers: 59.7% with zero
  collaborators, 24.3% with a sync collaborator, 9.9% with an async handler and
  sync dependency.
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

## 3. What just arrived, and what it means

The user copied lab results into `scoped_results/` with these provenance values
in every `.meta.json`:

- host `localhost-live`, server cores `2,4`, k6 core `6`
- Python 3.15.0, endpoint `/work`, delay 50 ms
- window 20,000 ms, warmup 5,000 ms, cooldown 5,000 ms
- model 104,857,728 bytes, sha256
  `64d8bf6e68b576273294d96463bd0d7b9fdeee520524ed0bcf7d2931a683aea5`

Note the model is 100 MiB, not the 50 MB that was discussed earlier. Report the
actual bytes and hash from the metadata. Do not write "50 MB" in the paper.

### Pattern 2 result, usable

`p2_block` degrades as the blocking call occupies the event loop. `p2_thread`
and `p2_async` stay flat near the 50 ms delay. Full medians and ranges are in
`scoped_results/README.md`. This is a real effect on this host.

### Pattern 3 pilot, saturated and unusable as a knee

`p3_pilot.tsv` has 20 rows: 4 reps each at 200, 400, 600, 900, 1200 rps. Every
cell is overloaded. p99 sits at about 10,001 ms, which is the k6 10-second
timeout in `scoped_plan/bench/harness.js`, not a latency measurement. Achieved
rates are far below offered and `dropped_iterations` is large. At 1200 rps the
summary reports p99 = 0 because no requests completed inside the window. Do not
interpret any of these numbers as evidence of cost or as a knee.

Cause: `apps.py` loads a 100 MiB array on every request in `p3_per_request`.
The pilot started far above the capacity of two pinned server cores.

### `p3.tsv`, corrupt, discard

`scoped_results/p3.tsv` has 186 lines but no valid measurements. 93 rows are
k6 errors saying "the iteration rate must be more than 0", caused by an unset
`KNEE` placeholder in the runbook reaching `--rate 0`. The other 93 lines are
malformed because the error text contains a tab, which split each row into a
second line starting with `2,4	6	20000...`. Do not repair this file. Run into a
fresh file named `p3_full.tsv`.

## 4. Immediate next step: low-rate pattern 3 pilot

A human must run this on the same lab PC, with nothing else on the pinned cores.
Do not run it on this laptop.

```bash
cd bench   # the lab PC copy
export PYTHON="$PWD/.venv/bin/python"
export SERVER_CORES=2,4 K6_CORES=6 K6_PATH=/usr/bin/k6
export BENCH_WARMUP_MS=5000 BENCH_WINDOW_MS=20000 BENCH_COOLDOWN_MS=5000
export P3_MODEL_PATH="$PWD/model.npy"

for r in 5 10 20 40 80 120 160; do
  echo "pilot $r"
  "$PYTHON" run.py --version p3_per_request --rate "$r" --reps 1 \
    --drift-every 0 --out results/p3_pilot_low.tsv
done
```

If 5 rps also times out, stop and check the model load time and the host. Do not
raise the rate.

Knee rule: the lowest rate where p99 crosses 50 ms, or where achieved rate falls
more than 2% below offered. Send `results/p3_pilot_low.tsv` back, then compute
the knee and give the user three literal integers.

## 5. After the knee: full pattern 3 run

Use literal numbers. Never leave `KNEE` as a shell variable.

```bash
for v in p3_per_request p3_startup; do
  for r in <BELOW> <AT> <ABOVE>; do
    "$PYTHON" run.py --version "$v" --rate "$r" --reps 10 \
      --drift-every 10 --out results/p3_full.tsv
  done
done
```

Guard any reused runbook block with this before arithmetic:

```bash
set -u
case "${KNEE:-}" in ''|*[!0-9]*) echo "set KNEE to an integer from the pilot"; exit 1 ;; esac
```

Both versions are `async def` routes with `def` dependencies, so the thread hop
is held constant and only construction frequency changes. That is the pattern 3
comparison in the paper.

## 6. Human work still outstanding

| Person | Task | Why |
|---|---|---|
| Professor | Answer the four questions in `scoped_plan/04_professor_message.md`: blocking list, heavy-object rule, rates, E1 caveat | These are definitions, not results. Measure after sign-off. |
| Two raters | Label 30 matches per pattern independently with `MATCH`, `NO MATCH`, `UNCLEAR`, one sentence, and the deciding line | Reported precision must come from humans. |
| Third person | Adjudicate only disagreements after both sheets finish | Keeps final labels consistent without contaminating first passes. |
| Premium account owner | Enable Git on Overleaf project `6b1050e63eea6020fc51757c`, or move it into a premium account | The wrapper pushes through Git, which a free account refuses. |
| Source collector | Six practitioner sources, each with real URL, access date, status, and one exact sentence | Motivation needs evidence; never invent a quote. |
| Lab PC operator | Run the low pilot, then the full run after the knee | p99 needs a quiet host with pinned cores. |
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
  `LAB_RUNBOOK.md`. Note the runbook still contains the high-rate pilot and
  the unguarded `KNEE` block. Use section 4 and 5 of this file instead.
- `scoped_results/`: lab data plus `README.md` inventory.
- `glr/source_sheet.csv`, `glr/claim_sheet.csv`: still empty templates.
- `rerun_kit/chain_depth_kit/chain_depth/run_chain_depth.py`: patched runner.
- `chain_results/results_chain_depth_v2.tsv`: completed 65-cell run.
