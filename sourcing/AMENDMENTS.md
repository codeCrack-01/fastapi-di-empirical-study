# Amendments to protocol v1.0

Dated 4 December 2026. They supersede protocol v1.0 where the two differ.
Protocol v1.0 was frozen on 2026-12-03T18:26:20Z. The wording below is as
received; only the bullet markers and line breaks differ. `README.md` records
how each amendment was carried out.

## Amendment 1 (4 December 2026): match rule and denominator

Reason. An exploratory LLM coding pass on a first-draw sample of 100 threads
found 31% unrelated to FastAPI dependencies (packaging, Docker, Python import
cycles, and similar). That is a frame-precision problem, and no human had
coded that sample.

Change.

- Keep a thread only if its title or first post contains one of: the token
  Depends (case-sensitive), Security(, dependency_overrides, or the phrase
  "dependency injection" (case-insensitive). The words "dependency" or
  "dependencies" alone no longer qualify. We accept lower recall and say so.
- Rebuild the frame, record the new N for each source, and redraw the sample
  with seed 42. The first 30 per source form the pilot.
- Retire the first-draw sample from human coding. It is kept only as evidence
  for this amendment and for a late agreement check.
- A thread is "related" if it is about how FastAPI supplies things to route
  handlers through dependencies. Raters code unrelated for the rest. Theme
  shares are computed over related threads, and the unrelated share is
  reported separately as frame precision.

## Amendment 2 (4 December 2026): pilot size

Reason. Two co-authors have to do all the coding before Sunday, and about 3
hours each is realistic.

Change. The pilot is 60 threads (30 per source): Round 0 uses the first 20
(10 per source) and Round 1 uses the next 40 (20 per source). The full sample
stays at 300. With 40 double-coded threads, kappa has a wide interval, and
with 60 threads a theme at 5% rests on about 3 posts, so the pilot cannot
decide the 5% rule. It is reported as a pilot.

## Amendment 3 (4 December 2026): LLM pass disclosure

What happened. Before the human raters started, an LLM coded the first-draw
sample and proposed a codebook. Model name, run ID, date, and output file are
recorded in the README.

Handling.

- The output file is hashed and sealed. It is not given to either rater.
- The raters build their codebook from the threads in Round 0. The LLM
  codebook is compared with theirs only after Round 1.
- The paper states that this pass happened before human coding and that the
  raters never saw it.

## Amendment 4 (4 December 2026): coverage and branch rules

Coverage. For the 5% rule in section 8, a theme covers a related thread if it
is the primary theme, a secondary theme, or the thread has the corresponding
flag set. Report the Wilson interval. In the pilot the result is provisional.

Branches, decided now.

- If performance and sync/async each cover under 5% of related threads in the
  full sample, the P1 and P2 detectors and benchmarks move to an appendix
  labeled exploratory, and RQ3 shrinks to a short section.
- If lifecycle covers at least 5%, can be written as an AST pattern, and has a
  feasible test, it becomes a candidate pitfall. If the test is not built in
  time, it is reported as reported-not-tested for this submission.
- The P1 and P2 detectors and benchmarks ran before this plan was frozen. The
  paper says so.

## Amendment 5 (4 December 2026): record dates

The README lists the first run date of the extraction, the P1, P2, and P3
detectors, the P2 and chain-depth benchmarks, the first-draw sample, and the
redrawn sample.
