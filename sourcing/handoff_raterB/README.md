# Round 0 — codebook review packet

**For:** Rater B
**From:** Rater A (Zain)
**Date:** 2026-12-04
**Time needed:** about 45–60 minutes

## What this is

The pilot has 60 threads. Round 0 is the first 20 (10 GitHub, 10 Stack
Overflow). Rater A has coded those 20 and written a first codebook. Your job
is **not** to re-code them independently — it is to read the same 20, check
A's calls, and propose changes to the codebook. We then agree one codebook
with one example per code, freeze it, and only then code Round 1 separately.

## What to do

1. Read `codebook_v1.md` once, all of it.
2. For each of the 20 threads in `threads_round0.jsonl`, read the title and
   first post, then look at A's call in `round0_A_codes.csv`. The `why` column
   gives the sentence A relied on.
3. Fill `B_proposals.md`: **Y** if you accept the call, **N** plus the change
   if you do not.
4. In the "Codebook changes" section, write concrete wording changes. If a
   code is missing, give its definition, an include/exclude pair, and one
   example from these 20.

## Files

| File | What it is |
|---|---|
| `codebook_v1.md` | the draft instrument: gate, six codes, flags, AST rule, settled rulings |
| `threads_round0.jsonl` | the 20 Round 0 threads, full text, usernames removed |
| `round0_A_codes.csv` | A's 20 calls, with the sentence each call rests on |
| `B_proposals.md` | the form you fill in and send back |

## Rules

- **Only these 20 threads.** Do not look at the other 40 yet. The codebook
  must be settled on Round 0 evidence, not on threads we will later code with
  it.
- **Do not discuss individual threads with A before you write your
  proposals.** The point of two raters is that we disagree on paper first.
- **Challenge the definitions, not just the labels.** If a definition is
  ambiguous, that ambiguity will cost us agreement in Round 1.
- **Do not consult the author's earlier LLM pass.** It is sealed and it is not
  part of this.

## Provenance — read this

The v1.0 draft was written with large-language-model assistance and then
reviewed and adjudicated row by row by Rater A, who could accept, change, or
reject each label. That is why your review matters: you are the independent
check on a machine-assisted first pass. If any of it survives, the paper says
so (the wording is in `codebook_v1.md` §7). The model is not used for Round 1.

## What to send back

`B_proposals.md`, filled. A short message is fine for anything the form does
not capture. Then we resolve in one sitting and freeze v1.1.
