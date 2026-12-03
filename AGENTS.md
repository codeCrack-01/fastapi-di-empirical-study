# Start here

This repository holds a software engineering study of FastAPI dependency
injection. The active paper is a scoped, three-pattern study called
**"Depends on What?"**.

If you are a new agent or a new human collaborator, read these files in this
order before changing anything:

1. `HANDOFF.md` in this directory. It has the current state, the exact next
   commands, the blockers, and the list of things not to do.
2. `scoped_plan/00_READ_ME.md`. It is the locked design record for the study.
3. `scoped_plan/01_pass_rules.md`. Rules were written before any hand checking.
4. `scoped_plan/02_detector_specs.md` and `scoped_plan/03_benchmark_designs.md`.
5. `scoped_results/README.md`. It explains which measured files are usable and
   which one is corrupt.

## The study in one paragraph

RQ1 describes a typical FastAPI dependency setup. RQ2 asks which three candidate
patterns could hurt and how common they are after hand checking. RQ3 asks what
each costs and what the fix gains. The three patterns are: a sync dependency on
an async route; a blocking call inside `async def`; and a heavy object built
inside a per-request dependency. The unifying claim is that dependencies hide
where work runs and how often it runs.

## Hard rules that apply to every session

- Call the three items **candidate patterns**, never a catalog.
- Do not edit the existing extractor classifier. The two new detectors are
  separate passes in `scoped_plan/tools/detect_p23.py`.
- Only human raters produce reported precision. An agent pass is a diagnostic.
- Two raters work independently, then a third person adjudicates only the
  disagreements. `UNCLEAR` counts against precision.
- Do not trim latency outliers. Report raw medians and full ranges.
- Chain depth excludes the sync leaf, so depth D means D + 1 calls.
- Run p99 work only on the quiet lab host. Never mix hosts in a comparison.
- Do not push to Overleaf unless the user asks.
- Keep practitioner reports in motivation, never as a standalone RQ. Never
  invent a quote.
- Do not use these words in paper prose: `callibrate`, `corroborate`, `adapt`,
  `corpus`, `candidate rule`, `arm`.
- Keep the old Overleaf clone as an archive until the user chooses a new target.

## Where the current work sits

Pattern 2 lab results are complete and clean in `scoped_results/p2.tsv`.
Pattern 3 is not complete. Its pilot used rates far above capacity, and
`scoped_results/p3.tsv` is corrupt. The immediate job is a low-rate pilot, then
a fresh full run with literal rates. Human hand checking and professor sign-off
are still outstanding. See `HANDOFF.md` for the exact sequence.
