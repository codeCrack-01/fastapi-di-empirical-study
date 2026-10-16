# Pre-registration — DI census validation and S3/S4 characterisation

**Status:** PRE-REGISTERED. No rating data existed when this document was committed.
**Date committed:** 2026-09-28
**Amended:** 2026-09-29 — see **§10, Amendment 2**. Amendment 2 is a dated deviation,
not a silent edit; the pre-amendment values are retained below for comparison.
**Scope:** the peer review that validates the deterministic census and establishes the
manual/external DI (S3/S4) picture.
**Supersedes:** `peer_review_kit/` (327-row kit) — retired, see §1.

---

## 0. What this document does

It fixes, in advance of any human rating:

- the exact repository frames each arm draws from, by SHA-256 hash
- the random draw for each sampling arm, by seed
- the decisions raters may record
- the threshold at which the project's scope decision changes
- the inferential method for every number we intend to report

Any change to the items above after ratings begin is a deviation and must be reported
as one.

> **Amendment 2 (2026-09-29) changed §3's frame hash and the rater-visible layout, after
> rating had begun.** It is documented in full in §10, including which ratings remain
> valid and which are not. Nothing else in this document is amended.

---

## 1. Why the previous design was retired

A 14B LLM (`qwen3:14b`) was used to attribute S1–S4 to all 2,179 corpus repositories,
and the 327-repository peer review kit was built to validate those attributions.

Two findings ended that design:

1. **The LLM agreed with the deterministic extractor on only 56.4% of repositories
   (1,230 / 2,179).** Where the two disagreed, the LLM was wrong at least as often as
   it was right.
2. **The disagreement was partly an input defect, not a model defect.** Repository
   evidence packs were built from a keyword vocabulary in which the token `settings`
   consumed 6,997 of ~11,000 excerpt slots by matching benign configuration code
   (`gensui_settings`, `get_settings`). Only 8% of evidence packs contained a single
   real `Depends` call. Repositories with 776 `Depends` calls were presented to the
   model with 20 lines of configuration plumbing and no `Depends`, and the model
   correctly reported "no evidence of framework-native DI" — because there was none in
   its input.

The LLM is therefore **retired from the evidentiary chain**: it supplies no census
label, determines no audit frame, sets no threshold, and appears in no inferential
step. Its 56.4% agreement rate is retained solely as a reported negative result about
tool reliability (§8).

The 327-row kit, the `stratum` column, the inverse-probability `weight` column
(6.370787 / 12.74359), and any prevalence number derived from the 327 are withdrawn.
Prevalence is computed from the full 2,179-repository deterministic census.

---

## 2. The deterministic classifier under test

`extractor/`, `EXTRACTOR_VERSION = 0.2.1`, `SCHEMA_VERSION = 0.2`.

Per non-test, FastAPI-importing file the extractor counts four constructs:

| Construct | Report field |
|---|---|
| `Depends(...)` | `depends_calls` |
| `Security(...)` | `security_calls` |
| `Annotated[..., Depends(...)]` | `annotated_depends` |
| generator/`yield` dependency | `yield_functions` |

Repo-level verdict:

- **S1 (detected zero-DI)** — all four totals are 0, and no external DI library import
- **S2 (detected framework-native)** — any total > 0, and no external DI library import
- **S4? (detected external)** — external DI library import present

**The extractor cannot emit S3.** No field corresponds to hand-rolled dependency
wiring; `analysis/novelty/labels.py` states that router/app-level `dependencies=[...]`
wiring, dependency overrides and callable-class dependencies are compositions of C1/C2
and are not counted as constructs. A consequence central to this design: **the S3
population is not observable to the detector**, and Arm 2 exists to establish it.

Deterministic coverage of the corpus: 804 detected-zero-DI, 1,375 detected-has-DI,
7 with a detected external library import (0 reports have `files_total == 0` and 0
have no production `file_details`, so no repository entered S1 through a silent parse
failure).

