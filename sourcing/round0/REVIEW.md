# Round 0 — review sheet (yes/no)

**AI draft. You are the rater; this is the thing you accept or reject.**

How to use: read the `evidence` quote in `coding_draft.csv` (or the thread),
then put **Y** or **N** in the last column. `N` = "I would change something";
write the change in the box at the bottom. Ten minutes if you trust the quotes,
about an hour if you open every thread.

`related` 1/0 gates everything: if `related = 0`, the rest must be blank.
`ast` = `ast_expressible`. `conf` is my confidence, not a vote.

| # | thread | rel | primary | secondary | flags | ast | conf | Y/N |
|--:|---|:--:|---|---|---|:--:|---|---|
| 1 | ghd:12782 Foreign key validation | 1 | composition | — | — | 0 | low | |
| 2 | so:79863756 Cookie not passed to Depends in websockets | 1 | injection | — | — | 1 | high | |
| 3 | ghd:10537 single examples not showing in Swagger UI | 0 | — | — | — | — | high | |
| 4 | so:69004503 Pytest "dict can't be used in await" | 0 | — | — | — | — | low | |
| 5 | ghd:6616 DB context for service layer | 1 | composition | scope | — | 1 | high | |
| 6 | so:64294294 TortoiseORM Unprocessable Entity | 0 | — | — | — | — | high | |
| 7 | ghd:6289 link of images in json | 0 | — | — | — | — | high | |
| 8 | so:74224972 AWS Cognito with FastAPI auth | 1 | security | injection | — | 0 | med | |
| 9 | ghd:6050 StreamingResponse high cpu | 0 | — | — | — | — | high | |
| 10 | so:73563804 redis client instantiation | 1 | scope | performance | life, perf | 0 | high | |
| 11 | ghd:13539 nested models with Query | 1 | injection | — | — | 1 | high | |
| 12 | so:73076517 RedirectResponse POST→GET | 0 | — | — | — | — | high | |
| 13 | ghd:12259 DI at user session level | 1 | scope | — | life | 0 | low | |
| 14 | so:70316086 validation: grouped by day | 0 | — | — | — | — | high | |
| 15 | ghd:11937 lifetime of dependencies | 1 | scope | — | life | 1 | high | |
| 16 | so:68724076 React signup 422 | 0 | — | — | — | — | med | |
| 17 | ghd:8705 multiple APIs, single auth | 1 | security | composition | — | 0 | high | |
| 18 | so:78506915 sqlalchemy detached session | 1 | scope | sync_async | life, sync | 1 | high | |
| 19 | ghd:10662 Annotated deps + PEP 695 alias | 1 | injection | — | — | 1 | high | |
| 20 | so:68236612 where to set exclude_unset | 0 | — | — | — | — | high | |

Totals as drafted: **11 related / 9 unrelated**; scope 4, injection 3,
composition 2, security 2.

## The five rows that actually decide the codebook

If you only check five, check these (details in `CODEBOOK_draft.md` §6):

- **#4** — related 0. Flipping it makes `sync_async` and `testing` real themes.
- **#1** — related 1. Flipping it leaves `composition` with one exemplar.
- **#13** — related 1. It never says `Depends`; the reply says "use cookies".
- **#16** — related 0. The `Depends()`-on-a-model trick is in the code, not the cause.
- **#18** — primary `scope`. `sync_async` is a defensible alternative.

## Changes

```
row:  from -> to   (one line each)
#4:  related 0 -> 1 ; primary sync_async ; testing=1 ; note: ...
```

## Before you copy into coding_sheet_A.csv

- [ ] every `N` row edited
- [ ] `secondary_themes` uses only the six names in the codebook
- [ ] unrelated rows have all other columns empty
- [ ] Rater B told the draft was AI-assisted
- [ ] Round 1 will be coded without this file in view
