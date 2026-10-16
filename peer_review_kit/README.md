# Peer review kit

Three workbooks and one guide for the review fixed in
[`docs/audit_preregistration.md`](../docs/audit_preregistration.md).

| File | Rows | Raters | Purpose |
|---|---|---|---|
| `REVIEWER_GUIDE.docx` | — | — | Read this first. Plain-language instructions; no Markdown viewer needed. |
| `AUDIT_80.xlsx` | 80 | 2 | **Arm 1.** Random draw from the 803 detected-zero-DI repos. Finds DI the extractor missed. Gates the project. |
| `S3S4_200.xlsx` | 200 | 2 | **Arm 2b.** Random draw from the 1,376 detected-has-DI repos. Bounds manual/external DI prevalence. |
| `S3S4_CANDIDATES.xlsx` | 23 | 1 | **Arm 2a.** Exhaustive, signal-bearing repos. Builds the rubric and a lower bound. |

## Kit version v2 — what changed on 2026-09-29

An independent review of v1 found that the pipeline recognised DI container
libraries using **two different vocabularies** that had drifted apart, and
`dishka` was in only one of them. `dzhalaevd/Donatello` (135 stars) uses
`dishka.integrations.fastapi` and has zero FastAPI `Depends` calls, so it was
filed as a *presumed negative* in the Arm 1 zero-DI frame — the frame whose whole
purpose is to find DI the extractor missed.

Everything below changed accordingly. Full detail, including the effect on
ratings already collected, is **Amendment 2, §10** of the pre-registration.

**Your rows did not change.** Both registered draws are reproduced exactly, so
all 80 / 200 / 23 repositories are the same ones as in v1. Only the columns moved.

| | v1 | v2 |
|---|---|---|
| Rater mode | inline, visible next to your column | `audit` — label on a **visible `machine` sheet**, same text as v1 |
| Machine columns (`COMMIT`, `AST_VERDICT`, hints) | on the rating sheet | on the `machine` sheet; `AST_VERDICT` and the v1 hint text kept verbatim |
| Arm 1 columns | — | **new: `WHAT KIND (if yes)`**, same 9 options as Arm 2a's `MECHANISM` |
| Sheet protection | none (grey fill only) | **real protection**; only your own columns are unlocked |
| Gate estimator | threshold fixed, combination rule never stated | **three estimators, named in advance**; see below |

If you already filled in a v1 file, **keep it**. The merge joins on `REPO`, so
those ratings carry across. Do not re-rate from scratch.

## Audit mode: the label is shown on purpose

Both raters are shown the extractor's per-row label and asked to **confirm it or
override it**. This is not blind validation, and the kit does not claim to be.

The reason is that part of the v1 work was collected this way, so the second
rater already audited a visible label. Showing the first rater a hidden label
instead would mean the two raters answered different questions, and κ would be
measuring something other than agreement.

Two hint columns sit on the machine sheet for that reason:

- `TRIAGE HINT (v1 text, not a verdict)` — **use this one.** It reproduces v1
  byte for byte, including two known defects (the construct name is printed
  where the resolved module was meant, and `contextvars` is listed as a DI
  signal). Those defects are in the label your partner audited.
- the `v2 text` columns — the corrected signals, kept beside it so the record
  shows what the fix would have said.

`merge_ratings.py` **refuses to merge** if the audited label differs between two
files. If it complains that `AST_VERDICT` or the hint text differs, the two
raters were not shown the same thing and κ would be meaningless.

**One exception: Arm 2a keeps its machine sheet hidden.** Arm 2a has no
`AST_VERDICT` column — the flagging signal is the *task* there, not a claim to
audit, and it is already visible in the `WHY FLAGGED` column next to your
answer. The hidden sheet holds only the commit hash and row identity, which the
merge needs and you do not. Arm 2a is also single-rater, so there is no second
opinion to be matched against.

## Who does what


The verdict columns are named, not lettered, so there is nothing to remember and
nothing to get backwards.

| Arm | Zain Ahmed Khan | Yahya Ahmed |
|---|---|---|
| 1 — `AUDIT_80.xlsx` | all 80 rows | all 80 rows |
| 2b — `S3S4_200.xlsx` | all 200 rows | all 200 rows |
| 2a — `S3S4_CANDIDATES.xlsx` | all 23 rows | — |

Fill **only** the column bearing your own name. Do not read or fill the other
person's column, and do not fill `FINAL` — that is a formula, and the merge step
regenerates it.

Each rater works from a **separate copy of the folder**. Nothing is sent between
you until both copies are finished, so neither rating is visible to the other
while it is being formed.

When both are done, hand the two files over to be merged. They are joined on
`REPO` — never on row order, which a sort or filter in Excel can silently change.

## What was retired

An earlier 327-row kit in this directory validated the labels of a 14B LLM
(`qwen3:14b`) that assigned S1–S4 to all 2,179 corpus repositories. It was
removed on 2026-09-28. The model matched the deterministic extractor on
1,230/2,179 repositories (56.4%) against a 55% majority-class baseline, and the
evidence packs it read contained a real `Depends` call in only 8% of cases — the
token `settings` in the pack builder's keyword vocabulary matched benign
configuration identifiers and consumed 63% of all excerpt slots.

The kit validated an input, not a classifier. Its strata, inverse-probability
weights, evidence pages, and verdict tables are withdrawn. See
[`docs/methodology_journal.md`](../docs/methodology_journal.md) §3.2.

## Reproducing the workbooks

```bash
.venv/bin/python analysis/build_review_workbooks.py
.venv/bin/python analysis/build_reviewer_guide.py
```