---

## 3. Arm 1 — false-negative audit (gates the project)

**Question.** Of the repositories the extractor classified as having no dependency
injection, how many in fact contain a DI mechanism the extractor did not detect?

**Frame.** All 804 detected-zero-DI repositories.
Frame SHA-256 (first 16 hex, sorted names joined by newline): `fb466c1883a28fb7`

> **Amended by Amendment 2 (§10): frame is 803 repos, `7184095c4739c117`.** One
> repository, `dzhalaevd/Donatello`, was removed because it imports `dishka` and was
> therefore never a zero-DI repository. The draw is unchanged.

**Draw.** 80, simple random, `random.Random(20260928)`.
Draw SHA-256: `3763e311dad256e2`
Sampling fraction 9.95%.

**Rater response.** `yes` / `no` / `unclear`. `unclear` is a permitted and expected
answer; forcing a binary would reproduce the defect that retired the previous design.

**The question put to raters is "does this repository contain any dependency-injection
mechanism of any kind"** — not "does it contain FastAPI DI". A repository the
extractor called S1 because it has zero FastAPI constructs may still contain an
external container, a house-rolled `Depends`, or manual wiring.

**Triage.** Every row is pre-populated with the repository's import table and its
`non_fastapi_depends_sources` and `callable_class_deps` flags, so raters confirm
rather than search. This is an efficiency measure and is not itself a judgement.

**Gate.** Let *k* be the number of `yes` responses out of 80 after rater reconciliation.
The 95% Wilson upper bound on the false-negative rate is:

| *k* | Point | 95% upper bound | Decision |
|---|---|---|---|
| 0 | 0.0% | 4.6% | proceed; bound is reportable as-is |
| 1 | 1.2% | 6.7% | proceed; bound is reportable as-is |
| 2 | 2.5% | 8.7% | proceed; S1 share must be reported as a **range** in the table header |
| 3 | 3.8% | 10.5% | proceed; S1 share must be reported as a **range** in the table header |
| **≥4** | **≥5.0%** | **≥12.2%** | **STOP. Do not write any headline number. Build the resolution-edge detector first.** |

The threshold is **4**. It was fixed before any rating occurred and is not revisited
after the data are seen.

**Why 4, and not a softer number.** The exposure is the S1/S2 boundary, which is the
majority of the corpus, not the rare S3/S4 buckets. At a 12.2% false-negative rate,
1,230 AST-agreed zero-DI repositories contribute up to 150 misclassifications, moving
the detected-zero-DI share from 36.9% to 30.1%. That is not a limitation paragraph; it
is a different result.

---

## 4. Arm 2a — candidate characterisation (rubric development)

**Question.** Among repositories carrying a manual-DI or external-DI signal, what
patterns actually occur, and what rubric describes them?

**Frame.** All repositories carrying any of: `di_lib_hits` under the 27-name DI
library list, `non_fastapi_depends_sources` non-empty, or `callable_class_deps`
non-empty. **Exhaustive, not sampled.**
Frame SHA-256: `e1f34ea893fb2cde` — 23 repositories.

**Rating.** One rater, open taxonomy capture, ~12 minutes per repository. This arm
develops the rubric that Arm 2b then applies. **No κ is computed here** — it is rubric
development, and treating it as a reliability exercise would misdescribe it.

**Output.** A written rubric for detected manual DI, worked code examples, and a
**lower bound** on S3/S4 prevalence: the number of repositories found by targeted
search.

**This arm cannot estimate prevalence, and its lower bound is explicitly
uninterpretable in magnitude.** A purposive count of *m* candidates is consistent with
a true rate anywhere from *m/N* (if the signal list catches every case) to well above
that. It carries no confidence interval. Arm 2b exists to bracket it.

---

## 5. Arm 2b — S3/S4 prevalence (the estimable quantity)

