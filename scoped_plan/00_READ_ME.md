# Scoped plan — work packet

Status: Wed 2 Dec 2026, evening (PKT). This is the working packet for the
three-pattern paper. It replaces the capacity-search plan.

Newest state: see `../HANDOFF.md` and `../scoped_results/README.md` at the
repository root. The "what to run now" section below predates the lab results.

## Locked decisions

- Title stays: **“Depends on What?”**
- Three candidate patterns, not a catalog.
- RQ1: What does a typical FastAPI dependency setup look like?
- RQ2: Which patterns could hurt, and how common are they after hand-checking?
- RQ3: What does each cost, and what does the fix gain?
- Unifying sentence: **Dependencies hide where work runs and how often it runs.**
  Each pattern is a mismatch between the work and the place or frequency it is
  run at.
- Keep the E1 comparison only with the extra gate disclosed, or compare sync
  with async inside S2. Do not present the old S1-vs-S2 gap as a clean capacity
  effect.
- Cut from the main paper: capacity searches, thread-limit sweep as evidence,
  construct comparison, Dishka and middleware variants. They go to an appendix
  or limits.

## What is already done

### E1 thread-limit check (10-minute item)

I imported each generated E1 app and read the live AnyIO limiter inside the
lifespan:

| App | Live limiter |
|---|---:|
| `s1_direct/sync` | 8 |
| `s2_depends/sync` | 8 |
| `s2_depends/async` | 40 |

So the generated sync apps really did set the limiter to 8. The
`anyio_threadpool_size: 40` field in `runner.py` is a stale constant, not what
the sync apps used. Report the live value, and fix the metadata field before
any new run. The async arms kept AnyIO’s default 40, but they do not dispatch
sync handlers through it.

This resolves the provenance conflict. The paper can say: “The generated sync
apps set the AnyIO limiter to 8 at startup; an older runner field recorded 40
and is superseded by the app-level setting.”

### Pattern 1 hand-check sheet

`scoped_plan/handcheck/pattern1_sheet_blinded.csv` has 30 candidates. Each row
names the sync dependency, the file, the route file and line, and the
dependency snippet. The route async flag is hidden from raters; it is in the
unblinded file for our checks.

The 100-row source sample produced 65 strong candidates where the dependency is
used by an async, route-like function, and 66 when the route decorator is not
required. That is enough for 30.

### Chain-depth runner

`rerun_kit/chain_depth_kit/chain_depth/run_chain_depth.py` now accepts
`--sync-depths`, `--sync-rates`, `--async-depths`, and `--async-rates`, and
writes a `.meta.json` beside the TSV with host, cores, versions, config, git
commit, and database hash. The existing 65-cell randomized v2 run is complete:
10 repetitions per condition, fidelity 1.0, drift references included.

Do **not** rerun it on this laptop and mix hosts. The v2 run is the randomized
run the paper needs. The only missing depth in that run is 3. If a full
1,2,3,5,7 curve is required, run the expanded 75-cell version on the same quiet
machine as the original and report host and date. Otherwise report 1,2,5,7 and
state that 3 was not run.

## What to hand check now

1. Give both raters `scoped_plan/01_pass_rules.md` and
   `scoped_plan/handcheck/pattern1_sheet_blinded.csv`.
2. They work independently. No discussion until both sheets are complete.
3. Each row gets `MATCH`, `NO MATCH`, or `UNCLEAR`, plus one sentence and the
   line that decides it.
4. Third person adjudicates only the disagreements.
5. Do not edit the code or the extractor while checking.

Budget: about 2.5 hours for 30 rows with two people.

## What to run now

Nothing on the pinned cores until the benchmark apps are ready. The chain-depth
run is already done. The next compute is the two benchmark apps, and those need
the definitions below confirmed first.

When the benchmark apps exist, run one cell at a time with nothing else on the
pinned cores, record the `.meta.json`, and stop if fidelity falls below 0.98 at
a rate that is supposed to be below capacity.

## What I need from the professor

1. Confirm or edit the three definitions and pass rules in
   `scoped_plan/01_pass_rules.md`.
2. Send the plain-language detector brief, or approve the draft in
   `scoped_plan/02_detector_specs.md`.
3. Confirm the benchmark designs in `scoped_plan/03_benchmark_designs.md`,
   especially the heavy object for pattern 3 and the three rates for each
   pattern.
4. Confirm that the E1 comparison may stay with the gate disclosed, rather than
   moving entirely to an appendix.

## What I need to switch the Overleaf paper

The Overleaf tool is a local wrapper around one Git clone. It reads and writes
`main.tex` in `REPO_DIR` and pushes to `origin main`.

Send one of these:

- **Option A:** the new project’s Git URL
  (`https://git.overleaf.com/<project-id>`) and an Overleaf Git token with write
  access; or
- **Option B:** clone the new project yourself to a new folder and send me the
  path. No token needed if the clone already authenticates.

Also confirm:

- the main file is named `main.tex` (the wrapper hardcodes that name);
- the bibliography file name, if any;
- the project compiles with `pdflatex` (the wrapper uses that);
- the switch should replace the current paper as the active target, while the
  current clone stays untouched as an archive.

I will change `REPO_DIR` in
`/home/zain_khan/MyFiles/backend_mcp/overleaf_mcp/.env`, restart the MCP server,
and verify with a read before any write. I will not push until you ask.

## Immediate next actions on my side

1. Implement the two detectors from the approved brief and produce 30-row
   blinded sheets for patterns 2 and 3.
2. Build the two benchmark apps with identical responses between versions.
3. Run a pilot to choose the three rates per pattern, then the 10-repetition
   runs.
4. Rewrite the paper around RQ1/RQ2/RQ3 only after the numbers exist.
