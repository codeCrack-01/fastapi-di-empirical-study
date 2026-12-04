# Round 1 — independent coding packet

**Round:** 1 of 2 (the reliability round)
**Threads:** 40 (20 GitHub, 20 Stack Overflow)
**Codebook:** `codebook_v1.md` v1.1 — frozen. Do not edit it during Round 1.
**Time:** ~60–90 minutes. Take breaks; don’t rush the gate decision.

## Your job

Code every thread in `threads_round1.jsonl` into your sheet
(`coding_sheet_A_round1.csv` or `coding_sheet_B_round1.csv`). One row per
thread. The threads are already in sheet order.

## Rules

1. **Independent.** Do not discuss any individual thread, label, or borderline
   call with the other rater until both sheets are complete and handed in.
2. **Frozen codebook.** Use `codebook_v1.md` v1.1 exactly as written. If a
   thread doesn’t fit, put your best code and explain in `notes`; do not invent
   a new code mid-round.
3. **Gate first.** Decide `related` (1/0). If `related = 0`, leave every other
   column empty, including `notes`.
4. **Code the thread as asked**, not the accepted answer. Read replies only to
   confirm intent.
5. **Flags follow themes.** If `secondary_themes` includes `scope`,
   `lifecycle_related` should be `1` unless `notes` explains why (same for
   perf/sync). See codebook §3.
6. **No LLM / no outside labeling.** Don’t use an LLM to label threads, and
   don’t look at the sealed prior LLM pass.

## Columns

| Column | Value |
|---|---|
| `related` | `1` or `0` |
| `primary_theme` | one of `composition`, `scope`, `sync_async`, `injection`, `security`, `performance`; empty if unrelated |
| `secondary_themes` | comma-separated subset of those six, or empty |
| `performance_related` | `1` or empty |
| `sync_async_related` | `1` or empty |
| `lifecycle_related` | `1` or empty |
| `testing_related` | `1` or empty |
| `ast_expressible` | `1` or `0` for related threads; empty if unrelated |
| `notes` | short reason only when the call is not obvious; empty otherwise |

## When you’re done

Send back **only your filled CSV** (not the threads, not the codebook). Before
sending, quick self-check:

- 40 rows filled.
- Every `related=0` row has all other columns blank.
- Every `related=1` row has a `primary_theme` and `ast_expressible` 0/1.
- No invented theme names.

Kappa will be computed on `primary_theme` with `unrelated` treated as a 7th
category (gate agreement reported separately). We decided this before coding.