**Question.** Among repositories the extractor classified as detected framework-native
DI, what fraction additionally use manual or external DI?

**Frame.** All 1,375 detected-has-DI repositories.
Frame SHA-256: `fc7c5c6295899972`

**Draw.** 200, simple random, `random.Random(20260928)`. **Flat — not stratified by
signal.** Oversampling signal-bearing repositories inside the draw would improve
efficiency per row but would require inverse-probability weights, and weights are a
known source of opacity in this project's prior design.
Draw SHA-256: `d497401503766ea6`
Sampling fraction 14.5%.

**Rater response.** `S2` / `S3` / `S4` / `unclear`.

**Inferential method.** Proportion with Wilson 95% confidence interval, reported
against the 1,375 frame. Precision was fixed in advance at n=200 rather than at a
target interval width, because for a low-rate category an absolute width target is
not a reasonable publishability criterion. At a true 5% rate, n=200 yields
[2.7%, 9.0%]; n=150 would yield [2.7%, 10.2%]; n=80 would yield [2.0%, 12.2%] and is
not used.

**Triage.** 98.7% of the 2b frame carries no manual/external signal and is expected to
resolve in ~3 minutes; 18 repositories carry a signal and require a deep read. Mean
~3.1 minutes per row.

---

## 6. Rater protocol

- Two raters, working **independently**. Each receives a private copy; no rater sees
  the other's responses before both are complete.
- **Raters.** Zain Ahmed Khan and Yahya Ahmed.
- **Per-arm assignment.**

  | Arm | Zain Ahmed Khan | Yahya Ahmed | κ |
  |---|---|---|---|
  | 1 — `AUDIT_80.xlsx` (80) | all 80 | all 80 | yes |
  | 2b — `S3S4_200.xlsx` (200) | all 200 | all 200 | yes |
  | 2a — `S3S4_CANDIDATES.xlsx` (23) | all 23 | — | no (rubric development) |

  Arm 2a is single-rater by design (§4): it develops the rubric that Arm 2b applies,
  so its purpose is coverage, not reliability. κ rests on Arm 1 and Arm 2b, which are
  both double-rated — see the next bullet.
- **κ is computed on Arm 1 (yes/no) and Arm 2b (S2/S3/S4).** Both arms were selected
  for a prevalence claim, and a poorly-reliable verdict on a headline number is a
  liability. Neither arm is single-rater, so the κ claim does not rest on one person.
- Raters see the extractor's verdict but are instructed to record their own decision
  from the repository source first, and only then compare. The guide states this
  explicitly; anchoring on the machine's answer would inflate agreement without
  adding information.
- Raters may record `unclear`. Rows left unclear are reported as such, not silently
  reassigned to the machine's verdict.
- `arm1 ≥ 4 misses` and `2b κ < 0.40` are both escalation triggers, decided in advance.

---

## 7. What this pre-registration does not establish

- It does not establish S3/S4 prevalence in the **detected-zero-DI** stratum. That
  stratum is, by construction, free of detected DI; Arm 1 bounds how much undetected
  DI may be hiding there.
- It does not produce a complete detector. A repository using an unnamed, unpublished
  or in-house container with no import name, no non-FastAPI `Depends`, and no
  callable-class dependency is not reachable by any arm here.
- "No DI detected" is an assertion about the extractor's output. It is never restated
  as "no DI exists." Every reported count uses "detected" in its label, in the table
  header, not only in a limitations paragraph.
- Arm 1 measures false negatives. False positives are assessed by structural argument
  (AST call detection in FastAPI-importing non-test files, with non-FastAPI `Depends`
  quarantined by `non_fastapi_depends_sources`) and by a definitional decision about
  the S1/S2 threshold, not by a separate sampling audit.

---

## 8. A note on prior LLM-based work