The builder re-derives both frames and both draws from the census and asserts
their SHA-256 against the values in the pre-registration. **If a hash does not
match it exits non-zero rather than emitting a workbook**, so a workbook cannot
silently exist for a different sample than the one that was registered.

| Set | Size | `sha256[:16]` | v1 value |
|---|---|---|---|
| Arm 1 frame | 803 | `7184095c4739c117` | 804 · `fb466c1883a28fb7` |
| Arm 1 draw | 80 | `3763e311dad256e2` | unchanged |
| Arm 2a frame | 23 | `e1f34ea893fb2cde` | unchanged |
| Arm 2b frame | 1,376 | `30224b8acfb944a8` | 1,375 · `fc7c5c6295899972` |
| Arm 2b draw | 200 | `d497401503766ea6` | unchanged |

Seed `20260928`. Arm 1 and Arm 2b are drawn from a single RNG stream, in that
order. Both draws are **replayed and reconciled**, never re-sampled: regenerating
them would have replaced 32 of 80 Arm 1 rows and 89 of 200 Arm 2b rows for a
one-repository frame difference.

## The gate

Fixed before any rating occurred. From the `gate` sheet of `AUDIT_80.xlsx`.

Every Arm 1 row is machine-called S1 by frame construction, so a **miss** is a row
where a human found a DI mechanism the extractor did not. Three counts are
computed from the same finished sheet:

| Estimator | Definition | Role |
|---|---|---|
| `E1 consensus_yes` | both raters said `yes` | reported only |
| `E2 union_yes` | at least one rater said `yes` | reported only |
| `E3 conservative` | either rater said `yes` **or** `unclear` | **decides the gate** |

**STOP if `E3 >= 4`.** `E1` and `E2` are reported alongside and may not be
substituted for `E3` in either direction. `unclear` is charged as a potential miss
because it is a real answer but does not confirm the machine's S1 either.

The script refuses to clear a gate it cannot evaluate. Two cases return `HOLD`
rather than `proceed`:

- **A partially filled sheet.** `E3` only rises as ratings arrive, so a
  half-filled sheet can understate the miss count and then contradict itself
  later. The asymmetry is deliberate: a sheet already at `E3 >= 4` does report
  `STOP`, because that count cannot fall. The guard suppresses premature
  clearance, never a warranted stop.
- **An unrecognised answer.** Case and whitespace are normalised, so `Yes` and
  ` YES ` count as `yes`. Anything else — `y`, `maybe`, `1`, a pasted note —
  matches no verdict and would fall outside both the `yes` and the charged sets,
  silently understating `E3`. Such values are listed in `provenance.json` and
  the sheet is held rather than scored.

| Misses / 80 | Wilson 95% upper bound | Decision |
|---|---|---|
| 0–1 | 4.6% – 6.7% | proceed, bound reportable as-is |
| 2–3 | 8.7% – 10.5% | proceed, report the zero-DI share as a range |
| **≥ 4** | **≥ 12.2%** | **stop — extend the extractor before any headline number** |

The thresholds are not revisited after the data are seen.

## Merging finished files

```bash
.venv/bin/python analysis/merge_ratings.py zain_AUDIT_80.xlsx yahya_AUDIT_80.xlsx
```

Files from **both** kit versions are accepted. Ratings are joined on `REPO`, never
on row order. A file whose kit version cannot be determined is rejected rather
than guessed at, because a mislabelled row would put a v1 rating into a v2 count
without warning.

Every output row carries a `KIT VERSION(S)` column, listing only the versions
under which that row actually received a rating — an unfilled v2 file
contributes repository identity, not an answer, and does not claim the row was
collected under the new instrument. `merged/provenance.json` records each input's
source, kit version, and row count, plus three separate lists:

- `conflicts` — the same rater and repository answered differently in two files.
  The first is kept; the second is recorded, never silently overwritten.
- `machine_diffs` — machine columns differ between the v1 and v2 builds. These
  are the instrument change made visible, not rater disagreements, and are
  reported apart from conflicts.
- `unparsed_answers` — values matching no verdict, which hold the gate.

Arm 2a's `MECHANISM`, `IS THIS DI?`, `LIBRARY / MECHANISM NAME` and `EVIDENCE`
columns are carried through. Those answers are the rubric the other arms are
scored against, so losing them would discard the instrument rather than the
ratings. Output columns are derived from the input headers, so an arm that gains
a column cannot silently lose its data.

`machine_diffs` are expected in one direction. The v2 machine sheet adds
`RATER MODE` and the corrected v2 signal columns, so those differ on every row
and say nothing about the raters. The columns that *are* the audited label —
`AST_VERDICT` and the v1 hint text — cannot differ: the merge exits non-zero
rather than reporting a κ between two different labels.

## Not measured here

- S3/S4 prevalence in the detected-zero-DI stratum. That stratum has no detected
  DI by construction; Arm 1 bounds how much may be hiding there.
- A complete detector. A repository using an unnamed, in-house, or unpublished
  container with no import name, no non-FastAPI `Depends`, and no callable-class
  dependency is unreachable by any of these arms.
- False positives. Arm 1 measures false negatives. False positives rest on the
  structural argument in `docs/audit_preregistration.md` §7.
- **A point estimate of S4 prevalence.** Only 9 corpus repositories import a
  container library at all, so ~0.8 were expected in a 200-row draw. Arm 2b
  *bounds* the S3/S4 rate; it does not estimate it. Arm 2a, which is exhaustive
  over the 23 signal-bearing repositories, is the authoritative list of known
  container users.
