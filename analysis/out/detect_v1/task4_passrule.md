# Task 4 pass rule — frozen before run

Date frozen: 2026-12-06
Status: written before the Task 4 exposure table and sample sheets were assembled.

## Pass rule

Exposure uses **transitive strict reach**, depth ≤12, through the v0.5
dependency graph, seeded by each extractor's sites. **Direct-only** reach is
reported as a secondary figure next to it.

Denominators:
- async production route handlers (`is_async = true`);
- all production route handlers.

The sample sheets pass if:
- the flagged sheet has exactly 20 rows and the not-flagged sheet exactly 10;
- all rows are async handlers;
- the seed is 42;
- every row has repo, file, line, handler, source snippet, and a non-empty
  resolved chain;
- the label column is present and **empty**;
- the unblinded key is stored separately.

Every number is mechanical; no human has checked it. No label is assigned by
the agent.

## Definitions

- **Exposed:** at least one sync function is reachable through the dependency
  graph, depth ≤12, including the direct step.
- **Not flagged:** no sync function is reachable under the same rule.
- **Sync provider:** a function definition that is `def`, not `async def`;
  classes are excluded.
- **Alias-aware:** the full alias-aware + router/app extractor stage.
- **Baseline:** the v0.4/v0.5 baseline extractor records.

## Stop conditions

- If a sample cannot supply 20 flagged or 10 not-flagged async handlers, log
  the shortfall and do not fabricate rows.
- If a chain cannot be resolved, log it; do not fill with a guessed chain.