An earlier iteration of this project tested whether an LLM could label repositories
directly. That pipeline was withdrawn, together with all of its outputs, on the grounds
that agreement with the deterministic classifier was no better than a majority-class
baseline and the inputs it consumed were itself defective. Its results are not carried
into this document, into the evidence chain, or into any claim this study makes, and
should be treated as never having been produced. No LLM output contributes to any
figure reported here.

---

## 9. Fixed parameters, for the record

| Parameter | Value |
|---|---|
| Seed | 20260928 |
| Arm 1 frame / draw | 804 / 80 · `fb466c1883a28fb7` / `3763e311dad256e2` |
| Arm 2a frame | 23, exhaustive · `e1f34ea893fb2cde` |
| Arm 2b frame / draw | 1,375 / 200 · `fc7c5c6295899972` / `d497401503766ea6` |
| Gate | ≥4 misses in Arm 1 → stop |
| κ | Wilson/Poisson-free; Cohen's κ on Arm 1 and Arm 2b |
| Extract under test | `EXTRACTOR_VERSION 0.2.1`, `SCHEMA_VERSION 0.2` |

Machine-readable copy: `analysis/out/prereg_frames.json`.

**As amended by §10 (current):** Arm 1 frame 803 · `7184095c4739c117`; Arm 2a frame
unchanged at 23 · `e1f34ea893fb2cde`; Arm 2b frame 1,376 · `30224b8acfb944a8`. Both
draws are unchanged.

---

## 10. Amendment 2 — 2026-09-29

**Status:** issued after rating had begun. This is a deviation report, not a
restatement. Both the pre-amendment and post-amendment values are recorded.

### 10.1 What triggered it

An independent reviewer audited the shipped kit and found a defect in how DI
container libraries were recognised. The pipeline had **two** vocabularies, in two
files, that had drifted apart:

| Set | Location | Size | Used for |
|---|---|---|---|
| `DI_LIBS` | `analysis/render_census_inputs.py` | 11 | writing the census `di_lib_hits` field |
| `CANDIDATE_LIBS` | `analysis/build_review_workbooks.py` | 29 | finding Arm 2a candidates |

`dishka` was in the second and absent from the first. Frame membership was decided by
the *first* set, because `build_frames` read the stored `di_lib_hits` field. The
consequence is a repository that could simultaneously be an S4 candidate in Arm 2a and
a presumed negative in Arm 1:

- `dzhalaevd/Donatello` (135 stars) uses `dishka.integrations.fastapi`
- it contains **zero** FastAPI `Depends` constructs, so the AST extractor scored it S1
- with `dishka` missing from the deciding vocabulary, it was placed in the Arm 1
  zero-DI frame — the frame whose entire purpose is to find DI the extractor missed

A second, independent symptom of the same root cause: `ilyascw/UnitKeeperBot` and
`Donatello` were both reachable as Arm 2a candidates yet shipped with no
`di_lib_hits` marker, and `SanjeevaRDodlapati/OmicsOracle` appeared in Arm 2b labelled
`AST_VERDICT = S2` while carrying a `dependency_injector` import in its own row.

Both sets have been replaced by one canonical vocabulary in `analysis/di_vocab.py`.
Frame membership is now derived directly from the import table and never from the
stored field, so the class of defect cannot recur.

### 10.2 Effect on the arms

| | pre-amendment | post-amendment | changed |
|---|---|---|---|
| Arm 1 frame | 804 · `fb466c1883a28fb7` | **803 · `7184095c4739c117`** | yes — `Donatello` removed |
| Arm 1 draw | 80 · `3763e311dad256e2` | **80 · `3763e311dad256e2`** | **no** |
| Arm 2a frame | 23 · `e1f34ea893fb2cde` | **23 · `e1f34ea893fb2cde`** | **no** |
| Arm 2b frame | 1,375 · `fc7c5c6295899972` | **1,376 · `30224b8acfb944a8`** | yes — `Donatello` added |
| Arm 2b draw | 200 · `d497401503766ea6` | **200 · `d497401503766ea6`** | **no** |

