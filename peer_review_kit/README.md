# Peer-Review Kit — FastAPI DI empirical study (327-repo stratified sample)

The full evidence package for the human peer-review pass. Two reviewers
independently confirm the LLM's DI-strategy attribution for each repo;
disagreements are resolved via the `FINAL_VERDICT` column and a re-check.

## Start here

**`census_peer_review.xlsx` is the only workbook — there is no second one.**
It has three sheets:

| Sheet | What it is |
|---|---|
| `instructions` | The rules, in plain English. Read this first. |
| `review` | The work: 327 sample repos, one row each. |
| `anchors` | 8 repos with **known ground truth** (3× S4, 2× S1, 3× S2) for calibration. |

The same file lives at `analysis/out/review/census_peer_review.xlsx` (regenerate
with `scripts/build_census_workbook.py`). The copy in this kit is the one to
hand to reviewers.

## What's in this kit

| File / dir | What it is |
|---|---|
| `census_peer_review.xlsx` | **The workbook reviewers work in.** Columns: `repo, stratum, stars, github_url, commit_sha, example_url, LLM attribution, evidence, weight, MY_VERDICT, PEER_VERDICT, FINAL_VERDICT, NOTES`. `example_url` is a clickable deep link to the exact line at the pinned commit. |
| `CONSENSUS_FORM.md` | **Ground rules** — verdict vocabulary, what counts as DI, no-DI handling, override + conflict procedure. Keep it open while reviewing. |
| `DI_pattern_gallery.md` | **The adjudication reference.** Real source code for each DI construct (C1 `Depends`, C2 `Security`, C3 `Annotated`, C4 generator/yield) and the three catalogue types (Swappable / Context-bound / Over-capture). Use this to decide what you are confirming. |
| `evidence_pages/` | 327 per-repo evidence pages (`Q1–Q4 / owner__repo / review.md`) from the inventory pass: observations, reconciliations, overturns, fingerprint labels, cited file:line. Deeper than the `evidence` snippet in the workbook. |
| `LLM_verdicts.tsv` | Read-only copy of the model's raw per-repo verdict table (fingerprints, pass-1 observations, pass-2 reconciliation, no-DI reasons). Reference only — do not edit. |
| `scripts/cohens_kappa.py` | Run after both reviewers finish: 2×2 matrix, observed agreement, Cohen's κ, Gwet's AC1, Landis & Koch band. |
| `scripts/build_census_workbook.py` | Regenerates the workbook from the frozen sample + census output. |

## How to work the review

1. **Calibrate first.** Fill `MY_VERDICT` / `PEER_VERDICT` on the 8 `anchors`
   rows. They have known ground truth — if you disagree with an anchor, your
   criteria are miscalibrated, so stop and agree on the standard first.
2. Open the `review` sheet. Panes are frozen and an autofilter is applied.
3. Work the rows. For each: read the `LLM attribution` and `evidence`, then open
   **`example_url`** — it deep-links to the exact `file:line` at the pinned
   `commit_sha`, so you read the same code the model judged. When unsure, consult
   `DI_pattern_gallery.md` for what the pattern should look like, and the repo's
   page under `evidence_pages/`.

   What each kind of row needs from you:

   | `evidence` looks like | meaning | your job |
   |---|---|---|
   | model text + `example_url` | model cited its own evidence | confirm the citation supports the attribution |
   | `[inventory] path.py:NN …` | model asserted a DI strategy but cited nothing; the line came from the fingerprint inventory | judge the **attribution**, not the citation source |
   | `(none recorded)` | no DI found anywhere — normal for S1 | you are confirming an **absence**; fetch the pinned tree and grep |
   | `… no inventory support for Sx` | model claimed DI, inventory found none | **flagged at build time — read these first** |

   For the absence checks, one command per repo (no git, exact pinned tree):

   ```bash
   curl -sL -o r.tgz https://github.com/OWNER/REPO/archive/COMMIT_SHA.tar.gz && tar xzf r.tgz
   grep -rnE 'Depends\(|Security\(|Annotated\[|yield ' r-SHA/ --include=*.py
   ```

   Empty grep → the no-DI attribution holds. Any hit → **Override**, cite the
   `file:line`. Most rows that carry a citation need no download at all.
4. Pick a verdict from the dropdown on **your own column only**:
   - Reviewer #1 fills `MY_VERDICT`.
   - Reviewer #2 fills `PEER_VERDICT`.
   - `Agree with LLM` — the attribution matches what you see.
   - `Override` — it does not. **You must write a short reason in `NOTES`**
     (ideally with a `file:line`).
5. **Do not compare columns until both reviewers have finished.** Comparing early
   destroys the independence that the agreement statistic depends on.
6. `FINAL_VERDICT` is a live formula — never type into it. Both filled and equal
   → that verdict; both filled and different → **CONFLICTED** (red); either empty
   → blank (still pending). Resolve conflicts by re-reading the code together,
   then record the mutual verdict in `NOTES` prefixed `RESOLVED:`.

### The four strategies

| | Strategy | Meaning |
|---|---|---|
| **S1** | Direct construction | No DI framework, no dependency container |
| **S2** | Framework-native DI | FastAPI `Depends` machinery |
| **S3** | Manual Python DI | Hand-rolled context / explicit wiring |
| **S4** | External DI container | `dependency-injector` or similar |

### No-DI rows

For repos the LLM called DI-free, the `evidence` column reads `(none recorded)`.
Your check is simply: confirm no C1–C4 construct exists anywhere in the repo,
using the gallery for the shapes. If the model supplied no reason, that is
acceptable — no rerun needed. If you find real DI the model missed → `Override`,
with the `file:line`.

## After both reviewers finish

```bash
cd /path/to/research_fastapi
.venv/bin/python peer_review_kit/scripts/cohens_kappa.py
```

Defaults to the kit's `census_peer_review.xlsx`; override with
`--xlsx <path>` if needed.

**Preregistered pass rule: raw agreement `po ≥ 0.90` *and* Cohen's `κ ≥ 0.40`.**

**Landis & Koch (1977) bands:** <0 poor · 0–0.20 slight · 0.21–0.40 fair ·
0.41–0.60 moderate · 0.61–0.80 substantial · 0.81–1.00 almost perfect.

**On AC1:** the verdict split is dominated by "Agree with LLM", a prevalence skew
that mechanically deflates Cohen's κ (the `1 − pe` term grows with the dominant
category). **AC1 is reported as the pre-registered robustness check.** A
"moderate κ + high AC1" pair is the *expected* outcome under a dominant
agree-majority, not a failure — report both alongside `po`.

## Method note (for the methods section)

Judge = `qwen3:14b` (temperature 0, fixed seed), two passes: blind pass-1
observations, then pass-2 confrontation against the fingerprint inventory
(agree / overturn / missed). Prompts are pinned byte-stably in the repo at
`analysis/novelty/prompt.py`; render them with
`analysis/novelty/prompt.py` + the dump script rather than editing copies — model
*reasoning traces* were not captured (Ollama `think` not enabled), so the output
schema required structured evidence and cited `file:line` instead. Human
peer-review + Cohen's κ is the trust layer.