**Both draws are unchanged, deliberately.** The obvious response to a changed frame is
to re-draw. That was rejected after measuring it: re-running the sampler shifts every
index and would have replaced 32 of 80 Arm 1 rows and 89 of 200 Arm 2b rows, discarding
ratings already collected, for a frame difference of one repository. Instead the
registered draws are replayed and reconciled (`registered_draws()` in
`analysis/build_review_workbooks.py`), which reproduces both registered draw hashes
exactly.

`Donatello` is in **neither** registered draw, so no drawn row changed membership and
the row sets of all three workbooks are byte-for-byte the same sets of repositories as
before this amendment.

**Arm 2a's frame hash is reproduced exactly by the canonical vocabulary.** This is the
evidence that the union — not either drifted list — is the vocabulary this
pre-registration was written against: the code had drifted away from the registered
value, and unifying the vocabulary repaired it.

**One deviation is accepted and not repaired.** Arm 2b's draw is a uniform sample of
the 1,375-repository frame, not of the corrected 1,376. `Donatello` — a known S4 case —
was therefore never sampled for it. It has *not* been added, because retro-fitting a
known-positive into a prevalence sample inflates the S4 rate and is not sampling.
The consequence is that Arm 2b's draw is very slightly conservative with respect to
S4, and **Arm 2b must not be reported as the sole basis for S4 prevalence**; §4's
exhaustive Arm 2a frame is the authoritative statement about known container users.

### 10.3 Rater-visible changes (kit v1 → v2)

These alter what a rater sees and therefore are deviations in the strict sense.

1. **Machine columns relocated.** `COMMIT`, `AST_VERDICT` and the triage hint moved off
   the rating sheet onto a `machine` sheet. In v1 these sat immediately left of the rater
   columns. The relocation is a *presentation* change only: under audit mode (§10.8) the
   sheet is visible, not hidden, and reproduces the v1 label text verbatim. Arm 1's
   `how_to` sheet now instructs raters to read the label, check it against the code, and
   confirm or override it.
2. **`AST_VERDICT` retained, and still asserts `S2` on all 200 Arm 2b rows.** This
   restores a claim Amendment 2 had removed. It is a false claim — the extractor has no
   S3 detector at all, so the column asserts an absence it never tested, and on at least
   one row it contradicted its own hint column — and it is retained deliberately, because
   the second rater already audited exactly that label. Showing the first rater the
   corrected `MACHINE SEES` column instead would have had the two raters auditing
   different questions. The corrected statement is retained in the adjacent
   `MACHINE SEES (v2 text, not a verdict)` column so the record shows both.
3. **Arm 1 gained a `WHAT KIND (if yes)` column.** A bare `yes` is not actionable; the
   arm's purpose is to characterise what the extractor missed, so raters now record the
   kind.
4. **The gate estimator is now stated.** v1 fixed a threshold of 4 but never defined how
   two raters' verdicts combine into it; a row answered `no`/`unclear`, or any
   `DISAGREE`, was formally unclassifiable. v2 fixes three estimators in advance and
   names the one that decides. See §10.4.
5. **Worksheets are actually protected.** v1 applied a grey fill to machine cells but set
   no sheet protection, so every cell remained editable. v2 enables real protection and
   unlocks only each rater's own verdict column, the Arm 1 `WHAT KIND` column, and `NOTE`.
6. **Hint text corrected, and the correction retained beside the original.** The v1 hint
   iterated the *keys* of `non_fastapi_depends_sources`, printing the construct name
   where it meant to print the resolved module — hence rows reading "non-FastAPI Depends
   from: Security" when the resolved module (`app.auth`, `flask_security`, `bindings`)
   sat unused in the values. `contextvars` was also in the hint vocabulary, putting an
   asyncio plumbing token in 37 of 200 Arm 2b hints and 10 of 80 Arm 1 hints. Both are
   fixed in the v2 hint columns, and both v1 defects are reproduced verbatim in the
   `TRIAGE HINT (v1 text, not a verdict)` column that raters are told to use. Verified:
   all 80 Arm 1 and all 200 Arm 2b v1 hint strings and `AST_VERDICT` values in kit v2
   match the corresponding v1 workbook cells exactly.

Item 6 is the one that bears on rating *validity*, and it is addressed next.

### 10.4 Gate estimator, fixed before the ratings that use it are complete

A **miss** is a row the machine called S1 where a human found a DI mechanism. Every
Arm 1 row is machine-called S1 by frame construction, so the human verdict is the whole
signal. Three estimators are computed from the same completed sheet:

| Estimator | Definition | Role |
|---|---|---|
| `E1 consensus_yes` | both raters answered `yes` | reported only; may not clear the gate |
| `E2 union_yes` | at least one rater answered `yes` | reported only |
| `E3 conservative` | either rater answered `yes` **or** `unclear` | **decides the gate** |

**Gate rule: STOP if `E3 >= 4`.** `E1` and `E2` are reported alongside and may not be
substituted for `E3` in either direction.

Charging `unclear` as a potential miss is deliberate. `unclear` is a permitted and
expected answer — forcing a binary is what retired the previous design — but it also
fails to confirm the machine's S1. If a STOP turns out to be driven almost entirely by
`unclear` rows, the remedy is to resolve those rows, not to re-cut the estimator after
seeing the numbers. `analysis/merge_ratings.py` computes these mechanically.

The gate is not evaluated on a partial sheet. `E3` is monotonically non-decreasing as
ratings arrive, so a half-filled sheet can only understate it, and any `proceed` it
returns may be reversed once the remaining rows are rated. The script therefore returns
`HOLD` rather than `proceed` until every row carries a rating from both raters. The
asymmetry runs one way only: a sheet that has already reached `E3 >= 4` does report
`STOP`, because that count cannot fall. The guard suppresses premature clearance, never
a warranted stop, and it does not alter the threshold or the estimator.

Answers that match no verdict (`y`, `maybe`, `1`, a pasted note) would fall outside both
the `yes` set and the charged set and so silently understate `E3`. Case and whitespace are
normalised, so `Yes` and ` YES ` do count as `yes`; anything else is recorded in
`provenance.json` and holds the gate rather than being scored. Undercounting a miss count
is the worst available error at this boundary, so the default on an unreadable cell is to
stop, not to proceed.

### 10.5 What happens to ratings already collected

**They are retained, and they are attributed to the kit version they were collected
under.** Ratings are merged by repository identity, never by row position, because row
numbers shift and a positional merge attaches a judgment to the wrong repository
silently. Every row of the merged ledger carries a `KIT VERSION(S)` column, and
`analysis/merge_ratings.py` writes `peer_review_kit/merged/provenance.json` recording
the source file, kit version, and row count for each input.

A `KIT VERSION(S)` value lists only the versions under which that row actually
received a rating. An unfilled kit v2 file supplies repository identity, not an
answer, and does not claim the row was collected under the revised instrument. A
file whose kit version cannot be determined from its layout is rejected rather than
guessed at.

Validities that follow from the layout change:

- A verdict already recorded stands. Both questions — Arm 1's "any DI mechanism of any
  kind", Arm 2b's "S2/S3/S4" — are unchanged, and the underlying repository set is
  unchanged.
- A `WHAT KIND (if yes)` value does not exist for rows rated under v1. The Arm 1
  question is unchanged and remains answerable; the new column may be completed for
  any row already answered `yes`, and is left blank where it was not.
- The relocation of machine columns is presentational (§10.8). The audited claim is
  unchanged, so no row is exposed to a label the second rater did not see. What differs
  between v1 and v2 is where the label is drawn, not what it says.
- The second rater's ratings are therefore **not** blind with respect to the extractor,
  and are not claimed to be. They measure whether a human auditing a stated label
  confirms it. See §10.8 for what κ does and does not represent under this condition.

### 10.6 Reporting requirement

The instrument changed mid-field. The paper must say so in one clause — for example,
*"the rating instrument was revised during fielding; see Amendment 2"* — and the
per-row `KIT VERSION` attribution must be retained. Arm 1's threshold (4) was **not**
revised; only the estimator that computes the count reaching it was, and that estimator
was fixed in writing before the ratings it is applied to were complete.

### 10.8 Audit mode: both raters shown the label

**Condition.** Both raters are shown the extractor's per-row label alongside the
repository, and are asked to **confirm it or override it**. The machine sheet is visible.
`RATER MODE` records `audit` on every row of every arm.

**Why.** The second rater's v1 ratings were collected this way — the label was inline and
visible. Presenting the first rater with a hidden label, and reporting a κ between the
two, would have measured agreement between two raters answering different questions. The
symmetric option is to show both the same label, which is what v2 now does.

**What this instrument measures.** Inter-rater agreement between two humans auditing the
same stated label. It does **not** measure blind accuracy against ground truth, and the
paper must not report agreement with the extractor as validation. An override rate is
reported instead, and is a direct measurement of extractor error: the extractor's
precision on the labels a rater rejected.

**What is held constant.** The label is reproduced byte for byte. `AST_VERDICT` is
restored, including the all-`S2` Arm 2b assertion, and the v1 hint text is reproduced with
both of its defects intact (§10.3 item 6). The defects are not corrected in the column
raters read, because correcting them mid-audit would change the label under one rater and
not the other.

**Enforcement.** `analysis/merge_ratings.py` reads the audited label from each input and
**refuses to merge** if `AST_VERDICT` or the triage hint differs between two files,
naming the arm, repository, and both values. The v1 and v2 hint column headers are
canonicalised to one field first, since v2 renamed the column to distinguish the v1 text
from the corrected text beside it; without that step the check could never fire. A silent
non-comparison here would let the merge report κ between instruments that differ, which is
the specific failure the check exists to prevent.

**Arm 2a** is single-rater and carries no `AST_VERDICT` column — the flagging signal is the
task, not a claim to audit — so the label-matching check does not apply to it.

**Arm 2b's all-`S2` label is a known-false claim** shown on purpose. This is the arm's
value: it is a floor on how often a rater overrides a confident wrong label.

### 10.9 Still outstanding after this amendment

- The census `di_lib_hits` field is stale in 4 of 2,179 packs (2 × `dishka`,
  2 × `servicemanager`). Frame membership no longer reads it, so the corrected
  workbooks are unaffected; re-run `analysis/render_census_inputs.py` to refresh it.
- Arm 2b is underpowered for S4 by design: ~0.8 container users were expected in a
  200-draw from a corpus containing 9. A zero count yields a Wilson bound of ≤1.9%,
  which is a bound, not an estimate. Arm 2b bounds the S3/S4 rate; it does not
  estimate it. The original text in §5 claiming Arm 2b "gives the manual and external
  DI percentages" overstates what this design can deliver, and is flagged for
  correction when the results are written up.

### 10.10 Amendment: repository-level S1–S4 classification

An earlier note in §10.9 observed that `di_lib_hits` was stale for 2 × `servicemanager`
and 2 × `dishka`. Building the classifier confirmed why: `servicemanager` is also the
name of PyInstaller's Windows service wrapper, and `injector` is a common word for
hardware and keystroke injectors. Counting an import as evidence of a DI container
therefore produces false positives that are not a coding defect but a naming collision.

Four changes follow. All were made after the extractor's construct counters were frozen,
and every one was verified not to move them.

**A. Additive extraction (`extractor/manual_di.py`, schema 0.3).** A second AST pass over
the already-parsed tree writes only to new fields: `manual_di_sites`,
`ambient_state_providers`, `called_names`, `imported_modules`, `symbols_used`. The ten
existing construct counters were re-derived for all 2,154 accepted repositories that fall
under the file cap and **none moved**. 25 repositories above the 8,000-file cap were
skipped and are listed in `/tmp/opencode/skipped.json`; `CrossFileResolver._build_index`
re-parses every `.py` under the repo without an `IGNORED_DIRS` filter, so these are
minutes of work each.

**B. S4 requires use, not import.** A library counts as S4 only if the repository imports
a canonical vocabulary name *and* uses that library's container API. For the two ambiguous
names this is stricter still (`injector`, `servicemanager` need injection-specific
symbols). Decorators are recorded as `__deco:<name>` because `inject` as `@inject` is
injection while a local variable also called `injector` is not. Of 10 repositories that
qualified on import alone, 3 were false positives — PyInstaller service wrappers in
`Syrinoxsis__IronDeploy` and `pkanderi-abio__tradewiser-bot`, and a CircuitPython
keystroke injector in `morpheuslord__PICOTTY`. All 7 survivors were hand-verified.

**C. Callable-class dependency is S2.** `docs/construct_catalogue.md` described
`Depends(LocalClassWithCall)` as a "composition of C1/C2", i.e. framework DI, while the
peer-review kit listed it among S3 mechanisms. Resolved in favour of S2: FastAPI
constructs the class and invokes it exactly as it invokes a provider function, so the
framework remains in charge of resolution. This ruling changes 2 of 2,154 rows
(`SanjeevaRDodlapati__OmicsOracle`, `PodZonePlatformEngineering__gitopsapi`).
Peer-review files already rated against the S3 wording should be flagged rather than
silently re-read.

**D. `self.state` is not ambient state.** The ambient-state detector matched any receiver
named `request`, `app`, `websocket` **or `self`**, so a dataclass or state machine with a
field called `state` was read as a service locator. `self.state` is a domain attribute,
not framework state; `self.app.state` is the legitimate form and was not matched at all.
Correcting this removed 4 of 5 audited false positives with no loss of true positives.

**Correction to an anchor.** `SanjeevaRDodlapati__OmicsOracle` was previously treated as
an S4 example because `dependency_injector` is referenced there. Those references exist
only under `docs/`, which `IGNORED_DIRS` excludes; the 694 scanned production files
contain no container library. The repository is not S4.

**Revised distribution** over the 2,154 checked repositories:

| | n | share |
|---|---|---|
| S1 | 11 | 0.51% |
| S2 | 1,971 | 91.50% |
| S3 | 165 | 7.66% |
| S4 | 7 | 0.32% |

This supersedes the estimate in §10.9 of 9 container users in the corpus. The correction in
(D) is what moved S3 from 276 to 165; the earlier 276 was an artifact of counting
`self.state`.

**Measured precision of the S3 signal.** Every S3 row derives from a single detector, so
S3 precision *is* that detector's precision. In a blind re-audit of 15 repositories drawn
at random from the corrected pool, 10 were genuine ambient lookups and 5 were helpers that
merely accept `request` and mention it (`error_payload`,
`getattr(request.state, 'log_context')`). Precision is therefore
**0.667, Wilson 95% CI [0.417, 0.848]**, giving a true-S3 rate of roughly 5.1% of the
accepted corpus (CI 3.2%–6.5%).

Two caveats are load-bearing for how this may be written up. First, n = 15 is small and the
interval is wide; a larger audit is needed before publication, and the figure should be
reported as an estimate with its interval rather than as a point value. Second, the signal
is a **lower bound** on S3 by construction: it can only find hand-rolled DI that passes
through ambient state, so repos assembling dependencies without `app.state` are invisible
to it. Peer review remains the instrument that measures S3 properly.

This supersedes the estimate in §10.9 of 9 container users in the corpus.
